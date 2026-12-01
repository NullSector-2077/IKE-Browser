"""Experiment: the cost of CSSStyleDeclaration.setProperty on a page's own rules, per sheet.
usage: cssexp.py PORT URL"""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
pg.call("Page.navigate", url=sys.argv[2])
time.sleep(10)
JS = r"""JSON.stringify((function(){
var out=[], sheets=document.styleSheets;
for (var i=0;i<sheets.length;i++){
  var s=sheets[i], l; try{l=s.cssRules}catch(e){out.push({i:i,href:(s.href||'').slice(-40),cross:true});continue}
  var o=s.ownerNode, rec={i:i,owner:o?o.localName:'adopted',href:(s.href||'').slice(-40),rules:l.length,
     textlen:o&&o.localName==='style'?o.textContent.length:0, dataset:o&&o.attributes?Array.prototype.map.call(o.attributes,function(a){return a.name}).join(' '):''};
  var styleRules=[]; for (var j=0;j<l.length&&styleRules.length<200;j++){ if(l[j].style&&l[j].style.length) styleRules.push(l[j]); }
  if (styleRules.length){
    var t0=performance.now();
    for (var k=0;k<styleRules.length;k++){ var st=styleRules[k].style, n=st[0]; st.setProperty(n, st.getPropertyValue(n), st.getPropertyPriority(n)); }
    rec.n=styleRules.length; rec.us_per_set=Math.round((performance.now()-t0)*1000/styleRules.length);
  }
  out.push(rec);
}
return {sheets:out.length, styles:document.querySelectorAll('style').length, list:out};
})())"""
r = json.loads(pg.eval(JS))
print("sheets", r["sheets"], "style elements", r["styles"])
for x in r["list"]:
    if x.get("n") or x.get("cross"):
        print(x)
