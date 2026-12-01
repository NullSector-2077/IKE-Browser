"""Save pages as rendered (outerHTML, scripts removed, a <base>): snap.py PORT OUTDIR name=url ..."""
import re
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
for a in sys.argv[3:]:
    name, url = a.split("=", 1)
    pg.call("Page.navigate", url=url); time.sleep(12)
    h = pg.eval("document.documentElement.outerHTML")
    h = re.sub(r"<script\b[^>]*>.*?</script>", "", h, flags=re.S | re.I)
    h = re.sub(r"<head([^>]*)>", r'<head\1><base href="%s">' % url, h, count=1, flags=re.I)
    open("%s/%s.html" % (sys.argv[2], name), "w").write("<!doctype html>" + h)
    print(name, len(h), h.count("<style"))
