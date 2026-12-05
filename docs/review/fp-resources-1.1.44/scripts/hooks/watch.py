"""Is the parser watch of a reused frame's guard off once the frame is built? Marks put in
guard()'s built() and arm(), in memory only; the page and its frame of the site answer."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

BUILT = "    function built(ev) {\n      if (!ev || ev.isTrusted !== true) return;\n      check(null, false);\n"
BUILT_MARK = ("      try { w.__built = w.__built || [];"
              " w.__built.push([ev.type || 'now', watching, building(), !!watchOnly]); } catch (e) {}\n")
ARM = "    function arm() {\n      if (watching) return;\n"
ARM_MARK = "      try { w.__armed = (w.__armed || 0) + 1; } catch (e) {}\n"
SEEN = "JSON.stringify({top: [window.__armed, window.__built], frame: [window[0].__armed, window[0].__built]})"


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    src = ike.shields._fp_src
    for at, mark in ((BUILT, BUILT_MARK), (ARM, ARM_MARK)):
        assert src.count(at) == 1, at
        src = src.replace(at, at + mark)
    ike.shields._fp_src = src
    ike.shields.apply_settings()
    yield 1000
    yield from c.load(view, c.SITE + "nest-outer.html", 2000)
    out["r"] = json.loads((yield from c.js(view, SEEN)))
