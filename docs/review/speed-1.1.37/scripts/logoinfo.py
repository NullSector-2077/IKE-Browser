"""The top-left logo of a page: its element, how it is drawn, its colours. usage: logoinfo.py PORT URL"""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
pg.call("Page.navigate", url=sys.argv[2]); time.sleep(12)
JS = r"""JSON.stringify((function(){var out=[];
var els=document.querySelectorAll('#nav-logo, #nav-logo *, [id*=logo], [class*=logo]');
for(var i=0;i<els.length&&out.length<12;i++){var e=els[i],r=e.getBoundingClientRect();if(r.width<20||r.top>200||r.left>500)continue;
var cs=getComputedStyle(e);out.push({tag:e.localName,id:e.id,cls:(e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className||'').slice(0,80),
w:Math.round(r.width),h:Math.round(r.height),bg:cs.backgroundImage.slice(0,200),bpos:cs.backgroundPosition,bsize:cs.backgroundSize,
color:cs.color,fill:cs.fill,filter:cs.filter,src:(e.currentSrc||e.getAttribute('href')||'').slice(0,160)});}
return out;})())"""
for x in json.loads(pg.eval(JS)):
    print(x)
shot = pg.call("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": 420, "height": 120, "scale": 1})
import base64

open(sys.argv[3], "wb").write(base64.b64decode(shot["data"]))
