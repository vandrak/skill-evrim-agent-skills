<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim: oturumlardan ve notlardan agent skill taslağı çıkaran, paylaşmadan önce denetleyen araç

[English](README.en.md) | **Türkçe**

**skill-evrim**, kullanıcının gerçek düzeltmelerinden, tekrarlayan işlerinden, hata hafızası kayıtlarından, Obsidian benzeri not kasalarından ve teknik belgelerden kısa, kaynaklı bir `SKILL.md` taslağı çıkaran bir agent skill'idir. Yanında Python standart kütüphanesiyle yazılmış üç betik gelir: taslağı sır, kişisel veri ve araç uyumu açısından denetleyen `lint_skill.py`, kurulu kopyanın kaynaktan ayrılıp ayrılmadığına bakan `drift.py` ve not kasasından kanıt listesi çıkaran `vault_kanit.py`. Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI ve OpenCode gibi `SKILL.md` okuyan ajanlarla kullanılır.

![Kanıt → SKILL.md taslağı → Denetim + onay](docs/img/overview.svg)

## İçindekiler

- [Skill taslağı nasıl çıkarılır?](#skill-taslağı-nasıl-çıkarılır)
- [Hangi ajan araçlarında çalışır?](#hangi-ajan-araçlarında-çalışır)
- [Nasıl kurulur?](#nasıl-kurulur)
- [Kısa kullanım örneği](#kısa-kullanım-örneği)
- [Skill paylaşmadan önce nasıl denetlenir?](#skill-paylaşmadan-önce-nasıl-denetlenir)
- [Kurulu skill kaynaktan ayrıldı mı?](#kurulu-skill-kaynaktan-ayrıldı-mı)
- [Obsidian notlarından kanıt toplama](#obsidian-notlarından-kanıt-toplama)
- [Sınırlar](#sınırlar)
- [Sık sorulan sorular](#sık-sorulan-sorular)
- [Test](#test)
- [Lisans](#lisans)

## Skill taslağı nasıl çıkarılır?

Skill, `skills/skill-evrim/SKILL.md` içindeki altı adımı izler:

1. **Kanıt topla.** Yalnız olanlar sayılır: kullanıcının yaptığı bir düzeltme, iki ya da daha çok tekrarlanan bir iş dizisi, alınmış bir karar, kaynak belgedeki bir kural ya da kullanıcının yazdığı notlar. Her kural için kaynak tek satırla not edilir; kaynağı olmayan kural yazılmaz.
2. **Küçült.** Belgeden yalnız karar ağacı, eşik değerleri ve doğrulama komutu alınır. Cümle başına tek yönerge yazılır.
3. **Biçimi seç.** Hep aynı mekanik adımlar için betik, yargı gereken iş için yönerge, tek bir bilgi için not.
4. **Taslağı yaz.** `name` klasör adına eşittir; tırnaklı `description` skill'in ne yaptığını ve hangi cümlelerle tetiklendiğini söyler. Metin araca özgü araç adı ya da sabit ev dizini içermez.
5. **Denetle.** `lint_skill.py` çalışır; üçüncü taraf skill'in her dosyası çalıştırmadan önce okunur. Taslak ve kanıtı kullanıcıya gösterilir.
6. **Onay al.** Skill, kullanıcının açık onayı olmadan taslağı kurmaz ve mevcut bir skill'i değiştirmez.

## Hangi ajan araçlarında çalışır?

Skill klasörü Agent Skills biçimindedir; `SKILL.md` okuyabilen ve kabukta komut çalıştırabilen ajan aynı klasörü kullanır. `kur.py` klasörü her aracın skill dizinine kopyalar. Dizinler her aracın resmî skill belgesinden 2026-12-09'da doğrulandı.

| Araç | Kullanıcı klasörü | Proje klasörü | Komut |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef codex --yaz` |
| Gemini CLI | `~/.gemini/skills` (ya da `~/.agents/skills`) | `.gemini/skills` (ya da `.agents/skills`) | `python kur.py --hedef gemini --yaz` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `python kur.py --hedef cursor --yaz` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `python kur.py --hedef copilot --yaz` |
| OpenCode | doğrulanamadı | `.opencode/skills` | `python kur.py --hedef opencode --kapsam proje --yaz` |
| Ortak standart | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef agents --yaz` |

Başka bir araç `AGENTS.md` dosyasını okuyorsa, repodaki `AGENTS.md` aynı iş akışını araçtan bağımsız anlatır.

## Nasıl kurulur?

Gereken: Python 3.8 ya da üstü. Başka paket gerekmez.

```bash
git clone https://github.com/vandrak/skill-evrim-agent-skills
cd skill-evrim-agent-skills
python kur.py --hedef claude          # kuru çalışma: planı yazar, dosya kopyalamaz
python kur.py --hedef claude --yaz    # kopyalar
```

`--hedef` yerine `codex`, `gemini`, `cursor`, `copilot`, `opencode` ya da `agents` yazabilirsiniz. Projeye kurmak için `--kapsam proje --proje-dizin <dizin>`, kopya yerine sembolik bağlantı için `--baglan` ekleyin. Hedefte farklı bir kopya varsa `kur.py` üzerine yazmaz; `--uzerine` verirseniz eskisini `skill-evrim.bak-<zaman>` adıyla yanına taşır.

`kur.py` kullanmadan elle de kurabilirsiniz; `skills/skill-evrim` klasörünü aracınızın skill dizinine kopyalamak yeter:

```bash
cp -r skills/skill-evrim ~/.claude/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skills\skill-evrim "$HOME\.claude\skills\"
```

Not: GitHub deposunun adı `skill-evrim-agent-skills`, skill'in adı ve klasörü ise `skill-evrim` olarak kalır.

## Kısa kullanım örneği

Skill kurulduktan sonra ajana şunlardan birini söyleyin:

- "Bu oturumdan skill çıkar."
- "Bu belgeyi skill'e çevir."
- "Notlarımdan skill çıkar."
- "Skill'imi yayınlamadan denetle."

Ajan kanıtı listeler, taslağı yazar, `lint_skill.py` çalıştırır ve sonucu onayınıza sunar. Denetimi kendiniz de çalıştırabilirsiniz:

```bash
python skills/skill-evrim/scripts/lint_skill.py taslak-klasoru
```

Çıkış kodu: `0` temiz, `1` bulgu var, `2` okuma hatası.

## Skill paylaşmadan önce nasıl denetlenir?

`lint_skill.py` bir `SKILL.md` dosyasını ya da klasörü tarar. Hata sayılan (çıkış kodu 1) bulgular:

- bozuk frontmatter: eksik `---` bloğu, küçük harf-tire kuralına uymayan ya da klasör adından farklı `name`, boş ya da 1024 karakteri aşan `description`, tırnaksız `: ` içeren `description`, açı parantezi;
- 500 satırı aşan `SKILL.md`;
- sır kalıpları: özel anahtar, AWS anahtarı, GitHub belirteci, API anahtarı, JWT, atanmış parola/belirteç değeri;
- kişisel klasör yolları, özel ağ IP adresleri ve e-posta adresleri;
- `--deny-file` ile verdiğiniz özel terimler (ad, sunucu, proje adı). Dosya satır başına bir terim alır; repoya koymayın. Bulunan değer ekrana yazılmaz.

Uyarılar `warn:` ile başlar ve çıkış kodunu bozmaz; `--strict` ile bozar. Uyarılar çok-araç uyumuna bakar: araca özgü araç adı (`Bash tool`, `mcp__…`), sabit `~/.claude` yolu, Agent Skills dışındaki frontmatter alanı, tetik ifadesi eksikliği, tek dilli tetik ve var olmayan `scripts/…` başvurusu.

```bash
python skills/skill-evrim/scripts/lint_skill.py . --deny-file ~/ozel-terimler.txt
python skills/skill-evrim/scripts/lint_skill.py taslak --notes not-klasoru   # kaynak notlarda da sızıntı ara
```

## Kurulu skill kaynaktan ayrıldı mı?

`drift.py` kurulu kopyayı kaynak klasörle karşılaştırır ve dört sınıftan birini basar:

| Sınıf | Anlamı |
|---|---|
| `ayni` | Kurulu kopya kaynakla aynı. |
| `guvenli` | Kurulu kopya taban sürümle aynı, kaynak daha yeni: güncellemek güvenli. |
| `yardimci` | Yalnız yardımcı dosyalar farklı. |
| `yerel-degisik` | Kurulu kopyada yerel değişiklik var: önce farka bakın. |

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0
```

`drift.py` yalnız okur. Çıkış kodu yalnız `ayni` için 0'dır. `--fark` birleşik diff basar, `--json` makine okunur çıktı verir.

## Obsidian notlarından kanıt toplama

Markdown notlardan oluşan bir kasa (YAML özellikli) skill kanıtı olabilir. `vault_kanit.py` iki komut sunar:

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <kasa> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <taslak> --kasa <kasa> --kaynak C001,C002
```

`kanit`, notları `tags` ya da `alan` özelliğine göre seçer; bağlantılı kanıt listesi ve aday grupları basar. Bir grupta üç ya da daha çok not varsa ya da bir not üç kez kullanıldıysa aday işaretlenir. Sır görünümlü metin maskelenir. `kart`, kasaya "Skill Kartı - ad" adlı bir not yazar: skill adı, tetikler ve kaynak notlara bağlantılar. Notun `## Notlar` bölümü size aittir.

## Sınırlar

- Denetim kalıp tabanlıdır. Kötü niyetli bir talimatı ya da kodu tespit etmez.
- Tam bir YAML ayrıştırıcısı değildir; frontmatter satır satır okunur.
- `ok` çıktısı güvenli demek değildir. Üçüncü taraf bir skill'i kurmadan önce dosyalarını okuyun.
- Sır ve kişisel veri kalıpları yaygın biçimleri yakalar; her gizli bilgiyi bulacağı garanti edilmez.
- OpenCode için kullanıcı klasörü resmî belgeden doğrulanamadığı için yalnız proje kapsamı desteklenir.
- Windows üzerinde Python 3.14 ile denendi. macOS ve Linux'ta denenmedi.

## Sık sorulan sorular

### skill-evrim kendiliğinden skill kurar mı?

Hayır. Skill taslağı yazar ve kanıtıyla birlikte gösterir; kurmak ya da var olan bir skill'i değiştirmek için açık onay bekler. `kur.py` da varsayılan olarak kuru çalışır, `--yaz` vermeden hiçbir dosya kopyalamaz.

### Skill'in kaynağı yoksa kural yazılır mı?

Hayır. Her kural için kaynak tek satırla not edilir. Kaynağı olmayan kural taslağa girmez.

### Skill'imi GitHub'da paylaşmadan önce neyi denetlemeliyim?

`lint_skill.py` ile frontmatter'ı, sır kalıplarını, kişisel klasör yollarını, özel IP'leri ve e-posta adreslerini tarayın. Kendi ad, sunucu ve proje adlarınızı bir `--deny-file` dosyasına yazıp onları da arayın. Sonra dosyaları kendiniz okuyun; araç kalıp tabanlıdır.

### Hangi yapay zekâ ajanlarıyla kullanabilirim?

`SKILL.md` okuyan ve kabukta komut çalıştırabilen her ajanla. `kur.py` Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI, OpenCode ve ortak `.agents/skills` dizini için kurulum yolunu bilir.

### Ek bir Python paketi gerekir mi?

Hayır. Betikler yalnız Python standart kütüphanesini kullanır; Python 3.8 ya da üstü yeter.

## Test

```bash
python -X utf8 -m unittest discover -s tests
```

Python 3.14'te 25 test geçti. `python` yoksa `python3` kullanın.

## Lisans

[MIT](LICENSE)
