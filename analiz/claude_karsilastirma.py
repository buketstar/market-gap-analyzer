"""Aynı insan etiketlerinde (altın standart) Gemini ile Claude'un doğruluğu.

Elle etiketlenmiş yorumlar (termos bardak, spor ayakkabı: 111 yorum) Claude Haiku 5.5'e aynı konu listesi ve
aynı prompt'larla yeniden etiketletilir, satıcı taraması da yeniden yapılır; F1 iki model için yan yana raporlanır.

Veritabanındaki Gemini etiketleri DEĞİŞMEZ: tüm iş tek bir işlemin içinde yapılır ve sonunda geri alınır
(etiketle/tara içindeki commit'ler yalnızca savepoint'i kapatır). Claude'un etiketleri data/claude_karsilastirma.json'a
yazılır.

Kullanım:  python analiz\\claude_karsilastirma.py
"""
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from sqlalchemy.orm import Session as OrmSession

from config.database import (engine, Session, ElleEtiket, Kategori, Konu, KonuListesi, Yorum, YorumEtiketi,
                             YorumKonusu, SaticiEtiketi)
from analiz.degerlendirme import olc
from analiz.musteri_sesi import etiketle
from analiz import satici

CIKTI = os.path.join(BASE_DIR, "data", "claude_karsilastirma.json")


def ozet(s):
    """olc() sonucundan slayttaki ölçütler (F1)."""
    tarama = s["satici"]["tarama"]
    return {"n": s["n"],
            "sikayet_var": round(s["sikayet"][2], 2),
            "konu_tespiti": round(s["konu_mikro"][2], 2),
            "konu_duygu": round(s["cift_mikro"][2], 2),
            "olumsuz_sinifi": round(s["olumsuz"][2], 2),
            "duygu_dogrulugu": round(s["duygu_dogruluk"], 2) if s["duygu_dogruluk"] is not None else None,
            "satici_tarama": round(tarama["f1"][2], 2) if tarama else None,
            "konu_kesinlik": round(s["konu_mikro"][0], 2),
            "konu_duyarlilik": round(s["konu_mikro"][1], 2)}


def main():
    okuma = Session()
    listeler = sorted({l for (l,) in okuma.query(ElleEtiket.liste_id).distinct()})
    sonuc = {}
    for liste_id in listeler:
        liste = okuma.get(KonuListesi, liste_id)
        kategori = okuma.get(Kategori, liste.kategori_id).ad
        gemini = olc(okuma, liste_id)
        if gemini:
            sonuc[kategori] = {"liste_id": liste_id, "gemini": ozet(gemini)}
    okuma.close()

    baglanti = engine.connect()
    dis = baglanti.begin()
    session = OrmSession(bind=baglanti, join_transaction_mode="create_savepoint")
    kayit = {}
    try:
        for kategori, v in sonuc.items():
            liste_id = v["liste_id"]
            liste = session.get(KonuListesi, liste_id)
            konular = session.query(Konu).filter_by(liste_id=liste_id).order_by(Konu.konu_id).all()
            idler = [i for (i,) in session.query(ElleEtiket.yorum_id).filter_by(liste_id=liste_id)]
            yorumlar = session.query(Yorum).filter(Yorum.yorum_id.in_(idler)).order_by(Yorum.yorum_id).all()
            print(f"\n=== {kategori}: {len(yorumlar)} yorum Claude ile yeniden etiketleniyor ===")
            # Gemini etiketleri yalnızca bu işlemin içinde kaldırılır (sonunda geri alınır)
            session.query(YorumKonusu).filter(YorumKonusu.yorum_id.in_(idler),
                                              YorumKonusu.konu_id.in_([k.konu_id for k in konular])
                                              ).delete(synchronize_session=False)
            session.query(YorumEtiketi).filter(YorumEtiketi.liste_id == liste_id,
                                               YorumEtiketi.yorum_id.in_(idler)).delete(synchronize_session=False)
            session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler)).delete(synchronize_session=False)
            session.flush()
            etiketle(session, kategori, yorumlar, liste, konular)
            satici.tara(session, yorumlar)
            v["claude"] = ozet(olc(session, liste_id))
            ad = {k.konu_id: k.ad for k in konular}
            kayit[kategori] = {
                "etiketler": [{"yorum_id": e.yorum_id, "urunle_ilgili": e.urunle_ilgili, "sikayet_turu": e.sikayet_turu,
                               "puan_celiskisi": e.puan_celiskisi, "model": e.model}
                              for e in session.query(YorumEtiketi).filter(YorumEtiketi.liste_id == liste_id,
                                                                           YorumEtiketi.yorum_id.in_(idler))],
                "konular": [{"yorum_id": r.yorum_id, "konu": ad[r.konu_id], "duygu": r.duygu, "kanit": r.kanit}
                            for r in session.query(YorumKonusu).filter(YorumKonusu.yorum_id.in_(idler),
                                                                       YorumKonusu.konu_id.in_(list(ad)))],
                "satici": [{"yorum_id": e.yorum_id, "sorunlar": e.sorunlar, "duygu": e.duygu, "kanit": e.kanit}
                           for e in session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler))]}
    finally:
        session.close()
        dis.rollback()  # Gemini etiketleri olduğu gibi geri gelir
        baglanti.close()

    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump({"sonuc": sonuc, "claude_etiketleri": kayit}, f, ensure_ascii=False, indent=1)

    print("\n" + "=" * 72)
    olcutler = ["sikayet_var", "konu_tespiti", "konu_duygu", "olumsuz_sinifi", "duygu_dogrulugu", "satici_tarama",
                "konu_kesinlik", "konu_duyarlilik"]
    for kategori, v in sonuc.items():
        print(f"\n{kategori} ({v['gemini']['n']} yorum)        Gemini   Claude")
        for o in olcutler:
            print(f"  {o:<20} {v['gemini'][o]!s:>8} {v.get('claude', {}).get(o)!s:>8}")
    print(f"\nKayıt: {CIKTI}")


if __name__ == "__main__":
    main()
