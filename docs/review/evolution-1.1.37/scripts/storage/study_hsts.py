"""Study (not part of the suite): can a tracker write an identifier into the
HSTS state under one site and read it under another? Needs hsts_server.py
running as root on ports 80/443 with the certificates of mkcert.sh in
/tmp/hsts-certs (its CA is put in the test profile), log /tmp/hsts.jsonl.
  cp .../study_hsts.py tests/_study_hsts.py; python -m pytest -q -s -p no:cacheprovider tests/_study_hsts.py"""
import json
import os
import subprocess

import pytest

LOG = "/tmp/hsts.jsonl"


@pytest.mark.parametrize("level", ["off", "balanced", "maximum"])
def test_hsts_identifier(run_ike, tmp_path, level):
    nss = tmp_path / "home/.pki/nssdb"
    nss.mkdir(parents=True)
    subprocess.run(["certutil", "-d", "sql:%s" % nss, "-N", "--empty-password"], check=True)
    subprocess.run(["certutil", "-d", "sql:%s" % nss, "-A", "-t", "C,,", "-n", "study", "-i",
                    "/tmp/hsts-certs/ca.crt"], check=True)
    open(LOG, "w").close()
    env = {"QTWEBENGINE_CHROMIUM_FLAGS": '--no-sandbox "--host-resolver-rules=MAP *.test 127.0.0.1"',
           "https_proxy": "", "HTTPS_PROXY": "", "http_proxy": "", "HTTP_PROXY": "", "no_proxy": "*"}
    run_ike("""
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            win.add_tab("https://a.test/write?bits=10110010")
            yield 4000
            win.add_tab("http://b.test/read")
            yield 4000
    """, settings={"shield_level": level, "https_only": False}, env=env)
    rows = [json.loads(x) for x in open(LOG)]
    probes = {r["host"].split(".")[0]: r["scheme"] for r in rows if r["path"] == "/probe"}
    read = "".join("1" if probes.get("b%d" % i) == "https" else ("0" if probes.get("b%d" % i) else "?")
                   for i in range(8))
    print("HSTS", level, json.dumps({"written": "10110010", "read": read,
                                      "sets": sorted(r["host"] for r in rows if r["path"] == "/set")}))
