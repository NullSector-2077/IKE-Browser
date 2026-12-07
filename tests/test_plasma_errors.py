"""The desktop integration (plasma.py) when what it reads fails: a page
deleted under the media poll, the bookmarks' database closed while KRunner
asks, and KRunner's "Run" with or without an action. No bus is needed: the
methods are called on a stand-in of the integration."""

from types import SimpleNamespace

from jeepney import HeaderFields
from PyQt6.QtCore import QCoreApplication

from ike.plasma import DesktopIntegration
from ike.storage import Storage


class _DeletedPage:
    def profile(self):
        raise RuntimeError("wrapped C/C++ object of type QWebEnginePage has been deleted")


def test_a_deleted_page_gives_an_empty_media_token():
    shields = SimpleNamespace(media_token=lambda profile: "m-secret")
    me = SimpleNamespace(app=SimpleNamespace(shields=shields))
    assert DesktopIntegration._token(me, _DeletedPage()) == ""
    assert DesktopIntegration._token(me, SimpleNamespace(profile=lambda: object())) == "m-secret"


def test_krunner_finds_nothing_rather_than_failing_on_a_closed_database(tmp_path):
    storage = Storage(tmp_path / "ike.sqlite")
    storage.add_bookmark("https://zebra.example/stripes", "Zebra stripes")
    me = SimpleNamespace(app=SimpleNamespace(windows=[], storage=storage))
    assert [m[0] for m in DesktopIntegration.matches(me, "zebra")] == ["bm:https://zebra.example/stripes"]
    storage.db.close()                  # as before a backup's restore
    assert DesktopIntegration.matches(me, "zebra") == []


def _run_call(*body):
    fields = {HeaderFields.interface: "org.kde.krunner1", HeaderFields.member: "Run"}
    return SimpleNamespace(header=SimpleNamespace(fields=fields), body=body)


def test_krunner_run_with_and_without_an_action():
    app = QCoreApplication.instance() or QCoreApplication(["plasma-test"])
    ran = []
    me = SimpleNamespace(_run_match=lambda m, a: ran.append((m, a)))
    assert DesktopIntegration._runner_call(me, _run_call("bm:https://a.example/")) == ("", ())
    assert DesktopIntegration._runner_call(me, _run_call("tab:0:7", "close")) == ("", ())
    assert ran == []                    # run after the reply, from the event loop
    app.processEvents()
    assert ran == [("bm:https://a.example/", ""), ("tab:0:7", "close")]
