"""cmpsites.py BASE.json NEW.json: the sites of hooks/sites.py, before against after: the
pieces of text and the single characters both runs saw, and how many are drawn differently."""
import json
import sys

base, new = [json.load(open(path)) for path in sys.argv[1:3]]
for d in (base, new):
    if "error" in d:
        sys.exit(d["error"][-800:])
total = {"sites": 0, "pieces": 0, "pieces_differ": 0, "chars": 0, "chars_differ": 0, "boxes_base": 0, "boxes_new": 0,
         "errors_base": 0, "errors_new": 0}
for name, a in base["sites"].items():
    b = new["sites"].get(name) or {}
    if not a.get("pieces") or not b.get("pieces"):
        print("  not read:", name, a.get("url"), b.get("url"))
        continue
    pa = {tuple(p[:3]): p[3:] for p in a["pieces"]}
    pb = {tuple(p[:3]): p[3:] for p in b["pieces"]}
    both = [k for k in pa if k in pb]
    differ = [k for k in both if pa[k] != pb[k]]
    chars = [ch for ch in a["chars"] if ch in b["chars"]]
    chars_differ = [ch for ch in chars if a["chars"][ch] != b["chars"][ch]]
    total["sites"] += 1
    total["pieces"] += len(both)
    total["pieces_differ"] += len(differ)
    total["chars"] += len(chars)
    total["chars_differ"] += len(chars_differ)
    total["boxes_base"] += len(a["boxes"])
    total["boxes_new"] += len(b["boxes"])
    total["errors_base"] += len(a["errors"])
    total["errors_new"] += len(b["errors"])
    if differ or chars_differ or sorted(a["boxes"]) != sorted(b["boxes"]) or len(a["errors"]) != len(b["errors"]):
        print("  %s: %d of %d pieces differ, %d of %d characters; boxes %d -> %d; errors %d -> %d" % (
            name, len(differ), len(both), len(chars_differ), len(chars), len(a["boxes"]), len(b["boxes"]),
            len(a["errors"]), len(b["errors"])))
        for k in differ[:3]:
            print("     ", k, pa[k], "->", pb[k])
        print("      characters:", " ".join("U+%04X" % ord(ch) for ch in chars_differ[:12]))
print(total)
loads = [(a["load_ms"], new["sites"][n]["load_ms"]) for n, a in base["sites"].items() if n in new["sites"]]
print("loads: base %.0f s, new %.0f s; processor base %s, new %s; memory base %s, new %s" % (
    sum(x for x, _ in loads) / 1000, sum(y for _, y in loads) / 1000, base["cpu"], new["cpu"],
    round(sum(base["procs"].values())), round(sum(new["procs"].values()))))
