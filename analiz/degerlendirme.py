"""Faz 5 — Doğruluk ölçümü: modelin Adım 5 etiketleri, insanın KÖR etiketlerine (altın standart) göre.

Altın standart dashboard/etiketleme.py ile toplanır (model etiketleri gösterilmez) → elle_etiketler, elle_konular.
Karşılaştırma aynı konu listesi üzerinden yapılır (etiketleme anındaki aktif liste).

Örneklem (iki katman; sabit tohum 42 → herkes aynı yorumları etiketler):
  · rastgele katman: son gerçek ajan çalıştırmasındaki her üründen, modelin etiketlediği yorumlardan 5 rastgele
  · düşük puan katmanı: aynı yorumlardan TÜM ≤3★ yorumlar (rastgele katmanda yoksa eklenir)
  Rastgele katman pazardaki dağılımı temsil eder ama çoğu 5★ (termosta 45'in 42'si) → olumsuz konular az ölçülür.
  Düşük puan katmanı YILDIZA göre seçilir (modelin çıktısına göre değil) → ölçüm modele yanlı olmaz.
  Rapor iki sonucu ayrı verir: tüm örneklem ve yalnızca rastgele katman.

Ölçütler (yorum düzeyinde, "Diğer" konusu dışarıda):
  1. Konu tespiti (çok etiketli): her konu için kesinlik / duyarlılık / F1; mikro ve makro F1
  2. Konu + duygu (ABSA): (konu, duygu) çiftleri üzerinden mikro F1 — konu doğru ama duygu yanlışsa hata
  3. Duygu doğruluğu: iki tarafın da işaretlediği konularda duygu aynı mı; ayrıca "olumsuz" sınıfı F1
     (fırsat skoru olumsuzlardan hesaplandığı için en önemli sınıf)
  4. Ürünle ilgili mi, puan–metin çelişkisi: ikili F1
  5. Satıcı şikâyeti (yorum düzeyi): insan "satıcı" şikâyet kaynağı seçtiyse ya da adında satıcı geçen konuya olumsuz
     dediyse pozitif. Model tarafı iki ayrı yoldan ölçülür: Adım 5 etiketinin şikâyet kaynağı ve satıcı taraması
     (analiz/satici.py). "Hizmet şikâyeti" aynı ölçüt satıcı + kargo + paketleme için.

Kullanım:
  python analiz\\degerlendirme.py                  # etiketlenmiş tüm kategoriler
  python analiz\\degerlendirme.py "termos bardak"
"""
import os
import random
import sys
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import (Session, Konu, KonuListesi, YorumEtiketi, YorumKonusu, ElleEtiket, ElleKonu, Kategori,
                             SaticiEtiketi, kategori_al)
from scrapers.yorum_filtresi import sade
from analiz.musteri_sesi import orneklem, aktif_liste, DIGER

URUN_BASINA = 5
DUSUK_PUAN = 3  # bu ve altı tüm yorumlar örnekleme eklenir
TOHUM = 42
DUYGU_ONCELIK = {"olumsuz": 0, "olumlu": 1, "nötr": 2}  # model aynı konuya iki duygu verirse olumsuz sayılır


def degerlendirme_orneklemi(session, kategori, yalniz_rastgele=False):
    """(liste, [yorum]) — aktif konu listesiyle model tarafından etiketlenmiş yorumlardan: ürün başına 5 rastgele
    + tüm ≤3★ yorumlar (yalniz_rastgele=True ise yalnızca rastgele katman)."""
    liste = aktif_liste(session, kategori_al(session, kategori, olustur=False).kategori_id)
    sabit = _altin_calismasi(session, liste)
    if sabit:  # altın standart var → etiketlendiği örneklem aynen (o zamanki kural: ilk 15 yorum, kayıt sırasıyla)
        _, urunler, yorumlar = orneklem(session, kategori, urun_basina=15, calisma_id=sabit, eski_siralama=True)
    else:      # yeni etiketleme: güncel örneklem
        _, urunler, yorumlar = orneklem(session, kategori)
    etiketli = {e.yorum_id for e in session.query(YorumEtiketi.yorum_id).filter(
        YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_([y.yorum_id for y in yorumlar]))}
    rastgele = random.Random(TOHUM)
    secilen = []
    for urun_id in sorted(urunler):
        aday = sorted((y for y in yorumlar if y.urun_id == urun_id and y.yorum_id in etiketli), key=lambda y: y.yorum_id)
        secilen += rastgele.sample(aday, min(URUN_BASINA, len(aday)))
    if not yalniz_rastgele:
        secilen_id = {y.yorum_id for y in secilen}
        secilen += sorted((y for y in yorumlar if y.yorum_id in etiketli and y.yorum_id not in secilen_id
                           and y.kullanici_puani is not None and y.kullanici_puani <= DUSUK_PUAN),
                          key=lambda y: y.yorum_id)
    return liste, secilen


def _altin_calismasi(session, liste):
    """Bu konu listesinde elle etiket varsa, etiketlenen yorumların ürünlerini kapsayan en son ajan çalıştırması.
    Yeniden tarama yeni bir çalıştırma ve en yeni 30 yoruma geçse de F1 aynı 111 yorumda ölçülmeye devam eder."""
    from config.database import AjanCalismasi, RakipSecimi, Yorum
    if not liste:
        return None
    urunler = {u for (u,) in session.query(Yorum.urun_id).join(ElleEtiket, ElleEtiket.yorum_id == Yorum.yorum_id)
               .filter(ElleEtiket.liste_id == liste.liste_id).distinct()}
    if not urunler:
        return None
    for c in (session.query(AjanCalismasi).filter(AjanCalismasi.kategori_id == liste.kategori_id,
                                                  AjanCalismasi.yorum_cekildi.is_(True))
              .order_by(AjanCalismasi.baslangic.desc())):
        if urunler <= {u for (u,) in session.query(RakipSecimi.urun_id).filter_by(calisma_id=c.calisma_id)}:
            return c.calisma_id
    return None


def f1(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def _konu_duygulari(satirlar):
    """[(yorum_id, konu_id, duygu)] → {yorum_id: {konu_id: duygu}} (aynı konuya birden çok duygu → öncelikli olan)"""
    sonuc = defaultdict(dict)
    for yorum_id, konu_id, duygu in satirlar:
        onceki = sonuc[yorum_id].get(konu_id)
        if onceki is None or DUYGU_ONCELIK[duygu] < DUYGU_ONCELIK[onceki]:
            sonuc[yorum_id][konu_id] = duygu
    return sonuc


def olc(session, liste_id, yalniz=None):
    """Bir konu listesi için altın standart ile model karşılaştırması. yalniz: yalnızca bu yorum id'leri
    (ör. rastgele katman). Döner: sözlük (None: etiket yok)."""
    altin = {e.yorum_id: e for e in session.query(ElleEtiket).filter_by(liste_id=liste_id)
             if yalniz is None or e.yorum_id in yalniz}
    if not altin:
        return None
    idler = list(altin)
    model = {e.yorum_id: e for e in session.query(YorumEtiketi).filter(
        YorumEtiketi.liste_id == liste_id, YorumEtiketi.yorum_id.in_(idler))}
    idler = [i for i in idler if i in model]  # model etiketi olmayan (olmamalı) yorum dışarıda
    konular = {k.konu_id: k.ad for k in session.query(Konu).filter_by(liste_id=liste_id) if k.ad != DIGER}

    a = _konu_duygulari((r.yorum_id, r.konu_id, r.duygu) for r in session.query(ElleKonu).filter(
        ElleKonu.liste_id == liste_id, ElleKonu.yorum_id.in_(idler)) if r.konu_id in konular)
    m = _konu_duygulari((r.yorum_id, r.konu_id, r.duygu) for r in session.query(YorumKonusu).filter(
        YorumKonusu.yorum_id.in_(idler), YorumKonusu.konu_id.in_(list(konular))))

    # 1) konu tespiti
    konu_sayim = {k: [0, 0, 0] for k in konular}  # tp, fp, fn
    # 2) konu+duygu, 3) duygu
    cift = [0, 0, 0]
    olumsuz = [0, 0, 0]
    sikayet = [0, 0, 0]
    duygu_ayni = duygu_ortak = 0
    for i in idler:
        ak, mk = a.get(i, {}), m.get(i, {})
        for k in konular:
            if k in ak and k in mk:
                konu_sayim[k][0] += 1
                duygu_ortak += 1
                duygu_ayni += ak[k] == mk[k]
            elif k in mk:
                konu_sayim[k][1] += 1
            elif k in ak:
                konu_sayim[k][2] += 1
        ac, mc = set(ak.items()), set(mk.items())
        cift[0] += len(ac & mc); cift[1] += len(mc - ac); cift[2] += len(ac - mc)
        ao = {k for k, d in ak.items() if d == "olumsuz"}
        mo = {k for k, d in mk.items() if d == "olumsuz"}
        olumsuz[0] += len(ao & mo); olumsuz[1] += len(mo - ao); olumsuz[2] += len(ao - mo)
        # yorum düzeyi: bu yorumda (herhangi bir konuda) şikâyet var mı — konu sınırı farklarından bağımsız
        sikayet[0] += bool(ao) and bool(mo); sikayet[1] += bool(mo) and not ao; sikayet[2] += bool(ao) and not mo

    # 5) satıcı / hizmet şikâyeti (yorum düzeyi)
    def konu_ici(kelimeler):
        return {k for k, ad in konular.items() if any(w in sade(ad) for w in kelimeler)}
    satici_konu, hizmet_konu = konu_ici(("satici",)), konu_ici(("satici", "kargo", "paket", "teslimat"))
    def altin_sikayet(i, turler, konu_kumesi):
        return bool(set(altin[i].sikayet_turu or []) & turler) or any(
            d == "olumsuz" and k in konu_kumesi for k, d in a.get(i, {}).items())
    satici_tarama = {e.yorum_id: e for e in session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler))}
    def tarama_sikayet(i, yalniz_satici):
        e = satici_tarama[i]
        sorunlar = set(e.sorunlar) - ({"geç gönderim veya teslimat", "özensiz paketleme"} if yalniz_satici else set())
        return bool(sorunlar) or (not yalniz_satici and e.duygu == "olumsuz")
    def ikili_f1(altin_f, model_f, kume):
        tp = sum(altin_f(i) and model_f(i) for i in kume)
        fp = sum((not altin_f(i)) and model_f(i) for i in kume)
        fn = sum(altin_f(i) and not model_f(i) for i in kume)
        return {"f1": f1(tp, fp, fn), "pozitif": tp + fn, "n": len(kume)}
    tarananlar = [i for i in idler if i in satici_tarama]
    satici = {
        "adim5": ikili_f1(lambda i: altin_sikayet(i, {"satıcı"}, satici_konu),
                          lambda i: "satıcı" in (model[i].sikayet_turu or []), idler),
        "tarama": ikili_f1(lambda i: altin_sikayet(i, {"satıcı"}, satici_konu),
                           lambda i: tarama_sikayet(i, True), tarananlar) if tarananlar else None,
        "hizmet_tarama": ikili_f1(lambda i: altin_sikayet(i, {"satıcı", "kargo"}, hizmet_konu),
                                  lambda i: tarama_sikayet(i, False), tarananlar) if tarananlar else None,
    }

    konu_sonuc = {konular[k]: (*f1(*s), s[0] + s[2]) for k, s in konu_sayim.items()}  # p, r, f1, destek(altın)
    mikro = f1(*(sum(s[j] for s in konu_sayim.values()) for j in range(3)))
    destekli = [v[2] for v in konu_sonuc.values() if v[3] > 0]
    makro = sum(destekli) / len(destekli) if destekli else 0.0

    def ikili(alan):
        tp = sum(getattr(altin[i], alan) and getattr(model[i], alan) for i in idler)
        fp = sum((not getattr(altin[i], alan)) and bool(getattr(model[i], alan)) for i in idler)
        fn = sum(getattr(altin[i], alan) and not getattr(model[i], alan) for i in idler)
        dogru = sum(bool(getattr(altin[i], alan)) == bool(getattr(model[i], alan)) for i in idler)
        return {"f1": f1(tp, fp, fn), "dogruluk": dogru / len(idler), "pozitif": tp + fn}

    return {"n": len(idler), "konular": konu_sonuc, "konu_mikro": mikro, "konu_makro": makro,
            "cift_mikro": f1(*cift), "olumsuz": f1(*olumsuz), "sikayet": f1(*sikayet), "sikayet_destek": sikayet[0] + sikayet[2],
            "duygu_dogruluk": duygu_ayni / duygu_ortak if duygu_ortak else None, "duygu_ortak": duygu_ortak,
            "ilgili": ikili("urunle_ilgili"), "celiski": ikili("puan_celiskisi"), "satici": satici}


def yazdir(baslik, s):
    print("=" * 84 + f"\n{baslik}  —  {s['n']} yorum\n" + "=" * 84)
    p, r, f = s["konu_mikro"]
    print(f"Konu tespiti        mikro F1 {f:.2f} (kesinlik {p:.2f}, duyarlılık {r:.2f}) · makro F1 {s['konu_makro']:.2f}")
    p, r, f = s["cift_mikro"]
    print(f"Konu + duygu (ABSA) mikro F1 {f:.2f} (kesinlik {p:.2f}, duyarlılık {r:.2f})")
    if s["duygu_dogruluk"] is not None:
        print(f"Duygu doğruluğu     {s['duygu_dogruluk']:.0%} (iki tarafın da işaretlediği {s['duygu_ortak']} konu)")
    p, r, f = s["olumsuz"]
    print(f"Olumsuz konu        F1 {f:.2f} (kesinlik {p:.2f}, duyarlılık {r:.2f})  ← fırsat skorunun girdisi")
    p, r, f = s["sikayet"]
    print(f"Şikâyet var mı      F1 {f:.2f} (kesinlik {p:.2f}, duyarlılık {r:.2f}; insanın {s['sikayet_destek']} şikâyetçi "
          "yorumu) — yorum düzeyi")
    for ad, alan in (("Ürünle ilgili", "ilgili"), ("Puan–metin çelişkisi", "celiski")):
        p, r, f = s[alan]["f1"]
        print(f"{ad:<20}doğruluk {s[alan]['dogruluk']:.0%} · pozitif sınıf F1 {f:.2f} "
              f"(kesinlik {p:.2f}, duyarlılık {r:.2f}, altında {s[alan]['pozitif']} pozitif)")
    for ad, anahtar in (("Satıcı şikâyeti (Adım 5 şikâyet kaynağı)", "adim5"),
                        ("Satıcı şikâyeti (satıcı taraması)", "tarama"),
                        ("Hizmet şikâyeti (satıcı+kargo, tarama)", "hizmet_tarama")):
        v = s["satici"][anahtar]
        if v:
            p, r, f = v["f1"]
            print(f"{ad:<40} F1 {f:.2f} (kesinlik {p:.2f}, duyarlılık {r:.2f}; insanın {v['pozitif']} pozitifi, "
                  f"{v['n']} yorum)")
    print(f"\n  {'Konu':<32}{'Kesinlik':>9}{'Duyarlılık':>11}{'F1':>6}{'Destek':>8}")
    for ad, (p, r, f, d) in sorted(s["konular"].items(), key=lambda x: -x[1][3]):
        print(f"  {ad[:31]:<32}{p:>9.2f}{r:>11.2f}{f:>6.2f}{d:>8}")
    print("  Destek = insanın o konuyu işaretlediği yorum sayısı\n")


if __name__ == "__main__":
    session = Session()
    try:
        istenen = [a for a in sys.argv[1:] if not a.startswith("--")]
        listeler = (session.query(KonuListesi, Kategori).join(Kategori, Kategori.kategori_id == KonuListesi.kategori_id)
                    .filter(KonuListesi.liste_id.in_(session.query(ElleEtiket.liste_id))).all())
        bulundu = False
        for liste, kat in listeler:
            if istenen and kat.ad not in istenen:
                continue
            sonuc = olc(session, liste.liste_id)
            if sonuc:
                bulundu = True
                yazdir(f"{kat.ad} · konu listesi #{liste.liste_id} ({liste.model}) · tüm örneklem", sonuc)
                if liste.aktif:  # rastgele katman yalnızca aktif listenin örnekleminden hesaplanabilir
                    _, rastgele = degerlendirme_orneklemi(session, kat.ad, yalniz_rastgele=True)
                    r = olc(session, liste.liste_id, {y.yorum_id for y in rastgele})
                    if r:
                        print(f"  Yalnızca rastgele katman ({r['n']} yorum): konu mikro F1 {r['konu_mikro'][2]:.2f} · "
                              f"ABSA mikro F1 {r['cift_mikro'][2]:.2f} · olumsuz F1 {r['olumsuz'][2]:.2f}\n")
        if not bulundu:
            print("Henüz elle etiket yok. Etiketlemek için:  streamlit run dashboard\\etiketleme.py")
    finally:
        session.close()
