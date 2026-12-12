---
tags: [platform]
durum: çalışıyor
son-test: 2026-10-19
---
# Trendyol

**Dosya:** `scrapers/trendyol_scraper.py` · **Link biçimi:** `.../marka/urun-adi-p-123456789`

## Arama
- Servis: `apigw.trendyol.com/discovery-sfint-search-service/api/search/products?q=...`
- Önce `www.trendyol.com` ana sayfası açılıp çerez alınmalı; yoksa arama sayfası **403**.
- Ürün başına `ratingScore.averageRating` ve `ratingScore.totalCount` (değerlendirme sayısı) geliyor.
- Reklam ayırt etme: `advert` alanı **her üründe** var; reklamda `advert.advertId` dolu.

## Yorumlar
- Servis: `apigw.trendyol.com/discovery-storefront-trproductgw-service/api/review-read/product-reviews/detailed?contentId=...`
- Zorunlu parametreler: `storefrontId=1&culture=tr-TR&countryCode=TR&language=tr` — yoksa *"Required country information is wrong or missing"* (418).
- Alanlar: `comment`, `rate` (1–5), `createdAt` (ms). Sayfa başına 20 yorum.
- Servis ayrıca `aiSummary` (Trendyol'un kendi yapay zekâ özeti) ve konu etiketleri (`tags`: Paketleme, Kalite, Fiyat… duygu oranlarıyla) döndürüyor → **Faz 5'te bizim konu analizimizle karşılaştırma için kullanılabilir.**

## Yedek yöntem
Ürün sayfası HTML'inde yalnızca fotoğraflı ilk ~30 yorum var (`reviewImages`). `?pi=2` sayfa değiştirmiyor.

## Sorunlar
- Kısa sürede çok istek → **429**, birkaç dakika sürebiliyor. `istek_at` bekleyip yeniden deniyor.
- Eski kod her yoruma sabit 5★ yazıyordu (2026-10-09'da düzeltildi).
