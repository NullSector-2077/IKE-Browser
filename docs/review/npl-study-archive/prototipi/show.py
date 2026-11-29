import json, sys
def short(v):
    if not isinstance(v, dict): return {"_": str(v)[:80]}
    g = v.get("ocgl") or v.get("gl") or {}
    if not isinstance(g, dict): g = {"urenderer": str(g)}
    f = v.get("ocfonts")
    return {"ua": (v.get("ua") or "")[-38:], "hc": v.get("hc"), "dm": v.get("dm"), "langs": ",".join(v.get("langs") or []),
            "loc": v.get("locale"), "tz": v.get("tz"), "he": (v.get("he") or "")[:30], "brands": v.get("brands"),
            "c2d": v.get("oc2d"), "glr": (g.get("urenderer") or "")[:30], "pix": g.get("pix"), "ext": g.get("ext"),
            "fonts": len(f) if isinstance(f, list) else f, "gpu": str(v.get("gpu"))[:30], "gpc": v.get("gpc"), "conn": v.get("conn"),
            "audio": v.get("audio") or v.get("out"), "lf": ",".join(v.get("localFonts") or []) if isinstance(v.get("localFonts"), list) else v.get("localFonts"), "quota": v.get("quota"), "heap": v.get("heap")}
d = json.load(open(sys.argv[1])); print("sandbox", d.get("sandbox"))
for i, L in enumerate(d["loads"]):
    if not isinstance(L, dict): print(L); continue
    base = short(L["doc"]); print("load", i, "doc:", json.dumps(base)); print("   screen", L["doc"].get("screen"), "mm", L["doc"].get("mm"), "scr2", L["doc"].get("scr2"), "c2d-el", L["doc"].get("c2d"), "gl-el", (L["doc"].get("gl") or {}).get("pix") if isinstance(L["doc"].get("gl"), dict) else L["doc"].get("gl"))
    for k, v in L.items():
        if k == "doc": continue
        if k == "dwfile" and isinstance(v, dict) and v.get("nested"):
            n = v["nested"]; s = short(n); print("   nested:", json.dumps({a: b for a, b in s.items() if b != base.get(a)}))
        if k in ("audioworklet",) and isinstance(v, dict):
            print("   audioworklet:", json.dumps(v)); continue
        s = short(v); diff = {a: b for a, b in s.items() if b != base.get(a) and a != "audio"}
        print("   %s: %s" % (k, json.dumps(diff) if diff else "= doc"))
