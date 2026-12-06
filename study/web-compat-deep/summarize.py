"""Tables of the identity-consistency comparison (run_identity.py), for the
deep web-compatibility study (2026-12). Study material only.

  python3 summarize.py RESULTS_DIR > tables.md
"""

import json
import sys
from pathlib import Path

ORDER = ["bare-qt", "bare-qt-nohints", "ike-off", "ike-compatibility", "ike-balanced", "ike-kontrol", "ike-maximum",
         "ike-balanced-nofirefox"]
# what a page can test that only a Chromium (V8/Blink) has: a real Firefox
# answers the opposite (Firefox 161: no captureStackTrace, "fn@url" stacks,
# no deviceMemory/connection/performance.memory/webkitRequestFileSystem,
# -moz- CSS supported, no -webkit-app-region)
BLINK_TELLS = (("v8Stack", True), ("captureStackTrace", "function"), ("connection", True),
               ("webkitRequestFileSystem", True), ("performanceMemory", True), ("cssWebkitAppRegion", True),
               ("cssMoz", False), ("mozInnerScreenX", False))


def family(ua):
    if not isinstance(ua, str):
        return str(ua)[:30]
    if "Firefox/" in ua and "Chrome/" not in ua:
        return "Firefox " + ua.split("Firefox/")[1]
    if "QtWebEngine" in ua:
        return "Chrome %s +QtWebEngine" % ua.split("Chrome/")[1].split(" ")[0]
    if "Chrome/" in ua:
        return "Chrome " + ua.split("Chrome/")[1].split(" ")[0]
    return ua[:40]


def realm(f):
    if not isinstance(f, dict):
        return str(f)[:40]
    tells = sum(1 for k, v in BLINK_TELLS if f.get(k) == v)
    uad = "uaData" if f.get("uaData", "(absent)") != "(absent)" else "no uaData"
    return "%s, %s, %d/8 Blink tells" % (family(f.get("ua")), uad, tells)


def probe_rows(data):
    rows = []
    for r in data.get("results", []):
        host = r["url"].split("/")[2]
        p = r.get("probe")
        if not p or "n=2" not in r["url"]:
            continue
        w = p.get("webauthn", {})
        cv = p.get("canvas") or {}
        canvas = "/".join("%s" % ("=" if cv.get(k) else "≠") for k in ("exportsEqual", "readsEqual",
                                                                        "roundTripEqual")) if isinstance(cv, dict) else cv
        rows.append((host, realm(p["page"]), realm(p.get("dedicated")), realm(p.get("shared")),
                     realm(p.get("service")), w.get("caps", "") if isinstance(w, dict) else w, canvas))
    return rows


def header_rows(data):
    """For the second visit of each host: the document and the requests it caused."""
    rows = []
    for host in ("accounts.google.com", "www.example.test"):
        for req in data.get("server_log", []):
            if req["host"] != host or req["method"] != "GET":
                continue
            path = req["path"].split("?")[0]
            if path == "/probe.html" and "n=2" not in req["path"]:
                continue
            h = {k.lower(): v for k, v in req["headers"]}
            ch = sorted(k for k in h if k.startswith("sec-ch-ua"))
            empty = sorted(k for k in ch if h[k] == "")
            chromium = sorted(k for k in ch if "Chromium" in h[k] or (h[k] and k in (
                "sec-ch-ua-arch", "sec-ch-ua-bitness", "sec-ch-ua-platform-version", "sec-ch-ua-full-version")))
            rows.append((host, path, family(h.get("user-agent", "")), len(ch), ",".join(e[10:] or "ua" for e in empty)
                         or "-", ",".join(c[10:] or "ua" for c in chromium) or "-"))
    return rows


def main(folder):
    folder = Path(folder)
    print("## Realms (second visit)\n")
    print("| program | host | page | dedicated worker | shared worker | service worker | getClientCapabilities | canvas export/read/round trip |")
    print("|---|---|---|---|---|---|---|---|")
    for name in ORDER:
        f = folder / (name + ".json")
        if f.exists():
            for row in probe_rows(json.loads(f.read_text("utf-8"))):
                print("| %s | %s |" % (name, " | ".join(row)))
    print("\n## Requests (second visit): User-Agent and client hints\n")
    print("| program | host | path | User-Agent | Sec-CH-UA* sent | sent empty | naming the engine |")
    print("|---|---|---|---|---|---|---|")
    for name in ORDER:
        f = folder / (name + ".json")
        if f.exists():
            seen = set()
            for row in header_rows(json.loads(f.read_text("utf-8"))):
                key = row[:2] + row[2:]
                if key in seen:
                    continue
                seen.add(key)
                print("| %s | %s |" % (name, " | ".join(str(x) for x in row)))


if __name__ == "__main__":
    main(sys.argv[1])
