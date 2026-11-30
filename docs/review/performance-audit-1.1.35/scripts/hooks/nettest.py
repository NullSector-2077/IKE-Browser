def steps(ike, qapp, out):
    yield 3000
    w = ike.windows[0]
    v = w.current_view() if hasattr(w, "current_view") else w.all_views()[0]
    out["methods"] = [m for m in dir(w) if not m.startswith("_")][:400]
    for url in ["https://example.com/", "https://en.wikipedia.org/wiki/Italy"]:
        v.load(__import__("PyQt6.QtCore", fromlist=["QUrl"]).QUrl(url))
        for i in range(60):
            yield 500
            if not getattr(v, "loading", False) and v.url().toString().startswith("http"):
                break
        out[url] = [v.title(), v.url().toString()]
