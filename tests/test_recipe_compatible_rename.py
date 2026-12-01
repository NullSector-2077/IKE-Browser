"""The renamed-symbol recipe keeps both releases working (the drill, 2026-11-28).

A plain rename (recentlyAudible -> isRecentlyAudible) passed the new Qt's tests and broke today's Qt on Arch Linux
and a test that stubs the old name; the AIs then undid it. In Python the recipe now reads the old name when the
object has it and the new one otherwise."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    spec = importlib.util.spec_from_file_location("rcr", ROOT / "tools" / "automat-recipes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SOURCE = '''from PyQt6.QtWebEngineCore import QWebEnginePage


def title(view):
    prefix = "💤 "
    if view.page().recentlyAudible():
        prefix = "🔊 "
    return prefix
'''


class Old:
    def recentlyAudible(self):
        return True


class New:
    def isRecentlyAudible(self):
        return True


def test_both_releases_work_after_the_recipe():
    recipes = load()
    out = recipes.compatible_python(SOURCE, "recentlyAudible", "isRecentlyAudible")
    assert 'hasattr(view.page(), "recentlyAudible")' in out and "💤" in out
    for page in (Old(), New()):
        space = {}
        exec(compile(out.replace("from PyQt6.QtWebEngineCore import QWebEnginePage\n", ""), "x", "exec"), space)
        view = type("V", (), {"page": lambda self, p=page: p})()
        assert space["title"](view) == "🔊 "
    # an imported or bare name is renamed; a text that does not parse or does not use it: None
    assert recipes.compatible_python("from j import serialise\nx = serialise(1)\n", "serialise", "serialize") == \
        "from j import serialize\nx = serialize(1)\n"
    assert recipes.compatible_python("def (:\n", "a", "b") is None
    assert recipes.compatible_python("x = 1\n", "a", "b") is None


# --- upstream-renames (2026-11-29): every rename the upstream notes declare, the silent ones too -----------

SILENT = '''from PyQt6.QtWebEngineCore import QWebEnginePage


def sleep(page, msg):
    try:                                     # a renamed enum member here fails silently
        page.setLifecycleState(QWebEnginePage.LifecycleState.Discarded)
    except AttributeError:
        pass
    Discarded = 3                            # a bare name of the same spelling is not the enum's
    return msg.serialise(serial=1), Discarded
'''


def test_the_upstream_pairs_are_the_sure_ones():
    rec = load()
    up = {"changes": [{"renames": [["Discarded", "Evicted"], ["serialise", "serialize"], ["a", "b"]]},
                      {"renames": [["twice", "one"], ["twice", "other"], ["same", "same"], "junk"]}]}
    assert rec.upstream_pairs(up) == [("Discarded", "Evicted"), ("serialise", "serialize")]
    assert rec.upstream_pairs({}) == [] and rec.upstream_pairs(None) == []


def test_every_declared_rename_is_read_from_both_releases_once(tmp_path):
    rec = load()
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "sleep.py").write_text(SILENT)
    (tmp_path / "ike" / "other.py").write_text("x = 1\n")
    up = {"changes": [{"renames": [["Discarded", "Evicted"], ["serialise", "serialize"]]}]}
    files, summary = rec.upstream_renamed(up, tmp_path, ["ike/sleep.py", "ike/other.py"])
    assert files == ["ike/sleep.py"] and "Discarded (ora Evicted)" in summary and "serialise" in summary
    text = (tmp_path / "ike" / "sleep.py").read_text()
    assert ('(QWebEnginePage.LifecycleState.Discarded if hasattr(QWebEnginePage.LifecycleState, "Discarded") '
            'else QWebEnginePage.LifecycleState.Evicted)') in text
    assert '(msg.serialise if hasattr(msg, "serialise") else msg.serialize)(serial=1)' in text
    assert "    Discarded = 3" in text and "return" in text            # a bare name stays as it is
    compile(text, "sleep.py", "exec")
    # with both releases: the old name where it is, the new one where it is not
    ns = {}
    exec(compile(text.replace("from PyQt6.QtWebEngineCore import QWebEnginePage\n", ""), "s", "exec"), ns)

    class State:
        Evicted = "evicted"                  # the new release only

    class Page:
        LifecycleState = State

        def setLifecycleState(self, state):
            self.state = state

    class New:
        def serialize(self, serial):
            return "new %d" % serial

    class Old:
        def serialise(self, serial):
            return "old %d" % serial
    ns["QWebEnginePage"] = Page
    page = Page()
    assert ns["sleep"](page, New()) == ("new 1", 3) and page.state == "evicted"
    assert ns["sleep"](page, Old())[0] == "old 1"
    # applied a second time it changes nothing
    assert rec.upstream_renamed(up, tmp_path, ["ike/sleep.py"]) is None
    assert rec.compatible_attrs(text, [("serialise", "serialize")]) is None or \
        rec.compatible_attrs(text, [("serialise", "serialize")]) == text


def test_the_drills_notes_reach_the_silent_breaks_never_a_protected_module(tmp_path):
    """The Qt drill's six breaks: its notes declare five renames; the recipe reads four of them in the ordinary
    modules (B1, B2, B5, B6), leaves the protected webview.py (B4) to an AI under the static guard, and B3 (a
    callback become a signal) is no rename."""
    import json
    import shutil
    rec = load()
    spec = importlib.util.spec_from_file_location("ud", ROOT / "tools" / "upstream-diff.py")
    ud = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ud)
    spec = importlib.util.spec_from_file_location("fg", ROOT / "tools" / "fix-guard.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    scenarios = json.loads((ROOT / "tools" / "automat-drill.json").read_text())["scenarios"]
    if "qt" not in scenarios or "notes" not in scenarios["qt"]:
        # another drill's branch (2026-12-01, the drill "python") holds only its own breaks: main's copy, if there
        import subprocess
        out = subprocess.run(["git", "-C", str(ROOT), "show", "origin/main:tools/automat-drill.json"],
                             capture_output=True, text=True)
        scenarios = json.loads(out.stdout)["scenarios"] if out.returncode == 0 and out.stdout.strip() else {}
        if "qt" not in scenarios:
            return                                  # main runs it
    notes = "\n".join(scenarios["qt"]["notes"])
    pairs = ud.rename_pairs([], notes)
    assert len(pairs) == 5 and ("toggleOn", "isToggleOn") in pairs
    shutil.copytree(ROOT / "ike", tmp_path / "ike", ignore=shutil.ignore_patterns("__pycache__", "resources"))
    files = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "ike").glob("*.py"))
    files = [f for f in files if guard.tier(f) == ""]
    assert "ike/webview.py" not in files
    got = rec.upstream_renamed({"changes": [{"renames": [list(p) for p in pairs]}]}, tmp_path, files)
    assert got, "no file of I.K.E. uses a renamed name any more: the drill's scenario needs a look"
    for name in got[0]:
        text = (tmp_path / name).read_text()
        compile(text, name, "exec")
        for old, _new in pairs:
            word = re.compile(r"\.%s\b" % re.escape(old))      # the attribute itself, not recentlyAudibleChanged
            for line in text.splitlines():
                assert not (word.search(line) and "hasattr" not in line), (name, line)
    assert (tmp_path / "ike" / "webview.py").read_text() == (ROOT / "ike" / "webview.py").read_text()


def test_at_most_five_files_an_attempt_the_named_ones_first(tmp_path):
    """The drill of 2026-11-30: the recipe read eight files and the patch checker refused it (at most five an
    attempt). It now takes five, the files the failure names first; the next attempt takes the rest."""
    rec = load()
    assert rec.MAX_RECIPE_FILES == 5
    (tmp_path / "ike").mkdir()
    names = ["ike/m%d.py" % i for i in range(8)]
    for n in names:
        (tmp_path / n).write_text("def f(m):\n    return m.serialise()\n")
    up = {"changes": [{"renames": [["serialise", "serialize"]]}]}
    order = ["ike/m7.py", "ike/m6.py"] + names[:6]
    first, _ = rec.upstream_renamed(up, tmp_path, order)
    assert len(first) == 5 and {"ike/m7.py", "ike/m6.py"} <= set(first)
    second, _ = rec.upstream_renamed(up, tmp_path, order)
    assert len(second) == 3 and not set(first) & set(second)
    assert rec.upstream_renamed(up, tmp_path, order) is None
    wf = (ROOT / ".github" / "workflows" / "autofix.yml").read_text()
    assert "remembered-fix|upstream-renames|renamed-symbol|re-anchor)" in wf    # the workflow keeps its fix
