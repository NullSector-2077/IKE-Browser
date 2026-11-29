"""Runs inside the real browser (loaded through IKE_TEST_HOOK).

The test script (IKE_TEST_SCRIPT) defines ``steps(ike, qapp, out)``: a
generator that yields the number of milliseconds to wait before it goes on,
so the event loop keeps running between checks. Whatever it puts in ``out``
is written as JSON to IKE_TEST_OUT, then the browser quits. An exception is
reported as out["error"].
"""

import faulthandler
import json
import os
import traceback

from PyQt6.QtCore import QTimer

_script = os.environ["IKE_TEST_SCRIPT"]
_outfile = os.environ["IKE_TEST_OUT"]
_out = {}
_scope = {}
exec(compile(open(_script, encoding="utf-8").read(), _script, "exec"), _scope)
_gen = None


def _finish():
    _note("the steps are over: results written, the windows closing")
    try:
        from ike.app import INTERNAL_ERRORS
        if INTERNAL_ERRORS:
            _out["_internal_errors"] = list(INTERNAL_ERRORS)
    except ImportError:                    # a copy from before 1.0.3
        pass
    with open(_outfile, "w", encoding="utf-8") as f:
        json.dump(_out, f, default=str)
    for w in list(ike.windows):            # noqa: F821  (given by the browser)
        w.close()
    QTimer.singleShot(200, qapp.quit)       # noqa: F821
    _note("results written; quit asked")


def _step():
    try:
        wait = next(_gen)
    except StopIteration:
        _finish()
        return
    except Exception:
        _out["error"] = traceback.format_exc()
        _finish()
        return
    QTimer.singleShot(int(wait or 0), _step)


def _start():
    global _gen
    try:
        _gen = _scope["steps"](ike, qapp, _out)  # noqa: F821
    except Exception:
        _out["error"] = traceback.format_exc()
        _finish()
        return
    _step()


QTimer.singleShot(int(os.environ.get("IKE_TEST_DELAY", "300")), _start)


# A browser that does not finish in time (the test's timeout, IKE_TEST_TIMEOUT): where it is goes to
# a file beside the results (IKE_TEST_OUT + ".where"), every few seconds - the test's step it waits in
# (while the event loop runs), and the stack of every thread (faulthandler, even when it does not);
# conftest shows that file when the browser is stopped, so a hang on GitHub can be found from the log
_trace = None
_started = __import__("time").monotonic()


def _note(text):
    if _trace is not None:
        _trace.write("[harness +%.0fs] %s\n" % (__import__("time").monotonic() - _started, text))
        _trace.flush()


_loads = {}
_asked = [0]
_told = [0]


def _pages():
    """Each tab's page: its address, whether it loads, its renderer and how often it (re)loaded; and a
    trivial question to each, answered in the report when it comes (a page that never answers has a
    renderer that is busy or stuck)."""
    try:
        for wi, w in enumerate(list(ike.windows)):             # noqa: F821
            for vi, v in enumerate(list(w.all_views())):
                key = id(v)
                if key not in _loads:
                    _loads[key] = [0, 0]
                    v.loadStarted.connect(lambda k=key: _loads[k].__setitem__(0, _loads[k][0] + 1))
                    v.loadFinished.connect(lambda _ok, k=key: _loads[k].__setitem__(1, _loads[k][1] + 1))
                page = v.page()
                _note("  tab %d.%d %s loading=%s renderer=%s loads started/finished=%s"
                      % (wi, vi, v.url().toString()[:60], getattr(v, "loading", "?"),
                         page.renderProcessPid(), _loads[key]))
                _asked[0] += 1
                n = _asked[0]
                page.runJavaScript("1 + 1", 0, lambda r, n=n, t=(wi, vi): _note("  answer %d from tab %d.%d: %r" % (n, t[0], t[1], r)))
                _note("  question %d sent to tab %d.%d" % (n, wi, vi))
    except Exception as e:                     # the report never stops the test
        _note("  (pages not read: %r)" % e)


_last = [None]


def _where():
    frame = getattr(_gen, "gi_frame", None) if _gen is not None else None
    line = frame.f_lineno if frame is not None else None
    if frame is not None:
        _note("the steps wait at line %d" % line)
        traceback.print_stack(frame, file=_trace)
    else:
        _note("the steps have not started" if _gen is None else "the steps have ended")
    # the pages only when the steps stay at one line from one report to the next (stuck), or a third of
    # the test's time is gone: a test that goes on is not touched
    if (line is not None and line == _last[0]) or __import__("time").monotonic() - _started > _limit / 3:
        _pages()
    _last[0] = line
    try:                                   # the browser's own errors so far (they end in the results, never read)
        from ike.app import INTERNAL_ERRORS
        for err in INTERNAL_ERRORS[_told[0]:]:
            _note("internal error of the browser:\n" + str(err))
        _told[0] = len(INTERNAL_ERRORS)
    except ImportError:
        pass


_limit = float(os.environ.get("IKE_TEST_TIMEOUT") or 0)
if _limit > 20:
    try:
        _trace = open(_outfile + ".where", "w", encoding="utf-8")
    except OSError:
        _trace = None
    if _trace is not None:
        _note("loaded, %s s left at most" % _limit)
        _tick = QTimer()
        _tick.timeout.connect(_where)
        _tick.start(int(max(5.0, _limit / 12) * 1000))
        faulthandler.dump_traceback_later(max(10.0, _limit / 4), repeat=True, file=_trace)
