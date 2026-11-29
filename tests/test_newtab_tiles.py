"""The new tab page's site tiles (1.1.34, the owner: perfect icons that do not keep changing, no strange
black parts): each tile shows the site's own large icon, named by its home page (never one meant for a
dark theme), kept apart from the tabs' icons (a visit does not change it), put in the page itself; every
icon whole and its own, never recoloured; a plain white ground cleared only when the drawing stays
readable on the page's glass, a dark drawing on nothing on a light plate, a small icon at its own size, a site with
none its letter on a colour of its own."""

import sys

from conftest import APP
from test_security import JS

sys.path.insert(0, str(APP))


def test_the_home_page_names_its_large_icons():
    from PyQt6.QtCore import QUrl

    from ike.favicons import tile_links
    html = """<link rel="shortcut icon" href="/f.ico"><link rel="icon" href="https://x.example/i96.png" sizes="96x96">
      <link rel='apple-touch-icon precomposed' href=/a.png><link rel="icon shortcut" href="/r64.png" sizes="64x64">
      <link rel="icon" href="/s.svg" sizes="any"><link rel="mask-icon" href="/m.png" sizes="200x200">
      <link rel="icon" sizes="16x16 32x32" href="/small.png">
      <link rel="apple-touch-icon" href="/dark.png" sizes="512x512" media="(prefers-color-scheme: dark)">
      <link rel="icon" href="data:image/png;base64,AAAA" sizes="192x192"><link rel="icon" href="javascript:x" sizes="128x128">"""
    got = tile_links(html, QUrl("https://www.site.example/page"))
    assert got == ["https://www.site.example/a.png", "https://x.example/i96.png",
                   "https://www.site.example/r64.png"], got


STEPS = JS + r'''
def png(w, h, fill, alpha=False, draw=None):
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QColor, QImage, QPainter
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0) if alpha else QColor(fill))
    if draw:
        p = QPainter(img)
        p.fillRect(w // 4, h // 4, w // 2, h // 2, QColor(draw))
        p.end()
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())

def steps(ike, qapp, out):
    from PyQt6.QtGui import QIcon, QPixmap
    fav = ike.favicons
    sites = {"app.example": png(180, 180, "#d03030"), "light.example": png(160, 160, None, True, "#f0f0f0"),
             "dark.example": png(160, 160, None, True, "#0b2a6a"), "tiny.example": png(16, 16, "#2060c0"),
             "white.example": png(160, 160, "#ffffff", False, "#111111"), "blue.example": png(160, 160, "#ffffff", False, "#3daee9"),
             "black.example": png(160, 160, None, True, "#151515")}
    for host, data in sites.items():
        fav._tile_tried.add(host)
        out.setdefault("kept", {})[host] = fav._store_tile(host, data, host != "tiny.example")
    fav._tile_tried.add("none.example")
    out["kinds"] = {h: (fav.tile(h) or (None, None))[1] for h in list(sites) + ["none.example"]}
    out["small_is_small"] = len(fav.tile("tiny.example")[0]) < len(fav.tile("app.example")[0])
    from PyQt6.QtGui import QImage
    def middle_and_corner(host):
        img = QImage.fromData(fav.tile(host)[0])
        c, m = img.pixelColor(4, 4), img.pixelColor(img.width() // 2, img.height() // 2)
        return [c.alpha(), m.lightness() > 200]
    out["white_ground"] = middle_and_corner("white.example")   # a dark drawing keeps its own white square
    out["blue_ground"] = middle_and_corner("blue.example")     # a light drawing loses its plain white ground
    out["black_drawing"] = middle_and_corner("black.example")  # never recoloured: still black
    out["too_small_hd"] = fav._store_tile("x.example", png(32, 32, "#000"), True)
    out["not_png"] = fav._store_tile("y.example", b"GIF89a" + b"0" * 40, True)
    before = fav.tile("app.example")[0]
    pm = QPixmap(32, 32)
    pm.fill()
    fav.store("https://app.example/", QIcon(pm))        # a visit: the tabs' icon changes, the tile does not
    out["steady"] = fav.tile("app.example")[0] == before
    for host in list(sites) + ["none.example"]:  # in this order on the page
        ike.storage.add_bookmark("https://%s/" % host, host.split(".")[0])
    view = ike.windows[0].current_view()
    yield from load(view, "ike:newtab")
    yield 600
    out["page"] = yield from js(view, """(function () {
      return [].map.call(document.querySelectorAll('.tile .ico'), function (i) {
        var img = i.querySelector('img');
        return [i.className, img ? img.getAttribute('src').slice(0, 22) : i.textContent, i.getAttribute('style') || '',
                img ? getComputedStyle(img).objectFit : ''];
      });
    })()""")
'''


def test_tiles_show_steady_whole_icons(run_ike):
    out = run_ike(STEPS, settings={"newtab_tiles": "bookmarks", "welcome_done": True}, timeout=120)
    assert all(out["kept"].values()) and len(out["kept"]) == 7, out
    assert out["kinds"] == {"app.example": 1, "light.example": 0, "dark.example": 2, "tiny.example": 3,
                            "white.example": 1, "blue.example": 0, "black.example": 2, "none.example": None}, out["kinds"]
    assert out["white_ground"] == [255, False] and out["blue_ground"] == [0, False], out
    assert out["black_drawing"] == [0, False], out
    assert out["small_is_small"] is True
    assert out["too_small_hd"] is False and out["not_png"] is False
    assert out["steady"] is True
    page = {p[0]: p for p in out["page"]}
    assert [p[0] for p in out["page"][:8]] == ["ico sq", "ico sq tr", "ico sq tr dk", "ico sq tr sm", "ico sq",
                                                "ico sq tr", "ico sq tr dk", "ico sq lt"], out["page"]
    for cls in ("ico sq", "ico sq tr", "ico sq tr dk", "ico sq tr sm"):
        assert page[cls][1].startswith("data:image/png;base64"), page[cls]       # in the page itself
        assert page[cls][3] == "contain", page[cls]                               # whole, never cut
    assert page["ico sq lt"][1] == "N" and page["ico sq lt"][2].startswith("--c:#"), page["ico sq lt"]
