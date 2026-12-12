"""Adım 6 — Boşluk analizi: fırsat skoru (konu) + segment matrisi. Yapay zekâ YOK, yalnızca hesap.

LLM'e hesap yaptırılmaz (bkz. "Ajan araştırmayı yönetir, analiz sabit hattır"): Adım 5'in etiketlerinden ve
Adım 1–3'ün pazar verisinden deterministik olarak hesaplanır; aynı veri her zaman aynı sonucu verir.

1. Fırsat skoru (proje formu): şikâyet sıklığı × olumsuzluk oranı × etkilenen rakip oranı
     sıklık     = konudan bahseden yorum / etiketli yorum         (müşteri bu konuyu ne kadar önemsiyor)
     olumsuzluk = konuda olumsuz yorum / konudan bahseden yorum  (ne kadar kötü karşılanıyor)
     yaygınlık  = konuda olumsuz yorum alan rakip / tüm rakipler (sorun tek üründe mi, pazarda mı)
     skor       = 100 × sıklık × olumsuzluk × yaygınlık  (0–100)
   Örneklem küçük olduğundan her skorun yanında kanıt sayısı ve güven (olumsuz yorum ≥5 yüksek, 3–4 orta,
   1–2 düşük) verilir; skor hem tüm pazar hem segment içi hesaplanır. "Diğer" konusu skorlanmaz.
2. Segment matrisi (ana pazar): her fiyat segmentinde talep (değerlendirme toplamı, varyantlar tek sayılır),
   ağırlıklı platform puanı, marka yoğunluğu (lider markanın talep payı) ve örneklem yorumlarındaki olumsuz bahis
   oranı → "çok talep + düşük memnuniyet / tek marka hâkimiyeti" = boşluk adayı.

Kullanım:
  python analiz\\firsat.py "termos bardak"
"""
import os
import sys
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Konu, YorumEtiketi, YorumKonusu, Marka, SEGMENTLER, kategori_al
from analiz.musteri_sesi import orneklem, aktif_liste, DIGER
from analiz.pazar_haritasi import segmentle, agirlikli_puan, ana_para_birimi


def guven(olumsuz):
    return "yüksek" if olumsuz >= 5 else ("orta" if olumsuz >= 3 else "düşük")


def skorla(yorum_idler, urun_idler, konu_satirlari, yorum_urun):
    """Bir yorum kümesi için konu başına fırsat skoru.
    konu_satirlari: [(yorum_id, konu, duygu, kanit)]. Döner: [{konu, skor, ...}] skora göre azalan."""
    n, r = len(yorum_idler), len(urun_idler)
    if not n or not r:
        return []
    bahseden, olumsuz, etkilenen, kanitlar = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(list)
    for yorum_id, konu, duygu, kanit in konu_satirlari:
        if yorum_id not in yorum_idler:
            continue
        bahseden[konu].add(yorum_id)
        if duygu == "olumsuz":
            olumsuz[konu].add(yorum_id)
            etkilenen[konu].add(yorum_urun[yorum_id])
            if kanit:
                kanitlar[konu].append((yorum_urun[yorum_id], kanit))
    sonuc = []
    for konu in bahseden:
        b, o, e = len(bahseden[konu]), len(olumsuz[konu]), len(etkilenen[konu])
        frekans = b / n       # konudan bahseden yorumların payı
        olumsuzluk = o / b    # bahsedenlerin olumsuz olanı
        yayginlik = e / r     # şikâyeti olan rakiplerin payı
        skor = round(100 * frekans * olumsuzluk * yayginlik, 1)
        sonuc.append({"konu": konu, "skor": skor,
                      "siklik": frekans, "olumsuzluk": olumsuzluk, "yayginlik": yayginlik,
                      "bahseden": b, "olumsuz": o, "etkilenen": e, "rakip": r, "guven": guven(o),
                      "kanitlar": kanitlar[konu]})
    sonuc.sort(key=lambda x: (-x["skor"], -x["olumsuz"], x["konu"]))
    # Endeks: en yüksek skor = 100 (üç oranın çarpımı küçük sayılar verir; sıralama ve oranlar aynı kalır)
    en_yuksek = max((x["skor"] for x in sonuc), default=0) or 1
    for x in sonuc:
        x["endeks"] = round(100 * x["skor"] / en_yuksek)
    return sonuc


def cesitli_kanit(kanitlar, adet=3):
    """Önce her üründen bir alıntı, sonra kalanlar: kanıt tek ürüne yığılmasın."""
    secilen, kullanilan = [], set()
    for urun_id, kanit in kanitlar:
        if urun_id not in kullanilan:
            secilen.append((urun_id, kanit))
            kullanilan.add(urun_id)
    secilen += [k for k in kanitlar if k not in secilen]
    return secilen[:adet]


def analiz_et(kategori, filtre=None):
    """Fırsat skorları ve segment matrisi. Döner: sözlük (dashboard da kullanabilsin).
    filtre: isteğe bağlı fonksiyon (urun, segment) → bool. Sitedeki filtre çubuğu (segment / platform / marka) için:
    yalnızca uyan ürünler ve onların yorumları hesaba girer; formül aynı (2026-12-12)."""
    session = Session()
    try:
        calisma, urunler, yorumlar = orneklem(session, kategori)
        if filtre:
            urunler = {uid: (u, sg) for uid, (u, sg) in urunler.items() if filtre(u, sg)}
            yorumlar = [y for y in yorumlar if y.urun_id in urunler]
        kat = kategori_al(session, kategori, olustur=False)
        liste = aktif_liste(session, kat.kategori_id)
        if liste is None:
            sys.exit(f"Aktif konu listesi yok. Önce: python analiz\\musteri_sesi.py \"{kategori}\"")
        markalar = {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
        yorum_urun = {y.yorum_id: y.urun_id for y in yorumlar}
        etiketli = {e.yorum_id for e in session.query(YorumEtiketi.yorum_id).filter(
            YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_(list(yorum_urun)))}
        satirlar = [(yk.yorum_id, k.ad, yk.duygu, yk.kanit) for yk, k in
                    session.query(YorumKonusu, Konu).join(Konu, Konu.konu_id == YorumKonusu.konu_id)
                    .filter(Konu.liste_id == liste.liste_id, Konu.ad != DIGER,
                            YorumKonusu.yorum_id.in_(list(etiketli)))]

        def urun_adi(urun_id):
            u, s = urunler[urun_id]
            return f"{markalar.get(u.marka_id) or u.platform} ({s})"

        # 1. fırsat skoru — tüm örneklem ve segment içi
        genel = skorla(etiketli, set(urunler), satirlar, yorum_urun)
        segment_skorlari = {}
        for s in sorted({seg for _, seg in urunler.values()}):
            s_urunler = {uid for uid, (_, seg) in urunler.items() if seg == s}
            s_yorumlar = {yid for yid in etiketli if yorum_urun[yid] in s_urunler}
            segment_skorlari[s] = skorla(s_yorumlar, s_urunler, satirlar, yorum_urun)

        # 2. segment matrisi (ana pazar, pazar taraması + örneklem yorumları)
        pazar = segmentle(session, kategori)
        ana_pb = ana_para_birimi(p["para_birimi"] for p in pazar.values() for _ in p["urunler"])
        matris = []
        for s in SEGMENTLER:
            su = [u for p in pazar.values() if p["para_birimi"] == ana_pb for u, us in p["urunler"]
                  if us == s and (not filtre or filtre(u, us))]
            if not su:
                continue
            talep = sum(u.degerlendirme_sayisi or 0 for u in su)
            marka_talep = Counter()
            for u in su:
                marka_talep[markalar.get(u.marka_id) or "markasız"] += u.degerlendirme_sayisi or 0
            lider, lider_talep = marka_talep.most_common(1)[0]
            s_urunler = {uid for uid, (_, seg) in urunler.items() if seg == s}
            s_satir = [x for x in satirlar if yorum_urun[x[0]] in s_urunler]
            matris.append({"segment": s, "urun": len(su), "talep": talep, "puan": agirlikli_puan(su),
                           "fiyat": (min(u.mevcut_fiyat for u in su), max(u.mevcut_fiyat for u in su)),
                           "marka_sayisi": len([m for m in marka_talep if m != "markasız"]),
                           "lider": lider, "lider_payi": lider_talep / talep if talep else 0,
                           "olumsuz_bahis": (sum(x[2] == "olumsuz" for x in s_satir) / len(s_satir)) if s_satir else None,
                           "orneklem_urun": len(s_urunler)})
        toplam_talep = sum(m["talep"] for m in matris) or 1
        for m in matris:
            m["talep_payi"] = m["talep"] / toplam_talep

        return {"kategori": kategori, "calisma": calisma, "liste": liste, "yorum": len(etiketli),
                "rakip": len(urunler), "genel": genel, "segmentler": segment_skorlari, "matris": matris,
                "ana_pb": ana_pb, "urun_adi": urun_adi}
    finally:
        session.close()


def yazdir(a):
    print("=" * 96)
    print(f"BOŞLUK ANALİZİ — {a['kategori']}   ({a['yorum']} etiketli yorum, {a['rakip']} rakip · ajan #"
          f"{a['calisma'].calisma_id} · konu listesi #{a['liste'].liste_id} {a['liste'].prompt_surumu}, "
          f"{a['liste'].model})")
    print("=" * 96)

    print("\n1) FIRSAT SKORU = 100 × sıklık × olumsuzluk × yaygınlık")
    print(f"   {'Konu':<26}{'Endeks':>7}{'Skor':>6}{'Sıklık':>9}{'Olumsuz':>9}{'Yaygın':>9}   Kanıt      Güven")
    for x in a["genel"]:
        print(f"   {x['konu'][:25]:<26}{x['endeks']:>7}{x['skor']:>6.1f}{x['siklik']:>9.0%}{x['olumsuzluk']:>9.0%}"
              f"{x['yayginlik']:>9.0%}   {x['olumsuz']:>2}/{x['bahseden']:<2} yrm  {x['guven']}")
    print("   Endeks: en yüksek fırsat = 100 (sıralama skorla aynı)")

    print("\n   En yüksek 3 fırsatın kanıtları (farklı ürünlerden):")
    for x in [x for x in a["genel"] if x["olumsuz"]][:3]:
        print(f"   ■ {x['konu']} — {x['etkilenen']}/{x['rakip']} rakipte olumsuz")
        for urun_id, kanit in cesitli_kanit(x["kanitlar"]):
            print(f"       “{kanit}” — {a['urun_adi'](urun_id)}")

    print("\n2) SEGMENT İÇİ FIRSATLAR (segmentte en yüksek 3, olumsuz yorumu olanlar)")
    for s, skorlar in a["segmentler"].items():
        ilk = [x for x in skorlar if x["olumsuz"]][:3]
        print(f"   {s:<24}" + (" · ".join(f"{x['konu']} {x['skor']:.0f} ({x['olumsuz']} yrm, {x['guven']})"
                                         for x in ilk) or "olumsuz konu yok"))

    print(f"\n3) SEGMENT MATRİSİ — ana pazar ({a['ana_pb']})")
    print(f"   {'Segment':<10}{'Fiyat':>16}{'Ürün':>6}{'Talep':>8}{'Pay':>6}{'Puan':>6}{'Marka':>7}"
          f"   {'Lider (talep payı)':<26}{'Olumsuz bahis':>14}")
    for m in a["matris"]:
        ob = f"{m['olumsuz_bahis']:.0%}" if m["olumsuz_bahis"] is not None else "-"
        print(f"   {m['segment']:<10}{m['fiyat'][0]:>7,.0f}–{m['fiyat'][1]:<8,.0f}{m['urun']:>6}{m['talep']:>8}"
              f"{m['talep_payi']:>6.0%}{(m['puan'] or 0):>6.2f}{m['marka_sayisi']:>7}   "
              f"{m['lider'] + ' %' + format(100 * m['lider_payi'], '.0f'):<26}{ob:>14}")
    print("\n   Talep = değerlendirme toplamı (varyantlar tek) · Puan = değerlendirme ağırlıklı platform puanı ·")
    print("   Olumsuz bahis = örneklem yorumlarında olumsuz konu değinmesi oranı (ajanın seçtiği ürünler).")
    print("\nNot: Skorlar küçük örneklemden (ürün başına en yeni 30 yorum); 'düşük' güvenli satırlar yön gösterir, kanıt değildir.")


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    yazdir(analiz_et(argumanlar[0]))
