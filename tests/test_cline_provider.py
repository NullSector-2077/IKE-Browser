"""Cline, AUTOMAT's seventh free provider (2026-12-06).

Free only, and proven at each run: a Cline model is asked only while Cline's own public list of that moment shows
it at price zero and its name ends in ":free"; no list, no Cline; a router, an anonymous model, an alias and a model
that is not a text chat model are never asked; no model is admitted to the automatic fix before the bench
(tools/ai-providers.py CLINE_CANDIDATES). Cline alone is asked for one whole OpenAI answer ("stream": false and its
header, tools/ai-providers.py ENDPOINT_NEEDS); a request that asks for money, or a 403 to a free model, stops the
provider; the key goes to Cline's chat endpoint only, never to its list, a log or a file. Offline: a fake Cline, no
key, no network.
"""

import importlib.util
import io
import json
import re
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "cline-test-key-0123456789"
CHAT = "https://api.cline.bot/api/v1/chat/completions"
LIST = "https://api.cline.bot/api/v1/ai/cline/models"
FLINT = "recursive/flint-v1.1:free"
ASK = [{"role": "user", "content": "x"}]


def load(name):
    spec = importlib.util.spec_from_file_location("cline_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture(scope="module")
def reserve():
    return load("autofix-reserve")


def model(mid, prices=None, ctx=1_000_000, out=65_536, params=("reasoning", "tools"), tokenizer="Other",
          gives=("text",)):
    return {"id": mid, "context_length": ctx,
            "pricing": {"prompt": "0", "completion": "0"} if prices is None else prices,
            "architecture": {"output_modalities": list(gives), "tokenizer": tokenizer},
            "top_provider": {"max_completion_tokens": out}, "supported_parameters": list(params)}


# a slice of Cline's own list of 2026-12-06 (the shape of OpenRouter's list: no "isFree"), and the traps around it
CATALOG = {"data": [
    model("stealth/tinsel-alpha", ctx=1_048_576),                           # price zero, anonymous, no ":free"
    model("~recursive/flint-latest:free", ctx=262_144, tokenizer="Router"),  # an alias that changes model
    model(FLINT, ctx=262_144),
    model("baidu/ernie-5.5-flash-preview:free", ctx=1_024_000),
    model("google/gemma-4-31b-it:free", ctx=262_144, out=32_768),
    model("google/gemma-4-31b-it", prices={"prompt": "0.0000002", "completion": "0.0000004"}),      # the paid twin
    model("google/lyria-3-pro-preview", ctx=1_048_576, params=("response_format",), gives=("text", "audio")),
    model("google/lyria-4:free", params=("response_format",), gives=("text", "audio")),   # music, were it ":free"
    model("other/song-maker:free", params=("response_format",), gives=("text", "audio")),  # not text alone
    model("openrouter/free", ctx=200_000, tokenizer="Router"),              # picks its own model
    model("openrouter/auto", prices={"prompt": "-1", "completion": "-1"}, tokenizer="Router"),
    model("cheap/looks-free:free", prices={"prompt": "0", "completion": "0.0000001"}),     # a price above zero
    model("unknown/price:free", prices={"prompt": "-1", "completion": "-1"}),              # a price nobody knows
    model("half/priced:free", prices={"prompt": "0"}),                      # no price of the answer: not proven
    model("nopricing/model:free", prices={}),
    model("free/by-price-only"),                                            # price zero, but no ":free"
    model("scaledown/toolcall:free", params=("tools",)),                    # only calls tools
    model("liquid/lfm-3-1.7b:free", ctx=262_144, out=8_192),                # too small an answer for a fix
]}
OK_ANSWER = {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}],
             "usage": {"prompt_tokens": 5, "completion_tokens": 1, "total_tokens": 6}}


class Answer:
    status = 200

    def __init__(self, data, headers=None):
        self.data, self.headers = data, headers or {}

    def read(self, _limit=None):
        return self.data if isinstance(self.data, bytes) else json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def cline(seen, catalog=CATALOG, chat=None):
    """A fake Cline: its list of models, and a chat answer: an error (status, body), what is given, or "OK"."""
    def opener(req, timeout=0):
        url = req.full_url
        seen.append((url, {k.lower(): v for k, v in req.header_items()}, req.data))
        if url == LIST:
            if catalog is None:
                raise urllib.error.URLError("unreachable")
            return Answer(catalog)
        if url == CHAT:
            if isinstance(chat, tuple):
                status, body = chat
                raise urllib.error.HTTPError(url, status, "error", {}, io.BytesIO(json.dumps(body).encode()))
            return Answer(OK_ANSWER if chat is None else chat)
        raise AssertionError("an unexpected host: " + url)
    return opener


def stop_of(reserve, chat, mid=FLINT):
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, mid, ASK, opener=cline([], chat=chat))
    return e.value.args


def test_cline_is_the_seventh_provider_and_reuses_the_common_registry(reg):
    assert reg.all_names() == ("Antigravity", "Groq", "Z.AI", "OpenRouter", "Kilo", "OpenCode", "Cline")
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == "Cline"][0]
    assert (url, key_var, models_var) == (CHAT, "CLINE_API_KEY", "AUTOFIX_CLINE_MODELS")
    assert reg.CATALOGS["Cline"] == LIST and "Cline" in reg.CLOSED and "Cline" not in reg.ALL_FREE
    assert reg.FREE_SUFFIX["Cline"] == ":free" and "Cline" in reg.KEYLESS
    # the quotas know it too (one list of names, never a second registry), with no number of Cline's own
    quota = load("ai-quota")
    assert tuple(quota.NAMES) == reg.all_names()
    conf = json.loads((ROOT / "tools/ai-quota.json").read_text("utf-8"))["providers"]["Cline"]
    assert conf["tokens_per_minute"] is None and conf["headers"] == {} and conf["model_words"] == []
    assert "not a limit Cline names" in conf["source"] and conf["verified"] is False


def test_only_what_clines_own_list_shows_free_with_the_suffix_is_free(reserve):
    found = reserve.free_catalog(KEY, cline([]), "Cline")
    assert [mid for mid, _ctx in found] == ["baidu/ernie-5.5-flash-preview:free", "google/gemma-4-31b-it:free",
                                            FLINT]                           # the largest context first
    # no list at all: None (the caller then asks no Cline model)
    assert reserve.free_catalog(KEY, cline([], catalog=None), "Cline") is None
    assert reserve.free_catalog(KEY, cline([], catalog={"oops": 1}), "Cline") is None
    assert reserve.free_catalog(KEY, cline([], catalog=b"data: {\"not\": \"json\"}\n\n"), "Cline") is None


def test_the_list_is_read_without_the_key(reserve):
    seen = []
    reserve.free_catalog(KEY, cline(seen), "Cline")
    (url, headers, data), = seen
    assert url == LIST and data is None and "authorization" not in headers
    assert KEY not in json.dumps(headers) and headers["user-agent"] == "IKE-autofix"
    # Kilo's list is still read with Kilo's key, as before
    seen = []
    reserve.free_catalog("kilo-key", lambda req, timeout=0: seen.append(dict(req.header_items())) or Answer(
        {"data": []}), "Kilo")
    assert seen[0]["Authorization"] == "Bearer kilo-key"


def test_routers_anonymous_models_aliases_and_music_are_refused_by_name(reg, reserve, capsys):
    for never in ("openrouter/free", "openrouter/any:free", "stealth/tinsel-alpha", "stealth/any:free",
                  "~recursive/flint-latest:free", "google/lyria-3-pro-preview", "google/lyria-4:free"):
        assert not reg.is_free_model("Cline", never), never
    assert not reg.is_free_model("Cline", "recursive/flint-v1.1")            # the suffix is needed too
    assert not reg.is_free_model("Cline", "") and reg.is_free_model("Cline", FLINT)
    # also when the variable names them
    plan = reserve.chain({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS":
                          "openrouter/free,stealth/tinsel-alpha,~recursive/flint-latest:free,free/by-price-only,"
                          + FLINT})
    assert [p[3] for p in plan if p[0] == "Cline"] == [FLINT]
    assert capsys.readouterr().out.count("refused") == 4
    # the rules of the other providers are theirs: OpenRouter's router is still OpenRouter's last resort
    assert reg.is_free_model("OpenRouter", reg.FREE_ROUTER) and not reg.is_free_model("Kilo", "kilo-auto/free")
    assert reg.is_free_model("Kilo", "stealth/glyph-cluster")                # Kilo's rule of names is unchanged


def test_no_model_is_asked_by_the_automatic_fix_until_admitted(reg, reserve):
    assert [r for r in reg.RESERVES if r[0] == "Cline"][0][4] == ()
    assert [p for p in reserve.chain({"CLINE_API_KEY": KEY}) if p[0] == "Cline"] == []
    # the candidates of the bench: each one free by the rule of names, none twice, and Cline's alone
    assert len(reg.CLINE_CANDIDATES) == len(set(reg.CLINE_CANDIDATES)) == 9
    assert all(reg.is_free_model("Cline", m) for m in reg.CLINE_CANDIDATES)
    assert reg.CANDIDATES == {"Kilo": reg.KILO_CANDIDATES, "Cline": reg.CLINE_CANDIDATES}
    # nor does the weekly discovery hand it models (AUTOFIX_DISCOVERED is for the providers without a list)
    assert reg.discovered({"AUTOFIX_DISCOVERED": "Cline:" + FLINT}) == {}
    # the workflows start a runner for Cline only when a model of it is admitted
    for name in ("automat-fix.yml", "automat-bench.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text("utf-8")
        assert 'r[0] == "Cline" and r[4]' in text, name
        assert ('if [ "$HAS_CLINE" = "true" ] && { [ -n "$CLINE_MODELS" ] || [ -n "$cline" ]; }; then '
                'names="$names,Cline"; fi') in text, name


def test_the_list_of_the_run_decides_and_no_list_means_no_cline(reserve):
    env = {"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": "cheap/looks-free:free,gone/model:free," + FLINT}
    plan = reserve.chain(env)
    assert len(plan) == 3                                                   # free by their names alone
    got = reserve.refreshed(plan, cline([]))
    assert [p[3] for p in got if p[0] == "Cline"] == [FLINT]               # the priced one and the gone one are out
    # the list cannot be read: no Cline model at all (fail closed), the others untouched
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    assert reserve.refreshed([other] + plan, cline([], catalog=None)) == [other]
    # spent or waiting for real work today: its list is not read, and it is not asked
    seen = []
    assert reserve.refreshed(plan, cline(seen), skip={"Cline"}) == [] and seen == []


def test_one_whole_openai_answer_is_asked_of_cline_alone(reg, reserve):
    seen = []
    assert reserve.ask(CHAT, KEY, FLINT, ASK, opener=cline(seen)) == "OK"
    (url, headers, data), = seen
    body = json.loads(data)
    assert url == CHAT and body["stream"] is False and headers["x-response-format"] == "openai"
    assert body["model"] == FLINT and headers["authorization"] == "Bearer " + KEY
    # nothing Cline was not shown to take: no reasoning switch, no JSON mode
    assert "reasoning" not in body and "response_format" not in body
    assert reserve.reasoning_params(CHAT, FLINT, "off") == {}
    # the other endpoints get neither the field nor the header
    for name, other, _key, _var, _models, _budget, _tokens in reg.RESERVES:
        if name in ("Cline", "OpenCode"):
            continue
        seen = []
        reserve.ask(other, "k", "a-model", ASK, opener=lambda req, timeout=0: seen.append(
            ({k.lower() for k, _v in req.header_items()}, json.loads(req.data))) or Answer(OK_ANSWER))
        assert "stream" not in seen[0][1] and "x-response-format" not in seen[0][0], name
    seen = []
    reserve.ask(reg.GEMINI_OPENAI, "k", "gemini-4-hydrogen", ASK, opener=lambda req, timeout=0: seen.append(
        json.loads(req.data)) or Answer(OK_ANSWER))
    assert "stream" not in seen[0]
    # the table is the one place: only Cline's host is in it
    assert list(reg.ENDPOINT_NEEDS) == ["api.cline.bot/"]
    assert reg.endpoint_needs("https://openrouter.ai/api/v1/chat/completions") == reg.NO_NEEDS


def test_an_answer_that_is_not_one_whole_openai_answer_is_never_taken(reserve):
    # a stream of events ("stream": false ignored), and the completion inside "data" (the header ignored)
    events = b'data: {"choices": [{"delta": {"content": "OK"}}]}\n\ndata: [DONE]\n\n'
    wrapped = {"success": True, "data": dict(OK_ANSWER)}
    for broken in (events, wrapped, {}, {"choices": []}, {"choices": [None]}):
        assert stop_of(reserve, broken)[0] == "temporary"
    cut = {"choices": [{"message": {"content": ""}, "finish_reason": "length"}]}
    assert stop_of(reserve, cut)[0] == "cutoff"


def test_money_asked_stops_cline_and_is_never_a_quota(reserve):
    credits = {"error": {"message": "Insufficient credits", "code": 402}}
    assert stop_of(reserve, (402, credits))[0] == "unavailable"
    assert stop_of(reserve, (402, {}))[0] == "unavailable"                 # the status alone says it
    assert stop_of(reserve, (429, credits))[0] == "unavailable"            # the same words on another status
    # an answer that reports a cost is not free either, whatever the list said
    costly = dict(OK_ANSWER, usage={"total_tokens": 9, "cost": 0.0002})
    assert stop_of(reserve, costly) == ("unavailable", "the answer reports a cost")
    assert reserve.ask(CHAT, KEY, FLINT, ASK, opener=cline([], chat=dict(OK_ANSWER, usage={"cost": 0}))) == "OK"
    # the quota's record: money asked is never checked again by itself
    quota = load("ai-quota")
    spend = quota.Budget(quota.load_limits(), None, "automation/update/x")
    spend.note("Cline", 10, status=402, body=json.dumps(credits))
    assert spend.spent("Cline") and "not free" in spend.allows("Cline", 10)[1]


def test_free_models_refused_to_a_key_stop_cline_without_asking_again(reserve):
    refused = {"error": {"message": "Free model usage is not supported through the Cline API", "code": 403}}
    args = stop_of(reserve, (403, refused))
    assert args[0] == "unavailable" and args[3] == 403 and KEY not in " ".join(str(a) for a in args)
    # a refused key is the key's (the next provider), a model that is gone that model's, a busy service waits
    assert stop_of(reserve, (401, {"error": {"message": "invalid API key", "code": 401}}))[0] == "auth"
    assert stop_of(reserve, (404, {"error": {"message": "model not found", "code": 404}}))[0] == "config"
    assert stop_of(reserve, (429, {"error": {"message": "Too many requests", "code": 429}}))[0] == "quota"
    assert stop_of(reserve, (503, {"error": {"message": "unavailable", "code": 503}}))[0] == "temporary"
    # the others' 403 is still their key's
    def forbidden(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 403, "error", {}, io.BytesIO(b"{}"))
    with pytest.raises(reserve.Stop) as e:
        reserve.ask("https://openrouter.ai/api/v1/chat/completions", "k", "a/model:free", ASK, opener=forbidden)
    assert e.value.args[0] == "auth"


def test_a_whole_run_asks_cline_once_when_it_is_not_free(reserve, tmp_path):
    """The reserves' own loop: after a 402, or a 403 to a free model, no other Cline model is asked in that run and
    the run's record marks Cline spent (not free), so the next runs of the day do not ask it either."""
    for code in (402, 403):
        work = tmp_path / str(code)
        (work / ".autofix").mkdir(parents=True)
        (work / ".autofix" / "failure.md").write_text("FAILED tests/test_x.py::test_y\n", "utf-8")
        (work / "prompt.md").write_text("rules", "utf-8")
        seen = []
        env = {"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT + ",baidu/ernie-5.5-flash-preview:free"}
        assert reserve.main(["--workdir", str(work), "--prompt", str(work / "prompt.md"), "--status",
                             str(work / "status.json"), "--quota-limits", str(ROOT / "tools/ai-quota.json"),
                             "--quota-usage", str(work / "usage.json")], env=env,
                            opener=cline(seen, chat=(code, {"error": {"message": "no", "code": code}}))) == 0
        status = json.loads((work / "status.json").read_text("utf-8"))
        assert status["not_free"] == ["Cline"] and status["result"] == "unavailable", code
        assert [url for url, _h, _d in seen] == [LIST, CHAT]              # its list, then one request, no more
        usage = (work / "usage.json").read_text("utf-8")
        assert "not free" in usage and KEY not in usage + json.dumps(status)


def test_the_key_goes_only_to_clines_chat_and_never_into_an_error(reserve, capsys):
    seen = []
    with pytest.raises(reserve.Stop) as e:
        reserve.ask(CHAT, KEY, FLINT, ASK, opener=cline(seen, chat=(400, {"error": {
            "message": "bad request for key " + KEY, "code": 400}})))
    assert KEY not in " ".join(str(a) for a in e.value.args)
    assert [url for url, _h, _d in seen] == [CHAT]
    # never in the request's body (the prompt): only in its header
    assert all(KEY.encode() not in (data or b"") for _u, _h, data in seen)
    assert KEY not in capsys.readouterr().out


def test_the_weekly_check_proves_cline_free_from_its_own_list_and_says_when_it_is_not():
    check = load("provider-check")
    seen = []
    rows = check.check({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": "google/gemma-4-31b-it,free/by-price-only,"
                        + FLINT}, cline(seen))
    by = {r["model"]: r for r in rows}
    assert by["google/gemma-4-31b-it"]["state"] == by["free/by-price-only"]["state"] == "unavailable"
    assert by[FLINT]["state"] == "available" and by[FLINT]["free"].startswith("proven")
    assert {r["provider"] for r in rows} == {"Cline"}
    # one tiny question, to a free model only, as one whole OpenAI answer; the key never goes to another host
    asked = [(json.loads(d), h) for url, h, d in seen if url == CHAT]
    assert [(b["model"], b["stream"], h["x-response-format"]) for b, h in asked] == [(FLINT, False, "openai")]
    assert {url for url, _h, _d in seen} == {LIST, CHAT}
    assert all("authorization" not in h for url, h, _d in seen if url == LIST)
    # no model named: the candidates of the bench, the first free one asked
    rows = check.check({"CLINE_API_KEY": KEY}, cline([]))
    assert {r["model"] for r in rows} <= set(load("ai-providers").CLINE_CANDIDATES)
    assert [r["model"] for r in rows if r["state"] == "available"] == [FLINT]
    # no list: failing, nothing asked
    seen = []
    rows = check.check({"CLINE_API_KEY": KEY}, cline(seen, catalog=None))
    assert [r["state"] for r in rows] == ["failing"] and not [u for u, _h, _d in seen if u == CHAT]
    assert KEY not in json.dumps(rows)
    # money asked, or its free models refused to a key: unavailable (the automatic fix then skips it), said plainly
    for status, words in ((402, "billing"), (403, "its free models are not served to a key (HTTP 403)")):
        rows = check.check({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT},
                           cline([], chat=(status, {"error": {"message": "no", "code": status}})))
        assert check.unavailable_of(rows) == ["Cline"] and words in rows[0]["reason"], status
        assert words in check.markdown(check.summary(rows))
    # a refused key is the key's fault, and a busy service no fault
    rows = check.check({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT}, cline([], chat=(401, {})))
    assert rows[0]["state"] == "failing" and check.unavailable_of(rows) == []
    rows = check.check({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT}, cline([], chat=(429, {})))
    assert rows[0]["state"] == "busy"
    # an answer with a cost is not free
    rows = check.check({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT},
                       cline([], chat=dict(OK_ANSWER, usage={"cost": 0.01})))
    assert check.unavailable_of(rows) == ["Cline"]


def test_the_weekly_check_asks_the_next_free_model_when_one_gives_no_answer():
    check = load("provider-check")
    # the first free candidate answers HTTP 500 (2026-12-06): that says nothing of Cline, the next one is asked
    seen, served = [], cline([])

    def first_broken(req, timeout=0):
        chats = [u for u, _h, _d in seen if u == CHAT]
        if req.full_url == CHAT and not chats:
            seen.append((CHAT, {}, req.data))
            raise urllib.error.HTTPError(CHAT, 500, "error", {}, io.BytesIO(b"{}"))
        seen.append((req.full_url, {}, req.data))
        return served(req, timeout)
    rows = [r for r in check.check({"CLINE_API_KEY": KEY}, first_broken) if r["state"] != "unavailable"]
    assert [r["state"] for r in rows] == ["busy", "available"]
    assert [json.loads(d)["model"] for u, _h, d in seen if u == CHAT] == [r["model"] for r in rows]
    # none answers: a few are asked, never the whole list, and money asked stops at once
    seen = []
    rows = check.check({"CLINE_API_KEY": KEY}, cline(seen, chat=(500, {})))
    assert len([u for u, _h, _d in seen if u == CHAT]) == check.LISTED_TRIES == 3
    assert check.unavailable_of(rows) == []
    seen = []
    rows = check.check({"CLINE_API_KEY": KEY}, cline(seen, chat=(402, {"error": {"message": "no", "code": 402}})))
    assert len([u for u, _h, _d in seen if u == CHAT]) == 1 and check.unavailable_of(rows) == ["Cline"]


def test_the_weekly_ping_asks_no_cline_model_while_none_is_admitted(reserve):
    seen = []
    assert reserve.ping({"CLINE_API_KEY": KEY}, cline(seen)) == [] and seen == []
    assert reserve.ping({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT}, cline(seen)) == [
        ("Cline", FLINT, "ok")]
    assert reserve.ping({"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": FLINT}, cline([], catalog=None)) == []


def test_the_reviewer_reads_clines_list_too():
    review = load("ai-review")
    reserve = load("autofix-reserve")
    env = {"CLINE_API_KEY": KEY, "AUTOFIX_CLINE_MODELS": "cheap/looks-free:free," + FLINT}
    assert [m for m, _b, _f in review.models_of("Cline", env, reserve, cline([]))] == [FLINT]
    assert review.models_of("Cline", env, reserve, cline([], catalog=None)) == []
    assert review.models_of("Cline", {"CLINE_API_KEY": KEY}, reserve, cline([])) == []      # none admitted
    assert review.author_of("Author: Cline / " + FLINT) == "Cline"


def test_the_health_check_tells_a_missing_key():
    health = (ROOT / "tools" / "automation-health.py").read_text("utf-8")
    assert '"CLINE_API_KEY": os.environ.get("HAS_CLINE_KEY", "true") == "true"' in health
    workflow = (ROOT / ".github" / "workflows" / "health.yml").read_text("utf-8")
    assert "HAS_CLINE_KEY: ${{ secrets.CLINE_API_KEY != '' }}" in workflow


def test_the_workflows_hand_the_key_to_the_steps_that_ask_only():
    steps = {"automat-fix.yml": 1, "automat-bench.yml": 1, "health.yml": 2, "ai-review.yml": 1}
    for name, count in steps.items():
        text = (ROOT / ".github" / "workflows" / name).read_text("utf-8")
        assert text.count("CLINE_API_KEY: ${{ secrets.CLINE_API_KEY }}") == count, name
        # the key itself only there, in a step's env, next to the other providers' keys; elsewhere only whether
        # it is set
        for line in text.splitlines():
            if "secrets.CLINE_API_KEY" in line:
                assert re.fullmatch(r"\s+(CLINE_API_KEY: \$\{\{ secrets\.CLINE_API_KEY \}\}"
                                    r"|HAS_CLINE(_KEY)?: \$\{\{ secrets\.CLINE_API_KEY != '' \}\})", line), (name, line)
            elif "CLINE_API_KEY" in line:       # the review's last look for a key in what it hands over
                assert name == "ai-review.yml" and '"OPENCODE_API_KEY", "CLINE_API_KEY"):' in line, (name, line)
        # each step that holds Cline's key holds the others' too: no step was given a key it did not have
        for block in re.split(r"\n      - ", text):
            if "secrets.CLINE_API_KEY }}" in block:
                assert "secrets.KILO_API_KEY }}" in block and "secrets.OPENCODE_API_KEY }}" in block, name
    # no other workflow knows the key
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        if path.name not in steps:
            assert "CLINE" not in path.read_text("utf-8"), path.name
