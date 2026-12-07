"""The opt-in Cyber Effects (1.1.43; redrawn on the graphics card in 1.1.48: ike/cybereffects.py and
ike/cybershaders.py).

1.1.48 (the owner, from a prototype video): every effect is a program the graphics card runs on a
see-through sheet over its element, a page or a window ("living circuit": trails, a white-hot head,
bloom, sparks, the octagon, gold for the final click). Where no real card draws, they do not play at
all. Three effects that clashed with I.K.E.'s own page effects are gone (the new tab's "Network" and
"Circuit Rest", Kontrol's "HUD"), four are new (Secure Channel, Tab Shatter, Window Boot, Tracker
Spark). Each has its own switch, off until chosen; one at a time in a window; their speed is the
desktop's times the user's "Effect speed". The tests here have no card (offscreen): the sheet is
replaced by a stand-in where what is tested is the choice to play; the card's own drawing is tested on
an X display with Mesa standing in for a card (test_the_card_draws_every_effect).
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


class FakeFlash:
    """Stands in for the card's sheet: what play() hands it is kept."""

    def __init__(self, window, room, key, values, anchor, config, sample=False):
        self.window, self.room, self.key, self.values, self.anchor = window, room, key, values, anchor
        self.config, self.sample, self.ended = config, sample, False

    def finish(self):
        self.ended = True


@pytest.fixture
def card(ui, monkeypatch):
    """As if a graphics card drew the effects: their sheets are FakeFlash."""
    from ike import cybereffects as trial
    monkeypatch.setattr(trial, "_card", lambda window: True)
    monkeypatch.setattr(trial, "Flash", FakeFlash)
    return ui


def test_the_three_removed_effects_are_gone_with_their_settings_and_page_code(tmp_path):
    import json
    from pathlib import Path

    from ike import config as config_module
    from ike import cybereffects as trial

    assert set(trial.EFFECTS) == set(trial.IDS) and len(trial.IDS) == 19
    assert not set("HNR") & set(trial.EFFECTS)
    names = [name for name, *_rest in trial.EFFECTS.values()]
    assert {"Secure Channel", "Tab Shatter", "Window Boot", "Tracker Spark"} <= set(names)
    assert not {"Network", "Kontrol HUD", "Circuit Rest"} & set(names)
    stored = tmp_path / "settings.json"
    stored.write_text(json.dumps({"cyber_H": True, "cyber_N": True, "cyber_R": True, "cyber_A": True}))
    cfg = config_module.Config(stored)
    assert not {"cyber_H", "cyber_N", "cyber_R"} & set(cfg.data) and cfg["cyber_A"] is True
    pages = Path(trial.__file__).with_name("resources")
    for page in ("newtab.html", "kontrol.html"):
        text = (pages / page).read_text("utf-8")
        assert "cyber_rest" not in text and "cyber_hud" not in text and "cyberRest" not in text, page
        assert "ike-cyber-stop" not in text and "hud_ms" not in text, page


def test_the_speed_is_stored_and_checked(tmp_path):
    import json

    from ike import config as config_module
    from ike import cybereffects as trial

    assert config_module.DEFAULTS["cyber_speed"] < 1                 # a bit slower than the desktop's
    for bad in ("fast", True, None, 0, 0.1, 9, float("nan")):
        assert config_module.cyber_speed(bad) == config_module.DEFAULTS["cyber_speed"], bad
    assert config_module.cyber_speed(1.5) == 1.5 and config_module.cyber_speed(2) == 2.0
    stored = tmp_path / "settings.json"
    for value, kept in ((1.25, 1.25), (40, 0.85), ("x", 0.85)):
        stored.write_text(json.dumps({"cyber_speed": value}))
        assert config_module.Config(stored)["cyber_speed"] == kept, value
    # the length: the desktop's speed times the user's, slower at the default than at 1
    assert trial.length({"cyber_speed": 1.0}, "F") == pytest.approx(trial.EFFECTS["F"][3])
    assert trial.length({"cyber_speed": 0.5}, "F") == pytest.approx(2 * trial.EFFECTS["F"][3])
    assert trial.length({}, "A") > trial.EFFECTS["A"][3]
    assert all(0.8 <= trial.length({}, key) <= 2.5 for key in trial.IDS)


def test_without_a_graphics_card_nothing_plays(ui):
    from PyQt6.QtWidgets import QPushButton

    from ike import cardlight
    from ike import cybereffects as trial

    qt, stage = ui
    button = QPushButton("x", stage)
    button.setGeometry(140, 50, 80, 30)
    button.show()
    assert not cardlight.real_card()                                  # offscreen: no card
    for key in trial.IDS:
        cfg = {"ui_effects": True, "cyber_" + key: True}
        assert not trial.play(button, cfg, key), key
        assert not trial.play(button, cfg, key, sample=True), key
    assert getattr(stage, "_cyber_flash", None) is None
    assert not hasattr(trial, "Pulse") and not hasattr(trial, "octagon")  # no painted copy any more


def test_every_effect_plays_on_its_place_only_when_chosen(card):
    from PyQt6.QtCore import QPointF, QRect
    from PyQt6.QtWidgets import QPushButton

    from ike import cybereffects as trial
    from ike import cybershaders

    qt, stage = card
    button = QPushButton("x", stage)
    button.setGeometry(QRect(140, 50, 80, 30))
    button.show()
    for key in trial.IDS:
        name, says, shape, _long = trial.EFFECTS[key]
        assert name and says and trial.PROGRAM[shape] in cybershaders.PROGRAMS, key
        assert not trial.play(button, {"ui_effects": True}, key)          # off unless chosen
        cfg = {"ui_effects": True, "cyber_" + key: True}
        assert trial.play(button, cfg, key, origin=QPointF(20, 120)), key
        flash = stage._cyber_flash
        assert flash.key == key and "uColour" in flash.values and "uGold" in flash.values, key
        # its sheet: over the element and round it (a whole window for a border, a flight); a page's
        # own effects (the purge, the vault) exactly over it
        assert stage.rect().contains(flash.room) and flash.room.intersects(button.geometry()), key
        if shape in ("purge", "scan", "vault"):
            assert flash.room == button.geometry(), key
        trial.cancel(stage)
        assert flash.ended
    assert trial.running(stage) is None


def test_one_effect_at_a_time_in_a_window(card):
    from PyQt6.QtWidgets import QPushButton

    from ike import cybereffects as trial

    qt, stage = card
    a, b = QPushButton("a", stage), QPushButton("b", stage)
    a.setGeometry(10, 10, 60, 28)
    b.setGeometry(200, 10, 60, 28)
    a.show()
    b.show()
    cfg = {"ui_effects": True, "cyber_O": True, "cyber_L": True, "cyber_S": True, "cyber_V": True}
    assert trial.play(a, cfg, "O")
    first = stage._cyber_flash
    assert trial.play(b, cfg, "L")                    # another one: the newest plays
    assert first.ended and trial.running(stage).key == "L"
    # what comes by itself (a secure page, a tracker) never cuts another one short
    assert not trial.play(a, cfg, "S") and not trial.play(a, cfg, "V")
    assert trial.running(stage).key == "L"
    trial.cancel(stage, "O")                          # only the effects named
    assert trial.running(stage).key == "L"
    trial.cancel(stage)
    assert trial.play(a, cfg, "S")


def test_the_window_is_drawn_again_whole_when_a_sheet_of_the_card_comes_or_goes(ui):
    """The owner (1.2.x): the toolbar's buttons turned black until the mouse passed over each one or another
    program was opened, after three tries that repainted only round an effect. When a sheet of the card is
    shown or hidden, every widget of its window paints again (the opaque toolbar's buttons far from the
    sheet too), once for the sheets that come and go together."""
    from PyQt6.QtCore import QEvent, QObject, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QPushButton, QWidget

    from ike import cardlight

    qt, stage = ui
    bar = QWidget(stage)                              # opaque, as the toolbar
    bar.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
    bar.setGeometry(0, 0, 370, 40)
    under, far = QPushButton("under", bar), QPushButton("far", bar)
    under.setGeometry(10, 6, 60, 28)
    far.setGeometry(290, 6, 60, 28)
    for w in (bar, under, far):
        w.show()
    host = QWidget(bar)
    host.setGeometry(10, 6, 60, 28)
    host.show()
    sheets = [cardlight.Sheet(host, "line", dict), cardlight.Sheet(host, "line", dict)]
    QTest.qWait(100)                                  # their first pictures, before the watch
    painted = []

    class Spy(QObject):
        def eventFilter(self, obj, event):
            if event.type() == QEvent.Type.Paint:
                painted.append(obj)
            return False
    spy = Spy()
    for w in (bar, under, far):
        w.installEventFilter(spy)
    for sheet in sheets:
        sheet.hide()
    QTest.qWait(100)
    assert painted.count(far) == 1 and under in painted and bar in painted, painted


def test_stopped_by_the_settings_reduced_motion_and_the_battery(card, monkeypatch):
    from ike import battery
    from ike import cybereffects as trial

    qt, stage = card
    cfg = {"ui_effects": False, "cyber_K": True}
    assert not trial.play(stage, cfg, "K")
    cfg["ui_effects"] = True
    monkeypatch.setenv("IKE_REDUCED_MOTION", "1")
    assert not trial.play(stage, cfg, "K") and not trial.play(stage, cfg, "K", sample=True)
    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    monkeypatch.setattr(battery, "saving", lambda: True)
    assert not trial.play(stage, cfg, "K")
    monkeypatch.setattr(battery, "saving", lambda: False)
    assert trial.play(stage, cfg, "K")
    stage.showMinimized()
    qt.processEvents()
    assert not trial.play(stage, cfg, "K")


def test_a_switch_plays_its_effect_only_when_turned_by_hand(card):
    from ike import cybereffects as trial
    from ike import effects
    from ike.uistyle import Switch

    qt, stage = card
    cfg = {"ui_effects": True, "cyber_J": True}
    effects.use_config(cfg)
    try:
        sw = Switch("x", stage)
        sw.move(10, 10)
        sw.show()
        qt.processEvents()
        sw.setChecked(True)                           # the program ("Select all", a page filled)
        assert trial.running(stage) is None
        sw.setChecked(False)
        sw.click()                                    # a click (Space works the same way)
        assert sw.isChecked() and trial.running(stage).key == "J"
        trial.cancel(stage)
        sw.click()                                    # turned off by hand: nothing
        assert trial.running(stage) is None
    finally:
        effects.use_config(None)


def test_the_window_of_the_switches(card):
    from PyQt6.QtWidgets import QLabel

    from ike import cybereffects as trial
    from ike.i18n import T

    qt, stage = card
    cfg = {"ui_effects": True, "cyber_B": True, "cyber_speed": 1.2}
    dlg = trial.TrialOptions(None, cfg, {"cyber_C": True})
    dlg.show()
    qt.processEvents()
    texts = [label.text() for label in dlg.findChildren(QLabel)]
    for key in trial.IDS:                             # one switch each, with its name and what it shows
        name, says = trial.EFFECTS[key][:2]
        assert dlg.boxes[key].text() == name and T(says) in texts, key
        assert dlg.preview(key), key                  # a preview on a stand-in, one at a time
        assert dlg.mock.isVisible() and trial.running(dlg).key == key and trial.running(dlg).sample
    chosen = dlg.choices()
    assert chosen["cyber_B"] and chosen["cyber_C"] and not chosen["cyber_A"]
    assert chosen["cyber_speed"] == pytest.approx(1.2)
    dlg.set_all(True)
    assert all(v for k, v in dlg.choices().items() if k != "cyber_speed")
    dlg.set_all(False)
    dlg.pace.setValue(70)
    chosen = dlg.choices()
    assert not any(v for k, v in chosen.items() if k != "cyber_speed") and chosen["cyber_speed"] == 0.7
    assert set(chosen) == {"cyber_" + key for key in trial.IDS} | {"cyber_speed"}
    assert trial.store(cfg, chosen) and cfg["cyber_speed"] == 0.7 and cfg["cyber_B"] is False
    assert not trial.store(cfg, chosen)               # nothing changed the second time
    dlg.reject()


def test_the_flight_runs_along_a_circuit_into_its_button(card):
    from PyQt6.QtCore import QPointF
    from PyQt6.QtWidgets import QPushButton

    from ike import cybereffects as trial

    qt, stage = card
    stage.resize(600, 400)
    button = QPushButton("d", stage)
    button.setGeometry(540, 10, 30, 26)
    button.show()
    cfg = {"ui_effects": True, "cyber_I": True, "cyber_V": True}
    assert trial.play(button, cfg, "I", origin=QPointF(100, 300))
    values = stage._cyber_flash.values
    path = values["uPath"]
    assert len(path) == 18 and values["uFlight"] == (3, 5)
    assert path[0] == (100, 300) and path[5] == (555, 38)            # from the start to under the button
    for a, b in zip(path[:6], path[1:6]):                             # straight runs and turns of 45 degrees
        dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
        assert dx == 0 or dy == 0 or dx == pytest.approx(dy), (a, b)
    assert values["uLanes"][0] == pytest.approx(trial._long(path[:6]))
    trial.cancel(stage)
    assert trial.play(button, cfg, "V", origin=QPointF(300, 200))     # a tracker's spark: one lane, one packet
    assert stage._cyber_flash.values["uFlight"] == (1, 1)


def test_private_window_bookmark_and_internal_pages(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from ike import cybereffects as ce
    played = []
    ce._card = lambda window: True                  # as if a card drew: the sheet is a stand-in
    ce.Flash = lambda window, room, key, *a, **k: played.append(key) or type("F", (), {"ended": False, "key": key, "finish": lambda s: None})()
    win = ike.windows[0]
    priv = ike.new_window(private=True)
    yield 320                                       # once the window is drawn
    out["ghost"] = "D" in played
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
    out["circuit"] = "L" in played
    out["pop"] = pops                               # the star keeps its own pop
    yield from load(view, "ike:kontrol")
    out["kontrol"] = yield from js(view, "document.querySelectorAll('script').length")
''', settings={"welcome_done": True, "ui_effects": True, "cyber_D": True, "cyber_L": True},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["ghost"], out
    assert out["bookmark"] and out["circuit"] and out["pop"] == ["star"], out
    assert out["kontrol"] == 0, out                  # Kontrol's page runs no script of the effects any more


def test_the_new_effects_and_the_vault_fire_on_their_events(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    from ike import cybereffects as ce
    calls = []
    def play(anchor, config, key, **kw):
        calls.append([key, sorted(k for k, v in kw.items() if v is not None and v is not False)])
        return True
    ce.play = play
    win = ike.windows[0]
    view = win.current_view()
    # the window painted again whole as a page loads (cardlight.redraw_later; the owner: the toolbar
    # turned black as pages loaded)
    from ike import cardlight
    redraws = []
    cardlight.redraw_later = lambda w: redraws.append(w is win)
    # Secure Channel: a page in view loaded over HTTPS
    view.setHtml("<p>x</p>", QUrl("https://example.org/"))
    yield 900
    out["secure"] = [c for c in calls if c[0] == "S"]
    out["redraws"] = redraws[:]
    # round the padlock as drawn, wherever its icon set puts it in its square (the owner, 1.2.x: centred by
    # measure): here one drawn in its square's top left corner, to the fraction of a pixel
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
    corner = QPixmap(36, 36)
    corner.fill(Qt.GlobalColor.transparent)
    p = QPainter(corner)
    p.fillRect(4, 6, 10, 12, QColor("white"))
    p.end()
    lock = win.urlbar.lock_button()
    win.urlbar.lock.setIcon(QIcon(corner))
    yield 200
    box = ce._drawn(lock)
    out["padlock"] = [round(box.width(), 2), round(box.height(), 2),
                      round(box.center().x() - lock.width() / 2, 2), round(box.center().y() - lock.height() / 2, 2)]
    view.setHtml("<p>x</p>", QUrl("http://example.org/"))
    yield 900
    out["plain"] = len([c for c in calls if c[0] == "S"])
    # Tab Shatter: where the tab was, before it goes
    second = win.add_tab("about:blank")
    yield 300
    win.close_tab(second)
    out["closed"] = [c for c in calls if c[0] == "T"]
    # New window: File → New window
    n = len(ike.windows)
    win.open_window()
    yield 500
    out["window"] = [len(ike.windows) - n, [c for c in calls if c[0] == "U"]]
    ike.windows[-1].close()
    # Data Transfer: a download starts
    calls.clear()
    out["download"] = [win.download_circuit(), calls[:]]
    # Tracker Spark: the shield's count grows on the same page, at most once in a while
    calls.clear()
    counts = iter([1, 3, 7, 7, 9])
    ike.shields.total = lambda host: next(counts, 9)
    for _ in range(5):
        win.update_shield()
    out["tracker"] = calls[:]
    # the vault locked while its window was open: the padlock closes over the page
    calls.clear()
    ike.passwords.vault.entries = None
    ike._vault_closed(win)
    out["vault"] = calls[:]
''', settings={"welcome_done": True, "ui_effects": True, "language": "en", "https_only": False,
               "cyber_S": True, "cyber_T": True, "cyber_U": True, "cyber_I": True, "cyber_V": True, "cyber_F": True},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=90)
    assert out["secure"] == [["S", ["area"]]], out
    assert len(out["redraws"]) >= 2 and all(out["redraws"]), out["redraws"]       # as it starts and ends
    width, height, across, up = out["padlock"]
    assert (width, height) == (5, 6) and across < -3 and up < -2, out["padlock"]     # the drawing, not its button
    assert out["plain"] == 1, out
    assert out["closed"] == [["T", ["area"]]], out
    assert out["window"] == [1, [["U", []]]], out
    assert out["download"] == [True, [["I", ["origin"]]]], out
    assert out["tracker"] == [["V", ["area", "origin"]]], out       # once in TRACKER_GAP, not at each count
    assert out["vault"] == [["F", ["closing"]]], out


def test_clearing_a_sites_data_keeps_its_message(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from ike import cybereffects as ce
    played = []
    ce.play = lambda anchor, config, key, **kw: played.append(key) or True
    win = ike.windows[0]
    view = win.current_view()
    view.setHtml("<p>x</p>", __import__("PyQt6.QtCore", fromlist=["QUrl"]).QUrl("https://example.org/"))
    yield 700
    win.site_cleaned("example.org", 2, 1, 0, [])
    yield 100
    box = getattr(win, "_cleaned_box", None)
    out["text"] = box.text() if box is not None else None
    out["wipe"] = "A" in played
    if box is not None:
        box.close()
''', settings={"welcome_done": True, "ui_effects": True, "cyber_A": True, "language": "en"},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["text"] == "Data of example.org deleted.", out
    assert out["wipe"], out


def test_matrix_has_a_white_quiet_zone():
    from ike import trialqr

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
        out["motion"] = getattr(dlg, "_cyber_flash", None) is not None
        dlg.close()
''', settings={"welcome_done": True, "cyber_G": True, "ui_effects": True, "language": "en"},
        env={"IKE_REDUCED_MOTION": "1"}, timeout=60)
    assert {k: v for k, v in out.items() if not k.startswith("_")} == {"action": True, "pixel_size": [180, 180], "quiet": "#ffffff", "motion": False}


def test_workspace_and_split(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    from ike import cybereffects as ce
    played = []
    ce.play = lambda anchor, config, key, **kw: played.append([key, anchor.width() if key == "P" else 0]) or True
    win = ike.windows[0]
    win.new_workspace("Cyber trial")
    out["workspace"] = [win.workspace, any(k == "O" for k, _w in played)]
    second = win.add_tab("about:blank", background=True)
    win.split_with(second)
    yield 160                                      # once both pages are laid out
    out["split"] = [win.split is second, [w <= 40 for k, w in played if k == "P"]]
''', settings={"welcome_done": True, "ui_effects": True, "cyber_O": True, "cyber_P": True},
        env={"IKE_REDUCED_MOTION": "0"}, timeout=60)
    assert out["workspace"] == ["Cyber trial", True], out
    assert out["split"] == [True, [True]], out


# --- on a card: Mesa on an X display stands in for one -----------------------------------------------
CARD = r'''
import json, os, sys
sys.path.insert(0, sys.argv[1])
os.environ["IKE_REDUCED_MOTION"] = "0"
from PyQt6.QtCore import QPointF, QRect, QTimer
from PyQt6.QtGui import QSurfaceFormat
from PyQt6.QtWidgets import QApplication, QDialog, QPushButton
if sys.argv[2] == "core":
    wanted = QSurfaceFormat()
    wanted.setVersion(3, 3)
    wanted.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(wanted)
if sys.argv[2] == "es":
    wanted = QSurfaceFormat()
    wanted.setRenderableType(QSurfaceFormat.RenderableType.OpenGLES)
    QSurfaceFormat.setDefaultFormat(wanted)
app = QApplication([])
from ike import battery, cybereffects as ce
battery.saving = lambda: False
win = QDialog()                                      # one of I.K.E.'s own small windows
win.resize(640, 420)
button = QPushButton("x", win)
button.setGeometry(QRect(300, 200, 80, 30))
win.show()
keys, out = list(ce.IDS), {}
repainted = []                                       # what I.K.E. asked the window to draw again
win.update = lambda *rect: repainted.append(rect[0] if rect else win.rect())

def lit(flash):
    # the picture comes without its alpha: black is no light
    img = flash.grabFramebuffer()
    return sum(1 for y in range(0, img.height(), 2) for x in range(0, img.width(), 2) if img.pixelColor(x, y).lightness() > 8)

def over_the_code(flash):
    # Matrix: no light ever over what it frames (the code: the button, in the sheet's pixels)
    img, inside = flash.grabFramebuffer(), button.geometry().translated(-flash.x(), -flash.y()).adjusted(2, 2, -2, -2)
    dpr = img.width() / max(1, flash.width())
    return sum(1 for y in range(inside.top(), inside.bottom(), 2) for x in range(inside.left(), inside.right(), 2)
               if img.pixelColor(int(x * dpr), int(y * dpr)).lightness() > 8)

def step():
    if not keys:
        print(json.dumps(out))
        app.quit()
        return
    key = keys.pop(0)
    cfg = {"ui_effects": True, "cyber_" + key: True, "cyber_speed": 2.0}
    played = ce.play(button, cfg, key, origin=QPointF(60, 380))
    flash = ce.running(win)
    seen = out[key] = {"played": played, "lit": 0, "code": 0}
    def middle():
        flash.seconds = lambda: ce.cybershaders.SECONDS[flash._shader] * .45   # (the program's own middle)
        flash.update()
        QTimer.singleShot(150, look)
    def look():
        seen["ok"], seen["pictures"], seen["lit"] = flash.ok, flash.pictures, lit(flash)
        if key == "G":
            seen["code"] = over_the_code(flash)
        del flash.seconds
        seen["room"] = flash.geometry()
        repainted.clear()
        QTimer.singleShot(round(flash.long * 1000) + 300, gone)
    def gone():
        seen["gone"] = ce.running(win) is None
        room = seen.pop("room")                    # its place drawn again (the black buttons): the whole window
        seen["uncovered"] = any(r.contains(room) for r in repainted)
        step()
    if flash is None:
        QTimer.singleShot(10, step)
    else:
        QTimer.singleShot(200, middle)

QTimer.singleShot(800, step)
app.exec()
'''


@pytest.mark.parametrize("kind", ["old", "core", "es"])
def test_the_card_draws_every_effect(kind):
    """Every program starts on the card in every kind of OpenGL window, draws light at its middle, and
    the effect is gone at its end, its place drawn again; Matrix never over its code."""
    import json
    import subprocess
    import sys

    from conftest import APP
    from test_cardlight import card_screen
    env = {**os.environ, **card_screen()}
    done = subprocess.run([sys.executable, "-c", CARD, str(APP), kind], env=env, capture_output=True, text=True,
                          timeout=300)
    out = json.loads(done.stdout.strip().splitlines()[-1])
    for key, seen in out.items():
        assert seen["played"] and seen["ok"] and seen["pictures"] > 0, (key, seen, done.stderr)
        assert seen["lit"] > 30 and seen["gone"] and seen["uncovered"], (key, seen)
    assert out["G"]["code"] == 0, out["G"]
    assert "the Cyber Effects are drawn by the graphics card" in done.stderr, done.stderr
