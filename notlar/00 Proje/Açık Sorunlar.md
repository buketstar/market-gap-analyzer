---
tags: [proje, acik-soru]
guncelleme: 2026-10-19
---
# Açık Sorunlar

- [x] **Varyant tekrarı pazar haritasında talebi şişiriyor** *(2026-11-23 çözüldü)* — Adım 2 varyant grubu; harita grubu bir kez sayıyor. [[Renk varyantları talebi 2,4 kat şişiriyor]]
- [x] **Pazar taramasında alakasız ürünler** *(2026-11-23 çözüldü)* — Adım 2'de LLM + kategori tanımı; termosta 4 alakasız, hepsi doğru.
- [x] **Marka eksik** *(2026-11-23 çözüldü)* — Adım 2'de başlıktan çıkarılıyor; "Diğer"/"Genel Markalar" marka sayılmıyor.
- [ ] **Eski taramalar kategoride duruyor** — 2026-10-20 taramasından 143 termos ürünü hâlâ `kategori = termos bardak`. `guncel_tarama()` sayesinde haritaya ve temizlemeye girmiyor; ama `kategori` alanıyla doğrudan sorgulayan eski araçlar (`testler/kontrol.py`, `canli_analiz.py`) hepsini görür.
- [x] **Ajan ana pazarda yalnızca 2 platform seçti** *(2026-11-23 çözüldü)* — `EN_AZ_PLATFORM = 3` kuralı + `bitir` koruması. Kayıtlı örneklem için gerçek çalıştırma tekrarlanmalı.
- [ ] **Ajan seçimi tekrarlanabilir değil** — temperature=0'a rağmen çalıştırmalar farklı seçti (kota → yedek model). Seçim günlüğe ve tabloya yazılıyor; analiz kayıtlı örneklemle yapılmalı.
- [ ] **Gemini ücretsiz kotası** — gemini-3.5-flash günde 20 istek. Plan ve uygulanan 3 önlem: [[Gemini kota planı]]. Kalan: Adım 5 toplu etiketleme + kaldığı yerden devam.
- [ ] **Yeni kategoride kategori tanımı yok** — tanım yoksa genel "ihtiyaç" ilkesi kullanılıyor. Ajan (Faz 3) tanımı önerip kullanıcıya onaylatmalı. [[Kategori kapsamı kullanıcı tanımıyla belirlenir]]
- [ ] **AliExpress fiyatı GBP** — segmentler platform içinde hesaplandığı için sorun değil; platformlar arası fiyat karşılaştırması için kur gerekir.

- [ ] **Formdaki "six platforms"** → beş platform. Bkz. [[Platform listesi - Sahibinden çıkarıldı]]
- [x] **AliExpress ürün adları kaydedilmiyordu** *(2026-10-19 çözüldü)* — sayfadaki `<title>` boş geliyor; ad artık `og:title` etiketinden okunuyor (`urun_adi_bul`). Eski 4 kayıt düzeltildi.
- [x] **Kategori adı tutarsızdı** *(2026-10-19 çözüldü)* — test aracı artık kategori adını arama sorgusundan ayırıyor: `platform_testi.py "termos bardak" 15 AliExpress="thermos mug"`. "thermos mug" kayıtları "termos bardak" yapıldı. Ajan da aynı kuralı izleyecek: **kategori sabit, sorgu platforma göre değişebilir.**
- [ ] **Aramada alakasız ürünler** — Spor ayakkabıda Hepsiburada'nın ilk sonucu çorap, n11'de sırt çantası ve forma çıktı (seçilmediler, ama ajan bunları ayırt etmeli). AliExpress'te üç kez görüldü: termosta köpek su şişesi (ürün 36), maskarada fırça seti (41) ve kirpik yapıştırıcısı (43). Üçünün de kategorisi boşaltıldı, analize girmiyor. Asıl neden yanlış teslimat ülkesiydi; GB'ye geçince maskarada gerçek ürünler geldi ([[AliExpress sonuçları teslimat ülkesine bağlı]]). Yine de ajan, yorum çekmeden önce ürün başlığının kategoriyle ilgisini kontrol etmeli; uygun ürün yoksa platformu atlamalı (Faz 3).
- [ ] **Termos AliExpress verisi US konumuyla çekildi** (ürün 37). GB ile daha bol yorumlu ürünler var; istenirse yenilenebilir.
- [x] **Aynı ürün iki çalıştırmada** *(2026-11-23 kodda çözüldü)* — Hepsiburada L'Oréal Telescopic'te 24 yorum (9 + 15). `yorum_cek` hedefi "yeni yorum" sayıyordu; artık **ürün başına toplam**: kayıtlıları sayıp yalnızca eksik kadarını çeker. Eski fazlalıklar veritabanında duruyor → analizde ürün başına üst sınır yine uygulanmalı. ([[2026-11-23 Platform kodu kontrolü]])
- [x] **n11 puanı çoğu üründe boştu** *(2026-11-23 çözüldü)* — 27/30 → 2/30. Bkz. [[n11]].
- [ ] **Termos pazar taramasındaki n11 puanları eski** — veritabanındaki 30 n11 ürünü eski kodla kaydedildi; Adım 2'yi yeniden çalıştırmadan önce `pazar_tara("termos bardak", yenile=True)` ile yenilenmeli.
- [x] **Üründen bağımsız yorumlar sızıyordu** *(2026-10-19 sıkılaştırıldı)* — "Magazaya hızlı gönderimi için teşekkürler", "Ürün çok güzel bir şekilde geldi." gibi. Filtreye mağaza/gönderi/sipariş/memnun kökleri, "… bir şekilde geldi" kalıbı ve güçlü ürün sinyalleri ("sahte", "arızalı") eklendi. 28 örneklik regresyon testi: `python testler\filtre_testi.py` → 28/28. Kayıtlı 5 yorum silindi.
- [ ] **Filtre hâlâ kural tabanlı** — "eşim beğendi", "bir sorun yaşamadık" gibi belirsiz ama ürünle ilgili kısa yorumlar kalıyor (bilinçli: ürün hakkında görüş). Kalıplar her yeni kategoride sızabilir; Faz 2'de LLM her yoruma `urunle_ilgili` etiketi vererek ikinci bir eleme yapacak.
- [ ] **canli_analiz.py kota beklemesi** — `canli_analiz.py` istekler arasında 20 sn bekliyor (ücretsiz kota). 100 yorumla canlı demo yavaş olabilir; demo önceden toplanmış veriyle yapılmalı.
- [ ] **Engellenme riski** — Trendyol yorum servisi testlerde geçici 429 verdi; n11 arada Cloudflare doğrulaması gösteriyor. `ortak.istek_at` bekleyip yeniden deniyor. 100 yorumda tekrar test edilmeli.
- [ ] **Eski test verisi** — veritabanında kategorisiz eski ürünler var (Flormar maskara, Nike çanta, AirPods, ruj…). Analizde yalnızca `kategori` dolu ürünler kullanılmalı.
- [ ] **Sahibinden scraper dosyası** duruyor ama kullanılmıyor; silinebilir.
- [x] **`testler/platform_testi.py` içe aktarılınca çalışıyordu** *(2026-11-23 çözüldü)* — `main()` + `if __name__ == "__main__"`. Korumasız kalanlar (`filtre_testi`, `filtre_uygula`, `kontrol`) yalnızca okuyor / `--sil` istiyor.
- [ ] **Eski scraper dosyaları yeni şemayla uyumsuz** — `sahibinden_scraper.py`, `tws_scraper.py` eski alanları (`Urun(platform=…)`) kullanıyor; kullanılmıyorlar, silinebilir.
