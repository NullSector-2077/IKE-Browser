"""The shield: its toolbar icon and the panel that opens from it."""


from math import sqrt

from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFontMetricsF,
    QGuiApplication,
    QIcon,
    QIconEngine,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyle,
    QStyleOptionToolButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, polish
from .config import LEVEL_NAMES, LEVELS, rank
from .i18n import T
from .uistyle import Switch

LEVEL_LETTER = {"compatibility": "C", "balanced": "B", "strict": "K", "maximum": "M"}
# The letter's colour for each level (1.1.27, the owner: a colour of its own
# for each level, readable inside the octagon: each one has a contrast of 7:1
# or more with its dark centre, tests/test_launcher_icons.py). Off: a white X.
LEVEL_COLOUR = {"compatibility": "#FFD54F",     # yellow: the lightest protection
                "balanced": "#69F0AE",          # green: the everyday level
                "strict": "#65C2EF",            # Kontrol: the light blue of the logo's K (1.1.30)
                "maximum": "#FF9EE8"}           # pink: the strongest
CENTRE_COLOUR = "#061E37"
# the octagon in the address bar (1.1.30, the owner: a little smaller, so its
# rim no longer nearly touches the bar's border, and its letter a little
# smaller inside it; it was 1.15 and the letter half the octagon)
# 1.1.48 (the owner): a little smaller again, so it sits in the cut end of the address field with the same
# room on every side (its rails, number and lights follow it: they are measured on it)
TOOLBAR_SHIELD_GROW = 0.96
TOOLBAR_LETTER = 0.92


def _t(text):
    """Marks a text for the language packs (tools/check-lang.py); T() translates it when shown."""
    return text



def octagon(rect, grow=1.0):
    """The octagon's polygon in rect, its side and its stroke's width (the
    shield's own geometry, shared with the interference animation)."""
    side = min(rect.width(), rect.height()) * 0.84 * grow
    centre = rect.center()
    # The SVG references use a 21-unit polygon and a 1.7-unit round stroke.
    stroke = side * (1.7 / 22.7)
    edge = (side - stroke) / 2
    cut = edge * (sqrt(2) - 1)
    polygon = QPolygonF([centre + QPointF(x, y) for x, y in
                         ((-cut, -edge), (cut, -edge), (edge, -cut), (edge, cut),
                          (cut, edge), (-cut, edge), (-edge, cut), (-edge, -cut))])
    return polygon, side, stroke


def paint_shield(p, rect, level, grow=1.0, letter=1.0):
    """Draw the Breeze octagon and the glyph of the applied protection level
    (its letter in the level's colour; a white X when off)."""
    polygon, side, stroke = octagon(rect, grow)
    if side <= 0:
        return
    centre = rect.center()

    off = level == "off"
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#C4CBD3" if off else "#3DAEE9"), stroke,
                  Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor("#343C46" if off else CENTRE_COLOUR))
    p.drawPolygon(polygon)

    ink = QColor("#F1F3F6")
    if off:
        arm = side * 0.14
        p.setPen(QPen(ink, side * 0.09, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(centre + QPointF(-arm, -arm), centre + QPointF(arm, arm))
        p.drawLine(centre + QPointF(-arm, arm), centre + QPointF(arm, -arm))
    else:
        paint_cyber_letter(p, centre, side, LEVEL_LETTER.get(level, "B"),
                           QColor(LEVEL_COLOUR.get(level, "#F1F3F6")), letter)
    p.restore()


# The level letters in a "cyber" cut (1.1.27, the owner): drawn as strokes on a
# 4 x 7 grid, straight lines with corners cut at 45 degrees and square ends,
# the same at every size (no font: the same letters on every computer). Each
# letter is a list of strokes; each stroke a list of grid points.
CYBER = {
    "C": [[(4, 0), (1, 0), (0, 1), (0, 6), (1, 7), (4, 7)]],
    "B": [[(0, 3.5), (3, 3.5), (4, 2.5), (4, 1), (3, 0), (0, 0), (0, 7), (3, 7), (4, 6), (4, 4.5), (3, 3.5)]],
    # 1.1.30: Kontrol (the owner's name for Strict): the K of the logo, a stem and two arms
    # at 45 degrees that meet on it
    "K": [[(0, 0), (0, 7)], [(4, 0), (0.5, 3.5), (4, 7)], [(0, 3.5), (0.5, 3.5)]],
    "M": [[(0, 7), (0, 0), (2, 2.8), (4, 0), (4, 7)]],
}
# where each letter gets its "cyber" notch: a short cut across one stroke
CYBER_NOTCH = {"C": ((0, 3.5), "h"), "B": ((0, 3.5), "h"), "K": ((0, 5.25), "h"), "M": ((2, 2.8), "v")}


def paint_cyber_letter(p, centre, side, letter, colour, scale=1.0):
    """One level letter, cyber cut, centred in the octagon of size `side`.
    Every point of the letter sits on the screen's pixel grid and its strokes
    are a whole number of pixels wide, so the letter is sharp at 16, 22 and
    24 px too (no stroke spread over two pixels)."""
    from PyQt6.QtGui import QPainterPathStroker
    strokes = CYBER.get(letter)
    if not strokes:
        return
    dev = p.device()
    dpr = dev.devicePixelRatioF() if dev is not None else 1.0
    tf = p.worldTransform()
    dpr *= max(tf.m11(), 1e-6)                    # a painter that scales (an icon drawn larger)
    height = side * 0.50 * scale
    unit = height / 7.0
    # thick enough to read at 16 px, not heavier than the octagon's own rim at large sizes
    pen_px = max(1, round(max(1.25, min(unit * 1.25, side * 0.085)) * dpr))
    pen_w = pen_px / dpr
    half = 0.5 / dpr if pen_px % 2 else 0.0       # an odd width: on the pixels' centres
    x0, y0 = centre.x() - 2 * unit, centre.y() - 3.5 * unit

    def at(gx, gy):
        return QPointF(round((x0 + gx * unit) * dpr) / dpr + half, round((y0 + gy * unit) * dpr) / dpr + half)
    path = QPainterPath()
    for stroke in strokes:
        path.moveTo(at(*stroke[0]))
        for x, y in stroke[1:]:
            path.lineTo(at(x, y))
    stroker = QPainterPathStroker()
    stroker.setWidth(pen_w)
    stroker.setCapStyle(Qt.PenCapStyle.SquareCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    stroker.setMiterLimit(2.0)
    outline = stroker.createStroke(path).simplified()
    # centred on the letter as drawn (its square ends included), by whole pixels
    d = centre - outline.boundingRect().center()
    shift = QPointF(round(d.x() * dpr) / dpr, round(d.y() * dpr) / dpr)
    outline.translate(shift)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.fillPath(outline, colour)
    # the notch only where there is room for it to be seen (26 px and up)
    notch = CYBER_NOTCH.get(letter)
    if notch and side >= 26:
        (nx, ny), way = notch
        c = at(nx, ny) + shift
        gap = max(1.0, round(pen_px * 0.45)) / dpr
        reach = pen_w * 0.9
        rect = (QRectF(c.x() - reach, c.y() - gap / 2, 2 * reach, gap) if way == "h"
                else QRectF(c.x() - gap / 2, c.y() - reach, gap, 2 * reach))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(rect, QColor(CENTRE_COLOUR))
    p.restore()


_PIXMAPS = {}


class _ShieldEngine(QIconEngine):
    """The protection icon rendered at the requested resolution."""

    def __init__(self, level, grow, letter=1.0):
        super().__init__()
        self.level, self.grow, self.letter = level, grow, letter

    def clone(self):
        return _ShieldEngine(self.level, self.grow, self.letter)

    def paint(self, painter, rect, mode, state):
        if mode == QIcon.Mode.Disabled:
            painter.save()
            painter.setOpacity(painter.opacity() * 0.45)
        paint_shield(painter, QRectF(rect), self.level, self.grow, self.letter)
        if mode == QIcon.Mode.Disabled:
            painter.restore()

    def pixmap(self, size, mode, state):
        # The toolbar asks for the shield at each repaint of the address bar
        # (dozens of times while a page loads); the same picture is drawn
        # once and kept, for each size and state (1.1.18).
        key = (self.level, self.grow, self.letter, size.width(), size.height(), mode, state,
               QGuiApplication.font().key())
        pm = _PIXMAPS.get(key)
        if pm is None:
            pm = QPixmap(size)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            self.paint(p, QRect(0, 0, size.width(), size.height()), mode, state)
            p.end()
            if len(_PIXMAPS) > 64:
                _PIXMAPS.clear()
            _PIXMAPS[key] = pm
        return QPixmap(pm)

    def availableSizes(self, mode=QIcon.Mode.Normal, state=QIcon.State.Off):
        return [QSize(s, s) for s in (16, 20, 22, 24, 32, 48)]


def shield_icon(level, size=22, grow=1.0, letter=1.0):
    """Shield glyph for a protection level. `size` is kept for callers that
    name one; the icon draws itself at whatever size it is shown."""
    return QIcon(_ShieldEngine(level, grow, letter))


class ShieldButton(QToolButton):
    """The octagon and its number on the same vertical centre line.

    1.1.33 (the owner: the octagon moved at every block, as its number grew):
    the octagon keeps its place at the end of the address bar and the number
    stands before it, right-aligned, a little smaller, in three cells of the
    same width (from 1000 on "1k", "2k"...). The button is always as wide as an
    octagon and three cells, so neither the octagon nor the icons Qt shows
    before it in the bar move any more."""

    GAP = 3
    CELLS = 3
    # the number in the logo's typeface and the colour of its K, discreet (1.1.30);
    # 1.1.33: 0.5 of the octagon's side (it was 0.6)
    COUNT_SIZE = 0.5               # of the octagon's side, in pixels of the typeface

    def icon_rect(self):
        """Where the octagon is drawn: the end of the button (the pulse ring
        opens and the interference runs around it, 1.1.27)."""
        side = min(self.width(), self.height(), self.iconSize().height())
        x = 0 if self.isRightToLeft() else self.width() - side
        return QRectF(x, (self.height() - side) / 2, side, side)

    def shown_text(self):
        """The number as drawn: three signs at most (the full number is the
        button's text, its tooltip and the shield panel's)."""
        text = self.text()
        if not text.isdigit():
            return text
        n = int(text)
        return text if n < 1000 else "%dk" % min(99, n // 1000)

    def count_pixels(self):
        return max(9, round(self.iconSize().height() * self.COUNT_SIZE))

    def cell(self):
        """The width of one cell: the typeface's widest figure."""
        from . import cyberfont
        if cyberfont.usable("0", self.count_pixels()):
            return cyberfont.width("0", self.count_pixels())
        return self.fontMetrics().horizontalAdvance("0")

    def count_width(self, text):
        return self.cell() * len(text)

    def count_span(self):
        """(left, right) of the number as drawn, in the button; empty at the octagon."""
        r = self.icon_rect()
        w = self.count_width(self.shown_text()) if self.text() else 0
        if self.isRightToLeft():
            return (r.right() + self.GAP, r.right() + self.GAP + w) if w else (r.right(), r.right())
        return (r.left() - self.GAP - w, r.left() - self.GAP) if w else (r.left(), r.left())

    def count_start(self):
        """Where the number begins (the "+N" rises before it)."""
        return self.count_span()[0]

    def count_end(self):
        """Where the number ends."""
        return self.count_span()[1]

    def count_colour(self):
        from . import cyberfont
        field = self.parentWidget() or self
        # the address field paints its own ground (polish.paint_field): its own Base is see-through
        return cyberfont.k_colour(polish.field_ground(field), field.palette().color(QPalette.ColorRole.Text))

    def _count_area(self, x, side, rtl):
        """Where the number is drawn: beside the octagon, the whole height."""
        from PyQt6.QtCore import QRect
        gap = self.GAP
        return (QRect(int(x + side + gap), 0, self.width(), self.height()) if rtl
                else QRect(0, 0, max(0, int(x - gap) + 1), self.height()))

    def sizeHint(self):
        side = self.iconSize().height()
        return QSize(side + self.GAP + int(round(self.CELLS * self.cell() + 0.49)) + self.RAIL_CUT, side)

    RAIL_WEIGHT = 0.8              # of the octagon's rim (1.1.34, the owner: a little thicker; it was 0.62)
    RAIL_CUT = 3                   # px of the rails' ends cut at 45 degrees
    RAIL_SPACE = 4                 # px between the octagon's rim and the rails (1.1.33; 1.1.34: two more, the owner)

    def _geometry_key(self):
        return (self.width(), self.height(), self.iconSize().height(), len(self.shown_text()) if self.text() else 0,
                self.isRightToLeft(), self.devicePixelRatioF())

    def rails(self):
        """The rails, worked out once for each size and number's width (1.1.37: at every picture before)."""
        key = self._geometry_key()
        if getattr(self, "_rails_cache", (None,))[0] != key:
            self._rails_cache = (key, self._make_rails())
        return self._rails_cache[1]

    def _make_rails(self):
        """The two rails (1.1.33, the owner's choice "A" of the preview): the octagon's
        rim goes on, above and below the number, as far as its first figure, the
        ends cut at 45 degrees as the logo's letters. Each rail starts RAIL_SPACE pixels
        from where the octagon's slanted edge crosses the rail's height, following its rim.
        Returns ([top points, bottom points], the rail's width)."""
        from math import sqrt
        r = self.icon_rect()
        _poly, side, stroke = octagon(r, TOOLBAR_SHIELD_GROW)
        edge = (side - stroke) / 2                  # as octagon() draws it
        cut_oct = edge * (sqrt(2) - 1)
        dpr = max(1.0, self.devicePixelRatioF())
        width = max(1.0, round(stroke * self.RAIL_WEIGHT * dpr)) / dpr
        cx, cy = r.center().x(), self.height() / 2
        half = self.count_pixels() * 0.5             # half the figures' height
        d = min(half + 3.5, edge)                    # how far from the middle the rails run
        # on whole device pixels, so a thin line stays sharp, and the lower one the mirror of the upper
        # about the middle (the owner: symmetric by measure; each snapped on its own was up to a pixel off)
        top = round((cy - d - width / 2) * dpr) / dpr + width / 2
        bottom = self.height() - top
        rtl = self.isRightToLeft()
        start, end = self.count_span()
        cut = self.RAIL_CUT
        lines = []
        for y, toward in ((top, 1), (bottom, -1)):
            off = abs(y - cy)
            # where the line at this height meets the octagon's slanted edge (its outer side),
            # then RAIL_SPACE pixels away from it (the owner: not stuck to the shield)
            meet = edge - max(0.0, off - cut_oct) + stroke / 2 + self.RAIL_SPACE
            if rtl:
                inner, outer = cx + meet, end + 2
                lines.append([QPointF(inner, y), QPointF(outer - cut, y), QPointF(outer, y + cut * toward)])
            else:
                inner, outer = cx - meet, start - 2
                lines.append([QPointF(inner, y), QPointF(outer + cut, y), QPointF(outer, y + cut * toward)])
        return lines, width

    def _paint_rails(self, p):
        """The rails, as a path made once for each number's width and the button's
        size (a repaint of the octagon's animation only strokes it again): the
        rim's blue, full at the octagon and lighter towards the cut ends."""
        from PyQt6.QtGui import QBrush, QLinearGradient, QPainterPath, QPen
        key = (self.width(), self.height(), self.iconSize().height(), len(self.shown_text()),
               self.isRightToLeft(), self.devicePixelRatioF())
        if key != getattr(self, "_rails_key", None):
            lines, width = self.rails()
            path = QPainterPath()
            for pts in lines:
                path.moveTo(pts[0])
                for q in pts[1:]:
                    path.lineTo(q)
            rim = QColor("#3DAEE9")
            soft = QColor(rim)
            soft.setAlphaF(0.72)
            g = QLinearGradient(lines[0][0], QPointF(lines[0][2].x(), lines[0][0].y()))
            g.setColorAt(0.0, rim)
            g.setColorAt(1.0, soft)
            self._rails_key = key
            self._rails_path = path
            self._rails_pen = QPen(QBrush(g), width, Qt.PenStyle.SolidLine,
                                   Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(self._rails_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(self._rails_path)
        p.restore()

    # 1.1.34 (the owner): the number turns as the little wheel of a mechanical counter. Each figure
    # that changes, or appears, is on a drum that spins up through the figures before it and stops on
    # the new one with a small click; the figures on the drum's sides lean away and darken; figures that
    # stay keep still. Only while it turns: nothing moves at rest.
    ROLL_MS = 380            # one step of the wheel; a few more steps add a little (ROLL_STEP_MS each)
    ROLL_STEP_MS = 70
    ROLL_MOST = 4            # the steps shown at most (a jump from 1 to 9 shows the last ones)
    ROLL_ANGLE = 60.0        # degrees between two figures on the drum

    def setText(self, text):
        old = self.shown_text() if self.text() else ""
        super().setText(text)
        new = self.shown_text() if self.text() else ""
        if new and not old:
            self._trail_wake()
        if old == new or not new or not self._rolling_on():
            return
        import time
        self._wheels = self._wheels_for(old, new)
        steps = max((len(w) - 1 for w in self._wheels.values()), default=1)
        self._roll_ms = self.ROLL_MS + self.ROLL_STEP_MS * max(0, steps - 1)
        self._roll_from = old or " "
        self._roll_at = 0.0
        self._roll_t0 = time.monotonic()
        self._fx_start()

    def rolling(self):
        """Is the number turning now?"""
        return bool(getattr(self, "_roll_from", None))

    def _wheels_for(self, old, new):
        """For each place (counted from the right) whose figure changes: the figures its wheel shows,
        from the old one (or nothing) to the new one, a figure up each step."""
        wheels = {}
        for k in range(len(new)):
            ch = new[-1 - k]
            was = old[-1 - k] if k < len(old) else ""
            if ch == was:
                continue
            if ch.isdigit():
                start = int(was) if was.isdigit() else (int(ch) - self.ROLL_MOST + 1) % 10
                seq = [str((start + i) % 10) for i in range((int(ch) - start) % 10 + 1)]
                if not was.isdigit():
                    seq = [""] + seq            # a new figure: the wheel turns in from an empty face
                if len(seq) > self.ROLL_MOST + 1:
                    seq = [seq[0]] + seq[-self.ROLL_MOST:]
                if len(seq) < 2:
                    seq = [was, ch]
            else:
                seq = [was, ch]
            wheels[k] = seq
        for k in range(len(new), len(old)):     # a place that goes away turns to an empty face
            wheels[k] = [old[-1 - k], ""]
        return wheels

    def _rolling_on(self):
        from . import polish
        app = getattr(self.window(), "app", None)
        config = getattr(app, "config", None)
        return config is not None and self.isVisible() and polish.moving(config, "shield_roll")

    # 1.1.34 (the owner): a light runs along the rails, as along the logo's circuits, there and straight
    # back in one run, then two seconds of rest, in the colour of the protection level. Only the run
    # itself moves (TRAIL_MS each way), in the rest nothing is drawn again; none while the number is not shown, the window is not
    # on the screen, the level is off or the interface's effects are off
    TRAIL_MS = 700           # each way
    TRAIL_REST = 2000        # after a run, before the next
    TRAIL_LENGTH = 0.45      # of the rail
    TRAIL_WEIGHT = 1.3       # how thick the light is, of its drawn width
    CHARGE_MS = 700          # the octagon taking the light in after a run, where the card draws
    level = None             # the protection level shown (MainWindow.update_shield)

    def set_level(self, level):
        if level != self.level:
            self.level = level
            self.update()
        self._trail_wake()

    def _trail_on(self):
        from . import polish
        app = getattr(self.window(), "app", None)
        config = getattr(app, "config", None)
        win = self.window()
        return (config is not None and bool(self.text()) and self.level in LEVEL_COLOUR and self.isVisible()
                and not win.isMinimized() and polish.moving(config, "shield_trail"))

    def _trail_wake(self):
        """Starts the runs when they may run and are not running yet."""
        from PyQt6.QtCore import QTimer
        if getattr(self, "_trail_timer", None) is None:
            self._trail_timer = QTimer(self)
            self._trail_timer.setSingleShot(True)
            self._trail_timer.timeout.connect(self._trail_run)
        if not self._trail_timer.isActive() and getattr(self, "_trail_at", None) is None and self._trail_on():
            self._trail_timer.start(400)

    def _trail_run(self):
        import time
        if not self._trail_on():
            return                        # asleep until the number, the level or the window wakes it
        self._trail_at = 0.0
        self._trail_t0 = time.monotonic()
        self.card()
        self._fx_start()

    def card(self):
        """The graphics card's sheet for the octagon's pulses and the rails' light (1.1.44, the owner: the
        graphic effects on the card; cardlight.py); None where the button paints them itself."""
        from . import cardlight
        return cardlight.sheet(self, "shield", self._light)

    def _light(self):
        """The lights that move now, as numbers for the card's "shield" program."""
        polygon, _side, stroke = octagon(self.icon_rect(), TOOLBAR_SHIELD_GROW)
        anim = getattr(self, "interference", None)
        out = anim.light(polygon, stroke) if anim is not None else {"uPulse": (0.0, 0.0, 0.0, stroke)}
        span = self._trail_span() if self.text() else None
        charge = self._charge() if out["uPulse"][1] <= 0 else None          # the pulses have the rim while they run
        out["uTrail"], out["uCharge"] = (0.0, 0.0, 1.0, 0.0), -1.0 if charge is None else charge
        if span is None and charge is None:
            return out
        lines, width = self.rails()
        box = polygon.boundingRect()
        out.setdefault("uOct", (box.center().x(), box.center().y(), box.width() / 2, 0.0))
        out["uRail"] = [(q.x(), q.y()) for pts in lines for q in pts]
        out["uTrailColour"] = QColor(LEVEL_COLOUR[self.level]).getRgbF()[:3]
        if span is not None:
            out["uTrail"] = (*span, width, 1.0)
        return out

    def _charge(self):
        """How far on the octagon is in taking the rails' light in (0 to 1), after a run where the card
        draws (1.1.45); None when it is not."""
        import time
        since = getattr(self, "_charge_t0", None)
        if since is None or not self.text() or self.level not in LEVEL_COLOUR:
            return None
        at = (time.monotonic() - since) * 1000 / self.CHARGE_MS
        if at >= 1.0:
            self._charge_t0 = None
            return None
        return at

    def _trail_span(self):
        """Where the rails' light is now: its head and its tail, of the rail's length from the octagon's
        end; None while none runs. 1.1.35 (the owner: the light did not end the same way each time): it
        comes out of the octagon, runs off the far end whole, comes back in and goes into the octagon
        whole, so each way starts from nothing and ends in nothing (it stopped half seen at the octagon
        and went out at once): either may be before the rail's start or past its end."""
        from PyQt6.QtCore import QEasingCurve
        at = getattr(self, "_trail_at", None)
        if at is None or self.level not in LEVEL_COLOUR:
            return None
        back = at >= 0.5                                       # the second half of the run: on its way back
        go = QEasingCurve(QEasingCurve.Type.InOutSine).valueForProgress(2 - at * 2 if back else at * 2)
        head = go * (1 + self.TRAIL_LENGTH) - (self.TRAIL_LENGTH if back else 0.0)   # 0 at the octagon, 1 at the far end
        return head, head + (self.TRAIL_LENGTH if back else -self.TRAIL_LENGTH)

    def _effects_area(self):
        """What the number's moving effects need painted again now: the wheels' part while they turn, the
        rails whole while their light runs; an empty QRect when nothing moves."""
        from PyQt6.QtCore import QRect
        area = QRect()
        if getattr(self, "_roll_from", None):
            side = min(self.width(), self.height(), self.iconSize().height())
            area = area.united(self._count_area(self.icon_rect().x(), side, self.isRightToLeft()))
        from . import cardlight
        if getattr(self, "_trail_at", None) is not None and not cardlight.drawn(self):
            area = area.united(self._trail_area())
        return area

    def _fx_start(self):
        """One clock for the number's effects (1.1.37, the owner: at most 2 % of a processor with every
        effect on): the turning wheels and the rails' light are moved on and painted together, FRAME_MS (15 a second)
        apart, in one repaint; while the pulses run round the octagon, their own pictures paint them
        (interference._update). Before, each effect had an animation that woke the program at every frame
        of the screen (60 a second) and asked for its own repaint of the address field."""
        from PyQt6.QtCore import QTimer

        from . import cardlight, interference
        if getattr(self, "_fx_timer", None) is None:
            self._fx_timer = QTimer(self)
            self._fx_timer.timeout.connect(self._fx_tick)
        # where the card draws the rails' light, at its rhythm (60 a second)
        ms = cardlight.FRAME_MS if cardlight.drawn(self) else interference.FRAME_MS
        if not self._fx_timer.isActive() or self._fx_timer.interval() != ms:
            self._fx_timer.start(ms)

    def _fx_advance(self, now):
        """Moves the effects on to now; ends those that are over. Returns the part to paint again."""
        from PyQt6.QtCore import QRect
        done = QRect()
        if getattr(self, "_trail_at", None) is not None:
            self._trail_at = min(1.0, (now - self._trail_t0) * 1000 / (self.TRAIL_MS * 2))
            if self._trail_at >= 1.0:
                done = done.united(self._trail_area())
                self._trail_done()
        if self.rolling():
            self._roll_at = min(1.0, (now - self._roll_t0) * 1000 / self._roll_ms)
            if self._roll_at >= 1.0:
                side = min(self.width(), self.height(), self.iconSize().height())
                done = done.united(self._count_area(self.icon_rect().x(), side, self.isRightToLeft()))
                self._roll_from = None
        if getattr(self, "_trail_at", None) is not None:
            self.trail_frames = getattr(self, "trail_frames", 0) + 1
        if self.rolling():
            self.roll_frames = getattr(self, "roll_frames", 0) + 1
        return done.united(self._effects_area())

    def _fx_tick(self):
        import time
        anim = getattr(self, "interference", None)
        if anim is not None and anim.drives_frames():
            return                                    # the pulses' own pictures move and paint them
        from . import cardlight
        area = self._fx_advance(time.monotonic())
        if not area.isEmpty():
            self.update(area)
        card = cardlight.drawn(self)
        if card is not None:
            card.update()
        if getattr(self, "_trail_at", None) is None and not self.rolling() and self._charge() is None:
            self._fx_timer.stop()

    def _trail_done(self):
        import time

        from . import cardlight
        self._trail_at = None
        if cardlight.drawn(self):
            self._charge_t0 = time.monotonic()
        self._trail_timer.start(self.TRAIL_REST)            # the rest, then the next run

    def _trail_area(self):
        key = self._geometry_key()
        if getattr(self, "_trail_area_cache", (None,))[0] != key:
            self._trail_area_cache = (key, self._make_trail_area())
        return self._trail_area_cache[1]

    def _make_trail_area(self):
        """What a step of the light paints again: the number's part and the whole of both rails with the
        light's soft edge (1.1.35, the owner: a dot of light stayed. The rails' octagon end and the light's
        round edge reach past the number's part, towards the octagon: what was drawn there, when the
        octagon's own animation painted it, was never painted over)."""
        import math

        from PyQt6.QtCore import QRect
        side = min(self.width(), self.height(), self.iconSize().height())
        area = self._count_area(self.icon_rect().x(), side, self.isRightToLeft())
        lines, width = self.rails()
        pad = (width + 2.2) * self.TRAIL_WEIGHT + 2                                  # the soft stroke (width + 2.2) and its smoothing
        for pts in lines:
            xs, ys = [q.x() for q in pts], [q.y() for q in pts]
            area = area.united(QRect(math.floor(min(xs) - pad), math.floor(min(ys) - pad),
                                     math.ceil(max(xs) - min(xs) + 2 * pad) + 1, math.ceil(max(ys) - min(ys) + 2 * pad) + 1))
        return area

    def showEvent(self, event):
        super().showEvent(event)
        self._trail_wake()
        # 1.1.37 (the owner: less processor time): the button paints the address field's own background
        # under itself, so a picture of its effects stops at the button: before, each one repainted the
        # address field and the toolbar behind it too (the field is a flat colour there, its Base)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

    def _paint_trail(self, p):
        """The light on the rails: a short bright stretch in the level's colour, fading behind it."""
        from PyQt6.QtGui import QLinearGradient, QPen
        span = self._trail_span()
        if span is None:
            return
        lines, width = self.rails()
        colour = QColor(LEVEL_COLOUR[self.level])
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from PyQt6.QtGui import QPainterPath

        def point(pts, d):
            """The point d pixels along the rail from the octagon's end (its straight part, then its cut);
            before the start or past the end, on the line of its first or last part (where the light's
            soft tail is while it comes in or goes out: its fade keeps its length)."""
            for q0, q1 in zip(pts, pts[1:]):
                seg = math.hypot(q1.x() - q0.x(), q1.y() - q0.y())
                if d <= seg or q1 is pts[-1]:
                    f = d / seg if seg else 0.0
                    return QPointF(q0.x() + (q1.x() - q0.x()) * f, q0.y() + (q1.y() - q0.y()) * f)
                d -= seg
            return pts[-1]

        import math
        for pts in lines:
            # the whole rail, the 45-degree cut at its end included (the owner)
            lens = [math.hypot(q1.x() - q0.x(), q1.y() - q0.y()) for q0, q1 in zip(pts, pts[1:])]
            total = sum(lens)
            head, tail = span[0] * total, span[1] * total
            lo, hi = max(0.0, min(head, tail)), min(total, max(head, tail))
            if hi - lo < 0.5:
                continue
            path = QPainterPath(point(pts, lo))
            run = 0.0
            for q, seg in zip(pts[1:], lens):       # the rail's own corner, where it falls inside the light
                run += seg
                if lo < run < hi:
                    path.lineTo(q)
            path.lineTo(point(pts, hi))
            t_pt, h_pt = point(pts, tail), point(pts, head)
            g = QLinearGradient(t_pt, h_pt)
            fade = QColor(colour)
            fade.setAlphaF(0.0)
            g.setColorAt(0.0, fade)
            g.setColorAt(1.0, colour)
            glow = QColor(colour)
            glow.setAlphaF(0.38)
            soft = QLinearGradient(t_pt, h_pt)
            soft.setColorAt(0.0, fade)
            soft.setColorAt(1.0, glow)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(soft, (width + 2.2) * self.TRAIL_WEIGHT, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPath(path)
            p.setPen(QPen(g, width * self.TRAIL_WEIGHT + 0.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
            p.drawPath(path)
        p.restore()

    @staticmethod
    def _wheel_ease(t):
        """The wheel's turn: quick, then it passes the figure a little and clicks back on it."""
        from PyQt6.QtCore import QEasingCurve
        curve = QEasingCurve(QEasingCurve.Type.OutBack)
        curve.setOvershoot(1.1)
        return curve.valueForProgress(max(0.0, min(1.0, t)))

    def paintEvent(self, event):
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        option.icon = QIcon()
        option.text = ""
        p = QPainter(self)
        field = self.parentWidget() or self
        p.fillRect(event.rect(), polish.field_ground(field))      # the field paints its own ground (polish.paint_field)
        self.style().drawComplexControl(QStyle.ComplexControl.CC_ToolButton, option, p, self)
        side = min(self.width(), self.height(), self.iconSize().height())
        rtl = self.isRightToLeft()
        x = self.icon_rect().x()
        # 1.1.37 (the owner: at most 2 % of a processor with every effect on): only the parts the repaint
        # reaches are drawn (a step of the rails' light leaves the octagon alone, a step of the pulses
        # the number), and the number at rest is one picture made once
        from . import cardlight
        card = cardlight.drawn(self)           # the moving lights are the graphics card's, where it draws them
        dirty = event.rect()
        icon_r = self.icon_rect().toAlignedRect().adjusted(-side // 2, -side // 2, side // 2, side // 2)
        if dirty.intersects(icon_r):
            pm = self.icon().pixmap(QSize(side, side), self.devicePixelRatioF())
            p.drawPixmap(QPointF(x, (self.height() - pm.deviceIndependentSize().height()) / 2), pm)
            anim = getattr(self, "interference", None)
            if anim is not None and anim.style is not None and not (card and anim.moving()):
                # I.K.E. Interference (1.1.32): over the octagon's own rim, never over its letter
                polygon, _side, stroke = octagon(self.icon_rect(), TOOLBAR_SHIELD_GROW)
                anim.paint(p, polygon, stroke)
        if self.text() and dirty.intersects(self._trail_area()):
            self._paint_rails(p)
            if not card:
                self._paint_trail(p)

        text = self.shown_text() if self.text() else ""
        if text and not event.rect().intersects(self._count_area(x, side, rtl)):
            text = ""                  # only the octagon is painted again (its animation)
        if text:
            from . import cyberfont
            px, cell = self.count_pixels(), self.cell()
            left = self.count_start()
            colour = self.count_colour()
            cyber = cyberfont.usable(text, px)
            if not cyber:
                p.setPen(self.palette().color(QPalette.ColorRole.ButtonText))
            old = getattr(self, "_roll_from", None) or ""
            t = getattr(self, "_roll_at", 1.0) if old else 1.0
            wheels = getattr(self, "_wheels", {}) if t < 1.0 else {}
            if not wheels:
                dpr = self.devicePixelRatioF()
                key = (text, px, cell, colour.rgba(), dpr, self.width(), self.height(), rtl, cyber, p.font().key())
                if getattr(self, "_still_key", None) != key:
                    still = QPixmap(max(1, round(self.width() * dpr)), max(1, round(self.height() * dpr)))
                    still.setDevicePixelRatio(dpr)
                    still.fill(Qt.GlobalColor.transparent)
                    q = QPainter(still)
                    q.setRenderHints(p.renderHints())
                    q.setFont(p.font())
                    q.setPen(p.pen())
                    self._draw_count(q, text, px, cell, left, colour, cyber, {}, 1.0)
                    q.end()
                    self._still_key, self._still = key, still
                p.drawPixmap(0, 0, self._still)
                p.end()
                return
            self._draw_count(p, text, px, cell, left, colour, cyber, wheels, t)
        p.end()

    def _ink(self, text, px, cyber):
        """What text draws, its box on its own origin and baseline (the typeface's, or the button's font)."""
        from . import cyberfont
        if cyber and cyberfont.usable(text, px):
            return cyberfont.outline(text, px)[0].boundingRect()
        return QFontMetricsF(self.font()).tightBoundingRect(text)

    def _figures_shift(self, text, px, cyber):
        """How far the cells' figures go so that the number, as drawn, is centred between the rails'
        two ends (the owner, 1.2.x: centred by measure, not by eye). Each figure is centred in its
        cell, so the number's own middle is the cells' middle plus a quarter of what its last figure
        is wider than its first."""
        from math import copysign, sqrt
        lines, width = self.rails()
        inner, tip = lines[0][0].x(), lines[0][-1].x()
        # the cut end's stroke reaches half its width past its point, across the 45 degrees
        tip += copysign(width / 2 / sqrt(2), tip - inner)
        rails_middle = (inner + tip) / 2
        start, end = self.count_span()
        first, last = self._ink(text[0], px, cyber).width(), self._ink(text[-1], px, cyber).width()
        return rails_middle - (start + end) / 2 - (last - first) / 4

    def _draw_count(self, p, text, px, cell, left, colour, cyber, wheels, t):
        """The number: its figures, the turning wheels' figures when they turn."""
        if text:
            from . import cyberfont
            if not cyber:
                p.setPen(self.palette().color(QPalette.ColorRole.ButtonText))
                baseline = self.height() / 2 - QFontMetricsF(p.font()).tightBoundingRect(text).center().y()
            if wheels:
                p.save()                          # the wheels turn between the rails only
                p.setClipRect(QRectF(0, self.height() / 2 - px * 0.8, self.width(), px * 1.6))
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

            def draw(ch, centre, dy, alpha, squash=1.0):
                if alpha <= 0 or not ch or squash <= 0.02:
                    return
                p.setOpacity(alpha)
                mid = self.height() / 2 + dy
                if squash < 1.0:
                    p.save()
                    p.translate(0, mid)
                    p.scale(1.0, squash)
                    p.translate(0, -mid)
                if cyber and cyberfont.usable(ch, px):
                    cyberfont.paint(p, centre, mid, ch, px, colour)
                else:
                    p.drawText(QPointF(centre - self._ink(ch, px, False).center().x(), baseline + dy), ch)
                if squash < 1.0:
                    p.restore()
            import math
            radius = px * 0.95                    # the drum: a figure 60 degrees round sits 0.8 figure away
            turn = self._wheel_ease(t)
            right = self.count_end() if not self.isRightToLeft() else left + cell * len(text)
            old = getattr(self, "_roll_from", None) if wheels else None
            shift = self._figures_shift(text, px, cyber)
            if old and old.strip():           # the number slides to its new place as its wheels turn
                shift += (self._figures_shift(old.strip(), px, cyber) - shift) * (1.0 - turn)
            for k in range(max(len(text), max(wheels, default=-1) + 1)):
                # each sign centred in its cell, counted from the octagon: a narrow "1" moves nothing
                centre = shift + ((right - cell * (k + 0.5)) if not self.isRightToLeft()
                                  else (left + cell * (len(text) - k - 0.5)))
                seq = wheels.get(k)
                if seq is None:
                    if k < len(text):
                        draw(text[-1 - k], centre, 0, 1.0)
                    continue
                at = turn * (len(seq) - 1)          # where the wheel is, in figures (past the last a little)
                for i, ch in enumerate(seq):
                    angle = math.radians((i - at) * self.ROLL_ANGLE)
                    if abs(angle) >= math.pi / 2:
                        continue
                    lean = math.cos(angle)
                    # a figure further round leans away (shorter) and darkens; below comes up, above goes
                    draw(ch, centre, radius * math.sin(angle), lean ** 1.6, lean)
            p.setOpacity(1.0)
            if wheels:
                p.restore()


class ShieldPanel(QWidget):
    """Popup of the shield button: master switch, level and per-site controls."""

    HINTS = {
        "off": "Nothing is blocked or altered on this site.",
        "compatibility": "Blocks known ads and trackers and cleans tracking links. Cookies and "
                         "device data are left alone: for sites that break otherwise.",
        "balanced": "Also blocks cross-site cookies and adds per-site noise to canvas, WebGL "
                    "and audio fingerprints. Recommended.",
        "strict": "Balanced plus generic hardware, screen, font and Client Hints values, and "
                  "no WebGPU. Some sites may misbehave.",
        "maximum": "Kontrol plus English as the only language shown to sites. "
                   "Some sites may misbehave.",
    }

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self._busy = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        # the parts are made in this order, which is also the order of the keyboard's Tab
        self._header()
        self._levels()
        self._advanced()
        self._diagnosis()
        self._privacy_switches()
        settings = QPushButton(T("Protection settings…"), self)
        self._lay_out(lay)
        lay.addWidget(settings)
        self._connect(settings)

    def _header(self):
        """The site's name, the master switch and the count of what was blocked."""
        self.title = QLabel(self)
        f = self.title.font()
        f.setBold(True)
        self.title.setFont(f)
        self.master = QPushButton(self)
        self.master.setCheckable(True)
        self.master.setMinimumHeight(38)
        self.master.setIconSize(QSize(22, 22))
        self.master.setToolTip(T("Switch every protection on or off for this site"))
        self.count = QLabel(self)
        cf = self.count.font()
        cf.setPointSizeF(cf.pointSizeF() * 2.2)
        cf.setBold(True)
        self.count.setFont(cf)
        self.count_label = QLabel(T("trackers and ads blocked on this page"), self)

    def _levels(self):
        """The level of this site and the default one, with the hint of the level."""
        self.site_level = QComboBox(self)
        self.global_level = QComboBox(self)
        for combo in (self.site_level, self.global_level):
            for lv in LEVELS:
                combo.addItem(shield_icon(lv, 16), T(LEVEL_NAMES[lv]), lv)
        self.hint = QLabel(self)
        self.hint.setWordWrap(True)
        self.hint.setMinimumWidth(320)

    def _advanced(self):
        """The advanced controls of this site, folded until asked for."""
        self.adv_btn = QToolButton(self)
        self.adv_btn.setText(T("Advanced controls"))
        self.adv_btn.setCheckable(True)
        self.adv_btn.setAutoRaise(True)
        self.adv_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.adv = QWidget(self)
        al = QVBoxLayout(self.adv)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(6)
        self.ads = QComboBox(self.adv)
        self.ads.addItem(T("Block ads and trackers"), None)
        self.ads.addItem(T("Allow ads and trackers"), False)
        self.cookies = QComboBox(self.adv)
        self.cookies.addItem(T("Cookies: as set by the level"), None)
        self.cookies.addItem(T("Block cross-site cookies"), "3p")
        self.cookies.addItem(T("Block all cookies"), "all")
        self.cookies.addItem(T("Allow all cookies"), "allow")
        self.fp = Switch(T("Fingerprinting protection"), self.adv)
        self.https = Switch(T("Upgrade connections to HTTPS"), self.adv)
        self.noscript = Switch(T("Block scripts on this site"), self.adv)
        self.dark = Switch(T("Dark mode on this site"), self.adv)
        self.detail = QLabel(self.adv)
        self.detail.setTextFormat(Qt.TextFormat.RichText)
        self.perms = QLabel(self.adv)
        self.perms.setWordWrap(True)
        self.perms_reset = QPushButton(T("Reset this site's permissions"), self.adv)
        self.perms_reset.clicked.connect(self._reset_perms)
        for wdg in (self.ads, self.cookies, self.fp, self.https, self.noscript, self.dark,
                    self.detail, self.perms, self.perms_reset):
            al.addWidget(wdg)

    def _diagnosis(self):
        """Repair this site, the diagnosis's note, the site's own workers and the repair made."""
        self.repair_btn = QPushButton(T("Repair this site…"), self)
        self.repair_btn.setToolTip(T("Find the protection that breaks this page and turn off "
                                     "only that one, for this site only"))
        self.repair_btn.clicked.connect(self._repair)
        # 1.1.32, the diagnosis (incompat.py) and the safety warnings: what the
        # octagon's colour means, in words (never by colour alone), the
        # probable cause and what the repair changes; "Repair this site" is
        # put forward only for an incompatibility, never for a danger
        self.diag_note = QLabel(self)
        self.diag_note.setWordWrap(True)
        self.diag_note.setTextFormat(Qt.TextFormat.PlainText)
        # 1.1.32, the owner's decision: the site's own background workers run at
        # Kontrol and Maximum; one quiet line for whoever opens the shield (the
        # octagon does not light up for it) and a per-site choice, remembered
        self.workers_line = QLabel(self)
        self.workers_line.setWordWrap(True)
        self.workers_btn = QPushButton(self)
        self.workers_btn.clicked.connect(self._toggle_workers)
        self.diag_ok = QPushButton(T("This site works fine"), self)
        self.diag_ok.setToolTip(T("The octagon goes back to normal for this site in this tab"))
        self.diag_ok.clicked.connect(self._site_works)
        self.repaired = QLabel(self)
        self.repaired.setWordWrap(True)
        self.repaired_undo = QPushButton(T("Undo the repair"), self)
        self.repaired_undo.clicked.connect(self._undo_repair)

    def _privacy_switches(self):
        """The protected time zone and common English, each with its ⓘ."""
        # the protected time zone (1.1.24, timezone.py): for every site, after a restart
        # 1.1.30: each explanation in the ⓘ after its switch, as in Settings (two
        # lines of text under them made the closed panel taller than the room
        # below the shield on a small screen, tests/test_engines_110.py)
        from .dialogs import InfoButton
        self.zone = Switch(T("Protected time zone"), self)
        self.zone_hint = InfoButton(T("Sites see the time zone UTC, not yours. Some sites will show "
                                      "wrong times. After a restart."), self)
        self.zone.clicked.connect(self._zone_changed)
        # common English (1.1.30): sites are told en-US at every level
        self.english = Switch(T("Common English language"), self)
        self.english_hint = InfoButton(T("Sites see American English, the most common language, not "
                                         "yours. I.K.E. keeps your language. Fully after a restart."), self)
        self.english.clicked.connect(self._english_changed)

    def _lay_out(self, lay):
        """The panel's rows from the top, in their order, but for the settings' button under them."""
        sep = QFrame(self)
        sep.setFrameShape(QFrame.Shape.HLine)
        # the site's icon beside its name (polish.py)
        self.site_icon = QLabel(self)
        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(self.site_icon)
        head.addWidget(self.title, 1)
        lay.addLayout(head)
        lay.addWidget(self.master)
        lay.addWidget(self.count)
        lay.addWidget(self.count_label)
        from .polish import BlockBars
        self.kinds = BlockBars(self)             # what was blocked here, by kind (polish.py)
        lay.addWidget(self.kinds)
        lay.addWidget(QLabel(T("Protection on this site"), self))
        lay.addWidget(self.site_level)
        lay.addWidget(self.hint)
        lay.addWidget(self.diag_note)
        lay.addWidget(self.repair_btn)
        lay.addWidget(self.diag_ok)
        lay.addWidget(self.workers_line)
        lay.addWidget(self.workers_btn)
        lay.addWidget(self.repaired)
        lay.addWidget(self.repaired_undo)
        lay.addWidget(self.adv_btn)
        lay.addWidget(self.adv)
        lay.addWidget(sep)
        lay.addWidget(QLabel(T("Default for all sites"), self))
        lay.addWidget(self.global_level)
        for switch, info in ((self.zone, self.zone_hint), (self.english, self.english_hint)):
            row = QHBoxLayout()
            row.setSpacing(4)
            row.addWidget(switch)
            row.addWidget(info, 0, Qt.AlignmentFlag.AlignVCenter)
            row.addStretch(1)
            lay.addLayout(row)

    def _connect(self, settings):
        """What the master switch, the levels, the advanced controls and the settings' button do."""
        self.master.clicked.connect(self._master_clicked)
        self.adv_btn.toggled.connect(self._adv_toggled)
        self.site_level.currentIndexChanged.connect(self._site_changed)
        self.global_level.currentIndexChanged.connect(self._global_changed)
        self.ads.currentIndexChanged.connect(lambda _i: self._opt("ads", self.ads.currentData()))
        self.cookies.currentIndexChanged.connect(
            lambda _i: self._opt("cookies", self.cookies.currentData()))
        self.fp.clicked.connect(lambda on: self._opt("fp", None if on else False))
        self.https.clicked.connect(lambda on: self._opt("https", None if on else False))
        self.noscript.clicked.connect(self._noscript_changed)
        self.dark.clicked.connect(self._dark_changed)
        settings.clicked.connect(lambda: (self.win.shield_menu.hide(),
                                          self.win.open_settings("protection")))

    def _adv_toggled(self, on):
        self.adv.setVisible(on)
        self.adv_btn.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)
        cfg = self.win.app.config
        if not self._busy and cfg.get("shield_advanced") != on:
            cfg["shield_advanced"] = on
            cfg.save()
        QTimer.singleShot(0, self._resize_popup)

    def _resize_popup(self):
        # taller or shorter: the menu follows, stays on the screen and scrolls if needed (1.1.10)
        self.win.fit_shield_menu()

    def refresh(self):
        self._busy = True
        cfg = self.win.app.config
        host = self.win.current_host()
        web = bool(host)
        sh = self.win.app.shields
        level = cfg.level_for(host) if web else cfg["shield_level"]
        on = level != "off"
        self.title.setText(host or APP_NAME)
        from . import polish
        v = self.win.current_view()
        show = polish.part("panel_icons") and web and v is not None
        if show:
            self.site_icon.setPixmap(self.win.site_icon(v.url().toString()).pixmap(18, 18))
        self.site_icon.setVisible(show)
        self.master.setChecked(on)
        self.master.setIcon(shield_icon(level, 22))
        self.master.setText(T("Protection is ON for this site") if on
                            else T("Protection is OFF for this site"))
        st = sh.site_stats(host)
        self.count.setText(str(st["ads"] + st["scripts"]))
        self.site_level.setCurrentIndex(LEVELS.index(level))
        self.global_level.setCurrentIndex(LEVELS.index(cfg["shield_level"]))
        self.zone.setChecked(bool(cfg.get("protect_timezone")))
        self.english.setChecked(bool(cfg.get("common_english")))
        self.hint.setText(T(self.HINTS[level]))
        self.ads.setCurrentIndex(1 if cfg.site_opt(host, "ads") is False else 0)
        self.cookies.setCurrentIndex(max(0, self.cookies.findData(cfg.site_opt(host, "cookies"))))
        self.fp.setChecked(rank(level) >= 2 and cfg.site_opt(host, "fp") is not False)
        self.fp.setEnabled(web and rank(level) >= 2)
        self.https.setChecked(bool(cfg["https_only"]) and cfg.site_opt(host, "https") is not False)
        self.https.setEnabled(web and on and bool(cfg["https_only"]))
        self.noscript.setChecked(web and not sh.scripts_allowed(host))
        self.dark.setVisible(web and bool(cfg.get("comp_dark", True)))
        self.dark.setChecked(web and sh.dark_for(host))
        rows = ((T("Ads and trackers"), st["ads"]), (T("Scripts blocked"), st["scripts"]),
                (T("Cross-site cookies refused"), st["cookies"]),
                (T("Upgrades to HTTPS"), st["https"]),
                (T("Tracking parameters removed"), st["params"]))
        # the site's own workers (1.1.32): refused (Maximum), or let run with
        # the computer's own values (Kontrol); shown only where there are any
        if st.get("workers"):
            rows += ((T("Background workers blocked"), st["workers"]),)
        if st.get("workers_open"):
            rows += ((T("Site's own workers allowed"), st["workers_open"]),)
        self.kinds.show_stats(rows if web else [])
        self.detail.setText("<table>%s</table>" % "".join(
            "<tr><td>%s&nbsp;&nbsp;&nbsp;</td><td align='right'><b>%d</b></td></tr>" % r
            for r in rows))
        perms = self.win.site_permissions()
        self.perms.setText(T("Permissions: %s") % (", ".join(perms) if perms else T("none granted")))
        self.perms_reset.setVisible(bool(perms))
        for w in (self.master, self.site_level, self.noscript, self.dark):
            w.setEnabled(web)
        for w in (self.ads, self.cookies):
            w.setEnabled(web and on)
        from . import repair
        self.repair_btn.setVisible(web and on and bool(cfg["repair_button"]))
        self.show_diagnosis()
        self._show_workers(host if web else "", level, st)
        fixed = repair.repaired(cfg, host) if web else []
        self.repaired.setText(T("Repaired: turned off here: %s.") % ", ".join(
            T(repair.NAMES[k]) for k in fixed) if fixed else "")
        self.repaired.setVisible(bool(fixed))
        self.repaired_undo.setVisible(bool(fixed))
        adv = bool(cfg.get("shield_advanced"))
        self.adv_btn.setChecked(adv)
        self.adv.setVisible(adv)
        self.adv_btn.setArrowType(Qt.ArrowType.DownArrow if adv else Qt.ArrowType.RightArrow)
        self._busy = False
        QTimer.singleShot(0, self._resize_popup)     # rows may have appeared or gone

    def _repair(self):
        f = self.win.app.diagnosis.finding(self.win.current_view())
        if f is not None and f.keys == ("kontrol",):
            # Maximum refused the site's own workers (2026-11-28): no repair
            # lets them in at Maximum; the user chooses Kontrol for the site
            self._use_kontrol()
            return
        self.win.shield_menu.hide()
        self.win.repair_site()

    # Maximum's own finding (incompat.MaximumWorkers): what the one choice means
    KONTROL_CHOICE = _t("“Use Kontrol on this site” lets them run on this site only, "
                        "with your computer's real details; Maximum stays on everywhere else.")

    # the consequence of the narrow repair, said before the user chooses it
    REPAIR_CHANGES = _t("“Repair this site” turns off only that protection, for this site only; "
                        "every other protection stays on.")
    HELP = _t("I.K.E. can help you fix it while keeping every other protection on.")

    def show_diagnosis(self):
        """The octagon's state in words, the probable cause and the repair put
        forward (1.1.32). Opening or closing the panel changes nothing."""
        state, text = self.win.interference_state()
        lines = []
        f = None
        if state == "danger":
            lines.append("⛔ " + T(text))
        elif state is not None:
            f = self.win.app.diagnosis.finding(self.win.current_view())
            lines.append("⚠ " + T(text))
            if f is not None:
                lines.append(T(f.cause))
                if f.keys == ("kontrol",):
                    lines.append(T(self.KONTROL_CHOICE))
                else:
                    lines.append(T(self.REPAIR_CHANGES) if f.keys else T(self.HELP))
        v = self.win.current_view()
        if state is None and v is not None and getattr(v, "_ike_confirmed", None) is not None \
                and v._ike_confirmed == getattr(v, "_ike_loads", None):
            # the green's words stay here until the next page (the review)
            lines.append("✓ " + T(self.win.CONFIRM_TEXT))
        self.diag_note.setText("\n".join(lines))
        self.diag_note.setVisible(bool(lines))
        incompat = state in ("attention", "serious")
        self.diag_ok.setVisible(incompat)
        # the repair put forward: the panel's default button, in bold
        font = self.repair_btn.font()
        if font.bold() != incompat:
            font.setBold(incompat)
            self.repair_btn.setFont(font)
        self.repair_btn.setDefault(incompat)
        # at Maximum the one choice for refused workers is Kontrol for the site
        kontrol = f is not None and f.keys == ("kontrol",)
        label = T(self.USE_KONTROL) if kontrol else T("Repair this site…")
        if self.repair_btn.text() != label:
            self.repair_btn.setText(label)
        host = self.win.current_host()
        cfg = self.win.app.config
        if incompat:
            # put forward even where the user hid the button from the panel:
            # it is the one way to the narrow repair the text speaks of
            self.repair_btn.setVisible(bool(host))
        elif state == "danger":
            # a safety warning is not an incompatibility: no repair offered
            self.repair_btn.setVisible(False)
        else:
            self.repair_btn.setVisible(bool(host) and cfg.level_for(host) != "off" and bool(cfg["repair_button"]))

    WORKERS_RUN = _t("This site uses background programs that cannot be protected: "
                     "they can show your computer's real details. Block them if you prefer more protection.")
    WORKERS_BLOCKED = _t("This site's background programs are blocked: more protection, but the site may not work.")
    WORKERS_MAX = _t("Maximum blocks this site's background programs, because they cannot be protected: "
                     "the site may not work. Kontrol lets them run on this site.")
    USE_KONTROL = _t("Use Kontrol on this site")

    def _show_workers(self, host, level, st):
        """The quiet line about the site's own workers that cannot be
        protected: at Kontrol (1.1.32) shown where they ran in this session or
        where the user blocked them, with the block and its undo; at Maximum
        (2026-11-28) shown where they were refused, with Kontrol for the site
        as the user's own choice (no exception at Maximum). Never on a page
        of a safety warning (they stay out there at every level)."""
        cfg = self.win.app.config
        sh = self.win.app.shields
        lv = rank(level)
        fp_on = bool(host) and cfg.site_opt(host, "fp") is not False
        danger = bool(host) and sh.worker_danger(host)
        self._workers_kontrol = False
        if lv >= 4:
            show = bool(host) and bool(st.get("workers")) and not danger
            if show:
                self._workers_kontrol = True
                self.workers_line.setText(T(self.WORKERS_MAX))
                self.workers_btn.setText(T(self.USE_KONTROL))
        else:
            blocked = bool(host) and cfg.site_opt(host, "workers") is True
            ran = bool(host) and (bool(st.get("workers_open")) or sh.workers_ran(host, self.win.private))
            show = bool(host) and lv == 3 and fp_on and (ran or blocked) and not danger
            if show:
                self.workers_line.setText(T(self.WORKERS_BLOCKED if blocked else self.WORKERS_RUN))
                self.workers_btn.setText(T("Allow them again") if blocked else T("Block them on this site"))
        self.workers_line.setVisible(show)
        self.workers_btn.setVisible(show)

    def _use_kontrol(self):
        """Kontrol for this site, chosen by the user (2026-11-28): the site's
        own workers that cannot be protected run there, with the computer's
        own values; every other protection of Kontrol stays on. Undone from
        the site's level in this panel."""
        host = self.win.current_host()
        if not host:
            return
        self.win.app.config.set_site_level(host, "strict", explicit=True)
        v = self.win.current_view()
        if v is not None:
            self.win.app.diagnosis.resolved(v)
        self._apply()

    def _toggle_workers(self):
        """Block the site's own workers on this site, or allow them again:
        remembered for the site, the page loaded again (1.1.32). At Maximum
        the button offers Kontrol for the site instead."""
        host = self.win.current_host()
        if not host:
            return
        if getattr(self, "_workers_kontrol", False):
            self._use_kontrol()
            return
        cfg = self.win.app.config
        if cfg.site_opt(host, "workers") is True:
            # the block may be a parent's (the review): this site only, so an
            # allowance of its own here, the parent's block left as it is
            holder = cfg.site_opt_holder(host, "workers")
            cfg.set_site_opt(host, "workers", None if holder == host else False)
            if cfg.site_opt(host, "workers") is True:
                cfg.set_site_opt(host, "workers", False)
        else:
            cfg.set_site_opt(host, "workers", True)
            o = cfg["site_opts"].get(host) or {}
            if "workers" in (o.get("repaired") or []):
                o["repaired"] = [k for k in o["repaired"] if k != "workers"]
        self._apply()

    def _site_works(self):
        """The user says the site works: the finding of this tab ends (the
        protections stay exactly as they are)."""
        v = self.win.current_view()
        if v is not None:
            self.win.app.diagnosis.resolved(v)
        self.show_diagnosis()
        QTimer.singleShot(0, self._resize_popup)

    def _undo_repair(self):
        from . import repair
        repair.undo(self.win.app.config, self.win.current_host())
        self._apply()

    def _reset_perms(self):
        self.win.site_permissions(reset=True)
        self.refresh()

    def _apply(self, reload=True):
        app = self.win.app
        app.config.save()
        app.shields.apply_settings()
        app.refresh_windows()
        self.refresh()
        if reload:
            v = self.win.current_view()
            if v:   # skip the cache so already-loaded trackers are checked again
                v.page().triggerAction(QWebEnginePage.WebAction.ReloadAndBypassCache)

    def _master_clicked(self, on):
        cfg = self.win.app.config
        host = self.win.current_host()
        if on:
            cfg.set_site_level(host, None)
            if cfg.level_for(host) == "off":       # the global default itself is off
                cfg.set_site_level(host, "balanced")
        else:
            cfg.set_site_level(host, "off")
        self._apply()

    def _opt(self, key, value):
        if self._busy:
            return
        self.win.app.config.set_site_opt(self.win.current_host(), key, value)
        self._apply()

    def _site_changed(self, _i):
        if self._busy:
            return
        self.win.app.config.set_site_level(self.win.current_host(),
                                           self.site_level.currentData())
        self._apply()

    def _global_changed(self, _i):
        if self._busy:
            return
        cfg = self.win.app.config
        cfg["shield_level"] = self.global_level.currentData()
        host = self.win.current_host()
        if cfg["site_levels"].get(host) == cfg["shield_level"]:
            cfg["site_levels"].pop(host, None)
        self._apply()

    def _zone_changed(self, on):
        if self._busy:
            return
        cfg = self.win.app.config
        cfg["protect_timezone"] = bool(on)
        cfg.save()
        from . import timezone
        if timezone.active() != bool(on):
            self.win.toast(T("Restart I.K.E. to use it."), 5000)

    def _english_changed(self, on):
        if self._busy:
            return
        cfg = self.win.app.config
        cfg["common_english"] = bool(on)
        cfg.save()
        # the request header and the pages at once; workers, Intl and the
        # engine's own texts follow --lang, read at start
        self.win.app.shields.apply_settings()
        self.win.toast(T("Restart I.K.E. to use it."), 5000)

    def _toggle_list(self, key, host, present):
        lst = self.win.app.config[key]
        if present and host not in lst:
            lst.append(host)
        elif not present and host in lst:
            lst.remove(host)

    def _noscript_changed(self, on):
        if self._busy:
            return
        self._toggle_list("site_noscript", self.win.current_host(), on)
        self._apply()

    def _dark_changed(self, on):
        if self._busy:
            return
        self.win.app.set_site_dark(self.win.current_host(), on)
