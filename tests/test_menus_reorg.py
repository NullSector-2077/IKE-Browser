"""1.1.30 (the owner): the menus and Settings reorganised.

- Nothing that was reachable before is lost: every entry of the menu bar and
  of the ☰ menu, every keyboard shortcut (the same keys, on the same
  commands), every option of Settings (tests/ui_inventory.py, compared with
  tests/data/ui-inventory-before.json recorded on 1.1.30).
- The ☰ menu has no "More" and goes at most two levels deep.
- The extensions are under the owner's five headings, the same in the menus
  and in Settings.
- Settings: its pages in four areas, 28 px icons; every link opens its page
  (also the names of earlier versions); the search finds what moved; applying
  without changing anything changes no setting.
"""

import json
from pathlib import Path

from conftest import screen
from ui_inventory import STEPS as INVENTORY

# 1.1.30: the level Strict is called Kontrol (the owner's choice; the level's key stays "strict"):
# the inventory recorded before stays as it was, its name is read as the new one
BEFORE = json.loads((Path(__file__).parent / "data" / "ui-inventory-before.json").read_text("utf-8")
                    .replace("Strict", "Kontrol"))

# the old ☰ menu's own submenus: their entries are now in its categories
GONE_MENUS = {"More", "File", "Edit", "View", "Tools", "History", "Bookmarks", "Protection", "Zoom"}
# choices taken out on purpose in 1.1.30 itself (the owner: Dark Reader left
# I.K.E., the I.K.E. Dark Engine is the dark mode for pages)
GONE_CHOICES = {"Dark Reader (can be set per site, immediate)",
                # 1.1.48 (the owner: "sostituisci e aggiungi"): the built-in themes renewed, the old names and
                # the new ones (a stored old theme leads to its successor, config.RENAMED_THEMES)
                "I.K.E.", "Night", "Forest", "Paper", "I.K.E. Cyber", "Neon city", "Carbon", "Aurora", "Porcelain"}
# the one-line descriptions of the pages that were split (new ones replace them)
# shown only when the AdBlock engine could not be loaded: the inventory was recorded on a computer
# without the engine, the test runs with it too (GitHub Actions, the installed package, Arch)
ENGINE_ONLY = {"The I.K.E. AdBlock engine could not be loaded: only basic domain blocking is active."}
GONE_ABOUTS = {
    "Colours, icons, tabs, toolbar and the dark mode of pages.",
    "How I.K.E. works with your computer: desktop, video, memory and translation.",
    "The language of I.K.E. and the languages websites are asked for.",
    "What I.K.E. blocks: ads, trackers, fingerprinting and unsafe connections.",
    "What is kept on this computer, and what sites are allowed to use.",
    "New versions of I.K.E. and of the blocking lists, checked by themselves.",       # (1.1.45, see below)
    # 1.1.48 (the owner's scheme): the pages that took in the switches of I.K.E. extensions say so
    "What I.K.E. opens when it starts, your home page, and how links of other programs open.",
    "Features that come with I.K.E. Switch on only the ones you want.",
}
# options the owner took out on purpose later (2026-12-02: the online translation services, replaced by
# the I.K.E. Translation Engine, whose own options are in the same page)
GONE_OPTIONS = {"Translation service"}
# what Settings showed twice (1.1.45, the owner: no duplicates): the weather's switch is "Show the
# weather" on the new tab page's page, no longer a card of I.K.E. extensions too; the filter lists'
# update is under the lists on "Ads and trackers", no longer a box of "Updates"
GONE_TWICE = {"Weather on the new tab page", '["group", "Filter lists"]'}
# the page's own name beside its clock's switch (1.1.45: the new tab page's options are in named boxes)
GONE_LABELS = {"New tab page"}
# 1.1.46 (the owner: one switch, "Use the graphics card for everything possible", with video decoding in it)
GONE_MERGED = {"Video decoding with the graphics card",
               json.dumps(["choice", ["Automatic (recommended)", "Off", "On (experimental)"]])}

# 1.1.49 (the owner's order of 2026-12-06): I.K.E. no longer downloads Widevine; the same box keeps its
# button ("Install with the package manager…"), the download's text and buttons are gone
GONE_WIDEVINE = {"Widevine is not installed: Netflix, Prime Video and similar services will not play. I.K.E. "
                 "can download it from Google's server into its own",
                 json.dumps(["button", "Download and install"]), json.dumps(["button", "Install from a file…"])}


def _rows(rows, out, depth=0, path=""):
    """Every entry of a dumped menu: (depth, path, row)."""
    for r in rows:
        if "sep" in r:
            continue
        out.append((depth, path, r))
        if "menu" in r:
            _rows(r["menu"], out, depth + 1, path + " > " + r["text"])
    return out


def _reach(inv, part):
    rows = []
    if part in ("menubar", "all"):
        for m in inv["menubar"]:
            _rows(m["menu"], rows, 1, m["text"])
    if part in ("burger", "all"):
        _rows(inv["burger"], rows, 1, "☰")
    return rows


def _sections(rows):
    out = set()
    for r in rows:
        if "sep" in r and r["sep"]:
            out.add(r["sep"])
        if "menu" in r:
            out |= _sections(r["menu"])
    return out


def _shortcuts(inv):
    """{key: text of its command}."""
    text = {r["id"]: r["text"] for _d, _p, r in _reach(inv, "all") if r["id"]}
    return sorted((k, text.get(name, name)) for k, name in inv["shortcuts"])


def test_nothing_reachable_was_lost(run_ike):
    after = run_ike(INVENTORY, timeout=150)["inventory"]
    before_all = _reach(BEFORE, "all")
    ids_before = {r["id"] for _d, _p, r in before_all if r["id"]} - {"m_more", "m_zoom"}
    ids_bar = {r["id"] for _d, _p, r in _reach(after, "menubar") if r["id"]}
    # everything is in the menu bar (but the ☰ menu's own submenus)
    burger_own = {"m_extensions", "m_help_burger", "m_level"}
    assert not ids_before - burger_own - ids_bar, sorted(ids_before - burger_own - ids_bar)
    # and in the ☰ menu (the submenus it shows in place: their entries, under their name)
    burger = _reach(after, "burger")
    ids_burger = {r["id"] for _d, _p, r in burger if r["id"]}
    inline = {"m_containers": "New tab in container", "m_profiles": "Profiles", "m_workspaces": "Workspaces",
              "m_dark": "Dark mode for pages", "act_shot": "Screenshot", "m_closed": None}
    missing = ids_before - ids_burger - set(inline)
    assert not missing, sorted(missing)
    sections = _sections(after["burger"])
    for name, title in inline.items():
        assert title is None or title in sections, (name, sorted(sections))
    # no entry's text was lost, only the old ☰ submenus that held them
    texts_before = {r["text"] for _d, _p, r in before_all}
    texts_after = {r["text"] for _d, _p, r in _reach(after, "all")}
    assert texts_before - texts_after <= GONE_MENUS, sorted(texts_before - texts_after)
    # the same keys on the same commands
    assert _shortcuts(after) == _shortcuts(BEFORE)
    # every option of Settings is still there (but the choices the owner took out
    # on purpose in the same version: GONE_CHOICES)
    def choices_kept(i):
        if i[0] == "choice":
            return ["choice", sorted(c for c in i[1] if c not in GONE_CHOICES)]     # (their order may change)
        return i
    items = [{json.dumps(choices_kept(i)) for p in inv["settings"] for i in p["items"]} for inv in (BEFORE, after)]
    lost = {json.loads(i)[1] if json.loads(i)[0] == "label" else i for i in items[0] - items[1]}
    lost -= ENGINE_ONLY | GONE_ABOUTS | GONE_OPTIONS | GONE_TWICE | GONE_LABELS | GONE_MERGED | GONE_WIDEVINE
    # a choice may gain entries (a new theme, a new icon set): a recorded one is forgiven only when a choice
    # new since the record holds every one of its entries
    now = [set(json.loads(i)[1]) for i in items[1] - items[0] if json.loads(i)[0] == "choice"]
    lost = {i for i in lost if not (i.startswith('["choice"') and any(set(json.loads(i)[1]) <= c for c in now))}
    assert not lost, sorted(lost)
    assert after["extensions"] == BEFORE["extensions"]
    assert after["settings_icon"] == [28, 28]
    # the ☰ menu: no "More", at most two levels (a category, then its entries)
    top = [r["text"] for r in after["burger"] if "sep" not in r]
    assert "More" not in top
    assert max(d for d, _p, _r in burger) <= 2, [p for d, p, _r in burger if d > 2]
    assert top[:3] == ["New tab", "New window", "New private window"]
    assert top[-3:] == ["Help", "About I.K.E.", "Quit"] and "Settings…" in top


STEPS = r'''
def steps(ike, qapp, out):
    from ike import ikeextensions, menus
    from ike.settingsdialog import SettingsDialog
    win = ike.windows[0]
    yield 400
    # the extensions' headings: the same in the menu bar, the ☰ menu and Settings
    names = [n for _k, n, _i, _e in ikeextensions.by_category()]
    out["categories"] = names
    out["by_category"] = {n: [e.id for e in exts] for _k, n, _i, exts in ikeextensions.by_category()}
    bar = {k: m for k, m in win.menubar_menus.items()}

    def grouped(m):
        m.aboutToShow.emit()
        res, cur = {}, None
        for a in m.actions():
            if a.isSeparator():
                cur = a.text() or None
            elif cur is not None and a.data() in ikeextensions.BY_ID:
                res.setdefault(cur, []).append(a.data())
        return res
    out["ext_bar"] = grouped(bar["extensions"])
    out["ext_burger"] = grouped(win.m_extensions)
    # the ☰ menu's categories hold no submenu (two levels at most), in every case
    deep = []
    for a in win.burger.actions():
        if a.menu() is not None:
            a.menu().aboutToShow.emit()
            deep += [(a.text(), b.text()) for b in a.menu().actions() if b.menu() is not None]
    out["deep"] = deep
    # Settings: every link opens its page
    links = {}
    for name in SettingsDialog.ENTRIES + SettingsDialog.PAGES + list(SettingsDialog.ALIASES) + ["unknown"]:
        dlg = win.open_settings(name)
        yield 150
        links[name] = dlg.PAGES[dlg.stack.currentIndex()]
        dlg.close()
    out["links"] = links
    for act in ("act_protection_settings", "act_engines", "act_manage_ext"):
        getattr(win, act).trigger()
        yield 300
        dlg = ike._dialogs.get("settings")
        out[act] = dlg.PAGES[dlg.stack.currentIndex()] if dlg is not None else None
        dlg.close()
        yield 100
    dlg = win.open_dark_settings()
    yield 300
    out["dark_link"] = dlg.PAGES[dlg.stack.currentIndex()]
    dlg.close()
    # Settings: areas, rows and icons; the search finds what moved
    dlg = win.open_settings()
    yield 600
    from ike.dialogs import _NavDelegate
    out["areas"] = [dlg.nav.item(i).data(_NavDelegate.AREA) for i in range(dlg.nav.count())]
    out["icon"] = [dlg.nav.iconSize().width(), dlg.nav.iconSize().height()]
    out["rows"] = [dlg.nav.visualItemRect(dlg.nav.item(i)).height() for i in range(dlg.nav.count())]
    out["nav_scroll"] = dlg.nav.verticalScrollBar().maximum()          # the whole list in view
    found = {}
    for text in ("Installed translation models", "Filter lists", "Camera", "Do not let videos and sounds",
                 "Background depth", "Battery saver", "Privacy and security"):
        found[text] = sorted(dlg.find_options(text))
        yield 80
    out["found"] = found
    out["areas_searched"] = [dlg.nav.item(i).data(_NavDelegate.AREA) for i in range(dlg.nav.count())
                             if not dlg.nav.item(i).isHidden()]
    dlg.find_options("")
    # the extensions page: the real extensions' cards (1.1.48, the owner: no headings, only those)
    page = dlg.stack.widget(dlg.PAGES.index("extensions")).widget()
    from PyQt6.QtWidgets import QFrame
    cards =[(c.property("ext"), c.mapTo(page, c.rect().topLeft()).y()) for c in page.findChildren(QFrame)
             if c.objectName() == "ike_ext_card"]
    out["ext_cards"] = [k for k, _y in sorted(cards, key=lambda c: c[1])]
    # each card's icon and its bold name on one line (the owner, 1.1.30)
    from PyQt6.QtWidgets import QLabel
    dlg.show_page("extensions")
    yield 300
    off = {}
    for c in page.findChildren(QFrame):
        if c.objectName() == "ike_ext_card":
            pic = [x for x in c.findChildren(QLabel) if x.pixmap() is not None and not x.pixmap().isNull()][0]
            name = [x for x in c.findChildren(QLabel) if x.text()][0]
            off[c.property("ext")] = abs(pic.mapTo(c, pic.rect().center()).y()
                                         - name.mapTo(c, name.rect().center()).y())
    out["ext_aligned"] = off
    # applying without changing anything changes no setting
    before = json.dumps(ike.config.data, sort_keys=True, default=str)
    dlg.apply()
    yield 300
    after = json.dumps(ike.config.data, sort_keys=True, default=str)
    out["kept"] = before == after
    if not out["kept"]:
        b, a = json.loads(before), json.loads(after)
        out["changed"] = {k: [b.get(k), a.get(k)] for k in set(a) | set(b) if a.get(k) != b.get(k)}
    dlg.close()
    out["spec_titles"] = [t for t, _k, _e in menus.MENUBAR]
'''


def test_links_search_extensions_and_settings_kept(run_ike, tmp_path):
    out = run_ike("import json\n" + STEPS, env=screen(tmp_path, 1366, 768), timeout=180)
    cats = out["categories"]
    assert cats == ["Privacy and security", "Browsing and appearance", "Audio and video", "Productivity",
                    "System and resources"]
    assert out["by_category"] == {
        "Privacy and security": ["passwords", "consent", "containers"],
        "Browsing and appearance": ["dark", "split", "autoscroll", "middleclick", "weather"],     # (1.1.45)
        "Audio and video": ["videoads", "pip"],
        "Productivity": ["watcher", "translate", "commandbar", "userscripts"],
        "System and resources": ["resources", "plasma"]}
    assert out["ext_bar"] == out["by_category"] and out["ext_burger"] == out["by_category"]
    assert out["deep"] == [], out["deep"]
    links = out["links"]
    assert links["unknown"] == "general"
    assert links["components"] == links["userscripts"] == "extensions"
    assert links["translation"] == "language" and links["dark"] == "extensions" and links["desktop"] == "system"
    assert links["protection"] == "level"                  # 1.1.48: Protection opens on its first tab
    pages = ["general", "language", "appearance", "newtab", "search", "sites", "tabs", "level", "blocker",
             "privacy", "passwords", "permissions", "downloads", "updates", "system", "extensions"]
    assert [links[p] for p in pages] == pages
    assert out["act_protection_settings"] == "level" and out["act_engines"] == "search"
    assert out["act_manage_ext"] == "extensions" and out["dark_link"] == "extensions"
    areas = out["areas"]
    assert areas == ["Basics", None, "Appearance and browsing", None, None, None, None,
                     "Privacy and security", "System and extensions", None, None, None], areas
    assert out["icon"] == [28, 28]
    assert out["nav_scroll"] == 0, out["nav_scroll"]               # on a 1366 x 768 screen
    assert min(out["rows"]) >= 28 + 6, out["rows"]          # the icon never clipped (3 px around it)
    f = out["found"]
    assert "language" in f["Installed translation models"] and "blocker" in f["Filter lists"]
    assert "updates" not in f["Filter lists"]          # 1.1.45: the lists' update is with the lists
    assert "permissions" in f["Camera"] and f["Do not let videos and sounds"] == ["sites"]
    assert f["Background depth"] == ["extensions"] and f["Battery saver"] == ["system"]
    assert set(f["Privacy and security"]) >= {"level", "blocker", "privacy", "passwords", "permissions"}
    # (1.1.45: an extension with a page of Settings has its switch there, with its options; 1.1.48:
    # the page Extensions holds only the real ones)
    assert out["ext_cards"] == ["dark", "consent", "userscripts"]
    assert max(out["ext_aligned"].values()) <= 2, out["ext_aligned"]
    assert out["kept"], out.get("changed")
    assert out["spec_titles"] == ["&File", "&Edit", "T&abs", "&Page", "&View", "Hi&story", "&Bookmarks",
                                  "P&rivacy", "E&xtensions", "&Tools", "&Help"]


def test_every_extension_has_a_category():
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from ike import ikeextensions
    keys = [k for k, _n, _i in ikeextensions.CATEGORIES]
    assert all(e.category in keys for e in ikeextensions.EXTENSIONS)
    assert sum(len(x[3]) for x in ikeextensions.by_category()) == len(ikeextensions.EXTENSIONS)
