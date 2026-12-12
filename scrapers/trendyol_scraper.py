import sys
import os
import time
import re
import json
from urllib.parse import quote

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from scrapers.ortak import istek_at, yeni_oturum, yedekli, ms_tarih, yorumlari_kaydet

PLATFORM = "Trendyol"
API_BASLIKLARI = {"Referer": "https://www.trendyol.com/", "Origin": "https://www.trendyol.com"}
ULKE_PARAMETRELERI = "&culture=tr-TR&storefrontId=1&countryCode=TR&language=tr&channelId=1"

# Trendyol'un yorum sekmesini besleyen JSON servisi.
# Sayfa HTML'inde sadece fotoğraflı ilk ~30 yorum bulunur ve ?pi= parametresi sayfa değiştirmez;
# tüm yorumlar, gerçek puanları ve tarihleriyle bu servisten gelir.
# Sıralama: en yeni önce (orderBy=CreatedDate). Eskiden orderBy=Score idi → ilk 12 yorumun 12'si 5★ geliyordu
# (yüksek puanlılar önce; örneklem olumluya yanlı). Değişiklik 2026-11-30.
YORUM_API = (
    "https://apigw.trendyol.com/discovery-storefront-trproductgw-service/api/review-read/product-reviews/detailed"
    "?contentId={urun_no}&page={sayfa}&pageSize=20&order=DESC&orderBy=CreatedDate" + ULKE_PARAMETRELERI
)
ARAMA_API = (
    "https://apigw.trendyol.com/discovery-sfint-search-service/api/search/products"
    "?q={q}&qt={q}&st={q}&os=1&pi=1" + ULKE_PARAMETRELERI
)


def urun_ara(sorgu, adet=5):
    """Trendyol'da arama yapar; [{platform, baslik, link, puan, degerlendirme_sayisi, fiyat, para_birimi, marka}].
    Sayfa başına 36 ürün; adet daha fazlaysa sonraki sayfalara geçer."""
    http = yeni_oturum()
    istek_at(http, "https://www.trendyol.com/")  # arama servisi ana sayfa çerezlerini istiyor
    q = quote(sorgu)

    sonuclar = []
    for sayfa in range(1, 4):
        cevap = istek_at(http, ARAMA_API.format(q=q).replace("&pi=1", f"&pi={sayfa}"), headers=API_BASLIKLARI)
        urunler = (cevap.json().get("products") or []) if cevap else []
        if not urunler:
            break
        for urun in urunler:
            if (urun.get("advert") or {}).get("advertId"):
                continue  # reklamlı ürünleri atla (advert alanı her üründe var, reklamda advertId dolu)
            degerlendirme = urun.get("ratingScore") or {}
            fiyat = urun.get("price") or {}
            sonuclar.append({
                "platform": PLATFORM,
                "baslik": f"{urun.get('brand') or ''} {urun.get('name') or ''}".strip(),
                "link": "https://www.trendyol.com" + urun["url"].split("?")[0],
                "puan": round(degerlendirme.get("averageRating") or 0, 1) or None,
                "degerlendirme_sayisi": degerlendirme.get("totalCount"),
                "fiyat": fiyat.get("discountedPrice") or fiyat.get("current"),
                "para_birimi": "TRY",
                "marka": urun.get("brand"),
            })
            if len(sonuclar) >= adet:
                return sonuclar
        time.sleep(1)
    return sonuclar


def servisten_yorumlar(http, urun_no):
    """Yorum servisini sayfa sayfa gezer, her yorumu (metin, puan, tarih) olarak verir."""
    sayfa_no = 0
    while True:
        cevap = istek_at(http, YORUM_API.format(urun_no=urun_no, sayfa=sayfa_no), headers=API_BASLIKLARI)
        sonuc = (cevap.json().get("result") or {}) if cevap else {}
        if not sonuc.get("reviews"):
            return

        for kayit in sonuc["reviews"]:
            yield kayit.get("comment"), kayit.get("rate"), ms_tarih(kayit.get("createdAt"))

        toplam_sayfa = (sonuc.get("summary") or {}).get("totalPages") or 0
        sayfa_no += 1
        if sayfa_no >= toplam_sayfa:
            return
        time.sleep(2)


def sayfadan_yorumlar(http, temel_url):
    """Yedek yöntem: servis engellenirse ürün sayfasına gömülü fotoğraflı yorumları (en fazla ~30) okur."""
    print("📄 Yorum servisi kullanılamadı, ürün sayfasındaki yorumlar okunuyor...")
    cevap = istek_at(http, f"{temel_url}/yorumlar")
    if cevap is None:
        return

    html_icerik = cevap.content.decode("utf-8", errors="ignore")
    bolum = re.search(r'"reviewImages":(\{"content":\[.*?\],"totalPages":\d+,"totalElements":\d+\})', html_icerik)
    if not bolum:
        return

    for kayit in json.loads(bolum.group(1))["content"]:
        yield kayit.get("comment"), kayit.get("rate"), ms_tarih(kayit.get("lastModifiedDate"))


def temel_link(url):
    """Ürünün veritabanında saklanan linki (önbellek bu linkle ürünü tanır)."""
    return url.split("?")[0].rstrip("/")


def kazimaya_basla(url, hedef_yorum_sayisi, kategori=None):
    """Ürünün yorumlarını çekip kaydeder; ajan için bir özet sözlüğü döndürür."""
    print(f"\n🚀 Trendyol: hedef {hedef_yorum_sayisi} yorum.")

    temel_url = temel_link(url)
    eslesme = re.search(r"-p-(\d+)", temel_url)
    if not eslesme:
        print("URL'den ürün numarası bulunamadı. Link '...-p-123456789' formatında olmalı.")
        return {"platform": PLATFORM, "link": url, "kaydedilen": 0, "hata": "Geçersiz Trendyol linki"}
    urun_no = eslesme.group(1)

    urun_adi = re.sub(r"-p-\d+$", "", temel_url.split("/")[-1]).replace("-", " ").capitalize()
    http = yeni_oturum()
    kaynak = yedekli(lambda: servisten_yorumlar(http, urun_no), lambda: sayfadan_yorumlar(http, temel_url))
    return yorumlari_kaydet(temel_url, urun_adi, PLATFORM, kaynak, hedef_yorum_sayisi, kategori)


if __name__ == "__main__":
    print("\n🛠️ SADECE KAZIYICI TEST EDİLİYOR (API Kotası Harcanmaz) 🛠️")
    test_url = input("Trendyol Ürün Linkini Yapıştırın:\n> ").strip()
    try:
        test_hedef = int(input("Kaç Yorum Çekilsin? (Örn: 10):\n> ").strip())
        kazimaya_basla(test_url, test_hedef)
    except ValueError:
        print("Lütfen rakam girin.")
