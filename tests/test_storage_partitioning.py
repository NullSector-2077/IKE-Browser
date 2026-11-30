"""I.K.E. Storage Protection (1.1.37): the HTTP cache is kept apart for each
site the user visits, at every protection level.

Qt WebEngine 6.140 leaves Chromium's cache partitioning off (Chrome turns it
on from its servers' configuration, which Qt has not): measured before
1.1.37, a script of a third party cached under one site was served from the
cache under another, so a tracker could keep an identifier there
(docs/review/evolution-1.1.37/REPORT.md, "Storage Protection").

Three names point to the same local server through the engine's resolver
rules: a.test and b.test are two sites, t.test the third party. Each site's
page loads t.test's script, which says how many times the server sent it."""

import http.server
import threading

import pytest


@pytest.fixture
def server():
    count = {"n": 0}
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/t.js"):
                with lock:
                    count["n"] += 1
                    n = count["n"]
                body = ("var SENT = %d;" % n).encode()
                kind, extra = "text/javascript", [("Cache-Control", "public, max-age=3600")]
            else:
                port = self.server.server_address[1]
                body = ("<!doctype html><title>page</title><script src='http://t.test:%d/t.js'></script>"
                        "<script>document.title = 'sent ' + (typeof SENT === 'undefined' ? '?' : SENT)</script>"
                        % port).encode()
                kind, extra = "text/html", []
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd.server_address[1], count
    httpd.shutdown()


@pytest.mark.parametrize("level", ["off", "balanced"])
def test_http_cache_is_kept_apart_for_each_site(run_ike, server, level):
    port, count = server
    env = {"QTWEBENGINE_CHROMIUM_FLAGS": '--no-sandbox "--host-resolver-rules=MAP *.test 127.0.0.1"',
           "http_proxy": "", "HTTP_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            titles = {}
            for name in ("a", "b", "a2"):
                host = name[0] + ".test"
                v = win.add_tab("http://%%s:%(p)d/page?%%s" %% (host, name))
                for _ in range(150):
                    if v.title().startswith("sent "):
                        break
                    yield 50
                titles[name] = v.title()
                yield 300
            out["titles"] = titles
    """ % {"p": port}, settings={"shield_level": level, "https_only": False}, env=env)   # plain http pages here
    # b.test got its own copy; a.test's second page used a.test's cached copy
    assert out["titles"] == {"a": "sent 1", "b": "sent 2", "a2": "sent 1"}, out
    assert count["n"] == 2, count
