"""İş yürütücü — siteden başlatılan uçtan uca analizi çalıştırır.

Site (dashboard/app.py) analiz_isleri tablosuna 'bekliyor' durumunda bir satır ekler ve bu betiği arka planda başlatır.
Betik kuyruktaki işleri SIRAYLA (aynı anda tek iş: Amazon tarayıcı profili ve Claude hız sınırı paylaşılıyor) çalıştırır:

  1. tarama       python analiz/pazar_haritasi.py "<k>" --tara AliExpress="<İngilizce sorgu>"
  2. temizleme    python analiz/temizleme.py "<k>" [--tanim "<kapsam>"]
  3. ajan         python ai_agent/arastirma_ajani.py "<k>"
  4. müşteri sesi python analiz/musteri_sesi.py "<k>"
  5. satıcı       python analiz/satici.py "<k>"
  6. fırsat       analiz.firsat.analiz_et (LLM yok)

Yeni analiz kodu YOK: elle çalıştırdığımız komutların aynısı. Her adımdan sonra sonuç veritabanından doğrulanır
(çıkış kodu yetmez: kota/503 durumunda komutlar kaydettiğini bırakıp 0 ile çıkar). Eksik kalırsa bekleyip yeniden
dener; komutlar kaldığı yerden devam eder. Çıktılar data/is_gunlukleri/is_<id>.log dosyasına yazılır.

  python analiz\\is_yurutucu.py      # kuyruktaki işleri çalıştır (site bunu kendisi başlatır)
"""
import datetime
import os
import subprocess
import sys
import time

from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import (Session, AnalizIsi, AjanCalismasi, RakipSecimi, YorumEtiketi, SaticiEtiketi, engine,
                             init_db, kategori_al)

PY = sys.executable
GUNLUK_KLASORU = os.path.join(BASE_DIR, "data", "is_gunlukleri")
KILIT = 443_2026  # PostgreSQL danışma kilidi: aynı anda tek yürütücü
BEKLEME_SN = 120

ADIMLAR = [
    ("tarama", "Pazar taraması", "5 platformda ürün, fiyat, puan ve talep"),
    ("temizleme", "Temizleme", "Alakasız ürünleri ve renk varyantlarını ayıklama"),
    ("ajan", "Ürün seçimi", "Yapay zekâ ajanı incelenecek ürünleri seçip yorumlarını topluyor"),
    ("kapsam", "Kapsam doğrulama", "Seçilen ürünler yorumlarıyla kapsama uyuyor mu"),
    ("musteri_sesi", "Müşteri sesi", "Konu keşfi ve yorum etiketleme"),
    ("satici", "Satıcı analizi", "Satıcı ve gönderim deneyimi taraması"),
    ("firsat", "Fırsat skoru", "Boşlukların hesaplanması"),
]


class Sorgu(BaseModel):
    sorgu: str


# ---------------------------------------------------------------- yardımcılar
def _guncelle(is_id, **alanlar):
    s = Session()
    try:
        isi = s.get(AnalizIsi, is_id)
        for k, v in alanlar.items():
            setattr(isi, k, v)
        s.commit()
    finally:
        s.close()


def _mesaj(is_id, anahtar, metin):
    s = Session()
    try:
        isi = s.get(AnalizIsi, is_id)
        isi.mesajlar = {**(isi.mesajlar or {}), anahtar: metin}
        s.commit()
    finally:
        s.close()


def _komut(gunluk, *arg):
    """Mevcut bir komut satırı aracını çalıştırır; çıktısını iş günlüğüne ekler. Döner: çıkış kodu."""
    with open(gunluk, "a", encoding="utf-8") as f:
        f.write(f"\n$ python {' '.join(arg)}   [{datetime.datetime.now():%H:%M:%S}]\n")
        f.flush()
        ortam = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        return subprocess.run([PY, *arg], cwd=BASE_DIR, stdout=f, stderr=subprocess.STDOUT, env=ortam).returncode


def _aliexpress_sorgusu(kategori, tanim=None):
    """AliExpress (İngiltere teslimatı) İngilizce arama ister. Tek kısa LLM isteği; olmazsa kategori adı.
    Kapsam verildiyse sorguya yansır (ör. "bisiklet" + "vitessiz" → "single speed bike", "mountain bike" değil)."""
    try:
        from analiz.llm import json_iste, HAFIF_ONCE
        cevap = json_iste(f"Türkçe ürün kategorisi: {kategori}" + (f"\nKapsam: {tanim}" if tanim else ""),
                          Sorgu, sistem="Bu Türkçe ürün kategorisini AliExpress'te aranacak kısa, doğal bir İngilizce "
                                        "alışveriş sorgusuna çevir (2–4 kelime, marka yok). Kapsam verildiyse sorgu o kapsamdaki "
                                        "ürünleri bulsun. Yalnızca sorguyu ver.",
                          modeller=HAFIF_ONCE)
        return cevap.sorgu.strip()[:120] or kategori
    except Exception:
        return kategori


# ---------------------------------------------------------------- doğrulamalar (veritabanından)
def _tarama_tamam(kategori, baslangic):
    with engine.connect() as c:
        return c.exec_driver_sql(
            """SELECT count(DISTINCT t.platform_id), count(s.urun_id) FROM pazar_taramalari t
               JOIN kategoriler k USING (kategori_id) LEFT JOIN tarama_sonuclari s USING (tarama_id)
               WHERE k.ad = %s AND t.tarih >= %s""", (kategori, baslangic)).one()


def _temizlik_eksik(kategori):
    from scrapers.platformlar import guncel_tarama
    s = Session()
    try:
        urunler = guncel_tarama(s, kategori)
        return sum(u.ilgili is None for u in urunler), sum(u.ilgili is False for u in urunler), len(urunler)
    finally:
        s.close()


def _ajan_sonucu(kategori, baslangic):
    s = Session()
    try:
        kat = kategori_al(s, kategori, olustur=False)
        c = (s.query(AjanCalismasi).filter(AjanCalismasi.kategori_id == kat.kategori_id,
                                           AjanCalismasi.baslangic >= baslangic,
                                           AjanCalismasi.yorum_cekildi.is_(True))
             .order_by(AjanCalismasi.baslangic.desc()).first())
        if not c:
            return None
        rakip = s.query(RakipSecimi).filter_by(calisma_id=c.calisma_id).count()
        return (c.calisma_id, rakip) if rakip else None
    finally:
        s.close()


def _kapsam_durumu(kategori):
    """Son ajan çalıştırması için kapsam doğrulama sayıları (seçilen, denetlenen, uygun/belirsiz/disinda)."""
    from collections import Counter
    from config.database import KapsamKontrolu
    from analiz.musteri_sesi import orneklem
    s = Session()
    try:
        calisma, urunler, _ = orneklem(s, kategori, kapsam_disini_cikar=False)
        kararlar = Counter(k.karar for k in s.query(KapsamKontrolu).filter_by(calisma_id=calisma.calisma_id))
        return {"calisma_id": calisma.calisma_id, "secilen": len(urunler), "denetlenen": sum(kararlar.values()),
                "uygun": kararlar["uygun"], "belirsiz": kararlar["belirsiz"], "disinda": kararlar["disinda"]}
    except SystemExit:
        return None
    finally:
        s.close()


def _etiket_durumu(kategori, tablo):
    """(etiketli, toplam) — en son ajan çalıştırmasının örneklem yorumları için."""
    from analiz.musteri_sesi import orneklem, aktif_liste
    s = Session()
    try:
        _, _, yorumlar = orneklem(s, kategori)
        idler = [y.yorum_id for y in yorumlar]
        if tablo == "musteri_sesi":
            liste = aktif_liste(s, kategori_al(s, kategori, olustur=False).kategori_id)
            if not liste:
                return 0, len(idler)
            n = s.query(YorumEtiketi).filter(YorumEtiketi.liste_id == liste.liste_id,
                                             YorumEtiketi.yorum_id.in_(idler)).count()
        else:
            n = s.query(SaticiEtiketi).filter(SaticiEtiketi.yorum_id.in_(idler)).count()
        return n, len(idler)
    except SystemExit:
        return 0, 0
    finally:
        s.close()


# ---------------------------------------------------------------- tek iş
def calistir(is_id):
    s = Session()
    isi = s.get(AnalizIsi, is_id)
    k, tanim, sorgu = isi.kategori, isi.tanim, isi.aliexpress_sorgu
    kapsam_degisti = isi.kapsam_degisti  # kullanıcı kapsamı değiştirdi: tüm ürünler yeni tanıma göre temizlenir
    # Yarıda kalmış iş (sunucu/yürütücü yeniden başladı): tamamlanan adımlar atlanır, kaldığı adımdan devam eder
    baslangic, tamam = isi.baslangic or datetime.datetime.now(), isi.adim
    s.close()
    os.makedirs(GUNLUK_KLASORU, exist_ok=True)
    gunluk = os.path.join(GUNLUK_KLASORU, f"is_{is_id}.log")
    _guncelle(is_id, durum="calisiyor", baslangic=baslangic, hata=None, gunluk_yolu=os.path.relpath(gunluk, BASE_DIR))
    if tamam:
        with open(gunluk, "a", encoding="utf-8") as f:
            f.write(f"\n=== Devam ediliyor: {tamam}/6 adım tamamdı [{datetime.datetime.now():%H:%M:%S}] ===\n")

    def hata(metin):
        _guncelle(is_id, durum="hata", hata=metin, bitis=datetime.datetime.now())
        return False

    # 1. tarama
    if tamam < 1:
        if not sorgu:
            sorgu = _aliexpress_sorgusu(k, tanim)
            _guncelle(is_id, aliexpress_sorgu=sorgu)
        _komut(gunluk, "analiz/pazar_haritasi.py", k, "--tara", f"AliExpress={sorgu}")
        platform, urun = _tarama_tamam(k, baslangic)
        if not urun:
            return hata("Hiçbir platformdan ürün gelmedi. İnternet bağlantısını ya da kategori adını kontrol edin.")
        _mesaj(is_id, "tarama", f"{platform} platformda {urun} ürün (AliExpress sorgusu: “{sorgu}”)")
        _guncelle(is_id, adim=1)

    # 2. temizleme (kapsam verildiyse kaydedilir; LLM yoğunsa yeniden denenir)
    if tamam < 2:
        for deneme in range(3):
            _komut(gunluk, "analiz/temizleme.py", k,
                   *(["--tanim", tanim or "", "--kapsam-degisti"] if kapsam_degisti and deneme == 0
                     else (["--tanim", tanim] if tanim else [])))
            eksik, elenen, toplam = _temizlik_eksik(k)
            if not eksik:
                break
            time.sleep(BEKLEME_SN)
        if eksik:
            return hata(f"Temizleme tamamlanamadı ({eksik} ürün kontrol edilemedi; Claude hız sınırı ya da bakiye sorunu).")
        _mesaj(is_id, "temizleme", f"{toplam} üründen {elenen} tanesi kapsam dışı bulundu ve ayrıldı")
        _guncelle(is_id, adim=2)

    # 3. ajan (önce bu iş başladıktan sonra tamamlanmış bir çalıştırma var mı bakılır)
    if tamam < 3:
        sonuc = _ajan_sonucu(k, baslangic)
        for deneme in range(2):
            if sonuc:
                break
            _komut(gunluk, "ai_agent/arastirma_ajani.py", k)
            sonuc = _ajan_sonucu(k, baslangic)
            if not sonuc:
                time.sleep(BEKLEME_SN)
        if not sonuc:
            return hata("Ajan rakip seçemedi (Claude hız sınırı ya da bakiye sorunu). Daha sonra “Yeniden tara” ile deneyin.")
        _mesaj(is_id, "ajan", f"{sonuc[1]} ürün seçildi, yorumları toplandı (ajan çalıştırması #{sonuc[0]})")
        _guncelle(is_id, adim=3)

    # 4. kapsam doğrulama: yorumlarıyla kapsam dışı çıkan ürün elenir, ajan yerine başkasını seçer (en fazla 2 tur)
    if tamam < 4:
        for tur in range(3):
            for deneme in range(3):
                _komut(gunluk, "analiz/kapsam.py", k)
                d = _kapsam_durumu(k)
                if d and d["denetlenen"] >= d["secilen"]:
                    break
                time.sleep(BEKLEME_SN)
            if not d or d["denetlenen"] < d["secilen"]:
                return hata("Kapsam doğrulaması tamamlanamadı (Claude hız sınırı ya da bakiye sorunu). “Yeniden tara” ile "
                            "kaldığı yerden devam eder.")
            if not d["disinda"] or tur == 2:
                break
            _mesaj(is_id, "kapsam", f"{d['disinda']} ürün yorumlarına göre kapsam dışı; ajan yerine yenisini seçiyor")
            onceki = d["calisma_id"]
            _komut(gunluk, "ai_agent/arastirma_ajani.py", k)
            if (_ajan_sonucu(k, baslangic) or (onceki,))[0] == onceki:
                break  # yeni seçim yapılamadı: kapsam dışılar yalnızca örneklemden çıkarılır
        _mesaj(is_id, "kapsam", f"{d['secilen']} üründen {d['disinda']} tanesi kapsam dışı (çıkarıldı), "
                                f"{d['belirsiz']} tanesinin kapsamı belirsiz, {d['uygun']} tanesi uygun")
        _guncelle(is_id, adim=4)

    # 5–6. müşteri sesi ve satıcı: kaldığı yerden devam eder; eksik kalırsa bekleyip yeniden dener
    for anahtar, betik, adim in (("musteri_sesi", "analiz/musteri_sesi.py", 5), ("satici", "analiz/satici.py", 6)):
        if tamam >= adim:
            continue
        for deneme in range(5):
            _komut(gunluk, betik, k)
            n, toplam = _etiket_durumu(k, anahtar)
            _mesaj(is_id, anahtar, f"{n}/{toplam} yorum analiz edildi")
            if toplam and n >= toplam:
                break
            time.sleep(BEKLEME_SN)
        if not toplam or n < toplam:
            return hata(f"{dict((a, b) for a, b, _ in ADIMLAR)[anahtar]} tamamlanamadı ({n}/{toplam}); Claude hız sınırı "
                        "ya da günlük kota bitti. “Yeniden tara” ile kaldığı yerden devam eder.")
        _guncelle(is_id, adim=adim)

    # 7. fırsat (hesap)
    from analiz.firsat import analiz_et
    try:
        a = analiz_et(k)
        ilk = next((x for x in a["genel"] if x["olumsuz"]), None)
        _mesaj(is_id, "firsat", f"En büyük fırsat: {ilk['konu']}" if ilk else "Belirgin bir şikâyet konusu yok")
    except SystemExit:
        return hata("Fırsat skoru hesaplanamadı.")
    # İngilizce arayüz için veri metinlerini (konu adları, alıntılar) çevir — başarısız olursa analiz yine biter,
    # site o metinleri Türkçe gösterir (web/ceviri_en.py ile sonradan tamamlanabilir).
    try:
        sys.path.insert(0, os.path.join(BASE_DIR, "web"))
        import ceviri_en
        ceviri_en.doldur([k], tur=1)
    except Exception as e:  # noqa: BLE001
        print(f"İngilizce çeviri atlandı: {e}")
    _guncelle(is_id, adim=len(ADIMLAR), durum="bitti", bitis=datetime.datetime.now())
    return True


def main():
    init_db()
    with engine.connect() as kilit:
        if not kilit.exec_driver_sql(f"SELECT pg_try_advisory_lock({KILIT})").scalar():
            return  # başka bir yürütücü zaten çalışıyor; o kuyruğu bitirecek
        try:
            while True:
                s = Session()
                isi = (s.query(AnalizIsi).filter_by(durum="bekliyor").order_by(AnalizIsi.olusturma).first())
                is_id = isi and isi.is_id
                s.close()
                if not is_id:
                    break
                try:
                    calistir(is_id)
                except Exception as e:  # beklenmeyen hata: iş 'hata' olur, kuyruk devam eder
                    _guncelle(is_id, durum="hata", hata=f"Beklenmeyen hata: {e}", bitis=datetime.datetime.now())
        finally:
            kilit.exec_driver_sql(f"SELECT pg_advisory_unlock({KILIT})")


if __name__ == "__main__":
    main()
