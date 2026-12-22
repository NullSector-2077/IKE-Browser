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
   then each reserved part's repair that is ready (tools/automat-rules.py rule 11: every check
   green, two AI reviewers approved it) is shown with its diff and merged into main only when the
   owner answers yes, at exactly the commit shown (a workflow's repair, kept as data on its branch
   so that nothing of it runs before, first put in its file's place by the owner's own gh login);
   a no leaves it open, and GitHub not answering never stops the signature (reserved_repairs);
4. the package is built (`makepkg -Csf`) and nothing of this computer stays in it or in what is signed
   after it: no folder of the build, no list of what is installed here (tools/build-traces.py);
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
import base64
import difflib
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


def run(cmd, capture=True, check=True, cwd=ROOT, stdin=None):
    out = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True, check=False, input=stdin)
    if check and out.returncode:
        detail = (out.stderr or out.stdout or "").strip() if capture else ""
        raise Stop("%s non è riuscito%s" % (" ".join(cmd[:3]), (":\n" + detail[-800:]) if detail else ""))
    return out.stdout.strip() if capture else ""


def say(text):
    print("\033[1;36m==>\033[0m " + text, flush=True)


def _tool(name):
    """A tool next to this one (tools/<name>.py), loaded by its path."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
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
    return _tool("release-gate")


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


def check_tests(sha):
    """The tests, the security tests with the sandbox on (review 2 of 1.1.19, H3), since 2026-11-29 Arch Linux and
    since 2026-12-07 RustSec's advisories (tools/release-gate.py, the release notice's rule too) passed on this commit, or Stop. Each asked by its name: a
    commit of main carries more than 100 checks, and the first page of all of them may not hold "tests" at all
    (1.1.23: "not started" although it passed); the last finished run of each counts."""
    what_of = {CHECK_NAME: "i test", "sandbox": "i test di sicurezza (sandbox)",
               "rust-advisories": "i controlli delle vulnerabilità note (RustSec)", "Arch Linux": "i test su Arch Linux"}
    for name in _gate().REQUIRED:
        what = what_of.get(name, "il controllo \"%s\"" % name)
        checks = json.loads(run(["gh", "api", check_runs_path(sha, name)]))
        state = tests_passed(checks.get("check_runs", []), name)
        if state != "ok":
            raise Stop({"missing": "%s non sono ancora partiti su questo commit" % what,
                        "running": "%s sono ancora in corso: riprova quando finiscono" % what,
                        "failed": "%s sono falliti su questo commit" % what}[state])


YES = ("s", "si", "sì", "y", "yes")


def reserved_repairs(dry_run, ask=input):
    """Rule 11 of tools/automat-rules.py (the owner, 2026-12-07: nothing of AUTOMAT waits for a person but the
    signature): each reserved part's repair that is ready (tools/automerge.py reserved_ready, read with the owner's
    own gh login) is shown, its diffstat and its whole diff, and merged into main through GitHub's API only on the
    owner's yes, at exactly the commit shown; a no leaves it open. None ready: nothing is said. Nothing here stops the
    signature: what GitHub does not answer is said and the signing goes on. Returns the numbers merged."""
    try:
        ready = _tool("automerge").reserved_ready(REPO, read=lambda path: json.loads(run(["gh", "api", path])))
    except Exception as e:                       # the signature never waits for it
        say("Riparazioni riservate pronte: non lette (%s); firmo lo stesso" % str(e)[:200])
        return []
    merged = []
    for r in ready:
        say("⚠ UN'AI HA CAMBIATO %s RISERVATO: #%d ASPETTA IL TUO SÌ (%s)" % (
            "UN WORKFLOW" if r["part"].startswith(".github/") else "UNO STRUMENTO", r["n"], r["part"]))
        print("    Perché AUTOMAT ha trovato l'errore lì: %s\n    Revisori: %s\n    Modifiche: %s\n" % (
            r["why"], r["reviews"], r["diffstat"]))
        try:
            text = _proposal(r)
            print(_shown(r, text))
            yes = ask("Approvi e unisci #%d in main? [s/N] " % r["n"]).strip().lower() in YES
        except (Stop, EOFError, KeyError, ValueError) as e:
            say("#%d: differenze o risposta non lette (%s); resta aperta" % (r["n"], str(e)[:200]))
            continue
        if not yes or dry_run:
            say("#%d resta aperta%s" % (r["n"], " (prova a vuoto: niente unito)" if yes else ""))
            continue
        if _merge_reserved(r, text):
            merged.append(r["n"])
            say("#%d unita in main" % r["n"])
    return merged


def _proposal(r):
    """Rule 11: the new content of a reserved workflow or action, kept as data on its branch (tools/automat-rules.py
    reserved_proposal), read at exactly the commit shown; None for a tool, repaired in place."""
    if not r.get("data"):
        return None
    got = json.loads(run(["gh", "api", "repos/%s/contents/%s?ref=%s" % (REPO, r["data"], r["sha"])]))
    return base64.b64decode(got["content"]).decode("utf-8")


def _shown(r, text):
    """What the owner reads before answering: the pull request's diff, or a proposal as the change of its file."""
    if text is None:
        return run(["gh", "pr", "diff", str(r["n"]), "--repo", REPO])
    old = (ROOT / r["part"]).read_text("utf-8")
    return "".join(difflib.unified_diff(old.splitlines(True), text.splitlines(True), "a/" + r["part"],
                                        "b/" + r["part"]))


def _github(method, path, body):
    return json.loads(run(["gh", "api", "-X", method, path, "--input", "-"], stdin=json.dumps(body)) or "{}")


def _put_in_place(r, text):
    """The owner's yes on a reserved workflow's repair: one commit on exactly the commit shown, with the owner's own
    gh login (GitHub asks it for the workflow scope), that puts the proposal in its file's place and removes the
    proposal; the branch moves to it only if it is still where it was shown. Returns that commit."""
    tree = json.loads(run(["gh", "api", "repos/%s/git/commits/%s" % (REPO, r["sha"])]))["tree"]["sha"]
    tree = _github("POST", "repos/%s/git/trees" % REPO, {"base_tree": tree, "tree": [
        {"path": r["part"], "mode": "100644", "type": "blob", "content": text},
        {"path": r["data"], "mode": "100644", "type": "blob", "sha": None}]})["sha"]
    commit = _github("POST", "repos/%s/git/commits" % REPO, {"tree": tree, "parents": [r["sha"]], "message":
                     "%s approved while signing (tools/automat-rules.py rule 11)" % r["part"]})["sha"]
    _github("PATCH", "repos/%s/git/refs/heads/%s" % (REPO, r["ref"]), {"sha": commit, "force": False})
    return commit


def _merge_reserved(r, text):
    """Merges a reserved repair the owner approved, pinned to the commit shown (or to the one that put its proposal
    in place); anything refused is said, the branch put back as it was shown, and the signing goes on."""
    sha = r["sha"]
    try:
        if r.get("draft"):
            run(["gh", "pr", "ready", str(r["n"]), "--repo", REPO])
        if text is not None:
            sha = _put_in_place(r, text)
        run(["gh", "api", "-X", "PUT", "repos/%s/pulls/%d/merge" % (REPO, r["n"]), "-f", "merge_method=merge",
             "-f", "sha=" + sha, "-f", "commit_title=Merge pull request #%d: %s (approved while signing)"
             % (r["n"], r["title"][:120])])
        return True
    except (Stop, KeyError, ValueError) as e:
        say("#%d non unita (%s%s): resta aperta; firmo lo stesso" % (r["n"], str(e)[:200], "; per un workflow "
            "serve il permesso: gh auth refresh -s workflow" if text is not None else ""))
    if sha != r["sha"]:
        try:
            _github("PATCH", "repos/%s/git/refs/heads/%s" % (REPO, r["ref"]), {"sha": r["sha"], "force": True})
        except (Stop, ValueError) as e:
            say("#%d: ramo non rimesso com'era (%s)" % (r["n"], str(e)[:200]))
    return False


# what a finding of tools/build-traces.py is, in the owner's words
TRACES = {"folder": "contiene il percorso di una cartella di questo computer",
          "buildinfo": "è l'elenco che makepkg fa delle cartelle e dei programmi installati su questo computer",
          "packager": "porta il nome di chi ha fatto il pacchetto",
          "owner": "risulta di un utente di questo computer"}


def no_traces(files):
    """Stops when a file about to be published holds something of this computer (the owner's order of
    2026-12-01; tools/build-traces.py): a folder of the home or of the clone, makepkg's own list, a name."""
    try:
        found = _tool("build-traces").traces(files, [Path.home(), ROOT])
    except Exception as e:                       # a file that cannot be read is not published either
        raise Stop("non riesco a leggere quello che sto per pubblicare (%s)" % e)
    if found:
        raise Stop("in quello che sto per pubblicare resta qualcosa di questo computer:\n%s\n"
                   "    Non pubblico niente. Non è un errore tuo: dillo a Claude, con queste righe."
                   % "\n".join("    %s: %s" % (" → ".join(filter(None, (name, member))), TRACES[what])
                               for name, member, what, _ in found))


def build_package(version, pkgrel):
    """The package of this version, built by makepkg and with nothing of this computer left in it, and the
    folder of the AdBlock engine it built: it goes inside the signed update, so every user gets it by the
    self-update, without a new package (1.1.12)."""
    say("Costruisco il pacchetto (makepkg -Csf)")
    traces = _tool("build-traces")
    # the Rust crates the build downloads go to a folder of this signature, removed with it (not to
    # ~/.cargo, where they would stay); the package names nobody as its packager, whatever makepkg.conf says
    build = subprocess.run(["makepkg", "-Csf"], cwd=ROOT, check=False,
                           env={**os.environ, "CARGO_HOME": str(ROOT / "dist" / ("build-" + version) / "cargo"),
                                "PACKAGER": traces.PACKAGER})
    if build.returncode:
        raise Stop("makepkg -Csf non è riuscito")
    pkg = ROOT / package_name(version, pkgrel)
    if not pkg.is_file():
        raise Stop("makepkg non ha prodotto %s" % pkg.name)
    engine = ROOT / "pkg" / "ike-browser" / "usr" / "lib" / "ike-browser" / "vendor" / "adblock"
    if not (engine / "ike_adblock.abi3.so").is_file():
        raise Stop("makepkg non ha lasciato il motore dell'ad blocker in %s" % engine)
    try:
        traces.neutral_package(pkg)
    except Exception as e:                       # zstd not there, a package that cannot be read: said plainly
        raise Stop("non riesco a togliere dal pacchetto l'elenco che makepkg vi scrive (%s)" % e)
    no_traces([pkg])
    return pkg, engine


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
    check_tests(sha)
    reserved_repairs(a.dry_run)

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

        pkg, engine = build_package(version, pkgrel)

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
        no_traces(assets)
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
        mr = _tool("make-release")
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
