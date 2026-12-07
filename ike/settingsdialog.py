"""I.K.E.'s Settings window: the dialog itself (its constructor, closing and the search box's keys); its frame
and pages are the Settings* parts in settings*.py (moved from dialogs.py, 1.2.1)."""

from PyQt6.QtCore import QEvent, QSize, Qt
from PyQt6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLineEdit, QStyle, QVBoxLayout

from .dialogs import Note, _NavDelegate, _SettingsNav
from .i18n import T
from .settingsappearance import SettingsAppearance
from .settingsextensions import SettingsExtensions
from .settingsframe import SettingsFrame
from .settingsgeneral import SettingsGeneral
from .settingslanguage import SettingsLanguage
from .settingsnewtab import SettingsNewTab
from .settingsprotection import SettingsProtection
from .settingssearch import SettingsSearch
from .settingssites import SettingsSites


class SettingsDialog(SettingsFrame, SettingsGeneral, SettingsLanguage, SettingsAppearance, SettingsNewTab,
                     SettingsSearch, SettingsSites, SettingsProtection, SettingsExtensions, QDialog):
    """I.K.E.'s Settings: a list of entries in areas on one side, the page of the entry chosen on the
    other; an entry made of several pages shows them as tabs (1.1.48: Protection)."""

    def __init__(self, app, parent=None, page=None):
        super().__init__(parent)
        self.app = app
        self.cfg = app.config
        self.setWindowTitle(T("Settings") + " — I.K.E.")
        from .uistyle import fit_window
        fit_window(self, 1100, 720)  # room for a scroll bar beside the widest page; never past the screen
        from PyQt6.QtWidgets import QStackedWidget

        from .icons import themed
        lay = QVBoxLayout(self)
        body = QHBoxLayout()
        lay.addLayout(body, 1)
        self.nav = _SettingsNav(self, self.cfg)
        self.nav.setObjectName("settingsNav")
        # 1.1.30, the owner: the pages' icons larger, 28 px (sharp on any
        # scale: drawn by the icon theme at the screen's own size)
        self.nav.setIconSize(QSize(28, 28))
        self.nav.setSpacing(0)
        self._nav_delegate = _NavDelegate(self.nav)
        self.nav.setItemDelegate(self._nav_delegate)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.stack = QStackedWidget(self)
        # 1.1.24: a search field on top of the pages' list: it keeps the pages
        # that have the words typed and marks the options that have them
        side = QVBoxLayout()
        side.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit(self)
        self.search.setObjectName("ike_settings_search")
        self.search.setPlaceholderText(T("Find a setting"))
        self.search.setClearButtonEnabled(True)
        self.search.addAction(themed(("edit-find", "system-search"), QStyle.StandardPixmap.SP_FileDialogContentsView),
                              QLineEdit.ActionPosition.LeadingPosition)
        self.search.installEventFilter(self)
        self.search_none = Note(T("No setting found"))
        self.search_none.setObjectName("ike_settings_none")
        self.search_none.hide()
        side.addWidget(self.search)
        side.addWidget(self.nav, 1)
        side.addWidget(self.search_none)
        body.addLayout(side)
        pages = QVBoxLayout()
        pages.setSpacing(0)
        body.addLayout(pages, 1)
        self._marks = {}
        self.ext_switch = {}             # extension: its switch, where its feature is used (_ext_row)
        self._build_pages(pages)
        self.search.setFixedWidth(self.nav.width())
        self.search_none.setFixedWidth(self.nav.width())
        self.search.textChanged.connect(self.find_options)
        from PyQt6.QtGui import QKeySequence, QShortcut
        QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self, self.search.setFocus)
        for combo in self.findChildren(QComboBox):
            # any combo box whose longest entry would widen its page is narrowed
            # (1.1.22: in Tamil with KDE's Breeze the dark-mode one needed
            # sideways scrolling); its open list still shows every entry whole
            if not combo.property("ike_elides") and not combo.isEditable() and combo.count():
                fm = combo.fontMetrics()           # the entries themselves: the box's own size
                longest = max(fm.horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))
                if longest > self.WIDE_COMBO:      # depends on the style, known only once shown
                    self._narrow(combo)
            if combo.property("ike_elides"):
                self._whole_list(combo)
        self.nav.currentRowChanged.connect(self._entry_chosen)
        self.show_page(page)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                              | QDialogButtonBox.StandardButton.Apply
                              | QDialogButtonBox.StandardButton.Cancel, self)
        bb.accepted.connect(lambda: (self.apply(), self.accept()))
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply)
        lay.addWidget(bb)

    def done(self, result):
        """Closed: the window and its pages are freed (1.1.48: about 17 MiB that stayed until Settings
        was opened again)."""
        super().done(result)
        self.deleteLater()

    # --- the search field (1.1.24) ------------------------------------
    def eventFilter(self, obj, event):
        # Esc in the search field empties it first; once empty, Esc closes the window as usual
        if obj is self.search and event.type() == QEvent.Type.KeyPress \
                and event.key() == Qt.Key.Key_Escape and self.search.text():
            self.search.clear()
            return True
        return super().eventFilter(obj, event)
