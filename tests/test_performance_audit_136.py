"""1.1.36: the changes of the performance audit (docs/review/performance-audit-1.1.35/).

Memory the browser frees goes back to the system (glibc's mmap threshold fixed,
R-M1); the animations of the interface's small fades are deleted when they end
(L-1); the font check lets its off-the-record profile go (L-3); the scriptlet
index shares its rules (R-SC1) and gives the very same scripts; the new tab
page's logo light rests after a while until the page is used (R-NT2); the
cosmetic filters are worked out once per address (C-1); the Dark Engine leaves
the profiles when no page is dark (C-3)."""

import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import APP, needs_engine
from test_security import JS

# --- R-M1: the allocator -----------------------------------------------------

ALLOC = r'''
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
'''


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="glibc only")
def test_large_blocks_freed_go_back_to_the_system():
    code = ALLOC % str(APP)
    run = lambda how: int(subprocess.run([sys.executable, "-c", code, how], capture_output=True,  # noqa: E731
                                         text=True, timeout=60).stdout.strip())
    tuned = run("tuned")
    assert tuned < 4 * 1024, "%d kB kept after freeing four 14 MB blocks" % tuned
    # the case it fixes: without it glibc keeps such a block once its threshold has grown
    assert run("plain") > 10 * 1024


def test_the_allocator_is_tuned_before_the_browser_starts():
    src = (APP / "ike" / "app.py").read_text("utf-8")
    main = src[src.index("def main(argv=None):"):]
    assert main.index("tune_allocator()") < main.index("QApplication(")


# --- R-SC1: the scriptlet index ------------------------------------------------

LIST = """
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
    built.add_list(LIST, True)
    assert built.by_domain, "the sample list gave no rule (scriptlet names changed?)"
    text = built.dump()
    again = Scriptlets()
    again.load(text)
    assert again.by_domain == built.by_domain
    assert again.negated == built.negated and again.exceptions == built.exceptions
    for host in ("example.com", "www.example.com", "example.org", "example.net", "shop.example.com",
                 "news.example.com", "www.google.co.uk", "unknown.test"):
        assert again.scripts_for(host) == built.scripts_for(host), host
    # one object per distinct rule, whatever the number of domains naming it
    rules = [r for rs in again.by_domain.values() for r in rs]
    assert len({id(r) for r in rules}) == len({repr(r) for r in rules})
    # the form written before 1.1.36 is still read
    import json
    old = Scriptlets()
    old.load(json.dumps({"d": built.by_domain, "n": {k: sorted(v) for k, v in built.negated.items()},
                         "e": {k: sorted(v) for k, v in built.exceptions.items()}}))
    assert old.by_domain == built.by_domain


# --- L-1: the interface's fades ------------------------------------------------

FADES = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QVariantAnimation
    from ike import polish
    win = ike.windows[0]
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
'''


def test_the_fades_of_icons_leave_no_animation_behind(run_ike):
    out = run_ike(FADES, settings={"ui_effects": True, "welcome_done": True},
                  env={"IKE_REDUCED_MOTION": "0", "IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=120)
    # before 1.1.36: about two more per tab, and one per replaced fade (+80 here)
    assert out["end"] - out["start"] <= 3, out


# --- L-3: the font check's profile ---------------------------------------------

FONTCHECK = r'''
def steps(ike, qapp, out):
    from PyQt6 import sip
    from ike import fontcheck
    yield 1000
    c = fontcheck.Checker(ike.shields)
    fontcheck._found = None
    c._run()
    profile = c._profile
    out["made"] = profile is not None
    for _ in range(300):
        if c._page is None:
            break
        yield 100
    yield 1000
    out["ended"] = c._page is None
    out["kept"] = c._profile is not None
    out["deleted"] = profile is not None and sip.isdeleted(profile)
'''


def test_the_font_check_lets_its_profile_go(run_ike):
    out = run_ike(FONTCHECK, settings={"welcome_done": True}, timeout=120)
    assert out["made"] and out["ended"], out
    assert not out["kept"] and out["deleted"], out


# --- R-NT2: the logo's light rests ----------------------------------------------

REST = JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "ike:newtab")
    probe = """(function () {
      var g = document.querySelector('.logo-glow');
      if (!window.__seen) {
        window.__seen = {on: 0};
        new MutationObserver(function () { if (g.classList.contains('on')) __seen.on++; })
          .observe(g, {attributes: true, attributeFilter: ['class']});
      }
      return __seen.on;
    })()"""
    yield from js(view, probe)
    yield 40000                                   # six pulses, then rest
    a = yield from js(view, probe)
    yield 8000
    b = yield from js(view, probe)
    out["resting"] = [a, b]
    yield from js(view, "window.dispatchEvent(new PointerEvent('pointermove')), 1")
    yield 5000
    c = yield from js(view, probe)
    out["woken"] = c - b
'''


def test_the_logo_light_rests_until_the_page_is_used(run_ike):
    out = run_ike(REST, settings={"ui_effects": True, "welcome_done": True, "newtab_logo_calm": True},
                  env={"IKE_REDUCED_MOTION": "0", "IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=150)
    a, b = out["resting"]
    assert a >= 5, out                        # it pulsed first, as before
    assert b == a, out                        # then rested: no pulse in 8 s
    assert out["woken"] >= 1, out             # and lights up again when the page is used


# --- C-1 and C-3: the cosmetic filters, the Dark Engine -----------------------------

PAGE = b"<!doctype html><title>t</title><p class=ad-banner>text</p>"


@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(PAGE)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


COSMETIC = JS + r'''
def steps(ike, qapp, out):
    import os
    win = ike.windows[0]
    view = win.current_view()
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
'''


@needs_engine
def test_the_cosmetic_filters_are_asked_once_per_address(run_ike, site):
    out = run_ike(COSMETIC, settings={"welcome_done": True}, env={"SITE": site}, timeout=90)
    assert [u for u in out["first"] if u.endswith("/a")] == [site + "/a"], out
    assert [u for u in out["second"] if u.endswith("/b")] == [site + "/b"], out


DARK = JS + r'''
def steps(ike, qapp, out):
    import os
    from ike import darkengine
    win = ike.windows[0]
    view = win.current_view()
    names = lambda: [s.name() for s in view.page().profile().scripts().toList() if s.name().startswith(darkengine._NAME)]
    ike.set_dark_mode("on", engine="ike")
    yield from load(view, os.environ["SITE"] + "/a")
    yield 500
    out["on"] = names()
    ike.set_dark_mode("off")
    yield 1500
    out["off"] = names()
    ike.set_dark_mode("on", engine="ike")
    yield 2500
    out["again"] = names()
'''


def test_the_dark_engine_leaves_the_profile_when_no_page_is_dark(run_ike, site):
    out = run_ike(DARK, settings={"welcome_done": True}, env={"SITE": site}, timeout=90)
    assert out["on"], out                 # installed for the dark page
    assert out["off"] == [], out          # gone when dark mode is off for every site
    assert out["again"], out              # and back when a page is dark again
