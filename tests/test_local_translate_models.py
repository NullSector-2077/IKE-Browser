"""Model downloads and runtime extraction use only a loopback fixture."""

import hashlib
import io
import stat
import threading
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ike import translatemodels
from ike.translatemodels import InstallCancelled, InstallError, ModelStore


def artifact(name, data):
    return {
        "name": name, "url": f"https://assets.invalid/{name}",
        "sha256": hashlib.sha256(data).hexdigest(), "size": len(data),
    }


def model(*files, version=1):
    return {
        "id": f"en-it/tiny@{version}", "source": "en", "target": "it", "tier": "fast",
        "licence": "Apache-2.0", "attribution": "Test fixture", "source_revision": "test",
        "files": list(files),
    }


@pytest.fixture
def assets(tmp_path):
    payloads = {}
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            data, advertised_size = payloads[self.path.removeprefix("/")]
            self.send_response(200)
            if advertised_size is not None:
                self.send_header("Content-Length", str(advertised_size))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, _format, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def loopback(request, timeout):
            # The signed catalog still uses HTTPS. Only this test transport
            # replaces the destination with bytes served by the local fixture.
            response = opener.open(f"http://127.0.0.1:{server.server_port}{request.selector}", timeout=timeout)
            response.url = request.full_url
            return response

        try:
            yield ModelStore(tmp_path / "translate", opener=loopback), payloads, requests
        finally:
            server.shutdown()
            thread.join()


def test_versioned_install_and_remove(assets):
    store, payloads, requests = assets
    payloads.update({"model.bin": (b"model", 5), "config.json": (b"{}", 2)})
    version_one = model(artifact("model.bin", b"model"), artifact("config.json", b"{}"))
    progress = []
    first = store.install_model(version_one, progress=lambda count, total: progress.append((count, total)))
    assert first == store.models_root / "en-it" / "tiny@1"
    assert (first / "model.bin").read_bytes() == b"model"
    assert progress == [(5, 7), (7, 7)]
    assert store.install_model(version_one) == first
    assert requests == ["/model.bin", "/config.json"]
    assert store.disk_usage() >= 7

    payloads["model.bin"] = b"new", 3
    with pytest.raises(InstallError, match="new version"):
        store.install_model(model(artifact("model.bin", b"new")))
    second = store.install_model(model(artifact("model.bin", b"new"), version=2))
    assert (first / "model.bin").read_bytes() == b"model"
    assert (second / "model.bin").read_bytes() == b"new"
    assert store.installed_models() == {"en-it/tiny@1": first, "en-it/tiny@2": second}
    assert store.remove_model("en-it/tiny@1")
    assert not first.exists()
    assert not store.remove_model("en-it/tiny@1")
    assert store.model_path("en-it/tiny@2") == second


@pytest.mark.parametrize(("payload", "advertised_size", "error"), [
    (b"bad!!", 5, "SHA-256"),
    (b"four", 4, "size"),
    (b"four", 5, "size"),  # interrupted after the headers and part of the body
    (b"larger", None, "exceeds"),
])
def test_bad_download_preserves_installed_version(assets, payload, advertised_size, error):
    store, payloads, _requests = assets
    payloads["model.bin"] = b"old", 3
    installed = store.install_model(model(artifact("model.bin", b"old")))
    payloads["model.bin"] = payload, advertised_size

    with pytest.raises(InstallError, match=error):
        store.install_model(model(artifact("model.bin", b"model"), version=2))

    assert (installed / "model.bin").read_bytes() == b"old"
    assert store.installed_models() == {"en-it/tiny@1": installed}
    assert list(store.root.iterdir()) == [store.models_root]


def test_cancel_after_receiving_bytes_leaves_no_asset(assets):
    store, payloads, requests = assets
    payloads.update({"model.bin": (b"model", 5), "config.json": (b"{}", 2)})
    received = []

    with pytest.raises(InstallCancelled):
        store.install_model(model(artifact("model.bin", b"model"), artifact("config.json", b"{}")),
                            cancelled=lambda: bool(received),
                            progress=lambda count, _total: received.append(count))

    assert received == [5]
    assert requests == ["/model.bin"]
    assert not list(store.root.iterdir())


def test_concurrent_retries_publish_one_complete_model(assets):
    store, payloads, _requests = assets
    payloads["model.bin"] = b"model", 5
    entry = model(artifact("model.bin", b"model"))
    barrier = threading.Barrier(2, timeout=5)

    def install():
        return store.install_model(entry, progress=lambda *_: barrier.wait())

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(install)
        second = pool.submit(install)
        installed = first.result(timeout=10)
        assert second.result(timeout=10) == installed

    assert (installed / "model.bin").read_bytes() == b"model"
    assert store.installed_models() == {"en-it/tiny@1": installed}
    assert list(store.root.iterdir()) == [store.models_root]


def make_wheel(extra=()):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("ctranslate2/__init__.py", b"")
        archive.writestr("ctranslate2/_ext.test.so", b"extension fixture")
        archive.writestr("ctranslate2.libs/libctranslate2.so.4", b"library fixture")
        archive.writestr("sentencepiece/__init__.py", b"")
        archive.writestr("sentencepiece.libs/libspm.so", b"library fixture")
        for path, content in extra:
            archive.writestr(path, content)
    return data.getvalue()


def wheel_entry(payloads, data):
    payloads["runtime.whl"] = data, len(data)
    entry = artifact("runtime.whl", data)
    entry.pop("name")
    return dict(entry, licence="MIT AND Apache-2.0")


def test_install_verified_runtime(assets):
    store, payloads, requests = assets
    entry = wheel_entry(payloads, make_wheel())
    path = store.install_runtime("cp314", entry)

    assert path.parent == store.runtime_root
    assert (path / "ctranslate2.libs/libctranslate2.so.4").read_bytes() == b"library fixture"
    assert store.runtime_path("cp314", entry) == path
    assert store.runtime_path("cp315", entry) is None
    assert store.installed_runtimes() == {path.name: path}
    assert store.install_runtime("cp314", entry) == path
    assert requests == ["/runtime.whl"]


@pytest.mark.parametrize("filename", [
    "ctranslate2/../extra.py", "/ctranslate2/escape.py", "ctranslate2\\escape.py",
    "extra.py", "runtime-1.0.dist-info/RECORD", "ctranslate2/unexpected.so",
])
def test_reject_unsafe_wheel_members(assets, filename):
    store, payloads, _requests = assets
    entry = wheel_entry(payloads, make_wheel([(filename, b"fixture")]))

    with pytest.raises(InstallError):
        store.install_runtime("cp314", entry)

    assert store.installed_runtimes() == {}
    assert not list(store.root.iterdir())


def test_reject_wheel_symlink(assets):
    store, payloads, _requests = assets
    link = zipfile.ZipInfo("sentencepiece/linked.py")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    entry = wheel_entry(payloads, make_wheel([(link, b"/tmp/outside")]))

    with pytest.raises(InstallError, match="file type"):
        store.install_runtime("cp314", entry)

    assert not list(store.root.iterdir())


def test_reject_wheel_over_expanded_cap(assets, monkeypatch):
    store, payloads, _requests = assets
    entry = wheel_entry(payloads, make_wheel())
    monkeypatch.setattr(translatemodels, "_MAX_EXPANDED_WHEEL_SIZE", 10)

    with pytest.raises(InstallError, match="expanded size"):
        store.install_runtime("cp314", entry)

    assert not list(store.root.iterdir())


def test_model_path_checks_keep_removal_within_store(assets, tmp_path):
    store, payloads, requests = assets
    outside = tmp_path / "outside"
    outside.mkdir()
    store.root.mkdir()
    store.models_root.symlink_to(outside, target_is_directory=True)
    payloads["model.bin"] = b"model", 5

    with pytest.raises(InstallError, match="model ID"):
        store.remove_model("../outside")
    with pytest.raises(InstallError, match="real directory"):
        store.remove_model("en-it/tiny@1")
    with pytest.raises(InstallError, match="real directory"):
        store.install_model(model(artifact("model.bin", b"model")))

    assert not list(outside.iterdir())
    assert requests == []


def test_default_data_root_does_not_create_files_on_reads(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    store = ModelStore()
    assert store.root == tmp_path / "ike-browser" / "translate"
    assert store.disk_usage() == 0
    assert not list(tmp_path.iterdir())


def test_incomplete_published_model_can_be_repaired(assets, tmp_path):
    store, payloads, _requests = assets
    payloads["model.bin"] = b"model", 5
    entry = model(artifact("model.bin", b"model"))
    installed = store.install_model(entry)
    file = installed / "model.bin"
    external = tmp_path / "external"
    external.write_bytes(b"other")
    file.unlink()
    assert store.model_path(entry["id"]) is None
    file.symlink_to(external)
    assert store.installed_models() == {}
    assert store.install_model(entry) == installed
    assert not file.is_symlink()
    assert file.read_bytes() == b"model"
    assert external.read_bytes() == b"other"
