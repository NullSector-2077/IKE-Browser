# ruff: noqa  (a measuring script of the study, run by its own harness: names it uses come from there)
"""Writes the pages of the font-mask memory study into the current folder (served with
python3 -m http.server 8000 next to the audit's pages): facemem.html, facemem_frame.html and
three variants of the blank font (fontTools needed for those).
usage: python3 make_facemem.py /path/to/ike/resources/fingerprint.js

facemem.html?mode=M&n=N[&font=F][&frames=K][&gc=1] builds N FontFace objects in the page:
  none     nothing
  add      new FontFace(name, blank buffer, {unicodeRange: 'U+D800'}) added to document.fonts,
           as fingerprint.js makes its masks
  new      the same faces, kept but not added to document.fonts
  drop     the same faces, neither kept nor added (garbage)
  nodesc   kept, not added, no descriptors
  onename  added, all with one family name
  url      faces from url(data:...) (never loaded), added
font=F     the face's bytes fetched from F (f_blank.ttf, f_tiny.ttf, f_big.ttf, f_bad.bin)
frames=K   K same-origin frames, each building the same faces in its own document
gc=1       gc() twice at 3 s and 8 s (needs --js-flags=--expose-gc)"""
import base64, io, os, re, sys

src = open(sys.argv[1], encoding="utf-8").read()
B = re.search(r"var BLANK_FONT = '([^']+)'", src).group(1)
NAMES = re.search(r"var MASKED_FONTS = (\[[^\]]+\]);", src).group(1)
GC = "if(q.get('gc')&&window.gc){setTimeout(function(){gc();gc();},3000);setTimeout(function(){gc();gc();},8000);}"
PAGE = """<!doctype html><html><head><meta charset=utf-8><title>facemem</title></head><body><p>facemem</p><script>
var q=new URLSearchParams(location.search), mode=q.get('mode')||'none', n=+(q.get('n')||321), reps=+(q.get('reps')||1);
var B='%(B)s';
var NAMES=%(NAMES)s;
var bin=atob(B), u=new Uint8Array(bin.length); for(var k=0;k<bin.length;k++)u[k]=bin.charCodeAt(k);
window.keep=[];
function build(doc, FF){
  for(var i=0;i<n;i++){
    var name = mode==='onename' ? 'Masked X' : NAMES[i%%NAMES.length]+(i>=NAMES.length?' '+i:'');
    var f = mode==='nodesc' ? new FF(name, u.buffer) : new FF(name, u.buffer, {unicodeRange:'U+D800'});
    if(mode!=='drop') keep.push(f);
    if(mode!=='new'&&mode!=='drop'&&mode!=='nodesc') doc.fonts.add(f);
  }
}
function go(){ if(mode==='url'){ %(GC)s for(var i=0;i<n;i++){ var f=new FontFace(NAMES[i%%NAMES.length]+' '+i,'url(data:font/ttf;base64,'+B+')',{unicodeRange:'U+D800'}); keep.push(f); document.fonts.add(f);} return;} if(mode!=='none'){ for(var r=0;r<reps;r++) build(document, FontFace); } %(GC)s document.title='built '+keep.length+' '+keep.filter(function(f){return f.status==='loaded'}).length; }
if(q.get('font')) fetch(q.get('font')).then(function(r){return r.arrayBuffer()}).then(function(a){u=new Uint8Array(a); go();}); else go();
%(FRAMES)s
</script></body></html>"""
FRAMES = ("var fr=+(q.get('frames')||0);\nfor(var j=0;j<fr;j++){ var e=document.createElement('iframe'); "
          "e.src='facemem_frame.html?'+location.search.slice(1)+'&j='+j; e.width=100;e.height=50; document.body.appendChild(e);}")
open("facemem.html", "w").write(PAGE % {"B": B, "NAMES": NAMES, "GC": GC, "FRAMES": FRAMES})
open("facemem_frame.html", "w").write(PAGE % {"B": B, "NAMES": NAMES, "GC": GC, "FRAMES": "var fr=0;"})

blank = base64.b64decode(B)
open("f_blank.ttf", "wb").write(blank)
open("f_bad.bin", "wb").write(os.urandom(len(blank)))     # not a font: the face fails to decode
try:
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("fontTools missing: f_big.ttf and f_tiny.ttf not written")
f = TTFont(io.BytesIO(blank))                               # 16.6 kB: a long name record
f["name"].setName("X" * 8000, 5, 3, 1, 0x409)
o = io.BytesIO(); f.save(o); open("f_big.ttf", "wb").write(o.getvalue())
f = TTFont(io.BytesIO(blank))                               # 524 bytes: post format 3, one name
f["post"].formatType = 3.0
f["name"].names = [n for n in f["name"].names if n.nameID == 1][:1]
o = io.BytesIO(); f.save(o); open("f_tiny.ttf", "wb").write(o.getvalue())
