"""Study (not part of the suite): every host I.K.E. itself contacts in its
first 3 minutes with a new profile and default settings (lists, updates,
Dark Reader's lists, Chrome's version list, the new tab page), and then while
it rests, through a logging proxy (logproxy.py on port 8899).
  cp .../study_own_connections.py tests/_study_conn.py
  python -m pytest -q -s -p no:cacheprovider tests/_study_conn.py"""
import json
import os
import shutil
import time
from pathlib import Path

LOG = "/tmp/own-connections.jsonl"
DEFAULTS = {"last_lists_update": 0, "last_fast_update": 0, "last_darklists_update": 0, "chrome_checked": 0,
            "app_updates": "auto", "auto_update": True, "newtab_bg": "default", "newtab_bg_118": False,
            "app_updates_1113": False}


def test_own_connections(run_ike, tmp_path):
    home = tmp_path / "home"
    nss = Path(os.environ.get("HOME", "/home/tester")) / ".pki/nssdb"
    if nss.exists():
        shutil.copytree(nss, home / ".pki/nssdb")
    if os.path.exists(LOG):
        os.remove(LOG)
    open(LOG, "w").close()
    p = "http://127.0.0.1:8899"
    t0 = time.time()
    run_ike("""
        def steps(ike, qapp, out):
            yield 180000                       # start, new tab page, the first checks
            win = ike.windows[0]
            win.add_tab("about:blank")
            yield 60000                        # at rest
    """, settings=DEFAULTS, env={"https_proxy": p, "HTTPS_PROXY": p, "http_proxy": p, "HTTP_PROXY": p,
                                 "no_proxy": "", "NO_PROXY": ""}, timeout=330)
    rows = [json.loads(ln) for ln in open(LOG)]
    seen = {}
    for r in rows:
        if r.get("t", 0) < t0:
            continue
        k = r["host"]
        seen.setdefault(k, []).append(round(r["t"] - t0))
    for host, ts in sorted(seen.items(), key=lambda kv: kv[1][0]):
        print("CONN", json.dumps({"host": host, "n": len(ts), "first_s": ts[0], "last_s": ts[-1]}))
