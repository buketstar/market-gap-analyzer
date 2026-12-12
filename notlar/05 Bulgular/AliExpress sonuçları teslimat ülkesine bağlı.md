---
tags: [bulgu, sunum]
tarih: 2026-10-19
---
# AliExpress sonuçları teslimat ülkesine bağlı

**Bulgu:** AliExpress'te aynı arama, seçili teslimat ülkesine göre tamamen farklı ürünler getiriyor. Kategori değil **konum** belirleyici.

## Kanıt — ilk 6 ürünün toplam yorum sayısı (2026-10-19)
| Ülke | "mascara" | "thermos mug" |
|---|---|---|
| TR | **1** — alakasız (cadılar bayramı maskesi, kamp sandalyesi) | ≤4 yorumlu birkaç ürün |
| US | 87 — kirpik aksesuarları, fırçalar | 990 |
| DE / FR / ES | 73–85 — kirpik aksesuarları | — |
| **GB** | **4.690 — gerçek maskaralar** (tek üründe 2.833) | **3.112** |

- Türkiye seçiliyken katalog çok kısıtlı; gerçek tarayıcıyla da aynı sonuç alındı → bot engeli değil.
- ABD ve AB ülkeleri kozmetik gönderimini kısıtlıyor gibi görünüyor; arama maskara yerine aksesuarları öne çıkarıyor.
- İngiltere her iki kategoride de en geniş katalogu veriyor → [[AliExpress teslimat ülkesi İngiltere]].

## Yanlış ilk yorum (düzeltildi)
İlk maskara testinde (US) sonuç kirpik fırçası ve yapıştırıcısı çıkınca "AliExpress kozmetikte zayıf" diye not almıştık. Konum değiştirilince bunun yanlış olduğu anlaşıldı. **Ders:** bir veri kaynağını "kötü" ilan etmeden önce erişim koşullarını (konum, dil, giriş) değiştirip dene.

## Neden önemli (sunum)
- Veri toplamanın "linki ver, yorumu al" kadar basit olmadığını, **veri kaynağının erişim koşullarının sonucu değiştirdiğini** gösteren somut örnek (veri kalitesi / örneklem yanlılığı).
- AliExpress yorumları dünyanın her yerinden geliyor → [[AliExpress yorumları çok dilli]]. GB konumunda maskara yorumları Rusça, Ukraynaca, Japonca.
- Ajan için kural hâlâ geçerli: ürün başlığı kategoriyle alakasızsa (fırça ≠ maskara) yorum çekme.

İlgili: [[AliExpress]], [[2026-10-19 Maskara - ikinci sektör testi]]
