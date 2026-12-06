"""The Cyber Effects' programs for the graphics card (1.1.48): GLSL, run for every pixel of an effect's sheet.

The owner approved them from a prototype ("living circuit"): light in the accent colour that runs along
I.K.E.'s circuit with a long trail that fades, a white-hot head with a halo and a bloom, a few sparks,
I.K.E.'s octagon where something is surrounded, and gold for the final click. Each program is written
for its own length (SECONDS); the effect's sheet (cybereffects.Flash) runs its clock faster or slower
to fit the effect's length and the user's speed. They start with cardlight.HEAD (where the pixel is,
the lights laid one over the other) and MORE (what they share); the processor hands them a few numbers
once, then only the time.
"""

# What every effect adds to cardlight.HEAD: the two colours, a segment, I.K.E.'s octagon and its box,
# the outline of a box from the middle of its left side, a stretch of time, and the comet every effect
# is made of (a trail that fades, a white-hot head, a halo and a bloom, a faint shade under it so that
# it still shows on a white page) and its sparks.
MORE = """
uniform vec3 uColour;            // the accent
uniform vec3 uGold;              // the second colour: a final click
const vec3 WHITE = vec3(1.);
const vec3 SHADE = vec3(.0, .03, .06);
float seg(vec2 p, vec2 a, vec2 b, out float h) {
    vec2 ab = b - a;
    h = clamp(dot(p - a, ab) / max(dot(ab, ab), .0001), 0., 1.);
    return length(p - a - ab * h);
}
float octagon(vec2 q, float side) { q = abs(q); return max(max(q.x, q.y), (q.x + q.y) * .7071068) - side; }
float plate(vec2 q, vec2 s, float c) {
    // I.K.E.'s octagon stretched to a box of half size s, its corners cut by c
    vec2 a = abs(q);
    return max(max(a.x - s.x, a.y - s.y), (a.x + a.y - (s.x + s.y - c)) * .7071068);
}
vec2 corner(int i, vec2 s, float c) {
    // the box's outline from the middle of its left side, clockwise on the screen (y goes down)
    if (i == 1) return vec2(-s.x, -s.y + c);
    if (i == 2) return vec2(-s.x + c, -s.y);
    if (i == 3) return vec2(s.x - c, -s.y);
    if (i == 4) return vec2(s.x, -s.y + c);
    if (i == 5) return vec2(s.x, s.y - c);
    if (i == 6) return vec2(s.x - c, s.y);
    if (i == 7) return vec2(-s.x + c, s.y);
    if (i == 8) return vec2(-s.x, s.y - c);
    return vec2(-s.x, 0.);
}
float rim(vec2 q, vec2 s, float c, out float along, out float total) {
    // how far q is from the box's outline, how far round it its nearest point is, and the outline's length
    float d = 1e9, run = 0.;
    along = 0.;
    for (int i = 0; i < 9; i++) {
        vec2 a = corner(i, s, c), b = corner(i + 1, s, c);
        float k, e = seg(q, a, b, k), m = length(b - a);
        if (e < d) { d = e; along = run + k * m; }
        run += m;
    }
    total = run;
    return d;
}
vec2 around(vec2 s, float c, float at) {
    // the point at distance at round the box's outline
    float run = 0.;
    for (int i = 0; i < 9; i++) {
        vec2 a = corner(i, s, c), b = corner(i + 1, s, c);
        float m = length(b - a);
        if (at <= run + m) return a + (b - a) * ((at - run) / max(m, .0001));
        run += m;
    }
    return corner(0, s, c);
}
float span(float t, float a, float b) { return clamp((t - a) / (b - a), 0., 1.); }
float ease(float x) { return x * x * (3. - 2. * x); }
float flash(float t, float at, float fade) { return step(at, t) * exp(-(t - at) / fade); }
void trail(vec3 c, float k, float back, float d, float w, float tail) {
    // a light's trail: back, how far behind the head (px, below 0 ahead of it); d, how far from its path;
    // w, its width. It fades, white-hot near the head, with a faint shade under it (it shows on white)
    float f = step(0., back) * exp(-max(back, 0.) / tail);
    light(SHADE, k * .1 * f * exp(-d * d / (w * w * 14.)));
    light(c, k * .45 * f * exp(-d * d / (w * w * 7.)));
    light(mix(c, WHITE, .8 * pow(f, 6.)), k * f * edge(d, w * (.3 + .7 * f)));
}
void glow(vec3 c, float k, float r, float w) {
    // its head, r the squared distance from it: a deeper ring (it shows on white too), a bloom, a halo
    // and a white-hot core
    light(c * .45, k * .4 * exp(-r / (w * w * 45.)));
    light(c, k * .35 * exp(-r / (w * w * 160.)));
    light(mix(c, WHITE, .55), k * .85 * exp(-r / (w * w * 14.)));
    light(WHITE, k * exp(-r / (w * w * 2.2)));
}
void comet(vec3 c, float k, float back, float d, float w, float tail) {
    // a light along a straight path: its trail and its head
    trail(c, k, back, d, w, tail);
    glow(c, k, d * d + back * back, w);
}
void sparks(vec2 p, vec2 at, float age, float n, float seed, vec3 c, float k, float reach) {
    // n sparks thrown from at about reach px, falling a little and going out in about half a second
    float v0 = reach / 300.;
    for (int i = 0; i < 24; i++) {
        float j = float(i);
        if (j >= n || age < 0.) break;
        float a = -1.57 + (chance(seed + j) - .5) * 4.2, v = (120. + 260. * chance(seed + j + .37)) * v0;
        vec2 dir = vec2(cos(a), sin(a)), head = at + dir * v * age + vec2(0., 160. * v0 * age * age);
        vec2 tail = head - (dir * v + vec2(0., 320. * v0 * age)) * .045;
        float h, d = seg(p, tail, head, h), life = exp(-age / (.18 + .25 * chance(seed + j + .71)));
        light(mix(c, WHITE, .4 + .6 * h), k * life * (.35 + .65 * h) * edge(d, .7 + .5 * h));
        light(c, k * .3 * life * exp(-d * d / 10.));
    }
}
"""

PROGRAMS = {
    # Round an element (a button, a tab, a switch, the shield, the address bar's padlock, a window's
    # border): one light runs round its octagonal outline (kind 0), or two leave its left side and meet
    # on the right (1), or four corners of light close in on it (2, never over it); then the click, in
    # gold: a flash, a bloom, sparks, the rim lit and an octagonal wave leaving it. 1.6 s.
    "outline": """
uniform vec4 uBox;               // the element's centre and half size (px)
uniform vec4 uShape;             // its corners' cut (px), the kind (0, 1, 2), how far the sparks fly, the light's width (px)
const float LONG = 1.6;
void bracket(vec2 a, float arm, float w, float k) {
    // a corner of light, its arms going in from a (the corner, the element's in -x and -y)
    float h, d = min(seg(a, vec2(-arm, 0.), vec2(0.), h), seg(a, vec2(0., -arm), vec2(0.), h));
    light(uColour, k * .3 * exp(-d * d / (w * w * 20.)));
    light(mix(uColour, WHITE, .3), k * edge(d, w * .6));
    light(WHITE, k * exp(-dot(a, a) / (w * w * 3.)));
}
void main() {
    lit = vec4(0.);
    float t = uT, kind = uShape.y, reach = uShape.z, w = uShape.w;
    vec2 p = here(), q = p - uBox.xy, s = uBox.zw;
    float c = min(uShape.x, min(s.x, s.y)), along, total, d = rim(q, s, c, along, total);
    float seen = ease(span(t, 0., .12)) * (1. - ease(span(t, 1.2, LONG)));
    float click = kind > 1.5 ? .62 : kind > .5 ? .9 : 1., burst = flash(t, click, .16);
    vec2 sq = q, at = vec2(kind > .5 ? s.x : -s.x, 0.);
    if (kind > 1.5) {
        // the four corners close in from 16 px out, each a white-hot point with its two arms
        sq = abs(q);
        at = s + 3.;
        float off = 16. * (1. - ease(span(t, .05, click)));
        bracket(sq - at - off, clamp(min(s.x, s.y) * .5, 6., 18.), w, seen * (.55 + .45 * span(t, .05, click)));
    } else {
        // the light(s) round the rim, which wakes behind them and stays lit until the end
        float run = ease(span(t, .05, click)), k = seen * (1. - span(t, click, click + .12));
        float back = kind > .5 ? run * total * .5 - min(along, total - along) : run * total - along;
        vec2 h1 = q - around(s, c, run * total * (kind > .5 ? .5 : 1.)), h2 = q - around(s, c, total * (1. - run * .5));
        light(uColour, seen * .1 * edge(d, w * .3));
        light(uColour, step(0., back) * seen * (.25 + .3 * (1. - span(t, click, LONG))) * edge(d, w * .45));
        trail(uColour, k, back, d, w, min(total * .35, 420.));
        glow(uColour, k, kind > .5 ? min(dot(h1, h1), dot(h2, h2)) : dot(h1, h1), w);
    }
    // the click, in gold
    vec2 o = sq - at;
    light(mix(uGold, WHITE, .55), seen * burst * exp(-dot(o, o) / (w * w * 30.)));
    light(uGold, seen * .45 * burst * exp(-dot(o, o) / (reach * reach * .08)));
    sparks(sq, at, t - click, 12. * step(click, t), 7., mix(uGold, uColour, .3), seen, reach);
    float wave = ease(span(t, click, click + .55)), ring = plate(q, s + 3. + reach * .45 * wave, c);
    light(mix(uGold, WHITE, .2), seen * step(click, t) * pow(1. - wave, 1.6) * edge(abs(ring), 1. + w * .5));
    if (kind < 1.5) light(mix(uGold, WHITE, .4), seen * burst * edge(d, w * .6));
    if (kind > 1.5 && max(q.x * q.x - s.x * s.x, q.y * q.y - s.y * s.y) < 0.) lit = vec4(0.);
    shown();
}
""",
    # Along a line (the split view's divider, a private window's toolbar): a light runs from one end to
    # the other (0) or two from its middle to both ends (1); the line wakes behind them with a current
    # running along it, and the end they reach lights up in gold with sparks. 1.4 s.
    "trace": """
uniform vec4 uEnds;              // the line's two ends (px)
uniform vec2 uTrace;             // 0: one light from the first end, 1: two from the middle; the light's width (px)
const float LONG = 1.4, ARRIVE = .8;
void main() {
    lit = vec4(0.);
    float t = uT, w = uTrace.y, both = uTrace.x;
    vec2 p = here(), a = uEnds.xy, b = uEnds.zw;
    float h, d = seg(p, a, b, h), len = length(b - a), along = h * len;
    float seen = ease(span(t, 0., .1)) * (1. - ease(span(t, 1.05, LONG)));
    float run = ease(span(t, .05, ARRIVE)), burst = flash(t, ARRIVE, .16);
    float back = both > .5 ? run * len * .5 - abs(along - len * .5) : run * len - along;
    float passed = step(0., back) * seen, current = .6 + .4 * pow(.5 + .5 * sin(along / 9. - t * 14.), 6.);
    light(uColour, passed * .4 * current * edge(d, w * .45));
    light(uColour, passed * .1 * exp(-d * d / (w * w * 18.)));
    comet(uColour, seen * (1. - span(t, ARRIVE, ARRIVE + .1)), back, d, w, min(len * .45, 300.));
    for (int i = 0; i < 2; i++) {
        // a pad at each end: where the light leaves from, and where it gets to (gold)
        vec2 o = p - (i == 0 ? a : b);
        float there = (both > .5 || i == 1) ? step(ARRIVE, t) : 0., from = (both > .5 || i == 1) ? 0. : 1.;
        light(mix(uColour, uGold, there), seen * (there + from) * edge(abs(octagon(o, 2.5 + w)), .7));
        light(mix(uGold, WHITE, .6), seen * there * burst * exp(-dot(o, o) / 40.));
        light(uGold, seen * there * .4 * burst * exp(-dot(o, o) / 900.));
        sparks(p, p - o, t - ARRIVE, 8. * there, 3. + float(i) * 5., mix(uGold, uColour, .3), seen, 60.);
    }
    shown();
}
""",
    # A scan line: down a page (Purge: behind it the page breaks into cells of light that rise as
    # particles and turn to I.K.E.'s dark with a faint grid; at the bottom the line flares, the dark
    # leaves the page from the top and the page is back) or across a bar (the cells only flare and rise).
    # No picture of the page is taken: the cells are a mask laid over it. 2.4 s.
    "scan": """
uniform vec3 uCover;             // the dark a cleared page turns to
uniform vec2 uScan;              // 1: the line sweeps across (left to right) instead of down; how dark the swept part turns
const float LONG = 2.4, CELL = 6., BAND = 150., RISE = .55, LIFE = 170.;
vec2 room() { return uScan.x > .5 ? uSize.yx : uSize.xy; }
float line(float t) { return room().y * ease(span(t, .25, 1.75)); }
float swept(float t) { return line(t) + max(t - 1.75, 0.) * 420.; }      // how far the cells' clock has run
float gone(vec2 cell) { return pow(chance(cell.x * 1.37 + cell.y * 57.1), .8) * BAND; }
void particles(vec2 p, vec2 cell, float r, float seen) {
    // each cell lets go of one in eight particles that rise, drift and go out; a pixel looks for the
    // ones of its column and the two beside it, from the cells under it
    for (int dx = -1; dx <= 1; dx++) {
        for (int k = 0; k < 12; k++) {
            vec2 c = vec2(cell.x + float(dx), cell.y + float(k));
            float n = chance(c.x * 7.13 + c.y * 3.71);
            if (n > .13) continue;
            n /= .13;
            float age = r - (c.y * CELL + CELL) - gone(c);
            if (age < 0. || age > LIFE) continue;
            vec2 at = c * CELL + CELL * .5 + vec2(sin(age * .045 + n * 40.) * 4., -age * RISE * (.6 + .8 * n));
            vec2 o = p - at, trail = vec2(o.x, o.y - clamp(o.y, 0., 22. * (1. - age / LIFE)));
            float life = 1. - age / LIFE, size = 1.3 + 1.6 * chance(n * 13.);
            vec3 col = chance(n * 31.) > .88 ? uGold : uColour;
            light(col, seen * .4 * life * exp(-dot(o, o) / (size * size * 8.)));
            light(col, seen * .45 * life * life * edge(length(trail), size * .35));
            light(mix(col, WHITE, .65 * life), seen * life * edge(max(abs(o.x), abs(o.y)), size * .75));
        }
    }
}
void scanline(vec2 p, vec2 size, float t, float y) {
    // a white core, a halo, a light behind it like a curtain, a glow it casts ahead, bright spots
    // running along it, and a gold node at each end; it opens from the middle and flares at the end
    float on = step(.2, t) * (1. - ease(span(t, 1.75, 2.1))), dy = p.y - y;
    float boost = 1. + 2.5 * flash(t, 1.75, .18);
    float run = .6 + .4 * pow(.5 + .5 * sin(p.x / 47. - t * 9.), 4.) + .3 * pow(.5 + .5 * sin(p.x / 13. + t * 23.), 8.);
    on *= step(abs(p.x - size.x * .5) / (size.x * .5), ease(span(t, 0., .35)));
    light(SHADE, on * .25 * exp(-dy * dy / 900.));
    light(uColour, on * .3 * exp(-max(-dy, 0.) / 40.) * step(dy, 0.) * step(0., y - 1.));
    light(uColour, on * .22 * exp(-dy * dy / 2400.));
    light(uColour, on * .6 * boost * exp(-dy * dy / 300.));
    light(mix(uColour, WHITE, .5), on * run * exp(-dy * dy / 18.));
    light(WHITE, on * boost * edge(abs(dy), 1.7));
    light(uColour, on * .2 * exp(-max(dy, 0.) / 22.) * step(0., dy));
    for (int side = 0; side < 2; side++) {
        vec2 node = p - vec2(side == 0 ? 7. : size.x - 7., y);
        light(uGold, on * .5 * exp(-dot(node, node) / 90.));
        light(mix(uGold, WHITE, .4), on * edge(abs(octagon(node, 5.)), 1.));
        light(WHITE, on * exp(-dot(node, node) / 5.));
    }
}
void main() {
    lit = vec4(0.);
    float t = uT, y = line(t), r = swept(t), cover = uScan.y;
    vec2 size = room(), p = uScan.x > .5 ? here().yx : here();
    // at the end the dark leaves from the top (or the left), a soft edge of light ahead of it
    float back = (size.y + 160.) * ease(span(t, 1.8, 2.35)) - 80.;
    float fill = smoothstep(back - 50., back + 50., p.y) * step(t, LONG);
    float seen = 1. - ease(span(t, 2., LONG));
    light(uColour, cover * step(1.8, t) * .7 * seen * exp(-pow(p.y - back - 50., 2.) / 300.));
    // each cell turns when the line is gone past it by its own share of BAND: a tint, a flare, the dark
    vec2 cell = floor(p / CELL), inside = p - cell * CELL;
    float behind = r - (cell.y * CELL + CELL), after = behind - gone(cell);
    float dark = step(0., after) * fill;
    light(uCover, .985 * cover * dark);
    float grid = max(edge(abs(mod(p.x, 32.) - 16.), .5), edge(abs(mod(p.y, 32.) - 16.), .5));
    light(uColour, cover * dark * .07 * grid);
    float near = step(0., behind) * step(after, 0.) * (behind / BAND);
    light(uColour, fill * .18 * near * near);
    float flare = step(0., after) * exp(-after / 16.) * fill;
    light(mix(uColour, WHITE, .5 * flare), flare * .9 * step(max(inside.x, inside.y), CELL - 1.));
    particles(p, cell, r, seen);
    scanline(p, size, t, y);
    shown();
}
""",
    # From where something starts (the pointer, the page) packets of light run along a circuit of one to
    # three lanes into a button (the downloads, the shield): straight runs with turns of 45 degrees and
    # pads at the turns; the lanes wake under the first packet; at the button each arrival is a flash and
    # an octagonal wave, the last one gold and larger. 2.2 s.
    "flight": """
uniform vec2 uPath[18];          // up to three lanes of six points each, from the start to the button (px)
uniform vec3 uLanes;             // each lane's length (px)
uniform vec4 uDock;              // the button's centre, its half size, the start's size (px)
uniform vec2 uFlight;            // how many lanes (1 to 3) and packets (1 to 5)
const float LONG = 2.2, SPEED = 900.;
vec2 point(int l, int j) { return l == 0 ? uPath[j] : l == 1 ? uPath[6 + j] : uPath[12 + j]; }
float lane(int l, vec2 p, out float at) {
    float d = 1e9, run = 0.;
    at = 0.;
    for (int j = 0; j < 5; j++) {
        vec2 a = point(l, j), b = point(l, j + 1);
        float h, e = seg(p, a, b, h), m = length(b - a);
        if (e < d) { d = e; at = run + h * m; }
        run += m;
    }
    return d;
}
vec2 along(int l, float at) {
    // the point at distance at along lane l
    float run = 0.;
    for (int j = 0; j < 5; j++) {
        vec2 a = point(l, j), b = point(l, j + 1);
        float m = length(b - a);
        if (at <= run + m) return a + (b - a) * ((at - run) / max(m, .0001));
        run += m;
    }
    return point(l, 5);
}
float long_(int l) { return l == 0 ? uLanes.x : l == 1 ? uLanes.y : uLanes.z; }
float start(int i) { return .35 + float(i) * .12; }
float head(int i, float t, float len) { float u = span(t, start(i), start(i) + len / SPEED); return len * (u * u * (1.6 - .6 * u)); }
void dock(vec2 p, float t) {
    // the button takes each packet in: a flash, a wave round its octagon; the last one gold and larger
    vec2 qd = p - uDock.xy;
    for (int i = 0; i < 5; i++) {
        if (float(i) >= uFlight.y) break;
        float last = float(i) >= uFlight.y - 1. ? 1. : 0.;
        float came = start(i) + long_(int(mod(float(i), uFlight.x))) / SPEED * .93;
        float f = flash(t, came, .22 + .25 * last), wv = span(t, came, came + .45 + .2 * last);
        vec3 c = mix(uColour, uGold, last);
        float ring = octagon(qd, uDock.z * (1. + (1.3 + 1.2 * last) * ease(wv)));
        light(c, step(came, t) * pow(1. - wv, 2.) * edge(abs(ring), 1.3));
        light(c, step(came, t) * .3 * pow(1. - wv, 2.) * exp(-ring * ring / 40.));
        light(mix(c, WHITE, .5), f * (.55 + .45 * last) * exp(-dot(qd, qd) / (uDock.z * uDock.z * (1.2 + 2. * last))));
    }
}
void main() {
    lit = vec4(0.);
    float t = uT;
    vec2 p = here();
    float seen = 1. - ease(span(t, 1.75, LONG));
    // the start lets go: an octagon round it, a wave and a flash
    vec2 qs = p - uPath[0];
    float w0 = ease(span(t, 0., .5)), ro = octagon(qs, uDock.w + 40. * w0);
    light(uColour, (1. - w0) * edge(abs(ro), 1.5));
    light(uColour, (1. - w0) * .4 * exp(-ro * ro / 50.));
    light(mix(uColour, WHITE, .6), flash(t, .05, .2) * exp(-dot(qs, qs) / 300.));
    for (int l = 0; l < 3; l++) {
        if (float(l) >= uFlight.x) break;
        // the lane: woken by its first packet, it keeps a faint light until the end; pads at its turns
        float at, len = long_(l), d = lane(l, p, at);
        float woke = step(at, head(l, t, len)) * seen;
        light(mix(uColour, SHADE, .45), woke * .55 * edge(d, .8));
        light(uColour, woke * (.5 * edge(d, .5) + .12 * exp(-d * d / 14.)));
        for (int j = 1; j < 5; j++) light(uColour, woke * .9 * edge(abs(octagon(p - point(l, j), 2.2)), .6));
        for (int i = 0; i < 5; i++) {
            // the packets on this lane
            if (float(i) >= uFlight.y) break;
            if (int(mod(float(i), uFlight.x)) != l) continue;
            float h = head(i, t, len), back = h - at, k = step(start(i), t) * step(h, len - .5);
            vec2 o = p - along(l, max(h - 7., 0.));
            trail(uColour, k, back < 0. ? back : max(back - 14., 0.), d, 2.6, 140.);
            glow(uColour, k, dot(o, o) * .35, 2.6);
        }
    }
    dock(p, t);
    float o = octagon(p - uDock.xy, uDock.z), hold = span(t, .9, 1.2) * seen;
    light(uColour, hold * .25 * exp(-max(o, 0.) / 6.));
    light(mix(uColour, WHITE, .3), hold * edge(abs(o), 1.));
    shown();
}
""",
    # The vault: a padlock over the password window. Opening (uLock.w > 0): its outline is drawn in, the
    # keyhole turns, the shackle springs up with a flash, a wave and sparks, and circuit traces run from
    # its body to the window's edges; closing (< 0): light runs in along the traces, the shackle drops
    # with a gold click and the wave is drawn in. 2.2 s either way.
    "vault": """
uniform vec4 uLock;              // the lock's centre (px), its body's width, 1 to open it or -1 to close it
uniform vec4 uRoom;              // how far the traces may run: left, top, right, bottom (px)
uniform vec3 uVeil;              // the window's own background, laid under the lock
const float LONG = 2.2;
float body(vec2 q, float s) { return plate(q, vec2(.5, .39) * s, .13 * s); }
float keyhole(vec2 q, float s, float turn) {
    float c = cos(turn), n = sin(turn);
    q = vec2(c * q.x - n * q.y, n * q.x + c * q.y);
    float hole = length(q) - .085 * s;
    vec2 slot = vec2(abs(q.x) - (.035 + .03 * clamp(q.y / (.2 * s), 0., 1.)) * s, abs(q.y - .11 * s) - .11 * s);
    return min(hole, max(slot.x, slot.y));
}
float shackle(vec2 q, float s, float lift, float swing) {
    // the U's middle line, from the left leg's foot on the body: lifted, then swung round the left leg
    // as a real shackle turns (seen from the front, its width shrinks by cos(swing))
    float r = .29 * s, legs = .3 * s, w = cos(swing), h;
    q.y += lift;
    float d = seg(q, vec2(0., -legs), vec2(0., .45 * s), h);
    d = min(d, seg(q, vec2(2. * r * w, -legs), vec2(2. * r * w, 0.), h));
    vec2 last = vec2(2. * r * w, -legs);
    for (int k = 1; k <= 14; k++) {
        float a = 3.1415927 * float(k) / 14.;
        vec2 next = vec2((r + r * cos(a)) * w, -legs - r * sin(a));
        d = min(d, seg(q, last, next, h));
        last = next;
    }
    return d;
}
void trace(int i, float s, out vec2 a, out vec2 b, out vec2 c, out vec2 e) {
    // trace i from the body (its centre at 0): five on each side, leaving like a chip's pins, and two down
    float j = float(i), k = chance(j * 3.1 + 1.), side = i < 5 ? -1. : 1.;
    if (i < 10) {
        float row = mod(j, 5.) - 2., y = row * .13 * s;
        a = vec2(side * .5 * s, y);
        b = a + vec2(side * (.07 + .1 * k) * s, 0.);
        float jog = (abs(row) * .17 + .04 * k) * s;
        c = b + vec2(side * jog, sign(row) * jog);
        float end = side < 0. ? uRoom.x - uLock.x : uRoom.z - uLock.x;
        e = vec2(mix(c.x + side * .2 * s, end, .55 + .45 * chance(j + 7.)), c.y);
    } else {
        float x = (j - 10.5) * .44 * s;
        a = vec2(x, .39 * s);
        b = a + vec2(0., (.12 + .08 * k) * s);
        c = b + vec2(sign(x) * .16 * s, .16 * s);
        e = vec2(c.x, mix(c.y + .1 * s, uRoom.w - uLock.y - .25 * s, .7 + .3 * k));
    }
}
void traces(vec2 q, float s, float t, float seen, float opening) {
    // the traces, the light running along them, their far pads and the pins on the body's sides
    float wake = opening > .5 ? span(t, .95, 1.1) : span(t, .2, .35);
    for (int i = 0; i < 12; i++) {
        vec2 a, b, c, e;
        trace(i, s, a, b, c, e);
        float h1, h2, h3, d1 = seg(q, a, b, h1), d2 = seg(q, b, c, h2), d3 = seg(q, c, e, h3);
        float l1 = length(b - a), l2 = length(c - b), l3 = length(e - c), len = l1 + l2 + l3;
        float d = min(d1, min(d2, d3));
        float at = d == d1 ? h1 * l1 : d == d2 ? l1 + h2 * l2 : l1 + l2 + h3 * l3;
        float go = opening > .5 ? .98 + .12 * chance(float(i) + .5) : .3 + .14 * chance(float(i) + .5);
        float head = (t - go) * 380., along = opening > .5 ? at : len - at;
        float passed = step(along, head) * seen * wake;
        light(uColour, .3 * passed * edge(d, .6) + .08 * passed * exp(-d * d / 6.));
        comet(uColour, seen * step(head - len, 140.) * (1. - span(head - len, 0., 140.)), clamp(head, -1e3, len) - along, d, 1.5, 70.);
        vec2 pad = opening > .5 ? q - e : q - a;
        float there = step(len, head) * seen, glow = flash(head / 380., len / 380., .25) * seen;
        light(mix(uColour, WHITE, .6 * glow), (opening > .5 ? there : seen * wake) * edge(abs(octagon(pad, 3.2)), .7));
        light(mix(uColour, WHITE, .5), glow * exp(-dot(pad, pad) / 40.));
        float hp, pin = seg(q, a, a + (b - a) * .35, hp);
        light(uColour, seen * .7 * edge(pin, 1.4));
    }
}
void main() {
    lit = vec4(0.);
    float t = uT, s = uLock.z, opening = step(0., uLock.w);
    vec2 p = here(), q = p - uLock.xy - vec2(0., .25 * s);         // from the body's centre
    float seen = ease(span(t, 0., .3)) * (1. - ease(span(t, 1.7, LONG)));
    float click = mix(1.12, .95, opening);
    // how open: up, then turned (opening); turned back, then down with a click (closing)
    float up = opening > .5 ? 1. - pow(1. - span(t, .95, 1.08), 3.) * cos(span(t, .95, 1.25) * 9.) * (1. - span(t, .95, 1.25))
                            : 1. - pow(span(t, .98, 1.12), 2.);
    float turn = opening > .5 ? ease(span(t, 1.05, 1.4)) : 1. - ease(span(t, .7, .98));
    float key = opening > .5 ? ease(span(t, .45, .9)) : 1. - ease(span(t, 1.12, 1.35));
    float burst = flash(t, click, .14), far = length(q) / s;
    // the window goes dark round the lock
    light(uVeil * (1. - .25 * exp(-far * far)), seen * (.86 - .1 * exp(-far * far)));
    light(uColour, seen * .07 * exp(-far * far * .8));
    traces(q, s, t, seen, opening);
    // the wave: out from the body when it opens, drawn in to it when it closes
    float wave = opening > .5 ? ease(span(t, click, click + .7)) : 1. - ease(span(t, .45, click));
    float ring = octagon(q, s * (.62 + 1.25 * wave));
    float ringk = seen * (opening > .5 ? pow(1. - wave, 1.5) * step(click, t) : wave * step(t, click) * span(t, .45, .7));
    light(uColour, ringk * .35 * exp(-ring * ring / 60.));
    light(mix(uColour, WHITE, .5 * ringk), ringk * edge(abs(ring), 1.2 + 2. * ringk));
    // the shackle: a dark bar with a neon rim, behind the body
    vec2 foot = vec2(-.29 * s, -.39 * s);
    float sh = shackle(q - foot, s, .2 * s * up, 3.1415927 * turn), bar = .065 * s;
    float risen = clamp(((foot.y - q.y) + .1 * s) / (.85 * s), 0., 1.);
    float bared = seen * step(risen, span(t, .15, .5) * 1.1);
    light(uColour, bared * .3 * exp(-max(sh - bar, 0.) / 6.));
    light(uVeil * .6, bared * edge(sh, bar));
    light(mix(uColour, WHITE, .25 + .6 * burst), bared * edge(abs(sh - bar), 1.4));
    light(uColour, bared * .25 * edge(abs(sh - bar * .3), .5));
    // the body: dark glass, a neon rim drawn in from its foot (a white head running round it both
    // ways), an inner rim, a sheen
    float bd = body(q, s), turned = fract(atan(q.x, q.y) / 6.2831853 + 1.), from = min(turned, 1. - turned) * 2.;
    float drawn = ease(span(t, 0., .4)) * 1.05;
    light(uColour, seen * .4 * exp(-max(bd, 0.) / 9.));
    light(mix(uVeil, uColour, .08 + .1 * key) * .9, seen * edge(bd, 0.));
    light(mix(uColour, WHITE, .35 + .5 * burst), seen * step(from, drawn) * edge(abs(bd), 1.6));
    light(uColour, seen * .35 * edge(abs(bd + .06 * s), .5));
    float sheen = q.x + q.y * .5 - s * (-1.2 + 2.6 * span(t, .05, .7));
    light(WHITE, seen * .12 * step(bd, 0.) * exp(-sheen * sheen / 90.));
    light(WHITE, seen * step(t, .42) * edge(abs(bd), 1.8) * exp(-pow((from - drawn) * 30., 2.)));
    // the keyhole: a slot of light that turns like a key, white-hot at the click (gold when it locks)
    float kh = keyhole(q + vec2(0., .05 * s), s, -1.5708 * key);
    vec3 hole = mix(mix(uColour, uGold, (1. - opening) * span(t, click, click + .1)), WHITE, .35 + .5 * burst);
    light(hole, seen * (.55 + .45 * key) * edge(kh, 0.));
    light(uColour, seen * (.25 + .4 * key + .6 * burst) * exp(-max(kh, 0.) / (4. + 10. * burst)));
    // the click: a flash at the shackle's free foot and in the keyhole, a bloom, sparks
    vec2 socket = q - vec2(.29 * s, -.39 * s);
    vec3 hot = mix(uColour, uGold, 1. - opening);
    light(mix(hot, WHITE, .6), seen * burst * exp(-dot(socket, socket) / (s * s * .01)));
    light(hot, seen * .5 * burst * exp(-dot(q, q) / (s * s * .5)));
    light(WHITE, seen * .6 * burst * exp(-dot(q, q) / (s * s * .05)));
    sparks(q, vec2(.29 * s, -.39 * s), t - click, 18. * step(click, t), 11., mix(uColour, uGold, .5), seen, 300.);
    shown();
}
""",
    # A tab closed: its outline flashes white-hot and breaks piece by piece, its inside flares in cells
    # of light and goes, and ten circuit leads leave it with a light running out along each to a pad
    # that lights in gold. 1.2 s.
    "tear": """
uniform vec4 uBox;               // the closed tab's centre and half size (px)
const float LONG = 1.2, SPEED = 260.;
void lead(int i, vec2 s, out vec2 a, out vec2 b, out vec2 c, out vec2 e) {
    // lead i: four leave the top edge, four the bottom one, then one each side; out, a turn, on
    float j = float(i), k = chance(j * 3.7 + 1.);
    if (i < 8) {
        float side = i < 4 ? -1. : 1., x = (mod(j, 4.) - 1.5) / 1.5 * s.x * .75;
        float jog = (6. + 10. * chance(j + 5.)) * (chance(j + 9.) > .5 ? 1. : -1.);
        a = vec2(x, side * s.y);
        b = a + vec2(0., side * (4. + 6. * k));
        c = b + vec2(jog, side * abs(jog));
        e = c + vec2(0., side * (14. + 26. * chance(j + 13.)));
    } else {
        float side = i == 8 ? -1. : 1.;
        a = vec2(side * s.x, 0.);
        b = a + vec2(side * (5. + 6. * k), 0.);
        c = b + vec2(side * 8., (k > .5 ? 8. : -8.));
        e = c + vec2(side * (18. + 20. * chance(j + 2.)), 0.);
    }
}
void leads(vec2 q, vec2 s, float t, float seen) {
    for (int i = 0; i < 10; i++) {
        vec2 a, b, c, e;
        lead(i, s, a, b, c, e);
        float h1, h2, h3, d1 = seg(q, a, b, h1), d2 = seg(q, b, c, h2), d3 = seg(q, c, e, h3);
        float l1 = length(b - a), l2 = length(c - b), l3 = length(e - c), len = l1 + l2 + l3;
        float d = min(d1, min(d2, d3));
        float at = d == d1 ? h1 * l1 : d == d2 ? l1 + h2 * l2 : l1 + l2 + h3 * l3;
        float go = .06 + .2 * chance(float(i) + .3), head = (t - go) * SPEED;
        light(uColour, step(at, head) * seen * .45 * edge(d, .5));
        comet(uColour, seen * step(go, t) * (1. - span(head - len, 0., 60.)), min(head, len) - at, d, 1.2, 50.);
        float glow = flash(t, go + len / SPEED, .15);
        light(mix(uColour, uGold, glow), seen * step(len, head) * edge(abs(octagon(q - e, 2.2)), .6));
        light(mix(uGold, WHITE, .5), seen * glow * exp(-dot(q - e, q - e) / 30.));
    }
}
void main() {
    lit = vec4(0.);
    float t = uT;
    vec2 p = here(), q = p - uBox.xy, s = uBox.zw;
    float c = min(6., min(s.x, s.y) * .4), along, total, d = rim(q, s, c, along, total);
    float seen = 1. - ease(span(t, .8, LONG)), f = flash(t, 0., .12);
    // the outline: white-hot at first, then each piece of 8 px goes at its own moment
    float go = .08 + .35 * chance(floor(along / 8.) + 3.1), whole = 1. - step(go, t);
    light(mix(uColour, WHITE, .7 * f), seen * (whole * .85 + flash(t, go, .06)) * edge(d, 1.));
    light(uColour, seen * .3 * whole * exp(-d * d / 12.));
    // its inside: cells of light that flare once and go
    vec2 cell = floor((q + s) / 5.), cin = mod(q + s, 5.);
    float inside = step(plate(q, s, c), 0.), at = .05 + .4 * chance(cell.x * 1.7 + cell.y * 31.3);
    float flare = step(at, t) * exp(-(t - at) / .12);
    light(mix(uColour, WHITE, .4 * flare), inside * flare * .7 * step(max(cin.x, cin.y), 4.));
    light(uColour, inside * .25 * f);
    leads(q, s, t, seen);
    sparks(q, vec2(-s.x * .4, -s.y), t - .1, 8., 4., uColour, seen, 70.);
    sparks(q, vec2(s.x * .5, s.y), t - .14, 8., 9., mix(uColour, uGold, .5), seen, 70.);
    shown();
}
""",
}

# each program's own length, in seconds (its LONG)
SECONDS = {"outline": 1.6, "trace": 1.4, "scan": 2.4, "flight": 2.2, "vault": 2.2, "tear": 1.2}
