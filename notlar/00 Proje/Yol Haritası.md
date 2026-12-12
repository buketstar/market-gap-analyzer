---
tags: [proje, yol-haritasi]
guncelleme: 2026-10-19
---
# Yol Haritası

Test aşamasında ürün başına **15 yorum** ile çalışıyoruz; sonra 100 gibi sayılara çıkılacak. Bkz. [[Test aşamasında 15 yorum sınırı]].

## Faz 1 — Temel ✅ (2026-10-19)
- [x] Beş platformda ürün arama: `urun_ara(sorgu, adet)`
- [x] Beş platformda yorum çekme ajana özet döndürüyor: `kazimaya_basla(url, hedef, kategori)`
- [x] Ortak kayıt mantığı → `scrapers/ortak.py` ([[Ortak scraper arayüzü]])
- [x] Platform listesi → `scrapers/platformlar.py`
- [x] Veritabanı: `urunler.platform`, `urunler.kategori` alanları (yedek: `data/market_intelligence.yedek-2026-10-19.db`)
- [x] `canli_analiz.py` yanlış ürünü analiz etme hatası
- [x] Her alfabede çalışan içeriksiz yorum filtresi
- [x] Uçtan uca test → [[2026-10-19 Beş platform uçtan uca testi]]
- [x] İkinci sektörde (maskara) aynı kodla test → [[2026-10-19 Maskara - ikinci sektör testi]]

- [x] Üçüncü sektörde (kablosuz kulaklık) 5/5 platform → [[2026-10-19 Kablosuz kulaklık - üçüncü sektör testi]]

- [x] Dördüncü sektörde (spor ayakkabı) 5/5 platform → [[2026-10-20 Spor ayakkabı - dördüncü sektör testi]]

**Demo verisi (15'er yorum):** termos bardak (ev eşyası) · maskara (kozmetik) · kablosuz kulaklık (elektronik) · spor ayakkabı (moda) — hepsi 5 platformdan

## Yeni akış (2026-10-20) → [[Market gap analyzer akışı - 7 adım]]
- [x] **Adım 1 — Pazar taraması:** 5 platform × 30 ürün, fiyat/marka/puan/talep, fiyat geçmişi, platform içi segmentler → `analiz/pazar_haritasi.py` ([[2026-10-20 Pazar taraması - termos bardak]])
- [x] **Adım 2 — Temizleme** ✅ (2026-11-23): alakasız ürünleri ele (LLM), varyantları birleştir, markayı başlıktan çıkar → `analiz/temizleme.py` + `analiz/llm.py` ([[2026-11-23 Temizleme - termos bardak]])
  - Termos: 4 alakasız (hepsi doğru), 7 varyant grubu; Hepsiburada 30 sonuç = 17 ürün ([[Renk varyantları talebi 2,4 kat şişiriyor]])
  - Kategori kapsamı kullanıcı tanımıyla → [[Kategori kapsamı kullanıcı tanımıyla belirlenir]]
  - Pazar haritası alakasızları atlıyor, varyant grubunu bir kez sayıyor; yalnızca her platformun son taramasını kullanıyor
- [x] Platform kodu kontrolü (2026-11-23) → [[2026-11-23 Platform kodu kontrolü]]
- [x] **Adım 3 — Segmentleme** ✅ (2026-11-23): temizlenmiş veri, ortak TL ölçeği + AliExpress ayrı → `pazar_haritasi.segmentle()` ([[Segmentler ortak TL ölçeğinde, AliExpress ayrı]])
- [x] **Adım 4 — Rakip seçimi** ✅ (2026-11-23): Gemini function calling ajanı `ai_agent/arastirma_ajani.py` — termosta 8 ürün, 120 yorum, 21 sn ([[Araştırma ajanı - Adım 4]], [[2026-11-23 Araştırma ajanı - termos bardak]])
- [ ] **Adım 5 — Müşteri sesi** ⏳ (2026-11-23 ilk sürüm): `analiz/musteri_sesi.py` — konu keşfi + konu bazlı duygu + şikâyet türü + açık istek + puan çelişkisi; termosta 135 yorum, 6 istek ([[2026-11-23 Müşteri sesi - termos bardak]]). Kalan: güçlü modelle konu keşfi, daha çok yorum
- [x] **Adım 6 — Boşluk analizi** ✅ (2026-11-23 ilk sürüm): `analiz/firsat.py` — fırsat skoru (sıklık × olumsuzluk × yaygınlık, endeks, güven) + segment matrisi ([[2026-11-23 Boşluk analizi - termos bardak]])
- [ ] **Adım 7 — Yol haritası raporu**

## Faz 2 — Analiz çekirdeği (= Adım 5–6)
- [x] Dil tespiti ve çeviri (etiketleme içinde, LLM)
- [x] Konu keşfi (kategori başına konu listesi, `konular` tablosu)
- [x] Konu bazlı duygu analizi → JSON → `YorumAnaliz`
- [x] Puan–metin tutarsızlığı işareti (yanlış alarm var, F1 ile ölçülecek)
- [x] Fırsat skoru (Python, `analiz/firsat.py`)

## Faz 3 — Ajan
- [x] Gemini function calling ile araçlar (Adım 4 ajanı: `pazar_ozeti`, `adaylari_getir`, `rakip_sec`, `rakip_birak`, `yorumlari_cek`, `veri_durumu`, `bitir`)
- [x] Durma kuralları ve limitler (40 tur, 12 ürün, segment başına 4, ürün başına yorum hedefi)
- [ ] Ajanın Adım 1–2'yi de yönetmesi (kategori adından tarama + kategori tanımı önerisi)
- [ ] AliExpress için sorguyu İngilizceye çevirme (kategori adı sabit kalır, yalnızca sorgu değişir)
- [ ] Yorum çekmeden önce ürün başlığının kategoriyle ilgisini kontrol etme

## Faz 4 — Sunum katmanı
- [x] Web sitesi (2026-11-25): `web/sunucu.py` (Flask) + `web/static/` (HTML/CSS/JS) — tüketici ve şirket arayüzü, siteden analiz başlatma → [[Web sitesi - iki kullanıcı, Python arka uç]]
- [ ] Yönetici raporu
- [x] Satıcı ve gönderim analizi (2026-11-25): `analiz/satici.py` → [[Satıcı analizi ayrı ve sabit sınıflı]]

## Faz 5 — Kanıt
- [x] 111 yorumu elle etiketle — ayakkabı 61/61 ✅ ([[2026-11-25 F1 - spor ayakkabı]]), termos 50/50 ✅ ([[2026-11-25 F1 - termos bardak]]) — (araç hazır: `streamlit run dashboard/etiketleme.py`), F1 hesapla (`analiz/degerlendirme.py`) → [[F1 ölçüm yöntemi]]
- [ ] Zaman/maliyet karşılaştırması
- [ ] İki sektörde demo: termos bardak + maskara
