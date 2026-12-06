#!/usr/bin/env python3
"""The AI providers of the automatic maintenance: their order and limits, in one place.

Only free providers (the owner's decision of 2026-11-22: no billing on Gemini,
Groq, Z.AI, OpenRouter or Antigravity; Kilo Gateway's free models since
2026-12-03, OpenCode's since 2026-12-05, Cline's since 2026-12-06), no local
inference. This file is read, never run, by:

- tools/autofix-agent.py      the Antigravity agent (Gemini), always first: it
                              runs in its own closed room (autofix.yml);
- tools/autofix-reserve.py    the reserves, asked one after the other in the
                              order of RESERVES below;
- tools/provider-check.py     the weekly check (health.yml): every configured
                              provider answers a tiny question, and is free;
- tools/ai-work.py            work that found no free provider waits
                              (retry-later) and is tried again by the daily
                              check, at most RETRY_CAP times.

To change the order of the reserves, a default model, a time limit or the
retry cap, change it here (a person's change: the automatic fix's guard
refuses this file, tools/check-autofix-patch.py). The models can also be set
without a change of code, in the repository variables named below
(AUTOFIX_MODEL, AUTOFIX_GROQ_MODELS, AUTOFIX_ZAI_MODELS,
AUTOFIX_OPENROUTER_MODELS, AUTOFIX_KILO_MODELS, AUTOFIX_OPENCODE_MODELS,
AUTOFIX_CLINE_MODELS; names separated by commas, in order).
"""

# Antigravity (the `agy` CLI with GEMINI_API_KEY): the first to work on a fix.
# AUTOFIX_MODEL comes first, then these free models. The same names serve the Gemini
# API (the reviewers, the weekly check: "Gemini 4 Hydrogen (High)" is gemini-4-hydrogen).
# Read on 2026-11-25 on the providers' own pages: Gemini 4 Hydrogen is the free default
# of Antigravity and the only Gemini that stays on its free plan after 2026-11-30
# (antigravity.google/docs/plans: "Gemini 3.8 Flash until November 30, 2026"); on the
# Gemini API all four are on the free tier (ai.google.dev/gemini-api/docs/pricing; 3.7
# Flash now routes to 3.8 Flash). A model that is no longer offered gives way to the
# next one (tools/autofix-agent.py MODEL_GONE).
GEMINI_MODELS = ("Gemini 4 Hydrogen (High)", "Gemini 3.8 Flash (High)", "Gemini 3.6 Flash (High)",
                 "Gemini 3.5 Flash Lite (High)")
GEMINI_KEY = "GEMINI_API_KEY"
GEMINI_MODELS_VAR = "AUTOFIX_MODEL"
GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"
MODEL_TIMEOUT = 8 * 60          # seconds for one Gemini model (wall clock)
TOTAL_TIMEOUT = 25 * 60         # seconds for all Gemini models together

# In place of an endpoint: a provider asked through its own program, never by an HTTP request of the reserves
OPENCODE_CLI = "opencode-cli:"

# The reserves, in the order they are asked (never together). Each: name,
# endpoint (OpenAI-compatible), key secret, models variable, default models
# (checked 2026-11-19), characters of failure + code sent, tokens of the answer.
RESERVES = (
    # Groq's free plan: 30 requests and 8,000 tokens a minute, 1,000 requests and 200,000
    # tokens a day for each of these models (console.groq.com/docs/rate-limits, read on
    # 2026-11-25): a short message and a modest answer. gpt-oss-120b and -20b are
    # production models; qwen3.8-27b is a preview that "may be discontinued at short
    # notice" (console.groq.com/docs/models)
    ("Groq", "https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY",
     "AUTOFIX_GROQ_MODELS", ("openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"), 14_000, 2_000),
    # 1.1.19, the owner's choice: Z.AI's free GLM Flash models (docs.z.ai/guides/overview/
    # pricing, read on 2026-11-25: GLM-4.7-Flash and GLM-4.5-Flash "Free"; the general endpoint)
    ("Z.AI", "https://api.z.ai/api/paas/v4/chat/completions", "ZAI_API_KEY",
     "AUTOFIX_ZAI_MODELS", ("glm-4.7-flash", "glm-4.5-flash"), 60_000, 6_000),
    # OpenRouter's free models come and go (cohere/north-mini-code:free, openai/gpt-oss-120b:free
    # and qwen/qwen3-coder:free are gone): these were in GET /api/v1/models at zero price on
    # 2026-11-25, and each run rebuilds the list from it (tools/autofix-reserve.py refreshed)
    ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY",
     "AUTOFIX_OPENROUTER_MODELS", ("particle-ai/particle-1:free", "nvidia/nemotron-3-ultra-550b-a55b:free",
                                   "inclusionai/ling-3.2-flash:free", "google/gemma-4-31b-it:free"),
     120_000, 6_000),
    # Kilo Gateway (the owner, 2026-12-03: a fifth free provider, other families of models). Its free models
    # (kilo.ai/docs/gateway/usage-and-billing, read on 2026-12-03: "Models tagged with `:free` have zero cost --
    # usage is tracked but not billed"; GET /api/v1/models gives each one "isFree": true and prices of zero) are
    # asked only when the run's own reading of that list shows them free (CATALOGS: never by name alone; no list,
    # no Kilo). Its free models are rate-limited "by IP address", 200 requests an hour, keyed or not. Admitted
    # on the owner's order of 2026-12-03 ("put it in our chain with the others; if it does not do well we remove
    # it"; "put them all in, we try them all and remove the ones that do not do well"): every candidate
    # (KILO_CANDIDATES), the four that fixed the real test task first (docs/automat/KILO.md)
    ("Kilo", "https://ai-gateway.kilo.ai/api/v1/chat/completions", "KILO_API_KEY",
     "AUTOFIX_KILO_MODELS", ("reflection/beam-contributor", "nvidia/nemotron-3-ultra-550b-a55b:free",
                             "nvidia/nemotron-3.5-super-vl:free", "recursive/flint-v1.1:free",
                             "baidu/ernie-5.5-flash-preview:free"), 120_000, 12_000),
    # OpenCode's free models (the owner, 2026-12-05: a sixth free provider, "put in every free model fit for
    # programming, the strongest first: the drills and AUTOMAT's own work will show which ones are worth keeping").
    # They are served to OpenCode's own program only (opencode.ai/docs: "Free-tier chat models require OpenCode"):
    # no HTTP endpoint here but OPENCODE_CLI, and tools/opencode-cli.py runs the program for each question. Asked
    # only while OpenCode's public list of the run shows them at price zero (CATALOGS; no list, no OpenCode), and
    # every free chat model that list gains is asked too, after these (ALL_FREE). The order is a first guess, the
    # largest and the reasoning ones first; all eleven answered on GitHub at cost zero on 2026-12-05
    # (docs/automat/OPENCODE.md)
    ("OpenCode", OPENCODE_CLI, "OPENCODE_API_KEY",
     "AUTOFIX_OPENCODE_MODELS", ("big-pickle", "deepseek-v4.1-flash-free", "nemotron-3.5-super-vl-free",
                                 "flint-40b-free", "seaglass-alpha-free", "iceman-free", "hy4-flash-free",
                                 "mimo-v2.6-flash-free", "subq-savant-1.4-free", "tinsel-alpha-free",
                                 "nemotron-3.5-lightning-free"), 120_000, 12_000),
    # Cline's free models (a seventh free provider, 2026-12-06), OpenAI-compatible with two needs of its own
    # (ENDPOINT_NEEDS). Its public list gives each model its prices and no word of its own for "free": a model is
    # asked only while the list of the run shows it at price zero AND its name ends in ":free" (CATALOGS,
    # FREE_SUFFIX; no list, no Cline), never a router, an anonymous model, an alias or a model that is not a text
    # chat model (CLINE_NEVER). No model is admitted yet: the candidates are tried on the bench first
    # (CLINE_CANDIDATES), so the automatic fix starts no runner for Cline. Whether a key is served its free
    # models at all is not verified (docs/automat/CLINE.md). The sizes are Kilo's: the same models, by their names
    ("Cline", "https://api.cline.bot/api/v1/chat/completions", "CLINE_API_KEY",
     "AUTOFIX_CLINE_MODELS", (), 120_000, 12_000),
)
RESERVES_TIMEOUT = 12 * 60      # seconds for all reserves together

# OpenRouter and Cline sell most models: only their ":free" variants may be used. A model
# without the suffix, also one set in AUTOFIX_OPENROUTER_MODELS or AUTOFIX_CLINE_MODELS, is
# refused (tools/autofix-reserve.py chain(), tools/provider-check.py), and the weekly
# check also asks OpenRouter's own price list and key (a name alone proves
# nothing; Cline's price list is read at every run: CLOSED).
FREE_SUFFIX = {"OpenRouter": ":free", "Cline": ":free"}
# OpenRouter's Free Models Router "falls back only to other free models"
# (openrouter.ai/docs/guides/routing/model-variants/free). It picks a free model at random,
# so a fix is not reproducible: only the last resort, and only when the run's own listing of
# OpenRouter's models shows it at zero price (tools/autofix-reserve.py refreshed)
FREE_ROUTER = "openrouter/free"
OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
OPENROUTER_KEY_INFO = "https://openrouter.ai/api/v1/key"
KILO_MODELS = "https://ai-gateway.kilo.ai/api/v1/models"
OPENCODE_MODELS = "https://opencode.ai/zen/v1/models"       # public: read without a key
CLINE_MODELS = "https://api.cline.bot/api/v1/ai/cline/models"

# The providers whose own price list is read at every run (tools/autofix-reserve.py refreshed) and every week
# (tools/provider-check.py): a model is asked only while that list shows it free. Kilo fails closed: when its list
# cannot be read, no Kilo model is asked (its free models carry no common suffix: "reflection/beam-contributor" is
# free by its list, "recursive/flint-v1.1" is the paid twin of "recursive/flint-v1.1:free"), and so does OpenCode
# ("big-pickle" is free, most of its list is sold) and Cline (16 of its 447 models were at price zero on 2026-12-06).
CATALOGS = {"OpenRouter": OPENROUTER_MODELS, "Kilo": KILO_MODELS, "OpenCode": OPENCODE_MODELS, "Cline": CLINE_MODELS}
CLOSED = ("Kilo", "OpenCode", "Cline")
# The lists the reserves read without the key: Cline's is public (read so on 2026-12-06), and a key is sent only
# where it is needed (OpenCode's public list is read by its own tool, without the key too)
KEYLESS = ("Cline",)
# The providers whose every free model is asked, the ones their list gains included (OpenRouter: two of them at
# most; Kilo: none that was not admitted)
ALL_FREE = ("OpenCode",)
# Kilo's routers pick a model by themselves (kilo.ai/docs: "Auto Free may route your requests to providers that log
# prompts"; kilo-auto/small and others may pick a paid model): never asked, so that no request can land on a paid one
KILO_NEVER = ("kilo-auto/", "openrouter/")
# Kilo's free models on trial (its list on 2026-12-03, families AUTOMAT does not use yet first): the bench asks
# them one at a time (automat-bench.yml, the input "models"); the weekly check asks the first free one a tiny
# question while none is admitted. Not asked by the automatic fix until moved into RESERVES.
KILO_CANDIDATES = ("reflection/beam-contributor", "baidu/ernie-5.5-flash-preview:free",
                   "nvidia/nemotron-3-ultra-550b-a55b:free", "recursive/flint-v1.1:free",
                   "nvidia/nemotron-3.5-super-vl:free")
# Never asked of Cline, by name, whatever its list or the variable says: OpenRouter's routers pick a model by
# themselves ("openrouter/free" is in its list at price zero), a "stealth/" model is anonymous (no maker answers
# for it, and it is at price zero without ":free"), a "~" name is an alias that changes model
# ("~recursive/flint-latest:free"), and Lyria makes music (at price zero too)
CLINE_NEVER = ("openrouter/", "stealth/", "~", "google/lyria-")
# Cline's free models on trial: every model of its list of 2026-12-06 that is at price zero, ends in ":free" and
# can write a fix (tools/autofix-reserve.py cline_free), in the order of that list, which is no ranking. The bench
# asks them one at a time (automat-bench.yml, the input "cline_models"); the weekly check asks the first free one
# a tiny question while none is admitted. Not asked by the automatic fix until moved into RESERVES.
CLINE_CANDIDATES = ("recursive/flint-v1.1:free", "baidu/ernie-5.5-flash-preview:free",
                    "particle-ai/particle-1:free", "nvidia/nemotron-3.5-super-vl:free",
                    "nvidia/nemotron-3.5-lightning:free", "nvidia/nemotron-3-ultra-550b-a55b:free",
                    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "google/gemma-4-26b-a4b-it:free",
                    "google/gemma-4-31b-it:free")
NEVER = {"Kilo": KILO_NEVER, "Cline": CLINE_NEVER}
CANDIDATES = {"Kilo": KILO_CANDIDATES, "Cline": CLINE_CANDIDATES}

# What one endpoint needs that the others do not, in one place (read by tools/autofix-reserve.py ask and
# tools/provider-check.py tiny; an endpoint that is not here needs nothing). Cline (its API's documentation, read
# on 2026-12-06): "stream" is true unless the request says false, and the answer would then be a stream of events,
# not the one JSON object that is read; an answer in one piece has the OpenAI shape only with the documented
# header "X-Response-Format: openai" (without it the completion is inside "data", next to a field "success").
# "free_refused": the statuses that say its free models are not served to a key (one page of its documentation:
# "Free model usage is not supported through the Cline API"; another shows a key asking a free model): Cline is
# then left alone as not free here, never asked for a new key (a refused key is 401)
ENDPOINT_NEEDS = {
    "api.cline.bot/": {"body": {"stream": False}, "headers": {"X-Response-Format": "openai"},
                       "free_refused": (403,)},
}
NO_NEEDS = {"body": {}, "headers": {}, "free_refused": ()}

# Work that found no free provider at all (every one busy, out of quota, or
# unavailable): it stays in the maintenance ledger as "retry-later", with its
# branch and its attempts, and the daily check starts it again after
# RETRY_HOURS. After RETRY_CAP such tries it waits for the owner, who is told
# once (tools/ai-work.py).
RETRY_HOURS = 24
RETRY_CAP = 5

# Fixes of one failure (the owner's decision of 2026-11-22: "more attempts and other free
# providers if needed"). Each attempt is a new run of the automatic fix with a fresh context:
# only the earlier fix, the new test logs and its summary go in, as data; the tests run again
# after each (Tests, Security, Arch Linux on the branch). On the isolated candidates of the full
# chain (automation/update/<id>, automation/builder/<id>, automation/update/arch-testing-<date>)
# attempt n starts with the n-th provider of all_names(), round robin, so after a fix that did
# not pass another free provider and model family tries first; at FIX_ATTEMPTS the branch is
# kept, the maintenance ledger says needs-person and the owner is told once. On main, the
# automatic fix's branch, the daily candidate and the security branches FIX_ATTEMPTS_MAIN
# (tools/autofix-plan.py MAX_ATTEMPTS), Antigravity first each time.
# The owner, 2026-11-30: "le AI e tutte le loro quote devono andare sempre prima agli aggiornamenti veri
# finché non li risolvono": a real update may use as many attempts a day as the drill (the quotas are the
# limit), and the drill waits until every real update is done and green (tools/ai-quota.py pending_all).
FIX_ATTEMPTS = 32
FIX_ATTEMPTS_MAIN = 2


def first_provider(attempt):
    """The provider attempt n (1, 2, ...) of an isolated candidate starts with."""
    names = all_names()
    return names[(max(1, int(attempt)) - 1) % len(names)]


def reserve_names():
    return tuple(r[0] for r in RESERVES)


def all_names():
    """Every provider, in the order a fix asks them."""
    return ("Antigravity",) + reserve_names()


def endpoint_needs(url):
    """What the endpoint of this address needs of its own (ENDPOINT_NEEDS): "body", "headers", "free_refused"."""
    return next((needs for host, needs in ENDPOINT_NEEDS.items() if host in str(url)), NO_NEEDS)


def is_free_model(provider, model):
    """False for a model the provider would charge for, by the rule above
    (a name: the weekly check verifies the price too)."""
    suffix = FREE_SUFFIX.get(provider)
    if provider == "OpenRouter" and model == FREE_ROUTER:
        return True
    if str(model).startswith(NEVER.get(provider, ())):
        return False
    return bool(model) and (not suffix or model.endswith(suffix))


# The providers' new free models, found each week by tools/provider-check.py (discover) and passed to the automatic
# fix as AUTOFIX_DISCOVERED ("Provider:model|model;Provider:model"): asked after the configured models, so a model
# a provider adds (a new Gemini, a new Groq model) is used without a change here, and one it retires costs one
# failed request. AUTOMAT block 2, 2026-11-27.
DISCOVERED_VAR = "AUTOFIX_DISCOVERED"
_SAFE_ID = __import__("re").compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{1,80}$")


def discovered(env=None, provider=None):
    """{provider: [model ids]} of AUTOFIX_DISCOVERED (or one provider's list); anything else ignored."""
    import os
    text = (env if env is not None else os.environ).get(DISCOVERED_VAR) or ""
    out = {}
    for part in str(text).split(";"):
        name, _, models = part.partition(":")
        if name in all_names() and name not in CATALOGS:
            ok = [m for m in models.split("|") if _SAFE_ID.match(m)][:4]
            if ok:
                out[name] = ok
    return out.get(provider, []) if provider else out


# Gemini through its own API, asked by the reserves (2026-11-28): the Antigravity CLI never worked in the closed
# room of the workflow (it looks up other names, which the firewall refuses: "temporary" on 2026-11-25, a timeout
# on 2026-11-28, about 150 refused lookups each time). The API is the one the reviewers already use.
GEMINI_OPENAI = GEMINI_API + "/openai/chat/completions"
GEMINI_BUDGET = 250_000         # characters of failure + code sent: ike/window.py whole, and fast enough
GEMINI_TOKENS = 8_000


def gemini_api_id(name):
    """The Gemini API's id of a model name of the CLI: "Gemini 3.8 Flash (High)" -> "gemini-3.8-flash"."""
    return "-".join(str(name).split("(")[0].strip().lower().split())


def gemini_cli_name(model_id):
    """The Antigravity CLI's name of a Gemini API id: "gemini-4-neon" -> "Gemini 4 Neon (High)"."""
    words = str(model_id).split("-")
    return " ".join(w if w[:1].isdigit() else w.capitalize() for w in words) + " (High)"
