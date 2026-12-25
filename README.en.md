<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim: draft agent skills from evidence, lint them before you share, and package them

**English** | [Türkçe](README.md) · Version 1.0.0 · [Changelog](CHANGELOG.md)

**skill-evrim** is an agent skill that turns real user corrections, repeated workflows, error-memory records, notes from a Markdown vault (Obsidian-style) and technical documents into a short, evidence-backed `SKILL.md` draft. It ships with four Python standard-library scripts: `lint_skill.py` checks a draft against the [Agent Skills specification](https://agentskills.io/specification), for secrets and personal data, tool portability and broken file references; `paketle.py` packs a skill into a versioned zip; `drift.py` tells you whether an installed copy has diverged from its source; `vault_kanit.py` builds an evidence list from a notes vault.

It works with Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI, OpenCode and any other agent that reads the `.agents/skills` folder.

![Evidence, SKILL.md draft, lint and package](docs/img/overview.en.svg)

![Sample lint_skill.py output](docs/img/demo.svg)

## Contents

- [How does a session become a skill?](#how-does-a-session-become-a-skill)
- [Install](#install)
- [Quick start](#quick-start)
- [Command reference](#command-reference)
- [Which agents does it support?](#which-agents-does-it-support)
- [Limitations](#limitations)
- [FAQ](#faq)
- [Tests](#tests)
- [Author](#author)
- [License](#license)

## How does a session become a skill?

The skill follows the steps in `skills/skill-evrim/SKILL.md`:

1. **Collect evidence.** Only what happened counts: a correction the user made, a sequence repeated twice or more, a decision, a rule in the source document, notes the user wrote. Each rule gets a one-line source. A rule without a source is not written.
2. **Reduce.** From a document keep the decision tree, the thresholds and the verification command. One instruction per sentence.
3. **Choose the form.** A script for identical mechanical steps, an instruction for judgment, a note for a single fact.
4. **Write the draft.** `name` equals the folder name. The quoted `description` says what the skill does and which phrases trigger it. The body has no tool-specific tool names or fixed home paths.
5. **Gate.** `lint_skill.py` scans the draft and scores the description as a trigger text. Every file of a third-party skill is read before anything runs. The draft and its evidence are shown to the user.
6. **Approve, then package.** The skill never installs a draft or edits an existing skill without explicit approval. A skill to be shared is packed with `paketle.py` into a versioned zip.

## Install

Requires Python 3.9 or newer. No other packages.

```bash
git clone https://github.com/vandrak/skill-evrim-agent-skills
cd skill-evrim-agent-skills
python kur.py --hedef claude          # dry run: prints the plan, copies nothing
python kur.py --hedef claude --yaz    # copies
```

Use `claude`, `codex`, `gemini`, `cursor`, `copilot`, `opencode` or `agents` for `--hedef`. Add `--kapsam proje --proje-dizin <dir>` to install into a project and `--baglan` for a symlink instead of a copy. If the target holds a different copy, `kur.py` leaves it alone; with `--uzerine` the old one moves next to it as `skill-evrim.bak-<time>`.

Manual install works too. Copy `skills/skill-evrim` into the agent's skills folder:

```bash
cp -r skills/skill-evrim ~/.claude/skills/
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skills\skill-evrim "$HOME\.claude\skills\"
```

The repository is called `skill-evrim-agent-skills`; the skill and its folder are `skill-evrim`.

## Quick start

After installing, tell your agent one of:

- "Turn this session into a skill."
- "Turn this document into a skill."
- "Make a skill from my notes."
- "Check my skill before I publish it."
- "Package my skill."

You can run the scripts yourself:

```bash
python skills/skill-evrim/scripts/lint_skill.py my-draft --score
python skills/skill-evrim/scripts/paketle.py my-draft --cikti dist
```

Exit codes: `0` clean, `1` findings, `2` read error.

## Command reference

### lint_skill.py

```bash
python skills/skill-evrim/scripts/lint_skill.py <SKILL.md or folder> [options]
```

| Option | Effect |
|---|---|
| `--score` | Prints the trigger score (0-100) of each `description`, with what is missing. |
| `--min-score N` | Treats a score below N as a problem. |
| `--strict` | Warnings fail the run too. |
| `--format text\|json\|sarif` | Output format. SARIF 2.1.0 suits code-scanning viewers such as GitHub's. |
| `--deny-file <file>` | One private term per line (names, hosts, project names). Keep the file out of git. Matched values are never printed. |
| `--notes <folder>` | Also scan source notes for leaks (repeatable). |

A folder holding several skills is scanned in one run.

**Problems** (exit 1): missing frontmatter; a 
ame with characters other than lowercase letters, digits and single hyphens, a leading or trailing hyphen, more than 64 characters, or a mismatch with the folder; an empty or over-1024-character description; an unquoted :  in description; angle brackets; compatibility over 500 characters; metadata that is not a map; a SKILL.md over 500 lines; secret patterns (private key, AWS key, GitHub token, API key, JWT, assigned password); personal folder paths, private IPs, e-mail addresses; your --deny-file terms; security rules (sec-bidi-unicode, sec-prompt-injection, sec-pipe-to-shell, sec-encoded-exec, sec-exfil-env, sec-hidden-html).

**Security rules (6):**

| Rule | What it catches |
|---|---|
| sec-bidi-unicode | Hidden bidi / zero-width Unicode character (instruction hiding) |
| sec-prompt-injection | Prompt injection / instruction override text |
| sec-pipe-to-shell | Download piped directly to a shell/interpreter (RCE risk) |
| sec-encoded-exec | Encoded payload execution (base64 / encoded command) |
| sec-exfil-env | Exfiltration of secrets/env/SSH/AWS material |
| sec-hidden-html | HTML comment hiding suspicious instruction-like content |

`trigger-collision` warning: fires when two skills share trigger phrases (common phrase or Jaccard >= 0.6). `--eval` mode: runs offline prompt-to-skill matching.

```bash
python skills/skill-evrim/scripts/lint_skill.py skills/ --score --strict
python skills/skill-evrim/scripts/lint_skill.py skills/ --eval tests/eval-cases.json --min-eval 80
```

**Warnings** (`warn:`, failures with `--strict`): no trigger phrases, or triggers in one language only; tool-specific tool names or fixed paths such as `~/.claude`; frontmatter fields outside the specification; references to files that do not exist (Markdown links or `scripts/…`, `references/…`); references that leave the skill folder; a reference file that links on to another file; a body over about 5000 tokens; a `metadata.version` that is not a semantic version; `allowed-tools` written as a list.

Every finding has a stable rule id (`name-format`, `ref-missing`, `leak-github-token` and so on). JSON and SARIF output carry the id, file and line.

**The trigger score** rates the `description` as text an agent matches against: length, a "Triggers:" or "Use when" part, at least three concrete trigger phrases, a statement of what the skill does before the triggers, triggers in two languages, and the absence of vague words and first person. The score is a hint, not a rule; the criteria are plain in the code.

### paketle.py

```bash
python skills/skill-evrim/scripts/paketle.py <skill folder> [--cikti dist] [--strict] [--deny-file file]
python skills/skill-evrim/scripts/paketle.py --dogrula dist/skill-evrim-1.0.0.zip
```

`SKILL.md` needs `version: "1.2.3"` under `metadata:`. Packing stops if the lint is not clean or the version is not a semantic version. The result is `<name>-<version>.zip` with the skill folder as its only top-level directory. Files are sorted and carry a fixed timestamp, so the same input gives the same bytes and the same SHA-256. `__pycache__`, `.git`, `.pyc` files and symlinks stay out. `--dogrula` checks an existing archive: layout, `SKILL.md`, name-to-folder match and unsafe member names (`..`, absolute paths).

### drift.py

Compares an installed copy with its source and prints one of four classes:

| Class | Meaning |
|---|---|
| `ayni` | Same as the source. |
| `guvenli` | Equal to the base version, source is newer: safe to update. |
| `yardimci` | Only helper files differ. |
| `yerel-degisik` | Local edits: read the diff first. |

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0.0
```

`drift.py` only reads. Exit code 0 only for `ayni`. `--fark` prints a unified diff, `--json` machine-readable output.

### vault_kanit.py

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <vault> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <draft> --kasa <vault> --kaynak C001,C002
```

`kanit` selects notes by their `tags` or `alan` property and prints a linked evidence list plus candidate groups. A group of three or more notes, or a note reused three or more times, is flagged. Secret-looking text is masked. `kart` writes a "Skill Kartı - name" note into the vault with the skill name, triggers and links to the source notes. The `## Notlar` section is yours.

### kur.py

`--hedef`, `--kapsam kullanici|proje`, `--proje-dizin`, `--baglan`, `--uzerine`, `--yaz`. Nothing is copied without `--yaz`.

## Which agents does it support?

The skill folder follows the Agent Skills format. Any agent that reads `SKILL.md` and can run a shell command can use it. Folders were checked against each tool's official skills documentation (OpenCode included, 2026-12-10). The installer was run on Windows; on other systems the paths follow the documentation and were not tried.

| Tool | User folder | Project folder | Command |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef codex --yaz` |
| Gemini CLI | `~/.gemini/skills` (or `~/.agents/skills`) | `.gemini/skills` (or `.agents/skills`) | `python kur.py --hedef gemini --yaz` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `python kur.py --hedef cursor --yaz` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `python kur.py --hedef copilot --yaz` |
| OpenCode | `~/.config/opencode/skills` (also reads `~/.claude/skills`, `~/.agents/skills`) | `.opencode/skills` (also `.claude/skills`, `.agents/skills`) | `python kur.py --hedef opencode --yaz` |
| Shared standard | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef agents --yaz` |

If your tool reads `AGENTS.md`, the `AGENTS.md` in this repository describes the same workflow without naming any tool.

## Limitations

- The checks are pattern based. They do not detect a malicious instruction or malicious code, and `ok` does not mean safe. Read a third-party skill before you install it.
- There is no full YAML parser. Frontmatter supports plain fields, `>`/`|` blocks and a one-level `metadata` map; deeper nesting is ignored.
- Secret and personal-data patterns cover common shapes. They cannot promise to find every secret.
- Token counts are a rough estimate (characters divided by four).
- The trigger score does not measure which skill an agent will actually pick. It shows whether the description is fit for matching.
- Tested on Windows with Python 3.14. macOS, Linux and Python 3.9–3.13 were not tried.

## FAQ

### Does skill-evrim install skills on its own?

No. It writes a draft and shows it with its evidence. Installing or changing a skill needs explicit approval. `kur.py` is a dry run by default.

### Does it write a rule without a source?

No. Each rule carries a one-line source.

### What should I check before publishing a skill?

Run `lint_skill.py --score --strict`, search for your own names, hosts and project names with `--deny-file`, then read the files yourself. Pack the version you share with `paketle.py` and check it with `--dogrula`.

### Can I use it in CI?

Yes. Upload the `--format sarif` output to a code-scanning view, or process `--format json` in your own script. Exit codes are fixed.

### Does it need extra packages?

No. The scripts use only the Python standard library.

## Tests

```bash
python -X utf8 -m unittest discover -s tests
```

45 tests pass on Python 3.14. Use `python3` if `python` is missing.

## Other tools

Open-source tools for AI coding agents by the same author:

- [turkcelint](https://github.com/vandrak/turkcelint): Catches an AI rewrite of Turkish text that changed a number, date, negation or obligation.
- [turkce-tetik](https://github.com/vandrak/turkce-tetik): Dependency-free hook that matches a Turkish prompt to the installed skill that fits.
- [hata-hafizasi-agent-memory](https://github.com/vandrak/hata-hafizasi-agent-memory): Local error memory for agents: records error, root cause and fix, shows them when the error returns.
- [oturum-devir-agent-handoff](https://github.com/vandrak/oturum-devir-agent-handoff): Lets another session or agent tool pick up where one stopped, through HANDOFF.md.
- [t3-orkestra-multi-agent](https://github.com/vandrak/t3-orkestra-multi-agent): Cost-aware multi-agent orchestration: delegation rules, fallback chains, plan check, worktree lanes.
- [bayt-kanitli-re-reverse-engineering](https://github.com/vandrak/bayt-kanitli-re-reverse-engineering): Verifies agents' reverse-engineering claims (offsets, structs, checksums) against the file's bytes.
- [kisa-video-kurgu-ffmpeg-shorts](https://github.com/vandrak/kisa-video-kurgu-ffmpeg-shorts): Skill and CLI that edit vertical shorts (Shorts, Reels) with ffmpeg, no GPU needed.

## Author

Built by [Süleyman Arif Gürü](https://www.sektorpostasi.com/yazarlar/suleyman-arif-guru/), a digital marketing and SEO specialist. He writes about Turkish SEO, AI search and measurement on [Sektör Postası](https://www.sektorpostasi.com/); more tools at [github.com/vandrak](https://github.com/vandrak).

## License

[MIT License](LICENSE)
