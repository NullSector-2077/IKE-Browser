"""Opt-in effects for the experimental Cyber Effects branch."""

import gzip
import json
import re
import time
from math import pi, sin

from PyQt6.QtCore import QByteArray, QEvent, QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPalette, QPen, QRegion
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from . import effects
from .config import RES_DIR
from .i18n import T
from .uistyle import Switch

IDS = "ABCDEFGHIJKLMNOPQR"
HIDE = (QEvent.Type.Hide, QEvent.Type.Close, QEvent.Type.Resize, QEvent.Type.Move,
        QEvent.Type.WindowStateChange)


ARTWORK_FILE = RES_DIR / "cyber-trial.dat"


def _asset_index(source):
    index_size = int.from_bytes(source.read(4), "big")
    return json.loads(source.read(index_size))


def catalog():
    with ARTWORK_FILE.open("rb") as source:
        return _asset_index(source)


def artwork(key):
    with ARTWORK_FILE.open("rb") as source:
        name, duration, offset, size = _asset_index(source)[key]
        source.seek(offset, 1)
        return name, duration, json.loads(gzip.decompress(source.read(size)))


def selected(config, key):
    return bool(config and config.get("cyber_" + key, False))


def enabled(config, key):
    return selected(config, key) and effects.on(config)


def eligible(anchor, config, key):
    return (enabled(config, key) and anchor is not None and anchor.isVisible()
            and not anchor.window().isMinimized())


def _colour(anchor, key):
    if key == "D":
        return QColor("#dbacf4" if anchor.palette().window().color().lightnessF() < .5 else "#8e44ad")
    return anchor.palette().color(QPalette.ColorRole.Highlight)


class Pulse(QWidget):
    """Finite, clipped, mouse-transparent overlay owned by its anchor's window."""

    def __init__(self, anchor, config, key, box, duration, frames, sample=False, language="", exclude=None):
        host = anchor.window()
        super().__init__(host)
        self.anchor, self.host, self.config, self.key = anchor, host, config, key
        self.sample, self.language = sample, language
        self.ended = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setGeometry(box)
        if exclude is not None:
            exclusion = exclude.translated(anchor.mapTo(host, QPoint()) - box.topLeft())
            self.setMask(QRegion(self.rect()).subtracted(QRegion(exclusion)))
        self.frames = frames
        self.duration = effects.duration(duration)
        self.colour = _colour(anchor, key)
        self.renderer = QSvgRenderer(self)
        self.frame = -1
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(56 if key == "H" else 34)
        self.timer.timeout.connect(self.step)
        for obj in {anchor, host}:
            obj.installEventFilter(self)
        if anchor is not host:
            anchor.destroyed.connect(self.finish)
        self.start = time.monotonic()
        self.step()
        if not self.ended:
            self.show()
            self.raise_()
            self.timer.start()

    def eventFilter(self, obj, event):
        if event.type() in HIDE:
            self.finish()
        return False

    def finish(self):
        if self.ended:
            return
        self.ended = True
        self.timer.stop()
        self.frames = ()
        self.hide()
        if getattr(self.host, "_cyber_pulse", None) is self:
            self.host._cyber_pulse = None
        self.deleteLater()

    def step(self):
        if not self.anchor.isVisible() or self.host.isMinimized() or not effects.on(self.config):
            self.finish()
            return
        if not self.sample and not enabled(self.config, self.key):
            self.finish()
            return
        progress = (time.monotonic() - self.start) * 1000 / self.duration
        if progress >= 1:
            self.finish()
            return
        if not self.sample and self.key in "HIJ":
            self.progress = progress
            self.update()
            return
        index = min(len(self.frames) - 1, int(progress * len(self.frames)))
        if index != self.frame:
            self.frame = index
            svg = self.frames[index].replace("#65c2ef", self.colour.name())
            if self.key == "E" and self.language:
                letters = dict(zip("IT", self.language))
                svg = re.sub(r">([IT])</text>", lambda match: f">{letters[match[1]]}</text>", svg)
            self.renderer.load(QByteArray(svg.encode()))
            self.update()

    def paintEvent(self, _event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self.sample or self.key not in "HIJ":
                self.renderer.render(painter, QRectF(self.rect()))
                return
            t = self.progress
            color = QColor(self.colour)
            color.setAlphaF(sin(pi * t))
            painter.setPen(QPen(color, 2, cap=Qt.PenCapStyle.RoundCap))
            width, height = self.width(), self.height()
            x = 4 + max(0, width - 18) * t
            middle = height / 2
            if self.key == "I":
                color = self.palette().color(QPalette.ColorRole.HighlightedText)
                color.setAlphaF(sin(pi * t))
                painter.setPen(QPen(color, 2, cap=Qt.PenCapStyle.RoundCap))
                painter.drawLine(QPointF(x, middle), QPointF(x + 12, middle))
            elif self.key == "J":
                points = [QPointF(x + dx, middle + dy) for dx, dy in
                          ((0, 0), (3, 0), (5, -2), (7, 2), (9, 0), (12, 0))]
                for a, b in zip(points, points[1:]):
                    painter.drawLine(a, b)
            else:
                x = 8 + (width - 16) * t
                y = middle - height * .32 * sin(pi * t)
                painter.drawLine(QPointF(x - 9, y + 2), QPointF(x, y))
                painter.setBrush(color)
                painter.drawEllipse(QPointF(x, y), 2.3, 2.3)


def play(anchor, config, key, *, state=0, area=None, sample=False, language="", exclude=None):
    if anchor is None or not anchor.isVisible() or anchor.window().isMinimized():
        return False
    if not (effects.on(config) if sample else enabled(config, key)):
        return False
    host = anchor.window()
    area = QRect(area if area is not None else anchor.rect())
    width = min(area.width(), 320 if key == "G" else 240 if sample else 148)
    height = min(area.height(), 108 if sample or key == "G" else 56)
    center = anchor.mapTo(host, area.center())
    box = QRect(center.x() - width // 2, center.y() - height // 2, width, height).intersected(host.rect())
    if width <= 0 or height <= 0 or box.isEmpty():
        return False
    if key in "HIJ" and not sample:
        duration, frames = {"H": 1250, "I": 300, "J": 180}[key], ()
    else:
        try:
            _, duration, variants = artwork(key)
            frames = variants[state]
        except (OSError, EOFError, ValueError):
            return False
    previous = getattr(host, "_cyber_pulse", None)
    if previous is not None:
        previous.finish()
    token = language[:2].upper() if re.fullmatch(r"[a-zA-Z]{2}(?:[-_].*)?", language) else ""
    pulse = Pulse(anchor, config, key, box, duration, frames, sample, token, exclude)
    if pulse.ended:
        return False
    host._cyber_pulse = pulse
    return True


def tab_restored(win, index):
    if not enabled(win.app.config, "K"):
        return
    if win.vtabs.isVisible():
        item = win.vtabs.item(index)
        if item is not None:
            play(win.vtabs.viewport(), win.app.config, "K", area=win.vtabs.visualItemRect(item))
    elif win.tabbar.isVisible():
        play(win.tabbar, win.app.config, "K", area=win.tabbar.tabRect(index))


def cancel(window, keys=IDS):
    pulse = getattr(window, "_cyber_pulse", None)
    if pulse is not None and pulse.key in keys:
        pulse.finish()


class TrialOptions(QDialog):
    def __init__(self, parent, config, selected):
        super().__init__(parent)
        self.setWindowTitle(T("Experimental Cyber Effects"))
        self.config = config
        self.boxes = {}
        outer = QVBoxLayout(self)
        outer.addWidget(QLabel(T("Choose effects for this trial. Preview uses example data."), self))
        self.stage = QLabel(self)
        self.stage.setFixedSize(270, 110)
        self.stage.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.stage, alignment=Qt.AlignmentFlag.AlignHCenter)
        grid = QGridLayout()
        outer.addLayout(grid)
        entries = catalog()
        for i, key in enumerate(IDS):
            name = entries[key][0]
            box = Switch(f"CE-{key} · {name}", self)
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
        enable_all = buttons.addButton(T("Enable all"), QDialogButtonBox.ButtonRole.ActionRole)
        disable_all = buttons.addButton(T("Disable all"), QDialogButtonBox.ButtonRole.ActionRole)
        enable_all.clicked.connect(lambda: self.set_all(True))
        disable_all.clicked.connect(lambda: self.set_all(False))
        outer.addWidget(buttons)

    def preview(self, key):
        from PyQt6.QtGui import QPixmap
        if key == "G":
            self.stage.setPixmap(QPixmap(str(RES_DIR / "cyber-trial-qr.png")).scaledToHeight(76))
        else:
            self.stage.clear()
        quiet = QRect(97, 17, 76, 76) if key == "G" else None
        play(self.stage, self.config, key, sample=True, exclude=quiet)

    def set_all(self, checked):
        for switch in self.boxes.values():
            switch.setChecked(checked)

    def choices(self):
        return {key: box.isChecked() for key, box in self.boxes.items()}


def newtab_network(view, config):
    from . import newtabbg
    if not eligible(view, config, "H") or not newtabbg.is_default(config) or view.zoomFactor() != 1:
        return
    if config.get("newtab_bg_fit") not in (None, "fill"):
        return
    # Anchor the bounded drawing around the North Atlantic arc of the shipped picture.
    zoom = max(view.width() / 640, view.height() / 360)
    x = round(view.width() / 2 + (202 - 320) * zoom)
    y = round(view.height() / 2 + (105 - 180) * zoom)
    area = QRect(x - 74, y - 28, 148, 56).intersected(view.rect())
    play(view, config, "H", area=area)


def stop_internal(win):
    for view in {win.current_view(), win.stack.currentWidget(), win.split}:
        if view is not None and view.url().toString() in ("ike:newtab", "ike:kontrol"):
            view.page().runJavaScript("dispatchEvent(new Event('ike-cyber-stop'))")
