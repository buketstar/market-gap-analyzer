---
tags: [test, adim-2]
tarih: 2026-11-23
kategori: termos bardak
---
# 2026-11-23 — Temizleme (Adım 2) — termos bardak

**Komutlar:**
```
python analiz\pazar_haritasi.py "termos bardak" --tara AliExpress="thermos mug"   # yeni tarama
python analiz\temizleme.py "termos bardak" --yenile                              # Adım 2
python analiz\pazar_haritasi.py "termos bardak"                                  # temizlenmiş harita
```
Önce [[2026-11-23 Platform kodu kontrolü]]'ndeki düzeltmeler yapıldı; termos pazarı yeniden tarandı (5 × 30 ürün). Yedek: `data/market_intelligence.yedek-2026-11-23.db`.

## Tarama — boş alanlar (5 × 30)
| Platform | Puan boş | Değerlendirme boş | Fiyat boş |
|---|---|---|---|
| Trendyol | 0 | 0 | 0 |
| Hepsiburada | 0 | 0 | 0 |
| Amazon | 2 | 2 | 2 |
| n11 | 2 (0 değerlendirmeli) | 0 | 0 |
| AliExpress | 13 (hepsi 0 değerlendirmeli) | 0 | 0 |

## Temizleme sonuçları (üç çalıştırma)
| | Alakasız | Not |
|---|---|---|
| 2026-10-20 (eski tarama, prompt t1) | 21 | Morinna set, Cooker 750 ml yanlış elendi |
| 2026-11-23, tanımsız | 7 | Stanley 1,18 L, Vera 500 ml yanlış elendi; AliExpress adında `\u0026` |
| 2026-11-23, **kategori tanımıyla** | **4** | hepsi doğru |

Son çalıştırmada elenenler: X&W Sanrio çocuk suluğu (AliExpress) · NPO 1,5 L (Amazon) · Stanley 1,9 L klasik (Hepsiburada) · Stevig 1,5 L kamp termosu (Trendyol). n11: 0.

**Varyant birleştirme:** 14 ürün, 7 grup (6'sı Hepsiburada'da). Yeni kural (≥10 değerlendirme + ilk 3 kelime aynı) n11'deki 2 değerlendirmeli yanlış birleşmeyi bir daha üretmedi.

## Temizlenmiş pazar haritası
| Platform | Ürün (30'dan) | Not |
|---|---|---|
| AliExpress | 29 | |
| Amazon | 26 | 1 alakasız, 1 varyant (+2 fiyatsız) |
| Hepsiburada | **17** | 12 varyant → [[Renk varyantları talebi 2,4 kat şişiriyor]] |
| Trendyol | 29 | Vera Hediye 1.752 ile orta segment lideri |
| n11 | 30 | |

## Bu oturumda yapılan değişiklikler
- `urunler.taramada_goruldu` sütunu + `platformlar.guncel_tarama()` → harita ve temizleme yalnızca **her platformun son taramasını** kullanır (eski taramadan kalan 143 ürün silinmedi, karışmıyor).
- `config/kategori_tanimlari.json` + prompt t3 → [[Kategori kapsamı kullanıcı tanımıyla belirlenir]]
- AliExpress başlıkları JSON kaçışından çözülüyor (`json_metin`); 2 kayıtlı ad düzeltildi.
- `pazar_haritasi.py` alakasızları atlıyor, varyant grubunu bir kez sayıyor; eski kaba "adında kategori geçmiyor" uyarısı kaldırıldı.

- Markasız etiketler ("Diğer", "Genel Markalar") artık taramada da marka sayılmıyor (`platformlar.MARKASIZ`); kayıtlı 4 ürünün bağlantısı kaldırıldı.

## Kalan küçük sorunlar
- Varyantların fiyatı farklı olabilir; harita temsilcinin fiyatını kullanıyor.

## Sonraki adım
Adım 3–4: segmentlere göre rakip seçimi (ajanın karar noktası). Bkz. [[Yol Haritası]].
