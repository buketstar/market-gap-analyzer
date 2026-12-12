---
tags: [test, uctan-uca, genelleme, f1]
tarih: 2026-11-25
kategori: robot süpürge
---
# 2026-11-25 — Robot süpürge: görülmemiş kategori testi

**Soru (kullanıcı):** Sistem termos ve ayakkabıyı ezberledi mi? Daha önce hiç görmediği bir üründe nasıl çalışır?

**Yöntem: kod dondurma.** Robot süpürge verisi görülmeden önce:
1. Prompt'lardaki termosa ve ayakkabıya özgü örnekler genel örneklerle değiştirildi:
   - temizleme: "bebek alıştırma bardağı, termos kapağı" → "yedek parça, kılıf, bakım malzemesi…"
   - konu keşfi **k4**: "koku, beden uyumu" → "ölçü/boyut uyumu, belirli bir parçanın sık bozulması"
   - etiketleme **e3**: "keşke kapağı sızdırmasa, pipeti olsaydı" → "keşke daha uzun dayansaydı, şu özelliği de olsaydı"
2. **Bu noktadan sonra kod değiştirilmedi.** Robot süpürgede çıkan hatalar düzeltilmeden raporlanır; aksi hâlde ölçüm yine "sınav sorusunu görüp çalışmak" olur ([[2026-11-25 Hata düzeltmeleri ve satıcı analizi]]).
3. Kategoriye özgü girdiler yalnızca kullanıcıdan geliyor:
   - **Kapsam tanımı:** "yalnızca robot süpürgeler, aksesuarlar hariç"
   - **AliExpress sorgusu:** "robot vacuum cleaner"
4. Kullanıcı yaklaşık 50 yorumu kör etiketler → hiç görülmemiş veride F1.

**Önceden beklenen zorluklar (veri görülmeden yazıldı):**
- Arama sonuçlarında aksesuarlar (yedek fırça, filtre, paspas bezi) ve dikey süpürgeler çıkacak → temizleme sınanacak.
- Satış sonrası teknik servis şikâyetleri: satıcı sınıflarında "iade, değişim, garanti" var ama ayrı bir "servis" sınıfı yok.
- Geniş fiyat aralığı; uzun ve teknik yorumlar.

## Sonuçlar (kod değişmeden)
**Adım 1 — Tarama:** 5 × 30 ürün, sorunsuz. Pazara Roborock hâkim (Trendyol talebinin büyük kısmı). Fiyat 4.279–76.499 TL; AliExpress'te 3–283 GBP.

**Adım 2 — Temizleme:** 0 ürün elendi. Doğru sonuç: aramada aksesuar çıkmamış. Şüpheli adlar elle kontrol edildi: 3–10 GBP'lik "USB mini sweeping robot"lar gerçekten (ucuz) robot süpürge; Amazon'daki "Aksesuar Paketi" de aksesuarlı bir robot. Beklenen aksesuar sorunu ortaya çıkmadı.

**Adım 4 — Ajan (#8):** 29 adım, 102 sn, 10 rakip, 150 yorum.
- Platformlar: Trendyol, Hepsiburada, Amazon ve AliExpress (n11 seçilmedi).
- Markalar: Roborock, Xiaomi, Dreame, MOVA ve AliExpress'ten ABIR. Her segmentten 3 ürün.

**Adım 5 — Konu keşfi (k4, gemini-3.6-flash), liste #4:** Çekim Gücü ve Süpürme · Silme ve Mop Performansı · Haritalama ve Navigasyon · Mobil Uygulama ve Yazılım · Şarj ve Batarya · Ses Seviyesi · Kurulum ve Kullanım · **Teknik Servis ve Garanti** · Kargo ve Teslimat · Paketleme ve Aksesuar · Fiyat Performans · Genel Memnuniyet (kodla eklendi).
- **Ezber yok:** termostan ya da ayakkabıdan hiçbir konu taşınmadı; liste tamamen robot süpürgeye özgü.
- Önceden beklediğim "servis sınıfı eksik" sorunu konu tarafında oluşmadı: model servisi kendiliğinden ayrı bir konu yaptı.

**Adım 5 — Etiketleme (e3):** ilk paket 3.6-flash ile (flash-lite 503), kalan 4 paket flash-lite ile yapıldı.
- 9 Genel Memnuniyet etiketini kod sildi.
- **3 etiket "Diğer"e düştü,** çünkü model konu adını bozdu: "Mobil Uygulama和服务" (Çince bağlaç), "Paketleme dan Aksesuar" (Endonezce "dan"), "Haritalama/Navigasyon veya Kurulum" (iki konuyu birleştirmiş). Bu, ayakkabıdaki "och/und" hatasının yeni dillerdeki hâli. Kod dondurulduğu için **düzeltilmedi**; ileride bağlaç listesi yerine ad benzerliği kullanılabilir.

**Adım 6 — Fırsat skoru:**
| Konu | Endeks | Sıklık | Olumsuz | Yaygınlık | Güven |
|---|---|---|---|---|---|
| **Haritalama ve Navigasyon** | 100 | 24% | 36% | 5/10 | yüksek |
| **Teknik Servis ve Garanti** | 44 | 9% | **54%** | 4/10 | yüksek |
| Çekim Gücü ve Süpürme | 19 | 41% | 7% | 3/10 | orta |

Kanıt:
- "kendi etrafında dönüyor" (Dreame orta), "istasyonunu bulamama sorunu" (Xiaomi orta)
- "bu 3. cihaz, üçünde de aynı problem" (Dreame premium), "satış sonrası servis o kadar iyi değil" (MOVA premium)

**Segmentler:**
- Talebin %60'ı ekonomik segmentte; Roborock her segmentte lider (%55–68).
- Olumsuz bahis oranı fiyatla birlikte artıyor: ekonomik %10, orta %16, premium %20. Pahalı modelde beklenti daha yüksek.

**Satıcı analizi (s3):**
- Satıcı/gönderimden söz eden yorum %43; en büyük hizmet boşluğu **iade, değişim ve garanti sorunu** (4/10 ilan).
- Hepsiburada %24, Trendyol %0.
- **Düşük puanların %55'inde satıcı payı var.** Üç kategorinin en yükseği (termos %33, ayakkabı %28). Pahalı ve teknik üründe satış sonrası süreç puanı en çok burada belirliyor.
- Satıcı şikâyetinin %65'i 4–5★ yorumlarda.
- Açık puan yönlendirme: 1 yorum, doğru ("6 ayı serviste geçti… yorumum görünsün diye 5 Yıldız verdim").

**Kör etiketleme örneklemi:** 56 yorum (40 tanesi 5★, 11 tanesi ≤3★), konu listesi #4. Kullanıcı etiketleyecek → F1 hiç görülmemiş veride ölçülecek.

## Termos ve ayakkabıyla karşılaştırma
| | Termos | Ayakkabı | Robot süpürge |
|---|---|---|---|
| En büyük ürün boşluğu | Malzeme ve üretim kalitesi | Beden ve kalıp | **Haritalama ve navigasyon** |
| İkinci | Paketleme | Kalite ve dayanıklılık | **Teknik servis ve garanti** |
| Düşük puanlarda satıcı payı | %33 | %28 | **%55** |
| En büyük hizmet boşluğu | sahte ürün, paketleme | özensiz paketleme | **iade, garanti** |

Aynı kod, üç pazarda üç farklı sonuç verdi ([[Aynı kod iki pazarda farklı boşluk buldu]]).

**Kota:** 3.5-flash anahtar #1'in günlük kotası konu keşfinde doldu. İş, kullanıcının verdiği geçici anahtarla (yalnızca ortam değişkeni, dosyaya yazılmadı) tamamlandı.
