<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim

**Gerçek düzeltmelerden küçük skill taslağı çıkaran skill ve paylaşmadan önce denetleyen Python CLI.**

[English](README.en.md)

Skill her kural için kaynak ister, onaysız kurulum yapmaz. `lint_skill.py` frontmatter hatalarını, sır kalıplarını, kişisel klasör yollarını, özel IP ve e-posta adreslerini bulur.

![Kanıt → SKILL.md taslağı → Denetim + onay](docs/img/overview.svg)

## Kurulum

`skills/skill-evrim` klasörünü aracınızın skill klasörüne kopyalayın:

```bash
git clone https://github.com/vandrak/skill-evrim
mkdir -p ~/.claude/skills ~/.agents/skills
cp -r skill-evrim/skills/skill-evrim ~/.claude/skills/    # Claude Code
cp -r skill-evrim/skills/skill-evrim ~/.agents/skills/    # ~/.agents/skills okuyan araçlar (ör. Codex)
```

Windows PowerShell:

```powershell
git clone https://github.com/vandrak/skill-evrim
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skill-evrim\skills\skill-evrim "$HOME\.claude\skills\"
```

Sonra "bu oturumdan skill çıkar" veya "skill'imi yayınlamadan denetle" deyin.

Gereken: Python 3.8+ (yalnız standart kütüphane).

## Komut satırı

```bash
python skills/skill-evrim/scripts/lint_skill.py skill-klasoru
python skills/skill-evrim/scripts/lint_skill.py . --deny-file ~/ozel-terimler.txt
```

`--deny-file` satır başına bir özel terim alır (ad, sunucu, proje). Bu dosyayı repoya koymayın. Bulunan değer ekrana yazılmaz. Çıkış kodu: `0` temiz, `1` bulgu var, `2` okuma hatası.

## Sınırlar

- Kalıp tabanlıdır. Kötü niyetli talimatı veya kodu tespit etmez.
- Tam YAML ayrıştırıcı değildir.
- "ok" çıktısı güvenli demek değildir. Paylaşmadan önce dosyaları okuyun.

## Test

```bash
python -m unittest discover -s tests
```

Windows üzerinde Python 3.14 ile çalıştırıldı. macOS ve Linux'ta denenmedi; `python` yoksa `python3` kullanın.

## Lisans

MIT
