"""cmplook.py BASE.json NEW.json: what hooks/look.py saw drawn differently between two runs."""
import json
import sys

base, new = [json.load(open(path)) for path in sys.argv[1:3]]
for d in (base, new):
    if "error" in d:
        sys.exit(d["error"][-500:])
print("interface font", base["ui_font"], new["ui_font"])
for what in ("qt", "page"):
    a, b = base[what], new[what]
    different = [k for k in a if a[k] != b.get(k)]
    print("%s: %d samples, %d different" % (what, len(a), len(different)))
    for k in different[:12]:
        print("  ", k, a[k], "->", b.get(k))
print("interface samples with a missing glyph: base %d, new %d" % (
    sum(1 for v in base["qt"].values() if v["notdef"]), sum(1 for v in new["qt"].values() if v["notdef"])))
