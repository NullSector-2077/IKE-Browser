"""Every entry of the window's menus, shortcuts and toolbar, and what each one asks for
(BrowserWindow._build_menus and _build_toolbar_buttons).

The menu bar, the ☰ menu and the toolbar's buttons share these actions. Each one is
triggered in a window whose every target is a stand-in that records what it was asked,
so the test reads what each entry does (the window's own steps, the program's, an
extension switched), its keys, whether it can be ticked and which menu it carries.
1.2.0: written before the methods were split into named steps.
"""

import sys

from conftest import APP

sys.path.insert(0, str(APP))
from ike import ikeextensions  # noqa: E402

HELPERS = r'''
import enum

from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu, QMessageBox

CALLS = []


def plain(x, win):
    if x is win:
        return "window"
    if x in getattr(win, "views", []):
        return "tab %d" % win.views.index(x)
    if isinstance(x, (enum.Enum, )):
        return x.name
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    return type(x).__name__


def recorder(name, holder=None):
    def rec(*a, **k):
        args = a[1:] if holder is None else a
        CALLS.append([name] + [plain(x, WIN[0]) for x in args] + ["%s=%s" % kv for kv in sorted(k.items())])
    return rec


WIN = [None]


def entry(a):
    menu = a.menu()
    return {"text": a.text(), "keys": [s.toString() for s in a.shortcuts()], "tip": a.toolTip(),
            "status": a.statusTip(), "checkable": a.isCheckable(), "checked": a.isChecked(), "enabled": a.isEnabled(),
            "data": a.data() if isinstance(a.data(), (str, int, type(None))) else repr(a.data()),
            "icon": not a.icon().isNull(), "menu": menu.title() if menu is not None else None}


def look(m):
    return [m.title(), not m.icon().isNull(), m.menuAction().toolTip(), m.menuAction().statusTip(),
            m.toolTipsVisible(), [a.text() for a in m.actions()]]


def patch(holder, names, prefix=""):
    """Put recorders in place of `names` on a class (or the program); returns what puts them back."""
    saved = {n: holder.__dict__.get(n) if isinstance(holder, type) else None for n in names}
    for n in names:
        setattr(holder, n, recorder(prefix + n, None if isinstance(holder, type) else holder))

    def undo():
        for n, f in saved.items():
            if f is None:
                delattr(holder, n)
            else:
                setattr(holder, n, f)
    return undo


'''

MENUS = HELPERS + r'''
WINDOW = ["open_window", "save_pdf", "print_page", "screenshot", "check_for_updates", "show_about", "zoom",
          "open_file", "_web", "close_tab", "close", "_toggle_vertical", "_toggle_menubar", "_toggle_titlebar",
          "_toggle_bookbar", "_set_dark", "toggle_fullscreen", "view_source", "open_devtools", "reopen_tab",
          "toggle_bookmark", "repair_site", "_set_global_level", "open_settings", "open_command_bar",
          "toggle_mute", "show_shortcuts", "_focus_url", "_cycle", "_escape", "_goto_tab",
          "_fill_dark_menu", "_fill_closed", "_fill_send_menu"]
OWN = ["act_new_tab", "act_new_window", "act_new_private", "act_pdf", "act_print", "act_shot", "act_quit",
       "act_settings", "act_check_updates", "act_about", "act_zoom_in", "act_zoom_out", "act_zoom_reset",
       "act_open_file", "act_save_page", "act_close_tab", "act_close_window", "act_undo", "act_redo", "act_cut",
       "act_copy", "act_paste", "act_select_all", "act_find", "act_vertical", "act_menubar", "act_titlebar",
       "act_bookbar", "act_dark_all", "act_dark_site", "act_fullscreen", "act_source", "act_devtools",
       "act_reopen", "act_history", "act_clear", "act_clear_recent", "act_bookmark", "act_bookmarks",
       "act_repair", "act_update_lists", "act_protection_settings", "act_manage_ext", "act_command_bar",
       "act_mute", "act_engines", "act_shortcuts", "act_about_qt", "act_escape"]
PROGRAM = ["quit", "show_history", "show_clear_data", "show_clear_history", "show_bookmarks", "update_now"]


def steps(ike, qapp, out):
    from ike import ikeextensions
    from ike.window import BrowserWindow
    yield 600
    undo = [patch(BrowserWindow, WINDOW), patch(ike, PROGRAM, "program."),
            patch(type(ike.windows[0].findbar), ["open_bar"], "findbar.")]
    win = ike.new_window()
    WIN[0] = win
    yield 800
    win.add_tab = recorder("add_tab", win)
    win.current_host = lambda: "site.example"
    undo += [patch(ike, ["new_window", "set_site_dark"], "program.")]
    set_on = ikeextensions.set_on
    ikeextensions.set_on = recorder("extensions.set_on", ikeextensions)
    about_qt = QMessageBox.aboutQt
    QMessageBox.aboutQt = recorder("QMessageBox.aboutQt", QMessageBox)
    named = {k: getattr(win, k) for k in OWN}
    for i, a in enumerate(win.shot_actions):
        named["shot_actions[%d]" % i] = a
    for a in win.level_group.actions():
        named["level " + a.data()] = a
    for k, a in win.ext_actions.items():
        named["extension " + k] = a
    for a in win.actions():
        if a.text() in ("focus-url", "next-tab", "prev-tab", "hard-reload") or a.text().startswith("tab-"):
            named["shortcut " + a.text()] = a
    out["entries"] = {k: entry(a) for k, a in named.items()}
    out["asks"] = {}
    win.act_escape.setEnabled(True)              # claimed only while a page is full screen
    for k, a in named.items():
        CALLS.clear()
        for _ in range(2 if a.isCheckable() else 1):     # ticked, then (but for a level) unticked
            a.trigger()
        out["asks"][k] = list(CALLS)
    out["menus"] = {k: look(getattr(win, k)) for k in ("m_shot", "m_dark", "m_closed", "m_print", "m_tb_shot",
                                                       "m_send")}
    out["filled"] = []
    for k in ("m_dark", "m_closed", "m_send"):
        CALLS.clear()
        getattr(win, k).aboutToShow.emit()
        out["filled"].append(list(CALLS))
    out["carried"] = [win.act_shot.menu() is win.m_shot, win.act_tb_print.menu() is win.m_print,
                      win.act_tb_shot.menu() is win.m_tb_shot, win.act_tb_send.menu() is win.m_send,
                      win.m_level is win.burger_menus["privacy"], win.m_extensions is win.burger_menus["extensions"],
                      win.m_help_burger is win.burger_menus["help"], win.menu_btn.menu() is not None,
                      sorted(win.menubar_menus), sorted(win.burger_menus), sorted(win.menu_skip),
                      win.level_group.isExclusive(), [a.data() for a in win.level_group.actions()]]
    ikeextensions.set_on = set_on
    QMessageBox.aboutQt = about_qt
    del win.add_tab, win.current_host
    for u in undo:
        u()
    private = ike.new_window(private=True)
    yield 600
    out["private"] = [sorted(private.menu_skip), sorted(private.menubar_menus) == sorted(win.menubar_menus)]
'''

# each entry: its keys, whether it can be ticked, and what triggering it asks for
ENTRIES = {
    "act_new_tab": (["Ctrl+T"], False, [["add_tab"]]),
    "act_new_window": (["Ctrl+N"], False, [["open_window", False]]),
    "act_new_private": (["Ctrl+Shift+N"], False, [["program.new_window", "private=True"]]),
    "act_pdf": ([], False, [["save_pdf", False]]),
    "act_print": (["Ctrl+P"], False, [["print_page", False]]),
    "act_shot": ([], False, [["screenshot"]]),
    "act_quit": (["Ctrl+Q"], False, [["program.quit", False]]),
    "act_settings": (["Ctrl+,"], False, [["open_settings"]]),
    "act_check_updates": ([], False, [["check_for_updates", False]]),
    "act_about": ([], False, [["show_about", False]]),
    "act_zoom_in": (["Ctrl++", "Ctrl+="], False, [["zoom", 1]]),
    "act_zoom_out": (["Ctrl+-"], False, [["zoom", -1]]),
    "act_zoom_reset": (["Ctrl+0"], False, [["zoom", 0]]),
    "act_open_file": (["Ctrl+O"], False, [["open_file", False]]),
    "act_save_page": (["Ctrl+S"], False, [["_web", "SavePage"]]),
    "act_close_tab": (["Ctrl+W"], False, [["close_tab", "tab 0"]]),
    "act_close_window": (["Ctrl+Shift+W"], False, [["close", False]]),
    "act_undo": ([], False, [["_web", "Undo"]]),
    "act_redo": ([], False, [["_web", "Redo"]]),
    "act_cut": ([], False, [["_web", "Cut"]]),
    "act_copy": ([], False, [["_web", "Copy"]]),
    "act_paste": ([], False, [["_web", "Paste"]]),
    "act_select_all": ([], False, [["_web", "SelectAll"]]),
    "act_find": (["Ctrl+F"], False, [["findbar.open_bar", False]]),
    "act_vertical": (["Ctrl+Shift+E"], True, [["_toggle_vertical", True], ["_toggle_vertical", False]]),
    "act_menubar": (["Ctrl+M"], True, [["_toggle_menubar", True], ["_toggle_menubar", False]]),
    "act_titlebar": ([], True, [["_toggle_titlebar", False], ["_toggle_titlebar", True]]),
    "act_bookbar": (["Ctrl+Shift+B"], False, [["_toggle_bookbar", False]]),
    "act_dark_all": ([], True, [["_set_dark", "on"], ["_set_dark", "off"]]),
    "act_dark_site": ([], True, [["program.set_site_dark", "site.example", True],
                                  ["program.set_site_dark", "site.example", False]]),
    "act_fullscreen": (["F11"], False, [["toggle_fullscreen", False]]),
    "act_source": (["Ctrl+U"], False, [["view_source", False]]),
    "act_devtools": (["F12", "Ctrl+Shift+I"], False, [["open_devtools"]]),
    "act_reopen": (["Ctrl+Shift+T"], False, [["reopen_tab"]]),
    "act_history": (["Ctrl+H"], False, [["program.show_history", False]]),
    "act_clear": (["Ctrl+Shift+Del"], False, [["program.show_clear_data", False]]),
    "act_clear_recent": ([], False, [["program.show_clear_history", False]]),
    "act_bookmark": (["Ctrl+D"], False, [["toggle_bookmark", False]]),
    "act_bookmarks": (["Ctrl+Shift+O"], False, [["program.show_bookmarks", False]]),
    "act_repair": ([], False, [["repair_site", False]]),
    "act_update_lists": ([], False, [["program.update_now", False]]),
    "act_protection_settings": ([], False, [["open_settings", "protection"]]),
    "act_manage_ext": (["Ctrl+Shift+A"], False, [["open_settings", "extensions"]]),
    "act_command_bar": (["F2"], False, [["open_command_bar", False]]),
    "act_mute": (["Ctrl+Shift+M"], False, [["toggle_mute", False]]),
    "act_engines": ([], False, [["open_settings", "search"]]),
    "act_shortcuts": (["F1"], False, [["show_shortcuts", False]]),
    "act_about_qt": ([], False, [["QMessageBox.aboutQt", "window"]]),
    "act_escape": (["Esc"], False, [["_escape", False]]),
    "shot_actions[0]": (["Ctrl+Shift+S"], False, [["screenshot", "visible"]]),
    "shot_actions[1]": ([], False, [["screenshot", "page"]]),
    "shot_actions[2]": ([], False, [["screenshot", "area"]]),
    "shortcut focus-url": (["Ctrl+L", "Alt+D", "F6"], False, [["_focus_url", False]]),
    "shortcut next-tab": (["Ctrl+Tab", "Ctrl+PgDown"], False, [["_cycle", 1]]),
    "shortcut prev-tab": (["Ctrl+Shift+Tab", "Ctrl+PgUp"], False, [["_cycle", -1]]),
    "shortcut hard-reload": (["Ctrl+Shift+R", "Ctrl+F5"], False, [["_web", "ReloadAndBypassCache"]]),
}
ENTRIES.update({"shortcut tab-%d" % n: (["Alt+%d" % n], False, [["_goto_tab", n]]) for n in range(1, 10)})
SHOT = {"shot_actions[0]": "visible", "shot_actions[1]": "page", "shot_actions[2]": "area"}
LEVELS = ["off", "compatibility", "balanced", "strict", "maximum"]


def test_every_entry_of_the_windows_menus_and_what_it_asks_for(run_ike):
    out = run_ike(MENUS)
    entries, asks = out["entries"], out["asks"]
    for name, (keys, tick, call) in ENTRIES.items():
        e = entries.pop(name)
        assert [e["keys"], e["checkable"], asks[name]] == [keys, tick, call], name
        assert e["enabled"] == (name != "act_escape"), name
        assert e["icon"] != (name.startswith("shortcut") or name == "act_escape"), name   # keys alone: no icon
        if e["status"]:                          # its tip, and the key that does it too
            assert e["tip"] == e["status"] or e["tip"] == "%s (%s)" % (e["status"], e["keys"][0]), name
        else:
            assert e["tip"] == e["text"], name
        assert e["data"] == SHOT.get(name), name
    for lv in LEVELS:
        e = entries.pop("level " + lv)
        assert [e["checkable"], e["data"], e["icon"], bool(e["tip"]), e["tip"] == e["status"]] == \
            [True, lv, True, True, True]
        assert asks["level " + lv] == [["_set_global_level", lv]] * 2       # a level stays chosen
    for ext in ikeextensions.EXTENSIONS:
        e = entries.pop("extension " + ext.id)
        assert [e["checkable"], e["data"], e["icon"], e["tip"] == e["status"] != ""] == [True, ext.id, True, True]
        assert asks["extension " + ext.id] == [["extensions.set_on", "IkeApp", ext.id, on]
                                               for on in (not e["checked"], e["checked"])]
    assert entries == {}
    assert out["menus"] == {
        "m_shot": ["Screenshot…", True, "Save an image of the visible page", "Save an image of the visible page", True,
                   ["Visible part", "Whole page", "Selected area"]],
        "m_dark": ["Dark mode for pages", True, "Dark mode: everywhere or only on this site",
                   "Dark mode: everywhere or only on this site", True, ["On everywhere", "On for this site"]],
        "m_closed": ["Recently closed tabs", True, "The last tabs you closed: choose one to open it again",
                     "The last tabs you closed: choose one to open it again", True, []],
        "m_print": ["Print or save as PDF", True, "Print the page, or save it as a PDF document",
                    "Print the page, or save it as a PDF document", True, ["Print…", "Save as PDF…"]],
        "m_tb_shot": ["Screenshot", True, "Screenshot", "", True, ["Visible part", "Whole page", "Selected area"]],
        "m_send": ["Send to device", True, "Send this page to a phone or a computer paired with KDE Connect",
                   "Send this page to a phone or a computer paired with KDE Connect", True, []]}
    assert out["filled"] == [[["_fill_dark_menu"]], [["_fill_closed"]], [["_fill_send_menu"]]]
    *carried, bar, burger, skip, exclusive, levels = out["carried"]
    assert carried == [True] * 8
    assert bar == ["bookmarks", "edit", "extensions", "file", "help", "history", "page", "privacy", "tabs", "tools",
                   "view"]
    assert burger == ["backup", "edit", "extensions", "file", "help", "library", "look", "media", "page", "privacy",
                      "tabs", "tools"]
    assert skip == [] and exclusive is True and levels == LEVELS
    assert out["private"] == [["m_containers"], True]


TOOLBAR = HELPERS + r'''
from PyQt6.QtCore import QPoint, QSize
from PyQt6.QtWidgets import QWidgetAction

WINDOW = ["_web", "reload_or_stop", "go_home", "navigate", "toggle_bookmark", "show_translate_panel",
          "show_site_info", "_fill_engine_menu", "show_shield_menu", "fit_shield_menu", "sync_interference",
          "install_store_extension", "show_reader_menu", "float_video", "toggle_split", "show_dark_panel",
          "show_clean_panel", "show_downloads_panel", "show_zoom_panel", "_toolbar_menu"]
BUTTONS = ["act_back", "act_fwd", "act_reload", "act_home", "act_tb_bookmark", "act_tb_translate",
           "act_tb_reader", "act_tb_shot", "act_tb_pip", "act_tb_split", "act_dark", "act_tb_private",
           "act_tb_clean", "act_downloads", "act_tb_zoom", "act_tb_bookmarks", "act_tb_print", "act_tb_send",
           "act_tb_resources"]


def label(tb, a):
    if a.isSeparator():
        return "|"
    if isinstance(a, QWidgetAction):
        return type(tb.widgetForAction(a)).__name__ + ("" if a.isVisible() else " (hidden)")
    return a.text()


def button(b):
    return [type(b.parent()).__name__, b.autoRaise(), b.iconSize().width(), b.focusPolicy().name,
            b.popupMode().name, b.toolButtonStyle().name, b.text(), b.toolTip(), b.accessibleName(),
            b.property("ike_no_arrow"), b.menu() is not None]


def asked(do):
    CALLS.clear()
    do()
    return list(CALLS)


def private_parts(win):
    return [win.nav.private, win.bookbar.private, getattr(win.urlbar, "private", None), win.chrome_edge.private,
            win.vtabs_edge.private, hasattr(win, "_private_tint"),
            win.nav.widgetForAction(win.act_tb_private).objectName(), win.act_tb_private.property("ike_pink")]


def steps(ike, qapp, out):
    from ike import toolpress
    from ike.shieldpanel import ShieldPanel
    from ike.siteinfo import SiteInfoPanel
    from ike.window import BrowserWindow
    from ike.windowparts import BookmarksBar
    yield 600
    undo = [patch(BrowserWindow, WINDOW), patch(SiteInfoPanel, ["refresh"], "site_info."),
            patch(ShieldPanel, ["refresh"], "shield_panel."), patch(BookmarksBar, ["refresh_arrows"], "bookbar."),
            patch(ike, ["show_bookmarks", "show_resources"], "program.")]
    win = ike.new_window()
    WIN[0] = win
    yield 800
    undo.append(patch(ike, ["new_window"], "program."))
    win.shield_panel.kinds.grow = recorder("shield_panel.kinds.grow", win)
    tb = win.nav
    out["bar"] = [tb.objectName(), tb.isMovable(), tb.iconSize().width(), tb.contextMenuPolicy().name,
                  win.toolBarArea(tb).name, [label(tb, a) for a in tb.actions()]]
    out["entries"] = {k: entry(getattr(win, k)) for k in BUTTONS}
    out["moves"] = {k: getattr(win, k).property(toolpress.KIND) for k in BUTTONS}
    out["asks"] = {}
    for k in BUTTONS:
        a = getattr(win, k)
        a.setEnabled(True)                      # Back and Forward wait for a page before
        out["asks"][k] = asked(lambda: [a.trigger() for _ in range(2 if a.isCheckable() else 1)])
    win.urlbar.setText("example.org")
    out["parts_ask"] = {
        "typed": asked(win.urlbar.returnPressed.emit),
        "lock": asked(win.urlbar.lock.trigger),
        "site info": asked(win.site_info_menu.aboutToShow.emit),
        "engines": asked(win.engine_menu.aboutToShow.emit),
        "shield": asked(win.shield_btn.click),
        "shield menu": asked(win.shield_menu.aboutToShow.emit),
        "store": asked(lambda: win.store_btn.clicked.emit(False)),     # shown on the Web Store only
        "interference": asked(win.shield_btn.interference.confirm_ended.emit),
        "diagnosis": asked(lambda: ike.diagnosis.changed.emit(win.current_view())),
        "toolbar menu": asked(lambda: tb.customContextMenuRequested.emit(QPoint(3, 3))),
        "icon size": asked(lambda: tb.iconSizeChanged.emit(QSize(24, 24)))}
    out["buttons"] = {"engine": button(win.engine_btn), "shield": button(win.shield_btn),
                      "store": button(win.store_btn), "menu": button(win.menu_btn), "more": button(win.more_btn)}
    sc = win.shield_scroll
    out["shield"] = [win.engine_btn.menu() is win.engine_menu, win.more_btn.menu() is win.more_menu,
                     [a.defaultWidget() is win.site_info for a in win.site_info_menu.actions()],
                     sc.objectName(), sc.frameShape().name, sc.horizontalScrollBarPolicy().name, sc.widgetResizable(),
                     sc.widget() is win.shield_panel, sc.viewport().autoFillBackground(),
                     win.shield_panel.autoFillBackground(), win.shield_wa.defaultWidget() is sc,
                     win.shield_menu.actions() == [win.shield_wa], type(win.shield_pulse).__name__,
                     type(win.shield_btn.interference).__name__, type(win.shield_count).__name__,
                     type(win.site_tint).__name__, type(win.translate_pulse).__name__,
                     win.store_act.isVisible(), win.more_act.isVisible(), win.dark_menu]
    names = {id(getattr(win, k)): k for k in BUTTONS}
    out["items"] = [[k, names[id(a)], r is win.win_sep_act] for k, a, r in win._nav_items]
    out["menu_buttons"] = [names[id(a)] for a in win._menu_buttons]
    bb = win.bookbar
    out["bookbar"] = [bb.objectName(), bb.isMovable(), bb.iconSize().width(), bb.toolButtonStyle().name,
                      win.toolBarArea(bb).name, win.toolBarBreak(bb), bb.windowTitle()]
    out["normal"] = private_parts(win)
    for u in undo:
        u()
    del win.shield_panel.kinds.grow
    private = ike.new_window(private=True)
    yield 800
    out["private"] = private_parts(private)
'''

# each button: its keys, whether it can be ticked, what a click asks for
BUTTONS = {
    "act_back": (["Alt+Left"], False, [["_web", "Back"]]),
    "act_fwd": (["Alt+Right"], False, [["_web", "Forward"]]),
    "act_reload": (["F5", "Ctrl+R"], False, [["reload_or_stop", False]]),
    "act_home": (["Alt+Home"], False, [["go_home", False]]),
    "act_tb_bookmark": ([], False, [["toggle_bookmark", False]]),
    "act_tb_translate": ([], True, [["show_translate_panel", True], ["show_translate_panel", False]]),
    "act_tb_reader": ([], False, [["show_reader_menu", False]]),
    "act_tb_shot": ([], False, []),                           # its menu does the work
    "act_tb_pip": ([], False, [["float_video", False]]),
    "act_tb_split": ([], False, [["toggle_split", False]]),
    "act_dark": ([], False, [["show_dark_panel", False]]),
    "act_tb_private": ([], False, [["program.new_window", "private=True"]]),
    "act_tb_clean": ([], False, [["show_clean_panel", False]]),
    "act_downloads": (["Ctrl+J"], False, [["show_downloads_panel", False]]),
    "act_tb_zoom": ([], False, [["show_zoom_panel", False]]),
    "act_tb_bookmarks": ([], False, [["program.show_bookmarks", False]]),
    "act_tb_print": ([], False, []),
    "act_tb_send": ([], False, []),
    "act_tb_resources": ([], False, [["program.show_resources", False]]),
}


def test_every_button_of_the_toolbar_and_what_it_asks_for(run_ike):
    """The navigation bar's buttons, the address bar's own (the lock, the search engine, the shield),
    the bookmarks bar under it and a private window's look (1.2.0: written before
    BrowserWindow._build_toolbar_buttons was split into named steps)."""
    out = run_ike(TOOLBAR)
    assert out["bar"] == ["nav", False, 24, "CustomContextMenu", "TopToolBarArea",
                          ["Back", "Forward", "Reload", "Home", "|", "Dark mode for pages", "New private window",
                           "Clear this site's data", "Screenshot", "Split view", "QWidget", "UrlBar", "_Gap",
                           "Bookmark this page", "Translate", "QToolButton (hidden)", "QWidget", "Downloads",
                           "Reader mode", "QToolButton (hidden)", "|", "QToolButton", "WindowButton (hidden)",
                           "WindowButton (hidden)", "WindowCloseButton (hidden)"]]
    entries, asks = out["entries"], out["asks"]
    for name, (keys, tick, call) in BUTTONS.items():
        e = entries[name]
        assert [e["keys"], e["checkable"], asks[name], e["icon"]] == [keys, tick, call, True], name
        if name not in ("act_tb_bookmark", "act_tb_shot"):     # (below)
            assert e["tip"] in (e["status"], "%s (%s)" % (e["status"], keys[0]) if keys else None), name
    assert [n for n, e in entries.items() if not e["enabled"]] == ["act_back", "act_fwd", "act_tb_translate"]
    assert entries["act_tb_bookmark"]["tip"] == "Bookmark this page"           # its own tip, given later
    assert entries["act_tb_shot"]["status"] == ""
    assert {n: e["menu"] for n, e in entries.items() if e["menu"]} == {
        "act_tb_shot": "Screenshot", "act_tb_print": "Print or save as PDF", "act_tb_send": "Send to device"}
    assert out["moves"] == {"act_back": "left", "act_fwd": "right", "act_reload": None, "act_home": "hop",
                            "act_tb_bookmark": None, "act_tb_translate": None, "act_tb_reader": "page",
                            "act_tb_shot": "shutter", "act_tb_pip": "corner", "act_tb_split": "split",
                            "act_dark": None, "act_tb_private": "hide", "act_tb_clean": "sweep",
                            "act_downloads": None, "act_tb_zoom": "pulse", "act_tb_bookmarks": "tilt",
                            "act_tb_print": "feed", "act_tb_send": "fly", "act_tb_resources": "pulse"}
    assert out["parts_ask"] == {
        "typed": [["navigate", "example.org", "typed=True"]],
        "lock": [["show_site_info", False]],
        "site info": [["site_info.refresh"]],
        "engines": [["_fill_engine_menu"]],
        "shield": [["show_shield_menu", False]],
        "shield menu": [["shield_panel.refresh"], ["shield_panel.kinds.grow", "Config"],
                        ["fit_shield_menu", "place=False"]],
        "store": [["install_store_extension", False]],
        "interference": [["sync_interference"]],
        "diagnosis": [["sync_interference"]],
        "toolbar menu": [["_toolbar_menu", "QPoint"]],
        "icon size": [["bookbar.refresh_arrows", "QSize"]]}
    assert out["buttons"] == {
        "engine": ["UrlBar", True, 18, "NoFocus", "InstantPopup", "ToolButtonIconOnly", "",
                   "Default search engine: Startpage", "", None, True],
        "shield": ["UrlBar", True, 28, "NoFocus", "DelayedPopup", "ToolButtonTextBesideIcon", "",
                   "I.K.E. Shield: choose the protection level — Balanced",
                   "I.K.E. Shield: choose the protection level", None, False],
        "store": ["NavBar", True, 16, "TabFocus", "DelayedPopup", "ToolButtonTextBesideIcon", "Install in I.K.E.",
                  "Install this Chrome Web Store extension in I.K.E.", "", None, False],
        "menu": ["NavBar", True, 16, "TabFocus", "InstantPopup", "ToolButtonIconOnly", "", "Menu", "", True, True],
        "more": ["NavBar", True, 16, "TabFocus", "InstantPopup", "ToolButtonIconOnly", "", "More buttons",
                 "More buttons", None, True]}
    assert out["shield"] == [True, True, [True], "ike_shield_scroll", "NoFrame", "ScrollBarAlwaysOff", True, True,
                             False, False, True, True, "ShieldPulse", "Interference", "ShieldCount", "SiteTint",
                             "TranslatePulse", False, False, None]
    assert out["items"] == [[k, n, True] for k, n in (
        ("reader", "act_tb_reader"), ("screenshot", "act_tb_shot"), ("pip", "act_tb_pip"),
        ("split", "act_tb_split"), ("dark", "act_dark"), ("private", "act_tb_private"),
        ("cleansite", "act_tb_clean"), ("downloads", "act_downloads"), ("zoom", "act_tb_zoom"),
        ("bookmarks", "act_tb_bookmarks"), ("print", "act_tb_print"), ("send", "act_tb_send"),
        ("resources", "act_tb_resources"))]
    assert out["menu_buttons"] == ["act_dark", "act_tb_zoom", "act_tb_print", "act_tb_send", "act_tb_shot"]
    assert out["bookbar"] == ["bookmarks", False, 16, "ToolButtonTextBesideIcon", "TopToolBarArea", True,
                              "Bookmarks bar"]
    assert out["normal"] == [False, False, None, False, False, False, "", None]
    assert out["private"] == [True, True, True, True, True, True, "privateWindowButton", True]
