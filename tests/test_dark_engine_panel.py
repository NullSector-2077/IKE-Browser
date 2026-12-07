"""The I.K.E. Dark Engine in the browser (1.1.28): its own panel under the
toolbar's Dark mode button, its look given to the open pages without loading
them again, its choice and options in Settings (1.1.30: Dark Reader is no longer
part of I.K.E.; with Chromium's own dark mode the panel's look is greyed)."""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

PAGE = ("<!doctype html><html><head><title>p</title><style>body{background:#ffffff;color:#222}"
        ".box{background:#f4f4f4;height:60px}</style></head><body><div class='box'>Box</div>"
        "<p>Text of the page.</p></body></html>")


@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            data = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


STEPS = JS + r'''
SITE = "__SITE__"
SHOT = __SHOT__
READ = "JSON.stringify([getComputedStyle(document.body).backgroundColor, window.__ikeMarker || null])"

def steps(ike, qapp, out):
    win = ike.windows[0]
    a = win.current_view()
    yield from load(a, SITE + "/a")
    b = win.add_tab(SITE + "/b", background=True)
    yield 2500
    win.set_current(a)
    for v in (a, b):
        yield from js(v, "window.__ikeMarker = 'kept'")
    out["start"] = json.loads((yield from js(a, READ)))
    win.show_dark_panel()
    yield 400
    panel = win.dark_panel
    out["panel"] = type(panel).__name__
    out["title"] = panel.title.text()
    out["master"] = panel.master.isChecked()
    if SHOT:
        panel.grab().save(SHOT)
    # a style chosen: kept, and every open page takes it without loading again
    panel.cards._choose(2)
    yield 800
    out["style"] = ike.config["dark_engine_look"]["style"]
    out["warm_a"] = json.loads((yield from js(a, READ)))
    out["warm_b"] = json.loads((yield from js(b, READ)))
    # a slider moved: this tab at once, the others when it is let go
    s = panel.sliders["depth"]
    s.setSliderDown(True)
    s.setValue(95)
    yield 700
    out["during_a"] = json.loads((yield from js(a, READ)))
    out["during_b"] = json.loads((yield from js(b, READ)))
    s.setSliderDown(False)
    yield 700
    out["after_b"] = json.loads((yield from js(b, READ)))
    out["depth"] = ike.config["dark_engine_look"]["depth"]
    win.dark_menu.hide()
    yield 200
    # Settings: the engine by its name, with its own options
    dlg = ike.show_settings(win)
    yield 300
    out["methods"] = [dlg.dark_engine.itemText(i) for i in range(dlg.dark_engine.count())]
    out["method"] = dlg.dark_engine.currentData()
    out["dlg_style"] = dlg.de_style.currentData()
    dlg.close()
    # Chromium's own dark mode chosen: the same panel, its look greyed with a note
    ike.set_dark_mode("on", win, "engine")
    yield 1500
    win.show_dark_panel()
    yield 300
    out["panel_chromium"] = [type(win.dark_panel).__name__, win.dark_panel.cards.isEnabled(),
                             win.dark_panel.note.isVisible(), win.dark_panel.master.isEnabled()]
    win.dark_menu.hide()
'''


def test_engine_panel_looks_and_settings(run_ike, site, tmp_path):
    shot = os.environ.get("IKE_PANEL_SHOT", "")
    out = run_ike(STEPS.replace("__SITE__", site).replace("__SHOT__", json.dumps(shot)),
                  settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=180)
    assert out["panel"] == "EnginePanel" and out["title"] == "I.K.E. Dark Engine" and out["master"], out
    assert out["start"][0] == "rgb(24, 26, 27)", out                     # Graphite: Dark Reader's own grey
    assert out["style"] == "warm", out
    assert out["warm_a"][0] == out["warm_b"][0] != out["start"][0], json.dumps(out)   # every open page, warm
    assert out["warm_a"][1] == out["warm_b"][1] == "kept", out            # nothing loaded again
    assert out["during_a"][0] != out["warm_a"][0], out                    # this tab at once
    assert out["during_b"][0] == out["warm_b"][0], out                    # the other one: not yet
    assert out["after_b"][0] == out["during_a"][0], out                   # let go: the other one too
    assert out["depth"] == 95, out
    assert "I.K.E. Dark Engine" in out["methods"] and out["method"] == "ike" and out["dlg_style"] == "warm", out
    assert not any("Dark Reader" in m for m in out["methods"]), out       # 1.1.30: no Dark Reader
    assert out["panel_chromium"] == ["EnginePanel", False, True, True], out


def test_the_hidden_switch_of_the_experiment_becomes_the_choice(run_ike, site):
    out = run_ike(JS + '''
def steps(ike, qapp, out):
    yield 300
    out["engine"] = ike.config["dark_engine"]
    out["flag"] = ike.config.get("dark_engine_experiment", "gone")
    out["look"] = ike.config["dark_engine_look"]
''', settings={"dark_mode": "on", "dark_engine": "reader", "dark_engine_experiment": True,
               "dark_engine_look": {"style": "nope", "depth": 999}})
    assert out["engine"] == "ike" and out["flag"] == "gone", out
    assert out["look"]["style"] == "graphite" and out["look"]["depth"] == 100, out


PARTS = JS + r'''
SITE = "__SITE__"
from PyQt6.QtWidgets import QAbstractButton, QFrame, QLabel, QSlider


def part(w):
    """A widget of the panel as the user meets it: its kind, its text, what names it for a screen reader."""
    if isinstance(w, QSlider):
        return ["slider", w.minimum(), w.maximum(), w.singleStep(), w.pageStep(), w.accessibleName()]
    if isinstance(w, QLabel):
        return ["label", w.text(), w.buddy() is not None and (w.buddy().accessibleName() or type(w.buddy()).__name__)]
    if isinstance(w, QAbstractButton):
        return [type(w).__name__, w.text(), w.toolTip(), w.accessibleName()]
    if isinstance(w, QFrame) and w.frameShape() == QFrame.Shape.HLine:
        return "line"
    return type(w).__name__


def parts(lay):
    out = []
    for i in range(lay.count()):
        it = lay.itemAt(i)
        if it.widget() is not None:
            out.append(part(it.widget()))
        elif it.layout() is not None:
            out.append(parts(it.layout()))
    return out


def steps(ike, qapp, out):
    from ike import darkengine
    win = ike.windows[0]
    yield from load(win.current_view(), SITE + "/a")
    win.show_dark_panel()
    yield 400
    panel = win.dark_panel
    out["parts"] = parts(panel.layout())
    out["site"] = [panel.site_label.text(), panel.site.isEnabled(), panel.site.isChecked()]
    panel.site.click()
    yield 300
    out["site_on"] = [panel.site.isChecked(), ike.shields.dark_for("127.0.0.1")]
    before = panel.detect.isChecked()
    panel.detect.click()
    yield 300
    out["detect"] = [before, panel.detect.isChecked(), ike.config["dark_engine_look"]["detect"]]
    told = []
    every_page = ike.engine_look_changed
    ike.engine_look_changed = lambda: told.append("every page") or every_page()
    panel.sliders["text"].setValue(70)
    yield 900                                     # moved with the keys: kept after a pause
    out["text"] = [panel.values["text"].text(), ike.config["dark_engine_look"]["text"], list(told)]
    panel.reset.click()
    yield 300
    out["reset"] = [ike.config["dark_engine_look"] == darkengine.LOOK, panel.values["text"].text()]
    opened = []
    win.open_dark_settings = lambda: opened.append("settings")
    panel.settings.click()
    yield 200
    out["settings"] = [opened, win.dark_menu.isVisible()]
    win.show_dark_panel()
    yield 300
    panel.master.click()
    yield 800
    out["master_off"] = [ike.config["dark_mode"], win.dark_panel.master.isChecked()]
'''


def test_the_panel_parts_and_what_each_one_does(run_ike, site):
    """The panel's rows in their order, each control with its name for the screen reader; this
    site, sites dark already, a slider moved with the keys, Reset, the Settings link and the
    switch for every site. 1.2.0: written before the panel's constructor was split."""
    out = run_ike(PARTS.replace("__SITE__", site), settings={"dark_mode": "on", "dark_engine": "ike"},
                  timeout=120)
    assert out["parts"] == [
        [["label", "", False], ["label", "I.K.E. Dark Engine", False], ["Switch", "", "On everywhere", "On everywhere"]],
        ["label", "I.K.E.'s own dark mode: light and fast", False],
        [["label", "This site: 127.0.0.1", "On for this site"], ["Switch", "", "On for this site", "On for this site"]],
        "line",
        ["label", "Style", "Style"],
        "StyleCards",
        [["label", "Background depth", "Background depth"], ["slider", 0, 100, 1, 10, "Background depth"],
         ["label", "50%", False],
         ["label", "Text brightness", "Text brightness"], ["slider", 0, 100, 1, 10, "Text brightness"],
         ["label", "50%", False],
         ["label", "Dim pictures", "Dim pictures"], ["slider", 0, 60, 1, 10, "Dim pictures"],
         ["label", "0%", False]],
        [["label", "Leave sites that are dark already as they are", "Leave sites that are dark already as they are"],
         ["Switch", "", "", "Leave sites that are dark already as they are"]],
        [["label", "The style is the I.K.E. Dark Engine's: Chromium's own dark mode has none", False],
         ["QPushButton", "Reset", "Style, depth, text and pictures back to their defaults", ""]],
        "line",
        ["QPushButton", "Dark mode settings…", "", ""],
    ], json.dumps(out["parts"])
    assert out["site"] == ["This site: 127.0.0.1", True, True], out          # on everywhere: on here too
    assert out["site_on"] == [False, False], out                             # this site alone off
    assert out["detect"] == [True, False, False], out                       # left as they are: now not
    assert out["text"] == ["70%", 70, ["every page"]], out
    assert out["reset"][0] is True and out["reset"][1] != "70%", out
    assert out["settings"] == [["settings"], False], out
    assert out["master_off"] == ["off", False], out
