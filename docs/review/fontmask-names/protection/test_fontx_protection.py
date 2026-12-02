"""Verification only (font masks study): how much of the font list a page can still find at Kontrol
(shield_level "strict") and Maximum, in the variant given by FONTX_VARIANT (unset = base).
Copy to tests/ to run it with the repository's run_ike fixture. Results: $FONTX_OUT/<variant>-<level>.json"""
import http.server
import json
import os
import subprocess
import threading
from pathlib import Path

import pytest

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "ike").is_dir())
OUT = Path(os.environ.get("FONTX_OUT", "/tmp/fontx-out"))

WORKER = r"""
function measure(names) {
  var c = new OffscreenCanvas(10, 10).getContext('2d'), s = 'mmmmmmmmmmlli1WQ@#%&ABCxyz', out = [], base = {};
  function w(f) { c.font = '72px ' + f; var m = c.measureText(s); return m.width + 'x' + (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent); }
  var bases = ['monospace', 'serif', 'sans-serif']; bases.forEach(function (b) { base[b] = w(b); });
  names.forEach(function (n) { bases.some(function (b) {
    if (w("'" + n.replace(/'/g, '') + "'," + b) !== base[b]) { out.push(n); return true; } return false; }); });
  return out;
}
onmessage = function (e) { postMessage(measure(e.data)); };
"""

PAGE = b"<!doctype html><body>x</body>"


@pytest.fixture
def server():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body, kind = (WORKER.encode(), "text/javascript") if self.path.startswith("/w.js") else (PAGE, "text/html")
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


def system_families():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FONTCONFIG", "XDG_", "FONTX"))}
    txt = subprocess.run(["fc-list", ":", "family"], env=env, capture_output=True, text=True).stdout
    return sorted({n.strip() for line in txt.splitlines() for n in line.split(",") if n.strip()})


STEPS = r'''
import json
from PyQt6.QtCore import QUrl

def steps(ike, qapp, out):
    from ike import fontcheck
    ike.font_check._run()
    for _ in range(1200):
        if fontcheck.findable() is not None:
            break
        yield 50
    f = fontcheck.findable()
    out["masks"] = None if f is None else len(f)
    out["findable_names"] = f
    ike.shields.apply_settings()
    v = ike.windows[0].current_view()

    def js(code):
        r = {}
        v.page().runJavaScript(code, 0, lambda x: r.setdefault("x", x))
        return r

    def wait(r, n=3000):
        for _ in range(n):
            if "x" in r:
                return
            yield 20

    def promise(key, expr):
        js("window.__fx = window.__fx || {}; (%s).then(function (x) { window.__fx['%s'] = x; }, function (e) { window.__fx['%s'] = JSON.stringify('ERR ' + e); }); 1" % (expr, key, key))
        return key

    def result(key):
        for _ in range(3000):
            r = js("(window.__fx || {})['%s'] || ''" % key)
            yield from wait(r)
            if r.get("x"):
                return r["x"]
            yield 100
        return None

    done = {}
    v.page().loadFinished.connect(lambda ok: done.setdefault("ok", ok))
    v.load(QUrl(URL))
    while "ok" not in done:
        yield 20
    yield 1500
    groups = {"masked_list": A, "system_fc_list": B, "renamed_mapC": C}
    out["detect"] = {}
    for k, names in groups.items():
        r = js(fontcheck.DETECT % json.dumps(names)); yield from wait(r)
        out["detect"][k] = {"tested": len(names), "findable": r.get("x")}
    # style sheet @font-face src: local(): can any name load a font? (width differs from the fallback)
    names = LOCALS
    code = """(async function (names) {
      var s = 'mmmmmmmmmmlli1WQ@#%%&ABCxyz', out = [], loaded = [], box = document.createElement('div'); document.body.appendChild(box);
      var st = document.createElement('style'); st.textContent = names.map(function (n, i) {
        return '@font-face{font-family:"LF' + i + '";src:local("' + n + '")}'; }).join(''); document.head.appendChild(st);
      function w(f) { var e = document.createElement('span'); e.style.cssText = 'font-size:72px;position:absolute;white-space:nowrap;font-family:' + f;
        e.textContent = s; box.appendChild(e); var r = e.offsetWidth + 'x' + e.offsetHeight; box.removeChild(e); return r; }
      for (var i = 0; i < names.length; i++) {
        try { await document.fonts.load('72px "LF' + i + '"', s); } catch (e) {}
        var hit = ['monospace', 'serif', 'sans-serif'].some(function (b) { return w('"LF' + i + '",' + b) !== w(b); });
        if (hit) out.push(names[i]);
      }
      var vis = []; document.fonts.forEach(function (f) { vis.push(f.family); });
      var it = []; for (var f of document.fonts) it.push(f.family);
      var ent = Array.from(document.fonts.entries()).length, sz = document.fonts.size;
      return JSON.stringify({loadedLocal: out, forEach: vis.length, iter: it.length, entries: ent, size: sz,
        forEachFamilies: vis.slice(0, 5)});
    })(%s)""" % json.dumps(names)
    promise("ff", code)
    x = yield from result("ff")
    out["font_face_local"] = {"tested": len(names), "result": json.loads(x) if x else None}
    # a dedicated worker, same names
    wcode = """new Promise(function (res) { var w = new Worker('/w.js?' + Date.now()); w.onmessage = function (e) { res(JSON.stringify(e.data)); };
      w.onerror = function (e) { res(JSON.stringify('ERR ' + e.message)); }; w.postMessage(%s); })"""
    allnames = sorted(set(A) | set(B) | set(C))
    promise("wk", wcode % json.dumps(allnames))
    x = yield from result("wk")
    out["worker"] = {"tested": len(allnames), "findable": json.loads(x) if x else None}
    # the page's own measurement over the same names, for comparison with the worker
    r = js(fontcheck.DETECT % json.dumps(allnames)); yield from wait(r)
    out["page_all"] = r.get("x")
'''


@pytest.mark.parametrize("level", ["strict", "maximum"])
def test_protection(run_ike, server, level):
    from ike import fontcheck
    A = fontcheck.masked_names()
    B = system_families()
    C = sorted(json.load(open(ROOT / "docs/review/fontmask-names/mapC.json")))
    locals_ = [n for n in A[:0]] + sorted(set(C[:20]) | {n for n in B if n.split()[-1] in
               ("Light", "Medium", "Thin", "Black", "SemiBold", "ExtraBold", "ExtraLight", "Condensed")}
               | {"Noto Sans CJK JP Light", "Noto Serif Thai", "Noto Sans Thai", "DejaVu Sans", "Noto Sans", "Noto Color Emoji"})
    script = "URL = %r\nA = %r\nB = %r\nC = %r\nLOCALS = %r\n" % ("http://127.0.0.1:%d/" % server, A, B, C, locals_) + STEPS
    out = run_ike(script, settings={"shield_level": level}, timeout=900)
    out["variant"] = os.environ.get("FONTX_VARIANT") or "base"
    out["level"] = level
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / ("%s-%s.json" % (out["variant"], level))).write_text(json.dumps(out, indent=1))
    assert out.get("masks") is not None, out
