"""What the application object (app.IkeApp) sets up as it is made, before any window.

The parts are made in their order, each with what it is given (the parts it needs
are made first); the protection is told its diagnosis, user scripts and passwords;
the program's icon is the one of every size; the timers run at their intervals;
and each signal of a part reaches the step of the application that answers it
(the new tab page's at the next turn of the event loop). 1.2.0: written before
IkeApp.__init__ was split into named steps.
"""

import sys

from conftest import APP

BOOT = r'''
import os, sys
APP = sys.argv[1]
sys.path.insert(0, APP)
sys.path.append(os.path.join(APP, "vendor"))
os.environ.setdefault("IKE_APP_DIR", APP)
os.environ.setdefault("IKE_SYSTEM_DIR", APP)
import importlib
import ike
ike.early_args([])
import ike.app
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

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

STEPS = r'''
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

PARTS = [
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
    boot = tmp_path / "boot_setup.py"
    boot.write_text(BOOT)
    out = run_ike(STEPS, command=[sys.executable, str(boot), str(APP)])
    assert out["made"] == PARTS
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
