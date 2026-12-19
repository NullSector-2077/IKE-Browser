"""Every kind of component whose version is written in the repository gets a candidate that rewrites it, made
the day its new version is found (tools/update-candidates.py candidate_for; the owner, 2026-12-07); only what
has no version here (Arch's packages, the lists the browser fetches...) has none. No network."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_uc", ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uc, ci, inv = load("update-candidates"), load("ci-pins"), load("inventory")
# the kinds with no version written in this repository (candidate_for's docstring says why)
NO_VERSION_HERE = ("arch-package", "arch-optional", "arch-build", "build-tool", "runtime-tool", "python-module",
                   "pyqt-module", "filter-list", "ci-package", "vendored", "pypi-ci", "browser-fetch")
MAJOR = "major update: needs a requirement change"


@pytest.mark.parametrize("rec, cid", [
    ({"kind": "adblock-engine", "name": "adblock"}, "adblock"),
    ({"kind": "translation-runtime", "name": "ctranslate2"}, "translate-runtime"),
    ({"kind": "translation-model", "name": "opus-mt"}, "translate-models"),
    ({"kind": "crate", "name": "itoa", "type": "transitive", "compatibility": "semver-compatible"}, "crates"),
    ({"kind": "crate", "name": "pyo3", "compatibility": MAJOR}, "pyo3"),
    ({"kind": "crate", "name": "serde_json", "type": "direct", "compatibility": MAJOR}, "crate-major-serde_json"),
    # a major version only adblock brings: adblock's own requirement takes it, with a new adblock
    ({"kind": "crate", "name": "thiserror", "type": "transitive", "compatibility": MAJOR}, ""),
    ({"kind": "integrated", "name": "Dark Reader"}, "darkreader"),
    ({"kind": "integrated", "name": "Breeze icons (KDE)", "candidate": "breeze-icons"}, "breeze-icons"),
    ({"kind": "pypi-test", "name": "PyQt6-WebEngine"}, "test-qt"),
    ({"kind": "pypi-test", "name": "pytest"}, "test-tools"),
    ({"kind": "pypi-test", "name": "certifi"}, "test-libs"),
    ({"kind": "github-action", "name": "github/codeql-action/init"}, "ci-github-codeql-action"),
    ({"kind": "ci-tool", "name": "cargo-deny"}, "ci-cargo-deny"),
    ({"kind": "ci-tool", "name": "cargo-audit"}, "ci-cargo-audit"),
    ({"kind": "node", "name": "Node.js"}, "ci-node"),
    ({"kind": "ci-runtime", "name": "Python 3.14 (CI)"}, "ci-python"),
    ({"kind": "ci-runtime", "name": "Rust toolchain (CI)"}, "ci-rust"),
    ({"kind": "ci-runtime", "name": "ubuntu-24.04"}, "ci-runner"),
    ({"kind": "ci-runtime", "name": "archlinux:latest"}, ""),                # a container at its tag "latest"
    ({"kind": "arch-package", "name": "qt6-webengine"}, ""),
    ({"kind": "npm-ci", "name": "@opencode/cli"}, "ci-opencode-cli"),
])
def test_each_kind_has_its_candidate(rec, cid):
    assert uc.candidate_for(rec) == cid
    assert not cid or uc.spec(cid)


def test_every_record_with_a_version_here_has_a_candidate_that_is_really_made():
    """The real inventory: each record whose version is written here maps to a candidate id, and a workflow's to a
    pin tools/ci-pins.py really finds in the workflows (so its candidate is made the day a new version is out)."""
    pins = ci.scan(ROOT)
    for rec in inv.inventory(ROOT, offline=True)["components"]:
        cid = uc.candidate_for(rec)
        if rec["kind"] in NO_VERSION_HERE or rec.get("distribution") == "container image":
            assert cid == "", rec["id"]
            continue
        assert cid and uc.spec(cid), rec["id"]
        assert rec["kind"] not in uc.WORKFLOW_KINDS or cid in pins, (rec["id"], cid)


def test_every_cargo_tool_of_the_workflows_is_moved_by_its_own_pin(tmp_path):
    """Not cargo-deny alone (2026-12-07): any cargo-<name> a workflow pins is checked on crates.io and
    rewritten on every line that names it, the other tools' lines untouched; the verified merge accepts it."""
    wf = tmp_path / ".github" / "workflows" / "t.yml"
    wf.parent.mkdir(parents=True)
    old = ("jobs:\n  t:\n    steps:\n      - run: cargo install --locked cargo-deny@0.22.2\n"
           "      - run: cargo install --locked cargo-audit@0.21.0\n        # key: cargo-audit-0.21.0-linux\n")
    wf.write_text(old)

    def index(url):
        name = url.rsplit("/", 1)[1]
        versions = {"cargo-deny": ["0.22.2"], "cargo-audit": ["0.21.0", "0.22.1", "0.23.0-rc.1"]}[name]
        return "\n".join(json.dumps({"name": name, "vers": v}) for v in versions)
    rows = {r["id"]: r for r in ci.check(tmp_path, get=index)}
    assert (rows["ci-cargo-deny"]["to"], rows["ci-cargo-audit"]["to"]) == ("", "0.22.1")
    assert ci.apply(tmp_path, "ci-cargo-audit", "0.22.1") == 2
    new = wf.read_text()
    assert new == old.replace("0.21.0", "0.22.1") and "cargo-deny@0.22.2" in new
    assert ci.verify_change("ci-cargo-audit", old, new) == ""
    assert ci.verify_change("ci-cargo-audit", old, new.replace("cargo-deny@0.22.2", "cargo-deny@0.23.0"))
