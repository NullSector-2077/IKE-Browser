"""The local panel and translation settings share models and privacy rules."""

from panelparts import PARTS as PANEL_PARTS
from test_security import JS
from test_translate_bar import site  # noqa: F401

PANEL = JS + r'''
def steps(ike, qapp, out):
    import sys
    import time
    from pathlib import Path

    from ike import features, translatehw, translatemodels, translatepanel
    from ike.localtranslate import TranslationManager
    from ike.translatemodels import InstallCancelled

    store = translatemodels.ModelStore()
    model = {
        "id": "de-it/tiny@1", "source": "de", "target": "it", "tier": "fast",
        "licence": "Apache-2.0", "attribution": "Test fixture",
        "files": [{"name": "model.bin", "size": 5}],
    }
    directory = store.models_root / model["id"]
    runtime = False
    calls = []

    class Store:
        def runtime_path(self, tag, artifact):
            return store.runtime_root if runtime else None

        def model_path(self, model_id):
            return directory if model_id == model["id"] and directory.exists() else None

        def install_runtime(self, tag, artifact, *, progress, cancelled):
            nonlocal runtime
            calls.append("runtime")
            runtime = True
            progress(2, 2)

        def install_model(self, model, *, progress, cancelled):
            calls.append(model["id"])
            if calls.count(model["id"]) == 1:
                until = time.monotonic() + 5
                while not cancelled() and time.monotonic() < until:
                    time.sleep(0.01)
                if cancelled():
                    raise InstallCancelled
                raise AssertionError("The test did not cancel its download")
            directory.mkdir(parents=True)
            (directory / "model.bin").write_bytes(b"model")
            progress(5, 5)

        def installed_models(self):
            return {model["id"]: directory} if directory.exists() else {}

        def disk_usage(self):
            return (5 if directory.exists() else 0) + (2 if runtime else 0)

        def remove_model(self, model_id):
            assert model_id == model["id"]
            (directory / "model.bin").unlink()
            directory.rmdir()

    def wait_for(predicate):
        for _attempt in range(150):
            if predicate():
                return
            yield 20
        raise AssertionError("Translation panel did not update")

    translatehw.engine_supported = lambda: (True, "")
    tag = "cp%d%d" % sys.version_info[:2]
    translatehw.load_catalog = lambda: {"runtime": {tag: {"size": 2}}, "models": [model]}
    translatepanel.ModelStore = translatemodels.ModelStore = Store

    root = Path(features.__file__).resolve().parents[1]
    worker = """
import sys
import time
sys.path.insert(0, sys.argv[1])
from ike.translateworker import FakeBackend, main
sys.argv.pop()
class Backend(FakeBackend):
    def translate(self, model, segments, beam):
        time.sleep(0.6)
        return [{"k": segment["k"], "runs": [run.upper() for run in segment["runs"]]} for segment in segments]
main(lambda _: Backend())
"""
    TranslationManager.for_application(model_paths={model["id"]: root},
        worker_command=(sys.executable, "-I", "-c", worker, str(root)))

    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "__SITE__/article")
    yield from wait_for(lambda: getattr(view, "_ike_translation_language", "") == "de")
    win.show_translate_panel()
    _menu, panel = win.panel_of("translate")
    out["before_download"] = [panel.go.text(), panel.go.isEnabled(), panel.model_note.text(),
        panel.download.isVisible(), panel.model_progress.isVisible(), list(calls)]
    panel.download.click()
    yield from wait_for(lambda: panel.model_progress.value() > 0 and len(calls) == 2)
    out["progress"] = [panel.model_progress.isVisible(), panel.model_cancel.isVisible(), panel.download.isVisible()]
    panel.model_cancel.click()
    yield from wait_for(lambda: not panel.model_cancel.isVisible())
    out["cancelled"] = [panel.model_result.text(), list(calls), directory.exists()]
    panel.download.click()
    yield from wait_for(lambda: not panel.model_cancel.isVisible())
    out["downloaded"] = [panel.go.text(), panel.go.isEnabled(), panel.model_result.text(),
        not panel.source.itemIcon(panel.source.findData("de")).isNull(), list(calls)]
    original = yield from js(view, "document.getElementById('t').textContent")
    panel.go.click()
    yield from wait_for(lambda: panel.translation_progress.isVisible())
    out["working"] = [panel.engine.text(), panel.translation_progress.maximum(), panel.translation_count.text()]
    yield from wait_for(lambda: not panel.translation_progress.isVisible())

    def has_text(expected):
        for _attempt in range(150):
            value = yield from js(view, "document.getElementById('t').textContent")
            if value == expected:
                return True
            yield 20
        return False

    out["translated"] = [panel.go.text(), view.url().toString(), (yield from has_text(original.upper()))]
    panel.go.click()
    out["restored"] = yield from has_text(original)

    panel.never.click()
    out["excluded"] = [ike.config["translate_never_sites"], panel.always.isEnabled(), panel.never.isChecked()]
    panel.settings.click()
    settings = ike._dialogs["settings"]
    model_row = settings.translation_models.topLevelItem(0)
    out["model"] = [model_row.text(i) for i in range(1, 4)]
    out["attribution"] = model_row.toolTip(2)
    out["disk_before"] = settings.translation_disk_usage.text()
    settings.translation_models.setCurrentItem(model_row)
    settings.remove_translation_model.click()
    out["removed"] = [directory.exists(), settings.translation_models.topLevelItemCount(),
        settings.translation_disk_usage.text()]

    index = settings.translation_exclude_language.findData("de")
    settings.translation_exclude_language.setCurrentIndex(index)
    settings._add_translation_exclusion()
    exclusions = settings.translation_exclusions
    out["exclusions"] = [exclusions.item(i).text() for i in range(exclusions.count())]
    for _i in range(2):
        exclusions.setCurrentRow(0)
        settings.remove_translation_exclusion.click()
    out["removed_rules"] = [exclusions.count(), ike.config["translate_never_sites"],
        ike.config["translate_never_languages"]]
    settings.close()

    translatehw.engine_supported = lambda: (False, "")
    win.show_translate_panel()
    yield 350
    if not panel.isVisible():
        win.show_translate_panel()
    out["unsupported"] = [panel.model_note.text(), panel.go.isEnabled(), panel.download.isVisible()]
    panel._close()

    priv = ike.new_window(private=True)
    view = priv.current_view()
    yield from load(view, "__SITE__/article")
    priv.show_translate_panel()
    _, panel = priv.panel_of("translate")
    panel.target.setCurrentIndex(panel.target.findData("fr"))
    out["private"] = [priv.translate_target(), ike.config["translate_target"],
        panel.always.isEnabled(), panel.always_language.isEnabled(), panel.never.isEnabled()]
    panel._close()
    priv.close()
'''


def test_local_model_download_translation_and_settings(run_ike, site):  # noqa: F811
    out = run_ike(PANEL.replace("__SITE__", site), settings={"translate_target": "it"}, timeout=120)
    assert out["before_download"] == ["Translate into Italiano", False,
                                      "This translation needs the Deutsch → Italiano model · 7 B",
                                      True, False, []]
    assert out["progress"] == [True, True, False]
    assert out["cancelled"] == ["Download cancelled.", ["runtime", "de-it/tiny@1"], False]
    assert out["downloaded"] == ["Translate into Italiano", True, "Translation models are ready.", True,
                                 ["runtime", "de-it/tiny@1", "de-it/tiny@1"]]
    status, total, count = out["working"]
    assert status == "Translating…" and total > 0 and count == "0 of %d blocks" % total
    assert out["translated"] == ["Show the original", site + "/article", True]
    assert out["restored"]
    assert out["excluded"] == [["127.0.0.1"], False, True]
    assert out["model"] == ["5 B", "Apache-2.0", "Fast"]
    assert "Test fixture" in out["attribution"]
    assert out["disk_before"] == "Disk used: 7 B"
    assert out["removed"] == [False, 0, "Disk used: 2 B"]
    assert out["exclusions"] == ["127.0.0.1", "Deutsch"]
    assert out["removed_rules"] == [0, [], []]
    assert out["unsupported"] == ["This processor cannot run the translation engine", False, False]
    assert out["private"] == ["fr", "it", False, False, False]


PARTS = JS + PANEL_PARTS + r'''
def steps(ike, qapp, out):
    from ike import translatehw
    translatehw.load_catalog = lambda: {"version": 1, "runtime": {}, "models": []}   # German has no model here
    translatehw.engine_supported = lambda: (True, "")                                # whatever the processor
    win = ike.windows[0]
    view = win.current_view()
    automatic = []
    win.apply_automatic_translation = lambda v: automatic.append(v is view)
    yield from load(view, "__SITE__/article")
    for _attempt in range(150):
        if getattr(view, "_ike_translation_language", "") == "de":
            break
        yield 20
    win.show_translate_panel()
    yield 300
    _menu, panel = win.panel_of("translate")
    out["parts"] = parts(panel.layout())
    out["status"] = [panel._status_timer.interval(), panel._status_timer.isActive(), panel.engine.text()]
    view._ike_translation_busy = True             # the engine at work: the panel sees it within a second
    yield 1300
    out["status_busy"] = panel.engine.text()
    view._ike_translation_busy = False
    out["tiers"] = [panel.tier.itemData(i) for i in range(panel.tier.count())]
    panel.tier.setCurrentIndex(panel.tier.findData("quality"))
    out["tier"] = [ike.config["translate_tier"], win.translate_tier()]
    panel.model_result.setText("a result")
    panel.model_result.show()
    panel.source.setCurrentIndex(panel.source.findData("fr"))
    out["source"] = [panel.model_result.isHidden(), panel.model_note.text()]
    panel.source.setCurrentIndex(0)
    panel.always_language.click()
    out["always_language"] = [ike.config["translate_always_languages"], bool(automatic) and all(automatic)]
    started = len(automatic)
    panel.always.click()
    out["always"] = [ike.config["translate_sites"], len(automatic) > started]
    panel.never.click()
    out["never"] = [ike.config["translate_never_sites"], panel.always.isEnabled(), panel.always_language.isEnabled()]
    panel._close()
    yield 300
    out["status_closed"] = panel._status_timer.isActive()

    priv = ike.new_window(private=True)
    pview = priv.current_view()
    yield from load(pview, "__SITE__/article")
    priv.show_translate_panel()
    yield 300
    _menu, ppanel = priv.panel_of("translate")
    out["private_parts"] = parts(ppanel.layout())[-2:]
    ppanel._close()
    priv.close()
'''


def test_the_panel_parts_and_what_each_one_does(run_ike, site):  # noqa: F811
    """The panel's rows in their order, each control with its name for the screen reader, its
    timer for the engine's state, the kind of models, the page's language, the three switches of
    this site and language, and a private window's note. 1.2.0: written before the panel's
    constructor was split."""
    out = run_ike(PARTS.replace("__SITE__", site), settings={"translate_target": "it"}, timeout=120)
    card = "ike_translate_card"
    status = "Engine off · starts when needed"
    assert out["parts"] == [
        [["label", "", False, "picture"], ["label", "Translate", False], ["label", status, False]],
        ["card", [["label", "This page is in Deutsch", False],
                  [["choice", "Language of the page", ["Detect language", "Afrikaans", "Azərbaycan dili"]],
                   ["label", "→", False],
                   ["choice", "Translate into", ["Afrikaans", "Azərbaycan dili", "Bahasa Indonesia"]]],
                  [["label", "Translation models", "Translation models"],
                   ["choice", "Translation models", ["Fast", "Quality"], "ike_translate_tier"]]], card],
        ["QPushButton", "Translate into Italiano", "", "", "default", "ike_translate_go"],
        ["progress", False, status, "hidden"],
        ["label", "", False, "hidden"],
        ["card", [["label", "This language is not available yet", False],
                  [["progress", True, "Translation download progress", "hidden"],
                   ["QPushButton", "Download", "", "", "hidden"], ["QPushButton", "Cancel download", "", "", "hidden"]],
                  ["label", "", False, "hidden"]], card],
        [["label", "Always translate Deutsch", "Always translate Deutsch"], ["Switch", "", "", "Always translate Deutsch"]],
        [["label", "Always translate this site", "Always translate this site"],
         ["Switch", "", "", "Always translate this site"]],
        [["label", "Never offer this site", "Never offer this site"], ["Switch", "", "", "Never offer this site"]],
        ["QPushButton", "Languages and models…", "", ""],
        [["label", "", False, "picture"],
         ["label", "I.K.E. Translation Engine · powered by CTranslate2 · everything stays on this computer", False]],
    ], out["parts"]
    assert out["status"] == [1000, True, status]           # the engine's state, read again each second
    assert out["status_busy"] == "Translating…"
    assert out["tiers"] == ["fast", "quality"] and out["tier"] == ["quality", "quality"]
    assert out["source"] == [True, "This language is not available yet"]
    assert out["always_language"] == [["de"], True]
    assert out["always"] == [["127.0.0.1"], True]
    assert out["never"] == [["127.0.0.1"], False, False]
    assert out["status_closed"] is False
    assert out["private_parts"][-1] == ["label", "Private window: nothing is saved", False]
