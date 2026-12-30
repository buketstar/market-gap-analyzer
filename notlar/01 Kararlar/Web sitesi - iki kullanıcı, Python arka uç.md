---
tags: [karar, web, sunum]
tarih: 2026-11-25
---
# Web sitesi: iki kullanıcı, Python arka uç

**Kullanıcının istekleri (2026-11-25):**
- Sitede bir arama kutusu olsun; şirket yeni bir ürünü siteden kendisi taratabilsin.
- Altyapı bizim Python kodumuz olsun.
- İki kullanıcıya iki ayrı arayüz olsun: ürünü almayı düşünen **tüketici** ve pazara ürün sunacak **şirket**.
- Önyüz **HTML + CSS + JavaScript** ile yazılsın; grafikler Python kütüphaneleriyle hazırlansın; Power BI gerekmiyor.

**Yol:** Streamlit → Dash denendi. Kullanıcı arama ve tarama olmadığı için beğenmedi, ardından HTML/CSS/JS istedi. Sonuç:

| Katman | Teknoloji | Dosyalar |
|---|---|---|
| Arka uç | Python, Flask (JSON API) | `web/sunucu.py`, `web/veri.py` |
| Grafikler | Plotly (Python'da hazırlanır, tarayıcıda plotly.js ile çizilir; plotly.js Python paketinden sunulur, internet gerekmez) | `web/grafikler.py` |
| Önyüz | HTML + CSS + JavaScript (çatı yok) | **`web/index.html`, `web/style.css`, `web/script.js`** (2026-11-30: kullanıcı isteğiyle 8 dosyadan 3'e; sayfalar `#/tuketici`, `#/sirket/<kategori>/<sekme>`, `#/is/<id>`) |
| Analiz kuyruğu | PostgreSQL `analiz_isleri` + `analiz/is_yurutucu.py` | — |

**Nasıl çalışır:**
- **Arama:** analizi olan kategori hemen açılır (Türkçe karakter ve büyük/küçük harf duyarsız). Yoksa kuyruğa iş eklenir. İş yürütücü elle çalıştırdığımız komutları aynı sırayla çalıştırır (tarama → temizleme → ajan → müşteri sesi → satıcı → fırsat); **yeni analiz kodu yok**. Her adım veritabanından doğrulanır, Gemini yoğunsa bekleyip kaldığı yerden devam eder.
- **İlerleme:** `is.html` 3 saniyede bir durumu okur. Sayfa kapatılsa da analiz sürer.
- **Eşzamanlılık:** aynı anda tek iş çalışır (PostgreSQL danışma kilidi), çünkü Amazon tarayıcı profili ve Gemini kotası paylaşılıyor.
- **Canlı veri:** sonuçlar her istekte veritabanından hesaplanır (kategori başına ~0,1 sn); ara tablo yok.

**Tüketici arayüzü:**
- Ürün karneleri: fiyat, platform puanı, incelenen yorumlarda şikâyetsiz oranı, övülen ve şikâyet edilen konular, satıcı uyarıları ve "öne çıksın diye 5★" uyarısı. Fiyat segmentine göre filtre var.
- Kategorinin en çok şikâyet edilen 3 konusu ve "Satıcıya dikkat" notları.
- Bunlar öneri değil, yorumların özeti.

**Şirket arayüzü:**
- Arama kutusu ve isteğe bağlı kapsam alanı ([[Kategori kapsamı kullanıcı tanımıyla belirlenir]]).
- Süren analizler ve analiz edilmiş pazarlar.
- Sekmeler: Özet · Pazar · Fırsatlar · Satıcı · Doğruluk (F1) · Kategorileri karşılaştır; ayrıca "Yeniden tara" düğmesi.

**Güvenlik:**
- Site yalnızca 127.0.0.1'de çalışır; kullanıcı "yalnızca bu bilgisayar" seçeneğini seçti.
- Analiz başlatan istek yalnızca JSON gövdeyle ve aynı kökenden kabul edilir; başka bir sitenin tarama başlatması engellenir.
- Yorum metinleri sayfaya düz metin olarak eklenir, HTML olarak işlenmez.
- Dosya yolu dışına erişim engellidir.

**Görselleştirme kuralları** (dataviz rehberi, renkler doğrulama betiğiyle test edildi):
- Tek seri → tek renk; sıralı segmentler → tek tonlu rampa.
- Çift eksen yok; her grafiğin tablo görünümü var.

**Çalıştırma:** proje klasöründeki **`Market Gap Analyzer.bat`** dosyasına çift tıkla (sunucuyu açar, tarayıcıda siteyi gösterir) ya da `python web\sunucu.py` → http://127.0.0.1:8050

**Sınırlılık:**
- Yeni kategori analizi 15–25 dakika sürer ve günlük Gemini kotasını harcar ([[Gemini kota planı]]).
- Amazon taraması için bir Chrome penceresi açılır.
- İlk gerçek uçtan uca analiz siteden çalıştırıldı (kahve makinası, ~10 dk) → [[2026-11-25 Siteden ilk analiz - kahve makinası]]. Yarım kalan iş, sunucu açılırken kaldığı adımdan sürdürülür.

## Kapsamı değiştir (2026-11-30)
Şirket raporunda **"Kapsamı değiştir"** düğmesi var. Mevcut tanım bir panelde düzenlenir, "Kaydet ve yeniden analiz et" ile yeni bir iş başlar. Boş bırakılırsa kapsam kaldırılır; metin aynıysa iş açılmaz.
- **Temizleme:** önce TÜM kararlar sıfırlanır (yorum kanıtıyla verilenler dahil, çünkü eski tanıma göreydiler), sonra yeni tanımla yeniden değerlendirilir. Yarıda kalırsa yeniden deneme kalanları tamamlar; eski kararla ürün kalmaz.
- **Ajan** ürünleri yeniden seçer; AliExpress sorgusu yeni kapsamla yeniden çevrilir.
- **Kapsam doğrulama:** kararlar `kapsam_kontrolleri.tanim` ile saklanır ve yalnızca aynı tanım için yeniden kullanılır.
- **Kapsam bilgi kutusu (2026-11-30):** arama kutusundaki ve "Kapsamı değiştir" panelindeki kapsam alanının yanında kısa tanım, kulaklık örneği (kablosuz kulak içi → girer; kulak üstü, kablolu, kılıf → girmez; adında tür yazmayan → belirsiz) ve yazma ipuçları var. Bisiklet örnek olarak elendi: vites bilgisi ürün adlarında nadiren yazıyor.

## Premium görünüm ve tam pazar analizi (2026-11-30, kullanıcı geri bildirimi)
- **Renk anlamı:** fırsat = yeşil (#116329), dikkat/risk = kırmızı (#ef6b63), nötr bilgi = mavi.
  - Varsayılan yeşil/kırmızı çifti renk körlüğünde ayırt edilemiyordu (deutan ΔE 4,0); parlaklık farkı büyük çift seçildi (ΔE 14,7).
  - Renk tek başına anlam taşımıyor: ▲/⚠ işaretleri, konum ve etiketler de var.
- **Özet sekmesi:**
  - Yönetici özeti (kurallı cümleler: pazar yoğunluğu, segment, en büyük fırsat, satış kanalı)
  - 6 gösterge: pazar talebi, fiyat aralığı, lider marka payı, ortalama puan, en büyük fırsat, kanal riski
  - **Fırsat haritası:** sıklık × memnuniyetsizlik; bölge = pazar ortancası; renk = fırsat endeksi
  - **Müşteri memnuniyeti haritası:** konu başına memnun / memnun değil
  - En büyük 3 fırsat kartı ve satış kanalı uyarısı
- **Pazar sekmesine** fiyat dağılımı (platform başına kutu grafiği) ve yıldız dağılımı eklendi. Grafiklerde Türkçe sayı biçimi kullanılıyor.
- **F1** yalnızca insan etiketi olan pazarlarda (termos, ayakkabı) sekme olarak görünüyor; karşılaştırma tablosundan kaldırıldı.
- **Giriş ekranı:** marka logosu, koyu marka bandı, kahraman bölümü (canlı sayaçlar: pazar / ürün / yorum), "Kimin için?", "Nasıl çalışır?" (4 adım), son analizler.
- **Kanıt çevirisi** (`analiz/ceviri.py`): etiketleme prompt'u "Türkçeye çevir" dese de model çoğu zaman uymadı (telefon: yorumların hepsi yabancı dilde). Etiketlemeden sonra yabancı dildeki kanıtlar toplu çevriliyor; orijinali `kanit_orijinal`'de saklanıyor. 6 kategoride 165 kanıt çevrildi. Türkçe tespiti yalnızca ğ/ı/ş ve sık Türkçe kelimelere bakıyor ("ç" ve "de" Fransızcada da var).

## Premium palet, tam genişlik, footer (2026-12-01, kullanıcı geri bildirimi)
- Kullanıcı: "somon kırmızı + parlak yeşil amatör", "hepsi yeşil, anlaşılmıyor", "arayüz sayfadan küçük", "footer eksik".
- **Yeni palet** (validate_palette.js'ten geçti): fırsat zümrüt #059669 (kademeler #6fbf9b / #2f9a6e / #047857), risk koyu bordo #9f1239, nötr lacivert #3d5a94 (segment rampası #8ea3c7 / #46659e / #1e3a6b). Gül tonlu parlak kırmızılar (#e11d48, #f43f5e) zümrütle renk körlüğünde ayırt edilemedi (ΔE 0,9–7,3).
- **Fırsat endeksi:** fırsat büyüklüğüne göre üç tonlu yeşil; endeksi 0 olan konularda "şikâyet yok · rakipler güçlü" yazıyor.
- **"Fırsat hangi segmentte?":** skor ısı haritası yerine segment × konu **net memnuniyet** haritası (memnun − memnun değil)/değinme; bordo ↔ gri ↔ zümrüt, hücrede yüzde değeri.
- **Düzen:** içerik 1440 px'e kadar genişliyor; giriş bölümü kenardan kenara; dört sütunlu footer (marka, platform, veri kaynakları, yöntem).

## 2026-12-01 — Fiyat dağılımı grafiği değişti
- Eski: platform başına kutu grafiği (box plot). Tek platformlu pazarda (ör. telefon → yalnız AliExpress) tek bir boş kutu çıkıyor, okunmuyordu (kullanıcı geri bildirimi).
- Yeni: fiyat bantlarına göre ürün sayısı histogramı; çubuklar fiyat segmentine göre lacivert tonlarında (açık = ekonomik, koyu = premium), gösterge segment fiyat aralıklarını yazıyor. Bant genişliği otomatik (1/2/2,5/5 × 10ⁿ, ~10 çubuk). Segment sınırları `analiz/pazar_haritasi.segment_sinirlari` ile aynı (üçte birlikler).
- Dosyalar: `web/grafikler.py` (`fiyat_dagilimi`, `_duzen` artık grafik özel ayarlarının varsayılanı ezmesine izin veriyor), `web/script.js` açıklama metni.
- 6 pazarda ekran görüntüsüyle kontrol edildi, JS hatası yok.

## 2026-12-01 — Segment ısı haritasında %100 sorunu
- Kullanıcı sordu: "%100 neye göre, %98 bile değil". Sebep: hücrelerin çoğu 1–4 yoruma dayanıyordu; 2 yorumun ikisi memnunsa net memnuniyet +%100 çıkıyordu.
- Çözüm: hücrede yüzdenin altında **kaç yoruma dayandığı** yazıyor; renk gücü yorum sayısıyla ölçekleniyor (10+ yorum = tam renk, `GUVENLI_YORUM = 10` @ `web/sunucu.py`). Böylece 1 yorumluk ±%100 hücre soluk kalıyor. Yazılan yüzde gerçek değer, yalnız renk ağırlıklı.
- Aynı düzeltmede "+%11%" çift yüzde işareti hatası giderildi.

## 2026-12-01 — Satıcı sekmesi yeniden tasarlandı
- Geri bildirim: "tüm grafikler kırmızı, tonu kötü, tek tip".
- Yeni grafikler (hepsi Plotly, Python'da):
  - **Halka (donut)** — Düşük puanlar (≤3★) nereden geliyor: ürün (lacivert) / satıcı-gönderim (bordo) / ikisi / belirgin sebep yok (gri), ortada toplam.
  - **Iraksak çubuk** — Hizmet: övgü mü şikâyet mi? Aynı temada solda şikâyet (bordo), sağda övgü (yeşil). Temalar sabit eşleme `HIZMET_TEMALARI` @ `web/sunucu.py` (satici.py SORUNLAR ↔ OLUMLULAR).
  - **Lolipop** — Hizmet boşlukları endeksi; renk ciddiyet kademesi `RISK_KADEME` (#d98a9c / #b84a65 / #8f1d3a, validate_palette --ordinal geçti). Eski grafikte son çubuğun etiketi eksikti, artık hepsi yazılı.
  - **%100 yığılmış çubuk** — Satıcı sorunu nerede: platform + fiyat segmenti satırları; sorunlu / sorunsuz söz / söz yok. Tek platformlu pazarda da segment satırları olduğu için anlamlı.
- 6 pazarda tam sayfa ekran görüntüsüyle kontrol edildi, JS hatası yok.

## 2026-12-01 — Renkli anlamlı palet + sabit grafikler
- Geri bildirim: kaydırırken grafikler yakınlaşıp kayıyordu; her grafikte yeşil/kırmızı şart değil, renkler daha canlı ama anlamlı olsun.
- **Sabit grafikler:** `_duzen` → `dragmode=False`, eksenler `fixedrange=True`; `script.js` → `scrollZoom:false, doubleClick:false`. Playwright testi: tekerlek + sürükleme sonrası eksenler değişmedi.
- **Renk anlamları:** yeşil/kırmızı yalnız iyi–kötü anlatan yerlerde (fırsat endeksi, övgü/şikâyet, memnuniyet haritaları, satıcı sorunu payı, yıldızlar kırmızı→yeşil).
  - Fiyat segmenti her yerde aynı: camgöbeği ekonomik #00b894, mavi orta #257de0, mor premium #8e2fb5 (--pairs all geçti).
  - Düşük puan kaynağı: ürün mavi, satıcı/gönderim turuncu, ikisi erik #b8339a, sebep yok gri.
  - Hizmet boşlukları: her sorun kendi temasının rengi (`HIZMET_TEMALARI` 4. alan): gönderim turuncu, paketleme sarı, iletişim pembe, ilana uygunluk mavi, iade mor, geliş durumu erik.
  - Nötr bilgi (marka payı vb.) mavi #257de0.

## 2026-12-01 — Kırmızı/yeşil tonu 3. kez değişti
- Geri bildirim: koyu bordo + zümrüt "gerçekten kötü duruyor".
- Yeni: RISK mercan #e5534b, FIRSAT deniz yeşili #1f9d8a (CVD ΔE 10,7, normal 28,3, kontrast ≥3:1 — tüm denetimler geçti). Kademeler: fırsat #6dbfb2/#1f9d8a/#14695d, risk #ee9088/#e5534b/#b23a2f (--ordinal geçti). Iraksak harita, yıldız (kırmızı→turuncu→sarı→açık yeşil→yeşil) ve CSS --firsat/--risk aynı tonlara çekildi.

## 2026-12-08 — Emojiler kaldırıldı
- Kullanıcı: "AI emojilerini kaldır". 📈 🛒 👍 👎 ⚠ silindi; "Kimin için?" kartlarında emoji yerine sade çizgi SVG ikon (`ikon()` @ script.js). ★ ✓ ✕ gibi tipografik işaretler kaldı (yıldız puanı ve adım durumu).
- 2026-12-08: Logo işareti büyüteç oldu (merceğin içinde 3 çubuk, ortadaki kısa yeşil = boşluk). Başlık ve footer'da aynı (index.html).
- 2026-12-08: Giriş bölümüne arkada ince çizgi ikon deseni eklendi (çanta, sepet, büyüteç, grafik, yıldız, yorum balonu, etiket, kutu, pasta, kalp, fatura, trend; beyaz %9 opaklık, solda soluk). Kullanıcı Trendyol açılış ekranındaki desen gibi istedi, lacivert renk korundu. style.css sonu (.kahraman-giris::before).
- 2026-12-08 (2): Logo kullanıcının örneğine göre yeniden çizildi: bir dilimi eksik pasta grafik + büyüteç; mercekte eksik dilim yeşil (= bulunan pazar boşluğu).
- 2026-12-08 (3): Logo kullanıcının 2. örneğine göre: büyüteç içinde yükselen çizgi grafik (yeşil, merceğin dışına uzanıyor) + altta 5 çubuk, ortadaki kısa yeşil çubuk = boşluk. Boyut 30→42 px, yazı 1.3rem.
- 2026-12-08 (4): Kullanıcı 'çok karışık' dedi → sade logo: taban çizgisi üzerinde yükselen 4 çubuk (açık mavi çizgi) + önde yeşil büyüteç. Son hali bu.
- 2026-12-08 (5): Sütunlar dolu (açık mavi); yeşil büyüteç sütunların üst kısmında, camı şeffaf (beyaz %14) → sütunlar mercekten görünüyor.
- 2026-12-08 (6): Kullanıcı 'çok kötü, kendine göre güzelleştir' dedi → büyüteç bırakıldı. Yeni logo: mavi→lacivert degrade kare; yükselen beyaz sütunlar, 3. sütun yerinde yeşil kesikli çerçeve = pazardaki boşluk (Gap).
- 2026-12-08 (7): Kullanıcının örneğine (alışveriş sepeti + pasta grafik) göre özgün çizim: beyaz çizgi sepet, arkasında açık mavi pasta, ayrılmış dilim yeşil (= boşluk). Stok görseldeki % işareti ve birebir çizim kopyalanmadı. Son hali bu.
- 2026-12-08: 'Satın almayı düşünenler' kartındaki anlaşılmayan ikon (kareler+çizgi) terazi ikonu oldu (= ürün karşılaştırma); kart ikonları 52px kutu, 30px çizim.
- 2026-12-08: Tüketici kartı ikonu terazi → iki konuşma balonu (müşteri yorumları) — kullanıcı isteği.

## 2026-12-08 — İngilizce dil seçeneği (TR / EN)
- Kullanıcı isteği: sitede İngilizce dil seçeneği. Sağ üstte TR | EN düğmesi; seçim tarayıcıda hatırlanır (localStorage).
- **Sitenin kendi metinleri** (sayfa, başlık, grafik ekseni/göstergesi, tablo sütunu, yönetici özeti cümleleri): kodda yan yana yazıldı — `t("tr","en")` (script.js), `T("tr","en")` (sunucu.py, grafikler.py). index.html'deki sabit metinler `data-en` özniteliğiyle.
- **Veriden gelen metinler** (kategori adları, konu adları, müşteri alıntıları, kapsam gerekçeleri, analiz tanımları): `web/dil.py` `V()` → `data/ceviri_en.json` önbelleği. Sabit sınıflar (segment, satıcı sorunları, kapsam kararı, güven) elle çevrildi (`SABIT`).
- **Önbelleği dolduran araç** `web/ceviri_en.py`: tüm API uçlarını ?dil=en ile (Flask test istemcisi) çağırıp eksikleri toplar, hafif modelle 80'erli paketlerle çevirir. İlk çalıştırma: 459 metin, 6 istek; sonra eksik 0. Yeni analiz bitince iş yürütücüsü o kategori için kendisi çalıştırır (başarısızsa metinler Türkçe görünür, analiz yine biter).
- Bilinçli olarak çevrilmeyenler: ürün adları (mağazadaki gerçek ilan başlıkları), marka adları. Yeni analiz Türk pazaryerlerinde arama yaptığı için İngilizce arayüzde arama kutusunun altında "kategoriyi Türkçe yazın" notu var; mevcut kategoriler İngilizce adıyla da bulunur ("robot vacuum" → robot süpürge).
- Sayı biçimi dile göre: TR 1.000 · 4,18 · %40 / EN 1,000 · 4.18 · 40%.
- Test: 4 pazar × 7 sekme + giriş + tüketici sayfaları EN'de tarandı; ürün adları dışında Türkçe metin kalmadı, JS hatası yok, 390 px'de yatay taşma yok; TR görünüm değişmedi.
- 2026-12-08: Segment ısı haritası — kullanıcı hâlâ az yorumdan çıkan %100'leri beğenmedi → 5'ten az yorumlu hücrede yüzde hesaplanmıyor ve renk verilmiyor; yalnızca 'X memnun · Y değil' + 'az veri' yazıyor (AZ_VERI=5). 5–9 yorum soluk, 10+ tam renk (GUVENLI_YORUM=10).
- 2026-12-08: Dar ekranda grafikler eziliyordu (ısı haritası hücreleri üst üste). Her grafiğin en az genişliği var (520 px; ısı haritası 260+150×segment), sığmazsa kendi kutusunda yana kayıyor, sayfa kaymıyor; o zaman altında 'yana kaydırın' ipucu çıkıyor. 390/700/1100/1600 px'de sayfa taşması yok.
- 2026-12-08: 'Hizmet boşlukları' lolipop → 'iz + kademeli çubuk': 0–100 açık gri iz, üstünde ciddiyete göre mercan tonu (≥60 koyu, 25–59 orta, <25 açık), endeks çubuk içinde kalın, sağda 'X yorum · Y/Z ilan'. Tema renkleri (turuncu/sarı/mor) bu grafikten kalktı (kullanıcı beğenmedi). grafikler.bosluk_cubuk.

## 2026-12-08 — Kurumsal pano: her veriye uygun, birbirinden farklı grafik + tema renkleri
- Geri bildirim: "grafik tipleri birbirine benziyor (hep çubuk), renkler site temasından bağımsız/alakasız; kurumsal dashboard gibi olsun".
- **Renk sistemi site temasından türetildi** (grafikler.py başı): lacivert-mavi rampa = nötr bilgi ve sıralı kategoriler (segment: açık mavi ekonomik → koyu lacivert premium), deniz yeşili = iyi/fırsat, mercan = kötü/risk, gri = yok. Turuncu/sarı/mor/camgöbeği kaldırıldı. Doğrulama: segment rampası --ordinal, lacivert/mercan/deniz yeşili --pairs all geçti.
- **Veri türü → grafik**:
  - Özet: KPI kartları · fırsat haritası (kabarcık/scatter) · memnuniyet (karşılıklı çubuk) · **gösterge (gauge)** "memnun müşteri oranı" (4–5★ payı; <%50 kırmızı, >%70 yeşil bant) · ilk 3 fırsat kartları.
  - Pazar: segment talep payı **halka (donut)** · marka payı **ağaç haritası (treemap)** · **fiyat–puan konumlandırma kabarcık haritası** (x fiyat, y puan, boyut talep, renk segment, ortalama çizgileriyle 4 bölge) · yıldızlar **pazaryeri tarzı yüzde çubukları** (5★ üstte).
  - Fırsatlar: sıralı çubuk (endeks) · ısı haritası (segment × konu).
  - Satıcı: halka (düşük puan kaynağı) · **radar** (hizmet temalarında övgü vs şikâyet; <3 tema varsa karşılıklı çubuğa düşer) · iz + kademeli çubuk (hizmet boşlukları) · %100 yığılmış çubuk (platform/segment).
- veri.pazar_raporu artık ürün başına fiyat/puan/talep/segment döndürüyor (konumlandırma için).
- 6 pazar × 4 sekme TR+EN tarandı, JS hatası yok.
- 2026-12-08: Satıcı grafiklerinde renk yumuşatıldı: risk kademesi #f4b4ae/#ec8078/#e5534b (kahverengimsi koyu tuğla çıkarıldı); %100 yığılmışta 'sorunsuz söz' koyu lacivert yerine açık mavi, 'söz yok' çok açık gri, küçük dilimlerde (<%12) yazı yok (dikey dönen yazı sorunu), sağdaki ayrıntı metni artık kesilmiyor.

## 2026-12-08 — KPI karnesi (scorecard)
- Kullanıcı: "KPI ekleyebilir miyiz — scorecard tarzı".
- Kart yapısı: başlık · durum etiketi (Fırsat / Nötr / Dikkat, yeni ürünle girecek şirketin gözünden) · büyük değer · ne anlama geldiği · değer çubuğu + **diğer analiz edilmiş pazarların ortancası** (dikey çizgi) · "Diğer pazarlar: X". Sol kenar şeridi durum renginde.
- API: `/api/sirket/karne?k=..&sekme=ozet|pazar|firsat` (sunucu.py; tüm pazarların ölçütleri 60 sn önbellekli, ~1 sn).
  - Özet (eski 6 KPI kutusunun yerine "Pazar karnesi"): pazar talebi, lider marka payı, memnuniyetsiz müşteri (1–3★), en büyük fırsatın gücü, satış kanalı riski, rakiplerin ortalama puanı.
  - Pazar: fiyat aralığı (kıyassız; para birimi farklı olabilir), taranan ürün, marka sayısı, ilk 3 marka payı, ortalama puan.
  - Fırsatlar: incelenen konu, şikâyet edilen konu, güçlü fırsat (endeks ≥50), olumsuz değinme oranı.
- Durum eşikleri sabit kurallar (ör. lider payı <%40 fırsat, ≥%70 dikkat; satış kanalı ≥%25 dikkat); kıyas çizgisi bilgi amaçlı.
- 2026-12-08: KPI karnesi (scorecard) kullanıcı beğenmedi ('çok kötü, eski haline döndür, scorecard yapma') → tamamen geri alındı: Özet'te eski 6 KPI kutusu, Pazar/Fırsatlar sekmelerinde KPI yok, /api/sirket/karne ve CSS'i silindi. Tercih: scorecard tarzı kartlar istenmiyor.

## 2026-12-12 — Filtreler: filtre çubuğu + grafiğe tıklayarak filtre
- Kullanıcı: grafikler daha etkileşimli olsun; iki tür filtre de olsun; **az yorum olan kısımlarda filtre olmasın**.
- Boyutlar: segment, platform, marka. Sekmeler: Özet, Pazar, Fırsatlar, Satıcı (Kapsam/F1/Karşılaştır filtresiz).
- **Hesap**: `analiz/firsat.analiz_et(kategori, filtre=None)`, `veri.satici/pazar_raporu/firsat(k, filtre)` — filtre (ürün, segment) → bool; yalnızca uyan ürünler ve yorumları girer, formül aynı, LLM yok (anında). Segment matrisi (talep) taramadan, aynı filtreyle.
- **Az veri kuralı**: `veri.MIN_YORUM = 20` — seçenek, DİĞER seçili filtreler altında en az 20 yorumu varsa listelenir (eski kategorilerde ürün başına 15 yorum → tek ürüne dayanan seçenek çıkmaz). Az veriye dayanan bir öğeye grafikte tıklanırsa filtre uygulanmaz, "yeterli yorum yok" notu çıkar.
- **Filtre çubuğu**: açılır listeler (seçenek yanında yorum sayısı), "Filtreleri temizle", filtreli yorum sayısı. Filtre adreste: `#/sirket/<k>/<sekme>?seg=premium&pl=Trendyol` → sekme değişince korunur, yenilenince/paylaşınca aynı görünüm.
- **Grafiğe tıklama**: sunucu tıklanabilir öğelere `customdata` "seg:…/pl:…/marka:…" koyar — segment halkası dilimi, marka ağaç haritası kutusu, konumlandırma kabarcığı (marka), segment ısı haritası sütunu, satıcı %100 yığılmış satırı (platform/segment). Aynı öğeye tekrar tıklamak filtreyi kaldırır.
- Yeni uç: `/api/sirket/filtreler`. Test: termos (liste, sekme geçişi, temizle, halka tıklama, az veri uyarısı) + 5 pazar × 4 sekme `?seg=ekonomik`, JS hatası yok.
- 2026-12-12: Premium koyu 'Genel bakış' kullanıcı beğenmedi → geri alındı (git revert); site tasarim-oncesi kayıt noktasıyla aynı. Koyu tema/app-shell tasarımı istenmiyor.
- 2026-12-12: Tasarım skill'leri kuruldu (proje .claude/skills/): ui-ux-pro-max (nextlevelbuilder, MIT; yerel arama verisi, Python betikleri) ve impeccable 4.13.8 (pbakaus, Apache 2.0; komutlar: audit, critique, polish, layout, typeset, colorize…). impeccable'ın CLI'si ilk kullanımda GitHub sürümlerinden checksum doğrulamalı bir 'engine' indiriyor. Git dışında tutuluyor.
- 2026-12-12: impeccable audit: 11/20 (Kabul edilebilir). Erişilebilirlik 2, performans 2, tema 2, duyarlılık 3, uygulama bütünlüğü 2. P1: filtre notu kontrastı 3,1:1, risk KPI 4,1:1, başlık atlaması h1→h3, 20 px details hedefleri. Rapor: .impeccable/audit/. Düzeltme yapılmadı (audit yalnızca raporlar).

## 2026-12-12 — impeccable düzeltmeleri uygulandı (11/20 → 18/20)
- Kayıt noktası önce: `denetim-oncesi` etiketi.
- harden: ikincil yazı #64748b → #4f5d73 (≥5,5:1), filtre notu (3,1:1) ve risk KPI (4,1:1) düzeltildi; renkli zeminlerde ikincil yazı o rengin koyu tonundan; başlık sırası h1→h2→h3 (kart başlıkları h2, pazar kartları h3, Yönetici özeti gerçek h2).
- adapt: açılır satırlar (summary) ≥44 px; düğme/seçim/çip yükseklikleri büyüdü.
- optimize: plotly.js index.html'den kaldırıldı, ilk grafikte bir kez yükleniyor (giriş sayfası 4,5 MB indirmiyor).
- document: DESIGN.md (renk, yazı ölçeği, köşe, boşluk belirteçleri + kurallar, kullanıcının reddettikleri dahil). CSS üç katmandan tek katmana birleştirildi; yazı boyutu 7 basamak (--t-xs…--t-3xl), köşe 8/14/999, renkler :root belirteçleri.
- quieter: KPI ve fırsat kartlarındaki 3 px üst çizgi ve risk kartının sol çubuğu kaldırıldı (tam ton kenarlık + ton zemin); kahraman arka plan ışıltısı (radial glow) ve başlık üstü rozet kaldırıldı; "Kimin için" ikonları başlığın yanında.
- typeset: Inter → IBM Plex Sans (site + grafikler); okuma ölçüsü 62ch; text-wrap pretty/balance; grafik içi 11 px → 12 px; ▲/ℹ glifleri ve uzun tire yoğunluğu azaltıldı.
- Sonuç: 7 sayfa + mobilde dedektör bulgusu 0; kaynakta 2 yanlış alarm (footer h4 tahmini, maske saydamlığı). Tüm pazar sekmeleri tarandı, JS hatası yok, 390 px taşma yok.
- 2026-12-12: unslop skill'i kuruldu (heydamir/unslop, CC BY 4.0, Damir Sokolovsky): yapay zekâ üretimi görünen arayüzü sırasıyla boşluk, renk, ikon, metin, yazı, yerleşim, detay, görsel ve hareket katmanlarında düzeltir. Betikleri yalnızca yerel Chrome ile ekran görüntüsü alır.

## 2026-12-12 — unslop (cila modu)
- unslop denetimi: hafif slop → kullanıcı "cila modu"nu seçti (renk, yazı tipi, yerleşim, logo korunur). Kayıt noktası `unslop-oncesi`.
- Yön: Ürün = pazar yorumlarından rakiplerin zayıf noktalarını gösteren analiz aracı; Karakter = sakin, kanıta dayalı, dobra; Dünya = analist masası (lacivert dosya, beyaz rapor, alıntılar); Anlar = fırsat haritası + fırsat kartlarındaki gerçek alıntılar; İmza = logodaki ayrık yeşil dilim.
- Uygulanan: başlık/değer kalınlıkları 650–700 → 600; italik kaldırıldı (alıntılar ve kapsam örneği düz, birincil renk); tüm boşluklar 4 px ızgarasında (6/10/14/18/22 → 8/12/16/20/24); analiz adımlarında ○✓●✕ glifleri yerine durum noktası (boş halka, dolu yeşil, canlı, mercan; ekran okuyucu etiketli), kapsam örneklerinde ✓✕ yerine renkli nokta, "✕ Filtreleri temizle" → "Filtreleri temizle"; giriş başlığı sonundaki nokta kaldırıldı; "yapay zekâ" tekrarları azaltıldı (sayaç "yorum incelendi", footer "pazar araştırma aracı"); düğme bağlantılarında alt çizgi kaldırıldı.
- Öneri olarak bırakılan (uygulanmadı): girişin sağına gerçek veriden ürün önizlemesi; rapor sekmelerinde tek ana grafik + küçük yan grafik hiyerarşisi.

## 2026-12-12 · Claude Haiku 5.5 denemesi
- `analiz/llm.py`'ye `claude_json_iste()` eklendi (model `claude-haiku-5-5`, Pydantic şemalı `messages.parse`). `list[Model]` şemaları sarılıp açılıyor.
- `.env`'de `LLM_SAGLAYICI=claude` olursa tüm `json_iste` çağrıları Claude'a gider; ajan döngüsü (`uret`, function calling) Gemini'de kalır.
- Deneme betiği: `deneme_claude.py`. Bekleyen: kullanıcının `.env`'e `ANTHROPIC_API_KEY` eklemesi (sohbete yapıştırılan anahtarlar kullanılmadı, iptal önerildi).
- 2026-12-12 test: anahtar `.env`'e eklendi, `deneme_claude.py` çalıştı. 6,3 sn, örnek termos yorumundan 3 konu çıktı (sıcak tutma olumlu, kargoda ezilme olumsuz, kapak sızdırma olumsuz), hepsi doğru. Not: yeni Console anahtarları `sk-ant-usr-` ile başlıyor, bu anahtarın süresi 2027-01-11'de doluyor.

## 2026-12-12 · Karar: Gemini bırakıldı, tüm hat Claude Haiku 5.5
- Kullanıcı kararı: "Gemini ile yapmak istemiyorum". `analiz/llm.py` artık yalnızca Claude kullanıyor (`json_iste` = `messages.parse` + Pydantic, `mesaj` = ajan turu). `LLM_SAGLAYICI` anahtarı kaldırıldı.
- Yeniden deneme işini SDK yapıyor (`max_retries=6`, zaman aşımı 180 sn). Bakiye biterse ya da hız sınırı geçmezse `KotaBitti` veriliyor; çağıranlar eskisi gibi ilerlemeyi kaydedip duruyor.
- `musteri_sesi`, `satici`: doğrudan `uret` yerine `json_iste(..., sessiz=True)`. Ajan: Gemini function calling yerine Claude tool use; araç şeması metot imzası ve docstring'den (`arac_tanimi`).
- Test: ajan termosta `--sadece-secim` ile 7 adımda, 17 sn'de 11 rakip seçti, eksik yok (ajan_calismalari #15).
- DİKKAT: Veritabanındaki mevcut etiketler ve slaytlardaki sonuçlar Gemini ile üretildi. Slaytlarda "Gemini" geçen yerler (pipeline, agent) yeniden analiz yapılmadan değiştirilmemeli.
- Eski prototipler (insight_agent.py, canli_analiz.py, test_api.py) 2026-12-12 silindi (git geçmişinde duruyor).

## 2026-12-12 · Gemini ve Claude, aynı 111 insan etiketinde
- `analiz/claude_karsilastirma.py`: elle etiketlenen yorumlar Claude ile yeniden etiketlenip satıcı taramasından geçiriliyor, F1 iki model için yan yana. Her şey tek DB işleminde yapılıp geri alınıyor; sayımlar önce ve sonra aynı (1233 / 2248 / 1098). Claude etiketleri `data/claude_karsilastirma.json`'da.
- Termos (50 yorum), Gemini → Claude: şikâyet var mı 0.95 → 0.91, konu tespiti 0.83 → 0.86, ABSA 0.81 → 0.85, olumsuz 0.83 → 0.75, satıcı taraması 0.80 → 0.80.
- Spor ayakkabı (61 yorum), Gemini → Claude: şikâyet 0.91 → 0.98, konu 0.63 → 0.65, ABSA 0.59 → 0.61, olumsuz 0.51 → 0.58, satıcı taraması 0.89 → 0.73.
- Yorum: modeller benzer aralıkta. Örneklem küçük (0.05 genelde 1–3 yorum). Prompt'lar bu yorumlardaki Gemini hatalarına göre düzeltildiği için Gemini avantajlı.
- Slayt güncellendi (sürüm 14): accuracy (karşılaştırma tablosu), agent (kod artık Claude tool use döngüsü), pipeline (6 pazar Gemini ile, sonrası Claude), cover (teknoloji listesinde Claude).

## 2026-12-12 · Slaytta örnek pazar artık airfryer (sürüm 15)
- Airfryer, Claude ile yapılan ilk tam analiz (iş #5, ajan çalıştırması #16): 143 ürün tarandı, 11 rakip seçildi, 306 yorum (ürün başına en yeni 30), 4 platform.
- Fırsat endeksi: Satıcı ve iletişim 100 (%72 olumsuz, 9/11 ürün), Paketleme 51, Arıza ve sigorta 49, Kullanılmış veya sahte ürün 33, Pişirme performansı 16 (en çok konuşulan konu ama yalnızca %12 olumsuz).
- Satıcı: 1–3★ yorumların %67'si satıcı/teslimat kaynaklı. Satıcı şikâyeti olan yorumların ortalaması 2.3★, olmayanların 4.7★. 10 yorum kullanılmış veya açılmış ürün diyor (11 ilanın 4'ünde).
- Değişen slaytlar: termos.html (airfryer fırsat çubukları), seller, score (örnek hesap 100 × 0.127 × 0.718 × 0.818 = 7.5), markets (7 pazar), data (7 pazar / 771 ürün / 1.024 yorum), product (airfryer ekran görüntüsü), pipeline, agent.
- Problem slaytındaki %86 bilgisi termostan ve slaytta da öyle yazıyor, değişmedi.
- Not: Claude'un satıcı taramasındaki `kanit` alanı birebir alıntı değil, kısa Türkçe özet. Birebir alıntı kontrolü yalnızca puan yönlendirmede ve kapsam dışı bırakmada yapılıyor. Slayttaki alıntı yorum metninin tamamının çevirisi.

## 2026-12-14 · Slaytlara giriş bölümü eklendi (iki deste de 17 slayt)
- Projenin çıkış noktası (kullanıcının görüşü): pazaryerlerinin yapay zekâ yorum özetleri yetersiz, ürünü satın aldırmaya yönelik ve satıcı taraflı.
- Yeni slaytlar: `aiozet` (iki gerçek özet ekran görüntüsü: biri yalnızca övgü, diğerinde olumsuzlar tek cümlede), `yaklasim` (pazaryeri özeti ile MarketGap Analyzer karşılaştırma tablosu), `asamalar` (Ekim veri toplama → Kasım pazar haritası, yapay zekâ analizi, doğrulama → Aralık ürün ve Claude'a geçiş).
- Yeni sıra: kapak, aiozet, yaklasim, problem, asamalar, pipeline…
- PDF'ler masaüstünde yeniden üretildi: `MarketGap Sunum/MarketGap_Sunum_EN.pdf` ve `_TR.pdf`.
- 2026-12-14: GitHub hazırlığı — README ve .env.example eklendi; pandas, langchain, playwright-stealth requirements'tan çıktı (kodda yok); eski SQLite .db, kişisel PDF ve .obsidian takipten çıkarıldı (yerelde duruyor). Depo adresi bekleniyor.
- 2026-12-21: GitHub'a yüklendi (private): github.com/buketstar/market-gap-analyzer, dal main.

- 2026-12-31: Depo **public** yapıldı (hoca slayttaki linkten görebilsin). Öncesinde geçmiş `git filter-branch` ile temizlendi: kariyer rehberi PDF, eski SQLite `.db` dosyaları ve `.obsidian/` tüm commitlerden silindi (yerelde duruyorlar). Geçmiş tarandı: gerçek anahtar/şifre yok, commit e-postası `proje@localhost`. Son slayta `github.com/buketstar/market-gap-analyzer` eklendi, iki PDF yeniden üretildi.
