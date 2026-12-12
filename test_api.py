import os
import urllib.request
import json
from dotenv import load_dotenv

# .env dosyasından şifremizi alıyoruz
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"

try:
    print("Google sunucularına bağlanılıyor, yetkili modeller aranıyor...\n")
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode())
        
        print("--- API ANAHTARINIZIN DESTEKLEDİĞİ MODELLER ---")
        for m in data.get("models", []):
            # Sadece metin üretebilen (generateContent) modelleri listeliyoruz
            if "generateContent" in m.get("supportedGenerationMethods", []):
                # Başındaki "models/" kısmını silip sadece adı yazdırıyoruz
                print(m["name"].replace("models/", ""))
                
except Exception as e:
    print("Bir hata oluştu:", e)