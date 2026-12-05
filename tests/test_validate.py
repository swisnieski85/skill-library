"""Tests for scripts/validate.py.

The fake secrets are put together when the tests run, so that this file does not
itself look like it holds secrets.
"""
import importlib.util
import subprocess
import sys
import unittest

from tests.helpers import ROOT, TempFolderTest

SCRIPT = ROOT / "scripts" / "validate.py"
spec = importlib.util.spec_from_file_location("validate", SCRIPT)
validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)

FAKE = {
    "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "AWS key": "AKIA" + "Q" * 16,
    "GitHub token": "ghp_" + "a1" * 18,
    "API key": "sk-" + "b2" * 12,
    "Slack token": "xoxb-" + "1234567890ab",
    "bearer token": "Authorization: " + "Bearer " + "c3" * 12,
    "JSON web token": "eyJ" + "hbGciOiJIUzI1" + "." + "eyJ" + "zdWIiOiIxMjM0",
    "password in a URL": "https://admin:" + "hunter22" + "@db.local/app",
}


def skill_md(name="demo", description="Does a thing."):
    return f"---\nname: {name}\ndescription: {description}\n---\n\n# Demo\n"


class FrontmatterTest(unittest.TestCase):
    def test_plain_quoted_and_block_values(self):
        cases = {
            "---\nname: demo\n---\n": "demo",
            "---\nname: 'demo'\n---\n": "demo",
            '---\nname: "demo"\n---\n': "demo",
            "---\nname: >\n  demo\n---\n": "demo",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(validate.frontmatter_value(text, "name"), expected)

    def test_missing_key_or_frontmatter(self):
        self.assertEqual(validate.frontmatter_value("---\nname: demo\n---\n", "description"), "")
        self.assertEqual(validate.frontmatter_value("name: demo\n", "name"), "")


class CheckSkillTest(TempFolderTest):
    def check(self, text=None, folder="demo"):
        path = self.tmp / folder
        path.mkdir()
        if text is not None:
            (path / "SKILL.md").write_text(text, encoding="utf-8")
        return validate.check_skill(path)

    def test_valid_skill(self):
        self.assertEqual(self.check(skill_md()), [])

    def test_missing_skill_md(self):
        self.assertEqual(self.check(None), ["SKILL.md is missing"])

    def test_missing_name_and_description(self):
        self.assertEqual(self.check("---\ntitle: x\n---\n"), ["SKILL.md has no name", "SKILL.md has no description"])

    def test_name_must_match_folder(self):
        problems = self.check(skill_md(name="other"))
        self.assertEqual(len(problems), 1)
        self.assertIn('does not match the folder "demo"', problems[0])


class FindSecretTest(unittest.TestCase):
    def test_each_pattern_is_found(self):
        for kind, value in FAKE.items():
            with self.subTest(kind=kind):
                self.assertEqual(validate.find_secret(f"value = {value}"), kind)

    def test_assignments_are_found(self):
        lines = [
            'password = "' + "Tr0ub4dor3" + '"',
            '"api_key": "' + "9f8e7d6c5b4a" + '"',
            "export DB_PASSWORD=" + "s3cretvalue",
            "token: " + "abc123def",
        ]
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(validate.find_secret(line), "password or secret")

    def test_ordinary_lines_and_placeholders_are_not_found(self):
        lines = [
            "This skill has no secrets.",
            "password = input('Password: ')",
            'password = "' + "your-password-here" + '"',
            'api_key = "' + "example-key-123" + '"',
            "password = ${DB_PASSWORD}",
            "tokens: 5",
            "max_tokens: 4096",
        ]
        for line in lines:
            with self.subTest(line=line):
                self.assertIsNone(validate.find_secret(line))

    def test_allow_secret_applies_to_its_line_only(self):
        allowed = FAKE["AWS key"] + "  # allow-" + "secret"
        self.assertIsNone(validate.find_secret(allowed))
        self.assertEqual(validate.find_secret(FAKE["AWS key"]), "AWS key")


class MainTest(TempFolderTest):
    def run_validate(self):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.tmp)], capture_output=True, text=True)

    def add_skill(self, text):
        folder = self.tmp / "skills" / "demo"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(text, encoding="utf-8")

    def test_clean_repository_passes(self):
        self.add_skill(skill_md())
        result = self.run_validate()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("1 skill checked", result.stdout)

    def test_problems_fail_without_printing_the_secret(self):
        self.add_skill(skill_md(name="wrong"))
        (self.tmp / "notes.md").write_text("line one\nkey " + FAKE["AWS key"] + "\n", encoding="utf-8")
        result = self.run_validate()
        self.assertEqual(result.returncode, 1)
        self.assertIn('skills/demo: the name "wrong" does not match', result.stdout)
        self.assertIn("notes.md:2: possible AWS key", result.stdout)
        self.assertNotIn(FAKE["AWS key"], result.stdout)

    def test_files_in_git_and_pycache_folders_are_not_checked(self):
        for folder in (".git", "tests/__pycache__"):
            (self.tmp / folder).mkdir(parents=True)
            (self.tmp / folder / "file").write_text(FAKE["AWS key"], encoding="utf-8")
        self.assertEqual(self.run_validate().returncode, 0)
