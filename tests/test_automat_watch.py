"""AUTOMAT's watch on where an error happens (the owner, 2026-12-01: "AUTOMAT must understand, during GitHub's tests,
the part that causes the error, and hand it to the AIs"): tests/automat_raised/sitecustomize.py records every
exception raised in I.K.E.'s own code during a test, caught or not, in the browsers a test starts too; a failing test's
report names those places (tests/conftest.py), and tools/autofix-context.py shows them to the AIs first.

The dry run of 2026-12-01 (every bench case, no AI): an error a try/except hid (qt-b5, qt-b6) and one before a crash
(python-p2) were found nowhere in the failure's text; the watch names each one first."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WATCH = ROOT / "tests" / "automat_raised"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


context = load(ROOT / "tools" / "autofix-context.py", "watch_autofix_context")


def test_a_hidden_error_in_a_started_python_leaves_its_place(tmp_path):
    """A browser started by a test (its own Python): an exception caught by a try/except is still written."""
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "hidden.py").write_text(
        "def run():\n    try:\n        return {}['gone']\n    except KeyError:\n        return None\n"
        "def fine():\n    try:\n        raise StopIteration\n    except StopIteration:\n        return 1\n")
    out = tmp_path / "raised.jsonl"
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(WATCH), str(tmp_path)]), AUTOMAT_RAISED=str(out),
               AUTOMAT_RAISED_ROOT=str(tmp_path))
    subprocess.run([sys.executable, "-c", "import ike.hidden as h; h.run(); h.run(); h.fine()"], env=env,
                   cwd=str(tmp_path), check=True)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert rows == [{"file": "ike/hidden.py", "line": 3, "function": "run", "error": "KeyError: 'gone'"}]   # once


def test_nothing_is_written_without_a_file_to_write_to(tmp_path):
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "x.py").write_text("try:\n    1 / 0\nexcept ZeroDivisionError:\n    pass\n")
    env = {k: v for k, v in os.environ.items() if k != "AUTOMAT_RAISED"}
    env.update(PYTHONPATH=os.pathsep.join([str(WATCH), str(tmp_path)]), AUTOMAT_RAISED_ROOT=str(tmp_path))
    subprocess.run([sys.executable, "-c", "import ike.x"], env=env, cwd=str(tmp_path), check=True)
    assert list(tmp_path.glob("*.jsonl")) == []


REPORT = """FAILED tests/test_resources.py::test_memory_pressure_suspends_the_oldest_tabs
E       AssertionError: {'sleeping': [False, False]}
tests/test_resources.py:182: AssertionError
---------------------- AUTOMAT: where the error happened -----------------------
Exceptions raised in I.K.E.'s own code during this test, caught or not (those that also come while tests pass are \
marked "normal" and come last):
  File "ike/tabmemory.py", line 346, in discard: AttributeError: type object 'LifecycleState' has no attribute 'Gone'
  File "ike/uistyle.py", line 427, in _is_menu: AttributeError: 'QPalette' object has no attribute 'inherits'  (normal)
----------------------------- Captured stderr call -----------------------------
  File "ike/app.py", line 10, in main
"""


def test_the_context_shows_the_watched_place_first_and_never_the_normal_ones():
    found = context.watched(REPORT, ROOT)
    assert found == [("ike/tabmemory.py", 346)]
    text, related = context.build(ROOT, REPORT, recent=False)
    assert related[0] == "ike/tabmemory.py" and "ike/uistyle.py" not in related
    assert text.index("ike/tabmemory.py") < text.index("tests/test_resources.py")
    assert "`inherits`" not in text                  # nor the names a normal error says are missing


def test_a_report_names_the_codes_own_errors_first_and_the_normal_ones_last():
    conftest = sys.modules.get("conftest") or load(ROOT / "tests" / "conftest.py", "watch_conftest")
    rows = [("ike/app.py", 9, "own", "FileNotFoundError: x.sock"),
            ("ike/uistyle.py", 427, "_is_menu", "AttributeError: no inherits"),
            ("ike/tabmemory.py", 346, "discard", "AttributeError: no Discarded"),
            ("ike/tabmemory.py", 346, "discard", "AttributeError: no Discarded")]
    # normal is the file, the function and the kind of error, whatever the line: the code that passed is not
    # the code that fails, and its lines are not the same
    normal = {conftest._usual(("ike/uistyle.py", 420, "_is_menu", "AttributeError: no inherits, another object"))}
    text = conftest.watch_report(rows, normal=normal)
    lines = [x for x in text.splitlines() if x.strip().startswith("File ")]
    assert [x.split('"')[1] for x in lines] == ["ike/tabmemory.py", "ike/app.py", "ike/uistyle.py"]
    assert lines[-1].endswith("(normal)") and not lines[0].endswith("(normal)")
    assert conftest.watch_report([]) == ""


def test_the_real_fix_keeps_the_watched_places_however_long_the_log():
    """The automatic fix reads the last lines of the failed step (tools/autofix-plan.py clean_log): the watch's
    places come first, each once, even when the failure's own output pushed them out."""
    plan = load(ROOT / "tools" / "autofix-plan.py", "watch_autofix_plan")
    place = '  File "ike/tabmemory.py", line 346, in discard: AttributeError: x'
    log = "\n".join(["##[group]Run python -m pytest"] + ["E   noise %d" % i for i in range(50)]
                    + ["---- AUTOMAT: where the error happened ----", "Exceptions raised in I.K.E.'s own code:",
                       place, place, "---- Captured stderr call ----"]
                    + ["E   later %d" % i for i in range(400)] + ["##[error]Process completed with exit code 1."])
    out = plan.clean_log(log)
    assert out.splitlines()[1] == place and out.count(place) == 1
    assert "later 399" in out and len(out) <= plan.LOG_BYTES + plan.WATCH_BYTES
    assert context.watched(out, ROOT) == [("ike/tabmemory.py", 346)]
    plain = plan.clean_log("##[group]Run x\nE   boom\n##[error]failed")          # no watch: as before
    assert plan.WATCH_TITLE not in plain and "E   boom" in plain
