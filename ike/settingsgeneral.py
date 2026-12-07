"""The Settings pages General, Downloads, Updates and System: the start, the home page, mail links, gestures, the
download folder, I.K.E.'s updates, the desktop, speed and memory, and their saving (a part of SettingsDialog,
settingsdialog.py)."""

import time

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .dialogs import Note, _row, _wrapping
from .i18n import T
from .uistyle import Switch


class SettingsGeneral:
    """The pages General, Downloads, Updates and System of SettingsDialog."""

    # --- pages -------------------------------------------------------
    def _general(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        f = QFormLayout()
        lay.addLayout(f)
        self.startup = QComboBox()
        for key, label in (("restore", T("Restore the previous session")),
                           ("home", T("Open the home page")),
                           ("newtab", T("Open a new tab"))):
            self.startup.addItem(label, key)
        self.startup.setCurrentIndex(max(0, self.startup.findData(self.cfg["startup"])))
        self.lazy = Switch(T("Load restored tabs only when they are opened (faster start)"))
        self.lazy.setChecked(bool(self.cfg["lazy_restore"]))
        self.homepage = QLineEdit(self.cfg["homepage"])
        self.homepage.setPlaceholderText("ike:newtab")
        default_btn = QPushButton(T("Make I.K.E. the default browser"))
        default_btn.clicked.connect(self._make_default)
        from .mailto import SERVICES
        self.mail = QComboBox()
        self.mail.addItem(T("Ask each time"), "ask")
        for key, name in SERVICES:
            self.mail.addItem(name, key)
        self.mail.addItem(T("The computer's mail program"), "system")
        self.mail.setCurrentIndex(max(0, self.mail.findData(self.cfg["mail_handler"])))
        _row(f, T("At startup"), self.startup, T("What I.K.E. shows when it starts."))
        _row(f, "", _wrapping(self.lazy),
             T("Tabs of the last session wait until you open them: I.K.E. starts sooner and uses "
               "less memory."))
        _row(f, T("Home page"), self.homepage,
             T("The page of the Home button. ike:newtab is the new tab page."))
        _row(f, "", default_btn, T("Links opened in other programs will open in I.K.E."))
        _row(f, T("Email links"), self.mail, T("What happens when you click an email address on a page."))
        box, g = self._group(T("Browsing"))
        self.gestures = Switch(T("Mouse gestures: hold the right button and draw ← back, → forward, "
                                    "↑ reload, ↓→ close the tab"))
        self.gestures.setChecked(bool(self.cfg["mouse_gestures"]))
        _row(g, "", _wrapping(self.gestures), T("A right click without moving the mouse still opens the menu."))
        for ext_id in ("autoscroll", "middleclick", "commandbar"):       # (1.1.48: from I.K.E. extensions)
            self._ext_row(g, ext_id)
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _system(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        box, f = self._group(T("Desktop integration"))
        self._ext_row(f, "plasma")
        self.di = {}
        desktop = (
            ("di_media", T("Media controls: the media widget, the lock screen and the media keys "
                           "control the tab playing sound")),
            ("di_downloads", T("Show downloads in Plasma’s notifications")),
            ("di_krunner", T("Find open tabs and bookmarks with KRunner")),
            ("di_kdeconnect", T("“Send to device” with KDE Connect")))
        for key, label in desktop:
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.di[key] = c
            _row(f, "", _wrapping(c))
        # the note of the whole box, across its width (1.1.24: in the options'
        # column, set on one line with the other boxes', it could need three
        # lines, GNOME's font in Filipino, and Qt's form gave it two)
        f.addRow(Note(T("For KDE Plasma. All of it is off while the “Plasma integration” extension is off.")))
        lay.addWidget(box)
        box, f = self._group(T("Speed and memory"))
        self.smooth = Switch(T("Smooth scrolling of pages (after a restart)"))
        self.smooth.setChecked(bool(self.cfg["smooth_scrolling"]))
        _row(f, "", self.smooth, T("Pages glide when you scroll with the wheel or the keys."))
        self.sleep = QSpinBox()
        self.sleep.setRange(0, 600)
        self.sleep.setSuffix(" min")
        self.sleep.setSpecialValueText(T("Never"))
        self.sleep.setValue(int(self.cfg["tab_sleep_minutes"]))
        _row(f, T("Suspend inactive tabs after"), self.sleep,
             T("Background tabs unused for this long are suspended to free memory"))
        # battery saver (1.1.24, battery.py): off by default
        self.battery_saver = Switch(T("Battery saver"))
        self.battery_saver.setChecked(bool(self.cfg["battery_saver"]))
        _row(f, "", self.battery_saver, T("On battery, background tabs pause after a minute and the "
                                          "interface's animations and tab pictures stop."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _updates(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        box, f = self._group(T("I.K.E. updates"))
        self.upd = QComboBox()
        for key, label in (("auto", T("Install automatically")), ("ask", T("Ask before installing")),
                           ("off", T("Do not check"))):
            self.upd.addItem(label, key)
        self.upd.setCurrentIndex(max(0, self.upd.findData(self.cfg["app_updates"])))
        self.channel = QComboBox()
        self.channel.addItem(T("Stable"), "stable")
        self.channel.addItem(T("Experimental (beta)"), "beta")
        self.channel.setCurrentIndex(max(0, self.channel.findData(self.cfg["update_channel"])))
        f.addRow(T("New versions"), self.upd)
        _row(f, T("Update channel"), self.channel,
             T("Experimental: new versions sooner, with a higher chance of problems."))
        check = QPushButton(T("Check now"))
        check.setIcon(QIcon.fromTheme("system-software-update"))
        check.clicked.connect(self._check_app_now)
        last = self.cfg["last_app_check"]
        self.app_last = Note(T("Last check: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never")))
        row = QHBoxLayout()
        row.addWidget(check)
        row.addWidget(self.app_last, 1)
        _row(f, "", row)
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _check_app_now(self):
        """Updates → Check now: the settings shown are applied, then the same
        check as Help → Check for I.K.E. updates."""
        self.apply()
        self.app.check_app_update(manual=True)

    def _make_default(self):
        # 1.1.24: written in ~/.config/mimeapps.list as the XDG specification
        # says (handoff.py); xdg-settings (xdg-utils) is no longer used
        from .handoff import set_default_browser
        try:
            set_default_browser()
            QMessageBox.information(self, "I.K.E.", T("I.K.E. is now the default browser."))
        except (OSError, ValueError):       # a list not written, or one not UTF-8 left as it was
            QMessageBox.warning(self, "I.K.E.", T(
                "Could not change the default browser. Set it in System Settings → Default Applications."))

    def _downloads(self):
        w = QWidget()
        f = QFormLayout(w)
        self.dl_dir = QLineEdit(self.cfg["download_dir"])
        self.dl_dir.setPlaceholderText(str(self.app.download_dir()))
        browse = QPushButton(T("Choose…"))
        browse.clicked.connect(lambda: self.dl_dir.setText(
            QFileDialog.getExistingDirectory(self, T("Download folder")) or self.dl_dir.text()))
        row = QHBoxLayout()
        row.addWidget(self.dl_dir, 1)
        row.addWidget(browse)
        self.dl_ask = Switch(T("Always ask where to save files"))
        self.dl_ask.setChecked(self.cfg["ask_download_location"])
        _row(f, T("Download folder"), row, T("Where files are saved. Empty: your Downloads folder."))
        _row(f, "", self.dl_ask, T("A window asks where to save each file, and under which name."))
        return w

    def _apply_general(self):
        """General and Language: the language, the start, mail, the graphics card, home, tabs."""
        cfg = self.cfg
        cfg["language"] = self.language.currentData()
        cfg["accept_language"] = self.accept_lang.text().strip()          # empty: the system's languages
        cfg["startup"] = self.startup.currentData()
        cfg["mail_handler"] = self.mail.currentData()
        cfg["gpu_all"] = self.gpu_all.isChecked()
        cfg["gpu_nvidia_video"] = self.nvidia_video.isChecked()
        cfg["homepage"] = self.homepage.text().strip() or "ike:newtab"
        cfg["tabs_position"] = self.tabs_pos.currentData()

    def _apply_tabs_and_system(self):
        """Tabs, updates, spelling, translation, history, pages, permissions (blocked at once), containers."""
        cfg = self.cfg
        cfg["lazy_restore"] = self.lazy.isChecked()
        for key, c in self.di.items():
            cfg[key] = c.isChecked()
        cfg["tab_sleep_minutes"] = self.sleep.value()
        cfg["app_updates"] = self.upd.currentData()
        cfg["update_channel"] = self.channel.currentData()
        cfg["spellcheck"] = self.spellcheck.isChecked()
        cfg["translate_tier"] = self.translation_tier.currentData()
        cfg["history_keep_days"] = int(self.history_keep.currentData())
        cfg["autoplay_block"] = self.autoplay.isChecked()
        cfg["mouse_gestures"] = self.gestures.isChecked()
        cfg["smooth_scrolling"] = self.smooth.isChecked()
        cfg["battery_saver"] = self.battery_saver.isChecked()
        cfg["perm_block"] = [k for k, c in self.perm_block.items() if c.isChecked()]
        from .webview import enforce_blocks
        for prof in self.app.all_profiles():
            enforce_blocks(prof, cfg)         # the sites allowed before are blocked too (1.1.34)
        cfg["experimental_extensions"] = self.ext_on.isChecked()
        old = {c["name"]: c["color"] for c in cfg["containers"]}
        palette = ["#3daee9", "#f67400", "#27ae60", "#9b59b6", "#da4453", "#fdbc4b", "#1abc9c"]
        names = [n.strip() for n in self.containers.text().split(",") if n.strip()]
        cfg["containers"] = [{"name": n, "color": old.get(n, palette[i % len(palette)])}
                             for i, n in enumerate(dict.fromkeys(names))]
