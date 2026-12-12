---
tags: [test, pazar-haritasi]
tarih: 2026-10-20
kategori: termos bardak
---
# 2026-10-20 — Pazar taraması: termos bardak (Adım 1)

**Komut:** `python analiz\pazar_haritasi.py "termos bardak" --tara AliExpress="thermos mug"`
**Akış:** her platformda ilk 30 ürün → fiyat, marka, puan, değerlendirme sayısı → `urunler` + `fiyat_gecmisi` → platform içi segmentler (fiyatın alt/orta/üst üçte biri)

## Sonuç: 5 platform, 149 fiyatlı ürün
| Platform | Ürün | Fiyat aralığı | Ortanca | Not |
|---|---|---|---|---|
| Trendyol | 30 | 322–1.999 TL | 630 TL | En iyi tablo: yerli markalar önde |
| Hepsiburada | 30 | 680–3.389 TL | 1.375 TL | Neredeyse tamamı Stanley varyantları |
| Amazon | 29 | 276–1.899 TL | 1.439 TL | Nespresso, Stanley, Contigo |
| n11 | 30 | 537–2.585 TL | 1.310 TL | Ekonomik segment **alakasız** (bebek bardağı) |
| AliExpress | 30 | £3,51–14,09 | £5,20 | Tyeso markası öne çıkıyor |

### Trendyol segmentleri
| Segment | Fiyat | Talep (değerlendirme) | Ağırlıklı puan | Liderler |
|---|---|---|---|---|
| Ekonomik | 322–550 TL | 3.807 | **3,92** | Genel Markalar dijital termos, Karaca Skyfall |
| Orta | 590–750 TL | **6.621** | 4,30 | Cooker Çift Kat (5.695) |
| Premium | 762–1.999 TL | 2.274 | **4,44** | Stanley Transit, Korkmaz Freedom Plus |

Markalar (talebe göre): **Cooker 5.969**, Genel Markalar 1.849, Karaca 1.717, Korkmaz 1.560, Stanley 661

**İlk boşluk adayı:** Ekonomik segmentte puan belirgin düşük (3,92 vs 4,44) → "ucuz termoslarda memnuniyet düşük". Nedenini yorumlar söyleyecek (Adım 5).

## Bulunan ve düzeltilen hatalar
1. **n11 fiyatı 100 kat** — ld+json fiyatı "539.47" (nokta ondalık); okuyucu noktayı binlik sanıp 53.947 TL yaptı. `fiyat_oku`: noktadan sonra 1–2 hane → ondalık, 3 hane → binlik.
2. **AliExpress "Related Searches" linkleri ürün sanılıyordu** — sayfadaki `/item/` linklerinin 12/30'u arama sonucu değil, "ilgili aramalar" kutusuydu. Artık yalnızca arama sonuç verisindeki `productId` sırası kullanılıyor (fiyatlı ürün 17/30 → 29/30). Önceki testlerde görülen bazı alakasız AliExpress ürünleri muhtemelen buradan geliyordu.
3. Yeni ürünün `guncellenme_tarihi` (yorum çekme zamanı) sütun varsayılanıyla "şimdi" yazılıyordu → tarama sonrası boşaltılıyor.

## Adım 2'nin gerekçesi (bu testte görülen)
- **Varyant tekrarı:** Hepsiburada'da aynı Stanley'nin renkleri ayrı ürün, hepsi aynı değerlendirme sayısıyla (2.136, 1.896, 5.091) → talep katlanıyor. Aynı ürün birleştirilmeli.
- **Alakasız ürünler:** n11'de Munchkin bebek alıştırma bardağı (ekonomik segmentin tamamı), araç içi su ısıtıcısı. Kaba kelime kontrolü ("bardağı" ⊃ "barda") yakalayamıyor → LLM kontrolü şart.
- **Marka eksik:** yalnızca Trendyol ve n11 ayrı marka veriyor; diğerlerinde başlıktan çıkarılmalı (LLM).

İlgili: [[Market gap analyzer akışı - 7 adım]], [[Açık Sorunlar]]
