---
tags: [karar, veri, orneklem]
tarih: 2026-11-30
---
# Yorumlar en yeni sırayla, ürün başına 30

**Karar (kullanıcı, 2026-11-30):** Yorumlar her sitede **en yeni önce** çekilir. İncelenen ürün başına **30** yorum alınır (önceden 15; bkz. [[Test aşamasında 15 yorum sınırı]]).

**Neden:** Yorumlar sitenin varsayılan sırasıyla çekiliyordu. Canlı test (termos ürünleri, ilk 12 yorum):

| Site | Eski sıra | En yeni sıra |
|---|---|---|
| **Trendyol** | `orderBy=Score` → **12/12 yorum 5★** | `orderBy=CreatedDate` → 1★ ve 2★ yorumlar da geliyor |
| Hepsiburada | varsayılan: 2017–2026 karışık | `sortField=createdAt&sortDirection=DESC` |
| Amazon | varsayılan ("en faydalı") | `sortBy=recent` |
| n11 | zaten `sortOrder=RECENT` | — |
| AliExpress | `complex_default` | **Servis sort parametresini yok sayıyor** (latest, newest, time… hepsi aynı sırayı döndürdü). En fazla 200 yorum okunup tarihe göre sıralanıyor |

→ **Önceki analizler olumluya yanlıydı.** Özellikle Trendyol'da yalnızca en yüksek puanlı yorumlar alınıyordu: termosta rastgele 45 yorumun 42'si 5★ idi. Fırsatların sıralaması büyük ihtimalle doğru, ama olumsuzluk oranları düşük görünüyordu.

**Nasıl uygulandı:**
- **Pencere mantığı** (`scrapers/ortak.yorumlari_kaydet`): kaynak en yeni önce okunur. Zaten kayıtlı yorum pencereye sayılır ama yeniden eklenmez; en yeni 30 tamamlanınca durur. Böylece yeniden taramada eski, puana göre çekilmiş yorumlar en yenilerin yerini tutmaz.
- **Örneklem** (`musteri_sesi.orneklem`): ürün başına **tarihe göre en yeni** 30 yorum alınır (eskiden kayıt sırasıyla ilk 15).
- **Önbellek:** 30.11.2026'dan önce çekilmiş ürünler önbellekten kullanılmaz (`EN_YENI_SIRALAMA_BASLANGICI`).
- **F1 sabit kalır:** altın standart, etiketlendiği örneklemde ölçülmeye devam eder (`degerlendirme._altin_calismasi`; o zamanki ajan çalıştırması + ilk 15 kuralı). Termos 0,83 ve ayakkabı 0,63 değişmedi.

**Yapılacak:** Mevcut kategoriler sitedeki "Yeniden tara" düğmesiyle yeniden taranmalı. Ancak o zaman en yeni 30 yorumla analiz edilirler. Tahmini maliyet: kategori başına ~10–20 dk ve yaklaşık 25–30 Gemini isteği.

## Aynı gün: "rakip" ifadesi ve ana pazar hatası
- **İfade (kullanıcı geri bildirimi):** "9 rakip" sektördeki toplam rakip sayısı gibi okunuyordu. Sitede artık şöyle yazıyor: "**İncelenen ürün: 9** — taranan 131 ürün içinden seçildi". "Bu ürünler nasıl seçildi?" açıklaması eklendi. Taranan ürünler de sektörün tamamı değil, her sitede aramanın ilk 30 sonucu.
- **Ana pazar hatası (bisiklet):** "ana pazar = en çok ürünü olan para birimi" kuralı kullanılıyordu. Kapsam "vitessiz" olunca temizlik sonrası AliExpress'te 19, Türk sitelerinde 18 ürün kaldı. Ana pazar GBP oldu; ajan 4 AliExpress ürününü "ana pazar" saydı ve Türk sitelerinden yalnızca 1 ürün seçti. Düzeltme: TL ürün varsa ana pazar **her zaman TL** (`pazar_haritasi.ana_para_birimi`). Bisiklet yeniden taranmalı.
- **AliExpress sorgusu kapsamı dikkate alıyor:** "bisiklet" + "vitessiz" için "mountain bike" (vitesli) aranmıştı.
