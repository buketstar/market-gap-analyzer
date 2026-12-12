"""Adım 1 çıktısı — Pazar haritası: bu pazarda kimler var, hangi fiyatta, ne kadar talep görüyorlar?

Yapay zekâ kullanmaz; pazar taramasının (scrapers.platformlar.pazar_tara) kaydettiği ürünlerden hesaplanır.
Adım 2 (temizleme) sonuçlarını uygular ve Adım 3 segmentlerini (segmentle) kullanır: fiyatın alt / orta / üst
üçte biri, aynı para birimindeki platformlarda ORTAK ölçekle (TL platformları birlikte, AliExpress GBP ayrı).

Kullanım:
  python analiz\\pazar_haritasi.py "termos bardak"                                    # kayıtlı veriden harita
  python analiz\\pazar_haritasi.py "termos bardak" --tara AliExpress="thermos mug"    # önce 5 platformu tara
"""
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Urun, Marka, init_db
from scrapers.platformlar import guncel_tarama
from scrapers.yorum_filtresi import sade

SEGMENTLER = ("ekonomik", "orta", "premium")


def segment_sinirlari(fiyatlar):
    """Fiyatların alt ve üst üçte bir sınırları."""
    if len(fiyatlar) < 3:
        return None
    t1, t2 = statistics.quantiles(fiyatlar, n=3)
    return t1, t2


def segment(fiyat, sinirlar):
    if fiyat is None or sinirlar is None:
        return None
    return "ekonomik" if fiyat <= sinirlar[0] else ("orta" if fiyat <= sinirlar[1] else "premium")


ANA_PARA_BIRIMI = "TRY"  # hedef kullanıcı Türkiye'de satış yapacak girişimci


def ana_para_birimi(para_birimleri):
    """Ana pazarın para birimi: Türk platformlarından (TL) ürün varsa HER ZAMAN TL; yoksa en sık görülen.
    Eskiden doğrudan "en çok ürün" kuralıydı → bisiklette temizlik sonrası AliExpress 19, TL toplamı 18 ürün kalınca
    ana pazar GBP oldu ve ajan Türk pazarını uluslararası sandı (2026-11-30)."""
    sayim = Counter(para_birimleri)
    if not sayim:
        return ANA_PARA_BIRIMI
    return ANA_PARA_BIRIMI if sayim[ANA_PARA_BIRIMI] else sayim.most_common(1)[0][0]


def agirlikli_puan(urunler):
    """Değerlendirme sayısıyla ağırlıklı ortalama puan (çok değerlendirilen ürün daha çok sayılır)."""
    pay = sum(u.platform_puani * u.degerlendirme_sayisi for u in urunler if u.platform_puani and u.degerlendirme_sayisi)
    payda = sum(u.degerlendirme_sayisi for u in urunler if u.platform_puani and u.degerlendirme_sayisi)
    return round(pay / payda, 2) if payda else None


def temizlenmis(urunler):
    """Adım 2 sonuçlarını uygular: alakasız ürünleri (ilgili=False) atar, her varyant grubundan yalnızca
    temsilciyi (urun_id == varyant_grubu) bırakır — renkleri aynı değerlendirmeleri paylaştığı için talep
    bir kez sayılır. Döner: (kalan ürünler, elenen sayısı, birleştirilen sayısı, kontrol edilmemiş sayısı)."""
    elenen = [u for u in urunler if u.ilgili is False]
    ilgili = [u for u in urunler if u.ilgili is not False]
    kalan = [u for u in ilgili if u.varyant_grubu in (None, u.urun_id)]
    # Temsilci elenmişse grubun kalan varyantlarından biri temsilci olur
    temsilciler = {u.urun_id for u in kalan}
    for u in ilgili:
        if u.varyant_grubu not in (None, u.urun_id) and u.varyant_grubu not in temsilciler:
            temsilciler.add(u.varyant_grubu)
            kalan.append(u)
    kontrolsuz = sum(u.ilgili is None for u in urunler)
    return kalan, len(elenen), len(ilgili) - len(kalan), kontrolsuz


def segmentle(session, kategori):
    """Adım 3 — Segmentleme: temizlenmiş (alakasızlar atılmış, varyantlar birleşmiş) ürünlere fiyat segmenti atar.
    Aynı para birimindeki platformlar ORTAK ölçekte üçe bölünür (TL: Trendyol + Hepsiburada + Amazon + n11);
    farklı para birimindeki platform (AliExpress, GBP / İngiltere teslimatı) kendi ölçeğinde kalır — o fiyatlar
    Türkiye'deki alıcının ödediği fiyat değil, kurla çevirmek yanıltır. (Kullanıcı kararı, 2026-11-23)
    Platform içi bölme kullanılmaz: Hepsiburada'nın ilk sonuçları neredeyse hep Stanley olduğundan 1.100 TL'lik
    Stanley orada "ekonomik" çıkıyordu.
    Döner: {platform: {"sinirlar": (t1, t2), "para_birimi": .., "urunler": [(urun, segment)]}}"""
    tum = [u for u in guncel_tarama(session, kategori) if u.mevcut_fiyat is not None]
    platformlar = {}
    for platform in sorted({u.platform for u in tum}):
        pu, *_ = temizlenmis([u for u in tum if u.platform == platform])
        if pu:
            platformlar[platform] = pu
    sinirlar = {}
    for pb in {pu[0].para_birimi for pu in platformlar.values()}:
        fiyatlar = sorted(u.mevcut_fiyat for pu in platformlar.values() if pu[0].para_birimi == pb for u in pu)
        sinirlar[pb] = segment_sinirlari(fiyatlar)
    return {platform: {"sinirlar": sinirlar[pu[0].para_birimi], "para_birimi": pu[0].para_birimi,
                       "urunler": [(u, segment(u.mevcut_fiyat, sinirlar[pu[0].para_birimi])) for u in pu]}
            for platform, pu in platformlar.items()}


def pazar_haritasi(kategori):
    """Kategori için platform bazında segment, marka ve lider bilgisi döndürür."""
    session = Session()
    try:
        markalar = {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
        tum = [u for u in guncel_tarama(session, kategori) if u.mevcut_fiyat is not None]
        segmentli = segmentle(session, kategori)
        harita = {}
        for platform, sp in segmentli.items():
            _, elenen, birlesen, kontrolsuz = temizlenmis([u for u in tum if u.platform == platform])
            pu = [u for u, _ in sp["urunler"]]
            fiyatlar = sorted(u.mevcut_fiyat for u in pu)
            sinirlar = sp["sinirlar"]
            segment_ozeti = {}
            for s in SEGMENTLER:
                su = [u for u, us in sp["urunler"] if us == s]
                if not su:
                    continue
                segment_ozeti[s] = {
                    "urun": len(su),
                    "fiyat": (min(u.mevcut_fiyat for u in su), max(u.mevcut_fiyat for u in su)),
                    "talep": sum(u.degerlendirme_sayisi or 0 for u in su),
                    "puan": agirlikli_puan(su),
                    "liderler": sorted(su, key=lambda u: u.degerlendirme_sayisi or 0, reverse=True)[:3],
                }
            marka_ozeti = defaultdict(lambda: {"urun": 0, "talep": 0})
            for u in pu:
                if u.marka_id:
                    marka_ozeti[markalar[u.marka_id]]["urun"] += 1
                    marka_ozeti[markalar[u.marka_id]]["talep"] += u.degerlendirme_sayisi or 0
            harita[platform] = {
                "urun": len(pu),
                "para_birimi": pu[0].para_birimi,
                "fiyat": (fiyatlar[0], statistics.median(fiyatlar), fiyatlar[-1]),
                "sinirlar": sinirlar,
                "segmentler": segment_ozeti,
                "markalar": sorted(marka_ozeti.items(), key=lambda x: x[1]["talep"], reverse=True)[:5],
                "temizlik": {"elenen": elenen, "birlesen": birlesen, "kontrolsuz": kontrolsuz},
            }
        return harita
    finally:
        session.close()


def yazdir(kategori, harita):
    if not harita:
        print(f"'{kategori}' için fiyatlı ürün yok. Önce: python analiz\\pazar_haritasi.py \"{kategori}\" --tara")
        return
    print("=" * 96 + f"\nPAZAR HARİTASI — {kategori}\n" + "=" * 96)
    for platform, h in harita.items():
        pb = h["para_birimi"] or ""
        enaz, orta, encok = h["fiyat"]
        t = h["temizlik"]
        print(f"\n■ {platform} — {h['urun']} ürün · fiyat {enaz:,.2f}–{encok:,.2f} {pb} (ortanca {orta:,.2f})")
        print(f"  Temizleme: {t['elenen']} alakasız elendi, {t['birlesen']} varyant birleştirildi"
              + (f" · ⚠️ {t['kontrolsuz']} ürün henüz kontrol edilmedi (temizleme.py)" if t["kontrolsuz"] else ""))
        if h["sinirlar"]:
            print(f"  Segment sınırları: ekonomik ≤ {h['sinirlar'][0]:,.2f} < orta ≤ {h['sinirlar'][1]:,.2f} < premium")
        print(f"  {'Segment':<10}{'Ürün':>5}{'Fiyat aralığı':>24}{'Talep*':>9}{'Puan**':>8}   Lider ürünler")
        for s, v in h["segmentler"].items():
            liderler = " · ".join(f"{u.urun_adi[:28]} ({u.degerlendirme_sayisi or 0})" for u in v["liderler"])
            aralik = f"{v['fiyat'][0]:,.0f}–{v['fiyat'][1]:,.0f} {pb}"
            print(f"  {s:<10}{v['urun']:>5}{aralik:>24}{v['talep']:>9}{(v['puan'] or '-'):>8}   {liderler}")
        if h["markalar"]:
            print("  Markalar (talebe göre): " + ", ".join(f"{m} {v['talep']}" for m, v in h["markalar"]))
    print("\n* Talep = toplam değerlendirme sayısı (satışın yaklaşık göstergesi)   ** Değerlendirme sayısıyla ağırlıklı ortalama puan")
    print("Not: Varyantlar (renkler) tek ürün sayılır. Segment sınırları aynı para birimindeki platformlarda ortaktır "
          "(TL platformları birlikte; AliExpress GBP ayrı).")


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if a != "--tara"]
    if not argumanlar:
        sys.exit(__doc__)
    kategori = argumanlar[0]
    if "--tara" in sys.argv:
        from scrapers.platformlar import pazar_tara
        init_db()
        sorgular = dict(a.split("=", 1) for a in argumanlar[1:] if "=" in a)
        pazar_tara(kategori, sorgular=sorgular, adet=30)
    yazdir(kategori, pazar_haritasi(kategori))
