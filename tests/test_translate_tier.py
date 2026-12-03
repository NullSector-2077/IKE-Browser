"""Fast or quality translation models (1.1.42, the owner's choice): Settings, Language chooses which
kind the local engine prefers; a language without a model of that kind keeps the other one."""

from test_local_translate_catalog import model
from test_security import JS
from test_translate_bar import site  # noqa: F401

from ike.translatehw import choose_route, chosen_tier, load_catalog, validate_catalog


def test_the_preferred_tier_and_the_other_one_where_there_is_none():
    assert chosen_tier({}) == "fast"
    assert chosen_tier({"translate_tier": "quality"}) == "quality"
    assert chosen_tier({"translate_tier": "fast"}) == "fast"
    assert chosen_tier({"translate_tier": "best"}) == chosen_tier({"translate_tier": None}) == "fast"
    fast, quality, only = model("fr", "en"), model("fr", "en", "base"), model("en", "it")
    catalog = validate_catalog({"version": 1, "runtime": {}, "models": [fast, quality, only]})
    assert choose_route(catalog, "fr", "it") == (fast, only)
    assert choose_route(catalog, "fr", "it", tier="quality") == (quality, only)
    assert choose_route(catalog, "en", "it", tier="quality") == (only,)


def test_the_panel_route_follows_the_tier():
    from ike.translatepanel import local_translation_route
    fast, quality = model("de", "en"), model("de", "en", "base")
    catalog = validate_catalog({"version": 1, "runtime": {}, "models": [fast, quality]})
    assert local_translation_route("de-AT", "en", catalog) == (fast,)
    assert local_translation_route("de-AT", "en", catalog, "quality") == (quality,)


# the pairs whose quality candidate translated worse than the fast model (1.1.42, COMET on FLORES-200)
FAST_ONLY = {"ca-en", "en-ca", "el-en"}


def test_the_bundled_catalog_has_both_kinds_for_the_fast_languages():
    """Every pair with a fast model has a quality one too, which "Quality" chooses, but the few where the
    fast one was better; "Fast" keeps choosing the fast one."""
    bundled = load_catalog()
    fast = [entry for entry in bundled["models"] if entry["tier"] == "fast"]
    assert len(fast) == 20
    for entry in fast:
        pair = "%s-%s" % (entry["source"], entry["target"])
        best = choose_route(bundled, entry["source"], entry["target"], tier="quality")
        assert [m["tier"] for m in best] == (["fast"] if pair in FAST_ONLY else ["quality"]), entry["id"]
        assert choose_route(bundled, entry["source"], entry["target"]) == (entry,)
    assert [m["id"] for m in choose_route(bundled, "fr", "it", tier="quality")] == ["fr-en/base@1", "en-it/base@1"]
    assert [m["id"] for m in choose_route(bundled, "fr", "it")] == ["fr-en/tiny@1", "en-it/tiny@1"]


SETTINGS = JS + r'''
def steps(ike, qapp, out):
    import sys

    from ike import translatehw, translatemodels, translatepanel

    store = translatemodels.ModelStore()

    def entry(size, tier, length):
        return {"id": "de-it/%s@1" % size, "source": "de", "target": "it", "tier": tier,
                "licence": "Apache-2.0", "attribution": "Test fixture",
                "files": [{"name": "model.bin", "size": length}]}

    fast, quality = entry("tiny", "fast", 5), entry("base", "quality", 9)
    installed = store.models_root / fast["id"]
    installed.mkdir(parents=True)
    (installed / "model.bin").write_bytes(b"model")

    class Store:
        def runtime_path(self, tag, artifact):
            return store.runtime_root

        def model_path(self, model_id):
            return installed if model_id == fast["id"] else None

        def installed_models(self):
            return {fast["id"]: installed}

        def disk_usage(self):
            return 5

    translatehw.engine_supported = lambda: (True, "")
    tag = "cp%d%d" % sys.version_info[:2]
    translatehw.load_catalog = lambda: {"runtime": {tag: {"size": 2}}, "models": [fast, quality]}
    translatepanel.ModelStore = translatemodels.ModelStore = Store

    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "__SITE__/article")
    for _attempt in range(150):
        if getattr(view, "_ike_translation_language", "") == "de":
            break
        yield 20
    # "Quality": the panel shows it and offers the quality model; meanwhile the fast one already here translates
    win.show_translate_panel()
    _menu, panel = win.panel_of("translate")
    out["quality"] = [panel.tier.currentData(), panel.model_note.text(), panel.download.isVisible(),
                      panel.go.isEnabled(), win._local_translation_route("de", "it")]
    # the panel's choice is Settings' choice
    panel.tier.setCurrentIndex(panel.tier.findData("fast"))
    out["panel_fast"] = [ike.config["translate_tier"], panel.model_note.isVisible(), panel.download.isVisible(),
                         panel.go.isEnabled()]
    panel._close()
    settings = win.open_settings("translation")
    out["combo"] = [settings.translation_tier.currentData(), settings.translation_tier.count()]
    settings.translation_tier.setCurrentIndex(settings.translation_tier.findData("quality"))
    settings.apply()
    out["saved"] = ike.config["translate_tier"]
    settings.close()
    win.show_translate_panel()
    _menu, panel = win.panel_of("translate")
    out["again"] = [panel.tier.currentData(), panel.download.isVisible()]
    panel._close()
    # a private window keeps its own choice, never saved
    priv = ike.new_window(private=True)
    yield from load(priv.current_view(), "__SITE__/article")
    priv.show_translate_panel()
    _menu, panel = priv.panel_of("translate")
    panel.tier.setCurrentIndex(panel.tier.findData("fast"))
    out["private"] = [priv.translate_tier(), win.translate_tier(), ike.config["translate_tier"]]
    panel._close()
    priv.close()
'''


def test_settings_choose_fast_or_quality_models(run_ike, site):  # noqa: F811
    out = run_ike(SETTINGS.replace("__SITE__", site), settings={"translate_target": "it", "translate_tier": "quality"},
                  timeout=120)
    assert out["quality"] == ["quality", "This translation needs the Deutsch → Italiano model · 9 B", True, False,
                              ["de-it/tiny@1"]]
    assert out["panel_fast"] == ["fast", False, False, True]
    assert out["combo"] == ["fast", 2]
    assert out["saved"] == "quality"
    assert out["again"] == ["quality", True]
    assert out["private"] == ["fast", "quality", "quality"]
