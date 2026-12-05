---
name: project-bootstrap
description: 'Set up a new project with the standard files: CLAUDE.md (style guidelines against mannered prose and a rule to follow Keep a Changelog and Semantic Versioning), README.md, CHANGELOG.md, and a .gitignore for the project''s language, then run git init and make the first commit. Use this skill whenever the user asks to start, create, set up, scaffold, bootstrap, or initialize a new project or repository, such as "start a new project called invoice-parser", "set up a repo for my Python CLI", or "bootstrap ~/code/garden-planner", and also when they want these standard files added to a folder that has none of them. Do not use it to write application code, or to edit the README, changelog, or CLAUDE.md of a project that already has them.'
---

# Project Bootstrap

The result is a folder with four standard files and a git repository whose first commit holds them:

- `CLAUDE.md`: the project name and description, the style guidelines against mannered prose, and the rule that the project follows Keep a Changelog and Semantic Versioning.
- `README.md`: the project name and description.
- `CHANGELOG.md`: the Keep a Changelog header and an empty `[Unreleased]` section.
- `.gitignore`: operating system files, editor folders, `.env` files, logs, and Claude Code local settings, plus a section for each language the project uses.

The templates are in `assets/`; edit them there to change what every new project gets. `scripts/bootstrap.py` fills them in, so the style guidelines are copied word for word. The script needs only Python and git.

## Workflow

1. Work out the folder, name, description, and languages from the request.
   - Folder: the path the user gives. If they give only a name, create the folder under the current directory. If they say "this folder" or "here", use the current directory.
   - Name: the name the user gives, otherwise the folder name.
   - Description: one or two plain sentences on what the project is, from what the user said. If they said nothing about it, leave it out rather than invent one.
   - Languages: the ones the user names (`python`, `node`, `rust`, `go`, `java`, `dotnet`). Pass `node` for JavaScript and TypeScript. If the user names none, leave `--lang` out and the script detects them from files such as `pyproject.toml` or `package.json`.

   Don't ask questions first unless the folder is unclear.

2. If the user also wants a framework scaffold (for example `cargo new` or `npm create vite`), run that tool first, so that its files are in place and the script can detect the language. The script does not replace files the tool already wrote, such as its `.gitignore`.

3. Run the script:

   ```bash
   python <skill folder>/scripts/bootstrap.py <folder> --name "Invoice Parser" --description "Reads PDF invoices and exports the line items to CSV." --lang python
   ```

   It writes the four files, skips any that exist, and runs `git init` if the folder is not in a repository. The last line lists the files it wrote.

4. If a file was skipped, read the existing one and add what is missing by hand, without removing anything the user wrote:
   - `CLAUDE.md`: the "Style guidelines" section and the Keep a Changelog line from `assets/CLAUDE.md`, copied exactly.
   - `CHANGELOG.md`: the Keep a Changelog header, if it is not there.
   - `.gitignore`: the base and language patterns it lacks.
   - `README.md`: leave it as it is.

5. Make the first commit with only the files from steps 3 and 4, so that nothing else the user has in the folder is committed:

   ```bash
   git -C <folder> add CLAUDE.md README.md CHANGELOG.md .gitignore
   git -C <folder> commit -m "chore: set up the project" -- CLAUDE.md README.md CHANGELOG.md .gitignore
   ```

   If a framework tool wrote files in step 2, add them to the same commit. If your instructions ask for trailers on commit messages, such as a co-author line, add them. If the commit fails because git has no user name or email, tell the user the command to set them and stop there; don't set them yourself.

6. Tell the user the folder, the files written or changed, the `.gitignore` languages, and the commit. Don't push or add a remote unless asked.

## Writing in the new files

When you add to these files later in the same conversation, follow the style guidelines in `CLAUDE.md`: say what you mean, without metaphor or flourish. In `README.md`, describe only what exists; don't add install or usage steps for code that hasn't been written.
