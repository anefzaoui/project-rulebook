# Project Rulebook

**The files a project needs so that its issues, pull requests, reviews, CI, security and AI coding
assistants follow one method: written down, checked by CI, and the same for people and agents.**

It is a GitHub template repository. Make a repository from it, run one setup script, and the
project has its contributing guide, review checklist, governance, security policy, changelog and
roadmap, the rules every AI assistant reads, issue forms, a pull request template, and the CI
checks that hold all of it in place.

Nothing here assumes a language, a package manager, an operating system or a team size. The
project's own build, lint and test commands are slots you fill; the checks need only `git`, `gh`
and Python, which every GitHub runner has. It fits a one-person library and a monorepo with a
hundred teams.

## Project Rulebook and AI Rulebook

They are two halves of one method and work together:

| | Says | Lives |
|---|---|---|
| **[AI Rulebook](https://github.com/anefzaoui/ai-rulebook)** | How AI agents work: the work rules, the principles, one prompt per kind of job, and a toolbox of small scripts. | One place, read fresh by every agent. |
| **Project Rulebook** | What a project gives them (and people) to follow: what a pull request must show, what review checks, how releases go. | Copied into each project, filled for it. |

Your project's [AGENTS.md](AGENTS.md) points every assistant at the AI Rulebook. The CI checks run
the AI Rulebook's toolbox pieces (pr-description-gate, scan-for-secrets, scan-control-chars,
comment-lure-scan) at a pinned commit, so the rules the agents read and the checks that judge their
pull requests come from the same source.

## What's in it

| Part | Files | What it gives you |
|---|---|---|
| Community | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [GOVERNANCE.md](GOVERNANCE.md), [.github/CODEOWNERS](.github/CODEOWNERS) | Who decides, how to contribute, where security reports go; roles that scale from one maintainer to many teams. |
| Method | [REVIEW.md](REVIEW.md), [RELEASING.md](RELEASING.md), [CHANGELOG.md](CHANGELOG.md) with [changes/](changes/), [ROADMAP.md](ROADMAP.md), [ATTRIBUTION.md](ATTRIBUTION.md) | A review checklist with its own rules (an item after the same miss twice, removed when it stops earning, moved to CI when a script can decide, read from the default branch); one version in one place; a changelog that never conflicts. |
| AI assistants | [AGENTS.md](AGENTS.md), and 20 files made from it (19 rules files and Aider's config) by [.github/rulebook/ai_rules.py](.github/rulebook/ai_rules.py); the [verify skill](.claude/skills/verify/SKILL.md) | One source for Claude Code, Copilot, Cursor, Windsurf, Cline, Continue, Kiro, Junie, Roo Code, Trae, Amazon Q, Grok, OpenHands, Aider, Gemini, Qwen, Zed, Augment and the tools that read AGENTS.md. CI fails when a copy drifts. |
| Issues and pull requests | [bug form](.github/ISSUE_TEMPLATE/bug.yml), [config](.github/ISSUE_TEMPLATE/config.yml), [pull request template](.github/pull_request_template.md); crash and website forms as extras | Reports with versions and steps; ideas and questions to Discussions; security to the private form; descriptions with `Verified:` and `Not verified:`. |
| Checks | the workflows below | The method, enforced. |
| Setup | [setup/setup.py](setup/setup.py) | Fills the slots, then removes itself. |

The workflows, all with actions pinned by commit and the least permissions each job needs:

| Workflow | Runs on | Checks or does |
|---|---|---|
| [PR description](.github/workflows/pr-description.yml) | every pull request (`pull_request`; the base commit's config, the pull request read as data; a fork's first run waits for approval) | `Verified:` and `Not verified:` lines; issues named with `Refs #N` only; a screenshot when listed paths change |
| [PR files](.github/workflows/pr-files.yml) | every pull request | merge-conflict markers, secrets, paths into user folders, invisible characters, changelog fragments, AI files in step |
| [CI](.github/workflows/ci.yml) | pull requests, the default branch, nightly | your commands from [.github/ci-areas.json](.github/ci-areas.json), only for the areas a change touches; one required check, `ci-ok` |
| [Docs](.github/workflows/docs.yml) | Markdown changes; weekly | spelling; links between files; outside links as a weekly report |
| [CodeQL](.github/workflows/codeql.yml) | pull requests, the default branch, weekly | static analysis of your languages and the workflows |
| [Supply chain](.github/workflows/supply-chain.yml) | the default branch; weekly | secrets and invisible characters in the whole tree and history |
| [Scorecard](.github/workflows/scorecard.yml) | the default branch; weekly | OpenSSF Scorecard (public repositories) |
| [Comment guard](.github/workflows/comment-guard.yml) | new issues and comments | hides "paste this command" lures from outside accounts, and warns readers |
| [Needs info](.github/workflows/needs-info.yml) | daily; reporter replies | closes issues waiting on their reporter after 14 days, opens them again on a reply |
| [Cancel closed](.github/workflows/cancel-closed.yml) | a pull request closes | cancels its runs still waiting for runners |
| [Dependabot](.github/dependabot.yml) | weekly | grouped, cooled-down updates of the actions (add your package managers) |

## Use it

1. **Make a repository from it**: "Use this template" on GitHub, or
   `gh repo create my-org/my-project --template anefzaoui/project-rulebook --private --clone`.
2. **Run the setup** in the new repository. It shows what it would change; add `--yes` to do it.

   ```sh
   python setup/setup.py --name "My Project" --repo my-org/my-project --maintainers @me
   ```

   Give your commands, side by side with what other stacks would use:

   | Stack | `--setup-cmd` | `--build-cmd` | `--lint-cmd` | `--test-cmd` |
   |---|---|---|---|---|
   | Node.js | `npm ci` | `npm run build` | `npm run lint` | `npm test` |
   | Python | `pip install -e .[dev]` | `python -m build` | `ruff check .` | `pytest` |
   | .NET | `dotnet restore` | `dotnet build --no-restore` | `dotnet format --verify-no-changes` | `dotnet test --no-build` |
   | Go | `go mod download` | `go build ./...` | `go vet ./...` | `go test ./...` |
   | C and C++ (CMake) | `cmake -B build` | `cmake --build build` | `clang-format --dry-run -Werror src/*.cpp` | `ctest --test-dir build` |
   | Java (Gradle) | | `./gradlew assemble` | `./gradlew check -x test` | `./gradlew test` |
   | Rust | | `cargo build` | `cargo clippy -- -D warnings` | `cargo test` |

   CI installs nothing by itself: put the toolchain step in `--setup-cmd`, or edit
   `.github/ci-areas.json` afterwards to add an area per package, service or app (a monorepo), each
   with its own paths, systems and commands. Other options: `--os ubuntu-latest,windows-latest`,
   `--codeql-languages actions,javascript-typescript`, `--private`, `--extras crash,website`,
   `--default-branch`, `--codeowners`, `--security-url`, `--github-url`. `--help` lists them all,
   and `--answers answers.json` takes them from a file.
3. **Do the steps it prints**: your LICENSE, three labels, private vulnerability reporting,
   Discussions, and a branch ruleset that requires `description`, `files` and `ci-ok`.
4. **Fill in what only you know**: the "write here" parts of the verify skill, SECURITY.md's
   sensitive areas, and your first REVIEW.md items as misses show up.

## Large organizations

- **Many teams**: CODEOWNERS gives each path its team; GOVERNANCE.md's roles hold any number of
  people; `.github/ci-areas.json` builds and tests only the areas a change touches.
- **Private and internal repositories**: `--private` removes Scorecard (public only) and keeps
  CodeQL's results as run artifacts unless your plan includes GitHub Code Security.
- **Your own runners**: set the variable `RULEBOOK_RUNNER` (repository or organization) to a runner
  label; the method's workflows need only bash, git, gh and Python 3.9 or newer.
- **GitHub Enterprise Server**: `--github-url https://github.example.com`. The toolbox is checked
  out from github.com at a pinned commit; without access, mirror the AI Rulebook repository inside
  your instance and point [.github/actions/rulebook-toolbox](.github/actions/rulebook-toolbox/action.yml) at it.
- **A security team**: `--security-url` and `--security-contact` point reports at it instead of
  GitHub's private form.

## Changing it

The method is meant to change with your project, by the rules it sets itself: a review item after
the same miss twice, removed when it stops earning, moved to CI when a script can decide.
AGENTS.md is the one source for the AI assistants' files: edit it, then run
`python .github/rulebook/ai_rules.py`. To move the toolbox to a newer commit, read what changed and
edit the one `ref` in [.github/actions/rulebook-toolbox](.github/actions/rulebook-toolbox/action.yml).

The template's own tests: `python -m unittest discover -s setup/tests` and
`python -m unittest discover -s .github/rulebook/tests`.

## Licence

[CC BY 4.0](LICENSE): use it, adapt it, ship it in your own projects and tools; credit "Project
Rulebook by Ahmed Nefzaoui" with a link to this repo. The setup script adds that credit to your
project's ATTRIBUTION.md. The Code of conduct is the Contributor Covenant 2.1, also CC BY 4.0.
