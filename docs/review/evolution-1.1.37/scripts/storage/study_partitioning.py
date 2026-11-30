"""Study (not part of the suite): what Qt WebEngine 6.140 under I.K.E. keeps
apart between sites. a.test and b.test both embed a frame of t.test; the frame
writes (in a.test) and reads (in b.test) every kind of storage; t.test is then
visited on its own, and a.test again (the control: a site sees its own data).

Run inside the Arch chroot, from the repository:
  cp docs/review/evolution-1.1.37/scripts/storage/study_partitioning.py tests/_study_storage.py
  python -m pytest -q -s -p no:cacheprovider tests/_study_storage.py; rm tests/_study_storage.py
Prints STORAGE <level> <json>."""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "docs/review/evolution-1.1.37/scripts/storage"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.mark.parametrize("level", ["off", "balanced", "maximum"])
def test_partitioning(run_ike, tmp_path, level):
    certs = tmp_path / "certs"
    subprocess.run(["bash", str(HERE / "mkcert.sh"), str(certs)], check=True, capture_output=True)
    nss = tmp_path / "home/.pki/nssdb"
    nss.mkdir(parents=True)
    subprocess.run(["certutil", "-d", "sql:%s" % nss, "-N", "--empty-password"], check=True)
    subprocess.run(["certutil", "-d", "sql:%s" % nss, "-A", "-t", "C,,", "-n", "study", "-i",
                    str(certs / "ca.crt")], check=True)
    port, log = free_port(), tmp_path / "log.jsonl"
    srv = subprocess.Popen([sys.executable, str(HERE / "server.py"), str(certs), str(port), str(log)])
    time.sleep(0.5)
    flags = '--no-sandbox "--host-resolver-rules=MAP *.test 127.0.0.1"'
    env = {"QTWEBENGINE_CHROMIUM_FLAGS": flags, "https_proxy": "", "HTTPS_PROXY": "", "http_proxy": "",
           "no_proxy": "*", "NO_PROXY": "*"}
    try:
        run_ike("""
            def steps(ike, qapp, out):
                yield 300
                win = ike.windows[0]
                P = %(p)d
                win.add_tab("https://a.test:%%d/top.html?phase=write&tag=A" %% P)
                yield 2500
                win.add_tab("https://b.test:%%d/top.html?phase=read&tag=B" %% P)
                yield 10000
                win.add_tab("https://t.test:%%d/first.html?tag=first" %% P)
                yield 9000
                win.add_tab("https://a.test:%%d/top.html?phase=read&tag=A2" %% P)
                yield 9000
                # the HTTP cache between top-level sites: the same script of t.test
                # loaded by a.test's and b.test's pages themselves (two processes)
                win.add_tab("https://a.test:%%d/cachetop.html?v=7&tag=cacheA" %% P)
                yield 3000
                win.add_tab("https://b.test:%%d/cachetop.html?v=7&tag=cacheB" %% P)
                yield 3000
                win.add_tab("https://a.test:%%d/cachetop.html?v=7&tag=cacheA2" %% P)
                yield 3000
        """ % {"p": port}, settings={"shield_level": level}, env=env, timeout=120)
    finally:
        srv.terminate()
    rows = [json.loads(ln) for ln in log.read_text().splitlines()]
    reports = {r["report"]["tag"]: r["report"] for r in rows if "report" in r}
    reqs = [r for r in rows if "req" in r]
    summary = {"reports": reports,
               "cached_fetches": [(r["host"], r["q"], r["referer"]) for r in reqs if r["req"] == "/cached.js"],
               "frame_requests": [{k: r[k] for k in ("host", "cookie", "port", "tls_reused", "sec_fetch_site", "referer")}
                                  for r in reqs if r["req"] in ("/frame.html", "/first.html")],
               "ports_by_top": {}}
    print("STORAGE", level, json.dumps(summary))
