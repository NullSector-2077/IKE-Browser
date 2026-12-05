"""What a page, a style sheet's local() and workers can find of the installed fonts at this
level. NAMES: a file with the system's family names (fc-list : family, outside I.K.E.);
local.html: one @font-face with local() for each full and PostScript name of the system."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

LOCAL = r"""(async function () {
  var ok = [];
  for (var i = 0; i < window.NAMES.length; i++) {
    try {
      var f = await document.fonts.load('12px "t' + i + '"');
      if (f && f.length && f[0].status === 'loaded') ok.push(window.NAMES[i]);
    } catch (e) {}
  }
  window.__local = ok;
})(); 1"""
WORKER = r"""(function (kind, names) {
  window.__wk = null;
  function got(e) { window.__wk = e.data; }
  function failed() { window.__wk = 'error'; }
  try {
    if (kind === 'shared') {
      var s = new SharedWorker('fworker.js'); s.port.onmessage = got; s.onerror = failed;
      s.port.start(); s.port.postMessage(names);
    } else {
      var w = new Worker('fworker.js'); w.onmessage = got; w.onerror = failed; w.postMessage(names);
    }
  } catch (e) { window.__wk = 'refused: ' + e; }
})(%s, %s)"""


def answer(view, name, patience):
    """window[name] of the page, once it is set (None after patience ms)."""
    for _ in range(patience // 250):
        yield 250
        got = yield from c.js(view, "window.%s || null" % name)
        if got is not None:
            return got
    return None


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFontDatabase

    from ike import fontallow, fontcheck
    view = ike.windows[0].current_view()
    yield 3000
    yield from c.wait_fonts(ike)
    is_hidden = getattr(fontallow, "hidden", lambda family: False)      # the base has no hidden names
    hidden = [f for f in map(str, QFontDatabase.families()) if is_hidden(f)]
    out["masks"] = len(fontcheck.findable() or [])
    out["hidden"] = len(hidden)
    system = [line.strip() for line in open(os.environ["NAMES"]) if line.strip()]
    lists = {"list714": fontcheck.masked_names(), "system": system, "hidden_with_key": hidden,
             "hidden_wrong_key": [h[:-4] + "0000" for h in hidden][:40] + [h.rsplit(" ", 1)[0] for h in hidden]}
    yield from c.load(view, c.SITE + "light.html")
    for name, names in lists.items():
        out["page_" + name] = yield from c.js(view, fontcheck.DETECT % json.dumps(names))
    for kind in ("dedicated", "shared"):
        yield from c.js(view, WORKER % (json.dumps(kind), json.dumps(lists["list714"] + system)))
        out["worker_" + kind] = yield from answer(view, "__wk", 20000)
    yield from c.load(view, c.SITE + "local.html", 3000)
    yield from c.js(view, LOCAL)
    out["local"] = yield from answer(view, "__local", 60000)
