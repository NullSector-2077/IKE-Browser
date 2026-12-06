#!/usr/bin/env python3
"""The maintenance ledger: one tracked state per component update (WP3 of the maintenance plan).

The ledger lives in one GitHub issue labelled ``maintenance-ledger``, written
only by the daily check (daily-check.yml, job ledger): a readable table and,
between two markers, a JSON block that the next run reads back. Each entry is
one update of one component, its key ``<component id>@<new version>``:

    component, kind, from -> to, state, reason, attempts, first and last seen,
    last run URL, next retry, update mode, a short history

States: detected, candidate, testing, fixing, passed, blocked, needs-person,
retry-later. The same update is never added twice (the key); a failed one
stays with its reason and is tried again when its time comes (retry-later)
or when main changes (blocked); an update that reached main is "passed", and
finished entries leave after PRUNE_DAYS. A new dependency found in the
repository (tools/inventory.py: a component id never seen before) is an entry
too: "passed" once the tests of main are green with it, "needs-person" when
the inventory says it is used but not declared.

Security findings (WP6 and WP7): each advisory of a component (RustSec for the
crates, OSV for PyPI, npm and the GitHub Actions, Arch's security tracker for
the Arch packages: the inventory's ``advisories``) is one entry, key
``<component id>@<advisory id>``, recorded once; a failed sandbox test on main
is one entry too. An advisory with no fixed version upstream is "blocked"; a
crate's advisory with a fix follows its isolated branch
``automation/update/security-<id>`` (testing, fixing, passed: waits for the
owner's merge, or blocked when the automatic fix gave up). Every entry that
becomes blocked or needs a person is said once in a comment that names the
owner. An advisory no longer reported by a source that answered is "passed".

    maintenance-ledger.py gather --repo OWNER/NAME --out status.json [--advisories FILE]
                                 [--candidate-sha SHA]
        GET calls of GitHub's API only (gh, GH_TOKEN): main's commit, the
        candidate's pull request and the runs of its commit (Tests, Arch Linux,
        Security, with their steps and the skipped tests), the last runs of
        main, the open reports of the automatic fix. --advisories writes the
        last RustSec result of main (security.yml) for tools/inventory.py.

    maintenance-ledger.py update --repo OWNER/NAME --inventory inventory.json
                                 [--candidate-inventory FILE] [--report report.json]
                                 [--status status.json] [--dry-run] [--out FILE]
        reads the ledger issue, applies today's facts, writes the issue back
        (--dry-run: only --out) and closes the automatic fix's reports whose
        failure is gone (a later run of the same branch passed every step the
        report named: issue #97, Licences, is closed by the next candidate that
        passes them).

No AI, no code of others runs here; the automatic fix may never change this
file (tools/check-autofix-patch.py).
"""

import argparse
import datetime as dt
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

SCHEMA = 1
LABEL = "maintenance-ledger"
TITLE = "Maintenance ledger"
BEGIN, END = "<!-- maintenance-ledger:begin -->", "<!-- maintenance-ledger:end -->"
# "retrying" (2026-11-22, the owner's decision: nothing is given up, nothing waits for a person): the
# update could not be finished today (the automatic fix used its attempts of the day, a check refused
# its change, the reviewers rejected it, it needs a file no AI may change); it stays open and is tried
# again every day. "needs-person" is left only for what the owner's own rules keep for the owner
# (YouTube's rules, uBlock Origin's own resources) and for entries written before.
STATES = ("detected", "candidate", "testing", "fixing", "passed", "blocked", "needs-person", "retry-later",
          "retrying")
OPEN_STATES = ("detected", "candidate", "testing", "fixing", "retry-later", "retrying")
RETRY_NOTE_DAYS = 3            # an entry retrying for this long: one informational note for the owner
BOT = "github-actions[bot]"
MAINTENANCE = "automation/daily-maintenance"
RETRY_DAYS = 1                 # retry-later: tried again the next day
MAJOR_RETRY_DAYS = 7           # a new major version cargo update cannot take: looked at again weekly
MAX_ATTEMPTS = 5               # then blocked, for a person
PRUNE_DAYS = 30                # finished entries (passed) leave the ledger after this
STALE_DAYS = 14                # an open entry no longer reported for this long leaves too
MAX_ENTRIES = 400
HISTORY = 8
MAX_BODY = 60000               # GitHub's limit is 65536 characters
CANDIDATE_KINDS = ("crate", "adblock-engine", "pypi-test", "pypi-ci", "integrated", "npm")
ARCH_KINDS = ("arch-package", "arch-optional", "arch-build")
PROPOSAL_KINDS = ("github-action", "ci-tool", "node", "ci-runtime")
# a program a workflow's own action installs (tools/inventory.py action_packages: OpenCode's): its version rests
# on checks of the program's own behaviour, so no tool and no AI moves it; its update mode says who does
PERSON_KINDS = ("npm-ci",)
# the AI work of the filter lists and of fixes that found no free provider: their
# retries and cap are tools/ai-work.py's (WP8, WP9), not step 4's
WORK_KINDS = ("filter-list", "ai-work")
# the automatic fix's reports this ledger may close (tools/autofix-plan.py's titles); a report
# about "Security" is read too (a security fix the automatic fix gave up on is blocked), never
# closed here (no run of it is compared)
REPORT_WORKFLOWS = ("Tests", "Security")
SECURITY_PREFIX = "automation/update/security-"
DRILL_PREFIX = "automation/update/drill-"          # tools/automat-drill.py: an exercise, never in the ledger
SECURITY_FIX_ATTEMPTS = 2      # tools/autofix-plan.py MAX_ATTEMPTS: then the fix is blocked
SANDBOX = {"id": "security:sandbox", "name": "Engine sandbox and isolation tests (security.yml)",
           "kind": "security-test", "installed": "", "update_mode": "the automatic fix on an isolated branch "
           "(automation/update/security-*), under the guard's security rules"}
FAILED_STEP = re.compile(r"^## Job `([^`]+)` \(failed step: ([^)]*)\)", re.M)


def _tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(text):
    try:
        return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None


def vkey(version):
    return tuple(int(n) for n in re.findall(r"\d+", str(version or "")))


def commit(version):
    """A commit hash (a component followed on a branch, 1.1.30): its digits say nothing about
    which is newer."""
    return re.fullmatch(r"[0-9a-f]{40}", str(version or "")) is not None


# --- the ledger itself (no network) -------------------------------------------------

def empty():
    return {"schema": SCHEMA, "updated": "", "main": "", "known": {}, "entries": {}}


def parse_body(body):
    """The ledger in an issue body, or None when there is none or it is not valid (never trusted
    blindly: unknown states and fields of the wrong type make it invalid)."""
    text = body or ""
    if BEGIN not in text or END not in text:
        return None
    block = text.split(BEGIN, 1)[1].split(END, 1)[0]
    m = re.search(r"```json\n(.*?)\n```", block, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return None
    if not isinstance(data.get("entries"), dict) or not isinstance(data.get("known"), dict):
        return None
    for key, e in data["entries"].items():
        if not isinstance(e, dict) or e.get("state") not in STATES or not isinstance(e.get("attempts", 0), int):
            return None
        if e.get("key") != key:
            return None
    return data


def set_state(entry, state, reason, when, run_url=None):
    """Move an entry; the history grows only when the state or the reason changes (idempotent)."""
    assert state in STATES, state
    if run_url:
        entry["last_run"] = run_url
    if entry.get("state") == state and entry.get("reason") == reason:
        return False
    # a failed update that goes into a candidate again is a new attempt
    if state in ("candidate", "testing") and entry.get("state") in ("fixing", "blocked", "retry-later",
                                                                     "needs-person", "retrying"):
        entry["attempts"] = entry.get("attempts", 0) + 1
    entry["state"], entry["reason"] = state, reason
    entry["changed"] = stamp(when)
    entry.setdefault("history", []).append([stamp(when), state, reason[:200]])
    entry["history"] = entry["history"][-HISTORY:]
    if state != "retry-later":
        entry["next_retry"] = ""
    return True


def new_entry(rec, to, when, reason, state="detected", from_=None):
    key = "%s@%s" % (rec["id"], to)
    e = {"key": key, "component": rec["id"], "name": rec["name"], "kind": rec["kind"],
         "from": from_ if from_ is not None else rec.get("installed", ""), "to": to, "state": "", "reason": "",
         "attempts": 1, "first_seen": stamp(when), "last_seen": stamp(when), "last_run": "", "next_retry": "",
         "update_mode": rec.get("update_mode", ""), "basis": "", "history": []}
    set_state(e, state, reason, when)
    return e


def _update_reason(rec):
    kind = rec["kind"]
    if kind in ARCH_KINDS:
        return "Arch changed since the last green arch.yml run on main: the daily check starts arch.yml on main"
    if kind == "github-action":
        return ("workflow file: its pin moves only by tools/ci-pins.py on automation/update/ci-<name> (no AI: an "
                "AI's change of a workflow is only a proposal a person reads), to a release of the same action; "
                "Dependabot's monthly pull request stays as a double check")
    if kind in PERSON_KINDS:
        return rec["update_mode"]
    if kind in PROPOSAL_KINDS:
        return ("workflow file: its pin moves only by tools/ci-pins.py on automation/update/ci-<name> (no AI: an "
                "AI's change is only a proposal a person reads)")
    if rec.get("result") == "builder refused":
        return ("I.K.E.'s builder refused the new version: an AI re-anchors its existing patches on "
                "automation/builder/<id> (tools/builder-anchor.py), again every day until the builder accepts it; "
                "the version in use stays until then")
    if rec.get("result") == "vulnerable":
        return "a RustSec advisory: a fix on an isolated branch, or blocked (Security, Rust advisories issue)"
    if str(rec.get("compatibility", "")).startswith("major update"):
        if rec.get("type") == "direct":
            return ("a new major version of a crate of ike-adblock: its own candidate raises the requirement "
                    "(automation/update/crate-major-<name>, pyo3 on automation/update/pyo3)")
        return "a new major version: cargo update cannot take it; it comes with the crate that uses it"
    return "newer version: its own candidate (automation/update/<id>, tools/update-candidates.py)"


def _first_state(rec):
    if rec.get("result") == "builder refused":
        return "retrying"
    if rec["kind"] in PROPOSAL_KINDS:
        return "detected"                    # its pin's own candidate (tools/ci-pins.py)
    if rec.get("result") == "vulnerable":
        return "blocked"
    if str(rec.get("compatibility", "")).startswith("major update") and rec.get("type") != "direct":
        return "retry-later"
    return "detected"


UPDATE_RESULTS = ("update available", "changed since last tested", "builder refused", "vulnerable")


def _candidate_verdict(status, kinds):
    """(state, reason, run url) of the candidate's tests for components of these kinds, or None
    when there is no candidate."""
    cand = (status or {}).get("candidate") or {}
    if not cand.get("sha"):
        return None
    tc = _tool("test-categories")
    runs = cand.get("runs") or {}
    required = tc.required_for(kinds)
    rows = tc.verify(required, tc.results_from_runs(runs), cand.get("skips"))
    url = ((runs.get("tests.yml") or {}).get("url") or cand.get("url") or "")
    failed = [r["category"] for r in rows if r["state"] == "failed"]
    waiting = [r["category"] for r in rows if r["state"] == "not verified"
               and r["detail"] in ("still running", "still queued")]
    unverified = [r for r in rows if r["state"] == "not verified" and r["category"] not in waiting]
    if not (runs.get("tests.yml") or {}).get("status"):
        return "candidate", "in the candidate (PR #%s); its tests have not run yet" % cand.get("pr", "?"), url
    if failed:
        if cand.get("autofix_issue"):
            return ("retrying", "the candidate's tests fail (%s) and the automatic fix could not fix them yet (%s): "
                    "it tries again every day" % (", ".join(failed), cand["autofix_issue"]), url)
        return ("fixing", "the candidate's tests fail (%s): the automatic fix works on it (%d fixes so far)"
                % (", ".join(failed), cand.get("autofix_commits", 0)), url)
    if waiting:
        return "testing", "the candidate's checks are running (%s)" % ", ".join(waiting), url
    merge = cand.get("merge") or {}
    if merge.get("sha") == cand["sha"] and merge.get("verdict") in ("person", "security", "retrying"):
        # tools/automerge.py's verdict on this very commit: an open security finding blocks it; anything
        # else is tried again (the automatic fix, a rebuild, its checks: the comment says which)
        return ("blocked" if merge["verdict"] == "security" else "retrying",
                "not merged yet: %s (PR #%s)" % (merge.get("why") or "?", cand.get("pr", "?")), url)
    if unverified:
        return ("retrying", "the candidate's checks passed, but not verified: %s; the daily check starts them again"
                % "; ".join("%s (%s)" % (r["category"], r["detail"]) for r in unverified), url)
    return "passed", "the candidate passed every required check: the verified merge takes it (PR #%s)" \
        % cand.get("pr", "?"), url


def _security_tool():
    return _tool("security-fix")


def _fix_attempts():
    """The automatic fix's cap on an isolated candidate (tools/ai-providers.py FIX_ATTEMPTS)."""
    try:
        return int(_tool("ai-providers").FIX_ATTEMPTS)
    except Exception:
        return 4


def security_verdict(info):
    """(state, reason, url) of a security fix's isolated branch from the runs of its last commit:
    {"branch", "pr", "url", "sha", "runs": {"tests.yml": run, "security.yml": run},
    "autofix_commits", "autofix_issue"}."""
    branch, pr = info.get("branch", "?"), info.get("pr", "?")
    runs = info.get("runs") or {}
    url = ((runs.get("security.yml") or {}).get("url") or (runs.get("tests.yml") or {}).get("url") or
           info.get("url") or "")
    done = [r for r in runs.values() if r]
    if len(done) < 2:
        return "testing", "the fix is on %s (PR #%s); its Tests and Security checks have not all run" % (
            branch, pr), url
    failed = sorted(name for name, r in runs.items() if r and r.get("status") == "completed"
                    and r.get("conclusion") not in ("success", "skipped"))
    if failed:
        if info.get("autofix_issue") or info.get("autofix_commits", 0) >= SECURITY_FIX_ATTEMPTS:
            return ("blocked", "the fix on %s fails (%s) and the automatic fix found no safe fix yet (%s): blocked "
                    "and the owner is told; it tries again every day under the security rules"
                    % (branch, ", ".join(failed), info.get("autofix_issue") or "today's attempts used"), url)
        return ("fixing", "the fix on %s fails (%s): the automatic fix works on it under the security rules "
                "(%d fixes so far)" % (branch, ", ".join(failed), info.get("autofix_commits", 0)), url)
    if any(r.get("status") != "completed" for r in done):
        return "testing", "the checks of %s are running (PR #%s)" % (branch, pr), url
    return "passed", "the fix on %s passed Tests and Security: the verified merge takes it (PR #%s)" % (
        branch, pr), url


def _advisory_plan(rec, adv, branches):
    """(state, reason, url) of one advisory of one component, before any run of its fix."""
    kind, fixed = rec["kind"], ", ".join(adv.get("fixed") or [])
    source = adv.get("source") or "?"
    if not fixed:
        return ("blocked", "%s: no fixed version upstream (%s): blocked and the owner is told; never ignored "
                "(an exception needs a reason a person writes)" % (adv["id"], source), "")
    if kind in ("crate", "adblock-engine", "vendored"):
        branch = _security_tool().branch_for(adv["id"])
        info = branches.get(branch)
        if info:
            return security_verdict(info)
        return ("detected", "%s: fixed in %s; the Security workflow prepares %s from main (cargo update, no AI)"
                % (adv["id"], fixed, branch), "")
    if kind in ARCH_KINDS:
        return ("detected", "%s: fixed in Arch %s: users get it with pacman -Syu; arch.yml on main verifies it"
                % (adv["id"], fixed), "")
    if kind in PERSON_KINDS:
        return ("blocked", "%s: fixed in %s: %s; the owner is told" % (adv["id"], fixed, rec["update_mode"]), "")
    if kind == "github-action":
        return ("detected", "%s: fixed in %s: the pin's own candidate moves it (tools/ci-pins.py, "
                "automation/update/ci-<name>, no AI; Dependabot proposes monthly too)" % (adv["id"], fixed), "")
    return ("detected", "%s: fixed in %s: the daily candidate takes the newer version (tools/check-components.py)"
            % (adv["id"], fixed), "")


def _source_host(adv):
    source = adv.get("source") or ""
    return ("api.osv.dev" if source == "OSV" else "security.archlinux.org" if source.startswith("Arch")
            else "cargo-deny")


def security_entries(ledger, inv, status, now):
    """The security findings into the ledger (WP6, WP7); returns the notices for the owner: one
    line for each entry that became blocked or needs a person."""
    entries, notices, seen = ledger["entries"], [], set()
    branches = (status or {}).get("security_branches") or {}
    checked = {h for h, s in (inv.get("vulnerability_sources") or {}).items() if s == "ok"}
    if (inv.get("advisories_state") or "unknown") in ("clean", "found"):
        checked.add("cargo-deny")

    def move(e, state, reason, url=""):
        if set_state(e, state, reason, now, url or None) and state in ("blocked", "needs-person", "retrying"):
            notices.append("**%s** %s → %s: %s" % (e["name"], e["from"], e["to"], reason))

    for rec in inv.get("components", []):
        for adv in rec.get("advisories") or []:
            key = "%s@%s" % (rec["id"], adv["id"])
            seen.add(key)
            state, reason, url = _advisory_plan(rec, adv, branches)
            e = entries.get(key)
            if e is None:
                e = entries[key] = new_entry(rec, adv["id"], now, "", "detected")
                e["history"], e["state"] = [], ""
                e["security"], e["source_host"] = True, _source_host(adv)
                e["url"] = adv.get("url", "")
            e["last_seen"] = stamp(now)
            move(e, state, reason, url)
    # a failed sandbox test on main (security.yml, job sandbox)
    sec = (status or {}).get("security_main") or {}
    sandbox = ((sec.get("jobs") or {}).get("sandbox") or {}).get("conclusion")
    sha = str(sec.get("head_sha") or "")[:10]          # the commit of main it failed on (the reason says it)
    if sandbox == "failure":
        key = "%s@%s" % (SANDBOX["id"], "failing on main")     # one entry while it fails
        seen.add(key)
        e = entries.get(key)
        if e is None:
            e = entries[key] = new_entry(SANDBOX, "failing on main", now, "", "detected", from_="main")
            e["history"], e["state"] = [], ""
            e["security"], e["source_host"] = True, "security.yml"
        e["last_seen"] = stamp(now)
        info = branches.get(SECURITY_PREFIX + "sandbox")
        if info:
            move(e, *security_verdict(info))
        else:
            move(e, "fixing", "the sandbox tests failed on main (commit %s, %s): the automatic fix works on "
                 "%ssandbox under the security rules; with no safe fix the owner is told"
                 % (sha or "?", sec.get("url", "?"), SECURITY_PREFIX), sec.get("url", ""))
    if sandbox == "success":
        checked.add("security.yml")
    # what a source that answered no longer reports is fixed
    for key, e in entries.items():
        if e.get("security") and key not in seen and e["state"] != "passed" and e.get("source_host") in checked:
            set_state(e, "passed", "no longer reported by %s: fixed" % e["source_host"], now)
    return notices


class _Day:
    """Today's facts as update() reads them, shared by its steps."""

    def __init__(self, ledger, inv, status, report, cand_inv, now, notices):
        self.ledger, self.status, self.report, self.now, self.notices = ledger, status or {}, report, now, notices
        self.entries, self.known = ledger["entries"], ledger["known"]
        self.records = {r["id"]: r for r in inv.get("components", [])}
        self.findings = {}
        for f in inv.get("findings", []):
            self.findings.setdefault(f["component"], []).append(f)
        self.main_sha = self.status.get("main_sha", "")
        self.cand_installed = {r["id"]: r.get("installed") for r in (cand_inv or {}).get("components", [])}
        self.seen = set()                       # the keys of the updates reported today (_updates)


def update(ledger, inv, status=None, report=None, cand_inv=None, now=None, notices=None, work=None):
    """Today's facts into the ledger (returns it). Pure: no network. work: the
    AI work of the day (tools/ai-work.py gather), or None."""
    now = now or utcnow()
    ledger = ledger if isinstance(ledger, dict) and ledger.get("schema") == SCHEMA else empty()
    day = _Day(ledger, inv, status, report, cand_inv, now, notices)
    _main_moved(day)
    _new_dependencies(day)
    _updates(day)
    _unreachable(day)
    _retries(day)
    _candidate_flow(day)
    _branch_flow(day)
    _arch_main(day)
    # 6b. security findings (WP6, WP7): one entry per advisory of a component, and the sandbox;
    # what became blocked or needs a person is said to the owner (main() comments, once)
    told = security_entries(ledger, inv, status, now)
    if notices is not None:
        notices.extend(told)
    _finished(day)
    _housekeeping(day)
    if work is not None:            # WP8, WP9: the filter lists' findings and the AI work
        _tool("ai-work").merge(ledger, work, now, set_state)

    ledger["known"] = {rid: rec.get("installed", "") for rid, rec in sorted(day.records.items())}
    ledger["main"] = day.main_sha or ledger.get("main", "")
    ledger["updated"] = stamp(now)
    return ledger


def _main_moved(day):
    """1. New dependencies (a component id never seen) and changes of what main uses."""
    entries, records, now = day.entries, day.records, day.now
    known, findings, first_run = day.known, day.findings, not day.known
    for rid, rec in records.items():
        inst = rec.get("installed", "")
        if rid not in known and not first_run:
            e = entries.get("%s@%s" % (rid, inst))
            if e is None:
                found = findings.get(rid)
                reason = ("new in the repository (%s): %s" % (", ".join(rec["origin"][:3]),
                                                             "; ".join(f["detail"] for f in found))
                          if found else "new in the repository (%s): waits for the tests of main"
                          % ", ".join(rec["origin"][:3]))
                e = new_entry(rec, inst, now, reason, "retrying" if found else "detected", from_="(new)")
                e["new_dependency"] = True
                entries[e["key"]] = e
        elif rid in known and known[rid] != inst:
            # main moved to another version: the matching update reached main, older ones are moot
            for key in [k for k, e in entries.items() if e["component"] == rid and not e.get("new_dependency")]:
                e = entries[key]
                if e["to"] == inst:
                    set_state(e, "passed", "in main since %s" % stamp(now)[:10], now)
                    e["via"] = "main"
                elif e["state"] != "passed" and not (commit(e["to"]) or commit(inst)) \
                        and vkey(e["to"]) and vkey(e["to"]) <= vkey(inst):
                    del entries[key]


def _new_dependencies(day):
    """A new dependency is passed once main's tests are green with it."""
    entries, records, now = day.entries, day.records, day.now
    status, findings = day.status, day.findings
    tests_main = (status or {}).get("main_tests") or {}
    for e in entries.values():
        if e.get("new_dependency") and e["state"] == "detected" and e["component"] in records:
            if tests_main.get("conclusion") == "success" and parse_time(tests_main.get("created_at")) and \
                    parse_time(tests_main["created_at"]) >= parse_time(e["first_seen"]):
                set_state(e, "passed", "the tests of main are green with it (%s)" % str(tests_main.get("sha"))[:10],
                          now, tests_main.get("url"))
        if e.get("new_dependency") and e["state"] in ("needs-person", "retrying") and e["component"] in records \
                and e["component"] not in findings:
            set_state(e, "detected", "the inventory's finding is gone: waits for the tests of main", now)


def _updates(day):
    """2. Updates: one entry per component and new version (day.seen: their keys)."""
    entries, records, now = day.entries, day.records, day.now
    seen = day.seen
    for rid, rec in records.items():
        if rec.get("result") not in UPDATE_RESULTS:
            continue
        if rec.get("result") == "vulnerable" and rec.get("advisories"):
            continue                    # each advisory is its own entry (security_entries), recorded once
        to = str(rec.get("available") or "")
        if not to or to.startswith(("unknown", "not checked")):
            continue
        key = "%s@%s" % (rid, to)
        seen.add(key)
        e = entries.get(key)
        if e is None:
            e = entries[key] = new_entry(rec, to, now, _update_reason(rec), _first_state(rec))
            if e["state"] == "retry-later":
                e["next_retry"] = stamp(now + dt.timedelta(days=MAJOR_RETRY_DAYS))
        e["last_seen"] = stamp(now)
        e["from"] = rec.get("installed", e["from"])
        # today's facts that decide by themselves
        if rec.get("result") == "builder refused":
            set_state(e, "retrying", _update_reason(rec), now)
        elif rec.get("result") == "vulnerable":
            set_state(e, "blocked", _update_reason(rec), now)


def _unreachable(day):
    """3. Source unreachable today (tools/check-components.py): those components wait for tomorrow."""
    entries, report, now = day.entries, day.report, day.now
    for comp in (report or {}).get("components", []):
        if not comp.get("error"):
            continue
        for e in entries.values():
            if e["state"] in OPEN_STATES and comp.get("name", "").startswith(e["name"]):
                set_state(e, "retry-later", "source unreachable today: %s" % comp["error"][:160], now)
                e["next_retry"] = stamp(now + dt.timedelta(days=RETRY_DAYS))


def _retries(day):
    """4. Retries that are due, and failures to try again because main changed."""
    entries, records, now = day.entries, day.records, day.now
    main_sha, seen = day.main_sha, day.seen
    for e in entries.values():
        if e.get("kind") in WORK_KINDS:
            continue
        due = parse_time(e.get("next_retry") or "")
        if e["state"] == "retry-later" and due and due <= now:
            # no cap any more (2026-11-22): tried again as many times as it takes
            e["attempts"] = e.get("attempts", 1) + 1
            set_state(e, "detected", "tried again (attempt %d)" % e["attempts"], now)
        elif e["state"] == "blocked" and main_sha and e.get("basis") and e["basis"] != main_sha \
                and e.get("attempts", 1) < MAX_ATTEMPTS and e["kind"] in CANDIDATE_KINDS and not e.get("security") \
                and e["key"] in seen and records.get(e["component"], {}).get("result") != "vulnerable":
            e["attempts"] = e.get("attempts", 1) + 1
            set_state(e, "detected", "main changed since it was blocked: tried again (attempt %d)" % e["attempts"],
                      now)


def _candidate_flow(day):
    """5. The candidate flow: the updates the candidate carries, and the result of its checks."""
    entries, status, cand_installed, now = day.entries, day.status, day.cand_installed, day.now
    # (an entry the candidate's checks decided is decided again by today's checks)
    by_kind = {}
    for e in entries.values():
        moving = e["state"] in ("detected", "candidate", "testing", "fixing", "retrying") or \
            e.get("via") == "candidate"
        if moving and e["kind"] in CANDIDATE_KINDS and not e.get("new_dependency") \
                and cand_installed.get(e["component"]) == e["to"]:
            by_kind.setdefault(e["kind"], []).append(e)
    if by_kind:
        verdict = _candidate_verdict(status, sorted(by_kind))
        if verdict:
            state, reason, url = verdict
            for group in by_kind.values():
                for e in group:
                    set_state(e, state, reason, now, url)
                    e["via"] = "candidate"


def _branch_flow(day):
    """5b. Each component's own candidate branch, decided by the checks of its last commit."""
    entries, records, now = day.entries, day.records, day.now
    status, notices = day.status, day.notices
    # 5b. the full chain (2026-11-22): one candidate per component, each on its own branch
    # (automation/update/<id>, automation/builder/<id>; tools/update-candidates.py), decided by the
    # checks of that branch's last commit; at the automatic fix's cap the branch is kept, the entry
    # needs a person and the owner is told once
    branches = (status or {}).get("update_branches") or {}
    if branches:
        uc = _tool("update-candidates")
        cap = _fix_attempts()
        for e in entries.values():
            if e.get("security") or e.get("kind") in WORK_KINDS or e.get("new_dependency") or e["state"] == "passed":
                continue
            cid = uc.candidate_for(records.get(e["component"]) or {"kind": e["kind"], "name": e["name"]})
            info = branches.get(uc.branch_for(cid)) or branches.get(uc.builder_branch(cid)) if cid else None
            if not info:
                continue
            verdict = _candidate_verdict({"candidate": info}, [e["kind"]])
            if not verdict:
                continue
            state, reason, url = verdict
            if state == "fixing" and info.get("autofix_commits", 0) >= cap:
                state, reason = "retrying", ("%d automatic fixes so far, each with a fresh context and another free "
                                             "provider first, did not make %s pass: it stays open and the automatic "
                                             "fix tries again every day (PR #%s)"
                                             % (info.get("autofix_commits", 0), info.get("branch"),
                                                info.get("pr", "?")))
            if set_state(e, state, reason.replace("the candidate", "the candidate %s" % info.get("branch"), 1),
                         now, url) and state == "blocked" and notices is not None:
                notices.append("**%s** %s → %s: %s" % (e["name"], e["from"], e["to"], e["reason"]))
            e["via"] = info.get("branch")


def _arch_main(day):
    """6. Arch: arch.yml on main after the change was seen."""
    entries, records, now = day.entries, day.records, day.now
    status = day.status
    arch = (status or {}).get("arch_main") or {}
    for e in entries.values():
        if e["kind"] not in ARCH_KINDS or e["state"] not in ("detected", "testing", "fixing"):
            continue
        rec = records.get(e["component"]) or {}
        if rec.get("installed") == e["to"]:
            set_state(e, "passed", "the last green arch.yml run on main tested it", now)
            continue
        started = parse_time(arch.get("created_at") or "")
        if not started or started < parse_time(e["first_seen"]) - dt.timedelta(hours=2):
            continue
        if arch.get("status") != "completed":
            set_state(e, "testing", "arch.yml runs on main with it", now, arch.get("url"))
        elif arch.get("conclusion") == "success":
            set_state(e, "passed", "arch.yml passed on main with it", now, arch.get("url"))
        elif arch.get("conclusion") == "failure":
            set_state(e, "fixing", "arch.yml failed on main: the automatic fix looks at it (an issue when it "
                      "cannot)", now, arch.get("url"))


def _finished(day):
    """6c. Updates of a component no longer in I.K.E., or superseded, are finished."""
    entries, records, now = day.entries, day.records, day.now
    seen = day.seen
    # 6c. the ledger as things really are (the audit of 2026-11-29, I): an update of a component that is no longer
    # part of I.K.E. (not in today's inventory, e.g. Dark Reader's engine since 1.1.30), and an older version of
    # a component whose newer version is the one reported today, are finished, with the reason, not left open
    # for STALE_DAYS (they leave after PRUNE_DAYS like any finished entry)
    if records:
        newest = {}
        for key in seen:
            e = entries.get(key)
            if e:
                newest.setdefault(e["component"], []).append(e)
        for e in entries.values():
            if e["state"] not in OPEN_STATES or e.get("security") or e.get("new_dependency") or \
                    e.get("kind") in WORK_KINDS or e["key"] in seen:
                continue
            if e["component"] not in records:
                set_state(e, "passed", "no longer part of I.K.E. (not in today's inventory): nothing to update", now)
                continue
            newer = [n for n in newest.get(e["component"], []) if n["to"] != e["to"] and
                     (commit(n["to"]) or commit(e["to"]) or (vkey(n["to"]) and vkey(e["to"]) and
                                                            vkey(n["to"]) > vkey(e["to"])))]
            if newer:
                set_state(e, "passed", "superseded by %s, the version reported today" % newer[0]["to"], now)


def _housekeeping(day):
    """7. What blocked is tied to main's commit of today; the retrying notes; old entries leave."""
    entries, now, main_sha, seen, notices = day.entries, day.now, day.main_sha, day.seen, day.notices
    for key in list(entries):
        e = entries[key]
        if e["state"] in ("blocked", "needs-person") and not e.get("basis"):
            e["basis"] = main_sha
        elif e["state"] not in ("blocked", "needs-person"):
            e["basis"] = ""
        # "retrying": since when and for how many days; after RETRY_NOTE_DAYS one informational note
        if e["state"] == "retrying" and e.get("kind") not in WORK_KINDS:
            since = parse_time(e.get("retrying_since") or "")
            if not since:
                e["retrying_since"], since = stamp(now), now
            e["retries"] = (now - since).days + 1
            if e["retries"] > RETRY_NOTE_DAYS and not e.get("told") and notices is not None and not e.get("security"):
                e["told"] = stamp(now)
                notices.append("(nota informativa, non serve fare niente) **%s** %s → %s: riprova da %d giorni: %s"
                               % (e["name"], e["from"], e["to"], e["retries"], e["reason"]))
        elif e["state"] != "retrying":
            e.pop("retrying_since", None)
            if e.get("kind") not in WORK_KINDS:
                e.pop("retries", None)
                e.pop("told", None)
        changed = parse_time(e.get("changed") or e["first_seen"]) or now
        last = parse_time(e.get("last_seen") or e["first_seen"]) or now
        if e["state"] == "passed" and now - changed > dt.timedelta(days=PRUNE_DAYS):
            del entries[key]
        elif e["state"] in OPEN_STATES and not e.get("new_dependency") and key not in seen \
                and now - last > dt.timedelta(days=STALE_DAYS):
            del entries[key]
    if len(entries) > MAX_ENTRIES:
        for key in sorted(entries, key=lambda k: entries[k].get("changed", ""))[:len(entries) - MAX_ENTRIES]:
            del entries[key]


# --- the issue body -----------------------------------------------------------------------

def _md(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ")


# fields an entry can do without in the issue (the artifact keeps them): the
# last resort of the size guard, before any open entry would be left out
SPARE_FIELDS = ("history", "basis", "update_mode", "next_retry", "last_run", "lists", "samples")


def _state_cell(e):
    """The state as the table shows it: "retrying (4)" with its tries, or days."""
    return "retrying (%d)" % e["retries"] if e["state"] == "retrying" and e.get("retries") else e["state"]


def render(ledger, inv=None, closed=()):
    """The issue body, at most MAX_BODY characters: first the history goes, then
    the oldest finished entries are folded into a count line, then the open
    entries lose their spare fields and the filter lists' rows of the table
    become one line. An open, blocked or needs-person entry is never left out."""
    text = _body(ledger, inv, closed)
    if len(text) <= MAX_BODY:
        return text
    slim = json.loads(json.dumps(ledger))
    for e in slim["entries"].values():
        e["history"] = e.get("history", [])[-2:]
    passed = sorted((k for k, e in slim["entries"].items() if e["state"] == "passed"),
                    key=lambda k: slim["entries"][k].get("changed", ""))
    text = _body(slim, inv, closed)
    while len(text) > MAX_BODY and passed:
        for key in passed[:max(1, len(passed) // 4)]:
            del slim["entries"][key]
            slim["folded"] = slim.get("folded", 0) + 1
        passed = passed[max(1, len(passed) // 4):]
        text = _body(slim, inv, closed)
    for n, field in enumerate(SPARE_FIELDS):     # then the spare fields, one kind after the other
        if len(text) <= MAX_BODY:
            break
        for e in slim["entries"].values():
            e.pop(field, None)
            e["reason"] = str(e.get("reason", ""))[:80]
        text = _body(slim, inv, closed, compact=n == len(SPARE_FIELDS) - 1)
    return text


def _body(ledger, inv=None, closed=(), compact=False):
    entries = sorted(ledger["entries"].values(), key=lambda e: (STATES.index(e["state"]), e["key"]))
    lists = [e for e in entries if compact and e.get("kind") == "filter-list" and e["state"] != "passed"]
    entries = [e for e in entries if e not in lists]
    open_ = [e for e in entries if e["state"] != "passed"]
    done = [e for e in entries if e["state"] == "passed"]
    people = sum(e["state"] in ("needs-person", "blocked") for e in entries)
    out = ["Registro della manutenzione, scritto ogni giorno dal controllo dei componenti%s." % (
        ": %d aggiornamenti aspettano una persona" % people if people else ""), "",
        "# %s" % TITLE, "",
        "Updated %s UTC by the daily check (`tools/maintenance-ledger.py`), main at `%s`. One entry per update of "
        "one component; the same update is never added twice. States: %s." % (
            ledger["updated"][:16].replace("T", " "), (ledger.get("main") or "?")[:10], ", ".join(STATES)), ""]
    head = "| Component | From → to | State | Reason | Attempts | Last run | Next retry |\n|---|---|---|---|---|---|---|"
    out += ["## Open (%d)" % len(open_), ""]
    if open_:
        out.append(head)
        out += ["| %s | %s → %s | **%s** | %s | %d | %s | %s |" % (
            _md(e["name"]), _md(e["from"]), _md(e["to"]), _state_cell(e), _md(e["reason"]),
            e.get("attempts", 1),
            "[run](%s)" % e["last_run"] if e.get("last_run") else "-", (e.get("next_retry") or "-")[:10])
            for e in open_]
    else:
        out.append("Nothing open.")
    if lists:
        out += ["", "Filter lists: %d open findings, in the machine-readable state below (%s)." % (
            len(lists), ", ".join("%s %d" % (s, sum(e["state"] == s for e in lists)) for s in STATES
                                  if any(e["state"] == s for e in lists)))]
    out += ["", "## Finished, last %d days (%d)" % (PRUNE_DAYS, len(done)), ""]
    if done:
        out.append(head)
        out += ["| %s | %s → %s | %s | %s | %d | %s | - |" % (
            _md(e["name"]), _md(e["from"]), _md(e["to"]), _state_cell(e), _md(e["reason"]),
            e.get("attempts", 1),
            "[run](%s)" % e["last_run"] if e.get("last_run") else "-") for e in done]
    else:
        out.append("None.")
    if ledger.get("folded"):
        out += ["", "%d older finished entries were folded here to keep this issue under GitHub's limit (the "
                "artifact maintenance-ledger of each daily run has them all)." % ledger["folded"]]
    if inv:
        out += ["", "## Inventory", "", "%d components (%s). Findings: %s." % (
            inv.get("total", 0), ", ".join("%s %d" % kv for kv in inv.get("counts", {}).items()),
            "; ".join("%s `%s`" % (f["finding"], f["component"]) for f in inv.get("findings", [])) or "none")]
    if closed:
        out += ["", "Reports closed today because their failure is gone: %s." % ", ".join("#%s" % n for n in closed)]
    data = json.dumps(ledger, indent=0, sort_keys=True)
    out += ["", "<details><summary>Machine-readable state (read back by the next daily check)</summary>", "",
            BEGIN, "```json", data, "```", END, "", "</details>", ""]
    return "\n".join(out)


# --- the automatic fix's reports whose failure is gone ---------------------------------------

def report_steps(texts):
    """{job: [failed steps]} named by the report job's "## Job `x` (failed step: a, b)" lines."""
    out = {}
    for text in texts:
        for m in FAILED_STEP.finditer(text or ""):
            steps = [s.strip() for s in m.group(2).split(",") if s.strip() and s.strip() != "?"]
            out.setdefault(m.group(1), [])
            out[m.group(1)] += [s for s in steps if s not in out[m.group(1)]]
    return out


def finished_reports(reports, runs):
    """[(issue number, comment)] for reports to close.

    reports: [{"number", "title", "workflow", "marks": [(sha, branch)], "steps": {job: [steps]},
    "reported_at"}]; runs: {branch: the newest finished run of that workflow, {"head_sha", "created_at",
    "url", "conclusion", "jobs": {job: {"steps": {step: result}}}}}. A report is closed when, on every
    branch its marks name, a run of a later commit, started after the latest report, passed every
    step the report named as failed (with none named: the whole run passed)."""
    out = []
    for rep in reports:
        marks = [(s, b) for s, b in rep.get("marks", []) if s and b]
        if not marks:
            continue
        shas = {s for s, _ in marks}
        ok, where = True, []
        for branch in sorted({b for _, b in marks}):
            run = (runs or {}).get(rep.get("workflow", "Tests"), {}).get(branch)
            if not run or any(run.get("head_sha", "").startswith(s) or s.startswith(run.get("head_sha", "x"))
                              for s in shas):
                ok = False
                break
            started, reported = parse_time(run.get("created_at") or ""), parse_time(rep.get("reported_at") or "")
            if not started or (reported and started <= reported):
                ok = False
                break
            steps = rep.get("steps") or {}
            if steps:
                for job, names in steps.items():
                    have = ((run.get("jobs") or {}).get(job) or {}).get("steps") or {}
                    if not names or any(have.get(n) != "success" for n in names):
                        ok = False
            elif run.get("conclusion") != "success":
                ok = False
            if not ok:
                break
            where.append("%s ([run](%s), commit `%s`)" % (branch, run.get("url", ""), run.get("head_sha", "")[:10]))
        if ok:
            named = "; ".join("%s: %s" % (j, ", ".join(s)) for j, s in (rep.get("steps") or {}).items()) \
                or "the whole run"
            out.append((rep["number"], "The failure this report is about is gone: a later run passed what had "
                        "failed (%s) on %s. Closed by the daily check (`tools/maintenance-ledger.py`); it "
                        "opens again by itself if the failure comes back." % (named, ", ".join(where))))
    return out


# --- GitHub (gh api) --------------------------------------------------------------------------

def gh_api(path, method="GET", data=None, raw=False, tries=3):
    cmd = ["gh", "api", "-X", method, path]
    payload = None
    if data is not None:
        cmd += ["--input", "-"]
        payload = json.dumps(data)
    for n in range(tries):
        out = subprocess.run(cmd, input=payload.encode() if payload else None, capture_output=True, check=False)
        if not out.returncode:
            break
        if n + 1 < tries:
            time.sleep(5 * (n + 1))
    if out.returncode:
        raise RuntimeError("gh api %s %s: %s" % (method, path, out.stderr.decode("utf-8", "replace").strip()[:300]))
    if raw:
        return out.stdout
    return json.loads(out.stdout) if out.stdout.strip() else {}


# Runs that never ran and say nothing about the commit (2026-11-22, #107): a pull request opened by
# the workflow's token gets a "pull_request" run of each workflow, created in the same second as the
# automation's own dispatched run, that waits for a person's approval and has no jobs
# ("action_required"). Taken as the newest run, it hid the real one and every category read "not
# run". A run still in progress (conclusion None) is kept: a newer real run in progress still wins.
NEVER_RAN = {"action_required"}


def run_info(repo, workflow, api, sha=None, branch=None, completed=False):
    """The newest run of a workflow for a commit or a branch that really ran (or runs now), with its
    jobs and steps, or None."""
    query = "per_page=10"
    if sha:
        query += "&head_sha=%s" % sha
    if branch:
        query += "&branch=%s" % branch
    if completed:
        query += "&status=completed"
    runs = api("repos/%s/actions/workflows/%s/runs?%s" % (repo, workflow, query)).get("workflow_runs", [])
    runs = [r for r in runs if (not sha or r.get("head_sha") == sha) and (not branch or r.get("head_branch") == branch)
            and r.get("conclusion") not in NEVER_RAN]
    if not runs:
        return None
    run = max(runs, key=lambda r: (r.get("created_at") or "", r.get("id") or 0))
    jobs = api("repos/%s/actions/runs/%s/jobs?per_page=100" % (repo, run["id"])).get("jobs", [])
    return {"id": run["id"], "url": run.get("html_url", ""), "status": run.get("status"),
            "conclusion": run.get("conclusion"), "head_sha": run.get("head_sha", ""),
            "created_at": run.get("created_at", ""),
            "jobs": {j["name"]: {"id": j.get("id"), "status": j.get("status"), "conclusion": j.get("conclusion"),
                                 "steps": {s["name"]: s.get("conclusion") or "" for s in j.get("steps", [])}}
                     for j in jobs}}


def run_skips(repo, run_id, api):
    """The skipped tests a Tests or Arch Linux run recorded (its artifact "test-results"), or None."""
    try:
        arts = api("repos/%s/actions/runs/%s/artifacts?name=test-results" % (repo, run_id)).get("artifacts", [])
        for art in arts:
            if art.get("expired"):
                continue
            data = api("repos/%s/actions/artifacts/%s/zip" % (repo, art["id"]), raw=True)
            skips = []
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for name in z.namelist():
                    if name.endswith(".json") and z.getinfo(name).file_size < 5_000_000:
                        info = json.loads(z.read(name).decode("utf-8"))
                        skips += info.get("skips", []) if isinstance(info, dict) else []
            return skips
    except Exception as e:
        print("::warning::the skipped tests could not be read: %s" % str(e)[:200].replace("::", ": "))
    return None


def commit_skips(repo, runs, api):
    """The skipped tests of a commit's finished Tests run and, when it has finished, its Arch Linux run
    (since 2026-12-06 the installed package's suite runs on Arch only): None while Tests has not finished or
    when either cannot be read, so its suites are "not verified", never passed with skips unseen."""
    tests, arch = (runs or {}).get("tests.yml"), (runs or {}).get("arch.yml")
    if not tests or tests.get("status") != "completed":
        return None
    out = run_skips(repo, tests["id"], api)
    if out is not None and arch and arch.get("status") == "completed":
        more = run_skips(repo, arch["id"], api)
        out = None if more is None else out + more
    return out


def open_reports(repo, api):
    """The automatic fix's open reports this ledger may close (see finished_reports)."""
    plan = _tool("autofix-plan")
    titles = {}
    for wf in REPORT_WORKFLOWS:
        titles[plan.ISSUE_TITLE % wf] = wf
        titles[plan.INFRA_TITLE % wf] = wf
    out = []
    for issue in api("repos/%s/issues?state=open&labels=autofix&per_page=100" % repo):
        if "pull_request" in issue or issue.get("title") not in titles or \
                (issue.get("user") or {}).get("login") != BOT:
            continue
        texts, marks, reported = [issue.get("body") or ""], [], issue.get("created_at") or ""
        sha, branch = plan.report_mark(issue.get("body"))
        marks.append((sha, branch))
        for c in api("repos/%s/issues/%s/comments?per_page=100" % (repo, issue["number"])):
            if (c.get("user") or {}).get("login") != BOT:
                continue                      # only the report job's own comments count
            sha, branch = plan.report_mark(c.get("body"))
            if sha:
                marks.append((sha, branch))
                texts.append(c.get("body") or "")
                reported = max(reported, c.get("created_at") or "")
        out.append({"number": issue["number"], "title": issue["title"], "workflow": titles[issue["title"]],
                    "marks": marks, "steps": report_steps(texts), "reported_at": reported})
    return out


def gather(repo, api=None, candidate_sha=None):
    """Everything the ledger and the candidate's report need from GitHub (GET only)."""
    api = api or gh_api
    owner = repo.split("/")[0]
    status = {"repo": repo, "gathered": stamp(utcnow()), "errors": []}

    def safe(key, fn):
        try:
            status[key] = fn()
        except Exception as e:          # GitHub did not answer: that part is "not checked"
            status[key] = None
            status["errors"].append("%s: %s" % (key, str(e)[:200]))

    safe("main_sha", lambda: api("repos/%s/commits/main" % repo).get("sha", ""))

    def candidate():
        prs = api("repos/%s/pulls?state=open&head=%s:%s" % (repo, owner, MAINTENANCE))
        sha = candidate_sha or (prs[0]["head"]["sha"] if prs else "")
        if not sha:
            return {}
        cand = {"sha": sha, "pr": prs[0]["number"] if prs else "", "url": prs[0].get("html_url", "") if prs else ""}
        cand["runs"] = {wf: run_info(repo, wf, api, sha=sha) for wf in ("tests.yml", "arch.yml", "security.yml")}
        cand["skips"] = commit_skips(repo, cand["runs"], api)
        try:
            cmp = api("repos/%s/compare/main...%s" % (repo, sha))
            cand["autofix_commits"] = sum(1 for c in cmp.get("commits", [])
                                          if (c.get("commit") or {}).get("message", "").startswith("autofix:"))
        except Exception:
            cand["autofix_commits"] = 0
        # tools/automerge.py's verdict, in its one comment on the pull request (2026-11-22)
        verdict = re.compile(r"<!-- automerge-verdict: ([0-9a-f]{40}) (person|security|retrying) -->")
        try:
            comments = api("repos/%s/issues/%s/comments?per_page=100" % (repo, cand["pr"])) if cand["pr"] else []
        except Exception:
            comments = []                     # not read: the checks' own verdict stands
        for c in comments:
            m = verdict.search(c.get("body") or "")
            if m and (c.get("user") or {}).get("login") == BOT:
                why = re.search(r"(?:da sola|entrata in `main`): (.*?)\.\n", c.get("body") or "")
                cand["merge"] = {"sha": m.group(1), "verdict": m.group(2), "why": why.group(1)[:300] if why else ""}
        return cand
    safe("candidate", candidate)
    safe("arch_main", lambda: run_info(repo, "arch.yml", api, branch="main"))
    safe("main_tests", lambda: run_info(repo, "tests.yml", api, branch="main", completed=True))
    safe("security_main", lambda: run_info(repo, "security.yml", api, branch="main", completed=True))
    safe("tests_runs", lambda: {"Tests": {b: run_info(repo, "tests.yml", api, branch=b, completed=True)
                                          for b in ("main", MAINTENANCE)}})
    safe("reports", lambda: open_reports(repo, api))
    # WP6: what cargo-deny found on main (its job's log), and the isolated branches of the security fixes
    safe("security_findings", lambda: security_findings(repo, api, status.get("security_main")))
    safe("security_branches", lambda: security_branches(repo, api))
    # the full chain: every candidate's own branch (automation/update/<id>, automation/builder/<id>)
    safe("update_branches", lambda: update_branches(repo, api))
    for rep in status.get("reports") or []:
        if rep.get("workflow") == "Security":
            for _, b in rep.get("marks") or []:
                info = (status.get("security_branches") or {}).get(b)
                if info is not None:
                    info["autofix_issue"] = "#%s" % rep["number"]
    cand = status.get("candidate") or {}
    plan_titles = []
    for rep in status.get("reports") or []:
        if any(b == MAINTENANCE and cand.get("sha", "").startswith(s) for s, b in rep["marks"] if s):
            plan_titles.append("#%s" % rep["number"])
    if cand:
        cand["autofix_issue"] = ", ".join(plan_titles)
    return status


def security_findings(repo, api, sec):
    """The findings of cargo-deny's last run on main (the failed job's log, read with
    tools/security-fix.py), or [] when it passed; None when the log cannot be read."""
    job = ((sec or {}).get("jobs") or {}).get("rust-advisories") or {}
    if job.get("conclusion") != "failure" or not job.get("id"):
        return []
    log = api("repos/%s/actions/jobs/%s/logs" % (repo, job["id"]), raw=True)
    text = log.decode("utf-8", "replace") if isinstance(log, bytes) else str(log)
    return _security_tool().parse(text)


def security_branches(repo, api):
    """{branch: its pull request, commit, the runs of Tests and Security there and the automatic
    fix's commits} for every open pull request of automation/update/security-*."""
    out, owner = {}, repo.split("/")[0]
    for pr in api("repos/%s/pulls?state=open&per_page=100" % repo):
        head = pr.get("head") or {}
        ref, sha = head.get("ref") or "", head.get("sha") or ""
        if not ref.startswith(SECURITY_PREFIX) or not sha or (head.get("repo") or {}).get("full_name") not in (
                None, repo) or (head.get("user") or {}).get("login") not in (None, owner):
            continue
        info = {"branch": ref, "pr": pr.get("number"), "url": pr.get("html_url", ""), "sha": sha,
                "runs": {wf: run_info(repo, wf, api, sha=sha) for wf in ("tests.yml", "security.yml")}}
        try:
            cmp = api("repos/%s/compare/main...%s" % (repo, sha))
            info["autofix_commits"] = sum(1 for c in cmp.get("commits", [])
                                          if (c.get("commit") or {}).get("message", "").startswith("autofix:"))
        except Exception:
            info["autofix_commits"] = 0
        out[ref] = info
    return out


def update_branches(repo, api):
    """{branch: what _candidate_verdict reads} for the open pull request of every candidate of the full
    chain (automation/update/<id> but the security fixes', automation/builder/<id>): its commit, the
    runs of Tests, Arch Linux and Security there, its skipped tests, the automatic fix's commits and
    tools/automerge.py's verdict (GET only)."""
    out = {}
    verdict = re.compile(r"<!-- automerge-verdict: ([0-9a-f]{40}) (person|security|retrying) -->")
    for pr in api("repos/%s/pulls?state=open&per_page=100" % repo):
        head = pr.get("head") or {}
        ref, sha = head.get("ref") or "", head.get("sha") or ""
        if not ref.startswith(("automation/update/", "automation/builder/")) or ref.startswith(SECURITY_PREFIX) \
                or not sha or (head.get("repo") or {}).get("full_name") not in (None, repo):
            continue
        if ref.startswith(DRILL_PREFIX):
            continue                 # an AUTOMAT drill (tools/automat-drill.py): no update, never an entry here
        info = {"branch": ref, "sha": sha, "pr": pr.get("number"), "url": pr.get("html_url", ""),
                "runs": {wf: run_info(repo, wf, api, sha=sha) for wf in ("tests.yml", "arch.yml", "security.yml")}}
        info["skips"] = commit_skips(repo, info["runs"], api)
        try:
            cmp = api("repos/%s/compare/main...%s" % (repo, sha))
            info["autofix_commits"] = sum(1 for c in cmp.get("commits", [])
                                          if (c.get("commit") or {}).get("message", "").startswith("autofix:"))
        except Exception:
            info["autofix_commits"] = 0
        try:
            comments = api("repos/%s/issues/%s/comments?per_page=100" % (repo, info["pr"]))
        except Exception:
            comments = []
        for c in comments:
            m = verdict.search(c.get("body") or "")
            if m and (c.get("user") or {}).get("login") == BOT:
                why = re.search(r"(?:da sola|entrata in `main`): (.*?)\.\n", c.get("body") or "")
                info["merge"] = {"sha": m.group(1), "verdict": m.group(2), "why": why.group(1)[:300] if why else ""}
        out[ref] = info
    return out


def advisories_of(status):
    """cargo-deny's last result on main (security.yml, job rust-advisories) for tools/inventory.py:
    since WP6 with each advisory it named (security_findings) and their crates."""
    sec = (status or {}).get("security_main") or {}
    job = (sec.get("jobs") or {}).get("rust-advisories")
    if not job:
        return {"state": "unknown", "url": sec.get("url", ""), "date": sec.get("created_at", "")}
    state = {"success": "clean", "failure": "found"}.get(job.get("conclusion"), "unknown")
    found = (status or {}).get("security_findings") or []
    return {"state": state, "url": sec.get("url", ""), "date": sec.get("created_at", ""),
            "crates": sorted({f["crate"] for f in found if f.get("crate")}), "advisories": found}


def read_ledger(repo, api):
    """(issue number or None, ledger or None): the bot's open issue labelled LABEL."""
    for issue in api("repos/%s/issues?state=open&labels=%s&per_page=20" % (repo, LABEL)):
        if "pull_request" in issue or (issue.get("user") or {}).get("login") != BOT:
            continue
        return issue["number"], parse_body(issue.get("body"))
    return None, None


def write_ledger(repo, number, body, api):
    if number:
        api("repos/%s/issues/%s" % (repo, number), method="PATCH", data={"body": body, "title": TITLE})
        return number
    try:
        api("repos/%s/labels" % repo, method="POST", data={"name": LABEL, "color": "5319e7",
                                                         "description": "The maintenance ledger (daily check)"})
    except RuntimeError:
        pass                                  # the label exists already
    return api("repos/%s/issues" % repo, method="POST", data={"title": TITLE, "body": body,
                                                            "labels": [LABEL]}).get("number")


def notice_text(notices, owner):
    """The comment that tells the owner (an edited body notifies nobody; a comment naming the
    owner is mailed): security findings that became blocked or need a person, each once."""
    lines = ["@%s: nota dal registro della manutenzione. Un avviso di sicurezza senza correzione sicura resta "
             "bloccato (chiedi a Claude); le righe che iniziano con \"nota informativa\" non chiedono niente: "
             "AUTOMAT (la manutenzione automatica) continua a riprovare da solo." % owner, "",
             "What became blocked, or has been retrying for days (the ledger above has the details; nothing was "
             "ignored, nothing is given up, and nothing merges while a security finding is open):", ""]
    return "\n".join(lines + ["- " + n for n in notices]) + "\n"


def close_reports(repo, closing, api):
    done = []
    for number, comment in closing:
        try:
            api("repos/%s/issues/%s/comments" % (repo, number), method="POST", data={"body": comment})
            api("repos/%s/issues/%s" % (repo, number), method="PATCH",
                data={"state": "closed", "state_reason": "completed"})
            done.append(number)
        except RuntimeError as e:
            print("::warning::report #%s not closed: %s" % (number, str(e)[:200].replace("::", ": ")))
    return done


# --- command line -----------------------------------------------------------------------------

def _read(path):
    if not path:
        return None
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gather")
    g.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    g.add_argument("--out", required=True)
    g.add_argument("--advisories")
    g.add_argument("--candidate-sha")
    u = sub.add_parser("update")
    u.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    u.add_argument("--inventory", required=True)
    u.add_argument("--candidate-inventory")
    u.add_argument("--report")
    u.add_argument("--status")
    u.add_argument("--dry-run", action="store_true")
    u.add_argument("--out", help="also write the issue body here")
    u.add_argument("--json", help="also write the ledger here")
    u.add_argument("--work", help="the AI work of the day (tools/ai-work.py gather)")
    args = ap.parse_args(argv)
    if args.cmd == "gather":
        status = gather(args.repo, candidate_sha=args.candidate_sha)
        Path(args.out).write_text(json.dumps(status, indent=1) + "\n", "utf-8")
        if args.advisories:
            Path(args.advisories).write_text(json.dumps(advisories_of(status), indent=1) + "\n", "utf-8")
        for e in status["errors"]:
            print("::warning::not read from GitHub: %s" % e.replace("::", ": "))
        return 0
    inv = _read(args.inventory)
    if not inv:
        print("::error::no inventory to read (%s)" % args.inventory)
        return 1
    status = _read(args.status) or {}
    number, ledger = (None, None) if args.dry_run else read_ledger(args.repo, gh_api)
    if number and ledger is None:
        print("::warning::the ledger in issue #%s could not be read: it starts again" % number)
    notices = []
    ledger = update(ledger, inv, status, _read(args.report), _read(args.candidate_inventory), notices=notices,
                    work=_read(args.work) if args.work else None)
    closing = finished_reports(status.get("reports") or [], status.get("tests_runs") or {})
    closed = [] if args.dry_run else close_reports(args.repo, closing, gh_api)
    body = render(ledger, inv, closed)
    if args.out:
        Path(args.out).write_text(body, "utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(ledger, indent=1) + "\n", "utf-8")
    if not args.dry_run:
        number = write_ledger(args.repo, number, body, gh_api)
        print("ledger: issue #%s" % number)
        if notices and number:
            owner = os.environ.get("GITHUB_REPOSITORY_OWNER") or args.repo.split("/")[0]
            try:
                gh_api("repos/%s/issues/%s/comments" % (args.repo, number), method="POST",
                       data={"body": notice_text(notices, owner)})
            except RuntimeError as e:
                print("::warning::the owner could not be told: %s" % str(e)[:200].replace("::", ": "))
    elif notices:
        print(notice_text(notices, "owner"))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(body.split("<details><summary>Machine-readable", 1)[0])
    counts = {}
    for e in ledger["entries"].values():
        counts[e["state"]] = counts.get(e["state"], 0) + 1
    print("entries: %s; reports closed: %s" % (counts or "none", closed or (closing and "dry run") or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
