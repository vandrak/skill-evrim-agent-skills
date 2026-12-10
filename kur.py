#!/usr/bin/env python3
"""kur.py - install a skill folder for a given agent tool. Standard library only.

  python kur.py --hedef claude|codex|gemini|cursor|copilot|opencode|agents [--kapsam kullanici|proje]
                [--skill <folder>] [--proje-dizin <dir>] [--baglan] [--uzerine] [--yaz]

Dry run by default (prints the plan); --yaz copies. Default skill: skills/skill-evrim next to this file.
`agents` is the shared `.agents/skills` standard that Codex, Gemini CLI, Cursor and Copilot CLI also read.
Folders were checked against each tool's official skills documentation (2026-12-09; opencode 2026-12-10):
  claude   ~/.claude/skills            | <project>/.claude/skills
  codex    ~/.agents/skills            | <project>/.agents/skills
  gemini   ~/.gemini/skills            | <project>/.gemini/skills   (both also read the .agents/skills alias)
  cursor   ~/.cursor/skills            | <project>/.cursor/skills   (.agents/skills also read)
  copilot  ~/.copilot/skills           | <project>/.github/skills   (.claude/skills, .agents/skills also read)
  opencode ~/.config/opencode/skills   | <project>/.opencode/skills   (.claude/skills, .agents/skills also read)
An existing different copy is never overwritten unless --uzerine (the old one is moved to <name>.bak-<time>).
"""
import argparse
import datetime
import importlib.util
import shutil
import sys
from pathlib import Path

__version__ = "1.0.0"
KOK = Path(__file__).resolve().parent
YOLLAR = {  # arac: (kullanici, proje)
    "claude": (".claude/skills", ".claude/skills"),
    "codex": (".agents/skills", ".agents/skills"),
    "gemini": (".gemini/skills", ".gemini/skills"),
    "cursor": (".cursor/skills", ".cursor/skills"),
    "copilot": (".copilot/skills", ".github/skills"),
    "opencode": (".config/opencode/skills", ".opencode/skills"),
    "agents": (".agents/skills", ".agents/skills"),
}


def drift_modulu():
    yol = KOK / "skills" / "skill-evrim" / "scripts" / "drift.py"
    spec = importlib.util.spec_from_file_location("skill_drift", yol)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def hedef_klasor(hedef, kapsam, proje):
    kullanici, projeli = YOLLAR[hedef]
    if kapsam == "kullanici":
        if kullanici is None:
            raise SystemExit(f"{hedef}: kullanıcı klasörü resmî belgeden doğrulanamadı; --kapsam proje kullan")
        return Path.home() / kullanici
    return Path(proje) / projeli


def kur(kaynak, hedef_dizin, baglan, uzerine, yaz, drift):
    ad = kaynak.name
    hedef = hedef_dizin / ad
    if hedef.exists() or hedef.is_symlink():
        if hedef.is_dir() and not hedef.is_symlink() and drift.identical(drift.compare(hedef, kaynak)):
            return f"{ad}: zaten kurulu ({hedef})"
        if not uzerine:
            return f"{ad}: {hedef} var ve farklı; önce `drift.py` ile bak, değiştirmek için --uzerine"
        if yaz:
            eski = hedef.with_name(f"{ad}.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}")
            hedef.rename(eski)
    if not yaz:
        return f"{ad}: {'bağlanacak' if baglan else 'kopyalanacak'} -> {hedef} (kuru çalışma; --yaz ile uygulanır)"
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    if baglan:
        try:
            hedef.symlink_to(kaynak.resolve(), target_is_directory=True)
        except OSError as e:
            return f"{ad}: bağlantı kurulamadı ({e}); --baglan olmadan kopyala"
        return f"{ad}: bağlandı -> {hedef}"
    shutil.copytree(kaynak, hedef, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
    return f"{ad}: kopyalandı -> {hedef}"


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hedef", required=True, choices=sorted(YOLLAR))
    ap.add_argument("--kapsam", choices=["kullanici", "proje"], default="kullanici")
    ap.add_argument("--skill", default=str(KOK / "skills" / "skill-evrim"))
    ap.add_argument("--proje-dizin", default=".")
    ap.add_argument("--baglan", action="store_true")
    ap.add_argument("--uzerine", action="store_true")
    ap.add_argument("--yaz", action="store_true")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    kaynak = Path(a.skill).resolve()
    if not (kaynak / "SKILL.md").is_file():
        print(f"hata: {kaynak} içinde SKILL.md yok", file=sys.stderr)
        return 2
    hedef_dizin = hedef_klasor(a.hedef, a.kapsam, a.proje_dizin)
    print(kur(kaynak, hedef_dizin, a.baglan, a.uzerine, a.yaz, drift_modulu()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
