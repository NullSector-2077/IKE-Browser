"""The panels under the browser window's toolbar buttons (search engine, dark mode, zoom, translation,
downloads, and the downloads' marks on the toolbar) and the shield: its count, its colour, the site's
confirmation and its dangers (a part of BrowserWindow, window.py)."""

import time

from PyQt6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, Qt, QTimer
from PyQt6.QtGui import QActionGroup, QCursor, QGuiApplication, QIcon
from PyQt6.QtWidgets import QFrame, QMenu, QWidgetAction

from . import effects, polish
from .config import LEVEL_NAMES, LEVELS, rank
from .i18n import T
from .shieldpanel import TOOLBAR_LETTER, TOOLBAR_SHIELD_GROW, shield_icon
from .urlbar import is_not_secure
from .windowparts import _t, icon


class WindowPanels:
    """The toolbar's panels and the shield of BrowserWindow."""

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
