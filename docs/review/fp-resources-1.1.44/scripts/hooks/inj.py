"""Does the engine give I.K.E.'s script to a srcdoc frame, to a frame of the site, and to the
empty frames written in them? (A counter put in front of the script, in memory only.)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

RAN = """(function () {
  var f = document.querySelector('iframe').contentWindow;
  function get(w) { try { return [w.__ran || 0, w.__ranAt || '', w.location.href]; } catch (e) { return '' + e; } }
  return JSON.stringify({top: get(window), frame: get(f), nested: get(f[0])});
})()"""


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    ike.shields._fp_src = ("window.__ran = (window.__ran || 0) + 1; window.__ranAt = location.href;"
                           + ike.shields._fp_src)
    ike.shields.apply_settings()
    yield 1000
    for page in ("nest-srcdoc.html", "nest-outer.html"):
        yield from c.load(view, c.SITE + page, 1500)
        out[page] = json.loads((yield from c.js(view, RAN)))
