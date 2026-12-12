---
tags: [test, adim-5, absa]
tarih: 2026-11-23
kategori: termos bardak
---
# 2026-11-23 — Müşteri sesi (Adım 5) — termos bardak

**Komut:** `python analiz\musteri_sesi.py "termos bardak"` (`--konulari-yenile`, `--rapor`)
**Örneklem:** ajan çalıştırması `termos bardak 2026-11-23 13:59:33` — 9 ürün (Trendyol, Hepsiburada, Amazon, n11 + AliExpress), **135 yorum**, ürün başına 15. Bkz. [[2026-11-23 Araştırma ajanı - termos bardak]].
**Model:** gemini-3.5-flash kotası dolu → hepsi **gemini-3.5-flash-lite**. Konu keşfi 1 istek + etiketleme 5 istek (30'arlı paket) = **6 istek / 135 yorum** ([[Gemini kota planı]]). 135/135 etiket geldi.

## Konu listesi — iki sürüm
| Sürüm | Konular |
|---|---|
| k1 | Isı Yalıtımı, Sızdırma ve Akıtma, Kapak ve Tasarım, Malzeme Kalitesi, Fiyat Performans, Kargo ve Teslimat, Paketleme, Satıcı ve İletişim, Genel Memnuniyet |
| **k2** (prompt: "%5'ten fazla tekrar eden temayı gömme") | ısı yalıtımı ve süre, sızdırma ve akıtma, **orjinallik ve kalite**, fiyat performans, kargo ve teslimat, paketleme, tasarım ve renk, kullanım kolaylığı, **koku problemi**, **kişiselleştirme ve hediye** |

k2 daha kategoriye özgü (koku, kişiselleştirme), ama orijinallik hâlâ kaliteyle birleşik. Kontrol: 135 yorumun **18'i** orijinallikten söz ediyor ("ürün sahte, tam teneke", "karekodlar yanlış yönlendiriyor", "garanti kaydını yaptım").

## Sonuç (k2)
| Konu | Bahsedilme | Olumsuz % | Olumsuzların yeri |
|---|---|---|---|
| orjinallik ve kalite | 46 | 22% | Stanley premium 7, Stanley orta 3 |
| paketleme | 26 | 23% | Stanley premium 4 |
| sızdırma ve akıtma | 22 | 18% | Dynamic ekonomik 2 |
| kullanım kolaylığı | 20 | 15% | Dynamic ekonomik 2 |
| koku problemi | 3 | 67% | Dynamic ekonomik 2 |
| ısı yalıtımı ve süre | 41 | 5% | Dynamic ekonomik 2 |
| fiyat performans / kargo / kişiselleştirme | 15 / 12 / 19 | 0% | — |

- Diller: tr 120, he 5, en 4, uk 2, pt/nl/es/it 1 (AliExpress yorumları Türkçe kanıtla etiketlendi).
- Şikâyet kaynağı: ürün 18, satıcı 10, kargo 5.
- Açık istek: **0** ("keşke/olsaydı" geçen yorum da 0 — 15 yorum/ürün bu bilgi için az).
- Puan–metin çelişkisi: 12; doğru yakalananlar: "öne çıksın diye 5 yıldız verdim, ürün SAHTE" türü ([[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]). En az bir yanlış alarm: "kızım çok sevdi… ama kutusuz geldi" (5★) — prompt sıkılaştırıldı, flash-lite yine işaretledi.

## Okuma (ön bulgu)
- **Premium = Stanley ve premium'un sorunu ürün değil GÜVEN:** olumsuzların çoğu sahte/orijinal şüphesi + paketleme (kutusuz, kağıda sarılı). Isı yalıtımında olumsuz yok. → [[Premiumda sorun ürün değil güven]]
- **Ekonomik segmentin sorunu ürünün kendisi:** Dynamic'te sızdırma, koku, ısı tutmama, kapak.

## Değişiklikler
- Yeni tablolar: `konular` (kategori konu listesi, yeniden kullanılır), `yorum_etiketleri` (yorum düzeyi: dil, çeviri, ürünle ilgili, şikâyet türü, açık istek, puan çelişkisi, model). `yorum_analizleri` = konu × duygu × kanıt satırları.
- Konu adı eşleştirmesi `sade()` ile (Türkçe I/ı duyarsız); listede olmayan konu → "Diğer" ve ekrana yazılır. k2'de 7 "Diğer" = genel övgü (k2'de "genel memnuniyet" konusu yok).

## Sonraki adım
1. Kota yenilenince konu keşfini **gemini-3.5-flash** ile tekrarla, k2 ile karşılaştır (orijinallik ayrı konu oluyor mu, çelişki yanlış alarmı).
2. Yorum sayısını artırmak (açık istekler için) — ürün başına 30–50.
3. Faz 5: elle etiketlenmiş örnekle F1.
