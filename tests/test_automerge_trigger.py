"""The verified merge starts only for what it can merge (2026-12-06): a "workflow_run" of a branch
outside the automation (main, a person's pull request) starts no job of automerge.yml, so the
filter must never leave out a branch tools/automerge.py would merge. No network."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


am = load("automerge")
PREFIX = "automation/"


def test_the_merge_job_starts_for_a_dispatch_or_an_automation_branch_only():
    """Every run that is made is a pass (2026-12-21, JAMS.md 78): a "workflow_run" of a branch outside the
    automation makes no run at all (a run made and then skipped replaced the pass waiting in the one queue), and
    the job has no condition that skips it: a dispatch, AUTOMAT's clock's (JAMS.md 36), the hour and a push to
    main judge every pull request alike."""
    wf = (ROOT / ".github/workflows/automerge.yml").read_text("utf-8")
    trigger = wf.split("\n  workflow_run:\n", 1)[1].split("\n  workflow_dispatch:", 1)[0]
    assert trigger.endswith('    branches: ["%s**"]' % PREFIX) and "branches-ignore" not in trigger
    job = wf.split("\njobs:\n  merge:\n", 1)[1].split("    steps:", 1)[0]
    assert "if:" not in job
    assert "\nconcurrency:\n  group: automerge\n  cancel-in-progress: false\n" in wf


def test_every_branch_that_merges_by_itself_passes_the_filter():
    for ref in (am.FIX_MAIN, am.UPDATE_PREFIX + "adblock", am.UPDATE_PREFIX + "security-x"):
        assert am.verified_branch(ref) and ref.startswith(PREFIX), ref
    assert am.UPDATE_PREFIX.startswith(PREFIX) and am.BUILDER_PREFIX.startswith(PREFIX)
    for ref in ("main", "claude/x", "chatgpt/x", "ccr-1", "dependabot/github_actions/x", "automation"):
        assert not am.verified_branch(ref), ref
