"""When I.K.E.'s database commits (storage.Deferred): two seconds later in the
browser, at once where there is no event loop to wait on (no Qt application, or
no Qt at all, as in a tool that reads the profile)."""

import sqlite3
import sys

from ike.storage import Storage


def _seen_by_another_connection(path):
    db = sqlite3.connect(str(path))
    try:
        return [u for (u,) in db.execute("SELECT url FROM history")]
    finally:
        db.close()


def test_without_an_application_a_visit_is_committed_at_once(tmp_path, monkeypatch):
    from PyQt6.QtCore import QCoreApplication
    monkeypatch.setattr(QCoreApplication, "instance", staticmethod(lambda: None))
    st = Storage(tmp_path / "ike.sqlite")
    st.add_visit("https://a.example/", "A")
    assert not st._pending
    assert _seen_by_another_connection(tmp_path / "ike.sqlite") == ["https://a.example/"]


def test_without_qt_a_visit_is_committed_at_once(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "PyQt6.QtCore", None)        # the import fails
    st = Storage(tmp_path / "ike.sqlite")
    st.add_visit("https://b.example/", "B")
    assert not st._pending
    assert _seen_by_another_connection(tmp_path / "ike.sqlite") == ["https://b.example/"]
