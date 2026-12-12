---
tags: [karar, adim-3]
tarih: 2026-11-23
durum: kabul
---
# Segmentler ortak TL ölçeğinde, AliExpress ayrı

**Karar:** Fiyat segmentleri (ekonomik / orta / premium = fiyatın alt / orta / üst üçte biri) **aynı para birimindeki platformlarda ortak ölçekle** hesaplanır. TL platformları (Trendyol, Hepsiburada, Amazon, n11) birlikte "ana pazar"; AliExpress (GBP) kendi ölçeğinde "uluslararası pazar". Kural para birimine dayandığı için kategoriden bağımsız. (Kullanıcı kararı.)

**Neden:** Önceden her platform kendi içinde üçe bölünüyordu. Hepsiburada'nın ilk 30 sonucu neredeyse hep Stanley olduğundan **1.100 TL'lik Stanley orada "ekonomik"** çıkıyordu; Trendyol'da ekonomik 304–479 TL idi. Girişimci için segment, platformdan bağımsız olarak "bu fiyatta kimlerle yarışırım?" demek.

**Termos bardak (ortak TL, 102 ürün):**
| Segment | Fiyat | Kimler |
|---|---|---|
| ekonomik | ≤ 710 TL | yerli/markasız (Vera Hediye, Karaca, Dynamic, Any Morning…); çoğu Trendyol + Amazon |
| orta | 710–1.300 TL | Stanley 21, Contigo, Korkmaz, Karaca |
| premium | > 1.300 TL | Stanley 30 / 34, Zojirushi |

Platform içi bölmeye göre 102 ürünün **42'sinin segmenti değişti**.

**Alternatifler ve neden seçilmedi:**
- *AliExpress'i kurla TL'ye çevirip katmak* — fiyatlar İngiltere teslimatı içindir (GBP, gümrük yok); Türk alıcının ödediği fiyat değil, yanıltır.
- *Platform içi bırakmak* — yukarıdaki Stanley sorunu; platformlar arası kıyas yapılamaz.

**Etkisi:** `analiz/pazar_haritasi.py` → `segmentle()`; ajan "ana" ve "uluslararasi" pazarı ayrı görüyor (bkz. [[Araştırma ajanı - Adım 4]]).

İlgili: [[Market gap analyzer akışı - 7 adım]], [[2026-11-23 Temizleme - termos bardak]]
