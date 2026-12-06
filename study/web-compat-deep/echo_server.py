"""Diagnostic HTTPS server of the deep web-compatibility study (2026-12).

Study material, not part of I.K.E., of the tests or of AUTOMAT. It stands in
for the sites under study on this computer (the browser maps their names to
it with --host-resolver-rules), answers each HTML page with the same
Accept-CH and Permissions-Policy that accounts.google.com sent on
2026-12-06, and records every request's headers in the order they arrived,
so that what a browser tells a server can be compared program by program.
No real site is contacted and nothing personal is involved.
"""

import json
import ssl
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOSTS = ("accounts.google.com", "aistudio.google.com", "www.gstatic.com", "www.example.test")

# accounts.google.com, 2026-12-06 (curl, one anonymous request)
GOOGLE_ACCEPT_CH = ("Sec-CH-UA-Arch, Sec-CH-UA-Bitness, Sec-CH-UA-Full-Version, Sec-CH-UA-Full-Version-List, "
                    "Sec-CH-UA-Model, Sec-CH-UA-WoW64, Sec-CH-UA-Form-Factors, Sec-CH-UA-Platform, "
                    "Sec-CH-UA-Platform-Version")
GOOGLE_PP = ", ".join("ch-ua-%s=*" % n for n in ("arch", "bitness", "full-version", "full-version-list",
                                                 "model", "wow64", "form-factors", "platform",
                                                 "platform-version"))
TYPES = {".html": "text/html", ".js": "text/javascript"}


def certificate(folder):
    """A self-signed certificate for HOSTS (test only: the browsers run with
    --ignore-certificate-errors against this server alone)."""
    import datetime

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOSTS[0])])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in HOSTS]), critical=False)
            .sign(key, hashes.SHA256()))
    folder.mkdir(parents=True, exist_ok=True)
    cert_file, key_file = folder / "cert.pem", folder / "key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    return cert_file, key_file


def make_handler(log):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _record(self, body=b""):
            log.append({"host": self.headers.get("Host", "").split(":")[0], "method": self.command,
                        "path": self.path, "headers": [[k, v] for k, v in self.headers.items()],
                        "body": body.decode("utf-8", "replace")[:20000]})

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            self._record(self.rfile.read(n) if n else b"")
            self._send(b"{}", "application/json")

        def do_GET(self):
            self._record()
            name = self.path.split("?", 1)[0].lstrip("/") or "probe.html"
            f = HERE / "pages" / name
            if not f.is_file():
                self._send(b"ok", "text/plain")
                return
            self._send(f.read_bytes(), TYPES.get(f.suffix, "text/plain"),
                       sw=name == "sw.js", html=f.suffix == ".html")

        def _send(self, body, ctype, sw=False, html=False):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if html:
                self.send_header("Accept-CH", GOOGLE_ACCEPT_CH)
                self.send_header("Permissions-Policy", GOOGLE_PP)
            if sw:
                self.send_header("Service-Worker-Allowed", "/")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    return Handler


def start(folder):
    """Start the server on a free port; returns (port, log, stop)."""
    log = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(log))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(*(str(f) for f in certificate(Path(folder))))
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1], log, srv.shutdown


def resolver_rules(port):
    return ", ".join("MAP %s 127.0.0.1:%d" % (h, port) for h in HOSTS)


if __name__ == "__main__":
    port, log, stop = start(Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/echo-cert"))
    print(json.dumps({"port": port, "rules": resolver_rules(port)}), flush=True)
    threading.Event().wait()
