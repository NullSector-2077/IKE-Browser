"""The toolbar's panels never cut a text (the owner: the broom's panel cut its
switches' texts).

Every panel of a toolbar button (the broom's, the zoom's, the downloads', the
dark mode's) and the shield's panel is opened in every language I.K.E. ships,
with the desktop's font and with a bigger one (as a desktop with larger
text): no switch, button or one-line text is narrower than its text, and the
site's name in the broom's panel is shown whole, a long one too, unless the
panel is as wide as it may be (panelkit.fit_width: a panel grows with its
longest line; a name that still does not fit is shortened in its middle,
whole in its tooltip).
"""

import http.server
import json
import threading

import pytest

STEPS = r'''
import json
from PyQt6.QtCore import QPoint, QUrl
from PyQt6.QtWidgets import QAbstractButton, QLabel

LONG_SITE = "ilfattoquotidiano.it"            # a long real site name

def cut(panel, ElideLabel):
    bad = []
    for w in panel.findChildren(QAbstractButton) + panel.findChildren(QLabel):
        if isinstance(w, ElideLabel):
            if w.isVisibleTo(panel) and w.full and w.text() != w.full:
                bad.append(["shortened", w.full, w.text()])
            continue
        if not w.isVisibleTo(panel) or not w.text():
            continue
        if isinstance(w, QLabel) and w.wordWrap():
            continue
        if w.sizeHint().width() > w.width() + 1:
            bad.append([type(w).__name__, w.text(), w.sizeHint().width(), w.width()])
    return bad

def steps(ike, qapp, out):
    from ike import i18n
    from ike.panelkit import ElideLabel
    from ike.shieldpanel import ShieldPanel
    win = ike.windows[0]
    win.resize(1400, 900)
    win.show()
    v = win.current_view()
    done = {}
    v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
    v.load(QUrl(URL))
    for _ in range(400):
        if "ok" in done:
            break
        yield 25
    yield 300
    factories = {"clean": "_clean_factory", "zoom": "_zoom_factory", "downloads": "_downloads_factory",
                 "dark": "_dark_factory"}
    res = {}
    codes = sorted(p.stem for p in i18n.shipped_dir().glob("*.json")) + ["en"]
    for code in codes:
        i18n.setup(code)
        win.__dict__["_panels"] = {}            # each panel made again, in this language
        for key, f in factories.items():
            menu, panel, scroll, wa = win._panel_popup(key, getattr(type(win), f))
            panel.refresh()
            win.fit_panel(key, place=False)
            menu.popup(win.mapToGlobal(QPoint(200, 80)))
            yield 60
            bad = cut(panel, ElideLabel)
            if key == "clean":
                panel.host.set_full(LONG_SITE)
                panel._fit_width()
                win.fit_panel(key, place=True)
                yield 30
                more = cut(panel, ElideLabel)
                from ike.panelkit import WIDTH
                if panel.width() >= 2 * WIDTH:  # as wide as it may be: the name shortens (whole in its tooltip)
                    more = [b for b in more if b[0] != "shortened"]
                bad += more
            if bad:
                res.setdefault(code, {})[key] = bad
            menu.close()
            yield 20
        old = win.shield_panel
        panel = win.shield_panel = ShieldPanel(win)
        panel.refresh()
        panel.resize(panel.sizeHint())
        panel.show()
        yield 40
        bad = cut(panel, ElideLabel)
        if bad:
            res.setdefault(code, {})["shield"] = bad
        panel.hide()
        win.shield_panel = old
    out["cut"] = json.dumps(res, ensure_ascii=False)
    out["languages"] = len(codes)
'''


@pytest.fixture
def page():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"<!doctype html><title>t</title><p>page<script>document.cookie='a=1'</script>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % srv.server_address[1]
    srv.shutdown()


@pytest.mark.parametrize("font", ["desktop", "bigger"])
def test_no_panel_cuts_a_text_in_any_language(run_ike, page, font):
    env = {"QT_FONT_DPI": "144"} if font == "bigger" else {}
    out = run_ike("URL = %r\n" % page + STEPS, settings={"shield_level": "strict"}, env=env, timeout=600)
    assert out["languages"] > 50, out["languages"]
    assert json.loads(out["cut"]) == {}, out["cut"][:4000]
