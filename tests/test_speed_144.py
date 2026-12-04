"""A faster start and faster new tabs without less of anything (1.1.44,
docs/review/tests-and-performance.md, "1.1.44, start and new tabs").

- The new tab page's photo: the grid the page reads its text over is kept
  from one start to the next (the whole photo was decoded for it at every
  start), and the page is given a copy of the photo no larger than the
  largest screen needs (each new tab decoded all of a 3840 x 2160 photo).
  The stored photo is never changed; removing or changing it removes both.
- A restored session (the usual start): the page of the tab the window
  shows is asked for while the window is built, as the first page of a
  start without a session has been since 1.1.23, with every protection in
  place at that moment.
- The start itself: Qt is not asked a second time to follow the system's
  colours, and Python does not search for garbage among the modules and
  settings it has just loaded.
"""

import gc
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import APP

sys.path.insert(0, str(APP))


def _qt():
    from PyQt6.QtGui import QGuiApplication
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # no screen on the test machines
    return QGuiApplication.instance() or QGuiApplication([])


def _picture(path, w, h, alpha=False):
    """A picture with something in it: a dark ground, a bright block (transparent around it)."""
    from PyQt6.QtGui import QColor, QImage, QPainter
    image = QImage(w, h, QImage.Format.Format_ARGB32 if alpha else QImage.Format.Format_RGB32)
    image.fill(QColor(0, 0, 0, 0) if alpha else QColor("#102040"))
    p = QPainter(image)
    p.fillRect(w // 4, h // 4, w // 2, h // 2, QColor("#f0e0a0"))
    p.end()
    assert image.save(str(path))
    return str(path)


def _decodes(monkeypatch, newtabbg):
    """Every time the photo is decoded from now on."""
    calls = []
    real = newtabbg.load_scaled
    monkeypatch.setattr(newtabbg, "load_scaled", lambda path, longest: calls.append(longest) or real(path, longest))
    return calls


def _new_start(newtabbg):
    """As a new start: nothing kept in memory, only the files."""
    newtabbg._grid_cache.clear()
    newtabbg._copy.clear()


def _later(path):
    st = os.stat(path)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))


# --- the photo's grid, kept ----------------------------------------------------

def test_the_grid_is_kept_from_one_start_to_the_next(tmp_path, monkeypatch):
    """The same grid, read back instead of decoding the photo again; one that does not
    belong to this very file, or is damaged, is worked out again and never handed over."""
    from ike import newtabbg
    app = _qt()
    photo = _picture(tmp_path / "photo.png", 960, 540)
    keep = tmp_path / "keep"
    plain = newtabbg.grid(photo, True)                   # as before 1.1.44: in memory only
    assert plain[:2] == (64, 36) and not keep.exists()
    _new_start(newtabbg)
    calls = _decodes(monkeypatch, newtabbg)
    assert newtabbg.grid(photo, True, keep) == plain and calls == [64]
    kept = json.loads((keep / "grid.json").read_text())
    assert kept["grids"]["light"] == list(plain) and kept["photo"][0] == photo
    # the next start: read back
    _new_start(newtabbg)
    assert newtabbg.grid(photo, True, keep) == plain and calls == [64], "the photo was decoded again"
    # the grid for dark text is another one, kept beside the first
    dark = newtabbg.grid(photo, False, keep)
    assert calls == [64, 64] and dark != plain
    _new_start(newtabbg)
    assert newtabbg.grid(photo, False, keep) == dark and newtabbg.grid(photo, True, keep) == plain
    assert calls == [64, 64]
    assert sorted(p.name for p in keep.iterdir()) == ["grid.json"]
    # another picture in the same file: its own grid, the old ones gone
    _picture(photo, 960, 540, alpha=True)
    _later(photo)
    _new_start(newtabbg)
    other = newtabbg.grid(photo, True, keep)
    assert calls == [64, 64, 64] and other != plain
    assert list(json.loads((keep / "grid.json").read_text())["grids"]) == ["light"]
    # damaged copies
    good = (keep / "grid.json").read_text()
    for bad in ("", "{", "[]", json.dumps({"photo": kept["photo"], "grids": {"light": list(plain)}}),
                good.replace(other[2][:8], "zzzzzzzz", 1), good.replace(other[2], other[2][:-2]),
                good.replace("[64, 36", "[64, 37"), good.replace("[64, 36", "[6400, 36"),
                good.replace('"light"', '"dark"')):
        (keep / "grid.json").write_text(bad)
        _new_start(newtabbg)
        before = len(calls)
        assert newtabbg.grid(photo, True, keep) == other, bad[:60]
        assert len(calls) == before + 1, bad[:60]
        assert json.loads((keep / "grid.json").read_text())["grids"]["light"] == list(other)
    # a folder that cannot be written: the grid all the same
    blocked = tmp_path / "blocked"
    blocked.write_text("a file, not a folder")
    _new_start(newtabbg)
    assert newtabbg.grid(photo, True, blocked) == other
    assert newtabbg.grid(str(tmp_path / "missing.png"), True, keep) is None
    del app


def test_the_new_tab_page_keeps_its_grid_in_the_cache_folder(tmp_path, monkeypatch):
    """glass_data (what the new tab page is given) keeps the grid; what it gives is the same."""
    from ike import config, newtabbg
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    assert newtabbg.keep_dir() == tmp_path / "cache" / "newtab-photo"       # the cache, never the settings or the data
    app = _qt()
    monkeypatch.setattr(newtabbg, "KEEP_DIR", tmp_path / "keep")
    config = {"newtab_bg": "default"}
    _new_start(newtabbg)
    first = newtabbg.glass_data(config, True)
    given = json.loads(first)
    assert (given["gw"], given["gh"], len(given["g"])) == (64, 36, 2 * 64 * 36)
    assert (tmp_path / "keep" / "grid.json").is_file()
    calls = _decodes(monkeypatch, newtabbg)
    _new_start(newtabbg)
    assert newtabbg.glass_data(config, True) == first and calls == []
    del app


# --- the photo, as large as the screen needs -----------------------------------

def test_the_size_a_screen_needs():
    from ike.newtabbg import screen_size
    photo = (3840, 2160)
    assert screen_size(photo, [(1920, 1080)]) == (1920, 1080)
    assert screen_size(photo, [(1920, 1200)]) == (2134, 1200)          # filled: its height decides
    assert screen_size(photo, [(1366, 768)]) == (1366, 769)
    assert screen_size(photo, [(2560, 1440)]) == (2560, 1440)
    assert screen_size(photo, [(2560, 1080)]) == (2560, 1440)          # a wide screen: its width decides
    assert screen_size(photo, [(1366, 768), (1920, 1080)]) == (1920, 1080)      # the largest screen
    assert screen_size(photo, [(1920, 1080), (1366, 768)]) == (1920, 1080)
    # about as large as the photo, or larger: the photo itself
    for shown in ([(3840, 2160)], [(3200, 1800)], [(5120, 2880)], [(1080, 1920)], [(1366, 768), (3840, 2160)]):
        assert screen_size(photo, shown) is None, shown
    assert screen_size((6000, 3000), [(1920, 1080)]) == (2160, 1080)
    assert screen_size((2000, 4000), [(1920, 1080)]) is None           # an upright photo: all its width
    assert screen_size((900, 600), [(800, 800)]) is None
    # nothing to go by
    for shown in ([], [(0, 0)], [(-5, 800)]):
        assert screen_size(photo, shown) is None
    assert screen_size((0, 0), [(800, 600)]) is None
    assert screen_size(photo) is None or len(screen_size(photo)) == 2  # the real screens, or none


def _read(data):
    from PyQt6.QtGui import QImage
    image = QImage.fromData(data)
    assert not image.isNull()
    return image


def test_the_page_gets_the_photo_as_large_as_the_screen(tmp_path, monkeypatch):
    from PyQt6.QtGui import QColor

    from ike import newtabbg
    from ike.config import Config
    app = _qt()
    keep, folder = tmp_path / "keep", tmp_path / "data"
    monkeypatch.setattr(newtabbg, "KEEP_DIR", keep)
    shown = [(800, 600)]
    monkeypatch.setattr(newtabbg, "screens", lambda: list(shown))
    _new_start(newtabbg)
    config = Config(tmp_path / "settings.json")
    assert newtabbg.set_photo(config, _picture(tmp_path / "mine.png", 2400, 1600), folder) == ""
    stored = folder / "newtab-background.jpg"
    original = stored.read_bytes()

    def files():
        return sorted(p.name for p in keep.iterdir()) if keep.is_dir() else []

    calls = _decodes(monkeypatch, newtabbg)
    data, mime = newtabbg.served(config, folder)
    image = _read(data)
    assert mime == b"image/jpeg" and data[:2] == b"\xff\xd8" and (image.width(), image.height()) == (900, 600)
    assert len(data) < len(original) and calls == [900]
    # the same picture: the dark ground, the bright block
    ground, block = QColor(image.pixel(40, 40)), QColor(image.pixel(450, 300))
    assert abs(ground.blue() - 0x40) < 8 and abs(block.red() - 0xf0) < 8, (ground.name(), block.name())
    copy = [n for n in files() if n.endswith("-900x600.jpg")]
    assert len(copy) == 1 and files() == copy and (keep / copy[0]).read_bytes() == data
    # the stored photo is the user's own, untouched, and still what content() gives
    assert stored.read_bytes() == original and newtabbg.content(config, folder) == (original, b"image/jpeg")
    # the address the page asks tells the size: a copy for another screen is another address
    assert 'url("ike:background?%d-900")' % (stored.stat().st_mtime_ns // 1000) in newtabbg.style(config, folder)
    # every later new tab, and the next start: no decoding
    assert newtabbg.served(config, folder) == (data, mime) and calls == [900]
    _new_start(newtabbg)
    assert newtabbg.served(config, folder) == (data, mime) and calls == [900]
    # "fit" places the whole photo inside the screen: the same copy is enough
    config["newtab_bg_fit"] = "fit"
    assert newtabbg.served(config, folder) == (data, mime) and calls == [900]
    # "centre" shows the photo at its own size: the photo itself
    config["newtab_bg_fit"] = "centre"
    assert newtabbg.served(config, folder) == (original, b"image/jpeg") and calls == [900]
    assert "ike:background?%d\")" % (stored.stat().st_mtime_ns // 1000) in newtabbg.style(config, folder)
    config["newtab_bg_fit"] = "fill"
    # a larger screen comes: a larger copy, the smaller one removed
    shown[:] = [(800, 600), (1600, 900)]
    larger = newtabbg.served(config, folder)
    image = _read(larger[0])
    assert (image.width(), image.height()) == (1600, 1067) and calls == [900, 1600]
    assert len(files()) == 1 and files()[0].endswith("-1600x1067.jpg")
    assert "-1600\")" in newtabbg.style(config, folder)
    # a screen about as large as the photo, or no screen known: the photo itself
    for case in ([(2200, 1400)], [(2400, 1600)], [(3840, 2160)], []):
        shown[:] = case
        assert newtabbg.served(config, folder) == (original, b"image/jpeg"), case
    assert calls == [900, 1600]
    shown[:] = [(800, 600)]
    # a damaged copy is made again; a folder that cannot be written does not stop the page
    smaller = newtabbg.served(config, folder)
    assert calls == [900, 1600, 900] and len(files()) == 1
    (keep / files()[0]).write_bytes(b"")
    _new_start(newtabbg)
    assert newtabbg.served(config, folder) == smaller and calls == [900, 1600, 900, 900]
    monkeypatch.setattr(newtabbg, "KEEP_DIR", tmp_path / "mine.png")          # a file, not a folder
    _new_start(newtabbg)
    assert newtabbg.served(config, folder) == smaller and calls[-1] == 900 and len(calls) == 5
    assert newtabbg.served(config, folder) == smaller and len(calls) == 5     # in memory for this session
    monkeypatch.setattr(newtabbg, "KEEP_DIR", keep)
    # a photo that cannot be decoded here any more: the stored one, as before 1.1.44
    _new_start(newtabbg)
    for f in keep.iterdir():
        f.unlink()
    monkeypatch.setattr(newtabbg, "load_scaled", lambda path, longest: (None, newtabbg.NOT_A_PICTURE))
    assert newtabbg.served(config, folder) == (original, b"image/jpeg")
    monkeypatch.undo()
    monkeypatch.setattr(newtabbg, "KEEP_DIR", keep)
    monkeypatch.setattr(newtabbg, "screens", lambda: [(800, 600)])
    # a photo with transparent parts stays one (PNG); the other photo's copy and grid go
    assert newtabbg.served(config, folder)[1] == b"image/jpeg"
    newtabbg.grid(stored, True, keep)
    assert len(files()) == 2 and "grid.json" in files()
    assert newtabbg.set_photo(config, _picture(tmp_path / "clear.png", 2400, 1600, alpha=True), folder) == ""
    data, mime = newtabbg.served(config, folder)
    image = _read(data)
    assert mime == b"image/png" and image.hasAlphaChannel() and (image.width(), image.height()) == (900, 600)
    assert QColor.fromRgba(image.pixel(5, 5)).alpha() == 0 and QColor.fromRgba(image.pixel(450, 300)).alpha() == 255
    assert len(files()) == 1 and files()[0].endswith("-900x600.png")
    # the photo removed: nothing of it stays, in the data folder or in the cache
    newtabbg.grid(folder / "newtab-background.png", True, keep)
    assert len(files()) == 2
    newtabbg.remove_photo(config, folder)
    assert files() == [] and newtabbg.served(config, folder) == (None, None)
    assert not list(folder.glob("newtab-background*"))
    del app


def test_ikes_own_photo_as_large_as_the_screen(tmp_path, monkeypatch):
    """I.K.E.'s own photo (3840 x 2160): a copy for the usual screens, the photo itself for the
    largest ones and where Qt cannot read WebP (the engine can)."""
    from PyQt6.QtGui import QImageReader

    from ike import newtabbg
    app = _qt()
    monkeypatch.setattr(newtabbg, "KEEP_DIR", tmp_path / "keep")
    shown = [(1920, 1080)]
    monkeypatch.setattr(newtabbg, "screens", lambda: list(shown))
    _new_start(newtabbg)
    config = {"newtab_bg": "default"}
    whole = newtabbg.content(config)
    assert whole[1] == b"image/webp"
    if b"webp" in QImageReader.supportedImageFormats():
        data, mime = newtabbg.served(config)
        image = _read(data)
        assert mime == b"image/jpeg" and (image.width(), image.height()) == (1920, 1080)
        assert len(data) < len(whole[0])
        shown[:] = [(3840, 2160)]
        assert newtabbg.served(config) == whole
        shown[:] = [(1920, 1080)]
        # the user takes a photo of their own, then I.K.E.'s again: no copy of the other stays
        newtabbg.use_default(config, tmp_path / "data")
        assert not [p for p in (tmp_path / "keep").iterdir()]
    # without Qt's WebP plugin Qt reads a small picture in the photo's place: never served as the photo
    _new_start(newtabbg)
    monkeypatch.setattr(newtabbg, "_preview_source", lambda path: newtabbg.DEFAULT_PREVIEW)
    assert newtabbg.copy_size(config) is None and newtabbg.served(config) == whole
    del app


# --- a restored session: its page asked for while the window is built ----------

class _Pages(BaseHTTPRequestHandler):
    hits = []

    def do_GET(self):
        type(self).hits.append(self.path)
        name = self.path.strip("/")
        body = ("<!doctype html><title>page %s</title><p>%s" % (name, name)).encode()
        self.send_response(200 if name in ("a", "b", "c") else 404)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def pages():
    _Pages.hits = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % server.server_address[1], _Pages.hits
    server.shutdown()


# as test_start_speed's BOOT_WATCHED, with the address of each page asked for
BOOT_WATCHED = r'''
import os, sys
APP = sys.argv[1]
sys.path.insert(0, APP)
sys.path.append(os.path.join(APP, "vendor"))
os.environ.setdefault("IKE_APP_DIR", APP)
os.environ.setdefault("IKE_SYSTEM_DIR", APP)
import ike
ike.early_args([])
import ike.app
import ike.webview
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

WITH_INTERCEPTOR = set()
SEEN = []
_set = QWebEngineProfile.setUrlRequestInterceptor

def set_interceptor(profile, interceptor):
    if interceptor is not None:
        WITH_INTERCEPTOR.add(id(profile))
    return _set(profile, interceptor)
QWebEngineProfile.setUrlRequestInterceptor = set_interceptor

def watched(original):
    def load(self, *a, **k):
        page = self.page() if hasattr(self, "page") else self
        profile = page.profile()
        app = getattr(page, "app", None)
        url = a[0] if a else k.get("url")
        SEEN.append({"url": url if isinstance(url, str) else url.toString(),
                     "interceptor": id(profile) in WITH_INTERCEPTOR,
                     "engine": app is not None and (app.blocker.engine is not None
                                                    or app.blocker.fallback is not None),
                     "scripts": [s.name() for s in profile.scripts().toList()],
                     "own_profile": profile is not app.profile if app is not None else None,
                     "window_built": hasattr(getattr(page, "window_ref", None), "nav")})
        return original(self, *a, **k)
    return load
ike.webview.WebView.load = watched(ike.webview.WebView.load)
QWebEnginePage.load = watched(QWebEnginePage.load)
QWebEnginePage.setUrl = watched(QWebEnginePage.setUrl)
sys.exit(ike.app.main([]))
'''

RESTORED = r'''
def steps(ike, qapp, out):
    import gc, json, os, weakref
    import __main__
    want = os.environ["IKE_T_SHOWN"]
    win = ike.windows[0]
    for _ in range(100):
        v = win.current_view()
        if v is not None and not v.loading and v.url().toString() == want and v.title():
            break
        yield 100
    yield 300
    out["windows"] = len(ike.windows)
    out["seen"] = list(__main__.SEEN)
    out["early_left"] = getattr(win, "_early", "missing")
    out["workspace"] = [win.workspace, list(win.workspaces)]
    out["tabs"] = [[v.pending_url, v.url().toString(), v.title(), v.container] for v in win.views]
    v = win.current_view()
    out["shown"] = [win.views.index(v), v.url().toString(), v.title(), v.isVisible(), v.pending_url,
                    v.zoomFactor(), v.page().profile() is ike.profile]
    out["bar"] = win.urlbar.text()
    out["tab_text"] = win.tabbar.tabText(win.tabbar.currentIndex())
    out["views_alive"] = len([w for w in qapp.allWidgets() if type(w).__name__ == "WebView"])
    out["all_views"] = len(win.all_views())
    # the saved session is what it was
    out["session"] = win.session_data()
    # a tab that waited is asked for when it is first shown, as before
    other = [x for x in win.views if x.pending_url]
    if other:
        asked = other[0].pending_url
        win.set_current(other[0])
        for _ in range(60):
            if other[0].title() and not other[0].loading:
                break
            yield 100
        out["later"] = [asked, other[0].url().toString(), other[0].pending_url]
    # Python looks after what is made after the start as before (the start's own objects are set aside)
    class Ring:
        pass
    ring = Ring()
    ring.me = ring
    seen = weakref.ref(ring)
    del ring
    out["gc"] = [gc.isenabled(), gc.get_freeze_count(), seen() is not None, gc.collect() >= 1, seen() is None]
'''


def _restored(run_ike, tmp_path, session, shown, containers=None, **settings):
    boot = tmp_path / "boot_watched.py"
    boot.write_text(BOOT_WATCHED)
    settings = dict({"session": [session], "startup": "restore"}, **settings)
    if containers is not None:
        settings["ext_containers"] = True
    return run_ike(RESTORED, settings=settings, env={"IKE_T_SHOWN": shown},
                   command=[sys.executable, str(boot), str(APP)])


def _protected(seen):
    assert seen["interceptor"] is True and seen["engine"] is True, seen
    assert {"content", "content-2", "ike-consent"} <= set(seen["scripts"]), seen


def test_a_restored_session_asks_for_its_page_while_the_window_is_built(run_ike, tmp_path, pages):
    """The usual start. The tab the window shows is asked for before the bars and menus are
    built, with the request interceptor, the filter engine and the page scripts in place; it
    is asked for once; the other tabs wait until they are shown, as before."""
    base, hits = pages
    a, b, c = base + "a", base + "b", base + "c"
    session = {"workspaces": [{"name": "Main", "current": 1,
                               "tabs": [{"url": a, "title": "kept a"}, {"url": b, "title": "kept b"}, {"url": c}]}],
               "active": "Main", "groups": {}}
    out = _restored(run_ike, tmp_path, session, b, default_zoom=1.25)
    seen = out["seen"]
    assert seen[0]["url"] == b and seen[0]["window_built"] is False, seen[0]
    for s in seen:
        _protected(s)
    assert [s["url"] for s in seen] == [b], seen                # once, and nothing else at the start
    assert out["windows"] == 1 and out["early_left"] is None
    assert out["tabs"] == [[a, "", "", None], [None, b, "page b", None], [c, "", "", None]]
    assert out["shown"] == [1, b, "page b", True, None, 1.25, True]
    assert out["bar"].endswith("/b") and out["tab_text"] == "page b"
    assert out["views_alive"] == out["all_views"] == 3           # no view left over
    assert [t["url"] for t in out["session"]["workspaces"][0]["tabs"]] == [a, b, c]
    assert out["session"]["workspaces"][0]["current"] == 1
    assert out["later"] == [a, a, None]
    assert hits.count("/b") == 1 and hits.count("/a") == 1 and "/c" not in hits, hits
    enabled, frozen, alive, collected, gone = out["gc"]
    assert enabled is True and frozen > 10000 and alive is True and collected is True and gone is True, out["gc"]


def test_a_restored_session_with_workspaces_shows_the_right_tab(run_ike, tmp_path, pages):
    """The workspace in front and its tab; an older session (a list of addresses) too."""
    base, hits = pages
    a, b, c = base + "a", base + "b", base + "c"
    session = {"workspaces": [{"name": "Main", "current": 0, "tabs": [{"url": a}]},
                              {"name": "Empty", "current": 0, "tabs": []},
                              {"name": "Work", "current": 5, "tabs": [{"url": b}, {"url": ""}, {"url": c}]}],
               "active": "Work", "groups": {}}
    out = _restored(run_ike, tmp_path, session, c)
    seen = out["seen"]
    assert seen[0]["url"] == c and seen[0]["window_built"] is False, seen
    assert [s["url"] for s in seen] == [c]
    assert out["workspace"] == ["Work", ["Main", "Work"]] and out["early_left"] is None
    assert out["tabs"] == [[b, "", "", None], [None, c, "page c", None]]
    assert out["shown"][:5] == [1, c, "page c", True, None]
    assert out["views_alive"] == out["all_views"] == 3
    assert hits.count("/c") == 1 and "/a" not in hits

    hits.clear()
    out = _restored(run_ike, tmp_path, {"urls": [a, "", b], "current": 0}, a)
    seen = out["seen"]
    assert seen[0]["url"] == a and seen[0]["window_built"] is False and [s["url"] for s in seen] == [a], seen
    assert out["tabs"] == [[None, a, "page a", None], [b, "", "", None]] and out["shown"][:2] == [0, a]
    assert hits.count("/a") == 1 and out["later"] == [b, b, None]

    # every tab at once ("lazy_restore" off): the shown one first, each asked for once
    hits.clear()
    session = {"workspaces": [{"name": "Main", "current": 2, "tabs": [{"url": a}, {"url": b}, {"url": c}]}],
               "active": "Main"}
    out = _restored(run_ike, tmp_path, session, c, lazy_restore=False)
    seen = out["seen"]
    assert seen[0]["url"] == c and seen[0]["window_built"] is False, seen
    assert sorted(s["url"] for s in seen) == [a, b, c] and out["shown"][:3] == [2, c, "page c"]
    assert [hits.count(p) for p in ("/a", "/b", "/c")] == [1, 1, 1], hits


def test_a_restored_session_whose_tab_cannot_be_asked_for_early(run_ike, tmp_path, pages):
    """A tab of a container has its own profile: asked for when the window is built, as
    before, in that profile. The new tab page as the shown tab is asked for early."""
    base, hits = pages
    a, b = base + "a", base + "b"
    session = {"workspaces": [{"name": "Main", "current": 1,
                               "tabs": [{"url": a}, {"url": b, "container": "Lavoro"}]}], "active": "Main"}
    out = _restored(run_ike, tmp_path, session, b, containers=True)
    seen = out["seen"]
    assert [s["url"] for s in seen] == [b], seen
    assert seen[0]["window_built"] is True and seen[0]["own_profile"] is True, seen[0]
    _protected(seen[0])
    assert out["tabs"] == [[a, "", "", None], [None, b, "page b", "Lavoro"]]
    assert out["shown"][:5] == [1, b, "page b", True, None] and out["shown"][6] is False
    assert out["views_alive"] == out["all_views"] == 2 and out["early_left"] is None
    assert hits.count("/b") == 1 and hits.count("/a") == 1

    session = {"workspaces": [{"name": "Main", "current": 0, "tabs": [{"url": "ike:newtab"}, {"url": a}]}],
               "active": "Main"}
    out = _restored(run_ike, tmp_path, session, "ike:newtab")
    seen = out["seen"]
    assert seen[0]["url"] == "ike:newtab" and seen[0]["window_built"] is False, seen
    assert [s["url"] for s in seen] == ["ike:newtab"]
    assert out["tabs"][0][:2] == [None, "ike:newtab"] and out["tabs"][1][0] == a
    assert out["views_alive"] == out["all_views"] == 2


def test_the_shown_tab_of_a_session_is_found_as_the_window_finds_it():
    """session_shown (which page to ask for early) against odd sessions: the place it gives is
    the tab restore_session shows, or None (the page is then asked for as before)."""
    from ike.window import BrowserWindow
    shown = BrowserWindow.session_shown
    config = {"containers": [{"name": "Lavoro", "color": "#f67400"}]}

    def tabs(*urls):
        return [{"url": u} for u in urls]

    one = {"workspaces": [{"name": "Main", "current": 1, "tabs": tabs("x:a", "x:b", "x:c")}], "active": "Main"}
    assert shown(one, config) == (0, 1, "x:b")
    assert shown(dict(one, active="gone"), config) == (0, 1, "x:b")            # the last workspace
    assert shown({"workspaces": one["workspaces"]}, config) == (0, 1, "x:b")
    for current, place in ((-3, 0), (0, 0), (2, 2), (99, 2)):
        ws = [dict(one["workspaces"][0], current=current)]
        assert shown({"workspaces": ws}, config)[:2] == (0, place)
    ws = [dict(one["workspaces"][0])]
    del ws[0]["current"]
    assert shown({"workspaces": ws}, config) == (0, 0, "x:a")
    # tabs without an address and workspaces without tabs are not restored: the places count without them
    many = {"workspaces": [{"name": "A", "tabs": tabs("x:1")}, {"name": "B", "tabs": tabs("")},
                           {"name": "C", "current": 2, "tabs": tabs("x:2", "", "x:3", "x:4")}, {"name": "D", "tabs": []}],
            "active": "C"}
    assert shown(many, config) == (1, 2, "x:4")
    assert shown(dict(many, active="B"), config) == (1, 2, "x:4")              # not restored: the last one
    assert shown(dict(many, active="A"), config) == (0, 0, "x:1")
    # a workspace without a name is "Main"
    assert shown({"workspaces": [{"tabs": tabs("x:1")}, {"name": "W", "tabs": tabs("x:2")}], "active": "Main"},
                 config) == (0, 0, "x:1")
    # older sessions
    assert shown({"urls": ["x:a", "", "x:b"], "current": 1}, config) == (0, 1, "x:b")
    assert shown({"urls": ["x:a"]}, config) == (0, 0, "x:a")
    # not asked for early
    for odd in ({}, {"urls": []}, {"workspaces": []}, {"workspaces": [{"name": "A", "tabs": []}]},
                {"workspaces": [{"name": "A", "tabs": tabs("x:1")}, {"name": "A", "tabs": tabs("x:2")}], "active": "A"},
                {"workspaces": [{"name": "A", "tabs": [{"url": "x:1", "container": "Lavoro"}]}]},
                {"workspaces": [{"name": "A", "tabs": [{"url": 5}]}]},
                {"workspaces": [{"name": "A", "current": "1", "tabs": tabs("x:1", "x:2")}]},
                {"workspaces": 5}, {"workspaces": [5]}, {"workspaces": [{"name": "A", "tabs": [5]}]},
                None, [], "session", 5):
        assert shown(odd, config) is None, odd
    # a container that is no longer one: an ordinary tab
    assert shown({"workspaces": [{"name": "A", "tabs": [{"url": "x:1", "container": "Gone"}]}]},
                 config) == (0, 0, "x:1")


# --- the start itself ----------------------------------------------------------

def test_qt_is_not_asked_twice_to_follow_the_system(monkeypatch):
    """At the start Qt already follows the system's colours: asking again made it read the
    desktop's theme and style every widget once more. A choice of light or dark is asked for
    as before, and so is "as the system" after the start (the user changes the setting)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QGuiApplication

    from ike import icons
    app = _qt()
    scheme = Qt.ColorScheme

    class Hints:
        def __init__(self, now):
            self.now, self.asked = now, []

        def colorScheme(self):
            return self.now

        def setColorScheme(self, wanted):
            self.asked.append(wanted)

    def asked(choice, now, first):
        hints = Hints(now)
        monkeypatch.setattr(QGuiApplication, "styleHints", staticmethod(lambda: hints))
        icons.apply_scheme({"ui_scheme": choice, "theme": ""}, first=first)
        return hints.asked

    from ike import themes
    monkeypatch.setattr(themes, "current", lambda config: None)
    for now in (scheme.Unknown, scheme.Light, scheme.Dark):
        assert asked("system", now, True) == []
        assert asked("system", now, False) == [scheme.Unknown]
    for first in (True, False):
        assert asked("dark", scheme.Light, first) == [scheme.Dark]
        assert asked("dark", scheme.Unknown, first) == [scheme.Dark]
        assert asked("light", scheme.Dark, first) == [scheme.Light]
        assert asked("light", scheme.Light, first) == []
        assert asked("dark", scheme.Dark, first) == []
    del app


def test_the_start_sets_aside_only_what_it_made():
    """main() stops Python's search for garbage until the application object is made, sets
    aside what exists then and starts the search again: in this order, before any window."""
    import ast
    source = (APP / "ike" / "app.py").read_text("utf-8")
    main = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "main")
    calls = {}
    for node in ast.walk(main):
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name in ("gc.disable", "gc.freeze", "gc.enable", "IkeApp", "ike.start", "QApplication"):
                calls.setdefault(name, []).append(node.lineno)
    assert all(len(calls[n]) == 1 for n in ("gc.disable", "gc.freeze", "gc.enable", "IkeApp")), calls
    assert (calls["gc.disable"][0] < min(calls["QApplication"]) < calls["IkeApp"][0] < calls["gc.freeze"][0]
            < calls["gc.enable"][0] < min(calls["ike.start"])), calls
    # whatever happens while the application object is made, the search starts again
    tries = [n for n in ast.walk(main) if isinstance(n, ast.Try)
             and any(isinstance(c, ast.Call) and ast.unparse(c.func) == "IkeApp" for b in n.body for c in ast.walk(b))]
    assert len(tries) == 1
    final = [ast.unparse(c.func) for s in tries[0].finalbody for c in ast.walk(s) if isinstance(c, ast.Call)]
    assert "gc.freeze" in final and "gc.enable" in final, final
    assert gc.isenabled()                    # and this test process was never touched by it


def test_the_resources_window_loads_its_widgets_when_it_opens():
    """ike.resources is loaded at every start for its monitor; the widgets of its window
    (opened rarely) are not named at the top of the module any more."""
    import ast
    tree = ast.parse((APP / "ike" / "resources.py").read_text("utf-8"))
    top = [a.name for n in tree.body if isinstance(n, ast.ImportFrom) and n.module == "PyQt6.QtWidgets" for a in n.names]
    assert top == ["QDialog"], top
    assert not [n for n in tree.body if isinstance(n, ast.ImportFrom) and n.module == "uistyle"]


# --- page loads: what the translation offer needs, kept --------------------------

def _fresh_trigrams(langdetect, folder):
    """As a new start: nothing in memory, the kept copy in `folder`."""
    langdetect._ranks.cache_clear()
    langdetect._kept.update(folder=None, langs={}, changed=False)


def test_the_languages_trigrams_are_kept_and_are_the_same(tmp_path, monkeypatch):
    """The first page of a session that does not say its language had every language pack read
    and counted in the interface's thread (about 0.2 s). The trigrams are kept: the same ones in
    the same order, the same language found, no pack read at the next start; another pack, another
    sample or a damaged copy is counted again."""
    import shutil

    from ike import langdetect
    from ike.features import translation_sources
    monkeypatch.setattr(langdetect, "_keep_folder", lambda: tmp_path / "cache")
    languages = sorted(translation_sources())
    assert len(languages) > 40 and {"en", "it", "de", "ru", "ja"} <= set(languages)
    _fresh_trigrams(langdetect, tmp_path)
    fresh = {lang: langdetect._top_trigrams(lang) for lang in languages}
    assert all(0 < len(grams) <= 400 and len(set(grams)) == len(grams) for grams in fresh.values())

    def found():
        return {lang: langdetect.detect_language("", langdetect.SAMPLES[lang], languages)
                for lang in languages if lang in langdetect.SAMPLES}

    first = found()
    assert sum(1 for lang, got in first.items() if got == lang) > len(first) * 0.9, first
    kept_file = tmp_path / "cache" / "language-trigrams.json"
    kept = json.loads(kept_file.read_text())
    latin = [lang for lang in languages if lang not in langdetect._NOT_LATIN]
    assert set(latin) <= set(kept) and all(kept[lang]["grams"] == fresh[lang] for lang in kept)
    assert sorted(p.name for p in kept_file.parent.iterdir()) == ["language-trigrams.json"]
    # the next start: read back, nothing counted, the same answers and the same ranks
    counted = []
    real = langdetect._top_trigrams
    monkeypatch.setattr(langdetect, "_top_trigrams", lambda lang: counted.append(lang) or real(lang))
    _fresh_trigrams(langdetect, tmp_path)
    assert found() == first and counted == []
    for lang in latin:
        assert langdetect._ranks(lang) == {gram: rank for rank, gram in enumerate(fresh[lang])}, lang
    assert counted == []
    # another pack (an update of I.K.E.) or another sample: that language is counted again, only it
    packs = tmp_path / "packs"
    shutil.copytree(langdetect._PACKS, packs)
    monkeypatch.setattr(langdetect, "_PACKS", packs)
    _fresh_trigrams(langdetect, tmp_path)
    found()
    assert sorted(counted) == sorted(set(kept)), "kept by the pack's own file"
    del counted[:]
    pack = packs / "de.json"
    strings = json.loads(pack.read_text("utf-8"))
    strings["strings"] = {key: "zzq " + value if isinstance(value, str) else value
                          for key, value in strings["strings"].items()}
    pack.write_text(json.dumps(strings), "utf-8")
    _fresh_trigrams(langdetect, tmp_path)
    found()
    assert counted == ["de"] and "zzq" in langdetect._ranks("de")
    del counted[:]
    monkeypatch.setitem(langdetect.SAMPLES, "it", langdetect.SAMPLES["it"] + " Altre parole ancora.")
    _fresh_trigrams(langdetect, tmp_path)
    found()
    assert counted == ["it"]
    # damaged copies: counted again, never used
    good = json.loads(kept_file.read_text())
    for bad in ("", "[1, 2]", "{", json.dumps(dict(good, fr=5)), json.dumps(dict(good, fr={"from": good["fr"]["from"]})),
                json.dumps(dict(good, fr=dict(good["fr"], grams=good["fr"]["grams"] + ["toolong"]))),
                json.dumps(dict(good, fr=dict(good["fr"], grams=good["fr"]["grams"][:5] * 2))),
                json.dumps(dict(good, fr=dict(good["fr"], grams=[1, 2, 3]))),
                json.dumps(dict(good, fr=dict(good["fr"], grams="abc")))):
        kept_file.write_text(bad)
        del counted[:]
        _fresh_trigrams(langdetect, tmp_path)
        assert langdetect._ranks("fr") == {gram: rank for rank, gram in enumerate(real("fr"))}, bad[:40]
        assert "fr" in counted, bad[:40]
    # a folder that cannot be written: the language all the same
    monkeypatch.setattr(langdetect, "_keep_folder", lambda: tmp_path / "packs" / "de.json" / "no")
    _fresh_trigrams(langdetect, tmp_path)
    assert langdetect.detect_language("", langdetect.SAMPLES["fr"], languages) == "fr"
    # a page that says its language never needs any of it
    del counted[:]
    _fresh_trigrams(langdetect, tmp_path)
    assert langdetect.detect_language("pt-BR", langdetect.SAMPLES["fr"], languages) == "pt-BR" and counted == []
    langdetect._ranks.cache_clear()
    langdetect._kept.update(folder=None, langs={}, changed=False)


def test_the_catalogues_languages_are_read_once(tmp_path, monkeypatch):
    """The translation catalogue was read and checked whole after every page load, for the list
    of languages it translates from: read once now, again when its file or its reader changes."""
    from ike import features, translatehw
    monkeypatch.setattr(features, "_sources", {})
    real = translatehw.load_catalog
    assert features.translation_sources() == frozenset(model["source"] for model in real()["models"])
    calls = []
    copy = tmp_path / "catalog.json"
    copy.write_bytes(translatehw.CATALOG.read_bytes())

    def reader():
        calls.append(1)
        return real(copy)
    monkeypatch.setattr(translatehw, "CATALOG", copy)
    monkeypatch.setattr(translatehw, "load_catalog", reader)
    first = features.translation_sources()
    assert features.translation_sources() is first and features.translation_sources() is first and calls == [1]
    assert "it" in first and isinstance(first, frozenset)
    # another catalogue in the file (an update): read again
    catalog = json.loads(copy.read_text())
    catalog["models"] = [model for model in catalog["models"] if model["source"] != "it"]
    copy.write_text(json.dumps(catalog))
    _later(copy)
    second = features.translation_sources()
    assert "it" not in second and second == first - {"it"} and calls == [1, 1]
    assert features.translation_sources() is second and calls == [1, 1]
    # a catalogue that cannot be used: no language, and looked at again the next time
    copy.write_text("{")
    _later(copy)
    assert features.translation_sources() == frozenset() and features.translation_sources() == frozenset()
    assert len(calls) == 4
    copy.write_text(json.dumps(catalog))
    _later(copy)
    assert features.translation_sources() == second
    # a reader put in its place (as the tests of the translation do): asked, not the kept answer
    monkeypatch.setattr(translatehw, "load_catalog", lambda: {"models": [{"source": "xx"}]})
    assert features.translation_sources() == frozenset({"xx"})


LOADS = r'''
def steps(ike, qapp, out):
    import os
    from PyQt6.QtCore import QUrl
    from ike import translatehw
    calls = []
    real = translatehw.load_catalog
    def reader(*a, **k):
        calls.append(1)
        return real(*a, **k)
    translatehw.load_catalog = reader
    win = ike.windows[0]
    view = win.current_view()
    base = os.environ["IKE_T_BASE"]
    seen = []
    for name in ("en", "it", "en", "said", "it"):
        view.load(QUrl(base + name))
        for _ in range(100):
            yield 100
            if not view.loading and view.url().toString().endswith("/" + name) and view.title() == "page " + name:
                break
        for _ in range(40):
            if getattr(view, "_ike_translation_language", ""):
                break
            yield 50
        seen.append([name, getattr(view, "_ike_translation_language", None)])
    out["seen"] = seen
    out["calls"] = len(calls)
'''


class _Texts(BaseHTTPRequestHandler):
    TEXT = {"en": ("", "This is a short description of the article. Find out more about the latest news and "
                       "information on our website. You can read the entire story or share it with your friends. "),
            "it": ("", "Questa è una breve descrizione dell'articolo. Scopri le ultime notizie e tutte le informazioni "
                       "sul nostro sito. Puoi leggere il testo completo e condividerlo con i tuoi amici. "),
            "said": (' lang="de"', "Some words that say little. ")}

    def do_GET(self):
        name = self.path.strip("/")
        lang, text = self.TEXT.get(name, ("", "nothing"))
        body = ('<!doctype html><html%s><head><meta charset="utf-8"><title>page %s</title></head>'
                "<body><main><p>%s</p></main></body></html>" % (lang, name, text * 4)).encode("utf-8")
        self.send_response(200 if name in self.TEXT else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def test_page_loads_find_the_language_without_reading_the_catalogue_again(run_ike, tmp_path):
    """In the real browser: five pages loaded, the language of each found as before (from its
    text, or as the page says), the catalogue read once."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Texts)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        out = run_ike(LOADS, env={"IKE_T_BASE": "http://127.0.0.1:%d/" % server.server_address[1]}, timeout=120)
    finally:
        server.shutdown()
    assert out["seen"] == [["en", "en"], ["it", "it"], ["en", "en"], ["said", "de"], ["it", "it"]], out["seen"]
    assert out["calls"] == 1, out["calls"]
