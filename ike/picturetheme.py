"""The editor of an interface theme made from a picture (Settings, Appearance, "From a picture…").

1.1.48 (the owner's choice of the mockup): the user picks a picture and chooses which bars show it,
one picture across the bars or repeated, which band of it the bars show and how strong the veil that
keeps the text readable is; the accent is a click on one of five colours taken from the picture, the
text colour is chosen by itself (at least 4.5:1 on the picture under the veil: the veil cannot be made
weaker than that), menus and windows take the picture's shade. A preview shows the three bars as
I.K.E. paints them (themeart.py). On saving, I.K.E. keeps its own copy of the picture
(themeart.store_picture) and the theme is saved with the user's others (dialogs.store_user_theme).
"""

import math
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPalette, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import themeart
from .effects import blend
from .i18n import T
from .uistyle import contrast, screen_area

WORK_SIDE = 1600         # px: the picture as the editor works on it (I.K.E.'s copy is larger)
PREVIEW_WIDTH = 1280     # px: the window the preview shows, scaled down
PREVIEW_BARS = (("toolbar", 40), ("bookmarks", 28), ("tabs", 36))


class PictureView(QWidget):
    """The picture, with a frame round the band the bars show; a click or a drag moves the band."""

    moved = pyqtSignal(float)
    released = pyqtSignal()

    def __init__(self, parent):
        super().__init__(parent)
        self.image, self.pos, self.share = None, 0.5, 1.0     # share: the band's part of the height
        self.setMinimumSize(380, 180)
        self.setCursor(Qt.CursorShape.SizeVerCursor)

    def _fitted(self):
        iw, ih = self.image.width(), self.image.height()
        k = min(self.width() / iw, self.height() / ih)
        return QRectF((self.width() - iw * k) / 2, (self.height() - ih * k) / 2, iw * k, ih * k)

    def band_rect(self):
        r = self._fitted()
        h = r.height() * self.share
        return QRectF(r.left(), r.top() + self.pos * (r.height() - h), r.width(), h)

    def paintEvent(self, _event):
        p = QPainter(self)
        if self.image is None:
            p.fillRect(self.rect(), self.palette().color(self.backgroundRole()).darker(110))
            p.end()
            return
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(self._fitted(), self.image)
        band = self.band_rect()
        shade = QColor(0, 0, 0, 110)
        p.fillRect(QRectF(band.left(), self._fitted().top(), band.width(), band.top() - self._fitted().top()), shade)
        p.fillRect(QRectF(band.bottomLeft(), self._fitted().bottomRight()), shade)
        p.setPen(QPen(QColor("white"), 2))
        p.drawRect(band.adjusted(1, 1, -1, -1))

    def _move_to(self, y):
        if self.image is None or self.share >= 1.0:
            return
        r = self._fitted()
        h = r.height() * self.share
        self.pos = max(0.0, min(1.0, (y - r.top() - h / 2) / max(1.0, r.height() - h)))
        self.update()
        self.moved.emit(self.pos)

    def mousePressEvent(self, event):
        self._move_to(event.position().y())

    def mouseMoveEvent(self, event):
        self._move_to(event.position().y())

    def mouseReleaseEvent(self, _event):
        self.released.emit()


class Preview(QWidget):
    """The three bars of a window as the theme paints them, scaled down."""

    def __init__(self, parent, editor):
        super().__init__(parent)
        self.editor = editor
        self.setMinimumSize(420, round(420 * sum(h for _b, h in PREVIEW_BARS) / PREVIEW_WIDTH))

    def paintEvent(self, _event):
        theme = self.editor.theme()
        if theme is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = min(self.width() / PREVIEW_WIDTH, self.height() / sum(h for _b, h in PREVIEW_BARS))
        p.scale(k, k)
        y = 0
        for bar, h in PREVIEW_BARS:
            p.save()
            p.translate(0, y)
            p.fillRect(QRectF(0, 0, PREVIEW_WIDTH, h), QColor(theme["tabs" if bar == "tabs" else "toolbar"]))
            if bar in theme["image_bars"]:
                themeart.paint_art(p, theme, bar, PREVIEW_WIDTH, h, 1.0, (0, y), self.editor.room, self.editor.image)
            _mock(p, theme, bar, h)
            p.restore()
            y += h
        p.end()


def _mock(p, theme, bar, h):
    """Stand-ins for what each bar holds: buttons, the address field, bookmarks, tabs."""
    from . import polish, themes
    text, accent = QColor(theme["text"]), QColor(theme["accent"])
    dim = QColor(text)
    dim.setAlphaF(0.75)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(dim)
    if bar == "toolbar":
        for i in range(4):
            p.drawEllipse(QPointF(22 + 34 * i, h / 2), 6, 6)
        field = QRectF(320, 6, 640, h - 12)
        p.setBrush(themes.palette(theme, window=theme["toolbar"]).color(QPalette.ColorRole.Base))
        p.setPen(QPen(dim, 1))
        p.drawPath(polish.chamfer_path(field, 8))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawPath(themeart.octagon(field.right() - 18, h / 2, 9))
    elif bar == "bookmarks":
        for i in range(6):
            p.drawRoundedRect(QRectF(14 + 110 * i, h / 2 - 3, 70, 6), 3, 3)
    else:
        for i in range(3):
            r = QRectF(50 + 240 * i, 4, 230, h - 4)
            if i == 1:                                   # the current tab, its mark in the accent
                lift = QColor("white")
                lift.setAlphaF(0.12)
                p.fillRect(r, lift)
                p.fillRect(QRectF(r.left(), r.top(), r.width(), 3), accent)
            p.setBrush(dim)
            p.drawRoundedRect(QRectF(r.left() + 16, r.center().y() - 3, 120, 6), 3, 3)


class PictureThemeEditor(QDialog):
    """A theme of the user's own made from a picture: name the theme to edit, or "" for a new one."""

    def __init__(self, app, name="", parent=None):
        super().__init__(parent)
        self.app, self.cfg, self.old = app, app.config, name
        self.image = self.source = self.found = self.accent = self.chosen = None
        self.least = 0                  # the weakest veil the text can be read through, in %
        self.stored = ""
        screen = self.screen()
        self.room = max(PREVIEW_WIDTH, screen.geometry().width() if screen is not None else 0)
        self.setWindowTitle(T("A theme of your own made from a picture"))
        lay = QVBoxLayout(self)
        self.view = PictureView(self)          # the picture across the whole dialog, the parts under it
        self.view.moved.connect(self._moved)
        self.view.released.connect(self._suggest)
        lay.addWidget(self.view, 1)
        cols = QHBoxLayout()
        cols.addLayout(self._picture_side(), 1)
        cols.addSpacing(16)
        cols.addLayout(self._colour_side(), 1)
        lay.addLayout(cols)
        lay.addLayout(self._footer())
        self._open((self.cfg["ui_themes"] or {}).get(name) if name else None)

    # --- the dialog's parts ------------------------------------------------------------------------
    def _picture_side(self):
        side = QVBoxLayout()
        row = QHBoxLayout()
        choose = QPushButton(T("Choose a picture…"))
        choose.clicked.connect(self._choose)
        self.file_label = QLabel()
        row.addWidget(choose)
        row.addWidget(self.file_label, 1)
        side.addLayout(row)
        grid = QGridLayout()
        grid.addWidget(QLabel(T("Shown on")), 0, 0)
        self.bars = {}
        for i, (bar, label) in enumerate((("toolbar", "Toolbar"), ("bookmarks", "Bookmarks bar"), ("tabs", "Tabs"))):
            box = self.bars[bar] = QCheckBox(T(label))
            box.setChecked(True)
            box.toggled.connect(self._update)
            grid.addWidget(box, 0, 1 + i)
        self.span, self.tile = QRadioButton(T("One picture across the bars")), QRadioButton(T("Repeated"))
        self.span.setChecked(True)
        self.span.toggled.connect(self._suggest)
        grid.addWidget(self.span, 1, 1, 1, 2)
        grid.addWidget(self.tile, 1, 3)
        self.pos = self._slider(grid, 2, T("Position"), 100, lambda v: self._moved(v / 100))
        self.pos.sliderReleased.connect(self._suggest)
        self.veil = self._slider(grid, 3, T("Veil for reading"), round(themeart.VEIL_MOST * 100), self._veil_moved)
        self.readable = QLabel()
        grid.addWidget(self.readable, 4, 1, 1, 3)
        side.addLayout(grid)
        side.addStretch(1)
        return side

    def _slider(self, grid, row, label, top, changed):
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, top)
        value = QLabel("0 %")
        slider.valueChanged.connect(lambda v: (value.setText("%d %%" % v), changed(v)))
        grid.addWidget(QLabel(label), row, 0)
        grid.addWidget(slider, row, 1, 1, 3)
        grid.addWidget(value, row, 4)
        return slider

    def _colour_side(self):
        side = QVBoxLayout()
        side.addWidget(QLabel(T("Colours suggested by the picture")))
        row = QHBoxLayout()
        self.swatches = []
        for i in range(5):
            b = QPushButton()
            b.setMinimumSize(64, 40)
            b.clicked.connect(lambda _c=False, n=i: self._pick_accent(n))
            self.swatches.append(b)
            row.addWidget(b)
        side.addLayout(row)
        hint = QLabel(T("A click chooses the accent."))
        hint.setWordWrap(True)
        side.addWidget(hint)
        self.colours = QLabel()
        self.colours.setTextFormat(Qt.TextFormat.RichText)
        side.addWidget(self.colours)
        side.addWidget(QLabel(T("Preview")))
        self.preview = Preview(self, self)
        side.addWidget(self.preview)
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel(T("Name")))
        self.name = QLineEdit(self.old)
        self.name.setMaxLength(60)
        name_row.addWidget(self.name, 1)
        side.addLayout(name_row)
        side.addStretch(1)
        return side

    def _footer(self):
        row = QHBoxLayout()
        note = QLabel(T("I.K.E. keeps its own copy of the picture, without the file's other data: "
                        "the theme stays if the original is moved."))
        note.setWordWrap(True)
        row.addWidget(note, 1)
        box = QDialogButtonBox()
        self.save_btn = box.addButton(T("Save theme"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.save_btn.clicked.connect(self._save)
        if self.old:
            box.addButton(T("Delete"), QDialogButtonBox.ButtonRole.DestructiveRole).clicked.connect(self._delete)
        box.addButton(QDialogButtonBox.StandardButton.Cancel)
        box.rejected.connect(self.reject)
        row.addWidget(box)
        return row

    # --- the picture and its colours -----------------------------------------------------------------
    def _open(self, theme):
        """Start from a saved theme (or from nothing)."""
        if not isinstance(theme, dict) or not theme.get("image"):
            self._update()
            return
        s = themeart.picture_settings(theme)
        for bar, box in self.bars.items():
            box.setChecked(bar in s["bars"])
        self.tile.setChecked(s["mode"] == "tile")
        self.pos.setValue(round(s["pos"] * 100))
        image = themeart.stored_image(s["name"])
        if image is None:
            self._update()
            return
        self.stored = s["name"]
        self._take(image)
        self.veil.setValue(max(self.least, round(s["alpha"] * 100)))
        self.accent = QColor(theme["accent"])
        self._update()

    def _choose(self):
        from . import newtabbg
        path, _f = QFileDialog.getOpenFileName(self, T("Choose a picture…"), str(Path.home()),
                                               "%s (%s)" % (T("Pictures"), newtabbg.filters()))
        if not path:
            return
        image, problem = newtabbg.load_scaled(path, WORK_SIDE)
        if problem:
            self.file_label.setText(T(problem))
            return
        self.source, self.stored, self.accent = path, "", None
        self._take(image, Path(path).name)

    def _take(self, image, label=""):
        if max(image.width(), image.height()) > WORK_SIDE:
            image = image.scaled(WORK_SIDE, WORK_SIDE, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        self.image = image
        self.view.image = image
        size = "%d × %d" % (image.width(), image.height())
        self.file_label.setText("%s · %s" % (label, size) if label else size)
        self._grow_view()
        self._suggest()

    def _grow_view(self):
        """The picture as wide as the dialog, where the screen has room for its height (up to 40 %)."""
        tall = self.view.width() * self.image.height() / max(1, self.image.width())
        self.view.setMinimumHeight(max(180, round(min(tall, screen_area(self).height() * 0.4))))

    def _mode(self):
        return "tile" if self.tile.isChecked() else "span"

    def _moved(self, pos):
        if round(pos * 100) != self.pos.value():
            self.pos.setValue(round(pos * 100))
        self.view.pos = pos
        self.view.update()
        if not self.pos.isSliderDown() and not self.view.underMouse():
            self._suggest()

    def _suggest(self, *_):
        """The colours of the band the bars show; the veil at least as strong as reading needs."""
        if self.image is None:
            return
        part = themeart.band(self.image, self.pos.value() / 100, self._mode(), self.room)
        self.view.share = part.height() / self.image.height()
        self.found = themeart.suggest(part)
        self.least = math.ceil(self.found["alpha"] * 100)
        self.veil.setValue(max(self.least, self.veil.value()))
        self.accent = self.chosen = None
        self._update()

    def _veil_moved(self, value):
        """The veil never weaker than reading needs: the handle stops there, on the whole 0 % scale (a
        scale that began there showed 40 % with the handle at its left end)."""
        if value < self.least:
            self.veil.setValue(self.least)
            return
        self._update()

    def _pick_accent(self, i):
        if self.found is None or i >= len(self.found["swatches"]):
            return
        self.chosen = i
        self.accent = themeart.accent_for(self.found["swatches"][i][0], self._bar(), self.found["dark"])
        self._update()

    def _bar(self):
        return blend(self.found["average"], self.found["veil"], self.veil.value() / 100)

    def theme(self):
        """The theme as chosen now, or None before a picture is chosen."""
        if self.found is None:
            return None
        accent = self.accent or themeart.accent_for(self.found["accent"], self._bar(), self.found["dark"])
        theme = themeart.theme_colours(self.found, self.found["veil"], self.veil.value() / 100, accent)
        theme.update({"font_family": "", "font_size": 0, "image": self.stored,
                      "image_bars": [b for b, box in self.bars.items() if box.isChecked()],
                      "image_mode": self._mode(), "image_pos": self.pos.value() / 100,
                      "veil": self.found["veil"].name(), "veil_alpha": self.veil.value() / 100})
        return theme

    def _update(self, *_):
        theme = self.theme()
        self.save_btn.setEnabled(theme is not None)
        self.view.update()
        self.preview.update()
        if theme is None:
            self.readable.setText("")
            return
        for i, (b, (colour, share)) in enumerate(zip(self.swatches, self.found["swatches"])):
            b.setText("%d %%" % round(share * 100))
            fg = "#000000" if colour.lightnessF() > 0.55 else "#ffffff"
            b.setStyleSheet("QPushButton { background:%s; color:%s; border-radius:5px; padding:4px; border:%s; }"
                            % (colour.name(), fg, "3px solid %s" % fg if i == self.chosen else "none"))
        alpha = self.veil.value() / 100
        seen = min(contrast(QColor(theme["text"]), blend(c, self.found["veil"], alpha))
                   for c in (self.found["worst"], self.found["average"]))
        self.readable.setText(T("Text contrast: %s:1") % ("%.1f" % seen))
        self.colours.setText("  ".join('<span style="background:%s">&nbsp;&nbsp;&nbsp;&nbsp;</span> %s'
                                       % (theme[k], T(label)) for k, label in
                                       (("accent", "Accent"), ("text", "Text"), ("background", "Background"))))

    # --- saving -------------------------------------------------------------------------------------------
    def _save(self):
        from .dialogs import store_user_theme
        theme = self.theme()
        if theme is None:
            return
        if self.source:
            self.stored, problem = themeart.store_picture(self.source)
            if problem:
                QMessageBox.warning(self, self.windowTitle(), T(problem))
                return
            self.source = None
            theme["image"] = self.stored
        if store_user_theme(self, self.cfg, self.name.text(), self.old, theme):
            self.accept()
        else:
            themeart.forget_unused(self.cfg)          # the copy made for a theme that was not saved

    def _delete(self):
        from .dialogs import delete_user_theme
        if delete_user_theme(self, self.cfg, self.old):
            self.accept()
