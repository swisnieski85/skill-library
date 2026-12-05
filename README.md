# Skill Library

My personal skills for Claude Code.

## Layout

```text
skills/<skill-name>/SKILL.md   One folder per skill
templates/SKILL.md             Starting point for a new skill
scripts/link-skills.ps1        Makes the skills available in Claude Code
scripts/validate.py            Checks the skills and looks for secrets
.githooks/pre-commit           Runs the checks before each commit
```

## Add a skill

1. Copy `templates/SKILL.md` to `skills/<skill-name>/SKILL.md` and fill it in.
2. Link it:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/link-skills.ps1
   ```

The script links each skill into `~/.claude/skills`, so later edits in this repo need no extra step. It never replaces a skill that is already there.

## Checks

Before each commit, a hook checks that every skill has a `SKILL.md` with a `name` and a `description`, that the name matches the folder, and that no file seems to contain a secret. Turn the hook on once in each clone:

```shell
git config core.hooksPath .githooks
```

To run the checks yourself, use `python scripts/validate.py`. If a line only looks like a secret, put `allow-secret` in a comment on it.
