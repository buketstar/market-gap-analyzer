import sys
import os
import time
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

# Proje ana klasörünü yola ekliyoruz ki Python 'config' klasörünü bulabilsin
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

# Veritabanı bağlantımızı ve tablolarımızı içe aktarıyoruz
from config.database import Session, Marka, Urun, Yorum

def amazon_yorumlari_cek(url, marka_adi, urun_adi, fiyat):
    print(f"\n{urun_adi} için tarayıcı başlatılıyor, veriler çekiliyor...")
    
    with sync_playwright() as p:
        # 1. HATA DÜZELTMESİ: Standart Chromium yerine gerçek Chrome ve kalıcı profil kullanıyoruz.
        profil_klasoru = os.path.join(BASE_DIR, "bot_profil")
        context = p.chromium.launch_persistent_context(
            user_data_dir=profil_klasoru,
            channel="chrome", # Orijinal Chrome'u kullanır (Bembeyaz ekranı/bot algılamasını engeller)
            headless=False,
            viewport={"width": 1280, "height": 800},
            # User-Agent'i sildik çünkü gerçek Chrome kendi orijinal kimliğini kullanmalı
        )
        
        page = context.pages[0]
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"Sayfa yüklenirken hata: {e}")

        print("Sayfa yüklendi, yorumların yüklenmesi için aşağı kaydırılıyor...")
        
        # Sayfayı yavaşça 4 kez aşağı kaydırıyoruz.
        for i in range(4):
            page.mouse.wheel(0, 1500)
            page.wait_for_timeout(2000) # Her kaydırmada 2 saniye bekle
        
        html_icerigi = page.content()
        soup = BeautifulSoup(html_icerigi, 'html.parser')
        
        # Amazon yorumları "review" data-hook'u altında tutar
        yorum_bloklari = soup.find_all("div", {"data-hook": "review"})
        print(f"Tespit edilen yorum bloğu sayısı: {len(yorum_bloklari)}")
        
        cekilen_yorumlar = []
        
        # 2. HATA DÜZELTMESİ: "0 Yorum" hatasını önleyen, agresif veri çekme döngüsü
        for i, blok in enumerate(yorum_bloklari):
            try:
                # PUANI ÇEK (Sınıf adında a-star- geçen etiketi bul)
                puan = 0
                puan_alani = blok.find("i", class_=lambda x: x and "a-star-" in x)
                if puan_alani:
                    siniflar = puan_alani.get("class", [])
                    for sinif in siniflar:
                        if "a-star-" in sinif:
                            puan = int(sinif.replace("a-star-", "")[0]) # "4-5" yazsa bile 4'ü alır
                            break

                # METNİ ÇEK (Amazon'un kullandığı tüm olası etiketleri deniyoruz)
                metin = ""
                metin_alani = (
                    blok.find(attrs={"data-hook": "review-body"}) or 
                    blok.find(class_="review-text-content") or 
                    blok.find(class_="review-text")
                )
                
                if metin_alani:
                    metin = metin_alani.get_text(separator=" ", strip=True)
                else:
                    # Etiketler değişmişse tüm bloğun içindeki metni zorla al
                    metin = blok.get_text(separator=" ", strip=True)

                if not metin or metin == "":
                    continue # Boş yorumları (sadece yıldız verenleri) atla

                cekilen_yorumlar.append({
                    "metin": metin,
                    "puan": puan,
                    "tarih": "Güncel"
                })
                
            except Exception as e:
                print(f"{i+1}. yorum okunurken hata oldu: {e}")
        
        # İşlemin bittiğini görmek için 5 saniye bekletiyoruz
        page.wait_for_timeout(5000)
        context.close()
        
        print(f"Siteden toplam {len(cekilen_yorumlar)} yorum başarıyla çekildi.")
        
        # Eğer yorum geldiyse SQL'e kaydet
        if len(cekilen_yorumlar) > 0:
            veritabanina_kaydet(marka_adi, urun_adi, fiyat, url, cekilen_yorumlar)

def veritabanina_kaydet(marka_adi, urun_adi, fiyat, url, yorumlar_listesi):
    session = Session()
    try:
        marka = session.query(Marka).filter_by(marka_adi=marka_adi).first()
        if not marka:
            marka = Marka(marka_adi=marka_adi)
            session.add(marka)
            session.commit()
        
        urun = session.query(Urun).filter_by(urun_adi=urun_adi).first()
        if not urun:
            urun = Urun(marka_id=marka.marka_id, urun_adi=urun_adi, mevcut_fiyat=fiyat, link=url)
            session.add(urun)
            session.commit()
        
        eklenen_sayi = 0
        for yrm in yorumlar_listesi:
            mevcut = session.query(Yorum).filter_by(yorum_metni=yrm["metin"]).first()
            if not mevcut:
                yeni_yorum = Yorum(
                    urun_id=urun.urun_id,
                    yorum_metni=yrm["metin"],
                    kullanici_puani=yrm["puan"],
                    yorum_tarihi=yrm["tarih"],
                    platform="Amazon"
                )
                session.add(yeni_yorum)
                eklenen_sayi += 1
                
        session.commit()
        print(f"SQL Veritabanına {eklenen_sayi} YENİ yorum başarıyla kaydedildi!\n")
        
    except Exception as e:
        session.rollback()
        print(f"Kayıt sırasında veritabanı hatası oluştu: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    TEST_URL = "https://www.amazon.com.tr/Anker-Soundcore-Bluetooth-Kulakl%C4%B1k-G%C3%BCr%C3%BClt%C3%BC/dp/B0B1LVC5VZ"
    amazon_yorumlari_cek(
        url=TEST_URL,
        marka_adi="Anker",
        urun_adi="Soundcore Life P3i",
        fiyat=1299.00
    )