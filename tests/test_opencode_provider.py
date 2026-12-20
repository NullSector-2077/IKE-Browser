"""OpenCode, AUTOMAT's sixth free provider (the owner, 2026-12-05).

Its free models answer OpenCode's own program only, so the reserves run that program instead of sending a request
(tools/opencode-cli.py). Free only, and proven at each run: a model is asked only while OpenCode's public list of
that moment shows it at price zero (no list, no OpenCode), and every free chat model the list gains is asked too.
The program is an agent: here every action is asked for and so refused, it sees an empty directory and its own key
only, one request leaves for each question, and an answer with a cost is refused. Offline: a fake list and a fake
program, no key, no network.
"""

import importlib.util
import json
import re
import stat
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KEY = "opencode-test-key-0123456789"
LIST = "https://opencode.ai/zen/v1/models"


def load(name):
    spec = importlib.util.spec_from_file_location("oc_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg():
    return load("ai-providers")


@pytest.fixture()
def reserve():
    return load("autofix-reserve")


@pytest.fixture()
def cli(reserve):
    return reserve._tool("opencode-cli")


def model(mid, price_in=0, price_out=0, kind="chat", ctx=200_000, out=32_000, tools=True, extra=None):
    cost = {"text": {"input": {"price": price_in, "cache": {"read": 0, "write": 0}}, "output": {"price": price_out}}}
    cost["text"].update(extra or {})
    return {"id": mid, "type": kind, "limit": {"context": ctx, "output": out}, "cost": cost,
            "capabilities": {"tools": {"supported": tools}}}


# a slice of OpenCode's public list of 2026-12-05, and the traps around it
CATALOG = {"object": "list", "data": [
    model("big-pickle"),                                                    # free by its list, no "-free"
    model("nemotron-3.5-super-vl-free", ctx=1_048_576, out=131_072),
    model("flint-40b-free", ctx=262_144, out=65_536),
    model("new-arrival-free", ctx=500_000),                                 # a free model the list gained
    model("gpt-6-luna", price_in=0.25, price_out=2),                        # sold
    model("half-free", price_out=0.4),                                      # only what goes in is free
    model("cached-price-free", extra={"input": {"price": 0, "cache": {"read": 0, "write": 0.1}}}),
    model("large-context-price-free", extra={"output": {"price": 0, "overrides": [{"price": 3, "when": {
        "context": {"gt": 200_000}}}]}}),
    {"id": "no-prices-free", "type": "chat", "limit": {"context": 200_000, "output": 32_000},
     "capabilities": {"tools": {"supported": True}}},                       # no price list: not proven
    model("jev-1.13-free", kind="decision"),                                # no chat model
    model("no-tools-free", tools=False),                                    # the program always declares tools
    model("tiny-answer-free", out=8_192),                                   # too small an answer for a fix
    model("bad id; rm -rf"),                                                # never a command line's word
]}
FREE = ["nemotron-3.5-super-vl-free", "new-arrival-free", "flint-40b-free", "big-pickle"]       # largest context first


class Answer:
    def __init__(self, data):
        self.data = data

    def read(self, _limit=None):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def opencode(seen, catalog=CATALOG):
    """A fake opener: OpenCode's public list and nothing else (no request ever carries the question or the key)."""
    def opener(req, timeout=None):
        seen.append((req.full_url, dict(req.header_items())))
        assert req.full_url == LIST, "an unexpected request: " + req.full_url
        if catalog is None:
            raise OSError("no list")
        return Answer(catalog)
    return opener


def events(*rows):
    return "\n".join(json.dumps(r) for r in rows) + "\n"


def step(text="", reason="stop", cost=0, tool=""):
    rows = [{"type": "step_start", "part": {"type": "step-start"}}]
    if tool:
        rows.append({"type": "tool_use", "part": {"type": "tool", "tool": tool, "state": {
            "status": "error", "error": "This non-interactive run cannot ask the user for permission, so the "
                                        "request was rejected. Continue without this action."}}})
    if text:
        rows.append({"type": "text", "part": {"type": "text", "text": text}})
    rows.append({"type": "step_finish", "part": {"type": "step-finish", "reason": reason, "cost": cost, "tokens": {
        "input": 100, "output": 20, "reasoning": 5, "cache": {"read": 0, "write": 0}}}})
    return rows


LIMIT = {"type": "error", "error": {
    "type": "provider.free-limit", "status": 429, "retryAfterMs": 17_633_000,
    "message": "Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch "
               "models."}}


def program(cli, monkeypatch, output, seen=None, ended=True):
    """The program replaced by its output (ended False: stopped at its time; an exception: it did not start)."""
    def run(command, system, prompt, key, timeout):
        if seen is not None:
            seen.append((command, system, prompt, key, timeout))
        if isinstance(output, Exception):
            raise output
        return output, ended
    monkeypatch.setattr(cli, "_run", run)


def test_opencode_is_the_sixth_provider_and_reuses_the_common_registry(reg):
    assert reg.all_names()[:6] == ("Antigravity", "Groq", "Z.AI", "OpenRouter", "Kilo", "OpenCode")
    name, url, key_var, models_var, default, budget, tokens = [r for r in reg.RESERVES if r[0] == "OpenCode"][0]
    assert (url, key_var, models_var) == (reg.OPENCODE_CLI, "OPENCODE_API_KEY", "AUTOFIX_OPENCODE_MODELS")
    assert not url.startswith("http")                                       # its own program, never a request
    assert reg.CATALOGS["OpenCode"] == LIST and "OpenCode" in reg.CLOSED and "OpenCode" in reg.ALL_FREE
    assert default[0] == "big-pickle" and len(default) == len(set(default)) == 11
    quota = load("ai-quota")
    assert tuple(quota.NAMES) == reg.all_names()
    assert quota.load_limits()["providers"]["OpenCode"]["shared_free_models"] is True


def test_only_what_opencodes_public_list_shows_at_price_zero_is_free(reserve):
    seen = []
    assert [mid for mid, _ctx in reserve.free_catalog(KEY, opencode(seen), "OpenCode")] == FREE
    # the list is public: the key is not sent to read it
    assert seen and all(KEY not in json.dumps(h) and "Authorization" not in h for _url, h in seen)
    assert reserve.free_catalog(KEY, opencode([], catalog=None), "OpenCode") is None
    assert reserve.free_catalog(KEY, opencode([], catalog={"data": "none"}), "OpenCode") is None


def test_the_list_of_the_run_decides_new_free_models_join_and_no_list_means_no_opencode(reserve):
    env = {"OPENCODE_API_KEY": KEY, "AUTOFIX_OPENCODE_MODELS": "gpt-6-luna,big-pickle,half-free"}
    plan = reserve.chain(env)
    got = [p[3] for p in reserve.refreshed(plan, opencode([])) if p[0] == "OpenCode"]
    # the sold ones are gone, and every other free model of the list is asked after the listed one
    assert got == ["big-pickle", "nemotron-3.5-super-vl-free", "new-arrival-free", "flint-40b-free"]
    other = ("Groq", "https://api.groq.com/openai/v1/chat/completions", "g", "openai/gpt-oss-120b", 1, 1)
    assert reserve.refreshed([other] + plan, opencode([], catalog=None)) == [other]          # fail closed
    seen = []
    assert reserve.refreshed(plan, opencode(seen), skip={"OpenCode"}) == [] and seen == []


def test_opencodes_models_take_turns_as_the_first_asked(reg, reserve):
    default = list([r for r in reg.RESERVES if r[0] == "OpenCode"][0][4])
    first = [reserve.chain({"OPENCODE_API_KEY": KEY, "GITHUB_RUN_NUMBER": str(n)})[0][3] for n in range(len(default))]
    assert first == default
    assert reserve.chain({}) == []                                          # no key, no OpenCode


def test_one_question_is_one_run_of_the_program_that_may_do_nothing(reserve, cli, monkeypatch):
    seen = []
    program(cli, monkeypatch, events(*step(text="I will look at the file.", reason="tool-calls", tool="read"),
                                     *step(text='{"fixable": true}')), seen)
    metered = []
    answer = reserve.ask(reserve.REGISTRY.OPENCODE_CLI, KEY, "big-pickle", [
        {"role": "system", "content": "RULES"}, {"role": "user", "content": "QUESTION"},
        {"role": "assistant", "content": "OLD"}, {"role": "user", "content": "REFUSED BECAUSE"}],
        timeout=90, opener=opencode([]), meter=lambda *a: metered.append(a))
    assert answer == '{"fixable": true}'                                    # the last step's text, not its musings
    (command, system, prompt, key, timeout), = seen
    assert command == ["opencode", "run", "--standalone", "--archived", "--title", "automat", "-m",
                       "opencode/big-pickle", "--format", "json"]
    assert "--auto" not in command and key == KEY and timeout == 90
    # the chain's system message is the agent's own, the rest is the one text the program takes
    assert system == "RULES" and prompt == "QUESTION\n\nYour earlier answer:\nOLD\n\nREFUSED BECAUSE"
    assert KEY not in " ".join(command) + system + prompt
    assert metered == [(200, None, {"total_tokens": 250}, "")]
    # every action is asked for, which a run that is not interactive refuses; never allowed, never denied (a
    # request without tools is answered "Free usage limit reached")
    assert cli.PERMISSIONS["permissions"] == [{"action": "*", "resource": "*", "effect": "ask"}]
    assert cli.PERMISSIONS["compaction"] == {"auto": False}


def test_the_program_sees_an_empty_directory_and_its_own_key_only(cli, monkeypatch, tmp_path):
    fake = tmp_path / "opencode"
    fake.write_text("#!%s\nimport json, os, sys\nhome = os.environ['HOME']\nprint(json.dumps({'type': 'text', 'part': {"
                    "'text': json.dumps({'env': sorted(os.environ), 'cwd': os.getcwd(), 'files': os.listdir('.'), "
                    "'project': json.load(open('opencode.json')), 'home': home, 'argv': sys.argv[1:], "
                    "'global': json.load(open(home + '/.config/opencode/opencode.json')), "
                    "'stdin': sys.stdin.read()})}}))\n" % sys.executable)
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setattr(cli, "PROGRAM", str(fake))
    for name in ("GROQ_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY", "GITHUB_TOKEN", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "another-secret")
    text, stop = cli.ask(KEY, "big-pickle", [{"role": "system", "content": "THE RULES"},
                                             {"role": "user", "content": "the question"}], 30)
    assert stop is None
    told = json.loads(text)
    # no other provider's key, no token (LC_CTYPE is the fake program's own: Python sets it for itself)
    assert set(told["env"]) - {"LC_CTYPE"} == {"HOME", "OPENCODE_API_KEY", "PATH"}
    assert told["files"] == ["opencode.json"]
    # every action asked for (so refused), and the chain's own system message in the place of the program's
    # "you are an agent, use your tools", with the one true line that no action can be run here
    agents = told["project"].pop("agents")
    assert told["project"] == cli.PERMISSIONS and list(agents) == ["build"]
    assert agents["build"] == {"system": "THE RULES\n\n" + cli.NO_ACTIONS}
    assert told["global"] == {"update": "disable"} and told["stdin"] == "the question"
    assert told["argv"][-4:] == ["-m", "opencode/big-pickle", "--format", "json"]
    assert Path(told["cwd"]).parent == Path(told["home"]).parent           # a room of its own, thrown away
    assert not Path(told["cwd"]).exists() and not Path(told["home"]).exists()
    assert str(ROOT) not in told["cwd"]


def test_a_program_that_does_not_end_is_stopped_with_all_it_started(cli, monkeypatch, tmp_path):
    mark = tmp_path / "child.pid"
    fake = tmp_path / "opencode"
    fake.write_text("#!/bin/sh\nsleep 60 &\necho $! > %s\nsleep 60\n" % mark)
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setattr(cli, "PROGRAM", str(fake))
    text, stop = cli.ask(KEY, "big-pickle", [{"role": "user", "content": "q"}], 2)
    assert text == "" and stop[0] == "timeout"
    child = int(mark.read_text())                                           # the child it left behind too

    def stopped():
        # killed: gone, or dead and not collected yet (where no init process collects orphans: a container)
        try:
            return Path("/proc/%d/stat" % child).read_text("utf-8").rsplit(") ", 1)[1][0] == "Z"
        except OSError:
            return True
    for _ in range(50):
        if stopped():
            break
        time.sleep(0.1)
    assert stopped()


def test_the_free_limit_leaves_opencode_alone_until_its_recheck(reserve, cli, monkeypatch):
    program(cli, monkeypatch, events({"type": "step_start", "part": {}}, LIMIT))
    quota = load("ai-quota")
    budget = quota.Budget(quota.load_limits(), None, "automation/update/x")
    with pytest.raises(reserve.Stop) as stop:
        reserve.ask(reserve.REGISTRY.OPENCODE_CLI, KEY, "big-pickle", [{"role": "user", "content": "q"}],
                    meter=lambda status, headers, usage, body: budget.note(
                        "OpenCode", 10, "fix", usage=usage, headers=headers, status=status, body=body))
    kind, detail, wait, code = stop.value.args
    assert (kind, wait, code) == ("quota", 17_633, 429) and "provider.free-limit" in detail
    assert budget.spent("OpenCode")                                         # hours to wait: not asked again today


def test_a_refused_key_a_cost_and_no_answer_are_never_taken(reserve, cli, monkeypatch):
    def stopped(output):
        program(cli, monkeypatch, output)
        metered = []
        with pytest.raises(reserve.Stop) as stop:
            reserve.ask(reserve.REGISTRY.OPENCODE_CLI, KEY, "big-pickle", [{"role": "user", "content": "q"}],
                        meter=lambda *a: metered.append(a))
        return stop.value.args, metered
    args, _ = stopped(events({"type": "error", "error": {"type": "provider.auth", "status": 401, "message":
                                                         "Reconnect OpenCode Console to continue. " + KEY}}))
    assert args[0] == "auth" and KEY not in args[1] and "***" in args[1]   # the key is in no error
    # an answer that reports a cost: the provider is not free here, whatever it wrote
    args, metered = stopped(events(*step(text='{"fixable": true}', cost=0.0004)))
    assert args[0] == "unavailable" and metered[0][0] == 402
    assert stopped(events(*step(text="")))[0][0] == "temporary"
    assert stopped("not json at all\n")[0][0] == "temporary"
    assert stopped("")[0][0] == "temporary"
    assert stopped(FileNotFoundError("opencode"))[0][0] == "config"         # the program is not installed
    program(cli, monkeypatch, AssertionError("never run"))
    with pytest.raises(reserve.Stop) as stop:                               # an id that is no id is never run
        reserve.ask(reserve.REGISTRY.OPENCODE_CLI, KEY, "x --auto", [{"role": "user", "content": "q"}])
    assert stop.value.args[0] == "config"


def test_a_model_that_gives_no_answer_in_time_is_not_asked_twice(reserve, cli, monkeypatch):
    """2026-12-05, the first round with OpenCode: two models gave no answer in 150 s, each was asked
    again as after a passing fault, and the round's time was gone before eight others were asked."""
    asked = []
    program(cli, monkeypatch, events(*step(reason="tool-calls", tool="read"), *step(reason="tool-calls", tool="grep")),
            asked, ended=False)
    with pytest.raises(reserve.Stop) as stop:
        reserve.ask(reserve.REGISTRY.OPENCODE_CLI, KEY, "hy4-flash-free", [{"role": "user", "content": "q"}])
    kind, detail = stop.value.args[:2]
    assert kind == "timeout" and "2 steps ended, 2 actions asked for and refused" in detail
    asked.clear()
    base = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    outcome = reserve.one_model(reserve.REGISTRY.OPENCODE_CLI, KEY, "hy4-flash-free", base, 1000,
                                time.monotonic() + 600, opencode([]), Path("."), None, "", [])
    assert outcome[0] == "error" and len(asked) == 1                        # the next model's turn, at once
    assert asked[0][4] == reserve.SLOW_TIMEOUT > reserve.REQUEST_TIMEOUT    # whole files take its models longer
    asked.clear()
    reserve.one_model(reserve.REGISTRY.OPENCODE_CLI, KEY, "hy4-flash-free", base, 1000,
                      time.monotonic() + 100, opencode([]), Path("."), None, "", [])
    assert 90 <= asked[0][4] <= 100                                         # never past the round's own time


def test_the_weekly_check_proves_opencode_free_from_its_public_list(monkeypatch):
    check = load("provider-check")
    cli = check.RESERVE._tool("opencode-cli")
    asked = []
    program(cli, monkeypatch, events(*step(text="OK")), asked)
    rows = check.check({"OPENCODE_API_KEY": KEY, "AUTOFIX_OPENCODE_MODELS": "gpt-6-luna,big-pickle"}, opencode([]))
    by = {r["model"]: r for r in rows}
    assert by["gpt-6-luna"]["state"] == "unavailable" and by["big-pickle"]["state"] == "available"
    assert by["big-pickle"]["free"].startswith("proven") and KEY not in json.dumps(rows)
    assert [c[0][7] for c in asked] == ["opencode/big-pickle"]              # one tiny question, to a free model
    asked.clear()
    rows = check.check({"OPENCODE_API_KEY": KEY}, opencode([], catalog=None))
    assert [r["state"] for r in rows] == ["failing"] and asked == []        # no list: nothing asked
    program(cli, monkeypatch, events(*step(text="OK", cost=0.01)))
    rows = check.check({"OPENCODE_API_KEY": KEY, "AUTOFIX_OPENCODE_MODELS": "big-pickle"}, opencode([]))
    assert check.unavailable_of(rows) == ["OpenCode"]
    # the weekly ping of the reserves asks only what the list of that moment shows free too
    program(cli, monkeypatch, events(*step(text="OK")), asked)
    got = check.RESERVE.ping({"OPENCODE_API_KEY": KEY, "AUTOFIX_OPENCODE_MODELS": "gpt-6-luna,flint-40b-free"},
                             opencode([]))
    assert got == [("OpenCode", "flint-40b-free", "ok")]
    assert check.RESERVE.ping({"OPENCODE_API_KEY": KEY}, opencode([], catalog=None)) == []


def test_the_reviewer_reads_opencodes_list_too(reserve):
    review = load("ai-review")
    env = {"OPENCODE_API_KEY": KEY, "AUTOFIX_OPENCODE_MODELS": "gpt-6-luna,big-pickle"}
    assert [m for m, _b, _f in review.models_of("OpenCode", env, reserve, opencode([]))][0] == "big-pickle"
    assert review.models_of("OpenCode", env, reserve, opencode([], catalog=None)) == []
    assert review.author_of("Author: OpenCode / big-pickle") == "OpenCode"


def test_the_workflows_install_the_pinned_program_and_hand_the_key_to_the_steps_that_ask_only():
    flows = {name: (ROOT / ".github" / "workflows" / name).read_text("utf-8")
             for name in ("automat-fix.yml", "health.yml", "ai-review.yml")}
    for name, text in flows.items():
        assert "OPENCODE_API_KEY: ${{ secrets.OPENCODE_API_KEY }}" in text, name
        assert "uses: ./.github/actions/opencode-cli" in text, name
        # never printed, never put in a file or an output
        for line in text.splitlines():
            if "OPENCODE_API_KEY" in line and "secrets.OPENCODE_API_KEY" not in line:
                assert re.search(r"^\s*#|\"OPENCODE_API_KEY\"", line), (name, line)
    # one machine for OpenCode, and its program on that machine alone
    assert 'names="$names,OpenCode"' in flows["automat-fix.yml"]
    # (not installed where a trial's proven answer is carried and nobody is asked: tools/automat-trial.py)
    assert re.search(r"if: matrix\.provider == 'OpenCode' && needs\.prep\.outputs\.trial != 'passed'\n"
                     r"\s+uses: \./\.github/actions/opencode-cli", flows["automat-fix.yml"])
    here = ROOT / ".github" / "actions" / "opencode-cli"
    action = (here / "action.yml").read_text("utf-8")
    assert "npm ci --ignore-scripts" in action and "npm install" not in action.split("runs:")[1]
    wanted = json.loads((here / "package.json").read_text("utf-8"))["dependencies"]
    assert list(wanted) == ["@opencode/cli"] and re.fullmatch(r"\d+\.\d+\.\d+", wanted["@opencode/cli"])
    packages = json.loads((here / "package-lock.json").read_text("utf-8"))["packages"]
    locked = {name: p for name, p in packages.items() if name}
    assert locked["node_modules/@opencode/cli"]["version"] == wanted["@opencode/cli"]
    for name, p in locked.items():                                          # every package by its checksum
        assert name.startswith("node_modules/@opencode/cli"), name
        assert p["integrity"].startswith("sha512-") and p["resolved"].startswith("https://registry.npmjs.org/"), name
