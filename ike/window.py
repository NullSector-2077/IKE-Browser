"""Main browser window."""

import os
import re
import time
from math import ceil

from PyQt6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QCursor, QGuiApplication, QIcon, QKeySequence, QPainter, QPixmap, QRegion
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QStyle,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from . import APP_LONG_NAME, APP_NAME, __version__, cardlight, effects, polish, tabmemory, themeart, toolpress
from .config import LEVEL_NAMES, LEVELS, rank
from .features import WindowFeatures, tab_icon
from .i18n import T
from .shieldpanel import TOOLBAR_LETTER, TOOLBAR_SHIELD_GROW, ShieldButton, ShieldPanel, shield_icon
from .tabs import AUDIO_ROLE, TabBar, VTabDelegate, VTabList
from .uistyle import Switch
from .urlbar import _URLISH, UrlBar, is_not_secure
from .webview import WebView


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


class BrowserWindow(WindowFeatures, QMainWindow):
    def __init__(self, app, private=False, popup=False, first=None):
        super().__init__()
        self.app = app
        self.private = private
        self.popup = popup
        self.profile = app.private_profile() if private else app.profile
        self.workspace = T("Main")
        self.workspaces = {self.workspace: []}
        self.views = self.workspaces[self.workspace]   # tabs of the active workspace
        self._ws_current = {}
        self.groups = {}
        self.split = None
        self._split_active = False
        self.closed_tabs = []
        self._fullscreen_page = False
        self._page_found_full = False          # the window was in full screen when a page asked for it
        self._devtools = []
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowIcon(app.icon)
        from .uistyle import screen_area
        area = screen_area(self)
        self.resize(min(1280, area.width() - 40), min(840, area.height() - 40))    # 1.1.21: on the screen

        self._build_central()
        # 1.1.23: the first page is asked for now, so the engine starts its
        # page process while the bars and the menus are built (about 40 ms);
        # the filter engine, the interceptor and the page scripts are already
        # in place (IkeApp: the profile, then start() before any window)
        self._early = self._early_view(first) if first is not None else None
        self._build_toolbar()
        self._build_menus()
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().hide()
        self.statusBar().messageChanged.connect(self._status_said)
        self._init_features()
        self.apply_layout()
        from . import themes
        self.apply_theme(themes.current(app.config))
        self._opaque_toolbar()
        app.shields.blocked.connect(self._blocked)

    # ------------------------------------------------------------------
    # construction
    # ------------------------------------------------------------------
    def _build_central(self):
        """The window under its toolbar: the tabs, across or down the side, and the page's area."""
        self.stack = QStackedWidget(self)
        self._build_tabbar()
        self._build_tab_row()
        self._build_vtabs()
        self._build_vtab_panel()
        right = self._build_page_area()
        self._build_side_splitter(right)

    def _build_tabbar(self):
        """The tabs across the window: closed, moved, torn off and dropped here."""
        self.tabbar = TabBar(self, self.app.config)
        self.tabbar.setTabsClosable(True)
        self.tabbar.setMovable(True)
        self.tabbar.setExpanding(False)
        self.tabbar.setDocumentMode(True)
        self.tabbar.setUsesScrollButtons(True)
        self.tabbar.setIconSize(QSize(16, 16))
        self.tabbar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabbar.currentChanged.connect(self._tabbar_changed)
        self.tabbar.tabCloseRequested.connect(lambda i: self.close_tab(self.views[i]))
        self.tabbar.tabMoved.connect(self._tabbar_moved)
        self.tabbar.customContextMenuRequested.connect(
            lambda pos: self._tab_menu(self.tabbar.tabAt(pos), self.tabbar.mapToGlobal(pos)))
        self.tabbar.installEventFilter(self)
        self.tabbar.restoring = lambda: bool(getattr(self, "_restoring", False))
        self.tabbar.tear_off = self._tear_off           # 1.1.24: a tab pulled out opens a new window
        self.tabbar.take_tab = self._take_tab
        self.tabbar.setAcceptDrops(True)

    def _build_tab_row(self):
        """The row of the tabs across: the workspaces' button, the tabs and New tab."""
        self.htab_row = QWidget(self)
        row = QHBoxLayout(self.htab_row)
        row.setContentsMargins(4, 2, 4, 0)
        row.setSpacing(4)                   # 1.1.23: Breeze's 4-px step (was 2)
        self.ws_btn_h = self._make_ws_button(self.htab_row)
        row.addWidget(self.ws_btn_h)
        row.addWidget(self.tabbar, 1)
        plus = QToolButton(self.htab_row)
        plus.setIcon(icon("tab-new", QStyle.StandardPixmap.SP_FileDialogNewFolder))
        plus.setAutoRaise(True)
        plus.setToolTip(T("New tab"))
        plus.clicked.connect(lambda: self.add_tab())
        row.addWidget(plus)

    def _build_vtabs(self):
        """The tabs down the side, with their close and mute buttons."""
        self.vtabs = VTabList(self, self.app.config)
        self.vtabs.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.vtabs.setIconSize(QSize(16, 16))
        self.vtabs.setFrameShape(QFrame.Shape.NoFrame)
        self.vtabs.setMouseTracking(True)
        self.vtabs.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.vtabs.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.vtabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        delegate = VTabDelegate(self.vtabs, self.app.config)
        delegate.close_requested.connect(
            lambda r: self.close_tab(self.views[r]) if 0 <= r < len(self.views) else None)
        delegate.mute_requested.connect(
            lambda r: self.toggle_mute(self.views[r]) if 0 <= r < len(self.views) else None)
        self.vtabs.setItemDelegate(delegate)
        self.vtabs.currentRowChanged.connect(self._vtabs_changed)
        self.vtabs.model().rowsMoved.connect(self._vtabs_moved)
        self.vtabs.customContextMenuRequested.connect(
            lambda pos: self._tab_menu(self.vtabs.row(self.vtabs.itemAt(pos))
                                       if self.vtabs.itemAt(pos) else -1,
                                       self.vtabs.viewport().mapToGlobal(pos)))
        self.vtabs.viewport().installEventFilter(self)
        self.vtabs.tear_off = lambda r: self._torn(self.views[r]) if 0 <= r < len(self.views) else None
        self.vtabs.picture = self._drag_picture
        self.vtabs.key = lambda r: self._tab_key(self.views[r])

    def _build_vtab_panel(self):
        """The side panel of the tabs: its head with its two buttons, New tab and the tabs."""
        self.vtab_panel = QWidget(self)
        vl = QVBoxLayout(self.vtab_panel)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(0)
        vplus = QPushButton(icon("tab-new", QStyle.StandardPixmap.SP_FileDialogNewFolder),
                            T("New tab"), self.vtab_panel)
        vplus.setFlat(True)
        vplus.setToolTip(T("New tab"))
        vplus.clicked.connect(lambda: self.add_tab())
        self.vplus = vplus
        self.ws_btn_v = self._make_ws_button(self.vtab_panel)
        head = QWidget(self.vtab_panel)
        hl = QHBoxLayout(head)
        hl.setContentsMargins(4, 4, 4, 4)       # 1.1.23: Breeze's 4-px step (was 2)
        hl.setSpacing(4)
        hl.addWidget(self.ws_btn_v)
        hl.addStretch(1)
        self._vhead = hl
        # 1.1.16: only the icons of the tabs, a narrow panel
        self.vicons_btn = QToolButton(head)
        self.vicons_btn.setAutoRaise(True)
        self.vicons_btn.clicked.connect(self._toggle_vtabs_icons)
        hl.addWidget(self.vicons_btn)
        self.vhide_btn = QToolButton(head)
        self.vhide_btn.setAutoRaise(True)
        self.vhide_btn.clicked.connect(self._toggle_vtabs_autohide)
        hl.addWidget(self.vhide_btn)
        vl.addWidget(head)
        vl.addWidget(vplus)
        vl.addWidget(self.vtabs, 1)
        self.vtab_panel.setAutoFillBackground(True)

    def _build_page_area(self):
        """The page's area: the bars over the page, the page and its split view, the find bar, and what is drawn over the page."""
        self.findbar = FindBar(self)
        from .repair import RepairBar
        self.repair_bar = RepairBar(self)
        from .lookalikebar import LookalikeBar
        self.lookalike_bar = LookalikeBar(self)
        from .securebar import SecureBar
        self.secure_bar = SecureBar(self)
        right = QWidget(self)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(self.htab_row)
        rl.addWidget(self.repair_bar)
        rl.addWidget(self.lookalike_bar)
        rl.addWidget(self.secure_bar)
        self.content = QSplitter(Qt.Orientation.Horizontal, self)
        self.content.addWidget(self.stack)
        self.content.addWidget(self._build_split_holder())
        self.content.setChildrenCollapsible(False)
        rl.addWidget(self.content, 1)
        rl.addWidget(self.findbar)
        from .loadingline import LoadingLine
        self.chrome_edge = polish.ChromeEdge(self.content)       # a thin line between the bars and the page
        self.toast_pill = polish.Toast(self.content, self.app.config)  # short messages over the page
        self.link_preview = polish.LinkPreview(self.content)     # the address of the link under the mouse
        self.loading_line = LoadingLine(self.content)
        self.loading_line.config = self.app.config
        self.loading_line.quiet = self._own_page_loading
        return right

    def _build_side_splitter(self, right):
        """The side panel of the tabs beside the page's area, at its width kept from before."""
        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.addWidget(self.vtab_panel)
        self.splitter.addWidget(right)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        vw = self.vtabs_clamp(self.app.config["vtabs_width"])
        self.splitter.setSizes([vw, max(400, 1280 - vw)])
        self.splitter.setChildrenCollapsible(False)
        self.splitter.splitterMoved.connect(self._vtabs_resized)
        self.vtab_panel.setMinimumWidth(120)
        self.vtabs_edge = polish.VTabsEdge(self.vtab_panel)          # its separator line (1.1.19)
        self._build_vtabs_root()

    def _action(self, text, slot=None, shortcut=None, ico=None, tip=None, checkable=False):
        a = QAction(text, self)
        if ico is not None:
            a.setIcon(ico if isinstance(ico, QIcon) else icon(ico))
        if shortcut:
            a.setShortcuts([QKeySequence(s) for s in shortcut] if isinstance(shortcut, (list, tuple))
                           else [QKeySequence(shortcut)])
        if tip:
            a.setStatusTip(tip)
            keys = a.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            a.setToolTip("%s (%s)" % (tip, keys) if keys else tip)     # what it does, and its key
        a.setCheckable(checkable)
        if slot:
            a.triggered.connect(slot)
        self.addAction(a)
        return a

    def _build_toolbar(self):
        # 1.1.34 (the owner): the toolbar keeps KDE's one-colour icons, as KDE's own toolbars;
        # the menus, the settings and the panels show Breeze's coloured ones (icons.COLOURED)
        from .icons import plain
        with plain():
            self._build_toolbar_buttons()

    def _build_toolbar_buttons(self):
        """The navigation bar with its buttons and the address bar's own, then the bookmarks bar under it."""
        tb = self._new_nav_bar()
        self._build_nav_buttons(tb)
        self._build_address_bar(tb)
        self._build_site_info()
        self._build_engine_button()
        self._build_shield_button()
        self._build_store_button(tb)
        self._build_tool_buttons(tb)
        self._build_menu_and_more_buttons(tb)
        self._build_nav_items()
        self._build_bookmarks_bar()
        self._build_customise_bar()

    def _new_nav_bar(self):
        """The navigation bar, at the top of the window."""
        tb = NavBar(T("Navigation"), self)
        tb.setObjectName("nav")
        tb.setMovable(False)
        tb.setIconSize(QSize(24, 24))         # a little larger than Qt's usual 22: easier to see (1.1.6)
        polish.slim_bar(tb)                    # a little lower (1.1.30)
        tb.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        tb.customContextMenuRequested.connect(self._toolbar_menu)
        self.addToolBar(tb)
        self.nav = tb
        from .sitetint import SiteTint
        self.site_tint = SiteTint(self)             # the site's colour in the bar (1.1.14)
        self._hover = polish.HoverGlides(tb, self.app.config)   # round hover of the buttons (1.1.9)
        return tb

    def _build_nav_buttons(self, tb):
        """Back, Forward, Reload and Home, fixed at the bar's left."""
        SP = QStyle.StandardPixmap
        self.act_back = self._action(T("Back"), lambda: self._web(QWebEnginePage.WebAction.Back),
                                     ["Alt+Left"], icon("go-previous", SP.SP_ArrowBack),
                                     T("Go back one page"))
        self.act_fwd = self._action(T("Forward"), lambda: self._web(QWebEnginePage.WebAction.Forward),
                                    ["Alt+Right"], icon("go-next", SP.SP_ArrowForward),
                                    T("Go forward one page"))
        self.act_reload = self._action(T("Reload"), self.reload_or_stop, ["F5", "Ctrl+R"],
                                       icon("view-refresh", SP.SP_BrowserReload),
                                       T("Reload the current page"))
        self.act_home = self._action(T("Home"), self.go_home, ["Alt+Home"],
                                     icon("go-home", SP.SP_DirHomeIcon),
                                     T("Open the home page"))
        for a in (self.act_back, self.act_fwd, self.act_reload, self.act_home):
            tb.addAction(a)
        self.home_sep_act = tb.addSeparator()      # fixed: always right after Home, never moved (1.1.9)

    def _build_address_bar(self, tb):
        """The address bar with free room on both sides, and the two buttons fixed after it."""
        def spacer():
            w = QWidget(self)
            w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            return w
        # free room on both sides of the address bar (see _fit_urlbar)
        self._nav_spacers = [spacer(), spacer()]
        self.space_left_act = tb.addWidget(self._nav_spacers[0])
        self.urlbar = UrlBar(self)
        self.urlbar.returnPressed.connect(lambda: self.navigate(self.urlbar.text(), typed=True))
        self.urlbar_act = tb.addWidget(self.urlbar)
        # 1.1.25 (the owner): "Bookmark this page" fixed just outside the address bar's right
        # edge, 4 pixels after it and centred with it; it can be neither moved nor hidden, and
        # the address bar is centred together with it (_centre_urlbar)
        self.act_tb_bookmark = self._action(T("Bookmark this page"), self.toggle_bookmark, None, "bookmark-new",
                                            T("Add or remove this page from bookmarks"))
        self._bookmark_gap = _Gap(self)
        self._bookmark_gap.setFixedSize(0, 1)
        self.bookmark_gap_act = tb.addWidget(self._bookmark_gap)
        tb.addAction(self.act_tb_bookmark)
        # 1.1.33 (the owner): "Translate" out of the address bar, fixed right after the bookmark
        # button, with its panel (translatepanel.py); neither moved nor hidden, but where I.K.E.'s
        # translation is switched off (Settings → Extensions)
        self.act_tb_translate = self._action(T("Translate"), self.show_translate_panel, None,
                                             ("translate", "crow-translate-tray", "preferences-desktop-locale"),
                                             T("Translate this page or the text you selected"), checkable=True)
        tb.addAction(self.act_tb_translate)
        self.translate_pulse = polish.TranslatePulse(tb, self.act_tb_translate, self.app.config)

    def _build_site_info(self):
        """The lock opens the site information panel (siteinfo.py)."""
        from .siteinfo import SiteInfoPanel
        self.site_info_menu = polish.round_menu(QMenu(self))
        self.site_info = SiteInfoPanel(self)
        wa_info = QWidgetAction(self.site_info_menu)
        wa_info.setDefaultWidget(self.site_info)
        self.site_info_menu.addAction(wa_info)
        self.site_info_menu.aboutToShow.connect(self.site_info.refresh)
        effects.fading(self.site_info_menu, self.app.config)
        self.urlbar.lock.triggered.connect(self.show_site_info)

    def _build_engine_button(self):
        """The search engine in use, right after the lock: a click lists the installed
        engines with their own icons, the one chosen becomes the default (1.1.10)."""
        self.engine_btn = QToolButton(self.urlbar)
        self.engine_btn.setAutoRaise(True)
        self.engine_btn.setIconSize(QSize(UrlBar.ICON, UrlBar.ICON))
        self.engine_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.engine_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.engine_menu = QMenu(self)
        self.engine_menu.aboutToShow.connect(self._fill_engine_menu)
        effects.fading(self.engine_menu, self.app.config)
        self.engine_btn.setMenu(self.engine_menu)
        self.urlbar.set_start_widget(self.engine_btn)
        self.sync_engine()

    def _build_shield_button(self):
        """The shield, inside the address bar at its right end, with its panel, its ring, its
        octagon and its count."""
        # Shield: protection level selector, inside the address bar at its right end (1.1.10;
        # 1.1.9: before the bar). A click opens its panel; no arrow beside it.
        self.shield_btn = ShieldButton(self.urlbar)
        self.shield_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.shield_btn.setAutoRaise(True)
        self.shield_btn.setIconSize(QSize(20, 20))
        self.shield_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.shield_btn.clicked.connect(self.show_shield_menu)
        self.shield_btn.setAccessibleName(T("I.K.E. Shield: choose the protection level"))
        self.shield_menu = polish.round_menu(QMenu(self))
        self.shield_panel = ShieldPanel(self)
        # the panel scrolls when it is taller than the room below the shield (1.1.10: with
        # "Advanced controls" open it went past the bottom of the screen)
        from PyQt6.QtWidgets import QScrollArea
        self.shield_scroll = QScrollArea(self)
        self.shield_scroll.setObjectName("ike_shield_scroll")
        self.shield_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.shield_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.shield_scroll.setWidgetResizable(True)
        self.shield_scroll.setWidget(self.shield_panel)
        self.shield_scroll.viewport().setAutoFillBackground(False)   # the menu's own colour behind
        self.shield_panel.setAutoFillBackground(False)
        wa = QWidgetAction(self.shield_menu)
        wa.setDefaultWidget(self.shield_scroll)
        self.shield_wa = wa
        self.shield_menu.addAction(wa)
        self.shield_menu.aboutToShow.connect(self.shield_panel.refresh)
        self.shield_menu.aboutToShow.connect(lambda: self.shield_panel.kinds.grow(self.app.config))
        self.shield_menu.aboutToShow.connect(lambda: self.fit_shield_menu(place=False))
        effects.fading(self.shield_menu, self.app.config)
        self.urlbar.set_end_widget(self.shield_btn)
        # a ring opens once around the shield when it blocks something (polish.py)
        self.shield_pulse = polish.ShieldPulse(self.shield_btn, self.app.config)
        # I.K.E. Interference (1.1.32, interference.py): the octagon says that a
        # protection may break the site in view (yellow, orange) or that a
        # safety warning is in effect (red); one painter, drawn by the button
        from .interference import Interference
        self.shield_btn.interference = Interference(self.shield_btn, self.app.config)
        self.shield_btn.interference.confirm_ended.connect(self.sync_interference)
        self.app.diagnosis.changed.connect(self._diagnosis_changed)
        # "+N" when it grows; on the window, as it rises right of the field's end
        self.shield_count = polish.ShieldCount(self.shield_btn, self.app.config, self)

    def _build_store_button(self, tb):
        """The "Install in I.K.E." button, shown on the Chrome Web Store's pages only, then the room right of
        the address bar."""
        SP = QStyle.StandardPixmap
        self.store_btn = QToolButton(self)
        self.store_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.store_btn.setIcon(icon("list-add", SP.SP_DialogApplyButton))
        self.store_btn.setText(T("Install in I.K.E."))
        self.store_btn.setToolTip(T("Install this Chrome Web Store extension in I.K.E."))
        self.store_btn.clicked.connect(self.install_store_extension)
        self.store_act = tb.addWidget(self.store_btn)
        self.store_act.setVisible(False)
        self.space_right_act = tb.addWidget(self._nav_spacers[1])

    def _build_tool_buttons(self, tb):
        """The buttons the user can arrange, hide and add (config.TOOLBAR_ITEMS)."""
        SP = QStyle.StandardPixmap
        A = self._action
        # ("Bookmark this page": fixed after the address bar since 1.1.25, above;
        # "Translate page" is in the address bar, 1.1.6)
        # the button opens its own menu: reader mode on or off, and its look (readermenu.py, the owner)
        self.act_tb_reader = A(T("Reader mode"), self.show_reader_menu, None,
                               icon(("view-readermode", "document-preview", "view-reader-symbolic",
                                     "x-office-document-symbolic")),
                               T("Show only the text of the article"))
        # 1.1.27 (the owner): a click opens its menu, the three ways to take the picture
        self.act_tb_shot = A(T("Screenshot"), lambda: None, None,
                             icon(("camera-photo-symbolic", "camera-photo", "spectacle")))
        self.act_tb_pip = A(T("Video in floating window"), self.float_video, None,
                            icon(("picture-in-picture", "window-duplicate", "focus-windows-symbolic",
                                  "media-playback-start")),
                            T("Keep the video of this tab on top of other windows"))
        self.act_tb_split = A(T("Split view"), self.toggle_split, None,
                              icon(("view-split-left-right", "view-dual-symbolic")),
                              T("Show two tabs side by side"))
        # 1.1.25: its click opens the dark mode panel under it (darkenginepanel.py), made at the first click
        self.dark_menu = None
        self.act_dark = A(T("Dark mode for pages"), self.show_dark_panel, None, icon(("weather-clear-night-symbolic", "weather-clear-night")),
                          T("Dark mode: everywhere or only on this site"))
        self.act_tb_private = A(T("New private window"),
                                lambda: self.app.new_window(private=True), None,
                                icon(("view-private", "security-high")),
                                T("Open a window that keeps no history or cookies"))
        self.act_tb_clean = A(T("Clear this site's data"), self.show_clean_panel, None,
                              icon(("edit-clear-history", "edit-clear-all-symbolic", "edit-clear-all", "edit-clear")),
                              T("Delete the cookies and stored data of the site in this tab"))
        # 1.1.25: its click (and Ctrl+J) opens the downloads panel under it (downloadpanel.py);
        # the panel's "Show all downloads" opens the downloads window
        self.act_downloads = self._action(T("Downloads"), self.show_downloads_panel, "Ctrl+J",
                                          icon(("download", "folder-download-symbolic"), SP.SP_ArrowDown),
                                          T("Show downloaded files"))
        self._dl_icon = self.act_downloads.icon()
        # 1.1.24: buttons the user can add, hidden until chosen (config.TOOLBAR_ITEMS);
        # the menus of Print, Screenshot and Send are given in _build_toolbar_button_menus
        # 1.1.25: its click opens the zoom panel under it (zoompanel.py)
        self.act_tb_zoom = A(T("Zoom"), self.show_zoom_panel, None, "zoom-in", T("Make the page larger or smaller"))
        self.act_tb_bookmarks = A(T("Manage bookmarks"), self.app.show_bookmarks, None,
                                  icon(("bookmarks-organize", "bookmarks", "user-bookmarks-symbolic")),
                                  T("Edit, import and export bookmarks"))
        self.act_tb_print = A(T("Print or save as PDF"), None, None, "document-print",
                              T("Print the page, or save it as a PDF document"))
        self.act_tb_send = A(T("Send to device"), None, None,
                             icon(("kdeconnect", "smartphone", "phone", "document-send"), SP.SP_DriveNetIcon),
                             T("Send this page to a phone or a computer paired with KDE Connect"))
        self.act_tb_resources = A(T("Site resources"), self.app.show_resources, None,
                                  "utilities-system-monitor",
                                  T("Memory, CPU and network used by each site, with optional limits"))
        for a in (self.act_tb_reader, self.act_tb_shot, self.act_tb_pip,
                  self.act_tb_split, self.act_dark, self.act_tb_private, self.act_tb_clean,
                  self.act_downloads, self.act_tb_zoom, self.act_tb_bookmarks, self.act_tb_print,
                  self.act_tb_send, self.act_tb_resources):
            tb.addAction(a)
        if self.private:
            # 1.1.34 (the owner): no "Private" badge any more; the private window's own button says it,
            # its icon a brighter pink on a soft pink ground, as a button that is on (polish.private_button),
            # and the toolbar a little purple as before (NavBar.tint)
            polish.private_button(tb.widgetForAction(self.act_tb_private), self.act_tb_private)
            tb.private = True

    def _build_menu_and_more_buttons(self, tb):
        """The ☰ menu's button, the button of what does not fit, and the window's own buttons."""
        SP = QStyle.StandardPixmap
        self.menu_btn = QToolButton(self)
        self.menu_btn.setIcon(icon(("application-menu", "open-menu-symbolic"), SP.SP_TitleBarMenuButton))
        # 1.1.23 (the owner): its icon only; a click opens the menu, as the
        # click on its main part did (the button has no action of its own)
        self.menu_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_btn.setProperty("ike_no_arrow", True)       # its icon only (1.1.23, polish.RoundHoverStyle)
        self._hover.take(self.menu_btn)                       # its size without the arrow from the start
        self.menu_btn.setToolTip(T("Menu"))
        # buttons that do not fit in a narrow window (see _fit_urlbar)
        self.more_btn = QToolButton(self)
        more_arrows(self.more_btn)               # KDE's double arrow (1.1.25; "»" before)
        self.more_btn.setToolTip(T("More buttons"))
        self.more_btn.setAccessibleName(T("More buttons"))
        self.more_btn.setAutoRaise(True)
        self.more_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.more_menu = effects.fading(QMenu(self.more_btn), self.app.config)
        self.more_btn.setMenu(self.more_menu)
        self.more_act = tb.addWidget(self.more_btn)
        self.more_act.setVisible(False)
        self._build_window_buttons(tb)
        self._update_max_button()

    def _build_nav_items(self):
        """The arranged buttons by their names, their movements when clicked, and those whose click opens a menu."""
        right = self.win_sep_act
        self._nav_items = [("reader", self.act_tb_reader, right),
                           ("screenshot", self.act_tb_shot, right),
                           ("pip", self.act_tb_pip, right),
                           ("split", self.act_tb_split, right),
                           ("dark", self.act_dark, right),
                           ("private", self.act_tb_private, right),
                           ("cleansite", self.act_tb_clean, right),
                           ("downloads", self.act_downloads, right),
                           ("zoom", self.act_tb_zoom, right),
                           ("bookmarks", self.act_tb_bookmarks, right),
                           ("print", self.act_tb_print, right),
                           ("send", self.act_tb_send, right),
                           ("resources", self.act_tb_resources, right)]
        # 1.1.44 (the owner): each button's icon moves once when it is clicked (toolpress.py); Reload,
        # the Dark Engine and Downloads move on their own already and keep theirs
        for key, act in [("back", self.act_back), ("forward", self.act_fwd), ("home", self.act_home)] + \
                [(k, a) for k, a, _ in self._nav_items if k in toolpress.KINDS]:
            toolpress.mark(act, key)
        # buttons whose click opens their menu, with no arrow (1.1.23 for dark mode)
        self._menu_buttons = (self.act_dark, self.act_tb_zoom, self.act_tb_print, self.act_tb_send, self.act_tb_shot)

    def _build_bookmarks_bar(self):
        """The bookmarks bar under the navigation bar, and a private window's purple."""
        self.bookbar = BookmarksBar(T("Bookmarks bar"), self)
        self.nav.iconSizeChanged.connect(self.bookbar.refresh_arrows)
        self.bookbar.refresh_arrows()
        self.bookbar.setObjectName("bookmarks")
        self.bookbar.setMovable(False)
        self.bookbar.setIconSize(QSize(16, 16))
        polish.slim_bar(self.bookbar)          # a little lower (1.1.30)
        self.bookbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBarBreak()
        self.addToolBar(self.bookbar)
        if self.private:
            # 1.1.33 (the owner): the bookmarks bar and the tabs, horizontal or vertical,
            # in the navigation bar's purple
            self.bookbar.private = True
            # 1.1.34 (the owner): every grey of the chrome in purple, each keeping its step from the
            # others as in a normal window (the find bar and the notice bars too; the address field
            # and the separator lines mix the same purple into their own colours)
            self._private_tint = polish.PrivateTint(self, (self.htab_row, self.tabbar, self.vtab_panel,
                                                           self.vtabs.viewport(), self.findbar,
                                                           self.repair_bar, self.lookalike_bar,
                                                           self.secure_bar))
            for part in (self.urlbar, self.chrome_edge, self.vtabs_edge):
                part.private = True
            self._private_fields()

    def _build_customise_bar(self):
        """The strip shown under the toolbar while its buttons are arranged."""
        bar = self.custom_bar = QToolBar(T("Customise toolbar"), self)
        bar.setObjectName("customise")
        bar.setMovable(False)
        bar.toggleViewAction().setVisible(False)
        note = QLabel(T("Drag the buttons to arrange them. Back, Forward and Home stay in place."), bar)
        note.setContentsMargins(8, 0, 8, 0)
        bar.addWidget(note)
        gap = QWidget(bar)
        gap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        bar.addWidget(gap)
        choose = QToolButton(bar)
        choose.setText(T("Toolbar buttons"))
        choose.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(choose)
        menu.aboutToShow.connect(lambda: self._fill_toolbar_buttons(menu))
        menu.triggered.connect(self._toolbar_button_toggled)
        choose.setMenu(menu)
        bar.addWidget(choose)
        speed = QToolButton(bar)                     # how long the buttons move when clicked (the owner)
        speed.setText(T("Button animations"))
        speed.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        speed_menu = QMenu(speed)
        speed_menu.aboutToShow.connect(lambda: toolpress.fill_speed_menu(speed_menu, self.app.config))
        speed.setMenu(speed_menu)
        bar.addWidget(speed)
        reset = QToolButton(bar)
        reset.setText(T("Reset to default layout"))
        reset.clicked.connect(self.reset_toolbar)
        bar.addWidget(reset)
        done = QToolButton(bar)
        done.setText(T("Done"))
        done.clicked.connect(lambda: self.customise_toolbar(False))
        bar.addWidget(done)
        self.insertToolBar(self.bookbar, bar)
        self.insertToolBarBreak(self.bookbar)
        bar.hide()
        self.act_customise = self._action(T("Customise toolbar…"), lambda: self.customise_toolbar(True), None,
                                          icon(("configure-toolbars", "configure", "emblem-system-symbolic")),
                                          T("Move the toolbar buttons with the mouse"))
        self.act_customise_done = self._action("customise-done", lambda: self.customise_toolbar(False),
                                               ["Escape"])
        self.act_customise_done.setEnabled(False)

    def _build_menus(self):
        """The menu bar and the ☰ menu (1.1.20: grouped as the owner chose).

        Both are built from the same QActions: an entry does the same thing,
        with the same shortcut, wherever it is. Menus of the menu bar carry no
        icon (the menu bar would show the icon instead of the name); the ☰
        menu has its own copies of them, with icons, holding the same actions."""
        self._build_feature_actions()
        self._build_shared_actions()
        self._build_named_actions()
        self._build_view_actions()
        self._build_history_and_bookmark_actions()
        self._build_privacy_actions()
        self._build_extension_actions()
        self._build_tool_and_help_actions()
        self._build_menubar_and_burger()
        self._build_toolbar_button_menus()
        self._build_extra_shortcuts()

    def _new_menu(self, title, ico=None, tip=None, parent=None):
        """A menu of the window's, with its icon, its tip and its entries' tips shown."""
        m = QMenu(title, parent or self)
        if ico is not None:
            m.setIcon(ico if isinstance(ico, QIcon) else icon(ico))
        if tip:
            m.menuAction().setToolTip(tip)
            m.menuAction().setStatusTip(tip)
        m.setToolTipsVisible(True)
        return m

    def _build_shared_actions(self):
        """The actions used in several menus: tabs, windows, printing, the screenshot, quitting, settings, zoom."""
        A = self._action
        self.act_new_tab = A(T("New tab"), lambda: self.add_tab(), "Ctrl+T", "tab-new", T("Open a new tab"))
        self.act_new_window = A(T("New window"), self.open_window, "Ctrl+N", "window-new",
                                T("Open a new window"))
        self.act_new_private = A(T("New private window"), lambda: self.app.new_window(private=True),
                                 "Ctrl+Shift+N", ("view-private", "preferences-system-privacy-symbolic"),
                                 T("Browse without saving history, cookies or cache"))
        self.act_pdf = A(T("Save as PDF…"), self.save_pdf, None,
                         ("document-export", "document-save", "application-pdf"),
                         T("Export the page as a PDF document"))
        self.act_print = A(T("Print…"), self.print_page, "Ctrl+P", "document-print",
                           T("Print the current page"))
        self.act_shot = A(T("Screenshot…"), lambda: self.screenshot(), None, ("camera-photo-symbolic", "camera-photo"),
                          T("Save an image of the visible page"))
        # 1.1.24: its submenu, what to take; Ctrl+Shift+S is the visible part's,
        # as before (on the submenu's entry: next to an arrow it had no room)
        self.m_shot = self._new_menu(T("Screenshot…"), ("camera-photo-symbolic", "camera-photo"), None)
        self.shot_actions = []
        for text, mode, ico, keys in (
                (T("Visible part"), "visible", ("window", "document-preview", "camera-photo"), "Ctrl+Shift+S"),
                (T("Whole page"), "page", ("zoom-fit-height", "view-fullscreen"), None),
                (T("Selected area"), "area", ("select-rectangular", "transform-crop", "edit-select-all"), None)):
            a = A(text, lambda _c=False, m=mode: self.screenshot(m), keys, ico)
            a.setData(mode)
            self.m_shot.addAction(a)
            self.shot_actions.append(a)
        self.act_shot.setMenu(self.m_shot)
        self.act_quit = A(T("Quit"), self.app.quit, "Ctrl+Q", "application-exit",
                          T("Close every window and quit I.K.E."))
        self.act_settings = A(T("Settings…"), lambda: self.open_settings(), "Ctrl+,",
                              ("configure", "emblem-system-symbolic"),
                              T("Configure I.K.E."))
        self.act_check_updates = A(T("Check for I.K.E. updates"), self.check_for_updates, None,
                                   ("system-software-update", "view-refresh"),
                                   T("Look for a new version of the program"))
        self.act_about = A(T("About I.K.E."), self.show_about, None, self.app.icon,
                           T("Version, components and licences"))
        self.act_zoom_in = A(T("Zoom in"), lambda: self.zoom(+1), ["Ctrl++", "Ctrl+="], "zoom-in",
                             T("Make the page larger"))
        self.act_zoom_out = A(T("Zoom out"), lambda: self.zoom(-1), "Ctrl+-", "zoom-out",
                              T("Make the page smaller"))
        self.act_zoom_reset = A(T("Actual size"), lambda: self.zoom(0), "Ctrl+0", "zoom-original",
                                T("Reset the zoom level"))

    def _build_named_actions(self):
        """The actions that had no name of their own before 1.1.30 (ike/menus.py places every entry by
        its name): files, closing, editing, finding."""
        A = self._action
        WA = QWebEnginePage.WebAction
        self.act_open_file = A(T("Open file…"), self.open_file, "Ctrl+O", "document-open",
                               T("Open a file from this computer"))
        self.act_save_page = A(T("Save page as…"), lambda: self._web(WA.SavePage), "Ctrl+S",
                               "document-save", T("Save the page to disk"))
        self.act_close_tab = A(T("Close tab"), lambda: self.close_tab(self.current_view()),
                               "Ctrl+W", ("window-close-symbolic", "tab-close"), T("Close the current tab"))
        self.act_close_window = A(T("Close window"), self.close, "Ctrl+Shift+W", "window-close",
                                  T("Close this window"))
        for name, text, wa, ico in (("act_undo", T("Undo"), WA.Undo, "edit-undo"),
                                    ("act_redo", T("Redo"), WA.Redo, "edit-redo"),
                                    ("act_cut", T("Cut"), WA.Cut, "edit-cut"),
                                    ("act_copy", T("Copy"), WA.Copy, "edit-copy"),
                                    ("act_paste", T("Paste"), WA.Paste, "edit-paste"),
                                    ("act_select_all", T("Select all"), WA.SelectAll, "edit-select-all")):
            a = QAction(icon(ico), text, self)
            a.triggered.connect(lambda _c=False, w=wa: self._web(w))
            setattr(self, name, a)
        self.act_find = A(T("Find in page…"), self.findbar.open_bar, "Ctrl+F", "edit-find",
                          T("Search for text in the current page"))

    def _build_view_actions(self):
        """View: the tabs' place, the bars, dark mode for pages, full screen, the source and the developer tools."""
        A = self._action
        self.act_vertical = A(T("Vertical tabs"), self._toggle_vertical, "Ctrl+Shift+E",
                              ("view-sidetree", "sidebar-show-symbolic", "view-list-symbolic"),
                              T("Show tabs in a side panel instead of a top bar"),
                              checkable=True)
        self.act_menubar = A(T("Menu bar"), self._toggle_menubar, "Ctrl+M",
                             ("show-menu", "open-menu-symbolic", "application-menu"),
                             T("Show or hide the menu bar"), checkable=True)
        self.act_titlebar = A(T("System title bar"), self._toggle_titlebar, None,
                              ("window", "focus-top-bar-symbolic", "window-new"),
                              T("Hide the window title bar to leave more room for pages"),
                              checkable=True)
        self.act_bookbar = A(T("Bookmarks bar"), self._toggle_bookbar, "Ctrl+Shift+B",
                             ("bookmark-toolbar", "user-bookmarks-symbolic"),
                             T("Switch between: only on a new tab, always, hidden"))
        self.m_dark = self._new_menu(T("Dark mode for pages"), ("contrast", "weather-clear-night"),
                           T("Dark mode: everywhere or only on this site"))
        self.act_dark_all = QAction(icon(("globe", "applications-internet", "web-browser")), T("On everywhere"),
                                    self, checkable=True)
        self.act_dark_all.triggered.connect(lambda on: self._set_dark("on" if on else "off"))
        self.act_dark_site = QAction(icon(("view-web-browser-dom-tree", "internet-web-browser", "web-browser",
                                           "applications-internet", "globe")),
                                     T("On for this site"), self, checkable=True)
        self.act_dark_site.triggered.connect(
            lambda on: self.app.set_site_dark(self.current_host(), on))
        self.m_dark.addAction(self.act_dark_all)
        self.m_dark.addAction(self.act_dark_site)
        self.m_dark.aboutToShow.connect(self._fill_dark_menu)
        # (the toolbar's Dark mode button opens its panel since 1.1.25: show_dark_panel;
        # the menus keep this menu)
        self.act_fullscreen = A(T("Full screen"), self.toggle_fullscreen, "F11", "view-fullscreen",
                                T("Show the page on the whole screen"))
        self.act_source = A(T("Page source"), self.view_source, "Ctrl+U",
                            ("text-html", "format-text-code", "view-source"),
                            T("Show the HTML source of the page"))
        self.act_devtools = A(T("Developer tools"), lambda: self.open_devtools(), ["F12", "Ctrl+Shift+I"],
                              ("tools-report-bug", "bug-symbolic", "utilities-terminal-symbolic"),
                              T("Inspect the page, network and console"))

    def _build_history_and_bookmark_actions(self):
        """History and Bookmarks."""
        A = self._action
        self.act_reopen = A(T("Reopen closed tab"), lambda: self.reopen_tab(), "Ctrl+Shift+T", "edit-undo",
                            T("Restore the tab closed most recently"))
        self.m_closed = self._new_menu(T("Recently closed tabs"), ("edit-undo", "window-close-symbolic", "tab-close"),
                             T("The last tabs you closed: choose one to open it again"))
        self.m_closed.aboutToShow.connect(self._fill_closed)
        self.act_history = A(T("Show all history"), self.app.show_history, "Ctrl+H",
                             ("view-history", "document-open-recent-symbolic"), T("Browse and search visited pages"))
        self.act_clear = A(T("Clear browsing data…"), self.app.show_clear_data, "Ctrl+Shift+Del",
                           ("edit-clear-history", "edit-clear-all-symbolic", "edit-clear-all"),
                           T("Delete history, cookies and cache"))
        # 1.1.25, the owner's choice: History's last entry clears only the pages visited
        # (the last hour, today or all); "Clear browsing data…" stays under Privacy
        self.act_clear_recent = A(T("Clear recent history…"), self.app.show_clear_history, None,
                                  ("edit-clear-history", "edit-clear-all-symbolic", "edit-clear-all"),
                                  T("Delete the pages visited in the last hour, today or ever"))

        # --- Bookmarks
        self.act_bookmark = A(T("Bookmark this page"), self.toggle_bookmark, "Ctrl+D",
                              "bookmark-new", T("Add or remove this page from bookmarks"))
        self.act_bookmarks = A(T("Manage bookmarks"), self.app.show_bookmarks, "Ctrl+Shift+O",
                               ("bookmarks-organize", "document-edit-symbolic", "user-bookmarks-symbolic", "bookmarks"),
                               T("Edit, import and export bookmarks"))

    def _build_privacy_actions(self):
        """Privacy: the level for every site and the tools of protection."""
        A = self._action
        self.level_group = QActionGroup(self)
        for lv in LEVELS:
            a = QAction(shield_icon(lv, 16), T(LEVEL_NAMES[lv]), self, checkable=True)
            a.setData(lv)
            a.setStatusTip(T(ShieldPanel.HINTS[lv]))
            a.setToolTip(T(ShieldPanel.HINTS[lv]))
            a.triggered.connect(lambda _c=False, k=lv: self._set_global_level(k))
            self.level_group.addAction(a)
        self.act_repair = A(T("Repair this site"), self.repair_site, None,
                            ("tools-wizard", "tools-report-bug", "applications-engineering-symbolic"),
                            T("Find the protection that breaks this page and turn off only that one"))
        self.act_update_lists = A(T("Update filter lists now"), self.app.update_now, None,
                                  "view-refresh", T("Download the latest blocking rules"))
        self.act_protection_settings = A(T("Protection settings…"), lambda: self.open_settings("protection"),
                                         None, shield_icon("balanced", 16),
                                         T("How much I.K.E. protects you: the level, the connections and the warnings."))

    def _build_extension_actions(self):
        """Extensions: I.K.E.'s own, on and off (ikeextensions.py)."""
        A = self._action
        from . import ikeextensions
        self.ext_actions = {}
        for e in ikeextensions.EXTENSIONS:
            a = QAction(ikeextensions.icon(e), T(e.name), self, checkable=True)
            a.setToolTip(T(e.description))
            a.setStatusTip(T(e.description))
            a.setData(e.id)
            a.triggered.connect(lambda on, i=e.id: ikeextensions.set_on(self.app, i, on))
            self.ext_actions[e.id] = a
        self.act_manage_ext = A(T("Manage extensions…"), lambda: self.open_settings("extensions"),
                                "Ctrl+Shift+A", ("package", "plugins", "preferences-plugin", "application-x-addon"),
                                T("Switch I.K.E.'s own extensions on and off and change their options"))

    def _build_tool_and_help_actions(self):
        """Tools and Help."""
        A = self._action
        # --- Tools
        self.act_command_bar = A(T("Command bar…"), self.open_command_bar, "F2", ("system-search", "edit-find"),
                                 T("Commands, open tabs, bookmarks, history and settings in one search"))
        self.act_mute = A(T("Mute tab"), self.toggle_mute, "Ctrl+Shift+M", "audio-volume-muted",
                          T("Mute or unmute the sound of the current tab"))
        self.act_engines = A(T("Search engines…"), lambda: self.open_settings("search"), None,
                             "edit-find", T("Choose and add search engines"))

        # --- Help
        self.act_shortcuts = A(T("Keyboard shortcuts"), self.show_shortcuts, "F1",
                               ("configure-shortcuts", "preferences-desktop-keyboard"),
                               T("List the keyboard shortcuts"))
        self.act_about_qt = QAction(icon(("help-about", "dialog-information")), T("About Qt"), self)
        self.act_about_qt.triggered.connect(lambda: QMessageBox.aboutQt(self))

    def _build_menubar_and_burger(self):
        """The menu bar and the ☰ menu, made from the actions above (1.1.30, the owner's reorganisation:
        ike/menus.py says where each entry goes; no "More" any longer)."""
        from . import menus
        self.menu_skip = {"m_containers"} if self.private else set()     # a private window has no containers
        self.menubar_menus = menus.build_menubar(self, self._new_menu)
        burger, cats = menus.build_burger(self, self._new_menu, shield_icon("balanced", 16))
        self.burger_menus = cats
        # the names earlier versions (and their tests) knew the ☰ menu's parts by
        self.m_level = cats["privacy"]
        self.m_extensions = cats["extensions"]
        self.m_help_burger = cats["help"]
        self.burger = burger
        self.menu_btn.setMenu(effects.fading(burger, self.app.config))

    def _build_toolbar_button_menus(self):
        """The menus of the toolbar's buttons that have one: print, screenshot, send to device (1.1.24;
        Dark mode's and Zoom's open their panels, 1.1.25)."""
        self.m_print = self._new_menu(T("Print or save as PDF"), "document-print", None)
        self.m_print.addAction(self.act_print)
        self.m_print.addAction(self.act_pdf)
        self.act_tb_print.setMenu(self.m_print)
        # the toolbar's Screenshot (1.1.27): the same three entries as Page → Screenshot…
        self.m_tb_shot = self._new_menu(T("Screenshot"), self.act_tb_shot.icon(), None)
        for a in self.shot_actions:
            self.m_tb_shot.addAction(a)
        self.act_tb_shot.setMenu(self.m_tb_shot)
        self.m_send = self._new_menu(T("Send to device"), self.act_tb_send.icon(), None)
        self.m_send.aboutToShow.connect(self._fill_send_menu)
        self.act_tb_send.setMenu(self.m_send)

    def _build_extra_shortcuts(self):
        """Keyboard shortcuts with no menu entry."""
        A = self._action
        WA = QWebEnginePage.WebAction
        A("focus-url", self._focus_url, ["Ctrl+L", "Alt+D", "F6"])
        A("next-tab", lambda: self._cycle(1), ["Ctrl+Tab", "Ctrl+PgDown"])
        A("prev-tab", lambda: self._cycle(-1), ["Ctrl+Shift+Tab", "Ctrl+PgUp"])
        A("hard-reload", lambda: self._web(WA.ReloadAndBypassCache), ["Ctrl+Shift+R", "Ctrl+F5"])
        # Escape is only claimed while a page is full screen, so sites keep it.
        self.act_escape = A("exit-fullscreen", self._escape, ["Escape"])
        self.act_escape.setEnabled(False)
        for n in range(1, 10):
            A("tab-%d" % n, lambda _c=False, i=n: self._goto_tab(i), "Alt+%d" % n)

    # ------------------------------------------------------------------
    # layout / state
    # ------------------------------------------------------------------
    def apply_layout(self):
        """Apply configuration-dependent UI state."""
        cfg = self.app.config
        vertical = cfg["tabs_position"] == "vertical"
        chrome = not self._fullscreen_page and not self.popup
        self._apply_vtabs(vertical and chrome)
        self.htab_row.setVisible(not vertical and chrome)
        self.menuBar().setVisible(bool(cfg["show_menubar"]) and chrome)
        self._apply_toolbar()
        if not chrome and self.toolbar_mover.customising:
            self.customise_toolbar(False)
        self.act_store.setVisible(bool(cfg["experimental_extensions"]))
        self.nav.setVisible(not self._fullscreen_page)
        self.act_escape.setEnabled(self._fullscreen_page)
        self._apply_titlebar()
        self.act_vertical.setChecked(vertical)
        self.act_menubar.setChecked(bool(cfg["show_menubar"]))
        self.act_bookbar.setText(T("Bookmarks bar") + ": " + T(
            {"always": "always", "newtab": "only on a new tab", "never": "hidden"}[
                cfg["bookmarks_bar"] if cfg["bookmarks_bar"] in ("always", "newtab", "never")
                else "newtab"]))
        for a in self.level_group.actions():
            a.setChecked(a.data() == cfg["shield_level"])
        from . import ikeextensions
        ikeextensions.apply_to_window(self)
        self._fill_bookbar()
        self._update_bookbar()
        self.update_shield()

    def _update_bookbar(self):
        """Show the bookmarks bar according to its mode and the current tab."""
        mode = self.app.config["bookmarks_bar"]
        chrome = not self._fullscreen_page and not self.popup
        if mode == "always":
            want = True
        elif mode == "newtab":
            v = self.current_view()
            # a tab just opened has no address yet: the one it was asked to
            # load decides (1.1.23: the bar went away when the new tab page
            # started loading and came back a moment later, so the page
            # jumped; a site opened in a new tab showed it for a moment)
            url = (v.pending_url or v.url().toString() or v.page().requestedUrl().toString()) if v else ""
            want = url in ("", NEWTAB) and not getattr(v, "loading", False) or url == NEWTAB
        else:
            want = False
        if self.bookbar.isVisible() != (want and chrome):
            self.bookbar.setVisible(want and chrome)

    def _toggle_vertical(self):
        cfg = self.app.config
        cfg["tabs_position"] = "horizontal" if cfg["tabs_position"] == "vertical" else "vertical"
        cfg.save()
        self.app.refresh_windows()

    def _toggle_menubar(self):
        cfg = self.app.config
        cfg["show_menubar"] = not cfg["show_menubar"]
        cfg.save()
        self.app.refresh_windows()

    def _toggle_bookbar(self):
        cfg = self.app.config
        order = ["newtab", "always", "never"]
        cur = cfg["bookmarks_bar"] if cfg["bookmarks_bar"] in order else "newtab"
        cfg["bookmarks_bar"] = order[(order.index(cur) + 1) % 3]
        cfg.save()
        self.app.refresh_windows()
        self.app._notify(self.act_bookbar.text())

    def _set_dark(self, mode):
        self.app.set_dark_mode(mode, self)

    @staticmethod
    def _engine_about(blocker):
        if not blocker.native:
            return T("basic (the I.K.E. AdBlock engine could not be loaded)")
        try:
            import adblock
            name = "I.K.E. AdBlock — " + adblock.BACKEND
        except Exception:  # a native module: whatever its import raises, About must still open
            name = "adblock-rust"
        return name + "<br>" + T("Engine errors this session (let through unfiltered): %d") % blocker.errors

    @staticmethod
    def _drm_about():
        from .drm import status
        st = status()
        if not st["path"]:
            return T("DRM video (Widevine): not installed — Netflix and similar services will not play")
        origin = T("old copy, no longer updated") if st["source"] == "ike" else T("system package")
        text = T("DRM video (Widevine): %s, %s") % (st["version"] or "?", origin)
        if not os.environ.get("IKE_WIDEVINE"):
            text += " — " + T("restart I.K.E. to use it")
        return text

    def _fill_send_menu(self):
        """The toolbar's "Send to device": the devices paired with KDE Connect (1.1.24)."""
        m = self.m_send
        m.clear()
        v = self.current_view()
        url = ""
        if v is not None and not self.private:
            url = getattr(v, "pending_url", None) or v.url().toString()
        if not self.app.desktop.fill_send_menu(m, url):
            # with an icon, its text in the column of the other menus' (Oxygen drew it at the edge)
            a = m.addAction(icon(("dialog-information", "help-about")),
                            T("No device paired with KDE Connect, or no web page in this tab"))
            a.setEnabled(False)
        # where "Send to device" is switched on and off (Settings → System)
        m.addSeparator()
        m.addAction(icon(("configure", "preferences-system")), T("Desktop integration"),
                    lambda: self.open_settings("system"))

    def _fill_dark_menu(self):
        cfg = self.app.config
        v = self.current_view()
        web = bool(v) and v.url().scheme() in ("http", "https", "file")
        host = self.current_host()
        self.act_dark_all.setChecked(cfg["dark_mode"] == "on")
        self.act_dark_site.setEnabled(web and bool(host))
        self.act_dark_site.setChecked(web and self.app.shields.dark_for(host))

    def sync_dark_icon(self, url=None):
        """Show the page mode in effect for the current tab."""
        if url is None:
            view = self.current_view()
            url = view.url() if view else QUrl()
        host = url.host().lower() if url.scheme() in ("http", "https") else ""
        dark = self.app.shields.dark_for(host)
        glyph = (icon(("weather-clear-night-symbolic", "weather-clear-night")) if dark
                 else icon(("weather-clear-symbolic", "weather-clear")))
        if glyph.cacheKey() != self.act_dark.icon().cacheKey():
            # 1.1.31 (the owner): when the mode changes, the sun turns into the moon and back
            # (polish "dark_morph", with the interface's effects); a new icon theme: at once
            turned = getattr(self, "_dark_shown", None) not in (None, dark)
            self._dark_shown = dark
            polish.fade_icon(self, "dark", self.act_dark.icon() if turned else None, glyph, self.app.config,
                             self.act_dark.setIcon, ms=280, name="dark_morph", blend=polish.morph_icon,
                             every=0.06)

    def _sync_forward_icon(self):
        glyph = icon("go-next", QStyle.StandardPixmap.SP_ArrowForward)
        if glyph.cacheKey() != self.act_fwd.icon().cacheKey():
            self.act_fwd.setIcon(glyph)
        self.bookbar.refresh_arrows()

    def _set_global_level(self, level):
        cfg = self.app.config
        cfg["shield_level"] = level
        cfg.save()
        self.app.shields.apply_settings()
        self.app.refresh_windows()
        v = self.current_view()
        if v:
            v.reload()

    # ------------------------------------------------------------------
    # tabs
    # ------------------------------------------------------------------
    def _link_hovered(self, view, url):
        """The address of the link under the mouse, over the page (1.1.30)."""
        self.link_preview.show_url(url if view is self.current_view() else "")

    def current_view(self):
        if self.split is not None and self._split_active:
            return self.split
        w = self.stack.currentWidget()
        return w if isinstance(w, WebView) else None

    def all_views(self):
        return [v for views in self.workspaces.values() for v in views]

    def view_of(self, page):
        for v in self.all_views():
            if v.page() is page:
                return v
        return None

    def current_host(self):
        v = self.current_view()
        if v:
            url = v.url()                 # asked for every blocked request: once (1.1.18)
            if url.scheme() in ("http", "https"):
                return url.host().lower()
        return ""

    def _early_view(self, url):
        """The view of the window's first tab, its page asked for at once."""
        text = url if isinstance(url, str) else url.toString()
        view = WebView(self, self.profile)
        view.hide()
        if text == NEWTAB:
            view.page().set_backdrop(self.app.shields.newtab_background())
        view.setZoomFactor(self.app.config["default_zoom"])
        view.load(QUrl(url) if isinstance(url, str) else url)
        return text, view

    def _drop_early(self):
        """The page asked for while the window was built is not wanted after all."""
        early, self._early = getattr(self, "_early", None), None
        if early is not None:
            early[1].setParent(None)
            early[1].deleteLater()

    def add_tab(self, url=NEWTAB, background=False, after=None, container=None,
                group=None, lazy=False, title=None, early=True):
        """early=False: this tab leaves the page asked for while the window was built to
        another one (a restored session's tab that is not the one shown first)."""
        if self.private:
            container = None
        profile = self.app.container_profile(container) if container else self.profile
        text = url if isinstance(url, str) or url is None else url.toString()
        if early:
            early = getattr(self, "_early", None)
            if early is not None and (early[0] != text or container):
                self._drop_early()            # not the tab it was made for
                early = None
            self._early = None
        else:
            early = None
        view = early[1] if early is not None else WebView(self, profile)
        view.container = container
        view.group = group if group in self.groups else None
        view.pending_url = None
        view.saved_title = title
        view.sleeping = False
        view.last_icon = QIcon()
        view.reader = False
        view.last_active = time.time()
        view.loading = False
        view.setZoomFactor(self.app.config["default_zoom"])
        index = len(self.views)
        if after in self.views:
            index = self.views.index(after) + 1
        self._insert_view(view, index)

        page = view.page()
        view.titleChanged.connect(lambda _t, v=view: self._tab_changed(v))
        view.iconChanged.connect(lambda ic, v=view: self._icon_changed(v, ic))
        view.urlChanged.connect(lambda _u, v=view: self._url_changed(v))
        view.loadStarted.connect(lambda v=view: self._load_state(v, True))
        view.loadFinished.connect(lambda ok, v=view: self._load_finished(v, ok))
        view.loadStarted.connect(lambda v=view: self._load_began(v))
        view.loadProgress.connect(lambda pc, v=view: self._load_progress(v, pc))
        page.windowCloseRequested.connect(lambda v=view: self.close_tab(v))
        page.recentlyAudibleChanged.connect(lambda _a, v=view: self._tab_changed(v))
        page.linkHovered.connect(lambda url, v=view: self._link_hovered(v, url))
        if not self.private:
            self.app.desktop.watch_view(view)       # media controls of the desktop
        first = len(self.views) == 1
        if early is not None:
            pass                             # asked for while the window was built
        elif lazy and text and text != NEWTAB and (self._restoring or (background and not first)):
            view.pending_url = text          # loads when the tab is first shown
        elif url is not None:
            if text == NEWTAB:
                # the new tab page's colour from the first moment, before the page
                # is asked for (1.1.23: the view showed white until it painted)
                page.set_backdrop(self.app.shields.newtab_background())
            view.load(QUrl(url) if isinstance(url, str) else url)
        if not background or first:
            self.set_current(view)
            if text == NEWTAB and not self._restoring:
                self._focus_url()
        self._tab_changed(view)
        return view

    def _icon_changed(self, view, ic):
        if view.sleeping:
            return                       # keep the icon the tab had when it went to sleep
        # detach from the engine: a plain pixmap copy stays valid whatever the page does
        view.last_icon = QIcon(ic.pixmap(32, 32)) if not ic.isNull() else QIcon()
        self.site_tint.icon_changed(view)
        if not getattr(view, "loading_marked", False):
            view._icon_fade_from = getattr(view, "shown_icon", None)
        self._tab_changed(view)
        if not self.private and not ic.isNull() and view.url().scheme() in ("http", "https"):
            self.app.favicons.store(view.url().toString(), ic)

    def _insert_view(self, view, index):
        """Put an existing view into the active workspace at index."""
        self.views.insert(index, view)
        self.stack.addWidget(view)
        self.tabbar.blockSignals(True)
        self.tabbar.insertTab(index, T("New tab"))
        self.tabbar.blockSignals(False)
        self.vtabs.blockSignals(True)
        self.vtabs.insertItem(index, QListWidgetItem(T("New tab")))
        self.vtabs.blockSignals(False)

    def set_current(self, view):
        if view not in self.views:
            return
        i = self.views.index(view)
        view.last_active = time.time()
        tabmemory.shown(view)               # it may be typed in (ike/tabmemory.py)
        self.link_preview.hide()            # the link's address of the tab left
        from . import cybereffects
        lifecycle = QWebEnginePage.LifecycleState
        before = view.page().lifecycleState() if cybereffects.enabled(self.app.config, "K") else None
        cybereffects.cancel(self, "CEKQS")
        self.app.resources.wake(view)       # a tab frozen for using too much CPU
        if view.pending_url and not self._restoring:
            url, view.pending_url = view.pending_url, None
            view.load(QUrl(url))
        if view.sleeping:
            view.sleeping = False
            try:
                view.page().setLifecycleState(QWebEnginePage.LifecycleState.Active)
            except Exception:  # the engine's own call: a tab that cannot wake must still be shown
                pass
            self._tab_changed(view)
        old = self.current_view()
        if old is not None and old is not view:
            # idle from now on, not from when it was shown (1.1.18, independent
            # review: a tab looked at for half an hour was suspended at the next
            # check after the user left it)
            old.last_active = time.time()
            tabmemory.note_left(old)        # what was typed there, asked once (1.1.37)
            # its picture for the preview card is taken when the mouse comes to
            # the tabs or once its page has loaded (1.1.23); here only when it
            # has none, or its page changed since
            if getattr(old, "preview", None) is None or getattr(old, "preview_stale", True):
                from .tabpreview import capture
                capture(old)
        if view is self.split:
            self._split_active = True
        else:
            self._split_active = False
            self.stack.setCurrentWidget(view)
        for w, setter in ((self.tabbar, self.tabbar.setCurrentIndex),
                          (self.vtabs, self.vtabs.setCurrentRow)):
            w.blockSignals(True)
            setter(i)
            w.blockSignals(False)
        self._current_changed()
        if before in (lifecycle.Frozen, lifecycle.Discarded) and view.page().lifecycleState() == lifecycle.Active:
            cybereffects.tab_restored(self, i)

    def _tabbar_changed(self, i):
        if 0 <= i < len(self.views):
            self.set_current(self.views[i])

    def _vtabs_changed(self, i):
        if 0 <= i < len(self.views):
            self.set_current(self.views[i])

    def _tabbar_moved(self, src, dst):
        view = self.views.pop(src)
        self.views.insert(dst, view)
        self._rebuild(self.vtabs)

    def _vtabs_moved(self, _p, start, _end, _d, row):
        dst = row if row < start else row - 1
        view = self.views.pop(start)
        self.views.insert(dst, view)
        self._rebuild(self.tabbar)

    def _rebuild(self, widget):
        """Re-sync one tab widget with self.views after a reorder."""
        cur = self.current_view()
        widget.blockSignals(True)
        if widget is self.tabbar:
            while self.tabbar.count():
                self.tabbar.removeTab(0)
            for _ in self.views:
                self.tabbar.addTab("")
        else:
            self.vtabs.clear()
            for _ in self.views:
                self.vtabs.addItem(QListWidgetItem(""))
        widget.blockSignals(False)
        for v in self.views:
            self._tab_changed(v)
        if cur:
            self.set_current(cur)
        self._apply_groups()

    def _tab_changed(self, view):
        if view not in self.views:
            return
        i = self.views.index(view)
        url = view.url().toString()
        title = view.title() or view.saved_title or T("New tab")
        if view.pending_url:
            title = view.saved_title or view.pending_url
        elif url == NEWTAB or not url:
            title = T("New tab")
        prefix = ""
        if view.sleeping or view.pending_url:
            prefix = "💤 "
        elif view.page().isAudioMuted():
            prefix = "🔇 "
        elif view.page().recentlyAudible():
            prefix = "🔊 "
        tip = title
        g = self.groups.get(view.group) if view.group else None
        if g:
            tip += "\n" + T("Group: %s") % view.group
            members = [v for v in self.views if v.group == view.group]
            if g.get("collapsed") and members and members[0] is view:
                title = "▸ %s (%d)" % (view.group, len(members))
                prefix = ""
        if view.container:
            tip += "\n" + T("Container: %s") % view.container
        # Never ask the engine for the icon here: on a suspended (discarded) page
        # that call crashes Qt WebEngine. We keep our own copy instead.
        ic = view.last_icon
        if ic.isNull():
            ic = self.app.icon if view.url().scheme() == "ike" else plain_icon(
                ("globe", "web-browser-symbolic"), QStyle.StandardPixmap.SP_FileIcon)
        ic = view.tab_icon = tab_icon(ic, g["color"] if g else None, self.app.container_color(view.container))
        if getattr(view, "loading_marked", False):
            ic = effects.loading_icon(ic, getattr(self, "_spin_angle", 45), self.tabbar.palette())
        elif getattr(view, "unseen", False):
            ic = polish.unseen_icon(ic, self.tabbar.palette())
        # a long title fades out at the edge of the tab (tabs.TabBar.set_title)
        self.tabbar.set_title(i, prefix + title)
        self.tabbar.setTabToolTip(i, tip)
        view.audible = prefix == "🔊 "
        item = self.vtabs.item(i)
        if item:
            # sound is shown by the speaker button of the row, not in the title
            audio = {"🔇 ": "muted", "🔊 ": "on"}.get(prefix, "")
            item.setText(title if audio else prefix + title)
            item.setData(AUDIO_ROLE, audio)
            item.setToolTip(tip)
        # a new icon (the site's, or the end of the loading mark) comes in with a short fade
        old = getattr(view, "_icon_fade_from", None)
        view._icon_fade_from = None
        polish.fade_icon(self, id(view), old, ic, self.app.config, lambda icon, v=view: self._show_tab_icon(v, icon))
        self._audio_check()
        if view is self.current_view():
            self._update_title()

    def _show_tab_icon(self, view, ic):
        """Put ic on the tab of view, in both tab bars."""
        if view not in self.views:
            return
        i = self.views.index(view)
        view.shown_icon = ic
        self.tabbar.setTabIcon(i, ic)
        item = self.vtabs.item(i)
        if item:
            item.setIcon(ic)

    def _audio_check(self):
        """The speaker of a tab playing sound pulses gently, only while some tab plays."""
        timer = getattr(self, "_audio_timer", None)
        wanted = (any(getattr(v, "audible", False) for v in self.views)
                  and polish.moving(self.app.config, "audio_pulse"))
        if wanted:
            if timer is None:
                timer = self._audio_timer = QTimer(self)
                timer.timeout.connect(self._audio_tick)
            if not timer.isActive():
                timer.start(polish.AUDIO_TICK)
            return
        if timer is not None and timer.isActive():
            timer.stop()
        if self.tabbar.label_style.audio_phase is not None:
            self.tabbar.label_style.audio_phase = None
            self.vtabs.itemDelegate().audio_phase = None
            self.tabbar.update()
            self.vtabs.viewport().update()

    def _audio_tick(self):
        if not self.isVisible() or not polish.moving(self.app.config, "audio_pulse"):
            self._audio_check()
            return
        phase = (time.monotonic() % polish.AUDIO_PERIOD) / polish.AUDIO_PERIOD
        self.tabbar.label_style.audio_phase = phase
        delegate = self.vtabs.itemDelegate()
        delegate.audio_phase = phase
        for i, v in enumerate(self.views):
            if getattr(v, "audible", False):
                self.tabbar.update(self.tabbar.tabRect(i))
                item = self.vtabs.item(i)
                if item is not None:
                    self.vtabs.viewport().update(self.vtabs.visualItemRect(item))

    def close_tab(self, view):
        if view is None:
            return
        if view not in self.views:
            # tab of a workspace that is not shown
            for views in self.workspaces.values():
                if view in views:
                    views.remove(view)
                    self._destroy_view(view)
            return
        if view is self.split:
            self.unsplit()
        i = self.views.index(view)
        url = view.pending_url or view.url().toString()
        if url and url != NEWTAB and not self.private:
            # with its title, for History → Recently closed tabs (1.1.24)
            self.closed_tabs.append((url, view.title() if view.title() not in ("", url) else ""))
            del self.closed_tabs[:-25]
        self._autoclean_on_close(view)
        was_current = view is self.current_view()
        from .cybereffects import tab_closed
        tab_closed(self, i)                 # CE-T: where it was, before it goes
        item = self.vtabs.item(i)
        if item is not None and self.vtabs.isVisible():
            # the row fades out while the list changes at once (1.1.9)
            polish.ghost_out(self.vtabs.viewport(), self.vtabs.visualItemRect(item), self.app.config)
        elif self.tabbar.isVisible() and len(self.views) > 1:
            # the same for a horizontal tab (1.1.23)
            polish.ghost_out(self.tabbar, self.tabbar.tabRect(i), self.app.config, name="tab_close")
        self.views.pop(i)
        for w, remove in ((self.tabbar, lambda: self.tabbar.removeTab(i)),
                          (self.vtabs, lambda: self.vtabs.takeItem(i))):
            w.blockSignals(True)
            remove()
            w.blockSignals(False)
        self._destroy_view(view)
        if not self.views:
            others = any(self.workspaces[n] for n in self.workspaces)
            if not others and (self.popup or self.private or len(self.app.windows) > 1):
                self.close()
            else:
                self.add_tab()
            return
        if was_current:
            self.set_current(self.views[min(i, len(self.views) - 1)])
        else:
            self.set_current(self.current_view() or self.views[0])
        self._apply_groups()

    def _autoclean_on_close(self, view):
        """The broom's "clean when I close its last tab" (1.1.30, cleanpanel.py)."""
        cfg = self.app.config
        if self.private or not cfg["autoclean_sites"]:
            return
        host = view.url().host().lower() if view.url().scheme() in ("http", "https") else ""
        if not host:
            return
        from .shields import site_of
        site = site_of(host)
        if site not in cfg["autoclean_sites"]:
            return
        for win in self.app.windows:
            for v in win.all_views():
                if v is not view and site_of(v.url().host().lower()) == site:
                    return                      # another tab of the site is still open
        self.app.shields.autoclean_closed(view.page().profile(), site)

    def _destroy_view(self, view):
        self._stop_local_translation(view, restore=False)
        self.stack.removeWidget(view)
        page = view.page()
        view.setPage(None)
        page.deleteLater()
        view.deleteLater()

    def reopen_tab(self, index=-1):
        """Open a closed tab again: the last one closed (Ctrl+Shift+T), or the
        one at `index` of closed_tabs (History → Recently closed tabs)."""
        if self.closed_tabs and -len(self.closed_tabs) <= index < len(self.closed_tabs):
            self.add_tab(self.closed_tabs.pop(index)[0])

    CLOSED_SHOWN = 10        # the closed tabs listed under History → Recently closed tabs

    def _fill_closed(self):
        """History → Recently closed tabs: the last ones closed, newest first,
        with their title and the site's icon."""
        m = self.m_closed
        m.clear()
        n = len(self.closed_tabs)
        for i in range(n - 1, max(-1, n - 1 - self.CLOSED_SHOWN), -1):
            url, title = self.closed_tabs[i]
            a = self._open_action(m, url, title, site=True)
            a.triggered.disconnect()
            a.triggered.connect(lambda _c=False, u=url: self._reopen_url(u))

    def _reopen_url(self, url):
        for i in range(len(self.closed_tabs) - 1, -1, -1):
            if self.closed_tabs[i][0] == url:
                self.reopen_tab(i)
                return

    def _cycle(self, step):
        if self.views:
            i = self.views.index(self.current_view()) if self.current_view() else 0
            self.set_current(self.views[(i + step) % len(self.views)])

    def _goto_tab(self, n):
        if not self.views:
            return
        self.set_current(self.views[-1] if n == 9 else self.views[min(n, len(self.views)) - 1])

    def _tab_menu(self, index, pos):
        if index < 0 or index >= len(self.views):
            return
        view = self.views[index]
        m = QMenu(self)
        m.addAction(icon("view-refresh"), T("Reload"), view.reload)
        m.addAction(icon(("tab-duplicate", "edit-copy-symbolic")), T("Duplicate tab"),
                    lambda: self.add_tab(view.url(), after=view))
        m.addAction(icon("audio-volume-muted"),
                    T("Unmute tab") if view.page().isAudioMuted() else T("Mute tab"),
                    lambda: self.toggle_mute(view))
        m.addAction(icon("window-new"), T("Move to new window"), lambda: self._detach(view))
        if not self.private:
            self.app.desktop.add_send_menu(m, view.pending_url or view.url().toString())
        self._tab_menu_extra(m, view)
        m.addSeparator()
        m.addAction(icon(("tab-close", "window-close-symbolic")), T("Close tab"), lambda: self.close_tab(view))
        m.addAction(icon(("tab-close-other", "window-close-symbolic")), T("Close other tabs"),
                    lambda: [self.close_tab(v) for v in list(self.views) if v is not view])
        m.addAction(self.act_reopen)
        m.addSeparator()
        m.addAction(self.act_vertical)
        m.exec(pos)

    def _detach(self, view):
        url = QUrl(view.pending_url) if view.pending_url else view.url()
        self.close_tab(view)
        return self.app.new_window(private=self.private, urls=[url])

    # --- a tab dragged out of the window (1.1.24) --------------------------------
    def _tab_key(self, view):
        """The name of a tab while it is dragged (this process and the tab)."""
        return "%d:%d" % (os.getpid(), id(view))

    def _drag_picture(self, i):
        """What follows the mouse while tab i is dragged: its preview."""
        from .tabpreview import drag_picture
        view = self.views[i]
        if self.tabbar.isVisible():
            fallback = self.tabbar.grab(self.tabbar.tabRect(i))
        else:
            fallback = self.vtabs.viewport().grab(self.vtabs.visualItemRect(self.vtabs.item(i)))
        return drag_picture(view, fallback, self.palette())

    def _tear_off(self, i):
        """Tab i was pulled away from the tab bar: it follows the mouse as a
        small picture; dropped outside a tab bar, it opens in a new window
        (as in other browsers); on another window's tab bar, it moves there;
        back on its own, or with Esc, it stays."""
        if not 0 <= i < len(self.views):
            return
        from PyQt6.QtCore import QMimeData
        from PyQt6.QtGui import QDrag

        from . import tabs
        view = self.views[i]
        pm = self._drag_picture(i)
        drag = QDrag(self.tabbar)
        mime = QMimeData()
        mime.setData(tabs.TAB_MIME, self._tab_key(view).encode("ascii"))
        drag.setMimeData(mime)
        drag.setPixmap(pm)
        dpr = pm.devicePixelRatio() or 1.0
        drag.setHotSpot(QPoint(round(pm.width() / dpr / 2), 12))
        result = tabs.run_drag(drag, Qt.DropAction.MoveAction)
        if result == Qt.DropAction.IgnoreAction and not tabs.cancelled():
            self._torn(view)

    def _torn(self, view):
        """A tab dropped outside every tab bar: a new window with it (the
        only tab of a window stays: the window is already its own)."""
        if view not in self.views or len(self.views) < 2:
            return None
        win = self._detach(view)
        from PyQt6.QtGui import QCursor
        if win is not None and not win.isMaximized():
            win.move(QCursor.pos() - QPoint(win.width() // 3, 20))   # where it was dropped (X11)
        return win

    def _take_tab(self, key):
        """A tab of another window dropped on this window's tab bar: it opens
        here and closes there (only between windows of the same kind)."""
        for w in list(self.app.windows):
            for v in list(w.views):
                if w._tab_key(v) != key:
                    continue
                if w is self or w.private != self.private:
                    return
                url = QUrl(v.pending_url) if v.pending_url else v.url()
                w.close_tab(v)
                self.set_current(self.add_tab(url))
                return

    def _tab_preview_event(self, obj, event):
        """Show the picture of a tab when the mouse rests on it (instead of
        its tooltip); True when the event was used."""
        t = event.type()
        prev = getattr(self, "_preview", None)
        if t in (QEvent.Type.Leave, QEvent.Type.MouseButtonPress, QEvent.Type.Wheel,
                 QEvent.Type.Hide):
            if prev is not None:
                prev.hide_preview()
            return False
        if t not in (QEvent.Type.ToolTip, QEvent.Type.MouseMove):
            return False
        if t == QEvent.Type.MouseMove and (prev is None or not prev.isVisible()):
            return False
        pos = event.position().toPoint() if t == QEvent.Type.MouseMove else event.pos()
        if obj is self.tabbar:
            i = self.tabbar.tabAt(pos)
        else:
            item = self.vtabs.itemAt(pos)
            i = self.vtabs.row(item) if item else -1
        view = self.views[i] if 0 <= i < len(self.views) else None
        pm = getattr(view, "preview", None)
        if view is None or pm is None or view is self.current_view():
            if prev is not None:
                prev.hide_preview()
            return False
        if prev is None:
            from .tabpreview import TabPreview
            prev = self._preview = TabPreview(self)
        if t == QEvent.Type.MouseMove and prev.index == i:
            return False
        tip = self.tabbar.tabToolTip(i) or view.title()
        prev.show_for(i, pm, tip, obj.mapToGlobal(pos), view)
        return t == QEvent.Type.ToolTip

    PREVIEW_AGAIN = 1.0      # seconds: the mouse coming back to the tabs sooner takes no new picture

    def _picture_soon(self, view=None, delay=0):
        """Take the picture of the tab in view for its preview card, off the
        path of a change of tab (1.1.23): when the mouse comes to the tabs, a
        click follows a tenth of a second later or more."""
        view = view or self.current_view()
        if view is None:
            return
        timer = getattr(self, "_picture_timer", None)
        if timer is None:
            # the window's own timer: it goes with the window
            timer = self._picture_timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self._picture_now(self._picture_view))
        self._picture_view = view
        timer.start(delay)

    def _picture_now(self, view):
        self._picture_view = None
        if view is None or view not in self.views or view is not self.current_view() \
                or not self.isVisible() or getattr(view, "loading", False):
            return
        if (not getattr(view, "preview_stale", True) and getattr(view, "preview", None) is not None
                and time.monotonic() - getattr(view, "preview_at", 0) < self.PREVIEW_AGAIN):
            return
        from .tabpreview import capture
        capture(view)

    def eventFilter(self, obj, event):
        vtabs = getattr(self, "vtabs", None)       # events can come while the window is built
        if (vtabs is not None and (obj is self.tabbar or obj is vtabs.viewport())
                and event.type() == QEvent.Type.Enter and len(self.views) > 1):
            self._picture_soon()
        if (vtabs is not None and (obj is self.tabbar or obj is vtabs.viewport())
                and self._tab_preview_event(obj, event)):
            return True
        if (event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.MiddleButton
                and obj in (self.tabbar, self.vtabs.viewport())):
            pos = event.position().toPoint()
            if obj is self.tabbar:
                i = self.tabbar.tabAt(pos)
            else:
                item = self.vtabs.itemAt(pos)
                i = self.vtabs.row(item) if item else -1
            if 0 <= i < len(self.views):
                self.close_tab(self.views[i])
                return True
        if self._drag_filter(obj, event):
            return True
        if event.type() == QEvent.Type.MouseButtonDblClick and obj is self.tabbar:
            if self.tabbar.tabAt(event.position().toPoint()) < 0:
                self.add_tab()
                return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------------
    # navigation
    # ------------------------------------------------------------------
    def resolve(self, text):
        """Turn address bar input into a URL."""
        text = text.strip()
        if not text:
            return None
        cfg = self.app.config
        if " " in text:
            kw, rest = text.split(" ", 1)
            for e in cfg["search_engines"]:
                if e.get("keyword") and kw.lower() in (e["keyword"].lower(), "!" + e["keyword"].lower()):
                    return QUrl(self.app.shields.search_url(rest.strip(), e["name"]))
        if " " not in text and _URLISH.match(text):
            url = QUrl.fromUserInput(text)
            if url.isValid():
                return url
        return QUrl(self.app.shields.search_url(text))

    def navigate(self, text, typed=False):
        """typed=True: words the user typed or pasted in the address bar. Code
        there ("javascript:...") is never run: a scam that says "paste this in
        the address bar" would run it inside the site that is open, with the
        user's account. Bookmarks (bookmarklets) still run theirs."""
        url = self.resolve(text)
        if url is None:
            return
        if typed and url.scheme().lower() == "javascript":
            self.toast(T("For safety, code written in the address bar is not run."), 5000)
            return
        view = self.current_view() or self.add_tab(None)
        view.load(url)
        view.setFocus()

    def _web(self, action):
        v = self.current_view()
        if v:
            if action in (QWebEnginePage.WebAction.Copy, QWebEnginePage.WebAction.Cut):
                text = v.selectedText()      # read before a cut removes it
                v.page().triggerAction(action)
                if text:
                    v._ensure_copied(text=text)
                return
            v.page().triggerAction(action)

    def reload_or_stop(self):
        v = self.current_view()
        if not v:
            return
        if getattr(v, "loading", False):
            v.stop()
        else:
            v.reload()

    def go_home(self):
        self.navigate(self.app.config["homepage"] or NEWTAB)

    def _escape(self):
        """Esc while a page is full screen: leave full screen and free the mouse."""
        v = self.current_view()
        if v is not None and v.page().mouse_locked:
            v.page().release_pointer()
        if self._fullscreen_page:
            self._web(QWebEnginePage.WebAction.ExitFullScreen)

    def show_exclusive_notice(self, origin, kind):
        """The bubble shown for a few seconds when a site takes the whole screen
        ("fullscreen") or the mouse pointer ("mouse"), as other browsers do."""
        from PyQt6.QtWidgets import QLabel
        label = getattr(self, "_notice", None)
        if label is None:
            label = self._notice = QLabel(self)
            label.setObjectName("ikeExclusiveNotice")
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("#ikeExclusiveNotice { background: rgba(32, 33, 36, 235); color: white;"
                                " border-radius: 5px; padding: 12px 20px; }")
            f = label.font()
            f.setPointSizeF(f.pointSizeF() * 1.15)
            label.setFont(f)
            self._notice_timer = QTimer(self)
            self._notice_timer.setSingleShot(True)
            self._notice_timer.timeout.connect(label.hide)
        if kind == "fullscreen":
            text = T("%s is full screen — press Esc to exit") % origin
        else:
            text = T("%s controls the mouse pointer — press Esc to show the cursor") % origin
        label.setText(text)
        label.kind = kind
        label.adjustSize()
        self._place_notice()
        if not label.isVisible():
            polish.fade_child(label, self.app.config)
        label.show()
        label.raise_()
        QTimer.singleShot(150, self._place_notice)      # after the window went full screen
        self._notice_timer.start(4000)

    def _place_notice(self):
        label = getattr(self, "_notice", None)
        if label is None:
            return
        area = self.centralWidget().geometry() if self.centralWidget() else self.rect()
        label.move(area.x() + (area.width() - label.width()) // 2, area.y() + 24)
        label.raise_()

    def hide_exclusive_notice(self, kind):
        label = getattr(self, "_notice", None)
        if label is not None and getattr(label, "kind", None) == kind:
            label.hide()

    def _focus_url(self):
        self.urlbar.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.urlbar.selectAll()

    def open_file(self):
        path, _f = QFileDialog.getOpenFileName(self, T("Open file"))
        if path:
            self.add_tab(QUrl.fromLocalFile(path))

    def view_source(self):
        v = self.current_view()
        if v and v.url().scheme() in ("http", "https", "file"):
            self.add_tab(QUrl("view-source:" + v.url().toString()), after=v)

    def source_to_app(self, view):
        """The page's code (as the page holds it now) in the desktop's text
        editor, from a private copy (handoff.py, 1.1.24)."""
        from . import handoff

        def got(html):
            if not isinstance(html, str):
                return
            folder = handoff.temp_dir()
            self._source_n = getattr(self, "_source_n", 0) + 1
            path = folder / ("%d-%d-%s-source.txt" % (int(time.time()), self._source_n,
                                                       handoff.safe_name(view.url().host() or "page", "page")))
            try:
                fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(html)
            except OSError:
                return
            self.app.handoff.open_file(path, self)
        view.page().toHtml(got)

    def open_devtools(self, view=None):
        view = view or self.current_view()
        if not view:
            return
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        dev = QWebEngineView()
        dev.setWindowTitle(T("Developer tools") + " - " + view.title())
        dev.setWindowIcon(self.app.icon)
        dev.resize(1000, 640)
        dev.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        view.page().setDevToolsPage(dev.page())
        dev.show()
        self._devtools.append(dev)
        dev.destroyed.connect(lambda _o=None, d=dev: self._devtools.remove(d)
                              if d in self._devtools else None)

    ZOOM_STEPS = (0.3, 0.5, 0.67, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0)

    def zoom(self, direction, view=None, osd=True):
        """direction +1 / -1: one step; 0: the usual zoom. The choice is kept for
        the site (not in a private window): its pages open at that zoom again.
        osd=False: no box over the page (the zoom panel shows the value itself)."""
        v = view or self.current_view()
        if not v:
            return
        steps = self.ZOOM_STEPS
        if direction == 0:
            v.setZoomFactor(self.app.config["default_zoom"])
        else:
            cur = v.zoomFactor()
            cands = [s for s in steps if (s > cur + 0.01 if direction > 0 else s < cur - 0.01)]
            if cands:
                v.setZoomFactor(cands[0] if direction > 0 else cands[-1])
        self._remember_zoom(v)
        self._zoom_sign()
        if osd:
            self.zoom_osd(v)

    def set_zoom(self, factor, view=None):
        """The zoom panel's slider: this zoom for the page, kept for the site as zoom() keeps it."""
        v = view or self.current_view()
        if not v:
            return
        v.setZoomFactor(min(5.0, max(0.25, float(factor))))
        self._remember_zoom(v)
        self._zoom_sign()

    def zoom_osd(self, v):
        usual = self.app.config["default_zoom"]
        self.osd(T("Zoom: %d%%") % round(v.zoomFactor() * 100),
                 "zoom-out" if v.zoomFactor() < usual - 0.005 else "zoom-in")

    OSD_MS = 1200

    def osd(self, text, icon_names):
        """A quick action done (link copied, bookmark added, screenshot,
        zoom): a small box over the page with the desktop's icon and the
        text, as Plasma's on-screen display; it fades in and out in about
        OSD_MS and never takes the keyboard (1.1.24)."""
        if polish.part("toasts") and polish.part("osd"):
            from .icons import themed
            self.toast_pill.show_text(text, self.OSD_MS, themed(icon_names))
            return
        self.toast(text, 1500)

    def toast(self, text, ms=1800):
        """A short message for the user: in a pill over the page (polish.py), or the status bar."""
        if polish.part("toasts"):
            self.toast_pill.show_text(text, ms)
            return
        self.statusBar().showMessage(text, ms)
        self.statusBar().show()
        QTimer.singleShot(ms + 100, self._hide_status)

    def open_command_bar(self):
        if not self.ext_on("commandbar"):
            return None
        from . import palette
        return palette.open_bar(self)

    def open_window(self):
        """File → New window; CE-U: a light runs once round its border, once it is drawn."""
        from .cybereffects import later
        later(self.app.new_window(), self.app.config, "U", 200)

    def show_site_info(self):
        """The panel of the site in the current tab, under the lock."""
        v = self.current_view()
        if not v or v.url().scheme() not in ("http", "https"):
            return
        self.site_info_menu.popup(self.urlbar.mapToGlobal(self.urlbar.rect().bottomLeft()))

    def _remember_zoom(self, view):
        cfg = self.app.config
        url = view.url()
        host = url.host().lower()
        if self.private or not host or url.scheme() not in ("http", "https"):
            return
        sites = cfg["site_zoom"] if isinstance(cfg["site_zoom"], dict) else {}
        factor = view.zoomFactor()
        if abs(factor - cfg["default_zoom"]) < 0.005:
            sites.pop(host, None)
        else:
            sites[host] = round(factor, 3)
        cfg["site_zoom"] = sites
        cfg.save()

    def _site_zoom(self, view):
        """A page of another site: the zoom chosen for that site, or the usual one."""
        host = view.url().host().lower()
        if host == getattr(view, "_zoom_host", None):
            return
        view._zoom_host = host
        cfg = self.app.config
        sites = cfg["site_zoom"] if isinstance(cfg["site_zoom"], dict) else {}
        want = sites.get(host, cfg["default_zoom"]) if host else cfg["default_zoom"]
        try:
            want = min(5.0, max(0.25, float(want)))
        except (TypeError, ValueError):
            want = cfg["default_zoom"]
        if abs(view.zoomFactor() - want) > 0.001:
            view.setZoomFactor(want)

    def _zoom_sign(self):
        """The sign in the address field while the page is not at its usual zoom."""
        v = self.current_view()
        usual = self.app.config["default_zoom"]
        factor = v.zoomFactor() if v else usual
        away = polish.part("zoom_mark") and abs(factor - usual) > 0.005
        act = self.urlbar.zoom_act
        if away:
            SP = QStyle.StandardPixmap
            act.setIcon(icon("zoom-in" if factor > usual else "zoom-out",
                             SP.SP_ArrowUp if factor > usual else SP.SP_ArrowDown))
            act.setToolTip("%s\n%s (Ctrl+0)" % (T("Zoom: %d%%") % round(factor * 100), T("Actual size")))
        act.setVisible(away)

    def toggle_mute(self, view=None):
        v = view if isinstance(view, WebView) else self.current_view()
        if v:
            v.page().setAudioMuted(not v.page().isAudioMuted())
            self._tab_changed(v)

    def _full_screen(self, on):
        """Full screen put on or taken off, the rest of the window's state left under it: a maximized
        window is maximized again afterwards, put back by the window system itself. (showFullScreen()
        drops "maximized", and showMaximized() asked while in full screen is not kept on Wayland: a
        maximized window came back small from a video's full screen, the owner.)"""
        state, full = self.windowState(), Qt.WindowState.WindowFullScreen
        self.setWindowState(state | full if on else state & ~full)

    def toggle_fullscreen(self):
        self._full_screen(not self.isFullScreen())

    def set_page_fullscreen(self, on):
        """A page (a video) takes the whole screen, or gives it back: the window goes back to what it
        was before. A window already in full screen (F11) stays so (the owner: it followed the video
        out of full screen)."""
        self._fullscreen_page = on
        if on:
            self._page_found_full = self.isFullScreen()
        if not self._page_found_full:
            self._full_screen(on)
        self.apply_layout()

    # ------------------------------------------------------------------
    # page signals
    # ------------------------------------------------------------------
    def _current_changed(self):
        v = self.current_view()
        self._focus_translation_tab()
        if v is not None and getattr(v, "unseen", False):
            v.unseen = False
            self._tab_changed(v)
        if v is not None and getattr(v, "loading", False):
            self.loading_line.set_state(True, getattr(v, "progress", 0), getattr(v, "loading_since", None))
        else:
            self.loading_line.hide()
        self.sync_urlbar()
        self._update_title()
        self._update_nav()
        self.update_shield()
        self._update_bookbar()
        self.lookalike_bar.show_for(v)
        self.secure_bar.show_for(v)
        self.sync_interference()
        self.site_tint.update(v)
        if self.findbar.isVisible():
            self.findbar.close_bar()

    def _update_title(self):
        v = self.current_view()
        title = v.title() if v else ""
        if not title or (v and v.url().toString() == NEWTAB):
            title = T("New tab")
        suffix = APP_NAME + (" (" + T("Private") + ")" if self.private else "")
        self.setWindowTitle("%s — %s" % (title, suffix))

    def _update_nav(self):
        v = self.current_view()
        h = v.history() if v else None
        self.act_back.setEnabled(bool(h and h.canGoBack()))
        self.act_fwd.setEnabled(bool(h and h.canGoForward()))
        loading = bool(v and getattr(v, "loading", False))
        SP = QStyle.StandardPixmap
        new = icon("process-stop", SP.SP_BrowserStop) if loading else icon("view-refresh", SP.SP_BrowserReload)
        self.act_reload.setText(T("Stop") if loading else T("Reload"))
        changed = getattr(self, "_reload_shows_stop", None) not in (None, loading)
        self._reload_shows_stop = loading
        # Reload and Stop change with a short fade; otherwise the icon is simply set again
        polish.fade_icon(self, "reload", self.act_reload.icon() if changed else None, new, self.app.config,
                         self.act_reload.setIcon, ms=140, name="reload_fade")

    def sync_urlbar(self):
        v = self.current_view()
        url = v.url() if v else QUrl()
        text = url.toDisplayString()
        if text == NEWTAB or url.scheme() == "ike":
            text = ""
        if not self.urlbar.hasFocus() or not self.urlbar.isModified():
            self.urlbar.setText(text)
            self.urlbar.setCursorPosition(0)
        SP = QStyle.StandardPixmap
        scheme = url.scheme()
        if scheme == "https":
            self.urlbar.lock.setIcon(icon(("object-locked", "channel-secure-symbolic"), SP.SP_DialogYesButton))
            self.urlbar.lock.setToolTip(T("Secure connection (HTTPS)"))
        elif scheme == "http":
            self.urlbar.lock.setIcon(icon("security-low", SP.SP_MessageBoxWarning))
            self.urlbar.lock.setToolTip(T("Connection is not encrypted"))
        else:
            self.urlbar.lock.setIcon(plain_icon(("globe", "web-browser-symbolic"), SP.SP_FileIcon))
            self.urlbar.lock.setToolTip("")
        self.urlbar.set_not_secure(is_not_secure(url))
        from .extensions import store_id
        self.store_act.setVisible(bool(store_id(url.toString()))
                                  and bool(self.app.config["experimental_extensions"]))
        self._zoom_sign()
        from . import quietperms
        quietperms.sign(self)            # a site's question waiting in the address bar (1.1.24)
        marked = bool(v) and self.app.storage.is_bookmarked(url.toString())
        if not polish.popping(self, "star"):
            # 1.1.25: a page already bookmarked shows the filled bookmark (Breeze's
            # bookmarks-bookmarked, I.K.E.'s own drawing of it where the theme has none)
            self.act_tb_bookmark.setIcon(icon("bookmarks-bookmarked" if marked else "bookmark-new",
                                              SP.SP_DialogApplyButton if marked else SP.SP_DialogOpenButton))
        self.act_tb_bookmark.setToolTip(T("Remove bookmark") if marked else T("Bookmark this page"))
        self.act_tb_translate.setVisible(self.ext_on("translate"))
        self.act_tb_translate.setEnabled(scheme in ("http", "https"))
        self._update_translation_button()
        self.sync_engine()
        self.sync_dark_icon(url)
        self._sync_forward_icon()

    def refresh_lookalike(self):
        """Settings changed (Sosia on or off, sites marked as fine, site tint):
        look at the page in front again."""
        from .lookalikebar import check_view
        v = self.current_view()
        if v is not None:
            v.lookalike_host = None
            check_view(self.app.config, v)
            if self.app.config["site_tint"] and getattr(v, "site_colour", None) is None \
                    and not getattr(v, "loading", False):
                self.site_tint.page_loaded(v)
        self.lookalike_bar.show_for(v)
        self.secure_bar.show_for(v)
        self.sync_interference()
        self.site_tint.update(v)

    def _url_changed(self, view):
        view.preview_stale = True              # another page: a new picture for its card
        self._site_zoom(view)
        from .lookalikebar import check_view
        check_view(self.app.config, view)            # Sosia (1.1.14)
        self.app.revocation.page(self, view)         # a revoked certificate (1.2.0): warned after, never waited for
        host = view.url().host().lower()
        if getattr(view, "lookalike", None) and host not in self.app.shields.workers_out_hosts():
            # a lookalike: the site's own workers stay out there (1.1.32);
            # the request check already knows, fingerprint.js from now on
            self.app.shields.lookalike_of(host)
            self.app.shields.apply_settings()
        if getattr(view, "site_colour_host", None) != host:
            view.site_colour_host = host             # another site: its own colour comes with it
            view.site_colour = None
        self.translate_always(view)                  # a site the user has always translated (1.1.33)
        if view is self.current_view():
            self.lookalike_bar.show_for(view)
            self.secure_bar.show_for(view)
            self.sync_interference()
            self.site_tint.update(view)
            self._update_bookbar()
            self.urlbar.setModified(False)
            self.sync_urlbar()
            self._update_nav()
            self.update_shield()
        self._tab_changed(view)

    def _own_page_loading(self):
        """The page in front is one of I.K.E.'s own (ike:): it loads at once
        and shows no loading line (1.1.23)."""
        v = self.current_view()
        if v is None:
            return False
        page = v.page()
        return getattr(page, "nav_scheme", None) == "ike" if page is not None else False

    def _load_state(self, view, loading):
        view.loading = loading
        if loading:
            view.preview_stale = True
        else:
            view.progress = 100
        self._loading_mark(view, loading)
        if view is self.current_view():
            self._update_nav()
            self._update_bookbar()
            self.loading_line.set_state(loading, getattr(view, "progress", 0))
            cardlight.redraw_later(self)          # the owner: the toolbar turned black as pages loaded

    # the mark on the tab of a page that is loading (see effects.py)
    MARK_AFTER = 0.25            # seconds: pages that load at once show no mark
    MARK_TURNS_FOR = 30          # seconds: after that the mark stays, but still

    def _loading_mark(self, view, loading):
        view.loading_since = time.monotonic() if loading else None
        if loading:
            timer = getattr(self, "_spin", None)
            if timer is None:
                timer = self._spin = QTimer(self)
                timer.timeout.connect(self._spin_step)
                self._spin_angle = 45
            if not timer.isActive():
                timer.start(effects.SPIN_MS if effects.on(self.app.config) else 250)
        elif getattr(view, "loading_marked", False):
            view.loading_marked = False
            view._icon_fade_from = getattr(view, "shown_icon", None)     # the mark fades into the icon
            self._tab_changed(view)

    def _spin_step(self):
        """Show or turn the mark of the tabs that are loading; stop when there is nothing to do."""
        turning = effects.on(self.app.config)
        now = time.monotonic()
        again = False
        if turning:
            self._spin_angle = (self._spin_angle + effects.SPIN_STEP) % 360
        for view in self.views:
            since = getattr(view, "loading_since", None)
            if since is None or not getattr(view, "loading", False):
                continue
            marked = getattr(view, "loading_marked", False)
            turns = turning and now - since < self.MARK_TURNS_FOR
            if now - since < self.MARK_AFTER:
                again = True
                continue
            if marked and not turns:
                continue
            again = again or turns
            view.loading_marked = True
            base = getattr(view, "tab_icon", None)
            if base is None:
                continue
            ic = effects.loading_icon(base, self._spin_angle, self.tabbar.palette())
            self._show_tab_icon(view, ic)
        if not again:
            self._spin.stop()

    def _load_progress(self, view, percent):
        view.progress = percent
        if view is self.current_view() and getattr(view, "loading", False):
            self.loading_line.set_state(True, percent, getattr(view, "loading_since", None))

    def _load_began(self, view):
        """A new main page: its own green confirmation, at most one (1.1.32)."""
        view._ike_loads = getattr(view, "_ike_loads", 0) + 1
        view._ike_translation_available = False
        if view is self.current_view():
            self._update_translation_button()
            self.shield_btn.interference.cancel_confirm()

    def _load_finished(self, view, ok):
        self._load_state(view, False)
        self._detect_translation_language(view, ok)
        if ok and view is self.current_view():
            # the green confirmation: a moment later, once the checks of this
            # page have spoken (a worker refused just after the load...)
            n = getattr(view, "_ike_loads", 0)
            QTimer.singleShot(self.CONFIRM_AFTER_MS, lambda v=view, n=n: self._confirm(v, n))
        elif not ok and view is self.current_view():
            self.shield_btn.interference.cancel_confirm()
        if ok:
            self.site_tint.page_loaded(view)
        if ok and view is self.current_view():
            from .cybereffects import secure
            secure(self, view)
        if ok and view.url().scheme() == "ike":
            self.app.push_weather(view)
        if ok and not self.private:
            self.app.storage.add_visit(view.url().toString(), view.title())
            if self.app.config["autoclean_pending"] and view.url().scheme() in ("http", "https"):
                from .shields import site_of
                self.app.shields.autoclean_done(site_of(view.url().host().lower()))
        if ok:
            view.reader = False
            if self.app.config["dark_pdf"]:
                from .webview import dark_pdf
                dark_pdf(view, True)
        if (ok and view is not self.current_view() and view in self.views
                and view.url().scheme() in ("http", "https") and polish.part("tab_unseen")):
            view.unseen = True                  # a dot on its tab until it is opened (1.1.9)
            self._tab_changed(view)
        if view is self.current_view():
            self.update_shield()
            self._picture_soon(view, self.PICTURE_AFTER_LOAD)

    PICTURE_AFTER_LOAD = 600     # ms: the picture for the preview card, once the page has settled

    def _hide_status(self):
        self.statusBar().clearMessage()
        self.statusBar().hide()

    def _status_said(self, text):
        """The status bar is seen only while it says something (1.1.44): once its message
        is gone it hides, and a button still ready to be moved gets its hint back."""
        if text:
            return
        if self._toolbar_hint:
            self.statusBar().showMessage(self._toolbar_hint)
        else:
            self.statusBar().hide()

    def sync_engine(self):
        """The icon and the tooltip of the engine button: the default engine."""
        e = self.app.config.engine()
        self.engine_btn.setIcon(self.app.engine_icon(e))
        self.engine_btn.setToolTip("%s: %s" % (T("Default search engine"), e["name"]))

    def _fill_engine_menu(self):
        m = self.engine_menu
        m.clear()
        cfg = self.app.config
        current = cfg.engine()["name"]
        group = QActionGroup(m)
        group.setExclusive(True)
        for e in cfg["search_engines"]:
            a = m.addAction(self.app.engine_icon(e), e["name"].replace("&", "&&"))
            a.setCheckable(True)
            a.setChecked(e["name"] == current)
            if e["name"] == current:          # the one in use stands out, also where the tick is faint
                f = a.font()
                f.setBold(True)
                a.setFont(f)
            group.addAction(a)
            a.triggered.connect(lambda _c=False, name=e["name"]: self.app.set_engine(name))

    def fit_shield_menu(self, place=True):
        """The shield's panel as tall as its content, but never past the bottom of the
        screen: there it scrolls. place: the open menu is resized and kept on the screen."""
        self._fit_panel(self.shield_panel, self.shield_scroll, self.shield_menu, self.shield_wa,
                        self.shield_btn, place)

    def _fit_panel(self, panel, scroll, menu, wa, anchor, place=True):
        """A panel in its popup (the shield's, the dark mode's): as tall as its content,
        never past the bottom of the screen, where it scrolls."""
        from PyQt6.QtGui import QActionEvent
        panel.adjustSize()
        want = panel.sizeHint().expandedTo(panel.minimumSize())
        screen = anchor.screen() or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        top = (menu.geometry().top() if menu.isVisible()
               else anchor.mapToGlobal(QPoint(0, anchor.height())).y())
        room = area.bottom() - max(area.top(), top) - 16
        height = min(want.height(), max(220, room))
        bar = scroll.verticalScrollBar().sizeHint().width() if height < want.height() else 0
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded if bar
                                          else Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedSize(want.width() + bar, height)
        # the menu measures its items again (it keeps the old size of the panel otherwise)
        QCoreApplication.sendEvent(menu, QActionEvent(QEvent.Type.ActionChanged, wa))
        if place and menu.isVisible():
            size = menu.sizeHint()
            g = menu.geometry()
            x = min(max(area.left(), g.right() + 1 - size.width()), area.right() + 1 - size.width())
            y = min(g.top(), area.bottom() + 1 - size.height())
            menu.setGeometry(x, max(area.top(), y), size.width(), size.height())

    def show_shield_menu(self):
        """The shield's panel, under the shield, its right edge at the shield's."""
        b = self.shield_btn
        menu = self.shield_menu
        self.fit_shield_menu(place=False)
        x = max(0, b.width() - menu.sizeHint().width())
        menu.popup(b.mapToGlobal(QPoint(x, b.height())))

    # --- the panels of the toolbar's buttons (1.1.25: dark mode, zoom, downloads) ----
    def _panel_popup(self, key, factory):
        """The popup of a toolbar button's panel (panelkit.py), made the first time it
        opens (nothing of it exists, or runs, before). key names it ("dark", "zoom",
        "downloads"); factory(window) makes the panel, whose refresh() shows the
        settings as they are each time it opens and whose optional commit() keeps
        what is still waiting when it closes. Returns (menu, panel, scroll, action)."""
        popups = self.__dict__.setdefault("_panels", {})
        if key not in popups:
            from PyQt6.QtWidgets import QScrollArea
            menu = polish.round_menu(QMenu(self))
            panel = factory(self)
            scroll = QScrollArea(self)
            scroll.setObjectName("ike_%s_scroll" % key)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidgetResizable(True)
            scroll.setWidget(panel)
            scroll.viewport().setAutoFillBackground(False)
            panel.setAutoFillBackground(False)
            wa = QWidgetAction(menu)
            wa.setDefaultWidget(scroll)
            menu.addAction(wa)
            menu.aboutToShow.connect(lambda k=key, p=panel: self._panel_shown(k, p))
            if hasattr(panel, "commit"):
                menu.aboutToHide.connect(panel.commit)      # a value still waiting is kept
            if hasattr(panel, "closed"):
                menu.aboutToHide.connect(panel.closed)
            menu.aboutToHide.connect(lambda k=key: self.__dict__.setdefault("_panel_hidden_at", {})
                                     .__setitem__(k, time.monotonic()))
            effects.fading(menu, self.app.config)
            popups[key] = (menu, panel, scroll, wa)
        return popups[key]

    def _panel_shown(self, key, panel):
        """The panel's menu is about to show: the panel as things are now, at
        its size. _show_panel has just done both for this opening (it needs
        the size to place the menu): not a second time (1.1.44; the broom's
        panel counted the site's data twice each time it opened)."""
        if self.__dict__.get("_panel_fresh") != key:
            panel.refresh()
            self.fit_panel(key, place=False)

    PANEL_ACTIONS = {"dark": "act_dark", "zoom": "act_tb_zoom", "downloads": "act_downloads",
                     "clean": "act_tb_clean", "translate": "act_tb_translate"}

    def _panel_anchor(self, key):
        """The panel's button, or » when it did not fit in the toolbar, or the menu."""
        b = self.nav.widgetForAction(getattr(self, self.PANEL_ACTIONS[key]))
        if b is not None and b.isVisible():
            return b
        return self.more_btn if self.more_btn.isVisible() else self.menu_btn

    def fit_panel(self, key, place=True):
        popup = self.__dict__.get("_panels", {}).get(key)
        if popup is not None:
            menu, panel, scroll, wa = popup
            self._fit_panel(panel, scroll, menu, wa, self._panel_anchor(key), place)

    def _show_panel(self, key, factory):
        """A panel under its button, its right edge at the button's (a button on the
        left of the toolbar: its left edge). The click on the button that has just
        closed it leaves it closed."""
        b = self._panel_anchor(key)
        hidden = self.__dict__.get("_panel_hidden_at", {}).get(key, -9.0)
        if time.monotonic() - hidden < 0.3 and b.rect().contains(b.mapFromGlobal(QCursor.pos())):
            return None
        menu, panel, _scroll, _wa = self._panel_popup(key, factory)
        panel.refresh()
        self.fit_panel(key, place=False)
        x = b.width() - menu.sizeHint().width()
        area = (b.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        if b.mapToGlobal(QPoint(x, 0)).x() < area.left():
            x = 0
        self._panel_fresh = key
        try:
            menu.popup(b.mapToGlobal(QPoint(x, b.height())))
        finally:
            self._panel_fresh = None
        return menu

    def panel_of(self, key):
        """(menu, panel) of a panel that has been opened, or (None, None)."""
        popup = self.__dict__.get("_panels", {}).get(key)
        return (popup[0], popup[1]) if popup is not None else (None, None)

    # the dark mode panel: the I.K.E. Dark Engine's (darkenginepanel.py, 1.1.28;
    # since 1.1.30 the only one: with Chromium's own dark mode its look is greyed)
    @staticmethod
    def _dark_factory(win):
        from .darkenginepanel import EnginePanel
        return EnginePanel(win)

    def dark_popup(self):
        """The popup of the Dark mode button, made the first time it opens."""
        if self.dark_menu is None:
            menu, panel, scroll, wa = self._panel_popup("dark", self._dark_factory)
            self.dark_menu, self.dark_panel, self.dark_scroll, self.dark_wa = menu, panel, scroll, wa
        return self.dark_menu

    def show_dark_panel(self, *_):
        """The dark mode panel under its button."""
        self.dark_popup()
        self._show_panel("dark", self._dark_factory)

    # the zoom panel (zoompanel.py)
    @staticmethod
    def _zoom_factory(win):
        from .zoompanel import ZoomPanel
        return ZoomPanel(win)

    def show_zoom_panel(self, *_):
        """The zoom panel under the toolbar's Zoom button: it stays open while the
        zoom is changed."""
        return self._show_panel("zoom", self._zoom_factory)

    # the translate panel (translatepanel.py, 1.1.33)
    @staticmethod
    def _translate_factory(win):
        from .translatepanel import TranslatePanel
        return TranslatePanel(win)

    def show_translate_panel(self, *_):
        """The translate panel under the fixed Translate button."""
        self._update_translation_button()  # a click opens the panel; the document owns the check
        return self._show_panel("translate", self._translate_factory)

    # the downloads panel (downloadpanel.py)
    @staticmethod
    def _downloads_factory(win):
        from .downloadpanel import DownloadsPanel
        return DownloadsPanel(win)

    def show_downloads_panel(self, *_):
        """The downloads panel under the toolbar's Downloads button (Ctrl+J). Opening
        it is seeing the finished downloads: the green ring goes, as it did when the
        downloads window was opened."""
        self.app.downloads_seen()
        return self._show_panel("downloads", self._downloads_factory)

    def open_dark_settings(self):
        """Settings → Extensions, at the dark mode of pages (1.1.48: from Web pages)."""
        dlg = self.open_settings("dark")
        target = getattr(dlg, "dark", None)
        if target is None:
            return dlg

        def reveal():
            try:
                area = target.parentWidget()
                while area is not None and not hasattr(area, "ensureWidgetVisible"):
                    area = area.parentWidget()
                if area is not None:
                    area.ensureWidgetVisible(target, 50, 80)
                target.setFocus(Qt.FocusReason.OtherFocusReason)
            except RuntimeError:
                pass
        QTimer.singleShot(0, reveal)
        return dlg

    SHIELD_EVERY_MS = 100

    def _blocked(self, host):
        """Something was blocked on `host`. A page full of ads blocks dozens
        of things in a second: the shield's number is redrawn at most ten
        times a second (each redraw also lays out the address bar again), and
        it always ends on the exact count (1.1.17)."""
        if getattr(self, "_shield_due", False) and self.shield_pulse.resting():
            return               # already on its way, and the ring cannot open again yet (1.1.18)
        if host == self.current_host():
            if not getattr(self, "_shield_due", False):
                self._shield_due = True
                QTimer.singleShot(self.SHIELD_EVERY_MS, self._shield_now)
            self.shield_pulse.fire()

    def _shield_now(self):
        self._shield_due = False
        self.update_shield()

    def update_shield(self):
        host = self.current_host()
        cfg = self.app.config
        level = cfg.level_for(host) if host else cfg["shield_level"]
        n = self.app.shields.total(host) if host else 0
        shown = getattr(self, "_shield_shown", None)
        if shown != level:
            new = shield_icon(level, grow=TOOLBAR_SHIELD_GROW, letter=TOOLBAR_LETTER)
            if shown is None:
                self.shield_btn.setIcon(new)
            else:
                # Another level: the icon fades into the new one (1.1.9); 1.1.31 (the owner): the
                # octagon turns half a turn, as a coin, and shows the new level on its other side
                if polish.moving(cfg, "shield_flip"):
                    polish.fade_icon(self, "shield", self.shield_btn.icon(), new, cfg, self.shield_btn.setIcon,
                                     ms=340, name="shield_flip", blend=polish.flip_icon, every=0.06)
                else:
                    polish.fade_icon(self, "shield", self.shield_btn.icon(), new, cfg, self.shield_btn.setIcon,
                                     ms=260, name="shield_fade")
            self.m_level.setIcon(shield_icon(level, 16))
            tip = T("I.K.E. Shield: choose the protection level")
            self.shield_btn.setToolTip("%s — %s" % (tip, T(LEVEL_NAMES[level])))
        self._shield_shown = level
        self.shield_btn.set_level(level)
        text = str(n) if n and level != "off" else ""
        if text != self.shield_btn.text():
            self.shield_btn.setText(text)
            self.urlbar.place_end()          # wider or narrower: the text stops before it (1.1.10)
        self.shield_count.count(n if level != "off" else 0, (id(self.current_view()), host))
        from .cybereffects import tracker_blocked
        tracker_blocked(self, n if level != "off" else 0, (id(self.current_view()), host))
        if self.shield_menu.isVisible():
            self.shield_panel.count.setText(str(n))
        self.sync_interference()

    # --- I.K.E. Interference (1.1.32) ------------------------------------------
    # The sources, by precedence: a safety warning in effect (red, securebar.
    # danger_of: it only reads the warnings, never shows or hides one), then
    # the diagnosis of the site in view (incompat.py: orange or yellow). The
    # page cannot set either: the warnings and the request check are I.K.E.'s.
    DANGER_TEXT = {
        "cert": _t("Danger: the certificate of this site is not valid, so the connection may not be private."),
    }
    CONFIRM_TEXT = _t("I.K.E. found nothing wrong while loading this page. This does not prove the site is safe.")
    DANGER_ANY = _t("Danger: I.K.E. found a real risk for your safety on this site. Read the warning above the page.")
    FINDING_TEXT = {
        "attention": _t("A protection may interfere with some features of this site."),
        "serious": _t("A protection may stop this site from working properly. Use “Repair this site”."),
    }

    def interference_state(self, view=None):
        """(state, text) of the octagon for `view` (default: the tab in front):
        state "danger", "serious", "attention" or None, text a source text."""
        from .securebar import danger_of
        v = self.current_view() if view is None else view
        if v is None:
            return None, ""
        kind = danger_of(v)
        if kind is not None:
            return "danger", self.DANGER_TEXT.get(kind, self.DANGER_ANY)
        f = self.app.diagnosis.finding(v)
        host = self.current_host() if view is None else v.url().host().lower()
        if f is not None and f.host == host and self.app.config.level_for(host) != "off":
            return f.severity, self.FINDING_TEXT[f.severity]
        return None, ""

    def sync_interference(self):
        anim = getattr(getattr(self, "shield_btn", None), "interference", None)
        if anim is None:
            return
        v = self.current_view()
        state, text = self.interference_state()
        # the end fades out only when this very site works again (not another
        # tab, not another site): the diagnosis says why its finding ended
        fade = (state is None and anim.state in ("attention", "serious") and v is not None
                and getattr(self, "_interference_view", None) is v
                and self.app.diagnosis.ended(v) == "resolved")
        if getattr(self, "_interference_view", None) is not v:
            anim.cancel_confirm()               # another tab in front: its green is not this one's
        self._interference_view = v
        if state is None and anim.confirming():
            text = self.CONFIRM_TEXT
        anim.set_state(state, fade=fade)
        anim._run()                             # the effects may have come back on (the review)
        level = self._shield_shown or self.app.config["shield_level"]
        tip = "%s — %s" % (T("I.K.E. Shield: choose the protection level"), T(LEVEL_NAMES[level]))
        if text:
            tip = T(text) + "\n" + tip
        if self.shield_btn.toolTip() != tip:
            self.shield_btn.setToolTip(tip)
            # not by colour alone: the same words for screen readers
            self.shield_btn.setAccessibleDescription(T(text) if text else "")
        if self.shield_menu.isVisible():
            self.shield_panel.show_diagnosis()

    CONFIRM_AFTER_MS = 500        # after the load, before the green confirmation
    CONFIRM_REST_S = 30.0         # the same site in the same tab: not again before this
    CONFIRM_TAB_REST_S = 10.0     # any site in the same tab: not again before this

    def confirm_due(self, view, load_no=None):
        """May the green confirmation play for the page in `view` now? Only for
        the tab in front, once per main page, after a load that succeeded, with
        nothing to say (no danger, no incompatibility, nothing the diagnosis
        still looks at), protection on and no exception on the site (the
        green must not suggest that every protection is on when some are
        off), over a secure connection. It says nothing more than that."""
        from .securebar import danger_of
        try:
            if view is None or view is not self.current_view() or not self.isVisible() or self.isMinimized():
                return False
            if load_no is not None and getattr(view, "_ike_loads", 0) != load_no:
                return False                    # another page meanwhile (a fast click, a redirect)
            if getattr(view, "loading", False) or getattr(view, "_ike_confirmed", None) == view._ike_loads:
                return False
            url = view.url()
        except (RuntimeError, AttributeError):
            return False
        host = url.host().lower()
        if url.scheme() not in ("http", "https") or not host or is_not_secure(url):
            return False
        cfg = self.app.config
        level = cfg.level_for(host)
        if level == "off" or LEVELS.index(level) < LEVELS.index(cfg["shield_level"]):
            return False
        if self.site_has_exception(host):
            return False
        if danger_of(view) is not None or self.interference_state(view)[0] is not None:
            return False
        if self.app.shields.worker_danger(host):
            return False                        # a page of a warning the user went through: never green
        if self.app.shields.workers_ran(host, self.private) and cfg.site_opt(host, "workers") is not True:
            # Kontrol: the site's own workers that cannot be protected ran in
            # this session (its service and shared workers live on): the
            # protection is not whole there, so no green (2026-11-28)
            return False
        if not self.app.diagnosis.settled(view):
            return False
        now = time.monotonic()
        last = getattr(view, "_ike_confirmed_site", None)
        if last and last[0] == host and now - last[1] < self.CONFIRM_REST_S:
            return False                        # a web app reloading itself: once is enough
        if now - getattr(view, "_ike_confirmed_at", -1e9) < self.CONFIRM_TAB_REST_S:
            return False                        # two sites sending the tab to each other (the review)
        return True

    # the overrides that leave a protection off on a site (1.1.32: the green
    # must not suggest that every protection is on when some are off)
    # ("workers" False is the levels' own default since the owner's decision;
    # a repair that turned off the user's block is in "repaired")
    EXCEPTION_KEYS = ("ads", "fp", "https", "webrtc", "consent", "params")

    def site_has_exception(self, host):
        """Is a protection turned off on `host`, by a repair or by hand, on
        the host or on a parent it inherits from (site_opt's own rule)?"""
        from . import repair
        cfg = self.app.config
        if repair.repaired(cfg, host):
            return True
        if cfg.site_opt(host, "cookies") == "allow":
            return True
        return any(cfg.site_opt(host, k) is False for k in self.EXCEPTION_KEYS)

    # in I.K.E.'s own world (the page cannot answer it): is the page in the
    # hands of a service worker? At Kontrol and Maximum no service worker of a
    # site's file has the protection; one registered before (at a lower level,
    # in an earlier session) still serves the page it was started for, as the
    # engine keeps a page's controller until it is left (fingerprint.js
    # unregisters it at Maximum, Qt cannot stop it at once): no green there
    SW_CONTROLLER_JS = "!!(navigator.serviceWorker && navigator.serviceWorker.controller)"

    def _confirm(self, view, load_no, checked=False):
        if not self.confirm_due(view, load_no):
            return
        if not checked:
            try:
                level = rank(self.app.config.level_for(view.url().host().lower()))
            except RuntimeError:
                return
            if level >= 3:
                from PyQt6.QtWebEngineCore import QWebEngineScript
                try:
                    view.page().runJavaScript(
                        self.SW_CONTROLLER_JS, QWebEngineScript.ScriptWorldId.ApplicationWorld,
                        lambda r, v=view, n=load_no: None if r is not False else self._confirm(v, n, True))
                except RuntimeError:
                    pass
                return
        if self.shield_btn.interference.confirm():
            view._ike_confirmed = load_no
            view._ike_confirmed_site = (view.url().host().lower(), time.monotonic())
            view._ike_confirmed_at = time.monotonic()
            self.sync_interference()

    def _diagnosis_changed(self, view):
        if view is self.current_view():
            self.sync_interference()

    def danger_changed(self, view):
        """A safety warning of `view` began or ended (a certificate refused...)."""
        if view is self.current_view():
            self.sync_interference()

    # ------------------------------------------------------------------
    # bookmarks / history menus
    # ------------------------------------------------------------------
    def toggle_bookmark(self):
        v = self.current_view()
        if not v or v.url().scheme() == "ike":
            return
        url = v.url().toString()
        st = self.app.storage
        added = not st.is_bookmarked(url)
        if added:
            st.add_bookmark(url, v.title())
        else:
            st.remove_bookmark(url)
        self.app.refresh_windows()
        self.sync_urlbar()
        if added:          # the star fills with a small pop (1.1.9); CE-L: a circuit closes round it
            polish.pop_in(self, "star", self.act_tb_bookmark.icon(), self.app.config, self.act_tb_bookmark.setIcon)
            from .cybereffects import play
            play(self.nav.widgetForAction(self.act_tb_bookmark), self.app.config, "L")
            self.osd(T("Bookmark added"), "bookmark-new")

    def site_icon(self, url, fetch=False):
        """Stored icon of the site, or the generic globe."""
        fav = self.app.favicons
        ic = fav.icon(url)
        if ic.isNull():
            if fetch and not self.private:
                fav.fetch(url)
            return plain_icon(("globe", "web-browser-symbolic"), QStyle.StandardPixmap.SP_FileIcon)
        return ic

    HISTORY_SHOWN = 15       # the pages listed under History
    TITLE_ROOM = 290         # px: a page's title in History, shortened in its middle beyond it (1.1.25)

    def _open_action(self, menu, url, title, site=False):
        """An entry that opens url. site (History, 1.1.25): the title shortened
        in its middle to TITLE_ROOM px and the site on the right, dimmed (in the
        column of the shortcuts, so every desktop style puts it there)."""
        if site:
            label = menu.fontMetrics().elidedText(title or url, Qt.TextElideMode.ElideMiddle, self.TITLE_ROOM)
            label = label.replace("&", "&&")
            host = site_name(url)
            if host:
                label += "\t" + host
        else:
            label = (title or url).replace("&", "&&")
            label = label if len(label) < 60 else label[:59] + "…"
        a = menu.addAction(self.site_icon(url), label)
        a.setToolTip(url)
        a.setStatusTip(url)
        a.triggered.connect(lambda _c=False, u=url: self.navigate(u))
        return a

    def _fill_history(self, m=None):
        """History (the menu bar's and the ☰ menu's): going back and forward,
        the closed tabs, then the last pages under the day they were seen
        (Today, Yesterday, This week, Earlier: 1.1.25), then all the history
        and "Clear recent history…"."""
        m = m or self.m_history
        m.clear()
        m.addAction(self.act_back)
        m.addAction(self.act_fwd)
        m.addAction(self.act_home)
        m.addAction(self.act_reopen)
        m.addMenu(self.m_closed)
        self.m_closed.menuAction().setEnabled(bool(self.closed_tabs))
        now = _now()
        day = None
        for url, title, last in self.app.storage.history(limit=self.HISTORY_SHOWN):
            d = history_day(last, now)
            if d != day:
                m.addSection(history_day_name(d))
                day = d
            self._open_action(m, url, title, site=True)
        m.addSeparator()
        m.addAction(self.act_history)
        m.addAction(self.act_clear_recent)

    def _fill_bookmarks(self, m=None):
        m = m or self.m_bookmarks
        m.clear()
        m.addAction(self.act_bookmark)
        m.addAction(self.act_bookmarks)
        m.addAction(self.act_bookbar)
        m.addSeparator()
        for url, title, _folder in self.app.storage.bookmarks()[:40]:
            self._open_action(m, url, title)

    # ☰ → Bookmarks and history (1.1.30): as many pages and closed tabs as the
    # menu bar's History (the ☰ menu's History of before), and the first bookmarks
    # (all of them: the menu bar's Bookmarks, the bookmarks bar, Manage bookmarks)
    LIBRARY_PAGES = HISTORY_SHOWN
    LIBRARY_MARKS = 20
    LIBRARY_CLOSED = CLOSED_SHOWN

    def _fill_library(self, m):
        """☰ → Bookmarks and history (1.1.30, the owner's categories): what
        History and Bookmarks of the menu bar hold, in one menu with no menu
        inside it: the commands, then the pages visited last, the tabs
        closed last and the first bookmarks, each under its name."""
        for a in (self.act_back, self.act_fwd, self.act_home):
            m.addAction(a)
        m.addSeparator()
        for a in (self.act_bookmark, self.act_bookmarks, self.act_bookbar):
            m.addAction(a)
        m.addSeparator()
        for a in (self.act_history, self.act_clear_recent):        # (Reopen: ☰ → Tabs and windows)
            m.addAction(a)
        pages = self.app.storage.history(limit=self.LIBRARY_PAGES)
        if pages:
            m.addSection(T("Recently visited"))
            for url, title, _last in pages:
                self._open_action(m, url, title, site=True)
        n = len(self.closed_tabs)
        if n:
            m.addSection(T("Recently closed tabs"))
            for i in range(n - 1, max(-1, n - 1 - self.LIBRARY_CLOSED), -1):
                url, title = self.closed_tabs[i]
                a = self._open_action(m, url, title, site=True)
                a.triggered.disconnect()
                a.triggered.connect(lambda _c=False, u=url: self._reopen_url(u))
        marks = self.app.storage.bookmarks()[:self.LIBRARY_MARKS]
        if marks:
            m.addSection(T("Bookmarks"))
            for url, title, _folder in marks:
                self._open_action(m, url, title)

    def _fill_bookbar(self):
        if self.app.config["bookmarks_bar"] == "never":
            self.bookbar.set_marks([], self.navigate)
            return
        marks = self.app.storage.bookmarks()
        self.bookbar.set_marks(
            [(self.site_icon(url, fetch=True), title or url, url) for url, title, _folder in marks[:200]],
            self.navigate, T("Bookmarks you add with Ctrl+D appear here"))

    # ------------------------------------------------------------------
    # file actions
    # ------------------------------------------------------------------
    def save_pdf(self):
        v = self.current_view()
        if not v:
            return
        name = re.sub(r"[^\w .-]", "_", v.title() or "page")[:80] + ".pdf"
        path, _f = QFileDialog.getSaveFileName(
            self, T("Save as PDF"), str(self.app.download_dir() / name), "PDF (*.pdf)")
        if path:
            v.page().printToPdf(path)

    def print_page(self):
        v = self.current_view()
        if not v:
            return
        try:
            from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
        except ImportError:
            self.save_pdf()
            return
        try:
            from PyQt6.QtPrintSupport import QPrintPreviewDialog
        except ImportError:
            QPrintPreviewDialog = None
        old = getattr(self, "_print_preview", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        from . import printpreview
        if printpreview.available():
            # the engine's own PDF of the page, in I.K.E.'s print window (printpreview.py)
            dlg = printpreview.PrintPreview(v, self)
            dlg.finished.connect(lambda _r, d=dlg: self._print_preview_closed(d))
            self._print_preview = dlg
            dlg.open()
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if QPrintPreviewDialog is None:
            dlg = QPrintDialog(printer, self)
            if dlg.exec():
                self._printer = printer
                v.print(printer)
            return
        # without QtPdf (python-pyqt6-pdf, optional): Qt's own preview first, then
        # the system's print window from its Print button (Qt's own example)
        dlg = QPrintPreviewDialog(printer, self)
        dlg.setWindowTitle(T("Print preview") + " — " + (v.title() or v.url().toString()))
        dlg.resize(980, 760)
        dlg.paintRequested.connect(lambda pr, view=v: self._paint_for_print(view, pr))
        dlg.finished.connect(lambda _r: setattr(self, "_print_preview", None))
        self._printer = printer
        self._print_preview = dlg
        dlg.open()

    def _print_preview_closed(self, dlg):
        if getattr(self, "_print_preview", None) is dlg:
            self._print_preview = None

    def _paint_for_print(self, view, printer):
        """The page drawn into the preview's or the printer's pages. The engine
        draws them in the background: the preview waits for it, as in Qt's own
        example; a tab closed meanwhile ends the wait."""
        from PyQt6.QtCore import QEventLoop
        loop = QEventLoop()
        try:
            view.printFinished.connect(loop.quit)
            view.destroyed.connect(loop.quit)
            QTimer.singleShot(60000, loop.quit)        # never stuck: at most a minute
            view.print(printer)
        except RuntimeError:
            return
        loop.exec()
        try:
            view.printFinished.disconnect(loop.quit)
        except (RuntimeError, TypeError):
            pass

    def screenshot(self, mode="visible"):
        """Screenshot… : "visible" (the toolbar's button and Ctrl+Shift+S), "page"
        (the whole page) or "area" (a part chosen with the mouse), 1.1.24."""
        v = self.current_view()
        if not v:
            return
        from . import screenshot
        cfg = self.app.config

        def taken(pm, v=v):
            # I.K.E. Capture (the effects study, F): the corners come once the picture is made, never in it
            if pm is not None and not pm.isNull():
                screenshot.mark_capture(self, v, None, cfg)
            self._save_screenshot(pm)
        if mode == "page":
            screenshot.whole_page(v, taken)
        elif mode == "area":
            screenshot.AreaPicker(v, self, self._save_screenshot)     # it marks the area itself
        else:
            taken(screenshot.visible(v))

    def _save_screenshot(self, pm):
        if pm is None or pm.isNull():
            return
        path, _f = QFileDialog.getSaveFileName(
            self, T("Save screenshot"), str(self.app.download_dir() / "screenshot.png"),
            "PNG (*.png)")
        if path and pm.save(path if path.lower().endswith(".png") else path + ".png", "PNG"):
            self.osd(T("Screenshot saved"), ("camera-photo-symbolic", "camera-photo", "spectacle"))

    def open_settings(self, page=None):
        return self.app.show_settings(self, page)

    def check_for_updates(self):
        """Help → Check for I.K.E. updates: the same check as the daily one,
        at once, with its answer shown whatever it is (app.check_app_update)."""
        self.app.check_app_update(manual=True)

    def show_shortcuts(self):
        rows = []
        seen = set()
        for a in self.actions():
            keys = ", ".join(k.toString(QKeySequence.SequenceFormat.NativeText)
                             for k in a.shortcuts())
            text = a.text().replace("&", "").rstrip("…")
            if keys and text not in seen and " " in text + " " and not re.match(r"^[a-z0-9-]+$", text):
                seen.add(text)
                rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>%s</b></td></tr>" % (text, keys))
        rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>Ctrl+L</b></td></tr>" % T("Focus the address bar"))
        rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>Ctrl+Tab</b></td></tr>" % T("Next tab"))
        box = QMessageBox(self)
        box.setWindowTitle(T("Keyboard shortcuts"))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText("<table>%s</table>" % "".join(rows))
        box.exec()

    def _engine_age(self):
        from . import chromever
        # measured by the security fixes, not by the Chromium base (140 with
        # the fixes of 157 is not "17 versions behind": docs review of 1.1.18)
        behind = chromever.latest(self.app.config) - chromever.security_major()
        if behind <= 0:
            text = T("Engine age: as recent as the current Chrome")
        else:
            text = T("Engine age: %d Chrome versions behind the current one") % behind
        ref = chromever.latest(self.app.config)
        text += "<br>" + T("Current stable Chrome: %d (%s)") % (ref, T(
            "checked with Google's version list") if chromever.latest_checked(self.app.config) else T(
            "estimated from the calendar: Google's version list could not be reached"))
        late = chromever.security_behind(self.app.config)
        if late >= chromever.OUTDATED_AFTER:
            text += "<br><b>" + T("Security fixes: %d Chrome versions behind. Update the system "
                                  "(sudo pacman -Syu).") % late + "</b>"
        return text

    @staticmethod
    def _media_about(media):
        """media: {format: bool} from ike.mediacheck, None while it is asked,
        {} when the engine did not answer."""
        from . import mediacheck
        if media is None:
            return T("Video and audio formats: checking…")
        if not media:
            return T("Video and audio formats: the engine did not answer")
        yes, no = mediacheck.split(media)
        text = T("Plays: %s") % (", ".join(yes) or "—")
        if no:
            text += "<br>" + T("Does not play: %s — this depends on the engine installed on this system; "
                               "videos offered only in these formats will not play") % ", ".join(no)
        return text

    def about_text(self, media=None):
        """Help → About: versions, and the state of what protects the user.
        media: the formats the engine plays (see _media_about); by default
        what this session already knows."""
        if media is None:
            from . import mediacheck
            media = mediacheck.known()
        from PyQt6.QtCore import QT_VERSION_STR
        from PyQt6.QtWebEngineCore import qWebEngineChromiumVersion

        from .app import INTERNAL_ERRORS, engine_safety_lines, sandbox_off, site_isolated
        chromium = qWebEngineChromiumVersion()
        try:
            from PyQt6.QtWebEngineCore import qWebEngineChromiumSecurityPatchVersion
            patched = qWebEngineChromiumSecurityPatchVersion()
            if patched and patched != chromium:
                chromium += ", " + T("security fixes up to %s") % patched
        except ImportError:                      # Qt older than 6.3
            pass
        lines = ["%s: Qt WebEngine %s (Chromium %s)" % (T("Engine"), QT_VERSION_STR, chromium),
                 self._engine_age(),
                 T("Engine sandbox: OFF (switched off by the environment, or I.K.E. was started as administrator)")
                 if sandbox_off() else T("Engine sandbox: on"),
                 T("Site isolation: every site in its own process") if site_isolated()
                 else T("Site isolation: OFF (switched off on request)"),
                 *engine_safety_lines(T),
                 self._media_about(media),
                 "%s: %s" % (T("Content blocker"), self._engine_about(self.app.blocker)),
                 T("Chrome extensions: not usable with this engine version (enabling one crashes it)"),
                 self._drm_about()]
        if INTERNAL_ERRORS:
            from .config import CACHE_DIR
            lines.append(T("Internal errors this session: %d (details in %s)")
                         % (len(INTERNAL_ERRORS), CACHE_DIR / "errors.log"))
        return "<h2>%s</h2><p>%s %s</p><p>%s</p><p>%s</p>%s%s" % (
            APP_LONG_NAME, T("Version"), __version__, "<br>".join(lines),
            T("An independent, privacy-first browser. No telemetry, no accounts, no sponsored content."),
            self._versions(), self._credits())

    @staticmethod
    def _head_of(name, keys):
        """Values of the first keys of one of I.K.E.'s JSON resources, without reading it all."""
        from .config import RES_DIR
        try:
            with open(RES_DIR / name, encoding="utf-8") as f:
                head = f.read(400)
        except OSError:
            return {}
        out = {}
        for key in keys:
            m = re.search(r'"%s"\s*:\s*"([^"]{1,80})"' % key, head)
            if m:
                out[key] = m.group(1)
        return out

    def _versions(self):
        """Help → About (1.1.20): each component with the version in use."""
        import platform
        from html import escape

        from PyQt6.QtCore import PYQT_VERSION_STR, qVersion
        from PyQt6.QtWebEngineCore import qWebEngineChromiumVersion
        rows = [("I.K.E.", __version__), ("Python", platform.python_version()),
                ("PyQt6", PYQT_VERSION_STR), ("Qt", qVersion()),
                ("Qt WebEngine", "%s (Chromium %s)" % (qVersion(), qWebEngineChromiumVersion()))]
        try:
            import adblock
            rows.append(("I.K.E. AdBlock", adblock.BACKEND))
        except Exception:  # a native module: whatever its import raises, About must still open
            rows.append(("I.K.E. AdBlock", T("not loaded")))
        # 1.1.31 (the owner): only Dark Reader's lists are in I.K.E. (since 1.1.30 its dark mode is the
        # I.K.E. Dark Engine): their date, the one the browser fetched when newer than its own copy
        dr = self._head_of("darkreader-data.json", ("lists_date",))
        from . import darklists
        fetched = darklists.load_fetched()
        date = (fetched or {}).get("lists_date") if darklists.newer_than(fetched, dr) else dr.get("lists_date")
        if date:
            rows.append(("Dark Reader's lists", "%s %s" % (T("site lists of"), date)))
        ubo = self._head_of("ubo-scriptlets.json", ("date", "commit"))
        if ubo.get("date"):
            rows.append(("uBlock Origin scriptlets", "%s (%s)" % (ubo["date"], ubo.get("commit", "")[:7])))
        breeze = self._head_of("icons/sets/breeze/breeze-icons.json", ("version",))
        if breeze.get("version"):
            rows.append(("Breeze icons (KDE)", breeze["version"]))
        last = self.app.config["last_lists_update"]
        rows.append((T("Filter lists"), T("Last update: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never"))))
        return "<p><b>%s</b><br><small>%s</small></p>" % (
            T("Components and versions"),
            "<br>".join("%s — %s" % (escape(n), escape(v)) for n, v in rows))

    # Who I.K.E. stands on (1.1.14): names and licences, shown in Help -> About.
    # The full list, with the Rust libraries, is docs/THIRD-PARTY.md; the texts
    # are installed in /usr/share/licenses/ike-browser (1.1.18).
    CREDITS = (
        ("adblock-rust (Brave Software)", "MPL-2.0"),
        ("Rust libraries of the AdBlock engine (licences in /usr/share/licenses/ike-browser)",
         "MIT / Apache-2.0 / MPL-2.0 / Unicode-3.0 / Unlicense"),
        ("uBlock Origin scriptlets and filters (Raymond Hill and contributors)", "GPL-3.0"),
        ("EasyList, EasyPrivacy, EasyList Italy (The EasyList authors)", "GPL-3.0 / CC BY-SA 3.0"),
        ("EasyList Cookie List (The EasyList authors)", "CC BY 3.0"),
        ("Malicious URL Blocklist (curben, from abuse.ch URLhaus)", "CC0 1.0 / MIT"),
        ("Phishing URL Blocklist (curben, from OpenPhish, IPThreat and PhishTank)", "CC BY-SA 4.0"),
        ("Dark Reader's lists (Dark Reader Ltd)", "MIT"),
        ("Brave's debounce list (Brave Software)", "MPL-2.0"),
        ("Qt, Qt WebEngine (The Qt Company), Chromium (The Chromium Authors)", "LGPL-3.0 / BSD"),
        ("PyQt6 (Riverbank Computing)", "GPL-3.0"),
        ("Lucide icons", "ISC"),
        ("Phosphor Icons", "MIT"),
        ("Breeze icons (KDE)", "LGPL-3.0"),
        ("Orbitron typeface (The Orbitron Project Authors)", "SIL OFL 1.1"),
    )

    def _credits(self):
        from html import escape
        rows = "<br>".join("%s%s" % (escape(name), (" — " + escape(lic)) if lic else "")
                           for name, lic in self.CREDITS)
        return "<p><b>%s</b><br><small>%s<br>%s</small></p>" % (
            T("Components and licences"), rows,
            T("I.K.E. is free software (GPL-3.0). Every component keeps its own licence."))

    def about_dialog(self):
        """The About window (1.1.21: its text scrolls inside a window that fits the screen)."""
        from .dialogs import AboutDialog
        return AboutDialog(self.app.icon, self.about_text(), self)

    def show_about(self):
        from . import mediacheck
        box = self.about_dialog()
        self._about_box = box

        def answered(result):
            if self._about_box is box:
                box.setText(self.about_text(result))
        if mediacheck.known() is None:
            mediacheck.ask(self, answered)
        box.exec()
        self._about_box = None

    # ------------------------------------------------------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_urlbar()

    URLBAR_MIN = 180            # the address bar is not made narrower while buttons can give way
    URLBAR_LEAST = 120          # ... and never narrower than this

    def _fit_urlbar(self, place=False):
        """Address bar: a share of the window width, with free room on both
        sides. Buttons that would leave it less than URLBAR_MIN are moved
        under the » button, the last ones first (see toolbar.spill).
        place=True: the arrangement changed, put the buttons in place anyway."""
        if not hasattr(self, "urlbar") or not hasattr(self, "toolbar_layout"):
            return
        from .toolbar import LEFT, RIGHT, spill
        nav, layout = self.nav, self.toolbar_layout
        self._fit_bookmark_gap()
        movable = {act for _key, act, _anchor in self._nav_items}
        skip = (self.urlbar_act, self.space_left_act, self.space_right_act, self.more_act)
        fixed = 0                                # everything that is neither a movable button nor the bar
        for a in nav.actions():
            if a in skip or a in movable or not a.isVisible():
                continue
            w = nav.widgetForAction(a)
            if w is not None:
                fixed += w.sizeHint().width() + 2
        back = nav.widgetForAction(self.act_back)
        usual = (back.sizeHint().width() if back is not None else nav.iconSize().width() + 14) + 2
        more = self.more_btn.sizeHint().width() + 2
        shown = layout.shown(LEFT) + layout.shown(RIGHT)
        for _attempt in (1, 2):                  # a button is measured once the toolbar has built it
            known = dict(self._tool_widths)
            widths = [(key, known.get(key, usual)) for key in shown]
            space = nav.width() - fixed - 16     # for the buttons and the address bar
            spilled = set()
            if sum(w for _k, w in widths) > space - self.URLBAR_MIN:
                space -= more
                spilled = set(spill(widths, space - self.URLBAR_MIN))
            if place or spilled != self.toolbar_spilled:
                place = False
                self.toolbar_spilled = spilled
                self._place_toolbar_buttons()
                self.toolbar_mover.refresh()
            if self._tool_widths == known:
                break
        room = space - sum(w for key, w in widths if key not in spilled)
        share = max(30, min(100, int(self.app.config["urlbar_width"]))) / 100.0
        # in a very narrow window the fixed buttons (Back to Reload, the shield, the menu, the
        # window buttons) come first: the bar then takes what is left, down to 80 px (1.1.9)
        least = self.URLBAR_LEAST if room >= self.URLBAR_LEAST else max(80, room)
        width = max(least, min(int(self.width() * share), room))
        narrower = width < self.urlbar.width()
        self.urlbar.setFixedWidth(width)
        if narrower:
            # the toolbar may have put its last items under Qt's own overflow button while the
            # bar was still wider (1.1.9: with the shield before the bar it stayed so): look again
            self.nav.layout().invalidate()
        self._urlbar_width, self._urlbar_room = width, room
        QTimer.singleShot(0, self._centre_urlbar)        # after the toolbar's layout

    BOOKMARK_GAP = 4            # px between the address bar's right edge and "Bookmark this page" (1.1.25)

    def _fit_bookmark_gap(self):
        """The room between the address bar and its bookmark button: BOOKMARK_GAP
        pixels whatever the style puts between two items of a toolbar (Breeze 0,
        Fusion 1): the toolbar's own spacing on both sides of a small spacer."""
        spacing = max(0, self.nav.layout().spacing())
        width = max(0, self.BOOKMARK_GAP - 2 * spacing)
        if self._bookmark_gap.width() != width:
            self._bookmark_gap.setFixedSize(width, 1)
        self.bookmark_gap_act.setVisible(width > 0)

    def _bookmark_block(self):
        """The width the bookmark button adds to the address bar (its gap, the
        button and, since 1.1.33, the Translate button after it), as the toolbar
        lays them out."""
        gap = max(0, self.nav.layout().spacing())
        extra = 0
        for a in (self.bookmark_gap_act, self.act_tb_bookmark, self.act_tb_translate):
            w = self.nav.widgetForAction(a)
            if w is not None and a.isVisible():
                extra += w.sizeHint().width() + gap
        return extra

    def _free_room(self):
        """The width the toolbar leaves to the address bar and the free rooms on both of its
        sides, from the sizes of the other items it shows now and its own edges; None when it
        cannot be measured."""
        nav = self.nav
        flexible = (self._nav_spacers[0], self._nav_spacers[1], self.urlbar)
        shown = []
        for a in nav.actions():
            w = nav.widgetForAction(a)
            if w is not None and a.isVisible():      # (a button just rebuilt is shown by the next layout)
                shown.append(w)
        if len(shown) < 4 or any(w not in shown for w in flexible):
            return None
        # the toolbar's edges, as QToolBarLayout keeps them: the style's item margin and frame
        st = nav.style()
        edge = (st.pixelMetric(QStyle.PixelMetric.PM_ToolBarItemMargin, None, nav)
                + st.pixelMetric(QStyle.PixelMetric.PM_ToolBarFrameWidth, None, nav))
        spacing = max(0, nav.layout().spacing())
        others = sum(max(w.sizeHint().width(), w.minimumWidth()) for w in shown if w not in flexible)
        return nav.width() - 2 * edge - others - spacing * (len(shown) - 1)

    def _centre_urlbar(self):
        """Put the middle of the address bar and its bookmark button, one block
        (1.1.25), in the middle of the window.

        The free room left of the address bar gets the width that does it; the
        room on the right takes the rest. When the buttons on one side leave
        too little room, the address bar is made narrower to stay centred, but
        not under half the window: otherwise it keeps its width and moves only
        as far towards the middle as it can, as before."""
        try:
            left = self._nav_spacers[0]
            ub = self.urlbar
            # Measure the spacer in toolbar coordinates; its parent may be an action wrapper.
            start = left.mapTo(self.nav, QPoint(0, 0)).x()
            centre = self.nav.mapFrom(self, QPoint(self.width() // 2, 0)).x()
        except (RuntimeError, AttributeError):
            return
        room = getattr(self, "_urlbar_room", 0)            # both free rooms and the bar
        # 1.1.25: _fit_urlbar's room keeps a margin of safety (2 pixels for each item, 16 for the
        # edges); the room the toolbar really leaves, measured, lets the block of the bar and its
        # bookmark button sit exactly in the middle when it fits (never more than a little over
        # the estimate: a layout not done yet is not trusted)
        exact = self._free_room()
        if exact is not None and room <= exact <= room + 48:
            room = exact
        # what stands between the left free room and the bar (nothing since 1.1.10), from the
        # sizes of the items (their positions may still be those of the last layout)
        acts = self.nav.actions()
        gap = max(0, self.nav.layout().spacing())
        between = gap
        for a in acts[acts.index(self.space_left_act) + 1:acts.index(self.urlbar_act)]:
            w = self.nav.widgetForAction(a)
            if w is not None and a.isVisible():
                between += w.sizeHint().width() + gap
        half = centre - start - between
        if room <= 0 or half <= 0:
            return
        extra = self._bookmark_block()         # the bookmark button after the bar: one block with it
        wanted = getattr(self, "_urlbar_width", ub.width())
        centred = min(wanted, 2 * half - extra, 2 * (room - half) + extra)
        width = centred if centred >= min(wanted, self.width() // 2) else wanted
        pad = max(0, min(half - (width + extra) // 2, room - width))
        if ub.width() != width:
            ub.setFixedWidth(width)
        if left.width() != pad or left.maximumWidth() != pad:
            left.setFixedWidth(pad)

    def _toolbar_menu(self, pos):
        """Right click on the toolbar: choose which buttons it shows, or arrange them."""
        child = self.nav.childAt(pos)
        if child is not None and child not in self._nav_spacers \
                and not isinstance(child, QToolButton):
            return
        m = effects.fading(QMenu(self), self.app.config)
        # 1.1.25: a real section's name (drawn small and dimmed, it parts the menu itself)
        m.addSection(T("Toolbar buttons"))
        self._fill_toolbar_buttons(m, clear=False)
        m.addSeparator()
        m.addAction(self.act_customise)
        reset = m.addAction(icon(("edit-reset", "edit-undo")), T("Reset to default layout"))
        m.addSeparator()
        toolpress.fill_speed_menu(m.addMenu(icon("media-playback-start"), T("Button animations")), self.app.config)
        chosen = m.exec(self.nav.mapToGlobal(pos))
        if chosen is reset:
            self.reset_toolbar()
        elif chosen is not None and chosen.data():
            self._toolbar_button_toggled(chosen)
        m.deleteLater()

    def _fill_toolbar_buttons(self, menu, clear=True):
        """One checkable entry for each button that can be shown or hidden."""
        if clear:
            menu.clear()
        hidden = self.app.config["toolbar_hidden"]
        from . import ikeextensions
        off = ikeextensions.toolbar_keys_off(self.app.config)
        for key, act in (("back", self.act_back), ("forward", self.act_fwd)) \
                + tuple((key, act) for key, act, _anchor in self._nav_items):
            if key == "menu" or key in off:
                continue
            a = menu.addAction(act.icon(), act.text())
            a.setCheckable(True)
            a.setChecked(key not in hidden)
            a.setData(key)

    def _toolbar_button_toggled(self, chosen):
        cfg = self.app.config
        key = chosen.data()
        if not key:
            return
        hidden = [k for k in cfg["toolbar_hidden"] if k != key]
        if not chosen.isChecked():
            hidden.append(key)
        cfg["toolbar_hidden"] = hidden
        cfg.save()
        self.app.refresh_toolbars()

    def clear_site_data(self):
        """Delete cookies and stored data of the site in the current tab (Site
        information's button; the toolbar's broom opens its panel, 1.1.30)."""
        v = self.current_view()
        host = self.current_host()
        if not v or not host or v.url().scheme() not in ("http", "https"):
            return
        from .shields import site_of
        site = site_of(host)
        if QMessageBox.question(
                self, APP_NAME,
                T("Delete the cookies and the data stored by %s? You will be signed out of "
                  "this site.") % site) != QMessageBox.StandardButton.Yes:
            return
        kept = self.site_permissions()
        self.clean_site(v, site, ("cookies", "storage", "cache"), lambda r: self.site_cleaned(
            site, r["cookies"], r["storage"], r["cache"], kept))

    CLEAN_COUNT_JS = (
        "(async function(){var n={storage:0,cache:0,worker:0};"
        "try{n.storage+=localStorage.length+sessionStorage.length;}catch(e){}"
        "try{n.storage+=(await indexedDB.databases()).length;}catch(e){}"
        "try{n.cache+=(await caches.keys()).length;}catch(e){}"
        "try{n.worker+=(await navigator.serviceWorker.getRegistrations()).length;}catch(e){}"
        "window.__ikeCounted=n;})();0")

    def tracker_sites(self, site):
        """Other sites the pages of `site` loaded, that the user never opened
        himself (not in the history, not bookmarked): the page's trackers and
        services, whose cookies the broom may delete (1.1.30). A site the user
        uses (Google's sign-in, a video site) is never among them."""
        used = self.app.config.get("bounce_used") or {}
        others = [other for other in sorted(self.app.shields.page_sites.get(site, ()))
                  if other != site and other not in used]
        known = self.app.storage.visited_among(others)      # the history read once for all of them
        return [other for other in others if other not in known]

    def site_contents(self, view, site, done):
        """What the site keeps (the broom's panel, 1.1.30): done({"cookies",
        "trackers", "tracker_cookies", "storage", "cache", "permissions"}), the
        stored data counted in I.K.E.'s own script world (the page sees nothing)."""
        profile = view.page().profile()
        sh = self.app.shields
        trackers = self.tracker_sites(site)
        # the engine lists its cookies again: one a site set again was missing from I.K.E.'s list
        profile.cookieStore().loadAllCookies()
        out = {"trackers": trackers, "permissions": self.site_permissions(), "storage": None, "cache": None}
        from PyQt6.QtWebEngineCore import QWebEngineScript
        world = int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value)
        view.page().runJavaScript(self.CLEAN_COUNT_JS, world)
        tries = [0]

        def poll():
            if view in self.all_views():
                view.page().runJavaScript("window.__ikeCounted||null", world, got)
            else:
                got({})

        def got(n):
            if not isinstance(n, dict) and tries[0] < 20:
                tries[0] += 1
                QTimer.singleShot(50, poll)
                return
            n = n if isinstance(n, dict) else {}
            out["cookies"] = len(sh.site_cookies(profile, site, ever=True))
            out["tracker_cookies"] = sum(len(sh.site_cookies(profile, t, ever=True)) for t in trackers)
            out["storage"] = int(n.get("storage") or 0) + int(n.get("worker") or 0)
            out["cache"] = int(n.get("cache") or 0)
            done(out)
        QTimer.singleShot(250, poll)          # the store has listed its cookies by then

    def clean_site(self, v, site, what, done):
        """Delete what the user chose of a site's data (what: "cookies",
        "storage", "cache", "trackers", "permissions"), then load the page
        again; done({"cookies", "storage", "cache", "trackers", "permissions"})
        with what went."""
        profile = v.page().profile()
        store = profile.cookieStore()
        # 1.1.24: every cookie of the site the engine may still have (a cookie
        # set again by the site was missing from I.K.E.'s list, shields.py);
        # what the store reports removed is what the summary counts
        removed, gone_trackers = set(), set()
        trackers = self.tracker_sites(site) if "trackers" in what else []

        def gone(c):
            d = c.domain().lstrip(".").lower()
            if d == site or d.endswith("." + site):
                removed.add((c.domain(), c.path(), bytes(c.name())))
            elif any(d == t or d.endswith("." + t) for t in trackers):
                gone_trackers.add((c.domain(), c.path(), bytes(c.name())))
        store.cookieRemoved.connect(gone)
        if "cookies" in what:
            for cookie in self.app.shields.site_cookies(profile, site, ever=True):
                store.deleteCookie(cookie)
        for t in trackers:
            for cookie in self.app.shields.site_cookies(profile, t, ever=True):
                store.deleteCookie(cookie)
        for gone_site in ([site] if "cookies" in what else []) + trackers:
            self.app.shields.forget_cookies(profile, gone_site)
        perms = 0
        if "permissions" in what:
            perms = len(self.site_permissions())
            self.site_permissions(reset=True)
        # 1.1.24: what goes is counted as it goes, in I.K.E.'s own script
        # world (the page sees nothing of it), and shown in a short summary
        from PyQt6.QtWebEngineCore import QWebEngineScript
        world = int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value)
        storage, cache = ("storage" in what), ("cache" in what)
        v.page().runJavaScript(
            "(async function(){var n={storage:0,cache:0};"
            + ("try{n.storage+=localStorage.length+sessionStorage.length;localStorage.clear();sessionStorage.clear();}"
               "catch(e){}"
               "try{var d=await indexedDB.databases();n.storage+=d.length;"
               "d.forEach(function(x){indexedDB.deleteDatabase(x.name);});}catch(e){}" if storage else "")
            + ("try{var k=await caches.keys();n.cache+=k.length;"
               "await Promise.all(k.map(function(x){return caches.delete(x);}));}catch(e){}" if cache else "")
            + ("try{var r=await navigator.serviceWorker.getRegistrations();n.storage+=r.length;"
               "r.forEach(function(x){x.unregister();});}catch(e){}" if storage else "")
            + "window.__ikeCleaned=n;})();0", world)
        tries = [0]

        def poll():
            if v in self.all_views():
                v.page().runJavaScript("window.__ikeCleaned||null", world, finished)
            else:
                tries[0] = 30
                finished(None)               # the tab was closed: the cookies still go

        def finished(found):
            if not isinstance(found, dict) and tries[0] < 30:
                tries[0] += 1
                QTimer.singleShot(100, poll)
                return
            found = found if isinstance(found, dict) else {}
            try:
                store.cookieRemoved.disconnect(gone)
            except (TypeError, RuntimeError):
                pass
            done({"cookies": len(removed), "storage": int(found.get("storage") or 0),
                  "cache": int(found.get("cache") or 0), "trackers": len(gone_trackers),
                  "tracker_sites": len(trackers), "permissions": perms})
            if v in self.all_views():
                QTimer.singleShot(300, v.reload)
        QTimer.singleShot(300, poll)         # the store has reported the deleted cookies by then

    # the broom's panel (cleanpanel.py, 1.1.30)
    @staticmethod
    def _clean_factory(win):
        from .cleanpanel import CleanPanel
        return CleanPanel(win)

    def show_clean_panel(self, *_):
        """The broom's panel under its button: what the site keeps, what to
        delete, and its automatic cleaning (1.1.30)."""
        return self._show_panel("clean", self._clean_factory)

    def site_cleaned(self, site, cookies, storage, cache, kept):
        """The summary of "Clear this site's data" (1.1.24): what went, and the
        permissions it keeps (they are reset in the site's panel)."""
        lines = [T("Cookies: %d") % cookies, T("Site storage: %d") % storage, T("Cache: %d") % cache]
        if kept:
            lines.append(T("Permissions kept: %s") % ", ".join(kept))
        box = QMessageBox(QMessageBox.Icon.Information, APP_NAME, T("Data of %s deleted.") % site, parent=self)
        box.setInformativeText("\n".join(lines))
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._cleaned_box = box
        box.open()
        from .cybereffects import play
        play(self.current_view(), self.app.config, "A")      # CE-A: a line wipes the page

    def show_download_progress(self, state, fraction=None):
        """state: "idle", "active" (fraction 0..1 or None) or "done"."""
        self._dl_fraction = fraction
        self._download_arrow(state == "active")
        if state == "idle":
            self._dl_state = "idle"
            self.act_downloads.setIcon(self._dl_icon)
            return
        from .downloadring import ring_icon
        was, self._dl_state = getattr(self, "_dl_state", "idle"), state
        if state == "done" and was != "done" and polish.moving(self.app.config, "download_pop"):
            from PyQt6.QtCore import QEasingCurve, QVariantAnimation
            old = getattr(self, "_dl_pop", None)
            if old is not None:
                try:
                    old.stop()
                    old.deleteLater()    # 1.1.36: one animation per finished download was kept
                except RuntimeError:
                    pass
            anim = self._dl_pop = QVariantAnimation(self)
            anim.setDuration(effects.duration(320))
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutBack)
            anim.valueChanged.connect(lambda t: self._dl_state == "done" and self.act_downloads.setIcon(
                ring_icon(self._dl_icon, None, True, pop=float(t))))
            anim.finished.connect(anim.deleteLater)
            anim.start()
            return
        self.act_downloads.setIcon(ring_icon(self._dl_icon, fraction, state == "done",
                                             bob=getattr(self, "_dl_bob", None) if state == "active" else None))

    def _downloads_button(self):
        """The Downloads button, or the "more" button when it is in that menu; None when neither shows."""
        for btn in (self.nav.widgetForAction(self.act_downloads), getattr(self, "more_btn", None)):
            if btn is not None and btn.isVisible():
                return btn
        return None

    def _download_start(self):
        """Where a download is seen to start, in the window's pixels: the pointer, or the page's middle."""
        start = self.mapFromGlobal(QCursor.pos())
        if not self.rect().contains(start):
            v = self.current_view()
            start = v.mapTo(self, v.rect().center()) if v is not None else self.rect().center()
        return start

    def download_circuit(self):
        """CE-I: packets of light run from where the download started into the Downloads button. False
        when it does not play."""
        from .cybereffects import play
        btn = self._downloads_button()
        return btn is not None and play(btn, self.app.config, "I", origin=QPointF(self._download_start()))

    def download_fly(self, name):
        """A file that starts downloading flies, as its type's icon, from the
        pointer (or the page's middle) to the Downloads button (1.1.30)."""
        if not polish.moving(self.app.config, "download_fly") or not self.isVisible():
            return
        btn = self._downloads_button()
        if btn is None:
            return
        from PyQt6.QtCore import QMimeDatabase
        mime = QMimeDatabase().mimeTypeForFile(name, QMimeDatabase.MatchMode.MatchExtension)
        kind = QIcon.fromTheme(mime.iconName(), QIcon.fromTheme(mime.genericIconName(),
                                                                 icon(("text-x-generic", "document-new"))))
        if kind.isNull():
            kind = self._dl_icon
        end = btn.mapTo(self, btn.rect().center())
        polish.FlyingIcon(self, kind, self._download_start(), end)

    def _download_arrow(self, active):
        """While files arrive the arrow of the Downloads button moves gently (polish.py)."""
        timer = getattr(self, "_dl_arrow", None)
        if active and polish.moving(self.app.config, "download_arrow"):
            if timer is None:
                timer = self._dl_arrow = QTimer(self)
                timer.setInterval(80)
                timer.timeout.connect(self._download_arrow_step)
            if not timer.isActive():
                timer.start()
            return
        self._dl_bob = None
        if timer is not None:
            timer.stop()

    def _download_arrow_step(self):
        if getattr(self, "_dl_state", "idle") != "active" or not self.isVisible():
            return
        from .downloadring import ring_icon
        self._dl_bob = (time.monotonic() % 1.2) / 1.2
        self.act_downloads.setIcon(ring_icon(self._dl_icon, getattr(self, "_dl_fraction", None), False,
                                             bob=self._dl_bob))

    def apply_theme(self, theme):
        """Colour the toolbars and tabs for an interface theme (None = none)."""
        if theme is None and not getattr(self, "_themed", False):
            return                       # "Follow the system": nothing to undo
        from . import themes
        themes.style_window(self, theme)
        self._themed = theme is not None
        self._opaque_toolbar()

    # widget styles whose window background is one flat colour: there the
    # toolbar can paint its own (the same colour) and Qt stops a repaint of
    # its buttons, of the "+N" and of the cursor of the address field at the
    # toolbar, instead of repainting the window behind it (1.1.23); styles
    # with a gradient or a picture behind their windows (Oxygen, Kvantum's
    # themes) keep the window's
    FLAT_STYLES = ("breeze", "fusion", "windows", "windowsvista")

    def _opaque_toolbar(self):
        if getattr(self, "_themed", False):
            self.nav.set_opaque(False)        # an I.K.E. theme fills its bars itself (themes.py)
            return
        from PyQt6.QtWidgets import QApplication
        style = QApplication.style()
        base = style.baseStyle() if hasattr(style, "baseStyle") else style
        name = (base.name() if base is not None else "").lower()
        self.nav.set_opaque(name in self.FLAT_STYLES)

    def event(self, event):
        result = super().event(event)
        if event.type() == THEME_CHANGE and hasattr(self, "bookbar"):
            self.sync_dark_icon()
            self._sync_forward_icon()
        return result

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._focus_translation_tab()
        if event.type() == QEvent.Type.WindowStateChange:
            self._update_max_button()           # the diamond while maximized, the arrow otherwise
        # Follow a change of the desktop theme / colour scheme at once.
        if (event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange)
                and hasattr(self, "shield_panel") and hasattr(self, "level_group")):
            for combo in (self.shield_panel.site_level, self.shield_panel.global_level):
                for i, lv in enumerate(LEVELS):
                    combo.setItemIcon(i, shield_icon(lv, 16))
            for a in self.level_group.actions():
                a.setIcon(shield_icon(a.data(), 16))
            self.update_shield()
            self.urlbar.place_end()
            for v in self.all_views():
                if v.url().scheme() == "ike":
                    v.reload()
        if (event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange)
                and hasattr(self, "bookbar")):
            self.sync_dark_icon()
            self._sync_forward_icon()
            if self.private:
                self._private_fields()
        super().changeEvent(event)

    def _private_fields(self):
        """A private window's text fields: the theme's own ground in purple (1.1.34)."""
        polish.private_field(self.findbar.edit)      # the address field paints its own (polish.paint_field)

    def show_reader_menu(self, *_):
        """The Reader mode button's menu (readermenu.py)."""
        from . import readermenu
        return readermenu.show(self)

    def show_newtab_menu(self, which, x, y, top=None, editing=False):
        """The menu of a new tab page's widget, under its gear, or above it where the
        screen has no room below (x, y: the gear's bottom left, top: its top, in the
        page's own pixels, its zoom applied here); only on the new tab page in front."""
        from . import newtabmenu
        from .webview import is_newtab
        view = self.current_view()
        if view is None or not is_newtab(view.url()):
            return
        old = getattr(self, "_newtab_menu", None)
        if old is not None:
            try:
                old.close()
                old.deleteLater()
            except RuntimeError:
                pass
        m = newtabmenu.build(self, which, editing)
        if m is None:
            return
        self._newtab_menu = m
        z = view.zoomFactor()
        target = view.focusProxy() or view
        below = target.mapToGlobal(QPoint(round(x * z), round(y * z) + 4))
        screen = (target.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        h = m.sizeHint().height()
        if below.y() + h > screen.bottom() and top is not None:
            above = target.mapToGlobal(QPoint(round(x * z), round(top * z) - 4 - h))
            if above.y() >= screen.top():
                below = above
        m.popup(below)

    def repair_site(self):
        """Start "Repair this site" on the current tab (see repair.py)."""
        view, host = self.current_view(), self.current_host()
        if view is not None and host:
            # the probable cause, when the diagnosis found one (incompat.py, 1.1.32)
            f = self.app.diagnosis.finding(view)
            if f is not None and f.host == host and tuple(f.keys) == ("kontrol",):
                # Maximum refused the site's unprotectable workers (incompat.MaximumWorkers): no
                # search turns protections off; the shield explains and offers "Use Kontrol on
                # this site", the user's own choice (the owner's decision of 2026-11-28)
                self.show_shield_menu()
                return
            self.repair_bar.start(view, host, f.keys if f is not None and f.host == host else ())
            if f is not None and f.host == host:
                from .cybereffects import later
                later(self.repair_bar, self.app.config, "C", 60)

    def closeEvent(self, event):
        self.repair_bar.cancel()           # nothing half-done is saved
        save = getattr(self, "_vtabs_save", None)
        if save is not None and save.isActive():     # the tab panel's new width (1.1.24)
            save.stop()
            self.app.config.save()
        manager = getattr(self.app, "_ike_translation_manager", None)
        if manager is not None:
            for view in self.all_views():
                self._stop_local_translation(view, restore=False)
                key = getattr(view, "_ike_translation_key", None)
                if key is not None:
                    manager.close_tab(key)
            if self.private and not any(w is not self and w.private for w in self.app.windows):
                key = getattr(self.profile, "_ike_translation_key", None)
                if key is not None:
                    manager.close_profile(key)
        self.app.window_closing(self)
        for d in list(self._devtools):
            d.close()
        self.unsplit()
        for v in self.all_views():
            page = v.page()
            v.setPage(None)
            page.deleteLater()
        for views in self.workspaces.values():
            views.clear()
        super().closeEvent(event)
