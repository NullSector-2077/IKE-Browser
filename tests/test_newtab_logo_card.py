"""The logo's light drawn by the graphics card (1.1.44, the owner: "voglio il massimo dettaglio ma
tutto sulla gpu"). On the new tab page the light that runs over the logo is described once, by the
page's CSS; where the engine draws with a graphics card, the card draws it from that description,
with a soft light of its own, and the SVG stays unseen; anywhere else, and when the card is lost,
the SVG's own animations draw it as before (tests/test_newtab_logo.py). Here a card drawn by the
processor stands in for a real one (IKE_TEST_SOFT_CARD). Drawn for real offscreen; nothing reaches
the network."""

import pytest
from test_newtab_earth import CARD, NO_NETWORK
from test_security import JS

# the logo's place on the page, with the little its light reaches past it
PLACE = """(function () {
  var b = document.querySelector('.logo-wrap').getBoundingClientRect(), m = 12;
  return [Math.floor(b.left) - m, Math.floor(b.top) - m, Math.ceil(b.right) + m, Math.ceil(b.bottom) + m];
})()"""
# is a pulse running now (the name lights with the logo, whoever draws the logo's light)
PULSE = "!!document.querySelector('h1 img.on')"
LOSE = ("document.querySelector('.logo-wrap canvas').getContext('webgl')"
        ".getExtension('WEBGL_lose_context').loseContext(), 1")
AFTER = ("[ikeLogo.kind(), !!document.querySelector('.logo-wrap canvas'),"
         " document.querySelector('.logo-glow').style.visibility]")

STEPS = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 860)
    view = win.current_view()
    view.load(QUrl("ike:newtab"))
    yield 1500
    place = yield from js(view, PLACE)

    def grab():
        return view.grab().toImage().copy(place[0], place[1], place[2] - place[0], place[3] - place[1])

    def held(t, plain=False):               # the light of one moment of the pulse
        yield from js(view, "ikeLogo.show(%d, %s), 1" % (t, "true" if plain else "false"))
        yield 600
        return grab()

    def apart(a, b, by=2, box=None):        # the pixels that differ between two pictures (box: in a part of them)
        n, (x0, y0, x1, y1) = 0, box or (0, 0, a.width(), a.height())
        for y in range(y0, y1):
            for x in range(x0, x1):
                p, q = a.pixelColor(x, y), b.pixelColor(x, y)
                n += max(abs(p.red() - q.red()), abs(p.green() - q.green()), abs(p.blue() - q.blue())) > by
        return n

    # a pulse left to itself: pictures while it runs, one when it is over (both waited for, not read
    # at a fixed moment: a slow computer starts and ends late)
    running, pulse = [], False
    for _ in range(60):
        yield 250
        on = yield from js(view, PULSE)
        if on and len(running) < 8:
            running.append(grab())
        if pulse and not on:
            break
        pulse = pulse or on
    yield 300
    over = grab()
    out["kind"] = yield from js(view, "ikeLogo.kind()")
    rest = yield from held(-1)
    out["running"] = max([apart(rest, p) for p in running] or [0])
    out["over"] = apart(rest, over)
    lit = yield from held(1700)
    out["lit"] = apart(rest, lit)
    out["out"] = apart(rest, (yield from held(-1)))
    if out["kind"] == "gl":
        # the card's drawing without its own additions, and then the SVG's, of the same moments: the
        # card is lost on the way, the SVG takes over
        out["own"] = apart((yield from held(1700, True)), lit)
        # the rim's two lights half way down the logo's sides: on the rim (from 6 to 57 of the logo's
        # 1254), and nothing of them on the face beside it (from 63; the grabs start 12 px before the logo)
        side, tall, px = (yield from held(900)), rest.height(), (rest.width() - 24) / 1254
        out["rim"] = apart(rest, side, 6, (13 + int(6 * px), tall * 2 // 5, 11 + int(57 * px), tall * 3 // 4))
        out["face"] = apart(rest, side, 6, (14 + int(63 * px), tall * 2 // 5, 18 + int(63 * px), tall * 3 // 4))
        plain = []
        for t in MOMENTS:
            plain.append((yield from held(t, True)))
        yield from js(view, LOSE)
        yield 500
        out["after"] = yield from js(view, AFTER)
        out["same"] = []
        for t, card in zip(MOMENTS, plain):
            svg = yield from held(t)
            out["same"].append([apart(rest, svg), apart(rest, card), apart(svg, card, 60)])
'''

MOMENTS = [500, 1250, 1700, 2300]           # the traces, the circuit's meeting, the letters and the grid, the rim's end


@pytest.mark.parametrize("kind", ["svg", "gl"])
def test_the_logo_lights_up_whoever_draws_it(run_ike, kind):
    script = STEPS
    for name in ("PLACE", "PULSE", "LOSE", "AFTER", "MOMENTS"):
        script = script.replace(name, repr(globals()[name]))
    out = run_ike(script, settings={"ui_effects": True, "welcome_done": True, "newtab_weather": False},
                  env=dict(NO_NETWORK, **(CARD if kind == "gl" else {})), timeout=240)
    assert out["kind"] == kind
    assert out["running"] > 300 and out["over"] == 0, out           # a pulse runs by itself, and ends dark
    assert out["lit"] > 3000 and out["out"] == 0, out               # a moment's light, and all out again
    if kind == "gl":
        assert out["own"] > 300, out                                # the card's own soft light
        # the owner: the rim's light "non è centrata bene, è troppo all'interno del bordo" (the card's
        # soft light went over the face): it stays on the rim
        assert out["rim"] > 20 and out["face"] == 0, out
        assert out["after"] == ["svg", False, ""], out              # the card lost: the SVG, seen again
        for svg, card, far in out["same"]:
            # the same light from the one description: as much of it lit, hardly a pixel far off
            assert svg > 300 and abs(card - svg) < svg * 0.2 and far < svg * 0.1, out
