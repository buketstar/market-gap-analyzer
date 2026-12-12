"""Beş platformun ajan araçlarını uçtan uca test eder: arama + yorum çekme.

Kategori adı (veritabanına yazılan, analizde gruplanan ad) ile arama sorgusu ayrıdır.
Bir platformda farklı sorgu gerekiyorsa Platform="sorgu" biçiminde verilir; kategori yine aynı kalır.

Önbellek: aynı arama 1 gün, aynı ürünün yorumları 7 gün içinde tekrar istenirse siteye gidilmez.
--yenile ile önbellek atlanır ve siteden yeniden çekilir.

Kullanım:
  python testler\\platform_testi.py                                           # tüm platformlar, "termos bardak", 15 yorum
  python testler\\platform_testi.py "termos bardak" 15 n11                    # tek platform
  python testler\\platform_testi.py "termos bardak" 15 AliExpress="thermos mug"   # AliExpress'te İngilizce ara
  python testler\\platform_testi.py "termos bardak" 15 --yenile               # önbelleği atla
"""
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import init_db
from scrapers.platformlar import PLATFORMLAR, urun_ara, yorum_cek


def main():
    yenile = "--yenile" in sys.argv
    argumanlar = [a for a in sys.argv[1:] if a != "--yenile"]
    kategori = argumanlar[0] if len(argumanlar) > 0 else "termos bardak"
    hedef = int(argumanlar[1]) if len(argumanlar) > 1 else 15

    # Kalan argümanlar: "Platform" veya "Platform=sorgu"
    sorgular = {}
    for arguman in argumanlar[2:]:
        platform, _, sorgu = arguman.partition("=")
        if platform not in PLATFORMLAR:
            sys.exit(f"Bilinmeyen platform: {platform}. Seçenekler: {', '.join(PLATFORMLAR)}")
        sorgular[platform] = sorgu or kategori
    if not sorgular:
        sorgular = {platform: kategori for platform in PLATFORMLAR}

    init_db()
    rapor = []
    for platform, sorgu in sorgular.items():
        print("\n" + "=" * 70 + f"\n{platform}: '{sorgu}' aranıyor (kategori: '{kategori}')\n" + "=" * 70)
        baslangic = time.time()
        urunler = urun_ara(platform, sorgu, adet=5, yenile=yenile)
        for u in urunler:
            print(f"  - {u['baslik'][:55]} | puan: {u['puan']} | değerlendirme: {u['degerlendirme_sayisi']}"
                  f" | satış: {u.get('satis_adedi')} | {u['link']}")
        if not urunler:
            rapor.append((platform, 0, 0, "arama sonuç vermedi", time.time() - baslangic))
            continue

        # En çok yorumlu ürünü seç
        secim = max(urunler, key=lambda u: u["degerlendirme_sayisi"] or u.get("satis_adedi") or 0)
        ozet = yorum_cek(secim["link"], hedef, kategori=kategori, yenile=yenile)
        durum = "önbellek" if ozet.get("onbellek") else (ozet.get("hata") or "")
        kayit = ozet.get("mevcut") if ozet.get("onbellek") else ozet.get("kaydedilen", 0)
        rapor.append((platform, len(urunler), kayit, durum, time.time() - baslangic))

    print("\n" + "=" * 70 + "\nÖZET\n" + "=" * 70)
    print(f"{'Platform':<12} {'Arama':>6} {'Yorum':>6} {'Süre (sn)':>10}  Not")
    for platform, bulunan, kaydedilen, durum, sure in rapor:
        print(f"{platform:<12} {bulunan:>6} {kaydedilen:>6} {sure:>10.0f}  {durum}")


if __name__ == "__main__":  # içe aktarılınca çalışmasın (2026-11-23'te kazara canlı test yapmıştı)
    main()
