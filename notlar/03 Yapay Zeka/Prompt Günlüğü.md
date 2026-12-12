---
tags: [yapay-zeka, prompt]
guncelleme: 2026-10-19
---
# Prompt Günlüğü

Her prompt değişikliğini burada sürümle kaydet; doğruluk ölçümü geldiğinde hangi sürümün ne kadar iyi olduğunu buradan karşılaştırırız.

## v0 — `canli_analiz.py` (mevcut)
- **Model:** `gemini-flash-latest`
- **Girdi:** 15'erli yorum paketleri
- **Çıktı:** serbest metin rapor (ekrana basılıyor, kaydedilmiyor)
- **Bekleme:** paketler arası 20 sn; 503/429'da 15 sn bekleyip 3 kez deneme

```text
Sen kıdemli bir veri analisti ve ürün geliştirme uzmanısın.
Aşağıda "{urun_adi}" ürünü için yapılmış gerçek müşteri yorumlarının bir kısmı bulunmaktadır.
Bu yorumları inceleyerek kısa ve net bir "Pazar Boşluğu" mini-raporu sun.

1. En Sevilenler (Artılar)
2. Şikayetler (Eksiler)
3. Pazar Boşluğu Fırsatı: Pazara yeni bir ürün sürülse bu eksikler nasıl avantaja çevrilir?

Müşteri Yorumları:
{yorumlar}
```

**Sorunları:** Çıktı yapılandırılmamış (sayılamaz); her paket ayrı rapor, birleştirilmiyor; tek ürün; sonuç kaydedilmiyor.

## v1 — planlanan (Faz 2)
- Konu keşfi promptu: örneklem yorumlar → `{"konular": [{"ad": ..., "aciklama": ...}]}`
- Etiketleme promptu: yorum grubu + konu listesi → her yorum için `{"yorum_id", "dil", "konular": [{"konu", "duygu", "detay"}], "urunle_ilgili": bool, "puan_celiskisi": bool}`

## Temizleme — `analiz/temizleme.py` (Adım 2)
- **Model:** `gemini-3.5-flash` → yedek `gemini-flash-lite-latest` (`analiz/llm.py`, yapılandırılmış JSON, Pydantic şeması `list[UrunKarari]`: `id, ilgili, marka, neden`)
- **Girdi:** bir platformun ürünleri tek istekte (`id: ad`), + varsa **kategori tanımı** ([[Kategori kapsamı kullanıcı tanımıyla belirlenir]])
- **Sürümler:**
  - **t1 (2026-10-20):** "ürün bu kategorinin kendisi mi?" + örnekler (bebek bardağı, araç ısıtıcısı). → 21 alakasız; Morinna 3'lü set ve Cooker 750 ml termos yanlış elendi.
  - **t2:** "aynı türden setler ve kişiye özel baskılılar ilgilidir" eklendi.
  - **t3 (2026-11-23):** "Kategori TANIMI verilmişse kesin kural odur; yoksa kategori adını müşterinin İHTİYACI olarak yorumla (birbirinin yerine alınabilen biçimler ilgili)". Tanımsız çalıştırmada (t3'ün ilk hali) 7 alakasız → Stanley 1,18 L ve Vera 500 ml termos hâlâ yanlış eleniyordu. Tanım eklenince **4 alakasız, hepsi doğru**; model gerekçede tanıma atıf yapıyor ("Kategori tanımına göre 1.5 litre ve üzeri … hariçtir").
- **Ders:** Kapsam sınırı (boyut, kullanım amacı) modelin tahmin edeceği bir şey değil, kullanıcı kararı. Genel ilke + kullanıcı tanımı birlikte en iyi sonucu verdi.

## Müşteri sesi — `analiz/musteri_sesi.py` (Adım 5)
- **Konu keşfi:** tüm örneklem yorumları tek istekte → `KonuListesi{konular:[{ad, aciklama}]}`, 6–12 konu. Kayıtlı liste yeniden kullanılır.
  - **k1:** genel kurallar (kategoriye özgü, ürün dışı deneyim ayrı, fiyat/performans ayrı, ayrık konular) → orijinallik "Malzeme Kalitesi"ne gömüldü.
  - **k2:** + "%5'ten fazla tekrar eden ayrı temayı genel konuya gömme (ör. orijinallik, garanti, koku, beden)". → koku, kişiselleştirme ayrıldı; orijinallik "orjinallik ve kalite" (flash-lite).
- **Etiketleme:** 30 yorum/istek, `list[Etiket]`: `yorum_id, dil, ceviri, urunle_ilgili, konular[{konu, duygu: olumlu|olumsuz|nötr, detay}], sikayet_turu[ürün|satıcı|kargo], acik_istek, puan_celiskisi`. Girdi satırı: `[yorum_id] (puan★) metin`.
  - Çelişki kuralı sıkılaştırıldı: "yalnızca ANA duygu yıldızla zıtsa; küçük eksik anlatan 4–5★ çelişki değil" — flash-lite bir yanlış alarmı sürdürdü.
- Sonuç: [[2026-11-23 Müşteri sesi - termos bardak]]

### 2026-11-24 — spor ayakkabı
- Konu keşfi ilk kez **gemini-3.5-flash** ile (k2 prompt): "Orijinallik" ayrı konu oldu (termosta flash-lite "orjinallik ve kalite" diye birleştirmişti).
- Etiketleme (flash-lite) konu adındaki bağlacı yorumların dilinden kelimeyle değiştirdi: "Rahatlık och Konfor", "Satıcı und Hizmet". Çözüm prompt değil kod: eşleştirme anahtarı bağlaçsız (`konu_anahtari`).

### 2026-11-25 — F1 hatalarına göre düzeltmeler (e2, k3) → [[2026-11-25 Hata düzeltmeleri ve satıcı analizi]]
- **Etiketleme e2:** tek konu kuralı ve açıklama sınırları; "kelime geçmesi yetmez, yargı gerekir"; GM yalnızca özelliğe değinmeyen övgü/yergi için; satıcıyı suçlayan her olumsuzluk satıcı konusuna da girer; genel övgü de ürünle ilgilidir. GM kuralı ve GM ⇒ ürünle ilgili kuralı **kodla** da uygulanıyor.
- **Konu keşfi k3:** açıklamalar neyin konuya girmediğini de yazacak; ürün dışı konuların sınırı (taşıma / paketleme / satıcı tutumu) çizilecek; GM'yi kod ekleyecek.
- **Satıcı taraması s1 → s3** (`analiz/satici.py`): s1'de puan yönlendirme 10 yorumda işaretlendi, 4'ü doğruydu. s2'de "yalnızca açık beyan" denince 9'a indi, model kuralı dinlemedi. s3'te model birebir alıntı vermek zorunda, kod alıntıyı yorumda arıyor → 4/4 doğru.
- **Ders:** flash-lite kesin kuralları prompt'la tutturamıyor. Ya kural kodla uygulanmalı ya da model kanıt göstermeli ve kanıt kodla doğrulanmalı.
