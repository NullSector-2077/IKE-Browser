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


# ----------------------------------------------------------------------
# the interface of a run
# ----------------------------------------------------------------------
def test_the_interface_of_a_run_and_its_safety_net(tmp_path):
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


# a system without a working Qt Quick: its modules cannot be imported (sitecustomize runs before I.K.E.)
NO_QUICK = """
import sys


class NoQuick:
    def find_spec(self, name, path=None, target=None):
        if name.startswith(("PyQt6.QtQuick", "PyQt6.QtQml")):
            raise ImportError("no Qt Quick here: " + name)


sys.meta_path.insert(0, NoQuick())
"""


@pytest.mark.parametrize("chosen, refused", [("classic", False), ("cyber-qml", True)])
def test_the_classic_interface_loads_nothing_of_qt_quick(run_ike, tmp_path, chosen, refused):
    """The default: the classic tabs, and not one module of Qt Quick in memory. Cyber QML chosen on a
    system whose Qt Quick cannot be imported: I.K.E. starts all the same, with the classic tabs, and the
    choice is kept for a later start."""
    env = {}
    if refused:
        (tmp_path / "noquick").mkdir()
        (tmp_path / "noquick" / "sitecustomize.py").write_text(NO_QUICK, "utf-8")
        env["PYTHONPATH"] = str(tmp_path / "noquick")
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            import sys
            w = ike.windows[0]
            out["interface"] = ike.interface
            out["chosen"] = ike.config["interface"]
            out["strip"] = w.qml_tabs is not None
            out["quick"] = sorted(m for m in sys.modules if m.startswith(("PyQt6.QtQuick", "PyQt6.QtQml")))
            out["tabbar"] = w.tabbar.isVisible()
            out["refused"] = any(type(f).__name__ == "NoQuick" for f in sys.meta_path)
    """, settings={"interface": chosen}, env=env)
    assert out == {**out, "interface": "classic", "chosen": chosen, "strip": False, "quick": [], "tabbar": True}
    assert out["refused"] is refused


# ----------------------------------------------------------------------
# the strip
# ----------------------------------------------------------------------
STRIP = """
    def steps(ike, qapp, out):
        from PyQt6.QtCore import QPoint, QPointF, Qt, QUrl
        from PyQt6.QtGui import QWheelEvent
        from PyQt6.QtTest import QTest
        from ike import cybereffects, quickstrip
        yield 800
        w = ike.windows[0]
        s = w.qml_tabs
        L, R, M = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton
        out["interface"] = ike.interface
        out["failed"] = s.failed()
        out["classic_hidden"] = not w.tabbar.isVisible() and not w.vtabs.isVisible()
        for u in ("data:text/html,<title>A</title>a", "data:text/html,<title>B</title>b"):
            w.add_tab(u)
        yield 1500
        rows, role = s.rows, s.rows.role_of
        def column(name):
            return [rows.data(rows.index(i, 0), role[name]) for i in range(rows.rowCount())]
        def titles():
            return [v.title() for v in w.views]
        def at(row):
            return s.tab_rect(row).center()
        def drawn():
            img = s.grabFramebuffer()
            return len({img.pixel(x, y) for x in range(0, img.width(), 3) for y in range(0, img.height(), 3)}) > 3
        asked = []                                      # what the strip asked of the window's own methods
        w._tab_menu = lambda row, where: asked.append(("menu", row))
        w._tear_off = lambda row: asked.append(("tear", row))
        w._take_tab = lambda key: asked.append(("take", key))
        shown = w._preview_at
        w._preview_at = lambda row, where, again=True: asked.append(("preview", row)) if row >= 0 else shown(row, where)
        out["titles"] = column("title")
        out["current"] = column("current")
        out["pictures"] = all(p.startswith("image://ike-tab/") for p in column("picture"))
        out["drawn"] = drawn()
        QTest.mouseClick(s, L, pos=at(0))               # a click chooses
        yield 200
        out["chosen"] = w.views.index(w.current_view())
        out["current_after"] = column("current")
        QTest.mouseClick(s, R, pos=at(1))               # the tab's menu, the window's own
        yield 200
        QTest.mouseMove(s, at(2))                       # the mouse rests: the preview
        yield 900
        def wheel(dy):
            qapp.sendEvent(s, QWheelEvent(QPointF(at(0)), QPointF(s.mapToGlobal(at(0))), QPoint(), QPoint(0, dy),
                                          Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                          Qt.ScrollPhase.NoScrollPhase, False))
        wheel(-60)                                      # half a notch: not yet
        yield 100
        out["half_notch"] = w.views.index(w.current_view())
        wheel(-60)
        yield 100
        out["notch"] = w.views.index(w.current_view())
        s.setFocus(Qt.FocusReason.TabFocusReason)
        QTest.keyClick(s, Qt.Key.Key_Right)
        QTest.keyClick(s, Qt.Key.Key_Right)             # the last: the keys stop at the ends
        yield 100
        out["keys"] = w.views.index(w.current_view())
        before, rows_before = titles(), column("title")
        start, span = at(0), s.tab_rect(0).width()      # a tab dragged to the end
        QTest.mousePress(s, L, pos=start)
        for step in range(1, 11):
            QTest.mouseMove(s, start + QPoint(round(2 * span * step / 10), 0))
            yield 20
        QTest.mouseRelease(s, L, pos=start + QPoint(2 * span, 0))
        yield 400
        out["dragged"] = titles() == before[1:] + before[:1]
        out["moved_rows"] = column("title") == rows_before[1:] + rows_before[:1]
        start = at(1)                                   # a tab pulled out of the strip
        QTest.mousePress(s, L, pos=start)
        for step in range(1, 6):
            QTest.mouseMove(s, start + QPoint(0, 30 * step))
            yield 20
        QTest.mouseRelease(s, L, pos=start + QPoint(0, 150))
        yield 200
        s.bridge.take("k" * 64)                         # a key no window gives: refused here
        s.bridge.take("key")
        out["asked"] = [list(a) for a in asked]
        w.views[1].page().setAudioMuted(False)
        s.bridge.mute(1)
        yield 100
        out["muted"] = w.views[1].page().isAudioMuted()
        QTest.mouseClick(s, M, pos=at(1))               # the middle button closes
        s.bridge.close(99)                              # a row that is not there: nothing
        yield 400
        out["after_close"] = len(w.views), rows.rowCount()
        # two clicks on the empty room: one new tab (to the scene's window: QTest's clicks on a widget are
        # spaced too far apart for Qt Quick to count two)
        QTest.mouseDClick(s.quickWindow(), L, pos=QPoint(s.width() - 4, s.height() // 2))
        yield 400
        out["after_room"] = len(w.views), rows.rowCount()
        QTest.mouseClick(s, L, pos=s.tab_rect(rows.rowCount() - 1).topRight() + QPoint(20, s.height() // 2))
        yield 400
        out["after_plus"] = len(w.views), rows.rowCount()
        out["words"] = s.bridge.words["New tab"]
        # a page's title is shown as written, never read as markup, and the engine loads nothing remote
        w.add_tab('data:text/html,<title><b>bold</b><img%20src="http://127.0.0.1:9/x"></title>')
        yield 1200
        from PyQt6.QtQml import QQmlEngine, QQmlExpression
        def texts(item):
            found = []
            if item.metaObject().className() == "QQuickText":
                plain = QQmlExpression(QQmlEngine.contextForObject(s.rootObject()), item,
                                       "textFormat === Text.PlainText").evaluate()[0]
                found.append((item.property("text"), plain))
            for child in item.childItems():
                found += texts(child)
            return found
        out["markup"] = [list(t) for t in texts(s.rootObject()) if "bold" in str(t[0])]
        local = quickstrip.engine().local_only
        out["remote"] = [local.intercept(QUrl(u), 0).isEmpty() for u in ("http://127.0.0.1:9/x", "https://x/y.qml")]
        out["local"] = not local.intercept(QUrl.fromLocalFile("/x.qml"), 0).isEmpty()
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
        out["drawn_down"] = drawn()
        out["icons_only"] = s.look.iconsOnly
        out["shape"] = s.rootObject().property("look").shape
        out["quick"] = any(m.startswith("PyQt6.QtQuick") for m in __import__("sys").modules)
"""


@pytest.mark.parametrize("shape", qmltabs.SHAPES)
def test_the_strip_shows_the_window_s_tabs_and_asks_the_window_for_everything(run_ike, shape):
    """Real clicks, wheel, keys and drags on the strip, in each shape: every action goes to the window's
    own methods (the menu, the preview, tearing off and taking a tab patched to say they were asked)."""
    out = run_ike(STRIP, settings={"interface": "cyber-qml", "language": "it", "cyber_tab_shape": shape})
    assert out["interface"] == "cyber-qml" and out["failed"] == "" and out["classic_hidden"]
    assert len(out["titles"]) == 3 and out["titles"][1:] == ["A", "B"] and out["pictures"] and out["drawn"]
    assert out["current"] == [False, False, True]               # the last one opened is in front
    assert out["chosen"] == 0 and out["current_after"] == [True, False, False]
    assert out["half_notch"] == 0 and out["notch"] == 1 and out["keys"] == 2
    assert out["dragged"] and out["moved_rows"]
    assert ["menu", 1] in out["asked"] and ["preview", 2] in out["asked"]
    assert [a for a in out["asked"] if a[0] == "tear"] == [["tear", 1]]
    assert [a for a in out["asked"] if a[0] == "take"] == [["take", "key"]]
    assert out["muted"] is True
    assert out["after_close"] == [2, 2] and out["after_room"] == [3, 3] and out["after_plus"] == [4, 4]
    assert out["words"] == "Nuova scheda"                       # I.K.E.'s own language packs
    assert out["markup"] == [['<b>bold</b><img src="http://127.0.0.1:9/x">', True]]   # shown as plain text
    assert out["remote"] == [True, True] and out["local"]
    assert out["effect_on_strip"] and out["folded"] and out["unfolded"]
    assert out["vertical"] and out["drawn_down"] and out["icons_only"] is True and out["shape"] == shape
    assert out["quick"]
