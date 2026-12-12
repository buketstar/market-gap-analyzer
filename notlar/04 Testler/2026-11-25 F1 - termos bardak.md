---
tags: [test, f1, faz-5]
tarih: 2026-11-25
kategori: termos bardak
---
# 2026-11-25 — F1: termos bardak (50 yorum, kullanıcının kör etiketleri, kurallar kutusuyla)

**Komut:** `python analiz\degerlendirme.py` · Konu listesi #3 (gemini-3.5-flash). Yöntem: [[F1 ölçüm yöntemi]]. Ayakkabıdan farkı: etiketleme sayfasında artık **kurallar kutusu** vardı (tek konu kuralı, Genel Memnuniyet tanımı, duygu = ifadenin duygusu).

## Sonuç
| Ölçüt | Tüm örneklem (50) | Rastgele katman (45) |
|---|---|---|
| **Şikâyet var mı** (yorum düzeyi) | **F1 0,95** (kesinlik 1,00, duyarlılık 0,90; 10 şikâyetçi yorum) | |
| Konu tespiti mikro F1 | **0,78** (kesinlik 0,74, duyarlılık 0,82) · makro 0,80 | 0,78 |
| Konu + duygu (ABSA) mikro F1 | 0,76 | 0,77 |
| Duygu doğruluğu (ortak konularda) | **%97** (76 konu) | |
| Olumsuz konu F1 | **0,69** (kesinlik 0,82, duyarlılık 0,60) | 0,75 |
| Ürünle ilgili | doğruluk %96 | |
| Puan–metin çelişkisi | doğruluk %98 (insanda 2 pozitif, ikisini de buldu; 1 yanlış alarm) | |

Konu başına F1: Sızdırmazlık **1,00** · Sıcak/Soğuk Tutma **0,96** · Fiyat 0,89 · Orijinallik 0,89 · Tasarım 0,79 · **Malzeme ve Üretim Kalitesi 0,78** · Paketleme 0,76 · Kargo 0,74 · Genel Memnuniyet 0,53 · Satıcı 0,46.

## Ayakkabıyla karşılaştırma
| | Ayakkabı (kurallar yok) | Termos (kurallarla) |
|---|---|---|
| Konu mikro F1 | 0,66 | **0,78** |
| Konu duyarlılığı | 0,53 | **0,82** |
| Olumsuz konu F1 | 0,51 | **0,69** |
| Şikâyet var mı F1 | 0,94 | 0,95 |
| İnsanın GM işaretlediği yorum | 59/61 | 14/50 |

Duyarlılık 0,53'ten 0,82'ye çıktı. Bu, ayakkabıdaki düşük duyarlılığın büyük ölçüde etiketleme tanımı farkından geldiği yorumunu destekliyor → [[Etiketleme kuralı netliği F1'i değiştirdi]]. **Sınırlılık:** kategori de değişti, yani bu kontrollü bir deney değil. Kesin kanıt için ayakkabının kurallarla yeniden etiketlenmesi gerekir.

## Hata analizi (konu kümesi farklı olan 30 yorum)
1. **Model kendi GM kuralını çiğniyor (7 yorum):** özelliğe değinen yorumlara da "Genel Memnuniyet" ekliyor (ör. "sızdırmıyor… tavsiye ederim"). Tersine, insanın GM dediği kısa övgüleri ("Çok güzel duruyo", "Stanley kalitesi") Tasarım veya Kalite'ye bağlıyor. → GM'nin F1'i 0,53.
2. **Kargo ↔ Paketleme sınırı (5 yorum):** "kargo sağlam geldi, kat kat paketlenmişti" → model *Paketleme*, insan *Kargo*. **Düzeltme (aynı gün):** Paketleme açıklaması "hasarsız ulaşması için paketleme özeni"ni kapsıyor, yani tanıma göre model haklı. Sorun konu keşfinde değil, iki tarafın tanımı farklı okumasında → [[2026-11-25 Hata düzeltmeleri ve satıcı analizi]].
3. **Satıcı (F1 0,46):** iki ciddi kaçırma var. 698 ve 689 numaralı yorumlar "üstte görünsün diye 5 yıldız verdim" diyerek satıcıdan şikâyet ediyor; model ürün şikâyetini buldu ama satıcı konusunu atladı. Ayrıca "satıcıya teşekkürler" ifadesi tutarsız işaretlenmiş.
4. **Gerçek model hataları (az):**
   - 697: "orijinal ürünün kendi kutusu yok, paket yırtık" yorumunda model Orijinallik'e *olumlu* dedi; yanlış.
   - 770: sızıntı şikâyetini ek olarak Sıcak/Soğuk Tutma'ya da bağladı.

## Fırsat skoru için anlamı
- Termosun en büyük fırsatı **Malzeme ve Üretim Kalitesi** (F1 0,78). Sonraki iki fırsat **Paketleme** (0,76) ve **Sızdırmazlık** (1,00). Üçü de makul ya da çok iyi ölçülüyor, dolayısıyla sıralama güvenilir.
- Paketleme skoru, Kargo ile sınır karışıklığı nedeniyle biraz şişmiş olabilir.
- Şikâyet tespiti iki kategoride de F1 ≈ 0,95 ve **kesinliği 0,96–1,00**: sistemin "burada şikâyet var" dediği yerler neredeyse hep doğru.

## Olası iyileştirmeler (yapılmadı)
- Konu keşfi prompt'una "konu tanımları örtüşmesin; kargo sırasındaki paketleme hangisine girer, açıkça yaz" kuralı eklemek.
- Etiketleme prompt'unda GM kuralını örnekle vurgulamak.
- Ayakkabıyı kurallarla yeniden etiketleyip kontrollü karşılaştırma yapmak.

İlgili: [[2026-11-25 F1 - spor ayakkabı]], [[2026-11-23 Boşluk analizi - termos bardak]], [[Model seçimi bulguyu değiştirdi]]
