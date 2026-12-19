"""Cyber QML, the experimental interface (ike/qmltabs.py, ike/qml/, docs/cyber-qml/): its tabs drawn by Qt
Quick over the window's own tab list, chosen in Settings and back to the classic interface by itself; and
I.K.E. Cyber Icons, its set of icons, usable in both interfaces."""

import re
from xml.etree import ElementTree

import pytest
from conftest import APP

from ike import app, qmltabs

CYBER = APP / "ike/resources/icons/sets/cyber"
GONE = "999999999 1\n"       # the trial mark of an I.K.E. that runs no more


class Cfg(dict):
    saved = 0

    def save(self):
        self.saved += 1


# ----------------------------------------------------------------------
# I.K.E. Cyber Icons
# ----------------------------------------------------------------------
def test_cyber_icons_keep_their_drawing_rules():
    """One grid, one stroke, the interface's colour only (light, dark and high contrast themes paint them),
    soft joins with a sharp point only where one is meant (an arrow's tip), nothing that glows, nothing that
    reaches out, nothing to run (docs/cyber-qml/ICONS.md)."""
    files = sorted(CYBER.glob("*.svg"))
    assert len(files) >= 77
    svg = "{http://www.w3.org/2000/svg}"
    for path in files:
        text = path.read_text("utf-8")
        assert not re.search(r"filter|Gradient|<image|href|<text|<style|<script|opacity|url\(", text), path.name
        root = ElementTree.fromstring(text)
        assert root.tag == svg + "svg" and root.get("viewBox") == "0 0 24 24", path.name
        assert root.get("stroke") == "currentColor" and root.get("stroke-width") == "1.5", path.name
        assert root.get("stroke-linecap") == "butt" and root.get("stroke-linejoin") == "round", path.name
        assert root.get("fill") == "none", path.name
        for el in root:
            assert el.tag == svg + "path", (path.name, el.tag)
            assert set(el.keys()) <= {"d", "fill", "stroke", "stroke-linejoin", "transform"}, (path.name, el.keys())
            assert el.get("fill") in (None, "currentColor") and el.get("stroke") in (None, "none"), path.name
            assert el.get("stroke-linejoin") in (None, "miter"), path.name
            assert re.fullmatch(r"rotate\([-\d. ]+\)", el.get("transform", "rotate(0)")), path.name


def test_cyber_icons_cover_every_icon_the_browser_asks_for(run_ike):
    """Chosen, every icon of the window, its menus and Settings comes from the set: no other set's, no
    theme's, none of Qt's (icons.seen says where each came from)."""
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            from PyQt6.QtWidgets import QMenu
            from ike import icons
            w = ike.windows[0]
            for m in w.findChildren(QMenu):
                m.aboutToShow.emit()
            yield 200
            dlg = ike.show_settings(w)
            yield 500
            dlg.close()
            out["seen"] = {"|".join(k): v for k, v in icons.seen.items()}
            out["offered"] = [dlg.icon_theme.itemData(i) for i in range(dlg.icon_theme.count())]
    """, settings={"icon_theme": "set:cyber"})
    assert "set:cyber" in out["offered"]
    assert len(out["seen"]) > 100
    elsewhere = {k: v for k, v in out["seen"].items() if v[0] != "set"}
    assert not elsewhere, elsewhere


# ----------------------------------------------------------------------
# the interface of a run
# ----------------------------------------------------------------------
def test_the_interface_of_a_run_and_its_safety_net(tmp_path, monkeypatch):
    trial = tmp_path / app.QML_TRIAL
    cfg = Cfg(interface="classic", interface_fell_back=False)
    assert app.interface_of_run(cfg, tmp_path) == "classic" and not trial.exists()
    cfg["interface"] = "cyber-qml"
    assert app.interface_of_run(cfg, tmp_path) == "cyber-qml" and trial.exists()
    app._gpu_trial_done(tmp_path)                      # a normal exit takes the mark away
    assert not trial.exists()
    # the last run with it did not close normally: the classic interface, said once at the next start
    trial.write_text(GONE)
    assert app.interface_of_run(cfg, tmp_path) == "classic"
    assert cfg["interface"] == "classic" and cfg["interface_fell_back"] is True and cfg.saved == 1
    assert not trial.exists()
    # without Qt Quick (a system without it): the classic interface, the choice kept for later
    cfg["interface"] = "cyber-qml"
    monkeypatch.setattr(qmltabs, "available", lambda: False)
    assert app.interface_of_run(cfg, tmp_path) == "classic" and cfg["interface"] == "cyber-qml"
    assert not trial.exists()


def test_the_classic_interface_loads_nothing_of_qt_quick(run_ike):
    """The default: the classic tabs, and not one module of Qt Quick in memory."""
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            import sys
            w = ike.windows[0]
            out["interface"] = ike.interface
            out["strip"] = w.qml_tabs is not None
            out["quick"] = sorted(m for m in sys.modules if m.startswith(("PyQt6.QtQuick", "PyQt6.QtQml")))
            out["tabbar"] = w.tabbar.isVisible()
    """)
    assert out == {**out, "interface": "classic", "strip": False, "quick": [], "tabbar": True}


# ----------------------------------------------------------------------
# the strip
# ----------------------------------------------------------------------
STRIP = """
    def steps(ike, qapp, out):
        yield 800
        w = ike.windows[0]
        s = w.qml_tabs
        out["interface"] = ike.interface
        out["failed"] = s.failed()
        out["classic_hidden"] = not w.tabbar.isVisible() and not w.vtabs.isVisible()
        for u in ("data:text/html,<title>A</title>a", "data:text/html,<title>B</title>b"):
            w.add_tab(u)
        yield 1500
        rows, role = s.rows, s.rows.role_of
        def column(name):
            return [rows.data(rows.index(i, 0), role[name]) for i in range(rows.rowCount())]
        out["titles"] = column("title")
        out["current"] = column("current")
        out["pictures"] = all(p.startswith("image://ike-tab/") for p in column("picture"))
        b = s.bridge
        b.choose(0)                                     # what a click on a tab asks
        yield 100
        out["chosen"] = w.views.index(w.current_view())
        out["current_after"] = column("current")
        b.move(0, 2)                                    # a tab dragged to the end
        yield 300
        out["moved"] = [v.title() for v in w.views]
        out["moved_rows"] = column("title")
        b.mute(1)
        yield 100
        out["muted"] = w.views[1].page().isAudioMuted()
        b.close(1)
        b.close(99)                                     # a row that is not there: nothing
        yield 300
        out["after_close"] = len(w.views), rows.rowCount()
        b.newTab()
        yield 300
        out["after_new"] = len(w.views), rows.rowCount()
        out["words"] = s.bridge.words["New tab"]
        from ike import cybereffects
        anchor, area = cybereffects._tab(w, 0)          # Cyber effects play on the strip's own tab
        out["effect_on_strip"] = anchor is s and area.width() > 20 and s.tab_rect(99).isEmpty()
        w.vtabs.setRowHidden(1, True)                   # a folded group's tab narrows to nothing
        s.refresh()
        yield 600
        out["folded"] = s.tab_rect(1).isEmpty() and not s.tab_rect(2).isEmpty()
        w.vtabs.setRowHidden(1, False)
        s.refresh()
        yield 600
        out["unfolded"] = s.tab_rect(1).width() > 20
        ike.config["tabs_position"] = "vertical"
        ike.config["vtabs_icons_only"] = True
        w.apply_layout()
        yield 300
        out["vertical"] = s.vertical and s.parent() is w.vtab_panel and s.rootObject().property("vertical")
        out["icons_only"] = s.look.iconsOnly
        ike.config["cyber_tab_shape"] = "chip"
        s.restyle()
        out["shape"] = s.rootObject().property("look").shape
        out["quick"] = any(m.startswith("PyQt6.QtQuick") for m in __import__("sys").modules)
"""


def test_the_strip_shows_the_window_s_tabs_and_asks_the_window_for_everything(run_ike):
    out = run_ike(STRIP, settings={"interface": "cyber-qml", "language": "it"})
    assert out["interface"] == "cyber-qml" and out["failed"] == "" and out["classic_hidden"]
    assert len(out["titles"]) == 3 and out["titles"][1:] == ["A", "B"] and out["pictures"]
    assert out["current"] == [False, False, True]               # the last one opened is in front
    assert out["chosen"] == 0 and out["current_after"] == [True, False, False]
    assert out["moved"][:2] == ["A", "B"] and out["moved_rows"] == out["titles"][1:] + out["titles"][:1]
    assert out["muted"] is True
    assert out["after_close"] == [2, 2] and out["after_new"] == [3, 3]
    assert out["words"] == "Nuova scheda"                       # I.K.E.'s own language packs
    assert out["effect_on_strip"] and out["folded"] and out["unfolded"]
    assert out["vertical"] and out["icons_only"] is True and out["shape"] == "chip" and out["quick"]


@pytest.mark.parametrize("shape", qmltabs.SHAPES)
def test_each_shape_draws_across_and_down_the_side(run_ike, shape):
    """The three geometries load and draw tabs in both places (a picture of the strip that is not empty)."""
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 900
            w = ike.windows[0]
            s = w.qml_tabs
            def drawn():
                img = s.grabFramebuffer()
                return img.width() > 0 and len({img.pixel(x, img.height() // 2) for x in range(0, img.width(), 3)}) > 3
            out["across"] = drawn()
            ike.config["tabs_position"] = "vertical"
            w.apply_layout()
            yield 300
            out["down"] = s.vertical and s.failed() == ""
    """, settings={"interface": "cyber-qml", "cyber_tab_shape": shape})
    assert out["across"] and out["down"]


def test_a_theme_s_colour_of_lines_paints_the_icons():
    """Cyber graphite (the owner, 2026-12-19: dark grey, the lines in cyber azure): a theme may give the
    one-colour icons their own colour of lines, a user's theme too (ThemeEditor); without one, or with the
    text's, the icons keep the palette's text colour, and a disabled icon stays dimmed."""
    from PyQt6.QtCore import QSize
    from PyQt6.QtGui import QGuiApplication, QIcon, QPalette
    from PyQt6.QtWidgets import QApplication

    from ike import dialogs, icons, themes
    qapp = QApplication.instance() or QApplication([])                 # noqa: F841 (kept alive)
    graphite = themes.BUILTIN["graphite"]
    assert themes.lines(graphite) == graphite["lines"] and dialogs.ThemeEditor.LABELS[-1][0] == themes.LINES
    plain = {k: graphite[k] for k in themes.COLOURS}
    assert themes.lines(plain) is None and themes.lines({**plain, "lines": plain["text"].upper()}) is None
    assert themes.lines({**plain, "lines": "not a colour"}) is None

    def drawn(mode):
        img = icons.bundled("go-home", "cyber").pixmap(QSize(24, 24), mode).toImage()
        return {img.pixelColor(x, y).name() for x in range(24) for y in range(24) if img.pixelColor(x, y).alpha() == 255}

    text = QGuiApplication.palette().color(QPalette.ColorGroup.Active, QPalette.ColorRole.ButtonText).name()
    try:
        icons.set_lines(graphite["lines"])
        assert drawn(QIcon.Mode.Normal) == {graphite["lines"]} and icons.lines_colour().name() == graphite["lines"]
        assert graphite["lines"] not in drawn(QIcon.Mode.Disabled)
    finally:
        icons.set_lines(None)
    assert drawn(QIcon.Mode.Normal) == {text} and icons.lines_colour() is None
