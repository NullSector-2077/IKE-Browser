"""The browser window's layout: tabs on the side or on top, the menu bar and the bookmarks bar shown or
hidden, the toolbar's chosen buttons, and the address bar's width as the window changes size (a part of
BrowserWindow, window.py)."""

from PyQt6.QtCore import QPoint, QTimer
from PyQt6.QtWidgets import QMenu, QStyle, QToolButton

from . import effects, toolpress
from .i18n import T
from .windowparts import NEWTAB, icon


class WindowLayout:
    """The layout of BrowserWindow."""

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
