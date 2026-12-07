"""Local download findings from bounded byte samples and optional SHA-256."""

import hashlib
import re
import time
import unicodedata
from dataclasses import dataclass

from PyQt6.QtCore import QMimeDatabase

from . import handoff, safedownload
from .downloadarchive import inspect_archive, tar_header
from .i18n import T

PREFIX = 16 * 1024
HASH_BLOCK = 1024 * 1024
HASH_LIMIT = 4 * 1024 ** 3
HASH_SECONDS = 12
GENERIC = {"", "application/octet-stream", "application/force-download", "application/download",
           "application/x-download", "application/x-octet-stream", "binary/octet-stream", "application/x-zerosize"}
ARCHIVE_NAMES = (".zip", ".tar", ".tgz", ".tar.gz", ".tar.xz", ".tar.zst", ".tar.bz2", ".7z", ".rar")
BIDI = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
PROGRAM_SUFFIXES = (".so", ".dll", ".dylib", ".lnk", ".class", ".command", ".js", ".mjs", ".lua", ".php")
DECOY_EXTENSIONS = {".bmp", ".csv", ".doc", ".docx", ".gif", ".htm", ".html", ".jpeg", ".jpg",
                    ".mp3", ".mp4", ".odp", ".ods", ".odt", ".pdf", ".png", ".ppt", ".pptx",
                    ".rtf", ".svg", ".txt", ".webp", ".xls", ".xlsx", ".zip"}


@dataclass(frozen=True)
class Finding:
    reason: str
    detail: str = ""


def name_control(char):
    return char in BIDI or unicodedata.category(char) in ("Cc", "Zl", "Zp")


def display_name(name):
    """Keep filename controls from changing the appearance of surrounding text."""
    extension = name.rfind(".")
    return "".join("\\u%04x" % ord(char) if name_control(char)
                   or index > extension >= 0 and unicodedata.category(char) == "Cf" else char
                   for index, char in enumerate(name))


def program_name(name):
    return safedownload.is_executable(name) or safedownload.clean_name(name).endswith(PROGRAM_SUFFIXES)


def name_finding(name):
    normalized = unicodedata.normalize("NFKC", name)
    name = safedownload.clean_name(name)
    canonical = safedownload.clean_name(normalized)
    pieces = canonical.split(".")
    if (any(name_control(char) for char in name)
            or any(unicodedata.category(char) == "Cf" for char in name.rsplit(".", 1)[-1])
            or (canonical != name and (canonical.count(".") != name.count(".")
                                      or program_name(canonical) != program_name(name)))):
        return Finding("name")
    if program_name(canonical) and any("." + part in DECOY_EXTENSIONS for part in pieces[1:-1]):
        return Finding("double")
    return None


def declared_type(mime):
    return mime.partition(";")[0].strip().lower()


def sampled_type(data):
    """Classify a small buffer without a filename, decoding a document, or launching an app."""
    if data.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        return "application/zip"
    if data.startswith(b"\x28\xb5\x2f\xfd"):
        return "application/zstd"
    if data[257:262] == b"ustar":
        return "application/x-tar"
    mime = handoff.content_type(data).name()
    if data.startswith((b"MZ", b"[Desktop Entry]")) and not program_bytes(data, mime):
        return "text/plain"
    return mime


def launcher(data):
    """Distinguish a desktop launcher's action from an example header in a text file."""
    entries = handoff.parse_groups(data.decode("utf-8", "replace"))
    desktop = entries.get("Desktop Entry", {})
    return desktop.get("Type") in ("Application", "Link") or bool(desktop.get("Exec"))


def program_bytes(data, mime):
    """Recognize executable families and launchable desktop files."""
    text = data.removeprefix(b"\xef\xbb\xbf")
    if text.startswith((b"#!", b"\x7fELF", b"!<arch>\ndebian-binary", b"\xed\xab\xee\xdb",
                        b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe")):
        return True
    if text.startswith(b"[Desktop Entry]"):
        return launcher(text)
    if text.startswith((b"[Flatpak Ref]", b"[Flatpak Repo]")):
        return True
    # Qt may identify plain text starting with "MZ" as DOS. A PE signature or
    # a DOS header with binary fields gives a stronger indication.
    if text.startswith(b"MZ"):
        offset = int.from_bytes(text[60:64], "little")
        return (offset >= 64 and text[offset:offset + 4] == b"PE\0\0"
                or len(text) >= 28 and b"\0" in text[2:28] and safedownload.is_executable("", mime))
    return safedownload.is_executable("", mime) or mime in {"application/x-mach-binary", "application/x-java",
                                                           "application/x-sharedlib", "application/x-ms-shortcut"}


def check_member(name, data):
    if program_name(name):
        return "archive_program"
    if name_finding(name):
        return "archive_path"
    mime = sampled_type(data)
    if program_bytes(data, mime):
        return "archive_program"
    if mime in handoff.ARCHIVES or safedownload.clean_name(name).endswith(ARCHIVE_NAMES):
        return "archive_nested"
    if name.lower().endswith(("vbaproject.bin", ".xlam", ".xll")):
        return "archive_program"
    return ""


def document_type(names, expected):
    """Recognize ZIP-based application formats from their customary entries."""
    if "[Content_Types].xml" in names:
        roots = {"word/": "wordprocessingml", "xl/": "spreadsheetml", "ppt/": "presentationml"}
        for root, family in roots.items():
            if any(name.startswith(root) for name in names):
                subtype = "presentation" if root == "ppt/" else "sheet" if root == "xl/" else "document"
                return "application/vnd.openxmlformats-officedocument.%s.%s" % (family, subtype)
    if "META-INF/container.xml" in names:
        return "application/epub+zip"
    if {"META-INF/manifest.xml", "content.xml"} <= names and expected.startswith("application/vnd.oasis.opendocument."):
        return expected
    return "application/zip"


def compatible(db, actual, claimed):
    if claimed in GENERIC or claimed == actual:
        return True
    if claimed == "text/plain":
        return actual.startswith("text/")
    detected = db.mimeTypeForName(actual)
    return detected.inherits(claimed) or claimed in detected.aliases()


def executable_mismatch(data, name):
    """Compare only executable families that have unambiguous platform-specific suffixes."""
    name = safedownload.clean_name(name)
    if data.startswith(b"\x7fELF") and name.endswith((".exe", ".dll", ".msi", ".dylib")):
        return "ELF"
    if data.startswith(b"MZ") and name.endswith((".appimage", ".so", ".dylib")):
        return "DOS/PE"
    return ""


def format_finding(data, mime, filename_type, reported, name):
    if program_bytes(data, mime):
        declared_program = declared_type(reported) in GENERIC | {"text/plain"} or safedownload.is_executable("", reported)
        if not program_name(name) or not declared_program:
            return Finding("disguise")
        if mismatch := executable_mismatch(data, name):
            return Finding("format", mismatch)
        return None
    if mime in GENERIC:
        return None
    if mime == "text/plain":
        claimed = (filename_type, reported)
        if any(value == "application/pdf" or value.startswith("image/") and value != "image/svg+xml"
               for value in claimed):
            return Finding("format", mime)
        return None
    db = QMimeDatabase()
    for claimed in (filename_type, reported):
        if compatible(db, mime, claimed) or (mime == "application/x-ole-storage" and claimed in {
                "application/msword", "application/vnd.ms-powerpoint", "application/vnd.ms-excel",
                "application/x-msi", "application/x-ole-storage-msi",
        }):
            continue
        if mime in handoff.ARCHIVES and (claimed in handoff.ARCHIVES or safedownload.is_executable("", claimed)):
            continue                       # Qt identifies the outer compressor
        if claimed in handoff.ARCHIVES and mime.startswith("application/vnd.openxmlformats-"):
            continue
        return Finding("format", mime)
    return None


def check_type(source, name, reported):
    """Find concrete inconsistencies or identify an archive that could not be inspected."""
    expected = handoff.file_type(name).name()
    source.seek(0)
    data = source.read(PREFIX)
    mime = sampled_type(data)
    if name.lower().endswith(".tar") and tar_header(data):
        mime = "application/x-tar"
    archive = mime in handoff.ARCHIVES
    expect_tar = safedownload.clean_name(name).endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar.zst"))
    known_archive = safedownload.clean_name(name).endswith(
        (".jar", ".kwinscript", ".plasmoid", ".pkg.tar", ".pkg.tar.gz", ".pkg.tar.xz", ".pkg.tar.zst"))

    def examine(member_name, prefix):
        reason = check_member(member_name, prefix)
        if known_archive and reason == "archive_program":
            return ""
        return reason

    reason, members = inspect_archive(source, mime, examine, expect_tar) if archive else ("", set())
    actual = document_type(members, expected) if mime == "application/zip" and members else mime
    if reason in ("archive_program", "archive_path"):
        return Finding(reason)
    finding = format_finding(data, actual, expected, declared_type(reported), name)
    if finding:
        return finding
    if reason:
        return Finding(reason)
    if not archive and mime in GENERIC | {"text/plain"} and safedownload.clean_name(name).endswith(ARCHIVE_NAMES):
        return Finding("archive_invalid")
    return None


def check_content(source, names, reported):
    name = next((finding for value in names if (finding := name_finding(value))), None)
    content = check_type(source, names[-1], reported)
    return tuple(finding for finding in (name, content) if finding)


def expected_hash(text):
    text = text.strip().lower()
    return text if re.fullmatch(r"[a-f0-9]{64}", text) else ""


def check_hash(source, size, expected, cancelled):
    """Return a reason code, or an empty string after comparing all bytes."""
    if size > HASH_LIMIT:
        return "hash_limit"
    deadline = time.monotonic() + HASH_SECONDS
    digest = hashlib.sha256()
    source.seek(0)
    remaining = size
    while remaining:
        if cancelled() or time.monotonic() > deadline:
            return "hash_limit"
        block = source.read(min(remaining, HASH_BLOCK))
        if not block:
            return "hash_read"
        remaining -= len(block)
        digest.update(block)
    if source.read(1):
        return "hash_read"
    return "" if digest.hexdigest() == expected else "hash_mismatch"


def finding_text(finding):
    messages = {
        "name": T("The file name contains characters that can hide or change its extension."),
        "double": T("The file name puts a document or media extension before a program extension."),
        "disguise": T("The file contains a program or script despite its name or reported type."),
        "format": T("The detected type is %s and differs from the name or reported type."),
        "archive_program": T("The archive contains a program, script or macro."),
        "archive_path": T("The archive contains a link or a path that needs care when unpacking."),
        "archive_encrypted": T("I.K.E. could not inspect encrypted entries in the archive."),
        "archive_nested": T("I.K.E. could not inspect an archive inside this archive."),
        "archive_limit": T("The archive exceeded the limits for local inspection."),
        "archive_invalid": T("I.K.E. could not read the archive structure."),
        "archive_unsupported": T("I.K.E. could not inspect this archive format or variant."),
        "hash_limit": T("I.K.E. could not finish verifying SHA-256 within the local limits."),
        "hash_read": T("I.K.E. could not read the entire file to verify SHA-256."),
        "hash_mismatch": T("The file does not match the expected SHA-256."),
    }
    text = messages[finding.reason]
    return text % finding.detail if finding.detail else text
