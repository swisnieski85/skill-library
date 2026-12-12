# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [3.1.0] - 2026-12-11

### Changed

- `repo-bootstrap` writes the agent instructions (style guidelines and the Keep a Changelog rule) to `AGENTS.md`, which many coding agents read, and writes a `CLAUDE.md` that holds only `@AGENTS.md`, so Claude Code reads the same file. When a `CLAUDE.md` is already in the folder, the skill adds the `@AGENTS.md` line to it and leaves the rest in place.
- This repository's instructions moved from `CLAUDE.md` to `AGENTS.md`. `CLAUDE.md` holds only `@AGENTS.md`.

### Added

- The `.gitignore` that `repo-bootstrap` writes includes GitHub's AI agents template (`Global/Agents.gitignore`). It ignores files that coding agents keep for one person, such as Claude Code's `.claude/*.local.json`, `.claude/worktrees/`, and `CLAUDE.local.md`, and Aider's history files. Files a team shares, such as `AGENTS.md` and `CLAUDE.md`, are listed in it only in comments and are not ignored. The template's `.claude/*.local.json` pattern replaces the `.claude/settings.local.json` line in the last section, which is now named "Secrets" and holds the `.env` patterns.
- This repository's `.gitignore` is the one `repo-bootstrap` writes for a Python project: GitHub's templates for macOS, Windows, Linux, Visual Studio Code, JetBrains, AI agents, and Python, and the `.env` patterns. A test checks that the two stay the same.

## [3.0.0] - 2026-12-09

### Changed

- `project-bootstrap` is now `repo-bootstrap`. This is a breaking change: the skill's name and folder are different, and its link in `~/.claude/skills` must be made again.
- The `.gitignore` that `repo-bootstrap` writes is made of GitHub's standard templates from github/gitignore: the global ones for macOS, Windows, Linux, Visual Studio Code, and JetBrains, then one for each language (Java uses the Java, Maven, and Gradle templates; .NET uses VisualStudio). A short last section adds `.env` files and Claude Code local settings. Each section's heading names the template and the commit it came from.

### Added

- A repository that `repo-bootstrap` creates is on branch `main`, whatever `init.defaultBranch` says. A repository with no commits that was already there keeps its branch name.

## [2.1.1] - 2026-12-09

### Changed

- `math-worksheet` no longer repeats a problem on a sheet. Swapped problems such as 5 × 3 and 3 × 5 can both appear. In addition and multiplication, the number with more digits is always on top, so 5 × 12 is drawn as 12 over 5. When fewer different problems match than `--count` asks for, the script says so, and it leaves out repeated lines in a `--problems` file.

## [2.1.0] - 2026-12-07

### Added

- `tracing-worksheets` skill, which makes printable PDF worksheets of dotted letters, numbers, names, and short words for a young child to trace, on handwriting lines. Each row has a solid model, dotted copies to trace, and empty space for writing without tracing.

## [2.0.1] - 2026-12-07

### Changed

- `math-worksheet` allows duplicate and swapped problems, so one-digit addition can fill a 100-problem page.

## [2.0.0] - 2026-12-05

### Added

- Tests for the validator, the pre-commit hook, and the `project-bootstrap` script, run with `python -m unittest`.
- A `.gitignore` for Python caches.

### Changed

- `project-bootstrap` is for new projects only. In a repository that has commits, or in a folder inside another repository, it stops before writing anything. This is a breaking change.
- `link-skills.ps1` says what it found when a skill's place in `~/.claude/skills` is taken: a folder, a broken link, or a link to another place. The README says the script works only on Windows.
- The README says what the secret check finds and what it misses.
- The skill template and the conventions ask each skill to say whether it commits, pushes, deletes, overwrites, or sends anything, and when it asks first.

### Fixed

- `project-bootstrap` commits only the files it wrote. Before, its first commit could include files that already existed, with the user's uncommitted changes.
- The pre-commit hook says when it finds no Python 3.8 or later, instead of stopping the commit with no message. It also tries `py`, and skips a `python` that does not run, such as the Microsoft Store placeholder.
- The validator skips `__pycache__` folders.

## [1.1.0] - 2026-12-05

### Added

- `project-bootstrap` skill, which sets up a new project with CLAUDE.md, README.md, CHANGELOG.md and a `.gitignore` for the project's languages, then runs git init and makes the first commit.

### Changed

- `math-worksheet`: when the user gives no number of problems, the number is adjusted so that every row of the grid is full. With a given number, a full grid is chosen when one fits at the same font size. For a file of problems, the script says how many more would fill the last row.

## [1.0.0] - 2026-12-04

### Added

- `math-worksheet` skill, which makes one-page printable math worksheets.
- Skill template, and a script that links the skills into Claude Code.
- Validation script and pre-commit hook, which check each skill's name and description and look for secrets.
