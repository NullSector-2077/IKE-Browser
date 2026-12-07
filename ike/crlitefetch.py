"""Mozilla's revocation lists (CRLite, crlite.py), fetched by I.K.E. itself once a day (1.2.0, the owner's
choice of 2026-12-06).

Where Firefox takes them: the record list of Remote Settings' collection security-state/cert-revocations
(about 20 kB), then the files it names from Mozilla's attachment server: one full filter of the channel
"default" (all revocations, about 7 MB, new every few weeks) and the deltas made after it (about 250 kB,
twice a day). A file already kept is never fetched again.

Nothing is trusted on the way: the record list must carry Mozilla's content signature (ECDSA P-384), its
certificate chain must end in Mozilla's root that Firefox itself pins for content signatures (ROOT_SHA256)
and name the signer of this collection (SIGNER); every file must have the size and the SHA-256 the signed
records give, and read as a filter; a record list older than the one in use is refused. Https only, from
the three hosts named here only (ownfetch.py), no cookies, the plain User-Agent AGENT; the same files
for everyone, nothing about the user or the sites visited. A download that fails or is refused changes
nothing: the lists in use stay until they are too old (crlite.FRESH_FOR), then they answer nothing.
"""

import base64
import hashlib
import json
import re
import time
from urllib.parse import urlsplit

from . import crlite, ownfetch

# the three addresses, written out whole (the signing notice's light names every new host: tools/sign-light.py)
RECORDS = ("https://firefox.settings.services.mozilla.com/v1/buckets/security-state/collections/"
           "cert-revocations/changeset?_expected=0")
FILES = "https://firefox-settings-attachments.cdn.mozilla.net/"
CHAINS = "https://content-signature-2.cdn.mozilla.net/"
SETTINGS_HOST, FILES_HOST, CHAIN_HOST = (urlsplit(url).hostname for url in (RECORDS, FILES, CHAINS))
COLLECTION = "security-state/cert-revocations"
SIGNER = "onecrl.content-signature.mozilla.org"
# root-ca-production-amo, as Firefox pins it (security/manager/ssl/content-signature-prod.pem)
ROOT_SHA256 = "c8a80e9afaef4e219b6fb5d7a71d0f101223bac5001ac28f9b0d43dc59a106db"
CODE_SIGNING = "1.3.6.1.5.5.7.3.3"
CHANNEL = "default"
MAX_RECORDS, MAX_CHAIN, MAX_FULL, MAX_DELTA = 1 << 20, 64 << 10, 32 << 20, 4 << 20
HASH = re.compile(r"^[0-9a-f]{64}$")
LOCATION = re.compile(r"^[A-Za-z0-9._/-]+$")
# Mozilla's file server refuses Chrome's User-Agent (406), the browser's own; this one says nothing more
AGENT = "Mozilla/5.0"
UPDATE_INTERVAL = 24 * 3600
RETRY_FAILED_AFTER = 3 * 3600


# --- the signature ------------------------------------------------------------------------------------

def _canonical(value):
    """Mozilla's canonical JSON: keys sorted, no spaces, everything outside ASCII escaped."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def signed_messages(changes):
    """The texts a content signature of this record list may cover (with the collection's name, and the
    older form without it)."""
    records = sorted(changes["changes"], key=lambda rec: rec["id"])
    stamp = str(changes["timestamp"])
    bodies = ({"collection": COLLECTION, "data": records, "last_modified": stamp},
              {"data": records, "last_modified": stamp})
    return [b"Content-Signature:\x00" + _canonical(body).encode("ascii") for body in bodies]


def signer_key(pem, now=None):
    """The signer's public key from its chain (PEM: signer, intermediate, root), or ValueError: Mozilla's
    pinned root, each certificate signed by the next and in its dates, the signer named for this
    collection and allowed to sign code."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    chain = x509.load_pem_x509_certificates(pem)
    if len(chain) != 3 or chain[-1].fingerprint(hashes.SHA256()).hex() != ROOT_SHA256:
        raise ValueError("the signature's chain does not end in Mozilla's root")
    when = now or time.time()
    for cert, issuer in zip(chain, chain[1:] + chain[-1:]):
        cert.verify_directly_issued_by(issuer)          # InvalidSignature, ValueError, TypeError
        if not cert.not_valid_before_utc.timestamp() <= when <= cert.not_valid_after_utc.timestamp():
            raise ValueError("a certificate of the signature's chain is out of its dates")
    leaf = chain[0]
    try:
        names = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        uses = leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    except x509.ExtensionNotFound:
        raise ValueError("the signer names no collection") from None
    if names.get_values_for_type(x509.DNSName) != [SIGNER] or CODE_SIGNING not in [u.dotted_string for u in uses]:
        raise ValueError("the signature is not this collection's signer")
    return leaf.public_key()


def verify(changes, opener=None, now=None):
    """ValueError unless one of the record list's content signatures is Mozilla's."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    messages = signed_messages(changes)
    for sig in changes.get("metadata", {}).get("signatures", ()):
        if sig.get("mode") != "p384ecdsa" or not str(sig.get("x5u", "")).startswith(CHAINS):
            continue
        try:
            key = signer_key(ownfetch.fetch(sig["x5u"], CHAIN_HOST, MAX_CHAIN, opener, "the signer's chain", AGENT), now)
            raw = base64.urlsafe_b64decode(sig["signature"] + "=" * (-len(sig["signature"]) % 4))
            der = utils.encode_dss_signature(int.from_bytes(raw[:48], "big"), int.from_bytes(raw[48:], "big"))
        except (ValueError, TypeError, KeyError, InvalidSignature):
            continue
        for message in messages:
            try:
                key.verify(der, message, ec.ECDSA(hashes.SHA384()))
                return
            except InvalidSignature:
                pass
    raise ValueError("the revocation records carry no valid signature of Mozilla")


# --- the files ----------------------------------------------------------------------------------------

def chain_of(records):
    """The channel's full filter, then its deltas in order (each made on the one before)."""
    mine = [rec for rec in records if rec.get("channel") == CHANNEL]
    full = [rec for rec in mine if rec.get("incremental") is False]
    if len(full) != 1:
        raise ValueError("not one full filter in the records")
    after = {rec.get("parent"): rec for rec in mine if rec.get("incremental") is True}
    out = full
    while out[-1]["id"] in after and len(out) <= len(mine):
        out.append(after[out[-1]["id"]])
    return out


def _attachment(rec):
    """(where, its SHA-256, its size, the name it is kept under) of a record's file, or ValueError."""
    att = rec.get("attachment") or {}
    where, digest, size = att.get("location", ""), att.get("hash", ""), att.get("size")
    limit = MAX_DELTA if rec.get("incremental") else MAX_FULL
    if not (LOCATION.match(where) and ".." not in where and HASH.match(digest)
            and isinstance(size, int) and 0 < size <= limit):
        raise ValueError("a revocation record names its file wrongly")
    return where, digest, size, digest + ".filter"


def _file(rec, folder, opener):
    """The bytes of one record's file: kept already, or fetched and checked."""
    where, digest, size, name = _attachment(rec)
    kept = folder / name
    if kept.exists():
        data = kept.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest:
            return name, data
    data = ownfetch.fetch(FILES + where, FILES_HOST, size, opener, name, AGENT)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("%s: not the file the signed records name" % name)
    crlite.Filter(data)                                 # ValueError when it does not read as a filter
    return name, data


def _published_before(folder):
    try:
        return json.loads((folder / crlite.STATE_NAME).read_text("utf-8")).get("timestamp", 0)
    except (OSError, ValueError, AttributeError):
        return 0


def fetch(folder=None, opener=None, now=None):
    """Fetch, check and keep the lists (blocking; the background thread runs it), or ValueError."""
    folder = folder or crlite.store_dir()
    try:
        changes = json.loads(ownfetch.fetch(RECORDS, SETTINGS_HOST, MAX_RECORDS, opener, "the records", AGENT))
        stamp = int(changes["timestamp"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("the revocation records cannot be read") from None
    if stamp < _published_before(folder):
        raise ValueError("revocation records older than the ones in use")
    verify(changes, opener, now)
    files = [_file(rec, folder, opener) for rec in chain_of(changes["changes"])]
    _keep(folder, files, stamp)


def _keep(folder, files, stamp):
    """Store the files and the state that names them; the files no longer named go."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files:
        if not (folder / name).exists():
            tmp = folder / (name + ".tmp")
            tmp.write_bytes(data)
            tmp.replace(folder / name)
    names = [name for name, _data in files]
    state = {"files": names, "published": stamp // 1000, "timestamp": stamp}
    tmp = folder / (crlite.STATE_NAME + ".tmp")
    tmp.write_text(json.dumps(state), "utf-8")
    tmp.replace(folder / crlite.STATE_NAME)
    for old in folder.iterdir():
        if old.name not in names and old.name != crlite.STATE_NAME:
            old.unlink()


def needs_update(config):
    if not config["auto_update"]:
        return False
    return time.time() - (config.get("last_crlite_update") or 0) > UPDATE_INTERVAL


def make_thread(parent=None):
    """A background thread that fetches and keeps the lists; its signal done(ok, reason) comes back on
    the thread that made it."""
    from PyQt6.QtCore import QThread, pyqtSignal

    class Fetch(QThread):
        done = pyqtSignal(bool, str)

        def run(self):
            try:
                fetch()
                self.done.emit(True, "")
            except Exception as e:          # network or disk, any failure: the lists in use stay, done comes back
                self.done.emit(False, str(e)[:300])

    return Fetch(parent)
