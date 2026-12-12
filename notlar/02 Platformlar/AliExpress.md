---
tags: [platform]
durum: çalışıyor
son-test: 2026-10-19
---
# AliExpress

**Dosya:** `scrapers/aliexpress_scraper.py` · **Link biçimi:** `www.aliexpress.com/item/3256807071843708.html`

> [!important] Teslimat ülkesi: İngiltere
> İstekler teslimat ülkesi **GB** olarak yapılıyor; konum sonucu tamamen değiştiriyor. Bkz. [[AliExpress teslimat ülkesi İngiltere]] ve [[AliExpress sonuçları teslimat ülkesine bağlı]].

## Arama
- Sayfa: `www.aliexpress.com/w/wholesale-<sorgu>.html` (doğrudan istekle açılıyor, tarayıcı gerekmiyor); ~60 ürün
- Ürünler **arama sonuç verisindeki `"productId"` sırasıyla** okunuyor. Sayfadaki `/item/` linkleri kullanılmıyor: "Related Searches" kutusu da `/item/` linki içeriyor ve bunlar ürün değil (2026-10-20'ye kadar 30 sonucun 12'si buradan geliyordu).
- Fiyat: `"salePrice":{…,"currencyCode":"GBP","minPrice":3.8,…}` — teslimat ülkesinin para birimi.
- Sayfa verisinde `displayTitle`, `starRating`, `tradeDesc` ("4,000+ sold").
- Yorum sayısı aramada yok → her aday ürün için yorum servisinden `totalNum` soruluyor (`yorum_sayisi`). İstekler arasında 1,5 sn bekleniyor; servis engellerse kalan ürünler için sorulmuyor (2026-11-23, bkz. [[2026-11-23 Platform kodu kontrolü]]). 30 ürünlük tarama bu yüzden ~1 dk sürer.
- **İngilizce sorgu** daha iyi sonuç veriyor.
- `SortType=total_tranpro_desc` kullanma: alakasız ürünler getiriyor.

## Yorumlar
- Servis: `feedback.aliexpress.com/pc/searchEvaluation.do?productId=...&lang=tr_TR&page=1&pageSize=20`
- Alanlar: `buyerFeedback` (orijinal), `buyerTranslationFeedback` (AliExpress'in Türkçe çevirisi), `buyerEval` (0–100 → /20 = yıldız), `evalDate` ("10 Eyl 2026" veya "Sep 10, 2026"), `buyerCountry`.
- **Orijinal metni** saklıyoruz; çeviri bizim analiz hattımızda yapılacak.
- Yorumların bir kısmı yazısız (yalnızca yıldız) veya çok kısa. Testte 519 yorumlu üründe 15 yorum için 29 kayıt elendi; ancak bu, filtre her alfabeye uygun hale getirilmeden **önceydi** (Korece/Rusça yorumlar da yanlışlıkla elendi). Düzeltilmiş filtreyle yeniden ölçülmeli.

## Ürün adı
Ürün sayfasında `<title>` **boş** geliyor; ad `og:title` etiketinde ("Portable 600ml Thermos Cup … - AliExpress 15"). Sondaki " - AliExpress 15" kırpılıyor (`urun_adi_bul`).

## Notlar
- `1005…` numaralı linkler global bölgede `aliexpress.us/item/3256….html` adresine yönleniyor (aynı ürün, farklı numara). Yorum servisi iki numarayla da çalışıyor.
- Arama bazen alakasız ürün getirebiliyor (bir denemede köpek su şişesi). Bkz. [[Açık Sorunlar]].
- Eski sürüm Playwright kullanıyordu; servis tarayıcısız çalıştığı için kaldırıldı (çok daha hızlı).
