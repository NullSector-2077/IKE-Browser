#!/usr/bin/env python3
"""The free quota of each provider: ask, and believe the provider's answer (AUTOMAT part 2; no AI here).

Only free providers work for AUTOMAT (tools/ai-providers.py), and a free quota runs out. Since 2026-12-02 (the
owner's decision) nothing is predicted: no daily limit is estimated, no share of a provider is kept for one
candidate, no reserve is kept for the reviewers. The prediction kept causing phantom blocks (providers not asked
while they still had quota). The rule is now:

- **Ask, and believe the answer.** A provider is asked; when it answers that its quota is over (a 429 that is the
  day's quota: rate_limit_scope, the words of tools/ai-quota.json; its own headers saying nothing is left today; a
  402), it is marked spent until its own reset (provider_day, next_reset) and the next provider is asked. A mark is
  checked again with one request after SPENT_RECHECK (never one of money asked).
- **Real work first** (the owner's decision of 2026-11-24): every piece of AI work has a class by its branch
  (priority_of; the prefixes are data, "priority" in tools/ai-quota.json): 1 security fixes, 2 updates of what
  ships to users, 3 the CI and the tools, 4 background (the AUTOMAT drill, the replay bench, self-evolution).
  Classes 1 and 2 may always ask. Classes 3 and 4 wait while work of class 1 or 2 is pending or retrying
  (pending_all: an open pull request whose latest checks are not green, a row of failures in AUTOMAT's memory
  whose pull request was not closed after it) or while that list could not be read (UNKNOWN: fail closed); class 4
  also while a release is in preparation or waits for its signature (release_work). An update of the CI or the
  tools (class 3) never waits for that signature, a person's step (the owner, 2026-12-07: an update found is
  integrated). A quota answer (429) to work of class 3 or 4 never spends a provider for classes 1 and 2.
- **A very large update does not eat everyone's quota** (the owner, 2026-12-07): an update (class 2) whose row of
  failures in AUTOMAT's memory reached many_failures failed rounds ("priority" in tools/ai-quota.json;
  long_retried) asks a provider only while no other security fix or update is pending (waits_behind). Never
  starved: the others with as many failed rounds, and a list that could not be read, never hold it; never closed:
  it is still retried every day, and the owner is told once (tools/maintenance-ledger.py).
- **The provider's limit per minute** is kept: a request is fitted to it (tools/autofix-reserve.py fitted), a
  request larger than it is not sent (it would be refused at once), and a short wait is waited out
  (wait_seconds). The limits per minute are data (tools/ai-quota.json) corrected by each answer's rate-limit
  headers and by the limit a 413/429 names (observe, learn).
- **The use is recorded per day** in ``quota.json`` on the data branch ``automat/memory`` (next to AUTOMAT's
  memory; written only by the workflows' own jobs, never by a step that holds a key): per provider the requests
  and tokens of its day, by candidate and by class, whether it is spent, and what its headers said last. The steps
  that hold the keys only write a small file of numbers (delta), which a job without keys merges (merge), after
  checking it is numbers and known names.
- **The signing notice** shows the use per provider and which are spent (summary).
- **The watchdog**: a branch that asked nobody for UNASKED_DAYS days in a row is named in the notices
  (stuck_text); a day when the automatic fix ran and no free provider at all could answer is still counted (ran).
- **OpenRouter's free models share one quota** of the account (the provider "OpenRouter", never a model).
  GET /api/v1/key is read (no redirect followed) only for is_free_tier: the signing notice says when the account
  is not on the free tier.

    ai-quota.py merge --state quota.json --delta FILE [--delta FILE ...]   (the job that writes the branch)
    ai-quota.py ran --state quota.json --result answered|no-provider
    ai-quota.py show --state quota.json [--limits tools/ai-quota.json]
    ai-quota.py gate --state quota.json --provider NAME --tokens N [--purpose fix|review] [--candidate ID]
                     [--available A,B,C] [--memory memory.json] (exit 0: it may be asked)
    ai-quota.py priority --candidate ID [--state quota.json] [--memory memory.json]
                     (the class of a branch and whether background work may run now; for the logs)
    ai-quota.py pending --repo OWNER/NAME [--memory memory.json] [--out FILE]   (the real work still pending)
    ai-quota.py release --repo OWNER/NAME --version X.Y.Z   (why background work waits for a release, or "")
"""

import argparse
import base64
import datetime as dt
import json
import math
import re
import sys
import time
from pathlib import Path

BRANCH = "automat/memory"
FILE = "quota.json"
LIMITS = Path(__file__).resolve().parent / "ai-quota.json"
SCHEMA = 1
KEEP_DAYS = 8
MAX_BYTES = 96 * 1024
NAMES = ("Antigravity", "Groq", "Z.AI", "OpenRouter", "Kilo", "OpenCode", "Cloudflare")
# what is used when the data file cannot be read: small limits per minute, so no request is refused at once
FALLBACK = {"requests_per_minute": 2, "tokens_per_minute": 6000, "verified": False,
            "source": "tools/ai-quota.json could not be read",
            "headers": {}, "day_words": ["per day", "daily"], "minute_words": ["per minute", "concurrency"]}
LIMIT_KEYS = ("requests_per_minute", "tokens_per_minute")
PURPOSES = ("fix", "review")
# the classes of AI work (the owner's decision of 2026-11-24): the lower, the sooner
SECURITY, UPDATE, CI, BACKGROUND = 1, 2, 3, 4
CLASSES = {SECURITY: "security fix", UPDATE: "update of what ships", CI: "CI and tools", BACKGROUND: "background"}
# what is used when tools/ai-quota.json has no "priority" (or a value cannot be read)
PRIORITY = {"security": ("automation/update/security-",), "ci": ("automation/update/ci-",),
            "background": ("automation/update/drill-", "automation/bench/", "automation/evolve/"),
            "pending_days": 2, "many_failures": 20}
# a reset the provider's own headers gave is used only this close to now
OBSERVED_RESET_MAX = 2 * 86400
# a branch is only ever made a background one by a prefix of the automation's own work, and never a
# security fix's or a real update's own branch prefix as a whole
NEVER_LOW = ("automation/update/", "automation/builder/", "automation/update/security-", "automation/autofix-main")
# the long-lived branches of the maintenance: never "closed" for the priority (their pull request is closed and
# opened again while the work goes on: a broken main's fix retrying stays pending)
LONG_LIVED = ("automation/autofix-main", "automation/audit")
# the pending work could not be read (the plan's call to GitHub failed): background work pauses, real work never
UNKNOWN = "unknown"
# the watchdog (2026-11-25): a branch whose runs asked no provider at all for this many days in a row is named in the
# notices ("niente deve rimanere indietro")
UNASKED_DAYS = 2
MAX_UNASKED = 40
RESET = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
ZONE = re.compile(r"^[A-Za-z][A-Za-z0-9_+/-]{0,60}$")


def now_utc(now=None):
    return now or dt.datetime.now(dt.timezone.utc)


def day_of(now=None):
    return now_utc(now).strftime("%Y-%m-%d")


def load_limits(path=None):
    """The limits of tools/ai-quota.json, checked; what cannot be read becomes the small FALLBACK."""
    try:
        data = json.loads(Path(path or LIMITS).read_text("utf-8"))
        assert isinstance(data, dict) and isinstance(data.get("providers"), dict)
    except (OSError, ValueError, AssertionError):
        data = {"providers": {}}
    out = {"chars_per_token": 3, "providers": {}}
    cpt = data.get("chars_per_token")
    if isinstance(cpt, (int, float)) and not isinstance(cpt, bool) and 1 <= cpt <= 8:
        out["chars_per_token"] = cpt
    out["priority"] = load_priority(data.get("priority"))
    for name in NAMES:
        raw = data["providers"].get(name)
        conf = dict(FALLBACK)
        if isinstance(raw, dict):
            for key in LIMIT_KEYS:
                value = raw.get(key, conf.get(key))
                conf[key] = value if value is None or (isinstance(value, int) and not isinstance(value, bool)
                                                       and value >= 0) else FALLBACK.get(key)
            conf["verified"] = raw.get("verified") is True
            conf["source"] = str(raw.get("source") or "")[:600]
            conf["headers"] = raw.get("headers") if isinstance(raw.get("headers"), dict) else {}
            for field in ("day_words", "minute_words"):
                words = raw.get(field)
                conf[field] = [str(w) for w in words][:24] if isinstance(words, list) else FALLBACK[field]
            # a 429 of one free model's own pool, busy upstream (per_model): data too, none by default
            words = raw.get("model_words")
            conf["model_words"] = [str(w) for w in words][:24] if isinstance(words, list) else []
            # how a 429 is read is data too (rate_limit_scope): the wait above which it is the day's quota
            wait = raw.get("day_wait_seconds")
            conf["day_wait_seconds"] = wait if isinstance(wait, int) and not isinstance(wait, bool) and \
                60 <= wait <= 86400 else DAY_WAIT
            conf["reset"] = _reset(raw.get("reset"))
            conf["shared_free_models"] = raw.get("shared_free_models") is True
        out["providers"][name] = conf
    return out


def load_priority(raw):
    """The "priority" of tools/ai-quota.json, checked: what cannot be read is the default (PRIORITY)."""
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for key in ("security", "ci", "background"):
        value = raw.get(key)
        if isinstance(value, list) and value:
            good = tuple(str(p) for p in value if _good_prefix(p, key))
            out[key] = good if good else PRIORITY[key]
        else:
            out[key] = PRIORITY[key]
    value = raw.get("pending_days")
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and 1 <= value <= 7
    out["pending_days"] = value if ok else PRIORITY["pending_days"]
    value = raw.get("many_failures")
    ok = isinstance(value, int) and not isinstance(value, bool) and 2 <= value <= 1000
    out["many_failures"] = value if ok else PRIORITY["many_failures"]
    return out


def _good_prefix(p, key):
    """A prefix of the classes: a branch prefix of the automation that ends in "-" or "/" and is at least one
    segment longer than automation/<word>/ when it is under automation/update/ or automation/builder/; a
    background or CI prefix is never a prefix of a real update's own branches."""
    if not isinstance(p, str) or not p.startswith("automation/") or not p.endswith(("-", "/")) or ".." in p:
        return False
    if not re.fullmatch(r"automation/[a-z0-9._/-]{2,80}", p) or "//" in p or p.count("/") < 2:
        return False
    if p.startswith(("automation/update/", "automation/builder/")) and len(p.split("/", 2)[2]) < 2:
        return False
    return key == "security" or not any(n.startswith(p) for n in NEVER_LOW)


def _reset(raw):
    """A provider's day: {"time": "HH:MM", "zone": IANA name, "verified": bool}; the repository's day (UTC)
    when it cannot be read."""
    raw = raw if isinstance(raw, dict) else {}
    when = str(raw.get("time") or "")
    zone = str(raw.get("zone") or "")
    return {"time": when if RESET.match(when) else "00:00", "zone": zone if ZONE.match(zone) else "UTC",
            "verified": raw.get("verified") is True}


def branch_of(candidate):
    """The branch of a piece of AI work: its branch, or the candidate's id as automation/update/<id>."""
    ref = str(candidate or "").strip()
    return "automation/update/" + ref if ref and not ref.startswith("automation/") else ref


def priority_of(candidate, limits=None):
    """The class of a piece of AI work by its branch (branch_of):
    1 security, 2 an update of what ships (also anything unknown: never starved), 3 CI and tools,
    4 background."""
    pr = (limits or {}).get("priority") or PRIORITY
    ref = branch_of(candidate)
    if ref.startswith(tuple(pr.get("security") or PRIORITY["security"])):
        return SECURITY
    if ref.startswith(tuple(pr.get("background") or PRIORITY["background"])):
        return BACKGROUND
    if ref.startswith(tuple(pr.get("ci") or PRIORITY["ci"])):
        return CI
    return UPDATE


def pending_work(memory, limits=None, now=None):
    """The work of class 1 or 2 that is pending or retrying, from AUTOMAT's memory (tools/automat-memory.py):
    a component whose row of failures (or whose published fix waiting for its tests) was written in the last
    pending_days days. A merged fix ends the row, so a component in it has not reached main yet."""
    pr = (limits or {}).get("priority") or PRIORITY
    days = int(pr.get("pending_days") or PRIORITY["pending_days"])
    since = (now_utc(now).date() - dt.timedelta(days=days - 1)).isoformat()
    out = []
    streak = (memory or {}).get("streak") if isinstance(memory, dict) else None
    for component, row in (streak or {}).items() if isinstance(streak, dict) else ():
        if not isinstance(row, dict) or str(row.get("date") or row.get("since") or "") < since:
            continue
        if is_closed(component, row):
            continue
        if re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", str(component)) and priority_of(component, limits) <= UPDATE:
            out.append(str(component))
    return sorted(out)


def long_retried(memory, limits=None, now=None):
    """The updates (class 2) of pending_work whose row of failures reached many_failures failed rounds (its count
    "n", tools/automat-memory.py): each asks only after the other real work (Budget.waits_behind)."""
    pr = (limits or {}).get("priority") or PRIORITY
    many = pr.get("many_failures") or PRIORITY["many_failures"]
    streak = memory.get("streak") if isinstance(memory, dict) else {}
    return [c for c in pending_work(memory, limits, now) if priority_of(c, limits) == UPDATE
            and isinstance(streak[c].get("n"), int) and streak[c]["n"] >= many]


STAMP = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
DAY = re.compile(r"^\d{4}-\d\d-\d\d$")


def after_last_failure(moment, row):
    """True when moment (a UTC time, "YYYY-MM-DDTHH:MM:SSZ" as GitHub writes it) is strictly after the row's last
    failure: its time ("at", written by tools/automat-memory.py), or for an older row with only a date, a later
    day (the same day is not enough: the failure may have come after)."""
    moment = str(moment or "")
    if not STAMP.match(moment) or not isinstance(row, dict):
        return False
    at = str(row.get("at") or "")
    if STAMP.match(at):
        return moment > at
    day = str(row.get("date") or row.get("since") or "")
    return bool(DAY.match(day)) and moment[:10] > day


def is_closed(component, row):
    """True when the row was marked closed (tools/automat-memory.py closed marks it, never deletes it) strictly
    after its last failure: the row stays for the count of failures in a row, and is only left out of the
    priority. Never for a long-lived branch of the maintenance."""
    return str(component) not in LONG_LIVED and after_last_failure((row or {}).get("closed"), row)


GREEN = ("success", "skipped", "neutral")


def latest_runs(runs):
    """Only the newest run of each workflow (a cancelled or superseded run of the same workflow no longer
    counts); a run that names no workflow counts on its own."""
    out, seen = [], set()
    ordered = sorted((r for r in runs if isinstance(r, dict)), key=lambda r: str(r.get("created_at") or ""),
                     reverse=True)
    for n, r in enumerate(ordered):
        key = r.get("workflow_id") or r.get("path") or r.get("name") or ("#", n)
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def pending_from_prs(repo, api, limits=None):
    """The work of class 1 or 2 that is pending from GitHub itself: an open pull request of the automation
    (automation/update/*, automation/builder/*, automation/autofix-main) whose last
    commit has a run that is not green (failed, cancelled, or still running; only the newest run of each
    workflow counts): {"pending": [...], "open": [...]},
    where "open" is every branch of the automation with an open pull request. GET calls only; a branch whose
    runs cannot be read counts as pending (rather wait than starve real work)."""
    out = {"pending": [], "open": []}
    for page in range(1, 6):
        prs = api("repos/%s/pulls?state=open&per_page=100&page=%d" % (repo, page)) or []
        for pr in prs:
            head = pr.get("head") or {}
            ref, sha = str(head.get("ref") or ""), str(head.get("sha") or "")
            if not ref.startswith("automation/") or not re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", ref):
                continue
            out["open"].append(ref)
            if priority_of(ref, limits) > UPDATE or not re.fullmatch(r"[0-9a-f]{40}", sha):
                continue
            try:
                runs = (api("repos/%s/actions/runs?head_sha=%s&per_page=50" % (repo, sha)) or {}).get(
                    "workflow_runs") or []
            except RuntimeError:
                out["pending"].append(ref)
                continue
            runs = latest_runs(runs)
            if not runs or any(r.get("status") != "completed" or r.get("conclusion") not in GREEN for r in runs):
                out["pending"].append(ref)
        if len(prs) < 100:
            break
    out["pending"] = sorted(set(out["pending"]))
    out["open"] = sorted(set(out["open"]))
    return out


def closed_branches(repo, api, refs, memory=None):
    """Of these branches (none has an open pull request), those whose NEWEST pull request was closed (merged or
    not) strictly after the last failure of their row in AUTOMAT's memory (after_last_failure: full times):
    that work is over. Never a long-lived
    branch of the maintenance (LONG_LIVED), never a branch without a row, never one whose pull requests cannot
    be read: rather wait than drop real work."""
    out = []
    owner = repo.split("/")[0]
    streak = (memory or {}).get("streak") if isinstance(memory, dict) else None
    streak = streak if isinstance(streak, dict) else {}
    for ref in refs:
        row = streak.get(ref)
        if ref in LONG_LIVED or not isinstance(row, dict):
            continue
        try:
            got = api("repos/%s/pulls?state=all&head=%s:%s&sort=created&direction=desc&per_page=1"
                      % (repo, owner, ref)) or []
        except RuntimeError:
            continue
        newest = got[0] if isinstance(got, list) and got and isinstance(got[0], dict) else {}
        if newest.get("state") == "closed" and after_last_failure(newest.get("closed_at"), row):
            out.append(ref)
    return sorted(out)


def gather_prs(repo, api, memory=None, limits=None, now=None, runs=True):
    """pending_from_prs, and "closed": the memory's rows whose branch has no open pull request any more and whose
    newest pull request was closed strictly after the row's last failure (closed_branches; GET calls only)."""
    prs = pending_from_prs(repo, api, limits) if runs else {"pending": [], "open": []}
    if not runs:
        for page in range(1, 6):
            got = api("repos/%s/pulls?state=open&per_page=100&page=%d" % (repo, page)) or []
            prs["open"] += [str((x.get("head") or {}).get("ref") or "") for x in got]
            if len(got) < 100:
                break
        prs["open"] = sorted({r for r in prs["open"] if r.startswith("automation/")})
    rows = [r for r in pending_work(memory, limits, now) if r not in prs["open"]]
    prs["closed"] = closed_branches(repo, api, rows, memory)
    # 2026-11-27 (the drill): the row of a failure of main (automation/autofix-main) ends when main's tests are
    # green again after it, whoever fixed main (that evening a person's pull request did, and the row kept the
    # drill paused as if a real update were pending)
    if FIX_OF_MAIN in rows and main_green_since(repo, api, ((memory or {}).get("streak") or {}).get(FIX_OF_MAIN)):
        prs["closed"] = sorted(set(prs["closed"]) | {FIX_OF_MAIN})
    return prs


FIX_OF_MAIN = "automation/autofix-main"


VERSION_FILE = "ike/__init__.py"


def release_work(repo, api, version):
    """Why background work (the drill, the replay bench) waits for a release ("" when none): the owner,
    2026-12-01: "the bench follows AUTOMAT's rules, real updates or work on a new release first; when the new
    release is signed it starts again". A release is in preparation while an open pull request into main
    changes the version (VERSION_FILE; a pull request of the background itself, a drill's, never counts), and waits for its signature while main's version is not the newest
    published release's. GET calls only; anything unread counts as a release in progress (fail closed)."""
    try:
        latest = str((api("repos/%s/releases/latest" % repo) or {}).get("tag_name") or "")
        if version and latest.lstrip("v") != version:
            return "release %s waits for its signature (the newest published is %s)" % (version, latest or "none")
        for page in range(1, 6):
            got = api("repos/%s/pulls?state=open&base=main&per_page=100&page=%d" % (repo, page)) or []
            for pr in got:
                # the background's own pull requests (a drill's simulated update) never become a release
                head = str(((pr.get("head") or {}) if isinstance(pr, dict) else {}).get("ref") or "")
                if head.startswith(PRIORITY["background"]):
                    continue
                files = api("repos/%s/pulls/%d/files?per_page=100" % (repo, int(pr.get("number") or 0))) or []
                if any(isinstance(f, dict) and f.get("filename") == VERSION_FILE for f in files):
                    return "a new release is in preparation (pull request #%s changes the version)" % pr.get("number")
            if len(got) < 100:
                break
    except Exception as e:               # anything unread: rather wait than take a release's machines
        return "the releases could not be read (%s): the background waits" % _text(e, 120)
    return ""


def main_green_since(repo, api, row):
    """True when main's newest finished Tests run (a cancelled one skipped) passed and started after the row's last
    failure (after_last_failure). GET calls only; False when it cannot be read (rather wait than drop real work)."""
    if not isinstance(row, dict):
        return False
    try:
        runs = (api("repos/%s/actions/workflows/tests.yml/runs?branch=main&status=completed&per_page=10" % repo)
                or {}).get("workflow_runs") or []
    except Exception:                    # anything unread: rather wait than drop real work
        return False
    done = [r for r in runs if isinstance(r, dict) and r.get("conclusion") not in ("cancelled", "skipped")]
    return bool(done) and done[0].get("conclusion") == "success" and after_last_failure(done[0].get("created_at"), row)


def gh_api(path):
    """GitHub's API through gh (GET), for the CLI."""
    import subprocess
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError("gh api %s: %s" % (path, out.stderr.strip()[:200]))
    return json.loads(out.stdout) if out.stdout.strip() else {}


def read_data(repo, api, name):
    """A file of AUTOMAT's data branch (BRANCH: quota.json, memory.json), read with one GET; raises when it cannot
    be read."""
    data = api("repos/%s/contents/%s?ref=%s" % (repo, name, BRANCH))
    return json.loads(base64.b64decode(data["content"]).decode("utf-8"))


def pending_all(memory, limits=None, now=None, prs=None):
    """The work of class 1 or 2 pending now: the open pull requests with checks that are not green (prs, from
    pending_from_prs) together with the rows of failures of AUTOMAT's memory (pending_work); when the open pull
    requests are known, a memory row of a branch whose newest pull request was closed after it is left out
    (closed_branches; never a long-lived branch). UNKNOWN in prs["pending"] stays: background work pauses."""
    rows = pending_work(memory, limits, now)
    if prs is not None:
        opened = set(prs.get("open") or ())
        closed = set(prs.get("closed") or ())
        rows = [r for r in rows if r in opened or r not in closed]
        rows += list(prs.get("pending") or ())
    return sorted({r for r in rows if priority_of(r, limits) <= UPDATE})


def _zone(name):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        return dt.timezone.utc


def provider_day(conf, now=None):
    """The provider's own day, as the date its current day began in its own zone (its "reset", verified or
    not): the key of its use in quota.json, so that a provider whose day ends at midnight in California is
    not counted on the day of UTC."""
    reset = (conf or {}).get("reset") or {"time": "00:00", "zone": "UTC"}
    hour, minute = (int(x) for x in reset.get("time", "00:00").split(":"))
    local = now_utc(now).astimezone(_zone(reset.get("zone") or "UTC"))
    start = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if start > local:
        start -= dt.timedelta(days=1)
    return start.date().isoformat()


def next_reset(conf, now=None, observed=None):
    """The next moment the provider's day starts again, in UTC: what its own headers said last (observed: a
    daily window's reset in seconds and when it was read, "at", in the last two days; a reset already past is
    rolled forward by whole days, so it keeps deciding), else its "reset" (a time in its own zone)."""
    now = now_utc(now)
    obs = observed if isinstance(observed, dict) else {}
    if obs.get("window") == "day" and isinstance(obs.get("reset"), int) and isinstance(obs.get("at"), int) \
            and obs["reset"] > 0 and obs["at"] >= now.timestamp() - OBSERVED_RESET_MAX:
        moment = dt.datetime.fromtimestamp(obs["at"] + obs["reset"], dt.timezone.utc)
        if moment <= now:
            # a reset already past: the provider's day starts again at the same time each day (whole days on)
            moment += dt.timedelta(days=math.floor((now - moment).total_seconds() / 86400) + 1)
        if now < moment <= now + dt.timedelta(seconds=OBSERVED_RESET_MAX):
            return moment
    reset = (conf or {}).get("reset") or {"time": "00:00", "zone": "UTC"}
    hour, minute = (int(x) for x in reset.get("time", "00:00").split(":"))
    zone = _zone(reset.get("zone") or "UTC")
    local = now.astimezone(zone)
    moment = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if moment <= local:
        moment = (local + dt.timedelta(days=1)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return moment.astimezone(dt.timezone.utc)


def account_tier(info):
    """What OpenRouter's GET /api/v1/key says of the account: "free" (is_free_tier true), "not-free" (false),
    or "" when the answer cannot be read. Nothing else of the answer is read: money (usage, limit: credits)
    is never requests, and no daily cap is predicted from it (OpenRouter's own 429 says when it is over)."""
    data = info.get("data") if isinstance(info, dict) and isinstance(info.get("data"), dict) else None
    if not isinstance(data, dict) or not isinstance(data.get("is_free_tier"), bool):
        return ""
    return "free" if data["is_free_tier"] else "not-free"


def _no_redirects():
    """An opener that follows no redirect: the key's Authorization header never goes to another address."""
    import urllib.request

    class Refuse(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    return urllib.request.build_opener(Refuse()).open


def read_account(conf, key, opener=None, url="https://openrouter.ai/api/v1/key"):
    """GET /api/v1/key with the key (one call, no model is asked, nothing is counted, no redirect followed):
    its JSON, or None."""
    import urllib.request
    if not key:
        return None
    if opener is None or opener is urllib.request.urlopen:
        opener = _no_redirects()
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key, "User-Agent": "IKE-autofix"})
    try:
        with opener(req, timeout=20) as r:
            if getattr(r, "status", 200) != 200:
                return None
            return json.loads(r.read(200_000).decode("utf-8", "replace"))
    except Exception:
        return None


def empty_state():
    return {"schema": SCHEMA, "days": {}}


def load_state(path):
    try:
        data = json.loads(Path(path).read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return empty_state()
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("days"), dict):
        return empty_state()
    return data


def _day(state, day):
    d = state["days"].setdefault(day, {})
    d.setdefault("providers", {})
    for key in ("runs", "answered", "no_provider"):
        d[key] = int(d.get(key) or 0)
    return d


def _prov(state, day, name):
    p = _day(state, day)["providers"].setdefault(name, {})
    p["requests"] = int(p.get("requests") or 0)
    p["tokens"] = int(p.get("tokens") or 0)
    p.setdefault("by", {})
    p.setdefault("spent", "")
    p.setdefault("observed", {})
    if not isinstance(p.get("classes"), dict):
        p["classes"] = {}
    return p


def _add_class(p, klass, requests, tokens):
    """The day's use of one class of work (1 security ... 4 background), for the signing notice."""
    row = p["classes"].setdefault(str(klass), {"requests": 0, "tokens": 0})
    row["requests"] = _count(row.get("requests")) + requests
    row["tokens"] = _count(row.get("tokens")) + tokens


def bound(state, now=None):
    """Only the last KEEP_DAYS days, and never more than MAX_BYTES."""
    keep = sorted(state["days"])[-KEEP_DAYS:]
    state["days"] = {d: state["days"][d] for d in keep}
    while len(json.dumps(state)) > MAX_BYTES and len(state["days"]) > 1:
        del state["days"][min(state["days"])]
    return state


def estimate_tokens(chars, answer_tokens=0, limits=None):
    """The tokens a request of this many characters is counted as (a careful estimate: rather too many)."""
    per = (limits or {}).get("chars_per_token") or 3
    return int(math.ceil(max(0, int(chars)) / float(per))) + max(0, int(answer_tokens or 0))


def parse_duration(text):
    """Seconds of a rate-limit header: "7.66s", "2m59.56s", "1h2m3s", "120" (seconds), a time in
    milliseconds or seconds since 1970 (then: until that time). 0 when it cannot be read."""
    text = str(text or "").strip()
    if not text:
        return 0
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        value = float(text)
        if value > 10 ** 11:                      # milliseconds since 1970
            return max(0, int(value / 1000 - time.time()))
        if value > 10 ** 9:                       # seconds since 1970
            return max(0, int(value - time.time()))
        return int(math.ceil(value))
    m = re.fullmatch(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m(?!s))?(?:(\d+(?:\.\d+)?)s)?(?:(\d+)ms)?", text)
    if not m or not any(m.groups()):
        return 0
    days, hours, minutes, seconds, ms = m.groups()
    total = int(days or 0) * 86400 + int(hours or 0) * 3600 + int(minutes or 0) * 60 + float(seconds or 0) + \
        int(ms or 0) / 1000.0
    return int(math.ceil(total))


def _header(headers, name):
    if not headers or not name:
        return None
    try:
        items = headers.items()
    except AttributeError:
        return None
    for key, value in items:
        if str(key).lower() == str(name).lower():
            return str(value)
    return None


def observe(conf, headers):
    """What an answer's rate-limit headers say: {"requests" | "tokens": {"limit", "remaining", "reset",
    "window"}} (only what is there and reads as a number); {} when the provider sends none."""
    out = {}
    for kind, names in ((conf or {}).get("headers") or {}).items():
        if kind not in ("requests", "tokens") or not isinstance(names, dict):
            continue
        seen = {}
        for field in ("limit", "remaining"):
            raw = _header(headers, names.get(field))
            if raw is not None and re.fullmatch(r"\d{1,12}", raw.strip()):
                seen[field] = int(raw.strip())
        reset = _header(headers, names.get("reset"))
        if reset is not None:
            seen["reset"] = parse_duration(reset)
        if "limit" in seen or "remaining" in seen:
            seen["window"] = "day" if names.get("window") == "day" else "minute"
            out[kind] = seen
    return out


def stale_reading(obs):
    """A reading of a minute's limit written before 2026-11-26 by the error's words, with no mark that it was learned
    and no header's "remaining" (JAMS 19: Groq's 1,000 output tokens a minute taken for its whole limit). It kept Groq
    unasked until 2026-11-30; such a reading is not a provider's own word and is not used."""
    return obs.get("window") == "minute" and "remaining" not in obs and "reset" not in obs and not obs.get("learned")


def retry_after(headers):
    return parse_duration(_header(headers, "retry-after"))


def said(words, text):
    """True when the text says one of the words: a plain word anywhere (case ignored), a "code:N" only as the
    value of a "code" field (Z.AI's {"error": {"code": "1302", ...}}), never a number anywhere in the text."""
    text = str(text or "")
    for w in words or ():
        w = str(w or "")
        if not w:
            continue
        if w.startswith("code:"):
            if re.search(r'"code"\s*:\s*"?%s(?![0-9])' % re.escape(w[5:]), text):
                return True
        elif w.lower() in text.lower():
            return True
    return False


# a long wait the provider asks for: more than this is the day's quota, not a limit per minute
DAY_WAIT = 3600
# a mark "spent today" is checked again after this many seconds with one request (2026-11-25: a wrong mark,
# written before the reading of Z.AI's codes was fixed, kept Z.AI unasked for the rest of the day). A mark of
# money asked (not free) never expires; a mark with no time (written before this rule, or by hand) holds for the
# day as before
SPENT_RECHECK = 3 * 3600
NEVER_EXPIRES = ("money", "not free")


def mark_expired(why, at, now):
    """True when a mark "spent today" may be checked again (SPENT_RECHECK): never for money asked."""
    why = str(why or "")
    if not why or any(w in why for w in NEVER_EXPIRES):
        return False
    if not isinstance(at, int) or isinstance(at, bool) or at <= 0:
        return False
    return now - at >= SPENT_RECHECK


def per_model(conf, body):
    """True when a 429 is one free model's own pool, busy upstream (OpenRouter: "temporarily rate-limited
    upstream"): the next model is asked at once, and the provider's other models are not held back."""
    return said((conf or {}).get("model_words") or (), body)
# what a provider says of its limit per minute when a request is too large for it (Groq: "on tokens per minute
# (TPM): Limit 6000, Requested 7678"): the limit is learned and the next request is fitted to it
# A limit of the answer's tokens is not one of the request (2026-11-28, Groq: "on output tokens per minute (OTPM):
# Limit 1000" of one model, learned as Groq's whole limit, and no request fitted it any more)
TPM_LIMIT = re.compile(r"(?<!output )(?:tokens per minute|\bTPM\b)\D{0,40}?\blimit\W{0,3}(\d{3,9})", re.I)


def learned_minute_tokens(body):
    """The limit of tokens per minute an error's text gives, or None."""
    m = TPM_LIMIT.search(str(body or ""))
    value = int(m.group(1)) if m else 0
    return value if 100 <= value <= 10 ** 8 else None


# Gemini's free tier publishes no numbers (ai.google.dev/gemini-api/docs/rate-limits, read on 2026-11-25: "can be
# viewed in Google AI Studio"); its 429 names the limit it hit and its value (google.rpc.QuotaFailure: quotaId
# "GenerateRequestsPerDayPerProjectPerModel-FreeTier", quotaValue "250"). Only its limit of tokens a minute is kept
# (Budget.learn: the next request is fitted to it); a daily value is read but nothing is predicted from it
QUOTA_FAILURE = re.compile(r'quotaId\W{1,6}([A-Za-z0-9_-]{3,120})(?:(?!quotaId).){0,600}?quotaValue\W{1,6}(\d{1,9})',
                           re.S)


def learned_quotas(body):
    """{"day_requests", "minute_tokens"}: the limits a provider's own error names with their values (Gemini's
    QuotaFailure), each only when it is plausible."""
    out = {}
    for quota_id, value in QUOTA_FAILURE.findall(str(body or "")[:20000]):
        value, low = int(value), quota_id.lower()
        if not 0 < value <= 10 ** 8:
            continue
        if "request" in low and ("perday" in low or "daily" in low):
            out.setdefault("day_requests", value)
        elif "token" in low and "perminute" in low and value >= 100:
            out.setdefault("minute_tokens", value)
    return out


def body_headers(headers, body):
    """The headers of an answer with those its error body carries (OpenRouter puts X-RateLimit-* inside
    error.metadata.headers too: openrouter.ai/docs/api-reference/limits); the real headers count more."""
    out = {}
    try:
        meta = ((json.loads(body or "{}") or {}).get("error") or {}).get("metadata") or {}
        inner = meta.get("headers") if isinstance(meta, dict) else None
        if isinstance(inner, dict):
            out.update({str(k): str(v) for k, v in list(inner.items())[:20]})
    except (ValueError, AttributeError, TypeError):
        pass
    try:
        out.update({str(k): str(v) for k, v in (headers or {}).items()})
    except AttributeError:
        pass
    return out


def rate_limit_scope(conf, headers, body):
    """What a 429 means (2026-11-25: a limit of concurrency taken for the day's quota left Z.AI unused for days):
    ("minute", seconds to wait, why) for a limit per minute, of concurrency or a busy service, which is waited out
    in the same run; ("day", 0, why) only for the day's quota: the provider says so in words and not of a minute,
    its own headers say nothing is left of its day, or it asks to wait longer than its "day_wait_seconds" (data;
    DAY_WAIT when the file has none). The words are data too (day_words, minute_words). When nothing
    says which, a minute: one more request tomorrow costs less than a provider lost for a whole day."""
    conf = conf or {}
    headers = body_headers(headers, body)
    wait = retry_after(headers)
    daily = said(conf.get("day_words") or FALLBACK["day_words"], body)
    minute = said(conf.get("minute_words") or FALLBACK["minute_words"], body)
    seen = observe(conf, headers)
    day_empty = any(o.get("window") == "day" and o.get("remaining") == 0 for o in seen.values())
    minute_empty = [o for o in seen.values() if o.get("window") == "minute" and o.get("remaining") == 0]
    if wait > int(conf.get("day_wait_seconds") or DAY_WAIT):
        return "day", 0, "429: the quota of the day (retry after %d s)" % wait
    if day_empty and not minute_empty:
        return "day", 0, "429: the quota of the day (its headers say nothing is left today)"
    if daily and not minute:
        return "day", 0, "429: the quota of the day (it says so)"
    if not wait and minute_empty:
        wait = max([int(o.get("reset") or 0) for o in minute_empty] + [0])
    why = "429: a limit per minute or of concurrency (%s)" % (
        "it says so" if minute else "it does not say it is the day's")
    return "minute", min(max(wait, 0), 120) or 60, why


class Budget:
    """The providers' quotas for one run: ask, and believe the answer (the owner's decision of 2026-12-02). state is
    changed in memory only; delta() is what the run leaves for the job that writes the data branch."""

    def __init__(self, limits=None, state=None, candidate="", now=None, available=None, clock=None,
                 pending=None, release="", behind=()):
        self.limits = limits or load_limits()
        self.limits.setdefault("priority", load_priority(None))
        self.state = state if isinstance(state, dict) and isinstance(state.get("days"), dict) else empty_state()
        self.candidate = str(candidate or "")[:120]
        self.clock = clock or time.time
        self.started = self.clock()
        self.now = now_utc(now)
        self.day = day_of(now)
        # real work first (2026-11-24): this run's class, the work of class 1 or 2 still pending, and a release in
        # preparation or waiting for its signature (release_work: why, or "")
        self.priority = priority_of(self.candidate, self.limits)
        self.pending = sorted({str(c) for c in pending or () if c == UNKNOWN or priority_of(c, self.limits) <= UPDATE})
        self.release = _text(release, 300)
        self.behind = sorted({str(c) for c in behind})         # long_retried: the updates that ask after the others
        self.available = tuple(available) if available is not None else NAMES
        self.calls = []                 # [(provider, requests, tokens, purpose)] of this run
        self.recent = {}                # provider -> [(time, requests, tokens)] for the limits per minute
        self.blocked_until = {}         # provider -> time: a 429 with a short retry-after
        self.skipped = {}
        self.result = ""
        self.last_429 = {}              # provider -> (scope, wait, why) of its last 429 in this run

    def conf(self, provider):
        return self.limits["providers"].get(provider) or dict(FALLBACK)

    def day_for(self, provider):
        """The key of the provider's own day in quota.json (provider_day)."""
        return provider_day(self.conf(provider), self.now)

    def _p(self, provider):
        return _prov(self.state, self.day_for(provider), provider)

    def used(self, provider):
        p = self._p(provider)
        return p["requests"], p["tokens"]

    def moment(self):
        """Now, in seconds since 1970 (the run's start and the time it has run)."""
        return int(self.now.timestamp() + max(0, self.clock() - self.started))

    def _mark(self, p, field):
        """The mark of the field, or "" once it is old enough to be checked again (mark_expired)."""
        why = p.get(field) or ""
        if why and mark_expired(why, p.get(field + "_at"), self.moment()):
            return ""
        return why

    def spent(self, provider):
        """Why the provider said its quota is over, until its reset, for this run's class ("" when it did not): a
        429 that work of class 3 or 4 got spends it only for classes 3 and 4 (spent_low), never for security fixes
        and real updates. A mark older than SPENT_RECHECK is checked again with one request (mark_expired)."""
        p = self._p(provider)
        if self.priority >= CI and self._mark(p, "spent_low"):
            return self._mark(p, "spent") or self._mark(p, "spent_low")
        return self._mark(p, "spent")

    def _set_mark(self, p, field, why):
        p[field] = str(why)[:120]
        p[field + "_at"] = self.moment()

    # --- the provider's limit per minute (a request larger than it is refused at once) ---
    def last_seen(self, provider, kind, window):
        """The limit the provider itself said most recently (its headers, its 429's own numbers) in the days
        AUTOMAT's memory keeps, or None. 2026-11-27, the owner: what AUTOMAT learns of a provider's real limit
        replaces the estimate of tools/ai-quota.json for the next days too, not only for the day it was read."""
        # what its headers said comes first: a limit learned from an error's words is of the one model that was
        # asked (2026-11-28), the headers' of every answer; a learned one only when no header said it
        for learned in (False, True):
            for day in sorted(self.state.get("days") or {}, reverse=True):
                row = ((self.state["days"][day].get("providers") or {}).get(provider) or {})
                obs = (row.get("observed") or {}).get(kind) or {}
                if obs.get("window") == window and isinstance(obs.get("limit"), int) and not isinstance(
                        obs.get("limit"), bool) and obs["limit"] > 0 and bool(obs.get("learned")) == learned \
                        and not stale_reading(obs):
                    return obs["limit"]
        return None

    def limit_source(self, provider, kind="tokens"):
        """Where the limit a minute comes from, for the log: ", said by <model>'s answer on <day>", ", the data file's",
        or "" (2026-11-30: a low value read once kept Groq unasked for days, and no log said where it came from)."""
        obs = (self._p(provider).get("observed") or {}).get(kind) or {}
        if obs.get("window") == "minute" and isinstance(obs.get("limit"), int):
            day = "today"
        else:
            obs, day = {}, ""
            for d in sorted(self.state.get("days") or {}, reverse=True):
                row = ((self.state["days"][d].get("providers") or {}).get(provider) or {})
                o = (row.get("observed") or {}).get(kind) or {}
                if o.get("window") == "minute" and isinstance(o.get("limit"), int):
                    obs, day = o, d
                    break
        if not obs:
            return ", the data file's"
        how = "learned from an error" if obs.get("learned") else "its headers"
        return ", %s %s%s" % (how, day, " (model %s)" % obs["model"] if obs.get("model") else " (model not recorded)")

    def minute_limit(self, provider, kind):
        obs = (self._p(provider).get("observed") or {}).get(kind) or {}
        if obs.get("window") == "minute" and isinstance(obs.get("limit"), int) and obs["limit"] > 0 \
                and not stale_reading(obs):
            return obs["limit"]
        seen = self.last_seen(provider, kind, "minute")
        return seen if seen is not None else self.conf(provider).get("%s_per_minute" % kind)

    def account(self, provider, info):
        """What the provider's account says (OpenRouter's GET /api/v1/key): whether it is on the free tier, recorded
        for the signing notice. True when it is; nothing is predicted from it."""
        if provider not in self.limits["providers"]:
            return False
        tier = account_tier(info)
        if tier:
            self._p(provider)["account"] = tier
        return tier == "free"

    def next_reset(self, provider):
        obs = (self._p(provider).get("observed") or {}).get("requests")
        return next_reset(self.conf(provider), self.now, obs)

    # --- real work first (the owner's decision of 2026-11-24) ---
    def paused(self, klass=BACKGROUND):
        """Why work of this class (3 or 4) waits now ("" when it may ask): work of class 1 or 2 is pending or
        retrying; for background work (class 4) also a release in preparation or waiting for its signature. Never
        lifted while it is: real work comes first. An update of the CI or the tools (class 3) never waits for the
        signature, a person's step (the owner, 2026-12-07)."""
        if self.pending:
            if UNKNOWN in self.pending:
                return ("paused for real updates first: the pending security fixes and real updates could not be "
                        "read (unknown), so the background waits")
            return "paused for real updates first: work of class 1 or 2 is pending or retrying (%s)" % _names(
                self.pending)
        if self.release and klass >= BACKGROUND:
            return "paused for the release first: %s" % self.release
        return ""

    def priority_why(self, provider=None, requests=1, tokens=0, purpose="fix", klass=None):
        """"" when work of this class may ask now, else why not: security fixes and real updates (classes 1 and 2)
        always may, an update with many failed rounds after the others (waits_behind); the CI's updates and
        background work (classes 3 and 4) wait while real work is pending, the background also while a release
        waits (paused)."""
        klass = self.priority if klass is None else klass
        if klass <= UPDATE:
            return self.waits_behind() if klass == UPDATE else ""
        why = self.paused(klass)
        return "class %d (%s) waits: %s" % (klass, CLASSES[klass], why) if why else ""

    def waits_behind(self):
        """Why this update, retried many times without a fix (behind), waits now ("" when it may ask): only while
        another security fix or update is pending (the owner, 2026-12-07). Never starved: itself, the others with
        as many failed rounds and a list that could not be read (UNKNOWN) never hold it."""
        me = branch_of(self.candidate)
        if me not in self.behind:
            return ""
        others = [c for c in self.pending if c not in self.behind and c not in (me, UNKNOWN)]
        if not others:
            return ""
        return "%s: many attempts without a fix, it asks after the other updates (%s)" % (me, _names(others))

    def allows(self, provider, tokens, purpose="fix", requests=1):
        """(True, "") when the provider may be asked now, else (False, why). Nothing is predicted: a provider is
        asked until it answers that its quota is over (spent, until its reset). Only the request's own size is
        checked against the provider's limit per minute, which would refuse it at once."""
        if provider not in self.limits["providers"]:
            return False, "not a provider of AUTOMAT"
        why = self.spent(provider)
        if why:
            return False, "spent today (%s): asked again after its reset (%s UTC)" % (
                why, self.next_reset(provider).strftime("%Y-%m-%d %H:%M"))
        why = self.priority_why(provider, requests, tokens, purpose)
        if why:
            return False, why
        per_minute = self.minute_limit(provider, "tokens")
        if per_minute is not None and int(tokens or 0) > per_minute:
            return False, "the request is larger than its limit per minute (%d tokens, %d a minute%s)" % (
                int(tokens), per_minute, self.limit_source(provider))
        return True, ""

    def wait_seconds(self, provider, tokens, requests=1):
        """Seconds until the provider's limit per minute has room for this request (0: now)."""
        now = self.clock()
        wait = max(0, self.blocked_until.get(provider, 0) - now)
        recent = [(t, r, k) for t, r, k in self.recent.get(provider, []) if now - t < 60]
        self.recent[provider] = recent
        for kind, need, index in (("requests", requests, 1), ("tokens", tokens, 2)):
            limit = self.minute_limit(provider, kind)
            if limit is None:
                continue
            used = sum(x[index] for x in recent)
            if used + need > limit and recent:
                # the oldest calls leave the window one after the other
                free, acc = 0, used
                for t, r, k in recent:
                    acc -= (r if index == 1 else k)
                    free = t + 60 - now
                    if acc + need <= limit:
                        break
                wait = max(wait, free)
        return int(math.ceil(wait))

    def pick(self, names, tokens, purpose="fix", requests=1):
        """The providers of names, in order, that may be asked; the others are remembered with the reason."""
        out = []
        for n in names:
            ok, why = self.allows(n, tokens, purpose, requests)
            if ok:
                out.append(n)
            else:
                self.skipped[n] = why
        return out

    # --- what was asked, and what the provider said ---
    def note(self, provider, tokens, purpose="fix", requests=1, usage=None, headers=None, status=200, body="", model=""):
        """One call (or one session of the agent): counted, and what the answer says is believed: the real token
        count when the answer gives it, its rate-limit headers, a 429 (the day's quota: spent until its reset; a
        minute: waited out) and its retry-after, a 402 (money asked: never again)."""
        if provider not in self.limits["providers"]:
            return
        conf = self.conf(provider)
        real = None
        if isinstance(usage, dict):
            value = usage.get("total_tokens") or usage.get("totalTokenCount")
            if isinstance(value, int) and not isinstance(value, bool) and 0 < value < 10 ** 8:
                real = value
        tokens = int(real if real is not None else max(0, int(tokens or 0)))
        requests = max(0, int(requests))
        p = self._p(provider)
        p["requests"] += requests
        p["tokens"] += tokens
        if self.candidate and purpose == "fix":
            mine = p["by"].setdefault(self.candidate, {"requests": 0, "tokens": 0})
            mine["requests"] = int(mine.get("requests") or 0) + requests
            mine["tokens"] = int(mine.get("tokens") or 0) + tokens
        _add_class(p, self.priority, requests, tokens)
        self.calls.append({"provider": provider, "requests": requests, "tokens": tokens,
                           "purpose": purpose if purpose in PURPOSES else "fix"})
        self.recent.setdefault(provider, []).append((self.clock(), requests, tokens))
        seen = observe(conf, headers)
        for kind, obs in seen.items():
            obs["mark"] = p[kind]
            if model:
                # which model's answer said it (2026-11-30: Groq's limit a minute read as 1,000 tokens on 2026-11-28 kept
                # it unasked for days; a provider's headers are of the one model that answered)
                obs["model"] = str(model)[:80]
            # when it was read, so that a reset of the day can be placed in time (next_reset)
            obs["at"] = int(self.now.timestamp() + max(0, self.clock() - self.started))
            p["observed"][kind] = obs
            if obs.get("window") == "day" and obs.get("remaining") == 0:
                self._set_mark(p, "spent", "its own headers say nothing is left today")
            if obs.get("window") == "minute" and obs.get("remaining") == 0 and obs.get("reset"):
                self.blocked_until[provider] = self.clock() + min(obs["reset"], 120)
        if status in (413, 429):
            # a request larger than the provider's limit per minute: its own text gives the limit, learned for the
            # rest of its day (the next request is fitted to it: tools/autofix-reserve.py fitted)
            tpm = learned_minute_tokens(body)
            if tpm:
                p["observed"]["tokens"] = {"limit": tpm, "window": "minute", "mark": p["tokens"], "learned": True,
                                           "at": int(self.now.timestamp() + max(0, self.clock() - self.started))}
        if status == 429:
            # 2026-11-28: Gemini's quota is per model ("...PerDayPerProjectPerModel..."): one model's exhausted day
            # is not the provider's spent day (the next model goes on)
            one_model = per_model(conf, body)
            self.learn(provider, body)
            scope, wait, why = rate_limit_scope(conf, headers, body)
            self.last_429[provider] = (scope, wait, why)
            if one_model:
                pass
            elif scope == "day":
                # work of class 3 or 4 spends it only for itself: security fixes and real updates still ask
                self._set_mark(p, "spent_low" if self.priority >= CI else "spent", why)
            else:
                self.blocked_until[provider] = max(self.blocked_until.get(provider, 0), self.clock() + wait)
        elif status == 402:
            self._set_mark(p, "spent", "it asked for money (not free)")

    def learn(self, provider, body):
        """The limit of tokens a minute the provider's own error names with its value (learned_quotas: Gemini's
        QuotaFailure), kept like a reading of its headers so that the next request is fitted to it. A daily value
        it names is not kept: nothing is predicted from it (the 429 itself says the day is over)."""
        if provider not in self.limits["providers"]:
            return {}
        found = learned_quotas(body)
        p = self._p(provider)
        if found.get("minute_tokens") and (p["observed"].get("tokens") or {}).get("window") != "day":
            p["observed"]["tokens"] = {"limit": found["minute_tokens"], "window": "minute", "mark": p["tokens"],
                                       "learned": True, "at": self.moment()}
        return found

    def mark_spent(self, provider, why):
        """Spent until its reset: for everybody, except a quota answer (429) that work of class 3 or 4 got."""
        if provider in self.limits["providers"]:
            low = self.priority >= CI and "429" in str(why)
            self._set_mark(self._p(provider), "spent_low" if low else "spent", why)

    def delta(self):
        """What this run adds, for the job that writes the data branch (numbers and known names only); each
        provider's use goes to its own day (days)."""
        mine = {n: self._p(n) for n in NAMES if n in self.limits["providers"]}
        return {"schema": SCHEMA, "day": self.day, "days": {n: self.day_for(n) for n in mine},
                "candidate": self.candidate, "calls": self.calls,
                "spent": {n: p.get("spent") for n, p in mine.items() if p.get("spent")},
                "spent_low": {n: p.get("spent_low") for n, p in mine.items() if p.get("spent_low")},
                "spent_at": {n: {f: p.get(f + "_at") for f in ("spent", "spent_low") if p.get(f + "_at")}
                             for n, p in mine.items() if p.get("spent_at") or p.get("spent_low_at")},
                "accounts": {n: p.get("account") for n, p in mine.items() if p.get("account") in ("free", "not-free")},
                "observed": {n: p.get("observed") for n, p in mine.items() if p.get("observed")},
                "skipped": dict(self.skipped), "result": self.result}


def _names(items, most=4):
    """At most `most` names, and how many more."""
    return ", ".join(items[:most]) + (" and %d more" % (len(items) - most) if len(items) > most else "")


def _text(value, limit=160):
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f`<>]+", " ", str(value or ""))).strip()[:limit]


def _count(value, most=10 ** 8):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most else 0


def merge(state, delta, now=None):
    """A run's delta added to the state (checked: only known providers, counts and short texts)."""
    if not isinstance(delta, dict) or delta.get("schema") != SCHEMA:
        return state
    day = str(delta.get("day") or "")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", day) or abs(
            (dt.date.fromisoformat(day) - now_utc(now).date()).days) > 1:
        return state                               # not of today (or yesterday, around midnight)
    days = delta.get("days") if isinstance(delta.get("days"), dict) else {}

    def day_of_provider(name):
        """The provider's own day the run gave, when it is a date of today or yesterday; else the run's day."""
        value = str(days.get(name) or "")
        if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
            try:
                if abs((dt.date.fromisoformat(value) - now_utc(now).date()).days) <= 1:
                    return value
            except ValueError:
                pass
        return day
    candidate = _text(delta.get("candidate"), 120)
    # the class of the run's work, by its branch (the use of each class is counted per day, for the notice)
    klass = priority_of(candidate if re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", candidate) else "", load_limits())
    for call in (delta.get("calls") or [])[:400] if isinstance(delta.get("calls"), list) else ():
        if not isinstance(call, dict) or call.get("provider") not in NAMES:
            continue
        p = _prov(state, day_of_provider(call["provider"]), call["provider"])
        requests, tokens = _count(call.get("requests"), 10 ** 4), _count(call.get("tokens"))
        p["requests"] += requests
        p["tokens"] += tokens
        _add_class(p, klass, requests, tokens)
        if candidate and call.get("purpose") == "fix" and re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", candidate):
            mine = p["by"].setdefault(candidate, {"requests": 0, "tokens": 0})
            mine["requests"] = _count(mine.get("requests")) + requests
            mine["tokens"] = _count(mine.get("tokens")) + tokens
            if len(p["by"]) > 40:
                del p["by"][sorted(p["by"])[0]]
    marks_at = delta.get("spent_at") if isinstance(delta.get("spent_at"), dict) else {}
    for field in ("spent", "spent_low"):
        for name, why in (delta.get(field) or {}).items() if isinstance(delta.get(field), dict) else ():
            if name in NAMES and why:
                p = _prov(state, day_of_provider(name), name)
                p[field] = _text(why, 120)
                at = (marks_at.get(name) or {}).get(field) if isinstance(marks_at.get(name), dict) else None
                if isinstance(at, int) and not isinstance(at, bool) and 0 < at < 10 ** 11:
                    p[field + "_at"] = at
    for name, tier in (delta.get("accounts") or {}).items() if isinstance(delta.get("accounts"), dict) else ():
        if name in NAMES and tier in ("free", "not-free"):
            _prov(state, day_of_provider(name), name)["account"] = tier
    for name, seen in (delta.get("observed") or {}).items() if isinstance(delta.get("observed"), dict) else ():
        if name not in NAMES or not isinstance(seen, dict):
            continue
        p = _prov(state, day_of_provider(name), name)
        for kind in ("requests", "tokens"):
            obs = seen.get(kind)
            if not isinstance(obs, dict):
                continue
            # the mark is the count at the reading in that run: here, the count after this run's calls. Only
            # what the reading had: a cap read from the account (no count) must not read as "nothing left"
            row = {"window": "day" if obs.get("window") == "day" else "minute", "mark": p[kind]}
            for field, most in (("limit", 10 ** 10), ("remaining", 10 ** 10), ("reset", 10 ** 7), ("at", 10 ** 11)):
                if isinstance(obs.get(field), int) and not isinstance(obs.get(field), bool):
                    row[field] = _count(obs.get(field), most)
            # 2026-11-30: whether it was learned from an error's words, and which model's answer said it, are kept too
            # (until then "learned" was dropped here, and a limit read from an error came back as the provider's own)
            if obs.get("learned") is True:
                row["learned"] = True
            if isinstance(obs.get("model"), str) and re.fullmatch(r"[A-Za-z0-9._:/-]{1,80}", obs["model"]):
                row["model"] = obs["model"]
            if "limit" in row or "remaining" in row:
                p["observed"][kind] = row
    return bound(state, now)


def ran(state, result, day=None, now=None, component=""):
    """One run of the automatic fix: a provider answered, or none at all was free. component: the branch it worked
    on, for the watchdog (days_unasked): the branches whose runs asked nobody today, and those that were answered."""
    d = _day(state, day or day_of(now))
    d["runs"] += 1
    d["answered" if result == "answered" else "no_provider"] += 1
    component = str(component or "")
    if re.fullmatch(r"automation/[A-Za-z0-9._/-]{1,110}", component):
        field = "answered_for" if result == "answered" else "unasked"
        row = d.get(field) if isinstance(d.get(field), dict) else {}
        row[component] = _count(row.get(component)) + 1
        while len(row) > MAX_UNASKED:
            del row[sorted(row)[0]]
        d[field] = row
    return state


def days_unasked(state, component, now=None):
    """How many days in a row, ending today or yesterday, the automatic fix ran on this branch and asked no provider
    at all (no run of it was answered that day). A day with no run of it breaks the row only when it is older than
    yesterday."""
    today = now_utc(now).date()
    count = 0
    for back in range(KEEP_DAYS):
        d = ((state or {}).get("days") or {}).get((today - dt.timedelta(days=back)).isoformat()) or {}
        unasked = d.get("unasked") if isinstance(d.get("unasked"), dict) else {}
        answered = d.get("answered_for") if isinstance(d.get("answered_for"), dict) else {}
        if answered.get(component):
            break
        if not unasked.get(component):
            if back == 0:
                continue                           # nothing ran on it yet today: yesterday decides
            break
        count += 1
    return count


def stuck(state, now=None, days=UNASKED_DAYS):
    """[(branch, days)] of the work that asked no provider at all for `days` days in a row or more (the watchdog of
    2026-11-25: "niente deve rimanere indietro"), the longest first."""
    names = set()
    for d in ((state or {}).get("days") or {}).values():
        if isinstance(d, dict) and isinstance(d.get("unasked"), dict):
            names.update(str(n) for n in d["unasked"])
    rows = [(n, days_unasked(state, n, now)) for n in sorted(names)]
    return sorted([(n, k) for n, k in rows if k >= days], key=lambda r: (-r[1], r[0]))


def stuck_text(state, now=None, days=UNASKED_DAYS):
    """The watchdog's line for the notices, in Italian (the owner's language), or ""."""
    rows = stuck(state, now, days)
    if not rows:
        return ""
    return ("ATTENZIONE (niente deve rimanere indietro): da %d o più giorni di fila nessun assistente AI è stato "
            "interpellato per: %s. AUTOMAT riprova ogni giorno; questo avviso resta finché qualcuno non viene "
            "interpellato." % (days, ", ".join("%s (%d giorni)" % (_text(n, 120), k) for n, k in rows[:8])))


def summary(limits, state, now=None):
    """Rows for the signing notice: per provider today's use (of its own day), whether it said its quota is over
    and when it resets, the use of the last days, and today's use by real work and by background work."""
    budget = Budget(limits, state, now=now)
    rows = []
    for name in NAMES:
        conf = budget.conf(name)
        used = budget.used(name)
        week = [0, 0]
        for d in state["days"].values():
            p = (d.get("providers") or {}).get(name) or {}
            week[0] += int(p.get("requests") or 0)
            week[1] += int(p.get("tokens") or 0)
        by = budget._p(name).get("classes") or {}

        def of(classes):
            return sum(int((by.get(str(c)) or {}).get("requests") or 0) for c in classes)
        rows.append({"provider": name, "requests": used[0], "tokens": used[1], "spent": budget.spent(name),
                     "reset": budget.next_reset(name).strftime("%Y-%m-%d %H:%M UTC"),
                     "live": bool((budget._p(name).get("observed") or {})),
                     "week_requests": week[0], "week_tokens": week[1],
                     # real work first: today's use of classes 1 and 2, and of the CI's and background work
                     "real_requests": of((SECURITY, UPDATE)), "background_requests": of((CI, BACKGROUND)),
                     "day": budget.day_for(name),
                     "reset_verified": bool((conf.get("reset") or {}).get("verified")),
                     "account": (budget._p(name).get("account") or "")})
    return rows


def background_status(limits, state, memory=None, now=None, available=None, pending=None, klass=BACKGROUND, prs=None,
                      release=""):
    """Whether background work (class 4; or class 3 with klass) may ask a free AI now: {"state": "released" |
    "paused", "why", "pending", "providers": [those that did not say their quota is over]}. Paused while work of
    class 1 or 2 is pending or retrying, or, for class 4, while a release waits (release: release_work's why); else
    released.
    Read by the drill's scheduler (tools/automat-drill.py) before it starts any of the drill's work again. prs: what
    pending_from_prs read of the open pull requests (with "closed": branches whose pull request was closed)."""
    limits = limits or load_limits()
    pending = pending_all(memory, limits, now, prs) if pending is None else list(pending)
    names = tuple(available) if available is not None else NAMES
    budget = Budget(limits, state, "automation/update/drill-" if klass == BACKGROUND else "", now=now,
                    available=names, pending=pending, release=release)
    room = [n for n in names if n in limits["providers"] and not budget.spent(n) and not budget._p(n).get("spent_low")]
    why = budget.paused(klass)
    if why:
        return {"state": "paused", "why": why, "pending": pending, "providers": room}
    return {"state": "released", "why": "no real work is pending and no release waits: background work may ask "
                                        "(%s)" % (", ".join(room) or "every provider said its quota is over today"),
            "pending": pending, "providers": room}


def pending_for_run(memory_path=None, pending_path=None, limits=None):
    """The pending work of class 1 or 2 a run of the automatic fix waits for: the plan's list (pending_path: the
    open pull requests with checks not green and the memory's rows still open, one branch a line; empty: nothing
    pending), else the memory's rows alone. Fail closed: a list that says UNKNOWN (the plan could not read
    GitHub) or that is missing gives the memory's rows and UNKNOWN, so background work pauses; real work never
    waits for it."""
    if pending_path:
        try:
            lines = Path(pending_path).read_text("utf-8").split()
        except OSError:
            lines = [UNKNOWN]
        if UNKNOWN in lines:
            return sorted(set(pending_work(read_json(memory_path), limits)) | {UNKNOWN})
        return sorted({x for x in lines if re.fullmatch(r"automation/[A-Za-z0-9._/-]{1,110}", x)
                       and priority_of(x, limits) <= UPDATE})
    return pending_work(read_json(memory_path), limits)


def read_json(path):
    try:
        return json.loads(Path(path).read_text("utf-8")) if path else None
    except (OSError, ValueError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("merge")
    m.add_argument("--state", required=True)
    m.add_argument("--delta", action="append", default=[])
    r = sub.add_parser("ran")
    r.add_argument("--state", required=True)
    r.add_argument("--result", required=True, choices=("answered", "no-provider"))
    r.add_argument("--component", default="", help="the branch the run worked on (the watchdog: days_unasked)")
    s = sub.add_parser("show")
    s.add_argument("--state", required=True)
    s.add_argument("--limits")
    g = sub.add_parser("gate")
    g.add_argument("--state", required=True)
    g.add_argument("--limits")
    g.add_argument("--provider", required=True)
    g.add_argument("--tokens", type=int, default=0)
    g.add_argument("--requests", type=int, default=1)
    g.add_argument("--purpose", default="fix", choices=PURPOSES)
    g.add_argument("--candidate", default="")
    g.add_argument("--available", default="")
    g.add_argument("--memory", help="AUTOMAT's memory.json: the work of class 1 or 2 still pending")
    q = sub.add_parser("priority")
    q.add_argument("--candidate", default="")
    q.add_argument("--state", default="")
    q.add_argument("--limits")
    q.add_argument("--memory")
    r = sub.add_parser("release")
    r.add_argument("--repo", required=True)
    r.add_argument("--version", required=True, help="main's version (ike/__init__.py)")
    w = sub.add_parser("pending")
    w.add_argument("--repo", required=True)
    w.add_argument("--memory")
    w.add_argument("--limits")
    w.add_argument("--out", help="the JSON {pending, open, closed}; without it the pending branches, comma-separated")
    w.add_argument("--no-runs", action="store_true", help="only the open and closed pull requests (no runs read)")
    a = ap.parse_args(argv)
    if a.cmd == "release":
        print(release_work(a.repo, gh_api, a.version))
        return 0
    if a.cmd == "pending":
        limits = load_limits(a.limits)
        try:
            prs = gather_prs(a.repo, gh_api, read_json(a.memory), limits, runs=not a.no_runs)
        except Exception as e:                   # not read: UNKNOWN (background pauses), and nothing is closed
            print("::warning::the pending work could not be read: %s" % _text(e, 200), file=sys.stderr)
            if not a.out:
                print(UNKNOWN)
            return 1
        prs["all"] = pending_all(read_json(a.memory), limits, None, prs)
        if a.out:
            Path(a.out).write_text(json.dumps(prs, indent=1, sort_keys=True) + "\n", "utf-8")
        else:
            print(",".join(prs["all"]))
        return 0
    if a.cmd == "priority":
        limits = load_limits(a.limits)
        klass = priority_of(a.candidate, limits)
        print("class=%d" % klass)
        print("what=%s" % CLASSES[klass])
        if klass >= CI:
            status = background_status(limits, load_state(a.state) if a.state else empty_state(),
                                       read_json(a.memory), klass=klass)
            print("background=%s" % status["state"])
            if status["why"]:
                print("why=%s" % _text(status["why"], 300))
        return 0
    state = load_state(a.state)
    if a.cmd == "merge":
        for path in a.delta:
            try:
                state = merge(state, json.loads(Path(path).read_text("utf-8")))
            except (OSError, ValueError):
                print("a delta could not be read: skipped")
        Path(a.state).write_text(json.dumps(bound(state), indent=1, sort_keys=True) + "\n", "utf-8")
        print("the quota's record: %d day(s), %d bytes" % (len(state["days"]), len(json.dumps(state))))
        return 0
    if a.cmd == "ran":
        state = ran(state, a.result, component=a.component)
        Path(a.state).write_text(json.dumps(bound(state), indent=1, sort_keys=True) + "\n", "utf-8")
        if a.component and days_unasked(state, a.component) >= UNASKED_DAYS:
            print("::warning title=AUTOMAT watchdog::%s asked no provider for %d days in a row" % (
                _text(a.component, 120), days_unasked(state, a.component)))
        return 0
    limits = load_limits(a.limits)
    if a.cmd == "show":
        for row in summary(limits, state):
            print("%-12s requests %s, tokens %s today%s" % (
                row["provider"], row["requests"], row["tokens"],
                " SPENT until %s: %s" % (row["reset"], row["spent"]) if row["spent"] else ""))
        for name, days in stuck(state):
            print("WATCHDOG: %s asked no provider for %d days in a row" % (name, days))
        return 0
    names = tuple(n for n in a.available.split(",") if n) or None
    memory = read_json(a.memory)
    ok, why = Budget(limits, state, a.candidate, available=names, pending=pending_work(memory, limits),
                     behind=long_retried(memory, limits)).allows(a.provider, a.tokens, a.purpose, a.requests)
    print("%s: %s" % (a.provider, "may be asked" if ok else "not asked: " + why))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
