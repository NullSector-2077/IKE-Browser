"""An extension's localized name (extensions.py, StoreInstaller._localized)
when its messages file is missing, damaged or of another shape: the next
locale is tried, and at last no name (the installer then shows the id)."""

import json

from ike.extensions import StoreInstaller

MANIFEST = {"name": "__MSG_appName__", "default_locale": "it"}


def _messages(folder, loc, text):
    path = folder / "_locales" / loc / "messages.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def _name(folder):
    return StoreInstaller._localized(folder, MANIFEST, MANIFEST["name"])


GOOD = json.dumps({"appName": {"message": "Good name"}})


def test_a_missing_messages_file_falls_back_to_english(tmp_path):
    _messages(tmp_path, "en", GOOD)
    assert _name(tmp_path) == "Good name"
    assert _name(tmp_path / "elsewhere") is None


def test_a_damaged_messages_file_falls_back_to_english(tmp_path):
    _messages(tmp_path, "it", "{not json")
    _messages(tmp_path, "en", GOOD)
    assert _name(tmp_path) == "Good name"


def test_messages_of_another_shape_fall_back_to_english(tmp_path):
    _messages(tmp_path, "it", json.dumps(["appName"]))
    _messages(tmp_path, "en", GOOD)
    assert _name(tmp_path) == "Good name"
    _messages(tmp_path, "it", json.dumps({"appName": "not an object"}))
    assert _name(tmp_path) == "Good name"
