"""The fixed Translate panel downloads models only after the user asks."""

from test_security import JS
from test_translate_bar import site  # noqa: F401

DOWNLOAD = JS + r'''
def steps(ike, qapp, out):
    import sys
    import time

    from ike import translatemodels, translatehw, translatepanel

    store = translatemodels.ModelStore()
    model_id = "de-it/tiny@1"
    model_dir = store.models_root / model_id
    runtime = False
    model_attempts = 0
    calls = []

    class Store:
        def model_path(self, model):
            return model_dir if model == model_id and model_dir.exists() else None

        def runtime_path(self, tag, artifact):
            return store.runtime_root if runtime else None

        def install_runtime(self, tag, artifact, *, progress, cancelled):
            nonlocal runtime
            calls.append("runtime")
            runtime = True
            progress(2, 2)

        def install_model(self, model, *, progress, cancelled):
            nonlocal model_attempts
            calls.append(model["id"])
            model_attempts += 1
            if model_attempts == 1:
                until = time.monotonic() + 5
                while not cancelled() and time.monotonic() < until:
                    time.sleep(0.01)
                if cancelled():
                    raise translatemodels.InstallCancelled
                raise RuntimeError("The test did not cancel its download")
            model_dir.mkdir(parents=True)
            (model_dir / "model.bin").write_bytes(b"model")
            progress(5, 5)

        def installed_models(self):
            return {model_id: model_dir} if model_dir.exists() else {}

        def disk_usage(self):
            return (5 if model_dir.exists() else 0) + (2 if runtime else 0)

        def remove_model(self, model):
            (model_dir / "model.bin").unlink()
            model_dir.rmdir()
            return True

    model = {
        "id": model_id, "source": "de", "target": "it", "tier": "fast",
        "licence": "Apache-2.0", "attribution": "Test fixture",
        "files": [{"name": "model.bin", "size": 5}],
    }
    tag = "cp%d%d" % sys.version_info[:2]
    translatehw.load_catalog = lambda: {"runtime": {tag: {"size": 2}}, "models": [model]}
    translatehw.engine_supported = lambda: (True, "")
    translatepanel.ModelStore = translatemodels.ModelStore = Store

    def wait_for(predicate):
        for _attempt in range(100):
            if predicate():
                return
            yield 20
        raise AssertionError("Translation panel did not update")

    window = ike.windows[0]
    view = window.current_view()
    yield from load(view, "__SITE__/article")
    yield from wait_for(lambda: getattr(view, "_ike_translation_language", "") == "de")
    window.show_translate_panel()
    _menu, panel = window.panel_of("translate")
    out["before_download"] = [panel.model_note.text(), panel.download.isEnabled(), list(calls)]
    panel.download.click()
    yield from wait_for(lambda: panel.model_progress.value() > 0 and len(calls) == 2)
    out["progress"] = [panel.model_progress.isVisible(), panel.model_cancel.isVisible()]
    panel.model_cancel.click()
    yield from wait_for(lambda: not panel.model_cancel.isVisible())
    out["cancelled"] = [panel.model_result.text(), list(calls), model_dir.exists()]
    panel.download.click()
    yield from wait_for(lambda: not panel.model_cancel.isVisible())
    out["complete"] = [panel.go.text(), panel.model_result.text(), list(calls), model_dir.exists()]

    panel._close()
    settings = window.open_settings("translation")
    items = settings.translation_models
    item = items.topLevelItem(0)
    out["settings"] = [items.topLevelItemCount(), item.text(1), item.text(2)]
    items.setCurrentItem(item)
    settings.remove_translation_model.click()
    out["removed"] = [model_dir.exists(), items.topLevelItemCount()]
'''


def test_model_download_cancel_retry_and_remove(run_ike, site):  # noqa: F811
    out = run_ike(DOWNLOAD.replace("__SITE__", site), settings={"translate_target": "it"})
    label, enabled, calls = out["before_download"]
    assert label.startswith("This translation needs ") and label.endswith(" · 7 B")
    assert enabled and calls == []
    assert out["progress"] == [True, True]
    assert out["cancelled"] == ["Download cancelled.", ["runtime", "de-it/tiny@1"], False]
    label, result, calls, installed = out["complete"]
    assert label.startswith("Translate into ")
    assert result == "Translation models are ready." and calls == ["runtime", "de-it/tiny@1", "de-it/tiny@1"]
    assert installed
    assert out["settings"] == [1, "5 B", "Apache-2.0"]
    assert out["removed"] == [False, 0]
