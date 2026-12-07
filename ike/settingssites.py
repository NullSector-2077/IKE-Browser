"""The Settings page Web pages: the default zoom, sound and video, and Widevine for DRM video, installed and
removed through the system's package manager (a part of SettingsDialog, settingsdialog.py)."""

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .dialogs import _row, _wrapping
from .i18n import T
from .uistyle import Switch


class SettingsSites:
    """The page Web pages of SettingsDialog."""

    def _sites(self):
        """Web pages (1.1.30, from Appearance and System): how pages are shown and played (1.1.48:
        with the floating video, the pages watched and the sites' resources; dark mode with the
        extensions)."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.zoom = QDoubleSpinBox()
        self.zoom.setRange(0.5, 3.0)
        self.zoom.setSingleStep(0.1)
        self.zoom.setValue(self.cfg["default_zoom"])
        box, g = self._group(T("Web pages"))
        _row(g, T("Default zoom"), self.zoom,
             T("The size of the pages you have not zoomed yourself. 1.0 is the normal size."))
        self._ext_row(g, "watcher")
        self._ext_row(g, "resources")
        lay.addWidget(box)
        box, g = self._group(T("Sound and video"))
        self.autoplay = Switch(T("Do not let videos and sounds start by themselves (single sites: the lock "
                                    "in the address bar)"))
        self.autoplay.setChecked(bool(self.cfg["autoplay_block"]))
        _row(g, "", _wrapping(self.autoplay), T("Pages stay quiet until you press play."))
        self._ext_row(g, "pip")
        lay.addWidget(box)
        lay.addWidget(self._drm_box())
        lay.addStretch(1)
        return w

    def _drm_box(self):
        dbox = QGroupBox(T("DRM video (Widevine)"))
        dl = QVBoxLayout(dbox)
        self.drm_label = QLabel()
        self.drm_label.setWordWrap(True)
        dl.addWidget(self.drm_label)
        drow = QHBoxLayout()
        self.drm_install = QPushButton(T("Install with the package manager…"))
        self.drm_install.clicked.connect(self._drm_install)
        self.drm_remove = QPushButton(T("Remove the old copy"))
        self.drm_remove.clicked.connect(self._drm_remove)
        for b_ in (self.drm_install, self.drm_remove):
            drow.addWidget(b_)
        drow.addStretch(1)
        dl.addLayout(drow)
        self._drm_refresh()
        return dbox

    # --- DRM (1.1.49: installed and updated by the system's package manager, see drm.py) ---------
    def _drm_refresh(self):
        import os

        from . import drm
        st = drm.status()
        if st["source"] == "system":
            text = T("Widevine %s from a system package is in use; the package manager keeps it up to date.") \
                % (st["version"] or "?")
            if st["old"]:
                text += " " + T("The copy an earlier I.K.E. downloaded is no longer used: you can remove it.")
        elif st["source"] == "ike":
            text = T("Widevine %s, downloaded by an earlier I.K.E. into its own folder, is in use. I.K.E. no "
                     "longer downloads or updates it: install the system package, which the package manager "
                     "keeps up to date.") % (st["version"] or "?")
        else:
            text = T("Widevine is not installed: Netflix, Prime Video and similar services will not play. "
                     "It can be installed as a system package, separate from I.K.E.")
        if st["path"] and os.environ.get("IKE_WIDEVINE") != st["path"]:
            text += " " + T("Restart I.K.E. to use it.")
        self.drm_label.setText(text)
        self.drm_install.setEnabled(st["source"] != "system")
        self.drm_remove.setEnabled(st["old"])
        return st

    def _drm_consent(self, helper):
        """The notice before anything is installed: only an explicit yes goes on."""
        box = self._drm_notice(helper)
        box.exec()
        return box.clickedButton() is box.yes

    def _drm_notice(self, helper):
        """What Widevine is and how it is installed (helper: an AUR helper does it, else by hand); Cancel is
        the default."""
        from . import drm
        box = QMessageBox(QMessageBox.Icon.Information, T("DRM video (Widevine)"),
                          T("Widevine is a proprietary component of Google, separate from I.K.E. and subject "
                            "to its own licence terms. I.K.E. does not ship it and does not download it: the "
                            "system package %s fetches it from Google, and your package manager installs it "
                            "and keeps it up to date.") % drm.PACKAGE, parent=self)
        notes = [T("The licence text Google ships with the module says that it may not be used, modified, "
                   "sold or distributed without a separate licence agreement with Google. I.K.E. cannot tell "
                   "you whether your use is allowed: install it only if you accept Google's terms.")]
        if helper:
            notes.append(T("%s comes from the AUR, which Arch Linux does not check: read its build file "
                           "(PKGBUILD) when the AUR helper shows it.") % drm.PACKAGE)
            notes.append(T("A terminal opens and asks for your password there; I.K.E. itself never runs "
                           "as administrator."))
        box.setInformativeText("\n\n".join(notes))
        box.yes = box.addButton(T("I accept, continue"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(box.addButton(QMessageBox.StandardButton.Cancel))
        return box

    def _drm_install(self):
        from . import drm
        argv = drm.install_command()
        if not self._drm_consent(bool(argv)):
            return
        if not (argv and drm.run_in_terminal(argv, T("Press Enter to close this window."))):
            self._drm_manual()
            return
        self.drm_label.setText(T("Installing Widevine in the terminal… I.K.E. finds it by itself when it is done."))
        self._drm_wait = QTimer(self)
        self._drm_wait.timeout.connect(self._drm_check)
        self._drm_wait.start(2000)

    def _drm_check(self):
        """While the terminal installs it: the package found, I.K.E. offers to restart to use it."""
        from . import drm
        if drm.status()["source"] != "system":
            return
        self._drm_wait.stop()
        st = self._drm_refresh()
        if QMessageBox.question(
                self, T("DRM video (Widevine)"),
                T("Widevine %s is installed. I.K.E. has to restart to use it; your tabs will be "
                  "reopened. Restart now?") % (st["version"] or "?")) == QMessageBox.StandardButton.Yes:
            self.app.restart()

    def _drm_manual(self):
        from . import drm
        box = QMessageBox(QMessageBox.Icon.Information, T("DRM video (Widevine)"),
                          T("I.K.E. cannot install Widevine on this system by itself. To build the AUR "
                            "package %s by hand, run in a terminal:") % drm.PACKAGE, parent=self)
        box.setInformativeText(drm.manual_steps() + "\n\n" + T(
            "On another distribution, install its own Widevine package. I.K.E. finds it by itself "
            "the next time it starts."))
        box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.exec()

    def _drm_remove(self):
        from . import drm
        st = drm.status()
        text = T("Delete the copy of Widevine that an earlier I.K.E. downloaded into %s?") % drm.OWN_DIR
        if st["source"] == "ike":
            text += " " + T("Netflix and similar services will not play until the system package is installed.")
        if QMessageBox.question(self, T("DRM video (Widevine)"), text,
                                defaultButton=QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            drm.remove_old_copy()
        self._drm_refresh()
