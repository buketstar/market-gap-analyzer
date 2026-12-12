---
tags: [test]
tarih: 2026-10-19
kategori: termos bardak
yorum-hedefi: 15
---
# 2026-10-19 — Beş platform uçtan uca testi

**Komut:** `python testler\platform_testi.py "termos bardak" 15`
**Akış:** her platformda `urun_ara` → en çok değerlendirmeli ürün → `kazimaya_basla(..., 15, kategori)`

## Sonuç (son çalıştırma)
| Platform | Arama | Kaydedilen | Süre | Seçilen ürün |
|---|---|---|---|---|
| Trendyol | 5 | 15 | ~2 sn | Korkmaz Freedom Plus (440 değerlendirme) |
| Hepsiburada | 5 | 15 | ~3 sn | Stanley Aerolight 0.35 L (2133) |
| Amazon | 5 | 15 | ~20 sn | Stanley Classic Legendary 0.35 L (610) |
| n11 | 5 | 15 | ~7 sn | Stanley Aerolight 0.47 L Krem |
| AliExpress | 5 | 15 | ~11 sn | Thermos Mug Leak-proof 600 ml (519) — "thermos mug" sorgusuyla |

## Yol boyunca bulunan ve düzeltilen sorunlar
1. **Trendyol arama 0 sonuç** — reklam filtresi `advert` alanına bakıyordu ama bu alan her üründe dolu. → `advert.advertId` kontrolü.
2. **Trendyol arama sayfası 403** — önce ana sayfadan çerez alınmalı.
3. **n11 Cloudflare** — 200 koduyla doğrulama sayfası. → `sayfa_al` yeniden deneme.
4. **AliExpress 2 yorum** — Türkiye kataloğu kısıtlı. → önce US, maskara testinden sonra GB konumu. Bkz. [[AliExpress teslimat ülkesi İngiltere]].
5. **Filtre Latin dışı alfabeleri eliyordu** — Korece/Rusça/Arapça yorumlar "içeriksiz" sayılıyordu. → her alfabeyle çalışan filtre; Çince/Japonca için harf sayımı.

## Veritabanı durumu (test sonrası)
- Toplam 37 ürün, 368 yorum; `yorum_analizleri` boş.
- "termos bardak" kategorisinde 5 platformdan **9 ürün** (bazı platformlarda iki ayrı çalıştırmadan iki ürün).

## Sonradan yapılan veri düzeltmeleri
- "thermos mug" kategorisiyle kaydedilen 2 AliExpress ürünü (35, 37) → "termos bardak".
- AliExpress ürün adları "AliExpress ürünü …" yerine gerçek adlarıyla güncellendi (31, 35, 36, 37).
- Ürün 36 (köpek su şişesi, alakasız) kategoriden çıkarıldı.

Bundan sonra AliExpress İngilizce sorguyla şöyle test edilir: `python testler\platform_testi.py "termos bardak" 15 AliExpress="thermos mug"`

## Sonraki test
- Aynı test **"maskara"** kategorisiyle (ikinci sektör).
- Düzeltilmiş filtreyle AliExpress'te kaç yorumun elendiğini yeniden ölç.
