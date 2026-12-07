"""The command bar (palette.py) when the bookmarks and the history cannot be
read: the database closed (as before a backup's restore). The bar still lists
the rest. Its methods are called on a stand-in, without a browser window."""

from types import SimpleNamespace

from PyQt6.QtWidgets import QApplication, QListWidget

from ike.palette import CommandBar
from ike.storage import Storage

_KEPT = []


def _stand_in(tmp_path):
    _KEPT.append(QApplication.instance() or QApplication(["palette-test"]))
    storage = Storage(tmp_path / "ike.sqlite")
    storage.add_bookmark("https://zebra.example/stripes", "Zebra stripes")
    storage.add_visit("https://zebra.example/crossing", "Zebra crossing")
    win = SimpleNamespace(app=SimpleNamespace(windows=[], storage=storage), private=False,
                          menuBar=lambda: SimpleNamespace(actions=lambda: []), navigate=lambda url: None)
    return SimpleNamespace(win=win, list=QListWidget()), storage


def _kinds(bar):
    return [e[0] for e in CommandBar._collect(bar)]


def _shown(bar):
    return [bar.list.item(i).text().split("\n")[1] for i in range(bar.list.count())]


def test_the_command_bar_lists_the_rest_without_the_bookmarks(tmp_path):
    bar, storage = _stand_in(tmp_path)
    assert "Bookmark" in _kinds(bar) and "Settings" in _kinds(bar)
    storage.db.close()
    kinds = _kinds(bar)
    assert "Bookmark" not in kinds and "Settings" in kinds


def test_the_command_bar_filters_without_the_history(tmp_path):
    bar, storage = _stand_in(tmp_path)
    bar._entries = [("Command", "Zebra mode", "Tools", None, lambda: None)]
    CommandBar._filter(bar, "zebra")
    assert _shown(bar) == ["Tools", "https://zebra.example/stripes", "https://zebra.example/crossing"]
    storage.db.close()
    CommandBar._filter(bar, "zebra")
    assert _shown(bar) == ["Tools"]
