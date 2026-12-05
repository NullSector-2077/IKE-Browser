"""The bar that stayed at the bottom of the window (1.1.44, a fault seen in use).

A long press on a toolbar button readies it to be moved and says so in the status bar,
which is hidden the rest of the time. The bar was hidden again only if it still showed
that hint: a status tip (the mouse over a menu entry) takes the hint's place, and the bar
then stayed, empty, until I.K.E. was closed. Screenshot, Print and Send open their menu at
the press, so holding one of them for a moment was enough. Now the bar goes with the hint
whatever it says, it is never left showing nothing, a button whose press opens a menu is
not readied, and a press whose release went elsewhere ends.
"""

from test_toolbar import HELPERS

HINT = r'''
from PyQt6.QtGui import QStatusTipEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QMenu, QToolButton
from ike.toolbar import _opens_menu

def bar(win):
    """Whether the status bar is seen, and what it then says (hidden, it may hold the
    status tip of whatever is under the mouse: nobody sees it)."""
    status = win.statusBar()
    return [status.isVisible(), status.currentMessage() if status.isVisible() else ""]

def tip(win, text):
    QCoreApplication.sendEvent(win, QStatusTipEvent(text))

def steps(ike, qapp, out):
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 800)
    yield 600
    mover = win.toolbar_mover
    win.act_tb_split.triggered.disconnect()
    b = button(win, "split")
    out["start"] = bar(win)

    # 1. the hint, then the mouse over a menu entry and off it, then the release
    ev(b, QEvent.Type.MouseButtonPress, centre(b), LEFT_BTN, LEFT_BTN)
    yield 900
    hint = win.statusBar().currentMessage()
    out["hint"] = [mover._armed] + bar(win)
    tip(win, "What this entry does")
    out["tip_over_hint"] = bar(win)
    tip(win, "")
    out["hint_back"] = bar(win) == [True, hint]
    ev(b, QEvent.Type.MouseButtonRelease, centre(b), LEFT_BTN, NO_BTN)
    yield 100
    out["released"] = [mover._armed] + bar(win)

    # 2. released while the bar shows something else: it goes all the same
    ev(b, QEvent.Type.MouseButtonPress, centre(b), LEFT_BTN, LEFT_BTN)
    yield 900
    tip(win, "What this entry does")
    ev(b, QEvent.Type.MouseButtonRelease, centre(b), LEFT_BTN, NO_BTN)
    yield 100
    out["released_over_tip"] = [mover._armed] + bar(win)
    tip(win, "")
    out["tip_gone"] = bar(win)

    # 3. the release never comes (another window took the keyboard): the press ends
    ev(b, QEvent.Type.MouseButtonPress, centre(b), LEFT_BTN, LEFT_BTN)
    yield 900
    armed = mover._armed
    qapp.focusWindowChanged.emit(None)
    yield 50
    out["press_lost"] = [armed, mover._armed, mover._timer.isActive()] + bar(win)
    # ... and before the long press is over too
    ev(b, QEvent.Type.MouseButtonPress, centre(b), LEFT_BTN, LEFT_BTN)
    yield 200
    qapp.focusWindowChanged.emit(None)
    yield 900
    out["press_lost_early"] = [mover._armed] + bar(win)
    ev(b, QEvent.Type.MouseButtonRelease, centre(b), LEFT_BTN, NO_BTN)
    yield 100

    # 4. a menu is open when the long press would begin: nothing is readied
    menu = QMenu(win)
    menu.addAction("An entry")
    menu.popup(win.mapToGlobal(QPoint(300, 300)))
    yield 200
    ev(b, QEvent.Type.MouseButtonPress, centre(b), LEFT_BTN, LEFT_BTN)
    yield 900
    out["menu_open"] = [QApplication.activePopupWidget() is menu, mover._armed] + bar(win)
    ev(b, QEvent.Type.MouseButtonRelease, centre(b), LEFT_BTN, NO_BTN)
    close_menus()
    yield 100

    # 5. the buttons whose press opens a menu, with the mouse as a person holds it
    out["opens_menu"] = sorted(k for k, _a, _x in win._nav_items
                               if button(win, k) is not None and _opens_menu(button(win, k)))
    out["fixed_open_menu"] = [_opens_menu(win.menu_btn), _opens_menu(win.more_btn),
                              _opens_menu(win.nav.widgetForAction(win.act_reload))]
    shot = button(win, "screenshot")
    QTest.mousePress(shot, LEFT_BTN, Qt.KeyboardModifier.NoModifier, shot.rect().center())
    yield 1100
    out["held_on_menu_button"] = [QApplication.activePopupWidget() is not None, mover._armed] + bar(win)
    tip(win, "")
    QTest.mouseRelease(shot, LEFT_BTN, Qt.KeyboardModifier.NoModifier, shot.rect().center())
    close_menus()
    yield 200
    out["after_menu_button"] = [mover._armed] + bar(win)

    # 6. the status bar by itself: seen only while it says something
    win.statusBar().showMessage("Something to say")
    win.statusBar().show()
    seen = bar(win)
    win.statusBar().clearMessage()
    out["cleared"] = [seen, bar(win)]
    win.statusBar().showMessage("For a moment", 150)
    win.statusBar().show()
    yield 500
    out["timed_out"] = bar(win)

    # 7. and a button is still moved by a long press
    was = keys(win)
    yield from drag(win, "split", before(win, "private"))
    out["moved"] = [was, keys(win), bar(win)]
'''


def test_the_status_bar_goes_with_the_hint(run_ike):
    out = run_ike(HELPERS + HINT, settings={"system_titlebar": False, "start_maximized": False}, timeout=150)
    assert out["start"] == [False, ""]
    assert out["hint"][:2] == [True, True] and out["hint"][2]
    assert out["tip_over_hint"] == [True, "What this entry does"]
    assert out["hint_back"] is True
    assert out["released"] == [False, False, ""]
    assert out["released_over_tip"] == [False, False, ""]
    assert out["tip_gone"] == [False, ""]
    assert out["press_lost"] == [True, False, False, False, ""]
    assert out["press_lost_early"] == [False, False, ""]
    assert out["menu_open"] == [True, False, False, ""]
    assert out["opens_menu"] == ["screenshot"]              # (Print and Send are not shown at first)
    assert out["fixed_open_menu"] == [True, True, False]
    assert out["held_on_menu_button"] == [True, False, False, ""]
    assert out["after_menu_button"] == [False, False, ""]
    assert out["cleared"] == [[True, "Something to say"], [False, ""]]
    assert out["timed_out"] == [False, ""]
    was, now, status = out["moved"]
    assert now != was and now[0][:2] == ["dark", "split"] and status == [False, ""]
