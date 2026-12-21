#!/usr/bin/env python3
"""The merge of the automation's own fully verified pull requests (no AI here).

Called by .github/workflows/automerge.yml, from main's own copy of this file: a
pull request cannot change the rules it is judged by, and no agent merges its
own work. Each run is one pass over every open pull request of the automation
(judge_all, 2026-12-21): whatever starts it (a check that ended, a dispatch, a
push to main, the hour) only wakes it, and one queue holds every pass.

**The verified merge** (2026-11-22, the owner's decision: "the workflow merges
by itself when everything is green and verified, then the signing notice").
Only the automation's own pull requests, and only when FULLY VERIFIED:

- an AutoFix fix (automation/autofix-main: every commit one the fix wrote
  itself) or an isolated update (automation/update/...: a component's own
  "update:" commit, "security: ... (cargo update, no AI)" commits and the
  automatic fix's), in this repository, into main;
- every check of its last commit ended and passed, and "tests", "sandbox",
  "rust-advisories" (Security) and "Arch Linux" are among them;
- every category tools/test-categories.py requires (every one of its CATEGORIES, one rule for every change) passed on
  that commit: nothing "not
  verified", the licences included (the "Licences" step: cargo-deny and the
  licence files), and no skipped test that no other check of the commit runs
  (unexpected_skips);
- no test file changed or removed (but the simple chain's one new test and a test it adapted to an update, or to
  GitHub's machines where they are proven to have broken it, read again here: ai_test, environment_tests) and no
  workflow; the update's commits change only what an
  update may change (UPDATE_COMMITS; tools/update-candidates.py commit_problem), the
  version files only by the version; the AI's files follow AUTOMAT's simple
  rules (tools/automat-rules.py, the one list of what an AI may change);
- security is judged on the pull request's own commit only (2026-12-07, the
  owner: "when AUTOMAT finds updates they must be integrated in the browser"):
  its own "sandbox" and "rust-advisories" checks and their categories above.
  An open issue or a ledger entry about anything else never holds it, nor the
  pull request that fixes it;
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
After a merge the same pass judges the other open pull requests of the
automation, so they converge one after another; release-ready.yml says once per
version that it is ready to sign.

Then it is merged with the workflow's token at exactly that commit, and the
tests, the security tests and the Arch tests of main start; when they pass,
release-ready.yml tells the owner a version is ready to sign (tests.yml and
security.yml, job merge-ready). Signing and publishing stay with the owner.

Every pull request of a person (ChatGPT's included) waits for the owner's
order (CLAUDE.md): this file never judges it. The version files of the
automatic fix of main change exactly as the automation raises the version
(hunks read by their counts).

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
wrapper where the update changed it too (ike-adblock/src/*.rs) with nothing
dangerous added (wrapper_problem: fix-guard's danger checks). A fix for Arch's testing packages
(automation/update/arch-testing-<date>) needs "Arch Linux (testing)" too.

**The full automation** (2026-11-22, the owner's words: "human intervention only for the
signature; I.K.E. looks for its updates, installs, tests and fixes them by itself on GitHub; 100%
work of a team of AIs", and: "no automatic cancelling: the automation must be able to repair
everything, even with many attempts; nothing stays behind"). judge() is the verdict main() acts on:
decide(), and for a pull request with a commit an AI wrote (ai_requirements):

- AUTOMAT's simple rules (tools/automat-rules.py and the danger checks of tools/fix-guard.py,
  danger_problems) on the AI's files, written by AUTOMAT's simple chain (simple_requirements); an AI
  commit of any other kind is a person's (the category "no-regression", the differential check "Nothing gets
  worse", is one of the categories decide() already requires);
- one AI reviewer of another free provider than the author's approved this very commit
  (tools/ai-review.py: a status "ai-review" of the workflow and its comment);
- on the weekly fingerprinting proof's own fix branch (tools/automat-rules.py rule 8, the owner, 2026-12-07), where
  an AI may repair tools/no-regression.py: the proof passed on this very commit and the commit's tool measures every
  key main's measures (it may only see more: sees_less);
- a workflow an AI repaired where AUTOMAT found the error in its own steps (tools/automat-rules.py rule 10, the owner,
  2026-12-07, option A): every commit that touches it carries the workflow's line (ai_workflow), two reviewers of two
  other providers approved it (tools/ai-review.py WORKFLOW_REVIEWS), and the job that failed passed on this very
  commit, its workflow started on the branch when it had not run there (failed_job_unproven, runs_of, start_owed);
- a reserved part an AI repaired on its own branch (tools/automat-rules.py rule 11, the owner, 2026-12-07: a tool of
  OWN_NEVER, a workflow of WORKFLOW_NEVER): every commit that touches it is the simple chain's with its line
  (reserved_there), within the limits no AI passes (fix-guard's danger checks), two reviewers of two other
  providers approved it; a workflow or an action only as data (its proposal under .automat/reserved/, judged against
  main's file), never a file under .github/ (_files_problem: nothing of it runs before the owner approves it). Then judge() says "reserved" and it is never merged here, nor by merge_it: it stays open
  with the label automat-reserved and one note, is never retried once ready, and the owner approves and merges it
  while signing (tools/publish.py, reserved_ready; the signing notice lists it first).

Nothing waits for a person any more, and nothing is closed or dropped: a pull request that is not
merged gets one informational comment (no action asked) saying why and what happens next
(next_step): the automatic fix tries again with the reasons (tools/autofix-plan.py), the candidate is rebuilt
from main (the daily maintenance), its checks are started again once (2026-12-07: a commit still not fully
verified after that, or with a required test skipped, goes to the automatic fix), or main is merged in with the files in
conflict taken from main (refresh: "conflicts as main's") and the version files and CHANGELOG moved to main's
unpublished version, or past main's published one ("version raised": an AI may never change the version, so a
branch the daily maintenance does not rebuild gets the raise here, as tools/prepare-maintenance.py makes it). The
ledger shows these as "retrying" (tools/maintenance-ledger.py reads the comment's
verdict mark). A commit with a note is judged again when its checks ran since, and on each new day.

    automerge.py --repo OWNER/NAME [--sha SHA] [--dry-run]      (SHA: the commit whose checks woke the pass)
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
FAILED_IN = re.compile(r'^autofix: attempt \d+ after a failure of "([^"]+)"')   # the workflow it answered
TRIAL = re.compile(r"\btrials?\b", re.I)          # the word, not a part of another ("industrial")
VERSION = re.compile(r"\d+\.\d+\.\d+(?:-\d+)?")
VERSION_LINES = {
    "ike/__init__.py": re.compile(r'^__version__ = "\d+\.\d+\.\d+"$'),
    "PKGBUILD": re.compile(r"^pkg(ver|rel)=[0-9.]+$"),
    # the two lines tools/prepare-maintenance.py writes
    "README.md": re.compile(r"^\*\*Version \d+\.\d+\.\d+\*\* - see \[CHANGELOG\.md\]\(CHANGELOG\.md\)\.$"
                            r"|^[^`]*ike-browser-\d+\.\d+\.\d+-\d+-x86_64\.pkg\.tar\.zst[^`]*$"),
}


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


def wrapper_problem(f):
    """Why the automatic fix's change of I.K.E.'s wrapper (ike-adblock/src/*.rs) on a candidate of the engine is not
    merged, or "": an existing file only, and nothing dangerous (fix-guard danger_problems, the one rule set
    simple_requirements judges the AI's files with; the wrapper follows the new engine)."""
    name = f.get("filename", "")
    if f.get("status") != "modified" or f.get("previous_filename"):
        return "%s: the static guard refuses it: added, removed or renamed" % name
    if "old_source" not in f or "new_source" not in f:
        return "%s: the whole file could not be read" % name
    why = _fix_guard().danger_problems(name, f["old_source"], f["new_source"])
    return "the static guard refuses it: %s" % why[0] if why else ""


# --- the verified merge (2026-11-22) ------------------------------------------------

def _tool(name):
    """A tool beside this file: also where a round runs main's tools from a copy (automat-fix.yml, JAMS.md 62)."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _tool("automat-rules")          # AUTOMAT's rules and its branches (own_branch), loaded once
FIX_MAIN, UPDATE_PREFIX, BUILDER_PREFIX = RULES.FIX_MAIN, RULES.UPDATE_PREFIX, RULES.BUILDER_PREFIX
ARCH_TESTING_PREFIX = UPDATE_PREFIX + "arch-testing-"
ARCH_TESTING_CHECK = "Arch Linux (testing)"
# the owner's words: "tests, sandbox, Security, Arch Linux"
VERIFIED_CHECKS = ("tests", "sandbox", "rust-advisories", "Arch Linux")
RUNS = ("tests.yml", "security.yml", "arch.yml")       # the workflows that run them on a commit
VERSION_FILES = ("ike/__init__.py", "PKGBUILD", "README.md", "CHANGELOG.md")
# the commits the automation itself writes on its own branches: (first line, the branches it is written on, what
# it may change, whether the version files may move)
SECURITY_UPDATE = re.compile(r"^security: .+ \(cargo update, no AI\)$")
CARGO_FILES = ("ike-adblock/Cargo.toml", "ike-adblock/Cargo.lock", "docs/THIRD-PARTY.md", "licenses/")
UPDATE_COMMITS = (
    # since the full chain (item 5) a security update raises the version too when main's is published; since
    # 2026-12-07 it may raise a crate's requirement in Cargo.toml when cargo cannot take the fix otherwise
    (SECURITY_UPDATE, lambda ref: ref.startswith(UPDATE_PREFIX + "security-"), CARGO_FILES, True),
    # a candidate whose own Security found the advisory takes the same update on its own branch (the owner,
    # 2026-12-07; autofix.yml security-update), its version as it is: refused here, every candidate that took
    # main's yanked serde waited for good (2026-12-19, JAMS.md 39)
    (SECURITY_UPDATE, lambda ref: bool(candidate_id(ref)), CARGO_FILES, False),
)
# I.K.E.'s wrapper of the engine, which the automatic fix may adapt where an update changed it too (an update's
# commit changes no Python file of the wrapper: tools/update-candidates.py SPECS)
WRAPPER_RS = re.compile(r"^ike-adblock/src/[A-Za-z0-9_/]+\.rs$")
TEST_FILE = re.compile(r"(^|/)(tests?/|conftest\.py$|test_[^/]*\.py$|[^/]*_test\.py$)")
NOT_SHIPPED = ("tools/", "tests/", "docs/", ".github/", ".automat/")
VERDICT = "<!-- automerge-verdict: %s %s -->"     # read back by tools/maintenance-ledger.py


def verified_branch(ref):
    """A branch of the automation whose fully verified pull request merges by itself (a reserved part's repair:
    judged the same way, merged only by the owner): AUTOMAT's own branches, tools/automat-rules.py own_branch."""
    return RULES.own_branch(ref)


def _candidates():
    return _tool("update-candidates")


def reserved_ref(ref):
    """Whether this is a reserved part's own repair branch (tools/automat-rules.py rule 11)."""
    return bool(RULES.reserved_part(ref))


def candidate_id(ref):
    """The full chain's candidate id of the branch (tools/update-candidates.py), or ""."""
    return _candidates().id_of_branch(ref) if ref.startswith((UPDATE_PREFIX, BUILDER_PREFIX)) else ""


# rule 8 of tools/automat-rules.py (the owner, 2026-12-07): the weekly fingerprinting proof's own fix branch, where an
# AI may repair "Nothing gets worse" to see more. There the proof's job must pass on the commit, and its step that
# compares the keys the commit's tool measures with those main's measures; anywhere else the proof never holds a merge
PROOF_RUN, PROOF_CHECK = "fingerprint-proof.yml", "fingerprinting proof"
PROOF_SEES_ALL = "Nothing gets worse sees all main's"


def proof_fix(ref):
    """Whether this is the weekly proof's own fix branch (tools/automat-rules.py PROOF_FIX, read when asked)."""
    return ref == _tool("automat-rules").PROOF_FIX


def runs_of(ref, commits=()):
    """The workflows the merge reads on this branch's commit: Tests, Security and Arch Linux, the fingerprinting
    proof on its own fix's branch (rule 8), each workflow an AI repaired where its own step failed (rule 10:
    workflow_jobs), each whose failed job an untested fix must make pass (proof_jobs), and Arch's testing packages
    on their own fix's branch."""
    replayed = sorted({Path(path).name for path, _job in workflow_jobs(commits) | proof_jobs(commits)} - set(RUNS))
    testing = ("arch-testing.yml",) if ref.startswith(ARCH_TESTING_PREFIX) else ()
    return RUNS + ((PROOF_RUN,) if proof_fix(ref) else ()) + tuple(replayed) + testing


def workflow_jobs(commits):
    """{(workflow, job)} the simple chain's commits say an AI repaired (tools/automat-rules.py rule 10)."""
    rules = _tool("automat-rules")
    return set().union(*(rules.workflow_jobs((c.get("commit") or {}).get("message")) for c in ai_commits(commits)))


def proof_jobs(commits):
    """{(workflow, job)} that failed where no test named the error, which the simple chain's commits say their fix
    must make pass (tools/automat-rules.py PROOF_NEEDED): the failed operation done again on the fix's commit."""
    rules = _tool("automat-rules")
    return set().union(*(rules.proof_jobs((c.get("commit") or {}).get("message")) for c in ai_commits(commits)))


def failed_job_unproven(commits, evidence):
    """Why a fix is not proven on the job that failed, as a list (none when nothing is to prove): a workflow an AI
    repaired (rule 10) and a failure no test named (PROOF_NEEDED, an untested fix: passing the other checks is no
    proof that the failure is gone) both need that job passed on this very commit, its run started on the branch
    when it had not run there (start_owed)."""
    out = []
    proof = {j for j in proof_jobs(commits) if not gone(evidence, *j)}
    for jobs, said in ((workflow_jobs(commits), "whose step an AI repaired"),
                       (proof, "which failed where no test could judge the fix")):
        for path, job in sorted(jobs):
            result = step_result(evidence, (Path(path).name, job, None)) if job else \
                (((evidence or {}).get("runs") or {}).get(Path(path).name) or {}).get("conclusion") or ""
            if result != "success":
                out.append('%s of %s, %s, %s on this commit' % ('the job "%s"' % job if job else "the whole run", path,
                                                                 said, result or "has no result"))
    return out


def gone(evidence, path, job):
    """Whether an untested fix's failed job can no longer be replayed and fails nowhere: the run on this commit
    ended without it (the work it did is no longer planned there) and main's newest completed run has it passed or
    not at all (gather_evidence "main"). The proof is then the job's next run on main (tools/automat-memory.py
    settle), never a block for ever; while it still fails on main, a fix that only left it out proves nothing. A run
    on this commit that could not read its source is never judged here: the pass waits for its next try
    (judge_pr)."""
    name = Path(path).name
    here = ((evidence or {}).get("runs") or {}).get(name) or {}
    main = ((evidence or {}).get("main") or {}).get(name)
    if not job or not ended(here) or job in (here.get("jobs") or {}) or not isinstance(main, dict):
        return False
    return ((main.get("jobs") or {}).get(job) or {}).get("conclusion", "success") == "success"


def ended(run):
    """Whether a run's work is over: the run completed, or only the jobs that hand its result on are left (OWN_JOBS:
    its merge-ready asks for this very verdict, and until that job ends GitHub still shows the run in progress;
    GitHub lists such a job only once the jobs it needs are done)."""
    if run.get("status") == "completed":
        return True
    jobs = run.get("jobs") or {}
    return any(name in OWN_JOBS for name in jobs) and all(
        j.get("status") == "completed" for name, j in jobs.items() if name not in OWN_JOBS)


REPLAYING = "the failed job runs again on this commit: judged when it ends"


def replaying(commits, evidence):
    """Whether a job a fix must make pass (failed_job_unproven) is still running on this commit: the verdict waits
    for it, never an AI fix for a job that has not ended (its end wakes the judge again)."""
    runs = (evidence or {}).get("runs") or {}
    mine = (runs.get(Path(path).name) or {} for path, _job in workflow_jobs(commits) | proof_jobs(commits))
    return any(run.get("status") is not None and not ended(run) for run in mine)


def sees_less(ref, evidence):
    """Why the weekly proof's fix may see less than main's "Nothing gets worse" (rule 8: its step comparing the keys
    of both tools did not pass on this commit), as a list; elsewhere none."""
    if not proof_fix(ref):
        return []
    result = step_result(evidence, (PROOF_RUN, PROOF_CHECK, PROOF_SEES_ALL))
    return [] if result == "success" else ['"%s" %s on this commit' % (PROOF_SEES_ALL, result or "has no result")]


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
        out.append("%s: %s (%s)" % (SKIPPED_WHY, s.get("test", "?"), (s.get("reason") or "")[:120]))
    return out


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
        if AUTOFIX_COMMIT.match(msg) or REPAIR.match(msg):
            continue                         # the repair's own files: repair_problem (decide)
        if c.get("files") is None:
            return "the files of a commit could not be read (%s)" % first[:60]
        why = chain_commit_problem(ref, first, c["files"])
        if why is not None:
            if why:
                return why
            continue
        rule = [u for u in UPDATE_COMMITS if u[0].match(first) and u[1](ref)]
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


def update_files(ref):
    """What the update's own commits of the branch may change besides the version: its candidate's own files
    (tools/update-candidates.py spec) or its UPDATE_COMMITS rule's, and the licence files; never another
    component's."""
    uc = _candidates()
    s = uc.spec(candidate_id(ref))
    rules = tuple(name for u in UPDATE_COMMITS if u[1](ref) for name in u[2])
    return (s["files"] if s else ()) + rules + uc.LICENCE_FILES


def verified_file_problem(f, by, repo, ref="", tags=None, sha_of=None):
    """Why a file of the candidate or of an update keeps it for a person, or ""."""
    name = f.get("filename", "")
    cid = candidate_id(ref)
    if not by:
        return "%s: no commit of the branch accounts for it" % name
    if by == {"update"}:
        own = update_files(ref)
        # 2026-12-07: an update may rename or remove its component's own files (an icon set renamed upstream);
        # anywhere else the candidate is made again from main
        moved = f.get("status") in ("renamed", "copied", "removed") or f.get("previous_filename")
        if moved and not all(n.startswith(own) for n in (name, f.get("previous_filename")) if n):
            return "%s: %s outside the update's own files" % (name, f.get("status") or "renamed")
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
            # tools/ci-pins.py's own edit: one pin per line, a release of the same action (git ls-remote), an
            # action's npm program with npm's own lock of it
            if f.get("status") != "modified" or "old_source" not in f or "new_source" not in f:
                return "%s: the whole workflow could not be read" % name
            ci = _tool("ci-pins")
            why = ci.verify_change(cid, f["old_source"], f["new_source"], path=name,
                                   **({"tags": tags} if tags else {}))
            return "%s: %s" % (name, why) if why else ""
        mf = _tool("component-manifest")
        if name == mf.FILE and name in own:
            # a plain download of the component manifest: only its entry's version and checksums
            if "old_source" not in f or "new_source" not in f or sha_of is None:
                return "%s: the whole manifest could not be read" % name
            why = mf.update_problem(cid, f["old_source"], f["new_source"], sha_of)
            return "%s: %s" % (name, why) if why else ""
        if not name.startswith(own):
            return "%s: not a file an update changes" % name
        return ""
    if by == {"autofix"}:
        # an AI's file of AUTOMAT's simple chain is judged by simple_requirements (decide skips it)
        return "%s: an AI's change that AUTOMAT's simple chain did not write" % name
    if by == {"update", "autofix"} and WRAPPER_RS.match(name) and _candidates().wrapper_allowed(ref):
        # item 2: the engine's own file the update moved (ENGINE_VERSION in lib.rs) adapted by the fix
        return wrapper_problem(f)
    return "%s: changed by the update and by the automatic fix" % name


# --- the refresh of a verified candidate behind main (2026-11-22) ---------------------------------

REFRESH = re.compile(r"^refresh: main ([0-9a-f]{40}) into (automation/[A-Za-z0-9._/-]{1,120}?)"
                     r"(, version as main's)?(, conflicts as main's)?(, version raised)?"
                     r" \(tools/automerge\.py, no AI\)$")
# GitHub's own "Update branch" (2026-11-27): Claude brings a candidate behind main up to date when a shared step
# was fixed (docs/automat/JAMS.md, jam 4). Accepted exactly like the refresh: two parents, the second a commit of
# main, and the tree refreshed_tree computes again from them with nothing resolved otherwise (a merge GitHub
# resolved in another way than this file would is refused, as before).
UPDATE_BRANCH = re.compile(r"^Merge branch 'main' into (automation/[A-Za-z0-9._/-]{1,120})$")


# AUTOMAT's own repair with no AI (tools/automat-repair.py, 2026-12-19): the licence files written again by their
# tool, an AI's refused test taken back to main's; on every branch of the automation, judged by repair_problem.
# Since 2026-12-20 (docs/automat/JAMS.md 67) also an AI's fix whose own proof failed, taken out again: the commit
# names each (TAKEN) and is nothing but those fixes undone, computed again by the judge (taken_problem)
REPAIR = re.compile(r"^repair: [^\n]+ \(tools/automat-repair\.py, no AI\)(?:\n|$)")
TAKEN = re.compile(r"^Taken back: ([0-9a-f]{40})$", re.M)


def repairs(commits):
    return [c for c in commits if REPAIR.match((c.get("commit") or {}).get("message") or "")]


def repaired(commits):
    """The files only the repair's commits wrote (the licence files: its tests are main's again, so in no pull
    request): no AI's and no update's, their content judged by the licences' own check in the tests. Nothing when a
    commit's files could not be read."""
    mine = repairs(commits)
    rest = [c for c in commits if c not in mine and not is_refresh(_first(c))]
    if any(c.get("files") is None for c in mine + rest):
        return set()
    return {n for c in mine for n in c["files"]} - {n for c in rest for n in c["files"]}


def without_fixes(commit, fixes, cwd=ROOT):
    """(tree, undone): the commit's tree with these commits of its branch undone one after the other (git's own
    three-way merge, so what came after a fix stays), and those that were. A fix that no longer comes out
    cleanly stays, with every one after it in the list."""
    tip, undone = commit, []
    for sha in fixes:
        out = _git(cwd, "merge-tree", "--write-tree", "--no-messages", "--merge-base=" + sha, tip, sha + "^",
                   check=False)
        if out.returncode == 1 and out.stdout.strip():       # a conflict: git still names the tree it left
            break
        if out.returncode:                                   # an error of git's own is never "nothing comes out"
            raise RuntimeError("git merge-tree: %s" % out.stderr.decode("utf-8", "replace").strip()[-200:])
        tip = _out(cwd, "commit-tree", out.stdout.decode().split()[0], "-p", tip, data=b"undone\n", env=bot_env())
        undone.append(sha)
    return _out(cwd, "rev-parse", tip + "^{tree}"), undone


def taken_in(messages):
    """The AI fixes that the repairs among these commit messages say they took back (TAKEN): a repair's own
    commit alone says so, the same line in any other commit says nothing."""
    return {sha for message in messages if REPAIR.match(message.lstrip("\n")) for sha in TAKEN.findall(message)}


def taken_fixes(tip, cwd=ROOT):
    """The AI fixes the repairs of this commit's branch took back, on the branch's own line."""
    return taken_in(_out(cwd, "log", "--first-parent", "--format=%B%x00", "origin/main..%s" % tip).split("\0"))


def taken_problem(sha, cwd=ROOT):
    """"" when the repair's commit is exactly the AI fixes it names (TAKEN) undone on its one parent: each an AI
    fix of that parent's history, and the tree without_fixes computes again; else why. Such a commit only puts
    back what the branch had before an AI's commit: nothing in it is new to the branch (against main it may
    differ, where main changed the same lines since: the rules and the reviewer still read the whole change)."""
    try:
        named = TAKEN.findall(_out(cwd, "log", "-1", "--format=%B", sha))
        parents = _out(cwd, "rev-list", "--parents", "-n", "1", sha).split()[1:]
        if len(parents) != 1:
            return "not one parent"
        for fix in named:
            if not AUTOFIX_COMMIT.match(_out(cwd, "log", "-1", "--format=%B", fix)) or \
                    _git(cwd, "merge-base", "--is-ancestor", fix, parents[0], check=False).returncode:
                return "%s is no AI fix of this branch" % fix[:12]
        tree, undone = without_fixes(parents[0], named, cwd)
        if undone != named or tree != _out(cwd, "rev-parse", sha + "^{tree}"):
            return "its tree is not the named fixes undone"
        return ""
    except (RuntimeError, IndexError, ValueError) as e:
        return "not checked: %s" % str(e)[:120]


NOT_UNDONE, NOT_FETCHED = "a repair that is not the fixes it names undone: ", "the commits could not be fetched"


def judged_from_git(commits, ref, sha):
    """The commits judged from git, fetched and computed again from their parents: a refresh ("refresh":
    refresh_problem) and a repair that takes fixes back ("taken": taken_problem); "" on each when it is exact."""
    refreshes = [c for c in commits if is_refresh(_first(c))]
    taken = [c for c in repairs(commits) if TAKEN.search((c.get("commit") or {}).get("message") or "")]
    fetched = fetch_commit(sha) if refreshes or taken else False
    for c in refreshes:
        c["refresh"] = refresh_problem(c.get("sha", ""), ref) if fetched else NOT_FETCHED
    for c in taken:
        c["taken"] = taken_problem(c.get("sha", "")) if fetched else NOT_FETCHED


def not_taken_back(commits):
    """These commits without the AI fixes a repair among them says it took back (taken_in), for who reads a pull
    request's commits as GitHub gives them (the review's request, the signing notice, what happens next): a fix
    taken back is no AI's change any more. The judge trusts only what it computed again (without_taken)."""
    gone = taken_in((c.get("commit") or {}).get("message") or "" for c in commits)
    return [c for c in commits if c.get("sha") not in gone]


def without_taken(commits):
    """The commits without the repairs verified from git as nothing but AI fixes undone (judged_from_git: "taken"
    is "") and without the fixes those took back, once repair_problem passed: neither brings anything to the
    branch any more, so no rule of the judge that asks who changed a file, what a fix must prove or who wrote
    what the reviewer reads counts them (counted, the take-back touched the very files of the fixes, and every
    later fix of those files was a stranger's; the fix taken back gave its author's name to what another AI had
    written). The judge's own run still starts the proof of each on the take-back's commit (first_runs reads
    every commit): its failure on the code as it was is what sends the next round to the AIs."""
    exact = [c for c in commits if c.get("taken") == ""]
    gone = taken_in((c.get("commit") or {}).get("message") or "" for c in exact)
    return [c for c in commits if c not in exact and c.get("sha") not in gone]


def repair_problem(commits, files):
    """Why a repair's commit keeps the pull request for a person, or "": it changes only the licence files and
    tests, and each test it changed is main's again (it is no longer among the pull request's files); or it takes
    AI fixes back, and is exactly that (taken_problem, computed from git before the judge is called)."""
    left = {f.get("filename", "") for f in files}
    fixes = {c.get("sha") for c in ai_commits(commits)}
    for c in repairs(commits):
        named = TAKEN.findall((c.get("commit") or {}).get("message") or "")
        if named:
            if c.get("taken") != "":
                return NOT_UNDONE + (c.get("taken") or "not checked")
            if not set(named) <= fixes:
                return "a repair that takes back a fix this pull request does not hold"
            continue
        if c.get("files") is None:
            return "the files of a commit could not be read (%s)" % _first(c)[:60]
        for name in c["files"]:
            if not name.startswith(_candidates().LICENCE_FILES) and not TEST_FILE.search(name):
                return "%s: the repair's commit may not change it" % name
            if TEST_FILE.search(name) and name in left:
                return "%s: a test the repair changed is not main's" % name
    return ""


def is_refresh(first_line):
    """True for the refresh's own commit or GitHub's "Update branch" of a candidate (both judged by refresh_problem)."""
    return bool(REFRESH.match(first_line or "") or UPDATE_BRANCH.match(first_line or ""))


BOT_NAME, BOT_MAIL = "github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com"


def bot_env(**more):
    """The environment of a commit AUTOMAT writes by itself: the bot's name and address, never the machine's."""
    return dict(os.environ, GIT_AUTHOR_NAME=BOT_NAME, GIT_AUTHOR_EMAIL=BOT_MAIL, GIT_COMMITTER_NAME=BOT_NAME,
                GIT_COMMITTER_EMAIL=BOT_MAIL, **more)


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


def added_lines(base, ours):
    """The lines the candidate added to CHANGELOG.md (ours against base), or None when it changed more."""
    import difflib
    old, new = base.split("\n"), ours.split("\n")
    added = []
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag != "insert":
            return None
        added += new[j1:j2]
    return added


def changelog_union(base, ours, theirs, version, own=""):
    """(text, why): main's CHANGELOG.md (theirs) with the candidate's new bullet lines (ours against
    base) added at the end of its "## version" section, as tools/prepare-maintenance.py adds to an
    unpublished version: one heading, the union of the bullet lines, no duplicates, main's first.
    ("", why) when the candidate changes more than new bullet lines of that version, or main's first
    section is not that version."""
    added = added_lines(base, ours)
    if added is None:
        return "", "CHANGELOG.md: the candidate changes more than new lines"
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


# the CHANGELOG line of a raise whose branch added none of its own
RAISED_LINE = "- The automation's verified fixes, in a new version after the last signed one (no AI)."


def raised_texts(cwd, base, ours, theirs):
    """({file: text}, why): main's version files (theirs) with its published version raised by one and the
    candidate's new CHANGELOG lines (ours against base) under it, as tools/prepare-maintenance.py raises it for an
    update (no AI). 2026-12-07: an AI may never change the version, and a fix's branch held only by main's published
    version went back to the AIs round after round."""
    logs = [_show(cwd, c, "CHANGELOG.md") or "" for c in (base, ours, theirs)]
    added = added_lines(logs[0], logs[1])
    if added is None:
        return {}, "CHANGELOG.md: the candidate changes more than new lines"
    bullets = [x for x in dict.fromkeys(added) if x.startswith("- ") and x not in logs[2].split("\n")]
    with tempfile.TemporaryDirectory() as tmp:
        for name in VERSION_FILES:
            text = _show(cwd, theirs, name)
            if text is None:
                return {}, "%s: not in main" % name
            (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(tmp) / name).write_text(text, "utf-8")
        done = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "prepare-maintenance.py"), "--root", tmp,
                               "--base-version", version_in(_show(cwd, theirs, "ike/__init__.py"))] +
                              ["--bullet=" + b for b in bullets or [RAISED_LINE]], capture_output=True, text=True)
        if done.returncode:
            return {}, "the version could not be raised: %s" % (done.stderr or done.stdout).strip()[:200]
        return {name: (Path(tmp) / name).read_text("utf-8") for name in VERSION_FILES}, ""


def _versions_as_main(cwd, base, ours, theirs, mine, mains, reversion):
    """(texts, blobs, why): CHANGELOG.md resolved by changelog_union when both changed it, and with reversion the
    version files taken from main and the candidate's CHANGELOG lines moved under main's version."""
    blobs, texts = {}, {}
    logs = [_show(cwd, c, "CHANGELOG.md") for c in (base, ours, theirs)]
    if None not in logs and logs[1] != logs[0] and logs[2] != logs[0] and logs[1] != logs[2]:
        # both added to it: always the union (a clean text merge could keep two headings of one version)
        if mine != mains and not reversion:
            return {}, {}, "CHANGELOG.md: the candidate's version %s is not main's %s" % (mine or "-", mains or "-")
        text, why = changelog_union(*logs, mains, own=mine if mine != mains else "")
        if why:
            return {}, {}, why
        texts["CHANGELOG.md"] = text
    elif reversion and mine != mains and mains and None not in logs and logs[1] != logs[0]:
        # only the candidate added to it: its lines move under main's version all the same
        text, why = changelog_union(logs[0], logs[1], logs[2], mains, own=mine)
        if why:
            return {}, {}, why
        texts["CHANGELOG.md"] = text
    if reversion and mine != mains and mains:
        for name in VERSION_LINES:               # the version files are main's, in conflict or not
            blob = _git(cwd, "rev-parse", "-q", "--verify", "%s:%s" % (theirs, name), check=False)
            if blob.returncode == 0:
                blobs[name] = blob.stdout.decode().strip()
    return texts, blobs, ""


def refreshed_tree(ours, theirs, cwd=ROOT, reset=False, reversion=False, raised=False):
    """(tree, why): main (theirs) merged into the candidate (ours) by git, CHANGELOG.md resolved by
    changelog_union when both changed it, a conflicting version file taken from main when main's
    version is the candidate's own; ("", why) for any other conflict. Since 2026-11-22 nothing is
    parked: reversion ("version as main's": a candidate that raised another version than main's
    unpublished one) takes the version files from main and moves the candidate's CHANGELOG lines
    under main's version; raised ("version raised": main's version is published) raises main's version
    and puts them under the new one (raised_texts); reset ("conflicts as main's") takes every other file
    in conflict from main: the candidate's tests run again on it, and the automatic fix goes on from there."""
    out = _git(cwd, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", ours, theirs, check=False)
    if out.returncode not in (0, 1):
        return "", "main could not be merged in: %s" % out.stderr.decode("utf-8", "replace").strip()[:200]
    parts = out.stdout.decode("utf-8").split("\0")
    tree, conflicted = parts[0].strip(), sorted({p for p in parts[1:] if p})
    base = _out(cwd, "merge-base", ours, theirs)
    mine, mains = version_in(_show(cwd, ours, "ike/__init__.py")), version_in(_show(cwd, theirs, "ike/__init__.py"))
    if raised:
        (texts, why), blobs = raised_texts(cwd, base, ours, theirs), {}
    else:
        texts, blobs, why = _versions_as_main(cwd, base, ours, theirs, mine, mains, reversion)
    if why:
        return "", why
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


def make_refresh(ref, head, main_sha, cwd=ROOT, reset=False, reversion=False, raised=False):
    """(commit, why): the refresh commit of the candidate's head with main merged in (not pushed)."""
    tree, why = refreshed_tree(head, main_sha, cwd, reset, reversion, raised)
    if why:
        return "", why
    message = ("refresh: main %s into %s%s (tools/automerge.py, no AI)\n\nThe candidate was behind main: "
               "main merged in, CHANGELOG.md and the version files resolved as decided%s; its tests run again.\n"
               % (main_sha, ref, (", version as main's" if reversion else "") +
                  (", conflicts as main's" if reset else "") + (", version raised" if raised else ""),
                  ", every other file in conflict taken from main" if reset else ""))
    return _out(cwd, "commit-tree", tree, "-p", head, "-p", main_sha, data=message.encode("utf-8"),
                env=bot_env()), ""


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
                                   reversion=bool(m and m.group(3)), raised=bool(m and m.group(5)))
        if why:
            return why
        if tree != _out(cwd, "rev-parse", "%s^{tree}" % sha):
            return "more than main merged in with the CHANGELOG and version resolutions"
        return ""
    except (RuntimeError, ValueError) as e:
        return "the refresh commit could not be read (%s)" % str(e)[:120]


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
           tags=None, main_version=None, sha_of=None):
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
    raised = any(REFRESH.match(_first(c)).group(5) for c in refreshes if REFRESH.match(_first(c)))
    commits = [c for c in commits if c not in refreshes]
    messages = [((c.get("commit") or {}).get("message") or "") for c in commits]
    why = _messages_problem(ref, messages) or ("no files" if not files else "") or repair_problem(commits, files)
    if why:
        return "person", why
    commits = without_taken(commits)
    # AUTOMAT's simple chain (2026-12-02): its AI's files are judged by the same rules as its quick check
    # (simple_requirements: tools/automat-rules.py, the one list of what an AI may change, and fix-guard's
    # danger_problems), never by a second list here (2026-12-07: it refused a test adapted to an update)
    simple = bool(ai_commits(commits)) and all(
        SIMPLE_CHAIN in ((c.get("commit") or {}).get("message") or "") for c in ai_commits(commits))
    why = _files_problem(files, commits, ref)
    if not why and (ref == FIX_MAIN or reserved_ref(ref)):
        # a reserved part's repair (rule 11) is a fix of main too; the version only when it changes what ships
        own = repaired(commits)              # a repair's licence files are no AI's: the tests judge them
        why = _fix_main_problem([f for f in files if f.get("filename") not in own], repo, simple,
                                published and ships(f.get("filename", "") for f in files))
    elif not why:
        why = _branch_problem(files, commits, repo, ref, simple, published, tags, sha_of, raised)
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
    problems = verification_problems(evidence) + sees_less(ref, evidence) + failed_job_unproven(commits, evidence)
    if problems and replaying(commits, evidence):
        return "wait", REPLAYING
    if problems:
        return "person", "not fully verified: %s" % "; ".join(problems[:6])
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
    if (ref == FIX_MAIN or reserved_ref(ref)) and not all(AUTOFIX_COMMIT.match(m) or REPAIR.match(m) for m in messages):
        return "a commit the automatic fix did not write (a trial?)"
    if any(TRIAL.search(m.split("\n", 1)[0]) or m.startswith("maintenance:") for m in messages):
        return "a trial or a maintenance candidate"
    return ""


def _simple_file(name, simple, ref, whose, commits):
    """Whether AUTOMAT's simple chain wrote this file, for an error it found there (its own rules judge it)."""
    if not simple or (ref != FIX_MAIN and whose.get(name) != {"autofix"}):
        return False
    return found_there(name, commits)


def _files_problem(files, commits, ref):
    """No test file changed or removed, no workflow (the owner's rule): why not, or ""."""
    for f in files:
        for n in (f.get("filename", ""), f.get("previous_filename") or ""):
            if n and TEST_FILE.search(n) and not ai_test(f, commits, ref):
                return "%s: a test file changed or removed" % n
            if n.startswith(".github/") and not _pins_only(n, commits, ref) and not ai_workflow(n, commits):
                return "%s: a workflow" % n
    return ""


def ai_workflow(name, commits):
    """A workflow the simple chain's AI repaired where AUTOMAT found the error in its own steps (tools/automat-rules.py
    rule 10): one an AI may repair, and every commit that touches it is the simple chain's with the workflow's line
    (its own rules then judge it, simple_requirements)."""
    touching = [(c.get("commit") or {}).get("message") or "" for c in commits if name in (c.get("files") or ())]
    return _tool("automat-rules").own_workflow(name) and bool(touching) and found_there(name, commits) and \
        all(SIMPLE_CHAIN in m for m in touching)


def reserved_there(ref, commits):
    """The reserved part of this branch (rule 11) when every commit that touches its file (reserved_file: the part,
    or its proposal for a workflow) is the simple chain's with the line that names it (RESERVED_FOUND: automat-fix.yml writes it from main's plan, never an AI), one at least;
    else ""."""
    rules = _tool("automat-rules")
    part = rules.reserved_part(ref)
    said = [(c.get("commit") or {}).get("message") or "" for c in commits
            if part and rules.reserved_file(part) in (c.get("files") or ())]
    return part if said and all(SIMPLE_CHAIN in m and part in rules.reserved_in(m) for m in said) else ""


def _pins_only(name, commits, ref):
    """Whether a workflow file of the CI pins' candidate was changed by tools/ci-pins.py's commits alone (its edits
    are judged line by line, verified_file_problem); an AI's fix of I.K.E.'s code on that branch (2026-12-07) may sit
    beside them, never in a workflow."""
    if not (ref.startswith(UPDATE_PREFIX) and candidate_id(ref).startswith("ci-")):
        return False
    pins = _tool("ci-pins").COMMIT
    touching = [c for c in commits if c.get("files") is None or name in c["files"]]
    return bool(touching) and all(c.get("files") is not None and
                                  pins.match(((c.get("commit") or {}).get("message") or "").split("\n", 1)[0])
                                  for c in touching)


def ships(names):
    """Something users receive changes: only then a published version must be raised, on every branch (2026-12-07:
    an AI's repair of one of AUTOMAT's build scripts on automation/autofix-main had the browser's version raised by
    the refresh, a new release for nothing that reaches users)."""
    return any(not n.startswith(NOT_SHIPPED) for n in names)


def _fix_main_problem(files, repo, simple, published):
    """The automatic fix of main: its version lines, its AI's files from the simple chain only, and a version
    raised when main's is published; why not, or ""."""
    for f in files:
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


def _branch_problem(files, commits, repo, ref, simple, published, tags, sha_of, raised=False):
    """A candidate's branch: its commits, each file by who wrote it, and a version raised when main's is
    published and something shipped changes; why not, or "". raised: a refresh raised the version (no AI)."""
    why = commit_problem(ref, commits)
    if why:
        return why
    by = origins(commits)
    for name in VERSION_FILES if raised else ():
        by.setdefault(name, {"update"})      # the refresh's raise: judged as the version moves (version_problem)
    for f in files:
        if _simple_file(f.get("filename", ""), simple, ref, by, commits):
            continue                         # the simple chain's own rules (simple_requirements)
        why = verified_file_problem(f, by.get(f.get("filename", "")), repo, ref, tags, sha_of)
        if why:
            return why
    names = [f.get("filename", "") for f in files]
    if published and "ike/__init__.py" not in names and ships(names):
        return "main's version is published already: the version must be raised"
    return ""


def newest_checks(checks):
    """Each check's newest run on the commit: a check that ran again answers for the commit, and what an earlier run
    of it left behind says nothing more (the account's suspension of 2026-12-07 left #550's "tests" queued for ever
    and its "Arch Linux" cancelled beside the runs that later passed, and the judge waited for good)."""
    newest = {}
    for c in checks:
        seen = newest.get(c.get("name"))
        if seen is None or (c.get("started_at") or "", c.get("id") or 0) >= (seen.get("started_at") or "",
                                                                            seen.get("id") or 0):
            newest[c.get("name")] = c
    return list(newest.values())


def _checks_verdict(checks, ref):
    """("wait", why) while a check runs or has not run, ("person", why) when one did not pass, or None when
    every check the merge needs passed; each check by its newest run (newest_checks)."""
    names = {}
    for c in newest_checks(checks):
        if not _counted(c, ref):
            continue
        if c.get("status") != "completed":
            return "wait", "a check is still running: %s" % c.get("name")
        if c.get("conclusion") in BAD_CONCLUSIONS:
            return "person", "the check %s did not pass" % c.get("name")
        names[c.get("name")] = c.get("conclusion")
    need = list(VERIFIED_CHECKS) + ([PROOF_CHECK] if proof_fix(ref) else [])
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
NO_ANSWER = "the AI reviewers have not answered yet"
REVIEW_AGAIN_HOURS = 6


def _hours_since(stamp, now=None, unread=10 ** 6):
    import datetime
    try:
        then = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return unread
    return ((now or datetime.datetime.now(datetime.timezone.utc)) - then).total_seconds() / 3600


def step_result(evidence, where):
    """The conclusion of a step (or of a job, step None) of a run of the commit, or ""."""
    workflow, job, step = where
    run = ((evidence or {}).get("runs") or {}).get(workflow) or {}
    j = (run.get("jobs") or {}).get(job) or {}
    return ((j.get("steps") or {}).get(step) if step else j.get("conclusion")) or ""


def no_regression(evidence):
    """(state, detail) of the differential check on the commit, for the signing notice:
    "passed", "failed" or "not verified" (not run there, skipped, still running). Read at the place
    tools/test-categories.py gives the category (the merge requires it with every other: decide)."""
    where = _tool("test-categories").CATEGORIES[NO_REGRESSION][1]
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
    """The files of the pull request an AI commit changed (on the automatic fix's own branch: all but the ones only
    a repair wrote)."""
    if any(c.get("files") is None for c in ai_commits(commits)):
        return [f for f in files]
    if ref == FIX_MAIN:
        own = repaired(commits)
        return [f for f in files if f.get("filename") not in own]
    names = {n for c in ai_commits(commits) for n in c.get("files") or ()}
    return [f for f in files if f.get("filename") in names]


def ai_requirements(pr, commits, files, review):
    """("merge", "") when the pull request has no AI commit or nothing of one left; for AI commits of AUTOMAT's
    simple chain what it asks (simple_requirements); an AI commit of any other kind is a person's ("person", why)."""
    head = pr.get("head") or {}
    ref, sha = head.get("ref", ""), head.get("sha", "")
    commits = [c for c in without_taken(commits) if not is_refresh(_first(c))]
    if not ai_commits(commits) or not ai_files(ref, commits, files):
        # no AI commit, or nothing of one left: every file an AI changed is main's again (a refused test the repair
        # took back, tools/automat-repair.py), so there is nothing for a reviewer to read and no AI is asked
        return "merge", ""
    if all(SIMPLE_CHAIN in ((c.get("commit") or {}).get("message") or "") for c in ai_commits(commits)):
        return simple_requirements(ref, sha, commits, files, review)
    return "person", "an AI commit that AUTOMAT's simple chain did not write"


# AUTOMAT's simple chain (the owner, 2026-12-01: "the tests are the judge; a light review, not too strict"): an AI
# commit written by automat-fix.yml carries this line (the workflow writes the message, never the AI)
SIMPLE_CHAIN = "Chain: AUTOMAT's simple chain"
SIMPLE_YOUTUBE = "YouTube: AUTOMAT found the error there"


def found_mark(name):
    """The line the simple chain's workflow writes in a commit that changes this file, when the file may change
    only where AUTOMAT found the error (tools/automat-rules.py rules 2, 7, 8 and 10); "" for any other file."""
    rules = _tool("automat-rules")
    return SIMPLE_YOUTUBE if name in rules.YOUTUBE else rules.OWN_FOUND if rules.own_tool(name) else \
        rules.PROOF_FOUND if name == rules.PROOF_TOOL else rules.WORKFLOW_FOUND if rules.own_workflow(name) else ""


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
    """A test an AI adapted in AUTOMAT's simple chain (tools/automat-rules.py rules 6 and 9): changed, never
    renamed, on the branch of an update, or on a fix branch with its tests GitHub's machines broke ("environment":
    environment_tests, read by _pr_contents), and every commit of the branch that touches it is the simple chain's
    and names it (ADAPTED or ADAPTED_ENV, written by the workflow). The review of that commit and the signing
    notice then judge the change itself."""
    rules, name = _tool("automat-rules"), f.get("filename", "")
    proven = list(f.get("environment") or ())
    if f.get("status") != "modified" or f.get("previous_filename") or \
            name not in rules.adaptable(ref, [name] + proven, proven):
        return False
    touching = [(c.get("commit") or {}).get("message") or "" for c in commits if name in (c.get("files") or ())]
    return bool(touching) and all(SIMPLE_CHAIN in m and name in rules.adapted_in(m) for m in touching)


# a test pytest's summary names as failed in a job's log (GitHub writes a time before each line)
FAILED_IN_LOG = re.compile(r"^(?:\S+Z )?(?:\x1b\[[0-9;]*m)*(?:FAILED|ERROR) (tests/[\w./-]+\.py::[^\s\x1b]+)", re.M)
ENV_RUNS = 30                  # the newest runs of Tests on main read for main's last green commit


def broken_on_green(runs, results):
    """The newest run of Tests on main's last green commit when it fails now where a run (or an attempt) of
    that same commit, so of the same code, passed before; None otherwise. runs: newest first; results(run): its
    conclusions, its newest attempt first."""
    on = {}
    for run in runs:
        on.setdefault(run.get("head_sha"), []).append(run)
        said = results(run)
        if "success" not in said:
            continue
        newest = on[run.get("head_sha")][0]
        now = said if newest is run else results(newest)
        return newest if now[0] == "failure" and (newest is not run or "success" in said[1:]) else None
    return None


def _attempts(repo, run):
    """The conclusions of a run, its newest attempt first."""
    return [run.get("conclusion")] + [
        api("repos/%s/actions/runs/%s/attempts/%d" % (repo, run["id"], n)).get("conclusion")
        for n in range(int(run.get("run_attempt") or 1) - 1, 0, -1)]


def environment_tests(repo):
    """The tests GitHub's machines broke, not the code (tools/automat-rules.py rule 9, the owner, 2026-12-07):
    those that fail in the newest run of Tests on main's last green commit, where they passed before
    (broken_on_green). Empty when there is no such run or it cannot be read: then no test is adaptable."""
    runs = main_runs(repo)
    try:
        run = broken_on_green(runs or [], lambda r: _attempts(repo, r))
        if run is None:
            return set()
        jobs = api("repos/%s/actions/runs/%s/jobs?per_page=100" % (repo, run["id"])).get("jobs") or []
        logs = [gh("api", "--allow-escape-sequences", "repos/%s/actions/jobs/%s/logs" % (repo, j["id"]))
                for j in jobs if j.get("conclusion") == "failure"]
    except (RuntimeError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("::warning::the tests GitHub's machines broke could not be read: %s" % str(e)[:200])
        return set()
    return {t for log in logs for t in FAILED_IN_LOG.findall(log)}


def main_runs(repo):
    """The newest runs of Tests on main, newest first (a run started again and still running included), or None
    when they cannot be read."""
    try:
        return api("repos/%s/actions/workflows/tests.yml/runs?branch=main&per_page=%d"
                   % (repo, ENV_RUNS)).get("workflow_runs") or []
    except (RuntimeError, ValueError, AttributeError) as e:
        print("::warning::the runs of Tests on main could not be read: %s" % str(e)[:200])
        return None


PROOF_AGAIN_HOURS = 24


def ask_proof(repo, runs, now):
    """Main's last green run of Tests started once more (rule 9: the same commit, so the same code), so that a later
    round reads whether GitHub's machines broke a test there (environment_tests). Not when a run of main was started
    again in the last PROOF_AGAIN_HOURS, nor when a newer run of that commit is there already. The id of the run
    started again, or None (nothing to start, or GitHub could not be read or refused)."""
    if runs is None or any(int(r.get("run_attempt") or 1) > 1 and
                           _hours_since(r.get("run_started_at"), now) < PROOF_AGAIN_HOURS for r in runs):
        return None
    green = next((r for r in runs if r.get("conclusion") == "success"), None)
    if green is None or any(r.get("head_sha") == green.get("head_sha") for r in runs[:runs.index(green)]):
        return None
    try:
        gh("api", "-X", "POST", "repos/%s/actions/runs/%s/rerun" % (repo, green["id"]))
    except RuntimeError as e:
        print("::warning::main's last green run of Tests could not be started again: %s" % str(e)[:200])
        return None
    return green["id"]


def _with_environment(repo, files):
    """Each test file the pull request changes, with the tests of it GitHub's machines broke (environment_tests),
    read only when there is one."""
    tests = [f for f in files if f.get("status") == "modified" and TEST_FILE.search(f.get("filename", ""))]
    proven = environment_tests(repo) if tests else set()
    for f in tests:
        f["environment"] = sorted(t for t in proven if t.split("::", 1)[0] == f.get("filename"))


def ai_test(f, commits, ref):
    """A test file the simple chain's AI may have touched: its one new test, or a test it adapted (rules 6, 9)."""
    return ai_added_test(f, commits) or ai_adapted_test(f, commits, ref)


def simple_requirements(ref, sha, commits, files, review):
    """The simple chain's gate: AUTOMAT's simple rules on the AI's files (tools/automat-rules.py), one approving
    review of this commit by another provider than the author's (two of two providers for a workflow, rule 10, and
    for a reserved part's repair, rule 11). The rest was judged by the tests themselves (decide: every check and
    every category of the commit, "Nothing gets worse" included; no test changed)."""
    rules = _tool("automat-rules")
    mine = [f for f in ai_files(ref, commits, files) if f.get("filename") not in VERSION_FILES]
    part = reserved_there(ref, ai_commits(commits))
    bad = []
    for f in mine:
        name = f.get("filename", "")
        added = ai_added(f, commits)
        there = found_there(name, ai_commits(commits))
        why = rules.allowed_path(name, youtube=there, own=there, proof=there and proof_fix(ref), new=added,
                                 adapt=(name,) if ai_adapted_test(f, commits, ref) else (), workflow=there,
                                 reserved=part)
        if why:
            bad.append("%s: %s" % (name, why))
        elif f.get("status") not in (None, "", "modified") and not added:
            bad.append("%s: a file %s (only changes of existing files, and new files of the AI's own)" % (
                name, f.get("status")))
        elif not name.startswith("tests/"):
            # nothing dangerous in the AI's whole change (fix-guard danger_problems, as the quick check judged it;
            # a Node builder by tools/builder-anchor.py, the same checks plus Node's own)
            if "new_source" not in f or ("old_source" not in f and f.get("status") != "added"):
                bad.append("%s: the whole file could not be read" % name)
            elif name in rules.BUILDERS:
                why = _tool("builder-anchor").problem(rules.BUILDERS[name], f.get("old_source", ""), f["new_source"])
                bad += ["%s: %s" % (name, why)] if why else []
            else:
                # a reserved workflow's proposal is judged as the file it would replace (old_source: main's)
                bad += _fix_guard().danger_problems(rules.proposed_part(name) or name, f.get("old_source", ""),
                                                    f["new_source"], reserved=name == rules.reserved_file(part))
    if bad:
        return "person", "AUTOMAT's simple rules refuse the AI's change: %s" % bad[0]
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
    # a workflow (rule 10) or a reserved part (rule 11) repaired: two reviewers of two providers, neither the author's
    needed = rv.WORKFLOW_REVIEWS if reserved_ref(ref) or any(rules.own_workflow(f.get("filename", "")) for f in mine) \
        else SIMPLE_REVIEWS
    why = rv.problem(result, sha, rv.authors(commits)[0], needed, floor=needed)
    if why:
        return "person", "the AI review of this commit does not count: %s" % why
    if not review.get("status"):
        return "wait", "the status ai-review of the workflow is not on this commit yet"
    return "merge", ""


# rule 11: a reserved part's repair that would merge waits for the owner, who approves it while signing
RESERVED_WHY = "reserved: waits for the owner's signature"
RESERVED_LABEL = "automat-reserved"


def judge(repo, pr, commits, files, checks, review=None, **kw):
    """The verdict main() acts on: decide(), then what a commit of an AI needs (ai_requirements). A reserved
    part's repair that would merge is "reserved" instead (rule 11): it never merges here."""
    kind, why = decide(repo, pr, commits, files, checks, **kw)
    if kind == "merge":
        kind, why = ai_requirements(pr, commits, files, review)
    if kind == "merge" and reserved_ref((pr.get("head") or {}).get("ref", "")):
        return "reserved", RESERVED_WHY
    return kind, why


# what happens to a pull request that is not merged (never "a person looks", never closed):
#   fix       the automatic fix tries again with this reason, asked at most once an hour for a commit (_start_next)
#   rebuild   the daily maintenance rebuilds the candidate from main (its update applied again)
#   refresh   main merged in, the version files and CHANGELOG moved to main's unpublished version, or past main's
#             published one (no AI may change the version)
#   checks    not fully verified with every check passed: its first checks start once more on this commit
#             (first_runs), never beside a round of the fix at work on it
#   judge     nothing to start: judged again each day (a trial, a person's commit, a refresh that stopped, which the
#             judging tries again)
NEXT = {
    "fix": "la correzione automatica riprova partendo da questo motivo (con un altro assistente gratuito per primo), "
           "a meno che un suo giro non sia già partito",
    "rebuild": "la manutenzione giornaliera ricostruisce questo candidato da `main`",
    "refresh": "`main` viene unito nel ramo e la versione portata a quella di `main` (o alla successiva, se quella "
               "di `main` è già pubblicata), senza AI; poi ripartono i test",
    "checks": "i controlli ripartono una volta su questo commit (la prova di una correzione non testata per prima, "
              "da sola), se un giro della correzione automatica non ci lavora già; se il risultato non cambia, prova "
              "la correzione automatica",
    "judge": "viene valutata di nuovo ogni giorno, e appena i suoi controlli ripartono",
}
NEXT_MARK = "<!-- automerge-next: %s -->"
NEXT_RE = re.compile(r"<!-- automerge-next: (fix|rebuild|refresh|checks|judge) -->")
# when the note was judged (GitHub's own time of a note is moved only by a change of its words)
JUDGED_MARK = "<!-- automerge-judged: %s -->"
JUDGED_RE = re.compile(r"<!-- automerge-judged: (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) -->")
# main's head when the note was judged: a pass on the same main reads the note's commit no further (JAMS.md 61)
MAIN_MARK = "<!-- automerge-main: %s -->"
MAIN_RE = re.compile(r"<!-- automerge-main: ([0-9a-f]{40}) -->")
VERSION_WHY = ("a second version raise", "CHANGELOG.md: a heading of another version", "CHANGELOG.md: more than")
RAISE_WHY = "main's version is published already"
# runs lost LOST_TRIES times and started again (_checks_owed): an outage, never the code's
LOST_WHY = "the runs of %s on this commit were lost %d times: GitHub's, started again each hour with no AI"
FOREIGN_WHY = ("a trial", "a commit the automation did not write", "a commit the automatic fix did not write",
               "not an open pull request", "not a branch of this repository", "not a pull request of the automation",
               "no commits", "no files",                         # nothing an AI's answer changes: judged again
               NOT_UNDONE + "not checked", NOT_UNDONE + NOT_FETCHED,     # git could not be read: read again
               LOST_WHY.split("%s")[0])                          # lost runs: GitHub's, no AI
CHECK_WHY = ("not fully verified", "the check ")
SKIPPED_WHY = "a required test was skipped"          # a rerun does not change it: the AI fix makes it run


def rebuilt_daily(ref):
    """The daily maintenance makes this branch again from main (a component's candidate)."""
    return ref.startswith(UPDATE_PREFIX) and bool(candidate_id(ref)) and not ref.startswith(ARCH_TESTING_PREFIX)


def next_step(why, ref, has_ai, again=False):
    """What happens next to a pull request the judge did not merge (a key of NEXT). again: the checks of this commit
    ran once more after its note asked for it (step "checks": ran_after, or lost again)."""
    if why.startswith(FOREIGN_WHY):
        return "judge"
    if why.startswith(VERSION_WHY) or "the version jumps" in why or "more than the version" in why:
        return "refresh"
    if why.startswith(RAISE_WHY):
        # the version is never an AI's (2026-12-07: such branches went back to the AIs round after round): the daily
        # maintenance raises it where it makes the branch again, the refresh ("version raised") everywhere else
        return "rebuild" if rebuilt_daily(ref) else "refresh"
    if why.startswith(CHECK_WHY):
        # the owner, 2026-12-07: what an update leaves unverified is the AIs' work. One rerun for what did not
        # run or a runner's hiccup; a skipped required test (a rerun does not change it), or the same verdict
        # once the checks ran again, goes to the AI fix, every day until it passes
        return "fix" if again or SKIPPED_WHY in why else "checks"
    # the static guard, the reviewers, a file rule: the AI's change goes back to the AI; an update's own file is
    # made again from main where the daily maintenance makes the branch, else the AI fix tries from the reason
    return "fix" if has_ai or not rebuilt_daily(ref) else "rebuild"


def recorded_step(notes, sha):
    """(step, when): the next step the note of this pull request recorded for this commit and when it was judged
    (JUDGED_MARK; GitHub's time for a note written before the mark), or ("judge", "") (no note, or one of an older
    commit). notes: the bot's notes (MARK), oldest first; the first is the one tell_person writes."""
    last = notes[0] if notes else {}
    body = last.get("body") or ""
    step = NEXT_RE.search(body)
    if not step or VERDICT % (sha, "retrying") not in body:
        return "judge", ""
    judged = JUDGED_RE.search(body)
    return step.group(1), judged.group(1) if judged else last.get("updated_at") or last.get("created_at") or ""


def stamp(now=None):
    """GitHub's form of a moment (now when none is given)."""
    import datetime
    return (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


# a read of GitHub (api) that has not answered in this long is given up and counts as GitHub's own server error
# (2026-12-21: with no limit a stuck gh held the job until its own time ran out); a write keeps no limit, never cut
# half done
API_SECONDS = 60
NO_ANSWER_IN = "no answer in %d seconds" % API_SECONDS


def gh(*args, data=None, timeout=None):
    try:
        out = subprocess.run(["gh", *args], capture_output=True, text=True, input=data, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError("gh %s: %s" % (" ".join(args[:3]), NO_ANSWER_IN)) from None
    if out.returncode:
        raise RuntimeError("gh %s: %s" % (" ".join(args[:3]), out.stderr.strip()[:300]))
    return out.stdout


# GitHub's own server errors, and no answer at all: nothing about what was asked
BUSY = re.compile(r"\bHTTP 50[0234]\b|%s" % NO_ANSWER_IN)


def api(path):
    """A read of GitHub (GET). GitHub's own server error (BUSY) is read again, twice, some seconds apart
    (2026-12-20, docs/automat/JAMS.md 66: one HTTP 503 on the list of pull requests ended the judge, and a
    green candidate waited for the hourly pass); any other error is raised at once, as a third one is."""
    for wait in (5, 20, None):
        try:
            return json.loads(gh("api", path, timeout=API_SECONDS))
        except RuntimeError as e:
            if wait is None or not BUSY.search(str(e)):
                raise
            time.sleep(wait)


def pages(path):
    """Every item of a list GitHub gives a hundred at a time (a pull request's files or commits): an update
    that changes more than a hundred files is read whole, never left waiting (2026-12-07)."""
    items = []
    for page in range(1, 31):                       # GitHub lists at most 3000 files of a pull request
        got = api("%s%sper_page=100&page=%d" % (path, "&" if "?" in path else "?", page)) or []
        items += got
        if len(got) < 100:
            break
    return items


def version_of_main(repo=""):
    """main's version as GitHub has it now (a pass that merged one pull request judges the next against the new
    main), the checkout's when GitHub cannot be read."""
    try:
        text = file_at(repo, "ike/__init__.py", "main") if repo else ""
    except (RuntimeError, ValueError, KeyError, TypeError) as e:
        print("::warning::main's version could not be read from GitHub: %s" % str(e)[:200])
        text = ""
    m = re.search(r'^__version__ = "([^"]+)"', text or (ROOT / "ike" / "__init__.py").read_text("utf-8"), re.M)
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


def person_text(why, owner, sha, step="judge", now=None, main_sha=""):
    """The one comment of a pull request that is not merged. Since the full automation it asks nothing
    of anyone: it says why and what the automation does next; only the missing token names the owner
    (token_text). Its last lines say when it was judged (recorded_step) and on which main (noted_main)."""
    if why.startswith(TOKEN_WHY):
        text = token_text(owner, sha)
    elif step == "reserved":
        text = ("%s\n**Nota informativa.** Questa riparazione di una parte riservata è pronta: tutti i controlli "
                "sono verdi e due revisori AI di altri fornitori l'hanno approvata. Non entra in `main` da sola: "
                "aspetta la firma (`python3 tools/publish.py` la mostra e chiede prima di firmare). Finché è pronta "
                "AUTOMAT non la riprova.\n%s" % (MARK, VERDICT % (sha or "-", "reserved")))
    else:
        text = ("%s\n**Nota informativa, non serve fare niente.** Questa pull request non è ancora entrata in `main`: "
                "%s.\n\nCosa succede adesso: %s. Niente viene chiuso o abbandonato: AUTOMAT (la manutenzione "
                "automatica) riprova finché passa.\n%s\n%s" % (MARK, why, NEXT.get(step, NEXT["judge"]),
                                                                 NEXT_MARK % step, VERDICT % (sha or "-", "retrying")))
    return text + "\n" + JUDGED_MARK % stamp(now) + ("\n" + MAIN_MARK % main_sha if main_sha else "")


def notes(repo, n):
    """The bot's notes on a pull request (MARK), oldest first, every page read (a pull request retried for weeks has
    more than a hundred comments): [{"id", "body", "updated_at"}]."""
    out = gh("api", "--paginate", "repos/%s/issues/%d/comments?per_page=100" % (repo, n), "--jq",
             '[.[] | select(.user.login == "%s") | {id, body, updated_at}]' % BOT) or ""
    decoder, at, said = json.JSONDecoder(), 0, []
    while out[at:].strip():                     # one list a page, one after another
        at = len(out) - len(out[at:].lstrip())
        page, at = decoder.raw_decode(out, at)
        said += page
    return [c for c in said if MARK in (c.get("body") or "")]


def tell_person(repo, n, why, owner, sha="", step="judge", main_sha="", now=None):
    """One comment per pull request (informational; the missing token names the owner); a later reason, or a later
    judging, is written into that same comment, never in a new one: the first of its notes, the one recorded_step
    reads. main_sha: main's head when it was judged (MAIN_MARK); now: when it was judged (JUDGED_MARK)."""
    body = person_text(why, owner, sha, step, now, main_sha)
    mine = notes(repo, n)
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


def _main_runs(repo, proofs):
    """{workflow: main's newest completed run} for the jobs an untested fix must make pass (proof_jobs; gone). None
    in place of a run that ended without one of them because a source could not be read there: it tells nothing of
    that job."""
    led, runs = _tool("maintenance-ledger"), {}
    for name in sorted({Path(path).name for path, _job in proofs}):
        run = led.run_info(repo, name, api, branch="main", completed=True)
        blind = run and any(job_unread(repo, run, job) for path, job in proofs if Path(path).name == name)
        runs[name] = None if blind else run
    return runs


def own_failure(run, job):
    """Whether this job of a run (the whole run for "") failed or ran out of time itself: never a run that was
    cancelled, lost or stopped before the job."""
    own = ((run.get("jobs") or {}).get(job) or {}) if job else run
    return own.get("conclusion") in ("failure", "timed_out")


def still_in_main(repo, main, failed):
    """Whether main at this very commit has the same failure ({(workflow, job): the steps that failed}): for each
    job, main's newest completed run of its workflow (_main_runs) is of that commit, and the job failed itself
    there at those steps. Main merged into a branch brings that failure with it. False for a job with no step
    named, a run of an older main, a run not read, a job that passed there, was not made or failed elsewhere,
    and when no job is given (GitHub is not asked then)."""
    runs = _main_runs(repo, set(failed)) if failed else {}

    def same(path, job, steps):
        run = runs.get(Path(path).name) or {}
        there = ((run.get("jobs") or {}).get(job) or {}).get("steps") or {}
        return bool(steps) and run.get("head_sha") == main and own_failure(run, job) \
            and all(there.get(step) == "failure" for step in steps)
    return bool(failed) and all(same(path, job, steps) for (path, job), steps in failed.items())


def gather_evidence(repo, sha, ref="", commits=()):
    """The runs of Tests, Arch Linux and Security on this commit (and the proof's on its fix's branch, a workflow an
    AI repaired: runs_of), with their jobs and steps, main's own runs of the jobs an untested fix must make pass
    (_main_runs), and the skipped tests of its Tests and Arch Linux runs (tools/maintenance-ledger.py, GET calls
    only), or None."""
    led = _tool("maintenance-ledger")
    try:
        runs = {wf: led.run_info(repo, wf, led.gh_api, sha=sha) for wf in runs_of(ref, commits)}
        main = _main_runs(repo, proof_jobs(commits))
    except (RuntimeError, ValueError, KeyError) as e:
        print("the runs of the commit could not be read: %s" % str(e)[:200])
        return None
    return {"runs": runs, "main": main, "skips": led.commit_skips(repo, runs, led.gh_api)}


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


def refresh_branch(repo, ref, sha, cwd=ROOT, reset=False, reversion=False, raised=False, after=None):
    """(commit, why): main merged into the candidate's branch (make_refresh; reset: the files in
    conflict as main's; reversion: the version as main's; raised: the version past main's published one), checked as the merge will check it, pushed
    to that branch only (a fast-forward, never main) with the owner's token IKE_WORKFLOW_TOKEN when set
    (its push starts the pull request's own checks), else with the workflow's token and then its workflows
    started on it (that token's push starts no workflow): Tests, Security and Arch Linux, or the proof of an
    untested fix alone (refreshed_runs). after: what makes the commit that follows the refresh, pushed with it
    (the repair with no AI of the refreshed tree)."""
    import base64
    if not verified_branch(ref) or not ref.startswith("automation/"):
        return "", "not a branch of the automation"
    if not fetch_commit(sha, cwd):
        return "", "the commits could not be fetched"
    main_sha = _out(cwd, "rev-parse", "origin/main^{commit}")
    commit, why = make_refresh(ref, sha, main_sha, cwd, reset, reversion, raised)
    if why:
        return "", why
    why = refresh_problem(commit, ref, cwd)
    if why:
        return "", "the refresh is not what the merge accepts (%s)" % why
    # what the refreshed tree needs with no AI (tools/automat-repair.py apply: its commit, or "" for none), pushed
    # with it so that the tests run once, on the repaired commit
    commit = after(commit) or commit if after else commit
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
    for workflow in refreshed_runs(repo, ref, sha, commit, cwd):
        if not owner_token or workflow not in RUNS:         # the owner's push started the checks every commit runs
            start(repo, workflow, ref)
    return commit, ""


def refreshed_runs(repo, ref, sha, commit, cwd=ROOT):
    """The workflows to start on the commit a refresh made of this one (sha). A branch whose untested fix has not
    passed its proof on the commit refreshed (failed, not over, never run) starts what the judge starts first on
    any commit: that proof, alone (first_runs). 2026-12-20, PR #550 (docs/automat/JAMS.md 64): after each refresh
    the whole Tests, Security and Arch Linux ran first, and the proof that alone decides whether the AIs are asked
    again started only when the judge came by after them, an hour for a fix already known to fail. A proof that
    passed there most likely passes again: everything starts together (runs_of), as for a branch with no proof
    to give, and when GitHub cannot be read. The branch's commits are read from git: their messages name the
    proofs."""
    said = _out(cwd, "log", "--format=%B%x00", "origin/main..%s" % commit).split("\0")
    commits = [{"commit": {"message": message.strip()}} for message in said if message.strip()]
    try:
        proofs = proof_runs(repo, sha, commits)
    except PROOF_UNREAD:
        proofs = []
    if all(result == "success" for _name, _run, result in proofs):
        return runs_of(ref, commits)
    return first_runs(ref, commits, [(name, {}, "") for name, _run, _result in proofs])   # no run there yet


def reserved_ready(repo, read=None):
    """The reserved parts' repairs ready for the owner's signature (rule 11): the open pull requests of this
    repository on a reserved part's branch, with the label automat-reserved, whose last commit has every check the
    merge needs passed and two approving reviews of other providers than the author's. read: a GET of GitHub's API
    (gh, the workflow's token; tools/publish.py passes the owner's own). [{"n", "title", "ref", "sha", "draft", "part",
    "data", "why", "reviews", "diffstat"}], data: the proposal a workflow's repair is kept in ("" for a tool);
    RuntimeError or ValueError when GitHub could not be read."""
    read, rules, rv = read or api, _tool("automat-rules"), _tool("ai-review")
    out = []
    for p in read("repos/%s/pulls?state=open&per_page=100" % repo) or ():
        head = p.get("head") or {}
        ref, sha, n = head.get("ref", ""), head.get("sha") or "", p.get("number")
        part = rules.reserved_part(ref)
        if not part or (head.get("repo") or {}).get("full_name") != repo or not re.fullmatch(r"[0-9a-f]{40}", sha) \
                or RESERVED_LABEL not in [x.get("name") for x in p.get("labels") or ()]:
            continue
        if _checks_verdict(read("repos/%s/commits/%s/check-runs?per_page=100" % (repo, sha)).get("check_runs", []),
                           ref) is not None:
            continue
        commits = read("repos/%s/pulls/%d/commits?per_page=100" % (repo, n))
        result = rv.result_in(read("repos/%s/issues/%d/comments?per_page=100" % (repo, n)), sha)
        if rv.problem(result, sha, rv.authors(commits)[0], rv.WORKFLOW_REVIEWS, floor=rv.WORKFLOW_REVIEWS):
            continue
        whys = [rules.reserved_in((c.get("commit") or {}).get("message") or "").get(part) for c in commits]
        files = read("repos/%s/pulls/%d/files?per_page=100" % (repo, n))
        data = rules.reserved_proposal(part)
        out.append({"n": n, "title": p.get("title") or "", "ref": ref, "sha": sha, "draft": bool(p.get("draft")),
                    "part": part, "data": data if data in [f.get("filename") for f in files] else "",
                    "why": ([w for w in whys if w] or ["?"])[-1],
                    "reviews": ", ".join("%s: %s" % (r.get("provider"), r.get("verdict")) for r in result["reviews"]),
                    "diffstat": ", ".join("%s +%s -%s" % (f.get("filename"), f.get("additions", 0),
                                                         f.get("deletions", 0)) for f in files)})
    return out


def merge_token(files):
    """The token of the merge: the workflow's own, or for a pull request that changes the workflows (the
    CI pins' candidate, already verified line by line; a workflow an AI repaired, rule 10) the repository secret
    IKE_WORKFLOW_TOKEN when the owner set it (GitHub refuses workflow changes to the workflow's token)."""
    import os
    if any((f.get("filename") or "").startswith(".github/") for f in files or ()):
        return os.environ.get("IKE_WORKFLOW_TOKEN") or None
    return None


def merge_it(repo, pr, sha):
    """The merge, with the workflow's token, at exactly this commit; then main's own checks."""
    import os
    n = pr["number"]
    try:
        files = pages("repos/%s/pulls/%d/files" % (repo, n))
    except (RuntimeError, ValueError):
        files = []
    if reserved_ref(pr.get("head", {}).get("ref", "")):
        raise RuntimeError("#%d is a reserved part's repair: only the owner merges it, while signing" % n)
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
    for workflow in RUNS:
        gh("workflow", "run", workflow, "--repo", repo, "--ref", "main")
    for workflow in failed_on_main(repo, pr):
        start(repo, workflow, "main")
    delete_head(repo, pr, sha)


def failed_on_main(repo, pr):
    """The workflows of main whose failure a merged fix of main answered (its commits "autofix: attempt N after a
    failure of "<name>""), other than RUNS, which start anyway: started again at once (2026-12-07), so the fix is
    proven and what the failure held (a component's candidate, a daily check) goes on the same day, not at the
    next schedule. Nothing when they cannot be read: the schedule still runs them."""
    if (pr.get("head") or {}).get("ref") != FIX_MAIN:
        return []
    try:
        said = (FAILED_IN.match((c.get("commit") or {}).get("message") or "")
                for c in pages("repos/%s/pulls/%d/commits" % (repo, pr["number"])))
        names = {m.group(1) for m in said if m}
        flows = (api("repos/%s/actions/workflows?per_page=100" % repo) or {}).get("workflows") or [] if names else []
    except (RuntimeError, ValueError, AttributeError) as e:
        print("::warning::the workflows the fix answered could not be read: %s" % str(e)[:200])
        return []
    return sorted({w.get("path", "").rsplit("/", 1)[-1] for w in flows if w.get("name") in names} - set(RUNS))


def delete_head(repo, pr, sha, push=None):
    """The merged head branch deleted (2026-11-24): GitHub's "delete head branches" does not fire for a
    merge made by github-actions[bot]. Only an isolated candidate of the full chain (automation/update/<id>,
    automation/builder/<id>) of this repository, never automation/autofix-main,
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
        comments = pages("repos/%s/issues/%d/comments" % (repo, n))
    except (RuntimeError, ValueError) as e:
        print("::warning::the AI review could not be read: %s" % str(e)[:200])
        return None
    mine = [x for x in statuses or () if x.get("context") == rv.STATUS and (x.get("creator") or {}).get("login") == BOT]
    return {"status": bool(mine) and mine[0].get("state") == "success", "result": rv.result_in(comments, sha),
            "when": _review_when(rv, comments, sha)}


def _review_when(rv, comments, sha):
    """When the newest review comment of this commit was written (GitHub's time), or "" (rv: tools/ai-review.py)."""
    when = [c.get("created_at") or "" for c in comments or () if (c.get("user") or {}).get("login") == BOT
            and (rv.MARK_RE.search((c.get("body") or "").split("\n", 1)[0]) or [None, ""])[1] == sha]
    return max(when) if when else ""


def start(repo, workflow, ref, *fields):
    """A workflow of this repository started by a dispatch; False (and a warning) when it could not be."""
    try:
        gh("workflow", "run", workflow, "--repo", repo, "--ref", ref, *[x for f in fields for x in ("-f", f)])
        return True
    except RuntimeError as e:
        print("::warning::%s could not be started on %s: %s" % (workflow, ref, str(e)[:200]))
        return False


def follow(repo, pr, sha, why, step, commits=(), dry_run=False, main=None):
    """The follow-up of a pull request that is not merged: its informational comment, and what the automation starts
    at once (_start_next): the fix with the reason, the rebuild, the refresh, or the commit's checks once more.
    main: the pass's view of main, recorded in the note (main_now). Returns the step taken."""
    n, ref = pr["number"], pr["head"]["ref"]
    owner = repo.split("/")[0]
    if dry_run:
        print("#%d (%s): next: %s" % (n, ref, step))
        return step
    if step == "refresh":
        # main merged in, the version files and CHANGELOG moved to main's unpublished version or past its published one
        how = {"raised": True} if why.startswith(RAISE_WHY) else {"reversion": True}
        commit, bad = refresh_branch(repo, ref, sha, **how)
        if bad and CONFLICT in bad:
            if rebuilt_daily(ref):
                step = "rebuild"
            else:
                commit, bad = refresh_branch(repo, ref, sha, reset=True, **how)
        if not bad:
            gh("pr", "comment", str(n), "--repo", repo, "--body",
               "Nota informativa: `main` è stato unito nel ramo (%s, nessuna AI; versione e CHANGELOG portati a quelli "
               "di `main`, o alla versione successiva se quella di `main` è pubblicata). Ripartono test, Security e Arch Linux." % commit[:10])
            return "refresh"
        if step == "refresh":
            why, step = "%s; the refresh stopped: %s" % (why, bad), "rebuild" if rebuilt_daily(ref) else "judge"
    import datetime
    # the note's moment before what it starts: a check started in the same second is read as run since (ran_after)
    judged = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=1)
    _start_next(repo, ref, sha, step, commits)
    tell_person(repo, n, why, owner, sha, step, (main or {}).get("sha", ""), now=judged)
    return step


def _start_next(repo, ref, sha, step, commits):
    """What the step starts: the rebuild; the fix with the reason, unless it was asked for this commit in the last
    PLAN_AGAIN_HOURS (main moved inside the plan's window); the checks once more, the first ones only (first_runs: a
    fix whose proof fails costs the proof alone, JAMS.md 52). Never beside the automatic fix at work on the commit:
    judge_pr stops first (_at_work)."""
    if step == "rebuild":
        start(repo, "daily-maintenance.yml", "main")
    elif step == "fix" and not asked_lately(repo, "autofix.yml", PLAN_TITLE % ("refused/" + sha), PLAN_AGAIN_HOURS):
        start(repo, "autofix.yml", "main", "run_id=%s" % (os.environ.get("GITHUB_RUN_ID") or "0"),
              "work=refused/%s" % sha)
    elif step == "checks":
        proofs = _proofs(repo, sha, commits)
        for workflow in first_runs(ref, commits, proofs) if proofs is not None else ():
            start(repo, workflow, ref)


def round_since(repo, ref, since, unread, running=False, now=None):
    """Whether a round of AUTOMAT's fix started on this branch since this moment (GitHub's time; automat-fix.yml's
    runs, GET only), running: and has not ended yet, started less than STUCK_AFTER_HOURS ago (GitHub has left runs
    queued for ever: such a round holds nothing); unread when they cannot be read, False with no moment."""
    if not since:
        return False
    try:
        runs = api("repos/%s/actions/workflows/automat-fix.yml/runs?created=%%3E%%3D%s&per_page=100" % (repo, since))
    except (RuntimeError, ValueError) as e:
        print("::warning::the AUTOMAT fix's runs could not be read: %s" % str(e)[:200])
        return unread
    title = _tool("automat-fix").ROUND_TITLE                            # automat-fix.yml's run-name
    titles = (title.match(str(r.get("display_title") or "")) for r in (runs or {}).get("workflow_runs") or ()
              if not running or (r.get("status") != "completed" and _hours_since(
                  r.get("run_started_at") or r.get("created_at") or "", now, unread=0) < STUCK_AFTER_HOURS))
    return ref in {m.group(1) for m in titles if m}


PLAN_TITLE = "Automatic fix: %s"          # autofix.yml's run-name: the work it was asked for
PLAN_AGAIN_HOURS = 1
REVIEW_TITLE = "AI review of %s"          # ai-review.yml's run-name: the commit it reviews


def asked_lately(repo, workflow, title, hours, now=None):
    """Whether a run of this workflow with this title (its run-name) was made in the last hours: a question already
    asked, not asked again on every pass. True when GitHub cannot be read (asked on no doubt)."""
    import datetime
    since = stamp((now or datetime.datetime.now(datetime.timezone.utc)) - datetime.timedelta(hours=hours))
    try:
        runs = api("repos/%s/actions/workflows/%s/runs?created=%%3E%%3D%s&per_page=100" % (repo, workflow, since))
    except (RuntimeError, ValueError) as e:
        print("::warning::the runs of %s could not be read: %s" % (workflow, str(e)[:200]))
        return True
    return any(r.get("display_title") == title for r in (runs or {}).get("workflow_runs") or ())


def _automation_prs(repo):
    """(pull request, its branch, its last commit, its comments) for each open pull request of the automation."""
    for p in api("repos/%s/pulls?state=open&per_page=100" % repo) or ():
        head = p.get("head") or {}
        ref, sha = head.get("ref", ""), head.get("sha") or ""
        if (head.get("repo") or {}).get("full_name") != repo or not verified_branch(ref) \
                or not re.fullmatch(r"[0-9a-f]{40}", sha):
            continue
        try:
            said = pages("repos/%s/issues/%d/comments" % (repo, p["number"]))
        except (RuntimeError, ValueError):
            said = []
        yield p, ref, sha, said


LOST_AFTER_HOURS = 0.5                               # a failure handed over at its end has had this long (hand_over)
LOST = {"cancelled", "startup_failure", "stale"}   # a run that ended without judging the code
STUCK_AFTER_HOURS = 3                                # a run still queued or running this long was lost


def _run_lost(repo, run, now=None):
    """Whether a run of the checks ended, or hangs, without having judged the code: cancelled, never started, stale,
    queued or running for STUCK_AFTER_HOURS since its last start (a run started again keeps the day it was made), or
    "failure" with no job of its own failed (its jobs cancelled or never run: the account's suspension of 2026-12-07
    left #550 so)."""
    if run.get("status") != "completed":
        return _hours_since(run.get("run_started_at") or run.get("created_at") or "", now) >= STUCK_AFTER_HOURS
    if run.get("conclusion") in LOST:
        return True
    if run.get("conclusion") != "failure":
        return False
    try:
        jobs = api("repos/%s/actions/runs/%s/jobs?per_page=100" % (repo, run["id"])).get("jobs", [])
    except (RuntimeError, ValueError, AttributeError):
        return False
    return not any(j.get("conclusion") in ("failure", "timed_out") for j in jobs)


# what reading a fix's proof from GitHub may raise: the caller then takes the side that starts or asks nothing new
PROOF_UNREAD = (RuntimeError, ValueError, KeyError, AttributeError, TypeError)


def proof_result(run, job):
    """What the newest run on a commit shows of the job an untested fix must make pass: "" while there is no run or
    its work is not over (ended); the job's own conclusion; without the job, the run's conclusion when it ended
    badly (it stopped before the job) and "absent" when it ended well (the work the job did is not planned there
    any more: gone; or its source could not be read: proof_runs). job "": the whole run's conclusion."""
    if not run or not ended(run):
        return ""
    jobs = run.get("jobs") or {}
    if job in jobs:
        return jobs[job].get("conclusion") or ""
    whole = run.get("conclusion") or ""
    return "absent" if job and whole == "success" else whole


# a run that could not read a component's source is run once more at once, then when its last try ended
# SOURCE_AGAIN_HOURS ago (a source down for hours is not asked in a loop); after SOURCE_GIVEN_HOURS it is taken as
# it is (the fix itself may be what stops the source from being read)
SOURCE_AGAIN_HOURS, SOURCE_GIVEN_HOURS = 0.5, 24


def source_again(run, now=None):
    """What to do now with a run that could not read a component's source (GitHub's own run, or
    tools/maintenance-ledger.py run_info): "again" (run it once more), "wait" (its last try is too fresh) or
    "given" (a day old: not tried again). A time that cannot be read is no time at all."""
    if _hours_since(run.get("created_at"), now, unread=0) >= SOURCE_GIVEN_HOURS:
        return "given"
    first = int(run.get("run_attempt") or 1) == 1
    return "again" if first or _hours_since(run.get("updated_at"), now, unread=0) >= SOURCE_AGAIN_HOURS else "wait"


def source_unread(repo, run):
    """Whether a run says that a component's source could not be read: the daily check's own notice on one of its
    jobs (tools/check-components.py UNREACHABLE, "tried again tomorrow"). No candidate of that component was made
    there, so a job absent from it tells nothing of the job."""
    words = _tool("check-components").UNREACHABLE
    return any(words in str(note.get("message") or "")
               for job in (run.get("jobs") or {}).values() if job.get("conclusion") == "success"
               for note in api("repos/%s/check-runs/%s/annotations?per_page=100" % (repo, job.get("id"))) or ())


def job_unread(repo, run, job):
    """Whether a run ended well without the job (proof_result "absent") because a component's source could not be
    read there (source_unread): it tells nothing of the job."""
    return proof_result(run, job) == "absent" and source_unread(repo, run)


def _due(run, result, now=None):
    """Whether a proof that could not read its source is to run once more now (proof_runs, source_again)."""
    return result == "unread" and source_again(run, now) == "again"


def proof_runs(repo, sha, commits, now=None):
    """[(workflow, its newest run on this commit, the result there of the job an untested fix must make pass)], one
    per proof job (proof_jobs, proof_result). "unread" in place of "absent" when the run could not read a source
    and is not a day old (source_unread, source_again): the proof was not given, and nothing was planned away
    (2026-12-20, PR #550: GitHub refused the runner's reading of the translator's releases, the run ended well in
    two minutes without the job, and the whole checks started on a fix nothing had proven: docs/automat/JAMS.md
    58). The run as tools/maintenance-ledger.py reads it, {} when there is none. Raises what reading GitHub raises
    (PROOF_UNREAD)."""
    led, found = _tool("maintenance-ledger"), []
    for path, job in sorted(proof_jobs(commits), key=str):
        run = led.run_info(repo, Path(path).name, api, sha=sha) or {}
        blind = source_again(run, now) != "given" and job_unread(repo, run, job)
        found.append((Path(path).name, run, "unread" if blind else proof_result(run, job)))
    return found


def first_runs(ref, commits, proofs):
    """The workflows to start first on a commit. An untested fix is proven by one job alone, the one that failed
    (proof_jobs): when its workflow is not one of the checks every commit runs (RUNS), it runs first and by itself,
    and the others the merge reads (runs_of) start once it has ended and not badly (2026-12-20, PR #550: each of
    seven failed attempts ran Tests and Arch Linux whole, about 240 machine minutes that decided nothing, beside
    the proof, 20 to 30 minutes, that alone decided: docs/automat/JAMS.md 52). Passed, skipped, or ended without
    the job: everything, and the merge's own rules judge (failed_job_unproven); a proof that could not read its
    source is still to give (start_owed). proofs: proof_runs of the commit, read (_proofs waits when it cannot)."""
    alone = {name for name, _run, result in proofs
             if name not in RUNS and (not result or result == "unread" or result in BAD_CONCLUSIONS)}
    return tuple(sorted(alone)) or runs_of(ref, commits)


def _counted(check, ref):
    """Whether the merge reads this check: never the automation's own reporting jobs (N7), nor the fingerprinting
    proof but on its own fix's branch (it informs, it holds only its own fix: rule 8)."""
    name = check.get("name") or ""
    return name not in OWN_JOBS and name.split(" / ")[-1] not in OWN_JOBS and (name != PROOF_CHECK or proof_fix(ref))


def running(checks, ref, now=None):
    """Whether a check the merge reads still runs on this commit (its newest run, newest_checks), started less than
    STUCK_AFTER_HOURS ago: its end wakes the judge again, and nothing is decided meanwhile."""
    return any(_counted(c, ref) and c.get("status") != "completed"
               and _hours_since(c.get("started_at") or "", now) < STUCK_AFTER_HOURS for c in newest_checks(checks))


def ran_after(checks, ref, when):
    """Whether a check the merge reads started on this commit after this moment (the judging of its note)."""
    return any(_counted(c, ref) and (c.get("started_at") or "") > when for c in newest_checks(checks))


def commit_runs(repo, ref, sha, commits):
    """{workflow: its runs on this commit, newest first} for each workflow the merge reads there (runs_of); a run
    waiting for a person's approval is no run, and a workflow whose runs cannot be read is left out (GET only)."""
    found = {}
    for workflow in runs_of(ref, commits):
        try:
            runs = api("repos/%s/actions/workflows/%s/runs?head_sha=%s&per_page=20" % (repo, workflow, sha))
        except (RuntimeError, ValueError) as e:
            print("::warning::the runs of %s on %s could not be read: %s" % (workflow, ref, str(e)[:200]))
            continue
        found[workflow] = [r for r in (runs or {}).get("workflow_runs") or ()
                           if r.get("conclusion") != "action_required"]
    return found


LOST_TRIES = 2          # the runs of one workflow on one commit a lost run is started again within (owed_runs)
LOST_AGAIN_HOURS = 1    # past them, the hours between two starts of a run lost again: an outage, never the code's


def owed_runs(repo, proofs, runs, first, now=None):
    """(again, owed): what this commit's checks owe, the one place the judge decides it (until 2026-12-21 the judge of
    one commit, the hourly pass and the daily check each had their own, and a commit whose judge's dispatch was lost
    waited for the daily check: JAMS.md 77). again: the proofs of an untested fix that could not read their source
    and are due to run once more [(workflow, run)] (source_again, JAMS.md 58); owed: each of the first ones
    (first_runs, JAMS.md 52) that never ran on the commit (2026-12-07: a lost event or dispatch left a pull request
    waiting for its Tests for ever), and each workflow the merge reads whose newest run was lost (_run_lost:
    cancelled, never started, hanging, failed with no job of its own failed; JAMS.md 28 and 41): at once while it
    has fewer than LOST_TRIES runs there, then LOST_AGAIN_HOURS after its last start (a lost run is GitHub's, as an
    account's suspension: no AI round is asked for it, and no pass starts it on every wake). runs: commit_runs."""
    again = [(name, run) for name, run, result in proofs if _due(run, result, now)]
    owed = [w for w, mine in sorted(runs.items()) if (not mine and w in first) or (mine and (
        len(mine) < LOST_TRIES or _hours_since(mine[0].get("created_at") or "", now) >= LOST_AGAIN_HOURS)
        and _run_lost(repo, mine[0], now))]
    return again, owed


def start_owed(repo, ref, again, owed):
    """What the commit's checks owe (owed_runs), started on its branch: the proofs run once more, the workflows
    dispatched. The workflows started."""
    started = []
    for name, run in again:
        try:
            gh("api", "-X", "POST", "repos/%s/actions/runs/%s/rerun" % (repo, run["id"]))
            print("%s on %s could not read a component's source: run %s once more" % (name, ref, run["id"]))
            started.append(name)
        except RuntimeError as e:
            print("::warning::a proof that could not read its source was not run again: %s" % str(e)[:200])
    return started + [w for w in owed if start(repo, w, ref)]


def hand_over(repo, ref, proofs, dry_run=False, now=None):
    """The run on this commit in which the job an untested fix must make pass failed (proof_runs), handed to the
    automatic fix, whose plan reads it (tools/autofix-plan.py _daily_candidates), when nobody acted on it: it ended
    LOST_AFTER_HOURS ago, no round of AUTOMAT's fix started on the branch since it was made (its hand-over was lost,
    or the branch's copy of the workflow has none yet: JAMS.md 42) or every such round ended without a push (this
    commit is still the branch's: until 2026-12-21 that held the hand-over for ever), and it was not handed over in
    the last PLAN_AGAIN_HOURS: at most once an hour (the pass comes by far more often). Never on a doubt. The id
    handed over, or ""."""
    for _name, run, result in proofs:
        rid = str(run.get("id") or "")
        if result != "failure" or not rid or _hours_since(run.get("updated_at") or "", now) < LOST_AFTER_HOURS:
            continue
        if round_since(repo, ref, run.get("created_at") or "", unread=True, running=True, now=now) or \
                asked_lately(repo, "autofix.yml", PLAN_TITLE % ("run/" + rid), PLAN_AGAIN_HOURS, now):
            continue
        if not dry_run:
            start(repo, "autofix.yml", "main", "run_id=" + rid)
        return rid
    return ""


def review_waits(repo, sha, said, now=None):
    """Whether this commit's AI review is still to come: asked in the last REVIEW_AGAIN_HOURS and not written yet,
    or written with no answer less than REVIEW_AGAIN_HOURS ago (said: the pull request's comments). The review's
    own end wakes the judge."""
    rv = _tool("ai-review")
    result = rv.result_in(said, sha)
    if result is None:
        return asked_lately(repo, "ai-review.yml", REVIEW_TITLE % sha, REVIEW_AGAIN_HOURS, now)
    return result.get("verdict") not in ("approve", "reject") and \
        _hours_since(_review_when(rv, said, sha), now) < REVIEW_AGAIN_HOURS


def _proofs(repo, sha, commits, now=None):
    """proof_runs of the commit, read once a pass; None when GitHub cannot be read (an untested fix is then judged on
    a later pass: a proof whose source notice could not be read is never taken for one that planned the job away,
    JAMS.md 58)."""
    try:
        return proof_runs(repo, sha, commits, now)
    except PROOF_UNREAD as e:
        print("::warning::the proof of an untested fix could not be read: %s" % str(e)[:200])
        return None


def _committed(commits):
    """When the pull request's last commit was made (GitHub's time), or ""."""
    return (((commits or [{}])[-1].get("commit") or {}).get("committer") or {}).get("date") or ""


def _checks_owed(repo, pr, commits, dry_run=False, now=None, main=None):
    """What stops the judging of this commit before its verdict, as what was done, or "": its proof's state not
    read (judged on a later pass), its failed proof nobody acted on (hand_over), what its checks owe (owed_runs),
    started, unless a round of the automatic fix started since the commit still runs (it pushes the next one and
    wakes the judge: a commit left for the AIs gets no checks beside them), a proof that could not read its source
    waiting for its next try (JAMS.md 58), a run of its checks not ended yet, and a run lost again waiting for its
    next start: a lost run is GitHub's, never a verdict on the code nor an AI round (2026-12-21). A run lost
    LOST_TRIES times or more and started again is told in the note (LOST_WHY, next "judge")."""
    ref, sha = pr["head"]["ref"], pr["head"]["sha"]
    proofs = _proofs(repo, sha, commits, now)
    if proofs is None:
        return "the proof of its fix could not be read: judged on a later pass"
    handed = hand_over(repo, ref, proofs, dry_run, now)
    if handed:
        return "its proof failed and nobody acted on it: run %s handed to the automatic fix" % handed
    runs = commit_runs(repo, ref, sha, commits)
    again, owed = owed_runs(repo, proofs, runs, first_runs(ref, commits, proofs), now)
    if (again or owed) and round_since(repo, ref, _committed(commits), unread=False, running=True, now=now):
        return "a round of the automatic fix works on this commit: its push wakes the judge"
    if again or owed:
        started = [name for name, _run in again] + owed if dry_run else start_owed(repo, ref, again, owed)
        tired = [w for w in owed if len(runs.get(w) or ()) >= LOST_TRIES]
        if tired and not dry_run:
            tell_person(repo, pr["number"], LOST_WHY % (", ".join(tired), len(runs[tired[0]])), repo.split("/")[0],
                        sha, "judge", (main or {}).get("sha", ""))
        return "started: %s" % (", ".join(started) or "nothing, GitHub refused")
    if any(result == "unread" for _name, _run, result in proofs):
        return "its proof could not read a component's source: run once more when it is due"
    # a run not ended yet (a dispatch whose jobs wait for a runner shows no check), or lost and not due yet
    pending = [w for w, mine in sorted(runs.items())
               if mine and (mine[0].get("status") != "completed" or _run_lost(repo, mine[0], now))]
    return "its runs of %s have not ended, or were lost (started again within the hour, no AI)" % (
        ", ".join(pending)) if pending else ""


def _at_work(repo, ref, commits, now=None):
    """Whether a round of the automatic fix started on the branch since the commit was made still runs, so that
    nothing is started or decided beside it: its push wakes the judge; a round that ends without one wakes nothing,
    and the hour's pass judges the commit. True when GitHub cannot be read."""
    return round_since(repo, ref, _committed(commits), unread=True, running=True, now=now)


def failed_lately(failed, now=None):
    """Whether a check the merge reads failed less than LOST_AFTER_HOURS ago (failed: their newest runs that did not
    pass): its own run hands it to the automatic fix's plan, whose round has then started (_at_work sees it), so the
    judge starts nothing beside it until then (2026-12-21: the checks once more, about 240 runner minutes, ran
    beside the plan's coming round). The hour's pass judges it."""
    return any(_hours_since(c.get("completed_at") or "", now) < LOST_AFTER_HOURS for c in failed)


CHECKS_AGAIN_HOURS = 1  # a note's checks once more that have not started since: started again (a lost dispatch)


def _noted(mine, step, when, rerun, main, full, now=None):
    """Whether this pass reads the commit no further: its note (mine, recorded_step's step and when) was judged
    today (any day when the pass was woken for another commit: full false), its checks did not run since (rerun;
    checks it started, or lost runs it started again, that have not begun CHECKS_AGAIN_HOURS later are started
    again), and main is the same (its
    head in the note, MAIN_MARK; never after this pass's own merge: JAMS.md 61)."""
    if not when or rerun or (main or {}).get("merged"):
        return False
    body = mine[0].get("body") or ""
    if (step == "checks" or LOST_WHY.split("%s")[0] in body) and _hours_since(when, now) >= CHECKS_AGAIN_HOURS:
        return False
    head = MAIN_RE.search(body)
    return bool(head) and head.group(1) == (main or {}).get("sha") and (when[:10] == stamp(now)[:10] or not full)


def judge_pr(repo, pr, said, dry_run=False, now=None, main=None, full=True):
    """One pull request's turn in the pass, the one ladder. A reserved part's repair that is ready waits for the
    owner. A commit read no further (_noted) costs its checks' read: only its failed proof nobody acted on is
    handed over (hand_over), and while a check of it waits, what its checks owe is started (a run lost again, each
    hour). Else: while a check runs or has not run nothing is decided (its end wakes the judge), but a conflict with
    main is refreshed at once (GitHub runs no check of a pull request in conflict); what stops its judging is done
    (_checks_owed); while a check waits, one failed within the half hour (failed_lately), a round of the automatic
    fix is at work on it (_at_work) or its AI review is being written, nothing more is read; anything else is
    judged (judge_commit). said: its comments; main: the pass's view of main (main_now); full: false when the pass
    was woken for another commit. Returns what was done."""
    n, ref, sha = pr["number"], pr["head"]["ref"], pr["head"]["sha"]
    mine = [c for c in said if (c.get("user") or {}).get("login") == BOT and MARK in (c.get("body") or "")]
    if any(VERDICT % (sha, "reserved") in (c.get("body") or "") for c in mine):
        return "ready, it waits for the owner's signature"            # never retried (rule 11)
    checks = api("repos/%s/commits/%s/check-runs?per_page=100" % (repo, sha)).get("check_runs", [])
    step, when = recorded_step(mine, sha)
    rerun = bool(when) and ran_after(checks, ref, when)
    noted = _noted(mine, step, when, rerun, main, full, now)
    waits, busy = _checks_verdict(checks, ref), running(checks, ref, now)
    waiting = bool(waits) and waits[0] == "wait"
    failed = [c for c in newest_checks(checks) if _counted(c, ref) and c.get("conclusion") in BAD_CONCLUSIONS]
    if noted and not waiting:
        proofs = _proofs(repo, sha, pages("repos/%s/pulls/%d/commits" % (repo, n)), now) if failed else None
        handed = hand_over(repo, ref, proofs or (), dry_run, now)
        return "its proof failed and nobody acted on it: run %s handed over" % handed if handed else "judged today"
    if (busy or waiting) and not noted and not dry_run and conflicts_with_main(repo, n, tries=2):
        return _refresh_conflicting(repo, pr, sha, main)       # its checks would not run, or decide nothing
    if busy:
        return "a check runs: judged when it ends"
    commits = pages("repos/%s/pulls/%d/commits" % (repo, n))
    stopped = _checks_owed(repo, pr, commits, dry_run, now, main)
    if stopped or waiting:
        return stopped or "waiting: %s" % waits[1]
    if failed_lately(failed, now):
        return "a check failed within the half hour: the automatic fix's plan reads it first, judged on a later pass"
    if _at_work(repo, ref, commits, now):
        return "a round of the automatic fix is at work on this commit: its push wakes the judge"
    if ai_commits(commits) and review_waits(repo, sha, said, now):
        return "its AI review is being written"
    again = step == "fix" or (step == "checks" and rerun)       # a fix recorded goes on to the fix (the old daily)
    return judge_commit(repo, pr, commits, checks, again, dry_run, now, main)


def judge_commit(repo, pr, commits, checks, again, dry_run=False, now=None, main=None):
    """The verdict on the pull request's last commit, and what follows it: refreshed when it conflicts with main or
    is behind it (always after a merge of this pass: one merge a pass, the others then refreshed on the new main),
    merged when fully verified, the reserved part's repair left for the owner, else followed (follow, next_step).
    again: next_step's. Returns what was done."""
    n, ref, sha = pr["number"], pr["head"]["ref"], pr["head"]["sha"]
    commits, files = _pr_contents(repo, pr, sha, commits)
    main_version = version_of_main(repo)
    given = dict(published=released(repo, "v" + main_version), main_version=main_version,
                 sha_of=lambda path: _sha_at(repo, sha, path))
    judged_from_git(commits, ref, sha)
    has_ai = bool(ai_commits(not_taken_back(commits)))
    if not dry_run and conflicts_with_main(repo, n):
        return _refresh_conflicting(repo, pr, sha, main)
    verdict = _judged(repo, pr, sha, commits, files, checks, given, dry_run, now)
    if verdict is None:
        return "the AI review is asked for %s" % sha[:10]
    kind, why = verdict
    said = {"merge": "fully verified: merge", "wait": "waiting: ", "person": "not merged: ",
            "reserved": "ready, not merged: "}[kind] + why
    if kind == "reserved" and not dry_run:
        gh("api", "-X", "POST", "repos/%s/issues/%d/labels" % (repo, n), "-f", "labels[]=" + RESERVED_LABEL)
        tell_person(repo, n, why, repo.split("/")[0], sha, "reserved")
    if dry_run or kind in ("wait", "reserved"):
        return said
    if kind == "person":
        step = follow(repo, pr, sha, why, next_step(why, ref, has_ai, again), commits, main=main)
        return "%s; next: %s" % (said, step)
    if (main or {}).get("merged") or behind_main(repo, sha):
        return _refresh_behind(repo, pr, sha, main)
    try:
        merge_it(repo, pr, sha)
    except RuntimeError as e:
        if not EXPECTED_CHECK.search(str(e)):
            raise
        return _not_its_own_checks(repo, pr, sha, main)
    return _merged(repo, pr)


def main_now(repo):
    """The pass's view of main: {"sha": its head ("" when it cannot be read: nothing is then read no further),
    "merged": whether this pass merged into it}."""
    try:
        head = str(api("repos/%s/commits/main" % repo).get("sha") or "")
    except (RuntimeError, ValueError, AttributeError) as e:
        print("::warning::main's head could not be read: %s" % str(e)[:200])
        head = ""
    return {"sha": head if re.fullmatch(r"[0-9a-f]{40}", head) else "", "merged": False}


def judge_all(repo, dry_run=False, now=None, woken=""):
    """The one pass (2026-12-21, from the review of AUTOMAT's complexity): every open pull request of the
    automation, each by the same ladder (judge_pr), whatever started the run (a check that ended, a dispatch, a push
    to main, the hour: they only wake it). A pass woken for one commit (woken: its checks ended) judges that one in
    full and reads the others' notes of earlier days no further: a new day is the hour's pass's, or main's. At most
    one merge a pass: AUTOMAT's memory records it, main's checks start once, and the others are then behind main and
    refreshed. A pull request that cannot be judged (GitHub, git, a fault of this file) is told in the log and the
    others go on; the run then ends red. 0, or 1 when one could not be judged."""
    bad, main = [], main_now(repo)
    for p, ref, sha, said in _automation_prs(repo):
        try:
            done = judge_pr(repo, p, said, dry_run, now, main, full=not woken or sha == woken)
        except Exception as e:                  # one pull request never stops the others
            print("::error::#%s (%s) could not be judged: %s: %s" % (p.get("number"), ref, type(e).__name__,
                                                                     str(e)[:300]))
            bad.append(p.get("number"))
            continue
        print("#%d (%s): %s" % (p["number"], ref, done))
        if done.startswith("merged"):
            main = dict(main_now(repo), merged=True)
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sha", default="", help="the commit whose checks ended and woke this pass, if any")
    a = ap.parse_args(argv)
    return judge_all(a.repo, a.dry_run, woken=a.sha if re.fullmatch(r"[0-9a-f]{40}", a.sha) else "")


def _pr_contents(repo, pr, sha, commits):
    """The pull request's commits with their files (the automatic fix of main's too: 2026-12-07, without them a
    tool repaired, YouTube's blocking where AUTOMAT found the error, a new file or a test adapted never passed the
    merge there) and its files, with the whole files the danger checks read, before and after (N1)."""
    n = pr["number"]
    commits = commit_files(repo, commits)
    files = pages("repos/%s/pulls/%d/files" % (repo, n))
    base = (pr.get("base") or {}).get("sha", "")
    fg, rules = _fix_guard(), _tool("automat-rules")
    for f in files:                       # the whole files, before and after (N1)
        name = f.get("filename", "")
        part = rules.proposed_part(name)  # rule 11: a reserved workflow's proposal, judged against main's file
        whole = name.endswith((".py", ".rs", ".sh")) or name == "PKGBUILD" or name.startswith((".github/", "tools/build-")) \
            or fg.tier(name) == "A" or part \
            or name.startswith(("ike/", "launcher/", "ike_boot.py", "vendor/"))  # the danger checks
        if whole and f.get("status") in ("modified", "added"):
            try:
                if f.get("status") == "modified" or part:
                    f["old_source"] = file_at(repo, part or name, base)
                f["new_source"] = file_at(repo, name, sha)
            except (RuntimeError, ValueError, KeyError):
                pass
    _with_environment(repo, files)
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


def _refresh_conflicting(repo, pr, sha, main=None):
    """A pull request in conflict with main, refreshed (main merged in) or followed: what was done."""
    # GitHub starts no pull_request run on a pull request in conflict with main, so nothing would ever judge
    # it (2026-11-28: the fix's CHANGELOG line against main's 1.1.31 notes). main merged in first,
    # as the refresh of a verified candidate does; the refreshed commit is then tested and judged in full
    ref = pr["head"]["ref"]
    commit, why = refresh_branch(repo, ref, sha)
    if why and CONFLICT in why and not rebuilt_daily(ref):
        commit, why = refresh_branch(repo, ref, sha, reset=True)
    if why:
        step = follow(repo, pr, sha, "it conflicts with main, and the refresh stopped: %s" % why,
                      "rebuild" if rebuilt_daily(ref) else "judge", main=main)
        return "in conflict with main, not refreshed: %s; next: %s" % (why, step)
    return "in conflict with main: refreshed (%s); its tests run now, then it is judged" % commit[:10]


def _judged(repo, pr, sha, commits, files, checks, given, dry_run, now=None):
    """The verdict (kind, why) on the commit's checks (check-runs, read once a pass), or None when the AI review was
    asked for: once per commit, again after REVIEW_AGAIN_HOURS when the reviewers did not answer (asked_lately: the
    pass comes by far more often than that). given: judge()'s arguments; the evidence is read only once every check
    passed, and the review once everything else holds."""
    n, ref = pr["number"], pr["head"]["ref"]
    args = (repo, pr, commits, files, checks)
    kind, why = judge(*args, **given)
    if kind != "wait" or why != NO_EVIDENCE:
        return kind, why
    # every check passed: what they verified (security too: this commit's own sandbox and advisories)
    kw = dict(given, evidence=gather_evidence(repo, sha, ref, commits))
    kind, why = judge(*args, **kw)
    if kind != "wait" or why != NO_REVIEW:
        return kind, why
    review = gather_review(repo, n, sha)
    kind, why = judge(*args, review=review or {}, **kw)
    stale = why.startswith(NO_ANSWER) and review is not None and _hours_since(review.get("when"), now) \
        >= REVIEW_AGAIN_HOURS
    if kind == "wait" and (why == NO_REVIEW or stale) and review is not None and not dry_run and \
            not asked_lately(repo, "ai-review.yml", REVIEW_TITLE % sha, REVIEW_AGAIN_HOURS, now):
        start(repo, "ai-review.yml", "main", "sha=" + sha)
        return None
    return kind, why


def _refresh_behind(repo, pr, sha, main=None):
    """Verified, but on an older main: main merged in (the refresh), then its tests again. What was done."""
    n, ref = pr["number"], pr["head"]["ref"]
    commit, why = refresh_branch(repo, ref, sha)
    if why and CONFLICT in why and not rebuilt_daily(ref):
        # a real conflict on a branch nothing rebuilds: the files in conflict as main's, its tests
        # again, and the automatic fix goes on from there (nothing is parked)
        commit, why = refresh_branch(repo, ref, sha, reset=True)
    if why:
        step = follow(repo, pr, sha, "it is verified but behind main, and the refresh stopped: %s" % why,
                      "rebuild" if rebuilt_daily(ref) else "judge", main=main)
        return "verified, not merged: %s; next: %s" % (why, step)
    gh("pr", "comment", str(n), "--repo", repo, "--body",
       "Verificata, ma indietro rispetto a `main`: `main` è stato unito nel ramo (%s, nessuna AI; CHANGELOG e "
       "versione risolti come deciso). Ripartono test, Security e Arch Linux; quando passano entra in `main` da "
       "sola." % commit[:10])
    return "verified, refreshed with main (%s): its tests run again, then it is judged again" % commit[:10]


def _not_its_own_checks(repo, pr, sha, main=None):
    """Verified, but its checks are not the pull request's own (see EXPECTED_CHECK): with the owner's token its
    own runs are started and it merges when they pass; without it: retrying, one note. What was done."""
    n = pr["number"]
    if retrigger(repo, n):
        return "verified; its own pull request runs were started with the owner's token"
    why = "%s (%s): the secret IKE_WORKFLOW_TOKEN is not set" % (TOKEN_WHY, "Required status check is expected")
    tell_person(repo, n, why, repo.split("/")[0], sha, main_sha=(main or {}).get("sha", ""))
    return "verified, not merged: %s; retrying (the owner is told once)" % TOKEN_WHY


def _merged(repo, pr):
    """After the merge: AUTOMAT's memory told; the pass goes on with the other pull requests (main merged into each
    that is verified). What was done."""
    ref = pr["head"]["ref"]
    if os.environ.get("GITHUB_OUTPUT") and ref.startswith("automation/"):
        # AUTOMAT's memory: this branch's fix solved its error (an AI's), and its row of failures ends (any
        # merge: the work is no longer pending for the priority of the free quotas, tools/ai-quota.py)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("merged=%s\n" % ref)
    return "merged; the tests of main started (then the signing notice)"


if __name__ == "__main__":
    sys.exit(main())
