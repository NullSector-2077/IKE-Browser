"""Revoked certificates (1.2.0, the owner's choice of 2026-12-06): Mozilla's CRLite lists, read by
ike/crlite.py, fetched and checked by ike/crlitefetch.py, asked by ike/revocation.py for the sites
opened, the warning on the window's safety bar (ike/securebar.py, "revoked").

What is checked here, with no network: the filter's reading against a line-by-line copy of Mozilla's own
evaluation (clubcard's Equation::eval), the answers and Firefox's rule for combining them, the serial
number as the certificate writes it, the content signature (Mozilla's pinned root only, the collection's
signer only, the records exactly as signed), the files by the signed size and hash, an older record list
refused, the files no longer named removed, and the warning only for a revoked site the user did not go
past. The real lists were read on 2026-12-06 too (Let's Encrypt's revoked test site: revoked; its valid
one and www.mozilla.org: good); that needs the network and is not repeated here.
"""
import base64
import datetime
import hashlib
import json
import os
import random
import struct

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from ike import crlite, crlitefetch  # noqa: E402

ISSUER = hashlib.sha256(b"an authority's key").digest()
LOG = bytes(range(32))
NOW_MS = 1_796_000_000_000


# --- building filters (the encoding version 3) --------------------------------------------------------

def _u64(n):
    return struct.pack("<Q", n)


def _numbers(values):
    return _u64(len(values)) + b"".join(_u64(v) for v in values)


def encode(coverage, index, approx, exact):
    """index: {issuer: (approx_m, exact_m, rank, approx_off, exact_off, inverted, [exceptions])}."""
    out = [crlite.VERSION, _u64(len(coverage))]
    for log, (low, high) in coverage.items():
        out += [log, _u64(low), _u64(high)]
    out.append(_u64(len(index)))
    for issuer, (am, em, rank, aoff, eoff, inverted, exceptions) in index.items():
        out += [_u64(len(issuer)), issuer, _u64(am), _u64(em), _u64(rank), _u64(aoff), _u64(eoff),
                bytes([inverted]), _u64(len(exceptions))]
        out += [_u64(len(e)) + e for e in exceptions]
    out.append(_u64(len(approx)))
    out += [_numbers(column) for column in approx]
    out.append(_numbers(exact))
    return b"".join(out)


def card(entry=(1, 1, 0, 0, 0, False, []), exact=(0, 0, 0, 0, 0), approx=()):
    """A filter whose zero matrix holds every certificate of ISSUER (each query is 0 on it)."""
    return crlite.Filter(encode({LOG: (NOW_MS - 1000, NOW_MS + 1000)}, {ISSUER: entry}, list(approx), list(exact)))


STAMPS = [(LOG, NOW_MS)]


def rust_eval(s, a, z):
    """clubcard's Equation::<4>::eval, line by line: the parity of a and the 256 bits of z from bit s."""
    limb, shift = s // 64, s % 64
    r = 0
    for i in range(limb, min(len(z), limb + 4)):
        tmp = z[i] >> shift
        if i + 1 < len(z) and shift != 0:
            tmp |= (z[i + 1] << (64 - shift)) & (2 ** 64 - 1)
        r ^= tmp & a[i - limb]
    return bin(r).count("1") & 1


def test_the_evaluation_is_mozillas():
    rnd = random.Random(7)
    for _ in range(3000):
        digest = rnd.randbytes(32)
        m, offset = rnd.choice((0, 1, 63, 64, 65, 500)), rnd.randrange(0, 200)
        column = [rnd.getrandbits(64) for _ in range(rnd.randrange(0, 16))]
        words = crlite._words(digest)
        s = words[3] % max(1, m) + offset
        assert crlite._odd(words, m, offset, column) == (rust_eval(s, words, column) == 1)


def test_answers_and_the_filters_rules():
    serial = b"\x01\x02"
    assert card().state(ISSUER, serial, STAMPS) == crlite.REVOKED
    assert card(entry=(1, 1, 0, 0, 0, True, [])).state(ISSUER, serial, STAMPS) == crlite.GOOD     # inverted
    assert card(entry=(1, 1, 0, 0, 0, False, [serial])).state(ISSUER, serial, STAMPS) == crlite.GOOD
    assert card(entry=(0, 1, 0, 0, 0, False, [])).state(ISSUER, serial, STAMPS) == crlite.GOOD      # empty
    odd = next(bytes([n]) for n in range(256)                          # a row with an odd number of ones
               if bin(sum(w << 64 * i for i, w in enumerate(crlite._words(hashlib.sha256(ISSUER + bytes([n])).digest()))))
               .count("1") % 2)
    assert card(entry=(1, 1, 0, 0, 0, False, [])).state(ISSUER, odd, STAMPS) == crlite.REVOKED
    assert card(exact=(2 ** 64 - 1,) * 5).state(ISSUER, odd, STAMPS) == crlite.GOOD        # its query is 1
    assert card().state(hashlib.sha256(b"another").digest(), serial, STAMPS) == crlite.NOT_ENROLLED
    assert card().state(ISSUER, serial, [(LOG, NOW_MS + 5000)]) == crlite.NOT_COVERED       # after the lists
    assert card().state(ISSUER, serial, [(bytes(32), NOW_MS)]) == crlite.NOT_COVERED       # another log
    assert card().state(ISSUER, serial, []) == crlite.NOT_COVERED


def test_the_lists_combine_as_firefox_and_grow_old():
    good, revoked = card(entry=(1, 1, 0, 0, 0, True, [])), card()
    now = NOW_MS / 1000
    lists = crlite.Lists([good, revoked], now)
    assert lists.state(ISSUER, b"\x01", STAMPS, now) == crlite.REVOKED          # one says so: revoked
    assert crlite.Lists([good], now).state(ISSUER, b"\x01", STAMPS, now) == crlite.GOOD
    other = hashlib.sha256(b"another").digest()
    assert crlite.Lists([good], now).state(other, b"\x01", STAMPS, now) == crlite.NOT_ENROLLED
    assert crlite.Lists([good], now).state(ISSUER, b"\x01", [], now) == crlite.NOT_COVERED
    late = now + crlite.FRESH_FOR + 1
    assert lists.state(ISSUER, b"\x01", STAMPS, late) == crlite.NO_DATA          # too old: nothing
    assert crlite.Lists().state(ISSUER, b"\x01", STAMPS, now) == crlite.NO_DATA


def test_a_broken_filter_is_refused(tmp_path):
    whole = encode({LOG: (1, 2)}, {ISSUER: (1, 1, 0, 0, 0, False, [])}, [], [0])
    for bad in (whole[:-3], whole + b"\x00", b"\x04\x00" + whole[2:], whole[:40]):
        with pytest.raises(ValueError):
            crlite.Filter(bad)
    assert crlite.load(tmp_path).filters == []                                  # nothing stored: no lists
    (tmp_path / "a.filter").write_bytes(whole[:-3])
    (tmp_path / crlite.STATE_NAME).write_text(json.dumps({"files": ["a.filter"], "published": 1}))
    assert crlite.load(tmp_path).filters == []


# --- the certificate ----------------------------------------------------------------------------------

def _key():
    from cryptography.hazmat.primitives.asymmetric import ec
    return ec.generate_private_key(ec.SECP384R1())


def make_cert(subject, key, issuer=None, issuer_key=None, serial=1, san=None, eku=None, ca=False,
              days=(-1, 30)):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.x509.oid import NameOID
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, subject)])
    now = datetime.datetime.now(datetime.timezone.utc)
    b = (x509.CertificateBuilder().subject_name(name).issuer_name(issuer or name).public_key(key.public_key())
         .serial_number(serial).not_valid_before(now + datetime.timedelta(days=days[0]))
         .not_valid_after(now + datetime.timedelta(days=days[1]))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if san:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(san)]), critical=False)
    if eku:
        b = b.add_extension(x509.ExtendedKeyUsage([x509.ObjectIdentifier(eku)]), critical=False)
    return b.sign(issuer_key or key, hashes.SHA384())


def test_the_serial_number_as_the_certificate_writes_it():
    from cryptography.hazmat.primitives import serialization
    key = _key()
    for serial, raw in ((1, b"\x01"), (0x80, b"\x00\x80"), (0x7F01, b"\x7f\x01"), (2 ** 159 - 1, None)):
        cert = make_cert("a", key, serial=serial)
        got = crlite.serial_bytes(cert.tbs_certificate_bytes)
        assert got == (raw or serial.to_bytes(20, "big")), serial
    with pytest.raises(ValueError):
        crlite.serial_bytes(b"\x31\x03\x02\x01\x01")
    der = cert.public_bytes(serialization.Encoding.DER)
    issuer_hash, serial, stamps = crlite.question(der, der)
    assert len(issuer_hash) == 32 and stamps == []                             # no log timestamps: not covered
    assert crlite.question(b"not a certificate", der) is None


# --- the content signature ----------------------------------------------------------------------------

def _pem(*certs):
    from cryptography.hazmat.primitives import serialization
    return b"".join(c.public_bytes(serialization.Encoding.PEM) for c in certs)


@pytest.fixture
def mozilla(monkeypatch):
    """A root, intermediate and signer of our own, the root pinned in Mozilla's place."""
    from cryptography.hazmat.primitives import hashes
    root_key, mid_key, leaf_key = _key(), _key(), _key()
    root = make_cert("root", root_key, ca=True, eku=crlitefetch.CODE_SIGNING)
    mid = make_cert("mid", mid_key, root.subject, root_key, ca=True, eku=crlitefetch.CODE_SIGNING)
    leaf = make_cert(crlitefetch.SIGNER, leaf_key, mid.subject, mid_key, san=crlitefetch.SIGNER,
                     eku=crlitefetch.CODE_SIGNING)
    monkeypatch.setattr(crlitefetch, "ROOT_SHA256", root.fingerprint(hashes.SHA256()).hex())
    return {"keys": (root_key, mid_key, leaf_key), "certs": (root, mid, leaf), "chain": _pem(leaf, mid, root)}


def sign(changes, key, with_collection=True):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    message = crlitefetch.signed_messages(changes)[0 if with_collection else 1]
    r, s = utils.decode_dss_signature(key.sign(message, ec.ECDSA(hashes.SHA384())))
    raw = r.to_bytes(48, "big") + s.to_bytes(48, "big")
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


X5U = crlitefetch.CHAINS + "g/chains/test.chain"


class Server:
    """Stands in for the network: url -> bytes, as doh.urlopen would answer."""

    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def __call__(self, req, timeout):
        import io

        url = req.full_url
        self.asked.append(url)
        if url not in self.pages:
            raise OSError("no such page: " + url)
        body = io.BytesIO(self.pages[url])
        body.geturl = lambda: url
        body.headers = {}
        return body


def records(files, stamp=NOW_MS):
    """A record list naming files ([(id, parent, bytes)]: the first the full filter)."""
    changes = []
    for i, (rid, parent, data) in enumerate(files):
        rec = {"id": rid, "channel": "default", "incremental": i > 0,
               "attachment": {"location": "cert-revocations/%s.filter" % rid,
                              "hash": hashlib.sha256(data).hexdigest(), "size": len(data)}}
        if parent:
            rec["parent"] = parent
        changes.append(rec)
    changes.append({"id": "zz-compat", "channel": "compat", "incremental": False, "attachment": {}})
    return {"timestamp": stamp, "metadata": {"signatures": []}, "changes": changes}


def served(mozilla, changes, files, key=None, chain=None):
    changes["metadata"]["signatures"] = [{"mode": "p384ecdsa", "x5u": X5U,
                                          "signature": sign(changes, key or mozilla["keys"][2])}]
    pages = {crlitefetch.RECORDS: json.dumps(changes).encode(), X5U: chain or mozilla["chain"]}
    for rid, _parent, data in files:
        pages[crlitefetch.FILES + "cert-revocations/%s.filter" % rid] = data
    return Server(pages)


FULL = encode({LOG: (1, 2)}, {ISSUER: (1, 1, 0, 0, 0, False, [])}, [], [0])
DELTA = encode({LOG: (3, 4)}, {}, [], [])


def test_the_lists_are_fetched_checked_and_kept(mozilla, tmp_path):
    files = [("full", None, FULL), ("d1", "full", DELTA), ("d2", "d1", DELTA + b"")]
    server = served(mozilla, records(files), files)
    (tmp_path / "old.filter").write_bytes(b"gone")
    crlitefetch.fetch(tmp_path, server)
    state = json.loads((tmp_path / crlite.STATE_NAME).read_text())
    assert len(state["files"]) == 3 and state["published"] == NOW_MS // 1000
    assert not (tmp_path / "old.filter").exists()                        # no longer named: removed
    lists = crlite.load(tmp_path)
    assert len(lists.filters) == 3 and lists.published == NOW_MS // 1000
    # the next day: only the records and the chain, never a file kept already
    later = served(mozilla, records(files, NOW_MS + 1), files)
    crlitefetch.fetch(tmp_path, later)
    assert later.asked and not [u for u in later.asked if u.startswith(crlitefetch.FILES)]


def test_the_older_signature_form_is_accepted(mozilla, tmp_path):
    files = [("full", None, FULL)]
    changes = records(files)
    server = served(mozilla, changes, files)
    changes["metadata"]["signatures"][0]["signature"] = sign(changes, mozilla["keys"][2], with_collection=False)
    server.pages[crlitefetch.RECORDS] = json.dumps(changes).encode()
    crlitefetch.fetch(tmp_path, server)


def refused(server, folder, match):
    with pytest.raises(ValueError, match=match):
        crlitefetch.fetch(folder, server)
    assert not (folder / crlite.STATE_NAME).exists()


def test_what_mozilla_did_not_sign_is_refused(mozilla, tmp_path):
    files = [("full", None, FULL)]
    root, mid, leaf = mozilla["certs"]
    root_key, mid_key, leaf_key = mozilla["keys"]
    # a record changed after it was signed
    server = served(mozilla, records(files), files)
    changes = json.loads(server.pages[crlitefetch.RECORDS])
    changes["changes"][0]["attachment"]["size"] += 1
    server.pages[crlitefetch.RECORDS] = json.dumps(changes).encode()
    refused(server, tmp_path, "no valid signature")
    # signed by another key than the chain's
    refused(served(mozilla, records(files), files, key=_key()), tmp_path, "no valid signature")
    # a chain that does not end in the pinned root
    other_root_key = _key()
    other_root = make_cert("root", other_root_key, ca=True)
    other_mid = make_cert("mid", mid_key, other_root.subject, other_root_key, ca=True)
    refused(served(mozilla, records(files), files, chain=_pem(leaf, other_mid, other_root)), tmp_path,
            "no valid signature")
    # a signer for another collection, or one out of its dates
    for wrong in (make_cert("x", leaf_key, mid.subject, mid_key, san="other.content-signature.mozilla.org",
                            eku=crlitefetch.CODE_SIGNING),
                  make_cert("x", leaf_key, mid.subject, mid_key, san=crlitefetch.SIGNER, eku=crlitefetch.CODE_SIGNING,
                            days=(-60, -1))):
        refused(served(mozilla, records(files), files, chain=_pem(wrong, mid, root)), tmp_path,
                "no valid signature")
    # a chain from another host
    server = served(mozilla, records(files), files)
    changes = json.loads(server.pages[crlitefetch.RECORDS])
    changes["metadata"]["signatures"][0]["x5u"] = "https://example.com/g/chains/test.chain"
    server.pages[crlitefetch.RECORDS] = json.dumps(changes).encode()
    refused(server, tmp_path, "no valid signature")


def test_files_and_records_that_do_not_match_are_refused(mozilla, tmp_path):
    files = [("full", None, FULL)]
    server = served(mozilla, records(files), files)
    server.pages[crlitefetch.FILES + "cert-revocations/full.filter"] = FULL[:-1] + b"\x01"     # another file
    refused(server, tmp_path, "not the file the signed records name")
    bad = encode({}, {}, [], [])[:-1]                                    # signed, but not a filter
    refused(served(mozilla, records([("full", None, bad)]), [("full", None, bad)]), tmp_path, "ends too soon")
    escape = records(files)
    escape["changes"][0]["attachment"]["location"] = "../../etc/passwd"
    refused(served(mozilla, escape, files), tmp_path, "names its file wrongly")
    two = records(files)
    two["changes"].append(dict(two["changes"][0], id="again"))
    refused(served(mozilla, two, files), tmp_path, "not one full filter")


def test_an_older_record_list_is_refused(mozilla, tmp_path):
    files = [("full", None, FULL)]
    crlitefetch.fetch(tmp_path, served(mozilla, records(files, NOW_MS), files))
    with pytest.raises(ValueError, match="older"):
        crlitefetch.fetch(tmp_path, served(mozilla, records(files, NOW_MS - 1), files))


def test_the_deltas_follow_their_parents():
    recs = [{"id": "c", "channel": "default", "incremental": True, "parent": "b"},
            {"id": "a", "channel": "default", "incremental": False},
            {"id": "b", "channel": "default", "incremental": True, "parent": "a"},
            {"id": "x", "channel": "default", "incremental": True, "parent": "nobody"},
            {"id": "y", "channel": "compat", "incremental": True, "parent": "a"}]
    assert [r["id"] for r in crlitefetch.chain_of(recs)] == ["a", "b", "c"]


def test_only_mozillas_hosts_and_the_real_pinned_root():
    from urllib.parse import urlsplit
    assert urlsplit(crlitefetch.RECORDS).hostname == crlitefetch.SETTINGS_HOST
    assert urlsplit(crlitefetch.FILES).hostname == crlitefetch.FILES_HOST
    # Firefox's security/manager/ssl/content-signature-prod.pem (root-ca-production-amo)
    assert crlitefetch.ROOT_SHA256 == "c8a80e9afaef4e219b6fb5d7a71d0f101223bac5001ac28f9b0d43dc59a106db"
    assert crlitefetch.needs_update({"auto_update": True, "last_crlite_update": 0})
    assert not crlitefetch.needs_update({"auto_update": False, "last_crlite_update": 0})


# --- the warning --------------------------------------------------------------------------------------

def test_only_sites_on_the_internet_are_asked():
    from ike import revocation
    for host in ("example.com", "www.mozilla.org", "xn--80ak6aa92e.com"):
        assert revocation._public(host), host
    for host in ("localhost", "router", "nas.local", "fritz.box", "192.168.1.1", "8.8.8.8", "[::1]", ""):
        assert not revocation._public(host), host


class FakeView:
    def __init__(self, url):
        from PyQt6.QtCore import QUrl
        self._url = QUrl(url)
        self.secure_notice = None

    def url(self):
        return self._url


class FakeWindow:
    def __init__(self):
        self.shown, self.front = [], None
        self.secure_bar = self

    def current_view(self):
        return self.front

    def show_for(self, view):
        self.shown.append(view)


@pytest.fixture
def checker(monkeypatch):
    from PyQt6.QtWidgets import QApplication

    from ike import revocation
    qapp = QApplication.instance() or QApplication(["crlite-test"])
    monkeypatch.setattr(revocation.Checker, "reload", lambda self: None)
    asked = []
    monkeypatch.setattr(revocation, "_Ask", lambda host, checker: asked.append(host) or host)
    app = type("App", (), {"qapp": qapp})()
    c = revocation.Checker(app)
    c.asked = asked
    return c


def test_a_revoked_site_is_warned_once_asked_and_once_a_day(checker):
    win, revoked_view, good_view = FakeWindow(), FakeView("https://bad.example/a"), FakeView("https://ok.example/")
    win.front = revoked_view
    for view in (revoked_view, good_view, FakeView("http://plain.example/"), FakeView("https://router/")):
        checker.page(win, view)
    checker.page(win, revoked_view)                              # the same site again: asked once
    assert checker.asked == ["bad.example", "ok.example"]
    checker.lists = type("L", (), {"state": lambda self, h, s, t: crlite.REVOKED if h == b"bad" else crlite.GOOD})()
    checker._done("bad.example", (b"bad", b"\x01", []))
    checker._done("ok.example", (b"ok", b"\x01", []))
    assert revoked_view.secure_notice["kind"] == "revoked" and good_view.secure_notice is None
    assert win.shown == [revoked_view]
    # known for a day: warned again at once, not asked again
    again = FakeView("https://bad.example/b")
    checker.page(win, again)
    assert again.secure_notice["kind"] == "revoked" and checker.asked == ["bad.example", "ok.example"]
    # the user went past it: no warning for that site any more
    checker.allowed.add("bad.example")
    past = FakeView("https://bad.example/c")
    checker.page(win, past)
    assert past.secure_notice is None


def test_answers_wait_for_the_lists_and_failures_change_nothing(checker):
    win, view = FakeWindow(), FakeView("https://late.example/")
    checker.page(win, view)
    checker._done("late.example", (b"bad", b"\x01", []))        # before the lists were read
    assert view.secure_notice is None
    checker._loaded(type("L", (), {"state": lambda self, h, s, t: crlite.REVOKED})())
    assert view.secure_notice["kind"] == "revoked"
    quiet = FakeView("https://down.example/")
    checker.page(win, quiet)
    checker._done("down.example", None)                          # no answer, no certificate: nothing
    assert quiet.secure_notice is None


def test_in_the_browser_the_bar_warns_and_going_past_loads_nothing(run_ike):
    """The window's safety bar for a revoked site, the shield's red, and "Continue anyway": the warning
    goes, the site is remembered for the session, the open page is not loaded again."""
    from test_security import JS
    out = run_ike(JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()
    yield 800
    yield from load(view, "http://127.0.0.1:9/page")      # nothing answers there: the address stays
    yield 500
    checker = ike.revocation
    checker._waiting["127.0.0.1"] = [(win, view)]    # as if its certificate had come back revoked
    checker._settle("127.0.0.1", True)
    yield 300
    from ike.securebar import danger_of
    out["bar"], out["text"] = win.secure_bar.isVisible(), win.secure_bar.text.text()
    out["danger"], out["go"] = danger_of(view), win.secure_bar.go.text()
    loads = []
    view.loadStarted.connect(lambda: loads.append(1))
    win.secure_bar.go.click()
    yield 1500
    out["bar_after"], out["danger_after"] = win.secure_bar.isVisible(), danger_of(view)
    out["allowed"], out["loads"] = sorted(checker.allowed), len(loads)
''', settings={"https_only": False}, timeout=90)
    assert out["bar"] and "127.0.0.1" in out["text"] and "revoked" in out["text"], out
    assert out["danger"] == "revoked" and out["go"] == "Continue anyway", out
    assert not out["bar_after"] and out["danger_after"] is None and out["allowed"] == ["127.0.0.1"], out
    assert out["loads"] == 0, out                                          # the open page is not loaded again
