"""AUTOMAT's simple rules (the owner, 2026-12-01: "simpler, effective, fast; the tests are the judge"):
tools/automat-rules.py. An AI may change I.K.E.'s own code, the sandbox included; never the tests (the judge), the
workflows and tools (the referee), the signing and update channel, or what comes from others; YouTube's ad blocking
only when AUTOMAT found the error there; a plain, small patch."""

import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("rules_under_test", ROOT / "tools" / "automat-rules.py")
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)


def test_only_ikes_own_code_may_change():
    for ok in ("ike/window.py", "ike/app.py", "ike/shields.py", "ike/resources/fingerprint.js", "ike_boot.py",
               "ike-adblock/src/lib.rs", "vendor/adblock/__init__.py", "launcher/ike-browser"):
        assert rules.allowed_path(ok) == "", ok                         # the sandbox's own file too (app.py)
    for never in ("tests/test_x.py", "tests/conftest.py", ".github/workflows/tests.yml", "tools/automat-rules.py",
                  "ike/updater.py", "ike/__init__.py", "ike/extensions.py", "ike/resources/ubo-scriptlets.json",
                  "ike/resources/icons/a.svg", "ike-adblock/Cargo.toml", "PKGBUILD", "components.json",
                  "../x.py", "/etc/passwd", "docs/MAINTENANCE.md"):
        assert rules.allowed_path(never), never


def test_youtube_only_where_automat_found_the_error():
    assert rules.allowed_path("ike/resources/videoads.js")
    assert rules.allowed_path("ike/resources/videoads.js", youtube=True) == ""


def _repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "a.py").write_text("x = 1\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n")
    (tmp_path / "ike" / "resources").mkdir()
    (tmp_path / "ike" / "resources" / "videoads.js").write_text("".join("var a%d = 1;\n" % i for i in range(40)))
    env = ["-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), *env, "commit", "-q", "-m", "x"], check=True)
    return tmp_path


def _patch(repo, path, text):
    (repo / path).write_text(text)
    out = subprocess.run(["git", "-C", str(repo), "diff"], capture_output=True, text=True).stdout
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "--", path], check=True)
    return out


def test_a_patch_is_judged_by_the_three_rules(tmp_path):
    repo = _repo(tmp_path)
    assert rules.check(repo, _patch(repo, "ike/a.py", "x = 2\n")) == []                          # a change: fine
    assert rules.check(repo, _patch(repo, "tests/test_a.py", "def test_a():\n    pass\n"))       # the judge
    big = _patch(repo, "ike/resources/videoads.js", "".join("var b%d = 2;\n" % i for i in range(40)))
    assert rules.check(repo, big)                                                                # not YouTube
    assert any("YouTube" in r for r in rules.check(repo, big, youtube=True))                    # nor that much
    small = _patch(repo, "ike/resources/videoads.js",
                   "var b0 = 2;\n" + "".join("var a%d = 1;\n" % i for i in range(1, 40)))
    assert rules.check(repo, small, youtube=True) == []
    assert any("key or token" in r for r in rules.check(repo, _patch(repo, "ike/a.py",
                                                                      "k = 'ghp_" + "a" * 30 + "'\n")))


def test_the_ai_caller_follows_the_same_rules():
    spec2 = importlib.util.spec_from_file_location("reserve_rules", ROOT / "tools" / "autofix-reserve.py")
    reserve = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(reserve)
    reserve.SIMPLE.update(on=True, youtube=False)
    try:
        assert reserve.editable("ike/app.py", False) and reserve.editable("ike/blocker.py", False)
        assert not reserve.editable("tests/test_x.py", False) and not reserve.editable("tools/x.py", False)
        assert reserve._checker_rule()("ike/updater.py", False, False)
    finally:
        reserve.SIMPLE.update(on=False, youtube=False)


def test_in_the_simple_chain_the_others_still_review_and_one_review_is_kept_room_for():
    """2026-12-01, the first round: each provider answers in its own job, the others left out of its fix only; the
    budget took them for gone and kept no room for a review, so nobody was asked. One review is needed."""
    spec2 = importlib.util.spec_from_file_location("quota_rules", ROOT / "tools" / "ai-quota.py")
    quota = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(quota)
    budget = quota.Budget(quota.load_limits(), None, "automation/bench/python-p1", available=["Groq", "Z.AI"])
    assert budget.reviews_needed() == 2
    budget.simple = True
    assert budget.reviews_needed() == 1
    text = (ROOT / "tools" / "autofix-reserve.py").read_text()
    assert 'if SIMPLE["on"] or n not in gone' in text and "spend.simple = SIMPLE[\"on\"]" in text


def test_a_fix_already_in_the_work_tree_is_judged_not_refused(tmp_path):
    """2026-12-01: the AI's edits are made in its work tree first and the rules read their diff there; reading it
    as "does not apply" refused every fix of every AI. Already applied is accepted (and not applied twice)."""
    repo = _repo(tmp_path)
    (repo / "ike" / "a.py").write_text("x = 2\n")
    patch = subprocess.run(["git", "-C", str(repo), "diff"], capture_output=True, text=True).stdout
    assert rules.check(repo, patch) == []                                   # in the tree already
    p = tmp_path / "fix.patch"
    p.write_text(patch)
    assert rules.main(["--repo", str(repo), "--patch", str(p), "--check-only"]) == 0
    assert rules.main(["--repo", str(repo), "--patch", str(p)]) == 0        # nothing applied twice
    assert (repo / "ike" / "a.py").read_text() == "x = 2\n"
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "--", "ike/a.py"], check=True)
    assert rules.main(["--repo", str(repo), "--patch", str(p)]) == 0        # on a clean copy: applied
    assert (repo / "ike" / "a.py").read_text() == "x = 2\n"
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "--", "ike/a.py"], check=True)
    other = patch.replace("-x = 1", "-x = 9")
    assert any("does not apply" in r for r in rules.check(repo, other))     # neither: refused


def test_a_refused_file_is_explained_by_the_simple_rules():
    """2026-12-02: an AI that tried to change a test heard "the ad blocker only with an update of its engine" (the old
    chain's words) and answered that the fault could not be fixed. It hears the simple rules' reason now."""
    import pytest
    spec2 = importlib.util.spec_from_file_location("reserve_msg", ROOT / "tools" / "autofix-reserve.py")
    reserve = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(reserve)
    reserve.SIMPLE.update(on=True, youtube=False)
    try:
        with pytest.raises(ValueError) as e:
            reserve.apply_edits(ROOT, [{"file": "tests/test_startup.py", "find": "x", "replace": "y"}],
                                ["tests/test_startup.py"], False)
        assert "the tests are the judge" in str(e.value) and "ad blocker" not in str(e.value)
    finally:
        reserve.SIMPLE.update(on=False, youtube=False)
    assert "if left < 20:" in (ROOT / "tools" / "autofix-reserve.py").read_text()       # each request within the time


def test_the_builder_of_ubos_scriptlets_may_be_re_anchored_and_nothing_more(tmp_path):
    """2026-12-02 (the owner: why was the ad blocking left out?): tools/build-ubo-scriptlets.mjs is I.K.E.'s own code
    adapting to uBlock Origin; an AI may change the path of the library it imports (tools/builder-anchor.py), never
    another line."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "tools").mkdir()
    src = (ROOT / "tools" / "build-ubo-scriptlets.mjs").read_text()
    (tmp_path / "tools" / "build-ubo-scriptlets.mjs").write_text(src)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
                   check=True)
    path = "tools/build-ubo-scriptlets.mjs"
    moved = _patch(tmp_path, path, src.replace("/src/src/js/resources/scriptlets.js", "/src/src/js/scriptlets/all.js"))
    assert moved and rules.check(tmp_path, moved) == []
    other = _patch(tmp_path, path, src.replace("const mod", "let mod", 1))
    assert any("only the path" in r for r in rules.check(tmp_path, other))
    assert rules.allowed_path("tools/builder-anchor.py") and rules.allowed_path("tools/build-darkreader-lists.py")


def test_one_new_test_of_the_ais_may_be_added_never_a_changed_one(tmp_path):
    """The owner, 2026-12-01: the AIs never change or remove a test; they may add one that fails before their fix
    and passes after it (tools/automat-fix.py judge proves that)."""
    repo = _repo(tmp_path)
    (repo / "tests" / "test_ai_colours.py").write_text("def test_colours():\n    assert True\n")
    subprocess.run(["git", "-C", str(repo), "add", "-N", "tests/test_ai_colours.py"], check=True)
    added = subprocess.run(["git", "-C", str(repo), "diff"], capture_output=True, text=True).stdout
    subprocess.run(["git", "-C", str(repo), "rm", "-q", "--cached", "-f", "tests/test_ai_colours.py"], check=True)
    (repo / "tests" / "test_ai_colours.py").unlink()
    assert rules.check(repo, added) == []
    assert rules.check(repo, added.replace("tests/test_ai_colours.py", "tests/test_other.py"))   # another name
    assert rules.check(repo, added.replace("tests/test_ai_colours.py", "ike/new.py"))            # another file
    two = added + added.replace("test_ai_colours", "test_ai_other")
    assert any("more than one new test" in r for r in rules.check(repo, two))
    assert rules.allowed_path("tests/test_ai_colours.py")                       # once there: a test like any
    assert rules.allowed_path("tests/test_ai_colours.py", new=True) == ""


def test_the_ai_caller_creates_only_that_one_new_test(tmp_path):
    import pytest
    spec2 = importlib.util.spec_from_file_location("reserve_create", ROOT / "tools" / "autofix-reserve.py")
    reserve = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(reserve)
    repo = _repo(tmp_path)
    reserve.SIMPLE.update(on=True, youtube=False)
    try:
        done = reserve.apply_edits(repo, [{"file": "tests/test_ai_a.py", "create": "def test_a():\n    pass"}],
                                   [], False)
        assert done == ["tests/test_ai_a.py"] and (repo / "tests" / "test_ai_a.py").read_text().endswith("pass\n")
        assert "tests/test_ai_a.py" in reserve.diff_of(repo)                  # in the patch that is judged
        reserve.undo(repo, done)
        assert not (repo / "tests" / "test_ai_a.py").exists() and "test_ai_a" not in reserve.diff_of(repo)
        for bad in ("tests/test_a.py", "ike/a.py", "tests/conftest.py"):
            with pytest.raises(ValueError):
                reserve.apply_edits(repo, [{"file": bad, "create": "x = 1\n"}], [], False)
    finally:
        reserve.SIMPLE.update(on=False, youtube=False)


def test_the_last_provider_with_room_writes_instead_of_waiting_as_a_reviewer():
    """2026-12-02: Groq, Z.AI and OpenRouter had spent their day; Gemini still had its quota and was kept as the
    reviewer of a fix nobody else could write, until its own day ended unused. The owner: use everything we have.
    When nobody else can write a fix today the reserve does not hold; the fix waits for its review instead (never
    merged without it). While another provider can still write, the reserve holds as before."""
    spec2 = importlib.util.spec_from_file_location("quota_last", ROOT / "tools" / "ai-quota.py")
    quota = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(quota)
    budget = quota.Budget(quota.load_limits(), None, "automation/bench/python-p1",
                          available=["Antigravity", "Groq", "Z.AI", "OpenRouter"])
    budget.simple = True
    budget.priority_why = lambda *a, **k: ""
    budget.spent = lambda n: "" if n == "Antigravity" else "used up"
    assert budget.allows("Antigravity", 5000)[0]
    budget.spent = lambda n: "" if n in ("Antigravity", "Groq") else "used up"
    budget.reviewers_left = lambda author: []                       # Groq could write, not review: the reserve holds
    ok, why = budget.allows("Antigravity", 5000)
    assert not ok and quota.RESERVE_WHY in why
