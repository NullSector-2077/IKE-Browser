#!/usr/bin/env python3
"""OpenCode's free models, asked through OpenCode's own program (the owner's order of 2026-12-05).

OpenCode gives its free models to its own client only (opencode.ai/docs: "Free-tier chat models require
OpenCode"), so the reserves send it no HTTP request of their own: tools/autofix-reserve.py hands over to this
file, which reads OpenCode's public list of models (which ones are free today) and runs `opencode run` once for
each question. Read, never run.

The program is an agent that can run commands and change files; here it only answers:

- every action is set to "ask" (PERMISSIONS), and a run that is not interactive refuses each one by itself ("This
  non-interactive run cannot ask the user for permission"); never --auto. Refusing them in the configuration
  ("deny") is not the same thing: the program then sends a request that declares no tools, and OpenCode answers
  such a request "Free usage limit reached" (HTTP 429) whatever was used (anomalyco/opencode issue 59387, seen
  again on 2026-12-05). With no configuration at all the actions are run: never that either;
- it starts in an empty directory with a home of its own, both thrown away, and its environment holds PATH and
  its own key only: no other provider's key, which the program would take as one more provider of its own;
- --title: without it the program asks for the conversation's title too, with credit on the account from a paid
  model; with it one request leaves, to the chosen model only (seen on 2026-12-05);
- the reserves' system message takes the place of the program's own ("You are an AI agent... using the tools you
  have available"), with one true line added: no action can be run here (NO_ACTIONS). On the bench of 2026-12-05
  two models of three gave no answer in 150 s under the program's own words; with whole files an answer takes
  two to three minutes (the reserves give one request to OpenCode their longer time);
- an answer that reports a cost is refused, like every other provider's (the account holds no credit).

docs/automat/OPENCODE.md tells how each of these was verified.
"""

import collections
import json
import os
import re
import signal
import subprocess
import tempfile
import urllib.request
from pathlib import Path

PROGRAM = "opencode"
MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,100}$")
PERMISSIONS = {"permissions": [{"action": "*", "resource": "*", "effect": "ask"}], "compaction": {"auto": False}}
NO_UPDATE = {"update": "disable"}
# said to the model after the reserves' own system message: the truth about this run, nothing about the task
NO_ACTIONS = ("This run can run no action and read no file: every tool call is refused. Everything there is to "
              "read is in the message. Answer directly with the text asked for.")
# what a price list holds besides prices: when a price applies, its unit, and discounts of a price (zero stays zero)
NOT_PRICES = ("when", "unit", "multipliers")
# OpenCode's own names of its errors (the program's --format json), as the reserves' kinds of a stop
KINDS = {"provider.free-limit": "quota", "provider.auth": "auth"}


def _at(node, *keys):
    """node[k1][k2]..., or None when a step is not there."""
    for key in keys:
        node = node.get(key) if isinstance(node, dict) else None
    return node


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _prices(node):
    """Every price of a price list: its numbers, without what NOT_PRICES names."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key not in NOT_PRICES:
                yield from _prices(value)
    elif isinstance(node, list):
        for value in node:
            yield from _prices(value)
    elif _is_number(node):
        yield node


def is_free(model, min_out):
    """A chat model of OpenCode's list that costs nothing and can write a fix: a price of zero for what goes in and
    for what comes out (both there: a model without them is not proven free), no other price above zero, tools
    taken (the program always declares them) and an answer of min_out tokens at least."""
    cost = model.get("cost")
    return (model.get("type") == "chat" and isinstance(model.get("id"), str) and bool(MODEL_ID.match(model["id"]))
            and _is_number(_at(cost, "text", "input", "price")) and _is_number(_at(cost, "text", "output", "price"))
            and not any(_prices(cost))
            and _at(model, "capabilities", "tools", "supported") is True
            and int(_at(model, "limit", "output") or 0) >= min_out)


def free_models(url, opener=urllib.request.urlopen, min_out=0):
    """OpenCode's free models at this moment, from its public list: [(id, context)], the largest context first.
    None when the list cannot be read. No key is sent: the list is public."""
    try:
        with opener(urllib.request.Request(url, headers={"User-Agent": "IKE-autofix"}), timeout=30) as r:
            models = _at(json.loads(r.read(8_000_000).decode("utf-8", "replace")), "data")
        if not isinstance(models, list):
            return None
        found = [(int(_at(m, "limit", "context") or 0), m["id"]) for m in models
                 if isinstance(m, dict) and is_free(m, min_out)]
    except Exception:                       # no list: free unproven, and the caller asks no model of it
        return None
    return [(mid, ctx) for ctx, mid in sorted(found, key=lambda t: (-t[0], t[1]))]


def as_parts(messages):
    """The conversation as the program takes it: (the system text, for the agent's own; the one text of the rest:
    the question and, after a refused answer, that answer, marked as the model's own, and what was said of it)."""
    system = "\n\n".join(m.get("content") or "" for m in messages if m.get("role") == "system")
    rest = "\n\n".join(("Your earlier answer:\n" if m.get("role") == "assistant" else "") + (m.get("content") or "")
                       for m in messages if m.get("role") != "system")
    return system, rest


def _run(command, system, prompt, key, timeout):
    """(the program's output for one question, whether it ended in time); what it started is stopped either way.
    An empty directory, a home of its own and its own key only: see the top of this file."""
    with tempfile.TemporaryDirectory(prefix="ike-opencode-") as room:
        work, home = Path(room, "work"), Path(room, "home")
        Path(home, ".config", "opencode").mkdir(parents=True)
        work.mkdir()
        config = dict(PERMISSIONS, agents={"build": {"system": (system + "\n\n" + NO_ACTIONS).strip()}})
        Path(work, "opencode.json").write_text(json.dumps(config), "utf-8")
        Path(home, ".config", "opencode", "opencode.json").write_text(json.dumps(NO_UPDATE), "utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home), "OPENCODE_API_KEY": key}
        with subprocess.Popen(command, cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, start_new_session=True) as process:
            ended = True
            try:
                output = process.communicate(prompt.encode("utf-8"), timeout=timeout)[0]
            except subprocess.TimeoutExpired:
                ended = False
                os.killpg(process.pid, signal.SIGKILL)
                output = process.communicate()[0]         # what it wrote before it was stopped
            return output.decode("utf-8", "replace"), ended


# what one run of the program said: the text of the last step that wrote any, the first error (None: none), the
# highest cost a step reports, the tokens used, the steps ended (one request each) and the actions asked for
Seen = collections.namedtuple("Seen", "text error cost tokens steps actions")


def read_events(output):
    """What the program's --format json says, line by line (Seen)."""
    text, step, error, cost, tokens, steps, actions = "", [], None, 0.0, 0, 0, 0
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind, part = _at(event, "type"), _at(event, "part") or {}
        if kind == "step_start":
            step = []
        elif kind == "text" and isinstance(part.get("text"), str):
            step.append(part["text"])
            text = "".join(step)
        elif kind == "tool_use":
            actions += 1
        elif kind == "step_finish":
            steps += 1
            used = part.get("tokens") if isinstance(part.get("tokens"), dict) else {}
            tokens += sum(int(used.get(k) or 0) for k in ("input", "output", "reasoning") if _is_number(used.get(k)))
            cost = max(cost, float(part["cost"]) if _is_number(part.get("cost")) else 0.0)
        elif kind == "error" and error is None:
            error = _at(event, "error") or {}
    return Seen(text, error, cost, tokens, steps, actions)


def _stopped(error, key):
    """The reserves' stop for one error of the program: (kind, detail, seconds to wait, HTTP status)."""
    status = error.get("status") if _is_number(error.get("status")) else 0
    wait = int(error["retryAfterMs"] / 1000) if _is_number(error.get("retryAfterMs")) else 0
    name = str(error.get("type") or "")[:60]
    kind = KINDS.get(name) or {429: "quota", 401: "auth", 403: "auth", 402: "unavailable"}.get(status, "temporary")
    words = " ".join(str(error.get("message") or "").split())[:200].replace(key, "***")
    return kind, "%s (HTTP %d)%s" % (name or "error", status, ": " + words if words else ""), wait, status


def ask(key, model, messages, timeout, meter=None):
    """(the model's answer text, None), or ("", the reserves' stop: kind, detail, wait, status). meter(status,
    headers, usage, body): what the answer says about the quota (tools/ai-quota.py), also for an error."""
    if not MODEL_ID.match(str(model)):
        return "", ("config", "not a model id of OpenCode", 0, 0)
    command = [PROGRAM, "run", "--standalone", "--archived", "--title", "automat", "-m", "opencode/" + model,
               "--format", "json"]
    try:
        output, ended = _run(command, *as_parts(messages), key, timeout)
    except OSError as e:                     # the program is not installed in this job
        return "", ("config", "OpenCode's program did not start (%s)" % type(e).__name__, 0, 0)
    seen = read_events(output)
    if seen.error is not None:
        stop = _stopped(seen.error, key)
        if meter:
            meter(stop[3] or 500, {"Retry-After": str(stop[2])} if stop[2] else None, None, stop[1])
        return "", stop
    if meter and seen.steps:
        meter(402 if seen.cost > 0 else 200, None, {"total_tokens": seen.tokens}, "")
    if seen.cost > 0:
        return "", ("unavailable", "the answer reports a cost", 0, 0)
    if not ended:
        # not "temporary": the same model is not asked again at once, the next one is (2026-12-05: two models
        # that gave no answer in time, each asked twice, took the whole time of the round)
        return "", ("timeout", "no answer in %d s (%d steps ended, %d actions asked for and refused)" % (
            timeout, seen.steps, seen.actions), 0, 0)
    if not seen.text:
        return "", ("temporary", "no answer", 0, 0)
    return seen.text, None
