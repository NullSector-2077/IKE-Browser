"""The start of the program (app.main): each step in its order, and what it does after the end.

A copy of the start watches every step main() takes, with what it is given: the
command line read (an unknown option said on stderr, never passed to Qt), the
folders made, the site data cleared, the engine's switches, fonts and scheme set
before Qt, the interface's language and look, the application object made in the
protected time zone, the first window (or the welcome at a first start), the
notice of the engine's protections, and after the end the filter engine closed,
the graphics trial kept, the downloads let go, the site data cleared when asked,
or I.K.E. started again with its profile. Starting as root and handing addresses
to a running I.K.E. are in test_engine_switches and test_security. 1.2.0: written
before main was split into named steps.
"""

import json
import sys

from conftest import APP

sys.path.insert(0, str(APP))
from ike import __version__ as APP_VERSION  # noqa: E402

BOOT = r'''
import gc, json, os, subprocess, sys
APP, ARGS, AFTER_FILE = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
sys.path.insert(0, APP)
sys.path.append(os.path.join(APP, "vendor"))
os.environ.setdefault("IKE_APP_DIR", APP)
os.environ.setdefault("IKE_SYSTEM_DIR", APP)
import importlib
import ike
ike.early_args(ARGS)
import ike.app
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
CONFIG = ike.app.Config

TOLD, ENDED, DONE = [], [False], {}
WATCHED = [("ike", "tune_allocator"), ("ike.app", "parse_args"), ("ike.app", "_wait_for_previous"),
           ("ike.app", "ensure_dirs"), ("ike.sitedata", "at_start"), ("ike.app", "refuse_root"),
           ("ike.app", "Config"), ("ike.app", "_chromium_flags"), ("ike.fontallow", "apply"),
           ("ike.shields", "register_scheme"), ("ike.fontallow", "keep_for_interface"),
           ("ike.app", "_to_url"), ("ike.app", "instance_addresses"), ("ike.i18n", "setup"),
           ("ike.i18n", "right_to_left"), ("ike.uistyle", "install"), ("ike.icons", "apply_scheme"),
           ("ike.themes", "apply"), ("ike.icons", "setup"),
           ("ike.app", "_keep_running_after_errors"), ("ike.timezone", "apply"), ("ike.timezone", "restore"),
           ("ike.welcome", "show_first"), ("ike.app", "engine_safety_lines"), ("ike.app", "_quit_on_signals"),
           ("ike.app", "_gpu_trial_done"), ("ike.background", "let_go"), ("ike.sitedata", "asked"),
           ("ike.sitedata", "remove"), ("ike.fontallow", "child_env")]


def said(x):
    """An argument as the record keeps it: the parts of the start by their name, the rest as it is."""
    if isinstance(x, CONFIG):
        return "config"
    if isinstance(x, ike.app.IkeApp):
        return "ike"
    if callable(x):
        return "function"
    if isinstance(x, (str, int, bool, list, type(None))):
        return x
    if isinstance(x, QApplication) and x.layoutDirection() == Qt.LayoutDirection.RightToLeft:
        return "QApplication, from right to left"
    return type(x).__name__


def watched(module, name):
    holder = importlib.import_module(module)
    real = getattr(holder, name)

    def step(*a, **k):
        TOLD.append([module.split(".")[-1] + "." + name] + [said(x) for x in a] + ["%s=%s" % (n, said(v)) for n, v in sorted(k.items())])
        if name == "asked" and os.environ.get("IKE_TEST_ASKED"):
            return True                       # the site data the user asked to clear, without clearing it
        if name in ("remove", "show_first") or (name == "engine_safety_lines" and os.environ.get("IKE_TEST_NOTICE")):
            if name == "show_first":
                a[1]()                        # the welcome done at once: the first window
            if name == "engine_safety_lines":
                return ["first", "second"]
            return None
        return real(*a, **k)
    setattr(holder, name, step)


for module, name in WATCHED:
    watched(module, name)
_start = ike.app.IkeApp.start


def start(self, *a):
    TOLD.append(["IkeApp.start"] + [said(x) for x in a])
    return _start(self, *a)
ike.app.IkeApp.start = start
_init = ike.app.IkeApp.__init__


def made(self, *a):
    TOLD.append(["IkeApp made"] + [said(x) for x in a] + [gc.isenabled()])
    _init(self, *a)
ike.app.IkeApp.__init__ = made
_exec = QApplication.exec


def run(_qapp):
    TOLD.append(["qapp.exec", gc.isenabled(), gc.get_freeze_count() > 0])
    code = _exec()
    ENDED[0] = True
    return code
QApplication.exec = run
_install = QApplication.installTranslator


def install(_qapp, tr):
    TOLD.append(["qapp.installTranslator"])
    return _install(tr)
QApplication.installTranslator = install
_close = importlib.import_module("ike.blocker").Blocker.close


def close(self, *a):
    TOLD.append(["Blocker.close"])
    return _close(self, *a)
importlib.import_module("ike.blocker").Blocker.close = close
_popen = subprocess.Popen


class Popen:
    """After the end, the next I.K.E. is noted, not started."""
    def __new__(cls, cmd, **k):
        if not ENDED[0]:
            return _popen(cmd, **k)
        TOLD.append(["Popen", [os.path.basename(c) for c in cmd[1:2]] + cmd[2:], cmd[0] == sys.executable,
                     k["env"].get("IKE_WAIT_PID") == str(os.getpid()), k.get("start_new_session"),
                     k.get("stdin") == subprocess.DEVNULL, sorted(k)])
subprocess.Popen = Popen
code = ike.app.main(ARGS)
json.dump({"told": TOLD, "code": code}, open(AFTER_FILE, "w"))
sys.exit(code)
'''

STEPS = r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import Qt
    from ike import cardlight
    told = []
    ike._notify = lambda text: told.append(text)
    yield 2000
    out["qapp"] = [qapp.applicationName(), qapp.applicationDisplayName(), qapp.applicationVersion(),
                   qapp.desktopFileName(), qapp.quitOnLastWindowClosed(),
                   qapp.layoutDirection() == Qt.LayoutDirection.RightToLeft, len(qapp._translators),
                   qapp.windowIcon().cacheKey() == ike.icon.cacheKey()]
    out["card"] = cardlight.everything is ike.config["gpu_all"]
    out["gpu_all"] = ike.config["gpu_all"]
    from PyQt6.QtCore import QLibraryInfo, QTranslator
    where = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    out["qt_texts"] = [QTranslator().load(base + {"zh": "zh_CN"}.get(ike.config["language"], ike.config["language"]),
                                          where) for base in ("qtbase_", "qtwebengine_")]
    out["installed"] = [t.parent() is qapp and not t.isEmpty() for t in qapp._translators]
    out["windows"] = [[w.private, [v.url().toString() for v in w.views]] for w in ike.windows]
    out["told"] = told
    from ike.config import PROFILE
    if PROFILE == "work":                                # the second test: quit to start again
        ike._restart = True
        ike.config["clear_on_exit"] = True
'''


def start(run_ike, tmp_path, args, **kw):
    boot, after = tmp_path / "boot_main.py", tmp_path / "after.json"
    boot.write_text(BOOT)
    out = run_ike(STEPS, command=[sys.executable, str(boot), str(APP), json.dumps(args), str(after)], **kw)
    return out, json.loads(after.read_text())


def qapp(rtl):
    return "QApplication, from right to left" if rtl else "QApplication"


def expected(argv, urls, level, language, theme, texts, rtl, private, welcome, end):
    """The steps of a start, in their order, with what each is given."""
    return ([["ike.tune_allocator"], ["app.parse_args", argv], ["app._wait_for_previous"], ["app.ensure_dirs"],
             ["sitedata.at_start"], ["app.refuse_root"], ["app.Config"], ["app._chromium_flags", "config"],
             ["fontallow.apply", level, "PosixPath", "cache_dir=PosixPath"], ["shields.register_scheme"],
             ["fontallow.keep_for_interface"]] + [["app._to_url", u] for u in urls] +
            [["app.instance_addresses"], ["i18n.setup", language], ["i18n.right_to_left"],
             ["uistyle.install", qapp(rtl)], ["icons.apply_scheme", "config", "first=True"]] +
            [["themes.apply", "config"]] * theme + [["icons.setup", "config"]] + [["qapp.installTranslator"]] * texts +
            [["app._keep_running_after_errors"], ["timezone.apply", "config"],
             ["IkeApp made", qapp(rtl), "config", False],     # Python's search for cycles still waits
             ["timezone.restore"]] + [["welcome.show_first", "ike", "function"]] * welcome +
            [["IkeApp.start", urls, private], ["app.engine_safety_lines", "function"],
             ["app._quit_on_signals", "ike"],
             ["qapp.exec", True, True],                         # the start's objects set aside, the search on
             ["Blocker.close"], ["app._gpu_trial_done", "PosixPath"], ["background.let_go"]] + end)


def test_a_start_and_its_end(run_ike, tmp_path):
    """Arabic, a theme, the card for everything, an unknown option and an address in a private window;
    the engine's protections changed; site data asked to go when closed."""
    argv = ["--weird", "--private", "data:text/html,one"]
    out, after = start(run_ike, tmp_path, argv,
                       settings={"language": "ar", "clear_on_exit": True, "shield_level": "strict",
                                 "ui_scheme": "theme:carbon", "gpu_all": True},
                       env={"IKE_TEST_NOASK": "", "IKE_TEST_NOTICE": "1", "IKE_TEST_ASKED": "1"})
    texts = out["qapp"][6]
    assert texts == sum(out["qt_texts"]) and texts > 0                   # Qt's own texts, those there are
    assert after == {"told": expected(argv, ["data:text/html,one"], "strict", "ar", True, texts, True, True,
                                      False, [["sitedata.asked"], ["sitedata.remove"]]), "code": 0}
    assert "I.K.E.: ignored: --weird\n" in out["_stderr"]                  # said, never handed to Qt
    assert out["qapp"] == ["ike-browser", "I.K.E.", APP_VERSION, "ike-browser", True, True, texts, True]
    assert out["installed"] == [True] * texts
    assert out["card"] is True and out["gpu_all"] is True
    assert out["windows"] == [[True, ["data:text/html,one"]]]
    assert out["told"] == ["first · second"]


def test_a_first_start_of_a_profile_started_again(run_ike, tmp_path):
    """A profile of its own, private: the welcome first; then started again, site data kept for the next."""
    argv = ["--profile", "work", "--private"]
    out, after = start(run_ike, tmp_path, argv, prepare=False, env={"IKE_TEST_ASKED": "1"})
    again = [["sitedata.asked"], ["fontallow.child_env", "_Environ"],
             ["Popen", ["ike_boot.py", "--profile", "work"], True, True, True, True, ["env", "start_new_session", "stdin"]]]
    assert after == {"told": expected(argv, [], "balanced", "auto", False, out["qapp"][6], False, True, True, again),
                     "code": 0}
    assert out["qapp"][1] == "I.K.E. [work]" and out["qapp"][5] is False
    assert out["card"] is True and out["gpu_all"] is False
    assert [w[0] for w in out["windows"]] == [True]
    assert out["told"] == []


def test_site_data_is_cleared_at_the_end_only_when_chosen(run_ike, tmp_path):
    out, after = start(run_ike, tmp_path, [], settings={"clear_on_exit": False}, env={"IKE_TEST_ASKED": "1"})
    assert after["told"][-3:] == [["Blocker.close"], ["app._gpu_trial_done", "PosixPath"], ["background.let_go"]]
    assert out["windows"] == [[False, [out["windows"][0][1][0]]]]
