
"""Adım 4 — Araştırma ajanı: temizlenmiş ve segmentlenmiş pazardan rakip ürünleri seçer, yorumlarını toplar,
veri yeterli olunca durur.

Ajan YALNIZCA araştırma kararlarını verir (hangi ürün, hangi platform, veri yeterli mi?); analiz sabit hattır
(bkz. not: "Ajan araştırmayı yönetir, analiz sabit hattır"). Sınırları kod koyar, model aşamaz:
en fazla EN_FAZLA_ADIM model turu, EN_FAZLA_URUN rakip, ürün başına yorum_hedefi yorum.

Claude tool use döngüsü elle yürütülür: her araç çağrısı günlüğe yazılır →
ajan_calismalari.gunluk (JSONB). Gerçek çalıştırmanın seçimleri rakip_secimleri tablosuna kaydedilir.

Kullanım:
  python ai_agent\\arastirma_ajani.py "termos bardak"                 # seç + yorum çek (ürün başına en yeni 30)
  python ai_agent\\arastirma_ajani.py "termos bardak" --sadece-secim  # yorum çekmeden yalnızca seçim
  python ai_agent\\arastirma_ajani.py "termos bardak" --yorum 30
"""
import datetime
import json
import os
import re
import sys
from collections import Counter, defaultdict

import inspect

from pydantic import create_model

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Yorum, Marka, RakipSecimi, AjanCalismasi, init_db, kategori_al
from analiz.llm import mesaj, KotaBitti
from analiz.pazar_haritasi import segmentle, agirlikli_puan, SEGMENTLER, ana_para_birimi
from scrapers.platformlar import yorum_cek
from scrapers.yorum_filtresi import sade

EN_FAZLA_ADIM = 40          # model turu
EN_FAZLA_URUN = 12          # toplam rakip
SEGMENT_BASINA_EN_FAZLA = 4
EN_AZ_PLATFORM = 3          # ana pazarda örneklemin kapsaması gereken platform sayısı (kullanıcı kararı, 2026-11-23)

SISTEM = """Sen bir pazar araştırma ajanısın. Bir girişimci bu kategoride pazara girmek istiyor; müşteri yorumlarından
pazar boşluklarını bulmak için TEMSİLİ bir rakip örneklemi seçmen ve yorumlarını toplaman gerekiyor.

Pazar fiyata göre ekonomik / orta / premium segmentlere ayrıldı (alakasız ürünler ve renk varyantları önceden
ayıklandı). Segmentler para birimine göre iki pazardadır:
- ANA PAZAR ({ana_pb}): yerel platformlar ortak fiyat ölçeğinde. Örneklemin asıl kısmı buradan seçilir.
- ULUSLARARASI pazar (diğer para birimi, ör. AliExpress GBP): ayrı ölçek; karşılaştırma için toplam 1–2 ürün yeter.
Araçlarını kullanarak şunları yap:
1. pazar_ozeti ile pazarı incele.
2. adaylari_getir ile adaylara bak ve rakip_sec ile seç. İyi bir örneklem:
   - ana pazarda her segmentten 2–4 ürün; segmentin gerçekten çok satanları (değerlendirme sayısı = talep göstergesi),
   - mümkünse farklı markalar (tek markanın birkaç modeli yerine),
   - ana pazarda EN AZ {en_az_platform} FARKLI PLATFORM (her platformun müşteri kitlesi farklıdır; bir segmentte
     talep biraz daha düşük olsa da eksik platformdan iyi bir aday seç),
   - yorumu az (değerlendirme < 20) ürünlerden kaçın: yeterli yorum çekilemez.
   - kapsam: "uygun" ürün kategori tanımını adıyla açıkça karşılar; "belirsiz" ürünün adı tanımdaki koşulu (ör. boyut,
     özellik) söylemiyor, kapsama girip girmediği bilinmiyor. ÖNCE "uygun" ürünleri seç; "belirsiz"i yalnızca o
     segmentte yeterli uygun aday yoksa seç ve gerekçede belirt. Seçilen ürünler yorumlarıyla ayrıca kapsam
     kontrolünden geçer; kapsam dışı çıkan ürün örneklemden çıkarılır.
   - Aynı model farklı boyut/renk/platformda tekrar çıkabilir; aynı modeli iki kez seçme. rakip_sec uyarı verirse dikkate al.
{yorum_adimi}
Her seçimde gerekçeyi kısa ve somut yaz (talep, marka, fiyat, platform). Sınırlar: en fazla {en_fazla_urun} ürün.
Türkçe düşün ve yaz."""

YORUM_ADIMI = """3. yorumlari_cek ile seçtiğin her ürünün yorumlarını topla. Yorum gelmezse ya da çok az gelirse rakip_birak ile
   bırak ve yerine başka ürün seç.
4. veri_durumu ile eksikleri kontrol et. Ana pazarda her segmentte en az 2 ürün ve ürün başına hedefe yakın yorum
   olunca bitir aracını çağır. Bir segment gerçekten zayıfsa (aday yoksa) bunu bitir özetinde açıkla."""

SECIM_ADIMI = """3. Bu çalıştırmada YORUM ÇEKİLMEYECEK (yalnızca seçim). Kayıtlı yorum sayısı 0 olan ürünleri bu yüzden
   bırakma. veri_durumu ile segment kapsamını kontrol et, ana pazarda her segmentte en az 2 ürün olunca bitir aracını çağır."""


class AjanOrtami:
    """Ajanın araçları ve durumu. Araçlar sözlük döndürür (modele JSON olarak gider)."""

    def __init__(self, kategori, yorum_hedefi=30, yorum_cekilsin=True):
        self.kategori = kategori
        self.yorum_hedefi = yorum_hedefi
        self.yorum_cekilsin = yorum_cekilsin
        self.session = Session()
        self.markalar = {m.marka_id: m.marka_adi for m in self.session.query(Marka).all()}
        self.pazar = segmentle(self.session, kategori)
        self.urunler = {u.urun_id: (u, s) for p in self.pazar.values() for u, s in p["urunler"]}
        # Ana pazar: en çok ürünün olduğu para birimi (TL); diğerleri uluslararası karşılaştırma
        self.ana_pb = ana_para_birimi(u.para_birimi for u, _ in self.urunler.values())
        self.secilenler = {}   # urun_id -> gerekçe
        self.biten = None      # bitir özeti

    # ---- yardımcılar ----
    def _kayitli_yorum(self, urun_id):
        return self.session.query(Yorum).filter_by(urun_id=urun_id).count()

    def _pazar(self, u):
        return "ana" if u.para_birimi == self.ana_pb else "uluslararasi"

    def _urun_bilgisi(self, u, s):
        return {"urun_id": u.urun_id, "ad": u.urun_adi[:90], "marka": self.markalar.get(u.marka_id),
                "platform": u.platform, "pazar": self._pazar(u), "segment": s, "fiyat": u.mevcut_fiyat,
                "para_birimi": u.para_birimi, "puan": u.platform_puani, "degerlendirme": u.degerlendirme_sayisi,
                "kayitli_yorum": self._kayitli_yorum(u.urun_id), "secildi": u.urun_id in self.secilenler,
                "kapsam": u.kapsam or "uygun",
                **({"kapsam_notu": u.temizlik_notu} if u.kapsam == "belirsiz" else {})}

    def _ayni_model_olabilir(self, u):
        """Seçili ürünlerden aynı markalı ve adının ilk 3 anlamlı kelimesi aynı olanlar (boy/renk/platform farkı)."""
        def kok(urun):
            kelimeler = [k for k in re.findall(r"\w+", sade(urun.urun_adi)) if not k.isdigit()]
            return " ".join(kelimeler[:3])
        return [i for i in self.secilenler
                if self.urunler[i][0].marka_id and self.urunler[i][0].marka_id == u.marka_id
                and kok(self.urunler[i][0]) == kok(u)]

    # ---- araçlar ----
    def pazar_ozeti(self) -> dict:
        """Pazarın özeti: ana (yerel) ve uluslararası pazarda segment sınırları ve her segmentte ürün sayısı,
        talep (toplam değerlendirme), ağırlıklı puan, fiyat aralığı, platform dağılımı ve en güçlü markalar."""
        ozet = {}
        for pazar in ("ana", "uluslararasi"):
            pu = [(u, s) for u, s in self.urunler.values() if self._pazar(u) == pazar]
            if not pu:
                continue
            sinirlar = next(p["sinirlar"] for p in self.pazar.values() if (p["para_birimi"] == self.ana_pb) == (pazar == "ana"))
            segmentler = {}
            for s in SEGMENTLER:
                su = [u for u, us in pu if us == s]
                if not su:
                    continue
                markalar = Counter()
                for u in su:
                    markalar[self.markalar.get(u.marka_id) or "markasız"] += u.degerlendirme_sayisi or 0
                segmentler[s] = {"urun": len(su), "talep": sum(u.degerlendirme_sayisi or 0 for u in su),
                                 "agirlikli_puan": agirlikli_puan(su),
                                 "fiyat_araligi": [min(u.mevcut_fiyat for u in su), max(u.mevcut_fiyat for u in su)],
                                 "platformlar": dict(Counter(u.platform for u in su)),
                                 "markalar_talebe_gore": dict(markalar.most_common(5))}
            ozet[pazar] = {"para_birimi": pu[0][0].para_birimi, "platformlar": sorted({u.platform for u, _ in pu}),
                           "segment_sinirlari": {"ekonomik_en_fazla": sinirlar[0], "orta_en_fazla": sinirlar[1]},
                           "segmentler": segmentler}
        return {"kategori": self.kategori, "pazarlar": ozet}

    def adaylari_getir(self, segment: str, pazar: str = "ana", platform: str = "") -> dict:
        """Bir segmentin aday ürünlerini talebe (değerlendirme sayısı) göre sıralı döndürür (en fazla 10).
        segment: ekonomik | orta | premium. pazar: ana | uluslararasi. platform boşsa pazarın tüm platformları."""
        if segment not in SEGMENTLER:
            return {"hata": f"segment şunlardan biri olmalı: {', '.join(SEGMENTLER)}"}
        adaylar = [(u, s) for u, s in self.urunler.values()
                   if s == segment and self._pazar(u) == pazar
                   and (not platform or u.platform.lower() == platform.lower())]
        # Önce kapsamı kesin uygun olanlar, sonra belirsizler; her grup kendi içinde talebe göre
        adaylar.sort(key=lambda x: (x[0].kapsam == "belirsiz", -(x[0].degerlendirme_sayisi or 0)))
        return {"segment": segment, "pazar": pazar, "aday_sayisi": len(adaylar),
                "adaylar": [self._urun_bilgisi(u, s) for u, s in adaylar[:10]]}

    def rakip_sec(self, urun_id: int, gerekce: str) -> dict:
        """Ürünü rakip örneklemine ekler. gerekce: neden bu ürün (talep, marka, fiyat, platform)."""
        if urun_id not in self.urunler:
            return {"hata": "Bu id temizlenmiş pazarda yok; adaylari_getir sonuçlarındaki urun_id'yi kullan."}
        if urun_id in self.secilenler:
            return {"hata": "Zaten seçili."}
        if len(self.secilenler) >= EN_FAZLA_URUN:
            return {"hata": f"Ürün sınırına ({EN_FAZLA_URUN}) ulaşıldı; önce rakip_birak ile bir ürünü bırak."}
        u, segment = self.urunler[urun_id]
        if sum(self.urunler[i][1] == segment and self._pazar(self.urunler[i][0]) == self._pazar(u)
               for i in self.secilenler) >= SEGMENT_BASINA_EN_FAZLA:
            return {"hata": f"{segment} segmentinde en fazla {SEGMENT_BASINA_EN_FAZLA} ürün seçilebilir."}
        benzerler = self._ayni_model_olabilir(u)
        self.secilenler[urun_id] = gerekce[:500]
        sonuc = {"tamam": True, "secilen_sayisi": len(self.secilenler), "urun": self._urun_bilgisi(u, segment)}
        if u.kapsam == "belirsiz":
            uygun_kalan = [i for i, (x, xs) in self.urunler.items() if xs == segment and self._pazar(x) == self._pazar(u)
                           and x.kapsam != "belirsiz" and i not in self.secilenler
                           and (x.degerlendirme_sayisi or 0) >= 20]
            sonuc["kapsam_uyarisi"] = (f"Bu ürünün kapsamı belirsiz ({u.temizlik_notu})."
                                       + (f" Segmentte seçilmemiş {len(uygun_kalan)} uygun aday var; onları tercih et."
                                          if uygun_kalan else " Segmentte başka uygun aday yok; seçim kabul edildi."))
        if benzerler:
            sonuc["uyari"] = (f"Seçili {benzerler} ile aynı model olabilir (aynı marka, aynı ad). Farklıysa sorun yok; "
                              "aynı modelse rakip_birak ile bırakıp farklı bir rakip seç.")
        return sonuc

    def rakip_birak(self, urun_id: int, neden: str) -> dict:
        """Seçili ürünü örneklemden çıkarır (ör. yorum çekilemedi). neden: kısa açıklama."""
        if urun_id not in self.secilenler:
            return {"hata": "Bu ürün seçili değil."}
        del self.secilenler[urun_id]
        return {"tamam": True, "secilen_sayisi": len(self.secilenler)}

    def yorumlari_cek(self, urun_id: int) -> dict:
        """Seçili ürünün yorumlarını platformdan çeker (ürün başına hedef yorum sayısına kadar)."""
        if urun_id not in self.secilenler:
            return {"hata": "Önce rakip_sec ile seç."}
        u, _ = self.urunler[urun_id]
        if not self.yorum_cekilsin:
            return {"not": "Bu çalıştırmada yorum çekilmiyor (--sadece-secim); kayıtlı yorumlar sayılıyor.",
                    "kayitli_yorum": self._kayitli_yorum(urun_id)}
        ozet = yorum_cek(u.link, self.yorum_hedefi, kategori=self.kategori)
        self.session.expire_all()  # yorum_cek ayrı oturumla yazdı
        return {"platform": u.platform, "yeni_kaydedilen": ozet.get("kaydedilen", 0),
                "onbellekten": ozet.get("onbellek", False), "elenen_iceriksiz": ozet.get("elenen", 0),
                "hata": ozet.get("hata"), "kayitli_yorum": self._kayitli_yorum(urun_id),
                "hedef": self.yorum_hedefi}

    def veri_durumu(self) -> dict:
        """Örneklemin durumu: segment başına seçili ürünler, toplanan yorumlar, markalar, platformlar ve eksikler."""
        segmentler = defaultdict(list)
        for i in self.secilenler:
            u, s = self.urunler[i]
            anahtar = s if self._pazar(u) == "ana" else f"uluslararasi-{s}"
            segmentler[anahtar].append(self._urun_bilgisi(u, s))
        eksikler = []
        for s in SEGMENTLER:  # kapsam kuralı yalnızca ana pazarda
            su = segmentler.get(s, [])
            if len(su) < 2:
                eksikler.append(f"ana pazar {s}: {len(su)} ürün (en az 2)")
        ana_platformlar = {self.urunler[i][0].platform for i in self.secilenler
                           if self._pazar(self.urunler[i][0]) == "ana"}
        mevcut = {u.platform for u, _ in self.urunler.values() if self._pazar(u) == "ana"}
        gereken = min(EN_AZ_PLATFORM, len(mevcut))
        if len(ana_platformlar) < gereken:
            eksikler.append(f"ana pazar platform kapsamı: {len(ana_platformlar)} platform "
                            f"({', '.join(sorted(ana_platformlar)) or '-'}), en az {gereken} gerekli; "
                            f"seçilmemiş: {', '.join(sorted(mevcut - ana_platformlar))}")
        uluslararasi_aday = any(self._pazar(u) == "uluslararasi" for u, _ in self.urunler.values())
        if uluslararasi_aday and not any(k.startswith("uluslararasi") for k in segmentler):
            eksikler.append("uluslararası pazar: 0 ürün (karşılaştırma için 1–2 ürün seç)")
        if self.yorum_cekilsin:
            for anahtar, su in segmentler.items():
                for b in su:
                    if b["kayitli_yorum"] < self.yorum_hedefi * 0.6:
                        eksikler.append(f"{anahtar}: ürün {b['urun_id']} için {b['kayitli_yorum']} yorum "
                                        f"(hedef {self.yorum_hedefi})")
        tum = [b for su in segmentler.values() for b in su]
        return {"segmentler": {s: {"urunler": [{k: b[k] for k in ("urun_id", "ad", "marka", "platform", "kayitli_yorum")}
                                               for b in su],
                                   "toplam_yorum": sum(b["kayitli_yorum"] for b in su),
                                   "marka_sayisi": len({b["marka"] for b in su if b["marka"]})}
                               for s, su in segmentler.items()},
                "toplam_urun": len(tum), "platformlar": sorted({b["platform"] for b in tum}),
                "eksikler": eksikler or ["yok"]}

    def bitir(self, ozet: str) -> dict:
        """Araştırmayı bitirir. ozet: örneklemin kısa açıklaması ve varsa zayıf kalan noktalar.
        Eksik varken ilk çağrı reddedilir; eksik giderilemiyorsa ikinci çağrıda nedeni özete yazılarak bitirilir."""
        eksikler = [e for e in self.veri_durumu()["eksikler"] if e != "yok"]
        if eksikler and not getattr(self, "_bitir_uyarildi", False):
            self._bitir_uyarildi = True
            return {"tamam": False, "eksikler": eksikler,
                    "not": "Önce eksikleri gider. Gerçekten giderilemiyorsa (aday yok vb.) bitir'i tekrar çağır ve "
                           "nedenini özete yaz."}
        self.biten = ozet
        return {"tamam": True}

    def araclar(self):
        araclar = [self.pazar_ozeti, self.adaylari_getir, self.rakip_sec, self.rakip_birak,
                   self.yorumlari_cek, self.veri_durumu, self.bitir]
        # Yalnızca seçim modunda yorum aracı hiç verilmez (verilirse model 0 yorumlu ürünleri bırakıyordu)
        return araclar if self.yorum_cekilsin else [a for a in araclar if a != self.yorumlari_cek]


def _kisalt(deger, uzunluk=300):
    metin = json.dumps(deger, ensure_ascii=False, default=str)
    return metin if len(metin) <= uzunluk else metin[:uzunluk] + "…"


def arac_tanimi(f):
    """Python metodundan Claude araç tanımı: ad, docstring açıklaması, imzadan JSON şeması."""
    alanlar = {ad: (p.annotation, ... if p.default is inspect.Parameter.empty else p.default)
               for ad, p in inspect.signature(f).parameters.items() if ad != "self"}
    sema = create_model(f.__name__, **alanlar).model_json_schema()
    sema.pop("title", None)
    for alan in sema.get("properties", {}).values():
        alan.pop("title", None)
    return {"name": f.__name__, "description": inspect.getdoc(f) or f.__name__, "input_schema": sema}


def calistir(kategori, yorum_hedefi=30, yorum_cekilsin=True):
    init_db()
    ortam = AjanOrtami(kategori, yorum_hedefi, yorum_cekilsin)
    if not ortam.urunler:
        sys.exit(f"'{kategori}' için temizlenmiş pazar yok. Önce Adım 1–2: pazar_haritasi.py --tara, temizleme.py")
    araclar = {f.__name__: f for f in ortam.araclar()}
    sistem = SISTEM.format(en_fazla_urun=EN_FAZLA_URUN, ana_pb=ortam.ana_pb, en_az_platform=EN_AZ_PLATFORM,
                           yorum_adimi=YORUM_ADIMI if yorum_cekilsin else SECIM_ADIMI)
    tanimlar = [arac_tanimi(f) for f in araclar.values()]
    gorev = (f"Kategori: {kategori}. Ürün başına yorum hedefi: {yorum_hedefi}. "
             f"Temsili rakip örneklemini oluştur ve yorumlarını topla.")
    icerik = [{"role": "user", "content": gorev}]
    baslangic = datetime.datetime.now()
    calisma_id = f"{kategori} {baslangic:%Y-%m-%d %H:%M:%S}"
    gunluk = {"calisma_id": calisma_id, "kategori": kategori, "yorum_hedefi": yorum_hedefi,
              "yorum_cekildi": yorum_cekilsin, "adimlar": []}

    print(f"🤖 Ajan başladı: {calisma_id}")
    adim = 0
    while adim < EN_FAZLA_ADIM and ortam.biten is None:
        adim += 1
        try:
            cevap = mesaj(max_tokens=16000, system=sistem, tools=tanimlar, messages=icerik)
        except KotaBitti as e:
            print(f"\n⛔ {e}")
            gunluk["kota_bitti"] = True
            break
        icerik.append({"role": "assistant", "content": cevap.content})  # düşünme blokları dahil olduğu gibi
        metin = " ".join(b.text for b in cevap.content if b.type == "text").strip()
        if metin:
            print(f"\n💭 {metin[:400]}")
        cagrilar = [b for b in cevap.content if b.type == "tool_use"]
        if not cagrilar:
            gunluk["adimlar"].append({"adim": adim, "dusunce": metin, "cagri": None})
            icerik.append({"role": "user", "content": "Devam et. Araştırma bittiyse bitir aracını çağır."})
            continue

        yanitlar = []
        for c in cagrilar:
            argumanlar = dict(c.input or {})
            try:
                sonuc = araclar[c.name](**argumanlar) if c.name in araclar else {"hata": f"Bilinmeyen araç: {c.name}"}
            except Exception as e:  # araç hatası ajanı durdurmasın; modele bildirilir
                sonuc = {"hata": f"{type(e).__name__}: {e}"}
            print(f"🔧 {c.name}({_kisalt(argumanlar, 120)}) → {_kisalt(sonuc, 160)}")
            gunluk["adimlar"].append({"adim": adim, "dusunce": metin, "cagri": c.name,
                                      "argumanlar": argumanlar, "sonuc": sonuc})
            yanitlar.append({"type": "tool_result", "tool_use_id": c.id,
                             "content": json.dumps(sonuc, ensure_ascii=False, default=str)})
        icerik.append({"role": "user", "content": yanitlar})

    # Sonuç
    gunluk["bitis_ozeti"] = ortam.biten or (
        "Claude bakiyesi/hız sınırı nedeniyle ajan bitirmeden durdu (seçimler kaydedildi)." if gunluk.get("kota_bitti")
        else f"Adım sınırına ({EN_FAZLA_ADIM}) ulaşıldı, ajan bitirmedi.")
    gunluk["adim_sayisi"] = adim
    gunluk["sure_sn"] = round((datetime.datetime.now() - baslangic).total_seconds())
    gunluk["veri_durumu"] = ortam.veri_durumu()
    # Her çalıştırma (deneme dahil) günlüğüyle ajan_calismalari'na; seçimler yalnızca gerçek çalıştırmada
    # rakip_secimleri'ne (Adım 5 en son GERÇEK çalıştırmanın seçimini kullanır)
    calisma = AjanCalismasi(kategori_id=kategori_al(ortam.session, kategori).kategori_id, baslangic=baslangic,
                            sure_sn=gunluk["sure_sn"], adim_sayisi=adim, yorum_hedefi=yorum_hedefi,
                            yorum_cekildi=yorum_cekilsin, kota_bitti=bool(gunluk.get("kota_bitti")),
                            bitis_ozeti=gunluk["bitis_ozeti"], gunluk=json.loads(json.dumps(gunluk, default=str)))
    ortam.session.add(calisma)
    ortam.session.flush()
    if yorum_cekilsin:
        for urun_id, gerekce in ortam.secilenler.items():
            u, s = ortam.urunler[urun_id]
            ortam.session.add(RakipSecimi(calisma_id=calisma.calisma_id, urun_id=urun_id, pazar=ortam._pazar(u),
                                          segment=s, gerekce=gerekce))
    ortam.session.commit()
    calisma_no = calisma.calisma_id
    ortam.session.close()

    print("\n" + "=" * 80)
    print(f"✅ {len(ortam.secilenler)} rakip · {adim} adım · {gunluk['sure_sn']} sn")
    print(f"Özet: {gunluk['bitis_ozeti']}")
    for s, v in gunluk["veri_durumu"]["segmentler"].items():
        print(f"\n■ {s} — {v['toplam_yorum']} yorum, {v['marka_sayisi']} marka")
        for b in v["urunler"]:
            print(f"   [{b['platform']}] {b['ad'][:55]} ({b['marka']}) — {b['kayitli_yorum']} yorum")
    print(f"\nEksikler: {'; '.join(gunluk['veri_durumu']['eksikler'])}")
    if not yorum_cekilsin:
        print("(Yalnızca seçim: seçimler rakip_secimleri tablosuna yazılmadı, yalnızca günlükte.)")
    print(f"Günlük: ajan_calismalari #{calisma_no} (gunluk JSONB)")
    return gunluk


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    hedef = 30
    if "--yorum" in sys.argv:
        hedef = int(sys.argv[sys.argv.index("--yorum") + 1])
        argumanlar = [a for a in argumanlar if a != str(hedef)]
    calistir(argumanlar[0], yorum_hedefi=hedef, yorum_cekilsin="--sadece-secim" not in sys.argv)
