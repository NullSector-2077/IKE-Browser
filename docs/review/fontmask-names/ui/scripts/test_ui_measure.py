"""Local measurement only (not part of the suite): Qt layout and page rendering of many scripts at Kontrol.
Copy to tests/ to run; results go to $UIOUT/<variant>-*.json."""
import json
import os

SAMPLES = {
    "thai": "ภาษาไทย", "ethiopic": "ሰላም", "tamil": "தமிழ்", "devanagari": "हिन्दी", "telugu": "తెలుగు",
    "bengali": "বাংলা", "gujarati": "ગુજરાતી", "gurmukhi": "ਪੰਜਾਬੀ", "kannada": "ಕನ್ನಡ", "malayalam": "മലയാളം",
    "oriya": "ଓଡ଼ିଆ", "sinhala": "සිංහල", "lao": "ພາສາລາວ", "khmer": "ភាសាខ្មែរ", "myanmar": "မြန်မာဘာသာ",
    "georgian": "ქართული", "armenian": "Հայերեն", "hebrew": "עברית", "arabic": "العربية", "tibetan": "བོད་སྐད",
    "syriac": "ܣܘܪܝܝܐ", "thaana": "ދިވެހި", "cherokee": "ᏣᎳᎩ", "ucas": "ᐃᓄᒃᑎᑐᑦ", "mongolian": "ᠮᠣᠩᠭᠣᠯ",
    "tifinagh": "ⵜⴰⵎⴰⵣⵉⵖⵜ", "nko": "ߒߞߏ", "vai": "ꕙꔤ", "javanese": "ꦗꦮ", "balinese": "ᬩᬮᬶ", "olchiki": "ᱚᱞ",
    "chinese": "中文汉字", "japanese": "日本語ひらがな", "korean": "한국어", "emoji": "😀🎉👍",
    "cyrillic": "Русский", "greek": "Ελληνικά", "latin": "Hello World",
    "runic": "ᚠᚢᚦᚨᚱᚲ", "ogham": "ᚁᚂᚃ", "gothic": "𐌰𐌱𐌲", "linearb": "𐀀𐀁𐀂", "cuneiform": "𒀀𒀁𒀂",
    "hieroglyphs": "𓀀𓁐𓂀", "phoenician": "𐤀𐤁𐤂", "brahmi": "𑀅𑀆𑀇", "glagolitic": "ⰀⰁⰂ", "coptic": "ⲀⲂⲄ",
    "math": "𝔸𝔹ℂ∑∫", "symbols": "✓☀♞",
}
TOFU = "\U0010FFFD"
OUT = os.environ.get("UIOUT", "/tmp/uiout")
V = os.environ.get("FONTX_VARIANT", "") or "base"

QT_STEPS = r'''
SAMPLES = %r
def steps(ike, qapp, out):
    from PyQt6.QtGui import QTextLayout
    from PyQt6.QtCore import QTimer
    win = ike.windows[0]
    win.resize(1200, 800); win.show()
    f = win.font()
    out["font"] = f.family()
    for k, t in SAMPLES.items():
        lay = QTextLayout(t, f)
        lay.beginLayout(); ln = lay.createLine(); ln.setLineWidth(100000); lay.endLayout()
        runs = lay.glyphRuns()
        out[k] = {"notdef": sum(1 for r in runs for g in r.glyphIndexes() if g == 0),
                  "glyphs": sum(len(r.glyphIndexes()) for r in runs),
                  "families": sorted({r.rawFont().familyName() for r in runs}),
                  "width": round(ln.naturalTextWidth(), 2)}
    yield 500
    win.grab().save(%r)
'''

PAGE_STEPS = r'''
SAMPLES = %r
TOFU = %r
JS = """
(function(){
  var S = %%s, T = %%r, res = {};
  var cv = document.createElement('canvas'); cv.width = 80; cv.height = 80;
  var cx = cv.getContext('2d', {willReadFrequently: true});
  function draw(ch, font) {
    cx.clearRect(0,0,80,80); cx.font = font; cx.fillStyle = '#000'; cx.textBaseline = 'top';
    cx.fillText(ch, 4, 4);
    var d = cx.getImageData(0,0,80,80).data, h = 5381;
    for (var i = 3; i < d.length; i += 4) h = ((h * 33) ^ d[i]) >>> 0;
    return h;
  }
  Object.keys(S).forEach(function(k){
    var t = S[k], chars = Array.from(t);
    var span = document.createElement('span'); span.style.cssText = 'font:32px sans-serif;white-space:nowrap;position:absolute';
    span.textContent = t; document.body.appendChild(span);
    var tf = document.createElement('span'); tf.style.cssText = span.style.cssText; tf.textContent = T.repeat(chars.length); document.body.appendChild(tf);
    var w = span.getBoundingClientRect().width, wt = tf.getBoundingClientRect().width;
    var tofuHash = draw(T, '32px sans-serif'), miss = 0;
    chars.forEach(function(c){ if (draw(c, '32px sans-serif') === tofuHash) miss++; });
    cx.font = '32px sans-serif';
    res[k] = {width: Math.round(w*100)/100, tofuWidth: Math.round(wt*100)/100, chars: chars.length, missing: miss,
              canvasWidth: Math.round(cx.measureText(t).width*100)/100};
  });
  window.__ui = JSON.stringify(res);
})();
"""
def steps(ike, qapp, out):
    import json
    from PyQt6.QtCore import QUrl
    win = ike.windows[0]
    win.resize(1200, 800); win.show()
    v = win.current_view()
    v.setHtml("<title>ui</title><body style='margin:0'>", QUrl("https://www.example.org/"))
    yield 2500
    v.page().runJavaScript(JS %% (json.dumps(SAMPLES), TOFU), 0)
    got = {}
    for _ in range(300):
        yield 100
        v.page().runJavaScript("window.__ui || ''", 0, lambda r: got.__setitem__("r", r))
        if got.get("r"):
            break
    out["r"] = got.get("r")
'''


def _save(name, data):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "%s-%s.json" % (V, name)), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


def test_qt_layout(run_ike):
    out = run_ike(QT_STEPS % (SAMPLES, os.path.join(OUT, "%s-ui.png" % V)), settings={"shield_level": "strict"}, timeout=120)
    _save("qt", out)
    assert "error" not in out, out.get("error")


def test_pages(run_ike):
    out = run_ike(PAGE_STEPS % (SAMPLES, TOFU), settings={"shield_level": "strict"}, timeout=120)
    assert "error" not in out, out.get("error")
    _save("pages", json.loads(out["r"]))
