"""The browser window's small parts and the helpers its pieces share: the find bar, the navigation bar,
the bookmarks bar, the toolbar's icons and the history's day names (moved from window.py, 1.2.1)."""

import re
import time
from math import ceil

from PyQt6.QtCore import QEvent, QPointF, QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QGuiApplication, QIcon, QPainter, QPixmap, QRegion
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QMenu, QSizePolicy, QStyle, QToolBar, QToolButton, QWidget

from . import effects, polish, themeart
from .i18n import T
from .uistyle import Switch


def _t(text):
    """Marks a text for the language packs (tools/check-lang.py); T() translates it when shown."""
    return text


# Qt emits ThemeChange (210) even in PyQt builds that omit its enum name.
THEME_CHANGE = QEvent.Type(210)


NEWTAB = "ike:newtab"


def icon(name, fallback=None):
    from .icons import themed
    return themed(name, fallback)


def plain_icon(name, fallback=None):
    """The one-colour icon (the bars at the top: the tabs, the address bar)."""
    from .icons import plain, themed
    with plain():
        return themed(name, fallback)


def _now():
    """The clock History's days are counted from (a test sets its own)."""
    return time.time()


def history_day(last, now):
    """The group of a page of History by the day it was seen (last, seconds):
    "today", "yesterday", "week" (two to six days ago) or "earlier"."""
    import datetime
    try:
        seen = datetime.date.fromtimestamp(int(last or 0))
        days = (datetime.date.fromtimestamp(now) - seen).days
    except (OverflowError, OSError, ValueError):
        return "earlier"
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    return "week" if days < 7 else "earlier"


def history_day_name(day):
    """The name of a group of History's pages, as its section shows it."""
    return {"today": T("Today"), "yesterday": T("Yesterday"), "week": T("This week")}.get(day) or T("Earlier")


def site_name(url):
    """A page's site as History shows it: its host, without "www."."""
    from urllib.parse import urlsplit
    try:
        host = (urlsplit(url or "").hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") and host.count(".") > 1 else host


def plain_title(text):
    """A menu's name without its keyboard accelerator: "&File" -> "File",
    "ファイル(&F)" -> "ファイル" (1.1.24: the ☰ menu's copies of the menu bar's)."""
    text = re.sub(r"\s*\(&[^&)]\)\s*$", "", text or "")
    return re.sub(r"&(.)", r"\1", text)


class FindBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.win = window
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 4, 8, 4)
        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText(T("Find in page"))
        self.edit.setClearButtonEnabled(True)
        self.edit.setMaximumWidth(360)
        self.info = QLabel(self)
        prev = QToolButton(self)
        prev.setIcon(icon("go-up", QStyle.StandardPixmap.SP_ArrowUp))
        prev.setAutoRaise(True)
        prev.setToolTip(T("Previous match (Shift+Enter)"))
        nxt = QToolButton(self)
        nxt.setIcon(icon("go-down", QStyle.StandardPixmap.SP_ArrowDown))
        nxt.setAutoRaise(True)
        nxt.setToolTip(T("Next match (Enter)"))
        if polish.part("find_pill"):
            # the number of matches in a small pill, in the theme's colours
            self.info.setObjectName("ikeFindCount")
            self.info.setStyleSheet("#ikeFindCount { padding: 1px 9px; border-radius: 3px;"
                                    " background: palette(midlight); color: palette(window-text); }")
            self.info.hide()
        self.case = Switch(T("Match case"), self)
        close = QToolButton(self)
        close.setIcon(icon("window-close", QStyle.StandardPixmap.SP_TitleBarCloseButton))
        close.setAutoRaise(True)
        for w in (self.edit, prev, nxt, self.case, self.info):
            lay.addWidget(w)
        lay.addStretch(1)
        lay.addWidget(close)
        self.edit.textChanged.connect(lambda _t: self.find())
        # Enter: the next match; Shift+Enter: the previous one
        self.edit.returnPressed.connect(lambda: self.find(back=bool(
            QGuiApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)))
        nxt.clicked.connect(self.find)
        prev.clicked.connect(lambda: self.find(back=True))
        close.clicked.connect(self.close_bar)
        self.hide()

    def open_bar(self):
        if not self.isVisible():
            self.show()
            # 1.1.24: it slides in from the bottom as it fades in
            polish.slide_in(self, self.win.app.config)
            polish.fade_child(self, self.win.app.config)
        self.show()
        self.edit.setFocus()
        self.edit.selectAll()

    def close_bar(self):
        self._cyber_find_matches = 0
        self.hide()
        v = self.win.current_view()
        if v:
            v.page().findText("")
            v.setFocus()

    def find(self, back=False):
        v = self.win.current_view()
        if not v:
            return
        flags = QWebEnginePage.FindFlag(0)
        if back:
            flags |= QWebEnginePage.FindFlag.FindBackward
        if self.case.isChecked():
            flags |= QWebEnginePage.FindFlag.FindCaseSensitively

        requested = self.edit.text()

        def result(res):
            n = res.numberOfMatches()
            text = self.edit.text()
            if v is self.win.current_view() and requested == text and self.isVisible():
                previous = getattr(self, "_cyber_find_matches", 0)
                self._cyber_find_matches = n if text else 0
            else:
                previous = n
            if polish.part("find_pill"):
                self.info.setText(T("%d of %d") % (res.activeMatch(), n) if text else "")
                self.info.setVisible(bool(text))
                self._nothing(bool(text) and n == 0)
                if text and n and not previous:
                    from .cybereffects import play
                    play(self.info, self.win.app.config, "Q")
            else:
                self.info.setText("%d / %d" % (res.activeMatch(), n) if text else "")
        v.page().findText(self.edit.text(), flags, result)

    def _nothing(self, nothing):
        """No match: the field is tinted red, softly, as in other browsers."""
        if nothing == getattr(self, "_tinted", False):
            return
        self._tinted = nothing
        flash = getattr(self, "_flash", None)
        if flash is not None:
            flash.stop()
        self._tint(0.22 if nothing else 0.0)
        self.edit.setProperty("nothing_found", nothing)
        if nothing and polish.moving(self.win.app.config, "find_slide"):
            # 1.1.24: the field flashes red for a moment, then keeps its soft tint
            from PyQt6.QtCore import QEasingCurve, QVariantAnimation
            if flash is None:
                flash = self._flash = QVariantAnimation(self)
                flash.setEasingCurve(QEasingCurve.Type.OutCubic)
                flash.valueChanged.connect(lambda v: self._tint(float(v)))
            flash.setDuration(effects.duration(self.FLASH_MS))
            flash.setStartValue(0.6)
            flash.setEndValue(0.22)
            flash.start()

    FLASH_MS = 420
    NOTHING_RED = "#e5484d"

    def _tint(self, k):
        """The field's background with k of red in it (0: the theme's own)."""
        from PyQt6.QtGui import QColor, QPalette
        pal = QPalette(self.palette())
        if k > 0:
            base = pal.color(QPalette.ColorRole.Base)
            pal.setColor(QPalette.ColorRole.Base, effects.blend(base, QColor(self.NOTHING_RED), k))
        self.edit.setPalette(pal)
        self.tint_level = k

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_bar()
        else:
            super().keyPressEvent(event)


class NavBar(QToolBar):
    """The navigation toolbar. Where the window's background is one flat
    colour, it paints that colour itself and is opaque to Qt (1.1.23): a
    repaint of one of its buttons (a hover, the cursor of the address field,
    the "+N" of the shield) stops at the toolbar instead of repainting the
    window behind it. Its look and its palette are the same (nothing is set
    on it: "follow the system" touches nothing)."""

    opaque = False
    private = False          # a private window's toolbar: a little purple (1.1.23)

    def tint(self):
        """The colour laid over the toolbar's own background (whatever the
        style paints there), or None: a private window's purple."""
        if self.private:
            from . import polish
            return polish.private_tint()
        return None

    def set_opaque(self, on):
        self.opaque = bool(on)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, self.opaque)
        self.update()

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QPalette
        if self.opaque:
            p = QPainter(self)
            p.fillRect(event.rect(), self.palette().brush(QPalette.ColorRole.Window))
            p.end()
        super().paintEvent(event)
        themeart.paint(self, event.rect())      # the theme's picture, if it has one (1.1.48)
        tint = self.tint()
        if tint is not None:
            # over the style's own toolbar (a gradient in some), under the buttons
            p = QPainter(self)
            p.fillRect(event.rect(), tint)
            p.end()


MORE_SIDE = 26          # the "more" buttons (1.1.25): square and even, the 16-pixel arrows exactly in the middle


def more_arrows(button):
    """The navigation toolbar's "more" button: KDE's double arrow
    (arrow-right-double; go-next where the theme has none; I.K.E.'s own drawing
    of it otherwise), in a square even-sized button, so the arrows sit exactly in
    its middle (1.1.25, the owner: the "»" text sat off centre)."""
    button.setIcon(icon(("arrow-right-double", "go-next")))
    button.setIconSize(QSize(16, 16))
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
    button.setFixedSize(MORE_SIDE, MORE_SIDE)
    button.setStyleSheet("QToolButton::menu-indicator { image: none; }")


class _Gap(QWidget):
    """A fixed room in the toolbar that also reports its width as its size hint
    (the toolbar's own measures read the hints)."""

    def sizeHint(self):
        return self.minimumSize()


class _ArrowsButton(QToolButton):
    """The bookmarks bar's "more" button (1.1.30, the owner): its two arrows
    drawn at exactly the size of the navigation bar's Forward arrow, never
    scaled down to the bar's small icon size, in the middle of the button."""

    pair = None

    def paintEvent(self, event):
        from PyQt6.QtWidgets import QStyleOptionToolButton
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        option.icon = QIcon()
        option.text = ""
        p = QPainter(self)
        self.style().drawComplexControl(QStyle.ComplexControl.CC_ToolButton, option, p, self)
        if self.pair is not None:
            pm = self.pair
            if not self.isEnabled():
                pm = QIcon(pm).pixmap(pm.deviceIndependentSize().toSize(), self.devicePixelRatioF(),
                                      QIcon.Mode.Disabled)
            size = pm.deviceIndependentSize()
            p.drawPixmap(QPointF(round((self.width() - size.width()) / 2 * self.devicePixelRatioF())
                                 / self.devicePixelRatioF(),
                                 round((self.height() - size.height()) / 2 * self.devicePixelRatioF())
                                 / self.devicePixelRatioF()), pm)
        p.end()


class BookmarksBar(QToolBar):
    """The bookmarks in a row. Those that do not fit stay out of the row and are
    listed, one under the other, in the menu of a "more" button (a double arrow)
    at the right end."""

    def __init__(self, title, parent):
        super().__init__(title, parent)
        self._marks = []
        self._busy = False
        self._more = _ArrowsButton(self)
        self._more.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self._more.setStyleSheet("QToolButton::menu-indicator { image: none; }")
        self._more.setToolTip(T("More bookmarks"))
        self._more.setAccessibleName(T("More bookmarks"))
        self._more.setAutoRaise(True)
        self._more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._menu = QMenu(self._more)
        self._menu.setToolTipsVisible(True)
        self._more.setMenu(self._menu)
        # 1.1.35: the row's fixed parts are made once and stay: the text shown with no bookmarks, the
        # room that pushes the "more" button to the right end and that button. The bookmarks go in
        # before them. (Before, every refresh cleared the bar and added everything again: QToolBar.clear()
        # deletes nothing, so each refresh left its bookmarks' actions and the pieces' holders in the bar,
        # and gave the room and the "more" button to no window and back: after 1500 refreshes, 45,000
        # actions and 1500 windows never shown. The windows refresh at every site icon that arrives.)
        self._key = None
        self._hint = QLabel("", self)
        self._hint.setEnabled(False)
        self._hint_action = self.addWidget(self._hint)
        self._hint_action.setVisible(False)
        spacer = QWidget(self)
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.addWidget(spacer)
        self._more_action = self.addWidget(self._more)
        self._more_action.setVisible(False)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self._reflow)

    def refresh_arrows(self):
        """The desktop's own double arrow (arrow-right-double, as Falkon shows
        it: 1.1.30, the owner), drawn exactly as tall and with strokes as thick
        as the navigation bar's Forward arrow: both at the navigation's icon
        size, the double one scaled to the Forward glyph's height when its
        theme draws it otherwise."""
        win = self.parentWidget()
        nav = win.nav
        forward = win.act_fwd.icon()
        # (GNOME's Adwaita and the like have no double arrow of that name: their seek-forward one)
        double = icon(("arrow-right-double", "media-seek-forward-symbolic"))
        ratio = self.devicePixelRatioF()
        key = (forward.cacheKey(), double.cacheKey(), nav.iconSize(), ratio, self.palette().cacheKey())
        if key == getattr(self, "_arrows_key", None):
            return
        self._arrows_key = key

        def glyph(ic):
            pm = ic.pixmap(nav.iconSize(), ratio)
            bounds = QRegion(pm.mask()).boundingRect()
            return pm.copy(bounds) if not bounds.isEmpty() else pm
        arrow, pair = glyph(forward), glyph(double)
        if pair.height() != arrow.height() and pair.height() > 0:
            pair = pair.scaledToHeight(arrow.height(), Qt.TransformationMode.SmoothTransformation)
        pair.setDevicePixelRatio(ratio)
        if self.isRightToLeft() or "rtl" in forward.name().split("-"):
            pair = QPixmap.fromImage(pair.toImage().flipped(Qt.Orientation.Horizontal))
            pair.setDevicePixelRatio(ratio)
        width = ceil(pair.deviceIndependentSize().width())
        height = ceil(pair.deviceIndependentSize().height())
        self._more.setIcon(QIcon(pair))
        self._more.setIconSize(QSize(width, height))
        self._more.pair = pair
        self._more.setFixedSize(max(MORE_SIDE, width + 10), max(MORE_SIDE, height + 6))
        self._timer.start()

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange and hasattr(self, "_timer"):
            self.refresh_arrows()
        return result

    def set_marks(self, entries, open_url, hint=""):
        """entries: [(icon, title, url)]. hint: text shown when there are none.
        The same bookmarks again (a refresh of the windows) only take their icons, which may have
        arrived since; other bookmarks replace the old ones, which are deleted (1.1.35)."""
        key = ([(title, url) for _icon, title, url in entries], open_url, hint)
        if key == self._key:
            for a, (icon, _title, _url) in zip(self._marks, entries):
                if a.icon().cacheKey() != icon.cacheKey():
                    a.setIcon(icon)
            return
        self._key = key
        old, self._marks = self._marks, []
        for a in old:
            self.removeAction(a)
            a.deleteLater()
        for icon, title, url in entries:
            a = QAction(icon, title[:24], self)
            a.setToolTip(url)
            a.setData(title)
            a.triggered.connect(lambda _c=False, u=url: open_url(u))
            self.insertAction(self._hint_action, a)
            self._marks.append(a)
            self._trim(self.widgetForAction(a))
        self._hint.setText("  " + hint)
        self._hint_action.setVisible(not entries and bool(hint))
        self._timer.start()

    TRIM = 4            # 1.1.33, the owner: the bar a few pixels lower (34 → 30 px with Breeze)

    def _trim(self, btn):
        """A bookmark's button TRIM pixels lower than the style makes it; its icon and
        its text keep their size and stay in the middle."""
        if btn is None:
            return
        btn.setMaximumHeight(16777215)
        natural = btn.sizeHint().height()
        least = max(self.iconSize().height(), btn.fontMetrics().height()) + 4
        btn.setMaximumHeight(max(least, natural - self.TRIM))

    private = False          # a private window's: the navigation bar's purple (1.1.33)

    def paintEvent(self, event):
        super().paintEvent(event)
        themeart.paint(self, event.rect())      # the theme's picture, if it has one (1.1.48)
        if self.private:
            from PyQt6.QtGui import QPainter

            from . import polish
            p = QPainter(self)
            p.fillRect(event.rect(), polish.private_tint())     # over the style's bar, under the buttons
            p.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._busy:
            self._timer.start()

    def showEvent(self, event):
        super().showEvent(event)
        self._timer.start()

    def _reflow(self):
        if self._more_action is None or self._busy:
            return
        self._busy = True
        try:
            gap = max(0, self.layout().spacing())
            widths = []
            for a in self._marks:
                btn = self.widgetForAction(a)
                widths.append((btn.sizeHint().width() if btn is not None else 80) + gap)
            room = self.contentsRect().width() - 8
            if sum(widths) > room:
                room -= self._more.width() + gap
            self._menu.clear()
            used, overflow = 0, False
            for a, wd in zip(self._marks, widths):
                if not overflow and used + wd <= room:
                    used += wd
                    a.setVisible(True)
                    continue
                overflow = True
                a.setVisible(False)
                title = a.data() or a.text()
                item = self._menu.addAction(a.icon(), title if len(title) <= 60 else title[:59] + "…")
                item.setToolTip(a.toolTip())
                item.triggered.connect(a.trigger)
            self._more_action.setVisible(overflow)
        finally:
            self._busy = False
