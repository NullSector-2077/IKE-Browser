"""Speed without less protection (1.1.17, docs/review/performance-1117.md).

- A new AdBlock engine is built in a thread while the engine in use keeps
  blocking, and the Rust part lets go of Python's lock while it builds, so
  the interface does not stop.
- The shield's number is redrawn at most ten times a second, and always ends
  on the exact count.
- site_of() is remembered and gives the same answers.
- The limits of the resource monitor do not ask every tab for its downloads.
- An unchanged settings file is not written again.
- Looking for Widevine at start does not load the download modules.

1.1.36, the performance audit of 1.1.35 (docs/review/performance-audit-1.1.35/):
- Memory the browser frees goes back to the system (glibc's mmap threshold
  fixed before Qt starts, R-M1).
- The scriptlet index shares its rules and gives the very same scripts (R-SC1).
- The small fades of the interface are deleted when they end (L-1), and the
  cosmetic filters are worked out once per address (C-1): one browser run.
- The font check lets its profile go (L-3): in the font test above.
"""

import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import APP, needs_engine
from test_security import JS


def _vendor():
    sys.path.insert(0, str(APP / "vendor"))
    try:
        import adblock
        return adblock
    finally:
        sys.path.remove(str(APP / "vendor"))


@needs_engine
def test_the_engine_is_built_without_holding_the_interface():
    """A big list built in another thread: the main thread goes on (before
    1.1.17 it stood still for as long as the build, about 90 ms here)."""
    adblock = _vendor()
    rules = "\n".join("||ads%d.example^\n##.banner-%d" % (i, i) for i in range(120000))

    def build():
        fs = adblock.FilterSet()
        fs.add_filter_list(rules)
        built.append(adblock.Engine(fs))
    built = []
    t = threading.Thread(target=build)
    gaps, last = [], time.perf_counter()
    t.start()
    while t.is_alive():
        time.sleep(0.002)
        now = time.perf_counter()
        gaps.append(now - last)
        last = now
    t.join()
    assert built and built[0].check_network_urls("https://ads5.example/x.js", "https://site.test/",
                                                  "script").matched
    assert len(gaps) > 5, "the build was too quick to tell"
    assert max(gaps) < 0.05, max(gaps)            # the main thread was never held for long


@needs_engine
def test_a_new_engine_takes_over_only_when_it_is_ready(run_ike, slower):
    """After the first engine, a rebuild runs in the background: meanwhile the
    engine in use still blocks what it blocked; then the new rules apply."""
    out = run_ike(r'''
def steps(ike, qapp, out):
    import time
    b = ike.blocker
    yield 500
    page = "https://site.test/"
    out["before"] = b.request_action("https://ads.example.test/a.js", page, "script")[0]
    ike.config["custom_filters"] = "||newly-blocked.example^"
    a = time.perf_counter()
    b.load()
    out["load_returned_ms"] = (time.perf_counter() - a) * 1000
    out["building"] = b.building
    out["meanwhile"] = [b.request_action("https://ads.example.test/a.js", page, "script")[0],
                        b.request_action("https://newly-blocked.example/x.js", page, "script")[0]]
    for _ in range(200):
        if not b.building:
            break
        yield 20
    out["after"] = [b.request_action("https://ads.example.test/a.js", page, "script")[0],
                    b.request_action("https://newly-blocked.example/x.js", page, "script")[0]]
    b.load()                                    # nothing changed: nothing is built
    out["again_building"] = b.building
''', timeout=90)
    assert out["before"] == "block"
    assert out["building"] is True, out               # load() returned before the new engine was built
    slower("load() returning while the engine builds, ms", out["load_returned_ms"], 50)
    assert out["meanwhile"] == ["block", "allow"], out
    assert out["after"] == ["block", "block"], out
    assert out["again_building"] is False


def test_the_shield_is_redrawn_at_most_ten_times_a_second(run_ike):
    """150 things blocked in a row on the page in view: a handful of redraws,
    and the number shown at the end is the exact count."""
    out = run_ike(r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    yield 500
    win.current_view().setHtml("<title>t</title>", QUrl("https://news.example.test/"))
    yield 800
    host = win.current_host()
    calls = []
    real = type(win).update_shield
    def counted(self):
        calls.append(1)
        real(self)
    type(win).update_shield = counted
    sh = ike.shields
    for _ in range(150):
        sh.count(host, "ads")
    out["right_away"] = len(calls)
    yield 400
    out["redraws"] = len(calls)
    out["shown"] = win.shield_btn.text()
    out["total"] = sh.total(host)
''', timeout=60)
    assert out["right_away"] == 0
    assert 1 <= out["redraws"] <= 3, out
    assert out["shown"] == str(out["total"]) == "150", out


def test_site_of_is_remembered_and_unchanged():
    sys.path.insert(0, str(APP))
    try:
        from ike.shields import site_of
    finally:
        sys.path.remove(str(APP))
    cases = {"www.bbc.co.uk": "bbc.co.uk", "a.b.example.com": "example.com", "user.github.io": "user.github.io",
             "x.user.github.io": "user.github.io", "127.0.0.1": "127.0.0.1", "localhost": "localhost", "": ""}
    for _ in range(2):                          # the second time from the cache
        assert {h: site_of(h) for h in cases} == cases
    assert site_of.cache_info().hits >= len(cases)
    assert site_of.cache_info().maxsize == 4096   # bounded


def test_the_monitor_limits_do_not_wake_every_tab(run_ike):
    """With a limit set and the window closed, the check reads memory and CPU
    only; the window, when open, still gets the data column."""
    out = run_ike(r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    for i in range(3):
        v = win.add_tab(QUrl("about:blank"), background=True)
        v.setHtml("<title>t</title>", QUrl("https://site%d.example.test/" % i))
    yield 1200
    asked = []
    for v in win.all_views():
        page = v.page()
        real = page.runJavaScript
        def spy(*a, real=real):
            asked.append(1)
            return real(*a)
        page.runJavaScript = spy
    mon = ike.resources
    mon.sample(net=False)
    out["limits_check"] = len(asked)
    mon.sample()
    out["window_sample"] = len(asked)
    yield 100
''', timeout=60)
    assert out["limits_check"] == 0
    assert out["window_sample"] > 0


def test_an_unchanged_settings_file_is_not_written_again(tmp_path, monkeypatch):
    import importlib
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    sys.path.insert(0, str(APP))
    try:
        from ike import config as C
        importlib.reload(C)
        cfg = C.Config()
        cfg.save()
        first = cfg.path.stat().st_mtime_ns
        time.sleep(0.02)
        cfg.save()                                   # nothing changed
        assert cfg.path.stat().st_mtime_ns == first
        cfg["homepage"] = "https://changed.example/"
        cfg.save()
        assert json.loads(cfg.path.read_text())["homepage"] == "https://changed.example/"
        cfg.path.unlink()                            # removed from outside: written again
        cfg.save()
        assert cfg.path.exists()
    finally:
        sys.path.remove(str(APP))


def test_looking_for_widevine_loads_no_download_code():
    code = ("import sys; sys.path[:0] = [%r]; import ike.drm as d; d.library_path(); "
            "print('urllib.request' in sys.modules, 'zipfile' in sys.modules)" % str(APP))
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env={"QT_QPA_PLATFORM": "offscreen", "HOME": "/tmp"})
    assert res.stdout.split() == ["False", "False"], res.stdout + res.stderr


def test_fonts_stay_hidden_with_the_shorter_list(run_ike):
    """Strict masks only the font names the engine can find on this computer
    (fontcheck.py): a page finds none of the list, nor any other family
    installed here (fingerprinting audit, H-D), and fewer masks are made in
    every frame than the 714 names. The check then lets its off-the-record
    profile go (1.1.36, performance audit, L-3)."""
    out = run_ike(r'''
def steps(ike, qapp, out):
    import json
    from PyQt6.QtCore import QUrl
    from ike import fontcheck
    names = fontcheck.candidates()      # the list and every family installed here
    out["listed"] = len(names)
    ike.font_check._run()
    made = ike.font_check._profile
    for _ in range(300):
        if fontcheck.findable() is not None:
            break
        yield 50
    found = fontcheck.findable()
    # 1.1.36 (performance audit, L-3): the check lets its off-the-record profile go when it ends
    from PyQt6 import sip
    for _ in range(100):
        if ike.font_check._page is None:
            break
        yield 50
    yield 500
    out["profile_let_go"] = [made is not None, ike.font_check._profile is None,
                             made is not None and sip.isdeleted(made)]
    out["findable"] = None if found is None else len(found)
    out["found_names"] = [] if found is None else [n.lower() for n in found]

    def detect(level):
        ike.config["shield_level"] = level
        ike.shields.apply_settings()
        v = ike.windows[0].current_view()
        done = {}
        v.page().loadFinished.connect(lambda ok: done.setdefault("ok", ok))
        v.setHtml("<!doctype html><body>x</body>", QUrl("https://fonts.example.test/" + level))
        while "ok" not in done:
            yield 20
        yield 800
        r = {}
        v.page().runJavaScript(fontcheck.DETECT % json.dumps(names), 0, lambda x: r.setdefault("x", x))
        while "x" not in r:
            yield 20
        return r["x"]
    out["off_names"] = [n.lower() for n in (yield from detect("off"))]
    out["off"] = len(out["off_names"])
    out["strict"] = (yield from detect("strict"))
    out["maximum"] = (yield from detect("maximum"))
''', timeout=180)
    assert out["listed"] > 700
    # every name a page finds without the protection is masked (installed
    # families are masked whatever the measure said: findable >= off)
    assert out["findable"] is not None and out["findable"] < out["listed"], out
    assert set(out["off_names"]) <= set(out["found_names"]), out
    assert out["strict"] == [] and out["maximum"] == [], out
    # the check's profile was made, then let go (it stayed for the whole session before 1.1.36)
    assert out["profile_let_go"] == [True, True, True], out


# --- 1.1.36, the performance audit of 1.1.35 -----------------------------------

ALLOC = r"""
import ctypes, sys
sys.path.insert(0, %r)
if sys.argv[1] == "tuned":
    import ike
    ike.tune_allocator()
libc = ctypes.CDLL("libc.so.6")
libc.malloc.restype = ctypes.c_void_p
libc.malloc.argtypes = [ctypes.c_size_t]
libc.free.argtypes = [ctypes.c_void_p]
def rss():
    return int(open("/proc/self/statm").read().split()[1]) * 4096 // 1024
SIZE = 14 * 1024 * 1024                    # a read-back of a 2560x1440 page
base = rss()
for _ in range(4):
    p = libc.malloc(SIZE)
    ctypes.memset(p, 1, SIZE)
    small = [libc.malloc(64) for _ in range(50)]     # the program goes on allocating meanwhile
    libc.free(p)
print(rss() - base)
"""


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="glibc only")
def test_large_blocks_freed_go_back_to_the_system(slower):
    code = ALLOC % str(APP)
    run = lambda how: int(subprocess.run([sys.executable, "-c", code, how], capture_output=True,  # noqa: E731
                                         text=True, timeout=60).stdout.strip())
    # memory, so a measure (without the tuning glibc keeps such a block once its threshold has grown)
    slower("kB kept after freeing four 14 MB blocks", run("tuned"), 4 * 1024)


def test_the_allocator_is_tuned_before_the_browser_starts():
    src = (APP / "ike" / "app.py").read_text("utf-8")
    main = src[src.index("def main(argv=None):"):]
    assert main.index("tune_allocator()") < main.index("QApplication(")


SCRIPTLET_LIST = """
example.com,example.org##+js(set-constant, adsEnabled, false)
example.net,shop.example.com##+js(set-constant, adsEnabled, false)
example.com,example.net##+js(abort-on-property-read, ads)
news.example.com,~example.com##+js(abort-on-property-read, ads)
google.*##+js(set-constant, adsEnabled, false)
example.org#@#+js(abort-on-property-read)
"""


def test_the_scriptlet_cache_gives_back_the_same_index_with_shared_rules():
    sys.path.insert(0, str(APP))
    try:
        from ike.scriptlets import Scriptlets
    finally:
        sys.path.remove(str(APP))
    built = Scriptlets()
    built.add_list(SCRIPTLET_LIST, True)
    assert built.by_domain, "the sample list gave no rule (scriptlet names changed?)"
    again = Scriptlets()
    again.load(built.dump())
    assert again.by_domain == built.by_domain
    assert again.negated == built.negated and again.exceptions == built.exceptions
    for host in ("example.com", "www.example.com", "example.org", "example.net", "shop.example.com",
                 "news.example.com", "www.google.co.uk", "unknown.test"):
        assert again.scripts_for(host) == built.scripts_for(host), host
    # one object per distinct rule, whatever the number of domains naming it
    rules = [r for rs in again.by_domain.values() for r in rs]
    assert len({id(r) for r in rules}) == len({repr(r) for r in rules})
    # the form written before 1.1.36 is still read
    old = Scriptlets()
    old.load(json.dumps({"d": built.by_domain, "n": {k: sorted(v) for k, v in built.negated.items()},
                         "e": {k: sorted(v) for k, v in built.exceptions.items()}}))
    assert old.by_domain == built.by_domain


@pytest.fixture
def plain_site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<!doctype html><title>t</title><p class=ad-banner>text</p>")

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


FADES_AND_COSMETICS = JS + r"""
def steps(ike, qapp, out):
    import os
    from PyQt6.QtCore import QVariantAnimation
    from ike import polish
    win = ike.windows[0]
    view = win.current_view()
    count = lambda: len(win.findChildren(QVariantAnimation))
    yield 1500
    out["start"] = count()
    for i in range(30):
        v = win.add_tab("about:blank")
        yield 150
        win.close_tab(v)
        yield 80
    # the shield's own icon fade, replaced again and again (a level changed many times)
    icon = win.shield_btn.icon()
    for i in range(20):
        polish.fade_icon(win, "shield", icon, icon, ike.config, win.shield_btn.setIcon)
        yield 30
    yield 2000
    out["end"] = count()
    # the cosmetic filters: the engine asked once per address, not at its change and again at the load
    out["engine"] = getattr(ike.blocker, "_loaded", None) is not None
    asked = []
    real = ike.blocker.cosmetic_css
    def counted(url):
        asked.append(url)
        return real(url)
    ike.blocker.cosmetic_css = counted
    base = os.environ["SITE"]
    yield from load(view, base + "/a")
    yield 500
    out["first"] = list(asked)
    yield from load(view, base + "/b")
    yield 500
    out["second"] = list(asked)
"""


def test_fades_leave_no_animation_and_cosmetics_are_asked_once(run_ike, plain_site):
    out = run_ike(FADES_AND_COSMETICS, settings={"ui_effects": True, "welcome_done": True},
                  env={"IKE_REDUCED_MOTION": "0", "IKE_TEST_WEATHER": "http://127.0.0.1:9", "SITE": plain_site},
                  timeout=150)
    # before 1.1.36: about two more per tab, and one per replaced fade (+80 here)
    assert out["end"] - out["start"] <= 3, out
    if not out["engine"]:
        pytest.skip("the AdBlock engine is not built here: the cosmetic filters are not asked (docs/BUILDING.md)")
    assert [u for u in out["first"] if u.endswith("/a")] == [plain_site + "/a"], out
    assert [u for u in out["second"] if u.endswith("/b")] == [plain_site + "/b"], out


# --- 1.1.36, the open points of the audit: the Settings (R-UI1) -----------------

SETTINGS_CACHES = r"""
import json, os, sys, tempfile, time
sys.path.insert(0, %r)
from pathlib import Path
from PyQt6.QtGui import QColor, QGuiApplication, QImage
app = QGuiApplication([])
from ike import i18n, newtabbg
work = Path(tempfile.mkdtemp())
# the languages: the same list twice, a pack read once while it stays the same, again when it changed
reads = []
real = Path.read_text
def counted(self, *a, **k):
    reads.append(self.name)
    return real(self, *a, **k)
Path.read_text = counted
i18n.pack_dir = lambda: work
(work / "xx.json").write_text(json.dumps({"code": "xx", "name": "Ixx", "strings": {}}), "utf-8")
first = i18n.installed_packs()
n = len(reads)
second = i18n.installed_packs()
again = len(reads) - n
time.sleep(0.01)
(work / "xx.json").write_text(json.dumps({"code": "xx", "name": "Ixx renamed", "strings": {}}), "utf-8")
third = dict(i18n.installed_packs())
Path.read_text = real
# the small picture: the same image while the file stays the same, a new one when it changed
img = QImage(800, 450, QImage.Format.Format_RGB32); img.fill(QColor("#203040"))
photo = work / "p.png"; img.save(str(photo))
a, pa = newtabbg.load_small(photo, 192)
b, pb = newtabbg.load_small(photo, 192)
same = a is b or a.cacheKey() == b.cacheKey()
img.fill(QColor("#a02020")); time.sleep(0.01); img.save(str(photo))
c, pc = newtabbg.load_small(photo, 192)
plain, _ = newtabbg.load_scaled(photo, 192)
print(json.dumps({"same_list": first == second, "reads_again": again, "renamed": third.get("xx"),
                  "n_shipped": len(first), "same_image": same, "size": [a.width(), a.height()],
                  "changed": c.pixel(400 * 192 // 800, 50) == plain.pixel(400 * 192 // 800, 50) and c.cacheKey() != a.cacheKey(),
                  "problems": [pa, pb, pc]}))
"""


def test_the_settings_read_a_language_or_the_photo_again_only_when_it_changed():
    """1.1.36 (performance audit, R-UI1): the Settings read every language pack whole and scaled the
    photo down again at each opening (about 0.1 s and 50 ms); now each is kept while its file stays the
    same (its size and time), and read again when it changed. The answers are the same."""
    res = subprocess.run([sys.executable, "-c", SETTINGS_CACHES % str(APP)], capture_output=True, text=True,
                         timeout=120, env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
    out = json.loads(res.stdout.strip().splitlines()[-1]) if res.stdout.strip() else res.stderr
    assert isinstance(out, dict), out
    assert out["same_list"] and out["n_shipped"] > 5, out
    assert out["reads_again"] == 0, out                  # nothing read again while nothing changed
    assert out["renamed"] == "Ixx renamed", out          # a pack that changed is read again
    assert out["same_image"] and out["size"] == [192, 108] and out["changed"], out
    assert out["problems"] == ["", "", ""], out
