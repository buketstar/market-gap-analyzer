---
tags: [bulgu, yapay-zeka, yontem]
tarih: 2026-11-24
kategori: termos bardak
---
# Model seçimi bulguyu değiştirdi

**Bulgu:** Aynı 135 termos yorumunda konu keşfi iki modelle yapıldı. Etiketleme ve fırsat formülü aynı; yalnızca konu listesi farklı.

| | Liste #1 — gemini-3.5-flash-lite | Liste #3 — gemini-3.5-flash (3.6) |
|---|---|---|
| Orijinallik | "orjinallik ve kalite" (birleşik) | **"Orijinallik ve Garanti"** + **"Malzeme ve Üretim Kalitesi"** (ayrı) |
| 1. fırsat | orjinallik ve kalite (10 olumsuz) | Malzeme ve Üretim Kalitesi (10 olumsuz) |
| Orijinallik şikâyeti | 1. fırsatın içinde görünmez | 4 olumsuz, endeks 12 |
| Koku | ayrı konu (koku problemi) | malzeme kalitesinin içinde |
| Diğer | 7 genel övgü | "Genel Memnuniyet" konusu var |

Ayakkabıda da güçlü model "Orijinallik"i ayrı konu yaptı ([[2026-11-24 Spor ayakkabı - uçtan uca hat]]).

## Neden önemli
- Konu listesi analizin **ölçüsü**: konular birleşik olursa iki farklı sorun tek bir büyük fırsat gibi görünür ("güven" bulgusu abartılmıştı → [[Premiumda sorun ürün değil güven]] düzeltildi).
- Bu yüzden konu listeleri **sürümlü** ([[PostgreSQL şeması]]): iki liste ve etiketleri yan yana durdu, fark ölçülebildi.
- Karar: konu keşfi (kategori başına 1 istek) her zaman güçlü modelle; çok istekli etiketleme flash-lite ile ([[Gemini kota planı]]).

## Sunumda nerede kullanılır
"Modele neden güvenelim?" sorusu ([[Olası Sorular]]): sonuç modele duyarlı → sürümleme + F1 ile ölçüm + güçlü model seçimi.

İlgili: [[Prompt Günlüğü]], [[2026-11-23 Boşluk analizi - termos bardak]]
