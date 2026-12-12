---
tags: [test, ajan, adim-3, adim-4]
tarih: 2026-11-23
kategori: termos bardak
yorum-hedefi: 15
---
# 2026-11-23 — Araştırma ajanı (Adım 3–4) — termos bardak

**Komut:** `python ai_agent\arastirma_ajani.py "termos bardak"` (deneme: `--sadece-secim`)
Tasarım: [[Araştırma ajanı - Adım 4]] · Segmentler: [[Segmentler ortak TL ölçeğinde, AliExpress ayrı]]

## Çalıştırmalar
| # | Mod | Segmentler | Sonuç |
|---|---|---|---|
| 1 | yalnızca seçim | platform içi | 15 adım, 173 sn. Yorum aracı 0 döndürünce 8 ürünü "yorumu yok" diye bıraktı; Stanley AeroLight'ın iki boyunu seçti → düzeltildi |
| 2 | yalnızca seçim | ortak TL | 15 adım, 46 sn, 9 ürün (3/3/3), 5 marka, 4 platform; uluslararası pazarı atladı → `veri_durumu` düzeltildi |
| 3 | **gerçek** | ortak TL | **7 adım, 21 sn, 8 ürün, 120 yorum**; eksik yok |

## Çalıştırma 3 — seçilen örneklem
| Segment | Ürün | Platform | Yorum |
|---|---|---|---|
| ekonomik | Vera Hediye 500 ml 3 bardaklı termos | Trendyol | 15 |
| ekonomik | MEG Tasarım kişiye özel termos mug | Trendyol | 15 |
| orta | Stanley AeroLight Transit 0,35 L | Hepsiburada | 15 (14 kayıtlıydı + 1) |
| orta | Korkmaz termos bardak 480 ml | Trendyol | 15 |
| premium | Stanley IceFlow Flip Straw 0,89 L | Hepsiburada | 15 |
| premium | Stanley Transit Fliptop 0,47 L | Trendyol | 15 |
| uluslararası-ekonomik | Thermo Cafe coffee mug | AliExpress | 15 |
| uluslararası-orta | Tyeso 600/750 ml | AliExpress | 15 |

- 8 satır `rakip_secimleri` tablosunda (`calisma_id = "termos bardak 2026-11-23 13:46:02"`).
- Günlük: `data/ajan_gunlukleri/termos_bardak_20261123_134602.json` — her araç çağrısı, argümanları, sonucu.
- Yorum hedefinin "toplam" olarak çalıştığı doğrulandı: AeroLight'ta 14 kayıtlı yorum vardı, yalnızca 1 yeni çekildi ([[2026-11-23 Platform kodu kontrolü]]).
- Gemini: gemini-3.5-flash ücretsiz kotası doldu (6 × 429); yedek model (flash-lite) ile sürdü.

## Gözlemler
- **Premium = Stanley.** Ana pazarda premium'un 34 ürününden 30'u Stanley; ajanın iki premium seçimi de Stanley. Hata değil, pazarın yapısı → Adım 6'da "premium'da tek marka hâkimiyeti" bir boşluk adayı.
- **Ana pazarda yalnızca 2 platform** (Trendyol, Hepsiburada). Prompt "mümkünse birden fazla platform" diyor, ajan Amazon / n11'i seçmedi (o segmentlerde talebi daha düşük). Kapsam kuralı olarak eklenip eklenmeyeceği açık soru.
- **Tekrarlanabilirlik:** `temperature=0` olsa da 2. ve 3. çalıştırmanın seçimleri farklı (prompt'un yorum adımı farklı + kota yüzünden farklı model). Sunumda dürüstçe söylenmeli: seçim tekrarlanabilir değil ama **günlüğe yazılıyor ve tabloya kaydediliyor**; analiz (Adım 5–6) kaydedilen örneklem üzerinde sabit hattır.

## Sonraki adım
Adım 5 — müşteri sesi: bu 8 ürünün 120 yorumu üzerinde konu keşfi + konu bazlı duygu (Faz 2). Bkz. [[Yol Haritası]].

## Ek çalıştırmalar (3 platform kuralı + bitir koruması)
| # | Mod | Sonuç |
|---|---|---|
| 4 | yalnızca seçim, 3 platform kuralı | 8 adım, 14 sn, 8 istek (flash-lite). `veri_durumu` eksik platformu bildirince Amazon (Dynamic) ve n11 (Stanley Trigger Action) eklendi → 4 platform. Ama uluslararası eksiği görmezden gelip bitirdi. |
| 5 | + `bitir` koruması | 16 adım, 63 sn. İlk `bitir` reddedildi → AliExpress Tyeso eklendi. Ana pazar: Trendyol, Hepsiburada, Amazon. |

⚠️ Tabloda kayıtlı örneklem hâlâ çalıştırma 3'ünki (2 platform). Kurallara uyan örneklem için gerçek çalıştırma tekrar yapılmalı (Amazon için Chrome penceresi açılır).
