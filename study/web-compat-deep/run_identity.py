"""The identity-consistency comparison of the deep web-compatibility study
(2026-12). Study material only.

One local server (echo_server.py) stands in for accounts.google.com and for an
ordinary site (www.example.test) and answers like Google does (Accept-CH for
the high-entropy client hints). Each program opens the probe page of both
twice (the second visit carries the hints the first answer asked for), and
the server records every request. Programs: the bare Qt WebEngine browser
(bare_qt.py) and this checkout of I.K.E. at each level (ike_run.py), plus
I.K.E. Balanced with "Make sign-in work" off (no Firefox identity).

  python3 run_identity.py RESULTS_DIR [program ...]
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import echo_server

HERE = Path(__file__).resolve().parent
PROGRAMS = {
    "bare-qt": None, "bare-qt-nohints": None,
    "ike-off": ("off", {}), "ike-compatibility": ("compatibility", {}),
    "ike-balanced": ("balanced", {}), "ike-kontrol": ("strict", {}), "ike-maximum": ("maximum", {}),
    "ike-balanced-nofirefox": ("balanced", {"login_compat": False}),
}
URLS = ["https://%s/probe.html?n=%d" % (h, n) for h in ("accounts.google.com", "www.example.test") for n in (1, 2)]
NO_PROXY = {"http_proxy": "", "https_proxy": "", "HTTP_PROXY": "", "HTTPS_PROXY": "", "all_proxy": "",
            "ALL_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}


def run_one(name, out_dir, port, log):
    flags = '"--host-resolver-rules=%s" --ignore-certificate-errors' % echo_server.resolver_rules(port)
    env = dict(os.environ, **NO_PROXY)
    del log[:]
    result = out_dir / (name + ".json")
    if PROGRAMS[name] is None:
        env["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox " + flags
        if name == "bare-qt-nohints":
            env["BARE_NOHINTS"] = "1"
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
        cmd = [sys.executable, str(HERE / "bare_qt.py"), str(result)] + URLS
    else:
        level, extra = PROGRAMS[name]
        env["IKE_STUDY_FLAGS"] = flags
        env["IKE_STUDY_SETTINGS"] = json.dumps(extra)
        cmd = [sys.executable, str(HERE / "ike_run.py"), level, str(result)] + URLS
    subprocess.run(cmd, env=env, timeout=900, cwd=str(HERE))
    data = json.loads(result.read_text("utf-8")) if result.exists() else {"missing": True}
    data["server_log"] = list(log)
    result.write_text(json.dumps(data, indent=1), "utf-8")
    return data


def main(out_dir, names):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    port, log, stop = echo_server.start(out_dir / "cert")
    try:
        for name in names or PROGRAMS:
            d = run_one(name, out_dir, port, log)
            print(name, "requests recorded:", len(d["server_log"]), flush=True)
    finally:
        stop()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
