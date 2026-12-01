def steps(ike, qapp, out):
    from PyQt6.QtCore import QTimer

    from ike import pagefade
    orig = pagefade.PageFade._started
    def started(self):
        self._drop()
        QTimer.singleShot(0, lambda: orig(self))
    pagefade.PageFade._started = started
    # re-connect existing fades
    for w in ike.windows:
        for v in w.all_views():
            f = getattr(v, "ike_page_fade", None)
            if f is not None:
                try: v.page().loadStarted.disconnect(f._started)
                except Exception: pass
                v.page().loadStarted.connect(lambda f=f: started(f))
    yield 10**8
