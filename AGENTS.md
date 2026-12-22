# Instructions for AI agents (Codex and any other)

Read CLAUDE.md first: its rules hold for every agent working on this
repository, not only Claude. Then README.md, ROADMAP.md and CHANGELOG.md.

## Nothing about the owner, ever

The repository is public. No information about the owner goes into it, in any
form: no name, e-mail address, account, computer or component, operating
system set-up, sites visited, habits, skills, place or anything else that
describes the owner as a person. This holds for files, code comments, tests,
commit messages, pull requests, issues and measured results alike. When
unsure, leave it out.

## Clean code

The owner's rule of 2026-12-04, strict, for every change (the full text is in
CLAUDE.md, "Clean code"): one thing in one place, nothing dead left behind,
functions short enough to follow, every module saying what it is for, no
larger rewrite without the owner's word. `tests/test_code_order.py` checks it
on every pull request.
Since 2026-12-06 (the owner): AUTOMAT's code and the browser's alike are
written this way from the first line, by every agent and every AI fix, so that
no tidy round is ever needed again.

## No duplicate tests

The owner's rule of 2026-12-07 (the full text is in CLAUDE.md, "No duplicate
tests"): one test for one thing. Extend the test that already drives a path
instead of adding another, keep it in the module's own test file, make cases
that differ only in their data one parametrized test, and remove an older test
that a new one fully covers, in the same change. Never weaken a test to make it
shorter; AUTOMAT's AIs never remove a test.

## What describes a component is current with it

The owner's order of 2026-12-22 (the full text is in CLAUDE.md, "What
describes a component is current with it"): a version or a number an update
moves is written once, by the tool that moves it. Everything else names the
place where it is pinned, never the number, so that no update leaves a
description behind.

## Speed and memory never block

The owner's order of 2026-12-07 (the full text is in CLAUDE.md, "Speed and
memory never block"): no update is held back because it is slower or heavier.
Write a speed or memory limit with the fixture `slower` (tests/conftest.py): it
is measured and reported, never a failure. Security, privacy, the protections,
compatibility, correct results, crashes, hangs and lost features still block.

## Your git identity

Git writes a name and an e-mail address into every commit, as author and as
committer, and takes them from the computer's own settings, which are the
owner's. Never commit with them: neither the address nor the name. Commit as yourself:

    git -c user.name=Codex -c user.email=codex@openai.com commit ...

or set it once in the working copy before the first commit:

    git config user.name Codex
    git config user.email codex@openai.com

Other agents use their own anonymous address in the same way (for example
`noreply@anthropic.com`), or the account's GitHub `noreply` address. Check
before pushing (`git log --format='%an <%ae> / %cn <%ce>'`): both the author
and the committer of every commit must be anonymous. A commit made with
another identity is fixed with
`git commit --amend --reset-author` (or a rebase for several) before it is
pushed.

Every pull request is checked: "No personal identity in the commits"
(`tools/check-identities.py`, in the job "tests checks") fails when any
author or committer uses an address or a name that is not an anonymous one
(an agent's or service's name, or the account's GitHub name with its own
noreply address), and the pull request cannot be merged.

The same holds for everything else written on GitHub: pull request titles
and texts, issues, comments, review notes, release notes and workflow logs.
If you find something about the owner already there, do not copy it
anywhere: say where it is so that it can be removed.
