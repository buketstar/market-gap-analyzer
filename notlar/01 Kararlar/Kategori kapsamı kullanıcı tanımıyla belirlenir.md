---
tags: [karar, yapay-zeka]
tarih: 2026-11-23
durum: kabul
---
# Kategori kapsamı kullanıcı tanımıyla belirlenir

**Karar:** Bir kategoriye hangi ürün biçimlerinin girdiği (ör. boyut sınırı) koda yazılmaz; `config/kategori_tanimlari.json` dosyasında kategori başına bir cümleyle tutulur. Temizleme (Adım 2) bu tanımı Gemini'ye "kesin kural" olarak verir. Tanım yoksa genel ilke kullanılır: kategori adı müşterinin **ihtiyacıdır**, birbirinin yerine alınabilen biçimler ilgilidir.

**İlk tanım (kullanıcı kararı):** *termos bardak* = tek kişilik, yanda taşınan termoslar: bardak, mug, tumbler ve yaklaşık 1,2 L'ye kadar kişisel termos şişe (kapağı bardak olan klasik termoslar dahil). 1,5 L ve üzeri kamp/aile termosları, çocuk suluğu, aksesuar hariç.

**Neden:** Trendyol'un en çok satanlarından Cooker 750 ml termos ilk çalıştırmada "bardak değil" diye elendi. Girişimci açısından 750 ml kişisel termos ile termos bardak aynı ihtiyaca rakip. Ama "nerede biter?" (1,2 L? 1,5 L?) modelin değil kullanıcının vereceği bir karar.

**Alternatifler ve neden seçilmedi:**
- *Prompt'a termos örneği yazmak* — kod kategoriye bağımlı olur; formdaki "sektörden bağımsız, kod değişmeden" taahhüdünü bozar.
- *Yalnızca bardak/mug* — pazar liderlerinden biri dışarıda kalır.
- *Tüm termoslar* — kamp termosları farklı ihtiyaç; şikâyet konuları karışır.

**Etkisi:** termosta elenen 7 → 4 (hepsi doğru; Stanley 1,18 L ve Vera 500 ml — Trendyol'da 1.752 değerlendirme — artık pazarda). Ajan (Faz 3) yeni kategoride tanımı kendisi önerip kullanıcıya onaylatabilir.

İlgili: [[2026-11-23 Temizleme - termos bardak]], [[Prompt Günlüğü]], [[Market gap analyzer akışı - 7 adım]]
