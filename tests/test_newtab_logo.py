"""1.1.31 (the owner): the logo's circuit lights up while the new tab page is shown: a light of about
3 s, then 2 s of rest, light on the computer: one pulse moved on by the page 24 times a second, nothing
at all between two pulses, none in a tab that is not shown, none without the interface's effects.
1.1.36 (performance audit): calm, the light rests after six pulses until the page is used again."""

from test_security import JS

STEPS = JS + r'''
def steps(ike, qapp, out):
    import time
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "ike:newtab")
    probe = """(function () {
      var g = document.querySelector('.logo-glow');
      if (!window.__seen) {
        window.__seen = {on: 0, frames: 0, idle: 0, running: 0};
        new MutationObserver(function () { if (g.classList.contains('on')) __seen.on++; })
          .observe(g, {attributes: true, attributeFilter: ['class']});
        (function f() { __seen.frames++; requestAnimationFrame(f); })();
      }
      return {shown: getComputedStyle(g).display, on: __seen.on, hidden: document.hidden,
              running: document.getAnimations().filter(function (a) { return a.playState === 'running'; }).length};
    })()"""
    out["start"] = yield from js(view, probe)
    yield 9000
    out["shown"] = yield from js(view, probe)
    # between two pulses nothing runs, and nothing of the pulses before stays on the logo (1.1.35: their
    # paused animations stayed, piled up, and the old rim's fade-out hid the next pulses' rim)
    idle = []
    for _ in range(40):
        r = yield from js(view, "[document.querySelector('.logo-glow').classList.contains('on'), document.getAnimations().filter(function (a) { return a.playState === 'running'; }).length, document.querySelector('.logo-glow').getAnimations({subtree: true}).length]")
        idle.append(r)
        yield 100
    out["idle"] = idle
    # another tab in front: this one is hidden, and its logo does nothing
    win.add_tab("about:blank")
    yield 1000
    before = (yield from js(view, probe))["on"]
    yield 9000
    after = yield from js(view, probe)
    out["hidden"] = [before, after["on"], after["hidden"]]
    # 1.1.36 (performance audit, R-NT2): shown again, the light pulses from the start, rests after six
    # pulses until the page is used, then lights up again
    win.set_current(view)
    yield 40000
    a = (yield from js(view, probe))["on"]
    yield 8000
    b = (yield from js(view, probe))["on"]
    yield from js(view, "window.dispatchEvent(new PointerEvent('pointermove')), 1")
    yield 5000
    c = (yield from js(view, probe))["on"]
    out["rest"] = [after["on"], a, b, c]
'''


def test_the_logo_lights_up_only_while_shown(run_ike):
    out = run_ike(STEPS, settings={"ui_effects": True, "welcome_done": True, "newtab_logo_calm": True},
                  env={"IKE_REDUCED_MOTION": "0", "IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=180)
    assert out["start"]["shown"] == "block", out["start"]
    assert out["shown"]["on"] >= 2, out["shown"]                    # a pulse, 2 s of rest, a pulse
    assert all(r[1] == 0 for r in out["idle"]), out["idle"]          # never left running by itself
    assert any(not r[0] for r in out["idle"]), out["idle"]           # and a rest between the pulses
    assert all(r[2] == 0 for r in out["idle"] if not r[0]), out["idle"]     # the rest holds none of the pulse
    b, a, hidden = out["hidden"]
    assert hidden is True and a - b <= 1, out["hidden"]
    shown, rested, still, woken = out["rest"]
    assert rested - shown >= 5, out["rest"]            # it pulsed again, as before
    assert still == rested, out["rest"]                # then rested: no pulse in 8 s
    assert woken - still >= 1, out["rest"]             # and lights up again when the page is used


def test_no_light_without_the_effects(run_ike):
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield from load(view, "ike:newtab")
    yield 5000
    out["r"] = yield from js(view, "[getComputedStyle(document.querySelector('.logo-glow')).display, document.querySelector('.logo-glow').classList.contains('on'), document.body.className]")
''', settings={"ui_effects": False, "welcome_done": True}, env={"IKE_TEST_WEATHER": "http://127.0.0.1:9"}, timeout=90)
    assert out["r"][0] == "none" and out["r"][1] is False, out["r"]


def test_the_pulse_runs_the_rim_the_circuit_and_the_letters_in_order():
    """1.1.34 (the owner): in the same pulse, the circuit's light as before, two lights on the logo's
    rim meeting at the bottom as the circuit's meet in the middle, then I, K and E lighting in turn."""
    import re

    from conftest import APP
    page = (APP / "ike" / "resources" / "newtab.html").read_text("utf-8")
    glow = page[page.index('<svg class="logo-glow"'):page.index("</svg>", page.index('<svg class="logo-glow"'))]
    # the circuit's light is all there (traces, the meeting in the middle, the pads)
    for part in ('class="lg-t lg-far"', 'class="lg-t lg-core"', 'class="lg-meet lg-core"', 'class="lg-pads lg-core"'):
        assert part in glow, part
    # the rim: two halves from the top (627, 31.5) to the bottom, each a white head with its soft edge and
    # a trail of two strokes, a short brighter one and a longer fainter one (1.1.34: no halo, no many
    # dashes - they took the engine's shared memory, the page stopped answering in a container's 64 MB)
    assert glow.count('d="M627 31.5 H868') == glow.count('d="M627 31.5 H386') == 4
    assert glow.count('class="lg-r-glow"') == 2
    assert "H386 L31.5 868 V386 L386 31.5 H627" in glow           # the whole round, back to the top
    assert 'class="lg-r-trail"' in glow and 'class="lg-r-head"' in glow and 'lg-r-halo' not in glow
    assert glow.count('class="lg-r-long"') == 2
    assert 'feGaussianBlur' not in glow and '<mask' not in glow          # light on the computer (the measure)
    assert 'class="lg-r-meet" cx="627" cy="1222.5"' in glow
    # the letters: I first, then K, then E, after the meeting in the middle (1.217 s)
    delays = {k: float(v) for k, v in re.findall(r'class="lg-([ike])" d="[^"]*" style="animation-delay:([\d.]+)s"', glow)}
    assert delays and 1.217 < delays["i"] < delays["k"] < delays["e"], delays
    # the name's light: one animation for both layers of its mask (1.1.35: a second one for the K's hole set
    # the same mask-position after it, and the light never ran)
    name_rule = page[page.index(".wm-glow.on{animation:"):].split("}", 1)[0]
    assert "ike-wm " in name_rule and "," not in name_rule, name_rule
    for rule in (".logo-glow.on .lg-rim path{animation:", ".logo-glow.on .lg-letters path{animation:",
                 ".logo-glow.on .lg-t path{animation-name:ike-trace"):
        assert rule in page, rule
