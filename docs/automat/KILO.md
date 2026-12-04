# Kilo Gateway, AUTOMAT's fifth free provider

Added on 2026-12-03 by the owner's decision: more free quota, and model families that AUTOMAT did not use yet.
This is the dated record of what was read and measured. What AUTOMAT runs on is `tools/ai-providers.py`
(`RESERVES`, `CATALOGS`, `KILO_CANDIDATES`), `tools/ai-quota.json` ("Kilo") and `tools/autofix-reserve.py`
(`kilo_free`, `refreshed`).

## What the service says (read on 2026-12-03)

- **Endpoint**: `https://ai-gateway.kilo.ai/api/v1/chat/completions`, OpenAI-compatible
  (kilo.ai/docs/gateway/api-reference). The key is the repository's secret `KILO_API_KEY`, sent as
  `Authorization: Bearer` (kilo.ai/docs/gateway/authentication).
- **Free models**: "Models tagged with `:free` have zero cost -- usage is tracked but not billed"
  (kilo.ai/docs/gateway/usage-and-billing). The list `GET /api/v1/models` (no key needed) also gives each
  model `"isFree"` and its prices. Some free models carry no `:free` (`reflection/beam-contributor`), and
  some paid twins have prices of zero and `"isFree": false` (`recursive/flint-v1.1`). AUTOMAT therefore asks
  a Kilo model only when **both** the list of that run says `"isFree": true` **and** every price is zero.
- **Money**: "When your balance reaches zero, requests to paid models will return HTTP 402." A 402
  ("Insufficient balance"), billing words in any error or a cost in an answer stop Kilo for good in that run
  and mark it "not free" (never checked again by itself). An upstream provider's 402 reaches us as 503: that
  model is skipped, the next one is asked. The routers (`kilo-auto/*`, `openrouter/free`) pick a model
  themselves, so they are never asked.
- **Anonymous access**: "The gateway allows unauthenticated access for free models only... 200 requests
  per hour per IP." A request without a key cannot be billed to any account. The limit is the same
  (by IP) with or without a key.
- **Limits**: "All free model requests (both anonymous and authenticated) are rate-limited by IP
  address", 200 an hour for all free models together. The 429 body is
  `{"error": {"message": "Rate limit exceeded for free models. Please try again later.", "code": 429}}`,
  with no documented Retry-After. As the hour is longer than a run, Kilo is then left alone and asked
  again after `SPENT_RECHECK` (tools/ai-quota.py), as for the other providers: nothing is predicted.
- **Errors**: 400 bad request, 401 key refused, 402 money, 403 a policy of an organization, 413 too large,
  429 rate limit, 500, 502 upstream error, 503 a provider temporarily unavailable. A model that is gone is
  not documented; it is read as for the others (the next model).
- **Data**: every free model in the list has `"mayTrainOnYourPrompts": true`. NVIDIA's free endpoints:
  "Trial use only - do not submit personal or confidential data. Your use is logged". Reflection's Beam
  Contributor: "Reflection may use prompts and outputs to improve its models". This is the same as
  OpenRouter's free models already asked. AUTOMAT sends only what is public already: code of this public
  repository, the logs of its public runs and published advisories (RustSec: security fixes start from an
  advisory with a fixed version). It sends no keys (tools/autofix-reserve.py redact; the tests check it) and
  no personal data.

## The free models of 2026-12-03

| Model | Family | Context | Why |
|---|---|---|---|
| `reflection/beam-contributor` | Reflection Beam | 1M | candidate: reasoning model for code, new family |
| `baidu/ernie-5.5-flash-preview:free` | Baidu ERNIE | 1M | candidate: 280B, code and agents, new family |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | NVIDIA Nemotron | 1M | candidate: the largest free model (also on OpenRouter) |
| `recursive/flint-v1.1:free` | Recursive Flint | 262K | candidate: built for coding agents, but only 2.5B active |
| `nvidia/nemotron-3.5-super-vl:free` | NVIDIA Nemotron | 1M | candidate: 120B, multimodal |
| `particle-ai/particle-1:free` | DeepSeek-based | 1M | already asked through OpenRouter |
| `nvidia/nemotron-3.5-lightning:free` | NVIDIA | 1M | left out: 3B active, for throughput |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | NVIDIA | 256K | left out: a perception sub-agent |
| `liquid/lfm-3-1.7b:free` | Liquid | 262K | left out: 1.7B, answers of 8,192 tokens |
| `scaledown/toolcall:free` | ScaleDown | 1M | left out: only calls tools, writes no text |
| `stealth/glyph-cluster` | unknown | 256K | left out: anonymous model, no maker to answer for it |
| `kilo-auto/free`, `openrouter/free` | routers | | never: they pick the model themselves |

## Admission

A candidate is not asked by the automatic fix: it is tried on the bench, one run each (automat-bench.yml
started by hand with `provider: Kilo` and `kilo_models: <id>`), on the same cases as the other providers,
which are not changed for it. Only a model that solves cases, or makes real progress on them, is moved
into `RESERVES` (and the automatic fix then starts a runner for Kilo). The results are added below.

**2026-12-03, the owner's order**: "put it in our chain with the others; if it does not do well we remove it".
Then: "put them all in, we try them all and remove the ones that do not do
well". Every candidate is admitted in `RESERVES` before the bench, the four that fixed the real test task first
(Beam, Nemotron Ultra, Nemotron Super VL, Flint), then ERNIE (cut off once by its own reasoning on a bench
case): the automatic fix, the reviewer and the bench ask them with the other providers, and their results there
decide which ones stay.

**Turns (2026-12-04).** A provider's next model is asked only when the one before it gave no fix, and a fix
that fails the tests still counts as given: the first bench round with Kilo asked Beam only. Kilo's models
therefore take turns as the first one asked, one step a run (`GITHUB_RUN_NUMBER`, `TAKE_TURNS` in
`tools/autofix-reserve.py`), so each of the five meets real cases. The other providers keep their order.

## Results

### The real requests (2026-12-03, one run of a throw-away probe, about 15 requests)

The list of models of that run: nine free models by AUTOMAT's rule (`isFree`, every price zero, text out, no
router, room for a fix), the five candidates among them. One small task (a Python function with a wrong
`+ 1`, answer as a JSON edit), on the repository's key:

| Model | Status | Seconds | Tokens (reasoning) | JSON edit | Right fix | Cost |
|---|---|---|---|---|---|---|
| `reflection/beam-contributor` | 200 | 1.6 | 239 (86) | yes | yes | 0 |
| `baidu/ernie-5.5-flash-preview:free` | 429 upstream | 3.3 | - | - | - | - |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 200 | 6.9 | 451 (320) | yes | yes | 0 |
| `recursive/flint-v1.1:free` | 200 | 4.4 | 194 (67) | yes | yes | 0 |
| `nvidia/nemotron-3.5-super-vl:free` | 200 | 3.2 | 400 (271) | yes | yes | 0 |

- Every answer reports `usage.cost: 0` and `upstream_inference_cost: 0` (tools/autofix-reserve.py
  `cost_of` reads it: a cost above zero stops Kilo).
- ERNIE's 429 was `"Provider returned error"` with `metadata.raw` "... is temporarily rate-limited upstream":
  one model's pool at its provider, not Kilo's limit (the words of OpenRouter, through which Kilo routes some
  free models). It is now read as that model's only: the next model at once (`model_words`). Asked again a
  moment later, with reasoning off, ERNIE answered right in 0.9 s.
- `"reasoning": {"enabled": false}` was accepted by Beam, ERNIE and Nemotron Ultra; JSON mode
  (`response_format`) by Beam: both are used.
- No rate-limit headers in any answer: the limit is known only from the 429 (as the docs say).
- An unknown model: 404 with `"error"` as a plain string ("The requested model ... does not exist"): the next
  model. A malformed request: 400 "Invalid request". A wrong key: 401 `INVALID_TOKEN`: the next provider.
- **Anonymous**: the same task without a key answered (200, Beam), and the list of models needs no key
  either. AUTOMAT uses the key, as the owner set it up. The limit is the same by IP. Without a key no account
  could ever be billed: if Kilo ever charged a free model on the key, the answer's cost or a 402 stops it, and
  dropping the key from the requests is the next guard to consider.

### The bench

The candidates are tried on the bench after this change is on `main` (the bench runs `main`'s tools), one
run per model, `kilo_models` set by hand, during no release and after real work. The results and the models
admitted are recorded here then.
