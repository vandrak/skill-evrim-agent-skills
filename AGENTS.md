# AGENTS.md — skill-evrim (tool-agnostic agent instructions)

This repository holds one Agent Skills folder (`skills/skill-evrim`) and Python standard-library scripts. It works the same in any coding agent that can read files and run shell commands.

## What to do

- To turn evidence (corrections, repeated work, error-memory records, vault notes, documents) into a skill draft, follow `skills/skill-evrim/SKILL.md`.
- Before sharing any skill: `python skills/skill-evrim/scripts/lint_skill.py <skill folder>` (add `--notes <notes folder>` for source notes, `--deny-file <file>` for private terms). Fix every problem; read every `warn:` line.
- To share a skill: set `metadata.version` in its frontmatter, then `python skills/skill-evrim/scripts/paketle.py <skill folder> --cikti dist` (refuses until the lint is clean); verify with `--dogrula <zip>`. Add `--score` to the lint to see how well the description works as a trigger text; `--format sarif` or `--format json` for CI.
- After installing or before publishing: `python skills/skill-evrim/scripts/drift.py <installed folder> <source folder>`.
- Install for a tool: `python kur.py --hedef <claude|codex|gemini|cursor|copilot|opencode|agents>` (dry run), then add `--yaz`.

## Rules

- Do not install a draft or edit an existing skill without the user's explicit approval.
- Never put secrets, personal paths, e-mail addresses or private names into a skill, a note or a record. The lint is a pattern check, not a guarantee.
- When something fails, search the error memory first if one is installed; save lasting fixes there.
- Tests: `python -X utf8 -m unittest discover -s tests`.
