---
name: verify
description: How to verify a change to {{PROJECT_NAME}} for real before it is called done or merged - isolation, the cheap checks, running the real thing the way a user does, evidence, the Verified and Not verified lines, and cleaning up. Use before every commit you call finished, before opening or merging a pull request, and in every agent brief ("follow the verify skill").
---

# Verify a change to {{PROJECT_NAME}}

Unit tests aren't proof that a change works. A change is verified when it ran the way a user runs
it, on the systems it touches, and the evidence (numbers, logs, screenshots) is written in the
pull request. Check what the change touches against [REVIEW.md](../../../REVIEW.md), read from the
default branch.

This file is a skeleton: each section says what belongs in it. Fill it with this project's real
commands as you learn them, and add a step every time a check was missing (a miss becomes a rule).
Any AI assistant can follow it; it is plain Markdown.

## 0. Isolation first

- Work in your own branch and your own checkout (`git worktree add <dir> -b <branch>
  origin/{{DEFAULT_BRANCH}}`), never in one someone else is using. Never `git stash`: the stash list
  is shared by every worktree of the repository.
- A test run gets its own data: its own folders, its own database or account, its own settings.
  Never run tests against a real user's data, an installed copy or a shared folder.
- Code from outside contributors runs only in CI or on an isolated test machine, never on a
  maintainer's own computer.
- Test servers listen on `127.0.0.1` only, never on `0.0.0.0` or a network address.
- Write here what isolation means for this project (an environment variable for the data folder,
  a test account, a container).

## 1. Cheap checks (before any push)

The project's own commands, the same ones CI runs ([.github/ci-areas.json](../../../.github/ci-areas.json)):

```text
{{LINT_COMMAND}}
{{TEST_COMMAND}}
```

And the checks CI runs on every pull request, before it does:

```text
python .github/rulebook/ai_rules.py --check       # the AI assistants' files match AGENTS.md
```

AI Rulebook's [pre-push recipe](https://github.com/anefzaoui/ai-rulebook/blob/main/toolbox/recipes/pre-push.md)
scans what the branch adds for secrets and invisible characters, as the PR files check will.

A test that fails now and then is a bug: never rerun it until it passes, never add a sleep or skip
it. Find why, or delete it and say why in the pull request.

## 2. Run it for real

Run it: `{{RUN_COMMAND}}`

Write here, for each kind of change, how to run the real thing: the app on each system it
supports, the service against a local database, the library from a small program that uses it,
the website in a real browser, the command line with real arguments. Name what to look at and what
counts as working. Keep one subsection per kind; add one when a change needed a way nobody wrote
down yet.

## 3. Evidence

Every visible change: before and after, each changed state. A change with nothing to see shows
its proof (a table of results, a log excerpt) and says so. Recount every number before you publish
it. Nothing private in a picture or a log: no names, paths, tokens or other people's data.

## 4. Say what was and wasn't verified

The pull request's description has two lines:

```text
Verified: <how: which system, which commands, what you saw>
Not verified: <what wasn't checked, and why> (or "none")
```

Issues are named with `Refs #N`, never a closing word: the maintainer closes the issue after the
merge, once the fix is confirmed.

## 5. Three strikes

If the same check fails three rounds in a row, stop: report what you tried, what you saw and what
you think is wrong, and ask. No fourth blind attempt.

## 6. Clean up

Quit every program you started with its own exit command, stop test servers, close windows you
opened, release any lock you took, and delete what you created, by its full path. Say what you
left behind and why.
