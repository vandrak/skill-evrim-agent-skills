#!/usr/bin/env python3
"""Check SKILL.md drafts before sharing: frontmatter, secrets, personal data, portability. Standard library only.

Problems (exit 1): broken frontmatter, secrets, personal paths, denied terms.
Warnings (printed as `warn:`; exit 1 only with --strict): missing trigger phrases, one-language triggers,
tool-specific tool names or paths, frontmatter fields outside the Agent Skills spec, missing referenced files.
"""
import argparse
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".py", ".js", ".ts", ".sh", ".ps1", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".svg"}
NOTE_SUFFIXES = {".md", ".txt", ".json", ".jsonl", ".canvas", ".base"}
SKIP_DIRS = {".git", "node_modules", ".obsidian", ".trash", "__pycache__"}
SPEC_FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}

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

_TOOLS = r"(?:Read|Write|Edit|MultiEdit|Bash|PowerShell|Grep|Glob|Agent|Task|Skill|WebFetch|WebSearch|TodoWrite|AskUserQuestion|NotebookEdit)"
TOOL_NAME = re.compile(rf"\b{_TOOLS}\s+tool\b|`{_TOOLS}`|\bmcp__[A-Za-z0-9_]+")
TOOL_PATH = re.compile(r"(?:~|\$HOME|%USERPROFILE%)?[/\\]?\.claude[/\\]|\$\{?CLAUDE_[A-Z_]+")
REF_PATH = re.compile(r"(?<![\w./-])((?:scripts|references|assets|templates)/[\w./-]*[\w-])")
TRIGGER_WORDS = re.compile(r"(?i)\b(triggers?|use when|use for|when the user|tetik\w*|kullan\w*|dediğinde|istediğinde|ne zaman)\b")
TR_HINT = re.compile(r"[çğıöşüÇĞİÖŞÜ]|\b(?:için|ve|bunu|yap|çıkar|denetle|skill'?i|yayınlamadan|tekrarlayan)\b")
EN_HINT = re.compile(r"\b(?:the|and|use|when|make|turn|check|from|into|before|this|your|session|document)\b", re.I)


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
        problems.append("name: use lowercase letters, digits and single hyphens, at most 64 characters")
    elif name != folder:
        problems.append(f"name: '{name}' differs from folder '{folder}'")
    raw = fields.get("description", "")
    if raw[:1] not in ("\"", "'", ">", "|") and (": " in raw or " #" in raw):
        problems.append("description: quote it, an unquoted ': ' or ' #' breaks YAML")
    desc = raw.strip("\"'")
    if not desc:
        problems.append("description: missing")
    elif len(desc) > 1024:
        problems.append("description: longer than 1024 characters")
    if "<" in desc or ">" in desc:
        problems.append("description: angle brackets are rejected by upload validators")
    if len(fields.get("compatibility", "").strip("\"'")) > 500:
        problems.append("compatibility: longer than 500 characters")
    if len(text.splitlines()) > 500:
        problems.append("length: over 500 lines, move detail into reference files")
    return problems


def check_portability(skill_file):
    """Warnings for skills meant to run in more than one agent tool."""
    text = skill_file.read_text(encoding="utf-8-sig", errors="replace")
    fields = frontmatter(text) or {}
    warnings = []
    extra = sorted(set(fields) - SPEC_FIELDS)
    if extra:
        warnings.append("frontmatter: field(s) outside the Agent Skills spec, ignored or rejected by other tools: " + ", ".join(extra))
    body = text.split("\n---\n", 1)[-1] if text.startswith("---") else text
    for number, line in enumerate(body.splitlines(), 1):
        if TOOL_NAME.search(line):
            warnings.append(f"body line {number}: tool-specific tool name; say what to do ('read the file', 'run the command') instead")
        if TOOL_PATH.search(line):
            warnings.append(f"body line {number}: tool-specific fixed path; use a path relative to the skill folder")
    return warnings


def check_triggers(skill_file):
    fields = frontmatter(skill_file.read_text(encoding="utf-8-sig", errors="replace")) or {}
    desc = fields.get("description", "").strip("\"'")
    if not desc:
        return []
    warnings = []
    if not TRIGGER_WORDS.search(desc):
        warnings.append("description: no trigger phrases; add 'Triggers: ...' or 'Use when ...' so the agent can match it")
    else:
        tr, en = bool(TR_HINT.search(desc)), bool(EN_HINT.search(desc))
        if tr != en:
            warnings.append("description: trigger phrases in one language only; add the other (TR + EN) if users write in both")
    return warnings


def check_references(skill_file):
    text = skill_file.read_text(encoding="utf-8-sig", errors="replace")
    base = skill_file.resolve().parent
    seen, warnings = set(), []
    for found in REF_PATH.findall(text):
        if found not in seen and not (base / found).exists():
            warnings.append(f"reference: '{found}' does not exist next to SKILL.md")
        seen.add(found)
    return warnings


def check_leaks(path, deny):
    problems = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        kinds = [kind for kind, pattern in LEAKS.items() if re.search(pattern, line)]
        if any(term.casefold() in line.casefold() for term in deny):
            kinds.append("denied term")
        problems += [f"line {number}: possible {kind}" for kind in kinds]
    return problems


def _files(target, suffixes):
    if target.is_file():
        return [target]
    return sorted(p for p in target.rglob("*")
                  if p.is_file() and p.suffix.lower() in suffixes and not SKIP_DIRS & set(p.relative_to(target).parts))


def lint_all(target, deny=(), notes=()):
    """Return (problems, warnings). `notes` are extra folders (e.g. a notes vault) scanned only for leaks."""
    target = Path(target)
    files = _files(target, TEXT_SUFFIXES)
    skills = [p for p in files if p.name == "SKILL.md"]
    problems = [f"{p}: {message}" for p in skills for message in check_frontmatter(p)]
    problems += [f"{p}: {message}" for p in files for message in check_leaks(p, deny)]
    for folder in notes:
        folder = Path(folder)
        if not folder.exists():
            raise FileNotFoundError(folder)
        problems += [f"{p}: {message}" for p in _files(folder, NOTE_SUFFIXES) for message in check_leaks(p, deny)]
    if not skills:
        problems.append(f"{target}: no SKILL.md found")
    warnings = [f"{p}: {message}" for p in skills
                for message in check_triggers(p) + check_portability(p) + check_references(p)]
    return problems, warnings


def lint(target, deny=(), notes=()):
    return lint_all(target, deny, notes)[0]


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="SKILL.md file or folder to scan")
    parser.add_argument("--deny-file", help="one private term per line (names, hosts, projects); keep it out of git")
    parser.add_argument("--notes", action="append", default=[], metavar="DIR",
                        help="also scan a notes folder (Markdown/JSON/JSONL, e.g. a vault export) for leaks; repeatable")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    args = parser.parse_args(argv)
    try:
        deny = []
        if args.deny_file:
            lines = Path(args.deny_file).read_text(encoding="utf-8-sig").splitlines()
            deny = [line.strip() for line in lines if line.strip()]
        if not Path(args.path).exists():
            raise FileNotFoundError(args.path)
        problems, warnings = lint_all(args.path, deny, args.notes)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(problems + [f"warn: {w}" for w in warnings]) or "ok")
    return 1 if problems or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
