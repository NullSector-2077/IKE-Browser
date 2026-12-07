"""What Settings does with a language pack, a list of packs or a default
browser that cannot be used (ike/dialogs.py, ike/settingslanguage.py,
ike/settingsgeneral.py): the user is told, and the error never leaves the
window as an internal one.

The windows' own methods are called with a stand-in for the window: no
window is shown, and the message boxes are noted instead of opened."""

import pytest

from ike import dialogs, i18n, settingsgeneral, settingslanguage
from ike.i18n import T
from ike.settingsdialog import SettingsDialog

DEEP = b"[" * 100000                     # JSON nested deeper than Python reads
BAD_PACKS = {
    "not UTF-8": b"\xff\xfe\x00",
    "not JSON": b"not a pack",
    "a list": b"[1, 2]",
    "a number": b"3",
    "nested too deep": DEEP,
    "not a pack": b'{"code": "x!", "strings": {}}',
}
GOOD_PACK = b'{"code": "xx", "strings": {"Settings": "Xettings"}}'


class Boxes:
    """QMessageBox's calls, noted instead of shown."""

    def __init__(self):
        self.shown = []

    def warning(self, _parent, _title, text):
        self.shown.append(("warning", text))

    def information(self, _parent, _title, text):
        self.shown.append(("information", text))


class Noted:
    """A widget's calls, noted."""

    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *a: self.calls.append((name,) + a)


@pytest.fixture
def boxes(monkeypatch, tmp_path):
    out = Boxes()
    for module in (dialogs, settingslanguage, settingsgeneral):
        monkeypatch.setattr(module, "QMessageBox", out)
    monkeypatch.setattr(i18n, "pack_dir", lambda: tmp_path / "lang")
    return out


def _not_valid(boxes):
    prefix = T("This is not a valid language pack: %s").split("%s")[0]
    return len(boxes.shown) == 1 and boxes.shown[0][0] == "warning" and boxes.shown[0][1].startswith(prefix)


@pytest.mark.parametrize("name", sorted(BAD_PACKS) + ["missing", "not kept"])
def test_a_bad_pack_from_a_file_is_refused(boxes, monkeypatch, tmp_path, name):
    path = tmp_path / "pack.json"
    if name != "missing":
        path.write_bytes(BAD_PACKS.get(name, GOOD_PACK))
    if name == "not kept":
        (tmp_path / "file").write_text("")
        monkeypatch.setattr(i18n, "pack_dir", lambda: tmp_path / "file" / "lang")     # a file in the way

    class Chooser:
        @staticmethod
        def getOpenFileName(*_a):
            return str(path), ""

    class Settings:
        filled = 0

        def _fill_languages(self):
            self.filled += 1
    monkeypatch.setattr(settingslanguage, "QFileDialog", Chooser)
    window = Settings()
    SettingsDialog._lang_from_file(window)
    assert _not_valid(boxes), boxes.shown
    assert window.filled == 0 and not (tmp_path / "lang").exists()


@pytest.mark.parametrize("name", ["not a pack", "no answer"])         # every bad shape: the file's test
def test_a_bad_downloaded_pack_is_refused(boxes, name):
    class Download:
        installed = None
        accepted = False
        go = Noted()

        def accept(self):
            self.accepted = True
    window = Download()
    dialogs.LanguageDownloadDialog._pack(window, BAD_PACKS.get(name))     # None: the download failed
    assert _not_valid(boxes), boxes.shown
    assert window.installed is None and not window.accepted
    assert window.go.calls == [("setEnabled", True)]


@pytest.mark.parametrize("data", [None, b"\xff\xfe", DEEP], ids=["no answer", "not UTF-8", "nested too deep"])
def test_a_bad_list_of_packs_is_reported(boxes, data):
    class Download:
        info, list, go = Noted(), Noted(), Noted()
    window = Download()
    dialogs.LanguageDownloadDialog._index(window, data)
    assert window.info.calls == [("setText", T("Could not load the list of languages."))]
    assert window.list.calls == [] and window.go.calls == []
    assert boxes.shown == []


@pytest.mark.parametrize("damaged", [True, False], ids=["list not UTF-8", "folder not writable"])
def test_a_default_browser_that_cannot_be_set_is_reported(boxes, monkeypatch, tmp_path, damaged):
    home = tmp_path / "config"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home))
    monkeypatch.delenv("XDG_CURRENT_DESKTOP", raising=False)
    listed = b"[Default Applications]\nx-scheme-handler/http=\xff\xfe;\n"
    if damaged:
        home.mkdir()
        (home / "mimeapps.list").write_bytes(listed)
    else:
        home.write_text("")                          # a file where the folder should be
    SettingsDialog._make_default(None)
    assert [kind for kind, _text in boxes.shown] == ["warning"], boxes.shown
    assert not damaged or (home / "mimeapps.list").read_bytes() == listed       # left as it was
