"""Exercise the local engine through the browser and its isolated WebChannel."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

from ike.langdetect import detect_language


@pytest.fixture
def translation_site():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/frame":
                html = '<html lang="en"><p id="frameText">Frame text</p>'
            else:
                html = """<!doctype html><html lang="en"><meta charset="utf-8">
                <main>
                  <p id="sentence">Click <a id="link" href="#destination">here</a> to continue.</p>
                  <button id="button" title="Button label">Click me</button>
                  <p id="danger">Display this example</p>
                  <p id="editable" contenteditable>Private edit</p>
                  <p id="ignore" translate="no">Leave as written</p>
                  <p id="other" lang="fr">Texte français</p>
                  <img id="image" alt="Unchanged alt">
                  <div id="shadow"></div><iframe src="/frame"></iframe>
                  <p id="destination">Destination</p>
                </main>
                <script>
                window.clicks = 0;
                document.getElementById('button').addEventListener('click', () => window.clicks++);
                document.getElementById('link').addEventListener('click', () => window.clicks++);
                const shadow = document.getElementById('shadow').attachShadow({mode:'open'});
                const e = document.createElement('p'); e.textContent = 'Shadow text'; shadow.append(e);
                </script>"""
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield "http://127.0.0.1:%s" % server.server_port
        server.shutdown()
        thread.join()


BROWSER = JS + r'''
def steps(ike, qapp, out):
    import sys
    from pathlib import Path
    from ike import features
    from ike.localtranslate import TranslationManager
    from ike import translatehw, translatepanel

    translatehw.engine_supported = lambda: (True, "")
    catalog = {"models": [{"id":"en-it/tiny@1", "source":"en", "target":"it",
                           "tier":"fast"}], "runtime":{}}
    translatehw.load_catalog = lambda: catalog
    translatepanel.has_local_translation = lambda *_: True
    worker = """
import sys
sys.path.insert(0, sys.argv[1])
from ike.translateworker import FakeBackend, main
sys.argv.pop()
class Backend(FakeBackend):
    def translate(self, model, segments, beam):
        out = super().translate(model, segments, beam)
        for seg in out:
            seg['runs'] = [('<img id="injected" src="/should-not-load">' if text == 'Display this example'
                            else text.upper()) for text in seg['runs']]
        return out
main(lambda _: Backend())
"""
    root = Path(features.__file__).resolve().parents[1]
    manager = TranslationManager.for_application(
        model_paths={"en-it/tiny@1": root},
        worker_command=(sys.executable, "-I", "-c", worker, str(root)),
    )
    batches = []
    submit = manager.submit
    def recorded(*args, **kwargs):
        batches.append(len(args[4]))
        return submit(*args, **kwargs)
    manager.submit = recorded
    win = ike.windows[0]
    view = win.current_view()
    out["loaded"] = yield from load(view, "__SITE__/article")
    out["before"] = yield from js(view, "document.querySelector('#sentence').innerHTML")
    out["isolated"] = yield from js(view, "typeof window.__ikeTranslate")
    out["scripts_before"] = len(view.page().scripts().find("ike-local-translation"))
    out["started"] = win.translate_page("it")
    for _ in range(120):
        translated = yield from js(view, "document.querySelector('#danger').textContent")
        if translated.startswith("<img"):
            break
        yield 30
    out["translation"] = yield from js(view, """[
        document.querySelector('#sentence').textContent,
        document.querySelector('#danger').textContent,
        !!document.querySelector('#injected'),
        document.querySelector('#editable').textContent,
        document.querySelector('#ignore').textContent,
        document.querySelector('#other').textContent,
        document.querySelector('#image').alt,
        document.querySelector('#button').title]""")
    out["listeners"] = yield from js(view, """document.querySelector('#button').click();
        document.querySelector('#link').click(); clicks""")
    for _ in range(25):
        out["nested"] = yield from js(view, """[
            document.querySelector('#shadow').shadowRoot.textContent,
            document.querySelector('iframe').contentDocument.querySelector('#frameText').textContent]""")
        if out["nested"] == ["SHADOW TEXT", "FRAME TEXT"]:
            break
        yield 40
    out["same_page"] = view.url().host() == "127.0.0.1" and view.url().path() == "/article"
    yield from js(view, "document.querySelector('#sentence').firstChild.nodeValue = 'Fresh '")
    for _ in range(25):
        out["rewritten"] = yield from js(view, "document.querySelector('#sentence').firstChild.nodeValue")
        if out["rewritten"] == "FRESH ":
            break
        yield 40
    before_idle = len(batches)
    yield 450
    out["no_loop"] = len(batches) == before_idle
    yield from js(view, """for (let i=0; i<600; i++) {
        const p = document.createElement('p');
        p.textContent = 'Added paragraph ' + i;
        document.querySelector('main').append(p);
    }""")
    yield 300
    out["bounded"] = all(0 < batch <= 64 for batch in batches) and sum(batches) < 225
    out["restored"] = win.show_original()
    out["scripts_after"] = len(view.page().scripts().find("ike-local-translation"))
    yield 100
    out["after"] = yield from js(view, """[document.querySelector('#sentence').innerHTML,
        document.querySelector('#danger').textContent, document.querySelector('#button').title]""")
    # A user request stays in the same site, and survives a full reload.
    out["restarted"] = win.translate_page("it")
    yield from load(view, "__SITE__/second")
    for _ in range(75):
        value = yield from js(view, "document.querySelector('#danger').textContent")
        if value.startswith("<img"):
            break
        yield 30
    out["same_origin_reload"] = value.startswith("<img")
    win.show_original()
    yield 60
    # The selection popup uses plain text, the same engine, and the same page.
    from PyQt6.QtCore import QPoint
    from PyQt6.QtWidgets import QFrame, QLabel
    ike.config["translate_target"] = "it"
    win.translate_local_selection(view, "Display this example", QPoint(25, 25))
    for _ in range(75):
        frames = [frame for frame in view.findChildren(QFrame)
                  if frame.isWindow() and frame.findChild(QLabel)]
        if frames:
            label = frames[0].findChild(QLabel)
            if label.text().startswith("<img"):
                out["popup"] = [label.text(), label.textFormat().name]
                frames[0].close()
                break
        yield 30
    from ike.translate import set_always
    set_always(ike.config, "127.0.0.1", True)
    new_view = win.add_tab()
    yield from load(new_view, "__SITE__/automatic")
    for _ in range(75):
        value = yield from js(new_view, "document.querySelector('#danger').textContent")
        if value.startswith("<img"):
            break
        yield 30
    out["always_translated"] = value.startswith("<img")
    if __PRIVATE__:
        priv = ike.new_window(private=True)
        pview = priv.current_view()
        yield from load(pview, "__SITE__/private")
        out["private_before"] = yield from js(pview, "document.querySelector('#danger').textContent")
        out["private_started"] = priv.translate_page("it")
        for _ in range(75):
            out["private_translation"] = yield from js(pview, "document.querySelector('#danger').textContent")
            if out["private_translation"].startswith("<img"):
                break
            yield 30
        out["private_key"] = pview.page().profile()._ike_translation_key != view.page().profile()._ike_translation_key
        out["saved_sites"] = ike.config["translate_sites"]
        priv.close()
'''


@pytest.mark.parametrize("level", ["balanced", "maximum"])
def test_local_translation_in_browser(run_ike, translation_site, level):
    steps = BROWSER.replace("__SITE__", translation_site).replace("__PRIVATE__", str(level == "maximum"))
    result = run_ike(steps, settings={"shield_level": level}, timeout=120)
    assert result["loaded"] and result["started"] and result["same_page"], result
    assert result["isolated"] == "undefined" and result["scripts_before"] == 0
    assert result["translation"] == [
        "CLICK HERE TO CONTINUE.", '<img id="injected" src="/should-not-load">', False,
        "Private edit", "Leave as written", "Texte français", "Unchanged alt", "BUTTON LABEL",
    ]
    assert result["listeners"] == 2
    assert result["nested"] == ["SHADOW TEXT", "FRAME TEXT"]
    assert result["rewritten"] == "FRESH " and result["no_loop"] and result["bounded"]
    assert result["restored"] and result["scripts_after"] == 0
    assert result["always_translated"]
    assert result["restarted"] and result["same_origin_reload"]
    assert result["popup"] == ['<img id="injected" src="/should-not-load">', "PlainText"]
    assert result["after"] == [result["before"].replace("Click ", "Fresh "), "Display this example", "Button label"]
    if level == "maximum":
        assert result["private_started"] and result["private_key"]
        assert result["private_translation"].startswith("<img")
        assert result["private_before"] == "Display this example"
        assert result["saved_sites"] == ["127.0.0.1"]


def test_language_detection():
    assert detect_language("pt_BR", "", ()) == "pt-BR"
    assert detect_language("", "Go", {"en"}) == ""
    assert detect_language(
        "", "This article contains the latest news and information about the website.",
        {"en", "fr", "it"},
    ) == "en"
    # a script only one catalog language is written in decides by itself, even in a short text
    assert detect_language("", "Η κυβέρνηση παρουσίασε νέους κανόνες.", {"el", "en"}) == "el"
    assert detect_language("", "政府今天公布了关于数据保护的新规定。", {"zh", "en"}) == "zh"
    assert detect_language("", "政府は今日、新しい規則を発表しました。", {"zh", "en"}) == ""
    assert detect_language("", "أعلنت الحكومة اليوم عن قواعد جديدة.", {"ar", "en"}) == "ar"
    assert detect_language("", "Η κυβέρνηση παρουσίασε νέους κανόνες.", {"en", "it"}) == ""
    everything = {"ar", "be", "bg", "en", "he", "hi", "it", "ja", "ko", "mk", "mr", "ru", "sr", "uk", "ur", "zh"}
    assert detect_language("", "הממשלה הציגה היום כללים חדשים.", everything) == "he"
    assert detect_language("", "정부는 오늘 새로운 규칙을 발표했습니다.", everything) == "ko"
    assert detect_language("", "政府は今日、新しい規則を発表しました。", everything) == "ja"
    # a script several languages share: the trigrams of those languages only
    assert detect_language("", "Правителството обяви днес нови правила за защита на данните на гражданите.",
                           everything) == "bg"
    assert detect_language("", "Правительство сегодня объявило новые правила о защите данных граждан.",
                           everything) == "ru"
    # 1.1.49: a letter the language never writes leaves it out ("ы": not Bulgarian; "ї", "є": Ukrainian)
    assert detect_language("", "Уряд сьогодні оголосив нові правила щодо захисту їхніх даних громадян.",
                           everything) == "uk"
    from ike.langdetect import _written_with
    assert _written_with("новые данные", {"ru", "bg", "uk", "be"}) == {"ru", "be"}
    assert _written_with("Правителството обяви днес нови правила за защита на данните на гражданите, "
                         "каза министър Иванов пред медиите, след като предложи и закон за личните "
                         "данни в Народното събрание вчера сутринта (вж. «данных»).", {"ru", "bg"}) == {"ru", "bg"}
    assert detect_language("", "حکومت نے آج شہریوں کے ڈیٹا کے تحفظ کے لیے نئے قواعد کا اعلان کیا ہے۔",
                           everything) == "ur"
    assert detect_language("", "सरकार ने आज नागरिकों के डेटा की सुरक्षा के लिए नए नियमों की घोषणा की है।",
                           everything) == "hi"
    assert detect_language("", "Правителството обяви днес нови правила.", {"en", "it"}) == ""
