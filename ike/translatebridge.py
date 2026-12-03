"""Forward translation requests from one enabled page in I.K.E.'s script world."""

import json
import time

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from .passwords import origin_of

MAX_WIRE_BYTES = 256 * 1024
MAX_BATCH = 64
MAX_PENDING = 16
SEGMENTS_PER_SECOND = 200
JS_MAX_INTEGER = 2 ** 53 - 1


def page_origin(page):
    """Match the browser's HTTP(S) origin, including its ASCII host spelling."""
    url = page.url()
    if url.scheme() not in ("http", "https"):
        return ""
    return origin_of(bytes(url.toEncoded()).decode("ascii"))


def _identifier(value):
    return type(value) is int and 0 <= value <= JS_MAX_INTEGER


def _payload(value):
    if len(value) > MAX_WIRE_BYTES:
        return None
    try:
        if len(value.encode("utf-8")) > MAX_WIRE_BYTES:
            return None
        parsed = json.loads(value)
    except (ValueError, RecursionError):
        return None
    return parsed if isinstance(parsed, dict) else None


class TranslateBridge(QObject):
    """Only Python can enable an origin, model route and document generation."""

    translated = pyqtSignal(str)
    activityChanged = pyqtSignal(bool)
    failed = pyqtSignal(str)

    def __init__(self, page):
        super().__init__(page)
        self._page = page
        self._manager = None
        self._profile = None
        self._tab = None
        self._generation = -1
        self._origin = ""
        self._route = ()
        self._beam = 1
        self._pending = {}
        self._tokens = SEGMENTS_PER_SECOND
        self._updated = 0.0
        page.loadStarted.connect(self.disable)

    def enable(self, manager, profile_key, tab_key, generation, route, *, beam=1):
        """Bind requests from this document to browser-supplied state."""
        origin = page_origin(self._page)
        if not origin or not _identifier(generation) or generation <= self._generation:
            return False
        self.disable()
        if not manager.set_generation(tab_key, generation):
            return False
        self._manager = manager
        self._profile = profile_key
        self._tab = tab_key
        self._generation = generation
        self._origin = origin
        self._route = (route,) if isinstance(route, str) else tuple(route)
        self._beam = beam
        self._tokens = SEGMENTS_PER_SECOND
        self._updated = time.monotonic()
        manager.translated.connect(self._receive)
        manager.failed.connect(self._failed)
        return True

    def disable(self):
        manager, self._manager = self._manager, None
        if manager is None:
            return
        manager.translated.disconnect(self._receive)
        manager.failed.disconnect(self._failed)
        pending, self._pending = self._pending, {}
        for ident in pending.values():
            manager.cancel(ident)
        self._origin = ""
        self._route = ()
        self._tab = self._profile = None
        if pending:
            self.activityChanged.emit(False)

    def _active(self):
        return self._manager is not None and page_origin(self._page) == self._origin

    def _message(self, value):
        if not self._active():
            return None
        message = _payload(value)
        if message is not None and _identifier(message.get("generation")):
            if message["generation"] == self._generation:
                return message
        return None

    @pyqtSlot(str)
    def request(self, value):
        message = self._message(value)
        if message is None or not _identifier(message.get("id")):
            return
        ident = message["id"]
        if ident in self._pending:
            return
        if set(message) != {"generation", "id", "priority", "segs"}:
            self._error(ident, "Invalid translation request")
            return
        priority, segments = message["priority"], message["segs"]
        if (type(priority) is not int or priority not in (0, 1, 2)
                or not isinstance(segments, list) or not 1 <= len(segments) <= MAX_BATCH):
            self._error(ident, "Invalid translation request")
            return
        now = time.monotonic()
        self._tokens = min(SEGMENTS_PER_SECOND, self._tokens + (now - self._updated) * SEGMENTS_PER_SECOND)
        self._updated = now
        if self._tokens < len(segments) or len(self._pending) >= MAX_PENDING:
            self._error(ident, "Translation request limit reached")
            return
        self._tokens -= len(segments)
        try:
            request = self._manager.submit(
                self._profile, self._tab, self._generation, self._route, segments,
                priority=priority, beam=self._beam,
            )
        except (ValueError, RuntimeError):
            self._error(ident, "Translation request could not be queued")
            return
        if request is None:
            self._error(ident, "Translation document changed")
            return
        self._pending[ident] = request
        if len(self._pending) == 1:
            self.activityChanged.emit(True)

    @pyqtSlot(str)
    def cancel(self, value):
        message = self._message(value)
        if message is None or set(message) != {"generation", "ids"}:
            return
        ids = message["ids"]
        if not isinstance(ids, list) or len(ids) > MAX_BATCH or any(not _identifier(ident) for ident in ids):
            return
        had_pending = bool(self._pending)
        for ident in ids:
            request = self._pending.pop(ident, None)
            if request is not None:
                self._manager.cancel(request)
        if had_pending and not self._pending:
            self.activityChanged.emit(False)

    def _take(self, request):
        for ident, pending in self._pending.items():
            if pending == request:
                del self._pending[ident]
                return ident
        return None

    def _emit(self, ident, **payload):
        if self._active():
            self.translated.emit(json.dumps(
                {"generation": self._generation, "id": ident, **payload}, ensure_ascii=True,
                separators=(",", ":"),
            ))

    def _error(self, ident, reason):
        self._emit(ident, error=reason)

    def _receive(self, request, segments):
        ident = self._take(request)
        if ident is not None:
            self._emit(ident, out=segments)
            if not self._pending:
                self.activityChanged.emit(False)

    def _failed(self, request, reason):
        ident = self._take(request)
        if ident is not None:
            self._error(ident, "Local translation failed")
            if self._active():
                self.failed.emit(reason)
            if not self._pending:
                self.activityChanged.emit(False)
