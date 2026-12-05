# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
