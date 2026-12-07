"""I.K.E. Cyber Effects: short, opt-in effects of light on real browser events, drawn by the graphics card.

1.1.43 played small pictures, 1.1.44 thin strokes painted by the processor: quick, and the owner found
them ugly. 1.1.48 (the owner, from a prototype video): a "living circuit" in the accent colour, with
long trails that fade, a white-hot head, a bloom and sparks, I.K.E.'s octagon, gold for the final
click, for one to two and a half seconds. Each effect is a program of cybershaders.py that the card
runs on a see-through sheet (Flash, a cardlight.Sheet) laid over its element, or over a whole page or
window; the processor hands it a few numbers once, then only the time. Where no graphics card draws
(_card) the effects do not play at all: there is no painted copy of them.

Three effects that clashed with I.K.E.'s own page effects are gone since 1.1.48 (the new tab's
"Network" and "Circuit Rest", Kontrol's "HUD"); four are new (Secure Channel, Tab Shatter, Window
Boot, Tracker Spark). Each has its own switch, off until chosen; none plays with "Interface
effects" off, with reduced motion or in battery saver (effects.on); one at a time in a window; their
length is the desktop's animation speed times the user's "Effect speed" (cyber_speed). Nothing is drawn
into a page, no picture of anything is taken, no file is read.
"""

import math
import time

from PyQt6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPalette, QPen
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import cardlight, cybershaders, effects
from .config import CYBER_SPEEDS, cyber_speed
from .i18n import T
from .uistyle import Switch


def _t(text):
    """text, marked for the language packs: shown in the user's language in the effects' window."""
    return text


IDS = "ABCDEFGIJKLMOPQSTUV"

# key: (name, what it shows, its shape, its length in seconds at the desktop's normal speed)
EFFECTS = {
    "A": ("Purge", _t("Browsing data cleared: a scan line dissolves the page into light"), "purge", 2.0),
    "B": ("Core", _t("An update check: light runs round the shield"), "ring", 1.3),
    "C": ("Scanner", _t("Repair this site: a scan line crosses its bar"), "scan", 1.4),
    "D": ("Ghost", _t("A private window: light spreads along its toolbar"), "spread", 1.2),
    "E": ("Decode", _t("A page translated: a scan line crosses the panel"), "scan", 1.4),
    "F": ("Vault", _t("Passwords unlocked or locked: a padlock opens or closes"), "vault", 1.9),
    "G": ("Matrix", _t("The address as a QR code: corners of light lock round it"), "frame", 1.0),
    "I": ("Data Transfer", _t("A download starts: packets of light run into the Downloads button"), "flight", 1.9),
    "J": ("Energy Switch", _t("A switch turned on: light runs round it"), "ring", 0.9),
    "K": ("Tab Restore", _t("A sleeping tab woken: light runs round it"), "ring", 1.1),
    "L": ("Bookmark Circuit", _t("A bookmark saved: two lights close round the star"), "meet", 1.2),
    "M": ("Digital Seal", _t("Bookmarks exported: two lights seal the button"), "meet", 1.2),
    "O": ("Workspace Coupler", _t("Another workspace: light runs round its button"), "ring", 1.1),
    "P": ("Split Link", _t("The split view: light runs along the divider"), "run", 1.1),
    "Q": ("Find Lock", _t("A search finds its first match: light runs round the count"), "ring", 0.9),
    "S": ("Secure Channel", _t("A page loaded over HTTPS: light traces the padlock"), "meet", 1.1),
    "T": ("Tab Shatter", _t("A tab closed: it breaks into circuit lines"), "tear", 1.0),
    "U": ("Window Boot", _t("A new window: light runs once round its border"), "border", 1.5),
    "V": ("Tracker Spark", _t("A tracker blocked: a spark flies to the shield"), "flight", 0.9),
}

# the program each shape is drawn by, and for the outlines their kind (cybershaders "outline")
PROGRAM = {"ring": "outline", "meet": "outline", "frame": "outline", "border": "outline", "run": "trace",
           "spread": "trace", "purge": "scan", "scan": "scan", "flight": "flight", "vault": "vault",
           "tear": "tear"}
OUTLINE = {"ring": 0, "border": 0, "meet": 1, "frame": 2}

GOLD = QColor("#ffc83d")         # the final click
DARK = QColor("#0b0f15")         # I.K.E.'s dark: what a cleared page turns to
LIGHTS = "the Cyber Effects"     # what the standard error's line speaks of (cardlight._say)
QUIET = "SV"                     # effects that come by themselves: they never cut another one short
TRACKER_GAP = 4.0                # seconds: at most one tracker's spark in this time, in a window
ENDS = (QEvent.Type.Hide, QEvent.Type.Close, QEvent.Type.WindowStateChange, QEvent.Type.Resize)


def selected(config, key):
    return bool(config and config.get("cyber_" + key, False))


def enabled(config, key):
    return selected(config, key) and effects.on(config)


def speed(config):
    """The user's "Effect speed" (1: the desktop's own)."""
    return cyber_speed(config.get("cyber_speed") if config else None)


def length(config, key):
    """Effect key's length in seconds: at the desktop's animation speed, times the user's."""
    return EFFECTS[key][3] * effects.speed() / speed(config)


def _card(window):
    """Does a graphics card draw the effects in window? Only there do they play. As the bars' lights: a
    real card (never the processor in its place), in a window put together with OpenGL or with the card
    asked for everything; and in I.K.E.'s own small windows, which have no page (the sheet puts them
    together with OpenGL, as the switch for everything does)."""
    return cardlight.real_card() and (cardlight.opengl_window(window) or cardlight.everything
                                      or isinstance(window, QDialog))


class Flash(cardlight.Sheet):
    """One effect: the card's sheet laid over room (a rectangle of the window) for the effect's length,
    its program's clock run to fit it. Gone at its end, with its element or its window hidden, the window
    resized or minimised, its switch or the effects turned off, or when the card cannot run it."""

    ended, anchor, rate = False, None, 0.0      # (the window's events, a first picture: while it is made)

    def __init__(self, window, room, key, values, anchor, config, sample=False):
        super().__init__(window, PROGRAM[EFFECTS[key][2]], lambda: values)
        self.key, self.anchor, self.config, self.sample = key, anchor, config, sample
        self.long = length(config, key)
        self.rate = cybershaders.SECONDS[self._shader] / self.long
        self.setGeometry(room)
        self.raise_()
        if anchor is not window:
            anchor.installEventFilter(self)
        self._clock.timeout.connect(self._watch)
        self.run(True)

    def source(self):
        return cardlight.HEAD + cybershaders.MORE + cybershaders.PROGRAMS[self._shader]

    def seconds(self):
        return (time.monotonic() - self._since) * self.rate

    def _tell(self, why, name=""):
        cardlight._say(None if why else "graphics card", why, name, lights=LIGHTS)

    def _failed(self):
        super()._failed()
        self.finish()

    def _watch(self):
        """At every picture: over at its end, or as soon as it is no longer wanted."""
        wanted = effects.on(self.config) and (self.sample or selected(self.config, self.key))
        if time.monotonic() - self._since >= self.long or not wanted:
            self.finish()

    def eventFilter(self, obj, event):
        kind = event.type()
        if not self.ended and kind in ENDS and (obj is not self.anchor or kind == QEvent.Type.Hide):
            self.finish()
        return False

    def finish(self):
        if self.ended:
            return
        self.ended = True
        try:
            self.run(False)
            self.hide()
            window, room = self.parentWidget(), self.geometry()
            window.removeEventFilter(self)
            self.destroyed.connect(lambda _obj=None: QTimer.singleShot(0, lambda: _uncovered(window, room)))
            self.deleteLater()
            self.anchor.removeEventFilter(self)
        except RuntimeError:                  # the element, or the window, is gone already
            pass


def _uncovered(window, room):
    """The place a sheet covered, drawn again once the sheet is gone: by each widget under it. 1.2.0 (the
    owner: the toolbar's buttons, the lock and the search engine, where the effects play, turned black until
    the mouse passed over them or another program was opened): a card may keep showing the sheet's last
    empty picture there until the widgets below repaint. A repaint of the window alone left them black: Qt
    leaves out of it what an opaque child paints (the toolbar, the shield), and the widgets on them."""
    from PyQt6 import sip
    if sip.isdeleted(window):
        return
    for widget in (window, *window.findChildren(QWidget)):
        if widget.window() is not window or not widget.isVisible():
            continue
        place = QRect(widget.mapTo(window, QPoint(0, 0)), widget.size()).intersected(room)
        if not place.isEmpty():
            widget.update(place.translated(-widget.mapTo(window, QPoint(0, 0))))


def running(window):
    """The effect playing in window, or None."""
    flash = getattr(window, "_cyber_flash", None)
    return flash if flash is not None and not flash.ended else None


def cancel(window, keys=IDS):
    """Stop the effect playing in window, if it is one of keys."""
    flash = running(window)
    if flash is not None and flash.key in keys:
        flash.finish()


def play(anchor, config, key, *, area=None, sample=False, origin=None, closing=False):
    """Play effect key on anchor (or on area, a rectangle in anchor's pixels); origin: where the light of
    Data Transfer and of a tracker starts (in the window's pixels); closing: the vault locks. sample: a
    preview, whatever its own switch. False when it is not played."""
    if key not in EFFECTS or not (effects.on(config) if sample else enabled(config, key)):
        return False
    try:
        window = anchor.window()
        if not anchor.isVisible() or window.isMinimized() or not _card(window):
            return False
    except (AttributeError, RuntimeError):     # no element, or one deleted meanwhile
        return False
    if key in QUIET and running(window) is not None:
        return False
    target = _target(anchor, window, area)
    if target.width() < 2 or target.height() < 2 or not QRectF(window.rect()).intersects(target):
        return False
    shape = EFFECTS[key][2]
    room, values = _VALUES[PROGRAM[shape]](window, shape, target, many=key == "I", origin=origin, closing=closing)
    values.update(uColour=_rgb(_colour(anchor, key)), uGold=_rgb(GOLD))
    cancel(window)                            # one at a time in a window: the newest plays
    window._cyber_flash = Flash(window, room, key, values, anchor, config, sample)
    return True


def later(anchor, config, key, ms=0, **kw):
    """play() once the element has been laid out and drawn (a window just shown, a split just
    made): a single shot, nothing when the element is gone by then."""
    if not enabled(config, key):
        return

    def go():
        try:
            play(anchor, config, key, **kw)
        except RuntimeError:                  # the element was deleted meanwhile
            pass
    QTimer.singleShot(ms, go)


# --- what each program is handed ------------------------------------------------------------------
def _target(anchor, window, area):
    """The element's rectangle in the window's pixels (area: a part of it, to the fraction of a pixel)."""
    rect = QRectF(area if area is not None else anchor.rect())
    return rect.translated(QPointF(anchor.mapTo(window, QPoint(0, 0))))


def _room(window, rect, margin):
    """The sheet's rectangle: rect and margin px round it, inside the window."""
    return rect.toAlignedRect().adjusted(-margin, -margin, margin, margin).intersected(window.rect())


def _rgb(colour):
    return colour.redF(), colour.greenF(), colour.blueF()


def _colour(anchor, key):
    if key == "D":                           # the private windows' purple (PrivateTint)
        return QColor("#dbacf4" if anchor.palette().window().color().lightnessF() < .5 else "#8e44ad")
    return anchor.palette().color(QPalette.ColorRole.Highlight)


def _outline(window, shape, target, **_):
    if shape == "border":                    # round the whole window, inside its edge
        room, box, cut, reach, width = window.rect(), QRectF(window.rect()).adjusted(3, 3, -3, -3), 12.0, 120.0, 2.6
    else:
        box = target.adjusted(-2, -2, 2, 2)
        room, reach, width = _room(window, box, 44), 36.0, 1.5
        cut = max(1.5, min(min(box.width(), box.height()) / 3, 8.0))
    centre = box.center() - QPointF(room.topLeft())
    return room, {"uBox": (centre.x(), centre.y(), box.width() / 2, box.height() / 2),
                  "uShape": (cut, OUTLINE[shape], reach, width)}


def _trace(window, shape, target, **_):
    room = _room(window, target, 26)
    r = target.translated(-room.x(), -room.y())
    if shape == "run":                       # down its middle (the split view's divider)
        ends, both = (r.center().x(), r.top(), r.center().x(), r.bottom()), 0
    else:                                    # along its lower edge, from the middle (a toolbar)
        ends, both = (r.left() + 4, r.bottom() - 1, r.right() - 4, r.bottom() - 1), 1
    return room, {"uEnds": ends, "uTrace": (both, 1.6)}


def _scan(window, shape, target, **_):
    purge = shape == "purge"                 # down the page, into the dark; else across, light only
    return _room(window, target, 0), {"uScan": (0.0 if purge else 1.0, 1.0 if purge else 0.0), "uCover": _rgb(DARK)}


def _vault(window, shape, target, closing=False, **_):
    room = _room(window, target, 0)
    w, h = room.width(), room.height()
    s = max(60.0, min(170.0, min(w, h) * .42))             # the lock's body: about 170 px, less in a small window
    return room, {"uLock": (w / 2, h / 2 - .13 * s, s, -1.0 if closing else 1.0), "uRoom": (16, 16, w - 16, h - 16),
                  "uVeil": _rgb(window.palette().color(QPalette.ColorRole.Window))}


def _flight(window, shape, target, many=False, origin=None, **_):
    """many: three lanes and five packets into the button (a download), else one of each (a spark)."""
    start = QPointF(origin) if origin is not None else _page_middle(window)
    dock = target.center()
    end = target.bottom() + 2 if start.y() > dock.y() else target.top() - 2
    middle = _circuit(start.x(), start.y(), dock.x(), end)
    lanes = [middle, _beside(middle, -10), _beside(middle, 10)] if many else [middle] * 3
    return window.rect(), {"uPath": [point for lane in lanes for point in lane],
                           "uLanes": tuple(_long(lane) for lane in lanes),
                           "uDock": (dock.x(), dock.y(), max(target.width(), target.height()) / 2 + 1, 10.0),
                           "uFlight": (3 if many else 1, 5 if many else 1)}


def _tear(window, shape, target, **_):
    room = _room(window, target, 56)
    centre = target.center() - QPointF(room.topLeft())
    return room, {"uBox": (centre.x(), centre.y(), target.width() / 2, target.height() / 2)}


_VALUES = {"outline": _outline, "trace": _trace, "scan": _scan, "vault": _vault, "flight": _flight, "tear": _tear}


def _circuit(x0, y0, xd, yd):
    """Six points from (x0, y0) to (xd, yd) as a printed circuit runs: along to a bus half way, across
    it with turns of 45 degrees, then on to the end."""
    bus = (y0 + yd) / 2
    sx, sy = (1 if xd >= x0 else -1), (1 if yd >= y0 else -1)
    jog = max(1.0, min(30.0, abs(xd - x0) / 2, abs(yd - y0) / 4))
    return [(x0, y0), (x0, bus - sy * jog), (x0 + sx * jog, bus), (xd - sx * jog, bus), (xd, bus + sy * jog), (xd, yd)]


def _beside(points, d):
    """The line of points moved d px to its left, its corners kept on their bisectors."""
    def normal(a, b):
        x, y = b[0] - a[0], b[1] - a[1]
        n = math.hypot(x, y) or 1.0
        return y / n, -x / n
    last, moved = len(points) - 1, []
    for i, (x, y) in enumerate(points):
        n1 = normal(points[max(i - 1, 0)], points[max(i, 1)])
        n2 = normal(points[min(i, last - 1)], points[min(i + 1, last)])
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        moved.append((x + (n1[0] + n2[0]) * k, y + (n1[1] + n2[1]) * k))
    return moved


def _long(points):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))


# --- the browser's events ----------------------------------------------------------------------------
def page_view(win):
    """The page in view of a browser window (Purge goes over it)."""
    try:
        return win.current_view()
    except (AttributeError, RuntimeError):
        return None


def _page_middle(window):
    """The middle of the page in view, in the window's pixels (or of the window)."""
    view = page_view(window)
    if view is None or not view.isVisible():
        return QPointF(window.rect().center())
    return QPointF(view.mapTo(window, view.rect().center()))


def _tab(win, index):
    """(the widget tab index is drawn on, its rectangle there), or (None, None) where no tab shows."""
    if win.vtabs.isVisible():
        item = win.vtabs.item(index)
        if item is not None:
            return win.vtabs.viewport(), win.vtabs.visualItemRect(item).adjusted(2, 1, -2, -1)
    elif win.tabbar.isVisible():
        return win.tabbar, win.tabbar.tabRect(index).adjusted(2, 2, -2, -1)
    return None, None


def tab_restored(win, index):
    """K: a frozen tab back: light runs round it."""
    anchor, area = _tab(win, index)
    play(anchor, win.app.config, "K", area=area)


def tab_closed(win, index):
    """T: tab index, about to go, breaks into circuit lines where it was."""
    anchor, area = _tab(win, index)
    play(anchor, win.app.config, "T", area=area)


def secure(win, view):
    """S: the page in view came over HTTPS: light traces the address bar's padlock."""
    lock = win.urlbar.lock_button()
    if view is win.current_view() and view.url().scheme() == "https" and lock is not None and enabled(win.app.config, "S"):
        # round the padlock as drawn, 4 px from it on every side (the outline adds 2): its button is wider than
        # tall and the icon set decides where in its square the padlock is (the owner: centred by measure).
        # Looked at only when the effect is on
        play(lock, win.app.config, "S", area=_drawn(lock).adjusted(-2, -2, 2, 2))


def _drawn(widget):
    """The box of what widget paints, in its own pixels to the fraction of a pixel, as it is on the screen;
    its whole rectangle when it paints nothing."""
    from PyQt6.QtGui import QImage, QPixmap, QRegion
    dpr = widget.devicePixelRatioF()
    # at a scale of 125 % or 150 % the widget's place is not on whole screen pixels and Qt rounds what it
    # paints: it is painted here a whole number of screen pixels from its place, so it is rounded the same
    place = QPointF(widget.mapTo(widget.window(), QPoint(0, 0))) * dpr
    phase = QPointF(place.x() - math.floor(place.x()), place.y() - math.floor(place.y())) / dpr
    picture = QPixmap(widget.size() * dpr + QSize(1, 1))
    picture.setDevicePixelRatio(dpr)
    picture.fill(Qt.GlobalColor.transparent)
    p = QPainter(picture)
    p.translate(phase)
    widget.render(p, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)     # without what is under it
    p.end()
    image = picture.toImage().convertToFormat(QImage.Format.Format_Alpha8)
    w, h, stride = image.width(), image.height(), image.bytesPerLine()
    alpha = image.constBits().asstring(stride * h)
    rows = [max(alpha[y * stride:y * stride + w]) for y in range(h)]
    if not any(rows):
        return QRectF(widget.rect())
    (left, right), (top, bottom) = _edges([max(alpha[x:stride * h:stride]) for x in range(w)]), _edges(rows)
    return QRectF(left / dpr, top / dpr, (right - left) / dpr, (bottom - top) / dpr).translated(-phase)


def _edges(cover):
    """Where what is drawn begins and ends along a line of pixels (each one's most opaque point): an edge
    pixel counts as far as it is covered, so a padlock is centred to the fraction of a pixel."""
    lit = [i for i, a in enumerate(cover) if a]
    return lit[0] + 1 - cover[lit[0]] / 255, lit[-1] + cover[lit[-1]] / 255


def tracker_blocked(win, count, page):
    """V: the shield's count grew on the page in view: a spark flies from the page to the shield, at most
    once in TRACKER_GAP seconds. The count is only read: nothing of the blocking changes."""
    was, win._cyber_count = getattr(win, "_cyber_count", None), (page, count)
    now = time.monotonic()
    if was is None or was[0] != page or count <= was[1] or now - getattr(win, "_cyber_spark", -1e9) < TRACKER_GAP:
        return
    shield = win.shield_btn
    if play(shield, win.app.config, "V", area=shield.icon_rect().toAlignedRect(), origin=_page_middle(win)):
        win._cyber_spark = now


# --- the window of the switches ----------------------------------------------------------------------
class _Mock(QWidget):
    """A neutral stand-in of what an effect goes on, in the window's own colours."""

    def __init__(self, parent, kind):
        super().__init__(parent)
        self.kind = kind

    def paintEvent(self, _event):
        pal = self.palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        line = QColor(pal.color(QPalette.ColorRole.WindowText))
        line.setAlphaF(0.3)
        p.setPen(QPen(line, 1))
        p.setBrush(pal.color(QPalette.ColorRole.Base if self.kind != "button" else QPalette.ColorRole.Button))
        if self.kind == "page":
            p.drawRect(r)
            for i in range(int(r.height() // 14) - 1):
                y = r.top() + 12 + i * 14
                p.drawLine(QPointF(r.left() + 10, y), QPointF(r.right() - 30 - 20 * (i % 2), y))
        elif self.kind == "split":
            p.drawRect(QRectF(r.left(), r.top(), r.width() / 2 - 3, r.height()))
            p.drawRect(QRectF(r.center().x() + 3, r.top(), r.width() / 2 - 3, r.height()))
        elif self.kind == "code":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("white"))
            p.drawRect(r)
            p.setBrush(QColor("black"))
            s = r.width() / 9
            for i, j in ((1, 1), (1, 2), (2, 1), (6, 1), (7, 1), (7, 2), (1, 6), (1, 7), (2, 7), (4, 4), (5, 3),
                         (3, 5), (6, 6), (7, 5), (5, 7)):
                p.drawRect(QRectF(r.left() + i * s, r.top() + j * s, s, s))
        else:
            p.drawRoundedRect(r, 4, 4)
        p.end()


def _mock_for(key):
    """(kind, geometry in the 300 x 130 stage, the part played on, if not the whole stand-in)."""
    shape = EFFECTS[key][2]
    if shape in ("purge", "vault", "border"):
        return "page", QRect(10, 6, 280, 118), None
    if shape == "scan":
        return "page", QRect(20, 46, 260, 34), None
    if shape == "spread":
        return "page", QRect(20, 30, 260, 50), None
    if shape == "flight":                    # the button; the light starts in the stage's page
        return "button", QRect(248, 8, 36, 28), None
    if shape == "run":
        return "split", QRect(50, 10, 200, 110), QRect(97, 0, 6, 110)
    if shape == "frame":
        return "code", QRect(115, 30, 70, 70), None
    return "button", QRect(90, 48, 120, 32), None


class TrialOptions(QDialog):
    """Settings → Appearance → I.K.E. Cyber Effects…: a switch for each effect with its name and what it
    shows, a preview of it on a stand-in, "Select all" and "None", and the effects' speed."""

    def __init__(self, parent, config, chosen):
        super().__init__(parent)
        self.setWindowTitle("I.K.E. Cyber Effects")
        self.config = config
        self.boxes, self.notes = {}, []
        outer = QVBoxLayout(self)
        self.setMinimumWidth(760)                    # room for most notes on one or two lines
        self.stage = QWidget(self)
        self.stage.setFixedSize(300, 130)
        self.mock = None
        outer.addWidget(self.stage, alignment=Qt.AlignmentFlag.AlignHCenter)
        if not cardlight.real_card():
            outer.addWidget(_note(T("These effects are drawn by the graphics card: without one they do not play.")))
        outer.addLayout(self._switches(chosen))
        outer.addLayout(self._speed(chosen))
        outer.addWidget(self._buttons())

    def _switches(self, chosen):
        grid = QGridLayout()
        for i, key in enumerate(IDS):
            name, says = EFFECTS[key][:2]
            box = Switch(name, self)
            box.setChecked(bool(chosen.get("cyber_" + key, selected(self.config, key))))
            self.boxes[key] = box
            button = QPushButton(T("Preview"), self)
            button.clicked.connect(lambda _=False, k=key: self.preview(k))
            column = QVBoxLayout()
            column.setSpacing(0)
            column.addWidget(box)
            self.notes.append(_note(T(says)))
            column.addWidget(self.notes[-1])
            column.addStretch(1)                     # a short note keeps under its switch in a tall row
            row, col = divmod(i, 2)
            grid.addLayout(column, row, col * 2)
            grid.addWidget(button, row, col * 2 + 1, Qt.AlignmentFlag.AlignTop)
        return grid

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_notes()

    def _fit_notes(self):
        """A grid gives a wrapped line the height of one: each note gets the height its width needs, or
        it runs under the next switch."""
        for note in self.notes:
            need = note.heightForWidth(note.width())
            if need > 0 and note.minimumHeight() != need:
                note.setMinimumHeight(need)

    def _speed(self, chosen):
        lo, hi = CYBER_SPEEDS
        self.pace = QSlider(Qt.Orientation.Horizontal, self)
        self.pace.setRange(round(lo * 100), round(hi * 100))
        self.pace.setSingleStep(5)
        self.pace.setPageStep(25)
        self.pace.setValue(round(chosen.get("cyber_speed", speed(self.config)) * 100))
        shown = QLabel("%d%%" % self.pace.value(), self)
        shown.setMinimumWidth(shown.fontMetrics().horizontalAdvance("200%") + 4)
        self.pace.valueChanged.connect(lambda n: shown.setText("%d%%" % n))
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Effect speed"), self))
        row.addWidget(self.pace, 1)
        row.addWidget(shown)
        return row

    def _buttons(self):
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        for text, on in ((T("Select all"), True), (T("None"), False)):
            buttons.addButton(text, QDialogButtonBox.ButtonRole.ActionRole).clicked.connect(
                lambda _=False, on=on: self.set_all(on))
        return buttons

    def preview(self, key):
        """Play key on a stand-in of what it goes on; False where it cannot play (no card here)."""
        cancel(self)                          # one preview at a time
        if self.mock is not None:
            self.mock.hide()
            self.mock.deleteLater()
        kind, geometry, part = _mock_for(key)
        self.mock = _Mock(self.stage, kind)
        self.mock.setGeometry(geometry)
        self.mock.show()
        origin = QPointF(self.stage.mapTo(self, QPoint(80, 100)))
        return play(self.mock, self.config, key, area=part, sample=True, origin=origin)

    def set_all(self, checked):
        for switch in self.boxes.values():
            switch.setChecked(checked)

    def choices(self):
        """The settings chosen here, by their names."""
        chosen = {"cyber_" + key: box.isChecked() for key, box in self.boxes.items()}
        chosen["cyber_speed"] = self.pace.value() / 100
        return chosen


def _note(text):
    """A line that says what a switch does, quieter than the switch."""
    note = QLabel(text)
    note.setWordWrap(True)
    note.setEnabled(False)
    return note


def store(config, choices):
    """The effects' window's choices kept in config; True when one of them changed."""
    changed = [name for name, value in choices.items() if config.get(name, False) != value]
    for name in changed:
        config[name] = choices[name]
    return bool(changed)
