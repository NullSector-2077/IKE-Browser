"""Verifying and releasing browser downloads without waiting on the Qt event loop."""

import shutil
import threading
from collections import deque
from pathlib import Path

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest as DR
from PyQt6.QtWidgets import QApplication, QFileDialog

from . import downloadfiles, downloadverify
from .i18n import T

MAX_PENDING = 32


class DownloadWorker(QObject):
    """One worker for outstanding jobs. It exits when the queue is empty."""

    ready = pyqtSignal(object, object)

    def __init__(self, parent):
        super().__init__(parent)
        self.ready.connect(self._deliver, Qt.ConnectionType.QueuedConnection)
        self.lock = threading.Lock()
        self.jobs = deque()
        self.running = False
        self.closed = False

    def submit(self, job, done):
        with self.lock:
            if self.closed or len(self.jobs) >= MAX_PENDING:
                return False
            self.jobs.append((job, done))
            if not self.running:
                self.running = True
                threading.Thread(target=self._work, daemon=True).start()
        return True

    def _work(self):
        while True:
            with self.lock:
                if not self.jobs:
                    self.running = False
                    return
                job, done = self.jobs.popleft()
            try:
                result = job()
            except Exception as exc:      # a failed parser or filesystem operation must always reach the UI
                result = exc
            try:
                self.ready.emit(done, result)
            except RuntimeError:            # Qt already closed the application
                return

    def _deliver(self, callback, result):
        if not self.closed:
            callback(result)

    def close(self):
        with self.lock:
            self.closed = True
            self.jobs.clear()


class Transfer:
    """The browser's state after Qt completes, including its private staging directory."""

    def __init__(self, name, mime, private):
        self.name = name
        if not self.name or self.name in (".", ".."):
            self.name = T("File")
        self.mime = mime
        self.private = private
        self.target = None
        self.directory = None
        self.final = None
        self.entry = None
        self.dialog = None
        self.state = ""
        self.note = ""
        self.findings = ()
        self.stamp = None
        self.expected = ""
        self.integrity = ""
        self.cancelled = threading.Event()

    @property
    def source(self):
        return self.directory / "payload"


def analyse_file(source_path, names, mime, expected, cancelled):
    with downloadfiles.read_file(source_path, protect=True) as source:
        stamp = downloadfiles.file_stamp(source.fileno())
        findings = downloadverify.check_content(source, names, mime)
        checksum = downloadverify.check_hash(source, stamp[2], expected, cancelled) if expected else ""
        downloadfiles.require_stamp(source.fileno(), stamp)
    return findings, checksum, stamp


def hash_file(path, expected):
    with downloadfiles.read_file(path) as source:
        stamp = downloadfiles.file_stamp(source.fileno())
        reason = downloadverify.check_hash(source, stamp[2], expected, lambda: False)
        downloadfiles.require_stamp(source.fileno(), stamp)
        return reason


class DownloadFlow(QObject):
    def __init__(self, app, root):
        super().__init__(app)
        self.app = app
        self.storage = downloadfiles.DownloadStorage(root)
        self.worker = DownloadWorker(self)
        self.pending = {}
        self.reviewing = None
        self.closed = False

    def begin(self, item, folder, ask, known):
        transfer = item._ike_transfer = Transfer(self.app.download_path(item).name, item.mimeType(), item._ike_private)
        if not ask:
            transfer.target = folder / transfer.name
        try:
            if len(self.pending) >= MAX_PENDING:
                raise OSError(T("Too many downloads are waiting for verification."))
            transfer.directory = self.storage.allocate()
        except OSError as exc:
            transfer.state, transfer.note = "failed", error_text(exc)
            self.app.download_log.add_live(item, transfer.private)
            item.cancel()
            return
        self.pending[item] = transfer
        self.app._set_download_path(item, transfer.source)
        transfer.entry = self.app._track_download(item, known=known)
        item.isFinishedChanged.connect(lambda: self.received(item))
        item.destroyed.connect(lambda: self._destroyed(item))
        if ask:
            self._ask_location(item, transfer, folder)
        item.accept()
        self.app._download_tick()

    def _ask_location(self, item, transfer, folder):
        dlg = QFileDialog(self._window(transfer.private), T("Save file"), str(folder))
        dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dlg.setFileMode(QFileDialog.FileMode.AnyFile)
        dlg.setOption(QFileDialog.Option.DontConfirmOverwrite)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dlg.selectFile(transfer.name)
        dlg.fileSelected.connect(lambda path: self._choose_target(item, transfer, path))
        dlg.rejected.connect(lambda: self.cancel(item))
        dlg.destroyed.connect(lambda: self._location_gone(item, transfer, dlg))
        transfer.dialog = dlg
        dlg.open()

    def _location_gone(self, item, transfer, dialog):
        if transfer.dialog is dialog:
            transfer.dialog = None
            self.cancel(item)

    def _choose_target(self, item, transfer, path):
        if item not in self.pending:
            return
        transfer.dialog = None
        transfer.target = Path(path)
        if item.isFinished():
            self.received(item)
        else:
            self.app.download_log.update_item(item)
            self.app._download_started_notice(item)

    def received(self, item):
        transfer = self.pending.get(item)
        if transfer is None or transfer.state not in ("", "waiting") or not item.isFinished():
            return
        if item.state() != DR.DownloadState.DownloadCompleted:
            if item.state() == DR.DownloadState.DownloadInterrupted:
                self._end(item, "failed", item.interruptReasonString())
            else:
                self._end(item, "cancelled")
        elif transfer.target is None:
            self._state(item, transfer, "waiting")
        else:
            self._check(item, transfer)

    def _state(self, item, transfer, state):
        transfer.state = state
        self.app.download_log.update_item(item)
        self.app._download_tick()

    def _check(self, item, transfer):
        expected = transfer.expected
        names = transfer.name, transfer.target.name
        self._state(item, transfer, "checking")
        if not self.worker.submit(
                lambda: analyse_file(transfer.source, names, transfer.mime, expected, transfer.cancelled.is_set),
                lambda result: self._checked(item, transfer, expected, result)):
            self._end(item, "failed", T("Too many downloads are waiting for verification."))

    def _checked(self, item, transfer, expected, result):
        if item not in self.pending:
            return
        if isinstance(result, Exception):
            self._end(item, "failed", error_text(result))
            return
        if expected != transfer.expected:
            self._check(item, transfer)
            return
        findings, checksum, transfer.stamp = result
        transfer.integrity = ("verified" if not checksum else checksum) if expected else ""
        transfer.findings = findings + ((downloadverify.Finding(checksum),) if checksum else ())
        if transfer.findings:
            self._state(item, transfer, "review")
            self._next_review()
        else:
            self._save(item, transfer)

    def _window(self, private):
        active = self.app.active_window()
        if active is not None and active.private == private:
            return active
        return next((window for window in self.app.windows if window.private == private), None)

    def _next_review(self):
        if self.reviewing is None and not self.closed:
            for item, transfer in self.pending.items():
                if transfer.state == "review":
                    self.review(item)
                    return

    def review(self, item):
        transfer = self.pending.get(item)
        if transfer is None or transfer.state != "review" or self.reviewing is not None:
            return
        owner = self._window(transfer.private)
        if transfer.private and owner is None:
            self.cancel(item)
            return
        found = {"kind": "content", "name": transfer.target.name, "findings": transfer.findings}
        box = self.app._ask_download_risk(found, lambda: self._save(item, transfer),
                                          cancel=lambda: self.cancel(item), parent=owner)
        self.reviewing = item, box
        box.finished.connect(lambda: self._review_closed(item))
        box.destroyed.connect(lambda: self._review_closed(item))

    def _review_closed(self, item):
        if self.reviewing is not None and self.reviewing[0] is item:
            self.reviewing = None
            if (transfer := self.pending.get(item)) is not None and transfer.state == "review":
                self.cancel(item)
            QTimer.singleShot(0, self._next_review)

    def _save(self, item, transfer):
        if item not in self.pending:
            return
        self._state(item, transfer, "saving")
        if not self.worker.submit(
                lambda: downloadfiles.prepare_file(transfer.source, transfer.stamp, transfer.target,
                                                   transfer.cancelled.is_set),
                lambda result: self._prepared(item, transfer, result)):
            self._end(item, "failed", T("Too many downloads are waiting for verification."))

    def _prepared(self, item, transfer, result):
        if isinstance(result, Exception):
            if item in self.pending:
                self._end(item, "failed", error_text(result))
            return
        with result:
            if item not in self.pending:
                return
            try:
                transfer.final = downloadfiles.publish_file(result, transfer.target)
            except OSError as exc:
                self._end(item, "failed", error_text(exc))
                return
        self._end(item, "done")

    def verify_hash(self, entry):
        expected = downloadverify.expected_hash(QApplication.clipboard().text())
        if not expected or not hash_available(entry):
            return
        item = entry.item
        transfer = self.pending.get(item)
        if transfer is not None:
            transfer.expected = expected
        elif entry.path:
            self._check_saved_hash(entry, expected)

    def _check_saved_hash(self, entry, expected):
        path = Path(entry.path)
        queued = self.worker.submit(lambda: hash_file(path, expected), lambda result: self._hashed(entry, result))
        entry.integrity = "checking" if queued else "hash_limit"
        self.app.download_log.changed.emit()

    def _hashed(self, entry, result):
        entry.integrity = "hash_read" if isinstance(result, Exception) else result or "verified"
        self.app.download_log.changed.emit()

    def cancel(self, item):
        if item in self.pending:
            self._end(item, "cancelled", abort=True)

    def _destroyed(self, item):
        transfer = self.pending.pop(item, None)
        if transfer is not None:
            self._discard(transfer)
            self._review_closed(item)
            if transfer.entry is not None:
                self.app.download_log.item_lost(transfer.entry)

    def _discard(self, transfer):
        transfer.cancelled.set()
        if transfer.dialog is not None:
            transfer.dialog.reject()
            transfer.dialog = None
        shutil.rmtree(transfer.directory, ignore_errors=True)

    def _end(self, item, state, note="", abort=False):
        transfer = self.pending.pop(item, None)
        if transfer is None:
            return
        transfer.state, transfer.note = state, note
        if abort:
            item.cancel()
        self._discard(transfer)
        if self.reviewing is not None and self.reviewing[0] is item:
            box = self.reviewing[1]
            if box.isVisible():
                box.reject()
        self.app._download_result(item, state, note)

    def cancel_private(self):
        for item, transfer in list(self.pending.items()):
            if transfer.private:
                self.cancel(item)

    def close(self):
        self.closed = True
        self.worker.close()
        for item in list(self.pending):
            self.cancel(item)
        self.storage.close()


def error_text(error):
    if isinstance(error, OSError):
        return error.strerror or str(error)
    return T("I.K.E. could not complete the download check.")


def hash_available(entry):
    """The hash action can still affect a pending scan, or can check a saved file."""
    return ((entry.state == "done" and bool(entry.path) and entry.integrity != "checking")
            or (entry.state in ("running", "paused", "waiting", "checking")
                and getattr(entry.item, "_ike_transfer", None) is not None))
