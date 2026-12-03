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

## Results

(to be filled with the real requests and the bench runs)
