"""Experiment 3: ways to write N custom properties into a rule. usage: cssexp3.py PORT"""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
pg.call("Page.navigate", url="http://127.0.0.1:8000/pages/light.html")
time.sleep(3)
JS = r"""JSON.stringify((function(){
var res={};
[100,500,1700,5000].forEach(function(N){
  var decl='', add='';
  for (var i=0;i<N/3;i++){ decl+='--v'+i+':#'+(100000+i*7)%999999+';'; }
  for (var i=0;i<N/3;i++){ add+='--v'+i+':hsla(1,2%,3%,1);--ike-fg-v'+i+':hsla(4,5%,6%,1);--ike-bd-v'+i+':hsla(7,8%,9%,1);'; }
  var s=document.createElement('style'); s.textContent='.a{'+decl+'}'; document.head.appendChild(s);
  var r=s.sheet.cssRules[0], t0=performance.now(); r.style.cssText=r.style.cssText+add; var a=performance.now()-t0;
  s.textContent='.a{'+decl+'}'; r=s.sheet.cssRules[0];
  t0=performance.now(); var parts=add.split(';'); for (var k=0;k<parts.length;k++){var c=parts[k].indexOf(':'); if(c>0) r.style.setProperty(parts[k].slice(0,c), parts[k].slice(c+1));} var b=performance.now()-t0;
  s.textContent='.a{'+decl+'}';
  t0=performance.now(); s.sheet.insertRule('.a{'+decl+add+'}',1); var c=performance.now()-t0;
  var cs=new CSSStyleSheet(); t0=performance.now(); cs.replaceSync('.a{'+decl+add+'}'); var d=performance.now()-t0;
  s.textContent='.a{'+decl+'}'; r=s.sheet.cssRules[0];
  t0=performance.now(); r.style.cssText=decl+add; var e=performance.now()-t0;
  res[N]={cssText_append:a.toFixed(1),setProperty_each:b.toFixed(1),insertRule:c.toFixed(1),replaceSync:d.toFixed(1)};
  s.remove();
});
return res;})())"""
print(json.dumps(json.loads(pg.eval(JS)), indent=1))
