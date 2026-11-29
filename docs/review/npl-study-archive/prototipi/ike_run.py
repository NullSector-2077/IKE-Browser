"""Run the installed I.K.E. (1.1.33 package) against the probe. Study material.
Usage: ike_run.py LEVEL OUT.json [loads] [extra-settings-json] [extra-env-json]"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, textwrap
level, outp = sys.argv[1], sys.argv[2]
loads = int(sys.argv[3]) if len(sys.argv) > 3 else 1
extra = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
xenv = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
APP = os.environ.get("IKE_APP", "/usr/lib/ike-browser")
HARNESS = "/home/tester/ike/tests/harness.py"
tmp = tempfile.mkdtemp(prefix="ike-npl-")
home = os.path.join(tmp, "home"); cfg = os.path.join(home, ".config/ike-browser"); data = os.path.join(home, ".local/share/ike-browser")
os.makedirs(cfg); os.makedirs(os.path.join(data, "lists"))
settings = {"lists_version": 4, "last_lists_update": 4102444800, "last_fast_update": 4102444800, "last_darklists_update": 4102444800,
            "chrome_checked": 4102444800, "app_updates": "off", "auto_update": False, "newtab_bg": "", "newtab_bg_118": True,
            "app_updates_1113": True, "shield_level": level}
settings.update(extra)
json.dump(settings, open(os.path.join(cfg, "settings.json"), "w"))
open(os.path.join(data, "lists", hashlib.sha1(b"https://easylist.to/easylist/easylist.txt").hexdigest()[:16] + ".txt"), "w").write("||ads.example.test^\n")
steps = textwrap.dedent(r'''
from PyQt6.QtCore import QUrl
import json, time
LOADS = %d
URL = %r
MODE = %r
POLL = "(function(){var e=document.querySelector('#result-number');return (e&&e.textContent.trim())?JSON.stringify({score:e.textContent.trim()}):''})()" if MODE=="speedometer" else "window.__res || ''"
TMAX = 1500 if MODE=="speedometer" else 150
def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    out["loads"] = []
    for i in range(LOADS):
        done = {}
        view.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        view.load(QUrl(URL))
        while "ok" not in done:
            yield 20
        yield 400
        t0 = time.time()
        if MODE == "speedometer":
            view.page().runJavaScript("window.__res=''; 1", 0, lambda r: None)
        else:
          view.page().runJavaScript("window.__res=''; window.__run().then(function(r){window.__res=JSON.stringify(r)},function(e){window.__res=JSON.stringify('ERR '+e)}); 1", 0, lambda r: None)
        while True:
            res = {}
            view.page().runJavaScript(POLL, 0, lambda r, res=res: res.__setitem__("r", r))
            while "r" not in res:
                yield 20
            if res["r"]:
                out["loads"].append(json.loads(res["r"])); break
            if time.time() - t0 > TMAX:
                out["loads"].append("TIMEOUT"); break
            yield 150
    import os
    r = []
    for pid in os.listdir("/proc"):
        try:
            cl = open("/proc/%%s/cmdline" %% pid, "rb").read().split(b"\0")
            if cl and cl[0].endswith(b"QtWebEngineProcess"):
                st = open("/proc/%%s/status" %% pid).read()
                r.append(" ".join(l.replace("\t", "") for l in st.splitlines() if l.startswith(("Seccomp:", "NoNewPrivs:"))))
        except Exception:
            pass
    out["sandbox"] = sorted(set(r))
''' % (loads, os.environ.get("PROBE_URL", "http://127.0.0.1:8765/probe.html"), os.environ.get("MODE", "probe")))
sf = os.path.join(tmp, "steps.py"); open(sf, "w").write(steps)
of = os.path.join(tmp, "out.json")
env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "IKE_", "LANG", "LC_", "QTWEBENGINE"))}
env.update({"HOME": home, "XDG_CONFIG_HOME": os.path.join(home, ".config"), "XDG_DATA_HOME": os.path.join(home, ".local/share"),
            "XDG_CACHE_HOME": os.path.join(home, ".cache"), "XDG_RUNTIME_DIR": os.path.join(tmp, "run"),
            "LANG": "en_US.UTF-8", "TZ": "Europe/Rome", "IKE_NO_SINGLE": "1", "IKE_TEST_NOASK": "1",
            "IKE_TEST_HOOK": HARNESS, "IKE_TEST_SCRIPT": sf, "IKE_TEST_OUT": of, "DBUS_SESSION_BUS_ADDRESS": "",
            "QTWEBENGINE_CHROMIUM_FLAGS": "--ignore-gpu-blocklist", "PYTHONUTF8": "1"})
env.update(xenv)
os.makedirs(os.path.join(tmp, "run"), mode=0o700)
p = subprocess.run([sys.executable, os.path.join(APP, "ike_boot.py")], cwd=tmp, env=env, capture_output=True, text=True, timeout=int(os.environ.get("RUN_TIMEOUT", "600")))
if not os.path.exists(of):
    print("NO RESULT", p.returncode, p.stderr[-3000:]); sys.exit(1)
o = json.load(open(of)); o["_exit"] = p.returncode
json.dump(o, open(outp, "w"), indent=1)
shutil.rmtree(tmp, ignore_errors=True)
