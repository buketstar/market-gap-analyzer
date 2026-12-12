---
tags: [karar, ajan, adim-4]
tarih: 2026-11-23
durum: kabul
---
# Araştırma ajanı — Adım 4

**Karar:** Rakip seçimi ve yorum toplama, Gemini **function calling** ile çalışan bir ajana verildi: `ai_agent/arastirma_ajani.py`. Ajan yalnızca araştırma kararlarını verir ([[Ajan araştırmayı yönetir, analiz sabit hattır]]); sınırları kod koyar.

## Araçlar
| Araç | Ne yapar |
|---|---|
| `pazar_ozeti()` | ana / uluslararası pazarda segment sınırları, ürün sayısı, talep, ağırlıklı puan, platform ve marka dağılımı |
| `adaylari_getir(segment, pazar, platform)` | segmentin adayları talebe göre (en fazla 10): fiyat, puan, değerlendirme, kayıtlı yorum |
| `rakip_sec(urun_id, gerekce)` | örnekleme ekler; aynı model olabilecek seçimde **uyarı** döndürür |
| `rakip_birak(urun_id, neden)` | örneklemden çıkarır (ör. yorum gelmedi) |
| `yorumlari_cek(urun_id)` | `platformlar.yorum_cek` → ürün başına hedef yorum (önbellekli) |
| `veri_durumu()` | segment başına seçilenler, yorum sayıları, markalar + **eksikler** listesi |
| `bitir(ozet)` | araştırmayı bitirir |

## Kodun koyduğu sınırlar
- En fazla 40 model turu, 12 rakip, segment başına 4 ürün; ürün başına yorum hedefi (test: 15)
- Ajan yalnızca temizlenmiş pazardaki id'leri seçebilir (uydurma id reddedilir)
- `temperature=0`; her araç çağrısı + gerekçe günlüğe yazılır: `data/ajan_gunlukleri/<kategori>_<zaman>.json` (sunumda "ajan ne düşündü" gösterimi)
- Seçimler `rakip_secimleri` tablosuna (`calisma_id` ile); `--sadece-secim` denemeleri tabloya yazılmaz

## Neden function calling, neden elle döngü
- Seçim gerçekten yargı istiyor (talep × marka çeşitliliği × platform × aynı model tekrarı × yorum gelmezse yerine ne?) — sabit kural bunu dengeleyemiyor; ilk kural tabanlı akış hep pazar liderini seçiyordu ([[Market gap analyzer akışı - 7 adım]]).
- Otomatik çağırma kapalı, döngü elle: her adım günlüğe yazılabiliyor, adım sınırı kesin, araç hatası ajanı düşürmüyor (modele hata olarak dönüyor).

## İlk denemeden çıkan düzeltmeler
1. `--sadece-secim` modunda yorum aracı verilince model 0 yorumlu ürünleri "yorumu yok" diye bırakıyordu → bu modda araç hiç verilmiyor.
2. Aynı modelin iki boyunu seçti (Stanley AeroLight 0,47 L + 0,35 L) → `rakip_sec` uyarısı.
3. Segmentler platform içiydi → [[Segmentler ortak TL ölçeğinde, AliExpress ayrı]].
4. Uluslararası pazarı atladı → `veri_durumu` eksik olarak bildiriyor.

İlgili: [[Mimari]], [[Yol Haritası]]

## Ek kurallar (2026-11-23, ikinci tur)
- **Ana pazarda en az 3 platform** (`EN_AZ_PLATFORM`, kullanıcı kararı) — `veri_durumu` eksik olarak bildirir. İlk gerçek çalıştırma yalnızca Trendyol + Hepsiburada seçmişti; kuralla ajan Amazon ve n11'den aday ekledi.
- **`bitir` koruması** — eksik varken ilk `bitir` reddedilir ve eksikler gösterilir; giderilemiyorsa ikinci çağrıda gerekçesiyle biter. (Ajan "uluslararası: 0 ürün" eksiğini görmezden gelip bitirmişti; korumayla AliExpress'ten Tyeso ekledi.)
- **Model sırası flash-lite önce** ve günlük kota bitince seçimleri kaydedip durma → [[Gemini kota planı]].
