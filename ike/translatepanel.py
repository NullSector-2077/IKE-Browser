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

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from . import i18n, translate
from .i18n import T
from .panelkit import MARGINS, WIDTH, dim, link_button, title_row


def _t(text):
    """Marks a text for the language packs (tools/check-lang.py); T() translates it when shown."""
    return text


# the notes of the page services (their names are their own and stay as they are)
SERVICE_NOTES = {"google": _t("The whole page · included with I.K.E."),
                 "yandex": _t("The whole page"),
                 "custom": _t("An address of your choice, in the Settings")}
OWN = _t("Another service…")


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
        # 1.1.34 (the owner): KDE's style - Breeze's default button, the theme's blue edge on its own
        # ground, its corners just softened
        self.go.setStyleSheet("QPushButton#ike_translate_go { background: palette(button);"
                              " color: palette(button-text); border: 1px solid palette(highlight);"
                              " border-radius: 3px; padding: 6px 12px; }"
                              "QPushButton#ike_translate_go:hover { background: palette(midlight); }"
                              "QPushButton#ike_translate_go:disabled { border-color: palette(mid); }")
        lay.addWidget(self.go)
        self.original = link_button(self, _icon(("go-previous",)), T("Show the original page"))
        lay.addWidget(self.original, 0, Qt.AlignmentFlag.AlignLeft)

        # 3. the service for pages
        lay.addWidget(self._line())
        lay.addWidget(self._heading(T("Service for pages")))
        self.cards = {}
        self.service_group = QButtonGroup(self)      # the cards' radios are not siblings
        self.service_group.setExclusive(True)
        for key in translate.PAGE_SERVICES:
            name = translate.PAGE[key][0] if key in translate.PAGE else T(OWN)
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
        self.privacy = dim(QLabel(T("I.K.E. does not translate by itself: the page address goes to the "
                                    "chosen service only when you press Translate, a selected text only "
                                    "when you choose its service."), self), 0.85)
        self.privacy.setWordWrap(True)
        lay.addWidget(self.privacy)
        self.setMinimumWidth(WIDTH)

        self.go.clicked.connect(self._translate)
        self.original.clicked.connect(self._original)
        self.settings.clicked.connect(self._open_settings)
        self.target.currentIndexChanged.connect(self._target_chosen)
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
            url = self._url()
            web = url.startswith(("http://", "https://"))
            shown = translate.original(url)
            target = self.win.translate_target()
            i = self.target.findData(target)
            if i < 0:
                i = self.target.findData(target.split("_")[0])
            self.target.setCurrentIndex(max(0, i))
            self.source.setCurrentIndex(0)
            which = translate.service(self.cfg)
            for key, card in self.cards.items():
                card.radio.setChecked(key == which)
            self.settings.setVisible(which == "custom")
            self.go.setEnabled(web and not shown)
            self.original.setVisible(bool(shown))
            for b in self.text_buttons.values():
                b.setEnabled(web)
            host = self._view().url().host().lower() if self._view() else ""
            private = bool(getattr(self.win, "private", False))
            self.always.setEnabled(web and not shown and not private and bool(host))
            self.always.setChecked(translate.always(self.cfg, host) and not private)
            self.always_label.setEnabled(self.always.isEnabled())
            self._show_target()
            self._page_lang = ""
            self.found.setText("")
            self._ask_language()
        finally:
            self._busy = False

    def _show_target(self):
        name = self.target.currentText() or language_name(self.win.translate_target())
        self.go.setText(T("Translate the page into %s") % name)

    def _ask_language(self):
        """The page's own language (its <html lang>), asked of the page in I.K.E.'s world."""
        v = self._view()
        if v is None or not self._url().startswith(("http://", "https://")):
            return
        from PyQt6.QtWebEngineCore import QWebEngineScript
        v.page().runJavaScript("document.documentElement ? document.documentElement.lang || '' : ''",
                               QWebEngineScript.ScriptWorldId.ApplicationWorld, self._got_language)

    def _got_language(self, lang):
        try:
            name = language_name(lang if isinstance(lang, str) else "")
            self._page_lang = lang if name else ""
            self.found.setText(T("Page language: %s") % name if name else "")
        except RuntimeError:
            pass                       # the panel is gone

    # --- what the panel does --------------------------------------------
    def _close(self):
        menu, _panel = self.win.panel_of("translate")
        if menu is not None:
            menu.hide()

    def _translate(self):
        src = self.source.currentData() or "auto"
        self._close()
        self.win.translate_page(self.target.currentData(), src)

    def _original(self):
        self._close()
        self.win.show_original()

    def _text(self, key):
        self._close()
        self.win.translate_text(key, self.target.currentData())

    def _target_chosen(self, _i):
        if self._busy:
            return
        code = self.target.currentData() or ""
        # I.K.E.'s own language is the default: it is not kept as a choice
        self.cfg["translate_target"] = "" if code == i18n.current() else code
        self.cfg.save()
        self._show_target()

    def _service_chosen(self, key):
        if self._busy:
            return
        self.cfg["translate_service"] = key
        self.cfg.save()
        self.settings.setVisible(key == "custom")

    def _always_clicked(self, on):
        v = self._view()
        if v is None or getattr(self.win, "private", False):
            return
        if on and not self.win.translate_allowed():
            self.always.setChecked(False)
            return
        translate.set_always(self.cfg, v.url().host(), on)
        self.cfg.save()
        if on:
            self._close()
            self.win.translate_page(self.target.currentData())

    def _open_settings(self):
        self._close()
        self.win.open_settings("translation")
