"""An extension's localized name (extensions.py, StoreInstaller._localized)
when its messages file is missing, damaged or of another shape: the next
locale is tried, and at last no name (the installer then shows the id)."""

import json

import pytest

from ike.extensions import StoreInstaller

MANIFEST = {"name": "__MSG_appName__", "default_locale": "it"}
GOOD = json.dumps({"appName": {"message": "Good name"}})


def _messages(folder, loc, text):
    path = folder / "_locales" / loc / "messages.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


@pytest.mark.parametrize("italian", [None, "{not json", json.dumps(["appName"]),
                                     json.dumps({"appName": "not an object"})],
                         ids=["missing", "damaged", "a list", "not an object"])
def test_an_unreadable_messages_file_falls_back_to_english(tmp_path, italian):
    if italian is not None:
        _messages(tmp_path, "it", italian)
    _messages(tmp_path, "en", GOOD)
    assert StoreInstaller._localized(tmp_path, MANIFEST, MANIFEST["name"]) == "Good name"
    assert StoreInstaller._localized(tmp_path / "elsewhere", MANIFEST, MANIFEST["name"]) is None
