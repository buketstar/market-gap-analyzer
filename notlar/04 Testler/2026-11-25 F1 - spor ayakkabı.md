---
tags: [test, f1, faz-5]
tarih: 2026-11-25
kategori: spor ayakkabı
---
# 2026-11-25 — F1: spor ayakkabı (61 yorum, kullanıcının kör etiketleri)

**Komut:** `python analiz\degerlendirme.py` · Konu listesi #2 (gemini-3.5-flash), etiketler flash-lite. Yöntem: [[F1 ölçüm yöntemi]].

## Sonuç
| Ölçüt | Tüm örneklem (61) | Rastgele katman (50) |
|---|---|---|
| **Şikâyet var mı** (yorum düzeyi) | **F1 0,94** (kesinlik 0,96, duyarlılık 0,92; 24 şikâyetçi yorum) | |
| Konu tespiti mikro F1 | 0,66 (kesinlik 0,86, duyarlılık 0,53) · makro 0,72 | 0,69 |
| — "Genel Memnuniyet" hariç | **0,76** (kesinlik 0,84, duyarlılık 0,69) | |
| Konu + duygu (ABSA) mikro F1 | 0,61 | 0,64 |
| Duygu doğruluğu (ortak konularda) | **%93** (96 konu) | |
| Olumsuz konu F1 | 0,51 (kesinlik **0,85**, duyarlılık 0,36) | 0,55 |
| — GM ve Diğer hariç | 0,62 (kesinlik 0,85, duyarlılık 0,49) | |
| Ürünle ilgili | doğruluk %98 | |
| Puan–metin çelişkisi | doğruluk %98 (insanda yalnızca 1 pozitif — ölçülemeyecek kadar az) | |

Konu başına F1: Kalite ve Dayanıklılık **0,90** · Fiyat ve Performans 0,88 · Kargo 0,89 · Rahatlık 0,84 · **Beden ve Kalıp 0,82** · Satıcı 0,80 · Orijinallik 0,80 · Paketleme 0,50 · Tasarım 0,38 · Genel Memnuniyet 0,34.

## Hata analizi
- Kaçırılan 48 olumsuz etiketin **24'ü tanım farkı**: Genel Memnuniyet 17 (insan 61 yorumun 59'unda işaretledi; tanım "yalnızca özelliğe değinmeyen genel övgü/yergi") + Diğer 7.
- Kalanların çoğu **konu sınırı**: "kalıbı dar, ayağımı sıktı" → model tek konu (Beden ve Kalıp), insan Beden + Rahatlık + Tasarım (+ GM). Konu keşfi prompt'u "bir ifade iki konuya girmesin" diyor; **bu kural etiketleme sayfasında gösterilmemişti** (yöntem hatası, etiketleyicinin değil).
- Model "olumsuz" dediğinde %85 haklı; şikâyetçi yorumların %92'sini buluyor.

## Fırsat skoru için anlamı
- Sıralama güvenilir: iki büyük fırsat (Beden ve Kalıp, Kalite ve Dayanıklılık) en iyi ölçülen konular arasında.
- Mutlak skorlar muhtemelen düşük: model çok konulu şikâyeti tek konuya bağlıyor.

## Değişiklikler
- `degerlendirme.py`'ye yorum düzeyi **"Şikâyet var mı"** ölçütü eklendi.
- Etiketleme sayfasına **kurallar** kutusu eklendi (tek konu kuralı, Genel Memnuniyet tanımı, duygu = ifadenin duygusu). Termos bu kurallarla etiketlenecek → kural netliğinin etkisi görülebilecek.

İlgili: [[2026-11-24 Spor ayakkabı - uçtan uca hat]], [[Model seçimi bulguyu değiştirdi]]
