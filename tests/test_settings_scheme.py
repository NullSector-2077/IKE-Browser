"""Settings in the owner's scheme (1.1.48, after a study of how the most widespread browsers order
theirs): twelve entries in four areas, Protection's five pages as tabs of one entry, every switch of
I.K.E. extensions on the page where its feature is used, the page Extensions with only the real
extensions; every old name and way in still lands on the right page; the window is freed when closed.
"""

import pytest
from conftest import screen

# the owner's scheme: (area, its entries) and Protection's tabs
AREAS = [("basics", ["general", "language"]),
         ("browsing", ["appearance", "newtab", "search", "sites", "tabs"]),
         ("privacy", ["protection"]),
         ("system", ["downloads", "updates", "system", "extensions"])]
PROTECTION = ["level", "blocker", "privacy", "passwords", "permissions"]

# every name that opened a page in 1.1.47 (its pages and its other words), and where it lands now
OLD_NAMES = {"general": "general", "language": "language", "downloads": "downloads", "updates": "updates",
             "appearance": "appearance", "newtab": "newtab", "search": "search", "sites": "sites",
             "protection": "level", "blocker": "blocker", "privacy": "privacy", "passwords": "passwords",
             "permissions": "permissions", "system": "system", "extensions": "extensions",
             "components": "extensions", "userscripts": "extensions", "translation": "language",
             "toolbar": "appearance", "dark": "extensions", "media": "sites", "adblock": "blocker",
             "filters": "blocker", "cookies": "privacy", "desktop": "system", "performance": "system"}
# where each switch of I.K.E. extensions is now: the page where its feature is used
SWITCH_PAGE = {"passwords": "passwords", "translate": "language", "containers": "privacy", "weather": "newtab",
               "plasma": "system", "split": "tabs", "pip": "sites", "watcher": "sites", "resources": "sites",
               "videoads": "blocker", "commandbar": "general", "autoscroll": "general",
               "middleclick": "general", "dark": "extensions", "consent": "extensions",
               "userscripts": "extensions"}
REAL_EXTENSIONS = ["dark", "consent", "userscripts"]          # the cards of the page Extensions, in order


def test_the_structure_is_the_owners_scheme():
    from ike import ikeextensions
    from ike.settingsdialog import SettingsDialog as S
    assert [(k, list(e)) for k, e in S.AREAS] == AREAS
    assert S.ENTRIES == [e for _k, entries in AREAS for e in entries]
    assert S.SECTIONS == {"protection": tuple(PROTECTION)}
    assert S.PAGES == [p for e in S.ENTRIES for p in (PROTECTION if e == "protection" else [e])]
    assert set(S.page_names()) == set(S.ENTRIES) | set(S.PAGES)
    assert list(S.area_names()) == [k for k, _e in AREAS]
    assert {S.entry_of(p) for p in PROTECTION} == {"protection"}
    # every old name and every extension's name leads to a page that exists
    assert set(OLD_NAMES) - set(S.PAGES) - {"protection"} <= set(S.ALIASES)
    assert set(SWITCH_PAGE) == set(ikeextensions.BY_ID)
    assert list(S.EXTENSION_CARDS) == REAL_EXTENSIONS
    for ext_id, page in SWITCH_PAGE.items():
        assert S.ALIASES.get(ext_id, ext_id) == page, ext_id


STEPS = r'''
def steps(ike, qapp, out):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication, QFrame, QGroupBox, QPushButton
    from ike import ikeextensions
    win = ike.windows[0]
    yield 500

    def where(dlg):
        bars = [k for k, b in dlg._bars.items() if b.isVisible()]
        bar = dlg._bars.get(dlg.ENTRIES[dlg.nav.currentRow()])
        return [dlg.PAGES[dlg.stack.currentIndex()], dlg.ENTRIES[dlg.nav.currentRow()], bars,
                bar.tabData(bar.currentIndex()) if bar is not None else None]

    # every old name, every extension's name, every page and entry: where each lands
    lands = {}
    for name in list(OLD_NAMES) + list(SWITCH_PAGE) + ["tabs", "level", "nonsense"]:
        dlg = win.open_settings(name)
        yield 60
        lands[name] = where(dlg)
        dlg.close()
        yield 30
    out["lands"] = lands
    # the menus and links that open a page directly
    links = {}
    for act in ("act_protection_settings", "act_engines", "act_manage_ext"):
        getattr(win, act).trigger()
        yield 200
        links[act] = where(ike._dialogs["settings"])
        ike._dialogs["settings"].close()
        yield 50
    dlg = win.open_dark_settings()
    yield 200
    links["dark"] = where(dlg)
    dlg.close()
    yield 50
    out["links"] = links
    # the command bar: every entry, and Protection's tabs with the entry's name beside them
    from ike.palette import CommandBar
    bar = CommandBar(win)
    rows = [(e[1], e[2], e[4]) for e in bar._entries if e[0] == "Settings"]
    bar.close()
    out["bar"] = [[label, detail] for label, detail, _run in rows]
    [run for label, _d, run in rows if label == "Site permissions"][0]()
    yield 200
    out["bar_opens"] = where(ike._dialogs["settings"])
    ike._dialogs["settings"].close()
    yield 50

    dlg = win.open_settings()
    yield 400
    # the tabs of Protection: a click shows the page, the list stays on Protection
    dlg.show_page("protection")
    tabs = dlg._bars["protection"]
    out["tabs"] = [[tabs.tabText(i), tabs.tabData(i), not tabs.tabIcon(i).isNull()] for i in range(tabs.count())]
    tabs.setCurrentIndex(3)
    yield 100
    out["tab_click"] = where(dlg)
    dlg.show_page("general")
    yield 50
    out["tab_hidden"] = where(dlg)
    dlg.nav.setCurrentRow(dlg.ENTRIES.index("protection"))
    yield 50
    out["tab_kept"] = where(dlg)                 # back to Protection: the tab chosen last
    # the search: in a tab of Protection, the other tabs hidden while it finds
    found = dlg.find_options("Camera")
    yield 100
    out["search"] = [sorted(found), where(dlg), [tabs.tabData(i) for i in range(tabs.count()) if tabs.isTabVisible(i)],
                     [dlg.ENTRIES[i] for i in range(dlg.nav.count()) if not dlg.nav.item(i).isHidden()]]
    dlg.find_options("")
    yield 50
    out["search_cleared"] = [tabs.isTabVisible(i) for i in range(tabs.count())]
    # each switch on the page where its feature is used, and on no other
    page_of = {}
    for e in ikeextensions.EXTENSIONS:
        page_of[e.id] = [p for i, p in enumerate(dlg.PAGES)
                         if dlg.stack.widget(i).isAncestorOf(dlg.ext_switch[e.id])]
    out["page_of"] = page_of
    # an extension with a window of options: its "Options…" beside its switch
    opts = {}
    for e in ikeextensions.EXTENSIONS:
        if e.options:
            holder = dlg.ext_switch[e.id].parentWidget()
            while holder is not None and not holder.findChildren(QPushButton):
                holder = holder.parentWidget()
            opts[e.id] = [b.text() for b in holder.findChildren(QPushButton)]
    out["options"] = opts
    # the page Extensions: only the real extensions' cards, then dark mode's options and the Chrome ones
    ext_page = dlg.stack.widget(dlg.PAGES.index("extensions")).widget()
    cards = sorted(((c.mapTo(ext_page, c.rect().topLeft()).y(), c.property("ext"))
                    for c in ext_page.findChildren(QFrame, "ike_ext_card")))
    out["cards"] = [e for _y, e in cards]
    out["ext_groups"] = [g.title() for g in ext_page.findChildren(QGroupBox)]
    # the options that moved, on their new page
    moved = {"tabs_pos": "tabs", "vauto": "tabs", "titlebar": "tabs", "maximized": "tabs",
             "menubar": "appearance", "bookbar": "appearance", "dark": "extensions", "dark_engine": "extensions",
             "de_style": "extensions", "dark_pdf": "extensions", "zoom": "sites", "autoplay": "sites"}
    out["moved"] = {k: [p for i, p in enumerate(dlg.PAGES) if dlg.stack.widget(i).isAncestorOf(getattr(dlg, k))]
                    for k in moved}
    # each moved switch turned over in its new place is saved in its own setting
    before = {e.key: ikeextensions.on(ike.config, e.id) for e in ikeextensions.EXTENSIONS}
    for e in ikeextensions.EXTENSIONS:
        dlg.ext_switch[e.id].setChecked(not before[e.key])
    for w in (dlg.vauto, dlg.titlebar, dlg.maximized):
        w.setChecked(not w.isChecked())
    dlg.tabs_pos.setCurrentIndex(1)
    dlg.apply()
    yield 300
    out["saved"] = {k: [before[k], ike.config[k]] for k in before}
    out["tabs_saved"] = [ike.config[k] for k in ("tabs_position", "vtabs_autohide", "system_titlebar",
                                                 "start_maximized")]
    # closed: the window and its pages are freed, and Settings opens again
    widgets = len(QApplication.allWidgets())
    dlg.close()
    for _ in range(5):
        yield 100
    qapp.sendPostedEvents(None, 52)              # (DeferredDelete)
    yield 100
    out["freed"] = [sip.isdeleted(dlg), "settings" in ike._dialogs, widgets - len(QApplication.allWidgets())]
    again = win.open_settings("tabs")
    yield 200
    out["again"] = [again.isVisible(), where(again)]
    again.reject()
    yield 300
    out["freed_again"] = sip.isdeleted(again)
'''


def test_every_way_in_lands_and_every_switch_is_in_its_place(run_ike, tmp_path):
    head = "OLD_NAMES = %r\nSWITCH_PAGE = %r\n" % (OLD_NAMES, SWITCH_PAGE)
    out = run_ike(head + STEPS, env=screen(tmp_path, 1366, 768), timeout=240,
                  settings={"tabs_position": "horizontal", "vtabs_autohide": False})
    lands = out["lands"]
    for name, page in list(OLD_NAMES.items()) + list(SWITCH_PAGE.items()):
        entry = "protection" if page in PROTECTION else page
        tab = page if page in PROTECTION else None
        bars = ["protection"] if tab else []
        assert lands[name] == [page, entry, bars, tab], (name, lands[name])
    assert lands["tabs"][:2] == ["tabs", "tabs"] and lands["level"][:2] == ["level", "protection"]
    assert lands["nonsense"][:2] == ["general", "general"]
    assert out["links"]["act_protection_settings"] == ["level", "protection", ["protection"], "level"]
    assert out["links"]["act_engines"][0] == "search" and out["links"]["act_manage_ext"][0] == "extensions"
    assert out["links"]["dark"][0] == "extensions"
    # the command bar: the twelve entries, and Protection's five tabs named with their entry
    bar = out["bar"]
    assert [label for label, detail in bar if not detail] == [
        "General", "Language and translation", "Appearance", "New tab page", "Search", "Web pages",
        "Tabs and windows", "Protection", "Downloads", "Updates", "System", "Extensions"]
    assert [[label, detail] for label, detail in bar if detail] == [
        ["Level", "Protection"], ["Ads and trackers", "Protection"], ["Privacy and data", "Protection"],
        ["Passwords", "Protection"], ["Site permissions", "Protection"]]
    assert out["bar_opens"] == ["permissions", "protection", ["protection"], "permissions"]
    # the tabs
    assert out["tabs"] == [["Level", "level", True], ["Ads and trackers", "blocker", True],
                           ["Privacy and data", "privacy", True], ["Passwords", "passwords", True],
                           ["Site permissions", "permissions", True]]
    assert out["tab_click"] == ["passwords", "protection", ["protection"], "passwords"]
    assert out["tab_hidden"] == ["general", "general", [], None]
    assert out["tab_kept"] == ["passwords", "protection", ["protection"], "passwords"]
    found, at, tabs_shown, entries_shown = out["search"]
    assert "permissions" in found and at[:2] == ["permissions", "protection"], out["search"]
    assert "permissions" in tabs_shown and "passwords" not in tabs_shown and "protection" in entries_shown
    assert all(out["search_cleared"])
    # each switch in one place: the page where its feature is used
    assert out["page_of"] == {k: [v] for k, v in SWITCH_PAGE.items()}, out["page_of"]
    assert out["options"] == {"userscripts": ["Options…"], "watcher": ["Options…"], "resources": ["Options…"]}
    assert out["cards"] == REAL_EXTENSIONS
    assert out["ext_groups"] == ["Dark mode for pages", "I.K.E. Dark Engine", "Extensions (experimental, Chrome format)"]
    for name, page in {"tabs_pos": "tabs", "vauto": "tabs", "titlebar": "tabs", "maximized": "tabs",
                       "menubar": "appearance", "bookbar": "appearance", "dark": "extensions",
                       "dark_engine": "extensions", "de_style": "extensions", "dark_pdf": "extensions",
                       "zoom": "sites", "autoplay": "sites"}.items():
        assert out["moved"][name] == [page], (name, out["moved"][name])
    for key, (was, now) in out["saved"].items():
        assert now is (not was), (key, was, now)
    assert out["tabs_saved"][0] == "vertical" and out["tabs_saved"][1:] == [True, False, False]
    # freed when closed (1.1.48: it stayed until Settings was opened again)
    deleted, kept, fewer = out["freed"]
    assert deleted and not kept and fewer > 500, out["freed"]
    assert out["again"] == [True, ["tabs", "tabs", [], None]] and out["freed_again"]


@pytest.mark.parametrize("lang", ["it", "ar"])
def test_the_tabs_of_protection_fit_and_are_translated(run_ike, tmp_path, lang):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 400
            dlg = ike.windows[0].open_settings("permissions")
            yield 300
            bar = dlg._bars["protection"]
            out["names"] = [bar.tabText(i) for i in range(bar.count())]
            out["fits"] = [bar.tabRect(i).right() <= bar.width() for i in range(bar.count())]
            out["about"] = dlg.stack.currentWidget().widget().findChild(type(dlg.search_none), "ike_page_about").text()
            dlg.close()
    """, env=screen(tmp_path, 1366, 768), settings={"language": lang})
    assert len(out["names"]) == 5 and "Level" not in out["names"] and "Site permissions" not in out["names"]
    assert all(out["fits"]), out
    assert out["about"] and not out["about"].startswith("What sites may use")
