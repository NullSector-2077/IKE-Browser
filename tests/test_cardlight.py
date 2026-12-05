"""The address bar's lights on the graphics card (1.1.44, the owner: "tutti gli effetti grafici di ike
passino per la gpu", "la barra che scorre quando carichi un sito la voglio disegnata dalla gpu ... con
effetto scia"): the loading line, the pulses round the shield's octagon and the light on its number's
rails are drawn by the card on a see-through sheet (ike/cardlight.py), 60 times a second, where a card
draws the windows; anywhere else, and when the card cannot run a program, the bars paint them
themselves as before. And the new tab page, which cannot ask what draws, is told by the browser
where no real card does. The card here is Mesa's, drawn by the processor on an X display
(IKE_TEST_SOFT_CARD); nothing reaches the network."""

import http.server
import os
import subprocess
import sys
import threading
import time

import pytest
from conftest import APP

PROBE = """
import sys
sys.path.insert(0, sys.argv[1])
from PyQt6.QtWidgets import QApplication
from ike import cardlight
app = QApplication([])
print("card" if cardlight.real_card() else "none")
"""


@pytest.fixture
def slow_page():
    """A page whose body takes about four seconds to come."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<!doctype html><title>slow</title><body style='background:#14171a'>")
            for _ in range(20):
                self.wfile.write(b"<p>part</p>" + b" " * 2048)
                self.wfile.flush()
                time.sleep(0.2)

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % httpd.server_address[1]
    httpd.shutdown()


def card_screen(counts=True):
    """The environment of a screen whose windows the tests' card draws, or the test is skipped.
    counts: the tests' card, drawn by the processor, is taken for a real one."""
    import desktops
    env = {"DISPLAY": desktops.display() or "", "QT_QPA_PLATFORM": "xcb", "IKE_TEST_SOFT_CARD": "1"}
    probe = env["DISPLAY"] and subprocess.run([sys.executable, "-c", PROBE, str(APP)], env={**os.environ, **env},
                                              capture_output=True, text=True, timeout=60)
    if not probe or "card" not in probe.stdout:
        pytest.skip("no OpenGL on an X display here (Xvfb and Mesa)")
    if not counts:
        del env["IKE_TEST_SOFT_CARD"]
    return env


STEPS = r'''
from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication

from ike import cardlight


def lit(sheet, left=None):
    """How many of the sheet's pixels carry light now (left: only those before this x)."""
    img = sheet.grabFramebuffer()
    dpr = img.width() / max(1, sheet.width())
    return sum(1 for y in range(img.height()) for x in range(img.width() if left is None else int(left * dpr))
               if img.pixelColor(x, y).lightness() > 8)        # (the picture comes without its alpha: black is no light)


def loading(win, out, name):
    """Waits for the line of the page that is loading; what it is drawn by, and how."""
    line = win.loading_line
    for _ in range(40):
        yield 100
        if line.isVisible():
            break
    yield 600
    sheet = cardlight.drawn(line)
    seen = out[name] = {"shown": line.isVisible(), "sheet": sheet is not None, "height": line.height(),
                        "painted": line.painted}
    if sheet is None:
        return
    first = sheet.pictures
    yield 500
    seen["pictures"] = sheet.pictures - first
    # on the screen: the accent's colour along the bar, a white-hot head where the page has got
    img = win.screen().grabWindow(win.winId()).toImage()
    at = line.mapTo(win, QPoint(0, 3))
    end = 3 + (line.width() - 6) * line.value
    accent = QApplication.palette().color(QApplication.palette().ColorRole.Highlight)
    bar = img.pixelColor(at.x() + int(end / 3), at.y())
    seen["bar"] = max(abs(bar.red() - accent.red()), abs(bar.green() - accent.green()), abs(bar.blue() - accent.blue()))
    seen["head"] = max(img.pixelColor(at.x() + x, at.y()).lightness() for x in range(int(end) - 12, int(end) + 12))
    seen["past"] = img.pixelColor(at.x() + int(end) + 60, at.y()).lightness()
    seen["glow"] = lit(sheet) - lit(sheet, left=0)
    # its clock rests while the window is minimised
    win.showMinimized()
    yield 300
    seen["minimised"] = sheet._clock.isActive()
    win.showNormal()
    yield 300
    seen["back"] = sheet._clock.isActive()


def steps(ike, qapp, out):
    yield 1500
    win = ike.windows[0]
    b, line = win.shield_btn, win.loading_line
    out["card"] = cardlight.real_card()
    view = win.add_tab(PAGE)
    yield from loading(win, out, "line")
    for _ in range(80):                        # the page has come: the line leaves and its light rests
        if not view.loading and not line.isVisible():
            break
        yield 100
    sheet = cardlight.drawn(line)
    out["rest"] = [line.isVisible(), sheet is not None and sheet._clock.isActive()]

    # the shield: the light on its number's rails, then its pulses with it (the page's own green
    # confirmation over first; the window is told the state, as its diagnosis would tell it)
    yield win.CONFIRM_AFTER_MS + 300
    for _ in range(40):
        if not b.interference._running():
            break
        yield 100
    state = [None]
    win.interference_state = lambda view=None: (state[0], "")
    b.setText("12")
    for _ in range(60):
        if getattr(b, "_trail_at", None) is not None:
            break
        yield 100
    yield 300
    sheet = cardlight.drawn(b)
    shield = out["shield"] = {"sheet": sheet is not None, "rails rhythm": b._fx_timer.interval()}
    if sheet is not None:
        shield["rails lit"] = lit(sheet, left=b.icon_rect().left() - 2)
    state[0] = "serious"
    win.sync_interference()
    yield 300
    shield["rhythm"] = b.interference._timer.interval()
    frames = b.interference.frames
    yield 800
    shield["pulses"] = b.interference.frames - frames
    if sheet is not None:
        shield["lit"] = lit(sheet)
    state[0] = None
    win.sync_interference()
    for running in (True, False, True):        # the pulses end, then a run of the rails' light starts and ends
        for _ in range(60):
            yield 50
            if (getattr(b, "_trail_at", None) is not None) != running and not b.interference._running():
                break
    shield["trail"] = getattr(b, "trail_frames", 0)
    if sheet is not None:
        # 1.1.45: the octagon takes the light in, on its rim and not on the rails; then nothing is left
        yield 150
        top = b.rails()[0][0]
        rails = lit(sheet, left=(top[0].x() + top[-1].x()) / 2)       # the rails' far half: out of the rim's glow
        shield["taken in"] = [lit(sheet) - rails, rails]
        yield b.CHARGE_MS + 200
        shield["dark"] = lit(sheet)
        shield["at rest"] = not b._fx_timer.isActive()

    if out["card"]:
        # a program the card cannot run: no sheet, the line paints itself
        cardlight.SHADERS["line"] = "void main() { this is not a program }"
        other = ike.new_window()
        yield 1500
        other.add_tab(PAGE)
        yield from loading(other, out, "refused")
'''.replace("PAGE", "%r")

SETTINGS = {"https_only": False, "language": "en"}


def test_without_a_card_the_bars_paint_their_lights(run_ike, slow_page):
    out = run_ike(STEPS % (slow_page, slow_page), settings=SETTINGS, timeout=150)
    assert out["card"] is False, out
    assert out["line"]["shown"] and not out["line"]["sheet"], out
    assert out["line"]["height"] == 6 and out["line"]["painted"] > 0, out
    shield = out["shield"]
    assert not shield["sheet"] and shield["rhythm"] == 66 and shield["rails rhythm"] == 66, out
    assert shield["pulses"] > 3 and shield["trail"] > 3, out


def test_a_card_draws_the_bars_lights(run_ike, slow_page):
    out = run_ike(STEPS % (slow_page, slow_page), settings=SETTINGS, env=card_screen(), timeout=200)
    assert out["card"] is True, out
    line = out["line"]
    # the line: the card's, the bar and the light under it; the page's frames paint nothing here
    assert line["shown"] and line["sheet"] and line["height"] == 14 and line["painted"] == 0, out
    assert line["pictures"] > 5, out
    assert line["bar"] < 60 and line["head"] > 215 and line["past"] < 120 and line["glow"] > 200, out
    assert line["minimised"] is False and line["back"] is True, out
    assert out["rest"] == [False, False], out
    shield = out["shield"]
    assert shield["sheet"] and shield["rhythm"] == 16 and shield["rails rhythm"] == 16, out
    assert shield["pulses"] > 10 and shield["trail"] > 10, out
    assert shield["lit"] > 40 and shield["rails lit"] > 5, out
    assert shield["taken in"][0] > 20 and shield["taken in"][1] == 0, out
    assert shield["dark"] == 0 and shield["at rest"], out  # no pulse and no run: nothing left on the sheet
    refused = out["refused"]
    assert refused["shown"] and not refused["sheet"] and refused["painted"] > 0, out



# who draws the logo's light on the new tab page, what the page was told, and whether the engine would
# give the page a WebGL to draw with
UNASKED = STEPS[:STEPS.index("def steps(ike, qapp, out):")] + r'''
def steps(ike, qapp, out):
    cardlight._name = ""                       # what draws could not be asked apart from a window
    yield 1500
    win = ike.windows[0]
    win.add_tab(PAGE)
    yield from loading(win, out, "line")
    out["known"] = [bool(cardlight._name), cardlight.real_card(), cardlight.known_soft()]
    # Settings' line says who draws them
    from PyQt6.QtWidgets import QLabel
    dlg = win.open_settings("appearance")
    yield 400
    texts = [w.text() for w in dlg.findChildren(QLabel)]
    line = texts[texts.index("Bars' lights") + 1]
    out["settings"] = [True, line == "Graphics card", line.startswith("Processor: ")]
    dlg.close()
'''.replace("PAGE", "%r")


@pytest.mark.parametrize("counts", [True, False])
def test_a_sheet_asks_in_its_own_window_what_could_not_be_asked(run_ike, slow_page, counts):
    # 1.1.45: 1.1.44 gave up there, and painted the lights on a computer that may have a card
    out = run_ike(UNASKED % slow_page, settings=SETTINGS, env=card_screen(counts), timeout=150)
    line = out["line"]
    assert out["known"] == [True, counts, not counts], out
    assert out["settings"] == [True, counts, not counts], out
    assert line["shown"] and line["sheet"] is counts, out
    assert (line["painted"] == 0) is counts, out
    said = [text for text in out["_stderr"].splitlines() if text.startswith("I.K.E.: the bars' lights")]
    assert said == ["I.K.E.: the bars' lights are drawn by the " + (
        "graphics card" if counts else "processor: OpenGL is drawn by the processor here")], out


TOLD = """
def steps(ike, qapp, out):
    from ike import cardlight
    out["card"] = [cardlight.real_card(), cardlight.known_soft()]      # asked, as three seconds after the start
    view = ike.windows[0].current_view()
    yield from load(view, "ike:newtab")
    yield 1500
    out["page"] = yield from js(view, "[document.body.dataset.gl, ikeLogo.kind(),"
                                      " !!document.createElement('canvas').getContext('webgl')]")
"""


def test_the_page_is_told_where_the_processor_would_draw(run_ike):
    """The new tab page's lights (the logo's, the photo's) are the card's only where there is a real
    one. The page cannot tell by itself: the protection against fingerprinting gives it another card's
    name, as it gives every page. The browser reads what draws its own windows and tells the page; so
    even where the engine would hand the page a WebGL drawn by the processor (here: asked for by
    name), the page's SVG draws the light. And where the tests' card counts as real, the card does."""
    from test_newtab_earth import CARD, NO_NETWORK
    from test_security import JS
    settings = {"ui_effects": True, "welcome_done": True, "newtab_weather": False}
    flags = {"QTWEBENGINE_CHROMIUM_FLAGS": CARD["QTWEBENGINE_CHROMIUM_FLAGS"]}
    out = run_ike(JS + TOLD, settings=settings, env=dict(NO_NETWORK, **flags, **card_screen(counts=False)), timeout=120)
    assert out["card"] == [False, True] and out["page"] == ["none", "svg", True], out
    out = run_ike(JS + TOLD, settings=settings, env=dict(NO_NETWORK, **flags, **card_screen()), timeout=120)
    assert out["card"] == [True, False] and out["page"] == ["", "gl", True], out


KINDS = """
import json, sys
sys.path.insert(0, sys.argv[1])
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QSurfaceFormat
from PyQt6.QtWidgets import QApplication, QWidget
from ike import cardlight
if sys.argv[2] == "core":
    wanted = QSurfaceFormat()
    wanted.setVersion(3, 3)
    wanted.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(wanted)
if sys.argv[2] == "es":
    wanted = QSurfaceFormat()
    wanted.setRenderableType(QSurfaceFormat.RenderableType.OpenGLES)
    QSurfaceFormat.setDefaultFormat(wanted)
app = QApplication([])
host = QWidget()
host.resize(300, 8)
host.show()
sheets = {name: cardlight.Sheet(host, name, dict) for name in cardlight.SHADERS}
def look():
    line = sheets["line"]
    line._values = lambda: {"uLine": (1., 1., 1.), "uColour": (0., 1., 1.)}
    img = line.grabFramebuffer()
    lit = sum(img.pixelColor(x, y).lightness() > 8 for y in range(img.height()) for x in range(img.width()))
    print(json.dumps({"core": cardlight._modern(line.context()), "es": line.context().isOpenGLES(), "lit": lit,
                      "ok": {name: sheet.ok and sheet.pictures > 0 for name, sheet in sheets.items()}}))
    app.quit()
QTimer.singleShot(1500, look)
app.exec()
"""


@pytest.mark.parametrize("kind", ["old", "core", "es"])
def test_the_card_draws_in_every_kind_of_opengl_window(kind):
    # 1.1.46 (1.1.45 said "OpenGL's calls are not to be had in this window" on a computer with a card): a
    # window put together with the "core" kind of OpenGL, or with OpenGL ES, had its lights painted by the
    # processor
    import json
    env = {**os.environ, **card_screen()}
    done = subprocess.run([sys.executable, "-c", KINDS, str(APP), kind], env=env, capture_output=True, text=True, timeout=60)
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["core"] is (kind == "core") and out["es"] is (kind == "es"), (out, done.stderr)
    assert all(out["ok"].values()) and out["lit"] > 100, (out, done.stderr)
    assert "the bars' lights are drawn by the graphics card" in done.stderr, done.stderr
