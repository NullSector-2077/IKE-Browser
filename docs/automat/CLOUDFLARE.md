# Cloudflare Workers AI, AUTOMAT's seventh free provider

Prepared on 2026-12-06, at the owner's request, on the experimental branch `claude/magical-galileo-c5n0ng`:
more free quota and model families for AUTOMAT, at no cost. This is the dated record of what was read and
measured. What AUTOMAT runs on is `tools/ai-providers.py` (`RESERVES`, `CLOUDFLARE_AI`, `ACCOUNTS`,
`CLOUDFLARE_MODELS`, `CATALOGS`, `CLOSED`, `endpoint`, `cloudflare_list`), `tools/ai-quota.json` ("Cloudflare")
and `tools/autofix-reserve.py` (`cloudflare_catalog`, `cloudflare_free`, `cloudflare_free_plan`).

## What the service says (read on 2026-12-06)

- **Endpoint**: `https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions`,
  OpenAI-compatible (developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility). The token is the
  repository's secret `CLOUDFLARE_API_TOKEN` (Workers AI Read and Write, no expiry), sent as
  `Authorization: Bearer`; the account is the secret `CLOUDFLARE_ACCOUNT_ID`, which the address names.
- **Money** (workers-ai/platform/pricing): "a total of 10,000 Neurons per day at no charge". On the
  **Workers Free** plan nothing more can be bought ("N/A - Upgrade to Workers Paid"): past the allocation
  "further operations will fail with an error". Only on Workers Paid is the use above 10,000 neurons
  billed ($0.011 per 1,000). Some models "require a paid billing method" and are not served on Workers
  Free at all.
- **Neurons**: each model has its own price per million tokens in and out, billed as neurons. The
  allocation is one for every model together, so the day's number of requests depends on the models asked
  (see "Neurons" below).
- **Limits** (workers-ai/platform/limits): text generation 300 requests a minute per account (20 for the
  models of the paid plan). "All limits reset daily at 00:00 UTC."
- **Errors** (workers-ai/platform/errors), in Cloudflare's own form
  `{"errors": [{"code": N, "message": "..."}], "success": false}`: 429 **3036** the day's allocation is used
  up; 429 **3040** "Capacity temporarily exceeded" (one model's capacity); 403 **5035** a model of the paid
  plan; 410 **5028** a model withdrawn; 400 **5007** no such model; 413 **3006**/**5021** too large; 408
  **3007**/**3008** a timeout; 401 code 10000 a refused token.
- **Data**: the requests carry only what is public already (code of this public repository, logs of its
  public runs), as for the other providers; no key and no personal data.

## The two facts that the documentation did not give

Both were found on 2026-12-06 by the throw-away probe (two runs of `.github/workflows/cloudflare-probe.yml` on
the experimental branch, commits `fe632d7` and `fed376f`, then removed).

1. **The free plan can be proven, at no cost, at every run.** The token cannot read the account's plan
   (`/accounts/{id}/subscriptions`: 403 "Authentication error"; GraphQL analytics: "not authorized"). But a
   model that the account's own list marks `require_workers_paid` answers a question **with no message**
   (`{"model": ..., "messages": []}`) with HTTP 403 code 5035, "Model ... is not available on the Workers
   Free plan": the plan is checked before the messages, so no model runs, on any plan. That answer, and only
   that answer, proves the account is on Workers Free, where nothing can be charged. Seen on the three models
   of the paid plan of that day (`@cf/thinkingmachines/inkling-2-small`, `@cf/zai-org/glm-5.3`,
   `@cf/deepseek-ai/deepseek-v4.1-flash-1017`); a question without `messages` at all is refused earlier, by
   the schema (400), and proves nothing.
2. **The documentation's list of models is behind.** Four models still on the pricing page were withdrawn on
   2026-11-20 (410, code 5028): `@cf/nvidia/nemotron-3-120b-a12b`, `@cf/qwen/qwq-32b`,
   `@cf/qwen/qwen3-30b-a3b-fp8`, `@cf/deepseek-ai/deepseek-r1-distill-qwen-32b`; so were two of the
   "paid" ones it names (`@cf/zai-org/glm-5.3-flash`, `@cf/moonshotai/kimi-k2.6`, to which `kimi-k2.5` is
   aliased). The account's own list (`GET /accounts/{id}/ai/models/search?task=Text%20Generation`, 25 text
   models that day) is up to date and marks each model's plan, context, prices and reasoning efforts:
   AUTOMAT reads that list, never the documentation's.

## How AUTOMAT holds it

- **Free, proven at each run, or not asked** (`cloudflare_catalog`): the account's list is read; then the
  question with no message to its first model of the paid plan must be refused with code 5035
  (`cloudflare_free_plan`). No list, no model of the paid plan in it, or any other answer: Cloudflare is not
  asked in that run (`CLOSED`). The weekly check and the reviewer go through the same reading.
- **Only admitted models, and only while the list shows them on the free allocation** (`cloudflare_free`): a
  text model, not `require_workers_paid`, priced per token in and out (the models without prices are given on
  request only), a context of 32,000 tokens at least. Cloudflare is not in `ALL_FREE`: a model the list gains
  is not asked until it is admitted (its list also holds guards, decision and speech models).
- **Money asked stops it** (`BILLING`): code 5035's words ("not available on the Workers Free plan", and the
  documentation's "requires a Workers Paid plan") make Cloudflare unavailable for the run. The day's 3036
  also says "upgrade": that is read as the day's quota, never as money (a test checks it).
- **The day's allocation leaves it alone** (`tools/ai-quota.json` "day_words": "daily free allocation",
  `code:3036`) until 00:00 UTC (rechecked with one request after `SPENT_RECHECK`, as for the others); one
  model out of capacity (`model_words`: `code:3040`) is that model's only, the next is asked at once
  (`POOLS`); a withdrawn model (410) is the next model's turn (`classify`).
- **The account is a secret too**: `endpoint` puts it in the address only when it is 32 hexadecimal digits
  (no account, no Cloudflare); error words are taken from the text after the key and the account are removed
  (a key cut short would no longer be found); the workflows' scrub of the review's result names both.
- **Smaller requests** (`RESERVES`: 60,000 characters and 6,000 tokens of answer, against Kilo's 120,000 and
  12,000): neurons are few, and the smallest admitted context is 32,768 tokens.
- **Reasoning** (`reasoning_params`): "less" is `reasoning_effort: "low"` for gpt-oss and Qwen 3.8 (their
  list's efforts); "off", after a cutoff, is the chat template's switch
  `chat_template_kwargs: {"enable_thinking": false}` (accepted by GLM 4.7 Flash, Qwen 3.8, Gemma 4 and
  Llama 4 Scout); gpt-oss cannot turn it off ("mandatory"), so it is not asked twice for nothing. JSON mode
  (`response_format: json_object`) was taken by every admitted model.

## The free models of 2026-12-06

From the account's own list, the text models of the free allocation with a context of 32,000 tokens or more
and prices (neurons per million tokens: price in dollars / 0.011 x 1,000):

| Model | Context | Neurons per M in / out | The small task | Why |
|---|---|---|---|---|
| `@cf/openai/gpt-oss-120b` | 128K | 31,818 / 68,182 | right, 2.3 s, 31 neurons | strong at code, reasoning low |
| `@cf/qwen/qwen3.8-27b` | 262K | 40,909 / 290,909 | right, 5.0 s, 87 neurons | strong, but the answer costs most |
| `@cf/zai-org/glm-4.7-flash` | 131K | 5,500 / 36,364 | right, 17.1 s, 25 neurons | cheapest; 1.4 s and 5 neurons with its thinking off |
| `@cf/google/gemma-4-26b-a4b-it` | 256K | 9,091 / 27,273 | right, 13.4 s, 25 neurons | cheap; 3.1 s and 7 neurons with its thinking off |
| `@cf/meta/llama-4-scout-17b-16e-instruct` | 131K | 24,545 / 77,273 | right, 3.4 s, 16 neurons | a family AUTOMAT does not use yet |
| `@cf/mistralai/mistral-small-3.1-24b-instruct` | 128K | 31,909 / 50,455 | right, 1.5 s, 16 neurons | a family AUTOMAT does not use yet |
| `@cf/openai/gpt-oss-20b` | 128K | 18,182 / 27,273 | right, 2.9 s, 17 neurons | cheap, smaller |
| `@cf/qwen/qwen2.5-coder-32b-instruct` | 32K | 60,000 / 90,909 | right, 2.2 s, 31 neurons | built for code; the smallest context |
| `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | 24K | 26,636 / 204,818 | right, 2.4 s, 29 neurons | left out: 24,000 tokens cannot hold a request and its answer |
| `@cf/aisingapore/gemma-sea-lion-v4-27b-it`, `@cf/meta/llama-3.2-11b-vision-instruct`, `@cf/meta/llama-guard-3-8b` | | | | left out: languages of South-East Asia, images, a guard |
| `@cf/cloudflare/clairic*`, `clef*`, `@cf/swiss-ai/apertus-v1.5-8b`, `@cf/utter-project/eurollm-9b-it`, `@cf/ibm-granite/granite-4.0-h-micro`, `@cf/daily-co/phonellm-mini-alpha-2` | | | | left out: decision models, or no prices (on request only) |
| `@cf/thinkingmachines/inkling-2-small`, `@cf/zai-org/glm-5.3`, `@cf/deepseek-ai/deepseek-v4.1-flash-1017` | | | | never: the paid plan (used only for the proof, with no message) |

"The small task" is the one Kilo's and OpenCode's models had: a Python function with a wrong `+ 1`, answered
in AUTOMAT's own JSON format (its instructions, `tools/autofix-reserve.py INSTRUCTIONS`), JSON mode on.
Every answer was valid JSON with the right edit.

## Neurons: what a day holds

Every answer reports its neurons (`usage.neurons` and the header `cf-ai-neurons`), and they match the prices
of the list. A request of AUTOMAT is at most 60,000 characters (about 15,000 tokens: 85,322 characters of
this repository's Python were 21,473 tokens, 4 characters a token) and an answer of a few thousand tokens:

| Model | Neurons of one request (15,000 in, 2,000 out) | Requests in 10,000 neurons |
|---|---|---|
| `glm-4.7-flash` | about 160 | about 60 |
| `gemma-4-26b-a4b-it` | about 190 | about 50 |
| `gpt-oss-20b` | about 330 | about 30 |
| `llama-4-scout` | about 520 | about 19 |
| `mistral-small-3.1` | about 580 | about 17 |
| `gpt-oss-120b` | about 610 | about 16 |
| `qwen2.5-coder-32b` | about 1,080 | about 9 |
| `qwen3.8-27b` | about 1,200 | about 8 |

Reasoning tokens are answer tokens: a model that reasons long costs more. The probe's two runs used about
700 neurons.

## Other measures (2026-12-06)

- **Concurrency**: ten questions at once to one model all answered (200) in 0.4-0.7 s.
- **A large request**: 85,322 characters (21,473 tokens) to GLM 4.7 Flash, thinking off: right in 2.1 s,
  121 neurons.
- **A long answer**: gpt-oss-20b wrote 3,641 tokens in 22 s (101 neurons); the reserves' time limit per request
  (150 s) is far.
- **Beyond the context**: 250,057 tokens to a model of 131,072 were refused at once (413, code 5021) before
  any model ran.
- **Headers**: no rate-limit header on the answers of the models (only the API's general
  `Ratelimit-Policy: q=1200;w=300` on its list); the limit is known from the 429 only, as the documentation
  says. Nothing tells the neurons left in the day: the 429 code 3036 does.
- **Errors seen**: an unknown model 400 code 5007; a withdrawn one 410 code 5028; a wrong token 401 code
  10000; a wrong account 404 code 7003 ("Could not route to /client/v4/accounts/.../ai/v1/chat/completions",
  the path repeated: the account is taken out of the words); a malformed body 400 with the schema's words.

## The bench

One run of the throw-away probe's bench part (commit `6d22086`, run 47647194274), on three of the bench's own
cases (`tools/automat-bench.py`), with automat-bench.yml's own steps: `prepare`, then `tools/autofix-reserve.py`
asking Cloudflare alone (one model at a time, `AUTOFIX_CLOUDFLARE_MODELS`, a fresh broken copy each, no memory of
earlier attempts), then `check` on another machine without the keys. Nothing was recorded in AUTOMAT's memory.

| Case (difficulty) | Model | Seconds | Verdict |
|---|---|---|---|
| python-p2 (medium) | `glm-4.7-flash` | 92 (a cutoff, then thinking off) | **solved** |
| | `gpt-oss-120b` | 19 | **solved** |
| | `qwen3.8-27b` | 60 | **solved** |
| | `gemma-4-26b-a4b-it` | 144 (a cutoff, then thinking off) | its tests fail |
| sistema-s2 (medium) | `glm-4.7-flash` | 47 | **solved** |
| | `gpt-oss-120b` | 13 | its tests fail |
| | `gemma-4-26b-a4b-it` | 130 (a cutoff, then thinking off) | its tests fail |
| | `llama-4-scout-17b-16e-instruct` | 7 | I.K.E.'s tests of today fail |
| | `mistral-small-3.1-24b-instruct` | 8 | refused by the lint (an undefined name) |
| qt-b3 (hard) | `glm-4.7-flash` | 109 (a cutoff, then thinking off) | **solved** |
| | `gemma-4-26b-a4b-it` | 149 (a cutoff, then thinking off) | **solved** |
| | `gpt-oss-120b` | 6 | its tests fail |
| | `gpt-oss-20b` | 6 | its tests fail |

- **GLM 4.7 Flash fixed all three**, and costs fewest neurons: first in `CLOUDFLARE_MODELS`. On the scoreboard
  of the same day sistema-s2 had been fixed by one provider in five attempts (OpenRouter's Particle) and qt-b3 by
  Groq's gpt-oss-120b at its fourth attempt.
- Every request answered: no 429, no 5xx, no timeout. Five answers were cut off by the model's reasoning (6,000
  tokens of answer); each was asked again with its thinking off (`reasoning_params` "off") and gave a patch.
- The neurons are not logged by the reserves yet: from the requests' sizes the bench and the probes used about
  7,000 to 8,000 of the day's 10,000. The day's limit (3036) was not reached.
- One run each is a small sample: AUTOMAT's own bench rounds, with its memory, keep or reorder the models after
  this, as for Kilo and OpenCode.
