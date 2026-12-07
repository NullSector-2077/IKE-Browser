"""The places of the new tab page's elements (1.1.48, the owner: "when I move the name, the whole block
with the bookmarks and the logo moves; moved by hand, an element never goes back to its place").
An element of the column in the middle (the logo, the name, the search bar, the site tiles, the counter)
moved in "Edit page" leaves its room there, so the others stay exactly where they were; each element
moved has "Back to its place" in its own menu, and dropped near its place in "Edit page" it goes back
there; the edit bar's "Reset to default layout" still puts everything back. The tiles' close buttons are
I.K.E.'s close buttons, in their colours (closebutton.CloseButtonStyle). Measured in the page drawn for
real, offscreen; no test here reaches the network."""

import sys

from conftest import APP
from test_newtab_panels import MENU
from test_security import JS

sys.path.insert(0, str(APP))

NO_NETWORK = {"IKE_TEST_WEATHER": "http://127.0.0.1:9", "QT_SCALE_FACTOR": "1"}
# the bookmarks bar never shown: its height changed the page's while the sites' icons came in
BASE = {"welcome_done": True, "newtab_tiles": "bookmarks", "newtab_clock": True, "newtab_weather": False,
        "bookmarks_bar": "never"}
ELEMENTS = ("robot", "greet", "logo", "name", "search", "tiles", "stats", "clock", "settings", "photo")
# what a corner keeps whatever its text (the clock's time, the greeting's line): the sides it is held by
HELD = {"clock": (2, 3), "greet": (0, 1)}

MEASURE = """(function () {
  var r = {};
  [].forEach.call(document.querySelectorAll('[data-el]'), function (e) {
    var b = e.getBoundingClientRect(); r[e.getAttribute('data-el')] = [b.left, b.top, b.right, b.bottom]; });
  return r;
})()"""

PREPARE = JS + "MEASURE = %r\n" % MEASURE + r'''
def prepare(ike):
    for host in ("alpha.example", "beta.example", "gamma.example"):
        ike.storage.add_bookmark("https://%s/" % host, host.split(".")[0])
    win = ike.windows[0]
    win.showNormal()
    win.resize(1400, 900)
    return win, win.current_view()

def page(ike, view, layout, settle=900):
    """The new tab page drawn with this layout -> its elements' boxes."""
    ike.config["newtab_layout"] = layout
    yield from load(view, "ike:newtab")
    yield settle
    return (yield from js(view, MEASURE))

def until(test, steps=100):
    for _ in range(steps):
        if test():
            return True
        yield 50
    return False
'''


def _same(a, b, keep=(0, 1, 2, 3)):
    return a is not None and b is not None and all(abs(a[i] - b[i]) <= 1 for i in keep)


# --- the column keeps its room ---------------------------------------------------------------------------
COLUMN = PREPARE + r'''
def steps(ike, qapp, out):
    win, view = prepare(ike)
    out["home"] = yield from page(ike, view, {})
    for el in ("name", "logo", "tiles", "search"):
        out[el] = yield from page(ike, view, {el: [3, 2]})
'''


def _column(run_ike, env=None, **settings):
    out = run_ike(COLUMN, settings=dict(BASE, **settings), env=dict(NO_NETWORK, **(env or {})), timeout=150)
    home = out.pop("home")
    for moved, boxes in ((k, v) for k, v in out.items() if not k.startswith("_")):
        assert not _same(boxes[moved], home[moved]), (moved, boxes[moved])        # it was moved
        for el in ("logo", "name", "search", "tiles", "stats"):
            if el != moved:
                assert _same(boxes[el], home[el]), (moved, el, boxes[el], home[el])


def test_moving_one_of_the_column_leaves_the_others_where_they_were(run_ike):
    _column(run_ike, ui_effects=True)


def test_the_same_without_effects_and_with_reduced_motion(run_ike):
    _column(run_ike, env={"IKE_REDUCED_MOTION": "1"}, ui_effects=False)


# --- back to its place -----------------------------------------------------------------------------------
BACK = PREPARE + MENU + r'''
def steps(ike, qapp, out):
    win, view = prepare(ike)
    out["home"] = yield from page(ike, view, {})
    m = yield from menu_of(ike, view, "name")
    out["unmoved"] = texts(m) if m else None
    m.close()
    # each moved and made larger; the logo only made larger, where the page has it (1.2.0: its size too)
    for el, at in [(el, {el: [4, 9]}) for el in ELEMENTS] + [("logo", {})]:
        ike.config["newtab_size"] = {el: 1.3}
        moved = yield from page(ike, view, at, 700)
        m = yield from menu_of(ike, view, el)
        entries = [a for a in m.actions() if a.text() == "Back to its place"] if m else []
        if entries:
            entries[0].trigger()
        if m:
            m.close()
        yield from until(lambda: el not in ike.config["newtab_layout"] and not ike.config["newtab_size"])
        yield 500
        out[el + ("" if at else "-sized")] = [moved, (yield from js(view, MEASURE)), len(entries),
                                             [dict(ike.config["newtab_layout"]), dict(ike.config["newtab_size"])]]
'''.replace("ELEMENTS", repr(ELEMENTS))


def test_back_to_its_place_from_each_elements_menu(run_ike):
    out = run_ike(BACK, settings=dict(BASE, ui_effects=True), env=NO_NETWORK, timeout=300)
    home = out.pop("home")
    assert "Back to its place" not in out.pop("unmoved")           # never moved: nothing to go back to
    for el in ELEMENTS + ("logo-sized",):
        moved, back, entries, layout = out[el]
        el = el.split("-")[0]
        keep = HELD.get(el, (0, 1, 2, 3))
        assert not _same(moved[el], home[el], keep), (el, moved[el], home[el])
        assert entries == 1 and layout == [{}, {}], (el, entries, layout)
        assert _same(back[el], home[el], keep), (el, back[el], home[el])


# --- "Edit page": dropped near its place, it goes back; the reset still puts everything back -------------
EDIT = PREPARE + r'''
DRAG = """(function () {
  var n = document.querySelector('[data-el=name]'), r = n.getBoundingClientRect(), x = (r.left + r.right) / 2,
      y = (r.top + r.bottom) / 2, h = document.querySelector('.el-room').getBoundingClientRect(),
      hx = (h.left + h.right) / 2 + 12, hy = (h.top + h.bottom) / 2 + 9, hint = document.querySelector('.kd-home'), seen;
  function ev(t, a, b) { n.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, clientX: a, clientY: b,
                                                               button: 0, pointerId: 1})); }
  ev('pointerdown', x, y); ev('pointermove', x + 30, y + 30); ev('pointermove', hx, hy);
  var acc = document.body.appendChild(document.createElement('i'));
  acc.style.color = 'var(--acc)';
  seen = [hint.className, getComputedStyle(hint).outlineColor, getComputedStyle(acc).color];
  acc.remove();
  ev('pointerup', hx, hy);
  return seen;
})()"""

HOME = """(function () {
  var n = document.querySelector('[data-el=name]'), r = n.getBoundingClientRect(), b;
  n.dispatchEvent(new PointerEvent('pointermove', {bubbles: true, clientX: r.left + 4, clientY: r.top + 4}));
  b = document.querySelector('.kd-handle [data-act=home]');
  b.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, cancelable: true, button: 0}));
  return [b.hidden, b.title];
})()"""

def steps(ike, qapp, out):
    win, view = prepare(ike)
    out["home"] = yield from page(ike, view, {})
    ike.config["newtab_size"] = {"name": 1.2}
    yield from page(ike, view, {"name": [6, 2]})
    yield from js(view, "window.ikeEdit(true); 1")
    yield 800
    out["hint"] = yield from js(view, DRAG)
    yield from until(lambda: "name" not in ike.config["newtab_layout"])
    out["dropped"] = [dict(ike.config["newtab_layout"]), dict(ike.config["newtab_size"])]
    # dropped by its place it kept its size; "Back to its place" beside it (1.2.0) puts that back too
    out["beside"] = yield from js(view, HOME)
    yield from until(lambda: not ike.config["newtab_size"])
    out["unsized"] = dict(ike.config["newtab_size"])
    yield from js(view, "window.ikeEdit(false); 1")
    yield from until(lambda: not view.loading)
    yield 900
    out["after_drop"] = yield from js(view, MEASURE)
    # the edit bar's reset: every place, size and removal forgotten
    ike.config["newtab_hidden"] = ["stats"]
    yield from page(ike, view, {"name": [6, 2], "logo": [18, 9], "clock": [0, 0]})
    yield from js(view, "window.ikeEdit(true); 1")
    yield 800
    yield from js(view, "document.querySelector('[data-act=reset]').dispatchEvent(new PointerEvent('pointerdown',"
                        " {bubbles: true, cancelable: true, button: 0})), 1")
    yield from until(lambda: not ike.config["newtab_layout"] and not ike.config["newtab_hidden"])
    out["reset"] = [dict(ike.config["newtab_layout"]), list(ike.config["newtab_hidden"])]
    yield from js(view, "window.ikeEdit(false); 1")
    yield from until(lambda: not view.loading)
    yield 900
    out["after_reset"] = yield from js(view, MEASURE)
'''


def test_dropped_near_its_place_it_goes_back_and_the_reset_still_works(run_ike):
    out = run_ike(EDIT, settings=dict(BASE, ui_effects=True), env=NO_NETWORK, timeout=200)
    home = out["home"]
    cls, colour, acc = out["hint"]
    assert cls.split() == ["kd-home", "on", "near"], cls                # its place shown while it is dragged
    assert colour == acc, (colour, acc)                                 # in the accent colour
    assert out["dropped"] == [{}, {"name": 1.2}], out["dropped"]
    assert out["beside"] == [False, "Back to its place"] and out["unsized"] == {}, (out["beside"], out["unsized"])
    for el in ("logo", "name", "search", "tiles", "stats"):
        assert _same(out["after_drop"][el], home[el]), (el, out["after_drop"][el], home[el])
    assert out["reset"] == [{}, []], out["reset"]
    for el in ("logo", "name", "search", "tiles", "stats", "clock"):
        assert _same(out["after_reset"][el], home[el], HELD.get(el, (0, 1, 2, 3))), (el, out["after_reset"][el])


# --- "Edit page": moved a little, it goes there; resized where the page has it, it stays there ------------
# 1.2.0 (the owner: "I cannot put the elements where I want"): a step of the grid (58 x 75 px here) kept an
# element from moving less, and resizing one pinned it to the grid, away from where it was
# each element, the handle taken (none: the element itself) and how far it is taken, along a corner's diagonal
POINTED = {"search": ("", 30, -24), "name": ("se", 40, 30), "robot": ("se", 40, 30), "clock": ("nw", 40, 14)}
FINE = PREPARE + "POINTED = %r\n" % POINTED + r'''
POINTER = """(function (id, dot, dx, dy) {
  var n = document.querySelector('[data-el=' + id + ']'), r = n.getBoundingClientRect(), t = n, x, y, b,
      ks = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ks'));
  n.dispatchEvent(new PointerEvent('pointermove', {bubbles: true, clientX: r.left + 4, clientY: r.top + 4}));
  if (dot) { t = document.querySelector('.kd-rh.' + dot); b = t.getBoundingClientRect();
             r = {left: b.left + 9, right: b.left + 9, top: b.top + 9, bottom: b.top + 9}; }
  x = (r.left + r.right) / 2; y = (r.top + r.bottom) / 2;
  function ev(k, a, c) { t.dispatchEvent(new PointerEvent(k, {bubbles: true, cancelable: true, clientX: a, clientY: c,
                                                              button: 0, pointerId: 1})); }
  ev('pointerdown', x, y); ev('pointermove', x + 6 * ks, y + 6 * ks); ev('pointermove', x + dx * ks, y + dy * ks);
  ev('pointerup', x + dx * ks, y + dy * ks);
  return 1;
})"""

def steps(ike, qapp, out):
    win, view = prepare(ike)
    out["home"] = yield from page(ike, view, {})
    for el, (dot, dx, dy) in POINTED.items():
        ike.config["newtab_size"] = {}
        yield from page(ike, view, {}, 600)
        yield from js(view, "window.ikeEdit(true); 1")
        yield 800
        yield from js(view, POINTER + "(%r, %r, %d, %d)" % (el, dot, dx, dy))
        yield from until(lambda: ike.config["newtab_layout"] or ike.config["newtab_size"])
        yield from js(view, "window.ikeEdit(false); 1")
        yield from until(lambda: not view.loading)
        yield 900
        out[el] = [(yield from js(view, MEASURE))[el], dict(ike.config["newtab_layout"]), dict(ike.config["newtab_size"])]
'''


def test_an_element_goes_where_it_is_put_and_grows_where_it_is(run_ike):
    out = run_ike(FINE, settings=dict(BASE, ui_effects=True), env=NO_NETWORK, timeout=200)
    home = out["home"]
    box, at, size = out["search"]                       # moved 30 px right and 24 up: there, to half a point
    assert list(at) == ["search"] and not size, (at, size)
    assert abs(box[0] - home["search"][0] - 30) <= 1400 / 96 / 2 + 1, (box, home["search"])
    assert abs(box[1] - home["search"][1] + 24) <= 900 / 48 / 2 + 1, (box, home["search"])
    for el, grew in (("name", True), ("robot", True), ("clock", False)):
        box, at, size = out[el]
        h = home[el]
        assert at == {} and (size[el] > 1) == grew, (el, at, size)
        if el == "name":                                # the column's: from its middle
            assert abs(box[0] + box[2] - h[0] - h[2]) <= 2 and abs(box[1] + box[3] - h[1] - h[3]) <= 2, (box, h)
        else:                                           # a corner's: from its corner, the far handle with the pointer
            keep, far = ((0, 1), (2, 3)) if el == "robot" else ((2, 3), (0, 1))
            assert _same(box, h, keep), (el, box, h)
            dx, dy = POINTED[el][1:]
            assert abs(box[far[0]] - h[far[0]] - dx) <= 10 and abs(box[far[1]] - h[far[1]] - dy) <= 10, (el, box, h)


# --- the tiles' close buttons ----------------------------------------------------------------------------
CLOSE = PREPARE + r'''
from PyQt6.QtCore import QCoreApplication, QEvent, QPointF, Qt
from PyQt6.QtGui import QKeyEvent, QMouseEvent

LOOK = """(function () {
  var b = document.querySelector('.tile .hide'), c = b.querySelector('circle'), p = b.querySelector('path'),
      r = b.getBoundingClientRect(), s = getComputedStyle(b);
  return {fill: getComputedStyle(c).fill, stroke: getComputedStyle(p).stroke, opacity: s.opacity,
          outline: s.outlineStyle, focused: document.activeElement === b, title: b.title,
          box: [r.left, r.top, r.width, r.height], tiles: document.querySelectorAll('.tile .hide').length};
})()"""

def mouse(view, kind, x, y, held):
    t = view.focusProxy() or view
    z = view.zoomFactor()
    button = Qt.MouseButton.LeftButton if kind != QEvent.Type.MouseMove else Qt.MouseButton.NoButton
    QCoreApplication.sendEvent(t, QMouseEvent(kind, QPointF(x * z, y * z), t.mapToGlobal(QPointF(x * z, y * z)),
                                              button, held, Qt.KeyboardModifier.NoModifier))

def css(c):
    return "rgb(%d, %d, %d)" % (c.red(), c.green(), c.blue())

def steps(ike, qapp, out):
    from ike import polish
    win, view = prepare(ike)
    yield from page(ike, view, {})
    pal = ike.shields.newtab_palette()
    out["want"] = [[css(c) for c in polish.closer(polish.CLOSE_SIZE).colours(pal, h, p)]
                   for h, p in ((False, False), (True, False), (True, True))]
    out["rest"] = yield from js(view, LOOK)
    x, y = out["rest"]["box"][0] + 10, out["rest"]["box"][1] + 10
    mouse(view, QEvent.Type.MouseMove, x, y, Qt.MouseButton.NoButton)
    yield 400
    out["hover"] = yield from js(view, LOOK)
    mouse(view, QEvent.Type.MouseButtonPress, x, y, Qt.MouseButton.LeftButton)
    yield 400
    out["press"] = yield from js(view, LOOK)
    mouse(view, QEvent.Type.MouseButtonRelease, x, y, Qt.MouseButton.NoButton)
    yield from until(lambda: ike.config["newtab_tiles_hidden"])
    out["hidden"] = list(ike.config["newtab_tiles_hidden"])
    # reached with Tab: shown, with its ring
    yield from page(ike, view, {})
    mouse(view, QEvent.Type.MouseMove, 2, 2, Qt.MouseButton.NoButton)
    t = view.focusProxy() or view
    for _ in range(14):
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            QCoreApplication.sendEvent(t, QKeyEvent(kind, Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier))
        yield 120
        look = yield from js(view, LOOK)
        if look["focused"]:
            break
    out["focus"] = look
'''


def test_the_tiles_close_buttons_are_ikes(run_ike):
    out = run_ike(CLOSE, settings=dict(BASE, ui_effects=False), env=NO_NETWORK, timeout=150)
    (rest, rest_x), (hover, hover_x), (press, press_x) = out["want"]
    assert rest != hover != press != rest, out["want"]                  # three colours, as the tabs' close button
    assert [out["rest"]["fill"], out["rest"]["stroke"], out["rest"]["opacity"]] == [rest, rest_x, "0"], out["rest"]
    assert [out["hover"]["fill"], out["hover"]["stroke"], out["hover"]["opacity"]] == [hover, hover_x, "1"], out
    assert [out["press"]["fill"], out["press"]["stroke"]] == [press, press_x], out["press"]
    assert out["rest"]["title"] == "Hide this tile" and out["rest"]["box"][2:] == [20, 20], out["rest"]
    assert out["hidden"] == ["https://alpha.example/"], out["hidden"]     # a click still hides the tile
    f = out["focus"]
    assert f["focused"] and f["opacity"] == "1" and f["outline"] == "solid", f


def test_the_close_colours_come_from_the_close_button():
    """One source for the colours: the page takes closebutton's own, as CSS variables."""
    from PyQt6.QtGui import QColor, QPalette

    from ike import closebutton, newtab
    page = (APP / "ike" / "resources" / "newtab.html").read_text("utf-8")
    assert "{{close}}" in page and "#da4453" not in page.lower()
    css = closebutton.CloseButtonStyle().css(QPalette(QColor("#31363b")))
    assert css.startswith("--xw:1.01;--x:rgba(") and "--x-h:" in css and "--xc-p:" in css, css
    assert 'viewBox="0 0 18 18"' in newtab.CLOSE_MARK and "M5 5l8 8M13 5l-8 8" in newtab.CLOSE_MARK
