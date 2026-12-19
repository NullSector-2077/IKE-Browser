"""Start the real browser without a display and run checks inside it.

Each call of ``run_ike`` starts I.K.E. from this repository with an empty
profile in a temporary folder, ``QT_QPA_PLATFORM=offscreen`` and no network
updates, runs the given ``steps`` script inside it (see tests/harness.py) and
returns what the script recorded.
"""

import hashlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

# Qt WebEngine's widgets must be loaded before any QApplication exists: a test that makes one in
# the test process itself (to read a picture or measure a font) would otherwise stop a later test
# of the same process from importing ike.app ("QtWebEngineWidgets must be imported ... before a
# QCoreApplication instance is created"; it depended on the order the shards gave, 1.1.30)
try:
    import PyQt6.QtWebEngineWidgets  # noqa: F401
except ImportError:                  # the tools' own tests run without Qt
    pass

ROOT = Path(__file__).resolve().parent.parent
# the copy of I.K.E. to start: this repository, or an installed one
# (IKE_TEST_APP=/usr/lib/ike-browser python3 -m pytest)
APP = Path(os.environ.get("IKE_TEST_APP") or ROOT)
HARNESS = Path(__file__).resolve().parent / "harness.py"
# The proof that "Nothing gets worse" catches every kind of weakened fingerprint.js (the owner, 2026-12-07): the real
# engine for a long while, so it runs only in its own workflow (.github/workflows/fingerprint-proof.yml: weekly, and when
# the page scripts or tools/no-regression.py change), which names the file; never in the shards or in any other run of
# the whole suite (a file named on pytest's command line is still collected)
collect_ignore = ["test_no_regression_weakened.py"]

# AUTOMAT's watch on where an error happens (tests/automat_raised/sitecustomize.py, the owner, 2026-12-01): every
# exception raised in I.K.E.'s own code during a test, caught or not, in this process and in the browsers it starts
# (that directory first on their PYTHONPATH); a failing test's report names their places, for the automatic fix
WATCH_DIR = Path(__file__).resolve().parent / "automat_raised"


def _load_watch():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ike_automat_watch", WATCH_DIR / "sitecustomize.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    _WATCH = _load_watch()
    _WATCH_ON = _WATCH.start(str(APP))
except Exception:                     # the tests stand without it
    _WATCH, _WATCH_ON = None, False
if _WATCH_ON:
    os.environ["AUTOMAT_RAISED_ROOT"] = str(APP)
    os.environ["PYTHONPATH"] = os.pathsep.join(p for p in (str(WATCH_DIR), os.environ.get("PYTHONPATH")) if p)
WATCH_TITLE = "AUTOMAT: where the error happened"
WATCH_SHOWN = 15                      # places a report names at most
# a tiny filter list stored in place of EasyList, so nothing is downloaded
TEST_LIST_URL = "https://easylist.to/easylist/easylist.txt"
TEST_LIST = "||ads.example.test^\n/banner-ad.$image\n##.ike-test-ad\n"

# no list, version or update downloads while testing
QUIET_SETTINGS = {
    "lists_version": 4,
    "last_lists_update": 4102444800,
    "last_fast_update": 4102444800,
    "last_darklists_update": 4102444800,
    "chrome_checked": 4102444800,
    "app_updates": "off",
    "auto_update": False,
    "newtab_bg": "",               # the plain new tab page; I.K.E.'s own photo is tested on its own
    "newtab_bg_118": True,
    "app_updates_1113": True,
}


def _engine_available():
    try:
        sys.path.insert(0, str(APP / "vendor"))
        import adblock  # noqa: F401
        return True
    except Exception:
        return False
    finally:
        sys.path.remove(str(APP / "vendor"))


def write_profile(cfg, data_dir, settings=None, keep=False):
    """Quiet settings and the tiny filter list (no downloads while testing)."""
    cfg.mkdir(parents=True, exist_ok=True)
    data = dict(QUIET_SETTINGS)
    if keep and (cfg / "settings.json").exists():
        data = json.loads((cfg / "settings.json").read_text("utf-8"))
    data.update(settings or {})
    (cfg / "settings.json").write_text(json.dumps(data), "utf-8")
    lists = data_dir / "lists"
    lists.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha1(TEST_LIST_URL.encode()).hexdigest()[:16] + ".txt"
    (lists / name).write_text(TEST_LIST, "utf-8")


def screen(folder, width, height):
    """The environment for an offscreen screen of width x height (Qt's own is 800 x 800)."""
    cfg = Path(folder) / ("screen-%dx%d.json" % (width, height))
    cfg.write_text(json.dumps({"screens": [{"name": "ike-test", "x": 0, "y": 0, "width": width,
                                            "height": height, "logicalDpi": 96, "dpr": 1}]}), "utf-8")
    return {"QT_QPA_PLATFORM": "offscreen:configfile=%s" % cfg}


@pytest.fixture
def run_ike(tmp_path):
    def run(script, settings=None, env=None, timeout=90, args=(), keep_profile=False, command=None,
            wait_results=0, prepare=True, internal_errors=False):
        """keep_profile=True: start again with the profile of the previous run.
        internal_errors=True: the test expects errors inside the browser
        (otherwise one such error fails the test, though the browser goes on).
        command: the program to start instead of this copy of I.K.E.;
        wait_results: seconds to wait for the results after the program ended
        (when it hands over to another process)."""
        home = tmp_path / "home"
        if prepare:         # prepare=False: the profile is left as the test made it
            write_profile(home / ".config" / "ike-browser", home / ".local/share" / "ike-browser",
                          settings, keep_profile)
        script_file = tmp_path / "steps.py"
        script_file.write_text(textwrap.dedent(script), "utf-8")
        out_file = tmp_path / "out.json"
        e = {k: v for k, v in os.environ.items()
             if not k.startswith(("XDG_", "IKE_", "LANG", "LC_"))}
        e.update({
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_DATA_HOME": str(home / ".local/share"),
            "XDG_CACHE_HOME": str(home / ".cache"),
            "XDG_RUNTIME_DIR": str(tmp_path / "run"),
            "QT_QPA_PLATFORM": "offscreen",
            "QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox",
            "QTWEBENGINE_DISABLE_SANDBOX": "1",
            # the sandbox is off on purpose here (containers and GitHub's
            # runners refuse its namespaces); I.K.E. drops such switches
            # unless asked (1.1.18). IKE_TEST_SANDBOX=1: everything with the
            # sandbox on, as on a user's computer (the "sandbox" CI job).
            "IKE_ALLOW_UNSAFE_ENGINE": "1",
            "LANG": "C.UTF-8",
            "IKE_NO_SINGLE": "1",
            "IKE_TEST_NOASK": "1",
            "IKE_TEST_HOOK": str(HARNESS),
            "IKE_TEST_SCRIPT": str(script_file),
            "IKE_TEST_OUT": str(out_file),
        })
        (tmp_path / "run").mkdir(mode=0o700, exist_ok=True)
        # no desktop bus unless a test brings its own (see desktop_bus below)
        e["DBUS_SESSION_BUS_ADDRESS"] = ""
        if os.environ.get("IKE_TEST_SANDBOX") == "1":
            for k in ("QTWEBENGINE_CHROMIUM_FLAGS", "QTWEBENGINE_DISABLE_SANDBOX", "IKE_ALLOW_UNSAFE_ENGINE"):
                e.pop(k, None)
        if os.environ.get("IKE_TEST_DESKTOP"):        # a Linux desktop's look (tests/desktops.py)
            import desktops
            try:
                e.update(desktops.prepare(os.environ["IKE_TEST_DESKTOP"], home))
            except desktops.Unavailable as why:
                pytest.skip("desktop %s: %s" % (os.environ["IKE_TEST_DESKTOP"], why))
        e.update(env or {})
        cmd = [sys.executable, str(APP / "ike_boot.py")]
        e.setdefault("PYTHONUTF8", "1")
        e.setdefault("PYTHONFAULTHANDLER", "1")     # a crash of the browser shows where it was, in its stderr
        if command:
            cmd = list(command)
        if out_file.exists():
            out_file.unlink()
        e.setdefault("IKE_TEST_TIMEOUT", str(timeout))      # harness.py: where a hang is, before the end
        try:
            proc = subprocess.run([*cmd, *args],
                                  cwd=str(tmp_path), env=e, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired as late:
            err = late.stderr or ""
            if isinstance(err, bytes):
                err = err.decode("utf-8", "replace")
            where = Path(str(out_file) + ".where")
            seen = where.read_text("utf-8", "replace")[-12000:] if where.exists() else "(no report)"
            raise AssertionError("the browser did not finish in %s s; the end of its stderr:\n%s\n"
                                 "where it was (harness.py):\n%s" % (timeout, err[-4000:], seen)) from None
        if wait_results and not out_file.exists():
            import time
            end = time.time() + wait_results
            while time.time() < end and not out_file.exists():
                time.sleep(0.5)
            time.sleep(1)
        if not out_file.exists():
            raise AssertionError("the browser ended without results (exit %s)\n%s"
                                 % (proc.returncode, proc.stderr[-4000:]))
        out = json.loads(out_file.read_text("utf-8"))
        out["_exit"] = proc.returncode
        out["_stderr"] = proc.stderr
        assert "error" not in out, out["error"]
        if not internal_errors:
            assert not out.get("_internal_errors"), "\n".join(out["_internal_errors"])
        return out
    return run


@pytest.fixture
def slower(request):
    """A speed or memory measure that is reported, never a failure (the owner, 2026-12-07: an update is never
    held back because it is slower or heavier). ``slower(what, value, limit)`` notes ``value`` over ``limit`` as
    the junit property "slower", which tools/test-categories.py lists in the run's summary and the signing
    notice shows; the test goes on with its checks of what I.K.E. does."""
    def note(what, value, limit):
        if value > limit:
            request.node.user_properties.append(("slower", "%s: %.4g, limit %.4g" % (what, value, limit)))
        return value <= limit
    return note


@pytest.fixture
def desktop_bus(tmp_path):
    """A private D-Bus session bus with stand-ins for Plasma's services.

    Yields (address, log): ``log()`` returns the calls the stand-ins received."""
    import shutil
    import time
    if not shutil.which("dbus-daemon"):
        pytest.skip("dbus-daemon not installed")
    pytest.importorskip("jeepney")
    daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"],
                              stdout=subprocess.PIPE, text=True)
    address = daemon.stdout.readline().strip()
    logfile = tmp_path / "standins.log"
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
    standins = subprocess.Popen([sys.executable, str(Path(__file__).parent / "dbus_standins.py"),
                                 str(logfile)], env=env)

    def log():
        if not logfile.exists():
            return []
        return [json.loads(line) for line in logfile.read_text("utf-8").splitlines() if line.strip()]

    for _ in range(100):
        if log():
            break
        time.sleep(0.05)
    try:
        yield address, log, logfile
    finally:
        standins.kill()
        daemon.kill()
        standins.wait()
        daemon.wait()


needs_engine = pytest.mark.skipif(not _engine_available(),
                                  reason="I.K.E. AdBlock engine not built (see docs/BUILDING.md)")


# places that also come when tests pass are I.K.E.'s normal life (a missing file it expects, an optional module), not
# the error: a failing test's report names the others first. They are learnt from this run's passing tests, and from
# a file of an earlier run (AUTOMAT_RAISED_NORMAL: the same tests passing, tools/automat-fix.py), and written for a
# later one (AUTOMAT_RAISED_NORMAL_OUT)
_NORMAL = set()
_FAILED = []
# errors of the code itself before those of its surroundings (a file, a key, an optional module)
_SURROUNDINGS = ("OSError", "FileNotFoundError", "PermissionError", "ConnectionError", "TimeoutError", "KeyError",
                 "ModuleNotFoundError", "BlockingIOError", "BrokenPipeError", "ConnectionRefusedError",
                 "FileExistsError", "IsADirectoryError", "NotADirectoryError", "InterruptedError")


def _rows(path):
    out = []
    try:
        lines = Path(path).read_text("utf-8", "replace").splitlines()
    except OSError:
        return out
    for text in lines:
        try:
            row = json.loads(text)
            out.append((str(row["file"]), int(row["line"]), str(row.get("function", "?"))[:60],
                        str(row.get("error", ""))[:200]))
        except (ValueError, KeyError, TypeError):
            continue
    return out


def _usual(row):
    """What tells a normal exception from the others: its file, function and kind. Not its line: the code that is
    compared (main's, a branch before its fault) is not the code that fails, and a few lines more above it made
    every normal exception look new (a simulated Qt update, 2026-12-04: they filled what the AIs were shown)."""
    return row[0], row[2], row[3].split(":", 1)[0]


def _read_normal():
    try:
        for text in Path(os.environ.get("AUTOMAT_RAISED_NORMAL") or "").read_text("utf-8").splitlines():
            key = tuple(text.split("\t"))
            if len(key) == 3:
                _NORMAL.add(key)
    except OSError:
        pass


_read_normal()


def watch_report(rows, normal=(), limit=WATCH_SHOWN):
    """The places of the exceptions raised in I.K.E.'s code during a failing test, as a traceback names them: those
    that never came while tests passed first, the code's own errors before its surroundings', then in order."""
    seen, picked = set(), []
    for n, row in enumerate(rows):
        if row[:2] in seen:
            continue
        seen.add(row[:2])
        picked.append((_usual(row) in normal, _usual(row)[2] in _SURROUNDINGS, n, row))
    if not picked:
        return ""
    picked.sort(key=lambda x: x[:3])
    text = ["Exceptions raised in I.K.E.'s own code during this test, caught or not (those that also come while "
            "tests pass are marked \"normal\" and come last):"]
    for usual, _env, _n, (file, line, function, error) in picked[:limit]:
        text.append('  File "%s", line %d, in %s: %s%s' % (file, line, function, error, "  (normal)" if usual else ""))
    if len(picked) > limit:
        text.append("  (%d more)" % (len(picked) - limit))
    return "\n".join(text) + "\n"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    """Each test's own file of places (AUTOMAT's watch): the browsers it starts write there too."""
    if not _WATCH_ON:
        yield
        return
    import hashlib as _h
    import tempfile
    folder = Path(tempfile.gettempdir()) / ("ike-automat-watch-%d" % os.getpid())
    folder.mkdir(exist_ok=True)
    path = folder / (_h.sha256(item.nodeid.encode("utf-8")).hexdigest()[:16] + ".jsonl")
    path.unlink(missing_ok=True)
    item._automat_watch = path
    os.environ["AUTOMAT_RAISED"] = str(path)
    _WATCH.target(str(path))
    try:
        yield
    finally:
        os.environ.pop("AUTOMAT_RAISED", None)
        _WATCH.target(None)
        path.unlink(missing_ok=True)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    path = getattr(item, "_automat_watch", None)
    if path is None:
        return
    if report.failed:
        rows = _rows(path)
        if rows:
            _FAILED.append((report, rows))
    elif report.passed and report.when == "call":
        _NORMAL.update(_usual(r) for r in _rows(path))


def pytest_sessionfinish(session, exitstatus):
    """The failing tests' places, now that every passing test of the run has said what is normal (the reports are
    printed after this)."""
    for report, rows in _FAILED:
        text = watch_report(rows, _NORMAL)
        if text:
            report.sections.append((WATCH_TITLE, text))
    out = os.environ.get("AUTOMAT_RAISED_NORMAL_OUT")
    if out and _WATCH_ON:
        try:
            Path(out).write_text("".join("\t".join(k) + "\n" for k in sorted(_NORMAL)), "utf-8")
        except OSError:
            pass
