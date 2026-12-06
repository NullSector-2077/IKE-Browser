# Security of I.K.E.

The state of I.K.E.'s protections against attacks and of its
anti-fingerprinting work, with their known limits. The privacy features
themselves are described in README.md. The record starts with the
independent security audit of 2026-11-20. What is written here was checked by
a test or by a run named below; what could not be checked says so.

The protection levels are Off, Compatibility, Balanced, Kontrol and Maximum.
Kontrol's saved value in the settings is `strict`.

## How I.K.E. is built

- The web engine is Qt WebEngine, the system's `qt6-webengine` from Arch
  Linux: Chromium 140 with the security fixes of later Chrome versions
  backported by Qt (Qt 6.12.0: up to Chrome 157). I.K.E. cannot update it;
  `sudo pacman -Syu` does. Help -> About shows both versions and how far
  behind the engine's security fixes are; a notice comes when they are three
  Chrome versions behind (two is normal between two Qt releases).
- Web pages run in sandboxed processes (Chromium's renderer sandbox: user
  and PID namespaces and a seccomp filter). Each site has its own process
  (Site Isolation: Qt leaves it off, I.K.E. turns it on).
- The browser itself (Python, PyQt6) runs outside the sandbox, as the
  engine's design requires: it holds the interface, the request check
  (`ike/shields.py`), the password vault, user scripts and the updater. Pages
  reach it only through: a request interceptor (every request), console
  messages carrying a secret (user scripts, reader mode), events with a
  per-profile secret (media controls), the `ike:` scheme (locked to I.K.E.'s
  own pages) and QWebChannel in an isolated world (passwords).
- Updates of I.K.E. are signed (Ed25519), checked against a SHA-256, never
  older than the running version, expire after 180 days, arrive in stages
  over 24 hours (with the daily check, everybody within about two days),
  cannot be replayed to undo a stop, and can be stopped by the owner
  (docs/UPDATES.md).

## The security audit of 2026-11-20

| # | Finding | Status | Test |
|---|---|---|---|
| F1 | Site Isolation off | Fixed: `--site-per-process`; off only with `IKE_ALLOW_UNSAFE_ENGINE=1` | `test_site_isolation.py`, `test_sandbox.py` |
| F2 | Public pages reach the home network with subresources | Fixed for literal local addresses (every IPv4/IPv6 form), local names by their form, redirects, and sandboxed or data: frames (I.K.E.'s request check); also for public names that resolve to a private address (DNS rebinding), pages and forms a site opens at home, and WebRTC (the engine's own check). Open for WebSockets by such a name and behind a proxy, see "Known limits" | `test_home_network.py`, `test_home_network_engine.py` |
| F3 | Media secret and worker seed readable by pages | Fixed for the media secret (also through getters on Object.prototype). Mitigated for the worker seed: no page function receives it, but a site's own worker can still read its own seed from its address (that site's value only, nothing shared across sites) | `test_media_secret.py` |
| F4 | Outdated-engine notice only at five versions | Fixed: three versions (two is normal between two Qt releases), counted by the security fixes; reference version shown | `test_engine_age.py` |
| F5 | Releases to everybody at once, manifests never expire | Fixed: expiry, staged release, halt that a replay cannot undo, old-style manifests reported; urgent releases on request | `test_update_safety.py` |
| F6 | User-script bridge trusts the token alone | Fixed for pages: the sending address must be a frame the page has, matching the script. Limit: a page that frames one of the script's sites and has stolen the token can claim that frame's address (the message does not say which frame sent it); with site isolation the token lives only in that site's processes | `test_userscript_bridge.py` |
| F7 | Dangerous inherited engine switches kept silently | Fixed: dropped and named, however written (quotes, one dash, any case, a variable set to 0); kept only on request, then shown; `--disable-gpu-sandbox` kept for graphics drivers that need it, and shown | `test_engine_switches.py`, `test_sandbox.py` |
| F8 | Root turns the sandbox off silently | Fixed: I.K.E. does not start as root unless asked, and says why, before touching updates or settings | `test_engine_switches.py` |
| F9 | The network service runs in the browser process | Open (Qt WebEngine's design; nothing I.K.E. can change) | - |
| - | No vulnerability check of the Rust crates | Fixed: RustSec every day and on every pull request | `security.yml` (positive control below) |
| - | Tests never ran with the sandbox | Fixed: CI job `sandbox` | `security.yml` |

## Independent review of version 1.1.19

Each fix has a test that failed before it (`tests/test_review_fixes.py`, and
the files named). What is left is said in the last column.

| # | Finding | Fix | Left |
|---|---|---|---|
| H1 | Canvas, audio and text noise could be peeled off (a grey canvas of the same size gave the mask; every 97th audio sample by one factor; `measureText('')` was the offset) | The canvas mask depends on the picture too; audio noise only on buffers the engine rendered, every sample its own factor; text width per text and font, 0 for an empty text | A site's own blob worker can still read its own seed (F3) and with it recompute that site's mask. The noise changes only the lowest bit of red, green and blue (to stay invisible): the other seven bits of each are the real picture |
| H2 | A second start within 20 s rolled a healthy update back for good | The start that tries the update holds a lock for its life; a later start neither counts nor rolls back | Needs a package of 1.1.20 or later (`ike_boot.py` is not self-updated) |
| M1 | A page could make I.K.E. download any `.user.js`, also from the router, with a User-Agent naming I.K.E. | Only the user's own act offers an install; the home network only for a typed address; the browser's User-Agent | - |
| M2 | Enter or Space granted a permission (Allow was the default) | Enter and Esc block; Allow can be clicked only after 0.7 s | - |
| M3 | Encrypted DNS did not cover I.K.E.'s own requests | `ike/doh.py`: the same provider (RFC 8484) for the home-network checks, dark mode's sheets, user scripts, icons, updates, filter lists; Qt requests pinned to its answer with the name in TLS; redirects followed as new requests; the user is told when the engine refuses the setting | Search suggestions, weather and the extension store (fixed hosts) still use the system resolver; an icon's redirect is not followed with encrypted DNS on |
| M4 | Dark mode's sheet fetch skipped the lists and allowed http on https pages | Mixed content refused, the lists asked, the browser's User-Agent | - |
| M5 | Spoofed values detectable | Getters keep the engine's receiver check; Kontrol: WebGPU present with no adapter, a battery on mains, the header's language = navigator.languages; Maximum: Intl, dates and numbers in en-US, in workers too | The GPC signal I.K.E. sends is not part of the Chrome identity it presents, so a site can notice it; the time zone is covered only with the "Protected time zone" option (opt-in: UTC for the whole engine) |
| L1 | Manifest not bound to its channel | Each manifest names its channel | Manifests without the field are accepted (older releases) |
| L2 | Halt did not withdraw a staged copy | Withdrawn and listed as bad | - |
| L3 | Own requests named I.K.E.; every engine asked at first start | The pages' User-Agent everywhere; only the engine in use | - |
| L4 | User scripts shared one world; answers delivered after the tab changed site | A world per script; an update into the page's world asks; late answers dropped | - |
| L5 | Embedded-video click relay: the page could put its own element on the point | Hardened (owner's decision): only when the page holds a frame of a video site, the point must still be on that frame when the click is made, at most once every 3 s; the skip on the video site itself unchanged | A page that moves its element in the few milliseconds between the check and the click (not shown possible) |
| L6 | The logins' channel shared with the other helpers of its world | The channel's receiver is locked after the helper makes it, and so are `qt` and `qt.webChannelTransport` (not writable, not configurable), so no transport of another script's can be put in front of it; the others get only `fetchCss`, `cssFetched`, `adClick`, `adClickEmbedded` | Code in that world can still send blind calls on the transport (no answers): it cannot read a login. Separate worlds would move the video-ad helpers (owner's decision) |
| L7 | Favicons decoded by every image plugin outside the sandbox | Only PNG and ICO, by their first bytes | - |
| L8 | Store extensions not signature-checked | CRX3 only, signed by the key of the id asked for (RSA or ECDSA) | The store's own publisher signature is not checked |
| L9 | Generated password left on the clipboard | Marked for clipboard managers and cleared after 45 s | - |
| L10 | `site_of` approximated the Public Suffix List | The system's list (`publicsuffix-list`); a longer fallback | The page script's noise seed still uses the short list |
| L11 | Unknown arguments went to Qt | Dropped, named on stderr | - |

A second pass of the same reviewer over these fixes, and later
fingerprinting reviews, found more of the same kind; fixed too:

| # | Finding | Fix | Left |
|---|---|---|---|
| N4 | The fingerprinting protection called built-ins a page can replace while it runs (`WeakSet`/`WeakMap` methods, `Promise.prototype.then`, `.apply`/`.call`, `Math.imul`, `Uint32Array`, the length of typed arrays, `ImageData`'s `data`, a canvas's own size): each replacement gave the real canvas or audio values, the masked font names, or the full browser version | Everything it uses is taken before the page runs; its collections keep their methods as own, frozen properties; the noise uses a multiply of its own; what a `ScriptProcessorNode` hands the page is noised too | The time zone and other values outside the protection's list (see the fingerprinting audit) |
| FP-H-A | (fingerprinting audit) Wrappers still looked up `call`/`apply`, `filter`, `toLowerCase`, `slice`, `RegExp.prototype.exec` when called: the hidden WebGL extension, an inline worker without its prelude | No method of the page's is used; the client hints answer in the engine's key order | - |
| FP-H-B | The site's seed readable from an inline worker's own address (`fetch(self.location.href)`, `ErrorEvent.filename`, a `data:` address) | The prelude revokes its address first; location and errors name the page's address and line; a `data:` worker gets a seed of its own | A worker's `Error().stack` still names the revoked address |
| FP-H-D | Fonts at Kontrol: `local()`, the masks as an oracle (U+E000, `fonts.load()`), another realm's `clear()`, workers, names outside the list | Masks over U+D800 (no text reaches them), `local()` of a masked name fails, any realm's `clear()` refills, `load()` filtered, masks in inline workers, every installed family masked | CSS `@font-face { src: local() }` and workers loaded from an address still find installed fonts where the font allowlist of the whole engine does not apply (see "Known limits of the noise") |
| FP-H-E, M-1, M-8 | Pixels without noise through WebGL2 pack buffers, `readPixels` into other arrays and in workers, `VideoFrame.copyTo`; analyser byte data; float16 reads corrupted | Each route noised (bytes only; float results stay exact); float16 values get their own noise | WebGPU read-back not checked (no adapter in the tests) |
| EPL-1, EPL-2 | (fingerprinting study, 2026-11-28) A `VideoEncoder`'s chunks of a `VideoFrame` made from a canvas (or from an `ImageBitmap` of one, an `OffscreenCanvas`, a worker's), and the samples an `AudioWorkletNode` reads (its inputs and its own parameters), were the engine's real values at every level | A `VideoFrame` or an `ImageBitmap` made from a canvas (page or worker, `transferToImageBitmap` too) is made from its exported, noisy copy; what reaches a worklet's input or any `AudioParam` comes through a `GainNode` of the site's factor (±0.1 %, never 1), connect and disconnect answering as the engine's (`tests/test_fp_media_reads.py`, independently reviewed) | The audio factor is one plain number per input: ratios between samples stay, and a page that feeds a known constant (a `ConstantSourceNode`) can read the factor and divide it out (`getChannelData` and the analyser keep their per-sample noise). A canvas's `captureStream()` (and what a `MediaStreamTrackProcessor` reads of it) stays the engine's. Cost: a frame made from a 1280×720 canvas takes about 7-10 ms more (measured on Arch, software GL; under 1 ms with the protection off) |
| N3 | Noise removable by a majority vote over reads with one corner changed, and audio factors read from a buffer of known samples | The noise depends on each pixel's colour and its neighbour's, each sample's value and the one before it: neither the place nor the whole picture | Areas of one plain colour are left as they are (they say nothing about the computer); noise of any kind cannot resist a script written against it (audit, I-1) |
| FP-M-5 | Error stacks named the protection (`userscript:ike-fp`) | Neutral script names; the protection's lines taken out of stacks | A page that sets `Error.prepareStackTrace` still sees the frames |
| FP-M-6 | The plugin list recognisable (the prototype's `item()`/`length`/`name` threw; own properties on the invented entries) | The engine's own getters and methods answer for the list and the invented entries | - |
| FP-V | (second pass) 13 more ways around the fixes: a getter on `Promise`/`Array.prototype.constructor` (species), setters on `Array.prototype`'s index names, module workers (imports run before the prelude), workers inside workers from a page-made address, WebGL numbers given as text or objects, float16 reads rounded to 8 bits, `local()` written with escapes, comments or objects, quiet audio sharing one factor, `SharedArrayBuffer`, the plugin list's own keys, `split()` in the stack cleaning, Trusted Types and `Worker()` with no argument | The engine's promises get an own constructor; loops instead of `filter()`; elements written with `defineProperty`; internal tables without a prototype; module workers get a seed of their own; nested blob addresses read and given the prelude; WebGL numbers read once and passed on as read; float16 noise at the 8-bit scale; every `local()` taken out of FontFace sources; audio factors from each sample's own bits; `SharedArrayBuffer` noised; `ownKeys` and descriptors of the plugin list; a TrustedScriptURL kept, or the prelude's address given a policy of its own (made as the document starts, under a random name; where the site's server refuses it and the page has a default policy, the worker starts as the page asked; an exhausted stack or an address the prelude cannot be added to gives an error, never an inline worker without the protection) | See "Known limits of the noise" below |
| FP-M-4 | The storage quota gave the disk size | `StaticStorageQuota`: 10 GiB for everyone | - |
| N5 | Maximum: an empty language list, or a language the engine lacks, fell back to the system's language | Such a list means the language shown (en-US), in pages and workers; the list is read once, as the engine reads it | At the global level Maximum the engine itself speaks en-US too (form messages, Date's zone names, every kind of worker; owner's decision, audit M-7). A site set to Maximum by itself keeps the engine's texts in the system's language: the engine has one language for all sites |

## Known limits of the noise

A protection written into the page's own world can make the cheap, exact
routes useless; it cannot stop a script written against it. Proven by the
independent verification:

- The lowest bit made visible. The noise changes only the lowest bit of a
  colour, to stay invisible. A page can composite a noisy read with itself
  (`difference`, then `lighter` several times) and see which bits changed:
  the real picture in two reads. Noise that survived this would be visible.
- Plain colours are left as they are (they say nothing about the
  computer): a one-colour canvas usually reads the same in every session.
- Float WebGL reads (`FLOAT`) are not noised: floats are left exact for
  programs that compute with them. An AudioWorklet's own processing runs
  where the page's world cannot reach; what reaches its inputs and
  parameters is scaled by the site's factor, one number per input (see
  EPL-1, EPL-2 above). A canvas's `captureStream()` is not noised.
- Fonts: at Balanced, and at a site set to Kontrol or Maximum by itself, a
  style sheet's `@font-face { src: local() }` and workers loaded from an
  address still find installed fonts. At the global levels Kontrol and
  Maximum the engine itself sees only the common families, and since 1.1.44
  none of them answers to its name (see the next section).
- Fonts asked for in bold or italic (found in 1.1.44,
  docs/review/fp-resources-1.1.44/README.md section 5): for a bold or italic
  text whose character no listed font has, the engine asks the system for
  the first family of the list in its regular style, past any font face, so
  a mask does not hide a family from a page that asks this way (91 of 255
  masked names were found so). Closed in 1.1.44 at the global levels Kontrol
  and Maximum, where no installed family answers to its name any more. It
  stays at a site set to Kontrol or Maximum by itself, which has the masks
  only.
- The system's alias names, Kontrol and Maximum: "Sans", "Serif" and
  "Monospace" are fontconfig's own names for its default fonts, on every
  Linux. A page that asks for one gets the default font of the common packs
  ("Serif" has a mask, and is seen through it in bold or italic). They say
  which of the common packs comes first on the computer, as the generic
  `monospace` and the characters a page sees drawn do; changing what they
  answer would change what pages look like.
- Screen size in style sheets: at Kontrol `matchMedia` answers the shown
  screen size, but a style sheet's own `@media (device-width: ...)` is
  evaluated by the engine with the real size, and a page can read its effect
  (a computed style).
- A site set to Maximum by itself (not the global level) keeps the engine's
  own texts and the time zone's name in the system's language.
- Workers of a site that refuses I.K.E.'s Trusted Types policy: a site whose
  server sends a content security policy that allows only its own Trusted
  Types policies by name (`trusted-types <names>`) refuses the policy that
  makes a worker address with the protection in it trusted. Where that site
  also has a default policy of its own (Cloudflare's challenge frame), the
  worker starts as the page asked, with the engine's own values (canvas,
  WebGL, navigator in that worker): one header is enough for a site to have
  its own workers without the protection. The refused policy's name is
  random, not made from the site's seed. Only the server can do this:
  I.K.E.'s policy is made before any script of a document from the network,
  and in empty frames, srcdoc and blob: documents (which take the policy of
  the document that made them, a `<meta>` a script added included) a refusal
  counts only when the server already refused it in the page; elsewhere such
  a worker keeps the protection or does not start. A worker from a site's
  file whose protected copy is refused is never run at Maximum (see the next
  point).
- The site's own workers that cannot be protected: a site's service
  workers, shared workers, and dedicated workers from its own files when its
  policy refuses the protected copy (WhatsApp, Telegram, Google's apps,
  GitHub). Every other worker gets the protection at Kontrol and Maximum: a
  worker made from a page's text, a dedicated worker from a site's file
  through its protected copy, and the workers they start. Background: the
  owner's decisions after the web compatibility campaign
  (docs/review/web-compat-2026-11.md) and the worker guard study
  (docs/review/worker-guard-study.md, not adopted: it would need a
  privileged DevTools channel that cannot be narrowed);
  docs/review/fp-audit-1.1.32.md measured what these workers show.
  - What they show: the engine's own values. The real graphics card through
    `OffscreenCanvas` WebGL, a canvas without noise, the engine's full
    version, the real number of cores above 8, `languages` with the first
    language only. Only the site's own files can be in them (the engine
    allows nothing else; where a policy refuses blob: workers no script of
    the page can make one either), plus what those files import themselves
    (a push notification library, for example).
  - Balanced lets them run (the same values).
  - Kontrol lets them run. The shield says plainly that they can show the
    computer's real details ("This site uses background programs that
    cannot be protected: they can show your computer's real details. Block
    them if you prefer more protection.") and offers "Block them on this
    site" and then "Allow them again". The octagon does not light up for
    them and plays no green on a site where they ran in this session (their
    service and shared workers live on across its pages), nor on a page a
    service worker serves.
  - Maximum refuses them, with no exception: neither a "workers allowed"
    choice made at Kontrol (it stays stored and counts at Kontrol only) nor
    the site's fingerprinting switch lets them in. Where a site waits on
    them, the octagon turns orange and the shield explains why ("Maximum
    blocks this site's background programs, because they cannot be
    protected: the site may not work. Kontrol lets them run on this site.")
    and offers "Use Kontrol on this site", the user's own choice (the site's
    level in the shield undoes it). "Repair this site" opens that
    explanation and never lets them in at Maximum, and the level is never
    lowered by itself. A service worker registered before at a lower level
    still serves the page it was started for (Qt WebEngine cannot stop it at
    once): it is unregistered, its script refused, and the octagon gives no
    green on such a page.
  - They stay out at every level on a page of one of I.K.E.'s safety
    warnings (`shields.worker_danger`: a page of the malware and phishing
    lists opened anyway, a site opened without its secure connection or
    allowed into the home network, a lookalike of a famous site), and at
    Kontrol on a site where the user blocked them in the shield. There the
    request check refuses their files; fingerprint.js is told (`wkout`) and
    unregisters an older service worker.
  - A block made while a tab of the site still runs its workers: a page
    there gets a shared worker of its own (whose file the request check
    refuses) and cannot take back an unregistered service worker with
    register(); the page that still uses the old service worker keeps it
    until it is left, as the engine's unregister() does, and nothing the
    site stored is deleted. A lookalike found by Sosia on a page already
    open: the request check refuses at once, fingerprint.js from the next
    page.
  - Only the site the user visits: a frame of another site (a widget, an
    ad) gets no free worker at Kontrol either, nor is offered to the user.
  - One older carve-out stays: PayPal's and Stripe's own frames in a shop
    are never blocked or changed by the network rules, their workers
    included.
  - Known limits (the independent review of 1.1.32): a dedicated worker
    whose protected copy the policy refused is started from the site's file
    inside the same Worker object, so the first such worker of each document
    hands its messages and errors to the page as events of the protection's
    (`isTrusted` false), as is the error of a worker whose file is missing
    (the protected worker loads the file itself;
    tests/test_worker_conformance.py checks every other point against the
    plain engine, Chrome for Testing 140); and a script of the page that adds
    a `<meta>` policy refusing blob workers makes that document's later file
    workers start from the site's own file (a `<meta>` cannot be told from
    the server's policy). Either way only the site's own files run there.
- The refusal can be seen by such a site's server: the report it asked for
  (`report-uri`) names the refused policy (a random name) and gives
  `userscript` as the source, so a site that allows only its own policies by
  name and collects these reports can tell that a script was added to its
  pages. The page's own `securitypolicyviolation` events of these refusals
  are held back (only the engine's own events of the protection's policy and
  of the address it gives where its policy was refused; the page's own
  Trusted Types errors and events it makes reach it), but a
  `ReportingObserver` of `csp-violation` reports still sees them, and so
  does a listener after `document.open()`.
- Inline workers whose address looks different: an address the engine takes
  but that does not look like blob: or data: at first sight (leading spaces,
  capital letters), and a blob address made in another frame or in a worker
  whose text cannot be read (a `connect-src` that leaves out blob:). The
  address is read as the engine reads it, an unreadable blob (or a
  `filesystem:` address) is started from the protection, which then loads
  it, and the protection's address is always trusted by I.K.E.'s own Trusted
  Types policy, so a default policy of the page's never sees it
  (tests/test_worker_addresses.py, tests/test_trusted_types_workers.py).
  Blobs made in the page's own empty frames are read directly. Where the
  worker itself cannot load such a blob either (a policy whose script-src
  leaves out blob:, the blob revoked by its own frame or worker right after
  the worker was asked for), the worker does not start: never without the
  protection.
- The passkey answers at Compatibility: there the three
  `PublicKeyCredential` functions are proxies of the engine's own, so that
  `Function.prototype.toString` stays the engine's on every page (the sign-in
  pages kept at Compatibility included); their own text reads
  `function () { [native code] }` instead of Chromium's
  `function isConditionalMediationAvailable() { [native code] }`. A script
  that reads the text of these three functions can tell; replacing `toString`
  instead would be seen by any page that reads it from a clean frame.
- A srcdoc frame of a site that refuses the policy: its worker does not
  start (its own script cannot know that the server refused the policy in
  the page); an empty frame of the same page starts it as asked.

## Fingerprinting: the audit's remaining points

Each with a test in `tests/test_review_fixes.py` that failed before the fix.

| Point | Was | Now |
|---|---|---|
| Fonts (audit "known limits") | A style sheet's `src: local()` and workers loaded from an address found any installed font | At the global levels Kontrol and Maximum fontconfig gets a file of I.K.E.'s (`ike/fontallow.py`): the system's configuration plus a rule that keeps only DejaVu, Liberation, Noto, Cantarell, Source Han and WenQuanYi. Read at start (a change of level applies after a restart); I.K.E.'s own interface uses the same fonts; programs I.K.E. starts get the user's configuration back; nothing changes when none of these families is installed. 1.1.34 (Native Protection Layer, docs/review/npl-review.md): accepted only from the system's font folders (1.1.33's rule also let in a private font of the user's whose path held one of these names, e.g. `~/.local/share/fonts/NotoCorp/`). 1.1.44 (docs/review/fp-resources-1.1.44/README.md): no installed family answers to its name. The Noto families of a single script (about 210 of the 250 names) are given a name no page can ask for, their own followed by a key of 128 random bits made once for the profile and kept in that file, and every font's full and PostScript names get the key; a page's request that names any other allowed family (Noto Sans, DejaVu, Liberation, Cantarell, the CJK and emoji ones, which the system's rules name) is turned into one for a name no font has, so the engine treats the family as not installed. All are used as before when a page shows their script or asks for a generic family; the interface's and the PDF viewer's requests are left alone. A style sheet's `local()` loads none of these fonts (929 names before), a shared worker finds none (100 before), a page asking in bold or italic finds none (91 before), and no document needs a mask for them (255 masks -> 2). The font check still measures: a family whose request is refused has no mask only while the engine's own measure does not find it (asked again when the engine's version changes). The key never reaches a page: no mask or script carries it, and the list of the local fonts (Local Font Access) is refused to every site while names are hidden. I.K.E.'s own interface keeps the plain names. Known limits: the system's alias names ("Known limits of the noise"); without the Noto script fonts a refused request can be answered by the system's default font, which then keeps its mask; a rule of the user's own fontconfig that names one of the hidden families no longer acts inside I.K.E. at these levels |
| Cores (Cover Your Tracks) | 2, 4, 6, 8 (12, 16 at Balanced) per site; "2" was rare | One of 4 or 8 per site at every level, never more than the computer has (Cover Your Tracks counts the cores among the values that must differ between two sites for "randomized") |
| M-2 | `matchMedia('(min-device-width: Npx)')` gave the real screen size behind Kontrol's usual one | `device-width`, `device-height`, `device-aspect-ratio` (both syntaxes) answered for the shown size; the query's text kept. Style sheets: see "Known limits of the noise" |
| L-2 | The noise's site came from a short list of hosting domains: unrelated sites under another one shared their noise | The system's Public Suffix List, as for the rest of I.K.E., given to the page as sorted 24-bit hashes (about 35 KB); a chance match makes a site one label longer, never shared |
| L-3 | `window.name` written on one site was still there on the next site of the tab | Emptied in a top-level document reached from another site (or from nowhere) on a new navigation, unless a script opened the tab; kept within a site and on a reload |
| GPU name at Kontrol | Hidden ("not available" in Cover Your Tracks, about 7.5 bits) | Kept hidden: every Linux renderer name carries the driver's details and is rarer than "not available"; a fixed name of I.K.E.'s would mark its users. No name, with one shared set of extensions and limits (next section) |
| Permissions kept by the engine (1.1.34) | A kind blocked for every site (Settings) did not reach a site allowed it before: the engine answered from the decision it keeps, restarts included | A kept "allowed" of a blocked kind goes back to "ask" (`webview.enforce_blocks`, new pages and Settings) and the next question is refused |
| Device memory in the client hints (1.1.34) | At Kontrol and Maximum JavaScript said 8, the hint a site asked for said the computer's memory (4 on a 4 GB computer) | The request check writes 8 where the engine sends the hint |

## Fingerprinting: the sites' own checks

A run of the real browser against browserleaks.com and CreepJS (public
fingerprinting tests; the owner's decisions of 2026-11-24), then an
independent adversarial review of the result (three rounds). Each point with
a test in `tests/test_fingerprint_125.py` or
`tests/test_fingerprint_125_workers.py` (the review's own probes, in
`tests/data/fingerprint-125/`) that failed before the fix.

| Point | Was | Now |
|---|---|---|
| Client hints, every level | Service and shared workers got the engine's own client hints, never the profile's: "Chromium" only, the engine's full version and the real kernel version where the page said "Google Chrome", 140.0.0.0 and 6.0.0 | The profile keeps the engine's own brand list, versions and order (nothing is set over them, at Kontrol either: Qt sorts a list it is given, and frames, headers and shared workers came in two orders); the engine leaves the kernel out (`ReduceUserAgentDataLinuxPlatformVersion`; the platform version is empty everywhere). At Kontrol and Maximum the major version (140.0.0.0) is given by the request check and by the scripts of pages and workers |
| Service and shared workers from a site's file | Started at every level, with the engine's own values and no protection | Maximum: not started; their script is refused in the request check, in every frame and worker (`register()` fails as when the script cannot be fetched); one registered before at a lower level is unregistered. Kontrol and Balanced: they run with the engine's own values (see "The site's own workers that cannot be protected" above) |
| Dedicated workers from a site's file, Kontrol and Maximum (also a site set to Kontrol by itself) | No protection at all: the real card, limits and extensions, canvas without noise, the installed fonts, the real network, the full version, every language | Started from a blob address holding the protection, which then runs the site's script with its real address: a classic script by the engine's own `importScripts` (its fetch, its type check, its "use strict"; the page does not wait for it), a module by `import()`, the messages the page posts before the module has run held and delivered to it in order. Inside, the location, `importScripts`, `fetch`, `Request`, `XMLHttpRequest`, `WebSocket`, `EventSource` and nested workers read relative addresses against the file's; a syntax error, an exception or a missing script reach the page as before, with the site's address; nested workers and workers in frames of other sites the same; a sandboxed frame (an opaque origin) gets none, as with the engine. Where a content security policy refuses blob workers, see "The site's own workers that cannot be protected" above. Balanced: unchanged |
| Plugins, Kontrol | Chrome's five PDF viewers plus two invented ones with no type (CreepJS: "missing mimetype") | Chrome's own five, with their two types, the same for everyone, in an order of the site's own (Balanced keeps the invented ones). 1.1.40: each one's two types in an order of the site's own too (Cover Your Tracks sorts the entries, so their order alone never differed there) |
| WebGL, Kontrol | `getParameter` of the debug enums gave null with no error (the engine raises INVALID_ENUM), a random part of the extensions hidden with the real limits (CreepJS: "suspicious capabilities") | No card name (the owner's choice): `WEBGL_debug_renderer_info` is not offered, and the debug enums give the engine's own INVALID_ENUM and null. A fixed list of extensions every common desktop card has, never one the real context lacks, never enabled otherwise (`WEBGL_debug_shaders` not offered); a fixed floor of limits (table below), never above the real one; plain colours read back exactly (`readPixels`). The same in pages, frames, workers and WebGL 2; WebGPU gives no adapter |
| Canvas, Kontrol | The noise changed pixels of plain colours: CreepJS reads back single pixels it drew ("pixel data modified"); the page's own pixels (`putImageData`) came back changed | A canvas whose pixels all came from solid, opaque, whole-pixel rectangles, from `putImageData` or from another such canvas copied unscaled at a whole pixel is read back exactly; a `putImageData` that covers the whole canvas makes it exact again. Elsewhere only opaque pixels at an edge get noise (a pixel with the colour of its four neighbours never), and a pixel's noise depends on the canvas, not on the part read. No size is exempt (review point LOW-11): small canvases with the noise left out could be put together into any picture, a piece at a time |
| Text widths, Kontrol | The noise depended on the text and the font's name: two fonts that are not installed measured differently (the engine measures them the same) | The noise depends on the real width alone, in pages and workers; `measureText` is not wrapped |
| Fonts found by measuring text, Kontrol (review round 3) | A frame of the site's own found every installed font (its first page keeps the window of its empty document, which the page around had protected, and the fonts of the new document were not masked); once the font check had run (some seconds after a start) its list masked "Monospace", the engine's own name for monospace, and a worker's monospace became another font: workers no longer found Times New Roman where the page did | The new document of such a frame is masked by the protection that protected its window; "Monospace" is never masked (like Arial or Times New Roman, every system answers to it); the page, its frames and every kind of worker find the same fonts (`test_every_context_finds_the_same_fonts`) |
| An empty frame written in a frame's own HTML, every level (1.1.44, docs/review/fp-resources-1.1.44/README.md) | An empty `<iframe>` written in the HTML of a frame of the site's own, or of a `srcdoc` frame, answered with the engine's own values (canvas without noise, the real cores and card) to that document's script and to the page around it: such a document keeps the window the page around had protected, its own protection found the work done and stopped, and the guard of the page around watched the empty document it replaced. Three lines of script on any page were enough (`srcdoc`) | The protection of such a document sets the guard of the new document too (the parser watch, `document.open` and the load of a frame; the realm's DOM hooks are already there and are not doubled). `tests/test_frame_guard.py` plays both cases, read from inside and from the page. Cost: a document of a frame is watched while it is built, as every page always was (the engine keeps a small cost for each later insertion in a document that was ever watched: about half a microsecond each on the study's machine) |
| Recognising a protected frame, every level (review round 3) | The protection asked a realm whether it was protected by calling its toString with a secret value: a page that had replaced a frame's toString, then loaded the frame, caught the secret ("ike:" and 32 letters), and with it told I.K.E. apart in any new frame (its toString answered where the engine throws) | No secret at all: a frame's own protection is seen by reading its toString with the protection's own (never calling the frame's), and a frame's page that keeps the window the page around had protected is seen by where its toString comes from. toString answers every value as the engine does (`test_no_value_handed_to_a_page_toString`). A frame whose toString the page set to another engine function before the frame's own script started is still seen as protected (several replaced functions are looked at), and a replaced function always reads as the engine's, never as the protection's source (`test_a_frame_is_protected_once`) |
| Languages, Kontrol | `navigator.languages` ["it-IT"], the header "it-IT,it;q=0.9", Intl "it" | ["it-IT", "it"], as the header; at the global level Kontrol the engine is given the same. Intl keeps the engine's "it": the engine's default locale for Intl is its own interface language, not the first accepted language. Balanced: inline workers carry the page's list too |
| Network, Kontrol | JavaScript rtt 0 and a downlink of about 9.5, the client hints 100 and about 1.7 | 4g, 50 ms, 10 Mbit/s in pages, workers and the hints a site asked for. Balanced leaves the engine's values (an iframe's navigation can carry other ones in its headers) |

The WebGL floor at Kontrol (`fingerprint.js`, `GLX.lim`). Every value is one
that every common desktop card (Intel on Mesa from Ivy Bridge on, AMD on
Mesa, NVIDIA's own driver, the llvmpipe software renderer) meets, so all of
them report the same. Where a number comes from: "ES3" is the minimum OpenGL
ES 3.0 asks of every implementation, "llvmpipe" was measured on the test
computer, "Mesa"/"NVIDIA" are from public reports and memory (not measured
here).

| Limit | Floor | Source |
|---|---|---|
| MAX_TEXTURE_SIZE, MAX_CUBE_MAP_TEXTURE_SIZE, MAX_RENDERBUFFER_SIZE, MAX_VIEWPORT_DIMS | 16384 | llvmpipe; Intel Gen7+, AMD, NVIDIA from memory |
| MAX_VERTEX_ATTRIBS, MAX_VERTEX/TEXTURE_IMAGE_UNITS, SUBPIXEL_BITS | 16, 16, 16, 4 | ES3 |
| MAX_COMBINED_TEXTURE_IMAGE_UNITS | 32 | ES3 |
| MAX_VERTEX_UNIFORM_VECTORS, MAX_FRAGMENT_UNIFORM_VECTORS | 1024 | llvmpipe (Mesa's common value, from memory) |
| MAX_VERTEX/FRAGMENT_UNIFORM_COMPONENTS | 4096 | the vectors x 4 |
| MAX_VARYING_VECTORS, MAX_VARYING_COMPONENTS, MAX_VERTEX_OUTPUT_COMPONENTS, MAX_FRAGMENT_INPUT_COMPONENTS | 15, 60, 64, 60 | ES3 |
| ALIASED_LINE_WIDTH_RANGE, ALIASED_POINT_SIZE_RANGE | [1, 1], [1, 255] | ES3; Mesa Intel 255.875, llvmpipe 256 |
| MAX_TEXTURE_MAX_ANISOTROPY_EXT, MAX_DRAW_BUFFERS, MAX_COLOR_ATTACHMENTS | 16, 8, 8 | llvmpipe; desktop cards from memory |
| MAX_3D_TEXTURE_SIZE, MAX_ARRAY_TEXTURE_LAYERS | 2048 | llvmpipe; desktop cards from memory |
| MAX_SAMPLES, MAX_UNIFORM_BUFFER_BINDINGS, MAX_UNIFORM_BLOCK_SIZE, MAX_*_UNIFORM_BLOCKS, MAX_COMBINED_UNIFORM_BLOCKS | 4, 24, 16384, 12, 24 | ES3 |
| MAX_COMBINED_VERTEX/FRAGMENT_UNIFORM_COMPONENTS | 53248 | ES3's formula from the values above |
| Transform feedback (interleaved, separate attribs, separate components) | 64, 4, 4 | ES3 |
| MIN/MAX_PROGRAM_TEXEL_OFFSET, MAX_TEXTURE_LOD_BIAS, MAX_ELEMENT_INDEX | -8, 7, 2, 2^24-1 | ES3 |
| UNIFORM_BUFFER_OFFSET_ALIGNMENT | 256 at least | the largest ES3 allows (a larger alignment is always safe) |
| MAX_ELEMENTS_VERTICES, MAX_ELEMENTS_INDICES | 3000 | llvmpipe (Mesa's default) |

The extensions offered at Kontrol, those the real context has among:
ANGLE_instanced_arrays, EXT_blend_minmax, EXT_color_buffer_float,
EXT_color_buffer_half_float, EXT_frag_depth, EXT_sRGB,
EXT_texture_compression_rgtc, EXT_texture_filter_anisotropic,
KHR_parallel_shader_compile, OES_element_index_uint, OES_fbo_render_mipmap,
OES_standard_derivatives, OES_texture_float, OES_texture_float_linear,
OES_texture_half_float, OES_texture_half_float_linear,
OES_vertex_array_object, WEBGL_color_buffer_float,
WEBGL_compressed_texture_s3tc, WEBGL_depth_texture, WEBGL_draw_buffers,
WEBGL_lose_context, WEBGL_multi_draw (every one of them on llvmpipe; on the
others from memory; in doubt an extension was left out). What a page sees is
the names that are both in this list and in the real context's: on the
test computer WebGL 1 shows 22 of the 23 (EXT_color_buffer_float is WebGL
2's alone) and WebGL 2 shows 9. A card that lacks one of them shows one
fewer: the list is fixed only as far as the real context allows (an
extension it does not have is never offered).

Known limits, not solved:
- The real limits can still be found by trying them: `activeTexture` up to
  the real number of units, a texture or viewport larger than the floor,
  wide lines. A protection written in JavaScript can only lower what is
  reported, not what the card does.
- CreepJS still files the test computer's software WebGL as "suspicious
  capabilities" (also with the shield off: it compares the limits with a
  list of real cards, which a floor cannot match exactly), and the 2 x 2
  picture of curves it knows sometimes as "suspicious pixel data".
- A pixel-aligned `rect()` + `fill()` (a path) gets the noise at its edges,
  where the engine alone draws it exactly: paths are not followed one by
  one.
- A `putImageData` over part of a canvas that has text gets the noise at
  its edges like the rest of the canvas.
- Every wrapped function shows a line of the protection's own
  (`userscript:content`) in a stack read from inside an argument's
  `valueOf` or `toString` (fewer now: transforms and `measureText` are not
  wrapped, `fillRect` and `getImageData` do not convert the page's arguments
  themselves).
- A site that probes behaviour rather than values (it asks for a texture
  larger than the reported limit, times a draw, compares a canvas with one
  drawn again) can still tell the protection is there: the values are
  lowered, not the card.
- Stacks: a stack read inside `fillRect`, `getImageData`, WebGL's
  `getParameter` and `getExtension` and the `Worker` constructor (from an
  argument's `valueOf`, `toString` or a getter) still has one line of the
  protection's.
- Dedicated workers from a site's file, run through their protected copy at
  Kontrol and Maximum (the review's third round):
  - their script is fetched by the worker (`importScripts` or `import()`),
    not by the page as a worker's script: the server sees a script's request
    (Sec-Fetch-Dest `script` and mode `no-cors` or `cors`, where the engine
    sends `worker` and `same-origin`; no Referer) and the page's
    own timeline does not list it (the engine lists it there);
  - a module worker's imported files are in the worker's own timeline (the
    engine leaves them out); its own script is not;
  - a message the page posts to a module worker before the worker's module
    has run is held and handed to it afterwards, in order, as a new event:
    `isTrusted` false (the engine's is true), and a stack read in its
    handler ends with one line of the blob address. A module that waits at
    its top level (`await`) gets the messages that came meanwhile once it
    has run, where the engine hands them to the handlers already set, or
    drops them when none is set;
  - the bottom line of a stack read in the script's first run is the blob
    address (one line, under the site's own lines), and a relative
    `importScripts` puts one line of the protection's between the imported
    file and the script that imported it;
  - a file served as `text/plain`: the engine runs it as a worker; through
    the protected copy it is refused (`importScripts` asks for a script's
    type), as when the file is missing;
  - where the protected copy is refused by the page's content security
    policy (`worker-src 'self'`), see "The site's own workers that cannot
    be protected" above. The page's own `securitypolicyviolation` event
    naming the protection is stopped, but the engine's report is not: a
    policy's `report-uri` or `report-to` and a `ReportingObserver` still
    receive it, with the blocked address "blob" and the source "userscript"
    (the protection's own line).
- At Balanced and Kontrol, a shared or service worker from a site's file
  runs without the protection and shows the engine's own languages (for
  example ["it"]) where the page shows its full list ("it-IT", "it",
  "en-US", "en"). At Maximum they are refused.
- No canvas size is left exact (review point LOW-11, declined): a 2 x 2
  canvas gets the same noise as any other.
- A module worker has a noise seed of its own (verification V-3: a module's
  imports run before the protection and could read the site's seed): its
  text widths and canvas noise differ from the page's by their noise (a
  few parts in a million for a width); the fonts it finds are the same.

## Google's sites and Cover Your Tracks

The owner's decisions of 2026-11-27, each with its tests
(`tests/test_google_firefox.py`, `tests/test_canvas_exports.py`,
`tests/test_cover_your_tracks.py`).

| Point | Was | Now |
|---|---|---|
| Google's sign-in, "this browser may not be secure" | Only accounts.google.com got a Firefox identity, a fixed Firefox 140 (June 2025); the engine's client hints in the same request said `"Chromium";v="140"`; the getters of the JavaScript identity showed their source; Google's sensitive services (AI Studio, the cloud console, the account, payments) got "Compatibility" and then no protection at all | Every request and frame of Google's sites, a Google sign-in embedded anywhere and what it loads present the Firefox of the calendar (`osinfo.firefox_major`: never ahead of a real release, at most about a version behind), the engine's three client hints sent empty, Firefox's navigator in every frame with getters that read as the engine's, no `userAgentData`, no `window.chrome`; the user's level everywhere on Google's sites |
| Google's own domains on Google's pages | Left alone on the sensitive services; filtered elsewhere | At Balanced, Google's own domains (google.com, gstatic.com, googleapis.com, googleusercontent.com, recaptcha.net) count as one company's site on Google's pages: they go the "same site" free way there and their third-party cookies are kept there; its ad and analytics domains are filtered as before; Kontrol and Maximum filter everything |
| Cover Your Tracks: "unique" fingerprint | Two exports of the same drawing were equal, and so were the other values between two sites | Cover Your Tracks compares five values between two sites (audio, canvas, WebGL, plugins, cores) and wants four that differ ("randomized"); a picture that varies at every export reads "randomized" on both sites, which it takes for equal. So every export (`toDataURL`, `toBlob`, `convertToBlob`, WebGL canvases included) is the site's own picture, the same at every export and what `getImageData` gives; the plugins at Kontrol and Maximum are Chrome's five in an order of the site's own, and since 1.1.40 each one's two types in an order of the site's own (Cover Your Tracks sorts the entries: their order alone gave one value everywhere, and a computer of 4 cores read "unique"); the cores 4 or 8 per site where the computer has 8 |

Limits. The identity is Firefox's texts on Chromium's engine: a site that
tests the engine's features can still tell it is not Firefox (an earlier
Firefox identity, for accounts.google.com alone, was accepted most of the
time; the real Google could not be tried from the tests). Workers keep the
engine's own `navigator.userAgent` (not covered). The client hints go out
empty rather than missing (Qt has no way to take a header away). With the
shield off on a Google site, or "Make sign-in work" off, Google sees the
engine as it is.

## The diagnosis of "Repair this site" and the shield's colours

`ike/incompat.py`, `ike/interference.py`. What a page can and cannot do to it:

- Evidence. A finding needs an intervention the request check
  (`shields.Interceptor`, I.K.E.'s own process) saw for that page, per
  profile and site: a page cannot write there. The page's own world can only
  add weak evidence, through a console message carrying a key made at
  start (`secrets.token_hex`) and handed only to fingerprint.js's closure;
  messages without it, with a guessed one, or with an unknown kind are
  ignored and never logged. Weak evidence alone never raises anything. The
  probe that looks whether the page is empty runs in I.K.E.'s isolated world:
  the page can draw what it likes, but cannot run or answer it.
- What a finding can do. Only colour the octagon yellow or orange and put
  forward, in the shield panel, the one narrow repair its evidence names,
  for that same site. Nothing is turned off until the user presses "Repair
  this site" and answers that the page works; the trial lives in memory and
  is undone on cancel. A page that fakes a breakage can at most make I.K.E.
  propose, to the user, a change for itself: the narrow one its own requests
  made relevant, or (an empty page, a player in error after a block of the
  site's own address: yellow only, since such a block is often an ordinary
  tracker) the search "Repair this site" has always been, step by step with
  the user's answers, which may end by offering the shield off for that
  site. Never another site, never by itself, never the sandbox, TLS,
  certificates or the engine's isolation (none of them is a repair key).
  Red never comes from what a page prints: the notice for "a part of this
  page" (read from the engine's console words) stays a notice. The probe
  reads web components' shadow roots and form fields, so a page of
  components or a sign-in form is not "empty". The request check cannot
  tell tabs apart: the evidence of a site belongs to its page whose load
  started last.
- At Maximum, a site that waits on its own workers that cannot be protected
  turns the octagon orange; the only choice put forward is "Use Kontrol on
  this site", which the user makes by hand. No repair lets those workers in
  at Maximum.
- Red comes only from I.K.E.'s safety warnings already in effect
  (`securebar.danger_of`: it reads them, never shows, hides or decides one)
  and never offers "Repair this site". Green says only that nothing was
  found during that load; it never plays with the protection off, with an
  exception on the site, over plain http, after a failed load, with a
  warning or with evidence still being looked at, on a site whose own
  unprotected workers ran in this session or on a page a service worker
  serves, and its words say it does not prove the site is safe.
- Nothing leaves the computer: no report, no network request, no AI.

## Known limits (not solved)

- The home network. Two checks work together. I.K.E.'s own request check
  stops literal local addresses, local names and redirects to them, from
  every kind of request, and cannot resolve names (it would stall every
  page). The engine's own check (Local Network Access, Chromium 140 in Qt
  6.12, off in Qt and turned on by I.K.E. with
  `LocalNetworkAccessChecks:LocalNetworkAccessChecksWarn/false`,
  `LocalNetworkAccessForNavigations` and `LocalNetworkAccessChecksWebRTC`)
  looks at the real address when it connects, so a public name that points
  home (DNS rebinding) is stopped too. Tested on the real engine
  (`test_home_network_engine.py`), by address and by such a name, from a
  public page: pictures, scripts, styles, frames, fetch, XHR, workers,
  beacons, a redirect, WebRTC (STUN), a link or script that opens a page at
  home, a form sent there: all stopped; the address the user types opens.
  Without the engine's check, the same test fails.
  - No per-site exceptions. Qt answers the engine's permission with
    "denied" (no per-site prompt), and the engine's only exception
    (`--ip-address-space-overrides`) is given at start for every site at
    once: tried on 2026-11-20, an exception for one site let another public
    site reach the same device through its own name. So a part of a page
    stopped this way is said in the window with no button, and the switch
    is dropped when inherited. "Allow for this site" remains for a page at
    home that a public page tried to open: the user's click opens it.
  - Still open: a WebSocket to a public name that points home (Chromium
    140 only warns; a WebSocket to a literal local address is stopped by
    I.K.E.); WebTransport (not tested); with a proxy the engine sees only
    the proxy's address, so only I.K.E.'s check applies; service workers
    were not tested (they need https). IPv6 is tested where the computer has
    it (`::1`). A public site that must talk to a device at home (some media
    servers, printer set-up pages) cannot. Protect the router with a
    password and keep its firmware current.
- The site's own workers that cannot be protected (service and shared
  workers, dedicated workers whose protected copy is refused) see the real
  values of the computer at Balanced and Kontrol (anti-fingerprinting, not an
  exploit protection); Maximum refuses them. A partial way around it was
  built on `experiment/file-workers` (no longer on GitHub), never merged. The protected time zone is the
  exception: it is the engine's own, so those workers see UTC too.
- The engine's patch lag depends on Qt and Arch: Chrome fixes arrive in
  `qt6-webengine` some weeks later.
- The engine's own hardening (measured in version 1.1.30,
  docs/review/engine-privacy-study.md, section 10): Arch's build has full
  ELF hardening (PIE, full RELRO, NX, stack protector, fortify) and the V8
  heap sandbox; bad certificates and weak TLS are refused. Two gaps, neither
  closable with an engine switch: a revoked certificate opens (Qt WebEngine
  has no CRLSet, Chromium's revocation list), and the built-in HSTS preload
  list is not applied (Chromium 140 is too old for it); I.K.E.'s automatic
  HTTPS still sends every `http://` page to HTTPS. Certificate Transparency
  and the GPU process on real hardware were not measurable here.
- Revoked certificates since 1.2.0 (`ike/crlite.py`, `ike/crlitefetch.py`,
  `ike/revocation.py`; the owner's choice of 2026-12-06): I.K.E. fetches
  Mozilla's CRLite lists once a day (the record list must carry Mozilla's
  content signature, chained to the root Firefox pins for it; every file
  has the signed size and SHA-256), and for each https site opened, once a
  day, reads the site's certificate on a connection of its own (the same
  proxy and encrypted DNS as I.K.E.'s other requests; nothing is sent).
  A revoked one shows the safety bar and the shield's red; the page is not
  stopped (the owner: never slow the browser) and "Continue anyway" ends the
  warning for that site until I.K.E. closes. Limits: the warning comes a
  moment after the page opened; that connection may meet another
  certificate than the page did (another server of the same site); only the
  log timestamps a certificate carries itself are read (one whose
  timestamps come in the handshake alone is not covered, as for a
  certificate outside Certificate Transparency or newer than the lists);
  lists older than 10 days, or a filter in a format other than version 3,
  answer nothing; behind a proxy that opens TLS (a company's filter) the
  certificate seen is the proxy's.
- `IKE_ALLOW_UNSAFE_ENGINE=1` exists for tests and special cases: with it the
  user takes protections away on purpose, and the window says so.

## Other privacy protections and their limits

- Protected time zone (`ike/timezone.py`, opt-in, the shield): the engine
  starts with `TZ=UTC`, I.K.E. takes its own zone back right after (its
  menus, history and the new tab clock stay local) and keeps `TZ` set, so the
  engine never follows the system's time-zone files for its pages. Pages,
  frames, inline workers and workers from a file agree on UTC
  (`getTimezoneOffset`, `Intl...resolvedOptions().timeZone`, `Date` strings);
  no script rewrites the date functions, so the Intl fast path of Maximum and
  every page's speed are untouched. A change applies after a restart.
- Bounce tracking (`ike/bounce.py`, on by default): a main-frame redirect
  (the server's, or the page's own without a click) away from another
  registrable domain marks that site; half a minute later its cookies go
  and its local storage, databases, caches and service workers are cleared
  from a hidden page at its address that loads nothing. Never for sites the
  user used (a click, a key, an address typed) in the last 45 days or that
  were in the history when the protection first ran, open in a tab,
  bookmarked, allowed in the shield (protection off, cookies allowed), or
  sign-in, payment and the other sensitive services. One check per
  main-frame navigation, nothing per request; private windows are not
  touched. The sites used are kept in the settings (`bounce_used`, emptied
  with the history).
- Quiet permission prompts (`ike/quietperms.py`, on by default):
  notifications, location, camera and microphone ask through a sign in the
  address bar instead of a window. A request for notifications without a
  click or key on the page in the 5 seconds before is refused at once and
  not stored (the site may ask again after a click). The engine keeps the
  user's answers per site.
- Password breach check (`ike/breach.py`, opt-in): k-anonymity with Have
  I Been Pwned's range API (5 hexadecimal characters of the SHA-1 sent,
  `Add-Padding: true`, the comparison made locally, each password once per
  session, nothing written).
- "Update the system" (`ike/advisory.py`): an advisory signed into the
  update manifest by the release tool, read only from a verified manifest
  during the daily check (docs/UPDATES.md).
- Battery saver (`ike/battery.py`, opt-in): UPower's `OnBattery` over the
  system bus (QtDBus), asked once and then followed through its signal; no
  connection at all while the saver is off.
- Phishing pages are stopped by the Phishing URL Blocklist (curben's
  malware-filter, from OpenPhish, IPThreat and PhishTank, twice a day), on by
  default beside the Malicious URL Blocklist. It is a list of known
  addresses, checked on this computer like the other lists: a page not yet
  reported passes; Sosia (`ike/lookalike.py`) still warns about imitated
  names.
- The vault locks itself (`ike/vaultlock.py`): after the chosen minutes
  without input in I.K.E. (15 by default) and when the screen locks or the
  computer sleeps. Locking forgets the entries and the key in I.K.E.'s
  memory (Python cannot wipe the bytes themselves: they are freed). A message
  on the bus can only lock, never open the vault. Not covered: a vault open
  while someone else uses I.K.E. within the minutes chosen.
- The encrypted sync file (`ike/sync.py`, `ike/syncdata.py`, 1.2.0): each
  computer writes its own file in the folder the user chose, AES-256-GCM
  under a scrypt key of the sync password (the vault's profile); the
  passwords inside are sealed again under a key of the vault's master
  password, so they open only on a computer whose vault is open with the
  same master password. This computer keeps the sync key (never the
  password) in a file only the user can read, next to its other data. Not
  covered: someone who can read this computer's files can open the
  bookmarks, history and settings of the sync file, as they can already
  read them here; the passwords stay sealed. Settings of one computer
  (graphics card, folders, counters) stay on it, and with "Clear history
  when I.K.E. is closed" the history is not synchronized from it.
- Spell checking runs in the engine with Hunspell's dictionaries on this
  computer: nothing typed is sent anywhere, and a page cannot read which words
  were underlined.
- The print window (`ike/printpreview.py`) keeps the preview's PDF in
  memory, so a private window leaves no file behind; only "Save as PDF"
  writes a file, the one the user chose.

## I.K.E. Translation Engine

Page text and selections are translated on this computer. The browser starts a
separate worker for CTranslate2 and SentencePiece and exchanges text over pipes.
The worker uses installed files and opens no listening service. Downloading an
engine or a language model is a separate user action. The installer checks the
catalog size and SHA-256 before publishing the files. The model installer tests
cover a failed verification, unsafe archive entries and retention of the
previous version (`tests/test_local_translate_models.py`).

The worker attempts these restrictions before it starts a thread or loads the
native libraries. Its startup reply reports which steps succeeded. An
unavailable restriction allows translation to continue with less isolation.
The translation worker installs no seccomp filter.

- **Network.** The worker requests a new user namespace and network namespace.
  Landlock ABI 4 or later can also deny TCP bind and connect. On its own the
  Landlock network rule covers only TCP. The loopback test in
  `tests/test_local_translate_worker.py` checks that the worker setup prevents
  a connection to a listener in the parent process. It skips if neither
  network restriction took effect.
- **Files.** On supported kernels, Landlock grants read access to the runtime,
  installed models, `/usr`, the dynamic loader cache and CPU information,
  with execute access in the allowed directories. It grants no write access.
  The Landlock test in the same file tries to create a file outside those
  locations and checks that permission was denied. It skips if filesystem
  restrictions were unavailable.
- **Privileges and resources.** The worker requests `no_new_privs` to prevent
  gaining privileges on exec, a zero core dump limit and at most 64 open file
  descriptors. It also asks for lower scheduling priority. The protocol test
  checks the startup report and its boolean fields. The coordinator checks
  resident memory after each completed batch and recycles the worker above
  600 MiB. Memory can exceed that threshold during a batch.
  `tests/test_local_translate_manager.py` supplies an over-limit reading and
  simulates worker crashes to check recycling, retry and suspension.
- **Requests.** Messages have a 256 KiB limit, with at most 64 segments per
  translation request and 1,500 characters per segment. The worker tests check
  rejection of malformed and oversized requests and recovery on the next
  valid request. The browser bridge also limits outstanding requests and the
  rate of incoming segments. Only the browser can enable translation for an
  HTTP(S) origin and document generation. Navigation cancels pending requests.
  `tests/test_local_translate_bridge.py` checks these limits, stale requests
  and registration in Qt's isolated ApplicationWorld.

The page script writes translations to existing text nodes or to three text
attributes (`title`, `placeholder`, `aria-label`). It never parses a translation
as HTML. It skips input fields, text areas, selects and editable subtrees.
It can reach same-origin frames and open shadow roots. Cross-origin frames and
closed shadow roots are outside its reach. A site can observe the changed text
in its own document and infer the target language. In the browser test a fake
worker returns text resembling an image tag. The test checks that it remains
literal text in the page and selection popup, that links and button listeners
still work, and that text in a same-origin frame and an open shadow root is
translated (`tests/test_local_translate_browser.py`).

Private windows can translate with installed models on request. Saved
automatic-translation rules do not start translation there. Each profile has
its own in-memory result cache, which the coordinator clears when the profile
closes. The browser test exercises private translation and the manager tests
check cache separation and eviction on profile close.

## The sandbox on Arch Linux and CachyOS

Chromium's sandbox on Linux needs unprivileged user namespaces, which Arch's
and CachyOS's kernels allow by default (`linux`, `linux-zen`,
`linux-cachyos`). With `linux-hardened`, or with
`kernel.unprivileged_userns_clone=0`, the engine cannot use its sandbox, and
Help -> About cannot tell (it reports the switches that turn the sandbox off,
not what the kernel allows). I.K.E. never adds `--no-sandbox` by itself, not
even as root. To check: Help -> About must say "Engine sandbox: on" and "Site
isolation: every site in its own process", and on a normal kernel `grep
Seccomp /proc/$(pgrep -f 'QtWebEngineProcess.*renderer' | head -1)/status`
shows `Seccomp: 2`.

## What was run, and where

- For the audit of 2026-11-20, in a test container (Ubuntu, PyPI Qt 6.12.0 /
  Chromium 140, as root): every new test, each run on the previous code first
  to see it fail (F1, F2, F3, F5, F6) and then on the fix; `test_sandbox.py`
  as a normal user through `unshare` with the sandbox on (3 runs out of 3).
- GitHub Actions: the whole suite (`tests.yml`), the Arch container with
  Arch's own Qt (`arch.yml`), the sandbox job and the RustSec check
  (`security.yml`): results in each pull request.
- RustSec positive control: a crate pinned at a vulnerable version
  (smallvec 1.6.0) made the check fail with RUSTSEC-2021-0003; the engine's
  own crates: no advisory (2026-11-20).
- Not run: real hardware GPUs, a real Plasma session, a real DNS-rebinding
  service. Real websites only where named (browserleaks, CreepJS, Cover Your
  Tracks: public fingerprinting tests).
