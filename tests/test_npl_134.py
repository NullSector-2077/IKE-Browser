"""1.1.34, the I.K.E. Native Protection Layer review of 2026-11-29 (owner's decision:
the font changes and the corrections found, in 1.1.34).

- The font filter of Kontrol and Maximum (ike/fontallow.py) takes the
  allowed families from the system's font folders only: 1.1.33 accepted a
  user's private font whose path held "/Noto", "/DejaVu"... anywhere.
- (Tried and not adopted: one common name for the fallback families broke
  the interface's own fonts; the test below keeps it from coming back.)
- A kind of permission blocked for every site (Settings) is blocked for the
  sites allowed it before too.
- At Kontrol and Maximum the device memory a site asks for in a client hint
  is the 8 JavaScript gives.
"""

import http.server
import json
import os
import shutil
import subprocess
import threading

import pytest
from test_review_fixes import FONT_PROBE, STEPS_FP


def _dejavu():
    for top in ("/usr/share/fonts", "/usr/local/share/fonts"):
        for root, _dirs, files in os.walk(top):
            if "DejaVuSans.ttf" in files:
                return os.path.join(root, "DejaVuSans.ttf")
    pytest.skip("DejaVu Sans is not installed")


def _private_font(path):
    """DejaVu Sans renamed "Zqxjkv Sans" (a family no computer has) at path."""
    data = open(_dejavu(), "rb").read()
    data = data.replace(b"DejaVu", b"Zqxjkv").replace("DejaVu".encode("utf-16-be"), "Zqxjkv".encode("utf-16-be"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@pytest.mark.parametrize("where", [".local/share/fonts/NotoCorp/corp.ttf",
                                   ".local/share/fonts/DejaVuSansMNerdFont-Regular.ttf",
                                   ".fonts/LiberationCorp-Regular.ttf"])
def test_a_private_font_named_like_an_allowed_family_stays_hidden(run_ike, tmp_path, where):
    """1.1.33 accepted "/*/Noto*", and fontconfig's "*" crosses "/": these
    three private fonts were found by a style sheet's local() at Kontrol
    (Native Privacy Layer review). At Balanced the user's fonts stay usable."""
    _private_font(tmp_path / "home" / where)
    found = {}
    for level in ("balanced", "strict", "maximum"):
        out = run_ike(STEPS_FP % FONT_PROBE, settings={"shield_level": level}, timeout=90)
        found[level] = json.loads(out["r"])["found"]
    assert found == {"balanced": True, "strict": False, "maximum": False}, (where, found)


QT_SCRIPTS = r'''
def steps(ike, qapp, out):
    from PyQt6.QtGui import QTextLayout
    f = ike.windows[0].font()
    samples = {"th": "\u0e20\u0e32\u0e29\u0e32\u0e44\u0e17\u0e22", "am": "\u1230\u120b\u121d",
               "ta": "\u0ba4\u0bae\u0bbf\u0bb4\u0bcd", "hi": "\u0939\u093f\u0928\u094d\u0926\u0940"}
    for k, t in samples.items():
        lay = QTextLayout(t, f)
        lay.beginLayout()
        lay.createLine()
        lay.endLayout()
        runs = lay.glyphRuns()
        out[k] = {"notdef": sum(1 for r in runs for g in r.glyphIndexes() if g == 0),
                  "families": sorted({r.rawFont().familyName() for r in runs})}
    yield 10
'''


def test_the_interface_draws_every_script_at_kontrol(run_ike):
    """I.K.E.'s own interface (Qt, the same process and fontconfig file as the
    engine) draws Thai, Ethiopic, Tamil and Hindi at Kontrol, each with a
    font of its own name. The review tried one common name for the fallback
    families (fewer font masks): Qt chooses fallback fonts by family name,
    and Thai and Ethiopic became empty boxes in tabs and menus."""
    if not shutil.which("fc-list"):
        pytest.skip("fontconfig's tools are not installed")
    have = subprocess.run(["fc-list", ":charset=0e01", "family"], capture_output=True, text=True).stdout
    if "Noto" not in have:
        pytest.skip("noto-fonts is not installed")
    out = run_ike(QT_SCRIPTS, settings={"shield_level": "strict"}, timeout=90)
    for k in ("th", "am", "ta", "hi"):
        assert out[k]["notdef"] == 0 and all(out[k]["families"]), (k, out[k])


def test_fallback_scripts_keep_regular_and_bold_only(tmp_path):
    """1.1.35: at Kontrol and Maximum the Noto families of single scripts are
    read only in Regular and Bold (CORE_FILES keep every weight): every script
    still has a font, and their other weights are not names a page can find
    (fewer masks in every document)."""
    if not shutil.which("fc-list"):
        pytest.skip("fontconfig's tools are not installed")
    from ike import fontallow
    base = {k: v for k, v in os.environ.items() if not k.startswith(("FONTCONFIG", "XDG_"))}
    env = dict(base)
    (tmp_path / "cfg").mkdir()
    if fontallow.apply("strict", tmp_path / "cfg", env) is None:
        pytest.skip("none of the allowed families is installed")
    text = open(env["FONTCONFIG_FILE"]).read()
    assert "/usr/share/fonts/*/Noto*-Regular.*" in text and "/usr/share/fonts/*/Noto*</glob>" not in text
    names = {n.strip() for line in subprocess.run(["fc-list", ":", "family"], env=env, capture_output=True,
                                                  text=True).stdout.splitlines() for n in line.split(",")}
    weights = ("Light", "Medium", "Thin", "Black", "ExtraLight", "SemiBold", "ExtraBold")
    # a script's own family in another weight (the core families keep theirs: Noto Sans Light...)
    single = [n for n in names if n.startswith(("Noto Sans ", "Noto Serif ")) and "CJK" not in n
              and n.split()[-1] in weights
              and n.rsplit(" ", 1)[0] not in ("Noto Sans", "Noto Serif", "Noto Sans Mono")]
    assert not single, sorted(single)[:10]
    for cp in ("0915", "0e01", "1200", "1780", "0d9a", "1000", "0f40", "13a0", "4e2d", "0628"):
        if subprocess.run(["fc-list", ":charset=" + cp, "family"], env=base, capture_output=True, text=True).stdout.strip():
            assert subprocess.run(["fc-list", ":charset=" + cp, "family"], env=env, capture_output=True,
                                  text=True).stdout.strip(), cp


PERM_PAGE = b"""<!doctype html><body><script>
window.res = {before: Notification.permission};
Notification.requestPermission().then(function (r) { window.res.after = r; window.res.done = 1; });
</script></body>"""

PERM_STEPS = r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    v = ike.windows[0].current_view()
    v.load(QUrl("http://127.0.0.1:%d/"))
    for _ in range(150):
        yield 100
        got = {}
        v.page().runJavaScript("window.res && window.res.done ? JSON.stringify(window.res) : ''", 0,
                               lambda r: got.__setitem__("r", r))
        while "r" not in got:
            yield 20
        if got["r"]:
            out["res"] = got["r"]
            break
'''


@pytest.fixture
def perm_site():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(PERM_PAGE)))
            self.end_headers()
            self.wfile.write(PERM_PAGE)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


def test_always_block_also_blocks_the_sites_allowed_before(run_ike, perm_site):
    """The engine answers a site with a decision it keeps, without asking
    I.K.E.: before 1.1.34 a site allowed notifications kept them after
    "always block notifications" was chosen, restarts included."""
    first = run_ike(PERM_STEPS % perm_site, env={"IKE_TEST_PERMS": "grant"})
    assert json.loads(first["res"])["after"] == "granted", first["res"]
    again = run_ike(PERM_STEPS % perm_site, keep_profile=True, env={"IKE_TEST_PERMS": ""})
    assert json.loads(again["res"])["before"] == "granted", again["res"]      # kept by the engine
    blocked = run_ike(PERM_STEPS % perm_site, keep_profile=True, env={"IKE_TEST_PERMS": ""},
                      settings={"perm_block": ["notifications"]})
    res = json.loads(blocked["res"])
    assert res["before"] != "granted" and res["after"] == "denied", res


MEM_PAGE = b"""<!doctype html><body><script>window.js = navigator.deviceMemory;
fetch('/sub?' + Math.random());</script></body>"""

MEM_STEPS = r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    v = ike.windows[0].current_view()
    for _ in range(2):          # the second load carries the hint asked for
        done = {}
        v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        v.load(QUrl("http://127.0.0.1:%d/ask"))
        while "ok" not in done:
            yield 20
        yield 800
    v.page().runJavaScript("String(window.js)", 0, lambda r: out.__setitem__("js", r))
    while "js" not in out:
        yield 20
'''


@pytest.fixture
def mem_site():
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("Sec-CH-Device-Memory"))
            body = MEM_PAGE if self.path.startswith("/ask") else b"ok"
            self.send_response(200)
            if self.path.startswith("/ask"):
                self.send_header("Accept-CH", "Sec-CH-Device-Memory")
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1], seen
    srv.shutdown()


@pytest.mark.parametrize("level", ["balanced", "strict", "maximum"])
def test_the_device_memory_hint_says_what_javascript_says(run_ike, mem_site, level):
    port, seen = mem_site
    out = run_ike(MEM_STEPS % port, settings={"shield_level": level}, timeout=90)
    sent = [s for s in seen if s]
    assert sent, seen                               # the engine sent the hint asked for
    if level != "balanced":
        assert out["js"] == "8", out["js"]
    for s in sent:
        assert s == out["js"], (level, s, out["js"])
