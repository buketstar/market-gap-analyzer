"""Desteklenen platformların tek listesi ve önbellekli erişim.

Ajan, main_scraper, canli_analiz ve testler platformlara bu dosyadaki fonksiyonlarla ulaşır:
  urun_ara(platform, sorgu, adet)               -> [{platform, baslik, link, puan, degerlendirme_sayisi, ...}]
  yorum_cek(url, hedef_yorum_sayisi, kategori)  -> {platform, link, urun_id, kaydedilen, elenen, hata, onbellek}
  pazar_tara(kategori, sorgular, adet)          -> Adım 1: pazar_taramalari + tarama_sonuclari
  guncel_tarama(session, kategori)              -> son taramanın ürünleri (PazarUrunu görünümüyle)

Önbellek: aynı arama veya aynı ürün tazelik süresi içinde tekrar istenirse siteye gidilmez,
veritabanındaki önceki sonuç döner. yenile=True ile zorla yeniden çekilir.

Her platform modülü üç fonksiyon sağlar:
  urun_ara(sorgu, adet) · kazimaya_basla(url, hedef_yorum_sayisi, kategori) · temel_link(url)
"""
import datetime
from urllib.parse import urlparse

from config.database import (Session, Urun, Yorum, AramaOnbellegi, Marka, PazarTaramasi, TaramaSonucu,
                             KategoriUrunu, platform_al, kategori_al, kategori_urunu_al)
from scrapers import trendyol_scraper, hepsiburada_scraper, amazon_scraper, n11_scraper, aliexpress_scraper
from scrapers.yorum_filtresi import sade

PLATFORMLAR = {
    "Trendyol": trendyol_scraper,
    "Hepsiburada": hepsiburada_scraper,
    "Amazon": amazon_scraper,
    "n11": n11_scraper,
    "AliExpress": aliexpress_scraper,
}

ALAN_ADLARI = {
    "trendyol.com": "Trendyol",
    "hepsiburada.com": "Hepsiburada",
    "amazon.com.tr": "Amazon",
    "n11.com": "n11",
    "aliexpress.com": "AliExpress",
    "aliexpress.us": "AliExpress",
}

# Ne kadar süre "güncel" sayılır?
# Arama sonuçları (hangi ürünler, kaç değerlendirme) daha hızlı değişir; yorumların genel tablosu yavaş değişir.
ARAMA_TAZELIK = datetime.timedelta(days=1)
YORUM_TAZELIK = datetime.timedelta(days=7)
# Yorumlar bu tarihten beri her sitede EN YENİ ÖNCE çekiliyor; daha önce çekilmiş ürünler önbellekten kullanılmaz
# (Trendyol eskiden puana göre sıralı çekiliyordu → olumluya yanlı).
EN_YENI_SIRALAMA_BASLANGICI = datetime.datetime(2026, 11, 30)


def platform_bul(url):
    """Linkin hangi platforma ait olduğunu döndürür; desteklenmiyorsa None."""
    alan = urlparse(url).netloc.lower()
    for anahtar, platform in ALAN_ADLARI.items():
        if alan == anahtar or alan.endswith("." + anahtar):
            return platform
    return None


def modul(platform):
    return PLATFORMLAR[platform]


def urun_ara(platform, sorgu, adet=5, yenile=False):
    """Platformda arama yapar. Aynı sorgu ARAMA_TAZELIK içinde arandıysa kayıtlı sonucu döndürür."""
    sorgu_anahtari = " ".join(sorgu.lower().split())
    session = Session()
    try:
        platform_id = platform_al(session, platform).platform_id
        if not yenile:
            kayit = (session.query(AramaOnbellegi)
                     .filter_by(platform_id=platform_id, sorgu=sorgu_anahtari)
                     .order_by(AramaOnbellegi.tarih.desc()).first())
            if kayit and datetime.datetime.now() - kayit.tarih < ARAMA_TAZELIK and len(kayit.sonuc) >= adet:
                print(f"  ♻️  {platform} araması önbellekten ({kayit.tarih:%Y-%m-%d %H:%M})")
                return kayit.sonuc[:adet]

        sonuclar = modul(platform).urun_ara(sorgu, adet=adet)
        if sonuclar:  # boş sonuç (engellenme olabilir) önbelleğe yazılmaz
            session.add(AramaOnbellegi(platform_id=platform_id, sorgu=sorgu_anahtari, sonuc=sonuclar))
            session.commit()
        return sonuclar
    finally:
        session.close()


# Marka değil, "markasız" anlamına gelen satıcı/platform etiketleri (n11 "Diğer", Trendyol "Genel Markalar")
MARKASIZ = {"genel markalar", "diğer", "diger", "markasız", "markasiz", "generic", "no brand", "oem"}


def _marka_id(session, ad):
    """Markayı bulur ya da ekler. Eşleştirme anahtarı sade(ad): büyük/küçük harf ve Türkçe harf farkı
    ("Dynamic" / "DYNAMIC" / "Dynamıc") aynı marka sayılır; markalar.ad_anahtar UNIQUE.
    Tablo oturum başına bir kez okunur."""
    if not ad or not ad.strip():
        return None
    ad = " ".join(ad.split())
    anahtar = sade(ad).strip()
    if anahtar in {sade(m) for m in MARKASIZ}:
        return None
    markalar = session.info.get("markalar")
    if markalar is None:
        markalar = {m.ad_anahtar: m.marka_id for m in session.query(Marka).all()}
        session.info["markalar"] = markalar
    if anahtar not in markalar:
        marka = Marka(marka_adi=ad, ad_anahtar=anahtar)
        session.add(marka)
        session.flush()
        markalar[anahtar] = marka.marka_id
    return markalar[anahtar]


class PazarUrunu:
    """Son taramadaki bir ürünün analiz görünümü: Urun (kimlik) + TaramaSonucu (o taramanın fiyat/puan/talebi)
    + KategoriUrunu (temizleme sonucu). Analiz kodu (temizleme, pazar haritası, ajan) tek nesneyle çalışır;
    temizleme alanları (ilgili, temizlik_notu, varyant_grubu, marka_id) yazılabilir ve ilgili tabloya gider."""

    def __init__(self, urun, sonuc, kategori_urunu):
        self.urun, self.sonuc, self.ku = urun, sonuc, kategori_urunu

    # kimlik
    urun_id = property(lambda s: s.urun.urun_id)
    urun_adi = property(lambda s: s.urun.urun_adi)
    link = property(lambda s: s.urun.link)
    platform = property(lambda s: s.urun.platform)
    guncellenme_tarihi = property(lambda s: s.urun.yorum_cekim_tarihi)
    # tarama görüntüsü
    mevcut_fiyat = property(lambda s: float(s.sonuc.fiyat) if s.sonuc.fiyat is not None else None)
    para_birimi = property(lambda s: s.sonuc.para_birimi)
    platform_puani = property(lambda s: float(s.sonuc.puan) if s.sonuc.puan is not None else None)
    degerlendirme_sayisi = property(lambda s: s.sonuc.degerlendirme_sayisi)
    satis_adedi = property(lambda s: s.sonuc.satis_adedi)

    # temizleme (yazılabilir)
    @property
    def marka_id(self):
        return self.urun.marka_id

    @marka_id.setter
    def marka_id(self, deger):
        self.urun.marka_id = deger

    @property
    def ilgili(self):
        return self.ku.ilgili

    @ilgili.setter
    def ilgili(self, deger):
        self.ku.ilgili = deger
        self.ku.kontrol_tarihi = datetime.datetime.now()

    @property
    def temizlik_notu(self):
        return self.ku.temizlik_notu

    @temizlik_notu.setter
    def temizlik_notu(self, deger):
        self.ku.temizlik_notu = deger

    @property
    def kapsam(self):
        return self.ku.kapsam

    @kapsam.setter
    def kapsam(self, deger):
        self.ku.kapsam = deger

    @property
    def varyant_grubu(self):
        """Temsilci urun_id; ürün kendi grubunun temsilcisiyse kendi id'si."""
        return self.ku.varyant_temsilcisi or self.urun.urun_id

    @varyant_grubu.setter
    def varyant_grubu(self, deger):
        self.ku.varyant_temsilcisi = None if deger in (None, self.urun.urun_id) else deger


def son_taramalar(session, kategori_id):
    """{platform_id: tarama_id} — kategorinin her platformdaki EN SON taraması."""
    son = {}
    for t in (session.query(PazarTaramasi).filter_by(kategori_id=kategori_id)
              .order_by(PazarTaramasi.platform_id, PazarTaramasi.tarih.desc())):
        son.setdefault(t.platform_id, t.tarama_id)
    return son


def guncel_tarama(session, kategori):
    """Kategorinin her platformdaki EN SON pazar taramasında görülen ürünleri [PazarUrunu] olarak döndürür.
    Eski taramalar silinmez (fiyat geçmişi için) ama haritaya ve temizlemeye girmez. Platform bazında:
    tek platform yeniden taranırsa diğerlerinin son taraması geçerli kalır."""
    kat = kategori_al(session, kategori, olustur=False)
    if kat is None:
        return []
    tarama_idler = list(son_taramalar(session, kat.kategori_id).values())
    satirlar = (session.query(TaramaSonucu, Urun, KategoriUrunu)
                .join(Urun, Urun.urun_id == TaramaSonucu.urun_id)
                .outerjoin(KategoriUrunu, (KategoriUrunu.kategori_id == kat.kategori_id)
                           & (KategoriUrunu.urun_id == Urun.urun_id))
                .filter(TaramaSonucu.tarama_id.in_(tarama_idler))
                .order_by(TaramaSonucu.tarama_id, TaramaSonucu.sira, Urun.urun_id).all())
    return [PazarUrunu(urun, sonuc, ku or kategori_urunu_al(session, kat.kategori_id, urun.urun_id))
            for sonuc, urun, ku in satirlar]


def _urun_kaydet(session, sonuc):
    """Arama sonucundaki ürünü linkiyle bulur ya da ekler; markayı günceller. Fiyat/puan ürüne değil taramaya yazılır."""
    urun = session.query(Urun).filter_by(link=sonuc["link"]).first()
    if urun is None:
        urun = Urun(urun_adi=sonuc["baslik"][:500], link=sonuc["link"],
                    platform_id=platform_al(session, sonuc["platform"]).platform_id)
        session.add(urun)
    if sonuc.get("marka"):
        urun.marka_id = _marka_id(session, sonuc["marka"]) or urun.marka_id
    session.flush()
    return urun


def pazar_tara(kategori, sorgular=None, adet=30, yenile=False):
    """Adım 1 — Pazar taraması: her platformda kategoriyi arar, ilk `adet` ürünü o anki fiyat/puan/talep
    görüntüsüyle bir pazar taraması olarak kaydeder. Yorum çekmez. sorgular: {platform: sorgu}
    (ör. AliExpress için İngilizce). Döner: {platform: [arama sonuçları]}"""
    sorgular = sorgular or {}
    sonuc = {}
    for platform in PLATFORMLAR:
        sorgu = sorgular.get(platform, kategori)
        print(f"🔎 {platform}: '{sorgu}' taranıyor...")
        urunler = urun_ara(platform, sorgu, adet=adet, yenile=yenile)
        if not urunler:
            # Engellenme vb.: tarama kaydı açılmaz, bu platformun önceki taraması geçerli kalır
            print(f"   ⚠️ {platform}: sonuç yok, önceki tarama korunuyor")
            sonuc[platform] = []
            continue
        session = Session()
        try:
            kat = kategori_al(session, kategori)
            tarama = PazarTaramasi(kategori_id=kat.kategori_id, platform_id=platform_al(session, platform).platform_id,
                                   sorgu=sorgu)
            session.add(tarama)
            session.flush()
            gorulen = set()
            for sira, u in enumerate(urunler, 1):
                urun = _urun_kaydet(session, u)
                if urun.urun_id in gorulen:
                    continue  # aynı ürün aramada iki kez çıktıysa ilk sırası geçerli
                gorulen.add(urun.urun_id)
                session.add(TaramaSonucu(tarama_id=tarama.tarama_id, urun_id=urun.urun_id, sira=sira,
                                         fiyat=u.get("fiyat"), para_birimi=u.get("para_birimi"), puan=u.get("puan"),
                                         degerlendirme_sayisi=u.get("degerlendirme_sayisi"),
                                         satis_adedi=u.get("satis_adedi")))
                kategori_urunu_al(session, kat.kategori_id, urun.urun_id)
            session.commit()
        finally:
            session.close()
        print(f"   {len(gorulen)} ürün kaydedildi")
        sonuc[platform] = urunler
    return sonuc


def yorum_cek(url, hedef_yorum_sayisi, kategori=None, yenile=False):
    """Ürünün yorumlarını çeker. Ürün YORUM_TAZELIK içinde çekildiyse ve yeterli yorumu varsa siteye gitmez.

    Yeterli yorum yoksa (ör. önce 15, şimdi 100 isteniyor) siteye gidilir; zaten kayıtlı yorumlar tekrar eklenmez.
    """
    platform = platform_bul(url)
    if not platform:
        return {"platform": None, "link": url, "kaydedilen": 0, "hata": f"Desteklenmeyen site: {urlparse(url).netloc}"}

    link = modul(platform).temel_link(url)
    mevcut = 0
    if link:
        session = Session()
        try:
            urun = session.query(Urun).filter_by(link=link).first()
            mevcut = session.query(Yorum).filter_by(urun_id=urun.urun_id).count() if urun else 0
            taze = (urun and urun.yorum_cekim_tarihi
                    and urun.yorum_cekim_tarihi >= EN_YENI_SIRALAMA_BASLANGICI
                    and datetime.datetime.now() - urun.yorum_cekim_tarihi < YORUM_TAZELIK)
            if taze and not yenile and mevcut >= hedef_yorum_sayisi:
                if kategori:
                    kategori_urunu_al(session, kategori_al(session, kategori).kategori_id, urun.urun_id)
                    session.commit()
                print(f"\n♻️  {platform}: önbellekten — {mevcut} yorum kayıtlı, "
                      f"son çekim {urun.yorum_cekim_tarihi:%Y-%m-%d %H:%M} (siteye gidilmedi)")
                return {"platform": platform, "link": link, "urun_adi": urun.urun_adi, "urun_id": urun.urun_id,
                        "kaydedilen": 0, "mevcut": mevcut, "elenen": 0, "hata": None, "onbellek": True}
        finally:
            session.close()

    # Hedef bir PENCEREDİR: sitedeki en yeni `hedef` yorum (kayıtlı olanlar pencereye sayılır, yeniden eklenmez;
    # bkz. ortak.yorumlari_kaydet). Analiz örneklemi de tarihe göre en yeni `hedef` yorumu alır (musteri_sesi.orneklem).
    if mevcut:
        print(f"  {mevcut} yorum zaten kayıtlı; en yeni {hedef_yorum_sayisi} yorum penceresi tamamlanacak.")
    ozet = modul(platform).kazimaya_basla(url, hedef_yorum_sayisi, kategori=kategori)
    ozet["onbellek"] = False
    ozet["mevcut"] = mevcut
    return ozet
