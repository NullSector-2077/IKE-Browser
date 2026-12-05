"""Real sites, one after the other (LIST: a file of "name url" lines): for each, how its own
text is drawn. Up to PIECES (150) pieces of the page's text are drawn on a canvas with the font of
their element (in I.K.E.'s own script world: no canvas noise), and each different character of
the page is drawn alone; the pictures' hashes are what two runs (before, after) are compared
by. Also: how many characters come out as the missing-glyph box, the console's errors, the
time of each load, processor and memory at the end, and a picture of the view for each site
(OUT.shots/name.jpg)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

READ = r"""(function () {
  var cv = document.createElement('canvas'); cv.width = 900; cv.height = 64;
  var x = cv.getContext('2d', {willReadFrequently: true});
  function pic(text, font, lang) {
    x.clearRect(0, 0, 900, 64); x.font = font; x.textBaseline = 'middle';
    try { if ('lang' in x) x.lang = lang || 'inherit'; } catch (e) {}
    x.fillText(text, 4, 32);
    var d = x.getImageData(0, 0, 900, 64).data, h = 2166136261;
    for (var p = 3; p < d.length; p += 4) { h ^= d[p]; h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16);
  }
  // the shorthand is empty where a part of it has no keyword (a stretch in per cent), and the
  // canvas would then keep the font of the piece before
  function fontOf(style) {
    return style.font || [style.fontStyle, style.fontWeight, style.fontSize, style.fontFamily].join(' ');
  }
  var body = document.body, bodyFont = fontOf(getComputedStyle(body)), bodyLang = document.documentElement.lang || '';
  var walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT), node, pieces = [], seen = {}, chars = {};
  while ((node = walker.nextNode())) {
    var el = node.parentElement, text = node.nodeValue.trim();
    if (!el || !text || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(el.tagName)) continue;
    for (var ch of text) if (ch.codePointAt(0) > 0x7f) chars[ch] = 1;
    if (pieces.length >= PIECES || !el.getClientRects().length) continue;
    text = Array.from(text).slice(0, 40).join('');
    var font = fontOf(getComputedStyle(el)), near = el.closest('[lang]'), lang = near ? near.lang : '';
    var key = text + '|' + font + '|' + lang;
    if (seen[key]) continue;
    seen[key] = 1;
    var hash = pic(text, font, lang);                // sets the font the width is then measured with
    pieces.push([text, font, lang, Math.round(x.measureText(text).width * 100) / 100, hash]);
  }
  var tofu = pic(String.fromCodePoint(0x378), bodyFont, bodyLang), boxes = [], each = {};
  Object.keys(chars).sort().forEach(function (ch) {
    var h = pic(ch, bodyFont, bodyLang); each[ch] = h;
    if (h === tofu) boxes.push(ch.codePointAt(0).toString(16));
  });
  return JSON.stringify({lang: bodyLang, font: bodyFont, pieces: pieces, chars: each, boxes: boxes,
    frames: document.querySelectorAll('iframe,frame,object,embed').length,
    webfonts: Array.from(document.fonts).filter(function (f) { return f.status === 'loaded'; }).length});
})()"""


def steps(ike, qapp, out):
    from PyQt6.QtCore import Qt

    from ike import webview
    win = ike.windows[0]
    win.resize(1280, 900)
    view = win.current_view()
    errors = []
    heard = webview.WebPage.javaScriptConsoleMessage

    def hear(page, level, message, line, source):
        if getattr(level, "value", level) == 2:                    # an error
            errors.append("%s (%s:%s)" % (str(message)[:200], str(source)[-60:], line))
        return heard(page, level, message, line, source)
    webview.WebPage.javaScriptConsoleMessage = hear
    yield 3000
    yield from c.wait_fonts(ike)
    shots = os.environ["IKE_TEST_OUT"] + ".shots"
    os.makedirs(shots, exist_ok=True)
    out["sites"] = {}
    settle = int(os.environ.get("SETTLE", "1800"))
    for line in open(os.environ["LIST"]):
        name, url = line.split()
        del errors[:]
        ms = yield from c.load(view, url, settle)
        try:
            read = json.loads((yield from c.js(view, READ.replace("PIECES", os.environ.get("PIECES", "150")), 1)) or "{}")
        except ValueError:
            read = {}
        read.update(load_ms=ms, errors=list(errors), url=(yield from c.js(view, "location.href")))
        out["sites"][name] = read
        view.grab().scaledToWidth(1280, Qt.TransformationMode.SmoothTransformation).save("%s/%s.jpg" % (shots, name), "JPG", 70)
    out["cpu"] = c.cpu()
    out["procs"] = c.procs()
