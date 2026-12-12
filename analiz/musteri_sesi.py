"""Adım 5 — Müşteri sesi: ajanın seçtiği rakiplerin yorumlarından konu keşfi + konu bazlı duygu (ABSA).

Analiz SABİT bir hattır (ajan değil): aynı yorumlar, aynı konu listesi, temperature=0.
1. Konu keşfi (1 istek): kategorinin tüm örneklem yorumları → 6–12 kategoriye özgü konu. Konular sürümlü bir
   konu listesi (konu_listeleri + konular) olarak kaydedilir ve sonraki çalıştırmalarda YENİDEN KULLANILIR —
   etiketler tutarlı kalsın, F1 ölçümü anlamlı olsun. --konulari-yenile yeni sürüm açar; eski liste ve etiketleri
   silinmez (model/prompt karşılaştırması). Kod hiçbir sektöre özgü konu içermez.
2. Etiketleme (30'arlı paketler, flash-lite önce): her yorum → dil, Türkçe çeviri, ürünle ilgili mi,
   [konu × duygu × kısa kanıt], şikâyet kaynağı (ürün/satıcı/kargo), açık istek, puan–metin çelişkisi.
   Etiketlenen yorum bir daha gönderilmez; kota biterse (KotaBitti) kaydedilenler kalır, ertesi gün devam edilir.

Örneklem: kategorinin EN SON gerçek ajan çalıştırmasının seçtiği ürünler (rakip_secimleri), ürün başına en fazla
--urun-basina yorum (varsayılan 15; eski testlerde bazı ürünlerde fazla yorum birikmişti).

Kullanım:
  python analiz\\musteri_sesi.py "termos bardak"
  python analiz\\musteri_sesi.py "termos bardak" --konulari-yenile     # konu listesini baştan keşfet
  python analiz\\musteri_sesi.py "termos bardak" --rapor               # LLM'e gitmeden yalnızca rapor
  python analiz\\musteri_sesi.py "termos bardak" --yeniden-etiketle    # aynı konu listesi, güncel prompt'la baştan
                                                                       # (eski etiketler data/etiket_yedekleri'ne)
"""
import datetime
import json
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Literal, Optional

from google.genai import types
from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import (Session, Yorum, YorumEtiketi, YorumKonusu, Konu, KonuListesi, RakipSecimi, Marka,
                             AjanCalismasi, init_db, kategori_al)
from analiz.llm import uret, KotaBitti, HAFIF_ONCE, MODELLER
from scrapers.yorum_filtresi import sade

PAKET_BOYUTU = 30
DIGER = "Diğer"
GENEL = "Genel Memnuniyet"  # k3'ten itibaren kodla eklenir (LLM üretmez); kuralı kodla da uygulanır
KONU_PROMPT_SURUMU = "k4"  # k4: örnekler kategoriden bağımsız  # KONU_SISTEM değişince artır (Prompt Günlüğü ile aynı ad)
ETIKET_PROMPT_SURUMU = "e3"  # e3: açık istek örnekleri kategoriden bağımsız  # ETIKET_SISTEM değişince artır
YEDEK_KLASORU = os.path.join(BASE_DIR, "data", "etiket_yedekleri")
# --yalniz-hafif: yalnızca hafif model (prompt karşılaştırmasında model sabit kalsın; meşgulse bekler, güçlüye geçmez)
ETIKET_MODELLERI = HAFIF_ONCE


# ---------- şemalar ----------
class KonuTanimi(BaseModel):
    ad: str
    aciklama: str


class KonuKesfi(BaseModel):
    konular: list[KonuTanimi]


class KonuDuygu(BaseModel):
    konu: str
    duygu: Literal["olumlu", "olumsuz", "nötr"]
    detay: str


class Etiket(BaseModel):
    yorum_id: int
    dil: str
    ceviri: Optional[str] = None
    urunle_ilgili: bool
    konular: list[KonuDuygu]
    sikayet_turu: list[Literal["ürün", "satıcı", "kargo"]]
    acik_istek: Optional[str] = None
    puan_celiskisi: bool


KONU_SISTEM = """Sen bir müşteri araştırması uzmanısın. Bir ürün kategorisinin müşteri yorumlarından, müşterilerin
GERÇEKTEN konuştuğu konuları çıkar. Kurallar:
- 6 ile 12 arası konu. Konu adı kısa (1–3 kelime), Türkçe. Açıklama neyin bu konuya girdiğini söylesin; komşu bir
  konuyla karışabilecekse neyin GİRMEDİĞİNİ de yazsın (ör. "…; gönderim hızı Kargo'ya girer").
- Konular bu kategoriye özgü olsun (ürünün işlevi, malzemesi, kullanımı…), yorumlarda geçmeyen konu uydurma.
- Ürün dışı deneyimi ayrı konular yap: kargo/teslimat, paketleme, satıcı/iletişim (yorumlarda geçiyorsa).
- Fiyat/performans geçiyorsa ayrı bir konu olsun.
- Yorumların kayda değer bir kısmında (yaklaşık %5'ten fazlası) tekrar eden AYRI bir tema varsa (ör. ürünün orijinal mi
  sahte mi olduğu, ölçü/boyut uyumu, belirli bir parçanın sık bozulması…) onu daha genel bir konuya (ör. "kalite") gömme; kendi konusu olsun.
  Girişimci için en değerli bilgi bu tekrar eden özel temalardır.
- Konular birbirinden ayrık olsun; bir ifade iki konuya birden girmesin. Özellikle ürün dışı konularda sınırı net çiz:
  taşıma (hız, kurye, yolda hasar) / satıcının paketleme özeni ve kutu / satıcının tutumu, iletişimi, gönderdiği ürün.
- "Genel memnuniyet" konusu ÜRETME; sistem onu kendisi ekler.
- Yorumlar farklı dillerde olabilir; konuları anlamına göre birleştir."""

ETIKET_SISTEM = """Sen bir müşteri yorumu analistisin. Her yorumu SADECE verilen konu listesine göre etiketle.
Her yorum için:
- dil: yorumun dili (ISO kodu: tr, en, de, fr, es, pt, ar…).
- ceviri: yorum Türkçe değilse doğal bir Türkçe çevirisi; Türkçeyse null.
- urunle_ilgili: yorum ürün hakkında bir görüş içeriyor mu? Yalnızca kargo/satıcı/teşekkür ise false. "Güzel ürün",
  "bayıldım" gibi genel övgü/yergi de ürün görüşüdür (true).
- konular: yorumda değinilen her konu için {konu, duygu, detay}. konu, listedeki adlardan biri olmalı (birebir);
  hiçbirine uymuyorsa "Diğer". duygu: olumlu / olumsuz / nötr. detay: yorumdan kısa kanıt (en fazla 12 kelime,
  Türkçe; yabancı dilde ise Türkçeye çevirerek). Değinilmeyen konuyu ekleme. Kurallar:
  * Her ifadeyi açıklaması ona EN DOĞRUDAN uyan TEK konuya bağla; konu açıklamalarındaki sınırlara uy.
  * Bir konunun adındaki kelimenin geçmesi yetmez; yorum o konuda bir YARGI bildirmeli. "Orijinal ürünün kutusu
    yoktu" kutu/paketleme şikâyetidir, orijinallik için olumlu değildir.
  * "Genel Memnuniyet" YALNIZCA hiçbir özelliğe değinmeyen övgü/yergi içindir ("çok güzel", "bayıldım", "tavsiye
    ederim"). Yorum herhangi bir özellikten ya da hizmetten söz ediyorsa Genel Memnuniyet EKLEME.
  * Satıcıyı suçlayan ya da satıcıyla ilgili her olumsuzluk satıcı konusuna da olumsuz girer: hasarlı/kusurlu/
    kullanılmış/sahte/yanlış ürün GÖNDERMEK, ilgisizlik, iade/değişimde sorun çıkarmak, "öne çıksın diye 5 yıldız
    verdim" diyerek satıcıyı uyarmak. Ürünün kendi kusuru ayrıca ürün konusuna girer.
- sikayet_turu: olumsuz noktaların kaynağı: "ürün", "satıcı", "kargo" (birden fazla olabilir; şikâyet yoksa boş liste).
  Kusurlu/hasarlı/sahte ürünü satıcı gönderdiyse ve müşteri satıcıyı suçluyorsa "satıcı" da eklenir.
- acik_istek: müşteri bir özellik/iyileştirme açıkça istiyor ya da eksikliğini söylüyorsa ("keşke daha uzun
  dayansaydı", "şu özelliği de olsaydı") kısa Türkçe ifade; yoksa null.
- puan_celiskisi: yalnızca yorumun ANA duygusu yıldızla zıtsa true (ör. 5★ ama "sahte çıktı, almayın",
  "öne çıksın diye 5 yıldız verdim" + şikâyet; 1★ ama "çok memnunum"). Genel olarak memnun olup küçük bir eksikten
  bahseden 4–5★ yorum ya da genel olarak memnun olmayıp bir artı sayan 1–2★ yorum çelişki DEĞİLDİR (false).
Her yorum için TAM OLARAK bir etiket döndür; yorum_id'yi değiştirme."""


# ---------- örneklem ----------
URUN_BASINA = 30  # ürün başına incelenen yorum (2026-11-30: 15 → 30, kullanıcı kararı)


def orneklem(session, kategori, urun_basina=URUN_BASINA, calisma_id=None, eski_siralama=False, kapsam_disini_cikar=True):
    """Kategorinin EN SON gerçek (yorum çeken) ajan çalıştırmasının seçtiği ürünler ve yorumları.
    Ürün başına tarihe göre EN YENİ `urun_basina` yorum (yorumlar siteden en yeni önce çekilir; 2026-11-30).
    calisma_id + eski_siralama: F1 altın standardının etiketlendiği örneklemi aynen yeniden kurmak için
    (o zamanki kural: kayıt sırasıyla ilk 15 yorum) → bkz. degerlendirme.degerlendirme_orneklemi.
    Döner: (calisma, {urun_id: (urun, segment_etiketi)}, [yorum])"""
    kat = kategori_al(session, kategori, olustur=False)
    calisma = None
    if calisma_id:
        calisma = session.get(AjanCalismasi, calisma_id)
    elif kat:
        calisma = (session.query(AjanCalismasi)
                   .filter(AjanCalismasi.kategori_id == kat.kategori_id, AjanCalismasi.yorum_cekildi.is_(True),
                           AjanCalismasi.calisma_id.in_(session.query(RakipSecimi.calisma_id)))
                   .order_by(AjanCalismasi.baslangic.desc()).first())
    if calisma is None:
        sys.exit(f"'{kategori}' için ajan seçimi yok. Önce: python ai_agent\\arastirma_ajani.py \"{kategori}\"")
    secimler = session.query(RakipSecimi).filter_by(calisma_id=calisma.calisma_id).all()
    if kapsam_disini_cikar:  # yorumlarıyla kapsam dışı bulunan ürünler analize girmez (analiz/kapsam.py)
        from config.database import KapsamKontrolu
        disinda = {k.urun_id for k in session.query(KapsamKontrolu).filter_by(calisma_id=calisma.calisma_id,
                                                                             karar="disinda")}
        secimler = [s for s in secimler if s.urun_id not in disinda]
    urunler = {s.urun_id: (s.urun, s.segment_etiketi) for s in secimler}
    sira = ((Yorum.yorum_id,) if eski_siralama else
            (Yorum.yorum_tarihi.desc().nulls_last(), Yorum.yorum_id.desc()))
    yorumlar = []
    for urun_id in urunler:
        yorumlar += (session.query(Yorum).filter_by(urun_id=urun_id)
                     .order_by(*sira).limit(urun_basina).all())
    return calisma, urunler, yorumlar


# ---------- 1. konu keşfi ----------
def aktif_liste(session, kategori_id):
    return session.query(KonuListesi).filter_by(kategori_id=kategori_id, aktif=True).first()


def konulari_getir(session, kategori, yorumlar, yenile=False):
    """Kategorinin aktif konu listesini döndürür; yoksa (ya da yenile) yorumlardan keşfeder ve YENİ SÜRÜM olarak
    kaydeder. Eski liste ve onunla yapılmış etiketler silinmez, yalnızca pasifleşir (model/prompt karşılaştırması).
    Döner: (liste, [konu])"""
    kat = kategori_al(session, kategori)
    liste = aktif_liste(session, kat.kategori_id)
    if liste and not yenile:
        konular = session.query(Konu).filter_by(liste_id=liste.liste_id).order_by(Konu.konu_id).all()
        print(f"📚 Aktif konu listesi #{liste.liste_id} ({liste.prompt_surumu}, {liste.model}): {len(konular)} konu "
              "(yeniden keşfetmek için --konulari-yenile)")
        return liste, konular

    metin = "\n".join(f"- ({y.kullanici_puani}★) {y.yorum_metni}" for y in yorumlar)
    print(f"🔍 Konu keşfi: {len(yorumlar)} yorum tek istekte gönderiliyor...")
    ayar = types.GenerateContentConfig(response_mime_type="application/json", response_schema=KonuKesfi,
                                       temperature=0, system_instruction=KONU_SISTEM)
    cevap = uret(f"Kategori: {kategori}\n\nYorumlar:\n{metin}", ayar, MODELLER)  # az istekli zor iş: güçlü model önce
    if cevap.parsed is None:
        raise ValueError(f"Konu keşfi şemaya uymadı: {(cevap.text or '')[:200]}")

    if liste:
        liste.aktif = False  # eski sürüm kalır (tek aktif liste kuralı: önce pasifleştir)
        session.flush()
    yeni = KonuListesi(kategori_id=kat.kategori_id, model=getattr(cevap, "model_version", None),
                       prompt_surumu=KONU_PROMPT_SURUMU, aktif=True)
    session.add(yeni)
    session.flush()
    adlar = set()
    for k in cevap.parsed.konular:
        ad = k.ad.strip()[:60]
        if sade(ad) in adlar or konu_anahtari(ad) in (konu_anahtari(DIGER), konu_anahtari(GENEL)):
            continue
        adlar.add(sade(ad))
        session.add(Konu(liste_id=yeni.liste_id, ad=ad, aciklama=k.aciklama.strip()[:300]))
    session.add(Konu(liste_id=yeni.liste_id, ad=GENEL, aciklama="Hiçbir özelliğe ya da hizmete değinmeyen genel övgü, "
                     "yergi veya tavsiye ('çok güzel', 'tavsiye ederim'). Özellikten söz eden yoruma eklenmez."))
    session.add(Konu(liste_id=yeni.liste_id, ad=DIGER, aciklama="Listedeki hiçbir konuya uymayan değinmeler"))
    session.commit()
    konular = session.query(Konu).filter_by(liste_id=yeni.liste_id).order_by(Konu.konu_id).all()
    print(f"   Liste #{yeni.liste_id} ({yeni.model}): " + ", ".join(k.ad for k in konular if k.ad != DIGER)
          + (f"  (önceki liste #{liste.liste_id} pasif)" if liste else ""))
    return yeni, konular


# ---------- 2. etiketleme ----------
# Model konu adındaki bağlacı yorumların dilinden kelimeyle değiştirebiliyor: "Rahatlık och Konfor" (sv),
# "Rahatlık und Konfor" (de) — 2026-11-24, flash-lite. Eşleştirmede bağlaçlar ve noktalama atılır.
BAGLACLAR = {"ve", "och", "und", "and", "et", "y", "e", "en", "i", "og", "&", "veya", "or"}


def konu_anahtari(ad):
    """Konu adını eşleştirme anahtarına çevirir: Türkçe harf/büyük-küçük duyarsız (sade), bağlaçsız."""
    # Konu adları Türkçe üretilir: sade() sonrası yalnızca a–z, rakam ve &; yapışık başka alfabe ("Uygulama和服务") atılır
    return " ".join(k for k in re.findall(r"[a-z0-9&]+", sade(ad)) if k not in BAGLACLAR)


def konu_eslestir(ad, konu_esle):
    """Modelin yazdığı konu adını listedeki konuya eşler. Önce birebir anahtar; olmazsa en yakın ad (≥0,75 benzerlik).
    Bağlaç listesi her yeni dili yakalayamıyor: "Paketleme dan Aksesuar" (id), "Mobil Uygulama和服务" (zh),
    "Köpük dan Lezzet" — robot süpürge ve kahve makinesi, 2026-11-25. Listede hiçbiri yoksa None (→ Diğer)."""
    import difflib
    anahtar = konu_anahtari(ad)
    if anahtar in konu_esle:
        return konu_esle[anahtar]
    yakin = difflib.get_close_matches(anahtar, list(konu_esle), n=1, cutoff=0.75)
    return konu_esle[yakin[0]] if yakin else None


def etiketle(session, kategori, yorumlar, liste, konular):
    """Bu konu listesiyle etiketlenmemiş yorumları paketler halinde etiketler. Döner: (etiketlenen, eksik)"""
    etiketli = {e.yorum_id for e in session.query(YorumEtiketi.yorum_id).filter(
        YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_([y.yorum_id for y in yorumlar]))}
    bekleyen = [y for y in yorumlar if y.yorum_id not in etiketli]
    if not bekleyen:
        print("🏷️  Tüm yorumlar bu konu listesiyle zaten etiketli.")
        return 0, 0
    # Model konu adını farklı harf düzeniyle yazabiliyor ("Isı yalıtımı" / "ısı yalıtımı"); Python'un lower()
    # Türkçe I/ı'yı doğru çevirmediği için eşleştirme sade() ile yapılır
    konu_esle = {konu_anahtari(k.ad): k for k in konular}
    diger_konu = konu_esle[konu_anahtari(DIGER)]
    genel_konu = konu_esle.get(konu_anahtari(GENEL))  # eski listelerde adı farklıysa kural yalnızca prompt'ta kalır
    genel_atilan = 0
    konu_listesi = "\n".join(f"- {k.ad}: {k.aciklama}" for k in konular if k.ad != DIGER)
    ayar = types.GenerateContentConfig(response_mime_type="application/json", response_schema=list[Etiket],
                                       temperature=0, system_instruction=ETIKET_SISTEM)
    paket_sayisi = (len(bekleyen) + PAKET_BOYUTU - 1) // PAKET_BOYUTU
    print(f"🏷️  {len(bekleyen)} yorum etiketlenecek ({len(etiketli)} zaten etiketli) → {paket_sayisi} istek")

    toplam, eksik, diger = 0, 0, 0
    for p in range(paket_sayisi):
        paket = bekleyen[p * PAKET_BOYUTU:(p + 1) * PAKET_BOYUTU]
        metin = "\n".join(f"[{y.yorum_id}] ({y.kullanici_puani}★) {y.yorum_metni}" for y in paket)
        try:
            cevap = uret(f"Kategori: {kategori}\n\nKonu listesi:\n{konu_listesi}\n\nYorumlar:\n{metin}", ayar, ETIKET_MODELLERI)
        except KotaBitti as e:
            print(f"⛔ {e}\n   {toplam} yorum etiketlendi ve kaydedildi; kalan {len(bekleyen) - toplam} yorum için "
                  "yarın tekrar çalıştırın.")
            break
        if cevap.parsed is None:
            print(f"  ⚠️ Paket {p + 1} şemaya uymadı, atlandı (sonraki çalıştırmada tekrar denenir).")
            eksik += len(paket)
            continue
        model = getattr(cevap, "model_version", None)
        paket_idler = {y.yorum_id for y in paket}
        gelen = set()
        for e in cevap.parsed:
            if e.yorum_id not in paket_idler or e.yorum_id in gelen:
                continue  # uydurma ya da tekrar id
            gelen.add(e.yorum_id)
            eslesen = [(konu_eslestir(kd.konu, konu_esle), kd) for kd in e.konular]
            for konu, kd in eslesen:
                if konu is None:
                    diger += 1
                    print(f"   (listede yok → {DIGER}: '{kd.konu}')")
            eslesen = [(konu or diger_konu, kd) for konu, kd in eslesen]
            # Genel Memnuniyet yalnızca özelliğe değinmeyen yorumda (model kurala her zaman uymuyor; F1 2026-11-25)
            if genel_konu and any(k.konu_id not in (genel_konu.konu_id, diger_konu.konu_id) for k, _ in eslesen):
                genel_atilan += sum(k.konu_id == genel_konu.konu_id for k, _ in eslesen)
                eslesen = [(k, kd) for k, kd in eslesen if k.konu_id != genel_konu.konu_id]
            session.add(YorumEtiketi(
                yorum_id=e.yorum_id, liste_id=liste.liste_id, dil=(e.dil or "")[:10].lower(), ceviri=e.ceviri,
                urunle_ilgili=e.urunle_ilgili or (genel_konu is not None and any(
                    k.konu_id == genel_konu.konu_id for k, _ in eslesen)),  # genel övgü de ürün görüşü
                sikayet_turu=sorted(set(e.sikayet_turu)),
                acik_istek=(e.acik_istek or None) and e.acik_istek[:500], puan_celiskisi=e.puan_celiskisi, model=model,
                etiket_surumu=ETIKET_PROMPT_SURUMU))
            for konu, kd in eslesen:
                session.add(YorumKonusu(yorum_id=e.yorum_id, konu_id=konu.konu_id, duygu=kd.duygu,
                                        kanit=kd.detay[:500]))
        session.commit()
        toplam += len(gelen)
        eksik += len(paket_idler - gelen)
        print(f"   Paket {p + 1}/{paket_sayisi}: {len(gelen)}/{len(paket)} yorum ({model})")
    if diger:
        print(f"   ⚠️ {diger} konu etiketi listede yoktu → '{DIGER}'")
    if genel_atilan:
        print(f"   ✂️  {genel_atilan} '{GENEL}' etiketi atıldı (yorum bir özelliğe de değiniyordu)")
    if eksik:
        print(f"   ⚠️ {eksik} yorum için etiket gelmedi; tekrar çalıştırınca yalnızca onlar gönderilir.")
    return toplam, eksik


def etiketleri_sil(session, liste, yorumlar):
    """Bu listedeki model etiketlerini (yalnızca verilen yorumlar) JSON'a yedekleyip siler → yeni prompt sürümüyle
    yeniden etiketlenebilir. Elle etiketlere (altın standart) dokunmaz."""
    idler = [y.yorum_id for y in yorumlar]
    konu_idler = [k.konu_id for k in session.query(Konu).filter_by(liste_id=liste.liste_id)]
    etiketler = session.query(YorumEtiketi).filter(YorumEtiketi.liste_id == liste.liste_id,
                                                   YorumEtiketi.yorum_id.in_(idler)).all()
    konular = session.query(YorumKonusu).filter(YorumKonusu.yorum_id.in_(idler),
                                                YorumKonusu.konu_id.in_(konu_idler)).all()
    if not etiketler:
        return
    os.makedirs(YEDEK_KLASORU, exist_ok=True)
    surum = etiketler[0].etiket_surumu or "e1"
    yol = os.path.join(YEDEK_KLASORU, f"liste{liste.liste_id}_{surum}_{datetime.datetime.now():%Y%m%d_%H%M}.json")
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"liste_id": liste.liste_id,
                   "etiketler": [{"yorum_id": e.yorum_id, "dil": e.dil, "ceviri": e.ceviri,
                                  "urunle_ilgili": e.urunle_ilgili, "sikayet_turu": e.sikayet_turu,
                                  "acik_istek": e.acik_istek, "puan_celiskisi": e.puan_celiskisi, "model": e.model,
                                  "etiket_surumu": e.etiket_surumu} for e in etiketler],
                   "konular": [{"yorum_id": k.yorum_id, "konu_id": k.konu_id, "duygu": k.duygu, "kanit": k.kanit}
                               for k in konular]}, f, ensure_ascii=False, indent=1)
    for k in konular:
        session.delete(k)
    for e in etiketler:
        session.delete(e)
    session.commit()
    print(f"🗑️  {len(etiketler)} eski etiket ({surum}) yedeklendi ve silindi → {os.path.relpath(yol, BASE_DIR)}")


# ---------- 3. rapor (LLM yok, yalnızca sayım) ----------
def rapor(session, kategori, urunler, yorumlar, liste, konular):
    markalar = {m.marka_id: m.marka_adi for m in session.query(Marka).all()}
    idler = [y.yorum_id for y in yorumlar]
    yorum_urun = {y.yorum_id: y.urun_id for y in yorumlar}
    etiketler = {e.yorum_id: e for e in session.query(YorumEtiketi)
                 .filter(YorumEtiketi.liste_id == liste.liste_id, YorumEtiketi.yorum_id.in_(idler))}
    analizler = (session.query(YorumKonusu).join(Konu)
                 .filter(Konu.liste_id == liste.liste_id, YorumKonusu.yorum_id.in_(idler)).all())
    print("\n" + "=" * 90 + f"\nMÜŞTERİ SESİ — {kategori}  ({len(etiketler)}/{len(yorumlar)} yorum etiketli, "
          f"{len(urunler)} ürün · konu listesi #{liste.liste_id} {liste.prompt_surumu}, {liste.model})\n" + "=" * 90)

    diller = Counter(e.dil for e in etiketler.values())
    print("Diller: " + ", ".join(f"{d} {n}" for d, n in diller.most_common()))
    print(f"Ürünle ilgisiz (yalnızca kargo/satıcı/teşekkür): {sum(not e.urunle_ilgili for e in etiketler.values())}")

    # Konu tablosu: bahsedilme, olumsuz oranı, olumsuzluğun segmentlere ve ürünlere dağılımı
    print(f"\n{'Konu':<24}{'Bahsedilme':>11}{'Olumsuz':>9}{'Olumsuz %':>11}   Olumsuz olan ürünler")
    for konu in konular:
        satirlar = [a for a in analizler if a.konu_id == konu.konu_id]
        if not satirlar:
            continue
        olumsuz = [a for a in satirlar if a.duygu == "olumsuz"]
        etkilenen = Counter()
        for a in olumsuz:
            u, s = urunler[yorum_urun[a.yorum_id]]
            etkilenen[f"{markalar.get(u.marka_id) or u.platform}/{s}"] += 1
        print(f"{konu.ad[:23]:<24}{len(satirlar):>11}{len(olumsuz):>9}{100 * len(olumsuz) / len(satirlar):>10.0f}%   "
              + ", ".join(f"{k} ({n})" for k, n in etkilenen.most_common(4)))

    # Segment × konu olumsuz sayısı
    print("\nSegment başına olumsuz bahis:")
    seg = defaultdict(Counter)
    konu_adi = {k.konu_id: k.ad for k in konular}
    for a in analizler:
        if a.duygu == "olumsuz":
            seg[urunler[yorum_urun[a.yorum_id]][1]][konu_adi[a.konu_id]] += 1
    for s, c in seg.items():
        print(f"  {s:<24}" + ", ".join(f"{k} {n}" for k, n in c.most_common(5)))

    sikayet = Counter(t for e in etiketler.values() for t in (e.sikayet_turu or []))
    print("\nŞikâyet kaynağı: " + (", ".join(f"{k} {n}" for k, n in sikayet.most_common()) or "-"))

    istekler = [(e, yorum_urun[i]) for i, e in etiketler.items() if e.acik_istek]
    print(f"\nAçık istekler ({len(istekler)}):")
    for e, urun_id in istekler[:15]:
        u, s = urunler[urun_id]
        print(f"  • {e.acik_istek}  [{markalar.get(u.marka_id) or u.platform}, {s}]")

    celiski = [i for i, e in etiketler.items() if e.puan_celiskisi]
    yorum_by_id = {y.yorum_id: y for y in yorumlar}
    print(f"\nPuan–metin çelişkisi ({len(celiski)}):")
    for i in celiski[:8]:
        y = yorum_by_id[i]
        print(f"  • ({y.kullanici_puani}★) {y.yorum_metni[:100]}")


def calistir(kategori, konulari_yenile=False, yalnizca_rapor=False, urun_basina=URUN_BASINA, yeniden_etiketle=False):
    init_db()
    session = Session()
    try:
        calisma, urunler, yorumlar = orneklem(session, kategori, urun_basina)
        print(f"📦 Örneklem: ajan çalıştırması #{calisma.calisma_id} ({calisma.baslangic:%Y-%m-%d %H:%M}) — "
              f"{len(urunler)} ürün, {len(yorumlar)} yorum")
        if yalnizca_rapor:
            kat = kategori_al(session, kategori, olustur=False)
            liste = aktif_liste(session, kat.kategori_id)
            if liste is None:
                sys.exit("Aktif konu listesi yok; önce --rapor olmadan çalıştırın.")
            konular = session.query(Konu).filter_by(liste_id=liste.liste_id).order_by(Konu.konu_id).all()
        else:
            liste, konular = konulari_getir(session, kategori, yorumlar, yenile=konulari_yenile)
            if yeniden_etiketle:
                etiketleri_sil(session, liste, yorumlar)
            etiketle(session, kategori, yorumlar, liste, konular)
            from analiz.ceviri import kanitlari_cevir
            try:
                kanitlari_cevir(kategori)
            except KotaBitti as e:
                print(f"⛔ Kanıt çevirisi yarım kaldı: {e}")
        rapor(session, kategori, urunler, yorumlar, liste, konular)
    except KotaBitti as e:
        print(f"⛔ {e}")
    finally:
        session.close()


if __name__ == "__main__":
    argumanlar = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    if "--yalniz-hafif" in sys.argv:
        ETIKET_MODELLERI = HAFIF_ONCE[:1]
    calistir(argumanlar[0], konulari_yenile="--konulari-yenile" in sys.argv, yalnizca_rapor="--rapor" in sys.argv,
             yeniden_etiketle="--yeniden-etiketle" in sys.argv)
