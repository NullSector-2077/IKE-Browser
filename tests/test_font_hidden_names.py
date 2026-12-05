"""1.1.44 (docs/review/fp-resources-1.1.44/README.md): at Kontrol and Maximum the Noto
families of a single script have a name no page can ask for (ike/fontallow.py).

Each was a name a page could ask for, so fingerprint.js made a mask for it in
every document and frame: 255 masks, most of what the protection cost there.
The scan rule adds a key (128 random bits of this computer, kept in the
configuration file) to their family, full and PostScript names. Checked here:
the key stays from one start to the next; the families the system's rules ask
for by name keep theirs; no mask and no script given to a page carries the key;
a page finds none of them, by their plain name (regular, bold or italic) or
through a style sheet's local(), and does find them with the key (so the key
is what hides them); the
list of the local fonts is refused while they are hidden; I.K.E.'s interface
still finds them by their plain names, and its font chooser shows those.

SIMULATION: a local server with a page whose own style sheet asks for fonts
with local().
"""

import http.server
import os
import re
import shutil
import subprocess
import threading

import pytest


def _fc(env, *what):
    out = subprocess.run(["fc-list", ":", *what], env=env, capture_output=True, text=True, timeout=120).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def _plain_env():
    if not shutil.which("fc-list"):
        pytest.skip("fontconfig's tools are not installed")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FONTCONFIG", "XDG_"))}
    if "Noto Sans Thai" not in "\n".join(_fc(env, "family")):
        pytest.skip("noto-fonts is not installed")
    return env


def _fake_fonts(tmp_path):
    fonts = tmp_path / "fonts" / "TTF"
    fonts.mkdir(parents=True)
    (fonts / "DejaVuSans.ttf").write_bytes(b"x")
    user = tmp_path / "user.conf"
    user.write_text("<fontconfig/>")
    return {"FONTCONFIG_FILE": str(user)}, [str(tmp_path / "fonts")]


def test_the_key_is_made_once_and_kept(tmp_path):
    from ike import fontallow
    env, dirs = _fake_fonts(tmp_path)
    path = fontallow.apply("strict", tmp_path, dict(env), dirs=dirs)
    text = path.read_text()
    key = re.search(r'<dir salt="%s-([0-9a-f]{32})">' % fontallow.SALT, text).group(1)
    assert fontallow.hiding() and fontallow.hidden("Noto Sans Thai " + key)
    assert not fontallow.hidden("Noto Sans Thai") and not fontallow.hidden("Noto Sans Thai " + "0" * 32)
    for name in ("family", "fullname", "postscriptname"):
        assert ('<edit name="%s" mode="assign_replace"><plus><name>%s</name><string> %s</string></plus></edit>'
                % (name, name, key)) in text
    # the next start: the same key and the same file (fontconfig's cache of these fonts is kept)
    assert fontallow.apply("maximum", tmp_path, dict(env), dirs=dirs).read_text() == text
    # another profile: another key
    other = tmp_path / "other"
    other.mkdir()
    assert key not in fontallow.apply("strict", other, dict(env), dirs=dirs).read_text()
    # the other levels: nothing hidden
    assert fontallow.apply("balanced", tmp_path, dict(env), dirs=dirs) is None
    assert not fontallow.hiding() and not fontallow.hidden("Noto Sans Thai " + key)


def test_a_new_configuration_empties_its_cache_and_the_same_one_keeps_it(tmp_path):
    from ike import fontallow
    env, dirs = _fake_fonts(tmp_path)
    cache = tmp_path / "cache"
    path = fontallow.apply("strict", tmp_path, dict(env), dirs=dirs, cache_dir=cache)
    (cache / "made-by-fontconfig").write_text("x")
    fontallow.apply("strict", tmp_path, dict(env), dirs=dirs, cache_dir=cache)
    assert (cache / "made-by-fontconfig").is_file()
    path.write_text(path.read_text().replace(fontallow.SALT, "an-older-rule"))
    fontallow.apply("strict", tmp_path, dict(env), dirs=dirs, cache_dir=cache)
    assert cache.is_dir() and not (cache / "made-by-fontconfig").exists()


def test_the_local_fonts_are_refused_only_while_names_are_hidden(tmp_path):
    from ike import fontallow, webview
    env, dirs = _fake_fonts(tmp_path)
    fontallow.apply("strict", tmp_path, dict(env), dirs=dirs)
    assert webview.blocked_kinds({"perm_block": ["camera"]}) == {"camera", "fonts"}
    fontallow.apply("balanced", tmp_path, dict(env), dirs=dirs)
    assert webview.blocked_kinds({"perm_block": ["camera"]}) == {"camera"}


def test_a_script_family_is_hidden_and_a_named_one_keeps_its_name(tmp_path):
    base = _plain_env()
    from ike import fontallow
    env = dict(base)
    (tmp_path / "cfg").mkdir()
    fontallow.apply("strict", tmp_path / "cfg", env, cache_dir=tmp_path / "cache")
    key = fontallow._key
    names = set(_fc(env, "family"))
    hidden = {n for n in names if n.endswith(" " + key)}
    assert "Noto Sans Thai " + key in hidden and "Noto Sans Thai" not in names
    assert "Noto Sans" in names
    for n in names - hidden:        # a Noto family left with its name is one of the named ones
        assert (not n.startswith("Noto ") or n in fontallow.NAMED
                or any(part in n + " " for part in fontallow.NAMED_PARTS)), n
    # a hidden font's full and PostScript names carry the key too (a style sheet's local())
    for line in _fc(env, "family", "fullname", "postscriptname"):
        if key in line:
            assert line.count(key) == 3, line
    # every script found before is still found
    for cp in ("0915", "0e01", "1200", "1780", "0d9a", "1000", "0f40", "13a0", "4e2d", "0628", "13000"):
        if _fc(base, "charset=" + cp, "family"):
            assert _fc(env, "charset=" + cp, "family"), cp


@pytest.fixture
def site():
    """A page whose own style sheet asks for the fonts named in site.names with local()."""
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            css = "".join('@font-face{font-family:"t%d";src:local("%s")}' % (i, n) for i, n in enumerate(H.names))
            body = ("<!doctype html><meta charset=utf-8><style>%s</style><body>fonts</body>" % css).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    H.names = []
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    srv.names = H.names
    yield srv
    srv.shutdown()


# Bold or italic: for a character no listed font has, the engine first asks the system for the
# first family of the list in its regular style, past any font face declared with that name
# (Blink's FallbackOnStandardFontStyle), so a mask never hid a family from this question.
STYLED = r"""(function (names, text) {
  var box = document.createElement('div'); document.body.appendChild(box);
  function size(family, style) {
    var e = document.createElement('span');
    e.style.cssText = 'font-size:40px;position:absolute;white-space:nowrap;' + style + ';font-family:"' + family + '",serif';
    e.textContent = text; box.appendChild(e);
    var r = e.offsetWidth + 'x' + e.offsetHeight; box.removeChild(e); return r;
  }
  var found = [];
  ['font-weight:700', 'font-style:italic'].forEach(function (style) {
    var none = size('No Such Font', style);
    names.forEach(function (n) { if (found.indexOf(n) < 0 && size(n, style) !== none) found.push(n); });
  });
  box.remove();
  return found;
})(%s, %s)"""

STEPS = r'''
import json


def ask(view, code):
    box = {}
    view.page().runJavaScript(code, 0, lambda r: box.__setitem__("r", r))
    while "r" not in box:
        yield 20
    return box["r"]

def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo
    from ike import fontallow, fontcheck, webview
    from ike.dialogs import ThemeEditor
    for _ in range(600):
        if fontcheck.findable() is not None:
            break
        yield 100
    key = fontallow._key
    hidden = [str(f) for f in QFontDatabase.families() if fontallow.hidden(f)]
    out["hidden"] = len(hidden)
    out["key"] = key
    out["key_in_masks"] = [n for n in fontcheck.findable() or [] if key in n]
    win = ike.windows[0]
    view = win.current_view()
    out["key_in_scripts"] = [s.name() for s in view.page().profile().scripts().toList() if key in s.sourceCode()]
    out["blocked"] = sorted(webview.blocked_kinds(ike.config))
    editor = ThemeEditor(ike, "system", win)
    out["chooser"] = [editor.family.itemText(i) for i in range(editor.family.count())]
    editor.deleteLater()
    out["interface"] = QFontInfo(QFont("Noto Sans Thai")).family()
    done = []
    view.loadFinished.connect(done.append)
    view.load(QUrl("http://127.0.0.1:%(port)d/"))
    while not done:
        yield 50
    plain = [h[:-len(key) - 1] for h in hidden]
    out["found_plain"] = yield from ask(view, fontcheck.DETECT %% json.dumps(plain))
    out["found_with_key"] = len((yield from ask(view, fontcheck.DETECT %% json.dumps(hidden))))
    scripts = "".join(chr(cp) for cp in range(0x370, 0xD800, 0x20))     # a character of every 32
    out["found_styled"] = yield from ask(view, STYLED %% (json.dumps(plain), json.dumps(scripts)))
    out["found_styled_with_key"] = len((yield from ask(view, STYLED %% (json.dumps(hidden), json.dumps(scripts)))))
    yield from ask(view, """(async function () {
      var ok = [];
      for (var i = 0; i < %(count)d; i++) {
        try { var f = await document.fonts.load('12px "t' + i + '"'); if (f.length && f[0].status === 'loaded') ok.push(i); }
        catch (e) {}
      }
      window.localLoaded = ok;
    })(); 1""")
    for _ in range(300):
        got = yield from ask(view, "window.localLoaded || null")
        if got is not None:
            break
        yield 100
    out["local"] = got
'''


@pytest.mark.parametrize("level", ["strict", "maximum"])
def test_a_page_cannot_find_a_hidden_family_and_never_sees_the_key(run_ike, site, level):
    base = _plain_env()
    # the full and PostScript names of the script families, as the fonts carry them
    for line in _fc(base, "family", "fullname", "postscriptname"):
        family = line.split(":")[0].split(",")[0]
        if family.startswith("Noto Sans ") and not any(p in family + " " for p in (" CJK ", " UI ", " Mono ")):
            site.names += [n for part in line.split(":")[1:] for n in part.split("=", 1)[1].split(",")][:2]
    del site.names[120:]
    out = run_ike("STYLED = %r\n" % STYLED + STEPS % {"port": site.server_address[1], "count": len(site.names)},
                  settings={"shield_level": level}, timeout=180)
    assert out["hidden"] > 50, out["hidden"]
    assert out["key_in_masks"] == [] and out["key_in_scripts"] == []
    assert out["found_plain"] == [], out["found_plain"][:5]
    assert out["found_with_key"] > 0            # the fonts are there: only the key hides them
    assert out["found_styled"] == [], out["found_styled"][:5]
    assert out["found_styled_with_key"] > 50, out["found_styled_with_key"]
    assert out["local"] == [], [site.names[i] for i in out["local"]][:5]
    assert "fonts" in out["blocked"]
    # the interface: the family by its plain name, in the font chooser too
    assert out["interface"] == "Noto Sans Thai " + out["key"], out["interface"]
    assert "Noto Sans Thai" in out["chooser"] and not [n for n in out["chooser"] if out["key"] in n]
