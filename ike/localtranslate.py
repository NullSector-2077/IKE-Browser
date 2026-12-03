"""Schedule local translation without importing the engine into the browser.

The application supplies document generations and viewport priorities. Only the
worker process sees model files and executes inference.
"""

import json
import os
import signal
import sys
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path

from PyQt6.QtCore import QCoreApplication, QObject, QProcess, QProcessEnvironment, Qt, QTimer, pyqtSignal

from . import translatehw

MAX_LINE = 256 * 1024
MAX_SEGMENTS = 64
MAX_CHARS = 1500
MAX_REQUESTS = 128
CACHE_ENTRIES = 128
CACHE_PROFILES = 8
RSS_LIMIT = 600 * 1024 * 1024

NEAR_OPPOSITE, NEAR_AHEAD, IN_VIEWPORT = range(3)


@dataclass
class _Request:
    profile: object
    tab: object
    generation: int
    priority: int
    keys: tuple
    output: list
    remaining: int
    work: dict = field(default_factory=dict)
    error: str = ""


@dataclass
class _Work:
    profile: object
    route: tuple
    beam: int
    runs: tuple
    links: tuple
    subscribers: dict = field(default_factory=dict)
    leg: int = 0
    translated: tuple = ()
    retries: int = 0

    @property
    def key(self):
        return self.profile, self.route, self.beam, self.runs, self.links

    @property
    def model(self):
        return self.route[self.leg]

    def segment(self, index):
        return {"k": str(index), "runs": self.translated or self.runs, "links": self.links}


@dataclass
class _Batch:
    ident: int
    model: str
    work: list
    data: dict
    threads: int
    sent: bool = False
    cancelling: bool = False


def _encode(message):
    return json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def _rss_bytes(pid):
    try:
        resident = int(Path("/proc/%d/statm" % pid).read_text().split()[1])
        return resident * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, IndexError):
        return 0


class TranslationManager(QObject):
    """Provide one scheduler per application via `for_application()`.

    Submit a model ID or an ordered one- or two-model route. Each request yields
    one asynchronous `translated(id, segments)` or `failed(id, reason)` signal
    unless explicitly cancelled. Profile and tab identifiers are opaque stable
    keys chosen by the browser. Closing a profile removes all its translations
    and pending requests, including those from private browsing.
    """

    translated = pyqtSignal(int, object)
    failed = pyqtSignal(int, str)
    worker_ready = pyqtSignal(object)
    suspended = pyqtSignal(str)
    _wake = pyqtSignal()

    @classmethod
    def for_application(cls, **options):
        app = QCoreApplication.instance()
        if app is None:
            raise RuntimeError("The translation manager needs a Qt application")
        manager = app.findChild(cls, "ike-translation-manager")
        if manager is None:
            manager = cls(app, **options)
            manager.setObjectName("ike-translation-manager")
            app.aboutToQuit.connect(manager.close)
        return manager

    def __init__(self, parent=None, *, model_paths=None, runtime=None, models_root=None,
                 worker_command=None, idle_ms=30_000, battery_idle_ms=15_000, battery_saver=False,
                 target_tokens=None):
        super().__init__(parent)
        self._model_paths = model_paths
        self._target_tokens = target_tokens
        self._runtime = runtime
        self._models_root = models_root
        self._worker_command = worker_command
        self._idle_ms = idle_ms
        self._battery_idle_ms = battery_idle_ms
        self._battery_saver = battery_saver
        self._cores = None
        self._store = None
        self._requests = {}
        self._work = {}
        self._cache = OrderedDict()
        self._generations = {}
        self._paused = set()
        self._active_tab = None
        self._ids = count(1)
        self._process = None
        self._ready = False
        self._stopping = False
        self._closed = False
        self._crashes = deque()
        self._broken = ""
        self._forced_error = ""
        self._loaded = None
        self._batch = None
        self._output = b""
        self._wake_pending = False
        self._wake.connect(self._pump, Qt.ConnectionType.QueuedConnection)
        self._idle = self._timer(self._stop)
        self._terminate = self._timer(self._terminate_worker)
        self._kill = self._timer(self._kill_worker)
        self._watchdog = self._timer(self._worker_timeout)

    def _timer(self, callback):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(callback)
        return timer

    @property
    def running(self):
        return self._process is not None

    def set_active_tab(self, tab):
        """Pause background tabs while an active tab is selected."""
        self._active_tab = tab
        self._schedule()

    def set_tab_paused(self, tab, paused=True):
        if paused:
            self._paused.add(tab)
        else:
            self._paused.discard(tab)
        self._schedule()

    def set_generation(self, tab, generation):
        """Invalidate requests belonging to the previous document in a tab."""
        previous = self._generations.get(tab)
        if previous is not None and generation < previous:
            return False
        self._generations[tab] = generation
        for ident, request in tuple(self._requests.items()):
            if request.tab == tab and request.generation != generation:
                self.cancel(ident)
        return True

    def close_tab(self, tab):
        for ident, request in tuple(self._requests.items()):
            if request.tab == tab:
                self.cancel(ident)
        self._generations.pop(tab, None)
        self._paused.discard(tab)
        if self._active_tab == tab:
            self._active_tab = None
        self._schedule()

    def close_profile(self, profile):
        self._cache.pop(profile, None)
        for ident, request in tuple(self._requests.items()):
            if request.profile == profile:
                self.cancel(ident)

    def set_battery_saver(self, enabled):
        if bool(enabled) == self._battery_saver:
            return
        self._battery_saver = bool(enabled)
        if self._idle.isActive():
            self._idle.start(self._idle_timeout())
        self._schedule()

    def submit(self, profile, tab, generation, model, segments, *, priority=IN_VIEWPORT, beam=1):
        """Queue a batch of segment dicts with `k`, `runs` and optional `links`.

        Generations increase on document changes. Segment keys are returned as
        supplied; only text and link run indices participate in deduplication.
        `beam` is 1 (fast) or 2 (quality).
        """
        if self._closed:
            raise RuntimeError("The translation manager is closed")
        if type(generation) is not int or generation < 0:
            raise ValueError("Invalid translation document generation")
        if not self.set_generation(tab, generation):
            return None
        if len(self._requests) >= MAX_REQUESTS:
            raise ValueError("The translation queue is full")
        if not isinstance(model, (str, tuple, list)):
            raise ValueError("Invalid translation model route")
        route = (model,) if isinstance(model, str) else tuple(model)
        if not 1 <= len(route) <= 2 or any(
            not isinstance(leg, str) or not leg or len(leg) > 128 for leg in route
        ):
            raise ValueError("Invalid translation model route")
        for leg in route:
            leg.encode("utf-8")
        if type(beam) is not int or beam not in (1, 2):
            raise ValueError("Invalid translation beam")
        if priority not in (IN_VIEWPORT, NEAR_AHEAD, NEAR_OPPOSITE):
            raise ValueError("Invalid translation priority")
        if not isinstance(segments, (list, tuple)) or not 1 <= len(segments) <= MAX_SEGMENTS:
            raise ValueError("Invalid number of translation segments")
        normalized = [self._segment(segment) for segment in segments]
        ident = next(self._ids)
        request = _Request(profile, tab, generation, priority, tuple(seg[0] for seg in normalized),
                           [None] * len(normalized), len(normalized))
        self._requests[ident] = request
        for index, (_, runs, links) in enumerate(normalized):
            work = _Work(profile, route, beam, runs, links)
            cache = self._cache.get(profile)
            if cache is not None and work.key in cache:
                request.output[index] = cache[work.key]
                request.remaining -= 1
                cache.move_to_end(work.key)
                self._cache.move_to_end(profile)
                continue
            work = self._work.setdefault(work.key, work)
            work.subscribers.setdefault(ident, []).append(index)
            request.work[work.key] = work
        self._idle.stop()
        self._schedule()
        return ident

    @staticmethod
    def _segment(segment):
        if not isinstance(segment, dict):
            raise ValueError("Invalid translation segment")
        key = segment.get("k")
        runs = segment.get("runs")
        links = segment.get("links", ())
        if not isinstance(key, str) or len(key) > 256:
            raise ValueError("Invalid translation segment key")
        if (not isinstance(runs, (list, tuple)) or not 1 <= len(runs) <= MAX_CHARS
                or any(not isinstance(run, str) for run in runs)
                or not 1 <= sum(map(len, runs)) <= MAX_CHARS):
            raise ValueError("Invalid translation segment text")
        if (not isinstance(links, (list, tuple)) or len(links) > len(runs)
                or any(type(link) is not int or not 0 <= link < len(runs) or not runs[link] for link in links)):
            raise ValueError("Invalid translation segment links")
        # Reject unpaired Unicode surrogates before queueing.
        "".join(runs).encode("utf-8")
        return key, tuple(runs), tuple(sorted(set(links)))

    def cancel(self, ident):
        """Drop a queued request or suppress its eventual in-flight result."""
        request = self._requests.pop(ident, None)
        if request is None:
            return
        self._unsubscribe(ident, request)
        self._schedule()

    def _unsubscribe(self, ident, request):
        for key, work in request.work.items():
            work.subscribers.pop(ident, None)
            if not work.subscribers and self._work.get(key) is work:
                del self._work[key]
        request.work.clear()

    def _schedule(self):
        if not self._wake_pending and not self._closed:
            self._wake_pending = True
            self._wake.emit()

    def _runnable(self, request):
        return request.tab not in self._paused and (
            self._active_tab is None or request.tab == self._active_tab
        )

    def _pump(self):
        self._wake_pending = False
        if self._closed:
            return
        for ident in tuple(self._requests):
            request = self._requests.get(ident)
            if request is None:
                continue
            if self._broken and request.remaining:
                request.error = self._broken
            if request.error:
                self.cancel(ident)
                self.failed.emit(ident, request.error)
            elif not request.remaining and self._runnable(request):
                self.cancel(ident)
                self.translated.emit(ident, [
                    {"k": key, "runs": list(runs)} for key, runs in zip(request.keys, request.output)
                ])
        if self._closed or self._stopping:
            return
        if self._batch is not None:
            self._cancel_empty_batch()
            return
        ranked = self._rank_work()
        if not ranked:
            if self._ready and not self._idle.isActive():
                self._idle.start(self._idle_timeout())
            return
        self._idle.stop()
        if self._process is None:
            self._start()
        elif self._ready:
            self._dispatch(ranked)

    def _rank_work(self):
        ranked = []
        for work in self._work.values():
            ranks = [(self._requests[ident].priority, -ident) for ident in work.subscribers
                     if self._runnable(self._requests[ident])]
            if ranks:
                ranked.append((max(ranks), work))
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        return ranked

    def _dispatch(self, ranked):
        first_rank, first = ranked[0]
        ident = next(self._ids)
        segments = []
        threads = translatehw.intra_threads(self._cores, self._battery_saver)
        batch = _Batch(ident, first.model, [], {
            "op": "tr", "id": ident, "model": first.model, "beam": first.beam, "segs": segments,
        }, threads)
        size = len(_encode(batch.data)) - 1
        for rank, work in ranked:
            if (rank[0], work.profile, work.model, work.beam) != (
                first_rank[0], first.profile, first.model, first.beam
            ):
                break
            segment = work.segment(len(segments))
            separator_size = 1 if segments else 0
            size += len(_encode(segment)) - 1 + separator_size
            if size > MAX_LINE:
                break
            segments.append(segment)
            batch.work.append(work)
            if len(segments) == MAX_SEGMENTS:
                break
        if not batch.work:
            self._fail_work(first, "Translation segment exceeds the worker line limit")
            self._schedule()
            return
        self._batch = batch
        if self._loaded == (batch.model, threads):
            batch.sent = True
            self._watchdog.start(120_000)
            self._send(batch.data)
        else:
            try:
                path = self._model_path(batch.model)
            except (OSError, ValueError):
                path = None
            if path is None:
                self._finish_batch_error("The translation model is not installed")
                return
            self._watchdog.start(120_000)
            load = {"op": "load", "model": batch.model, "path": str(path), "threads": threads}
            token = self._target_token(batch.model)
            if token:
                load["token"] = token
            self._send(load)

    def _model_path(self, model):
        if self._model_paths is not None:
            path = self._model_paths.get(model)
        else:
            path = self._model_store().model_path(model)
        return None if path is None else Path(path).absolute()

    def _target_token(self, model):
        """The token a model serving several languages reads first (en-zls: ">>hrv<<" for Croatian)."""
        if self._target_tokens is not None:
            return self._target_tokens.get(model)
        try:
            models = translatehw.load_catalog()["models"]
        except (OSError, ValueError):
            return None
        return next((entry.get("target_token") for entry in models if entry["id"] == model), None)

    def _model_store(self):
        if self._store is None:
            from .translatemodels import ModelStore

            self._store = ModelStore()
        return self._store

    def _command(self):
        if self._worker_command is not None:
            return self._worker_command
        root = self._models_root if self._models_root is not None else self._model_store().models_root
        runtime = self._runtime
        if runtime is None:
            tag = "cp%d%d" % sys.version_info[:2]
            artifact = translatehw.load_catalog()["runtime"].get(tag)
            if artifact is not None:
                runtime = self._model_store().runtime_path(tag, artifact)
        if runtime is None:
            raise ValueError("The translation runtime is not installed")
        return (sys.executable, "-I", str(Path(__file__).with_name("translateworker.py").absolute()),
                "--models-root", str(Path(root).absolute()), "--runtime", str(Path(runtime).absolute()))

    def _start(self):
        supported, reason = translatehw.engine_supported()
        if not supported:
            self._suspend(reason or "This processor does not support local translation")
            return
        if self._cores is None:
            self._cores = translatehw.physical_cores()
        try:
            command = self._command()
        except (OSError, ValueError) as error:
            for request in self._requests.values():
                if request.remaining:
                    request.error = str(error)
            self._schedule()
            return
        process = QProcess(self)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("OMP_WAIT_POLICY", "PASSIVE")
        environment.insert("GOMP_SPINCOUNT", "0")
        process.setProcessEnvironment(environment)
        process.started.connect(self._started)
        process.readyReadStandardOutput.connect(self._read_output)
        process.readyReadStandardError.connect(process.readAllStandardError)
        process.finished.connect(self._finished)
        process.errorOccurred.connect(self._process_error)
        self._process = process
        self._watchdog.start(30_000)
        process.start(command[0], list(command[1:]))

    def _started(self):
        if not self._closed:
            self._send({"op": "hello", "proto": 1})

    def _send(self, message):
        data = _encode(message)
        if len(data) - 1 > MAX_LINE or self._process.write(data) != len(data):
            self._abort("Could not send a request to the translation worker")

    def _cancel_empty_batch(self):
        batch = self._batch
        if batch.sent and not batch.cancelling and not any(work.subscribers for work in batch.work):
            batch.cancelling = True
            self._send({"op": "cancel", "ids": [batch.ident]})

    def _read_output(self):
        if self._process is None:
            return
        data = bytes(self._process.readAllStandardOutput())
        if self._closed or self._stopping or self._forced_error:
            return
        self._output += data
        lines = self._output.split(b"\n")
        self._output = lines.pop()
        if len(self._output) > MAX_LINE or any(len(line) > MAX_LINE for line in lines):
            self._abort("The translation worker sent an oversized response")
            return
        for line in lines:
            try:
                message = json.loads(line.decode("utf-8"))
                if not isinstance(message, dict):
                    raise ValueError
                self._accept(message)
            except (ValueError, RecursionError):
                self._abort("The translation worker sent an invalid response")
                return

    def _accept(self, message):
        op = message.get("op")
        if not self._ready:
            if op == "error" and isinstance(message.get("message"), str):
                for request in self._requests.values():
                    if request.remaining:
                        request.error = message["message"] or "Local translation could not start"
                self._stop()
                self._schedule()
                return
            if op != "ready" or message.get("proto") != 1:
                raise ValueError
            self._watchdog.stop()
            self._ready = True
            self._schedule()
            self.worker_ready.emit(message)
            return
        batch = self._batch
        if batch is None:
            # Cancellation may arrive after the matching result.
            if op == "cancelled":
                return
            raise ValueError
        if op == "loaded" and not batch.sent and message.get("model") == batch.model:
            self._watchdog.stop()
            self._loaded = (batch.model, batch.threads)
            self._batch = None
            self._schedule()
        elif op == "done" and batch.sent and message.get("id") == batch.ident:
            self._complete_batch(message.get("out"))
        elif op == "cancelled" and isinstance(message.get("ids"), list):
            if batch.cancelling and batch.ident in message["ids"]:
                self._watchdog.stop()
                self._batch = None
                self._schedule()
        elif op == "error" and (
            (batch.sent and message.get("id") == batch.ident)
            or (not batch.sent and message.get("model") == batch.model)
        ):
            reason = message.get("message")
            if not isinstance(reason, str):
                raise ValueError
            self._finish_batch_error(reason or "Local translation failed")
        else:
            raise ValueError

    def _complete_batch(self, output):
        batch = self._batch
        if not isinstance(output, list) or len(output) != len(batch.work):
            raise ValueError
        translated = {}
        for segment in output:
            if not isinstance(segment, dict):
                raise ValueError
            key, runs = segment.get("k"), segment.get("runs")
            if not isinstance(key, str) or key in translated or not isinstance(runs, list):
                raise ValueError
            if any(not isinstance(run, str) for run in runs):
                raise ValueError
            "".join(runs).encode("utf-8")
            translated[key] = tuple(runs)
        for index, work in enumerate(batch.work):
            runs = translated.get(str(index))
            if runs is None or len(runs) != len(work.runs) or any(not runs[link] for link in work.links):
                raise ValueError
        self._watchdog.stop()
        self._batch = None
        for index, work in enumerate(batch.work):
            if not work.subscribers:
                continue
            runs = translated[str(index)]
            if work.leg + 1 == len(work.route):
                self._publish_work(work, runs)
            elif not any(runs):
                self._publish_work(work, runs)
            elif sum(map(len, runs)) > MAX_CHARS:
                self._fail_work(work, "The pivot translation exceeds the worker segment limit")
            else:
                work.leg += 1
                work.translated = runs
        if _rss_bytes(self._process.processId()) > RSS_LIMIT:
            self._stop()
        self._schedule()

    def _publish_work(self, work, runs):
        if sum(map(len, runs)) <= MAX_CHARS:
            cache = self._cache.setdefault(work.profile, OrderedDict())
            cache[work.key] = runs
            self._cache.move_to_end(work.profile)
            if len(cache) > CACHE_ENTRIES:
                cache.popitem(last=False)
            if len(self._cache) > CACHE_PROFILES:
                self._cache.popitem(last=False)
        self._work.pop(work.key, None)
        for ident, indices in work.subscribers.items():
            request = self._requests[ident]
            request.work.pop(work.key, None)
            for index in indices:
                request.output[index] = runs
            request.remaining -= len(indices)
        work.subscribers.clear()

    def _fail_work(self, work, reason):
        for ident in work.subscribers:
            self._requests[ident].error = reason
            self._requests[ident].work.pop(work.key, None)
        work.subscribers.clear()
        if self._work.get(work.key) is work:
            del self._work[work.key]

    def _finish_batch_error(self, reason):
        self._watchdog.stop()
        batch, self._batch = self._batch, None
        for work in batch.work:
            self._fail_work(work, reason)
        self._schedule()

    def _idle_timeout(self):
        return self._battery_idle_ms if self._battery_saver else self._idle_ms

    def _stop(self):
        if self._process is None or self._stopping:
            return
        self._idle.stop()
        self._watchdog.stop()
        self._stopping = True
        self._terminate.start(1_000)
        self._kill.start(3_000)
        self._send({"op": "bye"})

    def _terminate_worker(self):
        if self._process is not None:
            self._process.terminate()

    def _kill_worker(self):
        if self._process is not None:
            self._process.kill()

    def _worker_timeout(self):
        self._abort("The translation worker timed out")

    def _abort(self, reason):
        self._forced_error = reason
        self._watchdog.stop()
        self._kill_worker()

    def _process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._forced_error = "Could not start the translation worker"
            self._finished(0, QProcess.ExitStatus.CrashExit)

    def _finished(self, code, status):
        process, self._process = self._process, None
        if process is None:
            return
        process.deleteLater()
        for timer in (self._idle, self._terminate, self._kill, self._watchdog):
            timer.stop()
        planned, self._stopping = self._stopping, False
        reason, self._forced_error = self._forced_error, ""
        batch, self._batch = self._batch, None
        self._ready = False
        self._loaded = None
        self._output = b""
        if self._closed:
            return
        if not planned:
            if status == QProcess.ExitStatus.CrashExit and code == signal.SIGILL:
                self._suspend("This processor is not supported by the translation engine")
            else:
                now = time.monotonic()
                self._crashes.append(now)
                while self._crashes and now - self._crashes[0] > 300:
                    self._crashes.popleft()
                if len(self._crashes) >= 3:
                    self._suspend("Local translation was suspended after repeated worker crashes")
            if batch is not None:
                for work in batch.work:
                    if work.retries:
                        self._fail_work(work, reason or "The translation worker exited unexpectedly")
                    else:
                        work.retries += 1
        self._schedule()

    def _suspend(self, reason):
        self._broken = reason
        self._schedule()
        self.suspended.emit(reason)

    def close(self):
        """Cancel all requests and stop the process during application shutdown."""
        self._closed = True
        self._requests.clear()
        self._work.clear()
        self._cache.clear()
        for timer in (self._idle, self._terminate, self._kill, self._watchdog):
            timer.stop()
        self._kill_worker()
