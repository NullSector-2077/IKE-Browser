"""Make an experimental copy of the installed I.K.E. with a modified darkengine.js.
usage: mkapp.py NAME [--de FILE] [--prof] [--patch NAME ...]"""
import argparse, shutil, os, re, sys
ap = argparse.ArgumentParser()
ap.add_argument("name"); ap.add_argument("--de", default=""); ap.add_argument("--prof", action="store_true")
ap.add_argument("--patch", nargs="*", default=[])
a = ap.parse_args()
dst = "/opt/audit/apps/" + a.name
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree("/usr/lib/ike-browser", dst, symlinks=True)
de = dst + "/ike/darkengine.js"
if a.de:
    shutil.copy(a.de, de)
src = open(de).read()
FUNCS = ["tree", "inline", "sheetOf", "handle", "grown", "checkIcons", "iconColours", "animations", "halos",
         "seenNow", "scanRoots", "adopted", "shadow", "visit", "look", "sprite", "begin", "lookAt", "isIcon"]
if a.prof:
    m = re.search(r"var stats = \{[^;]*\};", src)
    assert m, "stats not found"
    names = [f for f in FUNCS if re.search(r"\n  function %s\(" % f, src)]
    inj = m.group(0) + """
  var __P = {};
  function __W(n, f) { return function () { var t = performance.now(); try { return f.apply(this, arguments); } finally { var r = __P[n] || (__P[n] = [0, 0]); r[0]++; r[1] += performance.now() - t; } }; }
  function __T(n, t) { var r = __P[n] || (__P[n] = [0, 0]); r[0]++; r[1] += performance.now() - t; }
  window.__ikeDEProf = __P;
  addEventListener('pagehide', function () { try { var top = window.top; if (top === window) return; var A = top.__ikeDEAgg || (top.__ikeDEAgg = {}); for (var k in __P) { var r = A[k] || (A[k] = [0, 0]); r[0] += __P[k][0]; r[1] += __P[k][1]; } var d = A.__docs || (A.__docs = [0, 0]); d[0]++; d[1] += stats.ms; } catch (e) {} });
""" + "".join("  %s = __W('%s', %s);\n" % (f, f, f) for f in names)
    src = src.replace(m.group(0), inj, 1)
    # the four scheduled checks, timed by delay
    old = "[500, 1500, 4000, 10000].forEach(function (t) { setTimeout(function () { quiet(function () {"
    assert old in src
    src = src.replace(old, "[500, 1500, 4000, 10000].forEach(function (t) { setTimeout(function () { var __t0 = performance.now(); quiet(function () {", 1)
    old2 = "animations(); halos(true); }); }, t); });"
    if old2 in src:
        src = src.replace(old2, "animations(); halos(true); }); __T('sched' + t, __t0); }, t); });", 1)
    else:
        old3 = "checkIcons(); halos(true); }); }, t); });"
        assert old3 in src
        src = src.replace(old3, "checkIcons(); halos(true); }); __T('sched' + t, __t0); }, t); });", 1)
    # MutationObserver callback time
    old4 = "  var mo = new MutationObserver(function (ms) {\n    if (off) return;"
    assert old4 in src
    src = src.replace(old4, "  var mo = new MutationObserver(function (ms) {\n    var __m0 = performance.now(); try { return __mo(ms); } finally { __T('mo_callback', __m0); }\n  });\n  function __mo(ms) {\n    if (off) return;", 1)
    # close __mo properly: the original callback ends with "    else schedule();\n  });"
    old5 = "    if (queue.length > 20000) quiet(function () {});\n    else schedule();\n  });"
    assert old5 in src
    src = src.replace(old5, "    if (queue.length > 20000) quiet(function () {});\n    else schedule();\n  }", 1)
for p in a.patch:
    if p == "no_iconslater":
        src = src.replace("if (iconSelectors.size) iconsLater(n);", "", 1)
    elif p == "no_anim_timers":
        src = src.replace("checkIcons(); animations(); halos(true);", "checkIcons(); halos(true);", 1)
    elif p == "old_pre":
        src = src.replace("var PRE = /color|background|border|outline|shadow|fill|stroke|--|caret|filter|mix-blend|(?:^|[;\\s])content\\s*:/;",
                          "var PRE = /color|background|border|outline|shadow|fill|stroke|--|caret/;", 1)
    elif p == "no_iconcolours_timers":
        src = src.replace("    iconChecks = left;\n    iconColours(null);", "    iconChecks = left;", 1)
    elif p == "no_sched":
        src = src.replace("[500, 1500, 4000, 10000].forEach(", "[].forEach(", 1)
    else:
        sys.exit("unknown patch " + p)
open(de, "w").write(src)
os.system("chown -R 1500:1500 " + dst)
print("made", dst)
