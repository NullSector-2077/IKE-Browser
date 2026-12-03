#!/usr/bin/env python3
"""A one-off probe of Kilo Gateway's free models (2026-12-03). Never merged. Prints statuses, timings, token
counts and short error words; never a key, never an answer's text beyond 160 characters."""
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


REG = tool("ai-providers")
RES = tool("autofix-reserve")
KEY = (os.environ.get("KILO_API_KEY") or "").strip()
CHAT = [r for r in REG.RESERVES if r[0] == "Kilo"][0][1]
TASK = ('Fix the bug. Answer with one JSON object {"file": "a.py", "find": "...", "replace": "..."} only.\n\n'
        '### a.py\n```python\ndef mean(xs):\n    return sum(xs) / len(xs) + 1\n```\n'
        'The test: assert mean([2, 4]) == 3')


def clean(text, n=160):
    text = str(text or "")
    if KEY:
        text = text.replace(KEY, "***")
    return " ".join(text.split())[:n]


def call(url, body=None, key=True):
    headers = {"Content-Type": "application/json", "User-Agent": "IKE-probe"}
    if key and KEY:
        headers["Authorization"] = "Bearer " + KEY
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET", headers=headers)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            raw = r.read(8_000_000).decode("utf-8", "replace")
            st, hd = r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read(20_000).decode("utf-8", "replace") if e.fp else ""
        st, hd = e.code, dict(e.headers or {})
    except Exception as e:
        return {"status": 0, "error": type(e).__name__, "seconds": round(time.time() - t, 1)}
    out = {"status": st, "seconds": round(time.time() - t, 1),
           "limit_headers": {k: clean(v, 40) for k, v in hd.items() if "limit" in k.lower() or "retry" in k.lower()}}
    try:
        data = json.loads(raw)
    except ValueError:
        out["body"] = clean(raw)
        return out
    if st != 200:
        out["error"] = clean(json.dumps(data.get("error") if isinstance(data, dict) else data), 300)
        return out
    if "choices" in (data or {}):
        ch = (data["choices"] or [{}])[0]
        msg = ch.get("message") or {}
        content = msg.get("content") or ""
        out.update(finish=ch.get("finish_reason"), usage=data.get("usage"), model=data.get("model"),
                   reasoning_chars=len(str(msg.get("reasoning") or msg.get("reasoning_content") or "")),
                   content_chars=len(content), content=clean(content, 300),
                   cost=RES.cost_of(data), provider=clean(data.get("provider"), 60))
        try:
            obj = json.loads(content.strip().strip("`").removeprefix("json").strip())
            out["json_ok"] = isinstance(obj, dict) and "replace" in obj
            out["fix_ok"] = out["json_ok"] and "+ 1" not in obj.get("replace", "") and "/ len(xs)" in obj.get(
                "replace", "")
        except Exception:
            out["json_ok"] = False
    return out


def main():
    report = {"key_present": bool(KEY)}
    anon = call(REG.KILO_MODELS, key=False)
    report["catalog_anonymous"] = {"status": anon["status"]}
    found = RES.free_catalog(KEY, provider="Kilo") if KEY else None
    report["free_by_rule"] = found
    free = {m for m, _c in (found or [])}
    report["candidates_free"] = {m: (m in free) for m in REG.KILO_CANDIDATES}
    runs = {}
    for m in REG.KILO_CANDIDATES:
        if m not in free:
            runs[m] = "not free by the list: not asked"
            continue
        runs[m] = call(CHAT, {"model": m, "messages": [{"role": "user", "content": TASK}], "temperature": 0.1,
                              "max_tokens": 12000})
    report["keyed_task"] = runs
    first = next((m for m in REG.KILO_CANDIDATES if m in free), None)
    if first:
        report["reasoning_off"] = {m: call(CHAT, {"model": m, "messages": [{"role": "user", "content": TASK}],
                                                  "max_tokens": 4000, "reasoning": {"enabled": False}})
                                   for m in REG.KILO_CANDIDATES[:3] if m in free}
        report["anonymous_task"] = call(CHAT, {"model": first, "messages": [{"role": "user", "content": TASK}],
                                               "max_tokens": 4000}, key=False)
        report["json_mode"] = call(CHAT, {"model": first, "messages": [{"role": "user", "content": TASK}],
                                          "max_tokens": 4000, "response_format": {"type": "json_object"}})
    report["unknown_model"] = call(CHAT, {"model": "nobody/no-such-model:free",
                                          "messages": [{"role": "user", "content": "OK"}], "max_tokens": 8})
    report["malformed"] = call(CHAT, {"model": first or "x", "messages": "not a list"})
    report["bad_key"] = {"status": None}
    saved = globals()["KEY"]
    globals()["KEY"] = "kilo-invalid-probe-key"
    report["bad_key"] = call(CHAT, {"model": first or "x", "messages": [{"role": "user", "content": "OK"}],
                                    "max_tokens": 8})
    globals()["KEY"] = saved
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if KEY and KEY in text:
        print("a key in the report: not printed")
        return 1
    print(text)
    Path(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null")).write_text("```json\n" + text + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
