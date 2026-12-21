#!/usr/bin/env python3
"""AUTOMAT's simple chain for a real failure (the owner, 2026-12-01). No AI here.

"Updates arrive; one or two components break. AUTOMAT, during its tests, finds the error, isolates it with a part
above and below and gives it to the AIs. The AIs fix it, that part is tested again, and when everything is green it
goes to main. The tests are the judge; a light review; simple, effective, fast."

A failed run of the tests on main or on an automation branch: the plan (tools/autofix-plan.py) says which branch and
writes the failure (failure.md). Then automat-fix.yml, a round at a time, every free AI at once:

    prepare  once a round, in the job base (no key; its result kept for the other jobs: prepared): the failing
             tests run again on the branch (AUTOMAT's watch, tests/conftest.py, names where each error
             happened, caught or not): when they pass the failure was not the code's (flaky: the run is started
             again, no AI), but for a failure on Arch Linux's own packages, which this machine has not, and one
             that came back when its run was started again (both given as the log says it); otherwise .autofix/
             gets the failure, AUTOMAT's memory of what was already tried (never to be repeated) and the code at
             the error with the lines around it (tools/autofix-context.py); a failure that names no test (a build,
             a compiler, a builder) is given as its log says it. The tests an answer may adapt: those of a real
             update (rule 6 of tools/automat-rules.py) and those GitHub's machines broke (rule 9: the list the
             job prep read from GitHub's runs, beside the failure, ENV_LIST)
    ask      every provider at once, one job each (tools/autofix-reserve.py --simple)
    judge    each answer on its own copy, no key: AUTOMAT's simple rules (tools/automat-rules.py), ruff, the failing
             tests (a skipped test proves nothing: tools/autofix-inner.py ran), I.K.E.'s start (an answer that
             only takes the branch back to main's code: no-effect, never taken; with no test named:
             back to an earlier commit of the branch, or nothing that runs changed, no-effect too; else
             the engine's wrapper compiled; untested, the
             failed job must then pass on the fix's commit before the merge, tools/automerge.py unproven_jobs); the
             same answer twice is judged once (same)
    choose   by what the judge proved, never by who answered first: solved, else the most progress, else untested;
             among equals the answer more AIs agreed on, then (untested) the provider taken least for this failure,
             then the smaller (choose)
    record   every answer in AUTOMAT's memory, the chosen one "published", the others that passed "candidate"; the
             fix is pushed to the branch and its whole tests start; when nobody solved it the next round starts

    automat-fix.py prepare --workdir DIR --failure FILE --component BRANCH --memory FILE --out FILE
                           [--round N] [--keep DIR | --reuse DIR [--shown]]   (once a round: prepared)
    automat-fix.py judge --workdir DIR --patch FILE --out FILE [--status FILE]
    automat-fix.py choose --verdicts DIR --names JSON          (prints the provider whose fix passed, or nothing)
    automat-fix.py second --verdicts DIR --names JSON --provider NAME   (prints whose answer is tried beside NAME's)
    automat-fix.py left --github OWNER/NAME --failure FILE     (prints yes: main, merged in, has the same failure)
    automat-fix.py same --answers DIR --names JSON --provider NAME   (prints who wrote the same answer before NAME)
    automat-fix.py fill --answers DIR --verdicts DIR --names JSON    (their verdict for the same answers: same)
    automat-fix.py record --memory FILE --quota FILE --component BRANCH --answers DIR --verdicts DIR --names JSON
                          --out FILE
    automat-fix.py resume --runs FILE --waiting DIR --tips FILE [--now ISO]   (the rounds to start again, JSON)
    automat-fix.py found --workdir DIR --branch BRANCH   (prints --youtube, --own, --workflow...: where AUTOMAT found
                                                          the error, for the rules)
    automat-fix.py others --provider NAME       (prints every other provider: a job asks its own only)

A round where nobody could be asked (the free quotas spent, real work first), or that stopped short of a fix (the
branch not brought up to date, the failed run not started again, the answer refused by the last check), leaves its
next round waiting (automat-waiting.json); every hour resume starts it again when nothing newer happened on its
branch.
"""

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STARTUP = "tests/test_startup.py::test_starts_with_new_tab"
MAX_TESTS = 12               # failing tests run again (the first ones: one error is enough to find its place)
# an error as the tests' output says it ("E   AttributeError: module 'x' has no attribute 'y'"), the same in every run
ERROR_LINE = re.compile(r"\b([A-Z]\w*(?:Error|Exception)): (.{1,200})")


# a line of AUTOMAT's watch (tests/conftest.py): where an exception was raised, caught or not; its list changes
# from run to run (temporary files, normal ones, "(13 more)"), so it is no error of the test's
WATCH_LINE = re.compile(r'^[ \t]*File "[^"\n]*", line \d+, in [^\n]*$', re.M)
# an error a test raises in its own code (pytest: "E   KeyError: 'x'", then "tests/test_a.py:12: KeyError"): the
# test's way of failing, as an assertion is, with no error of its own: what caused it has. Never an assertion's own
# lines: the harness relays there the browser's traceback, which names the cause
TEST_RAISED = re.compile(r"^E\s+((?!AssertionError\b)\w+(?:Error|Exception))\b[^\n]*\n(?:E[^\n]*\n)*\n?"
                         r"tests/[\w/.-]+\.py:\d+: \1$", re.M)


# an error of the AdBlock engine's build (rustc: "error[E0599]: ..." then "--> src/lib.rs:210:30"), the same in every
# build: its code and message, and the file without the line (an answer moves the lines)
RUST_ERROR = re.compile(r"^\s*error(\[E\d{4}\])?: ([^\n]{1,200})\n\s*--> (src/[\w/.-]+\.rs):\d+", re.M)
ENGINE = "ike-adblock/Cargo.toml"
RAISED_LIST = "raised.txt"   # in .autofix/: where the errors are raised before any answer (raised_at)
ADAPT_LIST = "adapt.txt"     # in .autofix/: the tests an answer may adapt (tools/automat-rules.py rules 6 and 9)
# beside the failure (automat-fix.yml, job prep): the tests GitHub's machines broke (tools/automerge.py
# environment_tests); none when it could not be read, and then no test is adaptable by rule 9
ENV_LIST = "environment.txt"


def rust_errors(output):
    """The errors of a build of the engine's wrapper an output names, one per place (2026-12-03, a simulated Rust update: an answer
    that took 4 of 6 errors away was refused as "build" and the next round started from nothing)."""
    return sorted("error%s: %s (%s)" % (m.group(1) or "", m.group(2).strip(), m.group(3)) for m in RUST_ERROR.finditer(
        output or ""))


def cargo_check(workdir, root=ROOT):
    """(passed, output) of the engine's wrapper built here."""
    return _inner(root).run(["cargo", "check", "--locked", "--quiet", "--manifest-path", str(Path(workdir) / ENGINE)],
                            workdir)


def errors_in(output):
    """The distinct errors the tests' output names (type and message; addresses and temporary paths left out), not
    the lines of AUTOMAT's watch (2026-12-02: they differed in every run, so no answer ever looked like progress)
    and not what a test raises in its own code (2026-12-06, a simulated update of the system's modules: a right answer took an error away,
    two tests then read a result that the next break left out, and their KeyError counted as the answer's new
    error)."""
    out = set()
    text = TEST_RAISED.sub("", WATCH_LINE.sub("", output or ""))
    for m in ERROR_LINE.finditer(FAILED_LINE.sub("", text)):       # the summary repeats each test's last error
        text = re.sub(r"0x[0-9a-f]+|/tmp/\S+|pytest-\d+", "?", m.group(2)).strip()
        if m.group(1) != "AssertionError":       # an assertion names no error of its own: what caused it does
            out.add("%s: %s" % (m.group(1), text[:160]))
    return out


# the name an error says is missing: "has no attribute 'x'", "name 'x' is not defined", "cannot import name 'x'"
MISSING_NAME = re.compile(r"has no attribute '(\w+)'|name '(\w+)' is not defined|cannot import name '(\w+)'")


FAILED_LINE = re.compile(r"^(?:FAILED|ERROR) (tests/\S+?)(?: - .*)?$", re.M)
PASSED_LINE = re.compile(r"^PASSED (tests/\S+)$", re.M)


def tests_failed(output):
    """The tests pytest's summary names as failed (or in error) in the whole output."""
    return set(FAILED_LINE.findall(output or ""))


def tests_passed(output):
    """The tests pytest's summary names as passed in the whole output (tools/autofix-inner.py run_tests asks for
    them): a test that is no longer failing may have been skipped, which proves nothing."""
    return set(PASSED_LINE.findall(output or ""))


def unmasked(before, after, patch_text):
    """The errors an answer let the tests reach, not its own: a simulated Qt update (2026-12-04), where one break made I.K.E.
    crash at its start and hid the next; Antigravity and Z.AI fixed the crash, the next break's error came out and
    the answer was judged as adding an error ("tests-new"), so the branch never moved. True when an error of before
    is gone and every new one says a name is missing that the answer's added lines never write (an error the answer
    made itself, a name it wrote wrongly, is never unmasked)."""
    gone, new = set(before) - set(after), set(after) - set(before)
    if not gone or not new:
        return False
    added = "\n".join(_added(patch_text))
    for error in new:
        names = [n for m in MISSING_NAME.finditer(error) for n in m.groups() if n]
        if not names or any(re.search(r"\b%s\b" % re.escape(n), added) for n in names):
            return False
    return True


def _added(patch_text):
    """The lines a patch adds, without their "+"."""
    return [ln[1:] for ln in (patch_text or "").splitlines() if ln.startswith("+") and not ln.startswith("+++")]


# a frame of I.K.E.'s own code in the tests' output: Python's ('File ".../ike/x.py", line 12, in f') or pytest's
# ("ike/x.py:12: in f"), and the line that ends a traceback ("AttributeError: ...", pytest's "E   AttributeError: ...").
# Never a line of AUTOMAT's watch, which carries its error after the function's name ("in f: ValueError: ..."): the
# exceptions it lists are caught ones too, and differ from run to run
OWN_FRAME = re.compile(r'File "(?:[^"\n]*/)?(ike/[\w./-]+\.py)", line (\d+), in [^:\n]+$|^(ike/[\w./-]+\.py):(\d+): ')
RAISED = re.compile(r"(?:E\s+)?[\w.]*(?:Error|Exception)\b: ")
PLACE_SEP = ": "


def raised_at(output, workdir):
    """Where the errors of the tests' output were raised in I.K.E.'s own code, {"ike/x.py: the line's text"}: the
    last frame of I.K.E. before each error. The text and not the number: an answer moves the lines."""
    out, last = set(), None
    for line in (output or "").splitlines():
        m = OWN_FRAME.search(line)
        if m:
            last = (m.group(1) or m.group(3), int(m.group(2) or m.group(4)))
        elif last and RAISED.match(line):
            try:
                text = (Path(workdir) / last[0]).read_text("utf-8", "replace").splitlines()[last[1] - 1].strip()
            except (OSError, IndexError):
                text = ""
            if text:
                out.add(last[0] + PLACE_SEP + text)
            last = None
    return out


def moved_on(before, after, patch_text, files):
    """The same error, raised further on: a simulated update of the system's modules (2026-12-06), where a function Python no longer had
    was called in six places of four files; every AI repaired the place it was shown, the tests then stopped at
    the next one with the same words, and ten rounds were judged "tests-new" while the branch never moved. True
    when a place of before is gone, each gone place is in a file the answer changed, and no new place is a line
    the answer wrote itself."""
    gone, new = set(before) - set(after), set(after) - set(before)
    if not gone or not after or any(place.split(PLACE_SEP, 1)[0] not in files for place in gone):
        return False
    written = {line.strip() for line in _added(patch_text)}
    return not any(place.split(PLACE_SEP, 1)[1] in written for place in new)


def _tool(name, root=ROOT):
    spec = importlib.util.spec_from_file_location("ike_fix_" + name.replace("-", "_"),
                                                  Path(root) / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _inner(root=ROOT):
    """The tests a fix answers and what a run of them proves (tools/autofix-inner.py)."""
    return _tool("autofix-inner", root)


def failing(failure_text, root=ROOT):
    """The failing tests the failure names (tools/autofix-inner.py failing_tests: ids of a safe shape)."""
    return _tool("autofix-inner", root).failing_tests(failure_text)[:MAX_TESTS]


def prepare(workdir, failure_path, component, memory, root=ROOT, wide=False):
    """{"ok", "flaky", "why", "tests", and what the AIs are shown: "places", "files"}: the failing tests run again
    on the branch, and .autofix/ for the AIs. wide: a later round of the same failure, where the precise job of
    the first one (tools/autofix-context.py job) did not do it: the whole failure and the code around it."""
    workdir = Path(workdir)
    inner = _inner(root)
    original = Path(failure_path).read_text("utf-8", "replace")
    # only the failing tests that exist in this copy: GitHub's tests of a pull request run on it merged with main,
    # which may hold newer test files (2026-12-03: one of them made pytest stop at once, "no tests ran", and the
    # AIs got no error and no code at all)
    tests = [t for t in failing(original, root) if (workdir / t.split("::", 1)[0]).is_file()]
    auto = workdir / ".autofix"
    auto.mkdir(exist_ok=True)
    if not tests and rust_errors(original) and (workdir / ENGINE).is_file():
        # the engine did not build: its errors as they are now on the branch (an earlier round may have taken some
        # away), so the AIs read today's errors and an answer that takes one away is progress
        code, out = cargo_check(workdir, root)
        if code != 0 and rust_errors(out):
            original = ("The AdBlock engine's wrapper (ike-adblock) does not compile: the errors of cargo check on "
                        "the branch as it is now (run again by AUTOMAT) follow.\n\n```text\n%s\n```\n"
                        % out.strip()[-inner.OUTPUT_TAIL:])
    if not tests:
        # a failure that names no test (a build, a compiler, a builder that refused a new upstream version)
        return _as_logged(workdir, original, component, memory, root, wide)
    mem = _tool("automat-memory", root)
    # what is normal for these tests: the same tests on main's code first (root, where they pass), so AUTOMAT's
    # watch marks the exceptions that come there too as normal and names the others first (tests/conftest.py).
    # With them the start-up test: when the fault is main's own these tests fail there too and teach nothing,
    # and the start-up, which still passes, says what every start of I.K.E. raises
    normal = auto / "normal.txt"
    if Path(root).resolve() != workdir.resolve():
        inner.run_tests(root, tests + [STARTUP], dict(os.environ, AUTOMAT_RAISED_NORMAL_OUT=str(normal)))
    passed, whole = inner.run_tests(workdir, tests, dict(os.environ, AUTOMAT_RAISED_NORMAL=str(normal)), full=True)
    output = inner.tail(whole)                   # what the AIs read; the errors are counted on the whole
    if not passed and inner.ran(whole) != "failed":
        # the failing tests do not run here (skipped, none found): their failure cannot be shown, so no answer could
        # be judged by them; the AIs get the run's log, and the whole run on the branch judges
        return _as_logged(workdir, original, component, memory, root, wide)
    if passed and (ARCH_RUN.search(original) or RUN_AGAIN.search(original)):
        # 2026-12-07: Arch Linux's own packages failed these tests and this machine's pass them: no chance but an
        # incompatibility with Arch. So is a failure that came back when its run was started again: these tests fail
        # only in the whole run (another test before them), and running them again would loop with no AI ever asked.
        # For the AIs as the run's log says it (the whole run on the branch then judges)
        return _as_logged(workdir, original, component, memory, root, wide)
    if passed:
        return {"ok": False, "flaky": True, "tests": tests,
                "why": "the failing tests pass when run again: not a fault of the code (the run starts again)"}
    # the failure as it happened again here, with AUTOMAT's watch: what the AIs get, and the error's signature
    probe = ("Tests failed: the failing tests and their output follow (run again by AUTOMAT; its section "
             "\"AUTOMAT: where the error happened\" names where each error happened).\n\nFAILED %s\n\n```text\n%s\n"
             "```\n" % ("\nFAILED ".join(tests), output.strip()))
    sig = mem.signature(probe)
    (auto / "failure-core.md").write_text(probe, "utf-8")
    (auto / "failure.md").write_text(probe + proof_note(component, root) + every_error(whole)
                                     + upstream(workdir, component, probe, root)
                                     + mem.prompt_section(memory, component, sig), "utf-8")
    (auto / "tried.txt").write_text("\n".join(mem.tried_hashes(memory, component, sig)) + "\n", "utf-8")
    (auto / "tests.txt").write_text("\n".join(tests) + "\n", "utf-8")
    # the tests an answer may adapt: on the branch of a real update (rule 6), or proven broken by GitHub's machines
    rules = _rules(root)
    may = rules.adaptable(component, tests, rules.listed(Path(failure_path).with_name(ENV_LIST)))
    (auto / ADAPT_LIST).write_text("".join(t + "\n" for t in may), "utf-8")
    # the errors these tests show now: an answer that removes one of them and adds none is progress (several errors
    # at once: one a round, each judged by what it takes away)
    (auto / "errors.txt").write_text("".join(e + "\n" for e in sorted(errors_in(whole))), "utf-8")
    # and where in I.K.E.'s code they are raised: the same error raised further on is progress too (moved_on)
    (auto / RAISED_LIST).write_text("".join(place + "\n" for place in sorted(raised_at(whole, workdir))), "utf-8")
    # the tests that fail here again: a test that passes again without any answer is no answer's merit
    (auto / "failed.txt").write_text("".join(t + "\n" for t in sorted(tests_failed(whole))), "utf-8")
    return _context(workdir, auto, root, wide,
                    {"ok": True, "flaky": False, "tests": tests, "signature": sig, "why": ""})


def proof_note(component, root=ROOT):
    """On the weekly fingerprinting proof's own fix branch (tools/automat-rules.py rule 8), the plan's note of what the
    AIs repair there (tools/autofix-plan.py PROOF_NOTE), kept when the failing tests run again here: it names
    "Nothing gets worse", whose code the AIs are then shown; "" on any other branch."""
    plan = _tool("autofix-plan", root)
    return plan.PROOF_NOTE if component == plan.PROOF_FIX else ""


# the failure of a run on Arch Linux's own packages, as tools/autofix-plan.py writes it ("Arch Linux (testing)" too)
ARCH_RUN = re.compile(r"^- Workflow: Arch Linux\b", re.M)
# the failure of a run that had already been started again (its attempt, as tools/autofix-plan.py writes it)
RUN_AGAIN = re.compile(r"^- Run attempt: (?:[2-9]|\d\d+)$", re.M)


def _as_logged(workdir, failure, component, memory, root, wide):
    """prepare() of a failure no test shows here (a build, a compiler, a builder that refused a new upstream version,
    a test that fails on Arch Linux only): the AIs get its log as it is; the quick checks judge their answers, then
    the whole run on the branch."""
    auto, mem = Path(workdir) / ".autofix", _tool("automat-memory", root)
    sig = mem.signature(failure)
    (auto / "failure-core.md").write_text(failure, "utf-8")
    (auto / "failure.md").write_text(failure + upstream(workdir, component, failure, root)
                                     + mem.prompt_section(memory, component, sig), "utf-8")
    (auto / "tried.txt").write_text("\n".join(mem.tried_hashes(memory, component, sig)) + "\n", "utf-8")
    (auto / "tests.txt").write_text("", "utf-8")
    (auto / "errors.txt").write_text("".join(e + "\n" for e in sorted(errors_in(failure)) + rust_errors(failure)),
                                     "utf-8")
    return _context(workdir, auto, root, wide, {"ok": True, "flaky": False, "tests": [], "signature": sig,
                                                "untested": True, "why": ""})


_CODE_PLACE = re.compile(r'File "(?:[^"\n]*/)?((?:ike|launcher|vendor)/[^"\n]+|ike_boot\.py)", line \d+, in [^\n]*')
MAX_EVERY = 30


def every_error(whole):
    """Every error of the failing tests and every place of I.K.E.'s code their whole output names, compact: the AIs
    read the output's tail, and with a dozen failing tests an error and its place could be out of it (2026-12-02,
    a simulated update: an AI wanted to fix ike/darkengine.py, which it had not been shown). The places come first in
    the failure, so tools/autofix-context.py shows their code."""
    places = []
    for line in whole.splitlines():
        m = _CODE_PLACE.search(line)
        if m and not line.rstrip().endswith("(normal)") and m.group(0) not in places:
            places.append(m.group(0))
    errors = sorted(errors_in(whole))
    if not places and not errors:
        return ""
    return ("\n## Every error of these tests, and where in I.K.E.'s code (from their whole output)\n\n```text\n%s\n"
            "```\n" % "\n".join(errors + places[:MAX_EVERY]))


UPSTREAM_BUDGET = 6000


def upstream(workdir, component, failure, root=ROOT):
    """What changed upstream in the component a branch updates (tools/upstream-diff.py: its release notes, its
    changes), for the AIs; "" for any other branch or when nothing can be read (2026-12-03, a simulated Rust update: since the
    old chain went, nothing called it, and the AIs guessed a renamed function's new name)."""
    import subprocess
    if not str(component or "").startswith(("automation/update/", "automation/builder/")):
        return ""

    def show(rev, path):
        where, ref = (root, "origin/main") if rev == "origin/main" else (workdir, "HEAD")
        out = subprocess.run(["git", "-C", str(where), "show", "%s:%s" % (ref, path)], capture_output=True)
        if out.returncode and where == root:
            out = subprocess.run(["git", "-C", str(root), "show", "HEAD:" + path], capture_output=True)
        return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else ""
    try:
        text, _data = _tool("upstream-diff", root).section(component, show, failure, budget=UPSTREAM_BUDGET)
    except Exception as e:                  # the network, a registry: the AIs work without it, as before
        print("::warning::what changed upstream could not be read: %s" % str(e)[:200].replace("::", ": "))
        return ""
    if not text:                            # said aloud: a simulated update ran a whole day without its notes
        print("::warning::nothing was found about what changed upstream for %s: the AIs work without it" % component)
    return text


def _context(workdir, auto, root, wide, info):
    """What the AIs start from (tools/autofix-context.py): the precise job when AUTOMAT can name it, else (and
    in a later round of the same failure: wide) the code at the error with the lines around it."""
    code, out = _inner(root).run([sys.executable, str(Path(root) / "tools" / "autofix-context.py"), "--repo",
                                   str(workdir), "--failure", str(auto / "failure.md"), "--out-dir", str(auto),
                                   "--no-recent"] + ["--no-job"] * bool(wide), workdir)
    if code:
        info.update(ok=False, why="the context could not be made: " + out[-300:])
        return info
    # what the AIs are shown, in the round's own summary: a round that found no place, or no file an answer may
    # change, is seen at once (2026-12-05, a simulated Qt update: fifteen rounds before anyone read it in the logs)
    related = (auto / "related.txt").read_text("utf-8").split()
    info.update(places=(auto / "context.md").read_text("utf-8", "replace").count("### `"), files=related)
    return info


def _listed(workdir, name):
    """The lines of one of .autofix/'s lists (none when it is not there)."""
    try:
        return {line for line in (Path(workdir) / ".autofix" / name).read_text("utf-8").splitlines() if line}
    except OSError:
        return set()


def _gone(what, gone, rest_label, rest):
    """A progress's detail: what went, counted (gain reads the number back: choose ranks by it), and what is left."""
    return "%s (%d): %s; %s: %s" % (what, len(gone), "; ".join(sorted(gone))[:200], rest_label,
                                    "; ".join(sorted(rest))[:200])


def gain(detail):
    """How much a progress took away, as its detail counts it (_gone); 0 when it says no number."""
    m = re.match(r"[a-z ]+ \((\d+)\): ", str(detail or ""))
    return int(m.group(1)) if m else 0


def progress(workdir, inner, tests, whole, text, files):
    """What an answer whose tests still fail took away ("" when nothing): the errors, the failing tests and the
    places of before any answer (prepare) against the whole output with it."""
    before, after = _listed(workdir, "errors.txt"), errors_in(whole)
    if after and after < before:                   # one error gone, nothing new: progress, if I.K.E. starts
        if inner.run_tests(workdir, [STARTUP])[0]:
            return _gone("fixed", before - after, "still", after)
    # failing tests that pass now, none failing that passed and no new error: a simulated Qt update (2026-12-04), where
    # Antigravity fixed the handoff's break and its two tests passed, but its error was named only in the
    # lines of AUTOMAT's watch, the errors counted were the same before and after, and it was "tests-new"
    # compared with the tests that failed again before any answer (2026-12-04: a test of the weather that
    # passed again by itself counted as "now passing" for every answer, one that changed nothing included)
    failed, was = tests_failed(whole), _listed(workdir, "failed.txt") or set(tests)
    passing = {t for t in was - failed if any(p == t or p.startswith((t + "[", t + "::")) for p in tests_passed(whole))}
    if failed and passing and failed < was and not after - before:
        if inner.run_tests(workdir, [STARTUP])[0]:
            return _gone("now passing", passing, "still failing", failed)
    if unmasked(before, after, text):              # an error gone, the next one it hid now reached
        return _gone("fixed", before - after, "then reached", after - before)
    places, now = _listed(workdir, RAISED_LIST), raised_at(whole, workdir)
    if not after - before and moved_on(places, now, text, files):     # no new error, a place of it gone
        return _gone("no longer raised at", places - now, "still raised at", now)
    return ""


def left_failing(workdir, tests, whole):
    """What an answer that is no progress left, said first in its verdict and in the memory: how many of the
    failing tests fail with it, those that fail only with it and the errors it added (2026-12-07, a simulated
    update of the system's modules: every refused answer was remembered by the same two tests, whatever it had repaired, and the next
    AI learnt nothing from "it failed")."""
    failed, was = tests_failed(whole), _listed(workdir, "failed.txt") or set(tests)
    said = ["%d of the %d failing tests still fail" % (len(failed & was), len(was))]
    for what, new in (("failing only with it", failed - was),
                      ("new error", errors_in(whole) - _listed(workdir, "errors.txt"))):
        if new:
            said.append("%s: %s" % (what, "; ".join(sorted(new))[:200]))
    return "; ".join(said)


# the lines a file's language never runs: whole-line comments (a shebang runs), by the file's kind
# whole-line comments by the file's kind: what is surely a comment there. Not .txt (a filter list's "##" line is a
# rule), not CSS ("*" and "//" lines are selectors or rules), not a "/*" or "*" line elsewhere (code may follow it)
HASH_COMMENTS = (".py", ".sh", ".bash", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".cmake", ".install")
SLASH_COMMENTS = (".js", ".mjs", ".rs", ".c", ".cc", ".cpp", ".h", ".ts")
DOCUMENTS = (".md", ".rst")
# a comment that a tool reads (a linter's, a formatter's, an encoding, a shell's interpreter) is never only a comment
DIRECTIVE = re.compile(r"^#!|\b(?:noqa|type:\s*ignore|pragma|pylint|mypy|ruff|fmt|coding|shellcheck|eslint|prettier"
                       r"|jshint|ts-(?:ignore|expect-error|nocheck)|istanbul|c8|nosec|NOLINT\w*|rustfmt|clippy)\b")


def _what_runs(path, text):
    """What of a file's text can change what runs or what a tool reads: a Python module's syntax tree without its
    docstrings, with its comments that a tool reads (DIRECTIVE); else every line as it is (indentation, blank and
    trailing spaces included: YAML's indentation is its structure, a heredoc writes its blank lines) but whole-line
    comments of a kind sure to be one; None for a document. When in doubt, a line counts."""
    if path.endswith(DOCUMENTS) or path.startswith("docs/"):
        return None
    if path.endswith(".py"):
        import ast
        import io
        import tokenize
        try:
            tree = ast.parse(text)
            told = [tok.string for tok in tokenize.generate_tokens(io.StringIO(text).readline)
                    if tok.type == tokenize.COMMENT and DIRECTIVE.search(tok.string)]
        except (SyntaxError, ValueError, tokenize.TokenError):
            return text
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and \
                    isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
        return ast.dump(tree), told
    marks = ("#",) if path.endswith(HASH_COMMENTS) or "." not in Path(path).name else \
        ("//",) if path.endswith(SLASH_COMMENTS) else ()
    return [ln for ln in text.splitlines()
            if not (marks and ln.lstrip().startswith(marks) and not DIRECTIVE.search(ln))]


def no_effect(workdir, files):
    """True when an applied answer changed nothing that runs in any of its files (only comments, docstrings or
    documents): 2026-12-07, PR #540, where Groq's answer changed one comment of the failing build script and was
    judged as able to fix it as the others. Each file against the branch's own (HEAD); a file that cannot be read
    there, new or removed, changed. Asked only where no test judges the answer (judge): a test may read a comment
    or a document, and then its result is the proof."""
    import subprocess
    for path in files:
        old = subprocess.run(["git", "-C", str(workdir), "show", "HEAD:" + path], capture_output=True)
        try:
            new = (Path(workdir) / path).read_text("utf-8")
        except (OSError, UnicodeDecodeError):
            return False
        if old.returncode or _what_runs(path, old.stdout.decode("utf-8", "replace")) != _what_runs(path, new):
            return False
    return bool(files)


def _runs_in(folder, path):
    """What runs of a file as it is in a folder now (_what_runs), "" when it is not there or cannot be read."""
    try:
        return _what_runs(path, (Path(folder) / path).read_text("utf-8"))
    except (OSError, UnicodeDecodeError):
        return ""


def _runs_at(workdir, commit, path):
    """What runs of a file as a commit has it (_what_runs), "" when it is not there."""
    import subprocess
    old = subprocess.run(["git", "-C", str(workdir), "show", "%s:%s" % (commit, path)], capture_output=True)
    return "" if old.returncode else _what_runs(path, old.stdout.decode("utf-8", "replace"))


EARLIER = 40                # commits of the branch looked back at: more attempts than a failure has had


def _git_out(where, *args):
    """What git prints for a command in a checkout, "" when it fails."""
    import subprocess
    out = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True)
    return "" if out.returncode else out.stdout


def _last_main(workdir, main):
    """The commit of main the branch last took in: the main its newest refresh merged (the check's own checkout
    holds main's last commit alone, so where the two part cannot be told there), main itself when the branch was
    never refreshed. 2026-12-20, PR #550: the branch was one merge behind main, so the tools that merge had
    changed counted as the branch's own, no earlier commit had them as they are now, and an answer that only put
    the build script back as before its last fix was taken, the eighth proof spent on code that had failed."""
    merged = _git_out(workdir, "rev-list", "--first-parent", "--merges", "-n", "1", (main or "-") + "..HEAD").strip()
    return merged and _git_out(workdir, "rev-parse", "--verify", "-q", merged + "^2").strip() or main


def back_to(workdir, files, root=ROOT):
    """Where an applied answer only takes the branch back to, over every file the branch or the answer changes:
    "main" when all run as main's again (root: the run's own commit of main; or the main the branch last took in),
    "earlier" when all run as in an earlier commit of the branch itself, "" otherwise. 2026-12-19, PR #550: the
    first fix took a flag out of the translator's build script and its proof failed; the next round's chosen
    answer put the flag back, the pull request was empty and the proof ran on main's own code, where the work had
    failed in the first place. Three rounds later the answer first in the order took the fourth fix away and
    nothing else: the third fix's code, whose proof had failed. What the branch changes, and its earlier commits,
    are counted from the main it last took in (_last_main): what main changed since is not the branch's, and
    main's own older commits are no attempt of it. A file one of the branch's own commits changed counts also when
    it is main's again (AUTOMAT took the failed fix back, tools/automat-repair.py: the same fix once more is a step
    back to that commit, and a part of it alone is a state the branch never had). "" when the branch cannot be
    compared with main."""
    main = _git_out(root, "rev-parse", "HEAD").strip()
    base = _last_main(workdir, main)
    ours = _git_out(workdir, "diff", "--name-only", base or "-", "HEAD").split()
    if not main:
        return ""
    # (never a refresh's: what main brought in is not the branch's own)
    own = _git_out(workdir, "-c", "log.showRoot=false", "log", "--first-parent", "--no-merges", "--name-only",
                   "--format=", "-n", str(EARLIER), base + "..HEAD").split()
    now = {path: _runs_in(workdir, path) for path in set(ours) | set(own) | set(files)}
    earlier = _git_out(workdir, "rev-list", "--first-parent", "-n", str(EARLIER), base + "..HEAD~1").split()
    # a branch that does not differ from main (never fixed yet, or every fix taken back) is not "main's again"
    places = [("main", main), ("main", base)] if ours else []
    return next((name for name, commit in places + [("earlier", c) for c in earlier]
                 if all(_runs_at(workdir, commit, path) == runs for path, runs in now.items())), "")


BACK = {"main": "it only takes back what the branch changed: the code would be main's again, with nothing fixed or "
                "integrated",
        "earlier": "it only takes the branch back to an earlier commit of its own, where the same job had failed"}


def effect(text):
    """What an answer changes, without where its lines break or how they are indented: per file, the words its
    lines add and remove, comments aside (tools/automat-memory.py code). Two answers with the same effect agree
    (choose): looser than the memory's fingerprint of a failed patch (patch_hash), which refuses."""
    from collections import Counter
    out, code = Counter(), _tool("automat-memory").code
    for part in re.split(r"(?m)^(?=diff --git )", text or ""):
        m = re.match(r"diff --git a/(\S+) b/", part)
        for line in part.splitlines()[1:] if m else ():
            if line.startswith(("+++", "---")) or not line.startswith(("+", "-")):
                continue
            for word in code(line[1:]).split():
                if word != "\\":
                    out[(m.group(1), word)] += 1 if line[0] == "+" else -1
    import hashlib
    kept = sorted("%s %s %d" % (f, w, n) for (f, w), n in out.items() if n)
    return hashlib.sha256("\n".join(kept).encode("utf-8")).hexdigest()[:16] if kept else ""


# the folder of each provider's answer in a round (automat-fix.yml's artifacts answer-<provider>)
ANSWER = "answer-"
# what the reserve's status says when it left no patch (tools/autofix-reserve.py "result")
NOT_ASKED = ("quota", "budget", "nokey", "unavailable", "policy")
# the memory's outcome of each verdict (tools/automat-memory.py OUTCOMES)
OUTCOME = {"solved": "published", "progress": "published", "untested": "published", "no-effect": "ineffective",
           "build": "tests-failed", "patch-refused": "guard-refused", "lint": "tests-failed",
           "tests-new": "tests-failed", "start": "tests-failed", "no-patch": "no-fix", "not-asked": ""}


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


def found_in(workdir, branch=""):
    """Where AUTOMAT's watch found the error, as the options of tools/automat-rules.py: --youtube (YouTube's ad
    blocking, rule 2), --own (one of AUTOMAT's own tools an AI may repair, rule 7) and --workflow (a workflow whose
    own step the plan found at fault, rule 10), when one of them is among the first files involved
    (.autofix/related.txt); --proof on the weekly fingerprinting proof's own fix branch (rule 8: the plan sends only
    the proof's failure there); --reserved and its part on a reserved part's own branch (rule 11)."""
    rules = _rules()
    part = rules.reserved_part(branch)
    proof = (["--proof"] if branch == rules.PROOF_FIX else []) + (["--reserved", part] if part else [])
    try:
        first = (Path(workdir) / ".autofix" / "related.txt").read_text("utf-8").split()[:3]
    except OSError:
        return proof
    return [option for option, there in (("--youtube", rules.YOUTUBE.__contains__), ("--own", rules.own_tool),
                                         ("--workflow", rules.own_workflow))
            if any(there(path) for path in first)] + proof


def reserve_status(path):
    """An answer's reserve.json (the reserve's status, tools/autofix-reserve.py); {} when it cannot be read."""
    try:
        status = json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return status if isinstance(status, dict) else {}


def answer_model(status):
    """Who wrote an answer, "Provider / model", as its reserve.json says (the judge's verdict.json and the memory's
    record read it here); "" when it is not there."""
    return str(reserve_status(status).get("model") or "")


def run_again(inner, workdir, tests, **how):
    """(passed, output) of these tests in the copy, run once more when they fail, as GitHub's tests run a failed
    test again: a verdict never rests on one run that may be the machine's (2026-12-02: an answer judged on a
    browser that ended with a crash, exit -11; 2026-12-20, JAMS.md 63: an answer that changed one build script
    refused because I.K.E.'s window was not up in time once, on a crowded machine)."""
    passed, out = inner.run_tests(workdir, tests, **how)
    return (passed, out) if passed else inner.run_tests(workdir, tests, **how)


def judge(workdir, patch, root=ROOT, status=None, branch=""):
    """(verdict, detail, files) of one AI's answer on the branch's copy: AUTOMAT's simple rules, ruff, the failing
    tests, I.K.E.'s start. No key here. branch: where the fix goes (the weekly proof's own branch: rule 8)."""
    import re
    workdir = Path(workdir)
    inner = _inner(root)
    if not patch or not Path(patch).is_file() or not Path(patch).read_text("utf-8", "replace").strip():
        verdict, detail = without_patch(status)
        return verdict, detail, []
    text = Path(patch).read_text("utf-8", "replace")
    files = sorted(set(re.findall(r"^diff --git a/(\S+) b/", text, re.M)))
    rules = [sys.executable, str(Path(root) / "tools" / "automat-rules.py"), "--repo", str(workdir), "--patch",
             str(patch)]
    rules += found_in(workdir, branch)
    rules += ["--adapt", str(workdir / ".autofix" / ADAPT_LIST)]
    code, out = inner.run(rules, workdir)
    if code != 0:
        return "patch-refused", inner.last(out), files
    py = [f for f in files if f.endswith(".py")]
    if py:
        code, out = inner.run(["ruff", "check", *py], workdir)
        if code != 0:
            return "lint", inner.last(out), files
    try:
        tests = [t for t in (workdir / ".autofix" / "tests.txt").read_text("utf-8").split() if t]
    except OSError:
        tests = []
    added = [f for f in files if _rules(root).ADDED_TEST.match(f)]
    if added:
        # a new test of the AI's (rule 4): it must fail without the rest of the fix and pass with it; it then
        # joins the failing tests that judge the fix. One that proves nothing is dropped and the rest judged
        # (2026-12-07: until then the whole answer was refused, a fix that made the failing tests pass included)
        why = _added_test_proves(workdir, patch, added[0], inner)
        if why:
            text = _drop_test(workdir, patch, added[0], inner, text)
            files = [f for f in files if f != added[0]]
            print("%s: dropped, the rest of the answer is judged" % why)
        else:
            tests = tests + [added[0]]
    back = back_to(workdir, files, root)
    if back == "main" or back and not tests:
        # main's code is where this work failed, or where the update is not, whatever a test says of it; an
        # earlier commit of the branch is where the failed job failed, when no test judges the answer here
        return "no-effect", BACK[back], files
    if not tests and no_effect(workdir, files):
        # no test judges it here, and what runs is the branch's own, so the failure is too: never chosen
        return "no-effect", "it changes only comments or documents: nothing that runs", files
    if not tests and any(f.startswith("ike-adblock/") for f in files):
        # no test named the error: the engine's wrapper is compiled here (the whole run on the branch then judges)
        code, out = cargo_check(workdir, root)
        if code != 0:
            from collections import Counter
            try:
                before = Counter(e for e in (workdir / ".autofix" / "errors.txt").read_text("utf-8").splitlines()
                                 if e.startswith("error"))
            except OSError:
                before = Counter()
            after = Counter(rust_errors(out))
            if after and not after - before and sum(after.values()) < sum(before.values()):    # fewer, none new
                return "progress", _gone("fixed", list((before - after).elements()), "still",
                                         list(after.elements())), files
            return "build", inner.last(out), files
    if tests:
        passed, whole = run_again(inner, workdir, tests, full=True)
        out = inner.tail(whole)
        if not passed and inner.ran(whole) != "failed":
            return "untested", inner.NOT_RUN % inner.ran(whole), files
        if not passed:
            detail = progress(workdir, inner, tests, whole, text, files)
            if detail:
                return "progress", detail, files
            return "tests-new", "%s; %s" % (left_failing(workdir, tests, whole), inner.failed(out)), files
    passed, out = run_again(inner, workdir, [STARTUP])
    if not passed:
        return "start", "I.K.E. does not start with it: " + inner.failed(out), files
    if not tests:
        return "untested", "no test named the error: the failed job must pass on the fix's commit (the merge waits " \
                           "for it) and the whole run on the branch judges it", files
    return "solved", "", files


def behind_main(checkout, root=ROOT):
    """Whether main has commits the branch's commit has not, and merges into it as the verified merge's refresh
    makes it (tools/automerge.py refreshed_tree). GitHub tests the branch merged with main and the merge takes it
    up to date, while the AIs would work on older code and older tests (2026-12-03, a simulated update: a test only main
    had was among the failing ones; 2026-12-04: the branch's older tests/conftest.py did not read what main's
    tools wrote for it). The branch is brought up to date first, then its tests run again. A main that does not
    merge in is the merge's matter: the AIs go on with the branch as it is. So they do on a commit that is itself
    the refresh: a main that moves again while its tests run would be followed for ever, and no AI ever asked
    (2026-12-05, a simulated update: two refreshes one after the other, an hour of tests each)."""
    merge = _tool("automerge", root)
    main = merge._out(root, "rev-parse", "origin/main^{commit}")
    if merge._git(root, "merge-base", "--is-ancestor", main, checkout, check=False).returncode == 0:
        return False
    if merge.REFRESH.match(merge._out(root, "log", "-1", "--format=%s", checkout)):
        return False
    return not merge.refreshed_tree(checkout, main, root)[1]


def left_by_main(repo, failure, root=ROOT):
    """Whether main, just merged into the branch (origin/main), has this same failure (the plan's failure.md), so
    that bringing the branch up to date most likely repaired nothing: its failed jobs are a slow proof's (a
    workflow done again on the fix's commit, tools/automat-rules.py REPLAYABLE; never Tests, Security or Arch
    Linux, which run again by themselves on the refreshed commit and answer within minutes) and each failed at
    the same step in main's own run of that very commit (tools/automerge.py still_in_main). The round then goes
    on at once on the refreshed commit: waiting for the whole tests and the proof to say again what main's own
    run says was an hour with no AI asked (2026-12-20, JAMS.md 60). False on any doubt: GitHub not read, main's
    run of an older commit, no step named, a job main has passed or failed elsewhere."""
    rules, merge = _tool("automat-rules", root), _tool("automerge", root)
    try:
        text = Path(failure).read_text("utf-8", "replace")
        jobs = rules.failed_jobs(text, Path(root) / ".github" / "workflows")
        if not all(job and name in rules.REPLAYABLE and name not in merge.RUNS for name, job in jobs):
            return False                        # the whole run, a workflow no fix proves again, or the quick checks
        steps = dict(_tool("maintenance-ledger", root).FAILED_STEP.findall(text))
        failed = {(name, job): [s for s in steps.get(job, "").split(", ") if s] for name, job in jobs}
        return merge.still_in_main(repo, merge._out(root, "rev-parse", "origin/main^{commit}"), failed)
    except (OSError,) + merge.PROOF_UNREAD:
        return False


REFUSED_HEADING = "## Why earlier fixes were refused"


def refusal(answers):
    """The reasons the merge or the reviewer gave for the branch's last fix, when this round answers them ("")."""
    for f in sorted(Path(answers).glob(ANSWER + "*/failure-core.md")):
        text = f.read_text("utf-8", "replace")
        if REFUSED_HEADING in text:
            part = text.split(REFUSED_HEADING, 1)[1]
            return " ".join(ln[2:].strip() for ln in part.splitlines() if ln.startswith("- "))[:400]
    return ""


def taken_back(found, root=ROOT):
    """Why AUTOMAT took an AI's adapted tests back in this round (what tools/automat-repair.py check found), or "":
    the record of the fix that changed them then ends as refused by that rule, never as a solution."""
    tests = _tool("automat-repair", root).read(found).get("tests") or {}
    return " ".join(why[0] for _name, why in sorted(tests.items()) if why)[:400]


def _rules(root=ROOT):
    return _tool("automat-rules", root)


def _added_test_proves(workdir, patch, test, inner):
    """"" when the AI's new test fails on the code without its fix and passes with it, else why not."""
    git = ["git", "-C", str(workdir), "-c", "core.hooksPath=/dev/null", "apply"]
    code, out = inner.run(git + ["-R", "--exclude=" + test, str(patch)], workdir)
    if code:
        return "the fix could not be taken away to try the new test: " + inner.last(out)
    try:
        before, _ = inner.run_tests(workdir, [test])
    finally:
        inner.run(git + ["--exclude=" + test, str(patch)], workdir)
    if before:
        return "the new test %s passes without the fix too: it proves nothing" % test
    return ""


def _drop_test(workdir, patch, test, inner, text):
    """The answer without its new test: the test's file taken away from the copy and its part of the patch, which
    is written back (the workflow commits the patch it judged). Returns the patch's new text."""
    inner.run(["git", "-C", str(workdir), "-c", "core.hooksPath=/dev/null", "apply", "-R", "--include=" + test,
                str(patch)], workdir)
    text = "".join(part for part in re.split(r"(?m)^(?=diff --git )", text)
                   if not part.startswith("diff --git a/%s b/%s\n" % (test, test)))
    Path(patch).write_text(text, "utf-8")
    return text


# what a verdict proves, best first: the failing tests pass (solved), part of the failure gone (progress), the quick
# checks only, the failed operation to be done again before the merge (untested)
PROVEN = ("solved", "progress", "untested")


def _ranked(verdicts, names):
    """[(name, its verdict)] of the answers a round may take, the best first (choose says by what)."""
    found = []
    for n, name in enumerate(names):
        try:
            v = json.loads((Path(verdicts) / ("verdict-" + name) / "verdict.json").read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if v.get("verdict") in PROVEN:
            found.append((name, n, v))
    identity = _tool("ai-providers").model_identity
    who = {name: identity(v.get("model")) or name for name, _n, v in found}

    def rank(item):
        name, n, v = item
        agree = len({who[other] for other, _m, w in found if v.get("effect") and w.get("effect") == v.get("effect")}
                    - {who[name]})
        turns = taken_before(verdicts, name, v) if v["verdict"] == "untested" else 0
        return (-PROVEN.index(v["verdict"]), gain(v.get("detail")), agree, -turns, -int(v.get("size") or 0), -n)
    return [(name, v) for name, _n, v in sorted(found, key=rank, reverse=True)]


def choose(verdicts, names):
    """The answer the round takes, by what AUTOMAT's judge proved of it, never by who answered first (2026-12-07,
    PR #540: five answers, a comment and a half fix among them, were all "untested" and the first provider asked
    won): a whole fix (solved), else the progress that took most away, else an answer that passed the quick checks
    of a failure that names no test (untested: the failed job must pass on it before the merge, tools/automerge.py
    unproven_jobs). Among equals, the answer whose effect more other passing answers wrote on their own (the free
    models agreeing: one model served by two providers agrees once, tools/ai-providers.py model_identity), then,
    when nothing proves them (untested), the answer of the provider whose answers the earlier rounds of this failure
    took least (taken_before: 2026-12-20, the first provider asked was taken six rounds of six, each proof failed,
    and an answer that named the cause was never tried, docs/automat/JAMS.md 51), then the smaller change, then the
    order asked. "" when none may be taken (no-effect never)."""
    ranked = _ranked(verdicts, names)
    return ranked[0][0] if ranked else ""


def second(verdicts, names, first):
    """The answer a round proves beside the one it takes (tools/automat-trial.py): when nothing could test the
    taken one (untested), the next untested answer in the same order that does something else (another effect).
    "" when the taken answer was proven by a test, or no other answer differs: then one proof is enough."""
    ranked = _ranked(verdicts, names)
    taken = dict(ranked).get(first) or {}
    if taken.get("verdict") != "untested":
        return ""
    # nothing ranks under an untested answer but untested answers (PROVEN's order)
    return next((name for name, v in ranked if name != first and v.get("effect")
                 and v.get("effect") != taken.get("effect")), "")


def taken_before(verdicts, name, verdict):
    """How many earlier rounds of this failure took an answer of the provider that wrote this one, as the check's
    preparation read it in AUTOMAT's memory (prepared, "taken": beside the verdict); 0 when it left none."""
    try:
        taken = json.loads((Path(verdicts) / ("verdict-" + name) / "prepare.json").read_text("utf-8")).get("taken")
        return int((taken or {}).get(str(verdict.get("model") or "").partition(" / ")[0] or name) or 0)
    except (OSError, ValueError, AttributeError, TypeError):
        return 0


def same_answer(answers, names, name):
    """The provider asked before name (the round's order) whose answer is name's own, byte for byte, else "": the
    same patch on the same copy is judged once (2026-12-07, a simulated update of the system's modules: Groq and Cloudflare wrote the same
    219 lines, and two machines judged them), and that verdict is name's too (fill)."""
    def patch(who):
        try:
            return (Path(answers) / (ANSWER + who) / "fix.patch").read_bytes()
        except OSError:
            return b""
    mine = patch(name)
    if not mine.strip() or name not in names:
        return ""
    return next((other for other in names[:names.index(name)] if patch(other) == mine), "")


def fill(answers, verdicts, names):
    """Every answer judged as another's (same_answer) gets that one's verdict as its own, when there is one: a
    check that did not finish there leaves it without, as its own would have. Its model stays its own: two models
    that wrote the same answer agree (choose)."""
    import shutil
    for name in names:
        first, mine = same_answer(answers, names, name), Path(verdicts) / ("verdict-" + name)
        if first and not (mine / "verdict.json").is_file() \
                and (Path(verdicts) / ("verdict-" + first) / "verdict.json").is_file():
            shutil.copytree(Path(verdicts) / ("verdict-" + first), mine, dirs_exist_ok=True)
            verdict = json.loads((mine / "verdict.json").read_text("utf-8"))
            verdict["model"] = answer_model(Path(answers) / (ANSWER + name) / "reserve.json")
            (mine / "verdict.json").write_text(json.dumps(verdict, indent=1) + "\n", "utf-8")
            print("%s: the same answer as %s's, judged once" % (name, first))


# a round waits this long before it is started again: the resume is scheduled four times an hour, as GitHub drops
# many scheduled runs (2026-12-03: three of the hourly resumes ran in the whole day), still about one round an hour
MIN_WAIT_MINUTES = 50
MAX_ROUND = 60
# a round's run by its title (automat-fix.yml's run-name), with its branch: the resume's own runs have another
ROUND_TITLE = re.compile(r"^AUTOMAT fix (automation/[A-Za-z0-9._/-]+)(?: round \d+)?$")


def _when(text):
    from datetime import datetime
    return datetime.strptime(str(text)[:19], "%Y-%m-%dT%H:%M:%S")


def resume(runs, waiting, tips, now):
    """The inputs of the rounds to start again: per branch its newest waiting round, when no run of that branch
    came after it or is still running and the branch is where the round left it. Never given up for its age
    (2026-12-05: after 48 hours a round was left to a daily check that never took it). A round of another day, or
    after MAX_ROUND rounds in a row, starts again at round 1."""
    newest, busy = {}, set()
    for run in sorted(runs, key=lambda r: str(r.get("created_at") or ""), reverse=True):
        m = ROUND_TITLE.match(str(run.get("display_title") or ""))
        if not m:
            continue
        branch = m.group(1)
        if run.get("status") != "completed":
            busy.add(branch)
        if branch not in newest:
            newest[branch] = run
    out = []
    for branch, run in sorted(newest.items()):
        inputs = waiting.get(str(run.get("id")))
        if branch in busy or not isinstance(inputs, dict) or inputs.get("push_branch") != branch:
            continue
        if run.get("conclusion") == "cancelled":
            continue                  # stopped by a person (2026-12-03: a loop stopped by hand came back): not waiting
        age = (_when(now) - _when(run.get("created_at"))).total_seconds() / 3600
        if age * 60 < MIN_WAIT_MINUTES:
            continue                  # waited too little yet: a later resume of the hour starts it
        if tips.get(branch, "") not in (inputs.get("checkout"), inputs.get("push_tip")) or not tips.get(branch):
            continue
        again = dict(inputs)
        if str(run.get("created_at"))[:10] != str(now)[:10] or int(again.get("round") or 1) > MAX_ROUND:
            again["round"] = "1"
        out.append(again)
    return out


KEPT = "prepared"            # in a store (keep): the copy's .autofix/ as its preparation left it
BASIS = "basis.json"         # in a store: what that preparation was made from (basis)


def digest(data):
    """A short fingerprint of bytes or text (a preparation's basis)."""
    import hashlib
    return hashlib.sha256(data if isinstance(data, bytes) else str(data).encode("utf-8")).hexdigest()[:16]


def machine(root=ROOT):
    """What a copy's tests depend on besides its code: this Python and its packages, the system's packages, the
    runner's image and the AdBlock engine built in root."""
    import subprocess
    from importlib import metadata
    packages = sorted("%s %s" % (d.metadata["Name"], d.version) for d in metadata.distributions())
    try:
        system = subprocess.run(["dpkg-query", "-W", "-f", "${Package} ${Version} ${Architecture}\n"],
                                capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        system = ""
    built = Path(root) / _inner(root).ENGINE_BUILT
    return {"python": sys.version, "packages": digest("\n".join(packages)), "system": digest(system),
            "image": "%s %s" % (os.environ.get("ImageOS", ""), os.environ.get("ImageVersion", "")),
            "engine": digest(built.read_bytes()) if built.is_file() else ""}


def basis(workdir, inputs, root=ROOT):
    """What one preparation of a copy depends on: the copy's commit, root's (the tools and main's code its normal
    run reads), the preparation's own inputs (inputs: the failure, the memory, the branch...) and the machine. Two
    preparations of the same basis are the same work, and the second one is not done (reuse)."""
    def head(where):
        code, out = _inner(root).run(["git", "-C", str(where), "rev-parse", "HEAD"], where)
        return out.strip() if code == 0 else ""
    return {"code": {"copy": head(workdir), "root": head(root), "inputs": inputs}, "machine": machine(root)}


def _files(source, dest):
    """The regular files under source copied to dest (never a link: it could point anywhere on the machine)."""
    import shutil
    for path in sorted(Path(source).rglob("*")):
        if path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)):
            target = Path(dest) / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def keep(workdir, store, info, made_from):
    """One preparation's result for the jobs that follow (reuse): the copy's .autofix/, the result (info) and its
    basis (made_from, read before the preparation)."""
    import shutil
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


def prepared(a, root=ROOT):
    """prepare, once a round (2026-12-07): the job base prepares the copy and keeps the result (--keep); the AIs'
    jobs take it as it is (--shown: they run no code of the branch, nothing is prepared there), and each check job
    takes it when its own machine and code are the same (--reuse), else prepares its copy again itself."""
    mem = _tool("automat-memory", root)
    wide = a.round > 1

    def of(path):                     # a file's digest; "" when there is none
        try:
            return digest(Path(path).read_bytes())
        except (OSError, TypeError):
            return ""
    inputs = {"failure": of(a.failure), "listed": of(Path(a.failure).with_name(ENV_LIST)), "memory": of(a.memory),
              "component": a.component, "wide": wide}
    now = basis(a.workdir, inputs, root)
    info = reuse(a.reuse, a.workdir, now, same_machine=not a.shown) if a.reuse else None
    if info is not None:
        print("the round's preparation taken: the same code, inputs%s" % ("" if a.shown else " and machine"))
        return info
    if a.shown:
        return {"ok": False, "flaky": False, "tests": [], "why": "the round's preparation is not of this copy"}
    memory = mem.load(a.memory) if a.memory else mem.empty()
    info = prepare(a.workdir, a.failure, a.component, memory, root, wide)
    # whose answers the earlier rounds of this failure took: among equal answers nothing proves, the turn is
    # another provider's (choose)
    info["taken"] = mem.taken(memory, a.component, info.get("signature") or "", PROVEN)
    if a.keep:
        keep(a.workdir, a.keep, info, now)
    return info


def _failed_jobs(failure, root):
    """The note's arguments of a round: the failure's failed jobs (--job, tools/automat-rules.py failed_jobs; the
    plan's own failure, which names the run, else the copy's). Their next success on main after a merge proves the
    published fix, and the same error attempted again in one of them shows it did not hold."""
    try:
        text = Path(failure).read_text("utf-8", "replace")
    except OSError:
        return []
    jobs = _rules(root).failed_jobs(text, Path(root) / ".github" / "workflows")
    return [arg for job in jobs for arg in ("--job", "%s|%s" % job)]


def _note(memory_path, component, name, answer, verdict, chosen, failure, root):
    """One provider's answer of the round in AUTOMAT's memory (tools/automat-memory.py note): its outcome (a proven
    answer not chosen is a "candidate": the model's ability is kept, nothing of it was pushed), its proof, who wrote
    it, its files, its patch and the failed jobs that will prove it."""
    provider, _, model = answer_model(answer / "reserve.json").partition(" / ")
    outcome = verdict.get("outcome") or "no-fix"
    if verdict.get("verdict") in PROVEN and name != chosen:
        outcome = "candidate"
    cmd = [sys.executable, "-I", str(Path(root) / "tools" / "automat-memory.py"), "note", "--memory",
           str(memory_path), "--component", component, "--failure", str(answer / "failure-core.md"),
           "--outcome", outcome, "--proof", str(verdict.get("verdict") or ""),
           "--provider", provider or name, "--model", model,
           "--files", ",".join(verdict.get("files") or [])[:400],
           "--detail", ("%s: %s" % (verdict.get("verdict"), verdict.get("detail") or "")).strip(": ")[:300]]
    if (answer / "fix.patch").is_file():
        cmd += ["--patch", str(answer / "fix.patch")]
    if (answer / "summary.md").is_file():
        cmd += ["--summary", str(answer / "summary.md")]
    cmd += _failed_jobs(failure or answer / "failure-core.md", root)
    code, out = _inner(root).run(cmd, Path(memory_path).parent)
    if code != 0:
        raise RuntimeError("the memory could not be written: " + out[-300:])
    return "%s: %s %s: %s %s" % (component, provider or name, model, verdict.get("verdict"),
                                 str(verdict.get("detail") or "")[:200])


def round_part(answer, verdict):
    """What one provider did in the round, for the quota's record of its availability (tools/ai-quota.py ran,
    ROUND_CLASSES): "patch"; "no-patch" (it answered, nothing usable); or, when no answer was read, why: the
    reserve's own result (NOT_ASKED, "error") with the commonest stop of its requests after it ("error:cutoff", the
    status's "stops": checked there, round_class). "" when the reserve had its answer or never ran: AUTOMAT's own
    step did not finish, which is never counted for or against a provider (the owner, 2026-12-07); or the answer
    is a trial's (tools/automat-trial.py read): nobody was asked for it in this round."""
    status = reserve_status(Path(answer) / "reserve.json")
    if status.get("trial"):
        return ""
    if verdict.get("verdict") != "not-asked":
        return "no-patch" if verdict.get("verdict") == "no-patch" else "patch"
    result = str(status.get("result") or "")
    if result not in NOT_ASKED + ("error",):
        return ""
    stops = status.get("stops") if isinstance(status.get("stops"), dict) else {}
    stops = {str(k)[:20]: v for k, v in stops.items() if isinstance(v, int) and not isinstance(v, bool)}
    return result + (":" + max(sorted(stops), key=stops.get) if stops else "")


def record_round(memory_path, quota_path, component, answers, verdicts, names, root=ROOT, failure=""):
    """Every provider's attempt of this round into AUTOMAT's memory (_note), its use into the quota
    (tools/ai-quota.py merge) and what each provider did (round_part, with the round itself: ran): {"lines",
    "next"}. next is "again" when somebody was asked (the next round starts at once), "" when nobody could be
    asked. The chosen answer is "published": its whole tests, the review and the merge decide."""
    lines, asked, parts, run = [], False, [], _inner(root).run
    # the round's chosen answer is the one "published", and it is noted last: a note closes the component's earlier
    # published fix, and must never close another answer of the same round (2026-12-07, PR #540: the fix pushed was
    # recorded "tests-failed" by the four answers noted after it, and its patch refused as "already failed")
    chosen = choose(verdicts, names)
    for name in [n for n in names if n != chosen] + [n for n in names if n == chosen]:
        answer = Path(answers) / (ANSWER + name)
        try:
            verdict = json.loads((Path(verdicts) / ("verdict-" + name) / "verdict.json").read_text("utf-8"))
            # a provider that was no part of the round (no answer of its job) has nothing recorded
            part = round_part(answer, verdict) if answer.is_dir() else ""
            parts += ["--asked", "%s=%s" % (name, part)] if part else []
        except (OSError, ValueError):
            # AUTOMAT's own check did not finish: not the AI's error, never counted against it (the owner, 2026-12-07)
            verdict = {"verdict": "not-asked", "detail": "AUTOMAT's check did not finish"}
        if (answer / "usage.json").is_file() and quota_path:
            run([sys.executable, "-I", str(Path(root) / "tools" / "ai-quota.py"), "merge", "--state",
                 str(quota_path), "--delta", str(answer / "usage.json")], Path(memory_path).parent)
        if verdict.get("verdict") == "not-asked" or not (answer / "failure-core.md").is_file():
            lines.append("%s: %s not asked now (%s)" % (component, name, str(verdict.get("detail", ""))[:120]))
            continue
        asked = True
        lines.append(_note(memory_path, component, name, answer, verdict, chosen, failure, root))
    # the watchdog (tools/ai-quota.py ran: days with no free provider at all, read by the owner's notices): whether
    # anybody could be asked in this round
    if quota_path:
        run([sys.executable, "-I", str(Path(root) / "tools" / "ai-quota.py"), "ran", "--state", str(quota_path),
             "--result", "answered" if asked else "no-provider", "--component", component] + parts,
            Path(memory_path).parent)
    return {"lines": lines, "next": "again" if asked else ""}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("prepare", "judge", "choose", "second", "record", "resume", "behind", "left",
                                     "same", "fill", "found", "others"))
    ap.add_argument("--provider", default="")
    ap.add_argument("--checkout", default="")
    ap.add_argument("--branch", default="", help="found: the branch the fix goes to")
    ap.add_argument("--runs")
    ap.add_argument("--waiting")
    ap.add_argument("--tips")
    ap.add_argument("--now", default="")
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--github", default="", help="left: OWNER/NAME, whose runs on main are read (GET calls)")
    ap.add_argument("--workdir")
    ap.add_argument("--failure")
    ap.add_argument("--component", default="")
    ap.add_argument("--memory")
    ap.add_argument("--quota")
    ap.add_argument("--patch")
    ap.add_argument("--status")
    ap.add_argument("--answers")
    ap.add_argument("--verdicts")
    ap.add_argument("--names", default="[]")
    ap.add_argument("--repair", help="record: the directory of what tools/automat-repair.py found in this round")
    ap.add_argument("--trial", help="record: the directory of what tools/automat-trial.py read in this round")
    ap.add_argument("--out")
    ap.add_argument("--round", type=int, default=1, help="prepare: this round of the same failure")
    ap.add_argument("--keep", help="prepare: where its result goes for the round's other jobs")
    ap.add_argument("--reuse", help="prepare: the result kept by the round's job base, taken when made the same way")
    ap.add_argument("--shown", action="store_true", help="prepare: only what the AI is shown, nothing run here")
    a = ap.parse_args(argv)
    root = Path(a.repo)
    names = json.loads(a.names) if a.names.startswith("[") else [n for n in a.names.split(",") if n]
    if a.cmd == "prepare":
        info = prepared(a, root)
        Path(a.out).write_text(json.dumps(info, indent=1) + "\n", "utf-8")
        print(info["why"] or "prepared: %s" % ", ".join(info["tests"]))
        return 0 if info["ok"] else 1
    if a.cmd == "judge":
        status = None
        if a.status:
            try:
                status = json.loads(Path(a.status).read_text("utf-8"))
            except (OSError, ValueError):
                status = None
        given = Path(a.patch).read_text("utf-8", "replace") if a.patch and Path(a.patch).is_file() else ""
        verdict, detail, files = judge(a.workdir, a.patch, root, status, a.component)
        outcome = OUTCOME[verdict]
        may = _rules(root).listed(Path(a.workdir) / ".autofix" / ADAPT_LIST)
        judged = Path(a.patch).read_text("utf-8", "replace") if given else ""
        if judged != given:             # a new test that proved nothing was dropped: the patch that is committed
            Path(a.out).with_name("fix.patch").write_text(judged, "utf-8")
        size = sum(1 for ln in judged.splitlines() if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---")))
        Path(a.out).write_text(json.dumps({"verdict": verdict, "outcome": outcome, "detail": detail, "files": files,
                                           "adapted": sorted(set(files) & set(may)), "effect": effect(judged),
                                           "size": size, "model": answer_model(a.status) if a.status else ""},
                                          indent=1) + "\n", "utf-8")
        print("%s%s" % (verdict, (" (%s)" % detail) if detail else ""))
        return 0
    if a.cmd == "choose":
        print(choose(a.verdicts, names))
        return 0
    if a.cmd == "second":                       # the answer proven beside the one taken (--provider)
        print(second(a.verdicts, names, a.provider))
        return 0
    if a.cmd == "found":                        # where AUTOMAT found the error, for the reserves and the rules
        print(" ".join(found_in(a.workdir, a.branch)))
        return 0
    if a.cmd == "others":
        # every provider of the registry, not the round's: a round started by hand for one provider alone
        # listed nobody else, so the job asked Antigravity first and recorded its answer as that provider's
        print(",".join(n for n in _tool("ai-providers", root).all_names() if n != a.provider))
        return 0
    if a.cmd == "same":
        print(same_answer(a.answers, names, a.provider))
        return 0
    if a.cmd == "fill":
        fill(a.answers, a.verdicts, names)
        return 0
    if a.cmd == "behind":
        print("yes" if behind_main(a.checkout, root) else "")
        return 0
    if a.cmd == "left":
        print("yes" if left_by_main(a.github, a.failure, root) else "")
        return 0
    if a.cmd == "resume":
        from datetime import datetime, timezone
        runs = json.loads(Path(a.runs).read_text("utf-8"))
        waiting = {}
        for f in Path(a.waiting).glob("*/automat-waiting.json"):
            try:
                waiting[f.parent.name] = json.loads(f.read_text("utf-8"))
            except (OSError, ValueError):
                continue
        tips = json.loads(Path(a.tips).read_text("utf-8"))
        now = a.now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        print(json.dumps(resume(runs, waiting, tips, now)))
        return 0
    record(a, names, root)
    return 0


def record(a, names, root):
    """The command "record": the round's answers and verdicts into AUTOMAT's memory and quota, written to --out."""
    refused = refusal(a.answers) or taken_back(a.repair, root)
    # the branch's last fix was refused at the merge (the plan's "Why earlier fixes were refused") or its tests
    # taken back by AUTOMAT's own repair: its record ends with that reason, and keeps its patch for the next
    # attempt to start from (tools/automat-memory.py). Its own proof failed and AUTOMAT took the fix back: its
    # record ends as failed now, in the round that asks nobody, so the next one's AIs are shown it among the
    # failures and the same answer is not taken twice (docs/automat/JAMS.md 67). Its proof failed further on and
    # it stays: no failure of the error it answered, its patch is not one that "already failed" (JAMS.md 69)
    repaired = _tool("automat-repair", root).read(a.repair)
    ended = ["--outcome", "merge-refused", "--detail", refused] if refused else \
        ["--outcome", "tests-failed", "--failure", a.failure or ""] if repaired.get("fixes") else \
        ["--outcome", "partial", "--failure", a.failure or ""] if repaired.get("past") else []
    if ended:
        _inner(root).run([sys.executable, "-I", str(Path(root) / "tools" / "automat-memory.py"), "note",
                          "--memory", str(a.memory), "--component", a.component] + ended, Path(a.memory).parent)
    # the second answer of the round before failed its proof beside the fix: its record ends there
    _tool("automat-trial", root).remember(a.memory, a.component, a.trial)
    out = record_round(a.memory, a.quota, a.component, a.answers, a.verdicts, names, root, a.failure or "")
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
