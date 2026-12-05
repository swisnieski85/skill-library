# Skill Library

My personal skills for Claude Code.

## Layout

```text
skills/<skill-name>/SKILL.md   One folder per skill
templates/SKILL.md             Starting point for a new skill
scripts/link-skills.ps1        Makes the skills available in Claude Code (Windows)
scripts/validate.py            Checks the skills and looks for secrets
.githooks/pre-commit           Runs the checks before each commit
tests/                         Tests for the scripts and the hook
```

## Add a skill

1. Copy `templates/SKILL.md` to `skills/<skill-name>/SKILL.md` and fill it in.
2. Link it:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/link-skills.ps1
   ```

The script links each skill into `~/.claude/skills`, so later edits in this repo need no extra step. It works only on Windows, because it uses directory junctions. It never replaces or deletes anything in `~/.claude/skills`: if a folder, a broken link, or a link to another place is already there, it says so and leaves it.

## Checks

Before each commit, a hook checks that every skill has a `SKILL.md` with a `name` and a `description`, that the name matches the folder, and that no file seems to contain a secret. Turn the hook on once in each clone:

```shell
git config core.hooksPath .githooks
```

To run the checks yourself, use `python scripts/validate.py`. If a line only looks like a secret, put `allow-secret` in a comment on it; that allows only that line.

The secret check looks for common key and token formats and for values assigned to names like `password` or `api_key`, one line at a time. It is a basic check: it misses other formats and values split across lines, so it does not replace a dedicated secret scanner or GitHub's secret scanning.

## Tests

The tests cover the validator, the pre-commit hook, and the `project-bootstrap` script. They need Python 3.10 or later and git; the hook tests also need a POSIX shell, which Git for Windows includes. Run them from the repo root:

```shell
python -m unittest
```
