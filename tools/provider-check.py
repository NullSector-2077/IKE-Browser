#!/usr/bin/env python3
"""Every configured AI provider answers, and is free (WP9; no AI here).

Run daily by .github/workflows/health.yml, with the providers' keys in that
one step only. For each provider that has a key (tools/ai-providers.py: the
Gemini API of Antigravity, then the reserves Groq, Z.AI, OpenRouter, Kilo, OpenCode, Cloudflare, Routeway and
BeatAPI):

- the endpoint and the first configured model answer one tiny request
  ("Answer with the word OK.", at most 16 tokens);
- OpenRouter: every configured model must be a ":free" variant (a model
  without the suffix is refused and never asked, also one set in
  AUTOFIX_OPENROUTER_MODELS); its own price list (/api/v1/models) must give
  each one a price of zero, and its key (/api/v1/key) must be on the free tier
  with nothing spent. A name alone proves nothing;
- Kilo: its own list (/api/v1/models) is read; each configured model (none
  named: the admitted ones of RESERVES) must be there with "isFree" and every
  price zero, or it is never asked; no list, no Kilo;
- OpenCode: the same with its public list (a chat model at price zero), and
  the tiny request goes through OpenCode's own program (tools/opencode-cli.py);
- Cloudflare: the same with the account's own list of text models (none that
  requires the paid plan), read only while a model that requires it refuses the
  account (code 5035: the Workers Free plan, where nothing can be charged);
- Routeway: the same with its own list (/v1/models): a ":free" model offered
  now at price zero in and out; the free models its list has gained are asked
  when the configured ones are gone, as a real run asks them (ALL_FREE);
- BeatAPI: the same with its public catalogue (/v1/text/models): a "-free"
  model of the family "free" with no price; only the admitted ones are asked;
- any answer that reports a cost, a paid tier or a billing error (HTTP 402,
  "payment required", "insufficient balance", Z.AI's code 1113, Gemini's
  BILLING_DISABLED...) marks the provider **unavailable**: the automatic fix
  does not ask it (autofix.yml passes AUTOFIX_UNAVAILABLE to the agent and the
  reserves) and the owner is told (the "Automation health" issue).

Groq, Z.AI and Gemini do not say by API whether an account could be charged:
for them "free" rests on the owner's word (no billing on those accounts,
2026-11-22) and is shown as "not provable by API", never as proven.

Keys never leave this file: the output holds provider, model, state, a
reason chosen here (never the text of an answer) and the name of the key's
secret (never its value). The artifact also keeps whether GitHub refuses the
owner's IKE_WORKFLOW_TOKEN (its HTTP code, written by health.yml): the daily
maintenance ledger says plainly which key stops AUTOMAT (last_info,
tools/maintenance-ledger.py).

    provider-check.py check OUT.json [--markdown FILE]
    provider-check.py unavailable --repo OWNER/NAME     (the plan of autofix.yml:
        the providers the last daily check marked unavailable, from its
        artifact "ai-providers", GET calls only; prints "a,b" or nothing)
"""

import argparse
import datetime as dt
import importlib.util
import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ARTIFACT = "ai-providers"
HEALTH = "health.yml"
STATES = ("available", "unavailable", "failing", "busy", "unverified")
FREE_NOT_PROVABLE = "not provable by API: rests on the owner's account without billing"


def _tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"),
                                                  Path(__file__).resolve().parent / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


REGISTRY = _tool("ai-providers")
RESERVE = _tool("autofix-reserve")      # the same request, the same reading of answers and errors


def _request(url, key, opener, data=None, header="Authorization", timeout=60):
    """(status, parsed JSON or None, body text). Never raises for an HTTP error."""
    headers = {"User-Agent": "IKE-provider-check", "Content-Type": "application/json"}
    headers[header] = ("Bearer " + key) if header == "Authorization" else key
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 method="POST" if data is not None else "GET", headers=headers)
    try:
        with opener(req, timeout=timeout) as r:
            text = r.read(8_000_000).decode("utf-8", "replace")
            status = getattr(r, "status", 200) or 200
    except urllib.error.HTTPError as e:
        try:
            text = e.read(20_000).decode("utf-8", "replace") if e.fp is not None else ""
        except Exception:
            text = ""
        status = e.code
    except Exception as e:                  # no answer at all
        return 0, None, type(e).__name__
    try:
        return status, json.loads(text), text
    except ValueError:
        return status, None, text


def _verdict(status, data, text):
    """(state, reason) of one tiny request's answer."""
    if status == 402 or RESERVE.billing_in(text):
        return "unavailable", "a billing error or a paid tier in the answer (HTTP %s)" % status
    if status == 200 and RESERVE.cost_of(data) > 0:
        return "unavailable", "the answer reports a cost"
    if status == 200:
        return "available", "answered"
    if status in (401, 403):
        return "failing", "the key was refused (HTTP %d): make a new one and put it in the secret" % status
    if status in (400, 404, 422):
        return "failing", "the model is unknown there (HTTP %d): set the variable of its models" % status
    if status == 429:
        return "busy", "rate limit or quota of today (HTTP 429): not a fault"
    return "busy", "no answer now (%s): not a fault" % (status or text)


def tiny(url, key, model, opener):
    body = {"model": model, "messages": [{"role": "user", "content": "Answer with the word OK."}],
            "temperature": 0, "max_tokens": 16}
    return _verdict(*_request(url, key, opener, body))


def gemini_id(model):
    """The Gemini API's id of a model the CLI names "Gemini 3.8 Flash (High)":
    "gemini-3.8-flash" (the effort in brackets is the CLI's)."""
    name = model.split("(")[0].strip().lower()
    return "-".join(name.split())


def check_gemini(key, env, opener):
    configured = [m.strip() for m in (env.get(REGISTRY.GEMINI_MODELS_VAR) or "").split(",") if m.strip()]
    model = (configured or list(REGISTRY.GEMINI_MODELS))[0]
    row = {"provider": "Antigravity", "model": model, "free": FREE_NOT_PROVABLE}
    status, data, text = _request(REGISTRY.GEMINI_API + "/models?pageSize=1000", key, opener,
                                  header="x-goog-api-key")
    if status != 200:
        state, reason = _verdict(status, data, text)
        return [dict(row, state=state, reason="the Gemini API's list of models: " + reason)]
    listed = {str(m.get("name", "")).split("/", 1)[-1] for m in (data or {}).get("models", []) if isinstance(m, dict)}
    api = gemini_id(model)
    if api not in listed:
        flash = sorted(m for m in listed if "flash" in m)
        if not flash:
            return [dict(row, state="unverified", reason="the key works, but no Flash model is listed")]
        api = flash[-1]
        row["reason_model"] = "the CLI's name has no id of the same form in the list: %s asked instead" % api
    status, data, text = _request("%s/models/%s:generateContent" % (REGISTRY.GEMINI_API, api), key, opener,
                                  {"contents": [{"parts": [{"text": "Answer with the word OK."}]}],
                                   "generationConfig": {"maxOutputTokens": 16}}, header="x-goog-api-key")
    state, reason = _verdict(status, data, text)
    if status == 429 and "FreeTier" in text:
        row["free"] = "proven: the quota that ran out is the free tier's"
    return [dict(row, state=state, reason=reason)]


def check_openrouter(name, url, key, models, opener):
    rows, free = [], []
    for m in models:
        if REGISTRY.is_free_model(name, m):
            free.append(m)
        else:
            rows.append({"provider": name, "model": m, "state": "unavailable", "free": "no",
                         "reason": "not a :free model: refused, never asked (a variant without :free is paid)"})
    if not free:
        return rows
    status, data, text = _request(REGISTRY.OPENROUTER_MODELS, key, opener)
    prices = {}
    if status == 200 and isinstance(data, dict) and isinstance(data.get("data"), list):
        prices = {m.get("id"): m for m in data["data"] if isinstance(m, dict)}
    usable = []
    for m in free:
        if prices and m not in prices:
            rows.append({"provider": name, "model": m, "state": "failing", "free": "unknown",
                         "reason": "no longer listed by OpenRouter (the chain asks other :free models)"})
        elif prices and not RESERVE.priced_free(prices[m]):
            rows.append({"provider": name, "model": m, "state": "unavailable", "free": "no",
                         "reason": "OpenRouter's price list gives it a price above zero"})
        else:
            usable.append(m)
    account = "not read"
    status, data, text = _request(REGISTRY.OPENROUTER_KEY_INFO, key, opener)
    info = data.get("data") if isinstance(data, dict) else None
    paid = ""
    if status == 200 and isinstance(info, dict):
        if info.get("is_free_tier") is False:
            paid = "the key's account has bought credits (not the free tier)"
        elif _number(info.get("usage")) > 0:
            paid = "the key reports money spent (usage above zero)"
        elif info.get("is_free_tier") is True:
            account = "free tier, nothing spent"
    elif status in (401, 403):
        return rows + [{"provider": name, "model": usable[0] if usable else free[0], "state": "failing",
                        "free": "unknown", "reason": "the key was refused (HTTP %d)" % status}]
    if paid:
        return rows + [{"provider": name, "model": m, "state": "unavailable", "free": "no", "reason": paid}
                       for m in usable]
    if not usable:
        return rows
    state, reason = tiny(url, key, usable[0], opener)
    proof = "proven: :free, priced 0 by OpenRouter, account %s" % account if prices else \
        "by name only (:free): OpenRouter's price list could not be read"
    rows.append({"provider": name, "model": usable[0], "state": state, "reason": reason,
                 "free": proof if state != "unavailable" else "no"})
    return rows


# what the reserves' own tiny question says (tools/autofix-reserve.py _ping_one), as a state and a reason
PING = {"ok": ("available", "answered"),
        "unavailable": ("unavailable", "a billing error or a cost in the answer"),
        "auth": ("failing", "the key was refused: make a new one and put it in the secret"),
        "config": ("failing", "the model is unknown there, or the provider's program is not installed"),
        "quota": ("busy", "rate limit or quota of today: not a fault")}


# what proves a listed provider's model free, when it is not a price of zero
LISTED_FREE = {"Cloudflare": "the Workers Free plan proven today (a model of the paid plan refused), and the model "
                             "in Cloudflare's own list of today",
               "BeatAPI": "in the family \"free\" of BeatAPI's own catalogue of today, with no price"}
# how many free models of one listed provider are asked while each gives no answer now (a provider's first
# candidate answered HTTP 500, and its state stayed unknown for the week)
LISTED_TRIES = 3


def tiny_cli(url, key, model, opener):
    """tiny, for a provider asked through its own program (OpenCode): the reserves' own question."""
    kind = RESERVE._ping_one(url, key, model, opener)
    return PING.get(kind, ("busy", "no answer now (%s): not a fault" % kind))


def check_listed(name, url, key, models, opener):
    """Kilo, OpenCode, Cloudflare, Routeway and BeatAPI (REGISTRY.CLOSED): the provider's own list of models read
    now (the same reading as the automatic fix's, tools/autofix-reserve.py free_catalog: Kilo isFree, every price
    zero, no router; OpenCode a chat model at price zero; Cloudflare a model of its free plan, the plan proven;
    Routeway a ":free" model at price zero; BeatAPI a "-free" model of its free family, with no price); each
    configured model must be free there, and the first free one answers a tiny
    question; one that gives no answer now says nothing of the provider, so the next free one is asked
    (LISTED_TRIES at most). A provider whose every free model is asked (REGISTRY.ALL_FREE) is checked with the
    free models its list has now too, as a real run asks them: its configured ones may all be gone.
    No list, no model of it asked: free unproven."""
    found = RESERVE.free_catalog(key, opener, name, url)
    if found is None:
        return [{"provider": name, "model": models[0], "state": "failing", "free": "unknown",
                 "reason": "its own list of models could not be read%s: no %s model is asked (free unproven)" % (
                     ", or the account is not proven on the free plan" if name == "Cloudflare" else "", name)}]
    free = {mid for mid, _ctx in found}
    rows, usable = [], []
    for m in models:
        if m in free:
            usable.append(m)
        else:
            rows.append({"provider": name, "model": m, "state": "unavailable", "free": "no",
                         "reason": "not free in %s's own list of today (or gone, or a router): never asked" % name})
    if name in REGISTRY.ALL_FREE:
        usable += [mid for mid, _ctx in found if mid not in usable]
    if not usable:
        return rows
    for model in usable[:LISTED_TRIES]:
        state, reason = (tiny_cli if url == REGISTRY.OPENCODE_CLI else tiny)(url, key, model, opener)
        rows.append({"provider": name, "model": model, "state": state, "reason": reason,
                     "free": ("proven: " + LISTED_FREE.get(name, "priced 0 in %s's own list of today" % name))
                     if state != "unavailable" else "no"})
        if state != "busy":
            break
    return rows


def _number(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def check(env=os.environ, opener=urllib.request.urlopen):
    """[{provider, model, state, reason, free}] for each provider with a key."""
    rows = []
    key = (env.get(REGISTRY.GEMINI_KEY) or "").strip()
    if key:
        rows += check_gemini(key, env, opener)
    for name, url, key_var, models_var, default, _budget, _tokens in REGISTRY.RESERVES:
        key = (env.get(key_var) or "").strip()
        url = REGISTRY.endpoint(name, url, env)
        if not key or not url:
            continue
        models = [m.strip() for m in (env.get(models_var) or "").split(",") if m.strip()] or list(default)
        if name in REGISTRY.CLOSED:
            rows += check_listed(name, url, key, models, opener)
            continue
        if name in REGISTRY.FREE_SUFFIX:
            rows += check_openrouter(name, url, key, models, opener)
            continue
        state, reason = tiny(url, key, models[0], opener)
        rows.append({"provider": name, "model": models[0], "state": state, "reason": reason,
                     "free": FREE_NOT_PROVABLE if state != "unavailable" else "no"})
    keys = [(env.get(k) or "").strip() for k in [REGISTRY.GEMINI_KEY] + [r[2] for r in REGISTRY.RESERVES] +
            list(REGISTRY.ACCOUNTS.values())]
    secrets = dict([("Antigravity", REGISTRY.GEMINI_KEY)] + [(r[0], r[2]) for r in REGISTRY.RESERVES])
    for row in rows:                        # nothing of a key, ever: only the name of its secret
        row["secret"] = secrets.get(row["provider"], "")
        for k in keys:
            if k:
                for field in ("reason", "model", "free"):
                    row[field] = str(row.get(field, "")).replace(k, "***")
    return rows


# --- the providers' new models, found by AUTOMAT itself (block 2, 2026-11-27) ------------------------------
# The owner: "AUTOMAT must keep up with how our keys work... update the names of the AI models by itself". Each
# week the providers' own lists of models are read (Gemini API: GET /models; Groq and Z.AI: GET .../models, the
# OpenAI form); a model not configured is asked one tiny question on the owner's key. The keys have no billing
# (the owner's word, 2026-11-22), so a model that answers is free there; Gemini's 429 with "limit: 0" says the
# free tier has none of it. What answered is used by the automatic fix after the configured models
# (AUTOFIX_DISCOVERED); a configured model the provider no longer lists is said in the weekly issue.
# OpenRouter rebuilds its free list at every run already (tools/autofix-reserve.py refreshed).
NOT_TEXT = ("embedding", "image", "tts", "audio", "live", "native", "veo", "imagen", "aqa", "learnlm", "robotics",
            "computer-use", "vision", "whisper", "guard", "safeguard", "playai", "orpheus", "compound", "allam",
            "transcribe", "speech", "ocr", "rerank", "moderation")
GEMINI_NAME = __import__("re").compile(r"^gemini-\d+(?:\.\d+)?(?:-[a-z0-9]+){1,4}$")
SAFE_ID = __import__("re").compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{1,80}$")
TRY_NEW = 4                      # new models asked per provider and week (a request each, at most)
FREE_LIMIT_ZERO = "limit: 0"


def _version(model_id):
    """Sort key: the highest version number first (gemini-4-neon before gemini-3.8-flash)."""
    import re
    nums = [float(x) for x in re.findall(r"(?<![a-z])(\d+(?:\.\d+)?)", model_id)[:2]] or [0.0]
    return [-n for n in nums]


def text_model(model_id):
    low = model_id.lower()
    return bool(SAFE_ID.match(model_id)) and not any(w in low for w in NOT_TEXT)


def listed_models(name, url, key, opener):
    """The ids the provider lists (None when its list cannot be read)."""
    if name == "Antigravity":
        status, data, _text = _request(REGISTRY.GEMINI_API + "/models?pageSize=1000", key, opener,
                                       header="x-goog-api-key")
        if status != 200:
            return None
        out = []
        for m in (data or {}).get("models", []):
            if isinstance(m, dict) and "generateContent" in (m.get("supportedGenerationMethods") or []):
                mid = str(m.get("name", "")).split("/", 1)[-1]
                if GEMINI_NAME.match(mid) and text_model(mid):
                    out.append(mid)
        return out
    status, data, _text = _request(url.rsplit("/chat/completions", 1)[0] + "/models", key, opener)
    if status != 200:
        return None
    return [str(m.get("id")) for m in (data or {}).get("data", []) if isinstance(m, dict) and text_model(str(m.get("id")))]


def ask_new(name, url, key, model, opener):
    """("free", why) when the model answered a tiny question on the key, ("not-free", why), or ("", why)."""
    if name == "Antigravity":
        status, data, text = _request("%s/models/%s:generateContent" % (REGISTRY.GEMINI_API, model), key, opener,
                                      {"contents": [{"parts": [{"text": "Answer with the word OK."}]}],
                                       "generationConfig": {"maxOutputTokens": 16}}, header="x-goog-api-key")
    else:
        body = {"model": model, "messages": [{"role": "user", "content": "Answer with the word OK."}],
                "temperature": 0, "max_tokens": 16}
        status, data, text = _request(url, key, opener, body)
    state, reason = _verdict(status, data, text)
    if state == "available":
        return "free", "answered on the key without billing"
    if status == 429 and FREE_LIMIT_ZERO in (text or ""):
        return "not-free", "the free tier has none of it (limit: 0)"
    if state == "unavailable":
        return "not-free", reason
    return "", reason


def discover(env=os.environ, opener=urllib.request.urlopen, most=TRY_NEW):
    """{"discovered": {provider: [model ids that answered]}, "gone": {provider: [configured ids not listed]},
    "not_free": {provider: [ids]}}. Never a key in it."""
    out = {"discovered": {}, "gone": {}, "not_free": {}}
    jobs = []
    key = (env.get(REGISTRY.GEMINI_KEY) or "").strip()
    if key:
        configured = [m.strip() for m in (env.get(REGISTRY.GEMINI_MODELS_VAR) or "").split(",") if m.strip()]
        jobs.append(("Antigravity", REGISTRY.GEMINI_API, key, [gemini_id(m) for m in configured +
                                                                list(REGISTRY.GEMINI_MODELS)]))
    for name, url, key_var, models_var, default, _budget, _tokens in REGISTRY.RESERVES:
        key = (env.get(key_var) or "").strip()
        if not key or name in REGISTRY.CATALOGS:       # their own lists are read at every run (refreshed)
            continue
        configured = [m.strip() for m in (env.get(models_var) or "").split(",") if m.strip()] or list(default)
        jobs.append((name, url, key, configured))
    for name, url, key, configured in jobs:
        listed = listed_models(name, url, key, opener)
        if listed is None:
            continue
        # a configured model is gone only when its provider's list lacks it (case ignored) AND it does not answer a
        # tiny question either (2026-11-27: Z.AI's list did not name its free GLM Flash models, which answer)
        known = {m.lower() for m in listed}
        gone = [m for m in configured if m.lower() not in known and ask_new(name, url, key, m, opener)[0] != "free"]
        if gone:
            out["gone"][name] = gone
        mine = {m.lower() for m in configured}
        new = sorted((m for m in set(listed) if m.lower() not in mine), key=_version)[:most]
        for m in new:
            verdict, _why = ask_new(name, url, key, m, opener)
            if verdict == "free":
                out["discovered"].setdefault(name, []).append(m)
            elif verdict == "not-free":
                out["not_free"].setdefault(name, []).append(m)
    return out


def discovered_line(info):
    """AUTOFIX_DISCOVERED: "Provider:model|model;Provider:model", only known providers and safe ids."""
    parts = []
    for name, models in sorted((info or {}).get("discovered", {}).items()):
        if name in REGISTRY.all_names() and isinstance(models, list):
            ok = [m for m in models if isinstance(m, str) and SAFE_ID.match(m)][:TRY_NEW]
            if ok:
                parts.append("%s:%s" % (name, "|".join(ok)))
    return ";".join(parts)


def unavailable_of(rows):
    """Providers to skip: one whose every checked model is unavailable (a
    provider with one paid model in the variable and one free model that
    answered stays: the paid one is refused by name anyway)."""
    out = []
    for name in REGISTRY.all_names():
        mine = [r for r in rows if r["provider"] == name]
        if mine and all(r["state"] == "unavailable" for r in mine):
            out.append(name)
    return out


def summary(rows, when=None):
    return {"checked": (when or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "providers": rows, "unavailable": unavailable_of(rows)}


def markdown(info):
    out = ["### The AI providers (weekly check, tools/provider-check.py)", ""]
    if not info["providers"]:
        out.append("No provider has a key: the automatic fix cannot ask anyone.")
        return "\n".join(out) + "\n"
    out += ["| Provider | Model | State | Free | Why |", "|---|---|---|---|---|"]
    for r in info["providers"]:
        out.append("| %s | `%s` | %s | %s | %s |" % (r["provider"], r["model"], r["state"], r.get("free", ""),
                                                   r["reason"]))
    if info["unavailable"]:
        out += ["", "**Not used by the automatic fix until the next weekly check:** %s." % ", ".join(
            info["unavailable"])]
    models = info.get("models") or {}
    for name, ids in sorted((models.get("discovered") or {}).items()):
        out += ["", "**New free models of %s, used after the configured ones:** %s." % (
            name, ", ".join("`%s`" % m for m in ids))]
    for name, ids in sorted((models.get("not_free") or {}).items()):
        out += ["", "New models of %s not on the free plan (not used): %s." % (name, ", ".join("`%s`" % m for m in ids))]
    for name, ids in sorted((models.get("gone") or {}).items()):
        out += ["", "**Configured models of %s no longer offered:** %s." % (name, ", ".join("`%s`" % m for m in ids))]
    return "\n".join(out) + "\n"


# --- for the plan of autofix.yml -------------------------------------------------------------

def gh_api(path, raw=False):
    out = subprocess.run(["gh", "api", path], capture_output=True, check=False)
    if out.returncode:
        raise RuntimeError("gh api %s: %s" % (path, out.stderr.decode("utf-8", "replace").strip()[:200]))
    return out.stdout if raw else json.loads(out.stdout)


TOKEN_FILE = "workflow-token.json"      # health.yml: the HTTP code GitHub gave IKE_WORKFLOW_TOKEN, nothing else


def last_info(repo, api=gh_api):
    """The newest daily check's ai-providers.json (with "token": its TOKEN_FILE, when it has one), or None."""
    runs = api("repos/%s/actions/workflows/%s/runs?per_page=10&status=completed" % (repo, HEALTH))
    for run in runs.get("workflow_runs", []):
        arts = api("repos/%s/actions/runs/%s/artifacts?name=%s" % (repo, run["id"], ARTIFACT)).get("artifacts", [])
        for art in arts:
            if art.get("expired"):
                continue
            data = api("repos/%s/actions/artifacts/%s/zip" % (repo, art["id"]), raw=True)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if "ai-providers.json" not in z.namelist():
                    continue                # the check of the providers stopped that day
                info = json.loads(z.read("ai-providers.json").decode("utf-8"))
                if TOKEN_FILE in z.namelist():
                    info["token"] = json.loads(z.read(TOKEN_FILE).decode("utf-8"))
                return info
    return None


def last_discovered(repo, api=gh_api):
    """AUTOFIX_DISCOVERED of the newest weekly check ("" when there is none)."""
    return discovered_line((last_info(repo, api) or {}).get("models"))


def last_unavailable(repo, api=gh_api):
    """The providers the newest daily check (with its artifact) marked
    unavailable. Nothing when it cannot be read: the runtime checks of each
    answer (a billing error, a cost) still skip a provider that is not free."""
    return [n for n in (last_info(repo, api) or {}).get("unavailable", []) if n in REGISTRY.all_names()]


def main(argv=None, env=os.environ, opener=urllib.request.urlopen):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("out")
    c.add_argument("--markdown")
    u = sub.add_parser("unavailable")
    u.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    d = sub.add_parser("discovered")
    d.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    a = ap.parse_args(argv)
    if a.cmd == "discovered":
        try:
            print(last_discovered(a.repo))
        except Exception as e:
            print("::warning::the new models of the last weekly check could not be read: %s"
                  % str(e)[:200].replace("::", ": "), file=sys.stderr)
            print("")
        return 0
    if a.cmd == "unavailable":
        try:
            names = last_unavailable(a.repo)
        except Exception as e:
            print("::warning::the last weekly check of the providers could not be read: %s"
                  % str(e)[:200].replace("::", ": "), file=sys.stderr)
            names = []
        print(",".join(names))
        return 0
    info = summary(check(env, opener))
    try:
        info["models"] = discover(env, opener)
    except Exception as e:                  # the check of the configured models stands without it
        print("::warning::the providers' new models could not be read: %s" % type(e).__name__, file=sys.stderr)
    Path(a.out).write_text(json.dumps(info, indent=1) + "\n", "utf-8")
    md = markdown(info)
    if a.markdown:
        Path(a.markdown).write_text(md, "utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
