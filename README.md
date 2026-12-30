# MarketGap Analyzer

MIS443 dönem projesi. Bir ürün kategorisinin adını yazıyorsunuz, örneğin "airfryer". Sistem beş pazaryerindeki ürünleri ve müşteri yorumlarını topluyor, yorumları yapay zekâyla konu ve duyguya göre etiketliyor ve rakiplerin hangi konularda müşteriyi memnun edemediğini kanıt alıntılarıyla raporluyor.

Pazaryerlerindeki yapay zekâ yorum özetleri satın almaya yönelik ve olumsuzları tek cümleye sıkıştırıyor. Bu proje aynı yorumları satıcı ya da platform adına değil, pazara girmek isteyen bir şirket adına okuyor: sorunlar sayılarla, yaygınlığıyla ve birebir alıntılarla gösteriliyor.

Hazırlayan: Yıldız Buket Akbaş

## Ekran görüntüleri

Site yerelde çalışıyor (http://127.0.0.1:8050); veriler yerel PostgreSQL veritabanında olduğu için depoda yok. Aşağıdaki görüntüler airfryer pazarının analizinden (11 ürün, 306 yorum).

**Giriş sayfası:** şirket ve tüketici için iki ayrı yol

![Giriş sayfası](docs/ekranlar/1_giris.png)

**Şirket: analiz başlatma ve analiz edilmiş pazarlar**

![Şirket sayfası](docs/ekranlar/2_sirket.png)

**Yönetici özeti:** pazarın tek bakışta özeti

![Özet](docs/ekranlar/3_ozet.png)

**Pazar:** segmentler, fiyat–puan konumlandırması, marka payları

![Pazar](docs/ekranlar/4_pazar.png)

**Fırsat endeksi:** 100 × sıklık × olumsuzluk × yaygınlık

![Fırsatlar](docs/ekranlar/5_firsat.png)

**Satıcı analizi:** düşük puanların %67'si ürün değil, satıcı ya da gönderim kaynaklı

![Satıcı](docs/ekranlar/6_satici.png)

**Doğruluk:** modelin etiketleri, kör insan etiketleriyle F1 üzerinden karşılaştırılıyor (termos bardak)

![Doğruluk](docs/ekranlar/7_dogruluk.png)

**Tüketici sayfası:** almadan önce ürün karneleri

![Tüketici](docs/ekranlar/8_tuketici.png)

## Nasıl çalışıyor

Web sitesinde bir kategori adı girildiğinde 7 adım sırayla çalışır ([analiz/is_yurutucu.py](analiz/is_yurutucu.py)):

| # | Adım | Ne yapıyor | Yapay zekâ |
|---|---|---|---|
| 1 | Pazar taraması | Trendyol, Hepsiburada, Amazon, n11 ve AliExpress'te ürün, fiyat, puan ve talep | Yok |
| 2 | Temizleme | Alakasız ürünleri ve renk/boy varyantlarını ayıklama | Claude |
| 3 | Ürün seçimi | Ajan her fiyat segmentinden ve en az 3 platformdan rakip seçip yorumlarını topluyor | Claude ajanı (7 araç) |
| 4 | Kapsam doğrulama | Seçilen ürünler yorumlarıyla birlikte kategoriye uyuyor mu | Claude |
| 5 | Müşteri sesi | Konu keşfi ve her yorumda konu + duygu etiketi (ABSA) | Claude |
| 6 | Satıcı analizi | Sorun üründe mi, satıcı ve gönderimde mi | Claude |
| 7 | Fırsat skoru | 100 × sıklık × olumsuzluk × yaygınlık | Yok, sadece hesap |

Yapay zekâ sadece okuma ve etiketleme yapıyor. Skorlar Python'da hesaplanıyor; aynı veri her zaman aynı sonucu veriyor. Modelin kritik iddiaları (örneğin "puan başka amaçla verilmiş") ancak yorumda birebir geçen bir alıntıyla kabul ediliyor.

## Doğruluk

111 yorum, modelin cevabı görülmeden elle etiketlendi ve model etiketleri bunlarla F1 skoruyla karşılaştırıldı ([analiz/degerlendirme.py](analiz/degerlendirme.py), [analiz/claude_karsilastirma.py](analiz/claude_karsilastirma.py)):

| F1 | Termos (50 yorum) | Spor ayakkabı (61 yorum) |
|---|---|---|
| Şikâyet var mı | 0.91 | 0.98 |
| Konu tespiti | 0.86 | 0.65 |
| Konu + duygu (ABSA) | 0.85 | 0.61 |
| Satıcı şikâyeti | 0.80 | 0.73 |

Değerler Claude Haiku 5.5'e ait. Aynı yorumlarda Gemini de aynı aralıkta sonuç verdi. Prompt'lar bu yorumlara bakılarak düzeltildiği için ölçüm biraz iyimser.

## Klasörler

| Klasör | İçerik |
|---|---|
| `scrapers/` | Beş pazaryeri için ürün ve yorum çekme |
| `config/` | PostgreSQL tabloları (SQLAlchemy) |
| `ai_agent/` | Rakip seçen yapay zekâ ajanı (Claude tool use) |
| `analiz/` | Temizleme, etiketleme, satıcı analizi, fırsat skoru, F1 ölçümü |
| `web/` | Flask sunucu ve site (HTML/CSS/JS, Plotly grafikleri) |
| `dashboard/` | Elle etiketleme aracı (Streamlit) |
| `testler/` | Kazıyıcı ve yorum filtresi testleri |
| `notlar/` | Proje boyunca alınan kararlar (Obsidian) |

## Kurulum

Gerekenler: Python 3.11+, PostgreSQL ve bir Anthropic API anahtarı.

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

1. `.env.example` dosyasını `.env` adıyla kopyalayıp API anahtarını ve veritabanı adresini yazın.
2. Tabloları oluşturun: `python config/database.py`
3. Siteyi açın: `python web/sunucu.py` ve ardından http://127.0.0.1:8050 (Windows'ta `Market Gap Analyzer.bat` ikisini birlikte yapıyor).

Yeni bir kategorinin analizi 15–40 dakika sürüyor; zamanın çoğu pazaryerlerinden veri çekmeye gidiyor.

## Sınırlar

- Sonuçlar bütün müşterileri değil, yorum yazanları anlatıyor.
- Her platformda arama sonuçlarının ilk 30 ürünü taranıyor; ürün başına en yeni 30 yorum inceleniyor.
- Veri çekme akademik amaçlı ve düşük hacimli. Kullanıcı adı ya da sipariş bilgisi saklanmıyor. Gerçek bir işletme pazaryerlerinin resmi API'lerini kullanmalı.
