"""AUTOMAT steps aside while a release is tested (the owner's rule of 2026-11-29; tools/release-round.py,
the step "A release round first" of tests.yml and arch.yml)."""
import base64
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("release_round", ROOT / "tools" / "release-round.py")
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)


def _api(prs, versions, runs):
    def api(path):
        if path.startswith("repos/o/r/contents/ike/__init__.py?ref="):
            v = versions[path.rsplit("=", 1)[1]]
            return {"content": base64.b64encode(('__version__ = "%s"\n' % v).encode()).decode()}
        if path.startswith("repos/o/r/pulls?"):
            return prs
        if path.startswith("repos/o/r/actions/workflows/tests.yml/runs?head_sha="):
            return {"workflow_runs": runs.get(path.split("head_sha=")[1].split("&")[0], [])}
        raise AssertionError(path)
    return api


def _pr(n, ref, sha, draft=False):
    return {"number": n, "draft": draft, "head": {"ref": ref, "sha": sha}}


RUNNING = [{"status": "in_progress"}]


def test_a_release_whose_tests_run_is_a_release_round():
    api = _api([_pr(7, "claude/x", "h7")], {"main": "1.1.34", "h7": "1.1.35"}, {"h7": RUNNING})
    assert rr.release_rounds("o/r", api) == [(7, "1.1.35")]


def test_not_a_release_round():
    versions = {"main": "1.1.34", "h1": "1.1.34", "h2": "1.1.35", "h3": "1.1.35", "h4": "1.1.35"}
    prs = [_pr(1, "claude/same-version", "h1"),           # no new version
           _pr(2, "claude/draft", "h2", draft=True),       # a draft: its quick round only
           _pr(3, "automation/update/x", "h3"),            # AUTOMAT's own
           _pr(4, "claude/done", "h4")]                    # its round finished
    runs = {"h1": RUNNING, "h2": RUNNING, "h3": RUNNING, "h4": [{"status": "completed"}]}
    assert rr.release_rounds("o/r", _api(prs, versions, runs)) == []


def test_wait_waits_until_the_round_ends_and_never_stops_automat():
    state = {"n": 0}
    base = _api([_pr(7, "claude/x", "h7")], {"main": "1.1.34", "h7": "1.1.35"}, {"h7": RUNNING})

    def api(path):
        if "actions/workflows" in path and state["n"] >= 3:
            return {"workflow_runs": [{"status": "completed"}]}
        return base(path)
    slept = []

    def sleep(s):
        slept.append(s)
        state["n"] += 1
    assert rr.main(["wait", "--repo", "o/r", "--minutes", "90"], api=api, sleep=sleep) == 0
    assert slept == [60, 60, 60]
    # at most --minutes, then AUTOMAT goes on; an error of the API never stops it either
    slept.clear()
    assert rr.main(["wait", "--repo", "o/r", "--minutes", "2"], api=base, sleep=slept.append) == 0
    assert slept == [60, 60]

    def broken(path):
        raise RuntimeError("HTTP 502")
    assert rr.main(["wait", "--repo", "o/r"], api=broken, sleep=slept.append) == 0


def test_the_workflows_wait_on_automats_branches_only_with_mains_own_tool():
    for name, job in (("tests.yml", "adopt"), ("arch.yml", "adopt")):   # the root job of each chain
        text = (ROOT / ".github" / "workflows" / name).read_text()
        body = text.split("\n  %s:\n" % job, 1)[1].split("\n\n  ", 1)[0]
        assert "python3 main-code/tools/release-round.py wait" in body and "ref: main" in body, name
        assert body.count("if: startsWith(github.head_ref || github.ref_name, 'automation/')") == 2, name
        assert "pull-requests: read" in body and "contents: write" not in body, name
        assert "timeout-minutes: 100" in body, name
