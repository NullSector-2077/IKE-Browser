"""The search theme's cost (1.1.40, searchtheme.py): the same pages with the theme
off and on, light and dark (the Dark Engine). Not part of the automatic tests.

    python3 tests/measure_search_theme.py [--runs N] [--json FILE]

Local pages only (never a real site): a results page as big as a real one (100
results with their links, a sidebar and an image grid of 60) under an engine's
name, and the same page under another site's name, over https from a server of
this script (the names mapped to it, a certificate of its own). Each mode starts
a fresh browser; the loads alternate between the two pages.

    load_ms / other_ms     median load of the engine's page / of the other site's page
    cpu_ms                 processor time of every process per load (median of runs)
    pss_mb                 memory of every process after the loads (PSS)
    idle_cpu_pct           processor use at rest afterwards, share of one core
"""

import argparse
import json
import os
import shutil
import ssl
import statistics
import subprocess
import sys
import tempfile
import textwrap
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = Path(os.environ.get("IKE_TEST_APP") or ROOT)
sys.path.insert(0, str(ROOT / "tests"))
HOSTS = ("www.startpage.com", "www.example.test")


def results_page():
    out = ["<!doctype html><html><head><title>kde plasma - Startpage</title><style>"
           "body{font:14px sans-serif;margin:0;background:#fff;color:#202945}"
           "header{background:#fff;border-bottom:1px solid #dee0f7;padding:16px}"
           ".search-form-container{background:#fff;border:1px solid #ebecf7;border-radius:24px;height:40px;width:600px}"
           "main{display:flex}.w-gl{width:640px;padding:0 140px}.result{margin:24px 0}"
           ".result-title{color:#2e39b3;text-decoration:none}.wgl-title{font-size:20px;margin:4px 0}"
           ".description{color:#1e222d}.wgl-display-url{color:#5b627a}#sidebar{width:420px}"
           "#sidebar .result{border:1px solid #dee0f7;border-radius:12px;padding:16px}"
           ".grid{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}"
           ".image-result{background:#fbfbfd;height:90px;border-radius:8px}</style></head><body>"
           "<header><div class='search-form-container'><input name='q' value='kde plasma'></div>"
           "<nav>" + "".join("<button class='header-nav-item-button'><span class='header-nav-item-text'>%s</span></button>" % t
                             for t in ("All", "Images", "Videos", "News", "Maps")) + "</nav></header><main><section class='w-gl'>"]
    for i in range(100):
        out.append("<div class='result'><a class='wgl-display-url' href='https://kde.org/p%d'><span class='link-text'>"
                   "https://kde.org &rsaquo; plasma &rsaquo; %d</span></a><a class='result-title result-link' "
                   "href='https://kde.org/p%d'><h2 class='wgl-title'>Plasma %d - KDE Community</h2></a>"
                   "<p class='description'>The <b>Plasma</b> desktop: simple by default, powerful when needed. "
                   "Result number %d with a snippet as long as a real one usually is, two lines.</p></div>" % (i, i, i, i, i))
    out.append("</section><section id='sidebar'><div class='result'><h3>KDE Plasma</h3><p class='description'>"
               + "A graphical shell. " * 30 + "</p></div><div class='grid'>")
    out.extend("<div class='image-result'></div>" for _ in range(60))
    out.append("</div></section></main></body></html>")
    return "".join(out).encode()


PAGE = results_page()


def serve(tmp):
    from test_search_theme_browser import _certificate

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(PAGE)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(PAGE)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    import test_search_theme_browser as t
    old = t.HOSTS
    t.HOSTS = HOSTS
    try:
        ctx.load_cert_chain(*(str(f) for f in _certificate(tmp)))
    finally:
        t.HOSTS = old
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


STEPS = r'''
import os, time, statistics
from PyQt6.QtCore import QUrl
TICK = os.sysconf("SC_CLK_TCK")
RUNS = %(runs)d

def tree(pid):
    out = [pid]
    try:
        for c in open("/proc/%%d/task/%%d/children" %% (pid, pid)).read().split():
            out += tree(int(c))
    except OSError:
        pass
    return out

def cpu(since=None):
    """Processor time (ms) of every process; with since, what each process still there used since."""
    t = {}
    for p in tree(os.getpid()):
        try:
            f = open("/proc/%%d/stat" %% p).read(); f = f[f.rindex(")") + 2:].split()
            t[p] = (int(f[11]) + int(f[12])) / TICK * 1000
        except OSError:
            pass
    if since is None:
        return t
    return sum(v - since.get(p, 0) for p, v in t.items())

def pss():
    t = 0
    for p in tree(os.getpid()):
        try:
            for line in open("/proc/%%d/smaps_rollup" %% p):
                if line.startswith("Pss:"):
                    t += int(line.split()[1])
        except OSError:
            pass
    return t / 1024

def load(view, url):
    done = {}
    def finished(ok):
        done.setdefault("t", time.perf_counter())
    view.page().loadFinished.connect(finished)
    a = time.perf_counter()
    view.load(QUrl(url))
    while "t" not in done:
        yield 2
    view.page().loadFinished.disconnect(finished)
    return (done["t"] - a) * 1000

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    eng, other = "https://www.startpage.com/do/search?q=kde", "https://www.example.test/do/search?q=kde"
    for _ in range(3):                              # warm up: the engine's caches, the first renderer
        yield from load(view, eng)
        yield from load(view, other)
    loads, others, cpus = [], [], []
    for i in range(RUNS):
        c = cpu()
        loads.append((yield from load(view, eng)))
        yield 300
        cpus.append(cpu(c))
        others.append((yield from load(view, other)))
        yield 100
    yield from load(view, eng)
    yield 1500
    c, t = cpu(), time.perf_counter()
    yield 5000
    out["idle_cpu_pct"] = round(cpu(c) / ((time.perf_counter() - t) * 1000) * 100, 2)
    out["load_ms"] = round(statistics.median(loads), 1)
    out["other_ms"] = round(statistics.median(others), 1)
    out["cpu_ms"] = round(statistics.median(cpus), 1)
    out["pss_mb"] = round(pss(), 1)
    box = {}
    view.page().runJavaScript("getComputedStyle(document.body).backgroundColor", 0, lambda r: box.setdefault("r", r))
    while "r" not in box:
        yield 10
    out["body"] = box["r"]
'''


def run(settings, runs, port):
    import hashlib

    from conftest import QUIET_SETTINGS, TEST_LIST, TEST_LIST_URL
    work = Path(tempfile.mkdtemp(prefix="ike-theme-"))
    home = work / "home"
    cfg = home / ".config" / "ike-browser"
    cfg.mkdir(parents=True)
    s = dict(QUIET_SETTINGS, tab_sleep_minutes=0)
    s.update(settings)
    (cfg / "settings.json").write_text(json.dumps(s))
    lists = home / ".local/share/ike-browser/lists"
    lists.mkdir(parents=True)
    (lists / (hashlib.sha1(TEST_LIST_URL.encode()).hexdigest()[:16] + ".txt")).write_text(TEST_LIST)
    sf = work / "steps.py"
    sf.write_text(textwrap.dedent(STEPS % {"runs": runs}))
    out = work / "out.json"
    rules = ", ".join("MAP %s 127.0.0.1:%d" % (h, port) for h in HOSTS)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "IKE_", "LANG", "LC_"))
           and k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    env.update({"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
                "XDG_DATA_HOME": str(home / ".local/share"), "XDG_CACHE_HOME": str(home / ".cache"),
                "XDG_RUNTIME_DIR": str(work), "QT_QPA_PLATFORM": "offscreen", "LANG": "C.UTF-8",
                "QTWEBENGINE_CHROMIUM_FLAGS": '--no-sandbox "--host-resolver-rules=%s" --ignore-certificate-errors' % rules,
                "IKE_ALLOW_UNSAFE_ENGINE": "1", "IKE_NO_SINGLE": "1", "IKE_TEST_NOASK": "1",
                "IKE_TEST_HOOK": str(ROOT / "tests" / "harness.py"), "IKE_TEST_SCRIPT": str(sf),
                "IKE_TEST_OUT": str(out), "DBUS_SESSION_BUS_ADDRESS": "", "no_proxy": "*", "NO_PROXY": "*"})
    os.chmod(work, 0o700)
    p = subprocess.run([sys.executable, str(APP / "ike_boot.py")], env=env, capture_output=True, text=True,
                       timeout=900)
    if not out.exists():
        raise SystemExit("no results (exit %s)\n%s" % (p.returncode, p.stderr[-2000:]))
    result = json.loads(out.read_text())
    shutil.rmtree(work, ignore_errors=True)
    if "error" in result:
        raise SystemExit(result["error"])
    return result


MODES = {
    "light, theme off": {},
    "light, theme on": {"search_theme": True},
    "dark (Dark Engine), theme off": {"dark_mode": "on"},
    "dark (Dark Engine), theme on": {"dark_mode": "on", "search_theme": True},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=15)
    ap.add_argument("--rounds", type=int, default=2, help="each mode this many times, alternated")
    ap.add_argument("--json")
    a = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="ike-theme-cert-"))
    srv = serve(tmp)
    got = {m: [] for m in MODES}
    for _ in range(a.rounds):
        for mode, settings in MODES.items():
            got[mode].append(run(settings, a.runs, srv.server_address[1]))
            print(mode, got[mode][-1], flush=True)
    srv.shutdown()
    table = {}
    for mode, results in got.items():
        table[mode] = {k: round(statistics.median(r[k] for r in results), 2) for k in results[0] if k != "body"}
        table[mode]["body"] = results[0]["body"]
    print("\n%-32s %9s %9s %8s %8s %9s  %s" % ("mode", "load_ms", "other_ms", "cpu_ms", "pss_mb", "idle_cpu%", "page"))
    for mode, r in table.items():
        print("%-32s %9s %9s %8s %8s %9s  %s" % (mode, r["load_ms"], r["other_ms"], r["cpu_ms"], r["pss_mb"],
                                                 r["idle_cpu_pct"], r["body"]))
    if a.json:
        Path(a.json).write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
