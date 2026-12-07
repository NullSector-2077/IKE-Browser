"""The Settings page Search: the table of search engines, the default one, suggestions, and their saving (a part
of SettingsDialog, settingsdialog.py)."""

from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .config import DEFAULT_ENGINES, DEFAULTS
from .dialogs import InfoButton, _with_hint
from .i18n import T
from .uistyle import Switch


class SettingsSearch:
    """The page Search of SettingsDialog."""

    def _search(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Default search engine")))
        self.default_engine = QComboBox()
        row.addWidget(self.default_engine, 1)
        row.addWidget(InfoButton(T("Used for searches from the address bar and from the new tab page.")))
        lay.addLayout(row)
        self.suggest = Switch(T("Show search suggestions while typing"))
        self.suggest.setChecked(self.cfg["search_suggestions"])
        lay.addWidget(_with_hint(self.suggest,
                                 T("What you type is sent to the search engine, to get its suggestions.")))
        self.engines = QTableWidget(0, 4)
        self.engines.setHorizontalHeaderLabels(
            [T("Name"), T("Keyword"), T("Search URL ({q} = query)"), T("Suggestions URL")])
        hh = self.engines.horizontalHeader()
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for e in self.cfg["search_engines"]:
            self._add_engine_row(e)
        self.engines.itemChanged.connect(lambda _i: self._refresh_default())
        lay.addWidget(self.engines, 1)
        btns = QHBoxLayout()
        add = QPushButton(T("Add engine"))
        rem = QPushButton(T("Remove selected"))
        reset = QPushButton(T("Restore defaults"))
        add.clicked.connect(lambda: (self._add_engine_row(
            {"name": T("New engine"), "keyword": "", "url": "https://example.com/?q={q}", "suggest": ""}),
            self._refresh_default()))
        rem.clicked.connect(lambda: (self.engines.removeRow(self.engines.currentRow()),
                                     self._refresh_default()))
        reset.clicked.connect(self._reset_engines)
        for b in (add, rem, reset):
            btns.addWidget(b)
        btns.addWidget(InfoButton(T("Type the keyword followed by a space in the address bar to "
                                    "search with that engine, e.g. “w Roma”.")))
        btns.addStretch(1)
        lay.addLayout(btns)
        self._refresh_default(self.cfg["default_engine"])
        return w

    def _add_engine_row(self, e):
        r = self.engines.rowCount()
        self.engines.insertRow(r)
        for c, key in enumerate(("name", "keyword", "url", "suggest")):
            self.engines.setItem(r, c, QTableWidgetItem(e.get(key, "")))

    def _reset_engines(self):
        self.engines.setRowCount(0)
        for e in DEFAULT_ENGINES:
            self._add_engine_row(e)
        self._refresh_default(DEFAULTS["default_engine"])

    def _engine_rows(self):
        out = []
        for r in range(self.engines.rowCount()):
            vals = [(self.engines.item(r, c).text().strip() if self.engines.item(r, c) else "")
                    for c in range(4)]
            if vals[0] and "{q}" in vals[2]:
                out.append(dict(zip(("name", "keyword", "url", "suggest"), vals)))
        return out

    def _refresh_default(self, want=None):
        want = want or self.default_engine.currentText()
        self.default_engine.blockSignals(True)
        self.default_engine.clear()
        names = [e["name"] for e in self._engine_rows()]
        self.default_engine.addItems(names)
        if want in names:
            self.default_engine.setCurrentText(want)
        self.default_engine.blockSignals(False)

    def _apply_search(self):
        """Search: the engines, the suggestions and the theme's colours; the theme's choice before."""
        cfg = self.cfg
        engines = self._engine_rows()
        if engines:
            cfg["search_engines"] = engines
            cfg["default_engine"] = self.default_engine.currentText() or engines[0]["name"]
        cfg["search_suggestions"] = self.suggest.isChecked()
        theme_was = cfg["search_theme"]
        cfg["search_theme"] = self.search_theme.isChecked()
        return theme_was
