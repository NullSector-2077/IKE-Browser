"""How the interface (Qt) and pages draw each script: the fonts, glyphs and widths of five
letters of each, in the interface's own fonts and in families asked for by name."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

RANGES = {"latin": 0x41, "greek": 0x391, "cyrillic": 0x410, "armenian": 0x531, "hebrew": 0x5d0, "arabic": 0x627,
  "syriac": 0x710, "thaana": 0x780, "nko": 0x7ca, "samaritan": 0x800, "devanagari": 0x915, "bengali": 0x995,
  "gurmukhi": 0xa15, "gujarati": 0xa95, "oriya": 0xb15, "tamil": 0xb95, "telugu": 0xc15, "kannada": 0xc95,
  "malayalam": 0xd15, "sinhala": 0xd9a, "thai": 0xe01, "lao": 0xe81, "tibetan": 0xf40, "myanmar": 0x1000,
  "georgian": 0x10d0, "hangul": 0xac00, "ethiopic": 0x1200, "cherokee": 0x13a0, "canadian": 0x1401, "ogham": 0x1681,
  "runic": 0x16a0, "tagalog": 0x1700, "khmer": 0x1780, "mongolian": 0x1820, "limbu": 0x1900, "taile": 0x1950,
  "buginese": 0x1a00, "balinese": 0x1b05, "sundanese": 0x1b83, "batak": 0x1bc0, "lepcha": 0x1c00, "olchiki": 0x1c5a,
  "glagolitic": 0x2c00, "coptic": 0x2c80, "tifinagh": 0x2d30, "hiragana": 0x3042, "katakana": 0x30a2, "bopomofo": 0x3105,
  "han": 0x4e2d, "yi": 0xa000, "lisu": 0xa4d0, "vai": 0xa500, "bamum": 0xa6a0, "sylheti": 0xa800, "phagspa": 0xa840,
  "saurashtra": 0xa882, "kayahli": 0xa90a, "rejang": 0xa930, "javanese": 0xa984, "cham": 0xaa00, "taiviet": 0xaa80,
  "meetei": 0xabc0, "gothic": 0x10330, "deseret": 0x10400, "osmanya": 0x10480, "cuneiform": 0x12000,
  "hieroglyph": 0x13000, "brahmi": 0x11005, "adlam": 0x1e900, "math": 0x1d400, "music": 0x1d100, "symbols": 0x2600,
  "symbols2": 0x1f700, "emoji": 0x1f600, "arrows": 0x2190, "braille": 0x2801, "nushu": 0x1b170, "tangut": 0x17000}
SAMPLES = {k: "".join(chr(first + i) for i in range(5)) for k, first in RANGES.items()}
BY_NAME = ("Noto Sans Thai", "Noto Serif Devanagari", "Noto Sans Hebrew", "Noto Naskh Arabic", "Noto Sans Tamil")
PAGE = r"""(function(samples){
  var out = {}, box = document.createElement('div'); document.body.appendChild(box);
  ['sans-serif','serif','monospace','system-ui','"Noto Sans Thai", "Noto Sans", sans-serif'].forEach(function(fam){
    [['', ''], ['ja', 'j'], ['zh-CN', 'z'], ['ko', 'k']].forEach(function(l){
      for (var k in samples) {
        if (l[0] && ['han','hiragana','katakana','hangul','bopomofo'].indexOf(k) < 0) continue;
        var e = document.createElement('span'); e.style.cssText = 'font:32px ' + fam + ';white-space:nowrap;position:absolute';
        if (l[0]) e.lang = l[0];
        e.textContent = samples[k]; box.appendChild(e);
        var r = e.getBoundingClientRect(); out[fam + '|' + l[1] + '|' + k] = [r.width, r.height]; box.removeChild(e);
      }
    });
  });
  return JSON.stringify(out);
})(%s)"""


def drawn(text, font, key):
    """How Qt lays text out in font: families (without the key of a hidden name), glyphs, width."""
    from PyQt6.QtGui import QTextLayout
    layout = QTextLayout(text, font)
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    runs = layout.glyphRuns()
    families = sorted({r.rawFont().familyName() for r in runs})
    if key:
        families = [f[:-len(key) - 1] if f.endswith(" " + key) else f for f in families]
    return {"notdef": sum(1 for r in runs for g in r.glyphIndexes() if g == 0), "families": families,
            "glyphs": [list(r.glyphIndexes()) for r in runs], "width": round(line.naturalTextWidth(), 3)}


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFont

    from ike import fontallow
    key = getattr(fontallow, "_key", "")                 # the base has no hidden names
    yield 3000
    win = ike.windows[0]
    bold = QFont(win.font())
    bold.setBold(True)
    fonts = {"ui": win.font(), "ui-bold": bold, "noto": QFont("Noto Sans", 10), "dejavu": QFont("DejaVu Sans", 10),
             "cantarell": QFont("Cantarell", 11), "serif": QFont("Noto Serif", 10), "mono": QFont("monospace", 10)}
    fonts.update((family, QFont(family, 10)) for family in BY_NAME)
    out["qt"] = {"%s|%s" % (name, script): drawn(text, font, key)
                 for name, font in fonts.items() for script, text in SAMPLES.items()}
    out["ui_font"] = [win.font().family(), win.font().pointSizeF()]
    view = win.current_view()
    yield from c.wait_fonts(ike)
    yield from c.load(view, c.SITE + "light.html")
    out["page"] = json.loads((yield from c.js(view, PAGE % json.dumps(SAMPLES), 1)))
