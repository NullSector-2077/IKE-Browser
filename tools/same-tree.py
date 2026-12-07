#!/usr/bin/env python3
"""The run that already tested exactly this code, or nothing (the owner's order of 2026-11-29: no
second whole round on main for code that already passed it on its pull request).

A push to main that is one merge commit on top of the main before it (first parent = the push's
"before"), whose files are exactly those of the pull request's head (the same git tree: the pull
request held main when it was tested, so GitHub's test merge and this merge are the same files),
was already tested: when the newest run of the workflow on that head finished, passed its gate job and ended
within the last 48 hours, its id is printed, and the workflow on main takes its results instead of running
everything again. Only the newest run counts (the audit of 2026-12-07: an older passed run was taken over a newer
failed one).

Anything else prints nothing, and the workflow runs everything as before: a push of more than one
merge, a merge whose files differ from the head's (main moved, or the pull request did not hold
it), a head whose newest run did not pass or is still running, a gate that was skipped (a draft round only)
or failed, a run of
only AUTOMAT's tests (a pull request of AUTOMAT's own files: not the browser's whole suite), any error
of the API. Never an error itself: a doubt is a whole round, never a skipped one.

Usage: same-tree.py --repo OWNER/NAME --sha SHA --before SHA --workflow tests.yml --gate tests
"""
import argparse
import json
import subprocess
import sys


def gh_api(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "gh api failed")
    return json.loads(out.stdout or "null")


MAX_AGE_HOURS = 48


def recent(run, now=None):
    """The run ended within MAX_AGE_HOURS (the audit of 2026-11-29, B: older results were measured on machines
    and packages that may have changed since; then everything runs)."""
    import datetime as dt
    try:
        ended = dt.datetime.fromisoformat(str(run.get("updated_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return False
    now = now or dt.datetime.now(dt.timezone.utc)
    return dt.timedelta(0) <= now - ended <= dt.timedelta(hours=MAX_AGE_HOURS)


def tested_run(repo, sha, before, workflow, gate, api=gh_api, now=None):
    """The id of the run that tested these very files, or "" (see the module's text)."""
    commit = api("repos/%s/commits/%s" % (repo, sha)) or {}
    parents = [p.get("sha") for p in commit.get("parents") or []]
    if len(parents) != 2 or not before or parents[0] != before:
        return ""
    tree = ((commit.get("commit") or {}).get("tree") or {}).get("sha")
    head = api("repos/%s/commits/%s" % (repo, parents[1])) or {}
    if not tree or ((head.get("commit") or {}).get("tree") or {}).get("sha") != tree:
        return ""
    runs = [r for r in (api("repos/%s/actions/workflows/%s/runs?head_sha=%s&per_page=20"
                            % (repo, workflow, parents[1])) or {}).get("workflow_runs") or []
            if r.get("head_sha") == parents[1]]
    run = max(runs, key=lambda r: r.get("created_at") or "", default={})
    # GitHub's machines and Arch's packages may have moved since an older run (recent)
    if run.get("status") != "completed" or run.get("conclusion") != "success" or not recent(run, now):
        return ""
    jobs = (api("repos/%s/actions/runs/%s/jobs?filter=latest&per_page=100" % (repo, run.get("id")))
            or {}).get("jobs") or []
    if not any(j.get("name") == gate and j.get("conclusion") == "success" for j in jobs):
        return ""
    # a whole round only: a pull request of AUTOMAT's own files ran AUTOMAT's tests, not the browser's suite
    # (.github/actions/automat-scope; 2026-12-02: main took such a run and had no results of the suite)
    if any(j.get("name") in PARTIAL and j.get("conclusion") == "success" for j in jobs) or \
            any(j.get("name") in PLANS and j.get("conclusion") == "skipped" for j in jobs):
        return ""
    return str(run["id"])


# a job that ran only for a pull request of AUTOMAT's own files, and the plans skipped then: such a run is no whole
# round, and a push to main runs everything again
PARTIAL = ("tests automat",)
PLANS = ("tests plan", "Arch Linux plan")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--before", default="")
    ap.add_argument("--workflow", required=True)
    ap.add_argument("--gate", required=True)
    a = ap.parse_args(argv)
    try:
        run = tested_run(a.repo, a.sha, a.before, a.workflow, a.gate)
    except Exception as e:                   # a doubt is a whole round
        print("::notice::no earlier run taken (%s): everything runs" % str(e)[:200], file=sys.stderr)
        run = ""
    print(run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
