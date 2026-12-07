"""Going places in the browser window, and the page's state kept in step: addresses, reload and stop,
zoom, full screen, the notices over the page, the title, the address bar and the loading marks (a part of
BrowserWindow, window.py)."""

import os
import time

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import QFileDialog, QStyle

from . import APP_NAME, cardlight, effects, polish
from .i18n import T
from .urlbar import _URLISH, is_not_secure
from .webview import WebView
from .windowparts import NEWTAB, icon, plain_icon


class WindowNavigation:
    """Navigation and page state of BrowserWindow."""

    def _link_hovered(self, view, url):
        """The address of the link under the mouse, over the page (1.1.30)."""
        self.link_preview.show_url(url if view is self.current_view() else "")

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
