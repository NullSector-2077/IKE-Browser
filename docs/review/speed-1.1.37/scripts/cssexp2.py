"""Experiment 2: the cost of a real change (setProperty with a new value) on a page's rules, per sheet,
alone and with a style read (getComputedStyle) after each write. usage: cssexp2.py PORT URL"""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
pg.call("Page.navigate", url=sys.argv[2])
time.sleep(12)
JS = r"""JSON.stringify((function(){
var out=[], sheets=document.styleSheets;
function pick(l){var a=[];for(var j=0;j<l.length&&a.length<40;j++){var r=l[j];if(r.style&&r.style.getPropertyValue('color'))a.push(r)}return a}
for (var i=0;i<sheets.length;i++){
  var s=sheets[i], l; try{l=s.cssRules}catch(e){continue}
  var rs=pick(l); if(!rs.length) continue;
  var o=s.ownerNode, rec={i:i,rules:l.length,textlen:o&&o.localName==='style'?o.textContent.length:-1,n:rs.length};
  var t0=performance.now();
  for (var k=0;k<rs.length;k++) rs[k].style.setProperty('color','rgb(1,2,'+(k%200)+')');
  rec.write_us=Math.round((performance.now()-t0)*1000/rs.length);
  t0=performance.now();
  for (var k=0;k<rs.length;k++){ rs[k].style.setProperty('color','rgb(3,2,'+(k%200)+')'); getComputedStyle(document.body).color; }
  rec.write_read_us=Math.round((performance.now()-t0)*1000/rs.length);
  out.push(rec);
}
var t0=performance.now(); for (var k=0;k<20;k++){ document.body.style.setProperty('--x', k); getComputedStyle(document.body).color; }
return {list:out, inline_write_read_us:Math.round((performance.now()-t0)*1000/20)};
})())"""
for world in ("main",):
    r = json.loads(pg.eval(JS))
    for x in r["list"]:
        print(x)
    print("inline write+read us", r["inline_write_read_us"])
