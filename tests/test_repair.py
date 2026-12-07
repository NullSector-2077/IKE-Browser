"""Repair this site: the search for the protection that breaks a page.

A real page is served locally; it is "broken" while the ad blocker stops one of
its images (the test filter list blocks /banner-ad.*). The other tests answer
the questions from a rule, to check the search itself.
"""

import http.server
import json
import threading

import pytest
from conftest import needs_engine

PAGE = b"""<!doctype html><title>loading</title>
<img src="{AD}" onload="document.title='works'" onerror="document.title='broken'">"""
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


@pytest.fixture
def server():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            # the image comes from another site (localhost, the page is on
            # 127.0.0.1): since 1.1.15 a site's own requests are not checked at Balanced
            page = PAGE.replace(b"{AD}", b"http://localhost:%d/banner-ad.png" % self.server.server_address[1])
            body, kind = (page, "text/html") if self.path.startswith("/?") or self.path == "/" \
                else (PNG, "image/png")
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % httpd.server_address[1]
    httpd.shutdown()


@needs_engine
def test_repair_real_page(run_ike, server):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            view = win.add_tab(%r)
            # Wait for the image's load/error handler, not only document.readyState.
            # On slower runners the document can be complete before the
            # blocked image has fired onerror and updated the title.
            for _ in range(60):
                if view.url().host() and view.title() in ("broken", "works"):
                    break
                yield 500
            out["before"] = view.title()
            out["url"] = view.url().toString()
            out["button"] = True
            win.shield_panel.refresh()
            out["button"] = win.shield_panel.repair_btn.isVisibleTo(win.shield_panel)
            win.repair_site()
            r = win.repair_bar.repair
            out["candidates"] = list(r.candidates)
            out["asked"] = []
            for _ in range(12):
                yield 1500
                if r.state not in ("ask", "level"):
                    break
                works = view.title() == "works"
                out["asked"].append(works)
                r.answer(works)
            yield 1500
            out["state"] = r.state
            out["culprits"] = r.culprits
            out["bar"] = win.repair_bar.text.text()
            out["after"] = view.title()
            out["opts"] = dict(ike.config["site_opts"].get("127.0.0.1") or {})
            win.shield_panel.refresh()
            out["panel"] = win.shield_panel.repaired.text()
            win.shield_panel._undo_repair()
            yield 2000
            out["undone"] = view.title()
            out["opts_undone"] = ike.config["site_opts"].get("127.0.0.1")
    """ % server)
    assert out["before"] == "broken"
    assert out["button"]
    assert "ads" in out["candidates"] and len(out["candidates"]) >= 3
    assert out["asked"][0] is True          # 1.1.34: the ad blocker alone off first: the page works
    assert out["state"] == "found"
    assert out["culprits"] == ["ads"]
    assert out["after"] == "works"
    assert out["opts"] == {"ads": False, "repaired": ["ads"]}
    assert "Ad and tracker blocking" in out["bar"] and "Ad and tracker blocking" in out["panel"]
    assert out["undone"] == "broken" and out["opts_undone"] is None
    assert len(out["asked"]) <= 5


SEARCH = """
import json

def steps(ike, qapp, out):
    yield 300
    win = ike.windows[0]
    view = win.add_tab(%(url)r)
    yield 1200
    for _ in range(40):                  # the page may still be loading on a slow computer
        ready = []
        view.page().runJavaScript("document.readyState", 0, ready.append)
        yield 250
        if ready == ["complete"] and view.url().host():
            break
    cfg = ike.config
    before = json.dumps([cfg["site_opts"], cfg["site_noscript"], cfg["site_levels"]], sort_keys=True)
    from ike import repair
    need = %(need)r                      # protections that must be off for the page to work
    win.repair_site()
    r = win.repair_bar.repair
    out["candidates"] = list(r.candidates)
    n = 0
    out["singles_on"] = []               # protections on during each one-by-one step (1.1.34)
    out["widened"] = False
    while r.state in ("ask", "level", "widen") and n < 30:
        yield 50
        if r.state == "widen":           # none alone helped: the user agrees to go on
            out["widened"] = True
            r.widen(True)
            continue
        if r.phase == "single":
            out["singles_on"].append(len(repair.active(cfg, "127.0.0.1")))
        if r.state == "level":
            works = %(level_works)r
        else:
            now = repair.active(cfg, "127.0.0.1")
            works = not any(k in now for k in need) and %(fixable)r
        r.answer(works)
        n += 1
        if %(cancel_at)r and n == %(cancel_at)r:
            win.repair_bar.cancel()
            break
    yield 300
    out["questions"] = n
    out["state"] = r.state
    out["culprits"] = r.culprits
    out["level"] = cfg["site_levels"].get("127.0.0.1")
    out["same"] = before == json.dumps([cfg["site_opts"], cfg["site_noscript"], cfg["site_levels"]],
                                       sort_keys=True)
    saved = json.loads(cfg.path.read_text("utf-8"))
    out["saved_opts"] = saved.get("site_opts", {}).get("127.0.0.1")
"""


def _search(run_ike, server, need, fixable=True, level_works=False, cancel_at=0, settings=None):
    return run_ike(SEARCH % {"url": server, "need": need, "fixable": fixable,
                             "level_works": level_works, "cancel_at": cancel_at},
                   settings=settings or {"shield_level": "balanced"})


def test_repair_finds_one(run_ike, server):
    out = _search(run_ike, server, ["fp"])
    assert out["state"] == "found" and out["culprits"] == ["fp"]
    assert out["saved_opts"] == {"fp": False, "repaired": ["fp"]}
    assert out["questions"] <= 1 + 2 * len(out["candidates"])
    # 1.1.34 (the owner): one at a time, never every protection off at once
    assert not out["widened"]
    assert out["singles_on"] and set(out["singles_on"]) == {len(out["candidates"]) - 1}, out


def test_repair_tries_the_likely_cause_first(run_ike, server):
    """The ad blocker breaks most pages: found at the first question."""
    out = _search(run_ike, server, ["ads"])
    assert out["state"] == "found" and out["culprits"] == ["ads"] and out["questions"] == 1


def test_repair_cancel_before_widening_restores(run_ike, server):
    """No single protection helps and the user does not go on: everything as before."""
    out = run_ike(SEARCH.replace("r.widen(True)", "r.widen(False)") % {
        "url": server, "need": ["cookies", "params"], "fixable": True, "level_works": False, "cancel_at": 0},
        settings={"shield_level": "balanced"})
    assert out["widened"] and out["state"] == "cancelled" and out["same"], out


def test_repair_finds_two(run_ike, server):
    out = _search(run_ike, server, ["cookies", "params"])
    assert out["state"] == "found" and sorted(out["culprits"]) == ["cookies", "params"]
    assert out["saved_opts"]["cookies"] == "allow" and out["saved_opts"]["params"] is False


def test_repair_not_the_cause(run_ike, server):
    out = _search(run_ike, server, [], fixable=False, level_works=False)
    assert out["state"] == "none"
    assert out["same"] and out["saved_opts"] is None and out["level"] is None


def test_repair_whole_shield(run_ike, server):
    out = _search(run_ike, server, [], fixable=False, level_works=True)
    assert out["state"] == "level-kept" and out["level"] == "off"


def test_repair_cancel_restores(run_ike, server):
    out = _search(run_ike, server, ["https"], cancel_at=2,
                  settings={"shield_level": "strict", "site_noscript": ["127.0.0.1"],
                            "site_opts": {"127.0.0.1": {"cookies": "3p"}}})
    assert "scripts" in out["candidates"] and "cookies" in out["candidates"]
    assert out["state"] == "cancelled"
    assert out["same"]
    assert json.dumps(out["saved_opts"]) in ("null", json.dumps({"cookies": "3p"}))


def test_repair_switch_off(run_ike, server):
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            win.add_tab(%r)
            yield 1200
            win.shield_panel.refresh()
            out["shown"] = win.shield_panel.repair_btn.isVisibleTo(win.shield_panel)
    """ % server, settings={"repair_button": False})
    assert out["shown"] is False


def test_one_at_a_time_the_guess_first_then_the_usual_order(tmp_path):
    """The order of the one-by-one search (1.1.34): the diagnosis's guesses that act
    on the site, in their order, then the others in ONE_BY_ONE's order, then any
    left; a guess that does not act on the site is dropped."""
    from PyQt6.QtCore import QObject

    from ike import repair
    from ike.config import Config

    class App(QObject):
        pass

    app = App()
    app.config = Config(tmp_path / "settings.json")
    app.config["shield_level"] = "balanced"
    candidates = repair.active(app.config, "a.example")
    guess = [k for k in reversed(repair.ONE_BY_ONE) if k in candidates][:2]
    assert len(guess) == 2, candidates
    r = repair.Repair(app, None, "A.example", suggested=guess + ["not-a-protection"])
    assert r.suggested == guess
    assert r.singles == guess + [k for k in repair.ONE_BY_ONE if k in candidates and k not in guess] + \
        [k for k in candidates if k not in repair.ONE_BY_ONE]
    assert sorted(r.singles) == sorted(candidates) and r.phase == "suggested"
