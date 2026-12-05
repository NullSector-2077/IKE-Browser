"""mklocal.py NAMES-FILE PAGES-FOLDER: the system's family names (NAMES-FILE, for
hooks/protect.py) and local.html, a page whose style sheet asks for every full and PostScript
name of the system's fonts with local(). Run outside I.K.E. (the system's own fontconfig)."""
import json
import subprocess
import sys
from pathlib import Path


def names(*elements):
    """Every name fontconfig lists under these elements, sorted."""
    out = subprocess.run(["fc-list", ":", *elements], capture_output=True, text=True, check=True).stdout
    found = set()
    for line in out.splitlines():
        for part in line.split(":"):
            found.update(n.strip() for n in part.split("=", 1)[-1].split(",") if n.strip())
    return sorted(found)


Path(sys.argv[1]).write_text("\n".join(names("family")) + "\n")
full = names("fullname", "postscriptname")
css = "\n".join('@font-face{font-family:"t%d";src:local("%s")}' % (i, n) for i, n in enumerate(full))
page = ("<!doctype html><html><head><meta charset=utf-8><style>%s</style></head><body><p>local</p>"
        "<script>window.NAMES = %s;</script></body></html>" % (css, json.dumps(full)))
(Path(sys.argv[2]) / "local.html").write_text(page)
