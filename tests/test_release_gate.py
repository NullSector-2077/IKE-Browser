"""Ready to sign: one rule for the release notice and tools/publish.py (the audit of 2026-11-29, point A;
tools/release-gate.py)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("release_gate", ROOT / "tools" / "release-gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def run(conclusion, at, status="completed", rid=1, name="tests"):
    return {"name": name, "status": status, "conclusion": conclusion, "completed_at": at, "id": rid}


@pytest.mark.parametrize("runs, want", [
    ([run("success", "2026-11-29T10:00:00Z")], "ok"),
    # a re-run that passed overrides the failure before it
    ([run("failure", "2026-11-29T10:00:00Z"), run("success", "2026-11-29T11:00:00Z", rid=2)], "ok"),
    # a later failure overrides an earlier success (a re-run, or Arch's daily run on main)
    ([run("success", "2026-11-29T10:00:00Z"), run("failure", "2026-11-29T11:00:00Z", rid=2)], "failed"),
    ([run("success", "2026-11-29T10:00:00Z"), run(None, None, status="in_progress", rid=2)], "running"),
    ([run("cancelled", "2026-11-29T10:00:00Z")], "failed"),
    ([run("success", "2026-11-29T10:00:00Z", name="other")], "missing"),
    # no finishing times to order them: a failure among them is never outweighed (the audit of 2026-12-07)
    ([run("failure", None), run("success", None, rid=2)], "failed"),
    ([run("success", None), run("success", None, rid=2)], "ok"),
    ([], "missing"),
])
def test_the_last_finished_run_of_each_check_counts(runs, want):
    assert gate.state(runs, "tests") == want


def test_every_required_check_and_arch_linux_too():
    # the verified merge's own checks: what it would refuse is never signed (the audit of 2026-12-07: RustSec's
    # advisories held a merge but not the signature)
    spec = importlib.util.spec_from_file_location("automerge", ROOT / "tools" / "automerge.py")
    merge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merge)
    assert set(gate.REQUIRED) == set(merge.VERIFIED_CHECKS) and gate.REQUIRED[-1] == "Arch Linux"
    asked = []

    def api(path):
        asked.append(path)
        name = path.split("check_name=")[1].split("&")[0].replace("%20", " ")
        conclusion = "failure" if name == "Arch Linux" else "success"
        return {"check_runs": [run(conclusion, "2026-11-29T10:00:00Z", name=name)]}
    assert gate.verdict("o/r", "a" * 40, api) == [("tests", "ok"), ("sandbox", "ok"), ("rust-advisories", "ok"),
                                                  ("Arch Linux", "failed")]
    assert all("/commits/%s/check-runs?check_name=" % ("a" * 40) in p and "filter=all" in p for p in asked)
    assert gate.main(["--repo", "o/r", "--sha", "a" * 40], api=api) == 1


def test_the_notice_and_the_signature_use_the_same_rule():
    rr = (ROOT / ".github" / "workflows" / "release-ready.yml").read_text()
    assert 'python3 tools/release-gate.py --repo "$GH_REPO" --sha "$head"' in rr
    assert 'workflows: ["Tests", "Security", "Arch Linux"]' in rr
    pub = (ROOT / "tools" / "publish.py").read_text()
    assert "for name in _gate().REQUIRED:" in pub and '"Arch Linux": "i test su Arch Linux"' in pub
