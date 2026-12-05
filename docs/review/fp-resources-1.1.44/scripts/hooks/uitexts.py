"""Every text of I.K.E.'s interface in every language it ships (ike/resources/lang, and the
English source texts), as it is drawn: by Qt in the interface's font and its bold (the family
and glyphs of each text; a hidden family counts under its plain name), and by the web engine,
which draws I.K.E.'s own pages (each text on a canvas in I.K.E.'s own script world, with the
language set, in system-ui and sans-serif). For each language: a digest of all its texts, and
the texts with a character no font has."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c
from qtchars import drawn

PAGE = r"""(function (texts, lang) {
  var cv = document.createElement('canvas'); cv.width = 1400; cv.height = 40;
  var x = cv.getContext('2d', {willReadFrequently: true}), all = 2166136261, boxes = [];
  x.textBaseline = 'middle';
  try { if ('lang' in x) x.lang = lang; } catch (e) {}
  function pic(text, font) {
    x.clearRect(0, 0, 1400, 40); x.font = font; x.fillText(text, 4, 20);
    var d = x.getImageData(0, 0, 1400, 40).data, h = 2166136261;
    for (var p = 3; p < d.length; p += 4) { h ^= d[p]; h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  var tofu = {};
  ['15px system-ui', '15px sans-serif'].forEach(function (font) { tofu[font] = pic(String.fromCodePoint(0x378), font); });
  var seen = {};
  texts.forEach(function (text) {
    ['15px system-ui', '15px sans-serif'].forEach(function (font) {
      all = Math.imul(all ^ pic(text, font), 16777619);
      all = Math.imul(all ^ Math.round(x.measureText(text).width * 100), 16777619);
    });
    for (var ch of text) {
      if (seen[ch] || ch.codePointAt(0) < 0x80) continue;
      seen[ch] = 1;
      if (pic(ch, '15px system-ui') === tofu['15px system-ui']) boxes.push(ch.codePointAt(0).toString(16));
    }
  });
  return JSON.stringify({digest: (all >>> 0).toString(16), boxes: boxes, characters: Object.keys(seen).length});
})(%s, %s)"""


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFont

    from ike import fontallow, i18n
    plain = getattr(fontallow, "plain", lambda family: family)          # the base has no hidden names
    yield 3000
    yield from c.wait_fonts(ike)
    win = ike.windows[0]
    view = win.current_view()
    yield from c.load(view, c.SITE + "light.html")
    bold = QFont(win.font())
    bold.setBold(True)
    packs = {f.stem: json.loads(f.read_text("utf-8")) for f in sorted(i18n.shipped_dir().glob("*.json"))}
    packs["en"] = {"name": "English", "strings": {text: text for text in packs["it"]["strings"]}}
    out["languages"] = {}
    for code, pack in sorted(packs.items()):
        texts = sorted(set(pack["strings"].values()))
        digest, missing = hashlib.sha1(), set()
        for text in texts:
            for font in (win.font(), bold):
                got = drawn(text, font, plain)
                digest.update(got.encode() + b"\n")
                if got.endswith(":0") or ":0;" in got or ",0," in got or ":0," in got:
                    missing.add(text)
        page = json.loads((yield from c.js(view, PAGE % (json.dumps(texts), json.dumps(code)), 1)))
        out["languages"][code] = {"name": pack["name"], "texts": len(texts), "interface": digest.hexdigest()[:16],
                                  "interface_missing": len(missing), "interface_missing_sample": sorted(missing)[:3],
                                  "page": page["digest"], "page_boxes": page["boxes"], "characters": page["characters"]}
