"""A round's second answer tried beside the one it takes (tools/automat-trial.py; the owner, 2026-12-20,
docs/automat/JAMS.md 59). Real git repositories and AUTOMAT's real rules; only GitHub's answers about the proof's
run are replaced."""

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github" / "workflows" / "automat-fix.yml").read_text("utf-8")


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


trial, fix, mem, rules = load("automat-trial"), load("automat-fix"), load("automat-memory"), load("automat-rules")
FIX, SCRIPT, EXTRA, JOB = "automation/autofix-main", "tools/build-x.sh", "tools/extra.sh", "candidate (x)"
PROOF = "%s: .github/workflows/%%s, job %s" % (rules.PROOF_NEEDED, JOB)
MESSAGE = ('autofix: attempt 8 after a failure of "Daily maintenance candidate"\n\nChain: AUTOMAT\'s simple chain '
           "(round 1)\n%s\nRun: https://example.invalid/1\nAuthor: Groq / m\n")
REFRESH = "refresh: main %s into " + FIX + " (tools/automerge.py, no AI)"
SECOND = "OpenCode / big-pickle"


@pytest.fixture
def world(tmp_path):
    """The repository of a round: main, the branch at the failure (checkout), the fix the round took (beside) and
    the patch of its second answer. `commit` puts one more commit on the checked-out tree."""
    origin, repo = tmp_path / "origin.git", tmp_path / "r"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "commit.gpgsign=false",
                               *a], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    def commit(message, files, *parents):
        for name, text in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text)
        git("add", "-A")
        if parents:                             # a merge: the tree as it stands, with these parents
            made = git("commit-tree", git("write-tree"), *[x for p in parents for x in ("-p", p)], "-m", message)
            git("checkout", "-q", "--detach", made)
            return made
        git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")
    git("remote", "add", "origin", str(origin))
    checkout = commit("main", {SCRIPT: "PLATFORM=a\ncmake .\n", "ike/__init__.py": '__version__ = "1"\n',
                               ".github/workflows/x.yml": "on: push\n", EXTRA: "true\n"})
    # the second answer: as the judge kept it (second.patch), and as its AI wrote it, with a test the judge dropped
    (repo / SCRIPT).write_text("PLATFORM=c\ncmake .\n")
    (tmp_path / "second.patch").write_text(git("diff") + "\n")
    (repo / "tests").mkdir()
    (repo / "tests/test_ai_new.py").write_text("def test_it():\n    assert True\n")
    git("add", "-N", "tests/test_ai_new.py")
    (tmp_path / "answer.patch").write_text(git("diff") + "\n")
    git("rm", "-q", "-f", "--cached", "tests/test_ai_new.py")
    (repo / "tests/test_ai_new.py").unlink()
    git("checkout", "-q", "--", ".")
    # the fix the round took: its own change (another file of its own too), and the version it raised
    beside = commit(MESSAGE % (PROOF % "daily-maintenance.yml"), {
        SCRIPT: "PLATFORM=b\ncmake .\n", EXTRA: "false\n", "ike/__init__.py": '__version__ = "2"\n'})
    return {"repo": repo, "git": git, "commit": commit, "checkout": checkout, "beside": beside,
            "patch": tmp_path / "second.patch", "answer": tmp_path / "answer.patch", "out": tmp_path / "out"}


def tried(world, branch=FIX, model=SECOND, beside=None, patch=None):
    return trial.make(world["repo"], world["checkout"], beside or world["beside"], branch,
                      patch or world["patch"], model, world["answer"])


def test_the_second_answer_is_one_commit_beside_the_fix_with_the_fixs_own_proof(world):
    """The trial's commit stands on the fix's own parent, says whose answer it is and what it is tried beside, and
    carries the fix's proof lines, so the judge's own reader finds the job to run there (tools/automerge.py
    proof_runs), and the fingerprint AUTOMAT's memory keeps of the answer as its AI wrote it. It is made only
    beside the automatic fix's branch and the components' candidates, only under AUTOMAT's rules, never beside a
    fix that made or removed a file, and never when its proof would be one of the checks every commit runs."""
    git = world["git"]
    commit, why = tried(world)
    assert why == "" and git("rev-parse", commit + "^") == world["checkout"]
    message = git("log", "-1", "--format=%B", commit)
    assert message.splitlines()[0] == 'autofix: attempt 8 after a failure of "Daily maintenance candidate"'
    assert trial.TRIAL % (world["beside"], FIX) in message and PROOF % "daily-maintenance.yml" in message
    assert message.rstrip().endswith("Author: " + SECOND) and "Chain:" not in message
    written = mem.patch_hash(world["answer"].read_text())
    assert trial.ANSWER % written in message and written != mem.patch_hash(world["patch"].read_text())
    assert git("show", commit + ":" + SCRIPT) == "PLATFORM=c\ncmake ." and git("diff", "--name-only", commit + "^", commit) == SCRIPT
    assert trial.proofs(message) == ["daily-maintenance.yml"]
    merge = load("automerge")
    assert merge.proof_jobs([{"commit": {"message": message}}]) == {(".github/workflows/daily-maintenance.yml", JOB)}
    assert trial.trial_branch(FIX) == "automation/trial/autofix-main"
    assert trial.trial_branch("automation/update/qt/6") == "automation/trial/update-qt-6"
    # a trial's failed proof starts no fix of its own, and nothing merges it: it is no branch the plan fixes
    assert not load("autofix-plan").fixable(trial.trial_branch(FIX))
    # where none is made
    for branch in ("automation/reserved/automerge", "automation/autofix-proof", "automation/builder/ublock", "main",
                   "claude/x"):
        assert trial.trial_branch(branch) == "" and tried(world, branch=branch)[0] == "", branch
    assert tried(world, model="")[0] == "" and tried(world, model="a model with no provider")[0] == ""
    workflow = world["patch"].with_name("workflow.patch")
    workflow.write_text(world["patch"].read_text().replace(SCRIPT, ".github/workflows/x.yml")
                        .replace("-PLATFORM=a", "-on: push").replace("+PLATFORM=c", "+on: pull_request_target")
                        .replace(" cmake .\n", ""))
    assert tried(world, patch=workflow)[0] == ""                     # what GitHub runs: never tried on a branch
    # an answer that makes a file is tried with it; beside a fix that made one, no answer is (it could not be
    # taken in that fix's place: a file would go)
    commit = tried(world, patch=world["answer"])[0]
    assert git("diff", "--name-only", commit + "^", commit).split() == ["tests/test_ai_new.py", SCRIPT]
    git("checkout", "-q", "-f", "--detach", world["checkout"])
    maker = world["commit"](MESSAGE % (PROOF % "daily-maintenance.yml"), {"tools/made.sh": "true\n"})
    assert tried(world, beside=maker) == ("", "the fix made or removed a file")
    for proof, made in ((PROOF % "arch-testing.yml", True), (PROOF % "tests.yml", False), ("", False),
                        (PROOF % "daily-maintenance.yml" + "\n" + PROOF % "arch.yml", False)):
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        other = world["commit"](MESSAGE % proof, {SCRIPT: "PLATFORM=b\n"})
        assert bool(tried(world, beside=other)[0]) is made, proof


def test_the_trial_runs_with_only_the_tools_the_round_copied_aside(world, tmp_path):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 62): the first real round with a second answer made no trial.
    The job decide runs main's tools from a copy made before the branch is checked out, and the trial's tool
    loaded one that was not among them (tools/automat-memory.py): the step ended on a traceback, "no second
    answer is tried". The step's own commands are run here from a folder that holds only what the workflow
    copies, so a tool one of them loads and the workflow leaves out fails this test."""
    decide = WORKFLOW.split("\n  decide:\n")[1]
    copied = decide.split('t="$RUNNER_TEMP/trusted"')[1].split("for f in ")[1].split("; do")[0].replace("\\", " ").split()
    aside = tmp_path / "trusted"
    aside.mkdir()
    for name in copied:
        (aside / name).write_text((ROOT / "tools" / name).read_text("utf-8"), "utf-8")
    status = tmp_path / "reserve.json"
    status.write_text(json.dumps({"model": SECOND}))

    def run(*args):
        done = subprocess.run([sys.executable, "-I", str(aside / "automat-trial.py"), *map(str, args)],
                              cwd=world["repo"], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr[-600:]
        return done.stdout.strip().splitlines()[-1]
    commit = run("make", "--checkout", world["checkout"], "--beside", world["beside"], "--branch", FIX,
                 "--patch", world["patch"], "--answer", world["answer"], "--status", status)
    assert len(commit) == 40 and world["git"]("rev-parse", commit + "^") == world["checkout"]
    assert run("branch", "--branch", FIX) == "automation/trial/autofix-main"
    assert run("proofs", "--commit", commit) == "daily-maintenance.yml"
    for used in set(re.findall(r'"\$t/([a-z-]+\.py)"|\$RUNNER_TEMP/trusted/([a-z-]+\.py)', decide)):
        assert (used[0] or used[1]) in copied, used



def runs(*states, fix=("failure", "failure")):
    """GitHub's answers about the proof's run on the trial's commit, one state for each reading: None (no run), or
    (the run's conclusion, the job's, or None while it runs); and about the fix's own proof on the branch's commits
    (api.at, {commit: state}: on the branch's commit it failed unless told otherwise)."""
    left = list(states)

    def api(path):
        shas = list(api.at)
        own = next((n for n, sha in enumerate(shas) if "head_sha=%s" % sha in path or "/runs/%d/" % (100 + n) in path), None)
        state = api.at[shas[own]] if own is not None else left[0] if "/jobs?" in path or len(left) == 1 else left.pop(0)
        if "/jobs?" in path:
            run = int(re.search(r"/runs/(\d+)/", path).group(1))            # a job's id is its run's: one log each
            return {"jobs": [{"id": run, "name": JOB, "status": "completed" if state[1] else "in_progress",
                              "conclusion": state[1]}] if state and state[1] != "absent" else []}
        if "/annotations" in path:
            return []
        return {"workflow_runs": [{"id": 7 if own is None else 100 + own, "head_sha": path.split("head_sha=")[1][:40],
                                   "created_at": "2026-12-20T03:00:00Z",
                                   "status": "completed" if state[0] else "in_progress", "conclusion": state[0]}]
                if state else []}
    api.at, api.fix = {}, fix
    return api


def reading(monkeypatch, world, api, checkout=None, workflow="Daily maintenance candidate", wait=1, branch=FIX,
            at=None, logs=None):
    """What the next round's prep reads of the trial pushed for the fix's branch (at: what the fix's own proof
    showed on which commits, {commit: state}; on the branch's commit it failed unless told). logs: the failed
    job's log of each run, {7: the trial's, 100: the fix's}; one that is missing cannot be read."""
    def log(path, raw=False, tries=1):
        found = (logs or {}).get(int(re.search(r"/jobs/(\d+)/logs", path).group(1)))
        if found is None:
            raise RuntimeError("no log")
        return found

    def tool(name, load=trial._tool):
        found = load(name)
        if name == "automerge":
            found.api = api
        if name == "autofix-plan":
            found.gh_api, found.time = log, type("Clock", (), {"sleep": staticmethod(lambda seconds: None)})
        return found
    monkeypatch.setattr(trial, "_tool", tool)
    api.at = at if at is not None else {checkout or world["beside"]: api.fix}
    slept = []
    said = trial.read("o/r", world["repo"], checkout or world["beside"], branch, workflow, world["out"], wait,
                      slept.append, world["out"].with_name("memory.json"))
    return said, slept


@pytest.mark.parametrize("states, said, slept", [
    ([("success", "success")], "passed", 0),
    ([("failure", "failure")], "failed", 0),
    ([("failure", "timed_out")], "failed", 0),
    ([(None, None), (None, None), ("success", "success")], "passed", 2),         # still running: waited for
    ([(None, None)], "", 2),                                                     # not over after the wait
    ([None], "", 0),                                                             # its run never started
    ([("cancelled", "cancelled")], "", 0),                                       # cut short: not the answer's failure
    ([("success", "absent")], "", 0),                                            # the run never made the job
    ([("failure", "absent")], "", 0),                                            # it stopped before the job
])
def test_the_next_round_reads_what_the_trials_proof_showed(monkeypatch, world, capsys, states, said, slept):
    """Passed: the round's one answer is the trial's change on the branch's code, the fix taken back in the trial's
    files and its raised version left alone, written where an AI's answer is and marked as nobody's request.
    Failed: the round's own copy of AUTOMAT's memory is told at once, by the fingerprint of the answer as its AI
    wrote it (the judge had dropped its new test: the trial's own patch is another). Anything else tells nothing,
    and nothing is written."""
    git, out = world["git"], world["out"]
    memory = mem.empty()
    mem.note(memory, FIX, "s1", "candidate", provider="OpenCode", model="big-pickle", patch=world["answer"].read_text())
    out.with_name("memory.json").write_text(json.dumps(memory))
    commit, _why = tried(world)
    git("push", "-q", "origin", "%s:refs/heads/%s" % (commit, trial.trial_branch(FIX)))
    got, sleeps = reading(monkeypatch, world, runs(*states))
    assert (got, sleeps) == (said, [30] * slept)
    assert trial.told(out).get("result", "") == said
    known = mem.tried_hashes(mem.load(out.with_name("memory.json")), FIX, "s1")
    assert known == [mem.patch_hash(world["answer"].read_text())] * (said == "failed")
    trial.main(["provider", "--out", str(out)])
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == ["OpenCode"] * (said == "passed")
    if said == "passed":
        status = fix.reserve_status(out / "reserve.json")
        assert status == {"model": SECOND, "result": "patched", "trial": commit}
        git("checkout", "-q", "-f", "--detach", world["beside"])
        git("apply", str(out / "fix.patch"))
        assert git("diff", "--name-only").split() == [SCRIPT, EXTRA]         # the fix's own other file is taken back
        assert (world["repo"] / SCRIPT).read_text() == "PLATFORM=c\ncmake .\n" and (world["repo"] / EXTRA).read_text() == "true\n"
    assert not (out / "fix.patch").exists() or said == "passed"


LOG = "##[group]Run bash tools/build-x.sh\n%s\nsubprocess.CalledProcessError: Command 'x' returned non-zero exit " \
      "status 1.\n##[error]Process completed with exit code 1.\n"
LINK, PACK = "collect2: error: ld returned 1 exit status", 'auditwheel: error: cannot repair "x.whl": too-recent symbols'
OLDER = "tools/x.cc:12:5: fatal error: x.h: No such file or directory"
REFUSED = "/usr/local/bin/ninja: invalid option -- 'W'"       # the builder refused its command line and printed its
USAGE = REFUSED + "\nusage: ninja [options] [targets...]"     # usage: an error to tell, never a step forward


@pytest.mark.parametrize("fixed, tried_, asked, said, on", [
    (LINK, PACK, LINK, "passed", "the fix"),         # PR #550: the trial repaired the link, the packaging then failed
    (LINK, LINK, LINK, "failed", "the fix"),         # both stopped at the error they answered
    (LINK, LINK + "\n" + PACK, LINK, "failed", "the fix"),      # the trial shows that error still, and another
    (LINK, PACK, LINK + "\n" + PACK, "failed", "the fix"),      # an error of the failure both answered still stands
    (PACK, PACK, LINK, "failed", "the fix"),         # the fix got past too: it stays on the branch, no trial is needed
    (PACK, LINK, LINK, "failed", "the fix"),
    (LINK, OLDER, LINK, "failed", "the fix"),        # the trial brought back the error an earlier fix had taken away
    (LINK, PACK, "", "failed", "the fix"),           # the fix does not say what it answered
    (LINK, None, LINK, "failed", "the fix"),         # the trial's log cannot be read
    (LINK, USAGE, LINK, "failed", "the fix"),        # PR #550, attempts 23 and 25: a command refused as it was called
    (LINK, PACK + "\n" + REFUSED, LINK, "failed", "the fix"),              # whatever else the log shows beside it
    (USAGE, PACK, LINK, "passed", "the fix"),        # PR #550, round 23: the fix stopped sooner (a wrong option)
    (None, PACK, LINK, "passed", "the fix"),         # the fix's log cannot be read: the trial's own says where it stopped
    # the branch was brought up to date since: the fix's failure is read where its proof ended, the commit the
    # round works on or the fix itself, never the other one's log
    (PACK, PACK, LINK, "failed", "the branch's commit"),
    (PACK, PACK, LINK, "failed", "the fix, the branch brought up to date since"),
])
def test_a_trial_that_failed_further_on_than_the_fix_is_this_rounds_answer(monkeypatch, world, capsys, fixed, tried_,
                                                                           asked, said, on):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 69): the translator's build stopped at the link; the round's fix
    changed nothing of it, its second answer repaired the link and the build then stopped at the packaging. Both
    proofs had failed, so the second answer was thrown away with the fix and the next round began at the link
    again. A trial whose failure shows errors, none of them one the branch's fixes answered, is taken as one that
    passed, unless the fix's failure says the same of the fix; a trial's failure that names no error is a failed
    trial as before."""
    git, out = world["git"], world["out"]
    git("update-ref", "refs/remotes/origin/main", world["checkout"])
    git("checkout", "-q", "-f", "--detach", world["checkout"])
    proof = PROOF % "daily-maintenance.yml"
    earlier = world["commit"](MESSAGE % (proof + "\n" + mem.answered(LOG % OLDER)), {"tools/other.sh": "true\n"})
    line = mem.answered(LOG % asked) if asked else ""
    beside = world["commit"](MESSAGE % (proof + ("\n" + line if asked else "")), {SCRIPT: "PLATFORM=b\ncmake .\n"})
    commit, why = trial.make(world["repo"], earlier, beside, FIX, world["patch"], SECOND, world["answer"])
    assert commit, why
    assert ([row for row in git("log", "-1", "--format=%B", commit).splitlines() if row.startswith("Errors answered")]
            == [line] * bool(asked))
    git("push", "-q", "origin", "%s:refs/heads/%s" % (commit, trial.trial_branch(FIX)))
    checkout, at, other = beside, None, None
    if on != "the fix":
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        main = world["commit"]("main goes on", {"README.md": "new\n"})
        git("checkout", "-q", "-f", "--detach", beside)
        checkout = world["commit"](REFRESH % main, {"README.md": "new\n"}, beside, main)
        there = ("failure", "failure") if on == "the branch's commit" else None
        at, other = {checkout: there, beside: ("failure", "failure")}, LINK
    ended = 100 if on != "the fix, the branch brought up to date since" else 101
    logs = {run: LOG % text for run, text in ((7, tried_), (ended, fixed), (201 - ended, other)) if text is not None}
    got, _slept = reading(monkeypatch, world, runs(("failure", "failure")), checkout=checkout, at=at, logs=logs)
    assert got == said and trial.told(out) == {
        "result": said, "provider": "OpenCode", "model": SECOND, "answer": mem.patch_hash(world["answer"].read_text()),
        "answered": line, "stopped": (tried_ or "").split("\n")[0]}                       # the first error its log names
    # the fix made of a trial's answer says the errors the trial answered, never this round's (the fix's failure)
    capsys.readouterr()
    shown = trial.failure("o/r", commit, git("log", "-1", "--format=%B", commit))
    assert mem.marks(shown) == (mem.marks(LOG % tried_) if tried_ else []) and capsys.readouterr().out == ""   # no warning there:
    assert trial.main(["answered", "--out", str(out)]) == 0         # a command's printed lines are its answer
    assert capsys.readouterr().out.split("\n") == [line if said == "passed" else "", ""]
    assert (out / "fix.patch").exists() == (said == "passed")
    if said == "passed":
        assert fix.reserve_status(out / "reserve.json") == {"model": SECOND, "result": "patched", "trial": commit}
        git("checkout", "-q", "-f", "--detach", beside)
        git("apply", str(out / "fix.patch"))
        assert (world["repo"] / SCRIPT).read_text() == "PLATFORM=c\ncmake .\n"


def test_a_trial_is_read_only_where_it_still_answers_the_round(monkeypatch, world, capsys):
    """The trial stands for one moment: the fix it was tried beside has failed its own proof, and this is that
    failure's first round. A branch that went on (another attempt), another workflow or another job of the same
    one failing (the fix's proof passed), a later round or a trial of another branch tell nothing; a branch only
    brought up to date with main still reads it, unless main changed the trial's files."""
    git, passed = world["git"], runs(("success", "success"))
    commit, _why = tried(world)
    git("push", "-q", "origin", "%s:refs/heads/%s" % (commit, trial.trial_branch(FIX)))
    assert reading(monkeypatch, world, passed)[0] == "passed"
    assert reading(monkeypatch, world, passed, workflow="Tests")[0] == ""
    args = ["read", "--repo", "o/r", "--root", str(world["repo"]), "--checkout", world["beside"], "--branch", FIX,
            "--workflow", "Daily maintenance candidate", "--out", str(world["out"]), "--wait", "0"]
    for round_, said in (("1", "passed"), ("2", "")):
        trial.main(args + ["--round", round_])
        assert capsys.readouterr().out.strip().splitlines()[-1:] == [said] * bool(said), round_
    # the fix's own proof passed, did not run or still runs: whatever else failed, the trial is not its answer
    for fine in (("success", "success"), ("failure", "success"), ("failure", "absent"), (None, None), None):
        assert reading(monkeypatch, world, runs(("success", "success"), fix=fine))[0] == "", fine
    # the branch went on by another attempt, whatever it changed: the trial's tree is no longer what the round gets
    git("checkout", "-q", "-f", "--detach", world["beside"])
    later = world["commit"](MESSAGE % (PROOF % "daily-maintenance.yml"), {"tools/other.sh": "true\n"})
    assert reading(monkeypatch, world, passed, checkout=later)[0] == ""
    # main went on and the branch was brought up to date: still read while main left the trial's files alone
    mains = []
    for files, said in (({"README.md": "new\n"}, "passed"), ({SCRIPT: "PLATFORM=a\ncmake . -Wdev\n"}, "")):
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        main = world["commit"]("main goes on", files)
        mains.append(main)
        git("checkout", "-q", "-f", "--detach", world["beside"])
        merged = dict(files) if said else {SCRIPT: "PLATFORM=b\ncmake . -Wdev\n"}
        refreshed = world["commit"](REFRESH % main, merged, world["beside"], main)
        assert reading(monkeypatch, world, passed, checkout=refreshed)[0] == said, files
        # the round went on at once after the refresh: the fix's proof failed on the fix itself and has no run, or
        # has not ended, on the refreshed commit; where it passed there, another job failed and the trial is not read
        failed = ("failure", "failure")
        for here, read in ((None, said), ((None, None), said), (("failure", "success"), ""), (failed, said)):
            at = {refreshed: here, world["beside"]: failed}
            assert reading(monkeypatch, world, passed, checkout=refreshed, at=at)[0] == read, (files, here)
        assert reading(monkeypatch, world, passed, checkout=refreshed, at={refreshed: None, world["beside"]: None})[0] == ""
    # a commit that only says it is a refresh, with the fix's own files, and no fix under it
    git("checkout", "-q", "-f", "--detach", world["checkout"])
    apart = world["commit"](REFRESH % mains[0], {SCRIPT: "PLATFORM=b\ncmake .\n", EXTRA: "false\n"})
    assert reading(monkeypatch, world, passed, checkout=apart)[0] == ""
    # a trial that does not stand on the fix's own parent, one made for a branch of a like name, and none at all
    to = "refs/heads/" + trial.trial_branch(FIX)
    elsewhere, _why = trial.make(world["repo"], mains[0], world["beside"], FIX, world["patch"], SECOND)
    git("push", "-q", "-f", "origin", "%s:%s" % (elsewhere, to))
    assert elsewhere and reading(monkeypatch, world, passed)[0] == ""
    nobody = git("commit-tree", commit + "^{tree}", "-p", world["checkout"], "-m",
                 git("log", "-1", "--format=%B", commit).replace("Author: ", "By: "))
    git("push", "-q", "-f", "origin", "%s:%s" % (nobody, to))
    assert reading(monkeypatch, world, passed)[0] == ""                      # a trial that does not say whose it is
    like = "automation/update/autofix/main"
    assert trial.trial_branch(like) == trial.trial_branch("automation/update/autofix-main")
    git("push", "-q", "-f", "origin", "%s:refs/heads/%s" % (tried(world, branch=like)[0], trial.trial_branch(like)))
    assert reading(monkeypatch, world, passed, branch=like)[0] == "passed"
    assert reading(monkeypatch, world, passed, branch="automation/update/autofix-main")[0] == ""
    git("push", "-q", "origin", ":" + to)
    assert reading(monkeypatch, world, passed)[0] == ""


def test_a_failed_trial_ends_its_answers_record_and_the_round_is_wired_to_it(tmp_path):
    """The second answer was a "candidate" in AUTOMAT's memory (it passed the judge, another was taken). Its failed
    proof ends that record: its fingerprint is among that error's failures, its provider has had that turn, and
    nothing else of the memory changes. The round's workflow reads the trial before anybody is asked, carries
    a passed one in the AI's place with no key read, and tries the second answer only after the fix's own push,
    with the job's own token."""
    memory, component, patch = mem.empty(), FIX, "--- a/x\n+++ b/x\n-PLATFORM=a\n+PLATFORM=c\n"
    mem.note(memory, component, "s1", "candidate", provider="OpenCode", model="big-pickle", patch=patch, proof="untested")
    mem.note(memory, component, "s1", "candidate", provider="Kilo", model="m", patch=patch.replace("=c", "=k"),
             proof="untested")
    mem.note(memory, "automation/update/y", "s1", "candidate", provider="OpenCode", model="m", patch=patch)
    mem.note(memory, component, "s1", "published", provider="Groq", model="m", patch=patch.replace("=c", "=b"),
             proof="untested")
    path, out = tmp_path / "memory.json", tmp_path / "trial"
    path.write_text(json.dumps(memory))
    out.mkdir()
    (out / "trial.json").write_text(json.dumps({"result": "failed", "model": SECOND, "answer": mem.patch_hash(patch)}))
    for _again in range(2):                         # read twice (a round started again): the same memory
        fix.main(["record", "--memory", str(path), "--quota", str(tmp_path / "quota.json"), "--component", component,
                  "--answers", str(tmp_path / "answers"), "--verdicts", str(tmp_path / "verdicts"), "--names", "[]",
                  "--trial", str(out), "--out", str(tmp_path / "round.json")])
    data = mem.load(path)
    got = sorted((key.split("@")[0], r["provider"], r["outcome"]) for key, rows in data["attempts"].items() for r in rows)
    assert got == [(FIX, "Groq", "published"), (FIX, "Kilo", "candidate"), (FIX, "OpenCode", "tests-failed"),
                   ("automation/update/y", "OpenCode", "candidate")]
    assert mem.tried_hashes(data, component, "s1") == [mem.patch_hash(patch)]
    assert mem.taken(data, component, "s1", fix.PROVEN) == {"Groq": 1, "OpenCode": 1}
    ended = next(r for rows in data["attempts"].values() for r in rows if r["outcome"] == "tests-failed")
    assert SECOND in ended["detail"] and "its proof failed" in ended["detail"]
    # where the trial's proof stopped, in its log's words, when it names an error (docs/automat/JAMS.md 70)
    refused = "/usr/local/bin/ninja: invalid option -- 'W'"
    (out / "trial.json").write_text(json.dumps({"result": "failed", "model": SECOND, "stopped": refused,
                                                "answer": mem.patch_hash(patch.replace("=c", "=k"))}))
    trial.remember(path, component, out)
    kilo = next(r for rows in mem.load(path)["attempts"].values() for r in rows if r["provider"] == "Kilo")
    assert kilo["outcome"] == "tests-failed" and kilo["detail"].startswith("its proof stopped at: %s, tried" % refused)
    # the workflow
    prep, ask, decide = WORKFLOW.split("\n  base:\n")[0], WORKFLOW.split("\n  ask:\n")[1].split("\n  check:\n")[0], \
        WORKFLOW.split("\n  decide:\n")[1]
    assert prep.index("tools/automat-trial.py read") < prep.index("- name: Who is asked")
    assert "trial: ${{ steps.trial.outputs.trial }}" in prep and "tools/automat-trial.py provider" in prep
    carried, asked = ask.split("- name: The answer a trial proved")[1].split("- name: The AI's answer")
    assert "needs.prep.outputs.trial == 'passed'" in carried and "secrets." not in carried
    assert "if: steps.prep.outputs.ready == 'yes' && needs.prep.outputs.trial != 'passed'" in asked
    assert '--trial "$RUNNER_TEMP/context/trial"' in decide
    step = decide.split("- name: A second answer tried beside the fix")[1].split("- uses:")[0]
    assert decide.index("- name: The push") < decide.index("- name: A second answer tried beside the fix")
    assert "if: steps.fix.outputs.new != '' && steps.fix.outputs.second != ''" in step and "continue-on-error: true" in step
    assert "IKE_WORKFLOW_TOKEN" not in step and '"$t/automat-trial.py" make' in step and "tools/" not in step.split("run: |")[1]
    assert 'if [ -z "$workflow$part" ]; then echo "second=' in decide       # never beside a workflow's or a reserved repair
    assert '--answer "$RUNNER_TEMP/answers/answer-$SECOND/fix.patch"' in step and "/cancel" in step
    # a trial's runs start nothing: the runs' own hand-over to the fix and the merge leaves its branch out
    assert "automation/trial" not in (ROOT / ".github/actions/automat-dispatch/action.yml").read_text("utf-8")
