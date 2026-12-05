"""cmplangs.py OUT LEVEL: I.K.E.'s own interface languages, before against after at LEVEL.
OUT/uitexts-{base,new}-LEVEL.json (hooks/uitexts.py: every text of every language) and
OUT/uilang/{base,new}-LEVEL-CODE.json (hooks/uilang.py: the pictures of one language each).
A line for each language: its texts, whether Qt and the engine draw them the same, the
characters without a font, and how many of its pictures differ."""
import json
import sys
from pathlib import Path

out, level = Path(sys.argv[1]), sys.argv[2]
# these two change from one run to the next of the same code: the greeting and the clock of the
# new tab page, and the Downloads page, which shows the folder of the run's fresh profile
CHANGING = ("newtab", "settings-downloads")
base, new = [json.loads((out / ("uitexts-%s-%s.json" % (run, level))).read_text())["languages"] for run in ("base", "new")]
total = {"languages": 0, "texts": 0, "texts_differ": 0, "pictures": 0, "pictures_differ": 0, "not_run": 0}
for code, a in sorted(base.items()):
    b = new[code]
    same_texts = a["interface"] == b["interface"] and a["page"] == b["page"]
    runs = []
    for run in ("base", "new"):
        path = out / "uilang" / ("%s-%s-%s.json" % (run, level, code))
        runs.append(json.loads(path.read_text()) if path.exists() else {})
    pictures = {k: v for k, v in runs[0].get("pictures", {}).items() if k not in CHANGING}
    differ = sorted(k for k, v in pictures.items() if runs[1].get("pictures", {}).get(k) != v)
    wrong_language = [r.get("language") for r in runs if r.get("language") != code]
    total["languages"] += 1
    total["texts"] += a["texts"]
    total["texts_differ"] += 0 if same_texts else a["texts"]
    total["pictures"] += len(pictures)
    total["pictures_differ"] += len(differ)
    total["not_run"] += 1 if not pictures or wrong_language or "error" in runs[0] or "error" in runs[1] else 0
    print("%-4s %-22s %4d texts %s; no font: interface %d -> %d texts, pages %s -> %s; pictures %d, differ %d %s%s" % (
        code, a["name"], a["texts"], "the same" if same_texts else "DIFFER", a["interface_missing"],
        b["interface_missing"], a["page_boxes"], b["page_boxes"], len(pictures), len(differ), " ".join(differ),
        " NOT RUN %s" % wrong_language if wrong_language else ""))
print(total)
