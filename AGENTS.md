# AGENTS.md - skill-evrim (tool-agnostic agent instructions)

![Python stdlib](https://img.shields.io/badge/python-3.9%2B%20stdlib-3776AB) ![Security rules](https://img.shields.io/badge/security%20rules-6-D97706) [![Release](https://img.shields.io/github/v/release/vandrak/skill-evrim-agent-skills)](https://github.com/vandrak/skill-evrim-agent-skills/releases) ![License](https://img.shields.io/badge/license-MIT-green)

This repository holds one Agent Skills folder (skills/skill-evrim) and Python standard-library scripts. It works the same in any coding agent that can read files and run shell commands.

## What to do

- To turn evidence (corrections, repeated work, error-memory records, vault notes, documents) into a skill draft, follow skills/skill-evrim/SKILL.md.
- Before sharing any skill: python skills/skill-evrim/scripts/lint_skill.py <skill folder> (add --notes <notes folder> for source notes, --deny-file <file> for private terms). Fix every problem; read every warn: line.
- Check trigger collisions and run offline eval when needed: python skills/skill-evrim/scripts/lint_skill.py <folder-with-skills> --eval cases.json --min-eval 80.
- To share a skill: set metadata.version in its frontmatter, then python skills/skill-evrim/scripts/paketle.py <skill folder> --cikti dist (refuses until the lint is clean); verify with --dogrula <zip>. Add --score to the lint to see how well the description works as a trigger text; --format sarif or --format json for CI.
- After installing or before publishing: python skills/skill-evrim/scripts/drift.py <installed folder> <source folder>.
- Install for a tool: python kur.py --hedef <claude|codex|gemini|cursor|copilot|opencode|agents> (dry run), then add --yaz.

## Security lint rules (6)

![Security lint](docs/img/security-lint.svg)

| Rule | What it catches |
|---|---|
| sec-bidi-unicode | Hidden bidi / zero-width Unicode character (instruction hiding) |
| sec-prompt-injection | Prompt injection / instruction override text |
| sec-pipe-to-shell | Download piped directly to a shell/interpreter (RCE risk) |
| sec-encoded-exec | Encoded payload execution (base64 / encoded command) |
| sec-exfil-env | Exfiltration of secrets/env/SSH/AWS material |
| sec-hidden-html | HTML comment hiding suspicious instruction-like content |

`trigger-collision` warns when two skills share trigger phrases (common phrase or Jaccard >= 0.6). `--eval <cases.json>` runs offline prompt-to-skill matching; `--min-eval N` (default 80) fails below threshold.

## Rules

- Do not install a draft or edit an existing skill without the user's explicit approval.
- Never put secrets, personal paths, e-mail addresses or private names into a skill, a note or a record. The lint is a pattern check, not a guarantee.
- When something fails, search the error memory first if one is installed; save lasting fixes there.
- Tests: python -X utf8 -m unittest discover -s tests.
