"""The browser window's menus and actions: the menu bar, the burger menu, the menus of the toolbar's
buttons, the extra shortcuts, and the small menus filled when they open (a part of BrowserWindow, window.py)."""

import os

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QAction, QActionGroup, QIcon
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import QMenu, QMessageBox, QStyle

from . import effects, polish
from .config import LEVEL_NAMES, LEVELS
from .i18n import T
from .shieldpanel import ShieldPanel, shield_icon
from .windowparts import icon


class WindowMenus:
    """The menus and actions of BrowserWindow."""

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
