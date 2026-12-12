---
tags: [platform]
durum: çalışıyor
son-test: 2026-10-19
---
# Amazon (amazon.com.tr)

**Dosya:** `scrapers/amazon_scraper.py` · **Link biçimi:** `.../dp/ASIN` (10 karakter)

## Arama
- Sayfa: `www.amazon.com.tr/s?k=...` (doğrudan istekle açılıyor)
- Kartlar: `div[data-component-type="s-search-result"][data-asin]`.
- **Sponsorlu kartlar** atlanıyor: `AdHolder` sınıfı **veya** `.puis-sponsored-label-text` **veya** "Sponsorlu" ile başlayan başlık (bazı reklamlarda `AdHolder` yok — 2026-10-20).
- **Başlık:** moda kategorilerinde kartta iki `h2` var (marka + ürün adı); ikisi birleştiriliyor. Tek `h2` alan eski kod yalnızca "adidas" döndürüyordu.
- Değerlendirme sayısı kart üzerindeki sayıdan okunuyor.
- Arada 200 koduyla doğrulama sayfası dönüyor (maskara testinde bir kez 0 sonuç). `ortak.sayfa_al` sayfada `s-search-result` görene kadar yeni oturumla tekrar deniyor.

## Yorumlar
- Tüm yorumlar sayfası: `/product-reviews/ASIN?reviewerType=all_reviews` → **giriş gerekiyor**. Bkz. [[Amazon kalıcı tarayıcı profili]].
- `pageNumber` parametresi **yok sayılıyor**; daha fazla yorum `[data-hook="show-more-button"]` ("10 tane daha yorum göster") ile yükleniyor.
- Yıldız metni: *"5 yıldız üzerinden 4,0"* — eski kod son sayıyı alıp **0** kaydederdi; düzeltildi (`yildiz_oku`).
- Tarih: *"Türkiye'de 21 Eylül 2026 tarihinde değerlendirildi"* → `tarih_oku`.

## Notlar
- Tek çalıştırma ~20 sn (tarayıcı açılıyor).
- Amazon TR başka ülkelerdeki yorumları da gösteriyor (İngilizce, Fransızca…).
- Profil kilitliyken (başka bir çalıştırma açıkken) ikinci bir çalıştırma başlatılamaz.
