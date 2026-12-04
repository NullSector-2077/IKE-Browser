"""A toolbar button's icon moves once when it is clicked (1.1.44, the owner: "the broom could pretend
to sweep, the others turn or move in some way"; the buttons that move on their own already keep
theirs). Drawn for real offscreen: each button's icon moves inside its own frame and comes back to
its place, nothing left running; a real click starts it; none with the interface effects off."""

import sys

from conftest import APP

sys.path.insert(0, str(APP))

ALL = ["back", "forward", "reader", "screenshot", "pip", "split", "dark", "private", "cleansite", "downloads",
       "zoom", "bookmarks", "print", "send", "resources"]


def test_every_button_without_a_movement_of_its_own_gets_one():
    from ike import toolpress
    from ike.config import TOOLBAR_ITEMS
    # Reload (its fade into Stop), the Dark Engine (its sun turning into the moon) and Downloads (its
    # arrow, its ring, its pop and the file flying to it) move on their own already
    own = {"dark", "downloads"}
    assert set(toolpress.KINDS) == ({k for k, _hide in TOOLBAR_ITEMS} | {"back", "forward", "home"}) - own
    assert "reload" not in toolpress.KINDS
    assert toolpress.KINDS["cleansite"] == "sweep"                    # the broom sweeps (the owner)
    assert set(toolpress.KINDS.values()) == set(toolpress.MS) == set(toolpress.MOVES)
    # long enough for the eye to follow (the owner: half a second showed nothing; of 2 s, 1 s and
    # 0.5 s shown side by side, 1 s)
    assert all(1000 <= ms <= 1500 for ms in toolpress.MS.values())


STEPS = r'''
def steps(ike, qapp, out):
    import time
    from PyQt6.QtCore import QUrl, Qt
    from PyQt6.QtTest import QTest
    from ike import toolpress
    win = ike.windows[0]
    win.showNormal()
    win.resize(1900, 700)
    yield 1500
    v = win.current_view()
    for page in ("data:text/html,a", "data:text/html,b"):    # Back has somewhere to go
        v.load(QUrl(page))
        yield 700
    v.page().triggerAction(v.page().WebAction.Back)
    yield 700                                                 # and Forward too
    acts = {"back": win.act_back, "forward": win.act_fwd, "home": win.act_home}
    acts.update({k: a for k, a, _ in win._nav_items})
    presses = win._hover.presses
    res = {}
    for key in toolpress.KINDS:
        b = win.nav.widgetForAction(acts[key])
        rest = b.grab().toImage()
        presses.pressed(b)
        t0, changed, seen = time.monotonic(), False, 0
        while b.property(toolpress.KIND) and time.monotonic() - t0 < 5:
            yield 40
            seen += 1
            changed = changed or b.grab().toImage() != rest
        res[key] = {"enabled": b.isEnabled(), "changed": changed, "seen": seen,
                    "ms": (time.monotonic() - t0) * 1000, "back": b.grab().toImage() == rest,
                    "left": len(presses.anims)}
        yield 60
    out["res"] = res
    # a real click (Home: the page goes home, nothing else opens) starts it through the toolbar
    b = win.nav.widgetForAction(win.act_home)
    before = presses.played
    QTest.mouseClick(b, Qt.MouseButton.LeftButton)
    out["click"] = [presses.played - before, b.property(toolpress.KIND)]
    yield 2800
    # a right click does not; nor while the toolbar is being arranged
    before = presses.played
    QTest.mouseClick(b, Qt.MouseButton.RightButton)
    win.toolbar_mover.customising = True
    presses.pressed(b)
    win.toolbar_mover.customising = False
    out["not"] = presses.played - before
'''

OFF = r'''
def steps(ike, qapp, out):
    from ike import toolpress
    win = ike.windows[0]
    win.showNormal()
    yield 1500
    b = win.nav.widgetForAction(win.act_home)
    win._hover.presses.pressed(b)
    out["off"] = [win._hover.presses.played, b.property(toolpress.KIND)]
'''


def test_each_icon_moves_once_and_comes_back(run_ike):
    from ike import effects, toolpress
    settings = {"ui_effects": True, "welcome_done": True, "toolbar_hidden": [], "toolbar_known": ALL}
    out = run_ike(STEPS, settings=settings, env={"QT_SCALE_FACTOR": "1"}, timeout=300)
    res = out["res"]
    assert set(res) == set(toolpress.KINDS)
    for key, r in res.items():
        kind = toolpress.KINDS[key]
        assert r["enabled"], key
        assert r["changed"] and r["seen"] >= 3, (key, r)                   # it moved, in several pictures
        assert r["ms"] <= effects.duration(toolpress.MS[kind]) + 400, (key, r)   # and stopped
        assert r["back"] and r["left"] == 0, (key, r)                      # back in its place, nothing running
    assert out["click"] == [1, "hop"]
    assert out["not"] == 0


SPEED = r'''
def steps(ike, qapp, out):
    from PyQt6.QtWidgets import QToolButton
    from ike import toolpress
    from ike.i18n import T
    win = ike.windows[0]
    win.showNormal()
    yield 1500
    # the strip shown while the toolbar is arranged has the choice, as the toolbar's own menu
    button = [b for b in win.custom_bar.findChildren(QToolButton) if b.text() == T("Button animations")][0]
    menu = button.menu()
    menu.aboutToShow.emit()
    out["names"] = [a.text() for a in menu.actions()]
    out["ticked"] = [a.text() for a in menu.actions() if a.isChecked()]
    b = win.nav.widgetForAction(win.act_home)
    presses = win._hover.presses
    out["lengths"] = {}
    for a in menu.actions():
        a.trigger()
        before = presses.played
        presses.pressed(b)
        anim = presses.anims.get(b)
        out["lengths"][a.text()] = [ike.config["button_press_s"], presses.played - before,
                                    anim.duration() if anim else None]
        yield 100
    out["saved"] = __import__("json").loads(ike.config.path.read_text())["button_press_s"]
'''


def test_its_length_is_chosen_in_the_toolbar_menu(run_ike):
    # the owner: half a second, one, two, and off
    from ike import effects, toolpress
    out = run_ike(SPEED, settings={"ui_effects": True, "welcome_done": True, "language": "en"}, timeout=200)
    assert out["names"] == ["No animation", "Half a second", "One second", "Two seconds"]
    assert out["ticked"] == ["One second"]                                  # one second at first
    hop = toolpress.MS["hop"]
    assert out["lengths"] == {"No animation": [0, 0, None],
                              "Half a second": [0.5, 1, effects.duration(hop // 2)],
                              "One second": [1.0, 1, effects.duration(hop)],
                              "Two seconds": [2.0, 1, effects.duration(hop * 2)]}
    assert out["saved"] == 2.0                                              # kept for the next start


def test_none_with_the_interface_effects_off(run_ike):
    out = run_ike(OFF, settings={"ui_effects": False, "welcome_done": True}, timeout=200)
    assert out["off"] == [0, None]
