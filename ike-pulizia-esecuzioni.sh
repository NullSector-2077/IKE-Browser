#!/usr/bin/env bash
# Toglie da GitHub le esecuzioni dei controlli automatici fatte PRIMA della pulizia della storia,
# con i loro registri e i file allegati (dentro restano pezzi dei file com'erano prima della pulizia).
# Non tocca il codice, i rami, le versioni pubblicate né le esecuzioni fatte dopo la pulizia.
# Si può interrompere e rilanciare quando si vuole: riparte da dove era arrivato.
set -euo pipefail

REPO="${IKE_REPO:-NullSector-2077/IKE-Browser}"
TAGLIO="2026-12-22T10:19:00Z"          # il momento in cui la storia pulita è arrivata su GitHub

printf '\n\033[1m>> 1. Controllo i programmi\033[0m\n'
for p in gh python3; do
  if ! command -v "$p" >/dev/null 2>&1; then
    printf '\033[1;31mSTOP: manca il programma %s\033[0m\n' "$p"
    exit 1
  fi
done
if [ "$(gh api "repos/$REPO" --jq .permissions.admin 2>/dev/null || true)" != true ]; then
  printf '\033[1;31mSTOP: gh non è collegato a GitHub come amministratore del repository (gh auth login)\033[0m\n'
  exit 1
fi
echo "   ok: gh collegato, sei amministratore"

# il lavoro vero: un programma solo, che conta, chiede, e cancella una esecuzione alla volta
exec python3 /dev/fd/3 "$REPO" "$TAGLIO" 3<<'PY'
"""Cancella le esecuzioni create prima di un momento dato, al passo che GitHub permette."""
import datetime
import json
import os
import subprocess
import sys
import time

REPO, TAGLIO = sys.argv[1], sys.argv[2]
PASSO = float(os.environ.get("IKE_PASSO", "1.0"))       # secondi fra due cancellazioni, come chiede GitHub
RISERVA = 1000              # richieste dell'ora lasciate alla manutenzione automatica, che usa lo stesso conto
# le ultime esecuzioni "a orario" di sei controlli: la manutenzione automatica guarda che esistano (non altro),
# quindi restano, senza i loro registri e i loro file allegati
TENUTE = {int(x) for x in os.environ.get(
    "IKE_TENUTE", "50807372449,50834450396,50796936625,50787848830,50606604817,50603202294").split(",") if x}
RUNS = "repos/" + REPO + "/actions/runs"
FMT = "%Y-%m-%dT%H:%M:%SZ"
PRIMA = datetime.datetime(2026, 11, 1)                  # il repository è nato dopo
CONTA_FINO_A = 2500                                     # oltre, GitHub non conta più: la finestra va divisa


def gh(*args):
    return subprocess.run(["gh", "api", *args], capture_output=True, text=True, errors="replace")


def stato(r):
    """Come è finita una chiamata: 'ok', 'sparita', 'limite', 'rete' (riprovare) o 'no' (rifiutata)."""
    if r.returncode == 0:
        return "ok"
    testo = (r.stdout + r.stderr).lower()
    if "(http 404)" in testo:
        return "sparita"
    if "rate limit" in testo or "(http 429)" in testo or "abuse" in testo:
        return "limite"
    if "(http 4" in testo:
        return "no"
    return "rete"            # GitHub non raggiungibile, errore suo (5xx), PC appena risvegliato


def quota():
    """(richieste rimaste in quest'ora, quando tornano piene) oppure None se GitHub non lo dice."""
    try:
        core = json.loads(gh("rate_limit").stdout)["resources"]["core"]
        return core["remaining"], core["reset"]
    except (ValueError, KeyError):
        return None


def aspetta_il_limite():
    """Si ferma quando le richieste dell'ora stanno per finire, e riparte da solo."""
    q = quota()
    if q is None or q[0] >= RISERVA:
        return
    fino = q[1] + 15
    print("\n   pausa per non usare tutte le richieste che GitHub dà in un'ora: riparto da solo alle %s"
          % time.strftime("%H:%M", time.localtime(fino)), flush=True)
    while time.time() < fino:
        time.sleep(min(20, max(1, fino - time.time())))


def con_pazienza(chiamata, cosa, al_massimo=None):
    """Il risultato di una chiamata, riprovata finché è il limite o la rete a fermarla (al_massimo volte,
    quando è detto)."""
    attesa, volte = 15, 0
    while True:
        r = chiamata()
        come = stato(r)
        volte += 1
        if come not in ("limite", "rete") or volte == al_massimo:
            return r, come
        if come == "limite":
            aspetta_il_limite()
        print("\n   %s: GitHub non risponde (%s), riprovo fra %d secondi" % (
            cosa, "limite di richieste" if come == "limite" else "rete", attesa), flush=True)
        time.sleep(attesa)
        attesa = min(attesa * 2, 300)


def letta(percorso, jq, cosa):
    r, come = con_pazienza(lambda: gh(percorso, "--jq", jq), cosa)
    if come != "ok":
        sys.exit("\nSTOP: non riesco a leggere %s: %s" % (cosa, (r.stderr.strip() or r.stdout.strip())[:200]))
    return json.loads(r.stdout)


def conta(da, a):
    """Quante esecuzioni sono nate fra due momenti; una finestra troppo piena viene divisa in due."""
    n = letta("%s?created=%s..%s&per_page=1" % (RUNS, da.strftime(FMT), a.strftime(FMT)), ".total_count", "il conteggio")
    if n < CONTA_FINO_A or (a - da).total_seconds() < 120:
        return n
    meta = (da + (a - da) / 2).replace(microsecond=0)
    return conta(da, meta) + conta(meta + datetime.timedelta(seconds=1), a)


def conta_tutte():
    """Quante esecuzioni di prima della pulizia ci sono adesso su GitHub, giorno per giorno."""
    fine = datetime.datetime.strptime(TAGLIO, FMT) - datetime.timedelta(seconds=1)
    giorno, tutte = PRIMA, 0
    while giorno <= fine:
        tutte += conta(giorno, min(fine, giorno + datetime.timedelta(hours=23, minutes=59, seconds=59)))
        giorno += datetime.timedelta(days=1)
    return tutte


def pagina(n):
    """Gli id di una pagina (100) dell'elenco delle esecuzioni di prima della pulizia, le più recenti prima."""
    return letta("%s?created=%%3C%s&per_page=100&page=%d" % (RUNS, TAGLIO, n), "[.workflow_runs[].id]", "l'elenco")


def cancella_pagina(ids, fatte, rifiutate, totale, inizio):
    """Cancella le esecuzioni di una pagina, una alla volta e al passo giusto."""
    di_fila = 0
    for i in ids:
        if (len(fatte) + len(rifiutate)) % 100 == 0:
            aspetta_il_limite()
        partenza = time.time()
        r, come = con_pazienza(lambda i=i: gh("-X", "DELETE", "%s/%d" % (RUNS, i)), "cancellazione")
        if come == "no":
            rifiutate[i] = (r.stderr.strip() or r.stdout.strip())[:160]
            di_fila += 1
            if di_fila >= 15:
                sys.exit("\nSTOP: GitHub non me le lascia cancellare: %s\n"
                         "Quelle già cancellate (%d) restano cancellate. Dillo a Claude, con queste righe."
                         % (rifiutate[i], len(fatte)))
        else:
            fatte.add(i)
            di_fila = 0
        if len(fatte) % 20 == 0:
            resto = max(0, totale - len(fatte) - len(rifiutate))
            ognuna = max(PASSO, (time.time() - inizio) / max(1, len(fatte))) if len(fatte) >= 60 else max(PASSO, 1.0)
            print("\r   cancellate %d di %d   (mancano circa %d ore e %02d minuti)   " % (
                len(fatte), totale, resto * ognuna // 3600, resto * ognuna % 3600 // 60), end="", flush=True)
        time.sleep(max(0.0, PASSO - (time.time() - partenza)))


def cancella_tutte(totale):
    """Passa l'elenco finché restano solo le esecuzioni da tenere; dice quali GitHub ha rifiutato."""
    inizio, fatte, rifiutate = time.time(), set(), {}
    n, in_ritardo = 1, 0
    while True:
        ids = pagina(n)
        da_fare = [i for i in ids if i not in rifiutate and i not in fatte and i not in TENUTE]
        if da_fare:
            cancella_pagina(da_fare, fatte, rifiutate, totale, inizio)
            n, in_ritardo = 1, 0
        elif len(ids) == 100:
            n += 1                       # una pagina piena di esecuzioni già passate: la successiva
        elif fatte.intersection(ids) and in_ritardo < 3:
            in_ritardo += 1              # GitHub mostra ancora esecuzioni appena cancellate: rileggo fra poco
            time.sleep(10)
            n = 1
        else:
            break                        # l'elenco è finito
    print("\n   ok: cancellate %d esecuzioni in %d minuti" % (len(fatte), (time.time() - inizio) // 60))
    return rifiutate


def svuota_tenute():
    """Delle esecuzioni tenute toglie i registri e i file allegati: (quante esistono, quante hanno ancora il
    registro, quanti file ha tolto)."""
    esistono, con_registro, tolti = 0, 0, 0
    for i in sorted(TENUTE):
        r, come = con_pazienza(lambda i=i: gh("%s/%d/artifacts?per_page=100" % (RUNS, i), "--jq", "[.artifacts[].id]"),
                               "file allegati")
        if come != "ok":
            continue                     # questa esecuzione non c'è (più)
        esistono += 1
        for allegato in json.loads(r.stdout):
            _, come = con_pazienza(lambda a=allegato: gh("-X", "DELETE", "repos/%s/actions/artifacts/%d" % (REPO, a)),
                                   "file allegato")
            tolti += come in ("ok", "sparita")
            time.sleep(PASSO)
        gh("-X", "DELETE", "%s/%d/logs" % (RUNS, i))         # una volta sola: su un registro già tolto GitHub dà errore
        con_registro += stato(gh("%s/%d/logs" % (RUNS, i))) == "ok"
        time.sleep(PASSO)
    return esistono, con_registro, tolti


def di_quelle_tenute():
    """Svuota le esecuzioni tenute e lo dice; quante sono."""
    tenute, con_registro, allegati = svuota_tenute()
    if tenute:
        print("   ok: tenute %d esecuzioni che servono alla manutenzione automatica, senza i loro registri"
              " e senza i loro file allegati (%d tolti adesso)" % (tenute, allegati))
    if con_registro:
        print("   !! di %d di queste il registro è ancora su GitHub: dillo a Claude" % con_registro)
    return tenute


def main():
    print("\n\033[1m>> 2. Le esecuzioni di prima della pulizia\033[0m")
    print("   Le conto (mezzo minuto)...", flush=True)
    totale = conta_tutte() - sum(1 for i in TENUTE if stato(gh("%s/%d" % (RUNS, i), "--jq", ".id")) == "ok")
    if totale <= 0:
        print("   Non c'è più nessuna esecuzione da cancellare.")
        di_quelle_tenute()
        return 0
    ore = totale * max(PASSO, 1.0) / 3600
    print("   Sono %d esecuzioni dei controlli automatici, fatte prima della pulizia. Nei loro registri e\n"
          "   nei file allegati restano pezzi dei file com'erano prima. Cancellarle toglie anche quelli.\n"
          "   Non servono più: riguardano commit che nei rami non esistono più.\n"
          "   GitHub chiede di cancellarle una al secondo: ci vuole %s.\n"
          "   Puoi usare il PC nel frattempo: lascia solo aperto questo terminale.\n"
          "   Se lo chiudi, o premi Ctrl+C, rilancia lo stesso comando: riparte da dove era arrivato."
          % (totale, "meno di un'ora" if ore < 1 else "circa %d ore e %d minuti" % (ore, ore % 1 * 60)))
    if input("   Le cancello?  (scrivi SI per cancellarle, altro per fermarti): ").strip() != "SI":
        print("   Non ho cancellato niente.")
        return 0
    rifiutate = cancella_tutte(totale)
    tenute = di_quelle_tenute()
    time.sleep(float(os.environ.get("IKE_ATTESA_FINALE", "20")))
    rimaste = conta_tutte() - tenute
    if rimaste > 0:
        print("   !! %d esecuzioni di prima della pulizia sono ancora su GitHub." % rimaste)
        for i, perche in list(rifiutate.items())[:20]:
            print("      %d non si lascia cancellare: %s" % (i, perche))
        print("   Rilancia lo stesso comando; se restano ancora, dillo a Claude con queste righe.")
    else:
        print("   ok: su GitHub non resta nessun'altra esecuzione di prima della pulizia")
    print("\n\033[1m>> FATTO.\033[0m Scrivi a Claude che hai finito: ricontrolla lui da GitHub.")
    return 0


try:
    sys.exit(main())
except KeyboardInterrupt:
    print("\n   Interrotto. Quello che è cancellato resta cancellato: rilancia lo stesso comando per finire.")
    sys.exit(130)
except EOFError:
    print("\n   Non ho cancellato niente.")
    sys.exit(0)
PY
