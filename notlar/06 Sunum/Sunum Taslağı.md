---
tags: [sunum]
guncelleme: 2026-10-19
---
# Sunum Taslağı

> Taslak. Her slayt için kanıt notunu bağla; boş kalanlar henüz yapılmadı demektir.

1. **Başlık** — Market Gap Analyzer: An AI Agent that Discovers Market Gaps from Customer Reviews
2. **Problem** — Yorumlar değerli ama sistemli kullanılmıyor; araştırma çok adımlı ve haftalar sürüyor; yıldızlar yanıltıcı → [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]
3. **Neden her sektör** — Sistem ürünü değil müşteri sesini analiz eder; değişen tek şey konular → [[Kapsam ve Sunum Formu]]. Kanıt: 4 sektörde aynı kod; yorumlarda öne çıkan konu her sektörde farklı (termos: sıcak tutma · maskara: topaklanma · kulaklık: ses/mikrofon · ayakkabı: kalıp/beden)
4. **Çözüm / mimari** — kategori adı → ajan → analiz hattı → rapor → [[Mimari]], [[Ajan araştırmayı yönetir, analiz sabit hattır]]
5. **Veri toplama** — 5 platform, ortak arayüz, gerçek puan + tarih → [[Ortak scraper arayüzü]]; zorluklar: [[AliExpress sonuçları teslimat ülkesine bağlı]], n11 Cloudflare, Amazon girişi
6. **Yapay zekâ teknikleri** → [[Yapay Zeka Teknikleri]]
7. **Canlı demo 1** — termos bardak *(Faz 3–4 sonrası)*
8. **Canlı demo 2** — maskara, aynı kod *(Faz 3–4 sonrası)*
9. **Sonuçlar** — konu sıralaması, fırsat skorları, dashboard *(Faz 2–4)*
10. **Doğruluk** — F1 vs. elle etiketleme *(Faz 5)*
11. **İş değeri** — zaman/maliyet karşılaştırması *(Faz 5)*
12. **Sınırlar ve etik** → [[Olası Sorular]]
13. **Sonuç**

## Demo planı
- Canlı demoda engellenme ve Gemini kotası riski var → **ana demo önceden toplanmış veriyle**, küçük bir parça (1 platform, 15 yorum) canlı.
