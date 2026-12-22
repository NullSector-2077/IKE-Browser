#!/usr/bin/env python3
"""The tests a fix of AUTOMAT answers, and what a run of them proves (no AI here).

- **The tests that failed** (failing_tests): the ids of the failing tests of the description; only ids of a safe
  shape. The simple chain runs them first on each fix (tools/automat-fix.py).
- **A run of them** (run_tests): in a copy of the branch, with its AdBlock engine and without a display; what it
  proves (ran: a skipped test proves nothing), the end of its output the AIs read (tail) and the error it names
  (failed).

    autofix-inner.py tests --failure FILE [--out FILE]       (the test ids, one per line)
"""

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TEST_ID = re.compile(r"^(?:FAILED|ERROR) (tests/[\w./-]+\.py(?:::\w+)*(?:\[[^\]\n]{0,200}\])?)(?=\s|$)")
SAFE_TEST_ID = re.compile(r"^tests/[\w./-]+\.py(?:::[A-Za-z_][\w]*){0,3}(?:\[[\w., -]{0,120}\])?$")
MAX_TESTS = 25
OUTPUT_TAIL = 6000
TEST_TIMEOUT = 600
ENGINE_SOURCE = "ike-adblock"
ENGINE_BUILT = "vendor/adblock/ike_adblock.abi3.so"     # where the test environment puts the built engine
# a verdict on tests that did not run here: no proof either way (the whole run on the branch judges)
NOT_RUN = "the failing tests did not run here (%s: skipped, or none found): no proof either way"
# pytest's last line ("2 passed, 1 skipped in 0.12s") and the reasons -rsx lists ("SKIPPED [1] file:3: reason")
_SUMMARY = re.compile(r"^=*\s*((?:\d+ \w+(?:, )?)+) in [\d.]+s\b", re.M)
_SKIPPED = re.compile(r"^SKIPPED \[\d+\] [^:\n]+(?::\d+)?: (.*)$", re.M)
ERROR_NAME = re.compile(r"\b\w*(?:Error|Exception)\b: ")


def failing_tests(failure, limit=MAX_TESTS):
    """The ids of the failing tests of the description (not of the notes the plan adds to it). Only ids of a
    safe shape."""
    head = re.split(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                    r"|The fix of this attempt's last round|Every error of the failed step)", failure or "")[0]
    ids = [m.group(1) for m in (TEST_ID.match(line.strip()) for line in head.splitlines()) if m]
    out = []
    for i in ids:
        i = re.sub(r"\s+-\s.*$", "", i).strip()
        if SAFE_TEST_ID.match(i) and ".." not in i and i not in out:
            out.append(i)
    return out[:limit]


def _test_categories():
    spec = importlib.util.spec_from_file_location("inner_test_categories", ROOT / "tools" / "test-categories.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(cmd, cwd, env=None, timeout=TEST_TIMEOUT):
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
    code, out = run(["diff", "-rq", "-x", "target", str(root / ENGINE_SOURCE), str(workdir / ENGINE_SOURCE)],
                    workdir)
    if code != 0:
        target = root / ENGINE_SOURCE / "target"
        code, out = run(["cargo", "build", "--release", "--locked", "--quiet", "--manifest-path",
                         str(workdir / ENGINE_SOURCE / "Cargo.toml"), "--target-dir", str(target)], workdir)
        if code != 0:
            return code, "the AdBlock engine does not build:\n" + out
        built = target / "release" / "libike_adblock.so"
    shutil.copy2(built, workdir / ENGINE_BUILT)
    return 0, ""


def run_tests(workdir, tests, env=None, full=False):
    """(passed, output tail) of these tests in the copy, with its AdBlock engine and without a display; full: the
    whole output (the errors are counted on it: 2026-12-02, with many failing tests one error was out of the tail
    and a fix that took it away was judged as having changed nothing). Passed only when they ran and passed
    (ran): pytest ends with 0 when every test was skipped, and a skipped test proves nothing."""
    env = dict(env or os.environ, QT_QPA_PLATFORM="offscreen")
    code, out = engine(workdir)
    if code == 0:
        code, out = run([sys.executable, "-m", "pytest", "-q", "-rfEsxXp", "-o", "addopts=", "-p", "no:cacheprovider",
                         *tests], workdir, env)
    return ran(out, code) == "passed", out if full else tail(out)


def tail(out):
    """The end of a run's output that the AIs and the records read: without the list of passed tests (run_tests asks
    for it to tell a passed test from a skipped one), which would push the errors out."""
    return re.sub(r"(?m)^PASSED \S+\n?", "", out or "")[-OUTPUT_TAIL:]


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
    known = [p for p, _ in _test_categories().EXPECTED_SKIPS]
    unknown = [r for r in _SKIPPED.findall(out) if not any(re.search(p, r.strip()) for p in known)]
    return "partial" if unknown or counts.get("xfailed") else "passed"


def last(out, limit=300):
    lines = [ln.strip() for ln in (out or "").splitlines() if ln.strip()]
    return " | ".join(lines[-3:])[-limit:]


def failed(out, limit=300):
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
    return (said or last(out))[:limit]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tests")
    t.add_argument("--failure", required=True)
    t.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        ids = failing_tests(Path(a.failure).read_text("utf-8", "replace"))
    except OSError:
        ids = []
    if a.out:
        Path(a.out).write_text("".join(i + "\n" for i in ids), "utf-8")
    print("the failing tests to run first: %d" % len(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
