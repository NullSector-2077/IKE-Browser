"""How long a start takes: from the process's own start to the first window ready for the hook,
and until the font check has finished (Kontrol and Maximum)."""
import time

import psutil


def steps(ike, qapp, out):
    from ike import fontcheck
    began = psutil.Process().create_time()
    out["window_s"] = round(time.time() - began, 2)
    strict = ike.config["shield_level"] in ("strict", "maximum")
    while strict and fontcheck.findable() is None and time.time() - began < 120:
        yield 100
    out["fonts_s"] = round(time.time() - began, 2) if strict else None
    yield 500
