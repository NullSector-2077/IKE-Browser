"""The address bar's moving lights, drawn by the graphics card.

1.1.44 (the owner: "tutti gli effetti grafici di ike passino per la gpu ... la
cpu deve fare l'essenziale per il funzionamento del browser", "belli
dettagliati senza risparmiare"): the loading line, the pulses round the
shield's octagon and the light on its number's rails are a few shapes that
move at every picture. Painted by the processor, each picture is a repaint of
their widget; here each is one small program the card runs for every pixel
(SHADERS) on a see-through sheet laid over its widget (Sheet), 60 times a
second, and the processor only hands it a few numbers. Where no card draws the
window (real_card, opengl_window), or a program does not start on it, there is
no sheet and the widgets paint their lights themselves, as before. Who draws
them, and why not the card, is said once on the standard error (_say).
1.1.46: with "Use the graphics card for everything possible" on (everything), a
sheet is also tried in a window the web engine did not put together with
OpenGL: the sheet makes it so.
1.1.48: the Cyber Effects (cybereffects.py) are drawn on sheets of this kind too, with their own
programs (Sheet.source) and clock (Sheet.seconds); what they say on the standard error is their own line
(_say's lights), so it never changes what Settings says of the bars.
"""

import ctypes
import math
import os
import re
import sys
import time

from PyQt6.QtCore import QByteArray, QEvent, QPoint, QPointF, Qt, QTimer
from PyQt6.QtGui import QSurface, QSurfaceFormat, QVector2D, QVector3D, QVector4D
from PyQt6.QtOpenGLWidgets import QOpenGLWidget
from PyQt6.QtWidgets import QWidget

FRAME_MS = 16                    # 60 pictures a second: the card's rhythm
SOFT = re.compile("swiftshader|llvmpipe|softpipe|software", re.I)     # the processor in a card's place
GL_RENDERER, GL_COLOR_BUFFER_BIT, GL_TRIANGLE_STRIP, GL_FLOAT = 0x1F01, 0x4000, 5, 0x1406

VERTEX = "attribute vec2 aAt; void main() { gl_Position = vec4(aAt, 0., 1.); }"

# What every program starts with: where the pixel is on the sheet (px from its top left corner) and the
# lights laid one over the other. The windows' compositor wants the colour not yet multiplied by its
# alpha, so shown() divides it back.
HEAD = """
#ifdef GL_ES
precision highp float;
#endif
uniform vec3 uSize;              // the sheet's width and height, and the screen's pixels in one of its own
uniform vec2 uShift;             // how far Qt moved the sheet to put it on whole screen pixels (screen pixels)
uniform float uT;                // seconds
vec4 lit;
// in the window's own pixels, as Qt shows the sheet: at a scale of 125 % or 150 % its place and height are
// not whole screen pixels and Qt rounds them; the effects were up to two thirds of a pixel off the middle
// of what they round
vec2 here() { return (vec2(gl_FragCoord.x, floor(uSize.y * uSize.z + .5) - gl_FragCoord.y) + uShift) / uSize.z; }
void light(vec3 c, float a) { a = clamp(a, 0., 1.); lit = vec4(lit.rgb * (1. - a) + c * a, lit.a * (1. - a) + a); }
void shown() { gl_FragColor = vec4(lit.rgb / max(lit.a, .0001), lit.a); }
float edge(float d, float w) { return smoothstep(w + .6, w - .6, d); }
float chance(float n) { return fract(sin(n * 91.345) * 47453.5453); }
"""

SHADERS = {
    # The loading line: a faint track, the bar as far as the page has got, light running along it to a
    # white-hot head, the head's halo, a glow that fades behind it and sparks it leaves on its way.
    "line": """
uniform vec3 uLine;              // where the page has got (0..1), how much is seen (0..1), 1 while it moves
uniform vec3 uColour;
float bar(vec2 p, float x0, float x1) { return length(vec2(p.x - clamp(p.x, x0, x1), p.y - 3.)) - 2.; }
void main() {
    lit = vec4(0.);
    vec2 p = here();
    float seen = uLine.y, moves = uLine.z, x0 = 3., x1 = uSize.x - 3.;
    float end = max(x0 + 2., mix(x0, x1, uLine.x)), back = max(end - p.x, 0.);
    float near = exp(-back / 16.), far = exp(-back / 150.), d = bar(p, x0, end);
    light(uColour, .11 * seen * edge(bar(p, x0, x1), 0.));
    light(mix(uColour, vec3(1.), .3 * near), moves * seen * .45 * far * exp(-max(d, 0.) / 2.6) * step(p.x, end + 9.));
    // the sparks: born at the head, they drift back and down and go out
    float u = back / 13. - uT * 2.6, n = floor(u);
    vec2 s = vec2((fract(u) - .5) * 13., p.y - 3. - (1. + 8. * chance(n)) * (1. - exp(-back / 40.)));
    light(mix(uColour, vec3(1.), .6), moves * seen * step(.35, chance(n + .5)) * step(.5, back) * exp(-back / 60.)
          * (.6 + .4 * sin(uT * 20. + n * 7.)) * exp(-dot(s, s) / 1.1));
    float flow = pow(.5 + .5 * sin((p.x - uT * 260.) / 22.), 6.) * far;
    light(mix(uColour, vec3(1.), moves * (.75 * near + .25 * flow)), seen * edge(d, 0.));
    vec2 h = p - vec2(end, 3.);
    float r = dot(h, h) / (1. + .15 * sin(uT * 9.));
    light(mix(uColour, vec3(1.), .5), moves * seen * .7 * exp(-r / 30.));
    light(vec3(1.), moves * seen * exp(-r / 3.));
    shown();
}
""",
    # The shield (interference.py's two pulses round the octagon's rim and shieldpanel.py's light on the
    # number's rails): comets with a tail that thins out, a halo, a hot head, and the rim's light, the
    # inner pulse and the wave where the pulses meet. 1.1.45 (the owner, on 1.1.44: nothing looked new
    # round the octagon and on the rails): the rails' light is a comet too, the rail wakes under it, it
    # leaves sparks and lights the far end's node where it turns; back at the octagon it is taken in:
    # from where each rail meets the rim, round it to a flash on the far side and a wave that leaves it.
    "shield": """
uniform vec2 uRim[10];           // the octagon's rim from the middle of its top edge, clockwise, back to it
uniform vec4 uOct;               // its centre, its half side, the heads' size (of the rim's width)
uniform vec4 uPulse;             // the cycle's phase, the strength, how near a meeting, the rim's width
uniform vec4 uHeads;             // where the two heads are
uniform vec2 uRooms;             // how far each head's glow may reach
uniform vec4 uGlow;              // the style's glow and its alpha, its trail (of the rim) and its alpha
uniform vec4 uMeet;              // the style's faint rim, its light at a meeting, inner pulse and wave
uniform vec3 uColour;
uniform vec3 uCore;
uniform vec2 uRail[6];           // the two rails, three points each, from the octagon's end
uniform vec4 uTrail;             // the rails' light: its head and tail (of the rail), the rail's width, 1 while it runs
uniform vec3 uTrailColour;
uniform float uCharge;           // the octagon taking the rails' light in: how far on (0..1; none below 0)
void pulse(float dir, vec2 head, float room, float s, float d, float run) {
    float k = uPulse.y, bump = uPulse.z, stroke = uPulse.w;
    float fade = 1. - fract((fract(uPulse.x * dir) - s) * dir) / uGlow.z;
    if (fade > 0.) {
        float w = stroke * (.55 + .75 * fade) * .65, a = k * uGlow.w * fade * fade;
        float shimmer = .85 + .15 * sin((1. - fade) * uGlow.z * run * 1.3 - uT * 18.);
        light(uColour, .35 * a * exp(-d * d / (w * w * 6.)));
        light(mix(uColour, uCore, pow(fade, 8.) * smoothstep(w, 0., d)), a * shimmer * edge(d, w));
    }
    float far = length(here() - head), r = max(stroke, min(stroke * (uGlow.x + .6 * bump), room)), h = stroke * uOct.w;
    light(uColour, k * (uGlow.y + .2 * bump) * pow(max(0., 1. - far / r), 1.5));
    light(uCore, k * .95 * edge(far, h));
    light(vec3(1.), k * .8 * exp(-far * far / (h * h * .35)));
}
void rail(vec2 a, vec2 b, vec2 c, vec2 p) {
    vec2 ab = b - a, bc = c - b, far = p - c;
    float l1 = length(ab), l2 = length(bc), len = l1 + l2;
    float t1 = dot(p - a, ab) / (l1 * l1), t2 = dot(p - b, bc) / (l2 * l2);
    float h1 = clamp(t1, 0., 1.), h2 = clamp(t2, 0., 1.);
    float d1 = length(p - a - ab * h1), d2 = length(p - b - bc * h2);
    float d = min(d1, d2), along = (d1 < d2 ? h1 * l1 : l1 + h2 * l2) / len;
    float lo = min(uTrail.x, uTrail.y), hi = max(uTrail.x, uTrail.y), w = uTrail.z * .65;
    // the rail ends flat: no light past its two ends
    float on = smoothstep(-.5, .5, t1 * l1) * smoothstep(.5, -.5, (t2 - 1.) * l2);
    float f = on * clamp((along - uTrail.y) / (uTrail.x - uTrail.y), 0., 1.) * step(lo, along) * step(along, hi);
    // how far behind the head (px), how much of the light is on the rail, how much past its far end
    float back = (uTrail.x - along) * sign(uTrail.x - uTrail.y) * len;
    float there = clamp((min(hi, 1.) - max(lo, 0.)) / (hi - lo), 0., 1.), gone = clamp((hi - 1.) / (hi - lo), 0., 1.);
    // the rail wakes under the light, a wave along it
    light(uTrailColour, .3 * there * on * (.6 + .4 * sin(along * len * .9 - uT * 12.)) * edge(d, w));
    // the tail: its glow, and the light itself, shimmering, white towards the head
    light(uTrailColour, .38 * f * edge(d, w + 1.4) + .3 * f * exp(-d * d / 9.));
    light(mix(uTrailColour, vec3(1.), .7 * pow(f, 6.)), f * (.82 + .18 * sin(back * 1.7 - uT * 26.)) * edge(d, w + .2));
    // sparks the head leaves behind: they drift towards the number and go out
    float u = back / 5. - uT * 2.6, n = floor(u), inside = (p.y - a.y) * sign(uOct.y - a.y);
    vec2 s = vec2((fract(u) - .5) * 5., inside - (1. + 3.5 * chance(n)) * (1. - exp(-back / 9.)));
    light(mix(uTrailColour, vec3(1.), .6), on * there * step(.4, chance(n + .5)) * step(.5, back) * exp(-back / 16.)
          * exp(-dot(s, s) / .9));
    // the head: a halo and a white-hot core
    float head = smoothstep(-.06, .02, uTrail.x) * smoothstep(1.06, .98, uTrail.x), r = d * d + back * back;
    light(mix(uTrailColour, vec3(1.), .5), .7 * head * exp(-r / 14.));
    light(vec3(1.), head * exp(-r / 2.8));
    // the far end's node lights up while the light turns there
    light(mix(uTrailColour, vec3(1.), .7 * gone), gone * exp(-dot(far, far) / (2.5 + 5. * gone)));
}
void charge(vec2 p) {
    float c = uCharge, side = uOct.z, stroke = uPulse.w;
    vec2 q = p - uOct.xy, in0 = uRail[0] - uOct.xy, towards = vec2(sign(in0.x), 0.), opposite = q + towards * side;
    float m = max(max(abs(q.x), abs(q.y)), (abs(q.x) + abs(q.y)) * .7071068), off = m - side;
    // how far round the rim from the rails' side (1: opposite them), where the rails meet it, and how
    // far each pixel of the rim is from there (1: the far side)
    float turn = acos(clamp(dot(q, towards) / max(length(q), .001), -1., 1.)) / 3.1415927;
    float met0 = acos(clamp(dot(in0, towards) / length(in0), -1., 1.)) / 3.1415927;
    float way = abs(turn - met0) / (1. - met0), front = c * 1.7, behind = front - way;
    float along = behind * (1. - met0) * 3.1415927 * side, tail = clamp(1. - behind / .7, 0., 1.) * step(0., behind);
    light(uTrailColour, .3 * tail * exp(-off * off / (stroke * stroke * 5.)));
    light(mix(uTrailColour, vec3(1.), .8 * pow(tail, 5.)), tail * edge(abs(off), stroke * .55));
    light(vec3(1.), step(front, 1.05) * exp(-(off * off + along * along) / 3.));
    // the two lights meet on the far side: a flash there, a wave that leaves the rim, a breath inside it
    float met = clamp((front - 1.) / .7, 0., 1.), left = 1. - met;
    light(mix(uTrailColour, vec3(1.), .6 * left), step(1., front) * left * left * exp(-dot(opposite, opposite) / (5. + 30. * met)));
    light(uTrailColour, step(1., front) * .55 * left * edge(abs(m - side * (1. + .2 * met)), max(.5, stroke * .3)));
    light(uTrailColour, .14 * sin(3.1415927 * c) * clamp((m / side - .62) / .38, 0., 1.) * step(m, side));
}
void main() {
    lit = vec4(0.);
    vec2 p = here();
    float k = uPulse.y, bump = uPulse.z, stroke = uPulse.w;
    if (k > 0.) {
        // the nearest point of the rim: how far it is, and how far round the rim
        float d = 1e9, s = 0., run = 0.;
        for (int i = 0; i < 9; i++) {
            vec2 a = uRim[i], ab = uRim[i + 1] - a;
            float l = length(ab), h = clamp(dot(p - a, ab) / (l * l), 0., 1.), e = length(p - a - ab * h);
            if (e < d) { d = e; s = run + h * l; }
            run += l;
        }
        // the octagon as a ring round its centre: 1 on the rim, less inside
        vec2 q = abs(p - uOct.xy);
        float m = max(max(q.x, q.y), (q.x + q.y) * .7071068), side = uOct.z;
        light(uColour, k * (uMeet.x + uMeet.y * bump) * edge(abs(m - side), stroke * .475));
        light(uColour, k * uMeet.z * bump * clamp((m / side - .62) / .38, 0., 1.) * step(m, side));
        float grown = side * (1.16 - .16 * bump);
        light(uColour, k * uMeet.w * bump * edge(abs(m - grown), max(.4, stroke * .225)));
        pulse(1., uHeads.xy, uRooms.x, s / run, d, run);
        pulse(-1., uHeads.zw, uRooms.y, s / run, d, run);
    }
    if (uCharge >= 0.) charge(p);
    if (uTrail.w > 0.) {
        rail(uRail[0], uRail[1], uRail[2], p);
        rail(uRail[3], uRail[4], uRail[5], p);
    }
    shown();
}
""",
}

_name = None                     # what draws OpenGL here, in its own words ("": it cannot be asked); asked once
_said = []                       # what _say has said already, the last answer last
BARS = "the bars' lights"        # whose lights _say speaks of, unless told otherwise
everything = False               # "Use the graphics card for everything possible", as this run started (app.py)


def _t(text):
    """text, marked for the language packs: said in English on the standard error, in the user's
    language in Settings (who_draws)."""
    return text


NOT_OPENGL = _t("the window is not put together with OpenGL")
SOFT_GL = _t("OpenGL is drawn by the processor here")
NO_CALLS = _t("OpenGL's calls are not to be had in this window")
REFUSED = _t('the card refused the program "%s"')


def _say(who, why="", name="", lights=BARS):
    """Once for each answer, on the standard error: who draws the lights (who None: nobody, they are
    not drawn), and why not the card (why: one of the texts above, name in its %s; never the card's
    name). For a computer where the lights look painted, or are missing, and nobody can look."""
    said = (who, why, name, lights)
    if said not in _said:
        text = why % name if name else why
        drawn = "drawn by the " + who if who else "not drawn"
        sys.stderr.write("I.K.E.: %s are %s%s\n" % (lights, drawn, text and ": " + text))
    else:
        _said.remove(said)
    _said.append(said)


def who_draws(widget):
    """(the card draws the lights of widget's window, why not, the name in why's %s), for Settings' line:
    as the last sheet of the bars found it; before any, as one would be tried there."""
    bars = [said for said in _said if said[3] == BARS]
    if bars:
        who, why, name, _lights = bars[-1]
        return who == "graphics card", why, name
    if known_soft() or not real_card():
        return False, SOFT_GL, ""
    if not opengl_window(widget) and not everything:
        return False, NOT_OPENGL, ""
    return True, "", ""


def is_card(name):
    """Is name a graphics card's (and not the processor's in its place)?"""
    # IKE_TEST_SOFT_CARD: the tests' card is drawn by the processor
    return bool(name) and (not SOFT.search(name) or bool(os.environ.get("IKE_TEST_SOFT_CARD")))


def real_card():
    """Is there a graphics card to draw with (and not the processor in its place)? Asked once."""
    global _name
    if _name is None:
        _name = _ask()
    return is_card(_name)


def known_soft():
    """Asked already, and it is the processor that draws OpenGL here. For the new tab page, which cannot
    ask by itself (the protection against fingerprinting gives every page, I.K.E.'s own too, another
    card's name): where this is not known yet, the engine's own refusal to draw WebGL with the
    processor is what keeps the page's lights off it."""
    return bool(_name) and not real_card()


# The few OpenGL calls used here: (what it gives back, what it takes).
_CALLS = {"glGetString": (ctypes.c_char_p, ctypes.c_uint), "glClear": (None, ctypes.c_uint),
          "glClearColor": (None,) + (ctypes.c_float,) * 4,
          "glDrawArrays": (None, ctypes.c_uint, ctypes.c_int, ctypes.c_int)}


class _Calls:
    """OpenGL's calls for a context, asked of the context itself. 1.1.46: Qt's ready-made sets are for
    some kinds of context only, and a window put together with another kind (the "core" one) had none:
    its lights were painted by the processor on a computer with a card."""

    def __init__(self, context):
        for name, (back, *takes) in _CALLS.items():
            at = context.getProcAddress(QByteArray(name.encode()))
            setattr(self, name, ctypes.CFUNCTYPE(back, *takes)(int(at)) if at else None)

    def glRenderer(self):
        return (self.glGetString(GL_RENDERER) or b"").decode("utf-8", "replace")


def _functions(context):
    """OpenGL's own calls for context, or None."""
    calls = _Calls(context)
    return calls if all(getattr(calls, name) for name in _CALLS) else None


def _today(vertex, fragment):
    """The two programs in the words a context that takes only today's (_modern) wants: the old words
    replaced in the text itself, not by the driver's preprocessor (whose rules differ from card to card)."""
    return ("#version 150\n" + vertex.replace("attribute ", "in "),
            "#version 150\nout vec4 ikeColour;\n" + fragment.replace("gl_FragColor", "ikeColour"))


def _modern(context):
    """Does context take only today's way of writing a program (no old words, an array's name kept)?"""
    return context.format().profile() == QSurfaceFormat.OpenGLContextProfile.CoreProfile


def _ask():
    from PyQt6.QtGui import QOffscreenSurface, QOpenGLContext
    context, surface = QOpenGLContext(), QOffscreenSurface()
    if not context.create():
        return ""
    surface.setFormat(context.format())
    surface.create()
    if not context.makeCurrent(surface):
        return ""
    gl = _functions(context)
    name = gl.glRenderer() if gl is not None else ""
    context.doneCurrent()
    return name or ""


def opengl_window(widget):
    """Is widget's window already put together with OpenGL (the web engine's pages make it so where it
    draws them with a card)? A sheet shows only there, and nothing is changed in a window that is not."""
    handle = widget.window().windowHandle()
    return handle is not None and handle.surfaceType() == QSurface.SurfaceType.OpenGLSurface


def _may_try(host):
    """May a sheet be tried over host? Not where its window is not put together with OpenGL (unless the
    user asked for the card everywhere: everything), nor where the processor is known to draw OpenGL.
    1.1.45: where what draws could not be asked apart from a window (real_card), a sheet is tried all
    the same and asks in its own window (1.1.44 gave up there, and the lights were painted on a
    computer that may have a card)."""
    real_card()
    if not opengl_window(host) and not everything:
        _say("processor", NOT_OPENGL)
    elif known_soft():
        _say("processor", SOFT_GL)
    else:
        return True
    return False


def sheet(host, shader, values):
    """The card's sheet over host, running shader with the numbers values() gives; made the first time it
    is asked for. None where no card draws host's window: host then paints its lights itself."""
    if getattr(host, "_card_sheet", None) is None and _may_try(host):
        host._card_sheet = Sheet(host, shader, values)
    return drawn(host)


def drawn(host):
    """host's sheet when the card draws its lights now, or None (nothing is made here)."""
    made = getattr(host, "_card_sheet", None)
    return made if made is not None and made.ok else None


def redraw_later(window):
    """Every widget of window painted again, whole, once the events of now are handled: what switching to
    another program does. 1.2.x (the owner, after three tries that repainted only round an effect: the
    toolbar's buttons turned black as pages loaded and round the effects, until the mouse passed over each
    one or another program was opened): when what the card draws comes or goes (a sheet, the page, a page's
    new surface), the window put together with it may go on showing parts of the window as if nothing was
    painted there, until they are painted again."""
    if window is None or getattr(window, "_redraw_pending", False):
        return
    window._redraw_pending = True

    def redraw():
        from PyQt6 import sip
        if sip.isdeleted(window):
            return
        window._redraw_pending = False
        for widget in (window, *window.findChildren(QWidget)):
            if widget.isVisible() and widget.window() is window:
                widget.update()
    QTimer.singleShot(0, redraw)


class Sheet(QOpenGLWidget):
    """A see-through sheet over host, of its size: at every picture the card runs one of SHADERS for each
    of its pixels, with the numbers values() gives then (a number, or 2 to 4 of them, or a list of points
    for each name of the program)."""

    def __init__(self, host, shader, values):
        super().__init__(host)
        self.ok = True                    # False once the card could not run the program
        self.pictures = 0                 # (for the tests)
        self._shader, self._values = shader, values
        self._program = self._gl = None
        self._since = time.monotonic()    # the program's seconds start here
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysStackOnTop)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._clock = QTimer(self)
        self._clock.setInterval(FRAME_MS)
        self._clock.timeout.connect(self.update)
        host.installEventFilter(self)
        self.setGeometry(host.rect())
        self.show()

    def showEvent(self, event):
        super().showEvent(event)
        redraw_later(self.window())

    def hideEvent(self, event):
        super().hideEvent(event)
        redraw_later(self.window())

    def run(self, on):
        """on: a picture at every FRAME_MS by itself (a light that never rests while it shows)."""
        if on and self.ok:
            if not self._clock.isActive():
                self._since = time.monotonic()
                self._clock.start()
        else:
            self._clock.stop()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(obj.rect())
        return False

    def _refused(self, program):
        """Why the card cannot draw this sheet (one of the texts above), or "": what draws this window is
        asked here (it may not have been told apart from a window), then the program is given to it."""
        global _name
        from PyQt6.QtOpenGL import QOpenGLShader
        self._gl = _functions(self.context())
        if self._gl is None:
            return NO_CALLS
        _name = self._gl.glRenderer()
        if not is_card(_name):
            return SOFT_GL
        kinds = QOpenGLShader.ShaderTypeBit
        vertex, fragment = VERTEX, self.source()
        if _modern(self.context()):
            vertex, fragment = _today(vertex, fragment)
        if (not program.addShaderFromSourceCode(kinds.Vertex, vertex)
                or not program.addShaderFromSourceCode(kinds.Fragment, fragment)
                or not program.link()):
            return REFUSED
        return ""

    def source(self):
        """The program the card runs for each pixel."""
        return HEAD + SHADERS[self._shader]

    def seconds(self):
        """The program's time: from the light's start, and round again after 1000 s (small: the card's
        numbers are short)."""
        return (time.monotonic() - self._since) % 1000

    def _tell(self, why, name=""):
        """Says once who draws these lights, and why not the card (why: "" when it does)."""
        _say("processor" if why else "graphics card", why, name)

    def initializeGL(self):
        from PyQt6.QtOpenGL import QOpenGLBuffer, QOpenGLShaderProgram, QOpenGLVertexArrayObject
        program = QOpenGLShaderProgram(self)
        why = self._refused(program)
        if why:
            self._tell(why, self._shader if why == REFUSED else "")
            self._failed()
            return
        self._tell("")
        import array
        self._array = QOpenGLVertexArrayObject(self)       # a modern context draws nothing without one
        self._array.create()
        corners = array.array("f", (-1, -1, 1, -1, -1, 1, 1, 1)).tobytes()
        self._corners = QOpenGLBuffer()
        self._corners.create()
        self._corners.bind()
        self._corners.allocate(corners, len(corners))
        self._corners.release()
        self._program = program

    def _failed(self):
        """The card cannot run the program: no sheet from now on, the host paints its lights itself."""
        self.ok = False
        self.run(False)
        QTimer.singleShot(0, self.hide)
        QTimer.singleShot(0, self.parentWidget().update)

    def paintGL(self):
        gl, program = self._gl, self._program
        if program is None:
            return
        gl.glClearColor(0, 0, 0, 0)
        gl.glClear(GL_COLOR_BUFFER_BIT)
        program.bind()
        dpr = self.devicePixelRatioF()
        program.setUniformValue("uSize", QVector3D(self.width(), self.height(), dpr))
        place = QPointF(self.mapTo(self.window(), QPoint(0, 0))) * dpr
        # Qt puts the sheet on the screen's pixel nearest its place (qRound)
        program.setUniformValue("uShift", QVector2D(math.floor(place.x() + .5) - place.x(),
                                                    math.floor(place.y() + .5) - place.y()))
        program.setUniformValue("uT", float(self.seconds()))
        for name, value in self._values().items():
            _hand(program, name, value)
        self._array.bind()
        self._corners.bind()
        at = program.attributeLocation("aAt")
        program.enableAttributeArray(at)
        program.setAttributeBuffer(at, GL_FLOAT, 0, 2)
        gl.glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
        self._corners.release()
        self._array.release()
        program.release()
        self.pictures += 1


def _hand(program, name, value):
    """One of values()'s numbers to the card's program."""
    vector = {2: QVector2D, 3: QVector3D, 4: QVector4D}
    if isinstance(value, list):
        program.setUniformValueArray(name, [QVector2D(*point) for point in value])
    elif isinstance(value, tuple):
        program.setUniformValue(name, vector[len(value)](*value))
    else:
        program.setUniformValue(name, float(value))
