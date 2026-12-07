#!/usr/bin/env python3
"""The merge of the automation's own fully verified pull requests (no AI here).

Called by .github/workflows/automerge.yml when a check of a pull request ends
(or by a dispatch from the automation's own Tests, Security and Arch Linux
runs), from main's own copy of this file: a pull request cannot change the
rules it is judged by, and no agent merges its own work.

**The verified merge** (2026-11-22, the owner's decision: "the workflow merges
by itself when everything is green and verified, then the signing notice").
Only the automation's own pull requests, and only when FULLY VERIFIED:

- the daily maintenance candidate (automation/daily-maintenance: the update's
  own "maintenance:" commit and the automatic fix's commits), an AutoFix fix
  (automation/autofix-main: every commit one the fix wrote itself) or an
  isolated update (automation/update/...: "security: ... (cargo update, no
  AI)" commits and the automatic fix's), in this repository, into main;
- every check of its last commit ended and passed, and "tests", "sandbox",
  "rust-advisories" (Security) and "Arch Linux" are among them;
- every category tools/test-categories.py requires (every one of its CATEGORIES, one rule for every change) passed on
  that commit: nothing "not
  verified", the licences included (the "Licences" step: cargo-deny and the
  licence files), and no skipped test that no other check of the commit runs
  (unexpected_skips);
- no test file changed or removed (but the simple chain's one new test and a test it adapted to an update:
  ai_test), no protected file
  (FORBIDDEN_FILES) and no workflow; the update's commits change only what an
  update may change (UPDATE_COMMITS, as daily-maintenance.yml checks), the
  version files only by the version; the automatic fix's files follow the
  1.1.19 rules below;
- no open security finding: the issue "Sandbox tests failed on main", the
  "Rust advisories" (unless this commit's own RustSec check passed: it is free
  of them), or a security entry of the maintenance ledger not passed;
- main's version is not published yet, or the pull request raises it (or it
  ships nothing, as a candidate of the test packages). Since 2026-11-22 (the
  owner's decision: everything automatic and verified converges into main,
  then one notice to sign) several merges by themselves go into the same
  unpublished version: a pull request whose raise is main's unpublished
  version, or that raises nothing because main is raised already, merges; a
  second raise on top (1.1.24 while 1.1.23 is not published) waits for a
  person (version_rule; M9's "one merge per unsigned version" is dropped for
  the automation's own pull requests).

**The refresh** (the same decision). A fully verified candidate that is
behind main (or conflicts with it) is not merged as it is: main is merged
into its branch (git merge-tree, no AI), CHANGELOG.md resolved as one
"## <version>" heading with the union of the bullet lines, the version files
as main's when main's version is the candidate's own, any other conflict left
for a person (and the ledger); the commit "refresh: main <sha> into <branch>
(tools/automerge.py, no AI)" is pushed to the automation's branch with the
workflow's token (never to main), and Tests, Security and Arch Linux start on
it again; when they pass it is judged again and merged. The merge accepts
such a commit only when it is exactly that: two parents, the second one in
main, and the tree this file computes again from them (refresh_problem).
After every merge the other open pull requests of the automation are judged
again (a dispatch of automerge.yml for each), so they converge one after
another; release-ready.yml says once per version that it is ready to sign.

Then it is merged with the workflow's token at exactly that commit, and the
tests, the security tests and the Arch tests of main start; when they pass,
release-ready.yml tells the owner a version is ready to sign (tests.yml and
security.yml, job merge-ready). Signing and publishing stay with the owner.

Every pull request of a person (ChatGPT's included) waits for the owner's
order (CLAUDE.md): this file never judges it. A fix of the
automatic fix (and every file it touches on a candidate) must also change only
existing Python modules of the interface under ike/ (and docs/), with no added
line that reaches the environment, the network, the system or the test run,
no module that decides the user's safety (tools/fix-guard.py PROTECTED_PY), and the version
files exactly as the automation raises the version (hunks read by their
counts).

Anything short of fully verified waits: one comment names the owner (edited,
never repeated, when the reason changes) and the ledger shows it as
needs-person, or blocked for a security finding (tools/maintenance-ledger.py
reads the comment's verdict mark).

The full chain (2026-11-22, the last block): one candidate per component on
automation/update/<id> (tools/update-candidates.py: its own "update: <id> ...
(no AI)" commit may change only its id's files, the licences and the version),
the workflows' pins on automation/update/ci-<name> (tools/ci-pins.py: every
changed workflow line one pin of that name, the same action, a commit that
`git ls-remote` shows is the release tag beside it, the tool's own commit; any
other workflow change waits for a person), the PKGBUILD's dependencies on
automation/update/pkgbuild (tools/pkgbuild-sync.py's rule), a builder's
re-anchoring on automation/builder/<id> (the automatic fix's change of the
builder only as tools/builder-anchor.py allows) and, on a candidate of the
engine (adblock, pyo3, a major crate), the automatic fix's change of I.K.E.'s
wrapper (ike-adblock/src/*.rs, vendor/adblock/__init__.py, ike/blocker.py)
with no unsafe code, process, file, network or environment access added
(wrapper_problem). A fix for Arch's testing packages
(automation/update/arch-testing-<date>) needs "Arch Linux (testing)" too.

**The full automation** (2026-11-22, the owner's words: "human intervention only for the
signature; I.K.E. looks for its updates, installs, tests and fixes them by itself on GitHub; 100%
work of a team of AIs", and: "no automatic cancelling: the automation must be able to repair
everything, even with many attempts; nothing stays behind"). judge() is the verdict main() acts on:
decide(), and for a pull request with a commit an AI wrote (ai_requirements):

- AUTOMAT's simple rules (tools/automat-rules.py and the danger checks of tools/fix-guard.py,
  danger_problems) on the AI's files, written by AUTOMAT's simple chain (simple_requirements); an AI
  commit of any other kind is a person's;
- the category "no-regression" (the differential check "Nothing gets worse") passed on the commit;
- one AI reviewer of another free provider than the author's approved this very commit
  (tools/ai-review.py: a status "ai-review" of the workflow and its comment).

Nothing waits for a person any more, and nothing is closed or dropped: a pull request that is not
merged gets one informational comment (no action asked) saying why and what happens next
(next_step): the automatic fix tries again with the reasons (at most its attempts of the day, again
the next day: tools/autofix-plan.py), the candidate is rebuilt from main (the daily maintenance), its
checks are started again by the daily check, or main is merged in with the files in conflict taken
from main (refresh: "conflicts as main's") and the version files and CHANGELOG moved to main's
unpublished version. Only an open security finding still blocks and names the owner (the owner's
earlier decision). The ledger shows these as "retrying".

**An AUTOMAT drill is never merged** (tools/automat-drill.py, 2026-11-23). A drill's pull request (its
branch automation/update/drill-*, its title "DRILL...", its label automat-drill or its file
tools/automat-drill.active: any one is enough) is judged like any other, so that the static guard,
"Nothing gets worse" and the two reviewers really run on it; where it would merge, judge() says
"drill" instead: the pull request gets a note that the drill is complete and the drill's report is
asked for. The merge call itself refuses one too, and nothing about a drill names the owner.

    automerge.py --repo OWNER/NAME --sha HEAD_SHA [--dry-run]
    automerge.py --repo OWNER/NAME --daily [--dry-run]      (the daily check: every open pull request of
                                                            the automation is judged again, its checks or
                                                            its fix started again as its last verdict says)
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWN_JOBS = {"merge", "merge-ready", "hand-over", "sandbox-issue", "advisories-issue", "report", "tell"}
BAD_CONCLUSIONS = {"failure", "cancelled", "timed_out", "startup_failure", "stale"}
# what the automatic fix writes (autofix.yml); anything else on its branch
# (a trial, by any spelling) is never merged
AUTOFIX_COMMIT = re.compile(r"^autofix: attempt \d+ after a failure of ")
TRIAL = re.compile(r"trial", re.I)
VERSION = re.compile(r"\d+\.\d+\.\d+(?:-\d+)?")
VERSION_LINES = {
    "ike/__init__.py": re.compile(r'^__version__ = "\d+\.\d+\.\d+"$'),
    "PKGBUILD": re.compile(r"^pkg(ver|rel)=[0-9.]+$"),
    # the two lines tools/prepare-maintenance.py writes
    "README.md": re.compile(r"^\*\*Version \d+\.\d+\.\d+\*\* - see \[CHANGELOG\.md\]\(CHANGELOG\.md\)\.$"
                            r"|^[^`]*ike-browser-\d+\.\d+\.\d+-\d+-x86_64\.pkg\.tar\.zst[^`]*$"),
}
# what an added line of the Python wrapper may not bring (wrapper_problem: the AI's change of the wrapper
# on a candidate of the engine): it can change where updates come from, reach the network or the system,
# or tell a test run from a real one (C1, H4)
PERSON_LINES = re.compile(
    r"\bos\.environ\b|\benviron\b|\bputenv\b|\bgetenv\b|IKE_\w+|update\.json|\bpubkey\b|\bsys\.modules\b"
    r"|__import__|\bimportlib\b|\bsubprocess\b|\bsocket\b|\burllib\b|\bhttps?\b|://|\bexec\s*\(|\beval\s*\("
    r"|\bcompile\s*\(|\bbase64\b|\batexit\b|\bRUNNER_|\bGITHUB_|\bCI\b|\bpytest\b|\bunittest\b"
    r"|\bsys\._getframe\b|\binspect\b|\bgc\.get_|\bsetattr\s*\(|\bglobals\s*\(|\bopen\s*\(|\bos\.system\b"
    r"|\bctypes\b|\bpickle\b|\bmarshal\b|\bsignal\b|\bthreading\b|QProcess|QNetwork|runJavaScript"
    r"|setUrlRequestInterceptor|setFeaturePermission|QWebEngineScript")

# the files no automatic change may touch (decide: "a protected file"; the simple chain's own files are judged
# by its rules, simple_requirements). Kept here since 2026-12-07, when the old chain's checker was removed.
FORBIDDEN_FILES = {
    "ike/__init__.py",            # version and minimum system: set by the release tools
    "ike/updater.py",             # signature and hash checks of the self-update
    "tests/conftest.py", "tests/harness.py",   # the test harness itself
    "tests/settings-keys.json",   # what the settings tests compare against (1.1.18)
    "tools/make-release.py", "tools/publish.py", "tools/prepare-maintenance.py",
    "tools/autofix-plan.py", "tools/autofix-agent.py",
    "tools/autofix-context.py", "tools/autofix-reserve.py", "tools/autofix-selftest.py",
    # 1.1.18: the owner's rule, YouTube's ad blocking never changes by itself
    "ike/resources/videoads.js", "ike/resources/videorelay.js", "ike/resources/mediahook.js",
    # 1.1.18: the test packages, the weekly health check, the notices of others
    "tools/test-requirements.txt", "tools/automation-health.py", "tools/third-party.py",
    # 1.1.19: the rules of the merge by itself
    "tools/automerge.py",
    # 2026-11-22 (the owner's decisions): the automatic maintenance's detector, inventory,
    # ledger, test categories and candidate report; an agent never changes what judges it
    "tools/check-components.py", "tools/inventory.py", "tools/maintenance-ledger.py",
    "tools/test-categories.py", "tools/maintenance-report.py",
    # WP6/WP7: the security findings' tools (the deterministic update, the vulnerability sources)
    "tools/security-fix.py", "tools/vulnerabilities.py",
    # WP8, WP9: the filter lists' classes, the AI work's queue and cap, the
    # providers' registry and their weekly check (an agent never chooses its own
    # providers or limits), and the test that proves the lists' new support
    "tools/filter-lists.py", "tools/ai-work.py", "tools/ai-providers.py", "tools/provider-check.py",
    "tests/test_lists_recorded.py",
    # the last block of the full chain (2026-11-22): one candidate per component, the
    # workflows' pins (a deterministic tool, never an AI), the builders' re-anchoring rule,
    # the PKGBUILD's dependencies and the proofs of the whole chain
    "tools/update-candidates.py", "tools/ci-pins.py", "tools/builder-anchor.py", "tools/pkgbuild-sync.py",
    "tests/test_full_chain.py",
    # full automation (2026-11-22): the static guard, the AI reviewers, the component manifest's tool, the
    # signing notice and their proofs; the rules the AIs are judged by are never an AI's
    "tools/fix-guard.py", "tools/ai-review.py", "tools/component-manifest.py", "tools/release-notice.py",
    "tools/no-regression.py", "tests/test_full_auto.py", "tests/test_inventory_guard.py",
    # round 6 of "Nothing gets worse" (2026-11-25): the static guard's parser of the page scripts, and the
    # users' configurations the measurement covers and the guard's conditions may read
    "tools/js-parse.py", "tools/env-axes.py",
    # part 2 of AUTOMAT: the budget of the free quotas and its data, AUTOMAT's
    # memory, the recipes, the routing, the inner loop, the upstream change, and
    # their proofs: an agent never changes what judges it, feeds it or counts it
    "tools/ai-quota.py", "tools/ai-quota.json", "tools/automat-memory.py",
    "tools/automat-recipes.py", "tools/automat-route.py", "tools/autofix-inner.py",
    "tools/upstream-diff.py", "tests/test_automat_part2.py",
    # 2026-11-24: the proofs of the priority of the free quotas; the cleanup of the branches and its proofs
    "tests/test_automat_priority.py", "tools/branch-sweep.py", "tests/test_branch_sweep.py",
    # 2026-11-25: the proofs that the free quotas can no longer deadlock AUTOMAT (PR #111)
    "tests/test_automat_deadlock.py",
    # 2026-11-27: AUTOMAT's playbook, what the AIs are told (never changed by them)
    "tools/automat-playbook.py", "tests/test_automat_playbook.py",
}


# What a change to a Python module may not add without a person (review 4 of
# 1.1.19, N1: a list of words did not see an alias, a name built from parts,
# a new address or a test told by the command line). Judged on the syntax
# trees of the file before and after the change: anything of these kinds
# that the new file has more of than the old one keeps it for a person.
RISKY_CALLS = {"getattr", "setattr", "delattr", "vars", "globals", "locals", "eval", "exec", "compile",
               "__import__", "open", "input", "breakpoint", "type", "super"}
RISKY_METHODS = {"system", "popen", "spawn", "run", "call", "check_output", "Popen", "exec_module",
                 "import_module", "load_source", "platformName", "setUrlRequestInterceptor", "runJavaScript",
                 "setFeaturePermission", "setHttpUserAgent", "setDnsMode", "get", "post", "urlopen",
                 "setRawHeader", "insert", "setProxy", "write_text", "write_bytes", "unlink", "rmtree"}
RISKY_ATTRS = {"environ", "argv", "modules", "path", "executable", "stdin", "stdout", "stderr", "settrace",
               "setprofile", "_getframe", "f_back", "__dict__", "__class__", "__globals__", "__code__",
               "__builtins__", "__subclasses__", "__bases__", "__mro__", "f_globals", "f_locals"}
RISKY_NAMES = {"os", "sys", "subprocess", "socket", "urllib", "http", "importlib", "builtins", "ctypes",
               "pickle", "marshal", "base64", "atexit", "inspect", "gc", "threading", "signal", "shutil",
               "QProcess", "QNetworkAccessManager", "QNetworkRequest", "QWebEngineScript", "QLibrary"}
RISKY_WORDS = ("://", "environ", "ike_", "pytest", "github_", "runner_", "offscreen", "update.json", "pubkey",
               "conftest", "argv", "sandbox", "--")


def risky_features(source):
    """A Counter of the risky things in a Python source, or None when it does not parse."""
    import ast
    import collections
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    out = collections.Counter()
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mod = getattr(node, "module", None) or ""
            for a in node.names:
                out["import %s.%s as %s" % (mod, a.name, a.asname)] += 1
                imported.add(a.asname or a.name.split(".")[0])
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in RISKY_CALLS:
                out["call %s()" % f.id] += 1
            elif isinstance(f, ast.Attribute) and f.attr in RISKY_METHODS:
                out["call .%s()" % f.attr] += 1
        elif isinstance(node, ast.Attribute):
            if node.attr in RISKY_ATTRS:
                out["attribute .%s" % node.attr] += 1
        elif isinstance(node, ast.Name):
            if node.id in RISKY_NAMES:
                out["name %s" % node.id] += 1
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            text = node.value.decode("latin-1") if isinstance(node.value, bytes) else node.value
            low = text.lower()
            for w in RISKY_WORDS:
                if w in low:
                    out["text with %r" % w] += 1
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            out["global or nonlocal"] += 1
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Attribute):
                        base = sub.value
                        while isinstance(base, ast.Attribute):
                            base = base.value
                        if not (isinstance(base, ast.Name) and base.id in ("self", "cls")):
                            out["assignment to %s" % ast.unparse(sub)[:60]] += 1
    for name in imported:
        out["module name in use: %s" % name] += 0       # imports are counted above
    return out


def tree_problem(name, old, new):
    """"" when the new source adds nothing risky to the old one (both whole files)."""
    a, b = risky_features(old or ""), risky_features(new or "")
    if a is None or b is None:
        return _fix_guard().not_parsed(name, new, old)
    more = b - a
    if more:
        return "%s: %s (a person reads it)" % (name, sorted(more)[0])
    return ""


_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def hunks(patch):
    """[(new_start, removed lines, added lines)] of a file's patch as GitHub
    gives it, read by the counts of each hunk header (a content line "++x"
    is content, not a header: review 2 of 1.1.19, M3). None if unreadable."""
    out, old_left, new_left = [], 0, 0
    for line in (patch or "").split("\n"):
        if old_left > 0 or new_left > 0:
            sign, text = line[:1] or " ", line[1:]
            if sign == "\\":
                continue
            if sign == " ":
                old_left, new_left = old_left - 1, new_left - 1
            elif sign == "-":
                old_left -= 1
                out[-1][1].append(text)
            elif sign == "+":
                new_left -= 1
                out[-1][2].append(text)
            else:
                return None
            continue
        if not line:
            continue
        m = _HUNK.match(line)
        if not m:
            return None
        old_left = int(m.group(2) or 1)
        new_left = int(m.group(4) or 1)
        out.append((int(m.group(3)), [], []))
    if old_left > 0 or new_left > 0:
        return None
    return out


def changed_lines(patch):
    """The added and removed lines of a patch, without the +/- (hunk-accurate)."""
    parts = hunks(patch) or []
    return [line for _, removed, added in parts for line in removed + added]


def version_problem(name, patch, repo):
    """"" when the change only moves the version, as the automatic fix does."""
    parts = hunks(patch)
    if parts is None:
        return "%s: change not readable" % name
    removed = [x for _, r, _a in parts for x in r]
    added = [x for _, _r, a in parts for x in a]
    if name == "CHANGELOG.md":
        # only new entries: a version heading, list items, blank lines, linking
        # nowhere but this repository; nothing removed. (They are added to the
        # top section, or appended to it when its version is not out yet:
        # tools/prepare-maintenance.py; the notes of a release come only from
        # its own section.)
        links = re.findall(r"https?://[^\s)>\]]+", "\n".join(added))
        shape = re.compile(r"^(## \d+\.\d+\.\d+|- .*|  .*|)$")
        if [x for x in removed if x.strip()] or any(not shape.match(x) for x in added) or "`" in "".join(added) \
                or any(not u.startswith("https://github.com/%s/" % repo) for u in links):
            return "%s: more than new entries" % name
        return ""
    rule = VERSION_LINES[name]
    if any(not rule.search(x) for x in removed + added if x.strip()):
        return "%s: more than the version" % name
    if sorted(VERSION.sub("V", x) for x in removed) != sorted(VERSION.sub("V", x) for x in added):
        return "%s: more than the version" % name
    # the version moves by one step at most (1.1.20 -> 1.1.21), never a jump (N1)
    for old, new in zip(sorted(removed), sorted(added)):
        a = re.search(r"(\d+)\.(\d+)\.(\d+)", old)
        b = re.search(r"(\d+)\.(\d+)\.(\d+)", new)
        if a and b:
            x, y = tuple(map(int, a.groups())), tuple(map(int, b.groups()))
            if y != x and y != (x[0], x[1], x[2] + 1):
                return "%s: the version jumps (%s -> %s)" % (name, a.group(0), b.group(0))
    return ""


def _fix_guard():
    return _tool("fix-guard")


_RUST_RISKY = []


def rust_risky():
    """What an added line of Rust in the wrapper may not bring without a person: the static guard's list
    (tools/fix-guard.py RUST_RISKY, one place) and any address."""
    if not _RUST_RISKY:
        _RUST_RISKY.append(re.compile(_fix_guard().RUST_RISKY.pattern + r"|https?://"))
    return _RUST_RISKY[0]


def protected_problem(f):
    """Why the static guard (tools/fix-guard.py) refuses an AI's change of the wrapper on a candidate of the
    engine, or "": tier B never, an existing file only, and nothing dangerous (danger_problems, the one rule set
    simple_requirements judges the AI's files with; the wrapper follows the new engine)."""
    name = f.get("filename", "")
    fg = _fix_guard()
    if fg.tier(name) == "B":
        return "%s: the static guard refuses it: tier B, never changed by an AI (%s)" % (name, fg.tier_b_reason(name))
    if f.get("status") != "modified" or f.get("previous_filename"):
        return "%s: the static guard refuses it: added, removed or renamed" % name
    if "old_source" not in f or "new_source" not in f:
        return "%s: the whole file could not be read" % name
    why = fg.danger_problems(name, f["old_source"], f["new_source"])
    return "the static guard refuses it: %s" % why[0] if why else ""


# --- the verified merge (2026-11-22) ------------------------------------------------

CANDIDATE = "automation/daily-maintenance"
FIX_MAIN = "automation/autofix-main"
UPDATE_PREFIX = "automation/update/"
BUILDER_PREFIX = "automation/builder/"
ARCH_TESTING_PREFIX = UPDATE_PREFIX + "arch-testing-"
ARCH_TESTING_CHECK = "Arch Linux (testing)"
# the owner's words: "tests, sandbox, Security, Arch Linux"
VERIFIED_CHECKS = ("tests", "sandbox", "rust-advisories", "Arch Linux")
# what an update may change (the same list as daily-maintenance.yml's check of the candidate)
UPDATE_FILES = ("ike-adblock/Cargo.toml", "ike-adblock/Cargo.lock", "ike-adblock/src/lib.rs",
                "ike/resources/ubo-scriptlets.json", "ike/resources/darkreader", "tools/test-requirements.txt",
                "docs/THIRD-PARTY.md", "licenses/")
VERSION_FILES = ("ike/__init__.py", "PKGBUILD", "README.md", "CHANGELOG.md")
# the commits the automation itself writes on its own branches: (first line, branches (a name, or a
# prefix ending in "-"), what it may change, whether the version files may move)
UPDATE_COMMITS = (
    (re.compile(r"^maintenance: "), (CANDIDATE,), UPDATE_FILES, True),
    # since the full chain (item 5) a security update raises the version too when main's is published
    (re.compile(r"^security: .+ \(cargo update, no AI\)$"), (UPDATE_PREFIX + "security-",),
     ("ike-adblock/Cargo.lock", "docs/THIRD-PARTY.md", "licenses/"), True),
)
# I.K.E.'s wrapper of the engine, which the automatic fix may adapt on a candidate of the engine
WRAPPER_FILES = ("vendor/adblock/__init__.py", "ike/blocker.py")
WRAPPER_RS = re.compile(r"^ike-adblock/src/[A-Za-z0-9_/]+\.rs$")
# what an added line of Rust in the wrapper may not bring without a person
TEST_FILE = re.compile(r"(^|/)(tests?/|conftest\.py$|test_[^/]*\.py$|[^/]*_test\.py$)")
NOT_SHIPPED = ("tools/", "tests/", "docs/", ".github/")
SECURITY_WHY = "an open security finding"
VERDICT = "<!-- automerge-verdict: %s %s -->"     # read back by tools/maintenance-ledger.py


def verified_branch(ref):
    """A branch of the automation whose fully verified pull request merges by itself."""
    return ref in (CANDIDATE, FIX_MAIN) or (ref.startswith(UPDATE_PREFIX) and len(ref) > len(UPDATE_PREFIX)) or \
        (ref.startswith(BUILDER_PREFIX) and bool(_candidates().id_of_branch(ref)))


def _candidates():
    return _tool("update-candidates")


def candidate_id(ref):
    """The full chain's candidate id of the branch (tools/update-candidates.py), or ""."""
    return _candidates().id_of_branch(ref) if ref.startswith((UPDATE_PREFIX, BUILDER_PREFIX)) else ""


def wrapper_problem(f):
    """Why the automatic fix's change of I.K.E.'s wrapper keeps the pull request for a person, or "".
    Rust: no added unsafe code, process, file, network, environment or foreign code; Python: the
    1.1.19 rules of lines and syntax trees (nothing risky the old file did not have)."""
    name = f.get("filename", "")
    if f.get("status") != "modified" or f.get("patch") is None:
        return "%s: not a plain change of the wrapper" % name
    parts = hunks(f["patch"])
    if parts is None:
        return "%s: change not readable" % name
    for _start, _removed, added in parts:
        for line in added:
            if name.endswith(".rs") and rust_risky().search(line):
                return "%s: a line a person must read (%s)" % (name, line.strip()[:80])
            if name.endswith(".py") and PERSON_LINES.search(line):
                return "%s: a line a person must read (%s)" % (name, line.strip()[:80])
    if name.endswith(".py"):
        if "old_source" not in f or "new_source" not in f:
            return "%s: the whole file could not be read" % name
        return tree_problem(name, f["old_source"], f["new_source"])
    return ""


def is_wrapper(name):
    return name in WRAPPER_FILES or bool(WRAPPER_RS.match(name))


def _tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verification_problems(evidence):
    """What keeps the commit from being fully verified (a list; empty: fully verified).

    evidence: {"runs": {"tests.yml", "arch.yml", "security.yml": run or None} (as
    tools/maintenance-ledger.py's run_info reads them), "skips": the skipped tests of its Tests run,
    or None when they could not be read}."""
    tc = _tool("test-categories")
    runs = evidence.get("runs") or {}
    skips = evidence.get("skips")
    rows = tc.verify(tc.CATEGORIES, tc.results_from_runs(runs), skips)
    out = ["%s %s (%s)" % (r["category"], r["state"], r["detail"]) for r in rows if r["state"] != "passed"]
    for s in tc.unexpected_skips(skips):
        out.append("a required test was skipped: %s (%s)" % (s.get("test", "?"), (s.get("reason") or "")[:120]))
    return out


def open_findings(issues, ledger, advisories_passed):
    """The security findings still open (a list of reasons).

    issues: the bot's open issues, each with its "labels"; ledger: tools/maintenance-ledger.py's
    ledger (None: no ledger issue; "unreadable": one that could not be read); advisories_passed: this
    commit's own RustSec check (cargo-deny on its Cargo.lock) passed."""
    out = []
    for issue in issues or ():
        labels = {(x.get("name") if isinstance(x, dict) else x) for x in issue.get("labels") or ()}
        if "sandbox-failed" in labels:
            out.append("the sandbox tests failed on main (issue #%s)" % issue.get("number"))
        elif "rust-advisories" in labels and not advisories_passed:
            out.append("RustSec advisories (issue #%s)" % issue.get("number"))
    if ledger == "unreadable":
        out.append("the maintenance ledger could not be read")
    elif isinstance(ledger, dict):
        for key, e in sorted((ledger.get("entries") or {}).items()):
            if not e.get("security") or e.get("state") == "passed":
                continue
            if e.get("source_host") == "cargo-deny" and advisories_passed:
                continue                     # this commit's own cargo-deny says it is free of it
            out.append("%s (%s in the maintenance ledger)" % (key, e.get("state")))
    return out


def _on(ref, branches):
    return any(ref == b or (b.endswith("-") and ref.startswith(b)) for b in branches)


def chain_commit_problem(ref, first, files):
    """None when the commit is not one of the full chain's own tools; else why it keeps the pull
    request for a person, or "" (an update, a CI pin, the PKGBUILD's dependencies)."""
    uc = _candidates()
    cid = candidate_id(ref)
    if uc.UPDATE_COMMIT.match(first):
        return uc.commit_problem(cid, first, files) if cid else "an update commit on another branch"
    m = _tool("ci-pins").COMMIT.match(first)
    if m:
        if cid != m.group(1) or not ref.startswith(UPDATE_PREFIX):
            return "a CI pin's commit on another branch than its own (%s)" % first[:60]
        bad = [n for n in files if n and not n.startswith((".github/workflows/", ".github/actions/"))]
        return "%s: the CI pin's commit may change only the workflows" % bad[0] if bad else ""
    if _tool("pkgbuild-sync").COMMIT.match(first):
        if cid != "pkgbuild":
            return "a PKGBUILD commit on another branch than automation/update/pkgbuild"
        bad = [n for n in files if n and n not in VERSION_FILES]
        return "%s: the PKGBUILD's commit may change only the PKGBUILD and the version" % bad[0] if bad else ""
    return None


def commit_problem(ref, commits):
    """Why the commits of the candidate or of an update keep it for a person, or ""."""
    if not commits:
        return "no commits"
    for c in commits:
        msg = (c.get("commit") or {}).get("message") or ""
        first = msg.split("\n", 1)[0]
        if TRIAL.search(first):
            return "a trial"
        if AUTOFIX_COMMIT.match(msg):
            continue
        if c.get("files") is None:
            return "the files of a commit could not be read (%s)" % first[:60]
        why = chain_commit_problem(ref, first, c["files"])
        if why is not None:
            if why:
                return why
            continue
        rule = [u for u in UPDATE_COMMITS if u[0].match(first) and _on(ref, u[1])]
        if not rule:
            return "a commit the automation did not write (%s)" % first[:60]
        if c.get("files") is None:
            return "the files of a commit could not be read (%s)" % first[:60]
        _rx, _branches, allowed, version = rule[0]
        for name in c["files"]:
            if not (version and name in VERSION_FILES) and not name.startswith(allowed):
                return "%s: the update's commit may not change it" % name
    return ""


def origins(commits):
    """{file: {"update", "autofix"}}: which of the branch's commits changed each file."""
    out = {}
    for c in commits:
        msg = (c.get("commit") or {}).get("message") or ""
        kind = "autofix" if AUTOFIX_COMMIT.match(msg) else "update"
        for name in c.get("files") or ():
            out.setdefault(name, set()).add(kind)
    return out


def verified_file_problem(f, by, repo, ref="", tags=None, sha_of=None):
    """Why a file of the candidate or of an update keeps it for a person, or ""."""
    name = f.get("filename", "")
    cid = candidate_id(ref)
    if not by:
        return "%s: no commit of the branch accounts for it" % name
    if by == {"update"}:
        if f.get("status") in ("renamed", "copied") or f.get("previous_filename"):
            return "%s: renamed" % name
        if f.get("status") == "removed" and not name.startswith("licenses/"):
            return "%s: removed" % name
        if name == "PKGBUILD" and cid == "pkgbuild":
            # tools/pkgbuild-sync.py's rule: depends, optdepends and the version only
            if "old_source" not in f or "new_source" not in f:
                return "%s: the whole file could not be read" % name
            why = _tool("pkgbuild-sync").problem(f["old_source"], f["new_source"])
            return "%s: %s" % (name, why) if why else ""
        if name in VERSION_FILES:
            if f.get("patch") is None:
                return "%s: change not readable" % name
            return version_problem(name, f["patch"], repo)
        if name.startswith(".github/") and cid.startswith("ci-"):
            # tools/ci-pins.py's own edit: one pin per line, a release of the same action (git ls-remote)
            if f.get("status") != "modified" or "old_source" not in f or "new_source" not in f:
                return "%s: the whole workflow could not be read" % name
            ci = _tool("ci-pins")
            why = ci.verify_change(cid, f["old_source"], f["new_source"], **({"tags": tags} if tags else {}))
            return "%s: %s" % (name, why) if why else ""
        own = _candidates().spec(cid)["files"] if cid and _candidates().spec(cid) else ()
        mf = _tool("component-manifest")
        if name == mf.FILE and name in own:
            # a plain download of the component manifest: only its entry's version and checksums
            if "old_source" not in f or "new_source" not in f or sha_of is None:
                return "%s: the whole manifest could not be read" % name
            why = mf.update_problem(cid, f["old_source"], f["new_source"], sha_of)
            return "%s: %s" % (name, why) if why else ""
        if not name.startswith(UPDATE_FILES + own):
            return "%s: not a file an update changes" % name
        return ""
    if by == {"autofix"}:
        # an AI's file of AUTOMAT's simple chain is judged by simple_requirements (decide skips it)
        return "%s: an AI's change that AUTOMAT's simple chain did not write" % name
    if by == {"update", "autofix"} and is_wrapper(name) and _candidates().wrapper_allowed(ref):
        # item 2: the engine's own file the update moved (ENGINE_VERSION in lib.rs) adapted by the fix
        return wrapper_problem(f) or (protected_problem(f) if "new_source" in f else "")
    return "%s: changed by the update and by the automatic fix" % name


# --- the refresh of a verified candidate behind main (2026-11-22) ---------------------------------

REFRESH = re.compile(r"^refresh: main ([0-9a-f]{40}) into (automation/[A-Za-z0-9._/-]{1,120}?)"
                     r"(, version as main's)?(, conflicts as main's)? \(tools/automerge\.py, no AI\)$")
# GitHub's own "Update branch" (2026-11-27): Claude brings a candidate behind main up to date when a shared step
# was fixed (docs/automat/JAMS.md, jam 4). Accepted exactly like the refresh: two parents, the second a commit of
# main, and the tree refreshed_tree computes again from them with nothing resolved otherwise (a merge GitHub
# resolved in another way than this file would is refused, as before).
UPDATE_BRANCH = re.compile(r"^Merge branch 'main' into (automation/[A-Za-z0-9._/-]{1,120})$")


def is_refresh(first_line):
    """True for the refresh's own commit or GitHub's "Update branch" of a candidate (both judged by refresh_problem)."""
    return bool(REFRESH.match(first_line or "") or UPDATE_BRANCH.match(first_line or ""))


BOT_NAME, BOT_MAIL = "github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com"


def _first(c):
    return ((c.get("commit") or {}).get("message") or "").split("\n", 1)[0]


def version_in(text):
    m = re.search(r'^__version__ = "(\d+\.\d+\.\d+)"$', text or "", re.M)
    return m.group(1) if m else ""


def _git(cwd, *args, data=None, env=None, check=True):
    """git in cwd (bytes in and out); RuntimeError when it fails and check is set."""
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, input=data, env=env)
    if check and out.returncode:
        raise RuntimeError("git %s: %s" % (" ".join(args[:2]), out.stderr.decode("utf-8", "replace").strip()[:300]))
    return out


def _out(cwd, *args, **kw):
    return _git(cwd, *args, **kw).stdout.decode("utf-8").strip()


def _show(cwd, rev, path):
    """The file at a commit (text), or None when it is not there."""
    out = _git(cwd, "show", "%s:%s" % (rev, path), check=False)
    return out.stdout.decode("utf-8") if out.returncode == 0 else None


def changelog_union(base, ours, theirs, version, own=""):
    """(text, why): main's CHANGELOG.md (theirs) with the candidate's new bullet lines (ours against
    base) added at the end of its "## version" section, as tools/prepare-maintenance.py adds to an
    unpublished version: one heading, the union of the bullet lines, no duplicates, main's first.
    ("", why) when the candidate changes more than new bullet lines of that version, or main's first
    section is not that version."""
    import difflib
    old, new = base.split("\n"), ours.split("\n")
    added = []
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag != "insert":
            return "", "CHANGELOG.md: the candidate changes more than new lines"
        added += new[j1:j2]
    heading = "## %s" % version
    bullets = []
    for line in added:
        if line.startswith("- "):
            if line not in bullets:
                bullets.append(line)
        elif line.strip() and line != heading and not (own and line == "## %s" % own):
            # (own: the candidate's own raise, made before main was raised further: its lines move
            # into main's unpublished version, 2026-11-22)
            return "", "CHANGELOG.md: the candidate adds more than bullet lines of %s (%s)" % (version, line[:60])
    top = "# Changelog\n"
    if not theirs.startswith(top) or theirs.split("\n").count(heading) != 1:
        return "", "CHANGELOG.md: main's has no single %s section" % heading
    rest = theirs[len(top):].lstrip("\n")
    if not rest.startswith(heading + "\n"):
        return "", "CHANGELOG.md: main's first section is not %s" % version
    tail = rest[len(heading) + 1:]
    following = re.search(r"^## ", tail, re.M)
    end = following.start() if following else len(tail)
    section = tail[:end].rstrip()
    more = [x for x in bullets if x not in section.split("\n")]
    if not more:
        return theirs, ""
    return top + "\n" + heading + "\n" + section + "\n" + "\n".join(more) + "\n\n" + tail[end:].lstrip("\n"), ""


def refreshed_tree(ours, theirs, cwd=ROOT, reset=False, reversion=False):
    """(tree, why): main (theirs) merged into the candidate (ours) by git, CHANGELOG.md resolved by
    changelog_union when both changed it, a conflicting version file taken from main when main's
    version is the candidate's own; ("", why) for any other conflict. Since 2026-11-22 nothing is
    parked: reversion ("version as main's": a candidate that raised another version than main's
    unpublished one) takes the version files from main and moves the candidate's CHANGELOG lines
    under main's version; reset ("conflicts as main's") takes every other file in conflict from main:
    the candidate's tests run again on it, and the automatic fix goes on from there."""
    out = _git(cwd, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", ours, theirs, check=False)
    if out.returncode not in (0, 1):
        return "", "main could not be merged in: %s" % out.stderr.decode("utf-8", "replace").strip()[:200]
    parts = out.stdout.decode("utf-8").split("\0")
    tree, conflicted = parts[0].strip(), sorted({p for p in parts[1:] if p})
    base = _out(cwd, "merge-base", ours, theirs)
    mine, mains = version_in(_show(cwd, ours, "ike/__init__.py")), version_in(_show(cwd, theirs, "ike/__init__.py"))
    blobs, texts = {}, {}
    logs = [_show(cwd, c, "CHANGELOG.md") for c in (base, ours, theirs)]
    if None not in logs and logs[1] != logs[0] and logs[2] != logs[0] and logs[1] != logs[2]:
        # both added to it: always the union (a clean text merge could keep two headings of one version)
        if mine != mains and not reversion:
            return "", "CHANGELOG.md: the candidate's version %s is not main's %s" % (mine or "-", mains or "-")
        text, why = changelog_union(*logs, mains, own=mine if mine != mains else "")
        if why:
            return "", why
        texts["CHANGELOG.md"] = text
    elif reversion and mine != mains and mains and None not in logs and logs[1] != logs[0]:
        # only the candidate added to it: its lines move under main's version all the same
        text, why = changelog_union(logs[0], logs[1], logs[2], mains, own=mine)
        if why:
            return "", why
        texts["CHANGELOG.md"] = text
    if reversion and mine != mains and mains:
        for name in VERSION_LINES:               # the version files are main's, in conflict or not
            blob = _git(cwd, "rev-parse", "-q", "--verify", "%s:%s" % (theirs, name), check=False)
            if blob.returncode == 0:
                blobs[name] = blob.stdout.decode().strip()
    for name in conflicted:
        if name in texts:
            continue
        if name in blobs:
            continue
        if (name in VERSION_LINES and mine and mine == mains) or reset:
            blob = _git(cwd, "rev-parse", "-q", "--verify", "%s:%s" % (theirs, name), check=False)
            if blob.returncode == 0:
                blobs[name] = blob.stdout.decode().strip()
                continue
        return "", "%s: %s" % (name, CONFLICT)
    if not blobs and not texts:
        return tree, ""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        _git(cwd, "read-tree", tree, env=env)
        for name, text in sorted(texts.items()):
            blobs[name] = _out(cwd, "hash-object", "-w", "--stdin", data=text.encode("utf-8"))
        for name, blob in sorted(blobs.items()):
            _git(cwd, "update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, name), env=env)
        return _out(cwd, "write-tree", env=env), ""


CONFLICT = "a conflict with main"


def make_refresh(ref, head, main_sha, cwd=ROOT, reset=False, reversion=False):
    """(commit, why): the refresh commit of the candidate's head with main merged in (not pushed)."""
    tree, why = refreshed_tree(head, main_sha, cwd, reset, reversion)
    if why:
        return "", why
    message = ("refresh: main %s into %s%s (tools/automerge.py, no AI)\n\nThe candidate was behind main: "
               "main merged in, CHANGELOG.md and the version files resolved as decided%s; its tests run again.\n"
               % (main_sha, ref, (", version as main's" if reversion else "") +
                  (", conflicts as main's" if reset else ""),
                  ", every other file in conflict taken from main" if reset else ""))
    env = dict(os.environ, GIT_AUTHOR_NAME=BOT_NAME, GIT_AUTHOR_EMAIL=BOT_MAIL, GIT_COMMITTER_NAME=BOT_NAME,
               GIT_COMMITTER_EMAIL=BOT_MAIL)
    return _out(cwd, "commit-tree", tree, "-p", head, "-p", main_sha, data=message.encode("utf-8"), env=env), ""


def refresh_problem(sha, ref, cwd=ROOT, main_ref="origin/main"):
    """"" when the commit is exactly the refresh of this branch: its own message, two parents (the
    branch's commit, then a commit of main it names), and the tree refreshed_tree computes again from
    them; else why it is not (a disguised one: more changes, one parent, a main that is not main's)."""
    try:
        first = _out(cwd, "log", "-1", "--format=%s", sha)
        m = REFRESH.match(first)
        github = UPDATE_BRANCH.match(first) if not m else None
        if not (m and m.group(2) == ref) and not (github and github.group(1) == ref):
            return "not the refresh commit of %s" % ref
        parents = _out(cwd, "rev-list", "--parents", "-n", "1", sha).split()[1:]
        if len(parents) != 2:
            return "not a merge of the branch and main"
        if m and parents[1] != m.group(1):
            return "its second parent is not the main it names"
        if _git(cwd, "merge-base", "--is-ancestor", parents[1], main_ref, check=False).returncode:
            return "the main it names is not in main"
        tree, why = refreshed_tree(parents[0], parents[1], cwd, reset=bool(m and m.group(4)),
                                   reversion=bool(m and m.group(3)))
        if why:
            return why
        if tree != _out(cwd, "rev-parse", "%s^{tree}" % sha):
            return "more than main merged in with the CHANGELOG and version resolutions"
        return ""
    except (RuntimeError, ValueError) as e:
        return "the refresh commit could not be read (%s)" % str(e)[:120]


# the filter lists' recorded evidence the workflow itself writes (tools/filter-lists.py RECORDED_DIR;
# never an AI: tools/automat-rules.py refuses tests/): a NEW file there is not a test change
RECORDED_DIR = "tests/data/lists-recorded/"


def recorded_evidence(f):
    """A file the pull request adds under tests/data/lists-recorded/ (2026-11-22, #111); a change,
    removal or rename there is still a test file changed, for a person."""
    name = f.get("filename") or ""
    return f.get("status") == "added" and not f.get("previous_filename") and name.startswith(RECORDED_DIR) \
        and name.endswith(".txt") and "/../" not in "/" + name + "/" and name.count("/") == RECORDED_DIR.count("/")


def target_version(files):
    """The version the pull request sets in ike/__init__.py, or "" when it does not move it."""
    for f in files:
        if f.get("filename") == "ike/__init__.py":
            for _start, _removed, added in hunks(f.get("patch")) or ():
                for line in added:
                    if version_in(line):
                        return version_in(line)
    return ""


def next_version(version):
    major, minor, patch = version.split(".")
    return "%s.%s.%d" % (major, minor, int(patch) + 1)


def version_rule(files, main_version, published):
    """Why the pull request's version does not fit main's, or "" (2026-11-22, the owner's decision:
    several verified merges go into the same unpublished version, never a second raise on top).

    main's version published: a pull request that ships raises it to the next one; not published: a
    raise, if any, is to main's own version (a candidate made before main was raised), and nothing
    more. The CHANGELOG headings it adds name that same version."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", main_version or ""):
        return "main's version could not be read"
    target = target_version(files)
    if published and target and target != next_version(main_version):
        return "main's version %s is published already: the version must be raised to %s, not %s" % (
            main_version, next_version(main_version), target)
    if not published and target and target != main_version:
        return ("a second version raise: main's %s is not published yet and the pull request sets %s; "
                "it goes into %s, signed first (M9)" % (main_version, target, main_version))
    version = target or ("" if published else main_version)
    for f in files:
        if f.get("filename") == "CHANGELOG.md":
            for _start, _removed, added in hunks(f.get("patch")) or ():
                for line in added:
                    if line.startswith("## ") and line != "## %s" % version:
                        return "CHANGELOG.md: a heading of another version (%s; main's is %s)" % (
                            line[3:40], main_version)
    return ""


def decide(repo, pr, commits, files, checks, published=False, evidence=None,
           findings=(), protected=None, tags=None, main_version=None, sha_of=None):
    """("merge", "") for a fully verified pull request of the automation, ("wait", why) while its checks
    run, or ("person", why). main_version: main's version (version_rule); None only where a test of other
    rules leaves it out. A refresh commit counts only with its "refresh" verdict "" (refresh_problem)."""
    head = pr.get("head") or {}
    ref = head.get("ref", "")
    why = _pr_problem(repo, pr, head, ref)
    if why:
        return "person", why
    # the refresh: main merged into the branch, checked again from git; the rest judges the others
    refreshes = [c for c in commits if is_refresh(_first(c))]
    for c in refreshes:
        if c.get("refresh") != "":
            return "person", "a refresh commit that is not main merged in as decided: %s" % (
                c.get("refresh") or "not checked")
    commits = [c for c in commits if c not in refreshes]
    messages = [((c.get("commit") or {}).get("message") or "") for c in commits]
    why = _messages_problem(ref, messages) or ("no files, or too many to read" if not files or len(files) >= 100
                                                else "")
    if why:
        return "person", why
    if protected is None:
        protected = FORBIDDEN_FILES
    # AUTOMAT's simple chain (2026-12-02): its AI's files are judged by the same rules as its quick check
    # (simple_requirements: tools/automat-rules.py and fix-guard's danger_problems), never by the rules of the
    # old fix, which refused at the merge what the quick check had accepted after the whole tests had run
    simple = bool(ai_commits(commits)) and all(
        SIMPLE_CHAIN in ((c.get("commit") or {}).get("message") or "") for c in ai_commits(commits))
    why = _files_problem(files, commits, messages, ref, protected, simple)
    if not why and ref == FIX_MAIN:
        why = _fix_main_problem(files, repo, simple, published)
    elif not why:
        why = _branch_problem(files, commits, repo, ref, simple, published, tags, sha_of)
    if not why and main_version is not None:
        # since 2026-11-22 several verified merges share one unpublished version (M9 dropped for them)
        why = version_rule(files, main_version, published)
    if why:
        return "person", why
    found = _checks_verdict(checks, ref)
    if found:
        return found
    if evidence is None:
        return "wait", NO_EVIDENCE
    problems = verification_problems(evidence)
    if problems:
        return "person", "not fully verified: %s" % "; ".join(problems[:6])
    if findings:
        return "person", "%s: %s" % (SECURITY_WHY, "; ".join(list(findings)[:6]))
    return "merge", ""


def _pr_problem(repo, pr, head, ref):
    """Why this is not an open pull request of the automation into main, or ""."""
    if pr.get("state") != "open" or (pr.get("base") or {}).get("ref") != "main":
        return "not an open pull request into main"
    if (head.get("repo") or {}).get("full_name") != repo:
        return "not a branch of this repository"
    if not verified_branch(ref):
        return "not a pull request of the automation"
    return ""


def _messages_problem(ref, messages):
    """Why these commits are not the automation's own (none, a trial, a commit the fix did not write), or ""."""
    if not messages:
        return "no commits"
    if ref == FIX_MAIN and not all(AUTOFIX_COMMIT.match(m) for m in messages):
        return "a commit the automatic fix did not write (a trial?)"
    if any(TRIAL.search(m.split("\n", 1)[0]) for m in messages) or \
            (ref != CANDIDATE and any(m.startswith("maintenance:") for m in messages)):
        return "a trial or a maintenance candidate"
    return ""


def _simple_file(name, simple, ref, whose, commits):
    """Whether AUTOMAT's simple chain wrote this file, for an error it found there (its own rules judge it)."""
    if not simple or (ref != FIX_MAIN and whose.get(name) != {"autofix"}):
        return False
    return found_there(name, commits)


def _files_problem(files, commits, messages, ref, protected, simple):
    """No test file changed or removed, no protected file, no workflow (the owner's rule): why not, or ""."""
    cid = candidate_id(ref)
    own = (_candidates().spec(cid) or {}).get("files", ()) if cid else ()
    # the CI pins' candidate: its workflow edits are judged below, line by line (tools/ci-pins.py)
    ci_branch = cid.startswith("ci-") and ref.startswith(UPDATE_PREFIX) and all(
        _tool("ci-pins").COMMIT.match(m.split("\n", 1)[0]) for m in messages)
    whose = origins(commits)
    for f in files:
        for n in (f.get("filename", ""), f.get("previous_filename") or ""):
            if n and TEST_FILE.search(n) and not recorded_evidence(f) and not ai_test(f, commits, ref):
                return "%s: a test file changed or removed" % n
            if n.startswith(".github/") and not ci_branch:
                return "%s: a workflow" % n
            if n in protected and n not in VERSION_FILES and not (ref == CANDIDATE and n.startswith(UPDATE_FILES)) \
                    and not (own and n.startswith(own)) \
                    and not (_simple_file(n, simple, ref, whose, commits) and found_mark(n)):
                return "%s: a protected file" % n
    return ""


def _fix_main_problem(files, repo, simple, published):
    """The automatic fix of main: its version lines, its AI's files from the simple chain only, and a version
    raised when main's is published; why not, or ""."""
    for f in files:
        if recorded_evidence(f):
            continue                         # the workflow's own recorded rules (a lists fix of main's branch)
        name = f.get("filename", "")
        if name in VERSION_LINES or name == "CHANGELOG.md":
            why = version_problem(name, f["patch"], repo) if f.get("patch") is not None \
                else "%s: change not readable" % name
        elif not simple:
            why = "%s: an AI's change that AUTOMAT's simple chain did not write" % name
        else:
            continue                         # the simple chain's own rules (simple_requirements)
        if why:
            return why
    if published and not any(f.get("filename") == "ike/__init__.py" for f in files):
        # the fix would never reach users: the version must be raised (M5)
        return "main's version is published already: the version must be raised"
    return ""


def _branch_problem(files, commits, repo, ref, simple, published, tags, sha_of):
    """A candidate's branch: its commits, each file by who wrote it, and a version raised when main's is
    published and something shipped changes; why not, or ""."""
    why = commit_problem(ref, commits)
    if why:
        return why
    by = origins(commits)
    for f in files:
        if recorded_evidence(f) and by.get(f.get("filename", "")) == {"autofix"}:
            continue                         # the recorded rules the workflow wrote with the AI's commit
        if _simple_file(f.get("filename", ""), simple, ref, by, commits):
            continue                         # the simple chain's own rules (simple_requirements)
        why = verified_file_problem(f, by.get(f.get("filename", "")), repo, ref, tags, sha_of)
        if why:
            return why
    names = [f.get("filename", "") for f in files]
    if published and "ike/__init__.py" not in names and any(not n.startswith(NOT_SHIPPED) for n in names):
        return "main's version is published already: the version must be raised"
    return ""


def _checks_verdict(checks, ref):
    """("wait", why) while a check runs or has not run, ("person", why) when one did not pass, or None when
    every check the merge needs passed."""
    names = {}
    for c in checks:
        if c.get("name") in OWN_JOBS or (c.get("name") or "").split(" / ")[-1] in OWN_JOBS:
            continue                             # the automation's own reporting jobs (N7), also when called
        if c.get("status") != "completed":
            return "wait", "a check is still running: %s" % c.get("name")
        if c.get("conclusion") in BAD_CONCLUSIONS:
            return "person", "the check %s did not pass" % c.get("name")
        names[c.get("name")] = c.get("conclusion")
    need = list(VERIFIED_CHECKS)
    if ref.startswith(ARCH_TESTING_PREFIX):
        # WP10 (b): a fix for Arch's testing packages merges only when it passes on stable and testing
        testing = [n for n in names if n.startswith(ARCH_TESTING_CHECK)]
        if not testing:
            return "wait", "the check %s has not run on this commit yet" % ARCH_TESTING_CHECK
        need += testing
    for n in need:
        if n not in names:
            return "wait", "the check %s has not run on this commit yet" % n
        if names[n] != "success":
            return "person", "the check %s did not pass (%s)" % (n, names[n])
    return None


# --- the full automation (2026-11-22): what a commit of an AI needs, and what happens next ----------

NO_REVIEW = "the AI review has not run on this commit yet"
NO_REGRESSION = "no-regression"            # tools/test-categories.py: the differential check "Nothing gets worse"
REJECTED = "the AI reviewers rejected the fix"


NO_REGRESSION_AT = ("tests.yml", "tests", "Nothing gets worse")     # where tests.yml runs it
NO_ANSWER = "the AI reviewers have not answered yet"
REVIEW_AGAIN_HOURS = 6

def _hours_since(stamp):
    import datetime
    try:
        then = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return 10 ** 6
    return (datetime.datetime.now(datetime.timezone.utc) - then).total_seconds() / 3600


def step_result(evidence, where):
    """The conclusion of a step (or of a job, step None) of a run of the commit, or ""."""
    workflow, job, step = where
    run = ((evidence or {}).get("runs") or {}).get(workflow) or {}
    j = (run.get("jobs") or {}).get(job) or {}
    return ((j.get("steps") or {}).get(step) if step else j.get("conclusion")) or ""


def no_regression(evidence):
    """(state, detail) of the differential check on the commit: "passed", "failed" or "not verified"
    (not run there, skipped, still running, or not in main yet). Read at the place
    tools/test-categories.py gives the category, else at the step of tests.yml."""
    where = (_tool("test-categories").CATEGORIES.get(NO_REGRESSION) or (None, NO_REGRESSION_AT))[1]
    result = step_result(evidence, where)
    if result == "success":
        return "passed", "the step passed"
    if result in ("failure", "timed_out"):
        return "failed", "the step failed"
    return "not verified", ("the step \"%s\" has no result on this commit%s" % (
        where[2] or where[1], ": " + result if result else ""))


def ai_commits(commits):
    return [c for c in commits if AUTOFIX_COMMIT.match((c.get("commit") or {}).get("message") or "")]


def ai_files(ref, commits, files):
    """The files of the pull request an AI commit changed (on the automatic fix's own branch: all)."""
    if ref == FIX_MAIN or any(c.get("files") is None for c in ai_commits(commits)):
        return [f for f in files]
    names = {n for c in ai_commits(commits) for n in c.get("files") or ()}
    return [f for f in files if f.get("filename") in names]


def ai_requirements(pr, commits, files, evidence, review):
    """("merge", "") when the pull request has no AI commit; for AI commits of AUTOMAT's simple chain what
    it asks (simple_requirements); an AI commit of any other kind is a person's ("person", why)."""
    head = pr.get("head") or {}
    ref, sha = head.get("ref", ""), head.get("sha", "")
    commits = [c for c in commits if not is_refresh(_first(c))]
    if not ai_commits(commits):
        return "merge", ""
    if all(SIMPLE_CHAIN in ((c.get("commit") or {}).get("message") or "") for c in ai_commits(commits)):
        return simple_requirements(ref, sha, commits, files, evidence, review)
    return "person", "an AI commit that AUTOMAT's simple chain did not write"


# AUTOMAT's simple chain (the owner, 2026-12-01: "the tests are the judge; a light review, not too strict"): an AI
# commit written by automat-fix.yml carries this line (the workflow writes the message, never the AI)
SIMPLE_CHAIN = "Chain: AUTOMAT's simple chain"
SIMPLE_YOUTUBE = "YouTube: AUTOMAT found the error there"


def found_mark(name):
    """The line the simple chain's workflow writes in a commit that changes this file, when the file may change
    only where AUTOMAT found the error (tools/automat-rules.py rules 2 and 7); "" for any other file."""
    rules = _tool("automat-rules")
    return SIMPLE_YOUTUBE if name in rules.YOUTUBE else rules.OWN_FOUND if rules.own_tool(name) else ""


def found_there(name, commits):
    """Whether every commit that touches this file says AUTOMAT found the error there, and one at least does
    (always, for a file that needs no such line)."""
    mark = found_mark(name)
    said = [mark in ((c.get("commit") or {}).get("message") or "") for c in commits if name in (c.get("files") or ())]
    return not mark or (bool(said) and all(said))
SIMPLE_REVIEWS = 1


def ai_added(f, commits):
    """A file an AI added in AUTOMAT's simple chain (tools/automat-rules.py rules 4 and 5): added, never renamed,
    and only the simple chain's commits touch it."""
    name = f.get("filename", "")
    if f.get("status") != "added" or f.get("previous_filename"):
        return False
    touching = [c for c in commits if name in (c.get("files") or ())]
    return bool(touching) and all(SIMPLE_CHAIN in ((c.get("commit") or {}).get("message") or "") for c in touching)


def ai_added_test(f, commits):
    """A new test an AI added in AUTOMAT's simple chain (rule 4: one new file tests/test_ai_<name>.py, proved
    there to fail without the fix and pass with it). Every other test file is still a person's."""
    return bool(_tool("automat-rules").ADDED_TEST.match(f.get("filename", ""))) and ai_added(f, commits)


def ai_adapted_test(f, commits, ref):
    """A test an AI adapted to a real update in AUTOMAT's simple chain (tools/automat-rules.py rule 6): changed,
    never renamed, on the branch of an update, and every commit of the branch that touches it is the simple
    chain's and names it (ADAPTED, written by the workflow). The review of that commit and the signing notice
    then judge the change itself."""
    rules, name = _tool("automat-rules"), f.get("filename", "")
    if f.get("status") != "modified" or f.get("previous_filename") or not rules.adaptable(ref, [name]):
        return False
    touching = [(c.get("commit") or {}).get("message") or "" for c in commits if name in (c.get("files") or ())]
    return bool(touching) and all(SIMPLE_CHAIN in m and name in rules.adapted_in(m) for m in touching)


def ai_test(f, commits, ref):
    """A test file the simple chain's AI may have touched: its one new test, or a test adapted to an update."""
    return ai_added_test(f, commits) or ai_adapted_test(f, commits, ref)


def simple_requirements(ref, sha, commits, files, evidence, review):
    """The simple chain's gate: AUTOMAT's simple rules on the AI's files (tools/automat-rules.py), "Nothing gets
    worse" passed (a test like the others), one approving review of this commit by another provider than the
    author's. The rest was judged by the tests themselves (decide: every check of the commit, no test changed)."""
    rules = _tool("automat-rules")
    mine = [f for f in ai_files(ref, commits, files) if f.get("filename") not in VERSION_FILES
            and not recorded_evidence(f)]
    bad = []
    for f in mine:
        name = f.get("filename", "")
        added = ai_added(f, commits)
        there = found_there(name, ai_commits(commits))
        why = rules.allowed_path(name, youtube=there, own=there, new=added,
                                 adapt=(name,) if ai_adapted_test(f, commits, ref) else ())
        if why:
            bad.append("%s: %s" % (name, why))
        elif f.get("status") not in (None, "", "modified") and not added:
            bad.append("%s: a file %s (only changes of existing files, and new files of the AI's own)" % (
                name, f.get("status")))
        elif not name.startswith("tests/") and name not in rules.BUILDERS:
            # nothing dangerous in the AI's whole change (fix-guard danger_problems, as the quick check judged it)
            if "new_source" not in f or ("old_source" not in f and f.get("status") != "added"):
                bad.append("%s: the whole file could not be read" % name)
            else:
                bad += _fix_guard().danger_problems(name, f.get("old_source", ""), f["new_source"])
    if bad:
        return "person", "AUTOMAT's simple rules refuse the AI's change: %s" % bad[0]
    state, detail = no_regression(evidence)
    if state != "passed":
        return ("person" if state == "failed" else "wait"), (
            "%s %s (%s): an AI's change needs the differential check \"Nothing gets worse\"" % (
                NO_REGRESSION, state, detail))
    if review is None or not isinstance(review.get("result"), dict) or review["result"].get("sha") != sha:
        return "wait", NO_REVIEW
    result = review["result"]
    if result.get("verdict") == "reject":
        said = "; ".join("%s: %s" % (r.get("provider"), "; ".join(r.get("reasons") or [])[:300])
                         for r in result.get("reviews") or [] if r.get("verdict") == "reject")
        return "person", "%s: %s" % (REJECTED, said[:600] or "no reason given")
    if result.get("verdict") != "approve":
        return "wait", "%s (%s): asked again later" % (NO_ANSWER, str(result.get("why"))[:200])
    rv = _tool("ai-review")
    why = rv.problem(result, sha, rv.authors(commits)[0], SIMPLE_REVIEWS, floor=SIMPLE_REVIEWS)
    if why:
        return "person", "the AI review of this commit does not count: %s" % why
    if not review.get("status"):
        return "wait", "the status ai-review of the workflow is not on this commit yet"
    return "merge", ""


DRILL_WHY = "an AUTOMAT drill: everything holds and it would merge, but a drill never does"


def drill(pr, files=()):
    """An AUTOMAT drill's pull request (tools/automat-drill.py): never merged."""
    return _tool("automat-drill").is_drill_pr(pr, files)


def judge(repo, pr, commits, files, checks, review=None, **kw):
    """The verdict main() acts on: decide(), then what a commit of an AI needs (ai_requirements). A
    drill that would merge is "drill" instead: it never merges."""
    kind, why = decide(repo, pr, commits, files, checks, **kw)
    if why.startswith(RAISE_WHY) and drill(pr, files):
        # a drill held only by main's published version: a real fix raises it, a drill never merges, and the
        # refusal never goes to the AIs, which may not change it (2026-12-03). Everything else is judged as for
        # any fix, its checks first: decide() says the version before the checks, and after 1.1.43 was signed
        # the Rust drill was called complete at 06:22 while its tests ran until 06:37 (2026-12-04)
        kind, why = decide(repo, pr, commits, files, checks, **dict(kw, published=False))
    if kind == "merge":
        kind, why = ai_requirements(pr, commits, files, kw.get("evidence"), review)
    if kind == "merge" and drill(pr, files):
        return "drill", DRILL_WHY
    return kind, why


# what happens to a pull request that is not merged (never "a person looks", never closed):
#   blocked   an open security finding: it stays blocked and the owner is told (the owner's own rule)
#   fix       the automatic fix tries again with this reason (its attempts of the day, again tomorrow)
#   rebuild   the daily maintenance rebuilds the candidate from main (its update applied again)
#   refresh   main merged in, the version files and CHANGELOG moved to main's unpublished version
#   checks    the daily check starts its Tests, Security and Arch Linux again
#   judge     nothing to start: the daily check judges it again (a trial, a person's commit)
NEXT = {
    "blocked": "resta bloccata finché l'avviso di sicurezza è aperto",
    "fix": "la correzione automatica riprova partendo da questo motivo (i tentativi di oggi, poi di nuovo domani, "
           "con un altro assistente gratuito per primo)",
    "rebuild": "la manutenzione giornaliera ricostruisce questo candidato da `main`",
    "refresh": "`main` viene unito nel ramo e la versione portata a quella di `main`; poi ripartono i test",
    "checks": "il controllo giornaliero fa ripartire test, Security e Arch Linux su questo ramo",
    "judge": "il controllo giornaliero la valuta di nuovo ogni giorno",
}
NEXT_MARK = "<!-- automerge-next: %s -->"
NEXT_RE = re.compile(r"<!-- automerge-next: (blocked|fix|rebuild|refresh|checks|judge) -->")
VERSION_WHY = ("a second version raise", "CHANGELOG.md: a heading of another version", "CHANGELOG.md: more than")
RAISE_WHY = "main's version is published already"
FOREIGN_WHY = ("a trial", "a commit the automation did not write", "a commit the automatic fix did not write",
               "not an open pull request", "not a branch of this repository", "not a pull request of the automation",
               "no commits", "no files, or too many to read")
CHECK_WHY = ("not fully verified", "the check ", NO_REGRESSION)


def rebuilt_daily(ref):
    """The daily maintenance makes this branch again from main (a candidate per component, or the combined one)."""
    return ref == CANDIDATE or (ref.startswith(UPDATE_PREFIX) and bool(candidate_id(ref))
                                and not ref.startswith(ARCH_TESTING_PREFIX)
                                and not _tool("automat-drill").is_drill_branch(ref))


def next_step(why, ref, has_ai):
    """What happens next to a pull request the judge did not merge (a key of NEXT)."""
    if why.startswith(SECURITY_WHY):
        return "blocked"
    if why.startswith(FOREIGN_WHY):
        return "judge"
    if why.startswith(VERSION_WHY) or "the version jumps" in why or "more than the version" in why:
        return "refresh"
    if why.startswith(RAISE_WHY):
        return "rebuild" if rebuilt_daily(ref) else "fix"
    if why.startswith(CHECK_WHY):
        return "checks"
    if has_ai:
        return "fix"                             # the static guard, the reviewers, a file rule of the AI's change
    return "rebuild" if rebuilt_daily(ref) else "judge"


def gh(*args, data=None):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, input=data)
    if out.returncode:
        raise RuntimeError("gh %s: %s" % (" ".join(args[:3]), out.stderr.strip()[:300]))
    return out.stdout


def api(path):
    return json.loads(gh("api", path))


def version_of_main():
    m = re.search(r'^__version__ = "([^"]+)"', (ROOT / "ike" / "__init__.py").read_text("utf-8"), re.M)
    return m.group(1) if m else ""


def file_at(repo, path, ref):
    import base64
    data = api("repos/%s/contents/%s?ref=%s" % (repo, path, ref))
    return base64.b64decode(data["content"]).decode("utf-8")


def released(repo, tag):
    try:
        gh("release", "view", tag, "--repo", repo, "--json", "tagName")
        return True
    except RuntimeError:
        return False


MARK = "<!-- automerge: left for a person -->"
BOT = "github-actions[bot]"
NO_EVIDENCE = "the results of its checks could not be read"


# main's protection asks for the check "tests" of the pull request itself; a pull request the workflow's
# own token pushed has only dispatched runs (its pull_request runs wait for an approval), so GitHub
# answers 405 "Required status check ... is expected" (PRs #107-#110, run 45059559126)
EXPECTED_CHECK = re.compile(r"Required status check .{0,80}is expected", re.S)
TOKEN_WHY = "GitHub does not take its checks for the required ones"


def token_text(owner, sha):
    return ("%s\n@%s: nota informativa (una volta sola). Questa pull request è **verificata in tutto**, ma GitHub "
            "non la lascia entrare in `main`: il controllo obbligatorio \"tests\" deve venire dalla pull request "
            "stessa, e una pull request aperta dal robot di GitHub non fa partire i suoi controlli.\n\n"
            "Serve un token tuo, una volta sola: su GitHub, Settings → Developer settings → Fine-grained tokens → "
            "nuovo token **solo per questo repository**, con i permessi **Contents**, **Pull requests** e "
            "**Workflows** in lettura e scrittura; poi nel repository Settings → Secrets and variables → Actions "
            "→ nuovo secret di nome **IKE_WORKFLOW_TOKEN** con quel token. Da quel momento AUTOMAT riprova da solo "
            "(questa pull request entra senza altri passi) e non ti chiede più niente; fino ad allora resta aperta "
            "e viene riprovata ogni giorno.\n%s\n%s" % (MARK, owner, NEXT_MARK % "judge",
                                                         VERDICT % (sha or "-", "retrying")))


def retrigger(repo, n):
    """The pull request closed and opened again with the owner's token (only when that token is set):
    its own pull_request runs then start on the same commit, and their check "tests" is the required
    one. Nothing is merged or changed; False when there is no token or GitHub refused."""
    token = os.environ.get("IKE_WORKFLOW_TOKEN") or ""
    if not token:
        return False
    old = os.environ.get("GH_TOKEN")
    os.environ["GH_TOKEN"] = token
    try:
        for state in ("closed", "open"):
            gh("api", "-X", "PATCH", "repos/%s/pulls/%d" % (repo, n), "-f", "state=" + state)
        return True
    except RuntimeError as e:
        print("::warning::#%d could not be opened again with the owner's token: %s" % (n, str(e)[:200]))
        return False
    finally:
        if old is None:
            os.environ.pop("GH_TOKEN", None)
        else:
            os.environ["GH_TOKEN"] = old


def person_text(n, why, owner, sha, step="judge", drill_pr=False):
    """The one comment of a pull request that is not merged. Since the full automation it asks nothing
    of anyone: it says why and what the automation does next; only an open security finding still
    names the owner (blocked: the owner's own decision). A drill's pull request never names the owner."""
    if why.startswith(TOKEN_WHY) and not drill_pr:
        return token_text(owner, sha)
    if why.startswith(SECURITY_WHY) and not drill_pr:
        return ("%s\n@%s: questa pull request **non** entra in `main` da sola: %s.\n\n"
                "Resta bloccata finché l'avviso di sicurezza è aperto: chiedi a Claude di guardare la pull request "
                "#%d.\n%s\n%s" % (MARK, owner, why, n, NEXT_MARK % "blocked", VERDICT % (sha or "-", "security")))
    return ("%s\n**Nota informativa, non serve fare niente.** Questa pull request non è ancora entrata in `main`: "
            "%s.\n\nCosa succede adesso: %s. Niente viene chiuso o abbandonato: AUTOMAT (la manutenzione "
            "automatica) riprova finché passa.\n%s\n%s" % (MARK, why, NEXT.get(step, NEXT["judge"]), NEXT_MARK % step,
                                 VERDICT % (sha or "-", "retrying")))


def tell_person(repo, n, why, owner, sha="", step="judge", drill_pr=False):
    """One comment per pull request (informational; a security finding names the owner, never on a
    drill's); a later reason is written into that same comment, never in a new one."""
    body = person_text(n, why, owner, sha, step, drill_pr)
    said = json.loads(gh("api", "repos/%s/issues/%d/comments?per_page=100" % (repo, n), "--jq",
                         '[.[] | select(.user.login == "%s") | {id, body}]' % BOT) or "[]")
    mine = [c for c in said if MARK in (c.get("body") or "")]
    if mine:
        if mine[0].get("body") != body:
            gh("api", "-X", "PATCH", "repos/%s/issues/comments/%s" % (repo, mine[0]["id"]), "-f", "body=" + body)
        return
    gh("pr", "comment", str(n), "--repo", repo, "--body", body)


def commit_files(repo, commits):
    """Each commit with the names of the files it changed ("files"; None when they cannot be read)."""
    for c in commits:
        try:
            data = api("repos/%s/commits/%s" % (repo, c["sha"]))
            names = []
            for f in data.get("files") or []:
                names += [x for x in (f.get("filename"), f.get("previous_filename")) if x]
            c["files"] = names
        except (RuntimeError, ValueError, KeyError):
            c["files"] = None
    return commits


def gather_evidence(repo, sha):
    """The runs of Tests, Arch Linux and Security on this commit, with their jobs and steps, and the
    skipped tests of its Tests and Arch Linux runs (tools/maintenance-ledger.py, GET calls only), or None."""
    led = _tool("maintenance-ledger")
    try:
        runs = {wf: led.run_info(repo, wf, led.gh_api, sha=sha) for wf in ("tests.yml", "arch.yml", "security.yml")}
    except (RuntimeError, ValueError, KeyError) as e:
        print("the runs of the commit could not be read: %s" % str(e)[:200])
        return None
    return {"runs": runs, "skips": led.commit_skips(repo, runs, led.gh_api)}


def gather_findings(repo, advisories_passed):
    """The open security findings (open_findings) from the bot's issues and the maintenance ledger."""
    led = _tool("maintenance-ledger")
    issues = []
    try:
        for label in ("sandbox-failed", "rust-advisories"):
            for i in api("repos/%s/issues?state=open&labels=%s&per_page=20" % (repo, label)):
                if "pull_request" not in i and (i.get("user") or {}).get("login") == BOT:
                    issues.append(i)
    except (RuntimeError, ValueError) as e:
        return ["the security issues could not be read (%s)" % str(e)[:100]]
    try:
        number, ledger = led.read_ledger(repo, led.gh_api)
        if number and ledger is None:
            ledger = "unreadable"
    except (RuntimeError, ValueError):
        ledger = "unreadable"
    return open_findings(issues, ledger, advisories_passed)


def ensure_arch(repo, ref, sha, workflow="arch.yml"):
    """Arch Linux must run on the commit (the owner's rule): started here when no run of arch.yml
    has this commit (the daily candidate starts it itself; a fix's branch may not have)."""
    try:
        if api("repos/%s/actions/workflows/%s/runs?head_sha=%s&per_page=1" % (repo, workflow, sha)).get(
                "total_count"):
            return False
        gh("workflow", "run", workflow, "--repo", repo, "--ref", ref)
        print("%s started on %s: it had not run on %s" % (workflow, ref, sha[:10]))
        return True
    except (RuntimeError, ValueError) as e:
        print("::warning::arch.yml could not be started on %s: %s" % (ref, str(e)[:200]))
        return False


def fetch_commit(sha, cwd=ROOT):
    """main and the pull request's commit from the public repository (no credentials), for the refresh."""
    try:
        _git(cwd, "fetch", "--no-tags", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", sha)
        return True
    except RuntimeError as e:
        print("::warning::the commits could not be fetched: %s" % str(e)[:200])
        return False


def behind_main(repo, sha):
    """main has commits the pull request's commit does not (GET only); False when it cannot be read
    (the merge is then tried as before: GitHub refuses one that conflicts)."""
    try:
        return int(api("repos/%s/compare/main...%s" % (repo, sha)).get("behind_by") or 0) > 0
    except (RuntimeError, ValueError, TypeError) as e:
        print("::warning::whether it is behind main could not be read: %s" % str(e)[:200])
        return False


def conflicts_with_main(repo, n, tries=6, pause=20):
    """True when GitHub finds the pull request in conflict with main (GET only; GitHub computes it a little after
    a push: asked a few times while it says nothing). False when it cannot be read or is not known."""
    import time
    for i in range(tries):
        try:
            data = api("repos/%s/pulls/%d" % (repo, n))
        except Exception:
            return False
        if not isinstance(data, dict) or "mergeable" not in data:
            return False
        if data["mergeable"] is not None:
            return data["mergeable"] is False
        if i + 1 < tries:
            time.sleep(pause)
    return False


def refresh_branch(repo, ref, sha, cwd=ROOT, reset=False, reversion=False):
    """(commit, why): main merged into the candidate's branch (make_refresh; reset: the files in
    conflict as main's; reversion: the version as main's), checked as the merge will check it, pushed
    to that branch only (a fast-forward, never main) with the owner's token IKE_WORKFLOW_TOKEN when set
    (its push starts the pull request's own checks), else with the workflow's token and then Tests,
    Security and Arch Linux started on it (that token's push starts no workflow)."""
    import base64
    if not verified_branch(ref) or not ref.startswith("automation/"):
        return "", "not a branch of the automation"
    if not fetch_commit(sha, cwd):
        return "", "the commits could not be fetched"
    main_sha = _out(cwd, "rev-parse", "origin/main^{commit}")
    commit, why = make_refresh(ref, sha, main_sha, cwd, reset, reversion)
    if why:
        return "", why
    why = refresh_problem(commit, ref, cwd)
    if why:
        return "", "the refresh is not what the merge accepts (%s)" % why
    # the owner's token when set: GitHub runs the pull request's own checks for its push (a push of
    # the workflow's token leaves them "waiting for approval", and main's required check "tests" is
    # then never met); without it the workflow's token, and the checks are started below
    owner_token = os.environ.get("IKE_WORKFLOW_TOKEN") or ""
    auth = base64.b64encode(("x-access-token:%s" % (owner_token or os.environ.get("GH_TOKEN", ""))).encode()).decode()
    try:
        _git(cwd, "-c", "http.https://github.com/.extraheader=AUTHORIZATION: basic " + auth, "push", "-q", "origin",
             "%s:refs/heads/%s" % (commit, ref))
    except RuntimeError as e:
        return "", "the refresh could not be pushed (%s)" % str(e).replace(auth, "***")[:200]
    if owner_token:
        return commit, ""
    for workflow in ("tests.yml", "security.yml", "arch.yml"):
        try:
            gh("workflow", "run", workflow, "--repo", repo, "--ref", ref)
        except RuntimeError as e:
            print("::warning::%s could not be started on %s: %s" % (workflow, ref, str(e)[:200]))
    return commit, ""


def redispatch_others(repo, n):
    """After a merge: every other open pull request of the automation is judged again (its last
    commit), so the verified ones are refreshed and merged one after another without anyone."""
    try:
        prs = api("repos/%s/pulls?state=open&per_page=100" % repo)
    except (RuntimeError, ValueError) as e:
        print("::warning::the other pull requests could not be read: %s" % str(e)[:200])
        return []
    asked = []
    for p in prs or ():
        head = p.get("head") or {}
        sha = head.get("sha") or ""
        if p.get("number") == n or (head.get("repo") or {}).get("full_name") != repo \
                or not verified_branch(head.get("ref", "")) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            continue
        try:
            gh("workflow", "run", "automerge.yml", "--repo", repo, "--ref", "main", "-f", "sha=" + sha)
            asked.append(p.get("number"))
        except RuntimeError as e:
            print("::warning::#%s could not be judged again: %s" % (p.get("number"), str(e)[:200]))
    return asked


def merge_token(files):
    """The token of the merge: the workflow's own, or for a pull request that changes the workflows (the
    CI pins' candidate, already verified line by line) the repository secret IKE_WORKFLOW_TOKEN when the
    owner set it (GitHub refuses workflow changes to the workflow's token)."""
    import os
    if any((f.get("filename") or "").startswith(".github/") for f in files or ()):
        return os.environ.get("IKE_WORKFLOW_TOKEN") or None
    return None


def merge_it(repo, pr, sha):
    """The merge, with the workflow's token, at exactly this commit; then main's own checks."""
    import os
    n = pr["number"]
    try:
        files = api("repos/%s/pulls/%d/files?per_page=100" % (repo, n))
    except (RuntimeError, ValueError):
        files = []
    if drill(pr, files):
        raise RuntimeError("#%d is an AUTOMAT drill: never merged" % n)
    if pr.get("draft"):
        gh("pr", "ready", str(n), "--repo", repo)
    token = merge_token(files)
    old = os.environ.get("GH_TOKEN")
    if token:
        os.environ["GH_TOKEN"] = token
    try:
        gh("api", "-X", "PUT", "repos/%s/pulls/%d/merge" % (repo, n), "-f", "merge_method=merge", "-f", "sha=" + sha,
           "-f", "commit_title=Merge pull request #%d: %s (merged by itself: fully verified)"
           % (n, pr.get("title", "")[:120]))
    finally:
        if token and old is not None:
            os.environ["GH_TOKEN"] = old
    gh("pr", "comment", str(n), "--repo", repo, "--body",
       "Unita in `main` da sola: verificata in tutto (test, sandbox, Security, Arch Linux, licenze, nessun test "
       "cambiato o saltato, nessun file protetto, nessun avviso di sicurezza aperto; tools/automerge.py). "
       "Ora ripartono i test di `main`: quando passano arriva l'avviso per firmare la versione.")
    # a merge made with the workflow's token starts no workflow by itself: main's tests, security
    # tests and Arch tests start here; tests.yml and security.yml then ask release-ready.yml
    for workflow in ("tests.yml", "security.yml", "arch.yml"):
        gh("workflow", "run", workflow, "--repo", repo, "--ref", "main")
    delete_head(repo, pr, sha)


def delete_head(repo, pr, sha, push=None):
    """The merged head branch deleted (2026-11-24): GitHub's "delete head branches" does not fire for a
    merge made by github-actions[bot]. Only an isolated candidate of the full chain (automation/update/<id>,
    automation/builder/<id>) of this repository, never automation/autofix-main, automation/daily-maintenance,
    automat/memory or anything else, and only while its tip is still the merged commit: a compare-and-swap
    push with the workflow's token (tools/branch-sweep.py). A branch that could not be deleted stays for the
    weekly sweep; nothing here can stop the steps after the merge."""
    ref = (pr.get("head") or {}).get("ref") or ""
    try:
        if str(((pr.get("head") or {}).get("repo") or {}).get("full_name") or repo).lower() != repo.lower():
            return "kept: a branch of another repository"
        sweep = _tool("branch-sweep")
        why = sweep.delete_after_merge(repo, ref, sha, push or sweep.git_delete)
    except Exception as e:                   # never in the way of the steps after the merge
        why = "kept: %s" % str(e)[:200]
    print("%s: %s" % (ref, why or "deleted after its merge"))
    return why


def gather_review(repo, n, sha):
    """The AI review of this commit: {"status": the workflow's own status "ai-review" is success,
    "result": the data of its comment} (tools/ai-review.py), or None when it cannot be read."""
    rv = _tool("ai-review")
    try:
        statuses = api("repos/%s/commits/%s/statuses?per_page=100" % (repo, sha))
        comments = api("repos/%s/issues/%d/comments?per_page=100" % (repo, n))
    except (RuntimeError, ValueError) as e:
        print("::warning::the AI review could not be read: %s" % str(e)[:200])
        return None
    mine = [x for x in statuses or () if x.get("context") == rv.STATUS and (x.get("creator") or {}).get("login") == BOT]
    when = [c.get("created_at") or "" for c in comments or () if (c.get("user") or {}).get("login") == BOT
            and (rv.MARK_RE.search((c.get("body") or "").split("\n", 1)[0]) or [None, ""])[1] == sha]
    return {"status": bool(mine) and mine[0].get("state") == "success", "result": rv.result_in(comments, sha),
            "when": max(when) if when else ""}


def start(repo, workflow, ref, *fields):
    """A workflow of this repository started by a dispatch; False (and a warning) when it could not be."""
    try:
        gh("workflow", "run", workflow, "--repo", repo, "--ref", ref, *[x for f in fields for x in ("-f", f)])
        return True
    except RuntimeError as e:
        print("::warning::%s could not be started on %s: %s" % (workflow, ref, str(e)[:200]))
        return False


def follow(repo, pr, sha, why, step, dry_run=False):
    """The follow-up of a pull request that is not merged: its informational comment, and what the
    automation starts at once (the fix with the reason, the rebuild, the refresh); the daily check
    starts the rest (--daily). Returns the step taken."""
    n, ref = pr["number"], pr["head"]["ref"]
    owner = repo.split("/")[0]
    if dry_run:
        print("#%d (%s): next: %s" % (n, ref, step))
        return step
    if step == "refresh":
        # the version files and CHANGELOG moved to main's unpublished version, main merged in
        commit, bad = refresh_branch(repo, ref, sha, reversion=True)
        if bad and CONFLICT in bad:
            if rebuilt_daily(ref):
                step = "rebuild"
            else:
                commit, bad = refresh_branch(repo, ref, sha, reset=True, reversion=True)
        if not bad:
            gh("pr", "comment", str(n), "--repo", repo, "--body",
               "Nota informativa: `main` è stato unito nel ramo (%s, nessuna AI; versione e CHANGELOG portati a quelli "
               "di `main`). Ripartono test, Security e Arch Linux." % commit[:10])
            return "refresh"
        if step == "refresh":
            why, step = "%s; the refresh stopped: %s" % (why, bad), "rebuild" if rebuilt_daily(ref) else "judge"
    if step == "rebuild":
        start(repo, "daily-maintenance.yml", "main", *(["mode=combined"] if ref == CANDIDATE else []))
    elif step == "fix":
        start(repo, "autofix.yml", "main", "run_id=%s" % (os.environ.get("GITHUB_RUN_ID") or "0"),
              "work=refused/%s" % sha)
    tell_person(repo, n, why, owner, sha, step, drill(pr))
    return step


def drill_complete(repo, pr, sha, dry_run=False):
    """A drill that would have merged: one note on its pull request (no one named), and the drill's
    report asked for (tools/automat-drill.py tick ends the drill when every drill is complete)."""
    n = pr["number"]
    mark = _tool("automat-drill").DONE_MARK % sha
    if dry_run:
        print("#%d (%s): the drill is complete at %s" % (n, pr["head"]["ref"], sha[:10]))
        return
    said = gh("api", "repos/%s/issues/%d/comments?per_page=100" % (repo, n), "--jq",
              '[.[] | select(.user.login == "%s") | .body] | join("\\n")' % BOT)
    if mark not in said:
        gh("pr", "comment", str(n), "--repo", repo, "--body",
           "%s\nEsercitazione: a questo commit tutto è verificato (test, controlli, regole, \"niente peggiora\", "
           "revisori). Una pull request vera entrerebbe in `main`; questa no, perché è un'esercitazione. Il risultato "
           "arriva nell'issue dell'esercitazione." % mark)
    start(repo, "automat-drill.yml", "main", "action=tick")


def daily(repo, dry_run=False):
    """The daily check's part (2026-11-22: nothing stays behind): every open pull request of the
    automation is judged again, and what its last verdict left to the next day is started: its
    checks again, or the automatic fix with the reason. One round a day, so nothing loops."""
    rv = _tool("ai-review")
    done = []
    for p in api("repos/%s/pulls?state=open&per_page=100" % repo) or ():
        head = p.get("head") or {}
        ref, sha = head.get("ref", ""), head.get("sha") or ""
        if (head.get("repo") or {}).get("full_name") != repo or not verified_branch(ref) \
                or not re.fullmatch(r"[0-9a-f]{40}", sha):
            continue
        try:
            said = api("repos/%s/issues/%d/comments?per_page=100" % (repo, p["number"]))
        except (RuntimeError, ValueError):
            said = []
        mine = [c.get("body") or "" for c in said if (c.get("user") or {}).get("login") == BOT
                and MARK in (c.get("body") or "")]
        step = (NEXT_RE.search(mine[-1]) if mine else None)
        step = step.group(1) if step and (VERDICT % (sha, "retrying")) in mine[-1] else "judge"
        review = rv.result_in(said, sha)
        if review and review.get("verdict") == "reject":
            step = "fix"
        done.append((p["number"], ref, step))
        if dry_run:
            continue
        if step == "checks":
            for workflow in ("tests.yml", "security.yml", "arch.yml"):
                start(repo, workflow, ref)
        elif step == "fix":
            start(repo, "autofix.yml", "main", "run_id=%s" % (os.environ.get("GITHUB_RUN_ID") or "0"),
                  "work=refused/%s" % sha)
        else:
            start(repo, "automerge.yml", "main", "sha=" + sha)
    for n, ref, step in done:
        print("#%s (%s): %s" % (n, ref, step))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", default="")
    ap.add_argument("--daily", action="store_true", help="the daily check: every open pull request again")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.daily:
        daily(a.repo, a.dry_run)
        return 0
    if not re.fullmatch(r"[0-9a-f]{40}", a.sha):
        print("not a commit: %s" % a.sha[:60])
        return 0
    # the pull request of this repository, on an allowed branch, whose last
    # commit this is (a stranger's pull request on the same commit is not it: L5)
    prs = [p for p in api("repos/%s/pulls?state=open&per_page=100" % a.repo)
           if (p.get("head") or {}).get("sha") == a.sha
           and ((p.get("head") or {}).get("repo") or {}).get("full_name") == a.repo
           and verified_branch((p.get("head") or {}).get("ref", ""))]
    if not prs:
        print("no pull request of the automation has this commit as its last one")
        return 0
    pr = prs[0]
    n, ref = pr["number"], pr["head"]["ref"]
    commits, files = _pr_contents(a.repo, pr, a.sha)
    main_version = version_of_main()
    published = released(a.repo, "v" + main_version)
    # a refresh commit is judged from git: fetched, and computed again from its parents
    refreshes = [c for c in commits if is_refresh(_first(c))]
    if refreshes:
        fetched = fetch_commit(a.sha)
        for c in refreshes:
            c["refresh"] = refresh_problem(c.get("sha", ""), ref) if fetched else "the commits could not be fetched"
    if not a.dry_run:
        ensure_arch(a.repo, ref, a.sha)
        if ref.startswith(ARCH_TESTING_PREFIX):
            ensure_arch(a.repo, ref, a.sha, workflow="arch-testing.yml")
    has_ai = bool(ai_commits(commits))
    if not a.dry_run and conflicts_with_main(a.repo, n):
        _refresh_conflicting(a.repo, pr, a.sha)
        return 0
    given = dict(published=published, protected=FORBIDDEN_FILES, main_version=main_version,
                 sha_of=lambda path: _sha_at(a.repo, a.sha, path))
    verdict = _judged(a.repo, pr, a.sha, commits, files, given, a.dry_run)
    if verdict is None:
        return 0
    kind, why = verdict
    print("#%d (%s): %s" % (n, ref, {"merge": "fully verified: merge", "wait": "waiting: ", "person": "not merged: ",
                                     "drill": "not merged: "}[kind] + why))
    if kind == "drill":
        drill_complete(a.repo, pr, a.sha, a.dry_run)
        return 0
    if a.dry_run or kind == "wait":
        return 0
    if kind == "person":
        step = follow(a.repo, pr, a.sha, why, next_step(why, ref, has_ai))
        print("#%d (%s): next: %s" % (n, ref, step))
        return 0
    if behind_main(a.repo, a.sha):
        _refresh_behind(a.repo, pr, a.sha)
        return 0
    try:
        merge_it(a.repo, pr, a.sha)
    except RuntimeError as e:
        if not EXPECTED_CHECK.search(str(e)):
            raise
        _not_its_own_checks(a.repo, pr, a.sha)
        return 0
    _merged(a.repo, pr)
    return 0


def _pr_contents(repo, pr, sha):
    """The pull request's commits (with their files, but for the automatic fix of main's) and files, with the
    whole files the danger checks read, before and after (N1)."""
    n, ref = pr["number"], pr["head"]["ref"]
    commits = api("repos/%s/pulls/%d/commits?per_page=100" % (repo, n))
    if ref != FIX_MAIN:
        commit_files(repo, commits)
    files = api("repos/%s/pulls/%d/files?per_page=100" % (repo, n))
    base = (pr.get("base") or {}).get("sha", "")
    fg = _fix_guard()
    for f in files:                       # the whole files, before and after (N1)
        name = f.get("filename", "")
        whole = name.endswith((".py", ".rs")) or name == "PKGBUILD" or name.startswith((".github/", "tools/build-")) \
            or fg.tier(name) == "A" \
            or name.startswith(("ike/", "launcher/", "ike_boot.py", "vendor/"))  # the danger checks
        if whole and f.get("status") in ("modified", "added"):
            try:
                if f.get("status") == "modified":
                    f["old_source"] = file_at(repo, name, base)
                f["new_source"] = file_at(repo, name, sha)
            except (RuntimeError, ValueError, KeyError):
                pass
    return commits, files


def _sha_at(repo, sha, path):
    """The sha256 of a file of the pull request's commit, or "" (the component manifest's entries)."""
    import base64
    import hashlib
    try:
        data = api("repos/%s/contents/%s?ref=%s" % (repo, path, sha))
        return hashlib.sha256(base64.b64decode(data["content"])).hexdigest()
    except (RuntimeError, ValueError, KeyError, TypeError):
        return ""


def _refresh_conflicting(repo, pr, sha):
    """A pull request in conflict with main, refreshed (main merged in) or followed."""
    # GitHub starts no pull_request run on a pull request in conflict with main, so nothing would ever judge
    # it (the drill, 2026-11-28: the fix's CHANGELOG line against main's 1.1.31 notes). main merged in first,
    # as the refresh of a verified candidate does; the refreshed commit is then tested and judged in full
    n, ref = pr["number"], pr["head"]["ref"]
    commit, why = refresh_branch(repo, ref, sha)
    if why and CONFLICT in why and not rebuilt_daily(ref):
        commit, why = refresh_branch(repo, ref, sha, reset=True)
    if why:
        step = follow(repo, pr, sha, "it conflicts with main, and the refresh stopped: %s" % why,
                      "rebuild" if rebuilt_daily(ref) else "judge")
        print("#%d (%s): in conflict with main, not refreshed: %s; next: %s" % (n, ref, why, step))
        return
    print("#%d in conflict with main: refreshed (%s); its tests run now, then it is judged" % (n, commit[:10]))


def _judged(repo, pr, sha, commits, files, given, dry_run):
    """The verdict (kind, why), read again for a while when a check still runs (another workflow's last job), so
    that the deciding run does not end on "wait" for good (N7); None when the AI review was asked for. given:
    judge()'s arguments, each round from them again (the evidence is read again too)."""
    n, ref = pr["number"], pr["head"]["ref"]
    for _round in range(16):
        checks = api("repos/%s/commits/%s/check-runs?per_page=100" % (repo, sha)).get("check_runs", [])
        args = (repo, pr, commits, files, checks)
        kw = dict(given)
        kind, why = judge(*args, **kw)
        if kind == "wait" and why == NO_EVIDENCE:
            # every check passed: what they verified, and the open security findings
            passed = any(c.get("name") == "rust-advisories" and c.get("conclusion") == "success" for c in checks)
            kw.update(evidence=gather_evidence(repo, sha), findings=gather_findings(repo, passed))
            kind, why = judge(*args, **kw)
            if kind == "wait" and why == NO_REVIEW:
                # everything else holds: the AI reviewer (asked once per commit)
                review = gather_review(repo, n, sha)
                kind, why = judge(*args, review=review or {}, **kw)
                # asked once per commit; when the reviewers did not answer (busy, out of quota), again
                # after REVIEW_AGAIN_HOURS (the daily check judges every open pull request again)
                stale = why.startswith(NO_ANSWER) and review is not None and _hours_since(review.get("when")) \
                    >= REVIEW_AGAIN_HOURS
                if kind == "wait" and (why == NO_REVIEW or stale) and not dry_run and review is not None:
                    start(repo, "ai-review.yml", "main", "sha=" + sha)
                    print("#%d (%s): the AI review is asked for %s" % (n, ref, sha[:10]))
                    return None
        # Arch Linux takes an hour: its own merge-ready job asks again when it ends
        if kind != "wait" or dry_run or "Arch Linux" in why or why.startswith(("the AI review", "the status")) \
                or why == NO_REVIEW or NO_REGRESSION in why or why.startswith(NO_ANSWER):
            break
        time.sleep(30)
    return kind, why


def _refresh_behind(repo, pr, sha):
    """Verified, but on an older main: main merged in (the refresh), then its tests again."""
    n, ref = pr["number"], pr["head"]["ref"]
    commit, why = refresh_branch(repo, ref, sha)
    if why and CONFLICT in why and not rebuilt_daily(ref):
        # a real conflict on a branch nothing rebuilds: the files in conflict as main's, its tests
        # again, and the automatic fix goes on from there (nothing is parked)
        commit, why = refresh_branch(repo, ref, sha, reset=True)
    if why:
        step = follow(repo, pr, sha, "it is verified but behind main, and the refresh stopped: %s" % why,
                      "rebuild" if rebuilt_daily(ref) else "judge")
        print("#%d (%s): not merged: %s; next: %s" % (n, ref, why, step))
        return
    gh("pr", "comment", str(n), "--repo", repo, "--body",
       "Verificata, ma indietro rispetto a `main`: `main` è stato unito nel ramo (%s, nessuna AI; CHANGELOG e "
       "versione risolti come deciso). Ripartono test, Security e Arch Linux; quando passano entra in `main` da "
       "sola." % commit[:10])
    print("#%d refreshed with main (%s): its tests run again, then it is judged again" % (n, commit[:10]))


def _not_its_own_checks(repo, pr, sha):
    """Verified, but its checks are not the pull request's own (see EXPECTED_CHECK): with the owner's token its
    own runs are started and it merges when they pass; without it: retrying, one note."""
    n, ref = pr["number"], pr["head"]["ref"]
    if retrigger(repo, n):
        print("#%d: verified; its own pull request runs were started with the owner's token" % n)
        return
    tell_person(repo, n, "%s (%s): the secret IKE_WORKFLOW_TOKEN is not set" % (
        TOKEN_WHY, "Required status check is expected"), repo.split("/")[0], sha)
    print("#%d (%s): verified, not merged: %s; retrying (the owner is told once)" % (n, ref, TOKEN_WHY))


def _merged(repo, pr):
    """After the merge: AUTOMAT's memory told, and the other pull requests judged again."""
    n, ref = pr["number"], pr["head"]["ref"]
    print("merged #%d; the tests of main started (then the signing notice)" % n)
    if os.environ.get("GITHUB_OUTPUT") and ref.startswith("automation/"):
        # AUTOMAT's memory: this branch's fix solved its error (an AI's), and its row of failures ends (any
        # merge: the work is no longer pending for the priority of the free quotas, tools/ai-quota.py)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("merged=%s\n" % ref)
    asked = redispatch_others(repo, n)
    if asked:
        print("judged again: %s" % ", ".join("#%s" % x for x in asked))

if __name__ == "__main__":
    sys.exit(main())
