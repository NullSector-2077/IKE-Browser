import os
import subprocess
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

os.environ["CHROME_RDP"] = "--remote-debugging-port=9333"
os.environ["CHROME_OZONE"] = "--ozone-platform=x11"
p = subprocess.Popen(["python3", "/opt/audit/bin/bench.py", "chromium", "/tmp/c2.json", "--settle", "300", "--urls",
                      "http://127.0.0.1:8000/speedometer/index.html?startAutomatically=true&tag=dbg2"])
pg = cdp.Page(9333, match="speedometer", timeout=60)
for i in range(6):
    time.sleep(20)
    print(i, pg.eval("JSON.stringify([document.visibilityState, document.hasFocus(), (document.querySelector('#result-number')||{}).textContent, (document.querySelector('.progress-completed, #progress-completed, progress')||{}).value, location.hash, document.title])"), flush=True)
    if pg.eval("(document.querySelector('#result-number')||{}).textContent"):
        break
subprocess.run(["pkill", "-USR1", "-f", "bench.py chromium /tmp/c2"])
p.wait()
