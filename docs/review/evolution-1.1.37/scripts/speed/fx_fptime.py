def steps(ike, qapp, out):
    from PyQt6.QtWebEngineCore import QWebEngineScript

    from ike import polish
    polish.PARTS["page_fade"] = False
    sh = ike.shields
    def mk(name, src, like):
        d = QWebEngineScript(); d.setName(name); d.setSourceCode(src)
        d.setInjectionPoint(like.injectionPoint()); d.setWorldId(like.worldId()); d.setRunsOnSubFrames(True)
        return d
    def fix(p):
        sc = p.scripts()
        for s in list(sc.toList()):
            if s.name() == "content":
                sc.remove(s)
                sc.insert(mk("t0", "window.__t0=performance.now();", s))
                sc.insert(s)
                sc.insert(mk("t1", "window.__t1=performance.now();", s))
    for p in sh.profiles: fix(p)
    orig = sh.apply_settings
    def again(profile, *a, **k):
        r = orig(profile, *a, **k)
        for s in list(profile.scripts().toList()):
            if s.name() in ("t0", "t1"): profile.scripts().remove(s)
        fix(profile); return r
    sh.apply_settings = again
    yield 10**8
