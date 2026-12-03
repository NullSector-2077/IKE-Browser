"""The small extra effects of the interface: short fades, gliding hover of the
buttons I.K.E. draws itself, the smooth advance of the loading line and the
turning mark on a tab that is loading.

They are light on purpose (no blur, no shadows, nothing that keeps running
while the interface is still) and all of them are off when the user turns
"Interface effects" off in Settings or the desktop asks for reduced motion.
Without them everything works the same, changing at once.

The owner's choices P1 and P2 of the effects study:
- the transitions follow the desktop's animation speed, not only its
  "Instant": Plasma's slider (kdeglobals, AnimationDurationFactor) makes them
  slower or quicker (duration()); the rhythms that repeat (the shield's
  pulses, the speaker, the loading mark) keep their own pace;
- what moves over the page is drawn at most FRAME_CAP times a second
  (paced(), Glide's fps): Qt moves an animation about 60 times a second, and
  over the page each picture makes the window put the page together again.
  Small parts (a switch, an icon) keep Qt's pace: there a step costs more than
  its picture. One movement at a time in a place: a new effect does not start
  over another one running in the same part of the window.
"""

import os
import time

from PyQt6.QtCore import QEasingCurve, QObject, QPropertyAnimation, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap

from . import battery

FADE_MS = 120
HOVER_MS = 110
LINE_MS = 160
SPIN_MS = 90                  # one step of the loading mark
SPIN_STEP = 30                # degrees per step
FRAME_CAP = 30                # pictures a second, at most, of what moves over the page (P2)
SPEED_RANGE = (0.1, 4.0)      # the desktop's animation speed, as followed: never more than 4 times slower (P1)
_checked = {"at": -1e9, "reduced": False, "factor": 1.0}


def _ini_value(path, key):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                name, sep, value = line.partition("=")
                if sep and name.strip() == key:
                    return value.strip()
    except OSError:
        pass
    return None


def _desktop_motion():
    """(no animations asked, Plasma's animation speed factor: 1.0 when not said)."""
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    # Plasma: System Settings → Animation speed ("Instant": 0)
    factor = _ini_value(os.path.join(base, "kdeglobals"), "AnimationDurationFactor")
    if factor is not None:
        try:
            f = float(factor)
            return f <= 0, (f if f > 0 else 1.0)
        except ValueError:
            pass
    # GTK desktops (and what Plasma writes for GTK programs)
    for folder in ("gtk-4.0", "gtk-3.0"):
        value = _ini_value(os.path.join(base, folder, "settings.ini"), "gtk-enable-animations")
        if value is not None:
            return value.lower() in ("0", "false"), 1.0
    return False, 1.0


def _desktop_reduced():
    return _desktop_motion()[0]


def _look():
    """The desktop's choices, looked up again every few seconds (a change is
    followed without a restart; the same reading for both answers)."""
    now = time.monotonic()
    if now - _checked["at"] > 5.0:
        _checked["at"] = now
        _checked["reduced"], _checked["factor"] = _desktop_motion()


def reduced_motion():
    """True when the desktop is set to show no animations (looked up again
    every few seconds, so a change is followed without a restart)."""
    forced = os.environ.get("IKE_REDUCED_MOTION")
    if forced in ("0", "1"):
        return forced == "1"
    _look()
    return _checked["reduced"]


def speed():
    """How much longer (over 1) or shorter the desktop wants its animations
    (Plasma's animation speed, P1); 1 where nothing is said, and when the
    tests set IKE_REDUCED_MOTION."""
    if os.environ.get("IKE_REDUCED_MOTION") in ("0", "1"):
        return 1.0
    _look()
    lo, hi = SPEED_RANGE
    return max(lo, min(hi, float(_checked["factor"])))


def duration(ms):
    """ms of a transition at the desktop's animation speed (P1)."""
    return max(1, round(ms * speed()))


def paced(step, fps=FRAME_CAP):
    """step(v), at most fps times a second; a value of 1 or more (the end) is
    always passed on (P2)."""
    gap = 1.0 / fps
    last = [-1e9]

    def call(v):
        now = time.monotonic()
        if float(v) >= 1.0 or now - last[0] >= gap:
            last[0] = now
            step(v)
    return call


_app = {"config": None}


def use_config(config):
    """The application's settings, for the parts that are not handed them (the switches); set
    once by the application (the effects study)."""
    _app["config"] = config


def app_config():
    return _app["config"]


def on(config):
    """Are the extra effects to be shown now?"""
    try:
        wanted = bool(config["ui_effects"])
    except (KeyError, TypeError):
        wanted = True
    return wanted and not reduced_motion() and not battery.saving()   # battery saver (1.1.24)


class _Fader(QObject):
    """The fade of one popup: a child of the popup, so it lives and dies with
    it on Qt's side, and Python keeps it for as long as Qt does.

    The fade used to be kept as a Python attribute of the popup's wrapper.
    Qt keeps a popup (a submenu, the address bar's suggestion list) whose
    Python wrapper Python may free; with Python 3.14 and PyQt 6.12 (Arch) the
    animation's slots went with the wrapper and the next frame called freed
    memory: the browser crashed while a menu or the suggestions opened."""

    NAME = "ike_fader"

    def __init__(self, widget):
        super().__init__(widget)
        self.setObjectName(self.NAME)
        self.widget = widget
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._value)
        self.anim.finished.connect(self._end)

    @classmethod
    def of(cls, widget, make=True):
        f = widget.findChild(cls, cls.NAME, Qt.FindChildOption.FindDirectChildrenOnly)
        if f is None and make:
            f = cls(widget)
        return f

    def _value(self, v):
        self.widget.setWindowOpacity(float(v))

    def _end(self):
        self.widget.setWindowOpacity(1.0)


def fade_in(widget, config, ms=FADE_MS):
    """Let a menu or panel appear with a short fade. Call it when the popup is
    about to show. Where the desktop cannot change a window's opacity nothing
    happens, and the popup appears as before."""
    if not on(config):
        f = _Fader.of(widget, make=False)
        if f is not None:
            f.anim.stop()
            widget.setWindowOpacity(1.0)
        return
    f = _Fader.of(widget)
    f.anim.stop()
    f.anim.setDuration(duration(ms))
    widget.setWindowOpacity(0.0)
    f.anim.start()

def cross_fade(widgets, config, ms=200):
    """Call just before the look of widgets changes: a picture of each as it is
    now is laid over it and fades away, so a new theme comes in softly. Used
    for the bars of a window, never for the page (its picture may be empty)."""
    from PyQt6.QtWidgets import QGraphicsOpacityEffect, QLabel
    if not on(config):
        return 0
    n = 0
    for w in widgets:
        if w is None or not w.isVisible() or w.width() < 2 or w.height() < 2:
            continue
        shot = QLabel(w)
        shot.setObjectName("ike_theme_fade")
        shot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        shot.setPixmap(w.grab())
        shot.setGeometry(w.rect())
        effect = QGraphicsOpacityEffect(shot)
        shot.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", shot)
        anim.setDuration(duration(ms))
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.finished.connect(shot.deleteLater)
        shot.show()
        shot.raise_()
        anim.start()
        n += 1
    return n


def fading(menu, config):
    """Make a QMenu fade in each time it opens."""
    menu.aboutToShow.connect(lambda m=menu: fade_in(m, config))
    menu.aboutToHide.connect(lambda m=menu: _settle(m))
    return menu


def _settle(widget):
    f = _Fader.of(widget, make=False)
    if f is not None:
        f.anim.stop()
    widget.setWindowOpacity(1.0)


class Glide(QObject):
    """A level between 0 and 1 that glides to its target, for the hover of a
    button drawn by I.K.E.: changed() is called at each step to repaint.
    fps: at most so many repaints a second (0: every step of Qt's), P2."""

    def __init__(self, parent, config, changed, ms=HOVER_MS, fps=0):
        super().__init__(parent)
        self.config, self.changed, self.ms, self.fps = config, changed, ms, fps
        self.value = 0.0
        self.target = 0.0
        self._anim = None
        self._shown_at = -1e9

    @property
    def moving(self):
        return self._anim is not None and self._anim.state() == QVariantAnimation.State.Running

    def to(self, target):
        target = 1.0 if target else 0.0
        self.target = target
        if not on(self.config):
            if self._anim is not None:
                self._anim.stop()
            self.value = target
            self.changed()
            return
        if self._anim is None:
            self._anim = QVariantAnimation(self)
            self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim.valueChanged.connect(self._step)
        self._anim.stop()
        self._anim.setDuration(duration(self.ms * abs(target - self.value)))
        self._anim.setStartValue(float(self.value))
        self._anim.setEndValue(target)
        self._anim.start()

    def jump(self, target):
        if self._anim is not None:
            self._anim.stop()
        self.value = self.target = 1.0 if target else 0.0

    def _step(self, v):
        self.value = float(v)
        if self.fps and self.value != self.target:
            now = time.monotonic()
            if now - self._shown_at < 1.0 / self.fps:
                return                   # the next picture shows this step too
            self._shown_at = now
        self.changed()


def blend(a, b, t):
    """The colour t of the way from a to b (alpha included)."""
    a, b = QColor(a), QColor(b)
    t = max(0.0, min(1.0, t))
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t), round(a.alpha() + (b.alpha() - a.alpha()) * t))


_marks = {}                  # (icon, angle, colour): the mark's picture (1.1.23)


def loading_icon(base, angle, palette):
    """A tab icon with the small mark of a page that is loading: an open ring
    in the accent colour over the icon's upper left corner, turned by angle.

    The twelve pictures of a tab's mark are drawn once and kept (1.1.23: one
    new picture at every step, eleven times a second, while a page loaded)."""
    colour = palette.color(QPalette.ColorRole.Highlight)
    key = (base.cacheKey(), int(angle) % 360, colour.rgba())
    ic = _marks.get(key)
    if ic is not None:
        return ic
    if len(_marks) >= 240:
        _marks.clear()
    ic = _marks[key] = _loading_icon(base, angle, colour)
    return ic


def _loading_icon(base, angle, colour):
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    base.paint(p, 0, 0, 32, 32)
    # the corner is cleared, so the mark reads on any tab colour
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0))
    p.drawEllipse(QRectF(-1, -1, 19, 19))
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    pen = QPen(colour, 3.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(2.5, 2.5, 12, 12), int(-angle * 16), 270 * 16)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)
