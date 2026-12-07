"""The Settings page Language and translation: the interface's language and its packs, the languages asked of
sites, spelling, the translation models and the sites and languages never translated (a part of
SettingsDialog, settingsdialog.py)."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from .dialogs import _LANG_FILE_ERRORS, LanguageDownloadDialog, Note, _fmt_size, _row, _tip, _wrapping
from .i18n import T
from .uistyle import Switch


class SettingsLanguage:
    """The page Language and translation of SettingsDialog."""

    def _language(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(0, 0, 0, 0)
        self.language = QComboBox()
        self._fill_languages()
        lang_row = QHBoxLayout()
        lang_file = QPushButton(T("Install language from file…"))
        lang_net = QPushButton(T("Download languages…"))
        lang_file.clicked.connect(self._lang_from_file)
        lang_net.clicked.connect(self._lang_download)
        lang_row.addWidget(lang_file)
        lang_row.addWidget(lang_net)
        lang_row.addStretch(1)
        self.language.setCurrentIndex(max(0, self.language.findData(self.cfg["language"])))
        self.accept_lang = QLineEdit(self.cfg["accept_language"])
        from .config import system_accept_language
        self.accept_lang.setPlaceholderText(system_accept_language())      # empty: the system's (1.1.18)
        self.accept_lang.setToolTip(T("Languages requested from websites, in order of preference"))
        _row(f, T("Interface language"), self.language,
             T("Changing the interface language takes effect after a restart."))
        _row(f, "", lang_row, T("More languages: a language pack from a file, or from I.K.E.'s list."))
        _row(f, T("Languages for websites"), self.accept_lang,
             T("Sites use it to choose the language of their pages. Empty: the languages of your system."))
        # spell checking while typing (spelling.py)
        from . import spelling
        box, g = self._group(T("Spelling"))
        self.spellcheck = Switch(T("Check spelling while typing"))
        self.spellcheck.setChecked(bool(self.cfg.get("spellcheck", True)))
        found = spelling.installed()
        in_use = spelling.choose(found, spelling.wanted_languages(),
                                 [str(x) for x in (self.cfg.get("spellcheck_langs") or [])])
        if in_use:
            note = T("Dictionaries in use: %s. Checked on this computer: nothing you type is sent "
                     "anywhere.") % ", ".join(in_use)
        else:
            note = T("No dictionary is installed. Install the one of your language with pacman, "
                     "for example hunspell-it or hunspell-en_us, then restart I.K.E.")
        self.spell_note = note
        _row(g, "", _wrapping(self.spellcheck), note)
        f.addRow(box)
        # (1.1.30: the translation of pages, here from System)
        box, g = self._group(T("Translation"))
        self._ext_row(g, "translate")
        self._translation_models(g)
        self._translation_exclusions(g)
        f.addRow(box)
        return w

    def _translation_models(self, form):
        from .translatehw import chosen_tier
        from .translatemodels import ModelStore

        # 1.1.42 (the owner's choice): fast or quality models, for the languages that have both
        self.translation_tier = QComboBox()
        self.translation_tier.setObjectName("ike_translation_tier")
        self.translation_tier.addItem(T("Fast"), "fast")
        self.translation_tier.addItem(T("Quality"), "quality")
        self.translation_tier.setCurrentIndex(max(0, self.translation_tier.findData(chosen_tier(self.cfg))))
        _row(form, T("Translation models"), self.translation_tier,
             T("Quality: larger models that translate better but more slowly, where a language has one; "
               "the others use the fast model."))
        self._translation_model_store = ModelStore()
        self.translation_models = QTreeWidget()
        self.translation_models.setObjectName("ike_translation_models")
        self.translation_models.setAccessibleName(T("Installed translation models"))
        self.translation_models.setHeaderLabels([T("Model"), T("Size"), T("Licence"), T("Tier")])
        self.translation_models.setRootIsDecorated(False)
        self.translation_models.setUniformRowHeights(True)
        self.translation_models.setMinimumHeight(100)
        header = self.translation_models.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        # made with their text, like every Note: one made empty and filled later kept the height of
        # one line in the form where its text wraps (Arch Linux's Qt), and the text was cut; and the
        # whole width of the field (the credits too), so a short text does not wrap at all
        self.translation_models_status = Note(T("No translation models installed."))
        self.translation_disk_usage = Note(T("Disk used: %s") % _fmt_size(0))
        credits = (Note(T("I.K.E. Translation Engine · powered by CTranslate2") + " (MIT)"),
                   Note("SentencePiece · oneDNN (Apache-2.0)"))
        for note in (self.translation_models_status, self.translation_disk_usage, *credits):
            note.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.remove_translation_model = QPushButton(T("Remove selected"))
        self.translation_models.itemSelectionChanged.connect(self._translation_model_selected)
        self.remove_translation_model.clicked.connect(self._remove_translation_model)
        _row(form, T("Installed translation models"), self.translation_models)
        _row(form, "", self.translation_models_status)
        _row(form, "", self.remove_translation_model)
        _row(form, "", self.translation_disk_usage)
        for note in credits:
            _row(form, "", note)
        self._refresh_translation_models()

    def _refresh_translation_models(self):
        from .translatehw import MODEL_FILES, load_catalog
        from .translatepanel import language_name

        self.translation_models.clear()
        try:
            models = self._translation_model_store.installed_models()
            usage = self._translation_model_store.disk_usage()
        except (OSError, ValueError):
            self.translation_models_status.setText(T("Could not read the local translation models."))
            self.translation_models_status.show()
            return
        self.translation_disk_usage.setText(T("Disk used: %s") % _fmt_size(usage))
        tiers = {"fast": T("Fast"), "quality": T("Quality")}
        try:
            catalog = {model["id"]: model for model in load_catalog()["models"]}
        except (OSError, ValueError):
            catalog = {}
        self.translation_models_status.setText(T("No translation models installed."))
        self.translation_models_status.setVisible(not models)
        for model_id, path in models.items():
            model = catalog.get(model_id)
            if model is not None:
                src, dst = (language_name(model[key]) or model[key] for key in ("source", "target"))
                name = "%s → %s (%s)" % (src, dst, model_id.split("/", 1)[1])
                licence = model["licence"]
            else:
                name, licence = model_id, T("Licence not listed in this catalog")
            try:
                size = sum(file.stat().st_size for file in path.iterdir() if file.name in MODEL_FILES)
            except OSError:
                continue                     # another window removed the model
            tier = tiers.get(model["tier"], "") if model is not None else ""
            item = QTreeWidgetItem([name, _fmt_size(size), licence, tier])
            item.setData(0, Qt.ItemDataRole.UserRole, model_id)
            if model is not None:
                item.setToolTip(2, _tip(model["attribution"], self.translation_models))
            self.translation_models.addTopLevelItem(item)
        self._translation_model_selected()

    def _translation_model_selected(self):
        self.remove_translation_model.setEnabled(bool(self.translation_models.selectedItems())
                                                 and not getattr(self.parent(), "private", False))

    def _remove_translation_model(self):
        chosen = self.translation_models.selectedItems()
        if not chosen or getattr(self.parent(), "private", False):
            return
        try:
            self._translation_model_store.remove_model(chosen[0].data(0, Qt.ItemDataRole.UserRole))
        except (OSError, ValueError):
            self.translation_models_status.setText(T("Could not remove the translation model."))
            self.translation_models_status.show()
            return
        self._refresh_translation_models()

    def _translation_exclusions(self, form):
        from .translatepanel import languages

        self.translation_exclusions = QListWidget()
        self.translation_exclusions.setAccessibleName(T("Excluded sites and languages"))
        self.translation_exclusions.setMaximumHeight(120)
        self.remove_translation_exclusion = QPushButton(T("Remove selected"))
        self.translation_exclusions.itemSelectionChanged.connect(self._translation_exclusion_selected)
        self.remove_translation_exclusion.clicked.connect(self._remove_translation_exclusion)
        self.translation_exclude_language = QComboBox()
        self.translation_exclude_language.setAccessibleName(T("Language"))
        for code, name in languages():
            self.translation_exclude_language.addItem(name, code)
        exclude = QPushButton(T("Never offer this language"))
        exclude.clicked.connect(self._add_translation_exclusion)
        choices = QWidget()
        row = QHBoxLayout(choices)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.translation_exclude_language, 1)
        row.addWidget(exclude)
        choices.setEnabled(not getattr(self.parent(), "private", False))
        _row(form, T("Excluded sites and languages"), self.translation_exclusions)
        _row(form, "", self.remove_translation_exclusion)
        _row(form, "", choices)
        self._refresh_translation_exclusions()

    def _refresh_translation_exclusions(self):
        from .translate import preferences
        from .translatepanel import language_name

        self.translation_exclusions.clear()
        for key in ("translate_never_sites", "translate_never_languages"):
            for value in sorted(preferences(self.cfg, key)):
                name = (language_name(value) or value) if key == "translate_never_languages" else value
                item = QListWidgetItem(name)
                item.setData(Qt.ItemDataRole.UserRole, (key, value))
                self.translation_exclusions.addItem(item)
        self._translation_exclusion_selected()

    def _translation_exclusion_selected(self):
        self.remove_translation_exclusion.setEnabled(self.translation_exclusions.currentItem() is not None
                                                     and not getattr(self.parent(), "private", False))

    def _remove_translation_exclusion(self):
        selected = self.translation_exclusions.currentItem()
        if selected is not None:
            key, value = selected.data(Qt.ItemDataRole.UserRole)
            self._set_translation_exclusion(key, value, False)

    def _add_translation_exclusion(self):
        from .translate import language_code

        language = language_code(self.translation_exclude_language.currentData())
        self._set_translation_exclusion("translate_never_languages", language, True)

    def _set_translation_exclusion(self, key, value, on):
        if getattr(self.parent(), "private", False):
            return
        from .translate import set_preference

        set_preference(self.cfg, key, value, on)
        self.cfg.save()
        self.parent().refresh_translation_offers()
        self._refresh_translation_exclusions()

    def _fill_languages(self):
        from . import i18n
        cur = self.language.currentData() or self.cfg["language"]
        self.language.clear()
        packs = [(k, v) for k, v in i18n.installed_packs() if k != "it"]
        for key, label in [("auto", T("System language")), ("it", "Italiano"),
                           ("en", "English")] + packs:
            self.language.addItem(label, key)
        self.language.setCurrentIndex(max(0, self.language.findData(cur)))

    def _lang_from_file(self):
        from . import i18n
        path, _f = QFileDialog.getOpenFileName(self, T("Language pack"), "", "JSON (*.json)")
        if not path:
            return
        try:
            code = i18n.install_pack(Path(path).read_bytes())
        except _LANG_FILE_ERRORS as exc:
            QMessageBox.warning(self, "I.K.E.", T("This is not a valid language pack: %s") % exc)
            return
        self._fill_languages()
        self.language.setCurrentIndex(max(0, self.language.findData(code)))

    def _lang_download(self):
        dlg = LanguageDownloadDialog(self.app, self)
        dlg.exec()
        self._fill_languages()
        if dlg.installed:
            self.language.setCurrentIndex(max(0, self.language.findData(dlg.installed)))
