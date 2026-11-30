"""Same tour for falkon/minimal/chromium via CDP. usage: site_tour_ext.py BROWSER OUT [N]"""
import sys, time, json, subprocess, os
sys.path.insert(0, "/opt/audit/bin")
import cdp, pagejs
b, out = sys.argv[1], sys.argv[2]
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 999
sites = [l.split() for l in open(os.environ.get("SITES", "/opt/audit/sites.txt")) if l.strip() and not l.startswith("#")][:lim]
args = ["python3", "/opt/audit/bin/bench.py", b, out, "--urls", "about:blank", "--settle", str(40 * len(sites) + 300), "--timeline", "1",
        "--env", "QTWEBENGINE_REMOTE_DEBUGGING=127.0.0.1:9333"]
if b == "chromium":
    os.environ["CHROME_RDP"] = "--remote-debugging-port=9333"
    args = ["python3", "/opt/audit/bin/bench.py", b, out, "--urls", "about:blank", "--settle", str(40 * len(sites) + 300), "--timeline", "1"]
p = subprocess.Popen(args)
time.sleep(12)
def connect():
    pg = cdp.Page(9333, timeout=60)
    pg.ws.settimeout(20)
    pg.call("Page.enable")
    return pg
page = connect()
P, S = [], []
def safe(fn, *a, **k):
    global page
    for attempt in range(3):
        try:
            return fn(page, *a, **k)
        except Exception:
            time.sleep(1)
            try:
                page = connect()
            except Exception:
                pass
    return None
for cat, url in sites:
    t = time.time()
    safe(lambda pg: pg.call("Page.navigate", url=url))
    waited = 0
    while waited < 25:
        time.sleep(0.25); waited += 0.25
        if waited > 1 and safe(lambda pg: pg.eval("document.readyState")) == "complete":
            break
    tl = time.time()
    time.sleep(6)
    P.append([url, t, time.time()])
    info = safe(lambda pg: pg.eval(pagejs.INFO))
    safe(lambda pg: pg.eval(pagejs.SCROLL_START))
    time.sleep(3.8)
    sc = safe(lambda pg: pg.eval(pagejs.SCROLL_READ))
    time.sleep(0.3)
    S.append({"cat": cat, "url": url, "load_wait_s": round(tl - t, 2), "info": info, "scroll": sc})
json.dump({"phases": P, "sites": S}, open(out + ".hook.json", "w"), indent=1)
subprocess.run(["pkill", "-USR1", "-f", "bench.py %s %s" % (b, out)])
p.wait()
print("done", b)
