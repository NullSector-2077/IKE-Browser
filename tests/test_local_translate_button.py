"""The fixed Translate action follows the document in front and respects reduced motion."""

import pytest
from test_security import JS
from test_translate_bar import site  # noqa: F401

BUTTON = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtGui import QColor, QPalette
    from ike import cyberfont

    win = ike.windows[0]
    home = win.current_view()
    pulse, action = win.translate_pulse, win.act_tb_translate
    original = action.icon().cacheKey()
    starts = []
    pulse.stateChanged.connect(lambda new, old: starts.append(1) if new == pulse.State.Running else None)

    def tinted():
        palette = win.nav.palette()
        k = cyberfont.k_colour(palette.window().color(), palette.windowText().color())
        image = action.icon().pixmap(32, 32).toImage()
        return any(image.pixelColor(x, y) == k for y in range(image.height()) for x in range(image.width()))

    # Detection in a background tab leaves the current page's button alone.
    view = win.add_tab(background=True)
    yield from load(view, "__SITE__/article")
    out["background"] = [getattr(view, "_ike_translation_available", False), len(starts),
                         action.icon().cacheKey() == original]
    win.set_current(view)
    out["timing"] = [pulse.loopCount(), pulse.totalDuration(), len(starts)]
    yield 2300
    out["steady"] = [tinted(), pulse.state().name, action.isChecked()]

    # An open page follows a live palette change without another animation.
    palette = win.nav.palette()
    dark = palette.window().color().lightnessF() > 0.5
    palette.setColor(QPalette.ColorRole.Window, QColor("black" if dark else "white"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("white" if dark else "black"))
    win.nav.setPalette(palette)
    out["theme_change"] = [tinted(), len(starts)]

    win.set_current(home)
    out["away"] = action.icon().cacheKey() == original
    win.set_current(view)
    out["return"] = [tinted(), len(starts), pulse.state().name]

    view._ike_translation_mode = ("http://127.0.0.1", "de", "it", "de")
    win._update_translation_button()
    out["translated"] = [tinted(), action.isChecked(), pulse.state().name]
    action.trigger()
    menu, _panel = win.panel_of("translate")
    out["clicked"] = [menu.isVisible(), action.isChecked()]
    menu.close()
    view._ike_translation_mode = None

    ike.config["translate_target"] = "de"
    yield from load(view, "__SITE__/same-language")
    out["same"] = [view._ike_translation_language, action.icon().cacheKey() == original,
                   action.isChecked(), len(starts), pulse.state().name]
    ike.config["translate_target"] = "it"
    ike.config["translate_never_sites"] = [view.url().host()]
    yield from load(view, "__SITE__/excluded")
    out["excluded"] = [action.icon().cacheKey() == original, len(starts), pulse.state().name]
    ike.config["translate_never_sites"] = []
    ike.config["ui_effects"] = False
    yield from load(view, "__SITE__/next")
    out["effects_off"] = [tinted(), len(starts), pulse.state().name]
'''


@pytest.mark.parametrize("reduced", [False, True])
def test_fixed_button_after_language_detection(run_ike, site, reduced):  # noqa: F811
    out = run_ike(BUTTON.replace("__SITE__", site), settings={"translate_target": "it", "ui_effects": True},
                  env={"IKE_REDUCED_MOTION": str(int(reduced))})
    starts = 0 if reduced else 1
    assert out["background"] == [True, 0, True]
    loops, duration, count = out["timing"]
    assert loops == 3 and 1800 <= duration <= 2200 and count == starts
    assert out["steady"] == [True, "Stopped", False]
    assert out["theme_change"] == [True, starts]
    assert out["away"] and out["return"] == [True, starts, "Stopped"]
    assert out["translated"] == [True, True, "Stopped"] and out["clicked"] == [True, True]
    assert out["same"] == ["de", True, False, starts, "Stopped"]
    assert out["excluded"] == [True, starts, "Stopped"]
    assert out["effects_off"] == [True, starts, "Stopped"]
