#!/usr/bin/env python3
"""AUTOMAT's weekly scoreboard: a few numbers that say whether the automatic maintenance really works (no AI here).

The owner (2026-11-27): "simple, but it must work". Once a week (health.yml) this tool reads, with GET calls only:

- the automation's pull requests merged in the last 7 days, and how many merged by themselves (fully verified);
- the automation's pull requests still open, and how many days the oldest has waited;
- the AI work of the last 7 days: the rounds, those in which a free provider answered and those in which none
  did, and one table with a row per provider. What each provider did in its rounds and why it gave no answer, its
  requests and tokens (automat/memory quota.json); its patches that reached AUTOMAT's judge, those the judge
  proved, those put on a branch, the fixes merged and what main then showed (memory.json); the machine minutes of
  its jobs in the rounds and of the runs its pushed answers started (GitHub's own runs). Counts only: no score, no
  ranking, and what was not read is shown as not read, never as zero;
- the runs of Tests and Arch Linux that passed only when started again (a test that fails only sometimes, or the
  infrastructure), with their jobs;
- whether the latest Tests and Arch Linux runs of main passed.

It writes one issue, "AUTOMAT: tabellone settimanale" (label automat-scoreboard), edited every week, in Italian
for the owner; never a new issue each week, and nobody is mailed by an edit.

    automat-scoreboard.py [--repo OWNER/NAME] [--dry-run]
"""

import argparse
import collections
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys

TITLE = "AUTOMAT: tabellone settimanale"
LABEL = "automat-scoreboard"
DAYS = 7
# the automation's own pull requests (what the verified merge may merge by itself), not Claude's working branches
AUTOMATION = ("automation/update/", "automation/builder/", "automation/autofix-main")
MERGED_BY_ITSELF = "merged by itself"
CHECKED = ("tests.yml", "arch.yml")


def gh_api(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if out.returncode:
        raise RuntimeError("gh api %s: %s" % (path, out.stderr.strip()[:200]))
    return json.loads(out.stdout)


def _tool(name):
    """A tool next to this one, loaded by its path (each tool runs alone, `python3 -I`)."""
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("board_" + name.replace("-", "_"), os.path.join(here, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _when(text):
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def merged_prs(repo, api, since):
    """The automation's pull requests merged since `since`: [(number, title, by itself)]."""
    out = []
    for pr in api("repos/%s/pulls?state=closed&sort=updated&direction=desc&per_page=100" % repo):
        ref = (pr.get("head") or {}).get("ref", "")
        if pr.get("merged_at") and ref.startswith(AUTOMATION) and _when(pr["merged_at"]) >= since:
            commit = ""
            if pr.get("merge_commit_sha"):
                try:
                    commit = api("repos/%s/commits/%s" % (repo, pr["merge_commit_sha"]))["commit"]["message"]
                except (RuntimeError, KeyError, TypeError):
                    commit = ""
            out.append((pr["number"], pr.get("title", ""), MERGED_BY_ITSELF in commit))
    return out


def open_prs(repo, api, now):
    """The automation's open pull requests: [(number, title, days open)], the oldest first."""
    rows = [(pr["number"], pr.get("title", ""), (now - _when(pr["created_at"])).days)
            for pr in api("repos/%s/pulls?state=open&per_page=100" % repo)
            if (pr.get("head") or {}).get("ref", "").startswith(AUTOMATION)]
    return sorted(rows, key=lambda r: -r[2])


def _first_day(now):
    return (now - dt.timedelta(days=DAYS - 1)).date().isoformat()


def ai_week(repo, api, now):
    """{"runs", "answered", "no_provider", "providers": {name: {"requests", "tokens", "rounds": {what: n}}}} of the
    quota's record (automat/memory quota.json) for the last DAYS days; rounds: what the provider did in each round
    of the automatic fix (tools/ai-quota.py ran), each key through round_class: nothing but its closed list is
    read from the record."""
    quota = _tool("ai-quota")
    state = quota.read_data(repo, api, "quota.json")
    out = {"runs": 0, "answered": 0, "no_provider": 0, "providers": {}}
    for day, row in (state.get("days") or {}).items():
        if day < _first_day(now) or not isinstance(row, dict):
            continue
        for key in ("runs", "answered", "no_provider"):
            out[key] += int(row.get(key) or 0)
        for name, p in (row.get("providers") or {}).items():
            if not isinstance(p, dict):
                continue
            mine = out["providers"].setdefault(name, {"requests": 0, "tokens": 0, "rounds": {}})
            for key in ("requests", "tokens"):
                mine[key] += int(p.get(key) or 0)
            for what, n in (p.get("rounds") if isinstance(p.get("rounds"), dict) else {}).items():
                part = quota.round_class(what)
                if part:
                    mine["rounds"][part] = mine["rounds"].get(part, 0) + int(n or 0)
    return out


# what main showed of a merged fix (tools/automat-memory.py: its record's "verified")
VERIFIED = ("proven", "pending", "failed")


def ai_merit(repo, api, now):
    """{provider: counts} of AUTOMAT's memory (automat/memory memory.json). Of the answers of the last DAYS days:
    "patches" (it left a patch), what AUTOMAT's judge proved of each ("solved", "progress", "untested":
    tools/automat-fix.py PROVEN; "refused" for any other) and "pushed" (proven and chosen: put on the branch). Of
    the fixes merged in those days: "merged", and what main then showed (VERIFIED)."""
    memory, proven = _tool("ai-quota").read_data(repo, api, "memory.json"), _tool("automat-fix").PROVEN
    out = {}
    for records in (memory.get("attempts") or {}).values():
        for r in (r for r in records if isinstance(r, dict) and r.get("provider")):
            counted = []
            if r.get("ph") and str(r.get("date") or "") >= _first_day(now):
                proof = r.get("proof") if r.get("proof") in proven else "refused"
                counted += ["patches", proof] + ["pushed"] * (proof != "refused" and r.get("outcome") != "candidate")
            if r.get("outcome") == "merged" and str(r.get("merged_at") or r.get("date") or "")[:10] >= _first_day(now):
                counted += ["merged"] + [v for v in VERIFIED if r.get("verified") == v]
            if counted:
                out.setdefault(r["provider"], collections.Counter()).update(counted)
    return out


def rerun_only(repo, api, since):
    """Runs of Tests and Arch Linux that passed only when started again: [(workflow, branch, failed jobs)]."""
    out = []
    for wf in CHECKED:
        runs = api("repos/%s/actions/workflows/%s/runs?per_page=100&created=%%3E%%3D%s"
                   % (repo, wf, since.date().isoformat())).get("workflow_runs", [])
        for run in runs:
            if int(run.get("run_attempt") or 1) < 2 or run.get("conclusion") != "success":
                continue
            try:
                jobs = api("repos/%s/actions/runs/%s/attempts/1/jobs?per_page=100" % (repo, run["id"]))["jobs"]
            except (RuntimeError, KeyError, TypeError):
                jobs = []
            failed = sorted({j.get("name", "?") for j in jobs if j.get("conclusion") == "failure"})
            if failed:
                out.append((run.get("name", wf), run.get("head_branch", ""), failed))
    return out


# the longest part of a whole round, the owner's alarm (2026-11-30): over this, the rounds grew and someone must make
# the tests lighter (an AI never changes a test: a Claude session does, from the issue below)
PART_LIMITS = {"Tests": 18, "Arch Linux": 24}           # minutes: about 15% over the times of 2026-11-30
PARTS = ("tests shard ", "Arch Linux installed ", "Arch Linux styles")
SLOW_TITLE = "AUTOMAT: le prove si sono allungate"
SLOW_LABEL = "automat-tests-slow"


def _minutes(job):
    try:
        a, b = _when(job.get("started_at") or ""), _when(job.get("completed_at") or "")
    except ValueError:
        return None                             # not started, or still running
    return (b - a).total_seconds() / 60.0 if b > a else None


def _job_minutes(repo, api, run):
    """[(minutes, job)] of the jobs of a run that ran, its latest attempt."""
    jobs = api("repos/%s/actions/runs/%s/jobs?filter=latest&per_page=100" % (repo, run))["jobs"]
    return [(m, str(j.get("name", ""))) for j, m in ((j, _minutes(j)) for j in jobs) if m is not None]


def test_time(repo, api, since):
    """{workflow name: (minutes, part)}: the median, over the last whole rounds of the week (any branch), of each
    round's longest part. A round that took main's results (no parts) does not count."""
    out = {}
    for wf in CHECKED:
        runs = api("repos/%s/actions/workflows/%s/runs?status=success&per_page=30&created=%%3E%%3D%s"
                   % (repo, wf, since.date().isoformat())).get("workflow_runs", [])
        longest = []
        for run in runs[:8]:
            try:
                parts = [(m, name) for m, name in _job_minutes(repo, api, run["id"]) if name.startswith(PARTS)]
            except (RuntimeError, KeyError, TypeError):
                continue                        # a median: one round not read leaves the others
            if parts:
                longest.append(max(parts))
        if longest:
            longest.sort()
            m, name = longest[len(longest) // 2]
            out[runs[0].get("name", wf)] = (round(m, 1), name)
    return out


def slow(times):
    """[(workflow, minutes, limit, part)] over the owner's limits."""
    return [(wf, m, PART_LIMITS[wf], part) for wf, (m, part) in sorted((times or {}).items())
            if wf in PART_LIMITS and m > PART_LIMITS[wf]]


def slow_text(over, owner):
    """The alarm's issue: what grew, and the words to paste into a new Claude session (an AI never changes a test)."""
    lines = ["@%s: **le prove di GitHub si sono allungate.** Il lavoro è già diviso in parti uguali da solo; qui è "
             "cresciuto il lavoro totale, e alleggerire le prove spetta a una conversazione di Claude (le AI di AUTOMAT "
             "non toccano mai le prove)." % owner, ""]
    lines += ["- %s: la parte più lunga dura **%.1f minuti** (limite %d), per esempio `%s`." % (wf, m, lim, part)
              for wf, m, lim, part in over]
    lines += ["", "Cosa fare: apri una nuova conversazione di Claude Code su questo repository e incolla:", "", "```",
              "Le prove di I.K.E. su GitHub si sono allungate (issue \"%s\"). Leggi il log del job \"tests plan\" "
              "dell'ultimo giro completo: elenca i 25 file di prova più lenti. Riduci il tempo totale senza perdere "
              "nessun controllo: unisci le prove che avviano il browser per una cosa sola, togli i doppioni, accorcia "
              "le attese. Segui docs/TESTING.md e le regole di CLAUDE.md; un solo giro completo alla fine." % SLOW_TITLE,
              "```", "", "Questa issue si aggiorna da sola ogni settimana e si chiude da sola quando i tempi tornano "
              "sotto i limiti."]
    return "\n".join(lines) + "\n"


# the machine minutes the AIs cost: one call per round and per run read, so only the newest are read, and the text
# says so when there were more
MAX_ROUNDS, MAX_COMMITS, PAGES = 40, 30, 5
ASKING = re.compile(r"^(?:ask|check) \((.+)\)$")        # automat-fix.yml's jobs of one provider


def _week_runs(repo, api, where, first):
    """The runs GitHub lists for `where` (a path that ends with a query) from the day `first`, the newest first: at
    most PAGES pages of a hundred."""
    found = []
    for page in range(1, PAGES + 1):
        runs = api("repos/%s/actions/%s&per_page=100&page=%d&created=%%3E%%3D%s" % (
            repo, where, page, first)).get("workflow_runs", [])
        found += runs
        if len(runs) < 100:
            break
    return found


def _by_commit(listings):
    """[(commit, its runs)] of what ran on the fix branches, the newest commit first. A pull request's run GitHub
    asked a person to start has no job: left out."""
    by_commit = {}
    for run in (run for runs in listings for run in runs):
        if run.get("conclusion") != "action_required":
            by_commit.setdefault(str(run.get("head_sha") or ""), []).append(run)
    return sorted(by_commit.items(), key=lambda c: max(str(r.get("created_at") or "") for r in c[1]), reverse=True)


def _started(repo, api, commits):
    """[(provider, minutes, whether the proof's workflow)] of the runs these commits started. The provider is the AI
    the commit's message names as its author (tools/ai-review.py AUTHOR), "" when none (a refresh from main, the
    automation's own commit); the proof's workflow is the one whose failed job must pass on that commit
    (tools/automat-rules.py proof_jobs)."""
    author, proof_jobs, found = _tool("ai-review").AUTHOR, _tool("automat-rules").proof_jobs, []
    for commit, runs in commits:
        message = api("repos/%s/commits/%s" % (repo, commit))["commit"]["message"]
        wrote = author.search(message)
        proof = {path for path, _job in proof_jobs(message)}
        found += [(wrote.group(1) if wrote else "", sum(m for m, _job in _job_minutes(repo, api, run["id"])),
                   run.get("path") in proof) for run in runs]
    return found


def ai_minutes(repo, api, now):
    """The machine minutes (the sum of the jobs' own times) the week's rounds of the automatic fix cost, the same
    days as the quota's and the memory's (_first_day): {"providers": {name: {"asking", "proof", "tests"}}, "others",
    "rounds": (read, all), "commits": (read, all), "cut"}. asking: the provider's "ask" and "check" jobs of the
    rounds; proof and tests: the runs its pushed answers started, the proof's workflow and the other tests; others:
    the runs on the same branches no AI's commit started; cut: how many of GitHub's listings ended at PAGES. A read
    that fails is never taken for no minutes: the whole part is then not read. A run's earlier attempts are not
    counted."""
    title, first = _tool("automat-fix").ROUND_TITLE, _first_day(now)
    listed = _week_runs(repo, api, "workflows/automat-fix.yml/runs?event=workflow_dispatch", first)
    rounds = [(run["id"], m.group(1)) for run in listed for m in [title.match(str(run.get("display_title") or ""))]
              if m]
    on_branches = [_week_runs(repo, api, "runs?branch=%s" % b, first) for b in sorted({b for _run, b in rounds})]
    commits = _by_commit(on_branches)
    out = {"providers": {}, "others": 0.0, "rounds": (min(len(rounds), MAX_ROUNDS), len(rounds)),
           "commits": (min(len(commits), MAX_COMMITS), len(commits)),
           "cut": sum(len(runs) >= PAGES * 100 for runs in [listed] + on_branches)}
    for run, _branch in rounds[:MAX_ROUNDS]:
        for minutes, job in _job_minutes(repo, api, run):
            for provider in ASKING.findall(job):
                out["providers"].setdefault(provider, collections.Counter())["asking"] += minutes
    for provider, minutes, proof in _started(repo, api, commits[:MAX_COMMITS]):
        if provider:
            out["providers"].setdefault(provider, collections.Counter())["proof" if proof else "tests"] += minutes
        else:
            out["others"] += minutes
    return out


def main_state(repo, api):
    """{workflow name: conclusion} of the latest completed run of main (a run cancelled by a newer one skipped)."""
    out = {}
    for wf in CHECKED:
        runs = api("repos/%s/actions/workflows/%s/runs?branch=main&status=completed&per_page=10" % (repo, wf))
        rows = [r for r in runs.get("workflow_runs", []) if r.get("conclusion") not in ("cancelled", "skipped")]
        if rows:
            out[rows[0].get("name", wf)] = rows[0].get("conclusion", "")
    return out


def gather(repo, api=gh_api, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(days=DAYS)
    info, missing = {"when": now.strftime("%Y-%m-%d")}, []
    for key, read in (("merged", lambda: merged_prs(repo, api, since)), ("open", lambda: open_prs(repo, api, now)),
                      ("ai", lambda: ai_week(repo, api, now)), ("merit", lambda: ai_merit(repo, api, now)),
                      ("minutes", lambda: ai_minutes(repo, api, now)),
                      ("rerun", lambda: rerun_only(repo, api, since)),
                      ("main", lambda: main_state(repo, api)), ("times", lambda: test_time(repo, api, since))):
        try:
            info[key] = read()
        except Exception as e:                  # one part not read never hides the others
            info[key] = None
            missing.append("%s (%s)" % (key, type(e).__name__))
    info["missing"] = missing
    return info


# why a provider gave no answer in a round, in the owner's words: tools/ai-quota.py ROUND_CLASSES, and after "error"
# and "quota" the commonest stop of its requests (STOPS; an HTTP status is shown as it is)
WHY = {"quota": "quota o servizio occupato", "budget": "quota del giorno finita",
       "nokey": "nessuna chiave o lista dei modelli non letta", "unavailable": "non gratuita o bloccata dall'account",
       "error": "nessuna risposta"}
STOP_WORDS = {"cutoff": "risposta troncata dal ragionamento", "timeout": "tempo scaduto", "other": "altro errore"}
COLUMNS = ("AI", "Disponibilità (risposte / giri)", "Patch arrivate al giudice", "Patch verificate dal giudice",
           "Riparazioni riuscite",
           "Minuti macchina (richieste e controlli / prova mirata + altri test avviati)", "Richieste", "Token")
NOT_READ = "—"
LEGEND = ("«—»: non letto questa settimana, o niente ancora registrato. La disponibilità conta solo i giri registrati "
          "da quando esiste questa tabella; una risposta scartata dai controlli prima del giudice vi conta come "
          "risposta, senza patch. «senza prova»: nessun test poteva giudicarla prima di metterla sul ramo, la sua "
          "prova gira dopo.")


def _availability(rounds):
    """"answered/rounds" of a provider (an answer with nothing usable is an answer), with the commonest reason of
    its rounds without one, its count and the commonest stop of that reason; NOT_READ while no round of it is
    recorded."""
    if not rounds:
        return NOT_READ
    missed, stops = collections.Counter(), collections.defaultdict(collections.Counter)
    for what, n in rounds.items():
        base, _, stop = what.partition(":")
        if base not in ("patch", "no-patch"):
            missed[base] += n
            stops[base][stop] += n if stop else 0
    cell = "%d/%d" % (rounds.get("patch", 0) + rounds.get("no-patch", 0), sum(rounds.values()))
    if missed:
        base = max(sorted(missed), key=missed.get)
        stop = max(sorted(stops[base]), key=stops[base].get) if any(stops[base].values()) else ""
        cell += " (%s: %d%s)" % (WHY[base], missed[base],
                                 ", per lo più " + STOP_WORDS.get(stop, "HTTP " + stop) if stop else "")
    return cell


def _judged(merit):
    """The patches AUTOMAT's judge proved (they solve, or take a part of the failure away), then in words those it
    could not test, those it refused and those put on the branch."""
    said = ["%d %s" % (merit[key], word) for key, word in (("solved", "risolve"), ("progress", "migliora"))
            if merit.get(key)]
    said += ["%s %d" % (word, merit[key]) for key, word in (("untested", "senza prova"), ("refused", "rifiutate"),
                                                            ("pushed", "messe sul ramo")) if merit.get(key)]
    return "%d" % (merit.get("solved", 0) + merit.get("progress", 0)) + (" (%s)" % "; ".join(said) if said else "")


def _repaired(merit):
    """A provider's fixes merged and those main then proved; those main has not judged yet and those whose error
    came back are said."""
    return "unite %d / verificate %d" % (merit.get("merged", 0), merit.get("proven", 0)) + "".join(
        "; %s %d" % (word, merit[key]) for key, word in (("pending", "in attesa"), ("failed", "errore tornato"))
        if merit.get(key))


def _cell(part, show):
    """A cell of the table: a part that was not read (None) is NOT_READ, never a zero."""
    return NOT_READ if part is None else show(part)


def _of(part, name, inside=None):
    """One provider's own numbers in a part of the week ({} when it has none there); None when the part was not
    read."""
    return None if part is None else (part[inside] if inside else part).get(name, {})


def _minutes_notes(minutes):
    """Under the table: the minutes of the fix branches that are no AI's, and what was not read of the week."""
    out = ["Altri minuti macchina sui rami delle riparazioni, non di un'AI (riallineamenti con main, commit "
           "dell'automazione): %.0f." % minutes["others"], ""] if minutes["others"] else []
    capped = [words % minutes[kind] for kind, words in (("rounds", "%d giri di %d"), ("commits", "%d commit di %d"))
              if minutes[kind][0] < minutes[kind][1]]
    capped += ["elenchi di GitHub fermati a %d esecuzioni: %d" % (PAGES * 100, minutes["cut"])] * bool(minutes["cut"])
    return out + (["Minuti macchina letti solo sui più recenti: %s." % ", ".join(capped), ""] if capped else [])


def ai_lines(info):
    """The AIs' week: the rounds, then one table with a row per provider (counts only: no score, no order of
    merit) and its legend; the parts that were read fill their columns, whatever the others. A row only for a
    provider AUTOMAT knows (tools/ai-quota.py NAMES): no other name read from the data reaches the issue."""
    ai, merit, minutes = info.get("ai"), info.get("merit"), info.get("minutes")
    out = []
    if ai is not None:
        out += ["**Lavoro delle AI (7 giorni):** %d tentativi; in %d ha risposto un'AI gratuita, in %d nessuna."
                % (ai["runs"], ai["answered"], ai["no_provider"]), ""]
    names = [name for name in _tool("ai-quota").NAMES
             if any(name in part for part in ((ai or {}).get("providers"), merit, (minutes or {}).get("providers"))
                    if part)]
    if names:
        out += ["| " + " | ".join(COLUMNS) + " |", "|" + " --- |" * len(COLUMNS)]
    for name in names:
        used, mine, spent = _of(ai, name, "providers"), _of(merit, name), _of(minutes, name, "providers")
        out.append("| " + " | ".join([
            name, _cell(used, lambda u: _availability(u.get("rounds"))),
            _cell(mine, lambda m: "%d" % m.get("patches", 0)), _cell(mine, _judged), _cell(mine, _repaired),
            _cell(spent, lambda s: "%.0f / %.0f + %.0f" % (s.get("asking", 0), s.get("proof", 0), s.get("tests", 0))),
            _cell(used, lambda u: "%d" % u.get("requests", 0)),
            _cell(used, lambda u: "{:,}".format(u.get("tokens", 0)).replace(",", "."))]) + " |")
    out += ["", LEGEND, ""] if names else []
    return out + (_minutes_notes(minutes) if minutes else [])


def text(info):
    """The issue's body, in Italian for the owner."""
    out = ["Aggiornato da solo ogni settimana (`tools/automat-scoreboard.py`). Ultima lettura: %s." % info["when"], ""]
    merged = info.get("merged")
    if merged is not None:
        alone = sum(1 for _n, _t, by in merged if by)
        out += ["**Aggiornamenti entrati in `main` negli ultimi 7 giorni:** %d, di cui **%d da soli** (verificati, "
                "senza nessuno)." % (len(merged), alone)]
        out += ["- #%d %s%s" % (n, t[:90], "" if by else " (unito da Claude)") for n, t, by in merged[:12]]
        out.append("")
    waiting = info.get("open")
    if waiting is not None:
        if waiting:
            out += ["**Aggiornamenti in attesa:** %d; il più vecchio aspetta da %d giorni." % (len(waiting),
                                                                                           waiting[0][2])]
            out += ["- #%d %s (%d giorni)" % (n, t[:90], d) for n, t, d in waiting[:8]]
        else:
            out.append("**Aggiornamenti in attesa:** nessuno.")
        out.append("")
    out += ai_lines(info)
    rerun = info.get("rerun")
    if rerun is not None:
        if rerun:
            out += ["**Prove passate solo al secondo tentativo (test instabili o guasti di GitHub/Arch):** %d."
                    % len(rerun)]
            out += ["- %s su `%s`: %s" % (w, b, ", ".join(j)[:160]) for w, b, j in rerun[:10]]
        else:
            out.append("**Prove passate solo al secondo tentativo:** nessuna.")
        out.append("")
    state = info.get("main")
    if state is not None:
        out += ["**`main` adesso:** " + (", ".join("%s %s" % (k, "verde" if v == "success" else "ROSSO (%s)" % v)
                                                  for k, v in sorted(state.items())) or "nessuna prova letta"), ""]
    times = info.get("times")
    if times is not None:
        if times:
            out += ["**Durata delle prove** (la parte più lunga di un giro completo, mediana della settimana): " +
                    ", ".join("%s %.1f min (limite %d)%s" % (wf, m, PART_LIMITS.get(wf, 0),
                                                              " **TROPPO LUNGA**" if (wf, m, PART_LIMITS.get(wf, 0), part)
                                                              in slow(times) else "")
                              for wf, (m, part) in sorted(times.items())), ""]
        else:
            out += ["**Durata delle prove:** nessun giro completo questa settimana.", ""]
    if info.get("missing"):
        out += ["Non letto questa volta: %s." % ", ".join(info["missing"]), ""]
    return "\n".join(out).rstrip() + "\n"


def publish(repo, body):
    found = json.loads(subprocess.run(["gh", "issue", "list", "--repo", repo, "--label", LABEL, "--state", "open",
                                       "--json", "number,title"], capture_output=True, text=True,
                                      check=False).stdout or "[]")
    number = next((i["number"] for i in found if i.get("title") == TITLE), None)
    if number:
        subprocess.run(["gh", "issue", "edit", str(number), "--repo", repo, "--body", body], check=True)
        return number
    subprocess.run(["gh", "label", "create", LABEL, "--repo", repo, "--color", "0e8a16", "--description",
                    "AUTOMAT's weekly scoreboard"], capture_output=True, check=False)
    subprocess.run(["gh", "issue", "create", "--repo", repo, "--title", TITLE, "--label", LABEL, "--body", body],
                   check=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    info = gather(a.repo)
    body = text(info)
    print(body)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("### %s\n\n%s" % (TITLE, body))
    if not a.dry_run:
        publish(a.repo, body)
        if info["times"] is not None:
            alarm(a.repo, slow(info["times"]), os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    return 0


def alarm(repo, over, owner):
    """Opens (naming the owner: GitHub mails it), edits or closes the issue of the tests that grew."""
    found = json.loads(subprocess.run(["gh", "issue", "list", "--repo", repo, "--label", SLOW_LABEL, "--state", "open",
                                       "--json", "number"], capture_output=True, text=True,
                                      check=False).stdout or "[]")
    number = found[0]["number"] if found else None
    if not over:
        if number:
            subprocess.run(["gh", "issue", "close", str(number), "--repo", repo, "--comment",
                            "I tempi delle prove sono tornati sotto i limiti."], check=False)
        return
    body = slow_text(over, owner or "owner")
    if number:
        subprocess.run(["gh", "issue", "edit", str(number), "--repo", repo, "--body", body], check=False)
        return
    subprocess.run(["gh", "label", "create", SLOW_LABEL, "--repo", repo, "--color", "d93f0b", "--description",
                    "the tests grew: a Claude session makes them lighter"], capture_output=True, check=False)
    subprocess.run(["gh", "issue", "create", "--repo", repo, "--title", SLOW_TITLE, "--label", SLOW_LABEL,
                    "--body", body], check=False)


if __name__ == "__main__":
    sys.exit(main())
