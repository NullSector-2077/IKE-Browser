"""The name's light drawn by the graphics card (1.1.46, the owner: "logo, scritta e pianeta" on the
card with "Use the graphics card for everything possible"). Under the new tab page's logo the name
lights up in the logo's pulse: a band runs along it and its K turns. With the switch on, where a card
draws the logo's light, the card draws the name's too, from the same CSS, and the name's lit copy and
turning K stay unseen; with the switch off, or once the card is lost, the CSS's own animations draw it
as before. Here a card drawn by the processor stands in for a real one (IKE_TEST_SOFT_CARD). Drawn for
real offscreen; nothing reaches the network."""

import pytest
from test_newtab_earth import CARD, NO_NETWORK
from test_security import JS

# the name's place on the page
PLACE = """(function () {
  var b = document.querySelector('h1[data-el="name"]').getBoundingClientRect();
  return [Math.floor(b.left), Math.floor(b.top), Math.ceil(b.right), Math.ceil(b.bottom)];
})()"""
LOSE = ("document.querySelector('h1 canvas.wm-card').getContext('webgl')"
        ".getExtension('WEBGL_lose_context').loseContext(), 1")
SEEN = ("[ikeLogo.nameKind(), !!document.querySelector('h1 canvas'),"
        " Array.prototype.map.call(document.querySelectorAll('h1 .wm-glow, h1 .wm-k'), function (n) {"
        " return n.style.visibility; })]")
# the band before the K, the band over the K as it turns, the K half way round, the band's end
MOMENTS = [1350, 1500, 1750, 1950]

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

    def held(t):                            # the name in one moment of the pulse
        yield from js(view, "ikeLogo.show(%d), 1" % t)
        yield 600
        return view.grab().toImage().copy(place[0], place[1], place[2] - place[0], place[3] - place[1])

    def apart(a, b, by=2):                  # the pixels that differ between two pictures
        n = 0
        for y in range(a.height()):
            for x in range(a.width()):
                p, q = a.pixelColor(x, y), b.pixelColor(x, y)
                n += max(abs(p.red() - q.red()), abs(p.green() - q.green()), abs(p.blue() - q.blue())) > by
        return n

    out["seen"] = yield from js(view, SEEN)
    rest = yield from held(-1)
    pictures = []
    for t in MOMENTS:
        pictures.append((yield from held(t)))
    out["out"] = apart(rest, (yield from held(-1)))
    if out["seen"][0] == "gl":
        yield from js(view, LOSE)
        yield 500
        out["after"] = yield from js(view, SEEN)
    out["lit"] = []
    for t, first in zip(MOMENTS, pictures):
        css = yield from held(t)
        out["lit"].append([apart(rest, first), apart(rest, css), apart(first, css, 60)])
'''


@pytest.mark.parametrize("asked", [True, False])
def test_the_card_draws_the_name_only_when_asked(run_ike, asked):
    script = STEPS
    for name in ("PLACE", "LOSE", "SEEN", "MOMENTS"):
        script = script.replace(name, repr(globals()[name]))
    out = run_ike(script, settings={"ui_effects": True, "welcome_done": True, "newtab_weather": False,
                                    "gpu_all": asked},
                  env=dict(NO_NETWORK, **CARD), timeout=240)
    assert out["seen"] == (["gl", True, ["hidden", "hidden"]] if asked else ["css", False, ["", ""]]), out
    assert out["out"] == 0, out                                     # all out again after a moment's light
    if asked:
        assert out["after"] == ["css", False, ["", ""]], out        # the card lost: the CSS, seen again
    for first, css, far in out["lit"]:
        # each moment lit, and the card's drawing the CSS's light: as much of it, hardly a pixel far off
        assert css > 150 and abs(first - css) < css * 0.05 and far < css * 0.02, out
