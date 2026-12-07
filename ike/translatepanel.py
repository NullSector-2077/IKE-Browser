"""The local translation panel of the fixed toolbar button."""

import sys
import threading
from http.client import HTTPException

from PyQt6.QtCore import QCoreApplication, QEvent, QObject, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from . import i18n, translate, translatehw
from .dialogs import _fmt_size
from .i18n import T
from .panelkit import MARGINS, WIDTH, dim, link_button, title_row, trim_left
from .translatemodels import InstallCancelled, ModelStore
from .uistyle import Switch

# codes pages still declare for languages the catalog names otherwise
_ALIASES = {"no": "nb", "nob": "nb", "tl": "fil", "iw": "he", "in": "id"}


def local_translation_route(source, target, catalog, tier="fast"):
    """Match catalogue language tags, preferring a direct route, then the models of the tier."""
    if not source or not target or source == "auto":
        return ()
    names = {code.casefold(): code for model in catalog["models"] for code in (model["source"], model["target"])}

    def candidates(code):
        tag = code.replace("_", "-").casefold()
        base = tag.partition("-")[0]
        base = _ALIASES.get(base, base)
        return dict.fromkeys((names.get(tag, tag), names.get(base, base)))

    fallback = ()
    for src in candidates(source):
        for dst in candidates(target):
            route = translatehw.choose_route(catalog, src, dst, tier)
            if len(route) == 1:
                return route
            if route and not fallback:
                fallback = route
    return fallback


def _download_plan(route, catalog, store):
    tag = "cp%d%d" % sys.version_info[:2]
    runtime = catalog["runtime"].get(tag)
    if runtime is None:
        return None
    if store.runtime_path(tag, runtime) is not None:
        runtime = None
    missing = tuple(model for model in route if store.model_path(model["id"]) is None)
    return tag, runtime, missing


def has_local_translation(route, catalog, store=None):
    if not route or not translatehw.engine_supported()[0]:
        return False
    try:
        plan = _download_plan(route, catalog, store if store is not None else ModelStore())
    except (OSError, ValueError):
        return False
    return plan is not None and not plan[1] and not plan[2]


def _download_size(plan):
    _tag, runtime, models = plan
    return (runtime["size"] if runtime else 0) + sum(file["size"] for model in models for file in model["files"])


class _ModelDownload(QObject):
    progress = pyqtSignal(int)
    completed = pyqtSignal(str)

    def __init__(self, store, plan, size):
        # The worker holds this object until it exits. No widget is used from
        # its thread, and Qt disconnects its signals if the panel is closed.
        super().__init__()
        self._store = store
        self._plan = plan
        self._size = size
        self._cancel = threading.Event()
        QCoreApplication.instance().aboutToQuit.connect(self.cancel)

    def start(self):
        threading.Thread(target=self._run, daemon=True, name="translation-model-download").start()

    @pyqtSlot()
    def cancel(self):
        self._cancel.set()

    def _run(self):
        tag, runtime, models = self._plan
        downloaded = 0
        last_percent = 0

        def report(received, _total):
            nonlocal last_percent
            percent = (downloaded + received) * 100 // self._size
            if percent != last_percent:
                last_percent = percent
                self.progress.emit(percent)

        options = {"cancelled": self._cancel.is_set, "progress": report}
        try:
            if runtime is not None:
                self._store.install_runtime(tag, runtime, **options)
                downloaded += runtime["size"]
                report(0, 0)
            for model in models:
                self._store.install_model(model, **options)
                downloaded += sum(file["size"] for file in model["files"])
                report(0, 0)
        except InstallCancelled:
            self.completed.emit("cancelled")
        except (HTTPException, OSError, ValueError):
            self.completed.emit("failed")
        else:
            self.completed.emit("complete")


def _icon(names, standard=None):
    from .icons import themed
    return themed(names, standard)


def languages():
    """[(code, name)] of the languages offered: I.K.E.'s languages and English."""
    found = dict(i18n.installed_packs())
    found.setdefault("en", "English")
    return sorted(found.items(), key=lambda kv: kv[1].lower())


def language_name(code):
    """The name of a language (its own), from a page's lang ("en-GB") or a pack's code."""
    if not code:
        return ""
    names = dict(languages())
    code = code.replace("-", "_")
    return names.get(code) or names.get(code.split("_")[0].lower()) or ""


class TranslatePanel(QWidget):
    """Offer in-place translation and verified model downloads under the toolbar button."""

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self._refreshing = False
        self._model_store = None
        self._model_download = None
        self._catalog = {"models": [], "runtime": {}}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*MARGINS)
        lay.setSpacing(8)
        self.setMinimumWidth(WIDTH)
        self._head(lay)
        self._language_card(lay)
        self._go_button(lay)
        self._engine_progress(lay)
        self._download_card(lay)
        self._site_switches(lay)
        self._footer(lay)
        self._connect()

    def _head(self, lay):
        """The title with its tinted icon, and the engine's state beside it."""
        self._title_icon = _icon(("translate", "crow-translate-tray", "preferences-desktop-locale"))
        head, self.head_icon, self.title = title_row(self, self._title_icon, T("Translate"))
        self.engine = self._note(0.82)
        self.engine.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        head.addWidget(self.engine, 1)
        self._tint_title()
        lay.addLayout(head)

    def _language_card(self, lay):
        """The page's language, the two languages and the kind of models."""
        language, card = self._card()
        self.found = self._note(1.0)
        card.addWidget(self.found)
        pair = QHBoxLayout()
        pair.setSpacing(6)
        self.source = QComboBox(self)
        self.source.setAccessibleName(T("Language of the page"))
        self.target = QComboBox(self)
        self.target.setAccessibleName(T("Translate into"))
        names = languages()
        self.source.addItem(T("Detect language"), "auto")
        for code, name in names:
            self.source.addItem(name, code)
            self.target.addItem(name, code)
        pair.addWidget(self.source, 1)
        pair.addWidget(QLabel("→", self))
        pair.addWidget(self.target, 1)
        card.addLayout(pair)
        # 1.1.42 (the owner's choice): fast or quality models, the same choice as in Settings
        tier = QHBoxLayout()
        tier.setSpacing(6)
        tier_label = QLabel(T("Translation models"), self)
        tier_label.setTextFormat(Qt.TextFormat.PlainText)
        self.tier = QComboBox(self)
        self.tier.setObjectName("ike_translate_tier")
        self.tier.setAccessibleName(T("Translation models"))
        self.tier.addItem(T("Fast"), "fast")
        self.tier.addItem(T("Quality"), "quality")
        tier_label.setBuddy(self.tier)
        tier.addWidget(tier_label)
        tier.addWidget(self.tier, 1)
        card.addLayout(tier)
        lay.addWidget(language)

    def _go_button(self, lay):
        """Translate, or show the original."""
        self.go = QPushButton(self._title_icon, "", self)
        self.go.setObjectName("ike_translate_go")
        self.go.setMinimumHeight(34)
        bold = self.go.font()
        bold.setBold(True)
        self.go.setFont(bold)
        self.go.setDefault(True)
        lay.addWidget(self.go)

    def _engine_progress(self, lay):
        """The blocks translated so far, and the engine's state read again each second."""
        self.translation_progress = QProgressBar(self)
        self.translation_progress.setTextVisible(False)
        self.translation_progress.setFixedHeight(6)
        self.translation_count = self._note()
        lay.addWidget(self.translation_progress)
        lay.addWidget(self.translation_count)
        self._update_engine()
        self._status_timer = QTimer(self)
        self._status_timer.setInterval(1000)
        self._status_timer.timeout.connect(self._update_engine)
        QCoreApplication.instance().aboutToQuit.connect(self._status_timer.stop)

    def _download_card(self, lay):
        """The models a translation needs: their download, its progress and its result."""
        self.model_card, model = self._card()
        self.model_note = self._note()
        model.addWidget(self.model_note)
        self.download = QPushButton(T("Download"), self)
        self.model_cancel = QPushButton(T("Cancel download"), self)
        self.model_progress = QProgressBar(self)
        self.model_progress.setAccessibleName(T("Translation download progress"))
        self.model_progress.hide()
        self.model_cancel.hide()
        controls = QHBoxLayout()
        controls.addWidget(self.model_progress, 1)
        controls.addWidget(self.download)
        controls.addWidget(self.model_cancel)
        model.addLayout(controls)
        self.model_result = self._note()
        self.model_result.hide()
        model.addWidget(self.model_result)
        lay.addWidget(self.model_card)
        self.model_card.hide()

    def _site_switches(self, lay):
        """This language and this site, always or never; then the Settings link."""
        self.always_language, self.always_language_label = self._switch(lay, "")
        self.always, self.always_label = self._switch(lay, T("Always translate this site"))
        self.never, self.never_label = self._switch(lay, T("Never offer this site"))
        self.settings = link_button(self, _icon(("configure", "preferences-system")), T("Languages and models…"))
        lay.addWidget(self.settings, 0, Qt.AlignmentFlag.AlignLeft)

    def _footer(self, lay):
        """Everything stays on this computer; a private window saves nothing."""
        footer = QHBoxLayout()
        lock = QLabel(self)
        lock.setPixmap(_icon(("object-locked", "security-high")).pixmap(14, 14))
        footer.addWidget(lock, 0, Qt.AlignmentFlag.AlignTop)
        privacy = self._note()
        privacy.setText(T("I.K.E. Translation Engine · powered by CTranslate2 · everything stays on this computer"))
        footer.addWidget(privacy, 1)
        lay.addLayout(footer)
        if self.win.private:
            private = self._note()
            private.setText(T("Private window: nothing is saved"))
            lay.addWidget(private)

    def _connect(self):
        """What each control does."""
        self.go.clicked.connect(self._translate)
        self.download.clicked.connect(self._download_model)
        self.model_cancel.clicked.connect(self._cancel_download)
        self.settings.clicked.connect(self._open_settings)
        self.source.currentIndexChanged.connect(self._source_chosen)
        self.target.currentIndexChanged.connect(self._target_chosen)
        self.tier.currentIndexChanged.connect(self._tier_chosen)
        self.always_language.clicked.connect(self._always_language_clicked)
        self.always.clicked.connect(self._always_clicked)
        self.never.clicked.connect(self._never_clicked)

    def _tint_title(self):
        from .polish import TranslatePulse

        tinted = TranslatePulse.tinted_icon(self._title_icon, self.palette())
        self.head_icon.setPixmap(trim_left(tinted.pixmap(18, 18)))

    def _note(self, factor=0.88):
        label = dim(QLabel(self), factor)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        return label

    def _card(self):
        frame = QFrame(self)
        frame.setObjectName("ike_translate_card")
        frame.setStyleSheet("QFrame#ike_translate_card { border: 1px solid palette(mid); border-radius: 5px; }")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(6)
        return frame, layout

    def _switch(self, layout, text):
        row = QHBoxLayout()
        row.setSpacing(8)
        label = QLabel(text, self)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        switch = Switch(self)
        switch.setAccessibleName(text)
        label.setBuddy(switch)
        row.addWidget(label, 1)
        row.addWidget(switch)
        layout.addLayout(row)
        return switch, label

    @property
    def cfg(self):
        return self.win.app.config

    def _view(self):
        return self.win.current_view()

    def refresh(self):
        self._refreshing = True
        try:
            target = self.win.translate_target()
            index = self.target.findData(target)
            if index < 0:
                index = self.target.findData(target.replace("-", "_").split("_")[0])
            self.target.setCurrentIndex(max(0, index))
            self.tier.setCurrentIndex(max(0, self.tier.findData(self.win.translate_tier())))
            self.source.setCurrentIndex(0)
            try:
                self._catalog = translatehw.load_catalog()
                if self._model_store is None:
                    self._model_store = ModelStore()
                self._mark_installed_sources()
            except (OSError, ValueError):
                self._catalog = {"models": [], "runtime": {}}
            self._show_target()
            self._update_engine()
        finally:
            self._refreshing = False

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "head_icon"):
            self._tint_title()

    def showEvent(self, event):
        super().showEvent(event)
        self._tint_title()
        self._update_engine()
        self._status_timer.start()

    def hideEvent(self, event):
        self._status_timer.stop()
        super().hideEvent(event)

    def _mark_installed_sources(self):
        installed = self._model_store.installed_models()
        sources = {translate.language_code(model["source"]) for model in self._catalog["models"]
                   if model["id"] in installed}
        from PyQt6.QtGui import QIcon
        from PyQt6.QtWidgets import QStyle

        # dialog-ok-apply first: Papirus-Dark has it, not emblem-default (found only in the fallback set)
        check = _icon(("dialog-ok-apply", "emblem-default"), QStyle.StandardPixmap.SP_DialogApplyButton)

        for index in range(1, self.source.count()):
            code = translate.language_code(self.source.itemData(index))
            self.source.setItemIcon(index, check if code in sources else QIcon())

    def _local_source(self):
        source = self.source.currentData()
        return getattr(self._view(), "_ike_translation_language", "") if source == "auto" else source

    def _local_options(self):
        if not translatehw.engine_supported()[0]:
            return None, T("This processor cannot run the translation engine")
        source, target = self._local_source(), self.target.currentData()
        if not source or translate.same_language(source, target):
            return None, ""
        route = local_translation_route(source, target, self._catalog, self.win.translate_tier())
        if not route:
            return None, T("This language is not available yet")
        try:
            plan = _download_plan(route, self._catalog, self._model_store)
            if plan is None:
                return None, T("The local translation engine is unavailable for this version of Python.")
            if _download_size(plan) and self.win.private:
                return None, T("Install translation models from a regular window first.")
            return plan, ""
        except (OSError, ValueError):
            return None, T("Could not read the local translation models.")

    def _show_target(self):
        view = self._view()
        web = bool(view and view.url().scheme() in ("http", "https"))
        active = web and self.win.translate_local_active(view)
        target = self.target.currentText()
        self.go.setText(T("Show the original") if active else T("Translate into %s") % target)
        self.go.setEnabled(bool(active or web and not view.loading))
        self.source.setEnabled(bool(web and not active))
        self.target.setEnabled(bool(web and not active))

        language = getattr(view, "_ike_translation_language", "")
        name = language_name(language) or language
        self.found.setText(T("This page is in %s") % name if name else T("Language not recognised"))
        self._show_switches(view, web, language, name)

        in_progress = self._model_download is not None
        plan, reason = (self._local_options() if web and not view.loading and not active and not in_progress
                        else (None, self.model_note.text() if in_progress else ""))
        size = _download_size(plan) if plan is not None else 0
        self.go.setEnabled(self.go.isEnabled() and (active or plan is not None and not size))
        if size:
            source = self._local_source()
            reason = T("This translation needs the %s → %s model · %s") % (
                language_name(source) or source, target, _fmt_size(size))
        self.model_note.setText(reason)
        self.model_note.setVisible(bool(reason))
        self.download.setVisible(bool(size))
        self.model_card.setVisible(bool(reason or in_progress or not self.model_result.isHidden()))

    def _show_switches(self, view, web, language, name):
        host = view.url().host().lower() if web else ""
        site_excluded = translate.preference(self.cfg, "translate_never_sites", host)
        lang_excluded = translate.preference(self.cfg, "translate_never_languages", translate.language_code(language))
        language_text = T("Always translate %s") % name if name else T("Always translate this language")
        self.always_language_label.setText(language_text)
        self.always_language.setAccessibleName(language_text)
        editable = web and not self.win.private
        switches = (
            (self.always_language, self.always_language_label,
             editable and bool(language) and not lang_excluded and not site_excluded,
             translate.preference(self.cfg, "translate_always_languages", translate.language_code(language))),
            (self.always, self.always_label, editable and bool(host) and not site_excluded, translate.always(self.cfg, host)),
            (self.never, self.never_label, editable and bool(host), site_excluded),
        )
        for switch, label, enabled, checked in switches:
            switch.setEnabled(enabled)
            label.setEnabled(enabled)
            switch.setChecked(checked and not self.win.private)

    def _update_engine(self):
        view = self._view()
        busy = bool(getattr(view, "_ike_translation_busy", False))
        running, memory = self.win.translation_engine_usage()
        old_layout = (self.engine.text(), not self.translation_progress.isHidden())
        if busy:
            status = T("Translating…")
        elif running:
            status = T("Engine on · %s") % _fmt_size(memory) if memory else T("Engine on")
        else:
            status = T("Engine off · starts when needed")
        if self.engine.text() != status:
            self.engine.setText(status)
        done, total = self.win.translation_progress(view)
        self.translation_progress.setRange(0, total)
        if total:
            self.translation_progress.setValue(done)
        count = T("%d of %d blocks") % (done, total) if total else ""
        self.translation_count.setText(count)
        self.translation_progress.setAccessibleName(count or status)
        self.translation_progress.setVisible(busy)
        self.translation_count.setVisible(busy and bool(count))
        if old_layout != (status, busy):
            self._fit_panel()

    def translation_language_changed(self, view):
        if self._view() is view:
            self._show_target()
            self._update_engine()
            self._fit_panel()

    def translation_activity_changed(self, view):
        if self._view() is view and self.isVisible():
            self._update_engine()

    def _fit_panel(self):
        menu, _panel = self.win.panel_of("translate")
        if menu is not None and menu.isVisible():
            self.win.fit_panel("translate")

    def _close(self):
        menu, _panel = self.win.panel_of("translate")
        if menu is not None:
            menu.hide()

    def _translate(self):
        self.model_result.hide()
        if self.win.translate_local_active(self._view()):
            self.win.show_original()
        else:
            self.win.translate_page(self.target.currentData(), self._local_source())
        self._show_target()
        self._update_engine()
        self._fit_panel()

    def _download_model(self):
        if self._model_download is not None:
            return
        plan, _reason = self._local_options()
        size = _download_size(plan) if plan is not None else 0
        if not size:
            self._show_target()
            return
        self.model_result.hide()
        self.model_progress.setRange(0, 100)
        self.model_progress.setValue(0)
        self.model_progress.show()
        self.model_cancel.setEnabled(True)
        self.model_cancel.show()
        job = self._model_download = _ModelDownload(self._model_store, plan, size)
        job.progress.connect(self.model_progress.setValue)
        job.completed.connect(self._download_finished)
        self._show_target()
        self._fit_panel()
        try:
            job.start()
        except RuntimeError:
            self._download_finished("failed")

    def _cancel_download(self):
        if self._model_download is not None:
            self.model_cancel.setEnabled(False)
            self._model_download.cancel()

    @pyqtSlot(str)
    def _download_finished(self, result):
        self._model_download = None
        self.model_progress.hide()
        self.model_cancel.hide()
        if result == "complete":
            self.model_result.setText(T("Translation models are ready."))
            try:
                self._mark_installed_sources()
            except OSError:
                pass
        elif result == "cancelled":
            self.model_result.setText(T("Download cancelled."))
        else:
            self.model_result.setText(T("Could not download the translation models."))
        self.model_result.show()
        self._show_target()
        self._fit_panel()

    def _source_chosen(self, _i):
        if not self._refreshing:
            self.model_result.hide()
            self._show_target()
            self._fit_panel()

    def _target_chosen(self, _i):
        if self._refreshing:
            return
        code = self.target.currentData() or ""
        if self.win.private:
            self.win._private_translate_target = code
        else:
            self.cfg["translate_target"] = "" if code == i18n.current() else code
            self.cfg.save()
        self.win.refresh_translation_offers()
        self._source_chosen(_i)

    def _tier_chosen(self, _i):
        if self._refreshing:
            return
        tier = self.tier.currentData()
        if self.win.private:
            self.win._private_translate_tier = tier
        else:
            self.cfg["translate_tier"] = tier
            self.cfg.save()
        self.win.refresh_translation_offers()
        self._source_chosen(_i)

    def _always_clicked(self, on):
        view = self._view()
        if view is not None and not self.win.private:
            translate.set_always(self.cfg, view.url().host(), on)
            self._save_rules(view, on)

    def _always_language_clicked(self, on):
        view = self._view()
        if view is not None and not self.win.private:
            language = translate.language_code(getattr(view, "_ike_translation_language", ""))
            translate.set_preference(self.cfg, "translate_always_languages", language, on)
            self._save_rules(view, on)

    def _never_clicked(self, on):
        view = self._view()
        if view is not None and not self.win.private:
            translate.set_preference(self.cfg, "translate_never_sites", view.url().host().lower(), on)
            self._save_rules(view)

    def _save_rules(self, view, start=False):
        self.cfg.save()
        self.win.refresh_translation_offers()
        if start and not self.win.translate_local_active(view):
            self.win.apply_automatic_translation(view)
        self.translation_language_changed(view)

    def _open_settings(self):
        self._close()
        settings = self.win.open_settings("translation")
        settings.stack.currentWidget().ensureWidgetVisible(settings.translation_models, 0, 20)
