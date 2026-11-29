"""The figures of the Dark Engine review of 1.1.34, from what review_study.py wrote.

    python3 tests/dark_engine/review_analyse.py STUDY_DIR NAME [NAME ...] [--json FILE]

For each copy under test (NAME: a folder of STUDY_DIR) and each page:
  icons     contrast of each icon against its button: from the computed colours, and from
            the screenshot (98th percentile of the icon's pixels against the button's colour)
  anim      per panel: converted (a static PNG in place of the picture) or kept, moving (two
            screenshots 0.6 s apart differ), the caption's contrast on its panel, the
            downloads the server saw
  photos    the class each picture got (ike-de-shot: made dark as a screenshot)
  captions  the contrast of the captions on their photo (screenshot), halo or not
  canvas    the contrast of the chart's labels (screenshot)
  shadow    the colours inside the shadow roots
  others    the control pages (dark already, theme, frames, CSP)
Needs numpy and Pillow.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(c):
    c = lin(c)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def ratio(a, b):
    la, lb = lum(np.asarray(a)), lum(np.asarray(b))
    return (np.maximum(la, lb) + 0.05) / (np.minimum(la, lb) + 0.05)


def rgb(css):
    import re
    m = re.search(r"rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?", css or "")
    if not m:
        return None
    a = float(m.group(4)) if m.group(4) else 1.0
    return [float(m.group(1)), float(m.group(2)), float(m.group(3)), a]


def computed(fg, bg):
    f, b = rgb(fg), rgb(bg)
    if not f or not b or f[3] == 0:
        return None
    f3 = [f[i] * f[3] + b[i] * (1 - f[3]) for i in range(3)]
    return round(float(ratio(f3, b[:3])), 2)


def crop(img, x, y, w, h):
    x0, y0 = max(0, int(x)), max(0, int(y))
    return img[y0:int(y + h), x0:int(x + w)]


def mode(px):
    q = (px.reshape(-1, 3) // 4).astype(np.int64)
    keys = q[:, 0] * 4096 + q[:, 1] * 64 + q[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    k = vals[counts.argmax()]
    return np.array([(k // 4096) * 4 + 2, (k // 64 % 64) * 4 + 2, (k % 64) * 4 + 2], dtype=np.float64)


def pixel_contrast(region, ground=None):
    """98th percentile of the region's pixels' contrast against the ground (its most common colour)"""
    px = region.reshape(-1, 3).astype(np.float64)
    if not len(px):
        return None
    g = mode(region) if ground is None else ground
    return round(float(np.percentile(ratio(px, g[None, :]), 98)), 2)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"))


def icons(rec, img, which="read"):
    out = {}
    r = rec[which]
    for k, v in r.items():
        if k.startswith("_") or "rect" not in v:
            continue
        bx, by, bw, bh = v["brect"]
        button = crop(img, bx + 2, by + 2, bw - 4, bh - 4)
        ground = mode(button)
        if v["pseudo"]:
            x, y, w, h = bx + 8, by + 4, 26, bh - 8
        else:
            x, y, w, h = v["rect"]
        icon = v["bg"] if v["img"] in ("none", "") else (v["img"].split("rgb")[1:2] and "rgb" + v["img"].split("rgb")[1])
        out[k] = {"computed": computed(icon, v["btn"]), "pixels": pixel_contrast(crop(img, x, y, w, h), ground),
                  "icon": icon, "button": v["btn"]}
    for k, v in r.get("_avatars", {}).items():
        out["avatar-" + k] = {"text_on_avatar": computed(v["color"], v["bg"]), "bg": v["bg"], "color": v["color"]}
    for k in ("panel", "panel2", "fade"):
        if k in r:
            out[k] = {"bg": r[k]["bg"], "lum": round(float(lum(np.array(rgb(r[k]["bg"])[:3]))), 3)}
    return out


def anim(rec, img, later):
    out = {}
    for k, v in rec["read"].items():
        x, y, w, h = v["rect"]
        a = crop(img, x, y, w, h).astype(int)
        moving = max(float((np.abs(a - crop(b, x, y, w, h).astype(int)).max(axis=2) > 6).mean()) for b in later)
        text = crop(img, x, y, 130, 20)
        out[k] = {"converted": v["img"].startswith('url("data:image/png'), "moving": round(moving, 3),
                  "caption": pixel_contrast(text), "panel_lum": round(float(lum(a.reshape(-1, 3)).mean()), 3)}
    return out


def captions(rec, img):
    out = {}
    for k in ("t1", "p1", "t2", "p2", "t3", "p3", "t4", "p4"):
        v = rec["read"][k]
        x, y, w, h = v["rect"]
        out[k] = {"pixels": pixel_contrast(crop(img, x, y, w, h)), "halo": v["shadow"] != "none", "color": v["color"]}
    return out


def canvas(rec, img):
    out = {}
    for k in ("c1", "c2", "c3"):
        if k not in rec["read"]:
            continue
        v = rec["read"][k]
        x, y = v["rect"][:2]
        out[k] = {"title": pixel_contrast(crop(img, x + 58, y + 1, 120, 20)),
                  "labels": pixel_contrast(crop(img, x + 70, y + 186, 400, 16)),
                  "filter": v["filter"]}
    return out


def analyse(folder):
    res = {}
    for mode_name in ("dark-on", "dark-off"):
        d = folder / mode_name
        if not (d / "pages.json").exists():
            continue
        pages = json.loads((d / "pages.json").read_text("utf-8"))
        R = res[mode_name] = {}
        if "icons" in pages:
            p = pages["icons"]
            R["icons"] = icons(p, load(d / "icons.png"))
            R["icons_focus"] = icons(p, load(d / "icons_focus.png"), "focus")["focus"]
            R["icons_focus"]["active"] = p["focus"]["_focus"]
            R["icons_hover"] = icons(p, load(d / "icons_hover.png"), "hover")["hover"]
            R["icons_hover"]["hovered"] = p["hover"]["_hover"]
            R["icons_hits"] = p["hits"]
        if "anim" in pages:
            R["anim"] = anim(pages["anim"], load(d / "anim.png"),
                             [load(p) for p in sorted(d.glob("anim_?.png"))])
            R["anim_hits"] = pages["anim"]["hits"]
            R["anim_stats"] = pages["anim"]["stats"]
        if "photos" in pages:
            R["photos"] = {k: v["cls"] for k, v in pages["photos"]["read"].items()}
        if "captions" in pages:
            R["captions"] = captions(pages["captions"], load(d / "captions.png"))
        if "canvas" in pages:
            R["canvas"] = canvas(pages["canvas"], load(d / "canvas.png"))
        if "shadow" in pages:
            R["shadow"] = {k: (v and computed(v["color"], v["bg"]), v and v["bg"]) for k, v in pages["shadow"]["read"].items()}
        for name in ("dark", "dark-long"):
            if name in pages:
                r = pages[name]["read"]
                R[name] = {"body": r["_body"], "icon": computed(r["rule"]["bg"], r["rule"]["btn"])}
        for name in ("theme-light-first", "theme-dark-first"):
            if name in pages:
                a, b = pages[name]["read"], pages[name]["flipped"]
                R[name] = {"before": {"body": a["_body"], "rule": computed(a["rule"]["bg"], a["rule"]["btn"])},
                           "flipped": {"body": b["_body"], "rule": computed(b["rule"]["bg"], b["rule"]["btn"])}}
        if "frames" in pages:
            f = pages["frames"]
            R["frames"] = {"same_icon": computed(f["read"]["same"]["icon"], f["read"]["same"]["btn"]),
                           "same_gif": f["read"]["same"]["gif"][:30],
                           "cross_icon": f.get("cross") and computed(f["cross"]["icon"], f["cross"]["btn"]),
                           "cross_gif": f.get("cross") and f["cross"]["gif"][:30],
                           "renderers": [p for p in f["processes"] if p["type"] == "renderer"],
                           "hits": f["hits"]}
        if "csp" in pages:
            c = pages["csp"]["read"]
            R["csp"] = {"icon": computed(c["icon"], c["btn"]), "gif": c["gif"][:30], "gifs": c["gifs"][:30],
                        "body": c["body"], "hits": pages["csp"]["hits"]}
    return res


def perf(folder):
    out = {}
    for m in ("perf-on", "perf-off"):
        p = folder / m / "perf.json"
        if not p.exists():
            continue
        runs = json.loads(p.read_text("utf-8"))

        def series(f):
            v = [f(r) for r in runs]
            return [x for x in v if x is not None]

        def summary(v):
            if not v:
                return None
            a = np.array(v, dtype=float)
            return {"median": round(float(np.median(a)), 1), "min": round(float(a.min()), 1),
                    "max": round(float(a.max()), 1), "iqr": round(float(np.percentile(a, 75) - np.percentile(a, 25)), 1),
                    "n": len(a)}
        frames = lambda r: np.array(r["scroll"]["d"], dtype=float) if r.get("scroll") and r["scroll"]["d"] else None
        out[m] = {
            "fcp_ms": summary(series(lambda r: r["paint"] and r["paint"]["fcp"])),
            "fp_ms": summary(series(lambda r: r["paint"] and r["paint"]["fp"])),
            "load_ms": summary(series(lambda r: r["paint"] and r["paint"]["load"])),
            "engine_ms_load": summary(series(lambda r: r["stats_load"] and r["stats_load"]["ms"])),
            "engine_ms_scroll": summary(series(lambda r: r["stats_load"] and r["stats_scroll"] and
                                               r["stats_scroll"]["ms"] - r["stats_load"]["ms"])),
            "frame_p50_ms": summary(series(lambda r: frames(r) is not None and float(np.median(frames(r))) or None)),
            "frame_p95_ms": summary(series(lambda r: frames(r) is not None and float(np.percentile(frames(r), 95)) or None)),
            "frame_max_ms": summary(series(lambda r: frames(r) is not None and float(frames(r).max()) or None)),
            "long_tasks_ms": summary(series(lambda r: r.get("scroll") and float(sum(r["scroll"]["lt"])))),
            "seen_ms_total": summary(series(lambda r: r["stats_scroll"] and r["stats_scroll"].get("seenMs"))),
            "seen_runs": summary(series(lambda r: r["stats_scroll"] and r["stats_scroll"].get("seen"))),
            "pictures": summary(series(lambda r: r["stats_load"] and r["stats_load"]["pictures"])),
        }
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    js = None
    if "--json" in args:
        i = args.index("--json")
        js = args[i + 1]
        del args[i:i + 2]
    root = Path(args[0])
    result = {n: {"pages": analyse(root / n), "perf": perf(root / n)} for n in args[1:]}
    text = json.dumps(result, indent=1)
    if js:
        Path(js).write_text(text, "utf-8")
    print(text)
