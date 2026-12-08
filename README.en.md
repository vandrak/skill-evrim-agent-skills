<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim

**A skill that drafts small skills from real corrections, plus a Python CLI that checks them before sharing.**

[Türkçe](README.md)

The skill asks for a source behind every rule and installs nothing without approval. `lint_skill.py` finds frontmatter errors, secret patterns, personal home paths, private IPs and e-mail addresses.

![Evidence → SKILL.md draft → Lint + approval](docs/img/overview.en.svg)

## Install

Copy `skills/skill-evrim` into your agent's skill folder:

```bash
git clone https://github.com/vandrak/skill-evrim
mkdir -p ~/.claude/skills ~/.agents/skills
cp -r skill-evrim/skills/skill-evrim ~/.claude/skills/    # Claude Code
cp -r skill-evrim/skills/skill-evrim ~/.agents/skills/    # agents reading ~/.agents/skills (e.g. Codex)
```

Windows PowerShell:

```powershell
git clone https://github.com/vandrak/skill-evrim
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skill-evrim\skills\skill-evrim "$HOME\.claude\skills\"
```

Then say "make a skill from this session" or "check my skill before publishing".

Requirements: Python 3.8+ (standard library only).

## Command line

```bash
python skills/skill-evrim/scripts/lint_skill.py my-skill-folder
python skills/skill-evrim/scripts/lint_skill.py . --deny-file ~/private-terms.txt
```

`--deny-file` takes one private term per line (names, hosts, projects). Keep it out of the repo. Matched values are never printed. Exit code: `0` clean, `1` findings, `2` read error.

## Limits

- Pattern based. It does not detect malicious instructions or code.
- Not a full YAML parser.
- "ok" does not mean safe. Read the files before you share them.

## Tests

```bash
python -m unittest discover -s tests
```

Run on Windows with Python 3.14. Not tried on macOS or Linux; use `python3` if `python` is missing.

## License

MIT
