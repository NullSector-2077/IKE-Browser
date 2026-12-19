#!/usr/bin/env python3
"""The signing notice: what the owner's signature covers, in plain Italian (no AI here).

Since 2026-11-22 the only human step of the maintenance is the owner's signature
(``python3 tools/publish.py`` on the owner's computer), so the notice release-ready.yml opens (GitHub
mails it) must let the owner judge before signing. For the version in main that is not published
yet it lists every change merged since the last published version, and before them the repairs that wait for
this very signature:

00. first of all, the **reserved parts' repairs ready** (tools/automat-rules.py rule 11; the owner, 2026-12-07): an
   AI repaired a tool of OWN_NEVER or a workflow of WORKFLOW_NEVER where AUTOMAT found the error twice, every check
   passed and two reviewers of other providers approved it, and it never merges by itself: each with its number, the
   file, why AUTOMAT found the error there, the reviewers' verdicts and a short diffstat (tools/automerge.py
   reserved_ready); tools/publish.py shows each one and asks before signing;
0. before everything else, the **tests an AI adapted to an update** (tools/automat-rules.py rule 6; the owner,
   2026-12-05) **or to GitHub's machines** (rule 9, 2026-12-07): the tests the simple chain's commits name, with
   the reviewer's verdict and the diff link;
1. first, clearly marked, the changes merged by themselves that touch **reserved files** (tier B of
   tools/fix-guard.py: the workflows, the tools, the sandbox and start, the signing and update
   channel, the package): the automation's own deterministic tools change them (a pin of the
   workflows, a builder re-anchored under tools/builder-anchor.py) and, since 2026-12-05, an AI that
   repaired one of AUTOMAT's own tools (tools/automat-rules.py rule 7: marked, with its reviewer) and,
   since 2026-12-07, an AI that repaired "Nothing gets worse" after the weekly fingerprinting proof found it
   blind (rule 8: marked on its own) and an AI that repaired a workflow's own step (rule 10: first of all, marked
   on its own), each with its diff link;
2. each **change an AI wrote on protected code** (tier A): its files, a one-line summary, the AI
   reviewer with its verdict, and the result of "Nothing gets worse" (no-regression) on the merged commit;
3. the other changes merged by themselves (updates, fixes of ordinary code) and the pull requests
   merged by a person's order, one line each;
4. the updates that are **still being retried** (the maintenance ledger's "retrying" and "blocked"
   entries, the open pull requests of the automation): nothing the owner must do, but what this
   version does not contain yet; first, in bold, the work that asked no AI at all for two days or more
   in a row (the watchdog, tools/ai-quota.py stuck_text: "niente deve rimanere indietro");
5. the **free quota of each AI provider** (part 2 of AUTOMAT, tools/ai-quota.py): what was used today
   and in the last days, and which providers said their quota is over (until their reset).

Above the command, since 2026-12-07 (the owner: "voglio avvisi chiari scritti in stampatello quando le ai cambiano i
workflow"), one warning in capitals names each kind of change an AI made there (a workflow, one of AUTOMAT's tools,
"Nothing gets worse", a test adapted, protected code, a reserved repair waiting) with its pull requests (ai_banner);
the sections of those changes have capital titles and each such change says its kind in capitals (ai_kind).

Above all of it, since 2026-11-30 (the owner's security plan, point 1), the **traffic light** of
tools/sign-light.py: 🔴 do not sign (in the title too, in capitals), 🟡 reserved files with who asked
and when, 🟢 sign without worry; decided by programs against the last published release, never by an
AI (--repo-dir, --title-out).

GET calls only. What cannot be read is said as "non letto", never left out or guessed. An AUTOMAT drill
(tools/automat-drill.py) is never listed: it never merges, and it is no update being retried.

    release-notice.py --repo OWNER/NAME --version X.Y.Z --owner LOGIN --out FILE
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

SELF = "(merged by itself"
MERGE = re.compile(r"^Merge pull request #(\d+)")
# the clone when it is not there, main up to date, then the one command that signs and publishes
# (docs/UPDATES.md). In bash -c, so it is the same in fish (CachyOS's shell) as in bash.
STEPS = ("[ -d ~/IKE-Browser/.git ] || git clone https://github.com/NullSector-2077/IKE-Browser.git ~/IKE-Browser; "
         "cd ~/IKE-Browser && git checkout main && git pull --ff-only && python3 tools/publish.py")
COMMAND = "bash -c '%s'" % STEPS
READY = "LA RELEASE E' PRONTA DA FIRMARE"          # the owner's words: the notice's title and first line
VERSION_FILES = ("ike/__init__.py", "PKGBUILD", "README.md", "CHANGELOG.md")
MAX_LISTED = 40
ASKED = re.compile(r"^\s*(?:\*\*)?(?:Chiesto da|Chiesta da|Requested by|Asked by)(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+)$",
                   re.I | re.M)


def _tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gh_api(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if out.returncode:
        raise RuntimeError("gh api %s: %s" % (path, out.stderr.strip()[:200]))
    return json.loads(out.stdout or "null")


def plain(text, limit=200):
    """One line of someone's words, safe in the notice: no mention, no link syntax, no code."""
    text = re.sub(r"\s+", " ", str(text or "")).replace("`", "'").replace("@", "@​")
    return re.sub(r"[\[\]<>]", "", text)[:limit].strip()


def change_of(repo, number, api, tools):
    """What one merged pull request was: {"n", "title", "self", "ai", "tier_a", "tier_b", "files",
    "reviews", "no_regression", "summary"}; unread parts are None."""
    fg, rv, am = tools
    out = {"n": number, "title": "", "ai": False, "tier_a": [], "tier_b": [], "files": None, "reviews": None,
           "no_regression": None, "summary": "", "author": "", "evidence": [], "opened_by": "", "adapted": [],
           "merged_at": "", "asked": ""}
    try:
        pr = api("repos/%s/pulls/%d" % (repo, number))
        commits = api("repos/%s/pulls/%d/commits?per_page=100" % (repo, number))
        files = api("repos/%s/pulls/%d/files?per_page=100" % (repo, number))
    except (RuntimeError, ValueError):
        return out
    sha = (pr.get("head") or {}).get("sha", "")
    out["title"] = plain(pr.get("title"))
    # who asked and when (the traffic light's yellow, tools/sign-light.py): a line "Chiesto da: ..." of the
    # pull request's description, the one who opened it, the day it was merged
    out["opened_by"] = plain((pr.get("user") or {}).get("login"), 40)
    out["merged_at"] = plain(pr.get("merged_at"), 25)
    asked = ASKED.search(pr.get("body") or "")
    out["asked"] = plain(asked.group(1), 160) if asked else ""
    out["drill"] = _tool("automat-drill").is_drill_pr(pr, files)
    names = [f.get("filename", "") for f in files if f.get("filename") not in VERSION_FILES]
    out["files"] = names
    ai = [c for c in commits if rv.AUTOFIX_COMMIT.match((c.get("commit") or {}).get("message") or "")]
    out["ai"] = bool(ai)
    out["tier_b"] = sorted(n for n in names if fg.tier(n) == "B" and not n.startswith(("licenses/", "tests/data/"))
                           and n not in ("docs/THIRD-PARTY.md",) and not n.startswith("ike/resources/")
                           and not n.startswith(("ike-adblock/", "vendor/")))
    out["tier_a"] = sorted(n for n in names if fg.tier(n) == "A") if ai else []
    said = set().union(*(_tool("automat-rules").adapted_in((c.get("commit") or {}).get("message")) for c in ai))
    out["adapted"] = sorted(said & set(names))
    out["author"] = rv.authors(commits)[0]
    out["evidence"] = evidence_of(repo, sha, api)
    for line in "\n".join(f.get("patch") or "" for f in files if f.get("filename") == "CHANGELOG.md").split("\n"):
        if line.startswith("+- "):
            out["summary"] = plain(line[3:], 240)
            break
    if ai:
        try:
            out["reviews"] = rv.result_in(api("repos/%s/issues/%d/comments?per_page=100" % (repo, number)), sha)
        except (RuntimeError, ValueError):
            out["reviews"] = None
        try:
            led = _tool("maintenance-ledger")
            runs = {"tests.yml": led.run_info(repo, "tests.yml", led.gh_api, sha=sha)}
            out["no_regression"] = am.no_regression({"runs": runs})[0]
        except Exception:
            out["no_regression"] = None
    return out


EVIDENCE_TITLE = "Nothing gets worse: passed by evidence"      # tools/no-regression.py, the run's notice
# the jobs of tests.yml that run "Nothing gets worse" (since the shards of 2026-11-24: "tests checks")
EVIDENCE_JOBS = ("tests", "tests checks")


def evidence_of(repo, sha, api):
    """What "Nothing gets worse" let pass by evidence, with no person, on the pull request's last
    commit (the notice of the run's job "tests checks", or "tests" before the shards); None when it
    cannot be read."""
    try:
        runs = (api("repos/%s/commits/%s/check-runs?per_page=50" % (repo, sha)) or {}).get(
            "check_runs") or []
        found = []
        for run in runs:
            if run.get("name") not in EVIDENCE_JOBS:
                continue
            for a in api("repos/%s/check-runs/%s/annotations?per_page=100" % (repo, run.get("id"))) or []:
                if a.get("title") == EVIDENCE_TITLE:
                    found.append(plain(a.get("message"), 900))
        return found
    except (RuntimeError, ValueError, AttributeError, TypeError):
        return None


def gather(repo, api=gh_api):
    """{"last": the last published tag, "changes": [change], "pending": [text], "unread": [what]}."""
    tools = (_tool("fix-guard"), _tool("ai-review"), _tool("automerge"))
    drill = _tool("automat-drill")
    info = {"last": "", "changes": [], "pending": [], "unread": [], "quota": None}
    try:
        latest = api("repos/%s/releases/latest" % repo) or {}
        info["last"], since = latest.get("tag_name", ""), latest.get("published_at") or ""
        commits = api("repos/%s/compare/%s...main" % (repo, info["last"])).get("commits", []) if info["last"] else []
    except (RuntimeError, ValueError, AttributeError):
        commits, since = [], ""
        info["unread"].append("le modifiche dall'ultima versione pubblicata")
    for c in commits:
        first = ((c.get("commit") or {}).get("message") or "").split("\n", 1)[0]
        m = MERGE.match(first)
        if not m or len(c.get("parents") or []) < 2:
            continue
        change = change_of(repo, int(m.group(1)), api, tools)
        if change.get("drill") or drill.is_drill_title(first.split(":", 1)[-1]):
            continue                         # an AUTOMAT drill is never part of a version (it never merges)
        change["self"] = SELF in first
        change["title"] = change["title"] or plain(first.split(":", 1)[-1])
        info["changes"].append(change)
    try:
        led = _tool("maintenance-ledger")
        _number, ledger = led.read_ledger(repo, led.gh_api)
        for e in sorted(((ledger or {}).get("entries") or {}).values(), key=lambda e: e.get("key", "")):
            if drill.is_drill_branch(e.get("via")) or str(e.get("component", "")).startswith("drill-") or \
                    e.get("drill"):
                continue                     # nor is it an update still being retried
            if e.get("state") in ("retrying", "blocked"):
                info["pending"].append("%s%s: %s" % (
                    "**BLOCCATO** " if e["state"] == "blocked" else "", plain(e.get("name"), 80),
                    plain(e.get("reason"), 220)))
    except Exception:
        info["unread"].append("il registro della manutenzione")
    try:
        # the fixes merged since the last version that nothing proved yet: no negative result is left out (2026-12-07)
        info["unproven"] = unproven_lines(_tool("automat-memory").unproven(
            _tool("ai-quota").read_data(repo, api, "memory.json"), since))
    except Exception:
        info["unread"].append("le prove delle correzioni unite (la memoria di AUTOMAT)")
    try:
        # the use of the free quotas, from the data branch (tools/ai-quota.py); the limits from this checkout
        quota = _tool("ai-quota")
        state = quota.read_data(repo, api, quota.FILE)
        if not isinstance(state, dict) or not isinstance(state.get("days"), dict):
            raise ValueError("not the quota's record")
        info["quota"] = quota.summary(quota.load_limits(), state)
        # the watchdog (2026-11-25): work that asked no AI at all for days in a row, said plainly
        info["stuck"] = quota.stuck_text(state)
    except Exception:
        info["unread"].append("l'uso della quota gratuita degli assistenti AI")
    try:
        info["reserved"] = tools[2].reserved_ready(repo, api)
    except Exception:
        info["unread"].append("le riparazioni riservate pronte")
    return info


def _verdicts(change):
    reviews = change.get("reviews")
    if not isinstance(reviews, dict):
        return "revisione dell'AI: **non letta**"
    said = ", ".join("%s %s" % (plain(r.get("provider"), 20), "approva" if r.get("verdict") == "approve"
                                else "respinge") for r in reviews.get("reviews") or []) or "nessuna risposta"
    n = len(reviews.get("reviews") or [])
    how_many = "un'AI indipendente" if n <= 1 else "%s AI indipendenti" % ({2: "due", 3: "tre"}.get(n) or n)
    # an objection the reviewers overruled is shown too: no reviewer's "no" is hidden from the signature (2026-12-07)
    overruled = ["%s: %s" % (plain(r.get("provider"), 20), plain("; ".join(r.get("reasons") or []), 200))
                 for r in reviews.get("set_aside") or [] if str(r.get("standing") or "").startswith("overruled")]
    return "revisione di %s (scritta da %s): %s%s" % (how_many, plain(change.get("author") or "?", 20), said, "".join(
        "; **obiezione superata** di %s" % o for o in overruled))


def quota_lines(rows):
    """The free quota of each provider, one line each: what was used, and whether it said its quota is over
    (tools/ai-quota.py: nothing is predicted, the provider's own answer counts)."""
    out = []
    for r in rows or []:
        spent = (" **Finita per oggi** (lo ha detto il fornitore: %s); di nuovo disponibile dopo il suo azzeramento "
                 "(%s)." % (plain(r.get("spent"), 80), plain(r.get("reset"), 30))) if r.get("spent") else ""
        # real updates first (2026-11-24): the background waits while real work is pending
        keep = (" Oggi a sicurezza e aggiornamenti veri %d richieste, al lavoro di fondo %d." % (
            r.get("real_requests") or 0, r.get("background_requests") or 0)) \
            if isinstance(r.get("real_requests"), int) else ""
        if r.get("account") == "not-free":
            # what GET /api/v1/key said of OpenRouter's account (tools/ai-quota.py account_tier)
            keep += (" **OpenRouter account is not free tier**: l'account non risulta nel livello gratuito; AUTOMAT "
                     "usa solo i modelli gratuiti e il controllo settimanale lo segnala.")
        out.append("- **%s**: oggi %s richieste, %s token. Ultimi giorni: %d richieste, %d token.%s%s" % (
            plain(r.get("provider"), 20), r.get("requests", 0), r.get("tokens", 0),
            r.get("week_requests", 0), r.get("week_tokens", 0), keep, spent))
    return out


def _regression(change):
    return {"passed": "superato", "failed": "**fallito**", "not verified": "**non verificato**"}.get(
        change.get("no_regression"), "**non letto**")


def _reserved_ready(rows):
    """The notice's very first section (rule 11): the reserved parts' repairs ready, which wait for this signature
    (none: no lines)."""
    if not rows:
        return []
    out = ["### ⚠ RIPARAZIONI RISERVATE PRONTE: ASPETTANO LA TUA FIRMA (%d)" % len(rows), "",
           "Un'AI ha riparato una parte che nessuna AI cambia altrimenti (ciò che giudica le correzioni, la firma, "
           "una chiave, le tue regole o i loro workflow), dove AUTOMAT aveva trovato lo stesso errore due volte. "
           "Tutti i controlli sono verdi e due revisori AI di altri fornitori l'hanno approvata, ma non entra in "
           "`main` da sola: il comando qui sotto te la mostra prima di firmare e chiede se unirla. Se rispondi no "
           "resta aperta.", ""]
    out += ["- **#%d** `%s`: %s. Revisori: %s. Modifiche: %s." % (
        r["n"], r["part"], plain(r.get("why"), 300), plain(r.get("reviews"), 120), plain(r.get("diffstat"), 300))
        for r in rows[:MAX_LISTED]]
    return out + [""]


def _adapted(changes, link):
    """The notice's first section: the tests an AI adapted to an update or to GitHub's machines (none: no lines)."""
    found = [c for c in changes if c.get("self") and c.get("adapted")]
    if not found:
        return []
    out = ["### ⚠ PROVE ADATTATE DA UN'AI A UN AGGIORNAMENTO O ALLE MACCHINE DI GITHUB", "",
           "Guardale per prime. Un componente aggiornato, o le macchine di GitHub (la stessa prova fallisce ora "
           "sull'ultimo `main` che la passava), hanno cambiato quello che queste prove controllavano, e un'AI ha "
           "adattato la prova. Le regole vietano di indebolirla (nessun salto, nessun controllo tolto) e "
           "un'altra AI ha approvato proprio questa modifica; l'ultima parola è la tua firma.", ""]
    for c in found[:MAX_LISTED]:
        out.append("- **#%d** %s. Prove adattate: %s. %s. [Vedi le differenze](%s)" % (
            c["n"], c.get("summary") or c["title"], ", ".join("`%s`" % f for f in c["adapted"][:8]), _verdicts(c),
            link % c["n"]))
    return out + [""]


def unproven_lines(found):
    """The notice's lines of the merged fixes nothing proved yet (tools/automat-memory.py unproven)."""
    return ["%s: %s" % (plain(component, 80), "**FALLITA**: lo stesso errore è tornato dopo l'unione"
                        if r.get("verified") == "failed" else "in attesa che passi su main: %s" % plain(
                            ", ".join(r.get("verify") or ()), 160)) for component, r in found]


def _still_running(info):
    """The updates still being retried, the free quotas and what could not be read: the notice's last part."""
    pending = info.get("pending") or []
    out = ["### Aggiornamenti ancora in corso", ""]
    if info.get("stuck"):
        out += ["**%s**" % plain(info["stuck"], 900), ""]
    if pending:
        out.append("Non sono in questa versione. Non devi fare niente: AUTOMAT (la manutenzione automatica) li riprova ogni "
                   "giorno "
                   "(quelli **bloccati** sono avvisi di sicurezza senza una correzione sicura).")
        out.append("")
        out += ["- %s" % p for p in pending[:MAX_LISTED]]
        if len(pending) > MAX_LISTED:
            out.append("- ... e altri %d (nel registro della manutenzione)" % (len(pending) - MAX_LISTED))
    else:
        out.append("Nessuno: tutto quello che è stato trovato è in questa versione.")
    out.append("")
    if info.get("unproven"):
        out += ["### Correzioni unite non ancora dimostrate", "",
                "Sono in questa versione, ma la prova che l'errore è sparito su `main` non c'è ancora (o l'errore "
                "è tornato).", ""] + ["- %s" % u for u in info["unproven"][:MAX_LISTED]] + [""]
    if info.get("quota"):
        out += ["### Quota gratuita degli assistenti AI", "",
                "Solo fornitori gratuiti. Quanto è stato usato oggi. AUTOMAT chiede a un fornitore finché questo non "
                "risponde che la sua quota è finita; allora passa al successivo, fino al suo azzeramento:", ""]
        out += quota_lines(info["quota"])
        out.append("")
    if info.get("unread"):
        out += ["**Non letto** (GitHub non ha risposto): %s." % ", ".join(info["unread"]), ""]
    return out


def _measured(slower):
    """Main's speed and memory measures over their limits (tests/conftest.py ``slower``): reported, never a reason
    to hold the version back (the owner, 2026-12-07); None when main's test results could not be read."""
    if slower is None:
        return ["**Non letto**: le misure di velocità e memoria dei test di `main`.", ""]
    if not slower:
        return []
    out = ["### Più lento o più pesante (solo misurato)", "",
           "Queste misure dei test di `main` hanno superato il loro limite. Non fermano mai un aggiornamento: "
           "le vedi qui per decidere tu.", ""]
    out += ["- `%s`: %s" % (plain(s.get("test"), 120), plain(s.get("note"), 200)) for s in slower[:MAX_LISTED]]
    return out + [""]


def read_slower(path):
    """The "slower" list of main's test summary, or None when it cannot be read."""
    try:
        slower = json.loads(Path(path).read_text("utf-8")).get("slower")
    except (TypeError, OSError, ValueError, AttributeError):
        return None
    return slower if isinstance(slower, list) else None


def workflow_repair(c):
    """A change where an AI repaired a workflow's own step (tools/automat-rules.py rule 10): first of the reserved."""
    return bool(c.get("ai")) and any(_tool("automat-rules").own_workflow(f) for f in c.get("tier_b") or ())


def _reserved_line(c, link):
    """One change of reserved files: an AI's repair marked with its reviewer, and "Nothing gets worse" repaired after
    the weekly fingerprinting proof (rule 8) and a workflow's own step (rule 10) marked on their own."""
    ai = " **%s**: %s." % (ai_kind(c), _verdicts(c)) if c.get("ai") else ""
    if workflow_repair(c):
        ai += (" Lo stesso passo era fallito due volte di fila per un errore suo "
               "(un pacchetto, un comando, un parametro); due revisori di due fornitori diversi l'hanno approvato e "
               "il lavoro fallito è passato su questa stessa modifica.")
    if c.get("ai") and _tool("automat-rules").PROOF_TOOL in c["tier_b"]:
        ai += (" Riparato dopo la prova settimanale dell'impronta digitale, che l'aveva trovato cieco: la prova è passata e la riparazione misura tutto ciò che misurava prima.")
    return "- **#%d** %s. File riservati: %s.%s [Vedi le differenze](%s)" % (
        c["n"], c["title"], ", ".join("`%s`" % f for f in c["tier_b"][:8]), ai, link % c["n"])


def ai_kind(c):
    """What an AI changed among the reserved files, in the owner's capitals (2026-12-07: "avvisi chiari scritti in
    stampatello quando le ai cambiano i workflow")."""
    if workflow_repair(c):
        return "WORKFLOW CAMBIATO DA UN'AI"
    if _tool("automat-rules").PROOF_TOOL in (c.get("tier_b") or ()):
        return "\"NIENTE PEGGIORA\" CAMBIATO DA UN'AI"
    return "STRUMENTO DI AUTOMAT CAMBIATO DA UN'AI"


def ai_banner(info):
    """Above the command, in capitals: every kind of change an AI made where the owner must look (the reserved
    repairs waiting, the reserved files, the tests adapted, the protected code), with its pull requests; nothing an
    AI changed there: no lines."""
    changes = [c for c in info.get("changes") or () if c.get("self")]
    kinds = {}
    for r in info.get("reserved") or ():
        kinds.setdefault("RIPARAZIONE RISERVATA CHE ASPETTA IL TUO SÌ", []).append(r["n"])
    for c in changes:
        if c.get("ai") and c.get("tier_b"):
            kinds.setdefault(ai_kind(c), []).append(c["n"])
        if c.get("adapted"):
            kinds.setdefault("PROVA ADATTATA DA UN'AI", []).append(c["n"])
        if c.get("ai") and c.get("tier_a"):
            kinds.setdefault("CODICE PROTETTO CAMBIATO DA UN'AI", []).append(c["n"])
    if not kinds:
        return []
    return ["## ⚠ ATTENZIONE: LE AI HANNO CAMBIATO PARTI DELICATE. GUARDALE PRIMA DI FIRMARE", ""] + [
        "- **%s**: %s" % (kind, ", ".join("#%d" % n for n in numbers)) for kind, numbers in kinds.items()] + [""]


def body(version, repo, owner, info, light=None):
    """The notice's text; light: the findings of tools/sign-light.py (its traffic light first)."""
    link = "https://github.com/%s/pull/%%d/files" % repo
    head = ["**%s: I.K.E. %s**" % (READY, version), ""]
    if light is not None:
        sl = _tool("sign-light")
        head = ["**%s**" % sl.title(version, light, READY), ""] + sl.banner(light)
    out = head + ai_banner(info) + [
           "```bash", COMMAND, "```", "",
           "@%s: **I.K.E. %s** è in `main`, con tutti i test verdi, e non è ancora pubblicata. Per firmarla e "
           "pubblicarla, apri un terminale sul tuo PC e incolla il comando qui sopra (una riga sola; va bene anche in "
           "fish)." % (owner, version), "",
           "La tua firma è l'unico passo fatto da una persona: tutto il resto lo fa AUTOMAT, la manutenzione "
           "automatica. Qui sotto c'è tutto quello che la firma copre, cioè ogni "
           "modifica entrata in `main` dall'ultima versione pubblicata%s." % (
               " (%s)" % info["last"] if info.get("last") else ""), ""]
    changes = info.get("changes") or []
    out += _reserved_ready(info.get("reserved")) + _adapted(changes, link)
    reserved = sorted((c for c in changes if c.get("self") and c.get("tier_b")), key=lambda c: not workflow_repair(c))
    protected = [c for c in changes if c.get("self") and c.get("tier_a")]
    rest = [c for c in changes if c not in reserved and c not in protected]
    if reserved:
        out += ["### ⚠ Modifiche a file riservati (workflow, strumenti, sandbox, firma e aggiornamenti)", "",
                "Guardale per prime. Qui arrivano dagli strumenti automatici senza AI (i pin dei workflow), dal "
                "riancoraggio controllato di un costruttore e, dal 5 dicembre 2026, da un'AI che ha riparato uno "
                "strumento di AUTOMAT dove AUTOMAT aveva trovato l'errore (segnata \"riparazione di un'AI\", con il "
                "suo revisore). Nessuna AI può cambiare le regole che giudicano le AI (solo \"Niente peggiora\", "
                "per vedere di più, se la prova settimanale lo trova cieco) o la firma, né un workflow se non nel "
                "passo dove AUTOMAT ha trovato l'errore (dal 7 dicembre 2026, con due revisori: segnato e messo per "
                "primo).", ""]
        out += [_reserved_line(c, link) for c in reserved[:MAX_LISTED]] + [""]
    if protected:
        out += ["### ⚠ CODICE PROTETTO CAMBIATO DA UN'AI", "",
                "Blocco pubblicità, privacy, impronta digitale e script delle pagine. Ognuna è passata da: tutti i "
                "test, il controllo automatico delle regole di AUTOMAT (niente di pericoloso aggiunto), un'AI "
                "revisore indipendente e il confronto \"niente peggiora\" con la versione di prima.", ""]
        for c in protected[:MAX_LISTED]:
            out.append("- **#%d** %s" % (c["n"], c.get("summary") or c["title"]))
            out.append("  - File: %s" % ", ".join("`%s`" % f for f in c["tier_a"][:8]))
            out.append("  - %s" % _verdicts(c))
            out.append("  - \"Niente peggiora\" (no-regression): %s. [Vedi le differenze](%s)" % (
                _regression(c), link % c["n"]))
        out.append("")
    proved = [c for c in changes if c.get("evidence")]
    if proved:
        out += ["### Differenze passate per prova, senza una persona", "",
                "\"Niente peggiora\" le ha accettate da solo, ognuna con la sua prova (una regola della lista dei "
                "filtri cambiata, un indirizzo dichiarato, un test che falliva prima e ora passa). Leggile: "
                "la tua firma copre anche queste.", ""]
        for c in proved[:MAX_LISTED]:
            for e in c["evidence"][:5]:
                out.append("- **#%d** %s. [Vedi le differenze](%s)" % (c["n"], e, link % c["n"]))
        out.append("")
    unread = [c for c in changes if c.get("evidence") is None and c.get("files") is not None]
    if unread:
        out += ["Non è stato possibile leggere che cosa \"Niente peggiora\" ha accettato per prova in: %s." % ", ".join(
            "#%d" % c["n"] for c in unread[:MAX_LISTED]), ""]
    if rest:
        out += ["### Le altre modifiche", ""]
        for c in rest[:MAX_LISTED]:
            how = "entrata da sola, verificata in tutto" if c.get("self") else "unita su tuo ordine"
            ai = "; correzione di un'AI su codice normale, %s" % _verdicts(c) if c.get("ai") and c.get("self") else ""
            out.append("- **#%d** %s (%s%s)" % (c["n"], c.get("summary") or c["title"], how, ai))
        if len(rest) > MAX_LISTED:
            out.append("- ... e altre %d" % (len(rest) - MAX_LISTED))
        out.append("")
    if not changes:
        out += ["Nessuna modifica entrata con una pull request dall'ultima versione pubblicata (o non è stato "
                "possibile leggerle).", ""]
    out += _still_running(info) + _measured(info.get("slower"))
    out += ["Ti chiederà la password della tua chiave di firma. Se si ferma, dice perché e non cambia niente su "
            "GitHub.",
            "Per una prova a vuoto (tutto tranne la pubblicazione), cambia la fine in `python3 tools/publish.py "
            "--dry-run'` (con l'apice finale).", "",
            "Le novità: [CHANGELOG.md](https://github.com/%s/blob/main/CHANGELOG.md). Quando è pubblicata, questo "
            "avviso si chiude da solo." % repo, "", "<!-- release-ready: %s -->" % version]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo-dir", help="main's checkout with its history and tags: the traffic light compares it "
                                       "with the last published release (tools/sign-light.py)")
    ap.add_argument("--title-out", help="where the title goes (the mail's subject), with the traffic light's dot")
    ap.add_argument("--measured", help="the summary.json of main's test results (tools/test-categories.py): its "
                                       "speed and memory measures over their limits are listed, never a block")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d+\.\d+\.\d+", a.version):
        print("::error::not a version")
        return 1
    info = gather(a.repo)
    info["slower"] = read_slower(a.measured)
    light = None
    if a.repo_dir:
        sl = _tool("sign-light")
        light = sl.decide(a.repo_dir, info.get("last") or "", "HEAD", info.get("changes"))
        if a.title_out:
            Path(a.title_out).write_text(sl.title(a.version, light, READY) + "\n", "utf-8")
        print("the traffic light: %s, %d findings" % (sl.light(light), len(light)))
    text = body(a.version, a.repo, a.owner, info, light)
    if len(text) > 60000:                      # GitHub's limit is 65536
        text = text[:58000] + "\n\n(... il resto è nel registro della manutenzione)\n\n<!-- release-ready: %s -->\n" \
            % a.version
    Path(a.out).write_text(text, "utf-8")
    print("the signing notice: %d characters" % len(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
