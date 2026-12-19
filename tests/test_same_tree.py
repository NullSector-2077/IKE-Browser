"""A push to main of code that already passed takes that run (the owner's order of 2026-11-29: no second
whole round for the same files); anything else runs everything (tools/same-tree.py, tests.yml, arch.yml)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("same_tree", ROOT / "tools" / "same-tree.py")
same_tree = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same_tree)

R = "o/r"


def _api(merge_parents=("main0", "head1"), merge_tree="T", head_tree="T", runs=None, jobs=None):
    runs = [{"id": 7, "head_sha": "head1", "status": "completed", "conclusion": "success",
             "created_at": "2026-11-29T10:00:00Z", "updated_at": "2026-11-29T10:20:00Z"}] if runs is None else runs
    jobs = {7: [{"name": "tests", "conclusion": "success"}]} if jobs is None else jobs

    def api(path):
        if path == "repos/o/r/commits/m":
            return {"parents": [{"sha": s} for s in merge_parents], "commit": {"tree": {"sha": merge_tree}}}
        if path == "repos/o/r/commits/head1":
            return {"parents": [{"sha": "x"}], "commit": {"tree": {"sha": head_tree}}}
        if path.startswith(("repos/o/r/actions/workflows/tests.yml/runs?head_sha=head1&",
                            "repos/o/r/actions/workflows/arch.yml/runs?head_sha=head1&")):
            return {"workflow_runs": runs}
        if path.startswith("repos/o/r/actions/runs/"):
            return {"jobs": jobs.get(int(path.split("/")[5]), [])}
        raise AssertionError(path)
    return api


NOW = __import__("datetime").datetime(2026, 11, 29, 12, 0, tzinfo=__import__("datetime").timezone.utc)


def _take(api, before="main0", now=NOW):
    return same_tree.tested_run(R, "m", before, "tests.yml", "tests", api=api, now=now)


def test_a_merge_of_the_tested_head_takes_its_run():
    assert _take(_api()) == "7"


@pytest.mark.parametrize("api, before", [
    (_api(merge_tree="T2"), "main0"),                          # the files differ: main moved meanwhile
    (_api(), "other"),                                         # more than this one merge was pushed
    (_api(merge_parents=("main0",)), "main0"),                 # not a merge
    (_api(merge_parents=("main0", "head1", "x")), "main0"),    # an octopus
    (_api(), ""),                                              # no "before" (a new branch)
    (_api(runs=[]), "main0"),                                  # the head never passed
    (_api(runs=[{"id": 7, "head_sha": "head1", "status": "completed", "conclusion": "failure"}]), "main0"),
    (_api(jobs={7: [{"name": "tests", "conclusion": "skipped"}]}), "main0"),   # a draft round only
    (_api(jobs={7: [{"name": "tests", "conclusion": "failure"}]}), "main0"),
    (_api(runs=[{"id": 7, "head_sha": "other", "status": "completed", "conclusion": "success"}]), "main0"),
])
def test_anything_else_runs_everything(api, before):
    assert _take(api, before) == ""


@pytest.mark.parametrize("newest, taken", [
    ({"status": "completed", "conclusion": "success"}, "9"),
    # the audit of 2026-12-07: an older passed run was taken over a newer one that failed
    ({"status": "completed", "conclusion": "failure"}, ""),
    ({"status": "completed", "conclusion": "cancelled"}, ""),
    ({"status": "in_progress", "conclusion": None}, ""),             # still running: its result is not known
])
def test_only_the_newest_run_counts(newest, taken):
    runs = [{"id": 5, "head_sha": "head1", "status": "completed", "conclusion": "success",
             "created_at": "2026-11-29T09:00:00Z", "updated_at": "2026-11-29T09:20:00Z"},
            dict(newest, id=9, head_sha="head1", created_at="2026-11-29T11:00:00Z", updated_at="2026-11-29T11:20:00Z")]
    jobs = {5: [{"name": "tests", "conclusion": "success"}], 9: [{"name": "tests", "conclusion": "success"}]}
    assert _take(_api(runs=runs, jobs=jobs)) == taken


def test_an_error_of_the_api_runs_everything(monkeypatch, capsys):
    def broken(path):
        raise RuntimeError("HTTP 502")
    monkeypatch.setattr(same_tree, "gh_api", broken)
    monkeypatch.setattr(same_tree, "tested_run", lambda *a: same_tree.gh_api("x"))
    assert same_tree.main(["--repo", R, "--sha", "m", "--before", "b", "--workflow", "tests.yml",
                           "--gate", "tests"]) == 0
    assert capsys.readouterr().out.strip() == ""


def test_the_workflows_take_it_only_on_a_push_to_main():
    for name, gate, artifact in (("tests.yml", "tests", "test-results"), ("arch.yml", "Arch Linux", "arch-versions")):
        text = (ROOT / ".github" / "workflows" / name).read_text()
        adopt = text.split("\n  adopt:\n", 1)[1].split("\n\n  ", 1)[0]
        assert "if: github.event_name == 'push' && github.ref == 'refs/heads/main'" in adopt, name
        assert "tools/same-tree.py" in adopt and '--gate "%s"' % gate in adopt or "--gate %s" % gate in adopt, name
        # the results must come along, else everything runs
        assert "-n %s" % artifact in adopt and 'run=""' in adopt, name
        assert "actions: read" in adopt and "contents: write" not in adopt and "persist-credentials: false" in adopt


@pytest.mark.parametrize("layout", ["own-folder", "straight"])
def test_the_gate_reads_the_taken_results_wherever_the_download_put_them(tmp_path, layout):
    """main 530d098 (2026-11-29): a single matching artifact is downloaded straight into parts/, not into
    parts/tests-adopted/; the gate's step finds the results either way."""
    import subprocess
    import textwrap
    text = (ROOT / ".github" / "workflows" / "tests.yml").read_text()
    # the step's script, read as text (the test environment has no YAML parser)
    body = text.split("      - name: Taken from the run that tested these files\n", 1)[1].split("\n      - ", 1)[0]
    script = textwrap.dedent(body.split("        run: |\n", 1)[1])
    parts = tmp_path / "parts" / ("tests-adopted" if layout == "own-folder" else "")
    parts.mkdir(parents=True, exist_ok=True)
    (parts / "junit.xml").write_text("<testsuites/>")
    env = {"RUNNER_TEMP": str(tmp_path), "RUN": "7", "GITHUB_SERVER_URL": "https://x", "GITHUB_REPOSITORY": "o/r",
           "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"), "PATH": "/usr/bin:/bin"}
    done = subprocess.run(["bash", "-e", "-c", script], env=env, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (tmp_path / "test-results" / "junit.xml").read_text() == "<testsuites/>"


def test_results_older_than_two_days_run_everything_again():
    """The audit of 2026-11-29 (B): a pull request's round from days before was measured on machines and
    packages that may have moved since."""
    import datetime as dt
    assert _take(_api(), now=NOW + dt.timedelta(hours=46)) == "7"
    assert _take(_api(), now=NOW + dt.timedelta(hours=47)) == ""
    assert _take(_api(runs=[{"id": 7, "head_sha": "head1", "status": "completed", "conclusion": "success"}])) == ""


def test_a_run_of_automats_tests_only_is_no_whole_round():
    """2026-12-02: a pull request of AUTOMAT's own files ran only AUTOMAT's tests (#336); main took its run as a
    whole round and had no results of the browser's suite. Such a run is never taken: main runs everything."""
    scoped = [{"name": "tests", "conclusion": "success"}, {"name": "tests automat", "conclusion": "success"},
              {"name": "tests plan", "conclusion": "skipped"}]
    assert _take(_api(jobs={7: scoped})) == ""
    arch = [{"name": "Arch Linux", "conclusion": "success"}, {"name": "Arch Linux plan", "conclusion": "skipped"}]
    assert same_tree.tested_run(R, "m", "main0", "arch.yml", "Arch Linux", api=_api(jobs={7: arch}), now=NOW) == ""
    arch[1]["conclusion"] = "success"
    assert same_tree.tested_run(R, "m", "main0", "arch.yml", "Arch Linux", api=_api(jobs={7: arch}), now=NOW) == "7"
    whole = [{"name": "tests", "conclusion": "success"}, {"name": "tests automat", "conclusion": "skipped"},
             {"name": "tests plan", "conclusion": "success"}]
    assert _take(_api(jobs={7: whole})) == "7"
