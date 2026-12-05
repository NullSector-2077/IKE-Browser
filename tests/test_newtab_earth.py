"""The arcs and the planet's grid of I.K.E.'s own photo (1.1.44, the owner: "a submenu to use them").
Over that photo filling the page, its arcs light up node to node with the logo's light and a scanner
lights a grid on its planet, as chosen in the photo's menu ("Photo effects": no arcs, light, smooth;
the grid on or off); with another photo, none or another placement, nothing is sent to the page.
The owner, later: "elaborati dalla GPU", "tutto il giro completo". A graphics card draws them where
there is one (here one drawn by the processor stands in for it, IKE_TEST_SOFT_CARD), the SVG anywhere
else and when the card is lost; either way the lights pass behind the panes of glass. Drawn for real
offscreen; nothing reaches the network."""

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
    for wait in (300, 900, 600, 600):
        yield wait
        seen.append((yield from js(view, SEEN)))
    for _ in range(40):                 # the pulse over: all out (a slow computer draws its last pictures late:
        yield 500                       # at a fixed moment the grid was still lit, once, on GitHub's Arch run)
        end = yield from js(view, SEEN)
        if not (end["pieces"] or end["dots"] or end["gridShown"]):
            break
    seen.append(end)
    out["seen"] = seen
    out["kind"] = yield from js(view, "ikeEarth.kind()")
    yield from js(view, "own.stop(), 1")
    out["stopped"] = yield from js(view, SEEN)
'''


BASE = {"ui_effects": True, "welcome_done": True, "newtab_bg": "default", "newtab_weather": False}


def _run(run_ike, **settings):
    return run_ike(STEPS.replace("SEEN", repr(SEEN)), settings=dict(BASE, **settings), env=NO_NETWORK, timeout=200)


@pytest.mark.parametrize("arcs", ["light", "smooth"])
def test_the_arcs_and_the_grid_light_with_the_logo_and_go_out(run_ike, arcs):
    out = _run(run_ike, newtab_arcs=arcs, newtab_earth_grid=True)
    seen = out["seen"]
    assert out["kind"] == "svg"                                             # no graphics card here: the SVG
    assert seen[0]["arcs"] == arcs and seen[0]["grid"] == "1"
    assert max(s["pieces"] for s in seen) > 0 and max(s["dots"] for s in seen) > 0
    grid = [s for s in seen if s["gridShown"]]
    assert len(grid) >= 2 and grid[0]["scan"] < grid[1]["scan"]             # the scanner runs left to right
    end = seen[-1]                                                          # the pulse over: all out
    assert end["pieces"] == 0 and end["dots"] == 0 and not end["gridShown"], end
    assert out["stopped"]["pieces"] == 0 and not out["stopped"]["gridShown"]


# the pulse's clock held by the test, so that its last step falls on the pulse's end to the millisecond
LAST_MOMENT = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    view.load(QUrl("ike:newtab"))
    yield 1500
    yield from js(view, "window.own = {start: ikeEarth.start}; ikeEarth.start = ikeEarth.stop = function () {};"
                        "window.clock = 1000; performance.now = function () { return clock; }; own.start(), 1")
    seen = []
    for moment in ("2000", "ikeEarth.end"):
        yield from js(view, "clock = 1000 + %s, 1" % moment)
        yield 500
        seen.append((yield from js(view, SEEN)))
    out["seen"] = seen
'''


def test_the_grid_goes_out_when_the_last_step_falls_on_the_pulse_end(run_ike):
    """Seen once on GitHub: the grid still lit long after the pulse. The scanner's last moment is the
    pulse's end itself, so a last step that fell exactly on it drew the grid lit and asked for no other
    step: the tail stayed on the planet until the next pulse."""
    out = run_ike(LAST_MOMENT.replace("SEEN", repr(SEEN)), settings=dict(BASE, newtab_earth_grid=True),
                  env=NO_NETWORK, timeout=200)
    lit, end = out["seen"]
    assert lit["gridShown"], lit
    assert not (end["gridShown"] or end["pieces"] or end["dots"]), end


def test_each_can_be_chosen(run_ike):
    out = _run(run_ike, newtab_arcs="smooth", newtab_earth_grid=False)
    assert out["seen"][0]["arcs"] == "smooth" and out["seen"][0]["grid"] == "0"
    assert not any(s["gridShown"] for s in out["seen"])
    assert max(s["pieces"] for s in out["seen"]) > 0


# the engine's switches that give the tests a WebGL drawn by the processor (never I.K.E.'s own: it forces none)
CARD = {"IKE_TEST_SOFT_CARD": "1",
        "QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader"}

# a place where an arc passes behind a pane of glass (one that blurs what is behind it and never changes
# by itself: a tile, the counter, the greeting), 16 px inside it, and the moment its light is there
BEHIND = """(function () {
  var D = JSON.parse(document.getElementById('earth-data').textContent), W = innerWidth, H = innerHeight;
  var k = Math.max(W / 3840, H / 2160), ox = (W - 3840 * k) / 2, oy = (H - 2160 * k) / 2;
  var panes = Array.prototype.filter.call(document.querySelectorAll('.tile, .stats, .greet'), function (e) {
    return getComputedStyle(e).backdropFilter !== 'none'; }).map(function (e) { return e.getBoundingClientRect(); });
  for (var i = 0; i < D.a.length; i++) {
    var a = D.a[i], P = a[4].slice(1).split('L').map(function (p) { return p.split(' ').map(Number); }), s = 0;
    for (var j = 1; j < P.length; j++) {
      s += Math.hypot(P[j][0] - P[j - 1][0], P[j][1] - P[j - 1][1]);
      var x = ox + P[j][0] * k, y = oy + P[j][1] * k;
      if (panes.some(function (r) { return x > r.left + 16 && x < r.right - 16 && y > r.top + 16 && y < r.bottom - 16; }))
        return {x: Math.round(x), y: Math.round(y), t: Math.round(a[0] + a[1] * Math.min(1, (s + 20) / a[2]))};
    }
  }
  return null;
})()"""

PICTURES = JS + r"""
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    view.load(QUrl("ike:newtab"))
    yield 1500
    # the logo's own pulse held back: the test shows the lights of the moments it wants
    out["kind"] = yield from js(view, "window.own = ikeEarth.start, ikeEarth.start = ikeEarth.stop = function () {},"
                                      "ikeEarth.kind()")
    out["behind"] = spot = yield from js(view, BEHIND)

    def picture(t):
        yield from js(view, "ikeEarth.show(%d), 1" % t)
        yield 700
        return view.grab().toImage()

    def changed(a, b, x0, y0, x1, y1):          # the pixels of that part that differ between two pictures
        n = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                p, q = a.pixelColor(x, y), b.pixelColor(x, y)
                n += max(abs(p.red() - q.red()), abs(p.green() - q.green()), abs(p.blue() - q.blue())) > 2
        return n

    planet = (150, 320, 350, 600)               # a part of the planet with no pane, the scanner past it at 1.7 s
    glass = (spot["x"] - 14, spot["y"] - 14, spot["x"] + 14, spot["y"] + 14) if spot else None
    rest = yield from picture(-1)
    out["grid"] = changed(rest, (yield from picture(1700)), *planet)
    if glass:
        out["glass"] = changed(rest, (yield from picture(spot["t"])), *glass)
    again = yield from picture(-1)
    out["out"] = changed(rest, again, *planet) + (changed(rest, again, *glass) if glass else 0)
    yield from js(view, "own(), 1")             # a pulse left to itself, at its drawing's own rhythm
    yield 1500
    out["running"] = changed(rest, view.grab().toImage(), *planet)
    yield 3500
    out["over"] = changed(rest, view.grab().toImage(), *planet)
    if out["kind"] == "gl":                     # the card lost on the way: the SVG takes over, lights and all
        yield from js(view, "document.querySelector('body > canvas').getContext('webgl')"
                            ".getExtension('WEBGL_lose_context').loseContext(), 1")
        yield 500
        out["after"] = yield from js(view, "[ikeEarth.kind(), !!document.querySelector('body > canvas')]")
        out["grid_after"] = changed(rest, (yield from picture(1700)), *planet)
"""


@pytest.mark.parametrize("kind", ["svg", "gl"])
def test_the_lights_are_seen_and_pass_behind_the_glass(run_ike, kind):
    # the owner, later: drawn by the graphics card where there is one, and "tutto il giro completo",
    # behind the panes of glass too (1.1.44 never lit an arc's pieces under a pane)
    env = dict(NO_NETWORK, **(CARD if kind == "gl" else {}))
    out = run_ike(PICTURES.replace("BEHIND", repr(BEHIND)), settings=dict(BASE, newtab_arcs="smooth"), env=env, timeout=200)
    assert out["kind"] == kind
    assert out["grid"] > 500, out                                           # the grid, lit on the planet
    assert out["behind"] and out["glass"] > 20, out                         # an arc's light, seen through a pane
    assert out["out"] == 0, out                                             # and all out again
    assert out["running"] > 500 and out["over"] == 0, out                   # a pulse runs by itself, and ends
    if kind == "gl":
        assert out["after"] == ["svg", False] and out["grid_after"] > 500, out


REST = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    view = ike.windows[0].current_view()
    view.load(QUrl("ike:newtab"))
    yield 600
    # every start of the photo's lights and every light put on the logo, counted from the first pulse on
    yield from js(view, """window.runs = {photo: 0, logo: 0};
        var start = ikeEarth.start; ikeEarth.start = function () { runs.photo++; start(); };
        new MutationObserver(function () { if (document.querySelector('.logo-glow').classList.contains('on')) runs.logo++; })
            .observe(document.querySelector('.logo-glow'), {attributes: true, attributeFilter: ['class']}); 1""")
    yield 13000
    out["runs"] = yield from js(view, "[document.body.dataset.cyberRest, runs.photo, runs.logo]")
'''


def test_circuit_rest_rests_the_logo_and_not_the_photos_lights(run_ike):
    # the owner, on 1.1.44: the new tab page's effects made one round and did not come again. With the
    # Cyber Effect "Circuit Rest" on, the logo's one pass ended the photo's lights too
    out = run_ike(REST, settings=dict(BASE, newtab_arcs="light", cyber_R=True, newtab_logo_fx="full",
                                      newtab_logo_calm=False), env=NO_NETWORK, timeout=120)
    rest, photo, logo = out["runs"]
    assert rest == "1" and logo == 1 and photo >= 2, out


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
    [a for a in sub.actions() if a.text() == T("Smooth arcs")][0].trigger()
    [a for a in sub.actions() if a.text() == T("Grid on the planet")][0].trigger()
    yield 200
    out["chosen"] = [ike.config["newtab_arcs"], ike.config["newtab_earth_grid"]]
    ike.config["newtab_bg_fit"] = "fit"
    out["other_place"] = menu().isEnabled()
'''


def test_the_photo_menu_chooses_them(run_ike):
    out = run_ike(MENU, settings={"welcome_done": True, "newtab_bg": "default", "language": "en"}, timeout=120)
    assert out["enabled"] is True
    assert out["entries"] == [["Arcs that light up", False], ["No arcs", False], ["Light arcs", True],
                              ["Smooth arcs", False], ["Grid on the planet", True]]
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
