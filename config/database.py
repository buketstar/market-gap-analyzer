"""Veritabanı şeması — PostgreSQL (2026-11-23'te SQLite'tan taşındı ve normalize edildi).

Bağlantı .env'deki DATABASE_URL'den okunur (proje kullanıcısı market_gap; yönetici hesabı kullanılmaz).
Tasarım ve gerekçeler: notlar/01 Kararlar/PostgreSQL şeması.md

Akış ↔ tablolar:
  Adım 1 pazar taraması → pazar_taramalari + tarama_sonuclari (her taramanın anlık fiyat/puan/talep görüntüsü)
  Adım 2 temizleme      → kategori_urunleri (ürün × kategori: ilgili mi, varyant temsilcisi)
  Adım 4 ajan           → ajan_calismalari (+ JSONB günlük) + rakip_secimleri
  Adım 5 müşteri sesi   → konu_listeleri (sürümlü) + konular + yorum_etiketleri + yorum_konulari
"""
import datetime
import os

from dotenv import load_dotenv
from sqlalchemy import (Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index,
                        Integer, Numeric,
                        SmallInteger, String, Text, create_engine, func, text)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(".env dosyasında DATABASE_URL yok (ör. postgresql+psycopg://market_gap:...@localhost:5432/market_gap)")

Base = declarative_base()
simdi = datetime.datetime.now

SEGMENTLER = ("ekonomik", "orta", "premium")
DUYGULAR = ("olumlu", "olumsuz", "nötr")


# ---------------------------------------------------------------- referans tabloları
class Platform(Base):
    __tablename__ = "platformlar"
    platform_id = Column(Integer, primary_key=True)
    ad = Column(String(30), nullable=False, unique=True)          # Trendyol, Hepsiburada, Amazon, n11, AliExpress
    alan_adi = Column(String(60))
    para_birimi = Column(String(3))                                # aramada fiyatın geldiği para birimi


class Kategori(Base):
    __tablename__ = "kategoriler"
    kategori_id = Column(Integer, primary_key=True)
    ad = Column(String(100), nullable=False, unique=True)         # "termos bardak"
    tanim = Column(Text)                                           # kullanıcının kapsam kararı (temizleme prompt'una gider)
    olusturma = Column(DateTime, nullable=False, default=simdi)


class Marka(Base):
    __tablename__ = "markalar"
    marka_id = Column(Integer, primary_key=True)
    marka_adi = Column(String(100), nullable=False)
    ad_anahtar = Column(String(100), nullable=False, unique=True)  # Türkçe harf/büyük-küçük duyarsız (sade()): tekrar önler


# ---------------------------------------------------------------- ürünler ve yorumlar
class Urun(Base):
    """Bir platformdaki ürün — yalnızca kimlik. Fiyat/puan/talep taramaya göre değişir → tarama_sonuclari."""
    __tablename__ = "urunler"
    urun_id = Column(Integer, primary_key=True)
    platform_id = Column(Integer, ForeignKey("platformlar.platform_id"), nullable=False)
    marka_id = Column(Integer, ForeignKey("markalar.marka_id"))
    urun_adi = Column(String(500), nullable=False)
    link = Column(String(500), nullable=False, unique=True)
    yorum_cekim_tarihi = Column(DateTime)                          # yorumların siteden son çekildiği an (yorum önbelleği)
    olusturma = Column(DateTime, nullable=False, default=simdi)

    platform_kaydi = relationship("Platform", lazy="joined")
    marka = relationship("Marka")

    @property
    def platform(self):
        return self.platform_kaydi.ad if self.platform_kaydi else None


class Yorum(Base):
    __tablename__ = "yorumlar"
    yorum_id = Column(Integer, primary_key=True)
    urun_id = Column(Integer, ForeignKey("urunler.urun_id", ondelete="CASCADE"), nullable=False, index=True)
    yorum_metni = Column(Text, nullable=False)
    kullanici_puani = Column(SmallInteger, CheckConstraint("kullanici_puani BETWEEN 1 AND 5"))
    yorum_tarihi = Column(Date)
    cekilme_tarihi = Column(DateTime, nullable=False, default=simdi)

    urun = relationship("Urun")
    __table_args__ = (
        # Aynı ürüne aynı metin iki kez kaydedilmez (uzun metinde B-tree sınırı aşılmasın diye md5)
        Index("ux_yorum_urun_metin", "urun_id", func.md5(text("yorum_metni")), unique=True),
    )

    @property
    def platform(self):
        return self.urun.platform if self.urun else None


# ---------------------------------------------------------------- Adım 1: pazar taraması
class PazarTaramasi(Base):
    __tablename__ = "pazar_taramalari"
    tarama_id = Column(Integer, primary_key=True)
    kategori_id = Column(Integer, ForeignKey("kategoriler.kategori_id"), nullable=False)
    platform_id = Column(Integer, ForeignKey("platformlar.platform_id"), nullable=False)
    sorgu = Column(String(255), nullable=False)                    # kategori adı ya da platforma özel sorgu ("thermos mug")
    tarih = Column(DateTime, nullable=False, default=simdi)
    __table_args__ = (Index("ix_tarama_kategori_platform_tarih", "kategori_id", "platform_id", "tarih"),)


class TaramaSonucu(Base):
    """Taramada görülen ürünün o anki görüntüsü. Fiyat geçmişi = aynı ürünün tarama sonuçları (v_fiyat_gecmisi)."""
    __tablename__ = "tarama_sonuclari"
    tarama_id = Column(Integer, ForeignKey("pazar_taramalari.tarama_id", ondelete="CASCADE"), primary_key=True)
    urun_id = Column(Integer, ForeignKey("urunler.urun_id", ondelete="CASCADE"), primary_key=True, index=True)
    sira = Column(SmallInteger)                                    # arama sonucundaki sıra (1 = ilk)
    fiyat = Column(Numeric(12, 2))
    para_birimi = Column(String(3))
    puan = Column(Numeric(2, 1), CheckConstraint("puan BETWEEN 0 AND 5"))
    degerlendirme_sayisi = Column(Integer, CheckConstraint("degerlendirme_sayisi >= 0"))   # talep göstergesi
    satis_adedi = Column(Integer)                                  # yalnızca AliExpress

    tarama = relationship("PazarTaramasi")
    urun = relationship("Urun")


# ---------------------------------------------------------------- Adım 2: temizleme
class KategoriUrunu(Base):
    """Ürün × kategori. Aynı ürün farklı kategorilerin taramasında görülebilir; alakalılık ve varyant kararı
    kategoriye göredir."""
    __tablename__ = "kategori_urunleri"
    kategori_id = Column(Integer, ForeignKey("kategoriler.kategori_id", ondelete="CASCADE"), primary_key=True)
    urun_id = Column(Integer, ForeignKey("urunler.urun_id", ondelete="CASCADE"), primary_key=True)
    ilgili = Column(Boolean)                                       # None = henüz kontrol edilmedi; belirsiz → True
    kapsam = Column(String(10), CheckConstraint("kapsam IN ('uygun', 'belirsiz', 'disinda')"))  # temizleme kararı
    temizlik_notu = Column(String(255))                            # kararın gerekçesi (eskiden yalnızca elenenlerde)
    varyant_temsilcisi = Column(Integer, ForeignKey("urunler.urun_id"))  # renk/boy varyantıysa temsilci ürün; değilse NULL
    kontrol_tarihi = Column(DateTime)


class KapsamKontrolu(Base):
    """Kapsam doğrulama (analiz/kapsam.py): ajanın seçtiği ürün, başlığı VE yorumlarıyla kategori tanımına uyuyor mu?
    Başlıkta yazmayan özellik ("vitessiz") yorumlardan anlaşılabilir ("vitesler atlıyor"). 'disinda' kararı birebir
    alıntıyla doğrulanmış kanıt ister; kanıt doğrulanmazsa karar 'belirsiz' olur."""
    __tablename__ = "kapsam_kontrolleri"
    calisma_id = Column(Integer, ForeignKey("ajan_calismalari.calisma_id", ondelete="CASCADE"), primary_key=True)
    urun_id = Column(Integer, ForeignKey("urunler.urun_id", ondelete="CASCADE"), primary_key=True)
    karar = Column(String(10), CheckConstraint("karar IN ('uygun', 'belirsiz', 'disinda')"), nullable=False)
    gerekce = Column(String(500))
    kanit = Column(String(500))                                    # yorumdan birebir alıntı
    tanim = Column(Text)                                           # kararın verildiği kapsam tanımı (yeniden kullanım için)
    model = Column(String(60))
    tarih = Column(DateTime, nullable=False, default=simdi)


# ---------------------------------------------------------------- Adım 4: ajan
class AjanCalismasi(Base):
    __tablename__ = "ajan_calismalari"
    calisma_id = Column(Integer, primary_key=True)
    kategori_id = Column(Integer, ForeignKey("kategoriler.kategori_id"), nullable=False)
    baslangic = Column(DateTime, nullable=False, default=simdi)
    sure_sn = Column(Integer)
    adim_sayisi = Column(Integer)
    yorum_hedefi = Column(SmallInteger)
    yorum_cekildi = Column(Boolean, nullable=False, default=True)  # False = --sadece-secim denemesi
    kota_bitti = Column(Boolean, nullable=False, default=False)
    bitis_ozeti = Column(Text)
    gunluk = Column(JSONB)                                         # her araç çağrısı: düşünce, araç, argümanlar, sonuç

    kategori = relationship("Kategori")


class RakipSecimi(Base):
    __tablename__ = "rakip_secimleri"
    calisma_id = Column(Integer, ForeignKey("ajan_calismalari.calisma_id", ondelete="CASCADE"), primary_key=True)
    urun_id = Column(Integer, ForeignKey("urunler.urun_id"), primary_key=True)
    pazar = Column(String(15), CheckConstraint("pazar IN ('ana', 'uluslararasi')"), nullable=False)
    segment = Column(String(10), CheckConstraint("segment IN ('ekonomik', 'orta', 'premium')"), nullable=False)
    gerekce = Column(String(500))

    calisma = relationship("AjanCalismasi")
    urun = relationship("Urun")

    @property
    def segment_etiketi(self):
        """Rapor için: 'orta' ya da 'uluslararasi-orta'"""
        return self.segment if self.pazar == "ana" else f"uluslararasi-{self.segment}"


# ---------------------------------------------------------------- Adım 5: müşteri sesi
class KonuListesi(Base):
    """Bir konu keşfi sonucu (sürüm). Kategori başına tek aktif liste; eskiler ve etiketleri karşılaştırma için kalır."""
    __tablename__ = "konu_listeleri"
    liste_id = Column(Integer, primary_key=True)
    kategori_id = Column(Integer, ForeignKey("kategoriler.kategori_id"), nullable=False)
    model = Column(String(60))
    prompt_surumu = Column(String(20))                             # Prompt Günlüğü'ndeki sürüm: k1, k2…
    aktif = Column(Boolean, nullable=False, default=True)
    tarih = Column(DateTime, nullable=False, default=simdi)
    __table_args__ = (Index("ux_kategori_tek_aktif_liste", "kategori_id", unique=True,
                            postgresql_where=text("aktif")),)


class Konu(Base):
    __tablename__ = "konular"
    konu_id = Column(Integer, primary_key=True)
    liste_id = Column(Integer, ForeignKey("konu_listeleri.liste_id", ondelete="CASCADE"), nullable=False)
    ad = Column(String(60), nullable=False)
    aciklama = Column(String(300))
    __table_args__ = (Index("ux_konu_liste_ad", "liste_id", "ad", unique=True),)


class YorumEtiketi(Base):
    """Yorum düzeyindeki etiketler; konu listesine göredir (aynı yorum farklı listelerle ayrı etiketlenebilir).
    Satırı olan yorum o liste için etiketli sayılır → kota biterse kalınan yerden devam."""
    __tablename__ = "yorum_etiketleri"
    yorum_id = Column(Integer, ForeignKey("yorumlar.yorum_id", ondelete="CASCADE"), primary_key=True)
    liste_id = Column(Integer, ForeignKey("konu_listeleri.liste_id", ondelete="CASCADE"), primary_key=True)
    dil = Column(String(10))
    ceviri = Column(Text)
    urunle_ilgili = Column(Boolean)
    sikayet_turu = Column(ARRAY(String(10)), CheckConstraint("sikayet_turu <@ ARRAY['ürün','satıcı','kargo']::varchar[]"))
    acik_istek = Column(String(500))
    puan_celiskisi = Column(Boolean)
    model = Column(String(60))
    etiket_surumu = Column(String(10))                             # ETIKET_SISTEM prompt sürümü (e1, e2…)
    tarih = Column(DateTime, nullable=False, default=simdi)


class SaticiEtiketi(Base):
    """Satıcı ve gönderim deneyimi taraması (analiz/satici.py) — konu listesinden BAĞIMSIZ, sabit ve
    kategoriden bağımsız bir sınıflandırma; her yorum için bir satır."""
    __tablename__ = "satici_etiketleri"
    yorum_id = Column(Integer, ForeignKey("yorumlar.yorum_id", ondelete="CASCADE"), primary_key=True)
    degindi = Column(Boolean, nullable=False)                      # satıcı/gönderim sürecinden söz ediyor mu
    duygu = Column(String(10), CheckConstraint("duygu IN ('olumlu', 'olumsuz', 'nötr')"))
    sorunlar = Column(ARRAY(String(40)), nullable=False, default=list)
    olumlular = Column(ARRAY(String(40)), nullable=False, default=list)
    memnuniyetsizlik_kaynagi = Column(String(20), CheckConstraint(
        "memnuniyetsizlik_kaynagi IN ('yok', 'ürün', 'satıcı/gönderim', 'ikisi')"), nullable=False)
    puan_yonlendirme = Column(Boolean, nullable=False, default=False)  # "öne çıksın diye 5★", satıcı yıldız istedi
    kanit = Column(String(500))
    kanit_orijinal = Column(String(500))                           # çevrildiyse orijinal dildeki alıntı
    model = Column(String(60))
    surum = Column(String(10))
    tarih = Column(DateTime, nullable=False, default=simdi)


class YorumKonusu(Base):
    """Konu bazlı duygu (ABSA): yorumda değinilen bir konu, duygusu ve kısa kanıtı."""
    __tablename__ = "yorum_konulari"
    id = Column(Integer, primary_key=True)
    yorum_id = Column(Integer, ForeignKey("yorumlar.yorum_id", ondelete="CASCADE"), nullable=False, index=True)
    konu_id = Column(Integer, ForeignKey("konular.konu_id", ondelete="CASCADE"), nullable=False, index=True)
    duygu = Column(String(10), CheckConstraint("duygu IN ('olumlu', 'olumsuz', 'nötr')"), nullable=False)
    kanit = Column(String(500))
    kanit_orijinal = Column(String(500))                           # çevrildiyse orijinal dildeki alıntı (analiz/ceviri.py)

    konu = relationship("Konu")


# ---------------------------------------------------------------- Faz 5: elle etiket (F1 için altın standart)
class ElleEtiket(Base):
    """İnsanın kör etiketlediği yorum (modelin etiketlerini görmeden). Konu listesine göredir: model etiketleriyle
    (yorum_etiketleri) aynı liste üzerinden karşılaştırılır → analiz/degerlendirme.py"""
    __tablename__ = "elle_etiketler"
    yorum_id = Column(Integer, ForeignKey("yorumlar.yorum_id", ondelete="CASCADE"), primary_key=True)
    liste_id = Column(Integer, ForeignKey("konu_listeleri.liste_id", ondelete="CASCADE"), primary_key=True)
    etiketleyen = Column(String(60))
    urunle_ilgili = Column(Boolean, nullable=False)
    puan_celiskisi = Column(Boolean, nullable=False)
    sikayet_turu = Column(ARRAY(String(10)))
    notu = Column(String(500))
    tarih = Column(DateTime, nullable=False, default=simdi)


class ElleKonu(Base):
    __tablename__ = "elle_konular"
    yorum_id = Column(Integer, primary_key=True)
    liste_id = Column(Integer, primary_key=True)
    konu_id = Column(Integer, ForeignKey("konular.konu_id", ondelete="CASCADE"), primary_key=True)
    duygu = Column(String(10), CheckConstraint("duygu IN ('olumlu', 'olumsuz', 'nötr')"), nullable=False)
    __table_args__ = (
        # Etiket silinirse konuları da gitsin
        ForeignKeyConstraint(["yorum_id", "liste_id"],
                             ["elle_etiketler.yorum_id", "elle_etiketler.liste_id"],
                             ondelete="CASCADE"),
    )


# ---------------------------------------------------------------- web sitesi: analiz iş kuyruğu
class AnalizIsi(Base):
    """Siteden başlatılan uçtan uca analiz (tarama → temizleme → ajan → müşteri sesi → satıcı → fırsat).
    Site satırı ekler; analiz/is_yurutucu.py işleri sırayla çalıştırır ve ilerlemeyi buraya yazar."""
    __tablename__ = "analiz_isleri"
    is_id = Column(Integer, primary_key=True)
    kategori = Column(String(100), nullable=False)
    tanim = Column(Text)                                           # isteğe bağlı kapsam (temizlemeye gider)
    kapsam_degisti = Column(Boolean, nullable=False, default=False)  # True: tanim yeni kapsamdır ("" = kapsamı kaldır)
    aliexpress_sorgu = Column(String(120))                         # boşsa kategori adından İngilizceye çevrilir
    durum = Column(String(12), CheckConstraint("durum IN ('bekliyor', 'calisiyor', 'bitti', 'hata')"),
                   nullable=False, default="bekliyor")
    adim = Column(SmallInteger, nullable=False, default=0)        # tamamlanan adım sayısı
    mesajlar = Column(JSONB, nullable=False, default=dict)         # {adım_anahtarı: sonuç cümlesi}
    hata = Column(Text)
    olusturma = Column(DateTime, nullable=False, default=simdi)
    baslangic = Column(DateTime)
    bitis = Column(DateTime)
    gunluk_yolu = Column(String(300))                              # komut çıktılarının toplandığı dosya


# ---------------------------------------------------------------- yardımcı tablolar
class AramaOnbellegi(Base):
    __tablename__ = "arama_onbellegi"
    arama_id = Column(Integer, primary_key=True)
    platform_id = Column(Integer, ForeignKey("platformlar.platform_id"), nullable=False)
    sorgu = Column(String(255), nullable=False)
    sonuc = Column(JSONB, nullable=False)                          # urun_ara'nın döndürdüğü liste
    tarih = Column(DateTime, nullable=False, default=simdi)
    __table_args__ = (Index("ix_onbellek_platform_sorgu", "platform_id", "sorgu", "tarih"),)


class LlmIstegi(Base):
    """LLM kullanım sayacı: gün × model başarılı istek sayısı."""
    __tablename__ = "llm_istekleri"
    gun = Column(Date, primary_key=True)
    model = Column(String(60), primary_key=True)
    sayi = Column(Integer, nullable=False, default=0)


# ---------------------------------------------------------------- görünümler (dashboard)
GORUNUMLER = {
    # Her kategori × platformun EN SON taramasında görülen ürünler, o taramadaki değerleri ve temizleme sonucuyla
    "v_guncel_pazar": """
        SELECT k.ad AS kategori, p.ad AS platform, t.tarama_id, t.tarih AS tarama_tarihi,
               u.urun_id, u.urun_adi, m.marka_adi, s.sira, s.fiyat, s.para_birimi, s.puan,
               s.degerlendirme_sayisi, s.satis_adedi, ku.ilgili, ku.temizlik_notu, ku.varyant_temsilcisi
        FROM (SELECT DISTINCT ON (kategori_id, platform_id) * FROM pazar_taramalari
              ORDER BY kategori_id, platform_id, tarih DESC) t
        JOIN kategoriler k USING (kategori_id)
        JOIN platformlar p USING (platform_id)
        JOIN tarama_sonuclari s USING (tarama_id)
        JOIN urunler u ON u.urun_id = s.urun_id
        LEFT JOIN markalar m ON m.marka_id = u.marka_id
        LEFT JOIN kategori_urunleri ku ON ku.kategori_id = t.kategori_id AND ku.urun_id = u.urun_id""",
    "v_fiyat_gecmisi": """
        SELECT s.urun_id, u.urun_adi, p.ad AS platform, t.tarih, s.fiyat, s.para_birimi
        FROM tarama_sonuclari s JOIN pazar_taramalari t USING (tarama_id)
        JOIN urunler u ON u.urun_id = s.urun_id JOIN platformlar p ON p.platform_id = u.platform_id
        WHERE s.fiyat IS NOT NULL""",
    # Aktif konu listesine göre: kategori × konu × duygu sayıları
    "v_konu_ozeti": """
        SELECT k.ad AS kategori, ko.ad AS konu, yk.duygu, count(*) AS bahsedilme
        FROM yorum_konulari yk JOIN konular ko USING (konu_id)
        JOIN konu_listeleri l ON l.liste_id = ko.liste_id AND l.aktif
        JOIN kategoriler k ON k.kategori_id = l.kategori_id
        GROUP BY 1, 2, 3""",
}


engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
Session = sessionmaker(bind=engine)


def platform_al(session, ad):
    """Platform kaydı (adla); yoksa hata — platformlar sabit listedir (taşıma betiği ekler)."""
    platform = session.query(Platform).filter_by(ad=ad).first()
    if platform is None:
        raise ValueError(f"Bilinmeyen platform: {ad}")
    return platform


def kategori_al(session, ad, olustur=True):
    """Kategori kaydı (adla); olustur=True ise yoksa ekler."""
    ad = " ".join(ad.split())
    kategori = session.query(Kategori).filter_by(ad=ad).first()
    if kategori is None and olustur:
        kategori = Kategori(ad=ad)
        session.add(kategori)
        session.flush()
    return kategori


def kategori_urunu_al(session, kategori_id, urun_id):
    """Ürün × kategori satırı; yoksa ekler (ilgili=None: henüz temizlenmedi)."""
    ku = session.get(KategoriUrunu, (kategori_id, urun_id))
    if ku is None:
        ku = KategoriUrunu(kategori_id=kategori_id, urun_id=urun_id)
        session.add(ku)
        session.flush()
    return ku


def gorunumleri_olustur():
    with engine.begin() as baglanti:
        for ad, sorgu in GORUNUMLER.items():
            baglanti.exec_driver_sql(f"CREATE OR REPLACE VIEW {ad} AS {sorgu}")


def init_db(sessiz=True):
    """Eksik tabloları ve görünümleri oluşturur (var olanlara dokunmaz)."""
    Base.metadata.create_all(engine)
    with engine.begin() as baglanti:  # create_all var olan tabloya sütun eklemez
        baglanti.exec_driver_sql("ALTER TABLE yorum_etiketleri ADD COLUMN IF NOT EXISTS etiket_surumu VARCHAR(10)")
        baglanti.exec_driver_sql("ALTER TABLE kategori_urunleri ADD COLUMN IF NOT EXISTS kapsam VARCHAR(10)")
        baglanti.exec_driver_sql("ALTER TABLE analiz_isleri ADD COLUMN IF NOT EXISTS kapsam_degisti BOOLEAN NOT NULL "
                                 "DEFAULT FALSE")
        baglanti.exec_driver_sql("ALTER TABLE kapsam_kontrolleri ADD COLUMN IF NOT EXISTS tanim TEXT")
        baglanti.exec_driver_sql("ALTER TABLE yorum_konulari ADD COLUMN IF NOT EXISTS kanit_orijinal VARCHAR(500)")
        baglanti.exec_driver_sql("ALTER TABLE satici_etiketleri ADD COLUMN IF NOT EXISTS kanit_orijinal VARCHAR(500)")
        # Eski kayıtlar: ilgili → uygun/disinda (belirsiz ayrımı 2026-11-30'da geldi)
        baglanti.exec_driver_sql("UPDATE kategori_urunleri SET kapsam = CASE WHEN ilgili THEN 'uygun' ELSE 'disinda' END "
                                 "WHERE kapsam IS NULL AND ilgili IS NOT NULL")
    gorunumleri_olustur()
    if not sessiz:
        print(f"Veritabanı hazır: {engine.url.render_as_string(hide_password=True)}")


if __name__ == "__main__":
    init_db(sessiz=False)
