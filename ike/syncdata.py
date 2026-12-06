"""The encrypted sync file and its rules, without Qt (1.2.0, the owner's choice of 2026-12-06: bookmarks,
passwords, settings and history kept the same on the user's computers through an encrypted file in a
folder the user chooses, by itself; sync.py runs it).

The folder holds the group's file (GROUP_FILE: the salt and the scrypt profile of the sync password, and
a sealed word that proves a password right) and one file per computer (ike-sync-<device>.bin). Each
computer writes only its own file, so two computers never write the same file at once (Syncthing,
Nextcloud or a USB stick need no locking), and reads the others'. Every file holds everything known, so a
computer that goes away takes nothing with it.

A file is JSON, compressed, sealed with AES-256-GCM under the key of the sync password (scrypt, the
vault's profile: passwords.derive). The passwords inside are sealed a second time under a key of the
vault's master password, so the sync key kept on this computer (sync.py) never opens them: the
computers' vaults need the same master password, and passwords are merged only while the vault is open.

Each collection is {key: [stamp, value]}: the last change wins (stamp: seconds), and a deletion is a
value of None kept for KEEP_GONE, so that it reaches the other computers too.
"""

import base64
import json
import os
import zlib

GROUP_FILE = "ike-sync.json"
DEVICE_FILE = "ike-sync-%s.bin"
COLLECTIONS = ("bookmarks", "history", "settings")       # the passwords travel sealed apart
KEEP_GONE = 180 * 24 * 3600
MAX_FILE = 64 * 1024 * 1024
CHECK = b"I.K.E. sync"
_AAD = b"ike-sync-1"
_PASSWORDS_AAD = b"ike-sync-passwords-1"


def _b64(raw):
    return base64.b64encode(raw).decode()


# --- sealing ------------------------------------------------------------------------------------------

def seal(key, obj, aad=_AAD):
    """obj as JSON, compressed and sealed: nonce + ciphertext."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    plain = zlib.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), 6)
    return nonce + AESGCM(key).encrypt(nonce, plain, aad)


def unseal(key, raw, aad=_AAD):
    """The object sealed in raw, or ValueError (another key, a damaged or doctored file)."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        plain = AESGCM(key).decrypt(raw[:12], raw[12:], aad)
    except (InvalidTag, ValueError) as e:
        raise ValueError("not sealed with this password") from e
    out = zlib.decompressobj()
    data = out.decompress(plain, MAX_FILE)
    if out.unconsumed_tail:
        raise ValueError("too large")
    return json.loads(data.decode("utf-8"))


# --- the group: the sync password ---------------------------------------------------------------------

def new_group(password):
    """(the group's file, the sync key) for a folder with none yet."""
    from .passwords import SCRYPT_N, SCRYPT_P, SCRYPT_R, derive
    salt = os.urandom(16)
    key = derive(password, salt)
    group = {"v": 1, "kdf": "scrypt", "n": SCRYPT_N, "r": SCRYPT_R, "p": SCRYPT_P, "salt": _b64(salt),
             "passwords_salt": _b64(os.urandom(16)), "check": _b64(seal(key, CHECK.decode()))}
    return group, key


def open_group(group, password):
    """The sync key, or None when the password is not the group's (or the file is not a group's)."""
    from .passwords import _params, derive
    params = _params(group) if isinstance(group, dict) else None
    if params is None:
        return None
    try:
        key = derive(password, base64.b64decode(group["salt"]), params)
        ok = unseal(key, base64.b64decode(group["check"])) == CHECK.decode()
    except (KeyError, TypeError, ValueError):
        return None
    return key if ok else None


def passwords_key(group, master):
    """The key that seals the passwords in the sync files: of the vault's master password."""
    from .passwords import derive
    return derive(master, base64.b64decode(group["passwords_salt"]), None)


# --- the rules ----------------------------------------------------------------------------------------

def _plain(value):
    return json.loads(json.dumps(value))           # tuples as lists, as they come back from a file


def update(state, values, stamp):
    """state with this computer's changes since it was written: values is {key: value} as the data is
    now; a key whose value changed is stamped, a key no longer there becomes a deletion."""
    out = dict(state)
    for key, value in values.items():
        value = _plain(value)
        old = out.get(key)
        if old is None or old[1] != value:
            out[key] = [stamp, value]
    for key, (_when, value) in state.items():
        if value is not None and key not in values:
            out[key] = [stamp, None]
    return out


def _newer(a, b):
    if a[0] != b[0]:
        return a if a[0] > b[0] else b
    return max(a, b, key=lambda r: json.dumps(r[1], sort_keys=True))     # the same on every computer


def combine(states, now):
    """One state from several: for each key the last change, deletions older than KEEP_GONE dropped."""
    out = {}
    for state in states:
        for key, record in state.items():
            if _record(key, record):
                out[key] = _newer(out[key], record) if key in out else list(record)
    return {k: r for k, r in out.items() if r[1] is not None or now - r[0] < KEEP_GONE}


def _record(key, record):
    return (isinstance(key, str) and isinstance(record, list) and len(record) == 2
            and isinstance(record[0], (int, float)) and not isinstance(record[0], bool))


def to_apply(state, values):
    """({key: value} to write, [keys] to delete) for the data to match state."""
    put = {k: r[1] for k, r in state.items() if r[1] is not None and _plain(values.get(k)) != r[1]}
    gone = [k for k, r in state.items() if r[1] is None and k in values]
    return put, gone


# --- the files ----------------------------------------------------------------------------------------

def read_group(folder):
    try:
        group = json.loads((folder / GROUP_FILE).read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return group if isinstance(group, dict) else None


def read_others(folder, key, device):
    """[(device, content)] of the other computers' files, and how many could not be read."""
    out, unreadable = [], 0
    for path in sorted(folder.glob(DEVICE_FILE % "*")):
        if path.name == DEVICE_FILE % device:
            continue
        try:
            if path.stat().st_size > MAX_FILE:
                raise ValueError("too large")
            content = unseal(key, path.read_bytes())
            if not isinstance(content, dict):
                raise ValueError("not a sync file")
        except (OSError, ValueError):
            unreadable += 1
            continue
        out.append((path.name, content))
    return out, unreadable


def write_mine(folder, key, device, content):
    """This computer's file, sealed, readable only by its owner, in place of the one before."""
    path = folder / (DEVICE_FILE % device)
    tmp = path.with_name(path.name + ".tmp")
    raw = seal(key, content)
    try:
        os.unlink(tmp)
    except OSError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
    os.replace(tmp, path)


def merge_passwords(mine, others, key):
    """The passwords' state from this computer's and the others' sealed parts; and how many others had
    another master password."""
    states, other_master = [mine], 0
    for sealed in others:
        if not sealed:
            continue
        try:
            states.append(unseal(key, base64.b64decode(sealed), _PASSWORDS_AAD))
        except ValueError:
            other_master += 1
    return states, other_master


def seal_passwords(key, state):
    return _b64(seal(key, state, _PASSWORDS_AAD))


def open_passwords(key, sealed):
    return unseal(key, base64.b64decode(sealed), _PASSWORDS_AAD) if sealed else {}
