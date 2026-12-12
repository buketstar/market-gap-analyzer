---
tags: [test, kod-inceleme]
tarih: 2026-11-23
kategori: termos bardak
---
# 2026-11-23 — Platform kodu kontrolü

Beş scraper + `ortak.py` + `platformlar.py` gözden geçirildi; veritabanındaki termos taraması (Adım 1) ile karşılaştırıldı.

## Veritabanı kontrolü (termos bardak, Adım 1 kayıtları)
| Platform | Ürün | Puan boş | Değerlendirme boş | Fiyat boş | Marka boş |
|---|---|---|---|---|---|
| Trendyol | 30 | 1 | 1 | 0 | 0 |
| Hepsiburada | 30 | 0 | 0 | 0 | 0 (başlıktan) |
| Amazon | 30 | 2 | 2 | 1 | 7 |
| n11 | 30 | **27** | 2 | 0 | 0 |
| AliExpress | 33 | 6 | 3 | 3 | 26 (beklenen) |

## Bulunan ve düzeltilen sorunlar
1. **n11 puanı** — yanlış alandan okunuyordu (yalnızca sponsorlu kutuda bulunan `reviewSatisfyScore`). Artık kartın yıldız çubuğu genişliğinden. Canlı test: 30 ürün, puan boş 2 (0 değerlendirmeli), değerlendirme boş 0. Ayrıntı: [[n11]].
   - Yan etki de giderildi: eski kodda 0 değerlendirmeli ürün `"0"` → **0.0 puan** alıyordu.
2. **Yorum hedefi** — `platformlar.yorum_cek` hedefi *yeni yorum* olarak iletiyordu (15 kayıtlıyken 100 istenince 115 olurdu). Artık hedef = ürün başına toplam; eksik kadarı çekilir, özet `mevcut` alanını da döndürür.

## Kontrol edilip sorun bulunmayanlar
- Hepsiburada değerlendirme sayısı binlik ayırıcı olmadan geliyor (en büyük: 5091) → regex doğru.
- `fiyat_oku` Türkçe ve makine biçimlerini doğru ayırıyor.
- Filtre regresyon testi: `python testler\filtre_testi.py` → 28/28.

3. **AliExpress engellenme riski** — aramada her ürünün yorum sayısı ayrı istekle soruluyor (30 ürün = 30 istek) ve aralarında bekleme yoktu. Artık istekler arasında 1,5 sn bekleniyor (`SAYI_ISTEGI_BEKLEME`). Servis bir kez engellerse (cevap yok / JSON yerine doğrulama sayfası) kalan ürünler için sorulmuyor, sayıları boş kalıyor. "Engellendi" ile "servis cevap verdi ama sayı yok" ayrı tutuluyor; sayısı eksik tek ürün diğerlerini durdurmuyor. Canlı test ("thermos mug", 10 ürün): 23 sn, 10/10 değerlendirme sayısı dolu.
4. **Marka kaydı yavaşlığı** — `_marka_id` her ürün için tüm marka tablosunu okuyordu. Artık tablo oturum başına bir kez okunup sözlükte tutuluyor (`session.info["markalar"]`). Karşılaştırma bilinçli olarak Python'da: SQLite'ın `lower()` fonksiyonu Türkçe harfleri küçültmüyor. Test: "Stanley" = "STANLEY"; "  Deneme  Markası " ile "deneme markası" tek kayıt (test geri alındı).

## Sonraki adım
- Termos taramasını yenile (n11 puanları) → Adım 2 temizlemeyi yeniden çalıştır. Bkz. [[Yol Haritası]].
