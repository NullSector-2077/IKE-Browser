# Deep web-compatibility study (2026-12): tools

Diagnostic material of [docs/review/web-compat-deep-2026-12.md](../../docs/review/web-compat-deep-2026-12.md).
Nothing here is part of I.K.E., of `tests/`, of GitHub Actions or of AUTOMAT;
nothing of I.K.E. is changed by it. Run from this folder.

| File | What it is |
|---|---|
| `bare_qt.py` | A minimal Qt WebEngine browser with nothing of I.K.E. (no interceptor, scripts, lists, protections, switches): the reference. `--manual URL` opens a plain window for the owner's manual sign-in tests |
| `ike_run.py` | Starts this checkout of I.K.E. at one level with an empty, quiet profile (as `tests/conftest.py` does) and records what the study's pages report |
| `echo_server.py` | Local HTTPS server standing in for accounts.google.com and an ordinary site; answers with Google's own `Accept-CH` (measured 2026-12-06) and records every request's headers in order |
| `run_identity.py` | The identity-consistency comparison: bare Qt, bare Qt with `setAllClientHintsEnabled(False)`, I.K.E. at every level, I.K.E. Balanced with "Make sign-in work" off |
| `summarize.py` | Tables of that comparison (`results/identity-tables.md`) |
| `pages/probe.html`, `facts.js`, `dw.js`, `shw.js`, `sw.js` | What the page, a dedicated, a shared and a service worker tell a site; canvas consistency; WebAuthn answers |
| `pages/turnstile.html` | Cloudflare Turnstile with Cloudflare's documented **test sitekeys** (the outcome is fixed by the key): checks only that Turnstile's script, frame and workers run, never a real challenge |
| `pages/apis.html` | Web APIs used by sign-in flows (FedCM, Storage Access, PaymentRequest, permission states) |
| `pages/webgl.html` | The graphics identity WebGL gives |

Examples (in a container running as root the engine sandbox cannot work, so
the commands below add `--no-sandbox`; on a normal PC leave it out):

```bash
python3 run_identity.py /tmp/identity && python3 summarize.py /tmp/identity
```

```bash
python3 -m http.server 8765 --directory pages
```

```bash
QTWEBENGINE_CHROMIUM_FLAGS=--no-sandbox QT_QPA_PLATFORM=offscreen BARE_WAIT=30 python3 bare_qt.py /tmp/ts.json http://localhost:8765/turnstile.html
```

```bash
IKE_STUDY_WAIT=30 python3 ike_run.py maximum /tmp/ts-max.json http://localhost:8765/turnstile.html
```

Manual reference browser for the owner (Arch: `python-pyqt6-webengine` is
already installed with I.K.E.; a persistent profile of its own, never
I.K.E.'s; popups open in the same window):

```bash
BARE_PROFILE=$HOME/.cache/ike-study-bare python3 bare_qt.py --manual https://accounts.google.com/
```

The runs need PyQt6-WebEngine (Arch, or `tools/test-requirements.txt`), the
`cryptography` module for the local certificate, and network access only for
`turnstile.html` and the real sites given on the command line.
