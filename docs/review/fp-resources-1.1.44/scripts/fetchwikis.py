"""fetchwikis.py LIST FOLDER: the main page of each Wikipedia of LIST ("code url" lines), fetched
once and slowly, saved as FOLDER/code.html without its scripts, style sheets, pictures and
frames, so that showing it again asks the site for nothing: the real text of every language.
FOLDER/list.txt is the list for hooks/sites.py, with FOLDER served as /wiki/ by the local server."""
import re
import subprocess
import sys
import time
from pathlib import Path

folder = Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
STRIP = (r"<script\b.*?</script>", r"<link\b[^>]*>", r"<style\b.*?</style>", r"<img\b[^>]*>", r"<source\b[^>]*>",
         r"<iframe\b.*?</iframe>", r"<video\b.*?</video>", r"<audio\b.*?</audio>", r"<meta\b[^>]*http-equiv[^>]*>",
         r"\sstyle=\"[^\"]*url\([^\"]*\"", r"\ssrcset=\"[^\"]*\"")
for line in open(sys.argv[1]):
    code, url = line.split()
    target = folder / (code + ".html")
    if target.exists() and target.stat().st_size > 5000:
        continue
    got = subprocess.run(["curl", "-s", "-L", "-m", "40", "-A", "font-display-check/1.0 (one slow pass over main pages)",
                          url + "/"], capture_output=True)
    html = got.stdout.decode("utf-8", "replace")
    if "<title>" not in html or "suspect this request is automated" in html or len(html) < 5000:
        print("not fetched:", code, len(html), flush=True)
        time.sleep(20)
        continue
    for pattern in STRIP:
        html = re.sub(pattern, "", html, flags=re.S | re.I)
    target.write_text(html, "utf-8")
    time.sleep(1.5)
saved = sorted(page.stem for page in folder.glob("*.html"))
(folder / "list.txt").write_text("".join("%s http://127.0.0.1:8000/wiki/%s.html\n" % (code, code) for code in saved))
print("done", len(saved), flush=True)
