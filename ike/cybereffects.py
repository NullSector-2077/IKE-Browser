"""I.K.E. Cyber Effects: eighteen short, opt-in effects on real browser events (1.1.43, redrawn in 1.1.44).

1.1.44 (the owner: "fanno schifo e pieni di difetti"): 1.1.43 played small pictures (a box, a
lock, a star, dashes), loaded from a file of SVG frames, over the middle of whatever they
concerned: too small to see on a button, or a stray picture over the page. Now every effect is
one stroke of I.K.E.'s circuit drawn on the element itself, in the accent colour, with I.K.E.'s
octagon where it goes round something:

- ring:   a light runs once round the element's octagonal outline (a tab, a button, a pill);
- meet:   two lights leave its left side, run round it and meet on the right (something closed
          or made: a bookmark, the vault opened, an export written);
- sweep:  a line crosses the element with a short trail (the page cleared, a bar at work);
- run:    a light runs along a line (the split view's divider);
- spread: two lights run from the middle of a line to its ends (a private window's toolbar);
- frame:  four corners close round the element, as I.K.E. Capture's (the QR code).

Each is a widget of the window laid over the element for a few tenths of a second: drawn at
most effects.FRAME_CAP times a second, only its own places painted again, its length at the
desktop's animation speed (effects.duration), gone at its end; one at a time in a window; none
with "Interface effects" off, with reduced motion or in battery saver (effects.on). Nothing is
drawn into a page, no picture of anything is taken, no file is read.
"""

from PyQt6.QtCore import QEasingCurve, QEvent, QLineF, QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QRegion
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QPushButton, QVBoxLayout, QWidget

from . import effects
from .i18n import T
from .uistyle import Switch

IDS = "ABCDEFGHIJKLMNOPQR"

# key: (name, shape, ms)
EFFECTS = {
    "A": ("Purge", "sweep", 420),            # history or browsing data cleared: a line wipes the page
    "B": ("Core", "ring", 900),              # an update check or the lists' update: round the shield
    "C": ("Scanner", "sweep", 480),          # "Repair this site": a line crosses its bar
    "D": ("Ghost", "spread", 560),           # a private window: its toolbar's lower edge lights up
    "E": ("Decode", "sweep", 420),           # the first translated blocks: a line crosses the panel's head
    "F": ("Vault", "meet", 460),             # the password manager unlocked: round its window
    "G": ("Matrix", "frame", 280),           # the address as a QR code: corners close round the code
    "H": ("Network", "ring", 700),           # a new tab: a light round the search field
    "I": ("Data Transfer", "sweep", 420),    # a download starts or resumes: a glint crosses its bar
    "J": ("Energy Switch", "ring", 320),     # a switch turned on by hand: round its track
    "K": ("Tab Restore", "ring", 420),       # a frozen tab back: round the tab
    "L": ("Bookmark Circuit", "meet", 400),  # a bookmark saved: round the star
    "M": ("Digital Seal", "meet", 420),      # bookmarks exported: round the button
    "N": ("Kontrol HUD", "page", 320),       # ike:kontrol: its first pads lock on (kontrol.html)
    "O": ("Workspace Coupler", "ring", 360), # another workspace: round its button
    "P": ("Split Link", "run", 420),         # the split view: a light along the divider
    "Q": ("Find Lock", "ring", 320),         # a search in the page finds its first match: round the count
    "R": ("Circuit Rest", "page", 600),      # the new tab's logo: one pass of its circuits, then rest
}

TAIL = 0.28          # of the outline: how long a light's trail is
PEN = 2.0
GLOW = 5.0
MARGIN = 6           # px round an outline, for the glow
HIDE = (QEvent.Type.Hide, QEvent.Type.Close, QEvent.Type.WindowStateChange)
MOVED = (QEvent.Type.Resize, QEvent.Type.Move)


def catalog():
    """key: (name, shape, ms)."""
    return dict(EFFECTS)


def selected(config, key):
    return bool(config and config.get("cyber_" + key, False))


def enabled(config, key):
    return selected(config, key) and effects.on(config)


def eligible(anchor, config, key):
    return (enabled(config, key) and anchor is not None and anchor.isVisible()
            and not anchor.window().isMinimized())


def duration(key):
    return effects.duration(EFFECTS[key][2])


def _colour(anchor, key):
    if key == "D":                           # the private windows' purple (PrivateTint)
        return QColor("#dbacf4" if anchor.palette().window().color().lightnessF() < .5 else "#8e44ad")
    if key == "I":                           # over the bar's accent fill
        return anchor.palette().color(QPalette.ColorRole.HighlightedText)
    return anchor.palette().color(QPalette.ColorRole.Highlight)


def octagon(rect, cut=None):
    """The outline of rect with its corners cut at 45 degrees (I.K.E.'s octagon), starting and
    ending at the middle of its left side, clockwise."""
    r = QRectF(rect)
    c = min(r.width(), r.height()) / 3 if cut is None else cut
    c = max(1.5, min(c, 8.0, r.width() / 2.2, r.height() / 2.2))
    left, top, right, bottom, mid = r.left(), r.top(), r.right(), r.bottom(), r.center().y()
    path = QPainterPath(QPointF(left, mid))
    for x, y in ((left, top + c), (left + c, top), (right - c, top), (right, top + c), (right, bottom - c),
                 (right - c, bottom), (left + c, bottom), (left, bottom - c), (left, mid)):
        path.lineTo(x, y)
    return path


def _envelope(t):
    """How strongly the effect shows at t (0..1): in quickly, out over its last quarter."""
    if t < 0.08:
        return t / 0.08
    if t > 0.75:
        return max(0.0, (1.0 - t) / 0.25)
    return 1.0


class Pulse(QWidget):
    """One effect, laid over its element in the element's window; mouse-transparent, gone at
    its end, with its element hidden, closed, moved or resized, or with the effects turned off."""

    def __init__(self, anchor, config, key, shape, target, ms, sample=False, area=None):
        host = anchor.window()
        super().__init__(host)
        self.setObjectName("ike_cyber_pulse")
        self.anchor, self.host, self.config, self.key, self.shape = anchor, host, config, key, shape
        self.sample, self.area = sample, area
        self.ended = False
        self.t = 0.0
        self.frames = 0                     # pictures drawn (for the tests)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._place(target)
        self.colour = _colour(anchor, key)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(effects.duration(ms))
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutSine if shape in ("ring", "meet")
                                 else QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(effects.paced(self._step))
        self.anim.finished.connect(self.finish)
        for obj in {anchor, host}:
            obj.installEventFilter(self)
        if anchor is not host:
            anchor.destroyed.connect(self.finish)
        self._was = QRect()
        self.show()
        self.raise_()
        self.anim.start()

    def _place(self, target):
        room = MARGIN + (16 if self.shape == "frame" else 0)
        box = target.toAlignedRect().adjusted(-room, -room, room, room).intersected(self.host.rect())
        self.setGeometry(box)
        self.target = QRectF(target).translated(-box.x(), -box.y())
        self.path = octagon(self.target) if self.shape in ("ring", "meet") else None

    @property
    def running(self):
        return not self.ended and self.anim.state() == QVariantAnimation.State.Running

    def eventFilter(self, obj, event):
        if self.ended:
            return False
        kind = event.type()
        if kind in HIDE or (kind in MOVED and obj is self.host):
            self.finish()                     # the window hidden, moved or resized: over
        elif kind in MOVED:                   # the element moved or changed size (a count grew):
            try:                              # the effect follows it
                self._place(_target(self.anchor, self.host, self.key, self.area))
                self._was = self.rect()
                self.update()
            except RuntimeError:
                self.finish()
        return False

    def finish(self):
        if self.ended:
            return
        self.ended = True
        try:
            self.anim.stop()
            for obj in {self.anchor, self.host}:
                obj.removeEventFilter(self)
        except RuntimeError:
            pass
        self.hide()
        try:
            running = getattr(self.host, "_cyber_pulses", {})
            if running.get(self.key) is self:
                del running[self.key]
            if getattr(self.host, "_cyber_pulse", None) is self:
                self.host._cyber_pulse = None
        except RuntimeError:
            pass
        self.deleteLater()

    def _step(self, v):
        if self.ended:
            return
        if not effects.on(self.config) or (not self.sample and not selected(self.config, self.key)):
            self.finish()
            return
        self.t = float(v)
        now = self._dirty()
        self.update(QRegion(now.united(self._was)))
        self._was = now

    def _dirty(self):
        """Where the effect draws now: only there (and where it drew before) is painted again."""
        if self.shape != "sweep":
            return self.rect()
        r, band = self.target, 22
        if r.width() >= r.height() * 1.5 and self.key != "A":       # a bar: the line crosses it
            x = r.left() + r.width() * self.t
            return QRectF(x - band, r.top() - 2, band + 4, r.height() + 4).toAlignedRect()
        y = r.top() + r.height() * self.t
        return QRectF(r.left() - 2, y - band, r.width() + 4, band + 4).toAlignedRect()

    # --- drawing -------------------------------------------------------------------------------
    def _pen(self, alpha, width=PEN):
        c = QColor(self.colour)
        c.setAlphaF(max(0.0, min(1.0, alpha)))
        pen = QPen(c, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pen

    def _comet(self, p, head, back, strength):
        """A light on path at head (0..1 of its length), its trail going back to head - back."""
        steps = 12
        for i in range(steps):
            a, b = head - back * (i + 1) / steps, head - back * i / steps
            if b < 0 or a > 1:
                continue
            a, b = max(0.0, a), min(1.0, b)
            fade = (1 - i / steps) ** 1.6 * strength
            line = QLineF(self.path.pointAtPercent(a), self.path.pointAtPercent(b))
            p.setPen(self._pen(fade * 0.22, GLOW))
            p.drawLine(line)
            p.setPen(self._pen(fade))
            p.drawLine(line)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._pen(strength).color())
        p.drawEllipse(self.path.pointAtPercent(max(0.0, min(1.0, head))), 2.2, 2.2)

    def paintEvent(self, _event):
        self.frames += 1
        t, k = self.t, _envelope(self.t)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.shape == "ring":
            p.setPen(self._pen(0.22 * k))
            p.drawPath(self.path)
            self._comet(p, t * (1 + TAIL), TAIL, k)
        elif self.shape == "meet":
            half = min(1.0, t / 0.7) * 0.5
            p.setPen(self._pen(0.18 * k))
            p.drawPath(self.path)
            self._comet(p, half, TAIL / 2, k)
            # the other light runs the other way round: the path drawn backwards
            self.path = self.path.toReversed()
            self._comet(p, half, TAIL / 2, k)
            self.path = self.path.toReversed()
            if t > 0.7:                       # closed: the whole outline lights, then fades
                p.setPen(self._pen(0.9 * k * (1 - (t - 0.7) / 0.3) + 0.1 * k))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(self.path)
        elif self.shape == "sweep":
            self._sweep(p, t, k)
        elif self.shape in ("run", "spread"):
            r = self.target
            if self.shape == "run":
                a, b = QPointF(r.center().x(), r.top()), QPointF(r.center().x(), r.bottom())
                self._line(p, a, b, t, k)
            else:
                mid = QPointF(r.center().x(), r.bottom())
                self._line(p, mid, QPointF(r.left(), r.bottom()), t, k)
                self._line(p, mid, QPointF(r.right(), r.bottom()), t, k)
        elif self.shape == "frame":
            from .screenshot import corners
            reach = 14 * (1 - t)
            p.setOpacity(1.0 if t < 2 / 3 else max(0.0, (1.0 - t) * 3))
            corners(p, self.target.adjusted(-4 - reach, -4 - reach, 4 + reach, 4 + reach), self.colour,
                    arm=14, width=2.0)
        p.end()

    def _line(self, p, a, b, t, k):
        line = QLineF(a, b)
        head = t * (1 + TAIL)
        steps = 10
        for i in range(steps):
            s0, s1 = head - TAIL * (i + 1) / steps, head - TAIL * i / steps
            if s1 < 0 or s0 > 1:
                continue
            seg = QLineF(line.pointAt(max(0.0, s0)), line.pointAt(min(1.0, s1)))
            fade = (1 - i / steps) ** 1.6 * k
            p.setPen(self._pen(fade * 0.22, GLOW))
            p.drawLine(seg)
            p.setPen(self._pen(fade))
            p.drawLine(seg)

    def _sweep(self, p, t, k):
        r, band = self.target, 22
        across = r.width() >= r.height() * 1.5 and self.key != "A"
        soft, clear = QColor(self.colour), QColor(self.colour)
        soft.setAlphaF(0.30 * k)
        clear.setAlphaF(0.0)
        if across:                            # a line crossing a bar from its start to its end
            x = r.left() + r.width() * t
            trail = QRectF(max(r.left(), x - band), r.top() + 1, min(band, x - r.left()), r.height() - 2)
            grad = QLinearGradient(x, 0, x - band, 0)
            a, b = QPointF(x, r.top() + 1), QPointF(x, r.bottom() - 1)
        else:                                 # a line going down the page
            y = r.top() + r.height() * t
            trail = QRectF(r.left() + 1, max(r.top(), y - band), r.width() - 2, min(band, y - r.top()))
            grad = QLinearGradient(0, y, 0, y - band)
            a, b = QPointF(r.left() + 1, y), QPointF(r.right() - 1, y)
        grad.setColorAt(0, soft)
        grad.setColorAt(1, clear)
        if trail.width() > 0 and trail.height() > 0:
            p.fillRect(trail, grad)
        p.setPen(self._pen(0.25 * k, GLOW))
        p.drawLine(a, b)
        p.setPen(self._pen(k, PEN))
        p.drawLine(a, b)


def _target(anchor, host, key, area):
    """The element's rectangle in the window's pixels."""
    rect = QRect(area) if area is not None else anchor.rect()
    top_left = anchor.mapTo(host, rect.topLeft())
    r = QRectF(top_left.x(), top_left.y(), rect.width(), rect.height())
    if EFFECTS[key][1] in ("ring", "meet"):
        r = r.adjusted(-2, -2, 2, 2)          # round the element, not over its edge
    return r


def play(anchor, config, key, *, area=None, sample=False):
    """Play effect key on anchor (or on area, a rectangle in anchor's pixels). sample: a preview,
    whatever its own switch. False when it is not played."""
    if key not in EFFECTS or EFFECTS[key][1] == "page":
        return False
    try:
        if anchor is None or not anchor.isVisible() or anchor.window().isMinimized():
            return False
    except RuntimeError:
        return False
    if not (effects.on(config) if sample else enabled(config, key)):
        return False
    host = anchor.window()
    _name, shape, ms = EFFECTS[key]
    target = _target(anchor, host, key, area)
    if (target.width() < 4 and shape != "run") or target.height() < 4 or not QRectF(host.rect()).intersects(target):
        return False
    cancel(host, key)                         # one movement in each place: the same effect starts over
    pulse = Pulse(anchor, config, key, shape, target, ms, sample, area)
    _keep(host, pulse)
    return True


def _keep(host, pulse):
    if not hasattr(host, "_cyber_pulses"):
        host._cyber_pulses = {}
    host._cyber_pulses[pulse.key] = pulse
    host._cyber_pulse = pulse                 # the last one played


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


def page_view(win):
    """The page in view of a browser window (A: the line wipes the page)."""
    try:
        return win.current_view()
    except (AttributeError, RuntimeError):
        return None


def tab_restored(win, index):
    if not enabled(win.app.config, "K"):
        return
    if win.vtabs.isVisible():
        item = win.vtabs.item(index)
        if item is not None:
            play(win.vtabs.viewport(), win.app.config, "K", area=win.vtabs.visualItemRect(item).adjusted(2, 1, -2, -1))
    elif win.tabbar.isVisible():
        play(win.tabbar, win.app.config, "K", area=win.tabbar.tabRect(index).adjusted(2, 2, -2, -1))


def cancel(window, keys=IDS):
    """Stop the effects keys still running in window."""
    for key, pulse in list(getattr(window, "_cyber_pulses", {}).items()):
        if key in keys:
            try:
                pulse.finish()
            except RuntimeError:
                window._cyber_pulses.pop(key, None)
    last = getattr(window, "_cyber_pulse", None)
    if last is not None and getattr(last, "ended", True):
        window._cyber_pulse = None


def newtab_network(view, config):
    """H: on a new tab, a light runs round its search field (found in I.K.E.'s own page)."""
    if not eligible(view, config, "H") or view.url().toString() != "ike:newtab":
        return

    def found(box):
        try:
            if not box or not view.isVisible():
                return
            z = view.zoomFactor()
            x, y, w, h = (round(float(n) * z) for n in box)
            play(view, config, "H", area=QRect(x, y, w, h))
        except (RuntimeError, TypeError, ValueError):
            pass
    view.page().runJavaScript(
        "(function(){var e=document.querySelector('.search,form,input[type=search],input');"
        "if(!e)return null;var r=e.getBoundingClientRect();"
        "return r.width>0&&r.bottom>0&&r.top<innerHeight?[r.left,r.top,r.width,r.height]:null})()", found)


def stop_internal(win):
    for view in {win.current_view(), win.stack.currentWidget(), win.split}:
        if view is not None and view.url().toString() in ("ike:newtab", "ike:kontrol"):
            view.page().runJavaScript("dispatchEvent(new Event('ike-cyber-stop'))")


# --- the window of the eighteen switches ------------------------------------------------------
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
        if self.kind == "bar":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(pal.color(QPalette.ColorRole.Mid))
            p.drawRoundedRect(r, 2, 2)
            p.setBrush(pal.color(QPalette.ColorRole.Highlight))
            p.drawRoundedRect(QRectF(r.x(), r.y(), r.width() * 0.7, r.height()), 2, 2)
        elif self.kind == "page":
            p.setPen(QPen(line, 1))
            p.setBrush(pal.color(QPalette.ColorRole.Base))
            p.drawRect(r)
            for i in range(4):
                y = r.top() + 12 + i * 14
                p.drawLine(QPointF(r.left() + 10, y), QPointF(r.right() - 30 - 20 * (i % 2), y))
        elif self.kind == "split":
            p.setPen(QPen(line, 1))
            p.setBrush(pal.color(QPalette.ColorRole.Base))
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
            p.setPen(QPen(line, 1))
            p.setBrush(pal.color(QPalette.ColorRole.Button))
            p.drawPath(octagon(r, 5))
        p.end()


def _mock_for(key):
    """(kind, geometry in the 270 x 110 stage, the part played on, if not the whole mock)."""
    if key == "A":
        return "page", QRect(20, 8, 230, 94), None
    if key in "CE":
        return "page", QRect(20, 36, 230, 34), None
    if key == "I":
        return "bar", QRect(35, 50, 200, 8), QRect(0, 0, 140, 8)
    if key == "D":
        return "page", QRect(20, 30, 230, 40), None
    if key == "P":
        return "split", QRect(40, 10, 190, 90), QRect(92, 0, 6, 90)
    if key == "G":
        return "code", QRect(100, 20, 70, 70), None
    if key == "H":
        return "button", QRect(35, 40, 200, 30), None
    if key == "N":
        return "button", QRect(110, 43, 50, 24), None
    return "button", QRect(87, 38, 96, 34), None


class TrialOptions(QDialog):
    def __init__(self, parent, config, selected):
        super().__init__(parent)
        self.setWindowTitle("I.K.E. Cyber Effects")
        self.config = config
        self.boxes = {}
        outer = QVBoxLayout(self)
        self.stage = QWidget(self)
        self.stage.setFixedSize(270, 110)
        self.mock = None
        outer.addWidget(self.stage, alignment=Qt.AlignmentFlag.AlignHCenter)
        grid = QGridLayout()
        outer.addLayout(grid)
        for i, key in enumerate(IDS):
            box = Switch(f"CE-{key} · {EFFECTS[key][0]}", self)
            box.setChecked(bool(selected.get(key, config.get("cyber_" + key, False))))
            self.boxes[key] = box
            button = QPushButton(T("Preview"), self)
            button.clicked.connect(lambda _=False, k=key: self.preview(k))
            row, col = divmod(i, 2)
            grid.addWidget(box, row, col * 2)
            grid.addWidget(button, row, col * 2 + 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        enable_all = buttons.addButton(T("Select all"), QDialogButtonBox.ButtonRole.ActionRole)
        disable_all = buttons.addButton(T("None"), QDialogButtonBox.ButtonRole.ActionRole)
        enable_all.clicked.connect(lambda: self.set_all(True))
        disable_all.clicked.connect(lambda: self.set_all(False))
        outer.addWidget(buttons)

    def preview(self, key):
        cancel(self)                          # one preview at a time
        if self.mock is not None:
            self.mock.hide()
            self.mock.deleteLater()
        kind, geometry, part = _mock_for(key)
        self.mock = _Mock(self.stage, kind)
        self.mock.setGeometry(geometry)
        self.mock.show()
        if EFFECTS[key][1] == "page":         # N and R live in I.K.E.'s pages: shown here as a ring
            return play_as(self.mock, self.config, key, "ring", part)
        cancel(self)
        return play(self.mock, self.config, key, area=part, sample=True)

    def set_all(self, checked):
        for switch in self.boxes.values():
            switch.setChecked(checked)

    def choices(self):
        return {key: box.isChecked() for key, box in self.boxes.items()}


def play_as(anchor, config, key, shape, area=None):
    """A preview of N or R (effects of I.K.E.'s pages) as a ring on a stand-in."""
    if anchor is None or not anchor.isVisible() or not effects.on(config):
        return False
    host = anchor.window()
    cancel(host)
    rect = QRect(area) if area is not None else anchor.rect()
    tl = anchor.mapTo(host, rect.topLeft())
    target = QRectF(tl.x(), tl.y(), rect.width(), rect.height()).adjusted(-2, -2, 2, 2)
    _keep(host, Pulse(anchor, config, key, shape, target, EFFECTS[key][2], sample=True))
    return True

