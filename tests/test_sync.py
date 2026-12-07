"""Synchronization through an encrypted file (1.2.0, the owner's choice of 2026-12-06): ike/syncdata.py
(the file and its rules) and ike/sync.py (the rounds, what is applied, Settings → Privacy and data).

Checked here: the last change wins and a deletion reaches the other computers; the files open only with
the sync password, and the passwords inside only with the vault's master password; two computers
exchange bookmarks, history, settings and passwords through a folder; the settings of one computer
stay on it; a computer that just joined takes the others' settings; nothing readable lands in the
folder; and, in the browser, the Settings box and a round with another computer's file.
"""
import base64
import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from ike import sync, syncdata  # noqa: E402

DAY = 24 * 3600
NOW = 1_800_000_000


def test_the_last_change_wins_and_deletions_travel():
    a = syncdata.update({}, {"u1": ["One", ""], "u2": ["Two", ""]}, NOW)
    b = syncdata.update(a, {"u1": ["One, renamed", ""]}, NOW + 10)          # u2 deleted, u1 renamed
    assert b["u1"] == [NOW + 10, ["One, renamed", ""]] and b["u2"] == [NOW + 10, None]
    merged = syncdata.combine([a, b], NOW + 20)
    put, gone = syncdata.to_apply(merged, {"u1": ["One", ""], "u2": ["Two", ""]})
    assert put == {"u1": ["One, renamed", ""]} and gone == ["u2"]
    # an unchanged value keeps its stamp; an old deletion is forgotten; a tie is the same everywhere
    assert syncdata.update(b, {"u1": ["One, renamed", ""]}, NOW + 99)["u1"][0] == NOW + 10
    assert "u2" not in syncdata.combine([b], NOW + 10 + syncdata.KEEP_GONE)
    x, y = {"k": [NOW, "x"]}, {"k": [NOW, "y"]}
    assert syncdata.combine([x, y], NOW) == syncdata.combine([y, x], NOW)
    assert syncdata.combine([{"k": "broken", 3: [1, 2], "j": [True, 1]}], NOW) == {}


def test_sealed_files_open_only_with_their_key():
    key, other = os.urandom(32), os.urandom(32)
    raw = syncdata.seal(key, {"bookmarks": {"https://example.org/": [NOW, ["Example", ""]]}})
    assert b"example" not in raw and syncdata.unseal(key, raw)["bookmarks"]
    for bad in (lambda: syncdata.unseal(other, raw), lambda: syncdata.unseal(key, raw[:-1] + b"x"),
                lambda: syncdata.unseal(key, raw, b"another use")):
        try:
            bad()
            raise AssertionError("opened")
        except ValueError:
            pass


def test_the_group_password():
    group, key = syncdata.new_group("correct horse battery")
    assert syncdata.open_group(group, "correct horse battery") == key
    assert syncdata.open_group(group, "wrong password") is None
    assert syncdata.open_group(dict(group, n=2 ** 22), "correct horse battery") is None   # no costly profile
    assert syncdata.open_group("not a group", "x") is None
    assert "correct" not in json.dumps(group)


def _computer(folder, key, device):
    return {"device": device, "key": base64.b64encode(key).decode(), "state": {}}


def _values(bookmarks=None, history=None, settings=None, passwords=None):
    return {"bookmarks": bookmarks or {}, "history": history or {}, "settings": settings or {},
            "passwords": passwords}


def test_two_computers_through_a_folder(tmp_path):
    _group, key = syncdata.new_group("correct horse battery")
    a, b = _computer(tmp_path, key, "aaaa"), _computer(tmp_path, key, "bbbb")
    pa = pb = os.urandom(32)                                     # the same master password on both
    r = sync.merge(tmp_path, a, _values({"https://a.example/": ["A", ""]}, {"https://a.example/": ["A", NOW, 3]},
                                        {"dark_mode": "on"}, {"https://a.example\nme": ["secret-a", NOW]}), pa, now=NOW)
    a = r["local"]
    r = sync.merge(tmp_path, b, _values({"https://b.example/": ["B", ""]}, {},
                                        {}, {"https://b.example\nme": ["secret-b", NOW]}), pb, now=NOW + 5)
    b = r["local"]
    assert set(r["state"]["bookmarks"]) == {"https://a.example/", "https://b.example/"}
    assert r["state"]["history"]["https://a.example/"][1] == ["A", NOW, 3]
    assert r["state"]["settings"]["dark_mode"][1] == "on"
    assert set(r["passwords"]) == {"https://a.example\nme", "https://b.example\nme"}
    # b deletes a's bookmark: a learns it
    sync.merge(tmp_path, b, _values({"https://b.example/": ["B", ""]}, {}, {}, None), None, now=NOW + 10)
    r = sync.merge(tmp_path, a, _values({"https://a.example/": ["A", ""]}, {}, {}, None), None, now=NOW + 20)
    put, gone = syncdata.to_apply(r["state"]["bookmarks"], {"https://a.example/": ["A", ""]})
    assert gone == ["https://a.example/"] and put == {"https://b.example/": ["B", ""]}
    # nothing readable in the folder
    for path in tmp_path.iterdir():
        assert b"example" not in path.read_bytes() and b"secret" not in path.read_bytes(), path


def test_another_master_password_keeps_its_passwords_apart(tmp_path):
    _group, key = syncdata.new_group("correct horse battery")
    sync.merge(tmp_path, _computer(tmp_path, key, "aaaa"),
               _values(passwords={"https://a.example\nme": ["secret-a", NOW]}), os.urandom(32), now=NOW)
    r = sync.merge(tmp_path, _computer(tmp_path, key, "bbbb"),
                   _values(passwords={"https://b.example\nme": ["secret-b", NOW]}), os.urandom(32), now=NOW + 5)
    assert r["other_master"] == 1 and set(r["passwords"]) == {"https://b.example\nme"}


def test_a_computer_that_joins_takes_the_others_settings(tmp_path):
    _group, key = syncdata.new_group("correct horse battery")
    sync.merge(tmp_path, _computer(tmp_path, key, "aaaa"), _values(settings={"dark_mode": "on"}), None, now=NOW)
    joined = dict(_computer(tmp_path, key, "bbbb"), fresh=True)
    r = sync.merge(tmp_path, joined, _values(settings={"dark_mode": "off"}), None, now=NOW + 50)
    assert r["state"]["settings"]["dark_mode"][1] == "on" and r["local"]["fresh"] is False
    # from then on its own changes count
    r = sync.merge(tmp_path, r["local"], _values(settings={"dark_mode": "off"}), None, now=NOW + 60)
    assert r["state"]["settings"]["dark_mode"][1] == "off"


def test_history_left_out_keeps_what_the_others_have(tmp_path):
    """"Clear history when I.K.E. is closed": this computer's empty history clears nobody's."""
    _group, key = syncdata.new_group("correct horse battery")
    a = sync.merge(tmp_path, _computer(tmp_path, key, "aaaa"),
                   _values(history={"https://a.example/": ["A", NOW, 1]}), None, now=NOW)["local"]
    r = sync.merge(tmp_path, a, dict(_values(), history=None), None, now=NOW + 5)
    assert r["state"]["history"]["https://a.example/"][1] == ["A", NOW, 1]


def test_the_settings_of_one_computer_stay_on_it():
    for key in ("gpu_all", "last_lists_update", "urlbar_width_117", "sync_folder", "session", "download_dir",
                "newtab_bg", "battery_saver"):
        assert sync.local_setting(key), key
    for key in ("dark_mode", "shield_level", "search_engines", "toolbar_order", "history_keep_days", "language"):
        assert not sync.local_setting(key), key
    from ike.config import DEFAULTS
    assert sync.LOCAL_SETTINGS <= set(DEFAULTS)                   # no stale name


def test_in_the_browser_a_round_brings_another_computers_bookmark(run_ike, tmp_path):
    folder = tmp_path / "shared"
    folder.mkdir()
    out = run_ike(r'''
def steps(ike, qapp, out):
    import base64
    from pathlib import Path
    from ike import syncdata
    yield 500
    folder = Path(%r)
    out["joined"] = ike.sync.join(folder, "correct horse battery")
    ike.storage.add_bookmark("https://mine.example/", "Mine")
    ike.sync.run(quick=True)
    out["plain"] = any(b"mine.example" in p.read_bytes() for p in folder.iterdir())
    key = base64.b64decode(ike.sync.local["key"])
    syncdata.write_mine(folder, key, "otherpc", {"v": 1, "bookmarks": {
        "https://theirs.example/": [2_000_000_000, ["Theirs", ""]]}, "history": {}, "settings": {}})
    ike.sync.run()
    for _ in range(40):
        yield 100
        if ike.storage.is_bookmarked("https://theirs.example/"):
            break
    out["theirs"] = ike.storage.is_bookmarked("https://theirs.example/")
    out["state"] = ike.sync.describe()
    dlg = ike.show_settings(ike.windows[0])
    yield 300
    from PyQt6.QtWidgets import QLabel
    out["box"] = any(str(folder) in l.text() for l in dlg.findChildren(QLabel))
    dlg.close()
    ike.sync.leave()
    out["left"] = sorted(p.name for p in folder.iterdir())
''' % str(folder), timeout=90)
    assert out["joined"] == "" and not out["plain"], out
    assert out["theirs"] and out["box"] and str(folder) in out["state"], out
    assert out["left"] == ["ike-sync-otherpc.bin", "ike-sync.json"], out
