---
name: repo-bootstrap
description: 'Set up a new project with the standard files: AGENTS.md (instructions for coding agents: style guidelines against mannered prose and a rule to follow Keep a Changelog and Semantic Versioning), a CLAUDE.md that imports it, README.md, CHANGELOG.md, and a .gitignore for the project''s language, then run git init and make the first commit. Use this skill whenever the user asks to start, create, set up, scaffold, bootstrap, or initialize a new project or repository, such as "start a new project called invoice-parser", "set up a repo for my Python CLI", or "bootstrap ~/code/garden-planner", and also when they want these standard files added to a new folder or a freshly initialized repository. Do not use it in a repository that already has commits or in a folder inside another repository, to write application code, or to edit the README, changelog, AGENTS.md, or CLAUDE.md of an existing project.'
---

# Repo Bootstrap

The result is a folder with five standard files and a git repository whose first commit holds them. A repository the skill creates is on branch `main`.

- `AGENTS.md`: the project name and description, the style guidelines against mannered prose, and the rule that the project follows Keep a Changelog and Semantic Versioning. Many coding agents read this file.
- `CLAUDE.md`: only the line `@AGENTS.md`. Claude Code reads CLAUDE.md, and the line makes it read AGENTS.md as well, so every agent gets the same instructions from one file. An import is used instead of a symbolic link because Git for Windows checks out links as plain text files by default.
- `README.md`: the project name and description.
- `CHANGELOG.md`: the Keep a Changelog header and an empty `[Unreleased]` section.
- `.gitignore`: GitHub's standard templates from [github/gitignore](https://github.com/github/gitignore): the global ones for macOS, Windows, Linux, Visual Studio Code, JetBrains, and AI agents, then the one for each language the project uses. Java gets the Java, Maven, and Gradle templates; .NET gets VisualStudio. The AI agents template ignores files that agents keep for one person, such as Claude Code's `.claude/*.local.json` and `CLAUDE.local.md`; files a team shares, such as `AGENTS.md` and `CLAUDE.md`, appear in it only in comments, so they are not ignored. A short last base section adds `.env` files.

The skill is for new projects only: a folder outside any git repository, or a repository with no commits yet. The script stops, without writing anything, in a repository that has commits or in a folder inside another repository.

The templates are in `assets/`; edit them there to change what every new project gets. Each section in `assets/gitignore/` is a copy of a GitHub template, and its `###` heading names the file and the github/gitignore commit it came from. A pattern that appears in more than one section is written only once. `scripts/bootstrap.py` fills them in, so the style guidelines are copied word for word. The script needs only Python and git.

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

   It writes the five files, skips any that exist, and runs `git init` if the folder is not a repository yet. A repository it creates is on branch `main`. A repository with no commits that was already there keeps its branch name. The last line, `commit: ...`, lists the files it wrote.

   If the script stops because the folder is a repository with commits or is inside another repository, tell the user what it printed and stop. Don't work around it, for example with `--no-git` or by running `git init` yourself.

4. If a file was skipped, read the existing one and add what is missing by hand, without removing anything the user wrote. These files are not committed in step 5, so the user can review the additions:
   - `AGENTS.md`: the "Style guidelines" section and the Keep a Changelog line from `assets/AGENTS.md`, copied exactly.
   - `CLAUDE.md`: if it has no `@AGENTS.md` line, add one as its first line, followed by a blank line. Leave the rest of the file where it is; don't move its instructions into AGENTS.md.
   - `CHANGELOG.md`: the Keep a Changelog header, if it is not there.
   - `.gitignore`: the base and language patterns it lacks.
   - `README.md`: leave it as it is.

5. Make the first commit with exactly the files on the `commit:` line, and no others. Files that were in the folder before, files changed in step 4, and files a framework tool wrote in step 2 stay uncommitted. For example, if the line is `commit: CLAUDE.md README.md .gitignore`:

   ```bash
   git -C <folder> add -- CLAUDE.md README.md .gitignore
   git -C <folder> commit -m "chore: set up the project" -- CLAUDE.md README.md .gitignore
   ```

   The paths after `--` keep anything else that is staged out of the commit. If the line says `commit: (nothing)`, or there is no `commit:` line, don't commit. If your instructions ask for trailers on commit messages, such as a co-author line, add them. If the commit fails because git has no user name or email, tell the user the command to set them and stop there; don't set them yourself.

6. Tell the user the folder, the files written, the files changed by hand and left uncommitted, the `.gitignore` languages, the branch, and the commit. Don't push or add a remote unless asked.

## Writing in the new files

When you add to these files later in the same conversation, follow the style guidelines in `AGENTS.md`: say what you mean, without metaphor or flourish. In `README.md`, describe only what exists; don't add install or usage steps for code that hasn't been written.
