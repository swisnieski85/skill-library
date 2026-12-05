"""Write a new project's standard files and run git init. Standard library only.

  bootstrap.py <folder> [--name NAME] [--description TEXT] [--lang python node ...] [--no-git]

Writes CLAUDE.md, README.md, CHANGELOG.md and .gitignore from the templates in
../assets. The folder is created if it does not exist. A file that already exists
is left as it is and reported as skipped. Without --lang, languages are detected
from files in the folder, such as pyproject.toml or package.json. Unless --no-git
is given, runs git init when the folder is not inside a git repository yet.

The last line of output lists the files that were written, for git add.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
GITIGNORES = ASSETS / "gitignore"
TEMPLATES = ["CLAUDE.md", "README.md", "CHANGELOG.md"]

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


def in_git_repo(folder):
    result = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=folder, capture_output=True, text=True)
    return result.returncode == 0 and result.stdout.strip() == "true"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", help="the project folder; created if missing")
    parser.add_argument("--name", help="project name for the headings; default: the folder name")
    parser.add_argument("--description", default="", help="one or two sentences on what the project is")
    parser.add_argument("--lang", nargs="+", choices=languages(), help="languages for .gitignore; default: detected")
    parser.add_argument("--no-git", action="store_true", help="do not run git init")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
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

    if not args.no_git:
        if in_git_repo(folder):
            print("git: already a repository")
        else:
            result = subprocess.run(["git", "init"], cwd=folder, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"git init failed: {result.stderr.strip()}", file=sys.stderr)
                sys.exit(1)
            print("git: initialized a repository")

    print(f"folder: {folder}")
    print("written: " + (" ".join(written) or "(none)"))


if __name__ == "__main__":
    main()
