---
tags: [ana-sayfa]
---
# Market Gap Analyzer

> Müşteri yorumlarından pazar boşluğu keşfeden, sektörden bağımsız yapay zekâ ajanı.
> MIS443 Applied AI in Business — İzmir Bakırçay Üniversitesi

## Proje
- [[Kapsam ve Sunum Formu]] — hocaya giden form ve taahhütler
- [[Yol Haritası]] — fazlar ve durum
- [[Mimari]] — sistemin parçaları
- [[Açık Sorunlar]] — çözülmesi gerekenler

## Platformlar
[[Trendyol]] · [[Hepsiburada]] · [[Amazon]] · [[n11]] · [[AliExpress]]

## Yapay zekâ
- [[Yapay Zeka Teknikleri]]
- [[Prompt Günlüğü]]

## Kararlar
- **[[Market gap analyzer akışı - 7 adım]]** — sistemin ana tasarımı
- [[Ajan araştırmayı yönetir, analiz sabit hattır]]
- [[Ortak scraper arayüzü]]
- [[Platform listesi - Sahibinden çıkarıldı]]
- [[AliExpress teslimat ülkesi İngiltere]]
- [[Amazon kalıcı tarayıcı profili]]
- [[Test aşamasında 15 yorum sınırı]]
- [[Önbellek - arama 1 gün, yorum 7 gün]]
- [[Kategori kapsamı kullanıcı tanımıyla belirlenir]]
- [[Segmentler ortak TL ölçeğinde, AliExpress ayrı]]
- [[Gemini kota planı]]
- [[F1 ölçüm yöntemi]]
- **[[Araştırma ajanı - Adım 4]]** — ajanın araçları ve sınırları
- **[[PostgreSQL şeması]]** — normalize şema, 16 tablo + 3 görünüm
- **[[Satıcı analizi ayrı ve sabit sınıflı]]** — satıcı/gönderim için ayrı tarama, her kategoride aynı sınıflar
- **[[Web sitesi - iki kullanıcı, Python arka uç]]** — tüketici + şirket arayüzü, arama ile analiz başlatma; Flask + HTML/CSS/JS
- **[[Yorumlar en yeni sırayla, ürün başına 30]]** — Trendyol puana göre sıralıydı (12/12 yorum 5★); artık en yeni 30 yorum. Ana pazar her zaman TL
- **[[2026-11-30 Kapsam doğrulama ve denetim - bisiklet]]** — temizlemede "belirsiz", yorum kanıtıyla kapsam doğrulama (7. adım), Claude denetimi: 101/101 eleme doğru

## Testler
- [[Veri doğrulama yöntemi]] — verinin doğruluğunu elle kontrol etme
- [[2026-10-09 İlk scraper düzeltmeleri]]
- [[2026-10-19 Beş platform uçtan uca testi]]
- [[2026-10-19 Maskara - ikinci sektör testi]]
- [[2026-10-19 Kablosuz kulaklık - üçüncü sektör testi]]
- [[2026-10-20 Spor ayakkabı - dördüncü sektör testi]] · [[Yorum kontrolü - spor ayakkabı]]
- [[2026-10-20 Pazar taraması - termos bardak]] — Adım 1, ilk pazar haritası
- [[2026-11-23 Platform kodu kontrolü]] — n11 puan hatası, yorum hedefi, AliExpress istek hızı, marka kaydı düzeltildi
- [[2026-11-23 Temizleme - termos bardak]] — Adım 2 tamam, temizlenmiş pazar haritası
- [[2026-11-23 Araştırma ajanı - termos bardak]] — Adım 3–4 tamam, ajan 8 rakip + 120 yorum
- [[2026-11-23 Müşteri sesi - termos bardak]] — Adım 5 ilk sürüm, 135 yorum, konu × duygu
- [[2026-11-23 PostgreSQL taşıması]] — SQLite → PostgreSQL, çıktılar aynı
- [[2026-11-23 Boşluk analizi - termos bardak]] — Adım 6 ilk sürüm: fırsat skoru + segment matrisi
- **[[2026-11-24 Spor ayakkabı - uçtan uca hat]]** — ikinci kategori, tüm hat kod değişmeden
- [[2026-11-25 F1 - spor ayakkabı]] — kör etiketle ilk ölçüm: şikâyet F1 0,94, konu F1 0,76 (GM hariç)
- [[2026-11-25 F1 - termos bardak]] — kurallarla etiketlendi: konu F1 0,78, şikâyet F1 0,95, olumsuz F1 0,69
- [[Etiketleme kuralı netliği F1'i değiştirdi]] — kural gösterilince duyarlılık 0,53 → 0,82
- **[[2026-11-25 Hata düzeltmeleri ve satıcı analizi]]** — e2 + kullanıcı kontrolü: termos konu F1 0,78 → 0,83, olumsuz F1 0,69 → 0,83; ayakkabı satıcı F1 0,33 → 0,75
- **[[2026-11-25 Robot süpürge - görülmemiş kategori testi]]** — kod dondurularak 3. kategori: boşluk haritalama + teknik servis; düşük puanların %55inde satıcı payı
- **[[2026-11-25 Siteden ilk analiz - kahve makinası]]** — siteden uçtan uca ilk analiz (~10 dk), kaldığı yerden devam testi; konu eşleştirme düzeltildi

## Bulgular (sunuma girecekler)
- [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]
- **[[Satıcı şikâyetleri yıldıza yansımıyor]]** — satıcı şikâyetlerinin %86 / %58i 4–5★ yorumlarda
- [[AliExpress sonuçları teslimat ülkesine bağlı]]
- [[AliExpress yorumları çok dilli]]
- [[Stanley termos - şikâyet temaları]]
- [[Renk varyantları talebi 2,4 kat şişiriyor]]
- [[Premiumda sorun ürün değil güven]] — ön bulgu
- **[[Aynı kod iki pazarda farklı boşluk buldu]]** — genellenebilirlik kanıtı
- **[[Model seçimi bulguyu değiştirdi]]** — flash-lite vs 3.5-flash konu listesi

## Sunum
- [[Sunum Taslağı]]
- [[Olası Sorular]]

---
Şablonlar: `99 Şablonlar` klasöründe ([[Test Şablonu]], [[Karar Şablonu]], [[Bulgu Şablonu]]).
