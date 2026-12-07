"""Address bar, vertical tabs, shield panel and find bar inside a window."""

import json
import re

from panelparts import PARTS as PANEL_PARTS
from test_dark_engine_panel import site  # noqa: F401
from test_security import JS


def test_address_bar(run_ike):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            win = ike.windows[0]
            r = lambda t: win.resolve(t).toString()
            out["host"] = r("example.org")
            out["local"] = r("localhost:8000/x")
            out["search"] = r("hello world")
            out["keyword"] = r("w Rome")
            win.urlbar.setText("data:text/html,<title>typed</title>")
            win.navigate(win.urlbar.text())
            yield 1200
            out["title"] = win.current_view().title()
            win.sync_urlbar()
            out["bar"] = win.urlbar.text()
    """)
    assert out["host"] == "http://example.org"
    assert out["local"] == "http://localhost:8000/x"
    assert out["search"].startswith("https://www.startpage.com/do/search?q=hello")      # the default since 1.1.19
    assert "wikipedia.org" in out["keyword"] and "Rome" in out["keyword"]
    assert out["title"] == "typed"
    assert out["bar"].startswith("data:text/html")


def test_vertical_tabs(run_ike):
    out = run_ike("""
        from PyQt6.QtCore import Qt

        def steps(ike, qapp, out):
            yield 600
            win = ike.windows[0]
            for i in range(3):
                win.add_tab("data:text/html,<title>t%d</title>" % i)
            yield 1500
            out["rows"] = win.vtabs.count()
            out["visible"] = win.vtab_panel.isVisible()
            out["titles"] = [win.vtabs.item(i).text() for i in range(win.vtabs.count())]
            # the close button of the last row
            delegate = win.vtabs.itemDelegate()
            row = win.vtabs.count() - 1
            rect = win.vtabs.visualItemRect(win.vtabs.item(row))
            out["zone_inside"] = rect.contains(delegate._zone(rect).center())
            delegate.close_requested.emit(row)
            yield 600
            out["rows_after"] = win.vtabs.count()
            out["tabs_after"] = len(win.views)
    """, settings={"tabs_position": "vertical"})
    assert out["visible"]
    assert out["rows"] == 4
    assert "t2" in out["titles"][-1]
    assert out["zone_inside"]
    assert out["rows_after"] == 3 and out["tabs_after"] == 3


def test_shield_panel(run_ike):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            win = ike.windows[0]
            win.add_tab("data:text/html,<title>x</title>x")
            yield 800
            panel = win.shield_panel
            panel.refresh()
            out["count"] = panel.count.text()
            ike.config["shield_level"] = "maximum"
            win.update_shield()
            panel.refresh()
            out["ok"] = True
    """)
    assert out["ok"] and out["count"] != ""


SHIELD = JS + PANEL_PARTS + r'''
SITE = "__SITE__"


def tab_order(panel):
    """The panel's controls in the order the keyboard's Tab goes through them."""
    out, w = [], panel.nextInFocusChain()
    while w is not None and w is not panel and len(out) < 100:
        if panel.isAncestorOf(w) and w.focusPolicy() != w.focusPolicy().NoFocus:
            out.append(type(w).__name__ + ":" + (getattr(w, "text", lambda: "")() or w.accessibleName()))
        w = w.nextInFocusChain()
    return out


def steps(ike, qapp, out):
    win = ike.windows[0]
    yield from load(win.current_view(), SITE + "/a")
    cfg = ike.config
    told = []
    win.open_settings = lambda page: told.append(["settings", page])
    win.repair_site = lambda: told.append(["repair"])
    win.toast = lambda text, ms: told.append(["toast", text])
    win.site_permissions = lambda reset=False: told.append(["permissions", reset]) or []
    ike.set_site_dark = lambda host, on: told.append(["dark", host, on])
    ike.diagnosis.resolved = lambda view: told.append(["resolved", view is win.current_view()])
    win.show_shield_menu()
    yield 400
    panel = win.shield_panel
    host = win.current_host()
    out["parts"] = parts(panel.layout())
    out["tab"] = tab_order(panel)
    from PyQt6.QtCore import Qt
    out["looks"] = [panel.master.isCheckable(), panel.master.isChecked(),
                    round(panel.count.font().pointSizeF() / panel.font().pointSizeF(), 1), panel.count.font().bold(),
                    panel.hint.wordWrap(), panel.detail.textFormat() == Qt.TextFormat.RichText,
                    [panel.cookies.itemData(i) for i in range(panel.cookies.count())]]
    panel.adv_btn.click()
    out["advanced"] = [cfg["shield_advanced"], panel.adv.isHidden()]
    panel.ads.setCurrentIndex(1)
    panel.cookies.setCurrentIndex(panel.cookies.findData("all"))
    panel.fp.click()
    panel.https.click()
    out["options"] = [cfg.site_opt(host, k) for k in ("ads", "cookies", "fp", "https")]
    panel.noscript.click()
    panel.dark.click()
    out["noscript"] = host in cfg["site_noscript"]
    panel.zone.click()
    panel.english.click()
    out["zone_english"] = [cfg["protect_timezone"], cfg["common_english"]]
    panel.site_level.setCurrentIndex(panel.site_level.findData("strict"))
    out["site_level"] = cfg["site_levels"].get(host)
    panel.workers_btn.click()
    out["workers"] = cfg.site_opt(host, "workers")
    panel.global_level.setCurrentIndex(panel.global_level.findData("compatibility"))
    out["global_level"] = cfg["shield_level"]
    panel.master.click()
    out["master"] = [cfg["site_levels"].get(host), panel.master.isChecked()]
    panel.master.click()
    panel.repair_btn.click()
    panel.diag_ok.click()
    panel.perms_reset.click()
    cfg["site_opts"].setdefault(host, {}).update({"cookies": "allow", "repaired": ["cookies"]})
    panel.refresh()
    out["repaired"] = [panel.repaired.text(), panel.repaired_undo.isHidden()]
    panel.repaired_undo.click()
    out["undone"] = [cfg.site_opt(host, "cookies"), panel.repaired_undo.isHidden()]
    win.show_shield_menu()
    yield 300
    [b for b in panel.findChildren(type(panel.repair_btn)) if b.text() == "Protection settings…"][0].click()
    yield 100
    out["menu_after_settings"] = win.shield_menu.isVisible()
    out["told"] = told
'''


def test_the_shield_panel_parts_and_what_each_one_does(run_ike, site):  # noqa: F811
    """The shield panel's rows in their order and the order of the keyboard's Tab through them,
    then what each control does: the advanced controls of the site, its options, scripts and dark
    mode, the time zone and English, both levels, the master switch, Repair, This site works fine,
    the workers' button, the permissions, Undo the repair and the settings' button. 1.2.0: written
    before the panel's constructor was split."""
    out = run_ike(SHIELD.replace("__SITE__", site), settings={"shield_level": "balanced", "https_only": True},
                  timeout=150)
    levels = ["Off", "Compatibility", "Balanced"]
    zone = "Sites see the time zone UTC, not yours. Some sites will show wrong times. After a restart."
    english = ("Sites see American English, the most common language, not yours. I.K.E. keeps your language. "
               "Fully after a restart.")
    parts = out["parts"]
    # the diagnosis's line: the green's words once the page is confirmed, nothing before
    assert parts[8] in (["label", "✓ I.K.E. found nothing wrong while loading this page. This does not prove the "
                                  "site is safe.", False], ["label", "", False, "hidden"]), parts[8]
    assert parts[:8] + parts[9:16] == [
        [["label", "", False, "picture"], ["label", "127.0.0.1", False]],
        ["QPushButton", "Protection is ON for this site", "Switch every protection on or off for this site", ""],
        ["label", "0", False], ["label", "trackers and ads blocked on this page", False], ["BlockBars", "hidden"],
        ["label", "Protection on this site", False], ["choice", "", levels],
        ["label", "Also blocks cross-site cookies and adds per-site noise to canvas, WebGL and audio "
                  "fingerprints. Recommended.", False],
        ["QPushButton", "Repair this site…", "Find the protection that breaks this page and turn off only that "
                                             "one, for this site only", ""],
        ["QPushButton", "This site works fine", "The octagon goes back to normal for this site in this tab", "",
         "hidden"],
        ["label", "", False, "hidden"], ["QPushButton", "", "", "", "hidden"],
        ["label", "", False, "hidden"], ["QPushButton", "Undo the repair", "", "", "hidden"],
        ["QToolButton", "Advanced controls", "", ""],
    ], json.dumps(parts)
    advanced, rest = parts[16], parts[17:]
    assert advanced[0] == "card" and advanced[-1] == "hidden"
    assert advanced[1][:6] == [
        ["choice", "", ["Block ads and trackers", "Allow ads and trackers"]],
        ["choice", "", ["Cookies: as set by the level", "Block cross-site cookies", "Block all cookies"]],
        ["Switch", "Fingerprinting protection", "", ""], ["Switch", "Upgrade connections to HTTPS", "", ""],
        ["Switch", "Block scripts on this site", "", ""], ["Switch", "Dark mode on this site", "", ""]]
    assert advanced[1][6][1].startswith("<table><tr><td>Ads and trackers")
    assert advanced[1][7:] == [["label", "Permissions: none granted", False],
                               ["QPushButton", "Reset this site's permissions", "", "", "hidden"]]
    # the tip wraps at 50 average characters of the screen's font, within 260-460 (dialogs._tip)
    width = int(re.match(r'<table width="(\d+)">', rest[3][1][2]).group(1))
    assert 260 <= width <= 460, width
    tip = '<table width="%d"><tr><td>%%s</td></tr></table>' % width
    assert rest == ["line", ["label", "Default for all sites", False], ["choice", "", levels],
                    [["Switch", "Protected time zone", "", ""], ["InfoButton", "", tip % zone, zone, "ike_info"]],
                    [["Switch", "Common English language", "", ""],
                     ["InfoButton", "", tip % english, english, "ike_info"]],
                    ["QPushButton", "Protection settings…", "", ""]], json.dumps(rest)
    assert out["tab"] == [
        "QPushButton:Protection is ON for this site", "QComboBox:", "QComboBox:", "QToolButton:Advanced controls",
        "QComboBox:", "QComboBox:", "Switch:Fingerprinting protection", "Switch:Upgrade connections to HTTPS",
        "Switch:Block scripts on this site", "Switch:Dark mode on this site",
        "QPushButton:Reset this site's permissions", "QPushButton:Repair this site…", "QPushButton:",
        "QPushButton:This site works fine", "QPushButton:Undo the repair", "Switch:Protected time zone",
        "InfoButton:" + zone, "Switch:Common English language", "InfoButton:" + english,
        "QPushButton:Protection settings…"]
    assert out["looks"] == [True, True, 2.2, True, True, True, [None, "3p", "all", "allow"]]
    assert out["advanced"] == [True, False]
    assert out["options"] == [False, "all", False, False]
    assert out["noscript"] is True and out["zone_english"] == [True, True]
    assert out["site_level"] == "strict" and out["workers"] is True and out["global_level"] == "compatibility"
    assert out["master"] == ["off", False]
    assert out["repaired"] == ["Repaired: turned off here: Cross-site cookie blocking.", False]
    assert out["undone"] == [None, True]
    assert out["menu_after_settings"] is False
    assert [t for t in out["told"] if t != ["permissions", False]] == [
        ["dark", "127.0.0.1", True], ["toast", "Restart I.K.E. to use it."], ["toast", "Restart I.K.E. to use it."],
        ["repair"], ["resolved", True], ["permissions", True], ["settings", "protection"]]


def test_find_bar(run_ike):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            win = ike.windows[0]
            win.add_tab("data:text/html,<p>alpha beta alpha</p>")
            yield 1000
            win.findbar.open_bar()
            out["open"] = win.findbar.isVisible()
            win.findbar.close_bar()
            out["closed"] = not win.findbar.isVisible()
    """)
    assert out["open"] and out["closed"]


def test_vertical_tabs_with_only_their_icons(run_ike):
    """1.1.16: a button at the top of the panel narrows it to the tabs' icons
    and back; the choice is kept, and the user's own width comes back."""
    out = run_ike("""
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest

        def steps(ike, qapp, out):
            win = ike.windows[0]
            win.showNormal()
            win.resize(1200, 800)
            yield 600
            for i in range(2):
                win.add_tab("data:text/html,<title>t%d</title>" % i)
            yield 1200
            out["before"] = [win.vtab_panel.width(), bool(win.vplus.text()), win.vicons_btn.toolTip()]
            QTest.mouseClick(win.vicons_btn, Qt.MouseButton.LeftButton)
            yield 600
            win = ike.windows[0]
            d = win.vtabs.itemDelegate()
            rect = win.vtabs.visualItemRect(win.vtabs.item(1))
            img = win.vtabs.viewport().grab(rect).toImage()
            out["on"] = [ike.config["vtabs_icons_only"], win.vtab_panel.width(), win.vplus.text(),
                         win.vicons_btn.toolTip(), d._hit(rect.center()), d._hit(QPoint(rect.right() - 4, rect.center().y())),
                         img.width() > 0, win.vtabs.count()]
            QTest.mouseClick(win.vicons_btn, Qt.MouseButton.LeftButton)
            yield 600
            out["off"] = [ike.config["vtabs_icons_only"], ike.windows[0].vtab_panel.width(),
                          bool(ike.windows[0].vplus.text()), ike.config["vtabs_width"]]
    """, settings={"tabs_position": "vertical", "vtabs_width": 260})
    width, has_text, tip = out["before"]
    assert width >= 200 and has_text and tip == "Show only the icons of the tabs"
    on, narrow, text, tip_on, hit_mid, hit_right, painted, rows = out["on"]
    assert on is True and narrow == 48 and text == "" and tip_on == "Show the titles of the tabs"
    assert hit_mid == [1, ""] and hit_right == [1, ""]      # no close button area: closing by middle click or menu
    assert painted and rows == 3
    off, wide, text_back, kept = out["off"]
    assert off is False and wide >= 200 and text_back and kept == 260


CENTRAL = r'''
from PyQt6.QtCore import QModelIndex, QPoint
from PyQt6.QtWidgets import QToolButton


def kinds(lay):
    return [type(lay.itemAt(i).widget()).__name__ if lay.itemAt(i).widget() else "stretch"
            for i in range(lay.count())]


def margins(lay):
    m = lay.contentsMargins()
    return [m.left(), m.top(), m.right(), m.bottom(), lay.spacing()]


def order(win):
    return [win.views.index(v) for v in ORIGINAL]


def steps(ike, qapp, out):
    global ORIGINAL
    win = ike.windows[0]
    win.showNormal()
    win.resize(1200, 800)
    yield 600
    for i in range(3):
        win.add_tab("data:text/html,<title>t%d</title>" % i)
    yield 1200
    ORIGINAL = list(win.views)
    tb, vt = win.tabbar, win.vtabs
    out["tabbar"] = [tb.tabsClosable(), tb.isMovable(), tb.expanding(), tb.documentMode(), tb.usesScrollButtons(),
                     tb.iconSize().width(), tb.contextMenuPolicy().name, tb.acceptDrops(),
                     tb.tear_off == win._tear_off, tb.take_tab == win._take_tab, tb.restoring()]
    row = win.htab_row.layout()
    out["row"] = [kinds(row), margins(row), row.stretch(1), row.itemAt(0).widget() is win.ws_btn_h]
    out["vtabs"] = [vt.dragDropMode().name, vt.iconSize().width(), vt.frameShape().name, vt.hasMouseTracking(),
                    vt.textElideMode().name, vt.horizontalScrollBarPolicy().name, vt.contextMenuPolicy().name,
                    vt.picture == win._drag_picture]
    panel = win.vtab_panel.layout()
    out["panel"] = [kinds(panel), margins(panel), panel.stretch(2), kinds(win._vhead), margins(win._vhead),
                    win._vhead.itemAt(0).widget() is win.ws_btn_v, win.vplus.isFlat(), win.vplus.toolTip(),
                    win.vtab_panel.autoFillBackground(), win.vtabs_edge.parent() is win.vtab_panel]
    right = win.htab_row.parentWidget().layout()
    out["right"] = [kinds(right), margins(right), right.stretch(4), [type(win.content.widget(i)).__name__
                    for i in range(win.content.count())], win.content.childrenCollapsible(),
                    win.splitter.widget(0) is win.vtab_panel, win.splitter.childrenCollapsible(),
                    [type(w).__name__ for w in (win.chrome_edge, win.toast_pill, win.link_preview,
                                                win.loading_line)],
                    win.loading_line.config is ike.config, win.loading_line.quiet == win._own_page_loading]
    # what each part asks of the window
    calls = []
    win.close_tab = lambda v: calls.append(["close", win.views.index(v)])
    win.toggle_mute = lambda v: calls.append(["mute", win.views.index(v)])
    win.add_tab = lambda *a, **k: calls.append(["add", list(a)])
    win._tab_menu = lambda i, pos: calls.append(["menu", i])
    win._torn = lambda v: calls.append(["torn", win.views.index(v)])
    win._tab_key = lambda v: ["key", win.views.index(v)]
    tb.tabCloseRequested.emit(2)
    d = vt.itemDelegate()
    for r in (1, 9, -1):
        d.close_requested.emit(r)
        d.mute_requested.emit(r)
    [b for b in win.htab_row.findChildren(QToolButton) if b.toolTip() == "New tab"][0].click()
    win.vplus.click()
    tb.customContextMenuRequested.emit(tb.tabRect(1).center())
    vt.customContextMenuRequested.emit(vt.visualItemRect(vt.item(2)).center())
    vt.customContextMenuRequested.emit(QPoint(5, 5000))
    vt.tear_off(3)
    vt.tear_off(8)
    out["key"] = vt.key(1)
    out["calls"] = calls
    for name in ("close_tab", "toggle_mute", "add_tab", "_tab_menu", "_torn", "_tab_key"):
        delattr(win, name)
    # what the window does itself
    tb.setCurrentIndex(2)
    out["current"] = [win.views.index(win.current_view())]
    vt.setCurrentRow(1)
    out["current"].append(win.views.index(win.current_view()))
    tb.moveTab(0, 2)
    out["moved"] = [order(win)]
    vt.model().moveRow(QModelIndex(), 0, QModelIndex(), 4)
    out["moved"].append(order(win))
    win.splitter.setSizes([300, 900])
    yield 100
    win.splitter.splitterMoved.emit(300, 1)
    out["width"] = [win.vtab_panel.width(), ike.config["vtabs_width"]]
    win.vhide_btn.click()
    yield 300
    out["autohide"] = ike.config["vtabs_autohide"]
'''


def test_the_window_parts_under_the_toolbar_and_what_each_one_does(run_ike):
    """The tabs across and down the side, the side panel and the page's area (1.2.0: written before
    BrowserWindow._build_central was split into named steps)."""
    out = run_ike(CENTRAL, settings={"tabs_position": "vertical", "vtabs_width": 260})
    assert out["tabbar"] == [True, True, False, True, True, 16, "CustomContextMenu", True, True, True, False]
    assert out["row"] == [["QToolButton", "TabBar", "QToolButton"], [4, 2, 4, 0, 4], 1, True]
    assert out["vtabs"] == ["InternalMove", 16, "NoFrame", True, "ElideRight", "ScrollBarAlwaysOff",
                            "CustomContextMenu", True]
    assert out["panel"] == [["QWidget", "QPushButton", "VTabList"], [0, 0, 0, 0, 0], 1,
                            ["QToolButton", "stretch", "QToolButton", "QToolButton"], [4, 4, 4, 4, 4],
                            True, True, "New tab", True, True]
    assert out["right"] == [["QWidget", "RepairBar", "LookalikeBar", "SecureBar", "QSplitter", "FindBar"],
                            [0, 0, 0, 0, 0], 1, ["QStackedWidget", "QWidget"], False, True, False,
                            ["ChromeEdge", "Toast", "LinkPreview", "LoadingLine"], True, True]
    assert out["calls"] == [["close", 2], ["close", 1], ["mute", 1], ["add", []], ["add", []],
                            ["menu", 1], ["menu", 2], ["menu", -1], ["torn", 3]]
    assert out["key"] == ["key", 1]
    assert out["current"] == [2, 1]
    assert out["moved"][0] == [2, 0, 1, 3]                 # the first tab dragged to the third place
    assert out["moved"][1] == [1, 3, 0, 2]                 # then the first row down the side to the end
    assert out["width"][1] == out["width"][0] != 260
    assert out["autohide"] is True
