---
tags: [karar, yapay-zeka, kota]
tarih: 2026-11-23
durum: kabul (1–3 uygulandı, 4–5 Adım 5'te)
---
# Gemini kota planı

**Sorun (ölçüldü, 2026-11-23):** Ücretsiz kademede **gemini-3.5-flash günde 20 istek** (model başına, proje başına; hata: `GenerateRequestsPerDayPerProjectPerModel-FreeTier`, "retry in 21h"). Ajanın her turu 1 istek → üç ajan çalıştırması günlük hakkı bitirdi. flash-lite aynı gün 24+ istekte kota hatası vermedi (sınırı daha yüksek). Kısıt **yorum sayısı değil, istek sayısı**.

**Plan:**
1. **Günlük kotayı tanı** ✅ — `llm.uret`: "per day" 429'unda beklemek yerine modeli o çalıştırmada bir daha denemez, yedeğe geçer; hepsi bittiyse `KotaBitti` → çağıran ilerlemeyi kaydedip durur (ajan seçimleri kaydediyor). Sahte istemciyle test edildi.
2. **İşe göre model** ✅ — `HAFIF_ONCE` (flash-lite önce): çok istek atan işler (ajan döngüsü, toplu etiketleme). Güçlü model az istekli zor işlere (konu keşfi, temizleme) kalır.
3. **Sayaç** ✅ — her başarılı istek `data/llm_kullanim.json`'a (gün → model → sayı); `llm.bugunku_kullanim()`.
4. **Toplu etiketleme** (Adım 5) — bir istekte 30–40 yorum: 120 yorum ≈ 3–4 istek, 1.000 yorum ≈ 25–30.
5. **Kaldığı yerden devam** (Adım 5) — sonuçlar `yorum_analizleri`'ne; yalnızca etiketsiz yorumlar gönderilir.

**Alternatif:** API anahtarına faturalandırma açmak (sınırlar çok yükselir, flash-lite ile birkaç yüz yorumun maliyeti çok düşük — güncel fiyat Google'dan kontrol edilmeli). Kullanıcı kararı; 1–5 ile ücretsiz kotayla ilerlenebiliyor.

**Demo:** canlı demo önceden toplanmış ve etiketlenmiş veriyle (kota riskine karşı).

İlgili: [[Araştırma ajanı - Adım 4]], [[Açık Sorunlar]], [[Prompt Günlüğü]]

## Çoklu anahtar (2026-11-24) ✅
`.env`'e `GEMINI_API_KEY_2`, `GEMINI_API_KEY_3`… eklenebilir. `llm.uret`: bir anahtarda bir modelin günlük kotası dolunca aynı model sıradaki anahtarla denenir; yoğunluk (503) anahtara değil modele bağlı olduğu için o durumda anahtar değiştirilmez, sıradaki modele geçilir/beklenir. Hepsi doluysa `KotaBitti`. Sahte istemcilerle 3 senaryo test edildi. **Not:** kota proje başına — yedek anahtarlar farklı Google hesaplarından/projelerinden olmalı.
Ayrıca 503 beklemeleri 10/30/60/120 sn'ye uzatıldı (2026-11-23 gecesi flash-lite dakikalarca yoğundu).
