"""Synchronization through an encrypted file (1.2.0, the owner's choice of 2026-12-06: bookmarks,
passwords, settings and history, by itself, in Settings → Privacy and data).

The user chooses a folder that their computers share (Nextcloud, Syncthing, a USB stick...) and a sync
password; syncdata.py says what the folder holds. Kept here, readable only by the user (STATE_NAME):
this computer's name in the folder (random), the sync key (never the password) and the last state
written. A round reads the data on the main thread (a few milliseconds), merges and writes in the
background, and applies the other computers' changes back on the main thread. Rounds: ten seconds
after the start, when another computer's file arrives, every ROUND_MINUTES, and a quick one (this
computer's file only) when I.K.E. closes.

Settings that belong to one computer (its graphics card, its folders, the counters and dates of its own
work) stay out (local_setting). The history stays out while "Clear history when I.K.E. is closed" is on,
so that clearing it here never clears it on the other computers.
"""

import base64
import json
import secrets
import time

from PyQt6.QtCore import QFileSystemWatcher, QObject, QThread, QTimer, pyqtSignal

from . import syncdata
from .i18n import T

STATE_NAME = "sync.json"
ROUND_MINUTES = 10
FIRST_ROUND_MS = 10000
SETTLE_MS = 3000             # another computer's file: read once it stopped changing
MIN_PASSWORD = 8
# the settings of this computer only (with every "last_", "gpu_" and "sync_" one and the markers of
# one-time changes such as "urlbar_width_117": local_setting)
LOCAL_SETTINGS = frozenset((
    "session", "restore_once", "welcome_done", "ext_pending", "enabled_extensions", "experimental_extensions",
    "chrome_major", "chrome_checked", "engine_advisory", "lists_version", "dark_env_migrated",
    "blocked_total", "blocked_month", "greeting_state", "bounce_used", "bounce_seeded", "autoclean_pending",
    "download_dir", "newtab_bg", "translate_tier", "battery_saver", "res_mem_limit", "res_cpu_limit",
    "start_maximized", "update_channel", "page_watches"))


def local_setting(key):
    return (key in LOCAL_SETTINGS or key.startswith(("last_", "gpu_", "sync_"))
            or key.rpartition("_")[2].isdigit())


def _state_path():
    from .config import DATA_DIR
    return DATA_DIR / STATE_NAME


def _valid(collection, value):
    """A bookmark ([title, folder]) or a page of the history ([title, last, visits]) as written."""
    if collection == "bookmarks":
        return isinstance(value, list) and len(value) == 2 and all(isinstance(v, str) for v in value)
    return (isinstance(value, list) and len(value) == 3 and isinstance(value[0], str)
            and all(isinstance(v, int) and not isinstance(v, bool) for v in value[1:]))


class _Round(QThread):
    """Merge with the other computers' files and write this computer's (syncdata.py)."""
    done = pyqtSignal(object)

    def __init__(self, parent, folder, local, values, passwords_key, quick=False):
        super().__init__(parent)
        self.args = folder, local, values, passwords_key, quick

    def run(self):
        try:
            self.done.emit(merge(*self.args))
        except (OSError, ValueError) as e:
            self.done.emit({"error": str(e)[:200]})


def merge(folder, local, values, passwords_key, quick=False, now=None):
    """One round (blocking): {"local": the state to keep, "state", "passwords", "unreadable",
    "other_master"}. quick: this computer's changes only, the other files not read."""
    now = time.time() if now is None else now
    key, device, state = base64.b64decode(local["key"]), local["device"], local.get("state") or {}
    if local.get("fresh"):          # just joined an existing sync file: its settings come first
        values = dict(values, settings=None)
    others, unreadable = ([], 0) if quick else syncdata.read_others(folder, key, device)
    merged = {}
    for name in syncdata.COLLECTIONS:
        mine = state.get(name) or {}
        if values.get(name) is not None:
            mine = syncdata.update(mine, values[name], now)
        merged[name] = syncdata.combine([mine] + [o.get(name) or {} for _n, o in others], now)
    sealed, passwords, other_master = local.get("passwords", ""), None, 0
    if passwords_key is not None and values.get("passwords") is not None:
        try:
            mine = syncdata.open_passwords(passwords_key, sealed)
        except ValueError:                      # sealed under a master password changed since
            mine = {}
        mine = syncdata.update(mine, values["passwords"], now)
        states, other_master = syncdata.merge_passwords(mine, [o.get("passwords") for _n, o in others],
                                                        passwords_key)
        passwords = syncdata.combine(states, now)
        sealed = syncdata.seal_passwords(passwords_key, passwords)
    syncdata.write_mine(folder, key, device, dict(merged, v=1, written=int(now), passwords=sealed))
    kept = dict(local, state=merged, passwords=sealed, synced=int(now), fresh=False)
    return {"local": kept, "state": merged, "passwords": passwords, "unreadable": unreadable,
            "other_master": other_master}


class Sync(QObject):
    """One for the application (app.sync)."""

    def __init__(self, app):
        super().__init__(app.qapp)
        self.app = app
        self.local = self._load()
        self.status = ""                       # the last round's problem, shown in Settings
        self._passwords_key = None
        self._round = None
        self._again = False
        self._seen = {}
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.run)
        self._settle = QTimer(self)
        self._settle.setSingleShot(True)
        self._settle.timeout.connect(self.run)
        self._watcher = None
        if self.active():
            self._watch()
            QTimer.singleShot(FIRST_ROUND_MS, self.run)

    # -- on and off -----------------------------------------------------------------------------------
    def folder(self):
        from pathlib import Path
        return Path(self.app.config.get("sync_folder") or "")

    def active(self):
        return bool(self.app.config.get("sync_folder")) and bool(self.local.get("key"))

    def _load(self):
        try:
            local = json.loads(_state_path().read_text("utf-8"))
        except (OSError, ValueError):
            return {}
        return local if isinstance(local, dict) else {}

    def _keep(self, local):
        from .passwords import write_private
        self.local = local
        path = _state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        write_private(path, json.dumps(local))

    def join(self, folder, password):
        """Use folder with password: the group's password if the folder has one, else a new group.
        Returns "" or the reason it cannot."""
        group = syncdata.read_group(folder)
        made = group is None
        if made:
            if (folder / syncdata.GROUP_FILE).exists():
                return T("The folder could not be used: %s") % syncdata.GROUP_FILE
            group, key = syncdata.new_group(password)
            try:
                (folder / syncdata.GROUP_FILE).write_text(json.dumps(group), "utf-8")
            except OSError as e:
                return T("The folder could not be used: %s") % e.strerror
        else:
            key = syncdata.open_group(group, password)
            if key is None:
                return T("Wrong password for this sync file.")
        if self.active():
            self.leave()                        # another folder: this computer leaves the one before
        self._keep({"device": secrets.token_bytes(8).hex(), "key": base64.b64encode(key).decode(), "state": {},
                    "fresh": not made})
        self.app.config["sync_folder"] = str(folder)
        self.app.config.save()
        self._passwords_key = None
        self._watch()
        self.run()
        return ""

    def leave(self):
        """Stop: this computer's file leaves the folder (the others keep everything), the key is forgotten."""
        folder, device = self.folder(), self.local.get("device")
        if device and folder.name:
            (folder / (syncdata.DEVICE_FILE % device)).unlink(missing_ok=True)
        _state_path().unlink(missing_ok=True)
        self.local, self._passwords_key, self.status = {}, None, ""
        self.app.config["sync_folder"] = ""
        self.app.config.save()
        self._timer.stop()
        if self._watcher is not None:
            self._watcher.deleteLater()
            self._watcher = None

    def _watch(self):
        if self._watcher is None:
            self._watcher = QFileSystemWatcher(self)
            self._watcher.directoryChanged.connect(self._folder_changed)
        self._watcher.addPath(str(self.folder()))
        self._seen = self._others()
        self._timer.start(ROUND_MINUTES * 60 * 1000)

    def _others(self):
        """{name: time of change} of the other computers' files."""
        mine = syncdata.DEVICE_FILE % self.local.get("device")
        try:
            return {p.name: p.stat().st_mtime for p in self.folder().glob(syncdata.DEVICE_FILE % "*")
                    if p.name != mine}
        except OSError:
            return {}

    def _folder_changed(self, _path):
        seen = self._others()
        if seen != self._seen:                  # another computer wrote (this one's own file does not count)
            self._seen = seen
            self._settle.start(SETTLE_MS)

    def vault_opened(self, master):
        """The vault was opened: its master password seals the passwords in the sync files."""
        group = syncdata.read_group(self.folder()) if self.active() else None
        if group is not None and "passwords_salt" in group:
            self._passwords_key = syncdata.passwords_key(group, master)
            self.run()

    # -- a round --------------------------------------------------------------------------------------
    def values(self):
        """What this computer has now, by collection (None: not synchronized from here this time)."""
        cfg, vault = self.app.config, self.app.passwords.vault
        out = self.app.storage.sync_values()
        if cfg["clear_on_exit"]:
            out["history"] = None
        out["settings"] = {k: v for k, v in cfg.data.items() if not local_setting(k)}
        out["passwords"] = None
        if not vault.unlocked:
            self._passwords_key = None          # a locked vault's key is not kept, nor this one
        elif self._passwords_key is not None:
            out["passwords"] = {"%s\n%s" % (e["origin"], e["username"]): [e["password"], e.get("changed", 0)]
                                for e in vault.entries}
        return out

    def run(self, quick=False):
        if not self.active():
            return
        if self._round is not None:
            self._again = True
            return
        folder = self.folder()
        if not folder.is_dir():
            self.status = T("The folder cannot be reached: %s") % folder
            return
        values = self.values()
        if quick:
            self._done(merge(folder, self.local, values, self._passwords_key, quick=True))
            return
        from . import background
        self._round = _Round(self, folder, self.local, values, self._passwords_key)
        self._round.done.connect(self._done)
        background.start(self._round)

    def _done(self, result):
        self._round = None
        if "error" in result:
            self.status = T("The folder could not be used: %s") % result["error"]
        elif self.active():
            self._keep(result["local"])
            self._apply(result)
        if self._again:
            self._again = False
            QTimer.singleShot(0, self.run)

    def _apply(self, result):
        """The other computers' changes into this computer's data."""
        values = self.values()
        state, app = result["state"], self.app
        changes = {}
        for name in ("bookmarks", "history"):
            if values[name] is not None:
                put, gone = syncdata.to_apply(state[name], values[name])
                changes[name] = ({k: v for k, v in put.items() if _valid(name, v)}, gone)
        if any(put or gone for put, gone in changes.values()):
            app.storage.apply_sync(**changes)
            app.refresh_windows()
        self._apply_settings(state["settings"], values["settings"])
        self._apply_passwords(result["passwords"], values["passwords"])
        problems = []
        if result["unreadable"]:
            problems.append(T("%d files of other computers could not be read.") % result["unreadable"])
        if result["other_master"]:
            problems.append(T("Another computer's vault has a different master password: its "
                              "passwords are not synchronized."))
        self.status = " ".join(problems)

    def _apply_settings(self, state, values):
        from .config import sound_settings
        put, _gone = syncdata.to_apply(state, values)
        put = sound_settings({k: v for k, v in put.items() if k in self.app.config.data and not local_setting(k)})
        if put:
            self.app.config.data.update(put)
            self.app.config.save()
            self.app.settings_changed()

    def _apply_passwords(self, state, values):
        vault = self.app.passwords.vault
        if state is None or values is None or not vault.unlocked:
            return
        put, gone = syncdata.to_apply(state, values)
        if not put and not gone:
            return
        entries = {"%s\n%s" % (e["origin"], e["username"]): e for e in vault.entries}
        for key in gone:
            entries.pop(key, None)
        for key, value in put.items():
            origin, _sep, username = key.partition("\n")
            if isinstance(value, list) and len(value) == 2 and isinstance(value[0], str):
                entries[key] = {"origin": origin, "username": username, "password": value[0],
                                "changed": value[1] if isinstance(value[1], int) else 0}
        vault.entries = list(entries.values())
        vault.save()

    def closing(self):
        """I.K.E. closes: this computer's changes into its own file, without reading the others."""
        if self.active() and self._round is None:
            try:
                self.run(quick=True)
            except (OSError, ValueError):
                pass

    # -- Settings → Privacy and data ------------------------------------------------------------------
    def describe(self):
        if not self.active():
            return T("Off")
        text = T("On: %s") % self.folder()
        if self.local.get("synced"):
            text += " · " + T("Last synchronized: %s") % time.strftime("%H:%M", time.localtime(self.local["synced"]))
        if self._passwords_key is None:
            text += "\n" + T("Passwords are synchronized while the password vault is open.")
        return text + ("\n" + self.status if self.status else "")

    def choose(self, parent):
        """"Choose a folder…": the folder, then the password (twice for a new sync file)."""
        from pathlib import Path

        from PyQt6.QtWidgets import QFileDialog, QInputDialog, QLineEdit, QMessageBox
        folder = QFileDialog.getExistingDirectory(parent, T("Synchronization"), str(Path.home()))
        if not folder:
            return
        folder = Path(folder)
        new = syncdata.read_group(folder) is None
        ask = T("Choose a password for the sync file. Use the same one on your other computers: it "
                "cannot be recovered.") if new else T("Password of the sync file in this folder:")
        pw, ok = QInputDialog.getText(parent, T("Synchronization"), ask, QLineEdit.EchoMode.Password)
        if not ok:
            return
        if new:
            if len(pw) < MIN_PASSWORD:
                QMessageBox.warning(parent, "I.K.E.", T("The password must have at least 8 characters."))
                return
            again, ok = QInputDialog.getText(parent, T("Synchronization"), T("Repeat the password:"),
                                             QLineEdit.EchoMode.Password)
            if not ok or again != pw:
                if ok:
                    QMessageBox.warning(parent, "I.K.E.", T("The passwords do not match."))
                return
        why = self.join(folder, pw)
        if why:
            QMessageBox.warning(parent, "I.K.E.", why)
