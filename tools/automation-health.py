#!/usr/bin/env python3
"""Weekly check that the automation still works (no AI here).

Called by .github/workflows/health.yml with a GH_TOKEN for `gh api`. It finds
what would otherwise break in silence:

- a daily workflow that has not run for DAYS days (GitHub turns scheduled
  workflows off in a public repository after 60 days without activity; the
  workflow turns them on again before this check);
- a daily workflow whose last RUNS scheduled runs all failed;
- the tests failing on main;
- the GEMINI_API_KEY secret missing (HAS_KEY=false), without which the
  automatic fix cannot start;
- (1.1.18) runs of the automatic fix that failed in the last WAITING days; the
  reserves' secrets GROQ_API_KEY, ZAI_API_KEY (1.1.19), OPENROUTER_API_KEY, KILO_API_KEY,
  OPENCODE_API_KEY, CLOUDFLARE_API_TOKEN with CLOUDFLARE_ACCOUNT_ID, ROUTEWAY_API_KEY and BEATAPI_API_KEY missing
  (HAS_GROQ_KEY, HAS_ZAI_KEY...: the workflow passes only whether they are
  set, never their values); issues of the automatic fix and maintenance pull
  requests waiting for more than WAITING days; main without branch protection;
- (WP9) an AI provider marked unavailable (not free: a billing error, a paid
  tier or a cost in its answer, an OpenRouter model that is not ":free" or is
  priced) or one whose key or model no longer works (PROVIDER_CHECK, written
  by tools/provider-check.py);
- (2026-12-07) what stops AUTOMAT, said plainly (key_problems, also every day
  in the maintenance ledger, tools/maintenance-ledger.py): a provider's key or
  IKE_WORKFLOW_TOKEN refused or expiring (the secret's name, never its value),
  and fewer than FEW_PROVIDERS free providers that work.

With problems it opens (or updates) the issue "Automation health"; without, it
closes that issue. --dry-run only prints.
"""

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

DAYS = 3
RUNS = 3
WAITING = 7
# 1.1.19: the other scheduled checks are watched too (a weekly Arch run or the
# daily security job that failed or stopped told nobody): (days without a
# scheduled run, failed runs in a row) before it is reported
WATCHED = {"daily-check.yml": (DAYS, RUNS), "daily-maintenance.yml": (DAYS, RUNS),
           "security.yml": (DAYS, 2), "arch.yml": (9, 1)}
PING_ADVICE = {"auth": "the key was refused: make a new one and put it in the secret",
               "config": "the model is unknown there: set the variable of its models (docs/MAINTENANCE.md)",
               "toolarge": "the provider refused even a tiny request",
               "unavailable": "it answered with a billing error or a cost: it is not free there"}
TITLE = "Automation health"


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if out.returncode:
        raise RuntimeError("gh %s: %s" % (" ".join(args[:2]), out.stderr.strip()[:300]))
    return out.stdout


def _reader():
    """tools/automerge.py, beside this file: its read of GitHub (GET) is this tool's too, GitHub's passing server
    error read again (JAMS.md 66, 85)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("health_automerge", Path(__file__).with_name("automerge.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.api


api = _reader()


def runs(repo, workflow, query):
    data = api("repos/%s/actions/workflows/%s/runs?per_page=20&%s" % (repo, workflow, query))
    return data.get("workflow_runs", [])


def _when(item):
    return dt.datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))


# the owner's IKE_WORKFLOW_TOKEN (AUTOMAT block 2): said this many days before it expires. GitHub gives a
# token's expiry in the header GitHub-Authentication-Token-Expiration of every answer to it
TOKEN_WARN_DAYS = 21


def token_expiry(text):
    """The expiry GitHub's header gives ("2026-12-31 23:59:59 UTC", or with "+0000"), as a UTC time, or None."""
    text = str(text or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d %H:%M:%S %z", "%Y-%m-%d %H:%M:%S %Z"):
        try:
            when = dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
        return when.replace(tzinfo=dt.timezone.utc) if when.tzinfo is None else when.astimezone(dt.timezone.utc)
    return None


def token_problem(state, now):
    """The line for the owner about IKE_WORKFLOW_TOKEN, or "": state is what the workflow read
    ({"status": HTTP code, "expires": the header's text}), never the token."""
    if not isinstance(state, dict) or state.get("unset"):
        return ""
    status = str(state.get("status") or "")
    if status in ("401", "403"):
        return ("AUTOMAT is stopped: GitHub refuses the repository secret `IKE_WORKFLOW_TOKEN` (HTTP %s), it has "
                "expired or was revoked, so the automation's pushes no longer start the checks. Make a new one and "
                "save it under the same name (docs/MAINTENANCE.md, \"AUTOMAT, part 2\")." % status)
    when = token_expiry(state.get("expires"))
    if when is None:
        return ""
    left = (when - now).days
    if left < TOKEN_WARN_DAYS:
        return ("The repository secret `IKE_WORKFLOW_TOKEN` expires on %s (in %d day(s)): make a new one before "
                "then and save it under the same name, or the automation's pushes stop starting the checks "
                "(docs/MAINTENANCE.md, \"AUTOMAT, part 2\")." % (when.date(), max(left, 0)))
    return ""


# AUTOMAT needs two free providers that work: one writes the fix, one of another provider reviews it
# (tools/ai-review.py); fewer than this many is said while one can still be lost (the owner, 2026-12-07)
FEW_PROVIDERS = 3
WORKING = ("available", "busy")         # tools/provider-check.py: it answered, or only its quota of today is over
REFUSED = "the key was refused"         # tools/provider-check.py's reason for an answer 401 or 403


def refused(row):
    """True for a row of tools/provider-check.py whose provider refused the key (HTTP 401 or 403)."""
    return row.get("state") == "failing" and REFUSED in str(row.get("reason") or "")


def key_problems(providers, token, now):
    """What stops AUTOMAT, said plainly: each provider whose key is refused (the name of its secret, never its
    value), IKE_WORKFLOW_TOKEN refused or expiring (token_problem), fewer than FEW_PROVIDERS free providers that
    work. providers: tools/provider-check.py's rows (none: not checked, nothing said); token: what health.yml
    read of IKE_WORKFLOW_TOKEN."""
    keys = {str(r.get("provider")): str(r.get("secret") or "") for r in providers if refused(r)}
    found = ["AUTOMAT does not ask %s: the provider refuses its key%s (expired or revoked). Make a new one and save "
             "it under the same name." % (name, ", the repository secret `%s`" % secret if secret else "")
             for name, secret in sorted(keys.items())]
    found += [line for line in [token_problem(token, now)] if line]
    working = sorted({str(r.get("provider")) for r in providers if r.get("state") in WORKING})
    if providers and len(working) < FEW_PROVIDERS:
        found.append("Only %d free AI provider(s) work now (%s), fewer than %d. The minimum is 2: one writes the "
                     "fix, one of another provider reviews it%s. The key of another free provider keeps AUTOMAT "
                     "going (docs/MAINTENANCE.md)." % (len(working), ", ".join(working) or "none", FEW_PROVIDERS,
                                                        "; below it AUTOMAT's fixes stop" if len(working) < 2 else ""))
    return found


def problems(now, daily, main_tests, has_key, autofix_runs=(), reserve_keys=None, autofix_issues=(),
             maintenance_prs=(), main_protected=None, unreadable=(), pings=(), born=None, providers=(),
             token=None, models=None):
    """The problems found (a list of lines), from data already fetched."""
    found = []
    for name, items in daily.items():
        days, in_row = WATCHED.get(name, (DAYS, RUNS))
        done = [r for r in items if r.get("status") == "completed"]
        if not done:
            # a check added less than its period ago has had no turn yet (1.1.19)
            if (born or {}).get(name) is None or now - born[name] > dt.timedelta(days=days):
                found.append("`%s` has never run on schedule." % name)
            continue
        last = _when(done[0])
        if now - last > dt.timedelta(days=days):
            found.append("`%s` has not run since %s." % (name, last.date()))
        recent = done[:in_row]
        if len(recent) == in_row and all(r.get("conclusion") == "failure" for r in recent):
            found.append("`%s` failed in its last %d scheduled run(s): %s"
                         % (name, in_row, recent[0]["html_url"]))
    done = [r for r in main_tests if r.get("status") == "completed"]
    if done and done[0].get("conclusion") == "failure":
        found.append("The tests fail on main: %s" % done[0]["html_url"])
    if not has_key:
        found.append("The repository secret `GEMINI_API_KEY` is missing: the automatic fix cannot start.")
    week = dt.timedelta(days=WAITING)
    failed = [r for r in autofix_runs if r.get("conclusion") == "failure" and now - _when(r) <= week]
    if failed:
        found.append("The automatic fix failed %d time(s) in the last %d days (latest: %s)."
                     % (len(failed), WAITING, failed[0]["html_url"]))
    for name, present in (reserve_keys or {}).items():
        if not present:
            found.append("The repository secret `%s` is missing: that reserve of the automatic fix is "
                         "never asked." % name)
    for issue in autofix_issues:
        if "pull_request" not in issue and now - _when(issue) > week:
            found.append("The issue \"%s\" has waited for more than %d days: %s"
                         % (issue.get("title", ""), WAITING, issue.get("html_url", "")))
    for pr in maintenance_prs:
        if now - _when(pr) > week:
            found.append("The pull request \"%s\" (maintenance or a fix) has waited for more than %d days: %s"
                         % (pr.get("title", ""), WAITING, pr.get("html_url", "")))
    if main_protected is False:
        found.append("`main` has no branch protection: Settings, Branches (docs/MAINTENANCE.md).")
    for provider, model, result in pings:
        if result in PING_ADVICE:
            found.append("The reserve %s (%s) did not answer the weekly question: %s."
                         % (provider, model, PING_ADVICE[result]))
    # WP9 (tools/provider-check.py): a provider that is not free, or whose key or
    # model no longer works, is said to the owner; a busy one is not
    for row in providers:
        if row.get("state") == "unavailable":
            found.append("The AI provider %s (%s) is marked unavailable: %s. The automatic fix does not ask it "
                         "until a weekly check finds it free again." % (row.get("provider"), row.get("model"),
                                                                          row.get("reason")))
        elif row.get("state") == "failing" and not refused(row):        # a refused key: key_problems
            found.append("The AI provider %s (%s) does not answer: %s." % (row.get("provider"), row.get("model"),
                                                                           row.get("reason")))
    # AUTOMAT block 2 (tools/provider-check.py discover): a configured model its provider no longer lists
    found_new = (models or {}).get("discovered") or {}
    for name, ids in sorted(((models or {}).get("gone") or {}).items()):
        if isinstance(ids, list) and ids:
            new = found_new.get(name) or []
            found.append("%s no longer offers the configured model(s) %s; %s Claude updates tools/ai-providers.py."
                         % (name, ", ".join("`%s`" % str(m)[:80] for m in ids[:6]),
                            ("meanwhile AUTOMAT uses its new free model(s) %s." % ", ".join(
                                "`%s`" % str(m)[:80] for m in new[:4])) if new else
                            "its other configured models go on meanwhile."))
    found += key_problems(providers, token, now)
    for what in unreadable:
        found.append("Could not check %s." % what)
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    now = dt.datetime.now(dt.timezone.utc)
    daily = {w: runs(a.repo, w, "event=schedule") for w in WATCHED}
    born = {}
    for w in WATCHED:
        try:
            born[w] = _when(api("repos/%s/actions/workflows/%s" % (a.repo, w)))
        except (RuntimeError, ValueError, KeyError):
            pass
    # every run of main, also those the automation started after a merge made
    # by itself (review 2 of 1.1.19, H2: a dispatch was never looked at)
    main_tests = runs(a.repo, "tests.yml", "branch=main")
    unreadable = []

    def fetch(what, default, read):
        try:
            return read()
        except (RuntimeError, ValueError, KeyError) as e:
            print("::warning::%s: %s" % (what, str(e).replace("\n", " ")[:200]))
            unreadable.append(what)
            return default
    since = (now - dt.timedelta(days=WAITING)).date().isoformat()
    autofix_runs = fetch("the runs of the automatic fix", [],
                         lambda: runs(a.repo, "autofix.yml", "created=%3E%3D" + since))
    autofix_issues = fetch("the issues of the automatic fix", [],
                           lambda: api("repos/%s/issues?state=open&labels=autofix&per_page=100" % a.repo))
    maintenance_prs = fetch("the maintenance pull requests", [], lambda: [
        p for p in api("repos/%s/pulls?state=open&per_page=100" % a.repo)
        if p.get("head", {}).get("ref") == "automation/autofix-main"
        or p.get("head", {}).get("ref", "").startswith("chatgpt/")      # a fix that waits blocks the next (H1)
        or any(lb.get("name") == "maintenance" for lb in p.get("labels", []))])
    protected = fetch("the protection of main", None,
                      lambda: bool(api("repos/%s/branches/main" % a.repo)["protected"]))
    keys = {"GROQ_API_KEY": os.environ.get("HAS_GROQ_KEY", "true") == "true",
            "ZAI_API_KEY": os.environ.get("HAS_ZAI_KEY", "true") == "true",
            "OPENROUTER_API_KEY": os.environ.get("HAS_OPENROUTER_KEY", "true") == "true",
            "KILO_API_KEY": os.environ.get("HAS_KILO_KEY", "true") == "true",
            "OPENCODE_API_KEY": os.environ.get("HAS_OPENCODE_KEY", "true") == "true",
            "CLOUDFLARE_API_TOKEN": os.environ.get("HAS_CLOUDFLARE_KEY", "true") == "true",
            "ROUTEWAY_API_KEY": os.environ.get("HAS_ROUTEWAY_KEY", "true") == "true",
            "BEATAPI_API_KEY": os.environ.get("HAS_BEATAPI_KEY", "true") == "true"}
    pings = []
    if os.environ.get("RESERVE_PING"):          # written by the workflow's step before (1.1.19)
        try:
            pings = [tuple(x) for x in json.loads(Path(os.environ["RESERVE_PING"]).read_text("utf-8"))]
        except (OSError, ValueError, TypeError):
            unreadable.append("the answers of the reserves")
    providers, models = [], None
    if os.environ.get("PROVIDER_CHECK"):        # tools/provider-check.py, the step before (WP9)
        if os.environ.get("HAS_KEY", "true") == "true" and not Path(os.environ["PROVIDER_CHECK"]).is_file():
            unreadable.append("whether the AI providers are free (tools/provider-check.py stopped)")
        elif Path(os.environ["PROVIDER_CHECK"]).is_file():
            try:
                info = json.loads(Path(os.environ["PROVIDER_CHECK"]).read_text("utf-8"))
                providers, models = info["providers"], info.get("models")
            except (OSError, ValueError, TypeError, KeyError):
                unreadable.append("whether the AI providers are free (tools/provider-check.py)")
    if os.environ.get("ENGINE_FEATURES") and Path(os.environ["ENGINE_FEATURES"]).is_file():
        try:                                    # tools/engine-features.py, the step before (AUTOMAT block 2)
            unreadable_lines = json.loads(Path(os.environ["ENGINE_FEATURES"]).read_text("utf-8")).get("problems")
            engine_lines = [str(x)[:400] for x in unreadable_lines or ()][:10]
        except (OSError, ValueError, TypeError, AttributeError):
            engine_lines = []
            unreadable.append("whether the engine's features still exist")
    else:
        engine_lines = []
    token = None
    if os.environ.get("TOKEN_CHECK"):           # the workflow's step before: the HTTP code and the expiry header
        try:
            token = json.loads(Path(os.environ["TOKEN_CHECK"]).read_text("utf-8"))
        except (OSError, ValueError, TypeError):
            unreadable.append("when `IKE_WORKFLOW_TOKEN` expires")
    found = problems(now, daily, main_tests, os.environ.get("HAS_KEY", "true") == "true", autofix_runs,
                     keys, autofix_issues, maintenance_prs, protected, unreadable, pings, born, providers, token,
                     models)
    found += engine_lines
    text = ("The weekly check found problems in the automation:\n\n" + "".join("- %s\n" % p for p in found)
            + "\nControllo settimanale: l'automazione ha bisogno di te.\n") if found else ""
    print(text or "Everything works.")
    if a.dry_run:
        return 0
    issues = json.loads(gh("issue", "list", "--repo", a.repo, "--label", "automation-health",
                           "--state", "open", "--json", "number,title"))
    open_issue = next((i["number"] for i in issues if i["title"] == TITLE), None)
    if found:
        gh("label", "create", "automation-health", "--repo", a.repo, "--color", "b60205",
           "--description", "The automation needs the owner", "--force")
        owner = a.repo.split("/")[0]
        text = "@%s: l'automazione ha bisogno di te (chiedi a Claude).\n\n%s" % (owner, text)   # a mail (M7)
        if open_issue:
            gh("issue", "comment", str(open_issue), "--repo", a.repo, "--body", text)
        else:
            try:
                gh("issue", "create", "--repo", a.repo, "--title", TITLE, "--label", "automation-health",
                   "--assignee", owner, "--body", text)
            except RuntimeError:
                gh("issue", "create", "--repo", a.repo, "--title", TITLE, "--label", "automation-health",
                   "--body", text)
    elif open_issue:
        gh("issue", "close", str(open_issue), "--repo", a.repo, "--comment", "Everything works again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
