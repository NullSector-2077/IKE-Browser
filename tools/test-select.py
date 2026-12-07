#!/usr/bin/env python3
"""The tests of the files a draft pull request changes (the draft round; no AI here).

The owner (2026-11-29): the release work makes five or six rounds of 30 minutes in a row, and the runners are
shared with AUTOMAT. A draft pull request of a Claude session's branch (``claude/*``) gets a short round instead:
the test files that name what it changes, plus the changed tests themselves. It decides nothing: the whole suite
(tests.yml, the required check "tests") runs when the pull request is marked ready, and nothing merges without it.
AUTOMAT's own branches always run the whole suite.

What a test file "names": for ``ike/<m>.py`` the module (``from ike import m``, ``ike.m``, ``ike/m.py``); for
``ike/resources/<f>`` and every other file its file name; for ``tools/<t>.py`` its file name and its importable
name. A change to what every test uses (tests/conftest.py, the harness, the package, ike/app.py, the workflows'
test environment...) selects every test, and so does a selection of more than half of them.

    test-select.py --base REF --head REF --out FILE
        (one test file per line; or the line ALL, then the smoke tests the draft round runs instead)
    test-select.py --scope --base REF --head REF --out FILE
        (AUTOMAT's own changes: the line AUTOMAT, then the tests to run; anything else: the line ALL)

AUTOMAT's own changes (the owner, 2026-12-01: "a small change to AUTOMAT's memory or its handling of the AIs starts
every test of the browser on Ubuntu and Arch"): a pull request that changes only AUTOMAT's files (AUTOMAT_ONLY: its
tools, its own tests, its workflows, its documents) runs only AUTOMAT's tests and the tests that name what it
changes (the chain's safety among them), on the pull request only. Anything else, anything in doubt, the
automation's and ChatGPT's own branches, and every push to main run everything. The workflows read this file from
main, never from the pull request, so a change cannot choose its own tests.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVERYTHING = ("tests/conftest.py", "tests/harness.py", "tests/desktops.py", "tests/dbus_standins.py", "ike/app.py",
              "ike/__init__.py", "ike_boot.py", "PKGBUILD", "pyproject.toml", "tools/test-requirements.txt",
              "tools/shard-tests.py", ".github/actions/", "ike/config.py", "ike/i18n.py")
SHARE = 0.4                     # of the suite's recorded time (one machine instead of eight)
# AUTOMAT's own files: nothing of the browser, its package, its tests' machinery or its release. Not the test
# selection itself, the shards, the test categories, the gate's reuse, the release and the signing (they decide
# what the tests prove: everything runs), and not tests/automat_raised/ (it runs inside every browser a test starts)
AUTOMAT_ONLY = ("tools/automat-*", "tools/autofix-*", "tools/ai-*", "tools/automerge.py", "tools/fix-guard.py",
                "tools/provider-check.py", "tools/branch-sweep.py",
                "tests/test_automat_*.py", "tests/test_autofix*.py", "tests/test_ai_*.py", "tests/test_full_auto.py",
                "tests/test_full_chain.py", "tests/test_automation.py", "tests/test_reserve_*.py",
                "tests/test_branch_sweep.py",
                ".github/workflows/automat-*.yml", ".github/workflows/autofix.yml", ".github/workflows/automerge.yml",
                ".github/workflows/ai-review.yml", ".github/autofix/*", "docs/MAINTENANCE.md", "ROADMAP.md")
# AUTOMAT's tests: always run for such a change (the chain's safety: keys, permissions, rules, merge)
AUTOMAT_TESTS = ("tests/test_automat_*.py", "tests/test_automation.py")
# the branches whose changes are the automation's or ChatGPT's own: everything runs, whatever they change
FULL_BRANCHES = ("automation/", "chatgpt/")
DEFAULT_SECONDS = 10
# when every test would be needed, the draft round runs these (does I.K.E. start, its first pages), and says that
# the whole suite runs when the pull request is ready
SMOKE = ("tests/test_startup.py", "tests/test_startpage_default.py")


def changed(base, head, cwd=ROOT):
    out = subprocess.run(["git", "diff", "--name-only", "%s...%s" % (base, head)], cwd=str(cwd),
                         capture_output=True, text=True, check=False)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[:200])
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


# the parts of a class split into modules (1.2.1): the tests reach them through the class's own module
SPLIT = {"window": ("window",), "settings": ("settingsdialog", "dialogs")}


def words_for(path):
    """The words a test file uses when it tests this file (plain text; STEM below for the name alone)."""
    p = Path(path)
    out = {p.name}
    if path.startswith("ike/") and p.suffix == ".py" and len(p.parts) == 2:
        family = next((names for start, names in SPLIT.items() if p.stem.startswith(start)), ())
        for m in (p.stem, *family):
            out |= {"from ike import %s" % m, "ike.%s" % m, "import %s" % m, "ike/%s.py" % m}
    if path.startswith("tools/") and p.suffix == ".py":
        out |= {p.stem, p.stem.replace("-", "_")}
    return out


def recorded_timings(path=None):
    """{test file: seconds} of tools/test-timings.json: the sources' own (profiles.source, each file's median over
    main's newest runs, 2026-12-01), else the shared durations; {} when the file cannot be read."""
    import json
    try:
        data = json.loads(Path(path or ROOT / "tools" / "test-timings.json").read_text("utf-8"))
        own = ((data.get("profiles") or {}).get("source") or {}).get("files")
        data = own if isinstance(own, dict) and own else data.get("files", data)
        return {k: float(v) for k, v in data.items() if isinstance(v, (int, float))}
    except (OSError, ValueError, AttributeError):
        return {}


def select(paths, tests, timings=None):
    """{test files} for the changed paths, or None for all of them. tests: {test file: its text}; timings: {test
    file: seconds} (tools/test-timings.json): more than SHARE of the suite's time is all of it."""
    if any(path == e or (e.endswith("/") and path.startswith(e)) for path in paths for e in EVERYTHING):
        return None
    chosen = set()
    for path in paths:
        if path.startswith("tests/") and path in tests:
            chosen.add(path)
            continue
        if path.endswith((".md", ".txt")) and not path.startswith(("ike/", "tools/")):
            continue                                        # the documents: no test reads them as code
        words = words_for(path)
        stem = Path(path).stem
        named = re.compile(r"\b%s\b" % re.escape(stem)) if len(stem) >= 5 else None
        flat = stem.replace("_", "").replace("-", "").lower()
        for name, text in tests.items():
            # the test files named after it too (ike/darkengine.js: tests/test_dark_engine_*.py)
            by_name = len(flat) >= 5 and flat in Path(name).stem[5:].replace("_", "").lower()
            if by_name or any(w in text for w in words) or (named and named.search(text)):
                chosen.add(name)
    if timings:
        total = sum(timings.get(n, DEFAULT_SECONDS) for n in tests) or 1
        if sum(timings.get(n, DEFAULT_SECONDS) for n in chosen) > SHARE * total:
            return None
    elif len(chosen) > SHARE * max(1, len(tests)):
        return None
    return chosen


def automat_scope(paths, tests, branch=""):
    """The test files to run when every changed path is AUTOMAT's own (AUTOMAT_ONLY), else None (everything): AUTOMAT's
    tests, the changed test files, and the test files that name a changed file (select's words, with no share cap)."""
    import fnmatch
    if not paths or branch.startswith(FULL_BRANCHES):
        return None
    if not all(any(fnmatch.fnmatchcase(path, g) for g in AUTOMAT_ONLY) for path in paths):
        return None
    if any(path == e or (e.endswith("/") and path.startswith(e)) for path in paths for e in EVERYTHING):
        return None
    chosen = {name for name in tests if any(fnmatch.fnmatchcase(name, g) for g in AUTOMAT_TESTS)}
    for path in paths:
        if path in tests:
            chosen.add(path)
            continue
        words = words_for(path)
        for name, text in tests.items():
            if any(w in text for w in words):
                chosen.add(name)
    return chosen


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scope", action="store_true", help="AUTOMAT's own changes: AUTOMAT, then the tests; else ALL")
    ap.add_argument("--branch", default="", help="--scope: the pull request's branch")
    ap.add_argument("--root", default=str(ROOT), help="the checkout whose tests are chosen (main's copy of this "
                                                      "file runs from elsewhere)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    tests = {"tests/" + p.name: p.read_text("utf-8", "replace") for p in sorted((root / "tests").glob("test_*.py"))}
    if a.scope:
        try:
            chosen = automat_scope(changed(a.base, a.head, root), tests, a.branch)
        except RuntimeError as e:
            print("the changed files could not be read (%s): everything runs" % e)
            chosen = None
        lines = ["ALL"] if not chosen else ["AUTOMAT"] + sorted(chosen)
        Path(a.out).write_text("".join(x + "\n" for x in lines), "utf-8")
        print("the change: %s" % ("only AUTOMAT's own files: %d test file(s)" % len(chosen) if chosen
                                  else "not only AUTOMAT's own files (or in doubt): every test"))
        return 0
    try:
        chosen = select(changed(a.base, a.head), tests, recorded_timings())
    except RuntimeError as e:
        print("the changed files could not be read (%s): all of them" % e)
        chosen = None
    lines = ["ALL"] + [s for s in SMOKE if s in tests] if chosen is None else sorted(chosen)
    Path(a.out).write_text("".join(x + "\n" for x in lines), "utf-8")
    print("the draft round: %s" % ("every test (a file every test uses changed, or more than half)" if chosen is None
                                   else "%d test file(s): %s" % (len(chosen), ", ".join(sorted(chosen)) or "none")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
