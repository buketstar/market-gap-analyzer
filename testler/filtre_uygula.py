"""Filtre değiştiğinde veritabanında zaten kayıtlı yorumlara uygular.

Varsayılan: yalnızca listeler (hiçbir şey silmez).
  python testler\\filtre_uygula.py              # kategorili ürünlerde elenecek yorumları göster
  python testler\\filtre_uygula.py --sil        # listeleneni sil (etiketleri ve konu satırları da CASCADE ile silinir)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database import Session, Urun, Yorum, Kategori, KategoriUrunu, Platform
from scrapers.yorum_filtresi import icerikli_mi

sil = "--sil" in sys.argv
session = Session()
satirlar = (
    session.query(Yorum, Urun, Kategori.ad)
    .join(Urun, Yorum.urun_id == Urun.urun_id)
    .join(KategoriUrunu, KategoriUrunu.urun_id == Urun.urun_id)
    .join(Kategori, Kategori.kategori_id == KategoriUrunu.kategori_id)
    .join(Platform, Platform.platform_id == Urun.platform_id)
    .order_by(Kategori.ad, Platform.ad)
    .all()
)
elenecek, gorulen = [], set()
for y, u, kategori in satirlar:
    if y.yorum_id not in gorulen and not icerikli_mi(y.yorum_metni):
        gorulen.add(y.yorum_id)  # ürün birden fazla kategorideyse yorum bir kez listelenir
        elenecek.append((y, u, kategori))

for y, u, kategori in elenecek:
    print(f"  [{kategori} / {u.platform}] ({y.kullanici_puani}★) {y.yorum_metni[:90]}")
print(f"\nToplam {len(elenecek)} yorum yeni filtreye takılıyor.")

if sil and elenecek:
    idler = [y.yorum_id for y, _, _ in elenecek]
    session.query(Yorum).filter(Yorum.yorum_id.in_(idler)).delete(synchronize_session=False)
    session.commit()
    print("Silindi.")
elif elenecek:
    print("Silmek için: python testler\\filtre_uygula.py --sil")
session.close()
