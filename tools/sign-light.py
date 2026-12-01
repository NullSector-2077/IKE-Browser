#!/usr/bin/env python3
"""The traffic light of the signing notice (the owner's security plan, point 1, 2026-11-30).

The owner is not a programmer and cannot judge a diff, so the notice decides for them, in plain
Italian, from programs, never from an AI. It compares main with the last published release:

- 🔴 red, "do not sign": a program found
  - a new host in what I.K.E. ships (an address in its code, its page scripts, its start, its package);
  - a new download from outside (a new component in components.json or a new place one comes from, a
    new address in the package recipe, a new Rust library or one from a git repository);
  - key, password or signing code touched (SIGNING below);
- 🟡 yellow: reserved files (tier B of tools/fix-guard.py, and the package recipe or the minimum
  system beyond the version number), each with its pull request, who asked and when; a comparison
  that could not be made;
- 🟢 green: nothing of the above.

The rule for signing (ROADMAP.md, "The signing's security plan"): a red, or a yellow the owner does
not remember asking for, means do not sign. A weaker protection is not measured again here: every
pull request already passed "Nothing gets worse" against main before it merged (the owner chose the
light without a second, heavy measure, 2026-12-01), and what it accepted by evidence is listed in the
notice (tools/release-notice.py).

    sign-light.py --repo-dir DIR --base TAG [--head REV] [--json OUT]
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

RED, YELLOW, GREEN = "red", "yellow", "green"
DOT = {RED: "🔴", YELLOW: "🟡", GREEN: "🟢"}
# key, password or signing code: touched means red, whoever touched it
SIGNING = {
    "data/update.json": "la chiave pubblica e l'indirizzo degli aggiornamenti",
    "ike/updater.py": "il controllo della firma degli aggiornamenti",
    "ike_boot.py": "la scelta dell'aggiornamento firmato all'avvio",
    "ike/extensions.py": "il controllo della firma delle estensioni",
    "ike/passwords.py": "le password salvate",
    "ike/vaultlock.py": "il blocco delle password salvate",
    "tools/publish.py": "il programma che firma e pubblica",
    "tools/make-release.py": "il programma che firma i pacchetti",
    "tools/release-gate.py": "la regola che dice quando si può firmare",
}
KEY_FILE = re.compile(r"\.(pem|key|pub|sig|minisig|asc|gpg)$", re.I)
# what I.K.E. ships and runs: its own code, page scripts and pages, start, launcher, package
SHIPPED = re.compile(r"^(ike/.*\.(py|js|html|css)|ike_boot\.py|launcher/.*|data/[^/]+\.(json|desktop)|PKGBUILD"
                     r"|ike-browser\.install|components\.json)$")
URL_HOST = re.compile(r"\b(?:https?|wss?|ftp|git\+https?|git)://([A-Za-z0-9.-]+)", re.I)
NOT_REMOTE = re.compile(r"^(localhost|127\.\d+\.\d+\.\d+|0\.0\.0\.0|(.*\.)?(example\.(com|org|net)|invalid|test|"
                        r"local|localhost))$", re.I)
# the lines of the package recipe and of the version file that every release changes
ROUTINE = {"PKGBUILD": re.compile(r"^(pkgver|pkgrel|sha256sums|b2sums|md5sums)=|^\s*'[0-9a-f]{32,}'\)?$"),
           "ike/__init__.py": re.compile(r"^__version__ = ")}
MAX_SHOWN = 12


def _tool(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo, *args):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    if out.returncode:
        raise RuntimeError("git %s: %s" % (" ".join(args[:2]), out.stderr.strip()[:200]))
    return out.stdout


def finding(level, text, files=()):
    return {"level": level, "text": text, "files": sorted(files)}


def hosts(text):
    return {h.lower().rstrip(".") for h in URL_HOST.findall(text or "") if "." in h and not NOT_REMOTE.match(h)}


def added_lines(repo, base, head, path):
    diff = git(repo, "diff", "-U0", base, head, "--", path)
    return [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]


def changed_lines(repo, base, head, path):
    diff = git(repo, "diff", "-U0", base, head, "--", path)
    return [ln[1:] for ln in diff.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


def show(repo, rev, path):
    try:
        return git(repo, "show", "%s:%s" % (rev, path))
    except RuntimeError:
        return ""


def pull_requests(repo, base, head, path):
    """The pull requests whose merge brought a change of this file (from git's merge commits)."""
    try:
        log = git(repo, "log", "--first-parent", "--merges", "--format=%s", "%s..%s" % (base, head), "--", path)
    except RuntimeError:
        return []
    return sorted({int(m.group(1)) for m in re.finditer(r"^Merge pull request #(\d+)", log, re.M)})


def static_findings(repo, base, head="HEAD"):
    """What git alone shows between the last published release and main."""
    out = []
    changed = [p for p in git(repo, "diff", "--name-only", base, head).splitlines() if p]
    # key, password or signing code
    touched = sorted(p for p in changed if p in SIGNING or KEY_FILE.search(p))
    for p in touched:
        prs = pull_requests(repo, base, head, p)
        out.append(finding(RED, "Toccato `%s`: %s%s." % (
            p, SIGNING.get(p, "un file di chiave"), " (PR %s)" % ", ".join("#%d" % n for n in prs) if prs else ""),
            [p]))
    # a new host in what I.K.E. ships
    shipped_base = [p for p in git(repo, "ls-tree", "-r", "--name-only", base).splitlines() if SHIPPED.match(p)]
    known = set()
    for p in shipped_base:
        known |= hosts(show(repo, base, p))
    new = {}
    for p in changed:
        if SHIPPED.match(p):
            for h in hosts("\n".join(added_lines(repo, base, head, p))) - known:
                new.setdefault(h, set()).add(p)
    for h in sorted(new):
        out.append(finding(RED, "Un indirizzo nuovo in quello che I.K.E. installa: **%s** (in %s)." % (
            h, ", ".join("`%s`" % p for p in sorted(new[h]))), new[h]))
    # a new download from outside: components and where they come from
    if "components.json" in changed:
        try:
            old = (json.loads(show(repo, base, "components.json") or "{}").get("components") or {})
            now = (json.loads(show(repo, head, "components.json") or "{}").get("components") or {})
        except ValueError:
            old, now = {}, None
        if now is None:
            out.append(finding(YELLOW, "`components.json` non si legge: i componenti nuovi non sono controllati.",
                               ["components.json"]))
        else:
            for cid in sorted(now):
                was, entry = old.get(cid), now[cid]
                if was is None:
                    out.append(finding(RED, "Un componente nuovo scaricato da fuori: **%s** (%s)." % (
                        cid, ", ".join(sorted(hosts(json.dumps(entry)))) or "da dove non è scritto"),
                        ["components.json"]))
                elif (was.get("upstream"), [d.get("url") for d in was.get("download") or []]) != \
                        (entry.get("upstream"), [d.get("url") for d in entry.get("download") or []]):
                    out.append(finding(RED, "Il componente **%s** ora viene da un posto diverso." % cid,
                                       ["components.json"]))
    if "PKGBUILD" in changed and any("://" in ln for ln in added_lines(repo, base, head, "PKGBUILD")):
        out.append(finding(RED, "La ricetta del pacchetto (`PKGBUILD`) ha un indirizzo nuovo o cambiato: può "
                                "scaricare qualcosa da fuori.", ["PKGBUILD"]))
    lock = "ike-adblock/Cargo.lock"
    if lock in changed:
        names = lambda text: set(re.findall(r'^name = "([^"]+)"', text, re.M))   # noqa: E731
        fresh = sorted(names(show(repo, head, lock)) - names(show(repo, base, lock)))
        if fresh:
            out.append(finding(RED, "Librerie Rust nuove nel motore AdBlock (scaricate da crates.io): %s." % ", ".join(
                "**%s**" % n for n in fresh[:MAX_SHOWN]), [lock]))
        if any(ln.startswith('source = "git+') for ln in added_lines(repo, base, head, lock)):
            out.append(finding(RED, "Una libreria Rust presa da un repository git invece che da crates.io.", [lock]))
    # the package recipe and the minimum system beyond the version number: reserved, the owner's to know
    for p, routine in ROUTINE.items():
        if p in changed:
            other = [ln for ln in changed_lines(repo, base, head, p) if ln.strip() and not ln.lstrip().startswith(
                "#") and not routine.search(ln)]
            if other:
                prs = pull_requests(repo, base, head, p)
                out.append(finding(YELLOW, "`%s` cambiato oltre al numero di versione%s." % (
                    p, " (PR %s)" % ", ".join("#%d" % n for n in prs) if prs else ""), [p]))
    return out


def change_findings(changes):
    """The reserved files of each merged pull request (tools/release-notice.py change_of), with who asked."""
    out = []
    for c in changes or ():
        files = c.get("tier_b") or []
        if not files:
            continue
        asked = c.get("asked") or "non scritto nella PR"
        when = (c.get("merged_at") or "")[:10] or "?"
        out.append(finding(YELLOW, "**#%d** %s. File riservati: %s. Chi l'ha chiesta: %s (aperta da %s, unita il %s)." % (
            c["n"], c.get("title") or "", ", ".join("`%s`" % f for f in files[:8]), asked,
            c.get("opened_by") or "?", when), files))
    return out


def light(findings):
    levels = {f["level"] for f in findings}
    return RED if RED in levels else YELLOW if YELLOW in levels else GREEN


def _caps(text):
    return re.sub(r"[`*]", "", text).upper()


def title(version, findings, ready="LA RELEASE E' PRONTA DA FIRMARE"):
    """The notice's title, which is the mail's subject."""
    lit = light(findings)
    if lit == RED:
        first = next(f for f in findings if f["level"] == RED)["text"]
        reds = sum(1 for f in findings if f["level"] == RED)
        more = " (E ALTRI %d)" % (reds - 1) if reds > 1 else ""
        return ("%s NON FIRMARE LA %s: %s%s" % (DOT[RED], version, _caps(first).rstrip("."), more))[:200]
    if lit == YELLOW:
        return "%s %s: I.K.E. %s (GUARDA LE MODIFICHE RISERVATE)" % (DOT[YELLOW], ready, version)
    return "%s %s: I.K.E. %s" % (DOT[GREEN], ready, version)


RULE = ("La regola per firmare: 🔴 rosso, oppure 🟡 giallo con una modifica che non ricordi di aver chiesto, vuol "
        "dire **non firmare**. Il semaforo lo decidono dei programmi, mai un'AI.")


def banner(findings):
    """The notice's first lines: GitHub's red Caution box for a red, a Warning box for a yellow."""
    lit = light(findings)
    reds = [f for f in findings if f["level"] == RED]
    yellows = [f for f in findings if f["level"] == YELLOW]
    out = []
    if lit == RED:
        out += ["> [!CAUTION]", "> **🔴 NON FIRMARE.** Un programma ha trovato qualcosa che può mettere in pericolo chi "
                "usa I.K.E.:", ">"]
        out += ["> - %s" % f["text"] for f in reds[:MAX_SHOWN]]
        out += [">", "> Chiedi a Claude di controllare. Firma solo se Claude ti spiega che cos'è e tu ricordi di "
                "averlo chiesto."]
    elif lit == YELLOW:
        out += ["> [!WARNING]", "> **🟡 Guarda prima queste modifiche.** Firma solo se ricordi di averle chieste:",
                ">"]
        out += ["> - %s" % f["text"] for f in yellows[:MAX_SHOWN]]
    else:
        out += ["> [!TIP]", "> **🟢 Firma tranquilla.** Nessun programma ha trovato file riservati, indirizzi o download "
                "nuovi, o codice di firma, chiavi o password toccati."]
    if lit == RED and yellows:
        out += ["", "🟡 Anche da guardare:", ""] + ["- %s" % f["text"] for f in yellows[:MAX_SHOWN]]
    out += ["", RULE, ""]
    return out


def decide(repo_dir, base, head="HEAD", changes=()):
    """Every finding; a part that cannot be read is a yellow, never a green."""
    found = []
    if not base:
        found.append(finding(YELLOW, "L'ultima versione pubblicata non si legge: il confronto con il codice non è "
                                     "stato fatto."))
    else:
        try:
            found += static_findings(repo_dir, base, head)
        except RuntimeError as e:
            found.append(finding(YELLOW, "Il confronto del codice con %s non è stato fatto (%s)." % (base, str(e)[:120])))
    found += change_findings(changes)
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo-dir", default=".")
    ap.add_argument("--base", required=True, help="the last published release's tag")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--version", default="?")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    found = decide(a.repo_dir, a.base, a.head)
    result = {"light": light(found), "title": title(a.version, found), "findings": found}
    if a.json:
        Path(a.json).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
