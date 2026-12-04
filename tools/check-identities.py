#!/usr/bin/env python3
"""No personal identity in a pull request's commits (1.1.44).

The repository is public and holds no information about its owner (CLAUDE.md,
AGENTS.md). Git writes into every commit the author's and the committer's name
and e-mail address, taken from the computer's own settings: an agent working
with them puts a person's real name and address on GitHub for good.

Reads, on standard input, the JSON list of a pull request's commits as GitHub's
API gives it (``GET /repos/{owner}/{repo}/pulls/{n}/commits``) and fails when
any author or committer uses an address that is not one of the anonymous ones
below. The rule names no address it refuses: it only lists those it accepts.

    gh api "repos/OWNER/REPO/pulls/N/commits?per_page=100" | python3 tools/check-identities.py
"""
import json
import re
import sys

# the addresses that describe no person: GitHub's private addresses (the
# account's own "noreply" one included), its bots, and the agents' own
ANONYMOUS = (
    re.compile(r"[0-9]+\+[A-Za-z0-9-]+(\[bot\])?@users\.noreply\.github\.com"),
    re.compile(r"[A-Za-z0-9-]+(\[bot\])?@users\.noreply\.github\.com"),
    re.compile(r"noreply@github\.com"),
    re.compile(r"noreply@anthropic\.com"),
    re.compile(r"codex@openai\.com"),
)


def anonymous(email):
    return any(pattern.fullmatch((email or "").strip().lower()) for pattern in ANONYMOUS)


def problems(commits):
    found = []
    for commit in commits:
        sha = (commit.get("sha") or "")[:8]
        for role in ("author", "committer"):
            who = (commit.get("commit") or {}).get(role) or {}
            if not anonymous(who.get("email")):
                # the address itself is never printed: the log of a public run is public too
                found.append("%s: the %s's e-mail address is not an anonymous one" % (sha, role))
    return found


def main():
    try:
        commits = json.load(sys.stdin)
    except ValueError as error:
        print("::error::the list of commits cannot be read: %s" % error)
        return 1
    if not isinstance(commits, list):
        print("::error::the list of commits cannot be read")
        return 1
    found = problems(commits)
    for line in found:
        print("::error::%s" % line)
    if found:
        print("Commit again with an anonymous identity, for example "
              "git -c user.name=Codex -c user.email=codex@openai.com commit --amend --reset-author "
              "(AGENTS.md), or with the account's GitHub noreply address.")
        return 1
    print("identities: %d commit(s), every author and committer anonymous" % len(commits))
    return 0


if __name__ == "__main__":
    sys.exit(main())
