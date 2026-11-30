exec(open("/opt/audit/hooks/common.py").read())
def steps(ike, qapp, out):
    yield 8000
    b = ike.blocker
    urls = ["https://en.wikipedia.org/wiki/Linux", "https://www.bbc.com/news", "https://www.ansa.it/", "https://www.amazon.it/",
            "https://www.repubblica.it/", "https://www.youtube.com/watch?v=x", "https://www.corriere.it/"]
    R = out.setdefault("cosmetic", [])
    for u in urls:
        m0 = mi()
        t = time.perf_counter()
        for i in range(5):
            css, exc, gh = b.cosmetic_css(u)
        dt = (time.perf_counter() - t) / 5 * 1000
        res = b.engine.url_cosmetic_resources(u)
        R.append({"url": u, "ms": round(dt, 2), "css_kB": round(len(css) / 1024, 1), "hide_selectors": len(res.hide_selectors),
                  "exceptions": len(exc), "injected_script_kB": round(len(res.injected_script) / 1024, 1)})
        yield 50
    # generic: typical class/id sets
    import random
    random.seed(1)
    classes = ["c%d" % i for i in range(3000)] + ["ad", "ads", "banner", "sponsor", "cookie"]
    ids = ["i%d" % i for i in range(1000)]
    t = time.perf_counter()
    for i in range(5):
        css = b.generic_css(classes, ids, set())
    out["generic_ms"] = round((time.perf_counter() - t) / 5 * 1000, 2)
    out["generic_css_kB"] = round(len(css) / 1024, 1)
    # request check cost
    t = time.perf_counter(); n = 0
    for i in range(2000):
        b.request_action("https://ads.example%d.com/pixel.gif?x=%d" % (i % 50, i), "https://www.bbc.com/news", "image"); n += 1
    out["request_action_us"] = round((time.perf_counter() - t) / n * 1e6, 1)
    # scriptlets per host
    t = time.perf_counter()
    for u in ["youtube.com", "www.bbc.com", "www.repubblica.it", "www.amazon.it"]:
        s = b.scriptlets.scripts_for(u)
    out["scriptlets_scripts_for_ms"] = round((time.perf_counter() - t) / 4 * 1000, 2)
    out["scriptlets_domains"] = len(b.scriptlets.by_domain)
    out["scriptlets_rules"] = sum(len(v) if hasattr(v, "__len__") else 1 for v in b.scriptlets.by_domain.values())
    # profile scripts sizes
    prof = ike.profile
    out["profile_scripts"] = [[s.name(), round(len(s.sourceCode()) / 1024, 1), int(s.injectionPoint().value), int(s.worldId()), s.runsOnSubFrames()] for s in prof.scripts().toList()]
