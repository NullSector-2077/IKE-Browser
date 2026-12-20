"""AUTOMAT's deadlock of 2026-11-25, reproduced and proved gone (offline: fake providers, no key, no network).

PR #111 (automation/update/lists-2026-11-22, an AI change refused by the static guard) is "retrying", so AUTOMAT
should try it again every day. For three days no attempt landed: the daily "Automatic fix" run 45559025046 asked
nobody, because every provider was skipped for a reason of its own:

- Antigravity: "rotated (this attempt starts with Z.AI)";
- Z.AI: "spent today (429: the quota of the day (it says so))", from a 429 of concurrency (Z.AI's code 1302 was
  one of its "day words");
- OpenRouter: "the reviewers' reserve: after a fix by OpenRouter only 0 other provider(s) would have room for a
  review today (none), and 2 are needed: the fix waits";
- Groq: "the request is larger than its limit per minute (7678 tokens, 6000 a minute)", which can never change.

What is proved here (the owner's rule: nothing stays behind, no human step but the signature):

1. a request larger than a provider's limit per minute is fitted to it and asked; only when even the smallest
   request cannot fit is the provider skipped, with that reason;
2. a 429 of a minute or of concurrency is waited out in the run, never the day's quota; the limit a provider tells
   is learned; a 503 is asked again with a growing pause;
3. (the reviewers' reserve and its way forward, proved here until 2026-12-02, were removed with the prediction of
   the quotas: the owner's decision of 2026-12-02, ask and believe the provider's answer); a fix still never
   reaches main without its independent reviews;
4. (the rotation of the Antigravity agent, proved here until 2026-12-02, left with the old fix);
5. the watchdog: a branch that asked nobody for two days in a row is said in the notices;
6. the deadlock replayed: that day's four reasons exactly, and someone is asked.
"""

import datetime as dt
import importlib.util
import json
import time
from pathlib import Path

import pytest
import test_automat_part2 as p2

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
NOW = dt.datetime(2026, 11, 25, 6, 14, tzinfo=dt.timezone.utc)
CANDIDATE = "automation/update/lists-2026-11-22"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_deadlock", ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


quota = load("ai-quota")
notice = load("release-notice")
LIMITS = quota.load_limits()

# Z.AI's own answers (docs.z.ai's codes, as remembered: tools/ai-quota.json words_source)
ZAI_CONCURRENCY = '{"error": {"code": "1302", "message": "High concurrency usage of this API, please reduce concurrency"}}'
ZAI_OVERLOADED = '{"error": {"code": "1305", "message": "The service may be temporarily overloaded, try again later"}}'
ZAI_DAY = ('{"error": {"code": "1308", "message": "Usage limit reached for 5 hour. Your limit will reset at '
           '2026-11-25 18:00:00"}}')
GROQ_TPM = ('{"error": {"message": "Request too large for model `qwen/qwen3.8-27b` in organization `org` service tier '
            '`on_demand` on tokens per minute (TPM): Limit 6000, Requested 7678, please reduce your message size"}}')


def state_of(**providers):
    """quota.json with each provider's row on its own day (today, for the real clock the tools use)."""
    state = quota.empty_state()
    for name, row in providers.items():
        quota._prov(state, quota.provider_day(LIMITS["providers"][name]), name).update(row)
    return state


# =====================================================================================================
# 2. A 429 of a minute is not the day's quota; a limit the provider tells is learned
# =====================================================================================================

@pytest.mark.parametrize("provider, body, headers, scope", [
    ("Z.AI", ZAI_CONCURRENCY, {}, "minute"),              # the very answer that spent Z.AI for days
    ("Z.AI", ZAI_OVERLOADED, {}, "minute"),
    ("Z.AI", ZAI_DAY, {}, "day"),
    ("Z.AI", '{"error": {"code": "1310", "message": "Weekly/Monthly Limit Exhausted"}}', {}, "day"),
    ("Z.AI", '{"usage": 13025, "id": "1302"}', {}, "minute"),        # a number elsewhere is no code
    ("Groq", GROQ_TPM, {"retry-after": "7"}, "minute"),
    ("Groq", '{"error": {"message": "Rate limit reached on requests per day (RPD): Limit 1000"}}', {}, "day"),
    ("Groq", "", {"x-ratelimit-limit-requests": "1000", "x-ratelimit-remaining-requests": "0"}, "day"),
    ("Groq", "", {"x-ratelimit-limit-tokens": "6000", "x-ratelimit-remaining-tokens": "0",
                  "x-ratelimit-reset-tokens": "7.66s"}, "minute"),
    ("OpenRouter", "Rate limit exceeded: free-models-per-day", {}, "day"),
    ("OpenRouter", "Rate limit exceeded: free-models-per-min", {}, "minute"),
    ("OpenRouter", "slow down", {"Retry-After": "7200"}, "day"),
    ("OpenRouter", '{"error": {"code": 429, "metadata": {"limit_source": "openrouter_free_tier_per_minute"}}}', {}, "minute"),
    ("OpenRouter", '{"error": {"code": 429, "metadata": {"limit_source": "upstream_provider_shared_pool"}}}', {}, "minute"),
    ("OpenRouter", '{"error": {"code": 429, "metadata": {"limit_source": "openrouter_free_tier_daily"}}}', {}, "day"),
    ("Antigravity", "Quota exceeded ... limit: 0, model: gemini-x", {}, "day"),
    ("Antigravity", "Please retry in 20s", {"retry-after": "400"}, "day"),          # over 300 s: Google's own rule
    ("Antigravity", "Quota exceeded for quota metric GenerateRequestsPerMinutePerProjectPerModel", {}, "minute"),
    ("Antigravity", "Quota exceeded: GenerateRequestsPerDayPerProjectPerModel-FreeTier", {}, "day"),
    ("Groq", "Too Many Requests", {}, "minute"),                     # nothing says which: a minute
])
def test_a_429_of_a_minute_or_of_concurrency_is_never_the_days_quota(provider, body, headers, scope):
    got, wait, why = quota.rate_limit_scope(LIMITS["providers"][provider], headers, body)
    assert got == scope, (provider, body, why)
    assert ("the quota of the day" in why) is (scope == "day")
    assert (0 < wait <= 120) if scope == "minute" else wait == 0


def test_a_minute_429_only_waits_and_the_limit_it_tells_is_learned():
    clock = [1000.0]
    b = quota.Budget(LIMITS, None, CANDIDATE, now=NOW, clock=lambda: clock[0])
    b.note("Z.AI", 100, "fix", status=429, body=ZAI_CONCURRENCY)
    assert not b.spent("Z.AI") and b.last_429["Z.AI"][0] == "minute" and b.wait_seconds("Z.AI", 100) == 60
    assert b.allows("Z.AI", 100)[0] is True                           # not spent: asked again after the wait
    b.note("Z.AI", 100, "fix", status=429, body=ZAI_DAY)
    assert "the quota of the day" in b.spent("Z.AI")
    # a request too large for Groq's minute: the limit its answer gives is learned, and kept for its day
    b.note("Groq", 0, "fix", status=413, body=GROQ_TPM.replace("6000", "5000"))
    assert b.minute_limit("Groq", "tokens") == 5000 and not b.spent("Groq")
    state = quota.merge(quota.empty_state(), json.loads(json.dumps(b.delta())), now=NOW)
    assert quota.Budget(LIMITS, state, CANDIDATE, now=NOW).minute_limit("Groq", "tokens") == 5000
    assert quota.learned_minute_tokens("no number here") is None and quota.learned_minute_tokens(GROQ_TPM) == 6000
    # the data: Z.AI's codes of concurrency and of an overloaded service are not its day's words any more
    zai = LIMITS["providers"]["Z.AI"]
    assert not any(w.endswith(("1302", "1305")) for w in zai["day_words"])
    assert {"code:1302", "code:1305"} <= set(zai["minute_words"])


def test_a_minute_429_is_waited_out_in_the_run_and_a_busy_service_is_asked_again(tmp_path):
    slept, late = [], [0]

    class Clock(p2.QuietTime):
        @staticmethod
        def sleep(seconds):
            slept.append(seconds)

        @staticmethod
        def monotonic():
            return time.monotonic() + late[0]
    env = {"ZAI_API_KEY": "zai_TESTONLY", "AUTOFIX_ZAI_MODELS": "z1", "AUTOFIX_REVIEWERS": "Antigravity,Groq,Z.AI,OpenRouter"}
    usage = tmp_path / "usage.json"
    reserve = load("autofix-reserve")
    reserve.time = Clock()
    out, seen = run_reserve(reserve, tmp_path / "a", [(429, {}, ZAI_CONCURRENCY), p2.GOOD], env,
                            ["--quota-usage", str(usage), "--candidate", CANDIDATE])
    # (the fake clock does not move while it "sleeps", so the budget's own wait before the next ask is seen too)
    assert out["result"] == "ok" and [h for h, _b in seen] == ["api.z.ai", "api.z.ai"] and slept[0] == 61
    assert "Z.AI" not in json.loads(usage.read_text())["spent"]          # never spent for the day by it
    assert out["stops"] == {"429": 1}       # what stopped its requests, for the round's record (quota.ran)
    # a 503: asked again after 5, then 15 seconds (BACKOFF), without using up the model's tries
    slept.clear()
    out, seen = run_reserve(reserve, tmp_path / "b", [(503, {}, "busy"), (503, {}, "busy"), p2.GOOD], env,
                            ["--quota-usage", str(usage)])
    assert out["result"] == "ok" and len(seen) == 3 and slept[:2] == [5, 15] and out["stops"] == {"503": 2}
    # a 503 that came after the service's own two minutes (BeatAPI, 2026-12-20: "The generation took too long and
    # was stopped on our side", 125 s, five times out of five): the same request would take as long, so the next
    # model is asked at once and the provider's ten minutes are not spent on one model
    quick = reserve.ask

    def slow(*args, **how):
        try:
            return quick(*args, **how)
        except reserve.Stop:
            late[0] += 125
            raise
    reserve.ask = slow
    slept.clear()
    out, seen = run_reserve(reserve, tmp_path / "c", [(503, {}, "too long"), p2.GOOD],
                            dict(env, AUTOFIX_ZAI_MODELS="z1,z2"), ["--quota-usage", str(usage)])
    assert out["result"] == "ok" and [b["model"] for _h, b in seen] == ["z1", "z2"] and slept == []
    assert out["stops"] == {"503": 1}
    # a stop is named from a closed list: a rare status by its hundred, anything unknown "other"
    for stop, name in ((("cutoff",), "cutoff"), (("timeout", 0, "no answer in 300 s"), "timeout"),
                       (("temporary", 0, "TimeoutError"), "timeout"), (("temporary", 0, "URLError"), "other"),
                       (("config", 418), "4xx"), (("temporary", 599), "5xx"), (("quota", "429; x"), "other")):
        assert quota.stop_name(*stop) == name and name in quota.STOPS


# =====================================================================================================
# 1. A request larger than a provider's limit per minute is fitted to it, never skipped for its size
# =====================================================================================================

BIG = {"ike/big.py": "".join("VALUE_%04d = %d  # a line of a large file\n" % (i, i) for i in range(260))}
FAILURE = ("# Failure to fix\n\n## Job `tests` (failed step: Tests)\n\n```text\n" + "noise of the log\n" * 900 +
           "FAILED tests/test_window.py::test_width - AssertionError: assert 10 == 11\n```\n"
           "\n## Why earlier fixes were refused\n\nThe static guard refused it: a removed condition in ike/window.py\n")


CONTEXT = "# Code at the failure\n\n" + "".join("%5d  # the code around the failure, line %d\n" % (i, i)
                                                for i in range(1, 260))


def run_reserve(reserve, tmp_path, answers, env, extra, failure=None, files=None, related=None, context=None):
    repo = p2.make_repo(tmp_path, dict(p2.FILES, **(files or {})))
    auto = repo / ".autofix"
    auto.mkdir()
    (auto / "failure.md").write_text(failure or p2.FAILURE)
    (auto / "context.md").write_text(context or "# Code at the failure\n\n  1  def width():\n  2      return 10\n")
    (auto / "related.txt").write_text(related or "ike/window.py\n")
    (repo / ".git/info/exclude").write_text(".autofix/\n")
    prompt = tmp_path / "prompt.md"
    prompt.write_text("RULES")
    status, seen = tmp_path / "status.json", []
    reserve.main(["--workdir", str(repo), "--prompt", str(prompt), "--status", str(status), *extra], env=env,
                 opener=p2.opener_of(list(answers), seen))
    return json.loads(status.read_text()), seen


def that_day(tmp_path):
    """tools/ai-quota.json as it was on 2026-11-25 for Groq (6,000 tokens a minute; Groq's own page gives 8,000)."""
    data = json.loads((ROOT / "tools/ai-quota.json").read_text("utf-8"))
    data["providers"]["Groq"]["tokens_per_minute"] = 6000
    path = tmp_path / "ai-quota-that-day.json"
    path.write_text(json.dumps(data))
    return path


def size_of(body):
    """The tokens a request is counted as (tools/ai-quota.py estimate_tokens)."""
    return quota.estimate_tokens(sum(len(m["content"]) for m in body["messages"]), body["max_tokens"], LIMITS)


def test_a_request_larger_than_the_minute_is_fitted_and_asked(tmp_path, capsys):
    reserve = load("autofix-reserve")
    reserve.time = p2.QuietTime()
    env = {"GROQ_API_KEY": "gsk_TESTONLY", "AUTOFIX_GROQ_MODELS": "g1",
           "AUTOFIX_REVIEWERS": "Antigravity,Groq,Z.AI,OpenRouter"}
    out, seen = run_reserve(reserve, tmp_path, [p2.GOOD], env, ["--quota-usage", str(tmp_path / "u.json"),
                                                                "--quota-limits", str(that_day(tmp_path))],
                            failure=FAILURE, files=BIG, related="ike/window.py\nike/big.py\n", context=CONTEXT)
    assert out["result"] == "ok" and [h for h, _b in seen] == ["api.groq.com"]
    body = seen[0][1]
    user = body["messages"][1]["content"]
    assert size_of(body) <= 6000                                          # within Groq's minute
    # what must stay: the end of the failure, the refusal reasons, the files to change
    for kept in ("FAILED tests/test_window.py::test_width", "The static guard refused it", "- ike/window.py",
                 "def width():"):
        assert kept in user, kept
    assert "fitted to its limit per minute" in capsys.readouterr().out
    # without the fitting, the same request would not fit (the size the reserves used to skip it for)
    full = reserve.message_for(FAILURE, CONTEXT, {"ike/window.py": p2.FILES["ike/window.py"], **BIG}, 14_000)
    assert quota.estimate_tokens(len(body["messages"][0]["content"]) + len(full), 2000, LIMITS) > 6000
    # deterministic: the same inputs give the same request
    again = reserve.compact_message(FAILURE, "ctx", {"ike/window.py": "x\n", **BIG}, 5000, "r", ["ike/window.py"])
    assert again == reserve.compact_message(FAILURE, "ctx", {"ike/window.py": "x\n", **BIG}, 5000, "r",
                                            ["ike/window.py"]) and len(again) <= 5000


def test_only_a_request_that_cannot_fit_at_all_is_skipped_with_its_reason(tmp_path):
    reserve = load("autofix-reserve")
    small = quota.load_limits()
    small["providers"]["Groq"]["tokens_per_minute"] = 1500
    spend = quota.Budget(small, None, CANDIDATE)
    user, _tokens, why = reserve.fitted(spend, "Groq", "R" * 3000, "U" * 20000, 2000, lambda room: "u" * room)
    assert user is None and "even the smallest request" in why and "1500" in why
    # the real rules of today's task (AUTOMAT's simple chain, as the reserve builds them) fit Groq's free minute
    # with room for the failure: Groq is never unusable for this task by its size
    system = (ROOT / ".github/autofix/prompt.md").read_text("utf-8") + reserve.simple_rules() + "\n" + \
        reserve.instructions()
    spend = quota.Budget(quota.load_limits(), None, CANDIDATE)
    user, tokens, why = reserve.fitted(spend, "Groq", system, "U" * 40000, 2000,
                                       lambda room: reserve.compact_message(FAILURE, "C" * 9000, BIG, room, "r",
                                                                            ["ike/big.py"]))
    assert user is not None and "fitted" in why and tokens >= reserve.MIN_ANSWER
    assert quota.estimate_tokens(len(system) + len(user), tokens, LIMITS) <= LIMITS["providers"]["Groq"][
        "tokens_per_minute"]
    assert "FAILED tests/test_window.py::test_width" in user


# =====================================================================================================
# 3. The reviews are never skipped
# =====================================================================================================

def test_a_fix_still_needs_an_independent_review_to_merge():
    # the merge requires the ai-review status of an independent provider on that very commit: nothing here
    # changes it (tools/automerge.py, tools/ai-review.py LIGHT)
    rv = load("ai-review")
    assert rv.LIGHT == 1 and rv.STATUS == "ai-review"
    text = (ROOT / "tools/automerge.py").read_text("utf-8")
    assert 'return "wait", "the status ai-review of the workflow is not on this commit yet"' in text
    assert "defer_reviews" not in text and "reviews_deferred" not in text


# =====================================================================================================
# 6. The deadlock replayed: that day's four reasons, exactly, and now someone is asked
# =====================================================================================================

def todays_state(tmp_path):
    path = tmp_path / "quota.json"
    path.write_text(json.dumps(state_of(**{"Z.AI": {"spent": "429: the quota of the day (it says so)", "requests": 3},
                                           "Antigravity": {"requests": 20}})))
    return path


ENV = dict(p2.ENV, AUTOFIX_GROQ_MODELS="qwen/qwen3.8-27b", AUTOFIX_ZAI_MODELS="glm-4.7-flash",
           AUTOFIX_OPENROUTER_MODELS="cohere/north-mini-code:free")


def test_the_deadlock_of_2026_11_25_replayed_asks_someone(tmp_path, capsys):
    reserve = load("autofix-reserve")
    reserve.time = p2.QuietTime()
    state, usage = todays_state(tmp_path), tmp_path / "usage.json"
    # one job of the simple chain: the providers of the other jobs are held back (AUTOFIX_UNAVAILABLE)
    out, seen = run_reserve(reserve, tmp_path / "w", [p2.GOOD], dict(ENV, AUTOFIX_UNAVAILABLE="Groq"), [
        "--quota-limits", str(that_day(tmp_path)), "--quota-state", str(state), "--quota-usage", str(usage),
        "--candidate", CANDIDATE],
        failure=FAILURE, files=BIG, related="ike/window.py\nike/big.py\n", context=CONTEXT)
    printed = capsys.readouterr().out
    # the first pass meets today's reasons, in today's order
    lines = printed.splitlines()
    first = lines.index("Reserve: Z.AI / glm-4.7-flash")
    assert not any(ln.startswith("Reserve: ") for ln in lines[:first])
    assert lines[first + 1].startswith("  not asked: spent today (429: the quota of the day (it says so)): asked again "
                               "after its reset (")
    assert "Reserve: OpenRouter / cohere/north-mini-code:free" in lines
    # ... and someone is asked at once (2026-12-02, the owner: ask, and believe the provider's answer): nothing
    # is kept back for the reviewers; the fix still reaches main only with its independent reviews
    assert "larger than its limit per minute" not in printed
    assert [h for h, _b in seen] == ["openrouter.ai"] and out["result"] == "ok"
    assert out["model"] == "OpenRouter / cohere/north-mini-code:free" and "reviews_deferred" not in out
    assert out["no_provider"] is False
    delta = json.loads(usage.read_text())
    assert [c["provider"] for c in delta["calls"]] == ["OpenRouter"] and delta["result"] == "answered"


# =====================================================================================================
# 5. The watchdog: work that asked nobody for days is said, plainly
# =====================================================================================================

def test_the_watchdog_names_work_that_asked_nobody_for_two_days(tmp_path):
    state = quota.empty_state()
    yesterday = (NOW - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    quota.ran(state, "no-provider", yesterday, component=CANDIDATE)
    assert quota.days_unasked(state, CANDIDATE, NOW) == 1 and quota.stuck(state, NOW) == []
    quota.ran(state, "answered", yesterday, component="automation/update/crates")         # another branch: no matter
    quota.ran(state, "no-provider", now=NOW, component=CANDIDATE)
    assert quota.days_unasked(state, CANDIDATE, NOW) == 2 and quota.stuck(state, NOW) == [(CANDIDATE, 2)]
    text = quota.stuck_text(state, NOW)
    assert "nessun assistente AI è stato interpellato" in text and CANDIDATE in text and "2 giorni" in text
    assert quota.days_unasked(state, CANDIDATE, NOW + dt.timedelta(days=1)) == 2           # nothing ran yet today
    quota.ran(state, "answered", now=NOW, component=CANDIDATE)
    assert quota.days_unasked(state, CANDIDATE, NOW) == 0 and quota.stuck_text(state, NOW) == ""
    # bounded, and only branches of the automation are recorded
    for i in range(60):
        quota.ran(state, "no-provider", now=NOW, component="automation/update/x-%02d" % i)
    quota.ran(state, "no-provider", now=NOW, component="not a branch")
    assert len(state["days"][NOW.strftime("%Y-%m-%d")]["unasked"]) <= quota.MAX_UNASKED
    assert "not a branch" not in json.dumps(state)
    # what each provider did in the round is counted on its row (the scoreboard's availability): only known
    # providers and the closed list of classes, a stop kept only after "error" and "quota" and when it is known
    asked = [("Groq", "patch"), ("Groq", "patch"), ("BeatAPI", "error:cutoff"), ("BeatAPI", "error:| @someone"),
             ("Z.AI", "quota:429"), ("Kilo", "budget:503"), ("Nobody", "patch"), ("OpenCode", "merged"), ("Kilo", "")]
    quota.ran(state, "answered", now=NOW, component=CANDIDATE, asked=asked)
    rounds = {n: p["rounds"] for n, p in state["days"][NOW.strftime("%Y-%m-%d")]["providers"].items() if "rounds" in p}
    assert rounds == {"Groq": {"patch": 2}, "BeatAPI": {"error:cutoff": 1, "error": 1}, "Z.AI": {"quota:429": 1},
                      "Kilo": {"budget": 1}}
    # the command the workflow runs records the branch, and the round's providers
    path = tmp_path / "quota.json"
    path.write_text(json.dumps(quota.empty_state()))
    assert quota.main(["ran", "--state", str(path), "--result", "no-provider", "--component", CANDIDATE,
                       "--asked", "Cloudflare=budget", "--asked", "BeatAPI=error:503", "--asked", "junk"]) == 0
    today = json.loads(path.read_text())["days"][quota.day_of()]
    assert today["unasked"] == {CANDIDATE: 1}
    assert {n: p["rounds"] for n, p in today["providers"].items()} == {"Cloudflare": {"budget": 1},
                                                                       "BeatAPI": {"error:503": 1}}


def test_the_watchdog_reaches_the_signing_notice_and_the_reserves_message(tmp_path):
    yesterday = quota.day_of(quota.now_utc() - dt.timedelta(days=1))
    state = quota.empty_state()
    quota.ran(state, "no-provider", yesterday, component=CANDIDATE)
    quota.ran(state, "no-provider", component=CANDIDATE)
    info = {"last": "v1.1.25", "unread": [], "pending": ["#111"], "quota": quota.summary(LIMITS, state),
            "changes": [], "stuck": quota.stuck_text(state)}
    text = notice.body("1.1.26", "o/r", "owner", info)
    assert "niente deve rimanere indietro" in text and CANDIDATE in text
    assert text.index("niente deve rimanere indietro") < text.index("#111")
    assert "stuck_text(state)" in (ROOT / "tools/release-notice.py").read_text("utf-8")
    # the reserves' run that asks nobody again says so in its message (it reaches the pull request's comment)
    spent = state_of(**{n: {"spent": "429: the quota of the day (it says so)"} for n in ("Groq", "Z.AI", "OpenRouter")})
    quota.ran(spent, "no-provider", yesterday, component=CANDIDATE)
    path = tmp_path / "quota.json"
    path.write_text(json.dumps(spent))
    reserve = load("autofix-reserve")
    reserve.time = p2.QuietTime()
    out, seen = run_reserve(reserve, tmp_path / "w", [], ENV, ["--quota-state", str(path), "--candidate", CANDIDATE])
    assert seen == [] and out["no_provider"] is True and "niente deve rimanere indietro" in out["watchdog"]
    assert out["watchdog"] in out["message"]


def test_the_proofs_of_the_deadlock_stay_protected_and_documented():
    # the new proofs are the AIs' to keep, never to change (tools/automat-rules.py JUDGE_TESTS)
    assert load("autofix-context").never_changed("tests/test_automat_deadlock.py")
    doc = (ROOT / "docs/MAINTENANCE.md").read_text("utf-8")
    assert "No deadlock of the free quotas" in doc and "tests/test_automat_deadlock.py" in doc


# =====================================================================================================
# The providers' own signals (their documentation and code, 2026-11-25: tools/ai-quota.json's sources)
# =====================================================================================================

def test_openrouters_privacy_setting_is_said_plainly_and_is_no_quota(tmp_path):
    reserve = load("autofix-reserve")
    reserve.time = p2.QuietTime()
    env = {"OPENROUTER_API_KEY": "sk-or-TESTONLY", "AUTOFIX_OPENROUTER_MODELS": "o1:free",
           "GROQ_API_KEY": "gsk_TESTONLY", "AUTOFIX_GROQ_MODELS": "g1"}
    policy = (404, {}, '{"error": {"message": "No endpoints found matching your data policy (Free model training)", '
                       '"code": 404}}')
    out, seen = run_reserve(reserve, tmp_path, [(429, {}, "busy"), policy], env, [])
    assert [h for h, _b in seen] == ["api.groq.com", "openrouter.ai"]       # no search for other free models
    assert "impostazioni di privacy dell'account" in out["message"] and out["result"] != "ok"
    assert out["no_provider"] is True


def test_the_data_names_its_sources_and_what_is_not_verified():
    data = json.loads((ROOT / "tools/ai-quota.json").read_text("utf-8"))["providers"]
    assert "googleQuotaErrors.ts" in data["Antigravity"]["signals_source"]
    assert data["Antigravity"]["day_wait_seconds"] == 300
    assert "console.groq.com/docs/rate-limits" in data["Groq"]["signals_source"]
    assert "docs.z.ai/api-reference/api-code" in data["Z.AI"]["words_source"]
    assert {"code:1308", "code:1309", "code:1310", "code:1313"} <= set(data["Z.AI"]["day_words"])
    assert "openrouter_free_tier_per_minute" in data["OpenRouter"]["minute_words"]
    assert data["OpenRouter"]["requests_per_minute"] == 20
    # nothing read only through a search excerpt is marked verified (a person verifies, the file says)
    assert all(p["verified"] is False for p in data.values())
    assert quota.load_limits()["providers"]["Groq"]["day_wait_seconds"] == quota.DAY_WAIT


# =====================================================================================================
# The values read on the providers' own pages on 2026-11-25, and the default models
# =====================================================================================================

@pytest.mark.parametrize("provider, body, headers, scope", [
    # Z.AI's official list: every limit is a 429, the code tells which (docs.z.ai/api-reference/api-code)
    ("Z.AI", '{"error": {"code": "1311", "message": "Your current subscription plan does not yet include access to '
             'glm-5"}}', {}, "day"),
    ("Z.AI", '{"error": {"code": "1314", "message": "Enterprise package expired"}}', {}, "day"),
    ("Z.AI", '{"error": {"code": "1321", "message": "Usage limit reached. Resets at 2026-11-26 00:00"}}', {}, "day"),
    ("Z.AI", '{"error": {"code": "1303", "message": "?"}}', {}, "minute"),          # not on the list: no day
    # the Interactions API's own codes (ai.google.dev/gemini-api/docs/api-errors)
    ("Antigravity", '{"error": {"code": "quota_exceeded", "message": "You exceeded your daily quota"}}', {}, "day"),
    ("Antigravity", '{"error": {"code": "rate_limit_exceeded", "message": "per-minute token limit"}}', {}, "minute"),
    # OpenRouter's documented 429 says the same for a minute and a day: no day without more
    ("OpenRouter", '{"error": {"code": 429, "message": "Rate limit exceeded", "metadata": {"error_type": '
                   '"rate_limit_exceeded"}}}', {}, "minute"),
    # its X-RateLimit-* come only with a 429, also inside the body: the limiter of a minute (OpenRouter's blog)
    ("OpenRouter", '{"error": {"message": "Rate limit exceeded: free-models-per-min. ", "code": 429, "metadata": '
                   '{"headers": {"X-RateLimit-Limit": "20", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": '
                   '"1792448640000"}, "limit_source": "openrouter_free_tier_per_minute"}}}', {}, "minute"),
    ("OpenRouter", "", {"X-RateLimit-Limit": "20", "X-RateLimit-Remaining": "0"}, "minute"),
])
def test_the_official_signals_of_2026_11_25(provider, body, headers, scope):
    assert quota.rate_limit_scope(LIMITS["providers"][provider], headers, body)[0] == scope, (provider, body)


def test_the_values_read_on_the_providers_pages_are_in_the_data_with_their_sources():
    data = json.loads((ROOT / "tools/ai-quota.json").read_text("utf-8"))
    groq = data["providers"]["Groq"]
    # console.groq.com/docs/rate-limits: 30 RPM and 8K TPM for the three free models (the daily values are not kept
    # since 2026-12-02: nothing is predicted, Groq's own 429 says when its day is over)
    assert (groq["requests_per_minute"], groq["tokens_per_minute"]) == (30, 8000)
    assert not any("per_day" in key for conf in data["providers"].values() for key in conf)
    assert groq["headers"]["requests"]["window"] == "day" and groq["headers"]["tokens"]["window"] == "minute"
    router = data["providers"]["OpenRouter"]
    assert router["requests_per_minute"] == 20
    assert router["headers"]["requests"]["window"] == "minute" and router["reset"]["time"] == "00:00"
    zai = data["providers"]["Z.AI"]
    assert "code:1303" not in zai["minute_words"] + zai["day_words"]
    assert {"1211", "1261", "1311", "1314-1321"} <= set(zai["error_codes"])
    assert "Midnight Pacific".lower() in data["providers"]["Antigravity"]["reset"]["source"].lower()
    # read on the provider's page that day, but not a person's check: "verified" stays the person's
    for name, conf in data["providers"].items():
        read_on = {"Kilo": "2026-12-03", "OpenCode": "2026-12-05", "Cloudflare": "2026-12-06",
                   "Routeway": "2026-12-19", "BeatAPI": "2026-12-19"}.get(name, "2026-11-25")
        assert conf["source_verified_on"] == read_on, name
        assert conf["verified"] is False, name
        assert conf["source_urls"] and all(u.startswith("https://") for u in conf["source_urls"]), name
    assert len(LIMITS["providers"]["Z.AI"]["day_words"]) == len(zai["day_words"])        # none cut off


def test_the_default_models_are_the_free_ones_of_2026_11_25():
    registry = load("ai-providers")
    rv = load("ai-review")
    # Antigravity keeps only Gemini 4 Hydrogen on its free plan after 2026-11-30; the same names serve the API
    assert registry.GEMINI_MODELS[0] == "Gemini 4 Hydrogen (High)"
    assert [rv.gemini_id(m) for m in registry.GEMINI_MODELS] == [
        "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
    models = {r[0]: r[4] for r in registry.RESERVES}
    assert models["Groq"] == ("openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b")
    assert models["Z.AI"] == ("glm-4.7-flash", "glm-4.5-flash")
    assert dict((r[0], r[1]) for r in registry.RESERVES)["Z.AI"] == "https://api.z.ai/api/paas/v4/chat/completions"
    # OpenRouter: only free models that were in its own list at zero price that day; the gone ones never
    listed = {m["id"]: m for m in OR_MODELS}
    for model in models["OpenRouter"]:
        assert model.endswith(":free") and registry.is_free_model("OpenRouter", model)
        assert model in listed and load("autofix-reserve").priced_free(listed[model]), model
    for gone in ("cohere/north-mini-code:free", "openai/gpt-oss-120b:free", "qwen/qwen3-coder:free"):
        assert gone not in models["OpenRouter"]
    # the Free Models Router is free, and only the last resort; a model without ":free" never is
    assert registry.is_free_model("OpenRouter", registry.FREE_ROUTER) and registry.FREE_ROUTER == "openrouter/free"
    assert not registry.is_free_model("OpenRouter", "openai/gpt-oss-120b")


# a few rows of GET https://openrouter.ai/api/v1/models as read on 2026-11-25 (prices are strings of dollars a token)
OR_MODELS = [
    {"id": "particle-ai/particle-1:free", "context_length": 1048576, "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "nvidia/nemotron-3-ultra-550b-a55b:free", "context_length": 1000000,
     "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "inclusionai/ling-3.2-flash:free", "context_length": 1048576, "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "google/gemma-4-31b-it:free", "context_length": 262144, "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "baidu/ernie-5.5-flash-preview:free", "context_length": 1024000,
     "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "openrouter/free", "context_length": 200000, "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "openai/gpt-oss-120b", "context_length": 131072, "pricing": {"prompt": "0.0000001", "completion": "0.0000005"}},
    {"id": "trap/model:free", "context_length": 999999, "pricing": {"prompt": "0.000001", "completion": "0"}},
]


def test_openrouters_models_are_rebuilt_from_its_own_list_each_run():
    reserve = load("autofix-reserve")
    seen = []

    def opener(req, timeout=0):
        seen.append((req.full_url, req.get_method()))
        return _Listing({"data": OR_MODELS})
    env = {"OPENROUTER_API_KEY": "sk-or-TESTONLY", "GROQ_API_KEY": "gsk_TESTONLY",
           "AUTOFIX_OPENROUTER_MODELS": "cohere/north-mini-code:free, particle-ai/particle-1:free"}
    plan = reserve.refreshed(reserve.chain(env), opener)
    assert seen == [("https://openrouter.ai/api/v1/models", "GET")]
    names = [(p[0], p[3]) for p in plan]
    assert names[:3] == [("Groq", "openai/gpt-oss-120b"), ("Groq", "qwen/qwen3.8-27b"), ("Groq", "openai/gpt-oss-20b")]
    # the gone one is left out, the listed free one first, then the largest free ones now, the router last
    assert [m for p, m in names if p == "OpenRouter"] == [
        "particle-ai/particle-1:free", "inclusionai/ling-3.2-flash:free", "baidu/ernie-5.5-flash-preview:free",
        "openrouter/free"]
    assert "trap/model:free" not in str(names) and "openai/gpt-oss-120b" not in [m for p, m in names if p != "Groq"]
    # no list: the chain as it is (never an empty OpenRouter)
    def down(req, timeout=0):
        raise OSError("down")
    assert reserve.refreshed(reserve.chain(env), down) == reserve.chain(env)
    assert reserve.refreshed([p for p in reserve.chain(env) if p[0] == "Groq"], opener)[-1][0] == "Groq"


class _Listing:
    def __init__(self, data):
        self.body = json.dumps(data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return self.body
