# Native compatibility layer: results on the experimental branch (2026-12)

The owner asked to apply, on an experimental branch, the solutions of
[web-compat-deep-2026-12.md](web-compat-deep-2026-12.md) (section 9) and to
measure them. Branch `experimental/native-compat-layer`, started from the last
signed release, 1.1.47 (`a7e97710`), plus the study's commit. Nothing was
merged, released or changed on `main`; no GitHub Actions run was started (the
branch is not `main` and has no pull request); no real account, cookie, key or
CAPTCHA was used.

## 1. What was applied

| Step | Commit | What changed | Files |
|---|---|---|---|
| N2 | FedCM off | `FedCm` added to the blink features switched off at start (`COMPAT_OFF_BLINK`, every level) | `ike/app.py` |
| N1 | one identity | the Firefox identity of Google's sites removed (header, emptied client hints, `firefoxIdentity`, Firefox passkey answers); Google keeps the user's level | `ike/config.py`, `ike/osinfo.py`, `ike/shields.py`, `ike/resources/fingerprint.js` |
| N1c | qutebrowser's sign-in quirk | with "Make sign-in work" on, the requests to `accounts.google.com` carry the calendar's Firefox in the User-Agent header only (qutebrowser's `ua-google`: chosen by the request's own address; the page's JavaScript, workers and client hints untouched); added after a note that qutebrowser's quirk works for Gmail | `ike/osinfo.py`, `ike/shields.py` |
| P1 | canvas export = read | the export-only noise (chosen by each pixel's place) became a second noise in every read, chosen by the pixels' colours: an export is what a read gives | `ike/resources/fingerprint.js` |
| P1b | canvas written back | the noise of a 2D picture read at Balanced touches opaque pixels only, as at Strict since 1.1.25 | `ike/resources/fingerprint.js` |
| P2 | card's name at Kontrol/Maximum | `WEBGL_debug_renderer_info` offered at Strict and Maximum, naming the common model of the real card's maker that Balanced names | `ike/resources/fingerprint.js` |
| N3 | Qt reports | drafts only, not filed: [web-compat-deep-2026-12-qt-reports.md](web-compat-deep-2026-12-qt-reports.md) | docs |

P2 and P1b are separate commits so that each can be dropped on its own (see
section 5). P3 (Cloudflare's Browser Developer Program) needs an agreement
signed by the owner: not applied.

**Tests changed** (the owner asked to apply the solutions, so the tests that
checked the old behaviour had to follow; nothing was skipped or weakened):

- `tests/test_google_firefox.py` replaced by `tests/test_google_identity.py`:
  over https with Google's names mapped to a local server that answers with
  Google's own `Accept-CH`, at Balanced, Maximum, without the sign-in help and
  without the fingerprint protection: one Chrome major and one platform in
  the User-Agent, `Sec-CH-UA`, the high-entropy hints (`Sec-CH-UA-Full-Version-List`),
  `navigator.userAgentData`, its high-entropy values, a dedicated worker and
  the sign-in frame embedded in another site; no client hint sent empty;
  `IdentityCredential` absent; Google's services keep the user's level.
- `test_page_traces`, `test_passkeys`, `test_interface`: the Firefox
  expectations replaced by "the engine's own identity, the same answers as on
  every site".
- `test_canvas_exports`: an export equals a read, an export drawn back equals
  the export, a transparent canvas read and written back exports the same.
- `test_fingerprint`, `test_fingerprint_125`, `test_fingerprint_gpu`: at Strict
  and Maximum the card's name is a common model of the real maker's, the
  same in every frame and worker, never the real one; the fixed extension list
  includes `WEBGL_debug_renderer_info`; the limits' floor is unchanged.

Run locally in a container (offscreen, software rendering), each group after
its change: the identity, page-trace, passkey, interface, engine-flag and
code-order tests (N1, N2); the canvas, Cover Your Tracks, fingerprint,
media-read, review-fix, "Nothing gets worse" and code-order tests (P1: 152
passed; P1b: see section 4); the WebGL and frame-guard tests (P2: 160
passed). `ruff` clean. The full suite and the sandbox, Security and Arch jobs
of GitHub Actions were not run (no campaign on Actions was allowed).

## 2. Identity (the comparison of section 5 of the study, run again)

Local server standing in for accounts.google.com and an ordinary site, second
visit (after Google's `Accept-CH`):

| Program | Google's page | its dedicated / shared / service worker | headers on Google | ordinary site |
|---|---|---|---|---|
| 1.1.47, Compatibility to Maximum | **Firefox 161**, no uaData, 8/8 Blink traits | Chrome 140, uaData | `Firefox/161` UA with 11 `Sec-CH-UA*` naming Chromium 140 (3 sent empty) | Chrome 140 |
| branch, every level | Chrome 140, uaData | Chrome 140, uaData (Maximum: no shared or service worker, as before) | Chrome 140 UA, 11 hints, none empty, all naming 140 | Chrome 140 |

Every realm and every request now tells one story at every level. The
browser's identity on Google is the one every Qt WebEngine browser that hides
`QtWebEngine/` presents (no I.K.E.-only "Firefox on Blink").

## 3. FedCM (N2) and a correction to the study

| Question | 1.1.47 | branch |
|---|---|---|
| `'IdentityCredential' in window` | true | **false**, every level |
| a FedCM call with a working local identity provider | rejected at once, `NetworkError: Error retrieving a token.` (the engine reads the well-known file, the config and the accounts, then has no account chooser) | the same if a page calls it directly |
| a FedCM call to a server without a provider | rejected after Chromium's random delay (4 s, 9.6 s, 52 s measured) | the same |

**Correction.** The study (5.3, C5) said that in Qt a FedCM call "never
settles": its 6-second window was shorter than Chromium's random delay before
a failure is reported. What holds: in Qt WebEngine a FedCM sign-in **never
gives a token**, it fails at once when an account exists and after up to a
minute otherwise. N2 keeps its reason: without `IdentityCredential` Google's
library does not start FedCM and uses its popup and redirect flows. The flag
hides the interface; it does not remove the `identity` member, so a page that
calls it without checking still gets the failure above.

## 4. Canvas (P1, P1b)

Probe of the study (a drawing with a transparent background: exports equal,
reads equal, a read written back with `putImageData` exports the same):

| Level | 1.1.47 | after P1 | after P1b |
|---|---|---|---|
| Off, Compatibility | = / = / = | = / = / = | = / = / = |
| Balanced | = / = / **≠** | = / = / **≠** | = / = / = (also on the local Google host, second visit) |
| Kontrol, Maximum | = / = / **≠** | = / = / = | = / = / = |

P1 alone fixed Kontrol and Maximum. At Balanced the noise also touched partly
transparent pixels (antialiased text): their changed colour is not one a
canvas can hold, so a read written back exported another picture. P1b gives
the 2D picture noise of Balanced the rule Strict has had since 1.1.25 (opaque
pixels only). The test page of `test_canvas_exports` did not reproduce the
Balanced failure (its transparent canvas passed with and without P1b, for a
reason not found); the study's probe shows it, with and without P1b, on the
same build.

What P1b gives up: at Balanced the partly transparent pixels of a 2D picture
keep their real colour. The opaque ones still carry the site's noise, so the
picture still differs from site to site (Cover Your Tracks' test and "Nothing
gets worse" passed); WebGL, audio and other byte reads keep the noise on
every pixel as before.

## 5. Card's name at Kontrol and Maximum (P2)

Applied as asked. The tests (SwiftShader standing in for a card) show the
same common model in every frame and worker, of the real card's maker, never
the real name, and the fixed floor of limits unchanged. Two cautions:

- It reverses the owner's choice of 1.1.25: a common card's name over limits
  that are the fixed floor, not that card's own, is a contradiction a script
  can prove.
- Cloudflare's troubleshooter did not flag the extension's absence (study,
  5.4); it flagged a "Mesa" renderer name, which Balanced already gives for
  Intel models. With no WebGL in this container the troubleshooter could not
  be run with a card on the branch.

Recommendation: keep P2 off unless the owner's manual test C (section 7)
shows Kontrol or Maximum failing where Balanced passes.

## 6. Real sites (public pages, no sign-in, from a data-centre address)

| Page | 1.1.47 | branch (Off to Maximum) |
|---|---|---|
| Cloudflare's troubleshooter (no WebGL here) | automation none, clock ok, privacy tools "No interference", Turnstile "loading" | the same at every level, UA `Chrome/140.0.0.0` |
| Turnstile with Cloudflare's test sitekeys (pass, block, interactive) | as documented at every level | as documented at every level |
| WhatsApp Web | "Scan to log in" at every level | the same |
| Telegram Web K | QR page; empty at Maximum | the same (empty at Maximum, as before) |

A data-centre address is what Cloudflare and Google score worst; these pages
say the browser works, not that a real challenge or a real sign-in passes.

### 6.1 Second round (after N1c): sign-in step and Cloudflare-protected pages

Google's sign-in page, an invented address (no such account), "Next", once
per program: bare Qt (its own User-Agent), bare Qt with a Chrome 140
User-Agent, bare Qt with a Firefox one. All three reached the same answer,
"Couldn't find this account": Google's "this browser may not be secure"
check is made for an existing account only, so it cannot be tried here
without a real account (section 8, test G). No real account or password was
used, and nothing was repeated.

Real Cloudflare-protected public pages, observed only (nothing clicked or
solved), 35 to 60 seconds each:

| Page | bare Qt | I.K.E. branch Off / Compatibility / Balanced / Kontrol / Maximum | current headless Chromium 158 (reference) |
|---|---|---|---|
| nowsecure.nl (a test page for bot checks) | passes | passes at every level | passes |
| a site behind Cloudflare's checks | opens | opens at every level | **"Sorry, you have been blocked"** |
| dash.cloudflare.com/login, managed challenge | stays on "Just a moment..." (3 runs) | stays on "Just a moment..." at every level (2 to 3 runs each; Off passed once out of 3) | stays on "Just a moment..." |

On dash.cloudflare.com I.K.E.'s shield blocked nothing at any level (its
counters were empty). From a data-centre address Cloudflare's challenge does
not pass for any engine, a current Chrome included, so these runs cannot show
an I.K.E.-specific failure; they show that none of I.K.E.'s levels did worse
than the bare engine. A failure the owner meets at home (residential
address) has to be compared level by level there (section 8, test C): if Off
passes where Balanced or Maximum fails, the shield's per-site switches
(Settings, the shield panel: fingerprint protection, workers, cookies) tell
which protection it is, without lowering anything automatically.

## 7. Performance

A full-HD canvas of text (1920 x 1080) and a small one (300 x 150): median
of 9 calls in the page, two runs each, 1.1.47 and the branch built side by
side in the same container (software rendering, so absolute numbers are a
container's, not a PC's; differences under about 3 ms are within the runs'
spread).

| Level | full-HD `getImageData`, ms | full-HD `toDataURL`, ms | small `getImageData`, ms |
|---|---|---|---|
| Off: 1.1.47 / branch | 4.9-7.0 / 6.7-6.8 | 16.8-17.0 / 15.9-17.0 | 0.1 / 0.1-0.3 |
| Balanced: 1.1.47 / branch | 8.1-9.7 / 11.9-14.4 | 29.8-36.1 / 33.9-42.6 | 0.4-0.5 / 1.3-1.7 |
| Kontrol: 1.1.47 / branch | 10.9-13.7 / 12.5-13.8 | 29.1-34.8 / 33.2-43.0 | 1.1-1.2 / 2.0 |

The cost is P1's second noise, now in every read instead of exports only:
at Balanced about 4 ms more for a full-HD read and about 1 ms for a small one
(a pass over the picture that looks at each pixel's neighbours); at Kontrol
it replaces the export-only pass, so exports cost the same and reads a little
more. Nothing else of the branch runs per request or per frame any more than
in 1.1.47 (N1 removes the header rewrite and the Firefox getters on Google's
sites; N2 and P2 cost nothing measurable). If the read cost matters on old
PCs, the second noise can be limited to exports again while keeping the round
trip (applying it by colour, not by place, is what fixed it).

## 8. What only the owner can check

The manual tests of section 12 of the study, on a real computer with real
accounts (nothing here can replace them), now against a build of this branch:

- **G (Google):** sign in to Google, Gmail, AI Studio (API keys page) and the
  Cloud console at Balanced and at Maximum, with "Make sign-in with Google,
  Microsoft and Apple accounts work" on (N1c, qutebrowser's quirk) and then
  off (N1 alone); "Sign in with Google" on another site. Note whether "this
  browser may not be secure" appears.
- **C (Cloudflare):** the dashboard and a site with a managed challenge, at
  Balanced, Kontrol and Maximum; Cloudflare's troubleshooter with the
  graphics card in use.
- **W (chats):** WhatsApp Web and Telegram Web, linking a phone.

The log table of section 12 of the study is the place to note each result.
