"""The owner's choices of the effects study (F with P4, A, B, P1, P2).

F   I.K.E. Capture: once a screenshot is taken, four corners in the accent close
    round what was taken (ike/screenshot.py CaptureMark); never in the picture.
P4  The area being chosen has the same corners, still.
A   A switch's knob slides to its other end (ike/uistyle.py Switch); at both ends
    it is drawn exactly as before.
B   Settings: the accent bar beside the page in view glides to the next
    (ike/dialogs.py _SettingsNav, polish.MarkGlide).
P1  Every transition follows Plasma's animation speed (effects.duration).
P2  What moves over the page is drawn at most effects.FRAME_CAP times a second
    (effects.paced).

Everything here is off with the effects setting, with the desktop's reduced
motion and in battery saver (effects.on), as the effects before it.
"""

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


_KEPT = []


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    if not _KEPT:                     # one for the whole run: the switches' style lives with it
        _KEPT.append(QApplication.instance() or QApplication([]))
    return _KEPT[0]


@pytest.fixture
def motion(monkeypatch):
    """Effects allowed (no desktop to ask), the parts of the effects study on."""
    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    from ike import effects
    effects.use_config({"ui_effects": True})
    yield effects
    effects.use_config(None)


def wait(app, ms):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.005)


# --- P1: Plasma's animation speed ----------------------------------------------------
def test_durations_follow_plasmas_animation_speed(tmp_path, monkeypatch):
    from ike import effects
    monkeypatch.delenv("IKE_REDUCED_MOTION", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    def look(text):
        if text is None:
            (tmp_path / "kdeglobals").unlink(missing_ok=True)
        else:
            (tmp_path / "kdeglobals").write_text(text)
        effects._checked["at"] = -1e9
    look(None)
    assert effects.speed() == 1.0 and effects.duration(200) == 200
    look("[KDE]\nAnimationDurationFactor=0.5\n")
    assert effects.speed() == 0.5 and effects.duration(200) == 100
    look("[KDE]\nAnimationDurationFactor=2\n")
    assert effects.duration(120) == 240
    look("[KDE]\nAnimationDurationFactor=100\n")         # kept within SPEED_RANGE
    assert effects.speed() == effects.SPEED_RANGE[1]
    look("[KDE]\nAnimationDurationFactor=0.001\n")
    assert effects.speed() == effects.SPEED_RANGE[0]
    look("[KDE]\nAnimationDurationFactor=0\n")           # "instant": no effects at all
    assert effects.reduced_motion() is True and effects.on({"ui_effects": True}) is False
    look("[KDE]\nAnimationDurationFactor=nonsense\n")
    assert effects.speed() == 1.0
    assert effects.duration(0) == 1                      # never a zero length
    # the tests' own switch keeps the lengths as written
    look("[KDE]\nAnimationDurationFactor=3\n")
    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    assert effects.duration(200) == 200


# --- P2: at most FRAME_CAP pictures a second over the page ----------------------------
def test_paced_lets_through_the_end_and_skips_the_rest(monkeypatch):
    from ike import effects
    clock = [100.0]
    monkeypatch.setattr(effects.time, "monotonic", lambda: clock[0])
    seen = []
    step = effects.paced(seen.append)
    step(0.1)
    step(0.2)                                            # the same moment: skipped
    clock[0] += 1 / effects.FRAME_CAP + 0.001
    step(0.3)
    clock[0] += 0.001
    step(0.4)                                            # too soon
    step(1.0)                                            # the end is never skipped
    assert seen == [0.1, 0.3, 1.0]
    assert effects.FRAME_CAP == 30


def test_a_glide_follows_the_speed_and_its_frame_cap(app, motion, monkeypatch):
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    hits = []
    g = motion.Glide(w, {"ui_effects": True}, lambda: hits.append(1), ms=120, fps=motion.FRAME_CAP)
    g.to(1.0)
    wait(app, 400)
    assert g.value == 1.0 and g.target == 1.0
    # at most FRAME_CAP pictures a second (and the last one), never the ~60 of the engine
    assert 1 <= len(hits) <= 120 * motion.FRAME_CAP / 1000 + 3, len(hits)
    g.jump(0.0)
    assert g.value == 0.0 and g.target == 0.0


# --- A: the switches slide ------------------------------------------------------------
def _palette():
    from PyQt6.QtGui import QColor, QPalette
    pal = QPalette()
    R = QPalette.ColorRole
    for role, colour in ((R.Highlight, "#3daee9"), (R.HighlightedText, "#ffffff"), (R.Mid, "#bdc3c7"),
                         (R.Base, "#ffffff"), (R.WindowText, "#232627")):
        pal.setColor(role, QColor(colour))
    return pal


def _switch(on, at=None, rtl=False):
    from PyQt6.QtCore import QRect, Qt
    from PyQt6.QtGui import QColor, QImage, QPainter

    from ike.uistyle import paint_switch
    img = QImage(38, 20, QImage.Format.Format_ARGB32)
    img.fill(QColor("#eff0f1"))
    p = QPainter(img)
    if rtl:
        p.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    paint_switch(p, QRect(0, 0, 38, 20), on, _palette(), at=at)
    p.end()
    return img


def test_a_switch_at_its_two_ends_is_drawn_as_before(app):
    for on in (False, True):
        still = _switch(on)
        for at in (None, 0.0, 1.0):
            assert _switch(on, at) == still, (on, at)
    # half way: the knob between its two places, the track between its two colours
    half = _switch(True, 0.5)
    assert half != _switch(True) and half != _switch(False)
    track = half.pixelColor(3, 10)
    off, on = _switch(False).pixelColor(3, 10), _switch(True).pixelColor(3, 10)
    assert min(off.blue(), on.blue()) <= track.blue() <= max(off.blue(), on.blue())


def test_a_switch_slides_when_shown_and_jumps_without_effects(app, motion):
    from ike.uistyle import Switch
    sw = Switch("x")
    sw.show()
    app.processEvents()
    sw.setChecked(True)
    assert sw.slides == 1
    assert sw.slide_at() is not None                     # moving now
    wait(app, 400)
    assert sw.slide_at() is None and sw.isChecked()      # at rest: drawn as before
    motion.use_config({"ui_effects": False})
    sw.setChecked(False)
    assert sw.slides == 1 and sw.slide_at() is None      # no effects: it jumps
    motion.use_config({"ui_effects": True})
    hidden = Switch("y")
    hidden.setChecked(True)                              # not shown yet: no slide
    assert hidden.slides == 0
    sw.close()


def test_a_switch_jumps_without_its_part(app, motion, monkeypatch):
    from ike import polish
    from ike.uistyle import Switch
    monkeypatch.setitem(polish.PARTS, "switch_slide", False)
    sw = Switch("x")
    sw.show()
    app.processEvents()
    sw.setChecked(True)
    assert sw.slides == 0 and sw.slide_at() is None
    sw.close()


# --- B: the Settings' accent bar glides -------------------------------------------------
def test_the_settings_bar_marks_the_page_in_view(app, motion):
    from PyQt6.QtCore import Qt

    from ike.dialogs import _SettingsNav
    nav = _SettingsNav(None, {"ui_effects": True})
    for name in ("General", "Privacy", "Look"):
        nav.addItem(name)
    nav.resize(200, 200)
    nav.show()
    nav.setCurrentRow(0)
    app.processEvents()
    first = nav._mark_target()
    assert first is not None and first.width() == 3
    nav.setCurrentRow(2)
    wait(app, 500)
    last = nav._mark_target()
    assert last.top() > first.top()
    assert nav.mark.name == "settings_mark"
    nav.setLayoutDirection(Qt.LayoutDirection.RightToLeft)     # on the other side, right to left
    app.processEvents()
    assert nav._mark_target().left() > nav.viewport().width() / 2
    nav.close()


# --- F and P4: I.K.E. Capture -----------------------------------------------------------
def _window():
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import QWidget
    win = QWidget()
    win.resize(500, 400)
    view = QWidget(win)
    view.setGeometry(0, 40, 500, 360)
    view.setAutoFillBackground(True)
    pal = view.palette()
    pal.setColor(QPalette.ColorRole.Window, QColor("#808080"))
    view.setPalette(pal)
    win.show()
    return win, view


def test_the_capture_corners_are_never_in_the_picture(app, motion):
    from ike import screenshot
    win, view = _window()
    app.processEvents()
    before = view.grab().toImage()
    mark = screenshot.mark_capture(win, view, None, {"ui_effects": True})
    assert mark is not None and mark.parent() is win
    assert mark.geometry() == view.geometry()
    wait(app, 60)
    assert mark.frames >= 1
    assert view.grab().toImage() == before               # a picture taken now is the same
    # the corners close in: from outside what was taken to round it
    assert mark.start.contains(mark.target)
    # one at a time: a new screenshot replaces the corners still shown
    again = screenshot.mark_capture(win, view, None, {"ui_effects": True})
    app.processEvents()
    from PyQt6.QtCore import Qt
    alive = win.findChildren(screenshot.CaptureMark, screenshot.CaptureMark.NAME,
                             Qt.FindChildOption.FindDirectChildrenOnly)
    assert [m for m in alive if m.isVisible()] == [again]
    wait(app, 600)
    app.sendPostedEvents(None, 0)
    app.processEvents()
    assert not [m for m in win.findChildren(screenshot.CaptureMark) if m.isVisible()]
    win.close()


def test_no_capture_corners_without_effects(app, motion, monkeypatch):
    from ike import polish, screenshot
    win, view = _window()
    assert screenshot.mark_capture(win, view, None, {"ui_effects": False}) is None
    monkeypatch.setenv("IKE_REDUCED_MOTION", "1")
    assert screenshot.mark_capture(win, view, None, {"ui_effects": True}) is None
    monkeypatch.setenv("IKE_REDUCED_MOTION", "0")
    monkeypatch.setitem(polish.PARTS, "capture_mark", False)
    assert screenshot.mark_capture(win, view, None, {"ui_effects": True}) is None
    win.close()


def test_the_area_taken_is_the_same_and_has_corners(app, motion):
    from PyQt6.QtCore import QPoint, QPointF, QRect, Qt
    from PyQt6.QtGui import QMouseEvent

    from ike import screenshot
    win, view = _window()
    app.processEvents()
    got = []
    picker = screenshot.AreaPicker(view, win, got.append)
    picker.rect_ = QRect(40, 40, 200, 120)
    shown = picker.grab().toImage()
    # P4: the corner of the area in the accent, the frame thinner
    corner = shown.pixelColor(40, 41)
    assert corner.blue() > corner.red() + 60, corner.name()

    def mouse(kind, x, y):
        button = Qt.MouseButton.LeftButton
        return QMouseEvent(kind, QPointF(x, y), QPointF(picker.mapToGlobal(QPoint(x, y))), button,
                           button if kind != QMouseEvent.Type.MouseButtonRelease else Qt.MouseButton.NoButton,
                           Qt.KeyboardModifier.NoModifier)
    picker.mousePressEvent(mouse(QMouseEvent.Type.MouseButtonPress, 40, 40))
    picker.mouseMoveEvent(mouse(QMouseEvent.Type.MouseMove, 240, 160))
    picker.mouseReleaseEvent(mouse(QMouseEvent.Type.MouseButtonRelease, 240, 160))
    assert len(got) == 1 and got[0] is not None
    expected = view.grab().copy(got[0].rect().translated(40, 40)).toImage()
    assert got[0].toImage().convertToFormat(expected.format()) == expected   # the page only, no corners
    marks = [m for m in win.findChildren(screenshot.CaptureMark) if m.isVisible()]
    assert len(marks) == 1 and marks[0].target.width() <= 201
    win.close()
