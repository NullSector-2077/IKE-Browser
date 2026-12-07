"""The Settings entry Protection and its five tabs: the level, ads and trackers with their filter lists, privacy
and data with synchronization, passwords, site permissions, and their saving (a part of SettingsDialog,
settingsdialog.py)."""

import time

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import DEFAULT_LISTS, DOH_PROVIDERS, LEVEL_NAMES, LEVELS, PERMISSION_KINDS
from .dialogs import Note, _info_row, _row, _with_hint, _WrapLabel, _wrapping
from .i18n import T
from .uistyle import Switch, SwitchDelegate


class SettingsProtection:
    """The entry Protection of SettingsDialog and its five tabs."""

    def _level(self):
        """Protection → Level: the protection level, the connections and the warnings."""
        w = QWidget()
        lay = QVBoxLayout(w)
        f = QFormLayout()
        self.level = QComboBox()
        for lv in LEVELS:
            self.level.addItem(T(LEVEL_NAMES[lv]), lv)
        self.level.setCurrentIndex(LEVELS.index(self.cfg["shield_level"]))
        _row(f, T("Default protection level"), self.level, T(
            "Off: nothing is blocked. Compatibility: ads, trackers and tracking links only. "
            "Balanced: also cross-site cookies and per-site noise on canvas, WebGL and audio. "
            "Kontrol: also generic hardware, screen, font and Client Hints values, no WebGPU. "
            "Maximum: also English as the only language. The shield in the "
            "toolbar changes the level for a single site."))
        lay.addLayout(f)
        self.checks = {}
        box, g = self._group(T("Connections and tracking"))
        for key, label, hint in (
            ("https_only", T("Upgrade connections to HTTPS when possible"),
             T("Pages open with a secure connection whenever the site offers one.")),
            ("block_third_party_cookies", T("Block cross-site (third-party) cookies"),
             T("Other sites inside a page cannot follow you from site to site with cookies.")),
            ("strip_tracking_params", T("Remove tracking parameters from links (utm_, fbclid, gclid…)"),
             T("Links lose the parts that only serve to follow you.")),
            ("trim_referrer", T("Send only the site origin as referrer to other sites"),
             T("Other sites learn which site you came from, not which page.")),
            ("send_gpc", T("Send the “Global Privacy Control” signal"),
             T("Asks sites not to sell or share your data. In some countries they must obey it.")),
            ("webrtc_hide_ip", T("Hide local IP addresses from WebRTC"),
             T("Video calls still work; sites do not see your address in the home network.")),
            ("bounce_protect", T("Clear the data of sites that only redirect you (bounce tracking)"),
             T("A site you only pass through, without using it, loses its cookies and stored data "
               "a moment later. Sites you used, have open or bookmarked are never touched.")),
        ):
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.checks[key] = c
            _row(g, "", _wrapping(c), hint)
        lay.addWidget(box)
        box, g = self._group(T("Warnings and repairs"))
        for key, label, hint in (
            ("lookalike_warn", T("Warn about sites that imitate well-known ones"),
             T("A warning when an address imitates a known site, for example paypa1.com.")),
            ("repair_button", T("Show “Repair this site” in the shield"),
             T("It finds the protection that breaks a page and turns off only that one, only there.")),
        ):
            c = Switch(label)
            c.setChecked(bool(self.cfg[key]))
            self.checks[key] = c
            _row(g, "", _wrapping(c), hint)
        self.login_compat = Switch(T(
            "Make sign-in with Google, Microsoft and Apple accounts work (lighter protection on "
            "their sign-in pages only)"))
        self.login_compat.setChecked(bool(self.cfg["login_compat"]))
        _row(g, "", _wrapping(self.login_compat), T("Everywhere else the protection stays as it is."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _blocker(self):
        """Ads and trackers (1.1.30, from Protection): the blocker, its lists
        and the user's own rules."""
        w = QWidget()
        lay = QVBoxLayout(w)
        fbox = QGroupBox(T("Ad and tracker blocker"))
        fl = QVBoxLayout(fbox)
        self.comp = {}
        c = Switch(T("Ad and tracker blocker — uses the uBlock Origin and EasyList filter lists"))
        c.setChecked(bool(self.cfg["comp_adblock"]))
        self.comp["comp_adblock"] = c
        fl.addWidget(_with_hint(_wrapping(c), T("Turn it off only to see whether it is what breaks a page.")))
        videos = QFormLayout()                    # (1.1.48: from I.K.E. extensions)
        self._ext_row(videos, "videoads")
        fl.addLayout(videos)
        if not self.app.blocker.native:
            warn = QLabel(T("The I.K.E. AdBlock engine could not be loaded: only basic domain blocking is active."))
            warn.setStyleSheet("color:#c0392b")
            warn.setWordWrap(True)
            fl.addWidget(warn)
        fl.addWidget(QLabel(T("Filter lists")))
        self.lists = QListWidget()
        self.lists.setItemDelegate(SwitchDelegate(self.lists))       # a switch in place of the tick (1.1.21)
        self.lists.setMinimumHeight(120)
        for entry in self.cfg["filter_lists"]:
            self._add_list_item(entry)
        fl.addWidget(self.lists)
        row = QHBoxLayout()
        add = QPushButton(T("Add list from URL…"))
        rem = QPushButton(T("Remove selected"))
        reset = QPushButton(T("Restore defaults"))
        add.clicked.connect(self._add_list)
        rem.clicked.connect(lambda: self.lists.takeItem(self.lists.currentRow()))
        reset.clicked.connect(self._reset_lists)
        for b in (add, rem):
            row.addWidget(b)
        row.addStretch(1)
        fl.addLayout(row)
        again = QHBoxLayout()                 # its own line: the three side by side are too wide in Armenian
        again.addWidget(reset)                # within Protection's tab (1.1.48)
        again.addStretch(1)
        fl.addLayout(again)
        fl.addLayout(self._lists_update())
        fl.addLayout(_info_row(QLabel(T("Your own filters (uBlock Origin / Adblock Plus syntax)")),
                               T("One rule per line. Your own rules are added to those of the lists.")))
        self.custom = QPlainTextEdit(self.cfg["custom_filters"])
        self.custom.setMaximumHeight(70)
        fl.addWidget(self.custom)
        lay.addWidget(fbox)
        lay.addStretch(1)
        return w

    def _lists_update(self):
        """When the filter lists are updated, under the lists themselves (1.1.45, the owner: each
        thing in one place; it was a box of the Updates page)."""
        col = QVBoxLayout()
        self.auto_update = Switch(T("Update the lists automatically every day"))
        self.auto_update.setChecked(self.cfg["auto_update"])
        col.addWidget(_with_hint(self.auto_update, T(
            "The rules of the blocker change every day. Your user scripts are checked for new "
            "versions at the same time.")))
        upd = QPushButton(T("Update now"))
        upd.setIcon(QIcon.fromTheme("view-refresh"))
        upd.clicked.connect(lambda: (self.apply(), self.app.update_now()))
        last = self.cfg["last_lists_update"]
        row = QHBoxLayout()
        row.addWidget(upd)
        row.addWidget(Note(T("Last update: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never"))), 1)
        col.addLayout(row)
        return col

    def _privacy(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        f2 = QFormLayout()
        self.doh = QComboBox()
        self.doh.setEditable(True)
        self.doh.addItem(T("Off (system DNS)"), "off")
        for name in DOH_PROVIDERS:
            self.doh.addItem(name, name)
        cur = self.cfg["doh"]
        idx = self.doh.findData(cur)
        if idx >= 0:
            self.doh.setCurrentIndex(idx)
        else:
            self.doh.setEditText(cur)
        _row(f2, T("Encrypted DNS"), self.doh,
             T("Encrypted DNS (DNS over HTTPS). Pick a provider or type a custom URL."))
        lay.addLayout(f2)
        box, g = self._group(T("Containers"))
        self._ext_row(g, "containers")
        self.containers = QLineEdit(", ".join(c["name"] for c in self.cfg["containers"]))
        _row(g, T("Containers (comma separated)"), self.containers,
             T("Each container keeps its own cookies and logins"))
        lay.addWidget(box)
        box, g = self._group(T("Browsing data"))
        c = Switch(T("Clear cookies, cache and history when I.K.E. is closed"))
        c.setChecked(bool(self.cfg["clear_on_exit"]))
        self.checks["clear_on_exit"] = c
        _row(g, "", _wrapping(c), T("Bookmarks, passwords and settings are kept."))
        self.history_keep = QComboBox()
        names = {0: T("Always"), 30: T("1 month"), 91: T("3 months"), 182: T("6 months"),
                 365: T("1 year"), 730: T("2 years")}
        for days in self.app.HISTORY_KEEP:
            self.history_keep.addItem(names[days], days)
        self.history_keep.setCurrentIndex(max(0, self.history_keep.findData(self.app.history_keep_days())))
        _row(g, T("Keep the history"), self.history_keep,
             T("The pages visited and the downloads list older than this are deleted by "
               "themselves. Bookmarks, passwords, cookies and settings are kept."))
        clear = QPushButton(T("Clear browsing data…"))
        clear.clicked.connect(self.app.show_clear_data)
        crow = QHBoxLayout()
        crow.addWidget(clear)
        crow.addStretch(1)
        _row(g, "", crow, T("Choose what to delete now: history, cookies, cache, permissions."))
        lay.addWidget(box)
        lay.addWidget(self._sync_box())
        lay.addStretch(1)
        return w

    def _sync_box(self):
        """Synchronization through an encrypted file (sync.py, 1.2.0): the folder and the state; the
        buttons act at once, as "Clear browsing data…" does."""
        box, g = self._group(T("Synchronization"))
        sync = self.app.sync
        state = QLabel()
        state.setWordWrap(True)
        choose, stop = QPushButton(T("Choose a folder…")), QPushButton(T("Stop synchronizing"))

        def show():
            state.setText(sync.describe())
            stop.setVisible(sync.active())
        choose.clicked.connect(lambda: (sync.choose(self), show()))
        stop.clicked.connect(lambda: (sync.leave(), show()))
        row = QHBoxLayout()
        row.addWidget(choose)
        row.addWidget(stop)
        row.addStretch(1)
        show()
        _row(g, "", state, T("Keeps bookmarks, passwords, settings and history the same on your computers, "
                             "through one encrypted file in a folder they share (Nextcloud, Syncthing, a "
                             "USB stick…)."))
        _row(g, "", row)
        return box

    def _permissions(self):
        """Site permissions (1.1.30, from Privacy): what sites may use."""
        w = QWidget()
        lay = QVBoxLayout(w)
        box, g = self._group(T("Permissions"))
        prow = QHBoxLayout()
        self.perm_block = {}
        labels = {"camera": T("Camera"), "microphone": T("Microphone"), "location": T("Location"),
                  "notifications": T("Notifications"), "clipboard": T("Clipboard"),
                  "screen": T("Screen"), "fonts": T("Local fonts")}
        from PyQt6.QtWidgets import QGridLayout
        grid = QGridLayout()
        for i, kind in enumerate(PERMISSION_KINDS):
            c = Switch(labels[kind])
            c.setChecked(kind in self.cfg["perm_block"])
            self.perm_block[kind] = c
            grid.addWidget(_wrapping(c), i // 4, i % 4)
        prow.addLayout(grid)
        prow.addStretch(1)
        # 1.1.24: the name over the switches, which take the whole width of the box
        # (beside the names of the page's other options, set on one line, the
        # four columns were too narrow for "Microphone" in Tamil)
        g.addRow(QLabel(T("Always refuse:")))
        g.addRow(_with_hint(prow, T("Sites never get these, and you are not asked."), g.fieldGrowthPolicy()))
        c = Switch(T("Ask quietly in the address bar"))
        c.setChecked(bool(self.cfg["quiet_permissions"]))
        self.checks["quiet_permissions"] = c
        _row(g, "", _wrapping(c), T("Notifications, location, camera and microphone: a small sign in "
                                    "the address bar instead of a window. Notifications asked for "
                                    "without a click on the page are refused."))
        sites = QPushButton(T("Reset per-site exceptions (%d)") % (
            len(self.cfg["site_levels"]) + len(self.cfg["site_noscript"])))
        sites.clicked.connect(lambda: (self.cfg["site_levels"].clear(),
                                       self.cfg["site_noscript"].clear(),
                                       sites.setText(T("Reset per-site exceptions (%d)") % 0)))
        perms = QPushButton(T("Site permissions…"))
        perms.clicked.connect(self.app.show_permissions)
        row = QHBoxLayout()
        row.addWidget(sites)
        row.addWidget(perms)
        row.addStretch(1)
        _row(g, "", row, T("Forget the protection levels and blocked scripts chosen for single sites, "
                           "or see what each site may use."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _passwords(self):
        """Passwords (1.1.45, the owner: "tutte le voci relative alla password ... nella sua parte di
        impostazioni"): the password manager's switch (it was a card of I.K.E. extensions), the way
        to its window and to the generator, and every option of it (they were in that window)."""
        from .passwords import GeneratorDialog
        from .vaultlock import CHOICES, minutes_of
        w = QWidget()
        lay = QVBoxLayout(w)
        f = QFormLayout()
        self._ext_row(f, "passwords")
        row = QHBoxLayout()
        for label, slot in ((T("Passwords…"), self.app.show_passwords),
                            (T("Generator…"), lambda: GeneratorDialog(self).exec())):
            button = QPushButton(label)
            button.clicked.connect(slot)
            row.addWidget(button)
        row.addStretch(1)
        _row(f, "", row, T("Saved logins, password generator, import and export"))
        self._check(f, "passwords_offer_save", T("Offer to save passwords when I sign in"))
        lay.addLayout(f)
        box, g = self._group(T("Protection"))
        self._check(g, "pw_breach_check", T("Check passwords against known data breaches (Have I Been Pwned)"),
                    T("When a password is saved or filled in, only the first 5 characters of its "
                      "SHA-1 fingerprint are sent to api.pwnedpasswords.com; the password never "
                      "leaves this computer. Off by default."))
        self.lock_after = QComboBox()
        for m in CHOICES:
            self.lock_after.addItem(T("Never") if not m else T("%d minutes") % m, m)
        self.lock_after.setCurrentIndex(CHOICES.index(minutes_of(self.cfg)))
        # its long name beside it (as a form's label it narrowed every row), wrapping where a language
        # makes it longer than the page (Tamil, on GitHub's Arch run)
        name = _WrapLabel(T("Lock the vault when I.K.E. is not used for"))
        name.setWordWrap(True)
        name.setBuddy(self.lock_after)
        row = QWidget()                  # a widget: the form gives a layout no taller row for a wrapped text
        after = QHBoxLayout(row)
        after.setContentsMargins(0, 0, 0, 0)
        after.addWidget(name)
        after.addWidget(self.lock_after, 0, Qt.AlignmentFlag.AlignTop)
        after.addStretch(1)
        _row(g, "", row)
        self._check(g, "pw_lock_screen", T("Lock the vault when the screen is locked or the computer sleeps"),
                    T("The vault is encrypted with AES-256; the key comes from your "
                      "master password (scrypt). Without it the data cannot be read."))
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _check(self, form, key, text, hint=None):
        """A switch of a setting that is on or off, in a row of form; saved with the others (apply)."""
        c = Switch(text)
        c.setChecked(bool(self.cfg[key]))
        self.checks[key] = c
        _row(form, "", _wrapping(c), hint)

    def _add_list_item(self, entry):
        it = QListWidgetItem("%s  —  %s" % (entry["name"], entry["url"]))
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked if entry.get("enabled", True)
                         else Qt.CheckState.Unchecked)
        it.setData(Qt.ItemDataRole.UserRole, dict(entry))
        self.lists.addItem(it)

    def _add_list(self):
        url, ok = QInputDialog.getText(self, T("Add list"), T("URL of the filter list:"))
        url = url.strip()
        if ok and url.startswith(("http://", "https://")):
            name = url.rsplit("/", 1)[-1] or url
            self._add_list_item({"name": name, "url": url, "group": "ads", "enabled": True})

    def _reset_lists(self):
        self.lists.clear()
        for entry in DEFAULT_LISTS:
            self._add_list_item(entry)

    def _apply_protection(self):
        """Protection: the level, its switches, passwords, DNS, the filter lists."""
        cfg = self.cfg
        cfg["shield_level"] = self.level.currentData()
        for key, c in {**self.checks, **self.comp}.items():
            cfg[key] = c.isChecked()
        cfg["pw_lock_minutes"] = int(self.lock_after.currentData())
        idx = self.doh.findText(self.doh.currentText())
        cfg["doh"] = self.doh.itemData(idx) if idx >= 0 else self.doh.currentText().strip()
        lists = []
        for i in range(self.lists.count()):
            it = self.lists.item(i)
            entry = it.data(Qt.ItemDataRole.UserRole)
            entry["enabled"] = it.checkState() == Qt.CheckState.Checked
            lists.append(entry)
        cfg["filter_lists"] = lists
        cfg["custom_filters"] = self.custom.toPlainText()
        cfg["auto_update"] = self.auto_update.isChecked()
        cfg["login_compat"] = self.login_compat.isChecked()
