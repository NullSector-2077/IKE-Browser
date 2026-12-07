"""Cloudflare Workers AI, AUTOMAT's seventh free provider (the owner, 2026-12-06).

Free only, and proven at each run: Cloudflare is asked only while a model that its own list marks for the paid plan
refuses the account (403, code 5035: the Workers Free plan, where nothing can be bought), with a question that holds
no message and so runs no model; only admitted models that its list of that moment shows on the free allocation are
asked; no list or no proof, no Cloudflare. The address names the account, which, like the key, is in no log and no
file. The day's allocation (429, code 3036) leaves the provider alone, one model out of capacity (code 3040) or
withdrawn (410) is the next model's turn. Offline: a fake Cloudflare that answers as the real one did on 2026-12-06,
no key, no network.
"""

import importlib.util
import io
import json
import re
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "cloudflare-test-token-0123456789"
ACCOUNT = "0123456789abcdef0123456789abcdef"
ENV = {"CLOUDFLARE_API_TOKEN": KEY, "CLOUDFLARE_ACCOUNT_ID": ACCOUNT}
BASE = "https://api.cloudflare.com/client/v4/accounts/%s/ai" % ACCOUNT
CHAT = BASE + "/v1/chat/completions"
LIST = BASE + "/models/search?task=Text%20Generation&per_page=100"


def load(name):
    spec = importlib.util.spec_from_file_location("cf_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture()
def reserve():
    return load("autofix-reserve")


def model(name, ctx=128_000, prices=(0.35, 0.75), paid=False, task="Text Generation"):
    props = [{"property_id": "context_window", "value": str(ctx)}]
    if prices:
        props.append({"property_id": "price", "value": [
            {"unit": "per M input tokens", "price": prices[0], "currency": "USD"},
            {"unit": "per M output tokens", "price": prices[1], "currency": "USD"}]})
    if paid:
        props.insert(0, {"property_id": "require_workers_paid", "value": "true"})
    return {"name": name, "task": {"name": task}, "properties": props}


# a slice of the account's own list of 2026-12-06, and the traps around it
CATALOG = {"success": True, "result": [
    model("@cf/openai/gpt-oss-120b"),
    model("@cf/qwen/qwen3.8-27b", ctx=262_144, prices=(0.45, 3.2)),
    model("@cf/zai-org/glm-4.7-flash", ctx=131_072, prices=(0.0605, 0.4)),
    model("@cf/qwen/qwen2.5-coder-32b-instruct", ctx=32_768, prices=(0.66, 1)),
    model("@cf/deepseek-ai/deepseek-v4.1-flash-1017", ctx=1_048_576, prices=(0.3, 1.2), paid=True),   # paid plan
    model("@cf/zai-org/glm-5.3", ctx=1_048_576, prices=(1.4, 4.4), paid=True),
    model("@cf/meta/llama-3.3-70b-instruct-fp8-fast", ctx=24_000, prices=(0.293, 2.253)),           # too small
    model("@cf/swiss-ai/apertus-v1.5-8b", ctx=262_144, prices=None),                # on request only, no prices
    model("@cf/cloudflare/clairic", ctx=65_536, prices=None),
    model("@cf/openai/whisper", ctx=0, task="Automatic Speech Recognition"),
]}
FREE_PLAN = (403, {"errors": [{"message": "AiError: Model @cf/zai-org/glm-5.3 is not available on the Workers Free "
                                          "plan. Upgrade to access this model", "code": 5035}], "success": False})
OK = {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}],
      "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6, "neurons": 0.55}}


class Answer:
    status = 200

    def __init__(self, data):
        self.data, self.headers = data, {"cf-ai-neurons": "0.55"}

    def read(self, _limit=None):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def error(url, status, body):
    return urllib.error.HTTPError(url, status, "error", {}, io.BytesIO(json.dumps(body).encode()))


def cloudflare(seen, catalog=CATALOG, plan=FREE_PLAN, chat=None):
    """A fake Cloudflare: the account's list, the plan's answer to a question with no message, and chat answers
    (status, body) or "OK"."""
    def opener(req, timeout=0):
        url = req.full_url
        seen.append((url, dict(req.header_items()), req.data))
        if url == LIST:
            if catalog is None:
                raise urllib.error.URLError("unreachable")
            return Answer(catalog)
        if url == CHAT:
            body = json.loads(req.data)
            if body["messages"] == []:
                status, said = plan
                if status == 200:
                    return Answer(OK)
                raise error(url, status, said)
            if chat:
                raise error(url, *chat)
            return Answer(OK)
        raise AssertionError("an unexpected address: " + url)
    return opener


def asked(seen):
    return [json.loads(d)["model"] for url, _h, d in seen if url == CHAT and json.loads(d)["messages"]]


def test_cloudflare_is_the_seventh_provider_and_reuses_the_common_registry(reg):
    assert reg.all_names() == ("Antigravity", "Groq", "Z.AI", "OpenRouter", "Kilo", "OpenCode", "Cloudflare")
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == "Cloudflare"][0]
    assert (key_var, models_var) == ("CLOUDFLARE_API_TOKEN", "AUTOFIX_CLOUDFLARE_MODELS")
    assert reg.endpoint("Cloudflare", url, ENV) == CHAT and reg.cloudflare_list(CHAT) == LIST
    assert "Cloudflare" in reg.CATALOGS and "Cloudflare" in reg.CLOSED and "Cloudflare" not in reg.ALL_FREE
    # few neurons a day: smaller requests than the others', and no model its own list marks for the paid plan
    assert budget <= 60_000 and tokens <= 6_000
    assert default and not set(default) & {m["name"] for m in CATALOG["result"] if "paid" in json.dumps(m)}
    quota = load("ai-quota")
    assert set(quota.NAMES) == set(reg.all_names())
    conf = quota.load_limits()["providers"]["Cloudflare"]
    assert conf["shared_free_models"] is True and conf["reset"]["zone"] == "UTC"


def test_no_account_or_a_wrong_one_means_no_cloudflare(reg, reserve):
    assert [p for p in reserve.chain({"CLOUDFLARE_API_TOKEN": KEY}) if p[0] == "Cloudflare"] == []
    for wrong in ("", "abc", ACCOUNT + "0", "../" + ACCOUNT[3:], ACCOUNT.upper()):
        env = dict(ENV, CLOUDFLARE_ACCOUNT_ID=wrong)
        assert [p for p in reserve.chain(env) if p[0] == "Cloudflare"] == [], wrong
    plan = [p for p in reserve.chain(ENV) if p[0] == "Cloudflare"]
    assert plan and {p[1] for p in plan} == {CHAT} and {p[2] for p in plan} == {KEY}
    # the other providers' addresses are what they were
    assert reg.endpoint("Groq", "https://api.groq.com/openai/v1/chat/completions", ENV).endswith("/chat/completions")


def test_only_what_the_accounts_own_list_shows_on_the_free_allocation_is_free(reserve):
    seen = []
    found = reserve.free_catalog(KEY, cloudflare(seen), "Cloudflare", CHAT)
    assert [mid for mid, _ctx in found] == ["@cf/qwen/qwen3.8-27b", "@cf/zai-org/glm-4.7-flash",
                                            "@cf/openai/gpt-oss-120b", "@cf/qwen/qwen2.5-coder-32b-instruct"]
    # no list, a list that is not one, or an error: None (the caller asks no Cloudflare model)
    assert reserve.free_catalog(KEY, cloudflare([], catalog=None), "Cloudflare", CHAT) is None
    assert reserve.free_catalog(KEY, cloudflare([], catalog={"result": None}), "Cloudflare", CHAT) is None


def test_the_free_plan_is_proven_with_a_question_that_runs_no_model(reserve):
    seen = []
    assert reserve.free_catalog(KEY, cloudflare(seen), "Cloudflare", CHAT)
    proofs = [json.loads(d) for url, _h, d in seen if url == CHAT]
    assert proofs == [{"model": "@cf/deepseek-ai/deepseek-v4.1-flash-1017", "messages": []}]
    # a model of the paid plan that answers, or any other answer, proves nothing: no Cloudflare at all
    for plan in ((200, OK), (400, {"errors": [{"code": "invalid_type", "message": "Required"}]}),
                 (403, {"errors": [{"code": 10000, "message": "Authentication error"}]}), (429, {"errors": []}),
                 (500, {})):
        assert reserve.free_catalog(KEY, cloudflare([], plan=plan), "Cloudflare", CHAT) is None, plan
    # no model of the paid plan in the list: the plan cannot be proven, so not asked
    only_free = {"result": [m for m in CATALOG["result"] if "require_workers_paid" not in json.dumps(m)]}
    seen = []
    assert reserve.free_catalog(KEY, cloudflare(seen, catalog=only_free), "Cloudflare", CHAT) is None
    assert [u for u, _h, _d in seen if u == CHAT] == []


def test_the_list_and_the_plan_of_the_run_decide_and_only_admitted_models_are_asked(reserve):
    env = dict(ENV, AUTOFIX_CLOUDFLARE_MODELS="@cf/zai-org/glm-5.3,@cf/openai/gpt-oss-120b,"
                                              "@cf/meta/llama-3.3-70b-instruct-fp8-fast,@cf/zai-org/glm-4.7-flash")
    plan = reserve.chain(env)
    got = reserve.refreshed(plan, cloudflare([]))
    assert [p[3] for p in got] == ["@cf/openai/gpt-oss-120b", "@cf/zai-org/glm-4.7-flash"]
    # the account not proven on the free plan: none at all (fail closed), the others untouched
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    assert reserve.refreshed([other] + plan, cloudflare([], plan=(200, OK))) == [other]
    # spent or waiting for real work today: its list is not read, and it is not asked
    seen = []
    assert reserve.refreshed(plan, cloudflare(seen), skip={"Cloudflare"}) == [] and seen == []


def test_money_asked_stops_cloudflare_and_the_days_allocation_is_a_quota(reserve):
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/zai-org/glm-5.3", [{"role": "user", "content": "x"}],
                    opener=cloudflare([], chat=FREE_PLAN))
    assert e.value.args[0] == "unavailable"
    assert reserve.billing_in("This model requires a Workers Paid plan. See pricing for details.")
    # the day's allocation says "upgrade" too: that is no request for money, the provider is spent until 00:00 UTC
    day = {"errors": [{"message": "AiError: You have used up your daily free allocation of 10,000 neurons. Please "
                                  "upgrade to Cloudflare's Workers Paid plan if you would like to continue usage.",
                       "code": 3036}], "success": False}
    assert not reserve.billing_in(json.dumps(day))
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/openai/gpt-oss-120b", [{"role": "user", "content": "x"}],
                    opener=cloudflare([], chat=(429, day)))
    assert e.value.args[0] == "quota" and "3036" in e.value.args[1]
    quota = load("ai-quota")
    limits = quota.load_limits()
    assert quota.rate_limit_scope(limits["providers"]["Cloudflare"], {}, json.dumps(day))[0] == "day"
    spend = quota.Budget(limits, None, "automation/update/x")
    spend.note("Cloudflare", 10, status=429, body=json.dumps(day))
    assert spend.spent("Cloudflare")
    # and the next run says so: left out of the chain with its reason, never "no keys configured" (2026-12-07)
    waiting = reserve._waiting(spend)
    assert set(waiting) == {"Cloudflare"} and waiting["Cloudflare"].startswith("spent today (")
    ch = reserve._Chain(False)
    reserve._left_out(ch, spend, {"Cloudflare", "Groq"}, waiting)
    assert ch.outcomes == ["budget"] and spend.skipped == {"Cloudflare": waiting["Cloudflare"]}
    assert reserve._waiting(None) == {}


def test_a_model_out_of_capacity_or_withdrawn_is_that_models_only(reserve):
    busy = {"errors": [{"message": "Capacity temporarily exceeded, please try again.", "code": 3040}]}
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/qwen/qwen3.8-27b", [{"role": "user", "content": "x"}],
                    opener=cloudflare([], chat=(429, busy)))
    assert e.value.args[0] == "quota" and e.value.args[-1] == "model" and e.value.args[2] == 0
    quota = load("ai-quota")
    spend = quota.Budget(quota.load_limits(), None, "automation/update/x")
    spend.note("Cloudflare", 10, status=429, body=json.dumps(busy))
    assert not spend.spent("Cloudflare")
    for status, body in ((410, {"errors": [{"message": "AiError: Model has been deprecated: @cf/qwen/qwq-32b was "
                                                       "deprecated on 2026-11-20.", "code": 5028}]}),
                         (400, {"errors": [{"message": "AiError: No such model @cf/x/y or task", "code": 5007}]})):
        with pytest.raises(reserve.Stop) as e:
            reserve.ask(CHAT, KEY, "@cf/qwen/qwq-32b", [{"role": "user", "content": "x"}],
                        opener=cloudflare([], chat=(status, body)))
        assert e.value.args[0] == "config", status
    # too large for the model's window, refused before it runs (code 5021): the request's, never a quota
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/zai-org/glm-4.7-flash", [{"role": "user", "content": "x"}],
                    opener=cloudflare([], chat=(413, {"errors": [{"message": "AiError: Ai: The estimated number of "
                                                    "input and maximum output tokens (250057) exceeded this model "
                                                    "context window limit (131072).", "code": 5021}]})))
    assert e.value.args[0] == "toolarge"
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/openai/gpt-oss-120b", [{"role": "user", "content": "x"}],
                    opener=cloudflare([], chat=(401, {"errors": [{"code": 10000, "message": "Authentication error"}]})))
    assert e.value.args[0] == "auth"


def test_the_key_and_the_account_go_only_to_cloudflare_and_never_into_an_error(reserve):
    seen = []
    said = {"errors": [{"code": 7003, "message": "Could not route to /client/v4/accounts/%s/ai/v1/chat/completions, "
                                                 "perhaps your object identifier is invalid? %s" % (ACCOUNT, KEY)}]}
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, "@cf/openai/gpt-oss-120b", [{"role": "user", "content": "x"}],
                    opener=cloudflare(seen, chat=(404, said)))
    text = " ".join(str(a) for a in e.value.args)
    assert KEY not in text and ACCOUNT not in text and "7003" in text
    assert all(url.startswith("https://api.cloudflare.com/client/v4/accounts/") for url, _h, _d in seen)
    assert all(KEY.encode() not in (data or b"") and ACCOUNT.encode() not in (data or b"") for _u, _h, data in seen)


def test_reasoning_uses_cloudflares_own_switches_and_json_is_asked(reserve):
    assert reserve.reasoning_params(CHAT, "@cf/openai/gpt-oss-120b", "less") == {"reasoning_effort": "low"}
    assert reserve.reasoning_params(CHAT, "@cf/qwen/qwen3.8-27b", "less") == {"reasoning_effort": "low"}
    assert reserve.reasoning_params(CHAT, "@cf/zai-org/glm-4.7-flash", "less") == {}
    # gpt-oss cannot reason less than "low": no second question with nothing changed
    assert reserve.reasoning_params(CHAT, "@cf/openai/gpt-oss-120b", "off") == {}
    assert reserve.reasoning_params(CHAT, "@cf/zai-org/glm-4.7-flash", "off") == {
        "chat_template_kwargs": {"enable_thinking": False}}
    seen = []
    assert reserve.ask(CHAT, KEY, "@cf/openai/gpt-oss-120b", [{"role": "user", "content": "x"}],
                       opener=cloudflare(seen)) == "OK"
    sent = json.loads(seen[0][2])
    assert sent["response_format"] == {"type": "json_object"} and sent["reasoning_effort"] == "low"


def test_the_weekly_check_proves_cloudflare_free_from_its_plan_and_its_list():
    check = load("provider-check")
    seen = []
    env = dict(ENV, AUTOFIX_CLOUDFLARE_MODELS="@cf/zai-org/glm-5.3,@cf/openai/gpt-oss-120b")
    rows = check.check(env, cloudflare(seen))
    by = {r["model"]: r for r in rows}
    assert by["@cf/zai-org/glm-5.3"]["state"] == "unavailable"
    assert by["@cf/openai/gpt-oss-120b"]["state"] == "available"
    assert "Workers Free plan proven" in by["@cf/openai/gpt-oss-120b"]["free"]
    assert asked(seen) == ["@cf/openai/gpt-oss-120b"]
    # not proven on the free plan: failing, and no model asked
    seen = []
    rows = check.check(ENV, cloudflare(seen, plan=(200, OK)))
    assert [r["state"] for r in rows] == ["failing"] and "free plan" in rows[0]["reason"] and asked(seen) == []
    text = json.dumps(rows) + json.dumps(check.check(ENV, cloudflare([], chat=(400, {"errors": [
        {"code": 1, "message": "bad %s %s" % (KEY, ACCOUNT)}]}))))
    assert KEY not in text and ACCOUNT not in text
    # without the account, the provider is not checked at all
    assert check.check({"CLOUDFLARE_API_TOKEN": KEY}, cloudflare([])) == []


def test_the_reviewer_reads_the_list_and_the_plan_too():
    review = load("ai-review")
    reserve = load("autofix-reserve")
    env = dict(ENV, AUTOFIX_CLOUDFLARE_MODELS="@cf/zai-org/glm-5.3,@cf/openai/gpt-oss-120b")
    assert [m for m, _b, _f in review.models_of("Cloudflare", env, reserve, cloudflare([]))] == [
        "@cf/openai/gpt-oss-120b"]
    assert review.models_of("Cloudflare", env, reserve, cloudflare([], plan=(200, OK))) == []
    assert review.author_of("Author: Cloudflare / @cf/openai/gpt-oss-120b") == "Cloudflare"


def test_the_workflows_hand_the_token_and_the_account_to_the_steps_that_ask_only():
    for name in ("automat-fix.yml", "automat-bench.yml", "health.yml", "ai-review.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text("utf-8")
        for var in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"):
            assert "%s: ${{ secrets.%s }}" % (var, var) in text, (name, var)
            for line in text.splitlines():
                if var in line and "secrets.%s" % var not in line:
                    assert re.search(r"^\s*#|\"%s\"" % var, line), (name, line)
    for name in ("automat-fix.yml", "automat-bench.yml"):
        assert 'names="$names,Cloudflare"' in (ROOT / ".github" / "workflows" / name).read_text("utf-8")
