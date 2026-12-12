---
tags: [karar, mimari]
tarih: 2026-10-20
durum: kabul
---
# Market gap analyzer akışı — 7 adım

**Karar:** Sistem "isme göre ürün arayıp yorum çeken" bir araçtan, girişimciye **pazar haritası → boşluk → yol haritası** veren bir analizciye dönüşüyor. (Kullanıcı onayı: 2026-10-20)

## Neden değişti
Eski akış: `kategori → her platformda ilk 5 sonuç → en çok değerlendirmeli 1 ürün → 15 yorum`
1. **Seçim tek kurala dayanıyordu** (en çok değerlendirme) → hep pazar lideri (4×Stanley, 4×L'Oréal Telescopic); ekonomik/orta segment görünmüyordu; alakasız sonuçlar (çorap, forma, köpek şişesi) ayıklanmıyordu.
2. **Pazar bilgisi yoktu** — fiyat, marka, segment, talep hacmi.
3. **Yorumlardan karar çıkmıyordu.**

## Girişimcinin soruları → sistemin çıktısı
| Soru | Çıktı |
|---|---|
| Bu pazarda kimler var? | Pazar haritası: rakipler, markalar, fiyat segmentleri, puan, talep (yorum hacmi) |
| Müşteriler neyi önemsiyor? | Kategoriye özgü konular |
| Neyden şikâyet ediyorlar, kim çözememiş? | Konu × rakip şikâyet tablosu |
| Ne istiyorlar ama kimse sunmuyor? | Açık istekler ("keşke … olsaydı") |
| Fırsat nerede, ne kadar büyük? | Fırsat skoru + segment matrisi (talep × memnuniyet) |
| Ne yapmalıyım? | Olmazsa olmazlar, farklılaşma, fiyat konumu, riskler, müşterinin kelimeleriyle mesaj |

## 7 adım
1. **Pazar taraması** — her platformda 20–30 ürün: ad, marka, fiyat, puan, değerlendirme sayısı (arama sayfalarından; yapay zekâ yok)
2. **Temizleme** — alakasız ürünleri ele (LLM: "bu ürün <kategori> mi?"); aynı ürünü platformlar arasında birleştir
3. **Segmentleme** — fiyata göre ekonomik / orta / premium
4. **Rakip seçimi** — her segmentten en çok yorumlu 2–3 ürün → temsilî örneklem. **Ajanın karar verdiği yer** (hangi platform, kaç yorum, veri yeterli mi)
5. **Müşteri sesi** — konu keşfi → konu bazlı duygu → açık istekler → şikâyet türü (ürün / satıcı / kargo)
6. **Boşluk analizi** — fırsat skoru (konu) + segment matrisi
7. **Yol haritası raporu** — her öneri yorum alıntısıyla desteklenir

## Forma etkisi
Formdaki tüm taahhütler korunuyor. Eklenen: pazar haritası, segmentleme, açık istekler → "market gap report" vaadini güçlendiriyor, formu değiştirmeyi gerektirmiyor.

İlgili: [[Mimari]], [[Yol Haritası]], [[Ajan araştırmayı yönetir, analiz sabit hattır]]
