#!/usr/bin/env python3
"""Ready to sign: one rule for the release notice (release-ready.yml) and for tools/publish.py (the audit of
2026-11-29, point A: the notice and the signature read the same checks, Arch Linux included).

A commit is ready when each REQUIRED check on exactly that commit has finished and its LAST finished run
passed: a run still going is "running"; a later failed run (a re-run, the daily check's Arch run on main)
overrides an earlier success, and a later success overrides an earlier failure (a re-run that passed). With
no finishing times to order them (an old answer of the API), every run must have passed: a doubt is no pass (the
audit of 2026-12-07).

REQUIRED are the verified merge's own checks (tools/automerge.py VERIFIED_CHECKS), RustSec's advisories included
since 2026-12-07: a commit the merge would refuse is never signed.

Usage: release-gate.py --repo OWNER/NAME --sha SHA   (prints ok, or the first check that is not, and why)
"""
import argparse
import json
import subprocess
import sys
from urllib.parse import quote

REQUIRED = ("tests", "sandbox", "rust-advisories", "Arch Linux")


def check_runs_path(repo, sha, name):
    """The API path of every run of the check `name` on a commit (a commit of main carries 100+ checks)."""
    return "repos/%s/commits/%s/check-runs?check_name=%s&filter=all&per_page=100" % (repo, sha, quote(name))


def state(check_runs, name):
    """'ok', 'running', 'failed' or 'missing' for the check `name`."""
    runs = [r for r in check_runs if r.get("name") == name]
    if not runs:
        return "missing"
    if any(r.get("status") != "completed" for r in runs):
        return "running"
    if all(r.get("completed_at") for r in runs):
        last = max(runs, key=lambda r: (r["completed_at"], r.get("id") or 0))
        return "ok" if last.get("conclusion") == "success" else "failed"
    return "ok" if all(r.get("conclusion") == "success" for r in runs) else "failed"


def verdict(repo, sha, api):
    """[(name, state)] of every required check, in order."""
    out = []
    for name in REQUIRED:
        data = api(check_runs_path(repo, sha, name)) or {}
        out.append((name, state(data.get("check_runs") or [], name)))
    return out


def gh_api(path):
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or "gh api failed")
    return json.loads(done.stdout or "null")


def main(argv=None, api=gh_api):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", required=True)
    a = ap.parse_args(argv)
    for name, st in verdict(a.repo, a.sha, api):
        if st != "ok":
            print("%s %s" % (name, st))
            return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
