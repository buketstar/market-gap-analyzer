---
tags: [karar]
tarih: 2026-10-20
durum: uygulandı
---
# Önbellek: arama 1 gün, yorum 7 gün

**Karar:** Aynı istek tazelik süresi içinde tekrar gelirse siteye gidilmez, veritabanındaki önceki sonuç döner.

| Ne | Süre | Nerede tutuluyor | Neden bu süre |
|---|---|---|---|
| Arama sonuçları (hangi ürünler, kaç değerlendirme) | **1 gün** | `arama_onbellegi` tablosu (JSON) | Sıralama, fiyat ve kampanyalar sık değişir |
| Bir ürünün yorumları | **7 gün** | `urunler.guncellenme_tarihi` = son çekim zamanı | Popüler bir üründe bir haftada eklenen yorumlar genel tabloyu değiştirmez |

Süreler `scrapers/platformlar.py` içinde: `ARAMA_TAZELIK`, `YORUM_TAZELIK`.

## Kurallar
- Ürün süre içinde çekilmiş **ve** yeterli yorumu varsa → önbellek. *Daha fazla yorum istenirse* (ör. önce 15, şimdi 100) siteye gidilir; kayıtlı yorumlar tekrar eklenmez.
- Boş arama sonucu (engellenme olabilir) önbelleğe **yazılmaz**.
- Ürün, linkin biçimi farklı olsa da tanınır (takip parametreleri, `-yorumlari` eki…): her platformun `temel_link(url)` fonksiyonu.
- Zorla yenilemek için: `python testler\platform_testi.py "<kategori>" 15 --yenile` (kodda `yenile=True`).

## Neden
- **Engellenme riski azalır** — Trendyol 429, n11/Amazon doğrulama sayfası testlerde görüldü.
- **Hız:** spor ayakkabı testi önbellekle 1 sn; önbelleksiz ~50 sn.
- **Canlı demo:** önceden çekilmiş kategoriler sunumda anında açılır.
- Ajan aynı kategoriyi tekrar analiz ettiğinde gereksiz istek atmaz.

## Ölçüm (2026-10-20, spor ayakkabı, 5 platform)
1. çalıştırma: aramalar siteden (önbellek boştu), yorumlar 4/5 önbellekten. Amazon'da arama sonucu değiştiği için (reklam filtresi düzeltmesi) yeni bir ürün seçildi ve siteden çekildi.
2. çalıştırma: **10/10 istek önbellekten, toplam 1 sn.**

İlgili: [[Mimari]], [[Ortak scraper arayüzü]]
