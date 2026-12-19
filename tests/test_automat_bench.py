"""AUTOMAT's replay bench (the owner, 2026-12-01: test the free AIs for real, record their errors so that
they never repeat them, until the problem is solved): tools/automat-bench.py and automat-bench.yml.

The bench never says where the fix goes (AUTOMAT's own context tool finds it), never gives a drill's answer,
keeps the keys in one step whose only output is the patch, checks the patch with no key, and records every
attempt in AUTOMAT's memory under automation/bench/<case> (background work: real updates first)."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "automat-bench.yml"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bench = load("automat-bench")
mem = load("automat-memory")
quota = load("ai-quota")


def _drills_here():
    """True when this checkout holds the drills' own data (main). A drill's branch carries only its scenario's
    breaks, with what the shim needs (tools/automat-drill.py branch_data): the bench's cases are main's, so the
    tests that read them hold on main and say nothing on a drill's branch (2026-12-01: they failed there, and the
    drill's failure sent an AI to the bench's tool)."""
    return not (ROOT / "tools" / "automat-drill.active").is_file()


def _record(memory, case_id, outcome, provider, failure="E   AttributeError: x\nFAILED tests/test_a.py::t\n"):
    sig = mem.signature(failure)
    mem.note(memory, bench.component(case_id), sig, outcome, provider=provider, model="m")
    if outcome == "published":
        mem.merged(memory, bench.component(case_id))


def test_the_cases_are_the_drills_breaks_never_their_answers():
    if not _drills_here():
        return
    cases = bench.cases()
    ids = [c["id"] for c in cases]
    assert "python-p1" in ids and "qt-b1" in ids
    assert ids.index("python-p3") < ids.index("qt-b1")         # the Qt drill last (hints reached it, 2026-12-01)
    for c in cases:
        assert c["tests"] and all(t.startswith("tests/test_") for t in c["tests"])
        assert set(c) == {"id", "scenario", "break", "tests", "files", "difficulty"}     # no "expected", no notes
    assert all(bench.component(c["id"]).startswith("automation/bench/") for c in cases)
    # a simulated crate release needs the engine built again: only the drill's branch practises it (2026-12-03)
    assert not any(c["scenario"] == "rust" for c in cases)


def test_the_next_case_is_the_first_unsolved_with_the_fewest_attempts():
    if not _drills_here():
        return
    cases = bench.cases()
    memory = mem.empty()
    assert bench.pick(memory, cases)["id"] == "python-p1"
    _record(memory, "python-p1", "tests-failed", "Groq")
    assert bench.pick(memory, cases)["id"] == "python-p2"          # a hard case never starves the others
    _record(memory, "python-p1", "published", "Z.AI")
    assert bench.solved(memory, "python-p1") and not bench.solved(memory, "python-p2")
    assert bench.pick(memory, cases, "qt-b4")["id"] == "qt-b4"      # one asked for by hand
    for c in cases:
        _record(memory, c["id"], "published", "Groq")
    assert bench.pick(memory, cases) is None                         # every case solved: nothing to do


def test_an_ai_that_failed_a_case_is_not_asked_it_again_while_another_has_not():
    if not _drills_here():
        return
    case = bench.cases()[0]
    memory = mem.empty()
    names = ["Antigravity", "Groq", "Z.AI", "OpenRouter"]
    assert bench.provider(memory, case, names) == "Antigravity"
    _record(memory, case["id"], "guard-refused", "Antigravity")
    assert bench.provider(memory, case, names) == "Groq"
    _record(memory, case["id"], "tests-failed", "Groq")
    assert bench.provider(memory, case, names, default="Groq") == "Z.AI"
    assert bench.provider(memory, case, names, default="OpenRouter") == "OpenRouter"


def test_no_patch_is_told_apart_from_nobody_asked():
    assert bench.without_patch({"result": "quota", "no_provider": True})[0] == "not-asked"
    assert bench.without_patch(None)[0] == "not-asked"
    # tried and refused, then out of quota: an attempt all the same, its error kept (2026-12-02)
    tried = bench.without_patch({"result": "quota", "why": "the answer could not be applied: x"})
    assert tried[0] == "no-patch" and "could not be applied" in tried[1]
    assert bench.without_patch({"result": "none"})[0] == "no-patch"
    # the memory keeps the real reason of the last answer not kept, not the reserve's general message (2026-12-01)
    said = bench.without_patch({"result": "error", "message": "Le riserve non sono riuscite",
                                "why": "the answer could not be applied: the text to replace appears 0 times"})[1]
    assert "appears 0 times" in said and "riserve" not in said
    # no answer ever read (the provider's service failed, its time ran out): the provider's trouble, no failed attempt
    assert bench.without_patch({"result": "error", "message": "Le riserve non sono riuscite"})[0] == "not-asked"
    assert set(bench.OUTCOME) == set(bench.VERDICTS)
    assert all(o in mem.OUTCOMES for v, o in bench.OUTCOME.items() if v != "not-asked")
    assert bench.OUTCOME["solved"] == "published"                    # then "merged": the hint for the same error


def test_the_memory_keeps_the_real_error_not_the_harness():
    out = ("E           File \"tests/harness.py\", line 43, in _step\nE             wait = next(_gen)\n"
           "E         AttributeError: module 'platform' has no attribute 'python_version'\n"
           "FAILED tests/test_about_131.py::test_about_names_only_the_lists - AssertionError\n")
    said = bench._failed(out)
    assert said.startswith("AttributeError: module 'platform'") and "harness" not in said
    assert "tests/test_about_131.py" in said


def test_the_failure_is_what_the_logs_say_and_the_memory_is_data():
    if not _drills_here():
        return
    case = bench.cases()[0]
    text = bench.failure_text(case, "E   AttributeError: boom", "x: renamed a to b", "\n## AUTOMAT's memory\n")
    assert text.startswith("Tests failed after an update") and "FAILED " + case["tests"][0] in text
    assert "renamed a to b" in text and text.endswith("## AUTOMAT's memory\n")
    for c in bench.cases():                                          # nothing of where the fix goes
        assert not any(f in text for f in c["files"])


def test_the_scoreboard_says_who_solved_what():
    if not _drills_here():
        return
    memory = mem.empty()
    _record(memory, "python-p1", "tests-failed", "Groq")
    _record(memory, "python-p1", "published", "Z.AI")
    board = bench.report(memory, bench.cases())
    assert "| python-p1 | easy | 2 | **risolto** | Z.AI / m (tentativo 2) |" in board
    assert "| python-p2 | medium | 0 | non ancora provato | - |" in board
    assert "Groq / m: prove fallite" in board and board.rstrip().endswith("<!-- automat-bench -->")


def test_the_bench_is_background_work_that_asks_whenever_no_real_work_or_release_waits():
    limits = quota.load_limits()
    assert quota.priority_of("automation/bench/python-p1", limits) == quota.BACKGROUND
    assert quota.Budget(limits, None, "automation/bench/python-p1").allows("Groq", 2000) == (True, "")
    waits = quota.Budget(limits, None, "automation/bench/python-p1", pending=["automation/update/pyqt6"])
    assert "paused for real updates first" in waits.allows("Groq", 2000)[1]
    release = quota.Budget(limits, None, "automation/bench/python-p1", release="a new release is in preparation")
    assert "paused for the release first" in release.allows("Groq", 2000)[1]


def _jobs(text):
    """The workflow's jobs as text, by name (no YAML library: the test environment has none)."""
    body = text.split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([a-z][\w-]*):\n", body, flags=re.M)
    return {parts[k]: parts[k + 1] for k in range(1, len(parts) - 1, 2)}


def _steps(job):
    """The job's steps as text, each with its name."""
    out = {}
    for chunk in re.split(r"^      - ", job, flags=re.M)[1:]:
        m = re.search(r"name: (.+)", chunk)
        out[m.group(1).strip() if m else chunk.split("\n", 1)[0]] = chunk
    return out


def test_the_keys_are_in_one_step_whose_only_output_is_the_patch():
    text = WORKFLOW.read_text()
    assert re.search(r'cron: "\d+ \* \* \* \*"', text)                              # one attempt an hour
    jobs = _jobs(text)
    assert set(jobs) == {"pick", "ask", "check", "record"}
    keyed = {n: st for n, st in _steps(jobs["ask"]).items() if re.search(r"secrets\.\w+ *}}", st)}
    assert list(keyed) == ["The AI's answer"]
    step = keyed["The AI's answer"]
    assert "pytest" not in step and "automat-bench.py check" not in step
    assert "--simple" in step and "automat-rules.py" in step and "AUTOFIX_UNAVAILABLE" in step   # one AI a job
    assert "matrix.provider" in jobs["ask"] and "matrix.provider" in jobs["check"]   # every AI at once
    assert not re.search(r"secrets\.\w+ *}}", jobs["pick"])                          # it only sees which exist
    for name in ("check", "record"):                    # no key where the AI's code runs, or where it is recorded
        assert "secrets." not in jobs[name]
    assert "permissions:\n      contents: read\n" in jobs["ask"] and "permissions:\n      contents: read\n" in jobs["check"]
    assert "contents: write" in jobs["record"] and "issues: write" in jobs["record"]
    assert "refs/heads/automat/memory" in text and "HEAD:refs/heads/main" not in text
    assert "gh pr" not in text and "pulls" not in text                # never a pull request, never a merge


def test_real_faults_are_cases_and_their_fix_is_never_told():
    """The owner, 2026-12-01: the useful real faults too. A real fault is listed only after its tests failed
    before its fix and the fix passed I.K.E.'s rules (automat-bench.py verify); the fix is a commit, never shown."""
    if not _drills_here():
        return
    data = json.loads((ROOT / "tools" / "automat-bench.json").read_text("utf-8"))
    real = [c for c in bench.cases() if c["scenario"] == bench.REAL]
    assert len(real) == len(data["real"]) >= 1
    ids = [c["id"] for c in bench.cases()]
    assert all(ids.index(c["id"]) < ids.index("qt-b1") for c in real)            # before the Qt drill
    for c in real:
        assert re.fullmatch(r"[0-9a-f]{40}", c["break"]) and c["files"]
        text = bench.failure_text(c, "E   AssertionError: x", "", "")
        assert text.startswith("Tests failed on main") and c["break"] not in text
        assert not any(f in text for f in c["files"])


def test_a_new_release_goes_first_and_the_bench_starts_again_once_it_is_published():
    """The owner, 2026-12-01: the bench follows AUTOMAT's rules, a new release first; once signed it starts again."""
    def api(latest="v1.1.37", files=(), fail=False, head="automation/update/qt-6.12"):
        def call(path):
            if fail:
                raise RuntimeError("gh api: 502")
            if path.endswith("/releases/latest"):
                return {"tag_name": latest}
            if "/pulls?" in path:
                return [{"number": 7, "head": {"ref": head}}]
            if path.endswith("/pulls/7/files?per_page=100"):
                return [{"filename": f} for f in files]
            raise AssertionError(path)
        return call
    assert quota.release_work("o/r", api(), "1.1.37") == ""                                   # nothing: it runs
    assert "signature" in quota.release_work("o/r", api(), "1.1.38")                          # merged, not signed
    assert quota.release_work("o/r", api("v1.1.38"), "1.1.38") == ""                          # signed: it runs again
    assert "#7" in quota.release_work("o/r", api(files=("ike/__init__.py",)), "1.1.37")       # in preparation
    assert quota.release_work("o/r", api(files=("ike/app.py",)), "1.1.37") == ""
    # a drill's simulated update raises the version on its own branch: it is the background, not a release
    assert quota.release_work("o/r", api(files=("ike/__init__.py",), head="automation/update/drill-rust"), "1.1.37") == ""
    assert quota.release_work("o/r", api(fail=True), "1.1.37")                                # unread: it waits
    step = _steps(_jobs(WORKFLOW.read_text())["pick"])
    assert "ai-quota.py release" in step["A release in progress"] and "release-why" in step["The case"]


def test_a_round_records_every_ai_and_starts_the_next_at_once(tmp_path):
    """The simple chain (the owner, 2026-12-01): every free AI on the error at once; each answer is recorded with
    its error, and when nobody solved it the next round starts at once, reading what they all got wrong."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    answers, verdicts = tmp_path / "answers", tmp_path / "verdicts"
    for name, verdict, outcome in (("Groq", "tests-new", "tests-failed"), ("Z.AI", "not-asked", ""),
                                   ("Kilo", "", "")):
        (answers / ("bench-" + name)).mkdir(parents=True)
        (answers / ("bench-" + name) / "failure-core.md").write_text("E   AttributeError: x\nFAILED tests/test_a.py::t\n")
        (answers / ("bench-" + name) / "reserve.json").write_text(json.dumps({"model": name + " / m"}))
        if verdict:                     # Kilo's verdict is missing: AUTOMAT's own check did not finish
            (verdicts / ("verdict-" + name)).mkdir(parents=True)
            (verdicts / ("verdict-" + name) / "verdict.json").write_text(json.dumps(
                {"verdict": verdict, "outcome": outcome, "detail": "AttributeError: still", "files": ["ike/a.py"]}))
    out = bench.record_round(memory, None, "python-p1", answers, verdicts, ["Groq", "Z.AI", "Kilo"])
    assert out["next"] == "again" and len(out["lines"]) == 3
    rows = [r for k, v in json.loads(memory.read_text())["attempts"].items() for r in v]
    # Z.AI was not asked; Kilo's attempt is AUTOMAT's fault, never counted against it (the owner, 2026-12-07)
    assert [(r["provider"], r["outcome"]) for r in rows] == [("Groq", "tests-failed")]
    (verdicts / "verdict-Groq" / "verdict.json").write_text(json.dumps(
        {"verdict": "solved", "outcome": "published", "detail": "", "files": ["ike/a.py"]}))
    assert bench.record_round(memory, None, "python-p1", answers, verdicts, ["Groq"])["next"] == "again"  # next case
    assert bench.solved(json.loads(memory.read_text()), "python-p1")


def test_a_rounds_answers_never_close_each_other_and_the_chosen_one_is_credited(tmp_path):
    """2026-12-07, PR #540: five answers passed the judge; noted one after another, each closed the one before it as
    "tests-failed", the fix that was pushed included (its patch then refused as "already failed"), the row of
    failures counted five, and the merge would have credited the last noted. The chosen answer is "published" and
    noted last, the others that passed are "candidate", and each record keeps what the judge proved of it."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    answers, verdicts = tmp_path / "answers", tmp_path / "verdicts"
    for name, verdict, size in (("Antigravity", "untested", 4), ("Groq", "no-effect", 1), ("Kilo", "untested", 2),
                                ("OpenCode", "untested", 2)):
        (answers / ("bench-" + name)).mkdir(parents=True)
        (answers / ("bench-" + name) / "failure-core.md").write_text("error: cmake 3.5\n")
        (answers / ("bench-" + name) / "reserve.json").write_text(json.dumps({"model": name + " / m"}))
        (answers / ("bench-" + name) / "fix.patch").write_text("+x = '%s'\n" % name)
        (verdicts / ("verdict-" + name)).mkdir(parents=True)
        (verdicts / ("verdict-" + name) / "verdict.json").write_text(json.dumps(
            {"verdict": verdict, "outcome": bench.OUTCOME[verdict], "files": ["tools/b.sh"], "size": size,
             "effect": "same" if name in ("Antigravity", "OpenCode") else name}))
    names = ["Antigravity", "Groq", "Kilo", "OpenCode"]
    bench.record_round(memory, None, "", answers, verdicts, names, component_="automation/autofix-main")
    data = json.loads(memory.read_text())
    rows = {r["provider"]: (r["outcome"], r.get("proof")) for v in data["attempts"].values() for r in v}
    assert rows == {"Antigravity": ("candidate", "untested"), "Groq": ("ineffective", "no-effect"),
                    "Kilo": ("candidate", "untested"), "OpenCode": ("published", "untested")}
    assert data["streak"]["automation/autofix-main"]["n"] == 1             # Groq's useless answer alone failed
    sig = next(iter(data["attempts"])).split("@", 1)[1]
    assert mem.tried_hashes(data, "automation/autofix-main", sig) == [mem.patch_hash("+x = 'Groq'\n")]
    mem.merged(data, "automation/autofix-main")
    assert [r["provider"] for v in data["attempts"].values() for r in v if r["outcome"] == "merged"] == ["OpenCode"]


@pytest.mark.parametrize("workflow, file", [("Daily maintenance candidate", "daily-maintenance.yml"),
                                            ("Translation engine files", "translate-engine.yml")])
def test_a_merged_fix_is_proven_by_what_ran_never_assumed(tmp_path, workflow, file):
    """2026-12-07, PR #540: a fix no test can judge (a build) is neither a success nor a failure when it merges. Its
    merge waits for the failed job on its own commit where that job can run there (tools/automerge.py); in the
    memory it is "pending" until that job passes on main after the merge (settle), and "failed" when the same error
    is attempted again in that job or on its branch: its patch is never offered again and the next round repairs
    it. The audit of the judge (2026-12-07): only then, proven, is it a hint ("SOLVED BEFORE"); what the judge saw
    on its copy is no verification; and a like error of another build is no failure of it."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    failure = "# Failure to fix\n- Workflow: %s\n\n## Job `candidate (x, y)` (failed step: Make)\n\nerror: cmake 3.5\n" % workflow
    answers, verdicts = tmp_path / "answers" / "bench-Kilo", tmp_path / "verdicts" / "verdict-Kilo"
    for folder in (answers, verdicts):
        folder.mkdir(parents=True)
    (answers / "failure-core.md").write_text("the copy's own words\n")
    (tmp_path / "failure.md").write_text(failure)                       # the plan's failure names the run
    (answers / "fix.patch").write_text("+cmake 3.10\n")
    (verdicts / "verdict.json").write_text(json.dumps({"verdict": "solved", "outcome": "published", "files": ["b.sh"]}))
    component = "automation/update/x"
    bench.record_round(memory, None, "", tmp_path / "answers", tmp_path / "verdicts", ["Kilo"], component_=component,
                       failure=tmp_path / "failure.md")
    data = json.loads(memory.read_text())
    mem.merged(data, component)
    (record,) = [r for v in data["attempts"].values() for r in v]
    assert record["verify"] == ["%s|candidate (x, y)" % file] and record["verified"] == "pending"
    sig = record["sig"]
    assert "SOLVED BEFORE" not in mem.prompt_section(data, "automation/autofix-main", sig)     # solved on its copy only
    job, after = record["verify"][0], "9999-01-01T00:00:00Z"
    assert mem.pending_jobs(data) == [job]
    # shown at the signature as still to be proven (the audit of 2026-12-07: no negative result left out)
    notice = load("release-notice")
    assert notice.unproven_lines(mem.unproven(data)) == ["automation/update/x: in attesa che passi su main: " + job]
    assert mem.unproven(data, "9999-01-01T00:00:00Z") == []                # merged before the last version
    shown = notice._still_running({"unproven": notice.unproven_lines(mem.unproven(data))})
    assert "### Correzioni unite non ancora dimostrate" in shown
    assert mem.settle(data, {}) == 0 and mem.settle(data, {job: ("failure", after)}) == 0
    assert mem.settle(data, {job: ("success", "2000-01-01T00:00:00Z")}) == 0     # a run older than the merge
    proven = json.loads(json.dumps(data))
    assert mem.settle(proven, {job: ("success", after)}) == 1 and record["verified"] == "pending"
    assert [r["verified"] for v in proven["attempts"].values() for r in v] == ["proven"]
    assert "SOLVED BEFORE" in mem.prompt_section(proven, "automation/autofix-main", sig)
    # the same error attempted again before any proof: an exercise only replays it, and the same words in another
    # build's job are a like error, not this one
    mem.note(data, "automation/bench/real-x", sig, "tests-failed", provider="Groq", model="m", jobs=[job])
    mem.note(data, "automation/update/y", sig, "candidate", provider="Groq", model="m", jobs=[file + "|other"])
    assert record["verified"] == "pending"
    mem.note(data, "automation/autofix-main", sig, "candidate", provider="Groq", model="m", jobs=[job])
    assert record["verified"] == "failed" and mem.pending_jobs(data) == []
    assert "**FALLITA**" in notice.unproven_lines(mem.unproven(data))[0]
    assert mem.tried_hashes(data, component, sig) == [mem.patch_hash("+cmake 3.10\n")]
    assert "came back after it was merged" in mem.prompt_section(data, component, sig)
    assert not data["solved"]                                                   # never a hint


def test_a_fix_of_failing_tests_is_verified_by_the_whole_run_and_kept_until_then(tmp_path):
    """Which job runs a test changes from run to run (Tests' shards are balanced by their durations): a failure
    that names failing tests is verified by its workflow's whole run on main. A published or pending record is never
    dropped for size while another can be, and a published fix that took a part of the failure away, from which the
    next round went on, is partial: no failure, no solution."""
    rules = load("automat-rules")
    failure = "- Workflow: Tests\n\n## Job `tests shard 3/8`\n\nFAILED tests/test_a.py::t - x\n"
    assert rules.failed_jobs(failure, ROOT / ".github" / "workflows") == [("tests.yml", "")]
    memory = mem.empty()
    mem.note(memory, "automation/update/x", "s1", "published", provider="Groq", model="m", jobs=["tests.yml|"])
    mem.merged(memory, "automation/update/x")
    assert mem.settle(memory, {"tests.yml|": ("success", "9999-01-01T00:00:00Z")}) == 1
    mem.note(memory, "automation/update/p", "s3", "published", provider="Z.AI", model="m", proof="progress")
    mem.note(memory, "automation/update/p", "s4", "no-fix", provider="Groq", model="m")
    first = memory["attempts"]["automation/update/p@s3"][0]
    assert first["outcome"] == "partial" and not mem.failed(first) and memory["streak"]["automation/update/p"]["n"] == 1
    keep = mem.empty()
    mem.note(keep, "automation/update/open", "s5", "published", provider="Groq", model="m", jobs=["tests.yml|"])
    mem.merged(keep, "automation/update/open")
    mem.note(keep, "automation/update/open2", "s6", "published", provider="Groq", model="m")
    for n in range(mem.MAX_KEYS + 3):
        mem.note(keep, "automation/update/k%d" % n, "s", "no-fix", provider="Groq", model="m")
    assert {"automation/update/open@s5", "automation/update/open2@s6"} <= set(keep["attempts"])
    assert len(keep["attempts"]) == mem.MAX_KEYS


def test_an_exercises_solution_is_never_a_hint():
    """2026-12-02: a bench round's fix came back to the AIs as "SOLVED BEFORE", and the bench and the drills share
    their breaks: an exercise's answer would be the next one's. Its solution is recorded as solved, never as a hint;
    a real fix's solution still is."""
    memory = mem.empty()
    failure = "E   AttributeError: x\nFAILED tests/test_a.py::t\n"
    sig = mem.signature(failure)
    for component in ("automation/bench/python-p1", "automation/update/drill-python"):
        mem.note(memory, component, sig, "published", provider="Groq", model="m", summary="the answer")
        mem.merged(memory, component)
    assert not memory["solved"].get(sig) and "SOLVED BEFORE" not in mem.prompt_section(memory, "automation/x", sig)
    assert bench.solved(memory, "python-p1")                                  # the scoreboard still knows it
    memory["solved"][sig] = [{"component": "automation/bench/old", "summary": "an old answer", "files": []}]
    assert "an old answer" not in mem.prompt_section(memory, "automation/update/drill-python", sig)
    mem.note(memory, "automation/update/crates", sig, "published", provider="Groq", model="m", summary="real",
             jobs=["tests.yml|"])
    mem.merged(memory, "automation/update/crates")
    mem.settle(memory, {"tests.yml|": ("success", "9999-01-01T00:00:00Z")})          # proven: then a hint
    assert "SOLVED BEFORE" in mem.prompt_section(memory, "automation/update/drill-python", sig)   # a real one: a hint


def test_a_job_asks_its_own_provider_whoever_the_round_names(capsys):
    """2026-12-06: a round started by hand for one provider alone listed nobody else as "the others", so its job
    asked Antigravity first and recorded that answer as that provider's. The others are the registry's, not the
    round's."""
    assert bench.main(["others", "--provider", "Kilo"]) == 0
    others = capsys.readouterr().out.strip().split(",")
    names = list(load("ai-providers").all_names())
    assert "Kilo" in names and others == [n for n in names if n != "Kilo"] and "Antigravity" in others
    line = 'automat-bench.py others --provider "$PROVIDER" > "$RUNNER_TEMP/unavailable"'
    for workflow in (WORKFLOW, WORKFLOW.with_name("automat-fix.yml")):
        assert workflow.read_text().count(line) == 1, workflow.name


def test_the_bench_runs_during_a_release_only_by_hand_when_the_owner_allowed_it():
    """The owner's rule (2026-12-01): the bench waits while a release is prepared or unsigned. On 2026-12-02 the owner
    allowed the bench to run anyway that night; a run started by hand with during_release=yes does, and hands it on
    to its next round. A scheduled run never does."""
    text = WORKFLOW.read_text()
    assert "github.event_name == 'workflow_dispatch' && github.event.inputs.during_release" in text
    assert '[ "$DURING_RELEASE" != "yes" ]' in text and 'inputs[during_release]' in text
    # a round that already waits is the next one: a new one would take its place in the queue
    step = text[text.index("- name: The next round at once"):]
    assert step.index("a round already waits") < step.index("/dispatches") and '.id != $GITHUB_RUN_ID' in step


def test_the_memory_says_the_tests_error_not_a_line_of_the_watch():
    """2026-12-02: the memory read "weather.py: FileNotFoundError" (a normal exception of AUTOMAT's watch, printed
    last) for a fix that had broken another test; the next AI was told the wrong reason."""
    out = ("E   AssertionError: {'sleeping': [False]}\nFAILED tests/test_resources.py::test_x - AssertionError\n"
           '  File "ike/weather.py", line 218, in __init__: FileNotFoundError: [Errno 2] No such file\n')
    said = bench._failed(out)
    assert "weather" not in said and "sleeping" in said and "test_resources" in said
    # nor a line of pytest's summary (2026-12-07: the last one that names an error, the same for every answer)
    said = bench._failed("E   TypeError: the real one\nFAILED tests/test_a.py::test_a - AssertionError: a\n"
                         "FAILED tests/test_z.py::test_z - AssertionError: z\n")
    assert said == "TypeError: the real one; FAILED tests/test_a.py::test_a - AssertionError: a"
