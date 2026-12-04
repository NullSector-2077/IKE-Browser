"""The opt-in Cyber Effects (1.1.43, redrawn in 1.1.44: ike/cybereffects.py).

1.1.44 (the owner: "fanno schifo e pieni di difetti"): each effect is one stroke of I.K.E.'s
circuit drawn on its own element (a ring round a tab or a button, two lights meeting round the
star, a line wiping the page...), not a small picture over the middle of something; nothing
changes what the browser says or does (the clear-site message keeps its text, the star keeps its
pop); a switch's effect comes only from a click or Space; one movement in each place, several
places at once.
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_security import JS


_KEPT = []


@pytest.fixture
def ui(monkeypatch):
    from PyQt6.QtWidgets import QApplication, QWidget

    from ike import battery

    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    monkeypatch.setattr(battery, "saving", lambda: False)
    if not _KEPT:                  # one for the whole run: the switches' style lives with it
        _KEPT.append(QApplication.instance() or QApplication(["cyber-test"]))
    qt = _KEPT[0]
    widget = QWidget()
    widget.resize(370, 140)
    widget.show()
    qt.processEvents()
    yield qt, widget
    widget.close()


def wait(qt, ms):
    import time
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        qt.processEvents()
        time.sleep(0.005)


def gone(qt, stage):
    from PyQt6.QtCore import QCoreApplication, QEvent

    from ike import cybereffects as trial
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qt.processEvents()
    return not [p for p in stage.window().findChildren(trial.Pulse) if p.isVisible()]


def test_eighteen_effects_drawn_on_their_element_and_gone_at_their_end(ui):
    from PyQt6.QtCore import QRect
    from PyQt6.QtWidgets import QPushButton

    from ike import cybereffects as trial

    qt, stage = ui
    button = QPushButton("x", stage)
    button.setGeometry(QRect(140, 50, 80, 30))
    button.show()
    cfg = {"ui_effects": True}
    assert set(trial.catalog()) == set(trial.IDS) and len(trial.IDS) == 18
    from pathlib import Path
    assert not Path(trial.__file__).with_name("cyber-trial.dat").exists()   # no file of pictures any more
    for key in trial.IDS:
        name, shape, ms = trial.catalog()[key]
        assert name and 0 < ms <= 900, key
        assert not trial.play(button, cfg, key)                           # off unless chosen
        if shape == "page":                                               # N and R: in I.K.E.'s pages
            assert not trial.play(button, dict(cfg, **{"cyber_" + key: True}), key)
            continue
        assert trial.play(button, dict(cfg, **{"cyber_" + key: True}), key), key
        pulse = stage._cyber_pulses[key]
        # on the element: the effect's own widget covers the button and a few pixels round it, no more
        assert pulse.geometry().contains(button.geometry()), key
        assert pulse.width() <= button.width() + 2 * (trial.MARGIN + 18) + 4, key
        assert pulse.running
        wait(qt, 60)
        assert pulse.frames >= 1, key
    wait(qt, 1100)
    assert gone(qt, stage)


def test_one_movement_in_each_place_several_places_at_once(ui):
    from PyQt6.QtCore import QRect
    from PyQt6.QtWidgets import QPushButton

    from ike import cybereffects as trial

    qt, stage = ui
    a, b = QPushButton("a", stage), QPushButton("b", stage)
    a.setGeometry(QRect(10, 10, 60, 28))
    b.setGeometry(QRect(200, 10, 60, 28))
    a.show()
    b.show()
    cfg = {"ui_effects": True, "cyber_O": True, "cyber_H": True}
    assert trial.play(a, cfg, "O")
    first = stage._cyber_pulses["O"]
    assert trial.play(b, cfg, "H")                    # another place: both run
    assert first.running and stage._cyber_pulses["H"].running
    assert trial.play(a, cfg, "O")                    # the same effect again: it starts over
    assert first.ended and stage._cyber_pulses["O"] is not first
    trial.cancel(stage)
    assert gone(qt, stage) and not stage._cyber_pulses


def test_pulse_stops_with_its_element_the_settings_and_reduced_motion(ui, monkeypatch):
    from ike import cybereffects as trial

    qt, stage = ui
    cfg = {"ui_effects": True, "cyber_K": True}
    assert trial.play(stage, cfg, "K")
    pulse = stage._cyber_pulses["K"]
    stage.hide()
    assert pulse.ended
    stage.show()
    assert trial.play(stage, cfg, "K")
    pulse = stage._cyber_pulses["K"]
    cfg["cyber_K"] = False                            # turned off while it runs
    wait(qt, 80)
    assert pulse.ended
    cfg["cyber_K"] = True
    cfg["ui_effects"] = False
    assert not trial.play(stage, cfg, "K")
    cfg["ui_effects"] = True
    monkeypatch.setenv("IKE_REDUCED_MOTION", "1")
    assert not trial.play(stage, cfg, "K")
    assert not trial.play(stage, cfg, "K", sample=True)
    assert gone(qt, stage)


def test_a_switch_plays_its_effect_only_when_turned_by_hand(ui):
    from ike import cybereffects as trial
    from ike import effects
    from ike.uistyle import Switch

    qt, stage = ui
    cfg = {"ui_effects": True, "cyber_J": True}
    effects.use_config(cfg)
    try:
        sw = Switch("x", stage)
        sw.move(10, 10)
        sw.show()
        qt.processEvents()
        sw.setChecked(True)                           # the program ("Select all", a page filled)
        assert "J" not in getattr(stage, "_cyber_pulses", {})
        sw.setChecked(False)
        sw.click()                                    # a click (Space works the same way)
        assert sw.isChecked() and stage._cyber_pulses["J"].running
        trial.cancel(stage)
        sw.click()                                    # turned off by hand: nothing
        assert "J" not in stage._cyber_pulses
    finally:
        effects.use_config(None)


def test_the_previews_play_on_a_stand_in(ui):
    from ike import cybereffects as trial

    qt, stage = ui
    cfg = {"ui_effects": True}
    dlg = trial.TrialOptions(None, cfg, {})
    dlg.show()
    qt.processEvents()
    for key in trial.IDS:
        assert dlg.preview(key), key
        assert dlg.mock.isVisible()
        pulse = dlg._cyber_pulse
        assert pulse.running and dlg.stage.geometry().adjusted(-24, -24, 24, 24).contains(pulse.geometry()), key
        qt.processEvents()
    dlg.set_all(True)
    assert all(dlg.choices().values())
    assert len(dlg._cyber_pulses) == 1                # "Select all" plays nothing, one preview at a time
    dlg.reject()


def test_private_window_bookmark_and_internal_pages(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    priv = ike.new_window(private=True)
    yield 320                                       # once the window is drawn
    p = getattr(priv, "_cyber_pulses", {}).get("D")
    out["ghost"] = bool(p and p.running)
    priv.close()
    view = win.current_view()
    yield from load(view, "about:blank")
    pops = []
    from ike import polish
    real = polish.pop_in
    polish.pop_in = lambda *a, **k: (pops.append(a[1]), real(*a, **k))[1]
    win.toggle_bookmark()
    polish.pop_in = real
    out["bookmark"] = ike.storage.is_bookmarked("about:blank")
    out["circuit"] = "L" in getattr(win, "_cyber_pulses", {})
    out["pop"] = pops                               # the star keeps its own pop
    yield from load(view, "ike:newtab")
    out["rest"] = yield from js(view, "document.body.dataset.cyberRest")
    ike.shields.stats["example.org"] = dict(ads=40, scripts=2, cookies=1, https=0, params=3)
    yield from load(view, "ike:kontrol")
    out["hud"] = yield from js(view, """[document.body.classList.contains('fx'),
       document.querySelectorAll('.trace i').length,
       document.getAnimations().some(a=>a.effect.pseudoElement==='::after')]""")
    yield 1400
    out["idle"] = yield from js(view, "document.getAnimations().filter(a=>a.playState==='running').length")
''', settings={"welcome_done": True, "ui_effects": True, "cyber_D": True,
               "cyber_L": True, "cyber_N": True, "cyber_R": True, "newtab_logo_fx": "full"},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["ghost"], out
    assert out["bookmark"] and out["circuit"] and out["pop"] == ["star"], out
    assert out["rest"] == "1", out
    # the traces still grow (1.1.43 took that away) and the pads lock on after
    assert out["hud"][0] is True and out["hud"][1] and out["hud"][2], out
    assert out["idle"] == 0, out


def test_clearing_a_sites_data_keeps_its_message(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtWidgets import QMessageBox
    win = ike.windows[0]
    view = win.current_view()
    view.setHtml("<p>x</p>", __import__("PyQt6.QtCore", fromlist=["QUrl"]).QUrl("https://example.org/"))
    yield 700
    win.site_cleaned("example.org", 2, 1, 0, [])
    yield 100
    box = getattr(win, "_cleaned_box", None)
    out["text"] = box.text() if box is not None else None
    out["wipe"] = "A" in getattr(win, "_cyber_pulses", {})
    if box is not None:
        box.close()
''', settings={"welcome_done": True, "ui_effects": True, "cyber_A": True, "language": "en"},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["text"] == "Data of example.org deleted.", out
    assert out["wipe"], out


def test_matrix_has_a_white_quiet_zone_and_its_corners_stay_outside(ui):
    from PyQt6.QtCore import QRect
    from PyQt6.QtGui import QColor, QImage, QPainter

    from ike import cybereffects as trial
    from ike import trialqr

    qt, stage = ui
    image = trialqr.render(b"https://example.org/")
    quiet_px = trialqr.QUIET * 4
    for pos in range(image.width()):
        for inset in range(quiet_px):
            assert image.pixelColor(pos, inset).name() == "#ffffff"
            assert image.pixelColor(inset, pos).name() == "#ffffff"
            assert image.pixelColor(pos, image.height() - 1 - inset).name() == "#ffffff"
            assert image.pixelColor(image.width() - 1 - inset, pos).name() == "#ffffff"
    with pytest.raises(ValueError):
        trialqr.render(b"x" * (trialqr.MAX_BYTES + 1))
    code = QRect(130, 20, 100, 100)
    assert trial.play(stage, {"ui_effects": True, "cyber_G": True}, "G", area=code)
    pulse = stage._cyber_pulses["G"]
    for t in (0.0, 0.3, 0.6, 0.9):
        pulse.t = t
        drawn = QImage(pulse.size(), QImage.Format.Format_ARGB32)
        drawn.fill(QColor(0, 0, 0, 0))
        with QPainter(drawn) as p:
            pulse.render(p)
        inside = code.translated(-pulse.x(), -pulse.y())
        for y in range(inside.top(), inside.bottom() + 1, 3):
            for x in range(inside.left(), inside.right() + 1, 3):
                assert drawn.pixelColor(x, y).alpha() == 0, (t, x, y)       # never over the code
    trial.cancel(stage)


def test_repeated_replacement_does_not_keep_overlays(ui):
    from ike import cybereffects as trial

    qt, stage = ui
    cfg = {"ui_effects": True, "cyber_J": True}
    for _ in range(150):
        assert trial.play(stage, cfg, "J")
        qt.processEvents()
    trial.cancel(stage)
    assert gone(qt, stage)


def test_matrix_menu_generates_a_local_qr_even_in_reduced_motion(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    from PyQt6.QtWidgets import QDialog, QLabel
    from ike.contextmenu import build

    win = ike.windows[0]
    view = win.current_view()
    view.setHtml("<title>QR trial</title><p>Local test</p>", QUrl("https://example.org/"))
    yield 700
    menu = build(view, None)
    matches = [action for action in menu.actions() if action.text() == "QR · Address…"]
    out["action"] = bool(matches)
    if matches:
        matches[0].trigger()
        yield 150
        dlg = next(d for d in win.findChildren(QDialog) if d.windowTitle() == "QR")
        code = next(label for label in dlg.findChildren(QLabel) if not label.pixmap().isNull())
        out["pixel_size"] = [code.pixmap().width(), code.pixmap().height()]
        out["quiet"] = code.pixmap().toImage().pixelColor(0, 0).name()
        out["motion"] = bool(getattr(dlg, "_cyber_pulses", {}))
        dlg.close()
''', settings={"welcome_done": True, "cyber_G": True, "ui_effects": True, "language": "en"},
        env={"IKE_REDUCED_MOTION": "1"}, timeout=60)
    assert {k: v for k, v in out.items() if not k.startswith("_")} == {"action": True, "pixel_size": [180, 180], "quiet": "#ffffff", "motion": False}


def test_workspace_split_and_the_new_tabs_search_field(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()

    def pulse(key):
        p = getattr(win, "_cyber_pulses", {}).get(key)
        return p if p is not None and p.running else None

    yield from load(view, "ike:newtab")
    yield 150
    net = pulse("H")
    box = yield from js(view, "(function(){var r=document.querySelector('.search').getBoundingClientRect();"
                              "return [r.left,r.top,r.width,r.height]})()")
    if net is not None:
        r = net.geometry()
        out["network"] = [r.width() - box[2] > 0, r.width() - box[2] < 30, abs(r.center().y() - view.mapTo(win, view.rect().topLeft()).y() - box[1] - box[3] / 2) < 6]
    win.new_workspace("Cyber trial")
    out["workspace"] = [win.workspace, pulse("O") is not None]
    second = win.add_tab("about:blank", background=True)
    win.split_with(second)
    yield 160                                      # once both pages are laid out
    p = pulse("P")
    out["split"] = [win.split is second, p is not None and p.width() <= 40]
    win.showMinimized()
    yield 100
    out["minimized"] = [k for k in "HOP" if pulse(k) is not None]
''', settings={"welcome_done": True, "ui_effects": True, "cyber_H": True,
               "cyber_O": True, "cyber_P": True},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out.get("network") == [True, True, True], out       # round the search field, nowhere else
    assert out["workspace"] == ["Cyber trial", True], out
    assert out["split"] == [True, True], out
    assert out["minimized"] == [], out
