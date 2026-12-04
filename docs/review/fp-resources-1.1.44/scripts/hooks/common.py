"""Shared by the hooks of this study (each hook puts this folder on sys.path and imports it)."""
import json
import time

import psutil
from PyQt6.QtCore import QUrl

SITE = "http://127.0.0.1:8000/"
SECTIONS = (("  // ---- seed: random per browser session", "seed"), ("  // ---- values shared by every realm", "shared"),
            ("  // ---- plugins -----", "plugins"), ("  // ---- making replaced functions look native", "native"),
            ("  // ---- inline workers -----", "workers"), ("  // ---- fonts: the same answer", "fonts"),
            ("  // ---- one realm -----", "realm"),
            ("    // ---- canvas: invisible", "i.canvas"), ("    // ---- WebGL:", "i.webgl"),
            ("    // ---- audio ----", "i.audio"), ("    // ---- hardware / device", "i.hw"),
            ("    // ---- speech voices", "i.voices"), ("    // ---- inline workers get", "i.workers"))
CALLS = (("      maskFonts(w);\n", "      __cp('i.mask0');maskFonts(w);__cp('i.mask1');\n"),
         ("    guard(w);\n  }\n", "    __cp('i.guard0');guard(w);__cp('i.guard1');\n  }\n"),
         ("\n  install(window);\n", "\n  __cp('install0');install(window);__cp('install1');\n"))


def instrument(src):
    """fingerprint.js with time marks (never shipped): window.__ikeFP = [[name, ms]...], and the
    whole script between window.__ikeT0 and window.__ikeT1."""
    start = "(function () {\n  'use strict';\n"
    marks = ("  var __P=performance,__N=__P.now,__T=[['start',__N.call(__P)]];"
             "function __cp(k){__T.push([k,__N.call(__P)]);}\n  try{window.__ikeFP=__T;}catch(e){}\n")
    assert start in src
    src = src.replace(start, start + marks, 1)
    for mark, name in SECTIONS:
        assert src.count(mark) == 1, mark
        src = src.replace(mark, "%s__cp('%s');\n%s" % (mark[:len(mark) - len(mark.lstrip())], name, mark), 1)
    for old, new in CALLS:
        assert src.count(old) == 1, old
        src = src.replace(old, new, 1)
    return "window.__ikeT0=performance.now();" + src + "\nwindow.__ikeT1=performance.now();"


def wait_fonts(ike):
    """The masked names known (fontcheck), as after the first minute of a real session."""
    import gc

    from ike import fontcheck
    if ike.config["shield_level"] not in ("strict", "maximum"):
        return
    checkers = [o for o in gc.get_objects() if isinstance(o, fontcheck.Checker)]
    if fontcheck.findable() is None and checkers:
        checkers[-1]._run()
    waited = 0
    while fontcheck.findable() is None and waited < 40000:
        yield 250
        waited += 250
    yield 1500


def load(view, url, settle=1500):
    """Load url in view; the time to loadFinished in ms."""
    done = {}

    def finished(_ok):
        done.setdefault("at", time.time())
    view.page().loadFinished.connect(finished)
    began = time.time()
    view.setUrl(QUrl(url))
    while "at" not in done:
        yield 10
    view.page().loadFinished.disconnect(finished)
    yield settle
    return round((done["at"] - began) * 1000)


def js(view, code, world=0):
    """The answer of code run in the page (world 0) or in I.K.E.'s own world (1)."""
    box = {}
    view.page().runJavaScript(code, world, lambda r: box.setdefault("r", r))
    while "r" not in box:
        yield 10
    return box["r"]


def _pss(pid):
    for line in open("/proc/%d/smaps_rollup" % pid):
        if line.startswith("Pss:"):
            return int(line.split()[1]) / 1024
    return 0


def procs():
    """PSS in MB of this browser's processes: "main", and the others by their type."""
    me = psutil.Process()
    out = {"main": round(_pss(me.pid), 1)}
    for child in me.children(recursive=True):
        try:
            kinds = [p[7:] for p in child.cmdline() if p.startswith("--type=")]
            kind = kinds[0] if kinds else "other"
            out[kind] = round(out.get(kind, 0) + _pss(child.pid), 1)
        except (OSError, psutil.Error):
            pass
    return out


def cpu():
    """Processor seconds used so far by every process of this browser, and by its renderers."""
    me = psutil.Process()
    total, renderers = sum(me.cpu_times()[:2]), 0
    for child in me.children(recursive=True):
        try:
            used = sum(child.cpu_times()[:2])
            total += used
            if "--type=renderer" in child.cmdline():
                renderers += used
        except (OSError, psutil.Error):
            pass
    return {"all": round(total, 2), "renderers": round(renderers, 2)}



def rounds(view, url):
    """The median round (ms) of a page that times its own rounds and puts them in its title."""
    yield from load(view, url, 500)
    title = ""
    while not title.startswith("R"):
        yield 200
        title = yield from js(view, "document.title")
    times = sorted(json.loads(title[1:]))
    return times[len(times) // 2]
