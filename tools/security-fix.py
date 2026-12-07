#!/usr/bin/env python3
"""Security findings of the automatic maintenance (WP6 of the maintenance plan). No AI here.

A RustSec advisory that cargo-deny reports in security.yml, or a failed sandbox
and isolation test, becomes a ledger entry and an AutoFix plan whose target is
an isolated branch ``automation/update/security-<id>`` made from main
(tools/autofix-plan.py). For an advisory the first step is deterministic: this
tool runs ``cargo update`` for the crate, to the first version the advisory
says is fixed; when cargo cannot take it, a direct crate's requirement in
Cargo.toml is raised to the fixed release line, as a crate-major candidate's is.
cargo-deny then says whether the advisory is gone. When it is not, the branch
goes to the AI fix (AUTOMAT's simple chain, kind security; the owner,
2026-12-07: an update found is integrated, the AIs step in when it fails), as
when the new crate breaks the build: an AI adapts only I.K.E.'s wrapper, under
AUTOMAT's rules (tools/automat-rules.py and the danger checks of tools/fix-guard.py).
Only an advisory with no fixed version upstream is **blocked** with its reason
and the owner is told: it is never silenced. An exception goes only in
ike-adblock/deny.toml, written by a person with its reason (check-ignores).

    security-fix.py parse LOG [--json OUT]
        cargo-deny's output (the human format of `check advisories`, also inside
        a GitHub job log) as findings: id, kind, crate, version, title,
        solution, the first fixed version ("" when there is none).
    security-fix.py apply --findings FILE --manifest ike-adblock/Cargo.toml --out FILE
        cargo update for each finding that has a fixed version (its requirement
        raised when only a newer release line is fixed); what was updated, the
        requirements raised, what goes to the AI fix and what is blocked.
    security-fix.py handover --result FILE [--after LOG] [--branch B] [--run URL]
        the failure description the AI fix gets when the update did not clear an advisory.
    security-fix.py verify LOG --ids ID[,ID...]
        exit 1 while cargo-deny's new output still names one of the ids.
    security-fix.py report --out FILE [--findings FILE] [--result FILE] [--branch B]
                           [--run URL] [--autofix WORKFLOW] [--summary FILE] [--guard FILE] [--commits FILE]
        the pull request's body, in the candidate report's format (WP13).
    security-fix.py check-ignores [ike-adblock/deny.toml]
        exit 1 when an exception of [advisories] ignore has no reason.

Never changes ike-adblock/deny.toml, the sandbox or any test. The automatic fix
may never change this file (tools/automerge.py FORBIDDEN_FILES, tools/automat-rules.py OWN_NEVER).
"""

import argparse
import functools
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

SECURITY_PREFIX = "automation/update/security-"
ADVISORY_URL = "https://rustsec.org/advisories/%s"
STAMP = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ?")
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
HEAD = re.compile(r"^(error|warning)\[([\w-]+)\]:\s*(.*)$")
# "2 │ smallvec 1.6.0 registry+https://github.com/rust-lang/crates.io-index"
CRATE = re.compile(r"(?:│|\|)\s*([A-Za-z0-9_-]+) (\d[\w.+-]*) (?:registry|git|path)\+")
CRATE_TREE = re.compile(r"^\s*├\s*([A-Za-z0-9_-]+) v(\d[\w.+-]*)\s*$")
ID = re.compile(r"\bID:\s*(RUSTSEC-\d{4}-\d{4})")
SOLUTION = re.compile(r"\bSolution:\s*(.+?)\s*$")
NO_FIX = re.compile(r"no safe upgrade", re.I)
VERSION = re.compile(r"\d+")
# what an exception's reason must at least be: a sentence a person wrote
MIN_REASON = 20
PLACEHOLDER = re.compile(r"^\s*(todo|tbd|fixme|x+|none|n/?a|ignore|ignored|\.+|-+)\s*$", re.I)


def clean(text):
    return [STAMP.sub("", ANSI.sub("", ln.lstrip("﻿"))).rstrip() for ln in (text or "").splitlines()]


def vkey(version):
    return tuple(int(n) for n in VERSION.findall(str(version or "")))


def compatible(old, new):
    """Cargo's semver compatibility: the same major (0.x: the same minor; 0.0.x: the same patch)."""
    a, b = vkey(old), vkey(new)
    if not a or not b:
        return False
    if a[0]:
        return a[0] == b[0]
    if len(a) > 1 and a[1]:
        return len(b) > 1 and b[0] == 0 and a[1] == b[1]
    return a[:3] == b[:3]


def fixed_version(solution, installed):
    """The first version the advisory says is fixed, for the crate at `installed`, or "".

    "Upgrade to >=0.6.14, <1.0.0 OR >=1.6.1 (try `cargo update -p smallvec`)" for 1.6.0 gives
    1.6.1: among the ranges whose lower bound is above the version in use, a semver-compatible
    one first (cargo update can take it), else the lowest. "No safe upgrade is available!": ""."""
    text = re.sub(r"\(try .*?\)", "", solution or "")
    if not text.strip() or NO_FIX.search(text):
        return ""
    lows = []
    for alt in re.split(r"\s+OR\s+", text.replace("Upgrade to", "")):
        m = re.search(r">=\s*(\d[\w.+-]*)", alt)
        if m and vkey(m.group(1)) > vkey(installed):
            lows.append(m.group(1))
    if not lows:
        return ""
    same = [v for v in lows if compatible(installed, v)]
    return min(same or lows, key=vkey)


def parse(text):
    """cargo-deny's findings in its human output (or a job log holding it), each once."""
    found, cur = [], None
    for line in clean(text):
        head = HEAD.match(line.strip())
        if head:
            cur = {"id": "", "kind": head.group(2), "level": head.group(1), "title": head.group(3).strip(),
                   "crate": "", "version": "", "solution": "", "fix": "", "url": ""}
            found.append(cur)
            continue
        if cur is None:
            continue
        m = CRATE.search(line)
        if m and not cur["crate"]:
            cur["crate"], cur["version"] = m.group(1), m.group(2)
        m = ID.search(line)
        if m and not cur["id"]:
            cur["id"] = m.group(1)
        m = SOLUTION.search(line)
        if m and not cur["solution"]:
            cur["solution"] = m.group(1)
        m = CRATE_TREE.match(line)
        if m and not cur["crate"]:
            cur["crate"], cur["version"] = m.group(1), m.group(2)
    out, seen = [], set()
    for f in found:
        if not f["crate"] and not f["id"]:
            continue                           # a summary line ("advisories FAILED"), not a finding
        if f["kind"] == "yanked":
            f["id"] = f["id"] or "yanked-%s-%s" % (f["crate"], f["version"])
            # a yanked crate: the newest compatible version (cargo update) is the fix
            f["fix"] = "newest compatible"
        else:
            f["fix"] = fixed_version(f["solution"], f["version"])
        if not f["id"]:
            f["id"] = "%s-%s-%s" % (f["kind"], f["crate"], f["version"])
        if f["id"].startswith("RUSTSEC-"):
            f["url"] = ADVISORY_URL % f["id"]
        key = (f["id"], f["crate"], f["version"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def slug(text):
    """A branch-safe, lowercase form of an id: RUSTSEC-2021-0003 -> rustsec-2021-0003."""
    s = re.sub(r"[^a-z0-9.-]+", "-", str(text).lower()).strip("-.")
    return re.sub(r"-{2,}", "-", s)[:60] or "finding"


def branch_for(finding_id):
    return SECURITY_PREFIX + slug(finding_id)


@functools.cache
def _tool(name):
    """Another tool of tools/, loaded once by its file name."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- the deterministic update (cargo, no AI) -------------------------------------------------------

_LOCK = re.compile(r'^\[\[package\]\]\nname = "([^"]+)"\nversion = "([^"]+)"', re.M)


def lock_versions(text):
    out = {}
    for name, version in _LOCK.findall((text or "").replace("\r\n", "\n")):
        out.setdefault(name, []).append(version)
    return out


def _cargo(args, run):
    done = run(["cargo", *args], capture_output=True, text=True, check=False)
    return done.returncode, (done.stderr or "") + (done.stdout or "")


def apply(findings, manifest, run=subprocess.run):
    """cargo update for each finding with a fixed version. {"updates", "raised", "unresolved", "blocked"}: an
    update names the crate and from -> to; raised: {crate: requirement} written in Cargo.toml when only a newer
    release line is fixed (raise_requirement); unresolved: a fixed version exists but neither could take it, and
    the AI fix takes the branch (the owner, 2026-12-07: an update found is integrated, never left to a person);
    blocked: no fixed version upstream, the one finding that waits."""
    lock = Path(manifest).with_name("Cargo.lock")
    result = {"updates": [], "raised": {}, "unresolved": [], "blocked": []}
    for f in findings:
        if not f.get("fix"):
            result["blocked"].append(dict(f, reason="no fixed version upstream (%s): blocked, never ignored; an "
                                          "exception needs a reason a person writes in ike-adblock/deny.toml"
                                          % (f.get("solution") or "the advisory gives no solution")))
        elif not f.get("crate") or not f.get("version"):
            result["unresolved"].append(dict(f, reason="the advisory names no crate of Cargo.lock"))
        else:
            _apply_one(f, manifest, lock, run, result)
    return result


def _apply_one(f, manifest, lock, run, result):
    """One finding with a fixed version: cargo update, then its requirement raised when cargo cannot take it."""
    crate, version, fix = f["crate"], f["version"], f["fix"]
    before = _locked(lock)
    code, log = _cargo_update(manifest, crate, version, fix, run)
    target = _newest_new(before, _locked(lock), crate)
    if code or not _is_fixed(target, fix):
        requirement = raise_requirement(manifest, crate, fix)
        if requirement:
            result["raised"][crate] = requirement
            target = _newest_new(before, _locked(lock), crate)
    if _is_fixed(target, fix):
        result["updates"].append({"id": f["id"], "crate": crate, "from": version, "to": target,
                                  "title": f.get("title", ""), "url": f.get("url", "")})
        return
    lines = log.strip().splitlines()
    said = next((ln for ln in lines if ln.lstrip().startswith("error")), lines[-1] if lines else "")
    raised = " (its requirement raised to %s)" % result["raised"][crate] if crate in result["raised"] else ""
    result["unresolved"].append(dict(f, reason="cargo could not take %s %s to %s%s: %s" % (
        crate, version, fix, raised, said.strip()[:200] or "no newer version")))


def _locked(lock):
    return lock_versions(lock.read_text("utf-8")) if lock.is_file() else {}


def _cargo_update(manifest, crate, version, fix, run):
    """cargo update of the crate to its first fixed version, or to the newest compatible one when that is gone
    (yanked) or the finding asks for it."""
    args = ["update", "--manifest-path", str(manifest), "-p", "%s@%s" % (crate, version)]
    if fix == "newest compatible":
        return _cargo(args, run)
    code, log = _cargo(args + ["--precise", fix], run)
    return _cargo(args, run) if code else (code, log)


def _newest_new(before, after, crate):
    new = sorted(set(after.get(crate, [])) - set(before.get(crate, [])), key=vkey)
    return new[-1] if new else ""


def _is_fixed(target, fix):
    return bool(target) and (fix == "newest compatible" or vkey(target) >= vkey(fix))


def raise_requirement(manifest, crate, fix):
    """A direct crate of the engine fixed only in a newer release line: its requirement in Cargo.toml raised to that
    line, then cargo update, as a crate-major candidate does (tools/check-components.py apply_requirement). The new
    requirement, or "" with Cargo.toml as it was when the crate is no direct one (adblock brings it), is pinned
    exactly, is on that line already or cargo refuses."""
    comps = _tool("check-components")
    root = Path(manifest).resolve().parent.parent
    current = comps.direct_requirements(root).get(crate, "")
    if not current or current.startswith("="):
        return ""
    requirement = comps.pyo3_requirement(current, fix)
    if requirement == current:
        return ""
    text = Path(manifest).read_text("utf-8")
    try:
        comps.apply_requirement(root, crate, requirement)
    except (subprocess.CalledProcessError, ValueError):
        Path(manifest).write_text(text, "utf-8")
        return ""
    return requirement


def verify(text, ids):
    """The ids cargo-deny still reports in its new output."""
    still = {f["id"] for f in parse(text)}
    return sorted(i for i in ids if i in still)


def handover(result, after="", branch="", run_url=""):
    """The failure description the AI fix gets (automat-fix.yml, its artifact autofix-failure) when the update did
    not clear an advisory: what cargo could not take and why, the requirements raised, cargo-deny's output after
    the update and the security rules every security fix keeps (tools/autofix-plan.py SECURITY_NOTE)."""
    out = ["# Failure to fix", "", "- Workflow: Security (rust-advisories)", "- Branch: %s" % (branch or "?"),
           "- Run: %s" % (run_url or "?"), "", "## The deterministic update did not clear the advisory", "",
           "cargo update ran on this branch (no AI). Adapt I.K.E.'s wrapper of the engine so that the fixed version "
           "builds and the advisory is gone, or change nothing and say why: the Cargo files and "
           "`ike-adblock/deny.toml` are never an AI's.", ""]
    out += ["- %s: %s" % (u.get("id"), u.get("reason")) for u in result.get("unresolved") or ()]
    out += ["- the requirement of %s in `ike-adblock/Cargo.toml` raised to %s" % kv
            for kv in sorted((result.get("raised") or {}).items())]
    if after.strip():
        out += ["", "cargo-deny after the update:", "", "```text", "\n".join(clean(after)[-80:]).replace("```", "'''"),
                "```"]
    return "\n".join(out) + "\n" + _tool("autofix-plan").SECURITY_NOTE


# --- exceptions: only a person's, each with its reason ----------------------------------------------

def check_ignores(text):
    """Problems of [advisories] ignore in deny.toml: an entry without a reason (a bare id, an
    empty or placeholder reason) is refused; a person writes the reason (docs/THIRD-PARTY.md)."""
    import tomllib
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        return ["deny.toml cannot be read: %s" % e]
    problems = []
    for entry in (data.get("advisories") or {}).get("ignore") or []:
        if not isinstance(entry, dict):
            problems.append("%s: an exception without a reason (write { id = \"...\", reason = \"...\" })" % entry)
            continue
        what = entry.get("id") or entry.get("crate") or "?"
        reason = str(entry.get("reason") or "")
        if len(reason.strip()) < MIN_REASON or PLACEHOLDER.match(reason):
            problems.append("%s: its reason is missing or too short (a person writes why it does not apply)" % what)
    return problems


# --- the pull request's body (the candidate report's format, WP13) -------------------------------------

def report(findings=(), result=None, branch="", run_url="", autofix_of="", summary="", guard="", commits=""):
    """The body of a security fix's pull request: the finding, then the sections of the
    candidate's report (what changes, AutoFix, problems, tests: not verified until they run,
    security checks, licences, limits). autofix_of: the workflow whose failure the automatic
    fix answered on this branch (an AI's fix), "" for the deterministic update."""
    result = result or {}
    updates = result.get("updates") or []
    comps = [{"name": "Rust crates of the AdBlock engine (security)", "current": "%s %s" % (u["crate"], u["from"]),
              "latest": "%s %s" % (u["crate"], u["to"]), "update": True,
              "note": "%s: %s" % (u["id"], u.get("title") or "RustSec advisory")} for u in updates]
    out = ["## Security finding", ""]
    if autofix_of:
        out.append("- **%s** failed on this isolated branch%s. The automatic fix (an AI) worked here under "
                   "AUTOMAT's rules (`tools/automat-rules.py`, the danger checks of `tools/fix-guard.py`): it may "
                   "not touch the tests, `ike-adblock/deny.toml` or a workflow, nor add anything that reaches out. "
                   "Read its change before merging." % (
                       autofix_of, " (%s)" % run_url if run_url else ""))
    for f in findings:
        out.append("- **%s**: %s %s: %s%s" % (f.get("id"), f.get("crate") or "?", f.get("version") or "?",
                                              f.get("title") or f.get("kind", ""),
                                              " ([advisory](%s))" % f["url"] if f.get("url") else ""))
    for u in updates:
        out.append("- Fixed by `cargo update` alone (no AI), on this branch made from `main`: %s %s -> %s."
                   % (u["crate"], u["from"], u["to"]))
    for crate, requirement in sorted((result.get("raised") or {}).items()):
        out.append("- The requirement of %s in `ike-adblock/Cargo.toml` raised to %s: only that release line is "
                   "fixed." % (crate, requirement))
    for title, key in (("Handed to the AI fix", "unresolved"), ("Blocked", "blocked")):
        for b in result.get(key) or []:
            out.append("- **%s**: %s %s %s: %s" % (title, b.get("id"), b.get("crate") or "", b.get("version") or "",
                                                   b.get("reason")))
    out += ["- Branch `%s`. The verified merge (`tools/automerge.py`) merges it by itself when it is fully verified; "
            "the owner's signature comes before any user gets it." % (branch or "?"),
            "- An exception to an advisory is never written by the automation: only a person, in "
            "`ike-adblock/deny.toml`, with its reason.", ""]
    if summary.strip():
        out += ["### Summary of the agent", "", summary.strip(), ""]
    if guard.strip():
        out += ["### Automatic checks", "", guard.strip(), ""]
    body = _tool("maintenance-report").compose({"components": comps}, "", None, commits, "", None, "", pushed=True)
    return "\n".join(out) + "\n" + body


# --- command line -----------------------------------------------------------------------------------

def _read(path, as_json=True):
    if not path:
        return None if as_json else ""
    try:
        text = Path(path).read_text("utf-8", "replace")
    except OSError:
        return None if as_json else ""
    if not as_json:
        return text
    try:
        return json.loads(text)
    except ValueError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse")
    p.add_argument("log")
    p.add_argument("--json")
    a = sub.add_parser("apply")
    a.add_argument("--findings", required=True)
    a.add_argument("--manifest", required=True)
    a.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("log")
    v.add_argument("--ids", required=True)
    h = sub.add_parser("handover")
    h.add_argument("--result", required=True)
    h.add_argument("--after")
    h.add_argument("--branch", default="")
    h.add_argument("--run", default="")
    r = sub.add_parser("report")
    r.add_argument("--out", required=True)
    r.add_argument("--findings")
    r.add_argument("--result")
    r.add_argument("--branch", default="")
    r.add_argument("--run", default="")
    r.add_argument("--autofix", default="", help="the workflow whose failure an AI fixed on this branch")
    r.add_argument("--commits", help="the branch's commits, one per line (git log --oneline)")
    r.add_argument("--summary")
    r.add_argument("--guard")
    c = sub.add_parser("check-ignores")
    c.add_argument("deny", nargs="?", default="ike-adblock/deny.toml")
    args = ap.parse_args(argv)
    if args.cmd == "parse":
        found = parse(_read(args.log, False))
        if args.json:
            Path(args.json).write_text(json.dumps(found, indent=1) + "\n", "utf-8")
        for f in found:
            print("%s %s %s: fix %s" % (f["id"], f["crate"], f["version"], f["fix"] or "none upstream"))
        return 0
    if args.cmd == "apply":
        result = apply(_read(args.findings) or [], args.manifest)
        Path(args.out).write_text(json.dumps(result, indent=1) + "\n", "utf-8")
        for u in result["updates"]:
            print("updated: %s %s -> %s (%s)" % (u["crate"], u["from"], u["to"], u["id"]))
        for crate, requirement in result["raised"].items():
            print("requirement raised: %s %s" % (crate, requirement))
        for key in ("unresolved", "blocked"):
            for b in result[key]:
                print("%s: %s %s: %s" % (key, b.get("id"), b.get("crate"), b.get("reason")))
        return 0
    if args.cmd == "handover":
        print(handover(_read(args.result) or {}, _read(args.after, False), args.branch, args.run))
        return 0
    if args.cmd == "verify":
        still = verify(_read(args.log, False), [i for i in args.ids.split(",") if i])
        if still:
            print("still reported by cargo-deny: %s" % ", ".join(still))
            return 1
        print("cargo-deny no longer reports: %s" % args.ids)
        return 0
    if args.cmd == "report":
        body = report(_read(args.findings) or [], _read(args.result) or {}, args.branch, args.run, args.autofix,
                      _read(args.summary, False), _read(args.guard, False), _read(args.commits, False))
        Path(args.out).write_text(body, "utf-8")
        return 0
    problems = check_ignores(_read(args.deny, False))
    for p in problems:
        print("::error::%s: %s" % (args.deny, p.replace("::", ": ")))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
