"""What AUTOMAT repairs by itself, with no AI, before any AI is asked (tools/automat-repair.py; the owner,
2026-12-19, JAMS.md 37): licence files out of step with the engine's crates are written again by their own tool,
and a test an AI adapted in a way the rules refuse goes back to main's. Real git repositories; only cargo is
replaced (the writer of the licence files, here a function of Cargo.lock as the real one is)."""

import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest
from test_merge_and_mail import FULL_CHECKS, REPO, VERIFIED, merge, pr

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "automat-fix.yml"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


repair = load("automat-repair")
DOC, CRATES, TEST = "docs/THIRD-PARTY.md", "licenses/RUST-CRATES.txt", "tests/test_licences.py"
CHECKED = "def test_the_files_follow_the_crates():\n    out = check()\n    assert out == 0\n"
AI = ('autofix: attempt 1 after a failure of "Tests"\n\nChain: AUTOMAT\'s simple chain (round 1)\n'
      "Tests adapted to the update: %s\nAuthor: Cloudflare / m\n")
SECURITY = "security: yanked-x-1: x 1 -> 2 (cargo update, no AI)"
SEC_BRANCH, UPDATE_BRANCH = "automation/update/security-yanked-x-1", "automation/update/adblock-rust"


def licences(lock):
    """What the licence files must say for these crates (the stand-in for cargo metadata)."""
    return {DOC: "# Third parties\n\n%s" % lock, CRATES: "The crates:\n%s" % lock}


def written(tree):
    for name, text in licences((Path(tree) / "ike-adblock" / "Cargo.lock").read_text()).items():
        (Path(tree) / name).write_text(text)
    return True


@pytest.fixture
def world(tmp_path):
    """A repository whose main is in step; `branch` puts commits (message, {file: text}) on main and gives the
    last one."""
    repo = tmp_path / "r"
    repo.mkdir()

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "commit.gpgsign=false",
                               *a], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    def branch(*commits, start="main"):
        git("checkout", "-q", "--detach", start)
        for message, files in commits:
            for name, text in files.items():
                (repo / name).parent.mkdir(parents=True, exist_ok=True)
                (repo / name).write_text(text)
            git("add", "-A")
            git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")
    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "empty")
    main = branch(("1.0.0", dict(licences("x 1\ny 1\n"), **{"ike-adblock/Cargo.lock": "x 1\ny 1\n", TEST: CHECKED,
                                                           "ike/a.py": "A = 1\n", "CHANGELOG.md": "# Changelog\n"})))
    git("update-ref", "refs/remotes/origin/main", main)
    git("update-ref", "refs/heads/main", main)
    return repo, git, branch, main


def as_github(git, main, head):
    """The pull request's commits and files as GitHub gives them to the verified merge."""
    commits = [{"sha": s, "commit": {"message": git("log", "-1", "--format=%B", s)},
                "files": git("diff-tree", "--no-commit-id", "--name-only", "-r", s).split()}
               for s in git("rev-list", "--reverse", "%s..%s" % (main, head)).split()]
    files = [{"filename": n, "status": "modified", "patch": git("diff", main, head, "--", n)}
             for n in git("diff", "--name-only", main, head).split()]
    return commits, files


LOCK2 = {"ike-adblock/Cargo.lock": "x 2\ny 1\n"}
RUNS_IT = CHECKED.replace("    out = check()", "    subprocess.run(['python3', 'tools/third-party.py'])\n    out = check()")
CASES = {
    # 2026-12-19, #553: the security update moved a crate without the licence files, and an AI "solved" the failing
    # test by making it run the writer of the files it checks
    "the update without its licences, and an AI's test that runs their writer":
        (SEC_BRANCH, [(SECURITY, LOCK2), (AI % TEST, {TEST: RUNS_IT})], {DOC, CRATES}, {TEST}),
    "another component's update, no AI at all":
        (UPDATE_BRANCH, [("update: adblock-rust a -> b (no AI)", {"ike-adblock/Cargo.lock": "x 1\ny 1\nz 3\n"})],
         {DOC, CRATES}, set()),
    "one licence file written by hand":
        (SEC_BRANCH, [(SECURITY, dict(LOCK2, **{DOC: licences("x 2\ny 1\n")[DOC]}))], {CRATES}, set()),
    "only a test an AI made skip":
        (UPDATE_BRANCH, [(AI % TEST, {TEST: CHECKED.replace("    out", "    pytest.skip('later')\n    out")})],
         set(), {TEST}),
    "a test adapted as the rules allow stays":
        (UPDATE_BRANCH, [(AI % TEST, {TEST: CHECKED.replace("== 0", "== 1")})], set(), set()),
    "an AI's own new test is its own rule's":
        (UPDATE_BRANCH, [(AI % "", {"tests/test_ai_new.py": "def test_x():\n    subprocess.run(['true'])\n"})],
         set(), set()),
    "in step already": (SEC_BRANCH, [(SECURITY, dict(LOCK2, **licences("x 2\ny 1\n")))], set(), set()),
}


@pytest.mark.parametrize("ref, commits, stale, taken", CASES.values(), ids=list(CASES))
def test_what_needs_no_ai_is_found_and_repaired_in_one_commit(world, tmp_path, ref, commits, stale, taken):
    repo, git, branch, main = world
    head = branch(*commits)
    lines = repair.check(head, tmp_path / "found", repo, write=written)
    told = json.loads((tmp_path / "found" / repair.FOUND).read_text())
    assert (set(told["licences"]), set(told["tests"])) == (stale, taken)
    assert len(lines) == len(stale | taken) and all(any(line.startswith(n + ": ") for line in lines) for n in stale | taken)
    new = repair.apply(head, tmp_path / "found", repo)
    if not stale | taken:
        assert new == "" and lines == []
        return
    # one commit of AUTOMAT's own, the child of the branch's: only what was found, each file as it must be
    assert git("rev-list", "--parents", "-n", "1", new).split() == [new, head]
    assert git("log", "-1", "--format=%an <%ae>", new) == "%s <%s>" % (merge.BOT_NAME, merge.BOT_MAIL)
    assert merge.REPAIR.match(git("log", "-1", "--format=%B", new))
    assert set(git("diff", "--name-only", head, new).split()) == stale | taken
    lock = git("show", "%s:ike-adblock/Cargo.lock" % new) + "\n"
    assert all(git("show", "%s:%s" % (new, n)) + "\n" == text for n, text in licences(lock).items())
    assert all(git("rev-parse", "%s:%s" % (new, n)) == git("rev-parse", "%s:%s" % (main, n)) for n in taken)
    # nothing left to repair, and nothing of the work tree or the index touched
    assert repair.check(new, tmp_path / "again", repo, write=written) == []
    assert repair.apply(new, tmp_path / "again", repo) == "" and git("status", "--porcelain") == ""


JOB, FILE = "candidate (x)", "tools/build.sh"
FAILED = "# Failure to fix\n- Workflow: %s\n- Branch: main\n\n## Job `%s` (failed step: Make)\n"
PROOF = "Proof: the failed job must pass on this commit: .github/workflows/daily-maintenance.yml, job %s\n"


def fix(n, text, name=FILE, proof=JOB):
    """An AI's fix after a failure of the daily candidate: untested (its proof's job), or judged by its tests."""
    return ('autofix: attempt %d after a failure of "Daily maintenance candidate"\n\n%sAuthor: Groq / m\n'
            % (n, PROOF % proof if proof else ""), {name: text})


UPDATE = ("update: x 1 -> 2 (no AI)", {FILE: "a=1\nb=1\nc=1\n"})
BACK = {
    # 2026-12-20, #550: attempt 10 left a broken line, attempts 9 and 11 other changes; each proof had failed
    "one fix whose proof failed": ([UPDATE, fix(1, "a=1\nb=2\nc=1\n")], JOB, 1),
    "three of them, one on top of the other":
        ([UPDATE, fix(1, "a=9\nb=1\nc=1\n"), fix(2, "a=9\nb=9\nc=1\n"),
          fix(3, "A = 9\n", "ike/a.py")], JOB, 3),
    "only those above a fix its tests judged":
        ([UPDATE, fix(1, "a=9\nb=1\nc=1\n"), fix(2, "A = 9\n", "ike/a.py", proof=""),
          fix(3, "a=9\nb=1\nc=9\n")], JOB, 1),
    "only those above a fix that waited for another job":
        ([UPDATE, fix(1, "A = 9\n", "ike/a.py", proof="candidate (y)"), fix(2, "a=1\nb=1\nc=9\n")],
         JOB, 1),
    "the failure is another job's": ([UPDATE, fix(1, "a=1\nb=2\nc=1\n")], "candidate (y)", 0),
    "the newest fix was judged by its tests":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "A = 9\n", "ike/a.py", proof="")], JOB, 0),
    "a commit of the update on top": ([fix(1, "A = 9\n", "ike/a.py"), UPDATE], JOB, 0),
    "the second fix had undone the first: nothing would change":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "a=1\nb=1\nc=1\n")], JOB, 0),
    "no fix at all": ([UPDATE], JOB, 0),
}


@pytest.mark.parametrize("commits, job, out", BACK.values(), ids=list(BACK))
def test_a_fix_whose_own_proof_failed_is_taken_back_before_any_ai_is_asked(world, tmp_path, commits, job, out):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 67): every fix whose proof failed stayed on the branch and the
    next was built on it; after eleven attempts the build script held four leftovers, one of them a broken line
    that had become the error, and two answers that removed it were refused as going back to an earlier commit.
    The job that had to pass on a fix is the failure the round repairs: the fix comes out, alone in a commit of
    AUTOMAT's own that the judge computes again, and the next round reads the code as it was."""
    repo, git, branch, main = world
    head = branch(*commits)
    (tmp_path / "failure.md").write_text(FAILED % ("Daily maintenance candidate", job))
    shas = git("rev-list", "%s..%s" % (main, head)).split()
    fixes = [s for s in shas if git("log", "-1", "--format=%s", s).startswith("autofix: ")][:out]
    lines = repair.check(head, tmp_path / "found", repo, write=written, failure=tmp_path / "failure.md")
    new = repair.apply(head, tmp_path / "found", repo)
    if not out:
        assert lines == [] and new == "" and "fixes" not in json.loads((tmp_path / "found" / repair.FOUND).read_text())
        return
    assert [line.split(": ")[0] for line in lines] == [s[:12] for s in fixes]
    assert git("rev-list", "--parents", "-n", "1", new).split() == [new, head]
    message = git("log", "-1", "--format=%B", new)
    assert merge.REPAIR.match(message) and merge.TAKEN.findall(message) == fixes
    # exactly what those fixes changed, as it was under them: the update and the fixes below stay
    under = git("rev-parse", fixes[-1] + "^")
    assert git("rev-parse", new + "^{tree}") == git("rev-parse", under + "^{tree}")
    # the judge computes it again from git, and reads nothing else in such a commit
    assert merge.taken_problem(new, repo) == ""
    theirs, files = as_github(git, main, new)
    assert set(theirs[-1]["files"]) <= {FILE, "ike/a.py"} and theirs[-1]["files"]      # no licence file, no test
    assert merge.repair_problem(theirs, files).startswith("a repair that is not the fixes it names undone: not checked")
    theirs[-1]["taken"] = merge.taken_problem(new, repo)
    assert merge.repair_problem(theirs, files) == ""
    # the round after: the proof fails again on the code as it was, and nothing is taken back twice
    assert repair.check(new, tmp_path / "again", repo, write=written, failure=tmp_path / "failure.md") == []
    assert repair.apply(new, tmp_path / "again", repo) == "" and git("status", "--porcelain") == ""
    # a fix that fails after it comes out alone: what was taken back is never named twice
    later = branch(fix(9, "A = 7\n", "ike/a.py"), start=new)
    assert len(repair.check(later, tmp_path / "later", repo, write=written, failure=tmp_path / "failure.md")) == 1
    again = git("log", "-1", "--format=%B", repair.apply(later, tmp_path / "later", repo))
    assert merge.TAKEN.findall(again) == [later]


def test_a_commit_that_only_says_it_takes_fixes_back_is_refused(world, tmp_path):
    """The judge's side: such a commit is the named AI fixes undone on its one parent, computed again, or the pull
    request is not merged. What came after a fix stays (main merged in meanwhile); without a failure given, or
    with one of Tests, nothing comes out."""
    repo, git, branch, main = world
    name = "automation/update/x"
    first = branch(UPDATE, fix(1, "a=1\nb=2\nc=1\n"))
    moved = branch(("main goes on", {"ike/b.py": "B = 2\n"}))
    git("update-ref", "refs/remotes/origin/main", moved)
    head, why = merge.make_refresh(name, first, moved, repo)
    (tmp_path / "failure.md").write_text(FAILED % ("Daily maintenance candidate", JOB))
    assert why == "" and repair.check(head, tmp_path / "found", repo, write=written, failure=tmp_path / "failure.md")
    new = repair.apply(head, tmp_path / "found", repo)
    assert merge.taken_problem(new, repo) == ""
    assert git("show", new + ":tools/build.sh") == "a=1\nb=1\nc=1" and git("show", new + ":ike/b.py") == "B = 2"
    for failure in (None, tmp_path / "none.md", tmp_path / "tests.md"):
        (tmp_path / "tests.md").write_text("- Workflow: Tests\n- Run attempt: 1\n\nFAILED tests/test_here.py::test_a\n")
        assert repair.check(head, tmp_path / "other", repo, write=written, failure=failure) == []

    # apply trusts check's list only for the very tree it read, and only for fixes that still wait for a proof
    told = json.loads((tmp_path / "found" / repair.FOUND).read_text())
    other = branch(fix(2, "A = 9\n", "ike/a.py"), start=head)
    assert repair.apply(other, tmp_path / "found", repo) == ""
    (tmp_path / "found" / repair.FOUND).write_text(json.dumps(dict(told, fixes=[moved])))
    assert repair.apply(head, tmp_path / "found", repo) == ""

    def said(tree, taken, parents=(head,)):
        message = "repair: 1 fix(es) whose own proof failed taken back (tools/automat-repair.py, no AI)\n\n%s" % "".join(
            "Taken back: %s\n" % sha for sha in taken)
        return git("commit-tree", git("rev-parse", tree + "^{tree}"), *[x for p in parents for x in ("-p", p)],
                   "-m", message)
    more = branch(("more", {"ike/a.py": "A = 'theirs'\n"}), start=new)
    for commit, wrong in ((said(more, [first]), "its tree is not the named fixes undone"),
                          (said(head, [first]), "its tree is not the named fixes undone"),
                          (said(new, [git("rev-parse", first + "^")]), "is no AI fix of this branch"),
                          (said(new, [first], (head, moved)), "not one parent"),
                          (said(new, ["0" * 40]), "not checked: ")):
        assert wrong in merge.taken_problem(commit, repo), wrong
    # undone in another order than they come out: the first that does not come out cleanly ends them
    a, b = fix(1, "a=1\nb=2\nc=1\n"), fix(2, "a=1\nb=3\nc=1\n")
    top = branch(UPDATE, a, b, start=moved)
    older = git("rev-parse", top + "^")
    assert merge.without_fixes(top, [older, top], repo) == (git("rev-parse", top + "^{tree}"), [])
    assert "its tree is not" in merge.taken_problem(said(top, [older, top], (top,)), repo)     # names what stayed
    assert merge.without_fixes(top, [top, older], repo) == (git("rev-parse", older + "^^{tree}"), [top, older])


def test_the_scenario_of_the_yanked_crate_is_merged_with_no_ai_request(world, tmp_path):
    """#553 from end to end: before the repair the verified merge waits for an AI reviewer (and the tests fail, so
    every AI would be asked to fix it); after it, with the same checks green, it merges with no review asked: an
    AI commit none of whose files is left differing from main has nothing for a reviewer to read. The round that
    finds the repair asks no provider (the workflow's own conditions)."""
    repo, git, branch, main = world
    name, commits, _stale, _taken = CASES["the update without its licences, and an AI's test that runs their writer"]
    head = branch(*commits)

    def verdict(sha):
        return merge.judge(REPO, pr(name), *as_github(git, main, sha), FULL_CHECKS, review=None, evidence=VERIFIED)
    assert verdict(head) == ("wait", merge.NO_REVIEW)
    assert repair.check(head, tmp_path / "found", repo, write=written)
    new = repair.apply(head, tmp_path / "found", repo)
    assert verdict(new) == ("merge", "")
    # the same after main moved and the branch was refreshed: the repair of the refreshed tree is pushed with it
    moved = branch(("main goes on", {"ike/a.py": "A = 2\n"}))
    git("update-ref", "refs/remotes/origin/main", moved)
    refresh, why = merge.make_refresh(name, head, moved, repo)
    assert why == "" and repair.check(refresh, tmp_path / "later", repo, write=written)
    after = repair.apply(refresh, tmp_path / "later", repo)
    assert git("rev-list", "--parents", "-n", "1", after).split() == [after, refresh]
    assert set(git("diff", "--name-only", moved, after).split()) == {DOC, CRATES, "ike-adblock/Cargo.lock"}
    # the workflow: the finding stops every job that asks, and the commit is built where no AI answered
    text = WORKFLOW.read_text()
    jobs = dict(re.findall(r"^  ([a-z]+):\n(.*?)(?=^  [a-z]+:\n|\Z)", text.split("\njobs:\n", 1)[1], re.S | re.M))
    step = jobs["prep"].split("      - name: What needs no AI\n", 1)[1].split("      - name: ", 1)[0]
    assert "automat-repair.py check" in step and "repair=yes" in step
    assert '--failure "$RUNNER_TEMP/context/failure.md"' in step                # the fix whose proof it is comes out
    assert not re.search(r"TOKEN|secrets\.|github\.token", step)               # cargo reads the branch's files here
    assert jobs["prep"].index("What needs no AI") < jobs["prep"].index("- name: Who is asked")
    who = jobs["prep"].split("      - name: Who is asked\n", 1)[1]
    assert "steps.repair.outputs.repair != 'yes'" in who.split("env:", 1)[0]
    assert "needs.prep.outputs.repair != 'yes'" in jobs["base"].split("runs-on", 1)[0]
    assert all("needs.base.outputs.ready == 'yes'" in jobs[j].split("runs-on", 1)[0] for j in ("ask", "check"))
    assert "automat-repair.py apply" in jobs["decide"] and "after=lambda c: repair.apply(c, sys.argv[4])" in jobs["decide"]
    assert '--repair "$RUNNER_TEMP/context/repair"' in jobs["decide"]           # the false solution leaves the memory


def test_the_refresh_is_pushed_with_what_follows_it(world, tmp_path, monkeypatch):
    """refresh_branch(after=): the refresh is checked as ever, and the commit `after` makes of it is what the
    branch gets; with nothing to add ("") the refresh itself."""
    repo, git, branch, main = world
    head = branch((SECURITY, LOCK2))
    git("update-ref", "refs/heads/" + SEC_BRANCH, head)
    moved = branch(("main goes on", {"ike/a.py": "A = 2\n"}))
    git("update-ref", "refs/remotes/origin/main", moved)
    pushed = []
    real = merge._git
    monkeypatch.setattr(merge, "fetch_commit", lambda sha, cwd: True)
    monkeypatch.setattr(merge, "gh", lambda *a: "")
    monkeypatch.setattr(merge, "_git", lambda cwd, *a, **kw: pushed.append(a[-1]) if "push" in a else real(cwd, *a, **kw))
    repair.check(merge.make_refresh(SEC_BRANCH, head, moved, repo)[0], tmp_path / "found", repo, write=written)
    commit, why = merge.refresh_branch(REPO, SEC_BRANCH, head, cwd=repo, after=lambda c: repair.apply(c, tmp_path / "found", repo))
    assert why == "" and pushed == ["%s:refs/heads/%s" % (commit, SEC_BRANCH)]
    assert merge.REPAIR.match(git("log", "-1", "--format=%B", commit))
    assert merge.refresh_problem(git("rev-parse", commit + "^"), SEC_BRANCH, repo) == ""
    plain, why = merge.refresh_branch(REPO, SEC_BRANCH, head, cwd=repo, after=lambda c: "")
    assert why == "" and merge.is_refresh(git("log", "-1", "--format=%s", plain))


def test_only_the_licence_files_of_the_very_tree_are_taken(world, tmp_path):
    """apply trusts what check wrote only as far as it must: files of another tree, a path that is no licence file
    and a writer that failed leave the licences alone (the tests it takes back are found again by apply itself)."""
    repo, git, branch, main = world
    head = branch((SECURITY, LOCK2))
    found = tmp_path / "found"
    assert repair.check(head, found, repo, write=lambda tree: False) == []      # cargo did not answer: the AIs' turn
    repair.check(head, found, repo, write=written)
    told = json.loads((found / repair.FOUND).read_text())
    (found / "files" / "ike").mkdir()
    (found / "files" / "ike" / "a.py").write_text("A = 'theirs'\n")
    (found / repair.FOUND).write_text(json.dumps(dict(told, licences=told["licences"] + ["ike/a.py", "licenses/../x"])))
    new = repair.apply(head, found, repo)
    assert set(git("diff", "--name-only", head, new).split()) == {DOC, CRATES}
    other = branch((SECURITY, dict(LOCK2, **{"ike/a.py": "A = 3\n"})))
    assert repair.apply(other, found, repo) == ""                               # read on another tree: not taken
    assert repair.apply(head, tmp_path / "none", repo) == ""                    # nothing found, nothing written


def test_a_test_taken_back_ends_the_record_of_the_fix_that_changed_it(world, tmp_path):
    """The memory: the AI's fix was "published" as a solution; the round that takes its test back closes that
    record as refused by the rule, with the rule's own words, so it is never offered as what solved the error."""
    fix, memory = load("automat-fix"), load("automat-memory")
    repo, git, branch, main = world
    name, commits, _stale, _taken = CASES["the update without its licences, and an AI's test that runs their writer"]
    repair.check(branch(*commits), tmp_path / "found", repo, write=written)
    why = fix.taken_back(tmp_path / "found")
    assert "starts a program or writes a file" in why
    assert fix.taken_back(tmp_path / "none") == "" and fix.taken_back(None) == ""
    data = {"attempts": {}, "solved": {}}
    memory.note(data, name, "sig1", "published", provider="Cloudflare", model="m", files=[TEST], proof="solved")
    memory.note(data, name, "sig1", "merge-refused", detail=why)
    (record,) = [r for rows in data["attempts"].values() for r in rows]
    assert record["outcome"] == "merge-refused" and "starts a program" in record["detail"]
