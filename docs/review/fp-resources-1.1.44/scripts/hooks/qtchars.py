"""Every character of Unicode as I.K.E.'s own interface (Qt) draws it: the family and glyph
Qt chooses for each character, in the interface's font, its bold, monospace and serif, and in
four fonts asked for by name. A hidden family counts under its plain name. The result: a digest for each run of 128 code
points, how many characters have no glyph, the seconds taken; OUT.hashes holds every
character's family and glyph. Then every installed family asked for by its plain name."""
import hashlib
import os
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

SKIP = ("Cn", "Cs", "Co", "Cc")


def drawn(text, font, plain):
    """The families (plain names) and glyphs Qt lays text out with."""
    from PyQt6.QtGui import QTextLayout
    layout = QTextLayout(text, font)
    layout.beginLayout()
    layout.createLine()
    layout.endLayout()
    # Qt lists the runs of a line in no fixed order (it changes from one start to the next): by place
    runs = sorted(layout.glyphRuns(), key=lambda r: r.positions()[0].x() if r.positions() else 0)
    return ";".join("%s:%s" % (plain(r.rawFont().familyName()), ",".join(map(str, r.glyphIndexes()))) for r in runs)


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo

    from ike import fontallow
    plain = getattr(fontallow, "plain", lambda family: family)          # the base has no hidden names
    yield 3000
    yield from c.wait_fonts(ike)
    win = ike.windows[0]
    bold = QFont(win.font())
    bold.setBold(True)
    fonts = {"ui": win.font(), "ui-bold": bold, "monospace": QFont("monospace", 10), "serif": QFont("serif", 10)}
    # an interface font set by its name, as a desktop does
    fonts.update({name: QFont(name, 10) for name in ("Noto Sans", "DejaVu Sans", "Cantarell", "Liberation Sans")})
    cps = [cp for cp in range(0x20, 0x110000) if unicodedata.category(chr(cp)) not in SKIP]
    out["characters"] = len(cps)
    side = open(os.environ["IKE_TEST_OUT"] + ".hashes", "w")
    for name, font in fonts.items():
        began, ranges, missing, families = time.time(), {}, [], set()
        for n, cp in enumerate(cps):
            got = drawn(chr(cp), font, plain)
            ranges.setdefault(cp // 128 * 128, hashlib.sha1()).update(got.encode() + b" ")
            side.write("%s\t%04X\t%s\n" % (name, cp, got))
            families.update(run.split(":")[0] for run in got.split(";") if run)
            if got.endswith(":0") or ":0;" in got or ",0," in got:
                missing.append(cp)
            if n % 20000 == 0:
                yield 1
        out[name] = {"seconds": round(time.time() - began, 1), "missing": len(missing),
                     "missing_ranges": sorted({"%04X" % (cp // 128 * 128) for cp in missing}),
                     "families": sorted(families),
                     "ranges": {"%04X" % k: v.hexdigest()[:12] for k, v in ranges.items()}}
    side.close()
    # every installed family, asked for by its plain name: Qt must answer with that family itself
    wrong = []
    for family in map(str, QFontDatabase.families()):
        info = QFontInfo(QFont(plain(family), 10))
        if info.family() != family:
            wrong.append([plain(family), plain(info.family())])
    out["families_installed"] = len(QFontDatabase.families())
    out["by_name_wrong"] = wrong
