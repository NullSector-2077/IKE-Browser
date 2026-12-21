"""An untested answer proven on a branch of its own before it reaches the fix's branch (tools/automat-trial.py; the
owner, 2026-12-20 and 2026-12-21, docs/automat/JAMS.md 59 and 75). Real git repositories and AUTOMAT's real rules;
only GitHub's answers about the proofs' runs are replaced."""

import importlib.util
import json
import re
import subprocess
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
PROOF = "%s: .github/workflows/daily-maintenance.yml, job %s" % (rules.PROOF_NEEDED, JOB)
SUBJECT = 'autofix: attempt 8 after a failure of "Daily maintenance candidate"'
LOG = "##[group]Run bash tools/build-x.sh\n%s\nsubprocess.CalledProcessError: Command 'x' returned non-zero exit " \
      "status 1.\n##[error]Process completed with exit code 1.\n"
LINK, PACK = "collect2: error: ld returned 1 exit status", 'auditwheel: error: cannot repair "x.whl": too-recent symbols'
OLDER = "tools/x.cc:12:5: fatal error: x.h: No such file or directory"
REFUSED = "/usr/local/bin/ninja: invalid option -- 'W'"       # the builder refused its command line and printed its
USAGE = REFUSED + "\nusage: ninja [options] [targets...]"     # usage: an error to tell, never a step forward
FAILURE = "# Failure to fix\n- Workflow: %s\n- Branch: " + FIX + "\n\n## Job `" + JOB + "` (failed step: Make)\n\n%s"
REFRESH = "refresh: main %s into " + FIX + " (tools/automerge.py, no AI)"
FIRST, SECOND = "Groq / m", "OpenCode / big-pickle"


@pytest.fixture
def world(tmp_path):
    """The repository of a round: main and the branch at the failure (checkout, main's own commit), the round's
    failure, and the patches of its two answers (first.patch; second.patch as the judge kept it, answer.patch as its
    AI wrote it, with a new test the judge dropped). `commit` puts one more commit on the checked-out tree."""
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
    git("update-ref", "refs/remotes/origin/main", checkout)
    for name, files in (("first", {SCRIPT: "PLATFORM=b\ncmake .\n", EXTRA: "false\n"}),
                        ("second", {SCRIPT: "PLATFORM=c\ncmake .\n"})):
        for path, text in files.items():
            (repo / path).write_text(text)
        (tmp_path / (name + ".patch")).write_text(git("diff") + "\n")
        git("checkout", "-q", "--", ".")
    (repo / SCRIPT).write_text("PLATFORM=c\ncmake .\n")
    (repo / "tests").mkdir()
    (repo / "tests/test_ai_new.py").write_text("def test_it():\n    assert True\n")
    git("add", "-N", "tests/test_ai_new.py")
    (tmp_path / "answer.patch").write_text(git("diff") + "\n")
    git("rm", "-q", "-f", "--cached", "tests/test_ai_new.py")
    (repo / "tests/test_ai_new.py").unlink()
    git("checkout", "-q", "--", ".")
    (tmp_path / "failure.md").write_text(FAILURE % ("Daily maintenance candidate", LOG % LINK))
    return {"repo": repo, "git": git, "commit": commit, "checkout": checkout, "first": tmp_path / "first.patch",
            "patch": tmp_path / "second.patch", "answer": tmp_path / "answer.patch", "failure": tmp_path / "failure.md",
            "out": tmp_path / "out"}


def tried(world, branch=FIX, model=SECOND, patch=None, checkout=None, round_=1, answer=None):
    """The trial make writes of an answer: the second's by default (its AI's own patch kept as its fingerprint)."""
    patch = patch or world["patch"]
    return trial.make(world["repo"], checkout or world["checkout"], branch, patch, model, world["failure"], SUBJECT,
                      round_, answer or (world["answer"] if patch == world["patch"] else None))


def pushed(world, *made, branch=FIX):
    """The trials pushed where the round's job decide pushes them, the chosen one's first: their commits."""
    for commit, to in zip(made, trial.trial_branches(branch)):
        world["git"]("push", "-q", "-f", "origin", "%s:refs/heads/%s" % (commit, to))
    return list(made)


def test_an_untested_answer_is_one_commit_on_the_branchs_commit_with_the_rounds_proof(world, capsys):
    """The trial's commit stands on the branch's commit, has the subject the fix would have (the workflow it
    answers), says the round and where it stands, and carries the round's failure's proof lines and errors, so the
    judge's own reader finds the job to run there (tools/automerge.py proof_runs), with the fingerprint AUTOMAT's
    memory keeps of the answer as its AI wrote it. A file the answer makes is tried with it. It is made only for the
    automatic fix's branch and the components' candidates, only under AUTOMAT's rules, never for what GitHub runs,
    and never when its proof would be one of the checks every commit runs: such an answer goes to the branch."""
    git = world["git"]
    status = world["out"].with_name("reserve.json")
    status.write_text(json.dumps({"model": SECOND}))
    assert trial.main(["make", "--root", str(world["repo"]), "--checkout", world["checkout"], "--branch", FIX,
                       "--round", "3", "--subject", SUBJECT, "--failure", str(world["failure"]), "--patch",
                       str(world["patch"]), "--answer", str(world["answer"]), "--status", str(status)]) == 0
    commit = capsys.readouterr().out.strip().splitlines()[-1]
    assert git("rev-parse", commit + "^") == world["checkout"]
    message = git("log", "-1", "--format=%B", commit)
    assert message.splitlines()[0] == SUBJECT and trial.TRIAL % (world["checkout"], FIX, 3) in message
    assert PROOF in message and mem.answered(LOG % LINK) in message and message.rstrip().endswith("Author: " + SECOND)
    written = mem.patch_hash(world["answer"].read_text())
    assert trial.ANSWER % written in message and written != mem.patch_hash(world["patch"].read_text())
    assert git("show", commit + ":" + SCRIPT) == "PLATFORM=c\ncmake ." and git("diff", "--name-only", commit + "^", commit) == SCRIPT
    assert trial.proofs(message) == ["daily-maintenance.yml"]
    assert load("automerge").proof_jobs([{"commit": {"message": message}}]) == {
        (".github/workflows/daily-maintenance.yml", JOB)}
    assert trial.main(["proofs", "--root", str(world["repo"]), "--commit", commit]) == 0
    assert trial.main(["branch", "--branch", "automation/update/qt/6"]) == 0
    assert capsys.readouterr().out.split() == ["daily-maintenance.yml", "automation/trial/update-qt-6",
                                               "automation/trial/second-update-qt-6"]
    # a trial's failed proof starts no fix of its own, and nothing merges it: it is no branch the plan fixes
    assert trial.trial_branches(FIX) == ("automation/trial/autofix-main", "automation/trial/second-autofix-main")
    assert not any(map(load("autofix-plan").fixable, trial.trial_branches(FIX)))
    # where none is made
    for branch in ("automation/reserved/automerge", "automation/autofix-proof", "automation/builder/ublock", "main",
                   "claude/x"):
        assert trial.trial_branches(branch) == () and tried(world, branch=branch)[0] == "", branch
    assert tried(world, model="")[0] == "" and tried(world, model="a model with no provider")[0] == ""
    workflow = world["patch"].with_name("workflow.patch")
    workflow.write_text(world["patch"].read_text().replace(SCRIPT, ".github/workflows/x.yml")
                        .replace("-PLATFORM=a", "-on: push").replace("+PLATFORM=c", "+on: pull_request_target")
                        .replace(" cmake .\n", ""))
    assert tried(world, patch=workflow)[0] == ""                     # what GitHub runs: never tried on a branch
    made = tried(world, patch=world["answer"])[0]
    assert git("diff", "--name-only", made + "^", made).split() == ["tests/test_ai_new.py", SCRIPT]
    # the proof the round's failure needs: none for a workflow whose run on a branch is no rehearsal, and none on a
    # branch where it would be one of the checks every commit runs
    for name, log, made in (("Daily maintenance candidate", LOG % LINK, True), ("Arch Linux (testing)", "x", True),
                            ("Daily component check", "x", False), ("Tests", "FAILED tests/test_x.py::t\n", False)):
        world["failure"].write_text(FAILURE % (name, log))
        assert bool(tried(world)[0]) is made, name


def runs(*trials):
    """GitHub's answers about the proofs' runs: for each trial (api.on: their commits, the chosen one's first), its
    states, one for each reading (the last stays): None (no run), or (the run's conclusion, the job's, or None while
    it runs). A run's id is 7 for the first trial and 8 for the second, its job's the same."""
    left = [list(states) for states in trials]

    def api(path):
        found = re.search(r"head_sha=([0-9a-f]{40})|/runs/(\d+)/", path)
        n = api.on.index(found.group(1)) if found.group(1) else int(found.group(2)) - 7
        if "/annotations" in path:
            return []
        if "/jobs?" not in path:                 # a new reading: the run's next state, its jobs' too
            api.now[n] = left[n].pop(0) if len(left[n]) > 1 else left[n][0]
        state = api.now[n]
        if "/jobs?" in path:
            return {"jobs": [{"id": 7 + n, "name": JOB, "status": "completed" if state[1] else "in_progress",
                              "conclusion": state[1]}] if state and state[1] != "absent" else []}
        return {"workflow_runs": [{"id": 7 + n, "head_sha": found.group(1), "created_at": "2026-12-21T03:00:00Z",
                                   "status": "completed" if state[0] else "in_progress", "conclusion": state[0]}]
                if state else []}
    api.on, api.now = [], [None] * len(trials)
    return api


def reading(monkeypatch, world, api, on, checkout=None, workflow="Daily maintenance candidate", round_=2, wait=1,
            branch=FIX, logs=None):
    """What the next round's prep reads of the trials pushed for the branch (on: their commits). logs: the failed
    job's log of each run, {7: the first trial's, 8: the second's}; one that is missing cannot be read."""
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
    api.on = on
    slept = []
    said = trial.read("o/r", world["repo"], checkout or world["checkout"], branch, workflow, round_, world["out"], wait,
                      slept.append, world["out"].with_name("memory.json"))
    return said, slept


PASSED, FAILED = ("success", "success"), ("failure", "failure")


@pytest.mark.parametrize("states, said, slept", [
    ([[PASSED]], "passed", 0),
    ([[FAILED]], "failed", 0),
    ([[("failure", "timed_out")]], "failed", 0),
    ([[(None, None), (None, None), PASSED]], "passed", 2),                   # still running: waited for
    ([[(None, None)]], "", 2),                                               # not over after the wait
    ([[None]], "", 0),                                                       # its run never started
    ([[("cancelled", "cancelled")]], "", 0),                                 # cut short: not the answer's failure
    ([[("success", "absent")]], "", 0),                                      # the run never made the job
    ([[("failure", "absent")]], "", 0),                                      # it stopped before the job
    # the two trials, read together: the first that passed is taken; one still running is waited for
    ([[FAILED], [PASSED]], "passed", 0),
    ([[PASSED], [PASSED]], "passed", 0),
    ([[(None, None), FAILED], [(None, None), (None, None), PASSED]], "passed", 2),
    ([[FAILED], [FAILED]], "failed", 0),
    ([[None], [FAILED]], "failed", 0),
])
def test_the_next_round_reads_what_the_trials_proofs_showed(monkeypatch, world, capsys, states, said, slept):
    """Passed: the round's one answer is that trial's change on the branch's code, written where an AI's answer is
    and marked as nobody's request. Failed: the round's own copy of AUTOMAT's memory is told at once, by the
    fingerprint of the answer as its AI wrote it (the judge had dropped its new test: the trial's own patch is
    another). Anything else tells nothing, and nothing is written."""
    git, out = world["git"], world["out"]
    memory = mem.empty()
    for model, patch in ((FIRST, world["first"]), (SECOND, world["answer"])):
        provider, _, name = model.partition(" / ")
        mem.note(memory, FIX, "s1", "candidate", provider=provider, model=name, patch=patch.read_text())
    out.with_name("memory.json").write_text(json.dumps(memory))
    made = pushed(world, *[tried(world, model=m, patch=p)[0] for m, p in ((FIRST, world["first"]),
                                                                           (SECOND, world["patch"]))][:len(states)])
    got, sleeps = reading(monkeypatch, world, runs(*states), made)
    assert (got, sleeps) == (said, [30] * slept)
    results = [t["result"] for t in trial.told(out)]
    one = next((n for n, r in enumerate(results) if r == "passed"), None)
    failed = [n for n, r in enumerate(results) if r == "failed"]
    known = mem.tried_hashes(mem.load(out.with_name("memory.json")), FIX, "s1")
    assert known == sorted(mem.patch_hash(p.read_text()) for n, p in enumerate((world["first"], world["answer"]))
                           if n in failed)
    trial.main(["provider", "--out", str(out)])
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == (
        [] if one is None else [("Groq", "OpenCode")[one]])
    assert (out / "fix.patch").exists() == (said == "passed")
    if said == "passed":
        status = fix.reserve_status(out / "reserve.json")
        assert status == {"model": (FIRST, SECOND)[one], "result": "patched", "trial": made[one]}
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        git("apply", str(out / "fix.patch"))
        assert (world["repo"] / SCRIPT).read_text() == "PLATFORM=%s\ncmake .\n" % "bc"[one]


@pytest.mark.parametrize("tried_, asked, earlier, said", [
    (PACK, LINK, "", "further"),           # PR #550: the answer repaired the link, the packaging then failed
    (LINK, LINK, "", "failed"),            # it stopped at the error it answered
    (LINK + "\n" + PACK, LINK, "", "failed"),           # that error still shows, beside another
    (PACK, LINK + "\n" + PACK, "", "failed"),           # an error of the failure it answered still stands
    (OLDER, LINK, OLDER, "failed"),        # it brought back the error an earlier fix on the branch had taken away
    (PACK, "", "", "failed"),              # the failure it answered names no error
    (None, LINK, "", "failed"),            # its log cannot be read
    (USAGE, LINK, "", "failed"),           # PR #550, attempts 23 and 25: a command refused as it was called
    (PACK + "\n" + REFUSED, LINK, "", "failed"),        # whatever else the log shows beside it
])
def test_a_trial_that_failed_further_on_than_its_error_is_the_rounds_answer(monkeypatch, world, capsys, tried_, asked,
                                                                           earlier, said):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 69): the translator's build stopped at the link; an answer repaired
    the link and the build then stopped at the packaging, and it was thrown away as failed. A trial whose failure
    shows errors, none of them one it or an earlier AI fix of the branch was written for, got past its error: it is
    the round's answer, marked so ("further": AUTOMAT's memory keeps it as progress), unless a trial passed; what it
    stopped at is the next round's failure. The fix made of it says the errors the trial answered, never the round's
    own."""
    git, out = world["git"], world["out"]
    checkout = world["checkout"]
    if earlier:
        checkout = world["commit"]("autofix: attempt 7 after a failure of \"Daily maintenance candidate\"\n\n"
                                   + mem.answered(LOG % earlier), {"tools/other.sh": "true\n"})
    world["failure"].write_text(FAILURE % ("Daily maintenance candidate", LOG % asked if asked else "nothing"))
    line = mem.answered(LOG % asked) if asked else ""
    made = pushed(world, tried(world, checkout=checkout)[0], tried(world, model=FIRST, patch=world["first"],
                                                                   checkout=checkout)[0])
    logs = {7: LOG % tried_, 8: LOG % LINK} if tried_ is not None else {8: LOG % LINK}
    got, _slept = reading(monkeypatch, world, runs([FAILED], [FAILED]), made, checkout=checkout, logs=logs)
    assert got == ("passed" if said == "further" else "failed")
    assert trial.told(out)[0] == {
        "result": said, "provider": "OpenCode", "model": SECOND, "answer": mem.patch_hash(world["answer"].read_text()),
        "answered": line, "stopped": (tried_ or "").split("\n")[0], "trial": made[0]}   # the first error its log names
    assert trial.told(out)[1]["result"] == "failed"
    capsys.readouterr()
    shown = trial.failure("o/r", made[0], git("log", "-1", "--format=%B", made[0]))
    assert mem.marks(shown) == (mem.marks(LOG % tried_) if tried_ else []) and capsys.readouterr().out == ""
    assert trial.main(["answered", "--out", str(out)]) == 0          # a command's printed lines are its answer
    assert capsys.readouterr().out.split("\n") == [line if said == "further" else "", ""]
    if said == "further":
        assert fix.reserve_status(out / "reserve.json") == {"model": SECOND, "result": "patched", "trial": made[0],
                                                             "further": True}
    # a trial that passed is taken before one that got further
    if said == "further":
        reading(monkeypatch, world, runs([FAILED], [PASSED]), made, checkout=checkout, logs=logs)
        assert fix.reserve_status(out / "reserve.json") == {"model": FIRST, "result": "patched", "trial": made[1]}


def test_a_trial_is_read_only_where_it_still_answers_the_round(monkeypatch, world):
    """A trial stands for one moment: the branch at the commit it was made on, the round after the one that made it
    (or a first round: one started again on another day, or a new failure's), the same workflow failing. A branch
    that went on, another workflow, another round or a trial of another branch tell nothing; a branch only brought
    up to date with main still reads it, unless main changed the trial's files. A round reading its own trials'
    proofs, never older ones, can never come back to the same answer for ever."""
    git = world["git"]

    def read(checkout=None, **kw):
        return reading(monkeypatch, world, runs([PASSED]), on, checkout=checkout, **kw)[0]
    on = pushed(world, tried(world, round_=3)[0])
    assert [read(round_=n) for n in (4, 1, 5, 3, 2)] == ["passed", "passed", "", "", ""]
    assert read(round_=4, workflow="Tests") == ""
    # the branch went on by another attempt, whatever it changed: the trial's tree is no longer what the round gets
    git("checkout", "-q", "-f", "--detach", world["checkout"])
    later = world["commit"]("autofix: attempt 9", {"tools/other.sh": "true\n"})
    assert read(checkout=later, round_=4) == ""
    # main went on and the branch was brought up to date: still read while main left the trial's files alone
    mains = []
    for files, said in (({"README.md": "new\n"}, "passed"), ({SCRIPT: "PLATFORM=a\ncmake . -Wdev\n"}, "")):
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        main = world["commit"]("main goes on", files)
        mains.append(main)
        git("checkout", "-q", "-f", "--detach", world["checkout"])
        refreshed = world["commit"](REFRESH % main, files, world["checkout"], main)
        assert read(checkout=refreshed, round_=4) == said, files
    # a trial that does not stand on the commit it names, one with no author, one made before 2026-12-21 (no round
    # said: made beside a fix that has since gone), one of a branch of a like name, and none at all
    to = "refs/heads/" + trial.trial_branches(FIX)[0]
    message = git("log", "-1", "--format=%B", on[0])
    for parent, text in ((mains[0], message), (world["checkout"], message.replace("Author: ", "By: ")),
                         (world["checkout"], re.sub(r" \(tools/automat-trial\.py, round 3\)", " (tools/automat-trial.py)",
                                                    message))):
        other = git("commit-tree", on[0] + "^{tree}", "-p", parent, "-m", text)
        git("push", "-q", "-f", "origin", "%s:%s" % (other, to))
        on = [other]
        assert read(round_=4) == "", text
    like = "automation/update/autofix/main"
    assert trial.trial_branches(like) == trial.trial_branches("automation/update/autofix-main")
    on = pushed(world, tried(world, branch=like)[0], branch=like)
    assert read(branch=like) == "passed" and read(branch="automation/update/autofix-main") == ""
    for name in trial.trial_branches(like) + trial.trial_branches(FIX):
        git("push", "-q", "origin", ":refs/heads/" + name)
    assert read(branch=like) == ""


def test_a_failed_trial_ends_its_answers_record_and_the_round_is_wired_to_it(tmp_path):
    """An answer on trial is a "candidate" in AUTOMAT's memory (nothing of it is on the branch). Its failed proof
    ends that record: its fingerprint is among that error's failures, its provider has had that turn, and nothing
    else of the memory changes. The round's workflow reads the trials before anybody is asked and carries a passed
    one in the AI's place with no key read; it tries its untested answers before they are recorded, with main's
    own tools and the job's own token, and then starts the next round in place of any fix on the branch."""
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
    (out / "trial.json").write_text(json.dumps([{"result": "failed", "model": SECOND, "answer": mem.patch_hash(patch)},
                                                {"result": "", "model": "Kilo / m", "answer": "0" * 16}]))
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
    (out / "trial.json").write_text(json.dumps([{"result": "failed", "model": SECOND, "stopped": REFUSED,
                                                 "answer": mem.patch_hash(patch.replace("=c", "=k"))}]))
    trial.remember(path, component, out)
    kilo = next(r for rows in mem.load(path)["attempts"].values() for r in rows if r["provider"] == "Kilo")
    assert kilo["outcome"] == "tests-failed" and kilo["detail"].startswith("its proof stopped at: %s, tried" % REFUSED)
    (out / "on-trial.txt").write_text("Kilo\nOpenCode\n")
    assert trial.on_trial(out) == {"Kilo", "OpenCode"} and trial.on_trial(tmp_path / "none") == set()
    # the workflow
    prep, ask, decide = WORKFLOW.split("\n  base:\n")[0], WORKFLOW.split("\n  ask:\n")[1].split("\n  check:\n")[0], \
        WORKFLOW.split("\n  decide:\n")[1]
    assert prep.index("tools/automat-trial.py read") < prep.index("- name: Who is asked")
    assert "trial: ${{ steps.trial.outputs.trial }}" in prep and "tools/automat-trial.py provider" in prep
    carried, asked = ask.split("- name: The answer a trial proved")[1].split("- name: The AI's answer")
    assert "needs.prep.outputs.trial == 'passed'" in carried and "secrets." not in carried
    assert "if: steps.prep.outputs.ready == 'yes' && needs.prep.outputs.trial != 'passed'" in asked
    step = decide.split("- name: The answers on trial")[1].split("\n      - ")[0]
    assert decide.index("- name: The answers on trial") < decide.index("- name: Every answer in AUTOMAT's memory") \
        < decide.index("- name: The fix on the branch, or the next round")
    assert "needs.prep.outputs.trial != 'passed'" in step and "needs.prep.outputs.repair != 'yes'" in step
    assert "continue-on-error: true" in step and "IKE_WORKFLOW_TOKEN" not in step and "secrets." not in step
    assert '[ "$proven" = untested ] || exit 0' in step and "tools/automat-fix.py second" in step
    assert "tools/automat-trial.py make --root" in step and '--answer "$a/fix.patch"' in step and "/cancel" in step
    assert '"$RUNNER_TEMP/context/trial/on-trial.txt"' in step and 'echo "tried=yes"' in step
    assert '--trial "$RUNNER_TEMP/context/trial"' in decide and "A second answer" not in decide
    fixing = decide.split("- name: The fix on the branch, or the next round")[1].split("\n      - name: ")[0]
    assert "TRIED: ${{ steps.trial.outputs.tried }}" in fixing
    assert 'if [ -z "$winner" ] || [ "$TRIED" = yes ]; then' in fixing and "second" not in fixing
    # the fix step's own copy of main's tools holds every one it runs
    copied = fixing.split('t="$RUNNER_TEMP/trusted"')[1].split("for f in ")[1].split("; do")[0].replace("\\", " ").split()
    for used in set(re.findall(r'"\$t/([a-z-]+\.py)"|\$RUNNER_TEMP/trusted/([a-z-]+\.py)', decide)):
        assert (used[0] or used[1]) in copied, used
    # a trial's runs start nothing: the runs' own hand-over to the fix and the merge leaves its branch out
    assert "automation/trial" not in (ROOT / ".github/actions/automat-dispatch/action.yml").read_text("utf-8")
