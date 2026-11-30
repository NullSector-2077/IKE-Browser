"""N tabs of local pages in falkon/minimal via command line. usage: tabs_ext.py BROWSER N OUT"""
import sys, subprocess
b, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
import os
pages = os.environ.get("PAGES", "light.html,images.html,heavy-dom.html,dynamic.html,iframes.html,bigcss.html").split(",")
urls = ["http://127.0.0.1:8000/%s?t=%d" % (pages[i % len(pages)], i) for i in range(n)]
subprocess.run(["python3", "/opt/audit/bin/bench.py", b, out, "--settle", str(30 + n * 1.2), "--idle", "15", "--urls"] + urls)
