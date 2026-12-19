# Routeway, AUTOMAT's eighth free provider

Added on 2026-12-19 by the owner's decision (the secret `ROUTEWAY_API_KEY` was put in the repository by the
owner). This is the dated record of what was read. What AUTOMAT runs on is `tools/ai-providers.py` (`RESERVES`,
`ROUTEWAY_MODELS`, `CATALOGS`, `CLOSED`, `ALL_FREE`, `FREE_SUFFIX`), `tools/ai-quota.json` ("Routeway") and
`tools/autofix-reserve.py` (`routeway_free`, `free_catalog`, `refreshed`).

## What the service says (read on 2026-12-19)

- **Endpoint**: `https://api.routeway.ai/v1/chat/completions`, OpenAI-compatible
  (docs.routeway.ai/getting-started/overview). The key is the repository's secret `ROUTEWAY_API_KEY`, sent as
  `Authorization: Bearer` (docs.routeway.ai/getting-started/authentication).
- **Free models**: "Free models are identified by a `:free` suffix in their ID ... $0.00 -- all tokens are
  free" (docs.routeway.ai/getting-started/models). "All model IDs without a `:free` suffix are PAYG models",
  billed per token; they "require a positive account balance".
- **The list**: `GET /v1/models` gives each model `"available"`, the `"endpoints"` that serve it, its
  `"context_length"` and its prices as `{"input": {"price_per_million_t": N}, "output": {...}}`. AUTOMAT asks a
  Routeway model only when the list **of that run** shows the `:free` id, offered now, served by
  `/v1/chat/completions`, with a price of zero for what goes in and for what comes out, each written as a
  number (`routeway_free`). No list, or a model that is not there this way: not asked (`CLOSED`).
- **Limits** (docs.routeway.ai/getting-started/rate-limits): free models "5 Requests Per Minute" and "200
  Requests Per Day", "hard caps with no way to increase them"; the FAQ and the models page say 20 a minute,
  so the lower number is taken. The day resets at 00:00 UTC, the minute is a rolling window. A limit answers
  429 `{"error": {"message": "API key per-minute rate limit exceeded (60 RPM).", "type": "rate_limit_error",
  "code": "rate_limit_exceeded"}}` with `Retry-After` and `X-RateLimit-Limit/Remaining/Reset-Minute` or
  `-Day`. Only the minute's wording is shown: the day is read from the headers and the wait first.
- **Errors** (docs.routeway.ai/getting-started/errors): 400 bad request, 401 key refused, 403 the key may not
  use that model, 404, 422 (also a request larger than the model's context), 429, 500, 502 an upstream
  provider's error. They are read as every other provider's.
- **How steady they are** (the FAQ): free models "can be removed at any time", are "lower priority", give
  "more frequent 502 upstream errors" and have no guarantee. So every free model the list has at a run is
  asked, the listed ones first (`ALL_FREE`): when Routeway changes its free models AUTOMAT follows by itself.
- **Data**: nothing about the use of prompts is published. AUTOMAT sends only what is public already (code of
  this public repository, the logs of its public runs, published advisories), no key and no personal data, as
  to every other provider.

## The free models of 2026-12-19

Six, of 195 models in the list: `gemma-4-26b-a4b-it-chimerax:free`, `-darksoul:free`, `-luminous:free`,
`-meromero:free`, `-moonlight:free` and `-musica:free`. Routeway describes each as "a community creative
finetune" of Gemma 4 26B "for general-purpose text generation, instruction following, reasoning"; each has a
context of 62,000 tokens, so a request is 90,000 characters at most and the answer 6,000 tokens. None is a
model made for code: AUTOMAT's real work shows whether they are worth keeping (fixes merged and refused), as
for every provider. The example of the documentation (`deepseek-r1:free`) was not in the list that day.

## What is not proven

- That the account can never be charged: the key may not read the balance (`/v1/account/balance` needs a
  scope of its own), so "free" rests on the model, proven at every run, never on the account. A model that is
  sold is refused by name and by its price, and an answer that asks for money or reports a cost stops
  Routeway and marks it "not free" (`BILLING`, `cost_of`).
- The wording of the day's 429, and whether JSON mode works on the free models (their list names
  `response_format`): JSON mode is not asked, and the answer is read as OpenRouter's is.
- No request was made before the first real run: this session holds no key.
