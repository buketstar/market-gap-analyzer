import sys
import os
from google import genai
from dotenv import load_dotenv

# .env dosyasındaki gizli değişkenleri sisteme yüklüyoruz
load_dotenv() 

# Proje ana klasörünü yola ekliyoruz ki config klasörünü bulabilelim
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from config.database import Session, Yorum, Urun

# --- GEMINI API AYARLARI ---
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("HATA: .env dosyasında GEMINI_API_KEY bulunamadı!")
    sys.exit()

client = genai.Client(api_key=API_KEY)

def pazar_boslugu_analizi_yap():
    session = Session()
    try:
        # 1. Aşama: Veritabanındaki ürünleri listele
        urunler = session.query(Urun).all()
        
        if not urunler:
            print("❌ Veritabanında analiz edilecek ürün bulunamadı. Önce botları çalıştırın.")
            return

        print("\n" + "="*50)
        print("📊 VERİTABANINDAKİ KAYITLI ÜRÜNLER")
        print("="*50)
        
        for i, urun in enumerate(urunler):
            print(f"[{i+1}] {urun.urun_adi}")
        
        # 2. Aşama: Kullanıcıya hangi ürünü analiz etmek istediğini sor
        try:
            secim = int(input("\nAnaliz etmek istediğiniz ürünün numarasını girin: ")) - 1
            if secim < 0 or secim >= len(urunler):
                print("❌ Hatalı bir numara girdiniz.")
                return
            secilen_urun = urunler[secim]
        except ValueError:
            print("❌ Lütfen sadece rakam girin.")
            return

        # 3. Aşama: SADECE seçilen ürünün yorumlarını çek
        tum_yorumlar = session.query(Yorum).filter_by(urun_id=secilen_urun.urun_id).all()
        
        if not tum_yorumlar:
            print("❌ Bu ürüne ait yorum bulunamadı!")
            return
        
        # ⚡ İŞTE SİHİRLİ DOKUNUŞ: API limitine (503) takılmamak için sadece son 10 yorumu alıyoruz!
        analiz_edilecek_yorumlar = tum_yorumlar[-10:]
        
        print(f"\n🚀 {secilen_urun.urun_adi} için API'yi yormadan {len(analiz_edilecek_yorumlar)} adet yorum yapay zekaya gönderiliyor...\n")

        # Yorumları platform bilgisiyle birlikte derle
        derlenmis_yorumlar = ""
        for i, yorum in enumerate(analiz_edilecek_yorumlar):
            derlenmis_yorumlar += f"Yorum {i+1} (Platform: {yorum.platform}): {yorum.yorum_metni}\n"

        # 4. Aşama: Dinamik Prompt
        prompt = f"""
        Sen kıdemli bir veri analisti ve ürün geliştirme uzmanısın. 
        Aşağıda "{secilen_urun.urun_adi}" ürünü için farklı e-ticaret platformlarından çekilmiş gerçek müşteri yorumları bulunmaktadır. 
        Bu yorumları inceleyerek profesyonel bir "Pazar Boşluğu (Market Gap)" raporu sunmanı istiyorum.
        
        Lütfen raporu şu 3 başlık altında, net ve profesyonel bir dille oluştur:
        1. Müşterilerin En Sevdiği Özellikler (Artılar)
        2. Şikayet Edilen / Eksik Bulunan Özellikler (Eksiler)
        3. Pazar Boşluğu Fırsatı: Bir girişimci bu fiyat bandında pazara yeni bir ürün sürse, rakibini alt etmek için hangi özellikleri öne çıkarmalı?

        Müşteri Yorumları:
        {derlenmis_yorumlar}
        """

        print("🧠 Yapay Zeka (Gemini) verileri işliyor, pazar boşlukları aranıyor...\n")
        
        # Model adını senin sisteminde çalışan güncel isme çevirdik
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt
        )
        
        print("====== 🏆 YAPAY ZEKA PAZAR BOŞLUĞU ANALİZ RAPORU ======\n")
        print(response.text)
        print("\n======================================================")
        
    except Exception as e:
        print(f"Yapay zeka ile iletişim kurulurken hata oluştu: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    pazar_boslugu_analizi_yap()