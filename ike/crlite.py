"""Revoked certificates: Mozilla's CRLite lists, read by I.K.E. itself (1.2.0, the owner's choice of
2026-12-06: Mozilla's lists; a warning the user may go past; the browser never slowed down).

Qt WebEngine checks no revocation at all (no CRLSet, no OCSP on Linux): a site whose certificate its
authority revoked (a stolen key, a certificate issued by mistake) opened as any other. Firefox's
answer is CRLite: every certificate public in Certificate Transparency, its revocations gathered by
Mozilla twice a day into compact filters ("clubcards") that a browser downloads whole and asks
locally. Nobody learns which sites are asked about.

Here: the filters crlitefetch.py stored, read once in the background (load), and the question asked
for one certificate (state). The answer is one of REVOKED, GOOD, NOT_ENROLLED (the authority is not in
the lists), NOT_COVERED (the certificate is not in Certificate Transparency's logs the lists cover, or
newer than them) or NO_DATA (no lists, or lists older than FRESH_FOR: Firefox's own limit); only
REVOKED warns. The reading follows Mozilla's own (clubcard and clubcard-crlite, Rust, MPL-2.0),
written again from its description; the format is the encoding version 3 that Firefox reads now.

No Qt and no network here.
"""

import hashlib
import json
import struct
import time
from array import array
from datetime import timezone

REVOKED, GOOD, NOT_ENROLLED, NOT_COVERED, NO_DATA = "revoked", "good", "not enrolled", "not covered", "no data"
FRESH_FOR = 10 * 24 * 3600                  # lists older than this answer nothing (Firefox: 10 days)
VERSION = b"\x03\x00"                       # the encoding version 3 (version, then a reserved zero byte)
STATE_NAME = "state.json"


def store_dir():
    from .config import DATA_DIR
    return DATA_DIR / "crlite"


# --- one filter -------------------------------------------------------------------------------------

class _Reader:
    """The encoding version 3: bincode 1.x, little-endian, lengths as 64-bit numbers."""

    def __init__(self, data):
        self.data, self.at = memoryview(data), 0

    def take(self, n):
        if self.at + n > len(self.data):
            raise ValueError("the filter ends too soon")
        part = self.data[self.at:self.at + n]
        self.at += n
        return part

    def number(self):
        return struct.unpack("<Q", self.take(8))[0]

    def flag(self):
        return self.take(1)[0] != 0

    def numbers(self):
        """A list of 64-bit numbers, kept as an array (a list of Python numbers would take five times
        the memory)."""
        count = self.number()
        if count > len(self.data) // 8:
            raise ValueError("the filter names more numbers than it holds")
        out = array("Q")
        out.frombytes(self.take(8 * count))
        if out.itemsize != 8:
            raise ValueError("no 64-bit array here")
        if struct.pack("=H", 1) != struct.pack("<H", 1):
            out.byteswap()
        return out


class Filter:
    """One clubcard: which Certificate Transparency logs it covers and when, and for each authority (by
    the SHA-256 of its key) the part of the two matrices that answers for its certificates."""

    def __init__(self, data):
        if bytes(data[:2]) != VERSION:
            raise ValueError("not a filter of the encoding version 3 (%r)" % bytes(data[:2]))
        r = _Reader(data[2:])
        self.coverage = {}
        for _ in range(r.number()):
            log = bytes(r.take(32))
            self.coverage[log] = (r.number(), r.number())
        self.index = {}
        for _ in range(r.number()):
            issuer = bytes(r.take(r.number()))
            entry = (r.number(), r.number(), r.number(), r.number(), r.number(), r.flag())
            exceptions = frozenset(bytes(r.take(r.number())) for _ in range(r.number()))
            self.index[issuer] = entry + (exceptions,)
        self.approx = [r.numbers() for _ in range(r.number())]
        self.exact = r.numbers()
        if r.at != len(r.data):
            raise ValueError("bytes left after the filter")

    def covers(self, timestamps):
        """Is one of the certificate's (log, milliseconds) in this filter's logs and times?"""
        for log, ms in timestamps:
            span = self.coverage.get(log)
            if span is not None and span[0] <= ms <= span[1]:
                return True
        return False

    def state(self, issuer_hash, serial, timestamps):
        if not self.covers(timestamps):
            return NOT_COVERED
        entry = self.index.get(issuer_hash)
        if entry is None:
            return NOT_ENROLLED
        return REVOKED if self._member(entry, issuer_hash, serial) != entry[5] else GOOD

    def _member(self, entry, issuer_hash, serial):
        approx_m, exact_m, rank, approx_off, exact_off, _inverted, exceptions = entry
        if approx_m == 0:                       # an empty filter holds nothing
            return False
        words = _words(hashlib.sha256(issuer_hash + serial).digest())
        if any(_odd(words, approx_m, approx_off, self.approx[i]) for i in range(rank)):
            return False
        if _odd(words, exact_m, exact_off, self.exact):
            return False
        return serial not in exceptions


def _words(digest):
    """The 256-bit row of the hash: four little-endian 64-bit words, the lowest bit set (an aligned
    equation)."""
    words = list(struct.unpack("<4Q", digest))
    words[0] |= 1
    return words


def _odd(words, m, offset, column):
    """The parity of the row times the column's 256 bits that start at its place (s): s is the last word
    modulo m, plus the authority's offset."""
    start = words[3] % max(1, m) + offset
    first, shift = divmod(start, 64)
    window = 0
    for i, value in enumerate(column[first:first + 5]):
        window |= value << (64 * i)
    row = words[0] | words[1] << 64 | words[2] << 128 | words[3] << 192
    return bin((window >> shift) & row).count("1") & 1 == 1


# --- the lists in use ---------------------------------------------------------------------------------

class Lists:
    """The full filter and its deltas, as crlitefetch.py stored them (state.json names them in order and
    says when Mozilla published them, by its signed records)."""

    def __init__(self, filters=(), published=0):
        self.filters, self.published = list(filters), published

    def state(self, issuer_hash, serial, timestamps, now=None):
        """Firefox's rule: revoked if one filter says so, good if one knows the certificate, else whether
        one at least covered it."""
        if not self.filters or (now or time.time()) - self.published > FRESH_FOR:
            return NO_DATA
        found = [f.state(issuer_hash, serial, timestamps) for f in self.filters]
        for answer in (REVOKED, GOOD, NOT_ENROLLED):
            if answer in found:
                return answer
        return NOT_COVERED


def load(folder=None):
    """The stored lists (blocking: about a tenth of a second for the full filter), or empty Lists."""
    folder = folder or store_dir()
    try:
        state = json.loads((folder / STATE_NAME).read_text("utf-8"))
        names, published = state["files"], int(state["published"])
        return Lists([Filter((folder / name).read_bytes()) for name in names], published)
    except (OSError, ValueError, KeyError, TypeError):
        return Lists()


# --- what is asked of a certificate ------------------------------------------------------------------

def question(leaf_der, issuer_der):
    """(issuer's key hash, serial number's bytes, [(log id, milliseconds)]) of a certificate and the one
    that issued it (DER), or None when they cannot be read. The timestamps are those the certificate
    carries itself (those a server sends apart are not seen: the certificate is then not covered)."""
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    try:
        leaf = x509.load_der_x509_certificate(leaf_der)
        issuer = x509.load_der_x509_certificate(issuer_der)
        key = issuer.public_key().public_bytes(serialization.Encoding.DER,
                                               serialization.PublicFormat.SubjectPublicKeyInfo)
        serial = serial_bytes(leaf.tbs_certificate_bytes)
    except ValueError:
        return None
    try:
        scts = leaf.extensions.get_extension_for_class(x509.PrecertificateSignedCertificateTimestamps).value
    except x509.ExtensionNotFound:
        scts = ()
    return hashlib.sha256(key).digest(), serial, [(sct.log_id, _ms(sct.timestamp)) for sct in scts]


def _ms(when):
    """A log's timestamp (cryptography gives it in UTC, without its zone) in milliseconds."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return round(when.timestamp() * 1000)


def serial_bytes(tbs):
    """The serial number exactly as the certificate writes it (the content of its DER INTEGER, a leading
    zero included): what the lists were made from."""
    def element(data, at):
        tag, length = data[at], data[at + 1]
        at += 2
        if length & 0x80:
            size = length & 0x7F
            if not 0 < size <= 4:
                raise ValueError("a length the certificate cannot have")
            length = int.from_bytes(data[at:at + size], "big")
            at += size
        if at + length > len(data):
            raise ValueError("the certificate ends too soon")
        return tag, at, at + length
    tag, at, _end = element(tbs, 0)                 # TBSCertificate ::= SEQUENCE
    if tag != 0x30:
        raise ValueError("not a certificate")
    tag, start, end = element(tbs, at)
    if tag == 0xA0:                                 # [0] version, before the serial
        tag, start, end = element(tbs, end)
    if tag != 0x02:
        raise ValueError("no serial number")
    return bytes(tbs[start:end])
