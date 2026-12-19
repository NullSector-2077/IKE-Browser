"""The browser window's tabs: opening, choosing, moving, closing and reopening them, their icons and
sound, their menu, tearing a tab off into a window of its own, and the tab previews (a part of BrowserWindow,
window.py)."""

import os
import time

from PyQt6.QtCore import QEvent, QPoint, Qt, QTimer, QUrl
from PyQt6.QtGui import QIcon
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import QListWidgetItem, QMenu, QStyle

from . import effects, polish, tabmemory
from .features import tab_icon
from .i18n import T
from .tabs import AUDIO_ROLE
from .webview import WebView
from .windowparts import NEWTAB, icon, plain_icon


class WindowTabs:
    """The tabs of BrowserWindow."""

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
            self._preview_at(-1, None)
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
        shown = self._preview_at(i, obj.mapToGlobal(pos), again=t == QEvent.Type.ToolTip)
        return shown and t == QEvent.Type.ToolTip

    def _preview_at(self, i, global_pos, again=True):
        """The preview card of tab i at global_pos (-1: none); True when it shows it. again=False: a
        card already showing tab i stays where it is. Both the classic bars and Cyber QML's strip
        (qmltabs.py) ask here."""
        prev = getattr(self, "_preview", None)
        view = self.views[i] if 0 <= i < len(self.views) else None
        pm = getattr(view, "preview", None)
        if view is None or pm is None or view is self.current_view():
            if prev is not None:
                prev.hide_preview()
            return False
        if prev is None:
            from .tabpreview import TabPreview
            prev = self._preview = TabPreview(self)
        if not again and prev.index == i:
            return False
        tip = self.tabbar.tabToolTip(i) or view.title()
        prev.show_for(i, pm, tip, global_pos, view)
        return True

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
