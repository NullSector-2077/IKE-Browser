"""Speedometer 3.1 in falkon/minimal/chromium via CDP. usage: speedo_ext.py BROWSER OUT"""
import sys, time, json, subprocess, os
sys.path.insert(0, "/opt/audit/bin")
import cdp
b, out = sys.argv[1], sys.argv[2]
url = "http://127.0.0.1:8000/speedometer/index.html?startAutomatically=true"
env = ["QTWEBENGINE_REMOTE_DEBUGGING=127.0.0.1:9333"]
args = ["python3", "/opt/audit/bin/bench.py", b, out + ".bench.json", "--urls", url, "--settle", "1500", "--env"] + env
if b == "chromium":
    os.environ["CHROME_RDP"] = "--remote-debugging-port=9333"
    args = ["python3", "/opt/audit/bin/bench.py", b, out + ".bench.json", "--urls", url, "--settle", "1500"]
p = subprocess.Popen(args)
t0 = time.time()
page = cdp.Page(9333, match="speedometer", timeout=90)
res = None
while time.time() - t0 < 1500:
    time.sleep(5)
    try:
        r = page.eval("(function(){var e=document.querySelector('#result-number');return e&&e.textContent?e.textContent:''})()")
    except Exception as e:
        r = None
    if r:
        res = r
        break
detail = page.eval("(function(){var r=document.querySelector('#results-with-statistics')||document.querySelector('#detailed-results');return r?r.innerText.slice(0,4000):''})()")
json.dump({"browser": b, "score": res, "seconds": round(time.time() - t0, 1), "detail": detail}, open(out, "w"), indent=1)
print(b, res, round(time.time() - t0))
subprocess.run(["pkill", "-USR1", "-f", "bench.py %s %s" % (b, out)])
p.wait()
