"""How the browser window is built: its central area, the tab bars, the page area, the toolbar and its
buttons, the address bar and the bookmarks bar (a part of BrowserWindow, window.py)."""

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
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

from . import effects, polish, toolpress
from .i18n import T
from .shieldpanel import ShieldButton, ShieldPanel
from .tabs import TabBar, VTabDelegate, VTabList
from .urlbar import UrlBar
from .windowparts import BookmarksBar, FindBar, NavBar, _Gap, icon, more_arrows


class WindowBuild:
    """The building steps of BrowserWindow.__init__."""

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
        self.qml_tabs = None                 # Cyber QML's strip (qmltabs.py), when that interface runs
        if self.app.interface == "cyber-qml":
            from . import qmltabs
            self.qml_tabs = qmltabs.install(self)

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
        self.htab_plus = plus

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
