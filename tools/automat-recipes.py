#!/usr/bin/env python3
"""Deterministic recipes, tried before any AI is asked (AUTOMAT part 2; no AI here).

Some failures need no model at all: a program can see the fix. Each recipe below either produces a
change it is sure of or does nothing; what it produces is treated exactly like an AI's fix (the cheap
checks, the patch checker with the static guard, the lint, then the tests, "Nothing gets worse" and
the independent reviewers before any merge), so a recipe can never do more than an AI may. An AI is
asked only when no recipe applies, or when a recipe's result fails (it is undone, and AUTOMAT's memory
records that this recipe failed for this error, so it is not tried again for it).

1. **A fix that already solved this very error** (remembered): AUTOMAT's memory keeps the patch of a
   merged fix with the error's signature. When the same error comes back (a candidate rebuilt from
   main, another component), the patch is applied again if it still applies cleanly.
2. **A renamed symbol** (renamed): the failure names something that no longer exists ("has no
   attribute 'x'", "cannot find function `x`", "cannot import name 'x'"), and the upstream change of
   the component (tools/upstream-diff.py, upstream.json) says for sure that ``x`` was renamed to
   ``y``. Then ``x`` is replaced by ``y``, as a whole word, in the files of I.K.E. the failure
   involves; in Python, ``a.x`` becomes ``(a.x if hasattr(a, "x") else a.y)``, so the code works with
   both releases (the old name first: today's Qt on Arch, and the tests that stub it).

3. **The renames the upstream notes declare** (upstream-renames, 2026-11-29, the drill: two of its six
   breaks are silent, an exception swallowed inside try/except, so no error names them): every rename
   the upstream change is sure of (tools/upstream-diff.py: "renamed X to Y" in its notes, or a definition
   moved to a new name) is read, in the ordinary modules of I.K.E. only (never a protected one: there an
   AI adds the branch the static guard allows), where Python reads it as an attribute, ``a.x`` becoming
   ``(a.x if hasattr(a, "x") else a.y)``: the same code with today's release, the new name with the next.
   Code that already reads both is left as it is. At most five files an attempt (the patch checker's limit),
   the files the failure names first; the next attempt takes the rest.

(Until 1.1.30 a fourth recipe re-anchored a builder's patch of Dark Reader's engine; the engine left
I.K.E. and with it the only builder with such patches.)

    automat-recipes.py --workdir DIR --failure FILE --status FILE [--memory FILE --component ID]
                       [--upstream FILE] [--related FILE] [--builder ID] [--checker FILE] [--allow-adblock]
                       [--security] [--lists] [--auto] [--tier-b] [--lint] [--tried FILE] [--cargo-cmd CMD]
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

AUTHOR = "Recipe"
RECIPES = ("remembered-fix", "upstream-renames", "renamed-symbol")
MAX_RENAME_LINES = 60
MAX_FILE = 600_000
MISSING = re.compile(r"has no attribute '(\w+)'|cannot find (?:function|value|type|struct|trait|macro|method) `(\w+)`"
                     r"|no (?:method|function|associated item|variant|field) named `(\w+)`"
                     r"|cannot import name '(\w+)'|unresolved import `[\w:]*?(\w+)`|name '(\w+)' is not defined"
                     r"|(\w+) is not a function|(\w+) is not defined")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{1,60}$")
SUMMARY = {
    "remembered-fix": "Lo stesso errore era già stato corretto in passato (%s): la stessa correzione è stata "
                      "applicata di nuovo da un programma, senza chiedere a nessuna AI. Passa comunque da tutti i "
                      "controlli e dai test.",
    "renamed-symbol": "Il componente aggiornato ha cambiato nome a %s: un programma ha sostituito il vecchio nome "
                      "con il nuovo nei file di I.K.E. coinvolti, senza chiedere a nessuna AI.",
    "upstream-renames": "Le note del componente aggiornato dicono che sono cambiati dei nomi (%s): un programma li "
                        "ha letti dal codice di I.K.E. con il nome vecchio quando c'è, altrimenti con il nuovo, "
                        "anche dove l'errore non si vede (dentro un try), senza chiedere a nessuna AI.",
}


def _tool(name):
    spec = importlib.util.spec_from_file_location("recipe_" + name.replace("-", "_"),
                                                  Path(__file__).resolve().parent / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def error_part(failure):
    return re.split(r"\n## (?:One problem per attempt|AUTOMAT's memory of this error|What changed upstream"
                    r"|The fix of this attempt's last round"
                    r"|Why earlier fixes were refused|Previous automatic fix)", failure or "")[0]


def missing_names(failure):
    """The names the error says do not exist any more."""
    out = []
    for m in MISSING.finditer(error_part(failure)):
        for g in m.groups():
            if g and IDENT.match(g) and g not in out:
                out.append(g)
    return out


# --- 1. a fix that already solved this very error ------------------------------------------------------

def remembered(memory, sig, apply_check, apply):
    """(patch, summary) of the newest remembered patch for this signature that still applies, applied;
    None when there is none. apply_check(patch) -> bool, apply(patch) -> bool."""
    hints = [h for h in (memory.get("solved") or {}).get(sig, []) if h.get("patch")]
    for h in sorted(hints, key=lambda h: str(h.get("date", "")), reverse=True):
        patch = h["patch"]
        if apply_check(patch) and apply(patch):
            where = "%s, %s" % (re.sub(r"[^A-Za-z0-9._/-]", "", str(h.get("component", "?")))[:80],
                                re.sub(r"[^0-9-]", "", str(h.get("date", "?")))[:10])
            return patch, SUMMARY["remembered-fix"] % where
    return None


# --- 2. a renamed symbol -----------------------------------------------------------------------------

def rename_for(failure, upstream):
    """(old, new) when the failure misses exactly one name and the upstream change renamed it, for
    sure, to exactly one new name; None otherwise."""
    missing = missing_names(failure)
    pairs = []
    for change in (upstream or {}).get("changes") or []:
        for r in change.get("renames") or []:
            if isinstance(r, (list, tuple)) and len(r) == 2 and all(isinstance(x, str) and IDENT.match(x) for x in r):
                pairs.append((r[0], r[1]))
    found = {}
    for old, new in pairs:
        if old in missing and old != new:
            found.setdefault(old, set()).add(new)
    sure = [(old, sorted(news)[0]) for old, news in found.items() if len(news) == 1]
    return sure[0] if len(sure) == 1 else None


def compatible_python(text, old, new):
    """The Python source with every use of the attribute ``old`` read from both releases (2026-11-28, the drill:
    a plain rename passed Qt 7's tests and broke today's Qt, Arch Linux and a test that stubs the old name, and
    the AIs then undid it): ``x.old`` becomes ``(x.old if hasattr(x, "old") else x.new)``, the old name first.
    A bare name or an imported one is renamed. None when the text cannot be parsed or does not use it."""
    return compatible_attrs(text, [(old, new)], names=True)


def compatible_attrs(text, pairs, names=False):
    """The Python source with every attribute use of each (old, new) pair read from both releases, as
    compatible_python(); with names, bare and imported names renamed too. A use already inside its own
    ``... if hasattr(x, "old") else ...`` is left as it is, so applying it twice changes nothing. None when
    the text cannot be parsed or uses none of them."""
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    pairs = dict(pairs)
    data = text.encode("utf-8")
    starts = [0]
    for line in data.split(b"\n")[:-1]:
        starts.append(starts[-1] + len(line) + 1)

    def at(line, col):
        return starts[line - 1] + col
    guarded = []                             # (start, end) of the uses that already read both releases
    for node in ast.walk(tree):
        if isinstance(node, ast.IfExp) and isinstance(node.test, ast.Call) and \
                isinstance(node.test.func, ast.Name) and node.test.func.id == "hasattr" and \
                len(node.test.args) == 2 and isinstance(node.test.args[1], ast.Constant) and \
                node.test.args[1].value in pairs and node.end_lineno is not None:
            guarded.append((at(node.lineno, node.col_offset), at(node.end_lineno, node.end_col_offset)))
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in pairs and node.end_lineno is not None:
            s0, s1 = at(node.lineno, node.col_offset), at(node.end_lineno, node.end_col_offset)
            if any(g0 <= s0 and s1 <= g1 for g0, g1 in guarded):
                continue
            v0, v1 = at(node.value.lineno, node.value.col_offset), at(node.value.end_lineno, node.value.end_col_offset)
            value = data[v0:v1].decode("utf-8")
            if "\n" in value:
                continue
            old, new = node.attr, pairs[node.attr]
            spans.append((s0, s1, '(%s.%s if hasattr(%s, "%s") else %s.%s)' % (value, old, value, old, value, new)))
        elif names and isinstance(node, ast.Name) and node.id in pairs:
            spans.append((at(node.lineno, node.col_offset), at(node.end_lineno, node.end_col_offset), pairs[node.id]))
        elif names and isinstance(node, ast.alias) and node.name in pairs and getattr(node, "lineno", None):
            s0 = at(node.lineno, node.col_offset)            # "old" or "old as x": the name only
            spans.append((s0, s0 + len(node.name.encode("utf-8")), pairs[node.name]))
    if not spans:
        return None
    spans.sort()
    kept, end = [], -1
    for sp in spans:                         # the outermost of overlapping uses only
        if sp[0] >= end:
            kept.append(sp)
            end = sp[1]
    for s0, s1, repl in reversed(kept):
        data = data[:s0] + repl.encode("utf-8") + data[s1:]
    return data.decode("utf-8")


def upstream_pairs(upstream):
    """[(old, new)] every rename the upstream change is sure of, an old name with one new name only."""
    found = {}
    for change in (upstream or {}).get("changes") or []:
        for r in change.get("renames") or []:
            if isinstance(r, (list, tuple)) and len(r) == 2 and all(isinstance(x, str) and IDENT.match(x) for x in r) \
                    and r[0] != r[1]:
                found.setdefault(r[0], set()).add(r[1])
    return sorted((old, sorted(news)[0]) for old, news in found.items() if len(news) == 1)


MAX_RECIPE_FILES = 5     # tools/check-autofix-patch.py MAX_FILES: one attempt changes at most this many files


def upstream_renamed(upstream, workdir, files, limit=MAX_RECIPE_FILES):
    """(changed files, summary) after reading every declared rename from both releases in the given Python
    files of I.K.E., at most ``limit`` files, in the order given (the files the failure names first: the next
    attempt takes the rest, as what is done already is left as it is); None when the upstream change declares
    none or no file uses one."""
    pairs = upstream_pairs(upstream)
    if not pairs:
        return None
    changed, lines, used = {}, 0, []
    for name in files:
        if len(changed) >= limit:
            break
        path = Path(workdir) / name
        if not name.endswith(".py") or not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_FILE:
            continue
        text = path.read_text("utf-8", "replace")
        both = compatible_attrs(text, pairs)
        if both is None or both == text:
            continue
        changed[name] = both
        lines += sum(1 for a, b in zip(text.split("\n"), both.split("\n")) if a != b)
        used += [old for old, _ in pairs if old in text and old not in used]
    if not changed or lines > 2 * MAX_RENAME_LINES:
        return None
    for name, text in changed.items():
        (Path(workdir) / name).write_text(text, "utf-8")
    return sorted(changed), SUMMARY["upstream-renames"] % ", ".join(
        "%s (ora %s)" % (old, dict(pairs)[old]) for old in used)


def renamed(failure, upstream, workdir, files):
    """(changed files, summary) after replacing the renamed name, as a whole word, in the given files of
    I.K.E.; None when no rename is sure or nothing uses the old name."""
    pair = rename_for(failure, upstream)
    if not pair:
        return None
    old, new = pair
    word = re.compile(r"(?<![\w$])%s(?![\w$])" % re.escape(old))
    changed, lines = {}, 0
    for name in files:
        path = Path(workdir) / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_FILE:
            continue
        text = path.read_text("utf-8", "replace")
        hits = sum(1 for ln in text.split("\n") if word.search(ln))
        if hits:
            both = compatible_python(text, old, new) if name.endswith(".py") else None
            changed[name] = both if both is not None else word.sub(new, text)
            lines += hits
    if not changed or lines > MAX_RENAME_LINES:
        return None
    for name, text in changed.items():
        (Path(workdir) / name).write_text(text, "utf-8")
    return sorted(changed), SUMMARY["renamed-symbol"] % ("%s (ora %s)" % (old, new))


# --- the recipes, one after the other -------------------------------------------------------------------

def already_failed(memory, component, sig):
    """The recipes AUTOMAT's memory says already failed for this error of this component."""
    out = set()
    for r in (memory.get("attempts") or {}).get("%s@%s" % (component, sig), []):
        if r.get("provider") == AUTHOR and r.get("outcome") != "merged" and r.get("outcome") != "published":
            out.add(str(r.get("model") or ""))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--failure", required=True)
    ap.add_argument("--status", required=True)
    ap.add_argument("--memory")
    ap.add_argument("--component", default="")
    ap.add_argument("--upstream")
    ap.add_argument("--related")
    ap.add_argument("--builder", default="")
    ap.add_argument("--checker")
    ap.add_argument("--allow-adblock", action="store_true")
    ap.add_argument("--security", action="store_true")
    ap.add_argument("--lists", action="store_true")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--tier-b", action="store_true")
    ap.add_argument("--lint", action="store_true")
    ap.add_argument("--tried")
    ap.add_argument("--cargo-cmd", default="")
    a = ap.parse_args(argv)
    workdir = Path(a.workdir)

    def read(path):
        try:
            return Path(path).read_text("utf-8", "replace") if path else ""
        except OSError:
            return ""
    failure = read(a.failure)
    reserve, inner, mem = _tool("autofix-reserve"), _tool("autofix-inner"), _tool("automat-memory")
    reserve.AUTO["on"] = bool(a.auto)
    reserve.TIER_B["on"] = bool(a.auto and a.tier_b)
    memory = mem.load(a.memory) if a.memory else mem.empty()
    sig = mem.signature(failure)
    skip = already_failed(memory, a.component, sig)
    tried = set(read(a.tried).split())
    try:
        upstream = json.loads(read(a.upstream) or "{}")
    except ValueError:
        upstream = {}
    related = [x.strip() for x in read(a.related).splitlines() if x.strip()]

    def git_apply(patch, *flags):
        mod = reserve._checker()
        done = subprocess.run([*mod.SAFE_GIT, "-C", str(workdir), "apply", *flags, "-"], input=patch,
                              capture_output=True, text=True, check=False, env=mod.safe_git_env())
        return done.returncode == 0

    def apply_check(patch):
        return git_apply(patch, "--check")

    def apply(patch):
        return git_apply(patch)

    def changed_files():
        out = reserve._git(workdir, "status", "--porcelain", "--", ".", ":(exclude).autofix").stdout
        return sorted({line[3:].strip() for line in out.splitlines() if line[3:].strip()})

    def undo_all():
        reserve._git(workdir, "checkout", "-q", "--", ".")
        reserve._git(workdir, "clean", "-q", "-fd", "-e", ".autofix")

    status = {"result": "none", "recipe": "", "tried": [], "model": "", "message": "", "detail": ""}
    for recipe in RECIPES:
        if recipe in skip:
            status["tried"].append("%s: it already failed for this error (AUTOMAT's memory)" % recipe)
            continue
        summary = None
        try:
            if recipe == "remembered-fix" and not a.builder:
                got = remembered(memory, sig, apply_check, apply)
                summary = got[1] if got else None
            elif recipe == "upstream-renames" and not a.builder and not a.lists:
                # every ordinary module of I.K.E. (a silent break names no file), never a protected one
                guard = _tool("fix-guard")
                named = list(dict.fromkeys(related + _tool("automat-route").code_files(error_part(failure))))
                files = sorted(str(p.relative_to(workdir)) for p in (workdir / "ike").glob("*.py"))
                files = sorted(files, key=lambda f: (f not in named, named.index(f) if f in named else 0, f))
                files = [f for f in files if guard.tier(f) == "" and reserve.editable(f, a.allow_adblock)]
                got = upstream_renamed(upstream, workdir, files)
                summary = got[1] if got else None
            elif recipe == "renamed-symbol" and not a.builder and not a.lists:
                files = [f for f in dict.fromkeys(related + _tool("automat-route").code_files(error_part(failure)))
                         if reserve.editable(f, a.allow_adblock) and not f.startswith(("tests/", "tools/", "docs/"))]
                got = renamed(failure, upstream, workdir, files)
                summary = got[1] if got else None
        except Exception as e:                    # a recipe never ends the attempt: undone, the next one
            status["tried"].append("%s: %s" % (recipe, type(e).__name__))
            undo_all()
            continue
        files = changed_files()
        if not summary or not files:
            undo_all()
            continue
        # what the recipe made is checked as an AI's fix is: undone at the first thing a check finds
        why = ""
        fingerprint = mem.patch_hash(reserve.diff_of(workdir))
        if fingerprint in tried:
            why = "this very change already failed for this error"
        if not why:
            why = inner.cheap(workdir, files, a.cargo_cmd)[0]
        if not why and a.checker:
            code, reasons = reserve.checked(workdir, a.checker, a.related, a.allow_adblock, a.security, a.lists,
                                            a.builder)
            why = reasons if code else ""
        if not why and a.lint:
            ok, said = reserve.linted(workdir, files)
            why = "" if ok else said
        if why:
            status["tried"].append("%s: its result was refused (%s)" % (recipe, reserve.for_log(why, 200)))
            undo_all()
            continue
        auto = workdir / ".autofix"
        auto.mkdir(exist_ok=True)
        (auto / "summary.md").write_text(summary + "\n\n_(ricetta automatica \"%s\", nessuna AI)_\n" % recipe, "utf-8")
        status.update(result="ok", recipe=recipe, model=recipe, author="%s / %s" % (AUTHOR, recipe), files=files)
        break
    Path(a.status).write_text(json.dumps(status, ensure_ascii=False), "utf-8")
    print("Recipes: %s%s" % (status["result"], " (%s)" % status["recipe"] if status["recipe"] else ""))
    for line in status["tried"]:
        print("  %s" % reserve.for_log(line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
