import pytest

from ike.translatehw import MAX_FILE_SIZE, PYTHON_TAGS, choose_route, load_catalog, validate_catalog


def model(source, target, variant="tiny", revision=1):
    return {
        "id": f"{source}-{target}/{variant}@{revision}",
        "source": source, "target": target,
        "tier": "fast" if variant == "tiny" else "quality",
        "licence": "MIT", "attribution": "Test fixture", "source_revision": "a" * 40,
        "files": [{"name": "model.bin", "url": "https://example.test/asset", "sha256": "a" * 64, "size": 1}],
    }


def test_bundled_catalog_and_language_routes():
    bundled = load_catalog()
    # everything is downloaded from I.K.E.'s own release, for every Python the package supports
    release = "https://github.com/NullSector-2077/IKE-Browser/releases/download/"
    assert set(bundled["runtime"]) == PYTHON_TAGS
    assert all(item["url"].startswith(release) for item in bundled["runtime"].values())
    assert all(item["url"].startswith(release) for entry in bundled["models"] for item in entry["files"])
    assert all("model.bin" in {item["name"] for item in entry["files"]} for entry in bundled["models"])
    # every language reaches every other through English, where both have a model
    assert [entry["id"] for entry in choose_route(bundled, "fr", "it")] == ["fr-en/tiny@1", "en-it/tiny@1"]
    first, second = model("de", "en"), model("en", "it")
    catalog = {"version": 1, "runtime": {}, "models": [first, second]}
    assert choose_route(validate_catalog(catalog), "de", "it") == (first, second)
    assert choose_route(catalog, "fr", "it") == ()
    assert choose_route(catalog, "it", "it") == ()
    older, newer, quality = model("de", "it"), model("de", "it", revision=2), model("de", "it", "base")
    catalog["models"] += [older, newer, quality]
    assert choose_route(validate_catalog(catalog), "de", "it") == (newer,)
    assert choose_route(catalog, "de", "it", tier="quality") == (quality,)


@pytest.mark.parametrize(("field", "value"), [
    ("name", "../model.bin"), ("name", "dir/model.bin"), ("name", "unlisted.bin"),
    ("url", "http://example.test/"), ("url", "https://"), ("url", "https://user@example.test/"),
    ("url", "https://example.test:invalid/"), ("url", "https://example.test/a\n"),
    ("size", 0), ("size", True), ("size", MAX_FILE_SIZE + 1), ("sha256", "z" * 64), ("extra", None),
])
def test_rejects_bad_artifacts(field, value):
    entry = model("en", "it")
    entry["files"][0][field] = value
    with pytest.raises(ValueError):
        validate_catalog({"version": 1, "runtime": {}, "models": [entry]})


def test_runtime_and_duplicate_catalog_entries(tmp_path):
    artifact = {"url": "https://example.test/runtime", "sha256": "0" * 64, "size": 1, "licence": "MIT"}
    catalog = {"version": 1, "runtime": {"cp314": artifact}, "models": []}
    assert validate_catalog(catalog) == catalog
    with pytest.raises(ValueError):
        validate_catalog({**catalog, "runtime": {"cp313": artifact}})
    entry = model("en", "it")
    with pytest.raises(ValueError):
        validate_catalog({**catalog, "models": [entry, entry]})
    with pytest.raises(ValueError):
        validate_catalog({**catalog, "extra": None})
    path = tmp_path / "duplicate.json"
    path.write_text('{"version": 1, "runtime": {}, "models": [], "models": []}')
    with pytest.raises(ValueError, match="Duplicate"):
        load_catalog(path)


def test_target_tokens_and_shared_files():
    """A model serving several languages is one entry per language, naming the same files, each with
    the token that tells the model which language to write."""
    croatian, serbian = model("en", "hr", "base"), model("en", "sr", "base")
    croatian["target_token"], serbian["target_token"] = ">>hrv<<", ">>srp_Cyrl<<"
    catalog = {"version": 1, "runtime": {}, "models": [croatian, serbian]}
    assert validate_catalog(catalog) == catalog
    for bad in ("hrv", ">>hrv", ">>HRV<<", ">>hrv<< ", ">>a_b<<", 7, None):
        croatian["target_token"] = bad
        with pytest.raises(ValueError, match="token"):
            validate_catalog(catalog)
    bundled = load_catalog()
    tokens = {entry["id"]: entry.get("target_token") for entry in bundled["models"]}
    if "en-hr/base@1" in tokens:
        assert tokens["en-hr/base@1"] == ">>hrv<<" and tokens["en-sr/base@1"] == ">>srp_Cyrl<<"
        shared = {entry["id"]: entry["files"] for entry in bundled["models"]}
        assert shared["en-hr/base@1"] == shared["en-sr/base@1"]
        assert [entry["id"] for entry in choose_route(bundled, "hr", "it")] == ["hr-en/base@1", "en-it/tiny@1"]
