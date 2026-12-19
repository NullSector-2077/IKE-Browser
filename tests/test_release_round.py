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
        if path == "repos/o/r/releases/latest":
            return {"tag_name": "v%s" % versions.get("published", versions["main"])}
        if path.startswith("repos/o/r/actions/runs?head_sha="):
            return {"workflow_runs": runs.get(path.split("head_sha=")[1].split("&")[0], [])}
        raise AssertionError(path)
    return api


def _pr(n, ref, sha, draft=False, title=""):
    return {"number": n, "draft": draft, "head": {"ref": ref, "sha": sha}, "title": title}


RUNNING = [{"name": "Tests", "status": "in_progress"}]


def test_a_release_whose_tests_run_is_a_release_round():
    api = _api([_pr(7, "claude/x", "h7")], {"main": "1.1.34", "h7": "1.1.35"}, {"h7": RUNNING})
    assert rr.release_rounds("o/r", api) == [(7, "1.1.35")]


def test_not_a_release_round():
    versions = {"main": "1.1.34", "h1": "1.1.34", "h2": "1.1.35", "h3": "1.1.35", "h4": "1.1.35"}
    prs = [_pr(1, "claude/same-version", "h1"),           # no new version
           _pr(2, "claude/draft", "h2", draft=True),       # a draft: its quick round only
           _pr(3, "automation/update/x", "h3"),            # AUTOMAT's own
           _pr(4, "claude/done", "h4")]                    # its round finished
    runs = {"h1": RUNNING, "h2": RUNNING, "h3": RUNNING, "h4": [{"name": "Tests", "status": "completed"}]}
    assert rr.release_rounds("o/r", _api(prs, versions, runs)) == []


def test_wait_waits_until_the_round_ends_and_never_stops_automat():
    state = {"n": 0}
    base = _api([_pr(7, "claude/x", "h7")], {"main": "1.1.34", "h7": "1.1.35"}, {"h7": RUNNING})

    def api(path):
        if "actions/runs" in path and state["n"] >= 3:
            return {"workflow_runs": [{"name": "Tests", "status": "completed"}]}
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


def test_arch_linux_ending_last_is_still_the_release_round():
    """The audit of 2026-11-29 (C): Tests done, Arch Linux still running: AUTOMAT still waits; another
    workflow running on the head (a cleanup, a guard) is no release round."""
    versions = {"main": "1.1.35", "h7": "1.1.36"}
    arch = {"h7": [{"name": "Tests", "status": "completed"}, {"name": "Arch Linux", "status": "in_progress"}]}
    assert rr.release_rounds("o/r", _api([_pr(7, "claude/x", "h7")], versions, arch)) == [(7, "1.1.36")]
    other = {"h7": [{"name": "Tests", "status": "completed"}, {"name": "ChatGPT fix guard", "status": "queued"}]}
    assert rr.release_rounds("o/r", _api([_pr(7, "claude/x", "h7")], versions, other)) == []


def test_a_release_with_mains_own_version_not_published_yet_is_a_release_round():
    """2026-11-30: AUTOMAT raised main to 1.1.36 first; the release's pull request then carried main's version and
    AUTOMAT did not step aside. A version not published yet counts; one already published does not. 2026-12-19
    (JAMS.md 31): with 1.2.2 waiting for its signature every other pull request carries main's version too, and
    AUTOMAT waited 90 minutes on each; only the one whose title names that version is the release's."""
    prs = [_pr(282, "claude/perf", "h2", title="1.1.36: lighter"), _pr(283, "claude/ike", "h3", title="I.K.E. 1.1.36: x"),
           _pr(548, "claude/automat", "h4", title="AUTOMAT: lost checks run again"),
           _pr(549, "claude/downloads", "h5", title="Download content verification (1.1.36 too)"),
           _pr(550, "claude/older", "h6", title="1.1.35: an older title")]
    runs = {h: RUNNING for h in ("h2", "h3", "h4", "h5", "h6")}
    waiting = {"main": "1.1.36", "published": "1.1.35", **{h: "1.1.36" for h in runs}}
    assert rr.release_rounds("o/r", _api(prs, waiting, runs)) == [(282, "1.1.36"), (283, "1.1.36")]
    done = dict(waiting, published="1.1.36")
    assert rr.release_rounds("o/r", _api(prs, done, runs)) == []
