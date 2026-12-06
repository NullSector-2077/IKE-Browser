# Drafts of reports to Qt (N3 of the deep web-compatibility study, 2026-12)

Drafts only: nothing here has been filed. They are written so that a person
can file them on bugreports.qt.io (component "WebEngine") as they are, with
the reproducers of `study/web-compat-deep/`, which use no part of I.K.E. (a
bare `QWebEngineView`, `bare_qt.py`). Measured with PyQt6-WebEngine 6.140.0
(Chromium 140.0.7339.264, security patches up to 157) on Linux, offscreen,
in a container; nothing personal is involved. The study is
[web-compat-deep-2026-12.md](web-compat-deep-2026-12.md), the results of the
experimental branch [web-compat-deep-2026-12-results.md](web-compat-deep-2026-12-results.md).

## 1. FedCM is exposed but can never complete (new report)

**Summary.** Qt WebEngine exposes `window.IdentityCredential` and accepts
`navigator.credentials.get({identity: ...})`, but has no account chooser
(no browser side for FedCM). The call never returns a token:

- with a working identity provider (local test provider answering the
  well-known file, config, accounts and client metadata endpoints): the
  engine fetches the well-known file, the config and the accounts list, then
  rejects at once with `NetworkError: Error retrieving a token.`;
- with a provider that fails: rejected with `NetworkError` after Chromium's
  random delay (measured 4 s, 9.6 s and 52 s on three runs).

Sites feature-detect FedCM with `"IdentityCredential" in window`. Google's
Identity Services library (`accounts.google.com/gsi/client`) starts a FedCM
call whenever that is true and the Chromium version is 123 or later, so on
every Qt WebEngine application "Sign in with Google" (One Tap, the FedCM
button) takes a path that cannot succeed.

**Expected.** Until Qt WebEngine has an account chooser, the `FedCm` runtime
feature is off by default (the interface absent), so sites fall back to their
popup or redirect flows, as in a browser without FedCM.

**Workaround.** `--disable-blink-features=FedCm` removes the interface
(measured: `'IdentityCredential' in window` is false). It does not remove the
`identity` member: a direct call still runs the FedCM fetches and fails as
above.

**Reproducer.** `study/web-compat-deep/pages/apis.html` (FedCM row), or a
page calling `navigator.credentials.get({identity: {providers: [{configURL:
location.origin + '/config.json', clientId: 'x'}]}})` against a local
provider; `bare_qt.py OUT.json URL`.

## 2. `setAllClientHintsEnabled(false)` does not stop the client hints (new report)

**Summary.** `QWebEngineProfile::clientHints()->setAllClientHintsEnabled(false)`
has no visible effect on 6.140: a request still carries `Sec-CH-UA`,
`Sec-CH-UA-Mobile` and `Sec-CH-UA-Platform`, and after an `Accept-CH` from
the server the same 11 hints as with the default (measured with the local
server of the study, `echo_server.py`, and `BARE_NOHINTS=1 bare_qt.py`).

**Expected.** As documented for `setAllClientHintsEnabled`: no client hints
sent (or the documentation says what the switch covers).

**Before filing:** re-read the 6.140 documentation of the property; if it
covers only the high-entropy hints, the report becomes a documentation one.

## 3. Client hints of shared and service workers (comment on QTBUG-140444)

**Measurement to add.** Values set on the profile through
`QWebEngineClientHints` (for example `setPlatformVersion`) do not reach the
workers: a worker's `navigator.userAgentData.getHighEntropyValues()` gave the
engine's own platform version (the real kernel's, "6.18.44") where the page
gave the profile's ("6.0.0"); I.K.E. works around it by sending an empty
platform version everywhere (`ike/osinfo.py`). Still present on 6.140
(Chromium 140.0.7339.264). **Before filing:** measure it again with
`bare_qt.py` and `pages/probe.html` (`dw.js`, `shw.js`, `sw.js`) with a
platform version set on the profile, and give the three workers' answers.

## 4. No way to remove a request header (suggestion)

`QWebEngineUrlRequestInfo::setHttpHeader` can set a header but not remove
one, so an application cannot drop a header the engine adds (for example a
client hint it should not send to one site). A `removeHttpHeader(name)`, or
documented semantics for an empty value, would let applications fix such
cases without sending an empty header, which itself is unusual on the wire.

## 5. Permission states differ from Chromium's (low priority, new report)

`navigator.permissions.query()` answers `denied` for `persistent-storage`,
`storage-access`, `payment-handler`, `background-sync`, `idle-detection`,
`midi` and `screen-wake-lock`, where Chromium 158 (headless test build)
answers `prompt` for a fresh profile. Sites read `denied` as a refusal by the user.
Reproducer: `pages/apis.html`.

## 6. `getClientCapabilities()` never settles (comment on QTBUG-149575)

Still on 6.140: `PublicKeyCredential.getClientCapabilities()` never settles,
nor (on Arch's build) `isUserVerifyingPlatformAuthenticatorAvailable()` and
`isConditionalMediationAvailable()`. I.K.E. answers them itself since 1.1.32
(`tests/test_passkeys.py`); other applications wait for ever.
