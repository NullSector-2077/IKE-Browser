"""The arcs and the planet's grid of I.K.E.'s own photo (1.1.44, the owner: "a submenu to use them").
Over that photo filling the page, its arcs light up node to node with the logo's light and a scanner
lights a grid on its planet, as chosen in the photo's menu ("Photo effects": no arcs, light, smooth;
the grid on or off); with another photo, none or another placement, nothing is sent to the page. Drawn
for real offscreen; nothing reaches the network."""

import sys

import pytest

from conftest import APP
from test_security import JS

sys.path.insert(0, str(APP))

NO_NETWORK = {"IKE_TEST_WEATHER": "http://127.0.0.1:9", "QT_SCALE_FACTOR": "1"}

# what is lit now: the arcs' pieces shown, the nodes flashing, the grid shown, the scanner's place
SEEN = """(function () {
  var d = document.getElementById('earth-data'), svg = document.querySelector('svg[viewBox="0 0 3840 2160"]');
  if (!d || !svg) return null;
  function shown(sel) { return Array.prototype.filter.call(svg.querySelectorAll(sel), function (e) {
    return e.style.display !== 'none'; }).length; }
  var g = svg.querySelector('g[clip-path]'), tail = svg.querySelector('#earth-tail');
  return {arcs: d.dataset.arcs, grid: d.dataset.grid, pieces: shown(':scope > path'), dots: shown(':scope > circle'),
          gridShown: !!g && g.style.display !== 'none', scan: tail ? +tail.getAttribute('x2') : null};
})()"""

STEPS = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    view.load(QUrl("ike:newtab"))
    yield 1500
    # the test's own pulse alone: the logo's next pulse (about 5 s after the first) would start the effect
    # again and light the grid at the moment the test expects it out (seen once on a slow runner)
    yield from js(view, "window.own = {start: ikeEarth.start, stop: ikeEarth.stop};"
                        "ikeEarth.start = ikeEarth.stop = function () {}; own.start(), 1")
    seen = []
    for wait in (300, 900, 600, 600, 2200):
        yield wait
        seen.append((yield from js(view, SEEN)))
    out["seen"] = seen
    yield from js(view, "own.stop(), 1")
    out["stopped"] = yield from js(view, SEEN)
'''


def _run(run_ike, **settings):
    base = {"ui_effects": True, "welcome_done": True, "newtab_bg": "default", "newtab_weather": False}
    return run_ike(STEPS.replace("SEEN", repr(SEEN)), settings=dict(base, **settings), env=NO_NETWORK, timeout=200)


@pytest.mark.parametrize("arcs", ["light", "smooth"])
def test_the_arcs_and_the_grid_light_with_the_logo_and_go_out(run_ike, arcs):
    out = _run(run_ike, newtab_arcs=arcs, newtab_earth_grid=True)
    seen = out["seen"]
    assert seen[0]["arcs"] == arcs and seen[0]["grid"] == "1"
    assert max(s["pieces"] for s in seen) > 0 and max(s["dots"] for s in seen) > 0
    grid = [s for s in seen if s["gridShown"]]
    assert len(grid) >= 2 and grid[0]["scan"] < grid[1]["scan"]             # the scanner runs left to right
    end = seen[-1]                                                          # the pulse over: all out
    assert end["pieces"] == 0 and end["dots"] == 0 and not end["gridShown"], end
    assert out["stopped"]["pieces"] == 0 and not out["stopped"]["gridShown"]


def test_each_can_be_chosen(run_ike):
    out = _run(run_ike, newtab_arcs="smooth", newtab_earth_grid=False)
    assert out["seen"][0]["arcs"] == "smooth" and out["seen"][0]["grid"] == "0"
    assert not any(s["gridShown"] for s in out["seen"])
    assert max(s["pieces"] for s in out["seen"]) > 0


def test_nothing_without_the_photo_filling_the_page():
    from ike import newtabbg
    on = {"newtab_bg": "default", "newtab_bg_fit": "fill", "newtab_arcs": "light", "newtab_earth_grid": True}
    assert 'id="earth-data" data-arcs="light" data-grid="1"' in newtabbg.earth(on)
    for other in ({"newtab_bg": ""}, {"newtab_bg": "background.jpg"}, {"newtab_bg_fit": "fit"},
                  {"newtab_bg_fit": "centre"}, {"newtab_arcs": "off", "newtab_earth_grid": False}):
        assert newtabbg.earth(dict(on, **other)) == "", other
    assert 'data-arcs="light"' in newtabbg.earth(dict(on, newtab_arcs="anything"))     # an odd value: the default


MENU = r'''
def steps(ike, qapp, out):
    from ike import newtabmenu
    from ike.i18n import T
    win = ike.windows[0]
    yield 800
    def menu():
        m = newtabmenu.build(win, "photo")
        sub = [a.menu() for a in m.actions() if a.menu() and a.text() == T("Photo effects")][0]
        return sub
    sub = menu()
    out["enabled"] = sub.isEnabled()
    out["entries"] = [[a.text(), a.isChecked()] for a in sub.actions() if a.text()]
    [a for a in sub.actions() if a.text() == T("Smooth (30 pictures a second)")][0].trigger()
    [a for a in sub.actions() if a.text() == T("Grid on the planet")][0].trigger()
    yield 200
    out["chosen"] = [ike.config["newtab_arcs"], ike.config["newtab_earth_grid"]]
    ike.config["newtab_bg_fit"] = "fit"
    out["other_place"] = menu().isEnabled()
'''


def test_the_photo_menu_chooses_them(run_ike):
    out = run_ike(MENU, settings={"welcome_done": True, "newtab_bg": "default", "language": "en"}, timeout=120)
    assert out["enabled"] is True
    assert out["entries"] == [["Arcs that light up", False], ["No arcs", False], ["Light (15 pictures a second)", True],
                              ["Smooth (30 pictures a second)", False], ["Grid on the planet", True]]
    assert out["chosen"] == ["smooth", False]
    assert out["other_place"] is False                     # only on I.K.E.'s photo filling the page


SETTINGS = r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    yield 600
    dlg = ike.show_settings(win)
    yield 300
    out["shown"] = [dlg.bg_arcs.currentData(), dlg.bg_grid.isChecked(),
                    [dlg.bg_arcs.itemData(i) for i in range(dlg.bg_arcs.count())]]
    dlg.bg_arcs.setCurrentIndex(dlg.bg_arcs.findData("off"))
    dlg.bg_grid.setChecked(False)
    dlg.apply()
    out["chosen"] = [ike.config["newtab_arcs"], ike.config["newtab_earth_grid"]]
    dlg.close()
'''


def test_settings_choose_them_too(run_ike):
    # the owner: their level chosen in the menus and in Settings, to choose later the one wanted
    out = run_ike(SETTINGS, settings={"welcome_done": True, "newtab_bg": "default"}, timeout=120)
    assert out["shown"] == ["light", True, ["off", "light", "smooth"]]
    assert out["chosen"] == ["off", False]
