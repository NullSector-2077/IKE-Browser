#!/usr/bin/env python3
"""The filter lists' findings, in five classes (WP8 of the maintenance; no AI here).

``tools/check-components.py --filter-lists`` loads the default filter lists
into the bundled AdBlock engine and reads their scriptlets: every rule the
engine does not read (with the engine's reason), every scriptlet the bundled
uBlock Origin library does not know, every list it cannot use. This tool puts
each of them into one class, by the written rules of RULES below (first match
wins), and groups them: one finding per class, rule and detail (an option, a
reason, a scriptlet), with how many rules, in which lists, and examples.

    supported    the engine does not read it, but I.K.E. runs it: a "+js()" rule
                 the engine's parser refuses is run by ike/scriptlets.py
    harmless     unsupported but harmless: a feature uBlock Origin has only on
                 another platform (HTML filtering, replace=) whose Chromium
                 alternative the same lists carry; an exception for a blocking
                 the engine never applies (pop-ups, CNAME); a scriptlet uBlock
                 Origin itself runs only from its trusted lists
    breaking     a breaking incompatibility: an exception the engine drops (it
                 blocks what the list unblocks: a site may break), a blocking
                 or hiding rule of the ads lists it cannot read, an unknown
                 scriptlet (list/library drift), a list the engine refuses, an
                 engine that does not build, a list whose unread share passes
                 LIST_UNREAD_SHARE or rose by more than SHARE_RISE since the
                 day before
    security     a possible security regression: a protection the engine drops
                 or reads differently ($removeparam, $csp, $redirect,
                 $permissions, $urlskip, $denyallow, pop-up blocking, ... see
                 PROTECTIVE), any dropped rule of a privacy or badware list, a
                 page-blocking ($doc) rule dropped, a trusted scriptlet that
                 does not run
    person       owner informed: reported to the owner, never holding an
                 update or waiting for anyone, and left as it is: anything
                 about YouTube (CLAUDE.md: YouTube's ad blocking is not
                 changed without the owner), uBlock Origin's own resources
                 used as scriptlets (KNOWN_UNRUN_SCRIPTLETS: bundling them is
                 the owner's decision), a list that is not a list

The classes only describe today's lists; none of them holds an update or waits
for a person. A candidate's engine is judged by ``compare`` alone (it reads no
class): a "fail" there is a failing test of the candidate, fixed by the AIs on
its branch and retried every day like any other.

A finding of the classes breaking or security that is about the syntax of
rules or an unknown scriptlet (``ai``: true) is one a change of I.K.E.'s
adapter could fix (ike/scriptlets.py, ike/blocker.py, ike-adblock/src/). It is
reported in the maintenance ledger (tools/ai-work.py) and the lists are checked
again every day; the AI analysis of such a finding on a branch of its own was
turned off on 2026-12-01 (I.K.E. downloads the lists by itself) and removed on
2026-12-07.

    filter-lists.py classify --lists lists.json [--json OUT] [--markdown OUT] [--baseline FILE]
    filter-lists.py compare --base main.json --candidate cand.json [--markdown OUT]
        (the full chain, item 4: a candidate's engine against main's on the same
        day's lists, on the candidate's own commit; prints pass, fail or
        unverified: tests.yml, job filter-lists, the category tools/automerge.py
        reads)
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ("supported", "harmless", "breaking", "security", "person")
CLASS_TEXT = {"supported": "supported", "harmless": "unsupported but harmless",
              "breaking": "breaking incompatibility", "security": "possible security regression",
              "person": "owner informed"}
LIST_UNREAD_SHARE = 0.25       # as tools/check-components.py
SHARE_RISE = 0.05              # unread share risen by more than 5 points since the day before
LOST_SHOWN = 5                 # the rules main applies and a candidate does not: how many a line names
EXAMPLES = 3
# uBlock Origin's own resources used as scriptlets: as tools/check-components.py
KNOWN_UNRUN_SCRIPTLETS = ("noeval", "nofab", "popads-dummy", "popads.net", "fingerprint2")

# YouTube: its hosts in a rule's address or domains (not a list of exceptions
# such as denyallow=), and the player data its ad rules work on
YOUTUBE = re.compile(r"(?<![a-z0-9-])(?:youtube(?:-nocookie|kids)?\.(?:com|\*)|youtu\.be|ytimg\.com"
                     r"|googlevideo\.com)(?![a-z0-9-])", re.I)
YOUTUBE_DATA = re.compile(r"\b(?:ytInitial\w*|ytplayer|ytcfg|adPlacements|adSlots|playerAds|playerResponse)\b")
# options the AdBlock engine (adblock-rust) reads; an "unrecognised option" is
# named by the first option of the rule that is not one of these
ENGINE_OPTIONS = {
    "script", "image", "stylesheet", "css", "object", "xhr", "xmlhttprequest", "subdocument", "frame",
    "sub_frame", "ping", "beacon", "websocket", "font", "media", "other", "document", "doc", "1p", "3p",
    "first-party", "third-party", "firstparty", "thirdparty", "domain", "from", "important", "match-case",
    "redirect", "redirect-rule", "removeparam", "csp", "generichide", "ghide", "elemhide", "all", "badfilter", "tag", "rewrite", "empty", "mp4", "fetch", "webrtc",
    "object-subrequest", "xml", "image-subrequest", "genericblock", "content", "jsinject", "urlblock",
}
# a dropped blocking rule with one of these protects the user (privacy, security,
# pop-ups and malvertising): its loss is a possible security regression
PROTECTIVE = {"removeparam", "csp", "redirect", "redirect-rule", "permissions", "header", "urlskip",
              "uritransform", "urltransform", "inline-script", "inline-font", "strict1p", "strict3p",
              "strict-first-party", "strict-third-party", "ipaddress", "denyallow", "to", "method", "popup",
              "popunder"}
PAGE_BLOCKING = {"doc", "document", "all"}
# exceptions for a blocking the engine never applies: nothing to lift
NO_BLOCKING = {"popup", "popunder", "cname", "replace", "urlskip", "uritransform", "urltransform", "header",
               "permissions", "denyallow"}
PROTECTIVE_LISTS = re.compile(r"privacy|badware|malicious|malware|phishing", re.I)
OTHER_PLATFORM = re.compile(r"html filtering")
WORD = re.compile(r"^[a-z0-9_-]+$")

# The written rules: (id, class, AI analysis allowed, why). classify_rule()
# applies them in this order; docs/MAINTENANCE.md and tests/test_lists_providers.py
# keep the same list.
RULES = (
    ("youtube", "person", False, "YouTube's ad blocking is not changed without the owner (CLAUDE.md)"),
    ("known-resource", "person", False, "one of uBlock Origin's own resources: bundling them is the owner's "
                                        "decision (KNOWN_UNRUN_SCRIPTLETS)"),
    ("run-by-ike", "supported", False, "the engine's parser does not read this scriptlet rule, but I.K.E. runs "
                                       "it (ike/scriptlets.py)"),
    ("other-platform", "harmless", False, "a feature uBlock Origin has only on Firefox (HTML filtering, replace=); "
                                          "the lists carry the Chromium alternative"),
    ("untrusted-scriptlet", "harmless", False, "a trusted scriptlet in a list that is not uBlock Origin's own: "
                                               "uBlock Origin would not run it either"),
    ("exception-without-blocking", "harmless", False, "an exception for a blocking the engine never applies "
                                                      "(pop-ups, CNAME...): nothing to lift"),
    ("exception-dropped", "breaking", True, "an exception the engine drops: it blocks what the list unblocks, "
                                            "a site may break"),
    ("trusted-scriptlet", "security", True, "a trusted scriptlet that does not run"),
    ("protection-dropped", "security", True, "a protection the engine drops (privacy, security, pop-ups)"),
    ("protective-list", "security", True, "a rule of a privacy or badware list the engine drops"),
    ("page-blocking", "security", True, "a rule that blocks whole pages (badware) the engine drops"),
    ("unknown-scriptlet", "breaking", True, "a scriptlet the bundled library does not know: I.K.E. drops the rule "
                                            "(list/library drift)"),
    ("rule-dropped", "breaking", True, "a rule of an ads list the engine does not read"),
    ("list-unusable", "person", False, "a list that is not a list (empty, binary, too big): its publisher's "
                                       "matter, the engine skips it"),
    ("list-refused", "breaking", False, "the engine refuses the list or fails while reading it"),
    ("engine", "breaking", False, "the engine does not load or build from the lists (the engine is a crate: its "
                                  "own candidate, fixed by the AIs when its tests fail)"),
    ("unread-share", "breaking", False, "the engine cannot read more than a quarter of the list"),
    ("share-rise", "breaking", False, "the engine reads clearly less of the list than the day before"),
)
RULE = {r[0]: r for r in RULES}

# Engine reasons no change of I.K.E.'s adapter can fix (2026-11-27, PR #111): the finding keeps its class (it is
# still a gap, said in the ledger and the notices) but is not marked as one the adapter could fix (an AI could only
# guess
# (tests/test_lists_recorded.py refuses a rule rewritten without one of its options, rightly). Claude's work: an
# engine update (adblock-rust) or a feature of the browser.
ENGINE_LIMITS = {
    "network filter error: csp with content type": (
        "adblock-rust refuses a csp= rule that also names a content type ($doc), and the adapter may not drop "
        "the option; besides, I.K.E. applies no $csp rule at all (Qt WebEngine cannot add a response header): "
        "an engine update or a browser feature, not an AI analysis"),
}


def slug(text, size=60):
    return re.sub(r"[^a-z0-9.]+", "-", str(text).lower()).strip("-")[:size] or "x"


def finding_key(cls, rule, detail):
    """lists/<rule>/<detail>@<class>: short, it is written several times in the ledger's issue."""
    return "lists/%s/%s@%s" % (rule, slug(detail), cls)


def _scriptlets(root=ROOT):
    """ike.scriptlets of this checkout (no Qt needed)."""
    root = Path(root).resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import ike.scriptlets
    return ike.scriptlets


def is_youtube(text):
    text = re.sub(r"denyallow=[^,$]*", "", text or "")
    return bool(YOUTUBE.search(text) or YOUTUBE_DATA.search(text))


def options_of(rule):
    """The option names of a network rule ("~" and values left out)."""
    body = rule[2:] if rule.startswith("@@") else rule
    m = None
    if body.startswith("/"):            # a regular expression: the options start after its end
        m = re.search(r"/\$(?=~?[A-Za-z0-9_-]+(?:[=,]|$))", body[1:])
        at = 1 + m.start() + 1 if m else -1
    if m is None:                       # an address (also one that starts with a path)
        m = re.search(r"(?<!\\)\$(?=~?[A-Za-z0-9_-]+(?:[=,]|$))", body)
        at = m.start() if m else -1
    if at < 0:
        return []
    names = []
    for part in re.split(r",(?=~?[A-Za-z0-9_-]+(?:=|,|$))", body[at + 1:]):
        name = part.split("=", 1)[0].strip().lstrip("~").lower()
        if WORD.match(name):
            names.append(name)
    return names


def is_cosmetic(rule):
    return bool(re.search(r"#[@?$%]*#", rule)) and not rule.startswith("@@")


def scriptlet_name(rule, scr):
    m = scr._RULE.match(rule.strip())
    if not m:
        return None, None
    args = scr.split_args(m.group(3))
    return (args[0] if args else ""), m


def classify_rule(rule, why, list_name, trusted, lib, scr):
    """(rule id, detail) of one rule the engine does not read."""
    if is_youtube(rule):
        return "youtube", why
    if "+js(" in rule:
        name, m = scriptlet_name(rule, scr)
        if m is not None and m.group(2):
            return "exception-dropped", "scriptlet exception"
        base = re.sub(r"\.js$", "", name or "")
        if base in KNOWN_UNRUN_SCRIPTLETS:
            return "known-resource", base
        resolved = lib.resolve(name) if name else None
        if resolved and m is not None and m.group(1).strip():
            if (lib.entry(resolved) or {}).get("trust") and not trusted:
                return "untrusted-scriptlet", base
            return "run-by-ike", "scriptlet %s" % base
        if resolved is None and name and m is not None and m.group(1).strip():
            return None, None          # counted once, from the lists check's unknown scriptlets
        return "rule-dropped", why
    if OTHER_PLATFORM.search(why) or "##^" in rule:
        return "other-platform", "html filtering"
    if is_cosmetic(rule):
        if re.search(r"#@[?$%]*#", rule):
            return "exception-dropped", why
        if PROTECTIVE_LISTS.search(list_name):
            return "protective-list", why
        return "rule-dropped", why
    opts = options_of(rule)
    odd = [o for o in opts if o not in ENGINE_OPTIONS]
    detail = ("option %s" % odd[0]) if odd and why == "network filter error: unrecognised option" else why
    if "replace" in opts:
        return "other-platform", "option replace"
    if rule.startswith("@@"):
        if odd and all(o in NO_BLOCKING for o in odd):
            return "exception-without-blocking", "option %s" % odd[0]
        return "exception-dropped", detail
    if any(o in PROTECTIVE for o in odd) or (not odd and any(o in PROTECTIVE for o in opts)):
        return "protection-dropped", detail
    if PROTECTIVE_LISTS.search(list_name):
        return "protective-list", detail
    if any(o in PAGE_BLOCKING for o in opts):
        return "page-blocking", detail
    return "rule-dropped", detail


def _add(groups, rule_id, detail, rule_text, list_name, count=1):
    rid, cls, ai, why = RULE[rule_id]
    key = finding_key(cls, rule_id, detail)
    g = groups.get(key)
    if g is None:
        limit = ENGINE_LIMITS.get(detail)
        g = groups[key] = {"key": key, "class": cls, "rule": rule_id, "detail": detail,
                           "why": "%s; %s" % (why, limit) if limit else why, "ai": ai and not limit,
                           "youtube": rule_id == "youtube", "count": 0, "lists": [], "examples": []}
    g["count"] += count
    if list_name and list_name not in g["lists"]:
        g["lists"].append(list_name)
    if rule_text and len(g["examples"]) < EXAMPLES and not any(e["rule"] == rule_text for e in g["examples"]):
        g["examples"].append({"list": list_name, "rule": rule_text[:300]})


def classify(info, baseline=None, root=ROOT):
    """The findings of one lists report (tools/check-components.py
    --filter-lists), classified and grouped. baseline: {list name: unread
    share} of the day before, or None."""
    scr = _scriptlets(root)
    lib = scr.Library()
    groups, shares, supported = {}, {}, 0
    for row in info.get("lists", []):
        name = row.get("name", "")
        if row.get("state") == "unusable":
            _add(groups, "list-unusable", name, "", name)
            continue
        if row.get("state") != "ok":
            continue
        supported += int(row.get("network") or 0) + int(row.get("cosmetic") or 0)
        sc = row.get("scriptlets") or {}
        supported += int(sc.get("rules") or 0)
        if str(row.get("error", "")).startswith("parse report"):
            _add(groups, "list-refused", name, "", name)
        for kind, rule, why in row.get("unread", row.get("examples", [])):
            rid, detail = classify_rule(rule, why, name, bool(row.get("trusted")), lib, scr)
            if rid:
                _add(groups, rid, detail, rule, name)
        if "unread_share" in row:
            share = float(row["unread_share"])
            shares[name] = share
            if share > LIST_UNREAD_SHARE:
                _add(groups, "unread-share", name, "", name)
            elif baseline and name in baseline and share - float(baseline[name]) > SHARE_RISE:
                _add(groups, "share-rise", "%s: %.1f%% -> %.1f%%" % (name, float(baseline[name]) * 100,
                                                                     share * 100), "", name)
    for name, seen in sorted((info.get("unknown_scriptlets") or {}).items()):
        example = seen.get("example", "")
        base = re.sub(r"\.js$", "", name)
        if is_youtube(example):
            rid = "youtube"
        elif base in KNOWN_UNRUN_SCRIPTLETS:
            rid = "known-resource"
        elif base.startswith("trusted-"):
            rid = "trusted-scriptlet"
        else:
            rid = "unknown-scriptlet"
        detail = "scriptlet %s" % base if rid == "youtube" else base
        for list_name in seen.get("lists", []) or [""]:
            _add(groups, rid, detail, example, list_name, 0)
        groups[finding_key(RULE[rid][1], rid, detail)]["count"] += int(seen.get("count") or 0)
    for text in info.get("findings", []):
        if "engine refused the list" in text or "engine failed while reading" in text:
            _add(groups, "list-refused", text.split(":", 1)[0], "", text.split(":", 1)[0])
    eng = info.get("engine") or {}
    if info.get("lists") and any(r.get("state") == "ok" for r in info["lists"]) and not eng.get("built"):
        _add(groups, "engine", "not built" if eng.get("backend") else "not loaded", "", "")
    findings = sorted(groups.values(), key=lambda g: (-CLASSES.index(g["class"]), g["key"]))
    counts = {c: sum(g["count"] for g in findings if g["class"] == c) for c in CLASSES}
    counts["supported"] += supported
    return {"findings": findings, "counts": counts, "shares": shares, "state": info.get("state", ""),
            "checked": sum(1 for r in info.get("lists", []) if r.get("state") == "ok")}


def markdown(result):
    out = ["", "#### The findings in five classes (tools/filter-lists.py)", ""]
    if not result["checked"]:
        out.append("No list could be read today: nothing classified.")
        return "\n".join(out) + "\n"
    out.append("Rules: " + ", ".join("%s %d" % (CLASS_TEXT[c], result["counts"][c]) for c in CLASSES) + ".")
    shown = [f for f in result["findings"] if f["class"] != "supported"]
    if shown:
        out += ["", "| Class | Rule | Detail | Rules | Lists | I.K.E.'s adapter could fix it |",
                "|---|---|---|---|---|---|"]
        for f in shown:
            out.append("| %s | %s | %s | %d | %s | %s |" % (
                CLASS_TEXT[f["class"]], f["rule"], str(f["detail"]).replace("|", "\\|")[:80], f["count"],
                ", ".join(f["lists"])[:120], "yes" if f["ai"] else "no"))
    return "\n".join(out) + "\n"


# a list its host no longer publishes: the host itself answered "not found" or "gone" (I.K.E.'s own download gets the
# same answer, so no user's engine reads it). Timeouts, refused connections, names not found and the host's own
# errors are not this: the list may come back, and its comparison is tried again
GONE = re.compile(r"\bHTTP Error (?:404|410)\b")


def gone(row):
    """Whether a lists report's row is a list its host no longer publishes (GONE)."""
    return row.get("state") == "unreachable" and bool(GONE.search(row.get("error") or ""))


def rules_lost(base, cand):
    """The rules of one list main applies and the candidate does not, from the two rows of
    tools/check-components.py --filter-lists (not_applied: the rules I.K.E. does not apply, its own
    rewriting counted); None when the two runs cannot be compared rule by rule: a row without them
    (I.K.E.'s rewriting could not be loaded), or a list whose text changed between the two readings."""
    mine, theirs = cand.get("not_applied"), base.get("not_applied")
    if not isinstance(mine, list) or not isinstance(theirs, list) or cand.get("text") != base.get("text"):
        return None
    return sorted(set(mine) - set(theirs))


def compare(base, cand, rise=SHARE_RISE):
    """(verdict, lines) of a candidate's engine against main's on the same lists (both runs of
    tools/check-components.py --filter-lists, the same day). "fail": the candidate's engine does not
    load or build from them, refuses or fails on a list main's engine reads, leaves a list's unread
    share higher by more than `rise`, or does not apply a rule main applies (rules_lost: what I.K.E.'s
    own rewriting drops counts, which the engine's share never saw; 2026-12-22, docs/automat/JAMS.md
    104); "unverified": a list could not be downloaded in either run or compared rule by rule (not
    verified today, tried again), or there were no lists (nothing compared is never passed); else
    "pass". A list its host no longer publishes in both runs (gone) is said and holds nothing
    (2026-12-07: until then a list removed upstream left every engine update "not verified" for ever)."""
    lines, verdict = [], "pass"
    b_eng, c_eng = (base or {}).get("engine") or {}, (cand or {}).get("engine") or {}
    if b_eng.get("built") and not c_eng.get("built"):
        verdict = "fail"
        lines.append("the candidate's engine does not load or build from today's lists: %s"
                     % (c_eng.get("error") or "?"))
    b_rows = {r.get("url"): r for r in (base or {}).get("lists") or ()}
    c_rows = (cand or {}).get("lists") or []
    removed = [r for r in c_rows if gone(r) and gone(b_rows.get(r.get("url")) or {})]
    lines += ["%s: no longer published by its host (%s): not compared, it holds nothing" % (
        r.get("name", "?"), r["error"][:120]) for r in removed]
    c_rows = [r for r in c_rows if r not in removed]
    if not c_rows:
        return "unverified", ["no lists were checked"]
    refused_b = {f.split(":", 1)[0] for f in (base or {}).get("findings") or () if "the engine refused" in f}
    unverified, unpaired = [], []
    for row in c_rows:
        b = b_rows.get(row.get("url"))
        name = row.get("name", "?")
        if b is None or "unreachable" in (row.get("state"), b.get("state")):
            unverified.append(name)
            continue
        if row.get("error", "").startswith("parse report") and not b.get("error", "").startswith("parse report"):
            verdict = "fail"
            lines.append("%s: the candidate's engine fails while reading it (%s)" % (name, row["error"][:160]))
        share_b, share_c, said = b.get("unread_share"), row.get("unread_share"), []
        if isinstance(share_b, (int, float)) and isinstance(share_c, (int, float)) and share_c > share_b + rise:
            verdict = "fail"
            said.append("unread %.1f%% with the candidate's engine, %.1f%% with main's" % (share_c * 100, share_b * 100))
        elif isinstance(share_c, (int, float)) and isinstance(share_b, (int, float)):
            said.append("unread %.1f%% (main's engine %.1f%%)" % (share_c * 100, share_b * 100))
        lost = rules_lost(b, row)
        if lost is None:
            unpaired.append(name)
        elif lost:
            verdict = "fail"
            said.append("%d rule(s) main applies are not applied here (dropped by I.K.E.'s rewriting or not read by "
                        "this engine): %s" % (len(lost), "; ".join(lost[:LOST_SHOWN])))
        else:
            said.append("every rule main applies is applied here (not applied here: %d; on main: %d)" % (
                len(row["not_applied"]), len(b["not_applied"])))
        lines += ["%s: %s" % (name, "; ".join(said))] if said else []
    for f in (cand or {}).get("findings") or ():
        if "the engine refused" in f and f.split(":", 1)[0] not in refused_b:
            verdict = "fail"
            lines.append(f[:200])
    if (unverified or unpaired) and verdict == "pass":
        verdict = "unverified"
    if unverified:
        lines.append("not downloaded today, so not compared: %s" % ", ".join(unverified[:12]))
    if unpaired:
        lines.append("not compared rule by rule (the list changed between the two readings, or I.K.E.'s rewriting "
                     "could not be loaded): %s" % ", ".join(unpaired[:12]))
    return verdict, lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("compare")
    k.add_argument("--base", required=True)
    k.add_argument("--candidate", required=True)
    k.add_argument("--markdown")
    c = sub.add_parser("classify")
    c.add_argument("--lists", required=True)
    c.add_argument("--json")
    c.add_argument("--markdown")
    c.add_argument("--baseline")
    a = ap.parse_args(argv)
    if a.cmd == "compare":
        def read(path):
            try:
                return json.loads(Path(path).read_text("utf-8"))
            except (OSError, ValueError):
                return {}
        verdict, lines = compare(read(a.base), read(a.candidate))
        if a.markdown:
            text = ["### The default filter lists in this commit's engine (against main's)", "",
                    "**%s**" % {"pass": "passed: no list is read worse than with main's engine, and every rule main "
                                        "applies is applied here",
                                "fail": "failed: this commit reads or applies today's lists worse than main",
                                "unverified": "not verified"}[verdict], ""] + ["- " + x for x in lines]
            Path(a.markdown).write_text("\n".join(text) + "\n", "utf-8")
        print(verdict)
        return 0
    info = json.loads(Path(a.lists).read_text("utf-8"))
    base = None
    if a.baseline:
        try:
            base = json.loads(Path(a.baseline).read_text("utf-8")).get("lists_baseline")
        except (OSError, ValueError, AttributeError):
            base = None
    result = classify(info, base)
    if a.json:
        Path(a.json).write_text(json.dumps(result, indent=1) + "\n", "utf-8")
    md = markdown(result)
    if a.markdown:
        Path(a.markdown).write_text(md, "utf-8")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
