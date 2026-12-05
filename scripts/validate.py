"""Check every skill, and look for secrets in every file. Standard library only.

  validate.py            check this repo
  validate.py <folder>   check a copy of it, as the pre-commit hook does

To allow a line that only looks like a secret, put "allow-secret" in a comment on it.
"""
import re
import sys
from pathlib import Path

SECRETS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "AWS key": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
    "GitHub token": r"\b(gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50})",
    "API key": r"\b(sk-[A-Za-z0-9_-]{20}|[rs]k_live_[A-Za-z0-9]{20}|AIza[A-Za-z0-9_-]{35})",
    "Slack token": r"\bxox[a-z]-[A-Za-z0-9-]{10}",
    "bearer token": r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{20}",
    "JSON web token": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10}",
    "password in a URL": r"://[^/\s:@]+:[^/\s:@${<]+@",
}

# password = "value", "api_key": "value", PASSWORD=value, password: value1 (allow-secret)
SECRET_NAME = r"(?:password|passwd|passphrase|pwd|secret|token(?!s|iz)|(?:api|access|private)[_-]?key)[\w-]*"
ASSIGNMENTS = [
    rf"(?i){SECRET_NAME}[\"'`]?\s*(?:=>|[:=])\s*[\"'`]([^\s\"'`$<{{][^\s\"'`]{{5,}})[\"'`]",
    rf"^\s*(?:export\s+)?(?=[A-Z0-9_]+=)(?i:\w*?{SECRET_NAME})=([^\s\"'`$<({{]{{6,}})\s*$",
    rf"(?i){SECRET_NAME}\s*[:=]\s*(?=\S*\d)([^\s\"'`$<>(){{}}\[\],;]{{6,}})\s*$",
]
PLACEHOLDER = r"(?i)example|placeholder|your[_-]|xxx|\*\*\*|\.\.\."


def frontmatter_value(text, key):
    """The value of a top-level key in the frontmatter, or an empty string."""
    block = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    match = block and re.search(rf"^{key}:(.*(?:\n[ \t]+.*)*)", block[1], re.M)
    if not match:
        return ""
    value = re.sub(r"^[>|][-+\d]*\s*\n", "", match[1].strip())
    return value.strip().strip("\"'").strip()


def check_skill(folder):
    path = folder / "SKILL.md"
    if not path.is_file():
        return ["SKILL.md is missing"]
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    name = frontmatter_value(text, "name")
    problems = [f"SKILL.md has no {key}" for key in ("name", "description") if not frontmatter_value(text, key)]
    if name and name != folder.name:
        problems.append(f'the name "{name}" does not match the folder "{folder.name}"')
    return problems


def find_secret(line):
    """What kind of secret the line seems to hold, or None."""
    if "allow-secret" in line:
        return None
    for kind, pattern in SECRETS.items():
        if re.search(pattern, line):
            return kind
    for pattern in ASSIGNMENTS:
        match = re.search(pattern, line)
        if match and not re.search(PLACEHOLDER, match[1]):
            return "password or secret"
    return None


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent).resolve()
    problems = []
    skills = [folder for folder in sorted((root / "skills").glob("*")) if folder.is_dir()]
    for folder in skills:
        problems += [f"skills/{folder.name}: {problem}" for problem in check_skill(folder)]

    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if {".git", "__pycache__"} & set(relative.parts) or not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            kind = find_secret(line)
            if kind:  # the line itself is not printed, so the secret stays out of logs
                problems.append(f"{relative.as_posix()}:{number}: possible {kind}")

    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(f"{len(skills)} skill{'' if len(skills) == 1 else 's'} checked, no problems found.")


if __name__ == "__main__":
    main()
