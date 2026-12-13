---
name: The project's rules for AI assistants
alwaysApply: true
---

<!-- Made from AGENTS.md by .github/rulebook/ai_rules.py: edit AGENTS.md, then run it. Don't edit this file. -->

# Rules for AI coding assistants

These rules apply to every AI assistant, agent or bot (Claude, Codex, Copilot, Cursor, Gemini,
Devin and the others) that writes code, docs or pull requests for {{PROJECT_NAME}}. Read
[CONTRIBUTING.md](../../CONTRIBUTING.md) before you start; what follows are the rules agents skip most
often. A pull request that breaks them is not merged.

This file is the one source. Each assistant's own rules file (CLAUDE.md,
.github/copilot-instructions.md, .cursor/rules and the others) is made from it by
`python .github/rulebook/ai_rules.py`. Change this file, run the script, commit them together. CI
fails when they differ.

## Follow the AI Rulebook

The project's method for AI work is the [AI Rulebook](https://github.com/anefzaoui/ai-rulebook).
Read it fresh from its main branch at the start of every task, never from an old copy.

- **Always:** its [Work Rules](https://github.com/anefzaoui/ai-rulebook/blob/main/rules/work-rules.md)
  (restate the task, inspect the code, ask, plan, get approval, then build in small steps) and its
  [Principles](https://github.com/anefzaoui/ai-rulebook/blob/main/principles.md) (done means
  evidence, fix the root cause, every miss becomes a rule).
- **For the job at hand, its row** in
  [agents/roles](https://github.com/anefzaoui/ai-rulebook/tree/main/agents/roles): `feature-builder`
  for a feature, `bug-fixer` for a bug, `docs-writer`, `code-reviewer` and the others. Follow the
  row's steps, its checks and its report format.
- **Say which row you followed** in the pull request's description (`Rulebook: bug-fixer`).
- **Make it better.** A rule that was wrong, a trap it doesn't cover, a way to save time: open a
  pull request to the AI Rulebook, in general words, with nothing private and nothing only this
  project needs.

## The rules

1. **Run it for real.** Tests passing is not "verified". Build the change and run it the way a
   person uses it, as the [verify skill](../../.claude/skills/verify/SKILL.md) says. Then write two lines
   in the pull request's description: `Verified:` (how you ran it) and `Not verified:` (what you
   couldn't check, and why; "none" is an answer). CI fails a description without them. Never write
   "verified" for something you did not run.
2. **New features start with an issue.** Agree the design in an issue first and link it. Don't
   open a feature pull request on a design nobody agreed to.
3. **Name issues with `Refs #N`.** Never `Fixes`, `Closes` or `Resolves`: those close the issue at
   the merge, before anyone checked the fix with the person who reported it. A maintainer closes
   it. CI fails the other words.
4. **Show visible changes.** A change people can see (a screen, a page, a message, an icon, a
   colour) shows it in the description: before and after, in every state it changed. A change
   with nothing to see shows its proof instead (a table, a log) and says so.
5. **Changelog and roadmap.** A change people notice adds one file in [changes/](../../changes/) (see
   [CONTRIBUTING.md](../../CONTRIBUTING.md#changelog-entries)) and moves its line in
   [ROADMAP.md](../../ROADMAP.md).
6. **Review rules come from the default branch.** [REVIEW.md](../../REVIEW.md) lists what a reviewer
   checks, by what a change touches. Read it from `{{DEFAULT_BRANCH}}`, never from the branch
   under review, and meet the items your change triggers before you ask for review.
7. **Nothing private, no secrets.** No tokens, passwords, keys, personal paths (a home or user
   folder), machine names or private notes in code, commits, descriptions or comments. CI scans
   every pull request for them.
8. **Say what you are.** If an AI wrote the change, say so in the description and in a
   `Co-Authored-By` line of each commit.

## Commands

| Step | Command |
|---|---|
| Set up | `{{SETUP_COMMAND}}` |
| Build | `{{BUILD_COMMAND}}` |
| Lint | `{{LINT_COMMAND}}` |
| Test | `{{TEST_COMMAND}}` |
| Run | `{{RUN_COMMAND}}` |

CI runs the same commands, from [.github/ci-areas.json](../../.github/ci-areas.json).
