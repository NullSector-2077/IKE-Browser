"""AUTOMAT's watch on where an error happens (the owner, 2026-12-01: "AUTOMAT must understand, during GitHub's tests,
the part that causes the error, and hand it to the AIs; if it cannot isolate the moment of the error it is of no
use"). No AI here, nothing of the browser changes.

Loaded by Python itself at start (this directory first on PYTHONPATH, set by tests/conftest.py for the browsers a
test starts, and imported by tests/conftest.py for the tests' own process): while AUTOMAT_RAISED names a file, every
exception raised in I.K.E.'s own code (ike/, under AUTOMAT_RAISED_ROOT) is written there, caught or not, once per
place: its file, line, function and message. An error that a try/except hides, or one in a paint event that Qt only
prints, or one before a crash, still leaves its place. tests/conftest.py adds the places of a failing test to its
report ("AUTOMAT: where the error happened"), which the automatic fix reads (tools/autofix-context.py).

sys.monitoring (Python 3.12 and later): the RAISE event only, so nothing runs while no exception is raised. Never
fails the process it watches: anything wrong here only turns the watch off."""

import json
import os
import sys

_TOOL = 4                   # a free sys.monitoring id (0 debugger, 1 coverage, 2 profiler, 5 optimizer)
_SKIP = (StopIteration, StopAsyncIteration, GeneratorExit, KeyboardInterrupt, SystemExit)
LIMIT = 200                 # places a process writes at most
_state = {"seen": set(), "path": None}


def _line(code, offset):
    for start, end, line in code.co_lines():
        if line is not None and start <= offset < end:
            return line
    return code.co_firstlineno


def target(path):
    """Where the places go from now on (tests/conftest.py: one file a test); None stops writing."""
    _state["path"] = path
    _state["seen"] = set()


def start(root=None):
    mon = getattr(sys, "monitoring", None)
    root = root or os.environ.get("AUTOMAT_RAISED_ROOT") or ""
    if mon is None or not root:
        return False
    prefix = os.path.join(os.path.realpath(root), "ike") + os.sep

    def raised(code, offset, exc):
        try:
            path = _state["path"] or os.environ.get("AUTOMAT_RAISED")
            name = code.co_filename
            if not path or isinstance(exc, _SKIP) or not os.path.realpath(name).startswith(prefix):
                return
            line = _line(code, offset)
            rel = os.path.relpath(os.path.realpath(name), os.path.realpath(root))
            key = (rel, line, type(exc).__name__)
            if key in _state["seen"] or len(_state["seen"]) >= LIMIT:
                return
            _state["seen"].add(key)
            row = {"file": rel, "line": line, "function": code.co_name,
                   "error": ("%s: %s" % (type(exc).__name__, exc))[:240]}
            with open(path, "a", encoding="utf-8") as out:    # at once: a crash right after still leaves it
                out.write(json.dumps(row) + "\n")
        except Exception:
            pass

    try:
        mon.use_tool_id(_TOOL, "automat")
    except ValueError:              # the id is taken (a debugger, say): no watch, nothing else changes
        return False
    mon.register_callback(_TOOL, mon.events.RAISE, raised)
    mon.set_events(_TOOL, mon.events.RAISE)
    return True


def _chain():
    """Another sitecustomize further on the path (a distribution's own) still runs."""
    here = os.path.dirname(os.path.abspath(__file__))
    import importlib.util
    for entry in sys.path:
        if not entry or os.path.abspath(entry) == here:
            continue
        other = os.path.join(entry, "sitecustomize.py")
        if os.path.isfile(other):
            spec = importlib.util.spec_from_file_location("_sitecustomize_next", other)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return


if __name__ == "sitecustomize":
    try:
        if os.environ.get("AUTOMAT_RAISED"):
            start()
    except Exception:
        pass
    try:
        _chain()
    except Exception:
        pass
