#!/usr/bin/env python3
"""Sign and publish an I.K.E. release with one command, on the owner's computer.

From a clone of the repository (the owner's is ~/IKE-Browser):

    python3 tools/publish.py              sign and publish what main holds
    python3 tools/publish.py --dry-run    everything except the GitHub release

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
7. the files of the I.K.E. Translation Engine that ike/resources/translate-catalog.json places in
   this release (the runtime without Intel MKL, the language models) are taken from the run of
   translate-engine.yml whose catalog is that one, each checked against its size and SHA-256;
8. the release is created on GitHub, its tag on that exact commit, with those files;
9. the published files are read back from GitHub: the signature, the version
   and the hash of the update must match, and every file of the translation engine is there.
"""

import argparse
import hashlib
import importlib.util
import json
import os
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
ENGINE_CATALOG = ROOT / "ike" / "resources" / "translate-catalog.json"
# the workflows that keep the translation engine's files as artifacts (translate-engine, translate-catalog):
# the first build, and AUTOMAT's candidates (tools/translate-update.py, 1.1.41)
ENGINE_WORKFLOWS = ("translate-engine.yml", "daily-maintenance.yml")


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


def package_name(version, pkgrel):
    return "ike-browser-%s-%s-x86_64.pkg.tar.zst" % (version, pkgrel)


def tidy(root=ROOT):
    """Nothing of a signature stays on the owner's computer (the owner's request of 2026-12-03: "non voglio
    che rimangano file nel mio PC che non mi servono"): makepkg's folders, the packages (the release keeps
    them on GitHub), the signed files and notes, the translation engine's files and the build's own Rust
    downloads, of this version and of every earlier one. Only what these tools make is touched."""
    for name in ("src", "pkg"):
        shutil.rmtree(root / name, ignore_errors=True)
    for package in root.glob("ike-browser-*.pkg.tar.zst"):
        package.unlink(missing_ok=True)
    dist = root / "dist"
    for pattern in ("release-*", "translate-engine-*", "build-*", "notes-*.md"):
        for path in dist.glob(pattern):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
    try:
        dist.rmdir()                     # only when nothing else is in it
    except OSError:
        pass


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


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def engine_items(catalog, tag):
    """{name: (sha256, size)} of the translation engine's files the catalog places in this release."""
    base = "https://github.com/%s/releases/download/%s/" % (REPO, tag)
    named = list(catalog.get("runtime", {}).values()) + [
        item for model in catalog.get("models", []) for item in model.get("files", [])]
    wanted = {}
    for item in named:
        if not item["url"].startswith(base):
            continue
        name = item["url"][len(base):]
        # a model serving several languages is named by each of their entries, always the same file
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or \
                wanted.get(name, (item["sha256"], item["size"])) != (item["sha256"], item["size"]):
            raise Stop("il catalogo del traduttore ha un nome di file non valido: %s" % name)
        wanted[name] = (item["sha256"], item["size"])
    return wanted


def check_engine_files(folder, wanted):
    """Every file the catalog names for this release, with its size and hash."""
    files = []
    for name, (sha256, size) in sorted(wanted.items()):
        path = folder / name
        if not path.is_file() or path.stat().st_size != size or digest(path) != sha256:
            raise Stop("il file del traduttore %s non è quello del catalogo" % name)
        files.append(path)
    return files


def check_engine_published(assets, wanted, tag=""):
    """The release's files (name: size, from GitHub) hold every file of the translation engine."""
    missing = sorted(name for name, (_, size) in wanted.items() if assets.get(name) != size)
    if missing:
        raise Stop("nella release %smancano file del traduttore: %s" % (tag + " " if tag else "", ", ".join(missing)))


def engine_older(catalog, tag):
    """{release: its files} of the other releases the catalog names (the files published before)."""
    urls = [i["url"] for i in catalog.get("runtime", {}).values()] + [
        f["url"] for m in catalog.get("models", []) for f in m.get("files", [])]
    prefix = "https://github.com/%s/releases/download/" % REPO
    tags = {u[len(prefix):].split("/", 1)[0] for u in urls if u.startswith(prefix)}
    return {other: engine_items(catalog, other) for other in sorted(tags) if other != tag}


def engine_useful(missing, theirs):
    """The files still missing that another run's catalog names with the same hash and size."""
    return sorted(name for name, item in missing.items() if theirs.get(name) == item)


# --- the steps ------------------------------------------------------------------

def engine_sources():
    """The runs of this repository (never a fork's) that kept the translation engine's files, newest first."""
    data = json.loads(run(["gh", "api", "repos/%s/actions/artifacts?name=translate-engine&per_page=100" % REPO]))
    out = []
    for art in data.get("artifacts", []):
        wr = art.get("workflow_run") or {}
        if art.get("expired") or not wr.get("id") or wr.get("head_repository_id") != wr.get("repository_id"):
            continue
        if wr["id"] not in out:
            out.append(wr["id"])
    return out


def engine_files(tag, work):
    """The translation engine's files of this release, gathered from the runs that built them (the first
    build, translate-engine.yml, and AUTOMAT's candidates, daily-maintenance.yml: only what changed is
    built, so the files of one release may come from several runs); each checked against the catalog of
    this commit. [] when the catalog places none in this release."""
    catalog = json.loads(ENGINE_CATALOG.read_text("utf-8"))
    wanted = engine_items(catalog, tag)
    if not wanted:
        return []
    shutil.rmtree(work, ignore_errors=True)
    files = work / "files"
    files.mkdir(parents=True)
    missing = dict(wanted)
    for run_id in engine_sources():
        if not missing:
            break
        info = json.loads(run(["gh", "api", "repos/%s/actions/runs/%d" % (REPO, run_id)]))
        if info.get("path", "").rsplit("/", 1)[-1] not in ENGINE_WORKFLOWS or info.get("event") == "pull_request":
            continue
        own = work / ("catalog-%d" % run_id)
        if subprocess.run(["gh", "run", "download", str(run_id), "--repo", REPO, "--name",
                           "translate-catalog", "--dir", str(own)], cwd=ROOT, capture_output=True).returncode:
            continue
        try:
            useful = engine_useful(missing, engine_items(json.loads((own / "translate-catalog.json").read_text("utf-8")),
                                                         tag))
        except (OSError, ValueError, Stop):
            continue
        if not useful:
            continue
        say("Scarico %d file del traduttore costruiti da GitHub (run %d)" % (len(useful), run_id))
        part = work / ("run-%d" % run_id)
        run(["gh", "run", "download", str(run_id), "--repo", REPO, "--name", "translate-engine", "--dir", str(part)])
        for name in useful:
            path = part / name
            if path.is_file() and path.stat().st_size == wanted[name][1] and digest(path) == wanted[name][0]:
                shutil.move(str(path), str(files / name))
                missing.pop(name)
        shutil.rmtree(part, ignore_errors=True)
    if missing:
        raise Stop("non trovo su GitHub %d file del traduttore di questo catalogo (%s): forse sono scaduti "
                   "(90 giorni), serve una nuova costruzione" % (len(missing), ", ".join(sorted(missing)[:5])))
    return check_engine_files(files, wanted)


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
    a = ap.parse_args(argv)
    try:
        return publish(a)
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

    say("Preparo i file del traduttore di questa versione")
    engine_work = ROOT / "dist" / ("translate-engine-" + version)
    # the translation engine's files only pass through this computer: gone once published or stopped
    try:
        translator = engine_files(tag, engine_work)
        catalog = json.loads(ENGINE_CATALOG.read_text("utf-8"))
        wanted = engine_items(catalog, tag)
        # the files the catalog keeps from earlier versions must be on their releases: a catalog naming a
        # file that is nowhere would reach every user (a candidate built for a version published without it)
        for other, items in engine_older(catalog, tag).items():
            found = subprocess.run(["gh", "api", "repos/%s/releases/tags/%s" % (REPO, other)], cwd=ROOT,
                                   capture_output=True, text=True)
            if found.returncode:
                raise Stop("il catalogo del traduttore nomina file della release %s, che su GitHub non c'è: "
                           "serve una nuova costruzione del traduttore" % other)
            release = json.loads(found.stdout)
            check_engine_published({x["name"]: x["size"] for x in release.get("assets", [])}, items, other)

        say("Costruisco il pacchetto (makepkg -Csf)")
        # the Rust crates the build downloads go to a folder of this signature, removed with it (not to
        # ~/.cargo, where they would stay)
        build = subprocess.run(["makepkg", "-Csf"], cwd=ROOT, check=False,
                               env={**os.environ, "CARGO_HOME": str(ROOT / "dist" / ("build-" + version) / "cargo")})
        if build.returncode:
            raise Stop("makepkg -Csf non è riuscito")
        pkg = ROOT / package_name(version, pkgrel)
        if not pkg.is_file():
            raise Stop("makepkg non ha prodotto %s" % pkg.name)

        # the engine just built goes inside the signed update: every user gets it
        # by the self-update, without a new package (1.1.12)
        engine = ROOT / "pkg" / "ike-browser" / "usr" / "lib" / "ike-browser" / "vendor" / "adblock"
        if not (engine / "ike_adblock.abi3.so").is_file():
            raise Stop("makepkg non ha lasciato il motore dell'ad blocker in %s" % engine)

        say("Firmo gli aggiornamenti: ti chiedo la passphrase della chiave")
        cmd = [sys.executable, str(ROOT / "tools" / "make-release.py"), "--engine", str(engine)]
        if a.key:
            cmd += ["--key", a.key]
        if getattr(a, "urgente", False):
            cmd += ["--rollout-hours", "0"]
        # its own advice on publishing by hand is not shown: this command does it;
        # the passphrase is asked on the terminal (stderr), so it still shows
        signed = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, text=True, check=False)
        if signed.returncode:
            raise Stop("la firma non è riuscita: passphrase sbagliata, o la chiave non è quella di I.K.E.")
        out = ROOT / "dist" / ("release-" + version)
        assets = sorted(p for p in out.iterdir() if p.is_file())
        if not any(p.name == "stable.json.sig" for p in assets):
            raise Stop("make-release.py non ha scritto i file firmati in %s" % out)
        notes_file = out.parent / ("notes-%s.md" % version)
        notes_file.write_text(notes, "utf-8")

        if a.dry_run:
            say("Prova finita (--dry-run): tutto pronto, NIENTE pubblicato. Verrebbero pubblicati:")
            for p in assets + [pkg]:
                print("    " + p.name)
            if translator:
                print("    e %d file del traduttore (%.0f MB)" % (len(translator),
                                                              sum(p.stat().st_size for p in translator) / 1e6))
            return 0

        say("Pubblico la release %s su GitHub" % tag)
        run(["gh", "release", "create", tag, *map(str, assets), str(pkg), *map(str, translator), "--repo", REPO,
             "--target", sha, "--title", "I.K.E. %s" % version, "--notes-file", str(notes_file)],
            capture=False)

        say("Verifico quello che GitHub offre agli utenti")
        mr = load_make_release()
        pubkey = json.loads((ROOT / "data" / "update.json").read_text("utf-8"))["pubkey"]
        base = "https://github.com/%s/releases/latest/download/" % REPO
        for i in range(6):
            manifest_raw = fetch(base + "stable.json")
            if json.loads(manifest_raw).get("version") == version or i == 5:
                break
            time.sleep(10)
        signature = fetch(base + "stable.json.sig").decode("ascii")
        payload = fetch(base + json.loads(manifest_raw)["payload"])
        check_published(manifest_raw, signature, payload, version, pubkey, mr.verify)
        if wanted:
            release = json.loads(run(["gh", "api", "repos/%s/releases/tags/%s" % (REPO, tag)]))
            check_engine_published({a["name"]: a["size"] for a in release.get("assets", [])}, wanted)

        say("Fatto: I.K.E. %s è pubblicata e verificata." % version)
        print("    Sul tuo PC non resta niente di questa firma. I.K.E. si aggiorna da sola; per installare\n"
              "    il pacchetto a mano:\n    sudo pacman -U https://github.com/%s/releases/download/%s/%s"
              % (REPO, tag, pkg.name))
        return 0
    finally:
        shutil.rmtree(engine_work, ignore_errors=True)
        tidy()


if __name__ == "__main__":
    sys.exit(main())
