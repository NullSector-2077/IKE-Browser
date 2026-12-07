"""The Settings page Extensions and every extension's switch: the switch of an I.K.E. extension on the page where
it is used, the cards, dark mode for pages, the Chrome-format extensions, and their saving (a part of
SettingsDialog, settingsdialog.py)."""

from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .dialogs import _info_row, _row, _with_hint, _WrapLabel, _wrapping
from .i18n import T
from .uistyle import Switch


class SettingsExtensions:
    """The page Extensions of SettingsDialog and every extension's switch."""

    # the extensions with a card of their own on the page Extensions; every other extension's switch
    # is on the page where its feature is used (_ext_row)
    EXTENSION_CARDS = ("dark", "consent", "userscripts")

    def _dark_boxes(self, lay):
        """Dark mode for pages and the I.K.E. Dark Engine's look (1.1.28), two boxes added to lay
        (1.1.48: on the page Extensions, from Web pages)."""
        self.dark = QComboBox()
        for key, label in (("on", T("On")), ("off", T("Off"))):
            self.dark.addItem(label, key)
        self.dark.setCurrentIndex(max(0, self.dark.findData(self.cfg["dark_mode"])))
        self.dark_engine = QComboBox()
        self.dark_engine.addItem(T("I.K.E. Dark Engine"), "ike")
        self.dark_engine.addItem(T("Chromium Auto Dark Mode (can be set per site, immediate)"), "engine")
        self.dark_engine.setCurrentIndex(max(0, self.dark_engine.findData(self.cfg["dark_engine"])))
        # the I.K.E. Dark Engine's look (1.1.28): the same as in its panel
        from PyQt6.QtWidgets import QSlider

        from . import darkengine
        look = darkengine.clean_look(self.cfg["dark_engine_look"])
        self.de_style = QComboBox()
        for key, label in (("graphite", T("Graphite")), ("midnight", T("Midnight")), ("warm", T("Warm")),
                           ("nordic", T("Nordic"))):
            self.de_style.addItem(label, key)
        self.de_style.setCurrentIndex(max(0, self.de_style.findData(look["style"])))
        self.de_sliders = {}
        for key in ("depth", "text", "pictures"):
            lo, hi = darkengine.RANGES[key]
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(lo, hi)
            sl.setPageStep(10)
            sl.setValue(look[key])
            value = QLabel("%d%%" % look[key])
            value.setMinimumWidth(value.fontMetrics().horizontalAdvance("100%") + 4)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sl.valueChanged.connect(lambda n, v=value: v.setText("%d%%" % n))
            row = QHBoxLayout()
            row.addWidget(sl, 1)
            row.addWidget(value)
            self.de_sliders[key] = (sl, row)
        self.de_detect = Switch(T("Leave sites that are dark already as they are"))
        self.de_detect.setChecked(look["detect"])
        self.dark_pdf = Switch(T("Show PDFs with dark colours"))
        self.dark_pdf.setChecked(bool(self.cfg["dark_pdf"]))
        box, g = self._group(T("Dark mode for pages"))
        _row(g, T("Default for all sites"), self.dark,
             T("Makes bright pages dark. Single sites: ☰ → Web page → Dark mode for pages. Part of the "
               "“Dark mode for pages” extension."))
        _row(g, T("Dark mode method"), self.dark_engine,
             T("The I.K.E. Dark Engine is I.K.E.'s own, with its styles and options; "
               "Chromium's own is built into the engine and the lightest."))
        _row(g, "", _wrapping(self.dark_pdf),
             T("In I.K.E.'s own PDF viewer the pages are shown with their colours turned around: "
               "light text on a dark page. Off by default."))
        lay.addWidget(box)
        box, g = self._group(T("I.K.E. Dark Engine"))
        _row(g, T("Style"), self.de_style,
             T("The colours of the dark pages. Also in the panel of the toolbar's Dark mode button."))
        _row(g, T("Background depth"), self.de_sliders["depth"][1], T("How dark the backgrounds are."))
        _row(g, T("Text brightness"), self.de_sliders["text"][1], T("How bright the text is."))
        _row(g, T("Dim pictures"), self.de_sliders["pictures"][1],
             T("Photos and videos a little darker. 0%: as they are."))
        _row(g, "", _wrapping(self.de_detect),
             T("Sites with a dark theme of their own keep it, also when they do not declare it."))
        lay.addWidget(box)

    def _ext_row(self, form, ext_id, text=""):
        """The switch of an I.K.E. extension in a row of form, on the page where its feature is used
        (1.1.45, the owner: each feature on its own page, no option twice; 1.1.48: every one but
        EXTENSION_CARDS), with the button of its own window's options; text: its name there."""
        from . import ikeextensions
        e = ikeextensions.BY_ID[ext_id]
        sw = Switch(text or T(e.name))
        sw.setChecked(ikeextensions.on(self.cfg, ext_id))
        self.ext_switch[ext_id] = sw
        field = _wrapping(sw)
        _row(form, "", field, T(e.description))
        if e.options:                             # after the ⓘ, before the room at the end
            field.layout().insertWidget(field.layout().count() - 1, self._options_button(e))
        return sw

    def _options_button(self, e):
        """"Options…" of an extension with a window of its own options (ikeextensions.Ext.options)."""
        b = QPushButton(T("Options…"))
        b.setToolTip(T("The options of “%s”") % T(e.name))
        b.clicked.connect(lambda _c=False, o=e.options: getattr(self.app, o)())
        return b

    def _extensions(self):
        """Extensions (1.1.48, the owner: only the real ones): a card for each of EXTENSION_CARDS,
        the options of dark mode for pages, then the experimental Chrome ones."""
        from . import ikeextensions
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)
        for ext_id in self.EXTENSION_CARDS:
            lay.addWidget(self._ext_card(ikeextensions.BY_ID[ext_id]))
        lay.addSpacing(8)
        self._dark_boxes(lay)
        lay.addWidget(self._chrome_box())
        lay.addStretch(1)
        return w

    def _ext_card(self, e):
        from . import ikeextensions
        card = QFrame()
        card.setObjectName("ike_ext_card")
        card.setProperty("ext", e.id)
        card.setFrameShape(QFrame.Shape.StyledPanel)
        row = QHBoxLayout(card)
        row.setContentsMargins(10, 6, 10, 6)
        pic = QLabel()
        pic.setPixmap(ikeextensions.icon(e).pixmap(QSize(28, 28), self.devicePixelRatioF()))
        pic.setFixedSize(34, 34)
        pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # 1.1.30 (the owner): the icon and the name on one line, in the middle of
        # the card's height (the name was at its top, above the icon's middle)
        row.addWidget(pic, 0, Qt.AlignmentFlag.AlignVCenter)
        text = QVBoxLayout()
        text.setSpacing(1)
        name = _WrapLabel(T(e.name))
        f = name.font()
        f.setBold(True)
        name.setFont(f)
        name.setWordWrap(True)
        text.addStretch(1)
        text.addLayout(_info_row(name, T(e.description)))
        text.addStretch(1)
        row.addLayout(text, 1)
        if e.options:
            row.addWidget(self._options_button(e), 0, Qt.AlignmentFlag.AlignVCenter)
        sw = Switch()
        sw.setChecked(ikeextensions.on(self.cfg, e.id))
        sw.setAccessibleName(T(e.name))
        sw.setToolTip(T("On or off"))
        row.addWidget(sw, 0, Qt.AlignmentFlag.AlignVCenter)
        name.setBuddy(sw)
        self.ext_switch[e.id] = sw
        return card

    def _chrome_box(self):
        ebox = QGroupBox(T("Extensions (experimental, Chrome format)"))
        el = QVBoxLayout(ebox)
        self.ext_on = Switch(T("Enable experimental support for Chrome extensions (Manifest V3)"))
        self.ext_on.setChecked(bool(self.cfg["experimental_extensions"]))
        el.addWidget(_with_hint(self.ext_on, T(
            "With the Qt WebEngine version tested (6.11) enabling an extension "
            "crashes the engine, so this is off by default. If you turn it on and "
            "the browser crashes, I.K.E. switches it off again at the next start. "
            "Only Manifest V3 extensions can be loaded.")))
        self._ext_mgr = self.app.extension_manager() if self.cfg["experimental_extensions"] else None
        if self._ext_mgr is None:
            return ebox
        self.ext_list = QListWidget()
        self.ext_list.setMaximumHeight(90)
        el.addWidget(self.ext_list)
        erow = QHBoxLayout()
        self.ext_add = QPushButton(T("Install from folder…"))
        self.ext_zip = QPushButton(T("Install from ZIP…"))
        self.ext_rem = QPushButton(T("Remove selected"))
        self.ext_toggle = QPushButton(T("Turn on / off"))
        self.ext_panel = QPushButton(T("Open its panel"))
        self.ext_store = QPushButton(T("Chrome Web Store"))
        self.ext_toggle.clicked.connect(self._toggle_ext)
        self.ext_panel.clicked.connect(self._panel_ext)
        self.ext_store.clicked.connect(lambda: (self.app.active_window().open_web_store(),
                                                self.reject()))
        for b in (self.ext_store, self.ext_add, self.ext_zip, self.ext_toggle, self.ext_panel,
                  self.ext_rem):
            erow.addWidget(b)
        erow.addStretch(1)
        el.addLayout(erow)
        self.ext_add.clicked.connect(lambda: self._install_ext(True))
        self.ext_zip.clicked.connect(lambda: self._install_ext(False))
        self.ext_rem.clicked.connect(self._remove_ext)
        self._ext_mgr.installFinished.connect(self._ext_done)
        self._ext_mgr.uninstallFinished.connect(self._ext_done)
        self._fill_ext()
        return ebox

    def _fill_ext(self):
        self.ext_list.clear()
        for info in self._ext_mgr.extensions():
            if not info.isInstalled():
                continue  # engine-internal helpers (PDF viewer etc.)
            it = QListWidgetItem("%s %s%s" % ("●" if info.isEnabled() else "○", info.name(),
                                              ("  —  " + info.description())
                                              if info.description() else ""))
            it.setData(Qt.ItemDataRole.UserRole, info.id())
            self.ext_list.addItem(it)

    def _install_ext(self, folder):
        if folder:
            path = QFileDialog.getExistingDirectory(self, T("Extension folder (contains manifest.json)"))
        else:
            path, _f = QFileDialog.getOpenFileName(self, T("Extension archive"), "", "ZIP (*.zip)")
        if path:
            self._ext_mgr.installExtension(path)

    def _remove_ext(self):
        it = self.ext_list.currentItem()
        if not it:
            return
        for info in self._ext_mgr.extensions():
            if info.id() == it.data(Qt.ItemDataRole.UserRole):
                self._ext_mgr.uninstallExtension(info)

    def _selected_ext(self):
        it = self.ext_list.currentItem()
        if it:
            for info in self._ext_mgr.extensions():
                if info.id() == it.data(Qt.ItemDataRole.UserRole):
                    return info
        return None

    def _toggle_ext(self):
        info = self._selected_ext()
        if info is not None:
            self.app.enable_extension(self._ext_mgr, info, not info.isEnabled())
            self._fill_ext()

    def _panel_ext(self):
        info = self._selected_ext()
        if info is not None and not info.actionPopupUrl().isEmpty():
            win = self.app.new_window(urls=[info.actionPopupUrl()], popup=True)
            win.resize(420, 620)

    def _ext_done(self, info):
        if info.error():
            QMessageBox.warning(self, T("Extensions"), info.error())
        elif info.isInstalled() and not info.isEnabled():
            self.app.enable_extension(self._ext_mgr, info)
        self._fill_ext()

    def _apply_extensions(self):
        """I.K.E. extensions: each switch is its own setting (ikeextensions.py); the ones switched."""
        cfg = self.cfg
        from . import ikeextensions
        switched = []
        for e in ikeextensions.EXTENSIONS:
            on = self.ext_switch[e.id].isChecked()
            if ikeextensions.on(cfg, e.id) != on:
                switched.append(e.id)
            cfg[e.key] = on
        return switched

    def _apply_dark(self):
        """Dark mode: its choice and engine (after OK, by the application) and the engine's look."""
        cfg = self.cfg
        dark_choice, dark_engine = self.dark.currentData(), self.dark_engine.currentData()
        if dark_choice != cfg["dark_mode"] or dark_engine != cfg["dark_engine"]:
            app, win = self.app, self.parent()          # after OK the window is gone (done)
            QTimer.singleShot(0, lambda: app.set_dark_mode(dark_choice, win, dark_engine))
        from . import darkengine
        look = darkengine.clean_look({"style": self.de_style.currentData(), "detect": self.de_detect.isChecked(),
                                      **{k: sl.value() for k, (sl, _r) in self.de_sliders.items()}})
        if look != darkengine.clean_look(cfg["dark_engine_look"]):
            cfg["dark_engine_look"] = look
            self.app.engine_look_changed()
