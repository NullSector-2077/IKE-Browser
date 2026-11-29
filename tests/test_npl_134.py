"""1.1.34, the Native Privacy Layer review of 2026-11-29 (owner's decision:
the font changes and the corrections found, in 1.1.34).

- The font filter of Kontrol and Maximum (ike/fontallow.py) takes the
  allowed families from the system's font folders only: 1.1.33 accepted a
  user's private font whose path held "/Noto", "/DejaVu"... anywhere.
- The accepted families outside the common ones keep drawing their
  characters under one common name, so pages can find about 26 names
  instead of about 250 (fewer masks in every document and frame).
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


# characters of scripts the common families do not draw (Noto's own fonts do)
SCRIPTS = {"Devanagari": "0915", "Bengali": "0995", "Tamil": "0ba4", "Thai": "0e01",
           "Ethiopic": "1200", "Khmer": "1780", "Sinhala": "0d9a", "Han": "4e2d", "Hangul": "d55c",
           "Arabic": "0628", "Emoji": "1f600"}


def _fc(args, env):
    return subprocess.run(["fc-list", *args], env=env, capture_output=True, text=True, timeout=120).stdout


def test_the_fallback_families_draw_everything_under_one_name(tmp_path):
    """fontconfig itself, with I.K.E.'s file: every script that has a font
    without it still has one; the names a page can find are the common ones
    and the one common name; that name has no full or PostScript name (a
    style sheet's local() cannot find it); a private font in the user's
    folder is not read."""
    if not shutil.which("fc-list"):
        pytest.skip("fontconfig's tools are not installed")
    from ike import fontallow
    home = tmp_path / "home"
    _private_font(home / ".local/share/fonts/NotoCorp/corp.ttf")
    base = {k: v for k, v in os.environ.items() if not k.startswith(("FONTCONFIG", "XDG_"))}
    base.update(HOME=str(home), XDG_DATA_HOME=str(home / ".local/share"), XDG_CACHE_HOME=str(home / ".cache"))
    env = dict(base)
    (tmp_path / "cfg").mkdir()
    path = fontallow.apply("strict", tmp_path / "cfg", env, cache_dir=tmp_path / "fc-cache")
    if path is None:
        pytest.skip("none of the allowed families is installed")
    assert (tmp_path / "cfg" / "fonts-system.conf").is_file()
    assert "<cachedir>" not in (tmp_path / "cfg" / "fonts-system.conf").read_text()
    files = _fc([":", "file"], env)
    assert "NotoCorp" not in files and "/usr/share/fonts" in files, files[:2000]
    first = {line.split(",")[0].strip() for line in _fc([":", "family"], env).splitlines() if line.strip()}
    assert first <= set(fontallow.CORE) | {fontallow.FALLBACK}, sorted(first - set(fontallow.CORE))
    for name, cp in SCRIPTS.items():
        if _fc([":charset=" + cp, "family"], base).strip():
            assert _fc([":charset=" + cp, "family"], env).strip(), name       # still drawn
    if fontallow.FALLBACK in first:
        names = _fc([fontallow.FALLBACK, "fullname", "postscriptname"], env)
        assert not [line for line in names.splitlines() if line.strip(" :")], names[:500]
    # the cache is I.K.E.'s own: read once, then used
    assert any((tmp_path / "fc-cache").iterdir())


def test_masks_follow_the_names_a_page_can_find(run_ike):
    """At Kontrol the masks of fingerprint.js are made for the names the
    engine can find: with the common name they are the common families, not
    every "Noto Sans <script>" (measured on Arch with noto-fonts: 588 masks
    before, 96 after); a Devanagari, Thai and Han letter are still drawn."""
    out = run_ike(r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    from ike import fontcheck
    out["installed"] = fontcheck.installed()
    v = ike.windows[0].current_view()
    v.setHtml("<title>t</title><span id=p style='font-size:72px;position:absolute'></span>", QUrl("https://www.example.org/"))
    yield 2000
    v.page().runJavaScript("""(function () { var p = document.getElementById('p');
      function w(t) { p.textContent = t; return p.offsetWidth + 'x' + p.offsetHeight; }
      var tofu = w('\\u0378'); return JSON.stringify({dev: w('\\u0915') !== tofu, thai: w('\\u0e01') !== tofu,
        han: w('\\u4e2d') !== tofu}); })()""", 0, lambda r: out.__setitem__("drawn", r))
    while "drawn" not in out:
        yield 50
''', settings={"shield_level": "strict"}, timeout=120)
    names = {f.lower() for f in out["installed"]}
    # no family of a single script is findable by its own name any more
    assert not names & {"noto sans devanagari", "noto sans thai", "noto sans ethiopic", "noto sans arabic",
                        "noto serif tamil", "noto sans symbols", "dejavu math tex gyre"}, sorted(names)
    # the common families and their own weights' names (CJK: Light, Bold...):
    # 92 on Arch with noto-fonts and noto-fonts-cjk, 584 before 1.1.34
    assert len(names) < 150, len(names)
    drawn = json.loads(out["drawn"])
    assert drawn["han"], drawn
    if any(f.lower() == "fallback sans" for f in out["installed"]):      # noto-fonts installed
        assert drawn["dev"] and drawn["thai"], drawn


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
