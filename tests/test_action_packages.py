"""The programs a workflow's own action installs with `npm ci` (OpenCode's program), in the daily
inventory: found at their package-lock.json's version, compared with npm's newest, asked about at
OSV, and in the maintenance ledger a person's change, never a candidate (tools/inventory.py
action_packages, tools/vulnerabilities.py, tools/maintenance-ledger.py). No network."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


inv = load("inventory")
vu = load("vulnerabilities")
ledger = load("maintenance-ledger")
uc = load("update-candidates")


def action(root, name="tool", wanted=None, locked=None):
    room = root / ".github" / "actions" / name
    room.mkdir(parents=True)
    (room / "package.json").write_text(json.dumps({"private": True, "dependencies": wanted or {}}))
    if locked is not None:
        (room / "package-lock.json").write_text(json.dumps({"lockfileVersion": 3, "packages": locked}))
    return room


def test_opencodes_program_is_in_the_inventory_at_its_locked_version():
    lock = json.loads((ROOT / ".github/actions/opencode-cli/package-lock.json").read_text())
    rec = inv.action_packages(ROOT)["npm-ci:@opencode/cli"]
    assert rec["installed"] == lock["packages"]["node_modules/@opencode/cli"]["version"]
    assert rec["origin"] == [".github/actions/opencode-cli/package-lock.json", ".github/actions/opencode-cli/package.json"]
    # a person's change, never a candidate: the guard still sees an update path
    assert inv.update_path(rec) == rec["update_mode"] and "person" in rec["update_mode"]
    assert "npm-ci" not in inv.CANDIDATE_KINDS and uc.candidate_for(rec) == ""
    inv.fill_tests({rec["id"]: rec})
    assert rec["tests_needed"]


def test_only_the_direct_dependencies_and_a_missing_lock_is_unknown(tmp_path):
    action(tmp_path, "a", {"x": "1.0.0"}, {"": {}, "node_modules/x": {"version": "1.0.0"},
                                          "node_modules/x-linux": {"version": "1.0.0"}})
    action(tmp_path, "b", {"y": "2.0.0"})                                   # no package-lock.json
    found = inv.action_packages(tmp_path)
    assert sorted(found) == ["npm-ci:x", "npm-ci:y"]
    assert found["npm-ci:x"]["installed"] == "1.0.0" and found["npm-ci:y"]["installed"] == inv.UNKNOWN
    # without a version OSV is not asked about it, and says why
    asked, skipped = vu.osv_targets(found)
    assert [(e, n, v) for _, e, n, v in asked] == [("npm", "x", "1.0.0")] and "npm-ci:y" in skipped


def test_a_newer_version_on_npm_is_reported_for_a_person(tmp_path):
    action(tmp_path, "a", {"x": "1.0.0"}, {"node_modules/x": {"version": "1.0.0"}})
    rec = inv.action_packages(tmp_path)["npm-ci:x"]
    asked = []

    def get(url):
        asked.append(url)
        return json.dumps({"version": "1.2.0"}).encode()
    inv._lookup(rec, inv.Net(get=get), None, None, None)
    assert asked == [inv.NPM_LATEST % "x"]
    assert rec["result"] == "update available" and rec["available"] == "1.2.0"
    assert rec in inv.updates_of({"components": [rec]})
    assert ledger._update_reason(rec) == rec["update_mode"]
    assert ledger._first_state(rec) == "detected"


def test_an_advisory_blocks_and_tells_the_owner(tmp_path):
    action(tmp_path, "a", {"x": "1.0.0"}, {"node_modules/x": {"version": "1.0.0"}})
    rec = inv.action_packages(tmp_path)["npm-ci:x"]
    state, why, _ = ledger._advisory_plan(rec, {"id": "GHSA-1", "fixed": ["1.0.1"], "source": "OSV"}, {})
    assert state == "blocked" and "1.0.1" in why and "owner" in why and rec["update_mode"] in why
    # no fixed version: blocked as for every component
    assert ledger._advisory_plan(rec, {"id": "GHSA-2", "fixed": [], "source": "OSV"}, {})[0] == "blocked"
