"""Main browser window."""


from PyQt6.QtCore import QEvent, QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QMainWindow

from . import polish
from .config import LEVELS
from .features import WindowFeatures
from .i18n import T
from .shieldpanel import shield_icon
from .windowabout import WindowAbout
from .windowbuild import WindowBuild
from .windowclean import WindowClean
from .windowlayout import WindowLayout
from .windowlibrary import WindowLibrary
from .windowmenus import WindowMenus
from .windownav import WindowNavigation
from .windowpanels import WindowPanels
from .windowparts import THEME_CHANGE
from .windowtabs import WindowTabs


class BrowserWindow(WindowBuild, WindowMenus, WindowLayout, WindowTabs, WindowNavigation, WindowPanels, WindowLibrary,
                    WindowAbout, WindowClean, WindowFeatures, QMainWindow):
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
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_urlbar()

    def apply_theme(self, theme):
        """Colour the toolbars and tabs for an interface theme (None = none)."""
        if theme is None and not getattr(self, "_themed", False):
            return                       # "Follow the system": nothing to undo
        from . import themes
        themes.style_window(self, theme)
        self._themed = theme is not None
        self._opaque_toolbar()
        if getattr(self, "qml_tabs", None) is not None:
            self.qml_tabs.restyle()          # its icons and dividers follow a theme's lines, which no palette says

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
        if self.qml_tabs is not None:
            self.qml_tabs.release()          # before the window's tab list goes: nothing of QML may ask it then
        super().closeEvent(event)
