---
tags: [karar]
tarih: 2026-10-19
durum: uygulandı
---
# Platform listesi — Sahibinden çıkarıldı

**Karar:** Kesinleşen platformlar: [[Trendyol]], [[Hepsiburada]], [[Amazon]], [[n11]], [[AliExpress]].

**Neden Sahibinden yok:** Sahibinden bir ilan sitesi; ürün yorumu yok. Eski scraper ilan açıklamalarını "yorum" diye kaydediyor ve hepsine sabit 5★ veriyordu. Bu veri müşteri sesi değil, satıcı metni; analizi bozar.

**Etkisi:** Sunum formunda "six e-commerce platforms" yazıyor → düzeltilmeli. Bkz. [[Açık Sorunlar]].

`scrapers/sahibinden_scraper.py` dosyası duruyor ama `platformlar.py`'de kayıtlı değil, hiçbir yerden çağrılmıyor.
