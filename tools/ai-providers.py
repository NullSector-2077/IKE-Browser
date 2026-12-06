#!/usr/bin/env python3
"""The AI providers of the automatic maintenance: their order and limits, in one place.

Only free providers (the owner's decision of 2026-11-22: no billing on Gemini,
Groq, Z.AI, OpenRouter or Antigravity; Kilo Gateway's free models since
2026-12-03, OpenCode's since 2026-12-05, Cloudflare Workers AI's free daily
allocation since 2026-12-06), no local inference. This file is read,
never run, by:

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
AUTOFIX_CLOUDFLARE_MODELS; names separated by commas, in order).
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

# Cloudflare Workers AI: its address names the account, whose id is the secret ACCOUNTS names (endpoint)
CLOUDFLARE_AI = "https://api.cloudflare.com/client/v4/accounts/{account}/ai"
ACCOUNTS = {"Cloudflare": "CLOUDFLARE_ACCOUNT_ID"}
# Cloudflare's text models of its free allocation fit for code (the four withdrawn on 2026-11-20 and those its list
# marks for the paid plan are not here), in the order of the bench of 2026-12-06 (docs/automat/CLOUDFLARE.md): GLM 4.7
# Flash fixed three cases of three and costs fewest neurons; gpt-oss-120b, Qwen 3.8 and Gemma 4 one each; the others
# none yet, Qwen 2.5 Coder not tried (the smallest context)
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
    # Cloudflare Workers AI (the owner, 2026-12-06: a seventh free provider). 10,000 neurons a day are free, and on
    # the Workers Free plan nothing more can be bought: past them the service answers 429, code 3036
    # (developers.cloudflare.com/workers-ai/platform/pricing, read on 2026-12-06: "Workers Free ... N/A - Upgrade to
    # Workers Paid"). Asked only while each run proves the account on that plan and the model in its own list of the
    # run, never one of the models that require the paid plan (CATALOGS, tools/autofix-reserve.py cloudflare_free).
    # The endpoint names the account (ACCOUNTS). Neurons are few and priced per model: smaller requests than the
    # others', the strong models that cost fewest neurons first (docs/automat/CLOUDFLARE.md)
    ("Cloudflare", CLOUDFLARE_AI + "/v1/chat/completions", "CLOUDFLARE_API_TOKEN",
     "AUTOFIX_CLOUDFLARE_MODELS", CLOUDFLARE_MODELS, 60_000, 6_000),
)
RESERVES_TIMEOUT = 12 * 60      # seconds for all reserves together

# OpenRouter sells most models: only its ":free" variants may be used. A model
# without the suffix, also one set in AUTOFIX_OPENROUTER_MODELS, is refused
# (tools/autofix-reserve.py chain(), tools/provider-check.py), and the weekly
# check also asks OpenRouter's own price list and key (a name alone proves
# nothing).
FREE_SUFFIX = {"OpenRouter": ":free"}
# OpenRouter's Free Models Router "falls back only to other free models"
# (openrouter.ai/docs/guides/routing/model-variants/free). It picks a free model at random,
# so a fix is not reproducible: only the last resort, and only when the run's own listing of
# OpenRouter's models shows it at zero price (tools/autofix-reserve.py refreshed)
FREE_ROUTER = "openrouter/free"
OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
OPENROUTER_KEY_INFO = "https://openrouter.ai/api/v1/key"
KILO_MODELS = "https://ai-gateway.kilo.ai/api/v1/models"
OPENCODE_MODELS = "https://opencode.ai/zen/v1/models"       # public: read without a key

# The providers whose own price list is read at every run (tools/autofix-reserve.py refreshed) and every week
# (tools/provider-check.py): a model is asked only while that list shows it free. Kilo fails closed: when its list
# cannot be read, no Kilo model is asked (its free models carry no common suffix: "reflection/beam-contributor" is
# free by its list, "recursive/flint-v1.1" is the paid twin of "recursive/flint-v1.1:free"), and so does OpenCode
# ("big-pickle" is free, most of its list is sold).
# Cloudflare's text models of the account, its prices and whether a model needs the paid plan (with the key)
CLOUDFLARE_LIST = CLOUDFLARE_AI + "/models/search?task=Text%20Generation&per_page=100"
CATALOGS = {"OpenRouter": OPENROUTER_MODELS, "Kilo": KILO_MODELS, "OpenCode": OPENCODE_MODELS,
            "Cloudflare": CLOUDFLARE_LIST}
CLOSED = ("Kilo", "OpenCode", "Cloudflare")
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


def first_provider(attempt):
    """The provider attempt n (1, 2, ...) of an isolated candidate starts with."""
    names = all_names()
    return names[(max(1, int(attempt)) - 1) % len(names)]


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
