---
tags: [karar, degerlendirme, faz-5]
tarih: 2026-11-24
durum: kabul (araç hazır, etiketleme kullanıcıda)
---
# F1 ölçüm yöntemi

**Karar:** Modelin Adım 5 etiketleri, kullanıcının **kör** etiketlediği bir örneklemle (altın standart) karşılaştırılır. Model ya da Claude altın standart üretmez — aksi hâlde model kendini notlandırır.

## Örneklem (111 yorum, sabit tohum 42)
| Kategori | Rastgele katman | + düşük puan katmanı | Toplam | Konu listesi |
|---|---|---|---|---|
| termos bardak | 45 (ürün başına 5) | +5 (tüm ≤3★) | 50 | #3 (3.5-flash) |
| spor ayakkabı | 50 (ürün başına 5) | +11 | 61 | #2 (3.5-flash) |
- Rastgele katman pazarı temsil eder ama çoğu 5★ (termosta 45'in 42'si) → olumsuz konular az ölçülürdü.
- Düşük puan katmanı **yıldıza göre** seçilir, modelin çıktısına göre değil → ölçüm modele yanlı olmaz.
- Rapor iki sonucu ayrı verir: tüm örneklem ve yalnızca rastgele katman.

## Araçlar
- `streamlit run dashboard\etiketleme.py` — yorum + 11 konu × (—/olumlu/olumsuz/nötr) + ürünle ilgili + puan çelişkisi + şikâyet kaynağı. Modelin konu/duygu etiketleri **gösterilmez**; yabancı dil için makine çevirisi kapalı bir kutuda. Yalnızca localhost. Her kayıt anında veritabanına (`elle_etiketler`, `elle_konular`); yarıda bırakılabilir.
- `python analiz\degerlendirme.py` — ölçüm.

## Ölçütler ("Diğer" hariç, yorum düzeyinde)
1. **Konu tespiti** (çok etiketli): konu başına kesinlik/duyarlılık/F1, mikro ve makro F1
2. **Konu + duygu (ABSA)**: (konu, duygu) çiftleri mikro F1
3. **Duygu doğruluğu** (iki tarafın da işaretlediği konularda) ve **olumsuz konu F1** — fırsat skorunun girdisi olduğu için en önemlisi
4. **Ürünle ilgili**, **puan–metin çelişkisi**: doğruluk + pozitif sınıf F1

Doğrulama: model etiketleri sahte altın standart olarak yazılınca F1 = 1,00; tek duygu bozulunca yalnızca ABSA/duygu düşüyor (test geri alındı).

## Sınırlar
- Tek etiketleyici (etiketleyiciler arası uyum ölçülmüyor). İsteğe bağlı: ikinci kişi 20–30 yorumu etiketlerse Cohen's κ.
- Sonuç bu konu listelerine göredir; liste değişirse yeniden etiketleme gerekir.

İlgili: [[Model seçimi bulguyu değiştirdi]], [[Ajan araştırmayı yönetir, analiz sabit hattır]], [[Kapsam ve Sunum Formu]]
