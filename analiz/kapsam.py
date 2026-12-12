"""Kapsam doğrulama — ajanın seçtiği ürünler, adı VE yorumlarıyla kategori tanımına uyuyor mu?

Temizleme (Adım 2) yalnızca ürün adını görür. Adda yazmayan bir özellik ("vitessiz") ancak yorumlardan anlaşılır:
bisiklette "vitessiz" kapsamına rağmen seçilen bir e-bisikletin yorumu "vitesler atlıyor" diyordu (2026-11-30).
Bu adım yorumlar çekildikten sonra her seçilen ürüne bakar:
  · uygun     ad/yorumlar tanımı karşıladığını gösteriyor
  · disinda   yorumlar tanımı açıkça çiğniyor — YORUMDAN BİREBİR alıntıyla kanıtlanmalı; kod alıntıyı yorumlarda arar,
              bulamazsa karar 'belirsiz' olur (model uydurmasın diye; satıcı analizindeki yöntem)
  · belirsiz  ne adda ne yorumlarda karar verecek bilgi var
'disinda' ürün örneklemden çıkarılır (musteri_sesi.orneklem) ve kategori_urunleri'nde kapsam dışı işaretlenir →
ajan yeniden çalışınca yerine başka ürün seçer (bunu iş yürütücü yapar). Tanım yoksa kapsam = "kategorinin kendisi,
aksesuar/yedek parça değil". Aynı ürün daha önce aynı tanımla denetlendiyse karar tekrar kullanılır (LLM'e gitmez).

  python analiz\\kapsam.py "bisiklet"     # son ajan çalıştırmasının ürünlerini denetle (denetlenmişler tekrar sorulmaz)
"""
import os
import sys
from typing import Literal, Optional

from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import (Session, KapsamKontrolu, KategoriUrunu, Yorum, AjanCalismasi, init_db, kategori_al)
from analiz.llm import json_iste, KotaBitti, HAFIF_ONCE
from analiz.satici import alinti_var_mi

SURUM = "kp1"
YORUM_SINIRI = 30


class KapsamKarari(BaseModel):
    karar: Literal["uygun", "belirsiz", "disinda"]
    gerekce: str
    kanit: Optional[str] = None


SISTEM = """Bir ürünün bir kategori TANIMINA uyup uymadığını, ürünün adına VE müşteri yorumlarına bakarak denetliyorsun.
- "disinda": ad ya da yorumlar tanımı AÇIKÇA çiğniyor (ör. tanım "vitessiz" iken bir yorum "vitesler atlıyor" diyor;
  tanım "aksesuar hariç" iken ürün bir yedek fırça). Bu durumda kanit alanına bunu gösteren ifadeyi addan ya da bir
  yorumdan BİREBİR kopyala (kendi dilinde, hiç değiştirmeden, en fazla 20 kelime).
- "uygun": ad ya da yorumlar tanımı karşıladığını gösteriyor (kanit: varsa destekleyen birebir ifade).
- "belirsiz": ne adda ne yorumlarda karar verecek bilgi var.
TAHMİN ETME: yalnızca metinde yazanı kullan; ürün türüne dair genel bilgin (ör. "bu tür ürünlerde genelde vites olur")
kanıt değildir. Yorumlar farklı dillerde olabilir.
gerekce: tek kısa Türkçe cümle."""


def _tanim(session, kategori):
    kat = kategori_al(session, kategori, olustur=False)
    return (kat and kat.tanim) or (f"Ürün '{kategori}' kategorisinin kendisi olmalı; aksesuar, yedek parça, sarf "
                                   "malzemesi ya da başka bir ürün türü değil.")


def _onceki_karar(session, kategori_id, urun_id, tanim):
    """Aynı ürün bu kategoride AYNI kapsam tanımıyla daha önce denetlendiyse son karar (tanım değiştiyse yeniden)."""
    return (session.query(KapsamKontrolu).join(AjanCalismasi, AjanCalismasi.calisma_id == KapsamKontrolu.calisma_id)
            .filter(AjanCalismasi.kategori_id == kategori_id, KapsamKontrolu.urun_id == urun_id,
                    KapsamKontrolu.tanim == tanim)
            .order_by(KapsamKontrolu.tarih.desc()).first())


def dogrula(kategori):
    """Son ajan çalıştırmasının seçtiği ürünleri denetler. Döner: {"uygun": [...], "belirsiz": [...],
    "disinda": [...]} (ürün adlarıyla) ya da Claude bakiyesi/hız sınırı sorunu varsa KotaBitti fırlatır (kaydedilenler kalır)."""
    from analiz.musteri_sesi import orneklem
    session = Session()
    try:
        calisma, urunler, yorumlar = orneklem(session, kategori, kapsam_disini_cikar=False)
        tanim = _tanim(session, kategori)
        kat = kategori_al(session, kategori, olustur=False)
        sonuc = {"uygun": [], "belirsiz": [], "disinda": []}
        for urun_id, (u, _) in urunler.items():
            kayit = session.get(KapsamKontrolu, (calisma.calisma_id, urun_id))
            if kayit is None:
                onceki = _onceki_karar(session, kat.kategori_id, urun_id, tanim)
                if onceki:
                    kayit = KapsamKontrolu(calisma_id=calisma.calisma_id, urun_id=urun_id, karar=onceki.karar,
                                           gerekce=onceki.gerekce, kanit=onceki.kanit, model=onceki.model,
                                           tanim=tanim)
                else:
                    metinler = [y.yorum_metni for y in yorumlar if y.urun_id == urun_id][:YORUM_SINIRI]
                    istek = (f"Kategori: {kategori}\nKategori tanımı: {tanim}\n\nÜrün adı: {u.urun_adi}\n\nYorumlar:\n"
                             + "\n".join(f"- {m}" for m in metinler))
                    k = json_iste(istek, KapsamKarari, sistem=SISTEM, modeller=HAFIF_ONCE)
                    karar, kanit = k.karar, (k.kanit or "").strip() or None
                    havuz = " \n ".join([u.urun_adi, *metinler])
                    if kanit and not alinti_var_mi(kanit, havuz):
                        kanit = None  # model alıntıyı uydurdu ya da değiştirdi
                    if karar == "disinda" and not kanit:
                        karar = "belirsiz"  # kanıtsız eleme yok
                    if karar == "disinda" and not alinti_var_mi(kanit, " \n ".join(metinler)):
                        # Ad zaten temizlemede değerlendirildi; bu adım YORUM kanıtı arar. Yalnızca addan alıntı
                        # yetmez: "Ümit Accrue 2d - 26 Jant 18'' (L) Kadro" → model 18" kadroyu "18 vites" sandı
                        # ve adı alıntıladı (alıntı gerçek ama iddiayı desteklemiyor), 2026-11-30.
                        karar = "belirsiz"
                    kayit = KapsamKontrolu(calisma_id=calisma.calisma_id, urun_id=urun_id, karar=karar,
                                           gerekce=k.gerekce[:500], kanit=kanit and kanit[:500], model=SURUM,
                                           tanim=tanim)
                session.add(kayit)
                if kayit.karar == "disinda":  # ajan yeniden çalışırsa bu ürünü bir daha seçmesin
                    ku = session.get(KategoriUrunu, (kat.kategori_id, urun_id))
                    if ku:
                        ku.ilgili, ku.kapsam = False, "disinda"
                        ku.temizlik_notu = f"Yorum kanıtıyla kapsam dışı: “{(kayit.kanit or '')[:200]}”"
                session.commit()
            sonuc[kayit.karar].append((u.platform, u.urun_adi, kayit.gerekce, kayit.kanit))
        return sonuc
    finally:
        session.close()


def yazdir(kategori, sonuc):
    print(f"\nKAPSAM DOĞRULAMA — {kategori}")
    for karar, simge in (("disinda", "❌"), ("belirsiz", "❔"), ("uygun", "✅")):
        print(f"{simge} {karar}: {len(sonuc[karar])}")
        for platform, ad, gerekce, kanit in sonuc[karar]:
            print(f"   [{platform}] {ad[:70]}\n      {gerekce}" + (f"  “{kanit[:120]}”" if kanit else ""))


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    init_db()
    try:
        yazdir(argumanlar[0], dogrula(argumanlar[0]))
    except KotaBitti as e:
        print(f"⛔ {e} — kaydedilen kararlar kaldı; tekrar çalıştırınca kalanlar denetlenir.")
