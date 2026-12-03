"""Check the per-page translation gate without a model or network."""

import json

import pytest
from test_security import JS
from test_translate_bar import site  # noqa: F401

qt = pytest.importorskip("PyQt6.QtCore", reason="The translation bridge needs PyQt6")

from ike import translatebridge as bridge_module  # noqa: E402


class Page(qt.QObject):
    loadStarted = qt.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.address = qt.QUrl("https://example.test/article")

    def url(self):
        return self.address


class Manager(qt.QObject):
    translated = qt.pyqtSignal(int, object)
    failed = qt.pyqtSignal(int, str)

    def __init__(self):
        super().__init__()
        self.submissions = []
        self.cancellations = []

    def set_generation(self, tab, generation):
        return True

    def submit(self, *args, **kwargs):
        self.submissions.append((args, kwargs))
        return len(self.submissions)

    def cancel(self, ident):
        self.cancellations.append(ident)


def request(bridge, ident=1, generation=3, segs=None):
    if segs is None:
        segs = [{"k": "text", "runs": ["Translate this"]}]
    bridge.request(json.dumps({"generation": generation, "id": ident, "priority": 2, "segs": segs}))


def cancel(bridge, *ids, generation=3):
    bridge.cancel(json.dumps({"generation": generation, "ids": ids}))


def test_requests_are_bound_to_enabled_page_and_document():
    page, manager = Page(), Manager()
    bridge = bridge_module.TranslateBridge(page)
    answers = []
    bridge.translated.connect(lambda value: answers.append(json.loads(value)))
    request(bridge)
    assert not manager.submissions
    assert bridge.enable(manager, "profile", "tab", 3, ("en-it/tiny@1",))
    request(bridge, generation=2)
    assert not manager.submissions
    request(bridge)
    request(bridge)
    assert len(manager.submissions) == 1
    args, kwargs = manager.submissions[0]
    assert args[:4] == ("profile", "tab", 3, ("en-it/tiny@1",))
    assert kwargs == {"priority": 2, "beam": 1}
    manager.translated.emit(99, [])
    assert not answers
    manager.translated.emit(1, args[-1])
    assert answers == [{"generation": 3, "id": 1, "out": args[-1]}]

    request(bridge, ident=2)
    page.loadStarted.emit()
    assert manager.cancellations == [2]
    manager.translated.emit(2, [])
    assert len(answers) == 1
    request(bridge)
    assert len(manager.submissions) == 2
    assert not bridge.enable(manager, "profile", "tab", 3, ("en-it/tiny@1",))
    assert bridge.enable(manager, "profile", "tab", 4, ("en-it/tiny@1",))
    page.address = qt.QUrl("https://other.example.test/article")
    request(bridge, generation=4)
    assert len(manager.submissions) == 2


def test_cancellation_and_rate_limits(monkeypatch):
    monkeypatch.setattr(bridge_module.time, "monotonic", lambda: 5.0)
    page, manager = Page(), Manager()
    bridge = bridge_module.TranslateBridge(page)
    errors = []
    bridge.translated.connect(lambda value: errors.append(json.loads(value)))
    assert bridge.enable(manager, "profile", "tab", 3, "en-it/tiny@1")
    segments = [{"k": str(index), "runs": ["text"]} for index in range(64)]
    for ident in range(3):
        request(bridge, ident, segs=segments)
        cancel(bridge, ident)
    request(bridge, 4, segs=segments)
    assert len(manager.submissions) == 3
    assert manager.cancellations == [1, 2, 3]
    assert errors == [{"generation": 3, "id": 4, "error": "Translation request limit reached"}]


def test_bridge_exposes_only_request_and_cancel_slots():
    page = Page()
    bridge = bridge_module.TranslateBridge(page)
    meta = bridge.metaObject()
    methods = {
        bytes(meta.method(index).methodSignature()).decode()
        for index in range(meta.methodOffset(), meta.methodCount())
        if meta.method(index).methodType() == qt.QMetaMethod.MethodType.Slot
    }
    assert methods == {"request(QString)", "cancel(QString)"}
    page.address = qt.QUrl("file:///example")
    assert not bridge.enable(Manager(), "profile", "tab", 3, "en-it/tiny@1")


BRIDGE_ABI = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QObject, QTimer, pyqtSignal

    class Relay(QObject):
        translated = pyqtSignal(int, object)
        failed = pyqtSignal(int, str)

        def set_generation(self, tab, generation):
            return True

        def submit(self, profile, tab, generation, route, segments, **options):
            QTimer.singleShot(0, lambda: self.translated.emit(9, segments))
            return 9

        def cancel(self, ident):
            pass

    view = ike.windows[0].current_view()
    yield from load(view, "__SITE__/article")
    page = view.page()
    relay = Relay(page)
    bridge = page._ike_translate_bridge
    out["registered"] = sorted(page.webChannel().registeredObjects())
    out["active"] = bridge.enable(relay, "profile", "tab", 3, "en-it/tiny@1")
    out["main_world"] = yield from js(view, "typeof window.__ikeBridge + '/' + typeof window.qt")
    page.runJavaScript("""
        var b = window.__ikeBridge;
        window.__abi = Object.isFrozen(b) && Object.isFrozen(b.translated)
            && typeof b.cancelTranslate === 'function' && !b.fillRequested;
        window.__answer = null;
        function receive(result) {
          window.__answer = JSON.parse(result);
          b.translated.disconnect(receive);
        }
        b.translated.connect(receive);
        b.translate(JSON.stringify({generation:3,id:1,priority:2,segs:[{k:'a',runs:['Text']}]}));
    """, 1)
    reply = {}
    for _ in range(50):
        page.runJavaScript("JSON.stringify([window.__abi,window.__answer])", 1,
                           lambda value: reply.update(json=json.loads(value or "null")))
        yield 30
        if reply.get("json") and reply["json"][1]:
            break
    out["reply"] = reply.get("json")
'''


def test_webchannel_registers_translation_only_in_application_world(run_ike, site):  # noqa: F811
    out = run_ike(BRIDGE_ABI.replace("__SITE__", site), timeout=60)
    assert "error" not in out, out.get("error")
    assert out["registered"] == ["ike", "ikeTranslate"]
    assert out["active"] and out["main_world"] == "undefined/undefined"
    assert out["reply"] == [True, {"generation": 3, "id": 1, "out": [{"k": "a", "runs": ["Text"]}]}]
