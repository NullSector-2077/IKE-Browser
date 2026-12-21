"""Small touches of the interface (1.1.3): the mark of the current tab that
glides, titles that fade out at the edge, icons that change with a short
fade, a rounded address field, suggestions with site icons, the zoom sign,
bars that fade in.

Everything uses the colours of the theme in use (the desktop's, or an
interface theme): no colour of its own. Nothing keeps running while the
interface is still; the speaker of a tab that plays sound is the only thing
that moves for a while, and only while the sound plays. The moving parts
follow "Interface effects" and the desktop's reduced-motion choice
(effects.on): without them everything changes at once.

Each touch can be switched off on its own in PARTS, without touching the
others.
"""

import functools
import math
import time

from PyQt6.QtCore import QEasingCurve, QObject, QPoint, QPointF, QRect, QRectF, QSize, QSizeF, Qt, QVariantAnimation
from PyQt6.QtGui import (
    QColor,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPalette,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWidgets import QProxyStyle, QStyle, QStyledItemDelegate, QStyleOptionTab, QToolButton, QWidget

from . import effects, toolpress
from .icons import PaintedEngine

PARTS = {
    "tab_mark": True,        # the line under the current tab, gliding to the new one
    "title_fade": True,      # long tab titles fade out instead of ending in "…"
    "icon_fade": True,       # a tab's icon changes with a short fade
    "row_hover": True,       # vertical tabs: the hover colour comes and goes softly
    "row_enter": True,       # vertical tabs: a new row fades in
    "audio_pulse": True,     # the speaker of a tab playing sound pulses gently
    "url_pill": False,       # the address field's edge lights up softly when used (off: at once, as the system's, 1.1.6)
    "url_popup": True,       # suggestions: taller rows with the site's icon
    "zoom_mark": True,       # a sign in the address field when the page is not at its usual zoom
    "reload_fade": True,     # Reload and Stop change with a short fade
    "bar_fade": True,        # find bar, repair bar and full-screen notice fade in
    "preview_fade": True,    # the tab preview fades in and changes softly
    "download_pop": True,    # a finished download shows a tick with a small pop
    # 1.1.5
    "shield_pulse": False,   # a ring opened once around the shield when it blocked something (off since 1.1.34, the owner)
    "shield_interference": True,  # 1.1.32: two pulses run round the shield while a protection may break the site (interference.py)
    "shield_bars": True,     # the shield panel: what was blocked on the site, as bars by kind
    "download_rows": True,   # the downloads window: file icons and a progress bar in each row
    "engine_icon": True,     # suggestions: the search engine's own icon on the search rows
    "reader_tools": True,    # reader mode: light, sepia or dark, and the size of the text
    # 1.1.6
    "window_hover": True,    # minimize / maximize: a soft circle under the mouse, as the close button
    "download_arrow": True,  # the arrow of the Downloads button moves while files arrive
    "chrome_edge": True,     # a thin line between the bars and the page
    "vtabs_edge": True,      # 1.1.19: the sliding vertical tabs' panel ends in a separator line, as in Dolphin
    # 1.1.7
    "toasts": True,          # short messages (zoom, notes) in a rounded pill over the page, not the status bar
    "find_pill": True,       # find bar: "3 of 12" in a pill, the field tinted when nothing is found
    "shield_count": False,   # a small "+N" rose from the shield when its number grew (off since 1.1.34, the owner)
    "shield_roll": True,     # 1.1.34: the shield's number turns as the wheel of a mechanical counter
    "shield_trail": True,    # 1.1.34: a light runs along the number's rails, there and back every 2 s, in the level's colour
    "panel_icons": True,     # the site's icon beside its name in the shield and site panels
    "settings_fade": True,   # Settings: the pages change with a short fade
    # 1.1.9
    "star_pop": True,        # the bookmark star fills with a small pop when a page is saved
    "shield_fade": True,     # the shield's icon fades from one protection level to the next
    "tab_unseen": True,      # a dot on a background tab that finished loading, until it is opened
    "vtab_close": True,      # vertical tabs: a closed row fades out
    "toolbar_hover": True,   # toolbar buttons: a soft round highlight under the mouse, as the window buttons
    "bars_grow": True,       # the shield panel's bars grow from zero when it opens
    # 1.1.23
    "tab_hover": True,       # horizontal tabs: the hover colour comes and goes softly
    "tab_enter": True,       # horizontal tabs: a new tab's title and icon fade in
    "tab_close": True,       # horizontal tabs: a closed tab fades out
    # 1.1.24
    "tab_raised": True,      # horizontal tabs: the current tab a shade lighter, as if raised
    "tab_close_glow": True,  # horizontal tabs: the close button glows red under the mouse
    "tab_slide": True,       # tabs slide aside while one is dragged (horizontal and vertical)
    "vtabs_resize": True,    # the vertical tabs' panel widens and narrows smoothly (icons only <-> titles)
    "tab_tear_off": True,    # a tab dragged out of the window opens in a new window
    "osd": True,             # quick actions (copy, bookmark, screenshot, zoom): a small box with an icon
    "tooltip_fade": True,    # tooltips fade in and out
    "find_slide": True,      # the find bar slides in from the bottom; its field flashes red on no match
    "gestures": True,        # touchpad: swipe for back and forward, pinch to zoom
    "key_hints": True,       # Ctrl or Alt held for a second: the toolbar buttons show their keys
    "group_fold": True,      # a tab group folds and unfolds smoothly
    # 1.1.30 (the owner)
    "download_fly": True,    # a file that starts downloading flies to the Downloads button
    "swipe_arrow": True,     # touchpad: an arrow at the edge shows the swipe back or forward coming
    # 1.1.31 (the owner)
    "dark_morph": True,      # the page mode's sun turns into the moon (and back), not a plain swap
    "page_fade": True,       # the old page fades into the new one (and into its dark colours), pagefade.py
    "shield_flip": True,     # the shield's octagon turns half a turn, as a coin, to the new level
    # the owner's choices of the effects study
    "switch_slide": True,    # A: a switch's knob slides to its other end, the track taking the accent
    "settings_mark": True,   # B: Settings: the accent bar beside the page in view glides to the next
    "capture_mark": True,    # F: a screenshot: four corners close round what was taken; P4: the area's corners
    "button_press": True,    # 1.1.44 (the owner): a toolbar button's icon moves once when clicked (toolpress.py)
}

MARK_MS = 180
# 1.1.23: one corner radius for everything I.K.E. draws (Breeze's frame
# radius); thin bars take half of it
RADIUS = 5.0
FRAME_MS = 1 / 30            # the "+N" and the ring of the shield: 30 pictures a second
ICON_MS = 180
ENTER_MS = 170
FADE_PX = 24                 # how long the fade at the end of a cut title is
AUDIO_PERIOD = 1.4           # seconds of one pulse of the speaker
AUDIO_TICK = 90              # ms between two steps of the pulse


CLOSE_SIZE = 18              # closebutton.CloseButtonStyle's own disc
SLIDE_MS = 200               # tabs sliding aside (1.1.24), when the style names no time of its own
_closers = {}


def closer(size):
    """The close button of the vertical tabs and of the window
    (closebutton.CloseButtonStyle, Plasma's look), at size px: one of each
    size, made once (it reads the desktop's settings)."""
    c = _closers.get(size)
    if c is None:
        from .closebutton import CloseButtonStyle
        c = _closers[size] = CloseButtonStyle()
        c.SIZE = size
    return c


def close_red():
    """The desktop's negative colour (Breeze's red; KDE's ForegroundNegative
    when it is set), as the close buttons use it."""
    return QColor(closer(CLOSE_SIZE).negative)


_alive = set()


def keep(obj):
    """Keep the Python side of obj (a passing picture, an overlay) until Qt
    destroys it: a Qt child held by Qt alone loses its Python methods to
    Python's collector (Python 3.14 and PyQt 6.12: its painting and its
    animation's steps were gone)."""
    _alive.add(obj)
    obj.destroyed.connect(functools.partial(_alive.discard, obj))
    return obj


def part(name):
    return bool(PARTS.get(name))


def moving(config, name):
    """Is this touch on and allowed to move now?"""
    return part(name) and effects.on(config)


def accent(widget):
    return widget.palette().color(QPalette.ColorRole.Highlight)


# --- two icons in one, for the fades -------------------------------------
class BlendIconEngine(PaintedEngine):
    """a, fading into b: t = 0 shows a, t = 1 shows b."""

    def __init__(self, a, b, t):
        super().__init__()
        self.a, self.b, self.t = QIcon(a), QIcon(b), max(0.0, min(1.0, t))

    def clone(self):
        return BlendIconEngine(self.a, self.b, self.t)

    def paint(self, painter, rect, mode, state):
        painter.save()
        base = painter.opacity()
        if self.t < 1 and not self.a.isNull():
            painter.setOpacity(base * (1 - self.t))
            self.a.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        if self.t > 0 and not self.b.isNull():
            painter.setOpacity(base * self.t)
            self.b.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        painter.restore()


def blend_icon(a, b, t):
    return QIcon(BlendIconEngine(a, b, t))


class MorphIconEngine(BlendIconEngine):
    """a turning into b (1.1.31, the sun and the moon of the page mode): a turns away a quarter of a
    turn, smaller and fading, while b turns in from the other side, growing to its size."""

    def paint(self, painter, rect, mode, state):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        base, c = painter.opacity(), QRectF(rect).center()
        # the first goes in the first half or so, the second comes in the second: they hardly overlap
        out, come = max(0.0, 1 - self.t / 0.55), max(0.0, (self.t - 0.45) / 0.55)
        for icon, k, turn in ((self.a, out, (1 - out) * 90), (self.b, come, (come - 1) * 90)):
            if k <= 0 or icon.isNull():
                continue
            painter.save()
            painter.translate(c)
            painter.rotate(turn)
            painter.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k)
            painter.translate(-c)
            painter.setOpacity(base * k)
            icon.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
            painter.restore()
        painter.restore()

    def clone(self):
        return MorphIconEngine(self.a, self.b, self.t)


def morph_icon(a, b, t):
    return QIcon(MorphIconEngine(a, b, t))


class FlipIconEngine(BlendIconEngine):
    """a turning half a turn, as a coin, and showing b on its other side (1.1.31, the owner: the
    shield's octagon when the protection level changes): narrower and narrower, then b wider and
    wider, a little darker while it is edge-on."""

    def paint(self, painter, rect, mode, state):
        t = self.t
        icon, k = (self.a, 1 - 2 * t) if t < 0.5 else (self.b, 2 * t - 1)
        if icon.isNull():
            return
        k = math.sin(k * math.pi / 2)                 # as a turning coin seen from the front
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        c = QRectF(rect).center()
        painter.translate(c)
        painter.scale(max(0.04, k), 1.0)
        painter.translate(-c)
        painter.setOpacity(painter.opacity() * (0.55 + 0.45 * k))
        icon.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        painter.restore()

    def clone(self):
        return FlipIconEngine(self.a, self.b, self.t)


def flip_icon(a, b, t):
    return QIcon(FlipIconEngine(a, b, t))


def fade_icon(owner, key, old, new, config, apply, ms=ICON_MS, name="icon_fade", blend=blend_icon, every=0.2):
    """Show new in place of old with a short fade: apply(icon) is called at each
    step and, at the end, with new itself. Without effects: new at once.
    blend: how the two are mixed (morph_icon: turning); every: the least step."""
    fades = owner.__dict__.setdefault("_ike_icon_fades", {})
    anim = fades.get(key)
    running = anim is not None and anim.state() == QVariantAnimation.State.Running
    if (old is None or old.isNull()) and running and moving(config, name):
        anim.ike_to = new                # the same fade goes on, to the newest icon
        return anim
    if anim is not None:
        anim.stop()
        fades.pop(key, None)
        anim.deleteLater()               # 1.1.36: a replaced fade went on living under its owner
    if old is None or old.isNull() or not moving(config, name):
        apply(new)
        return None
    anim = QVariantAnimation(owner)
    anim.ike_to = new
    anim.setDuration(effects.duration(ms))
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.ike_last = 0.0

    def step(v):
        # a handful of steps is enough for a 16-pixel icon, and each one asks the tab bar to lay out again
        v = float(v)
        if v - anim.ike_last >= every:
            anim.ike_last = v
            apply(blend(old, anim.ike_to, v))
    anim.valueChanged.connect(step)

    def done():
        if fades.get(key) is anim:
            fades.pop(key, None)
            apply(anim.ike_to)
        # 1.1.36 (performance audit, L-1): an ended fade was a child of the window for
        # the window's whole life, holding its icons and, through apply, the closed tab
        anim.deleteLater()
    anim.finished.connect(done)
    fades[key] = anim
    apply(blend(old, new, 0.0))
    anim.start()
    return anim


# --- a widget inside the window that fades in -----------------------------
def fade_child(widget, config, ms=140):
    """A bar or notice inside the window appears with a short fade (an opacity
    effect that is taken off again at the end)."""
    from PyQt6.QtWidgets import QGraphicsOpacityEffect
    if not moving(config, "bar_fade"):
        return None
    old = getattr(widget, "_ike_child_fade", None)
    if old is not None:
        try:
            old.stop()
            old.deleteLater()           # 1.1.36: not left as a child of the bar
        except RuntimeError:
            pass
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    anim = QVariantAnimation(widget)
    anim.setDuration(effects.duration(ms))
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def step(v):
        try:
            effect.setOpacity(float(v))
        except RuntimeError:               # the effect went with the widget
            anim.stop()

    def done():
        widget._ike_child_fade = None
        if widget.graphicsEffect() is effect:
            widget.setGraphicsEffect(None)  # nothing left between the bar and the screen
        anim.deleteLater()               # 1.1.36: one animation per fade was left behind
    anim.valueChanged.connect(step)
    anim.finished.connect(done)
    widget._ike_child_fade = anim
    anim.start()
    return anim


# --- a tab group folding and unfolding (1.1.24) --------------------------------
FOLD_MS = 200


class FoldStrip(QWidget):
    """A picture of the tab bar (or of the vertical list) over it while a
    group's tabs fold into its first tab or come out of it: the part they
    take (span, x or y) narrows to nothing, fading, and what follows moves
    up to close it (or the other way round). The bar itself changed at
    once; at the end this picture matches it and goes."""

    def __init__(self, widget, picture, span, vertical, folding, ms=FOLD_MS):
        super().__init__(widget)
        self.setObjectName("ike_fold")
        keep(self)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(True)
        self.setBackgroundRole(QPalette.ColorRole.Window)
        self.picture, self.span, self.vertical, self.folding = picture, span, vertical, folding
        self.setGeometry(widget.rect())
        self.t = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(effects.duration(ms))
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._step)
        self.anim.finished.connect(self.deleteLater)
        self.show()
        self.raise_()
        self.anim.start()

    def _step(self, v):
        self.t = float(v)
        self.update()

    def open_part(self):
        """How much of the span shows now (0..1)."""
        return 1.0 - self.t if self.folding else self.t

    def paintEvent(self, _event):
        a, b = self.span
        k = self.open_part()
        size = round((b - a) * k)
        pm = self.picture
        dpr = pm.devicePixelRatio() or 1.0
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        W, H = self.width(), self.height()

        def src(x, y, w, h):
            return QRectF(x * dpr, y * dpr, w * dpr, h * dpr)
        if not self.vertical:
            p.drawPixmap(QRectF(0, 0, a, H), pm, src(0, 0, a, H))
            p.save()
            p.setOpacity(k)
            p.drawPixmap(QRectF(a, 0, size, H), pm, src(a, 0, b - a, H))
            p.restore()
            p.drawPixmap(QRectF(a + size, 0, W - b, H), pm, src(b, 0, W - b, H))
        else:
            p.drawPixmap(QRectF(0, 0, W, a), pm, src(0, 0, W, a))
            p.save()
            p.setOpacity(k)
            p.drawPixmap(QRectF(0, a, W, size), pm, src(0, a, W, b - a))
            p.restore()
            p.drawPixmap(QRectF(0, a + size, W, H - b), pm, src(0, b, W, H - b))
        p.end()


# --- a bar that slides in from the bottom (1.1.24) -----------------------------
SLIDE_IN_MS = 160


class FlyingIcon(QWidget):
    """A file's icon flying in an arc from start to end (points of parent),
    smaller and fading as it lands: a download that starts goes to the
    Downloads button (1.1.30, the owner). Under half a second, then gone."""

    MS = 450
    SIZE = 32

    def __init__(self, parent, icon, start, end):
        super().__init__(parent)
        keep(self)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setObjectName("ike_download_fly")
        self.pix = icon.pixmap(QSize(self.SIZE, self.SIZE), self.devicePixelRatioF())
        self.a, self.b = QPointF(start), QPointF(end)
        # the arc's top: above the higher of the two points
        self.c = QPointF((self.a.x() + self.b.x()) / 2, min(self.a.y(), self.b.y()) - 80)
        self.t = 0.0
        self.setGeometry(parent.rect())
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(effects.duration(self.MS))
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        # The effects study (P2): over the page, at most effects.FRAME_CAP pictures a second, and only the
        # icon's own place painted again (it was the whole window, at every step of Qt's)
        self.anim.valueChanged.connect(effects.paced(self._step))
        self.anim.finished.connect(self.deleteLater)
        self._was = QRect()
        self.show()
        self.raise_()
        self.anim.start()

    def _where(self):
        """(centre, side) of the icon now."""
        t, u = self.t, 1 - self.t
        return self.a * (u * u) + self.c * (2 * u * t) + self.b * (t * t), self.SIZE * (1 - 0.5 * t)   # an arc

    def _step(self, v):
        self.t = float(v)
        pos, side = self._where()
        now = QRectF(pos.x() - side / 2, pos.y() - side / 2, side, side).toAlignedRect().adjusted(-2, -2, 2, 2)
        self.update(now.united(self._was))
        self._was = now

    def paintEvent(self, event):
        t = self.t
        pos, side = self._where()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setOpacity(1.0 if t < 0.7 else max(0.0, (1 - t) / 0.3))
        p.drawPixmap(QRectF(pos.x() - side / 2, pos.y() - side / 2, side, side), self.pix,
                     QRectF(self.pix.rect()))
        p.end()


class SwipeArrow(QWidget):
    """A round arrow that comes in from the edge of the page while the fingers
    swipe on the touchpad (1.1.30, the owner): back at the left, forward at the
    right; it fills with the theme's colour when the swipe is far enough to
    act. Drawn only while the fingers move, gone when they lift."""

    D = 40                  # the circle's diameter

    def __init__(self, view):
        super().__init__(view.parentWidget())
        keep(self)
        self.view = view
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setObjectName("ike_swipe_arrow")
        self.back, self.progress = True, 0.0
        self.hide()

    def show_progress(self, back, progress):
        self.back, self.progress = back, max(0.0, min(1.0, progress))
        r = self.view.geometry()
        travel = self.D + 12
        x = r.left() - self.D + int(travel * self.progress) if back else r.right() - int(travel * self.progress)
        self.setGeometry(x, r.center().y() - self.D // 2, self.D, self.D)
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, event):
        pal = self.palette()
        full = self.progress >= 1.0
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(0.35 + 0.65 * self.progress)
        back = pal.color(QPalette.ColorRole.Highlight) if full else pal.color(QPalette.ColorRole.Window)
        p.setPen(QPen(pal.color(QPalette.ColorRole.Mid), 1))
        p.setBrush(back)
        p.drawEllipse(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        ink = pal.color(QPalette.ColorRole.HighlightedText if full else QPalette.ColorRole.WindowText)
        p.setPen(QPen(ink, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        c, a = QPointF(self.rect().center()), self.D * 0.16
        sign = -1 if self.back else 1
        path = QPainterPath(c + QPointF(-sign * a * 0.5, -a))
        path.lineTo(c + QPointF(sign * a * 0.5, 0))
        path.lineTo(c + QPointF(-sign * a * 0.5, a))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()


class SlidingPicture(QWidget):
    """A picture laid over a part of the window that slides from start to
    end (offsets, QPoint) and fades to fade_to, then goes: the find bar
    rising into place (slide_in) and the page leaving on a touchpad swipe
    (gestures.py). The widgets under it are already where they belong;
    only this picture moves (1.1.24)."""

    def __init__(self, parent, picture, rect, start, end, ms, name, fade_to=1.0, fill=None):
        super().__init__(parent)
        self.setObjectName(name)
        keep(self)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if fill is not None:                 # the background the picture leaves behind
            self.setAutoFillBackground(True)
            self.setBackgroundRole(fill)
        self.picture, self.start, self.end, self.fade_to = picture, QPoint(start), QPoint(end), fade_to
        self.setGeometry(rect)
        self.t = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(effects.duration(ms))
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(effects.paced(self._step))      # the effects study (P2): over the page
        self.anim.finished.connect(self.deleteLater)
        self.show()
        self.raise_()
        self.anim.start()

    def _step(self, v):
        self.t = float(v)
        self.update()

    def offset(self):
        """Where the picture is now, from the widget's corner."""
        return QPoint(round(self.start.x() + (self.end.x() - self.start.x()) * self.t),
                      round(self.start.y() + (self.end.y() - self.start.y()) * self.t))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setOpacity(1.0 - (1.0 - self.fade_to) * self.t)
        p.drawPixmap(self.offset(), self.picture)
        p.end()


def slide_in(bar, config, ms=SLIDE_IN_MS):
    """The bar (shown, in its place) slides in from the bottom; None when it
    just appears (effects off, reduced motion)."""
    if not moving(config, "find_slide") or not bar.isVisible():
        return None
    chain, w = [], bar.parentWidget()
    while w is not None:
        chain.append(w)
        w = w.parentWidget()
    for w in reversed(chain):            # the bar's place, now that it is shown
        if w.layout() is not None:
            w.layout().activate()
    if bar.height() < 2:
        return None
    for old in bar.findChildren(SlidingPicture, "ike_slide_in", Qt.FindChildOption.FindDirectChildrenOnly):
        old.anim.stop()
        old.deleteLater()
    return SlidingPicture(bar, bar.grab(), bar.rect(), QPoint(0, bar.height()), QPoint(0, 0), ms,
                          "ike_slide_in", fill=bar.backgroundRole())


# --- the mark of the current tab -------------------------------------------
# Breeze's mark of the current tab (1.1.24, the owner's choice): its accent
# line along the top edge of the tab, following the two rounded top corners
# and not down the sides. Measured from Breeze's own code and render
# (kstyle/breezehelper.cpp, Helper::renderTabBarTab and roundedPath): the
# tab's rectangle TabBar_ActiveEffectSize (3) px tall with the top corners of
# Frame_FrameRadius (5) px, filled with the palette's highlight.
TOP_LINE = 3


def top_line_rect(tab_rect):
    """Where Breeze draws the line of the current tab whose rectangle is tab_rect."""
    r = QRectF(tab_rect)
    return QRectF(r.x(), r.y(), r.width(), TOP_LINE)


def top_line_path(r, radius=RADIUS):
    """Breeze's roundedPath(rect, CornersTop, radius), point for point: its
    arcs reach below the 3 px of the line, so the line's ends follow the
    tab's rounded corners down a little and thin out."""
    d = QSizeF(2 * radius, 2 * radius)
    path = QPainterPath()
    path.moveTo(r.topLeft() + QPointF(radius, 0))
    path.arcTo(QRectF(r.topLeft(), d), 90, 90)
    path.lineTo(r.bottomLeft())
    path.lineTo(r.bottomRight())
    path.lineTo(r.topRight() + QPointF(0, radius))
    path.arcTo(QRectF(r.topRight() - QPointF(2 * radius, 0), d), 0, 90)
    path.closeSubpath()
    return path


def paint_top_line(painter, r, colour):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour)
    painter.drawPath(top_line_path(QRectF(r)))
    painter.restore()


def highlight(widget):
    """The highlight colour as the style reads it for widget: the inactive
    window's own when the window is not active (Breeze's line has it)."""
    pal = widget.palette()
    group = QPalette.ColorGroup.Active if widget.isActiveWindow() else QPalette.ColorGroup.Inactive
    if not widget.isEnabled():
        group = QPalette.ColorGroup.Disabled
    return pal.color(group, QPalette.ColorRole.Highlight)


def raise_veil(colour):
    """The white laid over the current tab where the style does not paint it
    with the window's colour: the same step as raised()."""
    c = QColor(colour)
    white = QColor(255, 255, 255)
    white.setAlphaF(0.045 if c.lightnessF() < 0.5 else 0.45)
    return white


def raised(colour):
    """The background of the current tab, a shade lighter than the window's
    (1.1.24): a little white mixed in, more on a light window, where the
    step to white is shorter."""
    c = QColor(colour)
    k = 0.045 if c.lightnessF() < 0.5 else 0.45
    return effects.blend(c, QColor(255, 255, 255, c.alpha()), k)


class MarkGlide(QObject):
    """Where the mark of the current tab is drawn: the target's rectangle, or on
    the way to it after the current tab changed. name: its switch in PARTS (the effects study:
    the pages' list of Settings has the same mark, "settings_mark")."""

    def __init__(self, widget, config, target, name="tab_mark"):
        super().__init__(widget)
        self.widget, self.config, self.target, self.name = widget, config, target, name
        self._from = None
        self._t = 1.0
        self._shown = None
        self._anim = None
        self.square = False          # square ends
        self.top = False             # Breeze's line along the top of the current tab (1.1.24)

    @property
    def gliding(self):
        return self._anim is not None and self._anim.state() == QVariantAnimation.State.Running

    def current_changed(self, *_):
        start = self._shown
        if start is None or not moving(self.config, self.name) or not self.widget.isVisible():
            if self._anim is not None:
                self._anim.stop()
            self._from = None
            self.widget.update()
            return
        if self._anim is None:
            self._anim = QVariantAnimation(self)
            self._anim.setDuration(effects.duration(MARK_MS))
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim.valueChanged.connect(self._step)
            self._anim.finished.connect(self._end)
        self._anim.stop()
        self._from, self._t = QRectF(start), 0.0
        self._anim.start()

    def _step(self, v):
        self._t = float(v)
        band = self._band()
        if band is None:
            self.widget.update()
        else:
            self.widget.update(band)

    def _band(self):
        """The part of the widget the mark moves through (only that is painted again)."""
        target = self.target()
        if target is None or self._from is None:
            return None
        return self._from.united(QRectF(target)).adjusted(-2, -2, 2, 2).toAlignedRect()

    def _end(self):
        self._from = None
        self.widget.update()

    def rect(self):
        target = self.target()
        if target is None:
            self._shown = None
            return None
        r = QRectF(target)
        if self._from is not None and self.gliding:
            f, t = self._from, self._t
            r = QRectF(f.x() + (r.x() - f.x()) * t, f.y() + (r.y() - f.y()) * t,
                       f.width() + (r.width() - f.width()) * t, f.height() + (r.height() - f.height()) * t)
        self._shown = r
        return r

    def paint_on(self, surface):
        """Draw the mark over what the widget has painted on surface (the widget itself, or
        the viewport of a list)."""
        painter = QPainter(surface)
        self.paint(painter)
        painter.end()

    def paint(self, painter):
        if not part(self.name):
            return
        r = self.rect()
        if r is None or r.width() <= 0 or r.height() <= 0:
            return
        painter.save()
        if self.top:
            paint_top_line(painter, r, highlight(self.widget))
            painter.restore()
            return
        if self.square:
            painter.fillRect(r, accent(self.widget))
            painter.restore()
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent(self.widget))
        radius = min(r.width(), r.height()) / 2
        painter.drawRoundedRect(r, radius, radius)
        painter.restore()


# --- text that fades out at its end ------------------------------------------
_faded = {}                  # titles already drawn faded, for the next paint (a few kB each)

def draw_faded_text(painter, rect, text, colour, font, align, fade=FADE_PX, flags=0, cut=False):
    """Text in rect; when it is wider than rect, or was cut before (cut=True),
    its end fades out instead of ending with "…". Returns True when it faded."""
    from PyQt6.QtGui import QFontMetrics
    rect = QRect(rect)
    if rect.width() <= 0 or rect.height() <= 0 or not text:
        return False
    fm = QFontMetrics(font)
    wide = cut or fm.horizontalAdvance(text) > rect.width()
    painter.save()
    painter.setFont(font)
    painter.setPen(colour)
    if not wide or not part("title_fade"):
        if wide:
            text = fm.elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
        painter.drawText(rect, int(align) | int(flags), text)
        painter.restore()
        return False
    ratio = 1.0
    try:
        ratio = painter.device().devicePixelRatioF() or 1.0
    except AttributeError:
        pass
    key = (text, rect.width(), rect.height(), QColor(colour).rgba(), font.key(), int(align), int(flags), ratio, fade)
    img = _faded.get(key)
    if img is not None:
        painter.drawImage(rect.topLeft(), img)
        painter.restore()
        return True
    img = QImage(max(1, round(rect.width() * ratio)), max(1, round(rect.height() * ratio)),
                 QImage.Format.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(ratio)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHints(painter.renderHints())
    p.setFont(font)
    p.setPen(colour)
    left = (int(align) & ~int(Qt.AlignmentFlag.AlignHorizontal_Mask)) | int(Qt.AlignmentFlag.AlignLeft)
    # a cut title ends at the edge of its room: the fade covers its last letters
    p.drawText(QRect(0, 0, rect.width(), rect.height()), (int(align) if cut and fm.horizontalAdvance(text) <= rect.width()
               else left) | int(flags), text)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
    g = QLinearGradient(QPointF(max(0, rect.width() - fade), 0), QPointF(rect.width(), 0))
    g.setColorAt(0.0, QColor(0, 0, 0, 255))
    g.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.fillRect(QRectF(0, 0, rect.width(), rect.height()), g)
    p.end()
    if len(_faded) >= 200:
        _faded.clear()
    _faded[key] = img
    painter.drawImage(rect.topLeft(), img)
    painter.restore()
    return True


def pulse(phase):
    """Opacity of the speaker at this point of its pulse (0.45 .. 1)."""
    return 0.45 + 0.55 * (0.5 + 0.5 * math.cos(2 * math.pi * phase))


class TabLabelStyle(QProxyStyle):
    """The desktop's style for the horizontal tabs, except their title: a long
    title fades out at its end, and the speaker of a tab playing sound pulses."""

    _TAB_PARTS = (QStyle.ControlElement.CE_TabBarTab, QStyle.ControlElement.CE_TabBarTabShape,
                  QStyle.ControlElement.CE_TabBarTabLabel)

    def __init__(self):
        super().__init__()
        self.audio_phase = None      # None: no pulse
        self.faded = 0               # how many titles were faded (for the tests)
        self.skipped = 0             # tabs not drawn: outside the part being painted (for the tests)
        self._shape_drawn = False

    # what a style may draw of a tab beyond its own rectangle (the current
    # tab of some styles overlaps its neighbours)
    BEYOND = 8

    # A note for whoever changes these methods: the option the style is given
    # lives on the caller's stack. Its parts (opt.rect, opt.palette...) are
    # read from a copy made here (QStyleOptionTab(opt)), or asked of the
    # widget: in PyQt 6.12 a part read from the given option at every paint
    # left a Python object of a dead option behind, which a later option at
    # the same place then became (a button's text read as garbage, and a
    # crash) (1.1.23).
    def drawControl(self, element, opt, p, widget=None):
        if element == QStyle.ControlElement.CE_TabBarTabShape and isinstance(opt, QStyleOptionTab) \
                and opt.state & QStyle.StateFlag.State_Selected and widget is not None \
                and getattr(widget, "mark", None) is not None:
            self._current_shape(opt, p, widget)
            return
        self._draw(element, opt, p, widget)

    def _current_shape(self, opt, p, widget):
        """The current tab (1.1.24): a shade lighter (raised), and without the
        style's own fixed mark: I.K.E.'s mark (tabs.TabBar) has Breeze's shape
        and glides from tab to tab, so there is one mark, never two. The
        style draws its mark in the highlight colour: in this tab's colours
        the highlight is see-through. A tab being dragged is drawn into a
        picture that moves with the mouse: its mark is drawn there."""
        o = QStyleOptionTab(opt)
        own = getattr(widget, "own_mark", True) and part("tab_mark")
        lift = part("tab_raised")
        by_palette = lift and self._raise_by_palette()
        if own or by_palette:
            o.palette = self._current_palette(o.palette, own, by_palette)
        self._draw(QStyle.ControlElement.CE_TabBarTabShape, o, p, widget)
        if lift and not by_palette:
            # a style that does not paint the tab with the window's colour
            # (Oxygen, Kvantum's pictures): the same shade of white laid over it
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(raise_veil(o.palette.color(QPalette.ColorRole.Window)))
            p.drawPath(top_line_path(QRectF(o.rect)))
            p.restore()
        if own and not isinstance(p.device(), QWidget):
            paint_top_line(p, top_line_rect(o.rect), highlight(widget))

    @staticmethod
    def _current_palette(base, own, lift):
        pal = QPalette(base)
        if own:
            pal.setColor(QPalette.ColorRole.Highlight, QColor(0, 0, 0, 0))
        if lift:
            for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
                pal.setColor(group, QPalette.ColorRole.Window, raised(base.color(group, QPalette.ColorRole.Window)))
        return pal

    # the styles that paint the current tab with the window's colour, where a
    # lighter window colour raises it; the others (Oxygen, Kvantum's
    # pictures...) get a veil of white laid over the tab instead
    PAINT_WITH_WINDOW = ("breeze", "fusion", "windows")

    def _raise_by_palette(self):
        return self.baseStyle().name().lower() in self.PAINT_WITH_WINDOW

    def drawPrimitive(self, element, opt, p, widget=None):
        if element == QStyle.PrimitiveElement.PE_IndicatorTabClose and widget is not None \
                and part("tab_close_glow"):
            level = widget.property("ike_glow")
            if level:
                self._close_glow(opt, p, widget, float(level))
                return
        super().drawPrimitive(element, opt, p, widget)

    def _close_glow(self, opt, p, widget, level):
        """The close button of a tab under the mouse (1.1.24): drawn as the
        vertical tabs' and the window's close button (closebutton.py,
        Plasma's: a disc in the desktop's negative colour, the cross cut out,
        or the Aurorae theme's own), at the button's size; it comes in over
        the style's own button while the glow rises."""
        from PyQt6.QtWidgets import QStyleOption
        o = QStyleOption(opt)
        if level < 1.0:
            p.save()
            p.setOpacity(p.opacity() * (1.0 - level))
            super().drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorTabClose, o, p, widget)
            p.restore()
        r = widget.rect()
        p.save()
        p.setOpacity(p.opacity() * level)
        closer(max(8, min(r.width(), r.height()) - 1)).paint(
            p, r, o.palette, True, bool(o.state & QStyle.StateFlag.State_Sunken),
            active=widget.isActiveWindow())
        p.restore()

    def styleHint(self, hint, opt=None, widget=None, data=None):
        value = super().styleHint(hint, opt, widget, data)
        if hint == QStyle.StyleHint.SH_Widget_Animation_Duration and widget is not None \
                and hasattr(widget, "mark"):
            # tabs sliding aside while one is dragged, and the dropped tab
            # sliding into place (Qt's own, 1.1.24): with I.K.E.'s effects
            # and the desktop's motion, and never where they are off
            return (value or SLIDE_MS) if moving(getattr(widget, "config", None), "tab_slide") else 0
        return value

    def _draw(self, element, opt, p, widget=None):
        if element in self._TAB_PARTS and isinstance(opt, QStyleOptionTab):
            area = getattr(widget, "painting", None)
            if area is not None and not area.intersects(widget.tabRect(opt.tabIndex).adjusted(
                    -self.BEYOND, -self.BEYOND, self.BEYOND, self.BEYOND)):
                self.skipped += 1
                return                 # outside the part being painted (1.1.23)
            if element != QStyle.ControlElement.CE_TabBarTabLabel and getattr(widget, "hovering", False):
                self._tab_with_hover(element, opt, p, widget)
                return
        if element == QStyle.ControlElement.CE_TabBarTabLabel and isinstance(opt, QStyleOptionTab) \
                and getattr(widget, "_enter", None) is not None:
            k = widget.enter_level(opt.tabIndex)
            if k < 1.0:                # a new tab: its title and icon fade in (1.1.23)
                p.save()
                p.setOpacity(p.opacity() * k)
                try:
                    self._label(element, opt, p, widget)
                finally:
                    p.restore()
                return
        self._label(element, opt, p, widget)

    def _tab_with_hover(self, element, opt, p, widget):
        """The tab as the desktop draws it without its own hover, and Breeze's
        hover colour over its shape, at the level its fade has reached (1.1.23:
        the desktop's hover came and went at once)."""
        o = QStyleOptionTab(opt)
        o.state &= ~QStyle.StateFlag.State_MouseOver
        level = 0.0
        if not opt.state & QStyle.StateFlag.State_Selected and opt.state & QStyle.StateFlag.State_Enabled:
            level = widget.hover_level(opt.tabIndex)
        if element == QStyle.ControlElement.CE_TabBarTab:
            self._shape_drawn = False
            super().drawControl(element, o, p, widget)
            if not self._shape_drawn and level > 0:
                self._hover_over(o, p, widget, level)       # a style that draws the shape itself
            return
        super().drawControl(element, o, p, widget)
        self._shape_drawn = True
        if level > 0:
            self._hover_over(o, p, widget, level)

    @staticmethod
    def _hover_over(opt, p, widget, level):
        fill, _edge = hover_fill(widget.palette(), level)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(QRectF(opt.rect).adjusted(1, 1, -1, -1), RADIUS, RADIUS)
        p.restore()

    def _label(self, element, opt, p, widget):
        if element != QStyle.ControlElement.CE_TabBarTabLabel or not isinstance(opt, QStyleOptionTab) \
                or not opt.text:
            super().drawControl(element, opt, p, widget)
            return
        text = opt.text
        bare = QStyleOptionTab(opt)
        bare.text = ""
        super().drawControl(element, bare, p, widget)          # the icon, as the desktop draws it
        r = self.baseStyle().subElementRect(QStyle.SubElement.SE_TabBarTabText, opt, widget)
        if self.audio_phase is not None and text.startswith("🔊 ") and part("audio_pulse"):
            from .icons import themed
            side = min(16, r.height())
            box = QRect(r.left(), r.center().y() - side // 2 + 1, side, side)
            p.save()
            p.setOpacity(p.opacity() * pulse(self.audio_phase))
            themed("audio-volume-high").paint(p, box, Qt.AlignmentFlag.AlignCenter)
            p.restore()
            r.setLeft(box.right() + 5)
            text = text[2:].lstrip()
        enabled = bool(opt.state & QStyle.StateFlag.State_Enabled)
        group = QPalette.ColorGroup.Normal if enabled else QPalette.ColorGroup.Disabled
        colour = opt.palette.color(group, QPalette.ColorRole.WindowText)
        flags = Qt.TextFlag.TextShowMnemonic if self.styleHint(QStyle.StyleHint.SH_UnderlineShortcut, opt, widget) \
            else Qt.TextFlag.TextHideMnemonic
        font = widget.font() if widget is not None else p.font()
        cut = widget is not None and opt.tabIndex >= 0 and widget.tabData(opt.tabIndex) == "cut"
        if draw_faded_text(p, r, text, colour, font, Qt.AlignmentFlag.AlignCenter, flags=int(flags), cut=cut):
            self.faded += 1


# --- the address field ---------------------------------------------------------
def field_palette(widget):
    """The colours around the address field (its own Base is see-through)."""
    from PyQt6.QtWidgets import QApplication
    parent = widget.parentWidget()
    return parent.palette() if parent is not None else QApplication.palette(widget)


# 1.1.48 (the owner: "la fai sempre così con quella forma, è una distinzione per ike"): the address
# field is always cut at its four corners as the logo's octagon, in every theme and with "Follow the
# system" too; its straight edges lie on whole pixels of the screen, so its line stays sharp at any scale
# each end half of a regular octagon, as the logo's and the shield's inside it: a corner cut this share
# of the field's height (the owner: the shield's slanted and upright sides at one distance from the field's)
CHAMFER_SHARE = 1 - 1 / math.sqrt(2)


def field_ground(widget):
    """The colour the address field is painted with: the Base around it, in purple in a private window."""
    base = field_palette(widget).color(QPalette.ColorRole.Base)
    return private_mix(base) if getattr(widget, "private", False) else base


def field_outline(widget, pen=0.0):
    """The address field's cut-corner outline, inside the widget: for a line pen px wide drawn along
    it (0: the shape to fill), on whole device pixels."""
    dpr = widget.devicePixelRatioF() or 1.0

    def snap(v):
        return round(v * dpr) / dpr
    width = max(1.0, round(pen * dpr)) / dpr if pen else 0.0
    left, top = snap(1) + width / 2, snap(1) + width / 2
    right, bottom = snap(widget.width() - 1) - width / 2, snap(widget.height() - 1) - width / 2
    # the edge moved in by half the line: its cut corner a little shorter, so it stays parallel
    cut = math.floor((snap(widget.height() - 1) - snap(1)) * CHAMFER_SHARE * dpr) / dpr - width / 2 * (2 - math.sqrt(2))
    return chamfer_path(QRectF(QPointF(left, top), QPointF(right, bottom)), cut), width


def chamfer_path(r, cut):
    """Rectangle r with its four corners cut at 45 degrees, cut px along each side (the logo's octagon)."""
    cut = max(0.0, min(cut, r.width() / 2, r.height() / 2))
    path = QPainterPath(QPointF(r.left() + cut, r.top()))
    for x, y in ((r.right() - cut, r.top()), (r.right(), r.top() + cut), (r.right(), r.bottom() - cut),
                 (r.right() - cut, r.bottom()), (r.left() + cut, r.bottom()), (r.left(), r.bottom() - cut),
                 (r.left(), r.top() + cut)):
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def paint_field(widget, level):
    """The address field: its ground and its edge; level 0..1: how lit the edge is (the focus)."""
    pal = field_palette(widget)
    mid = pal.color(QPalette.ColorRole.Mid)
    if getattr(widget, "private", False):
        mid = private_mix(mid)
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(field_ground(widget))
    p.drawPath(field_outline(widget)[0])
    p.setBrush(Qt.BrushStyle.NoBrush)
    edge, width = field_outline(widget, 1.0)
    _stroke_field(p, edge, effects.blend(mid, pal.color(QPalette.ColorRole.Highlight), level), width)
    if level > 0:                    # a soft ring inside the edge
        ring = QColor(pal.color(QPalette.ColorRole.Highlight))
        ring.setAlphaF(0.22 * level)
        inner, width = field_outline(widget, 4.0)
        _stroke_field(p, inner, ring, width / 2)
    p.end()


def paint_field_edge(widget, colour, pen):
    """A line pen px wide along the address field's edge (the site's colour, sitetint.py)."""
    path, width = field_outline(widget, pen)
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    _stroke_field(p, path, colour, width)
    p.end()


SLANT_WEIGHT = 1.4      # a 45-degree line, smoothed over two pixels, looks this much lighter than a straight one


def _stroke_field(p, path, colour, width):
    """A line along the field's outline, its cut corners as heavy to the eye as its straight sides (the
    owner, 1.1.48: "i bordi obliqui ... sembrano diversi"). The slanted sides are drawn as one filled band,
    with the straight ones, so nothing is laid twice where a see-through colour would show it."""
    corners = [path.elementAt(i) for i in range(path.elementCount())]
    band = QPainterPathStroker()
    band.setWidth(width)
    band.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    shape = band.createStroke(path)
    slant = QPainterPathStroker()
    slant.setWidth(width * SLANT_WEIGHT)
    slant.setCapStyle(Qt.PenCapStyle.FlatCap)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        if a.x != b.x and a.y != b.y:
            line = QPainterPath(QPointF(a.x, a.y))
            line.lineTo(b.x, b.y)
            shape = shape.united(slant.createStroke(line))
    p.fillPath(shape, colour)


class SuggestionDelegate(QStyledItemDelegate):
    """Rows of the address suggestions: a little taller, with the site's icon
    (a magnifier for searches)."""

    ROW = 30

    def __init__(self, parent, icon_for):
        super().__init__(parent)
        self.icon_for = icon_for
        self._icons = {}

    def clear(self):
        self._icons.clear()

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        text = index.data() or ""
        ic = self._icons.get(text)
        if ic is None:
            ic = self._icons[text] = self.icon_for(text)
        if ic is not None and not ic.isNull():
            from PyQt6.QtWidgets import QStyleOptionViewItem
            option.icon = ic
            option.features |= QStyleOptionViewItem.ViewItemFeature.HasDecoration
            option.decorationSize = QSize(16, 16)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        return QSize(s.width(), max(s.height(), self.ROW))


# --- the shield (1.1.5) ---------------------------------------------------------
PULSE_MS = 420
PULSE_REST = 1.5             # seconds between two pulses, at least: a page that blocks a lot does not flicker


class TranslatePulse(QVariantAnimation):
    """Offer translation once per document on the fixed toolbar button."""

    def __init__(self, toolbar, action, config):
        super().__init__(toolbar)
        self.toolbar, self.action, self.config = toolbar, action, config
        self.original = action.icon()
        self.tinted = None
        self.front = (None, 0, "")
        self.setDuration(660)
        self.setLoopCount(3)
        self.setStartValue(0.0)
        self.setKeyValueAt(0.5, 1.0)
        self.setEndValue(0.0)
        self.valueChanged.connect(self._frame)
        self.finished.connect(self._steady)
        toolbar.installEventFilter(self)

    @staticmethod
    def tinted_icon(icon, palette):
        from .cyberfont import k_colour
        return pink_icon(icon, k_colour(palette.window().color(), palette.windowText().color()))

    def _frame(self, level):
        if level == 0:
            self.action.setIcon(self.original)
            return
        if self.tinted is None:
            self.tinted = self.tinted_icon(self.original, self.toolbar.palette())
        self.action.setIcon(self.tinted if level == 1 else blend_icon(self.original, self.tinted, level))

    def _steady(self):
        self._frame(1.0)

    def display(self, view, state):
        load = getattr(view, "_ike_loads", 0)
        front = (view, load, state) if state else (None, 0, "")
        if front == self.front:
            if self.state() == self.State.Running and not effects.on(self.config):
                self.stop()
                self._steady()
            return
        self.stop()
        self.front = front
        if state == "available" and getattr(view, "_ike_translation_offered_load", None) != load:
            view._ike_translation_offered_load = load
            if effects.on(self.config):
                self._frame(0.0)
                self.start()
                return
        self._frame(1.0 if state else 0.0)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        if event.type() == QEvent.Type.PaletteChange:
            self.tinted = None
            if self.front[2]:
                self._frame(self.currentValue() if self.state() == self.State.Running else 1.0)
        return False


class ShieldPulse(QWidget):
    """A ring in the accent colour that opens once around the shield when it
    blocks something on the page in view (the touch of the old Cyber theme,
    in the colours of the theme in use)."""

    def __init__(self, button, config):
        super().__init__(button)
        self.config = config
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(effects.duration(PULSE_MS))
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._frame)
        self._anim.finished.connect(self.hide)
        self._last = -1e9
        self._painted_at = -1e9
        self.fired = 0
        self.hide()

    def resting(self):
        """True while the ring may not open again (PULSE_REST after the last one)."""
        import time
        return time.monotonic() - self._last < PULSE_REST

    def fire(self):
        import time
        now = time.monotonic()
        button = self.parentWidget()
        if (now - self._last < PULSE_REST or not moving(self.config, "shield_pulse")
                or button is None or not button.isVisible()):
            return False
        self._last = now
        self.fired += 1
        self.setGeometry(button.rect())
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.start()
        return True

    def _frame(self, _v):
        # 30 pictures a second (1.1.23): each one repaints the address field
        # and the toolbar under the ring
        import time
        now = time.monotonic()
        if now - self._painted_at >= FRAME_MS:
            self._painted_at = now
            self.update()

    STEPS = 32               # pictures of the ring per pulse, drawn once and kept (1.1.18)

    def paintEvent(self, _event):
        t = float(self._anim.currentValue() or 0.0)
        # the ring at the nearest of STEPS moments (about one frame apart: the same
        # to the eye as drawing it anew at each frame, and much cheaper)
        step = max(0, min(self.STEPS, round(t * self.STEPS)))
        dpr = self.devicePixelRatioF()
        button = self.parentWidget()
        icon = button.iconSize().width() if button is not None else 0
        key = (self.width(), self.height(), icon, dpr, QColor(accent(self)).rgba())
        if getattr(self, "_rings_key", None) != key:
            self._rings_key, self._rings = key, {}
        pm = self._rings.get(step)
        if pm is None:
            pm = self._rings[step] = self._ring(step / self.STEPS, dpr)
        p = QPainter(self)
        p.drawPixmap(0, 0, pm)
        p.end()

    def _ring(self, t, dpr):
        button = self.parentWidget()
        side = min(self.width(), self.height())
        # the ring opens around the icon, which sits at the left of the button (its number beside it)
        icon = button.iconSize().width() if button is not None else side
        cx = min(self.width() / 2.0, 4 + icon / 2.0 + 2)
        if button is not None and hasattr(button, "icon_rect"):
            cx = button.icon_rect().center().x()      # the octagon's own centre (1.1.27)
        radius = side * (0.30 + 0.22 * t)
        colour = QColor(accent(self))
        colour.setAlpha(round(200 * (1.0 - t)))
        pm = QPixmap(max(1, round(self.width() * dpr)), max(1, round(self.height() * dpr)))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(colour, 2.0))
        p.drawEllipse(QPointF(cx, self.height() / 2.0), radius, radius)
        p.end()
        return pm


class BlockBars(QWidget):
    """What the shield blocked on this site, one bar per kind (the longest
    kind fills the width), in the accent colour of the theme."""

    ROW = 20

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []               # [(label, count)]
        self.setMinimumWidth(240)
        self.k = 1.0                 # how far the bars have grown (1.1.9: from 0 when the panel opens)
        self._grow = None

    def grow(self, config, ms=380):
        """The bars grow from zero to their length (when the shield panel opens)."""
        if self._grow is not None:
            self._grow.stop()
            self._grow.deleteLater()     # 1.1.36: one animation per opening of the panel was kept
            self._grow = None
        if not moving(config, "bars_grow") or self.isHidden() or not any(n for _l, n in self.rows):
            self.k = 1.0             # nothing to show (no blocks here): no animation either
            return
        a = self._grow = QVariantAnimation(self)
        a.setDuration(effects.duration(ms))
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        a.valueChanged.connect(lambda v: (setattr(self, "k", float(v)), self.update()))
        a.finished.connect(lambda a=a: self._grown(a))
        self.k = 0.0
        a.start()

    def _grown(self, anim):
        if self._grow is anim:
            self._grow = None
        anim.deleteLater()

    def hideEvent(self, event):
        # the panel closed: nothing goes on growing out of sight
        if self._grow is not None:
            self._grow.stop()
        self.k = 1.0
        super().hideEvent(event)

    def show_stats(self, rows):
        self.rows = [(label, int(n)) for label, n in rows]
        visible = part("shield_bars") and any(n for _l, n in self.rows)
        self.setFixedHeight(self.ROW * len(self.rows) + 4 if visible else 0)
        self.setVisible(visible)
        self.update()

    def paintEvent(self, _event):
        from PyQt6.QtGui import QFontMetrics
        if not self.rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fm = QFontMetrics(self.font())
        pal = self.palette()
        text = pal.color(QPalette.ColorRole.WindowText)
        track = QColor(text)
        track.setAlphaF(0.10)
        label_w = min(self.width() // 2, max(fm.horizontalAdvance(lb) for lb, _n in self.rows) + 10)
        num_w = max(fm.horizontalAdvance(str(n)) for _l, n in self.rows) + 8
        top = max(1, max(n for _l, n in self.rows))
        bar_x, bar_w = label_w, max(10, self.width() - label_w - num_w)
        for i, (label, n) in enumerate(self.rows):
            y = 2 + i * self.ROW
            p.setPen(text)
            p.drawText(QRect(0, y, label_w - 6, self.ROW), int(Qt.AlignmentFlag.AlignVCenter), fm.elidedText(
                label, Qt.TextElideMode.ElideRight, label_w - 6))
            bar = QRectF(bar_x, y + self.ROW / 2 - 3, bar_w, 6)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(track)
            p.drawRoundedRect(bar, RADIUS / 2, RADIUS / 2)
            if n:
                p.setBrush(accent(self))
                p.drawRoundedRect(QRectF(bar.x(), bar.y(), max(6.0, bar.width() * n / top * self.k), 6),
                                  RADIUS / 2, RADIUS / 2)
            p.setPen(text)
            p.drawText(QRect(int(bar_x + bar_w), y, num_w, self.ROW),
                       int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight), str(n))
        p.end()


# --- the downloads window (1.1.5) ------------------------------------------------
FRACTION_ROLE = Qt.ItemDataRole.UserRole + 11


class ProgressDelegate(QStyledItemDelegate):
    """The progress column: a slim rounded bar under the size, in the accent colour."""

    ROW = 34

    def paint(self, painter, option, index):
        fraction = index.data(FRACTION_ROLE)
        if fraction is None or not part("download_rows"):
            super().paint(painter, option, index)
            return
        from PyQt6.QtWidgets import QApplication, QStyleOptionViewItem
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text
        opt.text = ""
        style = opt.widget.style() if opt.widget is not None else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        r = QRect(option.rect).adjusted(6, 3, -8, -3)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        colour = option.palette.color(QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(colour)
        painter.drawText(QRect(r.x(), r.y(), r.width(), r.height() - 8),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
        bar = QRectF(r.x(), r.bottom() - 5, r.width(), 4)
        track = QColor(colour)
        track.setAlphaF(0.15)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track)
        painter.drawRoundedRect(bar, 2, 2)
        f = max(0.0, min(1.0, float(fraction)))
        if f > 0:
            painter.setBrush(option.palette.color(QPalette.ColorRole.Highlight) if not selected else colour)
            painter.drawRoundedRect(QRectF(bar.x(), bar.y(), max(4.0, bar.width() * f), bar.height()), 2, 2)
        painter.restore()

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        return QSize(s.width(), max(s.height(), self.ROW if part("download_rows") else 0))


# --- the edge between the bars and the page (1.1.6) ------------------------------
class ChromeEdge(QWidget):
    """A thin line along the top of the page area: the bars of the window stand
    apart from the page a little better, in the colour of Breeze's separators.

    1.1.23: the page area keeps its first pixel row for it (it was drawn over
    the page's first row: every frame of a scrolling page, a video or an
    animation repainted it, 60 times a second)."""

    def __init__(self, anchor):
        super().__init__(anchor.parentWidget())
        from PyQt6.QtCore import QEvent
        self._resize = QEvent.Type.Resize, QEvent.Type.Move
        self.anchor = anchor
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        anchor.installEventFilter(self)
        if part("chrome_edge"):
            m = anchor.contentsMargins()
            anchor.setContentsMargins(m.left(), 1, m.right(), m.bottom())
        self._place()
        self.setVisible(part("chrome_edge"))

    def _place(self):
        g = self.anchor.geometry()
        self.setGeometry(QRect(g.x(), g.y(), g.width(), 1))
        self.raise_()

    def eventFilter(self, obj, event):
        if obj is self.anchor and event.type() in self._resize:
            self._place()
        return False

    private = False          # a private window's: the separator's grey in purple (1.1.34)

    def paintEvent(self, _event):
        p = QPainter(self)
        colour = separator(self.palette())
        p.fillRect(self.rect(), private_mix(colour) if self.private else colour)
        p.end()


class VTabsEdge(QWidget):
    """The right edge of the vertical tabs' panel (1.1.19, the owner's request):
    a one-pixel separator in the colour Breeze gives its separators (a quarter
    of the way from the window's background to its text, as in Dolphin's side
    panels), shown whenever the panel is (pinned, or opened from its hidden
    edge). A plain line: no animation, no timer, drawn once per resize."""

    def __init__(self, panel):
        super().__init__(panel)
        from PyQt6.QtCore import QEvent
        self._resize = QEvent.Type.Resize, QEvent.Type.Show
        self.panel = panel
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        panel.installEventFilter(self)
        self._place()
        self.setVisible(part("vtabs_edge"))

    def _place(self):
        self.setGeometry(QRect(self.panel.width() - 1, 0, 1, self.panel.height()))
        self.raise_()

    def eventFilter(self, obj, event):
        if obj is self.panel and event.type() in self._resize:
            self._place()
        return False

    @staticmethod
    def colour(palette):
        return separator(palette)

    private = False          # a private window's: the separator's grey in purple (1.1.34)

    def paintEvent(self, _event):
        p = QPainter(self)
        colour = self.colour(self.palette())
        p.fillRect(self.rect(), private_mix(colour) if self.private else colour)
        p.end()


# --- short messages in a pill (1.1.7) ---------------------------------------------
class Toast(QWidget):
    """A short message in a box at the bottom of the page area, which fades in
    and out (in place of the status bar line).

    1.1.30 (the owner: "KDE and I.K.E. style, coherent with Plasma, only the
    corners slightly rounded"): drawn as Plasma draws its own small windows,
    the window's colour with a thin line around it and a soft shadow under it,
    its corners slightly rounded; it rises a few pixels as it comes in, as
    Plasma's notifications do. (It was a flat grey box.)"""

    MARGIN = 26
    SHADOW = 8               # px around the box for its shadow (1.1.30)
    RISE = 6                 # px it rises while it fades in

    def __init__(self, anchor, config):
        super().__init__(anchor.parentWidget())
        from PyQt6.QtCore import QEvent, QTimer
        self._events = QEvent.Type.Resize, QEvent.Type.Move
        self.anchor, self.config = anchor, config
        self.text = ""
        self.icon = None
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # it never takes the keyboard
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._hide = QTimer(self)
        self._hide.setSingleShot(True)
        self._hide.timeout.connect(self._fade_out)
        self._opacity = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._paced)
        self._anim.finished.connect(self._done)
        anchor.installEventFilter(self)
        self.hide()

    def _paced(self, v):
        """A step of the fade, over the page: at most effects.FRAME_CAP a second (the effects study, P2); the
        last value of either fade (1 in, 0 out) always."""
        now = time.monotonic()
        end = float(v) == float(self._anim.endValue())
        if end or now - getattr(self, "_painted_at", -1e9) >= 1.0 / effects.FRAME_CAP:
            self._painted_at = now
            self._set_opacity(v)

    def _set_opacity(self, v):
        self._opacity = float(v)
        if not getattr(self, "_fading_out", False):
            self._place()                   # it rises as it comes in
        self.update()

    ICON = 22                # the OSD's icon (1.1.24)

    def show_text(self, text, ms=1800, icon=None):
        """text in the pill for ms; with icon (1.1.24, the quick actions), a
        small box like Plasma's on-screen display: the icon before the text."""
        from PyQt6.QtGui import QFontMetrics
        self.text = text
        self.icon = icon if icon is not None and not icon.isNull() else None
        f = self.font()
        if f.pointSizeF() > 0:
            f.setPointSizeF(self.parentWidget().font().pointSizeF() * 1.05)
            self.setFont(f)
        fm = QFontMetrics(self.font())
        room = self.ICON + 10 if self.icon is not None else 0
        w = min(fm.horizontalAdvance(text) + 36 + room, max(120, self.anchor.width() - 40))
        S = self.SHADOW
        self.resize(w + 2 * S, max(fm.height(), self.ICON if self.icon is not None else 0) + 18 + 2 * S)
        self._place()
        self._anim.stop()
        if moving(self.config, "toasts") and not self.isVisible():
            self._fading_out = False
            self._anim.setDuration(effects.duration(140))
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._opacity = 0.0
            self._anim.start()
        else:
            self._opacity = 1.0
        self.show()
        self.raise_()
        self.update()
        self._hide.start(ms)

    def _fade_out(self):
        if not moving(self.config, "toasts"):
            self.hide()
            return
        self._fading_out = True
        self._anim.stop()
        self._anim.setDuration(effects.duration(220))
        self._anim.setStartValue(self._opacity)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _done(self):
        if getattr(self, "_fading_out", False):
            self._fading_out = False
            self.hide()

    def _place(self):
        g = self.anchor.geometry()
        rise = 0 if getattr(self, "_fading_out", False) else round((1.0 - self._opacity) * self.RISE)
        self.move(g.x() + (g.width() - self.width()) // 2,
                  g.y() + g.height() - self.height() - self.MARGIN + self.SHADOW + rise)

    def eventFilter(self, obj, event):
        if obj is self.anchor and event.type() in self._events and self.isVisible():
            self._place()
        return False

    def paintEvent(self, _event):
        pal = self.palette()
        S = self.SHADOW
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(self._opacity)
        r = QRectF(self.rect()).adjusted(S + 0.5, S + 0.5, -S - 0.5, -S - 0.5)
        # the shadow: layers that grow and fade, a little lower than the box (Breeze's)
        p.setPen(Qt.PenStyle.NoPen)
        dark = 0.10 if pal.color(QPalette.ColorRole.Window).lightnessF() > 0.5 else 0.22
        for i in range(S, 0, -1):
            shade = QColor(0, 0, 0)
            shade.setAlphaF(dark * (1.0 - i / (S + 1)) ** 2)
            p.setBrush(shade)
            p.drawRoundedRect(r.adjusted(-i, -i + 2, i, i + 2), TOAST_RADIUS + i, TOAST_RADIUS + i)
        # the box: the window's colour, a thin line around it
        p.setPen(QPen(separator(pal), 1.0))
        p.setBrush(pal.color(QPalette.ColorRole.Window))
        p.drawRoundedRect(r, TOAST_RADIUS, TOAST_RADIUS)
        p.setPen(pal.color(QPalette.ColorRole.WindowText))
        from PyQt6.QtGui import QFontMetrics
        area = self.rect().adjusted(16 + S, S, -16 - S, -S)
        if self.icon is not None:
            box = QRect(area.left(), (self.height() - self.ICON) // 2, self.ICON, self.ICON)
            self.icon.paint(p, box, Qt.AlignmentFlag.AlignCenter)
            area.setLeft(box.right() + 11)
        p.drawText(area, int(Qt.AlignmentFlag.AlignCenter),
                   QFontMetrics(self.font()).elidedText(self.text, Qt.TextElideMode.ElideRight, area.width()))
        p.end()


# --- where a link goes (1.1.30, the owner) ----------------------------------------
class LinkPreview(QWidget):
    """The address of the link under the mouse, in a small box at the bottom
    corner of the page, as other browsers show it (the owner, 1.1.30).

    1.0 showed it in the window's status bar, which took room from the page
    when it appeared: the whole page moved up and down ("it shook"). This box
    lies over the page and takes no room from it: nothing moves. It never
    takes the mouse nor the keyboard; when the mouse comes to its corner it
    goes to the other one. Drawn as KDE's Breeze draws a tooltip: the
    window's colours, a thin line around it, its corners slightly rounded."""

    MARGIN = 0               # px from the page's edges (in the corner, as other browsers)
    WAIT = 120               # ms before it goes: moving from a link to the next does not blink it

    def __init__(self, anchor):
        super().__init__(anchor.parentWidget())
        from PyQt6.QtCore import QEvent, QTimer
        self._events = QEvent.Type.Resize, QEvent.Type.Move
        self.anchor = anchor
        self.text = ""
        self.right = False
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._hide = QTimer(self)
        self._hide.setSingleShot(True)
        self._hide.timeout.connect(self.hide)
        anchor.installEventFilter(self)
        self.hide()

    def show_url(self, url):
        """The address (a QUrl or text) of the link under the mouse; empty: it goes."""
        from PyQt6.QtCore import QUrl
        text = url.toDisplayString() if isinstance(url, QUrl) else str(url or "")
        if not text:
            self._hide.start(self.WAIT)
            return
        self._hide.stop()
        if text == self.text and self.isVisible():
            return
        self.text = text
        from PyQt6.QtGui import QCursor, QFontMetrics
        fm = QFontMetrics(self.font())
        most = max(160, int(self.anchor.width() * 0.6))
        self.resize(min(fm.horizontalAdvance(text) + 18, most), fm.height() + 8)
        # the corner away from the mouse
        local = self.anchor.mapFromGlobal(QCursor.pos())
        g = self.anchor.rect()
        self.right = local.y() > g.height() - self.height() - 30 and (
            local.x() < self.width() + 30 if not self.isRightToLeft() else local.x() > g.width() - self.width() - 30)
        self._place()
        self.show()
        self.raise_()
        self.update()

    def _place(self):
        g = self.anchor.geometry()
        left = (not self.right) != self.isRightToLeft()
        x = g.x() + self.MARGIN if left else g.x() + g.width() - self.width() - self.MARGIN
        self.move(x, g.y() + g.height() - self.height() - self.MARGIN)

    def eventFilter(self, obj, event):
        if obj is self.anchor and event.type() in self._events and self.isVisible():
            self._place()
        return False

    def paintEvent(self, _event):
        from PyQt6.QtGui import QFontMetrics
        pal = self.palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(separator(pal), 1.0))
        p.setBrush(pal.color(QPalette.ColorRole.Window))
        p.drawRoundedRect(r, LINK_RADIUS, LINK_RADIUS)
        p.setPen(pal.color(QPalette.ColorRole.WindowText))
        area = self.rect().adjusted(9, 0, -9, 0)
        # the middle shortened: the site and the end of the address stay readable
        p.drawText(area, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                   QFontMetrics(self.font()).elidedText(self.text, Qt.TextElideMode.ElideMiddle, area.width()))
        p.end()


# --- "+N" over the shield (1.1.7) ---------------------------------------------------
class ShieldCount(QWidget):
    """When the shield's number grows, a small "+N" in the accent colour rises
    beside the number and fades (several blocks close together count as one).
    It is drawn beside the number, never over the shield icon (1.1.8: over
    the icon, in the colour of the icon's edge, it could not be seen): 1.1.33,
    the number stands before the octagon, so the "+N" rises before the number."""

    MS = 1100
    HOLD = 0.4          # fully visible for the first part, then it fades
    ROOM = 40           # px beside the button for the "+N" (before it; after it right to left)

    def __init__(self, button, config, host=None):
        super().__init__(host or button.parentWidget())
        self.button, self.config = button, config
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.delta = 0
        self.last = None
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(effects.duration(self.MS))
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        # 1.1.18: only the column of the "+N" is painted again at each step;
        # the whole widget made the window repaint the address field and the
        # shield under it at every frame while a page loaded
        # 1.1.23: 30 pictures a second, not one per frame of the screen
        self._anim.valueChanged.connect(self._frame)
        self._anim.finished.connect(self._finished)
        self._painted_at = -1e9
        self.frames = 0                # pictures asked for (for the tests)
        self.shown = 0                 # how many times it rose (for the tests)
        self.hide()

    def count(self, n, key=None):
        """The shield shows n now, for key (the site in view: another site's
        number is no growth)."""
        old, self.last = self.last, n
        same, self.key = getattr(self, "key", None) == key, key
        if (old is None or not same or n <= old or not moving(self.config, "shield_count")
                or not self.button.isVisible()):
            return False
        running = self._anim.state() == QVariantAnimation.State.Running
        self.delta = (self.delta if running else 0) + (n - old)
        b = self.button
        at = b.mapTo(self.parentWidget(), QPoint(0, 0)) if b.parentWidget() is not self.parentWidget() else b.pos()
        self.setGeometry(at.x() - self.lead(), at.y(), b.width() + self.ROOM, b.height())
        self.show()
        self.raise_()
        if not running:
            self.shown += 1
            self._anim.start()
        return True

    def _frame(self, v):
        import time
        now = time.monotonic()
        if now - self._painted_at >= FRAME_MS or float(v) >= 1.0:
            self._painted_at = now
            self.frames += 1
            self.update(self._band())

    def _finished(self):
        self.delta = 0
        self.hide()

    def lead(self):
        """How far the widget starts before the button: the room of the "+N"
        when it rises before the number (1.1.33)."""
        b = self.button
        return self.ROOM if hasattr(b, "count_start") and not b.isRightToLeft() else 0

    def plus_width(self):
        """The width of the "+N" as drawn (its halo left out)."""
        from PyQt6.QtGui import QFontMetrics

        from . import cyberfont
        text = "+%d" % max(1, self.delta)
        b = self.button
        px = b.count_pixels() if hasattr(b, "count_pixels") else 0
        if px and cyberfont.usable(text, px):
            return cyberfont.width(text, px)
        f = b.font()
        f.setBold(True)
        return QFontMetrics(f).horizontalAdvance(text)

    def span(self):
        """(left, right) of the "+N", in the button's coordinates."""
        b = self.button
        if hasattr(b, "count_start"):
            if b.isRightToLeft():
                left = round(b.count_end()) + 5              # after the number, right to left
            else:
                left = round(b.count_start()) - 5 - round(self.plus_width())   # before the number (1.1.33)
            return left, left + round(self.plus_width())
        from PyQt6.QtGui import QFontMetrics
        fm = QFontMetrics(b.font())
        left = b.iconSize().width() + 8 + fm.horizontalAdvance(b.text() or "0") + 3
        return left, left + round(self.plus_width())

    def text_left(self):
        """Where the "+N" starts, in this widget."""
        return self.span()[0] + self.lead()

    def _band(self):
        """The part of the widget the "+N" moves through."""
        x = max(0, self.text_left() - 4)
        return QRect(x, 0, max(0, min(self.width() - x, round(self.plus_width()) + 12)), self.height())

    def alpha(self, t):
        return 1.0 if t <= self.HOLD else max(0.0, 1.0 - (t - self.HOLD) / (1.0 - self.HOLD))

    def paintEvent(self, _event):
        from PyQt6.QtGui import QFontMetrics
        t = float(self._anim.currentValue() or 0.0)
        a = self.alpha(t)
        if a <= 0:
            return
        f = self.button.font()
        f.setBold(True)
        fm = QFontMetrics(f)
        h = self.height()
        # from just below the middle up towards the top edge
        base = round(h * 0.5 + fm.ascent() / 2 - t * h * 0.32)
        pm, ox, oy = self._picture(f)
        p = QPainter(self)
        p.setOpacity(a)
        p.drawPixmap(self.text_left() + ox, base + oy, pm)
        p.end()

    def _picture(self, f):
        """The "+N" with its halo, drawn once per number and look and then
        only moved and faded (1.1.18: it was drawn as shapes at every frame of
        the animation). Returns the picture and where it starts from the baseline."""
        from PyQt6.QtGui import QPainterPath
        text = "+%d" % self.delta
        halo = QColor(self.button.palette().color(QPalette.ColorRole.Window))
        halo.setAlphaF(0.85)
        c = QColor(accent(self.button))
        # 1.1.30: in the logo's typeface and the colour of its K, as the number it rises beside
        from . import cyberfont
        px = self.button.count_pixels() if hasattr(self.button, "count_pixels") else 0
        cyber = px and cyberfont.usable(text, px)
        if cyber:
            c = QColor(self.button.count_colour())
        dpr = self.devicePixelRatioF()
        key = (text, f.key(), halo.rgba(), c.rgba(), dpr, px)
        if getattr(self, "_pic_key", None) != key:
            path = QPainterPath()
            if cyber:
                path = cyberfont.outline(text, px)[0]
            else:
                path.addText(QPointF(0, 0), f, text)
            r = path.boundingRect().adjusted(-3, -3, 3, 3)
            ox, oy = math.floor(r.x()), math.floor(r.y())
            w, h = math.ceil(r.right()) - ox, math.ceil(r.bottom()) - oy
            pm = QPixmap(max(1, round(w * dpr)), max(1, round(h * dpr)))
            pm.setDevicePixelRatio(dpr)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.translate(-ox, -oy)
            p.setPen(QPen(halo, 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawPath(path)
            p.end()
            self._pic_key, self._pic = key, (pm, ox, oy)
        return self._pic


# --- 1.1.9 ------------------------------------------------------------------------
class PopIconEngine(PaintedEngine):
    """An icon coming in with a small pop: it grows past its size and settles,
    while a thin ring in the accent colour opens around it and fades."""

    def __init__(self, base, t, colour):
        super().__init__()
        self.base, self.t, self.colour = QIcon(base), max(0.0, min(1.0, t)), QColor(colour)

    def clone(self):
        return PopIconEngine(self.base, self.t, self.colour)

    def paint(self, painter, rect, mode, state):
        t = self.t
        # 0.55 -> 1.18 -> 1.0 (a quick grow past the size, then back)
        k = 0.55 + 0.63 * min(1.0, t / 0.6) if t < 0.6 else 1.18 - 0.18 * (t - 0.6) / 0.4
        side = min(rect.width(), rect.height())
        c = QPointF(rect.center())
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ring = QColor(self.colour)
        ring.setAlphaF(max(0.0, 0.8 * (1.0 - t)))
        painter.setPen(QPen(ring, max(1.2, side / 14.0)))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rad = side * (0.3 + 0.22 * t)
        painter.drawEllipse(c, rad, rad)
        s = side * k
        self.base.paint(painter, QRect(round(c.x() - s / 2), round(c.y() - s / 2), round(s), round(s)),
                        Qt.AlignmentFlag.AlignCenter, mode, state)
        painter.restore()


def pop_in(owner, key, new, config, apply, ms=380):
    """Show the icon new with a small pop (star_pop); without effects at once."""
    anims = owner.__dict__.setdefault("_ike_pops", {})
    old = anims.pop(key, None)
    if old is not None:
        old.stop()
        old.deleteLater()                # 1.1.36: as fade_icon (L-1)
    if not moving(config, "star_pop"):
        apply(new)
        return None
    colour = accent(owner)
    anim = QVariantAnimation(owner)
    anim.setDuration(effects.duration(ms))
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.valueChanged.connect(lambda v: apply(QIcon(PopIconEngine(new, float(v), colour))))

    def done():
        if anims.get(key) is anim:
            anims.pop(key, None)
        apply(new)
        anim.deleteLater()
    anim.finished.connect(done)
    anims[key] = anim
    anim.start()
    return anim


def popping(owner, key):
    a = owner.__dict__.get("_ike_pops", {}).get(key)
    return a is not None and a.state() == QVariantAnimation.State.Running


class UnseenIconEngine(PaintedEngine):
    """A tab's icon with a small dot in the accent colour: the page finished
    loading in the background and was not looked at yet."""

    def __init__(self, base, colour, edge):
        super().__init__()
        self.base, self.colour, self.edge = QIcon(base), QColor(colour), QColor(edge)

    def clone(self):
        return UnseenIconEngine(self.base, self.colour, self.edge)

    def paint(self, painter, rect, mode, state):
        self.base.paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)
        side = min(rect.width(), rect.height())
        d = max(5.0, side * 0.42)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.edge, max(1.2, side / 12.0)))
        painter.setBrush(self.colour)
        painter.drawEllipse(QRectF(rect.right() + 1 - d, rect.bottom() + 1 - d, d - 1, d - 1))
        painter.restore()


def unseen_icon(base, palette):
    return QIcon(UnseenIconEngine(base, palette.color(QPalette.ColorRole.Highlight),
                                  palette.color(QPalette.ColorRole.Window)))


def ghost_out(view, rect, config, ms=170, name="vtab_close"):
    """A picture of rect of view (a list's viewport, the tab bar) laid over it,
    fading out: a closed row or tab goes away softly while the list itself
    changes at once."""
    from PyQt6.QtWidgets import QGraphicsOpacityEffect, QLabel
    if not moving(config, name) or not view.isVisible() or rect.isEmpty():
        return None
    shot = QLabel(view)
    shot.setObjectName("ike_row_ghost")
    shot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    shot.setPixmap(view.grab(rect))
    shot.setGeometry(rect)
    effect = QGraphicsOpacityEffect(shot)
    shot.setGraphicsEffect(effect)
    anim = QVariantAnimation(shot)
    anim.setDuration(effects.duration(ms))
    anim.setStartValue(1.0)
    anim.setEndValue(0.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def step(v):
        try:
            effect.setOpacity(float(v))
        except RuntimeError:
            anim.stop()
    anim.valueChanged.connect(step)
    anim.finished.connect(shot.deleteLater)
    shot.show()
    shot.raise_()
    anim.start()
    return shot


BREEZE_PRESSED = 0.3     # Breeze's highlightBackgroundAlpha (Metrics::Blend_Value): a flat button pressed
HOVER_RADIUS = RADIUS    # 1.1.16: flat on top and bottom, soft corners (1.1.23: Breeze's radius, was 6)
TOAST_RADIUS = 4.0       # 1.1.23: was 8; 1.1.30: slightly rounded, as the owner asked
LINK_RADIUS = 3.0        # 1.1.30: the link's address, slightly rounded as Breeze's tooltips


def separator(palette):
    """Breeze's separator colour: the window's background mixed a quarter of
    the way to its text, as in Dolphin's side panels (1.1.19); every line
    I.K.E. draws between parts of the window has it (1.1.23)."""
    bg = palette.color(QPalette.ColorRole.Window)
    fg = palette.color(QPalette.ColorRole.WindowText)
    mix = 0.25
    return QColor(round(bg.red() + (fg.red() - bg.red()) * mix),
                  round(bg.green() + (fg.green() - bg.green()) * mix),
                  round(bg.blue() + (fg.blue() - bg.blue()) * mix))


def keyboard_focus(widget, opt=None):
    """True when widget has the focus and it came from the keyboard (Tab):
    a mouse click shows no ring, as in Breeze."""
    if opt is not None:
        return bool(opt.state & QStyle.StateFlag.State_HasFocus
                    and opt.state & QStyle.StateFlag.State_KeyboardFocusChange)
    return bool(widget is not None and widget.hasFocus()
                and widget.window().testAttribute(Qt.WidgetAttribute.WA_KeyboardFocusChange))


def focus_ring(painter, rect, palette, radius=None):
    """Breeze's focus: a 1-px ring in the Highlight colour around the shape
    (radius None: a circle)."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(palette.color(QPalette.ColorRole.Highlight), 1.0))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    r = QRectF(rect)
    if radius is None:
        painter.drawEllipse(r)
    else:
        painter.drawRoundedRect(r, radius, radius)
    painter.restore()


def hover_fill(palette, level):
    """Breeze's hover on a flat button: the Highlight colour mixed a fifth into
    the background (a little more while pressed), with a 1-px outline."""
    fill = QColor(palette.color(QPalette.ColorRole.Highlight))
    fill.setAlphaF(max(0.0, min(0.3, 0.2 * level)))
    edge = QColor(palette.color(QPalette.ColorRole.Highlight))
    edge.setAlphaF(max(0.0, min(1.0, 0.85 * level)))
    return fill, edge


def soft_edge(rect, colour, strength):
    """A thin outline that fades from the top down: discreet, in the theme's colour."""
    from PyQt6.QtGui import QLinearGradient
    g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    top, bottom = QColor(colour), QColor(colour)
    top.setAlphaF(max(0.0, min(1.0, strength)))
    bottom.setAlphaF(max(0.0, min(1.0, strength * 0.25)))
    g.setColorAt(0.0, top)
    g.setColorAt(1.0, bottom)
    return QPen(g, 1.0)


# --- a private window (1.1.23) ------------------------------------------------------
PRIVATE_PURPLE = QColor("#8e44ad")   # Plasma's purple, mixed into the theme's own colours
PRIVATE_MIX = 0.15


def private_tint():
    """The toolbar of a private window: Plasma's purple laid over the theme's
    own toolbar at PRIVATE_MIX, so it is mixed into it, light or dark."""
    c = QColor(PRIVATE_PURPLE)
    c.setAlphaF(PRIVATE_MIX)
    return c


def private_mix(colour):
    """colour as it shows under private_tint(): the same purple mixed in at the same share, so
    every grey of a private window's chrome keeps its step from the others (1.1.34, the owner:
    the darker vertical tabs, the address field, the separators, each a purple of its own grey)."""
    return effects.blend(QColor(colour), PRIVATE_PURPLE, PRIVATE_MIX)


def private_field(edit):
    """A text field of a private window (the address field, the find bar's): the system's own
    field, its ground the theme's in purple (private_mix), its text and edge untouched. Called
    again when the theme changes (MainWindow.changeEvent): the theme's colour is read from the
    field's parent, which keeps it."""
    from PyQt6.QtWidgets import QApplication
    parent = edit.parentWidget()
    source = parent.palette() if parent is not None else QApplication.palette(edit)
    pal = edit.palette()
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
        pal.setColor(group, QPalette.ColorRole.Base, private_mix(source.color(group, QPalette.ColorRole.Base)))
    edit.setPalette(pal)


class PrivateTint(QObject):
    """The same purple over the other parts of a private window's chrome (1.1.33,
    the owner: the bookmarks bar and the tabs, horizontal or vertical, the colour
    of the navigation bar): laid over each watched widget's own background, under
    what it draws (its tabs, its rows, its buttons)."""

    def __init__(self, parent, widgets):
        super().__init__(parent)
        self.widgets = set(widgets)
        for w in widgets:
            w.installEventFilter(self)
            w.update()

    def _own_ground(self, w):
        """Does w paint a ground of its own? A widget that shows its parent's (no
        background of its own, as the tab bar without an interface theme) under a
        watched parent gets the purple from that parent, not twice."""
        return w.autoFillBackground() or not any(x is not w and x.isAncestorOf(w) for x in self.widgets)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        if event.type() == QEvent.Type.Paint and self._own_ground(obj):
            # the event may come as a plain QEvent: its rectangle, or the whole widget
            rect = event.rect() if hasattr(event, "rect") else obj.rect()
            p = QPainter(obj)
            p.fillRect(rect, private_tint())             # over its ground, under what it draws
            p.end()
        return False


PRIVATE_PINK = QColor("#ff4fa8")     # the private window's own button, on (1.1.34, the owner): its ground
PRIVATE_PINK_ICON = QColor("#ffc4e2")    # its icon, lighter (the owner: it stands out from the ground)


def pink_icon(icon, colour=PRIVATE_PINK_ICON):
    """The icon drawn in one colour (its shape kept, its own colours left out), at the usual sizes."""
    out = QIcon()
    for side in (16, 22, 24, 32, 48):
        pm = icon.pixmap(side, side)
        if pm.isNull():
            continue
        tinted = QPixmap(pm.size())
        tinted.setDevicePixelRatio(pm.devicePixelRatio())
        tinted.fill(Qt.GlobalColor.transparent)
        p = QPainter(tinted)
        p.drawPixmap(0, 0, pm)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p.fillRect(tinted.rect(), colour)
        p.end()
        out.addPixmap(tinted)
    return out


def private_button(button, action):
    """In a private window (1.1.34, the owner: in place of the "Private" badge), the button that
    opens a private window is shown on: its icon in a light pink, on a soft pink ground with a pink
    edge, as Breeze draws a button that is on."""
    if not action.property("ike_pink"):
        action.setIcon(pink_icon(action.icon()))
        action.setProperty("ike_pink", True)
    if button is None:
        return
    pink = PRIVATE_PINK
    button.setObjectName("privateWindowButton")
    button.setStyleSheet(
        "#privateWindowButton { background: rgba(%d,%d,%d,0.20); border: 1px solid rgba(%d,%d,%d,0.75);"
        " border-radius: %dpx; }"
        "#privateWindowButton:hover { background: rgba(%d,%d,%d,0.32); }"
        % (pink.red(), pink.green(), pink.blue(), pink.red(), pink.green(), pink.blue(), int(RADIUS - 1),
           pink.red(), pink.green(), pink.blue()))


# --- popups: one radius and a light shadow (1.1.23) ---------------------------------
POPUP_SHADOW = 6             # px of soft shadow around a popup I.K.E. paints itself


def _base_style_name():
    from PyQt6.QtWidgets import QApplication
    st = QApplication.style()
    base = st.baseStyle() if hasattr(st, "baseStyle") else st
    return (base.name() if base is not None else "").lower()


def native_popup_style(name):
    """True for a widget style (by its name) that draws the menus' own
    rounded frame and has the compositor draw their shadow."""
    name = (name or "").lower()
    return name in ("breeze", "oxygen") or "kvantum" in name


def native_popups():
    """True where the widget style draws the menus' own rounded frame and has
    the compositor draw their shadow (Breeze and Oxygen ask KWin for it,
    Kvantum's themes have their own): those menus are left as they are
    (1.1.25: elsewhere I.K.E. draws every menu itself, uistyle.IkeStyle)."""
    return native_popup_style(_base_style_name())


def translucent_popups():
    """A popup can be see-through around its shape (Wayland, and the tests'
    offscreen screen); on X11 the corners are cut instead, without a shadow
    (an X11 desktop may have no compositor: see-through would be black)."""
    from PyQt6.QtGui import QGuiApplication
    return QGuiApplication.platformName() != "xcb"


# the Cyber themes' popups (the owner, 2026-12-21: "solo col tema cyber"): every corner cut at 45 degrees,
# as I.K.E.'s octagon, and an outline in the theme's colour of lines; the other themes keep the rounded ones
CUT = 7.0                    # px off each corner of a Cyber theme's popup
CUT_ROW = 4.0                # px off two corners of its highlighted row
_cut_line = None             # the outline's colour while a Cyber theme is in use (None: rounded popups)


def set_cut_popups(colour):
    """Popups with cut corners and an outline in colour from now on (None: the rounded ones). True when
    that changed."""
    global _cut_line
    new = QColor(colour) if colour else None
    changed = (new is None) != (_cut_line is None) or (new is not None and new != _cut_line)
    _cut_line = new
    return changed


def cut_line():
    """The outline's colour of a Cyber theme's popups, None while the popups are rounded."""
    return QColor(_cut_line) if _cut_line is not None else None


def cut_polygon(rect, cut, corners=(True, True, True, True)):
    """rect with the corners asked for (top left, top right, bottom right, bottom left) cut at 45 degrees."""
    r = QRectF(rect)
    tl, tr, br, bl = (cut if c else 0.0 for c in corners)
    return QPolygonF([QPointF(r.left() + tl, r.top()), QPointF(r.right() - tr, r.top()),
                      QPointF(r.right(), r.top() + tr), QPointF(r.right(), r.bottom() - br),
                      QPointF(r.right() - br, r.bottom()), QPointF(r.left() + bl, r.bottom()),
                      QPointF(r.left(), r.bottom() - bl), QPointF(r.left(), r.top() + tl)])


def popup_path(rect, grow=0.0):
    """A popup's outline inside rect: rounded, or cut while a Cyber theme is in use; grow: px more, for
    the rings of its shadow."""
    path = QPainterPath()
    if _cut_line is None:
        path.addRoundedRect(QRectF(rect), RADIUS + grow, RADIUS + grow)
    else:
        path.addPolygon(cut_polygon(rect, CUT + grow * 0.4))
        path.closeSubpath()
    return path


def paint_popup_panel(p, rect, palette, shadow):
    """The panel of a popup inside rect (popup_path), its light shadow around it (shadow px), and on its
    edge the separators' colour, or a Cyber theme's outline."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    inner = QRectF(rect).adjusted(shadow + 0.5, shadow + 0.5, -shadow - 0.5, -shadow - 0.5)
    if shadow:
        p.setPen(Qt.PenStyle.NoPen)
        dark = palette.color(QPalette.ColorRole.Window).lightnessF() < 0.5
        for i in range(shadow, 0, -1):
            c = QColor(0, 0, 0, round((40 if dark else 26) * (1 - (i - 1) / shadow) ** 2))
            p.setBrush(c)
            p.drawPath(popup_path(inner.adjusted(-i, -i + 1, i, i + 1), i))
    edge = cut_line()
    if edge is not None:
        edge.setAlphaF(0.75)
    p.setPen(QPen(edge if edge is not None else separator(palette), 1.0))
    p.setBrush(palette.color(QPalette.ColorRole.Window))
    p.drawPath(popup_path(inner))
    p.restore()


def _rounded_mask(widget, shadow):
    from PyQt6.QtGui import QRegion
    path = popup_path(QRectF(widget.rect()).adjusted(shadow, shadow, -shadow, -shadow))
    widget.setMask(QRegion(path.toFillPolygon().toPolygon()))


class PopupPanelStyle(QProxyStyle):
    """The style of a menu that holds one of I.K.E.'s panels (the shield, the
    site information): the desktop's, except its panel, which is the rounded
    panel with its shadow (paint_popup_panel). Only for styles whose menus
    have no shadow of their own (native_popups)."""

    def __init__(self, shadow):
        super().__init__()
        self.shadow = shadow

    def drawPrimitive(self, element, opt, p, widget=None):
        if element == QStyle.PrimitiveElement.PE_PanelMenu and widget is not None:
            paint_popup_panel(p, widget.rect(), widget.palette(), self.shadow)
            return
        if element == QStyle.PrimitiveElement.PE_FrameMenu and widget is not None:
            return
        super().drawPrimitive(element, opt, p, widget)

    def pixelMetric(self, metric, opt=None, widget=None):
        v = super().pixelMetric(metric, opt, widget)
        if metric == QStyle.PixelMetric.PM_MenuPanelWidth:
            return max(v, 1) + self.shadow
        return v


class _RoundMenu(QObject):
    def __init__(self, menu):
        super().__init__(menu)
        self.menu = menu
        self.shadow = POPUP_SHADOW if translucent_popups() else 0
        self.style = PopupPanelStyle(self.shadow)        # kept here: a widget does not own its style
        menu.setStyle(self.style)
        menu.setProperty("_KDE_NET_WM_SKIP_SHADOW", True)       # its shadow is painted: none from KWin
        if self.shadow:
            menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        menu.installEventFilter(self)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        if obj is self.menu and event.type() == QEvent.Type.Resize and not self.shadow:
            _rounded_mask(self.menu, 0)
        return False


def round_menu(menu):
    """The menu of a panel with the one radius and Breeze's light shadow,
    where the widget style does not give its menus their own (1.1.23)."""
    if native_popups() or getattr(menu, "_ike_round", None) is not None:
        return menu
    menu._ike_round = _RoundMenu(menu)
    return menu


class _RoundList(QObject):
    """The address bar's suggestions: the rounded panel with its shadow
    painted around the list; the list keeps the size and place the
    completer gives it, the panel's room is added around it."""

    def __init__(self, view):
        super().__init__(view)
        from PyQt6.QtWidgets import QFrame
        self.view = view
        self.shadow = POPUP_SHADOW if translucent_popups() else 0
        self.room = self.shadow + 1
        self._busy = False
        self._given = None
        view.setProperty("_KDE_NET_WM_SKIP_SHADOW", True)
        if self.shadow:
            view.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        view.setFrameShape(QFrame.Shape.NoFrame)
        view.viewport().setAutoFillBackground(False)
        view.setViewportMargins(self.room, self.room, self.room, self.room)
        view.installEventFilter(self)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        t = event.type()
        if obj is not self.view:
            return False
        if t == QEvent.Type.Paint:
            p = QPainter(self.view)
            paint_popup_panel(p, self.view.rect(), self.view.palette(), self.shadow)
            p.end()
            return False
        if t in (QEvent.Type.Show, QEvent.Type.Move, QEvent.Type.Resize) and not self._busy:
            g = self.view.geometry()
            if g != self._given:
                # the completer placed the list: the room for the panel around it
                self._busy = True
                try:
                    self._given = g.adjusted(-self.room, -self.room, self.room, self.room)
                    self.view.setGeometry(self._given)
                    if not self.shadow:
                        _rounded_mask(self.view, 0)
                finally:
                    self._busy = False
        elif t == QEvent.Type.Hide:
            self._given = None
        return False


def round_list_popup(view):
    """The address bar's suggestions with the one radius and the light
    shadow, in every style (1.1.23)."""
    if getattr(view, "_ike_round", None) is None:
        view._ike_round = _RoundList(view)
    return view


class RoundHoverStyle(QProxyStyle):
    """Toolbar buttons with the desktop's style, except their hover: a soft
    highlight in the theme's colour, a rectangle with rounded corners and a
    faint fading outline, comes in and goes (its level is the button's
    "ike_hover" property, set by HoverGlides). The window buttons keep their
    own round one.

    1.1.23 (the owner): a button whose menu opens with a click (the ☰ menu,
    dark mode for pages: their property "ike_no_arrow", opening at once)
    shows its icon only, with no arrow and no part of its own for one, in
    every widget style: the style is given the button as one without a
    menu (Qt's own styles draw a small arrow in a corner otherwise)."""

    NO_ARROW = "ike_no_arrow"

    @staticmethod
    def _plain(opt, widget):
        """A copy of the option of a button that shows no arrow, as one without a
        menu (the given option itself is never changed nor read further)."""
        from PyQt6.QtWidgets import QStyleOptionToolButton
        if widget is None or not widget.property(RoundHoverStyle.NO_ARROW) \
                or not isinstance(opt, QStyleOptionToolButton):
            return opt
        o = QStyleOptionToolButton(opt)
        F = QStyleOptionToolButton.ToolButtonFeature
        o.features &= ~(F.HasMenu | F.MenuButtonPopup | F.PopupDelay)
        return o

    def sizeFromContents(self, ct, opt, size, widget=None):
        if ct == QStyle.ContentsType.CT_ToolButton and widget is not None and widget.property(self.NO_ARROW):
            plain = self._plain(opt, widget)
            if plain is not opt:
                # QToolButton added the arrow's part to the size it asks for
                # (a button with its menu on a part of its own): taken off
                if isinstance(widget, QToolButton) and \
                        widget.popupMode() == QToolButton.ToolButtonPopupMode.MenuButtonPopup:
                    size = QSize(max(0, size.width() - super().pixelMetric(
                        QStyle.PixelMetric.PM_MenuButtonIndicator, opt, widget)), size.height())
                opt = plain
        return super().sizeFromContents(ct, opt, size, widget)

    def subControlRect(self, cc, opt, sc, widget=None):
        if cc == QStyle.ComplexControl.CC_ToolButton and widget is not None and widget.property(self.NO_ARROW):
            if sc == QStyle.SubControl.SC_ToolButtonMenu:
                return QRect()
            opt = self._plain(opt, widget)
        return super().subControlRect(cc, opt, sc, widget)

    def drawComplexControl(self, cc, opt, p, widget=None):
        from PyQt6.QtWidgets import QStyleOptionToolButton
        if (cc != QStyle.ComplexControl.CC_ToolButton or widget is None or not part("toolbar_hover")
                or not isinstance(opt, QStyleOptionToolButton)):
            super().drawComplexControl(cc, opt, p, widget)
            return
        level = float(widget.property("ike_hover") or 0.0)
        sunken = bool(opt.state & QStyle.StateFlag.State_Sunken)
        if sunken:
            level = 1.4
        # the button's own rectangle (see TabLabelStyle.drawControl: nothing
        # of the given option is read at every paint)
        # 1.1.34 (the owner: exactly KDE): Breeze's renderButtonFrame for a flat
        # button - the button less the 1-px shadow's room and half the pen,
        # Frame_FrameRadius less half the pen
        r = QRectF(widget.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        radius = min(HOVER_RADIUS - 0.5, r.height() / 3)
        if level > 0 and opt.state & QStyle.StateFlag.State_Enabled:
            # under the mouse only the Highlight's 1-px outline; pressed, the
            # Highlight at 30 % inside it (Breeze's highlightBackgroundAlpha)
            edge = QColor(widget.palette().color(QPalette.ColorRole.Highlight))
            edge.setAlphaF(max(0.0, min(1.0, level)))
            fill = QColor(widget.palette().color(QPalette.ColorRole.Highlight))
            fill.setAlphaF(BREEZE_PRESSED if sunken else 0.0)
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(edge, 1.0))
            p.setBrush(fill)
            p.drawRoundedRect(r, radius, radius)
            p.restore()
        focus = keyboard_focus(widget, opt)
        if focus:                    # reached with Tab: Breeze's ring, 2 px outside the shape
            focus_ring(p, r.adjusted(-2, -2, 2, 2), widget.palette(), radius + 2)
        o = QStyleOptionToolButton(self._plain(opt, widget))
        if focus:
            o.state &= ~QStyle.StateFlag.State_HasFocus
        # the desktop's own hover frame and the pressed frame give way to the round one;
        # a checked (on) button keeps the desktop's look
        o.state &= ~QStyle.StateFlag.State_MouseOver
        if not opt.state & QStyle.StateFlag.State_On:
            o.state &= ~QStyle.StateFlag.State_Sunken
            o.activeSubControls = QStyle.SubControl.SC_None
        if widget.property(toolpress.KIND) and not o.icon.isNull():
            # 1.1.44: its icon moving after a click (toolpress.py): the button drawn without it,
            # then the icon on its own, kept inside the button's frame
            icon, o.icon, o.text = QIcon(o.icon), QIcon(), ""
            super().drawComplexControl(cc, o, p, widget)
            area = super().subControlRect(cc, o, QStyle.SubControl.SC_ToolButton, widget)
            toolpress.paint(p, widget, icon, area, o.iconSize, r)
            return
        super().drawComplexControl(cc, o, p, widget)


class SlimBarStyle(QProxyStyle):
    """The navigation and bookmarks bars low (1.1.30, the owner: "slightly,
    not too much"; 1.1.32, the owner: as low as looks right, with a slight
    margin above and below, his choice "A" of the preview): no frame and at
    most 2 px of margin around the tallest item, so with Breeze the bars are
    40 and 34 px (46 and 40 in 1.1.31, 5 px above and below the buttons). The
    buttons, the icons and the address field keep their size. Set on the bar
    itself, never on its buttons."""

    def pixelMetric(self, metric, opt=None, widget=None):
        v = super().pixelMetric(metric, opt, widget)
        if metric == QStyle.PixelMetric.PM_ToolBarItemMargin:
            return min(v, 2)
        if metric == QStyle.PixelMetric.PM_ToolBarFrameWidth:
            return 0
        return v


_SLIM = None


def slim_bar(bar):
    """Give a toolbar SlimBarStyle (one shared object, Qt keeps no copy)."""
    global _SLIM
    if _SLIM is None:
        _SLIM = SlimBarStyle()
    bar.setStyle(_SLIM)


class HoverGlides(QObject):
    """Watches the buttons of a toolbar: under the mouse their "ike_hover"
    level glides to 1 and back (drawn by RoundHoverStyle)."""

    def __init__(self, bar, config):
        super().__init__(bar)
        self.bar, self.config = bar, config
        self.style = RoundHoverStyle()
        self.glides = {}
        self.presses = toolpress.Presses(bar, config)
        bar.installEventFilter(self)
        self.adopt()

    def adopt(self):
        """Take the toolbar's buttons that are not taken yet (after a change of the bar too)."""
        from PyQt6.QtWidgets import QToolButton
        if not part("toolbar_hover"):
            return
        for b in self.bar.findChildren(QToolButton):
            if b in self.glides or b.parentWidget() is not self.bar or b.property("ike_own_hover"):
                continue
            b.setStyle(self.style)
            b.installEventFilter(self)
            # the object's own methods: nothing kept on a button's wrapper
            g = effects.Glide(b, self.config, functools.partial(self._level, b))
            self.glides[b] = g
            b.destroyed.connect(functools.partial(self._forget, b))

    def take(self, b):
        """Give a button the toolbar's style at once (adopt() does it a moment
        after the button joins the toolbar): it is measured with it."""
        if part("toolbar_hover") and b.style() is not self.style:
            b.setStyle(self.style)
            b.updateGeometry()

    def _forget(self, b, _obj=None):
        self.glides.pop(b, None)

    def _level(self, b):
        g = self.glides.get(b)
        if g is not None:
            b.setProperty("ike_hover", g.value)
            b.update()

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        t = event.type()
        if obj is self.bar:
            if t == QEvent.Type.ChildAdded:
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(0, self.adopt)
            return False
        g = self.glides.get(obj)
        if g is not None:
            if t == QEvent.Type.Enter:
                g.to(1)
            elif t == QEvent.Type.Leave:
                g.to(0)
            elif t in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease) and self._clicked(obj, event):
                self.presses.pressed(obj)          # 1.1.44: its icon moves once (toolpress.py)
        return False

    @staticmethod
    def _clicked(b, event):
        """A left click on b: on the press for a button that opens its menu at once, else on the
        release inside it (what QToolButton takes for a click)."""
        from PyQt6.QtCore import QEvent
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        instant = b.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup
        if event.type() == QEvent.Type.MouseButtonPress:
            return instant
        return not instant and b.rect().contains(event.position().toPoint())
