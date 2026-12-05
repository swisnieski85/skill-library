"""Shared helpers: temporary folders and git commands that don't use the user's settings."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Settings for git commands in test repositories, so that the user's own
# configuration (identity, hooks, signing) does not matter.
GIT_SETTINGS = [
    "-c", "user.name=Test", "-c", "user.email=test@example.com",
    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=.git/no-hooks",
]


def git(folder, *args, check=True):
    return subprocess.run(["git", *GIT_SETTINGS, *args], cwd=folder, capture_output=True, text=True, check=check)


def requires_git(test):
    return unittest.skipUnless(shutil.which("git"), "git is not installed")(test)


class TempFolderTest(unittest.TestCase):
    """Gives each test a temporary folder, self.tmp, that is removed afterwards."""

    def setUp(self):
        # Git makes some files read-only, which Windows refuses to delete; ignore that.
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.tmp = Path(os.path.realpath(self._tmp.name))
        self.addCleanup(self._tmp.cleanup)
