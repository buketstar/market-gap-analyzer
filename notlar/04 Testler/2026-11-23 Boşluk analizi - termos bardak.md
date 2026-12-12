---
tags: [test, adim-6]
tarih: 2026-11-23
kategori: termos bardak
---
# 2026-11-23 — Boşluk analizi (Adım 6) — termos bardak

**Komut:** `python analiz\firsat.py "termos bardak"` — yapay zekâ yok, yalnızca hesap (PostgreSQL'deki Adım 1–5 verisinden).
**Girdi:** ajan çalıştırması #6 (9 rakip), konu listesi #1 (k2, flash-lite), 135 etiketli yorum.

## Formül (proje formu)
`skor = 100 × sıklık × olumsuzluk × yaygınlık`
- sıklık = konudan bahseden / etiketli yorum · olumsuzluk = olumsuz / bahseden · yaygınlık = olumsuz yorum alan rakip / tüm rakip
- **Endeks** = skor / en yüksek skor × 100 (çarpım küçük sayılar verdiği için okunurluk; sıralama aynı)
- **Güven:** olumsuz yorum ≥5 yüksek, 3–4 orta, 1–2 düşük. "Diğer" skorlanmaz. Skor ayrıca segment içinde de hesaplanır.

## Sonuç — fırsat sıralaması
| Konu | Endeks | Sıklık | Olumsuz | Yaygınlık | Kanıt | Güven |
|---|---|---|---|---|---|---|
| orjinallik ve kalite | **100** | 34% | 22% | 2/9 | 10/46 | yüksek |
| paketleme | **94** | 19% | 23% | 3/9 | 6/26 | yüksek |
| sızdırma ve akıtma | **62** | 16% | 18% | 3/9 | 4/22 | orta |
| kullanım kolaylığı | 31 | 15% | 15% | 2/9 | 3/20 | orta |
| koku / tasarım / ısı yalıtımı | 12 | | | 1/9 | 2 | düşük |
| fiyat performans, kargo, kişiselleştirme | 0 | | 0% | | 0 | — |

Kanıt örnekleri: "Orijinal olduğunu düşünmüyorum…" (Stanley orta) · "Kargolama çok kötü, poşete bile konmadan…" (Stanley premium) · "ters çevirince basınçla kapağı fırlattı" (Dynamic ekonomik).

## Segment matrisi (ana pazar, TL)
| Segment | Fiyat | Talep payı | Puan | Marka | Lider | Olumsuz bahis |
|---|---|---|---|---|---|---|
| ekonomik | 304–705 | 15% | **3,95** | 20 | Vera Hediye %47 | 11% |
| orta | 719–1.299 | **47%** | 4,27 | 7 | Stanley %85 | 7% |
| premium | 1.300–2.564 | 38% | 4,16 | **2** | **Stanley %100** | **22%** |

## Okuma
- **Premium:** talebin tamamı tek markada (Stanley %100) ve örneklemde en yüksek olumsuzluk (22%) — konular orijinallik ve paketleme. → [[Premiumda sorun ürün değil güven]]
- **Orta:** pazarın en büyük dilimi (talebin %47'si), memnuniyet en yüksek; Stanley %85.
- **Ekonomik:** parçalı (20 marka), puan en düşük (3,95); sorunlar ürünün kendisinde (sızdırma, koku, kullanım).
- Ürün dışı konular (fiyat/performans, kargo, kişiselleştirme) bu örneklemde şikâyet üretmiyor.

## Sınırlar
- Ürün başına 15 yorum; segment içi skorların çoğu "düşük" güvenli.
- "orjinallik ve kalite" konusu sahte şüphesi ile çizik/hasar şikâyetlerini birlikte topluyor (flash-lite konu listesi). Güçlü modelle konu keşfi bu satırı bölebilir → yarın tekrar hesaplanacak (kod aktif listeyi kullanır).

İlgili: [[2026-11-23 Müşteri sesi - termos bardak]], [[Segmentler ortak TL ölçeğinde, AliExpress ayrı]]

## 2026-11-24 — güçlü modelle tekrar (liste #3, gemini-3.5-flash)
Malzeme ve Üretim Kalitesi **100** · Paketleme 60 · Sızdırmazlık ve Akıtma 40 · Sıcak ve Soğuk Tutma 20 · Orijinallik ve Garanti 12. Premium içinde: malzeme/üretim 7, orijinallik 4, paketleme 4. Segment matrisi aynı (premium olumsuz bahis %23). → [[Model seçimi bulguyu değiştirdi]]
