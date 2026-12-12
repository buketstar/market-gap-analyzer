import sys
import os
import re
import time
import html
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from scrapers.ortak import istek_at, yeni_oturum, yorumlari_kaydet

PLATFORM = "AliExpress"
ISTEK_BASLIKLARI = {"Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"}

# AliExpress'in ürün sayfasındaki yorum listesini besleyen JSON servisi.
# Sayfa HTML'i yerine buradan okumak sadece kullanıcı yorumlarını getirir (arayüz metni gelmez).
FEEDBACK_API = (
    "https://feedback.aliexpress.com/pc/searchEvaluation.do"
    "?productId={urun_no}&lang=tr_TR&country=TR&page={sayfa}&pageSize=20"
    "&filter=all&sort=complex_default"
)

AYLAR = {"oca": 1, "şub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6,
         "tem": 7, "ağu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12,
         # global bölgede tarih İngilizce gelebiliyor
         "jan": 1, "feb": 2, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}


# Teslimat ülkesi sonucu tamamen değiştiriyor (2026-10-19, ilk 6 ürünün toplam yorum sayısı):
#   "mascara":      TR 1 (alakasız ürünler) · US 87 · DE 85 · FR 73 · ES 85 (kirpik aksesuarları) · GB 4.690 (gerçek maskaralar)
#   "thermos mug":  US 990 · GB 3.112
# Birçok ülke kozmetik gönderimini kısıtlıyor; İngiltere her iki kategoride de en geniş katalogu veriyor.
TESLIMAT_BOLGESI = "site=glo&c_tp=GBP&region=GB&b_locale=en_US"

# Aramada her ürünün yorum sayısı ayrı bir istekle soruluyor (30 ürün = 30 istek); aralarında beklenir
SAYI_ISTEGI_BEKLEME = 1.5  # saniye


def ali_oturum():
    """AliExpress oturumu; teslimat ülkesi İngiltere (bkz. TESLIMAT_BOLGESI)."""
    http = yeni_oturum()
    http.cookies.set("aep_usuc_f", TESLIMAT_BOLGESI, domain=".aliexpress.com")
    return http


def tarih_oku(metin):
    """'10 Eyl 2026' / '10 Sep 2026' / 'Sep 10, 2026' -> '2026-09-10'"""
    metin = metin or ""
    eslesme = re.match(r"(\d{1,2})\s+(\w+)\.?\s+(\d{4})", metin)
    if eslesme:
        gun, ay, yil = eslesme.groups()
    else:
        eslesme = re.match(r"(\w+)\.?\s+(\d{1,2}),?\s+(\d{4})", metin)
        if not eslesme:
            return None
        ay, gun, yil = eslesme.groups()
    ay = ay.lower()[:3]
    if ay not in AYLAR:
        return None
    return f"{yil}-{AYLAR[ay]:02d}-{int(gun):02d}"


def json_metin(ham):
    """Sayfadaki JSON'dan regex'le alınmış metni çözer: 'X\\u0026W' -> 'X&W'; ardından HTML kaçışlarını (&amp;) da."""
    try:
        metin = json.loads(f'"{ham}"')
    except ValueError:
        metin = ham
    return html.unescape(metin)


def urun_no_bul(url):
    """URL'den AliExpress ürün numarasını çıkarır. Örn: /item/1005006123456789.html"""
    eslesme = re.search(r"/item/(\d+)\.html", url) or re.search(r"productId=(\d+)", url)
    return eslesme.group(1) if eslesme else None


def urun_ara(sorgu, adet=5):
    """AliExpress'te arama yapar; [{platform, baslik, link, puan, degerlendirme_sayisi, satis_adedi, fiyat, para_birimi, marka}].
    Sayfa başına ~60 ürün. Fiyat teslimat ülkesinin para biriminde (İngiltere → GBP). Marka bilgisi yok."""
    slug = re.sub(r"\s+", "-", sorgu.strip().lower())
    # Not: SortType=total_tranpro_desc (satışa göre) aramayı yok sayıp alakasız çok satanları getiriyor; kullanmıyoruz
    http = ali_oturum()
    cevap = istek_at(http, f"https://www.aliexpress.com/w/wholesale-{slug}.html", headers=ISTEK_BASLIKLARI)
    if cevap is None:
        return []

    # Her ürünün verisi kendi "productId"sinden bir sonraki ürünün "productId"sine kadar uzanır
    konumlar = [(m.group(1), m.start()) for m in re.finditer(r'"productId":"(\d+)"', cevap.text)]
    parcalar = {}
    for i, (no, bas) in enumerate(konumlar):
        son = konumlar[i + 1][1] if i + 1 < len(konumlar) else bas + 8000
        parcalar.setdefault(no, cevap.text[bas:son])

    sonuclar = []
    sayi_servisi_acik = True  # yorum servisi bir kez engellerse kalan ürünler için sorulmaz
    # Ürünler arama sonuç verisindeki "productId" sırasıyla okunur. Sayfadaki /item/ linkleri kullanılmaz:
    # "Related Searches" kutusu da /item/ linki içeriyor ve bunlar arama sonucu değil.
    for urun_no in parcalar:
        # Arama sonucundaki ürün verisi: başlık, yıldız, satış adedi ("20 satıldı"), fiyat
        parca = parcalar[urun_no]
        # Başlık JSON metni: & (&), \" gibi kaçışlar içerir → json_metin ile çözülür
        baslik = re.search(r'"displayTitle":"((?:[^"\\]|\\.)+)"', parca)
        yildiz = re.search(r'"starRating":([\d.]+)', parca)
        satis = re.search(r'"tradeDesc":"([\d.,]+)', parca)
        # "salePrice":{"discount":58,...,"currencyCode":"GBP","minPrice":3.8,"formattedPrice":"£3.80",...}
        fiyat_blogu = re.search(r'"salePrice":\{([^}]*)\}', parca)
        fiyat = re.search(r'"minPrice":([\d.]+)', fiyat_blogu.group(1)) if fiyat_blogu else None
        para = re.search(r'"currencyCode":"(\w+)"', fiyat_blogu.group(1)) if fiyat_blogu else None

        # AliExpress aramada yorum sayısı vermiyor; ürün başına yorum servisine soruluyor.
        # İstekler arasında bekleniyor; servis engellerse kalan ürünler için tekrar denenmiyor.
        degerlendirme = None
        if sayi_servisi_acik:
            if sonuclar:
                time.sleep(SAYI_ISTEGI_BEKLEME)
            degerlendirme = yorum_sayisi(http, urun_no)
            if degerlendirme == ENGELLENDI:
                degerlendirme = None
                sayi_servisi_acik = False
                print("  ⚠️ AliExpress yorum servisi cevap vermedi; kalan ürünlerin değerlendirme sayısı boş kalacak.")
        sonuclar.append({
            "platform": PLATFORM,
            "baslik": json_metin(baslik.group(1)) if baslik else f"AliExpress ürünü {urun_no}",
            "link": f"https://www.aliexpress.com/item/{urun_no}.html",
            "puan": float(yildiz.group(1)) if yildiz else None,
            "degerlendirme_sayisi": degerlendirme,
            "satis_adedi": int(re.sub(r"\D", "", satis.group(1))) if satis else None,
            "fiyat": float(fiyat.group(1)) if fiyat else None,
            "para_birimi": para.group(1) if para else None,
            "marka": None,
        })
        if len(sonuclar) >= adet:
            break
    return sonuclar


ENGELLENDI = "engellendi"


def yorum_sayisi(http, urun_no):
    """Ürünün toplam değerlendirme sayısını yorum servisinden okur (yazısız yıldız puanları dahil).
    Servis cevap verip sayı göndermezse None, hiç cevap vermez ya da JSON yerine bot doğrulaması
    döndürürse ENGELLENDI döner."""
    cevap = istek_at(http, FEEDBACK_API.format(urun_no=urun_no, sayfa=1),
                     headers={"Referer": f"https://www.aliexpress.com/item/{urun_no}.html"})
    if cevap is None:
        return ENGELLENDI
    try:
        return (cevap.json().get("data") or {}).get("totalNum")
    except ValueError:
        return ENGELLENDI


AZAMI_YORUM = 200  # en yeniyi bulmak için okunacak en fazla yorum


def servisten_yorumlar(http, urun_no):
    """Yorumları EN YENİ ÖNCE verir. Servis sort parametresini yok sayıyor (complex_default, latest, newest, time…
    hepsi aynı sırayı döndürdü, 2026-11-30); bu yüzden en fazla AZAMI_YORUM yorum okunup tarihe göre sıralanır."""
    yorumlar = list(_servis_sirasiyla(http, urun_no))
    yorumlar.sort(key=lambda y: str(y[2] or ""), reverse=True)  # tarihsiz yorumlar sona
    yield from yorumlar


def _servis_sirasiyla(http, urun_no):
    """Feedback servisini sayfa sayfa gezer, her yorumu (metin, puan, tarih) servisin sırasıyla verir."""
    okunan = 0
    for sayfa in range(1, 51):
        if okunan >= AZAMI_YORUM:
            return
        cevap = istek_at(http, FEEDBACK_API.format(urun_no=urun_no, sayfa=sayfa),
                         headers={"Referer": f"https://www.aliexpress.com/item/{urun_no}.html"})
        try:
            liste = ((cevap.json().get("data") or {}).get("evaViewList") or []) if cevap else []
        except ValueError:
            print("  Yorum servisi JSON yerine farklı bir içerik döndürdü (muhtemelen bot doğrulaması).")
            return
        if not liste:
            return
        okunan += len(liste)

        for kayit in liste:
            # buyerEval 0-100 arasıdır (100 = 5 yıldız). Orijinal metni saklıyoruz; çeviri analiz aşamasında yapılır.
            puan = kayit.get("buyerEval")
            puan = max(1, min(5, round(puan / 20))) if puan is not None else None
            yield kayit.get("buyerFeedback"), puan, tarih_oku(kayit.get("evalDate"))

        time.sleep(1)


def urun_adi_bul(http, temel_url):
    """Ürün sayfasında <title> boş geliyor; ad og:title etiketinde ("... - AliExpress 15")."""
    sayfa = istek_at(http, temel_url, headers=ISTEK_BASLIKLARI)
    if sayfa is None:
        return None
    baslik = re.search(r'property="og:title"\s+content="([^"]+)"', sayfa.text)
    if not baslik:
        return None
    return re.sub(r"\s*-\s*AliExpress(\s+\d+)?\s*$", "", html.unescape(baslik.group(1))).strip()[:255] or None


def temel_link(url):
    """Ürünün veritabanında saklanan linki (önbellek bu linkle ürünü tanır); geçersiz linkte None."""
    urun_no = urun_no_bul(url)
    return f"https://www.aliexpress.com/item/{urun_no}.html" if urun_no else None


def kazimaya_basla(url, hedef_yorum_sayisi, kategori=None):
    """Ürünün yorumlarını çekip kaydeder; ajan için bir özet sözlüğü döndürür."""
    print(f"\n🚀 AliExpress: hedef {hedef_yorum_sayisi} yorum.")

    urun_no = urun_no_bul(url)
    if not urun_no:
        print("URL'den ürün numarası bulunamadı. Link '/item/<numara>.html' formatında olmalı.")
        return {"platform": PLATFORM, "link": url, "kaydedilen": 0, "hata": "Geçersiz AliExpress linki"}
    temel_url = temel_link(url)

    http = ali_oturum()
    urun_adi = urun_adi_bul(http, temel_url) or f"AliExpress ürünü {urun_no}"

    kaynak = servisten_yorumlar(http, urun_no)
    return yorumlari_kaydet(temel_url, urun_adi, PLATFORM, kaynak, hedef_yorum_sayisi, kategori)


if __name__ == "__main__":
    print("\n🛠️ SADECE AliExpress KAZIYICISI TEST EDİLİYOR 🛠️")
    test_url = input("AliExpress Ürün Linkini Yapıştırın:\n> ").strip()
    try:
        test_hedef = int(input("Kaç Yorum Çekilsin? (Örn: 10):\n> ").strip())
        kazimaya_basla(test_url, test_hedef)
    except ValueError:
        print("Lütfen rakam girin.")
