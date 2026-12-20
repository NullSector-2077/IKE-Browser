#!/usr/bin/env python3
"""Prepare the code an automatic fix starts from (no AI here).

Reads the failure description (.autofix/failure.md, written by
tools/autofix-plan.py) and finds the places of the repository it names:
Python tracebacks ('File ".../ike/weather.py", line 12'), pytest and ruff
locations ("ike/weather.py:12:5:", "tests/test_x.py:88"). For each place it
writes the code around it, with line numbers, to .autofix/context.md, and the
list of the files involved to .autofix/related.txt:

- the assistants, which cannot open files at all, work from it
  (tools/autofix-reserve.py);
- AUTOMAT's rules then judge the fix (tools/automat-rules.py).

A test file that failed also brings in the I.K.E. modules it names ("from ike
import lookalike", "ike.shields") and, since 1.1.19, the page scripts it names
("fingerprint.js"), as the cause is often there; when the failure names no line
outside the tests, the code its own distinctive words point at (words_places,
2026-12-02: a page script's error); and so do the files of
I.K.E. the latest commits changed (autofix trial 4: the reserves, which cannot
open files, were given only the failing tests and could not see the code that
broke them). A program of AUTOMAT's that a failed command ran (a build script
under tools/, 2026-12-07) comes first among the files involved (ran_tool), and
before it the reserved part the plan found the error in (reserved_at_fault,
rule 11: the one file its repair changes). On a
branch earlier rounds already changed, what their fixes changed in the files
involved follows the code (kept_fixes).

    autofix-context.py --repo DIR [--failure FILE] [--out-dir DIR]
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOTS = ("ike/", "tests/", "tools/", "docs/", "ike-adblock/src/", "vendor/adblock/")
AROUND = 30                 # lines before and after a place
MAX_PLACES = 8
MAX_LINES = 700             # all excerpts together
MAX_RELATED = 12
RECENT_COMMITS = 4          # the latest commits looked at (first parent)
MAX_RECENT = 6


def _tool(name):
    """A tool next to this script (tools/<name>.py)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ike_" + name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _tool("automat-rules")


def never_changed(path):
    """A file no AI may change wherever AUTOMAT found the error (tools/automat-rules.py allowed_path, the one list):
    never brought in or shown as a file to change, so no assistant is led to change one (a refusal for safety stops
    every reserve). What an AI may and must repair is shown: I.K.E.'s own code (the ad blocker's wrapper too),
    YouTube's ad blocking, AUTOMAT's own tools, "Nothing gets worse" on the weekly proof's branch (rule 8), a test
    adapted to an update, a workflow where AUTOMAT found the error in its own steps (rule 10)."""
    adapt = RULES.adaptable(RULES.ADAPT_ON[0], [path])
    return bool(RULES.allowed_path(path, youtube=True, own=True, adapt=adapt, proof=True, workflow=True))
MAX_EXAMPLES = 3            # other places that use a missing name (1.1.16)
KEPT_CHARS = 6000           # the fixes earlier rounds left on the branch, the newest first
EXAMPLE_AROUND = 4
_MISSING = re.compile(r"has no attribute '(\w+)'|name '(\w+)' is not defined|cannot import name '(\w+)'")

_PLACE = re.compile(
    r'File "(?:[^"]*/)?((?:ike|tests|tools|docs|vendor/adblock)/[\w./-]+\.py)", line (\d+)'    # traceback
    r"|(?<![\w/.-])((?:ike|tests|tools|docs)/[\w./-]+\.(?:py|js|json|md|txt)):(\d+)"   # pytest, ruff
    # cargo ("--> src/lib.rs:12:5", from inside ike-adblock/): I.K.E.'s own wrapper.
    # The engine's files (~/.cargo/registry/...adblock-0.13.6/src/...) are never matched:
    # an upstream problem is for the maintenance, not for a fix in here.
    r"|(?:-->|at) (?:ike-adblock/)?(src/[\w/-]+\.rs):(\d+)")
_MODULE = re.compile(r"\bfrom ike(?:\.(\w+))? import ([\w, ]+)|\bike[./](\w+)\b")


def places(text, repo):
    """[(file, line)] named by the failure, existing in the repository, in order."""
    out = []
    for m in _PLACE.finditer(text):
        if m.group(5):
            path, line = "ike-adblock/" + m.group(5), m.group(6)
        else:
            path, line = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        if path.startswith("./"):
            path = path[2:]
        if ".." in Path(path).parts or not path.startswith(ROOTS):
            continue
        if (repo / path).is_file() and (path, int(line)) not in out:
            out.append((path, int(line)))
    return out


# a file the failure names by its path without a line ("ike-adblock/src/lib.rs" read by a test that compares a
# version): a simulated Rust update, 2026-12-04, where every AI answered that the file to change was not shown. Only a
# path in quotes, as code names a file it reads: the test lists of the job's commands are not the error's
_NAMED = re.compile(r"""(["'])((?:ike|ike-adblock/src|tools|docs|vendor/adblock)/[\w./-]*[\w-]"""
                    r"""\.(?:py|js|rs|json|md|txt))\1""")


def files_named(text, repo):
    """Files of I.K.E. (not tests) the failure names in quotes by their path, with no line: in order, never a
    file a fix may not change (never_changed), never a link."""
    out = []
    for m in _NAMED.finditer(text):
        path = m.group(2)
        if ".." in Path(path).parts or never_changed(path) or path in out or not path.startswith(ROOTS):
            continue
        p = repo / path
        if p.is_file() and not p.is_symlink():
            out.append(path)
    return out


def ran_tool(failure, repo):
    """[the program of AUTOMAT's a failed command ran] (tools/autofix-plan.py tool_ran: the command of a
    CalledProcessError, a shell running tools/x.sh), when a fix may change it: first among the files involved, so
    that it is shown whole and rule 7 holds for it (tools/automat-fix.py found_in reads the first ones). 2026-12-07:
    tools/build-translate-runtime.sh failed under tools/translate-update.py, and only that one was shown."""
    return _changeable([_tool("autofix-plan").tool_ran(failure)], repo)


def workflow_at_fault(failure, repo):
    """[the workflow and the local action the plan found the error in] (tools/autofix-plan.py workflow_found, rule 10),
    when a fix may change them: first among the files involved, as ran_tool's, so that rule 10 holds for them."""
    found = _tool("autofix-plan").workflow_found(failure)
    return _changeable(found[0] if found else [], repo)


def reserved_at_fault(failure, repo):
    """[the reserved part the plan found the error in] (tools/autofix-plan.py reserved_found, rule 11): first among
    the files involved, though no other fix may change it (never_changed), since its repair changes that file only."""
    found = _tool("autofix-plan").reserved_found(failure)
    path = found[0] if found and RULES.reserved_branch(found[0]) else ""
    return [path] if path and (repo / path).is_file() and not (repo / path).is_symlink() else []


def _changeable(paths, repo):
    """The paths that are files of the repository (never a link) a fix may change."""
    return [p for p in paths if p and not never_changed(p) and (repo / p).is_file() and not (repo / p).is_symlink()]


def modules_named(test_text, repo):
    """I.K.E. modules a test file names: ike/<name>.py files that exist."""
    found = []
    for m in _MODULE.finditer(test_text):
        names = []
        if m.group(1):
            names.append(m.group(1))
        if m.group(2) and not m.group(1):
            names += [n.strip() for n in m.group(2).split(",")]
        if m.group(3):
            names.append(m.group(3))
        for n in names:
            p = "ike/%s.py" % n
            if n and (repo / p).is_file() and p not in found:
                found.append(p)
    return found


def excerpt(repo, path, line, around=AROUND):
    lines = (repo / path).read_text("utf-8", errors="replace").splitlines()
    start, end = max(1, line - around), min(len(lines), line + around)
    body = "\n".join("%5d  %s" % (n, lines[n - 1]) for n in range(start, end + 1))
    return start, end, body


def name_lines(repo, name):
    """(file, line, its text) of every line of I.K.E.'s own Python code that holds a name as a word."""
    word = re.compile(r"\b%s\b" % re.escape(name))
    for path in sorted(str(p.relative_to(repo)) for p in (repo / "ike").rglob("*.py")):
        for i, text in enumerate((repo / path).read_text("utf-8", errors="replace").splitlines(), 1):
            if word.search(text):
                yield path, i, text


def examples(repo, failure, found):
    """(text, files): where the names an error says are missing are used elsewhere in the code.
    2026-11-19: after a (simulated) PyQt change a reserve did not know the right
    form of an enum, while ike/dialogs.py used it correctly a few lines away
    from where it is defined. Only I.K.E.'s own code, a few lines each. The files are
    editable (never_changed is false): 2026-12-06, a simulated update of the system's modules: a function Python
    no longer had was called in four files; the others were shown here as "code that works"
    and an answer that repaired one of them was refused as "not one of the files shown"."""
    names = []
    for m in _MISSING.finditer(failure):
        n = next(g for g in m.groups() if g)
        if n not in names and len(n) > 3:
            names.append(n)
    if not names:
        return "", []
    failing = {path for path, _line in found}     # the failing files may hold the same mistake elsewhere
    parts, files = [], []
    for name in names[:3]:
        seen = set(failing)
        for path, i, _text in name_lines(repo, name):
            if len(parts) >= MAX_EXAMPLES:
                break
            if path in seen:
                continue
            seen.add(path)                        # the first line of each file
            body = excerpt(repo, path, i, EXAMPLE_AROUND)[2]
            parts.append("### `%s` uses `%s` (line %d)\n\n```text\n%s\n```\n" % (path, name, i, body))
            files.append(path)
    if not parts:
        return "", []
    return ("\n# The same names elsewhere in I.K.E.\n\nThe error says a name is missing; here the same name "
            "is used elsewhere in I.K.E.'s code.\n\n" + "\n".join(parts)), [f for f in files if not never_changed(f)]


_SCRIPT = re.compile(r"\b([\w-]+\.js)\b")


def scripts_named(test_text, repo):
    """I.K.E.'s page scripts a test file names: ike/resources/<name>.js files that exist."""
    found = []
    for m in _SCRIPT.finditer(test_text):
        p = "ike/resources/%s" % m.group(1)
        if (repo / p).is_file() and p not in found:
            found.append(p)
    return found


_WORD = re.compile(r"[A-Za-z_][\w:.-]{5,60}")
WORD_FILES = 3              # a word found in more of I.K.E.'s files says nothing about where the error is
MAX_WORD_FILES = 2          # files brought in by the test's own words
WORD_PLACES = 3             # places of each such file, apart from each other
_NOT_CODE = ("ike/resources/ubo-scriptlets.json", "ike/resources/darkreader", "ike/resources/icons/")


def _code_files(repo):
    """I.K.E.'s own code: its modules and page scripts (not what comes from others)."""
    out = []
    for p in sorted((repo / "ike").rglob("*")):
        rel = p.relative_to(repo).as_posix()
        if p.is_file() and not p.is_symlink() and p.suffix in (".py", ".js") and not rel.startswith(_NOT_CODE):
            out.append(rel)
    return out


def words_places(repo, words):
    """[(file, line)] of I.K.E.'s code a failing test points at by its own words (2026-12-02: a page script's error
    names no line of I.K.E.'s code, only the test; the AIs got the test alone and said the code was not there).
    The distinctive words (names, strings, events: found in at most WORD_FILES of I.K.E.'s files), the files that
    hold the most of them, rarer words counting more, and in each the line that holds the most."""
    texts = {}
    for rel in _code_files(repo):
        try:
            texts[rel] = (repo / rel).read_text("utf-8", errors="replace")
        except OSError:
            continue
    holders = {w: [f for f, t in texts.items() if w in t] for w in words}
    rare = {w: fs for w, fs in holders.items() if 0 < len(fs) <= WORD_FILES}
    score = {}
    for w, fs in rare.items():
        for f in fs:
            score[f] = score.get(f, 0) + 1.0 / len(fs)
    out = []
    ranked = sorted(score, key=lambda f: (-score[f], f))[:MAX_WORD_FILES]
    for f in [f for f in ranked if score[f] >= score[ranked[0]] / 2]:     # a far weaker second file is noise
        mine = [w for w, fs in rare.items() if f in fs]
        lines = texts[f].splitlines()
        hits = sorted(((sum(w in ln for w in mine), -i) for i, ln in enumerate(lines)), reverse=True)
        chosen = []
        for n, i in hits:
            if n == 0 or len(chosen) == WORD_PLACES:
                break
            if all(abs(-i - c) > 2 * AROUND for c in chosen):       # places apart: a long file's other parts
                chosen.append(-i)
        out += [(f, c + 1) for c in sorted(chosen)]
    return out


def _git_log(repo, *args):
    """git log's output on the repository: read only, with no configuration, hook or attribute of the tree; ""
    when git cannot tell."""
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ATTR_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0")
    try:
        out = subprocess.run(["git", "-C", str(repo), "-c", "safe.directory=*", "-c", "core.hooksPath=" + os.devnull,
                              "-c", "core.fsmonitor=false", "log", "--no-renames", "--no-color", *args],
                             capture_output=True, text=True, timeout=30, env=env)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout if out.returncode == 0 else ""


def kept_fixes(repo, shown):
    """What the fixes of earlier rounds, committed on this branch and not in main, changed in the files shown or
    involved, the newest first; "" when there is none. An AI is shown a file as it is now: it cannot tell I.K.E.'s code from
    an earlier round's answer, which the fix may have to correct or take away (2026-12-05, a simulated Qt update: a line a
    kept answer had put at the top of ike/window.py made the later answers fail, and no AI took it away)."""
    files = [p for p in shown if not p.startswith("tests/")]
    log = _git_log(repo, "--no-merges", "--grep=^autofix: attempt [0-9]* after a failure of ", "-p",
                   "--format=%x00%H An earlier round's fix (%ad):", "--date=short", "origin/main..HEAD", "--", *files)
    # not the fixes AUTOMAT took back since (tools/automat-repair.py): the code no longer holds them
    gone = _tool("automerge").taken_in(
        _git_log(repo, "--first-parent", "--format=%B%x00", "origin/main..HEAD").split("\0")) if files else set()
    kept = [f.strip().split(" ", 1) for f in log.split("\0") if f.strip()] if files else []
    fixes, used = [], 0
    for fix in (text for sha, text in kept if sha not in gone):
        fix = "\n".join(ln for ln in fix.splitlines() if not ln.startswith(("diff --git ", "index ")))
        if fixes and used + len(fix) > KEPT_CHARS:
            break
        fixes.append(fix[:KEPT_CHARS])
        used += len(fix)
    if not fixes:
        return ""
    return ("\n## What the fixes of earlier rounds changed in these files (kept on this branch, the newest first)\n\n"
            "The code above already holds these changes. They are earlier answers to this same work, not I.K.E.'s "
            "code as it was before it: a fix may build on them, correct them or take them away.\n\n```diff\n%s\n```\n"
            % "\n\n".join(fixes).replace("```", "` ` `"))


def recent_changes(repo, commits=RECENT_COMMITS):
    """Files of I.K.E. (ike/, tests/, tools/) the latest commits changed, the
    newest first; a merge counts as its changes to the first parent; [] when
    git cannot tell."""
    found = []
    for line in _git_log(repo, "-n", str(commits), "--first-parent", "-m", "--format=", "--name-only",
                         "HEAD").splitlines():
        p = line.strip()
        if (p.startswith(("ike/", "tests/", "tools/")) and p not in found and not never_changed(p)
                and not p.startswith(("tests/data/", "tools/build-")) and (repo / p).is_file()
                and not (repo / p).is_symlink()):
            found.append(p)
    return found[:MAX_RECENT]


PURPOSE_CHARS = 400
PURPOSE_FILES = 6


def purposes(repo, paths):
    """What each file the failure names is for: the first paragraph of its module docstring (read
    with Python's parser, never run), a few lines at no extra call. The free models know nothing of
    I.K.E.'s code between calls; its modules say what they are for at their top."""
    import ast
    lines, seen = [], set()
    for path in paths:
        if path in seen or not path.endswith(".py") or len(lines) >= PURPOSE_FILES:
            continue
        seen.add(path)
        try:
            target = repo / path
            if target.is_symlink():
                continue
            doc = ast.get_docstring(ast.parse(target.read_text("utf-8", errors="replace"))) or ""
        except (OSError, SyntaxError, ValueError):
            continue
        first = " ".join(doc.strip().split("\n\n", 1)[0].split()).replace("`", "'")
        if first:
            lines.append("- `%s`: %s" % (path, first[:PURPOSE_CHARS]))
    return "\n## What these files are for (their own first lines)\n\n%s\n" % "\n".join(lines) if lines else ""


def _playbook_advice(failure):
    """(markdown, files) of tools/automat-playbook.py next to this script; nothing when it cannot be read."""
    try:
        return _tool("automat-playbook").advice(failure)
    except Exception:                   # the context stands without it
        return "", []


# a test's steps run inside I.K.E. from a file written for the run (tests/conftest.py: steps.py), so the traceback
# names that file and the line of code, not the test's file
_STEP = re.compile(r'File "[^"\n]*/steps\.py", line \d+, in \w+\n[ \t]+(\S[^\n]*)')
_TEST_FILE = re.compile(r"\b(tests/[\w/-]+\.py)\b")


_NAME = re.compile(r"[A-Za-z_]\w{5,}")


def step_lines(failure):
    """The lines of code a traceback names in a test's steps, each once."""
    return list(dict.fromkeys(m.group(1).strip() for m in _STEP.finditer(failure)))


def step_places(failure, repo):
    """[(test file, line)] of the steps' lines a traceback names: the line's own text, found once in a test file
    the failure names. 2026-12-04, a simulated Qt update: a test failed in its steps, the AIs were shown the harness that
    runs them and not the steps around the line that failed."""
    out = []
    files = []
    for path in _TEST_FILE.findall(failure):
        if path not in files and (repo / path).is_file():
            files.append(path)
    for code in step_lines(failure):
        for path in files:
            lines = [n for n, text in enumerate((repo / path).read_text("utf-8", errors="replace").splitlines(), 1)
                     if text.strip() == code]
            if len(lines) == 1 and (path, lines[0]) not in out:
                out.append((path, lines[0]))
                break
    return out


# a fix that was refused (tools/autofix-plan.py plan_refused): its failure names no line, only the fix itself, as
# the diff of its commits
_DIFF_FILE = re.compile(r"^\+\+\+ b/(\S+)$")
DIFF_PLACES = 3             # places of one file the diff gives, at least an excerpt apart


def diff_places(failure, repo):
    """[(file, line)] of I.K.E.'s code the diff in a failure changed: each added line of the diff that is once in
    the file as it is now (the diff's own numbers are of its commit, not of the branch today), a few of a file
    and apart. 2026-12-05, a simulated Qt update: eleven rounds on a refused fix, the AIs shown no file at all, and 82
    answers discarded as "ike/window.py is not one of the files shown"."""
    out, path, lines = [], None, {}
    for row in failure.splitlines():
        m = _DIFF_FILE.match(row)
        if m:
            path = m.group(1)
            p = repo / path
            if ".." in Path(path).parts or not path.startswith(ROOTS) or path.startswith("tests/") \
                    or never_changed(path) or not p.is_file() or p.is_symlink():
                path = None
            elif path not in lines:
                lines[path] = [t.strip() for t in p.read_text("utf-8", errors="replace").splitlines()]
        elif path and row.startswith("+") and len(row[1:].strip()) > 8 and lines[path].count(row[1:].strip()) == 1:
            line = lines[path].index(row[1:].strip()) + 1
            near = [n for f, n in out if f == path]
            if len(near) < DIFF_PLACES and all(abs(line - n) > 2 * AROUND for n in near):
                out.append((path, line))
    return out


WATCH_TITLE = "AUTOMAT: where the error happened"


def watched(failure, repo):
    """[(file, line)] of AUTOMAT's watch in a failing test's report (tests/conftest.py, 2026-12-01): the exceptions
    raised in I.K.E.'s own code during the test, caught or not, those not marked "normal" (they also come while
    tests pass). They come first: an error a try/except hid, or one before a crash, is named there and nowhere else."""
    out = []
    for block in failure.split(WATCH_TITLE)[1:]:
        started = False
        for text in block.splitlines()[:60]:
            line = text.strip()
            if line.startswith("File "):
                started = True
                if not line.endswith("(normal)"):
                    out += [p for p in places(line, repo) if p not in out]
            elif started and line and not line.startswith("("):
                break                    # the end of the list
    return out


_NORMAL_LINE = re.compile(r'^\s*File "[^"]*", line \d+, in .*\(normal\)\s*$', re.M)

JOB = "# The lines to repair"       # the first line of a job (tools/autofix-reserve.py reads it; a test keeps both)
JOB_AROUND = 6              # lines before and after a line of the job
JOB_LINES = 24              # lines of the job at most
JOB_TRIED = 3               # the newest failed answers the job recalls
JOB_WORDS = 300             # characters of one line of outside words (an error, a release note, an answer)
_RAISED = re.compile(r'^\s*(File "[^"\n]+", line \d+), in [^:\n]+: (.+?)\s*$', re.M)
_FRAME = re.compile(r"((?:ike|vendor/adblock)/[\w./-]+\.py:\d+): in ")      # a frame of pytest's short traceback
_ERROR = re.compile(r"E\s+(\w[\w.]*: .+?)\s*$")                               # and the error under its frames
RENAMED = "Renamed, as far as a program can tell"       # tools/upstream-diff.py's line of "old -> new" pairs


def _section(failure, title):
    """The lines of one "## title" section of the failure, without its marks (none when it is not there)."""
    m = re.search(r"\n## %s[^\n]*\n(.*?)(?=\n## |\Z)" % re.escape(title), failure, re.S)
    return [x.strip() for x in m.group(1).splitlines() if x.strip() and not x.startswith("```")] if m else []


def _collected(failure):
    """(place, error) of the errors in pytest's own short traceback, each with the nearest line of I.K.E.'s code
    above it: a module that cannot be imported fails before any test runs, where AUTOMAT's watch sees nothing
    (2026-12-07, a run on the 1.2.0 code: `from urllib.parse import parse_qsl`, renamed upstream; three
    tests could not even be collected, no line was named and the AIs got the logs and whole files)."""
    frame = ""
    for line in failure.splitlines():
        m, e = _FRAME.match(line), _ERROR.match(line)
        if m:
            frame = m.group(1)
        elif line.startswith(("____", "====")):         # the next traceback
            frame = ""
        elif e and frame:
            yield frame, e.group(1)
            frame = ""


def _raised(repo, failure, said):
    """([(file, line, error)], names, names that could not be imported): the lines of I.K.E.'s own code where
    AUTOMAT's watch (or pytest, for a module that cannot be imported) saw an error that says a name is missing,
    when what changed upstream speaks of that name."""
    lines, names, imported = [], [], set()
    seen = [m.groups() for m in _RAISED.finditer(_NORMAL_LINE.sub("", failure))] + list(_collected(failure))
    for where, error in seen:
        missing = _MISSING.search(error)
        name = next(g for g in missing.groups() if g) if missing else ""
        place = [p for p in places(where, repo) if not p[0].startswith("tests/")]
        if place and name and re.search(r"\b%s\b" % re.escape(name), said):
            lines.append(place[0] + (error[:JOB_WORDS],))
            names += [name] if name not in names else []
            imported |= {name} if missing.group(3) else set()
    return lines, names, imported


def _used(name):
    """What tells a line that uses a name as code does (an attribute, a call, an import, a quoted name as in
    `hasattr`) from one that only holds the same letters, a word of a comment or a variable of its own
    (2026-12-07: `choice`, removed from `secrets`, named 134 lines of I.K.E.; four of them call it)."""
    n = re.escape(name)
    return re.compile(r"""\.%s\b|\b%s\(|\bimport\b.*\b%s\b|["']%s["']""" % (n, n, n, n))


def job_lines(repo, failure):
    """([(file, line, why)], names): the lines of the job. First where an error says a name is missing and the
    update speaks of that name: two things AUTOMAT knows, and they agree. Then every line of I.K.E. that uses one
    of those names, or a name a program saw renamed upstream, raised or not (2026-12-07, a simulated update of the system's modules: an
    earlier fix had put `hasattr(item, "setDownloadFileName")` around a renamed call, nothing was raised any
    more, and round after round the AIs were never shown that line). The most particular names first."""
    notes = _section(failure, "What changed upstream")
    lines, names, imported = _raised(repo, failure, "\n".join(notes))
    renamed = [n for x in notes if x.startswith(RENAMED) for n in re.findall(r"\b(\w+) -> \w", x)]
    # a name that could not be imported breaks where it is imported, not where the imported name is then called
    uses = {n: [(path, i, "uses `%s`" % n) for path, i, text in name_lines(repo, n)
                if _used(n).search(text) and (n not in imported or "import" in text)]
            for n in dict.fromkeys(names + renamed)}
    for n in sorted(uses, key=lambda n: len(uses[n])):
        lines += uses[n]
    kept = []
    for path, line, why in lines:           # a line already in view of another is not listed twice
        if len(kept) < JOB_LINES and not any(p == path and abs(n - line) <= JOB_AROUND for p, n, _ in kept):
            kept.append((path, line, why))
    return kept, [n for n in uses if uses[n] or n in names]


def job(repo, failure):
    """(text, files) of the precise job, or None when AUTOMAT cannot name it (the owner, 2026-12-07: "le ia devono
    lavorare come robot, avere un lavoro preciso da fare e automat deve isolare l'errore"; a simulated update of the system's modules sent
    90,000 tokens of logs and whole files for one renamed name). The lines to repair, what the update's authors
    wrote about their names, the code at each line, the newest answers that failed: nothing else."""
    lines, names = job_lines(repo, failure)
    if not lines:
        return None
    words = re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, names)))
    text = "%s\n\n%s\n" % (JOB, "\n".join("- `%s`, line %d: %s" % x for x in lines))
    text += ("\nWhat the authors of the update wrote about these names:\n\n```text\n%s\n```\n\nThe code at each "
             "line (line numbers on the left; they are not part of the files):\n\n"
             % "\n".join(x[:JOB_WORDS] for x in _section(failure, "What changed upstream") if words.search(x)))
    for path, line, _why in lines:
        start, end, body = excerpt(repo, path, line, JOB_AROUND)
        text += ("### `%s`, lines %d-%d (the failure points at line %d)\n\n```text\n%s\n```\n\n"
                 % (path, start, end, line, body))
    tried = [x[:JOB_WORDS] for x in _section(failure, "AUTOMAT's memory of this error")
             if x.startswith(("FAILED", "NOT APPLIED"))][:JOB_TRIED]
    if tried:
        text += "## Earlier answers that failed (do not repeat them)\n\n```text\n%s\n```\n" % "\n".join(tried)
    return text, list(dict.fromkeys(path for path, _line, _why in lines))


def build(repo, failure, recent=True):
    first = watched(failure, repo)
    # the places AUTOMAT's watch marked normal (they also come while tests pass) are not the error's, nor are
    # the names their errors say are missing
    failure = _NORMAL_LINE.sub("", failure)
    found = first + [p for p in places(failure, repo) if p not in first]
    # the places where a name is missing (what an update renames or removes) first: a simulated Qt update, 2026-12-04, where
    # a missing file of the test's home filled the 8 excerpts and the budget, and ike/plasma.py, the place of the
    # renamed method, was neither shown nor editable
    missing = set(places("\n".join(x for x in failure.splitlines() if _MISSING.search(x)), repo))
    found = [p for p in found if p in missing] + [p for p in found if p not in missing]
    # the steps of a test around the line that failed in them, right after the places of I.K.E.'s own code
    steps = [p for p in step_places(failure, repo) if p not in found]
    own = [p for p in found if not p[0].startswith("tests/")]
    # and before them the code of I.K.E. the failed line of a step names (2026-12-04, a simulated Qt update: a step read
    # an attribute of the window that was None, and ike/window.py, where it is set, was neither shown nor editable)
    named = [p for p in words_places(repo, set(_NAME.findall("\n".join(step_lines(failure))))) if p not in own]
    found = own + named + steps + [p for p in found if p[0].startswith("tests/")]
    # a failure that names no place at all but carries a diff (a refused fix): the code that fix changed
    found = found or diff_places(failure, repo)
    related = reserved_at_fault(failure, repo) + workflow_at_fault(failure, repo) + ran_tool(failure, repo)
    for path, _line in found:
        if path not in related:
            related.append(path)
    # the files the failure names by their path alone (a test reading a file it compares): shown and editable,
    # right after the places, before the modules the tests import
    for path in files_named(failure, repo):
        if path not in related:
            related.append(path)
    for path in list(related):
        if path.startswith("tests/"):
            text = (repo / path).read_text("utf-8", errors="replace")
            for mod in modules_named(text, repo) + scripts_named(text, repo):
                if mod not in related:
                    related.append(mod)
    # the failure names only tests: the code of I.K.E. their own words point at, with the lines around it
    if found and all(path.startswith("tests/") for path, _line in found):
        words = {w for p in related if p.startswith("tests/")
                 for w in _WORD.findall((repo / p).read_text("utf-8", errors="replace"))}
        for place in words_places(repo, words):
            found.append(place)
            if place[0] not in related:
                related.append(place[0])
    # the other files that use a name the error says is missing: shown below, so editable too
    same_names, same_files = examples(repo, failure, found)
    related += [p for p in same_files if p not in related]
    # the inventory guard names the component manifest: the fix adds the missing entry there
    if "tests/test_inventory_guard.py" in failure and "components.json" not in related \
            and (repo / "components.json").is_file():
        related.insert(0, "components.json")
    # AUTOMAT's playbook (tools/automat-playbook.py, 2026-11-27): what this kind of failure means in I.K.E.; the
    # files where its fix belongs come first among the files involved
    advice, advised = _playbook_advice(failure)
    related = [p for p in advised if (repo / p).is_file() and p not in related] + related
    recent = [p for p in recent_changes(repo) if p not in related] if recent else []
    related = (related + recent)[:MAX_RELATED]
    parts, used = [], 0
    for path, line in found[:MAX_PLACES]:
        start, end, body = excerpt(repo, path, line)
        if used + (end - start + 1) > MAX_LINES:
            break
        used += end - start + 1
        parts.append("### `%s`, lines %d-%d (the failure points at line %d)\n\n```text\n%s\n```\n"
                     % (path, start, end, line, body))
    if not parts:
        text = ("# Code at the failure\n\nThe failure names no line of the repository: "
                "read the logs above to find the cause.\n")
    else:
        text = ("# Code at the failure\n\nPrepared by GitHub from the places the failure names "
                "(line numbers on the left; they are not part of the files).\n\n" + "\n".join(parts))
    text += same_names
    text += kept_fixes(repo, list(dict.fromkeys([path for path, _line in found[:MAX_PLACES]] + related)))
    text += purposes(repo, [path for path, _line in found])
    recent = [p for p in recent if p in related]
    if recent:
        text += ("\nChanged by the latest commits (the cause is often there): %s\n"
                 % ", ".join("`%s`" % p for p in recent))
    if related:
        text += "\nFiles involved: %s\n" % ", ".join("`%s`" % p for p in related)
    if advice:
        text += "\n" + advice
    return text, related


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--failure", help="default: REPO/.autofix/failure.md")
    ap.add_argument("--out-dir", help="default: REPO/.autofix")
    ap.add_argument("--no-recent", action="store_true", help="not the files of the latest commits")
    ap.add_argument("--no-job", action="store_true", help="never the precise job: the code around the failure")
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    failure_file = Path(a.failure) if a.failure else repo / ".autofix" / "failure.md"
    out = Path(a.out_dir) if a.out_dir else repo / ".autofix"
    try:
        failure = failure_file.read_text("utf-8", errors="replace")
    except OSError:
        failure = ""
    text, related = (not a.no_job and job(repo, failure)) or build(repo, failure, recent=not a.no_recent)
    out.mkdir(parents=True, exist_ok=True)
    (out / "context.md").write_text(text, "utf-8")
    (out / "related.txt").write_text("".join(p + "\n" for p in related), "utf-8")
    print("Places found: %d; files involved: %s" % (text.count("### `"), ", ".join(related) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
