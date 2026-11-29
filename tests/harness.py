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
import sys
import traceback

from PyQt6.QtCore import QTimer

_script = os.environ["IKE_TEST_SCRIPT"]
_outfile = os.environ["IKE_TEST_OUT"]
_out = {}
_scope = {}
exec(compile(open(_script, encoding="utf-8").read(), _script, "exec"), _scope)
_gen = None


def _finish():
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


# A browser that does not finish in time (the test's timeout, IKE_TEST_TIMEOUT): before it is
# stopped, where it is shows in its stderr - the test's step it waits in (when the event loop
# still runs) and the stack of every thread (when it does not), so a hang on GitHub can be
# found from the log alone
def _where():
    frame = getattr(_gen, "gi_frame", None) if _gen is not None else None
    sys.stderr.write("\n[harness] the test has not finished: ")
    if frame is not None:
        sys.stderr.write("its steps wait at %s line %d\n" % (frame.f_code.co_filename, frame.f_lineno))
        traceback.print_stack(frame, file=sys.stderr)
    else:
        sys.stderr.write("its steps have not started or have ended\n")
    sys.stderr.flush()


_limit = float(os.environ.get("IKE_TEST_TIMEOUT") or 0)
if _limit > 20:
    # well before the end: the browser itself starts some seconds after the test's clock (Arch's
    # runners: 10 s and more), and the report must be read before the browser is stopped
    QTimer.singleShot(int(_limit * 0.7 * 1000), _where)
    faulthandler.dump_traceback_later(_limit * 0.8, exit=False, file=sys.stderr)

