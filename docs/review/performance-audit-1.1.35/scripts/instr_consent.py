import sys
p = sys.argv[1]; s = open(p).read()
G = "generic()" if "tryKnown() || generic())" in s else "tryGeneric()"
old = [l for l in s.split("\n") if "if (tryKnown() || " + G + ")" in l][0]
s = s.replace(old, """    var __a = performance.now(), __k = tryKnown(), __b = performance.now(), __g = __k ? false : """ + G + """, __c = performance.now();
    var __R = window.__ikeC || (window.__ikeC = {att: [], clicked: 0, top: window.top === window});
    __R.att.push([Math.round((__b - __a) * 1000) / 1000, Math.round((__c - __b) * 1000) / 1000]);
    if (__k || __g) { __R.clicked = tries; __R.how = __k ? 'known' : 'generic'; }
    if (__k || __g) { done = true; """ + ("stop(); " if G == "generic()" else "") + """return; }""", 1)
s = s.replace("  if (window.top !== window && !/consent|cmp|privacy|cookie/i.test(location.hostname)) return;",
  "  var __t0 = performance.now();\n  if (window.top !== window && !/consent|cmp|privacy|cookie/i.test(location.hostname)) { window.__ikeCF = performance.now() - __t0; return; }", 1)
open(p, "w").write(s)
