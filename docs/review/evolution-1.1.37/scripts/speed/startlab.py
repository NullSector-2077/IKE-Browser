"""Start a browser on /p2/start.html, wait for the page sequence to finish, record launch time.
usage: startlab.py BROWSER TAG RESULTS [--settings JSON] [--app DIR] [--env K=V ...]"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time

ap = argparse.ArgumentParser(); ap.add_argument("browser"); ap.add_argument("tag"); ap.add_argument("results")
ap.add_argument("--settings", default="{}"); ap.add_argument("--app", default="/work/ike"); ap.add_argument("--env", nargs="*", default=[])
ap.add_argument("--port", default="8001"); ap.add_argument("--hook", default=""); ap.add_argument("--timeout", type=float, default=150)
a = ap.parse_args()
home = tempfile.mkdtemp(prefix="sl-", dir="/tmp"); os.chmod(home, 0o755)
env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_CONFIG", "XDG_DATA", "XDG_CACHE", "IKE_"))}
for line in open("/opt/audit/env.sh"):
    if line.startswith("export "):
        k, v = line[7:].strip().split("=", 1); env[k] = v.strip('"')
env.update({"HOME": home, "XDG_CONFIG_HOME": home + "/.config", "XDG_DATA_HOME": home + "/.local/share", "XDG_CACHE_HOME": home + "/.cache"})
for kv in a.env:
    k, v = kv.split("=", 1); env[k] = v
url = "http://127.0.0.1:%s/p2/start.html?tag=%s&i=0" % (a.port, a.tag)
b = a.browser
if b == "ike":
    shutil.copytree("/opt/audit/profiles/ike-base", home, dirs_exist_ok=True)
    sp = home + "/.config/ike-browser/settings.json"; s = json.load(open(sp)); s.update(json.loads(a.settings)); json.dump(s, open(sp, "w"))
    env.update({"IKE_NO_SINGLE": "1", "IKE_TEST_NOASK": "1"})
    if a.hook:
        env.update({"IKE_TEST_HOOK": "/usr/share/doc/ike-audit-harness.py", "IKE_TEST_SCRIPT": a.hook, "IKE_TEST_OUT": home + "/hook.json"})
    cmd = ["python3", a.app + "/ike_boot.py", url] if not os.environ.get("SAMPLE") else ["python3", "/opt/audit/bin/sampler_boot.py", url]
elif b == "falkon":
    cmd = ["falkon", "--no-remote", url]
elif b in ("chromium", "brave"):
    cmd = [{"chromium": "chromium", "brave": "/opt/browsers/brave/opt/brave.com/brave/brave"}[b], "--user-data-dir=" + home + "/c",
           "--no-first-run", "--no-default-browser-check", "--ozone-platform=x11", "--password-store=basic", url]
subprocess.run(["chown", "-R", "1500:1500", home])
def lines():
    try:
        return [json.loads(l) for l in open(a.results)]
    except FileNotFoundError:
        return []
t0 = time.time()
p = subprocess.Popen(cmd, env=env, cwd=home, stdout=open(home + "/log", "w"), stderr=subprocess.STDOUT, start_new_session=True, user=1500, group=1500, extra_groups=[])
ok = False
while time.time() - t0 < a.timeout:
    time.sleep(0.5)
    if any(r.get("tag") == a.tag and r.get("done") for r in lines()):
        ok = True; break
with open(a.results, "a") as f:
    f.write(json.dumps({"tag": a.tag, "launch": t0, "browser": b, "settings": a.settings, "ok": ok}) + "\n")
try:
    os.killpg(p.pid, signal.SIGTERM); time.sleep(2); os.killpg(p.pid, signal.SIGKILL)
except ProcessLookupError:
    pass
shutil.copy(home + "/log", a.results + "." + a.tag + ".log"); shutil.rmtree(home, ignore_errors=True)
print(a.tag, "ok" if ok else "TIMEOUT")
