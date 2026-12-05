"""What a page gets for the names that are not a font's own: the system's alias names (Sans,
Serif, Monospace...), the families every system answers to, and common names of other systems.
The size of a text of many scripts for each, regular, bold and italic, before each generic
family: to compare before against after (the sizes must be the same), and to see which names
answer at all (those whose size is not the one of a name no system has)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

NAMES = ["Sans", "Serif", "Sans Serif", "Monospace", "Mono", "sans-serif", "system-ui", "Arial", "Helvetica", "Times",
         "Times New Roman", "Courier", "Courier New", "Verdana", "Georgia", "Tahoma", "Comic Sans MS", "Impact",
         "Segoe UI", "Roboto", "Ubuntu", "Nimbus Sans", "Albany", "MS PGothic", "MS Gothic", "SimSun", "SimHei",
         "PMingLiU", "Symbol", "Cambria", "Calibri", "No Such Font"]
ASK = r"""(function (names, text) {
  var box = document.createElement('div'), out = {};
  document.body.appendChild(box);
  ['font-weight:400', 'font-weight:700', 'font-style:italic'].forEach(function (style) {
    names.forEach(function (n) {
      ['serif', 'sans-serif', 'monospace'].forEach(function (g) {
        var e = document.createElement('span');
        e.style.cssText = 'font-size:40px;position:absolute;white-space:nowrap;' + style + ';font-family:"' + n + '",' + g;
        e.textContent = text; box.appendChild(e);
        out[style + '|' + n + '|' + g] = e.offsetWidth + 'x' + e.offsetHeight; box.removeChild(e);
      });
    });
  });
  box.remove();
  return JSON.stringify(out);
})(%s, %s)"""
TEXT = "mmmmmmmmmmlli1WQ@#%&ABCxyz" + "".join(chr(cp) for cp in range(0x370, 0xD800, 0x40))


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    yield from c.wait_fonts(ike)
    yield from c.load(view, c.SITE + "light.html")
    out["sizes"] = json.loads((yield from c.js(view, ASK % (json.dumps(NAMES), json.dumps(TEXT)), 0)))
