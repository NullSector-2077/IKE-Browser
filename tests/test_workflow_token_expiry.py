"""AUTOMAT block 2: the weekly check says when the owner's IKE_WORKFLOW_TOKEN is about to expire, or is refused.

The workflow's step reads only GitHub's answer to the token (its HTTP code and the header
GitHub-Authentication-Token-Expiration) and writes those two, never the token (.github/workflows/health.yml).
Since 2026-12-07 every refused key is said plainly as what stops AUTOMAT, by the name of its secret, and so are
too few free providers (tools/automation-health.py key_problems; every day in the maintenance ledger too).
"""

import datetime as dt
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 11, 25, 7, 41, tzinfo=dt.timezone.utc)


def health():
    spec = importlib.util.spec_from_file_location("health_token", ROOT / "tools" / "automation-health.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_header_is_read_in_both_forms():
    h = health()
    want = dt.datetime(2026, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc)
    assert h.token_expiry("2026-12-31 23:59:59 UTC") == want
    assert h.token_expiry("2026-12-31 23:59:59 +0000") == want
    assert h.token_expiry("") is None and h.token_expiry("never") is None


def test_a_token_that_expires_soon_is_said_and_a_far_one_is_not():
    h = health()
    soon = h.token_problem({"status": "200", "expires": "2026-12-05 10:00:00 UTC"}, NOW)
    assert "IKE_WORKFLOW_TOKEN" in soon and "2026-12-05" in soon
    assert h.token_problem({"status": "200", "expires": "2027-03-01 10:00:00 UTC"}, NOW) == ""
    assert h.token_problem({"status": "200", "expires": ""}, NOW) == ""       # a token with no expiry


def test_a_refused_token_is_said_and_an_unset_one_is_not():
    h = health()
    assert "refuses" in h.token_problem({"status": "401", "expires": ""}, NOW)
    assert h.token_problem({"unset": True}, NOW) == "" and h.token_problem(None, NOW) == ""


def row(provider, state="available", reason="answered", secret=""):
    return {"provider": provider, "model": "m", "state": state, "reason": reason, "secret": secret}


REFUSED = "the key was refused (HTTP 401): make a new one and put it in the secret"
THREE = [row("Groq"), row("Z.AI", "busy"), row("Kilo")]


@pytest.mark.parametrize("providers, token, said, unsaid", [
    ([], {"status": "200", "expires": "2026-11-30 00:00:00 UTC"}, ["IKE_WORKFLOW_TOKEN", "expires"], ["provider"]),
    ([], {"status": "401", "expires": ""}, ["AUTOMAT is stopped", "IKE_WORKFLOW_TOKEN"], ["provider"]),
    (THREE, None, [], ["AUTOMAT", "Only"]),                     # a busy provider still works: its key is good
    (THREE + [row("OpenRouter", "failing", REFUSED, "OPENROUTER_API_KEY")], None,
     ["AUTOMAT does not ask OpenRouter", "the repository secret `OPENROUTER_API_KEY`"], ["Only"]),
    ([row("Groq"), row("Z.AI", "unavailable", "a cost"), row("Antigravity", "failing", REFUSED, "GEMINI_API_KEY")],
     None, ["Only 1 free AI provider(s) work now (Groq), fewer than 3", "The minimum is 2", "fixes stop",
            "`GEMINI_API_KEY`"], []),
    ([row("Groq"), row("Kilo")], None, ["Only 2 free AI provider(s)"], ["fixes stop"]),
])
def test_what_stops_automat_is_said_by_the_name_of_its_key(providers, token, said, unsaid):
    h = health()
    lines = h.key_problems(providers, token, NOW)
    found = "\n".join(h.problems(NOW, {}, [], True, providers=providers, token=token))
    assert all(line in found for line in lines) and h.FEW_PROVIDERS == 3
    assert all(x in "\n".join(lines) for x in said) and not any(x in "\n".join(lines) for x in unsaid)
    assert "does not answer" not in found                      # a refused key is said once, by key_problems


def test_the_workflow_never_writes_the_token():
    text = (ROOT / ".github" / "workflows" / "health.yml").read_text("utf-8")
    step = text.split("- name: When the owner's workflow token expires", 1)[1].split("- name:", 1)[0]
    step, upload = step.split("- uses: actions/upload-artifact", 1)
    assert "secrets.IKE_WORKFLOW_TOKEN" in step
    assert "echo \"$WORKFLOW_TOKEN" not in step and "WORKFLOW_TOKEN\" >" not in step
    assert 'rm -f "$headers"' in step and "TOKEN_CHECK" in text
    # every day, and the artifact of the daily check keeps its HTTP code alone (the maintenance ledger reads it)
    assert "if:" not in step and '{"status": json.load(open(sys.argv[1]))["status"]}' in step
    assert "name: ai-providers" in upload and "providers/workflow-token.json" in upload
