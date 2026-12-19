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
