---
tags: [karar]
tarih: 2026-10-19
durum: uygulandı
---
# AliExpress teslimat ülkesi: İngiltere

**Karar:** AliExpress istekleri teslimat ülkesi **İngiltere (GB)** olarak yapılıyor:
`aep_usuc_f = site=glo&c_tp=GBP&region=GB&b_locale=en_US` (`aliexpress_scraper.TESLIMAT_BOLGESI`)

**Neden:** Altı ülke karşılaştırıldı; GB hem "mascara" (4.690 yorum) hem "thermos mug" (3.112 yorum) için açık ara en iyi sonucu verdi. Ayrıntı: [[AliExpress sonuçları teslimat ülkesine bağlı]].

## Geçmiş
1. **TR (varsayılan)** — katalog çok kısıtlı; ürünlerin en fazla 4 yorumu var.
2. **US** (2026-10-19, ilk düzeltme) — termosta iyi, maskarada yalnızca aksesuar.
3. **GB** (2026-10-19, son) — iki kategoride de en iyisi.

**Denenip vazgeçilenler:**
- `SortType=total_tranpro_desc` (satışa göre sırala): aramayı yok sayıp alakasız çok satanları getiriyor.
- Türkçe sorgu: zayıf sonuç; ajan AliExpress için sorguyu **İngilizceye çevirecek**.

**Etkisi:** Termos için daha önce US konumuyla çekilen AliExpress verisi duruyor (ürün 37, 15 yorum). İstenirse GB ile yenilenebilir.

> [!note] Gelecekte
> Bir kategoride GB de zayıf kalırsa ajan birden fazla ülkeyi deneyebilir; `ali_oturum()` bunun için tek değişiklik noktası.
