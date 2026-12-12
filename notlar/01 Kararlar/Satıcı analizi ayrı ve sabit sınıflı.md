---
tags: [karar, satici, adim-5, adim-6]
tarih: 2026-11-25
---
# Satıcı analizi ayrı ve sabit sınıflı

**Karar:** Satıcı ve gönderim deneyimi, konu listesinden bağımsız ayrı bir taramayla analiz edilir (`analiz/satici.py`, tablo `satici_etiketleri`).

**Neden (kullanıcı, 2026-11-25):** Pazara girerken ürün çok iyi olsa da satıcının tutumu tüketiciyi etkiler. Yarattığımız değere satış kanalı zarar verebilir.

**Neden ayrı ve sabit:**
- Konu listeleri LLM tarafından kategori başına keşfediliyor; satıcı konusu bazen "Satıcı İletişimi ve Hediyeler", bazen "Satıcı ve Hizmet" adını alıyor ve sınırları değişiyor. Sabit sınıflar her kategoride aynı olduğu için kategoriler, platformlar ve segmentler karşılaştırılabilir.
- Kod kategoriden bağımsız kalıyor: sınıflar e-ticaretin genelinde geçerli, hiçbir sektöre özgü değil.

**Sınıflar:**
- **Sorunlar:** ilgisizlik ve iletişim, yanlış veya eksik ürün, hasarlı veya kusurlu gönderim, kullanılmış veya açılmış ürün, sahte ürün şüphesi, özensiz paketleme, geç gönderim veya teslimat, iade/değişim/garanti sorunu, ilanla uyumsuz ürün.
- **Olumlu yönler:** hızlı gönderim, özenli paketleme, iyi iletişim, hediye veya not, sorun çözme, ilanla birebir ürün.
- **Memnuniyetsizliğin kaynağı:** yok / ürün / satıcı-gönderim / ikisi.
- **Puan yönlendirme:** yalnızca açık beyan, birebir alıntıyla doğrulanır.

**Analiz (Python, LLM yok):**
- Hizmet fırsat skoru: [[2026-11-23 Boşluk analizi - termos bardak|fırsat skoru]] ile aynı formül. "Satıcı ve gönderim (genel)" satırı ürün konularıyla kıyaslanabilir.
- Platform, segment ve ilan kırılımı.
- Puan etkisi: düşük puanlarda satıcının payı; satıcı yüzünden memnuniyetsiz yorumlar olmasa ortalama ne olurdu.
- Yıldıza yansımayan satıcı şikâyeti.

**Sınırlılıklar:**
- Mağaza adı çekilmiyor; kırılım ilan ve platform düzeyinde. İleride scraper'a satıcı adı eklenebilir.
- `yorum_filtresi` yalnızca hizmeti öven kısa yorumları ("hızlı kargo teşekkürler") kazıma sırasında atıyor. Bu yüzden olumlu satıcı değinileri olduğundan az görünüyor.

Sonuçlar: [[2026-11-25 Hata düzeltmeleri ve satıcı analizi]] · Bulgu: [[Satıcı şikâyetleri yıldıza yansımıyor]]
