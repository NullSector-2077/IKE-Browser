"""The Dark Engine review of 1.1.34 on a real site (the owner: primfeed, a light site whose parts
stayed dark). Not part of the automatic tests: it needs the internet. For the copy of I.K.E. in
IKE_TEST_APP, with the Dark Engine on (and off, as the reference), each address is opened in a new
profile, photographed at three heights of the page, and its parts that read badly are listed: text
whose colour is below 3:1 on the background it is drawn on, an icon (a mask, an SVG) below 2:1.

    REVIEW_OUT=DIR REVIEW_NAME=new IKE_TEST_APP=. python3 -m pytest -q tests/dark_engine/review_live.py
    REVIEW_LIVE_PROXY=http://host:port   the browser's proxy, where the network needs one
"""

import json
import os
import shutil
from pathlib import Path

import pytest
from conftest import screen
from test_security import JS

OUT = Path(os.environ.get("REVIEW_OUT", "/tmp/ike-dark-review"))
NAME = os.environ.get("REVIEW_NAME", "run")
URLS = [u for u in os.environ.get("REVIEW_URLS", "").split() if u] or [
    "https://www.primfeed.com/", "https://www.primfeed.com/fameshed", "https://www.primfeed.com/backbone",
    "https://www.primfeed.com/login", "https://prmfd.co/p/Y7wK8QSAWtLQ", "https://docs.primfeed.com/"]

AUDIT = r'''
function lin(v) { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
function lum(c) { return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]); }
function rgb(s) { var m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(s || ''); return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null; }
function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
function ground(el) {           // the colour drawn behind an element ('img' when a picture is there)
  for (var x = el; x && x.nodeType === 1; x = x.parentElement) {
    var s = getComputedStyle(x);
    if (s.backgroundImage !== 'none' && x !== el) return 'img';
    var c = rgb(s.backgroundColor);
    if (c && c[3] > 0.5) return c;
  }
  var r = rgb(getComputedStyle(document.documentElement).backgroundColor);
  return r && r[3] > 0.5 ? r : [255, 255, 255, 1];
}
function name(el) { return el.localName + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).slice(0, 3).join('.') : ''); }
var bad = [], seen = 0, all = document.querySelectorAll('body *');
for (var i = 0; i < all.length && seen < 4000; i++) {
  var e = all[i], r = e.getBoundingClientRect();
  if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight * 4) continue;
  var s = getComputedStyle(e);
  if (s.visibility === 'hidden' || +s.opacity < 0.3) continue;
  seen++;
  var words = '';
  for (var c = e.firstChild; c; c = c.nextSibling) if (c.nodeType === 3) words += c.data;
  words = words.trim();
  var g;
  if (words) {
    var fg = rgb(s.color); g = ground(e);
    if (fg && fg[3] > 0.3 && g !== 'img' && ratio(fg, g) < 3) bad.push(['text', name(e), words.slice(0, 40), s.color, 'rgb(' + g.slice(0, 3) + ')', +ratio(fg, g).toFixed(2), Math.round(r.top)]);
  }
  if (s.maskImage && s.maskImage !== 'none' && r.width <= 64 && r.height <= 64) {
    var ic = rgb(s.backgroundColor); g = ground(e.parentElement || e);
    if (ic && ic[3] > 0.3 && g !== 'img' && ratio(ic, g) < 2) bad.push(['mask icon', name(e), '', s.backgroundColor, 'rgb(' + g.slice(0, 3) + ')', +ratio(ic, g).toFixed(2), Math.round(r.top)]);
  }
  if (e.localName === 'svg' && r.width <= 64 && r.height <= 64) {
    var paint = e.querySelector('path,circle,rect,polygon,use') || e, ps = getComputedStyle(paint);
    var f = rgb(ps.fill !== 'none' ? ps.fill : ps.stroke); g = ground(e);
    if (f && f[3] > 0.3 && g !== 'img' && ratio(f, g) < 2) bad.push(['svg icon', name(e), '', ps.fill + ' / ' + ps.stroke, 'rgb(' + g.slice(0, 3) + ')', +ratio(f, g).toFixed(2), Math.round(r.top)]);
  }
}
var de = document.documentElement, themeRules = {media: 0, sel: {}, sample: []};
Array.prototype.forEach.call(document.styleSheets, function (sh) {
  var l; try { l = sh.cssRules; } catch (e) { return; }
  (function walk(list) { for (var i = 0; i < list.length; i++) { var r = list[i];
    if (r.media && /prefers-color-scheme:\s*dark/.test(r.media.mediaText)) themeRules.media++;
    if (r.selectorText) { var m = r.selectorText.match(/\.dark\b|\[data-[\w-]*(theme|mode|scheme)[^\]]*\]|\.theme-[\w-]+|:root\.[\w-]+/g);
      if (m) m.forEach(function (x) { themeRules.sel[x] = (themeRules.sel[x] || 0) + 1; if (themeRules.sample.length < 5) themeRules.sample.push(r.cssText.slice(0, 160)); }); }
    if (r.cssRules) walk(r.cssRules); } })(l);
});
var store = {}; try { for (var k = 0; k < localStorage.length; k++) { var key = localStorage.key(k); if (/theme|dark|mode|scheme|color/i.test(key)) store[key] = String(localStorage.getItem(key)).slice(0, 60); } } catch (e) {}
return {themeRules: themeRules, store: store, url: location.href, title: document.title, looked: seen, bad: bad, prefersDark: matchMedia('(prefers-color-scheme: dark)').matches,
        htmlClass: String(de.className), dataTheme: de.getAttribute('data-theme'), bodyClass: String(document.body.className).slice(0, 80),
        scheme: getComputedStyle(de).colorScheme, metaScheme: (document.querySelector('meta[name=color-scheme]') || {}).content || null,
        body: getComputedStyle(document.body).backgroundColor, html: getComputedStyle(document.documentElement).backgroundColor};
'''

# what is drawn in the middle of the window, with its ancestors (to tell what stayed light)
PROBE = r"""JSON.stringify((function(){var out=[],e=document.elementFromPoint(innerWidth/2,innerHeight/2);
  for(var i=0;e&&i<6;i++,e=e.parentElement){var s=getComputedStyle(e),r=e.getBoundingClientRect();
  out.push([e.localName+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\s+/).slice(0,2).join('.'):''),
  Math.round(r.width)+'x'+Math.round(r.height),s.backgroundColor,s.backgroundImage.slice(0,90),(e.currentSrc||e.src||'').slice(0,90),
  e.naturalWidth||'',s.filter]);}return out;})())"""

STEPS = JS + r'''
import os
URLS = __URLS__
OUTDIR = "__OUTDIR__"
AUDIT = __AUDIT__
PROBE = __PROBE__
EXTRA = __EXTRA__
WAIT = __WAIT__

def steps(ike, qapp, out):
    if __DARKPREF__:                                   # a desktop in its dark theme
        from PyQt6.QtCore import Qt
        qapp.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    view = ike.windows[0].current_view()
    if __BODYCLASS__:                                  # the site's own dark theme, as a signed-in reader has it
        from PyQt6.QtWebEngineCore import QWebEngineScript
        sc = QWebEngineScript()
        sc.setName("review-body-class")
        sc.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        sc.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        sc.setSourceCode("(function(){function go(){if(document.body){document.body.classList.add(%s);return true}}"
                         "if(!go()){var o=new MutationObserver(function(){if(go())o.disconnect()});"
                         "o.observe(document,{childList:true,subtree:true})}})();" % json.dumps(__BODYCLASS__))
        view.page().scripts().insert(sc)
    yield 800
    for origin, key, value in __STORE__:               # a choice the site keeps (its own dark theme)
        yield from load(view, origin)
        yield 1500
        yield from js(view, "localStorage.setItem(%s, %s); 1" % (json.dumps(key), json.dumps(value)))
    for n, url in enumerate(URLS):
        ok = yield from load(view, url)
        yield WAIT
        rec = out[url] = {"ok": ok}
        v = yield from js(view, "JSON.stringify((function(){" + AUDIT + "})())")
        rec["audit"] = json.loads(v) if v else None
        box = {}
        view.page().runJavaScript("JSON.stringify(window.__ikeDEStats || null)", 1, lambda r: box.setdefault("r", r))
        for _ in range(100):
            if "r" in box:
                break
            yield 20
        rec["stats"] = json.loads(box.get("r") or "null")
        if EXTRA:                                      # a question of the study about this page
            rec["extra"] = yield from js(view, "JSON.stringify((function(){" + EXTRA + "})())")
        for k in range(3):
            view.grab().toImage().save(os.path.join(OUTDIR, "p%d_%d.png" % (n, k)))
            rec.setdefault("centre", []).append((yield from js(view, PROBE)))
            yield from js(view, "window.scrollBy(0, innerHeight * 0.9); 1")
            yield 1500
'''


@pytest.mark.parametrize("mode", ["on", "off"])
def test_live(run_ike, tmp_path, mode):
    outdir = OUT / NAME / ("live-" + mode)
    outdir.mkdir(parents=True, exist_ok=True)
    nss = Path.home() / ".pki"
    if nss.is_dir():                                   # the network's own certificate authority, if any
        shutil.copytree(nss, tmp_path / "home" / ".pki", dirs_exist_ok=True)
    env = screen(tmp_path, 1280, 900)
    flags = ["--no-sandbox"]
    if os.environ.get("REVIEW_LIVE_PROXY"):
        flags.append("--proxy-server=" + os.environ["REVIEW_LIVE_PROXY"])
    if os.environ.get("REVIEW_LIVE_DARK"):              # the system asks the pages for their dark theme
        flags.append("--blink-settings=preferredColorScheme=0")
    env["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(flags)
    script = (STEPS.replace("__URLS__", json.dumps(URLS)).replace("__OUTDIR__", str(outdir))
              .replace("__AUDIT__", json.dumps(AUDIT)).replace("__PROBE__", json.dumps(PROBE))
              .replace("__WAIT__", str(int(os.environ.get("REVIEW_LIVE_WAIT", "6000"))))
              .replace("__EXTRA__", json.dumps(os.environ.get("REVIEW_LIVE_JS", ""))).replace("__STORE__", json.dumps([x.split("|") for x in os.environ.get("REVIEW_LIVE_STORE", "").split() if x]))
              .replace("__BODYCLASS__", json.dumps(os.environ.get("REVIEW_LIVE_BODYCLASS", "")))
              .replace("__DARKPREF__", repr(bool(os.environ.get("REVIEW_LIVE_DARK")))))
    settings = {"dark_mode": "on" if mode == "on" else "off", "dark_engine": "ike"}
    if os.environ.get("REVIEW_LIVE_DARK"):
        settings["ui_scheme"] = "dark"                 # I.K.E.'s own dark interface: pages are asked for theirs
    out = run_ike(script, settings=settings, env=env, timeout=600, internal_errors=True)
    out.pop("_stderr", None)
    (outdir / "live.json").write_text(json.dumps(out, indent=1), "utf-8")
