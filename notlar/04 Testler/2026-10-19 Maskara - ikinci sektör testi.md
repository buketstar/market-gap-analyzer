---
tags: [test]
tarih: 2026-10-19
kategori: maskara
yorum-hedefi: 15
---
# 2026-10-19 — Maskara: ikinci sektör testi

**Amaç:** Termostan (ev eşyası) sonra kozmetikte de aynı kodun çalıştığını görmek.
**Komut:** `python testler\platform_testi.py "maskara" 15 Trendyol Hepsiburada Amazon n11 AliExpress="mascara"`

## Sonuç
| Platform | Kaydedilen | Seçilen ürün | Puan dağılımı |
|---|---|---|---|
| Trendyol | 15 | L'Oréal Telescopic (60.411 değerlendirme) | 15×5★ |
| Hepsiburada | 24 *(9 + 15, iki çalıştırma)* | L'Oréal Telescopic (13.481) | 20×5★, 4×4★ |
| Amazon | 15 | L'Oréal Telescopic (137) | 12×5★, 2×4★, 1×1★ |
| n11 | 15 | L'Oréal Telescopic Gold (1.547) | 9×5★, 5×4★, 1×1★ |
| AliExpress | 15 *(GB konumuyla, 3. deneme)* | O.TWO.O 3D Mascara (2.833 yorum) | 15×5★ |

İkinci sektörde 5 platformun hepsi çalıştı. Trendyol, Hepsiburada, Amazon ve n11 kendiliğinden aynı ürünü (L'Oréal Telescopic) seçti → aynı ürünü platformlar arası karşılaştırma imkânı. AliExpress yorumları Rusça, Ukraynaca ve Japonca; düzeltilmiş filtre hiçbirini yanlışlıkla elemedi.

## Bulunan ve düzeltilen sorunlar
1. **Hepsiburada `-pm-HB…` kodu** — asıl ürün kodu bu üründe `HBCV…` değil, satıcı kodu biçimindeydi (`SGGNRLORTL-BL`). Sayfanın kendi kullandığı `skuList` alanından okunuyor. AirPods ile de tekrar doğrulandı (2.442 yorum). İlk çalıştırma bu yüzden yedek yönteme düşüp 9 yorumda kalmıştı.
2. **Amazon araması bir kez 0 sonuç** — 200 koduyla doğrulama sayfası. n11'deki yeniden deneme `ortak.sayfa_al` olarak ortak modüle taşındı; Amazon araması da kullanıyor.
3. **AliExpress alakasız ürün** — US konumunda "mascara" aramasında en çok yorumlu ürün tek kullanımlık maskara fırçası, "waterproof mascara"da kirpik yapıştırıcısı çıktı (ikisi de kategoriden çıkarıldı). Altı ülke karşılaştırılınca sorunun konum olduğu anlaşıldı; **GB**'ye geçilince gerçek maskaralar geldi. Bkz. [[AliExpress sonuçları teslimat ülkesine bağlı]].

## Bulgular
- Hepsiburada'da maskarada da *"Başta görünsün diye 5 yıldız çünkü ürün çakma"* → [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]] artık iki sektörde.
- n11'de ters yönde çelişki: *"kaçıncı alışım bilmiyorum artık çok güzel bi rimel"* → **1★**.
- n11'de filtre 11 yorum eledi; "Mağazadan çok memnun kaldım", "eşim beğendi" gibi bilgisizler yine geçti → [[Açık Sorunlar]].
