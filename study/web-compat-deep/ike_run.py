"""Start this checkout of I.K.E. at one protection level and open addresses in
it, for the deep web-compatibility study (2026-12). Study material only: not
part of the tests or of AUTOMAT, and nothing of I.K.E. is changed.

It prepares an empty profile the way tests/conftest.py does (quiet settings:
no downloads, no updates), starts ike_boot.py with tests/harness.py as the
test hook and a steps script that opens each address and waits for the
study's probe (window.__probe), and writes the results to a JSON file.

  python3 ike_run.py LEVEL OUT.json URL [URL...]
  env: IKE_STUDY_SETTINGS='{"login_compat": false}' extra settings,
       IKE_STUDY_FLAGS extra engine switches (test only), IKE_STUDY_WAIT s,
       IKE_STUDY_ACTION one script run on each page after it is read, IKE_STUDY_ACTION_WAIT s
"""

import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIET = {"lists_version": 4, "last_lists_update": 4102444800, "last_fast_update": 4102444800,
         "last_darklists_update": 4102444800, "chrome_checked": 4102444800, "app_updates": "off",
         "auto_update": False, "newtab_bg": "", "newtab_bg_118": True, "app_updates_1113": True}

STEPS = r'''
import json
from PyQt6.QtCore import QUrl

URLS = %r
WAIT = %d
ACTION = %r
ACTION_WAIT = %d

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    out["results"] = []
    for url in URLS:
        done = {}
        view.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        view.load(QUrl(url))
        for _ in range(300):
            if "ok" in done:
                break
            yield 50
        got, waited = None, 0
        while waited < WAIT:
            res = {}
            view.page().runJavaScript("window.__probe ? JSON.stringify(window.__probe) : ''", 0,
                                      lambda r, res=res: res.__setitem__("r", r))
            while "r" not in res:
                yield 20
            if res["r"]:
                got = json.loads(res["r"])
                break
            yield 500
            waited += 500
        res = {}
        view.page().runJavaScript("document.body ? document.body.innerText.slice(0, 6000) : ''", 0,
                                  lambda r, res=res: res.__setitem__("r", r))
        while "r" not in res:
            yield 20
        entry = {"url": url, "final": view.url().toString(), "title": view.title(), "probe": got, "text": res["r"]}
        if ACTION:
            # the study's one action on the page (sign-in probe: an invented address, Next)
            view.page().runJavaScript(ACTION, 0)
            yield ACTION_WAIT
            res = {}
            view.page().runJavaScript("document.body ? document.body.innerText.slice(0, 3000) : ''", 0,
                                      lambda r, res=res: res.__setitem__("r", r))
            while "r" not in res:
                yield 20
            entry["after"] = {"final": view.url().toString(), "text": res["r"]}
        out["results"].append(entry)
    out["level_of"] = {h: ike.config.level_for(h) for h in ("accounts.google.com", "www.example.test")}
    # what the shield did on each site (blocked requests, cookies, workers...)
    out["stats"] = {h: {k: v for k, v in st.items() if v} for h, st in ike.shields.stats.items()}
'''


def run(level, out_file, urls):
    tmp = Path(tempfile.mkdtemp(prefix="ike-study-"))
    home = tmp / "home"
    cfg = home / ".config" / "ike-browser"
    cfg.mkdir(parents=True)
    (home / ".local/share/ike-browser/lists").mkdir(parents=True)
    settings = dict(QUIET, shield_level=level, login_compat=True)
    settings.update(json.loads(os.environ.get("IKE_STUDY_SETTINGS", "{}")))
    (cfg / "settings.json").write_text(json.dumps(settings), "utf-8")
    script = tmp / "steps.py"
    script.write_text(textwrap.dedent(STEPS % (urls, int(float(os.environ.get("IKE_STUDY_WAIT", "12")) * 1000),
                                               os.environ.get("IKE_STUDY_ACTION", ""),
                                               int(float(os.environ.get("IKE_STUDY_ACTION_WAIT", "10")) * 1000))))
    (tmp / "run").mkdir(mode=0o700)
    if os.environ.get("IKE_STUDY_COPY_PKI") and (Path.home() / ".pki").is_dir():
        # this container's network proxy re-signs TLS: its CA is in the user's
        # NSS store, which the empty profile's home needs too (study only)
        import shutil
        shutil.copytree(Path.home() / ".pki", home / ".pki")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "IKE_", "LANG", "LC_"))}
    env.update({
        "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_DATA_HOME": str(home / ".local/share"), "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_RUNTIME_DIR": str(tmp / "run"), "QT_QPA_PLATFORM": os.environ.get("QT_QPA_PLATFORM", "offscreen"),
        # the container runs as root: the engine sandbox cannot work here (test only)
        "QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox " + os.environ.get("IKE_STUDY_FLAGS", ""),
        "QTWEBENGINE_DISABLE_SANDBOX": "1", "IKE_ALLOW_UNSAFE_ENGINE": "1", "LANG": "C.UTF-8",
        "IKE_NO_SINGLE": "1", "IKE_TEST_NOASK": "1", "DBUS_SESSION_BUS_ADDRESS": "",
        "IKE_TEST_HOOK": str(ROOT / "tests" / "harness.py"), "IKE_TEST_SCRIPT": str(script),
        "IKE_TEST_OUT": str(tmp / "out.json"), "IKE_TEST_TIMEOUT": "600", "PYTHONUTF8": "1",
    })
    proc = subprocess.run([sys.executable, str(ROOT / "ike_boot.py")], cwd=str(tmp), env=env,
                          capture_output=True, text=True, timeout=600)
    out = json.loads((tmp / "out.json").read_text("utf-8")) if (tmp / "out.json").exists() else {}
    out.update({"program": "I.K.E. " + level, "settings": settings, "exit": proc.returncode,
                "stderr_tail": proc.stderr[-3000:]})
    Path(out_file).write_text(json.dumps(out, indent=1), "utf-8")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3:])
