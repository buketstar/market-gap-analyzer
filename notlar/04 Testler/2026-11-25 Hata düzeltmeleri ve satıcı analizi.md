---
tags: [test, f1, satici, faz-5]
tarih: 2026-11-25
kategori: termos bardak, spor ayakkabı
---
# 2026-11-25 — F1 hatalarının düzeltilmesi (e2) + satıcı analizi

Kullanıcı istedi: F1'de bulunan 4 hata düzeltilsin. Ayrıca satıcı ayrı analiz edilsin, çünkü ürün iyi olsa bile satıcı
tutumu tüketiciyi ve markayı etkiler.

## Ne değişti
**Etiketleme prompt'u e1 → e2** (`analiz/musteri_sesi.py`, model sabit: **gemini-3.5-flash-lite**, `--yalniz-hafif`):
1. **Genel Memnuniyet:** prompt'ta örnekli kural var. Ayrıca **kod** da uyguluyor: yorumda başka bir konu varsa GM atılıyor (model kurala uymuyordu).
2. **"Kelime yetmez, yargı gerekir":** "Orijinal ürünün kutusu yoktu" orijinallik için olumlu bir yargı değil.
3. **Satıcı:** satıcının hasarlı, sahte ya da yanlış ürün göndermesi, ilgisizliği ve "öne çıksın diye 5★" uyarıları satıcı konusuna ve şikâyet kaynağına giriyor.
4. **Ürünle ilgili:** GM verilen yorum ürünle ilgilidir (kod + prompt). e2'nin ilk halinde model "Güzel ürün" yorumlarını ilgisiz sayıyordu (ayakkabıda doğruluk %98'den %90'a düşmüştü). Düzeltmeden sonra %100.
- Eski etiketler `data/etiket_yedekleri/` altına JSON olarak yedeklendi. Yeni bayrak: `--yeniden-etiketle`. `yorum_etiketleri.etiket_surumu` sütunu eklendi.
- **Konu keşfi k3** (gelecekteki listeler için): konu açıklamaları neyin konuya girmediğini de yazacak; GM'yi LLM değil kod ekleyecek. Mevcut listelere dokunulmadı, yoksa altın standart geçersiz olurdu.

**Yeni modül: `analiz/satici.py`** → [[Satıcı analizi ayrı ve sabit sınıflı]]

## F1: önce → sonra (aynı model, aynı altın standart)
| Ölçüt | Termos e1 → e2 | Ayakkabı e1 → e2 |
|---|---|---|
| Konu mikro F1 | 0,78 → **0,80** | 0,66 → 0,63 |
| Olumsuz konu F1 (fırsat skorunun girdisi) | 0,69 → **0,83** | 0,51 → 0,51 |
| Şikâyet var mı | 0,95 → 0,95 | 0,94 → 0,91 |
| Genel Memnuniyet F1 | 0,53 → **0,73** | 0,34 → 0,26 |
| Satıcı şikâyeti (Adım 5) | — → 0,80 | **0,33 → 0,75** |
| Satıcı şikâyeti (satıcı taraması) | 0,80 | **0,89** |
| Hizmet şikâyeti (satıcı+kargo, tarama) | **0,91** | 0,86 |
| Ürünle ilgili (doğruluk) | %96 → %100 | %98 → %100 |

- Termos kurallarla etiketlendiği için düzeltmeler doğrudan yansıdı. Ayakkabı kurallar gösterilmeden etiketlenmişti (insan GM'yi 61 yorumun 59'unda işaretledi); GM kuralı orada F1'i biraz düşürüyor. Bu beklenen bir sonuç → [[Etiketleme kuralı netliği F1'i değiştirdi]].
- Termos e1'in 30 etiketi 3.6-flash ile yapılmıştı (503 yüzünden). e2 tamamen flash-lite.
- **Sınırlılık (test setine uyum):** Düzeltmeler bu 111 yorumun hatalarına bakılarak yapıldı ve ölçüm aynı yorumlarda tekrarlandı, yani iyileşme iyimser. Kesin kanıt için yeni ve görülmemiş bir örneklem etiketlenmeli.

## Kalan hatalar (termos)
- **Kargo ↔ Paketleme:** termos listesinde *Paketleme* açıklaması "hasarsız ulaşması için paketleme özeni"ni kapsıyor. "Kat kat paketlenmiş" gibi ifadelerde tanıma göre **model haklı**, insan Kargo seçmiş. Kullanıcı etiketleme sayfasında şu sıralardaki yorumlara bakıp karar verecek: **7, 12, 22, 39, 40, 48**. Önceki notta "sorun konu keşfinde" demiştim; o yorum yanlıştı.
- **22 numaralı yorum (697):** e2'de de Orijinallik/olumlu kaldı. Gerçek model hatası.
- "Stanley kalitesi", "Çok güzel duruyo" gibi kısa övgülerde GM ile özellik konusu arasındaki sınır iki taraf için de belirsiz.

## Fırsat skoru (e2)
- **Termos:** Malzeme ve Üretim Kalitesi 100 · Paketleme 68 · **Satıcı İletişimi 59** (önce ilk 4'te yoktu) · Orijinallik 45 · Sızdırmazlık 45
- **Ayakkabı:** Beden ve Kalıp 100 · Kalite ve Dayanıklılık 71 (değişmedi)

## Satıcı analizi sonuçları (s3)
| | Termos | Ayakkabı |
|---|---|---|
| Satıcı/gönderimden söz eden | %51 (olumsuz 10) | %32 (olumsuz 12) |
| En büyük hizmet boşluğu | sahte ürün şüphesi, özensiz paketleme | özensiz paketleme (4/10 ilan) |
| Sorunlu platform | **Hepsiburada %47** (Stanley ilanları) | Hepsiburada %20, n11 %13 |
| Düşük puanlarda satıcı payı | %33 | %28 |
| Satıcı şikâyetinin 4–5★ verilen kısmı | **%86** | %58 |
| Açık puan yönlendirme | 4 (hepsi Stanley · Hepsiburada) | 0 |

→ [[Satıcı şikâyetleri yıldıza yansımıyor]]

## Satıcı taramasının sürümleri
- **s1:** puan yönlendirme 10 yorumda işaretlendi; yalnızca 4'ü açık beyandı (flash-lite, 5★ şikâyetlerin hepsini işaretledi).
- **s2:** kural "yalnızca AÇIK beyan" diye sıkılaştırıldı → hâlâ 9 yorum işaretlendi (model prompt'u dinlemedi).
- **s3:** model işaret koyduğu yorumdan **birebir alıntı** vermek zorunda; kod alıntının yorumda geçip geçmediğini denetliyor (dilden bağımsız) → **4/4 doğru**.
- **Ders:** Hafif model kesin kuralları prompt'la tutturamıyor. Kanıt istemek ve kanıtı kodla doğrulamak işe yarıyor.

İlgili: [[2026-11-25 F1 - termos bardak]], [[2026-11-25 F1 - spor ayakkabı]], [[Prompt Günlüğü]]

## Kullanıcının Kargo/Paketleme kontrolü (20:47–20:55)
Kullanıcı termosun 7, 12, 22, 39, 40 ve 48 numaralı yorumlarına konu açıklamalarıyla birlikte yeniden baktı:
- **#7:** GM çıkarıldı (yorum hizmetten söz ediyor).
- **#12:** Paketleme eklendi. "Yazı" = kişiselleştirme olumlu; "şık" = Tasarım olumlu (20:56).
- **#22:** Kargo yerine **Orijinallik/olumsuz** ("kendi kutusu yok" bir sahtelik şüphesi olarak okundu).
- **#48:** Fiyat/olumlu eklendi.
- **#39, #40:** Kargo'da kaldı ("kargolaması güzeldi" belirsiz).

**Termos son durum:** konu F1 **0,83** (makro 0,86) · ABSA 0,81 · Tasarım 0,73 → 0,78 · olumsuz konu F1 0,83 · şikâyet F1 0,95 · Paketleme 0,70 → 0,76.
**Toplam ilerleme:** konu F1 0,78 → 0,80 (e2) → 0,83 (altın standart kontrolü); olumsuz konu F1 0,69 → 0,83.
