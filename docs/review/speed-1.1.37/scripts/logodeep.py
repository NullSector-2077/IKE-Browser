import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
pg.call("Page.navigate", url=sys.argv[2]); time.sleep(12)
JS = r"""JSON.stringify((function(){var s=document.querySelector('.nav-logo-base'),r=s.getBoundingClientRect();
var chain=[];for(var e=s;e;e=e.parentElement){var cs=getComputedStyle(e);chain.push([e.localName+(e.id?'#'+e.id:'')+'.'+(e.className||'').toString().replace(/\s+/g,'.').slice(0,60),cs.filter,cs.display,cs.mixBlendMode,cs.opacity]);if(chain.length>6)break;}
var top=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
var sheets=[];for(var i=0;i<document.styleSheets.length;i++){var sh=document.styleSheets[i];try{var l=sh.cssRules;for(var j=0;j<l.length;j++){var t=l[j].cssText;if(/nav-logo-base|nav-sprite/.test(t)&&/filter|background/.test(t))sheets.push((sh.href||(sh.ownerNode&&sh.ownerNode.className)||'inline').toString().slice(-50)+' :: '+t.slice(0,220));}}catch(e){}}
return {cls:s.className,chain:chain,top:top&&(top.localName+'.'+top.className),rules:sheets.slice(0,15)};})())"""
print(json.dumps(json.loads(pg.eval(JS)), indent=1))
