---
tags: [karar, veritabani, mimari]
tarih: 2026-11-23
durum: kabul (uygulandı 2026-11-23)
---
# PostgreSQL şeması

**Karar (kullanıcı, 2026-11-23):** Proje SQLite'tan **PostgreSQL 18**'e taşınır ve şema **normalize edilerek** yeniden tasarlanır. Mevcut veri (297 ürün, 763 yorum, 135 etiket…) korunur.

## Mevcut şemanın sorunları
1. **Kategori her yerde düz metin** (`urunler.kategori`, `rakip_secimleri.kategori`, `konular.kategori`); kategori tanımı ise ayrı bir JSON dosyasında.
2. **Bir ürün yalnızca bir kategoride olabiliyor** — `pazar_tara` başka kategoride görülen ürünün kategorisini eziyor. Temizleme sonucu (`ilgili`, `varyant_grubu`) da aslında *ürün × kategori* bilgisi.
3. **Tarama verisi ürünün üzerine yazılıyor** (fiyat, puan, değerlendirme): eski taramanın değerleri kayboluyor; `taramada_goruldu` damgası ve `fiyat_gecmisi` bu eksikliği yamamak için eklendi.
4. **Platform metin** (`urunler.platform`, `yorumlar.platform` — ikincisi gereksiz tekrar).
5. **Ajan çalıştırması tablo değil** (`calisma_id` = "kategori + zaman" metni; günlük ayrı JSON dosyası).
6. **`yorum_analizleri.kategori` aslında konu adı** tutuyor; konu listesinin sürümü yok (yarın k2 ile gemini-3.5-flash sonucunu karşılaştıracağız → sürüm şart).
7. Kısıt yok: aynı link iki kez eklenebilir, puan 0–100 olabilir, duygu serbest metin.

## Önerilen şema

```mermaid
erDiagram
    platformlar ||--o{ urunler : "satar"
    platformlar ||--o{ pazar_taramalari : ""
    kategoriler ||--o{ pazar_taramalari : ""
    pazar_taramalari ||--o{ tarama_sonuclari : "anlık görüntü"
    urunler ||--o{ tarama_sonuclari : ""
    markalar ||--o{ urunler : ""
    kategoriler ||--o{ kategori_urunleri : "temizleme"
    urunler ||--o{ kategori_urunleri : ""
    urunler ||--o{ yorumlar : ""
    kategoriler ||--o{ ajan_calismalari : ""
    ajan_calismalari ||--o{ rakip_secimleri : ""
    urunler ||--o{ rakip_secimleri : ""
    kategoriler ||--o{ konu_listeleri : "sürümlü"
    konu_listeleri ||--o{ konular : ""
    yorumlar ||--o{ yorum_etiketleri : "liste başına"
    konu_listeleri ||--o{ yorum_etiketleri : ""
    yorumlar ||--o{ yorum_konulari : "ABSA"
    konular ||--o{ yorum_konulari : ""
```

| Tablo | Satır = | Önemli alanlar / kısıtlar |
|---|---|---|
| `platformlar` | bir site | ad UNIQUE, alan_adi, para_birimi |
| `kategoriler` | analiz edilen kategori | ad UNIQUE, **tanim** (şimdiki `kategori_tanimlari.json`) |
| `markalar` | marka | ad, ad_anahtar UNIQUE (Türkçe harf duyarsız) |
| `urunler` | platformdaki bir ürün (kimlik) | platform_id NOT NULL, link UNIQUE NOT NULL, marka_id, yorum_cekim_tarihi |
| `pazar_taramalari` | bir platformda bir tarama (Adım 1) | kategori_id, platform_id, sorgu, tarih |
| `tarama_sonuclari` | taramada görülen ürün | PK(tarama, ürün), sira, fiyat NUMERIC, para_birimi, puan CHECK 0–5, degerlendirme_sayisi, satis_adedi |
| `kategori_urunleri` | ürün × kategori (Adım 2) | PK(kategori, ürün), ilgili, temizlik_notu, varyant_temsilcisi → urunler |
| `yorumlar` | bir yorum | urun_id, metin, puan SMALLINT CHECK 1–5, yorum_tarihi DATE; aynı ürüne aynı metin UNIQUE |
| `ajan_calismalari` | bir ajan çalıştırması (Adım 4) | kategori_id, zamanlar, adim_sayisi, yorum_hedefi, bitis_ozeti, **gunluk JSONB** |
| `rakip_secimleri` | çalıştırmanın seçtiği ürün | PK(çalışma, ürün), pazar CHECK (ana/uluslararasi), segment CHECK, gerekce |
| `konu_listeleri` | bir konu keşfi (sürüm) | kategori_id, model, prompt_surumu, aktif (kategori başına tek aktif) |
| `konular` | listedeki konu | liste_id, ad, aciklama; UNIQUE(liste, ad); "Diğer" de bir satır |
| `yorum_etiketleri` | yorum × konu listesi (Adım 5) | PK(yorum, liste), dil, ceviri, urunle_ilgili, **sikayet_turu TEXT[]**, acik_istek, puan_celiskisi, model |
| `yorum_konulari` | yorumdaki bir konu × duygu | yorum_id, konu_id, duygu CHECK (olumlu/olumsuz/nötr), kanit |
| `arama_onbellegi` | arama sonucu önbelleği | platform_id, sorgu, **sonuc JSONB**, tarih |
| `llm_istekleri` | gün × model istek sayısı | PK(gun, model), sayi — şimdiki `llm_kullanim.json` |

**Görünümler (dashboard için):** `v_guncel_pazar` (her kategori × platformun son taraması), `v_fiyat_gecmisi` (tarama sonuçlarından), `v_konu_ozeti` (aktif liste: konu × segment × duygu).

## Neden böyle
- **Tarama = anlık görüntü:** her tarama kendi fiyat/puanını saklar → fiyat geçmişi ayrı tablo değil, sorgu. "Son tarama" `taramada_goruldu` yaması yerine doğal olarak `pazar_taramalari`'ndan gelir.
- **Ürün × kategori:** aynı Stanley hem "termos bardak" hem "termos" taramasında görülebilir; alakalılık ve varyant kararı kategoriye göre değişir.
- **Sürümlü konu listesi:** k1, k2, yarınki gemini-3.5-flash listesi yan yana durur; etiketler hangi listeyle yapıldığını bilir → model karşılaştırması ve F1 mümkün.
- **Ajan çalıştırması tablo + JSONB günlük:** dashboard'da "ajan ne yaptı" doğrudan sorgulanır.
- **PostgreSQL'e özgü:** JSONB, TEXT[], NUMERIC, CHECK kısıtları, kısmi UNIQUE index (kategori başına tek aktif konu listesi).

## Uygulama planı
1. `.env`'e `DATABASE_URL`, `psycopg` kurulumu, `market_gap` veritabanı + ayrı kullanıcı
2. SQLAlchemy modelleri yeni şemaya (`config/database.py`), görünümler SQL ile
3. Taşıma betiği: SQLite → PostgreSQL (id'ler korunur; satır sayıları karşılaştırılır)
4. Kod uyarlaması: platformlar, ortak, temizleme, pazar_haritasi, ajan, musteri_sesi, testler
5. Doğrulama: filtre testi, pazar haritası çıktısı taşıma öncesiyle aynı mı, musteri_sesi `--rapor` aynı mı
6. SQLite dosyası yedek olarak kalır

İlgili: [[Mimari]], [[Yol Haritası]]

## Uygulama (2026-11-23) ✅
- PostgreSQL 18.3, veritabanı `market_gap`, ayrı **proje kullanıcısı** `market_gap` (yönetici değil). `.env`: `DATABASE_URL=postgresql+psycopg://market_gap:…@localhost:5432/market_gap`; yönetici şifresi `.env`'de tutulmuyor.
- Tasarımdan küçük sapma: çok kullanılan sütun adları korundu (`yorum_metni`, `kullanici_puani`, `urun_adi`, `marka_adi`) — kod değişikliği az olsun diye. `yorumlar.platform` kaldırıldı (ürün üzerinden; `Yorum.platform` özelliği).
- Analiz kodu için `platformlar.PazarUrunu`: ürün + son taramanın görüntüsü + temizleme sonucunu tek nesne gibi gösterir (temizleme alanları yazılabilir).
- Konu listesi yeniden keşfedilince eski liste **pasifleşir, silinmez** (`konu_listeleri.aktif`, kategori başına tek aktif — kısmi UNIQUE index).
- Kategori tanımı: `python analiz\temizleme.py "<kategori>" --tanim "…"` → `kategoriler.tanim`.
- Taşıma: `config/sqlite_tasima.py` → [[2026-11-23 PostgreSQL taşıması]].
