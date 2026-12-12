"""Satıcı ve gönderim analizi — ürün iyi olsa bile satış kanalı müşteriyi kaybettirebilir.

Konu listesinden (Adım 5) BAĞIMSIZ, ayrı bir tarama: her yorum için sabit ve kategoriden bağımsız bir sınıflandırma
→ satici_etiketleri. Aynı sınıflar her kategoride kullanıldığı için kategoriler, platformlar ve segmentler
karşılaştırılabilir.

1. Tarama (LLM, 30'arlı paket, flash-lite önce): satıcıdan/gönderimden söz ediyor mu, duygusu, sorun türleri, olumlu
   yönler, memnuniyetsizliğin kaynağı (ürün / satıcı-gönderim / ikisi), puan yönlendirme ("öne çıksın diye 5★").
2. Analiz (Python, LLM yok):
   · sorun türü başına hizmet fırsat skoru = 100 × sıklık × yaygınlık (firsat.skorla ile aynı formül; sorunlar
     tanım gereği olumsuz). "Satıcı ve gönderim (genel)" satırı ürün konularının skorlarıyla kıyaslanabilir.
   · platform / segment / ilan kırılımı: hangi kanalda satıcı sorunu yoğun
   · puan etkisi: düşük puanların ne kadarı ürün değil satıcı kaynaklı; o yorumlar olmasa ortalama ne olurdu
   · puan yönlendirme: şikâyet içerdiği hâlde 5★ verilen yorumlar (puanı şişirir)

Sınırlılıklar:
  · Satıcı (mağaza) adı çekilmiyor → kırılım ilan (ürün linki) ve platform düzeyinde.
  · Kazıma aşamasındaki içeriksiz yorum filtresi (scrapers/yorum_filtresi.py) "hızlı kargo, teşekkürler" gibi yalnızca
    hizmeti öven kısa yorumları kaydetmiyor → olumlu satıcı değinileri olduğundan AZ görünür; şikâyetler (anlamlı
    kelime içerdiği için) çoğunlukla kalır.

Kullanım:
  python analiz\\satici.py "termos bardak"            # eksik yorumları tara + rapor
  python analiz\\satici.py "termos bardak" --rapor    # LLM'e gitmeden rapor
  python analiz\\satici.py "termos bardak" --yenile   # bu yorumların satıcı etiketlerini silip baştan tara
"""
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Literal, Optional

from google.genai import types
from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, SaticiEtiketi, Marka, init_db
from analiz.llm import uret, KotaBitti, HAFIF_ONCE
from analiz.musteri_sesi import orneklem
from analiz.firsat import skorla, cesitli_kanit
from scrapers.yorum_filtresi import kucuk_harf

PAKET_BOYUTU = 30
SURUM = "s3"  # SATICI_SISTEM değişince artır (s2: yönlendirme yalnızca açık beyan; s3: + birebir alıntı doğrulaması)
GENEL_SATIR = "Satıcı ve gönderim (genel)"
MODELLER_ = HAFIF_ONCE  # --yalniz-hafif: yalnızca hafif model

SORUNLAR = ("ilgisizlik ve iletişim", "yanlış veya eksik ürün", "hasarlı veya kusurlu gönderim",
            "kullanılmış veya açılmış ürün", "sahte ürün şüphesi", "özensiz paketleme",
            "geç gönderim veya teslimat", "iade, değişim, garanti sorunu", "ilanla uyumsuz ürün")
OLUMLULAR = ("hızlı gönderim", "özenli paketleme", "iyi iletişim ve ilgi", "hediye veya not",
             "sorun çözme", "ilanla birebir ürün")
KAYNAKLAR = ("yok", "ürün", "satıcı/gönderim", "ikisi")


class SaticiDurumu(BaseModel):
    yorum_id: int
    degindi: bool
    duygu: Optional[Literal["olumlu", "olumsuz", "nötr"]] = None
    sorunlar: list[Literal[SORUNLAR]]
    olumlular: list[Literal[OLUMLULAR]]
    memnuniyetsizlik_kaynagi: Literal[KAYNAKLAR]
    puan_yonlendirme: bool
    yonlendirme_alintisi: Optional[str] = None
    kanit: Optional[str] = None


SATICI_SISTEM = """Sen bir e-ticaret satış kanalı analistisin. Her yorumu YALNIZCA satıcı ve gönderim deneyimi açısından
incele (ürünün kendi özellikleri bu görevin konusu değil, yalnızca memnuniyetsizliğin kaynağını belirlerken kullan).
Her yorum için:
- degindi: yorum satıcıdan/mağazadan, gönderilen ürünün durumundan, paketlemeden, kargodan/teslimattan, iade/değişimden
  ya da satıcının iletişiminden söz ediyor mu?
- duygu: degindi ise satıcı/gönderim deneyiminin genel duygusu (olumlu/olumsuz/nötr); değilse null.
- sorunlar: yaşanan satıcı/gönderim sorunları (yalnızca listedekiler; yoksa boş liste):
  * "ilgisizlik ve iletişim": cevap vermeme, kaba tutum, ilgisizlik
  * "yanlış veya eksik ürün": farklı renk/beden/model, eksik parça veya adet
  * "hasarlı veya kusurlu gönderim": ürün kırık, ezik, çizik, defolu GELDİ (kullanımla sonradan bozulma DEĞİL)
  * "kullanılmış veya açılmış ürün"
  * "sahte ürün şüphesi": müşteri gönderilen ürünün orijinal olmadığını düşünüyor
  * "özensiz paketleme": korumasız, yırtık, kirli paket; ürünün kendi kutusu yok/hasarlı/kirli
  * "geç gönderim veya teslimat"
  * "iade, değişim, garanti sorunu": iade/değişim kabul edilmemesi, garanti/fatura belgesi verilmemesi
  * "ilanla uyumsuz ürün": ürün ilandaki görsel/açıklamadan farklı
- olumlular: övülen yönler (yalnızca listedekiler): "hızlı gönderim", "özenli paketleme", "iyi iletişim ve ilgi",
  "hediye veya not", "sorun çözme", "ilanla birebir ürün".
- memnuniyetsizlik_kaynagi: yorumda memnuniyetsizlik var mı, varsa kaynağı: "yok" / "ürün" (ürünün kendi
  özelliği: tasarım, performans, dayanıklılık) / "satıcı/gönderim" (ürün iyi ya da ürüne dair yargı yok ama satıcı,
  paket, kargo, gönderilen ürünün durumu kötü) / "ikisi".
- puan_yonlendirme: YALNIZCA müşteri yıldızı başka bir amaçla verdiğini AÇIKÇA söylüyorsa true ("öne çıksın /
  görünsün diye 5 yıldız verdim", "satıcı 5 yıldız istedi", "yıldızı kargo için kırdım"). Yüksek yıldız verip
  şikâyet etmek tek başına yönlendirme DEĞİLDİR (false).
- yonlendirme_alintisi: puan_yonlendirme true ise yorumdan yıldız/puan beyanını içeren BİREBİR alıntı (yorumun
  kendi dilinde, değiştirmeden, en fazla 15 kelime); değilse null.
- kanit: degindi ise yorumdan kısa Türkçe kanıt (en fazla 12 kelime; yabancı dildeyse çevirerek), değilse null.
Her yorum için TAM OLARAK bir sonuç döndür; yorum_id'yi değiştirme."""


# ---------- 1. tarama ----------
def _normal(metin):
    return " ".join(re.findall(r"\w+", kucuk_harf(metin or "")))


def alinti_var_mi(alinti, metin):
    """Modelin 'yönlendirme' işareti, yorumda birebir geçen bir alıntıyla desteklenmeli (flash-lite yıldızdan hiç söz
    etmeyen 5★ şikâyetleri de işaretliyordu, 2026-11-25). Dilden bağımsız: harf/rakam dizisi olarak karşılaştırılır."""
    a = _normal(alinti)
    return len(a) >= 8 and a in _normal(metin)



def tara(session, yorumlar, yenile=False):
    idler = [y.yorum_id for y in yorumlar]
    if yenile:
        silinen = (session.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler))
                   .delete(synchronize_session=False))
        session.commit()
        print(f"🗑️  {silinen} satıcı etiketi silindi")
    etiketli = {e.yorum_id for e in session.query(SaticiEtiketi.yorum_id).filter(SaticiEtiketi.yorum_id.in_(idler))}
    bekleyen = [y for y in yorumlar if y.yorum_id not in etiketli]
    if not bekleyen:
        print("🏪 Tüm yorumlar satıcı açısından zaten taranmış.")
        return
    ayar = types.GenerateContentConfig(response_mime_type="application/json", response_schema=list[SaticiDurumu],
                                       temperature=0, system_instruction=SATICI_SISTEM)
    paket_sayisi = (len(bekleyen) + PAKET_BOYUTU - 1) // PAKET_BOYUTU
    print(f"🏪 Satıcı taraması: {len(bekleyen)} yorum → {paket_sayisi} istek")
    for p in range(paket_sayisi):
        paket = bekleyen[p * PAKET_BOYUTU:(p + 1) * PAKET_BOYUTU]
        metin = "\n".join(f"[{y.yorum_id}] ({y.kullanici_puani}★) {y.yorum_metni}" for y in paket)
        try:
            cevap = uret(f"Yorumlar:\n{metin}", ayar, MODELLER_)
        except KotaBitti as e:
            print(f"⛔ {e}\n   Kaydedilenler kalır; tekrar çalıştırınca yalnızca kalanlar gönderilir.")
            return
        if cevap.parsed is None:
            print(f"  ⚠️ Paket {p + 1} şemaya uymadı, atlandı.")
            continue
        model = getattr(cevap, "model_version", None)
        paket_idler, gelen = {y.yorum_id for y in paket}, set()
        metinler = {y.yorum_id: y.yorum_metni for y in paket}
        for d in cevap.parsed:
            if d.yorum_id not in paket_idler or d.yorum_id in gelen:
                continue
            gelen.add(d.yorum_id)
            session.add(SaticiEtiketi(
                yorum_id=d.yorum_id, degindi=d.degindi, duygu=d.duygu if d.degindi else None,
                sorunlar=sorted(set(d.sorunlar)), olumlular=sorted(set(d.olumlular)),
                memnuniyetsizlik_kaynagi=d.memnuniyetsizlik_kaynagi,
                puan_yonlendirme=d.puan_yonlendirme and alinti_var_mi(d.yonlendirme_alintisi, metinler[d.yorum_id]),
                kanit=(d.kanit or None) and d.kanit[:500], model=model, surum=SURUM))
        session.commit()
        print(f"   Paket {p + 1}/{paket_sayisi}: {len(gelen)}/{len(paket)} yorum ({model})")


# ---------- 2. analiz (LLM yok) ----------
def _ortalama(puanlar):
    puanlar = [p for p in puanlar if p is not None]
    return sum(puanlar) / len(puanlar) if puanlar else None


def analiz_et(session, kategori, urunler, yorumlar):
    markalar = {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
    yorum_by_id = {y.yorum_id: y for y in yorumlar}
    etiket = {e.yorum_id: e for e in session.query(SaticiEtiketi)
              .filter(SaticiEtiketi.yorum_id.in_(list(yorum_by_id)))}
    idler = set(etiket)
    yorum_urun = {i: yorum_by_id[i].urun_id for i in idler}
    urun_idler = {yorum_urun[i] for i in idler}

    def ilan(urun_id):
        u, s = urunler[urun_id]
        return f"{markalar.get(u.marka_id) or 'markasız'} · {u.platform} ({s})"

    # Sorun türleri → hizmet fırsat skoru (sorun = olumsuz); genel satır ürün konularıyla kıyaslanabilir
    satirlar = [(i, s, "olumsuz", etiket[i].kanit) for i in idler for s in etiket[i].sorunlar]
    sorun_skorlari = skorla(idler, urun_idler, satirlar, yorum_urun)
    genel = skorla(idler, urun_idler, [(i, GENEL_SATIR, etiket[i].duygu, etiket[i].kanit)
                                       for i in idler if etiket[i].degindi and etiket[i].duygu], yorum_urun)

    def kirilim(anahtar):
        g = defaultdict(list)
        for i in idler:
            g[anahtar(yorum_urun[i])].append(etiket[i])
        sonuc = []
        for ad, es in g.items():
            olumsuz = [e for e in es if e.duygu == "olumsuz" or e.sorunlar]
            sonuc.append({"ad": ad, "n": len(es), "degindi": sum(e.degindi for e in es), "olumsuz": len(olumsuz),
                          "oran": len(olumsuz) / len(es),
                          "en_cok": Counter(s for e in es for s in e.sorunlar).most_common(2)})
        return sorted(sonuc, key=lambda x: (-x["oran"], -x["n"]))

    # Puan etkisi
    kaynak = Counter(etiket[i].memnuniyetsizlik_kaynagi for i in idler)
    dusuk = [i for i in idler if (yorum_by_id[i].kullanici_puani or 5) <= 3]
    dusuk_kaynak = Counter(etiket[i].memnuniyetsizlik_kaynagi for i in dusuk)
    satici_kaynakli = [i for i in idler if etiket[i].memnuniyetsizlik_kaynagi == "satıcı/gönderim"]
    puan_tum = _ortalama(yorum_by_id[i].kullanici_puani for i in idler)
    puan_satici = _ortalama(yorum_by_id[i].kullanici_puani for i in satici_kaynakli)
    puan_satici_haric = _ortalama(yorum_by_id[i].kullanici_puani for i in idler if i not in satici_kaynakli)
    yonlendirme = [i for i in idler if etiket[i].puan_yonlendirme]
    # Yıldıza yansımayan satıcı şikâyeti (hesap, LLM değil): ≥4★ ama satıcı/gönderim kaynaklı memnuniyetsizlik
    gizli = [i for i in idler if (yorum_by_id[i].kullanici_puani or 0) >= 4
             and etiket[i].memnuniyetsizlik_kaynagi in ("satıcı/gönderim", "ikisi")]
    satici_sikayetli = [i for i in idler if etiket[i].memnuniyetsizlik_kaynagi in ("satıcı/gönderim", "ikisi")]

    return {
        "kategori": kategori, "n": len(idler), "toplam": len(yorumlar), "rakip": len(urun_idler),
        "degindi": sum(e.degindi for e in etiket.values()),
        "duygu": Counter(e.duygu for e in etiket.values() if e.degindi),
        "sorunlar": sorun_skorlari, "genel": genel[0] if genel else None,
        "olumlular": Counter(o for e in etiket.values() for o in e.olumlular),
        "platform": kirilim(lambda u: urunler[u][0].platform),
        "segment": kirilim(lambda u: urunler[u][1]),
        "ilan": kirilim(ilan),
        "kaynak": kaynak, "dusuk_n": len(dusuk), "dusuk_kaynak": dusuk_kaynak,
        "puan_tum": puan_tum, "puan_satici": puan_satici, "puan_satici_haric": puan_satici_haric,
        "satici_kaynakli": len(satici_kaynakli),
        "yonlendirme": [(yorum_by_id[i].kullanici_puani, yorum_by_id[i].yorum_metni, ilan(yorum_urun[i]))
                        for i in yonlendirme],
        "gizli": len(gizli), "satici_sikayetli": len(satici_sikayetli),
        "ilan_adi": ilan,
    }


def yazdir(a):
    print("\n" + "=" * 92 + f"\nSATICI VE GÖNDERİM ANALİZİ — {a['kategori']}  ({a['n']}/{a['toplam']} yorum taranmış, "
          f"{a['rakip']} rakip ilan)\n" + "=" * 92)
    if not a["n"]:
        print("Taranmış yorum yok.")
        return
    d = a["duygu"]
    print(f"Satıcı/gönderimden söz eden: {a['degindi']} yorum ({a['degindi'] / a['n']:.0%}) — "
          f"olumlu {d['olumlu']}, olumsuz {d['olumsuz']}, nötr {d['nötr']}")

    g = a["genel"]
    if g:
        print(f"\n{GENEL_SATIR}: fırsat skoru {g['skor']} (sıklık {g['siklik']:.0%} × olumsuzluk {g['olumsuzluk']:.0%} × "
              f"yaygınlık {g['yayginlik']:.0%}; {g['olumsuz']} olumsuz yorum, güven {g['guven']})")
        print("   → aynı formül, ürün konularının skorlarıyla doğrudan kıyaslanabilir (python analiz\\firsat.py)")

    print(f"\nSorun türleri (hizmet fırsat skoru = 100 × sıklık × yaygınlık):")
    if not a["sorunlar"]:
        print("   (sorun yok)")
    print(f"   {'Sorun':<32}{'Yorum':>6}{'Rakip':>7}{'Skor':>7}{'Endeks':>8}  Güven   Kanıt")
    for s in a["sorunlar"]:
        kanit = cesitli_kanit(s["kanitlar"], 2)
        print(f"   {s['konu']:<32}{s['olumsuz']:>6}{s['etkilenen']:>4}/{s['rakip']:<2}{s['skor']:>7}{s['endeks']:>8}  "
              f"{s['guven']:<7} " + " | ".join(f"“{k}”" for _, k in kanit))

    if a["olumlular"]:
        print("\nÖvülen yönler (rakip satıcıların sunduğu standart): "
              + ", ".join(f"{k} {n}" for k, n in a["olumlular"].most_common()))

    for baslik, anahtar in (("Platform", "platform"), ("Segment", "segment")):
        print(f"\n{baslik} kırılımı:   {'Yorum':>6}{'Söz eden':>10}{'Olumsuz':>9}{'Oran':>7}   En sık sorun")
        for r in a[anahtar]:
            print(f"   {r['ad'][:22]:<22}{r['n']:>6}{r['degindi']:>10}{r['olumsuz']:>9}{r['oran']:>7.0%}   "
                  + ", ".join(f"{k} ({n})" for k, n in r["en_cok"]))
    sorunlu = [r for r in a["ilan"] if r["olumsuz"]]
    if sorunlu:
        print("\nSatıcı sorunu olan ilanlar:")
        for r in sorunlu[:6]:
            print(f"   {r['ad'][:44]:<44} {r['olumsuz']}/{r['n']} yorum ({r['oran']:.0%})   "
                  + ", ".join(k for k, _ in r["en_cok"]))

    print("\nPuan etkisi — memnuniyetsizliğin kaynağı:")
    k = a["kaynak"]
    print(f"   Tüm yorumlar: ürün {k['ürün']}, satıcı/gönderim {k['satıcı/gönderim']}, ikisi {k['ikisi']}, yok {k['yok']}")
    if a["dusuk_n"]:
        dk = a["dusuk_kaynak"]
        print(f"   ≤3★ {a['dusuk_n']} yorum: ürün {dk['ürün']}, satıcı/gönderim {dk['satıcı/gönderim']}, ikisi {dk['ikisi']}, "
              f"yok {dk['yok']} → düşük puanların {(dk['satıcı/gönderim'] + dk['ikisi']) / a['dusuk_n']:.0%}'inde satıcı payı var")
    if a["puan_satici"] is not None:
        print(f"   Yalnızca satıcı/gönderim yüzünden memnuniyetsiz {a['satici_kaynakli']} yorumun ortalaması "
              f"{a['puan_satici']:.2f}★ · tüm yorumlar {a['puan_tum']:.2f}★ · bu yorumlar olmasa {a['puan_satici_haric']:.2f}★")

    if a["satici_sikayetli"]:
        print(f"   Yıldıza yansımayan satıcı şikâyeti: satıcı/gönderim şikâyeti olan {a['satici_sikayetli']} yorumun "
              f"{a['gizli']}'i (%{100 * a['gizli'] / a['satici_sikayetli']:.0f}) 4–5★ verilmiş")

    if a["yonlendirme"]:
        print(f"\nAçık puan yönlendirme ({len(a['yonlendirme'])}) — müşteri yıldızı başka amaçla verdiğini söylüyor:")
        for puan, metin, ilan in a["yonlendirme"][:5]:
            print(f"   ({puan}★) {metin[:90]}  [{ilan}]")

    # Kural tabanlı yorum (sayılardan; LLM yok)
    print("\nNe anlama geliyor:")
    if a["dusuk_n"]:
        pay = (a["dusuk_kaynak"]["satıcı/gönderim"] + a["dusuk_kaynak"]["ikisi"]) / a["dusuk_n"]
        if pay >= 0.25:
            print(f"   • Düşük puanların {pay:.0%}'inde satıcı/gönderim payı var: iyi bir ürün de kötü bir satış kanalıyla "
                  "puan kaybeder. Kanal (kendi mağaza, güvenilir satıcı, paketleme standardı) ürün kadar önemli.")
        else:
            print(f"   • Düşük puanların yalnızca {pay:.0%}'inde satıcı payı var: bu pazarda sorun daha çok ürünün kendisinde.")
    if a["sorunlar"]:
        s = a["sorunlar"][0]
        print(f"   • En büyük hizmet boşluğu: “{s['konu']}” ({s['etkilenen']}/{s['rakip']} rakip ilanda) → yeni giren için "
              "kolay farklılaşma noktası.")
    if a["satici_sikayetli"] and a["gizli"] / a["satici_sikayetli"] >= 0.5:
        print(f"   • Satıcı şikâyetlerinin %{100 * a['gizli'] / a['satici_sikayetli']:.0f}'i 4–5★ yorumlarda"
              + (f" ({len(a['yonlendirme'])} müşteri bunu bilerek yaptığını söylüyor)" if a["yonlendirme"] else "")
              + ": platform puanı satıcı sorununu göstermiyor; ilan seçerken yıldıza değil yorum metnine bakılmalı.")


def calistir(kategori, yalnizca_rapor=False, yenile=False, urun_basina=None):
    init_db()
    session = Session()
    try:
        _, urunler, yorumlar = orneklem(session, kategori, *([urun_basina] if urun_basina else []))
        if not yalnizca_rapor:
            tara(session, yorumlar, yenile=yenile)
            from analiz.ceviri import kanitlari_cevir
            try:
                kanitlari_cevir(kategori)
            except KotaBitti as e:
                print(f"⛔ Kanıt çevirisi yarım kaldı: {e}")
        a = analiz_et(session, kategori, urunler, yorumlar)
        yazdir(a)
        return a
    finally:
        session.close()


if __name__ == "__main__":
    argumanlar = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    if "--yalniz-hafif" in sys.argv:
        MODELLER_ = HAFIF_ONCE[:1]
    calistir(argumanlar[0], yalnizca_rapor="--rapor" in sys.argv, yenile="--yenile" in sys.argv)
