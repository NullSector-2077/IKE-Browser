#!/usr/bin/env python3
"""The tests a fix of AUTOMAT answers (no AI here); what they say about a fix is tools/automat-bench.py ran's.

- **The tests that failed** (failing_tests): the ids of the failing tests of the description; only ids of a safe
  shape. The simple chain runs them first on each fix (tools/automat-fix.py).

    autofix-inner.py tests --failure FILE [--out FILE]       (the test ids, one per line)
"""

import argparse
import re
import sys
from pathlib import Path

TEST_ID = re.compile(r"^(?:FAILED|ERROR) (tests/[\w./-]+\.py(?:::\w+)*(?:\[[^\]\n]{0,200}\])?)(?=\s|$)")
SAFE_TEST_ID = re.compile(r"^tests/[\w./-]+\.py(?:::[A-Za-z_][\w]*){0,3}(?:\[[\w., -]{0,120}\])?$")
MAX_TESTS = 25


def failing_tests(failure, limit=MAX_TESTS):
    """The ids of the failing tests of the description (not of the notes the plan adds to it). Only ids of a
    safe shape."""
    head = re.split(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                    r"|The fix of this attempt's last round)", failure or "")[0]
    ids = [m.group(1) for m in (TEST_ID.match(line.strip()) for line in head.splitlines()) if m]
    out = []
    for i in ids:
        i = re.sub(r"\s+-\s.*$", "", i).strip()
        if SAFE_TEST_ID.match(i) and ".." not in i and i not in out:
            out.append(i)
    return out[:limit]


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
