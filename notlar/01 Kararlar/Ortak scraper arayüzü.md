---
tags: [karar]
tarih: 2026-10-19
durum: uygulandı
---
# Ortak scraper arayüzü

**Karar:** Her platform modülü aynı iki fonksiyonu sağlar:

```python
urun_ara(sorgu, adet=5)
# -> [{platform, baslik, link, puan, degerlendirme_sayisi, (satis_adedi)}]

kazimaya_basla(url, hedef_yorum_sayisi, kategori=None)
# -> {platform, link, urun_adi, urun_id, kaydedilen, elenen, hata}
```

Filtreleme, tekrar kontrolü ve veritabanına yazma `scrapers/ortak.py` içindeki `yorumlari_kaydet` fonksiyonunda tek yerden yapılır. Scraper'lar yalnızca `(metin, puan, tarih)` üretir.

**Neden:**
- Ajan beş platformu aynı biçimde araç olarak çağırabilir.
- Yeni bir platform eklemek = bu iki fonksiyonu yazan bir dosya + `platformlar.py`'ye bir satır. Sunumda "genişletilebilir mimari" olarak anlatılabilir.
- Önceden her scraper'da filtre ve kayıt kodu ayrı ayrı tekrarlanıyordu; n11 sabit 5★ yazıyordu, bazıları tarih kaydetmiyordu.

**Ortak yardımcılar (`ortak.py`):**
- `istek_at` — 403/429/5xx'te 15→30→60 sn bekleyip tekrar dener; 404 gibi kalıcı hatalarda hemen vazgeçer.
- `yedekli` — birincil kaynak (servis) hiç yorum vermezse yedek kaynağa (sayfa HTML'i) geçer.

İlgili: [[Mimari]], [[2026-10-19 Beş platform uçtan uca testi]]
