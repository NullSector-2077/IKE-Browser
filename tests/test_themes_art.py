"""The interface themes' pictures and the address field's shape (1.1.48, the owner's choice of the mockups).

- every ready-made theme paints its bars without errors, at several sizes and at 1x and 2x, and only
  in the bars it is meant for; High contrast and "Follow the system" paint nothing in the bars;
- the pictures are made once: a bar at rest repaints from the picture it keeps, and no timer runs for them;
- the old themes' keys (Night, Forest, Paper) lead to their successors;
- the colours suggested from a picture keep the text at 4.5:1 or more on the picture under its veil;
- I.K.E.'s copy of a user's picture holds none of the file's own data, and goes with its theme;
- the address field's cut-corner outline stays inside the field at any size and scale, its straight
  edges on whole device pixels, with the shield inside its cut corner.
"""

import json
import sys

import pytest
from conftest import APP

sys.path.insert(0, str(APP))
from PyQt6.QtCore import QRectF  # noqa: E402
from PyQt6.QtGui import QColor, QImage, QPainterPath, QPolygonF  # noqa: E402

from ike import config as ike_config  # noqa: E402
from ike import polish, themeart  # noqa: E402
from ike.effects import blend  # noqa: E402
from ike.uistyle import contrast  # noqa: E402

PAINTS = r"""
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QPixmap, QPainter

def painted(theme, bar, w, h, dpr):
    from ike import themeart
    pm = QPixmap(round(w * dpr), round(h * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    themeart.paint_art(p, theme, bar, w, h, dpr, (0, 0), w)
    p.end()
    img = pm.toImage()
    step = max(1, img.width() // 97)
    return sum(1 for x in range(0, img.width(), step) for y in range(img.height()) if img.pixelColor(x, y).alpha())

def timers(win):
    return sorted("%s:%d" % (type(t.parent()).__name__, t.interval()) for t in win.findChildren(QTimer) if t.isActive())

def steps(ike, qapp, out):
    from ike import themeart, themes
    win = ike.windows[0]
    win.resize(1100, 600)
    win.show()
    yield 1500
    out["system"] = [getattr(win.nav, "ike_art", None), getattr(win.htab_row, "ike_art", None),
                     win.tabbar.autoFillBackground()]
    out["timers_system"] = timers(win)
    out["painted"], out["bars"], out["kept"], out["timers"] = {}, {}, {}, {}
    for key in themes.BUILTIN:
        theme = themes.BUILTIN[key]
        out["painted"][key] = {bar: [painted(theme, bar, w, h, dpr) for w, h in ((180, 26), (1280, 46), (2560, 40))
                                     for dpr in (1.0, 2.0)] for bar in themeart.BARS}
        ike.config["ui_scheme"] = "theme:" + key
        themes.apply(ike.config)
        yield 900
        win.grab()
        out["bars"][key] = [w.ike_art is not None for w in (win.nav, win.bookbar, win.htab_row)]
        first = [getattr(w, "_ike_art_kept", None) for w in (win.nav, win.htab_row)]
        win.nav.update()
        win.htab_row.update()
        yield 300
        win.grab()
        again = [getattr(w, "_ike_art_kept", None) for w in (win.nav, win.htab_row)]
        out["kept"][key] = [a is b for a, b in zip(first, again)]
        yield 600
        out["timers"][key] = timers(win)
    ike.config["ui_scheme"] = "system"
    themes.apply(ike.config)
    yield 300
    out["back"] = [win.nav.ike_art, win.bookbar.ike_art, win.htab_row.ike_art, win.tabbar.autoFillBackground()]
"""


def test_each_theme_paints_its_bars_once_and_nothing_else(run_ike):
    out = run_ike(PAINTS, settings={"bookmarks_bar": "always"}, timeout=180)
    assert out["system"] == [None, None, False]
    for key, bars in out["painted"].items():
        for bar, counts in bars.items():
            meant = bar in themeart.KINDS.get(_art(key), ())
            assert all(counts) if meant else not any(counts), (key, bar, counts)
        assert out["bars"][key] == [b in themeart.KINDS.get(_art(key), ()) for b in themeart.BARS], key
        assert out["bars"][key][1] == out["bars"][key][0], key     # the bookmarks bar dressed as the toolbar
        assert all(out["kept"][key]) or not any(out["bars"][key]), key       # repainted from the kept picture
        assert out["timers"][key] == out["timers_system"], key                 # no timer of its own
    assert out["back"] == [None, None, None, False]


def _art(key):
    from ike import themes
    return themes.BUILTIN[key].get("art")


def test_old_theme_keys_lead_to_their_successors(tmp_path):
    p = tmp_path / "settings.json"
    for old, new in (("night", "carbon"), ("forest", "aurora"), ("paper", "porcelain"),
                     ("ike", "ike"), ("contrast", "contrast")):
        p.write_text(json.dumps({"ui_scheme": "theme:" + old}))
        assert ike_config.Config(p)["ui_scheme"] == "theme:" + new
    p.write_text(json.dumps({"ui_scheme": "user:Night"}))
    assert ike_config.Config(p)["ui_scheme"] == "user:Night"          # a user's own theme keeps its name


def _picture(kind, w=640, h=240):
    """Pictures made from numbers: a bright sky, a night, stripes of colour, snow, a hard mix."""
    img = QImage(w, h, QImage.Format.Format_RGB32)
    for y in range(h):
        for x in range(w):
            t, u = x / w, y / h
            c = {"sky": (120 + int(120 * u), 170 + int(80 * u), 255),
                 "night": (10 + int(30 * t), 12, 40 + int(40 * u)),
                 "stripes": [(230, 60, 60), (40, 200, 90), (250, 220, 40), (30, 90, 220), (240, 240, 240)][x * 5 // w],
                 "snow": (235 + int(20 * t), 240, 250),
                 "mix": (255, 255, 255) if (x // 16 + y // 16) % 2 else (0, 0, 0)}[kind]
            img.setPixelColor(x, y, QColor(*c))
    return img


@pytest.mark.parametrize("kind", ["sky", "night", "stripes", "snow", "mix"])
def test_suggested_colours_keep_the_text_readable(kind):
    part = themeart.band(_picture(kind), 0.5)
    found = themeart.suggest(part)
    assert len(found["swatches"]) == 5 and abs(sum(s for _c, s in found["swatches"]) - 1) < 0.01
    again = themeart.suggest(part)                             # the same picture, the same colours
    assert [c.name() for c, _s in found["swatches"]] == [c.name() for c, _s in again["swatches"]]
    colours = themeart.theme_colours(found, found["veil"], found["alpha"], found["accent"])
    text = QColor(colours["text"])
    for under in (found["worst"], found["average"]):
        assert contrast(text, blend(under, found["veil"], found["alpha"])) >= 4.5, (kind, under.name())
    assert contrast(text, QColor(colours["toolbar"])) >= 4.5
    assert contrast(text, QColor(colours["tabs"])) >= 4.5
    for swatch, _share in found["swatches"]:                  # whichever swatch is clicked as the accent
        accent = themeart.accent_for(swatch, QColor(colours["toolbar"]), found["dark"])
        assert contrast(accent, QColor(colours["toolbar"])) >= themeart.ACCENT_LEAST - 0.05, (kind, swatch.name())


COPY = r"""
from PyQt6.QtGui import QImage, QImageReader
from PyQt6.QtWidgets import QMessageBox

def steps(ike, qapp, out):
    import os
    from ike import themeart, themes
    from ike.dialogs import delete_user_theme, store_user_theme
    from ike.picturetheme import PictureThemeEditor
    yield 600
    home = os.environ["HOME"]
    img = QImage(900, 300, QImage.Format.Format_RGB32)
    img.fill(0x335577)
    img.setText("Description", "a place and a camera")
    img.setText("Location", "somewhere")
    sources = []
    for ext in ("jpg", "png"):
        path = os.path.join(home, "holiday." + ext)
        img.save(path)
        sources.append(path)
    out["source_keys"] = sorted(QImageReader(sources[0]).textKeys())
    names = []
    for path in sources:
        name, problem = themeart.store_picture(path)
        names.append(name)
        out.setdefault("problems", []).append(problem)
        reader = QImageReader(str(themeart.folder() / name))
        out.setdefault("copy_keys", []).append(list(reader.textKeys()))
    out["names"] = names
    # the editor: the picture's colours and the theme it makes, saved with the user's themes
    dlg = PictureThemeEditor(ike, "", ike.windows[0])
    dlg.source = sources[0]
    dlg._take(QImage(sources[0]))
    dlg.name.setText("Holiday")
    out["editor"] = dlg.theme() is not None
    # the veil: on its whole scale, and never under what reading needs
    found = dlg.least
    dlg.least = 30                         # a picture the text needs a veil of 30 % on
    dlg.veil.setValue(10)
    out["veil"] = [dlg.veil.minimum(), dlg.veil.value(), found]
    dlg.least = found
    dlg._save()
    yield 300
    saved = ike.config["ui_themes"].get("Holiday", {})
    out["saved"] = [ike.config["ui_scheme"], saved.get("image", ""), saved.get("image_mode")]
    out["files_saved"] = sorted(os.listdir(themeart.folder()))
    win = ike.windows[0]
    out["painted"] = [w.ike_art is not None for w in (win.nav, win.bookbar, win.htab_row)]
    QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.Yes
    delete_user_theme(None, ike.config, "Holiday")
    out["files_deleted"] = sorted(os.listdir(themeart.folder()))
    out["scheme_after"] = ike.config["ui_scheme"]
"""


def test_the_picture_copy_has_no_metadata_and_goes_with_its_theme(run_ike):
    out = run_ike(COPY, timeout=120)
    assert "Description" in out["source_keys"]                 # the original carries its notes
    assert out["problems"] == ["", ""]
    assert out["copy_keys"] == [[], []]                        # I.K.E.'s copies carry none
    assert out["names"][0] == out["names"][1]                  # the same pixels: one copy
    assert out["editor"] is True
    assert out["veil"][:2] == [0, 30] and 0 <= out["veil"][2] <= 100
    assert out["saved"][0] == "user:Holiday" and out["saved"][1] in out["files_saved"] and out["saved"][2] == "span"
    assert out["files_saved"] == [out["saved"][1]]             # copies no theme uses are gone
    assert out["painted"] == [True, True, True]
    assert out["files_deleted"] == [] and out["scheme_after"] == "system"


class _Field:
    """What polish.field_outline asks of the address field."""

    def __init__(self, w, h, dpr):
        self.w, self.h, self.dpr = w, h, dpr

    def width(self):
        return self.w

    def height(self):
        return self.h

    def devicePixelRatioF(self):
        return self.dpr


@pytest.mark.parametrize("dpr", [1.0, 1.5, 2.0])
def test_the_address_field_outline_stays_inside_and_sharp(dpr):
    for w, h in ((120, 30), (517, 30), (900, 34), (1601, 44), (600, 26)):
        field = _Field(w, h, dpr)
        for pen in (0.0, 1.0, 1.6, 4.0):
            path, width = polish.field_outline(field, pen)
            box = path.boundingRect().adjusted(-width / 2, -width / 2, width / 2, width / 2)
            assert QRectF(0, 0, w, h).contains(box), (w, h, dpr, pen)
            if pen:
                # the straight edges' outer sides on whole device pixels: a sharp line
                for v in (box.left(), box.top(), box.right(), box.bottom()):
                    assert abs(v * dpr - round(v * dpr)) < 1e-6, (w, h, dpr, pen, v)
        # the octagon (urlbar.place_end, shieldpanel.ShieldButton.icon_rect) sits in the field's cut end
        # with one room on every side (the owner): its top, slanted and upright sides each 2.5 to 5.5 px
        # from the field's own, the three within half a pixel of one another
        shape = polish.field_outline(field)[0]
        near = QPainterPath()
        near.addPolygon(_octagon_ring(w, h, 2.5))
        assert shape.contains(near), (w, h, dpr)
        gaps = _octagon_room(shape, w, h)
        assert max(gaps) <= 5.5 and max(gaps) - min(gaps) <= 0.5, (w, h, dpr, gaps)


def _octagon_room(shape, w, h):
    """How far the octagon's top, top right and right sides are from the field's edge, in px."""
    room = []
    for a, b in ((0, 1), (1, 2), (2, 3)):
        gap = 0.0
        while gap < 10:
            ring = _octagon_ring(w, h, gap + 0.05)
            if not shape.contains((ring[a] + ring[b]) / 2):
                break
            gap += 0.05
        room.append(gap)
    return room


def _octagon_ring(w, h, gap):
    """The address bar's octagon grown by gap px all round, in a field w x h (its corners from the top left one's
    right end, clockwise)."""
    from ike.shieldpanel import TOOLBAR_SHIELD_GROW, octagon
    from ike.urlbar import UrlBar
    side = h - 2 * UrlBar.END_VERTICAL_MARGIN
    rect = QRectF(w - UrlBar.END_MARGIN - side, (h - side) // 2, side, side)
    polygon, size, stroke = octagon(rect, TOOLBAR_SHIELD_GROW)
    centre, edge = rect.center(), (size - stroke) / 2
    grow = (edge + stroke / 2 + gap) / edge
    return QPolygonF([centre + (v - centre) * grow for v in polygon])


def test_the_address_field_is_painted_in_every_theme(run_ike):
    out = run_ike(r"""
def steps(ike, qapp, out):
    from ike import themes
    win = ike.windows[0]
    win.show()
    yield 900
    out["looks"] = {}
    for key in ["system"] + ["theme:" + k for k in themes.BUILTIN]:
        ike.config["ui_scheme"] = key
        themes.apply(ike.config)
        yield 300
        img = win.urlbar.grab().toImage()
        corner = img.pixelColor(1, 1).name()
        inside = img.pixelColor(img.width() // 2, img.height() // 2).name()
        out["looks"][key] = [win.urlbar.hasFrame(), corner != inside]
""", timeout=120)
    for key, (frame, cut) in out["looks"].items():
        assert frame is False and cut is True, key                # the corner is cut off: not the field's colour
