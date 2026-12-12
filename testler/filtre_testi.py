"""İçeriksiz yorum filtresinin (scrapers/yorum_filtresi.py) regresyon testi.

Örnekler topladığımız gerçek yorumlardan alındı. Filtre değiştirildiğinde bu test çalıştırılmalı:
hem bilgisiz yorumları elemeli hem de ürün hakkında bilgi veren yorumları tutmalı.

Kullanım: python testler\\filtre_testi.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.yorum_filtresi import icerikli_mi

# Ürün hakkında bilgi vermeyen yorumlar: kargo, satıcı, teşekkür, tek kelimelik övgü
ELENMELI = [
    "Hızlı teslimat teşekkürler",
    "Hediye için teşekkürler 🥹",
    "Magazaya hızlı gönderimi için teşekkürler",
    "Ürün çok güzel bir şekilde geldi.",
    "sabah verdiğim sipariş akşam geldi. teşekkürler",
    "Mağazadan çok memnun kaldım.",
    "Sorunsuz teslim edildi sağlam paket",
    "BAYILDIM!!!",
    "begendım",
    "sorunsuz",
    "Çok memnunum",
    "good",
]

# Ürün hakkında bilgi veren yorumlar (kısa olanlar dahil) — elenmemeli
KALMALI = [
    "güzel alınabilir",
    "iyi güzel bence",
    "Kargo hızlı geldi, ürün harika",
    "Orjinal ürün ve kaliteli",
    "Akmıyor güzel",
    "Isı tutma süresi çok kısa",
    "QR kod yok orijinalliğinde şüphe ediyorum",
    "Qcy kalitesi der susarım Hızlı kargo için teşekkürler",
    "fiyatına göre gayet iyi konuşma sesi de net",
    "Paketleme berbattı, ürünlerin ikisi de çizik geldi",
    "Ürün sahte",
    "kalitesine göre fiyatı çok yuksek",
    "Normal rimel, güzel suyla test ettim akıyor.hediye için teşekkürler.",
    "Love the buds so far but they are hard to get out the case.",
    "Отличная кружка, держит тепло",
    "保温效果很好，质量不错",
]

hatalar = 0
for metin in ELENMELI:
    if icerikli_mi(metin):
        hatalar += 1
        print(f"  ❌ elenmeliydi, KALDI : {metin}")
for metin in KALMALI:
    if not icerikli_mi(metin):
        hatalar += 1
        print(f"  ❌ kalmalıydı, ELENDİ : {metin}")

toplam = len(ELENMELI) + len(KALMALI)
print(f"\n{toplam - hatalar}/{toplam} örnek doğru" + ("" if hatalar else " ✅"))
sys.exit(1 if hatalar else 0)
