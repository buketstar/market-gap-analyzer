---
tags: [test, veritabani]
tarih: 2026-11-23
---
# 2026-11-23 — PostgreSQL taşıması

**Komut:** `python config\sqlite_tasima.py` (hedefte veri varsa durur; `--sifirla` ile boşaltıp yeniden)
Tasarım: [[PostgreSQL şeması]]. SQLite dosyası yerinde duruyor (`data/market_intelligence.db`) + yedekler.

## Satır sayıları
| SQLite | PostgreSQL | Not |
|---|---|---|
| urunler 297 | urunler 295 | aynı link 2 kez (eski Amazon testleri) → yorumlu olan kaldı |
| markalar 47 | 47 | |
| yorumlar 763 | 763 | puan 1–5, tarih DATE (153 tarihsiz) |
| fiyat_gecmisi 297 | tarama_sonuclari 299 | **10 pazar taraması** geri kuruldu: 2026-10-20 (fiyat geçmişinden) + 2026-11-23 (damgadan) |
| rakip_secimleri 17 | 17 | **6 ajan çalıştırması** — günlükler JSONB'ye |
| konular 10 | 11 | konu listesi #1 (k2, flash-lite) + "Diğer" |
| yorum_etiketleri 135 | 135 | şikâyet türü TEXT[] |
| yorum_analizleri 246 | yorum_konulari 246 | konu adı → konu_id |
| arama_onbellegi 12 | 12 | JSONB |
| — | kategori_urunleri 268 | ürün × kategori (Adım 2 sonuçları) |

Platformu boş 26 eski ürünün platformu linkten bulundu.

## Doğrulama — taşıma öncesi çıktılarla aynı
- `temizleme.py "termos bardak" --rapor`: 4 alakasız, 7 varyant grubu ✅
- `pazar_haritasi.py "termos bardak"`: ortak TL sınırları ≤ 710 / 1.300, Hepsiburada 17 ürün, markalar aynı ✅
- `musteri_sesi.py "termos bardak" --rapor`: konu tablosu, segmentler, 12 çelişki aynı ✅
- Ajan araçları (LLM'siz): segment sınırları, adaylar, `bitir` koruması ✅
- `filtre_testi.py` 28/28, `kontrol.py`, `filtre_uygula.py` ✅
- Görünümler: `v_guncel_pazar` (5 × 30), `v_fiyat_gecmisi` (ör. Stanley IceFlow 1.780 → 1.615 TL), `v_konu_ozeti` ✅
- LLM istek sayacı `llm_istekleri`'ne (ON CONFLICT artırma) ✅

## Kazara canlı test
`testler/platform_testi.py` içe aktarma denemesinde **kendiliğinden çalıştı** (betikte `if __name__ == "__main__"` yok): 3 ürüne 31 yorum eklendi (Hepsiburada 15, n11 15, Trendyol 1 — 14 kayıtlıydı, "toplam hedef" kuralı 1 tamamladı). Yazma yolunun PostgreSQL'de çalıştığını gösterdi; veri normal test verisi.

## Düzeltilen
- Taşınan yorumların `cekilme_tarihi` taşıma anı olmuştu → ürünün yorum çekim tarihine çekildi.

## Arşiv
Veritabanına taşınan dosyalar `data/sqlite_arsiv/`'e kaldırıldı: `kategori_tanimlari.json`, `llm_kullanim.json`, `ajan_gunlukleri/`.
