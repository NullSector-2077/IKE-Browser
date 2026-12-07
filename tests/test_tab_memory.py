"""I.K.E. Memory Engine (1.1.37, ike/tabmemory.py): a background tab is
suspended only where the engine agrees, and memory pressure is read from the
kernel's own figures.

Pages are served locally. Each check of the engine's advice runs on the real
Qt WebEngine: typed text, a page related to an open pop-up, a plain page."""

import http.server
import threading

import pytest

PAGES = {
    "/plain": b"<!doctype html><title>plain</title><p>plain page</p>",
    "/form": b"<!doctype html><title>form</title><form action=/plain><input id=t autofocus "
             b"style='width:300px;height:40px'><input id=u></form>",
    "/editor": b"<!doctype html><title>editor</title><div id=e contenteditable "
               b"style='width:400px;height:100px;border:1px solid'></div>",
    "/opener": b"<!doctype html><title>opener</title>"
               b"<a id=l href='/plain?popup' target=_blank rel=opener "
               b"style='display:block;width:400px;height:200px'>open</a>",
    "/links": b"<!doctype html><title>links</title>"
              b"<a href='/plain?mid' style='display:block;width:400px;height:100px'>a link</a>"
              b"<button onclick=\"window.open('/plain?signin')\" "
              b"style='display:block;width:400px;height:100px'>sign in</button>",
}


@pytest.fixture
def server():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = PAGES.get(self.path.split("?")[0], PAGES["/plain"])
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd.server_address[1]
    httpd.shutdown()


def test_memory_short_reads_the_kernel(tmp_path):
    """Less than a tenth available: short; less than a fifth: short only while
    tasks really wait for memory (PSI); no PSI file: as before 1.1.37."""
    from ike.tabmemory import memory_short, psi_some_avg10
    mem = tmp_path / "meminfo"
    psi = tmp_path / "pressure"

    def info(avail):
        mem.write_text("MemTotal:       16000000 kB\nMemFree:  100 kB\nMemAvailable:    %d kB\n" % avail)

    psi.write_text("some avg10=25.50 avg60=10.00 avg300=2.00 total=123\n"
                   "full avg10=3.00 avg60=1.00 avg300=0.10 total=45\n")
    assert psi_some_avg10(str(psi)) == 25.5
    assert psi_some_avg10(str(tmp_path / "none")) is None
    info(1000000)                                   # 6 %: short whatever the pressure
    assert memory_short(str(mem), str(tmp_path / "none"))
    info(2400000)                                   # 15 %: short only with real waits
    assert memory_short(str(mem), str(psi))
    assert not memory_short(str(mem), str(tmp_path / "none"))
    psi.write_text("some avg10=0.40 avg60=0.10 avg300=0.00 total=1\n")
    assert not memory_short(str(mem), str(psi))
    info(8000000)                                   # half free: never, even under pressure
    psi.write_text("some avg10=90.00 avg60=50.00 avg300=20.00 total=1\n")
    assert not memory_short(str(mem), str(psi))
    assert not memory_short(str(tmp_path / "none")) and not memory_short("/dev/null")


def test_pressure_order_prefers_a_whole_process():
    """Under pressure a tab that frees its whole page process comes before one
    sharing it; within each group, the one left alone longest first."""
    from ike.tabmemory import pressure_order
    a, b, c, d = "a", "b", "c", "d"
    pids = {a: 10, b: 11, c: 11, d: 12}             # b and c share one process
    cands = [(100, None, b), (200, None, a), (300, None, d), (50, None, c)]
    got = [v for _t, _w, v in pressure_order(cands, [a, b, c, d], pids.get)]
    assert got == [a, d, c, b], got


GONE = "wrapped C/C++ object of type WebPage has been deleted"      # what Qt raises for a closed tab


class _Page:
    """A page that goes away while the engine is asked about it."""

    def __init__(self, view, profile_gone=False):
        from ike.tabmemory import _LS
        self.view, self.profile_gone, self.state = view, profile_gone, _LS.Active

    def recentlyAudible(self):
        return False

    def lifecycleState(self):
        return self.state

    def setLifecycleState(self, state):
        self.state = state

    def recommendedState(self):
        self.view.gone = True
        raise RuntimeError(GONE)

    def profile(self):
        if self.profile_gone:
            raise RuntimeError(GONE)


class _View:
    gone = False

    def __init__(self, **page):
        self._page = _Page(self, **page)

    def page(self):
        if self.gone:
            raise RuntimeError(GONE)
        return self._page

    def url(self):
        from PyQt6.QtCore import QUrl
        return QUrl("https://example.com/")


def test_a_page_closed_while_it_is_judged():
    """A tab closed between the freeze and the engine's advice: it is not
    unloaded, nothing is raised, and a capture that cannot be read counts as
    one (the tab is kept)."""
    from ike.tabmemory import capturing, discard
    view = _View()
    assert discard(view) is False and view.gone
    assert capturing(_View(profile_gone=True)) is True


def test_suspension_asks_the_engine(run_ike, server):
    """A background tab with text typed in it (a form, an editor as in web
    mail), or the opener of a pop-up still open, is not unloaded (the editor's
    text, or the pop-up's way back, would be lost; measured on 1.1.36: an
    editor's draft was empty after the tab came back) and keeps running; a
    plain one never shown is unloaded at once, as before."""
    out = run_ike("""
        import time
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        from PyQt6.QtWebEngineCore import QWebEnginePage
        LS = QWebEnginePage.LifecycleState

        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            p = %(p)d
            plain = win.add_tab("http://127.0.0.1:%%d/plain" %% p, background=True)
            form = win.add_tab("http://127.0.0.1:%%d/form" %% p)
            yield 2500
            target = form.focusProxy() or form
            QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(100, 20))
            yield 200
            QTest.keyClicks(target, "half a message")
            QTest.keyClick(target, Qt.Key.Key_Tab)          # out of the field: its change is sent
            yield 500
            res = {}
            form.page().runJavaScript("document.getElementById('t').value", 0, lambda r: res.setdefault("v", r))
            for _ in range(100):
                if "v" in res:
                    break
                yield 20
            out["typed_before"] = res.get("v")
            editor = win.add_tab("http://127.0.0.1:%%d/editor" %% p)
            yield 2500
            target = editor.focusProxy() or editor
            QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(60, 25))
            yield 200
            QTest.keyClicks(target, "a draft in an editor")
            yield 300
            QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(600, 400))         # out of the editor before leaving the tab
            yield 500
            opener = win.add_tab("http://127.0.0.1:%%d/opener" %% p)
            yield 2500
            target = opener.focusProxy() or opener
            n = len(win.all_views())
            QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(100, 100))
            for _ in range(100):
                if len(win.all_views()) > n:
                    break
                yield 50
            yield 2000
            popup = [v for v in win.all_views() if "popup" in v.url().toString()]
            out["popup"] = bool(popup)
            if popup:
                win.set_current(popup[0])        # the opener goes to the background
            yield 1000
            old = time.time() - 7200
            for v in (plain, form, editor, opener):
                v.last_active = old
            out["recommended"] = {k: v.page().recommendedState().name
                                  for k, v in (("plain", plain), ("form", form), ("opener", opener))}
            out["first"] = {k: bool(v.sleeping) for k, v in (("plain", plain),)} if win.sleep_inactive(60) else {}
            yield 1000
            win.sleep_inactive(60)                  # a second check changes nothing
            yield 500
            out["sleeping"] = {k: bool(v.sleeping) for k, v in (("plain", plain), ("form", form),
                                                                ("editor", editor), ("opener", opener))}
            out["state"] = {k: v.page().lifecycleState().name for k, v in (("form", form), ("opener", opener))}
            res = {}
            form.page().runJavaScript("document.getElementById('t').value", 0, lambda r: res.setdefault("v", r))
            for _ in range(100):
                if "v" in res:
                    break
                yield 20
            out["typed"] = res.get("v")
            res = {}
            editor.page().runJavaScript("document.getElementById('e').textContent", 0,
                                        lambda r: res.setdefault("v", r))
            for _ in range(100):
                if "v" in res:
                    break
                yield 20
            out["draft"] = res.get("v")
    """ % {"p": server})
    assert out["popup"] is True, out
    assert out["first"] == {"plain": True}, out
    assert out["sleeping"] == {"plain": True, "form": False, "editor": False, "opener": False}, out
    assert out["state"] == {"form": "Active", "opener": "Active"}, out
    assert out["typed"] == "half a message", out
    assert out["draft"] == "a draft in an editor", out


def test_links_opened_from_a_tab(run_ike, server):
    """Qt puts a tab opened with the middle button in its opener's group, and
    the engine then wants both running for ever; I.K.E. suspends them (no page
    can reach the other). A window opened by the page's script (a sign-in
    window: it has an opener) and the tab that opened it stay."""
    out = run_ike("""
        import time
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest

        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            p = %(p)d
            src = win.add_tab("http://127.0.0.1:%%d/links" %% p)
            yield 2500
            t = src.focusProxy() or src
            QTest.mouseClick(t, Qt.MouseButton.MiddleButton, Qt.KeyboardModifier.NoModifier, QPoint(100, 50))
            yield 2500
            other = win.add_tab("http://127.0.0.1:%%d/links?2" %% p)
            yield 2500
            t = other.focusProxy() or other
            QTest.mouseClick(t, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(100, 150))
            yield 3000
            last = win.add_tab("http://127.0.0.1:%%d/plain?last" %% p)
            yield 2000
            views = {v.url().toString().split("/")[-1]: v for w in ike.windows for v in w.all_views()}
            out["advice"] = {k: v.page().recommendedState().name for k, v in views.items()}
            old = time.time() - 7200
            for v in views.values():
                if v is not last:
                    v.last_active = old
            for _ in range(3):                    # the first check asks the pages, the next ones act
                for w in ike.windows:
                    w.sleep_inactive(60)
                yield 1000
            out["slept"] = {k: bool(v.sleeping) for k, v in views.items()}
    """ % {"p": server})
    slept = out["slept"]
    assert out["advice"].get("links") == "Active" and out["advice"].get("plain?mid") == "Active", out
    assert slept["links"] is True and slept["plain?mid"] is True, out          # middle button: suspended
    assert slept["links?2"] is False and slept["plain?signin"] is False, out   # opener and its window: kept
