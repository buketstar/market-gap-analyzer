---
tags: [yapay-zeka]
guncelleme: 2026-10-19
---
# Yapay Zekâ Teknikleri

| # | Teknik | Projede ne işe yarıyor | Neden bu teknik | Durum |
|---|---|---|---|---|
| 1 | **LLM / Üretken yapay zekâ** (Gemini) | Metin analizinin motoru; rapor yazımı | Argo, yazım hatası, çok dilli metni anlar; yeniden eğitim gerekmez | ✅ var (`canli_analiz.py`, metin özet) |
| 2 | **Yapay zekâ ajanı** (araç kullanan LLM) | Rakip bulma, veri toplama, yeterlilik kararı | Kategori analizi çok adımlı; karar duruma göre verilmeli | ❌ Faz 3 — araçlar hazır |
| 3 | **Prompt mühendisliği + yapılandırılmış çıktı** | Serbest metin yerine JSON (konu, duygu, detay) | Sonuçların sayılıp grafiğe dökülmesi için şart | ⚠️ rol tanımlı prompt var, JSON yok |
| 4 | **Konu keşfi** | Kategoriye özel konu listesini kendisi bulur | Sektörden bağımsızlık iddiasının dayanağı | ❌ Faz 2 |
| 5 | **Konu bazlı duygu analizi** (ABSA, zero-shot) | Her yorumu konu + olumlu/olumsuz etiketler | "Ürün güzel ama kargo kötü" gibi karışık yorumlar | ❌ Faz 2 |
| 6 | **Puan–metin tutarsızlığı** | Yıldızla çelişen yorumları işaretler | [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]] | ❌ Faz 2 |
| 7 | **Dil tespiti ve çeviri** | Yabancı dildeki yorumları aynı konulara bağlar | [[AliExpress yorumları çok dilli]] | ❌ Faz 2 (`langdetect` yüklü) |
| 8 | **Embedding + kümeleme** *(isteğe bağlı)* | Benzer şikâyetleri gruplar, maliyeti düşürür | Konu keşfini doğrulamak için ikinci yöntem | ❌ isteğe bağlı |
| 9 | **Model değerlendirme** (doğruluk, F1) | Etiketleri elle etiketlenmiş örneklemle karşılaştırır | "Modele neden güvenelim?" | ❌ Faz 5 |

## Yapay zekâ OLMAYAN kısımlar
Sunumda bunları "veri hattı" ve "analitik katman" olarak ayrı anlat; yapay zekâ gibi sunma.
- Scraper'lar (web'den veri toplama)
- İçeriksiz yorum filtresi (kural tabanlı, `yorum_filtresi.py`)
- Fırsat skoru (formül / istatistik)

## Karşılaştırma fırsatı
Trendyol'un yorum servisi kendi `aiSummary`'sini ve konu etiketlerini (Paketleme %61 olumlu, Kalite %94 olumlu…) döndürüyor. Bizim konu analizimizi Trendyol'unkiyle karşılaştırmak Faz 5'te ilginç bir doğrulama olabilir. Bkz. [[Trendyol]].
