#!/usr/bin/env python3
"""What AUTOMAT repairs by itself on one of its branches, with no AI, before any AI is asked (the owner,
2026-12-19: a generated file out of step is written again by its own tool, never guessed by an AI).

Three repairs, each decided by tools that exist already and never by the branch's own code:

- the licence files (tools/update-candidates.py LICENCE_FILES) that no longer follow the engine's crates: main's
  tools/third-party.py writes them again from the branch's own Cargo files;
- a test an AI's commit adapted in a way AUTOMAT's rules refuse (tools/automat-rules.py weakened): taken back to
  what main has, so that it judges the repair instead of hiding the error;
- an AI's fix whose own proof failed (2026-12-20, docs/automat/JAMS.md 67): the job that had to pass on the
  fix's own commit failed there (GitHub's own run of it, read as a trial's is: tools/automat-trial.py result),
  so the fix comes out again, alone in its commit, and the next answers start from the code as it was, never on
  top of what did not work. Never a fix whose proof passed, did not end or was not read, and never one whose
  proof failed further on, at an error no fix of the branch answered (JAMS.md 69): it got past the one it was
  written for, and the next round is asked for the error after it.

    automat-repair.py check --checkout SHA --found DIR    what the commit needs, written to DIR (read only)
    automat-repair.py back --checkout SHA --found DIR --repo OWNER/NAME
                                                          the fixes whose own proof failed, written to DIR
    automat-repair.py apply --checkout SHA --found DIR    the commit that repairs it, printed (not pushed)

check and back print nothing when the commit needs nothing. They are apart on purpose: check runs cargo on the
branch's files, in a step that holds no token and can write nothing; back reads GitHub's runs and git, and starts
nothing of the branch; apply, in the job that pushes, is git alone: it puts what they wrote in one commit.
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOUND = "repair.json"                       # in the directory check writes: what it found, beside the files
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN", "IKE_WORKFLOW_TOKEN")      # never in the environment of what check starts


def _merge():
    spec = importlib.util.spec_from_file_location("ike_repair_automerge", ROOT / "tools" / "automerge.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _licence_file(merge, name):
    """A plain path of the licence files, the only ones a repair writes."""
    own = merge._candidates().LICENCE_FILES
    return name.startswith(own) and ".." not in Path(name).parts and not name.endswith("/")


def _written(tree):
    """main's tools/third-party.py on the branch's files: True when it wrote them (its own verdict)."""
    env = {k: v for k, v in os.environ.items() if k not in TOKENS}
    out = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "third-party.py"), "--root", str(tree)],
                         capture_output=True, text=True, env=env)
    return out.returncode == 0


def stale_licences(commit, cwd=ROOT, write=_written):
    """{path: text} of the licence files main's tool writes otherwise than the commit has them; nothing when the
    tool cannot write them there (a licence not allowed, cargo not answering): that is the AIs' or a later round's."""
    merge = _merge()
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        merge._git(cwd, "worktree", "add", "-q", "--detach", str(tree), commit)
        try:
            if not write(tree):
                return {}
            changed = merge._git(tree, "status", "--porcelain", "--untracked-files=all", "--",
                                 *merge._candidates().LICENCE_FILES).stdout.decode("utf-8")
            names = [row[3:] for row in changed.splitlines()]      # "XY name": the two columns kept as git wrote them
            return {n: (tree / n).read_text("utf-8") for n in names if _licence_file(merge, n) and (tree / n).is_file()}
        finally:
            merge._git(cwd, "worktree", "remove", "--force", str(tree), check=False)


def _ai_tests(merge, commit, base, cwd):
    """The test files the branch's AI commits changed and main has too (a test an AI added is its own rule's)."""
    names = []
    for sha in merge._out(cwd, "rev-list", "--no-merges", "%s..%s" % (base, commit)).split():
        if merge.AUTOFIX_COMMIT.match(merge._out(cwd, "log", "-1", "--format=%B", sha)):
            names += merge._out(cwd, "diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()
    return sorted({n for n in names if merge.TEST_FILE.search(n) and merge._show(cwd, base, n) is not None})


def refused_tests(commit, cwd=ROOT):
    """{test file: why}: the tests an AI's commit of the branch adapted, still other than main's, that AUTOMAT's
    rules refuse as they are now (weakened: the judge of every adapted test, also of one written before a rule)."""
    merge = _merge()
    rules = merge._tool("automat-rules")
    base = merge._out(cwd, "merge-base", commit, "origin/main")
    out = {}
    with tempfile.TemporaryDirectory() as before:
        for name in _ai_tests(merge, commit, base, cwd):
            diff = merge._out(cwd, "diff", base, commit, "--", name)
            (Path(before) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(before) / name).write_text(merge._show(cwd, base, name), "utf-8")
            why = rules.weakened(before, diff + "\n") if diff else []
            if why:
                out[name] = why
    return out


def _fixes(merge, commit, cwd):
    """[(an AI fix of the branch, its message)], newest first: back over refreshes and repairs to the first commit
    that is none of these, without the fixes a repair has taken back already. The branch's own line alone
    (--first-parent): a commit main brought in with a refresh is never the branch's fix."""
    out, gone = [], merge.taken_fixes(commit, cwd)
    for sha in merge._out(cwd, "rev-list", "--first-parent", "origin/main..%s" % commit).split():
        message = merge._out(cwd, "log", "-1", "--format=%B", sha)
        if merge.AUTOFIX_COMMIT.match(message):
            out += [(sha, message)] if sha not in gone else []
        elif not merge.REPAIR.match(message) and not merge.is_refresh(message.split("\n", 1)[0]):
            break
    return out


def _proofs(repo):
    """(proved, shown): what GitHub shows of a fix's own proof on its own commit, as a trial's is read
    (tools/automat-trial.py result, without waiting: "failed" only when the job that had to pass there failed by
    itself; shown: what that failure's logs say, tools/automat-trial.py failure)."""
    trial = _merge()._tool("automat-trial")
    return lambda sha, message: trial.result(repo, sha, message, 0), lambda sha, message: trial.failure(repo, sha, message)


def _github_runs(merge, sha, cwd):
    """Whether the fix changed what GitHub runs or a reserved part's proposal (.github/, .automat/): taking it
    back would move that file in a commit no reviewer read (a workflow's the job's own token may not even push)."""
    names = merge._out(cwd, "diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()
    return any(name.startswith((".github/", ".automat/")) for name in names)


def asked_under(commit, cwd=ROOT):
    """The errors the branch's AI fixes up to this commit were written for (tools/automat-memory.py asked), each
    one an error some fix of the branch was to take away."""
    merge = _merge()
    asked = merge._tool("automat-memory").asked
    return set().union(*(asked(message) for _sha, message in _fixes(merge, commit, cwd)))


def _changed(merge, sha, cwd):
    """{file: [(sign, text)]} of the lines a commit added and took away."""
    patch = merge._out(cwd, "diff-tree", "-p", "--no-commit-id", "-r", sha)
    return merge._tool("automat-rules").changed_lines(patch)


def _rewrote(merge, newer, older, cwd):
    """Whether the fix newer took away or changed a line the fix older wrote (the same file, the same words; a
    line with no letter or digit says nothing). The same fix never rewrites itself."""
    if newer == older:
        return False

    def written(sha, sign):
        return {(name, text.strip()) for name, changed in _changed(merge, sha, cwd).items() for s, text in changed
                if s == sign and any(c.isalnum() for c in text)}
    return bool(written(newer, "-") & written(older, "+"))


def _words(merge, sha, cwd):
    """The words a commit wrote: those of the lines it added that no line it took away has. Four characters or
    more: a shorter one says nothing of whose a refusal is."""
    def words(sign):
        return {word for changed in _changed(merge, sha, cwd).values() for s, text in changed if s == sign
                for word in re.findall(r"[\w.+-]{4,}", text)}
    return words("+") - words("-")


def anothers(commit, cwd=ROOT):
    """For tools/automat-memory.py past: whether a command refused in this commit's own proof is another fix's
    doing. It is when what the command says it refuses (tools/automat-memory.py refused) names a word that a fix
    under this commit wrote (the branch's AI fixes its tree held, _fixes of its parent) and no word this commit
    wrote itself: the command refuses what that fix put there, whatever this one changed (2026-12-22, PR #550,
    docs/automat/JAMS.md 101: the fix that repaired the link came out because the packager then refused the tag
    the fix under it had written). A refusal that names nobody's word stays this commit's, as before."""
    def whose(text):
        merge = _merge()
        names, own = merge._tool("automat-memory").names, _words(merge, commit, cwd)
        return not names(text, own) and any(names(text, _words(merge, sha, cwd) - own)
                                            for sha, _message in _fixes(merge, commit + "^", cwd))
    return whose

def failed_fixes(commit, proved, shown=None, cwd=ROOT):
    """(the branch's newest AI fixes that come out, newest first; the fix that ends them because it got past, or
    ""). A fix comes out when its own proof failed (proved(fix, its message) == "failed") and that failure
    (shown(fix, its message), what the proof's logs say) still holds an error it was written for
    (tools/automat-memory.py asked), or one a fix under it was written for: then every fix down to that one comes out with it, for
    that error stands again and the branch goes back to where it was asked (a fix may bring back what an earlier
    one took away, or the earlier one had only hidden it by failing sooner). Not when the fix changed the very lines
    the one that answered it wrote (_rewrote): it brought the error back itself, and taking it back alone puts that
    work again as its proof left it (docs/automat/JAMS.md 92). A fix whose failure shows errors,
    none of them one of those, and no command refused as it was called (tools/automat-memory.py past) got past:
    the build stopped at another error, the fix stays and the next round is asked for that one with
    it in place (docs/automat/JAMS.md 69, 70); it ends the walk. So does the first fix whose proof did not fail: it
    passed (a later failure of the same job is not its own), or nothing says it failed, or its tests judged it;
    and a fix of what GitHub runs (_github_runs). Where nothing says what a fix answered or what its failure
    shows, it comes out as any failed fix. A command refused for what a fix under it wrote is that fix's
    doing (anothers): the fix above it is read by the errors alone."""
    merge, out, through = _merge(), [], -1
    memory, fixes = merge._tool("automat-memory"), _fixes(merge, commit, cwd)
    asked = [memory.asked(message) for _sha, message in fixes]
    for i, (sha, message) in enumerate(fixes):
        if proved(sha, message) != "failed" or _github_runs(merge, sha, cwd):
            break
        log = shown(sha, message) if shown and asked[i] else ""
        again = [j for j in range(i, len(fixes)) if asked[j] & set(memory.marks(log))
                 and not _rewrote(merge, sha, fixes[j][0], cwd)]
        if i > through and memory.past(log, set().union(*asked[i:]), anothers(sha, cwd)):
            return out, sha
        out.append(sha)
        through = max([through] + again)
    return out, ""


def kept(commit, cwd=ROOT):
    """The command "kept": the branch's AI fixes that were not taken back, oldest first. The daily maintenance
    carries these over to the candidate it makes again: carried over with them, a fix taken back was on the
    branch again every day, its take-back never (docs/automat/JAMS.md 67)."""
    merge = _merge()
    gone = merge.taken_fixes(commit, cwd)
    fixes = merge._out(cwd, "rev-list", "--reverse", "--grep=^autofix:", "origin/main..%s" % commit).split()
    return [sha for sha in fixes if sha not in gone]


def _tell(merge, found, commit, cwd, **what):
    """repair.json in the directory found: what was read, of which tree (apply takes it for that tree alone)."""
    found = Path(found)
    found.mkdir(parents=True, exist_ok=True)
    (found / FOUND).write_text(json.dumps(dict(what, tree=merge._out(cwd, "rev-parse", commit + "^{tree}")),
                                          indent=1, sort_keys=True) + "\n", "utf-8")


def read(found):
    """What check or back wrote of a round in the directory found (repair.json), {} when nothing."""
    try:
        told = json.loads((Path(found) / FOUND).read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return {}
    return told if isinstance(told, dict) else {}


def back(commit, found, proved, cwd=ROOT, shown=None):
    """The command "back": the fixes whose own proof failed where the error they answered still stands
    (failed_fixes), written to the directory found (repair.json); the lines that say it, none when none comes
    out. Their commit is theirs alone: the licence files and the tests are read again on the tree without them, by
    the next round."""
    merge = _merge()
    failed, past = failed_fixes(commit, proved, shown, cwd)
    if past:
        # said in the step's log: the AIs are asked for the error after it, with this fix in place
        print("%s stays: its own proof failed further on, at another error than the ones the branch's fixes "
              "answered" % past[:12], file=sys.stderr)
    tree, fixes = merge.without_fixes(commit, failed, cwd)
    if len(fixes) < len(failed):
        # said in the step's log, never silently: the AIs are then asked on the branch as it is, as before
        print("%d fix(es) whose own proof failed stay: they no longer come out cleanly (main, or a later commit, "
              "changed the same lines since)" % (len(failed) - len(fixes)), file=sys.stderr)
    if tree == merge._out(cwd, "rev-parse", commit + "^{tree}"):
        fixes = []                           # the fixes had undone each other: no commit for nothing
    if fixes or (past and not failed):
        # past, the newest fix alone: the round's record ends that fix as a part done, no failure
        _tell(merge, found, commit, cwd, fixes=fixes, past="" if failed else past)
    return ["%s: an AI's fix whose own proof failed, taken back" % sha[:12] for sha in fixes]


def _said(tests):
    """One line a test taken back: its name and the rule's first reason (which names the file itself)."""
    return ["%s: an AI's change AUTOMAT's rules refuse (%s)" % (n, why[0].split(": ", 1)[-1][:200])
            for n, why in sorted(tests.items())]


def check(commit, found, cwd=ROOT, write=_written):
    """What the commit needs, written to the directory found (the licence files as they must be, and repair.json);
    the lines that say it, none when it needs nothing."""
    merge = _merge()
    licences, tests = stale_licences(commit, cwd, write), refused_tests(commit, cwd)
    found = Path(found)
    for name, text in licences.items():
        (found / "files" / name).parent.mkdir(parents=True, exist_ok=True)
        (found / "files" / name).write_text(text, "utf-8")
    _tell(merge, found, commit, cwd, licences=sorted(licences), tests=tests)
    return ["%s: not what tools/third-party.py writes from the engine's crates" % n for n in sorted(licences)] + \
        _said(tests)


def _message(licences, tests, fixes=()):
    what = ["the licence files written again"] if licences else []
    what += ["%s as main has it" % ", ".join(sorted(tests))] if tests else []
    what += ["%d fix(es) whose own proof failed taken back" % len(fixes)] if fixes else []
    lines = ["repair: %s (tools/automat-repair.py, no AI)" % "; ".join(what), ""]
    lines += ["%s: written by main's tools/third-party.py from the branch's crates" % n for n in sorted(licences)]
    return "\n".join(lines + _said(tests) + ["Taken back: %s" % sha for sha in fixes]) + "\n"


def _commit(merge, tree, commit, message, cwd, env):
    assert merge.REPAIR.match(message.split("\n", 1)[0]), message
    return merge._out(cwd, "commit-tree", tree, "-p", commit, data=message.encode("utf-8"), env=env)


def apply(commit, found, cwd=ROOT):
    """The commit that repairs `commit` (its child, not pushed), or "" when nothing is to repair. The licence files
    are check's, taken only for the very tree it read; the tests are found again here (git and the rules alone)."""
    merge, told = _merge(), read(found)
    tree = merge._out(cwd, "rev-parse", commit + "^{tree}")
    own = told.get("tree") == tree
    licences = [n for n in told.get("licences") or () if _licence_file(merge, n)] if own else []
    with tempfile.TemporaryDirectory() as tmp:
        env = merge.bot_env(GIT_INDEX_FILE=str(Path(tmp) / "index"))
        # back's fixes, each still an AI fix of this very tree's branch: their commit, and nothing else
        named = (told.get("fixes") or ()) if own else ()
        still = {sha for sha, _ in _fixes(merge, commit, cwd)} if named else set()
        without, undone = merge.without_fixes(commit, [sha for sha in named if sha in still], cwd)
        if undone and without != tree:
            return _commit(merge, without, commit, _message((), {}, undone), cwd, env)
        tests = refused_tests(commit, cwd)
        base = merge._out(cwd, "merge-base", commit, "origin/main")
        merge._git(cwd, "read-tree", commit, env=env)
        for name in licences:
            blob = merge._out(cwd, "hash-object", "-w", "--stdin",
                              data=(Path(found) / "files" / name).read_bytes())
            merge._git(cwd, "update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, name), env=env)
        for name in tests:
            mode, _kind, blob = merge._out(cwd, "ls-tree", base, "--", name).split("\t")[0].split()
            merge._git(cwd, "update-index", "--cacheinfo", "%s,%s,%s" % (mode, blob, name), env=env)
        new = merge._out(cwd, "write-tree", env=env)
        return "" if new == tree else _commit(merge, new, commit, _message(licences, tests), cwd, env)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("check", "back", "apply", "kept"))
    ap.add_argument("--checkout", required=True, help="the commit of the automation's branch")
    ap.add_argument("--found", default="", help="the directory check and back write and apply reads")
    ap.add_argument("--repo", default="", help="back: OWNER/NAME, whose runs show each fix's own proof")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        print("\n".join(check(a.checkout, a.found)))
    elif a.cmd == "back":
        proved, shown = _proofs(a.repo)
        print("\n".join(back(a.checkout, a.found, proved, shown=shown)))
    elif a.cmd == "kept":
        print("\n".join(kept(a.checkout)))
    else:
        print(apply(a.checkout, a.found))
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
