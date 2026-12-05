"""Tests for .githooks/pre-commit. They need a POSIX shell, which Git for Windows includes."""
import os
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.helpers import ROOT, TempFolderTest, git, requires_git

HOOK = ROOT / ".githooks" / "pre-commit"


def find_sh():
    sh = shutil.which("sh")
    if sh:
        return sh
    git_exe = shutil.which("git")  # Git for Windows: <git>/cmd/git.exe and <git>/bin/sh.exe
    if git_exe:
        candidate = Path(git_exe).resolve().parent.parent / "bin" / "sh.exe"
        if candidate.is_file():
            return str(candidate)
    return None


SH = find_sh()


@unittest.skipUnless(SH, "no POSIX shell found")
@requires_git
class PreCommitTest(TempFolderTest):
    def setUp(self):
        super().setUp()
        (self.tmp / "scripts").mkdir()
        (self.tmp / ".githooks").mkdir()
        shutil.copy(ROOT / "scripts" / "validate.py", self.tmp / "scripts")
        shutil.copy(HOOK, self.tmp / ".githooks")
        self.skill = self.tmp / "skills" / "demo" / "SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("---\nname: demo\ndescription: Does a thing.\n---\n", encoding="utf-8")
        git(self.tmp, "init")
        git(self.tmp, "add", ".")

    def run_hook(self, env=None):
        return subprocess.run([SH, ".githooks/pre-commit"], cwd=self.tmp, capture_output=True, text=True, env=env)

    def test_clean_staged_files_pass(self):
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unstaged_problem_is_ignored(self):
        self.skill.write_text("---\nname: wrong\ndescription: x\n---\n", encoding="utf-8")
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_staged_problem_fails_even_when_the_working_copy_is_fixed(self):
        self.skill.write_text("---\nname: wrong\ndescription: x\n---\n", encoding="utf-8")
        git(self.tmp, "add", ".")
        self.skill.write_text("---\nname: demo\ndescription: x\n---\n", encoding="utf-8")
        result = self.run_hook()
        self.assertEqual(result.returncode, 1)
        self.assertIn('the name "wrong" does not match', result.stdout)
        self.assertIn("Commit stopped", result.stderr)

    def test_no_python_gives_a_message(self):
        fakes = self.tmp / "fake-bin"
        fakes.mkdir()
        for name in ("python3", "python", "py"):
            path = fakes / name
            path.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            path.chmod(0o755)
        env = {**os.environ, "PATH": str(fakes)}
        result = self.run_hook(env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no Python 3.8 or later found", result.stderr)
