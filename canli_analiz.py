import sys
import os
import time
from urllib.parse import urlparse
from google import genai
from dotenv import load_dotenv

# Proje dizinini ayarlıyoruz
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

# ⚡ DÜZELTME: Senin yazdığın "init_db" fonksiyonunu sisteme dahil ettik!
from config.database import Session, Yorum, Urun, init_db
from scrapers.platformlar import platform_bul, yorum_cek

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print("❌ HATA: .env dosyasında GEMINI_API_KEY bulunamadı!")
    sys.exit()

client = genai.Client(api_key=API_KEY)

def uctan_uca_analiz():
    # ⚡ KENDİ KENDİNİ ONARMA: Sistemin her açılışta senin tablolarını otomatik kurmasını sağlıyoruz.
    init_db()
    
    print("-" * 65)
    print("🚀 MARKET GAP ANALYZER - CANLI PAZAR BOŞLUĞU MOTORU")
    print("-" * 65)
    
    url = input("\nAnaliz edilecek ürünün tam linkini yapıştırın:\n> ").strip()
    if not url.startswith("http"):
        print("❌ Geçerli bir link girmediniz.")
        return
        
    try:
        hedef_yorum = int(input("Kaç adet müşteri yorumu analiz edilsin? (Örn: 50):\n> ").strip())
    except ValueError:
        print("❌ Lütfen sadece rakam girin.")
        return
        
    platform = platform_bul(url)
    if not platform:
        print(f"❌ Desteklenmeyen site: {urlparse(url).netloc}")
        return

    print("\n🔍 AŞAMA 1: HEDEF SİTEYE SIZILIYOR VE VERİLER TOPLANIYOR...")
    ozet = yorum_cek(url, hedef_yorum)  # 7 gün içinde çekilmişse önbellekten döner

    print("\n🧠 AŞAMA 2: YAPAY ZEKA YORUMLARI İŞLİYOR (PARÇALI ANALİZ BAŞLIYOR)...")
    session = Session()
    try:
        # Scraper'ın döndürdüğü ürünü analiz ediyoruz ("en son eklenen ürün" yanlış ürünü seçebiliyordu)
        urun = session.get(Urun, ozet.get("urun_id")) if ozet.get("urun_id") else None

        if not urun:
            print(f"❌ Veritabanında ürün bulunamadı. {ozet.get('hata') or ''}")
            return
            
        tum_yorumlar = session.query(Yorum).filter_by(urun_id=urun.urun_id).all()
        analiz_edilecekler = tum_yorumlar[-hedef_yorum:]
        
        if not analiz_edilecekler:
            print("❌ Analiz edilecek gerçek yorum bulunamadı. Lütfen daha çok yorumu olan bir ürün deneyin.")
            return

        # ⚡ BATCH PROCESSING (PARÇALI İŞLEME)
        paket_boyutu = 15
        
        print(f"📊 Toplam {len(analiz_edilecekler)} yorum, {paket_boyutu}'erli paketler halinde analiz edilecek.\n")
        
        for i in range(0, len(analiz_edilecekler), paket_boyutu):
            paket = analiz_edilecekler[i:i + paket_boyutu]
            
            derlenmis_yorumlar = "".join([f"Yorum {j+1}: {y.yorum_metni}\n" for j, y in enumerate(paket)])
            
            prompt = f"""
            Sen kıdemli bir veri analisti ve ürün geliştirme uzmanısın. 
            Aşağıda "{urun.urun_adi}" ürünü için yapılmış gerçek müşteri yorumlarının bir kısmı bulunmaktadır. 
            Bu yorumları inceleyerek kısa ve net bir "Pazar Boşluğu" mini-raporu sun.
            
            1. En Sevilenler (Artılar)
            2. Şikayetler (Eksiler)
            3. Pazar Boşluğu Fırsatı: Pazara yeni bir ürün sürülse bu eksikler nasıl avantaja çevrilir?

            Müşteri Yorumları:
            {derlenmis_yorumlar}
            """
            
            grup_no = (i // paket_boyutu) + 1
            print(f"⏳ Grup {grup_no} analizi yapılıyor ({len(paket)} yorum)...")
            
            max_deneme = 3
            for deneme in range(max_deneme):
                try:
                    response = client.models.generate_content(
                        model='gemini-flash-latest', 
                        contents=prompt
                    )
                    print(f"\n====== 🏆 GRUP {grup_no} ANALİZ RAPORU ======\n")
                    print(response.text)
                    print("==============================================\n")
                    break 
                except Exception as e:
                    hata_mesaji = str(e)
                    if "503" in hata_mesaji or "429" in hata_mesaji or "UNAVAILABLE" in hata_mesaji:
                        print(f"  ⚠️ Sunucu yoğun. 15 saniye bekleniyor... (Deneme {deneme+1}/{max_deneme})")
                        time.sleep(15)
                    else:
                        print(f"❌ Grup {grup_no} analizinde hata: {e}")
                        break
            else:
                print(f"❌ Grup {grup_no} için sunucuya ulaşılamadı. Sonraki gruba geçiliyor...")

            if i + paket_boyutu < len(analiz_edilecekler):
                print("💤 API dakikalık istek limitini korumak için 20 saniye motor soğutuluyor...\n")
                time.sleep(20)

    except Exception as e:
        print(f"❌ Beklenmeyen bir hata oluştu: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    uctan_uca_analiz()