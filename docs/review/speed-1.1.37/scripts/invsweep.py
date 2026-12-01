"""Sites with invert rules in Dark Reader's lists: which elements the rule reaches, which the engine spares
(a light mark already), and a picture of the page's top. usage: invsweep.py PORT OUTDIR URL..."""
import base64
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
out = sys.argv[2]
for i, url in enumerate(sys.argv[3:]):
    pg.call("Page.navigate", url=url); time.sleep(14)
    js = r"""JSON.stringify((function(){var s=document.querySelectorAll('.ike-de-noinv'),o=[];
    for(var i=0;i<s.length&&i<10;i++){var r=s[i].getBoundingClientRect();o.push([s[i].localName+'.'+String(s[i].className).slice(0,50),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]);}
    var inv=0;document.querySelectorAll('*').forEach(function(e){if(/invert\(1\)/.test(getComputedStyle(e).filter))inv++;});
    return {spared:s.length, inverted:inv, list:o};})())"""
    try:
        r = json.loads(pg.eval(js))
    except Exception as e:
        r = {"error": str(e)[:100]}
    shot = pg.call("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": 1280, "height": 260, "scale": 1})
    open("%s/top_%02d.png" % (out, i), "wb").write(base64.b64decode(shot["data"]))
    print(i, url, json.dumps(r), flush=True)
