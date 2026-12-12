"""Market Gap Analyzer — web sunucusu (Python/Flask arka uç, HTML + CSS + JavaScript önyüz).

  Proje klasöründeki "Market Gap Analyzer.bat" dosyasına çift tıklayın
  ya da:  python web\\sunucu.py   →  http://127.0.0.1:8050   (yalnızca bu bilgisayardan erişilir)

Önyüz üç dosya (web/ klasöründe):
  index.html   tek sayfa iskeleti        style.css   stiller        script.js   sayfalar ve API çağrıları
Arka uç: veritabanı, analiz modülleri (web/veri.py → analiz/), grafikler (web/grafikler.py, Plotly/Python) ve iş
kuyruğu (analiz/is_yurutucu.py). Sonuçlar her istekte veritabanından canlı hesaplanır; LLM'i yalnızca başlatılan
analiz kullanır.

İki kullanıcı, iki arayüz (script.js içinde, adres çubuğundaki # ile):
  #/tuketici   satın almayı düşünen kişi: ürün karneleri, en çok şikâyet edilenler, satıcı uyarıları
  #/sirket     pazara ürün sunacak şirket: fırsat skoru, pazar, satıcı, kapsam, F1; yeni analiz başlatma

İki dil (2026-12-08): her API çağrısı ?dil=en alabilir. Sitenin kendi metinleri T("tr", "en"), veriden gelen
metinler (konu adı, alıntı, gerekçe) V(...) ile çevrilir — bkz. web/dil.py ve web/ceviri_en.py.
"""
import datetime
import json
import os
import sys

import plotly
from flask import Flask, Response, abort, request, send_from_directory

WEB = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WEB)
import grafikler as g
import veri
from dil import T, V, ingilizce_mi, tablo as tablo_cevir

ONYUZ = {"index.html", "style.css", "script.js"}  # yalnızca bu üç dosya sunulur (.py dosyaları asla)
PLOTLY_JS = os.path.join(os.path.dirname(plotly.__file__), "package_data")
app = Flask(__name__, static_folder=None)


# ---------------------------------------------------------------- yardımcılar
def _json_varsayilan(x):
    if isinstance(x, (datetime.datetime, datetime.date)):
        return x.isoformat()
    if isinstance(x, set):
        return sorted(x)
    raise TypeError(type(x))


def cevap(veri_):
    return Response(json.dumps(veri_, default=_json_varsayilan, ensure_ascii=False), mimetype="application/json")


def fig(f):
    """Plotly figürü (Python'da hazırlanır) → tarayıcıda plotly.js ile çizilecek JSON."""
    return json.loads(f.to_json())


def kategori_param():
    k = " ".join((request.args.get("k") or "").split())
    if not k:
        abort(400, "k parametresi gerekli")
    return k


def filtre_param():
    """?seg=&pl=&marka= → (fonksiyon ya da None, sözlük). Site filtre çubuğu ve grafiğe tıklama bunu gönderir."""
    d = {a: " ".join((request.args.get(a) or "").split())[:80] for a in ("seg", "pl", "marka")}
    d = {a: v for a, v in d.items() if v}
    return veri.filtre_yap(**d), d


def tl(x):
    return f"{x:,.0f}" if ingilizce_mi() else f"{x:,.0f}".replace(",", ".")


def yuzde(x):
    return None if x is None else round(100 * x)


def pct(x):
    """Yüzde yazımı: Türkçe %40, İngilizce 40%."""
    return "—" if x is None else T(f"%{yuzde(x)}", f"{yuzde(x)}%")


def ondalik(x, n=2):
    return T(f"{x:.{n}f}".replace(".", ","), f"{x:.{n}f}")


def guven(g_):
    return T(g_, {"yüksek": "high", "orta": "medium", "düşük": "low"}.get(g_, g_))


def ilan_adi(ad):
    """"Stanley · Hepsiburada (orta)" → yalnızca parantezdeki segment çevrilir (marka/platform özel ad)."""
    import re
    if not ad or not ingilizce_mi():
        return ad
    return re.sub(r"\(([^()]+)\)\s*$", lambda m: f"({V(m.group(1))})", ad)


def kanitlar(liste):
    return [(ilan_adi(kaynak), V(metin)) for kaynak, metin in liste]


# ---------------------------------------------------------------- sayfalar ve statik dosyalar
@app.get("/")
def ana():
    return send_from_directory(WEB, "index.html")


@app.get("/<ad>")
def onyuz(ad):
    if ad not in ONYUZ:
        abort(404)
    yanit = send_from_directory(WEB, ad)
    yanit.headers["Cache-Control"] = "no-cache"  # kod değişince tarayıcı eski dosyayı göstermesin
    return yanit


@app.get("/vendor/plotly.min.js")
def plotly_js():
    return send_from_directory(PLOTLY_JS, "plotly.min.js")


# ---------------------------------------------------------------- ortak API
@app.get("/api/pazarlar")
def api_pazarlar():
    pazarlar = [{**p, "goster": V(p["ad"]), "firsat": V(p["firsat"]), "sikayet": [V(x) for x in p["sikayet"]]}
                for p in veri.pazar_ozetleri()]
    isler = [{**i, "goster": V(i["kategori"])} for i in veri.aktif_isler()]
    return cevap({"pazarlar": pazarlar, "isler": isler})


@app.get("/api/ara")
def api_ara():
    q = " ".join((request.args.get("q") or "").split())
    if not 2 <= len(q) <= 100:
        return cevap({"hata": T("Bir ürün kategorisi yazın (2–100 karakter).",
                                "Type a product category (2–100 characters).")})
    var = veri.kategori_bul(q) or _ingilizce_addan(q)
    return cevap({"kategori": var or q.lower(), "hazir": bool(var and veri.firsat(var))})


def _ingilizce_addan(q):
    """İngilizce arayüzde kategorinin İngilizce adıyla arama ("thermos cup" → "termos bardak")."""
    if not ingilizce_mi():
        return None
    hedef = q.lower().strip()
    return next((k["ad"] for k in veri.kategoriler() if (V(k["ad"]) or "").lower().strip() == hedef), None)


@app.post("/api/is")
def api_is_olustur():
    # Yalnızca bu sitenin kendi sayfalarından: JSON gövde (başka sitelerden gelen basit form isteği reddedilir)
    # ve aynı köken. Site 127.0.0.1'e bağlı; bu kontrol tarayıcıdaki başka sekmelerin istek atmasını engeller.
    kok = request.headers.get("Origin")
    if not request.is_json or (kok and kok.rstrip("/") != request.host_url.rstrip("/")):
        abort(403)
    govde = request.get_json(silent=True) or {}
    k = " ".join(str(govde.get("kategori") or "").split())
    if not 2 <= len(k) <= 100:
        return cevap({"hata": T("Kategori adı 2–100 karakter olmalı.", "Category name must be 2–100 characters.")})
    kapsam = str(govde.get("kapsam") or "").strip()[:1000]
    if govde.get("kapsam_degistir"):  # rapor sayfasındaki "Kapsamı değiştir": boş metin = kapsamı kaldır
        return cevap({"is_id": veri.is_olustur(veri.kategori_bul(k) or k.lower(), kapsam, kapsam_degistir=True)})
    return cevap({"is_id": veri.is_olustur(veri.kategori_bul(k) or k.lower(), kapsam or None)})


@app.get("/api/tanim")
def api_tanim():
    return cevap({"tanim": veri.kategori_tanimi(kategori_param()) or ""})


ADIM_EN = {"tarama": ("Market scan", "Products, prices, ratings and demand on 5 platforms"),
           "temizleme": ("Cleaning", "Removing irrelevant products and colour variants"),
           "ajan": ("Product selection", "The AI agent picks the products to study and collects their reviews"),
           "kapsam": ("Scope check", "Do the selected products match the scope, according to their reviews"),
           "musteri_sesi": ("Voice of the customer", "Topic discovery and review labelling"),
           "satici": ("Seller analysis", "Seller and delivery experience scan"),
           "firsat": ("Opportunity score", "Calculating the gaps")}


@app.get("/api/is/<int:is_id>")
def api_is(is_id):
    from analiz.is_yurutucu import ADIMLAR
    d = veri.is_durumu(is_id)
    if not d:
        abort(404)
    d["goster"] = V(d["kategori"])
    d["adimlar"] = [{"anahtar": a, "ad": T(ad, ADIM_EN.get(a, (ad,))[0]), "aciklama": T(acik, ADIM_EN.get(a, (0, acik))[1])}
                    for a, ad, acik in ADIMLAR]
    if ingilizce_mi():
        d["mesajlar"] = {a: V(m) for a, m in (d["mesajlar"] or {}).items()}
        d["hata"] = V(d["hata"])
    return cevap(d)


# ---------------------------------------------------------------- tüketici
@app.get("/api/tuketici")
def api_tuketici():
    k = kategori_param()
    karneler, f, s = veri.urun_karneleri(k), veri.firsat(k), veri.satici(k)
    if not karneler or not f:
        return cevap({"kategori": k, "goster": V(k), "hazir": False})
    dikkat = [{"konu": V(x["konu"]), "olumsuzluk": yuzde(x["olumsuzluk"]), "etkilenen": x["etkilenen"],
               "rakip": x["rakip"], "kanit": V(x["kanitlar"][0][1]) if x["kanitlar"] else None}
              for x in f["genel"] if x["olumsuz"]][:3]
    notlar = []
    if s and s["dusuk_satici_payi"] is not None and s["dusuk_satici_payi"] >= .25:
        sorunlu = [r["ad"] for r in s["platform"] if r["oran"] >= .15]
        notlar.append(T(f"Düşük puanların {pct(s['dusuk_satici_payi'])}'i ürün değil satıcı/gönderim kaynaklı.",
                        f"{pct(s['dusuk_satici_payi'])} of low ratings come from the seller/delivery, not the product.")
                      + (T(f" Satıcı şikâyeti en çok: {', '.join(sorunlu)}.", f" Most seller complaints: {', '.join(sorunlu)}.")
                         if sorunlu else ""))
    if s and s["gizli_orani"] and s["gizli_orani"] >= .5:
        notlar.append(T("Satıcı şikâyetlerinin çoğu 4–5 yıldızlı yorumlarda: yıldıza değil yorum metnine bakın.",
                        "Most seller complaints are in 4–5 star reviews: read the review text, not just the stars."))
    if ingilizce_mi():
        karneler = [{**u, "segment": V(u["segment"]), "marka": u["marka"],
                     "ovulen": [(V(a), n) for a, n in u["ovulen"]], "sikayet": [(V(a), n) for a, n in u["sikayet"]],
                     "kanit": {V(a): V(m) for a, m in (u["kanit"] or {}).items()},
                     "satici_sorunlari": [(V(a), n) for a, n in u["satici_sorunlari"]]} for u in karneler]
    return cevap({"kategori": k, "goster": V(k), "hazir": True, "yorum": f["yorum"], "dikkat": dikkat,
                  "satici_notlari": notlar, "urunler": karneler})


# ---------------------------------------------------------------- şirket
@app.get("/api/sirket/filtreler")
def api_sirket_filtreler():
    """Filtre çubuğu: her boyutta (diğer seçili filtreler altında) en az MIN_YORUM yorumu olan seçenekler."""
    k = kategori_param()
    _, fd = filtre_param()
    o = veri.filtre_secenekleri(k, **fd)
    if not o:
        return cevap({"var": False})
    return cevap({"var": True, "min": o["min"], "yorum": o["yorum"], "secili": fd,
                  "boyutlar": [{"ad": a, "baslik": baslik, "secenekler": [{"deger": d, "goster": V(d) if a == "seg" else d, "yorum": n}
                                                                          for d, n in o[a]]}
                               for a, baslik in (("seg", T("Segment", "Segment")), ("pl", T("Platform", "Platform")),
                                                 ("marka", T("Marka", "Brand")))]})


@app.get("/api/sirket/meta")
def api_sirket_meta():
    """Sekmeler için: bu pazarda insan etiketiyle F1 ölçüldü mü (yalnızca ölçülen pazarlarda F1 sekmesi görünür)."""
    k = kategori_param()
    return cevap({"f1": veri.dogruluk(k) is not None, "goster": V(k)})


def _para(pb):
    return T("TL", "TRY") if pb == "TRY" else (pb or "")


PARA_ADI = {"GBP": ("İngiliz sterlini", "British pound"), "USD": ("ABD doları", "US dollar"), "EUR": ("Euro", "Euro"),
            "TRY": ("Türk lirası", "Turkish lira")}


def para_adi(pb):
    """Kısaltmanın açık adı (GBP → İngiliz sterlini). TL herkesçe bilindiği için Türkçe arayüzde yazılmaz."""
    if pb in ("TL",) or (pb == "TRY" and not ingilizce_mi()):
        return ""
    ad = PARA_ADI.get(pb)
    return T(*ad) if ad else ""


@app.get("/api/sirket/ozet")
def api_sirket_ozet():
    k = kategori_param()
    F, fd = filtre_param()
    f, s, r = veri.firsat(k, F), veri.satici(k, F), veri.pazar_raporu(k, F)
    if not f:
        return cevap({"hazir": False, "kategori": k, "filtreli": bool(fd)})
    ilk = [x for x in f["genel"] if x["olumsuz"]]
    p = veri.pazar(k)
    taranan = sum(x["Ürün"] for x in p["platformlar"]) if p else None
    platform_sayisi = len(p["platformlar"]) if p else 0
    pb = _para(r["ana_pb"] if r else f["ana_pb"])
    fiyat = sorted(x for v in (r["fiyatlar"].values() if r else []) for x in v)
    ortanca = fiyat[len(fiyat) // 2] if fiyat else None

    # --- yönetici özeti: sayılardan kurallı cümleler (LLM yok)
    ozet = []
    if r and r["lider"] and r["lider_payi"] is not None:
        lider, pay = r["lider"][0], pct(r["lider_payi"])
        if r["lider_payi"] >= .4:
            ozet.append(T(f"Pazar yoğunlaşmış: {lider} talebin {pay}'ini topluyor. Yeni bir marka lideri taklit ederek "
                          "değil, liderin zayıf olduğu noktada farklılaşarak girmeli.",
                          f"The market is concentrated: {lider} takes {pay} of demand. A new brand should enter by "
                          "differentiating where the leader is weak, not by copying it."))
        else:
            ozet.append(T(f"Pazar dağınık: en büyük marka {lider} talebin yalnızca {pay}'ini alıyor "
                          f"({r['marka_sayisi']} marka). Yeni bir marka için alan var.",
                          f"The market is fragmented: the largest brand, {lider}, takes only {pay} of demand "
                          f"({r['marka_sayisi']} brands). There is room for a new brand."))
    m = f["matris"] or []
    if m:
        en_talep = max(m, key=lambda x: x["talep_payi"])
        en_sikayet = max(m, key=lambda x: x["olumsuz_bahis"] or 0)
        cumle = T(f"Talebin {pct(en_talep['talep_payi'])}'i {en_talep['segment']} segmentinde",
                  f"{pct(en_talep['talep_payi'])} of demand is in the {V(en_talep['segment'])} segment")
        if en_sikayet["olumsuz_bahis"]:
            cumle += T(f"; müşteri memnuniyetsizliği en yüksek {en_sikayet['segment']} segmentinde "
                       f"(konu değinmelerinin {pct(en_sikayet['olumsuz_bahis'])}'i olumsuz)",
                       f"; customer dissatisfaction is highest in the {V(en_sikayet['segment'])} segment "
                       f"({pct(en_sikayet['olumsuz_bahis'])} of topic mentions are negative)")
        ozet.append(cumle + ".")
    if ilk:
        x = ilk[0]
        ozet.append(T(f"En büyük fırsat “{x['konu']}”: bu konudan bahsedenlerin {pct(x['olumsuzluk'])}'i memnun değil ve "
                      f"incelenen {x['rakip']} üründen {x['etkilenen']} tanesinde şikâyet var.",
                      f"The biggest opportunity is “{V(x['konu'])}”: {pct(x['olumsuzluk'])} of customers who mention it "
                      f"are dissatisfied, and {x['etkilenen']} of the {x['rakip']} products studied have complaints about it."))
    if s and s["dusuk_satici_payi"] is not None:
        guclu = s["dusuk_satici_payi"] >= .25
        ozet.append(T(f"Düşük puanların {pct(s['dusuk_satici_payi'])}'inde satıcı/gönderim payı var"
                      + (": satış kanalı (güvenilir satıcı, paketleme, iade süreci) ürün kadar önemli." if guclu
                         else "; sorun daha çok ürünün kendisinde."),
                      f"The seller/delivery plays a part in {pct(s['dusuk_satici_payi'])} of low ratings"
                      + (": the sales channel (reliable seller, packaging, returns) matters as much as the product."
                         if guclu else "; the problem is mostly the product itself.")))

    okuma = []
    if s:
        if s["gizli_orani"] is not None and s["gizli_orani"] >= .5:
            okuma.append(T(f"Satıcı şikâyetlerinin {pct(s['gizli_orani'])}'i 4–5★ yorumlarda: platform puanı satıcı "
                           "sorununu göstermiyor.",
                           f"{pct(s['gizli_orani'])} of seller complaints are in 4–5★ reviews: the platform rating "
                           "does not reveal seller problems."))
        if s["sorunlar"]:
            x = s["sorunlar"][0]
            okuma.append(T(f"En büyük hizmet boşluğu: {x['sorun']} ({x['etkilenen']}/{x['rakip']} ilan).",
                           f"Biggest service gap: {V(x['sorun'])} ({x['etkilenen']}/{x['rakip']} listings)."))

    kanal = s and s["dusuk_satici_payi"]
    kutular = [
        {"baslik": T("Pazar talebi", "Market demand"), "deger": f"{tl(r['toplam_talep'])}" if r else "—",
         "alt": T(f"değerlendirme · {r['urun_sayisi']} ürün (ana pazar)", f"ratings · {r['urun_sayisi']} products (main market)")
         if r else ""},
        {"baslik": T("Fiyat aralığı", "Price range"), "deger": f"{tl(fiyat[0])}–{tl(fiyat[-1])} {pb}" if fiyat else "—",
         "alt": ((f"{para_adi(pb)} · " if para_adi(pb) else "")
                 + T(f"orta fiyat {tl(ortanca)} {pb}", f"median price {tl(ortanca)} {pb}")) if ortanca else ""},
        {"baslik": T("Lider marka", "Leading brand"), "deger": r["lider"][0] if r and r["lider"] else "—",
         "alt": T(f"talebin {pct(r['lider_payi'])}'i · ilk 3 marka {pct(r['ilk3_payi'])}",
                  f"{pct(r['lider_payi'])} of demand · top 3 brands {pct(r['ilk3_payi'])}") if r and r["lider"] else ""},
        {"baslik": T("Ortalama puan", "Average rating"),
         "deger": f"{ondalik(r['agirlikli_puan'])} ★" if r and r["agirlikli_puan"] else "—",
         "alt": T("değerlendirme sayısıyla ağırlıklı", "weighted by number of ratings")},
        {"baslik": T("▲ En büyük fırsat", "▲ Biggest opportunity"), "deger": V(ilk[0]["konu"]) if ilk else "—", "ton": "firsat",
         "alt": ilk and T(f"endeks 100 · {ilk[0]['etkilenen']}/{ilk[0]['rakip']} üründe şikâyet",
                          f"index 100 · complaints in {ilk[0]['etkilenen']}/{ilk[0]['rakip']} products")},
        {"baslik": T("Satış kanalı riski", "Sales channel risk"), "deger": pct(kanal) if kanal is not None else "—",
         "ton": "risk" if kanal is not None and kanal >= .25 else None,
         "alt": T("düşük puanlarda satıcı/gönderim payı", "seller/delivery share in low ratings")},
    ]

    harita = None
    gen = [x for x in f["genel"] if x["bahseden"] >= 2]
    if gen:
        siklik = sorted(x["siklik"] for x in gen)
        olumsuzluk = sorted(x["olumsuzluk"] for x in gen)
        esik_x, esik_y = siklik[len(siklik) // 2], olumsuzluk[len(olumsuzluk) // 2]  # bu pazara göre ortanca
        harita = fig(g.firsat_haritasi([{
            "konu": V(x["konu"]), "x": x["siklik"], "y": x["olumsuzluk"], "olumsuz": x["olumsuz"], "endeks": x["endeks"],
            "hover": T(f"<b>{x['konu']}</b><br>Yorumların {pct(x['siklik'])}'i bu konudan bahsediyor<br>Bahsedenlerin "
                       f"{pct(x['olumsuzluk'])}'i memnun değil ({x['olumsuz']}/{x['bahseden']})<br>Fırsat endeksi {x['endeks']}",
                       f"<b>{V(x['konu'])}</b><br>{pct(x['siklik'])} of reviews mention this topic<br>{pct(x['olumsuzluk'])} "
                       f"of them are dissatisfied ({x['olumsuz']}/{x['bahseden']})<br>Opportunity index {x['endeks']}")}
            for x in gen], esik_x, esik_y))
    memnuniyet = None
    if r and r["duygu"]:
        sirali = sorted(r["duygu"].items(), key=lambda kv: (-kv[1]["olumsuz"], -kv[1]["olumlu"]))[:10]
        memnuniyet = fig(g.memnuniyet_haritasi([V(a) for a, _ in sirali], [v["olumsuz"] for _, v in sirali],
                                               [v["olumlu"] for _, v in sirali]))
    gosterge = None
    if r and sum(r["yildiz"]):
        memnun = (r["yildiz"][3] + r["yildiz"][4]) / sum(r["yildiz"])
        gosterge = fig(g.gosterge(round(100 * memnun),
                                  T(f"{sum(r['yildiz'])} incelenen yorumun 4–5★ payı", f"share of 4–5★ in {sum(r['yildiz'])} reviews studied")))
    return cevap({
        "hazir": True, "kategori": k, "goster": V(k), "tanim": V(veri.kategori_tanimi(k)), "gosterge": gosterge,
        "kaynak": T(f"Ajan çalıştırması #{f['calisma_id']} ({f['calisma_tarihi']:%d.%m.%Y %H:%M}) · konu listesi "
                    f"#{f['liste_id']} ({f['prompt']}, {f['model']})",
                    f"Agent run #{f['calisma_id']} ({f['calisma_tarihi']:%Y-%m-%d %H:%M}) · topic list "
                    f"#{f['liste_id']} ({f['prompt']}, {f['model']})"),
        "ozet": ozet, "kutular": kutular, "harita": harita, "memnuniyet": memnuniyet,
        "inceleme": T(f"{f['rakip']} ürün · {f['yorum']} yorum" + (f" · taranan {taranan} ürün içinden" if taranan else ""),
                      f"{f['rakip']} products · {f['yorum']} reviews" + (f" · out of {taranan} scanned" if taranan else "")),
        "firsatlar": [{"konu": V(x["konu"]), "endeks": x["endeks"], "olumsuz": x["olumsuz"], "bahseden": x["bahseden"],
                       "olumsuzluk": yuzde(x["olumsuzluk"]), "etkilenen": x["etkilenen"], "rakip": x["rakip"],
                       "kanitlar": kanitlar(x["kanitlar"][:3])} for x in ilk[:3]],
        "okuma": okuma,
        "yontem": T(f"Her platformda aramanın ilk 30 sonucu tarandı ({platform_sayisi} platform, temizlik sonrası "
                    f"{taranan} ürün). Bu sektördeki tüm ürünler değil, aramada öne çıkanlardır. Yapay zekâ ajanı bunların "
                    f"içinden her fiyat segmentinden, en az 3 platformdan, talebi yüksek ve farklı markalardan "
                    f"{f['rakip']} ürünü derinlemesine incelemek için seçti; her birinin en yeni yorumları (ürün başına en "
                    f"fazla 30) yapay zekâ ile etiketlendi.",
                    f"The first 30 search results were scanned on each platform ({platform_sayisi} platforms, "
                    f"{taranan} products after cleaning). These are not all products in the sector, only the ones that "
                    f"rank high in search. From these, the AI agent chose {f['rakip']} products for in-depth study — "
                    f"from every price segment, at least 3 platforms, high demand and different brands — and the newest "
                    f"reviews of each (at most 30 per product) were labelled by AI.") if taranan else None})


@app.get("/api/sirket/firsat")
def api_sirket_firsat():
    k = kategori_param()
    F, fd = filtre_param()
    f = veri.firsat(k, F)
    if not f:
        return cevap({"hazir": False, "filtreli": bool(fd)})
    gen = f["genel"]
    hover = [T(f"<b>{x['konu']}</b><br>Endeks {x['endeks']} (skor {x['skor']})<br>Sıklık {pct(x['siklik'])} × olumsuzluk "
               f"{pct(x['olumsuzluk'])} × yaygınlık {pct(x['yayginlik'])}<br>{x['olumsuz']}/{x['bahseden']} bahis olumsuz · "
               f"güven {x['guven']}",
               f"<b>{V(x['konu'])}</b><br>Index {x['endeks']} (score {x['skor']})<br>Frequency {pct(x['siklik'])} × negativity "
               f"{pct(x['olumsuzluk'])} × spread {pct(x['yayginlik'])}<br>{x['olumsuz']}/{x['bahseden']} mentions negative · "
               f"confidence {guven(x['guven'])}") for x in gen]
    sonuc = {"hazir": True,
             "endeks": fig(g.firsat_cubuk([V(x["konu"]) for x in gen], [x["endeks"] for x in gen], hover)),
             "tablo": [{T("Konu", "Topic"): V(x["konu"]), T("Endeks", "Index"): x["endeks"], T("Skor", "Score"): x["skor"],
                        T("Sıklık", "Frequency"): pct(x["siklik"]), T("Olumsuzluk", "Negativity"): pct(x["olumsuzluk"]),
                        T("Yaygınlık", "Spread"): f"{x['etkilenen']}/{x['rakip']}",
                        T("Olumsuz/bahis", "Negative/mentions"): f"{x['olumsuz']}/{x['bahseden']}",
                        T("Güven", "Confidence"): guven(x["guven"])} for x in gen],
             "kanitlar": [{"konu": V(x["konu"]), "olumsuz": x["olumsuz"], "kanitlar": kanitlar(x["kanitlar"])}
                          for x in gen if x["olumsuz"]]}
    GUVENLI_YORUM = 10   # bu sayıdan itibaren tam renk
    AZ_VERI = 5          # bunun altında yüzde gösterilmez
    # Segment × konu net memnuniyet (kırmızı = memnun değil → fırsat, yeşil = memnun → rakip güçlü)
    r = veri.pazar_raporu(k, F)
    sira = ["ekonomik", "orta", "premium"]
    segs = sorted((r or {}).get("segment_duygu", {}), key=lambda s: (sira.index(s) if s in sira else 9, s))
    konular = [x["konu"] for x in gen if any(r["segment_duygu"][s].get(x["konu"]) for s in segs)] if segs else []
    if segs and konular:
        net, metin, hv, tablo_ = [], [], [], []
        for kn in konular:
            satir_n, satir_m, satir_h, satir_t = [], [], [], {T("Konu", "Topic"): V(kn)}
            for s in segs:
                c = r["segment_duygu"][s].get(kn) or {"olumlu": 0, "olumsuz": 0}
                toplam = c["olumlu"] + c["olumsuz"]
                deger = (c["olumlu"] - c["olumsuz"]) / toplam if toplam else None
                # Renk gücü yorum sayısına bağlı: 10+ yorumda tam renk, 1–2 yorumda soluk (2 yorumdan
                # "%100 memnun" çıkıp güçlü görünmesin — kullanıcı geri bildirimi 2026-12-01).
                # 5'ten az yorumda yüzde YAZILMAZ ve renk verilmez (nötr): 1–4 yorumdan çıkan "%100" yanıltıcı
                # (kullanıcı: "belirsiz %100'den memnun değilim", 2026-12-08). Yalnızca sayılar + "az veri" yazar.
                if deger is not None and toplam < AZ_VERI:
                    satir_n.append(0)
                    satir_m.append(T(f"{c['olumlu']} memnun · {c['olumsuz']} değil", f"{c['olumlu']} satisfied · {c['olumsuz']} not")
                                   + f"<br><span style='font-size:11px;color:#8a94a6'>{T('az veri', 'too few reviews')}</span>")
                else:
                    satir_n.append(None if deger is None else deger * min(1, toplam / GUVENLI_YORUM))
                    isaret = '+' if deger and deger > 0 else '−' if deger and deger < 0 else ''
                    satir_m.append("" if deger is None else
                                   isaret + T(f"%{abs(deger) * 100:.0f}", f"{abs(deger) * 100:.0f}%")
                                   + f"<br><span style='font-size:11px'>{toplam} {T('yorum', 'reviews')}</span>")
                satir_h.append(T(f"<b>{kn}</b> · {s}<br>memnun {c['olumlu']} · memnun değil {c['olumsuz']}",
                                 f"<b>{V(kn)}</b> · {V(s)}<br>satisfied {c['olumlu']} · dissatisfied {c['olumsuz']}")
                               if toplam else T(f"<b>{kn}</b> · {s}<br>değinme yok", f"<b>{V(kn)}</b> · {V(s)}<br>no mentions"))
                satir_t[V(s)] = T(f"{c['olumlu']} memnun / {c['olumsuz']} değil",
                                  f"{c['olumlu']} satisfied / {c['olumsuz']} not") if toplam else "—"
            net.append(satir_n); metin.append(satir_m); hv.append(satir_h); tablo_.append(satir_t)
        isi = g.memnuniyet_isi([V(x) for x in konular], [V(x) for x in segs], net, metin, hv)
        isi.update_traces(customdata=[[f"seg:{s_}" for s_ in segs] for _ in konular])
        sonuc["isi"] = fig(isi)
        sonuc["isi_tablo"] = tablo_
    return cevap(sonuc)


PLATFORM_SUTUN = {"Platform": "Platform", "Ürün": "Products", "Para birimi": "Currency", "En düşük": "Lowest",
                  "Orta fiyat": "Median price", "En yüksek": "Highest", "Elenen": "Removed", "Birleşen varyant": "Merged variants",
                  "Kontrol edilmemiş": "Unchecked"}


@app.get("/api/sirket/pazar")
def api_sirket_pazar():
    k = kategori_param()
    F, fd = filtre_param()
    p, f = veri.pazar(k), veri.firsat(k, F)
    if not p or (fd and not f):
        return cevap({"hazir": False, "filtreli": bool(fd)})
    sonuc = {"hazir": True, "platformlar": tablo_cevir(
        [{("Orta fiyat" if a == "Ortanca" else a): (tl(v) if a in ("En düşük", "Ortanca", "En yüksek") else v)
          for a, v in r.items()} for r in p["platformlar"] if not fd.get("pl") or r["Platform"] == fd["pl"]], PLATFORM_SUTUN)}
    if f and f["matris"]:
        m, pb = f["matris"], f["ana_pb"]
        hover = [T(f"<b>{x['segment']}</b><br>Talep payı {pct(x['talep_payi'])} ({tl(x['talep'])} değerlendirme)<br>"
                   f"{tl(x['fiyat'][0])}–{tl(x['fiyat'][1])} {pb} · {x['urun']} ürün<br>Lider {x['lider']} "
                   f"{pct(x['lider_payi'])}",
                   f"<b>{V(x['segment'])}</b><br>Demand share {pct(x['talep_payi'])} ({tl(x['talep'])} ratings)<br>"
                   f"{tl(x['fiyat'][0])}–{tl(x['fiyat'][1])} {pb} · {x['urun']} products<br>Leader {x['lider']} "
                   f"{pct(x['lider_payi'])}") for x in m]
        sonuc["para_birimi"] = f"{_para(pb)}, {para_adi(pb)}" if para_adi(pb) else _para(pb)
        sonuc["segment"] = fig(g.halka_pay([V(x["segment"]) for x in m], [x["talep"] for x in m],
                                           [g.SEGMENT_RENK.get(x["segment"], g.MAVI) for x in m],
                                           tl(sum(x["talep"] for x in m)), T("değerlendirme", "ratings"), hover,
                                           [f"seg:{x['segment']}" for x in m]))
        sonuc["matris"] = [{"Segment": V(x["segment"]), f"{T('Fiyat', 'Price')} ({pb})": f"{tl(x['fiyat'][0])}–{tl(x['fiyat'][1])}",
                            T("Ürün", "Products"): x["urun"], T("Talep", "Demand"): tl(x["talep"]),
                            T("Talep payı", "Demand share"): pct(x["talep_payi"]),
                            T("Puan", "Rating"): x["puan"], T("Marka", "Brands"): x["marka_sayisi"],
                            T("Lider", "Leader"): f"{x['lider']} {pct(x['lider_payi'])}",
                            T("Olumsuz bahis", "Negative mentions"): pct(x["olumsuz_bahis"])}
                           for x in m]
    r = veri.pazar_raporu(k, F)
    if fd and r:  # filtre varsa marka payı filtrelenmiş taramadan (yoksa her platformun ilk 5 markası)
        p = {**p, "markalar": r["marka_talep"][:8]}
    if r and r["konum"]:
        pb_ = _para(r["ana_pb"])
        kn = r["konum"]
        ort_f = sorted(x["fiyat"] for x in kn)[len(kn) // 2]
        ort_p = sum(x["puan"] for x in kn) / len(kn)
        sonuc["fiyat"] = fig(g.konumlandirma([{
            **x, "segment_ham": x["segment"], "segment": V(x["segment"]),
            "hover": f"<b>{(x['marka'] or '')}</b> · {x['platform']}<br>{x['ad'][:70]}<br>{tl(x['fiyat'])} {pb_} · "
                     f"{ondalik(x['puan'], 1)}★ · {tl(x['talep'])} {T('değerlendirme', 'ratings')}"} for x in kn],
            pb_ + (f" · {para_adi(r['ana_pb'])}" if para_adi(r["ana_pb"]) else ""), ort_f, ort_p))
        sonuc["fiyat_tablo"] = [{"Platform": pl, T("Ürün", "Products"): len(v), T("En düşük", "Lowest"): tl(v[0]),
                                 T("Orta fiyat", "Median price"): tl(v[len(v) // 2]), T("En yüksek", "Highest"): tl(v[-1])}
                                for pl, v in r["fiyatlar"].items()]
    if r and sum(r["yildiz"]):
        sonuc["yildiz"] = fig(g.puan_cubuklari(r["yildiz"]))
        sonuc["yildiz_tablo"] = [{T("Yıldız", "Stars"): f"{i + 1}★", T("Yorum", "Reviews"): n} for i, n in enumerate(r["yildiz"])]
    if p["markalar"]:
        ad, talep = zip(*p["markalar"])
        toplam = sum(talep) or 1
        sonuc["markalar"] = fig(g.marka_agaci(list(ad), list(talep),
                                              [f"<b>{a}</b><br>{tl(t)} {T('değerlendirme', 'ratings')} · {pct(t / toplam)}"
                                               for a, t in p["markalar"]], [f"marka:{a}" for a in ad]))
        sonuc["marka_tablo"] = [{T("Marka", "Brand"): a, T("Talep", "Demand"): tl(t)} for a, t in p["markalar"]]
    return cevap(sonuc)


@app.get("/api/sirket/satici")
def api_sirket_satici():
    k = kategori_param()
    F, fd = filtre_param()
    s = veri.satici(k, F)
    if not s:
        return cevap({"hazir": False, "filtreli": bool(fd)})
    sonuc = {"hazir": True, "kutular": [
        {"baslik": T("Satıcıdan/gönderimden söz eden", "Mention the seller/delivery"), "deger": pct(s["degindi"] / s["n"]),
         "alt": T(f"olumlu {s['duygu'].get('olumlu', 0)} · olumsuz {s['duygu'].get('olumsuz', 0)}",
                  f"positive {s['duygu'].get('olumlu', 0)} · negative {s['duygu'].get('olumsuz', 0)}")},
        {"baslik": T("Düşük puanlarda satıcı payı", "Seller share in low ratings"), "deger": pct(s["dusuk_satici_payi"]),
         "alt": T(f"≤3★ {s['dusuk_n']} yorum", f"≤3★ {s['dusuk_n']} reviews")},
        {"baslik": T("Yıldıza yansımayan şikâyet", "Complaints hidden in high stars"), "deger": pct(s["gizli_orani"]),
         "alt": T(f"{s['satici_sikayetli']} satıcı şikâyetinin {s['gizli']}'i 4–5★",
                  f"{s['gizli']} of {s['satici_sikayetli']} seller complaints are 4–5★")},
        {"baslik": T("Açık puan yönlendirme", "Openly inflated ratings"), "deger": str(len(s["yonlendirme"])),
         "alt": T("“öne çıksın diye 5 yıldız”", "“5 stars so this gets seen”")}]}
    if s["sorunlar"]:
        so = s["sorunlar"]
        sonuc["sorunlar"] = fig(g.bosluk_cubuk(
            [V(x["sorun"]) for x in so], [x["endeks"] for x in so],
            [T(f"{x['yorum']} yorum · {x['etkilenen']}/{x['rakip']} ilan", f"{x['yorum']} review{'' if x['yorum'] == 1 else 's'} · {x['etkilenen']}/{x['rakip']} listings")
             for x in so],
            [T(f"<b>{x['sorun']}</b><br>Endeks {x['endeks']}<br>{x['yorum']} yorumda şikâyet · {x['etkilenen']}/{x['rakip']} "
               f"rakip ilanda görüldü<br>güven {x['guven']}",
               f"<b>{V(x['sorun'])}</b><br>Index {x['endeks']}<br>complaint in {x['yorum']} reviews · seen in "
               f"{x['etkilenen']}/{x['rakip']} competitor listings<br>confidence {guven(x['guven'])}") for x in so]))
        sonuc["sorun_tablo"] = [{T("Sorun", "Problem"): V(x["sorun"]), T("Endeks", "Index"): x["endeks"],
                                 T("Yorum", "Reviews"): x["yorum"], T("İlan", "Listings"): f"{x['etkilenen']}/{x['rakip']}",
                                 T("Güven", "Confidence"): guven(x["guven"]),
                                 T("Kanıt", "Evidence"): " | ".join(V(kn) for _, kn in x["kanitlar"])} for x in so]
    # Hizmet dengesi: aynı temada övgü ve şikâyet yan yana (sabit sınıflar analiz/satici.py'den)
    sikayet_say = {x["sorun"]: x["yorum"] for x in s["sorunlar"]}
    ovgu_say = dict(s["olumlular"])
    temalar = [(T(ad, en), sum(ovgu_say.get(o, 0) for o in ov), sum(sikayet_say.get(o, 0) for o in sk))
               for ad, en, ov, sk, _ in HIZMET_TEMALARI]
    temalar = sorted((t for t in temalar if t[1] or t[2]), key=lambda t: (t[1] - t[2], -t[2]))
    if temalar:
        if len(temalar) >= 3:  # radar en az 3 eksenle anlamlı; daha azında karşılıklı çubuk
            sira_ = [t for ad, en, *_ in HIZMET_TEMALARI for t in temalar if t[0] == T(ad, en)]
            sonuc["denge"] = fig(g.hizmet_radar([t[0] for t in sira_], [t[1] for t in sira_], [t[2] for t in sira_]))
        else:
            sonuc["denge"] = fig(g.hizmet_dengesi([t[0] for t in temalar], [t[1] for t in temalar], [t[2] for t in temalar]))
        sonuc["denge_tablo"] = [{T("Tema", "Theme"): t[0], T("Övgü (yorum)", "Praise (reviews)"): t[1],
                                 T("Şikâyet (yorum)", "Complaint (reviews)"): t[2]} for t in temalar]
    # Platform ve segment kırılımı: %100 yığılmış (sorunlu / sorunsuz söz / söz yok)
    sira = {"ekonomik": 0, "orta": 1, "premium": 2}
    satirlar = [("Platform", r) for r in s["platform"]] + \
               [("Segment", r) for r in sorted(s["segment"], key=lambda r: (sira.get(r["ad"], 9), r["ad"]))]
    satirlar = [(gr, r) for gr, r in satirlar if r["n"]]
    yigin = g.yigin_yuzde(
        [gr for gr, _ in satirlar], [V(r["ad"]) for _, r in satirlar],
        [r["olumsuz"] / r["n"] for _, r in satirlar], [(r["degindi"] - r["olumsuz"]) / r["n"] for _, r in satirlar],
        [(r["n"] - r["degindi"]) / r["n"] for _, r in satirlar])
    yigin.update_traces(customdata=[("pl:" if gr == "Platform" else "seg:") + r["ad"] for gr, r in satirlar])
    sonuc["platform"] = fig(yigin)
    sonuc["platform_tablo"] = [{T("Kırılım", "Breakdown"): gr, T("Ad", "Name"): V(r["ad"]), T("Yorum", "Reviews"): r["n"],
                                T("Söz eden", "Mentioned"): r["degindi"], T("Sorunlu", "With problem"): r["olumsuz"],
                                T("Oran", "Rate"): pct(r["oran"]),
                                T("En sık", "Most common"): ", ".join(f"{V(a)} ({n})" for a, n in r["en_cok"])}
                               for gr, r in satirlar]
    if s["dusuk_n"]:
        dk = s["dusuk_kaynak"]
        parca = [(ad, dk.get(a, 0), g.KAYNAK_RENK[a]) for ad, a in (
            (T("Ürün", "Product"), "ürün"), (T("Satıcı / gönderim", "Seller / delivery"), "satıcı/gönderim"),
            (T("İkisi birden", "Both"), "ikisi"), (T("Belirgin sebep yok", "No clear cause"), "yok"))]
        parca = [x for x in parca if x[1]]
        sonuc["kaynak"] = fig(g.halka_pay([x[0] for x in parca], [x[1] for x in parca], [x[2] for x in parca],
                                          str(s["dusuk_n"]), T("≤3★ yorum", "≤3★ reviews")))
        if s["puan_satici"]:
            sonuc["puan_notu"] = T(f"Yalnızca satıcı/gönderim yüzünden memnuniyetsiz yorumların ortalaması "
                                   f"{ondalik(s['puan_satici'])}★ · tüm yorumlar {ondalik(s['puan_tum'])}★ · bu yorumlar olmasa "
                                   f"{ondalik(s['puan_satici_haric'])}★",
                                   f"Reviews dissatisfied only because of the seller/delivery average "
                                   f"{ondalik(s['puan_satici'])}★ · all reviews {ondalik(s['puan_tum'])}★ · without them "
                                   f"{ondalik(s['puan_satici_haric'])}★")
    sonuc["ilanlar"] = [{T("İlan", "Listing"): ilan_adi(r["ad"]), T("Sorunlu yorum", "Reviews with problem"): f"{r['olumsuz']}/{r['n']}",
                         T("Oran", "Rate"): pct(r["oran"]), T("Sorunlar", "Problems"): ", ".join(V(a) for a, _ in r["en_cok"])}
                        for r in s["ilan"]]
    sonuc["yonlendirme"] = [{"puan": p, "metin": V(m[:300]), "ilan": ilan_adi(i)} for p, m, i in s["yonlendirme"]]
    return cevap(sonuc)


HIZMET_TEMALARI = [  # (tema, İngilizcesi, övgü sınıfları, şikâyet sınıfları, renk) — analiz/satici.py SORUNLAR / OLUMLULAR
    ("Gönderim hızı", "Delivery speed", ["hızlı gönderim"], ["geç gönderim veya teslimat"], g.TURUNCU),
    ("Paketleme", "Packaging", ["özenli paketleme"], ["özensiz paketleme"], g.SARI),
    ("İletişim ve ilgi", "Communication", ["iyi iletişim ve ilgi"], ["ilgisizlik ve iletişim"], g.PEMBE),
    ("İlana uygun ürün", "Item as described", ["ilanla birebir ürün"], ["yanlış veya eksik ürün", "ilanla uyumsuz ürün"], g.MAVI),
    ("Sorun çözme / iade", "Problem solving / returns", ["sorun çözme"], ["iade, değişim, garanti sorunu"], g.MOR),
    ("Ürünün geliş durumu", "Condition on arrival", [],
     ["hasarlı veya kusurlu gönderim", "kullanılmış veya açılmış ürün", "sahte ürün şüphesi"], g.ERIK),
    ("Hediye / not", "Gift / note", ["hediye veya not"], [], g.CAMGOBEGI),
]
# Hizmet boşlukları grafiğinde her sorun kendi temasının rengini alır (gönderim = turuncu, paketleme = sarı …)
TEMA_RENGI = {sorun: renk for _, _, _, sorunlar, renk in HIZMET_TEMALARI for sorun in sorunlar}


@app.get("/api/sirket/dogruluk")
def api_sirket_dogruluk():
    k = kategori_param()
    d = veri.dogruluk(k)
    if not d:
        return cevap({"hazir": False})
    t, r = d["tum"], d["rastgele"]
    satirlar = [(T("Konu tespiti (mikro)", "Topic detection (micro)"), t["konu_mikro"]),
                (T("Konu + duygu (ABSA)", "Topic + sentiment (ABSA)"), t["cift_mikro"]),
                (T("Olumsuz konu", "Negative topic"), t["olumsuz"]), (T("Şikâyet var mı", "Has a complaint"), t["sikayet"]),
                (T("Ürünle ilgili", "About the product"), t["ilgili"]["f1"]),
                (T("Puan–metin çelişkisi", "Rating–text mismatch"), t["celiski"]["f1"])]
    for ad, en, a in (("Satıcı şikâyeti (Adım 5)", "Seller complaint (step 5)", "adim5"),
                      ("Satıcı şikâyeti (satıcı taraması)", "Seller complaint (seller scan)", "tarama"),
                      ("Hizmet şikâyeti (tarama)", "Service complaint (scan)", "hizmet_tarama")):
        if t["satici"].get(a):
            satirlar.append((T(ad, en), t["satici"][a]["f1"]))
    konular = sorted(((ad, v) for ad, v in t["konular"].items() if v[3] > 0), key=lambda x: -x[1][2])
    return cevap({
        "hazir": True,
        "kaynak": T(f"{t['n']} yorum, insanın kör etiketleri · konu listesi #{d['liste_id']} · yalnızca rastgele katman "
                    f"({r['n']} yorum): konu F1 {ondalik(r['konu_mikro'][2])}, olumsuz F1 {ondalik(r['olumsuz'][2])}",
                    f"{t['n']} reviews, blind human labels · topic list #{d['liste_id']} · random stratum only "
                    f"({r['n']} reviews): topic F1 {ondalik(r['konu_mikro'][2])}, negative F1 {ondalik(r['olumsuz'][2])}"),
        "kutular": [{"baslik": T("Şikâyet var mı", "Has a complaint"), "deger": ondalik(t["sikayet"][2]),
                     "alt": T(f"F1 · kesinlik {ondalik(t['sikayet'][0])}", f"F1 · precision {ondalik(t['sikayet'][0])}")},
                    {"baslik": T("Konu tespiti", "Topic detection"), "deger": ondalik(t["konu_mikro"][2]),
                     "alt": T(f"mikro F1 · makro {ondalik(t['konu_makro'])}", f"micro F1 · macro {ondalik(t['konu_makro'])}")},
                    {"baslik": T("Olumsuz konu", "Negative topic"), "deger": ondalik(t["olumsuz"][2]),
                     "alt": T("F1 · fırsat skorunun girdisi", "F1 · input of the opportunity score")},
                    {"baslik": T("Duygu doğruluğu", "Sentiment accuracy"), "deger": pct(t["duygu_dogruluk"]),
                     "alt": T(f"{t['duygu_ortak']} ortak konuda", f"on {t['duygu_ortak']} shared topics")}],
        "olcutler": [{T("Ölçüt", "Metric"): a, T("Kesinlik", "Precision"): ondalik(p),
                      T("Duyarlılık", "Recall"): ondalik(rr), "F1": ondalik(f1)} for a, (p, rr, f1) in satirlar],
        "konu": fig(g.yatay_cubuk([V(a) for a, _ in konular], [v[2] for _, v in konular],
                                  [T(f"<b>{a}</b><br>F1 {ondalik(v[2])} · kesinlik {ondalik(v[0])} · duyarlılık {ondalik(v[1])}"
                                     f"<br>insanın işaretlediği {v[3]} yorum",
                                     f"<b>{V(a)}</b><br>F1 {ondalik(v[2])} · precision {ondalik(v[0])} · recall {ondalik(v[1])}"
                                     f"<br>{v[3]} reviews marked by the human") for a, v in konular],
                                  "F1", bicim="{:.2f}", aralik=[0, 1.1])),
        "konu_tablo": [{T("Konu", "Topic"): V(a), T("Kesinlik", "Precision"): ondalik(v[0]),
                        T("Duyarlılık", "Recall"): ondalik(v[1]), "F1": ondalik(v[2]), T("Destek", "Support"): v[3]}
                       for a, v in konular]})


KAPSAM_SUTUN = {"Platform": "Platform", "Segment": "Segment", "Ürün": "Product", "Karar": "Decision",
                "Gerekçe": "Reason", "Kanıt": "Evidence"}


@app.get("/api/sirket/kapsam")
def api_sirket_kapsam():
    k = kategori_param()
    r = veri.kapsam_raporu(k)
    if not r:
        return cevap({"hazir": False})
    sayim = r["temizleme_sayim"]
    secilen = len(r["dogrulama"])
    disinda = sum(x["Karar"].startswith("dışında") for x in r["dogrulama"])
    belirsiz = sum(x["Karar"] == "belirsiz" for x in r["dogrulama"])
    eski = bool(r["dogrulama"]) and all(x["Karar"] == "denetlenmedi" for x in r["dogrulama"])
    return cevap({"hazir": True, "tanim": V(r["tanim"]), "eski": eski,
                  "temizleme": tablo_cevir(r["temizleme"], KAPSAM_SUTUN, ("Segment", "Karar", "Gerekçe")),
                  "dogrulama": tablo_cevir(r["dogrulama"], KAPSAM_SUTUN, ("Segment", "Karar", "Gerekçe")),
                  "kutular": [
                      {"baslik": T("Taranan ürün (temizleme)", "Scanned products (cleaning)"), "deger": str(len(r["temizleme"])),
                       "alt": T(f"uygun {sayim.get('uygun', 0)} · belirsiz {sayim.get('belirsiz', 0)} · "
                                f"dışında {sayim.get('dışında', 0)}",
                                f"in scope {sayim.get('uygun', 0)} · unclear {sayim.get('belirsiz', 0)} · "
                                f"out of scope {sayim.get('dışında', 0)}")},
                      {"baslik": T("İncelenen ürün (yorumlarla denetlendi)", "Studied products (checked with reviews)"),
                       "deger": str(secilen),
                       "alt": (T(f"ajan çalıştırması #{r['calisma_id']}", f"agent run #{r['calisma_id']}") if r["calisma_id"]
                               else T("henüz seçim yok", "no selection yet"))},
                      {"baslik": T("Yorum kanıtıyla kapsam dışı", "Out of scope by review evidence"), "deger": str(disinda),
                       "alt": T("analizden çıkarıldı", "removed from the analysis")},
                      {"baslik": T("Kapsamı belirsiz kalan", "Scope still unclear"), "deger": str(belirsiz),
                       "alt": T("ne adda ne yorumlarda bilgi var", "no information in the title or the reviews")}]})


@app.get("/api/karsilastirma")
def api_karsilastirma():
    satirlar, pay = [], []
    for kat in veri.kategoriler():
        k = kat["ad"]
        f, s = veri.firsat(k), veri.satici(k)
        if not f:
            continue
        ilk = [x for x in f["genel"] if x["olumsuz"]]
        p = veri.pazar(k)
        satirlar.append({T("Kategori", "Category"): V(k),
                         T("Taranan ürün", "Scanned products"): sum(r["Ürün"] for r in p["platformlar"]) if p else "—",
                         T("İncelenen ürün", "Studied products"): f["rakip"], T("Yorum", "Reviews"): f["yorum"],
                         T("En büyük fırsat", "Biggest opportunity"): V(ilk[0]["konu"]) if ilk else "—",
                         T("İkinci", "Second"): f"{V(ilk[1]['konu'])} ({ilk[1]['endeks']})" if len(ilk) > 1 else "—",
                         T("En büyük hizmet boşluğu", "Biggest service gap"):
                             V(s["sorunlar"][0]["sorun"]) if s and s["sorunlar"] else "—",
                         T("Düşük puanlarda satıcı payı", "Seller share in low ratings"):
                             "—" if not s or s["dusuk_satici_payi"] is None else pct(s["dusuk_satici_payi"])})
        if s and s["dusuk_satici_payi"] is not None:
            pay.append((V(k), s["dusuk_satici_payi"], s["dusuk_n"]))
    pay.sort(key=lambda x: -x[1])
    return cevap({"tablo": satirlar, "grafik": fig(g.yatay_cubuk(
        [k for k, _, _ in pay], [p for _, p, _ in pay],
        [T(f"<b>{k}</b><br>≤3★ {n} yorumun {pct(p)}'inde satıcı/gönderim payı",
           f"<b>{k}</b><br>seller/delivery share in {pct(p)} of {n} ≤3★ reviews") for k, p, n in pay],
        T("Düşük puanlarda satıcı payı", "Seller share in low ratings"), bicim="{:.0%}", etiketli=len(pay))) if pay else None})


# ---------------------------------------------------------------- Genel bakış (şirket ana sayfası), 2026-12-12
import time as _zaman
_GENEL_ONBELLEK = {}


def guclu_firsat(x):
    """Genel bakıştaki "Güçlü fırsat" kuralı (rozet ve KPI aynı): bahsedenlerin en az %30'u memnun değil, en az 5 şikâyet
    ve sorun incelenen rakiplerin en az üçte birinde görülüyor."""
    return x["olumsuzluk"] >= .3 and x["olumsuz"] >= 5 and x["etkilenen"] * 3 >= x["rakip"]


def _genel_hesapla(pl):
    F = veri.filtre_yap(pl=pl) if pl else None
    pazarlar, firsatlar = [], []
    for kat in veri.kategoriler():
        k = kat["ad"]
        f = veri.firsat(k, F)
        if not f:
            continue
        s, r = veri.satici(k, F), veri.pazar_raporu(k, F)
        ilk = [x for x in f["genel"] if x["olumsuz"]]
        yildiz = (r or {}).get("yildiz") or [0] * 5
        duygu = (r or {}).get("duygu") or {}
        pazarlar.append({"ad": k, "goster": V(k), "son_tarama": kat["son_tarama"], "yorum": f["yorum"], "urun": f["rakip"],
                         "talep": r and r["toplam_talep"], "marka": r and r["marka_sayisi"], "lider": r and r["lider"],
                         "lider_payi": r and r["lider_payi"], "kanal": s and s["dusuk_satici_payi"],
                         "memnun": (yildiz[3] + yildiz[4]) / sum(yildiz) if sum(yildiz) else None, "yildiz_n": sum(yildiz),
                         "guclu": sum(1 for x in ilk if guclu_firsat(x)),
                         "ilk": ilk[0] if ilk else None})
        for x in ilk[:2]:
            d = duygu.get(x["konu"], {})
            firsatlar.append({"pazar": k, "pazar_goster": V(k), "konu": V(x["konu"]), "skor": x["skor"],
                              "endeks": x["endeks"], "olumsuzluk": x["olumsuzluk"], "etkilenen": x["etkilenen"],
                              "rakip": x["rakip"], "olumsuz": x["olumsuz"], "bahseden": x["bahseden"],
                              "memnun_say": d.get("olumlu", 0), "memnun_degil_say": d.get("olumsuz", 0),
                              "guclu": guclu_firsat(x)})
    return pazarlar, firsatlar


@app.get("/api/genel")
def api_genel():
    """Şirket ana sayfası (Genel bakış): tüm analiz edilmiş pazarların özeti. ?pl= platform süzgeci, ?tema=acik."""
    pl = " ".join((request.args.get("pl") or "").split())[:40] or None
    koyu = request.args.get("tema") != "acik"
    anahtar = (pl, ingilizce_mi())
    if anahtar not in _GENEL_ONBELLEK or _zaman.time() - _GENEL_ONBELLEK[anahtar][0] > 60:
        _GENEL_ONBELLEK[anahtar] = (_zaman.time(), _genel_hesapla(pl))
    pazarlar, firsatlar = _GENEL_ONBELLEK[anahtar][1]
    if not pazarlar:
        return cevap({"var": False, "isler": veri.aktif_isler()})
    firsatlar = sorted(firsatlar, key=lambda x: -x["skor"])[:8]
    toplam_yorum = sum(p["yorum"] for p in pazarlar)
    yildiz_n = sum(p["yildiz_n"] for p in pazarlar)
    memnun = sum((p["memnun"] or 0) * p["yildiz_n"] for p in pazarlar) / yildiz_n if yildiz_n else None
    ust = [p for p in pazarlar if p["ilk"]]
    ort_olumsuz = sum(p["ilk"]["olumsuzluk"] for p in ust) / len(ust) if ust else None
    mini = lambda alan: [{"ad": p["goster"], "deger": p[alan] or 0} for p in pazarlar]  # noqa: E731
    kpi = [
        {"anahtar": "firsat", "baslik": T("Güçlü fırsat", "Strong opportunities"), "deger": sum(p["guclu"] for p in pazarlar),
         "bicim": "sayi", "alt": T(f"{len(pazarlar)} pazarda · ≥%30 memnuniyetsizlik, ≥5 şikâyet",
                                    f"across {len(pazarlar)} markets · ≥30% dissatisfied, ≥5 complaints"),
         "mini": mini("guclu")},
        {"anahtar": "olumsuz", "baslik": T("En büyük fırsatlarda memnuniyetsizlik", "Dissatisfaction in top opportunities"),
         "deger": round(100 * ort_olumsuz) if ort_olumsuz is not None else None, "bicim": "yuzde",
         "alt": T("her pazarın 1 numaralı fırsatı, ortalama", "each market's #1 opportunity, average"),
         "mini": [{"ad": p["goster"], "deger": round(100 * p["ilk"]["olumsuzluk"])} for p in ust]},
        {"anahtar": "memnun", "baslik": T("Memnun müşteri", "Satisfied customers"),
         "deger": round(100 * memnun) if memnun is not None else None, "bicim": "yuzde",
         "alt": T(f"{yildiz_n} yorumda 4–5★ payı", f"share of 4–5★ in {yildiz_n} reviews"),
         "mini": [{"ad": p["goster"], "deger": round(100 * (p["memnun"] or 0))} for p in pazarlar]},
        {"anahtar": "pazar", "baslik": T("Analiz edilen pazar", "Markets analysed"), "deger": len(pazarlar), "bicim": "sayi",
         "alt": T(f"{sum(p['urun'] for p in pazarlar)} ürün · {toplam_yorum} yorum", f"{sum(p['urun'] for p in pazarlar)} products · {toplam_yorum} reviews"),
         "mini": mini("yorum")},
    ]
    liste = [{**x, "olumsuzluk": round(100 * x["olumsuzluk"]),
              "karar": T("Güçlü fırsat", "Strong opportunity") if x["guclu"] else T("İzle", "Watch"),
              "ozet": T(f"Bahsedenlerin %{round(100 * x['olumsuzluk'])}'i memnun değil; sorun {x['etkilenen']}/{x['rakip']} rakipte tekrarlanıyor.",
                        f"{round(100 * x['olumsuzluk'])}% of those who mention it are dissatisfied; the problem recurs in "
                        f"{x['etkilenen']}/{x['rakip']} competitors.")} for x in firsatlar]
    # Pazar konum haritası
    nokta = [p for p in pazarlar if p["talep"] and p["marka"] is not None]
    harita = None
    if nokta:
        harita = fig(g.pazar_konum_haritasi([{
            "ad": p["goster"], "talep": p["talep"], "marka": p["marka"], "yorum": p["yorum"],
            "guc": p["ilk"]["olumsuzluk"] if p["ilk"] else 0, "anahtar": p["ad"],
            "hover": T(f"<b>{p['goster']}</b><br>{tl(p['talep'])} değerlendirme · {p['marka']} marka<br>"
                       f"En büyük fırsat: {V(p['ilk']['konu']) if p['ilk'] else '—'}",
                       f"<b>{p['goster']}</b><br>{tl(p['talep'])} ratings · {p['marka']} brands<br>"
                       f"Top opportunity: {V(p['ilk']['konu']) if p['ilk'] else '—'}")} for p in nokta], koyu))
    en_talep = max(nokta, key=lambda p: p["talep"]) if nokta else None
    en_dagnik = max(nokta, key=lambda p: p["marka"]) if nokta else None
    harita_baslik = (T(f"En büyük talep {en_talep['goster']} pazarında; rekabet en dağınık {en_dagnik['goster']} pazarında",
                       f"Demand is largest in {en_talep['goster']}; competition is most fragmented in {en_dagnik['goster']}")
                     if en_talep else "")
    # Analist notu (kurallı, verilerden; LLM yok)
    not_ = []
    if firsatlar:
        x = firsatlar[0]
        not_.append({"metin": T(f"Bugünün en güçlü fırsatı {x['pazar_goster']} pazarında: “{x['konu']}” konusundan bahseden "
                                f"müşterilerin %{round(100 * x['olumsuzluk'])}'i memnun değil ve sorun incelenen {x['rakip']} "
                                f"rakibin {x['etkilenen']}'inde tekrarlanıyor.",
                                f"Today's strongest opportunity is in {x['pazar_goster']}: {round(100 * x['olumsuzluk'])}% of "
                                f"customers who mention “{x['konu']}” are dissatisfied, and the problem recurs in "
                                f"{x['etkilenen']} of the {x['rakip']} competitors studied."),
                     "pazar": x["pazar"], "sekme": "firsat"})
    riskli = max((p for p in pazarlar if p["kanal"] is not None), key=lambda p: p["kanal"], default=None)
    if riskli and riskli["kanal"] >= .25:
        not_.append({"metin": T(f"Satış kanalı en riskli pazar {riskli['goster']}: düşük puanların %{round(100 * riskli['kanal'])}'i "
                                f"üründen değil satıcı ve gönderimden geliyor. Güvenilir kanal burada tek başına bir avantaj.",
                                f"The riskiest sales channel is {riskli['goster']}: {round(100 * riskli['kanal'])}% of low ratings "
                                f"come from the seller and delivery, not the product. A reliable channel is an advantage on its own."),
                     "pazar": riskli["ad"], "sekme": "satici"})
    yogun = max((p for p in pazarlar if p["lider_payi"] is not None), key=lambda p: p["lider_payi"], default=None)
    if yogun and yogun["lider_payi"] >= .5:
        not_.append({"metin": T(f"{yogun['goster']} pazarında {yogun['lider'][0]} talebin %{round(100 * yogun['lider_payi'])}'ini "
                                f"tutuyor. Liderle aynı ürünü değil, liderin zayıf kaldığı konuyu hedefleyin.",
                                f"In {yogun['goster']}, {yogun['lider'][0]} holds {round(100 * yogun['lider_payi'])}% of demand. "
                                f"Target the leader's weak spot rather than copying its product."),
                     "pazar": yogun["ad"], "sekme": "pazar"})
    memnun_p = max((p for p in pazarlar if p["memnun"] is not None), key=lambda p: p["memnun"], default=None)
    if memnun_p:
        not_.append({"metin": T(f"En memnun müşteriler {memnun_p['goster']} pazarında (%{round(100 * memnun_p['memnun'])} 4–5★). "
                                f"Burada fark yaratmak daha zor; fırsat ürün yerine fiyat ya da hizmette olabilir.",
                                f"The most satisfied customers are in {memnun_p['goster']} ({round(100 * memnun_p['memnun'])}% 4–5★). "
                                f"Standing out is harder here; the opening may be price or service rather than the product."),
                     "pazar": memnun_p["ad"], "sekme": "ozet"})
    son = max(p["son_tarama"] for p in pazarlar)
    return cevap({"var": True, "kpi": kpi, "firsatlar": liste, "harita": harita, "harita_baslik": harita_baslik,
                  "not": not_, "son_tarama": son, "isler": [{**i, "goster": V(i["kategori"])} for i in veri.aktif_isler()],
                  "pazarlar": [{"ad": p["ad"], "goster": p["goster"], "son_tarama": p["son_tarama"], "urun": p["urun"],
                                "yorum": p["yorum"], "firsat": V(p["ilk"]["konu"]) if p["ilk"] else None,
                                "kanal": None if p["kanal"] is None else round(100 * p["kanal"]),
                                "memnun": None if p["memnun"] is None else round(100 * p["memnun"])} for p in pazarlar],
                  "platformlar": ["Trendyol", "Hepsiburada", "Amazon", "n11", "AliExpress"], "pl": pl})


if __name__ == "__main__":
    n = veri.yarim_isleri_kurtar()
    if n:
        print(f"Yarım kalan {n} analiz kaldığı adımdan sürdürülüyor.")
    app.run(host="127.0.0.1", port=8050, debug=False)
