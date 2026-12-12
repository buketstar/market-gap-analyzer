"""Web sitesinin veri katmanı — analiz modüllerini OLDUĞU GİBİ çağırır, sonuçları sade sözlüklere çevirir.

Hesap yalnızca analiz/ altında yapılır (fırsat skoru, satıcı analizi, F1); burada yeni formül yok. Her istekte
veritabanından canlı hesaplanır (kategori başına ~0,1 sn), bu yüzden yeni tarama/etiketleme sonrası sayfayı yenilemek
yeterlidir. Bir adım henüz çalıştırılmamışsa (ör. ajan yok) ilgili fonksiyon None döner.
"""
import os
import sys
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Kategori, ElleEtiket, engine
from analiz import firsat as firsat_mod
from analiz import satici as satici_mod
from analiz import degerlendirme
from analiz.musteri_sesi import orneklem, aktif_liste
from analiz.pazar_haritasi import pazar_haritasi


def _guvenli(f, *a):
    """Analiz fonksiyonları eksik adımda sys.exit ile çıkar; sitede bu 'henüz yok' demektir."""
    try:
        return f(*a)
    except SystemExit:
        return None


# ---------------------------------------------------------------- kategoriler
def kategoriler():
    """Taraması olan kategoriler, en son taranan önce: [{ad, son_tarama}]"""
    with engine.connect() as c:
        satirlar = c.exec_driver_sql("""
            SELECT k.ad, max(t.tarih) FROM kategoriler k JOIN pazar_taramalari t USING (kategori_id)
            GROUP BY k.ad ORDER BY max(t.tarih) DESC""").all()
    return [{"ad": ad, "son_tarama": tarih} for ad, tarih in satirlar]


# ---------------------------------------------------------------- pazar
def pazar(kategori):
    harita = _guvenli(pazar_haritasi, kategori)
    if not harita:
        return None
    platformlar, marka_talep = [], defaultdict(int)
    for platform, h in sorted(harita.items()):
        platformlar.append({
            "Platform": platform, "Ürün": h["urun"], "Para birimi": h["para_birimi"],
            "En düşük": h["fiyat"][0], "Ortanca": h["fiyat"][1], "En yüksek": h["fiyat"][2],
            "Elenen": h["temizlik"]["elenen"], "Birleşen varyant": h["temizlik"]["birlesen"],
            "Kontrol edilmemiş": h["temizlik"]["kontrolsuz"]})
        if h["para_birimi"] == "TRY":
            for marka, m in h["markalar"]:
                marka_talep[marka] += m["talep"]
    markalar = sorted(marka_talep.items(), key=lambda x: -x[1])[:8]
    return {"platformlar": platformlar, "markalar": markalar}


# ---------------------------------------------------------------- fırsat
def _sade_skor(x, urun_adi, kanit_adet=3):
    return {"konu": x["konu"], "endeks": x["endeks"], "skor": x["skor"], "siklik": x["siklik"],
            "olumsuzluk": x["olumsuzluk"], "yayginlik": x["yayginlik"], "bahseden": x["bahseden"],
            "olumsuz": x["olumsuz"], "etkilenen": x["etkilenen"], "rakip": x["rakip"], "guven": x["guven"],
            "kanitlar": [(urun_adi(u), k) for u, k in firsat_mod.cesitli_kanit(x["kanitlar"], kanit_adet)]}


# ---------------------------------------------------------------- filtre (segment / platform / marka), 2026-12-12
MIN_YORUM = 20  # bundan az yorumu olan seçenek filtre olarak sunulmaz (kullanıcı: "az yorum olan kısımlarda filtre olmasın")


def _marka_adlari():
    from config.database import Marka
    session = Session()
    try:
        return {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
    finally:
        session.close()


def filtre_yap(seg=None, pl=None, marka=None):
    """(urun, segment) → bool. Hiçbiri seçili değilse None (filtre yok)."""
    if not (seg or pl or marka):
        return None
    adlar = _marka_adlari() if marka else {}
    def uyar(u, s):
        return ((not seg or s == seg) and (not pl or u.platform == pl)
                and (not marka or (adlar.get(u.marka_id) or "") == marka))
    return uyar


def filtre_secenekleri(kategori, seg=None, pl=None, marka=None):
    """Her filtre boyutu için seçenekler ve (DİĞER seçili filtreler altında) yorum sayıları. Yalnızca en az MIN_YORUM
    yorumu olan seçenekler döner — az veriye dayanan filtre sunulmaz."""
    from collections import Counter
    session = Session()
    try:
        o = _guvenli(orneklem, session, kategori)
        if not o:
            return None
        _, urunler, yorumlar = o
        adlar = _marka_adlari()
        urun_yorum = Counter(y.urun_id for y in yorumlar)
        def say(boyut):
            c = Counter()
            for uid, (u, s) in urunler.items():
                d = {"seg": s, "pl": u.platform, "marka": adlar.get(u.marka_id) or ""}
                diger = {"seg": seg, "pl": pl, "marka": marka}
                if all(not v or d[b] == v for b, v in diger.items() if b != boyut) and d[boyut]:
                    c[d[boyut]] += urun_yorum[uid]
            return [(ad, n) for ad, n in sorted(c.items(), key=lambda x: -x[1]) if n >= MIN_YORUM]
        toplam = sum(n for uid, n in urun_yorum.items()
                     if (lambda u, s: (not seg or s == seg) and (not pl or u.platform == pl)
                         and (not marka or (adlar.get(u.marka_id) or "") == marka))(*urunler[uid]))
        return {"seg": say("seg"), "pl": say("pl"), "marka": say("marka"), "yorum": toplam, "min": MIN_YORUM}
    finally:
        session.close()


def firsat(kategori, filtre=None):
    a = _guvenli(firsat_mod.analiz_et, kategori, filtre)
    if not a or (filtre and not a["genel"]):
        return None
    return {
        "calisma_id": a["calisma"].calisma_id, "calisma_tarihi": a["calisma"].baslangic,
        "liste_id": a["liste"].liste_id, "model": a["liste"].model, "prompt": a["liste"].prompt_surumu,
        "yorum": a["yorum"], "rakip": a["rakip"], "ana_pb": a["ana_pb"],
        "genel": [_sade_skor(x, a["urun_adi"], 5) for x in a["genel"]],
        "segmentler": {s: [_sade_skor(x, a["urun_adi"], 0) for x in v] for s, v in a["segmentler"].items()},
        "matris": a["matris"],
    }


# ---------------------------------------------------------------- satıcı
def satici(kategori, filtre=None):
    session = Session()
    try:
        o = _guvenli(orneklem, session, kategori)
        if not o:
            return None
        _, urunler, yorumlar = o
        if filtre:
            urunler = {uid: (u, sg) for uid, (u, sg) in urunler.items() if filtre(u, sg)}
            yorumlar = [y for y in yorumlar if y.urun_id in urunler]
        a = satici_mod.analiz_et(session, kategori, urunler, yorumlar)
        if not a["n"]:
            return None
        sorunlar = [{"sorun": s["konu"], "endeks": s["endeks"], "skor": s["skor"], "yorum": s["olumsuz"],
                     "etkilenen": s["etkilenen"], "rakip": s["rakip"], "guven": s["guven"],
                     "kanitlar": [(a["ilan_adi"](u), k) for u, k in firsat_mod.cesitli_kanit(s["kanitlar"], 3)]}
                    for s in a["sorunlar"]]
        dk = a["dusuk_kaynak"]
        return {
            "n": a["n"], "degindi": a["degindi"], "duygu": dict(a["duygu"]), "rakip": a["rakip"],
            "genel": a["genel"] and {k: a["genel"][k] for k in ("skor", "siklik", "olumsuzluk", "yayginlik", "olumsuz")},
            "sorunlar": sorunlar, "olumlular": a["olumlular"].most_common(),
            "platform": a["platform"], "segment": a["segment"], "ilan": [r for r in a["ilan"] if r["olumsuz"]],
            "kaynak": dict(a["kaynak"]), "dusuk_n": a["dusuk_n"], "dusuk_kaynak": dict(dk),
            "dusuk_satici_payi": ((dk.get("satıcı/gönderim", 0) + dk.get("ikisi", 0)) / a["dusuk_n"]) if a["dusuk_n"] else None,
            "gizli": a["gizli"], "satici_sikayetli": a["satici_sikayetli"],
            "gizli_orani": a["gizli"] / a["satici_sikayetli"] if a["satici_sikayetli"] else None,
            "puan_tum": a["puan_tum"], "puan_satici": a["puan_satici"], "puan_satici_haric": a["puan_satici_haric"],
            "yonlendirme": a["yonlendirme"],
        }
    finally:
        session.close()


# ---------------------------------------------------------------- doğruluk (F1)
def dogruluk(kategori):
    """Aktif konu listesi için elle etiket (altın standart) varsa F1 ölçümü; yoksa None."""
    session = Session()
    try:
        kat = session.query(Kategori).filter_by(ad=kategori).first()
        liste = kat and aktif_liste(session, kat.kategori_id)
        if not liste or not session.query(ElleEtiket).filter_by(liste_id=liste.liste_id).first():
            return None
        tum = degerlendirme.olc(session, liste.liste_id)
        _, rastgele = degerlendirme.degerlendirme_orneklemi(session, kategori, yalniz_rastgele=True)
        rs = degerlendirme.olc(session, liste.liste_id, {y.yorum_id for y in rastgele})
        return {"tum": tum, "rastgele": rs, "liste_id": liste.liste_id}
    finally:
        session.close()


# ---------------------------------------------------------------- tüketici: ürün karnesi
def urun_karneleri(kategori):
    """Ajanın seçtiği her ürün için: fiyat/puan (son tarama), yorumlarda övülen ve şikâyet edilen konular,
    satıcı sorunları. Aynı örneklem (ürün başına en yeni ~30 yorum) ve aynı etiketler — yeni hesap yok, yalnızca sayım."""
    from collections import Counter
    from config.database import Konu, YorumKonusu, SaticiEtiketi, YorumEtiketi
    from analiz.musteri_sesi import DIGER, GENEL
    session = Session()
    try:
        o = _guvenli(orneklem, session, kategori)
        kat = session.query(Kategori).filter_by(ad=kategori).first()
        liste = kat and aktif_liste(session, kat.kategori_id)
        if not o or not liste:
            return None
        _, urunler, yorumlar = o
        yorum_urun = {y.yorum_id: y.urun_id for y in yorumlar}
        idler = list(yorum_urun)
        etiketli = {e.yorum_id for e in session.query(YorumEtiketi.yorum_id).filter(
            YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_(idler))}
        konular = (session.query(YorumKonusu, Konu).join(Konu, Konu.konu_id == YorumKonusu.konu_id)
                   .filter(Konu.liste_id == liste.liste_id, YorumKonusu.yorum_id.in_(idler)).all())
        satici = {e.yorum_id: e for e in session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler))}
        with engine.connect() as c:
            son = {r[0]: r[1:] for r in c.exec_driver_sql(
                """SELECT DISTINCT ON (s.urun_id) s.urun_id, s.fiyat, s.para_birimi, s.puan, s.degerlendirme_sayisi
                   FROM tarama_sonuclari s JOIN pazar_taramalari t USING (tarama_id)
                   WHERE s.urun_id = ANY(%s) ORDER BY s.urun_id, t.tarih DESC""", (list(urunler),)).all()}
        karneler = []
        for urun_id, (u, segment) in urunler.items():
            yid = {i for i in etiketli if yorum_urun[i] == urun_id}
            olumlu, olumsuz, kanit = Counter(), Counter(), {}
            sikayetli = set()
            for yk, k in konular:
                if yk.yorum_id not in yid or k.ad in (DIGER, GENEL):
                    continue
                if yk.duygu == "olumlu":
                    olumlu[k.ad] += 1
                elif yk.duygu == "olumsuz":
                    olumsuz[k.ad] += 1
                    sikayetli.add(yk.yorum_id)
                    kanit.setdefault(k.ad, yk.kanit)
            st = [satici[i] for i in yid if i in satici]
            sorunlu = [e for e in st if e.sorunlar]
            fiyat, pb, puan, degerlendirme = son.get(urun_id, (None, None, None, None))
            karneler.append({
                "urun_id": urun_id, "ad": u.urun_adi, "marka": u.marka.marka_adi if u.marka else None,
                "platform": u.platform, "segment": segment, "link": u.link,
                "fiyat": float(fiyat) if fiyat is not None else None, "para_birimi": pb,
                "puan": float(puan) if puan is not None else None, "degerlendirme": degerlendirme,
                "yorum": len(yid), "sikayetsiz_oran": 1 - len(sikayetli) / len(yid) if yid else None,
                "ovulen": olumlu.most_common(3), "sikayet": olumsuz.most_common(3), "kanit": kanit,
                "satici_sorunlu": len(sorunlu), "satici_toplam": len(st),
                "satici_sorunlari": Counter(x for e in sorunlu for x in e.sorunlar).most_common(3),
                "yonlendirme": sum(e.puan_yonlendirme for e in st),
            })
        karneler.sort(key=lambda x: (-(x["sikayetsiz_oran"] or 0), x["satici_sorunlu"]))
        return karneler
    finally:
        session.close()


# ---------------------------------------------------------------- iş kuyruğu
def is_olustur(kategori, tanim=None, kapsam_degistir=False):
    """Yeni analiz işi ekler (aynı kategoride bekleyen/çalışan iş varsa onu döndürür) ve yürütücüyü başlatır.
    kapsam_degistir=True: tanim yeni kapsamdır ("" → kapsam kaldırılır); tüm ürünler yeniden temizlenir."""
    import subprocess
    from config.database import AnalizIsi
    kategori = " ".join(kategori.split())[:100]
    session = Session()
    try:
        var = (session.query(AnalizIsi).filter(AnalizIsi.kategori == kategori,
                                               AnalizIsi.durum.in_(("bekliyor", "calisiyor"))).first())
        if var:
            return var.is_id
        kat = session.query(Kategori).filter_by(ad=kategori).first()
        if kapsam_degistir:
            tanim = (tanim or "").strip()
            kapsam_degistir = tanim != ((kat and kat.tanim) or "")  # aynı metinse değişiklik yok
        elif tanim is None:
            tanim = kat.tanim if kat else None
        isi = AnalizIsi(kategori=kategori, tanim=tanim if kapsam_degistir else ((tanim or "").strip() or None),
                        kapsam_degisti=kapsam_degistir)
        session.add(isi)
        session.commit()
        is_id = isi.is_id
    finally:
        session.close()
    yurutucu_baslat()
    return is_id


def yurutucu_baslat():
    """Arka plan iş yürütücüsünü başlatır (zaten çalışıyorsa yenisi danışma kilidini alamaz ve hemen çıkar).
    Sunucunun ortam değişkenleri aktarılır → yürütücü sunucuyla aynı Gemini anahtarlarını kullanır."""
    import subprocess
    gunluk = os.path.join(BASE_DIR, "data", "is_gunlukleri")
    os.makedirs(gunluk, exist_ok=True)
    bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with open(os.path.join(gunluk, "yurutucu.log"), "a", encoding="utf-8") as f:
        subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "analiz", "is_yurutucu.py")], cwd=BASE_DIR,
                         stdout=f, stderr=subprocess.STDOUT, creationflags=bayrak,
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def yarim_isleri_kurtar():
    """Sunucu açılırken: çalışan yürütücü yoksa 'calisiyor' görünen işler yarıda kalmıştır → sıraya geri alınır
    (tamamlanan adımlar korunur, yürütücü kaldığı adımdan devam eder). Döner: sıradaki iş sayısı."""
    from analiz.is_yurutucu import KILIT
    with engine.connect() as c:
        if not c.exec_driver_sql(f"SELECT pg_try_advisory_lock({KILIT})").scalar():
            return 0  # bir yürütücü zaten çalışıyor
        try:
            c.exec_driver_sql("UPDATE analiz_isleri SET durum = 'bekliyor' WHERE durum = 'calisiyor'")
            c.commit()
            bekleyen = c.exec_driver_sql("SELECT count(*) FROM analiz_isleri WHERE durum = 'bekliyor'").scalar()
        finally:
            c.exec_driver_sql(f"SELECT pg_advisory_unlock({KILIT})")
    if bekleyen:
        yurutucu_baslat()
    return bekleyen


def is_durumu(is_id):
    from config.database import AnalizIsi
    session = Session()
    try:
        i = session.get(AnalizIsi, is_id)
        if not i:
            return None
        gunluk = ""
        if i.gunluk_yolu and os.path.exists(os.path.join(BASE_DIR, i.gunluk_yolu)):
            with open(os.path.join(BASE_DIR, i.gunluk_yolu), encoding="utf-8", errors="replace") as f:
                gunluk = "".join(f.readlines()[-25:])
        return {"is_id": i.is_id, "kategori": i.kategori, "durum": i.durum, "adim": i.adim,
                "mesajlar": i.mesajlar or {}, "hata": i.hata, "olusturma": i.olusturma, "baslangic": i.baslangic,
                "bitis": i.bitis, "gunluk": gunluk}
    finally:
        session.close()


def aktif_isler():
    from config.database import AnalizIsi
    session = Session()
    try:
        return [{"is_id": i.is_id, "kategori": i.kategori, "durum": i.durum, "adim": i.adim}
                for i in session.query(AnalizIsi).filter(AnalizIsi.durum.in_(("bekliyor", "calisiyor")))
                .order_by(AnalizIsi.olusturma)]
    finally:
        session.close()


def kategori_bul(metin):
    """Aranan metne karşılık gelen analizli kategori (büyük/küçük harf ve Türkçe karakter duyarsız)."""
    from scrapers.yorum_filtresi import sade
    hedef = sade(" ".join(metin.split()))
    return next((k["ad"] for k in kategoriler() if sade(k["ad"]) == hedef), None)


def pazar_ozetleri():
    """Ana sayfa kartları: her kategori için son tarama, rakip/yorum, en büyük fırsat."""
    ozet = []
    for k in kategoriler():
        f = firsat(k["ad"])
        ilk = next((x for x in f["genel"] if x["olumsuz"]), None) if f else None
        p = pazar(k["ad"])
        ozet.append({"ad": k["ad"], "son_tarama": k["son_tarama"], "hazir": bool(f),
                     "taranan": sum(r["Ürün"] for r in p["platformlar"]) if p else None,
                     "rakip": f and f["rakip"], "yorum": f and f["yorum"], "firsat": ilk and ilk["konu"],
                     "sikayet": [x["konu"] for x in (f["genel"] if f else []) if x["olumsuz"]][:3]})
    return ozet


def kategori_tanimi(kategori):
    session = Session()
    try:
        k = session.query(Kategori).filter_by(ad=kategori).first()
        return k and k.tanim
    finally:
        session.close()


# ---------------------------------------------------------------- kapsam kontrolü (temizleme + yorumla doğrulama)
def kapsam_raporu(kategori):
    """Temizlemenin her ürün için kararı (uygun/belirsiz/dışında + gerekçe) ve son ajan çalıştırmasında seçilen
    ürünlerin yorumlarıyla kapsam doğrulaması (karar + birebir kanıt). Kullanıcı ya da denetçi buradan kontrol eder."""
    from collections import Counter
    from config.database import KapsamKontrolu
    from scrapers.platformlar import guncel_tarama
    session = Session()
    try:
        urunler = guncel_tarama(session, kategori)
        if not urunler:
            return None
        kat = session.query(Kategori).filter_by(ad=kategori).first()
        temizleme = sorted(({"Platform": u.platform, "Ürün": u.urun_adi[:110],
                             "Karar": {"uygun": "uygun", "belirsiz": "belirsiz", "disinda": "dışında"}.get(
                                 u.kapsam or ("disinda" if u.ilgili is False else "uygun" if u.ilgili else ""),
                                 "kontrol edilmedi"),
                             "Gerekçe": u.temizlik_notu or ""} for u in urunler
                            if u.varyant_grubu in (None, u.urun_id)),
                           key=lambda r: (["dışında", "belirsiz", "uygun"].index(r["Karar"])
                                          if r["Karar"] in ("dışında", "belirsiz", "uygun") else 3, r["Platform"]))
        dogrulama, calisma_id = [], None
        o = _guvenli(orneklem, session, kategori)
        if o:
            calisma, secilen, _ = orneklem(session, kategori, kapsam_disini_cikar=False)
            calisma_id = calisma.calisma_id
            kararlar = {k.urun_id: k for k in session.query(KapsamKontrolu).filter_by(calisma_id=calisma_id)}
            for urun_id, (u, segment) in secilen.items():
                k = kararlar.get(urun_id)
                dogrulama.append({"Platform": u.platform, "Segment": segment, "Ürün": u.urun_adi[:90],
                                  "Karar": {"uygun": "uygun", "belirsiz": "belirsiz", "disinda": "dışında (çıkarıldı)"}
                                  .get(k.karar) if k else "denetlenmedi",
                                  "Gerekçe": k.gerekce if k else "", "Kanıt": f"“{k.kanit}”" if k and k.kanit else ""})
        return {"tanim": kat.tanim if kat else None, "temizleme": temizleme,
                "temizleme_sayim": dict(Counter(r["Karar"] for r in temizleme)),
                "dogrulama": dogrulama, "calisma_id": calisma_id}
    finally:
        session.close()


# ---------------------------------------------------------------- pazar raporu (özet sayfasının ek verileri)
def pazar_raporu(kategori, filtre=None):
    """Özet/Pazar sekmelerindeki ek görseller için ham veri (yeni hesap yok; mevcut tablolardan sayım):
    konu başına memnun / memnun değil sayıları, ana pazar fiyatları (platform başına), 1–5★ yorum dağılımı,
    marka yoğunluğu. Analiz yoksa None."""
    from collections import Counter, defaultdict
    from config.database import Konu, YorumKonusu, YorumEtiketi, Marka
    from analiz.musteri_sesi import DIGER, GENEL
    from analiz.pazar_haritasi import segmentle, ana_para_birimi
    session = Session()
    try:
        o = _guvenli(orneklem, session, kategori)
        kat = session.query(Kategori).filter_by(ad=kategori).first()
        liste = kat and aktif_liste(session, kat.kategori_id)
        if not o or not liste:
            return None
        _, urunler, yorumlar = o
        if filtre:
            urunler = {uid: (u, sg) for uid, (u, sg) in urunler.items() if filtre(u, sg)}
            yorumlar = [y for y in yorumlar if y.urun_id in urunler]
            if not yorumlar:
                return None
        idler = [y.yorum_id for y in yorumlar]
        etiketli = {e.yorum_id for e in session.query(YorumEtiketi.yorum_id).filter(
            YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_(idler))}
        duygu = defaultdict(Counter)
        segment_duygu = defaultdict(lambda: defaultdict(Counter))   # segment → konu → duygu sayısı
        yorum_segment = {y.yorum_id: urunler[y.urun_id][1] for y in yorumlar}
        for yk, k in (session.query(YorumKonusu, Konu).join(Konu, Konu.konu_id == YorumKonusu.konu_id)
                      .filter(Konu.liste_id == liste.liste_id, YorumKonusu.yorum_id.in_(list(etiketli)))):
            if k.ad not in (DIGER, GENEL):
                duygu[k.ad][yk.duygu] += 1
                segment_duygu[yorum_segment[yk.yorum_id]][k.ad][yk.duygu] += 1
        yildiz = Counter(y.kullanici_puani for y in yorumlar if y.kullanici_puani)
        pazar = segmentle(session, kategori)
        ana_pb = ana_para_birimi(p["para_birimi"] for p in pazar.values() for _ in p["urunler"])
        fiyatlar = {pl: sorted(u.mevcut_fiyat for u, sg in p["urunler"] if u.mevcut_fiyat and (not filtre or filtre(u, sg)))
                    for pl, p in sorted(pazar.items()) if p["para_birimi"] == ana_pb}
        markalar = {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
        marka_talep, toplam_talep, puan_pay, puan_payda = Counter(), 0, 0.0, 0
        konum = []   # ürün başına fiyat · puan · talep · segment (Pazar sekmesindeki konumlandırma haritası)
        for pl, p in pazar.items():
            if p["para_birimi"] != ana_pb:
                continue
            for u, seg in p["urunler"]:
                if filtre and not filtre(u, seg):
                    continue
                if u.mevcut_fiyat and u.platform_puani:
                    konum.append({"ad": u.urun_adi, "marka": markalar.get(u.marka_id), "platform": pl, "segment": seg,
                                  "fiyat": float(u.mevcut_fiyat), "puan": float(u.platform_puani),
                                  "talep": u.degerlendirme_sayisi or 0})
                t = u.degerlendirme_sayisi or 0
                toplam_talep += t
                marka_talep[markalar.get(u.marka_id) or "markasız"] += t
                if u.platform_puani and t:
                    puan_pay, puan_payda = puan_pay + u.platform_puani * t, puan_payda + t
        markali = [(m, t) for m, t in marka_talep.most_common() if m != "markasız"]
        return {
            "duygu": {ad: {"olumlu": c["olumlu"], "olumsuz": c["olumsuz"], "notr": c["nötr"]} for ad, c in duygu.items()},
            "segment_duygu": {seg: {ad: {"olumlu": c["olumlu"], "olumsuz": c["olumsuz"]} for ad, c in konular.items()}
                              for seg, konular in segment_duygu.items()},
            "yildiz": [yildiz.get(i, 0) for i in range(1, 6)],
            "fiyatlar": {pl: f for pl, f in fiyatlar.items() if f}, "ana_pb": ana_pb,
            "toplam_talep": toplam_talep, "urun_sayisi": sum(len(f) for f in fiyatlar.values()),
            "lider": markali[0] if markali else None,
            "lider_payi": (markali[0][1] / toplam_talep) if markali and toplam_talep else None,
            "ilk3_payi": (sum(t for _, t in markali[:3]) / toplam_talep) if toplam_talep else None,
            "marka_sayisi": len(markali),
            "agirlikli_puan": round(puan_pay / puan_payda, 2) if puan_payda else None,
            "konum": konum, "marka_talep": markali[:12],
        }
    finally:
        session.close()
