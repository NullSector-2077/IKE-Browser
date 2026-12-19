#!/usr/bin/env python3
"""AUTOMAT's replay bench: the free AIs put to the test on known breaks, one attempt at a time (no AI here).

The owner (2026-12-01): "we need to see whether they work, whether they solve problems". AUTOMAT itself
isolates the problem and the AIs repair it; when one fails, its error is recorded and the next attempt
is told, so that no AI repeats it, until the problem is really solved. The bench is that loop, short and
fast: no whole round of the browser's tests, no pull request, nothing merged, nothing released. Its
branch is automation/bench/<case> (background work, tools/ai-quota.py), so it only ever takes what real
updates leave.

A case is one break of a drill's scenario (tools/automat-drill.json: the simulated release, its notes, the
tests it breaks), or a real fault of I.K.E.'s past (tools/automat-bench.json, the owner, 2026-12-01: "the
useful real faults too"): a fix on main whose own tests fail on the code before it and pass with it (checked
once by hand before a fault is listed). Such a case is that code, before the fix, with the fix's tests; the
fix itself is never shown (the AI sees the code at the failure, as for any fault of main). One run of
automat-bench.yml takes the next case not solved yet:

1. prepare (main's code only, no AI, no key): a copy of main with the drill's marker for that case's
   scenario and only that break, the drill's shim installed (tools/automat-drill-shim.py); the break's tests
   run and fail; their failure, the release notes and AUTOMAT's memory of this case (what was tried and
   failed: never to be repeated) go to .autofix/failure.md, and tools/autofix-context.py itself finds the
   code the failure points at (the bench never says where the fix goes: AUTOMAT finds it);
2. ask (the keys, nothing of the AI's runs here): one free provider (the first that has not failed this case
   yet, provider()) answers through tools/autofix-reserve.py, under the house rules of a fix that may reach
   main by itself; its patch is the step's only output;
3. check (no key, a token that only reads): the patch applied to the same copy, then I.K.E.'s rules (the
   patch checker, the static guard on protected code, ruff), the break's tests with the new release and
   again with today's (the marker removed), and I.K.E.'s start (tests/test_startup.py);
4. record (no AI): the attempt in AUTOMAT's memory (automat/memory) under automation/bench/<case>: who, which
   files, how it ended, why, and the patch's fingerprint (a patch that failed is recognised when it comes back); a solved
   case gets its fix as a hint for the same error anywhere. The issue "AUTOMAT: banco di prova" shows the
   scoreboard.

    automat-bench.py cases [--repo DIR]
    automat-bench.py pick --memory FILE [--case ID] [--repo DIR]          (prints the case's id, or nothing)
    automat-bench.py prepare --case ID --workdir DIR --out FILE [--memory FILE] [--repo DIR]
    automat-bench.py provider --case ID --memory FILE --names A,B,C [--default A]
    automat-bench.py check --case ID --workdir DIR --patch FILE --out FILE [--repo DIR]
    automat-bench.py report --memory FILE --out FILE [--repo DIR]
    automat-bench.py verify --case ID --workdir DIR [--repo DIR]     (a real fault, before it is listed)
    automat-bench.py found --workdir DIR          (prints --youtube, --own, --workflow: where AUTOMAT found the error)
    automat-bench.py others --provider NAME       (prints every other provider: a job asks its own only)
    automat-bench.py record --memory FILE --quota FILE --case ID --answers DIR --verdicts DIR --names JSON --out FILE
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "automation/bench/"
STARTUP = "tests/test_startup.py::test_starts_with_new_tab"
LAST = ("qt",)
REAL = "real"
BENCH_ID = {"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@bench", "GIT_COMMITTER_NAME": "bench",
            "GIT_COMMITTER_EMAIL": "bench@bench"}
OUTPUT_TAIL = 6000
TEST_TIMEOUT = 600
ENGINE_SOURCE = "ike-adblock"
ENGINE_BUILT = "vendor/adblock/ike_adblock.abi3.so"     # where the test environment puts the built engine
VERDICTS = ("solved", "progress", "untested", "no-effect", "build", "patch-refused", "guard-refused", "lint", "tests-new",
            "tests-today", "start", "no-patch", "not-asked")


def _tool(name, root=ROOT):
    spec = importlib.util.spec_from_file_location("bench_" + name.replace("-", "_"), Path(root) / "tools" /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cases(root=ROOT):
    """[{"id", "scenario", "break", "tests", "files", "difficulty"}] every break of every drill scenario
    main holds, the order of the scenarios and of their breaks (the drill's data, never its answers)."""
    data = json.loads((Path(root) / "tools" / "automat-drill.json").read_text("utf-8"))
    out = []
    for name, sc in (data.get("scenarios") or {}).items():
        if sc.get("crate"):
            # a simulated crate release needs the AdBlock engine built again with it: only the drill's own branch
            # (GitHub's tests build it) practises it (2026-12-03: the bench took rust-r1, found its tests passing
            # "before any repair" and every provider's job failed)
            continue
        for b in sc.get("breaks") or ():
            if not b.get("tests") or not b.get("id"):
                continue
            out.append({"id": "%s-%s" % (name, b["id"].lower()), "scenario": name, "break": b["id"],
                        "tests": list(b["tests"]), "files": list(b.get("files") or ()),
                        "difficulty": b.get("difficulty", "")})
    bench = Path(root) / "tools" / "automat-bench.json"
    for r in (json.loads(bench.read_text("utf-8")).get(REAL) or ()) if bench.is_file() else ():
        if r.get("id") and r.get("fix") and r.get("tests"):
            out.append({"id": "%s-%s" % (REAL, r["id"]), "scenario": REAL, "break": r["fix"],
                        "tests": list(r["tests"]), "files": list(r.get("files") or ()),
                        "difficulty": r.get("difficulty", "")})
    # the Qt drill last: on 2026-12-01 hints written for its breaks reached the AIs' rules before the owner
    # stopped it, so its cases measure less (the owner: "facciamo in ordine")
    return sorted(out, key=lambda c: c["scenario"] in LAST)


def set_real(workdir, case):
    """The copy at the code before the real fault's fix, with the fix's own tests (git: the fix's two commits
    fetched from the public repository, the copy detached at the parent). Returns "" or why not."""
    fix = case["break"]
    if not re.fullmatch(r"[0-9a-f]{40}", fix):
        return "not a commit: %s" % fix
    code, out = _run(["git", "fetch", "-q", "--depth", "2", "origin", fix], workdir)
    if code != 0:
        return "the fix's commits could not be fetched: " + out[-200:]
    code, out = _run(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", fix], workdir)
    tests = [f for f in out.split() if re.fullmatch(r"tests/[\w/.-]+\.py", f)] if code == 0 else []
    env = dict(os.environ, **BENCH_ID)
    # the fix's tests committed in the copy: the AI's patch and the static guard see only the AI's changes
    for cmd in (["git", "checkout", "-q", "--detach", fix + "^"], ["git", "checkout", "-q", fix, "--", *tests],
                ["git", "commit", "-q", "--allow-empty", "-m", "bench: the fix's tests"]):
        code, out = _run(cmd, workdir, env)
        if code != 0:
            return "the copy could not be set: " + out[-200:]
    return ""


def component(case_id):
    return PREFIX + case_id


def solved(memory, case_id):
    """True when an attempt on this case solved it (the memory's "merged" record)."""
    return any(r.get("outcome") == "merged" for key, records in (memory.get("attempts") or {}).items()
               if key.split("@", 1)[0] == component(case_id) for r in records)


def tried(memory, case_id):
    return sum(len(records) for key, records in (memory.get("attempts") or {}).items()
               if key.split("@", 1)[0] == component(case_id))


def pick(memory, all_cases, wanted=""):
    """The case to try now: the one asked for, else the first not solved with the fewest attempts (so a hard
    case never starves the others), else None."""
    if wanted:
        return next((c for c in all_cases if c["id"] == wanted), None)
    open_ = [c for c in all_cases if not solved(memory, c["id"])]
    if not open_:
        return None
    return min(open_, key=lambda c: (tried(memory, c["id"]), all_cases.index(c)))


def _run(cmd, cwd, env=None, timeout=TEST_TIMEOUT):
    try:
        done = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=timeout)
        return done.returncode, (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as e:
        return 124, "timed out after %d s\n%s" % (timeout, (e.stdout or "") if isinstance(e.stdout, str) else "")


def engine(workdir, root=ROOT):
    """(code, output) of the built AdBlock engine put in the copy. Without it the tests that need it are skipped
    there, and a skipped test counts as passed: a real failure of ad blocking would be called chance and no AI
    asked, and an answer that broke it would pass (found 2026-12-05, before it happened). Root's own engine when
    the sources are the same, else built from the copy's as the test environment builds it; nothing where root
    has none, or the folder holds no engine to build."""
    workdir, root = Path(workdir), Path(root)
    built = root / ENGINE_BUILT
    if not built.is_file() or workdir.resolve() == root.resolve() \
            or not (workdir / ENGINE_SOURCE / "Cargo.toml").is_file():
        return 0, ""
    code, out = _run(["diff", "-rq", "-x", "target", str(root / ENGINE_SOURCE), str(workdir / ENGINE_SOURCE)],
                     workdir)
    if code != 0:
        target = root / ENGINE_SOURCE / "target"
        code, out = _run(["cargo", "build", "--release", "--locked", "--quiet", "--manifest-path",
                          str(workdir / ENGINE_SOURCE / "Cargo.toml"), "--target-dir", str(target)], workdir)
        if code != 0:
            return code, "the AdBlock engine does not build:\n" + out
        built = target / "release" / "libike_adblock.so"
    shutil.copy2(built, workdir / ENGINE_BUILT)
    return 0, ""


KEPT = "prepared"            # in a store (keep): the copy's .autofix/ as its preparation left it
BASIS = "basis.json"         # in a store: what that preparation was made from (basis)


def digest(data):
    """A short fingerprint of bytes or text (a preparation's basis)."""
    import hashlib
    return hashlib.sha256(data if isinstance(data, bytes) else str(data).encode("utf-8")).hexdigest()[:16]


def machine(root=ROOT):
    """What a copy's tests depend on besides its code: this Python and its packages, the system's packages, the
    runner's image and the AdBlock engine built in root."""
    from importlib import metadata
    packages = sorted("%s %s" % (d.metadata["Name"], d.version) for d in metadata.distributions())
    try:
        system = subprocess.run(["dpkg-query", "-W", "-f", "${Package} ${Version} ${Architecture}\n"],
                                capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        system = ""
    built = Path(root) / ENGINE_BUILT
    return {"python": sys.version, "packages": digest("\n".join(packages)), "system": digest(system),
            "image": "%s %s" % (os.environ.get("ImageOS", ""), os.environ.get("ImageVersion", "")),
            "engine": digest(built.read_bytes()) if built.is_file() else ""}


def basis(workdir, inputs, root=ROOT):
    """What one preparation of a copy depends on: the copy's commit, root's (the tools and main's code its normal
    run reads), the preparation's own inputs (inputs: the failure, the memory, the branch...) and the machine. Two
    preparations of the same basis are the same work, and the second one is not done (reuse)."""
    def head(where):
        code, out = _run(["git", "-C", str(where), "rev-parse", "HEAD"], where)
        return out.strip() if code == 0 else ""
    return {"code": {"copy": head(workdir), "root": head(root), "inputs": inputs}, "machine": machine(root)}


def _files(source, dest):
    """The regular files under source copied to dest (never a link: it could point anywhere on the machine)."""
    for path in sorted(Path(source).rglob("*")):
        if path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)):
            target = Path(dest) / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def keep(workdir, store, info, made_from):
    """One preparation's result for the jobs that follow (reuse): the copy's .autofix/, the result (info) and its
    basis (made_from, read before the preparation)."""
    store = Path(store)
    shutil.rmtree(store, ignore_errors=True)
    _files(Path(workdir) / ".autofix", store / KEPT)
    (store / "prepare.json").write_text(json.dumps(info, indent=1) + "\n", "utf-8")
    (store / BASIS).write_text(json.dumps(made_from, indent=1) + "\n", "utf-8")


def reuse(store, workdir, now, same_machine=True):
    """The result kept in store, its .autofix/ put in the copy, when it was made from the basis now: the same code
    and inputs, and the same machine where the copy's tests are run with it (same_machine); None when anything
    differs or is missing, and the copy is prepared again."""
    try:
        kept = json.loads((Path(store) / BASIS).read_text("utf-8"))
        info = json.loads((Path(store) / "prepare.json").read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if kept.get("code") != now["code"] or same_machine and kept.get("machine") != now["machine"]:
        return None
    _files(Path(store) / KEPT, Path(workdir) / ".autofix")
    return info


def run_tests(workdir, tests, env=None, full=False):
    """(passed, output tail) of these tests in the copy, with its AdBlock engine and without a display; full: the
    whole output (the errors are counted on it: 2026-12-02, with many failing tests one error was out of the tail
    and a fix that took it away was judged as having changed nothing). Passed only when they ran and passed
    (ran): pytest ends with 0 when every test was skipped, and a skipped test proves nothing."""
    env = dict(env or os.environ, QT_QPA_PLATFORM="offscreen")
    code, out = engine(workdir)
    if code == 0:
        code, out = _run([sys.executable, "-m", "pytest", "-q", "-rfEsxXp", "-o", "addopts=", "-p", "no:cacheprovider",
                          *tests], workdir, env)
    return ran(out, code) == "passed", out if full else tail(out)


def tail(out):
    """The end of a run's output that the AIs and the records read: without the list of passed tests (run_tests asks
    for it to tell a passed test from a skipped one), which would push the errors out."""
    return re.sub(r"(?m)^PASSED \S+\n?", "", out or "")[-OUTPUT_TAIL:]


# a verdict on tests that did not run here: no proof either way (the whole run on the branch judges)
NOT_RUN = "the failing tests did not run here (%s: skipped, or none found): no proof either way"
# pytest's last line ("2 passed, 1 skipped in 0.12s") and the reasons -rsx lists ("SKIPPED [1] file:3: reason")
_SUMMARY = re.compile(r"^=*\s*((?:\d+ \w+(?:, )?)+) in [\d.]+s\b", re.M)
_SKIPPED = re.compile(r"^SKIPPED \[\d+\] [^:\n]+(?::\d+)?: (.*)$", re.M)


def ran(out, code=0):
    """What a run of tests proves, read from its whole output (run_tests full) and exit code: "passed" (they ran
    and passed; a skip only where the environment's own reason is known, tools/test-categories.py EXPECTED_SKIPS),
    "failed", "partial" (some passed, others were skipped or expected to fail for another reason: no proof) or
    "not-run" (none passed: every one skipped, or none found)."""
    counts = {}
    for found in _SUMMARY.findall(out or "")[-1:]:
        counts = {word: int(n) for n, word in re.findall(r"(\d+) (\w+)", found)}
    if code not in (0, 4, 5) or counts.get("failed") or counts.get("error") or counts.get("errors") or \
            not (counts or "no tests ran" in (out or "")):
        return "failed"
    if not counts.get("passed"):
        return "not-run"
    known = [p for p, _ in _tool("test-categories").EXPECTED_SKIPS]
    unknown = [r for r in _SKIPPED.findall(out) if not any(re.search(p, r.strip()) for p in known)]
    return "partial" if unknown or counts.get("xfailed") else "passed"


def set_release(workdir, case, root=ROOT, on=True):
    """The drill's simulated release in the copy, for this case's break only (on), or today's (off)."""
    drill = _tool("automat-drill", root)
    workdir = Path(workdir)
    if not on:
        (workdir / drill.MARKER).unlink(missing_ok=True)
        return
    data = drill.load(root)
    sc = json.loads(json.dumps(data["scenarios"][case["scenario"]]))
    sc["breaks"] = [b for b in sc["breaks"] if b.get("id") == case["break"]]
    one = {"schema": data.get("schema", 1), "scenarios": {case["scenario"]: sc}}
    (workdir / drill.MARKER).write_text(json.dumps(drill.marker(case["scenario"], sc, "bench-" + case["id"],
                                                                "", ""), indent=2) + "\n", "utf-8")
    (workdir / drill.DATA).write_text(json.dumps(drill.branch_data(one, case["scenario"]), indent=2) + "\n",
                                      "utf-8")


def failure_text(case, output, notes, memory_section):
    """.autofix/failure.md: the tests' failure as the logs show it, the release notes, and AUTOMAT's memory."""
    what = ("Tests failed on main" if case["scenario"] == REAL
            else "Tests failed after an update of a component (%s)" % case["scenario"])
    head = ("%s: the failing tests and their output follow.\n\n"
            "FAILED %s\n\n```text\n%s\n```\n" % (what, "\nFAILED ".join(case["tests"]), output.strip()))
    if notes:
        head += "\n## What changed upstream (the component's release notes)\n\n```text\n%s\n```\n" % notes.strip()
    return head + (memory_section or "")


def prepare(case, workdir, memory, root=ROOT):
    """The broken copy and its .autofix/ (failure.md, context.md, related.txt, tried.txt). Returns
    {"ok", "why", ...}: not ok when the break's tests already pass (the case cannot be practised)."""
    workdir = Path(workdir)
    if case["scenario"] == REAL:
        why = set_real(workdir, case)
        if why:
            return {"ok": False, "why": why}
        notes = ""
    else:
        drill = _tool("automat-drill", root)
        set_release(workdir, case, root)
        drill.install_shim(workdir)                  # it needs the marker; then today's release for a moment:
        # the same tests with today's release first: what AUTOMAT's watch sees while they pass is normal
        # (tests/conftest.py), so the failing run's report names the places that are not
        set_release(workdir, case, root, on=False)
        normal = workdir / ".autofix" / "normal.txt"
        normal.parent.mkdir(exist_ok=True)
        run_tests(workdir, case["tests"], dict(os.environ, AUTOMAT_RAISED_NORMAL_OUT=str(normal)))
        env = dict(os.environ, AUTOMAT_RAISED_NORMAL=str(normal))
        set_release(workdir, case, root)
        # the case's setup committed in the copy, as a drill's branch carries it: the AI's diff, read by the rules
        # in its work tree, is then the AI's own (2026-12-02: the setup's files were read as the AI's change of a
        # tool, and every answer was refused)
        _run(["git", "add", "--", drill.MARKER, drill.DATA], workdir)
        _run(["git", "commit", "-q", "--allow-empty", "-m", "bench: the case's simulated release"], workdir,
             dict(os.environ, **BENCH_ID))
        notes = "\n".join(drill.load(root)["scenarios"][case["scenario"]].get("notes") or [])
    passed, output = run_tests(workdir, case["tests"], env if case["scenario"] != REAL else None)
    if passed:
        return {"ok": False, "why": "the case's tests pass before any repair: nothing to repair"}
    if ran(output) != "failed":
        return {"ok": False, "why": "the case's tests do not run here (%s): its failure cannot be shown" % ran(output)}
    mem = _tool("automat-memory", root)
    probe = failure_text(case, output, notes, "")
    sig = mem.signature(probe)
    auto = workdir / ".autofix"
    auto.mkdir(exist_ok=True)
    text = failure_text(case, output, notes, mem.prompt_section(memory, component(case["id"]), sig))
    (auto / "failure.md").write_text(text, "utf-8")
    (auto / "failure-core.md").write_text(probe, "utf-8")        # the record's signature: never the memory's lines
    (auto / "tried.txt").write_text("\n".join(mem.tried_hashes(memory, component(case["id"]), sig)) + "\n", "utf-8")
    code, out = _run([sys.executable, str(Path(root) / "tools" / "autofix-context.py"), "--repo", str(workdir),
                      "--failure", str(auto / "failure.md"), "--out-dir", str(auto), "--no-recent"], workdir)
    return {"ok": code == 0, "why": "" if code == 0 else "the context could not be made: " + out[-300:],
            "case": case, "signature": sig, "component": component(case["id"])}


def provider(memory, case, names, default=""):
    """The free provider of this attempt: the rotation's (default, else the first name), unless it already
    failed this case and another has not, over every signature the case had."""
    mem = _tool("automat-memory")
    default = default or (names[0] if names else "")
    failed = set()
    for key, records in (memory.get("attempts") or {}).items():
        if key.split("@", 1)[0] == component(case["id"]):
            failed |= {r.get("provider") for r in records if r.get("outcome") in mem.FAILED}
    for n in ([default] if default in names else []) + [n for n in names if n != default]:
        if n not in failed:
            return n
    # every provider failed it once: the one that failed it longest ago, in the rotation's order
    return default


# what the reserve's status says when it left no patch (tools/autofix-reserve.py "result")
NOT_ASKED = ("quota", "budget", "nokey", "unavailable", "policy")


def without_patch(status):
    """(verdict, detail) when the AI left no patch, from the reserve's status: nobody could be asked (the free
    quotas, no key: no attempt, nothing recorded), or no usable fix at all."""
    result = str((status or {}).get("result") or "")
    # the real reason of the last answer not kept (tools/autofix-reserve.py LAST), else the reserve's message
    said = " ".join(str((status or {}).get("why") or (status or {}).get("message") or "").split())[:240]
    # an answer was given and not kept (its reason, why), even if the quota ran out after it: an attempt, whose
    # error the memory keeps (2026-12-02: two AIs refused, then out of quota, were recorded as never asked)
    if (status or {}).get("why") and (result in NOT_ASKED or (status or {}).get("no_provider")):
        return "no-patch", "no usable fix: " + said
    if (status or {}).get("no_provider") or result in NOT_ASKED or not result:
        return "not-asked", said or "no free provider could be asked now"
    if result == "error" and not (status or {}).get("why"):
        # no answer was ever read (an error of the provider's service, its time ran out): the provider's trouble,
        # never counted as the model's failure to fix (2026-12-07; until then a "no usable fix" attempt)
        return "not-asked", "the provider did not answer (an error of its service, or its time ran out)"
    if result == "none":
        return "no-patch", "it answered that it cannot be fixed in the code" + (": " + said if said else "")
    return "no-patch", "no usable fix (%s)" % result + (": " + said if said else "")


def check(case, workdir, patch, root=ROOT, status=None):
    """(verdict, detail, files) of the AI's patch on the broken copy (no key here). The order is the merge's:
    I.K.E.'s rules first, then the tests."""
    workdir = Path(workdir)
    if not patch or not Path(patch).is_file() or not Path(patch).read_text("utf-8", "replace").strip():
        verdict, detail = without_patch(status)
        return verdict, detail, []
    files = sorted(set(re.findall(r"^diff --git a/(\S+) b/", Path(patch).read_text("utf-8", "replace"), re.M)))
    # AUTOMAT's simple rules (tools/automat-rules.py, the owner, 2026-12-01): only I.K.E.'s own code, YouTube's ad
    # blocking only when the watch found the error there; then the tests judge
    rules = [sys.executable, str(Path(root) / "tools" / "automat-rules.py"), "--repo", str(workdir), "--patch",
             str(patch)]
    rules += found_in(workdir)
    code, out = _run(rules, workdir)
    if code != 0:
        return "patch-refused", _last(out), files
    env = dict(os.environ, **BENCH_ID)
    for cmd in (["git", "add", "-A", "--", *files], ["git", "commit", "-q", "-m", "bench: the AI's patch"]):
        code, out = _run(cmd, workdir, env)
        if code != 0:
            return "patch-refused", "the patch could not be committed: " + _last(out), files
    py = [f for f in files if f.endswith(".py")]
    if py:
        code, out = _run(["ruff", "check", *py], workdir)
        if code != 0:
            return "lint", _last(out), files
    passed, out = run_tests(workdir, case["tests"])
    if not passed and ran(out) != "failed":
        return "untested", NOT_RUN % ran(out), files
    if not passed:
        return "tests-new", ("" if case["scenario"] == REAL else "with the new release: ") + _failed(out), files
    if case["scenario"] == REAL:                     # a fault of main: no release to go back to
        passed, out = run_tests(workdir, [STARTUP])
        return ("solved", "", files) if passed else ("start", "I.K.E. does not start with it: " + _failed(out), files)
    set_release(workdir, case, root, on=False)
    passed, out = run_tests(workdir, case["tests"])
    if not passed:
        return "tests-today", "with today's release (Arch Linux runs it): " + _failed(out), files
    passed, out = run_tests(workdir, [STARTUP])
    if not passed:
        return "start", "I.K.E. does not start with it: " + _failed(out), files
    return "solved", "", files


def verify(case, workdir, root=ROOT):
    """(ok, why) for a real fault before it is listed: its tests fail on the code before the fix, and the fix
    itself (its changes outside tests/, never shown to an AI) passes the whole check, I.K.E.'s rules included:
    a fault that only a change the house rules refuse can repair measures the rules, not the AIs."""
    info = prepare(case, workdir, {"attempts": {}, "solved": {}}, root)
    if not info["ok"]:
        return False, info["why"]
    code, out = _run(["git", "diff", case["break"] + "^", case["break"], "--", ".", ":(exclude)tests",
                      ":(exclude)docs", ":(exclude)*.md"], workdir)        # the code only, not its notes
    gold = Path(workdir) / ".autofix" / "fix.patch"
    gold.write_text(out if code == 0 else "", "utf-8")
    verdict, detail, _ = check(case, workdir, gold, root)
    gold.unlink(missing_ok=True)
    return verdict == "solved", "%s%s" % (verdict, (": " + detail) if detail else "")


def found_in(workdir, branch=""):
    """Where AUTOMAT's watch found the error, as the options of tools/automat-rules.py: --youtube (YouTube's ad
    blocking, rule 2), --own (one of AUTOMAT's own tools an AI may repair, rule 7) and --workflow (a workflow whose
    own step the plan found at fault, rule 10), when one of them is among the first files involved
    (.autofix/related.txt); --proof on the weekly fingerprinting proof's own fix branch (rule 8: the plan sends only
    the proof's failure there); --reserved and its part on a reserved part's own branch (rule 11)."""
    rules = _tool("automat-rules")
    part = rules.reserved_part(branch)
    proof = (["--proof"] if branch == rules.PROOF_FIX else []) + (["--reserved", part] if part else [])
    try:
        first = (Path(workdir) / ".autofix" / "related.txt").read_text("utf-8").split()[:3]
    except OSError:
        return proof
    return [option for option, there in (("--youtube", rules.YOUTUBE.__contains__), ("--own", rules.own_tool),
                                         ("--workflow", rules.own_workflow))
            if any(there(path) for path in first)] + proof


def _failed_jobs(failure, root):
    """The note's arguments of a real branch's round: the failure's failed jobs (--job, tools/automat-rules.py
    failed_jobs; the plan's own failure, which names the run, else the copy's). Their next success on main after a
    merge proves the published fix, and the same error attempted again in one of them shows it did not hold."""
    try:
        text = Path(failure).read_text("utf-8", "replace")
    except OSError:
        return []
    jobs = _tool("automat-rules", root).failed_jobs(text, Path(root) / ".github" / "workflows")
    return [arg for job in jobs for arg in ("--job", "%s|%s" % job)]


def answer_model(status):
    """Who wrote an answer, "Provider / model", as its reserve.json says (the judge's verdict.json and the memory's
    record read it here); "" when it is not there."""
    try:
        return str(json.loads(Path(status).read_text("utf-8")).get("model") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def record_round(memory_path, quota_path, case_id, answers, verdicts, names, root=ROOT, component_="", failure=""):
    """Every provider's attempt of this round into AUTOMAT's memory (tools/automat-memory.py note, as the record of
    one attempt always was) and its use into the quota (tools/ai-quota.py merge): {"lines", "next"}. next is
    "again" when somebody was asked (the next round starts at once: this case again, or the next one when it is
    solved), "" when nobody could be asked."""
    lines, asked = [], False
    real = bool(component_)                             # a real failure's branch: "solved" is published, not merged
    component_ = component_ or component(case_id)       # a real failure's branch (tools/automat-fix.py), or the case's
    case_id = case_id or component_
    # the round's chosen answer is the one "published", and it is noted last: a note closes the component's earlier
    # published fix, and must never close another answer of the same round (2026-12-07, PR #540: the fix pushed was
    # recorded "tests-failed" by the four answers noted after it, and its patch refused as "already failed")
    judge = _tool("automat-fix", root)
    chosen = judge.choose(verdicts, names)
    for name in [n for n in names if n != chosen] + [n for n in names if n == chosen]:
        a = Path(answers) / ("bench-" + name)
        try:
            verdict = json.loads((Path(verdicts) / ("verdict-" + name) / "verdict.json").read_text("utf-8"))
        except (OSError, ValueError):
            # AUTOMAT's own check did not finish: not the AI's error, never counted against it (the owner, 2026-12-07)
            verdict = {"verdict": "not-asked", "detail": "AUTOMAT's check did not finish"}
        if (a / "usage.json").is_file() and quota_path:
            _run([sys.executable, "-I", str(Path(root) / "tools" / "ai-quota.py"), "merge", "--state",
                  str(quota_path), "--delta", str(a / "usage.json")], Path(memory_path).parent)
        if verdict.get("verdict") == "not-asked" or not (a / "failure-core.md").is_file():
            lines.append("%s: %s not asked now (%s)" % (case_id, name, str(verdict.get("detail", ""))[:120]))
            continue
        asked = True
        provider_, _, model = answer_model(a / "reserve.json").partition(" / ")
        outcome = verdict.get("outcome") or "no-fix"
        if verdict.get("verdict") in judge.PROVEN and name != chosen:
            outcome = "candidate"           # it passed too: the model's ability is kept, nothing of it was pushed
        cmd = [sys.executable, "-I", str(Path(root) / "tools" / "automat-memory.py"), "note", "--memory",
               str(memory_path), "--component", component_, "--failure", str(a / "failure-core.md"),
               "--outcome", outcome, "--proof", str(verdict.get("verdict") or ""),
               "--provider", provider_ or name, "--model", model,
               "--files", ",".join(verdict.get("files") or [])[:400],
               "--detail", ("%s: %s" % (verdict.get("verdict"), verdict.get("detail") or "")).strip(": ")[:300]]
        for patch in (a / "bench.patch", a / "fix.patch"):      # the bench's answer, the simple chain's
            if patch.is_file():
                cmd += ["--patch", str(patch)]
                break
        if (a / "summary.md").is_file():
            cmd += ["--summary", str(a / "summary.md")]
        if real:
            cmd += _failed_jobs(failure or a / "failure-core.md", root)
        code, out = _run(cmd, Path(memory_path).parent)
        if code != 0:
            raise RuntimeError("the memory could not be written: " + out[-300:])
        if verdict.get("verdict") == "solved" and name == chosen and not real:
            # a case of the bench is solved here; a real branch's fix is only published (its whole tests, the
            # review and the merge decide; 2026-12-02: the drill's fix was recorded as merged and was refused)
            _run([sys.executable, "-I", str(Path(root) / "tools" / "automat-memory.py"), "merged", "--memory",
                  str(memory_path), "--component", component_], Path(memory_path).parent)
        lines.append("%s: %s %s: %s %s" % (case_id, provider_ or name, model, verdict.get("verdict"),
                                           str(verdict.get("detail") or "")[:200]))
    # the watchdog of a real branch (tools/ai-quota.py ran: days with no free provider at all, read by the owner's
    # notices): whether anybody could be asked in this round
    if quota_path and component_:
        _run([sys.executable, "-I", str(Path(root) / "tools" / "ai-quota.py"), "ran", "--state", str(quota_path),
              "--result", "answered" if asked else "no-provider", "--component", component_],
             Path(memory_path).parent)
    # somebody answered: the next round at once, on this case again or, solved, on the next one (pick); nobody could
    # be asked (the quotas, real work, a release): the hourly run tries again
    return {"lines": lines, "next": "again" if asked else ""}


def _last(out, limit=300):
    lines = [ln.strip() for ln in (out or "").splitlines() if ln.strip()]
    return " | ".join(lines[-3:])[-limit:]


ERROR_NAME = re.compile(r"\b\w*(?:Error|Exception)\b: ")


def _failed(out, limit=300):
    """What went wrong, for the memory the next AI reads: the error itself (its last "...Error: ..." line, as
    raised inside the browser), and the test that failed; never the harness's own lines."""
    lines = [ln.strip() for ln in (out or "").splitlines()]
    # (not a line of AUTOMAT's watch, 'File "ike/x.py", line N, in f: ...Error': where exceptions were raised, often
    # normal ones; 2026-12-02 the memory said "weather.py: FileNotFoundError" for a fix that broke another test)
    # (nor a line of pytest's summary, "FAILED test - AssertionError: ...": 2026-12-07, with a dozen failing tests
    # it was the last line that names an error, and every refused answer was remembered by the same test)
    errors = [re.sub(r"^E\s+", "", ln) for ln in lines
              if ERROR_NAME.search(ln) and not ln.startswith(('File "', "FAILED ", "ERROR "))]
    tests = [ln for ln in lines if ln.startswith(("FAILED ", "ERROR "))]
    said = "; ".join(([errors[-1]] if errors else []) + tests[:1])
    return (said or _last(out))[:limit]


# the memory's outcome of each verdict (tools/automat-memory.py OUTCOMES)
OUTCOME = {"solved": "published", "progress": "published", "untested": "published", "no-effect": "ineffective",
           "build": "tests-failed",
           "patch-refused": "guard-refused", "guard-refused": "guard-refused",
           "lint": "tests-failed", "tests-new": "tests-failed", "tests-today": "tests-failed",
           "start": "tests-failed", "no-patch": "no-fix", "not-asked": ""}
SAY = {"solved": "**risolto**", "progress": "un errore risolto, ne restano altri",
       "untested": "passa i controlli rapidi, decide l'operazione fallita rifatta",
       "no-effect": "cambia solo commenti o documenti (inutile)", "ineffective": "inutile, non cambia niente che giri",
       "candidate": "ha superato il giudice, scelta un'altra risposta", "build": "non si compila",
       "patch-refused": "patch rifiutata dalle regole", "guard-refused":
       "codice protetto cambiato (rifiutato)", "lint": "errore di stile", "tests-new": "la prova fallisce ancora",
       "tests-today": "rompe la versione di oggi", "start": "I.K.E. non parte", "no-patch": "nessuna risposta",
       "no-fix": "nessuna correzione", "tests-failed": "prove fallite", "published": "risolto (da confermare)",
       "merged": "**risolto**", "review-rejected": "rifiutato dai revisori", "merge-refused": "rifiutato al merge"}


def report(memory, all_cases):
    """The scoreboard, in Italian for the owner: each case, how many attempts, by whom, how they ended."""
    lines = ["**AUTOMAT: banco di prova delle AI gratuite** (nessuna azione richiesta)", "",
             "Ogni ora AUTOMAT prende un guasto finto, trova da solo il codice coinvolto e chiede a una AI gratuita "
             "di ripararlo. Poi controlla la riparazione con le regole di I.K.E. e le prove. Se l'AI sbaglia, "
             "l'errore resta nella memoria di AUTOMAT e il tentativo dopo lo vede, così non lo ripete. Niente di "
             "questo entra in `main` o arriva agli utenti.", "",
             "| Guasto | Difficoltà | Tentativi | Esito | Chi l'ha risolto |", "|---|---|---|---|---|"]
    detail = []
    for c in all_cases:
        recs = sorted((r for key, rs in (memory.get("attempts") or {}).items()
                       if key.split("@", 1)[0] == component(c["id"]) for r in rs),
                      key=lambda r: (r.get("at") or r.get("date") or ""))
        win = next((r for r in recs if r.get("outcome") == "merged"), None)
        state = "**risolto**" if win else ("in corso" if recs else "non ancora provato")
        who = "%s / %s (tentativo %d)" % (win.get("provider") or "?", win.get("model") or "?",
                                          recs.index(win) + 1) if win else "-"
        lines.append("| %s | %s | %d | %s | %s |" % (c["id"], c["difficulty"] or "-", len(recs), state, who))
        for i, r in enumerate(recs, 1):
            detail.append("- %s, tentativo %d, %s / %s: %s%s" % (
                c["id"], i, r.get("provider") or "?", r.get("model") or "?",
                SAY.get(r.get("outcome"), r.get("outcome")),
                (" (%s)" % str(r.get("detail"))[:160].replace("|", "/"))
                if r.get("detail") and r.get("outcome") != "merged" else ""))
    lines += ["", "### Ogni tentativo", ""] + (detail or ["Ancora nessuno."])
    return "\n".join(lines) + "\n\n<!-- automat-bench -->\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("cases", "pick", "prepare", "provider", "check", "report", "verify", "found",
                                     "others", "record"))
    ap.add_argument("--provider", default="", help="others: this job's provider")
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--memory")
    ap.add_argument("--case", default="")
    ap.add_argument("--workdir")
    ap.add_argument("--branch", default="", help="found: the branch the fix goes to")
    ap.add_argument("--out")
    ap.add_argument("--patch")
    ap.add_argument("--names", default="")
    ap.add_argument("--default", default="")
    ap.add_argument("--status", help="the reserve's status (tools/autofix-reserve.py --status)")
    ap.add_argument("--quota", help="record: the quota's state (tools/ai-quota.py) the round's use goes to")
    ap.add_argument("--answers", help="record: the providers' answers, one folder bench-<provider> each")
    ap.add_argument("--verdicts", help="record: the checks' verdicts, one folder verdict-<provider> each")
    a = ap.parse_args(argv)
    root = Path(a.repo)
    if a.cmd == "found":                        # where AUTOMAT found the error, for the reserves and the rules
        print(" ".join(found_in(a.workdir, a.branch)))
        return 0
    if a.cmd == "others":
        # every provider of the registry, not the round's: a round started by hand for one provider alone
        # listed nobody else, so the job asked Antigravity first and recorded its answer as that provider's
        print(",".join(n for n in _tool("ai-providers", root).all_names() if n != a.provider))
        return 0
    all_cases = cases(root)
    if a.cmd == "record":
        names = json.loads(a.names) if a.names.startswith("[") else [n for n in a.names.split(",") if n]
        out = record_round(a.memory, a.quota, a.case, a.answers, a.verdicts, names, root)
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", "utf-8")
        return 0
    mem = _tool("automat-memory", root)
    memory = mem.load(a.memory) if a.memory else mem.empty()
    if a.cmd == "cases":
        print(json.dumps(all_cases, indent=1))
        return 0
    if a.cmd == "pick":
        c = pick(memory, all_cases, a.case)
        print(c["id"] if c else "")
        return 0
    if a.cmd == "report":
        Path(a.out).write_text(report(memory, all_cases), "utf-8")
        return 0
    case = next((c for c in all_cases if c["id"] == a.case), None)
    if case is None:
        print("no such case: %s" % a.case, file=sys.stderr)
        return 2
    if a.cmd == "provider":
        print(provider(memory, case, [n for n in a.names.split(",") if n], a.default))
        return 0
    if a.cmd == "verify":
        ok, why = verify(case, a.workdir, root)
        print("%s: %s" % (case["id"], "can be listed" if ok else "not listed (%s)" % why))
        return 0 if ok else 1
    if a.cmd == "prepare":
        info = prepare(case, a.workdir, memory, root)
        Path(a.out).write_text(json.dumps(info, indent=1) + "\n", "utf-8")
        print(info["why"] or "prepared: %s" % case["id"])
        return 0 if info["ok"] else 1
    status = None
    if a.status:
        try:
            status = json.loads(Path(a.status).read_text("utf-8"))
        except (OSError, ValueError):
            status = None
    verdict, detail, files = check(case, a.workdir, a.patch, root, status)
    Path(a.out).write_text(json.dumps({"case": case["id"], "verdict": verdict, "outcome": OUTCOME[verdict],
                                       "detail": detail, "files": files}, indent=1) + "\n", "utf-8")
    print("%s: %s%s" % (case["id"], verdict, (" (%s)" % detail) if detail else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
