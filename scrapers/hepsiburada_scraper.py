import sys
import os
import time
import re
import json
from urllib.parse import quote_plus
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from scrapers.ortak import istek_at, yeni_oturum, yedekli, yorumlari_kaydet, fiyat_oku

PLATFORM = "Hepsiburada"

# Hepsiburada'nın "Değerlendirmeler" bölümünü besleyen JSON servisi.
# Tüm yorumlar, gerçek yıldız puanları ve tarihleriyle buradan gelir.
YORUM_API = (
    "https://user-content-gw-hermes.hepsiburada.com/queryapi/v2/ApprovedUserContents"
    "?sku={sku}&from={baslangic}&size={adet}&sortField=createdAt&sortDirection=DESC"  # en yeni önce (2026-11-30)
)
SAYFA_BOYUTU = 20
ISTEK_BASLIKLARI = {"Referer": "https://www.hepsiburada.com/", "Origin": "https://www.hepsiburada.com"}


def urun_ara(sorgu, adet=5):
    """Hepsiburada'da arama yapar; [{platform, baslik, link, puan, degerlendirme_sayisi, fiyat, para_birimi, marka}].
    Sayfa başına 36 ürün; adet daha fazlaysa sonraki sayfalara geçer. Marka kartta ayrı yazmıyor (başlığın içinde)."""
    http = yeni_oturum()
    sonuclar = []
    gorulen = set()
    for sayfa in range(1, 4):
        cevap = istek_at(http, f"https://www.hepsiburada.com/ara?q={quote_plus(sorgu)}" + (f"&sayfa={sayfa}" if sayfa > 1 else ""))
        kartlar = BeautifulSoup(cevap.text, "html.parser").select("article") if cevap else []
        if not kartlar:
            break
        for kart in kartlar:
            a = kart.select_one('a[href*="-p-"], a[href*="-pm-"]')
            if not a or "/adservice" in a["href"]:
                continue
            yol = a["href"].split("?")[0]
            if yol in gorulen:
                continue
            gorulen.add(yol)

            # Kart metni: "Ürün puanı 3.8, 1888 değerlendirme"
            bilgi = re.search(r"Ürün puanı ([\d.]+), (\d+) değerlendirme", kart.get_text(" ", strip=True))
            fiyat = kart.select_one("[data-test-id*='price']")
            sonuclar.append({
                "platform": PLATFORM,
                "baslik": a.get("title") or yol.rsplit("/", 1)[-1],
                "link": "https://www.hepsiburada.com" + yol,
                "puan": float(bilgi.group(1)) if bilgi else None,
                "degerlendirme_sayisi": int(bilgi.group(2)) if bilgi else None,
                "fiyat": fiyat_oku(fiyat.get_text(" ", strip=True)) if fiyat else None,
                "para_birimi": "TRY",
                "marka": None,
            })
            if len(sonuclar) >= adet:
                return sonuclar
        time.sleep(1)
    return sonuclar


def servisten_yorumlar(http, sku):
    """Yorum servisini sayfa sayfa gezer, her yorumu (metin, puan, tarih) olarak verir."""
    baslangic = 0
    while True:
        cevap = istek_at(http, YORUM_API.format(sku=sku, baslangic=baslangic, adet=SAYFA_BOYUTU),
                         headers=ISTEK_BASLIKLARI)
        sonuc = cevap.json() if cevap else {}
        liste = ((sonuc.get("data") or {}).get("approvedUserContent") or {}).get("approvedUserContentList") or []
        if not liste:
            return

        for kayit in liste:
            metin = (kayit.get("review") or {}).get("content")
            yield metin, kayit.get("star"), (kayit.get("createdAt") or "")[:10] or None

        baslangic += SAYFA_BOYUTU
        if baslangic >= (sonuc.get("totalItemCount") or 0):
            return
        time.sleep(2)


def sayfadan_yorumlar(http, temel_url):
    """Yedek yöntem: servis çalışmazsa yorum sayfasına gömülü (ld+json) yorumları okur."""
    print("📄 Yorum servisi kullanılamadı, ürün sayfasındaki yorumlar okunuyor...")
    cevap = istek_at(http, f"{temel_url}-yorumlari")
    if cevap is None:
        return

    html_icerik = cevap.content.decode("utf-8", errors="ignore")
    for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_icerik, re.S):
        try:
            veri = json.loads(blok)
        except ValueError:
            continue
        for kayit in veri if isinstance(veri, list) else [veri]:
            if isinstance(kayit, dict) and kayit.get("@type") == "Review":
                puan = (kayit.get("reviewRating") or {}).get("ratingValue")
                yield kayit.get("reviewBody"), puan, kayit.get("datePublished")


def urun_sku_bul(http, temel_url):
    """'-pm-' linkleri ürün grubunu gösterir ve yorum servisi bu kodla boş döner.
    Yorumların bağlı olduğu asıl kodu sayfadan okur. Sayfa yorumları kendisi "skuList" ile ister;
    bu kod HBCV... biçiminde de, satıcı kodu biçiminde de (ör. SGGNRLORTL-BL) olabilir."""
    cevap = istek_at(http, f"{temel_url}-yorumlari")
    if cevap is None:
        return None
    eslesme = (re.search(r'\\?"skuList\\?":\[\\?"([^"\\]+)', cevap.text)
               or re.search(r'"sku":"(HBCV[0-9A-Z]+)"', cevap.text))
    return eslesme.group(1) if eslesme else None


def temel_link(url):
    """Ürünün veritabanında saklanan linki (önbellek bu linkle ürünü tanır)."""
    return re.sub(r"-yorumlari$", "", url.split("?")[0].rstrip("/"))


def kazimaya_basla(url, hedef_yorum_sayisi, kategori=None):
    """Ürünün yorumlarını çekip kaydeder; ajan için bir özet sözlüğü döndürür."""
    print(f"\n🚀 Hepsiburada: hedef {hedef_yorum_sayisi} yorum.")

    temel_url = temel_link(url)
    eslesme = re.search(r"-pm?-([A-Za-z0-9]+)$", temel_url)
    if not eslesme:
        print("URL'den ürün kodu bulunamadı. Link '...-p-HBCV0000XXXXXX' formatında olmalı.")
        return {"platform": PLATFORM, "link": url, "kaydedilen": 0, "hata": "Geçersiz Hepsiburada linki"}
    sku = eslesme.group(1)

    http = yeni_oturum()
    if "-pm-" in temel_url:
        sku = urun_sku_bul(http, temel_url) or sku
        print(f"Ürün grubu linki algılandı, yorumlar '{sku}' ürün kodundan okunacak.")

    urun_adi = re.sub(r"-pm?-[A-Za-z0-9]+$", "", temel_url.split("/")[-1]).replace("-", " ").capitalize()
    kaynak = yedekli(lambda: servisten_yorumlar(http, sku), lambda: sayfadan_yorumlar(http, temel_url))
    return yorumlari_kaydet(temel_url, urun_adi, PLATFORM, kaynak, hedef_yorum_sayisi, kategori)


if __name__ == "__main__":
    print("\n🛠️ SADECE Hepsiburada KAZIYICISI TEST EDİLİYOR 🛠️")
    test_url = input("Hepsiburada Ürün Linkini Yapıştırın:\n> ").strip()
    try:
        test_hedef = int(input("Kaç Yorum Çekilsin? (Örn: 10):\n> ").strip())
        kazimaya_basla(test_url, test_hedef)
    except ValueError:
        print("Lütfen rakam girin.")
