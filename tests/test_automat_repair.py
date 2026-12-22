"""What AUTOMAT repairs by itself, with no AI, before any AI is asked (tools/automat-repair.py; the owner,
2026-12-19, JAMS.md 37): licence files out of step with the engine's crates are written again by their own tool,
a test an AI adapted in a way the rules refuse goes back to main's, and an AI's fix whose own proof failed comes
out again (JAMS.md 67). Real git repositories; only cargo is replaced (the writer of the licence files, here a
function of Cargo.lock as the real one is) and GitHub's runs (what a fix's own proof showed)."""

import importlib.util
import inspect
import json
import re
import subprocess
from pathlib import Path

import pytest
from test_merge_and_mail import FULL_CHECKS, REPO, VERIFIED, approved, merge, pr

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "automat-fix.yml"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


repair, rv, notice = load("automat-repair"), load("ai-review"), load("release-notice")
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
    assert git("log", "-1", "--format=%an <%ae>", new) == "%s <%s>" % (merge.BOT, merge.BOT_MAIL)
    assert merge.REPAIR.match(git("log", "-1", "--format=%B", new))
    assert set(git("diff", "--name-only", head, new).split()) == stale | taken
    lock = git("show", "%s:ike-adblock/Cargo.lock" % new) + "\n"
    assert all(git("show", "%s:%s" % (new, n)) + "\n" == text for n, text in licences(lock).items())
    assert all(git("rev-parse", "%s:%s" % (new, n)) == git("rev-parse", "%s:%s" % (main, n)) for n in taken)
    # nothing left to repair, and nothing of the work tree or the index touched
    assert repair.check(new, tmp_path / "again", repo, write=written) == []
    assert repair.apply(new, tmp_path / "again", repo) == "" and git("status", "--porcelain") == ""


FILE, TOOL = "ike/build.py", "tools/build.sh"
FOUND, memory = load("automat-rules").OWN_FOUND, load("automat-memory")
LINK, PACK = "collect2: error: ld returned 1 exit status", "auditwheel: error: cannot repair"
SYNTAX, CMAKE = "tools/build.sh: line 3: syntax error: unexpected end of file", "CMake Error at CMakeLists.txt:7 (x):"
WRAP = "##[error]Process completed with exit code 1."         # it only says a command failed: no error's mark
REFUSED = "/usr/local/bin/ninja: invalid option -- 'W'"       # the builder refused its command line


PROOF = "Proof: the failed job must pass on this commit: .github/workflows/daily-maintenance.yml, job candidate (x)\n"


def fix(n, text, name=FILE, proof="failed", author="Groq / m", asked="", shows=()):
    """An AI's fix after a failure of the daily candidate, and what GitHub shows of its own proof on its own
    commit ("failed", "passed", "" while nothing says); proof None: its tests judged it, no job had to pass.
    asked: the errors of the failure it answered; shows: the error lines of its own failed proof's log."""
    lines = "" if proof is None else PROOF + "Shown: %s\n" % proof
    lines += memory.answered("\n".join(asked)) + "\n" if asked else ""
    lines += "Log: %s\n" % json.dumps(list(shows)) if shows else ""
    lines += FOUND + "\n" if name.startswith("tools/") else ""     # the workflow's line for one of AUTOMAT's tools
    return ('autofix: attempt %d after a failure of "Daily maintenance candidate"\n\n%sChain: AUTOMAT\'s simple '
            "chain (round 1)\nAuthor: %s\n" % (n, lines, author), {name: text})


def proved(sha, message):
    """The stand-in for GitHub's runs: what the fix's own commit says its proof showed."""
    return dict(re.findall(r"^(Shown): (\w*)$", message, re.M)).get("Shown", "")


def shown(sha, message):
    """The stand-in for the failed proof's log: the lines the fix's own commit says it shows."""
    return "\n".join(json.loads(dict(re.findall(r"^(Log): (.*)$", message, re.M)).get("Log", "[]")))


UPDATE = ("update: x 1 -> 2 (no AI)", {FILE: "a=1\nb=1\nc=1\n"})
BACK = {
    # 2026-12-20, #550: attempt 10 left a broken line, attempts 9 and 11 other changes; each proof had failed
    "one fix whose proof failed": ([UPDATE, fix(1, "a=1\nb=2\nc=1\n")], 1),
    "three of them, one on top of the other":
        ([UPDATE, fix(1, "a=9\nb=1\nc=1\n"), fix(2, "a=9\nb=9\nc=1\n"), fix(3, "A = 9\n", "ike/a.py")], 3),
    "only those above a fix its tests judged":
        ([UPDATE, fix(1, "a=9\nb=1\nc=1\n"), fix(2, "A = 9\n", "ike/a.py", proof=None), fix(3, "a=9\nb=1\nc=9\n")], 1),
    # its proof passed: the same job failing later (main broke it, a download failed) is not its own failure
    "only those above a fix whose own proof passed":
        ([UPDATE, fix(1, "A = 9\n", "ike/a.py", proof="passed"), fix(2, "a=1\nb=1\nc=9\n")], 1),
    "the newest fix's own proof passed": ([UPDATE, fix(1, "a=1\nb=2\nc=1\n", proof="passed")], 0),
    "nothing says the newest fix's proof failed (not ended, cut short, not read)":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "A = 9\n", "ike/a.py", proof="")], 0),
    "the newest fix was judged by its tests":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "A = 9\n", "ike/a.py", proof=None)], 0),
    "a commit of the update on top": ([fix(1, "A = 9\n", "ike/a.py"), UPDATE], 0),
    "the second fix had undone the first: nothing would change":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "a=1\nb=1\nc=1\n")], 0),
    "no fix at all": ([UPDATE], 0),
    # a fix of what GitHub runs (rule 10's workflow, a reserved part's proposal) is never moved by a commit no
    # reviewer read, which the job's own token could not even push: the walk ends there, as at a fix that passed
    "only those above a fix of a workflow":
        ([UPDATE, fix(1, "a=9\nb=1\nc=1\n"),
          (fix(2, "")[0], {".github/workflows/x.yml": "on: push\n", FILE: "a=9\nb=9\nc=1\n"}),
          fix(3, "A = 9\n", "ike/a.py")], 1),
    "the newest fix changed a reserved part's proposal":
        ([UPDATE, fix(1, "a=1\nb=2\nc=1\n"), fix(2, "x\n", ".automat/reserved/x/tools/x.py")], 0),
}


@pytest.mark.parametrize("commits, out", BACK.values(), ids=list(BACK))
def test_a_fix_whose_own_proof_failed_is_taken_back_before_any_ai_is_asked(world, tmp_path, capsys, commits, out):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 67): every fix whose proof failed stayed on the branch and the
    next was built on it; after thirteen attempts the build script held their leftovers, one of them a broken
    line that had become the error, and two answers that removed it were refused as going back to an earlier
    commit. A fix whose own proof failed on its own commit comes out, alone in a commit of AUTOMAT's own that the
    judge computes again, and the next round reads the code as it was. Never a fix whose proof did not fail."""
    repo, git, branch, main = world
    head = branch(*commits)
    shas = git("rev-list", "%s..%s" % (main, head)).split()
    fixes = [s for s in shas if git("log", "-1", "--format=%s", s).startswith("autofix: ")][:out]
    every = [s for s in reversed(shas) if git("log", "-1", "--format=%s", s).startswith("autofix: ")]
    lines = repair.back(head, tmp_path / "found", proved, repo)
    new = repair.apply(head, tmp_path / "found", repo)
    assert capsys.readouterr().err == ""                    # every failed fix that comes out: nothing to say
    if not out:
        assert lines == [] and new == "" and not (tmp_path / "found").exists() and repair.kept(head, repo) == every
        return
    # the daily maintenance makes a candidate again with the fixes still there: never one taken back
    assert repair.kept(head, repo) == every and repair.kept(new, repo) == [s for s in every if s not in fixes]
    assert [line.split(": ")[0] for line in lines] == [s[:12] for s in fixes]
    over = branch(("repair: the licence files written again (tools/automat-repair.py, no AI)", {DOC: "again\n"}), start=head)
    assert repair.back(over, tmp_path / "over", proved, repo) == lines              # under a repair of another kind too
    assert git("rev-list", "--parents", "-n", "1", new).split() == [new, head]
    assert git("log", "-1", "--format=%an <%ae>", new) == "%s <%s>" % (merge.BOT, merge.BOT_MAIL)
    message = git("log", "-1", "--format=%B", new)
    assert merge.REPAIR.match(message) and merge.TAKEN.findall(message) == fixes
    # exactly what those fixes changed, as it was under them: the update and the fixes below stay
    under = git("rev-parse", fixes[-1] + "^")
    assert git("rev-parse", new + "^{tree}") == git("rev-parse", under + "^{tree}")
    # the judge computes it again from git, and reads nothing else in such a commit
    theirs, files = as_github(git, main, new)
    assert set(theirs[-1]["files"]) <= {FILE, "ike/a.py"} and theirs[-1]["files"]      # no licence file, no test
    assert merge.repair_problem(theirs, files).startswith("a repair that is not the fixes it names undone: not checked")
    theirs[-1]["taken"] = merge.taken_problem(new, repo)
    assert theirs[-1]["taken"] == "" and merge.repair_problem(theirs, files) == ""
    # the round after: nothing is taken back twice, and the fix under a partial take-back still stays
    assert repair.back(new, tmp_path / "again", proved, repo) == [] and merge.taken_fixes(new, repo) == set(fixes)
    assert repair.apply(new, tmp_path / "again", repo) == "" and git("status", "--porcelain") == ""
    # a fix that fails after it comes out alone: what was taken back is never named twice
    later = branch(fix(9, "A = 7\n", "ike/a.py"), start=new)
    assert len(repair.back(later, tmp_path / "later", proved, repo)) == 1
    again = git("log", "-1", "--format=%B", repair.apply(later, tmp_path / "later", repo))
    assert merge.TAKEN.findall(again) == [later]


A, B, C = "a=9\nb=1\nc=1\n", "a=9\nb=9\nc=1\n", "a=9\nb=9\nc=9\n"
TAG = "plat=manylinux_2_43\n"                                 # a tag the packager does not know, and its refusal
TAGGED = "a=1\nb=1\nc=1\n" + TAG
CHOICE = "auditwheel repair: error: argument --plat: invalid choice: 'manylinux_2_43' (choose from 'manylinux_2_41')"
PAST = {
    # PR #550: the fix repaired the link, the build then stopped at the packaging
    "it got past the error it answered": ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK, WRAP])], 0, 1),
    "the error it answered still stands": ([UPDATE, fix(1, A, asked=[LINK], shows=[LINK, WRAP])], 1, None),
    "the error still stands beside a new one": ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK, LINK])], 1, None),
    "one of the two errors it answered still stands": ([UPDATE, fix(1, A, asked=[LINK, CMAKE], shows=[CMAKE, PACK])], 1, None),
    "neither of the two does": ([UPDATE, fix(1, A, asked=[LINK, CMAKE], shows=[PACK])], 0, 1),
    "the next fix left its own error standing: it alone comes out":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK]), fix(2, B, asked=[PACK], shows=[PACK, WRAP])], 1, 1),
    "each got past its own: both stay":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK]), fix(2, B, asked=[PACK], shows=[SYNTAX])], 0, 2),
    # the first fix had only hidden the link by failing sooner, or the second brought it back: the branch goes
    # back to where the link was asked, and nothing is left that a later answer would have to undo
    "the error a fix under it answered shows again: both come out":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[SYNTAX]), fix(2, B, asked=[SYNTAX], shows=[LINK, WRAP])], 2, None),
    "down to the fix that answered it, the one between too, never the one under":
        ([UPDATE, fix(1, A, asked=[CMAKE], shows=[LINK]), fix(2, B, asked=[LINK], shows=[SYNTAX]),
          fix(3, C, asked=[SYNTAX], shows=[PACK]), fix(4, "A = 9\n", "ike/a.py", asked=[PACK], shows=[LINK])], 3, 1),
    # PR #550, attempts 26, 35 and 36: 26 got the link through, 35 the packaging; 36 took 26's line away and the
    # link's error was back. 36 alone brought it back: it alone comes out, 26 and 35 stay as 35's proof left them
    # (docs/automat/JAMS.md 92)
    "the newest took away the line of the fix that answered the error: it alone comes out":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK]), fix(2, "A = 9\n", "ike/a.py", asked=[PACK], shows=[SYNTAX]),
          fix(3, "a=1\nb=1\nc=1\n", asked=[SYNTAX], shows=[LINK, WRAP])], 1, 2),
    "it changed that line, leaving the error it answered: it alone comes out":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK]), fix(2, "a=7\nb=1\nc=1\n", asked=[PACK], shows=[LINK])], 1, 1),
    "another line of the same file is no rewrite: down to the fix that answered it":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK]), fix(2, B, asked=[PACK], shows=[LINK])], 2, None),
    "a fix that does not say what it answered comes out as any":
        ([UPDATE, fix(1, A, shows=[PACK, WRAP])], 1, None),
    "a failure whose log cannot be read tells nothing": ([UPDATE, fix(1, A, asked=[LINK])], 1, None),
    # PR #550, attempt 23: a wrong option, the builder printed its usage and stopped before the link
    "it broke the build sooner, and the log only says a command failed": ([UPDATE, fix(1, A, asked=[LINK], shows=[WRAP])], 1, None),
    # attempts 23 and 25: the builder said which option it refused. A command refused as it was called did no
    # work: never a step forward, whatever else the log shows (docs/automat/JAMS.md 70)
    "the log shows a refused command": ([UPDATE, fix(1, A, asked=[LINK], shows=[REFUSED, WRAP])], 1, None),
    "a refused command beside a new error": ([UPDATE, fix(1, A, asked=[LINK], shows=[PACK, REFUSED])], 1, None),
    "a refused command it answered, and another error than the one it answered":
        ([UPDATE, fix(1, A, asked=[REFUSED, LINK], shows=[REFUSED, PACK])], 1, None),
    "a refused command is an error to answer as any: past it, the fix stays":
        ([UPDATE, fix(1, A, asked=[REFUSED], shows=[PACK, WRAP])], 0, 1),
    "no effect under a fix that got past: the walk ends at that one":
        ([UPDATE, fix(1, A, asked=[LINK], shows=[LINK]), fix(2, B, asked=[LINK], shows=[PACK])], 0, 2),
    # 2026-12-22, #550, attempts 42 and 43 (docs/automat/JAMS.md 101): 42 wrote a tag the packager does not know
    # and its own proof never ended; 43 repaired the link above it, the build went on to the packager, which
    # refused the tag, and 43 came out as "no step forward" while 42 stayed. A command that refuses what a fix
    # under it wrote is that fix's doing
    "a command refuses what the fix under it wrote: the fix that got past its own error stays":
        ([UPDATE, fix(1, TAGGED, proof="", asked=[PACK]), fix(2, "a=9\nb=1\nc=1\n" + TAG, asked=[LINK],
                                                              shows=[CHOICE, WRAP])], 0, 2),
    "that fix's own proof had failed further on too: both stay":
        ([UPDATE, fix(1, TAGGED, asked=[CMAKE], shows=[LINK]), fix(2, "a=9\nb=1\nc=1\n" + TAG, asked=[LINK],
                                                                 shows=[PACK, CHOICE])], 0, 2),
    "the error it answered stands beside that refusal: it comes out":
        ([UPDATE, fix(1, TAGGED, proof="", asked=[PACK]), fix(2, "a=9\nb=1\nc=1\n" + TAG, asked=[LINK],
                                                              shows=[LINK, CHOICE])], 1, None),
    "the fix itself wrote what the command refuses: it comes out":
        ([UPDATE, fix(1, TAGGED, asked=[PACK], shows=[CHOICE, WRAP])], 1, None),
    "it changed the word of the fix under it to the one refused, the old one among the choices: it comes out":
        ([UPDATE, fix(1, "a=1\nb=1\nc=1\nplat=manylinux_2_41\n", proof="", asked=[PACK]),
          fix(2, TAGGED, asked=[PACK], shows=[CHOICE])], 1, None),
    "the fix under it wrote the program's name and the argument's, not what is refused: it comes out":
        ([UPDATE, fix(1, "a=1\nb=1\nc=1\nauditwheel repair --plat x\n", proof="", asked=[PACK]),
          fix(2, "a=9\nb=1\nc=1\nauditwheel repair --plat x\n", asked=[LINK], shows=[CHOICE])], 1, None),
    "a word that only begins like the one the fix under it wrote is not that word: it comes out":
        ([UPDATE, fix(1, "a=1\nb=1\nc=1\nplat=manylinux\n", proof="", asked=[PACK]),
          fix(2, "a=9\nb=1\nc=1\nplat=manylinux\n", asked=[LINK], shows=[CHOICE])], 1, None),
    "never a fix whose proof passed, whatever a log says":
        ([UPDATE, fix(1, A, proof="passed", asked=[LINK], shows=[LINK])], 0, None),
    "never down through a fix whose proof passed":
        ([UPDATE, fix(1, A, proof="passed", asked=[LINK]), fix(2, B, asked=[PACK], shows=[LINK])], 1, None),
}


@pytest.mark.parametrize("commits, out, past", PAST.values(), ids=list(PAST))
def test_a_fix_whose_proof_failed_further_on_stays(world, tmp_path, capsys, commits, out, past):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 69): the translator's build has two errors in a row, the link
    and then the packaging. An answer that repaired the link failed its proof at the packaging and was taken back
    as any failed fix (JAMS.md 67), so every round began at the link again and none could ever reach the second
    error. A fix whose failure no longer shows an error the branch's fixes answered stays, and the step's log
    says so; one that shows such an error comes out, with every fix down to the one that had answered it."""
    repo, git, branch, main = world
    head = branch(*commits)
    fixes = [s for s in git("rev-list", "%s..%s" % (main, head)).split()
             if git("log", "-1", "--format=%s", s).startswith("autofix: ")]
    lines = repair.back(head, tmp_path / "found", proved, repo, shown)
    assert [line.split(": ")[0] for line in lines] == [s[:12] for s in fixes[:out]]
    said = capsys.readouterr().err
    stays = git("log", "-1", "--format=%H", fixes[-past]) if past else ""
    assert said.startswith(stays[:12] + " stays: ") if past else said == ""
    # the round's record reads there which fix stays: its record in AUTOMAT's memory is no failure
    assert repair.read(tmp_path / "found").get("past", "") == (stays if not out else "")      # the newest fix alone
    new = repair.apply(head, tmp_path / "found", repo)
    assert bool(new) == bool(out) and (not new or merge.taken_problem(new, repo) == "")
    # the round after reads the same of what is left: nothing more comes out
    assert repair.back(new or head, tmp_path / "again", proved, repo, shown) == []


NAME = "automation/autofix-main"
TOOK = "repair: 1 fix(es) whose own proof failed taken back (tools/automat-repair.py, no AI)"
PROVEN = dict(VERIFIED, runs=dict(VERIFIED["runs"], **{"daily-maintenance.yml": {
    "id": 2, "status": "completed", "conclusion": "success",
    "jobs": {"candidate (x)": {"status": "completed", "conclusion": "success", "steps": {}}}}}))


def verdict(world, sha, ref=NAME, base="origin/main", taken=None, review=None):
    """What the verified merge decides of the branch ref at sha: its commits and files as GitHub gives them, each
    file whole as the judge reads an AI's, and what its own run reads from git (taken: put in its place)."""
    repo, git, _branch, _main = world
    commits, files = as_github(git, base, sha)
    for f in files:
        f["new_source"] = git("show", "%s:%s" % (sha, f["filename"])) + "\n"
        if git("ls-tree", "--name-only", base, "--", f["filename"]):
            f["old_source"] = git("show", "%s:%s" % (base, f["filename"])) + "\n"
        else:
            f["status"] = "added"
    for c in commits:
        if merge.is_refresh(c["commit"]["message"].split("\n", 1)[0]):
            c["refresh"] = merge.refresh_problem(c["sha"], ref, repo)
        if merge.TAKEN.search(c["commit"]["message"]):
            c["taken"] = merge.taken_problem(c["sha"], repo) if taken is None else taken
    return merge.judge(REPO, pr(ref), commits, files, FULL_CHECKS, review=review, evidence=PROVEN)


@pytest.fixture
def refreshed(world):
    """One of AUTOMAT's tools as on #550: an AI's fix of it whose proof failed, and the branch refreshed with a
    main that went on meanwhile, an AI fix of its own the last commit there: (the fix, main's tip, the branch's).
    origin/main is still the main the fix left."""
    repo, git, branch, _main = world
    first = branch(fix(1, "a=1\nb=2\nc=1\n", TOOL), start=branch(("main has the script", {TOOL: "a=1\nb=1\nc=1\n"})))
    git("update-ref", "refs/remotes/origin/main", git("rev-parse", first + "^"))
    theirs = branch(("Merge pull request #1", {"ike/b.py": "B = 2\n"}), fix(7, "A = 2\n", "ike/a.py"),
                    start=git("rev-parse", first + "^"))
    head, why = merge.make_refresh(NAME, first, theirs, repo)
    assert why == ""
    return first, theirs, head


@pytest.fixture
def took(world, refreshed, tmp_path):
    """The same once main is known and the fix taken back: (the fix, main's tip, the branch's, the take-back)."""
    repo, git, _branch, _main = world
    git("update-ref", "refs/remotes/origin/main", refreshed[1])
    assert len(repair.back(refreshed[2], tmp_path / "found", proved, repo)) == 1
    return (*refreshed, repair.apply(refreshed[2], tmp_path / "found", repo))


def test_only_the_branchs_own_failed_fixes_come_out(world, refreshed, tmp_path, monkeypatch, capsys):
    """What back walks and what apply trusts: the branch's own line down to the main it knows, each fix's own
    proof as GitHub's runs show it, and back's list only for the very tree it read. What came after a fix stays
    (main merged in meanwhile); a failed fix that no longer comes out stays too, and the step's log says so."""
    repo, git, branch, _main = world
    first, theirs, head = refreshed
    assert repair.back(head, tmp_path / "stale", proved, repo) == [
        "%s: an AI's fix whose own proof failed, taken back" % first[:12]]            # main's fix is not walked into
    git("update-ref", "refs/remotes/origin/main", theirs)
    assert len(repair.back(head, tmp_path / "found", proved, repo)) == 1 and capsys.readouterr().err == ""
    new = repair.apply(head, tmp_path / "found", repo)
    assert merge.taken_problem(new, repo) == ""
    assert git("show", new + ":" + TOOL) == "a=1\nb=1\nc=1" and git("show", new + ":ike/b.py") == "B = 2"
    # how GitHub's own runs are read: as a trial's proof, on the fix's commit, without waiting
    seen = []
    tools = {"automat-trial": type("T", (), {"result": staticmethod(lambda *a: seen.append(a) or "failed"),
                                             "failure": staticmethod(lambda *a: seen.append(a) or "a log")})}
    monkeypatch.setattr(repair, "_merge", lambda: type("M", (), {"_tool": staticmethod(tools.get)}))
    read = [reads(first, "its message") for reads in repair._proofs(REPO)]
    assert read == ["failed", "a log"] and seen == [(REPO, first, "its message", 0), (REPO, first, "its message")]
    monkeypatch.undo()
    # apply trusts back's list only for the very tree it read, and only for fixes still on the branch's own line
    told = repair.read(tmp_path / "found")
    other = branch(fix(2, "A = 9\n", "ike/a.py"), start=head)
    assert repair.apply(other, tmp_path / "found", repo) == ""
    (tmp_path / "found" / repair.FOUND).write_text(json.dumps(dict(told, fixes=[theirs])))
    assert repair.apply(head, tmp_path / "found", repo) == ""
    assert repair.read(tmp_path / "none") == {} and repair.read(None) == {}
    # two fixes that leave the tree as it was (the second had undone the first): no commit for nothing
    flip = branch(fix(1, "a=1\nb=2\nc=1\n", TOOL), fix(2, "a=1\nb=1\nc=1\n", TOOL), start=theirs)
    (tmp_path / "flip").mkdir()
    (tmp_path / "flip" / repair.FOUND).write_text(json.dumps({
        "tree": git("rev-parse", flip + "^{tree}"), "fixes": [flip, git("rev-parse", flip + "^")]}))
    assert repair.apply(flip, tmp_path / "flip", repo) == ""
    # a later commit changed the lines of a failed fix (on #550: the refresh, where main and the fix both wrote
    # the changelog): it no longer comes out and stays, with the ones under it; never silently
    stuck = branch(fix(1, "a=1\nb=2\nc=1\n", TOOL),
                   ("repair: the licence files written again (tools/automat-repair.py, no AI)", {TOOL: "a=1\nb=3\nc=1\n"}),
                   fix(2, "A = 9\n", "ike/a.py"), start=theirs)
    assert repair.back(stuck, tmp_path / "stuck", proved, repo) == [
        "%s: an AI's fix whose own proof failed, taken back" % stuck[:12]]
    assert "1 fix(es) whose own proof failed stay" in capsys.readouterr().err


def test_a_commit_that_only_says_it_takes_fixes_back_is_refused(world, took, monkeypatch):
    """The judge's side: such a commit is AI fixes of the pull request undone on its one parent, computed again
    from git by the judge's own run, or the pull request is not merged. Only a repair's own commit says what was
    taken back: the same line in any other commit says nothing."""
    repo, git, branch, _main = world
    first, theirs, head, new = took

    def said(tree, taken, parents=(head,), what=TOOK):
        return git("commit-tree", git("rev-parse", tree + "^{tree}"), *[x for p in parents for x in ("-p", p)],
                   "-m", "%s\n\n%s" % (what, "".join("Taken back: %s\n" % sha for sha in taken)))
    more = branch(("more", {"ike/a.py": "A = 'theirs'\n"}), start=new)
    aside = branch(fix(3, "a=1\nb=2\nc=1\n", TOOL), start=git("rev-parse", first + "^"))   # the same change, on a trial
    for commit, wrong in ((said(more, [first]), "its tree is not the named fixes undone"),
                          (said(head, [first]), "its tree is not the named fixes undone"),
                          (said(new, [git("rev-parse", first + "^")]), "is no AI fix of this branch"),
                          (said(new, [aside]), "is no AI fix of this branch"),
                          (said(new, [first], (head, theirs)), "not one parent"),
                          (said(new, ["0" * 40]), "not checked: ")):
        assert wrong in merge.taken_problem(commit, repo), wrong
    # undone in another order than they come out: the first that does not come out cleanly ends them
    top = branch(fix(1, "a=1\nb=2\nc=1\n", TOOL), fix(2, "a=1\nb=3\nc=1\n", TOOL), start=theirs)
    older = git("rev-parse", top + "^")
    assert merge.without_fixes(top, [older, top], repo) == (git("rev-parse", top + "^{tree}"), [])
    assert "its tree is not" in merge.taken_problem(said(top, [older, top], (top,)), repo)     # names what stayed
    assert merge.without_fixes(top, [top, older], repo) == (git("rev-parse", older + "^^{tree}"), [top, older])
    with pytest.raises(RuntimeError, match="git merge-tree"):                   # git's error is no conflict
        merge.without_fixes(top, ["0" * 40], repo)
    # an AI's commit that says it took a fix back, exact as git computes it: it is no repair, and says nothing
    liar = said(new, [first], what='autofix: attempt 2 after a failure of "Tests"')
    assert merge.taken_fixes(new, repo) == {first} and merge.taken_fixes(liar, repo) == set()
    # what the judge's own run reads from git before it decides: computed, never taken on the commit's word, with
    # a refresh under the take-back or none (this repository has no such commit: fetched, it is "not checked")
    asked = []
    for fetched, why in ((False, "the commits could not be fetched"), (True, "not checked: ")):
        monkeypatch.setattr(merge, "fetch_commit", lambda sha, fetched=fetched: asked.append(sha) or fetched)
        commits = as_github(git, theirs, new)[0]
        alone = as_github(git, head, new)[0] + as_github(git, head, liar)[0]
        merge.judged_from_git(commits, NAME, new)
        merge.judged_from_git(alone, NAME, new)
        assert [c.get("taken", "")[:len(why)] for c in commits] == ["", "", why]
        assert [c.get("refresh") is None for c in commits] == [True, False, True]
        assert [c.get("taken", "-")[:len(why)] for c in alone] == [why, "-"]
    assert asked == [new] * 4
    assert "    judged_from_git(commits, ref, sha)\n" in inspect.getsource(merge.judge_commit)
    assert "    has_ai = bool(ai_commits(not_taken_back(commits)))\n" in inspect.getsource(merge.judge_commit)
    # verified, the take-back and the fix it names are left out of what the judge reads; unverified, nothing is
    for told, left in (("", [head]), ("its tree is not the named fixes undone", [first, head, new]), (None, [first, head, new])):
        commits = as_github(git, theirs, new)[0]
        commits[-1].update({} if told is None else {"taken": told})
        assert [c["sha"] for c in merge.without_taken(commits)] == left


def test_after_a_take_back_the_next_fix_is_judged_as_any(world, took, tmp_path):
    """Verified, the take-back is left out like a refresh: the next fix of the same file is an AI's, judged and
    reviewed as the first was (counted, the take-back was a commit that touches the file without being an AI's:
    on #550, one of AUTOMAT's tools, that file was refused for good). Its reviewer is never the author of what is
    left, and a take-back of a fix that is not the pull request's keeps it for a person."""
    repo, git, branch, main = world
    first, theirs, head, new = took
    fixed = branch(fix(2, "a=1\nb=1\nc=2\n", TOOL), start=new)
    assert verdict(world, head) == verdict(world, fixed) == ("wait", merge.NO_REVIEW)
    assert verdict(world, fixed, taken="its tree is not the named fixes undone") == (
        "person", "a repair that is not the fixes it names undone: its tree is not the named fixes undone")
    # a file the fix taken back had made, made again by the next one: an AI's new file, as the first was
    made = branch(fix(1, "N = 1\n", "ike/new.py"), start=theirs)
    assert len(repair.back(made, tmp_path / "made", proved, repo)) == 1
    again = branch(fix(2, "N = 2\n", "ike/new.py"), start=repair.apply(made, tmp_path / "made", repo))
    assert verdict(world, made) == verdict(world, again) == ("wait", merge.NO_REVIEW)
    # a "take-back" of a fix that is main's, exact as git computes it: never this pull request's to take back
    tree = merge.without_fixes(theirs, [theirs], repo)[0]
    fake = git("commit-tree", tree, "-p", theirs, "-m", "%s\n\nTaken back: %s\n" % (TOOK, theirs))
    assert merge.taken_problem(fake, repo) == ""
    assert verdict(world, branch(fix(2, "a=1\nb=1\nc=2\n", TOOL), start=fake)) == (
        "person", "a repair that takes back a fix this pull request does not hold")
    # on an update's branch the judge asks which commits changed a file: the take-back is none of them
    was = branch((SECURITY, dict(LOCK2, **licences("x 2\ny 1\n"))), fix(1, "A = 9\n", "ike/a.py"), start=main)
    assert len(repair.back(was, tmp_path / "update", proved, repo)) == 1
    then = branch(fix(2, "A = 8\n", "ike/a.py"), start=repair.apply(was, tmp_path / "update", repo))
    assert verdict(world, was, SEC_BRANCH, main) == verdict(world, then, SEC_BRANCH, main) == ("wait", merge.NO_REVIEW)
    # a file the update itself wrote, changed by a fix that came out again: the update's alone, as before the fix
    both = branch((SECURITY, dict(LOCK2, **licences("x 2\ny 1\n"))), fix(1, "x 2\ny 1\n\n", "ike-adblock/Cargo.lock"),
                  start=main)
    assert len(repair.back(both, tmp_path / "both", proved, repo)) == 1
    assert verdict(world, both, SEC_BRANCH, main)[0] == "person"
    assert verdict(world, repair.apply(both, tmp_path / "both", repo), SEC_BRANCH, main) == ("merge", "")
    # who reviews what is left: the fix taken back was the last AI commit, another provider's than the fix under
    # it. Counted, its author stood for the change, and the author of all that is left was a reviewer that counts
    kept = branch(fix(1, "N = 1\n", "ike/new.py", proof="passed"), fix(2, "A = 9\n", "ike/a.py", author="Z.AI / glm"),
                  start=theirs)
    assert len(repair.back(kept, tmp_path / "kept", proved, repo)) == 1
    left, judged = repair.apply(kept, tmp_path / "kept", repo), pr()["head"]["sha"]
    assert rv.authors(as_github(git, theirs, kept)[0]) == ("Z.AI", ["Groq", "Z.AI"])
    assert rv.authors(as_github(git, theirs, left)[0]) == ("Groq", ["Groq"])
    assert verdict(world, left, review=approved(judged, "Groq")) == ("merge", "")
    assert verdict(world, left, review=approved(judged, "Z.AI", ("Groq", "OpenRouter"))) == (
        "person", "the AI review of this commit does not count: a reviewer is the provider that wrote the fix, or "
        "the author is not recorded")


def test_a_fix_taken_back_is_no_ai_change_for_the_review_or_the_notice(world, tmp_path):
    """Who reads a pull request's commits as GitHub gives them (tools/automerge.py not_taken_back): the review's
    request is of the fix that is left (its author and model, its files), and the signing notice shows no AI's
    change where the only fix came out again."""
    repo, git, branch, main = world

    def github(sha):
        commits, files = as_github(git, main, sha)

        def api(path, raw=False):
            if "/pulls?" in path:
                return [{"number": 7, "head": {"sha": sha, "ref": SEC_BRANCH, "repo": {"full_name": REPO}}}]
            if path.endswith("/pulls/7"):
                return {"head": {"sha": sha}, "title": "an update"}
            if path.endswith("/pulls/7/commits?per_page=100"):
                return [dict(c) for c in commits]
            if path.endswith("/pulls/7/files?per_page=100"):
                return files
            if "/commits/" in path and "check-runs" not in path:
                return {"files": [{"filename": n} for c in commits if c["sha"] == path.rsplit("/", 1)[1]
                                  for n in c["files"]]}
            return {}
        return api
    update = (SECURITY, dict(LOCK2, **licences("x 2\ny 1\n")))
    kept = branch(update, fix(1, "N = 1\n", "ike/new.py", proof="passed"), fix(2, "A = 9\n", "ike/a.py", author="Z.AI / glm"))
    assert len(repair.back(kept, tmp_path / "kept", proved, repo)) == 1
    left = repair.apply(kept, tmp_path / "kept", repo)
    request = rv.prepare(REPO, left, tmp_path / "review", api=github(left), diff=lambda sha, files: "DIFF")
    assert [request[key] for key in ("author", "author_model", "authors", "files")] == ["Groq", "m", ["Groq"], ["ike/new.py"]]
    tools = (load("fix-guard"), rv, merge)
    change = notice.change_of(REPO, 7, github(left), tools)
    assert (change["ai"], change["author"]) == (True, "Groq")
    only = branch(update, fix(1, "A = 9\n", "ike/a.py"))
    assert len(repair.back(only, tmp_path / "only", proved, repo)) == 1
    change = notice.change_of(REPO, 7, github(repair.apply(only, tmp_path / "only", repo)), tools)
    assert (change["ai"], change["author"], change["reviews"]) == (False, "", None)


def test_the_scenario_of_the_yanked_crate_is_merged_with_no_ai_request(world, tmp_path):
    """#553 from end to end: before the repair the verified merge waits for an AI reviewer (and the tests fail, so
    every AI would be asked to fix it); after it, with the same checks green, it merges with no review asked: an
    AI commit none of whose files is left differing from main has nothing for a reviewer to read. The round that
    finds the repair asks no provider (the workflow's own conditions)."""
    repo, git, branch, main = world
    name, commits, _stale, _taken = CASES["the update without its licences, and an AI's test that runs their writer"]
    head = branch(*commits)

    assert verdict(world, head, name, main) == ("wait", merge.NO_REVIEW)
    assert repair.check(head, tmp_path / "found", repo, write=written)
    new = repair.apply(head, tmp_path / "found", repo)
    assert verdict(world, new, name, main) == ("merge", "")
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
    # the fixes whose own proof failed: read after the trial (a second answer that passed takes the fix's place
    # by itself), on the branch as it is, and never when the step above found its own repair
    back = jobs["prep"].split("      - name: The fixes whose own proof failed\n", 1)[1].split("      - name: ", 1)[0]
    assert 'automat-repair.py back --repo "$GITHUB_REPOSITORY" --checkout "$CHECKOUT"' in back and "repair=yes" in back
    assert all(said in back.split("env:", 1)[0] for said in (
        "steps.behind.outputs.behind != 'yes'", "steps.moved.outputs.moved != 'yes'",
        "steps.repair.outputs.repair != 'yes'", "steps.trial.outputs.trial != 'passed'"))
    assert jobs["prep"].index("tools/automat-trial.py read") < jobs["prep"].index("automat-repair.py back") \
        < jobs["prep"].index("- name: Who is asked")
    assert "repair: ${{ steps.repair.outputs.repair || steps.back.outputs.repair }}" in jobs["prep"]
    assert all("steps.back.outputs.repair != 'yes'" in jobs["prep"].split("      - name: %s\n" % asks, 1)[1]
               .split("env:", 1)[0] for asks in ("Who is asked", "The tests GitHub's machines broke"))
    assert not re.search(r"TOKEN|secrets\.|github\.token", step)               # cargo reads the branch's files here
    assert jobs["prep"].index("What needs no AI") < jobs["prep"].index("- name: Who is asked")
    who = jobs["prep"].split("      - name: Who is asked\n", 1)[1]
    assert "steps.repair.outputs.repair != 'yes'" in who.split("env:", 1)[0]
    assert "needs.prep.outputs.repair != 'yes'" in jobs["base"].split("runs-on", 1)[0]
    assert all("needs.base.outputs.ready == 'yes'" in jobs[j].split("runs-on", 1)[0] for j in ("ask", "check"))
    assert "automat-repair.py apply" in jobs["decide"] and "after=lambda c: repair.apply(c, sys.argv[4])" in jobs["decide"]
    assert '--repair "$RUNNER_TEMP/context/repair"' in jobs["decide"]           # the false solution leaves the memory
    # each fix's commit says the errors of the failure it answers, written by the workflow from the plan's
    # text and never by an AI: the round after its failed proof reads there whether that error still stands
    # (a trial's answer: of the failure the round before answered, which its commit carries)
    assert ('          if [ "$TRIAL" = passed ]; then\n'
            '            answered=$(python3 -I "$t/automat-trial.py" answered --out "$RUNNER_TEMP/context/trial" || true)\n'
            "          else\n"
            '            answered=$(python3 -I "$t/automat-memory.py" answered --failure "$RUNNER_TEMP/context/failure.md" '
            "|| true)\n"
            "          fi\n"
            """          answered=$(printf '%s\\n' "$answered" | grep -Ex 'Errors answered: [0-9a-f]{16}(,[0-9a-f]{16}){0,7}' """
            "|| true)\n") in jobs["decide"]
    line = memory.answered("\n".join("a.cc:%d:1: error: x%s" % (n, "y" * n) for n in range(1, 12)))
    assert memory.ANSWERED_LINE.fullmatch(line) and len(memory.asked(line)) == 8          # what that grep lets through
    said = jobs["decide"].split("printf 'autofix: attempt %s", 1)[1].split('> "$RUNNER_TEMP/message"', 1)[0]
    assert said.index('cat "$RUNNER_TEMP/proof"') < said.index("""[ -n "$answered" ] && printf '%s\\n' "$answered\"""") \
        < said.index("printf 'Run: ")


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
    # a fix whose own proof failed, taken back (JAMS.md 67): its record ends as failed in that very round, which
    # asks nobody, so the next round's AIs are shown it among the failures and the same answer is not taken twice
    patch, path = "--- a/x\n+++ b/x\n-a\n+b\n", tmp_path / "memory.json"
    data = memory.empty()
    memory.note(data, name, "sig1", "published", provider="Groq", model="m", patch=patch, proof="untested")
    path.write_text(json.dumps(data))
    (tmp_path / "back").mkdir()
    (tmp_path / "back" / repair.FOUND).write_text(json.dumps({"tree": "t", "fixes": ["a" * 40]}))
    (tmp_path / "failure.md").write_text("$ bash build.sh\nerror: the wheel has too-recent versioned symbols\n"
                                         "##[error]Process completed with exit code 1.\n")
    fix.main(["record", "--memory", str(path), "--quota", str(tmp_path / "quota.json"), "--component", name,
              "--answers", str(tmp_path / "answers"), "--verdicts", str(tmp_path / "verdicts"), "--names", "[]",
              "--repair", str(tmp_path / "back"), "--failure", str(tmp_path / "failure.md"),
              "--out", str(tmp_path / "round.json")])
    (ended,) = [r for rows in memory.load(path)["attempts"].values() for r in rows]
    assert (ended["provider"], ended["outcome"]) == ("Groq", "tests-failed")
    # the error it left, in the log's own words first: the AIs asked next read where its proof stopped, not only
    # that it failed (docs/automat/JAMS.md 70)
    assert ended["detail"] == "the failure after it stopped at: error: the wheel has too-recent versioned symbols (error %s)" \
        % memory.signature((tmp_path / "failure.md").read_text())
    assert memory.tried_hashes(memory.load(path), name, "sig1") == [memory.patch_hash(patch)]
    # a fix whose proof failed further on stays (JAMS.md 69): no failure of the error it answered, and the same
    # patch is not one that "already failed" when the branch comes back to that error
    path.write_text(json.dumps(data))
    (tmp_path / "back" / repair.FOUND).write_text(json.dumps({"tree": "t", "fixes": [], "past": "a" * 40}))
    fix.main(["record", "--memory", str(path), "--quota", str(tmp_path / "quota.json"), "--component", name,
              "--answers", str(tmp_path / "answers"), "--verdicts", str(tmp_path / "verdicts"), "--names", "[]",
              "--repair", str(tmp_path / "back"), "--failure", str(tmp_path / "failure.md"),
              "--out", str(tmp_path / "round.json")])
    (ended,) = [r for rows in memory.load(path)["attempts"].values() for r in rows]
    assert (ended["provider"], ended["outcome"]) == ("Groq", "partial")
    assert memory.tried_hashes(memory.load(path), name, "sig1") == []
