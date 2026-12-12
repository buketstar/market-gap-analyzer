---
tags: [karar]
tarih: 2026-10-19
durum: kabul
---
# Test aşamasında 15 yorum sınırı

**Karar:** Geliştirme ve test sırasında ürün başına **15 yorum** çekiliyor. Sistem oturduktan sonra **~100** yoruma çıkılacak.

**Neden:**
- Testler hızlı biter (beş platform birkaç saniye–20 sn).
- Platformları gereksiz yere yormayız; Trendyol testlerde geçici 429 engeli vermişti.
- Gemini kotası (ücretsiz) hızlı dolmaz.

**100'e çıkarken kontrol edilecekler:** engellenme ([[Açık Sorunlar]]), Gemini süresi, Amazon'da buton tıklama sayısı (100 yorum = ~10 tıklama).

> **Güncel (2026-11-30):** Sınır 30 yoruma çıkarıldı ve yorumlar en yeni sırayla çekiliyor → [[Yorumlar en yeni sırayla, ürün başına 30]]
