# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `math-worksheet`: when the user gives no number of problems, the number is adjusted so that every row of the grid is full. With a given number, a full grid is chosen when one fits at the same font size. For a file of problems, the script says how many more would fill the last row.

## [1.0.0] - 2026-12-04

### Added

- `math-worksheet` skill, which makes one-page printable math worksheets.
- Skill template, and a script that links the skills into Claude Code.
- Validation script and pre-commit hook, which check each skill's name and description and look for secrets.
