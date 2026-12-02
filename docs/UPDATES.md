# Updates

| What | How it updates |
|---|---|
| Filter lists | daily, by I.K.E. (Settings → Updates) |
| Dark Reader's lists (the Dark Engine's fixes for single sites) | daily, by I.K.E. itself (`ike/darklists.py`, checked before use); a copy comes with each release |
| Chrome version presented to sites | the engine's own version, so it follows the system's `qt6-webengine` (at Kontrol and Maximum only its major number, 140.0.0.0); the current stable Chrome is checked daily (Google's public version list) only to show the engine's age in Help -> About |
| User scripts | daily, from their update address |
| Web engine (Qt WebEngine) | with the system (`sudo pacman -Syu`); GitHub tests I.K.E. on every new version of Arch's packages it runs on (docs/MAINTENANCE.md, "Arch Linux's own packages") |
| I.K.E. itself, AdBlock engine included | signed update channel on GitHub Releases, described below; checked once every 24 hours, installed automatically by default, used at the next start |
| Components inside I.K.E. (AdBlock engine and its Rust crates, uBlock Origin scriptlets, Brave's debounce list, KDE's Breeze icons; `components.json`) | checked daily and prepared as a tested candidate by GitHub Actions on a separate branch; merged once its tests are green, then signed and published by the owner ([MAINTENANCE.md](MAINTENANCE.md)) |

## The I.K.E. update channel

`data/update.json` (installed as `/usr/lib/ike-browser/update.json`) holds the
address of the channel and the Ed25519 public key that signs it. With either
field empty, self-updating is off.

```json
{ "url": "https://github.com/NullSector-2077/IKE-Browser/releases/latest/download",
  "pubkey": "<base64 Ed25519 public key>" }
```

The channel is the latest GitHub release of the repository. Each release has
these assets (fixed names, so `releases/latest/download/<name>` always points
to the newest release):

- `stable.json` — the manifest, for example:
  `{"version": "1.0.1", "payload": "ike-1.0.1.tar.gz", "sha256": "<hex>", "min_system": "1.0.0", "channel": "stable", "issued": <time>, "expires": <time>, "rollout": {"start": <time>, "hours": 24}}`
  (each manifest names its channel, so one signed for beta cannot be offered
  as stable; `engine_advisory` and `halt` are added when used, see below)
- `stable.json.sig` — base64 Ed25519 signature of the exact bytes of `stable.json`
- `beta.json`, `beta.json.sig` — the same for the beta channel (for now a copy
  of stable, so users who chose "beta" are not left without updates)
- the payload `ike-<version>.tar.gz` — the `ike/` folder of the new version,
  with the AdBlock engine module built for the release in `ike/_engine/adblock/`:
  I.K.E. uses that engine first and the installed one as the fallback, so a
  new engine reaches every user without a new package
- the package `ike-browser-<version>-1-x86_64.pkg.tar.zst`, for installing by hand

I.K.E. checks the signature, then the hash, unpacks the new version in the
user's data folder (`~/.local/share/ike-browser/updates`), runs a self-test, and
uses it from the next start. A version that fails to start is rolled back
automatically and never installed again. Nothing under `/usr` is touched.

The launcher's icons (menu, task bar) follow too: I.K.E. copies
the icons of the version in use into the user's own icon folder
(`~/.local/share/icons/hicolor`, read before `/usr/share/icons`) a few
seconds after each start, only the files that differ (`ike/desktopicons.py`).
A new logo reaches the menu with the self-update, without installing the
package by hand (Plasma may show it from the next login).

`min_system` is `__min_system__` from `ike/__init__.py`: the oldest installed
system part (`ike_boot.py`, the launcher, the desktop entry and its icons) the
new `ike/` folder goes with. The project's rule is that every release reaches
every user by itself (ROADMAP.md): raise it only when a release cannot work
without a new system part. The AdBlock engine is not such a part: it travels
in the payload. An installation whose system part is older than `min_system`
is not self-updated: it shows once "I.K.E. X is available, but it needs a
newer installation package".

Pre-releases and drafts are not "latest" on GitHub, so they are never offered.

## Expiry, staged release and stopping a release

Every manifest signed by `tools/make-release.py` carries `issued`, `expires`
(180 days later) and `rollout` (`start` and `hours`, 24 by default). The
updater (`ike/updater.py`, `manifest_problem`):

- installs nothing from an **expired** manifest and says so ("the update
  information is out of date"): a copy kept back after its time cannot hold
  users on an old release unnoticed. The next release's manifest is valid
  again, so this never blocks updates for good;
- gives each installation a fixed **place** from 0 to 99 (kept in
  `updates/state.json`): place N installs once N % of the rollout window has
  passed, so a release is installed by everybody within about three days (a
  day of wait, the 24-hour window, the daily check), a few first. Since 1.1.38
  the window opens 24 hours after the signature (`--rollout-delay-hours`; the
  owner's security plan of 2026-11-30, point 2, "the owner first"): the owner
  takes the release at once with "Check for updates" and runs it a day before
  anybody else; a halt in that day reaches nobody else. `publish.py --urgente`
  (`--rollout-hours 0`) still sends it to everyone at once.
  "Check for updates" asked by the user does not wait. A clock that is days
  behind does not wait either;
- installs nothing from a manifest with **`"halt": true`**;
- trusts no manifest issued before one it has already seen (a replay of the
  original would undo a halt), and none without an expiry: both are reported
  as "out of date" and nothing is installed;
- accepts a manifest only for the channel it names (a manifest without the
  field, from an old release, is still accepted).

To publish a security fix to everybody at once:
`python3 tools/publish.py --urgente`. To stop a release that went wrong,
sign a halt manifest of the same version and upload it over the release's
own (the package and the payload stay as they are):

```
python3 tools/make-release.py --halt --out /tmp/halt
gh release upload v<version> /tmp/halt/stable.json /tmp/halt/stable.json.sig /tmp/halt/beta.json /tmp/halt/beta.json.sig --clobber
```

Installations that already took it keep it (the rollback of a copy that does
not start still works); the others wait for the next release. A 1.1.17 or
older copy ignores these fields (its own updater predates them).
Downgrades were already refused (only a newer version than the running or
staged one is installed), and every payload is checked against the signed
SHA-256 before it is unpacked.

**Going back with one command** (the security plan's point 5; the owner,
2026-12-02: `main` stays as it is). A halt stops a bad release for those who
have not taken it; those who have keep it. To bring everybody back to the
good code:

```
python3 tools/publish.py --torna-indietro
```

The newest published version is taken as the bad one, the one before it as
the good one (`--torna-indietro 1.1.37` names another). The good release's
code goes out again as the bad one plus ".1" (1.1.39 → 1.1.39.1), which every
installation takes as newer, to everybody at once. It is built on its own
branch `release/rollback-<version>` from the good release's tag (only the
version, the PKGBUILD and a CHANGELOG line change). GitHub's tests, security
tests and Arch Linux run there and must pass, as for any release; the command
waits for them (run it again if it stops: it resumes). Then the package is
built, the update signed with the good release's own tools, the release
published and read back. `main` is not touched: the real fix comes with the
next release from `main`, whose higher number (1.1.40) follows.

## The web engine's advisory: "Update the system"

The web engine is the system's `qt6-webengine`; I.K.E. cannot update it. When
a security problem of the engine is published and fixed in a newer version,
the owner writes `data/engine-advisory.json` before signing a release:

```json
{"id": "CVE-2026-0000", "qtwebengine": "6.12.1", "chromium_security": "158.0.7444.59"}
```

`qtwebengine` is the first Qt WebEngine version with the fix,
`chromium_security` the first Chromium security patch level with it
(`qWebEngineChromiumSecurityPatchVersion`); either may be left out.
`tools/make-release.py` validates the file (`ike/advisory.py`, `clean`) and
signs it into every channel's manifest as `engine_advisory`; a file that is
not exactly of this form stops the release. Without the file the field is
absent and nothing is shown.

The updater reads the field only from a manifest whose signature, channel
and expiry were verified (`_Worker.advisory`), during the check it already
makes once a day: no other request and no other schedule. I.K.E. keeps the
last advisory in its settings (`engine_advisory`, emptied by a manifest
without one) and, once per session while the installed engine is older than
every version the advisory names, shows "Update the system" with the plain
command `sudo pacman -Syu` (also as a desktop notification). Remove the file
once Arch ships the fix, so later releases stop naming it.

## The signing key

Generated once by the owner, on the owner's computer:

```sh
mkdir -p ~/.ike-signing; chmod 700 ~/.ike-signing
openssl genpkey -algorithm ed25519 -aes-256-cbc -out ~/.ike-signing/ike-update.key
chmod 600 ~/.ike-signing/ike-update.key
openssl pkey -in ~/.ike-signing/ike-update.key -pubout -outform DER | tail -c 32 | base64
```

The last line prints the public key that goes into `data/update.json`. Keep a
copy of the key file and of its passphrase off the computer (a USB stick and a
password manager). Losing it means installed copies can no longer be updated
automatically; if it leaks, anyone can sign updates — in both cases make a new
key, put the new public key in a release, and tell users to install that release
by hand.

**Never put the private key in the repository, in a package or on GitHub
Actions.** `.gitignore` excludes `*.key` and `*.pem`, `tools/make-release.py`
refuses a key stored inside the repository, and a test fails if a private key is
committed.

## Publishing a release

On the owner's computer, from a clone of the repository, once the pull request
that raised the version is merged into `main` and its tests have passed:

```sh
cd IKE-Browser            # the owner's clone of the repository
git switch main; git pull
python3 tools/publish.py
```

`tools/publish.py` does everything and stops, changing nothing on GitHub, at
the first problem: it checks that the clone is `main` without local changes and
equal to GitHub's, that the version of `ike/__init__.py` and the PKGBUILD agree
and is not published yet, and that the automatic tests passed on that exact
commit; it builds the package (`makepkg -Csf`), signs the update files with
`tools/make-release.py` (which asks the passphrase), takes the release notes
from the version's section of CHANGELOG.md, creates the GitHub release with its
tag on that commit (the package with its real pkgrel, e.g. `-3`), and finally
reads the published files back from GitHub and checks signature, version and
hash. `python3 tools/publish.py --dry-run` does all of it except the release.

GitHub only builds and tests; the key never leaves the owner's computer.

By hand, step by step (what the command does):

```sh
makepkg -Csf
python3 tools/make-release.py
gh release create v<version> dist/release-<version>/* \
    ike-browser-<version>-<pkgrel>-x86_64.pkg.tar.zst \
    --title "I.K.E. <version>" --notes-file <notes>
```
