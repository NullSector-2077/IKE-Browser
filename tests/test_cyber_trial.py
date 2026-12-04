"""Focused proofs for the opt-in Cyber Effects branch."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_security import JS


@pytest.fixture
def ui(monkeypatch):
    from PyQt6.QtWidgets import QApplication, QWidget

    from ike import battery

    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    monkeypatch.setattr(battery, "saving", lambda: False)
    qt = QApplication.instance() or QApplication(["cyber-test"])
    widget = QWidget()
    widget.resize(370, 140)
    widget.show()
    qt.processEvents()
    yield qt, widget
    widget.close()


def test_all_18_renderers_and_preview_lifecycle(ui):
    from PyQt6.QtCore import QByteArray, QCoreApplication, QEvent
    from PyQt6.QtSvg import QSvgRenderer

    from ike import cybereffects as trial

    qt, stage = ui
    cfg = {"ui_effects": True}
    assert set(trial.catalog()) == set(trial.IDS)
    for key in trial.IDS:
        _, _, variants = trial.artwork(key)
        assert not trial.play(stage, cfg, key)
        for state, frames in enumerate(variants):
            for source in frames:
                assert QSvgRenderer(QByteArray(source.encode())).isValid(), (key, state)
            assert trial.play(stage, cfg, key, sample=True, state=state)
            assert stage._cyber_pulse.timer.isActive()
        qt.processEvents()
    trial.cancel(stage)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not stage.findChildren(trial.Pulse)


def test_pulse_stops_with_visibility_settings_and_duration(ui, monkeypatch):
    from ike import cybereffects as trial

    _qt, stage = ui
    cfg = {"ui_effects": True, "cyber_D": True}
    clock = [10.0]
    monkeypatch.setattr(trial.time, "monotonic", lambda: clock[0])
    assert trial.play(stage, cfg, "D")
    pulse = stage._cyber_pulse
    stage.hide()
    assert pulse.ended and not pulse.timer.isActive()
    stage.show()
    assert trial.play(stage, cfg, "D")
    pulse = stage._cyber_pulse
    clock[0] += 1
    pulse.step()
    assert pulse.ended and stage._cyber_pulse is None
    assert trial.play(stage, cfg, "D")
    pulse = stage._cyber_pulse
    cfg["cyber_D"] = False
    pulse.step()
    assert pulse.ended
    monkeypatch.setenv("IKE_REDUCED_MOTION", "1")
    assert not trial.play(stage, cfg, "D", sample=True)


def test_private_open_bookmark_and_internal_pages(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    priv = ike.new_window(private=True)
    out["ghost"] = getattr(getattr(priv, "_cyber_pulse", None), "key", None)
    priv.close()
    view = win.current_view()
    yield from load(view, "about:blank")
    win.toggle_bookmark()
    out["bookmark"] = ike.storage.is_bookmarked("about:blank")
    out["circuit"] = getattr(getattr(win, "_cyber_pulse", None), "key", None)
    yield from load(view, "ike:newtab")
    out["rest"] = yield from js(view, "document.body.dataset.cyberRest")
    ike.shields.stats["example.org"] = dict(ads=40, scripts=2, cookies=1, https=0, params=3)
    yield from load(view, "ike:kontrol")
    out["hud"] = yield from js(view, """[document.body.classList.contains('fx'),
       document.querySelectorAll('.trace i').length,
       document.getAnimations().some(a=>a.effect.pseudoElement==='::after')]""")
    yield 650
    out["idle"] = yield from js(view, "document.getAnimations().length")
''', settings={"welcome_done": True, "ui_effects": True, "cyber_D": True,
               "cyber_L": True, "cyber_N": True, "cyber_R": True, "newtab_logo_fx": "full"},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["ghost"] == "D", out
    assert out["bookmark"] and out["circuit"] == "L", out
    assert out["rest"] == "1", out
    assert out["hud"][0] is False and out["hud"][1] and out["hud"][2], out
    assert out["idle"] == 0, out


def test_matrix_has_a_white_quiet_zone_and_keeps_it_clear(ui):
    from PyQt6.QtCore import QRect

    from ike import cybereffects as trial
    from ike import trialqr

    _qt, stage = ui
    cfg = {"ui_effects": True, "cyber_G": True}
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
    protected = QRect(107, 12, 156, 116)
    assert trial.play(stage, cfg, "G", exclude=protected)
    pulse = stage._cyber_pulse
    local = protected.translated(-pulse.pos())
    assert pulse.mask().intersected(local).isEmpty()
    assert not pulse.mask().isEmpty()


def test_repeated_replacement_does_not_keep_overlays(ui):
    from PyQt6.QtCore import QCoreApplication, QEvent

    from ike import cybereffects as trial

    qt, stage = ui
    cfg = {"ui_effects": True, "cyber_J": True}
    for _ in range(150):
        assert trial.play(stage, cfg, "J")
        qt.processEvents()
    trial.cancel(stage)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not stage.findChildren(trial.Pulse)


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
    matches = [action for action in menu.actions() if action.text() == "Show page QR code…"]
    out["action"] = bool(matches)
    if matches:
        matches[0].trigger()
        dlg = next(d for d in win.findChildren(QDialog) if d.windowTitle() == "Page QR code")
        code = next(label for label in dlg.findChildren(QLabel) if not label.pixmap().isNull())
        out["pixel_size"] = [code.pixmap().width(), code.pixmap().height()]
        out["quiet"] = code.pixmap().toImage().pixelColor(0, 0).name()
        out["motion"] = getattr(dlg, "_cyber_pulse", None) is not None
        dlg.close()
''', settings={"welcome_done": True, "cyber_G": True, "ui_effects": True, "language": "en"},
        env={"IKE_REDUCED_MOTION": "1"}, timeout=60)
    assert {k: v for k, v in out.items() if not k.startswith("_")} == {"action": True, "pixel_size": [180, 180], "quiet": "#ffffff", "motion": False}


def test_workspace_split_and_bounded_network(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()

    def pulse():
        p = getattr(win, "_cyber_pulse", None)
        return p.key if p is not None else None

    yield from load(view, "ike:newtab")
    net = getattr(win, "_cyber_pulse", None)
    out["network"] = [pulse(), net.width(), net.height()] if net else None
    win.new_workspace("Cyber trial")
    out["workspace"] = [win.workspace, pulse()]
    second = win.add_tab("about:blank", background=True)
    win.split_with(second)
    out["split"] = [win.split is second, pulse()]
    win.showMinimized()
    yield 100
    out["minimized"] = pulse()
''', settings={"welcome_done": True, "ui_effects": True, "cyber_H": True,
               "cyber_O": True, "cyber_P": True, "newtab_bg": "default", "newtab_bg_fit": "fill"},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["network"] == ["H", 148, 56], out
    assert out["workspace"] == ["Cyber trial", "O"], out
    assert out["split"] == [True, "P"], out
    assert out["minimized"] is None, out
