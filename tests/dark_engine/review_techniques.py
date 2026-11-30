"""The techniques of techniques.py in the real browser, one page each, with the Dark Engine off
and on (IKE_TEST_APP: the copy of I.K.E. under test). Not part of the automatic tests.

    REVIEW_OUT=DIR REVIEW_NAME=new IKE_TEST_APP=. python3 -m pytest -q tests/dark_engine/review_techniques.py
    python3 tests/dark_engine/review_techniques.py DIR base new      the verdicts, side by side
"""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import techniques as tq  # noqa: E402

OUT = Path(os.environ.get("REVIEW_OUT", "/tmp/ike-dark-review"))
NAME = os.environ.get("REVIEW_NAME", "run")
ONLY = [x for x in os.environ.get("REVIEW_CASES", "").split(",") if x]


def _servers():
    import review_fixtures as fx
    assets = {"/assets" + k: v for k, v in fx.assets().items()}
    assets.update(tq.extra_assets())
    cases = {c[0]: c for c in tq.CASES}
    other = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlsplit(self.path)
            if u.path in assets:
                ctype, data = assets[u.path]
                headers = {"Content-Type": ctype, "Cache-Control": "max-age=600"}
                if "nocors" not in parse_qs(u.query):
                    headers["Access-Control-Allow-Origin"] = "*"
            elif u.path.startswith("/case/") and u.path[6:] in cases:
                data = tq.page(cases[u.path[6:]], other["url"]).encode()
                headers = {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}
            else:
                self.send_error(404)
                return
            self.send_response(200)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srvs = []
    for host in ("127.0.0.1", "localhost"):
        s = ThreadingHTTPServer((host, 0), H)
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        srvs.append(s)
    other["url"] = "http://localhost:%d" % srvs[1].server_address[1]
    return "http://127.0.0.1:%d" % srvs[0].server_address[1], srvs


READ = r'''
function rect(e) { var r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }
var host = document.getElementById('h'), root = host && host.shadowRoot ? host.shadowRoot : document;
var c = root.getElementById ? root.getElementById('c') : null;
if (!c) c = host || document.getElementById('c');
var out = {box: c ? rect(c) : null, t: [], v: []};
(root.querySelectorAll ? root : document).querySelectorAll('.t').forEach(function (e) { out.t.push(rect(e)); });
(root.querySelectorAll ? root : document).querySelectorAll('.v').forEach(function (e) { out.v.push(rect(e)); });
if (c && c.localName === 'iframe') { out.t.push([c.getBoundingClientRect().left + 4, c.getBoundingClientRect().top + 12, 330, 22]); }
return out;
'''

STEPS = r'''
import json, os
from PyQt6.QtCore import QUrl
SITE = "__SITE__"
OUTDIR = "__OUTDIR__"
CASES = __CASES__
READ = __READ__

def run(view, code):
    box = {}
    view.page().runJavaScript(code, 0, lambda r: box.setdefault("r", r))
    for _ in range(200):
        if "r" in box:
            break
        yield 20
    return box.get("r")

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    for cid in CASES:
        done = {}
        f = lambda ok: done.setdefault("ok", ok)
        view.page().loadFinished.connect(f)
        view.load(QUrl(SITE + "/case/" + cid))
        for _ in range(200):
            if "ok" in done:
                break
            yield 20
        view.page().loadFinished.disconnect(f)
        yield 2600
        v = yield from run(view, "JSON.stringify((function(){" + READ + "})())")
        out[cid] = json.loads(v) if v else None
        view.grab().toImage().save(os.path.join(OUTDIR, cid + ".png"))
'''


def test_techniques(run_ike, tmp_path):
    from conftest import screen
    site, srvs = _servers()
    try:
        cases = [c[0] for c in tq.CASES if not ONLY or c[0] in ONLY]
        for mode in ("on", "off"):
            outdir = OUT / NAME / ("tech-" + mode)
            outdir.mkdir(parents=True, exist_ok=True)
            script = (STEPS.replace("__SITE__", site).replace("__OUTDIR__", str(outdir))
                      .replace("__CASES__", json.dumps(cases)).replace("__READ__", json.dumps(READ)))
            out = run_ike(script, settings={"dark_mode": mode, "dark_engine": "ike"}, timeout=900,
                          env=screen(tmp_path, 900, 400), internal_errors=True)
            out.pop("_stderr", None)
            (outdir / "tech.json").write_text(json.dumps(out, indent=1), "utf-8")
    finally:
        for s in srvs:
            s.shutdown()


# --- the verdicts ------------------------------------------------------------------------------
def _judge(root, name):
    import numpy as np
    from PIL import Image

    def lin(c):
        c = np.asarray(c, float) / 255
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

    def lum(c):
        c = lin(c)
        return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

    def crop(img, r):
        x, y, w, h = (int(round(v)) for v in r)
        return img[max(0, y):max(0, y + h), max(0, x):max(0, x + w)].reshape(-1, 3).astype(float)

    def mode(px):
        q = (px // 8).astype(int)
        k = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
        vals, n = np.unique(k, return_counts=True)
        m = vals[n.argmax()]
        return np.array([(m // 1024) * 8 + 4, (m // 32 % 32) * 8 + 4, (m % 32) * 8 + 4], float)

    def p98(px, g):
        if not len(px):
            return None
        a, b = lum(px), lum(g[None, :])
        return float(np.percentile((np.maximum(a, b) + .05) / (np.minimum(a, b) + .05), 98))

    def edge(img, v, ground):
        # how the button stands out from the page around it: its fill, or the ring of its
        # border and shadow (the 90th percentile of the pixels on its outline against the page)
        x, y, w, h = v
        inner = crop(img, (x + w * .1, y + h * .1, w * .8, h * .8))
        if not len(inner):
            return 99
        fill = mode(inner)
        a, b = lum(fill[None, :])[0], lum(ground[None, :])[0]
        filled = (max(a, b) + .05) / (min(a, b) + .05)
        ring = np.concatenate([crop(img, (x - 5, y - 5, w + 10, 7)), crop(img, (x - 5, y + h - 2, w + 10, 7)),
                               crop(img, (x - 5, y, 7, h)), crop(img, (x + w - 2, y, 7, h))])
        if not len(ring):
            return round(float(filled), 2)
        la, lb = lum(ring), b
        rc = (np.maximum(la, lb) + .05) / (np.minimum(la, lb) + .05)
        return round(float(max(filled, np.percentile(rc, 90))), 2)

    def mark(img, v):
        # the middle of the badge (its shape and its mark, not the page at its corners)
        x, y, w, h = v
        inner = crop(img, (x + w * .2, y + h * .2, w * .6, h * .6))
        return round(p98(inner, mode(inner)) or 0, 2) if len(inner) else 99

    res = {}
    for mode_name in ("off", "on"):
        d = root / name / ("tech-" + mode_name)
        if not (d / "tech.json").exists():
            continue
        data = json.loads((d / "tech.json").read_text())
        for cid, kind in ((c[0], c[2]) for c in tq.CASES):
            r = data.get(cid)
            if not r or not r.get("box") or not (d / (cid + ".png")).exists():
                continue
            img = np.asarray(Image.open(d / (cid + ".png")).convert("RGB"))
            box = crop(img, r["box"])
            if not len(box):
                continue
            ground = mode(box)
            rec = {"light": round(float((lum(box) > 0.35).mean()), 3), "ground": ground.astype(int).tolist()}
            rec["text"] = [round(p98(crop(img, t), ground) or 0, 2) for t in r["t"]]
            rec["vis"] = [round(p98(crop(img, v), ground) or 0, 2) for v in r["v"]]
            if kind == "mark":
                # each badge against its own shape (its most common colour)
                rec["mark"] = [mark(img, v) for v in r["v"]]
            if kind == "button":
                # each button: its label against its own fill, and its edge against the page
                rec["label"] = [mark(img, v) for v in r["v"]]
                rec["edge"] = [edge(img, v, ground) for v in r["v"]]
            if kind == "keep" and r["v"]:
                rec["pix"] = crop(img, r["v"][0]).mean(axis=0).round(1).tolist()
            res.setdefault(cid, {})[mode_name] = rec
    verdict = {}
    for cid, kind in ((c[0], c[2]) for c in tq.CASES):
        r = res.get(cid, {})
        on, off = r.get("on"), r.get("off")
        if not on:
            verdict[cid] = ("?", "no picture")
            continue
        why = []
        if (kind == "dark" and on["light"] > 0.15) or (kind == "vis" and on["light"] > 0.25):
            why.append("light %d%%" % (100 * on["light"]))
        if kind == "dark" and on["text"] and min(on["text"]) < min(4.5, min(off["text"]) if off and off["text"] else 4.5):
            why.append("text %.1f:1" % min(on["text"]))
        if kind == "vis" and on["vis"] and min(on["vis"]) < 2 and \
                min(on["vis"]) < 0.8 * min((off or {}).get("vis") or [99]):
            why.append("not visible %.1f:1" % min(on["vis"]))
        if kind == "button" and on.get("label"):
            offl = (off or {}).get("label") or [99] * len(on["label"])
            offe = (off or {}).get("edge") or [99] * len(on["edge"])
            bad = [i for i, x in enumerate(on["label"]) if x < 4.5 and x < 0.8 * offl[i]]
            if bad:
                why.append("label %.1f:1" % min(on["label"][i] for i in bad))
            lost = [i for i, x in enumerate(on["edge"]) if x < 1.5 and x < 0.8 * offe[i]]
            if lost:
                why.append("edge %.2f:1" % min(on["edge"][i] for i in lost))
        if kind == "mark" and on.get("mark"):
            worse = [i for i, x in enumerate(on["mark"])
                     if x < 3 and x < 0.8 * ((off or {}).get("mark") or [99] * len(on["mark"]))[i]]
            if worse:
                why.append("mark %.1f:1" % min(on["mark"][i] for i in worse))
        if kind == "mark" and on["light"] > 0.25:
            why.append("light %d%%" % (100 * on["light"]))
        if kind == "keep" and off and on.get("pix") and off.get("pix") and \
                max(abs(a - b) for a, b in zip(on["pix"], off["pix"])) > 25:
            why.append("changed")
        verdict[cid] = ("FAIL" if why else "ok", ", ".join(why), on)
    return verdict


if __name__ == "__main__":
    root = Path(sys.argv[1])
    names = sys.argv[2:]
    v = {n: _judge(root, n) for n in names}
    groups = {}
    for c in tq.CASES:
        groups.setdefault(c[1], []).append(c[0])
    total = {n: 0 for n in names}
    for g, ids in groups.items():
        print("==", g)
        for cid in ids:
            row = []
            for n in names:
                x = v[n].get(cid, ("?", ""))
                total[n] += x[0] == "FAIL"
                row.append("%-4s %-28s" % (x[0], x[1][:28]))
            print("  %-20s %s" % (cid, " | ".join(row)))
    print("failures:", total)
