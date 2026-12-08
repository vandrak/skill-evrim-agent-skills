---
name: skill-evrim
description: "Turns real session corrections, repeated workflows or technical documents into a small, evidence-based skill draft, then lints it for secrets and personal data. Triggers: make this a skill, learn from this session, turn this document into a skill, check my skill before publishing, bunu skill yap, tekrarlayan işten skill çıkar, skill'i yayınlamadan denetle."
---

# Skill evolution

Answer in the user's language.

`LINT` = `scripts/lint_skill.py` inside this skill's folder. Python standard library only.

## 1. Collect evidence

Use only what happened: a correction the user made, a sequence repeated twice or more, a decision that was taken, or a rule stated in the source document.
For each rule note its source in one line. No source, no rule.

## 2. Reduce

From a document keep only the decision tree, the thresholds and the verification command.
One instruction per sentence. Short imperative sentences. Delete vague adjectives and filler.

## 3. Choose the form

- Same mechanical steps every time: write a script, and let the skill call it.
- Judgment needed: write the instruction.
- A single fact: save a note, not a skill.

## 4. Write the draft

`<name>/SKILL.md` with `name` (equals the folder, lowercase-hyphen) and a quoted `description` that says what it does and which user phrases trigger it.
End with a verification step that can fail.

## 5. Gate

1. `python LINT <draft folder>`. Add `--deny-file <file>` with private names, hosts and project names when the skill will be shared.
2. Skill from a third party: read every file before running anything. Also run a skill security scanner if one is installed.
3. Show the draft and its evidence. Do not install it or edit an existing skill without explicit approval.
