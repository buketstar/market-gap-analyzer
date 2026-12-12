---
tags: [test, kapsam, temizleme, denetim]
tarih: 2026-11-30
kategori: bisiklet
---
# 2026-11-30 — Kapsam doğrulama ve denetim: bisiklet ("vitessiz")

**Tetikleyen:** Kullanıcı, kapsam "vitessiz" olduğu hâlde incelenen bir ürünün yorumunda "frenler kötü, **vitesler atlıyor**" (Aairsk) gördü ve sordu: kapsamın doğruluğunu nasıl kontrol edeceğiz?

## Sorun
- Temizleme yalnızca **ürün adına** bakıyordu. Adda vites bilgisi yoksa model ürünü "kapsamda" sayıyordu.
- Kapsamda tutulan 37 ürünün 19'u AliExpress'teki elektrikli dağ bisikletleriydi; çoğunda vites var ama başlıkta yazmıyor.
- Seçilen 5 ürünün 4'ünün yorumlarında vitesten ya da hızdan söz ediliyordu.

## Çözüm: üç katman (kullanıcı: "sen yap, denetimi de sen yap")
1. **Temizlemede "belirsiz":** karar artık uygun / belirsiz / dışında. Tanımdaki koşul adda açıkça yoksa model tahmin etmiyor, "belirsiz" diyor. Gerekçe her durumda kaydediliyor. Ajan önce uygunları seçiyor; belirsizi yalnızca yeterli uygun aday yoksa ve uyarıyla seçiyor.
2. **Yorumlarla kapsam doğrulama (yeni adım, `analiz/kapsam.py`):**
   - Seçilen her ürün adı ve en yeni 30 yorumuyla denetleniyor.
   - "Dışında" kararı **birebir alıntıyla** kanıtlanmak zorunda; kod alıntıyı ad ve yorumlarda arıyor, bulamazsa karar "belirsiz" oluyor.
   - Kapsam dışı ürün örneklemden çıkarılıyor; iş yürütücü ajanı yeniden çalıştırıp yerine yenisini seçtiriyor (en fazla 2 tur).
   - Site akışı 7 adım oldu.
3. **Denetim:** sitede "Kapsam kontrolü" sekmesi (temizleme kararları + yorum doğrulaması). Aşağıdaki denetimi Claude yaptı.

## Yorum doğrulaması — eski seçim (ajan #10, 5 ürün)
| Ürün | Karar | Kanıt |
|---|---|---|
| Aairsk GT300 | **dışında** | “Gears : only 7 so very undergeared” |
| Shengmilo S600 pro | **dışında** | “en 5e vitesse” (Fr.) |
| Serraro N203, Shengmilo S900, Urlife T16 | belirsiz | ne adda ne yorumlarda vites bilgisi var |

## Temizleme denetimi (150 ürün, yeni prompt)
**Denetçi: Claude.** Bağımsız bir insan denetimi değildir; aynı ürün adlarını okudu, ayrıca kendi ürün bilgisini kullandı.

| Model kararı | Sayı | Denetim |
|---|---|---|
| dışında | 101 | **101/101 doğru**: adında vites yazanlar, aksesuarlar (lamba, pompa, sele, kilit, çanta), kondisyon/eliptik bisikletler, oyuncak/süs; 2'si yorum kanıtıyla |
| uygun | 0 | — |
| belirsiz | 49 | Kurala göre doğru (adda vites bilgisi yok). Ürün bilgisiyle: ~4 büyük ihtimalle vitessiz (BMX, Barbie, 3–6 yaş, hareket bisikleti), ~10 büyük ihtimalle vitesli (SCOTT Gambler, çift amortisörlü dağ bisikletleri; "Ümit 2408 Safıro" aynı listede "21 VİTES" olarak da geçiyor), ~35 bilinemez |

**Eski prompt ile karşılaştırma:** eskiden bu 49 ürünün tamamı ve 2 yorum-kanıtlı ürün "kapsamda" sayılıyordu → kapsama alınan 37 üründen en az 12'si yanlıştı (adında vites yazan elenmişti, ama vitesli olduğu bilinen 2 ürün ve ~10 olası vitesli ürün içerideydi). Yeni prompt hiçbir ürünü yanlışlıkla "uygun" demiyor.

## Sınırlılık ve öneri
- Adda nadiren yazan özelliklerde ("vitessiz", "kablosuz", "BPA'sız"…) ürünlerin çoğu "belirsiz" kalıyor. Yorum doğrulaması bir kısmını ayıklıyor. Kesin çözüm, platformların ürün özellik tablolarını ("Vites sayısı") kazımak; her platform için ayrı iş.
- **Basit öneri:** kapsamı aramaya taşımak. "bisiklet" yerine **"vitessiz bisiklet"** aranırsa platformların kendi arama motorları vitessizleri öne getirir.

## Bisiklet yeniden tarama (iş #3, yeni akış, 12:38–13:15)
- **Tarama:** AliExpress sorgusu kapsama göre çevrildi: "single speed bike" (önceden "mountain bike").
- **Temizleme:** 150 üründen 99'u kapsam dışı.
- **Kapsam doğrulama, 2 tur:** ajan #11'in 6 ürününün 4'ü, #12'nin ürünlerinden 3'ü yorum kanıtıyla vitesli çıktı ("vites aktarımı bozuldu", "vites kolu kırık geldi", "vites atırıcı kırık geldi", "vites geçişleri sorunlu"…). Son seçim (#13): 8 ürün, **7'si belirsiz, 0 uygun**.
- **Denetimde bulunan hata:** 8 eleme kararının 1'i yanlıştı. "Ümit Accrue 2d - 26 Jant 18'' (L) Kadro" ürününde model 18" kadro ölçüsünü "18 vites" sandı ve kanıt olarak ürün adını alıntıladı. Alıntı gerçek olduğu için doğrulamadan geçti, ama iddiayı desteklemiyordu. **Kural:** bu adımda eleme için kanıt artık **yorumdan** gelmeli; ad zaten temizlemede değerlendirildi. Kayıt düzeltildi (ürünün yorumu yokmuş, sonuç değişmedi).
- **Sonuç:** 8 ürün, 71 yorum. Fırsatlar: Parça Kalitesi 100 (bahsedenlerin %81'i olumsuz: "jantlar eğri", "kaynak yok"), Montaj ve Kurulum 53 ("şanzıman ayarları yapılmadan yollanmış"), Satıcı İletişimi 47. Düşük puanlarda satıcı payı %57.
- **Sınırlılık:** İncelenen 8 ürünün hiçbiri kesin vitessiz değil (7'si belirsiz). Bu sonuç "vitessiz bisiklet" pazarını değil, "vites bilgisi verilmeyen bisikletleri" anlatıyor. Daha doğru sonuç için arama "vitessiz bisiklet" ile yapılmalı.
- **Denetim sayımı (Claude):** temizleme 101/101 eleme doğru; yorum doğrulaması 7/8 eleme doğru, 1 yanlış (düzeltildi ve kuralla önlendi).

İlgili: [[Kategori kapsamı kullanıcı tanımıyla belirlenir]], [[Yorumlar en yeni sırayla, ürün başına 30]], [[Web sitesi - iki kullanıcı, Python arka uç]]
