#!/usr/bin/env python3
"""AUTOMAT's own clock (2026-12-19, JAMS.md 36): the scheduled work GitHub did not start is started by AUTOMAT.

After the account was reinstated GitHub started no scheduled run at all, not even after every schedule was turned
off and on again, while everything started by an event (a push, a finished run, a dispatch) went on. Every
time one of AUTOMAT's runs ends (automat-clock.yml), this prints the workflows whose last scheduled time passed
GRACE ago with no run of that work since: the workflow then starts each of them by dispatch, on main. GitHub's
own scheduled run goes first (it is often late), and a workflow turned off stays off.

The clock ticks at its own times too (JAMS.md 43): with nothing of AUTOMAT running no run ends, and a missed
time waited for GitHub alone. Those times are only ticks: the clock is never started by itself (OWN).

A workflow whose jobs tell a schedule from a dispatch declares the dispatch input "schedule": the clock passes the
time it stands in for (its cron line), and the run is named "<name> (clock)", so only such a run counts as that
work done; for any other workflow every run on main started by a schedule or a dispatch counts. A workflow whose
dispatch has an input with a default (a start by hand that is not its scheduled work, as the deleted drill's
"start") is started only when it declares "schedule" too. Read only (GET), and a workflow that cannot be read is
left out: a doubt never starts anything.

Usage: automat-clock.py --repo OWNER/NAME     (one line per workflow to start: "<file>\\t<cron or empty>")
"""
import argparse
import datetime as dt
import importlib.util
import re
import sys
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"
CRON = re.compile(r"""^\s*- cron:\s*["']([^"']+)["']""", re.M)
CLOCK_INPUT = re.compile(r"^      schedule:\s*$", re.M)       # an input of workflow_dispatch, six spaces in
CLOCK_MARK = " (clock)"
OWN = "automat-clock.yml"               # its times are ticks: a missed one is not work to start
# an input's default that says something: a dispatch with no input is then another run than the scheduled one
HAND_DEFAULT = re.compile(r"""^        default:[ \t]+(?!(?:""|''|false)[ \t]*(?:#.*)?$)\S""", re.M)
GRACE = dt.timedelta(minutes=30)        # GitHub's own scheduled run is often late: it goes first
LOOKBACK = dt.timedelta(days=8)         # far enough for the weekly ones
BOUNDS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))


def _reader():
    """tools/automerge.py, beside this file (main's own copy in the workflows): its read of GitHub (GET) is this
    tool's too, GitHub's passing server error read again (JAMS.md 66, 85)."""
    spec = importlib.util.spec_from_file_location("clock_automerge", Path(__file__).with_name("automerge.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.api


gh_api = _reader()


def _field(text, low, high):
    """The values one cron field allows: *, n, a-b, lists, and a step after any of them."""
    out = set()
    for part in text.split(","):
        span, _, step = part.partition("/")
        if span == "*":
            first, last = low, high
        elif "-" in span:
            first, last = (int(n) for n in span.split("-"))
        else:
            first = int(span)
            last = high if step else first
        out.update(range(first, last + 1, int(step or 1)))
    return out


def parse(cron):
    """(minutes, hours, days, months, weekdays with Sunday 0, whether days and weekdays are both restricted)."""
    fields = cron.split()
    minutes, hours, days, months, weekdays = (_field(f, *b) for f, b in zip(fields, BOUNDS))
    return minutes, hours, days, months, {d % 7 for d in weekdays}, fields[2] != "*" and fields[4] != "*"


def fires(parsed, t):
    """Whether the cron fires at minute t (both day fields restricted: either matches, as cron does)."""
    minutes, hours, days, months, weekdays, either = parsed
    day, weekday = t.day in days, t.isoweekday() % 7 in weekdays
    return t.minute in minutes and t.hour in hours and t.month in months and ((day or weekday) if either
                                                                               else (day and weekday))


def last_slot(crons, until):
    """(the newest time at or before until that one of the crons fires, that cron), or None within LOOKBACK."""
    parsed = [(c, parse(c)) for c in crons]
    t = until.replace(second=0, microsecond=0)
    while t > until - LOOKBACK:
        for cron, p in parsed:
            if fires(p, t):
                return t, cron
        t -= dt.timedelta(minutes=1)
    return None


def _when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def counts(run, marked):
    """A run on main that did the scheduled work: started by the schedule, or by a dispatch (by the clock only, for
    a workflow that tells them apart)."""
    if run.get("head_branch") != "main" or run.get("event") not in ("schedule", "workflow_dispatch"):
        return False
    return run["event"] == "schedule" or not marked or str(run.get("display_title") or "").endswith(CLOCK_MARK)


def startable(text):
    """Whether a dispatch can stand in for the workflow's scheduled run: it is scheduled, takes a dispatch, and a
    dispatch with no input is that same run, or the workflow takes the clock's own input and tells them apart."""
    head = text.split("\njobs:\n", 1)[0]
    return bool(CRON.search(head)) and "\n  workflow_dispatch:" in head and \
        bool(CLOCK_INPUT.search(head) or not HAND_DEFAULT.search(head))


def missed(name, text, now, api, repo):
    """(slot, file, cron to pass or "") when the workflow's last scheduled time went by with no run of that work
    since; None otherwise."""
    slot = last_slot(CRON.findall(text), now - GRACE)
    if not slot:
        return None
    marked = bool(CLOCK_INPUT.search(text))
    since = slot[0].strftime("%Y-%m-%dT%H:%M:%SZ")
    runs = api("repos/%s/actions/workflows/%s/runs?branch=main&per_page=100&created=>=%s" % (repo, name, since))
    if any(counts(r, marked) for r in (runs or {}).get("workflow_runs") or ()):
        return None
    return slot[0], name, slot[1] if marked else ""


def due(repo, now, root=WORKFLOWS, api=gh_api):
    """The scheduled workflows to start now, oldest missed time first, as (file, cron or "")."""
    try:
        listed = api("repos/%s/actions/workflows?per_page=100" % repo) or {}
    except RuntimeError as e:
        print("::warning::the workflows not read, nothing started: %s" % str(e)[:200], file=sys.stderr)
        return []
    active = {w.get("path") for w in listed.get("workflows") or () if w.get("state") == "active"}
    out = []
    for path in sorted(root.glob("*.yml")):
        text = path.read_text("utf-8")
        if path.name == OWN or not startable(text) or ".github/workflows/" + path.name not in active:
            continue
        try:
            found = missed(path.name, text, now, api, repo)
        except (RuntimeError, KeyError, ValueError) as e:
            print("::warning::%s not read, not started: %s" % (path.name, str(e)[:200]), file=sys.stderr)
            continue
        if found:
            out.append(found)
    return [(name, cron) for _, name, cron in sorted(out)]


def main(argv=None, api=gh_api, now=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True)
    a = ap.parse_args(argv)
    for name, cron in due(a.repo, now or dt.datetime.now(dt.timezone.utc), api=api):
        print("%s\t%s" % (name, cron))
    return 0


if __name__ == "__main__":
    sys.exit(main())
