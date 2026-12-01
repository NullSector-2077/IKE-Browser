"""Writes heavy-ads.html and js/*.js into the current folder: tests/measure_perf.py's heavy page
(50 scripts of the site, 150 requests to ad servers, 200 pictures, 300 ad-like boxes)."""
import os

ADS = ["https://securepubads.g.doubleclick.net/tag/js/gpt.js?n=%d", "https://www.googletagmanager.com/gtm.js?id=GTM-%d",
       "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?x=%d", "https://www.google-analytics.com/collect?v=%d",
       "https://connect.facebook.net/en_US/fbevents.js?%d", "https://static.criteo.net/js/ld/publishertag.%d.js",
       "https://c.amazon-adsystem.com/aax2/apstag.js?%d", "https://sb.scorecardresearch.com/beacon.js?%d"]
os.makedirs("js", exist_ok=True)
for i in range(50):
    open("js/%d.js" % i, "w").write("window.__j%d=(%d*2);for(var k=0;k<2000;k++){window.__j%d+=k%%7}\n" % (i, i, i))
parts = ["<!doctype html><title>heavy</title><style>img{width:20px;height:20px}</style>"]
parts += ['<script src="js/%d.js"></script>' % i for i in range(50)]
for i in range(150):
    u = ADS[i % len(ADS)] % i
    parts.append('<script async src="%s"></script>' % u if i % 2 else '<img src="%s">' % u)
parts += ['<img src="img/i%d.png?h=%d">' % (i % 120, i) for i in range(200)]
parts += ['<div class="ad-slot banner-%d sponsored"><p>Article text %d</p></div>' % (i, i) for i in range(300)]
open("heavy-ads.html", "w").write("".join(parts))
