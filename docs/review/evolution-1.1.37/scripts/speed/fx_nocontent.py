def steps(ike, qapp, out):
    from ike import polish
    polish.PARTS["page_fade"] = False
    sh = ike.shields
    sizes = {}
    for p in sh.profiles:
        sc = p.scripts()
        for s in list(sc.toList()):
            sizes[s.name()] = len(s.sourceCode())
            if s.name() in ("content",):
                sc.remove(s)
    print("SCRIPTS", sizes, flush=True)
    # keep removing after settings re-apply
    orig = sh.apply_settings
    def again(profile, *a, **k):
        r = orig(profile, *a, **k)
        for s in list(profile.scripts().toList()):
            if s.name() == "content":
                profile.scripts().remove(s)
        return r
    sh.apply_settings = again
    yield 10**8
