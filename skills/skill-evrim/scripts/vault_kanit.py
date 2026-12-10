#!/usr/bin/env python3
"""Use a notes vault (Obsidian-style Markdown + YAML properties) as evidence for a skill draft. Standard library only.

  python vault_kanit.py kanit --kasa <vault> [--alt SUBFOLDER] [--tag TAG] [--alan FIELD] [--min 3]
      List the selected notes as evidence (links, title, field, hit count, status) and flag candidate groups:
      a group (same `alan`) with >= --min notes, or any note with `isabet` >= --min.
  python vault_kanit.py kart --skill <skill folder> --kasa <vault> [--kaynak stem1,stem2] [--alt Skill-Kartlari]
      Write a skill card note: name, triggers and links to the source notes. Rewritten only when the content changes;
      the `## Notlar` section and everything after it is yours and is kept.
Secret-looking text is masked in the output. Nothing outside the vault folder is written.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint_skill import LEAKS, SKIP_DIRS, frontmatter  # noqa: E402

__version__ = "1.0.0"

MASK = "***REDACTED***"


def mask(text):
    for pattern in LEAKS.values():
        text = re.sub(pattern, MASK, text)
    return text


def props(text):
    """Parse the leading YAML properties block: scalars, inline lists, block lists. Returns (dict, body)."""
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not m:
        return {}, text
    out, key = {}, None
    for line in m.group(1).splitlines():
        item = re.match(r"\s+-\s+(.*)$", line)
        pair = re.match(r"([A-Za-z_][\w-]*):\s*(.*)$", line)
        if item and key:
            out.setdefault(key, [])
            if isinstance(out[key], list):
                out[key].append(item.group(1).strip().strip("\"'"))
        elif pair:
            key, raw = pair.group(1), pair.group(2).strip()
            if raw.startswith("["):
                try:
                    out[key] = json.loads(raw)
                except ValueError:
                    out[key] = [x.strip().strip("\"'") for x in raw.strip("[]").split(",") if x.strip()]
            elif raw == "":
                out[key] = []
            else:
                out[key] = raw.strip("\"'")
    return out, text[m.end():]


def listify(v):
    if isinstance(v, list):
        return [str(x) for x in v]
    return [x for x in re.split(r"[,\s]+", str(v or "")) if x]


def notes(kasa, alt=None):
    root = Path(kasa)
    if not root.is_dir():
        raise SystemExit(f"error: vault folder not found: {root}")
    base = (root / alt) if alt else root
    for p in sorted(base.rglob("*.md")):
        if SKIP_DIRS & set(p.relative_to(root).parts):
            continue
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        meta, body = props(text)
        h1 = re.search(r"(?m)^# (.+)$", body)
        title = (h1.group(1).strip() if h1 else None) or (listify(meta.get("aliases")) or [p.stem])[0]
        yield p, meta, title


def selected(kasa, alt, tag, alan):
    for p, meta, title in notes(kasa, alt):
        tags = listify(meta.get("tags"))
        if tag and not any(t == tag or t.startswith(tag + "/") for t in tags):
            continue
        if alan and str(meta.get("alan", "")).casefold() != alan.casefold():
            continue
        yield p, meta, title


def kanit(a):
    rows = list(selected(a.kasa, a.alt, a.tag, a.alan))
    groups = {}
    for p, meta, title in rows:
        groups.setdefault(str(meta.get("alan", "?")), []).append((p, meta, title))
    lines = [f"# Evidence: {len(rows)} notes", ""]
    for p, meta, title in rows:
        extra = " | ".join(f"{k}={meta[k]}" for k in ("alan", "isabet", "durum") if k in meta)
        lines.append(f"- [[{p.stem}]] — {title}" + (f" | {extra}" if extra else ""))
    lines += ["", "## Candidate groups"]
    found = False
    for alan, items in sorted(groups.items()):
        hot = [t for p, m, t in items if str(m.get("isabet", "0")).isdigit() and int(m["isabet"]) >= a.min]
        if len(items) >= a.min or hot:
            found = True
            why = f"{len(items)} notes" + (f", {len(hot)} reused {a.min}+ times" if hot else "")
            lines.append(f"- {alan}: {why} -> skill candidate")
    if not found:
        lines.append("- none (not enough repeated notes)")
    print(mask("\n".join(lines)))
    return 0


def triggers(description):
    m = re.search(r"(?i)\b(?:triggers?|tetikler\w*)\s*:\s*(.+)$", description)
    return [t.strip(" .") for t in m.group(1).split(",") if t.strip(" .")] if m else []


def tail(old):
    if old:
        m = re.search(r"(?m)^## Notlar[ \t]*$", old)
        if m:
            return old[m.start():].rstrip("\n") + "\n"
    return "## Notlar\n"


def kart(a):
    skill = Path(a.skill) / "SKILL.md"
    if not skill.is_file():
        print(f"error: no SKILL.md in {a.skill}", file=sys.stderr)
        return 2
    fields = frontmatter(skill.read_text(encoding="utf-8-sig", errors="replace")) or {}
    name = fields.get("name", "").strip("\"'")
    description = fields.get("description", "").strip("\"'")
    kasa = Path(a.kasa).resolve()
    if not kasa.is_dir():
        print(f"error: vault folder not found: {kasa}", file=sys.stderr)
        return 2
    hedef_dir = (kasa / a.alt).resolve()
    if kasa != hedef_dir and kasa not in hedef_dir.parents:
        print("error: --alt must stay inside the vault", file=sys.stderr)
        return 2
    stems = {p.stem for p, _, _ in notes(kasa)}
    sources = [s.strip() for s in (a.kaynak or "").split(",") if s.strip()]
    for s in sources:
        if s not in stems:
            print(f"warn: source note not found in vault: {s}", file=sys.stderr)
    trig = triggers(description)
    body = ["---", f"ad: {json.dumps(name, ensure_ascii=False)}", 'tags: ["skill-karti"]',
            f"tetikler: {json.dumps(trig, ensure_ascii=False)}",
            f"kaynak: {json.dumps([f'[[{s}]]' for s in sources], ensure_ascii=False)}", "---", "",
            f"# Skill Kartı - {name}", "", description, "", "## Tetikler"]
    body += [f"- {t}" for t in trig] or ["_(yok)_"]
    body += ["", "## Kaynak notlar"] + ([f"- [[{s}]]" for s in sources] or ["_(yok)_"]) + [""]
    yol = hedef_dir / f"Skill Kartı - {name}.md"
    eski = yol.read_text(encoding="utf-8-sig") .replace("\r\n", "\n") if yol.exists() else None
    yeni = mask("\n".join(body)) + "\n" + tail(eski)
    if eski == yeni:
        print(f"unchanged: {yol}")
        return 0
    hedef_dir.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write(yeni)
    print(f"written: {yol}")
    return 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("kanit", help="list selected notes as evidence")
    k.add_argument("--kasa", required=True)
    k.add_argument("--alt")
    k.add_argument("--tag")
    k.add_argument("--alan")
    k.add_argument("--min", type=int, default=3)
    c = sub.add_parser("kart", help="write a skill card note")
    c.add_argument("--skill", required=True)
    c.add_argument("--kasa", required=True)
    c.add_argument("--kaynak")
    c.add_argument("--alt", default="Skill-Kartlari")
    a = ap.parse_args(argv)
    return kanit(a) if a.cmd == "kanit" else kart(a)


if __name__ == "__main__":
    sys.exit(main())
