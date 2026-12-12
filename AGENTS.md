# Skill Library

A personal library of Claude Code skills. See `README.md` for the layout and the link script.

## Style guidelines

Mannered prose substitutes metaphor and flourish for direct statement. Instead of "a parameter worth varying," the mannered writer produces "a dial worth turning." Instead of "this point still matters," they write "this point earns its keep." The phrases exist to display the writer, not to convey the idea, and readers can tell. That is why mannered prose irritates: it makes the reader work harder so the writer can perform. It is also imprecise. Metaphors drag in connotations the writer did not choose and cannot control. The fix is to say what you mean. When a literal phrase is available, use it.

## Conventions

- Project instructions for agents go in this file. `CLAUDE.md` holds only `@AGENTS.md`, which makes Claude Code read this file; don't add to it.
- Each skill lives in `skills/<skill-name>/`. The folder name is kebab-case and matches `name` in the frontmatter.
- `description` decides when the skill triggers: say what it does, when to use it, and when not to.
- Keep `SKILL.md` focused. Put long reference material in `references/` and runnable code in `scripts/` inside the skill's folder, and say in `SKILL.md` when to use each file.
- A skill that commits, pushes, deletes, overwrites, or sends anything says so in `SKILL.md`, along with when it asks the user first.
- Run `python -m unittest` after changing a script, the hook, or `repo-bootstrap`, and add tests for new behavior.
- These are Claude Code skills for personal use, but any skill generated with skill-creator should be model-agnostic.
- Edit skills here, not through the links in `~/.claude/skills`.
- This project must follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and adhere to [Semantic Versioning](https://semver.org/).
- Do not use an `[Unreleased]` changelog section. Record each change under an incremented SemVer version; treat pushing to GitHub as the release, with no separate release steps required.
