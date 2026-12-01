def steps(ike, qapp, out):
    from PyQt6.QtWebEngineCore import QWebEngineScript

    from ike import polish
    polish.PARTS["page_fade"] = False
    sh = ike.shields
    for p in sh.profiles:
        sc = p.scripts()
        for s in list(sc.toList()):
            if s.name() == "content":
                d = QWebEngineScript(); d.setName("dup")
                d.setSourceCode("if(window.__never_set__){" + s.sourceCode() + "\n}")
                d.setInjectionPoint(s.injectionPoint()); d.setWorldId(s.worldId()); d.setRunsOnSubFrames(True)
                sc.insert(d)
    yield 10**8
