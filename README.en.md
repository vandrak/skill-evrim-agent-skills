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

## Tool compatibility

The skill folder follows the Agent Skills format, so one folder works in many agent tools. `kur.py` copies it to the right place (dry run by default, `--yaz` applies, `--baglan` symlinks).

| Tool | User folder | Project folder | Command |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `--hedef codex` |
| Gemini CLI | `~/.gemini/skills` (or `~/.agents/skills`) | `.gemini/skills` (or `.agents/skills`) | `--hedef gemini` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `--hedef cursor` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `--hedef copilot` |
| OpenCode | not verified | `.opencode/skills` | `--hedef opencode --kapsam proje` |
| Shared standard | `~/.agents/skills` | `.agents/skills` | `--hedef agents` |

Folders were checked against each tool's official skills documentation (2026-12-09). The lint prints `warn:` lines for portability: tool-specific tool names (`Bash tool`, `mcp__...`), fixed `~/.claude` paths, frontmatter fields outside the Agent Skills spec, missing trigger phrases, one-language triggers, references to `scripts/...` files that do not exist. Warnings keep exit code 0; `--strict` fails on them. Agent instructions: `AGENTS.md`.

## Drift check

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0
```

Compares an installed copy with its source: `ayni` (same), `guvenli` (no local edits, source is newer), `yardimci` (only helper files differ), `yerel-degisik` (read the diff first). Read-only; exit 0 only for `ayni`. `--fark` prints a unified diff.

## Use with Obsidian

Vault notes can be skill evidence (for example the output of `obsidian-aktar` from the `hata-hafizasi` project):

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <vault> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <draft> --kasa <vault> --kaynak C001,C002
python skills/skill-evrim/scripts/lint_skill.py <draft> --notes <vault>
```

`kanit` selects notes by `tags`/`alan` properties and prints a linked evidence list with candidate groups (secret-looking text is masked). `kart` writes a "Skill Kartı - name" note into the vault (name, triggers, `[[links]]` to source notes; everything under `## Notlar` is yours). `--notes` scans a notes folder for leaks (`.obsidian` and `.trash` are skipped).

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
