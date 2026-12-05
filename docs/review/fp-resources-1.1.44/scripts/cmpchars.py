"""cmpchars.py BASE.json NEW.json: every character, before against after (hooks/chars.py for
pages, hooks/qtchars.py for the interface): for each font asked for, how many of the ranges
of 128 characters are drawn differently, and how many characters no font has."""
import json
import sys

base, new = [json.load(open(path)) for path in sys.argv[1:3]]
for d in (base, new):
    if "error" in d:
        sys.exit(d["error"][-800:])
print("characters: %d before, %d after" % (base["characters"], new["characters"]))
for font, a in base.items():
    if not isinstance(a, dict):
        continue
    b = new[font]
    differ = sorted(r for r in a["ranges"] if a["ranges"][r] != b["ranges"].get(r))
    none = "tofu" if "tofu" in a else "missing"
    print("%-11s %4d ranges, %d differ %s; without a font: %d before, %d after" % (
        font, len(a["ranges"]), len(differ), " ".join(differ[:20]), a[none], b[none]))
if "by_name_wrong" in base:
    print("families asked for by name: %d before, %d after; not answering themselves: %s before, %s after" % (
        base["families_installed"], new["families_installed"], base["by_name_wrong"], new["by_name_wrong"]))
