"""I.K.E.'s page for a site that cannot be reached (ike/errorpage.py) follows the
direction of the interface language: with one written from right to left
(Arabic, Hebrew, Persian...) the title, the text, the warning sign and the
button start from the right; the address and the engine's own error words
stay from left to right. With the other languages nothing changes.

SIMULATION: an address of this computer where nothing answers.
"""

import socket

import pytest

STEPS = r'''
import json

LOOK = """(function () {
  function box(q) { var r = document.querySelector(q).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; }
  function way(q) { return getComputedStyle(document.querySelector(q)).direction; }
  return JSON.stringify({dir: document.documentElement.dir, title: way('h1'), text: way('p'), address: way('.url'),
                         code: way('.code'), main: box('main'), mark: box('.mark'), go: box('a.go'),
                         shown: document.querySelector('.url').textContent});
})()"""

def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    view = ike.windows[0].current_view()
    view.load(QUrl(URL))
    for _ in range(300):
        if getattr(view.page(), "error_info", None):
            break
        yield 50
    yield 500
    box = {}
    view.page().runJavaScript(LOOK, 1, lambda r: box.__setitem__("r", r))
    while "r" not in box:
        yield 20
    out["look"] = json.loads(box["r"])
'''


def _nothing_answers():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return "http://127.0.0.1:%d/" % s.getsockname()[1]


@pytest.mark.parametrize("language, way", [("ar", "rtl"), ("he", "rtl"), ("it", "ltr")])
def test_the_error_page_starts_from_the_side_of_the_language(run_ike, language, way):
    url = _nothing_answers()
    look = run_ike("URL = %r\n" % url + STEPS, settings={"language": language}, timeout=120)["look"]
    assert look["shown"] == url
    assert (look["dir"], look["title"], look["text"]) == (way, way, way), look
    assert (look["address"], look["code"]) == ("ltr", "ltr"), look
    side = 1 if way == "rtl" else 0             # the edge the sign and the button start from
    assert look["mark"][side] == look["main"][side] and look["go"][side] == look["main"][side], look
    assert look["mark"][1 - side] != look["main"][1 - side], look
