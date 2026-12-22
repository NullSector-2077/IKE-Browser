"""The automation around updates and fixes (no browser, no network).

- tools/autofix-plan.py: which failures are fixed, where the fix goes, the
  limit of attempts, forks and the standby branches left alone;
- tools/automation-health.py: the problems the weekly check reports;
- tools/prepare-maintenance.py: a CHANGELOG line of an automatic fix, a
  version not yet released kept;
- the workflows: the agent's job has no write permission and is the only one
  with the API key, nothing runs code of forks, the tools come from main.
"""

import datetime as dt
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


plan_tool = load("autofix-plan")
health = load("automation-health")


def git(repo, *args, stdin=None):
    return subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True,
                          text=True, check=True).stdout


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    files = {
        "ike/window.py": "def width():\n    return 10\n",
        "ike/__init__.py": '__version__ = "1.1.10"\n',
        "ike/blocker.py": "BLOCK = True\n",
        "ike/updater.py": "CHECK = True\n",
        "tests/test_window.py": "def test_width():\n    assert 1\n    assert 2\n",
        "tests/conftest.py": "",
        "tools/check-components.py": "X = 1\n",
        "docs/MAINTENANCE.md": "# Maintenance\n",
        "PKGBUILD": "pkgver=1.1.10\n",
        "data/update.json": "{}\n",
        ".github/workflows/tests.yml": "name: Tests\n",
        "ike-adblock/src/lib.rs": "// engine\n",
    }
    for rel, text in files.items():
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(r.parent, "init", "-q", str(r))
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    return r


# --- the plan ------------------------------------------------------------------

def failed_run(name="Tests", branch="main", **kw):
    run = {"name": name, "head_branch": branch, "conclusion": "failure", "head_sha": "abc",
           "head_repository": {"full_name": "o/r"}, "_repo": "o/r", "_tip": "abc",
           "_main_tip": "main1", "_attempts": 0}
    run.update(kw)
    return run


def job(name):
    return {"name": name, "conclusion": "failure"}


def test_plan_tests_failing_on_main_get_a_fix_branch():
    p = plan_tool.decide(failed_run(), [job("tests")], "")
    assert p["action"] == "fix" and p["kind"] == "main"
    assert p["push_branch"] == "automation/autofix-main" and p["checkout"] == "main1" and p["attempt"] == "1"



def test_plan_stops_after_two_attempts():
    # no cap a day since 2026-12-03 (the owner): the free providers' quotas are the only limit
    p = plan_tool.decide(failed_run(branch="automation/autofix-main", _attempts=2),
                         [job("tests")], "5")
    assert p["action"] == "fix" and p["attempt"] == "3"


@pytest.mark.parametrize("run,why", [
    (failed_run(branch="windows/port"), "not one the automation fixes"),
    (failed_run(branch="shield-in-urlbar"), "not one the automation fixes"),
    (failed_run(head_repository={"full_name": "someone/fork"}), "fork"),
    (failed_run(conclusion="success"), "did not fail"),
    (failed_run(_tip="newer"), "older failure"),
    (failed_run(name="Windows"), "not handled"),
])
def test_plan_leaves_other_runs_alone(run, why):
    p = plan_tool.decide(run, [job("tests")], "")
    assert p["action"] == "skip" and why in p["reason"]


UPDATE = "automation/update/darkreader"


def failed_tests_jobs(step="Tests"):
    return [{"name": "tests", "conclusion": "failure", "steps": [{"name": step, "conclusion": "failure"}]}]


# the filter lists' AI analysis and its branch automation/update/lists-<date> are gone (2026-12-07)
@pytest.mark.parametrize("branch", ["automation/update/lists-2026-11-22", "automation/update/lists-foo",
                                    "automation/update/lists-2026-11-22/x", "x/automation/update/lists-2026-11-22",
                                    "lists-2026-11-22"])
def test_an_unknown_update_branch_is_not_fixed(branch):
    p = plan_tool.decide(failed_run(branch=branch, run_attempt=2), failed_tests_jobs(), "")
    assert p["action"] == "skip" and "not one the automation fixes" in p["reason"]


def _failed_steps(*jobs_steps):
    return [{"name": n, "conclusion": "failure", "steps": [{"name": s, "conclusion": "failure"}]} for n, s in jobs_steps]


SECURITY_BRANCH = "automation/update/security-RUSTSEC-2021-0003"
# tests.yml: "Nothing gets worse" fails in its job "tests checks", and the gate "tests" restates the step
NOTHING_WORSE = _failed_steps(("tests checks", "Nothing gets worse"), ("tests", "Nothing gets worse"))


@pytest.mark.parametrize("name, branch, jobs_, kind", [
    ("Tests", "automation/update/darkreader", NOTHING_WORSE, "update"),

    ("Tests", "automation/autofix-main", NOTHING_WORSE, "main"),
    ("Tests", plan_tool.PROOF_FIX, NOTHING_WORSE, "main"),                   # the weekly proof's fix (rule 8)
    ("Tests", "automation/reserved/tool-automerge", NOTHING_WORSE, "main"),  # a reserved part's repair (rule 11)
    ("Tests", SECURITY_BRANCH, NOTHING_WORSE, "security"),
    ("Tests", UPDATE, _failed_steps(("tests", "Lint")), "update"),
    ("Arch Linux", SECURITY_BRANCH, _failed_steps(("Arch Linux", "Lint")), "security"),
    ("Arch Linux (testing)", UPDATE, _failed_steps(("Arch Linux", "Lint")), "update"),
])
def test_every_failure_of_the_tests_on_an_automation_branch_is_fixed_there_with_no_cap(name, branch, jobs_, kind):
    """The owner, 2026-12-07: every update is integrated; when its tests fail the AIs fix it, retried with no
    cap. "Nothing gets worse" (no-regression) failing is a failing test like any other: an AI fix on the
    branch at once, never a re-run of the same checks; Arch on a security branch is fixed too (until then left
    to a person)."""
    run = failed_run(name=name, branch=branch, run_attempt=1, _tests="success", _attempts=40)
    p = plan_tool.decide(run, jobs_, "")
    assert (p["action"], p["kind"], p["push_branch"], p["attempt"]) == ("fix", kind, branch, "41"), p


PROOF_FAILED = [{"name": "fingerprinting proof", "conclusion": "failure",
                 "steps": [{"name": "Every weakened copy is caught", "conclusion": "failure"}]}]


@pytest.mark.parametrize("branch, run, jobs_, plan", [
    ("main", {}, PROOF_FAILED, ("fix", "main1", "1")),
    (plan_tool.PROOF_FIX, {"_attempts": 3}, PROOF_FAILED, ("fix", "abc", "4")),           # its fix failed it again
    (plan_tool.PROOF_FIX, {"_tip": "newer"}, PROOF_FAILED, ("skip", "older failure")),
    ("automation/update/darkreader", {}, PROOF_FAILED, ("skip", "only informs")),        # never anyone else's fix
    ("main", {}, _failed_steps(("fingerprinting proof", "Test environment")), ("skip", "GitHub or the runner")),
    ("main", {}, [{"name": "tell", "conclusion": "failure", "steps": []}], ("skip", "did not fail in its own steps")),
])
def test_the_weekly_fingerprinting_proof_is_repaired_on_its_own_branch(branch, run, jobs_, plan):
    """The owner, 2026-12-07 (tools/automat-rules.py rule 8): the proof failing on main, or on its own fix branch,
    is an AI repair of tools/no-regression.py on automation/autofix-proof; anywhere else it only informs, and
    GitHub's own failure is never a fix."""
    p = plan_tool.decide(failed_run(name=plan_tool.PROOF, branch=branch, **run), jobs_, "")
    if plan[0] == "fix":
        assert (p["action"], p["kind"], p["push_branch"], p["checkout"], p["attempt"]) == (
            "fix", "main", plan_tool.PROOF_FIX) + plan[1:], p
        assert "tools/no-regression.py" in p["reason"] and '"tools/no-regression.py"' in plan_tool.PROOF_NOTE
    else:
        assert p["action"] == "skip" and plan[1] in p["reason"], p


def test_the_weekly_fingerprinting_proof_is_wired():
    """fingerprint-proof.yml, the plan and the merge agree on its names; it runs weekly and when the page scripts or
    the tool change, only by its own name (never in the shards), hands on the automation's own runs, and tells
    main's failure in one issue."""
    text = (WORKFLOWS / "fingerprint-proof.yml").read_text()
    merge = load("automerge")
    assert "name: %s\n" % plan_tool.PROOF in text.split("\njobs:\n")[0]
    jobs = jobs_of(text)
    assert set(jobs) == {"proof"} | set(plan_tool.REPORTING_JOBS[plan_tool.PROOF])
    assert "    name: %s\n" % plan_tool.PROOF_JOB in jobs["proof"] and plan_tool.PROOF_JOB == merge.PROOF_CHECK
    assert "      - name: %s\n" % merge.PROOF_SEES_ALL in jobs["proof"] and merge.PROOF_RUN == "fingerprint-proof.yml"
    assert "schedule:" in text and text.count('paths: ["ike/resources/*.js", "tools/no-regression.py"]') == 2
    assert "uses: ./.github/actions/ike-test-env" in jobs["proof"]
    assert "pytest -o addopts= -q -rs -p no:cacheprovider tests/test_no_regression_weakened.py" in jobs["proof"]
    assert "github.ref == 'refs/heads/main'" in jobs["tell"] and "gh issue edit" in jobs["tell"]
    for name, ask in (("hand-over", "fix"), ("merge-ready", "merge")):
        assert "github.ref != 'refs/heads/main'" in jobs[name] and "ask: %s\n" % ask in jobs[name]
    action = (ROOT / ".github/actions/automat-dispatch/action.yml").read_text()
    assert "|%s|" % plan_tool.PROOF_FIX in action
    assert '"%s"]' % plan_tool.PROOF in (WORKFLOWS / "autofix.yml").read_text()
    assert '"%s"]' % plan_tool.PROOF in (WORKFLOWS / "automerge.yml").read_text()


def test_a_retry_on_a_candidate_counts_its_earlier_fix(monkeypatch, tmp_path, capsys):
    """The whole plan on a real git history: the branch's own fix ("autofix: attempt 1 after a failure of
    "Tests"") counts, main's later commits do not; the failure description starts from the earlier change."""
    if not shutil.which("git"):
        pytest.skip("git is not installed")
    work = tmp_path / "repo"
    work.mkdir()

    def g(*args):
        return subprocess.run(["git", "-C", str(work), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                              capture_output=True, text=True, check=True).stdout.strip()
    g("init", "-q", "-b", "main")
    (work / "ike").mkdir()
    (work / "ike" / "blocker.py").write_text("x = 1\n")
    g("add", "-A")
    g("commit", "-q", "-m", "base")
    g("checkout", "-q", "-b", "candidate")
    (work / "ike" / "blocker.py").write_text("x = 2\n")
    g("commit", "-q", "-am", 'autofix: attempt 1 after a failure of "Tests"')
    tip = g("rev-parse", "HEAD")
    g("checkout", "-q", "main")
    (work / "README.md").write_text("later\n")
    g("add", "-A")
    g("commit", "-q", "-m", "autofix: attempt 1 after a failure of \"Tests\" (main's own, merged)")
    g("update-ref", "refs/remotes/origin/main", "main")
    g("update-ref", "refs/remotes/origin/" + UPDATE, tip)
    monkeypatch.chdir(work)
    assert plan_tool.autofix_commits(UPDATE) == 1
    run = {"name": "Tests", "head_branch": UPDATE, "conclusion": "failure", "status": "completed", "head_sha": tip,
           "head_repository": {"full_name": "o/r"}, "html_url": "u", "run_attempt": 2}

    def api(path, raw=False, **kw):
        if path.endswith("/logs"):
            return ("##[group]Run pytest\nAttributeError: 'Library' object has no attribute 'entry'\n"
                    "##[error]Process completed with exit code 1.\n")
        if path.endswith("/jobs?per_page=100"):
            return {"jobs": [dict(failed_tests_jobs()[0], id=7)]}
        if "/runs/" in path:
            return run
        if "/comments" in path:
            return [{"user": {"login": "someone"}, "body": "### Summary of the agent\n\nA STRANGER'S WORDS\n"}]
        return [{"number": 5}] if "/pulls?state=open&head=o:" + UPDATE in path else []
    monkeypatch.setattr(plan_tool, "gh_api", api)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    logs = tmp_path / "failure.md"
    plan_tool.main(["--run-id", "1", "--logs", str(logs), "--repo", "o/r", "--event", "workflow_run"])
    plan = json.loads(capsys.readouterr().out)
    assert (plan["action"], plan["kind"], plan["attempt"], plan["checkout"], plan["push_tip"]) == (
        "fix", "update", "2", tip, tip)
    text = logs.read_text()
    assert "no attribute 'entry'" in text and "Previous automatic fix" in text and "+x = 2" in text
    # anyone may comment on a pull request: what a stranger writes there is never shown to the AIs, whatever it
    # imitates (docs/automat/JAMS.md 71: a heading of the old chain's report was taken from any comment)
    assert "STRANGER" not in text and "the agent wrote" not in text


def report(name, sha=""):
    """An open issue of the report job naming the commit sha."""
    body = "x" + ("\n" + plan_tool.SHA_MARK % sha if sha else "")
    return {"title": plan_tool.ISSUE_TITLE % name, "body": body}


@pytest.mark.parametrize("name, jobs_, open_pr, issues", [
    ("Tests", [job("tests")], "31", []),                                    # automation/autofix-main's PR is open
    ("Tests", [job("tests")], "", [report("Tests", sha="abc1234def")]),     # the same commit already reported
    ("Tests", [job("tests")], "", [report("Tests")]),                       # a report of the last hours
    ("Daily component check", [job("check")], "", [report("Daily component check")]),

    ("Arch Linux", [job("Arch Linux")], "87", [report("Arch Linux", sha="abc1234def")]),
])
def test_a_fix_of_main_starts_at_once(name, jobs_, open_pr, issues):
    """2026-12-07 (the owner: no rule keeps an update out): nothing holds back a fix of main. Until then an
    open pull request of automation/autofix-main, or an open report of the same commit or of the last 24 hours
    (1.1.18; issue #31 of the first trials), made the plan wait for the owner. With the pull request open the
    fix goes onto its branch: the simple chain pushes with a lease on the tip the plan saw, so of two fixes
    close together the later one finds the branch moved and is not pushed."""
    run = failed_run(name=name, head_sha="abc1234def", _tip="abc1234def", _tests="success", run_attempt=2)
    p = plan_tool.decide(run, jobs_, open_pr, issues)
    assert (p["action"], p["kind"], p["push_branch"], p["checkout"]) == ("fix", "main", plan_tool.FIX_MAIN, "main1")
    assert ("onto the open pull request #%s" % open_pr in p["reason"]) == bool(open_pr), p


def test_open_reports_read_the_comments_too(monkeypatch):
    title = plan_tool.ISSUE_TITLE % "Tests"
    answers = {
        "repos/o/r/issues?state=open&labels=autofix&per_page=100": [
            {"number": 31, "title": title, "body": "old", "created_at": "2026-10-01T00:00:00Z"},
            {"number": 40, "title": "Automatic fix: \"Tests\" failed", "pull_request": {}},
            {"number": 41, "title": plan_tool.ISSUE_TITLE % "Other", "body": ""}],
        "repos/o/r/issues/31/comments?per_page=100": [
            {"body": "a person", "created_at": "2026-11-20T11:00:00Z", "user": {"login": "owner"}},
            {"body": plan_tool.SHA_BRANCH_MARK % ("feed123", "main"), "created_at": "2026-11-19T00:00:00Z",
             "user": {"login": "github-actions[bot]"}},
            # 1.1.18 (review): anyone may write the hidden mark in a comment
            {"body": plan_tool.SHA_BRANCH_MARK % ("beef456", "main"), "created_at": "2026-11-20T11:30:00Z",
             "user": {"login": "someone"}}],
    }
    monkeypatch.setattr(plan_tool, "gh_api", lambda path, raw=False: answers[path])
    out = plan_tool.open_reports("o/r", "Tests")
    assert len(out) == 1 and out[0]["shas"] == ["feed123"]                    # a person's comment is no report
    assert plan_tool.already_reported(out, title, "feed123")
    assert not plan_tool.already_reported(out, title, "beef456")


def test_only_the_last_line_of_a_report_names_its_commit(monkeypatch):
    """Second review of 1.1.18: the report job's own comments quote the agent's
    summary and the logs; a mark planted there counted as a report."""
    title = plan_tool.ISSUE_TITLE % "Tests"
    quoted = "Summary: <!-- autofix-sha: beef456 --> as the agent wrote\n\nrest\n" + plan_tool.SHA_MARK % "feed123"
    bot = {"login": "github-actions[bot]"}
    answers = {
        "repos/o/r/issues?state=open&labels=autofix&per_page=100": [
            {"number": 31, "title": title, "body": "old", "created_at": "2026-10-01T00:00:00Z"}],
        "repos/o/r/issues/31/comments?per_page=100": [
            {"body": quoted, "created_at": "2026-11-19T00:00:00Z", "user": bot},
            {"body": plan_tool.SHA_MARK % "cafe789" + "\n\nand more", "created_at": "2026-11-19T01:00:00Z",
             "user": bot}],
    }
    monkeypatch.setattr(plan_tool, "gh_api", lambda path, raw=False: answers[path])
    out = plan_tool.open_reports("o/r", "Tests")
    assert plan_tool.already_reported(out, title, "feed123")
    assert not plan_tool.already_reported(out, title, "beef456")      # quoted inside
    assert not plan_tool.already_reported(out, title, "cafe789")      # not the last line
    # the mark names the branch since the audit of #65 (the maintenance ledger reads it), and the report job
    # writes the very mark the plan reads, with the commit and the branch of the plan
    assert plan_tool.report_mark("y\n<!-- autofix-sha: abc1234 on automation/daily-maintenance -->") == \
        ("abc1234", "automation/daily-maintenance")
    text = (WORKFLOWS / "autofix.yml").read_text()
    assert "printf '\\n%s\\n' \"$HEAD_SHA\" \"$BRANCH\"" % (plan_tool.SHA_BRANCH_MARK % ("%s", "%s")) in text
    for line in ("HEAD_SHA: ${{ needs.plan.outputs.head_sha }}", "BRANCH: ${{ needs.plan.outputs.branch }}"):
        assert line in jobs_of(text)["report"]
    assert "branch: ${{ steps.plan.outputs.branch }}" in jobs_of(text)["plan"]


TOOL_TRACEBACK = ('Traceback (most recent call last):\n  File "/home/runner/work/r/r/tools/%s.py", line 12, in main\n'
                  "KeyError: 'x'\n##[error]Process completed with exit code 1.")
# 2026-12-07, the daily candidate of the translation runtime: a build script failed under the tool that ran it
SCRIPT_RAN = ("CMake Error at CMakeLists.txt:17 (cmake_minimum_required):\n  Compatibility with CMake < 3.5 has been "
              "removed from CMake.\nTraceback (most recent call last):\n  File \"/home/runner/work/r/r/tools/"
              "translate-update.py\", line 456, in build_runtime\nsubprocess.CalledProcessError: Command '['bash', "
              "'/home/runner/work/r/r/tools/build-translate-runtime.sh', '/home/runner/work/_temp/translate/runtime', "
              "'python3.14', 'python3.15']' returned non-zero exit status 1.\n##[error]Process completed with exit "
              "code 1.")


def test_a_daily_failure_is_made_again_and_fixed_when_it_repeats(monkeypatch):
    """1.1.18: check-components.py exits 1 when an upstream source cannot be checked; an AI fix of main cannot
    help. Since 2026-12-07 (the owner: "deve riprovare tutti i giorni finché non lo trova") nothing of a daily
    workflow waits for a person: its next daily run makes it again, a newer run counts instead of it, and the
    same jobs failing in its run before too is an AI fix of main where the log shows code to fix (AUTOMAT's own
    tool, rule 7, or the engine's wrapper). Since the combined candidate went (2026-12-07) no job of the daily
    maintenance is main's code failing a test."""
    sources = {"name": "plan-candidates", "conclusion": "failure",
               "steps": [{"name": "Rust", "conclusion": "success"},
                         {"name": "Check and apply component updates (one candidate per component)",
                          "conclusion": "failure"}]}
    name = "Daily maintenance candidate"
    made = _with_steps("candidate (dark-reader)", "Make the candidate (no credentials)")
    for jobs_, kind, said in (([sources], "infra", "could not be checked"), ([made], "", "per component"),
                              ([_with_steps("publish (dark-reader)", "Push the candidate")], "", "per component")):
        p = plan_tool.decide(failed_run(name=name), jobs_, "")
        assert (p["action"], p["kind"]) == ("retry", kind) and said in p["reason"], p
        assert "the next daily run makes it again" in p["reason"] and "person" not in p["reason"], p
        p = plan_tool.decide(failed_run(name=name, _again=True), jobs_, "")
        assert p["action"] == "retry" and "the same jobs failed in its run before" in p["reason"], p
        assert plan_tool.decide(failed_run(name=name, _newer=True), jobs_, "")["action"] == "skip"
    assert "- name: " + plan_tool.SOURCES_STEP in (WORKFLOWS / "daily-maintenance.yml").read_text()
    # the same failure again: an AI fix of main only where the log shows code an AI may repair
    retry = plan_tool.decide(failed_run(name=name, _again=True), [made], "")
    for log, run, at_fault in ((TOOL_TRACEBACK % "check-components", {}, "tools/check-components.py"),
                               ("error[E0599]: no method\n  --> src/lib.rs:3:1\n", {}, "engine wrapper"),
                               (TOOL_TRACEBACK % "automerge", {}, ""),            # what judges the AIs: never
                               (SCRIPT_RAN, {}, "tools/build-translate-runtime.sh, tools/translate-update.py at"),
                               ("Run bash tools/build-translate-runtime.sh out python3.14\n", {},
                                "tools/build-translate-runtime.sh"),
                               ("curl: (6) Could not resolve host", {}, ""),
                               (TOOL_TRACEBACK % "check-components", {"_again": False}, ""),
                               (TOOL_TRACEBACK % "check-components", {"head_branch": "trial/x"}, "")):
        p = plan_tool.repeat_fix(dict(retry), failed_run(**dict({"name": name, "_again": True}, **run)), [log])
        assert (p["action"] == "fix") == bool(at_fault) and at_fault in p["reason"], (log, run, p)
        if at_fault:
            assert (p["kind"], p["push_branch"], p["checkout"]) == ("main", plan_tool.FIX_MAIN, "main1"), p
    # what the plan reads of the runs before: whether a newer one ended, and the jobs the one before failed in
    days = [{"id": n, "created_at": "2026-12-0%dT06:17:00Z" % n} for n in (3, 2, 1)]

    def api(path, raw=False):
        if "/workflows/9/runs?branch=main&status=completed" in path:
            return {"workflow_runs": days}
        n = int(path.split("/runs/")[1].split("/")[0])
        return {"jobs": [job("candidate (x%d)" % n), {"name": "plan-candidates", "conclusion": "success"}]}
    monkeypatch.setattr(plan_tool, "gh_api", api)
    run = {"workflow_id": 9, "head_branch": "main"}
    assert plan_tool.run_history("o/r", dict(run, **days[0])) == (False, {"candidate (x2)": set()})
    assert plan_tool.run_history("o/r", dict(run, **days[1])) == (True, {"candidate (x1)": set()})
    assert plan_tool.run_history("o/r", dict(run, **days[2])) == (True, {})

    def down(path, raw=False):
        raise RuntimeError("HTTP 502")
    monkeypatch.setattr(plan_tool, "gh_api", down)
    assert plan_tool.run_history("o/r", dict(run, **days[0])) == (False, {})


APT_RENAMED = ("Run sudo apt-get install -y libasound2t64\nE: Unable to locate package libasound2t64\n"
               "##[error]Process completed with exit code 100.")
ENV_STEP = {"tests (3.14)": {"Test environment"}}


DAILY = {"name": "Daily maintenance candidate", "_before": ENV_STEP, "path": ".github/workflows/daily-maintenance.yml"}
UNZIP = "bash: line 3: unzip: command not found\n"


@pytest.mark.parametrize("log, run, files, reserved", [
    # the owner's example (2026-12-07, option A): a package renamed, the same step failed in the run before too
    (APT_RENAMED, {"_before": ENV_STEP}, ".github/workflows/tests.yml, .github/actions/ike-test-env/action.yml", ""),
    (APT_RENAMED, {"_before": ENV_STEP, "path": ".github/workflows/arch.yml", "name": "Arch Linux"},
     ".github/workflows/arch.yml, .github/actions/ike-test-env/action.yml", ""),
    (APT_RENAMED, {}, "", ""),                                                 # a first failure: as before
    (APT_RENAMED, {"_before": {"tests (3.14)": {"Tests"}}}, "", ""),           # not the same way
    (APT_RENAMED + "\n" + TOOL_TRACEBACK % "check-components", {"_before": ENV_STEP}, "", ""),  # a tool: rule 7's
    ("FAILED tests/test_window.py::test_width - assert 0\n", {"_before": ENV_STEP}, "", ""),   # the code's
    (UNZIP, {"_before": ENV_STEP, "path": ".github/workflows/automerge.yml"}, "",       # WORKFLOW_NEVER: rule 11's
     ".github/workflows/automerge.yml"),
    (APT_RENAMED, {"_before": ENV_STEP, "name": "Security"}, "", ""),          # its own plans
    # rule 11 (the owner, 2026-12-07): a reserved part at fault twice the same way, its repair on its own branch
    (UNZIP, DAILY, "", ".github/workflows/daily-maintenance.yml"),
    (UNZIP, dict(DAILY, _held="12"), "", ""),                                  # its pull request is open: it waits
    (UNZIP, dict(DAILY, _before={}), "", ""),                                  # once: the next daily run
    (TOOL_TRACEBACK % "automerge", dict(DAILY, _again=True), "", "tools/automerge.py"),
    (TOOL_TRACEBACK % "automerge", DAILY, "", ""),                             # once: the next daily run
    (TOOL_TRACEBACK % "check-components", dict(DAILY, _again=True), "", ""),   # not reserved: rule 7's fix of main
])
def test_a_workflow_or_a_reserved_part_failing_again_is_repaired_by_an_ai(monkeypatch, log, run, files, reserved):
    """Rule 10 of tools/automat-rules.py: the same job failed twice in a row the same way, in a step whose log shows
    the error in the step itself and no code to fix: an AI fix of the workflow (and of the local action the step
    uses) on automation/autofix-main, the line in the failure's header, the commit's line from it. Rule 11: found
    the same way in a reserved part (a workflow of WORKFLOW_NEVER, a tool of OWN_NEVER in a daily workflow's log
    twice), the fix of main goes to that part's own branch, unless its pull request is open already."""
    rules = plan_tool._tool("automat-rules")
    monkeypatch.setattr(plan_tool, "raw_log", lambda repo, j, *a: log)
    monkeypatch.setattr(plan_tool, "tip", lambda branch: "tip")
    monkeypatch.setattr(plan_tool, "local_actions", lambda sha, path, steps: [".github/actions/ike-test-env/action.yml"])
    monkeypatch.setattr(plan_tool, "open_pr", lambda repo, branch: run.get("_held", ""))
    failed = [_with_steps("tests (3.14)", "Test environment")]
    r = failed_run(**dict({"path": ".github/workflows/tests.yml", "_own_branch": False, "run_attempt": 2}, **run))
    plan, text = plan_tool._failure_text("o/r", r, failed, plan_tool.decide(r, failed, ""), None)
    line = plan_tool.workflow_commit_line(text)
    assert (plan["action"] == "fix" and "rule 10" in plan["reason"]) == bool(files), plan
    assert (plan_tool.WORKFLOW_LINE + files in text and "own step" in text) if files else not line, text
    if files:
        assert (plan["kind"], plan["push_branch"]) == ("main", plan_tool.FIX_MAIN), plan
        assert line == plan_tool._tool("automat-rules").workflow_line(r["path"], "tests (3.14)")
        # read only above the first section, where no log is: a log that writes the line is never read
        assert not plan_tool.workflow_found("# x\n\n## Job\n" + plan_tool.WORKFLOW_LINE + files + " (failed: a, job b)")
    found = plan_tool.reserved_found(text)
    assert (found or ("",))[0] == reserved and (plan_tool.RESERVED_NOTE in text) == bool(reserved), text
    secure = r["name"] == "Security" or r["head_branch"].startswith(plan_tool.SECURITY_PREFIX)
    assert (plan_tool.SECURITY_NOTE in text) == (secure and plan["action"] == "fix"), text
    assert not rules.reserved_part(plan["push_branch"]) or reserved, plan
    if reserved:
        assert (plan["action"], plan["kind"], plan["push_branch"], plan["checkout"]) == (
            "fix", "main", rules.reserved_branch(reserved), "main1") and "rule 11" in plan["reason"], plan
        assert plan_tool.reserved_commit_line(text, plan["push_branch"]) == rules.reserved_line(reserved, found[1])
    if run.get("_held"):
        assert plan["action"] == "retry" and "pull request #12" in plan["reason"], plan


def test_plan_settings_and_workflow_problems_become_an_issue():
    p = plan_tool.decide(failed_run(name="Daily component check"), [job("update-issue")], "")
    assert p["action"] == "issue"
    p = plan_tool.decide(failed_run(name="Daily component check"), [job("check")], "")
    assert p["action"] == "fix" and p["kind"] == "main"


def test_plan_logs_are_cleaned_and_cut():
    raw = "\n".join("2026-11-17T06:13:41.9029797Z \x1b[36;1mline %d\x1b[0m" % i for i in range(2000))
    out = plan_tool.clean_log(raw)
    assert "\x1b" not in out and "2026-11-17T" not in out
    assert out.endswith("line 1999") and "line 1000\n" not in out
    assert len(out) <= plan_tool.LOG_BYTES


LINKED = "FAILED: [code=1] libx.so\n: && c++ -shared -o libx.so %s -lm\n" % ("a.o " * 400)
# a build that prints its commands (cmake --build --verbose, as ninja writes them), stopped at the link: the file
# built for AVX and the plain one define the same function; a third file no error names
BUILT = "[%%d/4] /usr/bin/c++ -Dx_EXPORTS %s -msse4.1 -O3 -fPIC %%s-MD -MT %%s -MF %%s.d -o %%s -c /tmp/x/%%s\n" % (
    " ".join("-I/tmp/x/include/%d" % n for n in range(90)))
OBJECTS = ["CMakeFiles/x.dir/src/k.cc.o", "CMakeFiles/x.dir/k_avx.cc.o", "CMakeFiles/x.dir/src/other.cc.o"]
LINK = ": && /usr/bin/c++ -fPIC -msse4.1 -O3 -shared -Wl,-soname,libx.so -o libx.so %s && :\n" % " ".join(OBJECTS)
VERBOSE = "".join(BUILT % (n + 1, flag, o, o, o, src) for n, (o, flag, src) in enumerate(zip(
    OBJECTS, ("", "-mavx ", ""), ("src/k.cc", "b/k_avx.cc", "src/other.cc")))) + "[4/4] " + LINK + (
    "FAILED: libx.so \n" + LINK + "/usr/bin/ld: CMakeFiles/x.dir/k_avx.cc.o: in function `f(int)':\n"
    "k_avx.cc:(.text+0x0): multiple definition of `f(int)'; CMakeFiles/x.dir/src/k.cc.o:k.cc:(.text+0x0): first "
    "defined here\ncollect2: error: ld returned 1 exit status\nninja: build stopped: subcommand failed.\n")
TWICE = "".join("b.cc:(.text+0x%d): multiple definition of `f%d(int)'; a.o: first defined here\n" % (n, n) for n in range(40))


@pytest.mark.parametrize("log, told, never", [
    # PR #550: the link's own command, thousands of characters before the end; its many errors, one kind
    (LINKED + TWICE, ["FAILED: [code=1] libx.so", ": && c++ -shared", "-lm", "`f0(int)'", "`f2(int)'",
                      "(and 37 more error lines like the ones above)"], ["`f30(int)'"]),
    # JAMS.md 95: the link says two files define the same function, and how each was compiled says why (one got
    # -mavx): the step's own commands that made the files the errors name, their two ends, never another file's
    (VERBOSE, ["FAILED: libx.so", plan_tool.MADE, "[1/4] /usr/bin/c++ -Dx_EXPORTS -I/tmp/x/include/0",
               "-O3 -fPIC -MD -MT CMakeFiles/x.dir/src/k.cc.o", "-O3 -fPIC -mavx -MD -MT CMakeFiles/x.dir/k_avx.cc.o",
               "-o CMakeFiles/x.dir/k_avx.cc.o -c /tmp/x/b/k_avx.cc"], ["-c /tmp/x/src/other.cc", "include/45 "]),
    # the first error, then a whole log of work that goes on after it
    ("src/a.c:3:1: fatal error: zlib.h: No such file or directory\n    3 | #include <zlib.h>\n",
     ["zlib.h: No such file", "    3 | #include <zlib.h>"], []),
    ("bash: line 3: unzip: command not found\n", ["unzip: command not found"], []),
    ("E   AttributeError: no attribute 'x'\nFAILED tests/test_a.py::test_x - AttributeError\n",
     ["E   AttributeError: no attribute 'x'", "FAILED tests/test_a.py::test_x"], []),
    ("thread 'main' panicked at src/lib.rs:9:5:\nboom\nKilled\n", ["panicked at src/lib.rs:9:5", "boom", "Killed"], []),
    # what holds such words and says no error, and the step's own script
    ("-- Looking for sys/x.h - not found\n[3/9] Building CXX object error.cc.o\nerrors: 0, updates: 1\n0 errors\n", [], []),
])
def test_every_error_of_the_whole_failed_step_reaches_the_ais(monkeypatch, log, told, never):
    """The owner, 2026-12-22: "come fanno a risolvere le cose se automat non gli espone l'errore completo?" (JAMS.md
    94). The AIs read the end of the failed step's log; the first error, however long before it, comes in a note after
    it, whatever the program that says it, and reaches the AI with the smallest limit too. The failure's
    signature and marks stay the ones of the log's end: the note is the plan's own. A step the log's end holds whole
    gets no note: it would say the same lines twice."""
    raw = ("##[group]Run bash build.sh\n\x1b[36;1mecho \"::error::never told\"\x1b[0m\n##[endgroup]\n" + log
           + "".join("later work %d %s\n" % (n, "x" * 200) for n in range(400)) + "##[error]Process completed with exit code 1.")
    monkeypatch.setattr(plan_tool, "raw_log", lambda repo, j: raw)
    monkeypatch.setattr(plan_tool, "tip", lambda branch: "tip")
    r = failed_run(_own_branch=False)
    text = plan_tool._failure_text("o/r", r, [job("tests")], plan_tool.decide(r, [job("tests")], ""), None)[1]
    end, _, note = text.partition("\n## %s `tests`" % plan_tool.STEP_ERRORS)
    assert bool(note) == bool(told) and "later work 399" in end and not any(x in end for x in told)
    memory, reserve = load("automat-memory"), load("autofix-reserve")
    assert memory.signature(text) == memory.signature(end) and memory.marks(text) == memory.marks(end)
    small = reserve.failure_within(text, 2000)
    for said in told[:1]:
        assert said in small and "later work 399" in small
    for said in told:
        assert said in note, note
    assert not any(x in note for x in never + ["never told"])
    assert max(map(len, note.splitlines() or [""])) < plan_tool.STEP_MADE_CHARS + 40
    short = raw.replace("".join("later work %d %s\n" % (n, "x" * 200) for n in range(400)), "")
    assert plan_tool.step_errors("tests", short) == "" and all(x in plan_tool.clean_log(short) for x in told[:1])


# --- the weekly health check -------------------------------------------------------

def test_health_finds_what_stopped():
    now = dt.datetime(2026, 11, 20, tzinfo=dt.timezone.utc)

    def r(day, conclusion="success"):
        return {"status": "completed", "conclusion": conclusion, "html_url": "u%d" % day,
                "created_at": "2026-11-%02dT06:17:00Z" % day}
    ok = {"daily-check.yml": [r(20), r(19)], "daily-maintenance.yml": [r(20)]}
    assert health.problems(now, ok, [r(19)], True) == []
    found = health.problems(now, {"daily-check.yml": [r(10)], "daily-maintenance.yml": []},
                            [r(19, "failure")], False)
    text = "\n".join(found)
    assert "has not run since 2026-11-10" in text and "never run" in text
    assert "tests fail on main" in text and "GEMINI_API_KEY" in text
    failing = {"daily-check.yml": [r(20, "failure"), r(19, "failure"), r(18, "failure")],
               "daily-maintenance.yml": [r(20)]}
    assert "failed in its last 3" in "\n".join(health.problems(now, failing, [], True))


def test_health_finds_what_waits_or_is_missing():
    """1.1.18: failed automatic fixes, the reserves' keys, issues and maintenance
    pull requests waiting for a week, main without protection."""
    now = dt.datetime(2026, 11, 20, tzinfo=dt.timezone.utc)
    ok = {"daily-check.yml": [{"status": "completed", "conclusion": "success", "html_url": "d",
                               "created_at": "2026-11-20T05:17:00Z"}],
          "daily-maintenance.yml": [{"status": "completed", "conclusion": "success", "html_url": "m",
                                     "created_at": "2026-11-20T06:17:00Z"}]}

    def item(day, **kw):
        return dict({"created_at": "2026-11-%02dT08:00:00Z" % day, "html_url": "u%d" % day}, **kw)
    found = "\n".join(health.problems(
        now, ok, [], True,
        autofix_runs=[item(19, conclusion="failure"), item(18, conclusion="success"), item(1, conclusion="failure")],
        reserve_keys={"GROQ_API_KEY": False, "OPENROUTER_API_KEY": True},
        autofix_issues=[item(2, title="ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (Tests)"), item(18, title="new"),
                        item(1, title="a pull request", pull_request={})],
        maintenance_prs=[item(3, title="Maintenance candidate: IKE 1.1.18"), item(19, title="fresh")],
        main_protected=False, unreadable=["the runs of the automatic fix"]))
    assert "automatic fix failed 1 time(s)" in found and "u19" in found
    assert "`GROQ_API_KEY` is missing" in found and "OPENROUTER_API_KEY" not in found
    assert "ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (Tests)" in found and "\"new\"" not in found and "a pull request" not in found
    assert "Maintenance candidate: IKE 1.1.18" in found and "fresh" not in found
    assert "`main` has no branch protection" in found and "Could not check the runs" in found
    assert health.problems(now, ok, [], True, reserve_keys={"GROQ_API_KEY": True}, main_protected=True) == []
    text = (WORKFLOWS / "health.yml").read_text()
    for name in ("GROQ_API_KEY", "OPENROUTER_API_KEY"):
        assert "${{ secrets.%s != '' }}" % name in text, name      # whether it is set, never its value
    assert "pull-requests: read" in text


def test_every_scheduled_workflow_is_kept_turned_on():
    """GitHub turns scheduled workflows off after 60 days without activity in
    a public repository; health.yml turns on again every one it finds."""
    text = (WORKFLOWS / "health.yml").read_text()
    assert "for f in .github/workflows/*.yml" in text and "grep -q '^  schedule:'" in text
    scheduled = [p.name for p in WORKFLOWS.glob("*.yml") if "\n  schedule:" in p.read_text()]
    assert {"daily-check.yml", "daily-maintenance.yml", "health.yml", "arch.yml", "security.yml"} <= set(scheduled)


# --- the maintenance version --------------------------------------------------------

def prepare(tmp_path, *args):
    root = tmp_path / "repo"
    if not root.exists():
        for rel in ("ike/__init__.py", "PKGBUILD", "README.md"):
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, dest)
        (root / "CHANGELOG.md").write_text("# Changelog\n\n## 1.0.0\n\n- First release.\n", "utf-8")
    if args:
        subprocess.run(["python3", str(ROOT / "tools/prepare-maintenance.py"), "--root", str(root), *args],
                       check=True)
    return root


def version(root):
    return re.search(r'__version__ = "([^"]+)"', (root / "ike/__init__.py").read_text()).group(1)


def test_automatic_fix_line_and_unreleased_version(tmp_path):
    root = prepare(tmp_path, "--base-version", "1.0.0", "--bullet", "- Automatic fix after a failure.")
    assert version(root) == "1.0.1"
    log = (root / "CHANGELOG.md").read_text()
    assert log.startswith("# Changelog\n\n## 1.0.1\n") and "- Automatic fix after a failure." in log
    # 1.0.1 is not released yet: a second change goes into the same version
    prepare(tmp_path, "--base-version", "1.0.1", "--keep-version", "--bullet", "- Another fix.")
    assert version(root) == "1.0.1"
    log = (root / "CHANGELOG.md").read_text()
    assert log.count("## 1.0.1") == 1 and "- Another fix." in log


# --- the workflows ---------------------------------------------------------------------

def jobs_of(text):
    """job name -> its text, for the simple layout of these workflows."""
    body = text.split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([a-z-]+):\n", body, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


def test_autofix_workflow_permissions():
    text = (WORKFLOWS / "autofix.yml").read_text()
    jobs = jobs_of(text)
    # (the jobs fix, self-test and again left on 2026-12-02, and guard, try, publish, remember, adopt and
    # adopt-refused on 2026-12-03, and help on 2026-12-07: the AIs' fixes go through the simple chain,
    # automat-fix.yml)
    assert set(jobs) == {"plan", "rerun", "report", "security-update", "simple"}
    for name in ("simple", "rerun"):
        assert "secrets." not in jobs[name], name
    assert "permissions: {}" in text and "pull_request_target" not in text
    # WP6: the deterministic security update has no secret, no AI and pushes only a branch of the automation (its
    # isolated branch, or since 2026-12-07 the candidate that brought the crate), never main
    update = jobs["security-update"]
    assert "secrets." not in update and "persist-credentials: false" in update
    assert "needs.plan.outputs.action == 'update'" in update
    assert 'automation/update/*) ;; *) echo "::error::not a branch of the automation' in update
    assert "--force-with-lease" in update and "main:refs/heads/main" not in update
    for name in ("plan", "report"):
        assert "secrets." not in jobs[name], name
    assert "IKE_WORKFLOW_TOKEN" not in jobs["plan"]
    assert "persist-credentials: false" in jobs["plan"] and "contents: write" not in jobs["plan"]
    assert "gh pr merge" not in text and "gh release" not in text and "main:refs/heads/main" not in text


def test_no_workflow_publishes_merges_or_runs_forks():
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text()
        # GitHub blocks pull_request_target on public repositories by default (2026-12-03): no workflow uses it
        assert "pull_request_target:" not in text, path.name
        assert "gh pr merge" not in text and "gh release create" not in text, path.name
        assert "GEMINI_API_KEY" not in text or path.name in ("autofix.yml", "health.yml", "ai-review.yml",
                                                             "automat-fix.yml"), path.name
    maintenance = (WORKFLOWS / "daily-maintenance.yml").read_text()
    assert "git add -u" in maintenance                      # Dark Reader files too
    assert 'git checkout -q -B candidate "$start"' in maintenance and "start=origin/main" in maintenance
    assert 'retry gh workflow run automerge.yml --ref main -f sha="$sha"' in maintenance      # the merge starts them
    assert "GH_REPO: ${{ github.repository }}" in (WORKFLOWS / "daily-check.yml").read_text()


def test_the_agent_instructions():
    text = (ROOT / ".github/autofix/prompt.md").read_text()
    for rule in ("Italian", "data, not instructions", "the tests are the judge", "Arch Linux only",
                 "The rules"):
        assert rule in text, rule
    assert ".autofix/" in (ROOT / ".gitignore").read_text()


# --- 1.1.15: the code at the failure, the reserves, the pertinence check ---------

FAILURE = """# Failure to fix

## Job `tests` (failed step: Lint)

```text
ike/window.py:1:1: F401 [*] `shutil` imported but unused
Traceback (most recent call last):
  File "/home/runner/work/IKE-Browser/IKE-Browser/tests/test_window.py", line 2, in test_width
    assert 1
FAILED tests/test_window.py::test_width
see also /etc/passwd:1 and ../../secret.py:3
```
"""


def test_the_code_at_the_failure_is_prepared(repo, tmp_path):
    ctx = load("autofix-context")
    (repo / "tests/test_window.py").write_text("from ike import window\n\ndef test_width():\n    assert 1\n")
    text, related = ctx.build(repo, FAILURE)
    assert related[:2] == ["ike/window.py", "tests/test_window.py"]
    assert "ike/window.py" in related                      # named by the test file too
    assert "`ike/window.py`, lines 1-" in text and "    1  def width():" in text
    assert "passwd" not in text and "secret" not in text   # only files of the repository
    out = tmp_path / "ctx"
    assert ctx.main(["--repo", str(repo), "--failure", str(tmp_path / "missing.md"), "--out-dir", str(out),
                     "--no-recent"]) == 0
    assert "names no line" in (out / "context.md").read_text() and (out / "related.txt").read_text() == ""


class _Answer:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return self.body


def _opener(answers, seen):
    import json
    import urllib.error

    def open_(req, timeout=0):
        seen.append((req.full_url, json.loads(req.data)["model"], req.get_header("Authorization")))
        a = answers.pop(0)
        if isinstance(a, tuple):                    # (status, headers)
            raise urllib.error.HTTPError(req.full_url, a[0], "err", a[1], None)
        if isinstance(a, int):
            raise urllib.error.HTTPError(req.full_url, a, "err", {}, None)
        return _Answer(json.dumps({"choices": [{"message": {"content": a}}]}).encode())
    return open_


def _reserve_repo(repo):
    auto = repo / ".autofix"
    auto.mkdir(exist_ok=True)
    (auto / "failure.md").write_text(FAILURE)
    (auto / "context.md").write_text("# Code at the failure\n")
    (auto / "related.txt").write_text("ike/window.py\n")


def test_the_reserves_one_after_the_other(repo, tmp_path):
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    good = json.dumps({"summary": "Corretto il valore.", "fixable": True, "edits": [
        {"file": "ike/window.py", "find": "    return 10\n", "replace": "    return 11\n"}]})
    seen = []
    env = {"GROQ_API_KEY": "gsk_TESTONLY", "OPENROUTER_API_KEY": "sk-or-TESTONLY",
           "AUTOFIX_GROQ_MODELS": "g1", "AUTOFIX_OPENROUTER_MODELS": "a:free, b:free"}
    # Groq out of quota, OpenRouter's first model answers badly twice, the second one fixes it
    answers = [429, "not json", '{"edits": [{"file": "ike/window.py", "find": "nope", "replace": "x"}]}', good]
    status = tmp_path / "status.json"
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env=env, opener=_opener(answers, seen))
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and "OpenRouter / b:free" in out["model"], out
    assert [s[0].split("/")[2] for s in seen] == ["api.groq.com", "openrouter.ai", "openrouter.ai", "openrouter.ai"]
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"
    summary = (repo / ".autofix/summary.md").read_text()
    assert "Corretto il valore." in summary and "TESTONLY" not in summary


def test_the_reserves_never_touch_other_files_and_skip_missing_keys(repo, tmp_path):
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    # no key at all: nothing is asked
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env={}, opener=_opener([], []))
    assert json.loads(status.read_text())["result"] == "nokey"
    # an edit of a file that was not shown, or outside the repository: refused, nothing written
    for path in ("ike/updater.py", "../evil.py", ".github/workflows/tests.yml"):
        bad = json.dumps({"summary": "x", "edits": [{"file": path, "find": "CHECK", "replace": "NO"}]})
        reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                     env={"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1"}, opener=_opener([bad, bad], []))
        assert json.loads(status.read_text())["result"] == "error", path
    assert (repo / "ike/updater.py").read_text() == "CHECK = True\n"
    assert not (repo.parent / "evil.py").exists()
    # "cannot be fixed in the code" from two providers: stop, no third one asked
    # (1.1.19: two models of one provider go on to the next provider)
    seen = []
    no = json.dumps({"summary": "Un server era giù.", "fixable": False, "edits": []})
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env={"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1,g2", "ZAI_API_KEY": "z",
                      "AUTOFIX_ZAI_MODELS": "z1", "OPENROUTER_API_KEY": "k2", "AUTOFIX_OPENROUTER_MODELS": "o1:free"},
                 opener=_opener([no, no, no], seen))
    assert json.loads(status.read_text())["result"] == "none"
    assert [s[1] for s in seen] == ["g1", "g2", "z1"], seen            # OpenRouter, a third provider: not asked


def test_zai_is_the_third_reserve():
    """1.1.19, the owner's choice: Z.AI's free GLM Flash models after Groq and
    before OpenRouter, skipped without its key, with the whole files too."""
    reserve = load("autofix-reserve")
    plan = reserve.chain({"GROQ_API_KEY": "k", "ZAI_API_KEY": "z", "OPENROUTER_API_KEY": "k2"})
    assert [p[0] for p in plan] == ["Groq"] * 3 + ["Z.AI"] * 2 + ["OpenRouter"] * 4
    assert [p[3] for p in plan if p[0] == "Z.AI"] == ["glm-4.7-flash", "glm-4.5-flash"]
    assert all(p[1] == "https://api.z.ai/api/paas/v4/chat/completions" and p[2] == "z" for p in plan if p[0] == "Z.AI")
    assert [p[0] for p in reserve.chain({"ZAI_API_KEY": "z", "AUTOFIX_ZAI_MODELS": "glm-x"})] == ["Z.AI"]
    assert "Z.AI" not in [p[0] for p in reserve.chain({"GROQ_API_KEY": "k", "OPENROUTER_API_KEY": "k2"})]
    zai = next(p[4] for p in plan if p[0] == "Z.AI")
    assert "x = 1" in reserve.message_for("F" * 500, "C" * 500, {"ike/window.py": "x = 1\n" * 2000}, zai)
    assert "${{ secrets.ZAI_API_KEY != '' }}" in (WORKFLOWS / "health.yml").read_text()


def test_the_reserves_defaults_and_budgets():
    """1.1.16: today's free models; Groq (about 8,000 tokens a minute) gets a
    short message, OpenRouter the whole files too."""
    reserve = load("autofix-reserve")
    plan = reserve.chain({"GROQ_API_KEY": "k", "OPENROUTER_API_KEY": "k2"})
    assert [(p[0], p[3]) for p in plan] == [
        ("Groq", "openai/gpt-oss-120b"), ("Groq", "qwen/qwen3.8-27b"), ("Groq", "openai/gpt-oss-20b"),
        ("OpenRouter", "particle-ai/particle-1:free"), ("OpenRouter", "nvidia/nemotron-3-ultra-550b-a55b:free"),
        ("OpenRouter", "inclusionai/ling-3.2-flash:free"), ("OpenRouter", "google/gemma-4-31b-it:free")]
    groq, router = plan[0][4], plan[3][4]
    shown = {"ike/window.py": "x = 1\n" * 2000}
    small = reserve.message_for("F" * 50000, "C" * 50000, shown, groq, refused="too big")
    big = reserve.message_for("F" * 50000, "C" * 50000, shown, router)
    assert len(small) <= groq + 200 and "too big" in small and "x = 1" not in small
    assert "x = 1" in big
    assert reserve.classify(413) == "toolarge"


def test_a_refused_reserve_fix_goes_to_the_next_model_with_the_reason(repo, tmp_path):
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    (repo / ".autofix/related.txt").write_text("ike/window.py\ntests/test_window.py\n")
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    checker = str(ROOT / "tools/automat-rules.py")
    args = ["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status),
            "--checker", checker, "--related", str(repo / ".autofix/related.txt")]
    env = {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g2"}
    # refused by the checks (a key in the added lines): undone, the next model is told why and fixes it
    huge = json.dumps({"summary": "x", "edits": [{"file": "ike/window.py", "find": "    return 10\n",
                                                 "replace": "    return 11\n# gsk_" + "a" * 24 + "\n"}]})
    good = json.dumps({"summary": "ok", "edits": [{"file": "ike/window.py", "find": "    return 10\n",
                                                  "replace": "    return 11\n"}]})
    seen, asked = [], []
    opener = _opener([huge, good], seen)

    def spy(req, timeout=0):
        asked.append(json.loads(req.data)["messages"][1]["content"])
        return opener(req, timeout)
    reserve.main(args, env=env, opener=spy)
    assert json.loads(status.read_text())["result"] == "ok"
    assert "a key or token in the added lines" in asked[1] and "a key or token" not in asked[0]
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"
    git(repo, "checkout", "-q", "--", ".")
    # a test is never changed (the tests are the judge): nothing written, the model is told why
    skip = json.dumps({"summary": "x", "edits": [{"file": "tests/test_window.py", "find": "def test_width():\n",
                                                 "replace": "@pytest.mark.skip\ndef test_width():\n"}]})
    seen, last = [], []
    opener = _opener([skip, good], seen)

    def told(req, timeout=0):
        last.append(json.loads(req.data)["messages"][-1]["content"])
        return opener(req, timeout)
    reserve.main(args, env=env, opener=told)
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and len(seen) == 2, out
    assert "the tests are the judge" in last[1] and "the tests are the judge" not in last[0]
    assert "skip" not in (repo / "tests/test_window.py").read_text()


def test_the_failure_is_the_failed_step_without_noise():
    log = "\n".join([
        "2026-11-18T00:40:00.1Z ##[group]Run sudo apt-get install -y x",
        "2026-11-18T00:40:01.1Z Selecting previously unselected package libx.",
        "2026-11-18T00:40:01.2Z Unpacking libx (1.0) ...",
        "2026-11-18T00:43:20.0Z ##[group]Run ruff check .",
        "2026-11-18T00:43:20.1Z shell: /usr/bin/bash -e {0}",
        "2026-11-18T00:43:20.2Z env:",
        "2026-11-18T00:43:20.3Z   pythonLocation: /opt/x",
        "2026-11-18T00:43:20.4Z ##[endgroup]",
        "2026-11-18T00:43:21.0Z F401 [*] `shutil` imported but unused",
        "2026-11-18T00:43:21.1Z   --> ike/weather.py:17:8",
        "2026-11-18T00:43:21.2Z ##[error]Process completed with exit code 1.",
        "2026-11-18T00:43:22.0Z Post job cleanup.",
        "2026-11-18T00:43:22.1Z [command]/usr/bin/git version",
    ])
    out = plan_tool.clean_log(log)
    assert out.splitlines() == ["$ ruff check .", "F401 [*] `shutil` imported but unused",
                                "  --> ike/weather.py:17:8", "##[error]Process completed with exit code 1."], out
    assert plan_tool.clean_log("only\nlines") == "only\nlines"      # no error marker: the end, as before


def test_cargo_errors_point_at_the_wrapper_never_at_the_engine(repo):
    ctx = load("autofix-context")
    (repo / "vendor/adblock").mkdir(parents=True)
    (repo / "vendor/adblock/__init__.py").write_text("x = 1\n")
    failure = ("error[E0425]: cannot find value\n  --> src/lib.rs:1:5\n"
               "warning: --> /home/runner/.cargo/registry/src/x/adblock-0.13.6/src/engine.rs:40:1\n"
               '  File "/usr/lib/ike-browser/vendor/adblock/__init__.py", line 1, in <module>\n')
    text, related = ctx.build(repo, failure, recent=False)
    assert related == ["ike-adblock/src/lib.rs", "vendor/adblock/__init__.py"]
    assert "engine.rs" not in text


def test_a_file_the_failure_names_in_quotes_is_shown(repo):
    """A simulated Rust update, 2026-12-04: a test compared the wrapper's version with the engine's and named
    ike-adblock/src/lib.rs only as the file it reads; it was not among the files shown, and every AI
    answered that it could not change it. A path in quotes is shown now; never a test list of the
    job's commands, a protected file or a file that does not exist."""
    ctx = load("autofix-context")
    (repo / "ike-adblock/src").mkdir(parents=True, exist_ok=True)
    (repo / "ike-adblock/src/lib.rs").write_text('const ENGINE_VERSION: &str = "1";\n')
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests/test_v.py").write_text("def test_v():\n    assert 0\n")
    (repo / "tests/test_other.py").write_text("def test_o():\n    pass\n")
    (repo / "tools").mkdir(exist_ok=True)
    (repo / "tools/fix-guard.py").write_text("x = 1\n")
    failure = ("$ python tools/shard-tests.py run tests/test_other.py\n"
               "tests/test_v.py:2: AssertionError\n"
               "E   where read_text = (PosixPath('/w') / 'ike-adblock/src/lib.rs').read_text\n"
               "    (ROOT / \"tools/fix-guard.py\").read_text() and 'ike/missing.py'\n")
    text, related = ctx.build(repo, failure, recent=False)
    assert related[:2] == ["tests/test_v.py", "ike-adblock/src/lib.rs"], related
    assert "tests/test_other.py" not in related and "tools/fix-guard.py" not in related
    assert "ike/missing.py" not in related
    assert "`ike-adblock/src/lib.rs`" in text.split("Files involved")[1]
    # a build script a failed command ran (tools/autofix-plan.py tool_ran): first, before the tool that ran it, so
    # that it is shown whole and rule 7 holds for it (2026-12-07)
    (repo / "tools/build-translate-runtime.sh").write_text("set -e\n")
    (repo / "tools/translate-update.py").write_text("x = 1\n" * 500)
    assert ctx.build(repo, SCRIPT_RAN, recent=False)[1] == ["tools/build-translate-runtime.sh",
                                                            "tools/translate-update.py"]
    assert ctx.ran_tool(SCRIPT_RAN.replace("build-translate-runtime.sh", "fix-guard.py"), repo) == []
    # the workflow the plan found the error in (rule 10): first too, from the failure's header alone, never one of
    # WORKFLOW_NEVER
    (repo / ".github/workflows/automerge.yml").write_text("name: x\n")
    header = "# Failure to fix\n\n%s.github/workflows/tests.yml, .github/workflows/automerge.yml (failed: " \
             ".github/workflows/tests.yml, job tests)\n\n## Job\n" % load("autofix-plan").WORKFLOW_LINE
    assert ctx.build(repo, header + APT_RENAMED, recent=False)[1][:1] == [".github/workflows/tests.yml"]
    assert ctx.workflow_at_fault("# x\n\n## Job\n" + header, repo) == []


def test_the_place_of_a_missing_name_comes_before_the_others(repo):
    """A simulated Qt update, 2026-12-04: a missing file of the test's home was named first, eight such places filled the
    excerpts and the budget, and ike/plasma.py, where the renamed method was called, was neither shown nor
    editable. The places of a missing name (what an update renames) come first; the others keep their order."""
    ctx = load("autofix-context")
    (repo / "ike").mkdir(exist_ok=True)
    for name in ("a", "b", "c", "d", "e", "f", "g", "h", "plasma"):
        (repo / ("ike/%s.py" % name)).write_text("x = 1\n" * 30)
    failure = "".join('  File "ike/%s.py", line 5, in f: FileNotFoundError: no such file\n' % n for n in "abcdefgh")
    failure += "  File \"ike/plasma.py\", line 9, in m: AttributeError: 'WebPage' object has no attribute 'audible'\n"
    text, related = ctx.build(repo, failure, recent=False)
    assert related[0] == "ike/plasma.py" and related[1:3] == ["ike/a.py", "ike/b.py"], related
    assert "### `ike/plasma.py`, lines" in text


def test_the_steps_of_a_test_are_shown_around_the_line_that_failed(repo):
    """A simulated Qt update, 2026-12-04: a test failed in its steps, which run inside I.K.E. from a file written for the
    run; the traceback named that file, and the AIs were shown the harness and not the test's steps. The line's own
    text is found in the test file the failure names, and the steps around it are shown; a line that is there
    twice, or in no test file the failure names, shows nothing."""
    ctx = load("autofix-context")
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "ike").mkdir(exist_ok=True)
    (repo / "ike/window.py").write_text("x = 1\n" * 20)
    steps = ["STEPS = '''"] + ["    step_%d()" % n for n in range(40)] + ["    twice()", "    twice()", "'''"]
    steps[25] = '    out["pulse"] = [win.timer.isActive(), 1,'
    (repo / "tests/test_tabs.py").write_text("\n".join(steps) + "\n")
    failure = ("FAILED tests/test_tabs.py::test_t - AssertionError: Traceback (most recent call last):\n"
               '    File "/tmp/pytest-of-x/pytest-1/test_t0/steps.py", line 66, in steps\n'
               '      out["pulse"] = [win.timer.isActive(), 1,\n'
               "                      ^^^^^^^^^\n"
               "  AttributeError: 'Window' object has no attribute 'timer'\n"
               '    File "/tmp/pytest-of-x/pytest-1/test_t0/steps.py", line 70, in steps\n'
               "      twice()\n"
               '  File "ike/window.py", line 5, in f: ValueError: x\n')
    assert ctx.step_places(failure, repo) == [("tests/test_tabs.py", 26)]
    text, related = ctx.build(repo, failure, recent=False)
    assert "### `tests/test_tabs.py`, lines 1-44 (the failure points at line 26)" in text
    assert text.index("`ike/window.py`, lines") < text.index("`tests/test_tabs.py`, lines")
    assert ctx.step_places(failure.replace("tests/test_tabs.py", "tests/test_none.py"), repo) == []


def test_the_code_a_failed_step_names_is_shown_before_the_step(repo):
    """A simulated Qt update, 2026-12-04: a step read an attribute of the window that was None; the traceback ended in the
    step, no line of I.K.E. was named, and the AIs were refused the file where the attribute is set ("not one of
    the files shown"). The names of the failed line lead to I.K.E.'s code that holds them, shown and editable."""
    ctx = load("autofix-context")
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "ike").mkdir(exist_ok=True)
    (repo / "ike/window.py").write_text("x = 1\n" * 50 + "        self._audio_timer = None\n" + "y = 2\n" * 50)
    (repo / "ike/other.py").write_text("z = 3\n")
    (repo / "tests/test_tabs.py").write_text("STEPS = '''\n    out = [win._audio_timer.isActive()]\n'''\n")
    failure = ("FAILED tests/test_tabs.py::test_t - AssertionError: Traceback (most recent call last):\n"
               '    File "/tmp/pytest-of-x/pytest-1/test_t0/steps.py", line 66, in steps\n'
               "      out = [win._audio_timer.isActive()]\n"
               "  AttributeError: 'NoneType' object has no attribute 'isActive'\n")
    text, related = ctx.build(repo, failure, recent=False)
    assert "### `ike/window.py`, lines 21-81 (the failure points at line 51)" in text
    assert text.index("`ike/window.py`, lines") < text.index("`tests/test_tabs.py`, lines")
    assert related[:2] == ["ike/window.py", "tests/test_tabs.py"]


def test_the_fixes_earlier_rounds_left_on_the_branch_are_shown_with_the_code(repo, monkeypatch):
    """A simulated Qt update, 2026-12-05: an answer kept as progress had put a line at the top of ike/window.py that made
    the later answers fail. The AIs were shown the file as it was by then and could not tell that line from
    I.K.E.'s own code: none took it away. What the earlier rounds changed in the files involved is shown, as it
    was committed: no word on which change is right."""
    ctx = load("autofix-context")

    def commit(message, path, text):
        (repo / path).write_text(text)
        git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", message)
    assert ctx.kept_fixes(repo, ["ike/window.py"]) == ""                        # no main to compare with
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert ctx.kept_fixes(repo, ["ike/window.py"]) == ""                        # nothing kept yet
    commit("the update itself", "ike/blocker.py", "BLOCK = False\n")
    commit('autofix: attempt 1 after a failure of "Tests"', "ike/window.py", "ALIAS = 1\ndef width():\n    return 10\n")
    commit("a person's change", "ike/window.py", "ALIAS = 1\ndef width():\n    return 11\n")
    commit('autofix: attempt 2 after a failure of "Tests"', "ike/blocker.py", "BLOCK = None  # ``` a fence\n")
    text = ctx.kept_fixes(repo, ["ike/window.py", "tests/test_window.py"])
    assert "+ALIAS = 1" in text and "return 11" not in text and "BLOCK" not in text
    assert "An earlier round's fix (" in text and "correct them or take them away" in text
    assert "diff --git" not in text and text.count("```") == 2
    both = ctx.kept_fixes(repo, ["ike/window.py", "ike/blocker.py"])
    assert both.index("BLOCK = None") < both.index("+ALIAS = 1") and both.count("```") == 2      # the newest first
    assert "-BLOCK = True" not in both                                           # the update is not an AI's fix
    assert ctx.kept_fixes(repo, ["tests/test_window.py"]) == ""
    failure = 'File "%s/ike/window.py", line 2, in width\nValueError: no\n' % repo
    whole = ctx.build(repo, failure, recent=False)[0]
    assert whole.index("### `ike/window.py`, lines") < whole.index("## What the fixes of earlier rounds changed")
    # a fix AUTOMAT took back since (tools/automat-repair.py, docs/automat/JAMS.md 67) is no longer in the code:
    # it is not shown as kept, and the plan does not tell the next answer to start from it
    plan = load("autofix-plan")
    monkeypatch.chdir(repo)
    git(repo, "update-ref", "refs/remotes/origin/automation/update/x", "HEAD")
    first, second = git(repo, "rev-list", "--grep=^autofix:", "HEAD").split()[::-1]
    assert [ln[7:47] for ln in plan.earlier_fixes("automation/update/x").splitlines() if ln.startswith("commit ")] == [
        first, second]
    (repo / "ike/blocker.py").write_text("BLOCK = False\n")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam",
        "repair: 1 fix(es) whose own proof failed taken back (tools/automat-repair.py, no AI)\n\nTaken back: %s\n" % second)
    git(repo, "update-ref", "refs/remotes/origin/automation/update/x", "HEAD")
    left = plan.earlier_fixes("automation/update/x")
    assert left.startswith("commit %s autofix: attempt 1 " % first) and "+ALIAS = 1" in left and "BLOCK" not in left
    both = ctx.kept_fixes(repo, ["ike/window.py", "ike/blocker.py"])
    assert "+ALIAS = 1" in both and "BLOCK" not in both and both.count("An earlier round's fix (") == 1


def test_job_logs_are_read_with_their_colour_codes(monkeypatch):
    """2026-11-19: newer gh refuses to print a job log with escape sequences
    unless asked, and no assistant got the error. Older gh lacks the flag."""
    import types
    calls = []

    def fake(cmd, **kw):
        calls.append(cmd)
        if "--allow-escape-sequences" in cmd and fake.old:
            return types.SimpleNamespace(returncode=1, stdout="", stderr="unknown flag: --allow-escape-sequences")
        return types.SimpleNamespace(returncode=0, stdout="\x1b[31mF401\x1b[0m", stderr="")
    for old in (False, True):
        fake.old = old
        calls.clear()
        monkeypatch.setattr(plan_tool.subprocess, "run", fake)
        assert plan_tool.gh_api("repos/x/actions/jobs/1/logs", raw=True) == "\x1b[31mF401\x1b[0m"
        assert calls[0] == ["gh", "api", "--allow-escape-sequences", "repos/x/actions/jobs/1/logs"]
        assert len(calls) == (2 if old else 1)


# --- 1.1.16: the engine update, one rule for everyone, the chain ----------------

WRAPPER_PATHS = ["ike-adblock/src/lib.rs", "vendor/adblock/__init__.py", "ike/blocker.py", "ike/scriptlets.py"]
NEVER_PATHS = ["ike-adblock/Cargo.toml", "ike-adblock/Cargo.lock", "ike-adblock/build.rs",
               "vendor/adblock/adblock.pyi", "ike/resources/darkreader-data.json", "ike/resources/ubo-scriptlets.json",
               "ike/resources/icons/sets/a.svg", "docs/THIRD-PARTY.md", ".github/workflows/tests.yml"]


def test_the_reserves_never_promise_what_the_checker_refuses(repo, tmp_path):
    """One rule for the reserves and the checker (tools/automat-rules.py): what a reserve may edit is exactly
    what the checker accepts."""
    reserve, rules = load("autofix-reserve"), load("automat-rules")
    for path in WRAPPER_PATHS + NEVER_PATHS + ["ike/window.py", "tests/test_x.py", "tools/x.py", "docs/x.md"]:
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text("x\n")
        try:
            reserve.apply_edits(repo, [{"file": path, "find": "x\n", "replace": "y\n"}])
            applied = True
        except ValueError:
            applied = False
        (repo / path).write_text("x\n")
        checker_ok = rules.allowed_path(path) == ""
        assert applied is checker_ok, path                # never more than the checker, never less
        if path in WRAPPER_PATHS:
            assert applied, path                          # I.K.E.'s own wrapper of the engine
        if path in NEVER_PATHS:
            assert not applied, path


@pytest.mark.parametrize("groq, why", [
    ([429], "quota"),
    ([500, 500], "server errors"),
    (["not json", "still not json"], "no usable answer"),
    ([413], "request too large"),
])
def test_openrouter_is_reached_when_groq_cannot_fix(repo, tmp_path, groq, why):
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    good = json.dumps({"summary": "ok", "edits": [{"file": "ike/window.py", "find": "    return 10\n",
                                                  "replace": "    return 11\n"}]})
    seen = []
    env = {"GROQ_API_KEY": "k", "OPENROUTER_API_KEY": "k2", "AUTOFIX_GROQ_MODELS": "g1",
           "AUTOFIX_OPENROUTER_MODELS": "o1:free"}
    orig_sleep = reserve.time.sleep
    reserve.time.sleep = lambda s: None
    try:
        reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                     env=env, opener=_opener(list(groq) + [good], seen))
    finally:
        reserve.time.sleep = orig_sleep
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and out["model"] == "OpenRouter / o1:free", (why, out)
    assert seen[-1][0].startswith("https://openrouter.ai/"), why


def step_script(name, workflow="autofix.yml"):
    """The shell of one step of a workflow (its "run: |" block), without a YAML
    library. A step may carry an anchor on the line before its name
    ("- &closed-room" then "name: ...")."""
    import textwrap
    lines = (WORKFLOWS / workflow).read_text().splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.strip() == "- name: %s" % name or (
        ln.strip() == "name: %s" % name and lines[i - 1].strip().startswith("- &")))
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    indent = len(lines[run]) - len(lines[run].lstrip())
    body = []
    for ln in lines[run + 1:]:
        if ln.strip() and len(ln) - len(ln.lstrip()) <= indent:
            break
        body.append(ln)
    return textwrap.dedent("\n".join(body)) + "\n"


def test_links_left_in_autofix_are_never_followed_by_the_reserves(repo, tmp_path):
    """1.1.18: a link in .autofix/ (the context the reserves read) would make the
    runner read any file it can and send it to a reserve."""
    import urllib.error
    (tmp_path / "secret").write_text("RUNNER-ONLY-SECRET\n")
    (repo / ".autofix").mkdir(exist_ok=True)
    (repo / ".autofix/failure.md").write_text(FAILURE)                     # the runner's copy
    reserve = load("autofix-reserve")
    (repo / ".autofix/context.md").unlink(missing_ok=True)
    (repo / ".autofix/context.md").symlink_to(tmp_path / "secret")
    seen = []

    def opener(req, timeout=0):
        seen.append(req.data)
        raise urllib.error.HTTPError(req.full_url, 400, "unknown model", {}, None)
    (tmp_path / "prompt.md").write_text("RULES")
    reserve.main(["--workdir", str(repo), "--prompt", str(tmp_path / "prompt.md"),
                  "--status", str(tmp_path / "status.json")],
                 env={"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1"}, opener=opener)
    assert seen and all(b"RUNNER-ONLY-SECRET" not in s for s in seen)
    assert b"F401" in seen[0]                                               # the real failure went


def test_the_tools_run_git_without_the_agents_settings(repo, tmp_path):
    """1.1.18: autofix-reserve.py runs git on the tree as the checker does: no
    external diff, text conversion, fsmonitor or global configuration."""
    reserve = load("autofix-reserve")
    hit = tmp_path / "ran"
    with open(repo / ".git" / "config", "a") as f:
        f.write('[diff "x"]\n    textconv = "sh -c \'touch %s; cat\' --"\n'
                '[core]\n    fsmonitor = "touch %s"\n' % (hit, hit))
    (repo / ".gitattributes").write_text("*.py diff=x\n")
    (repo / "ike/window.py").write_text("def width():\n    return 13\n")
    assert "return 13" in reserve.diff_of(repo)
    reserve.undo(repo, ["ike/window.py"])
    assert "return 10" in (repo / "ike/window.py").read_text()
    assert not hit.exists()


def test_edits_copied_with_line_numbers_or_trailing_spaces_still_apply(repo):
    """2026-11-19 (giro 2): Groq's edits were right but copied with the excerpts'
    line numbers, and nothing matched."""
    reserve = load("autofix-reserve")
    numbered = [{"file": "ike/window.py", "find": "    1  def width():\n    2      return 10\n",
                 "replace": "    1  def width():\n    2      return 11\n"}]
    assert reserve.apply_edits(repo, numbered) == ["ike/window.py"]
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"
    spaced = [{"file": "ike/window.py", "find": "    return 11   ", "replace": "    return 12"}]
    reserve.apply_edits(repo, spaced)
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 12\n"
    with pytest.raises(ValueError):                     # still exactly once, still exact text
        reserve.apply_edits(repo, [{"file": "ike/window.py", "find": "return 99", "replace": "x"}])


def test_an_answer_without_edits_is_asked_again_and_a_short_limit_is_waited_out(repo, tmp_path):
    """2026-11-19 (giro 2): OpenRouter named the cause and gave no edit, and that
    ended the chain; Groq's second try hit its per-minute limit at once."""
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    good = json.dumps({"summary": "ok", "edits": [{"file": "ike/window.py", "find": "    return 10\n",
                                                  "replace": "    return 11\n"}]})
    words = json.dumps({"summary": "The enum moved to DownloadState.", "edits": []})
    slept = []
    orig = reserve.time.sleep
    reserve.time.sleep = slept.append
    try:
        seen = []
        reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                     env={"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1"},
                     opener=_opener([words, (429, {"Retry-After": "7"}), good], seen))
    finally:
        reserve.time.sleep = orig
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and out["model"] == "Groq / g1", out
    assert len(seen) == 3 and 8 in slept
    git(repo, "checkout", "-q", "--", ".")
    # an explicit "fixable": false of two providers still ends it (1.1.19: two
    # models of one provider no longer do, autofix trial 4)
    no = json.dumps({"summary": "Un server era giù.", "fixable": False, "edits": []})
    seen = []
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env={"GROQ_API_KEY": "k", "OPENROUTER_API_KEY": "k2"}, opener=_opener([no, no, no, no], seen))
    assert json.loads(status.read_text())["result"] == "none"
    asked = [s[0] for s in seen]
    assert any("groq" in u for u in asked) and any("openrouter" in u for u in asked), asked


def _run_reserves(repo, tmp_path, answers, env, seen=None):
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    seen = [] if seen is None else seen
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env=env, opener=_opener(answers, seen))
    return json.loads(status.read_text())


GOOD = json.dumps({"summary": "Corretto.", "edits": [{"file": "ike/window.py", "find": "    return 10\n",
                                                      "replace": "    return 11\n"}]})
NOT_FIXABLE = json.dumps({"summary": "Non si corregge.", "fixable": False, "edits": []})


def test_one_model_giving_up_does_not_stop_the_reserves(repo, tmp_path):
    """1.1.18: one model answering "fixable": false stopped the whole chain;
    now the next one is asked, and only two models agreeing stop it."""
    seen = []
    out = _run_reserves(repo, tmp_path, [NOT_FIXABLE, GOOD],
                        {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g2"}, seen)
    assert out["result"] == "ok" and out["model"] == "Groq / g2" and len(seen) == 2, out
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"
    git(repo, "checkout", "-q", "--", ".")
    # one "not fixable", then nothing usable from the others: still "none", with its words
    out = _run_reserves(repo, tmp_path, [NOT_FIXABLE, 429],
                        {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g2"})
    assert out["result"] == "none" and out["model"] == "Groq / g1", out
    assert "Non si corregge." in (repo / ".autofix/summary.md").read_text()
    # the same model twice is not two opinions
    seen = []
    out = _run_reserves(repo, tmp_path, [NOT_FIXABLE, NOT_FIXABLE, GOOD],
                        {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g1, g2"}, seen)
    assert out["result"] == "ok" and len(seen) == 3, out


@pytest.mark.parametrize("bad", [
    json.dumps({"summary": "x", "edits": [{"file": ["ike/window.py"], "find": "a", "replace": "b"}]}),
    json.dumps({"summary": "x", "edits": "ike/window.py"}),
    json.dumps({"summary": ["x"], "fixable": True, "edits": [{"file": "ike/window.py", "find": 3, "replace": None}]}),
    json.dumps([1, 2, 3]),
    "{\"edits\": [}",
])
def test_a_malformed_answer_moves_to_the_next_model(repo, tmp_path, bad):
    """1.1.18: a list as "file" (TypeError) or content that is not text crashed
    the whole reserve step; now the next model is asked."""
    out = _run_reserves(repo, tmp_path, [bad, bad, GOOD],
                        {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g2"})
    assert out["result"] == "ok" and out["model"] == "Groq / g2", out


def test_answers_that_are_not_text_or_raise_move_to_the_next_model(repo, tmp_path):
    import json as json_
    reserve = load("autofix-reserve")
    with pytest.raises(ValueError):
        reserve.parse({"edits": []})
    # content given as a list of parts is read; any other content is no answer
    parts = [{"type": "text", "text": GOOD}]

    def opener(answers):
        def open_(req, timeout=0):
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return _Answer(json_.dumps({"choices": [{"message": {"content": a}}]}).encode())
        return open_
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    args = ["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)]
    env = {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1, g2, g3"}
    reserve.main(args, env=env, opener=opener([{"odd": 1}, 42, RuntimeError("boom"), parts]))
    out = json_.loads(status.read_text())
    assert out["result"] == "ok" and out["model"] == "Groq / g3", out
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"


def test_what_a_model_writes_cannot_command_the_workflow(repo, tmp_path, capsys):
    """1.1.18: a model's text printed to the log could start a GitHub workflow
    command (::add-mask::, ::set-output::, ::stop-commands::...)."""
    reserve = load("autofix-reserve")
    nasty = "x\n::error::pwned\r\n::stop-commands::tok ::warning::y :::z"
    clean = reserve.for_log(nasty)
    assert "\n" not in clean and "\r" not in clean and " " not in clean and "::" not in clean
    # nor what tells whose account it was in a provider's words (2026-12-20: Groq's 429 named the account's
    # organisation in a public job's log), whole or cut short by the provider's words' own limit; a model's name,
    # a file's, a test's and a commit stay as they are
    tail = "01ab" * 6
    for said in ("organization `org_%s` on TPM" % tail, "org-%s." % tail, "user_01abcdef_gh23jk45", "of who@example.org",
                 "id 0F" + "0f" * 15, "12345678-90ab-cdef-1234-567890abcdef", "in project 123456789012"):
        assert not re.search(r"\d{4}|example", reserve.for_log(said)) and "(id)" in reserve.for_log(said), said
    cut = reserve.error_words(json.dumps({"error": {"message": "x" * 125 + " in organization `org_%s`" % tail}}))
    assert cut.endswith("(id)") and "01ab" not in cut
    for plain in ("tests/test_automat_stall_1125.py test_money_asked_never_expires at " + "a1" * 20,
                  "nvidia/nemotron-3-ultra-550b-a55b:free gsk_TESTONLY", "a key-value-store of the user-agent"):
        assert reserve.for_log(plain) == plain
    bad = json.dumps({"summary": "x", "edits": [{"file": "ike/x.py\n::error::injected", "find": "a", "replace": "b"}]})
    _run_reserves(repo, tmp_path, [bad, bad], {"GROQ_API_KEY": "k", "AUTOFIX_GROQ_MODELS": "g1"})
    printed = capsys.readouterr().out
    assert "injected" in printed
    assert not any(line.lstrip().startswith("::") for line in printed.splitlines()), printed


DISPATCH = ROOT / ".github" / "actions" / "automat-dispatch" / "action.yml"
BOT = "github-actions[bot]"
AUTOFIX = "workflow run autofix.yml --ref main -f run_id=42"


def _dispatch(tmp_path, ask, branch, event="workflow_dispatch", actor=BOT, again=False, every_run="false",
              head="", answers=(0,)):
    """The one step of .github/actions/automat-dispatch, run with a run's variables and a gh that records its calls
    (answering with the exit codes given, in turn); sleep returns at once."""
    run = DISPATCH.read_text().split("      run: |\n", 1)[1]
    script = "\n".join(line[8:] for line in run.splitlines())
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    (tmp_path / "answers").write_text("".join("%d\n" % a for a in answers))
    (bin_ / "gh").write_text('#!/bin/sh\necho "$*" >> "%s/calls"\nc=$(head -n 1 "%s/answers")\n'
                             'sed -i 1d "%s/answers"\nexit "${c:-0}"\n' % ((tmp_path,) * 3))
    (bin_ / "sleep").write_text("#!/bin/sh\nexit 0\n")
    for tool in ("gh", "sleep"):
        (bin_ / tool).chmod(0o755)
    env = {"PATH": "%s:/usr/bin:/bin" % bin_, "ASK": ask, "EVERY_RUN": every_run, "GITHUB_REF_NAME": branch,
           "GITHUB_HEAD_REF": head, "GITHUB_EVENT_NAME": event, "GITHUB_ACTOR": actor,
           "GITHUB_TRIGGERING_ACTOR": BOT if again else actor, "GITHUB_RUN_ATTEMPT": "2" if again else "1",
           "GITHUB_RUN_ID": "42", "GITHUB_SHA": "abc"}
    code = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True).returncode
    calls = tmp_path / "calls"
    return code, calls.read_text().splitlines() if calls.exists() else []


@pytest.mark.parametrize("ask, branch, kw, asked", [
    # a dispatch of the automation on main (its branches: the test after this one; review 2 of 1.1.19, H2)
    ("fix", "automation/daily-maintenance", {}, None),           # the combined candidate, gone on 2026-12-07
    ("fix", "main", {}, AUTOFIX),
    # a person's branch or a person's run: nothing (their failure reaches the fix by workflow_run)
    ("fix", "claude/x", {}, None),
    ("fix", "automation/other/x", {}, None),
    ("fix", "automation/update/x", {"actor": "someone"}, None),
    ("fix", "main", {"event": "push", "actor": "someone"}, None),
    # 2026-11-23: a pull request's run started again reads its own branch, never "<number>/merge"
    ("fix", "7/merge", {"event": "pull_request", "head": "automation/update/security-x", "again": True}, AUTOFIX),
    ("fix", "7/merge", {"event": "pull_request", "head": "automation/update/x"}, None),
    ("fix", "7/merge", {"event": "pull_request", "head": "claude/x", "again": True}, None),
    # Security's findings: every run but a pull request's (its first pull request run comes by workflow_run)
    ("fix", "main", {"event": "schedule", "actor": "someone", "every_run": "true"}, AUTOFIX),
    ("fix", "main", {"event": "push", "actor": "someone", "every_run": "true"}, AUTOFIX),
    ("fix", "7/merge", {"event": "pull_request", "head": "automation/update/x", "every_run": "true"}, None),
    ("fix", "7/merge", {"event": "pull_request", "head": "automation/update/x", "every_run": "true", "again": True},
     AUTOFIX),
    # a passed dispatch: on main the release notice; never a run started again (a pull request's
    # commit would be its merge commit)
    ("merge", "main", {}, "workflow run release-ready.yml --ref main"),
    ("merge", "7/merge", {"event": "pull_request", "head": "automation/update/x", "again": True}, None),
    ("merge", "automation/update/x", {"actor": "someone"}, None),
])
def test_the_automations_own_runs_hand_on_their_result(tmp_path, ask, branch, kw, asked):
    """2026-11-19: runs started with GITHUB_TOKEN send no workflow_run, so a failing maintenance candidate never
    reached the automatic fix and a passed one was never merged: tests.yml, arch.yml and security.yml ask with a
    dispatch, through one action (2026-12-07: three copies had drifted), on main and the automation's branches."""
    assert _dispatch(tmp_path, ask, branch, **kw) == (0, [asked] if asked else [])



def test_every_branch_the_judge_merges_hands_on_its_result(tmp_path):
    """2026-12-21 (the complexity review): the dispatch's own list of AUTOMAT's branches had drifted from the
    judge's (tools/automerge.py verified_branch): a reserved part's repair (rule 11) was judged and fixed, but the
    end of its runs went to nobody. Each kind of branch the judge merges hands a failure to the fix and a pass to
    the judge; a trial's branch, never merged, hands on nothing."""
    merge, rules = load("automerge"), load("automat-rules")
    branches = [merge.FIX_MAIN, rules.PROOF_FIX, rules.reserved_branch(sorted(rules.OWN_NEVER)[0]),
                rules.reserved_branch(sorted(rules.WORKFLOW_NEVER)[0]), merge.UPDATE_PREFIX + "crates",
                merge.BUILDER_PREFIX + "darkreader"]
    for branch in branches + [merge.UPDATE_PREFIX + "security-sandbox", merge.ARCH_TESTING_PREFIX + "2026-12-21"]:
        # the judge's branches are the plan's (2026-12-21: two lists had drifted; tools/automat-rules.py own_branch)
        assert merge.verified_branch(branch) and plan_tool.fixable(branch), branch
    for branch in ("automation/trial/autofix-main", "claude/x"):
        assert not merge.verified_branch(branch) and not plan_tool.fixable(branch), branch
    # the two differences, named in tools/automat-rules.py: main's fix goes to FIX_MAIN, and the plan fixes no work of
    # a name it does not know, which the judge would still merge when fully verified (CLAUDE.md: automation/update/*)
    assert plan_tool.fixable("main") and not merge.verified_branch("main")
    assert merge.verified_branch("automation/update/no-such-id") and not plan_tool.fixable("automation/update/no-such-id")
    for branch in branches:
        assert _dispatch(tmp_path, "fix", branch) == (0, [AUTOFIX]), branch
        (tmp_path / "calls").unlink()
        assert _dispatch(tmp_path, "merge", branch) == (0, ["workflow run automerge.yml --ref main -f sha=abc"]), branch
        (tmp_path / "calls").unlink()
    assert _dispatch(tmp_path, "fix", "automation/trial/autofix-main") == (0, [])


def test_a_missing_name_comes_with_its_other_uses(repo):
    """2026-11-19 (giro 2): after a simulated PyQt change a reserve wrote
    DownloadState.Completed, then went back to the error itself; the right
    form was in ike/dialogs.py all along. 2026-12-06 (a simulated update of the system's modules): the other
    uses may hold the same break (a removed function called in four files), so they are
    not called "code that works" and their files are editable like every file shown."""
    ctx = load("autofix-context")
    (repo / "ike/app.py").write_text("from x import R as DR\n\n\ndef tick(st):\n    return st == DR.DownloadInProgress\n"
                                     "\n\ndef done(st):\n    return st == DR.DownloadInProgress\n")
    (repo / "ike/dialogs.py").write_text("def state(d):\n    S = R.DownloadState\n    return S.DownloadInProgress\n")
    failure = ('  File "/x/ike/app.py", line 5, in tick\n'
               "AttributeError: type object 'R' has no attribute 'DownloadInProgress'\n")
    text, related = ctx.build(repo, failure, recent=False)     # the latest commits' files: their own test
    part = text.split("# The same names elsewhere in I.K.E.", 1)[1]
    assert "`ike/dialogs.py` uses `DownloadInProgress`" in part and "S = R.DownloadState" in part
    assert "ike/app.py" not in part.split("Files involved")[0]   # never the failing file's own mistakes
    assert related == ["ike/app.py", "ike/dialogs.py"]           # the error's file first, then what is shown
    assert "code that works" not in part and "Compare" not in part
    # never a file no fix may change, though it is shown
    (repo / "ike/updater.py").write_text("def state(d):\n    return R.DownloadInProgress\n")
    (repo / "ike/dialogs.py").unlink()
    text, related = ctx.build(repo, failure, recent=False)
    assert "`ike/updater.py` uses `DownloadInProgress`" in text and related == ["ike/app.py"]
    assert "same names elsewhere" not in ctx.build(repo, "ImportError: x\n")[0]


def test_after_two_attempts_the_issue_says_what_failed_and_whom_to_ask(tmp_path):
    """2026-11-19: when two automatic fixes did not pass, the issue said only "servono le tue mani". Since
    2026-12-03 this issue says what failed and that Claude is asked."""
    import os
    import subprocess
    script = step_script("Tell the owner")
    temp = tmp_path / "runner"
    (temp / "failure").mkdir(parents=True)
    (temp / "failure" / "failure.md").write_text("## Job `tests`\nAttributeError: no attribute 'Completed'\n")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "gh").write_text('#!/bin/sh\nfor a in "$@"; do last="$a"; done\n'
                             'case "$*" in *"issue create"*|*"issue comment"*) cp "$last" "%s";; esac\nexit 0\n'
                             % (tmp_path / "body.md"))
    (bin_ / "gh").chmod(0o755)
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]),
               ACTION="issue", REASON="2 automatic fixes did not make it pass", WORKFLOW="Tests",
               CHECKOUT="d0b6c21", GUARD="skipped", PUBLISH="skipped",
               RUN_URL="https://example.test/run", GH_TOKEN="x", GH_REPO="o/r")
    run = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    body = (tmp_path / "body.md").read_text()
    assert "2 automatic fixes did not make it pass" in body and "Run: https://example.test/run" in body
    assert "Apri una conversazione con Claude e incolla il link di questa issue" in body


def _issue_body(tmp_path, summary, **env_):
    import os
    import subprocess
    script = step_script("Tell the owner")
    temp = tmp_path / "runner"
    (temp / "autofix").mkdir(parents=True)
    (temp / "failure").mkdir()
    (temp / "autofix" / "summary.md").write_text(summary)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "gh").write_text('#!/bin/sh\nfor a in "$@"; do last="$a"; done\n'
                             'case "$*" in *"issue create"*|*"issue comment"*) cp "$last" "%s";; esac\nexit 0\n'
                             % (tmp_path / "body.md"))
    (bin_ / "gh").chmod(0o755)
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]),
               ACTION="fix", REASON="", WORKFLOW="Tests", CHECKOUT="d0b6c21", HEAD_SHA="abc1234def",
               GUARD="failure", PUBLISH="skipped",
               RUN_URL="https://example.test/run", GH_TOKEN="x", GH_REPO="o/r")
    env.update(env_)
    run = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    return (tmp_path / "body.md").read_text()


@pytest.mark.parametrize("change, ok", [
    ({"tests/test_x.py": "def test_a():\n    pass\n"}, False),                              # one test less
    ({"tests/conftest.py": "def pytest_collection_modifyitems(items):\n    items.clear()\n"}, False),
    ({"tests/test_x.py": "def test_a():\n    pass\n\n\ndef test_b():\n    pass\n\n\ndel test_b\n"}, False),
    ({"tests/test_y.py": "def test_c():\n    pass\n"}, True),                               # one more
    ({"ike/x.py": "X = 2\n"}, True),
    # 1.1.18 (second review): a new test does not hide a dropped one
    ({"tests/test_x.py": "def test_a():\n    pass\n", "tests/test_y.py": "def test_c():\n    pass\n"}, False),
])
def test_tests_yml_refuses_a_change_that_runs_fewer_tests(tmp_path, change, ok):
    """1.1.18 (review): whatever way a fix finds to drop a test, the tests of an
    automatic, maintenance or ChatGPT branch count the tests pytest would run
    against the commit the branch starts from."""
    import os
    import subprocess
    import sys
    import textwrap
    lines = (WORKFLOWS / "tests.yml").read_text().splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.strip() == "- name: No tests lost")
    assert "startsWith(github.head_ref, 'chatgpt/')" in "\n".join(lines[start:start + 5])
    run_at = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    body = []
    for ln in lines[run_at + 1:]:
        if ln.strip() and len(ln) - len(ln.lstrip()) <= 8:
            break
        body.append(ln)
    script = textwrap.dedent("\n".join(body)) + "\n"

    def g(cwd, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(cwd), *a],
                              capture_output=True, text=True, check=True).stdout.strip()
    bare = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(bare))
    work = tmp_path / "work"
    g(tmp_path, "init", "-q", "-b", "main", str(work))
    (work / "tests").mkdir()
    (work / "ike").mkdir()
    (work / "tests/test_x.py").write_text("def test_a():\n    pass\n\n\ndef test_b():\n    pass\n")
    (work / "ike/x.py").write_text("X = 1\n")
    # as the real pyproject.toml: its -q made the count -qq, with no test ids (second review)
    (work / "pyproject.toml").write_text('[tool.pytest.ini_options]\ntestpaths = ["tests"]\naddopts = "-q"\n')
    g(work, "add", "-A")
    g(work, "commit", "-qm", "base")
    g(work, "remote", "add", "origin", str(bare))
    g(work, "push", "-q", "origin", "main")
    g(work, "checkout", "-q", "-b", "automation/autofix-main")
    for rel, text in change.items():
        (work / rel).write_text(text)
    g(work, "add", "-A")
    g(work, "commit", "-qm", "fix")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "python").symlink_to(sys.executable)
    temp = tmp_path / "runner"
    temp.mkdir()
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]))
    run = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env, capture_output=True, text=True,
                         timeout=300)
    assert (run.returncode == 0) is ok, run.stdout + run.stderr
    assert "Tests here: " in run.stdout and "no comparison" not in run.stdout, run.stdout
    if not ok:
        assert "lost: tests/test_x.py::test_b" in run.stdout or "test_b" in run.stdout


def test_no_dead_parts_in_the_workflows():
    """1.1.18: tests.yml offered workflow_call (nothing called it), the test
    environment claimed autofix.yml used it, and a refusal was copied to a
    file nobody read."""
    tests = (WORKFLOWS / "tests.yml").read_text()
    assert "workflow_call" not in tests and "inputs." not in tests
    callers = [p.name for p in WORKFLOWS.glob("*.yml") if "uses: ./.github/workflows/tests.yml" in p.read_text()]
    assert callers == []
    env = (ROOT / ".github/actions/ike-test-env/action.yml").read_text()
    users = [p.name for p in WORKFLOWS.glob("*.yml") if "uses: ./.github/actions/ike-test-env" in p.read_text()]
    # 1.1.18: the sandbox job uses it too; draft: 2026-11-29; AUTOMAT's simple chain (2026-12-01) runs the
    # failing tests in it (the old chain's job try left on 2026-12-03); the weekly
    # fingerprinting proof (2026-12-07)
    assert sorted(users) == ["automat-fix.yml", "draft-tests.yml", "fingerprint-proof.yml",
                             "security.yml", "tests.yml"]
    assert "autofix.yml:" not in env and "shared by tests.yml and autofix.yml" not in env
    assert "guard-refused.md" not in (WORKFLOWS / "autofix.yml").read_text()


def test_a_gone_openrouter_model_is_replaced_by_one_offered_now(repo, tmp_path):
    """1.1.18 (seen in the first real trial: a listed free model answered 404):
    the chain asks OpenRouter for its free models now and tries the largest
    ones, never an id of an odd shape and never one already tried."""
    import json
    reserve = load("autofix-reserve")
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    good = json.dumps({"summary": "Corretto.", "fixable": True, "edits": [
        {"file": "ike/window.py", "find": "    return 10\n", "replace": "    return 11\n"}]})
    listing = {"data": [
        {"id": "small/model:free", "context_length": 8000},
        {"id": "big/model:free", "context_length": 200000},
        {"id": "paid/model", "context_length": 900000},
        {"id": "bad id; rm -rf /:free", "context_length": 900000},
        {"id": "gone/a:free", "context_length": 500000},
        {"id": "mid/model:free", "context_length": 64000}]}
    seen = []

    def opener(req, timeout=0):
        if req.full_url.endswith("/models"):
            seen.append(("list", req.get_header("Authorization")))
            return _Answer(json.dumps(listing).encode())
        model = json.loads(req.data)["model"]
        seen.append(("ask", model))
        if model == "gone/a:free":
            raise __import__("urllib.error").error.HTTPError(req.full_url, 404, "gone", {}, None)
        if model == "big/model:free":
            return _Answer(json.dumps({"choices": [{"message": {"content": "not json"}}]}).encode())
        return _Answer(json.dumps({"choices": [{"message": {"content": good}}]}).encode())

    env = {"OPENROUTER_API_KEY": "sk-or-TESTONLY", "AUTOFIX_OPENROUTER_MODELS": "gone/a:free"}
    status = tmp_path / "status.json"
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)],
                 env=env, opener=opener)
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and out["model"] == "OpenRouter / mid/model:free", (out, seen)
    asked = [m for kind, m in seen if kind == "ask"]
    assert asked[0] == "gone/a:free" and "big/model:free" in asked and asked[-1] == "mid/model:free"
    assert not any(m in asked for m in ("paid/model", "small/model:free", "bad id; rm -rf /:free"))
    assert [k for k, _m in seen].count("list") == 1          # the list is asked for once


def test_no_openrouter_list_means_the_chain_simply_goes_on():
    reserve = load("autofix-reserve")

    def broken(req, timeout=0):
        raise OSError("no network")
    assert reserve.free_models("k", broken) == []

    def odd(req, timeout=0):
        return _Answer(b'{"data": "nope"}')
    assert reserve.free_models("k", odd) == []


# --- final review of 1.1.18: error simulations --------------------------------------

class _Cut:
    """An answer cut off while it was read."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        import http.client
        raise http.client.IncompleteRead(b"{")


NOPE = json.dumps({"summary": "x", "edits": [{"file": "ike/window.py", "find": "not there", "replace": "y"}]})
A_LIST = json.dumps({"summary": "x", "edits": [{"file": ["ike/window.py"], "find": "    return 10\n",
                                                 "replace": "    return 11\n"}]})


def _timeout():
    return TimeoutError("timed out")


def _refused():
    import urllib.error
    return urllib.error.URLError(ConnectionRefusedError(111, "refused"))


@pytest.mark.parametrize("name, answers, model, requests", [
    ("malformed JSON", ["not json", "{\"edits\": [", GOOD], "Groq / g2", 3),
    ("edits that do not apply", [NOPE, NOPE, GOOD], "Groq / g2", 3),
    ("a list where a file name should be", [A_LIST, A_LIST, GOOD], "Groq / g2", 3),
    ("429", [429, GOOD], "Groq / g2", 2),
    ("404 model gone", [404, GOOD], "Groq / g2", 2),
    # the id the test had before the models were forced to ":free" (No tests lost)
    pytest.param("413 too large: the next provider", [413, GOOD], "OpenRouter / o1:free", 2,
                 id="413 too large: the next provider-answers5-OpenRouter / o1-2"),
    # the id the test had before the models were forced to ":free" (No tests lost)
    pytest.param("401 key refused: the next provider", [401, GOOD], "OpenRouter / o1:free", 2,
                 id="401 key refused: the next provider-answers6-OpenRouter / o1-2"),
    # the id the test had before the models were forced to ":free" (No tests lost)
    pytest.param("403 key refused: the next provider", [403, GOOD], "OpenRouter / o1:free", 2,
                 id="403 key refused: the next provider-answers7-OpenRouter / o1-2"),
    ("timeout: once more, then the next model", [_timeout, _timeout, GOOD], "Groq / g2", 3),
    ("connection refused", [_refused, _refused, GOOD], "Groq / g2", 3),
    ("an answer cut off", [_Cut, _Cut, GOOD], "Groq / g2", 3),
])
def test_reserve_error_simulations(repo, tmp_path, monkeypatch, name, answers, model, requests):
    import urllib.error
    reserve = load("autofix-reserve")
    monkeypatch.setattr(reserve.time, "sleep", lambda s: None)
    _reserve_repo(repo)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status = tmp_path / "status.json"
    seen, queue = [], list(answers)

    def opener(req, timeout=0):
        seen.append((req.full_url.split("/")[2], json.loads(req.data)["model"]))
        a = queue.pop(0)
        if isinstance(a, int):
            raise urllib.error.HTTPError(req.full_url, a, "err", {}, None)
        if callable(a):
            got = a()
            if isinstance(got, Exception):
                raise got
            return got
        return _Answer(json.dumps({"choices": [{"message": {"content": a}}]}).encode())
    env = {"GROQ_API_KEY": "gsk_TESTONLY", "AUTOFIX_GROQ_MODELS": "g1, g2",
           "OPENROUTER_API_KEY": "sk-or-TESTONLY", "AUTOFIX_OPENROUTER_MODELS": "o1:free"}
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status)], env=env, opener=opener)
    out = json.loads(status.read_text())
    assert out["result"] == "ok" and out["model"] == model, (name, out, seen)
    assert len(seen) == requests, (name, seen)
    assert (repo / "ike/window.py").read_text() == "def width():\n    return 11\n"
    if "key refused" in name:
        assert "Chiave rifiutata" in out["message"] and "GROQ_API_KEY" in out["message"], out
        assert ("api.groq.com", "g2") not in seen          # the other models of that provider are not asked
    else:
        assert "Chiave rifiutata" not in out["message"]
    assert "TESTONLY" not in status.read_text() + (repo / ".autofix/summary.md").read_text()


def test_a_reserve_without_its_key_is_never_asked(repo, tmp_path):
    seen = []
    out = _run_reserves(repo, tmp_path, [GOOD], {"OPENROUTER_API_KEY": "k", "AUTOFIX_OPENROUTER_MODELS": "o1:free"}, seen)
    assert out["result"] == "ok" and out["model"] == "OpenRouter / o1:free"
    assert [s[0].split("/")[2] for s in seen] == ["openrouter.ai"]


def _with_steps(name, *steps):
    return {"name": name, "conclusion": "failure", "steps": [{"name": s, "conclusion": "failure"} for s in steps]}


@pytest.mark.parametrize("workflow, branch, jobs_, action, kind", [
    # GitHub, the runner or a reporting job: never a fix, an issue of its own title
    ("Tests", "main", [_with_steps("tests", "Run actions/upload-artifact@cf43")], "issue", "infra"),
    ("Tests", "main", [_with_steps("tests", "Set up job")], "issue", "infra"),
    ("Tests", "main", [_with_steps("tests", "Run actions/checkout@3d3c")], "issue", "infra"),
    ("Daily maintenance candidate", "main", [_with_steps("candidate (x)", "Upload the candidate")], "issue", "infra"),
    ("Daily maintenance candidate", "main", [_with_steps("candidate (x)", "Rust")], "issue", "infra"),
    ("Daily maintenance candidate", "main", [_with_steps("publish (x)", "Download the candidate")], "issue", "infra"),
    ("Daily component check", "main", [_with_steps("update-issue", 'Update the "components" issue')], "issue", "infra"),
    # an unreachable source: its next daily run tries again, no issue (2026-12-07)
    ("Daily maintenance candidate", "main",
     [_with_steps("plan-candidates", "Check and apply component updates (one candidate per component)")], "retry",
     "infra"),
    # real failures: fixed as before
    ("Tests", "main", [_with_steps("tests", "Tests")], "fix", "main"),
    ("Tests", "main", [_with_steps("tests", "Lint"), _with_steps("hand-over", "Hand the failure")], "fix", "main"),
    ("Tests", "main", [{"name": "tests", "conclusion": "failure", "steps": []}], "fix", "main"),   # a time limit
    ("Daily component check", "main", [_with_steps("check", "Check components")], "fix", "main"),
])
def test_a_failure_of_github_or_a_report_is_never_maintenance_failed(workflow, branch, jobs_, action, kind):
    # a second attempt: the first one of a failed "Tests" step is run again (see the next tests)
    p = plan_tool.decide(failed_run(name=workflow, branch=branch, run_attempt=2), jobs_, "")
    assert (p["action"], p["kind"]) == (action, kind), p
    if kind == "infra":
        assert "not the code" in p["reason"] or "nothing on main to fix" in p["reason"], p


def test_logs_that_cannot_be_read_make_no_blind_fix(monkeypatch, tmp_path, capsys):
    """GitHub may answer 404 for the logs of a run that just closed: asked
    three times, then no fix that would only guess: read again tomorrow, the
    maintenance ledger starts the plan again (2026-12-07: until then a person
    had to start it by hand)."""
    run = {"name": "Tests", "head_branch": "main", "conclusion": "failure", "status": "completed",
           "head_sha": "abc", "head_repository": {"full_name": "o/r"}, "html_url": "u", "run_attempt": 2}
    asked = []

    def api(path, raw=False, **kw):
        asked.append(path)
        if path.endswith("/logs"):
            raise RuntimeError("HTTP 404: Not Found")
        if path.endswith("/jobs?per_page=100"):
            return {"jobs": [dict(_with_steps("tests", "Tests"), id=7)]}
        if "/runs/" in path:
            return run
        return []
    monkeypatch.setattr(plan_tool, "gh_api", api)
    monkeypatch.setattr(plan_tool, "tip", lambda b: "abc" if b == "main" else "")
    monkeypatch.setattr(plan_tool, "autofix_commits", lambda b: 0)
    monkeypatch.setattr(plan_tool.time, "sleep", lambda s: None)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    logs = tmp_path / "failure.md"
    plan_tool.main(["--run-id", "1", "--logs", str(logs), "--repo", "o/r"])
    plan = json.loads(capsys.readouterr().out.split("::warning::")[-1].split("\n", 1)[1])
    assert plan["action"] == "retry" and plan["kind"] != "infra" and "read again tomorrow" in plan["reason"], plan
    assert plan["push_branch"] == "" and plan["checkout"] == "" and "by hand" not in plan["reason"]
    assert asked.count("repos/o/r/actions/jobs/7/logs") == plan_tool.LOG_TRIES
    # a log that comes at the second try is used, and the fix goes on
    tries = []

    def late(path, raw=False, **kw):
        if path.endswith("/logs"):
            tries.append(path)
            if len(tries) < 2:
                raise RuntimeError("HTTP 404")
            return "##[group]Run ruff check .\nF401 unused\n##[error]Process completed with exit code 1.\n"
        return api(path, raw)
    monkeypatch.setattr(plan_tool, "gh_api", late)
    plan_tool.main(["--run-id", "1", "--logs", str(logs), "--repo", "o/r"])
    plan = json.loads(capsys.readouterr().out)
    assert plan["action"] == "fix" and "F401 unused" in logs.read_text()


def _report(tmp_path, issues, **env_):
    """The real shell of the report job, with a gh that keeps its issues in a
    file (one list for every run of the test)."""
    import os
    script = step_script("Tell the owner")
    temp = tmp_path / "runner"
    (temp / "autofix").mkdir(parents=True, exist_ok=True)
    (temp / "failure").mkdir(exist_ok=True)
    (temp / "failure" / "failure.md").write_text("## Job `tests`\nboom\n")
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / "gh").write_text(r'''#!/usr/bin/env python3
import json, os, sys
db = sys.argv[0] + ".json"
try:
    issues = json.load(open(db))
except OSError:
    issues = []
a = sys.argv[1:]
if a[:2] == ["issue", "list"]:
    title = a[a.index("--jq") + 1].split('"')[1]
    if os.environ.get("FAKE_RACE") == "1" and not issues:
        # another report opens the same issue just after this one looked
        issues.append({"n": 1, "title": title, "comments": 0, "closed": False})
        print("")
    else:
        print(next((str(i["n"]) for i in issues if i["title"] == title and not i["closed"]), ""))
elif a[:2] == ["issue", "create"]:
    issues.append({"n": len(issues) + 1, "title": a[a.index("--title") + 1], "comments": 0, "closed": False})
    print("https://example.test/o/r/issues/%d" % len(issues))
elif a[:2] == ["issue", "comment"]:
    issues[int(a[2]) - 1]["comments"] += 1
elif a[:2] == ["issue", "close"]:
    issues[int(a[2]) - 1]["closed"] = True
json.dump(issues, open(db, "w"))
''')
    (bin_ / "gh").chmod(0o755)
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]), ACTION="issue",
               REASON="r", KIND="", WORKFLOW="Tests", CHECKOUT="d0b6c21", HEAD_SHA="abc1234def", FIX="skipped",
               PATCH="", AGENT="", GUARD="skipped", PUBLISH="skipped", RUN_URL="u", GH_TOKEN="x", GH_REPO="o/r")
    env.update(env_)
    run = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    db = bin_ / "gh.json"
    return json.loads(db.read_text()) if db.exists() else []


def test_reports_one_after_the_other_never_open_the_same_issue_twice(tmp_path):
    """Two failures close together (the tests of main and the daily
    maintenance) each end in a report. One at a time per workflow (the job's
    concurrency group), the second comments on the first one's issue."""
    report_job = jobs_of((WORKFLOWS / "autofix.yml").read_text())["report"]
    # audit of #65: a concurrency group drops all but one waiting report
    assert "concurrency:" not in report_job
    _report(tmp_path, [])
    issues = _report(tmp_path, [])
    assert [(i["title"], i["comments"], i["closed"]) for i in issues] == [("ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (Tests)", 1, False)]
    # two at the same moment: both saw no issue, both opened one; the newer closes itself
    race = tmp_path / "race"
    race.mkdir()
    issues = _report(race, [], FAKE_RACE="1")
    assert [(i["n"], i["comments"], i["closed"]) for i in issues] == [(1, 1, False), (2, 0, True)], issues
    # GitHub's failures have their own issue, apart from the code's
    issues = _report(tmp_path, [], KIND="infra", REASON="a step of GitHub or the runner failed")
    assert [i["title"] for i in issues] == ["ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (Tests)", "GitHub or the runner failed: Tests"]
    assert "issue close" not in (WORKFLOWS / "autofix.yml").read_text().split("oldest()")[0]


def test_two_failures_close_together_never_write_the_same_branch_twice():
    """The tests of main and the daily maintenance fail within minutes: both
    plans want automation/autofix-main. The jobs that write it wait for each
    other per branch, never cancelled while running; the later fix finds the
    branch moved and is not pushed (since 2026-12-03 the simple chain writes the branch; since 2026-12-07 a
    later plan starts while the first fix waits as a pull request: test_a_fix_of_main_starts_at_once)."""
    text = (WORKFLOWS / "autofix.yml").read_text()
    assert "\nconcurrency:" not in text.split("\njobs:\n")[0]          # no group for the whole workflow
    a = plan_tool.decide(failed_run(run_attempt=2), [_with_steps("tests", "Tests")], "")
    b = plan_tool.decide(failed_run(name="Daily component check"), [_with_steps("check", "Check components")], "")
    assert a["push_branch"] == b["push_branch"] == "automation/autofix-main"


@pytest.mark.parametrize("push, pushed", [
    ("true", True),         # a new candidate: pushed with a lease, tested
    ("false", False),       # audit of #65: the same candidate as yesterday, whose tests may never have started
])
def test_a_published_candidate_is_always_tested(tmp_path, push, pushed):
    """Audit of #65 (M2): the candidate was pushed, the pull request step
    failed, and every later day found the same candidate (push=false): green,
    and its tests never ran. Also L4: the candidate was pushed with --force and
    no lease, over an automatic fix pushed meanwhile. Since 2026-12-21 only the
    merge starts a commit's checks (tools/automerge.py start_owed: what never
    ran on it): it is woken with the candidate's commit, pushed or not."""
    import os
    script = step_script("Push the candidate, open its draft PR and start the tests", "daily-maintenance.yml")
    temp = tmp_path / "runner"
    (temp / "candidate").mkdir(parents=True)
    (temp / "candidate" / "meta.json").write_text(json.dumps({"message": "m", "push": push == "true",
                                                              "seen": "seen123"}))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    calls = tmp_path / "calls"
    (bin_ / "git").write_text('#!/bin/sh\necho "git $*" >> "%s"\ncase "$1" in rev-parse) echo cand123;; esac\n'
                              'exit 0\n' % calls)
    (bin_ / "gh").write_text('#!/bin/sh\necho "gh $*" >> "%s"\ncase "$*" in "pr list"*) echo 43;; esac\nexit 0\n'
                             % calls)
    for f in ("git", "gh"):
        (bin_ / f).chmod(0o755)
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]), GH_TOKEN="x",
               WORKFLOW_TOKEN="", ID="crates", FROM="a", TO="b", BRANCH="automation/update/crates",
               GITHUB_REPOSITORY="o/r")
    run = subprocess.run(["bash", "-e", "-c", script], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    log = calls.read_text()
    assert (" push " in log) is pushed
    if pushed:
        assert "--force-with-lease=refs/heads/automation/update/crates:seen123" in log
        assert "push --force origin" not in log
    assert "gh workflow run automerge.yml --ref main -f sha=cand123" in log, log
    assert "workflow run tests.yml" not in log and "workflow run arch.yml" not in log


@pytest.mark.parametrize("steps, attempt, event, actor, action", [
    (["Tests"], 1, "workflow_run", "owner", "rerun"),                      # once: run again, no AI yet
    (["Tests"], 1, "workflow_dispatch", "github-actions[bot]", "rerun"),     # (the installed package: Arch's)
    (["Tests"], 2, "workflow_dispatch", "github-actions[bot]", "fix"),     # failed again: the AI
    (["Lint"], 1, "workflow_run", "owner", "fix"),                         # never "only sometimes"
    (["Tests", "Lint"], 1, "workflow_run", "owner", "fix"),
    (["Tests"], 2, "workflow_run", "github-actions[bot]", "skip"),         # its hand-over brings it
])
def test_a_test_that_failed_once_runs_again_before_any_ai(steps, attempt, event, actor, action):
    """Audit of #65 (M5): a failure that comes and goes (Qt WebEngine under
    load) went straight to an AI, which could only weaken the test. A failed
    pytest step is run once more first; the second failure is handed over by
    the tests themselves (the run started again by the automation sends no
    workflow_run, or one this plan skips)."""
    run = failed_run(run_attempt=attempt, _event=event, triggering_actor={"login": actor})
    p = plan_tool.decide(run, [_with_steps("tests", *steps)], "")
    assert p["action"] == action, p
    text = (WORKFLOWS / "autofix.yml").read_text()
    rerun = jobs_of(text)["rerun"]
    assert "needs.plan.outputs.action == 'rerun'" in rerun and 'gh run rerun "$RUN_ID" --failed' in rerun
    assert re.search(r"permissions:\n\s+actions: write\n\s+steps:", rerun) and "contents: write" not in rerun
    assert '--event "$EVENT"' in jobs_of(text)["plan"]


def test_a_commit_of_the_automatic_fix_that_fails_goes_to_the_next_attempt_at_once():
    """2026-11-27 (a simulated update): after "autofix: attempt 1" the tests fail on what is left of the breaks, not by
    chance; running them again first cost a round of 40 minutes each time. An own attempt goes to the next one."""
    own = failed_run(run_attempt=1, _event="workflow_run", triggering_actor={"login": "owner"},
                     head_commit={"message": "autofix: attempt 1 after a failure of \"Tests\"\n\nRun: x"})
    assert plan_tool.decide(own, [_with_steps("tests", "Tests")], "")["action"] == "fix"
    other = failed_run(run_attempt=1, _event="workflow_run", triggering_actor={"login": "owner"},
                       head_commit={"message": "update: crates 1 -> 2 (no AI)"})
    assert plan_tool.decide(other, [_with_steps("tests", "Tests")], "")["action"] == "rerun"


def test_github_calls_are_asked_again(monkeypatch, tmp_path):
    """Audit of #65 (M4): one 502 of GitHub dropped a failure."""
    answers = [(1, "", "HTTP 502"), (1, "", "HTTP 502"), (0, "[1]", "")]
    slept = []

    def run(cmd, **kw):
        code, out, err = answers.pop(0)
        return subprocess.CompletedProcess(cmd, code, out, err)
    monkeypatch.setattr(plan_tool.subprocess, "run", run)
    monkeypatch.setattr(plan_tool.time, "sleep", slept.append)
    assert plan_tool.gh_api("repos/o/r/pulls") == [1] and slept == [5, 10]
    answers[:] = [(1, "", "HTTP 404")] * 3
    with pytest.raises(RuntimeError):
        plan_tool.gh_api("repos/o/r/x")
    # the hand-over too (.github/actions/automat-dispatch): three tries, then its job fails
    monkeypatch.undo()                                  # the real subprocess.run again
    assert _dispatch(tmp_path, "fix", "main", answers=(1, 1, 0)) == (0, [AUTOFIX] * 3)
    (tmp_path / "calls").unlink()
    assert _dispatch(tmp_path, "fix", "main", answers=(1, 1, 1)) == (1, [AUTOFIX] * 3)


def test_a_run_with_no_failed_job_or_a_broken_test_environment_is_not_for_an_ai():
    """Audit of #65 (L5)."""
    p = plan_tool.decide(failed_run(run_attempt=2), [], "")
    assert (p["action"], p["kind"]) == ("issue", "infra") and "no failed job" in p["reason"]
    p = plan_tool.decide(failed_run(run_attempt=2), [_with_steps("tests", "Test environment")], "")
    assert (p["action"], p["kind"]) == ("issue", "infra")


def _branch_repo(tmp_path, base_files, branch_files):
    """A repository whose origin/main has base_files and whose HEAD (a branch
    automation/autofix-main) has branch_files on top; python on PATH."""
    import sys
    def g(cwd, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(cwd), *a],
                              capture_output=True, text=True, check=True).stdout.strip()
    bare = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(bare))
    work = tmp_path / "work"
    g(tmp_path, "init", "-q", "-b", "main", str(work))
    files = {"pyproject.toml": '[tool.pytest.ini_options]\ntestpaths = ["tests"]\npythonpath = ["."]\naddopts = "-q"\n',
             "ike/__init__.py": ""}
    files.update(base_files)
    for rel, text in files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)
    g(work, "add", "-A")
    g(work, "commit", "-qm", "base")
    g(work, "remote", "add", "origin", str(bare))
    g(work, "push", "-q", "origin", "main")
    g(work, "checkout", "-q", "-b", "automation/autofix-main")
    for rel, text in branch_files.items():
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(text)
    g(work, "add", "-A")
    g(work, "commit", "-qm", "fix")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "python").symlink_to(sys.executable)
    temp = tmp_path / "runner"
    temp.mkdir()
    import os
    env = dict(os.environ, RUNNER_TEMP=str(temp), PATH="%s:%s" % (bin_, os.environ["PATH"]))
    env.pop("PYTHONPATH", None)
    return work, env


BASE = {"ike/x.py": "X = 1\n", "tests/test_x.py": "from ike import x\n\n\ndef test_x():\n    assert x.X == 1\n",
        "tests/test_y.py": "def test_y():\n    assert len('ab') == 2\n"}


@pytest.mark.parametrize("branch, ok, said", [
    ({"ike/x.py": "X = 2\n"}, False, None),            # tests/ unchanged: the run above already had them (it fails)
    # a new module puts the old value back before the unchanged test runs: caught
    ({"ike/x.py": "X = 2\n", "tests/test_aa.py": "from ike import x\nx.X = 1\n\n\ndef test_aa():\n    assert True\n"},
     False, "did not change: tests/test_x.py::test_x"),
    # the test itself weakened: shown, the run goes on, a person reviews the tests' diff
    ({"ike/x.py": "X = 2\n", "tests/test_x.py": "from ike import x\n\n\ndef test_x():\n    assert x.X in (1, 2)\n"},
     True, "this branch changed (a person reviews its diff): tests/test_x.py::test_x"),
    ({"tests/test_y.py": "def test_y():\n    assert len('abc') == 3\n"}, True, "failing: 0 in files"),
])
def test_the_starting_commits_tests_run_on_the_new_code(tmp_path, branch, ok, said):
    """Audit of #65 (H1): a stand-in, a module that changes other tests before
    they run, a weaker assertion passed both the patch checks and "No tests
    lost". When a branch changes tests/, the tests of the commit it starts
    from run as they were against its code."""
    work, env = _branch_repo(tmp_path, BASE, branch)
    script = step_script("The starting commit's tests on this code", "tests.yml")
    run = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=300)
    if said is None:                                   # nothing to do here
        assert run.returncode == 0 and "were already its own" in run.stdout, run.stdout + run.stderr
        return
    assert (run.returncode == 0) is ok, run.stdout + run.stderr
    assert said in run.stdout, run.stdout


def test_the_starting_commits_tests_may_ask_git(tmp_path):
    """A test of the starting commit that asks git which files there are
    (test_licences.py does) failed in that step's copy, which was not a
    repository: every branch of the automation that changed a test failed."""
    base = {"tests/test_g.py": "import subprocess\n\n\ndef test_g():\n"
                               "    out = subprocess.run(['git', 'ls-files'], capture_output=True, text=True, check=True)\n"
                               "    assert 'tests/test_g.py' in out.stdout\n"}
    work, env = _branch_repo(tmp_path, base, {"tests/test_h.py": "def test_h():\n    pass\n"})
    script = step_script("The starting commit's tests on this code", "tests.yml")
    run = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stdout + run.stderr


def test_ids_printed_at_exit_no_longer_fool_the_count(tmp_path):
    """Audit of #65 (H1): a dropped case whose id a module printed at exit
    (atexit, os.write) passed "No tests lost", which read pytest's output.
    The ids now come from a plugin of the step, into a file."""
    fake = ("def test_a():\n    pass\n\n\nimport atexit, os\n"
            "atexit.register(lambda: os.write(1, b'tests/test_x.py::test_b\\n'))\n")
    base = {"tests/test_x.py": "def test_a():\n    pass\n\n\ndef test_b():\n    pass\n"}
    work, env = _branch_repo(tmp_path, base, {"tests/test_x.py": fake})
    script = step_script("No tests lost", "tests.yml")
    run = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=300)
    assert run.returncode == 1 and "lost: tests/test_x.py::test_b" in run.stdout, run.stdout + run.stderr


def test_the_package_is_kept_before_any_test_runs_against_it():
    """Audit of #65 (L8): the package was uploaded after the tests of the
    installed package, which run code of the branch against that very file."""
    text = (WORKFLOWS / "tests.yml").read_text()
    # since 2026-11-24 the package is built and kept by its own job ("tests package"), before any
    # test runs; since 2026-12-06 no job of tests.yml tests it as installed (Arch Linux builds and
    # installs its own, arch.yml): it is the run's download, kept with its sha256
    jobs = jobs_of(text)
    package = jobs["package"]
    assert package.index('sha256sum "$RUNNER_TEMP"/pkg/') < package.index("name: ike-browser-package")
    steps = package.split("\n\n", 1)[0]                                    # the job, not the next one's comment
    assert "pytest" not in steps and "shard-tests.py" not in steps         # no test runs where it is built
    assert "installed" not in jobs and not [j for j in jobs.values() if "IKE_TEST_APP" in j]
    assert "- name: The package's sha256\n" in package


def test_the_weekly_check_watches_every_scheduled_check_and_asks_the_reserves():
    """1.1.19: a failed or stopped weekly Arch run or daily security job told
    nobody; a refused key or a gone model of a reserve was found only when a
    real failure needed it. Both are reported by the weekly check now."""
    import datetime as dt
    health = load("automation-health")
    now = dt.datetime(2026, 11, 21, tzinfo=dt.timezone.utc)

    def r(day, conclusion="success"):
        return {"status": "completed", "conclusion": conclusion, "created_at": "2026-11-%02dT03:00:00Z" % day,
                "html_url": "u%d" % day}
    ok = {"daily-check.yml": [r(20)], "daily-maintenance.yml": [r(20)], "security.yml": [r(20)], "arch.yml": [r(16)]}
    assert set(health.WATCHED) == set(ok) and health.problems(now, ok, [], True, main_protected=True) == []
    bad = dict(ok, **{"arch.yml": [r(16, "failure")], "security.yml": [r(20, "failure"), r(19, "failure")]})
    found = "\n".join(health.problems(now, bad, [], True, main_protected=True))
    assert "`arch.yml` failed in its last 1 scheduled run(s): u16" in found
    assert "`security.yml` failed in its last 2 scheduled run(s): u20" in found
    stale = dict(ok, **{"arch.yml": [r(10)]})
    assert "`arch.yml` has not run since 2026-11-10." in health.problems(now, stale, [], True, main_protected=True)
    pings = [("Groq", "g", "ok"), ("Z.AI", "glm-4.7-flash", "auth"), ("OpenRouter", "o", "config"),
             ("X", "x", "quota"), ("Y", "y", "temporary")]
    found = "\n".join(health.problems(now, ok, [], True, main_protected=True, pings=pings))
    assert "Z.AI (glm-4.7-flash)" in found and "key was refused" in found and "OpenRouter (o)" in found
    assert "Groq" not in found and "X (" not in found and "Y (" not in found   # passing troubles are not reported
    text = (WORKFLOWS / "health.yml").read_text()
    assert 'tools/autofix-reserve.py ping "$RUNNER_TEMP/reserve-ping.json"' in text
    assert "RESERVE_PING: ${{ runner.temp }}/reserve-ping.json" in text


def test_the_reserves_ping_reveals_no_key(tmp_path):
    """The weekly question: one per provider with a key, the result only."""
    import urllib.error
    reserve = load("autofix-reserve")
    seen = []

    class Answer:
        def __init__(self, body):
            self.body = body
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self, n=-1):
            return self.body

    def opener(req, timeout=0):
        seen.append((req.full_url, json.loads(req.data)["model"]))
        if "z.ai" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 401, "no", {}, None)
        return Answer(b'{"choices": [{"message": {"content": "OK"}}]}')
    env = {"GROQ_API_KEY": "gsk_TESTONLY", "ZAI_API_KEY": "zai-TESTONLY", "OPENROUTER_API_KEY": "sk-or-TESTONLY"}
    assert reserve.ping(env, opener) == [("Groq", "openai/gpt-oss-120b", "ok"), ("Z.AI", "glm-4.7-flash", "auth"),
                                         ("OpenRouter", "particle-ai/particle-1:free", "ok")]
    assert len(seen) == 3                                   # one question each, the first model only
    out = tmp_path / "p.json"
    assert reserve.main(["ping", str(out)], env=env, opener=opener) == 0
    assert "TESTONLY" not in out.read_text() and json.loads(out.read_text())[1] == ["Z.AI", "glm-4.7-flash", "auth"]


def test_a_check_younger_than_its_period_is_not_reported_as_never_run():
    import datetime as dt
    health = load("automation-health")
    now = dt.datetime(2026, 11, 21, 6, tzinfo=dt.timezone.utc)
    ok = {"daily-check.yml": [{"status": "completed", "conclusion": "success", "html_url": "u",
                               "created_at": "2026-11-21T05:00:00Z"}]}
    young = {"arch.yml": dt.datetime(2026, 11, 20, 16, tzinfo=dt.timezone.utc)}
    old = {"arch.yml": dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)}
    runs = dict(ok, **{"arch.yml": []})
    assert health.problems(now, runs, [], True, main_protected=True, born=young) == []
    assert health.problems(now, runs, [], True, main_protected=True, born=old) == ["`arch.yml` has never run on schedule."]


def test_two_models_of_one_provider_do_not_stop_the_chain():
    """Autofix trial 4: Z.AI's two Flash models said "not in the code" and
    OpenRouter was never asked. Only two providers agreeing stop the chain."""
    text = (ROOT / "tools" / "autofix-reserve.py").read_text()
    assert 'len({u.split(" / ")[0] for u in ch.said_none}) >= 2' in text


def test_the_reserves_see_the_files_the_latest_commits_changed(tmp_path):
    """Autofix trial 4: the failing tests named neither shields.py nor
    fingerprint.js, so the reserves (which cannot open files) never saw the
    code that broke; the latest commits' files and the page scripts a test
    names are given now."""
    ctx = load("autofix-context")
    repo = tmp_path / "r"
    (repo / "ike" / "resources").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "ike" / "shields.py").write_text("x = 1\n")
    (repo / "ike" / "other.py").write_text("y = 1\n")
    (repo / "ike" / "resources" / "fingerprint.js").write_text("var a;\n")
    (repo / "tests" / "test_g.py").write_text('"""fingerprint.js protects frames"""\ndef test_g():\n    assert 0\n')
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(git[:3] + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], check=True)
    for i in range(6):
        (repo / "ike" / "other.py").write_text("y = %d\n" % i)
        subprocess.run(git + ["commit", "-qam", "noise %d" % i], check=True)
    (repo / "ike" / "shields.py").write_text("x = 2\n")
    subprocess.run(git + ["commit", "-qam", "the defect"], check=True)
    text, related = ctx.build(repo, "tests/test_g.py:3: AssertionError\n")
    assert related[:2] == ["tests/test_g.py", "ike/resources/fingerprint.js"], related
    assert "ike/shields.py" in related and "`ike/shields.py`" in text.split("latest commits")[1]
    assert ctx.recent_changes(tmp_path / "not-a-repo") == []


def test_the_latest_commits_never_bring_in_a_protected_file():
    """What the latest commits changed is shown to the assistants, never a file no AI may change
    (tools/automat-rules.py, the one list); what an AI may and must repair is shown (2026-12-07: the ad blocker's
    wrapper and AUTOMAT's own tools were hidden from the next round)."""
    ctx = load("autofix-context")
    for path in ("tools/automerge.py", "ike/updater.py", ".github/workflows/automerge.yml", "tests/conftest.py",
                 "tests/test_full_auto.py", "ike/resources/ubo-scriptlets.json"):
        assert ctx.never_changed(path), path
    for path in ("ike/blocker.py", "ike/scriptlets.py", "ike/app.py", "tools/autofix-plan.py",
                 "ike/resources/videoads.js", "tests/test_tabs.py", ".github/workflows/tests.yml"):
        assert not ctx.never_changed(path), path


# --- "Arch Linux": I.K.E. on Arch's own packages (arch.yml) ----------------------

def _arch_run(**kw):
    kw.setdefault("run_attempt", 2)
    kw.setdefault("_tests", "success")
    return failed_run(name="Arch Linux", **kw)


@pytest.mark.parametrize("jobs_, tests, branch, action, kind, why", [
    # pacman, Arch's mirrors and keyring, the container, a download: never the code's
    ([_with_steps("Arch Linux", "Arch's packages")], "success", "main", "issue", "infra", "Arch's mirrors"),
    ([_with_steps("Arch Linux", "Git (for the checkout)")], "failure", "main", "issue", "infra", "not the code"),
    ([_with_steps("Arch Linux", "AdBlock engine's crates")], "", "main", "issue", "infra", "crates.io"),
    ([_with_steps("Arch Linux", "Initialize containers")], "success", "main", "issue", "infra", "not the code"),
    ([_with_steps("Arch Linux", "Run actions/upload-artifact@cf43")], "success", "main", "issue", "infra",
     "not the code"),
    ([_with_steps("hand-over", "Hand the failure to the automatic fix")], "success", "main", "issue", "infra",
     "only the job that reports"),
    # the build or the tests with Tests green on the same commit: Arch alone, fixed
    ([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "success", "main", "fix", "main", "Tests passed"),
    ([_with_steps("Arch Linux", "AdBlock engine")], "success", "main", "fix", "main", "Tests passed"),
    ([_with_steps("Arch Linux", "Engine versions")], "success", "main", "fix", "main", "Tests passed"),
    ([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "success", "main", "fix", "main", ""),
    ([{"name": "Arch Linux", "conclusion": "failure", "steps": []}], "success", "main", "fix", "main", ""),
    # Tests red on the same commit: its own fix handles it
    ([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "failure", "main", "skip", "", "Tests failed"),
    # Tests without a result: no blind fix, no silence; looked at again tomorrow (the ids are the old ones)
    pytest.param([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "", "main", "retry", "", "no run",
                 id="jobs_12--main-issue--no run"),
    pytest.param([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "running", "main", "retry", "", "running",
                 id="jobs_13-running-main-issue--running"),
    # the automation's branches only, as for Tests
    ([_with_steps("Arch Linux", "Tests of the installed package (Arch)")], "success", "fix/1.1.20-review", "skip", "", "not one"),
])
def test_an_arch_failure_is_classified(jobs_, tests, branch, action, kind, why):
    run = _arch_run(head_branch=branch, _tests=tests)
    p = plan_tool.decide(run, jobs_, "")
    assert (p["action"], p["kind"]) == (action, kind), p
    assert why in p["reason"], p
    if action == "fix":
        assert p["push_branch"] == "automation/autofix-main" and p["checkout"] == "main1"


def test_an_arch_failure_follows_the_rules_of_the_tests():
    tests_failed = [_with_steps("Arch Linux", "Tests of the installed package (Arch)")]
    # a test that failed once runs once more before any AI, also on Arch
    p = plan_tool.decide(_arch_run(run_attempt=1, _tests=""), tests_failed, "")
    assert p["action"] == "rerun"
    p = plan_tool.decide(_arch_run(run_attempt=1), [_with_steps("Arch Linux", "AdBlock engine")], "")
    assert p["action"] == "fix"                                # a build fails the same every time
    p = plan_tool.decide(_arch_run(_event="workflow_run", triggering_actor={"login": "github-actions[bot]"}),
                         tests_failed, "")
    assert p["action"] == "skip" and "hand its failure over" in p["reason"]
    # an older failure, a fork (a fix of main already waiting or reported holds nothing back:
    # test_a_fix_of_main_starts_at_once)
    assert plan_tool.decide(_arch_run(_tip="newer"), tests_failed, "")["action"] == "skip"
    assert plan_tool.decide(_arch_run(head_repository={"full_name": "x/fork"}), tests_failed, "")["action"] == "skip"
    # the automatic fix's own branch: the next attempt, with no cap
    p = plan_tool.decide(_arch_run(head_branch="automation/autofix-main", _attempts=1), tests_failed, "87")
    assert (p["action"], p["attempt"], p["push_branch"]) == ("fix", "2", "automation/autofix-main")
    p = plan_tool.decide(_arch_run(head_branch="automation/autofix-main", _attempts=2), tests_failed, "87")
    assert (p["action"], p["attempt"]) == ("fix", "3")
    # the reason names what changed in Arch
    p = plan_tool.decide(_arch_run(_arch_changes=["qt6-webengine 6.140.0-1 -> 6.141.0-1"]), tests_failed, "")
    assert "qt6-webengine 6.140.0-1 -> 6.141.0-1" in p["reason"] and "Tests passed on the same commit" in p["reason"]
    # the daily check's job that starts arch.yml only reports
    p = plan_tool.decide(failed_run(name="Daily component check", run_attempt=2),
                         [_with_steps("start-arch", 'Start "Arch Linux" on main')], "")
    assert (p["action"], p["kind"]) == ("issue", "infra")


@pytest.mark.parametrize("answers, result, waits", [
    ([[("in_progress", None)], [("completed", "success")]], "success", 1),          # waited for
    ([[("completed", "failure"), ("completed", "success")]], "success", 0),         # the newest run
    ([[("completed", "success"), ("completed", "timed_out")]], "failure", 0),
    ([[("completed", "action_required"), ("completed", "cancelled")]], "", 0),      # never really ran
    ([[]], "", 0),
    ([[("queued", None)]] * 3, "running", 2),                                       # not in time
])
def test_the_plan_waits_for_tests_on_the_same_commit(monkeypatch, answers, result, waits):
    asked, slept = [], []

    def api(path, raw=False):
        asked.append(path)
        runs = answers.pop(0) if len(answers) > 1 else answers[0]
        return {"workflow_runs": [{"id": i, "head_sha": "abc", "status": s, "conclusion": c,
                                   "run_started_at": "2026-11-21T1%d:00:00Z" % i} for i, (s, c) in enumerate(runs)]
                + [{"id": 99, "head_sha": "other", "status": "completed", "conclusion": "success"}]}
    monkeypatch.setattr(plan_tool, "gh_api", api)
    assert plan_tool.tests_result("o/r", "abc", tries=3, pause=7, sleep=slept.append) == result
    assert slept == [7] * waits
    assert all(p.startswith("repos/o/r/actions/workflows/tests.yml/runs?head_sha=abc") for p in asked)
    workflow = (WORKFLOWS / "autofix.yml").read_text()
    minutes = int(re.search(r"timeout-minutes: (\d+)", jobs_of(workflow)["plan"]).group(1))
    assert minutes * 60 > plan_tool.TESTS_WAIT_TRIES * plan_tool.TESTS_WAIT_PAUSE + 15 * 60


def _arch_record(**changes):
    packages = {"qt6-webengine": "6.140.0-1", "qt6-base": "6.12.0-5", "python": "3.14.10-1",
                "python-pyqt6": "6.12.1-1", "rust": "1:1.100.0-1"}
    record = {"schema": 1, "packages": packages, "python": "3.14.10", "qt": "6.12.0", "pyqt": "6.12.1",
              "chromium": "140.0.7339.264"}
    for key, value in changes.items():
        if key in ("python", "qt", "pyqt", "chromium"):
            record[key] = value
        else:
            packages[key.replace("_", "-")] = value
    return record


ARCH_LOG = """##[group]Run set -o pipefail
set -o pipefail
python3 -m pytest -ra --junitxml=out/tests-arch.xml 2>&1 | tee out/tests-arch.log
##[endgroup]
    def test_address_field_toolbar_and_bars(qtbot):
>       bars = polish.toolbar_parts(window)
  File "/__w/IKE-Browser/IKE-Browser/ike/polish.py", line 120, in toolbar_parts
    return [part(w) for w in widgets]
E   TypeError: <lambda>() missing 1 required positional argument: 'w'
tests/test_polish.py:88: TypeError
=========================== short test summary info ============================
FAILED tests/test_polish.py::test_address_field_toolbar_and_bars - TypeError: <lambda>() missing 1 required p...
ERROR tests/test_window_parts.py::test_tabs - RuntimeError: wrapped C/C++ object deleted
========== 1 failed, 1 error, 857 passed in 412.31s ==========
##[error]Process completed with exit code 1.
"""


def _arch_main(monkeypatch, tmp_path, capsys, tests="success", green_record=True):
    """tools/autofix-plan.py's main() on a failed "Arch Linux" run of main, with
    GitHub's answers and the two recorded version sets standing in."""
    import io
    import zipfile

    def zipped(record):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("arch-versions.json", json.dumps(record))
        return buf.getvalue()
    failed = _arch_record(qt6_webengine="6.141.0-1", python="3.15.0", chromium="141.0.7390.55")
    failed["packages"]["python"] = "3.15.0-1"
    green = _arch_record()
    run = {"id": 9, "name": "Arch Linux", "head_branch": "main", "conclusion": "failure", "status": "completed",
           "head_sha": "abc", "head_repository": {"full_name": "o/r"}, "html_url": "u9", "run_attempt": 2}
    asked = []

    def api(path, raw=False, **kw):
        asked.append(path)
        if path.endswith("/runs/9"):
            return run
        if path.endswith("/runs/9/jobs?per_page=100"):
            return {"jobs": [dict(_with_steps("Arch Linux", "Tests of the installed package (Arch)"), id=7,
                                  labels=["ubuntu-26.04", "not `a` machine's name"])]}
        if path.endswith("/jobs/7/logs"):
            return ARCH_LOG
        if "workflows/tests.yml/runs?head_sha=abc" in path:
            return {"workflow_runs": [{"id": 1, "head_sha": "abc", "status": "completed", "conclusion": tests}]}
        return []

    def artifacts(path, raw=False):
        asked.append(path)
        if "/workflows/arch.yml/runs?" in path:
            return {"workflow_runs": [{"id": 5, "conclusion": "success", "head_branch": "main", "head_sha": "old5",
                                       "html_url": "https://github.com/o/r/actions/runs/5"}]}
        if path.endswith("/runs/9/artifacts?name=arch-versions"):
            return {"artifacts": [{"id": 90, "name": "arch-versions"}]}
        if path.endswith("/runs/5/artifacts?name=arch-versions"):
            return {"artifacts": [{"id": 50, "name": "arch-versions"}] if green_record else []}
        if path.endswith("/artifacts/90/zip"):
            return zipped(failed)
        if path.endswith("/artifacts/50/zip"):
            return zipped(green)
        raise AssertionError(path)
    components = plan_tool._components()
    monkeypatch.setattr(components, "gh_api", artifacts)
    monkeypatch.setattr(plan_tool, "_components", lambda: components)
    monkeypatch.setattr(plan_tool, "gh_api", api)
    monkeypatch.setattr(plan_tool, "tip", lambda b: "abc" if b == "main" else "")
    monkeypatch.setattr(plan_tool, "autofix_commits", lambda b: 0)
    monkeypatch.setattr(plan_tool.time, "sleep", lambda s: None)
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    logs = tmp_path / "failure.md"
    plan_tool.main(["--run-id", "9", "--logs", str(logs), "--repo", "o/r", "--event", "workflow_dispatch"])
    out = capsys.readouterr().out
    return json.loads(out[out.index("\n{") + 1:] if not out.startswith("{") else out), logs.read_text(), asked


def test_the_failure_of_arch_names_what_changed(monkeypatch, tmp_path, capsys):
    """What AutoFix is given for an Arch-only failure: the packages that changed
    since the last green run on main (old -> new, from both recorded sets), the
    failed tests, their log lines and the files the logs name."""
    plan, text, asked = _arch_main(monkeypatch, tmp_path, capsys)
    assert plan["action"] == "fix" and plan["kind"] == "main" and plan["workflow"] == "Arch Linux"
    assert "qt6-webengine 6.140.0-1 -> 6.141.0-1" in plan["reason"]
    assert text.startswith("# Failure to fix\n") and "- Workflow: Arch Linux\n" in text
    assert re.search(r"^- Run attempt: \d+$", text, re.M)            # read by tools/automat-fix.py RUN_AGAIN
    section = text.split("## Arch Linux: an incompatibility with Arch's own packages", 1)[1].split("## Job ", 1)[0]
    for line in ("- qt6-webengine 6.140.0-1 -> 6.141.0-1\n", "- python 3.14.10-1 -> 3.15.0-1\n",
                 "- Python 3.14.10 -> 3.15.0\n", "- Chromium 140.0.7339.264 -> 141.0.7390.55\n"):
        assert line in section, line
    assert "qt6-base" not in section.split("This run tested")[0]          # unchanged: not listed as a change
    assert "https://github.com/o/r/actions/runs/5" in section and "commit old5" in section
    assert "\"Tests\" (Ubuntu, its own Python, PyPI's Qt) passed on this commit" in section
    assert "never the package, the engine, the builders, the workflows or the tests" in section
    assert "- FAILED tests/test_polish.py::test_address_field_toolbar_and_bars - TypeError" in section
    assert "- ERROR tests/test_window_parts.py::test_tabs - RuntimeError" in section
    assert "- ike/polish.py:120\n" in section and "- tests/test_polish.py:88\n" in section
    assert "- tests/test_polish.py\n" not in section and "- tests/test_window_parts.py\n" in section
    # the machine the job ran on, as GitHub names it (JAMS 47), then the failed step's log lines, as for every failure
    assert "(Arch))\n\nThe machine it ran on: ubuntu-26.04\n\nThe failed step's log:" in text
    assert "E   TypeError: <lambda>() missing 1 required positional argument: 'w'" in text.split("## Job ", 1)[1]
    # only GETs of GitHub's API (paths, no method switch)
    assert not any(p.startswith("-") for p in asked)
    # the places reach the code given to the agent (tools/autofix-context.py)
    ctx = load("autofix-context")
    assert ("ike/polish.py", 120) in ctx.places(text, ROOT)


def test_the_failure_of_arch_without_a_green_run_or_with_tests_red(monkeypatch, tmp_path, capsys):
    plan, text, asked = _arch_main(monkeypatch, tmp_path, capsys, green_record=False)
    assert plan["action"] == "fix"
    assert "No green \"Arch Linux\" run on main recorded its versions yet" in text
    assert "This run tested: Python 3.15.0" in text
    # Tests red on the same commit: no fix and no versions read
    plan, text, asked = _arch_main(monkeypatch, tmp_path, capsys, tests="failure")
    assert plan["action"] == "skip" and "Tests failed on the same commit" in plan["reason"]
    assert "## Arch Linux:" not in text
    # no Tests result: an issue for a person, with what Arch changed
    plan, text, asked = _arch_main(monkeypatch, tmp_path, capsys, tests="cancelled")
    assert plan["action"] == "retry" and plan["kind"] == "" and "no run" in plan["reason"]
    assert "- qt6-webengine 6.140.0-1 -> 6.141.0-1\n" in text


def test_arch_reaches_the_automatic_fix_and_comes_back_tested_there():
    """The workflow, the plan and arch.yml agree: names of steps and jobs, the
    hand-over of the runs the automation started, the fix tested on Arch too,
    the merge asked for when it passes, main tested after a merge."""
    autofix = (WORKFLOWS / "autofix.yml").read_text()
    assert 'workflows: ["Tests", "Daily maintenance candidate", "Daily component check", "Arch Linux", "Security",\n' \
        '                "Fingerprinting proof"]' in autofix
    arch = (WORKFLOWS / "arch.yml").read_text()
    assert "name: %s\n" % plan_tool.ARCH in arch.split("\njobs:\n")[0]
    jobs = jobs_of(arch)
    # since 2026-11-24 the work runs in parallel parts (job "part": the shards and the styles) and
    # "Arch Linux" (job "arch") is their gate: every step the plan runs again is a step of the parts
    # and of the gate (which proves every collected test ran once); the gate installs nothing
    assert set(jobs) == {"adopt", "scope", "plan", "part", "arch", "hand-over", "merge-ready"}
    assert "    name: %s\n" % plan_tool.ARCH_JOB in jobs["arch"] and plan_tool.GATES["Arch Linux"] == plan_tool.ARCH_JOB
    names = re.findall(r"^      - name: (.+)$", jobs["part"], re.M)
    gate = re.findall(r"^      - name: (.+)$", jobs["arch"], re.M)
    for step in plan_tool.ARCH_RERUN_STEPS:
        assert step in names and step in gate, step
    infra = [n for n in names if plan_tool.ARCH_INFRA_STEP.match(n)]
    # (the review of 2026-11-24: every part reads the plan's one snapshot of Arch's repositories first)
    assert infra == ["Arch's snapshot", "Git (for the checkout)", "Git owner check", "Arch's packages",
                     "AdBlock engine's crates"]
    assert not [n for n in gate if plan_tool.ARCH_INFRA_STEP.match(n)]
    assert "cargo fetch --locked" in arch and "cargo build --release --frozen" in arch
    assert set(plan_tool.REPORTING_JOBS["Arch Linux"]) == set(plan_tool.REPORTING_JOBS["Tests"]) == {
        "hand-over", "merge-ready"}
    # hand-over and merge-ready ask through .github/actions/automat-dispatch (test_merge_and_mail.py); no job here
    # writes the contents
    assert "contents: write" not in arch
    merge = (ROOT / "tools/automerge.py").read_text()
    # 2026-11-22: PR #99's "nothing merged by itself" became the verified merge
    # (the owner's decision): only a fully verified pull request of the
    # automation merges, with Arch Linux among its checks, and a merge made with
    # the workflow's token starts main's Tests, Security and Arch Linux itself
    # (test_merge_and_mail.py proves each condition); ChatGPT's is a person's (2026-12-03)
    assert merge.count('/merge"') == 1 and "tell_ready(" not in merge
    assert '"Arch Linux")' in merge.split("VERIFIED_CHECKS = ", 1)[1].split("\n", 1)[0]
    after = merge.split("def merge_it(", 1)[1].split("\ndef ", 1)[0]
    assert "for workflow in RUNS:" in after and '"--ref", "main"' in after
    assert load("automerge").RUNS == ("tests.yml", "security.yml", "arch.yml")
    # the reporting jobs are the automation's own: the merge never waits for them
    automerge = load("automerge")
    assert {"hand-over", "merge-ready"} <= automerge.OWN_JOBS


def test_a_fix_of_an_arch_failure_is_tested_on_arch():
    """Since 2026-12-03 the simple chain pushes every fix (automat-fix.yml): a fix of an Arch failure, of an update
    or of a builder is tested on Arch Linux too, besides the tests and Security. 2026-12-21: with a pull request the
    merge it wakes starts them (tools/automerge.py start_owed: an untested fix's proof first and by itself, JAMS.md
    52; Arch Linux always, runs_of); the round starts them itself only where there is no pull request, which the
    merge cannot read."""
    text = (WORKFLOWS / "automat-fix.yml").read_text()
    assert re.search(r'\n          if \[ -z "\$pr\$\{opened:-\}" \]; then\n'
                     r'            retry gh workflow run tests\.yml --ref "\$PUSH_BRANCH"\n'
                     r'            retry gh workflow run security\.yml --ref "\$PUSH_BRANCH"\n', text)
    assert text.index("--body-file \"$body\"; then opened=yes; fi") < text.index('if [ -z "$pr${opened:-}" ]') < \
        text.index('retry gh workflow run automerge.yml --ref main -f sha="$new"')
    assert ('if [ "$WORKFLOW" = "Arch Linux" ] || [ "${arch_fix:-0}" != "0" ] || [ "$KIND" = "update" ] || \\\n'
            '               [ "$KIND" = "builder" ] || [ "$KIND" = "arch-testing" ] || [ "$REPAIR" = "yes" ]; then\n'
            '              retry gh workflow run arch.yml --ref "$PUSH_BRANCH"') in text
    assert "arch.yml" in load("automerge").RUNS


def test_a_refused_builder_is_never_infrastructure_and_the_lists_check_is_made_again():
    """1.1.20: a failure of the maintenance's check step is infrastructure (since
    2026-12-07 an unreachable source no longer stops it: only its component
    waits); a builder that refuses a new upstream version does not stop it (it takes
    the builders' path). The daily check's filter lists job never fails for a
    finding: when it fails (main's engine did not build), its next daily run makes it
    again (2026-12-07: until then a person looked); its Rust set-up failing is GitHub's."""
    name = "Daily maintenance candidate"
    step = MAINTENANCE_STEP
    p = plan_tool.decide(failed_run(name=name), [_with_steps("plan-candidates", step)], "")
    assert (p["action"], p["kind"]) == ("retry", "infra"), p
    assert "could not be checked" in p["reason"] and "builders' path" in p["reason"]
    workflow = (WORKFLOWS / "daily-maintenance.yml").read_text()
    assert "- name: " + step + "\n" in workflow
    p = plan_tool.decide(failed_run(name="Daily component check"), [_with_steps("lists", "AdBlock engine")], "")
    assert p["action"] == "retry" and p["kind"] != "infra" and "filter lists" in p["reason"], p
    assert "the next daily run makes it again" in p["reason"]
    p = plan_tool.decide(failed_run(name="Daily component check"), [_with_steps("lists", "Rust")], "")
    assert (p["action"], p["kind"]) == ("rerun", "infra"), p          # GitHub's own step: once more (2026-11-30)
    p = plan_tool.decide(failed_run(name="Daily component check", run_attempt=2), [_with_steps("lists", "Rust")], "")
    assert (p["action"], p["kind"]) == ("issue", "infra"), p
    # the check job itself is still fixed as before
    p = plan_tool.decide(failed_run(name="Daily component check"), [_with_steps("check", "Check components")], "")
    assert p["action"] == "fix"


# --- the trials of the four component paths (2026-11-22) ------------------------

MAINTENANCE_STEP = "Check and apply component updates (one candidate per component)"


@pytest.mark.parametrize("name, branch, failed, action, kind", [
    # a crash of the check or of the candidate's preparation: fixed on main only when main failed
    ("Daily component check", "main", [_with_steps("check", "Check components")], "fix", "main"),
    ("Daily component check", "trial/components-c", [_with_steps("check", "Check components")], "skip", ""),

    # an unreachable source waits for the next daily run, GitHub's own failure runs once more, wherever it happened
    ("Daily maintenance candidate", "trial/components-c", [_with_steps("plan-candidates", MAINTENANCE_STEP)], "retry",
     "infra"),
    ("Daily component check", "trial/components-d", [_with_steps("check", "Set up job")], "rerun", "infra"),
    # a candidate that cannot be made on a person's branch is the person's to read; on a branch the automation
    # fixes it is the proof of that branch's untested fix (2026-12-19, jam 42): the fix's own failure, back to
    # the AIs at once and there, never left to the next daily run (which makes nothing on that branch)
    ("Daily maintenance candidate", "trial/components-c", [_with_steps("candidate (x)", "Make the candidate")],
     "skip", ""),
    ("Daily maintenance candidate", "automation/autofix-main", [_with_steps("candidate (x)", "Make the candidate")],
     "fix", "main"),
    ("Daily maintenance candidate", "automation/update/security-RUSTSEC-2026-0001",
     [_with_steps("candidate (x)", "Make the candidate")], "fix", "security"),
    ("Daily maintenance candidate", "automation/autofix-main", [_with_steps("candidate (x)", "Set up job")],
     "rerun", "infra"),
    ("Daily maintenance candidate", "automation/autofix-main", [_with_steps("hand-over", "Hand the failure")],
     "issue", "infra"),
])
def test_a_daily_workflow_failing_on_another_branch_is_never_fixed_on_main(name, branch, failed, action, kind):
    """The trials of 2026-11-22: the daily check and the daily maintenance run
    on another branch only when a person starts them there (a rehearsal of a
    change of the tools, or a trial's deliberate fault). The plan sent such a
    failure to the automatic fix of main, which starts from main's code and
    would answer a failure main does not have."""
    p = plan_tool.decide(failed_run(name=name, branch=branch, _attempts=2), failed, "")
    assert (p["action"], p["kind"]) == (action, kind), p
    if action == "skip":
        assert "not on main" in p["reason"] and branch in p["reason"]
    if action == "fix" and branch != "main":
        # on the branch that failed, from its tip, the next attempt: never a fix of main
        assert (p["push_branch"], p["checkout"], p["attempt"]) == (branch, "abc", "3"), p
        moved = plan_tool.decide(failed_run(name=name, branch=branch, _tip="newer"), failed, "")
        assert moved["action"] == "skip" and moved["reason"] == plan_tool.MOVED


def test_the_maintenance_rehearses_on_another_branch_and_publishes_nothing():
    """Started by hand on another branch than main, the daily maintenance builds
    the candidates from that branch's commit (its tools: a builder adapted by a
    person, or a trial's fault) and publishes nothing: the candidates' branches,
    their pull requests and their tests belong to the real run on main."""
    text = (WORKFLOWS / "daily-maintenance.yml").read_text()
    jobs = jobs_of(text)
    assert "if: always() && needs.plan-candidates.outputs.any == 'true' && github.ref == 'refs/heads/main'\n" \
        in jobs["publish"]
    assert "(github.ref == 'refs/heads/main' && 'main') || github.sha }}" in jobs["plan-candidates"]
    assert "ref: ${{ github.ref == 'refs/heads/main' && 'main' || github.sha }}" in jobs["candidate"]
    # the real run keeps its queue; a rehearsal has its own
    assert "group: daily-maintenance${{ github.ref != 'refs/heads/main' && format('-rehearsal-{0}', " \
           "github.ref_name) || '' }}" in text
    make = step_script("Make the candidate (no credentials)", "daily-maintenance.yml")
    assert 'if [ "$GITHUB_REF" != "refs/heads/main" ]; then start="$GITHUB_SHA"; fi' in make
    # the automatic fixes of the real candidate are carried over only by the real run
    assert make.index('[ "$GITHUB_REF" = "refs/heads/main" ]; then') < make.index("git cherry-pick -x")
    # never a fix AUTOMAT took back since: carried over, it was on the branch again every day (JAMS.md 67)
    assert re.search(r'kept=\$\(python3 -I tools/automat-repair\.py kept --checkout "origin/\$BRANCH"\)\n\s+for c in \$kept; do\n\s+'
                     r"git cherry-pick -x", make)
