"""The verified merge starts only for what it can merge (2026-12-06): a "workflow_run" of a branch
outside the automation (main, a person's pull request) starts no job of automerge.yml, so the
filter must never leave out a branch tools/automerge.py would merge. No network."""

import importlib.util
import re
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
    wf = (ROOT / ".github/workflows/automerge.yml").read_text("utf-8")
    job = wf.split("\njobs:\n", 1)[1].split("\n  merge:\n", 1)[1].split("    runs-on:", 1)[0]
    cond = re.sub(r"\s+", " ", job.split("if: >-", 1)[1]).strip()
    # a dispatch of AUTOMAT's clock stands in for the hourly pass, never a merge (JAMS.md 36)
    assert cond == ("(github.event_name == 'workflow_dispatch' && !inputs.schedule) || "
                    "(github.event.workflow_run.conclusion == 'success' "
                    "&& startsWith(github.event.workflow_run.head_branch, '%s'))" % PREFIX)


def test_every_branch_that_merges_by_itself_passes_the_filter():
    for ref in (am.FIX_MAIN, am.UPDATE_PREFIX + "adblock", am.UPDATE_PREFIX + "security-x"):
        assert am.verified_branch(ref) and ref.startswith(PREFIX), ref
    assert am.UPDATE_PREFIX.startswith(PREFIX) and am.BUILDER_PREFIX.startswith(PREFIX)
    for ref in ("main", "claude/x", "chatgpt/x", "ccr-1", "dependabot/github_actions/x", "automation"):
        assert not am.verified_branch(ref), ref
