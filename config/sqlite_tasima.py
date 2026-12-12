"""Tek seferlik taşıma: data/market_intelligence.db (SQLite, eski şema) → PostgreSQL (yeni şema).

Eski şemadan yeniye dönüşümler:
  urunler.platform (metin)        → platformlar + urunler.platform_id (boşsa linkten bulunur)
  urunler.kategori (metin)        → kategoriler + kategori_urunleri (ilgili, temizlik_notu, varyant)
  urunler fiyat/puan/talep        → pazar_taramalari + tarama_sonuclari
                                    · 2026-11-23 taraması: taramada_goruldu damgasından
                                    · 2026-10-20 taraması: fiyat_gecmisi'nden (puan/talep yalnızca üzerine yazılmamışsa)
  fiyat_gecmisi                   → tarama_sonuclari'na emildi (v_fiyat_gecmisi görünümü)
  rakip_secimleri.calisma_id metin → ajan_calismalari (+ data/ajan_gunlukleri/*.json günlükleri JSONB'ye)
  konular (düz)                   → konu_listeleri (sürüm k2) + konular (+ "Diğer")
  yorum_analizleri.kategori=konu  → yorum_konulari.konu_id
  config/kategori_tanimlari.json  → kategoriler.tanim
  data/llm_kullanim.json          → llm_istekleri
id'ler korunur. Hedefte veri varsa durur (--sifirla ile önce tüm tabloları boşaltır).

  python config\\sqlite_tasima.py [--sifirla]
"""
import datetime
import glob
import json
import os
import sqlite3
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import (Base, engine, Session, init_db, Platform, Kategori, Marka, Urun, Yorum, PazarTaramasi,
                             TaramaSonucu, KategoriUrunu, AjanCalismasi, RakipSecimi, KonuListesi, Konu, YorumEtiketi,
                             YorumKonusu, AramaOnbellegi, LlmIstegi)
from scrapers.yorum_filtresi import sade

SQLITE = os.path.join(BASE_DIR, "data", "market_intelligence.db")
PLATFORMLAR = [  # (ad, alan adı, aramada para birimi)
    ("Trendyol", "trendyol.com", "TRY"), ("Hepsiburada", "hepsiburada.com", "TRY"), ("Amazon", "amazon.com.tr", "TRY"),
    ("n11", "n11.com", "TRY"), ("AliExpress", "aliexpress.com", "GBP"),
]
ALIEXPRESS_SORGU = {"termos bardak": "thermos mug"}  # 2026-10-20 ve 11-23 taramalarında kullanılan sorgu


def zaman(deger):
    if not deger:
        return None
    return datetime.datetime.fromisoformat(str(deger)[:26])


def gun(deger):
    try:
        return datetime.date.fromisoformat(str(deger)[:10]) if deger else None
    except ValueError:
        return None


def platform_bul(link):
    for ad, alan, _ in PLATFORMLAR:
        if alan.split(".")[0] in link:
            return ad
    return None


def tasi(sifirla=False):
    init_db()
    s = Session()
    if s.query(Urun).count() and not sifirla:
        sys.exit("Hedef veritabanında ürün var; tekrar taşımak için --sifirla (tüm tablolar boşaltılır).")
    if sifirla:
        tablolar = ", ".join(t.name for t in Base.metadata.sorted_tables)
        s.execute(__import__("sqlalchemy").text(f"TRUNCATE {tablolar} RESTART IDENTITY CASCADE"))
        s.commit()

    eski = sqlite3.connect(SQLITE)
    eski.row_factory = sqlite3.Row
    q = lambda sorgu, *a: eski.execute(sorgu, a).fetchall()

    # --- platformlar
    platform_id = {}
    for i, (ad, alan, pb) in enumerate(PLATFORMLAR, 1):
        s.add(Platform(platform_id=i, ad=ad, alan_adi=alan, para_birimi=pb))
        platform_id[ad] = i

    # --- kategoriler (+ tanımlar)
    try:
        tanimlar = json.load(open(os.path.join(BASE_DIR, "config", "kategori_tanimlari.json"), encoding="utf-8"))
    except FileNotFoundError:
        tanimlar = {}
    adlar = {r[0] for r in q("SELECT DISTINCT kategori FROM urunler WHERE kategori IS NOT NULL")}
    adlar |= {r[0] for r in q("SELECT DISTINCT kategori FROM konular")} | set(tanimlar)
    kategori_id = {}
    for i, ad in enumerate(sorted(adlar), 1):
        s.add(Kategori(kategori_id=i, ad=ad, tanim=tanimlar.get(ad)))
        kategori_id[ad] = i
    s.flush()

    # --- markalar (Türkçe harf duyarsız tekrarlar birleşir)
    marka_esle, anahtarlar = {}, {}
    for r in q("SELECT marka_id, marka_adi FROM markalar ORDER BY marka_id"):
        anahtar = sade(" ".join(r["marka_adi"].split())).strip()
        if anahtar in anahtarlar:
            marka_esle[r["marka_id"]] = anahtarlar[anahtar]
            continue
        s.add(Marka(marka_id=r["marka_id"], marka_adi=r["marka_adi"], ad_anahtar=anahtar))
        anahtarlar[anahtar] = marka_esle[r["marka_id"]] = r["marka_id"]
    s.flush()

    # --- ürünler (aynı link iki kez varsa yorumlu olan kalır)
    urunler = q("""SELECT u.*, (SELECT count(*) FROM yorumlar y WHERE y.urun_id = u.urun_id) AS yorum_sayisi
                   FROM urunler u ORDER BY yorum_sayisi DESC, urun_id""")
    urun_esle, linkler = {}, {}
    for r in urunler:
        if r["link"] in linkler:
            urun_esle[r["urun_id"]] = linkler[r["link"]]
            continue
        platform = r["platform"] or platform_bul(r["link"])
        s.add(Urun(urun_id=r["urun_id"], platform_id=platform_id[platform],
                   marka_id=marka_esle.get(r["marka_id"]), urun_adi=r["urun_adi"], link=r["link"],
                   yorum_cekim_tarihi=zaman(r["guncellenme_tarihi"])))
        linkler[r["link"]] = urun_esle[r["urun_id"]] = r["urun_id"]
    s.flush()
    satir = {r["urun_id"]: r for r in urunler}

    # --- kategori_urunleri (Adım 2 sonuçları)
    for r in urunler:
        if r["kategori"] and urun_esle[r["urun_id"]] == r["urun_id"]:
            temsilci = r["varyant_grubu"]
            s.add(KategoriUrunu(kategori_id=kategori_id[r["kategori"]], urun_id=r["urun_id"],
                                ilgili=None if r["ilgili"] is None else bool(r["ilgili"]),
                                temizlik_notu=r["temizlik_notu"],
                                varyant_temsilcisi=None if temsilci in (None, r["urun_id"]) else urun_esle.get(temsilci),
                                kontrol_tarihi=zaman(r["taramada_goruldu"]) if r["ilgili"] is not None else None))
    s.flush()

    # --- pazar taramaları: 2026-11-23 (damgadan) ve 2026-10-20 (fiyat geçmişinden)
    taramalar = 0
    for r in q("""SELECT kategori, platform, taramada_goruldu FROM urunler
                  WHERE taramada_goruldu IS NOT NULL GROUP BY 1, 2, 3"""):
        t = PazarTaramasi(kategori_id=kategori_id[r["kategori"]], platform_id=platform_id[r["platform"]],
                          sorgu=ALIEXPRESS_SORGU.get(r["kategori"], r["kategori"]) if r["platform"] == "AliExpress"
                          else r["kategori"], tarih=zaman(r["taramada_goruldu"]))
        s.add(t); s.flush(); taramalar += 1
        for u in q("SELECT * FROM urunler WHERE kategori = ? AND platform = ? AND taramada_goruldu = ?",
                   r["kategori"], r["platform"], r["taramada_goruldu"]):
            s.add(TaramaSonucu(tarama_id=t.tarama_id, urun_id=u["urun_id"], fiyat=u["mevcut_fiyat"],
                               para_birimi=u["para_birimi"], puan=u["platform_puani"],
                               degerlendirme_sayisi=u["degerlendirme_sayisi"], satis_adedi=u["satis_adedi"]))
    yeni_gun = {str(r[0])[:10] for r in q("SELECT DISTINCT taramada_goruldu FROM urunler WHERE taramada_goruldu IS NOT NULL")}
    eski_fiyatlar = q("""SELECT f.urun_id, f.fiyat, f.tarih, u.kategori, u.platform FROM fiyat_gecmisi f
                         JOIN urunler u USING (urun_id) WHERE u.kategori IS NOT NULL""")
    gruplar = {}
    for f in eski_fiyatlar:
        if f["tarih"][:10] in yeni_gun:
            continue  # bu günün taraması yukarıda damgadan kuruldu
        gruplar.setdefault((f["kategori"], f["platform"], f["tarih"][:10]), []).append(f)
    for (kategori, platform, _), fiyatlar in sorted(gruplar.items()):
        t = PazarTaramasi(kategori_id=kategori_id[kategori], platform_id=platform_id[platform],
                          sorgu=ALIEXPRESS_SORGU.get(kategori, kategori) if platform == "AliExpress" else kategori,
                          tarih=min(zaman(f["tarih"]) for f in fiyatlar))
        s.add(t); s.flush(); taramalar += 1
        for f in fiyatlar:
            u = satir[f["urun_id"]]
            uzerine_yazilmamis = u["taramada_goruldu"] is None  # 11-23'te görülmediyse değerleri hâlâ 10-20'ninki
            s.add(TaramaSonucu(tarama_id=t.tarama_id, urun_id=f["urun_id"], fiyat=f["fiyat"], para_birimi=u["para_birimi"],
                               puan=u["platform_puani"] if uzerine_yazilmamis else None,
                               degerlendirme_sayisi=u["degerlendirme_sayisi"] if uzerine_yazilmamis else None,
                               satis_adedi=u["satis_adedi"] if uzerine_yazilmamis else None))
    s.flush()

    # --- yorumlar
    for r in q("SELECT * FROM yorumlar ORDER BY yorum_id"):
        puan = r["kullanici_puani"]
        s.add(Yorum(yorum_id=r["yorum_id"], urun_id=urun_esle[r["urun_id"]], yorum_metni=r["yorum_metni"],
                    kullanici_puani=puan if puan in (1, 2, 3, 4, 5) else None, yorum_tarihi=gun(r["yorum_tarihi"])))
    s.flush()

    # --- ajan çalıştırmaları (günlüklerden) + rakip seçimleri
    calisma_esle = {}
    for dosya in sorted(glob.glob(os.path.join(BASE_DIR, "data", "ajan_gunlukleri", "*.json"))):
        g = json.load(open(dosya, encoding="utf-8"))
        a = AjanCalismasi(kategori_id=kategori_id[g["kategori"]], baslangic=zaman(g["calisma_id"][len(g["kategori"]) + 1:]),
                          sure_sn=g.get("sure_sn"), adim_sayisi=g.get("adim_sayisi"), yorum_hedefi=g.get("yorum_hedefi"),
                          yorum_cekildi=g.get("yorum_cekildi", True), kota_bitti=bool(g.get("kota_bitti")),
                          bitis_ozeti=g.get("bitis_ozeti"), gunluk=g)
        s.add(a); s.flush()
        calisma_esle[g["calisma_id"]] = a.calisma_id
    for r in q("SELECT * FROM rakip_secimleri"):
        pazar, segment = ("uluslararasi", r["segment"].split("-", 1)[1]) if r["segment"].startswith("uluslararasi") \
            else ("ana", r["segment"])
        s.add(RakipSecimi(calisma_id=calisma_esle[r["calisma_id"]], urun_id=urun_esle[r["urun_id"]],
                          pazar=pazar, segment=segment, gerekce=r["gerekce"]))
    s.flush()

    # --- konu listesi (k2) + konular + etiketler
    konu_satirlari = q("SELECT * FROM konular ORDER BY konu_id")
    konu_id = {}
    if konu_satirlari:
        kategori = konu_satirlari[0]["kategori"]
        model = (q("SELECT model FROM yorum_etiketleri LIMIT 1") or [[None]])[0][0]
        liste = KonuListesi(kategori_id=kategori_id[kategori], model=model, prompt_surumu="k2", aktif=True,
                            tarih=zaman(konu_satirlari[0]["tarih"]))
        s.add(liste); s.flush()
        for r in konu_satirlari:
            k = Konu(liste_id=liste.liste_id, ad=r["ad"], aciklama=r["aciklama"]); s.add(k); s.flush()
            konu_id[r["ad"]] = k.konu_id
        diger = Konu(liste_id=liste.liste_id, ad="Diğer", aciklama="Listedeki hiçbir konuya uymayan değinmeler")
        s.add(diger); s.flush(); konu_id["Diğer"] = diger.konu_id
        for r in q("SELECT * FROM yorum_etiketleri"):
            s.add(YorumEtiketi(yorum_id=r["yorum_id"], liste_id=liste.liste_id, dil=r["dil"], ceviri=r["ceviri"],
                               urunle_ilgili=None if r["urunle_ilgili"] is None else bool(r["urunle_ilgili"]),
                               sikayet_turu=r["sikayet_turu"].split(",") if r["sikayet_turu"] else [],
                               acik_istek=r["acik_istek"], puan_celiskisi=bool(r["puan_celiskisi"]),
                               model=r["model"], tarih=zaman(r["tarih"])))
        for r in q("SELECT * FROM yorum_analizleri"):
            s.add(YorumKonusu(yorum_id=r["yorum_id"], konu_id=konu_id[r["kategori"]], duygu=r["duygu_durumu"],
                              kanit=r["bahsedilen_detay"]))
    s.flush()

    # --- arama önbelleği, LLM sayacı
    for r in q("SELECT * FROM arama_onbellegi"):
        s.add(AramaOnbellegi(platform_id=platform_id[r["platform"]], sorgu=r["sorgu"], sonuc=json.loads(r["sonuc_json"]),
                             tarih=zaman(r["tarih"])))
    try:
        for g, modeller in json.load(open(os.path.join(BASE_DIR, "data", "llm_kullanim.json"), encoding="utf-8")).items():
            for model, sayi in modeller.items():
                s.add(LlmIstegi(gun=datetime.date.fromisoformat(g), model=model, sayi=sayi))
    except FileNotFoundError:
        pass
    s.commit()

    # --- id'leri açıkça verilen tabloların sayaçlarını ileri al
    for tablo, sutun in [("platformlar", "platform_id"), ("kategoriler", "kategori_id"), ("markalar", "marka_id"),
                         ("urunler", "urun_id"), ("yorumlar", "yorum_id")]:
        s.execute(__import__("sqlalchemy").text(
            f"SELECT setval(pg_get_serial_sequence('{tablo}', '{sutun}'), (SELECT max({sutun}) FROM {tablo}))"))
    s.commit()

    # --- karşılaştırma
    print(f"{'Tablo':<22}{'SQLite':>8}{'PostgreSQL':>12}  Not")
    karsilastir = [
        ("urunler", "urunler", Urun, f"{len(urun_esle) - len(linkler)} tekrar link birleşti"),
        ("markalar", "markalar", Marka, f"{len(marka_esle) - len(anahtarlar)} tekrar marka birleşti"),
        ("yorumlar", "yorumlar", Yorum, ""),
        ("fiyat_gecmisi", "tarama_sonuclari", TaramaSonucu, f"{taramalar} tarama"),
        ("rakip_secimleri", "rakip_secimleri", RakipSecimi, f"{len(calisma_esle)} ajan çalıştırması (günlüklerden)"),
        ("konular", "konular", Konu, "+ 'Diğer'"),
        ("yorum_etiketleri", "yorum_etiketleri", YorumEtiketi, ""),
        ("yorum_analizleri", "yorum_konulari", YorumKonusu, ""),
        ("arama_onbellegi", "arama_onbellegi", AramaOnbellegi, ""),
    ]
    for eski_ad, yeni_ad, model, not_ in karsilastir:
        print(f"{eski_ad + ' → ' + yeni_ad if eski_ad != yeni_ad else yeni_ad:<40}"[:22].ljust(22)
              + f"{q(f'SELECT count(*) FROM {eski_ad}')[0][0]:>8}{s.query(model).count():>12}  {not_}")
    print(f"kategori_urunleri: {s.query(KategoriUrunu).count()} · kategoriler: {s.query(Kategori).count()} "
          f"(tanımlı: {s.query(Kategori).filter(Kategori.tanim.isnot(None)).count()})")
    s.close()


if __name__ == "__main__":
    tasi(sifirla="--sifirla" in sys.argv)
