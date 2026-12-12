"""Kanıt alıntılarını Türkçeye çevirir — sitede gösterilen müşteri sözleri Türkçe olsun.

Etiketleme prompt'u "kanıtı Türkçeye çevirerek yaz" diyor ama model buna güvenilir uymuyor: telefon kategorisinde
(yorumların hepsi AliExpress'ten; en/es/ru/fr…) olumsuz kanıtların çoğu orijinal dilde kaldı (2026-11-30).
Bu adım etiketlemeden SONRA çalışır: yorumu Türkçe olmayan ve kendisi de Türkçe görünmeyen kanıtları toplu (60'arlı)
hafif modelle çevirir; orijinal metin kanit_orijinal alanında saklanır (bir kez çevrilen tekrar gönderilmez).

Kapsam doğrulamasının kanıtları ÇEVRİLMEZ: orada alıntının yorumda birebir geçmesi doğrulanıyor.

  python analiz\\ceviri.py "telefon"
"""
import os
import re
import sys

from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, YorumKonusu, YorumEtiketi, SaticiEtiketi, Konu, init_db, kategori_al
from analiz.llm import json_iste, KotaBitti, HAFIF_ONCE

PAKET = 60
TURKCE_HARF = re.compile(r"[ğışĞİŞ]")  # yalnızca Türkçeye özgü; ç/ö/ü Fransızca, Almanca vb.'de de var
# ("reçus avec 12 jours de retard" ç yüzünden Türkçe sanılıp çevrilmemişti, 2026-11-30)
TURKCE_KELIME = {"ve", "bir", "çok", "cok", "ama", "için", "icin", "ürün", "urun", "değil", "degil", "gibi", "daha",
                 "geldi", "güzel", "guzel", "kargo", "yok", "var", "ile", "kötü", "kotu"}  # "de/da/bu" başka dillerde de var


class Ceviri(BaseModel):
    id: int
    tr: str


SISTEM = ("Aşağıdaki kısa müşteri yorumu alıntılarını doğal, kısa Türkçeye çevir. Anlamı koru, yorum ekleme. "
          "Zaten Türkçe olanı aynen bırak. Her öğe için {id, tr} döndür; id'yi değiştirme.")


def turkce_mi(metin):
    """Kaba sezgi: Türkçe harf ya da sık Türkçe kelime varsa Türkçe kabul edilir."""
    if not metin:
        return True
    if TURKCE_HARF.search(metin):
        return True
    kelimeler = set(re.findall(r"\w+", metin.lower()))
    return len(kelimeler & TURKCE_KELIME) >= 1


def _cevir(liste):
    """[(anahtar, metin)] → {anahtar: türkçe}. Paket paket; kota biterse KotaBitti fırlatır."""
    sonuc = {}
    for i in range(0, len(liste), PAKET):
        paket = liste[i:i + PAKET]
        numara = {n: anahtar for n, (anahtar, _) in enumerate(paket)}
        istek = "\n".join(f"[{n}] {metin}" for n, (_, metin) in enumerate(paket))
        for c in json_iste(istek, list[Ceviri], sistem=SISTEM, modeller=HAFIF_ONCE):
            if c.id in numara and c.tr.strip():
                sonuc[numara[c.id]] = c.tr.strip()[:500]
    return sonuc


def kanitlari_cevir(kategori):
    """Kategorinin aktif konu listesindeki konu kanıtları ve satıcı taraması kanıtları. Döner: çevrilen sayısı."""
    from analiz.musteri_sesi import aktif_liste
    session = Session()
    try:
        kat = kategori_al(session, kategori, olustur=False)
        liste = kat and aktif_liste(session, kat.kategori_id)
        if not liste:
            return 0
        dil = {e.yorum_id: (e.dil or "") for e in session.query(YorumEtiketi).filter_by(liste_id=liste.liste_id)}
        yabanci = lambda yorum_id, metin: (metin and dil.get(yorum_id, "tr") not in ("tr", "")  # noqa: E731
                                           and not turkce_mi(metin))
        konular = [yk for yk in session.query(YorumKonusu).join(Konu, Konu.konu_id == YorumKonusu.konu_id)
                   .filter(Konu.liste_id == liste.liste_id, YorumKonusu.kanit_orijinal.is_(None))
                   if yabanci(yk.yorum_id, yk.kanit)]
        saticilar = [s for s in session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(list(dil)),
                                                                   SaticiEtiketi.kanit_orijinal.is_(None))
                     if yabanci(s.yorum_id, s.kanit)]
        if not konular and not saticilar:
            return 0
        print(f"🌐 {len(konular) + len(saticilar)} yabancı dilde kanıt Türkçeye çevriliyor...")
        ceviriler = _cevir([(("k", yk.id), yk.kanit) for yk in konular] + [(("s", s.yorum_id), s.kanit) for s in saticilar])
        n = 0
        for yk in konular:
            if ("k", yk.id) in ceviriler:
                yk.kanit_orijinal, yk.kanit = yk.kanit, ceviriler[("k", yk.id)]
                n += 1
        for s in saticilar:
            if ("s", s.yorum_id) in ceviriler:
                s.kanit_orijinal, s.kanit = s.kanit, ceviriler[("s", s.yorum_id)]
                n += 1
        session.commit()
        print(f"   {n} kanıt çevrildi")
        return n
    finally:
        session.close()


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    init_db()
    try:
        kanitlari_cevir(argumanlar[0])
    except KotaBitti as e:
        print(f"⛔ {e} — çevrilenler kaydedildi; tekrar çalıştırınca kalanlar çevrilir.")
