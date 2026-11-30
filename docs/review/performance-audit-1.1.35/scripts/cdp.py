"""Tiny CDP helper (remote debugging of QtWebEngine apps / Chromium)."""
import json, urllib.request, time, websocket, os
os.environ["no_proxy"] = os.environ.get("no_proxy", "") + ",127.0.0.1"
def targets(port):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return json.loads(op.open("http://127.0.0.1:%d/json" % port, timeout=5).read())
class Page:
    def __init__(self, port, match=None, timeout=60):
        t0 = time.time()
        while True:
            try:
                ts = [t for t in targets(port) if t.get("type") == "page" and (match is None or match in t.get("url", ""))]
                if ts:
                    break
            except Exception:
                pass
            if time.time() - t0 > timeout:
                raise RuntimeError("no page target")
            time.sleep(1)
        self.ws = websocket.create_connection(ts[0]["webSocketDebuggerUrl"], timeout=120, suppress_origin=True)
        self.id = 0
    def call(self, method, **params):
        self.id += 1
        self.ws.send(json.dumps({"id": self.id, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.id:
                return m.get("result", m.get("error"))
    def eval(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True)
        return (r or {}).get("result", {}).get("value")
