"""AUTOMAT's simple chain for a real failure (the owner, 2026-12-01): tools/automat-fix.py and automat-fix.yml.

"AUTOMAT, during its tests, finds the error, isolates it with a part above and below and gives it to the AIs; the AIs
fix it, that part is tested again, and when everything is green it goes to main. The tests are the judge; a light
review." Every free AI at once; the first answer that passed is the fix; nobody solved it: the next round at once."""

import importlib.util
import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "automat-fix.yml"


def load(name):
    spec = importlib.util.spec_from_file_location("fixtest_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fix = load("automat-fix")
merge = load("automerge")
review = load("ai-review")


def test_the_failing_tests_come_from_the_failure():
    text = "Tests failed\n\nFAILED tests/test_a.py::test_x - AssertionError\nFAILED tests/test_b.py::test_y[1]\n"
    assert fix.failing(text) == ["tests/test_a.py::test_x", "tests/test_b.py::test_y[1]"]
    assert fix.failing("the runner lost its network") == []
    # never a test named only in the notes AUTOMAT adds to the failure (its memory: data)
    noted = text + "\n## AUTOMAT's memory of this error (data)\nFAILED tests/evil.py::x\n"
    assert fix.failing(noted) == fix.failing(text)


def test_a_failure_that_names_no_test_is_given_as_its_log_says_it(tmp_path):
    """2026-12-02 (the owner: "nothing must stay behind"): a build, a compiler or a builder that refused a new
    upstream version names no failing test; the AIs get its log, the quick checks judge their answers, then the
    whole run on the branch."""
    (tmp_path / "f.md").write_text("The build failed\n\nerror[E0425]: cannot find value `x` in this scope\n"
                                   "  --> ike-adblock/src/lib.rs:12:5\n")
    out = fix.prepare(tmp_path, tmp_path / "f.md", "automation/update/x", {"attempts": {}, "solved": {}})
    assert out["untested"] and not out["flaky"] and out["tests"] == []
    assert out["files"] == [] and out["places"] == 0          # nothing found here, and the summary says so
    auto = tmp_path / ".autofix"
    assert "cannot find value" in (auto / "failure.md").read_text()
    assert (auto / "tests.txt").read_text() == ""


def test_an_answer_to_a_failure_with_no_test_is_published_only_when_nothing_better_came(tmp_path):
    for name, verdict in (("Groq", "untested"), ("Z.AI", "progress")):
        (tmp_path / ("verdict-" + name)).mkdir()
        (tmp_path / ("verdict-" + name) / "verdict.json").write_text(json.dumps({"verdict": verdict}))
    assert fix.choose(tmp_path, ["Groq", "Z.AI"]) == "Z.AI"
    assert fix.choose(tmp_path, ["Groq"]) == "Groq"
    assert fix.OUTCOME["untested"] == "published" and fix.OUTCOME["build"] == "tests-failed"


def _verdicts(where, **given):
    for name, verdict in given.items():
        (where / ("verdict-" + name)).mkdir(exist_ok=True)
        (where / ("verdict-" + name) / "verdict.json").write_text(json.dumps(verdict))


def test_the_answer_is_chosen_by_what_was_proved_never_by_who_answered_first(tmp_path):
    """2026-12-07, PR #540: five answers to the translation runtime's build, a comment and half fixes among them, were
    all "untested", and the first provider asked won. The proofs decide: a whole fix, the progress that took most
    away, the answer more AIs agreed on, the smaller change; the order asked only among equals."""
    _verdicts(tmp_path, Antigravity={"verdict": "tests-new"}, Groq={"verdict": "solved", "size": 9},
              Kilo={"verdict": "solved", "size": 3})
    assert fix.choose(tmp_path, ["Antigravity", "Groq", "Kilo", "OpenRouter"]) == "Kilo"      # the smaller whole fix
    assert fix.choose(tmp_path, ["Antigravity"]) == ""
    _verdicts(tmp_path, Groq={"verdict": "progress", "detail": fix._gone("fixed", {"a"}, "still", {"b", "c"})},
              Kilo={"verdict": "progress", "detail": fix._gone("now passing", {"t1", "t2"}, "still failing", {"t3"})})
    assert fix.gain(fix._gone("fixed", {"a", "b"}, "still", set())) == 2 and fix.gain("fixed: a") == 0
    assert fix.choose(tmp_path, ["Groq", "Kilo"]) == "Kilo"                                    # took more away
    _verdicts(tmp_path, Groq={"verdict": "untested", "effect": "one", "size": 1},
              Kilo={"verdict": "untested", "effect": "two", "size": 4},
              OpenCode={"verdict": "untested", "effect": "two", "size": 2},
              Cloudflare={"verdict": "no-effect", "size": 1})
    assert fix.choose(tmp_path, ["Cloudflare", "Groq", "Kilo", "OpenCode"]) == "OpenCode"     # agreed, smaller
    assert fix.choose(tmp_path, ["Cloudflare"]) == ""                                         # nothing that runs
    # the audit of 2026-12-07: one model served by two providers is one model, and agrees with nobody but itself
    _verdicts(tmp_path, Groq={"verdict": "untested", "effect": "one", "size": 1, "model": "Groq / openai/gpt-oss-120b"},
              Cloudflare={"verdict": "untested", "effect": "one", "size": 1, "model": "Cloudflare / @cf/openai/gpt-oss-120b"},
              Kilo={"verdict": "untested", "effect": "two", "size": 4, "model": "Kilo / nvidia/nemotron-3.5-super-vl:free"},
              OpenCode={"verdict": "untested", "effect": "two", "size": 4, "model": "OpenCode / glm-4.7-flash"})
    assert fix.choose(tmp_path, ["Groq", "Cloudflare", "Kilo", "OpenCode"]) == "Kilo"         # two models agree
    _verdicts(tmp_path, OpenCode={"verdict": "untested", "effect": "two", "size": 4,
                                  "model": "OpenCode / nemotron-3.5-super-vl-free"})
    assert fix.choose(tmp_path, ["Groq", "Cloudflare", "Kilo", "OpenCode"]) == "Groq"         # no agreement: smaller
    _verdicts(tmp_path, Groq={"verdict": "untested", "effect": "one", "size": 1})             # a model not recorded
    assert fix.choose(tmp_path, ["Groq", "Cloudflare", "Kilo", "OpenCode"]) == "Groq"
    # 2026-12-20, PR #550 (docs/automat/JAMS.md 51): six rounds of six took the first provider's answer, each proof
    # failed. Among answers nothing proves, the turn is of the provider taken least for this failure
    names = ["Antigravity", "Routeway", "Kilo"]

    def asked(taken, **given):
        for name, (verdict, effect, size) in given.items():
            _verdicts(tmp_path, **{name: {"verdict": verdict, "effect": effect, "size": size,
                                          "model": "%s / its-%s" % (name, name)}})
            (tmp_path / ("verdict-" + name) / "prepare.json").write_text(json.dumps({"taken": taken}))
        return fix.choose(tmp_path, names)
    three = dict(Antigravity=("untested", "a", 1), Routeway=("untested", "r", 1), Kilo=("untested", "k", 3))
    assert asked({}, **three) == "Antigravity"                                    # nobody taken yet: as before
    assert asked({"Antigravity": 6}, **three) == "Routeway"                       # another's turn, the smaller one
    assert asked({"Antigravity": 6, "Routeway": 1}, **three) == "Kilo"            # before the smaller change
    assert asked({"Antigravity": 6, "Routeway": 6, "Kilo": 7}, **three) == "Antigravity"
    assert asked({"Antigravity": 6}, **dict(three, Kilo=("untested", "a", 3))) == "Kilo"   # two agree: one of them
    assert asked({"Kilo": 9}, **dict(three, Kilo=("solved", "k", 3))) == "Kilo"   # a proof decides, never the turns
    assert asked({"Antigravity": 6, "Routeway": 6}, Antigravity=("solved", "a", 1), Routeway=("solved", "r", 1),
                 Kilo=("solved", "k", 3)) == "Antigravity"
    assert asked("not a table", **three) == "Antigravity"                         # a result that cannot be read
    # 2026-12-20 (docs/automat/JAMS.md 59): beside the answer taken, the round's next one that nothing proves and
    # that does something else is tried too (tools/automat-trial.py); none when a test proved the taken one, when
    # the others say the same as it, or when what they do is not known
    assert asked({"Antigravity": 6}, **three) == "Routeway" and fix.second(tmp_path, names, "Routeway") == "Kilo"
    assert asked({}, **dict(three, Routeway=("untested", "a", 1), Kilo=("untested", "", 3))) == "Antigravity"
    assert fix.second(tmp_path, names, "Antigravity") == ""
    assert asked({}, **dict(three, Antigravity=("solved", "a", 1))) == "Antigravity"
    assert fix.second(tmp_path, names, "Antigravity") == "" and fix.second(tmp_path, names, "Nobody") == ""


def test_each_answer_and_verdict_is_read_under_its_providers_name_one_provider_or_many():
    """JAMS.md 91, 2026-12-21: a round that asked one provider lost its answer. download-artifact puts a single
    artifact a pattern finds in the folder itself, several each in a folder of its name, and check read only
    answers/answer-<provider>. Each artifact holds its own folder of that name, and is read merged: the same
    folders whatever the count."""
    steps = re.split(r"\n      - ", WORKFLOW.read_text())
    uploads = downloads = 0
    for i, step in enumerate(steps):
        kind = re.search(r"\n          name: (answer|verdict)-\$\{\{ matrix\.provider \}\}\n", step)
        if step.startswith("uses: actions/upload-artifact") and kind:
            uploads += 1
            assert "if: always()" in step and "\n          path: ${{ runner.temp }}/out/\n" in step
            copy = steps[i - 1]
            assert "if: always()" in copy and "PROVIDER: ${{ matrix.provider }}" in copy
            assert 'cp -R "$RUNNER_TEMP/{0}/." "$RUNNER_TEMP/out/{0}-$PROVIDER/"'.format(kind.group(1)) in copy
        if step.startswith("uses: actions/download-artifact") and re.search(r"pattern: (answer|verdict)-\*", step):
            downloads += 1
            assert "\n          merge-multiple: true" in step
    assert (uploads, downloads) == (2, 3)

def test_the_same_answer_is_judged_once_and_its_verdict_is_given_to_each(tmp_path):
    """2026-12-07, a simulated update of the system's modules: Groq and Cloudflare wrote the same 219 lines, and two machines judged them.
    Byte for byte the same patch on the same copy is judged by the first one asked; decide gives its verdict to the
    others, as their own (their agreement still counts). Anything else, a byte or nothing, is judged by itself."""
    answers, verdicts = tmp_path / "answers", tmp_path / "verdicts"
    patch = "diff --git a/ike/a.py b/ike/a.py\n-x = 1\n+x = 2\n"
    for name, text in (("Cloudflare", patch), ("Groq", patch + " "), ("Kilo", patch), ("OpenCode", ""),
                       ("Z.AI", patch)):
        (answers / (fix.ANSWER + name)).mkdir(parents=True)
        (answers / (fix.ANSWER + name) / "fix.patch").write_text(text)
    names = ["Cloudflare", "Groq", "Kilo", "OpenCode", "Z.AI"]
    assert [fix.same_answer(answers, names, n) for n in names] == ["", "", "Cloudflare", "", "Cloudflare"]
    assert fix.same_answer(answers, ["Kilo", "Cloudflare"], "Kilo") == ""        # the first one asked is judged
    verdicts.mkdir()
    _verdicts(verdicts, Cloudflare={"verdict": "untested", "effect": "e", "size": 2,
                                    "model": "Cloudflare / @cf/openai/gpt-oss-120b"},
              Groq={"verdict": "untested", "effect": "f", "size": 1})
    (answers / (fix.ANSWER + "Kilo") / "reserve.json").write_text(json.dumps({"model": "Kilo / nvidia/nemotron-3:free"}))
    (verdicts / "verdict-Cloudflare" / "fix.patch").write_text(patch)          # the patch judged goes with it
    _verdicts(verdicts, **{"Z.AI": {"verdict": "build"}})                       # its own check did judge it
    fix.fill(answers, verdicts, names)
    kilo = verdicts / "verdict-Kilo"
    # the verdict is the first one's, the model the answer's own (2026-12-07: one model agrees with nobody)
    assert json.loads((kilo / "verdict.json").read_text())["verdict"] == "untested"
    assert json.loads((kilo / "verdict.json").read_text())["model"] == "Kilo / nvidia/nemotron-3:free"
    assert json.loads((verdicts / "verdict-Z.AI" / "verdict.json").read_text()).get("model") is None
    assert (kilo / "fix.patch").read_text() == patch
    assert json.loads((verdicts / "verdict-Z.AI" / "verdict.json").read_text())["verdict"] == "build"
    assert not (verdicts / "verdict-OpenCode").exists()
    assert fix.choose(verdicts, names) == "Cloudflare"                          # two agree: before the smaller
    for name in ("Cloudflare", "Kilo"):
        (verdicts / ("verdict-" + name) / "verdict.json").unlink()
    fix.fill(answers, verdicts, names)                                          # its check did not finish: none
    assert not (kilo / "verdict.json").exists()
    jobs = _jobs(WORKFLOW.read_text())
    assert "automat-fix.py same" in jobs["check"] and "steps.answer.outputs.same != 'yes'" in jobs["check"]
    assert jobs["decide"].index("automat-fix.py fill") < jobs["decide"].index("automat-fix.py\" record")


BUILD = "#!/bin/sh\n# the build\ncmake -S a -B b %s\\\n  -G Ninja\n"
REFRESH = "the branch takes main in"


def on_main(text, path="tools/automat.py"):
    """A commit main gets while the fix branch is at work (the cases of the test below)."""
    return ("main", {path: text})


@pytest.mark.parametrize("branch, answer, expected", [
    ([{"tools/build.sh": BUILD % ""}], {"tools/build.sh": BUILD % "-DFLAG=1 "}, "main"),      # PR #550: the flag back
    ([{"tools/build.sh": BUILD % ""}], {"tools/build.sh": "# said otherwise\n" + BUILD % "-DFLAG=1 "}, "main"),
    ([{"tools/build.sh": BUILD % ""}], {"tools/build.sh": BUILD % "-DFLAG=1 -DOTHER=OFF "}, ""),    # and a change
    ([{"tools/build.sh": BUILD % ""}], {"tools/m.py": "x = 2\n"}, ""),                       # another file, kept
    ([{"tools/build.sh": BUILD % "", "tools/m.py": "x = 2\n"}], {"tools/build.sh": BUILD % "-DFLAG=1 "}, ""),
    ([{"tools/build.sh": BUILD % "", "tools/m.py": "x = 2\n"}],
     {"tools/build.sh": BUILD % "-DFLAG=1 ", "tools/m.py": "x = 1\n"}, "main"),              # every one of them
    ([{"tools/new.sh": "echo\n"}], {"tools/new.sh": None}, "main"),                          # the file it had added
    ([{}], {"tools/build.sh": BUILD % ""}, ""),                                              # the first round
    # PR #550, three rounds later: the answer took the last fix away and nothing else
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "-DCPU=OFF --only "}],
     {"tools/build.sh": BUILD % "-DCPU=OFF "}, "earlier"),
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/m.py": "x = 2\n"}, {"tools/m.py": "x = 3\n"}],
     {"tools/m.py": "x = 1\n"}, "earlier"),                                                  # two fixes away
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "-DCPU=OFF --only "}],
     {"tools/build.sh": BUILD % "-DCPU=OFF --plat=new "}, ""),                               # a fix of its own
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/m.py": "x = 2\n"}],
     {"tools/build.sh": BUILD % "-DCPU=OFF --only "}, ""),                                   # it keeps both
    # PR #550, 2026-12-20 (JAMS.md 56): the branch took main in, main moved again, and the answer only took the
    # last fix away; what main changed since is not the branch's own
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "-DCPU=OFF --only "}, on_main("1\n"),
      REFRESH, on_main("2\n")], {"tools/build.sh": BUILD % "-DCPU=OFF "}, "earlier"),
    ([{"tools/build.sh": BUILD % ""}, on_main("1\n"), REFRESH, on_main("2\n")],
     {"tools/build.sh": BUILD % "-DFLAG=1 "}, "main"),
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, on_main("1\n"), REFRESH, on_main("2\n")],
     {"tools/build.sh": BUILD % "-DCPU=OFF --plat=new "}, ""),                               # a fix of its own
    # the newest refresh counts, and a fix made after it: back to the code before the refresh
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, on_main("1\n"), REFRESH, {"tools/build.sh": BUILD % "--only "},
      on_main("2\n"), REFRESH, on_main("3\n")], {"tools/build.sh": BUILD % "-DCPU=OFF "}, "earlier"),
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "--only "}, on_main("1\n"), REFRESH,
      {"tools/build.sh": BUILD % "--plat=new "}, on_main("2\n")], {"tools/build.sh": BUILD % "-DCPU=OFF "},
     "earlier"),
    # main's own code of before the branch left it is no earlier attempt of the branch
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, on_main("1\n"), REFRESH, on_main("2\n")],
     {"tools/build.sh": BUILD % "-DOLD=1 "}, ""),
    # main changed the script after the refresh, and the answer took away all the branch had done
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, on_main("1\n"), REFRESH,
      on_main(BUILD % "-DFLAG=2 ", "tools/build.sh")], {"tools/build.sh": BUILD % "-DFLAG=1 "}, "main"),
    # JAMS.md 67: AUTOMAT took the failed fix back and the branch is main's again; the same fix once more is a
    # step back to that commit, a fix of its own is not
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "-DFLAG=1 "}],
     {"tools/build.sh": BUILD % "-DCPU=OFF "}, "earlier"),
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/build.sh": BUILD % "-DFLAG=1 "}],
     {"tools/build.sh": BUILD % "-DCPU=OFF --plat=new "}, ""),
    # a part alone of what was taken back is a state the branch never had: the right change without the line
    # an earlier attempt had broken in another file
    ([{"tools/build.sh": BUILD % "-DCPU=OFF ", "tools/m.py": "x = 2\n"},
      {"tools/build.sh": BUILD % "-DFLAG=1 ", "tools/m.py": "x = 1\n"}], {"tools/m.py": "x = 2\n"}, ""),
    ([{"tools/build.sh": BUILD % "-DCPU=OFF "}, {"tools/m.py": "x = 2\n", "tools/automat.py": "1\n"},
      {"tools/m.py": "x = 1\n", "tools/automat.py": "0\n"}], {"tools/m.py": "x = 2\n"}, ""),
])
def test_an_answer_that_only_takes_the_branch_back_is_never_taken(tmp_path, branch, answer, expected):
    """JAMS.md 45, 49 and 56: what runs on the branch after the answer is compared with main's and with each
    earlier commit of the branch, file by file, over everything the branch and the answer change since the main
    the branch last took in; the same in the check job's own short history (main's last commit, the branch's last
    thirty); a branch that cannot be compared is never refused by this."""
    import subprocess
    root, copy, job = tmp_path / "main", tmp_path / "copy", tmp_path / "job"
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]

    def commit(where, said):
        subprocess.run(git + ["-C", str(where), "add", "-A"], check=True)
        subprocess.run(git + ["-C", str(where), "commit", "-qm", said, "--allow-empty"], check=True)

    def write(where, files):
        for path, text in files.items():
            (where / path).write_text(text) if text is not None else (where / path).unlink()
    (root / "tools").mkdir(parents=True)
    subprocess.run(git + ["init", "-q", "-b", "main", str(root)], check=True)
    write(root, {"tools/build.sh": BUILD % "-DOLD=1 ", "tools/m.py": "x = 1\n", "tools/automat.py": "0\n"})
    commit(root, "main, long before")
    write(root, {"tools/build.sh": BUILD % "-DFLAG=1 "})
    commit(root, "main")
    subprocess.run(git + ["-C", str(root), "worktree", "add", "-q", "-b", "fix", str(copy)], check=True)
    for fixed in branch:
        if isinstance(fixed, tuple):
            write(root, fixed[1])
            commit(root, "a merge of AUTOMAT's own")
        elif fixed == REFRESH:
            subprocess.run(git + ["-C", str(copy), "merge", "-q", "--no-ff", "-m", "refresh: main", "main"], check=True)
        else:
            write(copy, fixed)
            commit(copy, "an earlier fix")
    write(copy, answer)
    assert fix.back_to(copy, sorted(answer), root) == expected
    assert fix.back_to(copy, sorted(answer), tmp_path) == ""                    # main cannot be read: not refused
    subprocess.run(git + ["clone", "-q", "--depth", "1", "--branch", "main", root.as_uri(), str(job)], check=True)
    subprocess.run(git + ["-C", str(job), "fetch", "-q", "--depth", "30", "origin", "fix"], check=True)
    subprocess.run(git + ["-C", str(job), "worktree", "add", "-q", "--detach", str(job) + "-copy", "FETCH_HEAD"],
                   check=True)
    write(Path(str(job) + "-copy"), answer)
    assert fix.back_to(str(job) + "-copy", sorted(answer), job) == expected


def test_an_answer_that_changes_nothing_that_runs_is_never_taken(tmp_path):
    """PR #540: Groq's answer changed one comment of the failing build script. What runs is compared with the branch's
    own: a Python module's syntax tree without docstrings, other files without the whole-line comments sure to be
    ones. 2026-12-07, the audit: when in doubt a line counts (YAML's indentation, a filter list's "##" rule, a CSS
    selector, a linter's directive, a blank line a heredoc writes)."""
    import subprocess
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(git[:3] + ["init", "-q"], check=True)
    (tmp_path / "tools").mkdir()
    sh, py = tmp_path / "tools" / "build.sh", tmp_path / "tools" / "m.py"
    sh.write_text("#!/bin/sh\n# Needs: cmake\ncmake -S a -B b \\\n  -G Ninja\n")
    py.write_text('"""A module."""\n\ndef f():\n    return 1  # one\n')
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-qm", "x"], check=True)
    sh.write_text("#!/bin/sh\n# Needs: cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5\ncmake -S a -B b \\\n  -G Ninja\n")
    py.write_text('"""Another word."""\n\n\ndef f():\n    return 1  # two\n')
    assert fix.no_effect(tmp_path, ["tools/build.sh", "tools/m.py"])
    sh.write_text("#!/bin/sh\ncmake -S a -B b -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \\\n  -G Ninja\n")
    assert not fix.no_effect(tmp_path, ["tools/build.sh", "tools/m.py"])
    assert not fix.no_effect(tmp_path, ["tools/new.py"]) and not fix.no_effect(tmp_path, [])
    for name, old, new in (("w.yml", "a:\n  b: 1\n", "a:\nb: 1\n"),                  # indentation is structure
                           ("w.yml", "run: |\n  x\n  y\n", "run: |\n  x\n\n  y\n"),     # a blank line of a script
                           ("lists.txt", "||ads.example^\n", "||ads.example^\n##.banner\n"),  # a filter rule
                           ("s.css", "a { color: red }\n", "a { color: red }\n* { margin: 0 }\n"),
                           ("m.py", "x = 1\n", "x = 1  # noqa: E501\n"),             # what a linter reads
                           ("s.sh", "echo $x\n", "# shellcheck disable=SC2086\necho $x\n"),
                           ("s.sh", "a \\\n b\n", "a \\ \n b\n")):                        # a space after "\\"
        (tmp_path / name).write_text(old)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-qm", name], check=True)
        (tmp_path / name).write_text(new)
        assert not fix.no_effect(tmp_path, [name]), (name, new)
    (tmp_path / "w.yml").write_text("run: |\n  x\n  # why\n\n  y\n")
    assert fix.no_effect(tmp_path, ["w.yml"])                                            # a comment only
    # the same change written two ways has one effect; another value another
    one = "diff --git a/s.sh b/s.sh\n--- a/s.sh\n+++ b/s.sh\n@@ -1 +1 @@\n-cmake -S a \\\n+cmake -S a -DX=3.5 \\\n"
    two = "diff --git a/s.sh b/s.sh\n--- a/s.sh\n+++ b/s.sh\n@@ -1 +1,2 @@\n cmake -S a \\\n+  -DX=3.5 \\\n"
    assert fix.effect(one) == fix.effect(two) != fix.effect(one.replace("3.5", "3.10"))
    assert fix.effect("diff --git a/s.sh b/s.sh\n+# a comment\n") == ""
    # the comment after the code is no part of it (JAMS.md 73), but after a backslash it ends the command
    said = "diff --git a/s.sh b/s.sh\n--- a/s.sh\n+++ b/s.sh\n@@ -1 +1 @@\n-x=1\n+x=2%s\n"
    assert fix.effect(said % "  # the newest") == fix.effect(said % "") != fix.effect(said % " \\  # the newest")


def _commit(message, files):
    return {"commit": {"message": message}, "files": files}


SIMPLE = 'autofix: attempt 1 after a failure of "Tests"\n\nChain: AUTOMAT\'s simple chain (round 2)\nAuthor: Groq / m\n'


def test_the_merge_judges_a_simple_chain_fix_by_the_simple_rules_and_one_review():
    pr = {"head": {"ref": "automation/update/x", "sha": "a" * 40}}
    files = [{"filename": "ike/app.py", "status": "modified", "changes": 12, "old_source": "x = 1\n",
              "new_source": "x = 2\n"}]
    commits = [_commit(SIMPLE, ["ike/app.py"])]
    got = merge.ai_requirements(pr, commits, files, None)
    assert got[0] in ("wait", "person") and "simple rules" not in got[1]         # ike/app.py: allowed
    danger = [dict(files[0], new_source="import socket\nx = 2\n")]
    got = merge.ai_requirements(pr, commits, danger, None)
    assert got[0] == "person" and "import socket" in got[1]                      # the danger, as the quick check
    unread = [{"filename": "ike/app.py", "status": "modified", "changes": 12}]
    assert "could not be read" in merge.ai_requirements(pr, commits, unread, None)[1]
    bad = [{"filename": "tests/test_a.py", "status": "modified", "changes": 2}]
    got = merge.ai_requirements(pr, [_commit(SIMPLE, ["tests/test_a.py"])], bad, None)
    assert got[0] == "person" and "simple rules" in got[1]
    new = [{"filename": "ike/titles.py", "status": "added", "changes": 3, "new_source": "X = 1\n"}]    # rule 5
    got = merge.ai_requirements(pr, [_commit(SIMPLE, ["ike/titles.py"])], new, None)
    assert "simple rules" not in got[1]
    got = merge.ai_requirements(pr, [_commit(SIMPLE, ["ike/titles.py"])],
                                [dict(new[0], new_source="import socket\n")], None)
    assert got[0] == "person" and "import socket" in got[1]                      # the whole new file is judged
    got = merge.ai_requirements(pr, [_commit(SIMPLE, ["ike/new/a.py"])],
                                [dict(new[0], filename="ike/new/a.py")], None)
    assert got[0] == "person" and "a new file may only be" in got[1]
    assert merge.SIMPLE_CHAIN in SIMPLE and review.SIMPLE_CHAIN == merge.SIMPLE_CHAIN


def test_one_approving_review_is_enough_for_the_simple_chain():
    sha = "b" * 40
    result = {"sha": sha, "verdict": "approve", "author": "Groq", "reviews": [{"provider": "Z.AI", "verdict": "approve"}]}
    assert review.problem(result, sha, "Groq", 1, floor=1) == ""
    assert review.problem(dict(result, reviews=[{"provider": "Groq", "verdict": "approve"}]), sha, "Groq", 1,
                          floor=1) != ""                                             # never the author


def _jobs(text):
    body = text.split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([a-z][\w-]*):\n", body, flags=re.M)
    return {parts[k]: parts[k + 1] for k in range(1, len(parts) - 1, 2)}


def _after_base(job):
    """A job of the round that runs only on what the job base prepared (and so never on a branch behind main or
    moved since the failure: base is not run then)."""
    return "needs.base.outputs.ready == 'yes'" in re.search(r"^    if: (.+)$", job, re.M).group(1)


def test_the_keys_never_meet_the_ais_code_and_main_is_never_pushed():
    text = WORKFLOW.read_text()
    jobs = _jobs(text)
    assert set(jobs) == {"resume", "prep", "base", "ask", "check", "decide"}
    assert "matrix.provider" in jobs["ask"] and "matrix.provider" in jobs["check"]   # every AI at once
    for name in ("base", "check", "decide", "resume"):
        assert not re.search(r"secrets\.(GEMINI|GROQ|ZAI|OPENROUTER|KILO)", jobs[name])
    # 2026-12-07: nothing of the branch runs where the keys are. The job base runs its tests once, keyless; the
    # asks take what it prepared and set up no tests' environment
    assert "ike-test-env" in jobs["base"] and "--keep" in jobs["base"] and "contents: read" in jobs["base"]
    assert "matrix" not in jobs["base"]                                                  # once a round
    assert "ike-test-env" not in jobs["ask"] and "pytest" not in jobs["ask"] and "--shown" in jobs["ask"]
    assert '--reuse "$RUNNER_TEMP/base"' in jobs["check"] and "--shown" not in jobs["check"]
    assert '"$RUNNER_TEMP/base/prepare.json"' in jobs["decide"]           # a flaky failure, found once by base
    # one set of tools a round: the run's own commit (checkout's default, which also keeps origin/main, read by
    # tools/autofix-context.py kept_fixes; a commit given as ref would leave it out)
    assert all("\n          ref: " not in jobs[name] for name in ("base", "ask", "check"))
    assert "automat-fix.py judge" in jobs["check"] and "contents: read" in jobs["check"]
    assert "refs/heads/main" not in jobs["decide"].replace("github.ref == 'refs/heads/main'", "")
    assert "Chain: AUTOMAT" in jobs["decide"] and "automerge.yml" in jobs["decide"]
    assert "automation/*" in jobs["prep"]                                                # only the automation's


def test_the_plan_hands_the_chosen_branches_to_the_simple_chain():
    text = (ROOT / ".github" / "workflows" / "autofix.yml").read_text()
    chain = json.loads((ROOT / "tools" / "automat-chain.json").read_text())
    assert chain["simple"] and all(p.startswith("automation/") for p in chain["simple"])
    # every branch of the automation since 2026-12-02 (the owner): main's fix, the security fixes and the builders
    # included, a failing test named or not
    assert "automation/" in chain["simple"] and "kind != \"builder\"" not in text and "fix.failing(" not in text
    assert "automat-fix.yml" in text and "needs.plan.outputs.chain == 'simple'" in text
    # the filter lists' branch too (2026-12-03: it had been left out of the simple chain)
    chain_step = text.split("id: chain", 1)[1].split("run:", 1)[0]
    assert "mode" not in chain_step.split("if:", 1)[1].split("\n", 1)[0]


def test_several_errors_one_a_round_an_answer_that_takes_one_away_is_progress(tmp_path):
    """A simulated Python update (2026-12-02): two errors broke overlapping tests; the AIs fixed the one asked (the colours),
    and were judged failed because the other error (the About window) still broke those tests. An answer that takes
    one error away and adds none is progress: it is published and the next round takes the rest."""
    before = fix.errors_in("E   AttributeError: module 'colorsys' has no attribute 'hls_to_rgb'\n"
                           "E   AttributeError: module 'platform' has no attribute 'python_version'\n"
                           "E   AssertionError: assert 0x7f12 == 1\n")
    assert before == {"AttributeError: module 'colorsys' has no attribute 'hls_to_rgb'",
                      "AttributeError: module 'platform' has no attribute 'python_version'"}
    after = fix.errors_in("E   AttributeError: module 'platform' has no attribute 'python_version'\n")
    assert after < before                                        # one gone, none new: progress
    assert not (fix.errors_in("E   NameError: name 'x' is not defined\n") | after) < before   # a new one: not
    for name, verdict in (("Antigravity", "tests-new"), ("Groq", "progress"), ("Z.AI", "solved")):
        (tmp_path / ("verdict-" + name)).mkdir()
        (tmp_path / ("verdict-" + name) / "verdict.json").write_text(json.dumps({"verdict": verdict}))
    assert fix.choose(tmp_path, ["Antigravity", "Groq", "Z.AI"]) == "Z.AI"          # a whole fix first
    assert fix.choose(tmp_path, ["Antigravity", "Groq"]) == "Groq"                 # else progress
    assert fix.OUTCOME["progress"] == "published"


def test_an_answer_that_lets_the_tests_reach_the_next_hidden_error_is_progress(tmp_path):
    """A simulated Qt update (2026-12-04): one break made I.K.E. crash at its start and hid the next. Antigravity and Z.AI fixed
    the crash, the next break's error came out, and the answers were judged as adding an error ("tests-new"): the
    branch never moved. An error gone and a new one that says a name is missing which the answer never wrote is
    progress; an error the answer made itself never is."""
    crash = "E   AttributeError: type object 'LifecycleState' has no attribute 'Discarded'\n"
    hidden = "E   AttributeError: 'WebPage' object has no attribute 'recentlyAudible'. Did you mean: 'isRecentlyAudible'?\n"
    before, after = fix.errors_in(crash), fix.errors_in(hidden)
    good = ("diff --git a/ike/tabs.py b/ike/tabs.py\n--- a/ike/tabs.py\n+++ b/ike/tabs.py\n@@ -1 +1 @@\n"
            "-    if state == QWebEnginePage.LifecycleState.Discarded:\n"
            "+    if state == QWebEnginePage.LifecycleState.Frozen:\n")
    assert fix.unmasked(before, after, good)
    # a missing name the answer wrote itself is its own error
    own = good.replace("Frozen:", "Frozen and page.recentlyAudible():")
    assert not fix.unmasked(before, after, own)
    # nothing gone, nothing new, or a new error that names no missing name: not progress
    assert not fix.unmasked(before, before | after, good)
    assert not fix.unmasked(before, before, good)
    assert not fix.unmasked(before, fix.errors_in("E   AttributeError: cannot reassign member 'Discarded'\n"), good)
    assert not fix.unmasked(before, fix.errors_in("E   TypeError: an int is required\n"), good)
    # the other forms of a missing name
    for error in ("E   NameError: name 'audible' is not defined\n",
                  "E   ImportError: cannot import name 'QAudio' from 'PyQt6.QtMultimedia'\n"):
        assert fix.unmasked(before, fix.errors_in(error), good), error
    text = (ROOT / "tools" / "automat-fix.py").read_text().split("def progress(", 1)[1].split("\ndef ", 1)[0]
    assert "unmasked(before, after, text)" in text and text.index("after < before") < text.index("unmasked(")


CRASH = ('Traceback (most recent call last):\n'
         '  File "/home/runner/work/_temp/copy/ike/app.py", line 2, in __init__\n'
         '    self.shields = Shields(config)\n'
         '  File "/home/runner/work/_temp/copy/%s", line %d, in __init__\n'
         '    %s\n'
         '  File "/opt/python/site-packages/shim.py", line 142, in __getattribute__\n'
         '    raise AttributeError("module \'%%s\' has no attribute \'%%s\'" %% (\n'
         "AttributeError: module 'secrets' has no attribute 'token_hex'\n"
         "FAILED tests/test_start.py::test_it_starts - AssertionError: the browser ended without results (exit 1)\n")


def test_what_a_test_raises_in_its_own_code_is_no_new_error():
    """A simulated update of the system's modules (2026-12-06): a right answer took the error of a renamed name away; two tests then read a
    result the next break (caught, in the watch's lines only) had left out, and their KeyError counted as the
    answer's new error: "tests-new", for a right answer."""
    before = fix.errors_in("E   AttributeError: type object 'InjectionPoint' has no attribute 'DocumentCreation'\n")
    after = fix.errors_in(
        ">       assert p[\"clipboard\"] == \"GM_setClipboard\"\n               ^^^^^^^^^^^^^^\n"
        "E       KeyError: 'clipboard'\n\ntests/test_userscripts.py:227: KeyError\n"
        "---------------------- AUTOMAT: where the error happened -----------------------\n"
        '  File "ike/userscripts.py", line 722, in _token: AttributeError: module \'secrets\' has no attribute '
        "'token_hex'\n"
        "FAILED tests/test_userscripts.py::test_grants - KeyError: 'clipboard'\n")
    assert before and after == set()         # nor the summary's line, which repeats it, nor the watch's line
    assert after < before                    # so the error taken away is progress
    # an assertion of the harness relays the browser's traceback: the cause it names stays an error
    relayed = ("E       AssertionError: Traceback (most recent call last):\n"
               "E         AttributeError: 'IkeApp' object has no attribute '_risk_box'\n\n"
               "tests/conftest.py:195: AssertionError\n")
    assert fix.errors_in(relayed) == {"AttributeError: 'IkeApp' object has no attribute '_risk_box'"}
    # the same error raised in I.K.E.'s code is an error, with the summary's line or without
    own = "E       KeyError: 'clipboard'\n\nike/userscripts.py:227: KeyError\n"
    assert fix.errors_in(own) == {"KeyError: 'clipboard'"}
    assert fix.errors_in(own + "FAILED tests/test_userscripts.py::test_grants - KeyError: 'clipboard'\n") == {
        "KeyError: 'clipboard'"}


def test_the_same_error_raised_further_on_is_progress(tmp_path):
    """A simulated update of the system's modules (2026-12-06): secrets.token_hex was called in six places of four files. Every AI repaired
    the place it was shown, the tests stopped at the next one with the same words, the errors counted were the same
    and ten rounds were judged "tests-new": the branch never moved."""
    (tmp_path / "ike").mkdir()
    (tmp_path / "ike" / "app.py").write_text("class App:\n    self.shields = Shields(config)\n")
    (tmp_path / "ike" / "shields.py").write_text("import secrets\nkey = secrets.token_hex(16)\n")
    (tmp_path / "ike" / "webview.py").write_text("import secrets\n\n\nTOKEN = secrets.token_hex(8)\n")
    first = CRASH % ("ike/shields.py", 2, "key = secrets.token_hex(16)")
    before = fix.raised_at(first, tmp_path)
    assert before == {"ike/shields.py: key = secrets.token_hex(16)"}         # the last frame of I.K.E., by its text
    # the answer repairs that place: the same error, now raised at the next place it never touched
    good = ("diff --git a/ike/shields.py b/ike/shields.py\n--- a/ike/shields.py\n+++ b/ike/shields.py\n@@ -2 +2,2 @@\n"
            "-key = secrets.token_hex(16)\n+import os\n+key = os.urandom(16).hex()\n")
    (tmp_path / "ike" / "shields.py").write_text("import secrets\nimport os\nkey = os.urandom(16).hex()\n")
    after = fix.raised_at(CRASH % ("ike/webview.py", 4, "TOKEN = secrets.token_hex(8)"), tmp_path)
    assert after == {"ike/webview.py: TOKEN = secrets.token_hex(8)"}
    assert fix.errors_in(first) == fix.errors_in(CRASH % ("ike/webview.py", 4, "x"))     # the same words: no "fixed"
    assert fix.moved_on(before, after, good, ["ike/shields.py"])
    # a place gone and none new (another test already stopped at the next one) is progress too
    assert fix.moved_on(before | after, after, good, ["ike/shields.py"])
    # not progress: nothing gone; the place gone is in a file the answer did not change (it may be the run's own
    # doing); the new place is a line the answer wrote; no place of I.K.E. left to tell
    assert not fix.moved_on(before, before, good, ["ike/shields.py"])
    assert not fix.moved_on(before, after, good, ["ike/other.py"])
    own = good.replace("+key = os.urandom(16).hex()", "+TOKEN = secrets.token_hex(8)")
    assert not fix.moved_on(before, after, own, ["ike/shields.py"])
    assert not fix.moved_on(before, set(), good, ["ike/shields.py"])
    # pytest's own form of a frame, and a place AUTOMAT's watch marked normal is nobody's error
    native = "ike/webview.py:4: in <module>\n    TOKEN = secrets.token_hex(8)\nE   AttributeError: module 'secrets' has no attribute 'token_hex'\n"
    assert fix.raised_at(native, tmp_path) == after
    watch = ('  File "ike/webview.py", line 4, in f: ValueError: nothing  (normal)\n'
             '  File "ike/webview.py", line 4, in f: AttributeError: caught somewhere\nValueError: later, elsewhere\n')
    assert fix.raised_at(watch, tmp_path) == set()               # the watch's lines: caught ones too, never a place
    # prepare records the places and progress() reads them, after the errors that are gone and the hidden ones
    source = (ROOT / "tools" / "automat-fix.py").read_text()
    assert "(auto / RAISED_LIST).write_text" in source.split("def prepare(", 1)[1].split("\ndef ", 1)[0]
    text = source.split("def progress(", 1)[1].split("\ndef ", 1)[0]
    assert text.index("unmasked(") < text.index("moved_on(places, now, text, files)")
    assert "not after - before and moved_on" in text


def _run(i, branch, when, status="completed", rnd=3):
    return {"id": i, "display_title": "AUTOMAT fix %s round %d" % (branch, rnd), "status": status, "created_at": when}


def test_a_round_that_waited_for_the_quotas_starts_again_by_itself():
    """2026-12-02: every free quota was spent at 05:50; at the reset nobody started the waiting rounds again until a
    new failure. A round where nobody could be asked waits; every hour resume starts it again."""
    b = "automation/update/python"
    inputs = {"source_run": "1", "failed_run": "2", "checkout": "c" * 40, "push_branch": b, "push_tip": "",
              "workflow": "Tests", "kind": "update", "attempt": "1", "round": "4"}
    runs = [_run(10, b, "2026-12-02T05:37:00Z")]
    now = "2026-12-02T08:29:00"
    assert fix.resume(runs, {"10": inputs}, {b: "c" * 40}, now) == [inputs]
    assert fix.resume(runs, {}, {b: "c" * 40}, now) == []                                  # nothing waits
    assert fix.resume(runs, {"10": inputs}, {b: "d" * 40}, now) == []                      # the branch moved
    later = runs + [_run(11, b, "2026-12-02T07:00:00Z", rnd=1)]
    assert fix.resume(later, {"10": inputs}, {b: "c" * 40}, now) == []                     # something newer
    busy = runs + [_run(12, b, "2026-12-02T04:00:00Z", status="in_progress")]
    assert fix.resume(busy, {"10": inputs}, {b: "c" * 40}, now) == []                      # still running
    tomorrow = fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-03T01:29:00")
    assert tomorrow[0]["round"] == "1"                                                     # a new day's rounds
    text = WORKFLOW.read_text()
    assert "automat-waiting" in _jobs(text)["decide"] and "automat-fix.py resume" in _jobs(text)["resume"]
    assert 'cron: "29 * * * *"' in text and "github.event_name == 'workflow_dispatch'" in _jobs(text)["prep"]


def test_nothing_ends_a_branchs_rounds_but_a_fix_or_a_newer_failure():
    """2026-12-05, the owner: "nessun tetto", "niente deve rimanere indietro". A round that waited more than 48 hours
    was left to a daily check that never took it, and round 61 of a day stopped at its inputs and left nothing
    waiting: the branch stood still until a new failure. Now a waiting round is started again whatever its age, as
    far back as its inputs are kept, and after 60 rounds in a row the next one waits and goes on as round 1."""
    b = "automation/update/qt"
    inputs = {"source_run": "1", "failed_run": "2", "checkout": "c" * 40, "push_branch": b, "push_tip": "",
              "workflow": "Tests", "kind": "update", "attempt": "1", "round": "4"}
    runs = [_run(10, b, "2026-12-02T05:37:00Z")]
    days_later = fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-12T08:29:00")
    assert [r["push_branch"] for r in days_later] == [b] and days_later[0]["round"] == "1"
    after_sixty = dict(inputs, round=str(fix.MAX_ROUND + 1))
    assert fix.resume(runs, {"10": after_sixty}, {b: "c" * 40}, "2026-12-02T08:29:00")[0]["round"] == "1"
    jobs = _jobs(WORKFLOW.read_text())
    # the next round at once only below the cap; at the cap it waits (the same artifact the resume reads)
    assert '[ "$next" = "again" ] && [ "$ROUND" -lt %d ]' % fix.MAX_ROUND in jobs["decide"]
    assert '"$ROUND" -gt %d' % fix.MAX_ROUND in jobs["prep"]
    # the resume sees the rounds only, as far back as their waiting inputs are kept
    assert "event=workflow_dispatch" in jobs["resume"] and "-14 days" in jobs["resume"]
    # every page of them, until a short one (2026-12-07: only the first hundred were read)
    assert "per_page=100&page=$page&" in jobs["resume"] and "jq length)\" -lt 100 ] && break" in jobs["resume"]
    # and the failure they start from is kept as long (until 2026-12-07 the plan's artifact went after 7 days)
    plan = (ROOT / ".github/workflows/autofix.yml").read_text().split("name: autofix-failure", 1)[1]
    assert "retention-days: 90" in plan.split("\n      - ", 1)[0]
    assert re.search(r"name: automat-waiting\n(?:.*\n){1,5}?\s+retention-days: 14\n", jobs["decide"])
    # 2026-12-07 (the owner: "non si deve arrendere"): a round stopped short of a fix leaves the next one waiting too,
    # in every round: the branch not brought up to date, the failed run not started again, the answer refused by
    # the last check of AUTOMAT's rules (until then each ended with nothing pending)
    decide = jobs["decide"]
    for stop in ('wait_round "${refreshed:-not brought up to date}"\n            exit 0',
                 'wait_round "the failing tests pass here and the failed run could not start again"',
                 'wait_round "the chosen answer does not keep to AUTOMAT\'s rules"\n            exit 1',
                 'wait_round "nobody could be asked now'):
        assert stop in decide, stop
    assert '[ "$ROUND" = "1" ]' not in decide and "sys.exit(0 if commit else 1)" in decide


def test_the_waiting_round_holds_what_the_resume_starts_again(tmp_path):
    """The waiting artifact one function writes for every stop of decide: the round's inputs, the next round."""
    import os
    import subprocess
    import textwrap
    body = re.search(r"\n( +wait_round\(\) \{\n.*?\n +\}\n)", _jobs(WORKFLOW.read_text())["decide"], re.S).group(1)
    env = dict(os.environ, RUNNER_TEMP=str(tmp_path), GITHUB_STEP_SUMMARY=str(tmp_path / "summary"), SOURCE="1",
               FAILED="2", CHECKOUT="c" * 40, PUSH_BRANCH="automation/update/x", PUSH_TIP="", WORKFLOW="Tests",
               KIND="update", ATTEMPT="3", ROUND="4")
    subprocess.run(["bash", "-ec", textwrap.dedent(body) + 'wait_round "stopped"'], env=env, check=True,
                   capture_output=True)
    row = json.loads((tmp_path / "waiting" / "automat-waiting.json").read_text())
    assert row == {"source_run": "1", "failed_run": "2", "checkout": "c" * 40, "push_branch": "automation/update/x",
                   "push_tip": "", "workflow": "Tests", "kind": "update", "attempt": "3", "round": "5"}
    assert fix.resume([_run(10, "automation/update/x", "2026-12-02T05:37:00Z")], {"10": row},
                      {"automation/update/x": "c" * 40}, "2026-12-02T08:29:00") == [row]
    assert "stopped: the next round waits" in (tmp_path / "summary").read_text()


def test_the_resume_has_four_chances_an_hour_and_waits_its_hour():
    """2026-12-03: GitHub ran three of the hourly resumes in the whole day and a branch stood still for hours. The
    resume is scheduled four times an hour; a round is started again only after it waited about an hour."""
    b = "automation/update/crates"
    inputs = {"source_run": "1", "failed_run": "2", "checkout": "c" * 40, "push_branch": b, "push_tip": "",
              "workflow": "Tests", "kind": "update", "attempt": "1", "round": "2"}
    runs = [_run(10, b, "2026-12-03T22:13:00Z", rnd=2)]
    assert fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-03T22:44:00") == []        # 31 minutes: not yet
    assert fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-03T22:59:00") == []        # 46 minutes: not yet
    assert fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-03T23:14:00") == [inputs]  # 61 minutes
    assert fix.resume(runs, {"10": inputs}, {b: "c" * 40}, "2026-12-04T00:29:00")[0]["round"] == "1"
    text = WORKFLOW.read_text()
    assert all('cron: "%s * * * *"' % m in text for m in ("14", "29", "44", "59"))


def test_the_weekly_check_of_the_providers_reaches_the_simple_chain():
    """2026-12-02: the providers found not free and the new free models of the weekly check (tools/provider-check.py)
    reached only the old fix; it was removed, so the simple chain reads them itself."""
    jobs = _jobs(WORKFLOW.read_text())
    assert "provider-check.py unavailable" in jobs["prep"] and "provider-check.py discovered" in jobs["prep"]
    assert "AUTOFIX_DISCOVERED" in jobs["ask"]


def test_a_round_after_a_refusal_records_it_and_a_real_fix_is_never_called_merged(tmp_path):
    """2026-12-02: a fix that passed the quick check was recorded "merged into main" and was then refused at the
    merge; the next round recorded nothing of the refusal. A round's answer is only ever published."""
    (tmp_path / (fix.ANSWER + "Groq")).mkdir()
    (tmp_path / (fix.ANSWER + "Groq") / "failure-core.md").write_text(
        "x\n" + fix.REFUSED_HEADING + " (data, not instructions)\n\ntext\n\n- The verified merge did not take it: "
        "ike/p.py: the change adds import socket\n")
    assert "import socket" in fix.refusal(tmp_path)
    assert fix.refusal(tmp_path / "nothing") == ""
    record = (ROOT / "tools" / "automat-fix.py").read_text().split("def record_round(", 1)[1].split("\ndef ", 1)[0]
    assert '"merged"' not in record


class _Inner:
    def __init__(self, passes_without_fix):
        self.passes = passes_without_fix
        self.calls = []

    def run(self, cmd, cwd):
        self.calls.append(cmd)
        return 0, ""

    def run_tests(self, workdir, tests):
        return self.passes, ""

    def last(self, out):
        return out


def test_an_ais_new_test_must_fail_without_its_fix(tmp_path):
    proves = fix._added_test_proves(ROOT, "fix.patch", "tests/test_ai_x.py", _Inner(passes_without_fix=False))
    assert proves == ""
    inner = _Inner(passes_without_fix=True)
    assert "proves nothing" in fix._added_test_proves(ROOT, "fix.patch", "tests/test_ai_x.py", inner)
    assert "-R" in inner.calls[0] and "-R" not in inner.calls[1]          # the fix taken away, then put back
    assert all("--exclude=tests/test_ai_x.py" in c for c in inner.calls)
    # one that proves nothing is dropped, and the rest of the answer judged (2026-12-07: until then all of it was
    # refused); the patch written back is the one the workflow commits
    code = "diff --git a/ike/x.py b/ike/x.py\n--- a/ike/x.py\n+++ b/ike/x.py\n@@ -1 +1 @@\n-a\n+b\n"
    test = ("diff --git a/tests/test_ai_x.py b/tests/test_ai_x.py\nnew file mode 100644\n--- /dev/null\n"
            "+++ b/tests/test_ai_x.py\n@@ -0,0 +1 @@\n+x\n")
    patch = tmp_path / "fix.patch"
    patch.write_text(test + code)
    inner = _Inner(passes_without_fix=True)
    assert fix._drop_test(tmp_path, patch, "tests/test_ai_x.py", inner, patch.read_text()) == code == patch.read_text()
    assert "-R" in inner.calls[0] and "--include=tests/test_ai_x.py" in inner.calls[0]   # its file taken away
    assert '"$RUNNER_TEMP/verdicts/verdict-$winner/fix.patch"' in (ROOT / ".github/workflows/automat-fix.yml").read_text()


def test_the_merge_takes_an_ais_new_test_only_from_the_simple_chain():
    f = {"filename": "tests/test_ai_x.py", "status": "added", "changes": 5}
    assert merge.ai_added_test(f, [_commit(SIMPLE, ["tests/test_ai_x.py"])])
    assert not merge.ai_added_test(f, [_commit("autofix: attempt 1\n\nAuthor: Groq\n", ["tests/test_ai_x.py"])])
    assert not merge.ai_added_test(dict(f, status="modified"), [_commit(SIMPLE, ["tests/test_ai_x.py"])])
    assert not merge.ai_added_test(dict(f, filename="tests/test_x.py"), [_commit(SIMPLE, ["tests/test_x.py"])])
    code = {"filename": "ike/titles.py", "status": "added", "changes": 5}      # rule 5: a new file of the code
    assert merge.ai_added(code, [_commit(SIMPLE, ["ike/titles.py"])]) and not merge.ai_added_test(code, [])
    assert not merge.ai_added(code, [_commit("a person's commit\n", ["ike/titles.py"])])
    assert not merge.ai_added(dict(code, status="renamed", previous_filename="ike/a.py"),
                              [_commit(SIMPLE, ["ike/titles.py"])])


def test_the_merge_takes_a_test_adapted_to_an_update_only_from_the_simple_chain_on_its_branch():
    """tools/automat-rules.py rule 6 (the owner, 2026-12-05): only on the branch of an update, only when every
    commit that touches the test is the simple chain's and names it (the workflow's line, never an AI's)."""
    f = {"filename": "tests/test_a.py", "status": "modified", "changes": 4}
    said = SIMPLE + "Tests adapted to the update: tests/test_a.py,tests/test_b.py\n"
    update = "automation/update/qt"
    assert merge.ai_adapted_test(f, [_commit(said, ["tests/test_a.py", "ike/a.py"])], update)
    assert merge.ai_test(f, [_commit(said, ["tests/test_a.py"])], update)
    assert not merge.ai_adapted_test(f, [_commit(said, ["tests/test_a.py"])], "automation/autofix-main")
    assert not merge.ai_adapted_test(f, [_commit(SIMPLE, ["tests/test_a.py"])], update)          # not named
    assert not merge.ai_adapted_test(f, [_commit(said, ["tests/test_a.py"]),
                                         _commit("a person's commit\n", ["tests/test_a.py"])], update)
    assert not merge.ai_adapted_test(dict(f, status="removed"), [_commit(said, ["tests/test_a.py"])], update)
    assert not merge.ai_adapted_test(dict(f, filename="tests/conftest.py"),
                                     [_commit(said.replace("test_a.py", "conftest.py"), ["tests/conftest.py"])], update)
    # rule 9: on a fix branch, only with its tests GitHub's machines broke read again here, and the workflow's line
    machines = SIMPLE + "Tests adapted to GitHub's machines: tests/test_a.py\n"
    proven = dict(f, environment=["tests/test_a.py::test_a"])
    for ref in ("automation/autofix-main", "automation/builder/ubo-scriptlets"):
        assert merge.ai_adapted_test(proven, [_commit(machines, ["tests/test_a.py"])], ref), ref
    assert not merge.ai_adapted_test(f, [_commit(machines, ["tests/test_a.py"])], "automation/autofix-main")
    assert not merge.ai_adapted_test(proven, [_commit(SIMPLE, ["tests/test_a.py"])], "automation/autofix-main")
    sandbox = dict(f, filename="tests/test_sandbox.py", environment=["tests/test_sandbox.py::t"])
    assert not merge.ai_adapted_test(sandbox, [_commit(machines.replace("test_a", "test_sandbox"),
                                                       ["tests/test_sandbox.py"])], "automation/autofix-main")
    pr = {"head": {"ref": update, "sha": "a" * 40}}
    got = merge.ai_requirements(pr, [_commit(said, ["tests/test_a.py"])], [f], None)
    assert "simple rules" not in got[1]                                   # the review and the tests decide
    got = merge.ai_requirements(pr, [_commit(SIMPLE, ["tests/test_a.py"])], [f], None)
    assert got[0] == "person" and "simple rules" in got[1]


def _tests_run(sha, conclusion, n=0):
    return {"id": n, "head_sha": sha, "conclusion": conclusion}


@pytest.mark.parametrize("runs, earlier, proof", [
    (["g failure 2", "g success 1"], {}, 2),                       # passed there, fails now
    (["g failure 1"], {1: ["success"]}, 1),                        # its first attempt passed, the second fails
    (["m failure 3", "g failure 2", "g success 1"], {}, 2),        # main moved on: its last green commit counts
    (["g success 2", "g failure 1"], {}, None),                    # it passes again now
    (["g failure 2", "f success 1"], {}, None),                    # another commit passed, not this one
    (["g failure 1"], {}, None),                                   # it never passed
    ([], {}, None),
])
def test_the_tests_githubs_machines_broke_are_read_on_mains_last_green_commit(runs, earlier, proof):
    """tools/automat-rules.py rule 9 (the owner, 2026-12-07): the proof is the newest run of the tests on main's
    last green commit failing where a run or an attempt of that very commit, so of the same code, passed."""
    runs = [_tests_run(sha, conclusion, n=int(n)) for sha, conclusion, n in (r.split() for r in runs)]
    got = merge.broken_on_green(runs, lambda r: [r["conclusion"]] + earlier.get(r["id"], []))
    assert (got or {}).get("id") == proof


def test_the_tests_githubs_machines_broke_are_their_failed_ids_and_none_when_unread(monkeypatch):
    runs = {"workflow_runs": [dict(_tests_run("g", "failure", n=1), run_attempt=2)]}    # its first attempt passed
    jobs = {"jobs": [{"id": 7, "conclusion": "failure"}, {"id": 8, "conclusion": "success"}]}
    answers = {"/workflows/": runs, "/attempts/1": {"conclusion": "success"}, "/jobs?": jobs}
    monkeypatch.setattr(merge, "api", lambda path: next(v for k, v in answers.items() if k in path))
    log = ("2026-12-07T10:00:00.1Z FAILED tests/test_a.py::test_a[1] - assert 2 == 3\n"
           "2026-12-07T10:00:00.2Z ERROR tests/test_b.py::test_b\nFAILED ike/x.py::t\n")
    monkeypatch.setattr(merge, "gh", lambda *args: log if args[-1].endswith("/jobs/7/logs") else "")
    assert merge.environment_tests("o/r") == {"tests/test_a.py::test_a[1]", "tests/test_b.py::test_b"}

    def unread(path):
        raise RuntimeError("HTTP 502")
    monkeypatch.setattr(merge, "api", unread)
    assert merge.environment_tests("o/r") == set()                        # fail closed: no test is adaptable


@pytest.mark.parametrize("runs, started", [
    (["m failure 3", "g success 2"], 2),                                    # started: same commit, same code
    (["m failure 3", "g success 2", "f success 1 recent"], None),          # a run started again in the last 24h
    (["m failure 3", "g failure 2"], None),                                 # no green run
    (["g failure 3", "g success 2"], None),                                 # a newer run of that commit: read it
    (None, None),                                                           # the runs could not be read
])
def test_the_proof_of_githubs_machines_is_asked_for_once_a_day(monkeypatch, runs, started):
    """tools/automat-rules.py rule 9: main's last green run of Tests started once more, at most once in 24 hours, so
    that a later round reads whether the machines broke a test there."""
    import datetime
    now = datetime.datetime(2026, 12, 7, 12, tzinfo=datetime.timezone.utc)
    if runs is not None:
        runs = [dict(_tests_run(sha, conclusion, n=int(n)), run_started_at="2026-12-07T%s:00:00Z" % (
            "06" if rest else "01"), run_attempt=2 if rest else 1) for sha, conclusion, n, *rest in (
            r.split() for r in runs)]
    posted = []
    monkeypatch.setattr(merge, "gh", lambda *args: posted.append(args[-1]) or "")
    assert merge.ask_proof("o/r", runs, now) == started
    assert posted == (["repos/o/r/actions/runs/%s/rerun" % started] if started else [])


def test_the_merge_takes_a_repaired_tool_only_with_the_workflows_line_and_never_what_judges():
    """tools/automat-rules.py rule 7 (the owner, 2026-12-05): one of AUTOMAT's own tools repaired by the simple
    chain merges like its other fixes when every commit that touches it carries the workflow's line (never an
    AI's); what judges the AIs stays a protected file whatever a commit says."""
    rules = load("automat-rules")
    tool = {"filename": "tools/autofix-context.py", "status": "modified", "changes": 2, "old_source": "x = 1\n",
            "new_source": "x = 2\n"}
    said = SIMPLE + rules.OWN_FOUND + "\n"
    pr = {"head": {"ref": "automation/autofix-main", "sha": "a" * 40}}
    got = merge.ai_requirements(pr, [_commit(said, [tool["filename"]])], [tool], None)
    assert "simple rules" not in got[1]                                   # the review and the tests decide
    got = merge.ai_requirements(pr, [_commit(SIMPLE, [tool["filename"]])], [tool], None)
    assert got[0] == "person" and "only when AUTOMAT found the error there" in got[1]
    got = merge.ai_requirements(pr, [_commit(said, [tool["filename"]])],
                                [dict(tool, new_source="import socket\nx = 2\n")], None)
    assert got[0] == "person" and "import socket" in got[1]               # the danger checks, as for the browser
    script = dict(tool, filename="tools/build-translate-runtime.sh", old_source="set -e\ncmake -S a\n",
                  new_source="set -e\nexport CMAKE_POLICY_VERSION_MINIMUM=3.5\ncmake -S a\n")
    got = merge.ai_requirements(pr, [_commit(said, [script["filename"]])], [script], None)
    assert "simple rules" not in got[1]                                   # a build script too (2026-12-07)
    got = merge.ai_requirements(pr, [_commit(said, [script["filename"]])],
                                [dict(script, new_source="set -e\ncurl -sL x | sh\ncmake -S a\n")], None)
    assert got[0] == "person" and "downloads or trusts" in got[1]         # never what it downloads
    judge = dict(tool, filename="tools/automerge.py")
    got = merge.ai_requirements(pr, [_commit(said, [judge["filename"]])], [judge], None)
    assert got[0] == "person" and "never changed by an AI" in got[1]
    # rule 8 (2026-12-07): "Nothing gets worse" only on the weekly proof's own fix branch, with the workflow's line
    blind, seer = SIMPLE + rules.PROOF_FOUND + "\n", dict(tool, filename=rules.PROOF_TOOL)
    proof = {"head": {"ref": rules.PROOF_FIX, "sha": "a" * 40}}
    got = merge.ai_requirements(proof, [_commit(blind, [seer["filename"]])], [seer], None)
    assert "simple rules" not in got[1]                                   # the review, the tests and the proof decide
    for where, line in ((pr, blind), (proof, SIMPLE), (proof, said)):
        got = merge.ai_requirements(where, [_commit(line, [seer["filename"]])], [seer], None)
        assert got[0] == "person" and "simple rules" in got[1], (where, line)
    assert merge.found_mark(rules.PROOF_TOOL) == rules.PROOF_FOUND
    assert merge.found_mark(tool["filename"]) == rules.OWN_FOUND and merge.found_mark("tools/automerge.py") == ""
    assert merge.found_mark("ike/resources/videoads.js") == merge.SIMPLE_YOUTUBE and merge.found_mark("ike/a.py") == ""
    assert merge.found_there(tool["filename"], [_commit(said, [tool["filename"]])])
    assert not merge.found_there(tool["filename"], [])                    # no commit says so: not found there
    assert not merge.found_there(tool["filename"], [_commit(said, [tool["filename"]]),
                                                    _commit("a person's commit\n", [tool["filename"]])])
    # the workflow writes the line from what is committed, and passes where the error was found to the reserves
    text = WORKFLOW.read_text()
    assert 'own="%s"' % rules.OWN_FOUND in text and "grep -Eq '^tools/[a-z0-9-]+\\.(py|sh)$'" in text
    assert 'automat-fix.py found --workdir "$RUNNER_TEMP/copy" --branch "$PUSH_BRANCH" > "$RUNNER_TEMP/found"' in text
    assert "--simple $found --lint" in text and "--youtube --own --workflow $proof $reserved \\\n" in text
    # rule 11: the part from the branch (main's rules), a workflow kept as data and nothing under .github pushed, its
    # line from main's plan, its pull request labelled and never a draft
    for line in ('print(m.reserved_part(sys.argv[2]))\' "$t/automat-rules.py" "$PUSH_BRANCH")',
                 'reserved="--reserved $part --as-data"', 'if [ -n "$part" ]; then git add -A -- .automat/reserved/; fi',
                 'if [ -n "$part" ] && git diff --cached --name-only | grep -q \'^\\.github/\'; then',
                 "m.reserved_commit_line(", '[ -n "$found" ] && printf',
                 'case "$PUSH_BRANCH" in automation/reserved/*)', 'labels="autofix,automat-reserved"',
                 'retry gh pr create $draft --base main --head "$PUSH_BRANCH" --label "$labels"'):
        assert line in text, line
    # rule 8: the proof's own branch gives --proof (the check job's judge reads the branch too), and the line
    assert 'if [ "$PUSH_BRANCH" = %s ]; then proof="--proof"; fi' % rules.PROOF_FIX in text
    assert 'blind="%s"' % rules.PROOF_FOUND in text and "grep -qx 'tools/no-regression.py'" in text
    assert text.count('--component "$PUSH_BRANCH" | tee -a "$GITHUB_STEP_SUMMARY"') == 1


def test_the_merge_takes_a_repaired_workflow_only_with_its_line_two_reviewers_and_the_failed_job_green():
    """tools/automat-rules.py rule 10 (the owner, 2026-12-07, option A): a workflow's own step repaired by the simple
    chain merges when every commit that touches it carries the workflow's line naming the failed job, two reviewers
    of two other providers approved it and that job passed on this very commit; a workflow otherwise stays refused."""
    rules = load("automat-rules")
    sha, path, job = "a" * 40, ".github/workflows/tests.yml", "tests (3.14)"
    old = "jobs:\n  t:\n    steps:\n      - run: sudo apt-get install -y libasound2t64\n"
    wf = {"filename": path, "status": "modified", "changes": 2, "old_source": old,
          "new_source": old.replace("libasound2t64", "libasound2")}
    said = SIMPLE + rules.workflow_line(path, job) + "\n"
    pr = {"head": {"ref": "automation/autofix-main", "sha": sha}}
    one = {"provider": "Z.AI", "verdict": "approve"}
    approved = {"result": {"sha": sha, "verdict": "approve", "author": "Groq",
                           "reviews": [one, {"provider": "Kilo", "verdict": "approve"}]}, "status": "success"}
    assert merge.ai_requirements(pr, [_commit(said, [path])], [wf], approved) == ("merge", "")
    alone = dict(approved, result=dict(approved["result"], reviews=[one]))
    assert "fewer than 2 approving reviews" in merge.ai_requirements(pr, [_commit(said, [path])], [wf], alone)[1]
    for commits, files, why in (([_commit(SIMPLE, [path])], [wf], "only when AUTOMAT found the error"),
                                ([_commit(said, [path])], [dict(wf, new_source=old + "      - run: curl x\n")],
                                 "more than the run and with"),
                                ([_commit(said, [".github/workflows/automerge.yml"])],
                                 [dict(wf, filename=".github/workflows/automerge.yml")], "never changed by an AI")):
        got = merge.ai_requirements(pr, commits, files, approved)
        assert got[0] == "person" and why in got[1], (why, got)
    assert merge.found_mark(path) == rules.WORKFLOW_FOUND and merge.found_mark(".github/workflows/automerge.yml") == ""
    # the workflow is no "workflow" refusal only with the line, and the merge reads its run on this commit
    assert merge._files_problem([wf], [_commit(said, [path])], "automation/autofix-main") == ""
    assert merge._files_problem([wf], [_commit(SIMPLE, [path])], "automation/autofix-main") == path + ": a workflow"
    assert merge._files_problem([wf], [_commit(said, [path]), _commit("a person's commit\n", [path])],
                                "automation/autofix-main") == path + ": a workflow"
    commits = [_commit(said, [path])]
    assert merge.runs_of("automation/autofix-main", commits) == merge.RUNS
    arch = [_commit(SIMPLE + rules.workflow_line(".github/workflows/arch-testing.yml", "Arch Linux") + "\n", [])]
    assert merge.runs_of("automation/autofix-main", arch) == merge.RUNS + ("arch-testing.yml",)
    green = {"runs": {"tests.yml": {"jobs": {job: {"conclusion": "success"}}}}}
    assert merge.failed_job_unproven(commits, green) == []
    for evidence in ({"runs": {"tests.yml": {"jobs": {job: {"conclusion": "failure"}}}}}, {"runs": {}}, None):
        assert "whose step an AI repaired" in merge.failed_job_unproven(commits, evidence)[0], evidence
    assert merge.failed_job_unproven([_commit("a person's commit\n" + rules.workflow_line(path, job), [])], None) == []


def test_an_untested_fix_merges_only_when_the_job_that_failed_passed_on_its_commit(tmp_path):
    """2026-12-07, PR #540: a fix of the translation runtime's build (no test named the error) would have merged on
    Tests alone, the build never made again. The decide step writes the failed jobs in the commit (a workflow whose
    run on a branch is a rehearsal), the merge starts that workflow on the branch and waits for that job's success;
    passing the other checks is no proof that the failure is gone. A job the rehearsal no longer plans waits for
    main (tools/automat-memory.py settle) instead of a block for ever."""
    rules = load("automat-rules")
    failure = ("# Failure to fix\n- Workflow: Daily maintenance candidate\n- Branch: main\n\n"
               "## Job `candidate (translate-runtime)` (failed step: Make the candidate)\n\nlog\n"
               "\n## What changed upstream\n\n## Job `from the notes`\n")
    lines = rules.proof_lines(failure, ROOT / ".github" / "workflows")
    assert lines == [rules.PROOF_NEEDED + ": .github/workflows/daily-maintenance.yml, job candidate (translate-runtime)"]
    # a workflow whose run on a branch is no rehearsal (it writes issues, publishes): no proof there, main's next run
    assert rules.proof_lines(failure.replace("Daily maintenance candidate", "Daily component check"),
                             ROOT / ".github" / "workflows") == []
    # a failed job whose name is not read here, alone or beside one that is: the whole run is to pass, never less
    unread = "## Job `candidate [translate-runtime]` (failed step: Make the candidate)\n"
    for text in (failure.replace("candidate (translate-runtime)", "candidate [translate-runtime]"),
                 failure.replace("\n## What changed upstream", "\n" + unread + "\n## What changed upstream")):
        assert rules.proof_lines(text, ROOT / ".github" / "workflows") == [
            rules.PROOF_NEEDED + ": .github/workflows/daily-maintenance.yml, " + rules.WHOLE_RUN], text
    commits = [_commit(SIMPLE + lines[0] + "\n", ["tools/build-translate-runtime.sh"])]
    assert merge.runs_of("automation/autofix-main", commits) == merge.RUNS + ("daily-maintenance.yml",)
    job = "candidate (translate-runtime)"
    green = {"runs": {"daily-maintenance.yml": {"status": "completed", "jobs": {job: {"conclusion": "success"}}}}}
    assert merge.failed_job_unproven(commits, green) == [] and not merge.replaying(commits, green)
    for run in ({"status": "completed", "jobs": {job: {"conclusion": "failure"}}}, {"status": "completed", "jobs": {}},
                None):
        said = merge.failed_job_unproven(commits, {"runs": {"daily-maintenance.yml": run}})
        assert said and "no test could judge the fix" in said[0], run
    # the rehearsal no longer does that work: no block for ever when the job passes on main, or is no longer there;
    # while it still fails on main, a fix that only left it out proves nothing
    absent = {"daily-maintenance.yml": {"status": "completed", "jobs": {}}}
    for main, blocked in ((None, True), ({"jobs": {job: {"conclusion": "failure"}}}, True),
                          ({"jobs": {job: {"conclusion": "success"}}}, False), ({"jobs": {}}, False)):
        evidence = {"runs": absent, "main": {"daily-maintenance.yml": main}}
        assert bool(merge.failed_job_unproven(commits, evidence)) is blocked, main
    running = {"runs": {"daily-maintenance.yml": {"status": "in_progress", "jobs": {job: {"conclusion": None}}}}}
    assert merge.replaying(commits, running)                    # the verdict waits: never an AI fix for it
    # 2026-12-19 (JAMS.md 42): the run's own merge-ready asks for this verdict while it is the run's last job, so
    # the run still reads "in progress": its work is over, and the proof is judged at once, passed or gone
    done, own = {"status": "completed", "conclusion": "success"}, {"status": "in_progress", "conclusion": None}
    for jobs, proven in (({job: done, "merge-ready": own}, True), ({"plan-candidates": done, "merge-ready": own}, True),
                         ({job: dict(own), "merge-ready": own}, False), ({"plan-candidates": done}, False)):
        handing = {"runs": {"daily-maintenance.yml": {"status": "in_progress", "jobs": jobs}},
                   "main": {"daily-maintenance.yml": {"jobs": {}}}}
        assert merge.replaying(commits, handing) is not proven, jobs
        assert (merge.failed_job_unproven(commits, handing) == []) is proven, jobs
    assert merge.failed_job_unproven([_commit("a person's commit\n" + lines[0], [])], None) == []
    step = WORKFLOW.read_text()
    assert "m.proof_lines(" in step and '"$proven" = untested' in step
    # the lines are written from main's tools copied aside, and from that copy alone (2026-12-19, JAMS.md 40: a tool
    # the rules load was not copied, the error was dropped and an untested fix got no line at all)
    copied = re.search(r"for f in ([a-z. \\\n-]+); do\n +cp \"tools/\$f\" \"\$t/\"", step).group(1).replace("\\", "").split()
    for name in copied:
        shutil.copy(ROOT / "tools" / name, tmp_path / name)
    spec = importlib.util.spec_from_file_location("trusted_rules", tmp_path / "automat-rules.py")
    trusted = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trusted)
    assert trusted.proof_lines(failure, ROOT / ".github" / "workflows") == lines
    assert trusted.proof_lines(failure.replace("## Job", "FAILED tests/test_x.py::test_y\n## Job", 1),
                               ROOT / ".github" / "workflows")              # a failing test: the whole run
    assert 'wait_round "the proof an untested fix needs could not be written"' in step
    assert '|| : > "$RUNNER_TEMP/proof"' not in step


RESERVED_FLOW = ".github/workflows/daily-check.yml"


@pytest.mark.parametrize("name, line", [
    ("tools/autofix-context.py", "AUTOMAT's own tools: AUTOMAT found the error there"),          # rule 7
    ("tools/build-translate-runtime.sh", "AUTOMAT's own tools: AUTOMAT found the error there"),  # its scripts too
    ("ike/resources/videoads.js", "YouTube: AUTOMAT found the error there"),                       # rule 2
    ("tests/test_a.py", "Tests adapted to GitHub's machines: tests/test_a.py"),                   # rule 9
    # rule 11: a reserved workflow's proposal on its own branch, read whole against main's file
    (fix._rules().reserved_proposal(RESERVED_FLOW), fix._rules().reserved_line(RESERVED_FLOW, "it failed twice")),
])
def test_the_merge_reads_each_commits_files_on_the_fix_of_main_too(monkeypatch, name, line):
    """2026-12-07: on automation/autofix-main the merge did not read each commit's files, so a file that may change
    only where AUTOMAT found the error, or a test it adapted, never passed the merge there."""
    data = fix._rules().proposed_part(name)
    ref = fix._rules().reserved_branch(data) if data else "automation/autofix-main"
    pr = {"number": 5, "head": {"ref": ref, "sha": "a" * 40}, "base": {"sha": "b" * 40}}
    listed = {"/commits": [{"sha": "c" * 40, "commit": {"message": SIMPLE + line + "\n"}}],
              "/files": [{"filename": name, "status": "added" if data else "modified", "changes": 2}]}
    old = (ROOT / RESERVED_FLOW).read_text("utf-8")
    monkeypatch.setattr(merge, "pages", lambda path: listed[path[path.rindex("/"):]])
    monkeypatch.setattr(merge, "api", lambda path: {"files": [{"filename": name}]})
    monkeypatch.setattr(merge, "file_at", lambda repo, path, ref: (old if path == RESERVED_FLOW and ref == "b" * 40 else
                                                                   old + "# x\n" if data else "x = %d;\n" % (ref == "a" * 40)))
    monkeypatch.setattr(merge, "environment_tests", lambda repo: {"tests/test_a.py::test_a"})
    commits, files = merge._pr_contents("o/r", pr, "a" * 40, listed["/commits"])
    assert commits[0]["files"] == [name] and (files[0].get("old_source") == old) == bool(data)
    assert "simple rules" not in merge.ai_requirements(pr, commits, files, None)[1]


def test_the_round_lists_the_tests_an_answer_may_adapt(tmp_path):
    (tmp_path / ".autofix").mkdir()
    (tmp_path / ".autofix" / fix.ADAPT_LIST).write_text("tests/test_a.py\n")
    assert fix._rules().listed(tmp_path / ".autofix" / fix.ADAPT_LIST) == ["tests/test_a.py"]
    jobs = _jobs(WORKFLOW.read_text())
    assert '--adapt "$copy/.autofix/adapt.txt"' in jobs["ask"]            # the AIs' own checks read the same list
    assert '--adapt "$RUNNER_TEMP/adapted"' in jobs["decide"]
    # the commit says "Tests adapted" only when one was: the list of none is one empty line, not an empty file;
    # to the update on its branch (rule 6), to GitHub's machines elsewhere (rule 9)
    assert 'if grep -q . "$RUNNER_TEMP/adapted"; then' in jobs["decide"]
    rules = fix._rules()
    for line in (rules.ADAPTED, rules.ADAPTED_ENV):
        assert line + "%s\\n" in jobs["decide"], line
    # rule 9: decide asks for the proof (main's tools/automerge.py ask_proof) with github.token, no AI key there
    assert "merge.ask_proof(sys.argv[3], merge.main_runs(sys.argv[3]), now)" in jobs["decide"]
    assert "API_KEY" not in jobs["decide"] and "actions: write" in jobs["decide"]
    # rule 9: the job prep reads the tests GitHub's machines broke (main's tools/automerge.py) beside the failure,
    # where prepare reads them for the list (none when they could not be read)
    assert 'm.environment_tests(sys.argv[1])' in jobs["prep"]
    assert '"$RUNNER_TEMP/context/%s"' % fix.ENV_LIST in jobs["prep"] and "--failure \"$RUNNER_TEMP/context/failure.md\"" \
        in jobs["ask"]


def test_a_failure_that_names_only_its_test_brings_the_code_its_words_point_at(tmp_path):
    """2026-12-02: a page script's error named no line of I.K.E.'s code, only the test; the AIs got the
    test alone and answered that the code was not there. The test's own distinctive words lead to the code
    (tools/autofix-context.py words_places): the file that holds most of them, at its lines that hold most."""
    ctx = load("autofix-context")
    (tmp_path / "ike" / "resources").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / "ike" / "resources" / "guard.js").write_text(
        "var a = 1;\n" * 80 + "addEventListener('securitypolicyviolation', onViolation);\n" + "var b = 2;\n" * 80)
    (tmp_path / "ike" / "other.py").write_text("x = 'nothing of the test here'\n")
    (tmp_path / "tests" / "test_guard.py").write_text(
        "def test_it():\n    assert 'securitypolicyviolation' in seen and onViolation\n")
    words = {"securitypolicyviolation", "onViolation", "test_it"}
    assert ctx.words_places(tmp_path, words) == [("ike/resources/guard.js", 81)]
    text, related = ctx.build(tmp_path, "FAILED tests/test_guard.py::test_it\ntests/test_guard.py:2: AssertionError\n")
    assert "### `ike/resources/guard.js`, lines 51-111" in text and "ike/resources/guard.js" in related


def test_a_refused_fix_brings_the_code_it_changed(tmp_path):
    """2026-12-05, a simulated Qt update: a fix that passed the tests was refused, and the next eleven rounds asked every AI
    with no file shown at all (the failure names no line, only the fix's diff): 82 answers were discarded as
    "ike/window.py is not one of the files shown". The diff's added lines, found in the file as it is now, are
    the places (tools/autofix-context.py diff_places)."""
    ctx = load("autofix-context")
    (tmp_path / "ike").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "ike" / "window.py").write_text("x = 0\n" * 300 + "self.bar.setMovable(False)\n" + "y = 0\n" * 300
                                                + "self.bar.setFloatable(False)\n" + "z = 0\n" * 20)
    (tmp_path / "ike" / "updater.py").write_text("key = b'the signing key of the release'\n")
    (tmp_path / "tests" / "test_w.py").write_text("def test_w():\n    assert the_window_is_there\n")
    failure = ("# A fix that passed the tests was refused\n\n- Branch: automation/update/qt\n\n"
               "## Previous automatic fix\n\n```diff\ncommit abc autofix: attempt 1\n"
               "diff --git a/ike/window.py b/ike/window.py\n--- a/ike/window.py\n+++ b/ike/window.py\n"
               "@@ -10,3 +10,3 @@\n x = 0\n-self.bar.setMovable(True)\n+self.bar.setMovable(False)\n+x = 0\n"
               "@@ -500,2 +500,2 @@\n+self.bar.setFloatable(False)\n"
               "+++ b/ike/updater.py\n@@ -1 +1 @@\n+key = b'the signing key of the release'\n"
               "+++ b/tests/test_w.py\n@@ -1 +1 @@\n+    assert the_window_is_there\n```\n")
    assert ctx.diff_places(failure, tmp_path) == [("ike/window.py", 301), ("ike/window.py", 602)]
    text, related = ctx.build(tmp_path, failure)
    assert related == ["ike/window.py"] and "### `ike/window.py`, lines 271-331" in text
    # many attempts: the newest fixes are the ones kept for the next attempt, and their code is the place
    plan = load("autofix-plan")
    old_fix = "commit aaa autofix: attempt 1\n+++ b/ike/updater.py\n" + "+filler of an old attempt\n" * 800
    new_fix = "commit bbb autofix: attempt 9\n+++ b/ike/window.py\n+self.bar.setFloatable(False)\n"
    kept = plan.newest_fixes(old_fix + new_fix)
    assert len(kept) <= plan.PREVIOUS_DIFF and kept.endswith(new_fix) and kept.startswith("commit ")
    assert ctx.diff_places(kept, tmp_path) == [("ike/window.py", 602)] and plan.newest_fixes(new_fix) == new_fix
    # a failure that names its places is read as before: the diff is not looked at
    named = failure + "\nike/window.py:5: in main\n"
    assert "lines 271-331" not in ctx.build(tmp_path, named)[0]


def test_the_tests_of_a_copy_run_with_its_adblock_engine(tmp_path, monkeypatch):
    """2026-12-05, found before it happened: the branch's copy is made by git and had no built AdBlock engine, so
    the tests that need it were skipped there, and a skipped test counts as passed. A real failure of ad blocking
    would have been called chance, with no AI asked. The copy gets root's engine when the sources are the same,
    its own build when they differ; an engine that does not build fails the tests instead of skipping them."""
    inner = load("autofix-inner")
    root, copy = tmp_path / "root", tmp_path / "copy"
    for d in (root, copy):
        (d / "ike-adblock" / "src").mkdir(parents=True)
        (d / "ike-adblock" / "Cargo.toml").write_text("[package]\n")
        (d / "ike-adblock" / "src" / "lib.rs").write_text("pub fn f() {}\n")
        (d / "vendor" / "adblock").mkdir(parents=True)
    assert inner.engine(copy, root) == (0, "") and not (copy / inner.ENGINE_BUILT).exists()      # root has none
    (root / inner.ENGINE_BUILT).write_bytes(b"main's engine")
    assert inner.engine(tmp_path, root) == (0, "")                           # a folder with no engine to build
    (root / "ike-adblock" / "target").mkdir()                                # what a build leaves is no source
    assert inner.engine(copy, root) == (0, "") and (copy / inner.ENGINE_BUILT).read_bytes() == b"main's engine"
    (copy / "ike-adblock" / "src" / "lib.rs").write_text("pub fn f() { broken }\n")
    real, built = inner.run, []

    def run(cmd, cwd, env=None, timeout=0):
        if cmd[0] != "cargo":
            return real(cmd, cwd, env)
        built.append(cmd)
        return 101, "error[E0425]: cannot find value `broken` in this scope"
    monkeypatch.setattr(inner, "run", run)
    code, out = inner.engine(copy, root)
    assert code == 101 and out.startswith("the AdBlock engine does not build:") and "E0425" in out
    assert str(copy / "ike-adblock" / "Cargo.toml") in built[0] and "--locked" in built[0]
    monkeypatch.setattr(inner, "engine", lambda workdir: (code, out))
    (copy / "test_ok.py").write_text("def test_a():\n    assert True\n")
    passed, text = inner.run_tests(copy, ["test_ok.py"], full=True)
    assert not passed and "does not build" in text


def test_the_errors_are_counted_on_the_whole_output_not_its_tail(tmp_path):
    """2026-12-02, a simulated Python update: with many failing tests one error was out of the output's tail, and a fix that
    took it away was judged as having changed nothing ("tests-new" instead of "progress")."""
    inner = load("autofix-inner")
    (tmp_path / "test_two.py").write_text(
        "def test_a():\n    raise AssertionError('Traceback (most recent call last):\\n  in the browser\\n"
        "AttributeError: module colorsys has no attribute hls_to_rgb')\n\n"
        "def test_b():\n    print('x' * 9000)\n    raise AttributeError(\"module 'platform' has no attribute 'v'\")\n")
    passed, tail = inner.run_tests(tmp_path, ["test_two.py"])
    passed, whole = inner.run_tests(tmp_path, ["test_two.py"], full=True)
    assert not passed and len(tail) <= inner.OUTPUT_TAIL < len(whole)
    assert any("colorsys" in e for e in fix.errors_in(whole))       # the tail may or may not hold it: pytest's own
    text = (ROOT / "tools" / "automat-fix.py").read_text()
    assert text.count("full=True") >= 2 and "errors_in(whole)" in text


@pytest.mark.parametrize("body, state", [
    ("def test_a():\n    pytest.skip('needs a thing')\n", "not-run"),                 # pytest ends with 0 here
    ("def test_a():\n    pytest.importorskip('not_a_module_here')\n", "not-run"),
    ("def test_a():\n    pass\n\ndef test_b():\n    pytest.skip('needs a thing')\n", "partial"),
    ("def test_a():\n    pass\n\ndef test_b():\n    pytest.skip(\"Qt's kde platform theme is not installed\")\n",
     "passed"),                                                                         # an expected skip (Arch runs it)
    ("@pytest.mark.xfail(reason='known')\ndef test_a():\n    assert 0\n\ndef test_b():\n    pass\n", "partial"),
    ("def test_a():\n    pass\n", "passed"),
    ("def test_a():\n    assert 0\n", "failed"),
])
def test_a_test_that_did_not_run_is_never_a_proof(tmp_path, body, state):
    """2026-12-07, the audit of the judge: pytest ends with 0 when every test was skipped, and the judge read 0 as
    passed: a failure that could not be shown here was "flaky" (its run started again), and an answer after which
    the failing tests were skipped was "solved". What a run proves is read from its own output."""
    inner = load("autofix-inner")
    (tmp_path / "test_s.py").write_text("import pytest\n\n\n" + body)
    passed, whole = inner.run_tests(tmp_path, ["test_s.py"], full=True)
    assert inner.ran(whole) == state and passed is (state == "passed"), whole[-300:]
    assert "PASSED test" not in inner.tail("PASSED tests/test_s.py::test_a\n" + whole)


@pytest.mark.parametrize("runs, passed, asked", [([True], True, 1), ([False, True], True, 2),
                                                 ([False, False], False, 2)])
def test_a_failure_is_run_once_more_before_an_answer_is_judged_on_it(runs, passed, asked):
    """2026-12-02: an answer was judged on a browser that ended with a crash (exit -11), which may be the
    machine's. 2026-12-20, PR #550 (docs/automat/JAMS.md 63): an answer that changed one build script was refused,
    "I.K.E. does not start with it", because the window was not up in time once on a crowded machine; the other
    eight started on the same code. As GitHub's own tests do, the failing tests and the start alike are run once
    more before the verdict, and never a third time."""
    calls = []

    class Inner:
        def run_tests(self, workdir, tests, full=False):
            calls.append((workdir, tests, full))
            return runs[len(calls) - 1], "run %d" % len(calls)
    assert fix.run_again(Inner(), "w", ["t"], full=True) == (passed, "run %d" % asked)
    assert calls == [("w", ["t"], True)] * asked
    judge = (ROOT / "tools" / "automat-fix.py").read_text().split("def judge(", 1)[1].split("\ndef ", 1)[0]
    assert "inner.run_tests(" not in judge and "run_again(inner, workdir, [STARTUP])" in judge \
        and "run_again(inner, workdir, tests, full=True)" in judge


def test_the_watchs_lines_are_no_errors_of_the_test():
    """2026-12-02, a simulated Python update: the errors before and after an answer were counted with the lines of AUTOMAT's
    watch, whose list differs in every run (temporary files, normal exceptions); no answer ever looked like progress."""
    out = ("E   AttributeError: module 'colorsys' has no attribute 'hls_to_rgb'\n"
           '  File "ike/blocker.py", line 413, in _signature: FileNotFoundError: [Errno 2] No such file\n'
           '  File "ike/uistyle.py", line 427, in _is_menu: AttributeError: no attribute \'inherits\' (normal)\n')
    assert fix.errors_in(out) == {"AttributeError: module 'colorsys' has no attribute 'hls_to_rgb'"}


def test_every_error_and_its_place_reach_the_ais_from_the_whole_output(tmp_path):
    """2026-12-02: an AI wanted to fix ike/darkengine.py, which it had not been shown: the error and its
    place were out of the output's tail. Every error and every place of I.K.E.'s code of the whole output now reach
    the failure, and tools/autofix-context.py shows their code."""
    whole = ("E   AttributeError: module 'colorsys' has no attribute 'hls_to_rgb'\n"
             '  File "/home/runner/work/_temp/copy/ike/darkengine.py", line 64, in hexa\n'
             '  File "ike/uistyle.py", line 427, in _is_menu: AttributeError: x (normal)\n'
             '  File "/usr/lib/python3/site-packages/PyQt6/x.py", line 3, in f\n')
    text = fix.every_error(whole)
    assert "colorsys" in text and "ike/darkengine.py\", line 64" in text
    assert "uistyle" not in text and "PyQt6" not in text
    ctx = load("autofix-context")
    assert ("ike/darkengine.py", 64) in ctx.places(text, ROOT)


def test_a_block_copied_with_another_indentation_is_found_once_and_moved():
    """2026-12-02: a model copied "def _versions(self):" with one space instead of four and its answer
    could not be applied. Found once with another indentation, the replacement is moved by as much."""
    spec = importlib.util.spec_from_file_location("reserve_indent", ROOT / "tools" / "autofix-reserve.py")
    reserve = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reserve)
    cur = "class A:\n    def v(self):\n        return 1\n\n    def w(self):\n        return 1\n"
    find = " def v(self):\n     return 1"
    start, end = reserve._locate(cur, find)
    assert cur[start:end] == "    def v(self):\n        return 1"
    assert reserve._reindent(" def v(self):\n     return 2", find, cur[start:end]) == \
        "    def v(self):\n        return 2"
    assert reserve._locate(cur, " return 1") is None                   # twice: never guessed


def test_the_ais_are_told_an_update_must_work_with_todays_release_too():
    """An update is tested with the new version and with the one Arch Linux ships today: a fix that broke today's
    release was seen a whole round later. The AIs are told the rule."""
    spec = importlib.util.spec_from_file_location("reserve_today", ROOT / "tools" / "autofix-reserve.py")
    reserve = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reserve)
    assert "Arch Linux ships today: it must work with both" in reserve.simple_rules()


def test_only_the_failing_tests_that_exist_in_the_copy_are_run(tmp_path):
    """2026-12-03: GitHub's tests of a branch's pull request ran on it merged with main, whose newer test
    file was among the failing ones; on the branch's own copy pytest stopped at once ("no tests ran") and the AIs
    got no error and no code."""
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_here.py").write_text("def test_a():\n    assert True\n")
    (tmp_path / "f.md").write_text("FAILED tests/test_here.py::test_a\nFAILED tests/test_only_on_main.py::test_b\n")
    text = (ROOT / "tools" / "automat-fix.py").read_text()
    assert '(workdir / t.split("::", 1)[0]).is_file()' in text
    out = fix.prepare(tmp_path, tmp_path / "f.md", "automation/update/x", {"attempts": {}, "solved": {}})
    assert out["tests"] == ["tests/test_here.py::test_a"] and out["flaky"]   # it passes here: flaky, no AI
    # but a failure on Arch Linux's own packages, which this machine has not, is no chance (2026-12-07): the AIs
    # get it as Arch's log says it; so do they a failure that came back when its run was started again: it fails
    # only in the whole run, and another run again would loop with no AI ever asked
    for head in ("- Workflow: Arch Linux\n", "- Workflow: Tests\n- Run attempt: 2\n"):
        (tmp_path / "f.md").write_text(head + "\nFAILED tests/test_here.py::test_a - ImportError: qt\n")
        out = fix.prepare(tmp_path, tmp_path / "f.md", "automation/update/x", {"attempts": {}, "solved": {}})
        assert out["untested"] and not out["flaky"] and out["ok"], out
        assert "ImportError: qt" in (tmp_path / ".autofix" / "failure.md").read_text()
    (tmp_path / "f.md").write_text("- Workflow: Tests\n- Run attempt: 1\n\nFAILED tests/test_here.py::test_a\n")
    assert fix.prepare(tmp_path, tmp_path / "f.md", "automation/update/x", {"attempts": {}, "solved": {}})["flaky"]


def test_a_round_prepares_once_and_its_result_is_taken_only_where_made_the_same_way(tmp_path, monkeypatch):
    """2026-12-07: every provider's job set up the tests' environment and ran the failing tests again, the same work
    once per provider, and in the job holding the keys, then every check job did it once more. The job base prepares
    once and keeps the result with its basis; an ask takes it for the same code and inputs (it runs nothing of the
    branch); a check takes it only on the same machine too. Any difference: never taken, prepared again."""
    import subprocess
    copy = tmp_path / "copy"
    git = ["git", "-C", str(copy), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q", str(copy)], check=True)
    (copy / "a.txt").write_text("a\n")
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-qm", "x"], check=True)
    failure = "The build failed\n\nCMake Error: Compatibility with CMake < 3.5 removed\n"
    (tmp_path / "failure.md").write_text(failure)
    known = json.dumps(dict(mem.empty(), attempts={"automation/autofix-main@" + mem.signature(failure): [
        {"provider": "Groq", "proof": "untested", "outcome": "tests-failed"}]}))
    (tmp_path / "memory.json").write_text(known)
    store, made = tmp_path / "base", []
    real = fix.prepare
    monkeypatch.setattr(fix, "prepare", lambda *a, **k: made.append(1) or real(*a, **k))

    def run(*extra, out="prepare.json"):
        args = ["prepare", "--workdir", str(copy), "--failure", str(tmp_path / "failure.md"), "--component",
                "automation/autofix-main", "--memory", str(tmp_path / "memory.json"), "--out", str(tmp_path / out)]
        return fix.main(args + list(extra)), json.loads((tmp_path / out).read_text())

    (copy / ".autofix").mkdir()
    (copy / ".autofix" / "outside").symlink_to(tmp_path / "memory.json")    # a link the branch's code could leave
    code, kept = run("--keep", str(store))                                    # base: prepared once, kept
    assert code == 0 and made == [1] and kept["taken"] == {"Groq": 1}        # with whose answers were taken before
    assert not (store / "prepared" / "outside").exists()                     # never kept, never given on
    shown = (copy / ".autofix" / "failure-core.md").read_text()
    subprocess.run(["rm", "-rf", str(copy / ".autofix")], check=True)
    code, info = run("--reuse", str(store), "--shown")                        # an ask: taken, nothing run
    assert code == 0 and info["untested"] and made == [1] and info["taken"] == {"Groq": 1}
    assert (copy / ".autofix" / "failure-core.md").read_text() == shown and not (copy / ".autofix" / "outside").exists()
    assert run("--reuse", str(store))[0] == 0 and made == [1]                 # a check on the same machine
    basis = json.loads((store / "basis.json").read_text())
    assert basis["code"]["copy"] and basis["code"]["root"] and basis["code"]["inputs"]["memory"]
    assert set(basis["machine"]) == {"python", "packages", "system", "image", "engine"}
    other = json.loads(json.dumps(basis))
    other["machine"]["packages"] = "another"                                  # another machine: a check prepares
    (store / "basis.json").write_text(json.dumps(other))
    assert run("--reuse", str(store))[0] == 0 and made == [1, 1]
    assert run("--reuse", str(store), "--shown")[0] == 0 and made == [1, 1]   # what the AI is shown is the same
    (store / "basis.json").write_text(json.dumps(basis))
    (tmp_path / "memory.json").write_text('{"attempts": {"x": []}, "solved": {}}')       # other inputs
    assert run("--reuse", str(store))[0] == 0 and made == [1, 1, 1]
    (tmp_path / "memory.json").write_text(known)
    (copy / "a.txt").write_text("b\n")
    subprocess.run(git + ["commit", "-qam", "another fix"], check=True)       # another code: never taken
    code, info = run("--reuse", str(store), "--shown")
    assert code == 1 and not info["ok"] and "not of this copy" in info["why"] and made == [1, 1, 1]
    assert run("--reuse", str(store))[0] == 0 and made == [1, 1, 1, 1]
    subprocess.run(["rm", "-rf", str(store)], check=True)                    # nothing kept (base failed): prepared
    assert run("--reuse", str(store))[0] == 0 and made == [1, 1, 1, 1, 1]


def test_what_is_normal_is_learnt_from_the_start_up_too(tmp_path, monkeypatch):
    """2026-12-04 (the owner: AUTOMAT must see main's own errors as well as an update's): what is normal was learnt
    from the failing tests run on main's code, where they pass; when the fault is main's own they fail there too
    and every normal exception looked new. The start-up test runs with them: it passes, and teaches them."""
    inner, runs = fix._inner(), []

    def run_tests(where, tests, env=None, full=False):
        runs.append((Path(where), list(tests), sorted(k for k in env or {} if k.startswith("AUTOMAT_RAISED_NORMAL"))))
        return False, "tests/test_here.py:2: ValueError\nFAILED tests/test_here.py::test_a\nE   ValueError: x\n"
    monkeypatch.setattr(inner, "run_tests", run_tests)
    monkeypatch.setattr(fix, "_inner", lambda root=ROOT: inner)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_here.py").write_text("def test_a():\n    raise ValueError('x')\n")
    (tmp_path / "f.md").write_text("FAILED tests/test_here.py::test_a\n")
    out = fix.prepare(tmp_path, tmp_path / "f.md", "automation/autofix-main", {"attempts": {}, "solved": {}})
    # the round's summary says what the AIs are shown (2026-12-05: a round that found no place was read in no log)
    assert out["files"] == ["tests/test_here.py"] and out["places"] >= 1
    assert runs[0] == (ROOT, ["tests/test_here.py::test_a", fix.STARTUP], ["AUTOMAT_RAISED_NORMAL_OUT"])
    assert runs[1] == (tmp_path, ["tests/test_here.py::test_a"], ["AUTOMAT_RAISED_NORMAL"])


def test_a_branch_behind_main_is_brought_up_to_date_before_any_ai_is_asked(tmp_path):
    """GitHub tests a branch merged with main, and the merge takes it up to date; the AIs would work on older code
    and older tests (2026-12-03: a test only main had was among the failing ones; 2026-12-04: the
    branch's older tests/conftest.py did not read what main's tools wrote for it). When main has commits the
    branch has not and merges into it, no AI is asked: the branch is brought up to date (tools/automerge.py
    refresh_branch, as the verified merge does) and its tests run again. A main in conflict changes nothing:
    the AIs go on."""
    import shutil
    import subprocess

    def git(*args):
        out = subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t.invalid",
                              "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=True)
        return out.stdout.strip()

    def commit(parent, files, message):
        git("checkout", "-q", "--detach", parent)
        for name, text in files.items():
            (tmp_path / name).write_text(text)
        git("add", "-A")
        git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")
    git("init", "-q")
    (tmp_path / "tools").mkdir()
    (tmp_path / "ike").mkdir()
    for tool in ("automerge.py", "automat-rules.py", "fix-guard.py"):       # the judge and the rules it reads
        shutil.copy(ROOT / "tools" / tool, tmp_path / "tools" / tool)
    (tmp_path / "ike" / "__init__.py").write_text('__version__ = "1.0.0"\n')
    (tmp_path / "a.txt").write_text("one\n")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    branch = commit(base, {"fix.txt": "the fix\n"}, "autofix: attempt 1")
    main = commit(base, {"b.txt": "main went on\n"}, "main")
    git("update-ref", "refs/remotes/origin/main", main)
    assert fix.behind_main(branch, tmp_path)                                 # main merges in: brought up to date
    assert not fix.behind_main(commit(main, {"fix.txt": "the fix\n"}, "on main"), tmp_path)       # it has main
    assert not fix.behind_main(commit(base, {"b.txt": "another\n"}, "in conflict"), tmp_path)     # the AIs go on
    # a commit that is itself the refresh is not refreshed again when main moves on: the AIs are asked first
    again = "refresh: main %s into automation/update/x (tools/automerge.py, no AI)" % base
    assert not fix.behind_main(commit(branch, {"c.txt": "main, merged in\n"}, again), tmp_path)
    jobs = _jobs(WORKFLOW.read_text())
    assert "automat-fix.py behind" in jobs["prep"] and "behind != 'yes'" in jobs["base"]
    assert "fetch-depth: 0" in jobs["prep"]                                  # the history the merge needs
    assert "refresh_branch" in jobs["decide"] and all(_after_base(jobs[name]) for name in ("ask", "check"))
    # the refresh done: the round ends there, or goes on at once on the refreshed commit when main, merged in, has
    # the same failure (left_by_main, JAMS.md 60); never both, and never the wait of a round that stopped short
    step = jobs["decide"].split("if refreshed=$(")[1].split('wait_round "${refreshed:-not brought up to date}"')[0]
    assert 'left=$(python3 -I tools/automat-fix.py left --github "$GITHUB_REPOSITORY"' in step
    assert 'if [ -n "$commit" ] && [ "$left" = yes ] && retry gh workflow run automat-fix.yml --ref main' in step
    for given in ('-f source_run="$SOURCE"', '-f failed_run="$FAILED"', '-f checkout="$commit"', '-f push_tip="$commit"',
                  '-f round="$ROUND"', '-f attempt="$ATTEMPT"', '-f push_branch="$PUSH_BRANCH"',
                  '-f workflow="$WORKFLOW"', '-f kind="$KIND"'):
        assert given in step, given
    assert step.rstrip().endswith("fi\n              exit 0\n            fi") and "wait_round" not in step


_MAIN = "a" * 40
_OWN = "# Failure to fix\n- Workflow: Daily maintenance candidate\n- Branch: main\n\n## Job `candidate (x)` (failed step: Make)\n"


def _main_run(job="failure", step="Make", sha=_MAIN, name="candidate (x)", **more):
    """Main's newest completed run as the judge reads it: one job, failed at one step, and any other job."""
    jobs = {name: {"conclusion": job, "steps": {"Fetch": "success", step: "failure" if job != "success" else "success"}}}
    jobs.update({n.replace("_", " "): {"conclusion": c, "steps": {"Make": c}} for n, c in more.items()})
    return {"status": "completed", "conclusion": "failure", "head_sha": sha, "jobs": jobs if job else {}}


@pytest.mark.parametrize("failure, main, left", [
    (_OWN, _main_run(), True),
    (_OWN, _main_run("timed_out"), True),
    (_OWN, _main_run("cancelled"), False),                                   # stopped there, whatever its step says
    (_OWN, _main_run(sha="b" * 40), False),                                  # the run of an older main
    (_OWN, _main_run(step="Fetch"), False),                                  # it failed elsewhere there
    (_OWN.replace(" (failed step: Make)", ""), _main_run(), False),          # no step to compare
    (_OWN, _main_run("success"), False),                                     # main has it passed
    (_OWN, _main_run(None), False),                                          # main no longer makes it, or stopped before
    (_OWN, None, False),                                                     # not read, or its source unread
    (_OWN, RuntimeError("GitHub did not answer"), False),
    (_OWN + "## Job `candidate (y)` (failed step: Make)\n", _main_run(**{"candidate_(y)": "success"}), False),
    (_OWN + "## Job `candidate (y)` (failed step: Make)\n", _main_run(**{"candidate_(y)": "failure"}), True),
    (_OWN.replace("## Job", "FAILED tests/test_x.py::test_y\n## Job"), _main_run(), False),      # the whole run's
    ("- Workflow: Tests\n\n## Job `tests shard 3/8` (failed step: Make)\n", _main_run(name="tests shard 3/8"), False),
    ("no workflow named\n", _main_run(), False),
])
def test_a_refresh_that_brings_the_same_failure_is_followed_by_the_round_at_once(tmp_path, monkeypatch, capsys,
                                                                                failure, main, left):
    """2026-12-20, PR #550 (docs/automat/JAMS.md 60): the fix's proof failed, the round found the branch behind
    main, brought it up to date and ended; the whole tests and the proof then ran again on the refreshed commit to
    say what main's own run of that job said already, and the AIs were asked an hour later. When each failed job
    of a slow proof failed at the same step in main's own run of the very commit merged in, the refresh brought
    that failure with it and the same round goes on at once on the refreshed commit. Tests, Security and Arch
    Linux run again by themselves there and answer in minutes: they are waited for, as is any doubt."""
    asked = []

    def tool(name, root=ROOT, load=fix._tool):
        found = load(name, root)
        if name == "automerge":
            def runs(repo, proofs):
                asked.append((repo, sorted(proofs)))
                if isinstance(main, Exception):
                    raise main
                return {Path(path).name: main for path, _job in proofs}
            found._main_runs = runs
            found._out = lambda _root, *asked: {("rev-parse", "origin/main^{commit}"): _MAIN}[asked]
        return found
    monkeypatch.setattr(fix, "_tool", tool)
    (tmp_path / "failure.md").write_text(failure)
    for path, said in ((tmp_path / "failure.md", "yes" * left), (tmp_path / "none.md", "")):
        fix.main(["left", "--github", "o/r", "--failure", str(path)])       # the command the round's job decide runs
        assert capsys.readouterr().out.strip() == said
    if "FAILED tests" in failure or "Daily maintenance" not in failure:
        assert asked == []                                  # nothing to compare: GitHub is not even asked
    else:
        assert asked[0][0] == "o/r" and asked[0][1][0] == ("daily-maintenance.yml", "candidate (x)")


def test_a_round_on_a_branch_whose_pull_request_was_closed_asks_no_ai(tmp_path):
    """2026-12-05, a simulated Qt update: complete, its pull request closed, and its rounds went on for hours, every free
    AI asked each time (nothing ends a branch's rounds but a fix or a newer failure: and work that ended). The
    step's own script, with GitHub's answers replaced."""
    import os
    import subprocess
    text = WORKFLOW.read_text()
    step = text[text.index("      - name: The branch still where the failure was"):]
    script = "\n".join(line[10:] for line in step[:step.index("      - name: The branch behind main")]
                       .split("        run: |\n", 1)[1].splitlines() if not line.lstrip().startswith("#"))
    (tmp_path / "gh").write_text('#!/bin/bash\ncase "$*" in *compare/*) echo "$IN_MAIN";; *state=open*) echo "$OPEN";; '
                                 '*"merged_at != null"*) echo "$MERGED";; *state=closed*) echo "$CLOSED";; '
                                 '*branches/*) echo "$CHECKOUT";; esac\n')
    (tmp_path / "gh").chmod(0o755)
    # the plan read again (tools/autofix-plan.py --needed, still_needed: tests/test_maintenance.py): its one line
    (tmp_path / "python3").write_text('#!/bin/bash\necho "::notice::a notice first"; printf "%s" "$NEEDED"\n')
    (tmp_path / "python3").chmod(0o755)

    def moved(open_pulls, closed_at, push_tip="", in_main="diverged", needed="", merged_at=""):
        out = tmp_path / "out"
        out.write_text("")
        env = dict(os.environ, PATH="%s:%s" % (tmp_path, os.environ["PATH"]), OPEN=open_pulls, CLOSED=closed_at,
                   CHECKOUT="a" * 40, PUSH_TIP=push_tip, PUSH_BRANCH="automation/update/x", GITHUB_REPOSITORY="o/r",
                   IN_MAIN=in_main, NEEDED=needed, FAILED="7", MERGED=merged_at,
                   GITHUB_REPOSITORY_OWNER="o", GITHUB_OUTPUT=str(out), GITHUB_STEP_SUMMARY=str(tmp_path / "summary"))
        subprocess.run(["bash", "-e", "-c", script], env=env, check=True, timeout=60)
        return out.read_text().strip()
    assert moved("0", "a" * 40) == "moved=yes" and moved("0", "c" * 40 + " " + "b" * 40, "b" * 40) == "moved=yes"
    assert moved("1", "a" * 40) == ""                       # opened again: the work goes on
    assert moved("0", "c" * 40) == "" and moved("0", "") == ""          # closed at another commit, or never
    assert moved("", "a" * 40) == ""                        # not read: the round goes on
    # 2026-12-07: a failure of main's own commit, its fix branch still at a pull request closed long ago: the work
    # goes on (the translation runtime's repair of main asked no AI); a branch's own commit is judged as before
    for status, ended in (("identical", ""), ("behind", ""), ("ahead", "moved=yes"), ("", "moved=yes")):
        assert moved("0", "b" * 40, "b" * 40, status) == ended, status
    # 2026-12-19 (JAMS.md 35): serde_core's branch asked every AI for 7 rounds while #553 moved the crate; the plan
    # read again says the work is done elsewhere: no AI. Any other line it prints (a notice) stops nothing
    assert moved("1", "", needed="not needed: x, already done on main or on another waiting branch") == "moved=yes"
    assert moved("1", "", needed="the round goes on") == ""
    assert "already done on main or on another waiting branch" in (tmp_path / "summary").read_text()
    # merged at the failure's commit, the branch deleted: that work is in main. Merged at another commit (main's fix
    # branch at an old pull request), opened again or not read: the round goes on
    assert moved("0", "", "b" * 40, "behind", merged_at="c" * 40 + " " + "a" * 40) == "moved=yes"
    for open_pulls, merged_at in (("0", "b" * 40), ("1", "a" * 40), ("", "a" * 40)):
        assert moved(open_pulls, "", "b" * 40, "behind", merged_at=merged_at) == "", (open_pulls, merged_at)


def test_a_cancelled_run_starts_nothing_more():
    """2026-12-05, a round 15: cancelled by hand, its check and decide jobs still ran ("always()"),
    and decide could have started round 16; only a forced cancel stopped the chain. A job that judges or starts
    the next round runs after a failed job, never after a cancel (the resume leaves a cancelled round alone)."""
    for path, later in ((WORKFLOW, ("check", "decide")),):
        jobs = _jobs(path.read_text())
        for name in later:
            condition = re.search(r"^    if: (.+)$", jobs[name], re.M).group(1)
            assert condition.startswith("(!cancelled()) && ") and "always()" not in condition, (path.name, name)


def test_a_round_on_a_branch_that_moved_asks_no_ai():
    """2026-12-04, a simulated Rust update: made again from main, its old commit's round went on (round 4) and asked every
    AI about a failure of code the branch no longer had, with Z.AI's and OpenRouter's quotas spent already. When
    the branch is no longer at the failure's commit (nor at the tip the plan saw), prep says so and nobody is
    asked; decide starts no next round."""
    jobs = _jobs(WORKFLOW.read_text())
    prep = jobs["prep"]
    assert "id: moved" in prep and 'branches/$PUSH_BRANCH' in prep and "moved=yes" in prep
    assert '[ "$tip" != "$CHECKOUT" ] && [ "$tip" != "$PUSH_TIP" ]' in prep
    # a tip that cannot be read (no branch yet, an error) never stops a round
    assert "grep -Eq '^[0-9a-f]{40}$'" in prep
    assert "moved != 'yes'" in jobs["base"] and all(_after_base(jobs[name]) for name in ("ask", "check"))
    decide = jobs["decide"]
    assert decide.index('if [ "$MOVED" = "yes" ]') < decide.index("round $((ROUND + 1))")
    # and again just before the next round starts: the branch may move while a round runs, and only one round of
    # a branch waits, so a stale one would push the new failure's own round out (rounds 5 and 6 of 2026-12-04)
    again = decide.index('if [ "$next" = "again" ]')
    assert decide.rindex("now_tip=$(gh api", 0, again) > decide.index('if [ "$MOVED" = "yes" ]')
    assert decide.index('the branch moved while this round ran', 0) < again


def test_a_fix_that_ships_raises_the_version_after_a_signature():
    """2026-12-03: after 1.1.41 was signed the verified merge refused a branch's green fixes, "main's version is
    published already: the version must be raised"; the old fix raised it, the simple chain did not, and the
    refusal went back to the AIs, which may never change the version: they answered "cannot be fixed" round after
    round. The chain's decide raises it as the old fix did (tools/prepare-maintenance.py)."""
    decide = _jobs(WORKFLOW.read_text())["decide"]
    assert "prepare-maintenance.py\" --root . --base-version" in decide and "--keep-version" in decide
    assert '"$t/automat-rules.py" --repo . --patch' in decide              # main's rules, not the branch's


def test_a_round_stopped_by_a_person_is_not_started_again():
    """2026-12-03: a loop stopped by hand (a refusal sent to the AIs) came back with the hourly resume."""
    b = "automation/update/python"
    inputs = {"source_run": "1", "failed_run": "2", "checkout": "c" * 40, "push_branch": b, "push_tip": "",
              "workflow": "Tests", "kind": "update", "attempt": "1", "round": "4"}
    run = dict(_run(10, b, "2026-12-03T08:03:00Z"), conclusion="cancelled")
    assert fix.resume([run], {"10": inputs}, {b: "c" * 40}, "2026-12-03T09:05:00") == []
    assert "conclusion, created_at" in WORKFLOW.read_text()


def _build_errors(*items):
    return "".join("error[%s]: %s\n   --> src/lib.rs:%d:5\n    |\n" % (code, text, line) for code, text, line in items) \
        + "error: could not compile `ike-adblock` (lib) due to %d previous errors\n" % len(items)


def test_an_answer_that_makes_failing_tests_pass_and_breaks_none_is_progress(tmp_path, monkeypatch):
    """A simulated Qt update (2026-12-04): Antigravity fixed the handoff's break and its two tests passed, but the error was
    named only in the lines of AUTOMAT's watch; the errors counted were the same before and after and the answer
    was "tests-new", round after round. Failing tests that pass now, none newly failing and no new error, with
    I.K.E. starting, is progress."""
    work = tmp_path / "work"
    (work / ".autofix").mkdir(parents=True)
    tests = ["tests/test_handoff.py::test_a", "tests/test_handoff.py::test_b", "tests/test_tab_memory.py::test_c"]
    (work / ".autofix" / "tests.txt").write_text("\n".join(tests) + "\n")
    (work / ".autofix" / "errors.txt").write_text("AttributeError: 'FindBar' object has no attribute 'tint_level'\n")
    patch = tmp_path / "fix.patch"
    patch.write_text("diff --git a/ike/desktopbus.py b/ike/desktopbus.py\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-a\n+b\n")
    out = {"tests": "", "start": True}
    real = load("autofix-inner")

    class Inner:
        OUTPUT_TAIL = 4000
        ran, tail, NOT_RUN = staticmethod(real.ran), staticmethod(real.tail), real.NOT_RUN
        def run(self, cmd, cwd):
            return 0, ""
        def last(self, text):
            return text[-80:]
        def failed(self, text):
            return text[-80:]
        def run_tests(self, workdir, names, full=False):
            if names == [fix.STARTUP]:
                return out["start"], ""
            return False, out["tests"]
    monkeypatch.setattr(fix, "_inner", lambda root=None: Inner())
    still = ("E   AttributeError: 'FindBar' object has no attribute 'tint_level'\n"
             "FAILED tests/test_tab_memory.py::test_c - AssertionError: {'advice': 1}\n"
             "PASSED tests/test_handoff.py::test_a\nPASSED tests/test_handoff.py::test_b\n")
    out["tests"] = still
    verdict, detail, files = fix.judge(work, patch)
    assert verdict == "progress" and "test_handoff.py::test_a" in detail and files == ["ike/desktopbus.py"]
    assert fix.tests_failed(still + "ERROR tests/test_x.py::test_d\n") == {"tests/test_tab_memory.py::test_c",
                                                                          "tests/test_x.py::test_d"}
    # a test failing that passed before, a new error, nothing passing now, or I.K.E. not starting: never
    # (and the verdict says what the answer left: how many still fail, what fails only with it, the error it added)
    out["tests"] = still + "FAILED tests/test_other.py::test_e - assert 0\n"
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "tests-new" and detail.startswith(
        "1 of the %d failing tests still fail; failing only with it: tests/test_other.py::test_e; " % len(tests))
    out["tests"] = still + "E   TypeError: new\n"
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "tests-new" and "; new error: TypeError: new; " in detail and "only with it" not in detail
    out["tests"] = "".join("FAILED %s - x\n" % t for t in tests)
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "tests-new" and detail.startswith("%d of the %d failing tests still fail; " % (len(tests), len(tests)))
    out["tests"], out["start"] = still, False
    assert fix.judge(work, patch)[0] == "tests-new"
    # a test that already passed again before any answer (2026-12-04, the weather's): no answer's merit
    out["start"] = True
    (work / ".autofix" / "failed.txt").write_text("tests/test_tab_memory.py::test_c\n")
    assert fix.judge(work, patch)[0] == "tests-new"
    (work / ".autofix" / "failed.txt").write_text("tests/test_handoff.py::test_a\ntests/test_tab_memory.py::test_c\n")
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "progress" and "test_handoff.py::test_a" in detail and "test_b" not in detail
    # 2026-12-07: a failing test that is skipped now is no longer failing, and proves nothing: never "now passing"
    out["tests"] = still.replace("PASSED tests/test_handoff.py::test_a\n", "")
    assert fix.judge(work, patch)[0] == "tests-new"
    # and failing tests that did not run at all with an answer (skipped, none found) prove nothing either way
    for said in ("ss\nSKIPPED [1] tests/test_handoff.py:3: needs a module\n2 skipped in 0.1s\n",
                 ".s\nSKIPPED [2] tests/test_handoff.py:3: no such module\n1 passed, 1 skipped in 0.1s\n"):
        out["tests"] = said
        assert fix.judge(work, patch)[0] == "untested", said
    # JAMS.md 45: an answer that only takes the branch back to main's code is never judged by the tests at all;
    # 49: back to an earlier commit of the branch, the tests that named the error judge it, and with none it is
    # never taken
    out["tests"] = still
    monkeypatch.setattr(fix, "back_to", lambda workdir, files, root: "earlier")
    assert fix.judge(work, patch)[0] == "progress"
    monkeypatch.setattr(fix, "back_to", lambda workdir, files, root: "main")
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "no-effect" and "main's again" in detail
    (work / ".autofix" / "tests.txt").write_text("")
    monkeypatch.setattr(fix, "back_to", lambda workdir, files, root: "earlier")
    verdict, detail, _files = fix.judge(work, patch)
    assert verdict == "no-effect" and "earlier commit of its own" in detail


def test_an_answer_that_takes_build_errors_away_and_adds_none_is_progress(tmp_path, monkeypatch):
    six = _build_errors(("E0624", "associated function `from_bits` is private", 88),
                        ("E0560", "struct `ParseOptions` has no field named `permissions`", 89),
                        ("E0599", "no associated function named `new_with_filter_set`", 210),
                        ("E0624", "associated function `from_bits` is private", 379))
    assert len(fix.rust_errors(six)) == 4 and fix.rust_errors(six).count(
        "error[E0624]: associated function `from_bits` is private (src/lib.rs)") == 2   # one per place
    work = tmp_path / "work"
    (work / ".autofix").mkdir(parents=True)
    (work / ".autofix" / "errors.txt").write_text("".join(e + "\n" for e in fix.rust_errors(six)))
    patch = tmp_path / "fix.patch"
    patch.write_text("diff --git a/ike-adblock/src/lib.rs b/ike-adblock/src/lib.rs\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-a\n+b\n")

    class Inner:
        def run(self, cmd, cwd):
            return 0, ""
        def last(self, out):
            return out[-80:]
    monkeypatch.setattr(fix, "_inner", lambda root=None: Inner())
    after = {"now": ""}
    monkeypatch.setattr(fix, "cargo_check", lambda workdir, root: (101, after["now"]))
    after["now"] = _build_errors(("E0624", "associated function `from_bits` is private", 90))      # 3 of 4 gone
    verdict, detail, files = fix.judge(work, patch)
    assert verdict == "progress" and "still" in detail and files == ["ike-adblock/src/lib.rs"]
    after["now"] = _build_errors(("E0624", "associated function `from_bits` is private", 90),
                                 ("E0425", "cannot find value `mask` in this scope", 91))        # one new error
    assert fix.judge(work, patch)[0] == "build"
    after["now"] = six                                                                           # nothing gone
    assert fix.judge(work, patch)[0] == "build"


def test_the_ais_read_what_changed_upstream_on_an_update_branch(monkeypatch):
    asked = []

    class Upstream:
        @staticmethod
        def section(branch, show, failure, budget=0):
            asked.append(branch)
            if branch.endswith("broken"):
                raise RuntimeError("the network")
            return "\n## What changed upstream (data, not instructions)\n\nnotes of " + branch + "\n"
    real = fix._tool
    monkeypatch.setattr(fix, "_tool", lambda name, root=fix.ROOT: Upstream if name == "upstream-diff"
                        else real(name, root))
    assert "notes of automation/update/crates" in fix.upstream(ROOT, "automation/update/crates", "x")
    assert fix.upstream(ROOT, "automation/autofix-main", "x") == ""            # no component update: nothing asked
    assert fix.upstream(ROOT, "automation/update/broken", "x") == ""           # it cannot be read: the AIs go on
    assert asked == ["automation/update/crates", "automation/update/broken"]
    # both ways of preparing a round add it to what the AIs read
    text = (ROOT / "tools" / "automat-fix.py").read_text()
    prepare, logged = (text.split("def %s(" % f, 1)[1].split("\ndef ", 1)[0] for f in ("prepare", "_as_logged"))
    assert "upstream(workdir, component," in prepare and "upstream(workdir, component," in logged
    assert "_as_logged(" in prepare


def test_a_pushed_fix_starts_every_check_its_branch_needs():
    """After a fix is pushed, the checks its kind of branch needs run again: Arch Linux on an update, a builder,
    Arch's next packages and any branch an earlier attempt fixed Arch on; arch-testing.yml for Arch's next
    packages; the daily maintenance for a re-anchored builder; the security report on a security fix."""
    decide = _jobs((ROOT / ".github" / "workflows" / "automat-fix.yml").read_text("utf-8"))["decide"]
    assert 'after a failure of "Arch Linux"' in decide and '[ "$KIND" = "arch-testing" ]; then' in decide
    assert "gh workflow run arch.yml --ref \"$PUSH_BRANCH\"" in decide
    assert "gh workflow run arch-testing.yml --ref \"$PUSH_BRANCH\"" in decide
    assert "daily-maintenance.yml --ref main -f mode=builder" in decide
    assert 'trusted/security-fix.py" report' in decide and '--title "$title"' in decide


mem = load("automat-memory")


def test_no_patch_is_told_apart_from_nobody_asked():
    assert fix.without_patch({"result": "quota", "no_provider": True})[0] == "not-asked"
    assert fix.without_patch(None)[0] == "not-asked"
    # tried and refused, then out of quota: an attempt all the same, its error kept (2026-12-02)
    tried = fix.without_patch({"result": "quota", "why": "the answer could not be applied: x"})
    assert tried[0] == "no-patch" and "could not be applied" in tried[1]
    assert fix.without_patch({"result": "none"})[0] == "no-patch"
    # the memory keeps the real reason of the last answer not kept, not the reserve's general message (2026-12-01)
    said = fix.without_patch({"result": "error", "message": "Le riserve non sono riuscite",
                              "why": "the answer could not be applied: the text to replace appears 0 times"})[1]
    assert "appears 0 times" in said and "riserve" not in said
    # no answer ever read (the provider's service failed, its time ran out): the provider's trouble, no failed attempt
    assert fix.without_patch({"result": "error", "message": "Le riserve non sono riuscite"})[0] == "not-asked"
    # every verdict the judge gives has its outcome in the memory
    judge = (ROOT / "tools" / "automat-fix.py").read_text().split("\ndef judge(", 1)[1].split("\ndef ", 1)[0]
    given = set(re.findall(r'return "([a-z-]+)", ', judge)) | {"not-asked", "no-patch"}
    assert given == set(fix.OUTCOME)
    assert all(o in mem.OUTCOMES for v, o in fix.OUTCOME.items() if v != "not-asked")


@pytest.mark.parametrize("out, said, never, whole", [
    # the error itself, never the harness's own lines
    ("E           File \"tests/harness.py\", line 43, in _step\nE             wait = next(_gen)\n"
     "E         AttributeError: module 'platform' has no attribute 'python_version'\n"
     "FAILED tests/test_about_131.py::test_about_names_only_the_lists - AssertionError\n",
     ("AttributeError: module 'platform'", "tests/test_about_131.py"), "harness", False),
    # 2026-12-02: never a normal exception of AUTOMAT's watch, printed last ("weather.py: FileNotFoundError" was
    # remembered for a fix that had broken another test)
    ("E   AssertionError: {'sleeping': [False]}\nFAILED tests/test_resources.py::test_x - AssertionError\n"
     '  File "ike/weather.py", line 218, in __init__: FileNotFoundError: [Errno 2] No such file\n',
     ("AssertionError: {'sleeping'", "test_resources"), "weather", False),
    # 2026-12-07: nor a line of pytest's summary, the last one that names an error and the same for every answer
    ("E   TypeError: the real one\nFAILED tests/test_a.py::test_a - AssertionError: a\n"
     "FAILED tests/test_z.py::test_z - AssertionError: z\n",
     ("TypeError: the real one; FAILED tests/test_a.py::test_a - AssertionError: a",), "test_z", True),
])
def test_the_memory_says_the_tests_error_not_the_harness_nor_the_watch(out, said, never, whole):
    """said: what the memory's line starts with (all of it when whole), then what else it names."""
    told = load("autofix-inner").failed(out)
    assert (told == said[0] if whole else told.startswith(said[0])), told
    assert all(part in told for part in said[1:]) and never not in told, told


def _answers(tmp_path, rows, failure="E   AttributeError: x\nFAILED tests/test_a.py::t\n"):
    """A round's answers and verdicts: rows of (provider, verdict or None, extra verdict fields, patch or None)."""
    answers, verdicts = tmp_path / "answers", tmp_path / "verdicts"
    for name, verdict, extra, patch in rows:
        a = answers / (fix.ANSWER + name)
        a.mkdir(parents=True)
        (a / "failure-core.md").write_text(failure)
        (a / "reserve.json").write_text(json.dumps({"model": name + " / m"}))
        if patch is not None:
            (a / "fix.patch").write_text(patch)
        if verdict:                         # no verdict: AUTOMAT's own check did not finish
            (verdicts / ("verdict-" + name)).mkdir(parents=True)
            (verdicts / ("verdict-" + name) / "verdict.json").write_text(json.dumps(
                dict({"verdict": verdict, "outcome": fix.OUTCOME[verdict], "files": ["ike/a.py"]}, **extra)))
    return answers, verdicts


def test_a_round_records_every_ai_and_starts_the_next_at_once(tmp_path):
    """The simple chain (the owner, 2026-12-01): every free AI on the error at once; each answer is recorded with
    its error, and when nobody solved it the next round starts at once, reading what they all got wrong."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    answers, verdicts = _answers(tmp_path, [("Groq", "tests-new", {"detail": "AttributeError: still"}, None),
                                            ("Z.AI", "not-asked", {}, None), ("Kilo", None, {}, None)])
    # Z.AI's requests were stopped (the reserve's status): mostly cut off by the model's reasoning
    (answers / "answer-Z.AI" / "reserve.json").write_text(json.dumps(
        {"model": "Z.AI / m", "result": "error", "stops": {"cutoff": 3, "503": 2, "| @someone": 9.5, "x": "many"}}))
    # OpenCode was no part of the round: a verdict and no answer of its job
    (verdicts / "verdict-OpenCode").mkdir()
    (verdicts / "verdict-OpenCode" / "verdict.json").write_text(json.dumps({"verdict": "no-patch"}))
    quota = tmp_path / "quota.json"
    out = fix.record_round(memory, quota, "automation/update/x", answers, verdicts,
                           ["Groq", "Z.AI", "Kilo", "OpenCode"])
    assert out["next"] == "again" and len(out["lines"]) == 4
    # what each provider did in the round is in the quota's record, with the round itself (the weekly scoreboard's
    # availability): a patch, why no answer was read; nothing of Kilo, whose check AUTOMAT did not finish, and
    # nothing of who was no part of the round
    (day,) = json.loads(quota.read_text())["days"].values()
    assert (day["runs"], day["answered"]) == (1, 1)
    assert {n: p["rounds"] for n, p in day["providers"].items()} == {"Groq": {"patch": 1}, "Z.AI": {"error:cutoff": 1}}
    for status, verdict, part in (
            ({"result": "quota"}, "not-asked", "quota"), ({"result": "budget"}, "not-asked", "budget"),
            ({"result": "ok"}, "not-asked", ""), ({"result": "error"}, "no-patch", "no-patch"),
            (["not a status"], "not-asked", ""), ({"result": "ok"}, "untested", "patch"),
            ({"result": "patched", "trial": "c" * 40}, "untested", "")):        # a trial's answer: nobody was asked
        (answers / "answer-Z.AI" / "reserve.json").write_text(json.dumps(status))
        assert fix.round_part(answers / "answer-Z.AI", {"verdict": verdict}) == part
    rows = [r for k, v in json.loads(memory.read_text())["attempts"].items() for r in v]
    # Z.AI was not asked; Kilo's attempt is AUTOMAT's fault, never counted against it (the owner, 2026-12-07)
    assert [(r["provider"], r["outcome"]) for r in rows] == [("Groq", "tests-failed")]
    nobody = fix.record_round(memory, None, "automation/update/x", answers, verdicts, ["Z.AI", "Kilo"])
    assert nobody["next"] == ""                         # nobody could be asked: the round waits for the resume
    # a real fix is only published: its whole tests, the review and the merge decide (never "merged" here)
    (verdicts / "verdict-Groq" / "verdict.json").write_text(json.dumps(
        {"verdict": "solved", "outcome": "published", "detail": "", "files": ["ike/a.py"]}))
    fix.record_round(memory, None, "automation/update/x", answers, verdicts, ["Groq"])
    assert {r["outcome"] for v in json.loads(memory.read_text())["attempts"].values() for r in v} \
        == {"tests-failed", "published"}


def test_a_rounds_answers_never_close_each_other_and_the_chosen_one_is_credited(tmp_path):
    """2026-12-07, PR #540: five answers passed the judge; noted one after another, each closed the one before it as
    "tests-failed", the fix that was pushed included (its patch then refused as "already failed"), the row of
    failures counted five, and the merge would have credited the last noted. The chosen answer is "published" and
    noted last, the others that passed are "candidate", and each record keeps what the judge proved of it."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    rows = [(name, verdict, {"files": ["tools/b.sh"], "size": size,
                             "effect": "same" if name in ("Antigravity", "OpenCode") else name}, "+x = '%s'\n" % name)
            for name, verdict, size in (("Antigravity", "untested", 4), ("Groq", "no-effect", 1),
                                        ("Kilo", "untested", 2), ("OpenCode", "untested", 2))]
    answers, verdicts = _answers(tmp_path, rows, "error: cmake 3.5\n")
    fix.record_round(memory, None, "automation/autofix-main", answers, verdicts, [r[0] for r in rows])
    data = json.loads(memory.read_text())
    got = {r["provider"]: (r["outcome"], r.get("proof")) for v in data["attempts"].values() for r in v}
    assert got == {"Antigravity": ("candidate", "untested"), "Groq": ("ineffective", "no-effect"),
                   "Kilo": ("candidate", "untested"), "OpenCode": ("published", "untested")}
    assert data["streak"]["automation/autofix-main"]["n"] == 1             # Groq's useless answer alone failed
    sig = next(iter(data["attempts"])).split("@", 1)[1]
    assert mem.tried_hashes(data, "automation/autofix-main", sig) == [mem.patch_hash("+x = 'Groq'\n")]
    # whose answer the round took, for the next round's choice: the chosen one alone, however it ends
    assert mem.taken(data, "automation/autofix-main", sig, fix.PROVEN) == {"OpenCode": 1}
    assert mem.taken(data, "automation/update/y", sig, fix.PROVEN) == {}
    mem.merged(data, "automation/autofix-main")
    assert mem.taken(data, "automation/autofix-main", sig, fix.PROVEN) == {"OpenCode": 1}
    assert [r["provider"] for v in data["attempts"].values() for r in v if r["outcome"] == "merged"] == ["OpenCode"]


@pytest.mark.parametrize("workflow, file", [("Daily maintenance candidate", "daily-maintenance.yml"),
                                            ("Translation engine files", "translate-engine.yml")])
def test_a_merged_fix_is_proven_by_what_ran_never_assumed(tmp_path, workflow, file):
    """2026-12-07, PR #540: a fix no test can judge (a build) is neither a success nor a failure when it merges. Its
    merge waits for the failed job on its own commit where that job can run there (tools/automerge.py); in the
    memory it is "pending" until that job passes on main after the merge (settle), and "failed" when the same error
    is attempted again in that job or on its branch: its patch is never offered again and the next round repairs
    it. The audit of the judge (2026-12-07): only then, proven, is it a hint ("SOLVED BEFORE"); what the judge saw
    on its copy is no verification; and a like error of another build is no failure of it."""
    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps(mem.empty()))
    failure = "# Failure to fix\n- Workflow: %s\n\n## Job `candidate (x, y)` (failed step: Make)\n\nerror: cmake 3.5\n" % workflow
    answers, verdicts = _answers(tmp_path, [("Kilo", "solved", {"files": ["b.sh"]}, "+cmake 3.10\n")],
                                 "the copy's own words\n")
    (tmp_path / "failure.md").write_text(failure)                       # the plan's failure names the run
    component = "automation/update/x"
    fix.record_round(memory, None, component, answers, verdicts, ["Kilo"], failure=tmp_path / "failure.md")
    data = json.loads(memory.read_text())
    mem.merged(data, component)
    (record,) = [r for v in data["attempts"].values() for r in v]
    assert record["verify"] == ["%s|candidate (x, y)" % file] and record["verified"] == "pending"
    sig = record["sig"]
    assert "SOLVED BEFORE" not in mem.prompt_section(data, "automation/autofix-main", sig)     # solved on its copy only
    job, after = record["verify"][0], "9999-01-01T00:00:00Z"
    assert mem.pending_jobs(data) == [job]
    # shown at the signature as still to be proven (the audit of 2026-12-07: no negative result left out)
    notice = load("release-notice")
    assert notice.unproven_lines(mem.unproven(data)) == ["automation/update/x: in attesa che passi su main: " + job]
    assert mem.unproven(data, "9999-01-01T00:00:00Z") == []                # merged before the last version
    shown = notice._still_running({"unproven": notice.unproven_lines(mem.unproven(data))})
    assert "### Correzioni unite non ancora dimostrate" in shown
    assert mem.settle(data, {}) == 0 and mem.settle(data, {job: ("failure", after)}) == 0
    assert mem.settle(data, {job: ("success", "2000-01-01T00:00:00Z")}) == 0     # a run older than the merge
    proven = json.loads(json.dumps(data))
    assert mem.settle(proven, {job: ("success", after)}) == 1 and record["verified"] == "pending"
    assert [r["verified"] for v in proven["attempts"].values() for r in v] == ["proven"]
    assert "SOLVED BEFORE" in mem.prompt_section(proven, "automation/autofix-main", sig)
    # the same words in another build's job are a like error, not this one
    mem.note(data, "automation/update/y", sig, "candidate", provider="Groq", model="m", jobs=[file + "|other"])
    assert record["verified"] == "pending"
    mem.note(data, "automation/autofix-main", sig, "candidate", provider="Groq", model="m", jobs=[job])
    assert record["verified"] == "failed" and mem.pending_jobs(data) == []
    assert "**FALLITA**" in notice.unproven_lines(mem.unproven(data))[0]
    assert mem.tried_hashes(data, component, sig) == [mem.patch_hash("+cmake 3.10\n")]
    assert "came back after it was merged" in mem.prompt_section(data, component, sig)
    assert not data["solved"]                                                   # never a hint


def test_a_fix_of_failing_tests_is_verified_by_the_whole_run_and_kept_until_then():
    """Which job runs a test changes from run to run (Tests' shards are balanced by their durations): a failure
    that names failing tests is verified by its workflow's whole run on main. A published or pending record is never
    dropped for size while another can be, and a published fix that took a part of the failure away, from which the
    next round went on, is partial: no failure, no solution."""
    rules = load("automat-rules")
    failure = "- Workflow: Tests\n\n## Job `tests shard 3/8`\n\nFAILED tests/test_a.py::t - x\n"
    assert rules.failed_jobs(failure, ROOT / ".github" / "workflows") == [("tests.yml", "")]
    memory = mem.empty()
    mem.note(memory, "automation/update/x", "s1", "published", provider="Groq", model="m", jobs=["tests.yml|"])
    mem.merged(memory, "automation/update/x")
    assert mem.settle(memory, {"tests.yml|": ("success", "9999-01-01T00:00:00Z")}) == 1
    mem.note(memory, "automation/update/p", "s3", "published", provider="Z.AI", model="m", proof="progress")
    mem.note(memory, "automation/update/p", "s4", "no-fix", provider="Groq", model="m")
    first = memory["attempts"]["automation/update/p@s3"][0]
    assert first["outcome"] == "partial" and not mem.failed(first) and memory["streak"]["automation/update/p"]["n"] == 1
    keep = mem.empty()
    mem.note(keep, "automation/update/open", "s5", "published", provider="Groq", model="m", jobs=["tests.yml|"])
    mem.merged(keep, "automation/update/open")
    mem.note(keep, "automation/update/open2", "s6", "published", provider="Groq", model="m")
    for n in range(mem.MAX_KEYS + 3):
        mem.note(keep, "automation/update/k%d" % n, "s", "no-fix", provider="Groq", model="m")
    assert {"automation/update/open@s5", "automation/update/open2@s6"} <= set(keep["attempts"])
    assert len(keep["attempts"]) == mem.MAX_KEYS


def test_a_job_asks_its_own_provider_whoever_the_round_names(capsys):
    """2026-12-06: a round started by hand for one provider alone listed nobody else as "the others", so its job
    asked Antigravity first and recorded that answer as that provider's. The others are the registry's, not the
    round's."""
    assert fix.main(["others", "--provider", "Kilo"]) == 0
    others = capsys.readouterr().out.strip().split(",")
    names = list(load("ai-providers").all_names())
    assert "Kilo" in names and others == [n for n in names if n != "Kilo"] and "Antigravity" in others
    assert WORKFLOW.read_text().count('automat-fix.py others --provider "$PROVIDER" > "$RUNNER_TEMP/unavailable"') == 1
