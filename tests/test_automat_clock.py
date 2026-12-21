"""AUTOMAT's own clock (tools/automat-clock.py, automat-clock.yml; JAMS.md 36): the scheduled work GitHub did not
start is started by AUTOMAT, and only that."""
import datetime as dt
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
spec = importlib.util.spec_from_file_location("automat_clock", ROOT / "tools" / "automat-clock.py")
clock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clock)

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 19, 7, 0, tzinfo=UTC)              # a Saturday


@pytest.mark.parametrize("cron, at, expected", [
    ("17 6 * * *", (2026, 12, 19, 6, 17), True),
    ("17 6 * * *", (2026, 12, 19, 6, 18), False),
    ("41 7 * * 1", (2026, 12, 21, 7, 41), True),               # a Monday
    ("41 7 * * 0,2-6", (2026, 12, 21, 7, 41), False),
    ("41 7 * * 0,2-6", (2026, 12, 20, 7, 41), True),           # a Sunday
    ("41 */3 * * *", (2026, 12, 19, 9, 41), True),
    ("41 */3 * * *", (2026, 12, 19, 10, 41), False),
    ("*/15 * * * *", (2026, 12, 19, 10, 45), True),
    ("23 4 * * 7", (2026, 12, 20, 4, 23), True),               # 7 is Sunday too
    ("0 0 1 * 1", (2026, 12, 21, 0, 0), True),                 # both day fields: either one, as cron does
])
def test_a_cron_fires_when_cron_would(cron, at, expected):
    assert clock.fires(clock.parse(cron), dt.datetime(*at, tzinfo=UTC)) is expected


def test_the_last_slot_is_the_newest_time_of_any_cron():
    crons = ["29 * * * *", "44 * * * *"]
    assert clock.last_slot(crons, NOW) == (dt.datetime(2026, 12, 19, 6, 44, tzinfo=UTC), "44 * * * *")
    assert clock.last_slot(["23 4 * * 3"], NOW)[0] == dt.datetime(2026, 12, 16, 4, 23, tzinfo=UTC)
    assert clock.last_slot(["0 0 30 2 *"], NOW) is None        # never within the look back


PLAIN = 'on:\n  schedule:\n    - cron: "17 6 * * *"\n  workflow_dispatch:\n'
MARKED = ('on:\n  schedule:\n    - cron: "23 * * * *"\n  workflow_dispatch:\n    inputs:\n      schedule:\n'
          '        required: false\n')


def _run(event, created, branch="main", title="x"):
    return {"event": event, "created_at": created, "head_branch": branch, "display_title": title}


def _due(tmp_path, files, runs, active=None, broken=()):
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    names = active if active is not None else list(files)

    def api(path):
        if path.endswith("/actions/workflows?per_page=100"):
            return {"workflows": [{"path": ".github/workflows/" + n, "state": "active"} for n in names]}
        name = re.search(r"/workflows/([^/]+)/runs", path).group(1)
        if name in broken:
            raise RuntimeError("HTTP 502")
        since = clock._when(re.search(r"created=>=(\S+)$", path).group(1))
        return {"workflow_runs": [r for r in runs.get(name, ()) if clock._when(r["created_at"]) >= since]}
    return clock.due("o/r", NOW, root=tmp_path, api=api)


@pytest.mark.parametrize("runs, expected", [
    ([], [("daily.yml", "")]),                                         # nothing since 06:17
    ([_run("workflow_dispatch", "2026-12-19T06:40:00Z")], []),         # started (by hand, by the clock)
    ([_run("schedule", "2026-12-19T06:31:00Z")], []),                  # GitHub's own, late
    ([_run("push", "2026-12-19T06:40:00Z")], [("daily.yml", "")]),     # another work
    ([_run("workflow_dispatch", "2026-12-19T06:40:00Z", branch="automation/x")], [("daily.yml", "")]),
    ([_run("schedule", "2026-12-18T06:17:00Z")], [("daily.yml", "")]),  # yesterday's
])
def test_a_plain_workflow_is_started_when_its_time_went_by_with_no_run(tmp_path, runs, expected):
    assert _due(tmp_path, {"daily.yml": PLAIN}, {"daily.yml": runs}) == expected


@pytest.mark.parametrize("runs, expected", [
    ([], [("hourly.yml", "23 * * * *")]),
    ([_run("workflow_dispatch", "2026-12-19T06:25:00Z", title="Merge green fixes")], [("hourly.yml", "23 * * * *")]),
    ([_run("workflow_dispatch", "2026-12-19T06:25:00Z", title="Merge green fixes (clock)")], []),
    ([_run("schedule", "2026-12-19T06:24:00Z")], []),
    # a waiting pass a newer run replaced in automerge.yml's one queue did nothing (2026-12-21)
    ([dict(_run("schedule", "2026-12-19T06:24:00Z"), conclusion="cancelled")], [("hourly.yml", "23 * * * *")]),
    ([dict(_run("workflow_dispatch", "2026-12-19T06:25:00Z", title="Merge green fixes (clock)"),
           conclusion="cancelled")], [("hourly.yml", "23 * * * *")]),
])
def test_a_workflow_that_tells_a_schedule_apart_counts_only_its_scheduled_work(tmp_path, runs, expected):
    """Only a run the clock named stands in for automerge.yml's hourly pass (its other dispatches only wake it),
    and the clock passes the time it stands in for; a cancelled run never counts."""
    assert _due(tmp_path, {"hourly.yml": MARKED}, {"hourly.yml": runs}) == expected


def test_what_is_off_early_or_unread_is_never_started(tmp_path):
    # the clock's own times are ticks (JAMS.md 43): a missed one is not work, and the clock never starts itself
    files = {"daily.yml": PLAIN, "hourly.yml": MARKED, "manual.yml": "on:\n  workflow_dispatch:\n",
             "nodispatch.yml": 'on:\n  schedule:\n    - cron: "17 6 * * *"\n', clock.OWN: PLAIN}
    assert _due(tmp_path, files, {}, active=["hourly.yml"]) == [("hourly.yml", "23 * * * *")]      # one turned off
    assert _due(tmp_path, files, {}, broken=["daily.yml"]) == [("hourly.yml", "23 * * * *")]
    late = dict(files, early='on:\n  schedule:\n    - cron: "45 6 * * *"\n  workflow_dispatch:\n')
    (tmp_path / "early.yml").write_text(late.pop("early"))
    assert "early.yml" not in [n for n, _ in _due(tmp_path, late, {})]          # 15 minutes ago: GitHub's turn
    # the oldest missed time first: the component check before the maintenance
    weekly = dict(files, **{"weekly.yml": 'on:\n  schedule:\n    - cron: "23 4 * * 3"\n  workflow_dispatch:\n'})
    assert [n for n, _ in _due(tmp_path, weekly, {})] == ["weekly.yml", "daily.yml", "hourly.yml"]

    def down(path):
        raise RuntimeError("HTTP 502")
    assert clock.due("o/r", NOW, root=tmp_path, api=down) == []


HAND = PLAIN + '    inputs:\n      action:\n        required: false\n        default: %s\n'


@pytest.mark.parametrize("default, clock_input, started", [
    ('"start"', False, False),            # the drill, 2026-12-19: its dispatch with no input started a drill
    ("start   # by hand", False, False),
    ('"start"', True, True),              # it takes the clock's input: its own jobs tell the tick from a start
    ('""', False, True), ("''  # none", False, True), ("false", False, True),      # a default that says nothing
])
def test_a_start_by_hand_that_is_another_run_is_never_taken_for_the_scheduled_one(tmp_path, default, clock_input,
                                                                                    started):
    """JAMS.md 38: with no input a dispatch takes each input's default, and the scheduled run has none; a workflow
    whose default says something is started only when it declares the clock's input too."""
    text = HAND % default + ("      schedule:\n        required: false\n" if clock_input else "")
    assert bool(_due(tmp_path, {"hand.yml": text}, {})) is started
    # the real ones: none is left out by this but for a reason
    for path in sorted(WORKFLOWS.glob("*.yml")):
        head = path.read_text().split("\njobs:\n", 1)[0]
        if clock.CRON.search(head) and "\n  workflow_dispatch:" in head:
            assert clock.startable(head), path.name


def _jobs(text):
    return dict(re.findall(r"^  ([\w-]+):\n(.*?)(?=^  [\w-]+:\n|\Z)", text.split("\njobs:\n", 1)[1], re.M | re.S))


def test_every_workflow_that_tells_a_schedule_apart_takes_the_clock():
    """A job only a schedule runs would never run by the clock's dispatch: such a workflow declares the input
    "schedule", reads it where it reads the schedule, and names the clock's run; or its scheduled job only starts
    the same workflow by dispatch (arch-testing.yml)."""
    seen = set()
    for path in sorted(WORKFLOWS.glob("*.yml")):
        text = path.read_text()
        if not clock.CRON.search(text) or "\n  workflow_dispatch:" not in text:
            continue
        reads = re.findall(r"github\.event_name == 'schedule'|github\.event\.schedule", text)
        if not reads and not clock.CLOCK_INPUT.search(text):
            continue
        seen.add(path.name)
        if clock.CLOCK_INPUT.search(text):
            assert text.count("inputs.schedule") > len(reads), path.name
            assert "(clock)" in re.search(r"^run-name: (.+)$", text, re.M).group(1), path.name
        else:
            for name, body in _jobs(text).items():
                if "github.event_name == 'schedule'" in body:
                    assert "gh workflow run %s --ref main" % path.name in body, (path.name, name)
    assert {"automerge.yml", "automat-fix.yml", "health.yml", "arch-testing.yml"} <= seen


def test_the_clock_ticks_after_automat_s_runs_and_at_its_own_times_and_starts_on_main():
    """JAMS.md 43: with nothing of AUTOMAT running no run ends, so the clock has times of its own, in every hour,
    at other minutes than the resume's, whose runs tick it too. JAMS.md 89: so does every scheduled workflow's run
    that GitHub's schedule started, the few of a bad day, and only those: "Release ready" ends after nearly every
    run. A skipped tick never takes the place of one waiting."""
    text = (WORKFLOWS / clock.OWN).read_text()
    listened = re.search(r"workflows: \[(.*?)\]", text, re.S).group(1)
    scheduled = {re.search(r"^name: (.+)$", p.read_text(), re.M).group(1) for p in WORKFLOWS.glob("*.yml")
                 if clock.CRON.search(p.read_text()) and p.name != clock.OWN}
    tick = text.split("\n  tick:\n")[1]
    always = set(re.findall(r'"([^"]+)"', re.search(r"fromJSON\('\[(.*?)\]'\)", tick, re.S).group(1)))
    assert always == {"Tests", "Security", "Arch Linux", "Automatic fix", "AUTOMAT fix"}
    assert always | scheduled == set(re.findall(r'"([^"]+)"', listened))
    assert "github.event.workflow_run.event == 'schedule'" in tick
    assert "concurrency:" in tick and "concurrency:" not in text.split("\njobs:\n")[0]
    own = [clock.parse(c) for c in clock.CRON.findall(text.split("\njobs:\n")[0])]
    minutes = set().union(*(p[0] for p in own))
    assert len(minutes) >= 4 and all(len(p[1]) == 24 for p in own)
    resume = clock.CRON.findall((WORKFLOWS / "automat-fix.yml").read_text())
    assert not minutes & set().union(*(clock.parse(c)[0] for c in resume))
    assert "actions: write" in text and "contents: write" not in text
    assert 'gh workflow run "$file" --ref main -f schedule="$cron"' in text
    assert "tools/automat-clock.py" in text


def test_the_real_workflows_are_read():
    """Every scheduled workflow that can be dispatched is known; those that tell a schedule apart get its time."""
    every = {p.name for p in WORKFLOWS.glob("*.yml") if clock.CRON.search(p.read_text())
             and "\n  workflow_dispatch:" in p.read_text()} - {clock.OWN}

    def api(path):
        if path.endswith("?per_page=100"):
            return {"workflows": [{"path": ".github/workflows/" + n, "state": "active"} for n in every]}
        return {"workflow_runs": []}
    found = dict(clock.due("o/r", NOW, api=api))
    assert set(found) == every and {"daily-maintenance.yml", "automerge.yml", "automat-fix.yml"} <= every
    assert found["daily-maintenance.yml"] == "" and found["automerge.yml"] == "23 * * * *"
    assert found["health.yml"] == "41 7 * * 0,2-6"                  # Saturday's: the providers only
