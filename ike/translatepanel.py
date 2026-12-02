"""The panel of the fixed Translate button (1.1.33, the owner: the translate
button out of the address bar, fixed beside it, with a panel "consistent with
the other buttons' menus").

It opens under the button as the other panels do (window.show_translate_panel):
the language of the page in front, the languages to translate from and into,
"Translate the page into ...", "Show the original page" on a translation, the
service for pages (Google Translate, I.K.E.'s since 1.1.6; Yandex Translate; an
address of one's own, the Settings' "Translation service"), the text selected
in the page sent to DeepL, Google or Lingva in a new tab, and the sites always
translated (never in a private window). The addresses: translate.py. Nothing
is sent anywhere while the panel is only open: a service gets the page's
address, or the selected text, only when its button is pressed.
"""

import sys
import threading
from http.client import HTTPException

from PyQt6.QtCore import QCoreApplication, QObject, Qt, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from . import i18n, translate, translatehw
from .dialogs import _fmt_size
from .i18n import T
from .panelkit import MARGINS, WIDTH, dim, link_button, title_row
from .translatemodels import InstallCancelled, ModelStore


def _t(text):
    """Marks a text for the language packs (tools/check-lang.py); T() translates it when shown."""
    return text


# the notes of the page services (their names are their own and stay as they are)
SERVICE_NOTES = {"local": _t("On this computer, nothing leaves it"),
                 "google": _t("The whole page · included with I.K.E."),
                 "yandex": _t("The whole page"),
                 "custom": _t("An address of your choice, in the Settings")}
OWN = _t("Another service…")
LOCAL = _t("I.K.E. Translation Engine")


def local_translation_route(source, target, catalog):
    """Match catalogue language tags, preferring a direct route."""
    if not source or not target or source == "auto":
        return ()
    names = {code.casefold(): code for model in catalog["models"] for code in (model["source"], model["target"])}

    def candidates(code):
        tag = code.replace("_", "-").casefold()
        base = tag.partition("-")[0]
        return dict.fromkeys((names.get(tag, tag), names.get(base, base)))

    fallback = ()
    for src in candidates(source):
        for dst in candidates(target):
            route = translatehw.choose_route(catalog, src, dst)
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


def _icon(names):
    from .icons import themed
    return themed(names)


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


class ServiceCard(QFrame):
    """A page service: a radio button with its name, a dimmed line under it; the
    whole card can be clicked."""

    chosen = pyqtSignal(str)

    def __init__(self, key, name, note, parent=None):
        super().__init__(parent)
        self.key = key
        self.setObjectName("ike_translate_card")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(0)
        self.radio = QRadioButton(name, self)
        f = self.radio.font()
        f.setBold(True)
        self.radio.setFont(f)
        self.note = dim(QLabel(note, self), 0.88)
        self.note.setWordWrap(True)
        self.note.setIndent(self.radio.style().pixelMetric(self.radio.style().PixelMetric.PM_ExclusiveIndicatorWidth)
                            + self.radio.style().pixelMetric(self.radio.style().PixelMetric.PM_RadioButtonLabelSpacing))
        lay.addWidget(self.radio)
        lay.addWidget(self.note)
        self.radio.toggled.connect(self._toggled)
        self.radio.clicked.connect(lambda _c=False: self.chosen.emit(self.key))
        self._toggled(False)

    def _toggled(self, on):
        self.setStyleSheet("QFrame#ike_translate_card { border: 1px solid %s; border-radius: 5px; }"
                           % ("palette(highlight)" if on else "palette(mid)"))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.radio.click()             # the whole card chooses (its group keeps one chosen)
            self.radio.setFocus()
        e.accept()                         # the panel's menu stays open

    def mouseReleaseEvent(self, e):
        e.accept()                         # else the menu takes the release as a choice and closes


class TranslatePanel(QWidget):
    """Popup of the toolbar's fixed Translate button."""

    def __init__(self, window):
        super().__init__(window)
        from .uistyle import Switch
        self.win = window
        self._busy = False
        self._page_lang = ""
        self._model_store = None
        self._model_download = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*MARGINS)
        lay.setSpacing(8)

        # 1. the title, and the page's language
        head, self.head_icon, self.title = title_row(
            self, _icon(("translate", "crow-translate-tray", "preferences-desktop-locale")), T("Translate"))
        self.found = dim(QLabel(self), 1.0)
        self.found.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        head.addWidget(self.found)
        lay.addLayout(head)

        # 2. from → into, and the button
        pair = QHBoxLayout()
        pair.setSpacing(6)
        self.source = QComboBox(self)
        self.source.setAccessibleName(T("Language of the page"))
        self.source.addItem(T("Detect language"), "auto")
        self.target = QComboBox(self)
        self.target.setAccessibleName(T("Translate into"))
        for code, name in languages():
            self.source.addItem(name, code)
            self.target.addItem(name, code)
        arrow = QLabel("→", self)
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pair.addWidget(self.source, 1)
        pair.addWidget(arrow)
        pair.addWidget(self.target, 1)
        lay.addLayout(pair)
        self.go = QPushButton(_icon(("translate", "crow-translate-tray", "preferences-desktop-locale")), "", self)
        self.go.setObjectName("ike_translate_go")
        self.go.setMinimumHeight(34)
        f = self.go.font()
        f.setBold(True)
        self.go.setFont(f)
        self.go.setDefault(True)
        # 1.1.34 (the owner: exactly KDE): no style sheet of its own - the desktop's
        # style draws it, with Breeze its default button (blue-tinted ground,
        # the blue edge under the mouse, the 5-px corners)
        lay.addWidget(self.go)
        self.model_note = dim(QLabel(self), 0.88)
        self.model_note.setTextFormat(Qt.TextFormat.PlainText)
        self.model_note.setWordWrap(True)
        self.model_note.hide()
        lay.addWidget(self.model_note)
        self.model_progress = QProgressBar(self)
        self.model_progress.setAccessibleName(T("Translation download progress"))
        self.model_progress.hide()
        self.model_cancel = QPushButton(T("Cancel download"), self)
        self.model_cancel.hide()
        download_controls = QHBoxLayout()
        download_controls.addWidget(self.model_progress, 1)
        download_controls.addWidget(self.model_cancel)
        lay.addLayout(download_controls)
        self.model_result = dim(QLabel(self), 0.88)
        self.model_result.setWordWrap(True)
        self.model_result.hide()
        lay.addWidget(self.model_result)
        self.original = link_button(self, _icon(("go-previous",)), T("Show the original page"))
        lay.addWidget(self.original, 0, Qt.AlignmentFlag.AlignLeft)

        # 3. the service for pages
        lay.addWidget(self._line())
        lay.addWidget(self._heading(T("Service for pages")))
        self.cards = {}
        self.service_group = QButtonGroup(self)      # the cards' radios are not siblings
        self.service_group.setExclusive(True)
        for key in ("local", *translate.PAGE_SERVICES):
            name = translate.PAGE[key][0] if key in translate.PAGE else T(LOCAL if key == "local" else OWN)
            card = ServiceCard(key, name, T(SERVICE_NOTES[key]), self)
            card.chosen.connect(self._service_chosen)
            self.service_group.addButton(card.radio)
            lay.addWidget(card)
            self.cards[key] = card
        self.settings = link_button(self, _icon(("configure", "preferences-system")), T("Settings…"))
        lay.addWidget(self.settings, 0, Qt.AlignmentFlag.AlignLeft)

        # 4. the selected text
        lay.addWidget(self._line())
        lay.addWidget(self._heading(T("Selected text")))
        row = QHBoxLayout()
        row.setSpacing(6)
        self.text_buttons = {}
        for key, (name, _url) in translate.TEXT.items():
            b = QPushButton(name, self)
            b.setMinimumHeight(30)
            b.setToolTip(T("Translate the selected text with %s, in a new tab") % name)
            b.clicked.connect(lambda _c=False, k=key: self._text(k))
            row.addWidget(b, 1)
            self.text_buttons[key] = b
        lay.addLayout(row)
        self.text_hint = dim(QLabel(T("Select some text in the page, then choose a service: "
                                      "it opens in a new tab."), self), 0.88)
        self.text_hint.setWordWrap(True)
        lay.addWidget(self.text_hint)

        # 5. this site always translated; what leaves I.K.E.
        lay.addWidget(self._line())
        site = QHBoxLayout()
        site.setSpacing(8)
        self.always_label = QLabel(T("Always translate the pages of this site"), self)
        self.always_label.setWordWrap(True)
        self.always = Switch(self)
        self.always.setAccessibleName(self.always_label.text())
        self.always_label.setBuddy(self.always)
        site.addWidget(self.always_label, 1)
        site.addWidget(self.always, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(site)
        self.privacy = dim(QLabel(T("Online services receive the page address or selected text "
                                    "when you use them."), self), 0.85)
        self.privacy.setWordWrap(True)
        lay.addWidget(self.privacy)
        self.setMinimumWidth(WIDTH)

        self.go.clicked.connect(self._translate)
        self.original.clicked.connect(self._original)
        self.settings.clicked.connect(self._open_settings)
        self.source.currentIndexChanged.connect(self._source_chosen)
        self.target.currentIndexChanged.connect(self._target_chosen)
        self.model_cancel.clicked.connect(self._cancel_download)
        self.always.clicked.connect(self._always_clicked)

    def _line(self):
        sep = QFrame(self)
        sep.setFrameShape(QFrame.Shape.HLine)
        return sep

    def _heading(self, text):
        label = QLabel(text, self)
        f = label.font()
        f.setBold(True)
        label.setFont(f)
        return label

    # --- what the panel shows -------------------------------------------
    @property
    def cfg(self):
        return self.win.app.config

    def _view(self):
        return self.win.current_view()

    def _url(self):
        v = self._view()
        return v.url().toString() if v else ""

    def refresh(self):
        self._busy = True
        try:
            target = self.win.translate_target()
            i = self.target.findData(target)
            if i < 0:
                i = self.target.findData(target.split("_")[0])
            self.target.setCurrentIndex(max(0, i))
            self.source.setCurrentIndex(0)
            which = translate.page_service(self.cfg)
            for key, card in self.cards.items():
                card.radio.setChecked(key == which)
            self.settings.setVisible(which == "custom")
            self._page_lang = getattr(self._view(), "_ike_translation_language", "")
            self._show_language()
            self._show_target()
        finally:
            self._busy = False

    def _local_source(self):
        source = self.source.currentData()
        if source and source != "auto":
            return source
        return getattr(self._view(), "_ike_translation_language", "") or self._page_lang

    def _local_options(self):
        if not translatehw.engine_supported()[0]:
            return None, T("Local translation requires a processor with SSE4.1.")
        source = self._local_source()
        if not source:
            return None, T("Choose the language of the page to use local translation.")
        try:
            catalog = translatehw.load_catalog()
            route = local_translation_route(source, self.target.currentData(), catalog)
            if not route:
                return None, T("No local model is available for this language pair.")
            if self._model_store is None:
                self._model_store = ModelStore()
            plan = _download_plan(route, catalog, self._model_store)
            if plan is None:
                return None, T("The local translation engine is unavailable for this version of Python.")
            if _download_size(plan) and getattr(self.win, "private", False):
                return None, T("Install translation models from a regular window first.")
            return plan, ""
        except (OSError, ValueError):
            return None, T("Could not read the local translation models.")

    def _show_target(self):
        target = self.target.currentText() or language_name(self.win.translate_target())
        self.go.setText(T("Translate the page into %s") % target)
        view, url = self._view(), self._url()
        web = url.startswith(("http://", "https://"))
        local = translate.page_service(self.cfg) == "local"
        active = bool(view and self.win.translate_local_active(view))
        shown = bool(translate.original(url)) or active
        self.original.setVisible(shown)
        self.go.setEnabled(web and not shown)
        self.model_note.hide()
        for button in self.text_buttons.values():
            button.setEnabled(web)
        host = view.url().host().lower() if view else ""
        private = bool(getattr(self.win, "private", False))
        self.always.setEnabled(web and not (shown and not active) and not private and bool(host))
        self.always.setChecked(translate.always(self.cfg, host) and not private)
        self.always_label.setEnabled(self.always.isEnabled())
        if not (local and web and not shown):
            return
        if self._model_download is not None:
            self.go.setEnabled(False)
            return
        plan, reason = self._local_options()
        self.go.setEnabled(plan is not None)
        if reason:
            self.model_note.setText(reason)
            self.model_note.show()
        if plan is not None:
            size = _download_size(plan)
            if size:
                source = self._local_source()
                self.go.setText(T("Download %s → %s (%s)") % (language_name(source) or source, target, _fmt_size(size)))

    def _show_language(self):
        name = language_name(self._page_lang)
        self.found.setText(T("Page language: %s") % name if name else "")

    def translation_language_changed(self, view):
        if self._view() is view:
            self._page_lang = getattr(view, "_ike_translation_language", "")
            self._show_language()
            self._show_target()
            self._fit_panel()

    def _fit_panel(self):
        menu, _panel = self.win.panel_of("translate")
        if menu is not None and menu.isVisible():
            self.win.fit_panel("translate")

    # --- what the panel does --------------------------------------------
    def _close(self):
        menu, _panel = self.win.panel_of("translate")
        if menu is not None:
            menu.hide()

    def _translate(self):
        src = self.source.currentData() or "auto"
        if translate.page_service(self.cfg) == "local":
            if self._model_download is not None:
                return
            plan, _reason = self._local_options()
            if plan is None:
                self._show_target()
                return
            size = _download_size(plan)
            if size:
                self._start_download(plan, size)
                return
            src = self._local_source()
        self._close()
        self.win.translate_page(self.target.currentData(), src)

    def _start_download(self, plan, size):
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
        elif result == "cancelled":
            self.model_result.setText(T("Download cancelled."))
        else:
            self.model_result.setText(T("Could not download the translation models."))
        self.model_result.show()
        self._show_target()
        self._fit_panel()

    def _original(self):
        self._close()
        self.win.show_original()

    def _text(self, key):
        self._close()
        self.win.translate_text(key, self.target.currentData())

    def _source_chosen(self, _i):
        if not self._busy:
            self.model_result.hide()
            self._show_target()
            self._fit_panel()

    def _target_chosen(self, _i):
        if self._busy:
            return
        code = self.target.currentData() or ""
        # I.K.E.'s own language is the default: it is not kept as a choice
        self.cfg["translate_target"] = "" if code == i18n.current() else code
        self.cfg.save()
        self.model_result.hide()
        self._show_target()
        self._fit_panel()

    def _service_chosen(self, key):
        if self._busy:
            return
        self.cfg["translate_service"] = key
        self.cfg.save()
        self.settings.setVisible(key == "custom")
        self.model_result.hide()
        self._show_target()
        self._fit_panel()

    def _always_clicked(self, on):
        v = self._view()
        if v is None or getattr(self.win, "private", False):
            return
        local = translate.page_service(self.cfg) == "local"
        if on and not local and not self.win.translate_allowed():
            self.always.setChecked(False)
            return
        translate.set_always(self.cfg, v.url().host(), on)
        self.cfg.save()
        if on:
            if local:
                plan, _reason = self._local_options()
                if plan is None or _download_size(plan):
                    return                     # no automatic downloads
                self._close()
                self.win.translate_page(self.target.currentData(), self._local_source())
            else:
                self._close()
                self.win.translate_page(self.target.currentData())

    def _open_settings(self):
        self._close()
        self.win.open_settings("translation")
