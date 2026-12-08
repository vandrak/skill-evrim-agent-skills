---
name: skill-evrim
description: Oturum duzeltmelerinden, tekrarlanan is akislarindan veya teknik makale/kitaplardan kanitli skill taslagi cikarir (task-observer + book-to-skill + asd-ste100). Kullanici onayi olmadan mevcut skill'e dokunmaz.
---

# Skill Evrim & Dokumandan Skill Uretimi

1. **Kanit Topla (`task-observer`):** Yalnızca oturumda gercekten yasanan düzeltme, tekrar veya karar kalibini al; varsayimla kural uydurma.
2. **Dokumani Yapilandir (`book-to-skill`):** Makale/kitap/reponun yalniz uygulanabilir karar agacini, esiklerini ve dogrulama komutunu cikar.
3. **Kesin Dil (`asd-ste100`):** Her madde tek anlamli, kisa emir cumlesi olsun; belirsiz sifatlari ve dolgu kelimeleri sil.
4. **Tekrarlanan Akisi Koda Indirge (`swamp`):** 2+ kez ayni sirayla tekrarlanan mekanik akisi tip-guvenli tek betige/workflow'a cevir; LLM kararini yalniz yargi gereken adima birak.
5. **Onay Kapisi:** Taslagi ve gerekcesini goster; **kullanici acikca onaylamadan mevcut skill dosyalarini degistirme** ve yeni skill'i `skillspector scan --no-llm` ile tara.
