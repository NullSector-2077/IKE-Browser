"""Drive the coordinator with Qt and the worker's deterministic test backend."""

import os
import signal
import sys
import time
from pathlib import Path

import pytest

QtCore = pytest.importorskip("PyQt6.QtCore", reason="The translation coordinator needs PyQt6")

from ike import localtranslate as local  # noqa: E402

FAKE = Path(__file__).with_name("fake_translate_worker.py")
DIRECT = "en-it/tiny@1"
PIVOT = ("fr-en/tiny@1", DIRECT)


@pytest.fixture(scope="module")
def app():
    return QtCore.QCoreApplication.instance() or QtCore.QCoreApplication([])


def wait_for(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while not predicate():
        QtCore.QCoreApplication.processEvents()
        if time.monotonic() >= deadline:
            pytest.fail("Timed out waiting for the translation manager")
        time.sleep(0.002)


@pytest.fixture
def make_manager(app, monkeypatch, tmp_path):
    monkeypatch.setattr(local.translatehw, "engine_supported", lambda: (True, ""))
    managers = []

    def make(*args, **options):
        manager = local.TranslationManager(
            worker_command=(sys.executable, "-I", str(FAKE), "--models-root", str(tmp_path), *args),
            model_paths={model: tmp_path for model in PIVOT},
            **options,
        )
        result, errors, commands = [], [], []
        manager.translated.connect(lambda ident, segments: result.append((ident, segments)))
        manager.failed.connect(lambda ident, reason: errors.append((ident, reason)))
        send = manager._send

        def record(message):
            commands.append(message)
            send(message)

        monkeypatch.setattr(manager, "_send", record)
        managers.append(manager)
        return manager, result, errors, commands

    yield make
    for manager in managers:
        manager.close()
        wait_for(lambda: not manager.running)


def segment(text, key="text"):
    return {"k": key, "runs": [text]}


def operations(commands, name="tr"):
    return [message for message in commands if message["op"] == name]


def test_lazily_get_one_manager_for_application(app):
    manager = local.TranslationManager.for_application()
    assert manager is local.TranslationManager.for_application()
    assert not manager.running
    assert not manager._idle.isActive()
    manager.close()
    manager.deleteLater()


def test_start_idle_shutdown_and_restart(make_manager):
    manager, result, errors, commands = make_manager(idle_ms=100, battery_idle_ms=35)
    assert not manager.running
    assert not manager._idle.isActive()
    first = manager.submit("p", "tab", 0, DIRECT, [segment("one")])
    wait_for(lambda: len(result) == 1)
    assert manager.running
    assert manager._idle.interval() == 100
    manager.set_battery_saver(True)
    assert manager._idle.interval() == 35
    wait_for(lambda: not manager.running)
    assert not manager._idle.isActive()
    cached = manager.submit("p", "tab", 0, DIRECT, [segment("one", "new key")])
    wait_for(lambda: len(result) == 2)
    assert result == [(first, [segment("one")]), (cached, [segment("one", "new key")])]
    assert not manager.running
    second = manager.submit("p", "tab", 0, DIRECT, [segment("two")])
    wait_for(lambda: len(result) == 3)
    assert result[-1] == (second, [segment("two")])
    assert len(operations(commands, "hello")) == 2
    assert len(operations(commands, "bye")) == 1
    assert not errors


def test_active_tab_viewport_and_scroll_priorities(make_manager):
    manager, result, errors, commands = make_manager()
    manager.set_active_tab("visible")
    background = manager.submit("p", "other", 0, DIRECT, [segment("background")])
    opposite = manager.submit("p", "visible", 0, DIRECT, [segment("opposite")], priority=local.NEAR_OPPOSITE)
    ahead = manager.submit("p", "visible", 0, DIRECT, [segment("ahead")], priority=local.NEAR_AHEAD)
    viewport = manager.submit("p", "visible", 0, DIRECT, [segment("viewport")])
    wait_for(lambda: len(result) == 3)
    assert [ident for ident, _ in result] == [viewport, ahead, opposite]
    manager.set_tab_paused("other")
    manager.set_active_tab("other")
    QtCore.QCoreApplication.processEvents()
    assert len(operations(commands)) == 3
    manager.set_tab_paused("other", False)
    wait_for(lambda: len(result) == 4)
    assert result[-1] == (background, [segment("background")])
    assert not errors


def test_duplicate_runs_and_pivot_route(make_manager):
    manager, result, errors, commands = make_manager("--delay", "0.05")
    markup = {"k": "a", "runs": ["click ", "here"], "links": [1]}
    one = manager.submit("p", "tab", 0, PIVOT, [markup, {**markup, "k": "b"}])
    wait_for(lambda: len(operations(commands)) == 1)
    two = manager.submit("p", "tab", 0, PIVOT, [{**markup, "k": "c", "links": [1, 1]}])
    wait_for(lambda: len(result) == 2)
    assert [message["model"] for message in operations(commands)] == list(PIVOT)
    assert all(len(message["segs"]) == 1 for message in operations(commands))
    expected = {"runs": ["click ", "here"]}
    assert result == [
        (one, [{"k": "a", **expected}, {"k": "b", **expected}]), (two, [{"k": "c", **expected}]),
    ]
    assert not errors


def test_cancel_requests_and_drop_old_document_replies(make_manager):
    manager, result, errors, commands = make_manager("--delay", "0.08")
    manager.set_tab_paused("tab")
    queued = manager.submit("p", "tab", 1, DIRECT, [segment("queued")])
    manager.cancel(queued)
    manager.set_tab_paused("tab", False)
    manager.submit("p", "tab", 1, DIRECT, [segment("old document")])
    wait_for(lambda: len(operations(commands)) == 1)
    current = manager.submit("p", "tab", 2, DIRECT, [segment("new document")])
    assert manager.submit("p", "tab", 1, DIRECT, [segment("stale")]) is None
    wait_for(lambda: len(result) == 1)
    assert result == [(current, [segment("new document")])]
    assert len(operations(commands, "cancel")) == 1
    assert not errors


def test_profile_cache_is_separate_and_deleted_on_close(make_manager):
    manager, result, errors, commands = make_manager("--delay", "0.05")

    def submit(profile, tab):
        return manager.submit(profile, tab, 0, DIRECT, [segment("same text")])

    regular = submit("regular", "tab")
    private = submit("private", "private tab")
    wait_for(lambda: len(result) == 2)
    assert [ident for ident, _ in result] == [regular, private]
    assert len(operations(commands)) == 2
    submit("private", "private tab")
    wait_for(lambda: len(result) == 3)
    assert len(operations(commands)) == 2
    manager.close_profile("private")
    submit("regular", "tab")
    submit("private", "private tab")
    wait_for(lambda: len(result) == 5)
    assert len(operations(commands)) == 3
    assert not errors


def test_worker_crash_requeues_inflight_request(make_manager, tmp_path):
    crash = tmp_path / "crash"
    crash.touch()
    manager, result, errors, commands = make_manager("--crash-file", str(crash))

    def remove_crash_marker(_ready):
        if crash.exists():
            manager._process.finished.connect(lambda *_: crash.unlink(missing_ok=True))

    manager.worker_ready.connect(remove_crash_marker)
    request = manager.submit("p", "tab", 0, DIRECT, [segment("retry this")])
    wait_for(lambda: len(result) == 1)
    assert result == [(request, [segment("retry this")])]
    assert len(operations(commands, "hello")) == 2
    assert len(operations(commands)) == 2
    assert not errors


def test_repeated_crash_suspends_engine(make_manager, tmp_path):
    crash = tmp_path / "crash"
    crash.touch()
    manager, result, errors, commands = make_manager("--crash-file", str(crash))
    manager.submit("p", "tab", 0, DIRECT, [segment("one")])
    wait_for(lambda: len(errors) == 1)
    assert len(operations(commands)) == 2
    manager.submit("p", "tab", 0, DIRECT, [segment("two")])
    wait_for(lambda: len(errors) == 2)
    manager.submit("p", "tab", 0, DIRECT, [segment("three")])
    wait_for(lambda: len(errors) == 3)
    assert len(operations(commands)) == 3
    assert "suspended" in errors[-1][1]
    assert not result


def test_sigill_suspends_without_retry(make_manager):
    manager, result, errors, commands = make_manager()
    manager.worker_ready.connect(lambda _: os.kill(manager._process.processId(), signal.SIGILL))
    manager.submit("p", "tab", 0, DIRECT, [segment("text")])
    wait_for(lambda: len(errors) == 1)
    assert "processor" in errors[0][1]
    assert len(operations(commands, "hello")) == 1
    assert not result


def test_rss_limit_recycles_worker_with_work_pending(make_manager, monkeypatch):
    sizes = iter((local.RSS_LIMIT + 1, 0))
    monkeypatch.setattr(local, "_rss_bytes", lambda pid: next(sizes))
    manager, result, errors, commands = make_manager()
    manager.submit("p", "tab", 0, PIVOT, [segment("text")])
    wait_for(lambda: len(result) == 1)
    assert [message["model"] for message in operations(commands)] == list(PIVOT)
    assert len(operations(commands, "hello")) == 2
    assert not errors


def test_unsupported_cpu_starts_no_worker(make_manager, monkeypatch):
    manager, result, errors, commands = make_manager()
    monkeypatch.setattr(local.translatehw, "engine_supported", lambda: (False, "SSE4.1 required"))
    request = manager.submit("p", "tab", 0, DIRECT, [segment("text")])
    wait_for(lambda: len(errors) == 1)
    assert errors == [(request, "SSE4.1 required")]
    assert not manager.running
    assert not result and not commands


def test_batches_fit_wire_limit_after_json_encoding(make_manager):
    manager, result, errors, commands = make_manager()
    segments = [segment("\0" * (local.MAX_CHARS - 2) + "%02d" % index, str(index))
                for index in range(local.MAX_SEGMENTS)]
    request = manager.submit("p", "tab", 0, DIRECT, segments)
    wait_for(lambda: len(result) == 1)
    batches = operations(commands)
    assert len(batches) > 1
    assert all(len(local._encode(batch)) - 1 <= local.MAX_LINE for batch in batches)
    assert result == [(request, segments)]
    assert not errors


def test_missing_model_fails_request_without_crash(make_manager):
    manager, result, errors, commands = make_manager()
    request = manager.submit("p", "tab", 0, "missing/model@1", [segment("text")])
    wait_for(lambda: len(errors) == 1)
    assert errors == [(request, "The translation model is not installed")]
    assert not result and not operations(commands)


def test_a_model_of_several_languages_is_loaded_with_its_target_token(make_manager):
    manager, result, errors, commands = make_manager(target_tokens={DIRECT: ">>ita<<"})
    manager.submit("p", "tab", 0, DIRECT, [segment("Hello")])
    wait_for(lambda: result)
    assert [message.get("token") for message in operations(commands, "load")] == [">>ita<<"]
    manager.submit("p", "tab", 0, PIVOT, [segment("Bonjour")])
    wait_for(lambda: len(result) == 2)
    assert [message.get("token") for message in operations(commands, "load")] == [">>ita<<", None, ">>ita<<"]
    assert not errors
