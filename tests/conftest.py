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
