# Site üzerinden sunum akışı (~15 dk)

Fikir: Site sonucu gösteriyor, kod da o sonucun nasıl çıktığını. Her sekmeden sonra ilgili kod dosyasına kısa bir geçiş yap. Ayrı bir "kod bölümü" yok, kod demonun içine yayılıyor.

## Sunumdan önce (10 dk önce)

- `Market Gap Analyzer.bat` dosyasına çift tıkla. Küçük sunucu penceresini **kapatma**.
- Tarayıcıda **TR** seçili olsun, `Ctrl+0` ile yakınlaştırmayı sıfırla, gerekirse `Ctrl+` ile büyüt.
- Sekmeleri önceden aç: ana sayfa, `#/sirket/airfryer/ozet`, `#/tuketici/airfryer`.
- VS Code'da 4 dosya açık olsun: `is_yurutucu.py`, `arastirma_ajani.py`, `satici.py`, `firsat.py` (+ `database.py`).
- İnternet sadece yeni analiz başlatmak için gerekli; mevcut raporlar bilgisayardaki veritabanından geliyor.

---

## 0. Problem: slayt (2 dk)

Sadece iki slayt: **pazaryeri YZ özetleri** (ekran görüntüleri) ve **senin yaklaşımın** (karşılaştırma tablosu).
> "Pazaryerlerindeki YZ özetleri satın aldırmaya yönelik: olumsuzlar tek cümle, sayı yok, sorun üründe mi satıcıda mı belli değil. Ben aynı yorumları pazara girmek isteyen bir şirket için okuyan bir sistem yaptım. Şimdi çalışan hâlini göstereyim."

## 1. Ana sayfa (30 sn)

- Üstteki sayılar: **8 pazar, 915 ürün, 1.314 yorum** analiz edildi.
- "Kimin için?": iki kullanıcı var: pazara girecek şirket ve satın almayı düşünen tüketici.
- "Nasıl çalışır?": 4 adım (pazarı tarar → rakipleri seçer → müşteriyi dinler → boşluğu raporlar).

→ **Kod (30 sn):** `is_yurutucu.py:37`: "Bu 4 adımın arkasında 7 adımlık bir hat çalışıyor."

## 2. Şirket sayfası (30 sn)

- Arama kutusu: "Bir kategori adı yazıyorum, gerisi otomatik."
- "Kapsam (isteğe bağlı)": hangi ürünlerin analize gireceğini kullanıcı tarif edebiliyor.
- Analiz edilmiş pazarlar: her kartta en büyük fırsat yazıyor.
- "Yeni bir analiz 15–40 dakika sürdüğü için hazır bir pazardan, airfryer'dan göstereceğim."

## 3. Airfryer › Özet (3 dk): ana sahne

**Yönetici özeti:** dört cümleyi oku, en önemlisi son ikisi:
- En büyük fırsat "Satıcı ve iletişim": bahsedenlerin %72'si memnun değil, 11 ürünün 9'unda şikâyet var.
- Düşük puanların %67'sinde sorun satıcı ya da gönderim.

**Kartlar:** pazar talebi, fiyat aralığı, lider marka (Philips %38), ortalama puan 4,63★. "Puan 4,6 ama yorumların içine bakınca tablo farklı."

**Fırsat haritası:** eksenleri anlat:
> "Sağa gittikçe konu daha çok konuşuluyor, yukarı çıktıkça müşteri daha memnuniyetsiz. Yeşil bölge: çok konuşulan ve memnuniyetsiz konular, yani fırsatlar."

**Müşteri memnuniyeti haritası:** "Pişirme performansında 49 memnun, 7 memnun değil: ürün iyi. Satıcı ve iletişimde 28 memnun değil, 10 memnun: sorun kanalda."

**En büyük 3 fırsat:** alıntılar gerçek müşteri cümleleri: "Her iddianın arkasında birebir yorum var."

**Filtre gösterisi (önemli, etkileşim burada):** Segment → **premium** seç. Sayılar değişiyor.
> "Talebin %74'ü premium segmentte ve memnuniyetsizlik de en çok orada. Grafiklere tıklayarak da filtreleyebiliyorum."

Sonra filtreyi **Tümü**'ne geri al.

## 4. Fırsatlar sekmesi (1,5 dk) → fırsat skoru kodu

- Endeks grafiğinde bir çubuğun üzerine gel: açıklamada formül yazıyor (sıklık × olumsuzluk × yaygınlık).
- Tabloda Satıcı ve iletişim: skor 7,5 → endeks 100.

→ **Kod (1,5 dk):** `firsat.py:54`: formül + "neden çarpma".

## 5. Satıcı sekmesi (2 dk) → satıcı kodu

- **%67:** 1–3 yıldızlı yorumların %67'si satıcı/gönderim kaynaklı (halka grafik).
- Halkanın altındaki cümle: "Sadece satıcı yüzünden memnuniyetsiz yorumların ortalaması 2,33★. Bu yorumlar olmasa ürünün puanı 4,69★ olurdu."
- **Hizmet boşlukları:** en büyüğü "hasarlı veya kusurlu gönderim" (8/11 ilan).
- **Satıcı sorunu olan ilanlar** tablosu: "Xiaomi'nin Hepsiburada ilanında 30 yorumun 14'ünde satıcı sorunu var. Aynı ürün, kanal yüzünden puan kaybediyor."
- "Açık puan yönlendirme: 0": "Model iddia etse bile birebir alıntı yoksa saymıyorum."

→ **Kod (1,5 dk):** `satici.py:56` şablon, `:103` alıntı kontrolü.

## 6. Kapsam kontrolü sekmesi (1 dk) → ajan kodu

- Ajanın seçtiği ürünler: platform, segment ve karar (uygun / belirsiz / kapsam dışı).
- "Ajan rakipleri her fiyat segmentinden ve en az 3 platformdan seçti. Sonra her ürünü yorumlarıyla kontrol ettim; kapsam dışı çıkanı ajan değiştirdi."
- Özet sekmesindeki **"Bu ürünler nasıl seçildi?"** açılır kutusu da aynı şeyi anlatıyor.

→ **Kod (2 dk):** `arastirma_ajani.py:296`: döngü, araçlar, kurallar.
→ **Sorulursa:** `database.py:60` ve `:345`.

## 7. Doğruluk (F1) sekmesi (1 dk)

Bu sekme sadece **termos bardak** ve **spor ayakkabı**'da görünüyor, çünkü 111 elle etiketlenen yorum o pazarlardan. Şirket sayfasından termos bardağı aç ve **Doğruluk (F1)** sekmesine geç.
> "Modele güvenip güvenemeyeceğimi ölçtüm: yorumları modelin cevabını görmeden kendim etiketledim. Termosta şikâyet tespitinde F1 0,95, konu tespitinde 0,83."

**Dikkat:** Bu sekmedeki sayılar veritabanındaki etiketlerden, yani **Gemini** döneminden geliyor (termos: 0,95 / 0,83 / ABSA 0,81). Claude ile aynı yorumlarda ölçtüğünde sonuçlar aynı aralıktaydı (termos: 0,91 / 0,86 / ABSA 0,85). Hoca "bu hangi model?" derse bunu söyle.

## 8. Kategorileri karşılaştır (30 sn)

- "Aynı satıcı sınıfları her kategoride kullanıldığı için pazarları yan yana koyabiliyorum."

## 9. Tüketici sayfası (1,5 dk): problemin cevabı

Üst menüden **Tüketici** › airfryer.
- "En çok şikâyet edilenler" ve "Satıcıya dikkat" kutuları.
- Ürün karneleri: her üründe "İncelenen 30 yorumun %X'inde ürün şikâyeti yok", övülen/şikâyet edilen konular ve sarı **Satıcı** kutusu.
> "Başta gösterdiğim pazaryeri özeti 'tavsiye ediliyor' diyordu. Burada Xiaomi karnesine bakın: 30 yorumun 14'ünde satıcı sorunu var: hasarlı gönderim, kullanılmış ürün, yanlış ürün. Tüketici bunu almadan önce görüyor."

## 10. Kapanış (30 sn)

- Sunum tamamen Türkçe arayüzle yapılıyor. Sorulursa: "Site İngilizce de çalışıyor" deyip sağ üstteki EN'i gösterebilirsin.
- Kapanış slaytı (isteğe bağlı): sınırlar + teşekkürler.

---

## Canlı analiz (isteğe bağlı, risklidir)

Yeni bir analiz 15–40 dk sürüyor ve internet gerektiriyor. İstersen sunumun **en başında** şirket sayfasından küçük bir kategori başlat, iş sayfası arka planda ilerlesin; sonda o sayfaya dönüp adımların bittiğini göster. İnternet ya da Claude bakiyesi sorun çıkarırsa hiç bahsetme, hazır raporlarla devam et.

## Hocanın siteyle ilgili sorabileceği sorular

- **"Bu veriler canlı mı?"** "Veritabanından canlı okunuyor; analiz o gün çekilen verinin anlık görüntüsü. 'Yeniden tara' ile güncelleniyor."
- **"Site nasıl çalışıyor?"** "Python'da Flask sunucusu (`web/sunucu.py`) veriyi hesaplayıp JSON olarak veriyor, grafikler Plotly ile çiziliyor, sayfa HTML/CSS/JavaScript."
- **"Neden sadece bu bilgisayarda?"** "Akademik bir proje; veri çekme düşük hacimli ve site sadece yerelde (127.0.0.1) çalışıyor."
