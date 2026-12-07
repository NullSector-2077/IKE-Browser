"""Local content decisions from inert files, including archive and hash limits."""

import base64
import bz2
import gzip
import hashlib
import io
import lzma
import tarfile
import time
import tracemalloc
import zipfile

import pytest

from ike import downloadarchive, downloadverify

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0YsAAAAASUVORK5CYII=")
SCRIPT = b"#!/bin/sh\n# inert download test\n"


@pytest.mark.parametrize(("data", "name", "mime", "reasons"), [
    (PNG, "photo.png", "image/png", ()),
    (PNG, "photo.png", "application/octet-stream", ()),
    (PNG, "photo.png", "image/jpeg; charset=binary", ("format",)),
    (PNG, "notes.pdf", "application/pdf", ("format",)),
    (b"%PDF-1.4\n%%EOF\n", "guide.pdf", "application/pdf", ()),
    (b"Normal notes.\n", "notes.txt", "text/plain", ()),
    (b"\x00\x01\x12\x1c", "opaque.bin", "application/octet-stream", ()),
    (SCRIPT, "manual.txt", "text/plain", ("disguise",)),
    (SCRIPT, "tool.sh", "application/octet-stream", ()),
    (SCRIPT, "photo.jpg.sh", "text/plain", ("double",)),
    (SCRIPT, "photo\u202egnp.sh", "text/plain", ("name",)),
    (SCRIPT, "tool．sh", "text/plain", ("name", "disguise")),
    (b"\x7fELF\x02\x01\x01" + bytes(58), "image.png", "image/png", ("disguise",)),
    (b"\x7fELF\x02\x01\x01" + bytes(58), "file.exe", "application/octet-stream", ("format",)),
    (b"[Desktop Entry]\nType=Application\nName=Sample\n", "notes.txt", "text/plain", ("disguise",)),
    (b"[Desktop Entry]\nHeader example only.\n", "notes.txt", "text/plain", ()),
    (b"MZ is a pair of letters.\n", "notes.txt", "text/plain", ()),
    (PNG, "عکس\u200cخانواده.png", "image/png", ()),
    (PNG, "report\u2028photo.png", "image/png", ("name",)),
])
def test_content_and_name_independent_of_reported_type(data, name, mime, reasons):
    findings = downloadverify.check_content(io.BytesIO(data), (name, name), mime)
    assert tuple(result.reason for result in findings) == reasons
    assert "\u202e" not in downloadverify.display_name("one\u202e.txt")


def zip_payload(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def tar_payload(members):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, data in members.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


@pytest.mark.parametrize(("name", "members", "reason"), [
    ("files.zip", {"photo.png": PNG}, ""),
    ("files.tar", {"photo.png": PNG}, ""),
    ("files.tar.gz", {"photo.png": PNG}, ""),
    ("files.tar.xz", {"photo.png": PNG}, ""),
    ("files.tar.bz2", {"photo.png": PNG}, ""),
    ("files.zip", {"notes.txt": SCRIPT}, "archive_program"),
    ("files.tar.gz", {"photo.png": SCRIPT}, "archive_program"),
    ("files.tar", {"tools/tool.sh": SCRIPT}, "archive_program"),
    ("files.zip", {"bundle.zip": b"ordinary name suggesting another archive"}, "archive_nested"),
    ("document.docx", {"[Content_Types].xml": b"<Types/>", "word/document.xml": b"<document/>"}, ""),
    ("files.zip", {"notes.txt": b"Normal text\n"}, "archive_invalid"),
    ("files.zip", {"notes.txt": b"Normal text\n"}, "archive_encrypted"),
    ("files.zip", {"a.txt": b"a", "b.txt": b"b"}, "archive_limit"),
])
def test_archive_decisions(monkeypatch, name, members, reason):
    compressors = {".gz": gzip.compress, ".xz": lzma.compress, ".bz2": bz2.compress}
    suffix = "." + name.rsplit(".", 1)[-1]
    data = tar_payload(members) if suffix in (*compressors, ".tar") else zip_payload(members)
    if suffix in compressors:
        data = compressors[suffix](data)
    if reason == "archive_invalid":
        data = data[:-10]
    if reason == "archive_encrypted":
        # Set the ZIP metadata flag for the sample entry. The decision must precede any attempt to open it.
        directory = data.index(b"PK\x01\x02")
        data = data[:directory + 8] + bytes([data[directory + 8] | 1]) + data[directory + 9:]
    if reason == "archive_limit":
        monkeypatch.setattr(downloadarchive, "MAX_ENTRIES", 1)
    findings = downloadverify.check_content(io.BytesIO(data), (name,), "application/octet-stream")
    assert tuple(result.reason for result in findings) == ((reason,) if reason else ())


def test_arch_compressed_tar_with_or_without_the_standard_decoder():
    data = (b"(\xb5/\xfd`\x00'\x85\x02\x00T\x03notes.txt\x0000006440000011\x00\x00007626\x00 0\x00ustar\x000ordinary\n"
            b"\x00\t\x00\xf3\x05\xf0\x08\x01\n\x887\xa4\x06\x80\xe4\x00\x03h5\xc0\xb1r\x99\x9b\x00\x12")
    try:
        from compression import zstd
    except ImportError:
        zstd = None
    if zstd is not None:
        assert b"ordinary" in zstd.decompress(data)
    findings = downloadverify.check_content(io.BytesIO(data), ("notes.pkg.tar.zst",), "application/octet-stream")
    assert tuple(result.reason for result in findings) == (() if zstd is not None else ("archive_unsupported",))


def test_large_file_scan_and_optional_hash(tmp_path, slower, record_property):
    path = tmp_path / "large.bin"
    with path.open("wb") as target:
        target.truncate(8 * 1024 ** 3)
    with path.open("rb") as source:
        tracemalloc.start()
        started = time.monotonic()
        cpu_started = time.process_time()
        assert downloadverify.check_content(source, (path.name,), "") == ()
        assert downloadverify.check_hash(source, path.stat().st_size, "0" * 64, lambda: False) == "hash_limit"
        seconds = time.monotonic() - started
        cpu_seconds = time.process_time() - cpu_started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    slower("8 GiB download sample, seconds", seconds, 0.1)
    slower("8 GiB download sample, peak Python bytes", peak, 256 * 1024)
    record_property("sample_wall_ms", round(seconds * 1000, 3))
    record_property("sample_cpu_ms", round(cpu_seconds * 1000, 3))
    record_property("sample_peak_python_bytes", peak)
    expected = hashlib.sha256(PNG).hexdigest()
    assert downloadverify.expected_hash("  " + expected.upper()) == expected
    assert not downloadverify.expected_hash("digest: " + expected)
    assert downloadverify.check_hash(io.BytesIO(PNG), len(PNG), expected, lambda: False) == ""
    assert downloadverify.check_hash(io.BytesIO(PNG), len(PNG), "0" * 64, lambda: False) == "hash_mismatch"
    assert downloadverify.check_hash(io.BytesIO(PNG), len(PNG) + 1, expected, lambda: False) == "hash_read"
    assert downloadverify.check_hash(io.BytesIO(PNG), len(PNG), expected, lambda: True) == "hash_limit"
