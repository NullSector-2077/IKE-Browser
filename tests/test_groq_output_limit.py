"""A limit of the answer's tokens is not one of the request (Groq, the drill of 2026-11-28).

One Groq model said "on output tokens per minute (OTPM): Limit 1000"; it was learned as Groq's limit of tokens a
minute, kept for the next days, and no request fitted it any more: Groq was never asked again, so nothing could
correct it. Now the output limit is not learned, and what the headers said comes before a learned value."""

import datetime as dt
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 11, 28, 12, 0, tzinfo=dt.timezone.utc)
OTPM = ('{"error": {"message": "Request too large for model `qwen/qwen3.8-27b` in organization `org_x` service '
        'tier `on_demand` on output tokens per minute (OTPM): Limit 1000, Requested 4292"}}')
TPM = '{"error": {"message": "Request too large on tokens per minute (TPM): Limit 6000, Requested 7678"}}'


def load():
    spec = importlib.util.spec_from_file_location("groq_quota", ROOT / "tools" / "ai-quota.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_output_limit_is_not_learned_and_the_headers_come_first():
    quota = load()
    assert quota.learned_minute_tokens(OTPM) is None
    assert quota.learned_minute_tokens(TPM) == 6000
    budget = quota.Budget(state=quota.empty_state(), candidate="automation/update/x", now=NOW)
    before = budget.minute_limit("Groq", "tokens")
    budget.note("Groq", 10, status=413, body=OTPM)
    assert budget.minute_limit("Groq", "tokens") == before
    # the days kept: a header reading of 8000 on one day, a learned 1000 on a later one (as stored before the fix)
    state = {"days": {
        "2026-11-27": {"providers": {"Groq": {"observed": {"tokens": {"limit": 8000, "remaining": 7000,
                                                                       "window": "minute"}}}}},
        "2026-11-28": {"providers": {"Groq": {"observed": {"tokens": {"limit": 1000, "window": "minute",
                                                                         "learned": True}}}}}}}
    later = quota.Budget(state=state, candidate="automation/update/x", now=NOW + dt.timedelta(days=1))
    assert later.last_seen("Groq", "tokens", "minute") == 8000
    only_learned = {"days": {"2026-11-28": state["days"]["2026-11-28"]}}
    assert quota.Budget(state=only_learned, candidate="automation/update/x", now=NOW + dt.timedelta(days=1)) \
        .last_seen("Groq", "tokens", "minute") == 1000


def test_a_reading_with_no_mark_of_learning_and_no_header_count_is_not_used():
    """2026-11-30: AUTOMAT's memory kept Groq's 1,000 output tokens a minute from 2026-11-28, written before the fix of
    JAMS 19 with no "learned" mark and no header's "remaining"; Groq was left unasked for two days (the smallest
    request, 4,325 tokens, was "larger than its limit"). Such a reading is not the provider's word: the data file's
    limit counts, and the log says where a limit comes from, and which model's answer said it."""
    quota = load()
    stale = {"days": {"2026-11-28": {"providers": {"Groq": {"observed": {"tokens": {
        "at": 1795839331, "limit": 1000, "mark": 41580, "window": "minute"}}}}}}}
    budget = quota.Budget(state=stale, candidate="automation/update/x", now=NOW + dt.timedelta(days=2))
    assert budget.last_seen("Groq", "tokens", "minute") is None
    assert budget.minute_limit("Groq", "tokens") == budget.conf("Groq")["tokens_per_minute"] > 4325
    assert budget.limit_source("Groq") == ", the data file's" or "model" in budget.limit_source("Groq")
    # a real header reading keeps its model
    fresh = quota.Budget(state=quota.empty_state(), candidate="automation/update/x", now=NOW)
    fresh.note("Groq", 10, headers={"x-ratelimit-limit-tokens": "8000", "x-ratelimit-remaining-tokens": "7990"},
               model="openai/gpt-oss-120b")
    assert fresh.minute_limit("Groq", "tokens") == 8000
    assert "openai/gpt-oss-120b" in fresh.limit_source("Groq")


def test_the_memory_keeps_whether_a_limit_was_learned_and_which_model_said_it():
    """The root of 2026-11-30: quota.merge() dropped "learned", so a limit read from an error's words came back the
    next day as the provider's own header reading, and passed before the data file's value."""
    import json
    quota = load()
    b = quota.Budget(state=quota.empty_state(), candidate="automation/update/x", now=NOW)
    b.note("Groq", 0, status=413, body=TPM)
    b.note("Z.AI", 10, headers={"x-ratelimit-limit-requests": "100"}, model="glm-4.7-flash")
    state = quota.merge(quota.empty_state(), json.loads(json.dumps(b.delta())), now=NOW)
    day = state["days"][sorted(state["days"])[-1]]["providers"]
    assert day["Groq"]["observed"]["tokens"].get("learned") is True
    assert all(o.get("model") in (None, "glm-4.7-flash") for o in day["Z.AI"]["observed"].values())
