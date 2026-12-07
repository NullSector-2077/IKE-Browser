"""The temporary download lease, destination collision and inode checks."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from ike.downloadfiles import DownloadStorage, file_stamp, prepare_file, publish_file, read_file


def test_stale_downloads_are_cleaned_without_touching_live_runs(tmp_path):
    root = tmp_path / "downloads-tmp"
    active = DownloadStorage(root)
    stage = active.allocate()
    detached = subprocess.check_output([
        sys.executable, "-c",
        "import sys; from pathlib import Path; from ike.downloadfiles import DownloadStorage;"
        " store = DownloadStorage(Path(sys.argv[1])); print(store.allocate())", str(root),
    ], text=True).strip()
    stale = Path(detached)
    assert stale.exists()
    staged = stage / "payload"
    staged.write_bytes(b"unfinished private file")
    note = tmp_path / "untouched.txt"
    note.write_text("untouched")
    (root / "run-link").symlink_to(tmp_path, target_is_directory=True)
    other = DownloadStorage(root)
    assert not stale.exists() and staged.is_file() and note.read_text() == "untouched"
    assert stage.stat().st_mode & 0o777 == 0o700
    active.close()
    other.close()
    assert not stage.exists()


@pytest.mark.parametrize("cross_device", [False, True])
def test_verified_bytes_are_published_without_replacing_files(tmp_path, cross_device):
    base = Path("/dev/shm") if cross_device else tmp_path
    if cross_device and (not base.is_dir() or base.stat().st_dev == tmp_path.stat().st_dev):
        pytest.skip("a second local filesystem is unavailable")
    source = tmp_path / "payload"
    source.write_bytes(b"verified bytes")
    with read_file(source, protect=True) as stream:
        stamp = file_stamp(stream.fileno())
    with tempfile.TemporaryDirectory(dir=base) as folder:
        target = Path(folder) / "notes.txt"
        target.write_bytes(b"existing file")
        target.with_name("notes (1).txt").symlink_to(target)
        with prepare_file(source, stamp, target, lambda: False) as ready:
            assert len(list(target.parent.iterdir())) == 2
            saved = publish_file(ready, target)
            assert saved.read_bytes() == b"verified bytes"
            assert saved.name == "notes (2).txt"
            assert saved.stat().st_mode & 0o777 == 0o600
            assert saved.stat().st_ino == os.fstat(ready.fd).st_ino
        assert target.read_bytes() == b"existing file"
        assert target.with_name("notes (1).txt").is_symlink()
        source = tmp_path / "second-payload"
        source.write_bytes(b"second verified file")
        with read_file(source, protect=True) as stream:
            stamp = file_stamp(stream.fileno())
        target = target.with_name("second.txt")
        with prepare_file(source, stamp, target, lambda: False) as ready:
            if not cross_device:
                source.write_bytes(b"changed after checking")
            else:
                os.pwrite(ready.fd, b"changed", 0)
            with pytest.raises(OSError):
                publish_file(ready, target)
        source.write_bytes(b"updated again")
        with pytest.raises(OSError):
            prepare_file(source, stamp, target, lambda: False)
        assert sorted(path.name for path in target.parent.iterdir()) == [
            "notes (1).txt", "notes (2).txt", "notes.txt"]
