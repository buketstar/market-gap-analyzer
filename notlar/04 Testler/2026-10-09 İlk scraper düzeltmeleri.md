---
tags: [test]
tarih: 2026-10-09
---
# 2026-10-09 — İlk scraper düzeltmeleri

Tek tek link verilerek yapılan elle testler. Bu turda bulunan ve düzeltilen hatalar:

| Platform | Ürün | Sonuç | Bulunan hata → düzeltme |
|---|---|---|---|
| Trendyol | L'Oréal Telescopic maskara | 10 yorum | Sabit 5★ → gerçek puan; sayfa HTML'inde yalnızca fotoğraflı 30 yorum ve `?pi=` çalışmıyor → yorum servisi bulundu |
| Hepsiburada | Flormar Color Treasure maskara | 10 yorum | Sabit 5★ → gerçek puan; yorum servisi kullanıldı |
| Hepsiburada | Nike Elemental çanta | 10 yorum | — |
| Hepsiburada | AirPods 4 (`-pm-` link) | 10 yorum | `-pm-` kodu servisten 0 yorum → asıl ürün kodu (HBCV) sayfadan okunuyor |
| Amazon | Flormar Sheer Up ruj | 10 yorum | "5 yıldız üzerinden 4,0" metninden **0** puan okunuyordu → düzeltildi |
| Amazon | Stanley Aerolight termos | 39 yorum | Giriş yokken ~13 yorum sınırı → kalıcı profil; `pageNumber` yok sayılıyor → "daha fazla göster" butonu |

**Temizlik:** İlk Trendyol çalıştırmasından kalan, hepsi yanlışlıkla 5★ kaydedilmiş 10 yorum silindi (yorum_id 154–163).

İlgili: [[Amazon kalıcı tarayıcı profili]], [[Stanley termos - şikâyet temaları]], [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]
