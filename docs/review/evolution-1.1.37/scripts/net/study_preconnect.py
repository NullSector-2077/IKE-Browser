"""Study (not part of the suite): does a page's <link rel=preconnect> or
dns-prefetch to a host on the filter lists open a connection to it, though
I.K.E. would block any request there? A logging proxy (logproxy.py, port 8899,
log /tmp/preconnect.jsonl) sees every connection the engine opens.
  cp .../study_preconnect.py tests/_study_pre.py; python -m pytest -q -s -p no:cacheprovider tests/_study_pre.py"""
import http.server
import json
import os
import threading

import pytest

LOG = "/tmp/preconnect.jsonl"
PAGE = b"""<!doctype html><title>hints</title>
<link rel=preconnect href="https://securepubads.g.doubleclick.net">
<link rel=preconnect href="https://www.google-analytics.com" crossorigin>
<link rel=dns-prefetch href="https://connect.facebook.net">
<link rel=preload as=script href="https://static.chartbeat.com/js/chartbeat.js">
<p>hints only</p>"""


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


@pytest.mark.parametrize("level", ["off", "balanced", "maximum"])
def test_hints(run_ike, server, level):
    open(LOG, "w").close()
    p = "http://127.0.0.1:8899"
    run_ike("""
        def steps(ike, qapp, out):
            yield 300
            ike.windows[0].add_tab("http://localhost:%(port)d/")
            yield 6000
    """ % {"port": server}, settings={"shield_level": level},
        env={"https_proxy": p, "HTTPS_PROXY": p, "no_proxy": "localhost,127.0.0.1", "NO_PROXY": "localhost,127.0.0.1",
             "QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox --proxy-server=" + p + " --proxy-bypass-list=<-loopback>;localhost"})
    hosts = sorted({json.loads(x)["host"] for x in open(LOG)})
    print("HINTS", level, json.dumps(hosts))
