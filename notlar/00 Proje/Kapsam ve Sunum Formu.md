---
tags: [proje, form]
tarih: 2026-10-19
---
# Kapsam ve Sunum Formu

Form dosyası: `C:\Users\Excalibur\Desktop\mis443_presentation_proposal_form.docx`

## Tek cümlelik tanım
Milyonlarca müşteri yorumunu ürün geliştirme ve pazarlama kararlarına dönüştüren, **sektörden bağımsız** yapay zekâ destekli pazar istihbarat platformu.

## Formda taahhüt ettiklerimiz
Bu liste sunumda gösterilmesi gerekenlerin kontrol listesidir. Durumlar için bkz. [[Yol Haritası]].

- [ ] Yalnızca **kategori adı** alan yapay zekâ ajanı (rakipleri bulur, platform ve yorum sayısına karar verir, toplar, analiz eder)
- [ ] **Konu keşfi** — önceden tanımlı liste olmadan
- [ ] **Konu bazlı duygu analizi** — JSON çıktı, `YorumAnaliz` tablosu
- [ ] **Puan–metin tutarsızlığı** tespiti
- [ ] **Dil tespiti ve çeviri**
- [ ] **Fırsat skoru** = şikâyet sıklığı × olumsuzluk oranı × etkilenen rakip sayısı
- [ ] Etkileşimli **dashboard**
- [ ] **İki sektörde** kod değişikliği olmadan canlı demo (ör. termos bardak + maskara)
- [ ] Elle etiketlenmiş örneklemle **doğruluk / F1**
- [ ] Ajan vs. elle araştırma **zaman ve maliyet** karşılaştırması

> [!warning] Formda "six e-commerce platforms" yazıyor
> Kesinleşen platformlar **beş**: Trendyol, Hepsiburada, Amazon, n11, AliExpress. Bkz. [[Platform listesi - Sahibinden çıkarıldı]]. Formu teslim etmeden önce "five" veya "multiple" olarak düzeltin.

## Formun son hali (İngilizce)

**2. Presentation Title**
Market Gap Analyzer: An AI Agent that Discovers Market Gaps from Customer Reviews

**3. Business Problem**
Customers write thousands of reviews daily on platforms like Trendyol, Hepsiburada and Amazon, revealing what they like, what frustrates them and which needs remain unmet, yet companies rarely use this information systematically. Turning reviews into insight is a multi-step process: finding competitors, collecting reviews across platforms, classifying thousands of comments and comparing results. Done manually or through agencies, it takes weeks, so companies analyze only a few products. Star ratings alone mislead. The problem applies to every industry. Automating it cuts weeks of research to minutes (cost), reveals unmet needs that new products can target (revenue), surfaces recurring quality and packaging complaints early (customer experience), and grounds product decisions in category-wide evidence while exposing counterfeit or defect trends (risk).

**4. AI Technique**
The project uses Natural Language Processing with a Large Language Model (Google Gemini), organized as an AI agent. Given only a category name, the agent finds competing products, decides which platforms to use and how many reviews to collect, calls data collection tools for six e-commerce platforms, and continues until it has enough evidence. The model then performs topic discovery, identifying what customers discuss in each category without a predefined list, so the system works in any industry without code changes. Through prompt engineering with structured JSON output, it applies aspect-based sentiment analysis, separating mixed opinions such as "great product, bad shipping." It also flags reviews whose text contradicts the star rating, includes other languages through language detection and translation, and is evaluated against manually labeled reviews using accuracy and F1 score. This approach suits the problem because reviews are unstructured, informal, multilingual and full of slang and typos, where keyword methods fail. A pre-trained language model understands such text without labeled training data (zero-shot) and adapts to new industries without retraining, while the agent scales analysis from one product to an entire category without human intervention.

**5. Expected Results**
The expected outcome is an AI agent that, given only a category name, autonomously finds competing products, collects their reviews from multiple platforms and produces a market gap report. The report will rank complaint topics and unmet needs across competitors, each with a quantitative opportunity score (complaint frequency × negativity × competitors affected) to prioritize recommendations. An interactive dashboard will show complaint distribution, competitor comparison and rating trends over time. To prove generalizability, the same agent will be applied live to at least two industries (e.g., home goods and cosmetics) without code changes. Classification accuracy will be measured against a manually labeled sample, and business value will be estimated by comparing the agent's time and cost with manual market research.

## Neden ürün kategorisi?
Pazar boşluğu tek bir ürünün değil, **bir pazarın** eksiğidir. Pazar = aynı ihtiyacı karşılayan rakip ürünler = kategori.
- **Tek ürün** yalnızca o ürünün sorunlarını gösterir. "Stanley kahve kokusu tutuyor" bir *rakip zayıflığıdır*.
- **Kategori** şikâyetin ne kadar yaygın olduğunu gösterir. "Termosların çoğu koku tutuyor ve hiçbiri çözmemiş" bir *pazar boşluğudur*. Bu ayrımı ancak birden fazla rakibe bakarak yapabiliriz.
- Fırsat skorundaki **"etkilenen rakip sayısı"** çarpanı ancak kategori düzeyinde hesaplanabilir.
- İşletmeler kararı kategori düzeyinde verir ("termos pazarına girelim mi, nasıl bir termos yapalım?").
- Kategori adı sistemin tek girdisi; bu sayede aynı kod her sektörde çalışır (termos → maskara, kod değişmeden).

## Hedef kullanıcılar
Ürün geliştirme ekipleri · pazarlama ekipleri · e-ticaret satıcıları · girişimciler · kalite ve müşteri hizmetleri
