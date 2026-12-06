"""1.1.48 (the owner): I.K.E.'s robot on the new tab page, top left, who says the greeting in the box beside
its head, in the mood of the line's group; its own menu (on or off, the dance, calm after a while, each mood);
still without the interface's effects or with reduced motion; its loops and the logo's light rest after the
page's calm time (measured in 1.1.47: the page left in front cost 40 % of a core while they ran). The owner,
later: "il robottino deve lavorare sulla gpu e non appesantire il processore": its loops are the graphics
card's (WebGL, the page tells the card only the time), and where no card draws, or it is lost, the SVG shows
the mood's still pose and the processor runs no loop of the robot's. Here a card drawn by the processor stands
in for a real one (IKE_TEST_SOFT_CARD); without it the tests' engine has no real card."""

from test_newtab_earth import CARD
from test_security import JS

NO_NETWORK = {"IKE_TEST_WEATHER": "http://127.0.0.1:9"}
MOVING = dict(NO_NETWORK, IKE_REDUCED_MOTION="0")
# what the page shows of the robot and the greeting's box
LOOK = """JSON.stringify((function () {
  var m = document.getElementById('mascot'), g = document.getElementById('greet'), c = m && m.querySelector('.callout');
  return {robot: !!m, cls: m ? m.querySelector('.bot').getAttribute('class') : '', box: m ? m.className : '',
          greetLeft: g ? Math.round(g.getBoundingClientRect().left) : null,
          robotRight: m ? Math.round(m.getBoundingClientRect().right) : null,
          line: !!c && c.getBoundingClientRect().width > 0, said: !!(g && g.textContent)};
})())"""
# the CSS animations running in the robot, and in the whole page
RUNNING = """JSON.stringify((function () {
  function css(list) { return list.filter(function (a) { return a.playState === 'running' && a.animationName; }).length; }
  var m = document.getElementById('mascot');
  return {robot: m ? css(m.getAnimations({subtree: true})) : -1, page: css(document.getAnimations()),
          held: document.querySelector('.logo-glow').getAnimations({subtree: true}).length,
          lit: document.querySelector('.logo-glow').classList.contains('on')};
})())"""


def test_the_robot_by_its_setting_with_or_without_the_greeting(run_ike):
    out = run_ike(JS + r'''
import json
def steps(ike, qapp, out):
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    looks = {}
    for name, change in (("default", {}), ("hidden", {"newtab_hidden": ["robot"]}),
                         ("alone", {"newtab_hidden": [], "newtab_greeting": False}),
                         ("off", {"newtab_greeting": True, "newtab_robot": False})):
        for k, v in change.items():
            ike.config[k] = v
        yield from load(view, "ike:newtab")
        yield 800
        looks[name] = json.loads((yield from js(view, LOOK)))
    out["looks"] = looks
''' + "LOOK = %r\n" % LOOK, settings={"ui_effects": True, "welcome_done": True}, env=MOVING, timeout=120)
    looks = out["looks"]
    d = looks["default"]
    assert d["robot"] and d["said"] and d["line"] is True, d               # on by default, with the greeting
    assert d["greetLeft"] >= d["robotRight"], d                                # its box beside its head
    assert d["cls"].split()[1] in ("m-wave", "m-alert", "m-serious", "m-party", "m-laugh", "m-explain",
                                   "m-friendly", "m-rest", "m-dance", "m-step"), d
    hidden = looks["hidden"]                         # removed in "Edit page": the greeting where it always was
    assert "el-gone" in hidden["box"] and hidden["greetLeft"] == 30 and hidden["line"] is False, hidden
    alone = looks["alone"]                           # the greeting off: the robot alone, waving
    assert alone["robot"] and not alone["said"] and "m-wave" in alone["cls"], alone
    off = looks["off"]
    assert not off["robot"] and off["greetLeft"] == 30, off


def test_the_mood_follows_the_group_of_the_line(run_ike):
    """Every group of greeting.py's pool has a mood of the robot's; the attention lines are alert, the clocks
    changing serious, a holiday a party, a fun fact a laugh, a tip or a thought an explanation, the night a rest."""
    from ike import greeting
    from ike.config import ROBOT_MOODS
    keys = sorted({k for _g, words in greeting.POOL for k, _w in words})
    out = run_ike(JS + r'''
import json
def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield from load(view, "ike:newtab")
    out["moods"] = json.loads((yield from js(view, "JSON.stringify(%s.map(function (k) { return [k, IkeGreeting.mood(k, 'morning')]; }))" % json.dumps(KEYS))))
    out["bare"] = yield from js(view, "[IkeGreeting.mood('', 'morning'), IkeGreeting.mood('', 'night'), IkeGreeting.mood('christmas', 'evening')]")
    ike.config["newtab_robot_off"] = ["alert"]
    yield from load(view, "ike:newtab")
    out["off"] = yield from js(view, "ikeRobot.say('alert'), document.querySelector('.bot').getAttribute('class')")
''' + "KEYS = %r\n" % keys, settings={"ui_effects": True, "welcome_done": True}, env=MOVING, timeout=90)
    moods = dict(out["moods"])
    assert set(moods) == set(keys) and set(moods.values()) <= set(ROBOT_MOODS), moods
    expected = {"late": "alert", "rain": "alert", "fog": "alert", "cold": "alert", "dst": "serious",
                "updated": "party", "streak3": "party", "summer": "party", "newmonth": "party", "welcome": "wave",
                "away": "wave", "morning1": "wave", "fact3": "laugh", "tip2": "explain", "thought5": "explain",
                "cheer1": "friendly", "quote1": "friendly", "sun": "friendly", "wkend1": "friendly",
                "night2": "rest", "latenight1": "rest", "deep2": "rest"}
    assert {k: moods[k] for k in expected} == expected
    assert out["bare"] == ["wave", "rest", "party"], out["bare"]
    assert out["off"].split()[:2] == ["bot", "m-idle"], out["off"]          # a mood switched off: the plain pose


def test_the_robots_menu_saves_its_settings(run_ike):
    out = run_ike(r'''
def steps(ike, qapp, out):
    from ike import newtabmenu
    win = ike.windows[0]
    yield 600
    def rows(m):
        return [a.text() for a in m.actions() if not a.isSeparator()]
    def find(m, text):
        return [a for a in m.actions() if a.text() == text][0]
    m = newtabmenu.build(win, "robot")
    out["menu"] = rows(m)
    moods = find(m, "Moods").menu()
    out["moods"] = [[a.text(), a.isChecked()] for a in moods.actions()]
    find(moods, "Laughing, for fun facts").trigger()
    find(newtabmenu.build(win, "robot"), "Dance now and then").trigger()
    find(newtabmenu.build(win, "robot"), "Calm after a while").trigger()
    find(find(newtabmenu.build(win, "robot"), "Moods").menu(), "On guard, for warnings").trigger()
    find(find(newtabmenu.build(win, "robot"), "Moods").menu(), "Laughing, for fun facts").trigger()
    out["saved"] = [ike.config["newtab_robot_dance"], ike.config["newtab_robot_calm"], ike.config["newtab_robot_off"]]
    html = ike.shields.newtab_html()
    out["page"] = ['data-off="alert"' in html, 'data-dance="0"' in html, 'data-calm="0"' in html]
    find(newtabmenu.build(win, "robot"), "Show the robot").trigger()
    out["shown"] = [ike.config["newtab_robot"], 'id="mascot"' in ike.shields.newtab_html()]
''', settings={"welcome_done": True}, env=NO_NETWORK, timeout=90)
    assert out["menu"][:4] == ["Show the robot", "Dance now and then", "Calm after a while", "Moods"], out
    assert len(out["moods"]) == 8 and all(on for _t, on in out["moods"]), out["moods"]
    assert out["saved"] == [False, False, ["alert"]], out["saved"]
    assert out["page"] == [True, True, True], out["page"]
    assert out["shown"] == [False, False], out["shown"]


def test_still_with_reduced_motion(run_ike):
    """Reduced motion asked: the mood's pose, nothing running, no loop started."""
    out = run_ike(JS + r'''
import json
def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield from load(view, "ike:newtab")
    yield 1500
    out["look"] = json.loads((yield from js(view, LOOK)))
    out["run"] = json.loads((yield from js(view, RUNNING)))
''' + "LOOK = %r\nRUNNING = %r\n" % (LOOK, RUNNING), settings={"ui_effects": True, "welcome_done": True},
                  env=dict(NO_NETWORK, IKE_REDUCED_MOTION="1"), timeout=90)
    assert out["look"]["robot"] and out["look"]["cls"].startswith("bot m-"), out
    assert "go" not in out["look"]["cls"].split() and "live" not in out["look"]["box"], out
    assert out["run"]["robot"] == 0, out["run"]


def test_without_a_card_no_loop_runs_and_the_logo_rests_after_the_calm_time(run_ike):
    """No real card: the robot's still pose, no loop of its own on the processor, ever. With a calm time of
    3 s (IKE_TEST_CALM_MS) nothing runs in the page any more and the logo's light, lit once, rests until the
    page is used."""
    out = run_ike(JS + r'''
import json
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "ike:newtab")
    yield from js(view, "window.__lit = 0; new MutationObserver(function () { if (document.querySelector('.logo-glow')"
                        ".classList.contains('on')) __lit++; }).observe(document.querySelector('.logo-glow'),"
                        " {attributes: true, attributeFilter: ['class']}), 1")
    out["early"] = json.loads((yield from js(view, RUNNING)))
    out["kind"] = yield from js(view, "[ikeRobot.kind(), document.querySelectorAll('#mascot canvas').length]")
    yield 9000
    out["rest"] = json.loads((yield from js(view, RUNNING)))
    out["box"] = (yield from js(view, "document.getElementById('mascot').className"))
    out["lit"] = yield from js(view, "__lit")
    yield 3000
    out["lit_later"] = yield from js(view, "__lit")
    yield from js(view, "window.dispatchEvent(new PointerEvent('pointermove')), 1")
    yield 2500
    out["woken"] = yield from js(view, "__lit")
    win.add_tab("about:blank")
    yield 800
    win.set_current(view)
    yield 1200
    out["again"] = json.loads((yield from js(view, RUNNING)))
''' + "RUNNING = %r\n" % RUNNING, settings={"ui_effects": True, "welcome_done": True},
                  env=dict(MOVING, IKE_TEST_CALM_MS="3000"), timeout=120)
    assert out["early"]["robot"] == 0 and out["kind"] == ["svg", 0], out    # the still pose, no canvas
    rest = out["rest"]
    assert rest["robot"] == 0 and rest["page"] == 0 and rest["held"] == 0 and not rest["lit"], rest
    assert "live" not in out["box"].split(), out["box"]
    assert out["lit"] == 1 and out["lit_later"] == 1, out              # the logo's show once, then at rest
    assert out["woken"] >= 2, out                                      # used again: it lights again
    assert out["again"]["robot"] == 0, out["again"]                    # shown again: still no loop on the processor


# the robot's corner of the page, in the view's pixels
CORNER = """(function () {
  var b = document.getElementById('mascot').getBoundingClientRect();
  return [Math.max(0, Math.floor(b.left)), 0, Math.ceil(b.right), Math.ceil(b.bottom) + 20];
})()"""
# who draws the robot: the card or the SVG, its canvas, the SVG shown, the robot's own animations running
WHO = """JSON.stringify((function () {
  var m = document.getElementById('mascot'), b = m.querySelector('.bot');
  return {kind: ikeRobot.kind(), canvas: m.querySelectorAll('canvas').length, svg: getComputedStyle(b).display !== 'none',
          running: m.getAnimations({subtree: true}).filter(function (a) { return a.playState === 'running'; }).length};
})())"""
# the pictures the page asks for from now on (the robot's and anything else's)
COUNT = ("window.__frames = 0; if (!window.__counted) { window.__counted = true; var raf = window.requestAnimationFrame;"
         " window.requestAnimationFrame = function (f) { __frames++; return raf.call(window, f); }; } 1")
LOSE = "document.querySelector('#mascot canvas').getContext('webgl').getExtension('WEBGL_lose_context').loseContext(), 1"
MOODS = ["wave", "alert", "serious", "party", "dance", "laugh", "explain", "friendly", "step", "rest"]

CARD_STEPS = JS + r'''
import json
def steps(ike, qapp, out):
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    yield from load(view, "ike:newtab")
    yield 1200
    box = yield from js(view, CORNER)

    def grab():
        return view.grab().toImage().copy(box[0], box[1], box[2] - box[0], box[3] - box[1])

    def apart(a, b, by=40):            # the pixels that differ between two pictures
        n = 0
        for y in range(a.height()):
            for x in range(a.width()):
                p, q = a.pixelColor(x, y), b.pixelColor(x, y)
                n += max(abs(p.red() - q.red()), abs(p.green() - q.green()), abs(p.blue() - q.blue())) > by
        return n

    def lit(a):                        # the robot's pixels: not the page's own colour
        bg, n = a.pixelColor(1, a.height() - 2), 0
        for y in range(a.height()):
            for x in range(a.width()):
                p = a.pixelColor(x, y)
                n += max(abs(p.red() - bg.red()), abs(p.green() - bg.green()), abs(p.blue() - bg.blue())) > 40
        return n

    out["moving"] = json.loads((yield from js(view, WHO)))
    yield from js(view, COUNT)
    yield 1000
    out["frames"] = yield from js(view, "__frames")
    # each mood: its pose and a moment of its loop, held
    out["moods"] = {}
    for m in MOODS:
        yield from js(view, "ikeRobot.show(%r, 0), 1" % m)
        yield 300
        a = grab()
        yield from js(view, "ikeRobot.show(%r, 700), 1" % m)
        yield 300
        b = grab()
        out["moods"][m] = [lit(a), apart(a, b)]
        if m == "serious":
            card = a
    # said again: it moves for the calm time, then rests: no picture asked for any more, but a blink now and then
    yield from js(view, "ikeRobot.say('wave', true), 1")
    yield 6500
    out["resting"] = json.loads((yield from js(view, WHO)))
    yield from js(view, COUNT)
    yield 3000
    out["rest"] = yield from js(view, "__frames")
    # the pointer on it: it moves again
    yield from js(view, "document.getElementById('mascot').dispatchEvent(new PointerEvent('pointerenter')), " + COUNT)
    yield 1000
    out["woken"] = yield from js(view, "__frames")
    # the card lost: the SVG's still pose, no loop on the processor; the same drawing as the card's
    yield from js(view, LOSE)
    yield 500
    yield from js(view, "ikeRobot.show('serious', 0), 1")
    yield 1200
    out["lost"] = json.loads((yield from js(view, WHO)))
    svg = grab()
    out["same"] = [lit(svg), lit(card), apart(svg, card, 60)]
'''


def test_the_card_draws_the_robot(run_ike):
    """With a card: the robot drawn on a canvas, the SVG unseen and no animation of it running while it moves;
    each mood's pose and loop; rests after the calm time (3 s: no picture asked for but a blink's few), wakes
    on the pointer; the card lost: the SVG's still pose, the same drawing as the card's."""
    script = CARD_STEPS
    for name in ("CORNER", "WHO", "COUNT", "LOSE", "MOODS"):
        script = script.replace(name, repr(globals()[name]))
    out = run_ike(script, settings={"ui_effects": True, "welcome_done": True, "newtab_weather": False},
                  env=dict(MOVING, IKE_TEST_CALM_MS="3000", **CARD), timeout=240)
    moving = out["moving"]
    assert moving == {"kind": "gl", "canvas": 1, "svg": False, "running": 0}, moving
    assert out["frames"] > 20, out                                     # the card draws it at the screen's rhythm
    for m, (pixels, moved) in out["moods"].items():
        # drawn, and its loop moves it (serious has none: it only breathes, slowly)
        assert pixels > 3000 and (moved > 20 or m == "serious"), (m, out["moods"])
    assert out["resting"]["kind"] == "gl" and out["resting"]["running"] == 0, out
    assert out["rest"] <= 60, out                                      # at most one blink's pictures in 3 s
    assert out["woken"] > 20, out
    assert out["lost"] == {"kind": "svg", "canvas": 0, "svg": True, "running": 0}, out
    svg, card, far = out["same"]
    assert svg > 3000 and abs(card - svg) < svg * 0.05 and far < svg * 0.05, out
