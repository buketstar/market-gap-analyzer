import sys
import os
import time
import re
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from scrapers.ortak import sayfa_al, yorumlari_kaydet, fiyat_oku

PLATFORM = "Amazon"

# Amazon girişinin saklandığı tarayıcı profili. İçinde oturum çerezleri var: kimseyle paylaşmayın.
PROFIL_KLASORU = os.path.join(BASE_DIR, "data", "amazon_profil")
GIRIS_BEKLEME_SURESI = 300  # saniye
DAHA_FAZLA_BUTONU = '[data-hook="show-more-button"]'

AYLAR = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6,
    "temmuz": 7, "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
}


def yildiz_oku(metin):
    """'5 yıldız üzerinden 4,0' / '4.0 out of 5 stars' metninden verilen puanı çıkarır."""
    eslesme = re.search(r"üzerinden\s+(\d)", metin) or re.search(r"(\d)(?:[.,]\d)?\s+out of", metin)
    return int(eslesme.group(1)) if eslesme else None


def tarih_oku(metin):
    """'Türkiye’de 21 Eylül 2026 tarihinde değerlendirildi' -> '2026-09-21'"""
    eslesme = re.search(r"(\d{1,2})\s+(\w+)\s+(\d{4})", metin)
    if not eslesme or eslesme.group(2).lower() not in AYLAR:
        return None
    gun, ay, yil = eslesme.groups()
    return f"{yil}-{AYLAR[ay.lower()]:02d}-{int(gun):02d}"


def engel_var_mi(page):
    """Giriş sayfasında ya da robot doğrulamasında (captcha) mıyız?"""
    return "/ap/" in page.url or page.locator('form[action*="validateCaptcha"]').count() > 0


def kullanicinin_gecmesini_bekle(page):
    """Giriş/captcha ekranı açıksa kullanıcının açılan pencereden geçmesini bekler."""
    if not engel_var_mi(page):
        return True
    print("🔐 Açılan Chrome penceresinden Amazon hesabınıza giriş yapın (veya doğrulamayı geçin).")
    print(f"   En fazla {GIRIS_BEKLEME_SURESI // 60} dakika bekleniyor...")
    bitis = time.time() + GIRIS_BEKLEME_SURESI
    while time.time() < bitis:
        time.sleep(2)
        if not engel_var_mi(page):
            print("✅ Giriş tamam, devam ediliyor.")
            return True
    print("❌ Süre doldu, giriş yapılmadı.")
    return False


def sayfadaki_yorumlar(html):
    """Sayfadaki yorum kartlarını (yorum_id, metin, puan, tarih) olarak döndürür."""
    soup = BeautifulSoup(html, "html.parser")
    yorumlar = []
    for kutu in soup.select('[data-hook="review"]'):
        metin_kutusu = (kutu.select_one('[data-hook="reviewRichContentContainer"]')
                        or kutu.select_one('[data-hook="review-body"]'))
        if not metin_kutusu:
            continue

        yildiz = kutu.select_one('[data-hook$="star-rating"]')
        tarih_kutusu = kutu.select_one('[data-hook="review-date"]')
        yorumlar.append((
            kutu.get("id"),
            metin_kutusu.get_text(" ", strip=True),
            yildiz_oku(yildiz.get_text(" ", strip=True)) if yildiz else None,
            tarih_oku(tarih_kutusu.get_text(strip=True)) if tarih_kutusu else None,
        ))
    return yorumlar


def urun_ara(sorgu, adet=5):
    """Amazon TR'de arama yapar; [{platform, baslik, link, puan, degerlendirme_sayisi, fiyat, para_birimi, marka}].
    Sponsorlu ürünler atlanır. Sayfa başına ~60 kart. Marka yalnızca moda kartlarında ayrı başlık olarak var."""
    _, cevap = sayfa_al(f"https://www.amazon.com.tr/s?k={quote_plus(sorgu)}", 's-search-result',
                        headers={"Accept-Language": "tr-TR,tr;q=0.9"})
    if cevap is None:
        return []

    soup = BeautifulSoup(cevap.text, "html.parser")
    sonuclar = []
    for kart in soup.select('div[data-component-type="s-search-result"][data-asin]'):
        asin = kart.get("data-asin")
        if not asin or "AdHolder" in (kart.get("class") or []) or kart.select_one(".puis-sponsored-label-text"):
            continue
        tarif = kart.select_one('[data-cy="title-recipe"]')
        if tarif and tarif.get_text(" ", strip=True).startswith("Sponsorlu"):
            continue
        # Moda kategorilerinde iki başlık var: marka ("adidas") + ürün adı ("Erkek Koşu Ayakkabısı")
        basliklar = [h.get_text(" ", strip=True) for h in kart.select("h2")]
        sayi = kart.select_one('a[href*="#customerReviews"] span, span.s-underline-text')
        sayi_metni = re.sub(r"\D", "", sayi.get_text()) if sayi else ""
        fiyat = kart.select_one(".a-price .a-offscreen")
        yildiz = kart.select_one(".a-icon-alt")  # "5 yıldız üzerinden 4,6"
        yildiz = re.search(r"üzerinden\s+([\d,]+)", yildiz.get_text()) if yildiz else None
        sonuclar.append({
            "platform": PLATFORM,
            "baslik": " ".join(basliklar) or f"Amazon {asin}",
            "link": f"https://www.amazon.com.tr/dp/{asin}",
            "puan": float(yildiz.group(1).replace(",", ".")) if yildiz else None,
            "degerlendirme_sayisi": int(sayi_metni) if sayi_metni else None,
            "fiyat": fiyat_oku(fiyat.get_text(strip=True)) if fiyat else None,
            "para_birimi": "TRY",
            "marka": basliklar[0] if len(basliklar) > 1 else None,
        })
        if len(sonuclar) >= adet:
            break
    return sonuclar


def tarayicidan_yorumlar(page, yorum_url):
    """Tüm yorumlar sayfasını okur, her yorumu (metin, puan, tarih) olarak verir.
    Amazon sayfa numarasını dikkate almıyor; yeni yorumlar "10 tane daha yorum göster" ile yüklenir.
    Tüketici yeterli yorumu aldığında okumayı bırakır, gereksiz tıklama yapılmaz."""
    print("📄 Tüm yorumlar sayfası açılıyor...")
    page.goto(yorum_url, timeout=60000)

    # Tüm yorumlar sayfası giriş ister; girilmemişse kullanıcı burada giriş yapar
    if engel_var_mi(page):
        if not kullanicinin_gecmesini_bekle(page):
            return
        page.goto(yorum_url, timeout=60000)
    time.sleep(2)

    gorulen_idler = set()
    while True:
        yeni_yorumlar = [y for y in sayfadaki_yorumlar(page.content()) if y[0] not in gorulen_idler]
        if not yeni_yorumlar:
            return
        for yorum_id, metin, puan, tarih in yeni_yorumlar:
            gorulen_idler.add(yorum_id)
            yield metin, puan, tarih

        buton = page.locator(DAHA_FAZLA_BUTONU)
        if buton.count() == 0:
            return
        onceki_adet = page.locator('[data-hook="review"]').count()
        buton.first.scroll_into_view_if_needed()
        buton.first.click()
        for _ in range(20):
            time.sleep(0.5)
            if page.locator('[data-hook="review"]').count() > onceki_adet:
                break
        time.sleep(1)


def asin_bul(url):
    eslesme = re.search(r'/(?:dp|gp/product|product-reviews)/([A-Z0-9]{10})', url)
    return eslesme.group(1) if eslesme else None


def temel_link(url):
    """Ürünün veritabanında saklanan linki (önbellek bu linkle ürünü tanır); geçersiz linkte None."""
    asin = asin_bul(url)
    return f"https://www.amazon.com.tr/dp/{asin}" if asin else None


def kazimaya_basla(url, hedef_yorum_sayisi, kategori=None):
    """Ürünün yorumlarını çekip kaydeder; ajan için bir özet sözlüğü döndürür."""
    print(f"\n🚀 Amazon: hedef {hedef_yorum_sayisi} yorum.")

    asin = asin_bul(url)
    if not asin:
        print("❌ Linkte ürün kodu (ASIN) bulunamadı.")
        return {"platform": PLATFORM, "link": url, "kaydedilen": 0, "hata": "Geçersiz Amazon linki"}
    urun_url = temel_link(url)
    yorum_url = f"https://www.amazon.com.tr/product-reviews/{asin}?reviewerType=all_reviews&sortBy=recent"  # en yeni önce

    try:
        with sync_playwright() as p:
            # Kalıcı profil: Amazon girişi bir kez yapılır, sonraki çalıştırmalarda hatırlanır
            tarayici = p.chromium.launch_persistent_context(
                PROFIL_KLASORU,
                channel="chrome",
                headless=False,
                locale="tr-TR",
                viewport={"width": 1280, "height": 800},
                args=["--disable-blink-features=AutomationControlled"],
            )
            page = tarayici.pages[0] if tarayici.pages else tarayici.new_page()

            print("📄 Ürün sayfası açılıyor...")
            page.goto(urun_url, timeout=60000)
            if not kullanicinin_gecmesini_bekle(page):
                tarayici.close()
                return {"platform": PLATFORM, "link": urun_url, "kaydedilen": 0, "hata": "Giriş yapılmadı"}

            baslik = page.locator("#productTitle")
            urun_adi = baslik.first.inner_text().strip()[:255] if baslik.count() > 0 else f"Amazon {asin}"

            kaynak = tarayicidan_yorumlar(page, yorum_url)
            ozet = yorumlari_kaydet(urun_url, urun_adi, PLATFORM, kaynak, hedef_yorum_sayisi, kategori)
            kaynak.close()
            tarayici.close()
            return ozet
    except Exception as e:
        print(f"❌ Hata: {e}")
        return {"platform": PLATFORM, "link": urun_url, "kaydedilen": 0, "hata": str(e)}

if __name__ == "__main__":
    print("\n🛠️ AMAZON KAZIYICISI 🛠️")
    test_url = input("Amazon Ürün Linkini Yapıştırın:\n> ").strip()
    try:
        test_hedef = int(input("Kaç Yorum Çekilsin?\n> ").strip())
        kazimaya_basla(test_url, test_hedef)
    except ValueError:
        print("Lütfen rakam girin.")
