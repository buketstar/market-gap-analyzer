---
tags: [test, yontem]
tarih: 2026-10-19
---
# Veri doğrulama yöntemi

Scraper'ların doğru veri topladığını **elle** kontrol etmek için. Yapay zekâ analizine geçmeden önce her yeni kategoride yapılmalı; hatalı veriyle yapılan analiz de hatalı olur.

## Adımlar
1. **Veri topla** (çıktıda `[elendi]` satırları filtrenin attığı yorumları gösterir):
   `python testler\platform_testi.py "<kategori>" 15`
   *Ya da kendi seçtiğin tek bir ürünün linkiyle:* `python scrapers\main_scraper.py` → link, yorum sayısı (boş = 15) ve kategori sorar.
2. **Rapor al:**
   `python testler\kontrol.py "<kategori>" 10`
   **Tüm yorumları tam metinle almak için:** `python testler\kontrol.py "<kategori>" --disa-aktar` →
   - Excel: `testler\ciktilar\<kategori>.csv` (boş "Kontrol" ve "Not" sütunlarıyla)
   - Obsidian: `04 Testler\Yorum kontrolü - <kategori>.md` (her yorumun yanında onay kutusu; yeniden üretilirse işaretler silinir)
3. **Her ürün için** raporda verilen linki tarayıcıda aç ve şunları karşılaştır:

| Kontrol | Nasıl | Hata örneği |
|---|---|---|
| Ürün alakalı mı? | Ürün adı/sayfası kategoriyle aynı ürün mü? | Maskara yerine kirpik fırçası |
| Yorum gerçek mi? | Örnek yorumu sitede ara (Ctrl+F) | Arayüz metni ("Sepete ekle") yorum diye kaydedilmiş |
| Puan doğru mu? | Sitede o yorumun yıldızı aynı mı? | Eski hata: herkese 5★, Amazon'da 0★ |
| Tarih doğru mu? | Sitede yorumun tarihi aynı mı? | Ay/gün karışması |
| Filtre doğru mu? | `[elendi]` satırlarında ürün hakkında bilgi veren yorum var mı? | Korece/Rusça yorumların yanlışlıkla elenmesi (düzeltildi) |
| Tekrar var mı? | Otomatik kontrol | Aynı yorum iki kez |

4. **Filtrede hata bulursan** (bilgisiz yorum kalmış ya da yararlı yorum elenmiş): örneği `testler\filtre_testi.py` içindeki `ELENMELI` / `KALMALI` listesine ekle, filtreyi düzelt, test 100% olana kadar çalıştır; sonra `python testler\filtre_uygula.py` ile kayıtlı veriyi kontrol et (`--sil` ile temizle).
5. **Sonucu kaydet:** [[Test Şablonu]] ile tarihli bir test notu; bulunan hata varsa [[Açık Sorunlar]].

## Bilinen sınırlar
- Siteler yorumları kendi sıralamasıyla gösterir (en faydalı / en yeni). Kaydettiğimiz ilk 15 yorum ile sitede ilk görünen 15 yorum birebir aynı olmayabilir; örnek yorumu **Ctrl+F ile aramak** daha güvenilir.
- AliExpress yorumları yabancı dilde; sitede çeviri açıksa metin Türkçe görünebilir.
- `kontrol.py`'nin "alakalı mı?" uyarısı kelime eşleşmesine dayanır; İngilizce adlı ürünlerde ("Mascara") yanlış alarm verebilir.
- Amazon'da yorumları görmek için girişli olmak gerekir.

## Yapay zekâ için ayrı doğrulama (Faz 5)
Bu yöntem yalnızca **veri toplamayı** doğrular. Yapay zekânın konu/duygu etiketlerinin doğruluğu ayrıca ölçülecek: ~100 yorum elle etiketlenip modelin etiketleriyle karşılaştırılacak (doğruluk, F1). Elle çıkarılmış referans örneği: [[Stanley termos - şikâyet temaları]].
