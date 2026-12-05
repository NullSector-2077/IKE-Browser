"""Can a page find an installed family by asking for it in bold or italic?
The engine, for a bold or italic text whose character no listed font has, first asks the
system for the first family of the list in its regular style (Blink's
FallbackOnStandardFontStyle), past any font face a page or I.K.E. declared with that name.
Here, as a page would (its own script world, the size of a span in the document): every
masked name, and every hidden or refused family by its plain name, is asked for with a text of
many scripts, regular, bold and italic, and compared with a name no system has."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

ASK = r"""(function (names, text) {
  var box = document.createElement('div'); document.body.appendChild(box);
  function size(family, style) {
    var e = document.createElement('span');
    e.style.cssText = 'font-size:40px;position:absolute;white-space:nowrap;' + style + ';font-family:"' + family + '",serif';
    e.textContent = text; box.appendChild(e);
    var r = e.offsetWidth + 'x' + e.offsetHeight; box.removeChild(e); return r;
  }
  var found = {};
  ['font-weight:400', 'font-weight:700', 'font-style:italic'].forEach(function (style) {
    var none = size('No Such Font 7f3a', style);
    found[style] = names.filter(function (name) { return size(name, style) !== none; });
  });
  box.remove();
  return JSON.stringify(found);
})(%s, %s)"""
# one character of every 32 from Greek to the end of the first plane, and of every 128 after it
TEXT = "".join(chr(cp) for cp in list(range(0x370, 0xD800, 0x20)) + list(range(0xF900, 0xFFF0, 0x20))
               + list(range(0x10000, 0x1F000, 0x80)))


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFontDatabase

    from ike import fontallow, fontcheck
    no = lambda family: False                               # the base has no hidden or refused names
    hides, refuses = getattr(fontallow, "hidden", no), getattr(fontallow, "refused", no)
    is_hidden = lambda family: hides(family) or refuses(family)
    plain = getattr(fontallow, "plain", lambda family: family)
    view = ike.windows[0].current_view()
    yield 3000
    yield from c.wait_fonts(ike)
    yield from c.load(view, c.SITE + "light.html")
    masked = list(fontcheck.findable() or [])
    hidden = [plain(f) for f in map(str, QFontDatabase.families()) if is_hidden(f)]
    out["masked"], out["hidden"] = len(masked), len(hidden)
    found = json.loads((yield from c.js(view, ASK % (json.dumps(masked + hidden), json.dumps(TEXT)), 0)))
    out["found"] = found
    out["hidden_found"] = {style: sorted(set(names) & set(hidden)) for style, names in found.items()}
