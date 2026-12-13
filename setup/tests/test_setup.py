"""Tests for setup/setup.py, each on a fresh copy of the template in a temporary folder.

Run from the repository's root: python -m unittest discover -s setup/tests
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TEMPLATE = pathlib.Path(__file__).resolve().parents[2]
SLOT = re.compile(r"(?<!\$)\{\{[A-Z_]+\}\}")
BASE = ["--name", "Acme Billing", "--repo", "acme/billing", "--maintainers", "@alice,@acme/core"]


def copy_template(dest):
    shutil.copytree(TEMPLATE, dest, ignore=shutil.ignore_patterns(".git", "__pycache__", ".rulebook-toolbox"))


class SetupScript(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name) / "repo"
        copy_template(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_setup(self, *args):
        done = subprocess.run([sys.executable, "-I", str(self.root / "setup" / "setup.py"), *args],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return done.returncode, done.stdout + done.stderr

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file()}

    def test_dry_run_changes_nothing(self):
        before = self.snapshot()
        code, out = self.run_setup(*BASE)
        self.assertEqual(code, 0, out)
        self.assertIn("Dry run: nothing changed", out)
        self.assertIn("would delete setup", out)
        self.assertEqual(self.snapshot(), before)

    def test_full_run_fills_every_slot_and_removes_itself(self):
        code, out = self.run_setup(*BASE, "--build-cmd", "npm run build", "--test-cmd", "npm test", "--yes")
        self.assertEqual(code, 0, out)
        left = []
        for path in self.root.rglob("*"):
            if path.is_file():
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                left += [f"{path.relative_to(self.root)}: {m.group(0)}" for m in SLOT.finditer(text)]
        self.assertEqual(left, [])
        self.assertFalse((self.root / "setup").exists())
        self.assertFalse((self.root / "LICENSE").exists())
        self.assertFalse((self.root / ".github/workflows/rulebook-template.yml").exists())
        self.assertTrue(self.read("README.md").startswith("# Acme Billing\n"))
        self.assertIn("@alice, @acme/core", self.read("GOVERNANCE.md"))
        self.assertIn("* @alice @acme/core", self.read(".github/CODEOWNERS"))
        self.assertIn("| Build | `npm run build` |", self.read("AGENTS.md"))
        self.assertIn("| Lint | `none yet` |", self.read("AGENTS.md"))
        self.assertIn("https://github.com/acme/billing/security/advisories/new", self.read("SECURITY.md"))
        self.assertIn("conduct report", self.read("CODE_OF_CONDUCT.md"))

    def test_ci_areas_get_the_commands_and_systems(self):
        code, out = self.run_setup(*BASE, "--build-cmd", "dotnet build", "--test-cmd", "dotnet test",
                                   "--os", "ubuntu-latest, windows-latest", "--yes")
        self.assertEqual(code, 0, out)
        area = json.loads(self.read(".github/ci-areas.json"))["areas"][0]
        self.assertEqual(area["build"], "dotnet build")
        self.assertEqual(area["test"], "dotnet test")
        self.assertEqual(area["os"], ["ubuntu-latest", "windows-latest"])
        self.assertIn("No lint command yet", area["lint"])

    def test_ai_files_are_regenerated_from_the_filled_agents_md(self):
        code, out = self.run_setup(*BASE, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("Acme Billing", self.read("CLAUDE.md"))
        self.assertIn("Acme Billing", self.read(".cursor/rules/project.mdc"))
        check = subprocess.run([sys.executable, "-I", str(self.root / ".github/rulebook/ai_rules.py"), "--check"],
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_private_repository(self):
        code, out = self.run_setup(*BASE, "--private", "--codeql-languages", "actions,python", "--yes")
        self.assertEqual(code, 0, out)
        self.assertFalse((self.root / ".github/workflows/scorecard.yml").exists())
        codeql = self.read(".github/workflows/codeql.yml")
        self.assertIn('language: ["actions", "python"] # rulebook-setup: codeql-languages', codeql)
        self.assertIn("upload: never", codeql)

    def test_public_repository_keeps_scorecard_and_uploads(self):
        code, out = self.run_setup(*BASE, "--yes")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / ".github/workflows/scorecard.yml").exists())
        self.assertIn("upload: always", self.read(".github/workflows/codeql.yml"))

    def test_extras_become_issue_forms(self):
        code, out = self.run_setup(*BASE, "--extras", "crash", "--yes")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / ".github/ISSUE_TEMPLATE/crash.yml").exists())
        self.assertFalse((self.root / ".github/ISSUE_TEMPLATE/website.yml").exists())

    def test_enterprise_server_and_branch(self):
        code, out = self.run_setup(*BASE, "--github-url", "https://github.example.com",
                                   "--default-branch", "develop",
                                   "--security-url", "https://security.example.com/report", "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("https://github.example.com/acme/billing/discussions",
                      self.read(".github/ISSUE_TEMPLATE/config.yml"))
        self.assertIn('url: "https://security.example.com/report"', self.read(".github/ISSUE_TEMPLATE/config.yml"))
        self.assertIn("branches: [develop]", self.read(".github/workflows/ci.yml"))
        self.assertNotIn("branches: [main]", self.read(".github/workflows/codeql.yml"))
        self.assertIn("`develop`", self.read("AGENTS.md"))

    def test_answers_file(self):
        answers = self.root.parent / "answers.json"
        answers.write_text(json.dumps({"name": "Gizmo", "repo": "octo/gizmo", "maintainers": "@octo",
                                       "test-cmd": "go test ./...", "private": True}), encoding="utf-8")
        code, out = self.run_setup("--answers", str(answers), "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("go test ./...", self.read(".github/ci-areas.json"))
        self.assertFalse((self.root / ".github/workflows/scorecard.yml").exists())

    def test_bad_answers_are_refused_and_nothing_changes(self):
        before = self.snapshot()
        for args, why in ((["--name", "X", "--repo", "not a repo", "--maintainers", "@a"], "--repo"),
                          (["--name", "X", "--repo", "a/b", "--maintainers", "alice"], "@user"),
                          (["--name", "X", "--repo", "a/b", "--maintainers", "@a", "--github-url", "http://x"], "https"),
                          (["--name", "X", "--repo", "a/b", "--maintainers", "@a", "--codeql-languages", "cobol"], "CodeQL"),
                          (["--repo", "a/b", "--maintainers", "@a"], "--name is required"),
                          (["--name", "X\n# injected", "--repo", "a/b", "--maintainers", "@a"], "line break")):
            code, out = self.run_setup(*args, "--yes")
            self.assertEqual(code, 2, out)
            self.assertIn(why, out)
        self.assertEqual(self.snapshot(), before)

    def test_unknown_slot_is_refused(self):
        (self.root / "docs").mkdir()
        (self.root / "docs/extra.md").write_text("Owner: {{" + "TEAM_LEAD}}\n", encoding="utf-8")
        before = self.snapshot()
        code, out = self.run_setup(*BASE, "--yes")
        self.assertEqual(code, 1, out)
        self.assertIn("TEAM_LEAD", out)
        self.assertEqual(self.snapshot(), before)

    def test_actions_expressions_are_left_alone(self):
        code, out = self.run_setup(*BASE, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("${{ github.token }}", self.read(".github/workflows/pr-description.yml"))

    def test_not_a_template_copy(self):
        shutil.rmtree(self.root / "setup" / "extras")
        (self.root / "AGENTS.md").unlink()
        code, out = self.run_setup(*BASE)
        self.assertEqual(code, 2, out)
        self.assertIn("fresh Project Rulebook copy", out)


if __name__ == "__main__":
    unittest.main()
