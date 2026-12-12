---
tags: [proje, mimari]
guncelleme: 2026-10-19
---
# Mimari

```
"termos bardak"
      │
      ▼
┌────────────── YAPAY ZEKÂ AJANI (Gemini, function calling) ───────────────┐
│ Araçlar:  urun_ara(platform, kategori)      ✅ hazır                      │
│           yorum_cek(link, adet)             ✅ hazır (kazimaya_basla)     │
│           veri_durumu(kategori)             ❌ yazılacak                  │
│ Limitler: en fazla N ürün, M yorum, K adım                                │
└───────────────────────────────┬──────────────────────────────────────────┘
                                ▼
┌──────────────── ANALİZ HATTI (sabit adımlar) ────────────────────────────┐
│ 1. Dil tespiti ve çeviri                                                 │
│ 2. Konu keşfi                                                            │
│ 3. Konu bazlı duygu analizi → YorumAnaliz                                │
│ 4. Puan–metin tutarsızlığı                                               │
│ 5. Fırsat skoru (yapay zekâ değil, hesap)                                │
│ 6. Rapor (LLM yalnızca hesaplanan sayılardan yazar)                      │
└───────────────────────────────┬──────────────────────────────────────────┘
                                ▼
                   Streamlit dashboard  +  Değerlendirme (F1)
```

Neden bu ayrım: [[Ajan araştırmayı yönetir, analiz sabit hattır]]

## Dosyalar
| Dosya | Görev |
|---|---|
| `scrapers/platformlar.py` | Desteklenen platformlar; **önbellekli** erişim: `urun_ara(platform, sorgu)`, `yorum_cek(url, hedef, kategori)` — ajan ve tüm araçlar bunları kullanır ([[Önbellek - arama 1 gün, yorum 7 gün]]) |
| `analiz/pazar_haritasi.py` | Adım 1 çıktısı: platform bazında fiyat segmentleri, talep, ağırlıklı puan, liderler, markalar. `--tara` ile önce `pazar_tara` çalıştırır |
| `analiz/degerlendirme.py` | Faz 5: altın standart (elle etiket) ile model karşılaştırması — konu F1, ABSA F1, olumsuz F1, çelişki F1; örneklem 5/ürün + tüm ≤3★ |
| `dashboard/etiketleme.py` | Streamlit kör etiketleme sayfası (localhost) → `elle_etiketler`, `elle_konular` |
| `analiz/firsat.py` | Adım 6: fırsat skoru (sıklık × olumsuzluk × yaygınlık, endeks, güven; genel + segment içi) + segment matrisi — LLM yok |
| `analiz/musteri_sesi.py` | Adım 5: konu keşfi (`konular`) + 30'arlı toplu etiketleme (`yorum_etiketleri`, `yorum_analizleri`), kaldığı yerden devam; `--rapor` LLM'siz sayım |
| `ai_agent/arastirma_ajani.py` | Adım 4: Gemini function calling ajanı — rakip seçer, yorum çeker, yeterlilikte durur; günlük `data/ajan_gunlukleri/` ([[Araştırma ajanı - Adım 4]]) |
| `analiz/temizleme.py` | Adım 2: varyant birleştirme (kural) + alakalılık ve marka (Gemini JSON). `--yenile` hepsini yeniden sorar |
| `analiz/llm.py` | Gemini yapılandırılmış JSON yardımcısı `json_iste(prompt, şema, sistem)`; model sırası gemini-3.5-flash → gemini-flash-lite-latest |
| `config/kategori_tanimlari.json` | Kategori kapsamı kararları (kullanıcı) — kod kategoriden bağımsız kalır ([[Kategori kapsamı kullanıcı tanımıyla belirlenir]]) |
| `scrapers/ortak.py` | Yeniden deneyen istek, yorum kaydetme, yedek kaynağa geçiş |
| `scrapers/yorum_filtresi.py` | İçeriksiz yorum filtresi (her alfabe) |
| `scrapers/<platform>_scraper.py` | `urun_ara` + `kazimaya_basla` |
| `config/database.py` | Tablolar; `init_db()` eksik sütunları ekler |
| `canli_analiz.py` | Şimdiki tek-ürün analizi: linkten yorum çeker + Gemini metin rapor |
| `ai_agent/insight_agent.py` | Önceki analiz denemesi: veritabanından seçilen ürünün son 10 yorumu → Gemini metin rapor. Adına rağmen ajan değil; Faz 2'de yerini yapılandırılmış analiz alacak |
| `scrapers/main_scraper.py` | Tek linkten yorum çekme (link, yorum sayısı, kategori sorar) |
| `testler/kontrol.py` | Bir kategoride kaydedilen veriyi elle doğrulama raporu |
| `testler/filtre_testi.py` | İçeriksiz yorum filtresinin 28 örneklik regresyon testi (filtre her değiştiğinde çalıştır) |
| `testler/filtre_uygula.py` | Filtre değişince kayıtlı yorumlara uygular; varsayılan yalnızca listeler, `--sil` ile siler |
| `testler/platform_testi.py` | Beş platform uçtan uca testi |
| `dashboard/app.py` | Boş — Faz 4 |

## Veritabanı — PostgreSQL 18 (`market_gap`, 2026-11-23'ten beri)
Bağlantı `.env` → `DATABASE_URL` (proje kullanıcısı). Şema ve gerekçeler: [[PostgreSQL şeması]] · taşıma: [[2026-11-23 PostgreSQL taşıması]]. Eski SQLite dosyası `data/market_intelligence.db` yedek olarak duruyor.

| Adım | Tablolar |
|---|---|
| Referans | `platformlar`, `kategoriler` (+ **tanim**), `markalar` (ad_anahtar UNIQUE) |
| Ürün / yorum | `urunler` (kimlik: platform_id, link UNIQUE, yorum_cekim_tarihi), `yorumlar` (puan 1–5, tarih DATE; ürün+metin UNIQUE) |
| 1 Pazar taraması | `pazar_taramalari` (kategori × platform × zaman), `tarama_sonuclari` (o anki fiyat/puan/talep/sıra) |
| 2 Temizleme | `kategori_urunleri` (ürün × kategori: ilgili, temizlik_notu, varyant_temsilcisi) |
| 4 Ajan | `ajan_calismalari` (+ **gunluk JSONB**), `rakip_secimleri` (pazar, segment, gerekçe) |
| 5 Müşteri sesi | `konu_listeleri` (sürümlü, kategori başına tek aktif), `konular`, `yorum_etiketleri` (yorum × liste; şikâyet türü TEXT[]), `yorum_konulari` (konu × duygu × kanıt) |
| Yardımcı | `arama_onbellegi` (JSONB, 1 gün), `llm_istekleri` (gün × model) |
| Görünümler | `v_guncel_pazar`, `v_fiyat_gecmisi`, `v_konu_ozeti` |

Analiz kodu son taramanın ürünlerini `platformlar.guncel_tarama()` ile `PazarUrunu` nesneleri olarak alır (ürün + tarama görüntüsü + temizleme sonucu).
