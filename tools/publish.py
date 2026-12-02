#!/usr/bin/env python3
"""Sign and publish an I.K.E. release with one command, on the owner's computer.

From a clone of the repository (the owner's is ~/IKE-Browser):

    python3 tools/publish.py              sign and publish what main holds
    python3 tools/publish.py --dry-run    everything except the GitHub release
    python3 tools/publish.py --torna-indietro [VERSIONE]
                                          a signed version turned out wrong: publish a new, higher one
                                          with the code of the good one before it (or of VERSIONE)

Going back (the security plan of 2026-11-30, point 5; the owner, 2026-12-02: main stays as it is): a release
already confirmed by the users cannot be taken back (downgrades are refused), so the code of the last good
release goes out again under a higher number (the bad one plus ".1", for example 1.1.39.1), to everyone at
once. It is built on a branch of its own, release/rollback-<version>, from the good release's tag (only the
version, the PKGBUILD and a CHANGELOG line change); GitHub's tests, security tests and Arch Linux run there and
must pass, as for any release; then the same steps as below, with the good release's own tools. main is not
touched: the real fix comes with the next release from main.

It stops, changing nothing on GitHub, at the first thing that is not right:

1. `git`, `gh` (signed in) and `makepkg` are there; the clone is on `main`,
   without local changes, brought up to date and equal to GitHub's `main`;
2. the version in ike/__init__.py and the PKGBUILD agree, and that version is
   not published yet;
3. the automatic tests ("tests"), the security tests ("sandbox") and Arch Linux passed on exactly
   that commit on GitHub, the last finished run of each (tools/release-gate.py, the release
   notice's rule too);
4. the package is built (`makepkg -Csf`);
5. the update files are signed by tools/make-release.py, which asks the
   passphrase of the private key (the key never leaves this computer); the
   AdBlock engine just built travels inside the update, so every user gets
   every release by the self-update, without a new package;
6. the release notes are taken from the version's section of CHANGELOG.md;
7. the release is created on GitHub, its tag on that exact commit;
8. the published files are read back from GitHub: the signature, the version
   and the hash of the update must match.
"""

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "NullSector-2077/IKE-Browser"
CHECK_NAME = "tests"


class Stop(Exception):
    """A reason not to go on, shown to the owner."""


def run(cmd, capture=True, check=True, cwd=ROOT):
    out = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True, check=False)
    if check and out.returncode:
        detail = (out.stderr or out.stdout or "").strip() if capture else ""
        raise Stop("%s non è riuscito%s" % (" ".join(cmd[:3]), (":\n" + detail[-800:]) if detail else ""))
    return out.stdout.strip() if capture else ""


def say(text):
    print("\033[1;36m==>\033[0m " + text, flush=True)


def load_make_release():
    spec = importlib.util.spec_from_file_location("make_release", ROOT / "tools" / "make-release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- checks that need no network (tested in tests/test_publish.py) -------------

def versions(root):
    """(version, pkgver, pkgrel) from ike/__init__.py and the PKGBUILD."""
    init = (root / "ike" / "__init__.py").read_text("utf-8")
    pkgbuild = (root / "PKGBUILD").read_text("utf-8")
    version = re.search(r'^__version__ = "([^"]+)"', init, re.M)
    pkgver = re.search(r"^pkgver=(\S+)", pkgbuild, re.M)
    pkgrel = re.search(r"^pkgrel=(\S+)", pkgbuild, re.M)
    if not (version and pkgver and pkgrel):
        raise Stop("versione non trovata in ike/__init__.py o nel PKGBUILD")
    return version.group(1), pkgver.group(1), pkgrel.group(1)


def version_key(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:4])


def rollback_versions(published, wanted=""):
    """(bad, good, new) from the published versions: the newest is the bad one, the good one is the one before it
    (or `wanted`, older than the bad one), the new one is the bad one plus ".1" (its fourth number raised)."""
    names = sorted({v.lstrip("v") for v in published if re.fullmatch(r"v?\d+(\.\d+){1,3}", v or "")},
                   key=version_key)
    if len(names) < 2:
        raise Stop("servono almeno due versioni pubblicate per tornare indietro")
    bad = names[-1]
    good = wanted.lstrip("v") if wanted else names[-2]
    if good not in names or version_key(good) >= version_key(bad):
        raise Stop("la versione %s non è una versione pubblicata prima della %s" % (good or "?", bad))
    parts = [int(x) for x in bad.split(".")]
    new = ".".join(map(str, parts[:3] + [parts[3] + 1 if len(parts) > 3 else 1]))
    return bad, good, new


def rollback_files(root, new, good, bad):
    """The version of the tree of the good release set to the new one (ike/__init__.py, the PKGBUILD) and its
    CHANGELOG section: the only changes of a rollback."""
    root = Path(root)
    init = root / "ike" / "__init__.py"
    init.write_text(re.sub(r'^__version__ = "[^"]+"', '__version__ = "%s"' % new, init.read_text("utf-8"),
                           count=1, flags=re.M), "utf-8")
    pkgbuild = root / "PKGBUILD"
    text = re.sub(r"^pkgver=\S+", "pkgver=" + new, pkgbuild.read_text("utf-8"), count=1, flags=re.M)
    pkgbuild.write_text(re.sub(r"^pkgrel=\S+", "pkgrel=1", text, count=1, flags=re.M), "utf-8")
    changelog = root / "CHANGELOG.md"
    old = changelog.read_text("utf-8")
    entry = ("## %s\n\nRitorno alla %s: la %s è stata ritirata. Questa versione contiene esattamente il codice "
             "della %s, con un numero più alto perché arrivi a tutti con l'aggiornamento automatico.\n\n"
             % (new, good, bad, good))
    at = old.find("\n## ")
    changelog.write_text(old[:at + 1] + entry + old[at + 1:] if at >= 0 else old + "\n" + entry, "utf-8")


def package_name(version, pkgrel):
    return "ike-browser-%s-%s-x86_64.pkg.tar.zst" % (version, pkgrel)


def release_notes(changelog_text, version):
    """The CHANGELOG section of a version, without its heading."""
    m = re.search(r"^## %s[ \t]*\n(.*?)(?=^## |\Z)" % re.escape(version), changelog_text, re.M | re.S)
    if not m or not m.group(1).strip():
        raise Stop("CHANGELOG.md non ha una sezione '## %s'" % version)
    return m.group(1).strip() + "\n"


def _gate():
    """tools/release-gate.py: the one rule of "ready to sign", the release notice's too (2026-11-29)."""
    spec = importlib.util.spec_from_file_location("release_gate", ROOT / "tools" / "release-gate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_runs_path(sha, name):
    """The API path of the checks of a commit that have this name (all of them, whatever else ran)."""
    return _gate().check_runs_path(REPO, sha, name)


def tests_passed(check_runs, name=CHECK_NAME):
    """'ok', 'running', 'failed' or 'missing' for the check `name` of a commit: its last finished run."""
    return _gate().state(check_runs, name)


def check_published(manifest_raw, signature, payload, version, pubkey, verify):
    """The files read back from GitHub are the ones just signed."""
    if not verify(pubkey, manifest_raw, signature.strip()):
        raise Stop("la firma di stable.json pubblicato non è valida")
    manifest = json.loads(manifest_raw)
    if manifest.get("version") != version:
        raise Stop("GitHub offre la versione %s invece di %s" % (manifest.get("version"), version))
    if hashlib.sha256(payload).hexdigest() != manifest.get("sha256"):
        raise Stop("l'hash dell'aggiornamento pubblicato non corrisponde")


# --- the steps ------------------------------------------------------------------

def fetch(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(5)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="tutto tranne la release su GitHub")
    ap.add_argument("--key", help="chiave privata (predefinita: ~/.ike-signing/ike-update.key)")
    ap.add_argument("--urgente", action="store_true",
                    help="a tutti subito (correzione di sicurezza), invece che nell'arco di 24 ore")
    ap.add_argument("--torna-indietro", dest="back", nargs="?", const="", default=None, metavar="VERSIONE",
                    help="ripubblica il codice della versione buona precedente (o di VERSIONE) con un numero più "
                         "alto, a tutti subito; main non cambia")
    a = ap.parse_args(argv)
    try:
        return rollback(a) if a.back is not None else publish(a)
    except Stop as e:
        print("\n\033[1;31mFermato:\033[0m %s\nSu GitHub non è cambiato niente." % e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrotto. Su GitHub non è cambiato niente.", file=sys.stderr)
        return 1


def publish(a):
    for tool in ("git", "gh", "makepkg"):
        if not shutil.which(tool):
            raise Stop("manca il programma '%s'" % tool)
    run(["gh", "auth", "status"])

    say("Controllo la copia del repository")
    if run(["git", "branch", "--show-current"]) != "main":
        raise Stop("non sei su main: esegui 'git switch main'")
    if run(["git", "status", "--porcelain", "--untracked-files=no"]):
        raise Stop("ci sono modifiche locali nei file del repository: 'git status' le mostra")
    run(["git", "pull", "--ff-only", "-q", "origin", "main"])
    sha = run(["git", "rev-parse", "HEAD"])
    if sha != run(["git", "rev-parse", "origin/main"]):
        raise Stop("la tua main è diversa da quella di GitHub")

    version, pkgver, pkgrel = versions(ROOT)
    if version != pkgver:
        raise Stop("ike/__init__.py dice %s ma il PKGBUILD dice %s" % (version, pkgver))
    tag = "v" + version
    if subprocess.run(["gh", "release", "view", tag, "--repo", REPO], cwd=ROOT,
                      capture_output=True).returncode == 0:
        raise Stop("la versione %s è già pubblicata: prima serve una PR che alzi la versione" % version)
    say("Versione %s, pacchetto %s, commit %s" % (version, pkgrel, sha[:10]))

    say("Controllo che i test di GitHub siano passati su questo commit")
    # the tests, the security tests with the sandbox on (review 2 of 1.1.19, H3) and, since 2026-11-29,
    # Arch Linux (tools/release-gate.py, the release notice's rule too); each asked by its name: a commit
    # of main carries more than 100 checks, and the first page of all of them may not hold "tests" at all
    # (1.1.23: "not started" although it passed); the last finished run of each counts
    what_of = {CHECK_NAME: "i test", "sandbox": "i test di sicurezza (sandbox)", "Arch Linux": "i test su Arch Linux"}
    for name in _gate().REQUIRED:
        what = what_of.get(name, "il controllo \"%s\"" % name)
        checks = json.loads(run(["gh", "api", check_runs_path(sha, name)]))
        state = tests_passed(checks.get("check_runs", []), name)
        if state != "ok":
            raise Stop({"missing": "%s non sono ancora partiti su questo commit" % what,
                        "running": "%s sono ancora in corso: riprova quando finiscono" % what,
                        "failed": "%s sono falliti su questo commit" % what}[state])

    notes = release_notes((ROOT / "CHANGELOG.md").read_text("utf-8"), version)
    return build_sign_release(a, ROOT, version, pkgrel, sha, notes, urgent=getattr(a, "urgente", False))


def build_sign_release(a, root, version, pkgrel, sha, notes, urgent=False, latest=False):
    """Build the package in root, sign the update with root's own tools/make-release.py, create the release on
    GitHub at sha and read it back."""
    tag = "v" + version
    say("Costruisco il pacchetto (makepkg -Csf)")
    run(["makepkg", "-Csf"], capture=False, cwd=root)
    pkg = root / package_name(version, pkgrel)
    if not pkg.is_file():
        raise Stop("makepkg non ha prodotto %s" % pkg.name)

    # the engine just built goes inside the signed update: every user gets it
    # by the self-update, without a new package (1.1.12)
    engine = root / "pkg" / "ike-browser" / "usr" / "lib" / "ike-browser" / "vendor" / "adblock"
    if not (engine / "ike_adblock.abi3.so").is_file():
        raise Stop("makepkg non ha lasciato il motore dell'ad blocker in %s" % engine)

    say("Firmo gli aggiornamenti: ti chiedo la passphrase della chiave")
    cmd = [sys.executable, str(root / "tools" / "make-release.py"), "--engine", str(engine)]
    if a.key:
        cmd += ["--key", a.key]
    if urgent:
        cmd += ["--rollout-hours", "0"]
    # its own advice on publishing by hand is not shown: this command does it;
    # the passphrase is asked on the terminal (stderr), so it still shows
    signed = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, text=True, check=False)
    if signed.returncode:
        raise Stop("la firma non è riuscita: passphrase sbagliata, o la chiave non è quella di I.K.E.")
    out = root / "dist" / ("release-" + version)
    assets = sorted(p for p in out.iterdir() if p.is_file())
    if not any(p.name == "stable.json.sig" for p in assets):
        raise Stop("make-release.py non ha scritto i file firmati in %s" % out)
    notes_file = out.parent / ("notes-%s.md" % version)
    notes_file.write_text(notes, "utf-8")

    if a.dry_run:
        say("Prova finita (--dry-run): tutto pronto, NIENTE pubblicato. Verrebbero pubblicati:")
        for p in assets + [pkg]:
            print("    " + p.name)
        return 0

    say("Pubblico la release %s su GitHub" % tag)
    run(["gh", "release", "create", tag, *map(str, assets), str(pkg), "--repo", REPO,
         "--target", sha, "--title", "I.K.E. %s" % version, "--notes-file", str(notes_file)]
        + (["--latest"] if latest else []),    # a rollback's number is not plain semver: said to be the latest
        capture=False)

    say("Verifico quello che GitHub offre agli utenti")
    mr = load_make_release()
    pubkey = json.loads((root / "data" / "update.json").read_text("utf-8"))["pubkey"]
    base = "https://github.com/%s/releases/latest/download/" % REPO
    for i in range(6):
        manifest_raw = fetch(base + "stable.json")
        if json.loads(manifest_raw).get("version") == version or i == 5:
            break
        time.sleep(10)
    signature = fetch(base + "stable.json.sig").decode("ascii")
    payload = fetch(base + json.loads(manifest_raw)["payload"])
    check_published(manifest_raw, signature, payload, version, pubkey, mr.verify)

    say("Fatto: I.K.E. %s è pubblicata e verificata." % version)
    print("    Per installare il pacchetto su questo PC:\n    sudo pacman -U '%s'" % pkg)
    return 0


GATE_WAIT = 3 * 3600          # the tests of the rollback's branch: at most this long


def gate_state(sha):
    """'ok', 'running', 'failed' or 'missing': the worst of the checks the release gate requires, on sha."""
    worst = "ok"
    for name in _gate().REQUIRED:
        checks = json.loads(run(["gh", "api", check_runs_path(sha, name)]))
        state = tests_passed(checks.get("check_runs", []), name)
        if state == "failed":
            return "failed"
        if state != "ok":
            worst = state
    return worst


def rollback(a):
    for tool in ("git", "gh", "makepkg"):
        if not shutil.which(tool):
            raise Stop("manca il programma '%s'" % tool)
    run(["gh", "auth", "status"])
    say("Cerco le versioni pubblicate")
    published = run(["gh", "api", "repos/%s/releases?per_page=50" % REPO, "--jq",
                     '.[] | select(.draft == false and .prerelease == false) | .tag_name']).split()
    bad, good, new = rollback_versions(published, a.back or "")
    say("Ritiro la %s: ripubblico il codice della %s come %s, a tutti subito" % (bad, good, new))
    if subprocess.run(["gh", "release", "view", "v" + new, "--repo", REPO], cwd=ROOT,
                      capture_output=True).returncode == 0:
        raise Stop("la versione %s è già pubblicata" % new)
    branch = "release/rollback-" + new
    tree = ROOT.parent / ("IKE-Browser-rollback-" + new)
    run(["git", "fetch", "-q", "--tags", "origin"])
    if run(["git", "ls-remote", "--heads", "origin", branch]):
        say("Il ramo %s c'è già: riprendo da lì" % branch)
        if not tree.is_dir():
            run(["git", "fetch", "-q", "origin", branch])
            run(["git", "worktree", "add", "-q", str(tree), "FETCH_HEAD"])
    else:
        if tree.exists():
            raise Stop("la cartella %s esiste già: spostala o cancellala" % tree)
        run(["git", "worktree", "add", "-q", "-b", branch, str(tree), "v" + good])
        rollback_files(tree, new, good, bad)
        run(["git", "-C", str(tree), "commit", "-q", "-am", "Rollback: %s with the code of %s (%s withdrawn)"
             % (new, good, bad)])
        run(["git", "-C", str(tree), "push", "-q", "origin", "HEAD:refs/heads/" + branch])
    sha = run(["git", "-C", str(tree), "rev-parse", "HEAD"])
    say("Faccio partire i test di GitHub sul ramo %s" % branch)
    if gate_state(sha) == "missing":
        for wf in ("tests.yml", "security.yml", "arch.yml"):
            run(["gh", "workflow", "run", wf, "--repo", REPO, "--ref", branch])
    say("Aspetto i test (di solito meno di un'ora; puoi lasciare il terminale aperto)")
    deadline = time.monotonic() + GATE_WAIT
    while True:
        state = gate_state(sha)
        if state == "ok":
            break
        if state == "failed":
            raise Stop("i test sono falliti sul ramo %s: la %s non si pubblica (guarda il ramo su GitHub)"
                       % (branch, new))
        if time.monotonic() > deadline:
            raise Stop("i test non sono finiti in tempo: rilancia lo stesso comando, riprende da dove era")
        time.sleep(60)
    version, pkgver, pkgrel = versions(tree)
    if version != new or pkgver != new:
        raise Stop("il ramo %s non porta la versione %s" % (branch, new))
    notes = release_notes((tree / "CHANGELOG.md").read_text("utf-8"), new)
    return build_sign_release(a, tree, new, pkgrel, sha, notes, urgent=True, latest=True)


if __name__ == "__main__":
    sys.exit(main())
