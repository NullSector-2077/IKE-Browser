#!/usr/bin/env python3
"""AUTOMAT steps aside while a release is tested (the owner's rule of 2026-11-29: "AUTOMAT's work starts
only when no new version is being tested", so a release round has every machine and nothing queues).

A release round is running when an open pull request to main that is not a draft and not AUTOMAT's own
(its branch not automation/*) carries another version than main (ike/__init__.py), or main's own not published
yet (when AUTOMAT raised it first) with that version in its title, as every release's pull request has it
("1.2.1: ..."), and a workflow of its round
(Tests, Arch Linux, Security) is running or queued on its head. `wait` waits, a minute at a time, until no release round is running (at
most --minutes), then returns 0 either way: AUTOMAT is delayed, never stopped. Any error of the API counts
as no release round (AUTOMAT goes on as before).

Usage: release-round.py check|wait --repo OWNER/NAME [--minutes 90]
"""
import argparse
import base64
import importlib.util
import re
import sys
import time
from pathlib import Path

VERSION = re.compile(r'^__version__ = "([0-9.]+)"$', re.M)
TITLE_VERSION = re.compile(r"^(?:I\.K\.E\. )?v?([0-9]+\.[0-9]+\.[0-9]+)\b")   # "1.2.1: ...", "I.K.E. 1.1.43: ..."
OWN = "automation/"
ROUND = ("Tests", "Arch Linux", "Security")       # the workflows of a release's whole round


def _same_tree():
    """tools/same-tree.py, beside this file (main's own copy in the workflows): its gh_api is this tool's too."""
    spec = importlib.util.spec_from_file_location("same_tree", Path(__file__).resolve().parent / "same-tree.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gh_api = _same_tree().gh_api


def version_at(repo, ref, api=gh_api):
    data = api("repos/%s/contents/ike/__init__.py?ref=%s" % (repo, ref)) or {}
    m = VERSION.search(base64.b64decode(data.get("content") or "").decode("utf-8", "replace"))
    return m.group(1) if m else ""


def published(repo, api=gh_api):
    """The version of the last release published on GitHub ("1.1.35" of the tag v1.1.35), or ""."""
    try:
        tag = str((api("repos/%s/releases/latest" % repo) or {}).get("tag_name") or "")
    except Exception:
        return ""
    return tag[1:] if tag.startswith("v") else tag


def _names(pr, version):
    """Whether the pull request's title names this version: with main's version not published yet, every other
    pull request carries it too, and only the release's own is its round (2026-12-19, JAMS.md 31)."""
    m = TITLE_VERSION.match(str(pr.get("title") or ""))
    return bool(m) and m.group(1) == version


def release_rounds(repo, api=gh_api):
    """[(number, version)] of the release pull requests whose Tests are running now."""
    main = version_at(repo, "main", api)
    # 2026-11-30: AUTOMAT itself raised main to 1.1.36 with three real updates, and the release's own pull request
    # (#282) then carried main's version: a version not published yet counts too
    last = published(repo, api)
    found = []
    for pr in api("repos/%s/pulls?state=open&base=main&per_page=100" % repo) or []:
        head = pr.get("head") or {}
        if pr.get("draft") or str(head.get("ref", "")).startswith(OWN) or not head.get("sha"):
            continue
        version = version_at(repo, head["sha"], api)
        if not version or (version == main and (not last or version == last or not _names(pr, version))):
            continue
        # any workflow of its round, not only Tests: Arch Linux often ends last (the audit of 2026-11-29, C)
        runs = (api("repos/%s/actions/runs?head_sha=%s&per_page=50" % (repo, head["sha"]))
                or {}).get("workflow_runs") or []
        if any(r.get("name") in ROUND and r.get("status") in ("queued", "in_progress", "waiting", "pending",
                                                               "requested") for r in runs):
            found.append((pr.get("number"), version))
    return found


def main(argv=None, api=gh_api, sleep=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("action", choices=("check", "wait"))
    ap.add_argument("--repo", required=True)
    ap.add_argument("--minutes", type=int, default=90)
    a = ap.parse_args(argv)
    for minute in range(max(1, a.minutes) + 1):
        try:
            busy = release_rounds(a.repo, api)
        except Exception as e:               # a doubt never stops AUTOMAT
            print("::notice::release rounds not read (%s): AUTOMAT goes on" % str(e)[:200])
            return 0
        if not busy:
            print("no release round running" + (" (after %d min)" % minute if minute else ""))
            return 0
        names = ", ".join("#%s (%s)" % b for b in busy)
        if a.action == "check":
            print("a release round is running: %s" % names)
            return 0
        if minute == a.minutes:
            print("::notice::a release round still runs after %d min (%s): AUTOMAT goes on" % (minute, names))
            return 0
        print("a release round is running (%s): AUTOMAT waits, minute %d" % (names, minute + 1), flush=True)
        sleep(60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
