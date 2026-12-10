#!/usr/bin/env python3
"""Check SKILL.md drafts before sharing: spec conformance, secrets, personal data, portability. Standard library only.

Problems (exit 1): broken frontmatter (name, description, compatibility, metadata type), secrets, personal paths,
private IPs, e-mail addresses, denied terms.
Warnings (printed as `warn:`; exit 1 only with --strict): missing trigger phrases, one-language triggers,
tool-specific tool names or paths, frontmatter fields outside the Agent Skills spec, broken or too deep file
references, oversized body, malformed `metadata.version`.
Extras: --score rates the description as a trigger text (0-100); --format json|sarif for CI and code scanning.
"""
import argparse
import json
import re
import sys
from pathlib import Path

__version__ = "1.0.0"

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
MD_LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>#]+)(?:#[^)\s]*)?[^)]*\)")
TRIGGER_MARK = re.compile(r"(?i)\b(triggers?|use when|use for|when the user|tetik\w*|dediğinde|istediğinde|ne zaman)\b")
TRIGGER_WORDS = re.compile(r"(?i)\b(triggers?|use when|use for|when the user|tetik\w*|kullan\w*|dediğinde|istediğinde|ne zaman)\b")
TR_HINT = re.compile(r"[çğıöşüÇĞİÖŞÜ]|\b(?:için|ve|bunu|yap|çıkar|denetle|skill'?i|yayınlamadan|tekrarlayan)\b")
EN_HINT = re.compile(r"\b(?:the|and|use|when|make|turn|check|from|into|before|this|your|session|document)\b", re.I)
VAGUE = re.compile(r"(?i)\b(helps? with|various|stuff|things|misc\w*|and more|etc\.?|assists? with|çeşitli|falan)\b")
FIRST_PERSON = re.compile(r"(?i)\b(i can|i will|i help|you can|ben\b)")
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
BODY_TOKEN_LIMIT = 5000  # recommendation of the Agent Skills spec for the SKILL.md body

RULE_HELP = {
    "frontmatter-missing": "SKILL.md must start with a YAML frontmatter block",
    "name-format": "name: lowercase letters, digits and single hyphens, 1-64 characters, no leading or trailing hyphen",
    "name-dir-mismatch": "name must equal the parent folder name",
    "description-quote": "quote a description that contains ': ' or ' #'",
    "description-missing": "description is required",
    "description-length": "description is limited to 1024 characters",
    "description-brackets": "angle brackets are rejected by some upload validators",
    "compatibility-length": "compatibility is limited to 500 characters",
    "metadata-type": "metadata must be a map of string keys to string values",
    "allowed-tools-format": "allowed-tools is a space-separated string",
    "version-format": "metadata.version should be a semantic version (1.2.3)",
    "body-length": "keep SKILL.md under 500 lines",
    "body-tokens": "keep the SKILL.md body under about 5000 tokens",
    "field-outside-spec": "frontmatter field outside the Agent Skills specification",
    "trigger-missing": "description should say when to use the skill",
    "trigger-single-language": "trigger phrases in one language only",
    "tool-name": "tool-specific tool name in the body",
    "tool-path": "tool-specific fixed path in the body",
    "ref-missing": "referenced file does not exist",
    "ref-outside-root": "reference leaves the skill folder",
    "ref-depth": "reference chain deeper than one level",
    "description-score": "description scores low as a trigger text",
    "no-skill-md": "no SKILL.md found",
}


# ---------------------------------------------------------------- frontmatter

def frontmatter(text):
    """Flat `key: raw value` reader (used by vault_kanit for notes). Nested values stay empty."""
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return None
    fields = {}
    for line in match.group(1).splitlines():
        pair = re.match(r"([A-Za-z_-]+):\s*(.*)$", line)
        if pair:
            fields[pair.group(1)] = pair.group(2).strip()
    return fields


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_front(text):
    """Frontmatter reader for SKILL.md: resolves block scalars (`>`, `|`) and one-level maps such as `metadata:`.

    Returns (fields, raw, lines) or None. `fields` holds str, dict (map) or list values; `raw` keeps the
    unresolved scalar text (to see whether a description was quoted); `lines` maps key -> 1-based line number.
    """
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return None
    rows = match.group(1).splitlines()
    fields, raw, lines = {}, {}, {}
    i = 0
    while i < len(rows):
        pair = re.match(r"([A-Za-z_][\w-]*):\s*(.*?)\s*$", rows[i])
        if not pair:
            i += 1
            continue
        key, value = pair.group(1), pair.group(2)
        lines[key] = i + 2
        raw[key] = value
        block = []
        j = i + 1
        while j < len(rows) and (not rows[j].strip() or rows[j][:1] in " \t"):
            block.append(rows[j])
            j += 1
        if re.fullmatch(r"[>|][+-]?", value):
            parts = [b.strip() for b in block]
            fields[key] = (" " if value[0] == ">" else "\n").join(parts).strip()
        elif value == "" and any(b.strip() for b in block):
            items = [b.strip() for b in block if b.strip()]
            if all(item.startswith("- ") for item in items):
                fields[key] = [item[2:].strip() for item in items]
            else:
                mapping = {}
                for item in items:
                    sub = re.match(r"([^:]+):\s*(.*)$", item)
                    if sub:
                        mapping[sub.group(1).strip()] = _unquote(sub.group(2))
                fields[key] = mapping
        else:
            fields[key] = value
            j = i + 1
        i = j
    return fields, raw, lines


def body_of(text):
    match = re.match(r"---\r?\n.*?\r?\n---\r?\n", text, re.S)
    return text[match.end():] if match else text


def _read(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


def description_of(path):
    parsed = parse_front(_read(path))
    value = parsed[0].get("description", "") if parsed else ""
    return _unquote(value) if isinstance(value, str) else ""


# ---------------------------------------------------------------- checks
# Every check returns a list of (rule, message, line-or-None).

def check_frontmatter(skill_file):
    text = _read(skill_file)
    parsed = parse_front(text)
    if parsed is None:
        return [("frontmatter-missing", "frontmatter: missing '---' block", 1)]
    fields, raw, lines = parsed
    found = []
    folder = skill_file.resolve().parent.name
    name = _unquote(fields.get("name", "")) if isinstance(fields.get("name", ""), str) else ""
    if (not re.fullmatch(r"[^\W_]+(?:-[^\W_]+)*", name) or name != name.lower() or len(name) > 64):
        found.append(("name-format", "name: use lowercase letters, digits and single hyphens (no leading, trailing or double hyphen), at most 64 characters", lines.get("name")))
    elif name != folder:
        found.append(("name-dir-mismatch", f"name: '{name}' differs from folder '{folder}'", lines.get("name")))
    raw_description = raw.get("description", "")
    desc = description_of(skill_file)
    if raw_description[:1] not in ("\"", "'", ">", "|") and (": " in raw_description or " #" in raw_description):
        found.append(("description-quote", "description: quote it, an unquoted ': ' or ' #' breaks YAML", lines.get("description")))
    if not desc:
        found.append(("description-missing", "description: missing", lines.get("description")))
    elif len(desc) > 1024:
        found.append(("description-length", "description: longer than 1024 characters", lines.get("description")))
    if "<" in desc or ">" in desc:
        found.append(("description-brackets", "description: angle brackets are rejected by upload validators", lines.get("description")))
    compat = fields.get("compatibility", "")
    if isinstance(compat, str) and len(_unquote(compat)) > 500:
        found.append(("compatibility-length", "compatibility: longer than 500 characters", lines.get("compatibility")))
    meta = fields.get("metadata")
    if meta is not None:
        if not isinstance(meta, dict):
            found.append(("metadata-type", "metadata: must be a map of string keys to string values", lines.get("metadata")))
        elif "version" in meta and not SEMVER.match(meta["version"]):
            found.append(("version-format", f"metadata.version: '{meta['version']}' is not a semantic version (1.2.3)", lines.get("metadata")))
    tools = fields.get("allowed-tools")
    if isinstance(tools, list) or (isinstance(tools, str) and tools.startswith("[")):
        found.append(("allowed-tools-format", "allowed-tools: write one space-separated string, not a YAML list", lines.get("allowed-tools")))
    if len(text.splitlines()) > 500:
        found.append(("body-length", "length: over 500 lines, move detail into reference files", None))
    return found


def check_portability(skill_file):
    """Warnings for skills meant to run in more than one agent tool."""
    text = _read(skill_file)
    parsed = parse_front(text)
    fields = parsed[0] if parsed else {}
    found = []
    extra = sorted(set(fields) - SPEC_FIELDS)
    if extra:
        found.append(("field-outside-spec", "frontmatter: field(s) outside the Agent Skills spec, ignored or rejected by other tools: " + ", ".join(extra), None))
    body = body_of(text) if text.startswith("---") else text
    for number, line in enumerate(body.splitlines(), 1):
        if TOOL_NAME.search(line):
            found.append(("tool-name", f"body line {number}: tool-specific tool name; say what to do ('read the file', 'run the command') instead", None))
        if TOOL_PATH.search(line):
            found.append(("tool-path", f"body line {number}: tool-specific fixed path; use a path relative to the skill folder", None))
    tokens = len(body) // 4
    if tokens > BODY_TOKEN_LIMIT:
        found.append(("body-tokens", f"body: about {tokens} tokens (rough estimate, 4 characters each); the spec recommends under {BODY_TOKEN_LIMIT}", None))
    return found


def check_triggers(skill_file):
    desc = description_of(skill_file)
    if not desc:
        return []
    if not TRIGGER_WORDS.search(desc):
        return [("trigger-missing", "description: no trigger phrases; add 'Triggers: ...' or 'Use when ...' so the agent can match it", None)]
    if bool(TR_HINT.search(desc)) != bool(EN_HINT.search(desc)):
        return [("trigger-single-language", "description: trigger phrases in one language only; add the other (TR + EN) if users write in both", None)]
    return []


def _strip_code_fences(text):
    return re.sub(r"(?s)```.*?```", lambda m: "\n" * m.group(0).count("\n"), text)


def _link_targets(text):
    """Relative file targets mentioned in a Markdown file: inline links plus bare scripts/ references/ assets/ paths."""
    found = []
    for target in MD_LINK.findall(text):
        if re.match(r"(?i)^(?:[a-z][a-z0-9+.-]*:|/|~|\$|\{)", target):
            continue
        found.append(target)
    found += REF_PATH.findall(text)
    return found


def check_references(skill_file):
    base = skill_file.resolve().parent
    text = _read(skill_file)
    found, seen = [], set()
    for target in _link_targets(text):
        if target in seen:
            continue
        seen.add(target)
        resolved = (base / target).resolve()
        try:
            resolved.relative_to(base)
        except ValueError:
            found.append(("ref-outside-root", f"reference: '{target}' points outside the skill folder", None))
            continue
        if not resolved.exists():
            found.append(("ref-missing", f"reference: '{target}' does not exist next to SKILL.md", None))
            continue
        if resolved.is_file() and resolved.suffix.lower() == ".md" and resolved != skill_file.resolve():
            for inner in _link_targets(_strip_code_fences(_read(resolved))):
                inner_path = (resolved.parent / inner).resolve()
                if inner_path.is_file() and inner_path != resolved and inner_path.suffix.lower() == ".md":
                    found.append(("ref-depth", f"reference: '{target}' links on to '{inner}'; keep references one level deep from SKILL.md", None))
                    break
    return found


# ---------------------------------------------------------------- description score

def score_description(desc):
    """Rate a description as a trigger text, 0-100. Returns (score, [what is missing])."""
    score, missing = 0, []
    if 80 <= len(desc) <= 700:
        score += 15
    elif len(desc) >= 40:
        score += 7
        missing.append("length: aim for 80-700 characters")
    else:
        missing.append("length: far too short to match against")
    marker = TRIGGER_MARK.search(desc)
    if marker:
        score += 25
    else:
        missing.append("no 'Triggers:' or 'Use when' part")
    tail = desc[marker.start():] if marker else ""
    phrases = [p for p in re.split(r"[,;]|\.\s", tail.split(":", 1)[-1]) if len(p.strip()) >= 3]
    if len(phrases) >= 3:
        score += 20
    elif phrases:
        score += 10
        missing.append("fewer than 3 trigger phrases")
    else:
        missing.append("no concrete trigger phrases")
    what = desc[:marker.start()] if marker else desc
    if len(what.split()) >= 6:
        score += 15
    else:
        missing.append("say what the skill does before the triggers (6+ words)")
    langs = bool(TR_HINT.search(desc)) + bool(EN_HINT.search(desc))
    if langs == 2:
        score += 10
    else:
        score += 4
        missing.append("triggers in one language only")
    if VAGUE.search(desc):
        missing.append("vague wording (helps with, various, etc.)")
    else:
        score += 10
    if FIRST_PERSON.search(desc):
        missing.append("first person; describe the skill in the third person")
    else:
        score += 5
    return score, missing


# ---------------------------------------------------------------- leaks and walking

def check_leaks(path, deny):
    found = []
    for number, line in enumerate(_read(path).splitlines(), 1):
        kinds = [kind for kind, pattern in LEAKS.items() if re.search(pattern, line)]
        if any(term.casefold() in line.casefold() for term in deny):
            kinds.append("denied term")
        for kind in kinds:
            slug = "leak-" + re.sub(r"[^a-z0-9]+", "-", kind.lower()).strip("-")
            found.append((slug, f"line {number}: possible {kind}", number))
    return found


def _files(target, suffixes):
    if target.is_file():
        return [target]
    return sorted(p for p in target.rglob("*")
                  if p.is_file() and p.suffix.lower() in suffixes and not SKIP_DIRS & set(p.relative_to(target).parts))


def lint_findings(target, deny=(), notes=(), min_score=None):
    """Return (findings, scores). A finding is (level, rule, file, line, message); level is 'error' or 'warning'."""
    target = Path(target)
    files = _files(target, TEXT_SUFFIXES)
    skills = [p for p in files if p.name == "SKILL.md"]
    findings, scores = [], {}

    def add(level, path, items):
        findings.extend((level, rule, str(path), line, message) for rule, message, line in items)

    for p in skills:
        add("error", p, check_frontmatter(p))
    for p in files:
        add("error", p, check_leaks(p, deny))
    for folder in notes:
        folder = Path(folder)
        if not folder.exists():
            raise FileNotFoundError(folder)
        for p in _files(folder, NOTE_SUFFIXES):
            add("error", p, check_leaks(p, deny))
    if not skills:
        findings.append(("error", "no-skill-md", str(target), None, "no SKILL.md found"))
    for p in skills:
        add("warning", p, check_triggers(p) + check_portability(p) + check_references(p))
        value, missing = score_description(description_of(p))
        scores[str(p)] = {"score": value, "missing": missing}
        if min_score is not None and value < min_score:
            findings.append(("error", "description-score", str(p), None, f"description: trigger score {value}/100 is below {min_score}"))
    return findings, scores


def lint_all(target, deny=(), notes=()):
    """Return (problems, warnings) as text lines. `notes` are extra folders (e.g. a notes vault) scanned only for leaks."""
    findings, _ = lint_findings(target, deny, notes)
    problems = [f"{f}: {m}" for lvl, _, f, _, m in findings if lvl == "error"]
    warnings = [f"{f}: {m}" for lvl, _, f, _, m in findings if lvl == "warning"]
    return problems, warnings


def lint(target, deny=(), notes=()):
    return lint_all(target, deny, notes)[0]


# ---------------------------------------------------------------- output formats

def _uri(path):
    p = Path(path)
    try:
        return p.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def to_json(findings, scores):
    items = [{"level": lvl, "rule": rule, "file": _uri(f), "line": line, "message": msg}
             for lvl, rule, f, line, msg in findings]
    return json.dumps({"tool": "skill-evrim-lint", "version": __version__,
                       "errors": sum(i["level"] == "error" for i in items),
                       "warnings": sum(i["level"] == "warning" for i in items),
                       "findings": items,
                       "scores": {_uri(k): v for k, v in scores.items()}}, ensure_ascii=False, indent=2)


def to_sarif(findings):
    """SARIF 2.1.0 for GitHub code scanning and other viewers. Messages never contain the matched secret."""
    rule_ids = sorted({rule for _, rule, _, _, _ in findings})
    results = []
    for lvl, rule, f, line, msg in findings:
        location = {"artifactLocation": {"uri": _uri(f)}}
        if line:
            location["region"] = {"startLine": line}
        results.append({"ruleId": rule, "level": "error" if lvl == "error" else "warning",
                        "message": {"text": msg}, "locations": [{"physicalLocation": location}]})
    def _help(rule):
        if rule.startswith("leak-"):
            return "possible secret, personal data or denied term (the matched value is never printed)"
        return RULE_HELP.get(rule, rule.replace("-", " "))

    rules = [{"id": r, "shortDescription": {"text": _help(r)}} for r in rule_ids]
    return json.dumps({
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "skill-evrim-lint", "version": __version__, "rules": rules}}, "results": results}],
    }, ensure_ascii=False, indent=2)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="SKILL.md file or folder to scan (a folder holding many skills is scanned in one run)")
    parser.add_argument("--deny-file", help="one private term per line (names, hosts, projects); keep it out of git")
    parser.add_argument("--notes", action="append", default=[], metavar="DIR",
                        help="also scan a notes folder (Markdown/JSON/JSONL, e.g. a vault export) for leaks; repeatable")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--score", action="store_true", help="print the trigger score (0-100) of each description")
    parser.add_argument("--min-score", type=int, metavar="N", help="treat a trigger score below N as a problem")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        deny = []
        if args.deny_file:
            lines = Path(args.deny_file).read_text(encoding="utf-8-sig").splitlines()
            deny = [line.strip() for line in lines if line.strip()]
        if not Path(args.path).exists():
            raise FileNotFoundError(args.path)
        findings, scores = lint_findings(args.path, deny, args.notes, args.min_score)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    errors = [f for f in findings if f[0] == "error"]
    warnings = [f for f in findings if f[0] == "warning"]
    if args.format == "json":
        print(to_json(findings, scores))
    elif args.format == "sarif":
        print(to_sarif(findings))
    else:
        out = [f"{f}: {m}" for _, _, f, _, m in errors] + [f"warn: {f}: {m}" for _, _, f, _, m in warnings]
        if args.score:
            for path, info in scores.items():
                hint = f" ({'; '.join(info['missing'])})" if info["missing"] else ""
                out.append(f"score: {path}: {info['score']}/100{hint}")
        print("\n".join(out) or "ok")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
