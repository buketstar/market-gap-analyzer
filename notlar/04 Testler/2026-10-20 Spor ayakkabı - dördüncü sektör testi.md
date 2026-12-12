---
tags: [test]
tarih: 2026-10-20
kategori: spor ayakkabı
yorum-hedefi: 15
---
# 2026-10-20 — Spor ayakkabı: dördüncü sektör testi (moda)

**Komut:** `python testler\platform_testi.py "spor ayakkabı" 15 Trendyol Hepsiburada Amazon n11 AliExpress="sneakers"`
**Kontrol:** `python testler\kontrol.py "spor ayakkabı" 15` — elle kontrol kullanıcıda ([[Veri doğrulama yöntemi]]).

## Sonuç — 5/5 platform
| Platform | Kaydedilen | Süre | Seçilen ürün | Puan dağılımı |
|---|---|---|---|---|
| Trendyol | 15 | 2 sn | galya shoes Erkek-Kadın Beyaz Spor Ayakkabı (1.837) | 14×5★, 1×4★ |
| Hepsiburada | 15 | 3 sn | U.S. Polo Assn. Kares 2fx (991) | 12×5★, 3×4★ |
| Amazon | 15 | 29 sn | adidas Terrex Eastrail 3 (456) | 12×5★, 2×4★, 1×3★ |
| n11 | 15 | 8 sn | adidas Samba OG (207) | 10×5★, 2×4★, 1×3★, 1×2★, 1×1★ |
| AliExpress | 15 | 7 sn | Carbon Board Running Shoes (125) — GB konumu | 15×5★ |

Otomatik kontroller temiz (tek uyarı: Hepsiburada "sneaker" ≠ "spor ayakkabı" → yanlış alarm).

## Bulunan ve düzeltilen
1. **Amazon arama başlığı yalnızca marka** — moda kartlarında iki `h2` var (marka + ürün adı); kod ilkini alıyordu ("adidas"). Artık ikisi birleştiriliyor: "adidas DURAMO RC2 W Ayakkabı…". Termosta (tek `h2`) da doğrulandı.
2. **Amazon sponsorlu kartlar** — bazı reklam kartlarında `AdHolder` sınıfı yok, yalnızca "Sponsorlu" etiketi var. İki kontrol eklendi (`.puis-sponsored-label-text`, "Sponsorlu" ile başlayan başlık).

## Gözlemler
- **Arama sonuçlarında alakasız ürünler:** Hepsiburada'nın ilk sonucu **çorap**, n11'de **sırt çantası** ve **Galatasaray forması**. Bu sefer değerlendirme sayısına göre seçim doğru ürünü buldu, ama ajan için ürün adı–kategori kontrolü şart → [[Açık Sorunlar]].
- **Kategoriye özgü konu kendiliğinden ortaya çıkıyor:** yorumların büyük kısmı **kalıp/beden** hakkında ("bir numara büyük alın", "kalıbı dar", "arkadan vuruyor"). Termosta sıcak tutma, maskarada topaklanma, kulaklıkta ses/mikrofon öne çıkmıştı. Konu listesini koda yazmamanın gerekçesi bu → [[Kapsam ve Sunum Formu]].
- **Yanlış ürün gönderimi (Hepsiburada):** "kares 2fx diye aldım ama satıcı kares 4pr göndermiş" (5★).
- **Filtre:** n11'de "tşkrler", "tşkler", "Güzel", "Gozel", "Çok memnun kaldım" elendi (doğru). "Gayet iyi hızlı teslimat" geçti (sınırda: "gayet iyi" bir görüş).

## Sonradan
- Amazon arama düzeltmesinden sonra testi tekrar çalıştırınca Amazon'da en çok değerlendirmeli ürün değişti → ikinci Amazon ürünü eklendi: **adidas Eclyptix 2000** (15 yorum). Kategori: 6 ürün, 90 yorum.
- AliExpress arama sonuçları iki çalıştırma arasında değişti (ikincisinde "Fujin Hidden Heel Shoes" geldi); seçilen ürün aynı kaldı.
- Önbellek bu kategoride test edildi → [[Önbellek - arama 1 gün, yorum 7 gün]].
- Tüm yorumlar kontrol için dışa aktarıldı → [[Yorum kontrolü - spor ayakkabı]] ve `testler\ciktilar\spor ayakkabı.csv`.

## Elle kontrol sonucu
*(kullanıcı dolduracak)*
- [ ] Trendyol
- [ ] Hepsiburada
- [ ] Amazon
- [ ] n11
- [ ] AliExpress
