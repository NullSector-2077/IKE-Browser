"""1.1.44 (docs/review/fp-resources-1.1.44/README.md): at Kontrol and Maximum no page
can ask for an installed family by its name (ike/fontallow.py).

Each was a name a page could ask for, so fingerprint.js made a mask for it in
every document and frame: 255 masks, most of what the protection cost there;
and a mask never hid a family asked for in bold or italic, nor from a style
sheet's local() or a shared worker. Two rules of I.K.E.'s fontconfig file: a
key (128 random bits of this computer, kept in the file) in the family name
of the Noto families of a single script and in every font's full and
PostScript names; and a page's request that names an allowed family turned
into one for a name no font has. Checked here: the key stays from one start to
the next; fontconfig refuses a page's request and answers the interface's and
the PDF viewer's as before; no mask and no script given to a page carries the
key, and no refused family has a mask; a page finds none of the families by
their plain names (regular, bold or italic), a style sheet's local() loads
none of their fonts, a shared worker finds none; the list of the local fonts
is refused while names are hidden; I.K.E.'s interface still finds the hidden
families by their plain names, and its font chooser shows those.

SIMULATION: a local server with a page whose own style sheet asks for fonts
with local(), and a worker's script that measures text.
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
    for family in ("DejaVu Sans", "Liberation Serif", "Noto Sans", "noto sans cjk jp", "Cantarell", "Source Han Sans",
                   "WenQuanYi Micro Hei", "Arimo", "Cousine", "Tinos"):
        assert fontallow.refused(family), family
    for family in ("Arial", "Times New Roman", "Courier New", "Monospace", "Sans", "Serif", "Comic Sans MS"):
        assert not fontallow.refused(family), family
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
    assert not fontallow.refused("DejaVu Sans")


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


def _hiding_env(tmp_path):
    """The system's fontconfig (or the test is skipped) and I.K.E.'s at Kontrol, with its key."""
    base = _plain_env()
    from ike import fontallow
    env = dict(base)
    (tmp_path / "cfg").mkdir()
    fontallow.apply("strict", tmp_path / "cfg", env, cache_dir=tmp_path / "cache")
    return base, env, fontallow._key


def test_a_script_family_is_hidden_and_a_named_one_keeps_its_name(tmp_path):
    base, env, key = _hiding_env(tmp_path)
    from ike import fontallow
    names = set(_fc(env, "family"))
    hidden = {n for n in names if n.endswith(" " + key)}
    assert "Noto Sans Thai " + key in hidden and "Noto Sans Thai" not in names
    assert "Noto Sans" in names
    for n in names - hidden:        # a Noto family left with its name is one of the named ones
        assert (not n.startswith("Noto ") or n in fontallow.NAMED
                or any(part in n + " " for part in fontallow.NAMED_PARTS)), n
    # every full and PostScript name a font has carries the key (a style sheet's local()), a
    # hidden family's name too
    for line in _fc(env, "family", "fullname", "postscriptname"):
        family, _, others = line.partition(":")
        assert line.count(key) == family.endswith(key) + others.count("name="), line
    # every script found before is still found
    for cp in ("0915", "0e01", "1200", "1780", "0d9a", "1000", "0f40", "13a0", "4e2d", "0628", "13000"):
        if _fc(base, "charset=" + cp, "family"):
            assert _fc(env, "charset=" + cp, "family"), cp


def _match(env, request):
    """The family fontconfig answers `request` with."""
    return subprocess.run(["fc-match", request, "family"], env=env, capture_output=True, text=True,
                          timeout=120).stdout.strip()


def test_a_request_by_name_is_refused_to_a_page_only(tmp_path):
    base, env, key = _hiding_env(tmp_path)
    installed = set(_fc(base, "family"))
    asked = [f for f in ("DejaVu Sans", "DejaVu Serif", "Liberation Sans", "Liberation Mono", "Noto Sans",
                         "Noto Serif", "Noto Sans Mono", "Noto Sans CJK JP", "Noto Color Emoji", "Cantarell")
             if f in installed]
    assert "Noto Sans" in asked
    for family in asked + ["Arimo", "Tinos", "Cousine", "Noto Sans Thai", "notosans", "DEJAVU SANS"]:
        # the engine's request for a page's text (scalable, a width): a hidden family answers,
        # which the engine does not take for the name asked
        for style in ("", ":weight=200", ":slant=100"):
            got = _match(env, family + ":scalable=true:width=100" + style)
            assert got.endswith(" " + key), (family, style, got)
    for family in asked:
        assert _match(env, family) == family                                    # Qt's (the interface)
        assert _match(env, family + ":scalable=true:lang=en") == family         # the PDF viewer's
        assert _match(env, family + ":scalable=true:lang=en:weight=200") == family
    # the engine's generic families and the system's alias names answer as before
    for name in ("Arial", "Times New Roman", "Courier New", "Monospace", "Sans", "Serif", "Helvetica", ""):
        request = name + ":scalable=true:width=100"
        assert _match(env, request) == _match(base, request), name


@pytest.fixture
def site():
    """A page whose own style sheet asks for the fonts named in site.names with local(), and
    /worker.js."""
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            css = "".join('@font-face{font-family:"t%d";src:local("%s")}' % (i, n) for i, n in enumerate(H.names))
            body = ("<!doctype html><meta charset=utf-8><style>%s</style><body>fonts</body>" % css).encode()
            if self.path == "/worker.js":
                body = WORKER.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript" if self.path == "/worker.js" else "text/html; charset=utf-8")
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


# A worker loaded from an address (no script of I.K.E.'s runs in a shared one): the families whose
# text measures unlike the generic fonts'
WORKER = r"""function run(names) {
  var x = new OffscreenCanvas(10, 10).getContext('2d'), s = 'mmmmmmmmmmlli1WQ@#%&ABCxyz';
  function w(f) { x.font = '72px ' + f; return x.measureText(s).width; }
  return names.filter(function (n) {
    return ['monospace', 'serif', 'sans-serif'].some(function (b) { return w('"' + n + '",' + b) !== w(b); });
  });
}
self.onconnect = function (e) { var p = e.ports[0]; p.onmessage = function (m) { p.postMessage(run(m.data)); }; };
"""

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
    families = [str(f) for f in QFontDatabase.families()]
    # every family nobody can ask for, by its plain name: the hidden ones and the refused ones
    asked = [fontallow.plain(f) for f in families if fontallow.hidden(f) or fontallow.refused(f)]
    out["hidden"] = len([f for f in families if fontallow.hidden(f)])
    out["asked"] = len(asked)
    out["key"] = key
    out["masks"] = list(fontcheck.findable() or [])
    out["asked_in_masks"] = sorted(set(out["masks"]) & set(asked))
    out["key_in_masks"] = [n for n in out["masks"] if key in n]
    win = ike.windows[0]
    view = win.current_view()
    out["key_in_scripts"] = [s.name() for s in view.page().profile().scripts().toList() if key in s.sourceCode()]
    out["blocked"] = sorted(webview.blocked_kinds(ike.config))
    out["interface"] = QFontInfo(QFont("Noto Sans Thai")).family()
    view.load(QUrl(URL))
    for _ in range(600):
        out["page"] = yield from ask(view, "document.readyState + ' ' + location.href")
        if out["page"] == "complete " + URL:
            break
        yield 50
    out["found_plain"] = yield from ask(view, fontcheck.DETECT %% json.dumps(asked))
    # the measure does work on this page: the engine's own family for monospace answers everywhere
    out["found_always"] = yield from ask(view, fontcheck.DETECT %% json.dumps(["Monospace"]))
    # with the key, which no page has: only the family a refused request goes on to can answer
    landing = ["%%s %%s" %% (name, key) for name in fontallow.LANDING]
    out["found_with_key"] = yield from ask(view, fontcheck.DETECT %% json.dumps(landing))
    scripts = "".join(chr(cp) for cp in range(0x370, 0xD800, 0x20))     # a character of every 32
    out["found_styled"] = yield from ask(view, STYLED %% (json.dumps(asked), json.dumps(scripts)))
    yield from ask(view, """(async function () {
      var ok = [];
      for (var i = 0; i < %(count)d; i++) {
        try { var f = await document.fonts.load('12px "t' + i + '"'); if (f.length && f[0].status === 'loaded') ok.push(i); }
        catch (e) {}
      }
      window.localLoaded = ok;
    })(); 1""")
    out["local"] = yield from answer(view, "localLoaded")
    yield from ask(view, """(function (names) {
      try {
        var w = new SharedWorker('/worker.js');
        w.onerror = function () { window.workerFound = 'not started'; };
        w.port.onmessage = function (e) { window.workerFound = e.data; };
        w.port.start(); w.port.postMessage(names);
      } catch (e) { window.workerFound = 'not started'; }
    })(%%s); 1""" %% json.dumps(asked))
    out["worker"] = yield from answer(view, "workerFound")
    editor = ThemeEditor(ike, "system", win)
    out["chooser"] = [editor.family.itemText(i) for i in range(editor.family.count())]
    editor.deleteLater()


def answer(view, name):
    """window[name] of the page, once the page has set it."""
    for _ in range(300):
        got = yield from ask(view, "window.%%s || null" %% name)
        if got is not None:
            return got
        yield 100
    return None
'''


def _local_names(base, count):
    """`count` of the system's full and PostScript font names, spread over every family."""
    names = set()
    for line in _fc(base, "fullname", "postscriptname"):
        for part in line.split(":"):
            names.update(n.strip() for n in part.split("=", 1)[-1].split(",") if n.strip())
    names = sorted(names)
    return names[::max(1, len(names) // count)][:count]


@pytest.mark.parametrize("level", ["strict", "maximum"])
def test_a_page_cannot_find_a_family_by_its_name_and_never_sees_the_key(run_ike, site, level):
    site.names += _local_names(_plain_env(), 150)
    url = "http://127.0.0.1:%d/" % site.server_address[1]
    out = run_ike("STYLED = %r\nURL = %r\n" % (STYLED, url) + STEPS % {"count": len(site.names)},
                  settings={"shield_level": level}, timeout=240)
    assert out["page"] == "complete " + url, out["page"]
    assert out["hidden"] > 50 and out["asked"] > out["hidden"] + 10, (out["hidden"], out["asked"])
    assert out["key_in_masks"] == [] and out["key_in_scripts"] == []
    assert out["asked_in_masks"] == [] and len(out["masks"]) < 10, out["masks"]
    assert out["found_plain"] == [], out["found_plain"][:5]
    assert out["found_always"] == ["Monospace"]
    assert len(out["found_with_key"]) < 2, out["found_with_key"]
    assert out["found_styled"] == [], out["found_styled"][:5]
    assert out["local"] == [], [site.names[i] for i in out["local"]][:5]
    # a shared worker from an address finds none (Maximum does not start one)
    assert out["worker"] == ("not started" if level == "maximum" else []), out["worker"]
    assert "fonts" in out["blocked"]
    # the interface: the family by its plain name, in the font chooser too
    assert out["interface"] == "Noto Sans Thai " + out["key"], out["interface"]
    assert "Noto Sans Thai" in out["chooser"] and not [n for n in out["chooser"] if out["key"] in n]
