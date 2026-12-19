"""Bounded ZIP and TAR inspection for downloaded files."""

import bz2
import io
import lzma
import os
import stat
import struct
import tarfile
import zipfile
import zlib

MEMBER_PREFIX = 8192
MAX_ENTRIES = 256
MAX_DIRECTORY = 256 * 1024
MAX_COMPRESSED_READ = 1024 * 1024
MAX_DECOMPRESSED = 4 * 1024 * 1024
MAX_EXPANDED = 2 * 1024 ** 3


class ArchiveLimit(Exception):
    """The archive needs more work than a download check can do."""


class ZipReader:
    """Limit input even when a deflate stream produces little output."""

    def __init__(self, source):
        self.source = source
        self.seekable = source.seekable
        self.left = MAX_COMPRESSED_READ

    def read(self, size=-1):
        if size < 0:
            position = self.tell()
            size = self.seek(0, os.SEEK_END) - position
            self.seek(position)
        if size > self.left:
            raise ArchiveLimit
        self.left -= size
        return self.source.read(size)

    def seek(self, offset, whence=os.SEEK_SET):
        return self.source.seek(offset, whence)

    def tell(self):
        return self.source.tell()

    def check_directory(self):
        size = self.seek(0, os.SEEK_END)
        self.seek(max(0, size - 65557))
        tail = self.read(size - self.tell())
        index = tail.rfind(b"PK\x05\x06")
        if index < 0 or len(tail) - index < 22:
            raise zipfile.BadZipFile
        disk, start, here, count, length, offset, comment = struct.unpack_from("<4H2LH", tail, index + 4)
        self.end_record = size - len(tail) + index
        if disk or start or count != here or count == 0xffff:
            raise NotImplementedError
        if count > MAX_ENTRIES or length > MAX_DIRECTORY:
            raise ArchiveLimit
        if offset + length != self.end_record or index + 22 + comment != len(tail):
            raise zipfile.BadZipFile
        # The EOCD count is untrusted. Count the central records before ZipFile
        # allocates a ZipInfo for each, and reject ZIP64 and split archives.
        self.seek(offset)
        directory = self.read(length)
        pos = records = 0
        while pos < length:
            if len(directory) - pos < 46 or directory[pos:pos + 4] != b"PK\x01\x02":
                raise zipfile.BadZipFile
            name, extra, note, volume = struct.unpack_from("<4H", directory, pos + 28)
            if volume:
                raise NotImplementedError
            if records >= MAX_ENTRIES:
                raise ArchiveLimit
            pos += 46 + name + extra + note
            records += 1
        if pos != length or records != count:
            raise zipfile.BadZipFile


def zip_members(source, examine):
    reader = ZipReader(source)
    reader.check_directory()
    with zipfile.ZipFile(reader) as archive:
        entries = archive.infolist()
        names = {member.filename for member in entries}
        if sum(member.file_size for member in entries) > MAX_EXPANDED:
            return "archive_limit", names
        reasons = set()
        for member in entries:
            reason = zip_member(archive, member, examine)
            if reason:
                reasons.add(reason)
    return archive_reason(reasons), names


def zip_member(archive, member, examine):
    if unsafe_path(member.orig_filename) or stat.S_ISLNK(member.external_attr >> 16):
        return "archive_path"
    if member.flag_bits & (1 | 64):
        return "archive_encrypted"
    if member.is_dir():
        return ""
    if (member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            or member.file_size > max(1024 ** 2, member.compress_size * 200)):
        return "archive_limit"
    with archive.open(member) as stream:
        return examine(member.filename, stream.read(MEMBER_PREFIX))


def tar_header(data):
    return data[257:262] == b"ustar" or data[:1024] == bytes(1024)


def zstd_frame(data):
    try:
        from compression import zstd
    except ImportError:
        return None, "archive_unsupported"
    # Bound both the output and the frame's declared decoder window.
    decoder = zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max: 23})
    try:
        output = decoder.decompress(data, MAX_DECOMPRESSED + 1)
    except zstd.ZstdError:
        return None, "archive_unsupported"
    return decoded_frame(decoder, output)


def decoded_frame(decoder, output):
    if len(output) > MAX_DECOMPRESSED:
        return None, "archive_limit"
    if not decoder.eof:
        return None, "archive_invalid"
    if decoder.unused_data:
        return None, "archive_unsupported"
    return output, ""


def decompress_frame(data, kind):
    if kind == "application/zstd":
        return zstd_frame(data)
    decoders = {
        "application/gzip": lambda: zlib.decompressobj(31),
        "application/x-bzip2": bz2.BZ2Decompressor,
        "application/x-xz": lambda: lzma.LZMADecompressor(memlimit=16 * 1024 ** 2),
    }
    decoder = decoders[kind]()
    return decoded_frame(decoder, decoder.decompress(data, MAX_DECOMPRESSED + 1))


def compressed_members(source, kind, examine, expect_tar):
    source.seek(0)
    data = source.read(MAX_COMPRESSED_READ + 1)
    if len(data) > MAX_COMPRESSED_READ:
        return "archive_limit", set()
    payload, reason = decompress_frame(data, kind)
    if reason:
        return reason, set()
    if tar_header(payload):
        return tar_members(io.BytesIO(payload), examine)
    if expect_tar:
        return "archive_invalid", set()
    return examine("", payload[:MEMBER_PREFIX]), set()


def tar_members(source, examine):
    size = source.seek(0, os.SEEK_END)
    source.seek(0)
    reasons = set()
    for index in range(MAX_ENTRIES + 1):
        block = source.read(512)
        if block == bytes(512) and source.read(512) == block:
            return archive_reason(reasons), set()
        if index == MAX_ENTRIES:
            return "archive_limit", set()
        entry = tarfile.TarInfo.frombuf(block, "utf-8", "surrogateescape")
        if entry.size < 0 or entry.size > size - source.tell():
            raise tarfile.InvalidHeaderError
        if entry.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE, tarfile.LNKTYPE):
            return "archive_unsupported", set()
        end = source.tell() + ((entry.size + 511) // 512) * 512
        if end > min(size, MAX_EXPANDED):
            return "archive_limit", set()
        if unsafe_path(entry.name) or entry.issym() or entry.islnk():
            reasons.add("archive_path")
        elif entry.isfile():
            reason = examine(entry.name, source.read(min(entry.size, MEMBER_PREFIX)))
            if reason:
                reasons.add(reason)
        source.seek(end)


def unsafe_path(name):
    parts = name.replace("\\", "/").split("/")
    return name.startswith(("/", "\\")) or ".." in parts or ":" in parts[0] or "\0" in name


def archive_reason(reasons):
    return next((reason for reason in ("archive_program", "archive_path", "archive_encrypted",
                                       "archive_limit", "archive_nested") if reason in reasons), "")


def inspect_archive(source, kind, examine, expect_tar=False):
    """Return one actionable finding and names useful for identifying ZIP-based documents."""
    try:
        if kind == "application/zip":
            return zip_members(source, examine)
        if kind == "application/x-tar":
            return tar_members(source, examine)
        if kind in ("application/gzip", "application/x-bzip2", "application/x-xz", "application/zstd"):
            return compressed_members(source, kind, examine, expect_tar)
        return "archive_unsupported", set()
    except ArchiveLimit:
        return "archive_limit", set()
    except NotImplementedError:
        return "archive_unsupported", set()
    except (OSError, ValueError, EOFError, lzma.LZMAError, tarfile.HeaderError,
            zipfile.BadZipFile, zlib.error):
        return "archive_invalid", set()
