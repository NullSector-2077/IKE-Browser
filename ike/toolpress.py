"""A toolbar button's icon moves once when it is clicked (1.1.44, the owner: "the broom could pretend
to sweep, the others turn or move in some way").

Each button has its own movement, of about a second, kept inside its own frame: Back and Forward take two steps
their way, Home hops, the reader's page turns, the screenshot's shutter closes with a flash,
picture-in-picture jumps to its corner, the split view parts, the private window hides a moment,
the broom sweeps and raises a little dust, Zoom and Site resources pulse, the bookmarks tilt out
of their shelf, the printer feeds its sheet, Send flies off and comes back. The buttons that move
on their own already (Reload and Stop, the Dark Engine's sun and moon, Downloads) keep theirs.

Only the icon moves, drawn by the toolbar's own style (polish.RoundHoverStyle, `paint`): the
button and its frame stay. At most effects.FRAME_CAP pictures a second, only the button painted
again, its length at the desktop's animation speed (effects.duration), nothing left running at
its end; as long as chosen in the toolbar's menu (half a second, one, two, or none: SPEEDS); none
with "Interface effects" off, with reduced motion, in battery saver (effects.on) or
while the toolbar is being arranged.
"""

import math

from PyQt6.QtCore import QEasingCurve, QObject, QPointF, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QIcon, QPainter, QPalette

from . import effects

# the movement of each kind and its length in ms at the usual choice, one second (at the desktop's usual
# speed), so that the eye follows it (the owner: half a second showed nothing; of 2 s, 1 s and 0.5 s, 1 s)
MS = {"left": 1000, "right": 1000, "hop": 1000, "page": 1000, "shutter": 1000, "corner": 1000, "split": 1000,
      "hide": 1100, "sweep": 1300, "pulse": 1000, "tilt": 1000, "feed": 1000, "fly": 1200}
# the toolbar's buttons (config.TOOLBAR_ITEMS, and the fixed Back, Forward and Home) -> their movement
KINDS = {"back": "left", "forward": "right", "home": "hop", "reader": "page", "screenshot": "shutter",
         "pip": "corner", "split": "split", "private": "hide", "cleansite": "sweep", "zoom": "pulse",
         "bookmarks": "tilt", "print": "feed", "send": "fly", "resources": "pulse"}
# the lengths the user chooses in the toolbar's menu (the owner: "0.5, 1, 2" and off), in seconds;
# MS is the movements at 1 s, the others are as much shorter or longer
SPEEDS = (0, 0.5, 1.0, 2.0)
KIND = "ike_press"          # a button's property while it moves: its kind
AT = "ike_press_t"          # and how far it is, 0..1


def seconds(config):
    """The length chosen for the movements (config "button_press_s"; 0: none)."""
    s = config.get("button_press_s", 1.0)
    return s if s in SPEEDS else 1.0


def fill_speed_menu(menu, config):
    """Fill menu (in the toolbar's own menu, or on the strip shown while it is arranged) with the
    choices of how long the buttons move: none, half a second, one, two (the owner)."""
    from PyQt6.QtGui import QActionGroup

    from .i18n import T
    from .icons import themed
    menu.clear()
    group = QActionGroup(menu)
    names = (T("No animation"), T("Half a second"), T("One second"), T("Two seconds"))
    looks = ("process-stop", ("media-seek-forward", "media-skip-forward", "media-playback-start"), "media-playback-start",
             "media-playback-start")
    for value, name, look in zip(SPEEDS, names, looks):
        a = menu.addAction(themed(look), name)
        a.setCheckable(True)
        a.setChecked(value == seconds(config))
        group.addAction(a)
        a.triggered.connect(lambda _c=False, v=value: _choose(config, v))


def _choose(config, value):
    config["button_press_s"] = value
    config.save()


def mark(action, key):
    """Give a toolbar action its movement (KINDS[key]); its button moves when it is clicked."""
    action.setProperty(KIND, KINDS[key])


class Presses(QObject):
    """The movements of one toolbar's buttons (watched by polish.HoverGlides, which hands the
    clicks over). One movement per button at a time: a new click starts it again."""

    def __init__(self, bar, config):
        super().__init__(bar)
        self.bar, self.config = bar, config
        self.anims = {}
        self.played = 0             # movements started (for the tests)

    def pressed(self, button):
        """A click on button: its movement, if its action has one and effects are on now."""
        act = button.defaultAction()
        kind = act.property(KIND) if act is not None else None
        mover = getattr(self.bar.window(), "toolbar_mover", None)
        from .polish import moving
        if (not kind or not button.isEnabled() or not button.isVisible() or not moving(self.config, "button_press")
                or not seconds(self.config) or getattr(mover, "customising", False)):
            return
        old = self.anims.pop(button, None)
        if old is not None:
            old.stop()
            old.deleteLater()
        anim = QVariantAnimation(self)
        anim.setDuration(effects.duration(round(MS[kind] * seconds(self.config))))
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.Linear)
        anim.valueChanged.connect(effects.paced(lambda v, b=button, k=kind: self._step(b, k, float(v))))
        anim.finished.connect(lambda b=button, a=anim: self._end(b, a))
        self.anims[button] = anim
        self.played += 1
        self._step(button, kind, 0.0)
        anim.start()

    def _step(self, button, kind, t):
        try:
            button.setProperty(KIND, kind)
            button.setProperty(AT, t)
            button.update()
        except RuntimeError:          # the button went (the toolbar rearranged) while it moved
            pass

    def _end(self, button, anim):
        if self.anims.get(button) is anim:
            del self.anims[button]
            try:
                button.setProperty(KIND, None)
                button.update()
            except RuntimeError:
                pass
        anim.deleteLater()


def bump(t):
    """0 -> 1 -> 0 over the movement, soft at both ends."""
    return math.sin(math.pi * max(0.0, min(1.0, t)))


def twice(t):
    """bump twice over the movement."""
    return bump((2 * t) % 1.0) if t < 1 else 0.0


def paint(p, widget, icon, rect, size, frame):
    """Draw the moving icon of widget (its property KIND, at AT) centred in rect, at size, kept
    inside frame (the button less its edge)."""
    kind, t = widget.property(KIND), float(widget.property(AT) or 0.0)
    mode = QIcon.Mode.Normal if widget.isEnabled() else QIcon.Mode.Disabled
    state = QIcon.State.On if widget.isChecked() else QIcon.State.Off
    pm = icon.pixmap(size, widget.devicePixelRatioF(), mode, state)
    box = QRectF(0, 0, size.width(), size.height())
    box.moveCenter(QRectF(rect).center())
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setClipRect(frame)
    MOVES.get(kind, _plain)(p, pm, box, t, widget.palette())
    p.restore()


def _plain(p, pm, box, t, pal):
    p.drawPixmap(box, pm, QRectF(pm.rect()))


def _around(p, point, angle=0.0, sx=1.0, sy=1.0):
    p.translate(point)
    p.rotate(angle)
    p.scale(sx, sy)
    p.translate(-point)


def _step_left(p, pm, box, t, pal):
    p.translate(-box.width() * 0.2 * twice(t), 0)
    _plain(p, pm, box, t, pal)


def _step_right(p, pm, box, t, pal):
    p.translate(box.width() * 0.2 * twice(t), 0)
    _plain(p, pm, box, t, pal)


def _hop(p, pm, box, t, pal):
    # up and down once, the house a little squashed as it lands
    p.translate(0, -box.height() * 0.18 * bump(min(1.0, t / 0.8)))
    land = bump(max(0.0, (t - 0.75) / 0.25))
    _around(p, QPointF(box.center().x(), box.bottom()), 0, 1 + 0.08 * land, 1 - 0.1 * land)
    _plain(p, pm, box, t, pal)


def _page(p, pm, box, t, pal):
    # the page turns: narrower and back, as a leaf seen edge on
    _around(p, box.center(), 0, 1 - 0.55 * bump(t), 1.0)
    _plain(p, pm, box, t, pal)


def _shutter(p, pm, box, t, pal):
    _around(p, box.center(), 0, 1 - 0.2 * bump(t), 1 - 0.2 * bump(t))
    _plain(p, pm, box, t, pal)
    flash = bump(max(0.0, (t - 0.35) / 0.65)) * (1 - t)
    if flash > 0:
        c = QColor(pal.color(QPalette.ColorRole.Highlight)).lighter(170)
        c.setAlphaF(min(1.0, 1.4 * flash))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(box.center(), box.width() * 0.42, box.height() * 0.42)


def _corner(p, pm, box, t, pal):
    d = box.width() * 0.14 * bump(t)
    p.translate(d, d)
    _plain(p, pm, box, t, pal)


def _split(p, pm, box, t, pal):
    d = box.width() * 0.12 * bump(t)
    half = QRectF(pm.rect())
    half.setWidth(half.width() / 2)
    left = QRectF(box.left(), box.top(), box.width() / 2, box.height())
    p.drawPixmap(left.translated(-d, 0), pm, half)
    p.drawPixmap(left.translated(box.width() / 2 + d, 0), pm, half.translated(half.width(), 0))


def _hide(p, pm, box, t, pal):
    p.setOpacity(p.opacity() * (1 - 0.8 * bump(t)))
    _around(p, box.center(), 0, 1 - 0.1 * bump(t), 1 - 0.1 * bump(t))
    _plain(p, pm, box, t, pal)


def _sweep(p, pm, box, t, pal):
    # the broom swings from the top of its handle, twice, less the second time; dust puffs out low
    angle = 16 * math.sin(2 * math.pi * 2 * t) * (1 - t)
    p.save()
    _around(p, QPointF(box.center().x(), box.top()), angle)
    _plain(p, pm, box, t, pal)
    p.restore()
    dust = QColor(pal.color(QPalette.ColorRole.WindowText))
    p.setPen(Qt.PenStyle.NoPen)
    for i, (dx, rise) in enumerate(((-0.45, 0.25), (0.42, 0.3), (-0.1, 0.42))):
        u = (t - 0.18 - 0.12 * i) / 0.55
        if not 0 < u < 1:
            continue
        dust.setAlphaF(0.55 * (1 - u))
        p.setBrush(dust)
        at = QPointF(box.center().x() + dx * box.width() * (0.4 + 0.6 * u),
                     box.bottom() - rise * box.height() * u)
        p.drawEllipse(at, box.width() * 0.06, box.width() * 0.06)


def _pulse(p, pm, box, t, pal):
    _around(p, box.center(), 0, 1 + 0.18 * twice(t), 1 + 0.18 * twice(t))
    _plain(p, pm, box, t, pal)


def _tilt(p, pm, box, t, pal):
    _around(p, box.bottomLeft(), -14 * bump(t))
    _plain(p, pm, box, t, pal)


def _feed(p, pm, box, t, pal):
    p.translate(0, box.height() * 0.14 * twice(t))
    _plain(p, pm, box, t, pal)


def _fly(p, pm, box, t, pal):
    # off to the top right and out, then back in from the left
    if t < 0.5:
        u = t / 0.5
        p.translate(box.width() * 1.2 * u * u, -box.height() * 0.9 * u * u)
        p.setOpacity(p.opacity() * (1 - u))
    else:
        v = (t - 0.5) / 0.5
        p.translate(-box.width() * 0.8 * (1 - v) ** 2, 0)
        p.setOpacity(p.opacity() * v)
    _plain(p, pm, box, t, pal)


MOVES = {"left": _step_left, "right": _step_right, "hop": _hop, "page": _page, "shutter": _shutter,
         "corner": _corner, "split": _split, "hide": _hide, "sweep": _sweep, "pulse": _pulse, "tilt": _tilt,
         "feed": _feed, "fly": _fly}
