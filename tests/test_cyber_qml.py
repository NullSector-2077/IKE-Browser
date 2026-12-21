"""Cyber QML, the experimental interface (ike/qmltabs.py, ike/qml/, docs/cyber-qml/): its tabs drawn by Qt
Quick over the window's own tab list, chosen in Settings and back to the classic interface by itself; and
I.K.E. Cyber Icons, its set of icons, usable in both interfaces."""

import json
import re
from xml.etree import ElementTree

import pytest
from conftest import APP, screen

from ike.config import INTERFACE_CHOICES

CYBER = APP / "ike/resources/icons/sets/cyber"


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
# the interface of a run (its trial mark: tests/test_gpu_all.py, with the other trial marks)
# ----------------------------------------------------------------------
# a system without a working Qt Quick: importing its modules fails, or kills the process (half a Qt
# upgrade); sitecustomize runs before I.K.E.
NO_QUICK = """
import os
import sys


class NoQuick:
    def find_spec(self, name, path=None, target=None):
        if name.startswith(("PyQt6.QtQuick", "PyQt6.QtQml")):
            if WHEN == "crash":
                os._exit(134)
            raise ImportError("no Qt Quick here: " + name)


WHEN = %r
sys.meta_path.insert(0, NoQuick())
"""
INTERFACE = """
    def steps(ike, qapp, out):
        yield 600
        import sys
        w = ike.windows[0]
        out["interface"] = ike.interface
        out["chosen"] = ike.config["interface"]
        out["fell_back"] = ike.config["interface_fell_back"]
        out["strip"] = w.qml_tabs is not None
        out["quick"] = sorted(m for m in sys.modules if m.startswith(("PyQt6.QtQuick", "PyQt6.QtQml")))
        out["tabbar"] = w.tabbar.isVisible()
        from ike import cyberstyle
        out["cyber_drawn"] = cyberstyle.on()            # menus, lists and buttons as before
        out["refused"] = any(type(f).__name__ == "NoQuick" for f in sys.meta_path)
        told = []
        ike._desktop_notify = told.append
        ike._healthy()
        ike._healthy()
        out["told"] = [t for t in told if "classic interface" in t]
        dlg = w.open_settings("appearance")             # the choice, and its shape shown only with it
        yield 300
        out["shape_shown"] = [dlg.tab_shape.isVisibleTo(dlg)]
        dlg.interface.setCurrentIndex(dlg.interface.findData("cyber-qml"))
        dlg.tab_shape.setCurrentIndex(dlg.tab_shape.findData("chip"))
        out["shape_shown"].append(dlg.tab_shape.isVisibleTo(dlg))
        dlg.apply()
        out["saved"] = [ike.config["interface"], ike.config["qml_tab_shape"]]
        dlg.close()
"""


@pytest.mark.parametrize("chosen, broken, kept", [("classic", None, "classic"), ("cyber-qml", "refuse", "cyber-qml"),
                                                  ("cyber-qml", "crash", "classic")])
def test_the_classic_interface_loads_nothing_of_qt_quick(run_ike, tmp_path, chosen, broken, kept):
    """The default: the classic tabs, and not one module of Qt Quick in memory. Cyber QML chosen on a
    system whose Qt Quick cannot be imported: I.K.E. starts all the same, with the classic tabs, and the
    choice is kept for a later start. An import that kills the process: the next start is classic (the
    trial mark was written before the import), and says so once. In Settings, Appearance, the tabs' shape is
    shown only with Cyber QML chosen, and both are saved."""
    env = {}
    if broken:
        (tmp_path / "noquick").mkdir()
        (tmp_path / "noquick" / "sitecustomize.py").write_text(NO_QUICK % broken, "utf-8")
        env["PYTHONPATH"] = str(tmp_path / "noquick")
    if broken == "crash":
        with pytest.raises(AssertionError, match="without results"):
            run_ike(INTERFACE, settings={"interface": chosen}, env=env)
    out = run_ike(INTERFACE, settings={"interface": chosen}, env=env, keep_profile=broken == "crash")
    assert out == {**out, "interface": "classic", "chosen": kept, "strip": False, "quick": [], "tabbar": True,
                   "cyber_drawn": False}
    assert out["refused"] is bool(broken) and out["fell_back"] is (broken == "crash")
    assert len(out["told"]) == (broken == "crash")         # said once, not at every check
    assert out["shape_shown"] == [kept == "cyber-qml", True] and out["saved"] == ["cyber-qml", "chip"]


def test_a_window_whose_strip_cannot_be_made_keeps_the_classic_tabs(run_ike, tmp_path):
    """Cyber QML in use, and a window whose QML fails to load: that window has the classic tabs, and only
    that one; a private window has the strip as the others."""
    broken = tmp_path / "qml"
    broken.mkdir()
    (broken / "TabStrip.qml").write_text("import QtQuick\nItem { this is not QML }\n", "utf-8")
    out = run_ike("""
        def steps(ike, qapp, out):
            from ike import quickstrip
            yield 600
            private = ike.new_window(private=True)
            yield 400
            kept, quickstrip.QML_DIR = quickstrip.QML_DIR, __import__("pathlib").Path(%r)
            classic = ike.new_window()
            quickstrip.QML_DIR = kept
            yield 400
            out["first"] = ike.windows[0].qml_tabs is not None and not ike.windows[0].tabbar.isVisible()
            out["private"] = private.qml_tabs is not None and not private.tabbar.isVisible()
            out["classic"] = classic.qml_tabs is None and classic.tabbar.isVisible()
            classic.add_tab("data:text/html,<title>C</title>c")
            yield 600
            out["tabs"] = classic.tabbar.count()
    """ % str(broken), settings={"interface": "cyber-qml"})
    assert out["first"] and out["private"] and out["classic"] and out["tabs"] >= 2
    assert "Cyber QML's tabs could not be made here" in out["_stderr"]


def test_menus_lists_and_buttons_take_the_tabs_cut_corners(run_ike, tmp_path):
    """Cyber QML draws Qt's widgets as its tabs (ike/cyberstyle.py): the ☰ menu's panel with its corners cut at
    45 degrees (where a rounded panel is opaque, 3 px in from a corner, it is see-through) and an accent edge,
    a drop-down list beside its box (under it, or over it where the screen ends) on such a panel, its rows as tall as a menu's and their texts in from its
    edge, the dialog's default button edged in the accent, a text field with the keyboard on it too and Settings' chosen
    page outlined in it; only drawing, the same entries and rows. Only with a Cyber theme: "Follow the system" and
    Carbon draw them as before, at once, and I.K.E. Cyber cuts them again (the owner, 2026-12-21)."""
    out = run_ike("""
        from PyQt6.QtCore import QPoint
        from PyQt6.QtWidgets import QComboBox, QPushButton

        def hue(c):
            return c.blue() - c.red() > 60 and c.green() - c.red() > 40

        def steps(ike, qapp, out):
            from ike import uistyle
            win = ike.windows[0]
            yield 600
            menu = win.menu_btn.menu()
            menu.popup(win.mapToGlobal(QPoint(300, 60)))
            yield 400
            img, sh = menu.grab().toImage(), uistyle.IkeStyle.menu_shadow()
            out["menu"] = [qapp.style().own_menus(), img.pixelColor(sh + 3, sh + 3).alpha(),
                           hue(img.pixelColor(img.width() // 2, sh))]
            menu.hide()
            dlg = win.open_settings("appearance")
            yield 600
            box = dlg.interface
            box.showPopup()
            yield 400
            view = box.view()
            panel = view.window().grab().toImage()
            first = view.visualRect(view.model().index(0, 0))
            out["list"] = [view.property("ike_cyber_list"), hue(panel.pixelColor(panel.width() // 2, 0)),
                           not view.window().geometry().intersects(box.geometry().translated(   # its edge's pixel
                               box.mapToGlobal(QPoint(0, 0)) - box.pos()).adjusted(0, 2, 0, -2)),
                           first.height() >= uistyle.menu_row_height(view.fontMetrics()), view.model().rowCount()]
            box.hidePopup()
            ok = [b for b in dlg.findChildren(QPushButton) if b.isDefault() and b.isVisible()][0]
            pic = ok.grab().toImage()
            out["button"] = [hue(pic.pixelColor(pic.width() // 2, 0)), pic.pixelColor(0, 0) != pic.pixelColor(
                pic.width() // 2, pic.height() // 2)]
            dlg.search.setFocus()
            yield 200
            field = dlg.search.grab().toImage()
            nav = dlg.nav.viewport().grab().toImage()
            row = dlg.nav.visualItemRect(dlg.nav.currentItem())
            out["field"] = [hue(field.pixelColor(field.width() // 2, 0)), dlg.nav.property("ike_cyber_rows"),
                            hue(nav.pixelColor(row.center().x(), row.bottom()))]
            from ike import cyberstyle, themes
            for scheme in ("system", "theme:carbon", "theme:ike"):    # only a Cyber theme shows the look, at once
                ike.config["ui_scheme"] = scheme
                themes.apply(ike.config)
                yield 200
                menu.popup(win.mapToGlobal(QPoint(300, 60)))
                yield 400
                img = menu.grab().toImage()
                menu.hide()
                box.showPopup()
                yield 400
                panel = view.window().grab().toImage()
                box.hidePopup()
                yield 100
                out.setdefault("themes", []).append([cyberstyle.on(), img.pixelColor(sh + 3, sh + 3).alpha() < 60,
                                                     hue(img.pixelColor(img.width() // 2, sh)),
                                                     hue(panel.pixelColor(panel.width() // 2, 0))])
            dlg.close()
    """, settings={"interface": "cyber-qml", "ui_scheme": "theme:graphite"}, env=screen(tmp_path, 1400, 1000))
    own, corner, edge = out["menu"]
    assert own and edge and corner < 60, out["menu"]
    assert out["list"] == [True, True, True, True, 2], out["list"]
    assert out["button"] == [True, True], out["button"]
    assert out["field"] == [True, True, True], out["field"]
    # "Follow the system" and Carbon: menus and lists as the classic interface's; I.K.E. Cyber: cut again
    assert out["themes"] == [[False] * 4, [False, False, False, False], [True] * 4], out["themes"]


# ----------------------------------------------------------------------
# the strip
# ----------------------------------------------------------------------
STRIP = """
    def steps(ike, qapp, out):
        from PyQt6.QtCore import QPoint, QPointF, Qt
        from PyQt6.QtGui import QWheelEvent
        from PyQt6.QtQml import QQmlEngine, QQmlExpression
        from PyQt6.QtTest import QTest
        from ike import cybereffects
        yield 800
        w = ike.windows[0]
        s = w.qml_tabs
        L, R, M = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton
        rtl = qapp.layoutDirection() == Qt.LayoutDirection.RightToLeft
        on = -1 if rtl else 1                           # toward the end of the tabs, on screen
        out["rtl"] = rtl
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
        def qml(text):
            return QQmlExpression(QQmlEngine.contextForObject(s.rootObject()), s.rootObject(), text).evaluate()[0]
        def drawn():
            img = s.grabFramebuffer()
            return len({img.pixel(x, y) for x in range(0, img.width(), 3) for y in range(0, img.height(), 3)}) > 3
        def wheel(where, dy):
            qapp.sendEvent(s, QWheelEvent(QPointF(where), QPointF(s.mapToGlobal(where)), QPoint(), QPoint(0, dy),
                                          Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                          Qt.ScrollPhase.NoScrollPhase, False))
        def drag(start, by, steps=10):
            QTest.mousePress(s, L, pos=start)
            for step in range(1, steps + 1):
                QTest.mouseMove(s, start + QPoint(round(by.x() * step / steps), round(by.y() * step / steps)))
                yield 20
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
        last = s.tab_rect(2)                            # "+" right after the last tab, inside the strip
        plus = qml("Qt.rect(plus.x, plus.y, plus.width, plus.height)").toAlignedRect()
        out["plus_placed"] = s.rect().contains(plus) and (plus.right() < last.left() if rtl else plus.left() > last.right())
        QTest.mouseClick(s, L, pos=at(0))               # a click chooses
        yield 200
        out["chosen"] = w.views.index(w.current_view())
        out["current_after"] = column("current")
        QTest.mouseClick(s, R, pos=at(1))               # the tab's menu, the window's own
        yield 200
        QTest.mouseMove(s, at(2))                       # the mouse rests: the preview
        yield 900
        QTest.mouseMove(s, at(1))                       # a card showing: the next tab's comes at once
        yield 150
        out["followed"] = asked[-1] == ("preview", 1)
        wheel(at(0), -60)                               # half a notch: not yet
        yield 100
        out["half_notch"] = w.views.index(w.current_view())
        wheel(at(0), -60)
        yield 100
        out["notch"] = w.views.index(w.current_view())
        s.setFocus(Qt.FocusReason.TabFocusReason)
        forward = Qt.Key.Key_Left if rtl else Qt.Key.Key_Right
        QTest.keyClick(s, forward)
        QTest.keyClick(s, forward)                      # the last: the keys stop at the ends
        yield 100
        out["keys"] = w.views.index(w.current_view())
        before, rows_before = titles(), column("title")
        span = s.tab_rect(0).width()                    # a tab dragged to the end
        yield from drag(at(0), QPoint(on * 2 * span, 0))
        QTest.mouseRelease(s, L, pos=at(0) + QPoint(on * 2 * span, 0))
        yield 400
        out["dragged"] = titles() == before[1:] + before[:1]
        out["moved_rows"] = column("title") == rows_before[1:] + rows_before[:1]
        before = list(w.views)                          # a tab that comes during a drag ends it
        start = at(0)
        yield from drag(start, QPoint(on * span, 0), 4)
        out["dragging"] = qml("dragRow") == 0
        w.add_tab("about:blank", background=True, lazy=True, title="C")
        yield 100
        out["drag_ended"] = qml("dragRow") == -1 and qml("dragShift") == 0
        QTest.mouseRelease(s, L, pos=start + QPoint(on * span, 0))
        yield 300
        out["not_moved"] = w.views[:3] == before
        w.close_tab(w.views[3])
        yield 200
        start = at(1)                                   # a tab pulled out of the strip
        yield from drag(start, QPoint(0, 150), 5)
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
        room = QPoint(4 if rtl else s.width() - 4, s.height() // 2)
        QTest.mouseDClick(s.quickWindow(), L, pos=room)
        yield 400
        out["after_room"] = len(w.views), rows.rowCount()
        last = s.tab_rect(rows.rowCount() - 1)
        QTest.mouseClick(s, L, pos=QPoint(last.left() - 20 if rtl else last.right() + 20, s.height() // 2))
        yield 400
        out["after_plus"] = len(w.views), rows.rowCount()
        out["words"] = s.bridge.words["New tab"]
        # a page's title is shown as written, never read as markup
        w.add_tab('data:text/html,<title><b>bold</b><img%20src="http://127.0.0.1:9/x"></title>')
        yield 1200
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
        anchor, area = cybereffects._tab(w, 0)          # Cyber effects play on the strip's own tab
        out["effect_on_strip"] = anchor is s and area.width() > 20 and s.tab_rect(99).isEmpty()
        w.group_add(w.views[0], "G")                    # a group folded: its second tab narrows to nothing
        w.group_add(w.views[1], "G")
        w.group_toggle("G")
        yield 600
        out["folded"] = s.tab_rect(1).isEmpty() and not s.tab_rect(2).isEmpty()
        w.group_toggle("G")
        yield 600
        out["unfolded"] = s.tab_rect(1).width() > 20
        # more tabs than fit: arrows scroll them, and the current one comes back in sight when the strip narrows
        for n in range(14):
            w.add_tab("about:blank", background=True, lazy=True, title="T%d" % n)
        w.set_current(w.views[-1])
        yield 500
        current = w.views.index(w.current_view())
        out["crowded"] = qml("crowded && arrows.visible")
        out["current_in_sight"] = s.rect().contains(s.tab_rect(current))
        back = qml("(function () { const b = arrows.children.filter(c => c.modelData === -1)[0];"
                   " return b.mapToItem(root, b.width / 2, b.height / 2) })()").toPoint()
        scrolled = qml("list.contentX")
        QTest.mouseClick(s, L, pos=back)
        QTest.mouseClick(s, L, pos=back)
        yield 300
        out["arrow_scrolled"] = (qml("list.contentX") != scrolled and qml("rows.currentRow") == current
                                 and not s.rect().contains(s.tab_rect(current)))
        w.resize(w.width() - 120, w.height())
        yield 400

        out["back_in_sight"] = s.rect().contains(s.tab_rect(current))
        # down the side, more tabs than fit: the list scrolls by the wheel, a tab is still dragged in it
        ike.config["tabs_position"] = "vertical"
        ike.config["vtabs_icons_only"] = True
        w.apply_layout()
        w.resize(w.width(), 420)
        yield 400
        out["vertical"] = s.vertical and s.parent() is w.vtab_panel and s.rootObject().property("vertical")
        out["drawn_down"] = drawn()
        out["icons_only"] = s.look.iconsOnly
        wheel(QPoint(s.width() // 2, s.height() // 2), -240)
        for _ in range(30):                             # a press while the list still moves only stops it
            yield 100
            if not qml("list.moving"):
                break
        out["side_scrolled"] = qml("list.contentY") > 0
        head = qml("root.rowHeight")
        seen = [r for r in range(rows.rowCount()) if s.tab_rect(r).top() > 1.5 * head
                and s.tab_rect(r).bottom() < s.height() - 3 * head]
        row = seen[0]
        moving, start = w.views[row], at(row)
        yield from drag(start, QPoint(0, round(2 * head)))
        QTest.mouseRelease(s, L, pos=start + QPoint(0, round(2 * head)))
        yield 400
        out["side_dragged"] = w.views.index(moving) == row + 2
        out["shape"] = s.rootObject().property("look").shape
        out["quick"] = any(m.startswith("PyQt6.QtQuick") for m in __import__("sys").modules)
"""


@pytest.mark.parametrize("shape, language", [(shape, "it") for shape in INTERFACE_CHOICES["qml_tab_shape"]]
                         + [("facet", "ar")])
def test_the_strip_shows_the_window_s_tabs_and_asks_the_window_for_everything(run_ike, shape, language):
    """Real clicks, wheel, keys and drags on the strip, in each shape and in a right-to-left language: every
    action goes to the window's own methods (the menu, the preview, tearing off and taking a tab patched to
    say they were asked)."""
    out = run_ike(STRIP, settings={"interface": "cyber-qml", "language": language, "qml_tab_shape": shape})
    words = json.loads((APP / "ike/resources/lang" / (language + ".json")).read_text("utf-8"))["strings"]
    assert out["rtl"] is (language == "ar")
    assert out["interface"] == "cyber-qml" and out["failed"] == "" and out["classic_hidden"]
    assert len(out["titles"]) == 3 and out["titles"][1:] == ["A", "B"] and out["pictures"] and out["drawn"]
    assert out["plus_placed"]
    assert out["current"] == [False, False, True]               # the last one opened is in front
    assert out["chosen"] == 0 and out["current_after"] == [True, False, False]
    assert out["half_notch"] == 0 and out["notch"] == 1 and out["keys"] == 2
    assert out["dragged"] and out["moved_rows"]
    assert out["dragging"] and out["drag_ended"] and out["not_moved"]
    assert ["menu", 1] in out["asked"] and ["preview", 2] in out["asked"] and out["followed"]
    assert [a for a in out["asked"] if a[0] == "tear"] == [["tear", 1]]
    assert [a for a in out["asked"] if a[0] == "take"] == [["take", "key"]]
    assert out["muted"] is True
    assert out["after_close"] == [2, 2] and out["after_room"] == [3, 3] and out["after_plus"] == [4, 4]
    assert out["words"] == words["New tab"]                     # I.K.E.'s own language packs
    assert out["markup"] == [['<b>bold</b><img src="http://127.0.0.1:9/x">', True]]   # shown as plain text
    assert out["effect_on_strip"] and out["folded"] and out["unfolded"]
    assert out["crowded"] and out["current_in_sight"] and out["arrow_scrolled"] and out["back_in_sight"]
    assert out["vertical"] and out["drawn_down"] and out["icons_only"] is True
    assert out["side_scrolled"] and out["side_dragged"]
    assert out["shape"] == shape and out["quick"]


# QML that asks the network for a picture and with a request of its own (%(far)s: a listening socket)
PROBE = """
import QtQuick
Item {
    property string asked: ""
    property int picture: remote.status
    property int own: icon.status
    Image { id: remote; source: "%(far)sx.png" }
    Image { id: icon; source: "image://ike-icon/1/tab-new" }
    Component.onCompleted: {
        const r = new XMLHttpRequest()
        r.onreadystatechange = () => { if (r.readyState === XMLHttpRequest.DONE) asked = "status " + r.status }
        r.open("GET", "%(far)sy")
        r.send()
    }
}
"""


def test_the_qml_engine_reaches_nothing_on_the_network(run_ike):
    """Nothing in Cyber QML's engine reaches the network, whatever asks: a picture of a remote address and a
    request made from QML (XMLHttpRequest) both get nothing, and a listening socket is never reached; the
    engine's own pictures still load."""
    out = run_ike("""
        def steps(ike, qapp, out):
            import pathlib
            import socket
            import tempfile
            from PyQt6.QtCore import QUrl
            from PyQt6.QtQml import QQmlComponent
            from ike import quickstrip
            yield 600
            server = socket.socket()
            server.bind(("127.0.0.1", 0))
            server.listen(4)
            server.setblocking(False)
            far = "http://127.0.0.1:%%d/" %% server.getsockname()[1]
            folder = pathlib.Path(tempfile.mkdtemp())
            (folder / "Probe.qml").write_text(%r %% {"far": far}, "utf-8")
            # loaded the way Qt Quick loads (its own thread, which calls back into Python: never waited for here)
            probe = QQmlComponent(quickstrip.engine(), QUrl.fromLocalFile(str(folder / "Probe.qml")),
                                  QQmlComponent.CompilationMode.Asynchronous)
            while probe.isLoading():
                yield 50
            item = probe.create()
            out["errors"] = [e.toString() for e in probe.errors()]
            yield 2500
            try:
                server.accept()
                out["reached"] = True
            except BlockingIOError:
                out["reached"] = False
            out["asked"] = item.property("asked")
            out["picture"], out["own"] = item.property("picture"), item.property("own")
            local = quickstrip.engine().local_only
            out["remote"] = [local.intercept(QUrl(u), 0).isEmpty() for u in (far, "https://x/y.qml")]
            out["local"] = not local.intercept(QUrl.fromLocalFile("/x.qml"), 0).isEmpty()
    """ % PROBE, settings={"interface": "cyber-qml"})
    assert out["errors"] == [] and out["reached"] is False
    assert out["asked"] == "status 0"                    # the request got nothing at all
    assert out["picture"] in (0, 3) and out["own"] == 1  # Image.Null or Image.Error; Image.Ready
    assert out["remote"] == [True, True] and out["local"]
