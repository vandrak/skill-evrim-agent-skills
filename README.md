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

## Araç uyumu

Skill klasörü Agent Skills biçimindedir; aynı klasör birçok ajan aracında çalışır. `kur.py` klasörü ilgili yere kopyalar (varsayılan kuru çalışma, `--yaz` uygular, `--baglan` bağlantı kurar).

| Araç | Kullanıcı klasörü | Proje klasörü | Komut |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `--hedef codex` |
| Gemini CLI | `~/.gemini/skills` (ya da `~/.agents/skills`) | `.gemini/skills` (ya da `.agents/skills`) | `--hedef gemini` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `--hedef cursor` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `--hedef copilot` |
| OpenCode | doğrulanamadı | `.opencode/skills` | `--hedef opencode --kapsam proje` |
| Ortak standart | `~/.agents/skills` | `.agents/skills` | `--hedef agents` |

Klasörler her aracın resmî skill belgesinden doğrulandı (2026-12-09). Lint, çok-araç uyumu için `warn:` uyarısı verir: araca özgü araç adı (`Bash tool`, `mcp__…`), sabit `~/.claude` yolu, Agent Skills dışındaki frontmatter alanı, eksik tetik ifadesi, tek dilli tetik, var olmayan `scripts/…` başvurusu. Uyarılar çıkış kodunu bozmaz; `--strict` bozar. Ajan talimatı için `AGENTS.md`.

## Sapma denetimi

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0
```

Kurulu kopyayı kaynakla karşılaştırır: `ayni`, `guvenli` (yerelde değişiklik yok, kaynak yeni), `yardimci` (yalnız yardımcı dosyalar farklı), `yerel-degisik` (önce farka bak). Yalnız okur; yalnız `ayni` için çıkış kodu 0. `--fark` birleşik diff basar.

## Obsidian ile kullanım

Kasadaki notlar skill kanıtı olabilir (ör. `hata-hafizasi` projesinin `obsidian-aktar` çıktısı):

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <kasa> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <taslak> --kasa <kasa> --kaynak C001,C002
python skills/skill-evrim/scripts/lint_skill.py <taslak> --notes <kasa>
```

`kanit` notları `tags`/`alan` özelliğine göre seçer, bağlantılı kanıt listesi ve aday grupları basar (sır görünümlü metin maskelenir). `kart` kasaya "Skill Kartı - ad" notu yazar (ad, tetikler, kaynak notlara `[[bağlantı]]`; `## Notlar` altı sana aittir). `--notes` not klasörünü sızıntı için tarar (`.obsidian`, `.trash` atlanır).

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
