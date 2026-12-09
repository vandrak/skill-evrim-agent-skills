<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim: draft agent skills from sessions and notes, and lint them before you share

**English** | [Türkçe](README.md)

**skill-evrim** is an agent skill that turns real user corrections, repeated workflows, error-memory records, notes from a Markdown notes vault (Obsidian-style) and technical documents into a short, evidence-backed `SKILL.md` draft. It ships with three Python standard-library scripts: `lint_skill.py` checks a draft for secrets, personal data and cross-tool portability, `drift.py` tells you whether an installed copy has diverged from its source, and `vault_kanit.py` builds an evidence list from a notes vault. It works with agents that read `SKILL.md`, such as Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI and OpenCode.

![Evidence → SKILL.md draft → Lint + approval](docs/img/overview.en.svg)

## Contents

- [How does skill-evrim turn a session into a skill?](#how-does-skill-evrim-turn-a-session-into-a-skill)
- [Which coding agents does it support?](#which-coding-agents-does-it-support)
- [How do I install it?](#how-do-i-install-it)
- [Quick usage example](#quick-usage-example)
- [How do I lint a skill before sharing it?](#how-do-i-lint-a-skill-before-sharing-it)
- [How do I check whether an installed skill has drifted?](#how-do-i-check-whether-an-installed-skill-has-drifted)
- [Collecting evidence from an Obsidian vault](#collecting-evidence-from-an-obsidian-vault)
- [Limitations](#limitations)
- [FAQ](#faq)
- [Tests](#tests)
- [License](#license)

## How does skill-evrim turn a session into a skill?

The skill follows six steps in `skills/skill-evrim/SKILL.md`:

1. **Collect evidence.** Only things that happened count: a correction the user made, a sequence repeated twice or more, a decision that was taken, a rule stated in a source document, or notes the user wrote. Every rule gets a one-line source; a rule without a source is not written.
2. **Reduce.** From a document it keeps only the decision tree, the thresholds and the verification command. One instruction per sentence.
3. **Choose the form.** A script for the same mechanical steps every time, an instruction when judgment is needed, a note for a single fact.
4. **Write the draft.** `name` equals the folder name; a quoted `description` says what the skill does and which phrases trigger it. The text avoids one tool's tool names and fixed home paths.
5. **Gate.** `lint_skill.py` runs; a third-party skill has every file read before anything is run. The draft and its evidence are shown to the user.
6. **Ask for approval.** The skill does not install the draft or edit an existing skill without the user's explicit approval.

## Which coding agents does it support?

The skill folder uses the Agent Skills format, so any agent that can read `SKILL.md` and run shell commands can use the same folder. `kur.py` copies it into each tool's skills directory. The directories were checked against each tool's official skills documentation on 2026-12-09.

| Tool | User folder | Project folder | Command |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef codex --yaz` |
| Gemini CLI | `~/.gemini/skills` (or `~/.agents/skills`) | `.gemini/skills` (or `.agents/skills`) | `python kur.py --hedef gemini --yaz` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `python kur.py --hedef cursor --yaz` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `python kur.py --hedef copilot --yaz` |
| OpenCode | not verified | `.opencode/skills` | `python kur.py --hedef opencode --kapsam proje --yaz` |
| Shared standard | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef agents --yaz` |

For any other agent that reads `AGENTS.md`, the `AGENTS.md` in this repository describes the same workflow in a tool-neutral way. (The `--hedef`, `--kapsam` and `--yaz` flags are Turkish words: target, scope, write.)

## How do I install it?

Requirements: Python 3.8 or newer. No other packages.

```bash
git clone https://github.com/vandrak/skill-evrim-agent-skills
cd skill-evrim-agent-skills
python kur.py --hedef claude          # dry run: prints the plan, copies nothing
python kur.py --hedef claude --yaz    # copies the skill
```

Replace `claude` with `codex`, `gemini`, `cursor`, `copilot`, `opencode` or `agents`. Use `--kapsam proje --proje-dizin <dir>` to install into a project, and `--baglan` to create a symlink instead of a copy. If a different copy already exists at the target, `kur.py` will not overwrite it; with `--uzerine` it moves the old one next to it as `skill-evrim.bak-<time>`.

You can also install by hand: copy `skills/skill-evrim` into your agent's skills directory.

```bash
cp -r skills/skill-evrim ~/.claude/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skills\skill-evrim "$HOME\.claude\skills\"
```

Note: the GitHub repository is named `skill-evrim-agent-skills`; the skill itself and its folder stay `skill-evrim`.

## Quick usage example

After installing, tell your agent one of:

- "Make a skill from this session."
- "Turn this document into a skill."
- "Turn these notes into a skill."
- "Check my skill before publishing."

The agent lists the evidence, writes the draft, runs `lint_skill.py` and presents the result for your approval. You can also run the check yourself:

```bash
python skills/skill-evrim/scripts/lint_skill.py my-draft-folder
```

Exit code: `0` clean, `1` findings, `2` read error.

## How do I lint a skill before sharing it?

`lint_skill.py` scans a `SKILL.md` file or a folder. These findings are errors (exit code 1):

- broken frontmatter: missing `---` block, a `name` that is not lowercase-hyphen or differs from the folder name, a missing `description` or one over 1024 characters, an unquoted `description` containing `: `, angle brackets;
- a `SKILL.md` over 500 lines;
- secret patterns: private keys, AWS keys, GitHub tokens, API keys, JWTs, assigned password or token values;
- personal home paths, private network IP addresses and e-mail addresses;
- private terms you list with `--deny-file` (names, hosts, project names). The file takes one term per line; keep it out of the repository. Matched values are never printed.

Warnings start with `warn:` and do not change the exit code unless you pass `--strict`. They cover cross-tool portability: tool-specific tool names (`Bash tool`, `mcp__…`), fixed `~/.claude` paths, frontmatter fields outside the Agent Skills spec, missing trigger phrases, one-language triggers, and references to `scripts/…` files that do not exist.

```bash
python skills/skill-evrim/scripts/lint_skill.py . --deny-file ~/private-terms.txt
python skills/skill-evrim/scripts/lint_skill.py my-draft --notes notes-folder   # also scan source notes for leaks
```

## How do I check whether an installed skill has drifted?

`drift.py` compares an installed copy with the source folder and prints one of four classes:

| Class | Meaning |
|---|---|
| `ayni` | The installed copy is identical to the source. |
| `guvenli` | The installed copy equals the base version and the source is newer: safe to update. |
| `yardimci` | Only helper files differ. |
| `yerel-degisik` | The installed copy has local edits: review the diff first. |

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0
```

`drift.py` is read-only. The exit code is 0 only for `ayni`. `--fark` prints a unified diff and `--json` gives machine-readable output.

## Collecting evidence from an Obsidian vault

A vault of Markdown notes with YAML properties can serve as skill evidence. `vault_kanit.py` has two commands:

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <vault> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <draft> --kasa <vault> --kaynak C001,C002
```

`kanit` selects notes by their `tags` or `alan` property and prints a linked evidence list plus candidate groups. A group is flagged as a candidate when it has three or more notes, or when one note was reused three or more times. Secret-looking text is masked. `kart` writes a "Skill Kartı - name" note into the vault with the skill name, its triggers and links to the source notes; the `## Notlar` section of that note is yours.

## Limitations

- The checks are pattern-based. They do not detect a malicious instruction or malicious code.
- It is not a full YAML parser; frontmatter is read line by line.
- An `ok` result does not mean a skill is safe. Read a third-party skill's files before installing it.
- The secret and personal-data patterns cover common forms; they are not guaranteed to find every private detail.
- OpenCode's user-level folder could not be verified from official documentation, so only project scope is supported there.
- Tested on Windows with Python 3.14. Not tested on macOS or Linux.

## FAQ

### Does skill-evrim install skills on its own?

No. It writes a draft and shows it with its evidence, then waits for explicit approval before installing it or changing an existing skill. `kur.py` is also a dry run by default and copies nothing without `--yaz`.

### Will it write a rule that has no source?

No. Each rule gets a one-line source note. A rule without a source stays out of the draft.

### What should I check before publishing my skill on GitHub?

Run `lint_skill.py` to check frontmatter, secret patterns, personal home paths, private IPs and e-mail addresses. Put your own names, hosts and project names in a `--deny-file` file and scan for them too. Then read the files yourself, since the tool is pattern-based.

### Which AI coding agents can I use it with?

Any agent that reads `SKILL.md` and can run shell commands. `kur.py` knows the install paths for Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI, OpenCode and the shared `.agents/skills` directory.

### Does it need extra Python packages?

No. The scripts use only the Python standard library; Python 3.8 or newer is enough.

## Tests

```bash
python -X utf8 -m unittest discover -s tests
```

25 tests passed on Python 3.14. Use `python3` if `python` is not available.

## License

[MIT](LICENSE)
