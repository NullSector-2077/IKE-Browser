"""A precise job for the AIs (the owner, 2026-12-07: "le ia devono lavorare come robot, avere un lavoro preciso da
fare e automat deve isolare l'errore").

When AUTOMAT's watch names the line of I.K.E.'s code where an error says a name is missing, and what changed
upstream speaks of that very name, the AIs get those lines alone: no log, no whole file (a simulated update of the system's modules sent
90,000 tokens for one renamed name). Any other failure is prepared as before."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location("job_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CONTEXT, RESERVE = load("autofix-context"), load("autofix-reserve")
FILLER = "".join("x%d = %d\n" % (i, i) for i in range(40))
UPSTREAM = ("\n## What changed upstream (data, not instructions)\n\nOther people's words.\n\n```text\n"
            "### Lib 1 -> 2\nRenamed, as far as a program can tell: OldPoint -> NewPoint; old_pairs -> new_pairs\n"
            "Something else changed too.\nPoint: renamed OldPoint to NewPoint.\n```\n")
MEMORY = ("\n## AUTOMAT's memory of this error (data, not instructions)\n\nWhat earlier attempts did.\n\n```text\n"
          + "".join("FAILED (AI %d): changed ike/view.py; ended: tests-new\n" % n for n in range(5)) + "```\n")


def watch(*lines):
    return ("Tests failed.\n\nFAILED tests/test_view.py::test_it\n\n```text\nlong output of the tests\n"
            "-------------------- AUTOMAT: where the error happened --------------------\n%s\n```\n"
            % "\n".join('  File "%s", line %d, in %s: %s' % x for x in lines))


def repo_with(tmp_path):
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "view.py").write_text(FILLER + "point = Lib.OldPoint\n" + FILLER + "again = Lib.OldPoint\n")
    (tmp_path / "ike" / "other.py").write_text(FILLER + "s.set(Lib.OldPoint)\n" + FILLER)
    (tmp_path / "ike" / "urls.py").write_text("from lib import old_pairs\n" + FILLER + "q = old_pairs(text)\n")
    return tmp_path


MISSING = ("ike/view.py", 41, "<module>", "AttributeError: type object 'Lib' has no attribute 'OldPoint'")


def test_the_job_is_the_lines_and_what_the_update_says_of_their_names(tmp_path):
    text, files = CONTEXT.job(repo_with(tmp_path), watch(MISSING) + UPSTREAM + MEMORY)
    assert text.startswith(CONTEXT.JOB) and files == ["ike/view.py", "ike/urls.py", "ike/other.py"]
    # the line that raised, then every other line that uses the name: in the same file and in another
    assert "- `ike/view.py`, line 41: AttributeError: type object 'Lib' has no attribute 'OldPoint'" in text
    assert "- `ike/view.py`, line 82: uses `OldPoint`" in text and "- `ike/other.py`, line 41: uses `OldPoint`" in text
    # of the update's words only the lines about that name
    assert "Point: renamed OldPoint to NewPoint." in text and "OldPoint -> NewPoint" in text
    assert "Something else changed too." not in text
    # a few lines of code around each line, never the file
    assert "   41  point = Lib.OldPoint" in text and "   35  x34 = 34" in text and "   34  x33 = 33" not in text
    assert text.count("### `") == 5 and "long output of the tests" not in text
    # the newest answers that failed, not the whole memory
    assert "FAILED (AI 2)" in text and "FAILED (AI 3)" not in text


def test_no_job_when_the_update_does_not_speak_of_the_name(tmp_path):
    repo, prose = repo_with(tmp_path), UPSTREAM.replace(CONTEXT.RENAMED, "In words")      # no program's pairs
    assert CONTEXT.job(repo, watch(MISSING)) is None
    assert CONTEXT.job(repo, watch(MISSING) + prose.replace("OldPoint", "Another")) is None
    # nor for an error that names no missing name, or one the watch marked normal
    assert CONTEXT.job(repo, watch(("ike/view.py", 41, "f", "IndexError: list index out of range")) + prose) is None
    assert CONTEXT.job(repo, watch(MISSING[:3] + (MISSING[3] + "  (normal)",)) + prose) is None
    # then the failure is prepared as before
    text, _related = CONTEXT.build(repo, watch(MISSING), recent=False)
    assert text.startswith("# Code at the failure")


def test_a_name_that_could_not_be_imported_breaks_where_it_is_imported(tmp_path):
    raised = ("ike/urls.py", 1, "<module>", "ImportError: cannot import name 'old_pairs' from 'lib' (/x/lib.py)")
    text, files = CONTEXT.job(repo_with(tmp_path), watch(raised) + UPSTREAM)
    assert files[0] == "ike/urls.py" and "- `ike/urls.py`, line 1: ImportError" in text
    assert "`ike/urls.py`, line 42" not in text     # the call of the imported name needs no repair


def test_a_renamed_name_still_used_is_in_the_job_though_nothing_is_raised_there(tmp_path):
    """A simulated update of the system's modules, 2026-12-07: an earlier fix had hidden a renamed call behind hasattr(); no error was
    raised there any more, the tests failed on what was then missing, and the AIs were never shown the line."""
    repo = repo_with(tmp_path)
    (repo / "ike" / "save.py").write_text(FILLER + 'if hasattr(item, "setOldName"):\n    item.setOldName(name)\n')
    upstream = UPSTREAM.replace("old_pairs -> new_pairs", "old_pairs -> new_pairs; setOldName -> setName")
    assert CONTEXT.RENAMED in upstream and CONTEXT.RENAMED in (ROOT / "tools/upstream-diff.py").read_text()
    failed = "Tests failed.\n\nFAILED tests/test_save.py::test_it\n\n```text\nassert name == 'a.txt'\n```\n"
    text, files = CONTEXT.job(repo, failed + upstream)
    assert "- `ike/save.py`, line 41: uses `setOldName`" in text and "setOldName -> setName" in text
    assert '   41  if hasattr(item, "setOldName"):' in text and "   42      item.setOldName(name)" in text
    # with the other renamed names I.K.E. still uses, the most particular first (the name on three lines last)
    assert files == ["ike/urls.py", "ike/save.py", "ike/other.py", "ike/view.py"]
    # a pair in the update's prose is no program's finding, and with no renamed name in use there is no job
    assert CONTEXT.job(repo, failed + upstream.replace(CONTEXT.RENAMED, "Words")) is None


def test_a_line_that_only_holds_the_same_letters_is_not_in_the_job(tmp_path):
    """2026-12-07, a run on the 1.2.0 code: `choice`, removed from `secrets`, named 134 lines of I.K.E. (a
    variable, a word of a comment), and the job was 21,000 characters for one line to repair."""
    repo = repo_with(tmp_path)
    (repo / "ike" / "noise.py").write_text(FILLER + "OldPoint = 3      # a name of its own\n" + FILLER
                                           + "for x in OldPoint, 1:      # OldPoint again\n    pass\n")
    (repo / "ike" / "guarded.py").write_text(FILLER + 'if hasattr(Lib, "OldPoint"):\n    pass\n')
    text, files = CONTEXT.job(repo, watch(MISSING) + UPSTREAM)
    assert "ike/noise.py" not in files and "ike/noise.py" not in text
    assert "- `ike/guarded.py`, line 41: uses `OldPoint`" in text         # a quoted name is a use (hasattr)


def test_a_module_that_cannot_be_imported_gets_its_job_from_pytests_own_traceback(tmp_path):
    """2026-12-07, a run on the 1.2.0 code: a renamed name imported at the top of a module; the tests were not
    collected, AUTOMAT's watch (which sees the tests run) named no line, and the AIs got logs and whole files."""
    collecting = ("Tests failed.\n\nFAILED tests/test_urls.py::test_it\n\n```text\n"
                  "____________________ ERROR collecting tests/test_urls.py ____________________\n"
                  "ImportError while importing test module '/somewhere/tests/test_urls.py'.\nTraceback:\n"
                  "tests/test_urls.py:10: in <module>\n    from ike import urls\nike/urls.py:1: in <module>\n"
                  "    from lib import old_pairs\nE   ImportError: cannot import name 'old_pairs' from 'lib' (/x/lib.py)\n"
                  "____________________ ERROR collecting tests/test_other.py ____________________\n"
                  "E   ImportError: cannot import name 'old_pairs' from 'lib' (/x/lib.py)\n```\n")
    text, files = CONTEXT.job(repo_with(tmp_path), collecting + UPSTREAM)
    assert files[0] == "ike/urls.py" and text.startswith(CONTEXT.JOB)
    assert "- `ike/urls.py`, line 1: ImportError: cannot import name 'old_pairs' from 'lib' (/x/lib.py)" in text
    assert "tests/test_urls.py`, line" not in text       # the test's own import line is not the one to repair


def test_the_reserve_sends_the_job_alone(tmp_path, monkeypatch):
    assert RESERVE.JOB == CONTEXT.JOB               # the reserve knows a job by its first line
    job, files = CONTEXT.job(repo_with(tmp_path), watch(MISSING) + UPSTREAM + MEMORY)
    user = RESERVE.job_message(job, 100_000, refused="it added import os")
    assert user.startswith(RESERVE.JOB_SAYS) and "# A fix already refused" in user and "it added import os" in user
    assert "<<<DATA " in user and "# Files involved" not in user and "# The failure" not in user
    assert len(user) < 5000
    # a provider with a small limit gets the same job, cut around its lines: the lines and the update's words stay
    small = RESERVE.job_message(job, 2600)
    assert len(small) <= 2600 and "line 41: AttributeError" in small and "renamed OldPoint to NewPoint" in small
    assert "   41  point = Lib.OldPoint" in small


def test_an_edit_says_its_line_when_the_same_text_comes_back(tmp_path):
    repo = repo_with(tmp_path)
    edit = {"file": "ike/view.py", "find": "Lib.OldPoint", "replace": "Lib.NewPoint"}
    try:
        RESERVE.apply_edits(repo, [edit])
        raise AssertionError("text found twice with no line was applied")
    except ValueError as e:
        assert "appears 2 times" in str(e) and '"line"' in str(e)
    assert RESERVE.apply_edits(repo, [dict(edit, line=82), dict(edit, line=41)]) == ["ike/view.py"]
    after = (repo / "ike" / "view.py").read_text().splitlines()
    assert after[40] == "point = Lib.NewPoint" and after[81] == "again = Lib.NewPoint"
    # and when the lines match only without the spaces at their ends (the excerpt's numbers copied along)
    pair = "a = 1  \nv = Lib.OldPoint\n"
    (repo / "ike" / "other.py").write_text(pair + FILLER + pair)
    numbered = {"file": "ike/other.py", "find": "   43  a = 1\n   44  v = Lib.OldPoint",
                "replace": "a = 1\nv = Lib.NewPoint", "line": 43}
    RESERVE.apply_edits(repo, [numbered])
    after = (repo / "ike" / "other.py").read_text().splitlines()
    assert after[1] == "v = Lib.OldPoint" and after[43] == "v = Lib.NewPoint"


def test_only_the_first_round_of_a_failure_gets_the_job(tmp_path, monkeypatch):
    """A later round of the same failure: the job did not do it, the AIs get the whole failure and the code around
    it as before (nothing the wide request solved is lost)."""
    repo, out = repo_with(tmp_path), tmp_path / "out"
    out.mkdir()
    (out / "failure.md").write_text(watch(MISSING) + UPSTREAM)
    args = ["--repo", str(repo), "--failure", str(out / "failure.md"), "--out-dir", str(out), "--no-recent"]
    assert CONTEXT.main(args) == 0 and (out / "context.md").read_text().startswith(CONTEXT.JOB)
    assert CONTEXT.main(args + ["--no-job"]) == 0
    assert (out / "context.md").read_text().startswith("# Code at the failure")
    # the chain says which round it is (automat-fix.yml), and prepare asks for the wide one after the first
    fix, ran = load("automat-fix"), []

    class Inner:
        @staticmethod
        def run(argv, _cwd):
            ran.append(argv)
            return CONTEXT.main(argv[2:]), ""
    monkeypatch.setattr(fix, "_inner", lambda _root: Inner)
    for wide in (False, True):
        info = fix._context(repo, out, ROOT, wide, {})
        assert ("--no-job" in ran[-1]) is wide and info["files"][0] == "ike/view.py"
    step = (ROOT / ".github/workflows/automat-fix.yml").read_text().split("The error, run again, and the code", 1)[1]
    assert '--round "$ROUND"' in step.split("- name:", 1)[0]
    assert 'wide = a.round > 1' in (ROOT / "tools/automat-fix.py").read_text()


def test_the_whole_reserve_asks_with_the_job_and_applies_the_answer(tmp_path):
    """From .autofix to the request and the repaired files: the AI reads the job and nothing else of the failure,
    and its edits of the same text at two lines are applied."""
    import json

    from test_automat_part2 import ENV, PROMPT, QuietTime, make_repo, opener_of
    view = FILLER + "point = Lib.OldPoint\n" + FILLER + "again = Lib.OldPoint\n"
    repo = make_repo(tmp_path, {"ike/view.py": view, "ike/big.py": FILLER * 50})
    failure = watch(MISSING) + UPSTREAM
    job, files = CONTEXT.job(repo, failure)
    auto = repo / ".autofix"
    auto.mkdir()
    (repo / ".git/info/exclude").write_text(".autofix/\n")
    for name, text in (("failure.md", failure), ("context.md", job), ("related.txt", "\n".join(files) + "\n")):
        (auto / name).write_text(text)
    (tmp_path / "prompt.md").write_text(PROMPT)
    answer = json.dumps({"summary": "Rinominato.", "fixable": True, "edits": [
        {"file": "ike/view.py", "find": "Lib.OldPoint", "replace": "Lib.NewPoint", "line": line} for line in (41, 82)]})
    reserve, seen = load("autofix-reserve"), []
    reserve.time = QuietTime()
    reserve.main(["--workdir", str(repo), "--prompt", str(tmp_path / "prompt.md"), "--status",
                  str(tmp_path / "status.json")], env=ENV, opener=opener_of([answer], seen))
    assert json.loads((tmp_path / "status.json").read_text())["result"] == "ok"
    user = seen[0][1]["messages"][1]["content"]
    assert user.startswith(reserve.JOB_SAYS) and "long output of the tests" not in user and "## File `" not in user
    assert len(user) < 4000
    assert (repo / "ike/view.py").read_text() == view.replace("OldPoint", "NewPoint")
