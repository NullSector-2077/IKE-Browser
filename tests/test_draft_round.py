"""The draft round (2026-11-29): a draft of a Claude session's branch runs the tests of the files it changes;
the whole suite, the required check "tests", runs when it is ready, and AUTOMAT's branches always run it."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def load():
    spec = importlib.util.spec_from_file_location("test_select_tool", ROOT / "tools" / "test-select.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TESTS = {
    "tests/test_repair.py": "from ike import repair\n",
    "tests/test_dark_engine_hard.py": "from test_security import JS\n",
    "tests/test_fp.py": "SCRIPT = 'ike/resources/fingerprint.js'\n",
    "tests/test_tools.py": "load('automat-rules')\n",
    "tests/test_other.py": "x = 1\n",
    "tests/test_menus.py": "from ike.window import BrowserWindow\n",
    "tests/test_prefs.py": "from ike.settingsdialog import SettingsDialog\n",
}


def test_the_tests_of_the_changed_files():
    sel = load()
    assert sel.select(["ike/repair.py"], TESTS) == {"tests/test_repair.py"}
    # a part of a split class (1.2.1) brings the tests of the class's own module
    assert sel.select(["ike/windowtabs.py"], TESTS) == {"tests/test_menus.py"}
    assert sel.select(["ike/settingssearch.py"], TESTS) == {"tests/test_prefs.py"}
    assert sel.select(["ike/darkengine.js"], TESTS) == {"tests/test_dark_engine_hard.py"}      # by its name
    assert sel.select(["ike/resources/fingerprint.js"], TESTS) == {"tests/test_fp.py"}
    assert sel.select(["tools/automat-rules.py"], TESTS) == {"tests/test_tools.py"}
    assert sel.select(["tests/test_other.py"], TESTS) == {"tests/test_other.py"}
    assert sel.select(["README.md"], TESTS) == set()
    # what every test uses, or more than the share of the suite's time: every test
    for path in ("tests/conftest.py", "ike/app.py", "PKGBUILD", ".github/actions/ike-test-env/action.yml"):
        assert sel.select([path], TESTS) is None, path
    assert sel.select(["ike/repair.py"], TESTS, {"tests/test_repair.py": 900, "tests/test_other.py": 100}) is None


def test_the_whole_suite_decides_and_automats_branches_always_run_it():
    tests = (WORKFLOWS / "tests.yml").read_text("utf-8")
    draft = (WORKFLOWS / "draft-tests.yml").read_text("utf-8")
    cond = "!(github.event_name == 'pull_request' && github.event.pull_request.draft && startsWith(github.head_ref, 'claude/'))"
    # every job the others need, and the gate, skip only a draft of claude/*; ready_for_review starts the suite
    assert tests.count(cond) == 5 and "ready_for_review" in tests
    assert "if: ${{ always() && %s }}" % cond in tests
    # the draft round only for those drafts, under its own name, never the required check's
    assert "if: ${{ github.event.pull_request.draft && startsWith(github.head_ref, 'claude/') }}" in draft
    assert "name: draft tests" in draft and "\n    name: tests\n" not in draft
    assert "secrets." not in draft and "permissions:\n  contents: read" in draft


def test_the_draft_round_weighs_the_files_by_the_sources_own_durations(tmp_path):
    # 2026-12-01 (#338): the sources' own durations, the median of main's newest runs, else the shared ones
    import json
    sel = load()
    f = tmp_path / "t.json"
    f.write_text(json.dumps({"default": 1, "files": {"tests/test_a.py": 5},
                             "profiles": {"source": {"default": 1, "files": {"tests/test_a.py": 700}},
                                          "arch": {"default": 1, "files": {"tests/test_a.py": 9}}}}))
    assert sel.recorded_timings(f) == {"tests/test_a.py": 700.0}
    f.write_text(json.dumps({"default": 1, "files": {"tests/test_a.py": 5}}))
    assert sel.recorded_timings(f) == {"tests/test_a.py": 5.0}
    f.write_text("not json")
    assert sel.recorded_timings(f) == {} and sel.recorded_timings(tmp_path / "none.json") == {}
    real = sel.recorded_timings()
    assert len(real) > 150 and "tests/test_no_regression.py" in real
