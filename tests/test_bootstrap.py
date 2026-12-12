"""Tests for skills/repo-bootstrap/scripts/bootstrap.py."""
import re
import subprocess
import sys

from tests.helpers import ROOT, TempFolderTest, git, requires_git

SKILL = ROOT / "skills" / "repo-bootstrap"
SCRIPT = SKILL / "scripts" / "bootstrap.py"
FILES = ["AGENTS.md", "CLAUDE.md", "README.md", "CHANGELOG.md", ".gitignore"]


def run(folder, *args):
    return subprocess.run([sys.executable, str(SCRIPT), str(folder), *args], capture_output=True, text=True)


def commit_line(output):
    """The files on the "commit:" line, or None if there is no such line."""
    match = re.search(r"^commit: (.*)$", output, re.M)
    if not match:
        return None
    return [] if match[1] == "(nothing)" else match[1].split()


@requires_git
class GitStateTest(TempFolderTest):
    def test_new_folder_outside_a_repository(self):
        folder = self.tmp / "new-project"
        result = run(folder, "--description", "A test project.")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("git: initialized a repository", result.stdout)
        self.assertTrue((folder / ".git").is_dir())
        self.assertEqual(sorted(commit_line(result.stdout)), sorted(FILES))
        for name in FILES:
            self.assertTrue((folder / name).is_file(), name)

    def test_repository_with_no_commits(self):
        git(self.tmp, "init")
        result = run(self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("git: a repository with no commits", result.stdout)
        self.assertEqual(sorted(commit_line(result.stdout)), sorted(FILES))

    def test_repository_with_commits_is_refused(self):
        git(self.tmp, "init")
        git(self.tmp, "commit", "--allow-empty", "-m", "first")
        result = run(self.tmp)
        self.assertEqual(result.returncode, 2)
        self.assertIn("repository with commits", result.stderr)
        for name in FILES:
            self.assertFalse((self.tmp / name).exists(), f"{name} was written")

    def test_existing_folder_inside_another_repository_is_refused(self):
        git(self.tmp, "init")
        inner = self.tmp / "inner"
        inner.mkdir()
        result = run(inner)
        self.assertEqual(result.returncode, 2)
        self.assertIn("inside the git repository", result.stderr)
        self.assertEqual(list(inner.iterdir()), [])

    def test_new_folder_inside_another_repository_is_refused_and_not_created(self):
        git(self.tmp, "init")
        inner = self.tmp / "a" / "b"
        result = run(inner)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.tmp / "a").exists())

    def test_inner_repository_is_its_own_root(self):
        # A repository nested in another one is fine when it is the project folder itself.
        git(self.tmp, "init")
        inner = self.tmp / "inner"
        inner.mkdir()
        git(inner, "init")
        result = run(inner)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("git: a repository with no commits", result.stdout)

    def test_no_git_option(self):
        result = run(self.tmp, "--no-git")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.tmp / ".git").exists())
        self.assertIsNone(commit_line(result.stdout))


@requires_git
class CommitTest(TempFolderTest):
    def test_existing_files_are_skipped_and_not_listed(self):
        git(self.tmp, "init")
        (self.tmp / "README.md").write_text("# Mine\n", encoding="utf-8")
        result = run(self.tmp)
        self.assertIn("skipped README.md", result.stdout)
        self.assertEqual((self.tmp / "README.md").read_text(encoding="utf-8"), "# Mine\n")
        self.assertNotIn("README.md", commit_line(result.stdout))

    def test_second_run_lists_nothing(self):
        git(self.tmp, "init")
        run(self.tmp)
        result = run(self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(commit_line(result.stdout), [])

    def test_commit_from_skill_instructions_holds_only_listed_files(self):
        """Follow SKILL.md step 5 in a repository where the user has other files, some staged."""
        git(self.tmp, "init")
        (self.tmp / "README.md").write_text("# Mine\nunfinished notes\n", encoding="utf-8")
        (self.tmp / "notes.txt").write_text("staged by the user\n", encoding="utf-8")
        (self.tmp / "main.py").write_text("print('hi')\n", encoding="utf-8")
        git(self.tmp, "add", "notes.txt")

        listed = commit_line(run(self.tmp).stdout)
        git(self.tmp, "add", "--", *listed)
        git(self.tmp, "commit", "-m", "chore: set up the project", "--", *listed)

        committed = git(self.tmp, "show", "--name-only", "--format=", "HEAD").stdout.split()
        self.assertEqual(sorted(committed), sorted(listed))
        self.assertNotIn("README.md", committed)
        status = git(self.tmp, "status", "--porcelain").stdout
        self.assertIn("A  notes.txt", status)  # still staged, not committed
        self.assertIn("?? README.md", status)
        self.assertIn("?? main.py", status)


class ContentTest(TempFolderTest):
    def run_no_git(self, *args):
        result = run(self.tmp, "--no-git", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def read(self, name):
        return (self.tmp / name).read_text(encoding="utf-8")

    def test_style_guidelines_match_this_repository(self):
        self.run_no_git()
        pattern = r"## Style guidelines\n\n(.*?)\n\n## "
        ours = re.search(pattern, (ROOT / "AGENTS.md").read_text(encoding="utf-8"), re.S)[1]
        theirs = re.search(pattern, self.read("AGENTS.md"), re.S)[1]
        self.assertEqual(theirs, ours)
        self.assertIn("Keep a Changelog", self.read("AGENTS.md"))

    def test_claude_md_only_imports_agents_md(self):
        self.run_no_git("--name", "Demo", "--description", "A demo.")
        self.assertEqual(self.read("CLAUDE.md"), "@AGENTS.md\n")

    def test_this_repository_claude_md_only_imports_agents_md(self):
        self.assertEqual((ROOT / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")

    def test_name_and_description(self):
        self.run_no_git("--name", "Invoice Parser", "--description", "Reads  PDF\ninvoices.")
        self.assertEqual(self.read("README.md"), "# Invoice Parser\n\nReads PDF invoices.\n")
        self.assertTrue(self.read("AGENTS.md").startswith("# Invoice Parser\n\nReads PDF invoices.\n\n## Style"))

    def test_no_description(self):
        self.run_no_git("--name", "Demo")
        self.assertEqual(self.read("README.md"), "# Demo\n")
        self.assertTrue(self.read("AGENTS.md").startswith("# Demo\n\n## Style guidelines"))
        self.assertNotIn("{{", self.read("AGENTS.md"))

    def test_changelog_has_unreleased_section(self):
        self.run_no_git()
        self.assertTrue(self.read("CHANGELOG.md").rstrip().endswith("## [Unreleased]"))


BASE_HEADINGS = ["### macOS", "### Windows", "### Linux", "### Visual Studio Code", "### JetBrains", "### AI agents", "### Secrets"]
LANGUAGES = ["python", "node", "rust", "go", "java", "dotnet"]


def headings(text):
    """The start of each section heading, such as "### Python"."""
    return [line.split(" (")[0] for line in text.splitlines() if line.startswith("### ")]


class LanguageTest(TempFolderTest):
    def gitignore(self, *args):
        result = run(self.tmp, "--no-git", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.tmp / ".gitignore").read_text(encoding="utf-8")

    def test_base_only_when_nothing_is_detected(self):
        text = self.gitignore()
        for heading in BASE_HEADINGS:
            self.assertIn(heading, text)
        self.assertIn(".claude/*.local.json", text.splitlines())
        self.assertEqual(headings(text), BASE_HEADINGS)

    def test_this_repository_gitignore_is_the_python_one(self):
        """This repository's .gitignore is what the script writes for a Python project."""
        ours = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(ours, self.gitignore("--lang", "python"))

    @requires_git
    def test_agent_instructions_are_not_ignored(self):
        """AGENTS.md and CLAUDE.md appear in the AI agents template only in comments."""
        result = run(self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ["AGENTS.md", "CLAUDE.md", ".claude/settings.json"]:
            with self.subTest(name=name):
                self.assertEqual(git(self.tmp, "check-ignore", "-q", name, check=False).returncode, 1)
        for name in [".claude/settings.local.json", "CLAUDE.local.md", ".claude/worktrees/x", ".env"]:
            with self.subTest(name=name):
                self.assertEqual(git(self.tmp, "check-ignore", "-q", name, check=False).returncode, 0)

    def test_detection_from_marker_files(self):
        markers = {
            "pyproject.toml": ["### Python"], "package.json": ["### Node"], "Cargo.toml": ["### Rust"],
            "go.mod": ["### Go"], "pom.xml": ["### Java", "### Maven", "### Gradle"], "app.csproj": ["### .NET"],
        }
        for marker, expected in markers.items():
            with self.subTest(marker=marker):
                for path in self.tmp.iterdir():
                    path.unlink()
                (self.tmp / marker).write_text("", encoding="utf-8")
                self.assertEqual(headings(self.gitignore()), BASE_HEADINGS + expected)

    def test_sections_are_githubs_templates(self):
        text = self.gitignore("--lang", *LANGUAGES)
        for line in text.splitlines():
            if line.startswith("### ") and not line.startswith("### Secrets"):
                self.assertRegex(line, r"^### .+ \(github/gitignore [\w/]+\.gitignore at [0-9a-f]{7}\)$")

    def test_mixed_languages_repeat_no_pattern(self):
        (self.tmp / "package.json").write_text("{}", encoding="utf-8")
        (self.tmp / "app.py").write_text("", encoding="utf-8")
        patterns = [line for line in self.gitignore().splitlines() if line and not line.startswith("#")]
        self.assertIn("node_modules/", patterns)
        self.assertIn("__pycache__/", patterns)
        self.assertEqual(len(patterns), len(set(patterns)))

    def test_lang_option_replaces_detection(self):
        (self.tmp / "package.json").write_text("{}", encoding="utf-8")
        text = self.gitignore("--lang", "rust")
        self.assertEqual(headings(text), BASE_HEADINGS + ["### Rust"])
