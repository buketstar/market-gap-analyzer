---
tags: [test, web, uctan-uca]
tarih: 2026-11-25
kategori: kahve makinası
---
# 2026-11-25 — Siteden başlatılan ilk analiz: kahve makinası

**Ne yapıldı:** Kullanıcı şirket arayüzünde "kahve makinası" aradı. Kategori yeni olduğu için site analiz işini (#1) kuyruğa ekledi ve iş yürütücüyü başlattı. Kapsam alanı boş bırakıldı. → [[Web sitesi - iki kullanıcı, Python arka uç]]

## Akış (22:37–22:47, ~10 dk)
| Adım | Sonuç |
|---|---|
| 1. Tarama | 5 platformda 150 ürün. AliExpress sorgusu otomatik çevrildi: "coffee maker" |
| 2. Temizleme | 4 ürün kapsam dışı, 4 renk varyantı birleşti |
| 3. Ajan (#9) | 12 rakip, 180 yorum |
| 4. Müşteri sesi | Konu listesi #5 (k4), 180/180 yorum; 49 Genel Memnuniyet etiketi kodla atıldı |
| 5. Satıcı | 180/180 yorum |
| 6. Fırsat | En büyük fırsat: Malzeme Kalitesi ve Tasarım |

**Kaldığı yerden devam testi:**
- Kullanıcı site için geçici bir API anahtarı verdi (yalnızca ortam değişkeni, dosyaya yazılmadı).
- Ajan adımı bittikten sonra yürütücü durduruldu ve site anahtarla yeniden açıldı.
- Sunucu yarım kalan işi buldu ve **4. adımdan** sürdürdü. Tarama ve ajan tekrarlanmadı; konu listesi de korundu.

**Ekranda çıkan hata:** İlerleme sayfası "falsefalsefalse" yazdı. Sebebi: tarayıcının yerleşik `replaceChildren` fonksiyonu `koşul && öğe` kalıbından gelen false değerini metin olarak ekliyordu. Bütün sayfalarda `doldur()` yardımcısıyla düzeltildi.

## Sonuçlar
| Konu | Endeks | Olumsuz | Yaygınlık |
|---|---|---|---|
| **Malzeme Kalitesi ve Tasarım** | 100 | 33% | 7/12 |
| **Fincan Kapasitesi ve Ölçü** | 87 | 56% | 6/12 |
| Satıcı ve Hizmet Süreci | 24 | 35% | 4/12 |
| Teknik Performans ve Arıza | 24 | 24% | 4/12 |

Kanıt:
- "4 fincan kahve yapılabildiği yazıyor ama 3 fincanı bile taşırdı" (Philips)
- "cezveleri zamanla boyası aşındı" (Grundig)

**Satıcı analizi:**
- Düşük puanların **%75'inde** satıcı/gönderim payı var; ancak yalnızca 4 yorum ≤3★, yani örneklem küçük.
- Satıcı şikâyetinin %70'i 4–5★ yorumlarda.
- 3 açık puan yönlendirme var ("ÜSTTE GÖRÜNSÜN DİYE 5 YILDIZ").
- En büyük hizmet boşluğu: hasarlı veya kusurlu gönderim (5/12 ilan).

## Sınırlılık: kapsam karışıklığı
"kahve makinası" Türk platformlarında çoğunlukla **Türk kahvesi makinesi** getirdi; konular da bunu gösteriyor (köpük, fincan, cezve). AliExpress'teki "coffee maker" ise filtre ve espresso makineleri getirdi. Kapsam boş bırakılınca iki ürün türü aynı analize girdi. Kapsam alanının değeri burada görülüyor: "Yalnızca Türk kahvesi makineleri" yazılsaydı temizleme diğerlerini ayırırdı ([[Kategori kapsamı kullanıcı tanımıyla belirlenir]]).

## Düzeltme (2026-11-30): konu adı eşleştirme
Model konu adındaki bağlacı yine bozdu: "Köpük **dan** Lezzet" (1 etiket "Diğer"e düştü). Bu üçüncü kez:
- ayakkabı: "och", "und"
- robot süpürge: "dan", "和服务"

Bağlaç listesi her dili yakalayamıyor. Yeni `konu_eslestir()`:
1. Önce birebir anahtar aranır.
2. Bulunamazsa en yakın konu adı alınır (benzerlik ≥0,75).
3. Anahtarda yalnızca Latin harfleri tutulur (yapışık Çince karakterler atılır).

Test sonuçları:
- Mevcut 5 listenin hepsinde her konu yine kendisine eşleşiyor.
- Gerçek bozuk adlar doğru konuya gidiyor.
- "Kargo" gibi belirsiz kısa adlar tahmin edilmeden "Diğer"e düşüyor.
- Kısıt: model iki konuyu birleştirirse ("Haritalama/Navigasyon veya Kurulum") ilk konuya eşleşiyor, ikinci konu kayboluyor.
