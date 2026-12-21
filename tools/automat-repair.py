#!/usr/bin/env python3
"""What AUTOMAT repairs by itself on one of its branches, with no AI, before any AI is asked (the owner,
2026-12-19: a generated file out of step is written again by its own tool, never guessed by an AI).

Two repairs, both decided by tools that exist already and never by the branch's own code:

- the licence files (tools/update-candidates.py LICENCE_FILES) that no longer follow the engine's crates: main's
  tools/third-party.py writes them again from the branch's own Cargo files;
- a test an AI's commit adapted in a way AUTOMAT's rules refuse (tools/automat-rules.py weakened): taken back to
  what main has, so that it judges the repair instead of hiding the error.

A fix is never taken back here: where only the failed job done again can judge an answer, it is proven on a trial
before it reaches the branch (tools/automat-trial.py; docs/automat/JAMS.md 75).

    automat-repair.py check --checkout SHA --found DIR    what the commit needs, written to DIR (read only)
    automat-repair.py apply --checkout SHA --found DIR    the commit that repairs it, printed (not pushed)

check prints nothing when the commit needs nothing. The two are apart on purpose: check runs cargo on the
branch's files, in a step that holds no token and can write nothing; apply, in the job that pushes, is git alone:
it puts the files check wrote in one commit and starts nothing of the branch.
"""

import argparse
import importlib.util
import json
import os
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


def _tell(merge, found, commit, cwd, **what):
    """repair.json in the directory found: what was read, of which tree (apply takes it for that tree alone)."""
    found = Path(found)
    found.mkdir(parents=True, exist_ok=True)
    (found / FOUND).write_text(json.dumps(dict(what, tree=merge._out(cwd, "rev-parse", commit + "^{tree}")),
                                          indent=1, sort_keys=True) + "\n", "utf-8")


def read(found):
    """What check wrote of a round in the directory found (repair.json), {} when nothing."""
    try:
        told = json.loads((Path(found) / FOUND).read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return {}
    return told if isinstance(told, dict) else {}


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


def _message(licences, tests):
    what = ["the licence files written again"] if licences else []
    what += ["%s as main has it" % ", ".join(sorted(tests))] if tests else []
    lines = ["repair: %s (tools/automat-repair.py, no AI)" % "; ".join(what), ""]
    lines += ["%s: written by main's tools/third-party.py from the branch's crates" % n for n in sorted(licences)]
    return "\n".join(lines + _said(tests)) + "\n"


def apply(commit, found, cwd=ROOT):
    """The commit that repairs `commit` (its child, not pushed), or "" when nothing is to repair. The licence files
    are check's, taken only for the very tree it read; the tests are found again here (git and the rules alone)."""
    merge, told = _merge(), read(found)
    tree = merge._out(cwd, "rev-parse", commit + "^{tree}")
    licences = [n for n in told.get("licences") or () if _licence_file(merge, n)] if told.get("tree") == tree else []
    tests = refused_tests(commit, cwd)
    base = merge._out(cwd, "merge-base", commit, "origin/main")
    with tempfile.TemporaryDirectory() as tmp:
        env = merge.bot_env(GIT_INDEX_FILE=str(Path(tmp) / "index"))
        merge._git(cwd, "read-tree", commit, env=env)
        for name in licences:
            blob = merge._out(cwd, "hash-object", "-w", "--stdin",
                              data=(Path(found) / "files" / name).read_bytes())
            merge._git(cwd, "update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, name), env=env)
        for name in tests:
            mode, _kind, blob = merge._out(cwd, "ls-tree", base, "--", name).split("\t")[0].split()
            merge._git(cwd, "update-index", "--cacheinfo", "%s,%s,%s" % (mode, blob, name), env=env)
        new = merge._out(cwd, "write-tree", env=env)
        if new == tree:
            return ""
        message = _message(licences, tests)
        assert merge.REPAIR.match(message.split("\n", 1)[0]), message
        return merge._out(cwd, "commit-tree", new, "-p", commit, data=message.encode("utf-8"), env=env)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("check", "apply"))
    ap.add_argument("--checkout", required=True, help="the commit of the automation's branch")
    ap.add_argument("--found", required=True, help="the directory check writes and apply reads")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        print("\n".join(check(a.checkout, a.found)))
    else:
        print(apply(a.checkout, a.found))
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
