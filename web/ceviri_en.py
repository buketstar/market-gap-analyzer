"""İngilizce arayüz için veri metinlerinin çevirisi (konu adları, müşteri alıntıları, kapsam gerekçeleri, kategori adları).

Nasıl çalışır: sitenin tüm API uçları her kategori için ?dil=en ile (tarayıcı olmadan, Flask test istemcisiyle)
çağrılır; web/dil.py'nin V() fonksiyonu önbellekte bulamadığı metinleri EKSIK kümesine yazar. Eksikler hafif
modelle 80'erli paketler hâlinde İngilizceye çevrilip data/ceviri_en.json'a eklenir. Bir kez çevrilen metin tekrar
gönderilmez. Yeni analiz bitince iş yürütücüsü bu adımı o kategori için kendisi çalıştırır.

  python web\\ceviri_en.py                  # tüm kategoriler
  python web\\ceviri_en.py "termos bardak"  # tek kategori
"""
import os
import sys

from pydantic import BaseModel

WEB = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(WEB)
sys.path.insert(0, WEB)
sys.path.insert(0, BASE_DIR)
import dil  # noqa: E402

PAKET = 80
SISTEM = ("Translate each Turkish item into natural, concise English for a market-research website. Items are "
          "product-category names, review topic names, short customer review quotes, product listing labels "
          "(brand · platform (segment)) or short reasons. Keep brand names, model names, numbers and units unchanged. "
          "Topic names: short Title Case noun phrases. Quotes: keep the customer's tone, do not add anything. "
          "If an item is already English, return it unchanged. Return {id, en} for every item; do not change ids.")


class Ceviri(BaseModel):
    id: int
    en: str


def eksikleri_topla(kategoriler=None):
    """Tüm uçları İngilizce çağırır; önbellekte olmayan veri metinlerini döndürür."""
    import sunucu
    import veri
    dil.EKSIK.clear()
    istemci = sunucu.app.test_client()
    adlar = kategoriler or [k["ad"] for k in veri.kategoriler()]
    istemci.get("/api/pazarlar?dil=en")
    istemci.get("/api/karsilastirma?dil=en")
    for k in adlar:
        for uc in ("tuketici", "sirket/meta", "sirket/ozet", "sirket/firsat", "sirket/pazar", "sirket/satici",
                   "sirket/kapsam", "sirket/dogruluk"):
            yanit = istemci.get(f"/api/{uc}", query_string={"k": k, "dil": "en"})
            if yanit.status_code != 200:
                print(f"  uyarı: /api/{uc} {k} → {yanit.status_code}")
    return sorted(dil.EKSIK)


def cevir(metinler):
    from analiz.llm import json_iste, HAFIF_ONCE
    sonuc = {}
    for i in range(0, len(metinler), PAKET):
        paket = metinler[i:i + PAKET]
        istek = "\n".join(f"[{n}] {m}" for n, m in enumerate(paket))
        for c in json_iste(istek, list[Ceviri], sistem=SISTEM, modeller=HAFIF_ONCE):
            if 0 <= c.id < len(paket) and c.en.strip():
                sonuc[paket[c.id]] = c.en.strip()[:600]
        dil.kaydet(sonuc)  # her paketten sonra kaydet (kota yarıda biterse yapılan iş kaybolmasın)
        print(f"  {min(i + PAKET, len(metinler))}/{len(metinler)} çevrildi")
    return sonuc


def doldur(kategoriler=None, tur=3):
    toplam = 0
    for _ in range(tur):  # bir çeviri yeni metin göstermez ama güvenli olsun diye birkaç tur
        eksik = eksikleri_topla(kategoriler)
        if not eksik:
            break
        print(f"{len(eksik)} metin çevrilecek")
        toplam += len(cevir(eksik))
    return toplam


if __name__ == "__main__":
    n = doldur(sys.argv[1:] or None)
    print(f"Bitti: {n} yeni çeviri → {dil.ONBELLEK}")
