---
tags: [test]
tarih: 2026-10-19
kategori: kablosuz kulaklık
yorum-hedefi: 15
---
# 2026-10-19 — Kablosuz kulaklık: üçüncü sektör testi (elektronik)

**Komut:** `python testler\platform_testi.py "kablosuz kulaklık" 15 Trendyol Hepsiburada Amazon n11 AliExpress="wireless earbuds"`
**Kontrol:** `python testler\kontrol.py "kablosuz kulaklık" 10` — elle kontrol kullanıcı tarafından yapılacak ([[Veri doğrulama yöntemi]]).

## Sonuç — kod değişikliği olmadan 5/5 platform
| Platform | Kaydedilen | Süre | Seçilen ürün | Puan dağılımı |
|---|---|---|---|---|
| Trendyol | 15 | 2 sn | Xiaomi Redmi Buds 6 Play (21.039 değerlendirme) | 14×5★, 1×4★ |
| Hepsiburada | 15 | 3 sn | Anker Soundcore R50i (21.128) | 15×5★ |
| Amazon | 15 | 29 sn | Soundcore R50i NC (436) | 9×5★, 1×4★, 4×3★, 1×1★ |
| n11 | 15 | 9 sn | QCY T13 ANC (708) | 12×5★, 2×4★, 1×2★ |
| AliExpress | 15 | 10 sn | A6S TWS (686) — GB konumu | 12×5★, 3×4★ |

## Gözlemler
- **Amazon araması iki kez doğrulama sayfasına takıldı**, `ortak.sayfa_al` sayesinde üçüncü denemede geçti → yeniden deneme gerçekten gerekliymiş.
- **Filtre (n11):** "begendım", "güzel", "sorunsuz", "Çok memnunum" elendi (doğru). Ama "Magazaya hızlı gönderimi için teşekkürler" ve "Ürün çok güzel bir şekilde geldi." geçti → kural tabanlı filtrenin sınırı, [[Açık Sorunlar]].
- **Puan–metin çelişkisi (Trendyol):** "Annem makineye atmış… şuan biri çalışıyor biri çalışmıyor" → **5★**.
- **Amazon puanları daha dağınık** (4×3★): diğer platformlarda yorumlar neredeyse hep 5★. Platformlar arası puan farkı analizde dikkate alınmalı.
- Anker Soundcore R50i hem Hepsiburada'da hem Amazon'da seçildi → platformlar arası karşılaştırma.
- AliExpress yorumları İngilizce, İspanyolca, Portekizce.

## Kontrolden sonra
Kullanıcı isteğiyle üründen bağımsız yorumlar ayıklandı: filtre sıkılaştırıldı (bkz. [[Açık Sorunlar]]), veritabanındaki 5 yorum silindi — bu kategoriden 2'si (n11: "Ürün çok güzel bir şekilde geldi.", "Magazaya hızlı gönderimi için teşekkürler"). n11 ürününde artık 13 yorum var.

## Düzeltilen
- `kontrol.py` "alakalı mı?" kontrolü Türkçe karakterlere duyarlıydı; linkten türetilen "kulaklik" adı "kulaklık" ile eşleşmiyordu. Karakterden bağımsız hale getirildi.

## Elle kontrol sonucu
*(kullanıcı dolduracak)*
- [ ] Trendyol
- [ ] Hepsiburada
- [ ] Amazon
- [ ] n11
- [ ] AliExpress
