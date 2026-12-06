#!/usr/bin/env python3
"""AUTOMAT's simple rules for an AI's fix (the owner, 2026-12-01: "simpler, effective, fast; the tests are the judge").

No AI here. A patch from an AI is accepted when it keeps to these rules, and the tests decide the rest:

1. **Only I.K.E.'s own code** may change: ike/, I.K.E.'s wrapper of the ad-blocking engine (ike-adblock/src/,
   vendor/adblock/__init__.py), ike_boot.py and launcher/, the sandbox included. Never the tests (the judge), the
   workflows, AUTOMAT's own tools (but as rule 7 says), the signing and update channel (ike/updater.py,
   ike/__init__.py, ike/extensions.py), and never what comes from others or is generated (the lists, the bundled
   scriptlets and icons, the engine's Cargo files): those are updated whole, and I.K.E.'s code adapts to them.
   The one tool that is I.K.E.'s own code adapting to others' code, the builder of uBlock Origin's scriptlets
   (tools/build-ubo-scriptlets.mjs), may change only as tools/builder-anchor.py allows: the path of the library
   it imports, nothing else.
2. **YouTube's ad blocking** (ike/resources/videoads.js, videorelay.js, mediahook.js) only when AUTOMAT found the
   error there (--youtube: a place of its watch is in one of those files).
3. **A plain patch**: it applies; no file removed, renamed or made a link (a new one only as rules 4 and 5 say);
   nothing binary; no key or token. Of any size, like every correction (the owner, 2026-12-05: "non mettere limiti, se risolvono va bene"):
   the Qt drill's fix, ten files and 66 lines over eleven rounds, green on every check, was refused as too large
   for its eight files.
4. **One new test, never a changed one** (the owner, 2026-12-01): a patch may add one new file
   tests/test_ai_<name>.py (ADDED_TEST), which must fail without the rest of the fix and pass with it
   (tools/automat-fix.py judge proves it); an existing test, an AI's own included, is never changed.
5. **A new file of I.K.E.'s own code** (the owner, 2026-12-05): a patch may add files next to I.K.E.'s own modules,
   page scripts and engine sources (NEW_IN: no new folder, so no module that is there can be hidden by a package
   of its name), of a kind the danger checks read (NEW_CODE). Rule 1 holds for it, and the whole file is judged as
   new lines by the danger checks below.
6. **A failing test adapted to a real update** (the owner, 2026-12-05): when a component's new version really
   changed what a test checks, no fix of I.K.E.'s code can make that test pass. On the branch of an update
   (ADAPT_ON) the tests the failure names may change (adaptable; --adapt FILE lists them), and only those; never
   weakened (tools/check-autofix-patch.py weakened: no skip, no assertion or test taken away, no assertion that
   cannot fail). The workflow writes it in the commit (ADAPTED), the reviewing AI must approve that very change
   (tools/ai-review.py) and the signing notice shows it first (tools/release-notice.py).
7. **AUTOMAT's own tools** (the owner, 2026-12-05: "stiamo costruendo automat per essere indipendente"; until then
   every defect of AUTOMAT itself waited for a person) may change when AUTOMAT found the error there (--own: a
   place of its watch is in one of them), like YouTube's ad blocking: the programs under tools/ (OWN_TOOL). Never
   the ones of OWN_NEVER: what judges an AI's change and lets it into main (these rules, the danger checks, the
   merge, the review, "Nothing gets worse"), what decides which tests run, the signing, the release and the
   package, what holds a key while it runs, and the owner's own rules (the free providers, the check of
   identities, what of the filter lists waits for a person, the security findings, the archive's branches); and
   never a workflow. So an AI can repair how AUTOMAT finds,
   shows and tries, never loosen what judges it. The workflow writes it in the commit (OWN_FOUND), the
   reviewing AI judges that very change (tools/ai-review.py) and the signing notice lists it with the reserved
   files, first.

And whatever it changes, **nothing dangerous** (the owner, 2026-12-02: lines of protected code may change too, "with
the checks of danger"; tools/fix-guard.py danger_problems): nothing new that reaches the network, the system,
files or other code, no new address or host, no weak randomness, a protection table only grows (since 2026-12-05
an import of I.K.E.'s own code that does not reach the network itself, or of Qt's interface classes, is no danger
by itself: fix-guard _plain_import). It is judged on
the AI's whole change on the branch (from the commit before its first fix there: ai_base), the same as the
verified merge judges it, so that a refusal comes at the quick check, never after the whole tests.

Then the failing tests, I.K.E.'s start and the whole suite judge it, one light review looks for a protection taken
away or data sent out, and the owner's signature comes before any user gets it.

    automat-rules.py --repo DIR --patch FILE [--check-only] [--youtube] [--own] [--base REF] [--adapt FILE]
        exit 0: accepted (applied unless --check-only); 1: refused, the reasons on stdout
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

EDITABLE = ("ike/", "ike-adblock/src/", "vendor/adblock/__init__.py", "ike_boot.py", "launcher/")
NEVER = ("ike/__init__.py", "ike/updater.py", "ike/extensions.py")
# the translation engine's sandbox and the checks of what it downloads (1.1.41; tools/fix-guard.py TIER_B_FILES)
TRANSLATION = ("ike/translateworker.py", "ike/translatemodels.py", "ike/translatehw.py")
FROM_OTHERS = ("ike/resources/ubo-scriptlets.json", "ike/resources/darkreader", "ike/resources/icons/",
               "ike/resources/translate-catalog.json")
BUILDERS = {"tools/build-ubo-scriptlets.mjs": "ubo-scriptlets"}   # tools/builder-anchor.py BUILDERS, reversed
YOUTUBE = ("ike/resources/videoads.js", "ike/resources/videorelay.js", "ike/resources/mediahook.js")
BINARY = (".so", ".dll", ".exe", ".key", ".pem", ".zst", ".tar", ".gz", ".zip", ".png", ".jpg", ".ico", ".woff2")
ADDED_TEST = re.compile(r"^tests/test_ai_[a-z0-9_]{1,60}\.py$")
# rule 6: the branches where a component really changes (the daily candidate and one component's update), and the
# line of the commit that names the tests adapted there (written by automat-fix.yml, never by an AI)
ADAPT_ON = ("automation/daily-maintenance", "automation/update/")
ADAPTED = "Tests adapted to the update: "
NEW_IN = ("ike", "ike/resources", "ike-adblock/src")      # the folders a new file of I.K.E.'s own code may sit in
NEW_CODE = (".py", ".js", ".rs")                          # what tools/fix-guard.py danger_problems reads
# rule 7: AUTOMAT's own programs, and the ones no AI changes even then, each group with its reason
OWN_TOOL = re.compile(r"^tools/[a-z0-9-]+\.py$")
OWN_FOUND = "AUTOMAT's own tools: AUTOMAT found the error there"     # the commit's line (automat-fix.yml, no AI)
OWN_NEVER = frozenset("tools/%s.py" % name for name in (
    # what judges an AI's change and what lets it into main
    "automat-rules", "fix-guard", "check-autofix-patch", "builder-anchor", "automerge", "ai-review", "no-regression",
    "mutation-check",
    # which tests run, which a change needs, and when a result of other code counts
    "test-select", "test-categories", "shard-tests", "same-tree",
    # the signing, the release and the package, and what the owner reads before signing
    "publish", "make-release", "release-gate", "release-round", "release-notice", "sign-light", "pkgbuild-sync",
    # what holds a key or a token in its own variables while it runs (the danger checks refuse a new line that
    # reads one or reaches out, not a line that passes on one already at hand)
    "autofix-reserve", "ai-quota", "upstream-diff",
    # the owner's rules that are not about code: only free providers, nothing personal, what of the filter lists
    # and of YouTube waits for a person, what a security finding blocks, the archive's branches, the workflows'
    # pins, what the translation engine may download
    "ai-providers", "provider-check", "opencode-cli", "check-identities", "filter-lists", "ai-work",
    "vulnerabilities", "security-fix", "branch-sweep", "ci-pins", "translate-update", "translate-models",
    # what the AIs are measured by: the drill (its simulated release) and the bench
    "automat-drill", "automat-drill-shim", "automat-bench"))


def own_tool(path):
    """One of AUTOMAT's own programs an AI may repair when the error is found there (rule 7)."""
    return bool(OWN_TOOL.match(path)) and path not in OWN_NEVER


def adaptable(branch, failing):
    """The test files a fix of this branch may adapt (rule 6): the files of its failing tests when a component
    really changes there, else none."""
    if not str(branch).startswith(ADAPT_ON):
        return []
    return sorted({t.split("::", 1)[0] for t in failing if re.fullmatch(r"tests/test_\w+\.py", t.split("::", 1)[0])})


def adapted_in(message):
    """The tests a commit of the simple chain says it adapted (ADAPTED), as a set."""
    found = re.findall(r"^%s(.+)$" % re.escape(ADAPTED), message or "", re.M)
    return {name.strip() for line in found for name in line.split(",") if name.strip()}


def allowed_path(path, allow_adblock=False, security=False, youtube=False, new=False, adapt=(), own=False):
    """Why this file may not be changed by an AI ("" when it may). allow_adblock and security are accepted for the
    callers of the old checker and change nothing: the tests judge. new: the file is added by the patch (a new
    test of ADDED_TEST, or code of NEW_CODE in a folder of NEW_IN: rules 4 and 5). adapt: the failing tests' files
    of an update's branch (rule 6). own: AUTOMAT found the error in its own tools (rule 7)."""
    if path.startswith("/") or ".." in Path(path).parts or path.startswith(".git"):
        return "outside the repository"
    if new and ADDED_TEST.match(path):
        return ""
    if new and not path.startswith("tests/") and (str(Path(path).parent) not in NEW_IN or not path.endswith(NEW_CODE)):
        return "a new file may only be %s directly in %s (or one new test tests/test_ai_<name>.py)" % (
            " or ".join(NEW_CODE), ", ".join(n + "/" for n in NEW_IN))
    if path in adapt and not new:
        return ""
    if path.startswith("tests/"):
        return "a test (the tests are the judge: never changed by an AI)"
    if path in BUILDERS:
        return ""                        # its lines are read by check(): only the re-anchoring rule
    if own_tool(path) and own and not new:
        return ""
    if path in OWN_NEVER:
        return "what judges, tests, signs or pays (never changed by an AI)"
    if path.startswith("tools/"):
        return "one of AUTOMAT's tools (only when AUTOMAT found the error there, and never a new one)"
    if path.startswith(".github/"):
        return "a workflow (never changed by an AI)"
    if path in NEVER:
        return "the signing and update channel (never changed by an AI)"
    if path in TRANSLATION:
        return "the translation engine's sandbox and the checks of what it downloads (never changed by an AI)"
    if any(path == p or path.startswith(p) for p in FROM_OTHERS):
        return "from others or generated (updated whole by its own tool; I.K.E.'s code adapts to it)"
    if path in YOUTUBE and not youtube:
        return "YouTube's ad blocking (only when AUTOMAT found the error there)"
    if path.endswith(BINARY):
        return "a binary, archive or key file"
    if not any(path == p or path.startswith(p) for p in EDITABLE):
        return "not I.K.E.'s own code"
    return ""


CHAIN_MARK = "Chain: AUTOMAT's simple chain"


def _guard():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rules_guard", Path(__file__).resolve().parent / "fix-guard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# a key or token, and git run on a tree an AI wrote: one place, tools/fix-guard.py
_FG = _guard()
SECRET, SAFE_GIT = _FG.SECRET, _FG.SAFE_GIT


def ai_base(repo):
    """The commit before the simple chain's first fix on this branch (its commits on top of HEAD, first parent),
    or HEAD when there is none or the history is not there."""
    base = "HEAD"
    for _ in range(50):
        msg = git(repo, "log", "-1", "--format=%B", base)
        parent = git(repo, "rev-parse", "-q", "--verify", base + "^")
        if msg.returncode or CHAIN_MARK not in msg.stdout or parent.returncode:
            return base
        base = parent.stdout.strip()
    return base


def danger(repo, paths, base="HEAD"):
    """The dangerous parts of the AI's change of these files, from base to the work tree (fix-guard)."""
    fg, out = _guard(), []
    for path in sorted(paths):
        if path.startswith("tests/") or path in BUILDERS:
            continue                  # a new test never ships; the builder's re-anchoring has its own, stricter rule
        p = Path(repo) / path
        if not p.is_file() or p.is_symlink():
            continue
        old = git(repo, "show", "%s:%s" % (base, path))
        out += fg.danger_problems(path, old.stdout if old.returncode == 0 else "", p.read_text("utf-8", "replace"))
    return out


def _anchor():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rules_anchor", Path(__file__).resolve().parent / "builder-anchor.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo, *args, stdin=None):
    return subprocess.run([*SAFE_GIT, "-C", str(repo), *args], input=stdin, capture_output=True, text=True,
                          check=False, env=_FG.safe_git_env())


def changed_lines(patch_text):
    """{file: [(sign, text)]} of the patch's added and removed lines."""
    out, current = {}, None
    for line in patch_text.splitlines():
        if line.startswith("+++ "):
            name = line[4:].strip()
            current = name[2:] if name.startswith("b/") else name
            out.setdefault(current, [])
        elif line.startswith("--- ") or line.startswith("diff --git"):
            continue
        elif current and line[:1] in "+-" and not line.startswith(("+++", "---")):
            out[current].append((line[0], line[1:]))
    return out


def _old_checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rules_weakened", Path(__file__).resolve().parent /
                                                  "check-autofix-patch.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(repo, patch_text, youtube=False, base=None, adapt=(), own=False):
    """The reasons the patch is refused (empty: accepted). When the patch is already in the work tree, its danger
    too (from base: the AI's whole change on the branch). adapt: the tests it may adapt (rule 6). own: AUTOMAT
    found the error in its own tools (rule 7)."""
    reasons = []
    if re.search(r"\r(?!\n)", patch_text):
        reasons.append("a carriage return inside a line (it hides lines from the checks)")
    stat = git(repo, "apply", "--numstat", "--summary", "-", stdin=patch_text)
    if stat.returncode:
        return reasons + ["the patch cannot be read: " + stat.stderr.strip()[:300]]
    # it applies to the tree, or it is already in it (the AI's own work tree, where its edits are made first:
    # 2026-12-01, every fix was refused as "does not apply" until this was read as the old checker read it)
    applied = git(repo, "apply", "--check", "-", stdin=patch_text).returncode != 0
    if applied and git(repo, "apply", "--check", "--reverse", "-", stdin=patch_text).returncode:
        fail = git(repo, "apply", "--check", "-", stdin=patch_text)
        return reasons + ["the patch does not apply: " + fail.stderr.strip()[:300]]
    files, created = {}, set()
    for row in stat.stdout.splitlines():
        row = row.strip()
        m = re.match(r"^(\d+|-)\t(\d+|-)\t(.+)$", row)
        if m:
            added, removed, path = m.groups()
            if "=>" in path or path.startswith('"'):
                reasons.append("a file renamed or named in an unusual way: %s" % path)
                continue
            if added == "-":
                reasons.append("binary file: %s" % path)
                continue
            files[path] = int(added) + int(removed)
        elif row.startswith("create mode 100644 "):
            created.add(row.split(" ", 3)[-1])
        elif row.startswith(("create mode", "delete mode", "rename ", "copy ", "mode change")):
            reasons.append("a file removed, renamed, changed in mode or added as anything but a plain file: %s" % row)
    tests = sorted(path for path in created if ADDED_TEST.match(path))
    if len(tests) > 1:
        reasons.append("more than one new test: %s" % ", ".join(tests))
    for path in sorted(files):
        why = allowed_path(path, youtube=youtube, new=path in created, adapt=adapt, own=own)
        if why:
            reasons.append("%s: %s" % (path, why))
    if set(files) & set(adapt):
        reasons += _old_checker().weakened(repo, patch_text)
    named = set(changed_lines(patch_text))
    for path in sorted(named - set(files) - {"/dev/null"}):
        reasons.append("%s: the patch names a file in a way git reads differently" % path)
    for path, rows in changed_lines(patch_text).items():
        if path in BUILDERS:
            why = _anchor().problem(BUILDERS[path], "\n".join(t for s, t in rows if s == "-"),
                                    "\n".join(t for s, t in rows if s == "+"))
            if why:
                reasons.append("%s: only the path of the library it imports may change (%s)" % (path, why))
        if any(sign == "+" and SECRET.search(text) for sign, text in rows):
            reasons.append("%s: a key or token in the added lines" % path)
    if applied and not reasons:
        reasons += danger(repo, files, base or ai_base(repo))
    return reasons


def listed(path):
    """The lines of a list file (--adapt), or none when there is no such file."""
    try:
        return [line.strip() for line in Path(path or "").read_text("utf-8").splitlines() if line.strip()]
    except OSError:
        return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--youtube", action="store_true", help="AUTOMAT found the error in YouTube's ad blocking")
    ap.add_argument("--own", action="store_true", help="AUTOMAT found the error in its own tools (rule 7)")
    ap.add_argument("--base", help="the commit the AI's whole change is judged from (default: ai_base)")
    ap.add_argument("--adapt", help="a file that lists the tests this fix may adapt (rule 6), one a line")
    a, _rest = ap.parse_known_args(argv)        # the old checker's options (--related, --auto...) change nothing
    text = Path(a.patch).read_text("utf-8", errors="replace")
    if not text.strip():
        print("an empty patch: nothing to apply")
        return 1
    base, adapt = a.base or ai_base(a.repo), listed(a.adapt)
    reasons = check(a.repo, text, a.youtube, base, adapt, a.own)
    if reasons:
        print("Patch refused by AUTOMAT's rules:\n" + "\n".join("- " + r for r in reasons))
        return 1
    if not a.check_only and git(a.repo, "apply", "--check", "-", stdin=text).returncode == 0:
        done = git(a.repo, "apply", "-", stdin=text)
        if done.returncode:
            print("the patch could not be applied: " + done.stderr.strip()[:300])
            return 1
        reasons = check(a.repo, text, a.youtube, base, adapt, a.own)   # now in the tree: its danger too
        if reasons:
            git(a.repo, "apply", "--reverse", "-", stdin=text)
            print("Patch refused by AUTOMAT's rules:\n" + "\n".join("- " + r for r in reasons))
            return 1
    print("accepted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
