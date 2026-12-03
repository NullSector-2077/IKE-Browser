#!/usr/bin/env python3
"""The tests a fix of AUTOMAT answers, and what they say about it (no AI here).

- **The tests that failed** (failing_tests): the ids of the failing tests of the group this attempt was asked to
  fix ("One problem per attempt"), else every failing test of the description; only ids of a safe shape. The
  simple chain runs them first on each fix (tools/automat-fix.py), and so does autofix.yml's job try.
- **Their verdict** (try_verdict): what pytest's own output (data) says about a fix: passed, failed (the same
  error, or another that is not the machine's own), or not-run.

    autofix-inner.py tests --failure FILE [--out FILE]       (the test ids, one per line)
    autofix-inner.py verdict --failure FILE --output FILE --ids FILE --code N    (passed | failed | not-run)
"""

import argparse
import re
import sys
from pathlib import Path

TEST_ID = re.compile(r"^(?:FAILED|ERROR) (tests/[\w./-]+\.py(?:::\w+)*(?:\[[^\]\n]{0,200}\])?)(?=\s|$)")
SAFE_TEST_ID = re.compile(r"^tests/[\w./-]+\.py(?:::[A-Za-z_][\w]*){0,3}(?:\[[\w., -]{0,120}\])?$")
MAX_TESTS = 25


def failing_tests(failure, limit=MAX_TESTS):
    """The ids of the failing tests an attempt answers: those of the group it was asked to fix ("One
    problem per attempt"), else every failing test of the description. Only ids of a safe shape."""
    failure = failure or ""
    focus = re.search(r"\n## One problem per attempt\n(.*?)(?:\n## |\Z)", failure, re.S)
    ids = []
    if focus:
        for line in focus.group(1).splitlines():
            m = re.match(r"^- (tests/.+)$", line.strip())
            if m:
                ids.append(m.group(1))
    if not ids:
        head = re.split(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                        r"|The fix of this attempt's last round)",
                        failure)[0]
        for line in head.splitlines():
            m = TEST_ID.match(line.strip())
            if m:
                ids.append(m.group(1))
    out = []
    for i in ids:
        i = re.sub(r"\s+-\s.*$", "", i).strip()
        if SAFE_TEST_ID.match(i) and ".." not in i and i not in out:
            out.append(i)
    return out[:limit]


SUMMARY_LINE = re.compile(r"^(?:FAILED|ERROR) (tests/[\w./-]+\.py(?:::\w+)*(?:\[[^\]\n]{0,200}\])?)(?: - (.*))?$")


def _normalise(text):
    """An error message without what changes between runs (as AUTOMAT's memory reads it)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("inner_memory", Path(__file__).resolve().parent /
                                                      "automat-memory.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.normalise(text)[:160]
    except Exception:
        return re.sub(r"\s+", " ", re.sub(r"\d+", "N", str(text))).strip().lower()[:160]


def failures_in(text):
    """{test id: normalised error} of pytest's summary lines in a text."""
    out = {}
    for raw in (text or "").splitlines():
        m = SUMMARY_LINE.match(re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw).strip())
        if m:
            out.setdefault(m.group(1), _normalise(m.group(2) or ""))
    return out


def try_verdict(failure, output, ids, code):
    """What the tests that failed say about a fix, read from pytest's own output (data):

    "passed"   pytest ran them (exit status 0, "N passed", nothing failed): the fix is published;
    "failed"   exit status 1 and at least one of them still fails with the same error the failure
               description has for it, or fails now in another way that is not the machine's own
               (ENVIRONMENT, 2026-11-28): the fix is not published, the same AI gets the output;
    "not-run"  anything else: none to run, the environment could not be set up, they could not be
               collected, or they fail only for the machine. The fix is published and GitHub's whole
               suite decides, as before this job existed."""
    ids = [i for i in ids if i]
    if not ids:
        return "not-run"
    code = str(code).strip()
    if code == "0":
        ran = re.search(r"\b(\d+) passed\b", output or "")
        return "passed" if ran and int(ran.group(1)) > 0 and not re.search(r"\b\d+ (?:failed|errors?)\b", output or "") \
            else "not-run"
    if code != "1":
        return "not-run"
    before, after = failures_in(error_part(failure)), failures_in(output)
    for i in ids:
        if i in after and (not before.get(i) or not after[i] or after[i] == before[i]):
            return "failed"
    # 2026-11-28 (the drill): a test of this group that now fails in another way is the fix's own failure too
    # (Gemini's fix of a rename broke a test that stubs the old name): the same AI gets the output at once,
    # instead of a whole round of the suite. Only what reads as the machine, not the code, is left to GitHub
    for i in ids:
        if i in after and after[i] and not ENVIRONMENT.search(after[i]):
            return "failed"
    return "not-run"


# what a failure of the test machine itself reads like (a library or display missing, a crash, a time limit):
# never the fix's own failure
ENVIRONMENT = re.compile(r"\.so\b|shared object|libegl|libgl\b|display|xcb|wayland|fatal python error|segmentation"
                         r"|core dumped|timeout|timed out|no space left|connection refused|killed", re.I)


def error_part(failure):
    return re.split(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                    r"|Why earlier fixes were refused|Previous automatic fix|The fix of this attempt's last round)",
                    failure or "")[0]



def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verdict")
    v.add_argument("--failure", required=True)
    v.add_argument("--output", required=True)
    v.add_argument("--ids", required=True)
    v.add_argument("--code", default="")
    t = sub.add_parser("tests")
    t.add_argument("--failure", required=True)
    t.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "verdict":
        def read(path):
            try:
                return Path(path).read_text("utf-8", "replace")
            except OSError:
                return ""
        print(try_verdict(read(a.failure), read(a.output), read(a.ids).split("\n"), a.code))
        return 0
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
