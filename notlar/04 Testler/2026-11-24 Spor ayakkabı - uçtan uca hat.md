---
tags: [test, uctan-uca, adim-1, adim-2, adim-4, adim-5, adim-6]
tarih: 2026-11-24
kategori: spor ayakkabı
---
# 2026-11-24 — Spor ayakkabı: tüm hat, kod değişmeden

**Amaç:** "Sektörden bağımsız, kod değişmeden" iddiasını ikinci kategoride tüm hatla sınamak (termos bardaktan sonra). Kategoriye özgü tek girdi: kullanıcının kategori tanımı ve AliExpress sorgusu.

## Komutlar
```
python analiz\pazar_haritasi.py "spor ayakkabı" --tara AliExpress="sneakers"
python analiz\temizleme.py "spor ayakkabı" --yenile --tanim "…"
python ai_agent\arastirma_ajani.py "spor ayakkabı"
python analiz\musteri_sesi.py "spor ayakkabı"
python analiz\firsat.py "spor ayakkabı"
```

## Adım 1 — Tarama
5 × 30 ürün, sorunsuz. TL segment sınırları ≤ 802 / 2.099 (temizlik öncesi).

## Adım 2 — Temizleme
- **Tanımsız** (genel ihtiyaç ilkesi): 6 elendi — 5 aksesuar doğru (boya 2.137 değ., temizleme köpüğü, bağcık, çorap, çanta) + bir trekking ayakkabısı; ama benzer HOBIBEAR yürüyüş ve adidas TERREX bırakıldı → **tutarsız**.
- **Tanımla** (kullanıcı: tüm sneaker'lar + outdoor; bot, klasik, terlik, krampon, aksesuar hariç): **5 elendi, hepsi aksesuar** — tutarlı. 4 varyant grubu.
- Ders termosla aynı: sınır kararı kullanıcının ([[Kategori kapsamı kullanıcı tanımıyla belirlenir]]).

## Adım 4 — Ajan (#7)
31 adım, 102 sn, **10 rakip, 4 ana platform + AliExpress, 150 yorum** (ürün başına 15). Ekonomik: DARK SEER, U.S. Polo, Ghattix · Orta: Tonny Black, adidas Duramo, adidas Run 70s · Premium: adidas Handball Spezial, ASICS Patriot 14, adidas Samba OG · Uluslararası: AliExpress koşu ayakkabısı.

## Adım 5 — Müşteri sesi
- **Konu keşfi gemini-3.5-flash ile** (model sürümü gemini-3.6-flash), liste #2: Beden ve Kalıp Uyumu, Rahatlık ve Konfor, Kalite ve Dayanıklılık, Fiyat ve Performans, **Orijinallik** (ayrı konu ✓), Tasarım ve Görünüm, Kargo ve Teslimat, Paketleme ve Ambalaj, Satıcı ve Hizmet, Genel Memnuniyet.
- Etiketleme flash-lite (5 istek). Diller: tr 121, **pt 15**, en 6, fr 3, ar 2, sv/it/es 1.
- **Hata:** flash-lite konu adlarındaki "ve"yi pakette geçen dillerle değiştirdi ("Rahatlık **och** Konfor", "**und**") → 7 etiket "Diğer"e düştü. Eşleştirme bağlaçsız yapıldı (`konu_anahtari`), 6 yorum yeniden etiketlendi → "Diğer" 0.
- Açık istek 1 ("1 numara büyük alın"), puan çelişkisi 4.

## Adım 6 — Boşluk analizi
| Konu | Endeks | Sıklık | Olumsuz | Yaygınlık | Güven |
|---|---|---|---|---|---|
| **Beden ve Kalıp Uyumu** | 100 | 48% | 24% | 6/10 | yüksek |
| **Kalite ve Dayanıklılık** | 71 | 28% | 29% | 6/10 | yüksek |
| Rahatlık ve Konfor | 9 | 41% | 5% | 3/10 | orta |
| Orijinallik | 0 | 6% | 0% | 0 | — |

| Segment (TL) | Fiyat | Talep payı | Puan | Marka | Lider | Olumsuz bahis |
|---|---|---|---|---|---|---|
| ekonomik | 339–870 | **64%** | 4,20 | 17 | Tonny Black %32 | 8% |
| orta | 1.071–2.143 | 26% | 4,36 | 9 | Tonny Black %42 | **25%** |
| premium | 2.169–7.444 | 10% | 4,33 | 12 | adidas %45 | 14% |

Kanıt: "büyük geldi iade" (adidas orta) · "1 numara büyük alın" (adidas premium) · "6. giyişte alttan yırtıldı" (Tonny Black orta) · "2 ay içerisinde üstlerinden yırtıldı" (adidas orta).

## Okuma — termosla karşılaştırma
- Aynı kod, **tamamen farklı** sonuç: termosta güven/orijinallik ve paketleme; ayakkabıda **beden/kalıp** ve **dayanıklılık**. Konu listeleri kategoriye özgü (koku, kişiselleştirme ↔ beden, rahatlık).
- Ayakkabıda orijinallik ayrı konu ama **şikâyet yok** (9 bahis, 0 olumsuz) — termostaki güven sorunu kategoriye özgü bir bulgu, genel bir yanlılık değil.
- Ayakkabı pazarı ekonomikte yoğun (talebin %64'ü) ve parçalı; termosta premium tek markaydı.
→ [[Aynı kod iki pazarda farklı boşluk buldu]]

## Kota / altyapı
- gemini-3.5-flash'ın günlük 20 isteği bu çalıştırmada da bitti (temizleme 2 × 5 + konu keşfi + yedeğe düşen istekler). flash-lite arada dakikalarca 503 verdi; bekleme 10/30/60/120 sn'ye uzatıldı.
- **Çoklu anahtar** desteği eklendi → [[Gemini kota planı]].
