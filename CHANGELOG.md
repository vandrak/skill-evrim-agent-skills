# Değişiklik günlüğü / Changelog

Biçim [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) düzenine, sürümleme [Anlamsal Sürümleme](https://semver.org/lang/tr/) kurallarına uyar.
The format follows Keep a Changelog; versions follow Semantic Versioning.

## [1.1.0] - 2026-12-25

### Eklendi / Added

- `lint_skill.py`: 6 güvenlik kuralı (`sec-bidi-unicode`, `sec-prompt-injection`, `sec-pipe-to-shell`, `sec-encoded-exec`, `sec-exfil-env`, `sec-hidden-html`). / Six security lint rules covering hidden unicode, prompt injection, shell pipe, encoded exec, secret/env exfiltration and hidden HTML comments.
- `lint_skill.py`: `trigger-collision` uyarısı; iki skill'in tetik ifadeleri çakışırsa (ortak ifade ya da Jaccard >= 0.6) uyarı verir. / `trigger-collision` warning when two skills share trigger phrases (common phrase or Jaccard >= 0.6).
- `lint_skill.py --eval <cases.json>`: çevrimdışı prompt-eşleştirme değerlendirmesi (`[{"prompt":..., "expect":...}]`); `--min-eval N` (varsayılan 80) eşik altında başarısız sayar. / Offline prompt-matching eval with `--eval` and `--min-eval` threshold (default 80).

### Değişti / Changed

- `lint_skill.py` ve `SKILL.md` sürümü `1.1.0`.
- 53/53 test geçiyor. / 53/53 tests pass.

## [1.0.0] - 2026-12-10

İlk açık sürüm. / First public release.

### Eklendi / Added

- `lint_skill.py`: Agent Skills belirtimine uyum denetimi. `name` için tire kuralları (baştaki, sondaki, çift tire), `>`/`|` blok `description`, `metadata` haritası türü ve `metadata.version` biçimi, `allowed-tools` biçimi, yaklaşık 5000 token'lık gövde uyarısı. / Agent Skills specification checks: hyphen rules for `name`, folded `description`, `metadata` map type and `metadata.version` format, `allowed-tools` format, a body-size warning near 5000 tokens.
- `lint_skill.py`: dosya başvuru denetimi. Markdown bağlantıları ve `scripts/`, `references/`, `assets/` yolları; eksik dosya, skill klasörü dışına çıkan başvuru ve `references/` içinde zincirleme başvuru. / File reference audit: Markdown links and `scripts/`, `references/`, `assets/` paths; missing files, references that leave the skill folder, chained references inside `references/`.
- `lint_skill.py --score` ve `--min-score`: `description` için 0-100 tetik puanı ve eksiklerin listesi. / A 0-100 trigger score for `description`, with what is missing.
- `lint_skill.py --format json|sarif`: kararlı kural kimlikleri, dosya ve satır bilgisi; bulunan sır değeri çıktıya yazılmaz. SARIF 2.1.0. / Stable rule ids with file and line; matched secret values are never printed.
- `paketle.py`: denetimden geçen skill'i `<ad>-<sürüm>.zip` olarak paketler (sıralı, sabit zaman damgalı, aynı girdi aynı SHA-256); `metadata.version` zorunlu; `--dogrula` ile arşiv kontrolü. / Packs a lint-clean skill into a reproducible versioned zip; requires `metadata.version`; `--dogrula` verifies an archive.
- `kur.py`: OpenCode için kullanıcı klasörü (`~/.config/opencode/skills`), resmî belgeden doğrulandı. / OpenCode user folder, verified against the official docs.
- `--version` bayrağı tüm betiklerde. / `--version` on every script.
- `skill-evrim` SKILL.md: `license`, `compatibility`, `metadata.version`; paketleme adımı. / SKILL.md gained `license`, `compatibility`, `metadata.version` and a packaging step.
- `docs/img/demo.svg` ve `docs/img/social.png`; yenilenen `overview` ve `logo` görselleri. / New demo card and social preview; refreshed overview and logo.

### Değişti / Changed

- Gerekli Python sürümü 3.9 ve üstü. / Python 3.9 or newer.
- README'ler (TR ve EN) yeni özelliklere göre baştan yazıldı. / Both READMEs rewritten.
- `lint_skill.py` içindeki bulgular artık yapılandırılmış (`lint_findings`); `lint` ve `lint_all` aynı metin çıktısını vermeye devam eder. / Findings are now structured; `lint` and `lint_all` keep their text output.

### Başlangıç kapsamı / Initial scope

- `lint_skill.py`, `drift.py`, `vault_kanit.py`, `kur.py`; Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot CLI, OpenCode ve `.agents/skills` için kurulum. / The linter, drift check, vault evidence tool and installer for the agent tools above.

[1.1.0]: https://github.com/vandrak/skill-evrim-agent-skills/releases/tag/v1.1.0
[1.0.0]: https://github.com/vandrak/skill-evrim-agent-skills/releases/tag/v1.0.0
