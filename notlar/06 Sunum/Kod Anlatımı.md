# Kod anlatımı: çalışma rehberi

## Kısa plan: sunumda sadece bunları anlat (5–6 dk)

| Sıra | Dosya | Süre | Söyleyeceğin ana fikir |
|---|---|---|---|
| 1 | `analiz/is_yurutucu.py:37` | 30 sn | "Siteye kategori yazınca bu 7 adım sırayla çalışıyor." |
| 1b | `config/database.py:60` ve `:345` (Durak 2) | 1 dk | "21 tablo; fiyat ayrı tabloda (normalizasyon); SQL görünümüyle fiyat geçmişi." |
| 2 | `ai_agent/arastirma_ajani.py:296` (Durak 4) | 2 dk | "Model aracı seçiyor, kod çalıştırıyor, kurallar kodda." |
| 3 | `analiz/satici.py:103` (Durak 5) | 1,5 dk | "Model uydurursa birebir alıntıyla yakalıyorum." |
| 4 | `analiz/firsat.py:54` (Durak 6) | 1,5 dk | "Skorda yapay zekâ yok, üç oranın çarpımı." |

Diğer duraklar (veri çekme, veritabanı, Claude bağlantısı, site, F1) **yedek**: sadece hoca sorarsa açarsın. Okuyup ne olduklarını bilmen yeterli.

Kütüphaneleri ayrı bir slayt ya da liste olarak anlatma. Her dosyayı açtığında en üstteki `import` satırını göster: "Burada SQLAlchemy var, veritabanı için" gibi tek cümle yeter.

Bu not sunumdan önce çalışmak için. Sunumda VS Code'da dosyaları açıp kendi cümlelerinle anlatacaksın. Ezberleme; her durakta şu üç soruya cevap verebiliyorsan yeterli:

1. **Ne yapıyor?**
2. **Neden böyle yaptım?** (hangi sorunu çözdü)
3. **Sonucu ne oldu?**

Her durakta 3–5 satırı göstermen yeter. Satır satır okumaya çalışma; "şu satır şunu yapıyor" diye işaret et.

**VS Code kısayolları (sunumda işine yarar):**
- `Ctrl+P` → dosya adını yaz, dosya açılır
- `Ctrl+G` → satır numarasına git
- `F12` → bir fonksiyonun üstündeyken basınca tanımlandığı dosyaya atlar (dosyalar arası bağlantıyı göstermek için çok iyi)
- `Ctrl+Shift+F` → bütün projede ara
- `Ctrl+=` → yazıyı büyüt (projeksiyonda okunsun)

**İpucu:** Her dosyanın en üstünde Türkçe bir açıklama (docstring) var. Dosyanın ne yaptığını unutursan oraya bak, özet orada yazıyor.

---

## Durak 0 — Büyük resim (1 dk)

Sol taraftaki dosya ağacını göster ve klasörleri tek cümleyle tanıt:

| Klasör | Ne var |
|---|---|
| `scrapers/` | 5 pazaryerinden ürün ve yorum çeken kod |
| `config/` | Veritabanı tabloları |
| `ai_agent/` | Rakip seçen yapay zekâ ajanı |
| `analiz/` | Temizleme, yorum etiketleme, satıcı analizi, fırsat skoru, F1 ölçümü |
| `web/` | Web sitesi: Python sunucu + HTML/CSS/JS |
| `dashboard/` | 111 yorumu elle etiketlediğim araç |
| `notlar/` | Proje boyunca aldığım kararlar |

Sonra [analiz/is_yurutucu.py:37](../../analiz/is_yurutucu.py#L37) satırını aç. `ADIMLAR` listesi sitede "Analiz et"e basınca sırayla çalışan 7 adım:

> "Siteye bir kategori adı yazınca bu 7 adım sırayla çalışıyor: tarama, temizleme, ürün seçimi, kapsam doğrulama, müşteri sesi, satıcı analizi, fırsat skoru. Şimdi verinin bu adımlarda izlediği yolu takip edeceğim."

Bu cümle kod anlatımının iskeleti. Sonraki duraklar bu sırayı izliyor.

---

## Durak 1 — Veri çekme (`scrapers/`)

### Aç: [scrapers/trendyol_scraper.py](../../scrapers/trendyol_scraper.py)

Trendyol'u örnek olarak göster; diğer siteler aynı mantıkla çalışıyor.

**Satır 21 – `YORUM_API`**
> "Trendyol'un yorum sekmesi aslında arka planda bir JSON servisinden besleniyor. Sayfanın HTML'ini parçalamak yerine doğrudan bu servise istek atıyorum. Daha hızlı ve yorumların puanı, tarihi düzgün geliyor."

Adresin sonundaki `orderBy=CreatedDate` önemli:
> "Başta puana göre sıralıyordum, ilk 12 yorumun 12'si de 5 yıldız geliyordu. Örneklem olumluya kayıyordu. En yeniye göre sıralamaya geçtim."

Bu, "neden böyle yaptın" sorusuna en iyi örneğin.

**Satır 31 – `urun_ara()`**
Arama sonuçlarındaki ürünlerin adı, fiyatı, puanı ve değerlendirme sayısını alıyor. Satır 45'teki `advertId` kontrolü reklamlı ürünleri atlıyor:
> "Reklam verilen ürün gerçek talebi göstermez, o yüzden atlıyorum."

**Satır 65 – `servisten_yorumlar()`**
Burada `yield` kullanılıyor. Basitçe anlat:
> "`yield` yorumları tek tek veriyor. Hepsini önce belleğe toplamıyor; kaydeden kod 'yeter' deyince çekmeyi bırakıyor. 30 yorum lazımsa 3.000 yorumu indirmiyorum."

Satır 81'deki `time.sleep(2)`: siteye yük bindirmemek için iki istek arasında 2 saniye bekliyor.

**Satır 84 – `sayfadan_yorumlar()` ve satır 118 – `yedekli(...)`**
> "Servis engellenirse yedek yönteme geçiyor: ürün sayfasına gömülü yorumları okuyor. Biri çalışmazsa diğeri devreye giriyor."

### Aç: [scrapers/ortak.py:45](../../scrapers/ortak.py#L45)

```python
return requests.Session(impersonate="chrome120")
```
Burada **curl_cffi** kütüphanesi kullanılıyor (satır 12'deki import):
> "Normal Python istekleri siteler tarafından kolayca bot diye tanınıyor. curl_cffi isteği gerçek bir Chrome tarayıcısı gibi gösteriyor."

**Satır 129 – `yorumlari_kaydet()`**: Bütün platformların ortak kaydetme fonksiyonu. İçinde iki filtre var:
- Satır 148 `icerikli_mi(...)`: "Hızlı kargo teşekkürler" gibi ürün hakkında bilgi vermeyen yorumları eliyor (`scrapers/yorum_filtresi.py`).
- Satır 152: Aynı yorum zaten kayıtlıysa tekrar eklemiyor.

### Aç: [scrapers/platformlar.py:257](../../scrapers/platformlar.py#L257) – `yorum_cek()`
> "Ajan hangi siteden ürün seçerse seçsin bu tek fonksiyonu çağırıyor. Fonksiyon linkten hangi site olduğunu buluyor (`platform_bul`) ve o sitenin kodunu çalıştırıyor."

Satır 273–277: **önbellek**. Ürünün yorumları son 7 gün içinde çekilmişse ve yeterli yorum varsa siteye hiç gitmiyor (`YORUM_TAZELIK`, satır 43).

### Diğer sitelerde ne farklı? (sorulursa)
- **Hepsiburada, n11:** Sayfanın HTML'ini **BeautifulSoup** ile parçalıyorum (fiyatı, yorumu etiketlerden ayıklıyorum).
- **Amazon:** Sayfa JavaScript ile yükleniyor, o yüzden **Playwright** ile gerçek bir tarayıcı açıp sayfayı geziyorum.
- **AliExpress:** curl_cffi ile istek, yabancı dilde yorumlar da geliyor.

---

## Durak 2 — Veritabanı ([config/database.py](../../config/database.py))

**Satır 1–10:** Üstteki açıklama hangi adımın hangi tabloya yazdığını listeliyor. Bunu göstererek başla.

**Satır 23–24:**
```python
load_dotenv(os.path.join(BASE_DIR, ".env"))
DATABASE_URL = os.getenv("DATABASE_URL")
```
> "Veritabanı şifresi ve API anahtarı kodun içinde değil, `.env` dosyasında. Bu dosya git'e yüklenmiyor. **python-dotenv** bu dosyayı okuyor."

**Satır 60 – `class Urun(Base)`**
> "Bu bir Python sınıfı ama aslında PostgreSQL'deki `urunler` tablosu. **SQLAlchemy** sayesinde SQL yazmadan kayıt ekleyip sorgulayabiliyorum. Her `Column` bir sütun."

Gösterilecek satırlar:
- `ForeignKey("platformlar.platform_id")`: ürünü platform tablosuna bağlıyor (ilişkisel veritabanı).
- `link = ... unique=True`: aynı ürün iki kez kaydedilemiyor.
- Sınıfın açıklamasındaki not: **ürün tablosunda fiyat yok.** Fiyat her taramada değişebildiği için ayrı tabloda (`TaramaSonucu`, satır 110). Böylece fiyat geçmişi tutuluyor. Bu **normalizasyon**, MIS dersinde sorulabilecek bir kavram.

**Satır 79 – `class Yorum(Base)`**
- `CheckConstraint("kullanici_puani BETWEEN 1 AND 5")`: veritabanı 1–5 dışındaki puanı kabul etmiyor.
- `Index("ux_yorum_urun_metin", ..., func.md5(...), unique=True)`: aynı ürüne aynı yorum iki kez giremiyor. Metnin kendisi yerine md5 özeti kullanılıyor çünkü uzun metinler indekse sığmıyor.

**Neden PostgreSQL?** (sorulursa)
> "Başta SQLite kullanıyordum, 23 Kasım'da PostgreSQL'e taşıdım. Site ve arka plandaki analiz aynı anda okuyup yazıyor. Ayrıca ajanın çalışma günlüğünü JSONB olarak, satıcı sorun listelerini dizi (ARRAY) olarak saklayabiliyorum."

---

## Durak 3 — Yapay zekâ bağlantısı ve yorum etiketleme

### Aç: [analiz/llm.py:81](../../analiz/llm.py#L81) – `json_iste()`
> "Projedeki bütün yapay zekâ çağrıları bu tek fonksiyondan geçiyor. Modele bir şablon veriyorum, model sadece o şablonu doldurabiliyor."

Bu fonksiyon **anthropic** kütüphanesiyle Claude Haiku 5.5'e bağlanıyor (`messages.parse`). Şablon **Pydantic** ile tanımlanıyor. Model cevabı şablona uymazsa kod onu kabul etmiyor.

Satır 28 `KotaBitti` ve satır 62 `_cagir()`:
> "Bakiye biterse ya da hız sınırına takılırsam program çökmüyor. O ana kadar yaptıklarını kaydedip duruyor, tekrar çalıştırınca kaldığı yerden devam ediyor."

### Aç: [analiz/musteri_sesi.py:59](../../analiz/musteri_sesi.py#L59) – `KonuDuygu` ve `Etiket`
```python
class Etiket(BaseModel):
    yorum_id: int
    konular: list[KonuDuygu]
    sikayet_turu: list[Literal["ürün", "satıcı", "kargo"]]
    puan_celiskisi: bool
```
> "Bu, modelin her yorum için doldurması gereken form. `Literal` sadece listedeki değerlere izin veriyor; model 'kargo' yerine kafasına göre başka bir şey yazamıyor. Her konu için duygu (olumlu/olumsuz/nötr) ve kanıt cümlesi (`detay`) istiyorum."

### Aç: [analiz/musteri_sesi.py:224](../../analiz/musteri_sesi.py#L224) – `etiketle()`
Yorumlar 30'arlı paketlerle gönderiliyor (satır 245). Her yorum `[id] (puan★) metin` biçiminde.

Gelen cevabı **körü körüne kaydetmiyorum**, üç kontrol var:
1. Satır 262: Model listede olmayan bir yorum numarası uydurursa ya da aynı yorumu iki kez döndürürse atlıyorum.
2. Satır 264: Model listede olmayan bir konu yazarsa "Diğer"e atıyorum. Burada Türkçe I/ı sorunu var: Python `"Isı".lower()` yapınca "isı" veriyor, doğrusu "ısı". Bunun için özel bir eşleştirme yazdım.
3. Satır 271: "Genel Memnuniyet" kuralını modele bırakmıyorum, kodla uyguluyorum. Model kurala her zaman uymuyordu, bunu F1 ölçümünde gördüm.

Satır 284 `session.commit()`: Her paket bitince kaydediliyor. Program yarıda kesilse bile yapılan iş kaybolmuyor.

---

## Durak 4 — Yapay zekâ ajanı ([ai_agent/arastirma_ajani.py](../../ai_agent/arastirma_ajani.py))

Bu en önemli durak, çünkü projenin "ajan" kısmı. Yavaş anlat.

**Önce farkı söyle:**
> "Projenin büyük kısmı sabit bir hat: her adım sırayla çalışıyor. Ajanı sadece bir yerde kullandım: hangi rakip ürünlerin inceleneceğine karar vermek. Bu açık uçlu bir karar; hangi ürünün seçileceği pazara göre değişiyor."

**Satır 74 – `class AjanOrtami`**
Ajanın kullanabildiği 7 araç bu sınıfın metotları: `pazar_ozeti`, `adaylari_getir`, `rakip_sec`, `rakip_birak`, `yorumlari_cek`, `veri_durumu`, `bitir`.
> "Her metodun altındaki açıklama (docstring) modelin okuduğu kullanım talimatı. Model hangi aracın ne işe yaradığını buradan öğreniyor."

**Satır 266 – `arac_tanimi()`**
> "Bu fonksiyon bir Python metodunu otomatik olarak Claude'un anlayacağı araç tanımına çeviriyor: adı, açıklaması ve hangi parametreleri aldığı. Yeni bir araç eklersem tanımı elle yazmam gerekmiyor."

**Satır 277 – `calistir()`, satır 296'daki döngü:** Kalbi burası. Adım adım:
1. Satır 299: Modele şu ana kadarki konuşmayı ve araç listesini gönderiyorum.
2. Satır 308: Modelin cevabında araç çağrısı (`tool_use`) var mı bakıyorum.
3. Satır 315–320: Model hangi aracı istediyse o Python fonksiyonunu çalıştırıyorum.
4. Satır 324: Sonucu `tool_result` olarak modele geri veriyorum.
5. Model `bitir` diyene kadar ya da 40 adıma kadar (`EN_FAZLA_ADIM`) tekrar.

> "Hangi aracın çağrılacağına ben değil, model karar veriyor. Ama kuralları kod koruyor."

**Kuralları kod nasıl koruyor?** Satır 242 `bitir()`:
> "Model 'bitirdim' dediğinde `veri_durumu()` eksikleri kontrol ediyor: her fiyat segmentinden en az 2 ürün, en az 3 platform. Eksik varsa ilk bitirme isteği reddediliyor ve modele neyin eksik olduğu söyleniyor."

Satır 319: Bir araç hata verirse ajan çökmüyor; hata modele söyleniyor, model başka bir yol deniyor.

Satır 337: Her çalışmanın tüm adımları veritabanına günlük olarak yazılıyor (`ajan_calismalari`, JSONB). Ajanın neden o ürünleri seçtiği sonradan okunabiliyor.

**Somut sonuç:** Airfryer'da ajan 11 rakip seçti. Termos denemesinde seçim 7 adım ve 17 saniye sürdü.

---

## Durak 5 — Satıcı analizi ve "uydurmaya karşı" kontrol ([analiz/satici.py](../../analiz/satici.py))

**Satır 56 – `class SaticiDurumu`**
Satır 48'deki `SORUNLAR` listesi sabit 9 sorun türü ("kullanılmış veya açılmış ürün", "özensiz paketleme"...).
> "Bu liste her kategoride aynı. Bu sayede termosu airfryer ile, Trendyol'u Hepsiburada ile karşılaştırabiliyorum."

`memnuniyetsizlik_kaynagi` alanı: sorun ürünün kendisinde mi, satıcıda mı, ikisinde mi. Airfryer'daki "1–3 yıldızlı yorumların %67'si satıcıyı suçluyor" sonucu bu alandan geliyor.

**Satır 103 – `alinti_var_mi()`**
Burası "modelin yanlışını nasıl yakaladın" sorusunun en iyi cevabı:
> "Model bazı yorumları 'yıldızı başka amaçla vermiş' diye işaretliyordu, ama yorumda yıldızdan hiç bahsedilmiyordu. Artık modelden yorumdan birebir alıntı istiyorum. Bu fonksiyon alıntının yorumda gerçekten geçip geçmediğini kontrol ediyor. Geçmiyorsa işareti saymıyorum."

Kullanıldığı yer satır 147:
```python
puan_yonlendirme=d.puan_yonlendirme and alinti_var_mi(d.yonlendirme_alintisi, metinler[d.yorum_id]),
```
Yani "model evet dedi **ve** alıntı yorumda gerçekten var" ise doğru kabul ediliyor.

Satır 44 `SURUM = "s3"`: Prompt'u her değiştirdiğimde sürüm numarasını artırıyorum. Hangi etiketin hangi prompt ile üretildiği kayıtlı kalıyor.

---

## Durak 6 — Fırsat skoru ([analiz/firsat.py:35](../../analiz/firsat.py#L35) – `skorla()`)

**İlk cümle:**
> "Bu dosyada yapay zekâ yok, sadece hesap var. Aynı veri her zaman aynı sonucu veriyor."

Üstteki açıklama (satır 6–10) formülü yazıyor. Kodda karşılığı satır 54–57:
```python
frekans = b / n       # konudan bahseden yorumların payı
olumsuzluk = o / b    # bahsedenlerin olumsuz olanı
yayginlik = e / r     # şikâyeti olan rakiplerin payı
skor = round(100 * frekans * olumsuzluk * yayginlik, 1)
```
Airfryer örneğiyle anlat. "Satıcı ve iletişim" konusu:
- Yorumların %12,7'si bu konudan bahsediyor (sıklık)
- Bahsedenlerin %71,8'i olumsuz (olumsuzluk)
- 11 rakibin 9'unda bu şikâyet var, %81,8 (yaygınlık)
- 100 × 0,127 × 0,718 × 0,818 = **7,5**

Satır 41'de `set` kullanılıyor:
> "Bir yorum aynı konuyu iki kez söylese bile bir kez sayılıyor."

Satır 63–66, **endeks**:
> "Üç oranın çarpımı küçük sayılar çıkarıyor (7,5 gibi). Okumayı kolaylaştırmak için en yüksek skoru 100 kabul edip diğerlerini ona göre ölçekliyorum. Sıralama değişmiyor."

Satır 31 `guven()`: 5 ve üzeri olumsuz yorum yüksek, 3–4 orta, 1–2 düşük güven. Az veriye dayanan skor sitede uyarıyla gösteriliyor.

**"Neden toplama değil çarpma?"**
> "Üç koşulun üçü de gerekli. Çok konuşulan ama herkesin memnun olduğu konu fırsat değil. Çok kötü ama tek bir üründe olan sorun da pazar boşluğu değil. Çarpımda biri sıfırsa skor da sıfır oluyor."

---

## Durak 7 — Web sitesi ([web/sunucu.py](../../web/sunucu.py))

**Satır 35:** `app = Flask(__name__, static_folder=None)`
> "**Flask** küçük bir web sunucusu. Site açıldığında tarayıcı bu sunucuya istek atıyor."

**Satır 33:** `ONYUZ = {"index.html", "style.css", "script.js"}`
> "Güvenlik için dışarıya sadece bu üç dosya veriliyor. Python dosyaları ya da `.env` asla sunulmuyor."

**Satır 402 – `@app.get("/api/sirket/firsat")`**: Sitenin Fırsatlar sekmesi bu adresten besleniyor.
1. `veri.firsat(k, F)`: Durak 6'daki hesabı çağırıyor (`F` = sitedeki segment/platform/marka filtresi).
2. `hover = [T(...)]`: Grafiğin üzerine gelince çıkan açıklama. `T("Türkçe", "English")` site dili hangisiyse onu seçiyor.
3. `fig(g.firsat_cubuk(...))`: Grafiği **Plotly** ile çiziyor ([web/grafikler.py](../../web/grafikler.py)). Grafik JSON'a çevrilip tarayıcıya gönderiliyor, tarayıcıda `script.js` onu ekrana basıyor.

**Analiz arka planda nasıl çalışıyor?** [analiz/is_yurutucu.py](../../analiz/is_yurutucu.py):
> "'Analiz et'e basınca sunucu işi arka plana alıyor ve 7 adımı sırayla çalıştırıyor. Sayfa her 3 saniyede `/api/is/<numara>` adresine 'iş ne durumda' diye soruyor. Analiz 15–40 dakika sürdüğü için sayfa donmuyor."

---

## Durak 8 (vakit kalırsa) — Doğruluk ölçümü ([analiz/degerlendirme.py](../../analiz/degerlendirme.py))

**Satır 87 – `f1()`**: 4 satırlık fonksiyon, formülü açıkça gösteriyor:
- **tp:** model de ben de "var" dedik (doğru bulma)
- **fp:** model "var" dedi, ben "yok" dedim (yanlış alarm)
- **fn:** model "yok" dedi, ben "var" dedim (kaçırma)
- Precision = tp / (tp + fp): "Modelin 'var' dediklerinin ne kadarı doğru?"
- Recall = tp / (tp + fn): "Gerçekte olanların ne kadarını buldu?"
- F1 bu ikisinin dengeli ortalaması.

> "111 yorumu modelin cevabını görmeden kendim etiketledim. `olc()` (satır 103) benim etiketlerimle modelinkileri karşılaştırıyor. Aynı 111 yorumda Gemini ve Claude'u ölçtüm; ikisi de aynı aralıkta çıktı."

---

## Kütüphaneler: dosyanın en üstündeki `import` satırında söyle

Kütüphaneleri ayrı bir liste olarak okumak yerine, her dosyayı açtığında en üstteki `import` satırını göster ve "bu kütüphane burada şunu yapıyor" de. Böylece hem neyin ne işe yaradığını hem nerede kullanıldığını göstermiş olursun.

| Kütüphane | Nerede gösterirsin | Ne yapıyor |
|---|---|---|
| curl_cffi | `scrapers/ortak.py:12` | İsteği gerçek Chrome gibi gösteriyor |
| BeautifulSoup | `scrapers/hepsiburada_scraper.py` üstü | HTML'den fiyat ve yorum ayıklıyor |
| Playwright | `scrapers/amazon_scraper.py` üstü | Gerçek bir tarayıcı açıp sayfayı geziyor |
| SQLAlchemy | `config/database.py:16` | Python sınıflarını veritabanı tablolarına bağlıyor |
| psycopg | `.env`'deki adres (`postgresql+psycopg://`) | SQLAlchemy'nin PostgreSQL'e bağlandığı sürücü |
| python-dotenv | `config/database.py:15` | Şifreleri `.env`'den okuyor |
| Pydantic | `analiz/musteri_sesi.py`, `satici.py` | Modelin dolduracağı şablonu tanımlıyor |
| anthropic | `analiz/llm.py` | Claude API'ye bağlanıyor |
| Flask | `web/sunucu.py` | Web sunucusu |
| Plotly | `web/grafikler.py:14` | Etkileşimli grafikler |
| Streamlit | `dashboard/etiketleme.py` | Elle etiketleme arayüzü |

Python'un kendi modüllerinden ikisi de sorulabilir:
- `inspect` (ajan): Bir fonksiyonun parametrelerini okuyup araç tanımı çıkarıyor.
- `re` (regex): Linkten ürün numarası çekmek gibi metin aramaları (`trendyol_scraper.py:110`).

`requirements.txt` dosyasında **pandas** ve **langchain** de var ama kodda kullanılmıyorlar. Sorulursa: "İlk denemelerden kaldı, son sürümde kullanılmıyor."

---

## Bilmediğin bir şey sorulursa

Dürüst ol ve dosyaya yönlendir:
> "Bu kısmın ayrıntısı şu dosyada, açıp göstereyim."

`Ctrl+Shift+F` ile arayıp açman yeter. Hoca her satırı bilmeni beklemiyor; hangi parçanın nerede olduğunu ve neden öyle tasarlandığını bilmen yeterli.

---

## Kendini test et

Sunumdan önce bu soruları sesli cevaplamayı dene. Cevaplar yukarıdaki duraklarda.

1. Yorumlar neden en yeniye göre çekiliyor?
2. `yield` ne işe yarıyor?
3. Site isteği engellerse ne oluyor?
4. Ürün tablosunda neden fiyat yok?
5. Aynı yorumun iki kez kaydedilmesi nasıl engelleniyor?
6. Modelin şablon dışında cevap vermesi nasıl engelleniyor?
7. Ajan ile sabit hat arasındaki fark ne?
8. Ajan eksik bir örneklemle "bitirdim" derse ne oluyor?
9. Modelin uydurduğu bir iddia nasıl yakalanıyor?
10. Fırsat skoru neden çarpım, endeks neden 100 üzerinden?
11. Bakiye biterse analiz ne oluyor?
12. F1'deki precision ve recall ne demek?
