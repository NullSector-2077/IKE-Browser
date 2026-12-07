"""The settings of a profile of before, read by today's I.K.E. (Config.load).

Each version that changed a default, moved a button, renamed a choice or a
level, or added and withdrew a filter list says in Config.load what a profile
of before becomes: an old default becomes the new one once, a value the user
chose stays, and a value that is not one of the choices falls back to the
default. These tests hold each of those steps (1.2.0: written before
Config.load was split into named steps).
"""

import json
import sys

from conftest import APP

sys.path.insert(0, str(APP))
from ike import config as ike_config  # noqa: E402
from ike import darkengine  # noqa: E402

LIST = {e["name"]: e["url"] for e in ike_config.DEFAULT_LISTS}
UBLOCK, QUICK = LIST["uBlock filters"], LIST["uBlock filters - Quick fixes"]
MALWARE, PHISHING = LIST["Malicious URL Blocklist"], LIST["Phishing URL Blocklist"]
WITHDRAWN = "https://%s/adservers/serverlist.php" % ike_config.WITHDRAWN_LIST_HOSTS[0]
OLD_FLAG = "pgl" + "_off_1116"                        # the withdrawn list's flag of 1.1.16


def load(tmp_path, stored, name="settings.json"):
    p = tmp_path / name
    p.write_text(json.dumps(stored))
    return ike_config.Config(p)


def test_an_old_default_becomes_the_new_one_once(tmp_path):
    old = {"urlbar_width": 60, "app_updates": "ask", "tab_sleep_minutes": 20, "newtab_bg": ""}
    c = load(tmp_path, old)
    assert [c[k] for k in old] == [50, "auto", 60, "default"]
    assert all(c[k] for k in ("urlbar_width_117", "app_updates_1113", "tab_sleep_1123", "newtab_bg_118"))
    c.data.update(old)                                   # the old values chosen again afterwards
    c.save()
    again = ike_config.Config(tmp_path / "settings.json")
    assert [again[k] for k in old] == [60, "ask", 20, ""]


def test_a_value_the_user_chose_stays(tmp_path):
    chosen = {"urlbar_width": 70, "app_updates": "off", "tab_sleep_minutes": 5, "newtab_bg": "/photo.jpg",
              "accept_language": "de-DE,de", "ui_scheme": "theme:carbon", "bookmarks_bar": "never",
              "dark_engine": "engine", "cyber_speed": 1, "weather_wind_unit": "mph"}
    c = load(tmp_path, {**chosen, "show_bookmarks_bar": True})
    assert {k: c[k] for k in chosen} == chosen


def test_the_toolbar_of_before(tmp_path):
    """"Translate page" moved into the address bar and "Bookmark this page" took its place
    (1.1.6); the bookmark, reload and home buttons are fixed, always shown."""
    c = load(tmp_path, {"toolbar_order": ["translate", "bookmark", "reload", "zoom"],
                        "toolbar_left": ["translate", "home", "dark"], "toolbar_hidden": ["reload", "print"],
                        "toolbar_known": ["translate", "bookmark", "zoom"]})
    assert c["toolbar_order"] == ["zoom"]
    assert c["toolbar_left"] == ["dark"]
    assert "reload" not in c["toolbar_hidden"] and "print" in c["toolbar_hidden"]
    assert "translate" not in c["toolbar_known"] and c["toolbar_known"].count("bookmark") == 1


def test_choices_that_changed_or_went_away(tmp_path):
    c = load(tmp_path, {"accept_language": "it-IT,it,en-US,en", "ui_scheme": "theme:cyber", "video_hw": "on",
                        "show_bookmarks_bar": True, "cyber_accent": "x", "newtab_grid": 1, "cyber_H": True,
                        OLD_FLAG: True, "dark_theme": {"x": 1}, "dark_site_themes": {},
                        "dark_engine_experiment": True})
    assert c["accept_language"] == ""                    # the system's languages
    assert c["ui_scheme"] == "system"
    assert c["gpu_all"] is True                          # video decoding "on" is part of it now
    assert c["bookmarks_bar"] == "always"
    for gone in ("video_hw", "cyber_accent", "newtab_grid", "cyber_H", OLD_FLAG, "dark_theme",
                 "dark_site_themes", "dark_engine_experiment"):
        assert gone not in c.data, gone
    renamed = {"theme:night": "theme:carbon", "theme:forest": "theme:aurora", "theme:paper": "theme:porcelain"}
    for old, new in renamed.items():
        assert load(tmp_path, {"ui_scheme": old})["ui_scheme"] == new
    assert load(tmp_path, {"video_hw": "on", "gpu_all": False})["gpu_all"] is False
    assert load(tmp_path, {"video_hw": "auto"})["gpu_all"] is False


def test_levels_of_before_and_unknown_ones(tmp_path):
    c = load(tmp_path, {"shield_level": "standard",
                        "site_levels": {"a.example": "standard", "b.example": "off", "c.example": "x",
                                        "d.example": "maximum"}})
    assert c["shield_level"] == "balanced"
    assert c["site_levels"] == {"a.example": "balanced", "b.example": "off", "d.example": "maximum"}
    assert load(tmp_path, {"shield_level": "nonsense"})["shield_level"] == "balanced"
    assert load(tmp_path, {"shield_level": "strict"})["shield_level"] == "strict"


def test_values_out_of_their_choices_fall_back(tmp_path):
    c = load(tmp_path, {"dark_engine": "darkreader", "cyber_speed": 3, "dark_engine_look": {"contrast": 300},
                        "weather_unit": "kelvin", "weather_pressure_unit": "x",
                        "newtab_robot_off": ["wave", "nope", "rest"], "newtab_greeting": False})
    assert c["dark_engine"] == "ike"
    assert c["cyber_speed"] == ike_config.DEFAULTS["cyber_speed"]
    assert c["dark_engine_look"] == darkengine.clean_look({"contrast": 300})
    assert c["weather_unit"] == "celsius" and c["weather_pressure_unit"] == "auto"
    assert c["newtab_robot_off"] == ["wave", "rest"]
    assert c["newtab_robot"] is False                    # it comes as the greeting is
    for value in (True, "1", None, 0.1):
        assert load(tmp_path, {"cyber_speed": value})["cyber_speed"] == ike_config.DEFAULTS["cyber_speed"]
    assert load(tmp_path, {"cyber_speed": 2})["cyber_speed"] == 2.0
    # a value of another kind (a file edited by hand or damaged) is the default
    c = load(tmp_path, {"tab_sleep_minutes": "x", "https_only": "yes", "site_levels": []})
    assert [c["tab_sleep_minutes"], c["https_only"], c["site_levels"]] == \
        [60, ike_config.DEFAULTS["https_only"], {}]


def test_the_welcome_is_for_a_first_start_only(tmp_path):
    assert ike_config.Config(tmp_path / "none.json")["welcome_done"] is False
    assert load(tmp_path, {"urlbar_width": 50})["welcome_done"] is True
    assert load(tmp_path, {"welcome_done": False})["welcome_done"] is False


def test_the_filter_lists_of_a_first_profile(tmp_path):
    """Version 1 of the lists: the quick fixes come next to uBlock's filters, both on, the
    malware and phishing lists are added, a withdrawn list goes, and all is fetched again."""
    c = load(tmp_path, {"filter_lists": [{"url": UBLOCK, "name": "uBlock filters", "enabled": False},
                                         {"url": WITHDRAWN, "name": "withdrawn", "enabled": True}],
                        "last_lists_update": 12345})
    assert [e["url"] for e in c["filter_lists"]] == [QUICK, UBLOCK, MALWARE, PHISHING]
    assert all(e["enabled"] for e in c["filter_lists"])
    assert c["lists_version"] == 6 and c["last_lists_update"] == 0


def test_the_filter_lists_of_later_profiles(tmp_path):
    easy = {"url": LIST["EasyList"], "name": "EasyList", "enabled": True}
    # version 2 without uBlock's lists: version 3 brings both, first
    c = load(tmp_path, {"filter_lists": [dict(easy)], "lists_version": 2})
    assert [e["url"] for e in c["filter_lists"]] == [QUICK, UBLOCK, LIST["EasyList"], MALWARE, PHISHING]
    # version 2 with every list already there: still all fetched again (the main list brings its sub-lists)
    every = [{"url": u, "name": n, "enabled": True} for n, u in LIST.items()]
    c = load(tmp_path, {"filter_lists": every, "lists_version": 2, "last_lists_update": 7})
    assert c["filter_lists"] == every and c["last_lists_update"] == 0
    # version 5: only the phishing list, right after the malware list
    c = load(tmp_path, {"filter_lists": [{"url": MALWARE, "name": "m", "enabled": False}, dict(easy)],
                        "lists_version": 5, "last_lists_update": 7})
    assert [e["url"] for e in c["filter_lists"]] == [MALWARE, PHISHING, LIST["EasyList"]]
    assert c["filter_lists"][0]["enabled"] is False and c["last_lists_update"] == 0
    # today's: a list the user removed stays removed
    c = load(tmp_path, {"filter_lists": [dict(easy)], "lists_version": 6, "last_lists_update": 7})
    assert [e["url"] for e in c["filter_lists"]] == [LIST["EasyList"]] and c["last_lists_update"] == 7


def test_a_withdrawn_lists_copy_goes_from_the_profiles_own_place_only(tmp_path, monkeypatch):
    monkeypatch.setattr(ike_config, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(ike_config, "DATA_DIR", tmp_path / "data")
    copy = ike_config._list_copy(WITHDRAWN)
    copy.parent.mkdir(parents=True)
    copy.write_text("x")
    stored = {"filter_lists": [{"url": WITHDRAWN, "name": "withdrawn", "enabled": False}], "lists_version": 4}
    load(tmp_path, stored, name="elsewhere.json")
    assert copy.exists()                                 # another file of settings deletes nothing
    c = load(tmp_path, stored)
    assert not copy.exists()
    assert WITHDRAWN not in [e["url"] for e in c["filter_lists"]]
