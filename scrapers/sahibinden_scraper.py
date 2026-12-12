import sys
import os
import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# Veritabanı bağlantısı
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from config.database import Session, Yorum, Urun

def kazimaya_basla(url, hedef_yorum_sayisi):
    print(f"\n🚀 Sahibinden Botu (Hayalet Sızma Motoru) Uyandı!")
    print("Not: Sahibinden bir ilan sitesi olduğu için yorum yerine detaylı ilan açıklamaları toplanacaktır.")
    
    temel_url = url.split("?")[0]
    session = Session()
    
    try:
        urun_adi = "Sahibinden İlanı" 
        urun = session.query(Urun).filter_by(urun_adi=urun_adi).first()
        
        if not urun:
            urun = Urun(urun_adi=urun_adi, link=temel_url)
            session.add(urun)
            session.commit()

        print("Sahibinden'in agresif güvenlik duvarlarına yaklaşılıyor, tarayıcı başlatıldı...")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False, 
                channel="chrome", 
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 720}
            )
            
            page = context.new_page()
            
            page.goto(temel_url, timeout=60000)
            print("Sayfa yüklendi, anti-bot sistemlerini atlatmak için bekleniyor...")
            
            # Sahibinden anında CAPTCHA çıkarabilir, bot manuel müdahalene izin vermek için 5 saniye bekliyor
            time.sleep(5)
            
            page.evaluate("window.scrollBy(0, 500)")
            time.sleep(3)
            
            html = page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            # Sahibinden ilan açıklaması genelde "classifiedDescription" id'si içinde olur
            aciklama_kutusu = soup.find(id="classifiedDescription")
            
            if not aciklama_kutusu:
                aciklama_kutusu = soup # Eğer özel kutu yoksa tüm sayfayı tara
            
            tum_yazilar = aciklama_kutusu.find_all(["p", "span", "li"])
            
            sayfada_yorum_bulundu = False
            toplanan_yorum_sayisi = 0
            
            for yazi in tum_yazilar:
                if toplanan_yorum_sayisi >= hedef_yorum_sayisi:
                    break 
                    
                yorum_metni = yazi.text.strip()
                
                # Çok kısa verileri ve site arayüzü metinlerini filtrele
                if len(yorum_metni) < 30 or "Sahibinden" in yorum_metni or "İlan No" in yorum_metni:
                    continue
                    
                yeni_yorum = Yorum(
                    urun_id=urun.urun_id, 
                    yorum_metni=yorum_metni,
                    kullanici_puani=5, # İlan açıklaması olduğu için standart puan atanır
                    platform="Sahibinden"
                )
                session.add(yeni_yorum)
                toplanan_yorum_sayisi += 1
                sayfada_yorum_bulundu = True
                print(f"  [{toplanan_yorum_sayisi}] İlan verisi başarıyla çekildi!")
            
            session.commit()
            
            if not sayfada_yorum_bulundu:
                print("Veri bulunamadı. Sahibinden erişimi engellemiş veya sayfa yapısı farklı olabilir.")
                
            browser.close()
            print(f"\n✅ BÜYÜK ZAFER! Sahibinden'den toplam {toplanan_yorum_sayisi} veri satırı başarıyla çekildi.")

    except Exception as e:
        print(f"Beklenmeyen bir hata oluştu: {e}")
    finally:
        session.close()