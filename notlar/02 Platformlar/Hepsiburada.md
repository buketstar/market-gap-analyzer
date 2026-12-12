---
tags: [platform]
durum: çalışıyor
son-test: 2026-10-19
---
# Hepsiburada

**Dosya:** `scrapers/hepsiburada_scraper.py` · **Link biçimi:** `...-p-HBCV0000XXXXXX` veya `...-pm-HBC0000XXXXXX`

## Arama
- Sayfa: `www.hepsiburada.com/ara?q=...` (doğrudan istekle açılıyor)
- Her ürün kartı (`article`) metninde: *"Ürün puanı 3.8, 1888 değerlendirme"* → puan ve değerlendirme sayısı buradan okunuyor.

## Yorumlar
- Servis: `user-content-gw-hermes.hepsiburada.com/queryapi/v2/ApprovedUserContents?sku=...&from=0&size=20`
- Alanlar: `review.content`, `star`, `createdAt`, ayrıca `featureStars` (ör. Ses Kalitesi, Şarj — kategoriye özel alt puanlar).

> [!important] `-pm-` linkleri
> `-pm-` kodu ürün grubunu gösterir; servis bu kodla **0 yorum** döner. Asıl kod, yorum sayfasının yorumları yüklerken kendisinin kullandığı `"skuList"` alanından okunuyor (`urun_sku_bul`). Bu kod iki biçimde olabiliyor:
> - AirPods 4: `HBC0000700VEO` → `HBCV0000700VEP` (2.442 yorum)
> - L'Oréal Telescopic: `HB0000043M2J` → **satıcı kodu** `SGGNRLORTL-BL` (13.481 yorum)
>
> İlk sürüm yalnızca `HBCV…` arıyordu; maskara testinde kod bulunamayıp yedek yönteme (~10 yorum) düşmüştü. 2026-10-19'da düzeltildi.

## Yedek yöntem
Yorum sayfasındaki `application/ld+json` `Review` blokları (puan ve tarihle).

## Not
Kullanıcıların verdiği yıldız Hepsiburada'nın kendi verisinde de metinle çelişebiliyor → [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]
