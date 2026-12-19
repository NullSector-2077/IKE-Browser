#!/usr/bin/env python3
"""The AI providers of the automatic maintenance: their order and limits, in one place.

Only free providers (the owner's decision of 2026-11-22: no billing on Gemini,
Groq, Z.AI, OpenRouter or Antigravity; Kilo Gateway's free models since
2026-12-03, OpenCode's since 2026-12-05, Cloudflare Workers AI's free daily
allocation since 2026-12-06, Routeway's ":free" models and BeatAPI's "-free"
models since 2026-12-19), no local inference. This file is read,
never run, by:

- tools/autofix-agent.py      the Antigravity agent (Gemini), always first: it
                              runs in its own closed room (autofix.yml);
- tools/autofix-reserve.py    the reserves, asked one after the other in the
                              order of RESERVES below;
- tools/provider-check.py     the weekly check (health.yml): every configured
                              provider answers a tiny question, and is free;
- tools/ai-work.py            work that found no free provider is
                              "retrying" and is tried again by the daily
                              check, every day, with no cap.

To change the order of the reserves, a default model, a time limit or the
retry wait, change it here (a person's change: the automatic fix's guard
refuses this file, tools/automat-rules.py). The models can also be set
without a change of code, in the repository variables named below
(AUTOFIX_MODEL, AUTOFIX_GROQ_MODELS, AUTOFIX_ZAI_MODELS,
AUTOFIX_OPENROUTER_MODELS, AUTOFIX_KILO_MODELS, AUTOFIX_OPENCODE_MODELS,
AUTOFIX_CLOUDFLARE_MODELS, AUTOFIX_ROUTEWAY_MODELS, AUTOFIX_BEATAPI_MODELS;
names separated by commas, in order).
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
TOTAL_TIMEOUT = 25 * 60         # seconds for all Gemini models together

# In place of an endpoint: a provider asked through its own program, never by an HTTP request of the reserves
OPENCODE_CLI = "opencode-cli:"

# Cloudflare Workers AI: its address names the account, whose id is the secret ACCOUNTS names (endpoint)
CLOUDFLARE_AI = "https://api.cloudflare.com/client/v4/accounts/{account}/ai"
ACCOUNTS = {"Cloudflare": "CLOUDFLARE_ACCOUNT_ID"}
# Cloudflare's text models of its free allocation fit for code (the four withdrawn on 2026-11-20 and those its list
# marks for the paid plan are not here). Like every provider's, they take turns as the first one asked
# (tools/autofix-reserve.py _in_turn): no ranking decides who is asked first (2026-12-07)
CLOUDFLARE_MODELS = ("@cf/zai-org/glm-4.7-flash", "@cf/openai/gpt-oss-120b", "@cf/qwen/qwen3.8-27b",
                     "@cf/google/gemma-4-26b-a4b-it", "@cf/meta/llama-4-scout-17b-16e-instruct",
                     "@cf/openai/gpt-oss-20b", "@cf/mistralai/mistral-small-3.1-24b-instruct",
                     "@cf/qwen/qwen2.5-coder-32b-instruct")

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
    # it"; "put them all in, we try them all and remove the ones that do not do well"): these five, taking
    # turns as the first one asked (docs/automat/KILO.md)
    ("Kilo", "https://ai-gateway.kilo.ai/api/v1/chat/completions", "KILO_API_KEY",
     "AUTOFIX_KILO_MODELS", ("reflection/beam-contributor", "nvidia/nemotron-3-ultra-550b-a55b:free",
                             "nvidia/nemotron-3.5-super-vl:free", "recursive/flint-v1.1:free",
                             "baidu/ernie-5.5-flash-preview:free"), 120_000, 12_000),
    # OpenCode's free models (the owner, 2026-12-05: a sixth free provider, "put in every free model fit for
    # programming, the strongest first"; AUTOMAT's real work shows which ones are worth keeping).
    # They are served to OpenCode's own program only (opencode.ai/docs: "Free-tier chat models require OpenCode"):
    # no HTTP endpoint here but OPENCODE_CLI, and tools/opencode-cli.py runs the program for each question. Asked
    # only while OpenCode's public list of the run shows them at price zero (CATALOGS; no list, no OpenCode), and
    # every free chat model that list gains is asked too, after these (ALL_FREE). They take turns as the first one
    # asked, as every provider's do; all eleven answered on GitHub at cost zero on 2026-12-05
    # (docs/automat/OPENCODE.md)
    ("OpenCode", OPENCODE_CLI, "OPENCODE_API_KEY",
     "AUTOFIX_OPENCODE_MODELS", ("big-pickle", "deepseek-v4.1-flash-free", "nemotron-3.5-super-vl-free",
                                 "flint-40b-free", "seaglass-alpha-free", "iceman-free", "hy4-flash-free",
                                 "mimo-v2.6-flash-free", "subq-savant-1.4-free", "tinsel-alpha-free",
                                 "nemotron-3.5-lightning-free"), 120_000, 12_000),
    # Cloudflare Workers AI (the owner, 2026-12-06: a seventh free provider). 10,000 neurons a day are free, and on
    # the Workers Free plan nothing more can be bought: past them the service answers 429, code 3036
    # (developers.cloudflare.com/workers-ai/platform/pricing, read on 2026-12-06: "Workers Free ... N/A - Upgrade to
    # Workers Paid"). Asked only while each run proves the account on that plan and the model in its own list of the
    # run, never one of the models that require the paid plan (CATALOGS, tools/autofix-reserve.py cloudflare_free).
    # The endpoint names the account (ACCOUNTS). Neurons are few and priced per model: smaller requests than the
    # others', the strong models that cost fewest neurons first (docs/automat/CLOUDFLARE.md)
    ("Cloudflare", CLOUDFLARE_AI + "/v1/chat/completions", "CLOUDFLARE_API_TOKEN",
     "AUTOFIX_CLOUDFLARE_MODELS", CLOUDFLARE_MODELS, 60_000, 6_000),
    # Routeway (the owner, 2026-12-19: an eighth free provider). Its free models carry ":free" and cost nothing
    # (docs.routeway.ai/getting-started/models, read on 2026-12-19: "$0.00 -- all tokens are free"; a model without
    # the suffix is sold and needs a balance): asked only while the run's own reading of its list shows the model
    # at price zero in and out (CATALOGS, tools/autofix-reserve.py routeway_free; no list, no Routeway), and every
    # free model that list gains is asked too (ALL_FREE: its free models "can be removed at any time"). These six
    # were its whole free list on 2026-12-19, one model in six variants with a context of 62,000 tokens: the
    # request is fitted to it (docs/automat/ROUTEWAY.md)
    ("Routeway", "https://api.routeway.ai/v1/chat/completions", "ROUTEWAY_API_KEY",
     "AUTOFIX_ROUTEWAY_MODELS", ("gemma-4-26b-a4b-it-chimerax:free", "gemma-4-26b-a4b-it-darksoul:free",
                                 "gemma-4-26b-a4b-it-luminous:free", "gemma-4-26b-a4b-it-meromero:free",
                                 "gemma-4-26b-a4b-it-moonlight:free", "gemma-4-26b-a4b-it-musica:free"),
     90_000, 6_000),
    # BeatAPI (the owner, 2026-12-19: a ninth free provider). Its free models are separate ids that end in "-free"
    # and have "no per-token price" (docs.beatapi.io/free-models, read on 2026-12-19); the same id without the
    # suffix is the paid sibling, "a separate, billable request". Asked only while the run's own reading of its
    # public catalogue shows the id in the family "free" with no price (CATALOGS, tools/autofix-reserve.py
    # beatapi_free; no list, no BeatAPI). Only these three, its whole free list that day: the catalogue gives no
    # context window for a free id, so a model it gains is not admitted by itself, and the request is kept small.
    # The host is the one its docs give for text requests ("not subject to Cloudflare's 100-second limit"); the
    # catalogue is served by api.beatapi.io only (docs/automat/BEATAPI.md). Room for 12,000 tokens, as Kilo's:
    # its three models reason first, no switch turns that off on a free id, and with 6,000 the reasoning took
    # all of it in the first real round (JAMS.md 44; its docs: "raise the value when you see length")
    ("BeatAPI", "https://direct.beatapi.io/v1/chat/completions", "BEATAPI_API_KEY",
     "AUTOFIX_BEATAPI_MODELS", ("glm-5.3-flash-free", "deepseek-v4.1-flash-free", "hy4-flash-free"),
     60_000, 12_000),
)
RESERVES_TIMEOUT = 12 * 60      # seconds for all reserves together

# OpenRouter, Routeway and BeatAPI sell most models: only their free variants
# (":free", BeatAPI's "-free") may be used. A model without the suffix, also
# one set in the provider's variable, is refused (tools/autofix-reserve.py
# chain(), tools/provider-check.py), and the provider's own price list is
# asked too (a name alone proves nothing).
FREE_SUFFIX = {"OpenRouter": ":free", "Routeway": ":free", "BeatAPI": "-free"}
# OpenRouter's Free Models Router "falls back only to other free models"
# (openrouter.ai/docs/guides/routing/model-variants/free). It picks a free model at random,
# so a fix is not reproducible: only the last resort, and only when the run's own listing of
# OpenRouter's models shows it at zero price (tools/autofix-reserve.py refreshed)
FREE_ROUTER = "openrouter/free"
OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
OPENROUTER_KEY_INFO = "https://openrouter.ai/api/v1/key"
KILO_MODELS = "https://ai-gateway.kilo.ai/api/v1/models"
OPENCODE_MODELS = "https://opencode.ai/zen/v1/models"       # public: read without a key
ROUTEWAY_MODELS = "https://api.routeway.ai/v1/models"
BEATAPI_MODELS = "https://api.beatapi.io/v1/text/models"    # public: its catalogue, one entry per model

# The providers whose own price list is read at every run (tools/autofix-reserve.py refreshed) and every week
# (tools/provider-check.py): a model is asked only while that list shows it free. Kilo fails closed: when its list
# cannot be read, no Kilo model is asked (its free models carry no common suffix: "reflection/beam-contributor" is
# free by its list, "recursive/flint-v1.1" is the paid twin of "recursive/flint-v1.1:free"), and so does OpenCode
# ("big-pickle" is free, most of its list is sold), and Routeway and BeatAPI (a free name alone proves nothing).
# Cloudflare's text models of the account, its prices and whether a model needs the paid plan (with the key)
CLOUDFLARE_LIST = CLOUDFLARE_AI + "/models/search?task=Text%20Generation&per_page=100"
CATALOGS = {"OpenRouter": OPENROUTER_MODELS, "Kilo": KILO_MODELS, "OpenCode": OPENCODE_MODELS,
            "Cloudflare": CLOUDFLARE_LIST, "Routeway": ROUTEWAY_MODELS, "BeatAPI": BEATAPI_MODELS}
CLOSED = ("Kilo", "OpenCode", "Cloudflare", "Routeway", "BeatAPI")
# The providers whose every free model is asked, the ones their list gains included (OpenRouter: two of them at
# most; Kilo and BeatAPI: none that was not admitted)
ALL_FREE = ("OpenCode", "Routeway")
# Kilo's routers pick a model by themselves (kilo.ai/docs: "Auto Free may route your requests to providers that log
# prompts"; kilo-auto/small and others may pick a paid model): never asked, so that no request can land on a paid one
KILO_NEVER = ("kilo-auto/", "openrouter/")

# Work that found no free provider at all (every one busy, out of quota, or
# unavailable): it stays in the maintenance ledger as "retrying", with its
# branch and its attempts, and the daily check starts it again after
# RETRY_HOURS, every day with no cap (the owner, 2026-12-07). After
# RETRY_NOTE_TRIES such tries the owner gets one informational note; the work
# goes on (tools/ai-work.py).
RETRY_HOURS = 24
RETRY_NOTE_TRIES = 5

# Fixes of one failure (the owner's decision of 2026-11-22: "more attempts and other free
# providers if needed"). Each attempt is a new run of the automatic fix with a fresh context:
# only the earlier fix, the new test logs and its summary go in, as data; the tests run again
# after each. No attempt ends the work: a failing branch is fixed again every day, the free quotas
# the only limit (the owner, 2026-12-07).


_ACCOUNT_ID = __import__("re").compile(r"^[0-9a-f]{32}$")


def endpoint(provider, url, env=None):
    """The provider's real address: Cloudflare's with the account of its secret (ACCOUNTS), "" when that secret is
    missing or is not an account id (the provider is then not asked); any other address as it is."""
    import os
    var = ACCOUNTS.get(provider)
    if not var:
        return url
    account = ((env if env is not None else os.environ).get(var) or "").strip()
    return url.replace("{account}", account) if _ACCOUNT_ID.match(account) else ""


def cloudflare_list(chat_url):
    """Cloudflare's own list of the text models of the account whose chat address this is (CLOUDFLARE_LIST)."""
    account = str(chat_url).split("/accounts/", 1)[-1].split("/", 1)[0]
    return CLOUDFLARE_LIST.replace("{account}", account)


def reserve_names():
    return tuple(r[0] for r in RESERVES)


def all_names():
    """Every provider, in the order a fix asks them."""
    return ("Antigravity",) + reserve_names()


def is_free_model(provider, model):
    """False for a model the provider would charge for, by the rule above
    (a name: the weekly check verifies the price too)."""
    suffix = FREE_SUFFIX.get(provider)
    if provider == "OpenRouter" and model == FREE_ROUTER:
        return True
    if provider == "Kilo" and str(model).startswith(KILO_NEVER):
        return False
    return bool(model) and (not suffix or model.endswith(suffix))


def model_identity(model):
    """The model behind a provider's id, as the id itself says it, so that one model served by two providers counts
    once (the choice's agreement, the reviewer's independence): "Provider / " and the publisher's path dropped, a
    Gemini name written as its API id (gemini_api_id), and a free mark (":free", "-free"). "@cf/openai/gpt-oss-120b"
    and "openai/gpt-oss-120b" are one model. No catalogue: an id that says nothing more stays its own model; "" for
    none."""
    m = gemini_api_id(str(model or "").rpartition(" / ")[2].rsplit("/", 1)[-1])
    return __import__("re").sub(r"[:-]free$", "", m)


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
GEMINI_BUDGET = 250_000         # characters of failure + code sent: the largest module whole, and fast enough
GEMINI_TOKENS = 8_000


def gemini_api_id(name):
    """The Gemini API's id of a model name of the CLI: "Gemini 3.8 Flash (High)" -> "gemini-3.8-flash"."""
    return "-".join(str(name).split("(")[0].strip().lower().split())


def gemini_cli_name(model_id):
    """The Antigravity CLI's name of a Gemini API id: "gemini-4-neon" -> "Gemini 4 Neon (High)"."""
    words = str(model_id).split("-")
    return " ".join(w if w[:1].isdigit() else w.capitalize() for w in words) + " (High)"
