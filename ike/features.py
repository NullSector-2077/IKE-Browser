"""Window features layered on the core tab model: workspaces, tab groups,
containers, split view, tab suspension, reader mode, translation, floating
video, site permissions and session (de)serialisation."""

import json
import time

from PyQt6.QtCore import QRect, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QBoxLayout,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import effects, i18n, tabmemory
from .config import RES_DIR, list_profiles
from .i18n import T

# 1.1.24: the colours of tab groups are Breeze's: the desktop's accent first,
# then the colour scheme's positive, neutral, negative, visited and link
# colours (KDE's kdeglobals when it has them; Breeze's own otherwise), then
# the yellow, turquoise and grey of KDE's palette (the HIG)
SCHEME_ROLES = (("ForegroundPositive", "#27ae60"), ("ForegroundNeutral", "#f67400"),
                ("ForegroundNegative", "#da4453"), ("ForegroundVisited", "#9b59b6"),
                ("ForegroundLink", "#2980b9"))
HIG_MORE = ("#fdbc4b", "#1cdc9a", "#7f8c8d")


def group_colours(palette=None):
    """The colours of the tab groups, in order (Breeze's palette)."""
    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QApplication

    from .closebutton import _kde_config
    pal = palette or QApplication.palette()
    out = [pal.color(QPalette.ColorRole.Highlight).name()]
    scheme = _kde_config("kdeglobals").get("Colors:Window", {})
    for key, default in SCHEME_ROLES:
        try:
            r, g, b = (int(x) for x in scheme.get(key, "").split(",")[:3])
            out.append(QColor(r, g, b).name())
        except ValueError:
            out.append(default)
    out.extend(HIG_MORE)
    seen = []
    for c in out:                       # the accent may be one of the others
        if c.lower() not in seen:
            seen.append(c.lower())
    return seen
_PERM_LABELS = None


_sources = {}                    # the answer of translation_sources() and what it was read from


def translation_sources():
    """The languages the translation catalogue has a model from: what the language of a page is
    looked for among. The catalogue (122 models) was read and checked whole after every page
    load to learn them, about 8 ms of the interface's thread each time (1.1.44); the answer is
    kept while the catalogue's file, and the function that reads it, stay the same. A catalogue
    that cannot be read gives none, and is read again the next time, as before."""
    import os

    from . import translatehw
    try:
        st = os.stat(translatehw.CATALOG)
        key = (translatehw.load_catalog, st.st_mtime_ns, st.st_size)
    except OSError:
        key = None
    if key is None or _sources.get("key") != key:
        _sources.clear()
        try:
            found = frozenset(model["source"] for model in translatehw.load_catalog()["models"])
        except (OSError, ValueError):
            return frozenset()
        if key is None:
            return found
        _sources.update(key=key, found=found)
    return _sources["found"]


def tab_icon(base, group_color=None, container_color=None):
    """Favicon with a coloured bar (tab group) and/or dot (container)."""
    if not group_color and not container_color:
        return base
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    h = 25 if group_color else 32
    base.paint(p, QRect((32 - h) // 2, 0, h, h))
    p.setPen(Qt.PenStyle.NoPen)
    if group_color:
        p.setBrush(QColor(group_color))
        p.drawRoundedRect(0, 27, 32, 5, 2, 2)
    if container_color:
        p.setBrush(QColor(container_color))
        p.drawEllipse(19, 0, 13, 13)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


# a container's icon (the tab menu's "Reopen in container", the page's "Open link in container")
CONTAINER_ICON = ("folder-locked", "folder-lock", "channel-secure-symbolic", "object-locked")


def _workspace_icon():
    return _theme(("view-list-icons", "view-grid-symbolic"), QStyle.StandardPixmap.SP_FileDialogListView)


def colour_dot(colour):
    """A tab group's or a container's colour as a menu entry's icon: a dot in
    the middle of the icon's square (1.1.25)."""
    if not colour:
        return _theme(CONTAINER_ICON, QStyle.StandardPixmap.SP_DirClosedIcon)
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(colour))
    p.drawEllipse(6, 6, 20, 20)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


def _theme(name, fallback):
    from .icons import themed
    return themed(name, fallback)


class TabSearch(QDialog):
    """Find an open tab, in any window, by typing part of its title or address."""

    def __init__(self, window):
        super().__init__(window)
        from PyQt6.QtWidgets import QLineEdit, QListWidget
        self.win = window
        self.setWindowTitle(T("Search open tabs"))
        self.resize(560, 420)
        lay = QVBoxLayout(self)
        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText(T("Type part of a title or address"))
        self.edit.setClearButtonEnabled(True)
        self.list = QListWidget(self)
        lay.addWidget(self.edit)
        lay.addWidget(self.list, 1)
        self.rows = []
        for w in window.app.windows:
            if w.popup:
                continue
            for v in w.views:
                title = v.title() or getattr(v, "saved_title", "") or T("New tab")
                url = v.url().toDisplayString() or (getattr(v, "pending_url", "") or "")
                self.rows.append((w, v, title, url))
        self.edit.textChanged.connect(self._filter)
        self.edit.returnPressed.connect(self._go)
        self.list.itemActivated.connect(lambda _i: self._go())
        self.list.itemClicked.connect(lambda _i: self._go())
        self.edit.installEventFilter(self)
        self._filter("")

    def eventFilter(self, obj, event):
        if obj is self.edit and event.type() == event.Type.KeyPress \
                and event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self.list.count():
            step = 1 if event.key() == Qt.Key.Key_Down else -1
            self.list.setCurrentRow((self.list.currentRow() + step) % self.list.count())
            return True
        return super().eventFilter(obj, event)

    def _filter(self, text):
        words = text.lower().split()
        self.list.clear()
        for w, v, title, url in self.rows:
            hay = (title + " " + url).lower()
            if all(word in hay for word in words):
                item = QListWidgetItem(v.last_icon if not v.last_icon.isNull() else QIcon(),
                                       "%s\n%s" % (title, url))
                item.setData(Qt.ItemDataRole.UserRole, (w, v))
                self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    def _go(self):
        item = self.list.currentItem()
        if item is None:
            return
        w, v = item.data(Qt.ItemDataRole.UserRole)
        self.accept()
        if v in w.views:
            w.set_current(v)
            w.raise_()
            w.activateWindow()


class FloatingVideo(QWidget):
    """Small always-on-top window that hosts a tab while its video plays."""

    CSS = ("video.ike-float{position:fixed!important;left:0!important;top:0!important;"
           "width:100vw!important;height:100vh!important;max-width:none!important;"
           "max-height:none!important;z-index:2147483647!important;background:#000!important;"
           "object-fit:contain!important;transform:none!important}"
           "html.ike-float,html.ike-float body{overflow:hidden!important}")
    JS_ON = """(function(css){
      var vids=[].slice.call(document.querySelectorAll('video'));
      if(!vids.length)return false;
      vids.sort(function(a,b){return (b.clientWidth*b.clientHeight+(b.paused?0:1e9))-(a.clientWidth*a.clientHeight+(a.paused?0:1e9));});
      var s=document.createElement('style');s.id='ike-float-style';s.textContent=css;document.documentElement.appendChild(s);
      vids[0].classList.add('ike-float');document.documentElement.classList.add('ike-float');return true;})(%r);"""
    JS_OFF = """(function(){var s=document.getElementById('ike-float-style');if(s)s.remove();
      [].forEach.call(document.querySelectorAll('.ike-float'),function(e){e.classList.remove('ike-float');});})();"""

    def __init__(self, window, view):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        self.win = window
        self.view = view
        self.setWindowTitle(view.title() or "I.K.E.")
        self.setWindowIcon(window.app.icon)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(view, 1)
        view.show()
        self.resize(480, 270)
        view.page().runJavaScript(self.JS_ON % self.CSS, 0)

    def closeEvent(self, event):
        view, self.view = self.view, None
        if view is not None:
            view.page().runJavaScript(self.JS_OFF, 0)
            self.layout().removeWidget(view)
            try:
                self.win._adopt_view(view)
            except RuntimeError:        # main window already gone
                view.deleteLater()
        super().closeEvent(event)


class WindowFeatures:
    """Mixin for BrowserWindow."""

    # ------------------------------------------------------------------
    # setup
    # ------------------------------------------------------------------
    def _init_features(self):
        self._floating = []
        self.toolbar_spilled = set()     # buttons listed under » because the window is narrow
        self._tool_widths = {}           # key -> width its button takes in the toolbar
        self._restoring = False
        self.app.qapp.focusChanged.connect(self._focus_changed)
        self._update_ws_buttons()

    def _build_split_holder(self):
        self.split_holder = QWidget(self)
        lay = QVBoxLayout(self.split_holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        bar = QWidget(self.split_holder)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(8, 2, 4, 2)
        self.split_title = QLabel(bar)
        close = QToolButton(bar)
        close.setAutoRaise(True)
        close.setIcon(_theme(("view-close", "window-close-symbolic"), QStyle.StandardPixmap.SP_TitleBarCloseButton))
        close.setToolTip(T("Close split view"))
        close.clicked.connect(self.unsplit)
        bl.addWidget(self.split_title, 1)
        bl.addWidget(close)
        lay.addWidget(bar)
        self.split_holder.hide()
        return self.split_holder

    def _make_ws_button(self, parent):
        b = QToolButton(parent)
        b.setAutoRaise(True)
        b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b.setIcon(_theme(("view-list-icons", "view-app-grid-symbolic", "view-grid-symbolic"),
                         QStyle.StandardPixmap.SP_FileDialogListView))
        b.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        b.setToolTip(T("Workspaces: separate sets of tabs in this window"))
        m = QMenu(b)
        m.aboutToShow.connect(lambda m=m: self._fill_ws_menu(m))
        b.setMenu(m)
        return b

    def _build_feature_actions(self):
        """The actions and submenus of the window's features; windowmenus.py puts
        them in the menu bar and in the ☰ menu (_build_menus)."""
        A = self._action
        self.m_containers = QMenu(T("New tab in container"), self)
        self.m_containers.setIcon(_theme(("folder-locked", "folder-lock", "channel-secure-symbolic", "object-locked"),
                                         QStyle.StandardPixmap.SP_DirIcon))
        self.m_containers.aboutToShow.connect(self._fill_containers)
        self.m_profiles = QMenu(T("Profiles"), self)
        self.m_profiles.setIcon(_theme(("user-identity", "avatar-default-symbolic"),
                                       QStyle.StandardPixmap.SP_DirHomeIcon))
        self.m_profiles.aboutToShow.connect(self._fill_profiles)
        self.act_import = A(T("Import from another browser…"), self.app.show_import, None,
                            ("document-import", "document-open-symbolic", "document-open"),
                            T("Copy bookmarks, history and passwords from Firefox or Chromium browsers"))
        self.act_backup = A(T("Back up I.K.E. data…"), self.app.backup, None, ("document-save-as", "document-save"),
                            T("Save settings, bookmarks, history and the password vault to one file"))
        self.act_restore = A(T("Restore a backup…"), self.app.restore_backup, None, ("document-revert", "edit-undo"),
                             T("Replace the current data with a backup file"))
        self.act_split = A(T("Split view"), self.toggle_split, "Ctrl+Shift+2",
                           ("view-split-left-right", "view-dual-symbolic"),
                           T("Show two tabs side by side"), checkable=True)
        self.act_reader = A(T("Reader mode"), self.toggle_reader, "F9",
                            ("view-readermode", "view-reader-symbolic", "x-office-document-symbolic"),
                            T("Show only the article text, without clutter"))
        ws = self.m_workspaces = QMenu(T("Workspaces"), self)
        ws.setIcon(_theme(("view-list-icons", "view-app-grid-symbolic", "view-grid-symbolic"),
                          QStyle.StandardPixmap.SP_FileDialogListView))
        ws.aboutToShow.connect(lambda: self._fill_ws_menu(ws))
        self.act_passwords = A(T("Passwords…"), self.app.show_passwords, "Ctrl+Shift+K",
                               ("password-copy", "dialog-password", "object-locked"),
                               T("Saved logins, password generator, import and export"))
        self.act_fill_login = A(T("Fill login on this page"), self.fill_login, "Ctrl+Shift+L",
                                ("password-show-on", "dialog-password-symbolic", "object-locked"),
                                T("Fill the saved user name and password for this site"))
        # no shortcut of its own: Ctrl+Shift+A opens the extensions (owner's
        # decision for 1.1.20; with both, Qt ran neither)
        self.act_search_tabs = A(T("Search open tabs…"), self.search_tabs, None, "edit-find",
                                 T("Find an open tab by its title or address"))
        self.act_translate = A(T("Translate page…"), self.translate_page, None,
                               ("translate", "preferences-desktop-locale-symbolic", "preferences-desktop-locale"),
                               T("Translate this page through an external web service"))
        self.act_float = A(T("Video in floating window"), self.float_video, "Ctrl+Shift+V",
                           "media-playback-start",
                           T("Keep the video of this tab on top of other windows (picture in picture)"))
        self.act_suspend = A(T("Suspend inactive tabs now"), lambda: self.app.sleep_tabs(force=True), None,
                             ("system-suspend", "media-playback-pause-symbolic", "media-playback-pause"),
                             T("Free the memory used by background tabs"))
        self.act_resources = A(T("Site resources…"), self.app.show_resources, "Shift+Esc",
                               ("view-statistics", "utilities-system-monitor"),
                               T("Memory, CPU and network used by each site, with optional limits"))
        self.act_watches = A(T("Watched pages…"), self.app.show_watches, None,
                             ("view-visible", "view-reveal-symbolic", "document-open-recent-symbolic", "view-history"),
                             T("Pages and parts of pages you get notified about when they change"))
        self.act_permissions = A(T("Site permissions…"), self.app.show_permissions, None,
                                 ("firewall-applet-shields_up-symbolic", "preferences-security", "object-locked",
                                  "security-high-symbolic"),
                                 T("Camera, microphone, location, notifications and clipboard access per site"))
        self.act_store = A(T("Chrome Web Store"), self.open_web_store, None,
                           ("view-app-grid-symbolic", "plugins", "application-x-addon-symbolic", "application-x-addon",
                            "preferences-plugin"),
                           T("Browse extensions; on an extension page use “Install in I.K.E.”"))

    def ext_on(self, ext_id):
        """Is one of I.K.E.'s own extensions switched on? (see ikeextensions.py)"""
        from . import ikeextensions
        return ikeextensions.on(self.app.config, ext_id)

    # ------------------------------------------------------------------
    # vertical tabs that hide and come back at the left edge
    # ------------------------------------------------------------------
    def _build_vtabs_root(self):
        root = QWidget(self)
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.vtab_edge = QWidget(root)          # thin strip that senses the mouse
        self.vtab_edge.setFixedWidth(4)
        self.vtab_edge.setMouseTracking(True)
        self.vtab_edge.installEventFilter(self)
        self.vtab_edge.hide()
        lay.addWidget(self.vtab_edge)
        lay.addWidget(self.splitter, 1)
        self.setCentralWidget(root)
        self._vtabs_floating = False
        self._vtabs_timer = QTimer(self)
        self._vtabs_timer.setInterval(250)
        self._vtabs_timer.timeout.connect(self._vtabs_check)

    def _toggle_vtabs_autohide(self):
        cfg = self.app.config
        cfg["vtabs_autohide"] = not cfg["vtabs_autohide"]
        cfg.save()
        self.app.refresh_windows()

    VTABS_ICONS_WIDTH = 48          # the panel with only the tabs' icons (1.1.16)

    def _toggle_vtabs_icons(self):
        cfg = self.app.config
        cfg["vtabs_icons_only"] = not cfg["vtabs_icons_only"]
        cfg.save()
        self.app.refresh_windows()

    VTABS_MIN = 120                 # the panel with titles: never narrower...
    VTABS_MAX = 720                 # ...nor wider than this, nor than half the screen (1.1.24)

    def vtabs_width_now(self):
        """The width the tab panel has: narrow with only icons, else the user's
        (1.1.24: the width the user gave it, kept in the settings, within
        VTABS_MIN and the smaller of VTABS_MAX and half the screen)."""
        if self.app.config["vtabs_icons_only"]:
            return self.VTABS_ICONS_WIDTH
        return self.vtabs_clamp(self.app.config["vtabs_width"])

    def vtabs_clamp(self, width):
        try:
            w = int(width)
        except (TypeError, ValueError):
            w = 240
        screen = self.screen()
        top = self.VTABS_MAX
        if screen is not None:
            top = min(top, max(self.VTABS_MIN, screen.availableGeometry().width() // 2))
        return max(self.VTABS_MIN, min(top, w))

    def _vtabs_place(self, w):
        """Give the pinned panel width w (the page the rest)."""
        total = self.splitter.width() if self.splitter.isVisible() else self.width()
        self.splitter.setSizes([w, max(200, total - w - self.splitter.handleWidth())])

    def _apply_vtabs_icons(self):
        on = bool(self.app.config["vtabs_icons_only"])
        if self.qml_tabs is not None:
            self.qml_tabs.restyle()
        SP = QStyle.StandardPixmap
        self.vicons_btn.setIcon(_theme(("view-list-details", "view-list-symbolic"), SP.SP_FileDialogDetailedView) if on
                                else _theme(("view-grid", "view-grid-symbolic"), SP.SP_FileDialogListView))
        self.vicons_btn.setToolTip(T("Show the titles of the tabs") if on else
                                   T("Show only the icons of the tabs"))
        self._vhead.setDirection(QBoxLayout.Direction.TopToBottom if on else QBoxLayout.Direction.LeftToRight)
        self.ws_btn_v.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if on
                                         else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.vplus.setText("" if on else T("New tab"))
        before = getattr(self, "_vtabs_icons_state", None)
        if before != on:
            self._vtabs_icons_state = on
            start = self.vtab_panel.width()
            if before is not None and self._vtabs_resize(start, self.vtabs_width_now()):
                return              # the panel glides to its width; the limits are set at the end
        self._vtabs_limits()
        if before != on:
            if not self._vtabs_floating:
                self._vtabs_place(self.vtabs_width_now())
            elif self.vtab_panel.isVisible():
                self.vtab_panel.resize(self.vtabs_width_now(), self.vtab_panel.height())
            self.vtabs.doItemsLayout()
            self.vtabs.viewport().update()

    def _vtabs_limits(self):
        if self.app.config["vtabs_icons_only"]:
            self.vtab_panel.setMinimumWidth(self.VTABS_ICONS_WIDTH)
            self.vtab_panel.setMaximumWidth(self.VTABS_ICONS_WIDTH)
        else:
            self.vtab_panel.setMaximumWidth(16777215)
            self.vtab_panel.setMinimumWidth(self.VTABS_MIN)

    VTABS_RESIZE_MS = 200

    def _vtabs_resize(self, start, end):
        """The panel widens or narrows smoothly between only the icons and the
        titles (1.1.24); the titles' width is the one the user chose. False
        when it changes at once (effects off, the panel not shown)."""
        from .polish import moving
        anim = getattr(self, "_vtabs_width_anim", None)
        if anim is not None:
            anim.stop()
        if start == end or not self.vtab_panel.isVisible() or not moving(self.app.config, "vtabs_resize"):
            return False
        from PyQt6.QtCore import QEasingCurve, QVariantAnimation
        if anim is None:
            anim = self._vtabs_width_anim = QVariantAnimation(self)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.valueChanged.connect(self._vtabs_resize_step)
            anim.finished.connect(self._vtabs_resize_end)
        self.vtab_panel.setMinimumWidth(self.VTABS_ICONS_WIDTH)
        self.vtab_panel.setMaximumWidth(16777215)
        anim.setDuration(effects.duration(self.VTABS_RESIZE_MS))
        anim.setStartValue(int(start))
        anim.setEndValue(int(end))
        self.vtabs.doItemsLayout()
        anim.start()
        return True

    def _vtabs_resize_step(self, w):
        w = int(w)
        if self._vtabs_floating:
            self.vtab_panel.resize(w, self.vtab_panel.height())
        else:
            self._vtabs_place(w)

    def _vtabs_resize_end(self):
        self._vtabs_limits()
        self._vtabs_resize_step(self.vtabs_width_now())
        self.vtabs.doItemsLayout()
        self.vtabs.viewport().update()

    def _apply_vtabs(self, show):
        """show: vertical tabs are in use and the window chrome is visible."""
        self._apply_vtabs_icons()
        if self.qml_tabs is not None:
            self.qml_tabs.place(self.app.config["tabs_position"] == "vertical")
        auto = bool(self.app.config["vtabs_autohide"])
        SP = QStyle.StandardPixmap
        self.vhide_btn.setIcon(_theme(("window-pin", "view-pin-symbolic"), SP.SP_ArrowRight) if auto
                               else _theme(("sidebar-collapse-left", "sidebar-show-symbolic", "go-previous"),
                                           SP.SP_ArrowLeft))
        self.vhide_btn.setToolTip(T("Keep the tabs always visible") if auto else
                                  T("Hide the tabs (they come back when the mouse touches "
                                    "the left edge)"))
        if show and auto:
            if not self._vtabs_floating:
                # 1.1.33 (the owner): the width is the user's, kept only when the user drags
                # the panel's edge (_vtabs_resized). Here the panel's width of the moment was
                # written over it: at a start with the tabs hidden, the smallest one (120)
                self.vtab_panel.setParent(self.centralWidget())
                self._vtabs_floating = True
                self.vtab_panel.hide()
            self.vtab_edge.show()
            # the panel slides in over the page: its own separator line (1.1.19);
            # pinned, the splitter's handle already parts it from the page
            from .polish import part
            self.vtabs_edge.setVisible(part("vtabs_edge"))
        else:
            self._vtabs_timer.stop()
            self._vtabs_hiding = False
            if getattr(self, "_vtabs_anim", None) is not None:
                self._vtabs_anim.stop()
            was_shown = self.vtab_panel.isVisibleTo(self) and not self._vtabs_floating
            if self._vtabs_floating:
                self.splitter.insertWidget(0, self.vtab_panel)
                self.splitter.setStretchFactor(0, 0)
                self._vtabs_floating = False
            self.vtab_edge.hide()
            self.vtabs_edge.hide()
            self.vtab_panel.setVisible(show)
            if show and not was_shown:
                # 1.1.24: the panel comes back (vertical tabs chosen again, the
                # panel pinned again) with the width the user gave it; the
                # splitter alone gave a panel shown again its smallest width
                self._vtabs_place(self.vtabs_width_now())

    def _vtabs_resized(self, *_a):
        """Remember the width the user gave to the tab panel: the only place it is
        kept (the splitter tells only of the user's own moves of its handle)."""
        if self._vtabs_floating or not self.vtab_panel.isVisible() or self.app.config["vtabs_icons_only"]:
            return
        anim = getattr(self, "_vtabs_width_anim", None)
        if anim is not None and anim.state() == anim.State.Running:
            return
        w = self.vtab_panel.width()
        if w < 60 or w == self.app.config["vtabs_width"]:
            return
        self.app.config["vtabs_width"] = w
        timer = getattr(self, "_vtabs_save", None)
        if timer is None:
            from PyQt6.QtCore import QTimer
            timer = self._vtabs_save = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(800)
            timer.timeout.connect(self.app.config.save)
        timer.start()

    def _vtabs_slide(self, x, then=None):
        """Move the floating tab panel to x with a short, easing animation."""
        from PyQt6.QtCore import QEasingCurve, QPoint, QPropertyAnimation

        from . import effects
        ms = 0 if effects.reduced_motion() else int(self.app.config["vtabs_anim_ms"])
        anim = getattr(self, "_vtabs_anim", None)
        if anim is None:
            anim = self._vtabs_anim = QPropertyAnimation(self.vtab_panel, b"pos", self)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.stop()
        try:
            anim.finished.disconnect()
        except TypeError:
            pass
        if ms <= 0:
            self.vtab_panel.move(x, 0)
            if then:
                then()
            return
        anim.setDuration(effects.duration(ms))
        anim.setStartValue(self.vtab_panel.pos())
        anim.setEndValue(QPoint(x, 0))
        if then:
            anim.finished.connect(then)
        anim.start()

    def _vtabs_reveal(self):
        if not self._vtabs_floating:
            return
        hiding = getattr(self, "_vtabs_hiding", False)
        if self.vtab_panel.isVisible() and not hiding:
            return
        root = self.centralWidget()
        # the user's width as when pinned (1.1.33; it was never under 160 here), within half the window
        w = self.VTABS_ICONS_WIDTH if self.app.config["vtabs_icons_only"] else \
            min(self.vtabs_width_now(), max(self.VTABS_MIN, root.width() // 2))
        if not hiding:
            self.vtab_panel.setGeometry(-w, 0, w, root.height())
        self._vtabs_hiding = False
        self.vtab_panel.show()
        self.vtab_panel.raise_()
        self._vtabs_slide(0)
        self._vtabs_timer.start()

    def _vtabs_check(self):
        """Hide the floating tab panel once the mouse has left it."""
        from PyQt6.QtGui import QCursor
        from PyQt6.QtWidgets import QApplication
        if not self._vtabs_floating or not self.vtab_panel.isVisible():
            self._vtabs_timer.stop()
            return
        if QApplication.activePopupWidget() is not None or QApplication.mouseButtons():
            return                       # a menu is open or a tab is being dragged
        if getattr(self, "_vtabs_hiding", False):
            return
        pos = self.vtab_panel.mapFromGlobal(QCursor.pos())
        if not self.vtab_panel.rect().adjusted(-6, -6, 14, 6).contains(pos):
            self._vtabs_hiding = True
            self._vtabs_timer.stop()

            def gone():
                if getattr(self, "_vtabs_hiding", False) and self._vtabs_floating:
                    self.vtab_panel.hide()
                self._vtabs_hiding = False
            self._vtabs_slide(-self.vtab_panel.width(), gone)

    def _apply_toolbar(self):
        """Put the toolbar's buttons where the settings say (see toolbar.py)."""
        from .toolbar import ToolbarLayout, ToolbarMover
        cfg = self.app.config
        by_key = {key: act for key, act, _anchor in self._nav_items}
        self.toolbar_layout = ToolbarLayout.from_config(cfg, list(by_key))
        # the button of an extension that is off is not shown; its place and
        # the user's own choice (toolbar_hidden) stay as they are (1.1.20)
        from . import ikeextensions
        self.toolbar_layout.hidden |= ikeextensions.toolbar_keys_off(cfg)
        if getattr(self, "toolbar_mover", None) is None:
            self.toolbar_mover = ToolbarMover(self)
        # Back and Forward may be hidden; Reload and Home have a fixed place and stay visible.
        self.act_back.setVisible("back" not in self.toolbar_layout.hidden)
        self.act_fwd.setVisible("forward" not in self.toolbar_layout.hidden)
        self._fit_urlbar(place=True)        # puts the buttons that fit in place
        QTimer.singleShot(0, self.toolbar_mover.refresh)

    def _place_toolbar_buttons(self):
        """Make the toolbar hold exactly the buttons to show that fit, in order."""
        from .toolbar import LEFT, RIGHT
        nav, layout, spilled = self.nav, self.toolbar_layout, self.toolbar_spilled
        by_key = {key: act for key, act, _anchor in self._nav_items}
        want_left = [by_key[k] for k in layout.shown(LEFT) if k not in spilled]
        want_right = [by_key[k] for k in layout.shown(RIGHT) if k not in spilled]
        movable = set(by_key.values())
        actions = nav.actions()
        split = actions.index(self.urlbar_act)
        have_left = [a for a in actions[:split] if a in movable]
        have_right = [a for a in actions[split:] if a in movable]
        if have_left != want_left or have_right != want_right:
            nav.setUpdatesEnabled(False)
            try:
                for act in have_left + have_right:
                    nav.removeAction(act)
                for act in want_left:
                    nav.insertAction(self.space_left_act, act)
                for act in want_right:
                    nav.insertAction(self.more_act, act)
            finally:
                nav.setUpdatesEnabled(True)
        for act in getattr(self, "_menu_buttons", (self.act_dark,)):
            btn = nav.widgetForAction(act)
            if isinstance(btn, QToolButton):
                # 1.1.23 (the owner): its icon only; a click opens its menu, as the
                # click on its main part did (the action itself does nothing);
                # 1.1.24: the same for Zoom, Print and Send to device
                btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
                if not btn.property("ike_no_arrow"):
                    # its icon only (1.1.23, polish.RoundHoverStyle), measured so below
                    btn.setProperty("ike_no_arrow", True)
                    self._hover.take(btn)
        # the toolbar builds a new button whenever an action is inserted
        if self.private and (self.act_tb_private in want_left or self.act_tb_private in want_right):
            # the private window's own button stays on, in pink (1.1.34)
            from . import polish
            polish.private_button(nav.widgetForAction(self.act_tb_private), self.act_tb_private)
        for key, act in by_key.items():
            if act in want_left or act in want_right:
                button = nav.widgetForAction(act)
                self.toolbar_mover.attach(key, button)
                if button is not None:
                    self._tool_widths[key] = button.sizeHint().width() + 2
        # what did not fit is listed under the » button
        shown = layout.shown(LEFT) + layout.shown(RIGHT)
        self.more_menu.clear()
        for key in shown:
            if key in spilled:
                self.more_menu.addAction(by_key[key])
        self.more_act.setVisible(bool(spilled))

    def toolbar_layout_changed(self):
        """A button was moved: save the arrangement and show it in every window."""
        cfg = self.app.config
        self.toolbar_layout.store(cfg)
        cfg.save()
        QTimer.singleShot(0, self.app.refresh_toolbars)     # not while a button handles its own event

    def toolbar_metrics_changed(self):
        """The style, the font or the screen scale changed: measure the buttons again."""
        self._tool_widths.clear()
        self._fit_urlbar(place=True)

    def toolbar_zone_start(self, zone):
        """x, in the toolbar, where the first button of an empty zone goes."""
        from .toolbar import LEFT
        if zone == LEFT:
            w = self._nav_spacers[0]
            return w.mapTo(self.nav, w.rect().topLeft()).x() + 1
        w = self.nav.widgetForAction(self.win_sep_act)
        if w is not None and w.isVisible():
            return w.mapTo(self.nav, w.rect().topLeft()).x() - 2
        return self.nav.width() - 4

    _toolbar_hint = None        # the hint's text while a button is ready to be moved

    def toolbar_hint(self, on):
        """Tell in the status bar that a button is ready to be moved. The bar goes with the
        hint whatever it says by then (1.1.44: a menu's status tip had taken the hint's
        place, and the bar stayed, empty, until I.K.E. was closed)."""
        bar = self.statusBar()
        if on:
            self._toolbar_hint = T("Move button to a new position")
            bar.showMessage(self._toolbar_hint)
            bar.show()
        elif self._toolbar_hint:
            self._toolbar_hint = None
            self._hide_status()

    def customise_toolbar(self, on=True):
        """Enter or leave the mode in which the toolbar buttons are arranged."""
        on = bool(on) and not self._fullscreen_page
        self.custom_bar.setVisible(on)
        self.act_customise_done.setEnabled(on)
        self.toolbar_mover.set_customising(on)

    def reset_toolbar(self):
        """Back to the buttons, sides and order of a new installation."""
        from .config import DEFAULTS, TOOLBAR_ITEMS
        from .toolbar import default_layout
        cfg = self.app.config
        first = default_layout(self.toolbar_layout.keys, DEFAULTS, TOOLBAR_ITEMS)
        first.store(cfg)
        cfg["toolbar_hidden"] = [key for key, hide in TOOLBAR_ITEMS if hide]
        cfg.save()
        self.app.refresh_toolbars()

    # ------------------------------------------------------------------
    # window without the system title bar
    # ------------------------------------------------------------------
    EDGE = 5

    WINDOW_BUTTON_SCALE = 1.2         # the window buttons, a little larger than the toolbar icons

    def _build_window_buttons(self, toolbar):
        SP = QStyle.StandardPixmap
        # 1.1.16: a fixed separator, then the menu, fixed right before the window
        # buttons; both stay with the system's title bar, where the menu is last
        self.win_sep_act = toolbar.addSeparator()
        self.menu_act = toolbar.addWidget(self.menu_btn)
        self._win_btns = []
        # the window buttons keep the size they had with 20-pixel toolbar icons (1.1.6 made those 24)
        side = round(20 * self.WINDOW_BUTTON_SCALE)
        for name, fallback, tip, slot in (
                ("window-minimize", SP.SP_TitleBarMinButton, T("Minimize"), self.showMinimized),
                ("window-maximize", SP.SP_TitleBarMaxButton, T("Maximize"), self._toggle_max),
                ("window-close", SP.SP_TitleBarCloseButton, T("Close window"), self.close)):
            if name == "window-close":
                from .closebutton import CloseButtonStyle, WindowCloseButton  # like the tab close button
                b = WindowCloseButton(self, round(CloseButtonStyle.SIZE * self.WINDOW_BUTTON_SCALE))
            else:
                # its hover's circle as large as the close button's disc (1.1.33, the owner: no asymmetry)
                from .closebutton import CloseButtonStyle
                b = WindowButton(self, side, getattr(self.app, "config", None),
                                 disc=round(CloseButtonStyle.SIZE * self.WINDOW_BUTTON_SCALE))
                b.setAutoRaise(True)
                b.setIcon(_theme((name, name + "-symbolic"), fallback))
                b.kind = name[len("window-"):]       # Breeze's own symbol (WindowButton.SYMBOLS)
                if name == "window-maximize":
                    self._max_btn = b
            b.setToolTip(tip)
            b.clicked.connect(slot)
            self._win_btns.append(toolbar.addWidget(b))
        self._frameless = False
        for w in (toolbar, self.menuBar()):
            w.installEventFilter(self)
        self.setMouseTracking(True)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def _update_max_button(self):
        """Maximized or full screen: the "restore" sign (the diamond of Plasma's
        Breeze, as in Dolphin); a window of its own size: "maximize"."""
        b = getattr(self, "_max_btn", None)
        if b is None:
            return
        big = self.isMaximized() or self.isFullScreen()
        SP = QStyle.StandardPixmap
        b.setIcon(_theme(("window-restore", "window-restore-symbolic"), SP.SP_TitleBarNormalButton) if big
                  else _theme(("window-maximize", "window-maximize-symbolic"), SP.SP_TitleBarMaxButton))
        b.kind = "restore" if big else "maximize"
        b.update()
        b.setToolTip(T("Restore") if big else T("Maximize"))

    def _toggle_titlebar(self):
        cfg = self.app.config
        cfg["system_titlebar"] = not cfg["system_titlebar"]
        cfg.save()
        self.app.refresh_windows()

    def _apply_titlebar(self):
        want = not self.app.config["system_titlebar"] and not self.popup
        self.act_titlebar.setChecked(not want)
        for a in self._win_btns:
            a.setVisible(want and not self._fullscreen_page)
        if want != self._frameless:
            self._frameless = want
            visible = self.isVisible()
            self.setWindowFlag(Qt.WindowType.FramelessWindowHint, want)
            if visible:
                self.show()       # changing the flag hides the window
        # a thin border we own, so the window can still be resized by its edges
        m = self.EDGE if (want and not self.isMaximized() and not self.isFullScreen()) else 0
        self.setContentsMargins(m, 0, m, m)

    def _drag_filter(self, obj, event):
        """Drag the window by empty toolbar / tab bar / menu bar space."""
        if obj is getattr(self, "vtab_edge", None):
            if event.type() in (event.Type.Enter, event.Type.MouseMove):
                self._vtabs_reveal()
            return False
        if not getattr(self, "_frameless", False):
            return False
        t = event.type()
        if t not in (event.Type.MouseButtonPress, event.Type.MouseButtonDblClick):
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        pos = event.position().toPoint()
        if obj is self.tabbar:
            empty = self.tabbar.tabAt(pos) < 0
            if t == event.Type.MouseButtonDblClick:
                return False                      # double click there opens a tab
        elif obj is self.menuBar():
            empty = self.menuBar().actionAt(pos) is None
        elif obj is self.nav:
            child = self.nav.childAt(pos)
            empty = (child is None and self.nav.actionAt(pos) is None) \
                or child in getattr(self, "_nav_spacers", ())
        else:
            return False
        if not empty:
            return False
        if t == event.Type.MouseButtonDblClick:
            self._toggle_max()
            return True
        handle = self.windowHandle()
        return bool(handle and handle.startSystemMove())

    def _edges_at(self, pos):
        if not getattr(self, "_frameless", False) or self.isMaximized() or self.isFullScreen():
            return Qt.Edge(0)
        e = Qt.Edge(0)
        if pos.x() <= self.EDGE:
            e |= Qt.Edge.LeftEdge
        if pos.x() >= self.width() - self.EDGE:
            e |= Qt.Edge.RightEdge
        if pos.y() >= self.height() - self.EDGE:
            e |= Qt.Edge.BottomEdge
        return e

    def mouseMoveEvent(self, event):
        e = self._edges_at(event.position().toPoint())
        L, R, Bm = Qt.Edge.LeftEdge, Qt.Edge.RightEdge, Qt.Edge.BottomEdge
        if e == (L | Bm):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif e == (R | Bm):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif e in (L, R):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif e == Bm:
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        e = self._edges_at(event.position().toPoint())
        if e and event.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemResize(e)
            return
        super().mousePressEvent(event)

    def leaveEvent(self, event):
        self.unsetCursor()
        super().leaveEvent(event)

    # ------------------------------------------------------------------
    # Chrome Web Store
    # ------------------------------------------------------------------
    def open_web_store(self):
        from .extensions import STORE_HOME
        self.add_tab(STORE_HOME)

    def install_store_extension(self):
        from .extensions import store_id
        v = self.current_view()
        ext = store_id(v.url().toString()) if v else None
        if not ext:
            self.open_web_store()
            return
        cfg = self.app.config
        if not cfg["experimental_extensions"]:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(T("Extensions"))
            box.setText(T("Extension support is experimental: with some engine versions "
                          "switching an extension on closes the browser. If that happens, "
                          "I.K.E. turns the extension off at the next start. Enable it and "
                          "install?"))
            box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if box.exec() != QMessageBox.StandardButton.Yes:
                return
            cfg["experimental_extensions"] = True
            cfg.save()
        self.app._notify(T("Downloading the extension…"))
        self.app.store.install(ext)

    # ------------------------------------------------------------------
    # helpers shared by several features
    # ------------------------------------------------------------------
    def _take_view(self, view):
        """Remove a view from the tab strip without destroying it."""
        if view is self.split:
            self.unsplit()
        i = self.views.index(view)
        was_current = view is self.current_view()
        self.views.pop(i)
        for w, remove in ((self.tabbar, lambda: self.tabbar.removeTab(i)),
                          (self.vtabs, lambda: self.vtabs.takeItem(i))):
            w.blockSignals(True)
            remove()
            w.blockSignals(False)
        self.stack.removeWidget(view)
        if not self.views:
            self.add_tab()
        elif was_current:
            self.set_current(self.views[min(i, len(self.views) - 1)])
        else:
            self.set_current(self.current_view() or self.views[0])
        self._apply_groups()

    def _adopt_view(self, view):
        view.setParent(self)
        self._insert_view(view, len(self.views))
        self._tab_changed(view)
        self.set_current(view)

    # ------------------------------------------------------------------
    # workspaces
    # ------------------------------------------------------------------
    def _update_ws_buttons(self):
        many = len(self.workspaces) > 1
        for b in (self.ws_btn_h, self.ws_btn_v):
            b.setText(self.workspace if many else "")

    def _fill_ws_menu(self, m):
        m.clear()
        for name in self.workspaces:
            a = m.addAction(_workspace_icon(), "%s  (%d)" % (name, len(self.workspaces[name])))
            a.setCheckable(True)
            a.setChecked(name == self.workspace)
            a.triggered.connect(lambda _c=False, n=name: self.switch_workspace(n))
        m.addSeparator()
        m.addAction(_theme("list-add", QStyle.StandardPixmap.SP_FileDialogNewFolder), T("New workspace…"),
                    self.new_workspace)
        m.addAction(_theme(("edit-rename", "document-edit", "edit-delete"),
                           QStyle.StandardPixmap.SP_FileDialogDetailedView),
                    T("Rename workspace…"), self.rename_workspace)
        d = m.addAction(_theme("edit-delete", QStyle.StandardPixmap.SP_TrashIcon), T("Delete workspace"),
                        self.delete_workspace)
        d.setEnabled(len(self.workspaces) > 1)

    def _activate_ws(self, name):
        self.unsplit()
        self._ws_current[self.workspace] = self.stack.currentWidget()
        self.workspace = name
        self.views = self.workspaces[name]
        self._rebuild(self.tabbar)
        self._rebuild(self.vtabs)
        self._update_ws_buttons()

    def switch_workspace(self, name):
        if name == self.workspace or name not in self.workspaces:
            return
        self._activate_ws(name)
        if not self.views:
            self.add_tab()
        else:
            cur = self._ws_current.get(name)
            self.set_current(cur if cur in self.views else self.views[0])
        from .cybereffects import play
        button = self.ws_btn_v if self.ws_btn_v.isVisible() else self.ws_btn_h
        play(button, self.app.config, "O")

    def new_workspace(self, name=None):
        if not name:
            name, ok = QInputDialog.getText(self, T("New workspace"), T("Name:"))
            if not ok:
                return
        name = name.strip()
        if not name or name in self.workspaces:
            return
        self.workspaces[name] = []
        self.switch_workspace(name)

    def rename_workspace(self, name=None):
        if not name:
            name, ok = QInputDialog.getText(self, T("Rename workspace"), T("Name:"),
                                            text=self.workspace)
            if not ok:
                return
        name = name.strip()
        if not name or name in self.workspaces:
            return
        self.workspaces = {(name if k == self.workspace else k): v
                           for k, v in self.workspaces.items()}
        self.workspace = name
        self.views = self.workspaces[name]
        self._update_ws_buttons()

    def delete_workspace(self):
        if len(self.workspaces) < 2:
            return
        old = self.workspace
        other = next(n for n in self.workspaces if n != old)
        doomed = list(self.views)
        self.switch_workspace(other)
        for v in doomed:
            self._destroy_view(v)
        del self.workspaces[old]
        self._ws_current.pop(old, None)
        self._update_ws_buttons()

    def move_to_workspace(self, view, name):
        if name not in self.workspaces or name == self.workspace or view not in self.views:
            return
        self._take_view(view)
        self.workspaces[name].append(view)
        self.stack.addWidget(view)

    # ------------------------------------------------------------------
    # tab groups
    # ------------------------------------------------------------------
    def group_add(self, view, name=None):
        if not name:
            name, ok = QInputDialog.getText(self, T("New tab group"), T("Name:"))
            if not ok:
                return
        name = name.strip()
        if not name:
            return
        if name not in self.groups:
            colours = group_colours(self.palette())
            self.groups[name] = {"color": colours[len(self.groups) % len(colours)],
                                 "collapsed": False}
        view.group = name
        members = [v for v in self.views if v.group == name and v is not view]
        if members and view in self.views:
            self.views.remove(view)
            self.views.insert(self.views.index(members[-1]) + 1, view)
            self._rebuild(self.tabbar)
            self._rebuild(self.vtabs)
        else:
            self._tab_changed(view)
            self._apply_groups()

    def group_remove(self, view):
        view.group = None
        self._tab_changed(view)
        self._apply_groups()

    def group_toggle(self, name):
        g = self.groups.get(name)
        if g:
            folding = not g["collapsed"]
            # 1.1.24: the group's tabs fold into its first one, and unfold, smoothly
            rows = [i for i, v in enumerate(self.views) if v.group == name][1:]
            before = self._fold_pictures(rows) if folding else None
            g["collapsed"] = folding
            self._apply_groups()
            self._fold(rows, folding, before)

    def _fold_widgets(self):
        from .polish import moving
        if not moving(self.app.config, "group_fold"):
            return []
        out = []
        if self.tabbar.isVisible():
            out.append(("h", self.tabbar))
        if self.vtabs.isVisible():
            out.append(("v", self.vtabs.viewport()))
        return out

    def _fold_span(self, kind, rows):
        """The part of the tab bar (x) or list (y) the rows take, shown."""
        if kind == "h":
            rects = [self.tabbar.tabRect(i) for i in rows if self.tabbar.isTabVisible(i)]
            return (min(r.left() for r in rects), max(r.right() for r in rects) + 1) if rects else None
        rects = [self.vtabs.visualItemRect(self.vtabs.item(i)) for i in rows
                 if self.vtabs.item(i) is not None and not self.vtabs.item(i).isHidden()]
        return (min(r.top() for r in rects), max(r.bottom() for r in rects) + 1) if rects else None

    def _fold_pictures(self, rows):
        out = {}
        for kind, w in self._fold_widgets():
            span = self._fold_span(kind, rows)
            if span is not None:
                out[kind] = (w.grab(), span)
        return out

    def _fold(self, rows, folding, before):
        from .polish import FoldStrip
        self.folds = []
        for kind, w in self._fold_widgets():
            if folding:
                pic = (before or {}).get(kind)
                if pic is None:
                    continue
                picture, span = pic
            else:
                span = self._fold_span(kind, rows)
                if span is None:
                    continue
                picture = w.grab()
            self.folds.append(FoldStrip(w, picture, span, kind == "v", folding))

    def group_close(self, name):
        for v in [v for v in self.views if v.group == name]:
            self.close_tab(v)
        self.groups.pop(name, None)

    def _apply_groups(self):
        used = {v.group for v in self.all_views() if v.group}
        for name in [n for n in self.groups if n not in used]:
            del self.groups[name]
        seen = set()
        cur = self.current_view()
        jump = None
        for i, v in enumerate(self.views):
            g = self.groups.get(v.group) if v.group else None
            hidden = bool(g and g.get("collapsed") and v.group in seen)
            if g and v.group not in seen:
                seen.add(v.group)
                first = v
            if hidden and v is cur:
                jump = first
            self.tabbar.setTabVisible(i, not hidden)
            item = self.vtabs.item(i)
            if item:
                item.setHidden(hidden)
        if self.qml_tabs is not None:
            self.qml_tabs.refresh()
        for v in self.views:
            if v.group:
                self._tab_changed(v)
        if jump is not None:
            self.set_current(jump)

    def _tab_menu_extra(self, m, view):
        g = m.addMenu(_theme(("tab-duplicate", "edit-copy-symbolic"), QStyle.StandardPixmap.SP_DirIcon), T("Tab group"))
        # 1.1.25: every entry with its icon (the texts on one line in every desktop style)
        for name in self.groups:
            a = g.addAction(colour_dot(self.groups[name].get("color")), name)
            a.setCheckable(True)
            a.setChecked(view.group == name)
            a.triggered.connect(lambda _c=False, n=name: self.group_add(view, n))
        g.addAction(_theme("list-add", QStyle.StandardPixmap.SP_FileDialogNewFolder), T("New group…"),
                    lambda: self.group_add(view))
        if view.group:
            g.addSeparator()
            g.addAction(_theme(("list-remove", "edit-delete"), QStyle.StandardPixmap.SP_DialogCancelButton),
                        T("Remove from group"), lambda: self.group_remove(view))
            collapsed = self.groups[view.group]["collapsed"]
            g.addAction(_theme("go-down", QStyle.StandardPixmap.SP_ArrowDown) if collapsed
                        else _theme("go-up", QStyle.StandardPixmap.SP_ArrowUp),
                        T("Expand group") if collapsed else T("Collapse group"),
                        lambda: self.group_toggle(view.group))
            g.addAction(_theme(("window-close", "tab-close"), QStyle.StandardPixmap.SP_TitleBarCloseButton),
                        T("Close group"), lambda: self.group_close(view.group))
        if len(self.workspaces) > 1:
            w = m.addMenu(_workspace_icon(), T("Move to workspace"))
            for name in self.workspaces:
                if name != self.workspace:
                    w.addAction(_workspace_icon(), name, lambda n=name: self.move_to_workspace(view, n))
        if not self.private and self.ext_on("containers"):
            c = m.addMenu(_theme(CONTAINER_ICON, QStyle.StandardPixmap.SP_DirClosedIcon), T("Reopen in container"))
            c.addAction(_theme(("tab-new", "document-new", "window-new"), QStyle.StandardPixmap.SP_FileIcon),
                        T("No container"), lambda: self._reopen_in(view, None))
            for cont in self.app.config["containers"]:
                c.addAction(colour_dot(cont.get("color")), cont["name"],
                            lambda n=cont["name"]: self._reopen_in(view, n))
        if view is self.split:
            m.addAction(_theme(("view-restore", "view-split-left-right", "window-close"),
                               QStyle.StandardPixmap.SP_TitleBarNormalButton),
                        T("Close split view"), self.unsplit)
        elif self.ext_on("split"):
            m.addAction(_theme(("view-split-left-right", "view-dual-symbolic"), QStyle.StandardPixmap.SP_ArrowRight),
                        T("Show on the right (split view)"), lambda: self.split_with(view))
        m.addAction(_theme(("system-suspend", "media-playback-pause-symbolic", "media-playback-pause"),
                           QStyle.StandardPixmap.SP_MediaPause),
                    T("Suspend tab"), lambda: self._suspend(view))

    # ------------------------------------------------------------------
    # containers / profiles
    # ------------------------------------------------------------------
    def _fill_containers(self):
        m = self.m_containers
        m.clear()
        for cont in self.app.config["containers"]:
            # its colour as a dot in the middle of the icon's square, as in the
            # tab menus (1.1.30, the owner: it sat at the top, above the text's middle)
            m.addAction(colour_dot(cont["color"]), cont["name"],
                        lambda n=cont["name"]: self.add_tab(container=n))
        m.addSeparator()
        m.addAction(_theme(("configure", "preferences-system"), QStyle.StandardPixmap.SP_FileDialogDetailedView),
                    T("Manage containers…"), lambda: self.open_settings("privacy"))

    def _reopen_in(self, view, container):
        url = view.pending_url or view.url().toString()
        self.add_tab(url, after=view, container=container, group=view.group)
        self.close_tab(view)

    def _fill_profiles(self):
        from .config import PROFILE
        m = self.m_profiles
        m.clear()
        for name in list_profiles():
            a = m.addAction(_theme(("user-identity", "system-users"), QStyle.StandardPixmap.SP_DirHomeIcon), name)
            a.setCheckable(True)
            a.setChecked(name == PROFILE)
            a.triggered.connect(lambda _c=False, n=name: self.app.launch_profile(n))
        m.addSeparator()
        m.addAction(_theme("list-add", QStyle.StandardPixmap.SP_FileDialogNewFolder), T("New profile…"),
                    self._new_profile)

    def _new_profile(self):
        name, ok = QInputDialog.getText(self, T("New profile"),
                                        T("Name (letters, digits, - and _):"))
        name = "".join(ch for ch in name.strip() if ch.isalnum() or ch in "-_")
        if ok and name:
            self.app.launch_profile(name)

    # ------------------------------------------------------------------
    # split view
    # ------------------------------------------------------------------
    def toggle_split(self):
        if self.split is not None:
            self.unsplit()
            return
        if not self.ext_on("split"):
            return
        cur = self.current_view()
        if cur is None:
            return
        i = self.views.index(cur)
        visible = [v for j, v in enumerate(self.views) if self.tabbar.isTabVisible(j)]
        after = [v for v in visible if self.views.index(v) > i]
        other = after[0] if after else self.add_tab(background=True, after=cur)
        self.split_with(other)

    def split_with(self, view):
        if view is None or view not in self.views or not self.ext_on("split"):
            return
        self.unsplit()
        if self.stack.currentWidget() is view:
            others = [v for v in self.views if v is not view]
            left = others[0] if others else self.add_tab(background=True)
            self.set_current(left)
        if view.pending_url:
            url, view.pending_url = view.pending_url, None
            view.load(QUrl(url))
        self.stack.removeWidget(view)
        self.split_holder.layout().addWidget(view, 1)
        view.show()
        self.split_holder.show()
        self.split = view
        tabmemory.shown(view)                # it may be typed in (ike/tabmemory.py)
        self._split_active = False
        w = max(200, self.content.width() // 2)
        self.content.setSizes([w, w])
        self.split_title.setText(view.title())
        self.act_split.setChecked(True)
        from .cybereffects import later
        handle = self.content.handle(1)
        if handle is not None:
            later(handle, self.app.config, "P", 80)       # once both pages are laid out

    def unsplit(self):
        view = self.split
        if view is None:
            return
        self.split = None
        active, self._split_active = self._split_active, False
        self.split_holder.layout().removeWidget(view)
        self.stack.addWidget(view)
        self.split_holder.hide()
        self.act_split.setChecked(False)
        if active and view in self.views:
            self.set_current(view)
        elif view in self.views:
            view.last_active = time.time()      # left: what was typed there, asked once (1.1.37)
            tabmemory.note_left(view)

    def _focus_changed(self, _old, new):
        if new is None or self.split is None or self._restoring:
            return
        try:
            if new is self.split or self.split.isAncestorOf(new):
                if not self._split_active:
                    self.set_current(self.split)
            elif self._split_active:
                cur = self.stack.currentWidget()
                if cur is not None and (cur is new or cur.isAncestorOf(new)):
                    self.set_current(cur)
        except RuntimeError:
            pass

    # ------------------------------------------------------------------
    # suspension of inactive tabs
    # ------------------------------------------------------------------
    def _suspend(self, view):
        if (view is self.stack.currentWidget() or view is self.split or view.sleeping
                or view.pending_url or getattr(view, "loading", False)):
            return False
        if view.url().scheme() not in ("http", "https", "file"):
            return False
        # 1.1.37: only where the engine agrees (typed text, a sign-in pop-up's
        # opener, a camera or a screen shared stay; ike/tabmemory.py)
        if not tabmemory.discard(view):
            return False
        view.sleeping = True
        self._tab_changed(view)
        return True

    def sleep_inactive(self, minutes, force=False):
        now = time.time()
        n = 0
        for v in self.all_views():
            if force or now - v.last_active >= minutes * 60:
                n += self.sleep_view(v)
        return n

    def sleep_view(self, v):
        """Suspend one tab (of any workspace) if it may be; True when it was."""
        if v in self.views:
            return bool(self._suspend(v))
        # a tab of another workspace: the same checks as _suspend (1.1.18,
        # independent review: one playing sound or loading was suspended too)
        if v.sleeping or v.pending_url or getattr(v, "loading", False):
            return False
        try:
            if v.url().scheme() not in ("http", "https", "file"):
                return False
        except RuntimeError:
            return False
        if not tabmemory.discard(v):
            return False
        v.sleeping = True
        return True

    # ------------------------------------------------------------------
    # reader mode / translation / floating video
    # ------------------------------------------------------------------
    def search_tabs(self):
        TabSearch(self).exec()

    def toggle_reader(self):
        v = self.current_view()
        if not v or v.url().scheme() not in ("http", "https", "file"):
            return
        if v.reader:
            v.reload()
            return
        src = (RES_DIR / "reader.js").read_text("utf-8")
        from . import polish
        from .webview import READER_PREFIX
        cfg = self.app.config
        prefs = {"theme": cfg["reader_theme"], "size": cfg["reader_size"], "tools": polish.part("reader_tools"),
                 "width": cfg["reader_width"], "font": cfg["reader_font"],
                 "prefix": READER_PREFIX,
                 "labels": {"smaller": T("Zoom out"), "larger": T("Zoom in"), "light": T("Light"),
                            "sepia": T("Sepia"), "dark": T("Dark"), "minutes": T("%d min read"),
                            "narrow": T("Narrow column"), "medium": T("Medium column"),
                            "wide": T("Wide column"), "serif": T("Serif font"),
                            "sans": T("Sans-serif font")}}
        src = "var IKE_READER = %s;\n%s" % (json.dumps(prefs), src)

        def done(ok):
            if ok:
                v.reader = True
            else:
                self.app._notify(T("No article text was found on this page."))
        # in I.K.E.'s own world: the page's scripts do not see the settings
        v.page().runJavaScript(src, 1, done)

    def translate_page(self, lang=None, src="auto"):
        """Translate the page in front in place with I.K.E.'s local engine."""
        view = self.current_view()
        if not view or view.url().scheme() not in ("http", "https") or not self.ext_on("translate"):
            return False
        return self._translate_local(view, lang or self.translate_target(), src)

    def translate_target(self):
        """The language pages are translated into: the one chosen in the panel, else I.K.E.'s."""
        chosen = getattr(self, "_private_translate_target", "") if self.private else ""
        chosen = chosen or self.app.config.get("translate_target")
        return chosen if isinstance(chosen, str) and chosen else i18n.current()

    def translate_tier(self):
        """The models the local engine prefers: the panel's choice in a private window, else Settings'."""
        from .translatehw import chosen_tier

        chosen = getattr(self, "_private_translate_tier", "") if self.private else ""
        return chosen if chosen in ("fast", "quality") else chosen_tier(self.app.config)

    def show_original(self):
        """Restore the original text and pause automatic translation for this site in the tab."""
        view = self.current_view()
        if not view or not self.translate_local_active(view):
            return False
        view.translate_skip = view.url().host().lower()
        self._stop_local_translation(view)
        return True

    def translate_always(self, view):
        """Reset the tab's automatic translation override when it leaves a site."""
        if getattr(view, "translate_skip", None) not in (None, view.url().host().lower()):
            view.translate_skip = None
        # The local engine starts after language detection at loadFinished.

    def _local_translation_route(self, source, target):
        from .translatehw import load_catalog
        from .translatepanel import has_local_translation, local_translation_route

        try:
            catalog = load_catalog()
            route = local_translation_route(source, target, catalog, self.translate_tier())
            if not has_local_translation(route, catalog):
                # "Quality" chosen, its model not downloaded yet: the fast models already here
                # translate meanwhile (the Translate panel offers the download)
                route = local_translation_route(source, target, catalog)
            return tuple(model["id"] for model in route) if has_local_translation(route, catalog) else ()
        except (OSError, ValueError):
            return ()

    def _translation_manager(self, view):
        from .localtranslate import TranslationManager

        manager = TranslationManager.for_application()
        self.app._ike_translation_manager = manager
        profile = view.page().profile()
        if not hasattr(profile, "_ike_translation_key"):
            key = profile._ike_translation_key = object()
            profile.destroyed.connect(lambda _obj=None, key=key: manager.close_profile(key))
        if not hasattr(view, "_ike_translation_key"):
            key = view._ike_translation_key = object()
            view.destroyed.connect(lambda _obj=None, key=key: manager.close_tab(key))
        if not getattr(view, "_ike_translation_hooks", False):
            view._ike_translation_hooks = True
            view.loadStarted.connect(lambda: self._translation_load_started(view))
        self._focus_translation_tab()
        return manager, profile._ike_translation_key, view._ike_translation_key

    def _focus_translation_tab(self):
        manager = getattr(self.app, "_ike_translation_manager", None)
        if manager is not None:
            manager.set_active_tab(getattr(self.current_view(), "_ike_translation_key", self))

    @staticmethod
    def translate_local_active(view):
        return bool(getattr(view, "_ike_translation_mode", None))

    def _translate_local(self, view, target, source="auto", *, automatic=False):
        from PyQt6.QtWebEngineCore import QWebEngineScript

        from .translate import same_language
        from .translatebridge import page_origin

        page = view.page()
        origin = page_origin(page)
        bridge = getattr(page, "_ike_translate_bridge", None)
        if not origin or bridge is None or getattr(view, "loading", False):
            return False

        declared = getattr(view, "_ike_translation_language", "")
        source = declared if source in (None, "", "auto") else source
        if same_language(source, target):
            return False
        route = self._local_translation_route(source, target)
        if not route:
            if not automatic:
                self.app._notify(T("Local translation is unavailable for this language pair."))
            return False
        try:
            resource = (RES_DIR / "translate.js").read_text(encoding="utf-8")
        except OSError:
            return False
        self._stop_local_translation(view)
        manager, profile, tab = self._translation_manager(view)
        generation = getattr(view, "_ike_translation_generation", 0) + 1
        view._ike_translation_generation = generation
        if not bridge.enable(manager, profile, tab, generation, route):
            return False
        view._ike_translation_mode = (origin, source, target, declared)
        view._ike_translation_blocks = 0
        if not getattr(bridge, "_ike_activity_connected", False):
            bridge._ike_activity_connected = True
            bridge.activityChanged.connect(lambda busy: self._translation_activity(view, busy))
            bridge.translated.connect(lambda reply: self._translation_reply(view, reply))
        script = QWebEngineScript()
        script.setName("ike-local-translation")
        script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        script.setSourceCode("if (location.origin === " + json.dumps(origin) + ") {\n" + resource + "\n}")
        page.scripts().insert(script)
        args = ", ".join(map(json.dumps, (generation, origin, source)))
        page.runJavaScript(script.sourceCode() + "\nwindow.__ikeTranslate?.start(" + args + ");", 1)
        self._update_translation_button()
        return True

    def _translation_load_started(self, view):
        view._ike_translation_language = ""
        view._ike_translation_available = False
        view._ike_translation_generation = getattr(view, "_ike_translation_generation", 0) + 1
        self.app._ike_translation_manager.set_generation(view._ike_translation_key, view._ike_translation_generation)
        self._stop_local_translation(view, restore=False, keep_mode=True)

    def _stop_local_translation(self, view, *, restore=True, keep_mode=False):
        if not self.translate_local_active(view):
            return
        if not keep_mode:
            view._ike_translation_mode = None
        page = view.page()
        if page is not None:
            bridge = getattr(page, "_ike_translate_bridge", None)
            if bridge is not None:
                bridge.disable()
            # Carry the translation choice across navigation, and enable its script
            # again only after the new document passes language and privacy checks.
            scripts = page.scripts()
            for script in scripts.find("ike-local-translation"):
                scripts.remove(script)
            if restore:
                page.runJavaScript("window.__ikeTranslate?.stop()", 1)
        view._ike_translation_busy = False
        self._update_translation_button()

    def _translation_activity(self, view, busy):
        view._ike_translation_busy = busy
        if view is self.current_view():
            self._update_translation_button()
            _, panel = self.panel_of("translate")
            if panel is not None:
                panel.translation_activity_changed(view)

    def _translation_reply(self, view, reply):
        # The bridge emits its own validated response envelope for this document.
        rows = json.loads(reply).get("out", ())
        first = not view._ike_translation_blocks
        view._ike_translation_blocks += len(rows)
        if rows and view is self.current_view():
            _, panel = self.panel_of("translate")
            if panel is not None:
                panel.translation_activity_changed(view)
                if first:
                    from .cybereffects import play
                    if getattr(view, "_ike_translation_mode", None):
                        play(panel, self.app.config, "E", area=QRect(0, 0, panel.width(), 40))

    def translation_progress(self, view):
        """Completed blocks and the total currently discovered by the bridge."""
        if not self.translate_local_active(view):
            return 0, 0
        bridge = view.page()._ike_translate_bridge
        manager = bridge._manager
        done = getattr(view, "_ike_translation_blocks", 0)
        pending = sum(len(manager._requests[ident].keys) for ident in bridge._pending.values()
                      if ident in manager._requests) if manager is not None else 0
        return done, done + pending

    def translation_engine_usage(self):
        manager = getattr(self.app, "_ike_translation_manager", None)
        if manager is None or not manager.running:
            return False, 0
        from .localtranslate import _rss_bytes
        pid = manager._process.processId()
        return True, _rss_bytes(pid) if pid else 0

    def _refresh_translation_offer(self, view):
        from . import translate

        language = getattr(view, "_ike_translation_language", "")
        host = view.url().host()
        view._ike_translation_available = bool(
            self.ext_on("translate") and view.url().scheme() in ("http", "https")
            and language and not translate.same_language(language, self.translate_target())
            and not translate.excluded(self.app.config, host, language))

    def refresh_translation_offers(self):
        for window in self.app.windows:
            for view in window.views:
                window._refresh_translation_offer(view)
            window._update_translation_button()

    def apply_automatic_translation(self, view):
        from . import translate
        from .translatebridge import page_origin

        cfg = self.app.config
        language = getattr(view, "_ike_translation_language", "")
        host = view.url().host().lower()
        if (not self.ext_on("translate") or not language or not host
                or getattr(view, "_ike_translation_sensitive", True) or translate.excluded(cfg, host, language)):
            return False
        mode = getattr(view, "_ike_translation_mode", None)
        if mode and mode[0] == page_origin(view.page()) and (mode[3] or mode[1]) == language:
            return self._translate_local(view, mode[2], mode[1], automatic=True)
        if self.private or getattr(view, "translate_skip", None) == host:
            return False
        if (translate.always(cfg, host)
                or translate.preference(cfg, "translate_always_languages", translate.language_code(language))):
            return self._translate_local(view, self.translate_target(), language, automatic=True)
        return False

    def _detect_translation_language(self, view, ok):
        from .translatebridge import page_origin

        view._ike_translation_language = ""
        view._ike_translation_available = False
        if not ok or not self.ext_on("translate") or not page_origin(view.page()):
            self._stop_local_translation(view, restore=False)
            if view is self.current_view():
                self._update_translation_button()
            return
        page = view.page()
        url = view.url()
        loads = getattr(view, "_ike_loads", 0)

        def detected(result):
            from PyQt6 import sip

            from .config import SENSITIVE_HOSTS
            from .langdetect import detect_language

            if (sip.isdeleted(view) or view.page() is not page or view.url() != url
                    or getattr(view, "_ike_loads", 0) != loads):
                return
            if not isinstance(result, list) or len(result) != 3:
                self._stop_local_translation(view, restore=False)
                return
            view._ike_translation_language = detect_language(result[0], result[1], translation_sources())
            view._ike_translation_sensitive = bool(result[2] or url.host().lower() in SENSITIVE_HOSTS)
            self._refresh_translation_offer(view)
            if not self.apply_automatic_translation(view) and self.translate_local_active(view):
                self._stop_local_translation(view, restore=False)
            _, panel = self.panel_of("translate")
            if panel is not None:
                panel.translation_language_changed(view)
            if view is self.current_view():
                self._update_translation_button()

        page.runJavaScript("""[
            document.documentElement.lang,
            (document.querySelector('main, article') || document.body)?.textContent.slice(0, 2048) || '',
            !!document.querySelector('input[type=password], [autocomplete^=cc-]')
        ]""", 1, detected)

    def _update_translation_button(self):
        pulse = getattr(self, "translate_pulse", None)
        if pulse is None:
            return
        action = self.act_tb_translate
        view = self.current_view()
        if not action.isEnabled() or not action.isVisible() or getattr(view, "loading", False):
            view = None
        state, title = "", T("Translate")
        if view and getattr(view, "_ike_translation_busy", False):
            state, title = "working", T("Translating…")
        elif view and self.translate_local_active(view):
            state, title = "translated", T("Page translated")
        elif view and getattr(view, "_ike_translation_available", False):
            state, title = "available", T("Translation available")
        action.setToolTip(title)
        action.setStatusTip(title)
        action.setChecked(state in ("working", "translated"))
        pulse.display(view, state)

    def translate_local_selection(self, view, text, position):
        from .langdetect import detect_language

        source = detect_language(getattr(view, "_ike_translation_language", ""), text, translation_sources())
        route = self._local_translation_route(source, self.translate_target())
        if not route:
            self.app._notify(T("Local translation is unavailable for this language pair."))
            return
        from PyQt6.QtWidgets import QFrame

        manager, profile, tab = self._translation_manager(view)
        generation = getattr(view, "_ike_translation_generation", 0)
        popup = QFrame(view, Qt.WindowType.Popup)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(popup)
        label = QLabel(T("Translating…"), popup)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setMaximumWidth(360)
        layout.addWidget(label)
        ident = manager.submit(profile, tab, generation, route, [{"k": "selection", "runs": [text[:1500]]}])
        if ident is None:
            popup.deleteLater()
            return

        def translated(done, rows):
            if done == ident:
                label.setText(rows[0]["runs"][0])
                popup.adjustSize()

        def failed(done, _reason):
            if done == ident:
                label.setText(T("Local translation is unavailable for this language pair."))

        def close():
            manager.cancel(ident)
            manager.translated.disconnect(translated)
            manager.failed.disconnect(failed)

        popup.destroyed.connect(close)
        view.loadStarted.connect(popup.close)
        manager.translated.connect(translated)
        manager.failed.connect(failed)
        popup.move(view.mapToGlobal(position))
        popup.show()

    def float_video(self):
        v = self.current_view()
        if not v or v.url().scheme() not in ("http", "https", "file") or not self.ext_on("pip"):
            return

        def found(has_video):
            if not has_video:
                self.app._notify(T("No video was found on this page."))
                return
            self._take_view(v)
            win = FloatingVideo(self, v)
            self._floating.append(win)
            win.destroyed.connect(lambda _o=None, w=win: self._floating.remove(w)
                                  if w in self._floating else None)
            win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            win.show()
        v.page().runJavaScript("document.querySelector('video')!==null", 0, found)

    def fill_login(self):
        v = self.current_view()
        if v and self.ext_on("passwords"):
            self.app.passwords.fill(v, interactive=True)

    # ------------------------------------------------------------------
    # permissions of the current site
    # ------------------------------------------------------------------
    def site_permissions(self, reset=False):
        global _PERM_LABELS
        v = self.current_view()
        if not v or v.url().scheme() not in ("http", "https"):
            return []
        from PyQt6.QtWebEngineCore import QWebEnginePermission as P
        if _PERM_LABELS is None:
            PT = P.PermissionType
            _PERM_LABELS = {
                PT.Geolocation: "location", PT.MediaAudioCapture: "microphone",
                PT.MediaVideoCapture: "camera", PT.MediaAudioVideoCapture: "camera and microphone",
                PT.Notifications: "notifications", PT.DesktopVideoCapture: "screen",
                PT.DesktopAudioVideoCapture: "screen and audio",
                PT.ClipboardReadWrite: "clipboard", PT.LocalFontsAccess: "fonts",
            }
        out = []
        try:
            origin = QUrl(v.url().toString(QUrl.UrlFormattingOption.RemovePath
                                           | QUrl.UrlFormattingOption.RemoveQuery
                                           | QUrl.UrlFormattingOption.RemoveFragment))
            for perm in v.page().profile().listPermissionsForOrigin(origin):
                if perm.state() == P.State.Ask:
                    continue
                if reset:
                    perm.reset()
                    continue
                mark = "✓" if perm.state() == P.State.Granted else "✗"
                out.append("%s %s" % (T(_PERM_LABELS.get(perm.permissionType(), "other")), mark))
        except Exception:      # the engine's store, asked for a tab that may be closing: its failures are unlisted
            pass
        return out

    # ------------------------------------------------------------------
    # session
    # ------------------------------------------------------------------
    def session_data(self):
        out = []
        for name, views in self.workspaces.items():
            tabs = []
            cur = 0
            active = self._ws_current.get(name) if name != self.workspace else self.current_view()
            for v in views:
                url = v.pending_url or v.url().toString()
                if not url:
                    continue
                if v is active:
                    cur = len(tabs)
                tabs.append({"url": url, "title": v.title() or v.saved_title or "",
                             "group": v.group, "container": v.container})
            out.append({"name": name, "tabs": tabs, "current": cur})
        return {"workspaces": out, "active": self.workspace, "groups": self.groups}

    @staticmethod
    def session_shown(data, config):
        """(workspace's place, tab's place, address) of the tab a window restored from `data`
        shows first, or None: the page asked for while the window is built (1.1.44; a tab of a
        container has another profile and is asked for as before)."""
        try:
            if "workspaces" not in data:        # an older format
                data = {"workspaces": [{"current": data.get("current", 0),
                                        "tabs": [{"url": u} for u in data.get("urls", []) if u]}]}
            kept = [(ws, [t for t in ws.get("tabs", []) if t.get("url")]) for ws in data["workspaces"]]
            kept = [(ws, tabs) for ws, tabs in kept if tabs]
            if not kept:
                return None
            names = [ws.get("name") or T("Main") for ws, _tabs in kept]
            # the workspace in front: the one named, the last one of the list otherwise (as restore_session)
            w = names.index(data["active"]) if data.get("active") in names else len(names) - 1
            if names.count(names[w]) > 1:
                return None
            ws, tabs = kept[w]
            i = min(max(ws.get("current", 0), 0), len(tabs) - 1)
            tab = tabs[i]
            if tab.get("container") in {c["name"] for c in config["containers"]} or not isinstance(tab["url"], str):
                return None
            return w, i, tab["url"]
        except (AttributeError, KeyError, TypeError, ValueError):
            return None

    def restore_session(self, data):
        """Fill a new, empty window from session_data() output."""
        shown = self.session_shown(data, self.app.config) if getattr(self, "_early", None) is not None else None
        if "workspaces" not in data:            # an older format
            data = {"workspaces": [{"name": self.workspace, "current": data.get("current", 0),
                                    "tabs": [{"url": u} for u in data.get("urls", []) if u]}]}
        lazy = bool(self.app.config["lazy_restore"])
        self.groups = {k: dict(v) for k, v in (data.get("groups") or {}).items()}
        containers = {c["name"] for c in self.app.config["containers"]}
        self._restoring = True
        first = True
        currents = {}
        place = -1
        for ws in data["workspaces"]:
            tabs = [t for t in ws.get("tabs", []) if t.get("url")]
            if not tabs:
                continue
            place += 1
            name = ws.get("name") or T("Main")
            if first:
                self.workspaces = {name: self.views}
                self.workspace = name
                first = False
            else:
                self.workspaces[name] = []
                self._activate_ws(name)
            for i, t in enumerate(tabs):
                cont = t.get("container") if t.get("container") in containers else None
                # the page asked for while the window was built goes to the tab shown first, only
                self.add_tab(t["url"], background=True, lazy=True, title=t.get("title"),
                             group=t.get("group"), container=cont,
                             early=shown is not None and shown[:2] == (place, i))
            currents[name] = min(max(ws.get("current", 0), 0), len(self.views) - 1)
        self._restoring = False
        self._drop_early()                      # asked for, and no tab took it
        if first:
            return False
        for name, views in self.workspaces.items():
            self._ws_current[name] = views[currents.get(name, 0)]
        active = data.get("active") if data.get("active") in self.workspaces else self.workspace
        if active != self.workspace:
            self._activate_ws(active)
        cur = self._ws_current[self.workspace]
        if not lazy:
            for v in self.all_views():
                if v.pending_url and v is not cur:
                    url, v.pending_url = v.pending_url, None
                    v.load(QUrl(url))
        self.set_current(cur)
        self._apply_groups()
        self._update_ws_buttons()
        return True


class WindowButton(QToolButton):
    """Minimize / maximize: a tool button whose icon keeps its own size (inside a
    toolbar Qt would draw it at the toolbar's icon size). Under the mouse a circle
    comes in, as the close button's red one (1.1.6); since 1.1.33 as Breeze's
    window buttons in Dolphin: full, in the text's colour, the symbol on it in
    the window's colour; since 1.1.34 the symbol is Breeze's own drawing too
    (SYMBOLS), not the icon theme's picture."""

    def __init__(self, parent, side, config=None, disc=None):
        super().__init__(parent)
        self.setProperty("ike_own_hover", True)      # its own circle (polish.HoverGlides leaves it)
        self._side = side
        self._disc = disc               # the hover circle's diameter: the close button's disc
        from .effects import Glide
        self._glide = Glide(self, config, self.update)

    def enterEvent(self, event):
        super().enterEvent(event)
        self._glide.to(1)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._glide.to(0)

    def _option(self):
        from PyQt6.QtWidgets import QStyleOptionToolButton
        opt = QStyleOptionToolButton()
        self.initStyleOption(opt)
        opt.iconSize = QSize(self._side, self._side)
        return opt

    def sizeHint(self):
        opt = self._option()
        hint = self.style().sizeFromContents(QStyle.ContentsType.CT_ToolButton, opt, opt.iconSize, self)
        if self._disc:
            # as large as the close button (closebutton.WindowCloseButton.sizeHint)
            side = max(hint.height(), self._disc + 8)
            return QSize(side, side)
        return hint

    def circle(self):
        """The hover's circle, in the middle of the button (the close button's disc's size)."""
        from PyQt6.QtCore import QRectF
        d = float(self._disc) if self._disc else min(self.width(), self.height()) - 4
        return QRectF((self.width() - d) / 2, (self.height() - d) / 2, d, d)

    def minimumSizeHint(self):
        return self.sizeHint()

    # Breeze's own window buttons (kdecoration/breezebutton.cpp, drawIcon), in
    # the 18 units of the button's circle
    SYMBOLS = {
        "minimize": ((4, 7), (9, 12), (14, 7)),
        "maximize": ((4, 11), (9, 6), (14, 11)),
        "restore": ((4, 9), (9, 4), (14, 9), (9, 14)),     # closed: the diamond
    }

    def colours(self, level, pressed):
        """(circle, symbol) as Breeze's decoration: nothing at rest and the symbol
        in the text's colour; under the mouse a circle in the text's colour
        coming in, the symbol turning to the window's colour; pressed, the
        circle the window's colour mixed 30 % toward the text's."""
        from PyQt6.QtGui import QColor, QPalette

        from .effects import blend
        pal = self.palette()
        title = QColor(pal.color(QPalette.ColorRole.Window))
        font = QColor(pal.color(QPalette.ColorRole.WindowText))
        if pressed:
            return blend(title, font, 0.3), title
        level = max(0.0, min(1.0, level))
        if level <= 0:
            return None, font
        circle = QColor(font)
        circle.setAlphaF(font.alphaF() * level)
        return circle, blend(font, title, level)

    def paintEvent(self, event):
        from . import polish
        if not polish.part("window_hover"):
            from PyQt6.QtWidgets import QStylePainter
            p = QStylePainter(self)
            p.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, self._option())
            return
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QPainter, QPen, QPolygonF

        from .closebutton import BREEZE_PEN
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        circle = self.circle()
        # 1.1.34 (the owner): exactly KDE's own buttons, as Breeze's source draws them
        fill, ink = self.colours(self._glide.value, self.isDown() and self.isEnabled())
        if not self.isEnabled():
            fill = None
            ink.setAlphaF(ink.alphaF() * 0.5)
        if fill is not None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fill)
            p.drawEllipse(circle)
        if polish.keyboard_focus(self):          # reached with Tab: Breeze's ring
            polish.focus_ring(p, circle.adjusted(-1.5, -1.5, 1.5, 1.5), self.palette())
        u = circle.width() / 18.0
        pen = QPen(ink, max(BREEZE_PEN, BREEZE_PEN * u))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        kind = getattr(self, "kind", "minimize")
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin if kind == "restore" else Qt.PenJoinStyle.MiterJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        points = QPolygonF([QPointF(circle.left() + x * u, circle.top() + y * u)
                            for x, y in self.SYMBOLS.get(kind, self.SYMBOLS["minimize"])])
        if kind == "restore":
            p.drawPolygon(points)
        else:
            p.drawPolyline(points)
        p.end()
