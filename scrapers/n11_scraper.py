import sys
import os
import time
import re
import json
from urllib.parse import quote_plus, urlparse
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from scrapers.ortak import istek_at, sayfa_al, ms_tarih, yorumlari_kaydet, fiyat_oku

PLATFORM = "n11"


def kart_bilgileri(soup):
    """Her ürün kartındaki puanı ve değerlendirme sayısını linke eşler: {yol: (puan, sayi)}.
    Kartta: <i class="rate-stars-active" style="width:90%"> (yıldız çubuğu, %100 = 5) ve
    <div class="rate-number-text">(28)</div>. Sponsorlu kutulardaki kartlar (product-deal-...) bu öğeleri
    taşımaz; aynı ürün hem sponsorlu kutuda hem listede çıkarsa puanı olan kart kazanır."""
    bilgiler = {}
    for a in soup.select('a[href^="/urun/"]'):
        yol = a["href"].split("?")[0]
        if bilgiler.get(yol, (None, None))[1] is not None:
            continue
        cubuk = a.select_one(".rate-stars-active")
        sayi = a.select_one(".rate-number-text")
        genislik = re.search(r"width:\s*([\d.]+)%", cubuk.get("style", "")) if cubuk else None
        sayi_metni = re.sub(r"\D", "", sayi.get_text()) if sayi else ""
        adet = int(sayi_metni) if sayi_metni else None
        # Değerlendirmesi olmayan üründe çubuk %0 görünür; bu "0 puan" değil, "puan yok" demek
        puan = round(float(genislik.group(1)) / 20, 1) if genislik and adet else None
        bilgiler[yol] = (puan, adet)
    return bilgiler


def urun_ara(sorgu, adet=5):
    """n11'de arama yapar; [{platform, baslik, link, puan, degerlendirme_sayisi, fiyat, para_birimi, marka}].
    Ad, marka ve fiyat sayfadaki ld+json ürün listesinden (sayfa başına 20), değerlendirme sayısı karttan."""
    sonuclar = []
    gorulen = set()
    for sayfa in range(1, 4):
        url = f"https://www.n11.com/arama?q={quote_plus(sorgu)}" + (f"&pg={sayfa}" if sayfa > 1 else "")
        _, cevap = sayfa_al(url, "/urun/")
        if cevap is None:
            break
        soup = BeautifulSoup(cevap.text, "html.parser")
        kartlar = kart_bilgileri(soup)

        liste = []
        for blok in soup.select('script[type="application/ld+json"]'):
            try:
                veri = json.loads(blok.string or "")
            except ValueError:
                continue
            if isinstance(veri, dict) and veri.get("@type") == "ItemList":
                liste = [e.get("item") or {} for e in veri.get("itemListElement") or []]
        if not liste:
            break

        for urun in liste:
            yol = urlparse(urun.get("url", "")).path
            if not yol.startswith("/urun/") or yol in gorulen:
                continue
            gorulen.add(yol)
            puan, adet_ = kartlar.get(yol, (None, None))
            sonuclar.append({
                "platform": PLATFORM,
                "baslik": urun.get("name") or yol.rsplit("/", 1)[-1],
                "link": "https://www.n11.com" + yol,
                "puan": puan,
                "degerlendirme_sayisi": adet_,
                "fiyat": fiyat_oku((urun.get("offers") or {}).get("price")),
                "para_birimi": "TRY",
                "marka": (urun.get("brand") or {}).get("name"),
            })
            if len(sonuclar) >= adet:
                return sonuclar
        time.sleep(1)
    return sonuclar


def servisten_yorumlar(http, urun_id, referer):
    """n11 yorumları sayfa yüklendikten sonra /getProductReviews servisinden gelir.
    Her yorumu (metin, puan, tarih) olarak verir."""
    sayfa_no = 1
    while True:
        cevap = istek_at(
            http, f"https://www.n11.com/getProductReviews/{urun_id}?currentPage={sayfa_no}&sortOrder=RECENT",
            headers={"Accept": "application/json, text/plain, */*", "Referer": referer},
        )
        veri = cevap.json() if cevap else {}
        yorumlar = veri.get("productFeedBackReviewList") or []
        if not yorumlar:
            return

        for yorum in yorumlar:
            yield yorum.get("contents"), yorum.get("scoreAsStar"), ms_tarih(yorum.get("createDate"))

        if (veri.get("pagination") or {}).get("lastPage", True):
            return
        sayfa_no += 1
        time.sleep(2)


def temel_link(url):
    """Ürünün veritabanında saklanan linki (önbellek bu linkle ürünü tanır)."""
    return url.split("?")[0].rstrip("/")


def kazimaya_basla(url, hedef_yorum_sayisi, kategori=None):
    """Ürünün yorumlarını çekip kaydeder; ajan için bir özet sözlüğü döndürür."""
    print(f"\n🚀 n11: hedef {hedef_yorum_sayisi} yorum.")

    temel_url = temel_link(url)

    # Yorum servisi n11'in iç ürün ID'sini istiyor; onu ürün sayfasından buluyoruz
    http, cevap = sayfa_al(temel_url, "productId")
    if cevap is None:
        return {"platform": PLATFORM, "link": temel_url, "kaydedilen": 0, "hata": "Ürün sayfası açılamadı"}
    eslesme = re.search(r'pd=(\d+)', cevap.text) or re.search(r'"productId":\s*"?(\d+)', cevap.text)
    if not eslesme:
        return {"platform": PLATFORM, "link": temel_url, "kaydedilen": 0, "hata": "Ürün ID'si bulunamadı"}

    baslik = re.search(r"<h1[^>]*>(.*?)</h1>", cevap.text, re.S)
    urun_adi = re.sub(r"<[^>]+>", "", baslik.group(1)).strip() if baslik else \
        re.sub(r"-\d+$", "", temel_url.split("/")[-1]).replace("-", " ").capitalize()

    kaynak = servisten_yorumlar(http, eslesme.group(1), temel_url)
    return yorumlari_kaydet(temel_url, urun_adi[:255], PLATFORM, kaynak, hedef_yorum_sayisi, kategori)


if __name__ == "__main__":
    print("\n🛠️ SADECE n11 KAZIYICISI TEST EDİLİYOR 🛠️")
    test_url = input("n11 Ürün Linkini Yapıştırın:\n> ").strip()
    try:
        test_hedef = int(input("Kaç Yorum Çekilsin? (Örn: 10):\n> ").strip())
        kazimaya_basla(test_url, test_hedef)
    except ValueError:
        print("Lütfen rakam girin.")
