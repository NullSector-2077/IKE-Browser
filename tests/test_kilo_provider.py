"""Kilo Gateway, AUTOMAT's fifth free provider (the owner, 2026-12-03).

Free only, and proven at each run: a Kilo model is asked only while Kilo's own list of models of that moment shows
it free ("isFree" true and every price zero); no list, no Kilo; its routers are never asked; a model is admitted to
the automatic fix only after the bench (tools/ai-providers.py KILO_CANDIDATES); a request that asks for money stops
the provider for good; the free models' 429 (a limit of an hour, by IP) leaves the provider alone instead of
waiting; the key is in no log and no file. Offline: a fake Kilo, no key, no network.
"""

import importlib.util
import io
import json
import re
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "kilo-test-key-0123456789"
CHAT = "https://ai-gateway.kilo.ai/api/v1/chat/completions"


def load(name):
    spec = importlib.util.spec_from_file_location("kilo_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture(scope="module")
def reserve():
    return load("autofix-reserve")


def model(mid, free=True, prices=None, ctx=1_000_000, out=131_072, params=("reasoning", "tools"), tokenizer="Other"):
    return {"id": mid, "isFree": free, "context_length": ctx,
            "pricing": {"prompt": "0", "completion": "0"} if prices is None else prices,
            "architecture": {"output_modalities": ["text"], "tokenizer": tokenizer},
            "top_provider": {"max_completion_tokens": out}, "supported_parameters": list(params)}


# a slice of Kilo's own list of 2026-12-03, and the traps around it
CATALOG = {"data": [
    model("reflection/beam-contributor"),                                   # free by its list, no ":free"
    model("baidu/ernie-5.5-flash-preview:free", ctx=1_024_000),
    model("nvidia/nemotron-3-ultra-550b-a55b:free", ctx=1_000_000),
    model("recursive/flint-v1.1:free", ctx=262_144),
    model("recursive/flint-v1.1", free=False, ctx=262_144),                 # price 0, but not free by its list
    model("anthropic/some-paid-model", free=False, prices={"prompt": "0.000003", "completion": "0.000015"}),
    model("cheap/looks-free:free", prices={"prompt": "0", "completion": "0.0000001"}),     # a price above zero
    model("nopricing/model:free", prices={}),                               # no price list: not proven
    model("kilo-auto/free", ctx=256_000, tokenizer="Router"),              # picks its own model
    model("openrouter/free", ctx=200_000, tokenizer="Router"),
    model("scaledown/toolcall:free", params=("tools",)),                    # only calls tools
    model("liquid/lfm-3-1.7b:free", ctx=262_144, out=8_192),                # too small an answer for a fix
]}


class Answer:
    status = 200

    def __init__(self, data, headers=None):
        self.data, self.headers = data, headers or {}

    def read(self, _limit=None):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def kilo(seen, catalog=CATALOG, chat=None):
    """A fake Kilo: its list of models, and chat answers (status, body) or an answer of "OK"."""
    def opener(req, timeout=0):
        url = req.full_url
        seen.append((url, dict(req.header_items()), req.data))
        if url.endswith("/api/v1/models"):
            if catalog is None:
                raise urllib.error.URLError("unreachable")
            return Answer(catalog)
        if url == CHAT:
            if chat:
                status, body = chat
                raise urllib.error.HTTPError(url, status, "error", {}, io.BytesIO(json.dumps(body).encode()))
            return Answer({"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6}})
        raise AssertionError("an unexpected host: " + url)
    return opener


def test_kilo_is_the_fifth_provider_and_reuses_the_common_registry(reg):
    assert reg.all_names()[:5] == ("Antigravity", "Groq", "Z.AI", "OpenRouter", "Kilo")
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == "Kilo"][0]
    assert (url, key_var, models_var) == (CHAT, "KILO_API_KEY", "AUTOFIX_KILO_MODELS")
    assert reg.CATALOGS["Kilo"] == "https://ai-gateway.kilo.ai/api/v1/models" and "Kilo" in reg.CLOSED
    # the quotas know it too (one list of names, never a second registry)
    quota = load("ai-quota")
    assert set(quota.NAMES) == set(reg.all_names())
    assert quota.load_limits()["providers"]["Kilo"]["shared_free_models"] is True


def test_only_what_kilos_own_list_shows_free_is_free(reserve):
    found = reserve.free_catalog(KEY, kilo([]), "Kilo")
    ids = [mid for mid, _ctx in found]
    assert set(ids) == {"reflection/beam-contributor", "baidu/ernie-5.5-flash-preview:free",
                        "nvidia/nemotron-3-ultra-550b-a55b:free", "recursive/flint-v1.1:free"}
    # the largest context first
    assert ids[0] in ("reflection/beam-contributor", "baidu/ernie-5.5-flash-preview:free")
    # no list at all: None (the caller then asks no Kilo model)
    assert reserve.free_catalog(KEY, kilo([], catalog=None), "Kilo") is None
    assert reserve.free_catalog(KEY, kilo([], catalog={"oops": 1}), "Kilo") is None


def test_routers_are_refused_by_name_even_from_the_variable(reg, reserve, capsys):
    assert not reg.is_free_model("Kilo", "kilo-auto/free") and not reg.is_free_model("Kilo", "kilo-auto/small")
    assert not reg.is_free_model("Kilo", "openrouter/free")
    plan = reserve.chain({"KILO_API_KEY": KEY, "AUTOFIX_KILO_MODELS": "kilo-auto/free,reflection/beam-contributor"})
    assert [p[3] for p in plan if p[0] == "Kilo"] == ["reflection/beam-contributor"]
    assert "refused" in capsys.readouterr().out


def test_a_candidate_is_not_asked_by_the_automatic_fix_until_admitted(reg, reserve):
    # admitted on the owner's order of 2026-12-03: every candidate, the four that fixed the real test task first;
    # a model that is not admitted (one of Kilo's other free models) is not asked by the automatic fix
    admitted = [r for r in reg.RESERVES if r[0] == "Kilo"][0][4]
    assert list(admitted) == ["reflection/beam-contributor", "nvidia/nemotron-3-ultra-550b-a55b:free",
                              "nvidia/nemotron-3.5-super-vl:free", "recursive/flint-v1.1:free",
                              "baidu/ernie-5.5-flash-preview:free"]
    assert set(admitted) == set(reg.KILO_CANDIDATES)
    asked = [p[3] for p in reserve.chain({"KILO_API_KEY": KEY}) if p[0] == "Kilo"]
    assert asked == list(admitted) and "particle-ai/particle-1:free" not in asked
    # nor does the weekly discovery hand it models (AUTOFIX_DISCOVERED is for the providers without a list)
    assert reg.discovered({"AUTOFIX_DISCOVERED": "Kilo:reflection/beam-contributor"}) == {}


def test_kilos_models_take_turns_as_the_first_asked(reg, reserve):
    # a model is asked only when the one before it gave no fix: without turns the first one would be the only one
    # ever tried (2026-12-04, the first bench round: only reflection/beam-contributor answered)
    admitted = list([r for r in reg.RESERVES if r[0] == "Kilo"][0][4])
    firsts = []
    for n in range(len(admitted)):
        asked = [p[3] for p in reserve.chain({"KILO_API_KEY": KEY, "GITHUB_RUN_NUMBER": str(n + 1)})
                 if p[0] == "Kilo"]
        assert sorted(asked) == sorted(admitted)          # all of them, in a turned order
        firsts.append(asked[0])
    assert sorted(firsts) == sorted(admitted)
    assert [p[3] for p in reserve.chain({"KILO_API_KEY": KEY, "GITHUB_RUN_NUMBER": "x"}) if p[0] == "Kilo"] == \
        admitted
    # every provider's models take turns: no order judged by an older bench decides who is asked first (2026-12-07)
    for env in ({"GROQ_API_KEY": "g"}, {"GEMINI_API_KEY": "g"}):
        plan = [p[3] for p in reserve.chain(env)]
        assert [p[3] for p in reserve.chain(dict(env, GITHUB_RUN_NUMBER="1"))] == plan[1:] + plan[:1]


def test_the_list_of_the_run_decides_and_no_list_means_no_kilo(reserve):
    env = {"KILO_API_KEY": KEY, "AUTOFIX_KILO_MODELS":
           "recursive/flint-v1.1,reflection/beam-contributor,cheap/looks-free:free"}
    plan = reserve.chain(env)
    got = reserve.refreshed(plan, kilo([]))
    assert [p[3] for p in got if p[0] == "Kilo"] == ["reflection/beam-contributor"]   # the paid twin is gone
    # never more than what was admitted: Kilo's other free models are not added
    assert len([p for p in got if p[0] == "Kilo"]) == 1
    # the list cannot be read: no Kilo model at all (fail closed), the others untouched
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    got = reserve.refreshed([other] + plan, kilo([], catalog=None))
    assert got == [other]
    # spent or waiting for real work today: its list is not read, and it is not asked
    seen = []
    assert reserve.refreshed(plan, kilo(seen), skip={"Kilo"}) == [] and seen == []


def test_money_asked_stops_kilo_and_is_never_a_quota(reserve):
    body = {"error": {"message": "Insufficient balance. Please add credits to continue.", "code": 402,
                      "metadata": {"buyCreditsUrl": "https://app.kilo.ai/credits"}}}
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(402, body)))
    assert e.value.args[0] == "unavailable"
    # the same words on another status, too
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(403, body)))
    assert e.value.args[0] == "unavailable"
    # an answer that reports a cost is not free either
    def costly(req, timeout=0):
        return Answer({"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
                       "usage": {"total_tokens": 9, "cost": 0.0002}})
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}], opener=costly)
    assert e.value.args[0] == "unavailable"


def test_the_free_models_limit_leaves_kilo_alone_and_a_busy_model_does_not(reserve):
    quota = load("ai-quota")
    limits = quota.load_limits()
    conf = limits["providers"]["Kilo"]
    said = json.dumps({"error": {"message": "Rate limit exceeded for free models. Please try again later.",
                                 "code": 429}})
    # the limit is of an hour, by IP: longer than a run, so the provider is left alone (and checked again later)
    assert quota.rate_limit_scope(conf, {}, said)[0] == "day"
    spend = quota.Budget(limits, None, "automation/update/x")
    spend.note("Kilo", 10, status=429, body=said)
    assert spend.spent("Kilo")
    # one free model busy at its own provider (seen on 2026-12-03): that model only, the next one at once
    busy = {"error": {"message": "Provider returned error", "code": 429, "metadata": {
        "raw": "baidu/ernie-5.5-flash-preview:free is temporarily rate-limited upstream. Please retry shortly",
        "provider_name": "Baidu"}}}
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "baidu/ernie-5.5-flash-preview:free", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(429, busy)))
    assert e.value.args[0] == "quota" and e.value.args[-1] == "model" and e.value.args[2] == 0
    other = quota.Budget(limits, None, "automation/update/x")
    other.note("Kilo", 10, status=429, body=json.dumps(busy))
    assert not other.spent("Kilo")
    # 503 (a provider of one model unavailable, even an upstream 402) is that model's: the next model, Kilo stays
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "baidu/ernie-5.5-flash-preview:free", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(503, {"error": {"message": "provider temporarily unavailable",
                                                         "code": 503}})))
    assert e.value.args[0] == "temporary"
    # a model gone (404) is that model's: the next one
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "gone/model:free", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(404, {"error": {"message": "model not found", "code": 404}})))
    assert e.value.args[0] == "config"
    # a refused key is the key's: the next provider
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}],
                    opener=kilo([], chat=(401, {"error": {"message": "invalid or missing API key", "code": 401}})))
    assert e.value.args[0] == "auth"


def test_an_answer_that_is_not_one_is_never_taken(reserve):
    for broken in ({}, {"choices": []}, {"choices": [None]}):
        with pytest.raises(reserve.Stop):
            reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}],
                        opener=lambda req, timeout=0, b=broken: Answer(b))

    def cut(req, timeout=0):
        return Answer({"choices": [{"message": {"content": ""}, "finish_reason": "length"}]})
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}], opener=cut)
    assert e.value.args[0] == "cutoff"


def test_the_key_goes_only_to_kilo_and_never_into_an_error(reserve):
    seen = []
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}],
                    opener=kilo(seen, chat=(400, {"error": {"message": "bad request for key " + KEY, "code": 400}})))
    assert KEY not in " ".join(str(a) for a in e.value.args)
    assert all(url.startswith("https://ai-gateway.kilo.ai/") for url, _h, _d in seen)
    # never in the request's body (the prompt): only in its header
    assert all(KEY.encode() not in (data or b"") for _u, _h, data in seen)


def test_reasoning_is_turned_off_with_kilos_own_switch_and_json_is_asked(reserve):
    assert reserve.reasoning_params(CHAT, "reflection/beam-contributor", "off") == {"reasoning": {"enabled": False}}
    assert reserve.reasoning_params(CHAT, "reflection/beam-contributor", "less") == {}
    seen = []
    reserve.ask(CHAT, KEY, "reflection/beam-contributor", [{"role": "user", "content": "x"}], opener=kilo(seen))
    assert json.loads(seen[0][2])["response_format"] == {"type": "json_object"}


def test_the_weekly_check_proves_kilo_free_from_its_own_list():
    check = load("provider-check")
    seen = []
    rows = check.check({"KILO_API_KEY": KEY, "AUTOFIX_KILO_MODELS": "recursive/flint-v1.1,reflection/beam-contributor"},
                       kilo(seen))
    by = {r["model"]: r for r in rows}
    assert by["recursive/flint-v1.1"]["state"] == "unavailable"
    assert by["reflection/beam-contributor"]["state"] == "available"
    assert by["reflection/beam-contributor"]["free"].startswith("proven")
    # one tiny question, to a free model only
    asked = [json.loads(d)["model"] for url, _h, d in seen if url == CHAT]
    assert asked == ["reflection/beam-contributor"]
    # no model named: the admitted ones (all of them candidates) are checked
    rows = check.check({"KILO_API_KEY": KEY}, kilo([]))
    assert {r["model"] for r in rows} <= set(load("ai-providers").KILO_CANDIDATES)
    # no list: failing, nothing asked
    seen = []
    rows = check.check({"KILO_API_KEY": KEY}, kilo(seen, catalog=None))
    assert [r["state"] for r in rows] == ["failing"] and not [u for u, _h, _d in seen if u == CHAT]
    assert KEY not in json.dumps(rows)
    # a billing answer marks Kilo unavailable (the automatic fix then skips it)
    rows = check.check({"KILO_API_KEY": KEY, "AUTOFIX_KILO_MODELS": "reflection/beam-contributor"},
                       kilo([], chat=(402, {"error": {"message": "Insufficient balance", "code": 402}})))
    assert check.unavailable_of(rows) == ["Kilo"]


def test_the_weekly_check_asks_the_next_free_model_when_one_gives_no_answer():
    check = load("provider-check")
    env = {"KILO_API_KEY": KEY}
    # the first free candidate answers HTTP 500 (2026-12-06, on another provider): that says nothing of the
    # provider, the next one is asked
    seen, served = [], kilo([])

    def first_broken(req, timeout=0):
        if req.full_url == CHAT and not [u for u, _d in seen if u == CHAT]:
            seen.append((CHAT, req.data))
            raise urllib.error.HTTPError(CHAT, 500, "error", {}, io.BytesIO(b"{}"))
        seen.append((req.full_url, req.data))
        return served(req, timeout)
    rows = [r for r in check.check(env, first_broken) if r["state"] != "unavailable"]
    assert [r["state"] for r in rows] == ["busy", "available"]
    assert [json.loads(d)["model"] for u, d in seen if u == CHAT] == [r["model"] for r in rows]
    # none answers: a few are asked, never the whole list, and money asked stops at once
    seen = []
    rows = check.check(env, kilo(seen, chat=(500, {})))
    assert len([u for u, _h, _d in seen if u == CHAT]) == check.LISTED_TRIES == 3
    assert check.unavailable_of(rows) == []
    seen = []
    rows = check.check(env, kilo(seen, chat=(402, {"error": {"message": "no", "code": 402}})))
    assert len([u for u, _h, _d in seen if u == CHAT]) == 1 and check.unavailable_of(rows) == ["Kilo"]


def test_the_reviewer_reads_kilos_list_too():
    review = load("ai-review")
    reserve = load("autofix-reserve")
    env = {"KILO_API_KEY": KEY, "AUTOFIX_KILO_MODELS": "recursive/flint-v1.1,reflection/beam-contributor"}
    assert [m for m, _b, _f in review.models_of("Kilo", env, reserve, kilo([]))] == ["reflection/beam-contributor"]
    assert review.models_of("Kilo", env, reserve, kilo([], catalog=None)) == []
    assert review.author_of("Author: Kilo / reflection/beam-contributor") == "Kilo"


def test_the_workflows_hand_the_key_to_the_steps_that_ask_only():
    for name in ("automat-fix.yml", "automat-bench.yml", "health.yml", "ai-review.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text("utf-8")
        assert "KILO_API_KEY: ${{ secrets.KILO_API_KEY }}" in text, name
        # never printed, never put in a file or an output
        for line in text.splitlines():
            if "KILO_API_KEY" in line and "secrets.KILO_API_KEY" not in line:
                assert re.search(r"^\s*#|\"KILO_API_KEY\"|KILO_API_KEY\)|KILO_API_KEY e", line), (name, line)
    fix = (ROOT / ".github" / "workflows" / "automat-fix.yml").read_text("utf-8")
    # a runner for Kilo only when a model of it is admitted
    assert 'names="$names,Kilo"' in fix and "r[4]" in fix
