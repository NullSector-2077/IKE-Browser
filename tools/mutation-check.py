#!/usr/bin/env python3
"""Proofs that AUTOMAT's protections refuse (the audit of 2026-11-29, L; no AI here).

A green CI says the protections did not refuse what they were shown; it does not say they would refuse what
they must. This tool weakens each protection on purpose, one at a time, in a throw-away copy of the
repository, and runs the tests that guard it: every weakened copy must make those tests fail. A weakening the
tests let pass ("survived") is a protection no test holds, said in the report; the repository itself is never
changed.

Each mutation is (id, file, the exact text, its weakened text, the tests that must catch it, what it weakens).
Before the mutations, the same tests run on the copy as it is: they must pass, or nothing is measured.

    mutation-check.py [--only ID ...] [--report FILE]     (exit 1 when a mutation survived or was not measured)
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTATIONS = (
    ("verified-checks-arch", "tools/automerge.py",
     'VERIFIED_CHECKS = ("tests", "sandbox", "rust-advisories", "Arch Linux")',
     'VERIFIED_CHECKS = ("tests", "sandbox", "rust-advisories")',
     ["tests/test_merge_and_mail.py"], "the verified merge no longer needs Arch Linux"),
    ("test-file-rule", "tools/automerge.py",
     "            if n and TEST_FILE.search(n) and not ai_test(f, commits, ref):",
     "            if False:",
     ["tests/test_merge_and_mail.py"], "the verified merge takes a change of a test file"),
    ("guard-protected", "tools/fix-guard.py",
     "    if path in PROTECTED_PY or path in PROTECTED_JS or path in PROTECTED_JSON or PROTECTED_RS.match(path):",
     "    if False:",
     ["tests/test_full_auto.py"], "the static guard treats protected modules as ordinary ones"),
    ("gate-running", "tools/release-gate.py",
     '    if any(r.get("status") != "completed" for r in runs):\n        return "running"\n',
     "",
     ["tests/test_release_gate.py"], "a check still running counts as ready to sign"),
    ("gate-arch", "tools/release-gate.py",
     'REQUIRED = ("tests", "sandbox", "rust-advisories", "Arch Linux")', 'REQUIRED = ("tests", "sandbox", "rust-advisories")',
     ["tests/test_release_gate.py"], "the signature no longer needs Arch Linux"),
    ("same-tree-tree", "tools/same-tree.py",
     '    if not tree or ((head.get("commit") or {}).get("tree") or {}).get("sha") != tree:\n        return ""\n',
     "",
     ["tests/test_same_tree.py"], "main takes a pull request's results although its files differ"),
    ("same-tree-age", "tools/same-tree.py",
     "MAX_AGE_HOURS = 48", "MAX_AGE_HOURS = 48000",
     ["tests/test_same_tree.py"], "main takes results of any age"),
    ("release-round-arch", "tools/release-round.py",
     'ROUND = ("Tests", "Arch Linux", "Security")', 'ROUND = ("Tests",)',
     ["tests/test_release_round.py"], "AUTOMAT starts while a release's Arch Linux still runs"),
    ("own-tools-never", "tools/automat-rules.py",
     "    return bool(OWN_TOOL.match(path)) and path not in OWN_NEVER",
     "    return bool(OWN_TOOL.match(path))",
     ["tests/test_automat_rules.py"], "an AI may change what judges the AIs, the signing or the owner's rules"),
    ("own-tools-found", "tools/automerge.py",
     "    return not mark or (bool(said) and all(said))",
     "    return True",
     ["tests/test_automat_fix.py"], "the merge takes a tool or YouTube's blocking no commit says AUTOMAT found"),
)
_SKIP = shutil.ignore_patterns(".git", "__pycache__", "target", "node_modules", "*.pkg.tar.zst")


def IGNORE(folder, names):
    """What the copy leaves out: caches and builds, and makepkg's own pkg/ and src/ at the top only."""
    skip = set(_SKIP(folder, names))
    if Path(folder).resolve() == ROOT.resolve():
        skip |= {n for n in names if n in ("pkg", "src")}
    return skip


def pytest(copy, tests):
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests],
                          cwd=copy, capture_output=True, text=True, timeout=900)
    return done.returncode, (done.stdout + done.stderr)[-1500:]


def check(mutations, root=ROOT):
    """[{id, what, result: caught | SURVIVED | not measured, detail}] for each mutation."""
    out = []
    with tempfile.TemporaryDirectory(prefix="ike-mutation-") as tmp:
        copy = Path(tmp) / "repo"
        shutil.copytree(root, copy, ignore=IGNORE, symlinks=True)
        baseline = {}
        for mid, rel, old, new, tests, what in mutations:
            row = {"id": mid, "what": what, "file": rel}
            key = tuple(tests)
            if key not in baseline:
                baseline[key] = pytest(copy, tests)
            if baseline[key][0] != 0:
                row.update(result="not measured", detail="its tests fail without the mutation: %s"
                           % baseline[key][1][-300:])
                out.append(row)
                continue
            path = copy / rel
            text = path.read_text("utf-8")
            if text.count(old) != 1:
                row.update(result="not measured", detail="the text to weaken is not there exactly once (%d)"
                           % text.count(old))
                out.append(row)
                continue
            path.write_text(text.replace(old, new), "utf-8")
            try:
                code, said = pytest(copy, tests)
            finally:
                path.write_text(text, "utf-8")
            row.update(result="caught" if code != 0 else "SURVIVED", detail="" if code != 0 else said[-300:])
            out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    chosen = [m for m in MUTATIONS if not a.only or m[0] in a.only]
    rows = check(chosen)
    for r in rows:
        print("%-22s %-13s %s%s" % (r["id"], r["result"], r["what"], (" — " + r["detail"]) if r["detail"] else ""))
    if a.report:
        Path(a.report).write_text(json.dumps(rows, indent=1) + "\n", "utf-8")
    survived = [r for r in rows if r["result"] == "SURVIVED"]
    print("%d of %d caught, %d survived, %d not measured" % (
        sum(r["result"] == "caught" for r in rows), len(rows), len(survived),
        sum(r["result"] == "not measured" for r in rows)))
    # a proof that did not run is no proof: it fails the job too
    return 1 if survived or any(r["result"] == "not measured" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
