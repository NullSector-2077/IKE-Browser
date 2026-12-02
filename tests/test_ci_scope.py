"""AUTOMAT's own changes run AUTOMAT's tests, everything else runs everything (the owner, 2026-12-01).

"A small change to AUTOMAT's memory or its handling of the AIs starts every test of the browser on Ubuntu and Arch."
tools/test-select.py --scope (read from main, never from the pull request) decides: a pull request whose files are
all AUTOMAT's own runs AUTOMAT's tests and those that name what changed; the browser, its package, its tests'
machinery, its release, the automation's and ChatGPT's own branches, anything in doubt, and every push to main run
everything (the release and the verified merge read main's full runs)."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
spec = importlib.util.spec_from_file_location("scope_select", ROOT / "tools" / "test-select.py")
sel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sel)

TESTS = {"tests/test_automat_bench.py": "automat-bench", "tests/test_automation.py": "workflows",
         "tests/test_startup.py": "ike.app", "tests/test_x.py": "from ike import window", "tests/test_q.py": "ai-quota"}


def test_only_automats_own_files_run_only_automats_tests():
    got = sel.automat_scope(["tools/ai-quota.py", "tests/test_automat_bench.py", "docs/MAINTENANCE.md"], TESTS)
    assert got == {"tests/test_automat_bench.py", "tests/test_automation.py", "tests/test_q.py"}
    for browser in ("ike/window.py", "ike/resources/fingerprint.js", "PKGBUILD", "tests/conftest.py",
                    "tests/automat_raised/sitecustomize.py", "tools/test-select.py", "tools/shard-tests.py",
                    "tools/release-gate.py", "tools/publish.py", "tools/make-release.py", ".github/workflows/tests.yml",
                    ".github/workflows/arch.yml", ".github/actions/automat-scope/action.yml", "README.md",
                    "CHANGELOG.md", "tests/test_startup.py", "components.json"):
        assert sel.automat_scope(["tools/ai-quota.py", browser], TESTS) is None, browser


def test_in_doubt_and_on_the_automations_own_branches_everything_runs():
    assert sel.automat_scope([], TESTS) is None
    assert sel.automat_scope(["tools/ai-quota.py"], TESTS, "automation/update/x") is None   # an AI's own branch
    assert sel.automat_scope(["tools/ai-quota.py"], TESTS, "chatgpt/fix") is None
    assert sel.automat_scope(["tools/ai-quota.py"], TESTS, "automat/simple-chain")


def test_the_workflows_ask_mains_rule_and_keep_every_check_on_every_other_change():
    action = (ROOT / ".github/actions/automat-scope/action.yml").read_text()
    assert 'git show origin/main:tools/test-select.py' in action and '[ "$EVENT" = "pull_request" ]' in action
    assert "scope=all" in action                                     # anything else, anything unread: everything
    tests = (WORKFLOWS / "tests.yml").read_text()
    for job in ("main-results", "plan", "package", "base-tests"):    # the browser's suite: only when not AUTOMAT's
        body = tests.split("\n  %s:\n" % job, 1)[1].split("\n  ", 1)[0] + tests.split("\n  %s:\n" % job, 1)[1][:600]
        assert "needs.scope.outputs.scope != 'automat'" in body, job
    automat = tests.split("\n  automat:\n", 1)[1].split("\n  main-results:\n", 1)[0]
    assert "unset BRANCH" in automat.split("xargs python -m pytest", 1)[0]       # the step's own variable stays out
    gate = tests.split("\n  tests:\n", 1)[1]
    assert re.search(r"needs: \[adopt, scope, automat, plan", gate)
    assert 'result == "success" and (needs.get("scope") or {}).get("result") == "success"' in gate
    arch = (WORKFLOWS / "arch.yml").read_text()
    assert "uses: ./.github/actions/automat-scope" in arch and "needs: [adopt, scope, plan, part]" in arch
    # every step of the gates that reads the browser's parts waits for them only when they ran (2026-12-01: two
    # steps of Arch Linux's gate looked for the parts of an AUTOMAT-only change and failed it)
    for text, gate in ((tests, "\n  tests:\n"), (arch, "\n  arch:\n")):
        body = text.split(gate, 1)[1].split("\n  hand-over:\n", 1)[0]
        for step in body.split("\n      - name: ")[1:]:
            head = step.split("\n        run:", 1)[0]
            if "needs.adopt.outputs.run == ''" in head:
                assert "needs.scope.outputs.scope != 'automat'" in head, step.split("\n", 1)[0]
    security = (WORKFLOWS / "security.yml").read_text()
    sandbox = security.split("\n  sandbox:\n", 1)[1].split("\n  rust-advisories:\n", 1)[0]
    assert sandbox.count("if: steps.scope.outputs.scope != 'automat'") == 4
