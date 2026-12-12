"""Write a new project's standard files and run git init. Standard library only.

  bootstrap.py <folder> [--name NAME] [--description TEXT] [--lang python node ...] [--no-git]

For new projects only. The folder must be outside any git repository, or be the
root of a repository that has no commits yet. In a repository that has commits,
or in a folder inside another repository, the script stops before writing
anything and exits with status 2.

Writes AGENTS.md, CLAUDE.md, README.md, CHANGELOG.md and .gitignore from the
templates in ../assets. AGENTS.md holds the instructions for coding agents;
CLAUDE.md holds only the line "@AGENTS.md", which makes Claude Code read them.
The folder is created if it does not exist. A file that already exists
is left as it is and reported as skipped. Without --lang, languages are detected
from files in the folder, such as pyproject.toml or package.json. Unless --no-git
is given, runs git init when the folder is not a repository yet, and names the
new repository's branch main. An existing repository keeps its branch name.

The last line, "commit: ...", lists the files this run wrote: the only files to
put in the first commit. It is left out with --no-git or when git is missing.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
GITIGNORES = ASSETS / "gitignore"
TEMPLATES = ["AGENTS.md", "CLAUDE.md", "README.md", "CHANGELOG.md"]

# A file or glob in the project folder that shows which language it uses.
MARKERS = {
    "python": ["pyproject.toml", "requirements.txt", "setup.py", "Pipfile", "*.py"],
    "node": ["package.json"],
    "rust": ["Cargo.toml"],
    "go": ["go.mod"],
    "java": ["pom.xml", "build.gradle", "build.gradle.kts"],
    "dotnet": ["*.csproj", "*.fsproj", "*.sln"],
}


def languages():
    return sorted(path.stem for path in GITIGNORES.glob("*.gitignore") if path.stem != "base")


def detect(folder):
    return [lang for lang, patterns in MARKERS.items() if any(next(folder.glob(p), None) for p in patterns)]


def fill(template, name, description):
    text = template.replace("{{name}}", name)
    if description:
        return text.replace("{{description}}", description)
    return text.replace("{{description}}\n\n", "").replace("\n\n{{description}}\n", "\n")


def gitignore(langs):
    """The base section and one section per language, without repeating a pattern."""
    seen, sections = set(), []
    for stem in ["base", *langs]:
        lines = []
        for line in (GITIGNORES / f"{stem}.gitignore").read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                if line in seen:
                    continue
                seen.add(line)
            lines.append(line)
        sections.append("\n".join(lines).strip())
    return "\n\n".join(sections) + "\n"


def git(folder, *args):
    """The output of a git command, or None if it fails. Raises FileNotFoundError without git."""
    result = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def same_path(a, b):
    return os.path.normcase(Path(a).resolve()) == os.path.normcase(Path(b).resolve())


def git_state(folder):
    """One of "none" (not in a repository), "empty" (a repository root with no commits),
    "has-commits", or "inside <root>" (in a repository whose root is another folder)."""
    probe = folder
    while not probe.exists():  # the folder may not exist yet: ask about its nearest parent
        probe = probe.parent
    root = git(probe, "rev-parse", "--show-toplevel")
    if root is None:
        return "none"
    if not same_path(root, folder):
        return f"inside {root}"
    return "empty" if git(folder, "rev-parse", "--verify", "-q", "HEAD") is None else "has-commits"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", help="the project folder; created if missing")
    parser.add_argument("--name", help="project name for the headings; default: the folder name")
    parser.add_argument("--description", default="", help="one or two sentences on what the project is")
    parser.add_argument("--lang", nargs="+", choices=languages(), help="languages for .gitignore; default: detected")
    parser.add_argument("--no-git", action="store_true", help="do not run git init")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    state = None
    if not args.no_git:
        try:
            state = git_state(folder)
        except FileNotFoundError:
            print("git: not found, so the files are written without a repository")
    refusal = None
    if state == "has-commits":
        refusal = f"{folder} is a git repository with commits"
    elif state and state.startswith("inside "):
        refusal = f"{folder} is inside the git repository at {state[7:]}"
    if refusal:
        print(f"Stopped: {refusal}. This script is for new projects only.", file=sys.stderr)
        sys.exit(2)
    folder.mkdir(parents=True, exist_ok=True)
    name = args.name or folder.name
    description = " ".join(args.description.split())
    langs = args.lang if args.lang is not None else detect(folder)

    contents = {t: fill((ASSETS / t).read_text(encoding="utf-8"), name, description) for t in TEMPLATES}
    contents[".gitignore"] = gitignore(langs)

    written = []
    for filename, text in contents.items():
        path = folder / filename
        if path.exists():
            print(f"skipped {filename}: it already exists")
            continue
        path.write_text(text, encoding="utf-8")  # native line endings, as git expects
        written.append(filename)
        print(f"wrote {filename}")
    if ".gitignore" in written:
        print(f".gitignore languages: {', '.join(langs) if langs else 'none (base only)'}")

    if state == "empty":
        print("git: a repository with no commits")
    elif state == "none":
        if git(folder, "init") is None:
            sys.exit("git init failed; the files are written, but there is no repository.")
        # Name the branch main, whatever init.defaultBranch says. symbolic-ref
        # works with every git version; `git init -b` needs git 2.28 or later.
        if git(folder, "symbolic-ref", "HEAD", "refs/heads/main") is None:
            print("git: initialized a repository, but could not name the branch main")
        else:
            print("git: initialized a repository on branch main")

    print(f"folder: {folder}")
    if state in ("empty", "none"):
        print("commit: " + (" ".join(written) or "(nothing)"))


if __name__ == "__main__":
    main()
