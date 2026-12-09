---
name: skill-evrim
description: "Turns real session corrections, repeated workflows, error-memory records, notes from a notes vault or technical documents into a small, evidence-based skill draft, then lints it for secrets, personal data and portability across agent tools, and checks an installed copy for drift. Triggers: make this a skill, learn from this session, turn this document into a skill, turn these notes into a skill, check my skill before publishing, has my installed skill drifted, bunu skill yap, tekrarlayan işten skill çıkar, notlardan skill çıkar, skill'i yayınlamadan denetle."
---

# Skill evolution

Answer in the user's language. Works the same in any agent that reads `SKILL.md` and can run a shell command.

Scripts live in this skill's `scripts/` folder (Python standard library only):
`LINT` = `scripts/lint_skill.py`, `DRIFT` = `scripts/drift.py`, `VAULT` = `scripts/vault_kanit.py`.

## 1. Collect evidence

Use only what happened: a correction the user made, a sequence repeated twice or more, a decision that was taken, a rule stated in the source document, or notes the user wrote.
For each rule note its source in one line. No source, no rule.

Notes vault (a folder of Markdown notes with YAML properties): select notes by property, then list them as evidence.
`python VAULT kanit --kasa <vault> --tag <tag> [--alan <field>] [--min 3]`
The list holds note links, titles and a candidate flag (3 or more notes in one group, or a note reused 3 or more times). Secret-looking text is masked.

## 2. Reduce

From a document keep only the decision tree, the thresholds and the verification command.
One instruction per sentence. Short imperative sentences. Delete vague adjectives and filler.

## 3. Choose the form

- Same mechanical steps every time: write a script, and let the skill call it.
- Judgment needed: write the instruction.
- A single fact: save a note, not a skill.

## 4. Write the draft

`<name>/SKILL.md` with `name` (equals the folder, lowercase-hyphen) and a quoted `description` that says what it does and which user phrases trigger it, in every language the user writes in.
Use neutral wording ("read the file", "run the command"), not one tool's tool names or fixed home paths. Keep frontmatter to the standard fields (name, description, license, compatibility, metadata, allowed-tools).
End with a verification step that can fail.
Optional card for a notes vault: `python VAULT kart --skill <draft folder> --kasa <vault> --kaynak <note1,note2>` writes a note with the skill name, triggers and links to the source notes.

## 5. Gate

1. `python LINT <draft folder>`. Add `--deny-file <file>` with private names, hosts and project names when the skill will be shared. Add `--notes <vault folder>` to scan the source notes for leaks too. `warn:` lines are portability and trigger advice; `--strict` turns them into failures.
2. Skill from a third party: read every file before running anything. Also run a skill security scanner if one is installed.
3. Show the draft and its evidence. Do not install it or edit an existing skill without explicit approval.

## 6. After install or before publishing: drift

`python DRIFT <installed skill folder> <source skill folder> [--taban-ref <git ref>]` classifies the installed copy: `ayni` (same as source), `guvenli` (local copy equals the base version, source is newer: safe to update), `yardimci` (only helper files differ), `yerel-degisik` (local edits: review the diff first). Exit 0 only for `ayni`.

## 7. When something fails

If an error memory is installed (a solution network or handoff error memory), search it with the error text first. Do not repeat a fix the record marks as failed. Save a lasting fix with its signature (example: `lint_skill|assigned secret`); without a memory, summarize the fix for the user.
Recurring failure records are evidence: 3 or more records in the same field or tag, or a record reused 3 or more times, make a skill candidate. Run `LINT` on any `.jsonl` record file before it is published.
