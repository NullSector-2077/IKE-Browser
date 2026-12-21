"""The pictures of the interface themes in the bars, and the colours suggested from a user's picture.

1.1.48 (the owner's choice of the mockups): a theme may paint a picture in the toolbar, the bookmarks
bar and the tab row: fine circuit traces (I.K.E. Cyber), scanlines and a floor grid (Neon city),
carbon fibre (Carbon), northern lights (Aurora), a dot grid (Porcelain), or a picture of the user's
own with a see-through veil that keeps the text readable. Everything is painted by the processor with
QPainter, once for each bar's size, theme and screen scale, into a picture the bar keeps (_bar_pixmap):
a repaint copies that picture, so at rest a theme costs nothing more than its flat colour, and nothing
here runs a timer or needs a graphics card. "Follow the system" paints nothing.

A bar paints its part in its own paint routine (window.NavBar, window.BookmarksBar) or, for the tab
row, through RowArt; attach() tells each bar its part when a theme is applied (themes.style_window).

A user's picture is copied into I.K.E.'s own folder (store_picture): scaled down, painted afresh into
a new picture and saved as JPEG, so nothing of the original file's own data (place, camera, notes)
is kept, and the theme stays when the original moves; a copy no theme uses any more is deleted
(forget_unused). suggest() proposes the theme's colours from the part of the picture the bars show.
"""

import colorsys
import hashlib
import math
import os
import random
import re
from pathlib import Path

from PyQt6.QtCore import QBuffer, QByteArray, QEvent, QIODevice, QObject, QPoint, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient

from .effects import blend
from .uistyle import contrast

BARS = ("toolbar", "bookmarks", "tabs")
# which bars each built-in picture is painted in
# Carbon in the bookmarks bar too since 2026-12-21 (the owner: it did not take the theme like the toolbar)
KINDS = {"circuit": BARS, "neon": BARS, "carbon": BARS, "aurora": BARS, "dots": ("tabs",)}
HEADER = 150             # px: the picture the three bars share (aurora, a user's): they take about 116 of it
STEP = 6                 # px between two circuit lanes
TILE = 640               # px: the width of a circuit tile, repeated without a seam
CIRCUIT_LINE = QColor("#3daee9")
READABLE = 4.5           # WCAG AA: the least contrast of the text on a user's picture
ACCENT_LEAST = 3.0       # the accent on its bar
VEIL_MOST = 0.9
PICTURE_SIDE = 3840      # px: the longest side of I.K.E.'s copy of a user's picture
PICTURE_NAME = re.compile(r"picture-[0-9a-f]{16}\.jpg")
LIGHT_TEXT, DARK_TEXT = QColor("#f6f4fa"), QColor("#18141e")


# --- what a theme asks for -----------------------------------------------------------------------
def kind(theme):
    """The theme's picture: a key of KINDS, "picture" (a user's own) or None."""
    if not isinstance(theme, dict):
        return None
    if theme.get("image"):
        return "picture"
    art = theme.get("art")
    return art if art in KINDS else None


def has_art(theme, bar):
    k = kind(theme)
    if k == "picture":
        return bar in picture_settings(theme)["bars"]
    return k is not None and bar in KINDS[k]


def glow(theme):
    """How strong the light under the toolbar is (0: none)."""
    try:
        return max(0.0, min(1.0, float(theme.get("glow") or 0)))
    except (TypeError, ValueError):
        return 0.0


def second(theme):
    """The theme's second accent (the accent where it has none)."""
    c = QColor(str(theme.get("second", "")))
    return c if c.isValid() else QColor(theme["accent"])


def picture_settings(theme):
    """A user's picture theme's choices, checked and clamped."""
    bars = theme.get("image_bars")
    bars = [b for b in bars if b in BARS] if isinstance(bars, list) else list(BARS)
    veil = QColor(str(theme.get("veil", "")))

    def number(key, default, top):
        try:
            return max(0.0, min(top, float(theme.get(key, default))))
        except (TypeError, ValueError):
            return default
    return {"name": Path(str(theme.get("image", ""))).name, "bars": bars,
            "mode": "tile" if theme.get("image_mode") == "tile" else "span",
            "pos": number("image_pos", 0.5, 1.0), "veil": veil if veil.isValid() else QColor(theme["toolbar"]),
            "alpha": number("veil_alpha", 0.0, VEIL_MOST)}


def _signature(theme):
    return repr(sorted((k, str(v)) for k, v in theme.items()))


# --- the bars ------------------------------------------------------------------------------------
def attach(win, theme):
    """Tell each bar of win its part of theme's picture (theme None: no picture anywhere)."""
    sig = _signature(theme) if theme is not None else ""
    for name, bar in (("nav", "toolbar"), ("bookbar", "bookmarks"), ("htab_row", "tabs")):
        widget = getattr(win, name, None)
        if widget is None:
            continue
        widget.ike_art = (theme, bar, sig) if has_art(theme, bar) else None
        widget._ike_art_kept = None
        widget.update()
    row = getattr(win, "htab_row", None)
    if row is not None:
        hook = row.findChild(RowArt) or RowArt(row)
        row.removeEventFilter(hook)
        if row.ike_art is not None:
            # installed last, so it paints first: under the private window's tint (polish.PrivateTint)
            row.installEventFilter(hook)


class RowArt(QObject):
    """The tab row's picture, painted under its tabs (the row is a plain widget, with no paint
    routine of its own)."""

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Paint:
            paint(obj, event.rect() if hasattr(event, "rect") else obj.rect())
        return False


def paint(widget, rect):
    """The widget's part of its theme's picture over rect (nothing without one)."""
    art = getattr(widget, "ike_art", None)
    if art is None or rect.isEmpty():
        return
    pm = _bar_pixmap(widget, art)
    dpr = pm.devicePixelRatio()
    r = QRectF(rect)
    p = QPainter(widget)
    p.drawPixmap(r, pm, QRectF(r.x() * dpr, r.y() * dpr, r.width() * dpr, r.height() * dpr))
    p.end()


def _offset(widget):
    """Where widget is in the picture its window's bars share: from the toolbar's top left corner."""
    win = widget.window()
    at = widget.mapTo(win, QPoint(0, 0))
    nav = getattr(win, "nav", None)
    top = nav.mapTo(win, QPoint(0, 0)).y() if nav is not None and nav is not widget else at.y()
    return at.x(), at.y() - top


def strip_width(widget):
    """The width of the shared picture: the screen's, so a resize only shows more or less of it."""
    screen = widget.screen()
    return max(widget.window().width(), screen.geometry().width() if screen is not None else 0)


def _bar_pixmap(widget, art):
    """The bar's picture at its size, made again only when the size, the theme or the scale changed."""
    theme, bar, sig = art
    dpr = widget.devicePixelRatioF() or 1.0
    w, h = max(1, widget.width()), max(1, widget.height())
    shared = kind(theme) in ("aurora", "picture")
    off = _offset(widget) if shared else (0, 0)
    room = strip_width(widget) if shared else 0
    key = (sig, bar, w, h, dpr, off, room)
    kept = getattr(widget, "_ike_art_kept", None)
    if kept is not None and kept[0] == key:
        return kept[1]
    pm = QPixmap(round(w * dpr), round(h * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    paint_art(p, theme, bar, w, h, dpr, off, room)
    p.end()
    widget._ike_art_kept = (key, pm)
    return pm


def paint_art(p, theme, bar, w, h, dpr, off=(0, 0), room=0, image=None):
    """Theme's picture for bar, w x h px, painted by p. off: where the bar is in the picture the bars
    share, room: that picture's width; image: a user's picture not stored yet (the editor's)."""
    k = kind(theme)
    if image is None and not has_art(theme, bar):
        return
    if k == "picture" or image is not None:
        _picture(p, theme, w, h, dpr, off, max(room, w), image)
    elif k == "aurora":
        _aurora(p, theme, bar, w, h, dpr, off, max(room, w))
    elif k is not None:
        {"circuit": _circuit, "neon": _neon, "carbon": _carbon, "dots": _dots}[k](p, theme, bar, w, h, dpr)
    if bar == "toolbar" and glow(theme) > 0:
        _glow_line(p, theme, w, h)


# --- the pictures painted by code ---------------------------------------------------------------
_tiles = {}              # (what, size, scale, colours): a tile, made once


def _tile(key, make):
    if key not in _tiles:
        if len(_tiles) > 24:
            _tiles.clear()
        _tiles[key] = make()
    return _tiles[key]


def _blank(w, h, dpr):
    pm = QPixmap(max(1, round(w * dpr)), max(1, round(h * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    return pm


def _tiled(p, w, h, tile):
    p.drawTiledPixmap(QRectF(0, 0, w, h), tile)


def traces(width, height, count, seed, edges_only=False, gold=True):
    """[(points, end, end)]: circuit traces on 6-px lanes, buses of one to three that run right and
    jog at 45 degrees, an octagonal pad or a via at their ends (now and then a gold pad), wrapped
    on the tile's width so it repeats without a seam; edges_only: only along the top and bottom
    lanes (a bar with names on it)."""
    rnd = random.Random(seed)
    cols, rows = width // STEP, max(1, (height - 4) // STEP)
    busy, out = set(), []
    for _ in range(count * 40):
        if len(out) >= count:
            break
        lanes = rnd.choice((1, 1, 2, 2, 3))
        path = _walk(rnd, rnd.randrange(cols), rnd.randrange(max(1, rows - lanes + 1)), lanes, rows)
        cells = {(c % cols, r + k) for c, r in path for k in range(lanes)}
        halo = {((x + dx) % cols, y + dy) for x, y in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if halo & busy or (edges_only and any(0 < r + k < rows - 1 for _c, r in path for k in range(lanes))):
            continue
        busy |= cells
        for k in range(lanes):
            ends = [rnd.choice(("pad", "pad", "via", "none")) for _e in range(2)]
            if gold and rnd.random() < 0.05:
                ends[1] = "gold"
            out.append((_corners([(c * STEP + 3, (r + k) * STEP + 5) for c, r in path]), ends[0], ends[1]))
    return out


def _walk(rnd, c, r, lanes, rows):
    """A trace's cells: to the right, now and then a lane up or down."""
    path = [(c, r)]
    for _ in range(rnd.randint(6, 26)):
        dr = rnd.choice((-1, 1)) if rnd.random() < 0.16 else 0
        if not (0 <= r + dr and r + dr + lanes - 1 < rows):
            dr = 0
        c, r = c + 1, r + dr
        path.append((c, r))
    return path


def _corners(points):
    """Only the points where a trace turns, and its ends."""
    keep = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            keep.append(b)
    keep.append(points[-1])
    return keep


def octagon(x, y, r):
    """I.K.E.'s octagon around (x, y), r its half width."""
    k = r * (math.sqrt(2) - 1)
    path = QPainterPath(QPointF(x - k, y - r))
    for px, py in ((x + k, y - r), (x + r, y - k), (x + r, y + k), (x + k, y + r), (x - k, y + r),
                   (x - r, y + k), (x - r, y - k)):
        path.lineTo(px, py)
    path.closeSubpath()
    return path


# each bar's traces: how many in a tile, the seed of their pattern, their strength, only along the edges
CIRCUITS = {"toolbar": (30, 11, 0.15, False), "bookmarks": (10, 5, 0.11, True), "tabs": (22, 23, 0.12, False)}


def _circuit_tile(bar, h, dpr, gold):
    count, seed, alpha, edges = CIRCUITS[bar]
    pm = _blank(TILE, h, dpr)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for shift in (-TILE, 0, TILE):                 # the copies either side: no seam where it repeats
        for pts, a, b in traces(TILE, h, count, seed, edges, gold=bar == "toolbar"):
            pts = [QPointF(x + shift, y) for x, y in pts]
            line = QColor(CIRCUIT_LINE)
            line.setAlphaF(alpha)
            p.setPen(QPen(line, 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline(pts)
            for at, end in ((pts[0], a), (pts[-1], b)):
                _pad(p, at, end, alpha, gold)
    p.end()
    return pm


def _pad(p, at, end, alpha, gold):
    if end == "none":
        return
    colour = QColor(gold if end == "gold" else CIRCUIT_LINE)
    colour.setAlphaF(min(0.55, alpha * {"pad": 1.5, "via": 1.7, "gold": 2.6}[end]))
    if end == "pad":
        p.setPen(QPen(colour, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(octagon(at.x(), at.y(), 2.4))
        return
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(colour)
    if end == "via":
        p.drawEllipse(at, 1.3, 1.3)
    else:
        p.drawPath(octagon(at.x(), at.y(), 2.4))


def _circuit(p, theme, bar, w, h, dpr):
    gold = second(theme)
    _tiled(p, w, h, _tile(("circuit", bar, h, dpr, gold.rgba()), lambda: _circuit_tile(bar, h, dpr, gold)))


def _carbon_tile(dpr):
    """2/2 twill carbon fibre, 16 px: each tow a short cylinder, lighter across the weave than along it."""
    cell, n = 4, 4
    pm = _blank(cell * n, cell * n, dpr)
    p = QPainter(pm)
    for r in range(n):
        for c in range(n):
            across = ((c + r) // 2) % 2 == 0
            x, y = c * cell, r * cell
            g = QLinearGradient(QPointF(x, y), QPointF(x, y + cell) if across else QPointF(x + cell, y))
            low, high = (19, 15) if across else (15, 8)
            for t in (0.0, 0.5, 1.0):
                v = round(low + high * math.sin(math.pi * (0.1 + 0.8 * t)))
                g.setColorAt(t, QColor(v, v, min(255, round(v * 1.02))))
            p.fillRect(QRectF(x, y, cell, cell), g)
    p.end()
    return pm


def _carbon(p, theme, bar, w, h, dpr):
    p.save()
    p.setOpacity(0.9 if bar == "toolbar" else 0.7)
    _tiled(p, w, h, _tile(("carbon", dpr), lambda: _carbon_tile(dpr)))
    p.restore()


def _dots(p, theme, bar, w, h, dpr):
    """A barely visible grid of dots, 8 px apart."""
    ink = QColor(theme["text"])

    def make():
        pm = _blank(8, 8, dpr)
        q = QPainter(pm)
        q.setRenderHint(QPainter.RenderHint.Antialiasing)
        dot = QColor(ink)
        dot.setAlphaF(0.12)
        q.setPen(Qt.PenStyle.NoPen)
        q.setBrush(dot)
        q.drawEllipse(QPointF(4, 4), 0.7, 0.7)
        q.end()
        return pm
    _tiled(p, w, h, _tile(("dots", dpr, ink.rgba()), make))


def _neon(p, theme, bar, w, h, dpr):
    """Faint scanlines; in the toolbar a magenta glow from one corner and a cyan one from the other,
    under the tabs a floor grid in perspective with a haze at its horizon."""
    line = QColor(255, 255, 255, 6 if bar != "toolbar" else 8)
    for y in range(0, h, 3):
        p.fillRect(QRectF(0, y, w, 1), line)
    if bar == "toolbar":
        for x, colour in ((0, QColor(theme["accent"])), (w, second(theme))):
            g = QRadialGradient(QPointF(x, h), max(h * 4.0, w * 0.22))
            colour.setAlphaF(0.2)
            g.setColorAt(0, colour)
            g.setColorAt(1, QColor(0, 0, 0, 0))
            p.fillRect(QRectF(0, 0, w, h), g)
    elif bar == "tabs":
        _floor(p, QColor(theme["accent"]), w, h)


def _floor(p, colour, w, h):
    haze = QLinearGradient(0, 0, 0, h)
    top = QColor(colour)
    top.setAlphaF(0.18)
    haze.setColorAt(0, top)
    haze.setColorAt(0.6, QColor(0, 0, 0, 0))
    p.fillRect(QRectF(0, 0, w, h), haze)
    ink = QColor(colour)
    ink.setAlphaF(0.16)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(ink, 1))
    horizon, vx = -30.0, w / 2
    reach = int(w / 2 / (8 + 56 * -horizon / (h - horizon))) + 2
    for i in range(-reach, reach + 1):           # the lines that run to the vanishing point
        p.drawLine(QPointF(vx + i * 8, horizon), QPointF(vx + i * 64, h))
    y, gap = 2.0, 3.0
    while y < h:                                  # the cross lines, wider apart nearer the viewer
        p.drawLine(QPointF(0, y), QPointF(w, y))
        y, gap = y + gap, gap * 1.35
    p.restore()


def _glow_line(p, theme, w, h):
    """The light at the foot of the toolbar: a hairline, brightest in the middle, and its soft glow."""
    strength = glow(theme)
    a, b = QColor(theme["accent"]), second(theme)
    if kind(theme) == "circuit":
        b = QColor(a)                            # the Cyber line is all cyan: gold only as a small accent
    g = QLinearGradient(0, 0, w, 0)
    for t, c, k in ((0.0, a, 0.0), (0.18, a, 0.6), (0.5, blend(a, b, 0.5), 1.0), (0.82, b, 0.6), (1.0, b, 0.0)):
        c = QColor(c)
        c.setAlphaF(0.85 * strength * k)
        g.setColorAt(t, c)
    p.fillRect(QRectF(0, h - 1, w, 1), g)
    p.save()
    for y, k in ((h - 2, 0.45), (h - 3, 0.2), (h - 4, 0.08)):      # its glow, fading upwards
        p.setOpacity(k)
        p.fillRect(QRectF(0, y, w, 1), g)
    p.restore()


# --- the pictures the three bars share --------------------------------------------------------------
_strips = {}             # (what, width, height, scale): the picture the three bars share, made once


def _strip(key, w, h, dpr, make):
    if key not in _strips:
        if len(_strips) > 4:
            _strips.clear()
        pm = _blank(w, h, dpr)
        q = QPainter(pm)
        make(q)
        q.end()
        _strips[key] = pm
    return _strips[key]


def _slice(p, strip, off, w, h):
    """The bar's own part of the shared picture."""
    dpr = strip.devicePixelRatio()
    p.drawPixmap(QRectF(0, 0, w, h), strip, QRectF(off[0] * dpr, off[1] * dpr, w * dpr, h * dpr))


def _aurora(p, theme, bar, w, h, dpr, off, room):
    strip = _strip(("aurora", room, HEADER, dpr), room, HEADER, dpr, lambda q: _ribbons(q, room, HEADER))
    _slice(p, strip, off, w, h)
    if bar == "tabs":                              # the tab row a little darker
        shade = QColor(theme["tabs"])
        shade.setAlphaF(0.35)
        p.fillRect(QRectF(0, 0, w, h), shade)


# two ribbons: their colours along the width, where they run, how high
RIBBONS = ((("#2dd4bf", 0.0), ("#34d399", 0.55), ("#60a5fa", 1.0)), 0.3, 1.3, 0.4, (0.0, 0.85)), \
          ((("#6366f1", 0.0), ("#8b5cf6", 0.45), ("#d946ef", 0.8), ("#f472b6", 1.0)), 0.24, 1.1, 2.2, (0.3, 1.0))


def _ribbons(p, w, h):
    """Northern lights: each ribbon combed into curtains, column by column, brightest at its foot."""
    for stops, base, waves, phase, (start, end) in RIBBONS:
        for x in range(0, w, 2):
            t = x / max(1, w)
            if not start <= t <= end:
                continue
            fade = math.sin(math.pi * (t - start) / (end - start))
            comb = 0.7 + 0.3 * math.sin(x / 5.0 + phase) * math.sin(x / 17.0 + 2 * phase)
            y = h * (base + 0.22 * math.sin(2 * math.pi * t * waves + phase) + 0.07 * math.sin(t * 26 + phase))
            _curtain(p, x, y, h * 0.3, _colour_at(stops, t), 0.55 * fade * comb)


def _colour_at(stops, t):
    for (a, ta), (b, tb) in zip(stops, stops[1:]):
        if ta <= t <= tb:
            return blend(QColor(a), QColor(b), (t - ta) / max(1e-6, tb - ta))
    return QColor(stops[-1][0])


def _curtain(p, x, y, size, colour, alpha):
    g = QLinearGradient(0, y - size * 1.6, 0, y + size * 0.35)
    clear = QColor(colour)
    clear.setAlpha(0)
    lit = QColor(colour)
    lit.setAlphaF(max(0.0, min(1.0, alpha)))
    g.setColorAt(0, clear)
    g.setColorAt(0.8, lit)
    g.setColorAt(1, clear)
    p.fillRect(QRectF(x, y - size * 1.6, 2, size * 1.95), g)


def _picture(p, theme, w, h, dpr, off, room, image=None):
    """A user's picture: one picture across the three bars, or repeated, under its veil."""
    s = picture_settings(theme)
    image = image if image is not None else stored_image(s["name"])
    if image is None or image.isNull():
        return
    key = ("picture", image.cacheKey(), s["mode"], s["pos"], s["veil"].rgba(), s["alpha"], room, dpr)
    strip = _strip(key, room, HEADER, dpr, lambda q: _lay_picture(q, image, s, room, HEADER))
    _slice(p, strip, off, w, h)


def _lay_picture(p, image, s, w, h):
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    iw, ih = image.width(), image.height()
    if s["mode"] == "tile":
        tw = iw * h / ih
        x = 0.0
        while x < w:
            p.drawImage(QRectF(x, 0, tw, h), image)
            x += tw
    else:
        scale = max(w / iw, h / ih)
        top = s["pos"] * (ih * scale - h)
        p.drawImage(QRectF(0, 0, w, h), image, QRectF(0, top / scale, w / scale, h / scale))
    veil = QColor(s["veil"])
    veil.setAlphaF(s["alpha"])
    p.fillRect(QRectF(0, 0, w, h), veil)


# --- a user's picture, kept in I.K.E.'s own folder ---------------------------------------------------
def folder():
    from .config import CONFIG_DIR
    return CONFIG_DIR / "themes"


def bare(image):
    """The picture painted afresh into a new one: its pixels only, none of the file's own data."""
    out = QImage(image.size(), QImage.Format.Format_RGB32)
    out.fill(QColor("black"))
    p = QPainter(out)
    p.drawImage(0, 0, image)
    p.end()
    return out


def store_picture(path, where=None):
    """Copy the picture of path into I.K.E.'s folder: (its name there, "") or ("", the reason it was not)."""
    from . import newtabbg
    image, problem = newtabbg.load_scaled(path, PICTURE_SIDE)
    if problem:
        return "", problem
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    if not bare(image).save(buf, "JPEG", 90):
        return "", newtabbg.NOT_SAVED
    raw = bytes(data)
    name = "picture-%s.jpg" % hashlib.sha256(raw).hexdigest()[:16]
    target = Path(where or folder())
    try:
        target.mkdir(parents=True, exist_ok=True)
        tmp = target / (name + ".part")
        tmp.write_bytes(raw)
        os.replace(tmp, target / name)
    except OSError:
        return "", newtabbg.NOT_SAVED
    return name, ""


def forget_unused(config, where=None):
    """Delete the copies no saved theme uses any more."""
    used = {picture_settings(t)["name"] for t in (config["ui_themes"] or {}).values() if isinstance(t, dict)}
    target = Path(where or folder())
    try:
        found = [f for f in target.iterdir() if PICTURE_NAME.fullmatch(f.name) and f.name not in used]
    except OSError:
        return
    for f in found:
        try:
            f.unlink()
        except OSError:
            pass


_stored = {}             # name: the picture, read once


def stored_image(name, where=None):
    """A copy kept in I.K.E.'s folder, or None (only I.K.E.'s own names, never a path)."""
    if not PICTURE_NAME.fullmatch(name or ""):
        return None
    path = Path(where or folder()) / name
    if name not in _stored:
        image = QImage(str(path))
        if image.isNull():
            return None
        if len(_stored) > 2:
            _stored.clear()
        _stored[name] = image
    return _stored[name]


# --- the colours suggested from a picture -----------------------------------------------------------
def band(image, pos, mode="span", room=1280):
    """The part of the picture the bars show: across a picture room px wide (strip_width), at pos."""
    ratio = HEADER / max(1, room)
    if mode == "tile" or image.height() <= image.width() * ratio:
        return image
    h = max(1, round(image.width() * ratio))
    return image.copy(0, round(pos * (image.height() - h)), image.width(), h)


def pixels(image):
    """[(r, g, b)] of the picture scaled to 64 x 16: a thousand pixels say its colours."""
    small = image.scaled(64, 16, Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)
    return [QColor(small.pixel(x, y)).getRgb()[:3] for y in range(small.height()) for x in range(small.width())]


def swatches(px, k=5, rounds=8):
    """[(QColor, share)] of the picture's k main colours, the largest share first (k-means, started
    from the pixels at k steps of lightness, so the same picture always gives the same colours)."""
    order = sorted(px, key=sum)
    centres = [order[int((i + 0.5) * len(order) / k)] for i in range(k)]
    for _ in range(rounds):
        groups = [[] for _c in centres]
        for c in px:
            groups[min(range(k), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, centres[i])))].append(c)
        centres = [tuple(sum(v) / len(g) for v in zip(*g)) if g else centres[i] for i, g in enumerate(groups)]
    shares = sorted(((len(g) / len(px), centres[i]) for i, g in enumerate(groups)), reverse=True)
    return [(QColor(*(round(v) for v in c)), share) for share, c in shares]


def _veiled(colour, veil, alpha):
    return blend(QColor(colour), veil, alpha)


def suggest(image):
    """What the theme editor proposes for this part of a picture: its swatches, the text colour, the
    veil and the least strength that keeps the text readable on it, the accent and the five colours."""
    px = pixels(image)
    found = swatches(px)
    dark = sum(_luminance(c) for c in px) / len(px) < 0.4
    text = QColor(LIGHT_TEXT if dark else DARK_TEXT)
    shadow = min((c for c, share in found if share > 0.05), key=_luminance_of, default=found[0][0])
    h, _l, s = colorsys.rgb_to_hls(shadow.redF(), shadow.greenF(), shadow.blueF())
    veil = QColor.fromRgbF(*colorsys.hls_to_rgb(h, 0.08 if dark else 0.94, min(s, 0.55)))
    worst = sorted(px, key=_luminance)[int(len(px) * (0.97 if dark else 0.03))]
    average = QColor(*(round(sum(v) / len(px)) for v in zip(*px)))
    alpha = least_veil(text, veil, [QColor(*worst), average])
    vivid = max((c for c, share in found if share > 0.06), key=_vivid, default=found[0][0])
    out = {"swatches": found, "dark": dark, "text": text, "veil": veil, "alpha": alpha, "worst": QColor(*worst),
           "average": average}
    out["accent"] = accent_for(vivid, _veiled(average, veil, alpha), dark)
    return out


def least_veil(text, veil, under):
    """The least strength of the veil (in steps of 0.01) at which text reads at READABLE on every
    colour of under seen through it."""
    alpha = 0.0
    while alpha < VEIL_MOST and min(contrast(text, _veiled(c, veil, alpha)) for c in under) < READABLE:
        alpha = round(alpha + 0.01, 2)
    return alpha


def accent_for(swatch, bar, dark):
    """A swatch made a vivid accent that stands out ACCENT_LEAST:1 on the bar."""
    h, lightness, s = colorsys.rgb_to_hls(swatch.redF(), swatch.greenF(), swatch.blueF())
    s = max(s, 0.65)
    colour = QColor.fromRgbF(*colorsys.hls_to_rgb(h, lightness, s))
    while contrast(colour, bar) < ACCENT_LEAST and (lightness < 0.97 if dark else lightness > 0.03):
        lightness += 0.02 if dark else -0.02
        colour = QColor.fromRgbF(*colorsys.hls_to_rgb(h, max(0.0, min(1.0, lightness)), s))
    return colour


def theme_colours(found, veil, alpha, accent):
    """The five colours of a picture theme (menus, fields and windows take the picture's shade)."""
    text = found["text"]
    toolbar = _veiled(found["average"], veil, alpha)
    tabs = blend(toolbar, QColor("black"), 0.15 if found["dark"] else 0.05)
    h, _l, _s = colorsys.rgb_to_hls(veil.redF(), veil.greenF(), veil.blueF())
    background = QColor.fromRgbF(*colorsys.hls_to_rgb(h, 0.07 if found["dark"] else 0.96, 0.35))
    return {"background": background.name(), "text": text.name(), "accent": accent.name(),
            "toolbar": toolbar.name(), "tabs": tabs.name()}


def _luminance(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _luminance_of(colour):
    return _luminance(colour.getRgb()[:3])


def _vivid(colour):
    _h, lightness, s = colorsys.rgb_to_hls(colour.redF(), colour.greenF(), colour.blueF())
    return s * (1 - abs(lightness - 0.55))
