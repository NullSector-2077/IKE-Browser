#!/usr/bin/env python3
"""HTTPS server for the storage-partitioning study: every *.test name on one
port, a certificate of a throw-away local CA, and a log of what the pages
report and of every request (path, host, Cookie header, client port, TLS
session reuse). Usage: server.py CERTDIR PORT LOGFILE"""
import http.server
import json
import ssl
import sys
import threading
import urllib.parse

CERTDIR, PORT, LOG = sys.argv[1], int(sys.argv[2]), sys.argv[3]
lock = threading.Lock()
hits = {}


def log(entry):
    with lock, open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


FRAME = r"""<!doctype html><meta charset=utf-8><title>t</title><script>
var q = new URLSearchParams(location.search), phase = q.get('phase'), tag = q.get('tag');
var R = {phase: phase, tag: tag, where: location.host, top: (function(){try{return top.location.host}catch(e){return 'x-origin'}})()};
function report(){ return fetch('/report', {method:'POST', body: JSON.stringify(R)}); }
function idb(write){ return new Promise(function(res){ try {
  var r = indexedDB.open('db', 1);
  r.onupgradeneeded = function(){ r.result.createObjectStore('s'); };
  r.onsuccess = function(){ var db = r.result, tx = db.transaction('s', write ? 'readwrite' : 'readonly'), s = tx.objectStore('s');
    if (write) { s.put(tag, 'k'); tx.oncomplete = function(){ res('written'); }; }
    else { var g = s.get('k'); g.onsuccess = function(){ res(g.result === undefined ? null : g.result); }; g.onerror = function(){ res('err'); }; } };
  r.onerror = function(){ res('error:' + r.error); };
} catch (e) { res('throw:' + e.name); } }); }
async function run(){
  R.cookie = document.cookie;
  R.sa_api = 'requestStorageAccess' in document;
  try { R.has_sa = document.hasStorageAccess ? await document.hasStorageAccess() : null; } catch (e) { R.has_sa = 'err'; }
  try { R.ls = localStorage.getItem('k'); } catch (e) { R.ls = 'throw:' + e.name; }
  R.idb = await idb(false);
  try { var c = await caches.open('c'); var m = await c.match('/x'); R.cache = m ? await m.text() : null; } catch (e) { R.cache = 'throw:' + e.name; }
  try { var regs = await navigator.serviceWorker.getRegistrations(); R.sw = regs.length; } catch (e) { R.sw = 'throw:' + e.name; }
  try { var r = await fetch('/cached.js?v=1'); R.cached_body = (await r.text()).trim(); } catch (e) { R.cached_body = 'throw'; }
  if (phase === 'write') {
    document.cookie = 'tp=' + tag + '; SameSite=None; Secure; Max-Age=3600; Path=/';
    document.cookie = 'chips=' + tag + '; SameSite=None; Secure; Partitioned; Max-Age=3600; Path=/';
    try { localStorage.setItem('k', tag); } catch (e) {}
    await idb(true);
    try { var c2 = await caches.open('c'); await c2.put('/x', new Response(tag)); } catch (e) {}
    try { await navigator.serviceWorker.register('/sw.js'); } catch (e) { R.sw_reg = 'throw:' + e.name; }
    R.cookie_after = document.cookie;
  }
  // live channels: listen 6 s for a message from the other tab's frame
  R.bc = null; R.shw = null;
  try { var bc = new BroadcastChannel('ike'); bc.onmessage = function(e){ R.bc = e.data; }; bc.postMessage(tag); } catch (e) { R.bc = 'throw:' + e.name; }
  try { var w = new SharedWorker('/shw.js'); w.port.onmessage = function(e){ R.shw = e.data; }; w.port.start(); w.port.postMessage(tag); } catch (e) { R.shw = 'throw:' + e.name; }
  await new Promise(function(r){ setTimeout(r, 6000); });
  await report();
}
run();
</script>"""

SHW = """var seen = []; onconnect = function (e) { var p = e.ports[0]; p.onmessage = function (m) {
  seen.push(m.data); p.postMessage(seen.join(',')); }; };"""
SW = "self.addEventListener('install', function () { self.skipWaiting(); });"


def top(name, frame_query):
    return ("<!doctype html><meta charset=utf-8><title>%s</title><h1>%s</h1>"
            "<iframe src='https://t.test:%d/frame.html?%s' width=400 height=200></iframe>"
            % (name, name, PORT, frame_query))


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, body, kind="text/html", extra=()):
        b = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(b)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        host = (self.headers.get("Host") or "").split(":")[0]
        try:
            reused = self.connection.session_reused
        except Exception:
            reused = None
        log({"req": u.path, "q": u.query, "host": host, "cookie": self.headers.get("Cookie"),
             "port": self.client_address[1], "tls_reused": reused,
             "referer": self.headers.get("Referer"), "sec_fetch_site": self.headers.get("Sec-Fetch-Site")})
        q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == "/frame.html":
            return self._send(FRAME)
        if u.path == "/top.html":
            return self._send(top(host, u.query))
        if u.path == "/cached.js":
            with lock:
                hits[host] = hits.get(host, 0) + 1
                n = sum(hits.values())
            return self._send("var CACHED = 'fetch number %d'; // fetch number %d" % (n, n), "text/javascript",
                              [("Cache-Control", "public, max-age=3600"), ("ETag", '"e1"')])
        if u.path == "/cachetop.html":        # a top-level page that loads the third party's script itself
            return self._send("<!doctype html><title>%s</title><script src='https://t.test:%d/cached.js?v=%s'></script>"
                              "<script>fetch('/report',{method:'POST',body:JSON.stringify({tag:%r,phase:'cache',"
                              "body:typeof CACHED==='undefined'?null:CACHED})})</script>"
                              % (host, PORT, q.get("v", "2"), q.get("tag", host)))
        if u.path == "/shw.js":
            return self._send(SHW, "text/javascript")
        if u.path == "/sw.js":
            return self._send(SW, "text/javascript")
        if u.path == "/first.html":           # the third party visited as a site of its own
            return self._send(FRAME.replace("var q = new URLSearchParams(location.search)",
                                            "var q = new URLSearchParams('phase=read&tag=' + %r)" % q.get("tag", "first")))
        return self._send("<!doctype html><title>%s</title>%s" % (host, host))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n).decode("utf-8", "replace")
        try:
            log({"report": json.loads(data)})
        except ValueError:
            log({"report_raw": data})
        self._send("ok", "text/plain")

    def log_message(self, *a):
        pass


ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(CERTDIR + "/server.crt", CERTDIR + "/server.key")
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
httpd.serve_forever()
