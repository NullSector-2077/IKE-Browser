"""The Settings pages Appearance and Tabs and windows: colours, themes and icons, the bars and the toolbar's
buttons, the graphics card, where the tabs are and how windows open, and their saving (a part of
SettingsDialog, settingsdialog.py)."""

from PyQt6.QtWidgets import QComboBox, QDialog, QFormLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .config import INTERFACE_CHOICES, TOOLBAR_ITEMS
from .dialogs import ThemeEditor, _row, _who, _with_hint, _WrapLabel, _wrapping
from .i18n import T
from .uistyle import Switch


class SettingsAppearance:
    """The pages Appearance and Tabs and windows of SettingsDialog."""

    def _graphics_card(self, f):
        """1.1.46 (the owner): "Use the graphics card for everything possible", and under it a line for
        each thing it concerns saying who draws it now and why: the bars' lights as I.K.E. found them
        (cardlight.py), the rest as the web engine reports it on chrome://gpu (gpustatus.py)."""
        from . import cardlight, gpustatus
        self.gpu_all = Switch(T("Use the graphics card for everything possible (after a restart)"))
        self.gpu_all.setChecked(bool(self.cfg["gpu_all"]))
        _row(f, "", _wrapping(self.gpu_all), T(
            "Off: the web engine chooses by itself when to use the graphics card. On: I.K.E. asks it to use "
            "the card where it would not by itself (a driver it does not trust, the drawing of pages, "
            "videos, the new tab page's lights) and puts the bars' lights on it in every window; on a computer "
            "without a graphics card nothing changes. If I.K.E. then does not close normally, this turns itself off. The lines below say who draws now and "
            "why; the address chrome://gpu shows the web engine's own report."))
        self._nvidia_video(f)
        card, why, name = cardlight.who_draws(self.app.active_window())
        lines = {"bars": _WrapLabel(_who(card, T(why) % name if name else T(why)))}
        lines.update((key, _WrapLabel(T("Asking the web engine…"))) for key in gpustatus.ITEMS)
        for key, label in (("bars", T("Bars' lights")), ("newtab", T("New tab page: logo, name and planet")),
                           ("video", T("Videos")), ("pages", T("Web pages"))):
            lines[key].setWordWrap(True)
            row = QHBoxLayout()           # in a row of its own: Breeze's form, whose fields grow only
            row.addWidget(lines[key], 1)  # when they ask to, gave a lone wrapped text one line's height
            _row(f, label, row)
        gpustatus.ask(self, lambda report: self._engine_said(lines, report))

    def _nvidia_video(self, f):
        """1.1.48 (the owner): an NVIDIA card's video decoding as a choice of its own under the switch,
        shown only with such a card: it goes through a translator the web engine does not support
        (app.NVIDIA_TRIAL), so it turns itself off after a bad end while the card decoded."""
        from .app import nvidia_card
        self.nvidia_video = Switch(T("Videos decoded by the NVIDIA card (experimental, after a restart)"))
        self.nvidia_video.setChecked(bool(self.cfg["gpu_nvidia_video"]))
        self.nvidia_video.setEnabled(self.gpu_all.isChecked())
        self.gpu_all.toggled.connect(self.nvidia_video.setEnabled)
        if not nvidia_card():
            return
        _row(f, "", _wrapping(self.nvidia_video), T(
            "The NVIDIA card decodes videos through a translator the web engine does not officially support: "
            "with many videos open for a long time I.K.E. may close by itself. Then this turns itself off and "
            "the processor decodes the videos; the rest of the switch above stays."))

    def _interface(self, f):
        """The experimental Cyber QML interface (qmltabs.py), chosen apart from colours, icons, effects, the
        tabs' place and fonts; and the shape of its tabs, which changes at once."""
        self.interface = QComboBox()
        self.interface.addItem(T("Classic"), "classic")
        self.interface.addItem(T("Cyber QML (experimental, after a restart)"), "cyber-qml")
        self.interface.setCurrentIndex(max(0, self.interface.findData(self.cfg["interface"])))
        _row(f, T("Interface"), self.interface, T(
            "Cyber QML: I.K.E.'s own tabs drawn by Qt Quick. If I.K.E. then does not close normally, the classic "
            "interface comes back by itself."))
        self.tab_shape = QComboBox()
        words = {"facet": T("Facet"), "line": T("Line"), "chip": T("Chip")}
        for key in INTERFACE_CHOICES["qml_tab_shape"]:
            self.tab_shape.addItem(words[key], key)
        self.tab_shape.setCurrentIndex(max(0, self.tab_shape.findData(self.cfg["qml_tab_shape"])))
        _row(f, T("Tab shape"), self.tab_shape)
        # the shape is Cyber QML's own: a classic user is not shown a row that would change nothing
        shape_row = f.rowCount() - 1
        f.setRowVisible(shape_row, self.interface.currentData() == "cyber-qml")
        self.interface.currentIndexChanged.connect(
            lambda _i: f.setRowVisible(shape_row, self.interface.currentData() == "cyber-qml"))

    def _engine_said(self, lines, report):
        """The web engine's report (gpustatus.ask) in the lines left to it."""
        from . import cardlight, gpustatus
        WHY = {"soft": T("the web engine has no graphics card it can use"),
               "no_driver": T("no video driver (VA-API) for this graphics card"),
               "turned_off": T("the web engine turned it off for this card; the switch above asks for it"),
               "refused": T("the web engine turned it off for this card even when asked"),
               "other": T("the web engine says: %s")}
        parsed = gpustatus.parse(report)
        for key in gpustatus.ITEMS:
            card, why, words = gpustatus.verdict(parsed, key, cardlight.everything)
            if why == "unread":
                text = T("Not known: the web engine's report could not be read")
            elif card:
                text = T("Graphics card: %s") % words if words else T("Graphics card")
            else:
                text = _who(False, WHY[why] % words if why == "other" else WHY[why])
            try:
                lines[key].setText(text)
            except RuntimeError:            # the window closed meanwhile
                return

    def _appearance(self):
        """1.1.24: grouped as one looks for it: the interface's colours, the
        bars, the toolbar's buttons (1.1.48: the tabs and the window on a page of their own)."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        f = QFormLayout()
        lay.addLayout(f)
        self.menubar = Switch(T("Show the menu bar"))
        self.menubar.setChecked(self.cfg["show_menubar"])
        self.bookbar = QComboBox()
        for key, label in (("newtab", T("Only on a new tab")), ("always", T("Always")),
                           ("never", T("Never"))):
            self.bookbar.addItem(label, key)
        self.bookbar.setCurrentIndex(max(0, self.bookbar.findData(self.cfg["bookmarks_bar"])))
        self.effects = Switch(T("Interface effects: short fades and the mark on tabs that are loading"))
        self.effects.setChecked(bool(self.cfg["ui_effects"]))
        self.site_tint = Switch(T("Colour the edge of the address bar with the colour of the site"))
        self.site_tint.setChecked(bool(self.cfg["site_tint"]))
        # 1.1.40: the default search engines in KDE's style (searchtheme.py); in Appearance (the owner)
        self.search_theme = Switch(T("Search engines in KDE Breeze colours"))
        self.search_theme.setChecked(bool(self.cfg["search_theme"]))
        self.tb_btns = {}
        from PyQt6.QtWidgets import QGridLayout
        tb_row = QGridLayout()
        labels = {"back": T("Back"), "forward": T("Forward"), "downloads": T("Downloads"),
                  "bookmark": T("Bookmark"), "reader": T("Reader mode"),
                  "screenshot": T("Screenshot"), "pip": T("Video in floating window"),
                  "split": T("Split view"), "dark": T("Dark mode for pages"),
                  "private": T("New private window"), "cleansite": T("Clear this site's data"),
                  "zoom": T("Zoom"), "bookmarks": T("Manage bookmarks"),
                  "print": T("Print or save as PDF"), "send": T("Send to device"),
                  "resources": T("Site resources")}
        for i, (key, _hide) in enumerate(TOOLBAR_ITEMS):
            c = Switch(labels.get(key, key))
            c.setChecked(key not in self.cfg["toolbar_hidden"])
            self.tb_btns[key] = c
            tb_row.addWidget(_wrapping(c), i // 3, i % 3)      # a long name wraps (1.1.21)
        from . import icons
        self.icon_theme = QComboBox()
        self._narrow(self.icon_theme)          # long set names in some languages must not widen the page
        self.icon_theme.addItem(T("Follow the system"), "system")
        for key, label in icons.SETS:
            self.icon_theme.addItem(T("%s (included with I.K.E.)") % label, "set:" + key)
        for folder, label in icons.installed_themes():
            self.icon_theme.addItem(label, "theme:" + folder)
        self.icon_theme.setCurrentIndex(max(0, self.icon_theme.findData(self.cfg["icon_theme"])))
        self.ui_scheme = QComboBox()
        self._narrow(self.ui_scheme)
        self._fill_schemes(self.cfg["ui_scheme"])
        custom = QPushButton(T("Customize…"))
        custom.setToolTip(T("Colours and font of the interface"))
        custom.clicked.connect(self._edit_theme)
        picture = QPushButton(T("From a picture…"))       # 1.1.48: a theme made from a picture (picturetheme.py)
        picture.setToolTip(T("A theme of your own made from a picture"))
        picture.clicked.connect(lambda: self._edit_picture_theme(""))
        scheme_row = QHBoxLayout()
        scheme_row.addWidget(self.ui_scheme, 1)
        scheme_row.addWidget(custom)
        scheme_row.addWidget(picture)
        _row(f, T("Interface colours"), scheme_row,
             T("With “Follow the system” colours, icons and fonts are those of your desktop. "
               "A different icon choice is fully applied when I.K.E. is restarted."))
        _row(f, T("Icons"), self.icon_theme, T("The icons of the toolbar and of the menus."))
        _row(f, "", _wrapping(self.effects), T("They are also off when the desktop is set to show no animations"))
        self._graphics_card(f)
        trial = QPushButton("I.K.E. Cyber Effects…")
        trial.clicked.connect(self._cyber_effects)
        _row(f, "", trial)
        _row(f, "", _wrapping(self.site_tint), T("A light tint of the site's own colour around the address bar."))
        _row(f, "", _wrapping(self.search_theme), T(
            "The ten default search engines as clean KDE pages, light or dark like the page: KDE's shapes, "
            "results in cards, the engine's name instead of its logo, no pop-ups or self-promotion. "
            "The results stay as they are."))
        self._interface(f)                  # the experiment last, after what every user already knew here
        box, g = self._group(T("Toolbars"))
        _row(g, T("Bookmarks bar"), self.bookbar, T("The bar of your bookmarks under the address bar."))
        _row(g, "", self.menubar, T("The classic menus above the toolbar. Everything is also in the ☰ menu."))
        lay.addWidget(box)
        box, g = self._group(T("Toolbar buttons"))
        g.addRow(_with_hint(tb_row, T("Which buttons the toolbar shows. To move them, right-click the toolbar."),
                            g.fieldGrowthPolicy()))         # the whole width of the box
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _tabs(self):
        """Tabs and windows (1.1.48, from Appearance and I.K.E. extensions): where the tabs are,
        split view, and how windows open."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tabs_pos = QComboBox()
        self.tabs_pos.addItem(T("Horizontal (top bar)"), "horizontal")
        self.tabs_pos.addItem(T("Vertical (side panel)"), "vertical")
        self.tabs_pos.setCurrentIndex(max(0, self.tabs_pos.findData(self.cfg["tabs_position"])))
        self.vauto = Switch(T("Hide vertical tabs; show them when the mouse touches the left edge"))
        self.vauto.setChecked(bool(self.cfg["vtabs_autohide"]))
        box, g = self._group(T("Tabs"))
        _row(g, T("Tabs"), self.tabs_pos, T("Tabs in a bar at the top, or in a list at the side."))
        _row(g, "", _wrapping(self.vauto), T("Only with vertical tabs: more room for pages."))
        self._ext_row(g, "split")
        lay.addWidget(box)
        self.titlebar = Switch(T("Use the system title bar (untick for more room: the window "
                                    "buttons move next to the address bar)"))
        self.titlebar.setChecked(bool(self.cfg["system_titlebar"]))
        self.maximized = Switch(T("Open windows maximized"))
        self.maximized.setChecked(bool(self.cfg["start_maximized"]))
        box, g = self._group(T("Window"))
        _row(g, "", _wrapping(self.titlebar), T("The bar with the window's name, drawn by the desktop."))
        _row(g, "", self.maximized, T("New windows fill the screen."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _cyber_effects(self):
        from .cybereffects import TrialOptions
        dialog = TrialOptions(self, self.cfg, getattr(self, "_cyber_choices", {}))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._cyber_choices = dialog.choices()

    def _fill_schemes(self, selected):
        """System / light / dark, the ready-made themes and the user's own."""
        from . import themes
        combo = self.ui_scheme
        combo.clear()
        for key, label in (("system", T("Follow the system")), ("light", T("Light")), ("dark", T("Dark"))):
            combo.addItem(label, key)
        combo.insertSeparator(combo.count())
        for key, label in themes.names():
            combo.addItem(label, "theme:" + key)
        mine = sorted((self.cfg["ui_themes"] or {}), key=str.lower)
        if mine:
            combo.insertSeparator(combo.count())
            for name in mine:
                combo.addItem(name, "user:" + name)
        combo.setCurrentIndex(max(0, combo.findData(selected)))
        self._whole_list(combo)

    def _edit_theme(self):
        choice = self.ui_scheme.currentData() or ""
        mine = (self.cfg["ui_themes"] or {}).get(choice[5:]) if choice.startswith("user:") else None
        if isinstance(mine, dict) and mine.get("image"):
            self._edit_picture_theme(choice[5:])          # a theme made from a picture: its own editor
            return
        ThemeEditor(self.app, choice, self).exec()
        self._fill_schemes(self.cfg["ui_scheme"])

    def _edit_picture_theme(self, name):
        from .picturetheme import PictureThemeEditor
        PictureThemeEditor(self.app, name, self).exec()
        self._fill_schemes(self.cfg["ui_scheme"])

    def _looks(self):
        """What the icons and the colours follow: changed, they are drawn again."""
        return [self.cfg[k] for k in ("icon_theme", "ui_scheme")]

    def _apply_appearance(self, look):
        """The icons, the colours and the new tab page's tiles; icons and colours drawn again if changed."""
        cfg = self.cfg
        cfg["icon_theme"] = self.icon_theme.currentData()
        cfg["ui_scheme"] = self.ui_scheme.currentData()
        cfg["newtab_tiles"] = self.nt_tiles.currentData()
        cfg["blocked_counter"] = self.nt_counter.currentData()
        if self.nt_unhide.property("clear"):
            cfg["newtab_tiles_hidden"] = []
            self.nt_unhide.setProperty("clear", False)
        if look != self._looks():
            from . import icons, themes
            icons.apply_scheme(cfg)
            themes.apply(cfg)
            icons.setup(cfg)

    def _apply_window(self):
        """The window: menu bar, bookmarks bar, title bar, effects, toolbar, zoom, dark PDFs."""
        cfg = self.cfg
        cfg["show_menubar"] = self.menubar.isChecked()
        cfg["bookmarks_bar"] = self.bookbar.currentData()
        cfg["system_titlebar"] = self.titlebar.isChecked()
        cfg["vtabs_autohide"] = self.vauto.isChecked()
        cfg["start_maximized"] = self.maximized.isChecked()
        previous_effects = cfg["ui_effects"]
        cfg["ui_effects"] = self.effects.isChecked()
        from . import cybereffects
        if cybereffects.store(cfg, getattr(self, "_cyber_choices", {})) or previous_effects != cfg["ui_effects"]:
            for win in self.app.windows:
                cybereffects.cancel(win)
        cfg["site_tint"] = self.site_tint.isChecked()
        cfg["interface"] = self.interface.currentData()
        if cfg["qml_tab_shape"] != self.tab_shape.currentData():
            cfg["qml_tab_shape"] = self.tab_shape.currentData()
            for win in self.app.windows:
                if win.qml_tabs is not None:
                    win.qml_tabs.restyle()
        cfg["toolbar_hidden"] = [k for k, c in self.tb_btns.items() if not c.isChecked()]
        cfg["default_zoom"] = round(self.zoom.value(), 2)
        if cfg["dark_pdf"] != self.dark_pdf.isChecked():
            cfg["dark_pdf"] = self.dark_pdf.isChecked()
            from .webview import dark_pdf
            for win in self.app.windows:              # the PDFs already open change at once
                for view in win.all_views():
                    dark_pdf(view, cfg["dark_pdf"])
