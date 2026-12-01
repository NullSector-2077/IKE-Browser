"""HSTS cannot carry an identifier from one site to another (P-1 of
docs/review/evolution-1.1.37, section 10.4).

A tracker on a.test loads https://bN.t.test/set for each 1-bit of an
identifier; those answers carry Strict-Transport-Security, so the browser
remembers to use https for those names. On b.test the tracker loads
http://bN.t.test/probe for every bit: a probe the browser upgrades to https
reads 1. Measured before the fix: the whole identifier was read back, at
every level. Chromium's HstsTopLevelNavigationsOnly (on in I.K.E. since this
change; Chromium 158 and Brave read nothing either) applies remembered HSTS
only to the pages the user opens, so a top-level page is still upgraded.

One local port answers both http and https (the first byte of a connection
tells which); the engine's resolver rules send every *.test name there. The
certificate is the test's own and is accepted by the switch the other TLS
tests use; HSTS headers count only on connections without certificate errors,
so the test checks first that the engine took the header at all."""

import datetime
import socket
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

NO_PROXY_ENV = {"http_proxy": "", "https_proxy": "", "HTTP_PROXY": "", "HTTPS_PROXY": "", "all_proxy": "",
                "ALL_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}
BITS = "10110010"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


def _certificate(folder):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    hosts = ["a.test", "b.test", "t.test", "*.t.test"]
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "t.test")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in hosts]), critical=False)
            .sign(key, hashes.SHA256()))
    cert_file, key_file = folder / "cert.pem", folder / "key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    import base64
    import hashlib
    spki = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return cert_file, key_file, base64.b64encode(hashlib.sha256(spki).digest()).decode()


@pytest.fixture
def tracker(tmp_path_factory):
    seen = []
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    cert_file, key_file, spki = _certificate(tmp_path_factory.mktemp("cert"))
    ctx.load_cert_chain(str(cert_file), str(key_file))

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            secure = isinstance(self.connection, ssl.SSLSocket)
            host = (self.headers.get("Host") or "").split(":")[0]
            path = self.path.split("?")[0]
            seen.append({"secure": secure, "host": host, "path": path})
            port = self.server.server_address[1]
            extra = []
            if path == "/write":
                body = ("<!doctype html><title>write</title>" + "".join(
                    "<img src='https://b%d.t.test:%d/set'>" % (i, port) for i, b in enumerate(BITS) if b == "1")
                    + "<script>onload = function () { document.title = 'written'; }</script>").encode()
                kind = "text/html"
            elif path == "/read":
                body = ("<!doctype html><title>read</title>" + "".join(
                    "<img src='http://b%d.t.test:%d/probe'>" % (i, port) for i in range(len(BITS)))
                    + "<script>onload = function () { document.title = 'read'; }</script>").encode()
                kind = "text/html"
            elif path == "/top":
                body, kind = b"<!doctype html><title>top</title>top", "text/html"
            else:
                body, kind = PNG, "image/png"
                if path == "/set" and secure:
                    extra.append(("Strict-Transport-Security", "max-age=3600"))
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    class Both(ThreadingHTTPServer):
        """http and https on one port: a TLS connection starts with 0x16."""
        def get_request(self):
            conn, addr = self.socket.accept()
            try:
                conn.settimeout(10)
                first = conn.recv(1, socket.MSG_PEEK)
                conn.settimeout(None)
                if first == b"\x16":
                    conn = ctx.wrap_socket(conn, server_side=True)
            except (OSError, ssl.SSLError):
                pass
            return conn, addr

    srv = Both(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1], seen, spki
    srv.shutdown()


STEPS = r'''
def steps(ike, qapp, out):
    yield 300
    win = ike.windows[0]
    for name, url in (("written", "https://a.test:%(p)d/write"), ("read", "http://b.test:%(p)d/read")):
        v = win.add_tab(url)
        for _ in range(150):
            if v.title() == name:
                break
            yield 50
        out[name] = v.title()
        yield 800
    v = win.add_tab("http://b0.t.test:%(p)d/top")     # a page the user opens: still upgraded
    for _ in range(150):
        if v.title() == "top":
            break
        yield 50
    yield 500
    out["top_url"] = v.url().toString()
'''


@pytest.mark.parametrize("level", ["off", "balanced", "maximum"])
def test_hsts_carries_no_identifier_between_sites(run_ike, tracker, level):
    port, seen, spki = tracker
    env = dict(NO_PROXY_ENV, QTWEBENGINE_CHROMIUM_FLAGS='--no-sandbox "--host-resolver-rules=MAP *.test 127.0.0.1" '
               '--ignore-certificate-errors-spki-list=' + spki)
    out = run_ike(STEPS % {"p": port}, settings={"shield_level": level, "https_only": False}, env=env)
    assert out.get("written") == "written" and out.get("read") == "read", out
    sets = sorted(r["host"] for r in seen if r["path"] == "/set")
    assert sets == ["b0.t.test", "b2.t.test", "b3.t.test", "b6.t.test"], seen      # the identifier was written
    probes = {r["host"].split(".")[0]: r["secure"] for r in seen if r["path"] == "/probe"}
    read = "".join("1" if probes.get("b%d" % i) else "0" for i in range(len(BITS)))
    assert len(probes) == len(BITS), seen
    # the engine did take the header: a page the user opens is upgraded by it
    assert out["top_url"].startswith("https://b0.t.test"), (out, seen)
    assert read == "0" * len(BITS), "the identifier %s was read back on another site as %s" % (BITS, read)


def test_the_engine_is_asked_for_it(monkeypatch, tmp_path):
    from ike import app
    assert "HstsTopLevelNavigationsOnly" in app.PRIVACY_FEATURES
