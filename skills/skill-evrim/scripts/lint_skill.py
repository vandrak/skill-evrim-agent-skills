#!/usr/bin/env python3
"""Check SKILL.md drafts before sharing: frontmatter, secrets, personal data. Standard library only."""
import argparse
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".py", ".js", ".ts", ".sh", ".ps1", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".svg"}

LEAKS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b",
    "API key": r"\bsk-[A-Za-z0-9_-]{20,}\b|\bAIza[0-9A-Za-z_-]{35}\b",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
    "assigned secret": r"(?i)(password|passwd|parola|api[_-]?key|token|secret)[\"']?\s*[:=]\s*[\"']?(?!\*\*\*|<|\$|\{|none\b|null\b|[A-Za-z_][\w.]*[(\[])[^\s\"',;]{8,}",
    "personal path": r"(?i)\b[A-Z]:[\\/]+Users[\\/]+(?!<|%|\$|you\b|username\b)[\w.-]+|/(?:home|Users)/(?!<|\$|(?:you|user|username)(?![\w.-]))[a-z0-9_][\w.-]*",
    "private IP": r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}\b",
    "e-mail address": r"\b[\w.+-]+@(?!example\.(?:com|org)\b|users\.noreply\.github\.com\b)[\w-]+\.[A-Za-z]{2,}\b",
}


def frontmatter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return None
    fields = {}
    for line in match.group(1).splitlines():
        pair = re.match(r"([A-Za-z_-]+):\s*(.*)$", line)
        if pair:
            fields[pair.group(1)] = pair.group(2).strip()
    return fields


def check_frontmatter(skill_file):
    text = skill_file.read_text(encoding="utf-8-sig", errors="replace")
    fields = frontmatter(text)
    if fields is None:
        return ["frontmatter: missing '---' block"]
    problems = []
    folder = skill_file.resolve().parent.name
    name = fields.get("name", "").strip("\"'")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name: use lowercase letters, digits and hyphens, at most 64 characters")
    elif name != folder:
        problems.append(f"name: '{name}' differs from folder '{folder}'")
    raw = fields.get("description", "")
    if raw[:1] not in ("\"", "'", ">", "|") and (": " in raw or " #" in raw):
        problems.append("description: quote it, an unquoted ': ' or ' #' breaks YAML")
    if not raw.strip("\"'"):
        problems.append("description: missing")
    elif len(raw.strip("\"'")) > 1024:
        problems.append("description: longer than 1024 characters")
    if len(text.splitlines()) > 500:
        problems.append("length: over 500 lines, move detail into reference files")
    return problems


def check_leaks(path, deny):
    problems = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        kinds = [kind for kind, pattern in LEAKS.items() if re.search(pattern, line)]
        if any(term.casefold() in line.casefold() for term in deny):
            kinds.append("denied term")
        problems += [f"line {number}: possible {kind}" for kind in kinds]
    return problems


def lint(target, deny=()):
    target = Path(target)
    if target.is_file():
        files = [target]
    else:
        files = sorted(p for p in target.rglob("*")
                       if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES
                       and not {".git", "node_modules"} & set(p.relative_to(target).parts))
    skills = [p for p in files if p.name == "SKILL.md"]
    problems = [f"{p}: {message}" for p in skills for message in check_frontmatter(p)]
    problems += [f"{p}: {message}" for p in files for message in check_leaks(p, deny)]
    if not skills:
        problems.append(f"{target}: no SKILL.md found")
    return problems


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="SKILL.md file or folder to scan")
    parser.add_argument("--deny-file", help="one private term per line (names, hosts, projects); keep it out of git")
    args = parser.parse_args(argv)
    try:
        deny = []
        if args.deny_file:
            lines = Path(args.deny_file).read_text(encoding="utf-8-sig").splitlines()
            deny = [line.strip() for line in lines if line.strip()]
        if not Path(args.path).exists():
            raise FileNotFoundError(args.path)
        problems = lint(args.path, deny)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(problems) or "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
