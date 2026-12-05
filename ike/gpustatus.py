"""Who draws what, in the web engine's own words: its report chrome://gpu, read for Settings' lines.

1.1.46 (the owner: "una riga che dice la verità ... e perché. Devo poterlo verificare io"): beside
"Use the graphics card for everything possible", the web pages, the new tab page's lights (WebGL) and
the videos each say "graphics card" or "processor" and why, as the engine itself reports it on
chrome://gpu, the page anyone can open in I.K.E. to check. The report is read in a hidden page of a
profile that keeps nothing (ask); what it says is turned into the lines here (verdicts), with no
words of I.K.E.'s own about what the engine does. Never the card's name: only what is drawn where.
"""

import re

from PyQt6 import sip
from PyQt6.QtCore import QTimer, QUrl

from . import cardlight

REPORT = "chrome://gpu"
WAIT_MS = 15000                 # the report not read by then: said so

# The report's headings, list items and table rows, through its shadow roots, as "H3|", "LI|" and
# "TR|" lines (a table row's cells joined by a tab)
READ = r"""(function () {
  var out = [];
  function text(n) { return n.textContent.trim().replace(/\s+/g, " "); }
  function walk(n) {
    if (n.shadowRoot) walk(n.shadowRoot);
    if (n.tagName === "H3" || n.tagName === "LI") out.push(n.tagName + "|" + text(n));
    if (n.tagName === "TR") out.push("TR|" + Array.prototype.map.call(n.children, text).join("\t"));
    for (var c = n.firstChild; c; c = c.nextSibling) walk(c);
  }
  walk(document.documentElement);
  return out;
})()"""

# each of Settings' lines: the report's features that must all be on the card, and the names its
# "Problems Detected" gives them
ITEMS = {"pages": (("Compositing", "Rasterization"), ("gpu_compositing", "rasterization")),
         "newtab": (("WebGL",), ("webgl",)),
         "video": (("Video Decode",), ("video_decode",))}
CODECS = (("h264", "H.264"), ("hevc", "HEVC"), ("vp8", "VP8"), ("vp9", "VP9"), ("av1", "AV1"))


def parse(lines):
    """The report as {"features": {name: status}, "problems": [text], "decode": [codec words], "renderer":
    what draws OpenGL for the engine, in its own words}."""
    out, part = {"features": {}, "problems": [], "decode": [], "renderer": ""}, ""
    for line in lines or ():
        kind, _, text = line.partition("|")
        text = text.lstrip("* ").strip()
        if kind == "H3":
            part = text.split(" =")[0].strip()
        elif kind == "LI" and part == "Graphics Feature Status" and ":" in text:
            name, _, status = text.partition(":")
            out["features"][name.strip()] = status.strip()
        elif kind == "LI" and part == "Problems Detected":
            out["problems"].append(text)
        elif kind == "TR" and text.lower().startswith("decode "):        # a video format the card decodes
            out["decode"].append(text.split("\t")[0].lower())
        elif kind == "TR" and text.startswith("GL_RENDERER"):
            out["renderer"] = text.partition("\t")[2]
    return out


def _on_card(status):
    return (status or "").lower().startswith("hardware accelerated")


def verdict(report, item, forced):
    """(on the card, why not or which codecs) for one of ITEMS, from parse()'s report. forced: the
    engine was asked to use the card (the switch on, as this run started). why: "" or "codecs" (the
    card's video formats then in the third place) on the card; else "unread", "soft" (no card the
    engine can use), "no_driver" (no video driver for it), "turned_off" (the engine's own choice or
    list), "refused" (turned off though it was asked) or "other" (the engine's own words third)."""
    features, names = ITEMS[item]
    statuses = [report["features"].get(f, "") for f in features]
    if not any(statuses):
        return False, "unread", ""
    problems = [p.lower() for p in report["problems"]]
    off = any("disabled features:" in p and re.search(r"\b(%s)\b" % "|".join(names), p) for p in problems)
    # the processor in a card's place: the engine counts it as a card once its list is set aside
    if any("software rendered" in p for p in problems) or not cardlight.is_card(report["renderer"]):
        return False, "soft", ""
    if all(_on_card(s) for s in statuses) and (item != "video" or report["decode"]):
        if item == "video":
            seen = " ".join(report["decode"])
            return True, "codecs", ", ".join(shown for word, shown in CODECS if word in seen)
        return True, "", ""
    if item == "video" and not report["decode"] and (forced or not off):
        return False, "no_driver", ""
    if off:
        return False, ("refused" if forced else "turned_off"), ""
    return False, "other", "; ".join(statuses)


def ask(parent, done):
    """Read the engine's report in a hidden page of a profile that keeps nothing; done(lines) once,
    with None where it could not be read in time. Nothing leaves the computer: the report is the
    engine's own page. All of it goes with parent (the page first, then its profile)."""
    from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
    profile = QWebEngineProfile()                    # off the record: no folder, nothing kept
    page = QWebEnginePage(profile, parent)
    profile.setParent(page)
    answered = []

    def answer(lines):
        # Settings closed before the report came: the page went with it, and nothing is left to tell
        if answered or sip.isdeleted(page):
            return
        answered.append(True)
        done(lines if isinstance(lines, list) else None)
        page.deleteLater()

    late, soon = QTimer(page), QTimer(page)
    for clock in (late, soon):
        clock.setSingleShot(True)
    late.timeout.connect(lambda: answer(None))
    soon.timeout.connect(lambda: page.runJavaScript(READ, answer))
    page.loadFinished.connect(lambda ok: soon.start(1500) if ok else answer(None))     # it fills itself in a moment
    late.start(WAIT_MS)
    page.load(QUrl(REPORT))
