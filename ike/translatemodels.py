"""Install signed-catalog translation assets without importing the engine."""

import fcntl
import hashlib
import json
import os
import re
import stat
import tempfile
import time
import urllib.request
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from .osinfo import app_dir
from .translatehw import MAX_FILE_SIZE, MODEL_FILES, MODEL_ID, PYTHON_TAGS, validate_artifact, validate_model

_CHUNK = 64 * 1024
_SOCKET_TIMEOUT = 15
_DOWNLOAD_TIMEOUT = 15 * 60
_MAX_WHEEL_ENTRIES = 4096
_MAX_EXPANDED_WHEEL_SIZE = MAX_FILE_SIZE
_RUNTIME_ID = r"[0-9a-f]{64}-cp(?:314|315)"
_RECEIPT = ".ike-install.json"
_MAX_RECEIPT_BYTES = 1024 * 1024
_WHEEL_PACKAGES = {"ctranslate2", "ctranslate2.libs", "sentencepiece", "sentencepiece.libs"}


class InstallError(ValueError):
    """The asset could not be installed safely."""


class InstallCancelled(InstallError):
    """The caller cancelled the installation."""


class _HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _https_url(newurl):
            fp.close()
            raise InstallError("Translation downloads require HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _https_url(url):
    address = urlsplit(url)
    return address.scheme == "https" and address.hostname and address.username is None


def _check_cancelled(cancelled):
    if cancelled is not None and cancelled():
        raise InstallCancelled("Translation installation cancelled")


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _file_mode(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return 0


def _directory(path, create=False):
    mode = _file_mode(path)
    if not mode and create:
        path.mkdir(mode=0o700, exist_ok=True)
        mode = _file_mode(path)
    if mode and not stat.S_ISDIR(mode):
        raise InstallError("An installation directory is not a real directory")
    return bool(mode)


def _write_receipt(path, receipt):
    with (path / _RECEIPT).open("x", encoding="utf-8") as file:
        json.dump(receipt, file, sort_keys=True)
        file.flush()
        os.fsync(file.fileno())


def _read_receipt(path):
    receipt = path / _RECEIPT
    if not stat.S_ISREG(_file_mode(receipt)):
        return None
    try:
        with receipt.open(encoding="utf-8") as file:
            data = file.read(_MAX_RECEIPT_BYTES + 1)
            if len(data) <= _MAX_RECEIPT_BYTES:
                return json.loads(data)
    except (FileNotFoundError, ValueError, RecursionError):
        return None


def _recorded_install(path, kind):
    receipt = _read_receipt(path)
    if not isinstance(receipt, dict) or set(receipt) != {"assets", "files"}:
        return None
    files, assets = receipt["files"], receipt["assets"]
    if not (isinstance(files, dict) and files and isinstance(assets, dict) and assets):
        return None
    if not all(isinstance(item, list) and len(item) == 2 and isinstance(item[0], str)
               and re.fullmatch(r"[a-f0-9]{64}", item[0]) and type(item[1]) is int
               and 0 < item[1] <= MAX_FILE_SIZE for item in assets.values()):
        return None
    if kind == "models":
        if not files.keys() <= MODEL_FILES or files != {name: info[1] for name, info in assets.items()}:
            return None
    elif set(assets) != {"wheel"}:
        return None

    actual = {}
    for directory, subdirs, names in os.walk(path, followlinks=False):
        for name in subdirs:
            if kind == "models" or not stat.S_ISDIR(_file_mode(Path(directory) / name)):
                return None
        for name in names:
            file = Path(directory) / name
            if file == path / _RECEIPT:
                continue
            try:
                info = file.lstat()
            except FileNotFoundError:
                return None
            if not stat.S_ISREG(info.st_mode):
                return None
            actual[file.relative_to(path).as_posix()] = info.st_size
    return assets if actual == files else None


def _artifact_identity(artifact):
    return [artifact["sha256"].lower(), artifact["size"]]


def _download(artifact, destination, opener, cancelled, progress):
    size = artifact["size"]
    end = time.monotonic() + _DOWNLOAD_TIMEOUT
    received = 0
    digest = hashlib.sha256()
    _check_cancelled(cancelled)
    request = urllib.request.Request(artifact["url"], headers={"Accept-Encoding": "identity"})
    with opener(request, timeout=_SOCKET_TIMEOUT) as response:
        if not _https_url(response.geturl()):
            raise InstallError("Translation downloads require HTTPS")
        content_length = response.headers.get("Content-Length")
        if content_length is not None and content_length != str(size):
            raise InstallError("Translation download size does not match the catalog")
        with destination.open("xb") as file:
            while True:
                _check_cancelled(cancelled)
                if time.monotonic() >= end:
                    raise InstallError("Translation download timed out")
                data = response.read1(min(_CHUNK, size - received + 1))
                if not data:
                    break
                received += len(data)
                if received > size:
                    raise InstallError("Translation download exceeds the catalog size")
                digest.update(data)
                file.write(data)
                if progress is not None:
                    progress(received)
            if received != size:
                raise InstallError("Translation download size does not match the catalog")
            if digest.hexdigest() != artifact["sha256"].lower():
                raise InstallError("Translation download SHA-256 does not match the catalog")
            file.flush()
            os.fsync(file.fileno())
    _check_cancelled(cancelled)


def _wheel_path(member):
    name = member.orig_filename.rstrip("/")
    parts = name.split("/")
    if any(not re.fullmatch(r"[a-zA-Z0-9_.+-]+", part) or part in (".", "..") for part in parts):
        raise InstallError("Invalid runtime wheel path")
    directory = member.is_dir()
    if member.orig_filename != name + ("/" if directory else ""):
        raise InstallError("Invalid runtime wheel path")
    mode = stat.S_IFMT(member.external_attr >> 16)
    if mode not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
        raise InstallError("Runtime wheel contains an unsafe file type")

    package = parts[0]
    if package not in _WHEEL_PACKAGES or (len(parts) == 1 and not directory):
        raise InstallError("Unexpected runtime wheel member")
    if package == "ctranslate2" and not directory:
        python_file = parts[-1].endswith(".py")
        extension = len(parts) == 2 and re.fullmatch(r"_ext[^/]*\.so", parts[-1])
        if not (python_file or extension):
            raise InstallError("Unexpected CTranslate2 runtime file")
    return Path(*parts)


def _extract_wheel(wheel, destination, cancelled):
    try:
        with zipfile.ZipFile(wheel) as archive:
            members = archive.infolist()
            if not 0 < len(members) <= _MAX_WHEEL_ENTRIES:
                raise InstallError("Runtime wheel has an invalid number of entries")
            if sum(member.file_size for member in members) > _MAX_EXPANDED_WHEEL_SIZE:
                raise InstallError("Runtime wheel exceeds the expanded size limit")
            paths = set()
            files = {}
            for member in members:
                _check_cancelled(cancelled)
                relative = _wheel_path(member)
                if relative in paths:
                    raise InstallError("Runtime wheel contains a duplicate path")
                paths.add(relative)
                path = destination / relative
                if member.is_dir():
                    if member.file_size:
                        raise InstallError("Runtime wheel directory contains data")
                    path.mkdir(parents=True, exist_ok=True)
                    continue
                files[relative.as_posix()] = member.file_size
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, path.open("xb") as file:
                    remaining = member.file_size
                    while True:
                        _check_cancelled(cancelled)
                        data = source.read(min(_CHUNK, remaining + 1))
                        if not data:
                            break
                        remaining -= len(data)
                        if remaining < 0:
                            raise InstallError("Runtime wheel entry exceeds its declared size")
                        file.write(data)
                    if remaining:
                        raise InstallError("Runtime wheel entry has an invalid size")
                    file.flush()
                    os.fsync(file.fileno())
    except (zipfile.BadZipFile, EOFError, RuntimeError, NotImplementedError, OSError, zlib.error) as exc:
        raise InstallError("Invalid runtime wheel") from exc
    if not files:
        raise InstallError("Runtime wheel does not contain any files")
    for directory, _, _ in os.walk(destination, topdown=False):
        _sync_directory(directory)
    return files


class ModelStore:
    """Manage versioned files under the I.K.E. data directory.

    Only an explicit install call downloads assets. Callers must avoid all
    install and remove calls from private windows. Progress callbacks receive
    (bytes received, total download bytes) and cancellation callbacks return a
    boolean. Both run in the calling thread.
    """

    def __init__(self, root=None, *, opener=None):
        self.root = Path(root) if root is not None else app_dir("data") / "translate"
        self.models_root = self.root / "models"
        self.runtime_root = self.root / "runtime"
        self._opener = opener or urllib.request.build_opener(_HTTPSRedirect()).open
        self._default_root = root is None

    def _root_exists(self, create=False):
        if self._default_root:
            if create:
                self.root.parent.parent.mkdir(parents=True, exist_ok=True)
            if not _directory(self.root.parent, create):
                return False
        elif create:
            self.root.parent.mkdir(parents=True, exist_ok=True)
        return _directory(self.root, create)

    @contextmanager
    def _lock(self):
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def _find(self, kind, identifier, *, create=False):
        if not self._root_exists(create):
            return None
        parent = self.root
        *parents, leaf = (kind + "/" + identifier).split("/")
        for component in parents:
            directory = parent / component
            if not _directory(directory, create):
                return None
            if create:
                _sync_directory(parent)
            parent = directory
        return parent / leaf

    def _installed_path(self, kind, identifier, assets=None):
        target = self._find(kind, identifier)
        if target is None or not _directory(target):
            return None
        found = _recorded_install(target, kind)
        if found is None:
            return None
        if assets is not None and found != assets:
            raise InstallError("Conflicting translation asset. Publish changed assets under a new version.")
        return target

    def _publish(self, kind, identifier, stage, receipt, cancelled):
        _write_receipt(stage, receipt)
        _sync_directory(stage)
        with self._lock():
            _check_cancelled(cancelled)
            existing = self._installed_path(kind, identifier, receipt["assets"])
            if existing is not None:
                return existing
            target = self._find(kind, identifier, create=True)
            if _directory(target):
                # Any complete installation was handled above. Put incomplete
                # content in the staging tree so it is cleaned up with the stage.
                incomplete = stage.with_name("incomplete")
                os.replace(target, incomplete)
                try:
                    os.replace(stage, target)
                except OSError:
                    os.replace(incomplete, target)
                    raise
            else:
                os.replace(stage, target)
            _sync_directory(target.parent)
            return target

    def install_model(self, model, *, cancelled=None, progress=None):
        """Install all of a catalog entry's files and return its directory."""
        validate_model(model)
        identifier = model["id"]
        files = [artifact.copy() for artifact in model["files"]]
        assets = {artifact["name"]: _artifact_identity(artifact) for artifact in files}
        receipt = {"assets": assets, "files": {artifact["name"]: artifact["size"] for artifact in files}}
        _check_cancelled(cancelled)
        installed = self._installed_path("models", identifier, assets)
        if installed is not None:
            return installed
        total = sum(artifact["size"] for artifact in files)
        self._root_exists(create=True)
        with tempfile.TemporaryDirectory(prefix=".install-", dir=self.root) as temporary:
            stage = Path(temporary) / "asset"
            stage.mkdir(mode=0o700)
            downloaded = 0

            def report(received):
                if progress is not None:
                    progress(downloaded + received, total)

            for artifact in files:
                _download(artifact, stage / artifact["name"], self._opener, cancelled, report)
                downloaded += artifact["size"]
            return self._publish("models", identifier, stage, receipt, cancelled)

    def install_runtime(self, python_tag, artifact, *, cancelled=None, progress=None):
        """Verify and expand a wheel into a versioned runtime directory."""
        identifier = self._runtime_identifier(python_tag, artifact)
        artifact = artifact.copy()
        assets = {"wheel": _artifact_identity(artifact)}
        _check_cancelled(cancelled)
        installed = self._installed_path("runtime", identifier, assets)
        if installed is not None:
            return installed

        def report(received):
            if progress is not None:
                progress(received, artifact["size"])

        self._root_exists(create=True)
        with tempfile.TemporaryDirectory(prefix=".install-", dir=self.root) as temporary:
            wheel = Path(temporary) / "runtime.whl"
            stage = Path(temporary) / "asset"
            stage.mkdir(mode=0o700)
            _download(artifact, wheel, self._opener, cancelled, report)
            files = _extract_wheel(wheel, stage, cancelled)
            return self._publish("runtime", identifier, stage, {"assets": assets, "files": files}, cancelled)

    @staticmethod
    def _runtime_identifier(python_tag, artifact):
        if not isinstance(python_tag, str) or python_tag not in PYTHON_TAGS:
            raise InstallError("Unsupported Python runtime tag")
        validate_artifact(artifact)
        return f"{artifact['sha256'].lower()}-{python_tag}"

    @staticmethod
    def _check_model_id(model_id):
        if not isinstance(model_id, str) or not re.fullmatch(MODEL_ID, model_id):
            raise InstallError("Invalid translation model ID")

    def model_path(self, model_id):
        """Return the directory of an installed model, if present."""
        self._check_model_id(model_id)
        return self._installed_path("models", model_id)

    def runtime_path(self, python_tag, artifact):
        """Return the installed directory of the requested catalog wheel."""
        identifier = self._runtime_identifier(python_tag, artifact)
        return self._installed_path("runtime", identifier, {"wheel": _artifact_identity(artifact)})

    def installed_models(self):
        """List installed models as a mapping from catalog IDs to directories."""
        if not self._root_exists() or not _directory(self.models_root):
            return {}
        return {
            f"{pair.name}/{path.name}": path
            for pair in sorted(self.models_root.iterdir()) if stat.S_ISDIR(_file_mode(pair))
            for path in sorted(pair.iterdir()) if re.fullmatch(MODEL_ID, f"{pair.name}/{path.name}")
            and stat.S_ISDIR(_file_mode(path)) and _recorded_install(path, "models") is not None
        }

    def installed_runtimes(self):
        """List installed runtimes by wheel digest and Python tag."""
        if not self._root_exists() or not _directory(self.runtime_root):
            return {}
        return {
            path.name: path for path in sorted(self.runtime_root.iterdir())
            if re.fullmatch(_RUNTIME_ID, path.name) and stat.S_ISDIR(_file_mode(path))
            and _recorded_install(path, "runtime") is not None
        }

    def disk_usage(self):
        """Return the bytes occupied by regular files in published installations."""
        size = 0
        for path in (*self.installed_models().values(), *self.installed_runtimes().values()):
            for directory, _, files in os.walk(path, followlinks=False):
                for name in files:
                    try:
                        info = (Path(directory) / name).lstat()
                    except FileNotFoundError:  # removed concurrently
                        continue
                    if stat.S_ISREG(info.st_mode):
                        size += info.st_size
        return size

    def remove_model(self, model_id):
        """Remove an installed model and return whether one was found."""
        self._check_model_id(model_id)
        if not self._root_exists():
            return False
        with self._lock():
            path = self._find("models", model_id)
            if path is None or not _directory(path):
                return False
            with tempfile.TemporaryDirectory(prefix=".remove-", dir=self.root) as temporary:
                os.replace(path, Path(temporary) / "asset")
                _sync_directory(path.parent)
        return True
