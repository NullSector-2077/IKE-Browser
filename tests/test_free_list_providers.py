"""Routeway and BeatAPI, AUTOMAT's eighth and ninth free providers (the owner, 2026-12-19).

Free only, and proven at each run: a model of theirs is asked only while the provider's own list of that moment
shows it free (Routeway: the ":free" id offered, served by the chat endpoint, at a price of zero in and out;
BeatAPI: the "-free" id in the family "free", with no price); no list, no provider; a name without the free mark is
refused before any list is read. Routeway's every free model is asked, the ones its list gains too; BeatAPI's
admitted ones only (its catalogue gives no context for a free id). Offline: a fake provider, no key, no network.
What every provider shares (money asked, the key in no error, the answers that are none) is tested once, in
tests/test_kilo_provider.py.
"""

import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "listed-test-key-0123456789"


def load(name):
    spec = importlib.util.spec_from_file_location("fl_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture(scope="module")
def reserve():
    return load("autofix-reserve")


def routeway_model(mid, into=0.0, out=0.0, ctx=62_000, available=True,
                   endpoints=("/v1/chat/completions", "/v1/responses")):
    """A model as Routeway's own list of 2026-12-19 writes it."""
    return {"id": mid, "context_length": ctx, "available": available, "endpoints": list(endpoints),
            "pricing": {"input": {"unit": "1M tokens", "price_per_million_t": into},
                        "output": {"unit": "1M tokens", "price_per_million_t": out}}}


def beatapi_model(mid, family="free", endpoints=("openai",), **more):
    """A model as BeatAPI's public catalogue of 2026-12-19 writes it: a free one has no context and no price."""
    return dict({"id": mid, "family": family, "endpoints": list(endpoints)}, **more)


SOLD = {"input_usd_per_million": 0.06, "output_usd_per_million": 0.2}


class Provider:
    """One provider of this file: its addresses, a listed model, a free one its list gained, and the models of its
    list that only look free (never asked)."""

    def __init__(self, name, place, chat, catalog, free, listed, gained, traps, wrap, all_free, sold):
        self.name, self.place, self.chat, self.list, self.free = name, place, chat, catalog, free
        self.listed, self.gained, self.traps, self.all_free, self.sold = listed, gained, traps, all_free, sold
        self.env = {name.upper() + "_API_KEY": KEY}
        self.models_var = "AUTOFIX_%s_MODELS" % name.upper()
        self.catalog = wrap([listed, gained] + list(traps.values()))

    def __repr__(self):
        return self.name


ROUTEWAY = Provider(
    "Routeway", 8, "https://api.routeway.ai/v1/chat/completions", "https://api.routeway.ai/v1/models",
    "routeway_free", routeway_model("gemma-4-26b-a4b-it-chimerax:free"),
    routeway_model("some-coder-v2:free", ctx=128_000), {
        "sold": routeway_model("gpt-4o-mini", 0.15, 0.6),
        "no free mark at price zero": routeway_model("gemma-4-26b-a4b-it", 0.0, 0.0),
        "a price for the answer": routeway_model("cheap-out:free", 0.0, 0.01),
        "a price for the question": routeway_model("cheap-in:free", 0.01, 0.0),
        "a price that is no number": routeway_model("text-price:free", "0", "0"),
        "a price that is true": routeway_model("bool-price:free", False, False),
        "no price for the answer": dict(routeway_model("half-priced:free"),
                                        pricing={"input": {"price_per_million_t": 0.0}}),
        "no prices": dict(routeway_model("unpriced:free"), pricing={}),
        "not offered now": routeway_model("resting:free", available=False),
        "no chat": routeway_model("painter:free", endpoints=("/v1/images/generations",)),
    }, lambda models: {"object": "list", "data": models}, True, "gpt-4o-mini")
BEATAPI = Provider(
    "BeatAPI", 9, "https://direct.beatapi.io/v1/chat/completions", "https://api.beatapi.io/v1/text/models",
    "beatapi_free", beatapi_model("glm-5.3-flash-free"), beatapi_model("some-coder-v2-free"), {
        "sold": beatapi_model("glm-5.3-flash", "glm", context_length=1_000_000, **SOLD),
        "the paid sibling in the free family": beatapi_model("deepseek-v4.1-flash"),
        "a free mark in a sold family": beatapi_model("cheap-free", "glm"),
        "a price for the answer": beatapi_model("cheap-out-free", output_usd_per_million=0.01),
        "a price under another name": beatapi_model("renamed-free", price_per_call=0.001),
        "a price that is text": beatapi_model("text-price-free", input_usd_per_million="0"),
        "kept for accounts that paid": beatapi_model("topup-free", requires_topup=True),
        "no chat in the OpenAI format": beatapi_model("claude-free", endpoints=("anthropic",)),
        "no family": {"id": "orphan-free", "endpoints": ["openai"]},
    }, lambda models: {"data": {"object": "list", "data": models}}, False, "glm-5.3-flash")
PROVIDERS = [ROUTEWAY, BEATAPI]


class Answer:
    status = 200

    def __init__(self, data):
        self.data, self.headers = data, {}

    def read(self, _limit=None):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


UNSET = object()


def fake(p, seen, catalog=UNSET, chat=None):
    """A fake provider: its list of models, and chat answers (status, body) or an answer of "OK"."""
    catalog = p.catalog if catalog is UNSET else catalog

    def opener(req, timeout=0):
        seen.append((req.full_url, req.data))
        if req.full_url == p.list:
            if catalog is None:
                raise urllib.error.URLError("unreachable")
            return Answer(catalog)
        if req.full_url == p.chat:
            if chat:
                raise urllib.error.HTTPError(p.chat, chat[0], "error", {}, io.BytesIO(json.dumps(chat[1]).encode()))
            return Answer({"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6}})
        raise AssertionError("an unexpected host: " + req.full_url)
    return opener


def asked(p, seen):
    return [json.loads(d)["model"] for url, d in seen if url == p.chat]


@pytest.mark.parametrize("p", PROVIDERS, ids=repr)
def test_the_provider_reuses_the_common_registry(reg, reserve, p):
    assert reg.all_names()[p.place - 1] == p.name and len(reg.all_names()) == 9
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == p.name][0]
    assert (url, key_var, models_var) == (p.chat, list(p.env)[0], p.models_var)
    assert reg.CATALOGS[p.name] == p.list and p.name in reg.CLOSED and (p.name in reg.ALL_FREE) is p.all_free
    assert default and all(reg.is_free_model(p.name, m) for m in default)
    assert not reg.is_free_model(p.name, p.sold)
    limits = load("ai-quota").load_limits()
    conf = limits["providers"][p.name]
    assert conf["shared_free_models"] is True
    if p is ROUTEWAY:
        # the request and its answer fit the 62,000 tokens of its free models
        assert budget / limits["chars_per_token"] + tokens < 62_000 and conf["requests_per_minute"] == 5
    else:
        # no context is published: a request no larger than Routeway's; one request a minute, and an answer long
        # room for models that reason first and cannot be told not to (JAMS.md 44: 6,000 tokens all went to the
        # reasoning), under the 32,000 its docs say a balance check may refuse
        assert budget < 90_000 and 12_000 <= tokens < 32_000 and conf["requests_per_minute"] == 1
        assert all(reserve.reasoning_params(url, m, "off") == {} for m in default)   # no switch: only room


@pytest.mark.parametrize("p, trap", [(p, t) for p in PROVIDERS for t in sorted(p.traps)], ids=str)
def test_a_model_that_only_looks_free_is_not_free(reserve, p, trap):
    free = getattr(reserve, p.free)
    assert not free(p.traps[trap])
    assert free(p.listed) and free(p.gained)


@pytest.mark.parametrize("p", PROVIDERS, ids=repr)
def test_the_list_of_the_run_decides_and_no_list_means_no_provider(reserve, p, capsys):
    listed, gained = p.listed["id"], p.gained["id"]
    found = reserve.free_catalog(KEY, fake(p, []), p.name)
    assert found == ([(gained, 128_000), (listed, 62_000)] if p is ROUTEWAY else [(listed, 0), (gained, 0)])
    for unreadable in (None, {"oops": 1}, {"data": {"data": "none"}}):
        assert reserve.free_catalog(KEY, fake(p, [], catalog=unreadable), p.name) is None
    # a name without the free mark is refused before any list is read, also from the variable
    gone = "gone-model" + reg_suffix(p)
    plan = reserve.chain(dict(p.env, **{p.models_var: "%s,%s,%s" % (p.sold, gone, listed)}))
    assert [x[3] for x in plan] == [gone, listed] and "refused" in capsys.readouterr().out
    # the listed ones that are still free; then every free model the list has gained, where they are all asked
    # (Routeway), never one that was not admitted (BeatAPI); never a trap
    assert [x[3] for x in reserve.refreshed(plan, fake(p, []))] == [listed] + ([gained] if p.all_free else [])
    # the list cannot be read: no model of the provider at all (fail closed), the others untouched
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    assert reserve.refreshed([other] + plan, fake(p, [], catalog=None)) == [other]


def reg_suffix(p):
    return load("ai-providers").FREE_SUFFIX[p.name]


@pytest.mark.parametrize("p", PROVIDERS, ids=repr)
def test_the_daily_check_proves_the_provider_free_and_follows_its_list(p):
    check = load("provider-check")
    listed, gained, suffix = p.listed["id"], p.gained["id"], reg_suffix(p)
    seen = []
    rows = check.check(dict(p.env, **{p.models_var: "gpt-4o-mini%s,%s" % (suffix, listed)}), fake(p, seen))
    by = {r["model"]: r for r in rows}
    assert by["gpt-4o-mini" + suffix]["state"] == "unavailable"
    assert by[listed]["state"] == "available" and by[listed]["free"].startswith("proven")
    assert asked(p, seen) == [listed]                       # one tiny question, to a free model only
    # its configured models are all gone: where every free model is asked, the ones the list has now answer for
    # it, as in a real run; where only admitted ones are, nothing is asked
    seen = []
    rows = check.check(dict(p.env, **{p.models_var: "gone-model" + suffix}), fake(p, seen))
    assert asked(p, seen) == ([gained] if p.all_free else [])
    assert check.unavailable_of(rows) == ([] if p.all_free else [p.name])
    # no list: failing, nothing asked, and nothing of the key
    seen = []
    rows = check.check(p.env, fake(p, seen, catalog=None))
    assert [r["state"] for r in rows] == ["failing"] and asked(p, seen) == [] and KEY not in json.dumps(rows)
    # money asked marks the provider unavailable (the automatic fix then skips it)
    rows = check.check(dict(p.env, **{p.models_var: listed}), fake(p, [], chat=(
        402, {"error": {"message": "Insufficient balance", "type": "invalid_request_error", "code": 402}})))
    assert check.unavailable_of(rows) == [p.name]


BEATAPI_MINUTE = ("Rate limit exceeded: this model allows at most 1 successful requests per minute per account. "
                  "Retry after 60 seconds. After your first top-up, this free model allows up to 10 successful "
                  "requests per minute.")
BEATAPI_DAY = ("Rate limit exceeded: this model allows at most 50 successful requests per day per account. After "
               "your first top-up, this free model allows up to 10 successful requests per minute.")


@pytest.mark.parametrize("name, headers, message, scope", [
    ("Routeway", {"Retry-After": "12", "X-RateLimit-Limit-Minute": "5", "X-RateLimit-Remaining-Minute": "0"},
     "API key per-minute rate limit exceeded (5 RPM).", "minute"),
    ("Routeway", {"Retry-After": "30000", "X-RateLimit-Limit-Day": "200", "X-RateLimit-Remaining-Day": "0",
                  "X-RateLimit-Reset-Day": "30000"}, "Rate limit exceeded.", "day"),
    ("Routeway", {"X-RateLimit-Limit-Day": "200", "X-RateLimit-Remaining-Day": "0"}, "Rate limit exceeded.", "day"),
    ("Routeway", {}, "API key per-day rate limit exceeded (200 RPD).", "day"),
    ("Routeway", {}, "Rate limit exceeded.", "minute"),     # nothing says which: never a day lost for it
    ("BeatAPI", {"Retry-After": "60"}, BEATAPI_MINUTE, "minute"),
    # the day's cap waits an hour, also when its text names the minute's limit of a paid account too
    ("BeatAPI", {"Retry-After": "3600"}, BEATAPI_DAY, "day"),
    ("BeatAPI", {}, "Rate limit exceeded: at most 50 successful requests per day per account.", "day"),
    ("BeatAPI", {}, "Rate limit exceeded.", "minute"),
])
def test_a_limit_is_read_as_the_minutes_or_the_days(name, headers, message, scope):
    quota = load("ai-quota")
    conf = quota.load_limits()["providers"][name]
    body = json.dumps({"error": {"message": message, "type": "rate_limit_error", "code": "rate_limit_exceeded"}})
    assert quota.rate_limit_scope(conf, headers, body)[0] == scope


def test_a_busy_model_of_beatapi_is_not_its_account_spent():
    quota = load("ai-quota")
    conf = quota.load_limits()["providers"]["BeatAPI"]
    assert quota.per_model(conf, json.dumps({"error": {"code": "rate_limit_exceeded",
                                                       "message": "This model is receiving too many requests"}}))
    assert not quota.per_model(conf, json.dumps({"error": {"message": BEATAPI_MINUTE}}))


@pytest.mark.parametrize("p", PROVIDERS, ids=repr)
def test_the_reviewer_reads_the_providers_list_too(reserve, p):
    review = load("ai-review")
    listed, gained = p.listed["id"], p.gained["id"]
    env = dict(p.env, **{p.models_var: "gone-model%s,%s" % (reg_suffix(p), listed)})
    assert [m for m, _b, _f in review.models_of(p.name, env, reserve, fake(p, []))] == \
        [listed] + ([gained] if p.all_free else [])
    assert review.models_of(p.name, env, reserve, fake(p, [], catalog=None)) == []
    assert review.author_of("Author: %s / %s" % (p.name, listed)) == p.name
