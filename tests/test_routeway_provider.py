"""Routeway, AUTOMAT's eighth free provider (the owner, 2026-12-19).

Free only, and proven at each run: a Routeway model is asked only while Routeway's own list of that moment shows the
":free" id offered, served by the chat endpoint, at a price of zero in and out; no list, no Routeway; a name without
":free" is refused before any list is read; the free models its list gains are asked too, also by the daily check
when the configured ones are gone. Offline: a fake Routeway, no key, no network. What every provider shares (money
asked, the key in no error, the answers that are none) is tested once, in tests/test_kilo_provider.py.
"""

import importlib.util
import io
import json
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "routeway-test-key-0123456789"
CHAT = "https://api.routeway.ai/v1/chat/completions"
LIST = "https://api.routeway.ai/v1/models"
ENV = {"ROUTEWAY_API_KEY": KEY}


def load(name):
    spec = importlib.util.spec_from_file_location("rw_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture(scope="module")
def reserve():
    return load("autofix-reserve")


def model(mid, into=0.0, out=0.0, ctx=62_000, available=True, endpoints=("/v1/chat/completions", "/v1/responses")):
    """A model as Routeway's own list of 2026-12-19 writes it."""
    return {"id": mid, "context_length": ctx, "available": available, "endpoints": list(endpoints),
            "pricing": {"input": {"unit": "1M tokens", "price_per_million_t": into},
                        "output": {"unit": "1M tokens", "price_per_million_t": out}}}


LISTED = "gemma-4-26b-a4b-it-chimerax:free"         # one of the models of RESERVES
GAINED = "some-coder-v2:free"                       # a free model the list gained since
# what must never be asked: each one a model of the list that only looks free
TRAPS = {
    "sold": model("gpt-4o-mini", 0.15, 0.6),
    "no suffix at price zero": model("gemma-4-26b-a4b-it", 0.0, 0.0),
    "a price for the answer": model("cheap-out:free", 0.0, 0.01),
    "a price for the question": model("cheap-in:free", 0.01, 0.0),
    "a price that is no number": model("text-price:free", "0", "0"),
    "a price that is true": model("bool-price:free", False, False),
    "no price for the answer": dict(model("half-priced:free"), pricing={"input": {"price_per_million_t": 0.0}}),
    "no prices": dict(model("unpriced:free"), pricing={}),
    "not offered now": model("resting:free", available=False),
    "no chat": model("painter:free", endpoints=("/v1/images/generations",)),
}
CATALOG = {"object": "list", "data": [model(LISTED), model(GAINED, ctx=128_000)] + list(TRAPS.values())}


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


def routeway(seen, catalog=CATALOG, chat=None):
    """A fake Routeway: its list of models, and chat answers (status, body) or an answer of "OK"."""
    def opener(req, timeout=0):
        seen.append((req.full_url, req.data))
        if req.full_url == LIST:
            if catalog is None:
                raise urllib.error.URLError("unreachable")
            return Answer(catalog)
        if req.full_url == CHAT:
            if chat:
                raise urllib.error.HTTPError(CHAT, chat[0], "error", {}, io.BytesIO(json.dumps(chat[1]).encode()))
            return Answer({"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6}})
        raise AssertionError("an unexpected host: " + req.full_url)
    return opener


def asked(seen):
    return [json.loads(d)["model"] for url, d in seen if url == CHAT]


def test_routeway_is_the_eighth_provider_and_reuses_the_common_registry(reg):
    assert reg.all_names()[7:] == ("Routeway",)
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == "Routeway"][0]
    assert (url, key_var, models_var) == (CHAT, "ROUTEWAY_API_KEY", "AUTOFIX_ROUTEWAY_MODELS")
    assert reg.CATALOGS["Routeway"] == LIST and "Routeway" in reg.CLOSED and "Routeway" in reg.ALL_FREE
    assert default and all(reg.is_free_model("Routeway", m) for m in default)
    assert not reg.is_free_model("Routeway", "gpt-4o-mini")
    # the request and its answer fit the 62,000 tokens of its free models
    quota = load("ai-quota")
    limits = quota.load_limits()
    assert budget / limits["chars_per_token"] + tokens < 62_000
    conf = limits["providers"]["Routeway"]
    assert conf["requests_per_minute"] == 5 and conf["shared_free_models"] is True


@pytest.mark.parametrize("trap", sorted(TRAPS))
def test_a_model_that_only_looks_free_is_not_free(reserve, trap):
    assert not reserve.routeway_free(TRAPS[trap])
    assert reserve.routeway_free(model(LISTED))


def test_the_list_of_the_run_decides_and_no_list_means_no_routeway(reserve, capsys):
    assert reserve.free_catalog(KEY, routeway([]), "Routeway") == [(GAINED, 128_000), (LISTED, 62_000)]
    for unreadable in (None, {"oops": 1}):
        assert reserve.free_catalog(KEY, routeway([], catalog=unreadable), "Routeway") is None
    # a name without ":free" is refused before any list is read, also from the variable
    plan = reserve.chain(dict(ENV, AUTOFIX_ROUTEWAY_MODELS="gpt-4o-mini,gone-model:free," + LISTED))
    assert [p[3] for p in plan] == ["gone-model:free", LISTED] and "refused" in capsys.readouterr().out
    # the listed ones that are still free, then every free model the list has gained; never a trap
    assert [p[3] for p in reserve.refreshed(plan, routeway([]))] == [LISTED, GAINED]
    # the list cannot be read: no Routeway model at all (fail closed), the others untouched
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    assert reserve.refreshed([other] + plan, routeway([], catalog=None)) == [other]


def test_the_daily_check_proves_routeway_free_and_follows_its_list():
    check = load("provider-check")
    seen = []
    rows = check.check(dict(ENV, AUTOFIX_ROUTEWAY_MODELS="gpt-4o-mini:free," + LISTED), routeway(seen))
    by = {r["model"]: r for r in rows}
    assert by["gpt-4o-mini:free"]["state"] == "unavailable"
    assert by[LISTED]["state"] == "available" and by[LISTED]["free"].startswith("proven")
    assert asked(seen) == [LISTED]                          # one tiny question, to a free model only
    # its configured models are all gone: the free ones its list has now answer for it, as in a real run
    seen = []
    rows = check.check(dict(ENV, AUTOFIX_ROUTEWAY_MODELS="gone-model:free"), routeway(seen))
    assert asked(seen) == [GAINED] and check.unavailable_of(rows) == []
    # no list: failing, nothing asked, and nothing of the key
    seen = []
    rows = check.check(ENV, routeway(seen, catalog=None))
    assert [r["state"] for r in rows] == ["failing"] and asked(seen) == [] and KEY not in json.dumps(rows)
    # money asked marks Routeway unavailable (the automatic fix then skips it)
    rows = check.check(dict(ENV, AUTOFIX_ROUTEWAY_MODELS=LISTED), routeway([], chat=(
        402, {"error": {"message": "Insufficient balance", "type": "invalid_request_error", "code": 402}})))
    assert check.unavailable_of(rows) == ["Routeway"]


@pytest.mark.parametrize("headers, message, scope", [
    ({"Retry-After": "12", "X-RateLimit-Limit-Minute": "5", "X-RateLimit-Remaining-Minute": "0"},
     "API key per-minute rate limit exceeded (5 RPM).", "minute"),
    ({"Retry-After": "30000", "X-RateLimit-Limit-Day": "200", "X-RateLimit-Remaining-Day": "0",
      "X-RateLimit-Reset-Day": "30000"}, "Rate limit exceeded.", "day"),
    ({"X-RateLimit-Limit-Day": "200", "X-RateLimit-Remaining-Day": "0"}, "Rate limit exceeded.", "day"),
    ({}, "API key per-day rate limit exceeded (200 RPD).", "day"),
    ({}, "Rate limit exceeded.", "minute"),                 # nothing says which: never a day lost for it
])
def test_a_limit_is_read_as_the_minutes_or_the_days(headers, message, scope):
    quota = load("ai-quota")
    conf = quota.load_limits()["providers"]["Routeway"]
    body = json.dumps({"error": {"message": message, "type": "rate_limit_error", "code": "rate_limit_exceeded"}})
    assert quota.rate_limit_scope(conf, headers, body)[0] == scope


def test_the_reviewer_reads_routeways_list_too(reserve):
    review = load("ai-review")
    env = dict(ENV, AUTOFIX_ROUTEWAY_MODELS="gone-model:free," + LISTED)
    assert [m for m, _b, _f in review.models_of("Routeway", env, reserve, routeway([]))] == [LISTED, GAINED]
    assert review.models_of("Routeway", env, reserve, routeway([], catalog=None)) == []
    assert review.author_of("Author: Routeway / " + LISTED) == "Routeway"
