#!/usr/bin/env python3
"""Throw-away probe of Cloudflare Workers AI for AUTOMAT (2026-12-06): what the service really answers.

Run once by .github/workflows/cloudflare-probe.yml on the experimental branch, then removed. It writes one JSON
report with the token and the account id redacted everywhere; it prints nothing secret. Neurons are spent only
on small requests (the day's free allocation is 10,000).
"""

import concurrent.futures
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
API = "https://api.cloudflare.com/client/v4"
CHAT = API + "/accounts/%s/ai/v1/chat/completions"
ROOT = Path(__file__).resolve().parents[2]
OUT = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
SECRETS = [s for s in (TOKEN, ACCOUNT) if s]

# coding models of the public catalogue (developers.cloudflare.com/workers-ai/models, 2026-12-06) not marked as
# requiring the Workers Paid plan
CANDIDATES = [
    "@cf/openai/gpt-oss-120b", "@cf/openai/gpt-oss-20b", "@cf/qwen/qwen3.8-27b", "@cf/nvidia/nemotron-3-120b-a12b",
    "@cf/zai-org/glm-4.7-flash", "@cf/google/gemma-4-26b-a4b-it", "@cf/qwen/qwen2.5-coder-32b-instruct",
    "@cf/qwen/qwq-32b", "@cf/qwen/qwen3-30b-a3b-fp8", "@cf/meta/llama-4-scout-17b-16e-instruct",
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/mistralai/mistral-small-3.1-24b-instruct",
    "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
]
PAID = "@cf/zai-org/glm-5.3-flash"          # "requires a paid billing method" (the pricing page)
ALIASED = "@cf/moonshotai/kimi-k2.5"        # aliased to the paid kimi-k2.6 since 2026-05-30 (the changelog)


def clean(value):
    text = json.dumps(value) if not isinstance(value, str) else value
    for s in SECRETS:
        text = text.replace(s, "***")
    return json.loads(text) if not isinstance(value, str) else text


def call(method, url, body=None, token=None, timeout=200, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + (TOKEN if token is None else token), "Content-Type": "application/json",
        "User-Agent": "IKE-autofix"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, headers, text = r.status, dict(r.headers), r.read(8_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, headers = e.code, dict(e.headers or {})
        text = e.read(200_000).decode("utf-8", "replace") if e.fp is not None else ""
    except Exception as e:                  # a timeout, a reset
        return {"status": None, "error": type(e).__name__ + ": " + str(e)[:200],
                "seconds": round(time.monotonic() - t0, 1)}
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    return {"status": status, "seconds": round(time.monotonic() - t0, 1),
            "headers": {k: v for k, v in headers.items() if k.lower() not in ("set-cookie",)},
            "json": parsed, "text": None if parsed is not None else text[:3000]}


def brief(r, keep_body=True):
    """A result for the report: no answer text beyond 4,000 characters."""
    out = {k: r.get(k) for k in ("status", "seconds", "error")}
    out["headers"] = r.get("headers")
    j = r.get("json")
    if isinstance(j, dict) and "choices" in j:
        ch = (j.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        out["finish_reason"] = ch.get("finish_reason")
        out["usage"] = j.get("usage")
        out["content"] = (msg.get("content") or "")[:4000] if isinstance(msg.get("content"), str) else msg.get("content")
        out["reasoning_len"] = len(str(msg.get("reasoning_content") or msg.get("reasoning") or ""))
        out["model"] = j.get("model")
        out["other_keys"] = sorted(set(j) - {"choices", "usage", "model"})
    elif keep_body:
        out["body"] = j if j is not None else r.get("text")
    return clean(out)


INSTRUCTIONS = ""
try:
    spec = importlib.util.spec_from_file_location("reserve", ROOT / "tools/autofix-reserve.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    INSTRUCTIONS = mod.INSTRUCTIONS
except Exception as e:                      # the probe still runs
    OUT["instructions_error"] = str(e)[:200]

TASK = """# The failure

tests/test_total.py::test_total FAILED: assert total([1, 2, 3]) == 6, got 7

# The code

### `ike/total.py` (whole file)

```python
def total(values):
    \"\"\"The sum of the values.\"\"\"
    result = 0
    for v in values:
        result += v
    return result + 1
```

# The rules

Only ike/total.py may change.
"""


def tiny(model, json_mode=True, extra=None, max_tokens=1500):
    body = {"model": model, "temperature": 0.1, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": INSTRUCTIONS or "Answer with one JSON object."},
                         {"role": "user", "content": TASK}]}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    body.update(extra or {})
    r = call("POST", CHAT % ACCOUNT, body)
    b = brief(r)
    b["sent"] = {k: v for k, v in body.items() if k != "messages"}
    content = b.get("content") or ""
    right = False
    if isinstance(content, str) and "{" in content:
        try:
            import re
            text = re.sub(r"<think>.*?</think>", "", content, flags=re.S)
            obj = json.loads(text[text.find("{"):text.rfind("}") + 1], strict=False)
            edits = obj.get("edits") or []
            b["json_ok"] = True
            src = "    return result + 1"
            right = any(e.get("file") == "ike/total.py" and src.strip() in str(e.get("find")) and
                        "+ 1" not in str(e.get("replace")) and "return result" in str(e.get("replace"))
                        for e in edits if isinstance(e, dict))
        except Exception as e:
            b["json_ok"] = False
            b["json_error"] = str(e)[:200]
    b["right_fix"] = right
    return b


def main():
    if not TOKEN or not ACCOUNT:
        print("no token or no account id")
        return 1
    rep = OUT
    # 1. the token
    rep["verify_user"] = brief(call("GET", API + "/user/tokens/verify"))
    rep["verify_account"] = brief(call("GET", API + "/accounts/%s/tokens/verify" % ACCOUNT))
    # 2. the catalogue (text generation), every page
    models, page = [], 1
    while page < 10:
        r = call("GET", API + "/accounts/%s/ai/models/search?per_page=100&page=%d" % (ACCOUNT, page))
        if r.get("status") != 200 or not isinstance(r.get("json"), dict):
            rep["catalog_error"] = brief(r)
            break
        got = r["json"].get("result") or []
        models += got
        info = r["json"].get("result_info") or {}
        rep.setdefault("catalog_info", []).append(clean(info))
        if len(got) < 100:
            break
        page += 1
    rep["catalog_headers"] = clean(r.get("headers"))
    rep["catalog"] = clean([m for m in models if "Text Generation" in json.dumps(m.get("task") or {})])
    rep["catalog_count"] = len(models)
    # 2b. one model's own schema (the input it accepts)
    rep["schema_gpt_oss"] = brief(call("GET", API + "/accounts/%s/ai/models/schema?model=%s" % (
        ACCOUNT, "@cf/openai/gpt-oss-120b")))
    # 3. the account's plan: what the token may read of it
    rep["subscriptions"] = brief(call("GET", API + "/accounts/%s/subscriptions" % ACCOUNT), keep_body=True)
    rep["graphql_neurons"] = brief(call("POST", API + "/graphql", {"query": (
        'query { viewer { accounts(filter: {accountTag: "%s"}) { aiInferenceAdaptiveGroups(limit: 50, '
        'filter: {date_geq: "%s"}) { sum { totalNeurons } dimensions { modelId } } } } }' % (
            ACCOUNT, time.strftime("%Y-%m-%d", time.gmtime())))}))
    # 4. a paid model: an empty request first (no inference), then a one-token question
    rep["paid_empty"] = brief(call("POST", CHAT % ACCOUNT, {"model": PAID, "messages": []}))
    rep["paid_invalid"] = brief(call("POST", CHAT % ACCOUNT, {"model": PAID}))
    rep["paid_tiny"] = brief(call("POST", CHAT % ACCOUNT, {"model": PAID, "max_tokens": 1,
                                                           "messages": [{"role": "user", "content": "Hi"}]}))
    rep["paid_run_empty"] = brief(call("POST", API + "/accounts/%s/ai/run/%s" % (ACCOUNT, PAID), {}))
    rep["aliased_tiny"] = brief(call("POST", CHAT % ACCOUNT, {"model": ALIASED, "max_tokens": 1,
                                                              "messages": [{"role": "user", "content": "Hi"}]}))
    # 5. errors that cost nothing
    rep["err_unknown_model"] = brief(call("POST", CHAT % ACCOUNT, {"model": "@cf/nobody/no-such-model",
                                                                   "messages": [{"role": "user", "content": "x"}]}))
    rep["err_bad_token"] = brief(call("POST", CHAT % ACCOUNT, {"model": CANDIDATES[0], "messages": [
        {"role": "user", "content": "x"}]}, token="x" * 40))
    rep["err_malformed"] = brief(call("POST", CHAT % ACCOUNT, raw=b"{not json"))
    rep["err_bad_account"] = brief(call("POST", CHAT % ("0" * 32), {"model": CANDIDATES[0], "messages": [
        {"role": "user", "content": "x"}]}))
    # 6. the small task on every candidate, in AUTOMAT's own answer format
    rep["tiny"] = {}
    for m in CANDIDATES:
        b = tiny(m)
        if b.get("status") == 400:
            b["retry_without_json_mode"] = tiny(m, json_mode=False)
        rep["tiny"][m] = b
        print(m, b.get("status"), b.get("seconds"), b.get("finish_reason"), b.get("json_ok"), b.get("right_fix"),
              json.dumps(b.get("usage")), flush=True)
    # 7. the switches of reasoning
    rep["reasoning"] = {
        "gpt-oss-120b low": tiny("@cf/openai/gpt-oss-120b", extra={"reasoning_effort": "low"}),
        "qwen3.8 low": tiny("@cf/qwen/qwen3.8-27b", extra={"reasoning_effort": "low"}),
        "qwen3.8 no thinking": tiny("@cf/qwen/qwen3.8-27b", extra={"chat_template_kwargs": {"enable_thinking": False}}),
        "glm no thinking": tiny("@cf/zai-org/glm-4.7-flash", extra={"chat_template_kwargs": {"enable_thinking": False}}),
        "glm reasoning_effort low": tiny("@cf/zai-org/glm-4.7-flash", extra={"reasoning_effort": "low"}),
        "nemotron no thinking": tiny("@cf/nvidia/nemotron-3-120b-a12b",
                                     extra={"chat_template_kwargs": {"enable_thinking": False}}),
        "gemma rejectIfBusy": tiny("@cf/google/gemma-4-26b-a4b-it", extra={"options": {"rejectIfBusy": True}}),
    }
    # 8. eight requests at once (a cheap model): what concurrency gives
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        futs = [pool.submit(call, "POST", CHAT % ACCOUNT, {
            "model": "@cf/qwen/qwen3-30b-a3b-fp8", "max_tokens": 8,
            "messages": [{"role": "user", "content": "Answer with the word OK."}]}) for _ in range(8)]
        rep["concurrent"] = [brief(f.result(), keep_body=True) for f in futs]
    # 9. a large request (about 100,000 characters of this repository's code) and a long answer
    code = (ROOT / "tools/autofix-reserve.py").read_text("utf-8")[:100_000]
    rep["large_input"] = brief(call("POST", CHAT % ACCOUNT, {
        "model": "@cf/zai-org/glm-4.7-flash", "max_tokens": 300, "temperature": 0.1,
        "chat_template_kwargs": {"enable_thinking": False},
        "messages": [{"role": "user", "content": "Name the three longest functions of this file, one per line.\n\n"
                      + code}]}))
    rep["large_input"]["chars_sent"] = len(code)
    rep["long_output"] = brief(call("POST", CHAT % ACCOUNT, {
        "model": "@cf/openai/gpt-oss-20b", "max_tokens": 6000, "reasoning_effort": "low",
        "messages": [{"role": "user", "content": "Write a long Python module (about 400 lines) of small string "
                      "helpers with docstrings. Code only."}]}, timeout=600))
    if isinstance(rep["long_output"].get("content"), str):
        rep["long_output"]["content"] = rep["long_output"]["content"][:300]
    # 10. beyond the context window (131,072 tokens): refused before any inference?
    rep["too_large"] = brief(call("POST", CHAT % ACCOUNT, {
        "model": "@cf/zai-org/glm-4.7-flash", "max_tokens": 10,
        "messages": [{"role": "user", "content": "word " * 200_000}]}))
    rep["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    text = clean(json.dumps(rep, indent=1, ensure_ascii=False))
    assert not any(s in text for s in SECRETS)
    Path(sys.argv[1]).write_text(text, "utf-8")
    print("written", len(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
