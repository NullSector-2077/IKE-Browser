"""The application (ike/app.py): what IkeApp sets up as it is made, and the start of the program (main).

Each test starts I.K.E. through a copy of its start that watches it (BOOT_START, then what that test
watches). IkeApp: the parts made in their order, each with what it is given; the protection told its
diagnosis, user scripts and passwords; the program's icon of every size; the timers at their intervals;
each signal of a part reaching the step that answers it (the new tab page's at the next turn of the
event loop). main(): every step in its order with what it is given (an unknown option said on stderr,
never passed to Qt; the engine's switches, fonts and scheme before Qt; the interface's language and
look; the application made in the protected time zone; the first window or the welcome; the notice of
the engine's protections), and after the end the filter engine closed, the graphics trial kept, the
downloads let go, the site data cleared when asked, or I.K.E. started again with its profile. Starting
as root and handing addresses to a running I.K.E. are in test_engine_switches and test_security.
1.2.0: written before IkeApp.__init__ and main were split into named steps.
"""

import json
import sys

from conftest import APP

sys.path.insert(0, str(APP))
from ike import __version__ as APP_VERSION  # noqa: E402

BOOT_START = r'''
import gc, importlib, json, os, subprocess, sys
APP, ARGS, AFTER_FILE = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
sys.path.insert(0, APP)
sys.path.append(os.path.join(APP, "vendor"))
os.environ.setdefault("IKE_APP_DIR", APP)
os.environ.setdefault("IKE_SYSTEM_DIR", APP)
import ike
ike.early_args(ARGS)
import ike.app
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication
'''

# ---- IkeApp.__init__ ----------------------------------------------------------------------------
SETUP_BOOT = r'''

MADE, CALLED, QUIET, INSIDE, AFTER = [], [], [False], [False], {}
PARTS = [("motion", "AppTouches"), ("storage", "Storage"), ("blocker", "Blocker"), ("shields", "Shields"),
         ("revocation", "Checker"), ("incompat", "Diagnosis"), ("fontcheck", "Checker"),
         ("userscripts", "UserScripts"), ("passwords", "PasswordManager"), ("sync", "Sync"),
         ("breach", "BreachCheck"), ("updater", "Updater"), ("favicons", "Favicons"),
         ("extensions", "StoreInstaller"), ("weather", "Weather"), ("bounce", "BounceGuard"),
         ("battery", "Battery"), ("resources", "Monitor"), ("watcher", "Watcher"),
         ("plasma", "DesktopIntegration")]
STEPS = [("effects", None, "use_config"), ("blocker", "Blocker", "prepare"), ("fontcheck", "Checker", "start"),
         ("battery", "Battery", "start"), ("shields", "Shields", "make_profile"), ("app", "IkeApp", "_apply_dns"),
         ("app", "IkeApp", "_wire_profile"), ("app", "IkeApp", "_guard_extensions")]
SLOTS = ["_open_from_newtab", "_menu_from_newtab", "_edit_mode_from_newtab", "_engine_from_newtab",
         "_app_update_done", "_engine_advisory", "refresh_windows", "_desktop_notify", "_weather_changed",
         "_stop_cyber_for_battery", "_lists_updated", "check_updates", "expire_history", "_periodic_save",
         "sleep_tabs", "advisory_notice", "_download_tick"]
KNOWN = {}


def named(x):
    """What an argument is: the application, its qapp or settings, or the part it keeps under that name."""
    for n, v in list(KNOWN.items()) + list(vars(KNOWN["app"]).items()):
        if v is x:
            return n
    return type(x).__name__


def made(module, cls):
    real = cls.__init__

    def init(self, *a, **k):
        if INSIDE[0]:
            MADE.append(["make", module + "." + cls.__name__] + [named(x) for x in a])
        real(self, *a, **k)
    cls.__init__ = init


def stepped(holder, label, name):
    real = getattr(holder, name)

    def step(*a, **k):
        if INSIDE[0]:
            MADE.append(["call", label])
        return real(*a, **k)
    setattr(holder, name, step)


def slot(name):
    real = getattr(ike.app.IkeApp, name)

    def answer(self, *a, **k):
        CALLED.append([name] + [repr(x) for x in a])
        return None if QUIET[0] else real(self, *a, **k)
    answer.__name__ = name
    setattr(ike.app.IkeApp, name, answer)


for module, name in PARTS:
    made(module, getattr(importlib.import_module("ike." + module), name))
for module, cls, name in STEPS:
    holder = importlib.import_module("ike." + module)
    stepped(getattr(holder, cls) if cls else holder, "%s.%s" % (cls or module, name), name)
_icon = QApplication.setWindowIcon


def window_icon(_qapp, icon):
    if INSIDE[0]:
        MADE.append(["call", "setWindowIcon"])
    return _icon(icon)
QApplication.setWindowIcon = window_icon
for name in SLOTS:
    slot(name)
_single = QTimer.singleShot


def single(ms, *a):
    if INSIDE[0] and getattr(a[-1], "__self__", None) is KNOWN["app"]:       # the application's own
        MADE.append(["later", ms, getattr(a[-1], "__name__", "?")])
    return _single(ms, *a)
QTimer.singleShot = single
_init = ike.app.IkeApp.__init__


def app_init(self, qapp, config):
    KNOWN.update(qapp=qapp, config=config, app=self)
    INSIDE[0] = True
    try:
        _init(self, qapp, config)
    finally:
        INSIDE[0] = False
    AFTER["attributes"] = list(vars(self))
    AFTER["state"] = [repr(getattr(self, n)) for n in ("windows", "downloads", "_dialogs", "_private",
                                                       "_quitting", "_containers", "_dl_state", "_dl_done")]
ike.app.IkeApp.__init__ = app_init
sys.exit(ike.app.main([]))
'''

SETUP_STEPS = r'''
def steps(ike, qapp, out):
    import __main__ as boot
    yield 300
    out["made"] = boot.MADE
    out["after"] = boot.AFTER
    sh = ike.shields
    out["links"] = [sh.diagnosis is ike.diagnosis, sh.user_scripts is ike.userscripts,
                    sh.pw_source == ike.passwords.script_source()]
    out["parents"] = {n: getattr(ike, n).parent() is ike for n in
                      ("touches", "blocker", "shields", "revocation", "diagnosis", "font_check", "userscripts",
                       "passwords", "sync", "breach", "updater", "favicons", "store", "network", "weather",
                       "bounce", "battery", "resources", "watcher", "desktop")}
    out["qapp_parents"] = [ike.revocation.parent() is qapp, ike.sync.parent() is qapp]
    out["storage"] = type(ike.storage).__name__
    out["cookies"] = type(ike.network.cookieJar()).__name__
    out["cookie_jar_parent"] = ike.network.cookieJar().parent() is ike.network
    from ike.app import ICON_SIZES, RES_DIR
    out["icon"] = [[s.width(), s.height()] for s in ike.icon.availableSizes()]
    out["icon_files"] = [[n, n] for n in ICON_SIZES if (RES_DIR / "icons" / ("ike-browser-%d.png" % n)).exists()]
    out["window_icon"] = qapp.windowIcon().cacheKey() == ike.icon.cacheKey()
    out["timers"] = {n: [getattr(ike, n).interval(), getattr(ike, n).isSingleShot(),
                         getattr(ike, n).parent() is ike]
                     for n in ("_fav_timer", "_timer", "_save_timer", "_sleep_timer", "_dl_timer")}
    out["running"] = {n: getattr(ike, n).isActive() for n in ("_timer", "_save_timer", "_sleep_timer")}
    boot.QUIET[0] = True
    got = out["signals"] = []

    def answer(what, emit):
        boot.CALLED.clear()
        emit()
        got.append([what, list(boot.CALLED)])
    answer("open", lambda: sh.open_requested.emit("settings"))
    answer("menu", lambda: sh.menu_requested.emit("tile", 1, 2, 3, True))
    answer("edit", lambda: sh.edit_mode.emit(True))
    answer("engine", lambda: sh.engine_chosen.emit("x"))
    boot.CALLED.clear()
    yield 100
    got.append(["queued", list(boot.CALLED)])
    answer("update", lambda: ike.updater.finished.emit("none", 1))
    answer("advisory", lambda: ike.updater.advisory.emit({"a": 1}))
    ike._fav_timer.stop()
    answer("icon", lambda: ike.favicons.changed.emit())
    got.append(["icon timer", ike._fav_timer.isActive()])
    answer("icon timer out", lambda: ike._fav_timer.timeout.emit())
    ike._fav_timer.stop()
    answer("store", lambda: ike.store.finished.emit(True, "installed"))
    answer("weather", lambda: ike.weather.changed.emit())
    answer("battery", lambda: ike.battery.changed.emit(False))
    answer("lists", lambda: ike.blocker.updated.emit(3, 4))
    for n in ("_timer", "_save_timer", "_sleep_timer", "_dl_timer"):
        answer(n, lambda n=n: getattr(ike, n).timeout.emit())
    boot.QUIET[0] = False
'''

SETUP_PARTS = [
    ["call", "effects.use_config"],
    ["make", "motion.AppTouches", "app"],
    ["make", "storage.Storage"],
    ["make", "blocker.Blocker", "config", "app"],
    ["call", "Blocker.prepare"],
    ["make", "shields.Shields", "config", "blocker", "app"],
    ["make", "revocation.Checker", "app"],
    ["make", "incompat.Diagnosis", "app"],
    ["make", "fontcheck.Checker", "shields", "app"],
    ["call", "Checker.start"],
    ["make", "userscripts.UserScripts", "app"],
    ["make", "passwords.PasswordManager", "app"],
    ["make", "sync.Sync", "app"],
    ["make", "breach.BreachCheck", "app"],
    ["make", "updater.Updater", "config", "app"],
    ["make", "favicons.Favicons", "app"],
    ["make", "extensions.StoreInstaller", "app"],
    ["make", "weather.Weather", "config", "network", "app"],
    ["call", "setWindowIcon"],
    ["call", "IkeApp._apply_dns"],
    ["call", "Shields.make_profile"],
    ["call", "IkeApp._wire_profile"],
    ["make", "bounce.BounceGuard", "app"],
    ["make", "battery.Battery", "app"],
    ["call", "Battery.start"],
    ["later", 8000, "expire_history"],
    ["later", 5000, "advisory_notice"],
    ["make", "resources.Monitor", "app"],
    ["make", "watcher.Watcher", "app"],
    ["make", "plasma.DesktopIntegration", "app"],
    ["call", "IkeApp._guard_extensions"],
]
ATTRIBUTES = ["qapp", "config", "touches", "storage", "blocker", "shields", "revocation", "diagnosis",
              "font_check", "userscripts", "passwords", "sync", "breach", "updater", "_containers", "favicons",
              "_fav_timer", "store", "network", "weather", "icon", "windows", "downloads", "_dialogs",
              "_private", "_quitting"]
LATER = ["profile", "bounce", "battery", "_timer", "_save_timer", "_sleep_timer", "_dl_state", "_dl_done",
         "_dl_timer", "resources", "watcher", "desktop"]


def test_the_application_makes_its_parts_in_order_and_links_them(run_ike, tmp_path):
    out, _after = start(run_ike, tmp_path, SETUP_BOOT, SETUP_STEPS, [])
    assert out["made"] == SETUP_PARTS
    attributes = out["after"]["attributes"]
    # the parts made by them on the way (a profile's own, a part's helpers) come between, in their order
    assert [a for a in attributes if a in ATTRIBUTES + LATER] == ATTRIBUTES + LATER
    assert out["after"]["state"] == ["[]", "[]", "{}", "None", "False", "{}", "('idle', None)", "False"]
    assert out["links"] == [True, True, True]
    # each part is the application's, apart from two that belong to the qapp itself
    assert [n for n, mine in out["parents"].items() if not mine] == ["revocation", "sync"]
    assert out["qapp_parents"] == [True, True]
    assert out["storage"] == "Storage"
    assert out["cookies"] == "NoCookies" and out["cookie_jar_parent"]
    assert out["icon"] == out["icon_files"] and len(out["icon"]) > 3 and out["window_icon"]   # each size there is
    assert out["timers"] == {"_fav_timer": [800, True, True], "_timer": [3600000, False, True],
                             "_save_timer": [60000, False, True], "_sleep_timer": [60000, False, True],
                             "_dl_timer": [400, False, True]}
    assert out["running"] == {"_timer": True, "_save_timer": True, "_sleep_timer": True}
    assert out["signals"] == [
        ["open", []], ["menu", []], ["edit", []], ["engine", []],          # at the next turn, not at once
        ["queued", [["_open_from_newtab", "'settings'"], ["_menu_from_newtab", "'tile'", "1", "2", "3", "True"],
                    ["_edit_mode_from_newtab", "True"], ["_engine_from_newtab", "'x'"]]],
        ["update", [["_app_update_done", "'none'", "1"]]],
        ["advisory", [["_engine_advisory", "{'a': 1}"]]],
        ["icon", []], ["icon timer", True],
        ["icon timer out", [["refresh_windows"]]],
        ["store", [["_desktop_notify", "'installed'"]]],
        ["weather", [["_weather_changed"]]],
        ["battery", [["_stop_cyber_for_battery", "False"]]],
        ["lists", [["_lists_updated", "3", "4"]]],
        ["_timer", [["check_updates"], ["expire_history"]]],
        ["_save_timer", [["_periodic_save"]]],
        ["_sleep_timer", [["sleep_tabs"]]],
        ["_dl_timer", [["_download_tick"]]],
    ]


# ---- main ----------------------------------------------------------------------------------------
MAIN_BOOT = r'''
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

MAIN_STEPS = r'''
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


def start(run_ike, tmp_path, boot, steps, args, **kw):
    """Run I.K.E. through a copy of its start (BOOT_START + boot) with these arguments: the steps' results,
    and what the copy wrote after main() returned (or None)."""
    copy, after = tmp_path / "boot_copy.py", tmp_path / "after.json"
    copy.write_text(BOOT_START + boot)
    out = run_ike(steps, command=[sys.executable, str(copy), str(APP), json.dumps(args), str(after)], **kw)
    return out, json.loads(after.read_text()) if after.exists() else None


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
    out, after = start(run_ike, tmp_path, MAIN_BOOT, MAIN_STEPS, argv,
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
    out, after = start(run_ike, tmp_path, MAIN_BOOT, MAIN_STEPS, argv, prepare=False, env={"IKE_TEST_ASKED": "1"})
    again = [["sitedata.asked"], ["fontallow.child_env", "_Environ"],
             ["Popen", ["ike_boot.py", "--profile", "work"], True, True, True, True, ["env", "start_new_session", "stdin"]]]
    assert after == {"told": expected(argv, [], "balanced", "auto", False, out["qapp"][6], False, True, True, again),
                     "code": 0}
    assert out["qapp"][1] == "I.K.E. [work]" and out["qapp"][5] is False
    assert out["card"] is True and out["gpu_all"] is False
    assert [w[0] for w in out["windows"]] == [True]
    assert out["told"] == []


def test_site_data_is_cleared_at_the_end_only_when_chosen(run_ike, tmp_path):
    out, after = start(run_ike, tmp_path, MAIN_BOOT, MAIN_STEPS, [], settings={"clear_on_exit": False}, env={"IKE_TEST_ASKED": "1"})
    assert after["told"][-3:] == [["Blocker.close"], ["app._gpu_trial_done", "PosixPath"], ["background.let_go"]]
    assert out["windows"] == [[False, [out["windows"][0][1][0]]]]
