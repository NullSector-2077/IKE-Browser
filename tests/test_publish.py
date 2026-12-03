"""tools/publish.py, the owner's one command to sign and publish (no network).

The versions read from ike/__init__.py and the PKGBUILD, the package name with
its pkgrel (1.1.10-3, not always -1), the release notes taken from CHANGELOG.md,
the state of the "tests" check on GitHub, and the read-back of the published
files with a real Ed25519 key: a wrong signature, version or hash stops it.
"""

import base64
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


publish = load("publish", ROOT / "tools" / "publish.py")
make_release = load("make_release", ROOT / "tools" / "make-release.py")


def test_versions_of_this_repository_agree():
    version, pkgver, pkgrel = publish.versions(ROOT)
    assert version == pkgver and pkgrel.isdigit()


def test_package_name_keeps_the_pkgrel():
    assert publish.package_name("1.1.10", "3") == "ike-browser-1.1.10-3-x86_64.pkg.tar.zst"


def test_release_notes_are_the_version_section():
    log = "# Changelog\n\n## 1.1.11\n\n- Fix A.\n- Fix B.\n\n## 1.1.10\n\n- Old.\n"
    assert publish.release_notes(log, "1.1.11") == "- Fix A.\n- Fix B.\n"
    assert publish.release_notes(log, "1.1.10") == "- Old.\n"
    with pytest.raises(publish.Stop):
        publish.release_notes(log, "1.1.12")
    with pytest.raises(publish.Stop):
        publish.release_notes("# Changelog\n\n## 1.1.12\n\n## 1.1.11\n- x\n", "1.1.12")
    # the real CHANGELOG has a section for the current version
    version = publish.versions(ROOT)[0]
    assert publish.release_notes((ROOT / "CHANGELOG.md").read_text("utf-8"), version).strip()


@pytest.mark.parametrize("runs,state", [
    ([{"name": "tests", "status": "completed", "conclusion": "success"}], "ok"),
    ([{"name": "tests", "status": "completed", "conclusion": "failure"},
      {"name": "tests", "status": "completed", "conclusion": "success"}], "ok"),
    ([{"name": "tests", "status": "in_progress", "conclusion": None}], "running"),
    ([{"name": "tests", "status": "completed", "conclusion": "failure"}], "failed"),
    ([{"name": "tests", "status": "completed", "conclusion": "cancelled"}], "failed"),
    ([{"name": "build", "status": "completed", "conclusion": "success"}], "missing"),
    ([], "missing"),
])
def test_state_of_the_tests_on_github(runs, state):
    assert publish.tests_passed(runs) == state


def test_published_files_are_read_back(tmp_path):
    key = Ed25519PrivateKey.generate()
    pub = base64.b64encode(key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
    payload = b"the ike folder"
    manifest = (json.dumps({"version": "1.1.11", "payload": "ike-1.1.11.tar.gz",
                            "sha256": hashlib.sha256(payload).hexdigest()}) + "\n").encode()
    sig = base64.b64encode(key.sign(manifest)).decode()
    publish.check_published(manifest, sig + "\n", payload, "1.1.11", pub, make_release.verify)

    with pytest.raises(publish.Stop, match="firma"):
        publish.check_published(manifest.replace(b"1.1.11", b"1.1.12"), sig, payload, "1.1.11",
                                pub, make_release.verify)
    with pytest.raises(publish.Stop, match="versione"):
        publish.check_published(manifest, sig, payload, "1.1.12", pub, make_release.verify)
    with pytest.raises(publish.Stop, match="hash"):
        publish.check_published(manifest, sig, b"something else", "1.1.11", pub, make_release.verify)
    other = base64.b64encode(Ed25519PrivateKey.generate().public_key().public_bytes(
        Encoding.Raw, PublicFormat.Raw)).decode()
    with pytest.raises(publish.Stop, match="firma"):
        publish.check_published(manifest, sig, payload, "1.1.11", other, make_release.verify)


def test_nothing_secret_and_no_force():
    text = (ROOT / "tools" / "publish.py").read_text("utf-8")
    assert "--force" not in text and "push" not in text       # it never writes to the repository
    assert "--target" in text and "--dry-run" in text
    # the private key is only handed to make-release.py, never read here
    assert "load_key" not in text and "read_bytes" not in text


def test_each_check_is_asked_by_its_name():
    """1.1.23: a commit of main carried 112 checks; the first 100 held no "tests", and the
    publication stopped with "not started" although the tests had passed. Each check is now
    asked by its own name."""
    path = publish.check_runs_path("a" * 40, "tests")
    assert "check_name=tests" in path and "/commits/" + "a" * 40 + "/check-runs" in path
    assert "check_name=sandbox" in publish.check_runs_path("a" * 40, "sandbox")
    src = (publish.ROOT / "tools" / "publish.py").read_text("utf-8")
    assert "check-runs?per_page=100\" % (REPO, sha)" not in src


def _engine_catalog(tag):
    base = "https://github.com/NullSector-2077/IKE-Browser/releases/download/"
    return {
        "runtime": {"cp314": {"url": base + tag + "/runtime.zip", "sha256": "a" * 64, "size": 3}},
        "models": [{"files": [{"url": base + tag + "/en-it.model.bin", "sha256": "b" * 64, "size": 4},
                              {"url": base + "v1.1.0/old.model.bin", "sha256": "c" * 64, "size": 5}]}],
    }


def test_translation_engine_files_of_this_release_only():
    """Only the files the catalog places in this release are taken and published; the ones of an
    earlier release stay where they are."""
    wanted = publish.engine_items(_engine_catalog("v1.1.41"), "v1.1.41")
    assert wanted == {"runtime.zip": ("a" * 64, 3), "en-it.model.bin": ("b" * 64, 4)}
    assert publish.engine_items(_engine_catalog("v1.1.41"), "v1.1.42") == {}
    bad = _engine_catalog("v1.1.41")
    bad["runtime"]["cp314"]["url"] += "/../x"
    with pytest.raises(publish.Stop, match="non valido"):
        publish.engine_items(bad, "v1.1.41")
    # one model serving several languages (en-zls: Bosnian, Croatian...): each entry names its files
    shared = _engine_catalog("v1.1.41")
    shared["models"].append({"files": [dict(shared["models"][0]["files"][0])]})
    assert publish.engine_items(shared, "v1.1.41") == wanted
    shared["models"][1]["files"][0]["sha256"] = "d" * 64          # the same name, another file
    with pytest.raises(publish.Stop, match="non valido"):
        publish.engine_items(shared, "v1.1.41")


def test_translation_engine_files_are_checked(tmp_path):
    good = tmp_path / "en-it.model.bin"
    good.write_bytes(b"data")
    wanted = {"en-it.model.bin": (hashlib.sha256(b"data").hexdigest(), 4)}
    assert publish.check_engine_files(tmp_path, wanted) == [good]
    good.write_bytes(b"dat4")                                     # same size, other content
    with pytest.raises(publish.Stop, match="en-it.model.bin"):
        publish.check_engine_files(tmp_path, wanted)
    with pytest.raises(publish.Stop, match="runtime.zip"):
        publish.check_engine_files(tmp_path, {"runtime.zip": ("a" * 64, 3)})
    publish.check_engine_published({"en-it.model.bin": 4, "stable.json": 9}, wanted)
    with pytest.raises(publish.Stop, match="en-it.model.bin"):
        publish.check_engine_published({"en-it.model.bin": 3}, wanted)


def test_the_bundled_translation_catalog_is_published_with_a_version():
    """Every file the bundled catalog names is in a version's own release (vX.Y.Z): publish.py
    uploads it with the version that first names it."""
    catalog = json.loads((ROOT / "ike" / "resources" / "translate-catalog.json").read_text("utf-8"))
    version = publish.versions(ROOT)[0]
    urls = [i["url"] for i in catalog["runtime"].values()] + [
        f["url"] for m in catalog["models"] for f in m["files"]]
    assert urls and all("/releases/download/v" in url for url in urls)
    tags = {url.split("/releases/download/")[1].split("/")[0] for url in urls}
    assert all(tuple(map(int, t[1:].split("."))) <= tuple(map(int, version.split("."))) for t in tags)
    if "v" + version in tags:
        assert publish.engine_items(catalog, "v" + version)


def test_translation_engine_files_do_not_stay_on_the_owners_computer():
    """The engine's files (hundreds of MB) only pass through the owner's computer: removed when the
    publication ends, published, dry run or stopped."""
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert "    finally:\n        shutil.rmtree(engine_work, ignore_errors=True)" in body
    assert body.index("try:") < body.index("translator = engine_files(") < body.index("finally:")


def test_nothing_of_a_signature_stays_on_the_owners_computer(tmp_path):
    """The owner's request of 2026-12-03: makepkg's folders, every package, the signed files, the notes, the
    translation engine's files and the build's Rust downloads go, of this version and of earlier ones; what
    these tools do not make stays."""
    made = ["src/target/release/libike_adblock.so", "pkg/ike-browser/usr/bin/ike-browser",
            "ike-browser-1.1.41-1-x86_64.pkg.tar.zst", "ike-browser-1.1.42-1-x86_64.pkg.tar.zst",
            "dist/release-1.1.41/stable.json", "dist/release-1.1.42/stable.json.sig", "dist/notes-1.1.42.md",
            "dist/translate-engine-1.1.42/files/en-it-base-1.model.bin", "dist/build-1.1.42/cargo/registry/x"]
    kept = ["ike/__init__.py", "PKGBUILD", "tools/publish.py"]
    for name in made + kept:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    publish.tidy(tmp_path)
    assert not any((tmp_path / name).exists() for name in made)
    assert not (tmp_path / "dist").exists()
    assert all((tmp_path / name).exists() for name in kept)
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "mine.txt").write_text("x")             # not the tools': it stays, and its folder
    publish.tidy(tmp_path)
    assert (tmp_path / "dist" / "mine.txt").exists()
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert body.index("finally:") < body.index("        tidy()")
    assert '"CARGO_HOME": str(ROOT / "dist" / ("build-" + version) / "cargo")' in body


def test_translation_engine_files_come_from_several_runs_each_checked():
    """AUTOMAT builds only what changed (tools/translate-update.py): one release's files may come from the first
    build and from later candidates; a file is taken from a run only when that run's catalog names it with the
    hash and size of the catalog of this commit."""
    missing = {"a.bin": ("a" * 64, 1), "b.bin": ("b" * 64, 2)}
    assert publish.engine_useful(missing, {"a.bin": ("a" * 64, 1), "b.bin": ("c" * 64, 2)}) == ["a.bin"]
    assert publish.engine_useful(missing, {}) == []
    assert set(publish.ENGINE_WORKFLOWS) == {"translate-engine.yml", "daily-maintenance.yml"}


def test_the_catalogs_older_files_must_be_on_their_releases():
    """A file the catalog keeps from an earlier version is looked for on that version's release before
    anything is published."""
    catalog = _engine_catalog("v1.1.41")
    catalog["models"].append({"files": [{"url": "https://github.com/%s/releases/download/v1.1.42/x.bin"
                                                % publish.REPO, "sha256": "e" * 64, "size": 5}]})
    old = {"v1.1.0": {"old.model.bin": ("c" * 64, 5)}}
    assert publish.engine_older(catalog, "v1.1.42") == dict(old, **{"v1.1.41": publish.engine_items(catalog, "v1.1.41")})
    assert publish.engine_older(catalog, "v1.1.41") == dict(old, **{"v1.1.42": {"x.bin": ("e" * 64, 5)}})
    with pytest.raises(publish.Stop, match="v1.1.41 mancano"):
        publish.check_engine_published({}, publish.engine_items(catalog, "v1.1.41"), "v1.1.41")
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert body.index("engine_older(catalog, tag)") < body.index('"gh", "release", "create"')
