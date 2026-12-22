#!/usr/bin/env python3
"""AUTOMAT's simple rules for an AI's fix (the owner, 2026-12-01: "simpler, effective, fast; the tests are the judge").

No AI here. A patch from an AI is accepted when it keeps to these rules, and the tests decide the rest:

1. **Only I.K.E.'s own code** may change: ike/, I.K.E.'s wrapper of the ad-blocking engine (ike-adblock/src/,
   vendor/adblock/__init__.py), ike_boot.py and launcher/, the sandbox included. Never the tests (the judge), the
   workflows, AUTOMAT's own tools (but as rule 7 says), the signing and update channel (ike/updater.py,
   ike/__init__.py, ike/extensions.py), and never what comes from others or is generated (the lists, the bundled
   scriptlets and icons, the engine's Cargo files): those are updated whole, and I.K.E.'s code adapts to them.
   The workflows only as rule 10 says.
   The one tool that is I.K.E.'s own code adapting to others' code in Node, the builder of uBlock Origin's
   scriptlets (tools/build-ubo-scriptlets.mjs), may change as tools/builder-anchor.py allows: nothing dangerous,
   an import of the upstream checkout's library included (the Python builders are AUTOMAT's own tools, rule 7).
2. **YouTube's ad blocking** (ike/resources/videoads.js, videorelay.js, mediahook.js) only when AUTOMAT found the
   error there (--youtube: a place of its watch is in one of those files).
3. **A plain patch**: it applies; no file removed, renamed or made a link (a new one only as rules 4 and 5 say);
   nothing binary; no key or token. Of any size, like every correction (the owner, 2026-12-05: "non mettere limiti, se risolvono va bene"):
   a fix of Qt, ten files and 66 lines over eleven rounds, green on every check, was refused as too large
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
   (ADAPT_ON) the tests the failure names may change (adaptable; --adapt FILE lists them), and only those, never
   the proofs of what judges the AIs (JUDGE_TESTS); never weakened (weakened: no skip, no assertion or test taken away, no assertion that
   cannot fail, nothing it starts or writes). The workflow writes it in the commit (ADAPTED), the reviewing AI must approve that very change
   (tools/ai-review.py) and the signing notice shows it first (tools/release-notice.py).
7. **AUTOMAT's own tools** (the owner, 2026-12-05: "stiamo costruendo automat per essere indipendente"; until then
   every defect of AUTOMAT itself waited for a person) may change when AUTOMAT found the error there (--own: a
   place of its watch is in one of them), like YouTube's ad blocking: the programs under tools/ (OWN_TOOL), its
   build scripts too since 2026-12-07 (tools/*.sh: how they build, never what they download, tools/fix-guard.py
   SHELL_TRUST). Since 2026-12-07 (the owner: AUTOMAT repairs itself with its AIs; "non possono cambiare le regole
   di firma e le regole") only the ones of OWN_NEVER stay out of reach: what judges an AI's change and lets it
   into main (these rules, the danger checks, the merge, the review, "Nothing gets worse", which tests run), the
   signing, the release and the package, what holds a key or a token while it runs, and the owner's rules on money, privacy,
   security verdicts and the archive (the free providers, the check of identities, the security findings, the
   archive's branches); and never a workflow. So an AI can repair how AUTOMAT finds, builds, shows and tries,
   never loosen what judges it. The workflow writes it in the commit (OWN_FOUND), the
   reviewing AI judges that very change (tools/ai-review.py) and the signing notice lists it with the reserved
   files, first.
8. **"Nothing gets worse" made to see more** (the owner, 2026-12-07: the one exception to "never what judges the
   AIs"): when the weekly fingerprinting proof (tests/test_no_regression_weakened.py, fingerprint-proof.yml) finds
   tools/no-regression.py blind, it may change on the proof's own fix branch (PROOF_FIX, --proof), and only there.
   The workflow writes it in the commit (PROOF_FOUND); the verified merge takes it only when the proof passed on that
   very commit and its tool still measures every key main's measures (tools/automerge.py), and the signing notice
   marks it among the reserved files.
9. **A failing test broken by GitHub's machines** (the owner, 2026-12-07): on any of AUTOMAT's fix branches
   (ENV_ON) a failing test may be adapted as in rule 6 only when it is proven to be the machines, not the code:
   the same test (the same id) fails now on main's last commit whose run of the tests had passed there before, the
   same commit and so the same code (tools/automerge.py environment_tests, read from GitHub's own runs; the fix
   gets them as a list, --adapt). When the proof cannot be read the test is not adaptable and the AI fixes the
   code. Never a protection's test (protection_test: the proofs of what judges the AIs, the tests of OWN_NEVER's
   tools, "Nothing gets worse", the ad blocking with YouTube's, the security and privacy with the sandbox and the
   fingerprinting, the signed updates). The same judge as rule 6 (weakened; a tolerance only on a value that
   depends on the machine is the reviewer's to judge), the workflow's own line in the commit (ADAPTED_ENV), the
   reviewer of another provider and the signing notice, first.
10. **A workflow's own step** (the owner, 2026-12-07, option A: "only when it is really necessary"): when the same job
   of a workflow failed twice in a row the same way, its log shows the error in a step's own run or with (a command
   or a package not found, an action's input, the shell of a run block) and nothing elsewhere is at fault (no tool,
   no code, no test: tools/autofix-plan.py workflow_at_fault), that workflow and the local action of the failed step
   may change (--workflow), but the ones of WORKFLOW_NEVER: what publishes, signs or makes a release, what judges
   or merges, AUTOMAT's own fix chain, what holds a key or a token beyond the AI keys, the archive, what tells the
   owner. Only the values of run and with of the steps that are there (never the inputs of what hands a result on),
   nothing that reaches out, calls GitHub, reads a key or changes what later steps run, never a step that runs the
   tests or a tool of OWN_NEVER (tools/fix-guard.py workflow_problems). The
   workflow writes it in the commit (WORKFLOW_FOUND, with the failed workflow and job), two reviewers of two other
   providers must approve that very change (tools/ai-review.py WORKFLOW_REVIEWS), the merge takes it only when the
   failed job passed on that very commit (tools/automerge.py), and the signing notice shows it first among the
   reserved files.
11. **A reserved repair waits for the signature** (the owner, 2026-12-07: nothing of AUTOMAT waits for a person but
   the owner's signature): when AUTOMAT finds the error twice the same way in a part no AI may change otherwise (a
   tool of OWN_NEVER, a workflow or an action of WORKFLOW_NEVER: tools/autofix-plan.py reserved_at_fault, as rules 7
   and 10 find theirs), the AIs repair that one part on its own branch, automation/reserved/<id> (reserved_branch,
   --reserved: the part the branch is for), beside what rules 7 and 10 allow. The danger checks hold, a workflow's
   run-and-with limit lifted for that one file (what a changed line downloads, trusts, reads or writes still
   refused), and limits no AI passes (tools/fix-guard.py reserved_workflow_problems, reserved_text_problems): no key
   or token new or moved, no new expression, host, download or hash, no wider permission, no new trigger, no new
   action; the tests that prove the reserved part (proves_reserved) never change. A workflow or an action repaired
   is kept as data on its branch, never as the file GitHub runs (a branch's workflow runs with the repository's
   keys before anybody approved it): its whole new content in its proposal, .automat/reserved/<id>/<its path with
   / as __> (reserved_proposal, --as-data), judged against main's file; the AI's patch changes the part itself and
   never writes a proposal. The workflow writes it in the commit (RESERVED_FOUND), two reviewers of two other providers must approve it
   (tools/ai-review.py), and it is never merged by itself (tools/automerge.py: "reserved"): its pull request,
   labelled automat-reserved, waits open for the owner, who approves and merges it when signing (tools/publish.py,
   which puts a proposal in its file's place with the owner's own login first), listed first in the signing notice.

And whatever it changes, **nothing dangerous** (the owner, 2026-12-02: lines of protected code may change too, "with
the checks of danger"; tools/fix-guard.py danger_problems): nothing new that reaches the network, the system,
files or other code, no new address or host, no weak randomness, a protection table only grows (since 2026-12-05
an import of I.K.E.'s own code that does not reach the network itself, or of Qt's interface classes, is no danger
by itself: fix-guard _plain_import). It is judged on
the AI's whole change on the branch (from the commit before its first fix there: ai_base), the same as the
verified merge judges it, so that a refusal comes at the quick check, never after the whole tests.

Then the failing tests, I.K.E.'s start and the whole suite judge it, one light review looks for a protection taken
away or data sent out, and the owner's signature comes before any user gets it.

    automat-rules.py --repo DIR --patch FILE [--check-only] [--youtube] [--own] [--proof] [--workflow] [--base REF]
                     [--adapt FILE] [--reserved PATH [--as-data]]
        exit 0: accepted (applied unless --check-only; with --as-data a reserved workflow's new content then moved
        into its proposal); 1: refused, the reasons on stdout
"""

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

EDITABLE = ("ike/", "ike-adblock/src/", "vendor/adblock/__init__.py", "ike_boot.py", "launcher/")
NEVER = ("ike/__init__.py", "ike/updater.py", "ike/extensions.py")
# the translation engine's sandbox and the checks of what it downloads (1.1.41)
TRANSLATION = ("ike/translateworker.py", "ike/translatemodels.py", "ike/translatehw.py")
FROM_OTHERS = ("ike/resources/ubo-scriptlets.json", "ike/resources/darkreader", "ike/resources/icons/",
               "ike/resources/translate-catalog.json")
BUILDERS = {"tools/build-ubo-scriptlets.mjs": "ubo-scriptlets"}   # tools/builder-anchor.py BUILDERS, reversed
YOUTUBE = ("ike/resources/videoads.js", "ike/resources/videorelay.js", "ike/resources/mediahook.js")
BINARY = (".so", ".dll", ".exe", ".key", ".pem", ".zst", ".tar", ".gz", ".zip", ".png", ".jpg", ".ico", ".woff2")
ADDED_TEST = re.compile(r"^tests/test_ai_[a-z0-9_]{1,60}\.py$")
# rule 6: the branches where a component really changes (one component's update), and the
# line of the commit that names the tests adapted there (written by automat-fix.yml, never by an AI)
ADAPT_ON = ("automation/update/",)
ADAPTED = "Tests adapted to the update: "
# rule 9: AUTOMAT's fix branches, where a test proven broken by GitHub's machines may be adapted, and its line
ENV_ON = ("automation/autofix-main", "automation/update/", "automation/builder/")
ADAPTED_ENV = "Tests adapted to GitHub's machines: "
# the areas of tools/test-categories.py AREAS whose tests prove a protection: never adapted to the machines
PROTECTION_AREAS = ("ad blocking", "security and privacy", "updates")
# the proofs of what judges the AIs and of the full chain: never adapted (the verified merge's own list until 2026-12-07)
JUDGE_TESTS = frozenset("tests/%s.py" % name for name in (
    "test_full_chain", "test_full_auto", "test_inventory_guard", "test_automat_part2", "test_automat_priority",
    "test_automat_deadlock", "test_automat_playbook", "test_branch_sweep", "test_lists_recorded"))
NEW_IN = ("ike", "ike/resources", "ike-adblock/src")      # the folders a new file of I.K.E.'s own code may sit in
NEW_CODE = (".py", ".js", ".rs")                          # a new file's kinds tools/fix-guard.py danger_problems reads
# rule 7: AUTOMAT's own programs, and the ones no AI changes even then, each group with its reason
OWN_TOOL = re.compile(r"^tools/[a-z0-9-]+\.(?:py|sh)$")
OWN_FOUND = "AUTOMAT's own tools: AUTOMAT found the error there"     # the commit's line (automat-fix.yml, no AI)
OWN_NEVER = frozenset("tools/%s.py" % name for name in (
    # what judges an AI's change and lets it into main: the rules, the danger checks with what they read (the page
    # scripts' parser, the users' configurations), the merge with its rules for an update's own commits, the review,
    # "Nothing gets worse" (but rule 8), and which tests run, which a change needs and when a result counts
    "automat-rules", "fix-guard", "builder-anchor", "automerge", "ai-review", "no-regression", "mutation-check",
    "js-parse", "env-axes", "update-candidates", "component-manifest",
    "test-select", "test-categories", "shard-tests", "same-tree",
    # the signing, the release and the package, and what the owner reads before signing
    "publish", "make-release", "release-gate", "release-round", "release-notice", "sign-light", "pkgbuild-sync",
    # what holds a key or a token in its own variables while it runs (the danger checks refuse a new line that
    # reads one or reaches out, not a line that passes on one already at hand)
    "autofix-reserve", "ai-quota", "upstream-diff", "opencode-cli",
    # the owner's rules on money, privacy, security verdicts and the archive: only free providers, nothing
    # personal, what a security finding blocks, the archive's branches
    "ai-providers", "provider-check", "check-identities", "vulnerabilities", "security-fix", "branch-sweep"))
# AUTOMAT's own branches (own_branch): the fix of main, the candidates and the security findings' isolated branches;
# the weekly proof's fix and a reserved part's repair are below (PROOF_FIX, RESERVED_PREFIX). Narrower sets are kept
# where they are used, each saying how it differs: tools/autofix-plan.py fixable (main too, but only a candidate or
# a security finding it knows), ADAPT_ON and ENV_ON above (rules 6 and 9: no proof's or reserved part's branch),
# tools/automat-trial.py BESIDE (where a trial is made), tools/branch-sweep.py AFTER_MERGE_PREFIXES (deleted after
# the merge), tools/ai-quota.py NEVER_LOW (prefixes, not branches), and the shell's own list of the dispatch action
# (.github/actions/automat-dispatch: main too, every automation/update/* and automation/builder/*)
FIX_MAIN = "automation/autofix-main"
UPDATE_PREFIX = "automation/update/"
BUILDER_PREFIX = "automation/builder/"
SECURITY_PREFIX = UPDATE_PREFIX + "security-"
# rule 8: the one judge an AI may repair, only on the weekly proof's own fix branch (tools/autofix-plan.py sends the
# proof's failure there) and with the line the workflow writes in the commit (automat-fix.yml, no AI)
PROOF_TOOL = "tools/no-regression.py"
PROOF_FIX = "automation/autofix-proof"
PROOF_FOUND = "Nothing gets worse: the weekly fingerprinting proof found it blind"
# rule 10: a workflow, or a local action its steps use, repaired where AUTOMAT found the error in its own steps; the
# commit's line, followed by ": <the failed workflow>, job <the failed job>" (automat-fix.yml, no AI)
WORKFLOW_FILE = re.compile(r"^\.github/(?:workflows/[a-z0-9-]+\.yml|actions/[a-z0-9-]+/action\.yml)$")
WORKFLOW_FOUND = "A workflow: AUTOMAT found the error in its own steps"
WORKFLOW_NEVER = frozenset((
    # what publishes, signs or makes a release, or tells the owner to sign: the notice, the release's files of the
    # translation engine, the daily candidates (published with the owner's IKE_WORKFLOW_TOKEN)
    ".github/workflows/release-ready.yml", ".github/workflows/translate-engine.yml",
    ".github/workflows/daily-maintenance.yml",
    # what judges a change or lets it into main: the merge, the review, the security checks, the weekly proof of
    # "Nothing gets worse", which tests a change runs (automat-scope) and what hands a result on (automat-dispatch)
    ".github/workflows/automerge.yml", ".github/workflows/ai-review.yml", ".github/workflows/security.yml",
    ".github/workflows/fingerprint-proof.yml", ".github/actions/automat-scope/action.yml",
    ".github/actions/automat-dispatch/action.yml",
    # AUTOMAT's own fix chain and what holds the AI keys: the plan, the rounds, OpenCode's program
    ".github/workflows/autofix.yml", ".github/workflows/automat-fix.yml", ".github/actions/opencode-cli/action.yml",
    # a key or a token beyond the AI keys: the check of IKE_WORKFLOW_TOKEN
    ".github/workflows/health.yml",
    # the archive: the weekly cleanup deletes branches
    ".github/workflows/branch-sweep.yml",
    # what tells the owner and starts the others: the daily check (the ledger issue, the fixes, the merge)
    ".github/workflows/daily-check.yml"))
# rule 11: a reserved part (OWN_NEVER, WORKFLOW_NEVER) repaired on its own branch, never merged by itself; the
# commit's line, followed by ": <the part> (<why AUTOMAT found the error there>)" (automat-fix.yml, no AI)
RESERVED_PREFIX = "automation/reserved/"
RESERVED_FOUND = "A reserved part: AUTOMAT found the error there"
# the branch's id of each kind of reserved part, and back (reserved_branch, reserved_part)
RESERVED_KINDS = (("tool-", "tools/%s.py"), ("workflow-", ".github/workflows/%s.yml"),
                  ("action-", ".github/actions/%s/action.yml"))
# where a reserved workflow's or action's repair is kept as data on its branch (reserved_proposal)
RESERVED_DATA = ".automat/reserved/"


def own_tool(path):
    """One of AUTOMAT's own programs or build scripts an AI may repair when the error is found there (rule 7)."""
    return bool(OWN_TOOL.match(path)) and path not in OWN_NEVER


def own_workflow(path):
    """A workflow, or a local action, an AI may repair when the error is found in its own steps (rule 10)."""
    return bool(WORKFLOW_FILE.match(path)) and path not in WORKFLOW_NEVER


def reserved(path):
    """A part no AI changes but as rule 11 says: a tool of OWN_NEVER, a workflow or an action of WORKFLOW_NEVER."""
    return path in OWN_NEVER or path in WORKFLOW_NEVER


def reserved_branch(path):
    """automation/reserved/<id>: the one branch where the AIs repair this reserved part (rule 11), or ""."""
    for kind, form in RESERVED_KINDS:
        head, tail = form.split("%s")
        if reserved(path) and path.startswith(head) and path.endswith(tail):
            return RESERVED_PREFIX + kind + path[len(head):len(path) - len(tail)]
    return ""


def reserved_part(branch):
    """The reserved part a branch of rule 11 is for (reserved_branch, read back), or ""."""
    rest = str(branch or "")[len(RESERVED_PREFIX):] if str(branch or "").startswith(RESERVED_PREFIX) else ""
    for kind, form in RESERVED_KINDS:
        if rest.startswith(kind) and re.fullmatch(r"[a-z0-9-]+", rest[len(kind):]):
            path = form % rest[len(kind):]
            return path if reserved_branch(path) == branch else ""
    return ""


def own_branch(ref):
    """One of AUTOMAT's own branches, written once (2026-12-21: nine copies had drifted): the fix of main, the weekly
    proof's fix, a reserved part's repair, any automation/update/<name> (CLAUDE.md: "automation/update/*") and a
    builder's branch of a component that has a builder. The verified merge judges its pull request (a reserved
    part's waits for the owner), the scoreboard counts it; the plan fixes a failure there only on a branch whose
    work it knows (tools/autofix-plan.py fixable: a known candidate or a security finding's)."""
    ref = str(ref or "")
    if ref.startswith(BUILDER_PREFIX):
        return bool(_tool("update-candidates").id_of_branch(ref))
    return ref in (FIX_MAIN, PROOF_FIX) or bool(reserved_part(ref)) or \
        (ref.startswith(UPDATE_PREFIX) and len(ref) > len(UPDATE_PREFIX))


def reserved_proposal(part):
    """Where the repair of a reserved workflow or action is kept as data on its branch (rule 11):
    .automat/reserved/<id>/<the part's path with / as __>, never the file GitHub runs; "" for a tool, repaired in
    place (a tool of a branch runs only in jobs without keys)."""
    branch = reserved_branch(part)
    if not branch or not part.startswith(".github/"):
        return ""
    return RESERVED_DATA + branch[len(RESERVED_PREFIX):] + "/" + part.replace("/", "__")


def proposed_part(path):
    """The reserved workflow or action a proposal stands for (reserved_proposal, read back), or ""."""
    part = str(path or "").rsplit("/", 1)[-1].replace("__", "/")
    return part if str(path or "").startswith(RESERVED_DATA) and reserved_proposal(part) == path else ""


def reserved_file(part):
    """The one file a repair of this reserved part writes on its branch: its proposal for a workflow or an action,
    the part itself for a tool ("" for no reserved part)."""
    return reserved_proposal(part) or (part if reserved_branch(part) else "")


def keep_as_data(repo, part):
    """Rule 11: a reserved workflow or action the AI's accepted patch changed is kept as data: its new content into
    its proposal, the part back as the commit had it, so nothing new can run on the branch. Nothing for a tool."""
    data, path = reserved_proposal(part), Path(repo) / part
    if not data or not path.is_file() or path.is_symlink():
        return
    new = path.read_bytes()
    git(repo, "checkout", "HEAD", "--", part)
    if path.read_bytes() != new:
        (Path(repo) / data).parent.mkdir(parents=True, exist_ok=True)
        (Path(repo) / data).write_bytes(new)


def reserved_line(path, why):
    """Rule 11's line of a commit: the reserved part and why AUTOMAT found the error there (automat-fix.yml)."""
    return "%s: %s (%s)" % (RESERVED_FOUND, path, " ".join(str(why).split())[:300])


def reserved_in(message):
    """{the reserved part: why} the rule 11 lines of a commit name (reserved_line)."""
    return dict(re.findall(r"^%s: (\S+) \((.*)\)$" % re.escape(RESERVED_FOUND), message or "", re.M))


def proves_reserved(path, part):
    """A test that proves the reserved part (rule 11): the proofs of what judges the AIs (JUDGE_TESTS) and the part's
    own test files (tests/test_<its name>*.py); never changed by its repair."""
    name = Path(part).parent.name if Path(part).name == "action.yml" else Path(part).stem
    return path in JUDGE_TESTS or path.startswith("tests/") and Path(path).name.startswith(
        "test_" + name.replace("-", "_"))


def adaptable(branch, failing, environment=()):
    """The test files a fix of this branch may adapt: the files of its failing tests when a component really
    changes there (rule 6), and on any of AUTOMAT's fix branches those of its failing tests proven broken by
    GitHub's machines (rule 9: their ids in environment), never a protection's (protection_test); but the proofs
    of what judges the AIs (JUDGE_TESTS), else none."""
    branch = str(branch)
    if branch.startswith(ADAPT_ON):
        files = {t.split("::", 1)[0] for t in failing}
    elif branch == ENV_ON[0] or branch.startswith(ENV_ON[1:]):
        proven = set(environment)
        files = {t.split("::", 1)[0] for t in failing if t in proven}
        files = {f for f in files if not protection_test(f)}
    else:
        return []
    return sorted(f for f in files if re.fullmatch(r"tests/test_\w+\.py", f) and f not in JUDGE_TESTS)


def protection_test(path):
    """A test that proves a protection (rule 9): the proofs of what judges the AIs, the tests of the tools no AI
    changes (OWN_NEVER), "Nothing gets worse", and the tests of PROTECTION_AREAS (tools/test-categories.py)."""
    name = Path(path).name
    never = tuple("test_%s" % Path(tool).stem.replace("-", "_") for tool in sorted(OWN_NEVER))
    return path in JUDGE_TESTS or name.startswith(never + ("test_no_regression",)) or \
        _tool("test-categories").area_of(path) in PROTECTION_AREAS


def workflow_line(path, job):
    """Rule 10's line of a commit: the failed workflow and its job (written by automat-fix.yml, never by an AI)."""
    return "%s: %s, job %s" % (WORKFLOW_FOUND, path, job)


def workflow_jobs(message):
    """{(the failed workflow, its job)} the rule 10 lines of a commit name (workflow_line)."""
    return set(re.findall(r"^%s: (\.github/workflows/[a-z0-9-]+\.yml), job (.+)$" % re.escape(WORKFLOW_FOUND),
                          message or "", re.M))


# an answer to a failure that names no test (tools/automat-fix.py judge "untested": a build, a builder, a step) proves
# nothing by the quick checks: the job that failed must pass on the fix's own commit before the merge (2026-12-07, PR
# #540: a fix of the translation runtime's build would have merged on Tests alone, its build never made again). The
# commit's line, written by automat-fix.yml (no AI), is only ever a further condition (tools/automerge.py
# unproven_jobs). Only a workflow whose run on a branch of the automation is a rehearsal that publishes nothing
# (daily-maintenance.yml: its candidates built, nothing pushed) is started there for it; a failure of any other
# workflow has no proof before the merge, and its next run on main is the proof (docs/automat/JUDGE.md)
PROOF_NEEDED = "Proof: the failed job must pass on this commit"
REPLAYABLE = ("tests.yml", "arch.yml", "arch-testing.yml", "security.yml", "daily-maintenance.yml")
_JOB = re.compile(r"^## Job `([\w .()/,:+-]{1,120})`", re.M)
# the plan's failure ends where the notes AUTOMAT adds begin (tools/automat-memory.py signature): never read past it
_NOTES = re.compile(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                    r"|The fix of this attempt's last round|Every error of (?:these tests|the failed step))")


def failed_jobs(failure, workflows=Path(".github/workflows")):
    """[(the workflow's file, its failed job)] the plan's failure names, the workflow found by its name; [] when
    none (the jobs a fix's verification waits for, tools/automat-memory.py settle). A failure that names failing
    tests is the whole run's, job "": the job that runs a test is not the same from run to run (Tests' shards are
    balanced by their durations, tools/shard-tests.py). So is one with a failed job not read here (a name _JOB
    does not know): the whole run is still to pass, never less."""
    head = _NOTES.split(failure or "", 1)[0]
    name = re.search(r"^- Workflow: (.{1,120})$", head, re.M)
    if not name:
        return []
    for path in sorted(Path(workflows).glob("*.yml")):
        own = re.search(r"^name: (.+)$", path.read_text("utf-8", "replace"), re.M)
        if own and own.group(1).strip() == name.group(1).strip():
            if _tool("autofix-inner").failing_tests(head):
                return [(path.name, "")]
            jobs = _JOB.findall(head)
            return [(path.name, job) for job in (dict.fromkeys(jobs) if len(jobs) == head.count("\n## Job ") else [""])]
    return []


WHOLE_RUN = "the whole run"


def proof_lines(failure, workflows=Path(".github/workflows")):
    """The commit's lines of an untested fix (PROOF_NEEDED): each failed job of a REPLAYABLE workflow, or its whole
    run (job "", failed_jobs)."""
    return ["%s: .github/workflows/%s, %s" % (PROOF_NEEDED, name, "job " + job if job else WHOLE_RUN)
            for name, job in failed_jobs(failure, workflows) if name in REPLAYABLE]


def proof_jobs(message):
    """{(the failed workflow, its job)} a commit's proof lines name (proof_lines; job "" for the whole run)."""
    found = re.findall(r"^%s: (\.github/workflows/[a-z0-9-]+\.yml), (?:job (.+)|%s)$" % (
        re.escape(PROOF_NEEDED), re.escape(WHOLE_RUN)), message or "", re.M)
    return {(path, job) for path, job in found}


def adapted_in(message):
    """The tests a commit of the simple chain says it adapted (ADAPTED, ADAPTED_ENV), as a set."""
    found = re.findall(r"^(?:%s|%s)(.+)$" % (re.escape(ADAPTED), re.escape(ADAPTED_ENV)), message or "", re.M)
    return {name.strip() for line in found for name in line.split(",") if name.strip()}


def allowed_path(path, youtube=False, new=False, adapt=(), own=False, proof=False, workflow=False, reserved=""):
    """Why this file may not be changed by an AI ("" when it may). new: the file is added by the patch (a new
    test of ADDED_TEST, or code of NEW_CODE in a folder of NEW_IN: rules 4 and 5). adapt: the failing tests' files
    a fix may adapt (rules 6 and 9). own: AUTOMAT found the error in its own tools (rule 7). proof: the weekly
    fingerprinting proof found tools/no-regression.py blind, and this is its own fix branch (rule 8). workflow:
    AUTOMAT found the error in a workflow's own steps (rule 10). reserved: the reserved part AUTOMAT found the error
    in, on its own branch (rule 11)."""
    if path.startswith("/") or ".." in Path(path).parts or Path(path).parts[:1] == (".git",):
        return "outside the repository"
    if reserved and path == reserved_proposal(reserved):
        return ""                        # rule 11: the reserved workflow's repair, kept as data (keep_as_data)
    if new and ADDED_TEST.match(path):
        return ""
    if new and not path.startswith("tests/") and (str(Path(path).parent) not in NEW_IN or not path.endswith(NEW_CODE)):
        return "a new file may only be %s directly in %s (or one new test tests/test_ai_<name>.py)" % (
            " or ".join(NEW_CODE), ", ".join(n + "/" for n in NEW_IN))
    if reserved and proves_reserved(path, reserved):
        return "a test that proves the reserved part being repaired (never changed by its repair)"
    if path in adapt and not new:
        return ""
    if path.startswith("tests/"):
        return "a test (the tests are the judge: never changed by an AI)"
    if path in BUILDERS:
        return ""                        # its lines are read by check(): only the re-anchoring rule
    if path == reserved and reserved_branch(path) and not new:
        return ""
    if (own_tool(path) and own or path == PROOF_TOOL and proof) and not new:
        return ""
    if path in OWN_NEVER:
        return "what judges, tests, signs or pays (never changed by an AI)"
    if path.startswith("tools/"):
        return "one of AUTOMAT's tools (only when AUTOMAT found the error there, and never a new one)"
    if own_workflow(path) and workflow and not new:
        return ""
    if path in WORKFLOW_NEVER:
        return "a workflow that publishes, judges, holds a key or keeps the archive (never changed by an AI)"
    if path.startswith(".github/"):
        return "a workflow (only when AUTOMAT found the error in its own steps, and never a new one)"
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


def _tool(name):
    """One of AUTOMAT's tools beside this file, loaded by its path."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("rules_" + name.replace("-", "_"),
                                                  Path(__file__).resolve().parent / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _guard():
    return _tool("fix-guard")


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


def danger(repo, paths, base="HEAD", reserved=""):
    """The dangerous parts of the AI's change of these files, from base to the work tree (fix-guard); reserved: the
    part rule 11 lets it repair, judged by its own limits."""
    fg, out = _guard(), []
    for path in sorted(paths):
        if path.startswith("tests/") or path in BUILDERS:
            continue                  # a new test never ships; the Node builder has its own rule (builder-anchor)
        p = Path(repo) / path
        if not p.is_file() or p.is_symlink():
            continue
        old = git(repo, "show", "%s:%s" % (base, path))
        out += fg.danger_problems(path, old.stdout if old.returncode == 0 else "", p.read_text("utf-8", "replace"),
                                  reserved=path == reserved)
    return out


def _anchor():
    return _tool("builder-anchor")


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


# --- rule 6: a test adapted to an update is never weakened ---------------------------------------------

# a skip or an expected failure, in code (the bare word "skip" in a comment is fine)
WEAKENING = re.compile(r"\bpytest\s*\.\s*(skip|xfail|importorskip)\b|\bmark\s*\.\s*(skip|skipif|xfail)\b"
                       r"|\bunittest\s*\.\s*skip|\b(skipif|xfail|importorskip|SkipTest|skipTest|skipIf|skipUnless"
                       r"|expectedFailure)\b|\.\s*skip\b|\bskip\s*\(")
# a test adapted to an update changes what it expects, never what it does (2026-12-19, JAMS.md 34: a licence test
# made to run the writer of the files it checks, so it could never fail): no program started, no file written
ACTING = re.compile(r"\bsubprocess\s*\.\s*(?:run|call|check_call|check_output|Popen|getoutput|getstatusoutput)\b"
                    r"|\bos\s*\.\s*(?:system|popen|spawn\w*|remove|unlink|rename|replace)\s*\(|\bshutil\s*\.\s*\w+\s*\("
                    r"|\.\s*(?:write_text|write_bytes|unlink|rename|replace|touch)\s*\(|\bopen\s*\([^)\n]*['\"][wax]")
# an assertion that can never fail (1.1.18), when the line does not parse alone
TRIVIAL_ASSERT = re.compile(r"^\s*assert\s*\(?\s*(True|1|not\s+(False|None|0))\s*\)?\s*(,.*)?(#.*)?$")
TEST_DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w*)\s*\(")
TEST_CLASS = re.compile(r"^\s*class\s+(Test\w*)\b")
# tests removed, replaced or stopped by code (1.1.18, two reviews): `del test_x`
# anywhere on the line, a test name assigned, delattr (but monkeypatch's),
# globals()/vars(), getattr on pytest/unittest or with a name built from pieces,
# pytest's internals, an exec or exit of the whole run, statements chained with
# `;` around a deletion, an emptied parameter list ([:0]), code that never runs
# (`if False:`), a one-line `if ...: return`. Searched in the whole raw line,
# comments and strings included.
TEST_TAMPERING = re.compile(
    r"\bdel\b[^=\n]*\btest_"
    r"|(?:^|[;,(])\s*\*?test_\w+\s*(?:,[^=\n]*)?(?::[^=\n]*)?[-+*/%|&^@]?=(?!=)"
    r"|(?<!monkeypatch\.)\bdelattr\s*\(|\bglobals\s*\(\s*\)|\bvars\s*\(\s*\)"
    r"|\bgetattr\s*\(\s*(pytest|unittest)\b|@\s*getattr\b|\bgetattr\s*\([^)\n]*['\"]\s*\+?\s*['\"]"
    r"|\b_pytest\b|\bruntest\b|\boutcomes\b|\bSkipped\b"
    r"|\bos\s*\.\s*exec|\bexec[lv]p?e?\s*\(|\b_exit\b|\bpytest\s*\.\s*exit\b"
    r"|;.*\b(del|pop|globals|vars|delattr|setattr)\b|\b(del|pop|globals|vars|delattr|setattr)\b.*;"
    r"|\[\s*(?:0\s*)?:\s*0\s*\]"
    r"|^\s*(?:el)?if\s*\(?\s*(?:False|0|None|not\s+True)\s*\)?\s*:|^\s*while\s+(?:False|0)\s*:"
    r"|^\s*if\b.*:\s*return\b"
    # 1.1.18, third review: an empty parameter list given in place, a module
    # that tells pytest not to collect it, pytest hooks or plugins in a test
    # module, an assertion error caught and dropped, a test removed through the
    # module itself, pytest's or the harness's own functions replaced
    r"|\bparametrize\s*\(\s*(?:\"[^\"]*\"|'[^']*'|\([^)]*\)|\[[^\]]*\])\s*,\s*"
    r"(?:\[\s*\]|\(\s*\)|\{\s*\}|(?:list|tuple|set|dict)\s*\(\s*\))\s*[,)]"
    r"|\bargvalues\s*=\s*(?:\[\s*\]|\(\s*\))"
    r"|\b__test__\b|\bpytest_plugins\b|\bdef\s+pytest_\w+|^\s*pytest_\w+\s*="
    r"|\bexcept\b[^:\n]*\bAssertionError\b|\bsuppress\s*\([^)\n]*\b(?:AssertionError|Exception|BaseException)\b"
    r"|\bsys\s*\.\s*modules\s*\[\s*__name__\s*\]|__dict__\s*(?:\.\s*(?:pop|popitem|clear|update|setdefault)\b"
    r"|\[[^\]\n]*\]\s*=(?!=))|\bsetattr\s*\([^)\n]*['\"]test_"
    r"|\bsetattr\s*\(\s*['\"]?(?:pytest|unittest|harness|conftest|builtins)\b"
    r"|(?<![\w.])(?:pytest|unittest|harness|conftest|builtins)\s*(?:\.\s*\w+\s*)+[-+*/%|&^@]?=(?!=)"
    # audit of #65: a skip imported under another name, attributes set through
    # type.__setattr__, pytest under another name or its own item classes, and
    # output written at exit to fool the count of tests ("No tests lost")
    r"|\bimport\b[^#\n]*\b(?:skip|xfail|importorskip|exit|fail)\b|\b__(?:set|del)attr__\b"
    r"|\bimport\s+_?pytest\s+as\b|\b_?pytest\s*\.\s*(?:Function|Item|Collector|Session|Module|Class|Package)\b"
    r"|\batexit\b|\bos\s*\.\s*write\s*\(\s*[12]\b")


def weakened(repo, patch_text):
    """Why the patch's changes of tests weaken them (empty: they do not): a skip or xfail added, tests removed or
    stopped by code, more assertions removed than added, and what weakened_tests and emptied_parameters find (rule 6:
    a test adapted to an update)."""
    reasons, asserts = [], {}
    for current, sign, code in patch_lines(patch_text):
        if not current.startswith("tests/"):
            continue
        if sign == "+":
            if WEAKENING.search(code):
                reasons.append("%s: adds a skip or xfail: %s" % (current, code.strip()[:120]))
            if TEST_TAMPERING.search(code):
                reasons.append("%s: removes or stops tests by code: %s" % (current, code.strip()[:120]))
            if ACTING.search(code):
                reasons.append("%s: starts a program or writes a file (an adapted test changes what it expects): %s"
                               % (current, code.strip()[:120]))
            if code.lstrip().startswith("assert"):
                asserts[current] = asserts.get(current, 0) + 1
        elif sign == "-" and code.lstrip().startswith("assert"):
            asserts[current] = asserts.get(current, 0) - 1
    for path, balance in sorted(asserts.items()):
        if balance < 0:
            reasons.append("%s: %d assertion(s) removed" % (path, -balance))
    return reasons + weakened_tests(patch_text) + emptied_parameters(repo, patch_text)


_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
_ESCAPES = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11, "\\": 92, '"': 34}


def unquote(text):
    """A file name as git writes it: plain, or quoted with C escapes (\\t, \\",
    \\164 in octal...). Git reads "\\164ests/x" as tests/x, and so must the
    checks (1.1.18, third review)."""
    if not (len(text) >= 2 and text.startswith('"') and text.endswith('"')):
        return text
    out, body, i = bytearray(), text[1:-1], 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            if nxt in "01234567":
                digits = re.match(r"[0-7]{1,3}", body[i + 1:]).group(0)
                out.append(int(digits, 8) & 0xFF)
                i += 1 + len(digits)
                continue
            out.append(_ESCAPES.get(nxt, ord(nxt) if ord(nxt) < 128 else 63))
            i += 2
            continue
        out += c.encode("utf-8")
        i += 1
    return out.decode("utf-8", "replace")


def _header_path(text):
    return unquote(text.split("\t", 1)[0].strip())


def patch_lines(patch_text):
    """(path, sign, text) of each line inside the hunks of a patch, and
    (path, "@@", "") at the start of each hunk.

    Read as git apply reads it (1.1.18): a hunk holds exactly the number of
    lines its "@@ -a,b +c,d @@" header says, so a line of content that looks
    like a header ("+++ x", from an added "++ x") is content. Until 1.1.18 such
    a line was taken for the next file and blinded every check of the rest of
    it. Lines are split on "\\n" only, as git does."""
    path, old_path, old_left, new_left = None, None, 0, 0
    for line in patch_text.split("\n"):
        if old_left > 0 or new_left > 0:
            sign = line[:1] or " "
            if sign == "\\":                 # "\ No newline at end of file"
                continue
            if sign == " ":
                old_left, new_left = old_left - 1, new_left - 1
            elif sign == "-":
                old_left -= 1
            elif sign == "+":
                new_left -= 1
            else:                             # not a hunk line: the hunk is over
                old_left = new_left = 0
                continue
            yield path or "", sign, line[1:]
            continue
        if line.startswith("diff --git "):
            path = old_path = None
        elif line.startswith("--- "):
            old_path = _header_path(line[4:]).removeprefix("a/")
        elif line.startswith("+++ "):
            new = _header_path(line[4:])
            path = old_path if new == "/dev/null" else new.removeprefix("b/")
        elif line.startswith("@@"):
            m = _HUNK.match(line)
            if m:
                old_left = int(m.group(1)) if m.group(1) is not None else 1
                new_left = int(m.group(2)) if m.group(2) is not None else 1
                yield path or "", "@@", line           # the whole header: its lines and its context


def _code(line):
    return line.split("#", 1)[0].rstrip()


def _same_sides(code):
    """An assertion comparing a thing with itself: `assert x == x`."""
    m = re.match(r"^\s*assert\s+\(?\s*([^,#]+?)\s*(==|is|<=|>=)\s*([^,#]+?)\s*\)?\s*(,.*)?(#.*)?$", code)
    return bool(m) and m.group(1) == m.group(3)


def _always_true(node):
    """An expression that is true whatever the code does: a true constant, a
    non-empty tuple (`assert (cond, 'msg')`), `... or True`, `x == x`."""
    if isinstance(node, ast.Constant):
        return bool(node.value)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set, ast.Dict)):
        return bool(getattr(node, "elts", None) or getattr(node, "keys", None))
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        return any(_always_true(v) for v in node.values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and isinstance(node.operand, ast.Constant):
        return not node.operand.value
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and \
            isinstance(node.ops[0], (ast.Eq, ast.Is, ast.LtE, ast.GtE)):
        return ast.dump(node.left) == ast.dump(node.comparators[0])
    return False


def never_fails(code):
    """An added `assert` that can never fail (1.1.18, two reviews). Read with
    Python's own parser when the line is a whole statement, by pattern when not."""
    if not re.match(r"^\s*assert\b", code):
        return False
    try:
        tree = ast.parse(code.strip())
    except (SyntaxError, ValueError):
        return bool(TRIVIAL_ASSERT.match(code)) or _same_sides(code) or \
            bool(re.search(r"\bor\s+(True|1)\b", code)) or bool(re.match(r"^\s*assert\s*\(.*,.*\)\s*(#.*)?$", code))
    stmt = tree.body[0] if tree.body else None
    return isinstance(stmt, ast.Assert) and _always_true(stmt.test)


def _indent(code):
    return len(code) - len(code.lstrip(" \t"))


# decorators that keep a test a test: pytest's marks (a skip or xfail among them
# is refused by WEAKENING) and mock's patches. Any other one added on a test may
# replace it (a fixture, a property, a skipif kept in a name: @needs_engine).
KEEPS_A_TEST = re.compile(r"^\s*@\s*(?:pytest\s*\.\s*)?mark\s*\.|^\s*@\s*(?:unittest\s*\.\s*)?(?:mock\s*\.\s*)?patch\b")


def weakened_tests(patch_text):
    """Tests weakened other than by a removed assertion (1.1.18): a test function
    removed or renamed, an assertion that cannot fail, a `return` added at the
    top of a test body (before its first statement); since the third review
    also a `return` anywhere in the body of a test (not in a nested block), an
    assertion moved into a block (`if`, `try`, `with`, a loop: re-indented
    deeper), and a decorator added on a test other than a mark or a patch."""
    reasons, removed, added = [], {}, set()
    state, quote = None, ""
    test = None                               # (indentation of its def, of its body) in the new file
    decorators = []                           # the decorator lines just above, (sign, code)
    moved = {}                                # (file, assertion) -> ([removed indents], [added indents])
    for current, sign, code in patch_lines(patch_text):
        if sign == "@@":
            state, test, decorators = None, None, []      # a hunk may start anywhere: no assumption
            continue
        if not current.startswith("tests/"):
            continue
        found = TEST_DEF.match(code)
        if code.strip().startswith("assert"):
            sides = moved.setdefault((current, code.strip()), ([], []))
            if sign in ("-", "+"):
                sides[sign == "+"].append(_indent(code))
        if sign == "-":
            if found:
                removed.setdefault(found.group(1), current)
            continue
        stripped = code.strip()
        # the body of the test this line is in (the new file: context and added lines)
        if stripped and not stripped.startswith("#"):
            if found or TEST_CLASS.match(code):
                for d_sign, d_code in decorators:
                    if d_sign == "+" and not KEEPS_A_TEST.match(d_code):
                        reasons.append("%s: adds a decorator that may replace a test: %s"
                                       % (current, d_code.strip()[:120]))
            decorators = decorators + [(sign, code)] if stripped.startswith("@") else []
            if found:
                test = [_indent(code), None]
            elif test and _indent(code) <= test[0] and not stripped.startswith(("@", ")", "]", "}")):
                test = None
            elif test and test[1] is None:
                test[1] = _indent(code)
            if test and test[1] is not None and sign == "+" and _indent(code) == test[1] \
                    and re.match(r"^return\b", stripped) and state != "body":
                reasons.append("%s: adds a return in the body of a test (the lines after it never run): %s"
                               % (current, stripped[:120]))
        if sign == "+" and found:
            added.add(found.group(1))
        if sign == "+" and never_fails(code):
            reasons.append("%s: adds an assertion that cannot fail: %s" % (current, code.strip()[:120]))
        # where we are in a test: its signature, the start of its body, its docstring
        stripped = code.strip()
        if found:
            state = "body" if _code(code).endswith(":") else "signature"
        elif state == "signature":
            if _code(code).endswith(":"):
                state = "body"
        elif state == "doc":
            if quote in stripped:
                state = "body"
        elif state == "body":
            if not stripped or stripped.startswith("#"):
                continue
            opening = re.match(r"^[rRbBuU]?(\"\"\"|''')", stripped)
            if opening:
                quote = opening.group(1)
                if stripped.count(quote) < 2:
                    state = "doc"
                continue
            if sign == "+" and re.match(r"^return\b", stripped):
                reasons.append("%s: adds an early return at the top of a test: %s" % (current, stripped[:120]))
            state = None
    for name, path in sorted(removed.items()):
        if name not in added:
            reasons.append("%s: test removed or renamed: %s" % (path, name))
    # an assertion removed and added again deeper: now under an `if`, a `try`
    # whose except drops it, a `with` or a loop that may never run
    for (path, text), (gone, back) in sorted(moved.items()):
        if gone and back and max(back) > min(gone):
            reasons.append("%s: an assertion moved into a block (if, try, with, loop): %s" % (path, text[:120]))
    return reasons


def emptied_parameters(repo, patch_text):
    """A list a test is parametrized with, emptied where it is defined
    (`REAL = []` for `@pytest.mark.parametrize('n', REAL)`): pytest then runs
    no case of it (third review of 1.1.18)."""
    reasons, names = [], {}
    for current, sign, code in patch_lines(patch_text):
        m = re.match(r"^(\w+)\s*(?::[^=]*)?=\s*(?:\[\s*\]|\(\s*\)|\{\s*\}|(?:list|tuple|set|dict)\s*\(\s*\))\s*(?:#.*)?$",
                     code)
        if sign == "+" and current.startswith("tests/") and m:
            names.setdefault(current, set()).add(m.group(1))
    for path, found in sorted(names.items()):
        try:
            before = (Path(repo) / path).read_text("utf-8", "replace") if not (Path(repo) / path).is_symlink() else ""
        except OSError:
            before = ""
        added = "\n".join(code for p, sign, code in patch_lines(patch_text) if p == path and sign == "+")
        for name in sorted(found):
            if re.search(r"\bparametrize\s*\([^)]*\b%s\b" % re.escape(name), before + "\n" + added):
                reasons.append("%s: empties the parameters of a test: %s" % (path, name))
    return reasons


def check(repo, patch_text, youtube=False, base=None, adapt=(), own=False, proof=False, workflow=False, reserved=""):
    """The reasons the patch is refused (empty: accepted). When the patch is already in the work tree, its danger
    too (from base: the AI's whole change on the branch). adapt: the tests it may adapt (rules 6, 9). own: AUTOMAT
    found the error in its own tools (rule 7). proof: the weekly proof's own fix branch (rule 8). workflow: AUTOMAT
    found the error in a workflow's own steps (rule 10). reserved: the reserved part of rule 11's branch."""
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
        why = allowed_path(path, youtube=youtube, new=path in created, adapt=adapt, own=own, proof=proof,
                           workflow=workflow, reserved=reserved)
        if proposed_part(path):
            why = "a reserved part's proposal (written by AUTOMAT from a change of the part itself, never by a patch)"
        if why:
            reasons.append("%s: %s" % (path, why))
    if set(files) & set(adapt):
        reasons += weakened(repo, patch_text)
    named = set(changed_lines(patch_text))
    for path in sorted(named - set(files) - {"/dev/null"}):
        reasons.append("%s: the patch names a file in a way git reads differently" % path)
    for path, rows in changed_lines(patch_text).items():
        if path in BUILDERS:
            why = _anchor().problem(BUILDERS[path], "\n".join(t for s, t in rows if s == "-"),
                                    "\n".join(t for s, t in rows if s == "+"))
            if why:
                reasons.append("%s: the builder's change is dangerous (%s)" % (path, why))
        if any(sign == "+" and SECRET.search(text) for sign, text in rows):
            reasons.append("%s: a key or token in the added lines" % path)
    if applied and not reasons:
        reasons += danger(repo, files, base or ai_base(repo), reserved)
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
    ap.add_argument("--proof", action="store_true", help="the weekly fingerprinting proof's own fix branch (rule 8)")
    ap.add_argument("--workflow", action="store_true",
                    help="AUTOMAT found the error in a workflow's own steps (rule 10)")
    ap.add_argument("--base", help="the commit the AI's whole change is judged from (default: ai_base)")
    ap.add_argument("--adapt", help="a file that lists the tests this fix may adapt (rules 6 and 9), one a line")
    ap.add_argument("--reserved", default="", help="the reserved part of rule 11's branch (reserved_part)")
    ap.add_argument("--as-data", action="store_true",
                    help="once applied, a reserved workflow's new content kept as data (rule 11: keep_as_data)")
    a, _rest = ap.parse_known_args(argv)        # the old checker's options (--related, --auto...) change nothing
    text = Path(a.patch).read_text("utf-8", errors="replace")
    if not text.strip():
        print("an empty patch: nothing to apply")
        return 1
    base, adapt = a.base or ai_base(a.repo), listed(a.adapt)
    part = a.reserved if reserved_branch(a.reserved) else ""
    reasons = check(a.repo, text, a.youtube, base, adapt, a.own, a.proof, a.workflow, part)
    if reasons:
        print("Patch refused by AUTOMAT's rules:\n" + "\n".join("- " + r for r in reasons))
        return 1
    if not a.check_only and git(a.repo, "apply", "--check", "-", stdin=text).returncode == 0:
        done = git(a.repo, "apply", "-", stdin=text)
        if done.returncode:
            print("the patch could not be applied: " + done.stderr.strip()[:300])
            return 1
        reasons = check(a.repo, text, a.youtube, base, adapt, a.own, a.proof, a.workflow, part)   # now in the tree too
        if reasons:
            git(a.repo, "apply", "--reverse", "-", stdin=text)
            print("Patch refused by AUTOMAT's rules:\n" + "\n".join("- " + r for r in reasons))
            return 1
        if a.as_data and part:
            keep_as_data(a.repo, part)
    print("accepted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
