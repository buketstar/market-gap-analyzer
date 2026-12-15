# Kod anlatımı: 5 durak (6,5 dk)

| Sıra | Dosya | Süre |
|---|---|---|
| 1 | `analiz/is_yurutucu.py` | 30 sn |
| 2 | `config/database.py` | 1 dk |
| 3 | `ai_agent/arastirma_ajani.py` | 2 dk |
| 4 | `analiz/satici.py` | 1,5 dk |
| 5 | `analiz/firsat.py` | 1,5 dk |

Kısayollar: `Ctrl+P` dosya aç · `Ctrl+G` satıra git · `F12` tanıma git · `Ctrl+=` yazıyı büyüt

---

## 1. Giriş: `analiz/is_yurutucu.py` (30 sn)

**Satır 37: `ADIMLAR`**
> "Siteye bir kategori adı yazınca bu 7 adım sırayla çalışıyor: tarama, temizleme, ürün seçimi, kapsam doğrulama, müşteri sesi, satıcı analizi, fırsat skoru. Size en önemli parçaları göstereceğim: veritabanı, ajan, modelin hatalarını yakalayan kontrol ve fırsat skoru."

**Sorulursa: satır 205–210, temizleme adımı**
```python
if tamam < 2:
    for deneme in range(3):
        _komut(gunluk, "analiz/temizleme.py", k, ...)
        eksik, elenen, toplam = _temizlik_eksik(k)
```
- `if tamam < 2`: Bu adım bittiyse atlanıyor. Analiz yarıda kesilirse kaldığı adımdan devam ediyor (satır 179).
- `_temizlik_eksik(k)`: Program "bitti" dese bile kod veritabanına bakıp gerçekten bitmiş mi diye kontrol ediyor. Claude'un hız sınırına takılınca program yaptığını kaydedip "başarılı" diye çıkıyor, o yüzden çıkış koduna güvenilmiyor.
- `range(3)`: Eksik varsa 2 dakika bekleyip tekrar deniyor, en fazla 3 kez.
- **Satır 34 ve 296, `KILIT`:** Aynı anda tek analiz çalışıyor, çünkü iki analiz aynı Amazon tarayıcısını ve aynı Claude hız sınırını paylaşırdı.

---

## 2. Veritabanı: `config/database.py` (1 dk)

**Satır 60–71: `class Urun`**
> "PostgreSQL kullanıyorum, 21 tablo var. Tabloları Python sınıfı olarak SQLAlchemy ile tanımladım; SQL yazmadan kayıt ekleyip sorgulayabiliyorum."

| Satır | Kod | Anlamı |
|---|---|---|
| 63 | `primary_key=True` | Her ürünün benzersiz numarası |
| 64 | `ForeignKey("platformlar.platform_id")` | Ürünü platform tablosuna bağlıyor |
| 67 | `link = ... unique=True` | Aynı ürün iki kez kaydedilemiyor |

> "Ürün tablosunda fiyat yok. Fiyat her taramada değişiyor, o yüzden ayrı bir tabloda tarama tarihiyle birlikte tutuyorum. Bu normalizasyon."

**Satır 345: `v_fiyat_gecmisi`, bir SQL görünümü**
```sql
SELECT s.urun_id, u.urun_adi, p.ad AS platform, t.tarih, s.fiyat, s.para_birimi
FROM tarama_sonuclari s JOIN pazar_taramalari t USING (tarama_id)
JOIN urunler u ON u.urun_id = s.urun_id JOIN platformlar p ON p.platform_id = u.platform_id
WHERE s.fiyat IS NOT NULL
```
> "Fiyatı ayrı tuttuğum için fiyat geçmişini bu sorguyla çıkarabiliyorum. Dört tabloyu JOIN ile birleştiriyor."

**Sorulursa:**
- **Neden PostgreSQL?** "Başta SQLite kullanıyordum, 23 Kasım'da PostgreSQL'e geçtim. Site ve arka plandaki analiz aynı anda okuyup yazıyor. Ajanın günlüğünü JSONB (satır 167), satıcı sorunlarını dizi (satır 236) olarak saklayabiliyorum."
- **Veri tutarlılığı?** "Kurallar veritabanının kendisinde. Satır 84: puan 1–5 dışında olamaz (`CheckConstraint`). Satır 91: aynı ürüne aynı yorum iki kez giremez; metin uzun olabildiği için md5 özeti karşılaştırılıyor."
- **Şifre nerede?** "Satır 23–24: `.env` dosyasından okunuyor (python-dotenv). Bu dosya GitHub'a yüklenmiyor."
- **Hangi tablolar?** Satır 1–10'daki açıklamayı göster: hangi adımın hangi tabloya yazdığı orada listeli.

---

## 3. Ajan: `ai_agent/arastirma_ajani.py` (2 dk)

> "Projenin büyük kısmı sabit bir hat. Ajanı tek bir yerde kullandım: hangi rakip ürünlerin inceleneceğine karar vermek. Bu her pazarda farklı bir karar, o yüzden modele bıraktım."

**Satır 254: 7 araç**
```python
araclar = [self.pazar_ozeti, self.adaylari_getir, self.rakip_sec, self.rakip_birak,
           self.yorumlari_cek, self.veri_durumu, self.bitir]
```
Satır 155'teki `rakip_sec` örneği:
```python
def rakip_sec(self, urun_id: int, gerekce: str) -> dict:
    """Ürünü rakip örneklemine ekler. gerekce: neden bu ürün (talep, marka, fiyat, platform)."""
```
> "Her araç normal bir Python fonksiyonu. Altındaki açıklama, modelin okuduğu kullanım talimatı. Model bir ürünü seçerken gerekçesini de yazmak zorunda."

**Satır 296: döngü, kodun kalbi**
```python
while adim < EN_FAZLA_ADIM and ortam.biten is None:
    cevap = mesaj(..., tools=tanimlar, messages=icerik)            # 299
    cagrilar = [b for b in cevap.content if b.type == "tool_use"]   # 308
    for c in cagrilar:                                              # 315
        sonuc = araclar[c.name](**argumanlar)
        yanitlar.append({"type": "tool_result", ...})               # 324
```
1. **Satır 299:** Modele konuşmanın tamamını ve araç listesini gönderiyorum.
2. **Satır 308:** Model "şu aracı çalıştır" diyor (`tool_use`).
3. **Satır 315:** O Python fonksiyonunu ben çalıştırıyorum.
4. **Satır 324:** Sonucu modele geri veriyorum (`tool_result`), model bir sonraki adıma karar veriyor.

Döngü model `bitir` diyene kadar ya da en fazla 40 tur sürüyor.

> "Hangi aracın çağrılacağına ben değil, model karar veriyor. Ajanı sıradan bir programdan ayıran bu."

**Satır 242 `bitir()` ve satır 204 `veri_durumu()`: kurallar kodda**
> "Model 'bitirdim' deyince kod örneklemi kontrol ediyor: her fiyat segmentinden en az 2 ürün, en az 3 platform. Eksik varsa ilk bitirme isteği reddediliyor ve modele neyin eksik olduğu söyleniyor."

**İki detay:**
- **Satır 319:** Bir araç hata verirse ajan çökmüyor; hata modele söyleniyor, model başka yol deniyor.
- **Satır 337:** Her adım veritabanına JSON günlük olarak kaydediliyor; ajanın neden o ürünleri seçtiği sonradan okunabiliyor.

**Sonuç:** "Airfryer'da ajan 11 rakip seçti. Termos denemesinde seçim 7 adımda, 17 saniyede bitti."

**Sorulursa, "Bu gerçekten ajan mı?"**
> "Sıralı kodda hangi adımın ne zaman çalışacağı önceden bellidir. Burada model her turda duruma bakıp hangi segmenti inceleyeceğine, hangi ürünü alıp hangisini bırakacağına kendisi karar veriyor. Ben sadece sınırları belirliyorum."

**Sorulursa, "Ajanın türü ne?"**
> "Tek bir LLM ajanı; Claude'un tool use (araç çağırma) özelliğiyle çalışıyor. Döngüsü ReAct tarzında: model durumu değerlendiriyor, bir araç seçiyor, sonucu görüp sonraki adıma karar veriyor. Hedef odaklı bir ajan: hedefi temsili bir rakip örneklemi oluşturmak. Kuralları kod koruyor (en fazla 40 tur, 12 ürün; eksik varken bitir reddediliyor)."

**Sorulursa, "Öğrenen bir ajan mı?"**
> "Hayır. Her çalışma sıfırdan başlıyor ve model eğitilmiyor. Çalışma içinde araç sonuçlarına göre kararını değiştiriyor ama bu kalıcı değil. Sistemi geliştiren bendim: modelin hatalarını 111 elle etiketlenmiş yorumla ölçtüm, prompt'ları ve kontrolleri buna göre düzelttim, her değişikliği sürüm numarasıyla kaydettim. Öğrenen yapmak isteseydim, veritabanında zaten duran günlükleri ve kapsam dışı çıkan ürünleri bir sonraki çalışmada ajana gösterirdim."

**Sorulursa, "LangChain gibi hazır bir framework mü kullandın?"**
> "Hayır. Döngüyü Anthropic'in kendi kütüphanesiyle kendim yazdım, yaklaşık 30 satır (satır 296–326). Böylece her adımı kontrol edip veritabanına kaydedebiliyorum."

---

## 4. Satıcı analizi: `analiz/satici.py` (1,5 dk)

> "Yapay zekâ bazen yorumda olmayan şeyler uyduruyor. Bu dosyada modelin cevabını iki yolla sınırlıyorum: bir şablonla ve kanıt kontrolüyle."

**Satır 56: şablon (Pydantic)**
```python
class SaticiDurumu(BaseModel):
    yorum_id: int
    degindi: bool
    sorunlar: list[Literal[SORUNLAR]]
    memnuniyetsizlik_kaynagi: Literal[KAYNAKLAR]
    puan_yonlendirme: bool
    yonlendirme_alintisi: Optional[str] = None
```
> "Modelin her yorum için doldurduğu form bu. `Literal` sadece listedeki değerlere izin veriyor; model satır 48'deki 9 sorun türünden birini seçmek zorunda. Liste her kategoride aynı olduğu için termosu airfryer ile, Trendyol'u Hepsiburada ile karşılaştırabiliyorum."

`memnuniyetsizlik_kaynagi`: "Sorun üründe mi, satıcıda mı? Airfryer'da 1–3 yıldızlı yorumların %67'si satıcıyı ya da teslimatı suçluyordu."

**Satır 103: uydurma kontrolü**
```python
def alinti_var_mi(alinti, metin):
    a = _normal(alinti)
    return len(a) >= 8 and a in _normal(metin)
```
> "Model bazı yorumları 'yıldızı başka amaçla vermiş' diye işaretliyordu, ama yorumların çoğunda yıldızdan hiç bahsedilmiyordu. Artık modelden yorumdan birebir alıntı istiyorum. Bu fonksiyon alıntının yorumda gerçekten geçip geçmediğine bakıyor. `_normal` (satır 99) büyük-küçük harf ve noktalama farklarını siliyor."

**Satır 147: kontrolün kullanıldığı yer**
```python
puan_yonlendirme=d.puan_yonlendirme and alinti_var_mi(d.yonlendirme_alintisi, metinler[d.yorum_id]),
```
> "Model 'evet' diyecek **ve** alıntı yorumda geçecek; ikisi birden olmazsa işaret sayılmıyor."

**Satır 44:** `SURUM = "s3"`. "Prompt'u her değiştirdiğimde sürümü artırıyorum; hangi sonucun hangi talimatla üretildiği kayıtlı kalıyor."

**Sorulursa, "Modele nasıl güveniyorsun?"**
> "Üç yolla: model sadece benim şablonumu doldurabiliyor; kritik iddialar birebir alıntıyla doğrulanıyor; 111 yorumu kendim etiketleyip modelin sonuçlarını F1 ile ölçtüm."

---

## 5. Fırsat skoru: `analiz/firsat.py` (1,5 dk)

> "Yapay zekâ yorumları okuyup etiketledi. Hangi konunun fırsat olduğuna ise formül karar veriyor. Burada yapay zekâ yok; aynı veri her zaman aynı sonucu veriyor."

**Satır 6–10: formül (dosyanın üstündeki açıklama)**
- **Sıklık** = konudan bahseden yorum / tüm yorumlar → Müşteri bu konuyu ne kadar önemsiyor?
- **Olumsuzluk** = olumsuz yorum / bahseden yorum → Ne kadar kötü karşılanıyor?
- **Yaygınlık** = şikâyet alan rakip / tüm rakipler → Sorun tek üründe mi, pazarda mı?
- **Skor** = 100 × sıklık × olumsuzluk × yaygınlık

**Satır 41–48: sayma**
```python
bahseden[konu].add(yorum_id)
if duygu == "olumsuz":
    olumsuz[konu].add(yorum_id)
    etkilenen[konu].add(yorum_urun[yorum_id])
```
> "`set` kullandığım için bir yorum aynı konuyu iki kez söylese de bir kez sayılıyor."

**Satır 53–57: hesap**
```python
frekans = b / n
olumsuzluk = o / b
yayginlik = e / r
skor = round(100 * frekans * olumsuzluk * yayginlik, 1)
```
Airfryer, "Satıcı ve iletişim":

| | Hesap | Sonuç |
|---|---|---|
| Sıklık | 306 yorumun 39'u | 0,127 |
| Olumsuzluk | 39'un 28'i olumsuz | 0,718 |
| Yaygınlık | 11 rakibin 9'u | 0,818 |
| **Skor** | 100 × 0,127 × 0,718 × 0,818 | **7,5** |

**Satır 63–66: endeks**
> "Çarpım küçük sayılar çıkarıyor. En yüksek skoru 100 kabul edip diğerlerini ona göre ölçekliyorum; sitedeki 'Satıcı ve iletişim 100, paketleme 51' bu. Sıralama değişmiyor."

**Satır 31: güven**
> "5 ve üzeri olumsuz yorum yüksek, 3–4 orta, 1–2 düşük güven. Az veriye dayanan skor uyarıyla gösteriliyor."

**Kesin sorulacak, "Neden çarpma, toplama değil?"**
> "Üç koşulun üçü de gerekli. Çok konuşulan ama herkesin memnun olduğu konu fırsat değil. Çok kötü ama tek üründe olan sorun pazar boşluğu değil, o ürünün sorunu. Çarpımda biri sıfırsa skor sıfır oluyor; toplamada yüksek bir oran düşük olanı kapatırdı."

---

## Kütüphaneler: her dosyanın `import` satırında tek cümle

| Kütüphane | Nerede | Ne yapıyor |
|---|---|---|
| SQLAlchemy | `database.py:16` | Python sınıflarını tablolara bağlıyor |
| python-dotenv | `database.py:15` | Şifreyi `.env`'den okuyor |
| Pydantic | `satici.py` üstü | Modelin dolduracağı şablon |
| anthropic | `analiz/llm.py` | Claude API bağlantısı |
| curl_cffi, BeautifulSoup, Playwright | `scrapers/` | Veri çekme (istek, HTML ayıklama, gerçek tarayıcı) |
| Flask, Plotly | `web/` | Site ve grafikler |
| Streamlit | `dashboard/etiketleme.py` | 111 yorumu elle etiketlediğim araç |
