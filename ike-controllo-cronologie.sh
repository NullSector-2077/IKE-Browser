#!/usr/bin/env bash
# Temporary: reads the edit history of every text of the repository on GitHub (pull requests, issues,
# their comments, reviews and review comments) and says where an old version that is still shown holds
# something personal. It only reads. The words it looks for are not here: it takes them from the
# folder the history cleaning left on the owner's computer (verifica.py and the two files of rules).
set -euo pipefail

for p in gh python3; do
  if ! command -v "$p" >/dev/null 2>&1; then
    echo "STOP: manca il programma $p"
    exit 1
  fi
done

exec python3 /dev/fd/3 "${IKE_REPO:-NullSector-2077/IKE-Browser}" 3<<'PY'
"""Legge da GitHub le versioni precedenti di tutti i testi e cerca quelle, ancora visibili, con tracce personali."""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys

PROPRIETARIO, NOME = sys.argv[1].split("/")
TESTO = "userContentEdits(first:100){totalCount nodes{editedAt deletedAt diff}}"
PEZZO = 40                      # quanti testi chiedere per volta


def regole():
    """Dice se un testo ha una traccia personale, con le regole lasciate sul PC dalla pulizia della storia."""
    cartelle = sorted((c for c in glob.glob(os.path.expanduser("~/ike-pulizia-2026*"))
                       if all(os.path.isfile(os.path.join(c, f))
                              for f in ("verifica.py", "espressioni.txt", "espressioni-github.txt"))), reverse=True)
    if not cartelle:
        sys.exit("STOP: non trovo la cartella della pulizia (ike-pulizia-...) con le regole: dillo a Claude.")
    spec = importlib.util.spec_from_file_location("verifica", os.path.join(cartelle[0], "verifica.py"))
    verifica = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifica)
    altre = []
    for f in ("espressioni.txt", "espressioni-github.txt"):
        for riga in open(os.path.join(cartelle[0], f), encoding="utf-8"):
            if riga.startswith("regex:") and "==>" in riga:
                try:
                    altre.append(re.compile(riga[6:].rstrip("\n").split("==>", 1)[0]))
                except re.error:
                    pass
    return lambda testo: bool(verifica.ha_tracce(testo.encode())) or any(r.search(testo) for r in altre)


def chiedi(domanda):
    r = subprocess.run(["gh", "api", "graphql", "-f", "query=" + domanda], capture_output=True, text=True,
                       errors="replace")
    try:
        risposta = json.loads(r.stdout)
    except ValueError:
        sys.exit("STOP: GitHub non ha risposto: %s" % (r.stderr.strip() or r.stdout.strip())[:300])
    if risposta.get("errors") and not risposta.get("data"):
        sys.exit("STOP: GitHub ha rifiutato la domanda: %s" % json.dumps(risposta["errors"])[:300])
    return risposta["data"]


def dopo(cursore):
    return ',after:"%s"' % cursore if cursore else ""


def altri_commenti(nodo, cursore):
    """Gli id dei commenti di una pagina oltre i primi cento."""
    ids = []
    while cursore:
        d = chiedi('{node(id:"%s"){... on Issue{comments(first:100%s){pageInfo{hasNextPage endCursor} nodes{id}}} '
                   '... on PullRequest{comments(first:100%s){pageInfo{hasNextPage endCursor} nodes{id}}}}}'
                   % (nodo, dopo(cursore), dopo(cursore)))["node"]["comments"]
        ids += [c["id"] for c in d["nodes"]]
        cursore = d["pageInfo"]["endCursor"] if d["pageInfo"]["hasNextPage"] else None
    return ids


def tutti_gli_id():
    """Gli id di ogni testo del repository, e quante revisioni o loro commenti non ha potuto elencare."""
    ids, non_letti = [], 0
    for cosa, dentro in (("issues", ""),
                         ("pullRequests", " reviews(first:50){totalCount nodes{id comments(first:50){totalCount nodes{id}}}}")):
        cursore = ""
        while cursore is not None:
            d = chiedi('{repository(owner:"%s",name:"%s"){%s(first:50%s){pageInfo{hasNextPage endCursor} '
                       'nodes{id comments(first:100){pageInfo{hasNextPage endCursor} nodes{id}}%s}}}}'
                       % (PROPRIETARIO, NOME, cosa, dopo(cursore), dentro))["repository"][cosa]
            for n in d["nodes"]:
                ids.append(n["id"])
                ids += [c["id"] for c in n["comments"]["nodes"]]
                if n["comments"]["pageInfo"]["hasNextPage"]:
                    ids += altri_commenti(n["id"], n["comments"]["pageInfo"]["endCursor"])
                revisioni = n.get("reviews") or {"totalCount": 0, "nodes": []}
                non_letti += revisioni["totalCount"] - len(revisioni["nodes"])
                for r in revisioni["nodes"]:
                    ids.append(r["id"])
                    ids += [c["id"] for c in r["comments"]["nodes"]]
                    non_letti += r["comments"]["totalCount"] - len(r["comments"]["nodes"])
            cursore = d["pageInfo"]["endCursor"] if d["pageInfo"]["hasNextPage"] else None
            print("\r   testi trovati: %d   " % len(ids), end="", flush=True)
    print()
    return ids, non_letti


def versioni(ids):
    """Di ogni testo: (indirizzo, versioni non cancellate [(quando, testo)], quante non ne ha potute leggere)."""
    for i in range(0, len(ids), PEZZO):
        elenco = ",".join('"%s"' % x for x in ids[i:i + PEZZO])
        d = chiedi("{nodes(ids:[%s]){__typename ... on Issue{url %s} ... on PullRequest{url %s} "
                   "... on IssueComment{url %s} ... on PullRequestReview{url %s} "
                   "... on PullRequestReviewComment{url %s}}}" % ((elenco,) + (TESTO,) * 5))
        for n in d["nodes"]:
            if not n or "userContentEdits" not in n:
                continue
            e = n["userContentEdits"]
            vive = [(v["editedAt"], v["diff"] or "") for v in e["nodes"] if not v["deletedAt"]]
            yield n["url"], sorted(vive, reverse=True), e["totalCount"] - len(e["nodes"])
        print("\r   testi letti: %d di %d   " % (min(i + PEZZO, len(ids)), len(ids)), end="", flush=True)
    print()


def main():
    personale = regole()
    print(">> Leggo da GitHub le versioni precedenti di tutti i testi (solo lettura)")
    ids, non_letti = tutti_gli_id()
    con_storia, da_fare, di_oggi, troppe = 0, [], [], 0
    for url, vive, in_piu in versioni(ids):
        troppe += in_piu > 0
        if len(vive) > 1:
            con_storia += 1
            vecchie = sum(1 for _, testo in vive[1:] if personale(testo))
            if vecchie:
                da_fare.append((url, vecchie))
        if vive and personale(vive[0][1]):
            di_oggi.append(url)
    print("\n   testi letti: %d; con versioni vecchie ancora visibili: %d" % (len(ids), con_storia))
    for url, quante in da_fare:
        print("DA FARE, %d righe con tracce: %s" % (quante, url))
    for url in di_oggi:
        print("ATTENZIONE, traccia nella versione di oggi: %s" % url)
    if non_letti or troppe:
        print("   non ho potuto leggere tutto: %d revisioni o loro commenti, %d testi con più di cento versioni"
              % (non_letti, troppe))
    if da_fare or di_oggi:
        print("RISULTATO: restano %d testi con una versione vecchia che mostra tracce, %d con tracce oggi."
              % (len(da_fare), len(di_oggi)))
    else:
        print("RISULTATO: nessuna versione ancora visibile mostra tracce personali.")
    return 0


try:
    sys.exit(main())
except KeyboardInterrupt:
    print("\n   Interrotto: non ho cambiato niente.")
    sys.exit(130)
PY
