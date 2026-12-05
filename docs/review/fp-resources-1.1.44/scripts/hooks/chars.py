"""Every character of Unicode as a page draws it: one picture for each character, in each
generic family (FONTS), drawn on a canvas in I.K.E.'s own script world (no canvas noise there;
the document's font masks and the system's fonts are the page's). The result: for each run of
128 code points a digest of its pictures, how many characters come out as the missing-glyph
box or empty, and the seconds taken; OUT.hashes holds every character's picture hash, to find
which ones differ between two runs."""
import hashlib
import os
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

DRAW = r"""(function (font, cps) {
  var COLS = 32, W = 64, H = 56, rows = Math.ceil(cps.length / COLS);
  var cv = document.createElement('canvas'); cv.width = COLS * W; cv.height = rows * H;
  var x = cv.getContext('2d', {willReadFrequently: true});
  x.font = '30px ' + font; x.textBaseline = 'middle'; x.textAlign = 'center';
  for (var i = 0; i < cps.length; i++)
    x.fillText(String.fromCodePoint(cps[i]), (i %% COLS) * W + W / 2, Math.floor(i / COLS) * H + H / 2, W);
  var d = x.getImageData(0, 0, cv.width, cv.height).data, out = [];
  for (var k = 0; k < cps.length; k++) {
    var h = 2166136261, x0 = (k %% COLS) * W, y0 = Math.floor(k / COLS) * H;
    for (var yy = 0; yy < H; yy++) {
      var p = ((y0 + yy) * cv.width + x0) * 4 + 3;
      for (var xx = 0; xx < W; xx++, p += 4) { h ^= d[p]; h = Math.imul(h, 16777619); }
    }
    out.push((h >>> 0).toString(16));
  }
  return out.join(' ');
})(%s, %s)"""
SKIP = ("Cn", "Cs", "Co", "Cc")
TOFU, BLANK = 0x0378, 0x0020           # a code point no font has, and the space


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    yield from c.wait_fonts(ike)
    yield from c.load(view, c.SITE + "light.html")
    cps = [cp for cp in range(0x20, 0x110000) if unicodedata.category(chr(cp)) not in SKIP]
    out["characters"] = len(cps)
    out["unicode"] = unicodedata.unidata_version
    side = open(os.environ["IKE_TEST_OUT"] + ".hashes", "w")
    for font in os.environ.get("FONTS", "sans-serif serif monospace system-ui").split():
        began, hashes = time.time(), []
        marks = (yield from c.js(view, DRAW % (repr(font), [TOFU, BLANK]), 1)).split()
        for at in range(0, len(cps), 4096):
            part = cps[at:at + 4096]
            got = (yield from c.js(view, DRAW % (repr(font), part), 1)).split()
            assert len(got) == len(part)
            hashes += got
        ranges, tofu, blank = {}, [], 0
        for cp, h in zip(cps, hashes):
            ranges.setdefault(cp // 128 * 128, hashlib.sha1()).update(h.encode() + b" ")
            side.write("%s\t%04X\t%s\n" % (font, cp, h))
            if h == marks[0]:
                tofu.append(cp)
            blank += h == marks[1]
        out[font] = {"seconds": round(time.time() - began, 1), "tofu": len(tofu), "blank": blank,
                     "tofu_ranges": sorted({"%04X" % (cp // 128 * 128) for cp in tofu}),
                     "ranges": {"%04X" % k: v.hexdigest()[:12] for k, v in ranges.items()}}
    side.close()
