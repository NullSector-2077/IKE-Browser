"""Study (not part of the suite): what the typed-text listener (ike/tabmemory.py,
TYPED_JS) costs a page: 200,000 input events dispatched by a script (the
listener returns at once for them: not trusted), and 300 frames made and
removed. Run in this copy and in 1.1.36's (IKE_TEST_APP), alternated.
  cp .../study_listener_cost.py tests/_study_listener.py
  python -m pytest -q -s -p no:cacheprovider tests/_study_listener.py"""
import http.server
import json
import threading

import pytest

PAGE = b"""<!doctype html><title>bench</title><input id=t><script>
function bench(){
  var t = document.getElementById('t'), r = {};
  var t0 = performance.now();
  for (var i = 0; i < 200000; i++) t.dispatchEvent(new InputEvent('input', {bubbles: true, composed: true}));
  r.events_ms = performance.now() - t0;
  t0 = performance.now();
  for (var j = 0; j < 300; j++) { var f = document.createElement('iframe'); document.body.appendChild(f);
    f.contentDocument.body.textContent = 'x'; f.remove(); }
  r.frames_ms = performance.now() - t0;
  return r;
}
</script>"""


@pytest.fixture
def server():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(PAGE)))
            self.end_headers()
            self.wfile.write(PAGE)

        def log_message(self, *a):
            pass
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=h.serve_forever, daemon=True).start()
    yield h.server_address[1]
    h.shutdown()


def test_cost(run_ike, server):
    out = run_ike("""
        import json
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            v = win.add_tab("http://127.0.0.1:%(p)d/")
            yield 2500
            runs = []
            for _ in range(7):
                box = {}
                v.page().runJavaScript("JSON.stringify(bench())", 0, lambda r: box.setdefault("r", r))
                while "r" not in box:
                    yield 50
                runs.append(json.loads(box["r"]))
                yield 300
            out["runs"] = runs
    """ % {"p": server}, timeout=180)
    ev = sorted(r["events_ms"] for r in out["runs"])
    fr = sorted(r["frames_ms"] for r in out["runs"])
    print("LISTENER", json.dumps({"events_ms_median": ev[3], "events": ev, "frames_ms_median": fr[3], "frames": fr}))
