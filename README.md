<img src="docs/img/logo.svg" width="96" alt="skill-evrim logo">

# skill-evrim: kanıttan agent skill taslağı çıkarır, yayımlamadan önce denetler ve paketler

[English](README.en.md) | **Türkçe** · Sürüm 1.1.0 · [Değişiklik günlüğü](CHANGELOG.md)

![Python stdlib](https://img.shields.io/badge/python-3.9%2B%20stdlib-3776AB) ![Security rules](https://img.shields.io/badge/security%20rules-6-D97706) [![Release](https://img.shields.io/github/v/release/vandrak/skill-evrim-agent-skills)](https://github.com/vandrak/skill-evrim-agent-skills/releases) ![License](https://img.shields.io/badge/license-MIT-green)

**skill-evrim**, gerçek düzeltmelerden, tekrarlayan işlerden, hata hafızası kayıtlarından, Obsidian benzeri not kasalarından ve teknik belgelerden kısa, kaynaklı bir `SKILL.md` taslağı çıkaran bir agent skill'idir. Yanında Python standart kütüphanesiyle yazılmış dört betik gelir: taslağı [Agent Skills belirtimine](https://agentskills.io/specification), sır ve kişisel veri kalıplarına, araç uyumuna ve dosya başvurularına göre denetleyen `lint_skill.py`; skill'i sürümlü bir zip'e paketleyen `paketle.py`; kurulu kopyanın kaynaktan ayrılıp ayrılmadığına bakan `drift.py`; not kasasından kanıt listesi çıkaran `vault_kanit.py`.

Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI, OpenCode ve `.agents/skills` dizinini okuyan diğer ajanlarla kullanılır.

![Kanıt, SKILL.md taslağı, denetim ve paket](docs/img/overview.svg)

![lint_skill.py örnek çıktısı](docs/img/demo.svg)

## İçindekiler

- [Skill taslağı nasıl çıkarılır?](#skill-taslağı-nasıl-çıkarılır)
- [Nasıl kurulur?](#nasıl-kurulur)
- [Hızlı başlangıç](#hızlı-başlangıç)
- [Komut başvurusu](#komut-başvurusu)
- [Hangi ajan araçlarında çalışır?](#hangi-ajan-araçlarında-çalışır)
- [Sınırlar](#sınırlar)
- [Sık sorulan sorular](#sık-sorulan-sorular)
- [Test](#test)
- [Geliştiren](#geliştiren)
- [Lisans](#lisans)

## Skill taslağı nasıl çıkarılır?

Skill, `skills/skill-evrim/SKILL.md` içindeki adımları izler:

1. **Kanıt topla.** Yalnız olanlar sayılır: kullanıcının yaptığı bir düzeltme, iki ya da daha çok tekrarlanan bir iş dizisi, alınmış bir karar, kaynak belgedeki bir kural, kullanıcının yazdığı notlar. Her kural için kaynak tek satırla not edilir. Kaynağı olmayan kural yazılmaz.
2. **Küçült.** Belgeden karar ağacı, eşik değerleri ve doğrulama komutu alınır. Her cümle tek yönerge taşır.
3. **Biçimi seç.** Hep aynı mekanik adımlar için betik, yargı gereken iş için yönerge, tek bir bilgi için not.
4. **Taslağı yaz.** `name` klasör adına eşittir. Tırnaklı `description` skill'in ne yaptığını ve hangi cümlelerle tetiklendiğini söyler. Metinde araca özgü araç adı ya da sabit ev dizini bulunmaz.
5. **Denetle.** `lint_skill.py` taslağı tarar, açıklamanın tetik puanını verir. Üçüncü taraf bir skill'in her dosyası çalıştırmadan önce okunur. Taslak ve kanıtı kullanıcıya gösterilir.
6. **Onay al, paketle.** Skill, açık onay olmadan taslağı kurmaz ve var olan bir skill'i değiştirmez. Paylaşılacak skill `paketle.py` ile sürümlü zip'e çevrilir.

## Nasıl kurulur?

Gereken: Python 3.9 ya da üstü. Başka paket gerekmez.

```bash
git clone https://github.com/vandrak/skill-evrim-agent-skills
cd skill-evrim-agent-skills
python kur.py --hedef claude          # kuru çalışma: planı yazar, dosya kopyalamaz
python kur.py --hedef claude --yaz    # kopyalar
```

`--hedef` için `claude`, `codex`, `gemini`, `cursor`, `copilot`, `opencode` ya da `agents` yazılır. Projeye kurmak için `--kapsam proje --proje-dizin <dizin>`, kopya yerine sembolik bağlantı için `--baglan` eklenir. Hedefte farklı bir kopya varsa `kur.py` üzerine yazmaz. `--uzerine` verilirse eskisi `skill-evrim.bak-<zaman>` adıyla yanına taşınır.

`kur.py` olmadan da kurulur; `skills/skill-evrim` klasörünü aracın skill dizinine kopyalamak yeter:

```bash
cp -r skills/skill-evrim ~/.claude/skills/
```

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skills\skill-evrim "$HOME\.claude\skills\"
```

Deponun adı `skill-evrim-agent-skills`, skill'in adı ve klasörü `skill-evrim`dir.

## Hızlı başlangıç

Skill kurulunca ajana şunlardan birini söyleyin:

- "Bu oturumdan skill çıkar."
- "Bu belgeyi skill'e çevir."
- "Notlarımdan skill çıkar."
- "Skill'imi yayımlamadan denetle."
- "Skill'imi paketle."

Betikleri elle de çalıştırabilirsiniz:

```bash
python skills/skill-evrim/scripts/lint_skill.py taslak-klasoru --score
python skills/skill-evrim/scripts/paketle.py taslak-klasoru --cikti dist
```

Çıkış kodu: `0` temiz, `1` bulgu var, `2` okuma hatası.

## Komut başvurusu

### lint_skill.py

![Güvenlik denetimi](docs/img/security-lint.svg)

```bash
python skills/skill-evrim/scripts/lint_skill.py <SKILL.md ya da klasör> [seçenekler]
```

| Seçenek | İş |
|---|---|
| `--score` | Her `description` için tetik puanını (0-100) ve eksikleri yazar. |
| `--min-score N` | Puanı N'in altında kalan açıklamayı hata sayar. |
| `--strict` | Uyarılar da çıkış kodunu bozar. |
| `--format text\|json\|sarif` | Çıktı biçimi. SARIF 2.1.0, GitHub kod taraması gibi görüntüleyicilere uygundur. |
| `--deny-file <dosya>` | Satır başına bir özel terim (ad, sunucu, proje adı). Dosyayı depoya koymayın. Bulunan değer yazdırılmaz. |
| `--notes <klasör>` | Kaynak notları da sızıntı için tarar (birden çok kez verilebilir). |

Klasör içinde birden çok skill varsa hepsi tek çalıştırmada taranır.

**Hata sayılan bulgular** (çıkış kodu 1): eksik frontmatter; küçük harf, rakam ve tek tire dışında karakter taşıyan, tireyle başlayan ya da biten, 64 karakteri aşan ya da klasör adından farklı `name`; boş ya da 1024 karakteri aşan `description`; tırnaksız `: ` içeren `description`; açı parantezi; 500 karakteri aşan `compatibility`; harita olmayan `metadata`; 500 satırı aşan `SKILL.md`; sır kalıpları (özel anahtar, AWS anahtarı, GitHub belirteci, API anahtarı, JWT, atanmış parola); kişisel klasör yolu, özel ağ IP'si, e-posta adresi; `--deny-file` terimleri; güvenlik kuralları (`sec-bidi-unicode`, `sec-prompt-injection`, `sec-pipe-to-shell`, `sec-encoded-exec`, `sec-exfil-env`, `sec-hidden-html`).

**Güvenlik kuralları (6):**

| Kural | Ne yakalar |
|---|---|
| `sec-bidi-unicode` | Gizli bidi / sıfır genişlik Unicode karakteri (talimat gizleme) |
| `sec-prompt-injection` | Talimatı geçersiz kılma / prompt injection metni |
| `sec-pipe-to-shell` | İndirmeyi doğrudan shell/yorumlayıcıya borulama (RCE riski) |
| `sec-encoded-exec` | Kodlanmış yük çalıştırma (base64 / encoded command) |
| `sec-exfil-env` | Gizli bilgi / env / SSH / AWS verisini dışarı sızdırma girişimi |
| `sec-hidden-html` | HTML yorumu içinde şüpheli talimat benzeri içerik |

`trigger-collision` uyarısı: iki skill'in tetik ifadeleri örtüşüyorsa (ortak ifade veya Jaccard >= 0.6) uyarı verir. `--eval` modu: çevrimdışı prompt-eşleştirme denemesi çalıştırır.

```bash
python skills/skill-evrim/scripts/lint_skill.py skills/ --score --strict
python skills/skill-evrim/scripts/lint_skill.py skills/ --eval tests/eval-cases.json --min-eval 80
```

**Uyarılar** (`warn:`, `--strict` ile hata): tetik ifadesi eksikliği ve tek dilli tetik; araca özgü araç adı ya da sabit `~/.claude` gibi yol; belirtim dışı frontmatter alanı; var olmayan dosya başvurusu (Markdown bağlantısı ya da `scripts/…`, `references/…`); skill klasörünün dışına çıkan başvuru; `references/` içinde bir dosyadan başka bir dosyaya zincirleme başvuru; yaklaşık 5000 token'ı aşan gövde; anlamsal sürüm olmayan `metadata.version`; liste olarak yazılmış `allowed-tools`.

Her bulgunun kararlı bir kural kimliği vardır (`name-format`, `ref-missing`, `leak-github-token` gibi). JSON ve SARIF çıktısında kimlik, dosya ve satır yer alır.

**Tetik puanı**, `description` metnini bir eşleştirme metni olarak değerlendirir: uzunluk, "Triggers:" ya da "Use when" bölümü, en az üç somut tetik ifadesi, tetiklerden önce ne yaptığının söylenmesi, iki dilde tetik, belirsiz sözcüklerin ve birinci tekil kişinin olmaması. Puan bir kural değil bir ipucudur; ölçüt kodda açıktır.

### paketle.py

```bash
python skills/skill-evrim/scripts/paketle.py <skill klasörü> [--cikti dist] [--strict] [--deny-file dosya]
python skills/skill-evrim/scripts/paketle.py --dogrula dist/skill-evrim-1.0.0.zip
```

`SKILL.md` içinde `metadata:` altında `version: "1.2.3"` bulunmalıdır. Denetim temiz değilse ya da sürüm anlamsal sürüm değilse paketleme durur. Çıktı `<ad>-<sürüm>.zip` dosyasıdır; üst düzeyde yalnız skill klasörü bulunur. Dosyalar sıralı ve sabit zaman damgalıdır, aynı girdi aynı baytları ve aynı SHA-256'yı verir. `__pycache__`, `.git`, `.pyc` ve sembolik bağlantılar pakete girmez. `--dogrula` mevcut bir arşivde yerleşimi, `SKILL.md`'yi, `name`-klasör eşleşmesini ve güvensiz üye adlarını (`..`, mutlak yol) kontrol eder.

### drift.py

Kurulu kopyayı kaynak klasörle karşılaştırır ve dört sınıftan birini basar:

| Sınıf | Anlamı |
|---|---|
| `ayni` | Kurulu kopya kaynakla aynı. |
| `guvenli` | Kurulu kopya taban sürümle aynı, kaynak daha yeni: güncellemek güvenli. |
| `yardimci` | Yalnız yardımcı dosyalar farklı. |
| `yerel-degisik` | Kurulu kopyada yerel değişiklik var: önce farka bakın. |

```bash
python skills/skill-evrim/scripts/drift.py ~/.claude/skills/skill-evrim skills/skill-evrim --taban-ref v1.0.0
```

`drift.py` yalnız okur. Çıkış kodu yalnız `ayni` için 0'dır. `--fark` birleşik diff, `--json` makine okunur çıktı verir.

### vault_kanit.py

```bash
python skills/skill-evrim/scripts/vault_kanit.py kanit --kasa <kasa> --tag alan/ffmpeg --min 3
python skills/skill-evrim/scripts/vault_kanit.py kart --skill <taslak> --kasa <kasa> --kaynak C001,C002
```

`kanit`, notları `tags` ya da `alan` özelliğine göre seçer; bağlantılı kanıt listesi ve aday grupları basar. Bir grupta üç ya da daha çok not varsa ya da bir not üç kez kullanıldıysa aday işaretlenir. Sır görünümlü metin maskelenir. `kart`, kasaya "Skill Kartı - ad" adlı bir not yazar: skill adı, tetikler ve kaynak notlara bağlantılar. Notun `## Notlar` bölümü size aittir.

### kur.py

`--hedef`, `--kapsam kullanici|proje`, `--proje-dizin`, `--baglan`, `--uzerine`, `--yaz`. `--yaz` olmadan hiçbir şey kopyalanmaz.

## Hangi ajan araçlarında çalışır?

Skill klasörü Agent Skills biçimindedir. `SKILL.md` okuyabilen ve kabukta komut çalıştırabilen ajan aynı klasörü kullanır. Dizinler her aracın resmî skill belgesinden doğrulandı (OpenCode dahil, 2026-12-10). Kurulum betiği Windows'ta denendi; diğer sistemlerde yol hesabı belgelere göre yapılır, denenmedi.

| Araç | Kullanıcı klasörü | Proje klasörü | Komut |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `python kur.py --hedef claude --yaz` |
| Codex CLI | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef codex --yaz` |
| Gemini CLI | `~/.gemini/skills` (ya da `~/.agents/skills`) | `.gemini/skills` (ya da `.agents/skills`) | `python kur.py --hedef gemini --yaz` |
| Cursor | `~/.cursor/skills`, `~/.agents/skills` | `.cursor/skills`, `.agents/skills` | `python kur.py --hedef cursor --yaz` |
| Copilot CLI | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.claude/skills`, `.agents/skills` | `python kur.py --hedef copilot --yaz` |
| OpenCode | `~/.config/opencode/skills` (ayrıca `~/.claude/skills`, `~/.agents/skills`) | `.opencode/skills` (ayrıca `.claude/skills`, `.agents/skills`) | `python kur.py --hedef opencode --yaz` |
| Ortak standart | `~/.agents/skills` | `.agents/skills` | `python kur.py --hedef agents --yaz` |

Aracınız `AGENTS.md` okuyorsa depodaki `AGENTS.md` aynı iş akışını araçtan bağımsız anlatır.

## Sınırlar

- Denetim kalıp tabanlıdır. Kötü niyetli bir talimatı ya da kodu tespit etmez; `ok` çıktısı güvenli demek değildir. Üçüncü taraf bir skill'i kurmadan önce dosyalarını okuyun.
- Tam bir YAML ayrıştırıcısı yoktur. Frontmatter'da düz alanlar, `>`/`|` blokları ve tek düzeyli `metadata` haritası okunur; daha iç içe yapılar yok sayılır.
- Sır ve kişisel veri kalıpları yaygın biçimleri yakalar; her gizli bilgiyi bulacağı garanti edilmez.
- Token sayımı karakter sayısının dörde bölünmesine dayanan kaba bir tahmindir.
- Tetik puanı ajanın gerçekte hangi skill'i seçeceğini ölçmez; yalnız açıklamanın eşleşmeye elverişli olup olmadığını gösterir.
- Windows üzerinde Python 3.14 ile denendi. macOS, Linux ve Python 3.9–3.13'te denenmedi.

## Sık sorulan sorular

### skill-evrim kendiliğinden skill kurar mı?

Hayır. Taslağı yazar ve kanıtıyla birlikte gösterir; kurmak ya da var olan bir skill'i değiştirmek için açık onay bekler. `kur.py` varsayılan olarak kuru çalışır.

### Kaynağı olmayan kural yazılır mı?

Hayır. Her kural için kaynak tek satırla not edilir.

### Skill'imi paylaşmadan önce neyi denetlemeliyim?

`lint_skill.py --score --strict` çalıştırın, kendi ad, sunucu ve proje adlarınızı `--deny-file` ile arayın, sonra dosyaları kendiniz okuyun. Paylaşacağınız sürümü `paketle.py` ile paketleyip `--dogrula` ile kontrol edin.

### CI'da kullanabilir miyim?

Evet. `--format sarif` çıktısını kod tarama arayüzüne yükleyebilir ya da `--format json` ile kendi betiğinizde işleyebilirsiniz. Çıkış kodları sabittir.

### Ek paket gerekir mi?

Hayır. Betikler yalnız Python standart kütüphanesini kullanır.

## Test

```bash
python -X utf8 -m unittest discover -s tests
```

45 test, Python 3.14'te geçiyor. `python` yoksa `python3` kullanın.

## Diğer araçlar

Aynı geliştiricinin yapay zekâ kodlama ajanları için açık kaynak araçları:

- [turkcelint](https://github.com/vandrak/turkcelint): Yapay zekâ Türkçe metni yeniden yazarken sayı, tarih, olumsuzluk ya da zorunluluk kaydıysa yakalar.
- [turkce-tetik](https://github.com/vandrak/turkce-tetik): Türkçe istemi kurulu skill'lerle eşleştirip ajana uygun skill'i söyleyen bağımlılıksız kanca.
- [hata-hafizasi-agent-memory](https://github.com/vandrak/hata-hafizasi-agent-memory): Ajanlar için yerel hata hafızası: hata, kök neden ve çözümü kaydeder, aynı hata dönünce gösterir.
- [oturum-devir-agent-handoff](https://github.com/vandrak/oturum-devir-agent-handoff): Bir ajan oturumunun kaldığı yerden başka oturumun ya da aracın HANDOFF.md ile devam etmesi.
- [t3-orkestra-multi-agent](https://github.com/vandrak/t3-orkestra-multi-agent): Maliyet bilinçli çok ajanlı orkestrasyon: devir kuralları, yedek zincirleri, plan denetimi, worktree şeritleri.
- [bayt-kanitli-re-reverse-engineering](https://github.com/vandrak/bayt-kanitli-re-reverse-engineering): Ajanların tersine mühendislik iddialarını (offset, struct, sağlama toplamı) dosya baytlarıyla doğrular.
- [kisa-video-kurgu-ffmpeg-shorts](https://github.com/vandrak/kisa-video-kurgu-ffmpeg-shorts): ffmpeg ile GPU gerektirmeden dikey kısa video (Shorts, Reels) kurgulayan skill ve CLI.

## Geliştiren

[Süleyman Arif Gürü](https://www.sektorpostasi.com/yazarlar/suleyman-arif-guru/), dijital pazarlama ve SEO uzmanı. Türkçe SEO, yapay zekâ araması ve ölçümleme üzerine yazılarını [Sektör Postası](https://www.sektorpostasi.com/)'nda yayımlıyor; diğer araçları için [github.com/vandrak](https://github.com/vandrak).

## Lisans

[MIT Lisansı](LICENSE)
