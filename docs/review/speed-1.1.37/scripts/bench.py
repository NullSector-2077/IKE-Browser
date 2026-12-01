"""Launch a browser with fresh profile + URLs, sample memory/CPU of its process tree.
usage: bench.py BROWSER OUT.json [--urls ...] [--settle S] [--idle S] [--settings JSON] [--hook FILE] [--template DIR] [--env K=V ...]
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, "/opt/audit/bin")
import procmem

ap = argparse.ArgumentParser()
ap.add_argument("browser")
ap.add_argument("out")
ap.add_argument("--urls", nargs="*", default=[])
ap.add_argument("--settle", type=float, default=20)
ap.add_argument("--idle", type=float, default=0)
ap.add_argument("--samples", type=int, default=1)
ap.add_argument("--settings", default="{}")
ap.add_argument("--hook", default="")
ap.add_argument("--template", default="")
ap.add_argument("--app", default="/usr/lib/ike-browser")
ap.add_argument("--env", nargs="*", default=[])
ap.add_argument("--timeline", type=float, default=0, help="sample every N s during settle")
a = ap.parse_args()
a.out = os.path.abspath(a.out)

home = tempfile.mkdtemp(prefix="bh-", dir="/tmp")
os.chmod(home, 0o755)
env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_CONFIG", "XDG_DATA", "XDG_CACHE", "IKE_"))}
for line in open("/opt/audit/env.sh"):
    if line.startswith("export "):
        k, v = line[7:].strip().split("=", 1)
        env[k] = v.strip('"')
env.update({"HOME": home, "XDG_CONFIG_HOME": home + "/.config", "XDG_DATA_HOME": home + "/.local/share",
            "XDG_CACHE_HOME": home + "/.cache"})
os.makedirs(home + "/.pki", exist_ok=True)
shutil.copytree("/home/tester/.pki/nssdb", home + "/.pki/nssdb")
for kv in a.env:
    k, v = kv.split("=", 1)
    env[k] = v

b = a.browser
if b == "ike":
    tpl = a.template or "/opt/audit/profiles/ike-base"
    shutil.copytree(tpl, home, dirs_exist_ok=True)
    sp = home + "/.config/ike-browser/settings.json"
    s = json.load(open(sp))
    s.update(json.loads(a.settings))
    json.dump(s, open(sp, "w"))
    env.update({"IKE_NO_SINGLE": "1", "IKE_TEST_NOASK": "1"})
    if a.hook:
        env.update({"IKE_TEST_HOOK": "/usr/share/doc/ike-audit-harness.py", "IKE_TEST_SCRIPT": a.hook,
                    "IKE_TEST_OUT": a.out + ".hook.json"})
    cmd = ["python3", a.app + "/ike_boot.py"] + a.urls
elif b == "falkon":
    if a.template:
        shutil.copytree(a.template, home, dirs_exist_ok=True)
    cmd = ["falkon", "--no-remote"] + a.urls
elif b == "minimal":
    if a.hook:
        env.update({"IKE_TEST_SCRIPT": a.hook, "IKE_TEST_OUT": a.out + ".hook.json"})
        cmd = ["python3", "/opt/audit/bin/minimal_load.py"]
    else:
        cmd = ["python3", "/opt/audit/bin/minimal_browser.py"] + a.urls
elif b in ("chromium", "brave"):
    cmd = [{"chromium": "chromium", "brave": "/opt/browsers/brave/opt/brave.com/brave/brave"}[b], "--user-data-dir=" + home + "/chromium", "--no-first-run", "--no-default-browser-check",
           os.environ.get("CHROME_OZONE", "--ozone-platform=wayland"), "--password-store=basic", "--start-maximized"] + ([os.environ["CHROME_RDP"]] if os.environ.get("CHROME_RDP") else []) + (["--proxy-server=http://" + os.environ["BENCH_PROXY"]] if os.environ.get("BENCH_PROXY") else []) + a.urls
elif b in ("firefox", "librewolf", "mullvad", "tor"):
    prof = home + "/ff"
    os.makedirs(prof)
    prefs = [
        ("browser.shell.checkDefaultBrowser", "false"), ("datareporting.policy.dataSubmissionEnabled", "false"),
        ("toolkit.telemetry.reportingpolicy.firstRun", "false"), ("browser.aboutwelcome.enabled", "false"),
        ("browser.startup.homepage_override.mstone", '"ignore"'), ("trailhead.firstrun.didSeeAboutWelcome", "true"),
        ("app.normandy.enabled", "false"), ("browser.newtabpage.enabled", "false")]
    if b in ("mullvad", "tor"):   # the local test pages are plain http: HTTPS-Only mode (their default) off here
        prefs += [("dom.security.https_only_mode", "false"), ("dom.security.https_only_mode_pbm", "false"),
                  ("browser.privatebrowsing.autostart", "false")]
    if b == "tor":       # the browser without the Tor network (its cost is apart): no Tor, no proxy
        prefs += [("extensions.torlauncher.start_tor", "false"), ("network.proxy.type", "0"),
                  ("network.proxy.socks_remote_dns", "false"), ("torbrowser.settings.quickstart.enabled", "true"),
                  ("extensions.torbutton.use_nontor_proxy", "true"), ("network.proxy.allow_hijacking_localhost", "false")]
    if os.environ.get("BENCH_PROXY"):        # through the logging proxy (study of the requests)
        h, _, pt = os.environ["BENCH_PROXY"].rpartition(":")
        prefs += [("network.proxy.type", "1"), ("network.proxy.http", '"%s"' % h), ("network.proxy.http_port", pt),
                  ("network.proxy.ssl", '"%s"' % h), ("network.proxy.ssl_port", pt),
                  ("network.proxy.allow_hijacking_localhost", "false")]
    open(prof + "/user.js", "w").write("\n".join('user_pref("%s", %s);' % kv for kv in prefs) + "\n")
    for f in ("cert9.db", "key4.db"):          # the container proxy's CA (its TLS is re-terminated)
        if os.path.exists("/home/tester/.pki/nssdb/" + f):
            shutil.copy("/home/tester/.pki/nssdb/" + f, prof + "/" + f)
    binary = {"firefox": os.environ.get("FIREFOX_BIN", "firefox"),
              "librewolf": "/opt/browsers/librewolf/librewolf/librewolf",
              "mullvad": "/opt/browsers/mullvad/mullvad-browser/Browser/mullvadbrowser",
              "tor": "/opt/browsers/tor/tor-browser/Browser/firefox.real"}[b]
    cmd = [binary, "--profile", prof, "--no-remote"] + a.urls
else:
    raise SystemExit("unknown browser")

if os.environ.get("BENCH_PROXY") and b in ("ike", "falkon", "minimal"):
    env["QTWEBENGINE_CHROMIUM_FLAGS"] = (env.get("QTWEBENGINE_CHROMIUM_FLAGS", "") + " --proxy-server=http://" + os.environ["BENCH_PROXY"]).strip()
    env["https_proxy"] = env["HTTPS_PROXY"] = "http://" + os.environ["BENCH_PROXY"]
if os.environ.get("WRAP"):
    cmd = os.environ["WRAP"].split() + cmd
log = open(a.out + ".log", "w")
t0 = time.time()
subprocess.run(["chown", "-R", "1500:1500", home])
p = subprocess.Popen(cmd, env=env, cwd=home, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, user=1500, group=1500, extra_groups=[])
res = {"browser": b, "urls": a.urls, "settings": json.loads(a.settings), "env": a.env, "cmd": cmd, "timeline": []}
peak = 0
end = t0 + a.settle
_stop = []
_lastcpu = {}; _dead = {}; _deadctx = [0]
signal.signal(signal.SIGTERM, lambda *x: _stop.append(1))
signal.signal(signal.SIGUSR1, lambda *x: _stop.append(1))
_donef = os.environ.get("DONE_FILE")
while time.time() < end and p.poll() is None and not _stop and not (_donef and os.path.exists(_donef)):
    time.sleep(a.timeline or 1)
    if a.timeline and os.environ.get("TL_LITE"):
        s = procmem.snapshot(p.pid, with_mem=False)
        sm = procmem.summarize(s)
        res["timeline"].append({"t": round(time.time() - t0, 2), "abs": time.time(), "cpu_s": sm["total"].get("cpu_s", 0),
                                "ctx": sm["total"].get("ctx_vol", 0) + sm["total"].get("ctx_invol", 0), "nproc": sm["total"]["nproc"],
                                "kinds": {k: [0, round(v.get("cpu_s", 0), 2), v.get("n", 0)] for k, v in sm["by_kind"].items()}})
    elif a.timeline:
        s = procmem.snapshot(p.pid)
        sm = procmem.summarize(s)
        _alive = {r["pid"]: (r["kind"].split(":")[0], r["cpu_s"], r.get("ctx_vol", 0) + r.get("ctx_invol", 0)) for r in s["procs"]}
        for _pid, _v in list(_lastcpu.items()):
            if _pid not in _alive:
                _dead[_v[0]] = _dead.get(_v[0], 0) + _v[1]; _deadctx[0] += _v[2]; del _lastcpu[_pid]
        _lastcpu.update(_alive)
        sm["total"]["cpu_s"] = sm["total"].get("cpu_s", 0) + sum(_dead.values())
        sm["total"]["ctx_vol"] = sm["total"].get("ctx_vol", 0) + _deadctx[0]
        for _k, _c in _dead.items():
            sm["by_kind"].setdefault(_k, {})["cpu_s"] = sm["by_kind"].get(_k, {}).get("cpu_s", 0) + _c
        peak = max(peak, sm["total"].get("pss", 0))
        res["timeline"].append({"t": round(time.time() - t0, 2), "abs": time.time(), "pss": sm["total"].get("pss", 0), "cpu_s": sm["total"].get("cpu_s", 0),
                                "ctx": sm["total"].get("ctx_vol", 0) + sm["total"].get("ctx_invol", 0), "nproc": sm["total"]["nproc"],
                                "kinds": {k: [round(v.get("pss", 0) / 1024, 1), round(v.get("cpu_s", 0), 2), v.get("n", 0)] for k, v in sm["by_kind"].items()}})
snaps = []
for i in range(a.samples):
    s = procmem.snapshot(p.pid)
    snaps.append(s)
    if i < a.samples - 1:
        time.sleep(2)
res["snap"] = snaps[-1]
res["summary"] = procmem.summarize(snaps[-1])
res["summaries"] = [procmem.summarize(s)["total"] for s in snaps]
res["peak_pss_timeline"] = peak
res["startup_cpu"] = res["summary"]["total"].get("cpu_s")
if a.idle:
    s0 = procmem.snapshot(p.pid, with_mem=False)
    time.sleep(a.idle)
    s1 = procmem.snapshot(p.pid, with_mem=False)
    res["idle"] = procmem.delta(s0, s1)
    s2 = procmem.snapshot(p.pid)
    res["after_idle"] = procmem.summarize(s2)
res["alive"] = p.poll() is None
if os.environ.get("GDBPROBE"):
    import re
    main = p.pid
    pre = procmem.smaps(main)
    g = subprocess.run(["gdb", "-p", str(main), "-batch", "-ex", "call (void)malloc_stats()", "-ex", "call (int)malloc_trim(0)", "-ex", "detach"],
                       capture_output=True, text=True, timeout=120)
    time.sleep(1)
    post = procmem.smaps(main)
    res["gdbprobe"] = {"pre": pre, "post": post, "trim_saved_pss_MB": round((pre["pss"] - post["pss"]) / 1024, 1)}
    log.flush()
    txt = open(a.out + ".log").read()
    tot = re.findall(r"Total \(incl. mmap\):\s+system bytes\s+=\s+(\d+)\s+in use bytes\s+=\s+(\d+)", txt)
    if tot:
        res["gdbprobe"]["malloc_total_system_MB"] = round(int(tot[-1][0]) / 2**20, 1)
        res["gdbprobe"]["malloc_total_inuse_MB"] = round(int(tot[-1][1]) / 2**20, 1)
    res["gdbprobe"]["arenas"] = len(re.findall(r"^Arena \d+:", txt, re.M))
    print("gdbprobe", res["gdbprobe"]["trim_saved_pss_MB"], res["gdbprobe"].get("malloc_total_system_MB"), res["gdbprobe"].get("malloc_total_inuse_MB"), res["gdbprobe"]["arenas"])
if os.environ.get("SMAPS"):
    res["smaps_main"] = procmem.smaps_groups(p.pid)
    res["smaps_renderers"] = {str(r["pid"]): procmem.smaps_groups(r["pid"], 15) for r in res["snap"]["procs"] if r["kind"] == "renderer"}
if a.hook:
    # let the hook finish if it controls the run
    try:
        p.wait(timeout=float(os.environ.get("HOOK_WAIT", "0")) or 0.01)
    except subprocess.TimeoutExpired:
        pass
try:
    os.killpg(p.pid, signal.SIGTERM)
    p.wait(timeout=15)
except Exception:
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        pass
time.sleep(1)
subprocess.run(["pkill", "-9", "-f", home], stderr=subprocess.DEVNULL)
json.dump(res, open(a.out, "w"), indent=1)
shutil.rmtree(home, ignore_errors=True)
t = res["summary"]["total"]
print("%-9s pss=%6.1fMB uss=%6.1fMB rss=%6.1fMB nproc=%d threads=%d cpu=%.1fs %s" % (
    b, t.get("pss", 0) / 1024, t.get("uss", 0) / 1024, t.get("rss", 0) / 1024, t["nproc"], t.get("threads", 0), t.get("cpu_s", 0),
    ("idle %.2f%% wake/s %.0f" % (res["idle"]["cpu_pct"], res["idle"]["wakeups_per_s"])) if a.idle else ""))
for k, v in sorted(res["summary"]["by_kind"].items()):
    print("   %-14s n=%d pss=%6.1f uss=%6.1f" % (k, v.get("n", 0), v.get("pss", 0) / 1024, v.get("uss", 0) / 1024))
