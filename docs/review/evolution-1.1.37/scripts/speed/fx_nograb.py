def steps(ike, qapp, out):
    from PyQt6.QtGui import QPixmap

    cls = None
    for w in ike.windows:
        for v in w.all_views():
            cls = type(v)
    def fake(self, *a):
        p = QPixmap(self.width(), self.height()); p.fill(); return p
    if cls is not None:
        cls.grab = fake
    yield 10**8
