import sys
import os
from urllib.parse import urlparse

# Proje dizinini ayarlıyoruz
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from scrapers.platformlar import PLATFORMLAR, platform_bul, yorum_cek

def ana_menu():
    print("-" * 60)
    print("🚀 MARKET GAP ANALYZER - GLOBAL KONTROL SİSTEMİ")
    print(f"Desteklenen Ağlar: {', '.join(PLATFORMLAR)}")
    print("-" * 60)
    
    url = input("Lütfen analiz edilecek ürünün tam linkini yapıştırın:\n> ").strip()
    
    if not url.startswith("http"):
        print("❌ Hata: Lütfen geçerli bir 'http' veya 'https' linki girin.")
        return

    try:
        hedef_yorum = int(input("Kaç adet yorum çekilsin? (Boş bırakılırsa 15):\n> ").strip() or 15)
    except ValueError:
        print("❌ Hata: Lütfen sadece rakam girin!")
        return

    # Kategori, ürünü testler\kontrol.py raporunda ve analizde gruplamak için kullanılır
    kategori = input("Ürünün kategorisi? (Örn: maskara. Boş bırakılırsa 'deneme'):\n> ").strip() or "deneme"

    platform = platform_bul(url)
    if not platform:
        print(f"❌ Desteklenmeyen site: {urlparse(url).netloc}")
        print(f"Desteklenen platformlar: {', '.join(PLATFORMLAR)}")
        return

    print(f"\n🔍 {platform} modülü tetikleniyor...")
    yorum_cek(url, hedef_yorum, kategori=kategori)  # 7 gün içinde çekilmişse önbellekten döner
    print(f"\nKontrol için: python testler\\kontrol.py \"{kategori}\" 10")

if __name__ == "__main__":
    ana_menu()