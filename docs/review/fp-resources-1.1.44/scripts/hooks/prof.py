"""Where fingerprint.js spends its time in a document, part by part (a copy with time marks,
in memory only): the page and each of its frames, for PAGES, REPS loads each."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

PROBE = """(function () {
  var r = [];
  function get(w) { try { r.push({fp: w.__ikeFP || null, t0: w.__ikeT0, t1: w.__ikeT1}); } catch (e) { r.push('x'); } }
  get(window);
  for (var i = 0; i < frames.length; i++) get(frames[i]);
  return JSON.stringify(r);
})()"""


def steps(ike, qapp, out):
    from ike import fontcheck
    view = ike.windows[0].current_view()
    yield 4000
    yield from c.wait_fonts(ike)
    out["masks"] = None if fontcheck.findable() is None else len(fontcheck.findable())
    out["src_bytes"] = len(ike.shields._fp_src)
    ike.shields._fp_src = c.instrument(ike.shields._fp_src)
    ike.shields.apply_settings()
    yield 1000
    out["res"] = {}
    for page in os.environ.get("PAGES", "light.html iframes.html").split():
        runs = out["res"][page] = []
        for k in range(int(os.environ.get("REPS", "6"))):
            ms = yield from c.load(view, "%s%s?r=%d" % (c.SITE, page, k))
            runs.append({"load_ms": ms, "docs": json.loads((yield from c.js(view, PROBE)))})
