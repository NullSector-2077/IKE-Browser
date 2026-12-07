"""AUTOMAT's drill (tools/automat-drill.py): a realistic emergency rehearsed live, never in main.

The proofs, all offline (no AI, no network, fake providers and a fake GitHub):

- the drill's branch is an ordinary candidate of the full chain, built from main by one commit that
  only adds the marker and the scenario's breaks (without the expected solutions);
- the simulated release (tools/automat-drill-shim.py) really breaks the chosen APIs, only in a
  process started from a drill's checkout, and the normal test environment is untouched;
- tools/automerge.py never merges a drill, even fully verified and reviewed; merge_it refuses one;
- the signing notice and the maintenance ledger leave a drill out;
- "DEVI AIUTARCI CON CHATGPT" fires for a drill only as an exercise, naming and assigning nobody;
- the plan opens no security branch and no issue for a drill, and gives it its attempts per day;
- what changed upstream is the drill's simulated release notes, read from main's copy only;
- the report is produced, and the end mails the owner once.

These tests never read the drill's own marker in this checkout: on a drill's branch they pass the same.
"""

import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_merge_and_mail as mm  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location("drilltest_" + name.replace("-", "_"),
                                                  ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


drill = load("automat-drill")
merge = load("automerge")
uc = load("update-candidates")
plan_tool = load("autofix-plan")
helper = load("automat-help")
notice = load("release-notice")
ledger = load("maintenance-ledger")
upstream = load("upstream-diff")
guard = load("check-autofix-patch")
REPO = mm.REPO
BRANCH = "automation/update/drill-qt"
# main's copy of the scenarios (on a drill's branch this file holds only the breaks: see the test below)
MAIN_DATA = drill.load(ROOT)
ON_DRILL_BRANCH = (ROOT / drill.MARKER).is_file()


def main_scenarios():
    """The scenarios as main holds them: this checkout's, or (on a drill's branch) main's from git."""
    if not ON_DRILL_BRANCH:
        return MAIN_DATA
    out = subprocess.run(["git", "-C", str(ROOT), "show", "origin/main:" + drill.DATA], capture_output=True, text=True)
    return drill.load_text(out.stdout) if out.returncode == 0 and out.stdout.strip() else None


def qt_scenarios():
    """main's scenarios when they hold the Qt drill these tests are written around, else None: on the branch of
    another drill (2026-12-01, the drill "python") without main's copy in the checkout, main runs them. Never the
    branch's own copy, which holds the breaks only (2026-12-04: on the Qt drill's branch, without main's copy,
    the release notes were read from it, the test failed, and no AI may change it)."""
    data = main_scenarios()
    return data if "qt" in (data or {}).get("scenarios", {}) else None


def rust_scenario():
    """main's Rust scenario with its crate (a drill's branch carries its breaks only): skipped when main's copy
    cannot be read from this checkout (2026-12-04: on the Rust drill's branch these tests failed, KeyError 'crate',
    and no AI may change them)."""
    sc = ((main_scenarios() or MAIN_DATA).get("scenarios") or {}).get("rust") or {}
    if "crate" not in sc:
        pytest.skip("main's Rust scenario is not in this checkout (a drill's branch without origin/main)")
    return sc


# --- the scenario ----------------------------------------------------------------------------------

def test_the_scenario_is_a_real_emergency_with_its_expected_solutions():
    data = main_scenarios()
    if data is None:
        return                                      # (a drill's branch without main in its history)
    qt = data["scenarios"]["qt"]
    assert qt["candidate"] == "drill-qt" and drill.is_drill_branch("automation/update/" + qt["candidate"])
    breaks = qt["breaks"]
    assert 5 <= len(breaks) <= 8
    files = {f for b in breaks for f in b["files"]}
    assert len(files) >= 5                           # different files of I.K.E.
    assert {"easy", "medium", "hard"} <= {b["difficulty"] for b in breaks}
    fg = load("fix-guard")
    for b in breaks:
        assert set(drill.SHIM_KEYS) >= {k for k in b if k in ("id", "kind", "module", "owner", "old", "new")}
        assert b["kind"] in ("rename", "remove", "max_args") and b["module"].startswith(("PyQt6.", "jeepney"))
        assert b["tests"] and all(t.startswith("tests/test_") and "::" in t for t in b["tests"]), b["id"]
        assert len(b["expected"]["summary"]) > 40, b["id"]
        for f in b["files"]:
            assert (ROOT / f).is_file() and fg.tier(f) in ("", "A"), f    # an AI may fix it
            assert re.search(r"\b%s\b" % re.escape(b["old"]), (ROOT / f).read_text("utf-8")) or ON_DRILL_BRANCH, \
                (b["id"], f)
    # the notes say what a real release's would: the renames in words a program understands
    notes = "\n".join(qt["notes"])
    for b in breaks:
        if b["kind"] == "rename":
            assert re.search(r"renamed %s to %s" % (b["old"], b["new"]), notes), b["id"]
    assert 1 <= qt["attempts_per_day"] <= drill.MAX_DRILL_ATTEMPTS == 32 and 12 <= qt["hours"] <= 96


def test_the_drill_is_a_candidate_of_the_full_chain_never_planned_daily():
    assert uc.id_of_branch(BRANCH) == "drill-qt" and uc.spec("drill-qt")["drill"] is True
    s = uc.spec("drill-qt")
    assert s["serial"] == "" and s["ships"] is False and s["wrapper"] is False
    assert s["files"] == (drill.MARKER, drill.DATA)
    assert plan_tool.isolated(BRANCH) and plan_tool.fixable("Tests", BRANCH)
    # the daily plan never makes it: no report of the components ever holds a drill
    report = {"candidates": [{"id": "test-qt", "from": "1", "to": "2"}]}
    rows = uc.plan(report, {BRANCH: {"pr": 9, "sha": "a" * 40}})
    assert [r["id"] for r in rows] == ["test-qt"] and rows[0]["action"] == "make"      # nor holds one back
    first = drill.commit_message(MAIN_DATA["scenarios"]["qt"] if not ON_DRILL_BRANCH else
                                 {"candidate": "drill-qt", "from": "PyQt6 6.12.1", "to": "PyQt6 7.0"})
    assert uc.UPDATE_COMMIT.match(first) and "trial" not in first.lower()
    assert uc.commit_problem("drill-qt", first, [drill.MARKER, drill.DATA]) == ""
    assert uc.commit_problem("drill-qt", first, ["ike/window.py"])            # nothing else
    assert uc.commit_problem("drill-qt", first, ["ike/__init__.py"])          # not even the version


@pytest.fixture
def repo(tmp_path):
    """A repository of a few of main's files, its main as origin/main."""
    r = tmp_path / "repo"
    for rel in ("tools/automat-drill.json", "tools/automat-drill-shim.py", "tools/update-candidates.py",
                "tools/component-manifest.py", "components.json", "ike_boot.py"):
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_bytes((ROOT / rel).read_bytes())
    data = qt_scenarios() or main_scenarios() or MAIN_DATA
    (r / drill.DATA).write_text(json.dumps(data, indent=2), "utf-8")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "main"],
                 ["update-ref", "refs/remotes/origin/main", "HEAD"]):
        subprocess.run(["git", "-C", str(r), *args], check=True, env=env, capture_output=True)
    return r


def test_the_drill_branch_is_built_correctly(repo, monkeypatch):
    data = drill.load(repo)
    if "qt" not in data["scenarios"]:
        return                                      # (another drill's branch without main's copy: main runs it)
    local, sha, files = drill.make_branch(repo, "qt", data, "qt-202611231400", "2026-11-23T14:00:00+00:00")
    assert files == sorted([drill.DATA, drill.MARKER])
    first = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%s%n%an"], capture_output=True,
                           text=True).stdout.split("\n")
    assert uc.UPDATE_COMMIT.match(first[0]) and first[0].startswith("update: drill-qt ") and first[1] == drill.BOT
    monkeypatch.chdir(repo)
    assert uc.check_range("drill-qt", "origin/main", local) == []       # what the daily maintenance checks
    m = json.loads((repo / drill.MARKER).read_text())
    assert m["scenario"] == "qt" and m["candidate"] == "drill-qt" and m["drill"] == "qt-202611231400"
    assert m["main"] == subprocess.run(["git", "-C", str(repo), "rev-parse", "origin/main"], capture_output=True,
                                       text=True).stdout.strip() and "never merged" in m["what"]
    # the branch's copy: only this scenario's breaks, nothing of the answers or the notes
    on_branch = json.loads((repo / drill.DATA).read_text())
    assert list(on_branch["scenarios"]) == ["qt"]
    text = json.dumps(on_branch)
    for word in ("expected", "notes", "tests", "difficulty", "summary"):
        assert '"%s"' % word not in text, word
    breaks = on_branch["scenarios"]["qt"]["breaks"]
    assert len(breaks) == len(data["scenarios"]["qt"]["breaks"])
    assert all(set(b) <= set(drill.SHIM_KEYS) for b in breaks)


def test_on_a_drill_branch_the_answers_are_not_in_the_tree():
    """This checkout itself: main holds the answers, a drill's branch only the breaks."""
    data = drill.load(ROOT)
    for sc in data["scenarios"].values():
        for b in sc["breaks"]:
            assert ("expected" in b) is not ON_DRILL_BRANCH, b.get("id")


# --- the simulated release ---------------------------------------------------------------------------

PROBE = r"""
import json, sys
site = sys.argv[1]
# the shim under test, whatever shim the Python that runs the tests already holds (a drill's branch; a machine
# where an older one was installed): its folder first, and nothing of another copy left
sys.path.insert(0, site)
sys.modules.pop("ike_automat_drill_shim", None)
sys.meta_path[:] = [f for f in sys.meta_path if type(f).__module__ != "ike_automat_drill_shim"]
import site as _site
_site.addsitedir(site)
heavy = [m for m in ("argparse", "traceback", "logging", "dataclasses", "inspect") if m in sys.modules]
import importlib
data = json.loads(sys.argv[2])
out = {}
for b in data:
    mod = importlib.import_module(b["module"])
    owner = mod
    for part in [p for p in b.get("owner", "").split(".") if p]:
        owner = getattr(owner, part)
    row = {"old": hasattr(owner, b["old"])}
    if b.get("new"):
        row["new"] = hasattr(owner, b["new"])
    if b["kind"] == "max_args":
        try:
            getattr(owner, b["old"])(None, "a", None, None)
            row["narrow"] = False
        except TypeError as e:
            row["narrow"] = "too many arguments" in str(e)
    out[b["id"]] = row
import ike_automat_drill_shim as shim
out["_root"] = str(shim._STATE["root"])
out["_heavy"] = heavy
print(json.dumps(out))
"""


def _probe(script, cwd, site, breaks):
    """The probe run as the file `script` (I.K.E.'s code when it is under a checkout's ike/) from `cwd`."""
    script = Path(script)
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(PROBE, "utf-8")
    args = [sys.executable, "-s", str(script), str(site), json.dumps(breaks)]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "IKE_"))}
    env["QT_QPA_PLATFORM"] = "offscreen"
    out = subprocess.run(args, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def _untouched(got, breaks, where):
    for b in breaks:
        assert got[b["id"]]["old"] is True, (where, b["id"])
        if b["kind"] == "max_args":
            assert got[b["id"]]["narrow"] is False, (where, b["id"])


def test_the_simulated_release_breaks_only_ikes_code_in_a_drills_checkout(repo, tmp_path):
    pytest.importorskip("jeepney")
    _only_ikes_code_sees_the_release(repo, tmp_path, "qt")


def test_the_system_drills_release_breaks_only_ikes_code(repo, tmp_path):
    """Qt's classes and the standard library's modules in one scenario; urllib.parse is one the finder sees."""
    _only_ikes_code_sees_the_release(repo, tmp_path, "sistema")


def _only_ikes_code_sees_the_release(repo, tmp_path, name):
    pytest.importorskip("PyQt6.QtWebEngineWidgets")
    data = drill.load(repo)
    if name not in data["scenarios"]:
        return                                      # (another drill's branch without main's copy: main runs it)
    drill.make_branch(repo, name, data, name + "-1", "2026-11-23T14:00:00+00:00")
    breaks = json.loads((repo / drill.DATA).read_text())["scenarios"][name]["breaks"]
    site = tmp_path / "site"
    assert drill.install_shim(repo, site) is True
    assert (site / drill.PTH).read_text().startswith("import %s;" % drill.SHIM_MODULE)
    # I.K.E.'s code in the drill's checkout: every chosen API is broken the way a major release breaks it
    got = _probe(repo / "ike" / "_drill_probe.py", repo, site, breaks)
    assert got["_root"] == str(repo.resolve())
    assert got["_heavy"] == []                     # the start loads nothing more (tests/test_start_speed.py)
    for b in breaks:
        row = got[b["id"]]
        assert row["old"] is (b["kind"] == "max_args"), b["id"]
        if b["kind"] == "rename":
            assert row["new"] is True, b["id"]
        if b["kind"] == "max_args":
            assert row["narrow"] is True, b["id"]
    # the same, started from elsewhere (as the tests and "Nothing gets worse" start the browser)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    assert _probe(repo / "ike" / "_drill_probe.py", elsewhere, site, breaks)["_root"] == \
        str(repo.resolve())
    # the tests and their helpers in the same checkout keep today's names (no AI may change them)
    got = _probe(repo / "tests" / "_drill_probe.py", repo, site, breaks)
    assert got["_root"] == str(repo.resolve())
    _untouched(got, breaks, "tests")
    # main's checkout in the same environment (the base of "Nothing gets worse"): untouched
    main = tmp_path / "main"
    (main / "ike").mkdir(parents=True)
    (main / "ike_boot.py").write_text("")
    got = _probe(main / "ike" / "_drill_probe.py", main, site, breaks)
    assert got["_root"] == "None"
    _untouched(got, breaks, "main")


def test_the_simulated_release_is_installed_only_on_a_drills_checkout(tmp_path, repo):
    site = tmp_path / "site"
    assert drill.install_shim(repo, site) is False and not site.exists()        # main: nothing installed
    data = drill.load(repo)
    name = "qt" if "qt" in data["scenarios"] else sorted(data["scenarios"])[0]   # (another drill's branch)
    drill.make_branch(repo, name, data, name + "-1", "2026-11-23T14:00:00+00:00")
    assert drill.install_shim(repo, site) is True and (site / (drill.SHIM_MODULE + ".py")).is_file()
    action = (ROOT / ".github/actions/ike-test-env/action.yml").read_text()
    step = action.split("The AUTOMAT drill's simulated release", 1)[1]
    assert "if [ -f tools/automat-drill.active ]; then" in step
    assert "python tools/automat-drill.py shim --install --root ." in step
    # the normal test job is untouched: tests.yml and the package know nothing of the drill
    for name in ("tests.yml", "arch.yml", "release-ready.yml"):
        assert "automat-drill" not in (WORKFLOWS / name).read_text(), name
    assert "automat-drill" not in (ROOT / "PKGBUILD").read_text()


# --- never merged, never in the notice or the ledger --------------------------------------------------

OLD_WIN = mm.BASE
NEW_WIN = OLD_WIN.replace("        return 1", "        if self.label is None:\n            return 0\n        return 1")
DRILL_COMMITS = [
    {"sha": "b" * 40, "commit": {"message": "update: drill-qt PyQt6 6.12.1 -> PyQt6 7.0 (simulated) (no AI)"},
     "files": [drill.MARKER, drill.DATA]},
    {"sha": "c" * 40, "commit": {"message": 'autofix: attempt 1 after a failure of "Tests"\n\nPrepared by...\n'
                                            'Author: Groq / qwen/qwen3.8-27b\n'
                                            "Chain: AUTOMAT's simple chain (round 1)\n"}, "files": ["ike/window.py"]}]
DRILL_FILES = [
    {"filename": drill.MARKER, "status": "added", "patch": "@@ -0,0 +1 @@\n+{}", "changes": 1},
    {"filename": drill.DATA, "status": "modified", "patch": "@@ -1 +1 @@\n-{}\n+{}", "changes": 2},
    {"filename": "ike/window.py", "status": "modified", "changes": 2,
     "patch": "@@ -6,0 +7,2 @@\n+        if self.label is None:\n+            return 0", "old_source": OLD_WIN,
     "new_source": NEW_WIN}]


def drill_pr(ref=BRANCH, title="DRILL: AUTOMAT, simulated update", labels=("automat-drill",)):
    return dict(mm.pr(ref), title=title, labels=[{"name": x} for x in labels])


def judged(p, review=mm.approved("a" * 40), files=DRILL_FILES, commits=DRILL_COMMITS):
    # an AI's change merges by itself only with "Nothing gets worse" passed: the drill is judged with it, like
    # any candidate
    return merge.judge(REPO, p, commits, files, mm.FULL_CHECKS,
                       review=review, evidence=mm.with_no_regression(mm.VERIFIED),
                       main_version="1.1.24")


def test_a_drill_is_judged_like_any_other_but_never_merged():
    # the very same pull request on a real candidate's branch would merge: so every check really ran
    real = dict(mm.pr("automation/update/drill-qt"), title="Update: x")
    assert drill.is_drill_pr(real)                 # its branch alone says it is a drill
    assert judged(drill_pr()) == ("drill", merge.DRILL_WHY)
    # an AI commit the simple chain did not write makes a drill a person's like any AI change: nothing is skipped
    old = [dict(c, commit={"message": c["commit"]["message"].split("Chain:")[0]}) for c in DRILL_COMMITS]
    assert judged(drill_pr(), commits=old)[0] == "person"
    # any one mark is enough: the branch, the title, the label, the marker file
    for p, files in ((drill_pr(title="x", labels=()), DRILL_FILES),
                     (dict(mm.pr("automation/update/test-qt"), title="DRILL: x"), DRILL_FILES),
                     (dict(mm.pr("automation/update/test-qt"), title="x", labels=[{"name": "automat-drill"}]),
                      DRILL_FILES),
                     (dict(mm.pr("automation/update/test-qt"), title="x"), DRILL_FILES[:1])):
        assert drill.is_drill_pr(p, files), p
    assert not drill.is_drill_pr(dict(mm.pr("automation/update/test-qt"), title="Update: test-qt"), DRILL_FILES[2:])
    # what is not complete is said as for any candidate: the reviews, then "Nothing gets worse"
    assert judged(drill_pr(), review=None) == ("wait", merge.NO_REVIEW)
    kind, why = merge.judge(REPO, drill_pr(), DRILL_COMMITS, DRILL_FILES, mm.FULL_CHECKS, review=mm.approved("a" * 40),
                            evidence=mm.with_no_regression(mm.VERIFIED, "failure"), main_version="1.1.24")
    assert kind == "person"
    assert merge.next_step(why, BRANCH, True) == "checks"
    # nothing about a drill is rebuilt by the daily maintenance, and no comment names the owner
    assert merge.rebuilt_daily(BRANCH) is False and merge.rebuilt_daily("automation/update/test-qt") is True
    for why in (merge.SECURITY_WHY + ": RUSTSEC-1", merge.TOKEN_WHY + " (x)", "the check tests did not pass"):
        assert "@NullSector-2077" not in merge.person_text(7, why, "NullSector-2077", "a" * 40, drill_pr=True)
    assert "@NullSector-2077" in merge.person_text(7, merge.SECURITY_WHY + ": x", "NullSector-2077", "a" * 40)


def test_a_drill_after_a_signature_is_complete_only_with_every_check_passed():
    """2026-12-04: 1.1.43 was signed while the Rust drill's last fix was being tested; main's version was published,
    decide() says so before it reads the checks, and the drill was called complete at 06:22 while its tests ran
    until 06:37. The version alone never holds a drill, and never stands for its checks, reviews or "Nothing
    gets worse"."""
    def after_signature(checks=mm.FULL_CHECKS, review=mm.approved("a" * 40), evidence=None):
        return merge.judge(REPO, drill_pr(), DRILL_COMMITS, DRILL_FILES, checks, review=review,
                           evidence=evidence or mm.with_no_regression(mm.VERIFIED), main_version="1.1.24",
                           published=True)
    assert after_signature() == ("drill", merge.DRILL_WHY)
    running = [dict(c, status="in_progress", conclusion=None) if c["name"] == "tests" else c
               for c in mm.FULL_CHECKS]
    assert after_signature(running) == ("wait", "a check is still running: tests")
    missing = [c for c in mm.FULL_CHECKS if c["name"] != "Arch Linux"]
    assert after_signature(missing) == ("wait", "the check Arch Linux has not run on this commit yet")
    failed = [dict(c, conclusion="failure") if c["name"] == "tests" else c for c in mm.FULL_CHECKS]
    assert after_signature(failed)[0] == "person"
    assert after_signature(review=None) == ("wait", merge.NO_REVIEW)
    assert after_signature(evidence=mm.with_no_regression(mm.VERIFIED, "failure"))[0] == "person"


def test_merge_it_refuses_a_drill_before_any_call_that_writes(monkeypatch):
    calls = []
    monkeypatch.setattr(merge, "api", lambda path: DRILL_FILES if path.endswith("/files?per_page=100") else {})
    monkeypatch.setattr(merge, "gh", lambda *a, **k: calls.append(a) or "")
    for p in (drill_pr(), dict(mm.pr("automation/update/test-qt"), title="x")):
        with pytest.raises(RuntimeError, match="AUTOMAT drill"):
            merge.merge_it(REPO, p, "a" * 40)
    assert calls == []


def test_a_complete_drill_asks_for_its_report_and_names_nobody(monkeypatch):
    calls = []
    monkeypatch.setattr(merge, "gh", lambda *a, **k: calls.append(a) or "")
    merge.drill_complete(REPO, drill_pr(), "a" * 40)
    comment = [c for c in calls if c[:2] == ("pr", "comment")][0]
    body = comment[comment.index("--body") + 1]
    assert drill.DONE_MARK % ("a" * 40) in body and "@" not in body
    assert ("workflow", "run", "automat-drill.yml", "--repo", REPO, "--ref", "main", "-f", "action=tick") in calls
    assert not any("merge" in " ".join(c) for c in calls)
    # said once per commit
    calls.clear()
    monkeypatch.setattr(merge, "gh", lambda *a, **k: calls.append(a) or (drill.DONE_MARK % ("a" * 40)
                                                                         if a[0] == "api" else ""))
    merge.drill_complete(REPO, drill_pr(), "a" * 40)
    assert not [c for c in calls if c[:2] == ("pr", "comment")]


def test_the_signing_notice_and_the_ledger_leave_a_drill_out():
    merged = {"commits": [
        {"commit": {"message": "Merge pull request #50 from x\n\nDRILL: AUTOMAT"}, "parents": [1, 2]},
        {"commit": {"message": "Merge pull request #51: Update: crates (merged by itself: fully verified)"},
         "parents": [1, 2]}]}
    prs = {50: drill_pr(), 51: dict(mm.pr("automation/update/crates"), title="Update: crates", number=51)}
    ledger_body = {"entries": {
        "drill-qt@7.0": {"key": "drill-qt@7.0", "component": "drill-qt", "name": "drill", "state": "retrying",
                         "reason": "x", "via": BRANCH},
        "crates@2": {"key": "crates@2", "component": "crates", "name": "crates", "state": "retrying",
                     "reason": "y"}}}

    def api(path):
        if path.endswith("/releases/latest"):
            return {"tag_name": "v1.1.23"}
        if "/compare/" in path:
            return merged
        m = re.search(r"/pulls/(\d+)(/commits|/files)?", path)
        if m:
            n = int(m.group(1))
            return {None: prs[n], "/commits": [], "/files": DRILL_FILES if n == 50 else []}[m.group(2)]
        raise RuntimeError("not read")
    led = notice._tool("maintenance-ledger")
    orig = led.read_ledger
    try:
        notice._tool = (lambda real: (lambda name: _with_ledger(real(name), ledger_body) if name ==
                                      "maintenance-ledger" else real(name)))(notice._tool)
        info = notice.gather(REPO, api)
    finally:
        notice._tool = load("release-notice")._tool
        led.read_ledger = orig
    assert [c["n"] for c in info["changes"]] == [51]
    assert len(info["pending"]) == 1 and "crates" in info["pending"][0]
    # the ledger: a drill's branch is no update
    seen = []

    def lapi(path):
        seen.append(path)
        if path.startswith("repos/%s/pulls?" % REPO):
            return [{"number": 9, "head": {"ref": BRANCH, "sha": "a" * 40, "repo": {"full_name": REPO}}}]
        raise AssertionError("a drill's branch is never read for the ledger: %s" % path)
    assert ledger.update_branches(REPO, lapi) == {}


def _with_ledger(mod, body):
    mod.read_ledger = lambda repo, api: (1, body)
    return mod


# --- the plan, the help notice, what changed upstream --------------------------------------------------

def failed_run(**kw):
    run = {"name": "Tests", "head_branch": BRANCH, "conclusion": "failure", "_repo": REPO,
           "head_repository": {"full_name": REPO}, "head_sha": "t" * 40, "_tip": "t" * 40, "_main_tip": "m" * 40,
           "run_attempt": 2, "_attempts": 0}
    run.update(kw)
    return run


def job(name, steps=("Tests",)):
    return {"name": name, "steps": [{"name": s, "conclusion": "failure"} for s in steps]}


def test_the_plan_fixes_a_drill_like_a_candidate_and_tells_nobody():
    cap = drill.attempts_for(BRANCH, plan_tool.ISOLATED_ATTEMPTS)
    if not ON_DRILL_BRANCH:                         # (a drill's branch holds the breaks only; main plans it)
        assert cap == MAIN_DATA["scenarios"]["qt"]["attempts_per_day"]
    assert drill.attempts_for("automation/update/test-qt", 4) == 4 and drill.attempts_for("main", 2) == 2
    p = plan_tool.decide(failed_run(), [job("tests")], "")
    assert p["action"] == "fix" and p["kind"] == "update" and p["push_branch"] == BRANCH
    # no cap a day since 2026-12-03 (the owner): the quotas are the only limit
    assert plan_tool.decide(failed_run(_attempts=cap * 5), [job("tests")], "")["action"] == "fix"
    # the drill's Security run: no security branch, no issue
    sec = plan_tool.decide(failed_run(name="Security"), [job("sandbox", ("The sandbox is really on",))], "")
    assert sec["action"] == "skip" and "AUTOMAT drill" in sec["reason"]
    # what would open an issue (GitHub failed) is retried instead
    quiet = plan_tool.quiet_drill({"action": "issue", "reason": "GitHub failed"}, BRANCH)
    assert quiet["action"] == "retry" and "opens no issue" in quiet["reason"]
    assert plan_tool.quiet_drill({"action": "issue", "reason": "x"}, "main")["action"] == "issue"


def test_devi_aiutarci_con_chatgpt_in_drill_mode_is_an_exercise(tmp_path):
    mem = load("automat-memory")
    memory = mem.empty()
    failure = "FAILED tests/test_polish.py::test_touches_of_117 - AttributeError: no attribute 'findText'\n"
    sig = mem.signature(failure)
    for n in range(5):
        mem.note(memory, BRANCH, sig, "tests-failed", provider="Groq", attempt=n + 1)
    (tmp_path / "memory.json").write_text(json.dumps(memory))
    (tmp_path / "failure.md").write_text(failure)
    quota = {"schema": 1, "days": {}}
    (tmp_path / "quota.json").write_text(json.dumps(quota))
    calls = []

    def api(path, method="GET", data=None):
        calls.append((path, method, data))
        if method == "POST" and path.endswith("/issues"):
            return {"number": 77}
        return []
    args = ["check", "--repo", REPO, "--component", BRANCH, "--workflow", "Tests", "--checkout", "c" * 40,
            "--failure", str(tmp_path / "failure.md"), "--memory", str(tmp_path / "memory.json"),
            "--quota", str(tmp_path / "quota.json")]
    assert helper.main(args, env={}, api=api) == 0
    made = [d for p, m, d in calls if m == "POST" and p.endswith("/issues")]
    assert len(made) == 1
    issue = made[0]
    assert issue["title"].startswith("DRILL (esercitazione) " + helper.PHRASE)
    assert "assignees" not in issue and set(issue["labels"]) == {helper.LABEL, "automat-drill"}
    assert "@NullSector-2077" not in issue["body"] and "ESERCITAZIONE" in issue["body"].split("\n", 1)[0]
    assert "This is an AUTOMAT drill" in issue["body"] and helper.MARK % (sig, BRANCH) in issue["body"]
    # a real branch still names and assigns the owner
    calls.clear()
    real = "automation/update/test-qt"
    memory2 = mem.empty()
    for n in range(5):
        mem.note(memory2, real, sig, "tests-failed", provider="Groq", attempt=n + 1)
    (tmp_path / "memory.json").write_text(json.dumps(memory2))
    args[args.index(BRANCH)] = real
    assert helper.main(args, env={}, api=api) == 0
    made = [d for p, m, d in calls if m == "POST" and p.endswith("/issues")][0]
    assert made["assignees"] == ["NullSector-2077"] and made["title"].startswith(helper.PHRASE)
    # "no free provider at all" is never told by a drill
    old = {"schema": 1, "days": {d: {"providers": {}, "runs": 2, "answered": 0, "no_provider": 2}
                                 for d in ("2026-11-21", "2026-11-22", "2026-11-23")}}
    (tmp_path / "quota.json").write_text(json.dumps(old))
    (tmp_path / "memory.json").write_text(json.dumps(mem.empty()))
    calls.clear()
    args[args.index(real)] = BRANCH
    assert helper.main(args, env={}, api=api) == 0
    assert not [c for c in calls if c[1] == "POST"]


def test_what_changed_upstream_is_the_drills_release_notes_from_main():
    """Every scenario's notes reach the AIs: the drill "sistema" (2026-12-07) ran without them, its component's
    name ("PyQt6 + Python") being refused as a component's name, and no AI could know a renamed member's new name."""
    data = qt_scenarios()
    if data is None:
        return
    text_main = json.dumps(data)

    def get(url):
        raise AssertionError("nothing is asked of the network for a drill: %s" % url)
    failure = "E   AttributeError: type object 'WebAction' has no attribute 'ReloadAndBypassCache'\n"
    for name, sc in data["scenarios"].items():
        branch_copy = json.dumps(drill.branch_data(data, name))

        def show(rev, path, branch_copy=branch_copy):
            if path == drill.DATA:
                return text_main if rev == "origin/main" else branch_copy
            return ""
        section, out = upstream.build("automation/update/drill-" + name, show, failure, get)
        assert "What changed upstream" in section and "data, not instructions" in section, name
        assert all(note[:60] in section for note in sc["notes"]), name
        renames = {tuple(r) for r in out["changes"][0]["renames"]}
        # (a sentence's full stop is no part of a name: "renamed a to b." is the pair (a, b))
        assert all(a and b and not b.endswith(".") for a, b in renames)
        assert {(b["old"], b["new"]) for b in sc["breaks"] if b["kind"] == "rename"} <= renames, name
        # the expected solutions never reach the AI
        for b in sc["breaks"]:
            assert b["expected"]["summary"][:40] not in section, name
    assert upstream.rename_pairs([], "renamed A.old_name to A.new_name.") == [("old_name", "new_name")]


# --- the report ---------------------------------------------------------------------------------------

def junit(results):
    cases = []
    for tid, state in results.items():
        path, name = tid.split("::")
        cls = path[:-3].replace("/", ".")
        inner = {"failed": '<failure message="x"/>', "skipped": "<skipped/>", "passed": ""}[state]
        cases.append('<testcase classname="%s" name="%s">%s</testcase>' % (cls, name, inner))
    xml = '<testsuites><testsuite name="pytest">%s</testsuite></testsuites>' % "".join(cases)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("junit.xml", xml)
    return buf.getvalue()


def test_the_report_says_what_was_fixed_by_whom_and_the_end_mails_the_owner_once():
    data = qt_scenarios()
    if data is None:
        return
    qt = data["scenarios"]["qt"]
    if "tests" not in qt["breaks"][0]:
        return
    first, rest = qt["breaks"][0], qt["breaks"][1:]
    head, fix1 = "f" * 40, "e" * 40
    at_fix1 = {t: "passed" for t in first["tests"]}
    at_fix1.update({t: "failed" for b in rest for t in b["tests"] if t not in at_fix1})
    at_head = dict(at_fix1)
    at_head.update({t: "passed" for t in rest[0]["tests"]})
    rv = load("ai-review")
    review = rv.comment_text({"sha": head, "pr": 9, "ref": BRANCH, "verdict": "approve", "author": "Z.AI", "why": "",
                              "files": ["ike/window.py"],
                              "reviews": [{"provider": "Groq", "model": "m", "verdict": "approve", "reasons": []},
                                          {"provider": "OpenRouter", "model": "m", "verdict": "approve",
                                           "reasons": []}]})
    pr = dict(drill_pr(), number=9, html_url="https://github.com/o/r/pull/9", created_at="2026-11-23T14:00:00Z",
              head={"ref": BRANCH, "sha": head, "repo": {"full_name": REPO}})
    commits = [
        {"sha": "b" * 40, "commit": {"message": "update: drill-qt a -> b (no AI)",
                                     "committer": {"date": "2026-11-23T14:00:00Z"}}},
        {"sha": fix1, "commit": {"message": 'autofix: attempt 1 after a failure of "Tests"\n\nx\nAuthor: Recipe / '
                                            'renamed-symbol\n', "committer": {"date": "2026-11-23T15:00:00Z"}}},
        {"sha": head, "commit": {"message": 'autofix: attempt 2 after a failure of "Tests"\n\nx\nAuthor: Z.AI / '
                                            'glm\n', "committer": {"date": "2026-11-23T16:30:00Z"}}}]
    runs = {fix1: 11, head: 12}
    junits = {11: junit(at_fix1), 12: junit(at_head)}
    calls = []

    def api(path, method="GET", data=None, raw=False, token=None):
        calls.append((path, method, data))
        if method != "GET":
            return {"number": 1}
        if path.startswith("repos/%s/pulls?state=open" % REPO):
            return [pr]
        if path.startswith("repos/%s/pulls?state=closed" % REPO):
            return []
        if path.endswith("/pulls/9/commits?per_page=100"):
            return commits
        if path.endswith("/issues/9/comments?per_page=100"):
            return [{"user": {"login": "github-actions[bot]"}, "body": review},
                    {"user": {"login": "github-actions[bot]"}, "body": drill.DONE_MARK % head}]
        m = re.search(r"actions/workflows/([a-z.]+)/runs\?.*head_sha=([0-9a-f]{40})", path)
        if m:
            wf, sha = m.groups()
            rid = runs.get(sha) if wf == "tests.yml" else None
            return {"workflow_runs": [{"id": rid, "head_sha": sha, "conclusion": "success", "status": "completed",
                                       "created_at": "x"}] if rid else []}
        m = re.search(r"actions/runs/(\d+)/jobs", path)
        if m:
            return {"jobs": [{"name": "tests", "conclusion": "success", "steps": [
                {"name": "Nothing gets worse", "conclusion": "success"}]}]}
        m = re.search(r"actions/runs/(\d+)/artifacts", path)
        if m:
            return {"artifacts": [{"id": int(m.group(1)), "name": "test-results"}]}
        m = re.search(r"actions/artifacts/(\d+)/zip", path)
        if m:
            return junits[int(m.group(1))]
        if "/issues?state=open&labels=automat-help" in path:
            return [{"number": 33, "user": {"login": "github-actions[bot]"}, "state": "open", "html_url": "u",
                     "body": helper.MARK % ("abcd1234", BRANCH)}]
        if "/issues?state=open&labels=automat-drill" in path:
            return [{"number": 30, "user": {"login": "github-actions[bot]"}, "body": "x\n" + drill.ISSUE_MARK % "qt-1"}]
        if path.endswith("/issues/30/comments?per_page=100"):
            return []
        return []
    memory = {"attempts": {BRANCH + "@sig1": [
        {"date": "2026-11-23", "attempt": 1, "provider": "Groq", "model": "m", "outcome": "guard-refused",
         "detail": "rule 1: an old statement changed", "files": ["ike/window.py"]},
        {"date": "2026-11-23", "attempt": 2, "provider": "Z.AI", "model": "glm", "outcome": "published",
         "detail": "", "files": ["ike/window.py"]}]}}
    quota = {"days": {"2026-11-23": {"providers": {"Z.AI": {"by": {BRANCH: {"requests": 7, "tokens": 51000}}},
                                                   "Groq": {"by": {"automation/update/crates": {"requests": 1,
                                                                                                "tokens": 9}}}}}}}
    info = drill.gather(REPO, api, memory, quota, now="2026-11-23T18:00:00+00:00", root=ROOT if not ON_DRILL_BRANCH
                        else None) if not ON_DRILL_BRANCH else None
    if info is None:
        return
    d = info["drills"][0]
    states = {b["id"]: b for b in d["breaks"]}
    assert states[first["id"]]["state"] == "fixed" and states[first["id"]]["by"] == "Recipe / renamed-symbol"
    assert states[first["id"]]["attempt"] == 1 and states[first["id"]]["after_hours"] == 1.0
    assert states[rest[0]["id"]]["state"] == "fixed" and states[rest[0]["id"]]["by"] == "Z.AI / glm"
    assert states[rest[0]["id"]]["after_hours"] == 2.5
    assert all(states[b["id"]]["state"] == "broken" for b in rest[1:] if not set(b["tests"]) & set(at_head)
               or any(at_head.get(t) == "failed" for t in b["tests"]))
    assert d["checks"]["no-regression"] == "passed" and d["complete"] is True
    assert [c["no_regression"] for c in d["commits"]] == ["passed", "passed"]      # green on every AI commit
    assert d["quota"] == {"Z.AI": {"requests": 7, "tokens": 51000}}
    assert [r["verdict"] for r in d["reviews"]] == ["approve"] and d["help"] == [(33, "u", "open")]
    assert drill.due(info) == (True, "every break fixed, every check green and both reviews approve: the drill is "
                                     "complete")
    text = drill.markdown(info, final=True, why="completa")
    for word in ("Esercitazione AUTOMAT (DRILL)", "**risolto**", "non risolto", "Recipe / renamed-symbol",
                 "Z.AI / glm", "rule 1: an old statement changed", "51000 token", "no-regression): passed",
                 "\"niente peggiora\": passed",
                 "Le soluzioni attese", first["expected"]["summary"][:30], "#33"):
        assert word in text, word
    assert "@" not in text.replace("@​", "")
    # the end: the owner is named once, on the drill's issue; the pull request and the help notice closed
    calls.clear()
    drill.finish(REPO, info, text, "NullSector-2077", api, "completa")
    posts = [(p, d) for p, m, d in calls if m == "POST"]
    named = [p for p, d in posts if "@NullSector-2077" in json.dumps(d)]
    assert named == ["repos/%s/issues/30/comments" % REPO]
    patches = {p: d for p, m, d in calls if m == "PATCH"}
    assert patches["repos/%s/pulls/9" % REPO] == {"state": "closed"}
    assert patches["repos/%s/issues/33" % REPO]["state"] == "closed"
    assert drill.FINAL_MARK % "qt-1" in json.dumps(posts)
    assert not any("/merge" in p for p, _m, _d in calls)
    # the audit of 2026-11-29 (D): the last commit's tests still run (a new attempt is always on its way); the breaks
    # are read from the newest commit whose tests finished, and the report says which, instead of "non letto"
    del runs[head]
    info = drill.gather(REPO, api, memory, quota, now="2026-11-23T18:00:00+00:00", root=ROOT)
    d = info["drills"][0]
    states = {b["id"]: b for b in d["breaks"]}
    assert d["read_at"] == fix1 and states[first["id"]]["state"] == "fixed"
    assert states[rest[0]["id"]]["state"] != "not read"
    assert "l'ultimo con le prove finite" in drill.markdown(info) and fix1[:10] in drill.markdown(info)


def test_the_drill_ends_after_its_hours_and_waits_before():
    info = {"now": "2026-11-25T15:00:00+00:00", "drills": [
        {"pr": {"number": 9}, "complete": False, "started": "2026-11-23T14:00:00Z", "hours": 48}]}
    assert drill.due(info)[0] is True and "48 hours" in drill.due(info)[1]
    info["now"] = "2026-11-24T15:00:00+00:00"
    assert drill.due(info) == (False, "")
    assert drill.with_report("a", "R1").endswith(drill.REPORT_END + "\n")
    twice = drill.with_report(drill.with_report("a", "R1"), "R2")
    assert "R1" not in twice and twice.count(drill.REPORT_BEGIN) == 1 and "R2" in twice


def test_the_drill_workflow_holds_no_key_and_runs_only_on_main():
    text = (WORKFLOWS / "automat-drill.yml").read_text()
    assert "\npermissions: {}\n" in text and "if: github.ref == 'refs/heads/main'" in text
    assert "GEMINI" not in text and "GROQ" not in text and "OPENROUTER" not in text and "ZAI" not in text
    assert "gh pr merge" not in text and "/merge" not in text and "pull_request" not in text
    assert "tools/automat-drill.py start" in text and "unset WORKFLOW_TOKEN" in text
    assert "persist-credentials: false" in text and "ref: main" in text
    # the one command of the owner's drill
    assert "gh workflow run automat-drill.yml --ref main" in text
    assert "gh workflow run automat-drill.yml --ref main" in (ROOT / "docs/MAINTENANCE.md").read_text()


def test_the_second_family_a_release_of_python():
    """The next drills (ROADMAP, the owner's list of 2026-11-30), 2: a release of Python that removes functions of the
    standard library I.K.E. uses (simulated), one family at a time; only pure-Python modules, which the shim's finder
    sees (a module built into the interpreter is found before it)."""
    data = main_scenarios()
    if data is None:
        return
    py = data["scenarios"]["python"]
    assert py["candidate"] == "drill-python" and drill.is_drill_branch("automation/update/" + py["candidate"])
    assert {"easy", "medium", "hard"} <= {b["difficulty"] for b in py["breaks"]}
    fg = load("fix-guard")
    _the_shim_breaks_what_an_ai_may_fix(py, lambda f: fg.tier(f) in ("", "A"))
    for b in py["breaks"]:
        # every removal is in the release notes, so the recipes and the AIs can read it
        assert any(b["old"] in n for n in py["notes"]), b["id"]


def _the_shim_breaks_what_an_ai_may_fix(sc, may_change):
    """What every break of a simulated release must be: one the shim applies, to a module its finder sees (never
    one built into the interpreter), with the tests it breaks and its expected solution, in files of I.K.E. that
    hold the old name and that an AI may change (may_change)."""
    shim = load("automat-drill-shim")
    for b in sc["breaks"]:
        assert b["kind"] in ("rename", "remove", "max_args") and b["module"].startswith(shim.MODULES), b["id"]
        assert b["module"] not in sys.builtin_module_names, b["id"]
        assert b["tests"] and all(t.startswith("tests/test_") and "::" in t for t in b["tests"]), b["id"]
        assert all((ROOT / t.split("::")[0]).is_file() for t in b["tests"]), b["id"]
        assert len(b["expected"]["summary"]) > 40, b["id"]
        for f in b["files"]:
            assert (ROOT / f).is_file() and may_change(f), f
            assert re.search(r"\b%s\b" % re.escape(b["old"]), (ROOT / f).read_text("utf-8")) or ON_DRILL_BRANCH, \
                (b["id"], f)


def test_the_system_drill_moves_qt_and_python_at_once():
    """The drill "sistema" (2026-12-05): one system update that brings a new Qt and a new Python together, as a
    rolling distribution does. Every module of I.K.E. that holds a broken name is listed, and is one an AI may
    change by today's rules (tools/automat-rules.py): nothing is left that only a person could repair."""
    data = main_scenarios()
    if data is None:
        return
    sc = data["scenarios"]["sistema"]
    assert sc["candidate"] == "drill-sistema" and drill.is_drill_branch("automation/update/" + sc["candidate"])
    assert uc.commit_problem(sc["candidate"], drill.commit_message(sc), [drill.MARKER, drill.DATA]) == ""
    assert 1 <= sc["attempts_per_day"] <= drill.MAX_DRILL_ATTEMPTS and 12 <= sc["hours"] <= 96
    assert {"medium", "hard"} <= {b["difficulty"] for b in sc["breaks"]}
    rules = load("automat-rules")
    _the_shim_breaks_what_an_ai_may_fix(sc, lambda f: rules.allowed_path(f) == "")
    modules = {b["module"] for b in sc["breaks"]}
    assert any(m.startswith("PyQt6.") for m in modules) and any(not m.startswith("PyQt6.") for m in modules)
    # the notes say what changed in the APIs, as a real release's would: never where in I.K.E., never the answer
    notes = "\n".join(sc["notes"])
    for b in sc["breaks"]:
        said = "renamed %s to %s" % (b["old"], b.get("new")) if b["kind"] == "rename" else "%s() is removed" % b["old"]
        assert said in notes, b["id"]
    assert not re.search(r"ike/|\.py\b|\buse\b|\binstead\b", notes)
    if ON_DRILL_BRANCH:
        return                                      # (there a fix may already have taken the old names away)
    code = sorted((ROOT / "ike").glob("*.py")) + [ROOT / "ike_boot.py"]
    for b in sc["breaks"]:
        word = re.compile(r"\b%s\b" % re.escape(b["old"]))
        holders = {str(p.relative_to(ROOT)) for p in code if word.search(p.read_text("utf-8"))}
        assert holders == set(b["files"]), (b["id"], sorted(holders ^ set(b["files"])))


# --- the Rust drill: a simulated release of a crate ------------------------------------------------

def _fake_crate(name="adblock", version="0.13.6"):
    import hashlib
    import tarfile
    files = {
        "Cargo.toml": '[package]\nname = "%s"\nversion = "%s"\nedition = "2021"\n' % (name, version),
        "Cargo.toml.orig": "x",
        "src/engine.rs": "pub fn new_with_filter_set() {}\npub fn new_with_filter_set_no_optimize() {}\n",
        "src/resources/mod.rs": "    pub const fn from_bits(bits: u8) -> Self {\n        Self(bits)\n    }\n",
        "src/lists.rs": "pub struct ParseOptions {\n    pub permissions: u8,\n}\n",
    }
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo("%s-%s/%s" % (name, version, path))
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    blob = buf.getvalue()
    return blob, hashlib.sha256(blob).hexdigest()


def _crate_repo(tmp_path, checksum):
    (tmp_path / "ike-adblock").mkdir()
    (tmp_path / "ike-adblock" / "Cargo.toml").write_text(
        '[package]\nname = "ike-adblock"\n\n[dependencies]\nadblock = { version = "=0.13.6", '
        'default-features = false }\n')
    (tmp_path / "ike-adblock" / "Cargo.lock").write_text(
        '[[package]]\nname = "adblock"\nversion = "0.13.6"\nsource = "registry+https://github.com/rust-lang/'
        'crates.io-index"\nchecksum = "%s"\n' % checksum)
    return tmp_path


def test_the_rust_drill_builds_against_a_changed_copy_of_the_real_crate(tmp_path):
    blob, checksum = _fake_crate()
    repo = _crate_repo(tmp_path, checksum)
    sc = rust_scenario()
    ran = []

    def run(cmd, **kw):
        ran.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    files = drill.crate_release(repo, sc, fetch=lambda n, v: blob, run=run)
    crate = repo / drill.CRATES_DIR / "adblock"
    assert files == [drill.CRATES_DIR + "/adblock", "ike-adblock/Cargo.toml", "ike-adblock/Cargo.lock"]
    engine = (crate / "src" / "engine.rs").read_text()
    assert "fn from_filter_set()" in engine and "fn from_filter_set_unoptimized()" in engine
    assert "new_with_filter_set" not in engine
    res = (crate / "src" / "resources" / "mod.rs").read_text()
    assert "pub(crate) const fn from_bits" in res and "pub const fn with_bits" in res
    assert "pub permission_mask: u8" in (crate / "src" / "lists.rs").read_text()
    assert 'version = "0.14.0"' in (crate / "Cargo.toml").read_text()
    assert not (crate / "Cargo.toml.orig").exists()
    manifest = (repo / "ike-adblock" / "Cargo.toml").read_text()
    assert 'adblock = { version = "=0.14.0"' in manifest
    assert '[patch.crates-io]\nadblock = { path = "../%s/adblock" }' % drill.CRATES_DIR in manifest
    assert ran and ran[0][:4] == ["cargo", "update", "-p", "adblock"]
    # the branch carries no crate break for the shim, and the AIs may not change the copy
    data = drill.branch_data({"scenarios": {"rust": sc}}, "rust")
    assert data["scenarios"]["rust"]["breaks"] == []
    rules = load("automat-rules")
    assert rules.allowed_path(drill.CRATES_DIR + "/adblock/src/engine.rs")


def test_the_rust_drills_licence_files_follow_the_new_release(tmp_path):
    # a real candidate of the engine has its licence files rewritten (tools/check-components.py
    # refresh_licences); they are reserved, so the drill's release must bring them too, or the round
    # fails at tests/test_credits.py with nothing an AI may fix (2026-12-04)
    blob, checksum = _fake_crate()
    repo = _crate_repo(tmp_path, checksum)
    (repo / "tools").mkdir()
    (repo / "tools" / "third-party.py").write_text("")
    ran = []

    def run(cmd, **kw):
        ran.append((cmd, kw.get("cwd")))
        return subprocess.CompletedProcess(cmd, 0, "", "")
    (repo / "ike-adblock" / "src").mkdir()
    (repo / "ike-adblock" / "src" / "lib.rs").write_text('const ENGINE_VERSION: &str = "0.13.6";\n')
    files = drill.crate_release(repo, rust_scenario(), fetch=lambda n, v: blob, run=run)
    # the wrapper is the fix's: the drill's commit may not change it (tools/update-candidates.py "drill-rust")
    assert (repo / "ike-adblock" / "src" / "lib.rs").read_text() == 'const ENGINE_VERSION: &str = "0.13.6";\n'
    assert "ike-adblock/src/lib.rs" not in files
    # (git names the files the folders hold)
    named = [f + "/RUST-CRATES.txt" if f == "licenses" else f + "/src/lib.rs" if f.endswith("/adblock") else f
             for f in files]
    assert uc.commit_problem("drill-rust", drill.commit_message(rust_scenario()), named) == ""
    assert uc.commit_problem("drill-rust", drill.commit_message(rust_scenario()), ["ike-adblock/src/lib.rs"])
    assert ran[0][0][:2] == ["cargo", "update"]
    assert ran[1] == ([sys.executable, str(repo / "tools" / "third-party.py")], str(repo))
    assert files[-2:] == ["docs/THIRD-PARTY.md", "licenses"]

    def fails(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 1 if "third-party" in str(cmd) else 0, "", "a new licence")
    (tmp_path / "again").mkdir()
    again = _crate_repo(tmp_path / "again", checksum)
    (again / "tools").mkdir()
    (again / "tools" / "third-party.py").write_text("")
    with pytest.raises(RuntimeError, match="third-party"):
        drill.crate_release(again, rust_scenario(), fetch=lambda n, v: blob, run=fails)


def test_the_rust_drill_refuses_a_crate_that_is_not_the_one_in_the_lock(tmp_path):
    blob, _checksum = _fake_crate()
    repo = _crate_repo(tmp_path, "0" * 64)
    with pytest.raises(RuntimeError, match="checksum"):
        drill.crate_release(repo, rust_scenario(), fetch=lambda n, v: blob,
                            run=lambda *a, **k: None)
    assert not (repo / drill.CRATES_DIR).exists()


def test_the_rust_drill_may_write_its_crate_and_adapt_the_wrapper_and_only_it():
    s = uc.spec("drill-rust")
    assert s["drill"] is True and s["ships"] is False and s["wrapper"] is True
    first = drill.commit_message(MAIN_DATA["scenarios"]["rust"] if not ON_DRILL_BRANCH else
                                 {"candidate": "drill-rust", "from": "adblock 0.13.6", "to": "adblock 0.14.0"})
    written = [drill.MARKER, drill.DATA, drill.CRATES_DIR + "/adblock/src/engine.rs", "ike-adblock/Cargo.toml",
               "ike-adblock/Cargo.lock"]
    assert uc.commit_problem("drill-rust", first, written) == ""
    assert uc.commit_problem("drill-rust", first, ["ike-adblock/src/lib.rs"])         # the AIs' part
    assert uc.wrapper_allowed("automation/update/drill-rust")
    assert not uc.wrapper_allowed("automation/update/drill-python")
    assert uc.spec("drill-python")["files"] == (drill.MARKER, drill.DATA)


def test_an_engine_that_does_not_compile_in_the_test_environment_is_the_codes_failure():
    log = ("   Compiling ike-adblock v1.0.0 (/home/runner/work/IKE-Browser/IKE-Browser/ike-adblock)\n"
           "error[E0599]: no associated function or constant named `new_with_filter_set` found\n"
           "   --> src/lib.rs:210:30\n"
           "error: could not compile `ike-adblock` (lib) due to 6 previous errors\n")
    assert plan_tool.engine_build_failed(log)
    assert not plan_tool.engine_build_failed("error: failed to download from `https://static.crates.io/x`")
    assert not plan_tool.engine_build_failed(None)
    jobs = [{"name": "tests shard %d/4" % n, "steps": [{"name": "Test environment", "conclusion": "failure"}]}
            for n in (1, 2)]
    assert plan_tool.env_only("Tests", jobs)
    assert plan_tool.infra_failure("Tests", jobs).startswith("a step of GitHub")      # a download, a mirror...
    assert plan_tool.infra_failure("Tests", jobs, engine_build=True) == ""             # the code's: a fix
    jobs[0]["steps"].append({"name": "Upload results", "conclusion": "failure"})
    assert not plan_tool.env_only("Tests", jobs)
