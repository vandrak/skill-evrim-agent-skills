#!/usr/bin/env python3
"""Pack a skill folder into a reproducible .zip after the lint gate passes. Standard library only.

  python paketle.py <skill-folder> [--cikti <dir>] [--strict] [--deny-file FILE]
  python paketle.py --dogrula <skill.zip>

The pack step refuses to run when the lint reports problems (or warnings with --strict), or when
`metadata.version` is missing or not a semantic version. The archive is `<name>-<version>.zip` with the skill
folder as its single top-level directory; files are sorted and carry a fixed timestamp, so the same input gives
the same bytes (and the same SHA-256). `--dogrula` re-checks an archive: layout, SKILL.md, unsafe member names.
Nothing outside the output folder is written.
"""
import argparse
import hashlib
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint_skill  # noqa: E402

__version__ = "1.0.0"
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".obsidian", ".trash"}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def skill_files(folder):
    out = []
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder)
        if p.is_symlink() or not p.is_file():
            continue
        if SKIP_DIRS & set(rel.parts) or p.name in SKIP_NAMES or p.suffix in {".pyc", ".bak"}:
            continue
        out.append((rel.as_posix(), p))
    out.sort(key=lambda item: (item[0] != "SKILL.md", item[0]))
    return out


def read_version(folder):
    parsed = lint_skill.parse_front((folder / "SKILL.md").read_text(encoding="utf-8-sig", errors="replace"))
    fields = parsed[0] if parsed else {}
    meta = fields.get("metadata")
    version = meta.get("version") if isinstance(meta, dict) else None
    name = lint_skill._unquote(fields.get("name", "")) if isinstance(fields.get("name", ""), str) else ""
    return name, version


def pack(folder, out_dir, strict=False, deny=()):
    """Return (zip path or None, message)."""
    folder = Path(folder).resolve()
    if not (folder / "SKILL.md").is_file():
        return None, f"error: {folder} has no SKILL.md"
    findings, _ = lint_skill.lint_findings(folder, deny)
    blocking = [f for f in findings if f[0] == "error" or (strict and f[0] == "warning")]
    if blocking:
        lines = [f"  {f[2]}: {f[4]}" for f in blocking[:20]]
        return None, "error: lint is not clean, nothing packed\n" + "\n".join(lines)
    name, version = read_version(folder)
    if not version or not lint_skill.SEMVER.match(version):
        return None, "error: SKILL.md needs `metadata:` with `version: \"1.2.3\"` (a semantic version) before packing"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{name}-{version}.zip"
    files = skill_files(folder)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, path in files:
            info = zipfile.ZipInfo(f"{name}/{rel}", FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, path.read_bytes())
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    return target, f"packed {target.name}: {len(files)} files, sha256 {digest}"


def verify(archive):
    """Return a list of problems for a skill archive (empty = fine)."""
    problems = []
    try:
        z = zipfile.ZipFile(archive)
    except (zipfile.BadZipFile, OSError) as error:
        return [f"not a readable zip: {error}"]
    with z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        for n in names:
            if n.startswith("/") or re.match(r"^[A-Za-z]:", n) or ".." in Path(n).parts or "\\" in n:
                problems.append(f"unsafe member name: {n}")
        tops = {n.split("/", 1)[0] for n in names}
        if len(tops) != 1:
            problems.append("archive must hold exactly one top-level skill folder")
            return problems
        top = next(iter(tops))
        if f"{top}/SKILL.md" not in names:
            problems.append(f"{top}/SKILL.md is missing")
            return problems
        head = z.read(f"{top}/SKILL.md").decode("utf-8-sig", errors="replace")
        parsed = lint_skill.parse_front(head)
        name = lint_skill._unquote(parsed[0].get("name", "")) if parsed else ""
        if name != top:
            problems.append(f"frontmatter name '{name}' differs from the folder '{top}'")
    return problems


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("skill", nargs="?", help="skill folder to pack")
    ap.add_argument("--cikti", default="dist", help="output folder (default: dist)")
    ap.add_argument("--strict", action="store_true", help="warnings block packing too")
    ap.add_argument("--deny-file", help="one private term per line, scanned like lint_skill.py --deny-file")
    ap.add_argument("--dogrula", metavar="ZIP", help="verify an existing archive instead of packing")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    if a.dogrula:
        problems = verify(a.dogrula)
        print("\n".join(problems) or "ok")
        return 1 if problems else 0
    if not a.skill:
        ap.error("give a skill folder or --dogrula ZIP")
    deny = []
    if a.deny_file:
        deny = [l.strip() for l in Path(a.deny_file).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    target, message = pack(a.skill, a.cikti, a.strict, deny)
    print(message, file=sys.stderr if target is None else sys.stdout)
    return 0 if target else 1


if __name__ == "__main__":
    sys.exit(main())
