"""The new tab page when its window is resized (1.1.44, the owner: the weather did not keep its place,
"look at how KDE does it"). As a widget of KDE's keeps to its side of the screen, an element moved or
resized in "Edit page" is placed again whenever its own size changes (the weather, its details or the
fonts arrive after the page is drawn; a window resized shows or hides the details): never half out of
the window, never left where its old size put it. As KDE's panels keep their room, the elements in
the corners (the robot, the greeting, Settings, the background photo's button, the clock and the weather) keep
theirs: the column in the middle moves away from them instead of running under them, and in a window
too small for both the clock and the weather go under the column, which scrolls. Measured in the page
drawn for real, offscreen; no test here reaches the network (the weather is put in place first)."""

import sys

from conftest import APP
from test_security import JS

sys.path.insert(0, str(APP))

FULL = {"current": {"temperature_2m": 12.4, "weather_code": 2, "wind_speed_10m": 14.4, "wind_direction_10m": 312,
                    "apparent_temperature": 10.2, "relative_humidity_2m": 78, "pressure_msl": 1016.4,
                    "precipitation_probability": 20}}
NO_NETWORK = {"IKE_TEST_WEATHER": "http://127.0.0.1:9", "QT_SCALE_FACTOR": "1"}
COLUMN = (".logo-wrap", "h1", ".search", ".stats")
CORNERS = (".mascot", ".greet", ".nt-settings", ".nt-photo")

MEASURE = """(function () {
  function box(e) { var r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }
  var r = {vw: innerWidth, vh: document.documentElement.clientHeight, cw: document.documentElement.clientWidth,
           body: document.body.className, pad: document.body.style.cssText,
           more: getComputedStyle(document.getElementById('weather-more')).display, tiles: []};
  ['.mascot', '.greet', '.logo-wrap', 'h1', '.search', '.stats', '.corner', '.nt-settings', '.nt-photo'].forEach(function (s) {
    var e = document.querySelector(s); r[s] = e && e.offsetWidth ? box(e) : null; });
  Array.prototype.forEach.call(document.querySelectorAll('.tile'), function (t) { r.tiles.push(box(t)); });
  return r;
})()"""

STEPS = JS + r'''
def steps(ike, qapp, out):
    import time
    from PyQt6.QtCore import QUrl
    ike.config["weather_city"], ike.config["weather_lat"], ike.config["weather_lon"] = "Roma", 41.89, 12.51
    ike.weather.data = dict(DATA, key=[41.89, 12.51, "celsius"], time=time.time())
    win = ike.windows[0]
    win.showNormal()
    view = win.current_view()
    res = {}
    for width, height in CASES:
        win.resize(width, height)
        view.load(QUrl("ike:newtab"))
        yield 1800
        res["%dx%d" % (width, height)] = yield from js(view, MEASURE)
    # the same page resized while it is open (no new page drawn)
    win.resize(*CASES[0])
    view.load(QUrl("ike:newtab"))
    yield 1800
    for width, height in LIVE:
        win.resize(width, height)
        yield 700
        res["live-%dx%d" % (width, height)] = yield from js(view, MEASURE)
    # the weather arriving after the page was drawn, as I.K.E. sends it (a longer text, the details)
    win.resize(*CASES[0])
    yield 700
    yield from js(view, "ikeWeather('⛅ 12 °C · Parzialmente nuvoloso · Llanfairpwllgwyngyll', undefined, " + MORE + "), 1")
    yield 400
    res["late"] = yield from js(view, MEASURE)
    out["res"] = res
'''
CASES = ((1400, 900), (1920, 1050), (1280, 760), (1100, 700), (900, 900), (700, 800), (830, 600), (1600, 600))
LIVE = ((1000, 700), (760, 600), (1400, 900))


def _run(run_ike, **settings):
    import json

    from ike import weather
    more = json.dumps(weather.details(weather.parse(FULL) | {"unit": "°C"}))
    script = (STEPS.replace("MEASURE", repr(MEASURE)).replace("DATA", repr(weather.parse(FULL)))
              .replace("CASES", repr(CASES)).replace("LIVE", repr(LIVE)).replace("MORE", repr(more)))
    base = {"ui_effects": True, "welcome_done": True, "newtab_bg": "default", "language": "it"}
    return run_ike(script, settings=dict(base, **settings), env=NO_NETWORK, timeout=400)["res"]


def _meet(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def test_the_corners_keep_their_room(run_ike):
    res = _run(run_ike)
    assert len(res) == len(CASES) + len(LIVE) + 1
    for name, m in res.items():
        corner, column = m[".corner"], [m[s] for s in COLUMN if m[s]] + m["tiles"]
        assert corner and len(column) >= 5, name
        flow = "nt-flow" in m["body"]
        # the clock and the weather never over the column, nor the column under the other corners
        for c in column:
            if not flow:
                assert not _meet(corner, c), (name, corner, c)
            for s in CORNERS:
                assert not (m[s] and _meet(m[s], c)), (name, s, m[s], c)
        if flow:
            # a window too small: the clock and the weather under the column, in the page that scrolls
            assert corner[1] >= max(c[3] for c in column), (name, corner)
            continue
        # in its corner, inside the window
        assert corner[0] >= 0 and corner[1] >= 0 and corner[2] <= m["cw"] and corner[3] <= m["vh"], (name, corner)
    # nothing in the way: the page exactly as before (no room kept, nothing smaller, the details shown)
    for name in ("1400x900", "1920x1050", "live-1400x900"):
        assert res[name]["pad"] == "" and "nt-tight" not in res[name]["body"], name
        assert res[name]["more"] == "flex", name
    # a window too small for everything: first smaller, then the clock and the weather under the column
    assert any("nt-tight" in m["body"] for m in res.values())
    assert "nt-flow" in res["830x600"]["body"] and "nt-flow" in res["live-760x600"]["body"]
    # back to a large window: as before again
    assert "nt-flow" not in res["live-1400x900"]["body"]


def test_an_element_moved_keeps_to_its_side_whatever_its_size(run_ike):
    # the clock and the weather moved to the bottom right point of the grid and made larger, the greeting
    # to the top left one, as "Edit page" keeps them (newtab.layout)
    res = _run(run_ike, newtab_layout={"clock": [24, 12], "greet": [0, 0]}, newtab_size={"clock": 1.3, "greet": 1.2})
    for name, m in res.items():
        c, g, vw, vh = m[".corner"], m[".greet"], m["cw"], m["vh"]
        # inside the window, its right and lower sides on the window's margin (8 px), whatever came after
        # the page was drawn (the weather, its details, a window resized)
        assert c[0] >= 0 and c[1] >= 0, (name, c)
        assert abs(c[2] - (vw - 8)) <= 1.5 and abs(c[3] - (vh - 8)) <= 1.5, (name, c, vw, vh)
        assert abs(g[0] - 8) <= 1.5 and abs(g[1] - 8) <= 1.5, (name, g)
    # a longer weather text: the block grew to the left, not out of the window
    late, before = res["late"][".corner"], res["live-1400x900"][".corner"]
    assert abs(late[2] - before[2]) <= 1 and late[0] <= before[0] + 1, (late, before)


def test_the_page_carries_the_rules():
    page = (APP / "ike" / "resources" / "newtab.html").read_text("utf-8")
    # placed again when its size changes; the corners keep their room; a moved element keeps its width
    assert "new ResizeObserver(" in page and "window.ikeRoom = room" in page
    assert ".el-free:is(.corner,.greet,.stats,h1,.logo-wrap){width:max-content" in page
    assert "body.nt-flow .corner{position:static;order:9" in page
