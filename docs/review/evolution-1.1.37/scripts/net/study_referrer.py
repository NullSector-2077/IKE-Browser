"""Study (not part of the suite): what another site learns of the page a link
came from, when the page asks for the full address (Referrer-Policy:
unsafe-url): the Referer header of the navigation and of a sub-resource, and
document.referrer. I.K.E. as it is, and with Chromium's
CapReferrerToOriginOnCrossOrigin.
  cp .../study_referrer.py tests/_study_ref.py; python -m pytest -q -s -p no:cacheprovider tests/_study_ref.py"""
import http.server
import json
import threading

import pytest

LOG = []


@pytest.fixture
def server():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            LOG.append({"host": host, "path": self.path, "referer": self.headers.get("Referer")})
            port = self.server.server_address[1]
            if self.path.startswith("/secret/page"):
                body = ("<!doctype html><meta name=referrer content=unsafe-url><title>a</title>"
                        "<img src='http://b.test:%d/pixel.png'>"
                        "<script>setTimeout(function(){location.href='http://b.test:%d/land'},800)</script>" % (port, port))
            elif self.path.startswith("/land"):
                body = ("<!doctype html><title>land</title><script>document.title='ref:'+document.referrer</script>")
            else:
                body = ""
            b = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=h.serve_forever, daemon=True).start()
    yield h.server_address[1]
    h.shutdown()


@pytest.mark.parametrize("feature", [False, True])
@pytest.mark.parametrize("level", ["balanced", "maximum"])
def test_referrer(run_ike, server, level, feature):
    LOG.clear()
    flags = "--no-sandbox \"--host-resolver-rules=MAP *.test 127.0.0.1\""
    if feature:
        flags += " --enable-features=CapReferrerToOriginOnCrossOrigin"
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 300
            v = ike.windows[0].add_tab("http://a.test:%(p)d/secret/page?token=42")
            for _ in range(100):
                if v.title().startswith("ref:"):
                    break
                yield 100
            out["title"] = v.title()
    """ % {"p": server}, settings={"shield_level": level, "https_only": False},
        env={"QTWEBENGINE_CHROMIUM_FLAGS": flags, "http_proxy": "", "HTTP_PROXY": "", "no_proxy": "*"})
    got = {r["path"].split("?")[0]: r["referer"] for r in LOG if r["host"] == "b.test"}
    print("REFERRER", level, "cap" if feature else "as-is", json.dumps({"pixel": got.get("/pixel.png"),
          "navigation": got.get("/land"), "document.referrer": out["title"][4:]}))
