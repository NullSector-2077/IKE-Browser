"""The vertical tabs keep the width the user gave them (1.1.33, the owner: "once
set, it must follow the user's decision in every case; only when the user
changes it is it kept again"): hidden or pinned, only icons or titles,
horizontal tabs and back, I.K.E. started again with the tabs hidden. Before,
a start with the tabs hidden wrote the panel's smallest width (120) over it."""

from conftest import screen

COMMON = r'''
def width_shown(win):
    """The panel's width as the user sees it, pinned or slid in."""
    if win._vtabs_floating:
        win._vtabs_reveal()
        for _ in range(40):
            yield 25
    return win.vtab_panel.width()
'''

SET = COMMON + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    yield 900
    win.splitter.moveSplitter(310, 1)          # the user drags the panel's edge
    yield 1100
    seen = [ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vtabs_autohide()                # hidden: it slides in with the same width
    yield 500
    seen += [ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vtabs_autohide()                # pinned again
    yield 500
    seen += [ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vtabs_icons()                   # only the icons, then the titles again
    yield 600
    win._toggle_vtabs_icons()
    yield 600
    seen += [ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vertical()                      # horizontal tabs, then vertical again
    yield 400
    win._toggle_vertical()
    yield 600
    seen += [ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vtabs_autohide()                # I.K.E. closed with the tabs hidden
    yield 500
    out["seen"] = seen
'''

AGAIN = COMMON + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    yield 1200
    seen = [ike.config["vtabs_autohide"], ike.config["vtabs_width"], (yield from width_shown(win))]
    win._toggle_vtabs_autohide()                # pinned again after the start
    yield 600
    seen += [ike.config["vtabs_width"], (yield from width_shown(win))]
    out["seen"] = seen
'''


def test_the_users_width_stays_in_every_mode_and_after_a_restart(run_ike, tmp_path):
    env = dict(screen(tmp_path, 1600, 1000), IKE_REDUCED_MOTION="0")
    out = run_ike(SET, settings={"tabs_position": "vertical", "start_maximized": False}, env=env, timeout=120)
    assert "error" not in out, out.get("error")
    assert out["seen"] == [310] * 10, out["seen"]
    again = run_ike(AGAIN, keep_profile=True, env=env, timeout=90)
    assert "error" not in again, again.get("error")
    assert again["seen"] == [True, 310, 310, 310, 310], again["seen"]
    # and once more: nothing wrote over it
    third = run_ike(AGAIN.replace("win._toggle_vtabs_autohide()                # pinned again after the start",
                                  "pass"), keep_profile=True, env=env, timeout=90)
    assert third["seen"][1:3] == [310, 310], third["seen"]
