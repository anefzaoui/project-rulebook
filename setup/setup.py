"""Fill Project Rulebook's placeholders for one project, then remove the template's own files.

Run it once, from a fresh repository made with "Use this template":

    python setup/setup.py --name "Acme Billing" --repo acme/billing --maintainers @alice,@bob \\
        --build-cmd "npm run build" --test-cmd "npm test"

Without --yes it only shows what it would do (a dry run). Missing required answers are asked for
when it runs in a terminal; elsewhere they are an error. --answers FILE takes them from a JSON file
whose keys are the long option names (name, repo, maintainers, build-cmd ...).

What it does with --yes:
  * fills every {{SLOT}} in the repository's text files (and refuses if one has no value);
  * writes the commands and systems into .github/ci-areas.json, the languages into codeql.yml;
  * for a private or internal repository (--private): removes the Scorecard workflow (public
    repositories only) and keeps CodeQL's results as artifacts instead of uploading them;
  * moves the optional issue forms you chose (--extras crash,website) into .github/ISSUE_TEMPLATE;
  * replaces this template's README.md with the project's, removes the template's LICENSE (add your
    project's own; ATTRIBUTION.md credits Project Rulebook under CC BY 4.0);
  * writes the AI assistants' files from the filled AGENTS.md (.github/rulebook/ai_rules.py);
  * deletes setup/ (this script and its tests) and the template's own test workflow.

Standard-library Python 3.9 or newer. Touches only files inside the repository's root.
Exit codes: 0 done (or dry run shown), 1 refused (an unknown or unfilled slot), 2 bad answers.
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

SLOT = re.compile(r"(?<!\$)\{\{([A-Z_]+)\}\}")
TEXT_SUFFIXES = {".md", ".mdc", ".yml", ".yaml", ".json", ".toml", ".txt", ""}
SKIP_DIRS = {".git", "setup", ".rulebook-toolbox", "node_modules"}
CODEQL_LANGUAGES = {"actions", "c-cpp", "csharp", "go", "java-kotlin", "javascript-typescript",
                    "python", "ruby", "rust", "swift"}
EXTRAS = {"crash", "website"}
TEMPLATE_ONLY = [".github/workflows/rulebook-template.yml"]

# Option name, slot it fills (or None), required, help.
OPTIONS = [
    ("name", "PROJECT_NAME", True, "the project's name, as people write it"),
    ("description", "PROJECT_DESCRIPTION", False, "one sentence: what the project is"),
    ("repo", "REPO", True, "OWNER/NAME on GitHub"),
    ("github-url", "GITHUB_URL", False, "the GitHub server (default https://github.com; your GitHub Enterprise address)"),
    ("default-branch", "DEFAULT_BRANCH", False, "the default branch (default main)"),
    ("maintainers", "MAINTAINERS", True, "comma-separated @users or @org/teams"),
    ("codeowners", "CODEOWNERS", False, "comma-separated owners of every path (default: the maintainers)"),
    ("security-url", "SECURITY_URL", False, "where security reports go (default: the repository's private advisory form)"),
    ("security-contact", "SECURITY_CONTACT", False, "how SECURITY.md names it, in Markdown (default: from --security-url)"),
    ("conduct-contact", "CONDUCT_CONTACT", False, "where conduct reports go, in Markdown (default: the security contact)"),
    ("setup-cmd", "SETUP_COMMAND", False, "installs what CI needs before building (toolchain, dependencies)"),
    ("build-cmd", "BUILD_COMMAND", False, "builds the project"),
    ("lint-cmd", "LINT_COMMAND", False, "checks formatting and lints"),
    ("test-cmd", "TEST_COMMAND", False, "runs the tests"),
    ("run-cmd", "RUN_COMMAND", False, "starts the program the way a user does"),
    ("os", None, False, "comma-separated runner labels CI builds on (default ubuntu-latest)"),
    ("codeql-languages", None, False, "comma-separated CodeQL languages (default actions)"),
    ("extras", None, False, "optional issue forms: crash, website (comma-separated)"),
]
NONE_YET = "none yet"


class Refused(Exception):
    """The repository doesn't allow a safe run (exit 1); nothing was written."""


class BadAnswer(Refused):
    """An answer is missing or malformed (exit 2); nothing was written."""


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog=__doc__.split("\n\n", 1)[1])
    for option, _slot, _required, text in OPTIONS:
        parser.add_argument(f"--{option}", help=text)
    parser.add_argument("--private", action="store_true", help="the repository is private or internal")
    parser.add_argument("--answers", metavar="FILE", help="answers as JSON, keys as the option names")
    parser.add_argument("--yes", action="store_true", help="do it (without it: a dry run)")
    parser.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]),
                        help="the repository's root (default: the folder above setup/)")
    return parser.parse_args(argv)


def gather(args, ask):
    """Every answer by option name: the command line first, then --answers, then a question."""
    answers = {}
    if args.answers:
        with open(args.answers, encoding="utf-8") as handle:
            answers = {str(k): v for k, v in json.load(handle).items()}
        if "private" in answers:
            args.private = args.private or bool(answers.pop("private"))
    for option, _slot, required, text in OPTIONS:
        value = getattr(args, option.replace("-", "_"))
        if value is not None:
            answers[option] = value
        value = answers.get(option)
        if (value is None or str(value).strip() == "") and required:
            try:
                answers[option] = ask(f"{text}: ") if ask else ""
            except EOFError:  # no one to answer (Windows reports NUL as a terminal)
                answers[option] = ""
            if not answers[option].strip():
                raise BadAnswer(f"--{option} is required ({text}).")
        if isinstance(answers.get(option), str):
            answers[option] = answers[option].strip()
    return answers


def split_list(value):
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def slot_values(answers):
    """The text each {{SLOT}} becomes, checked."""
    repo = answers["repo"]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/[A-Za-z0-9._-]+", repo or ""):
        raise BadAnswer(f'--repo must be OWNER/NAME, not "{repo}".')
    github = (answers.get("github-url") or "https://github.com").rstrip("/")
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?(/[A-Za-z0-9._~-]+)*", github):
        raise BadAnswer(f'--github-url must be an https:// address, not "{github}".')
    branch = answers.get("default-branch") or "main"
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", branch) or ".." in branch:
        raise BadAnswer(f'--default-branch "{branch}" is not a branch name.')
    maintainers = split_list(answers["maintainers"])
    owners = split_list(answers.get("codeowners")) or maintainers
    for who in maintainers + owners:
        if not re.fullmatch(r"@[A-Za-z0-9-]+(/[A-Za-z0-9._-]+)?", who):
            raise BadAnswer(f'"{who}" is not a GitHub @user or @org/team.')
    if not maintainers:
        raise BadAnswer("--maintainers needs at least one @user or @org/team.")
    security_url = answers.get("security-url") or f"{github}/{repo}/security/advisories/new"
    security = answers.get("security-contact") or f"the private [Report a vulnerability]({security_url}) form"
    conduct = answers.get("conduct-contact") or f"{security} (say that it is a conduct report)"
    values = {
        "PROJECT_NAME": answers["name"],
        "PROJECT_DESCRIPTION": answers.get("description") or f"{answers['name']}.",
        "REPO": repo,
        "GITHUB_URL": github,
        "DEFAULT_BRANCH": branch,
        "MAINTAINERS": ", ".join(maintainers),
        "CODEOWNERS": " ".join(owners),
        "SECURITY_URL": security_url,
        "SECURITY_CONTACT": security,
        "CONDUCT_CONTACT": conduct,
    }
    for option, slot, _required, _text in OPTIONS:
        if slot and slot.endswith("_COMMAND"):
            values[slot] = answers.get(option) or NONE_YET
    for slot, value in values.items():
        if "\n" in str(value) or "{{" in str(value):
            raise BadAnswer(f"the value for {slot} can't hold a line break or '{{{{'.")
    return values


def text_files(root):
    """Every text file the setup may fill, as paths relative to the root."""
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_dir() or rel.parts[0] in SKIP_DIRS or any(p in SKIP_DIRS for p in rel.parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name.startswith("."):
            try:
                path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            yield rel


def inside(root, path):
    """The resolved path, refused if it is outside the root."""
    full = (root / path).resolve()
    if full != root and root not in full.parents:
        raise BadAnswer(f"{path} is outside the repository; nothing written.")
    return full


def plan(root, answers, private):
    """Every change, as (what, relative path, new text or None to delete). Nothing is written."""
    values = slot_values(answers)
    runners = split_list(answers.get("os")) or ["ubuntu-latest"]
    languages = split_list(answers.get("codeql-languages")) or ["actions"]
    unknown = [lang for lang in languages if lang not in CODEQL_LANGUAGES]
    if unknown:
        raise BadAnswer(f"unknown CodeQL language(s): {', '.join(unknown)}; known: {', '.join(sorted(CODEQL_LANGUAGES))}.")
    extras = split_list(answers.get("extras"))
    if any(e not in EXTRAS for e in extras):
        raise BadAnswer(f"--extras takes {', '.join(sorted(EXTRAS))}, not {answers.get('extras')}.")

    changes, missing = [], set()
    project_readme = root / "setup" / "README.project.md"
    sources = {rel: (root / rel).read_text(encoding="utf-8") for rel in text_files(root)}
    sources[pathlib.Path("README.md")] = project_readme.read_text(encoding="utf-8")
    for extra in extras:
        sources[pathlib.Path(".github/ISSUE_TEMPLATE") / f"{extra}.yml"] = \
            (root / "setup" / "extras" / f"{extra}.yml").read_text(encoding="utf-8")
    for rel in TEMPLATE_ONLY + ["LICENSE"] + ([".github/workflows/scorecard.yml"] if private else []):
        sources.pop(pathlib.Path(rel), None)
        if (root / rel).exists():
            changes.append(("delete", pathlib.Path(rel), None))

    for rel, text in sources.items():
        new = SLOT.sub(lambda m: values.get(m.group(1), m.group(0)), text)
        missing |= {(m.group(1), str(rel)) for m in SLOT.finditer(new)}
        posix = rel.as_posix()
        if posix.startswith(".github/workflows/") and values["DEFAULT_BRANCH"] != "main":
            new = new.replace("branches: [main]", f"branches: [{values['DEFAULT_BRANCH']}]")
        if posix == ".github/workflows/codeql.yml":
            new = re.sub(r'language: \[.*\] # rulebook-setup: codeql-languages',
                         f"language: {json.dumps(languages)} # rulebook-setup: codeql-languages", new)
            if private:
                new = new.replace("upload: always # rulebook-setup: codeql-upload",
                                  "upload: never # rulebook-setup: codeql-upload")
        if posix == ".github/ci-areas.json":
            config = json.loads(new)
            area = config["areas"][0]
            area["os"] = runners
            for option, key in (("setup-cmd", "setup"), ("build-cmd", "build"),
                                ("lint-cmd", "lint"), ("test-cmd", "test")):
                if answers.get(option):
                    area[key] = answers[option]
            new = json.dumps(config, indent=2) + "\n"
        if new != text or not (root / rel).exists():
            changes.append(("write", rel, new))
    if missing:
        listed = "; ".join(f"{slot} in {where}" for slot, where in sorted(missing))
        raise Refused(f"no value for: {listed}. Add an option for it, or remove the slot.")
    changes.append(("delete", pathlib.Path("setup"), None))
    return changes


def apply(root, changes):
    for action, rel, text in changes:
        target = inside(root, rel)
        if action == "write":
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        elif target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
    generator = root / ".github" / "rulebook" / "ai_rules.py"
    done = subprocess.run([sys.executable, "-I", str(generator), "--root", str(root)],
                          capture_output=True, text=True)
    print(done.stdout.strip() or done.stderr.strip())
    if done.returncode != 0:
        raise Refused("the AI rules generator failed; run python .github/rulebook/ai_rules.py to see why.")


NEXT_STEPS = """
Next steps (in the repository's settings, or with gh):
  1. Add your project's LICENSE file.
  2. Labels the workflows use:
       gh label create "needs info" --color FBCA04 --description "Waiting for details from the reporter"
       gh label create "unsafe comment hidden" --color B60205 --description "A comment was hidden by the comment guard"
       gh label create dependencies --color 0366D6 --description "Dependency updates"
  3. Security: turn on private vulnerability reporting (Settings, Advanced Security), or point
     SECURITY.md at your security team.
  4. Discussions on, with the "Ideas" and "Q&A" categories (or change .github/ISSUE_TEMPLATE/config.yml).
  5. A branch ruleset on the default branch: require a pull request, and the checks
     "description", "files" and "ci-ok"; squash merging only.
  6. Self-hosted or larger runners for the method's workflows: set the repository or organization
     variable RULEBOOK_RUNNER to the runner label.
  7. Commit everything: git add -A && git commit -m "Set up Project Rulebook"
"""


def main(argv=None):
    args = parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    if not (root / "AGENTS.md").is_file() or not (root / "setup" / "README.project.md").is_file():
        print(f"{root} doesn't look like a fresh Project Rulebook copy (AGENTS.md or setup/ is missing).",
              file=sys.stderr)
        return 2
    ask = (lambda prompt: input(prompt)) if sys.stdin.isatty() and not args.answers else None
    try:
        answers = gather(args, ask)
        changes = plan(root, answers, args.private)
    except Refused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2 if isinstance(error, BadAnswer) else 1
    except (OSError, ValueError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    for action, rel, _text in changes:
        print(f"{'would ' if not args.yes else ''}{action} {rel.as_posix()}")
    if not args.yes:
        print("Dry run: nothing changed. Run again with --yes to do it.")
        return 0
    try:
        apply(root, changes)
    except Refused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    print(f"Set up {answers['name']}.")
    print(NEXT_STEPS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
