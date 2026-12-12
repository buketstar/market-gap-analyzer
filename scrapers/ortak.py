"""Tüm platform scraper'larının ortak kullandığı kayıt mantığı.

Her scraper yorumları (metin, puan, tarih) olarak üretir; filtreleme, tekrar kontrolü
ve veritabanına yazma burada tek yerden yapılır. Ajan da bu sayede her platformdan
aynı biçimde özet alır.
"""
import os
import re
import sys
import time
import datetime
from curl_cffi import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from config.database import Session, Yorum, Urun, platform_al, kategori_al, kategori_urunu_al
from scrapers.yorum_filtresi import icerikli_mi

BEKLEME_SURELERI = [15, 30, 60]


def istek_at(http, url, **kwargs):
    """GET isteği atar. Hız sınırı (429) veya geçici engelde (403/5xx) artan sürelerle bekleyip tekrar dener.
    Başarısızsa None döner."""
    kwargs.setdefault("timeout", 30)
    for deneme in range(len(BEKLEME_SURELERI) + 1):
        try:
            cevap = http.get(url, **kwargs)
        except Exception as e:
            print(f"  Bağlantı hatası: {e}")
            cevap = None
        if cevap is not None and cevap.status_code == 200:
            return cevap
        if cevap is not None and cevap.status_code not in (403, 429) and cevap.status_code < 500:
            print(f"  Sunucu {cevap.status_code} döndürdü.")
            return None
        if deneme == len(BEKLEME_SURELERI):
            break
        durum = cevap.status_code if cevap is not None else "bağlantı"
        print(f"  Sunucu {durum} döndürdü, {BEKLEME_SURELERI[deneme]} saniye bekleniyor...")
        time.sleep(BEKLEME_SURELERI[deneme])
    return None


def yeni_oturum():
    return requests.Session(impersonate="chrome120")


def sayfa_al(url, gerekli_metin, deneme=3, **kwargs):
    """Bazı siteler (n11/Cloudflare, Amazon) bot şüphesinde 200 koduyla doğrulama sayfası döndürüyor;
    hata kodu olmadığı için istek_at bunu fark edemez. Beklenen içerik gelene kadar yeni oturumla tekrar dener.
    (oturum, cevap) döner; başaramazsa (None, None)."""
    for i in range(deneme):
        http = yeni_oturum()
        cevap = istek_at(http, url, **kwargs)
        if cevap is not None and gerekli_metin in cevap.text:
            return http, cevap
        if i < deneme - 1:
            print(f"  Beklenen sayfa yerine doğrulama sayfası geldi, {5 * (i + 1)} saniye sonra tekrar deneniyor...")
            time.sleep(5 * (i + 1))
    return None, None


def yedekli(birincil, yedek):
    """Birincil kaynak hiç yorum vermezse yedek kaynağa geçer. İkisi de (metin, puan, tarih) üretir."""
    okunan = 0
    for kayit in birincil():
        okunan += 1
        yield kayit
    if okunan == 0:
        yield from yedek()


def fiyat_oku(metin):
    """Fiyat metnini sayıya çevirir; okunamazsa None.
    Türkçe biçim: '1.365,38 TL' -> 1365.38 · '1.099 TL' -> 1099.0 · '385,99' -> 385.99
    Makine biçimi (ld+json): '539.47' -> 539.47 — noktadan sonra 1–2 hane varsa nokta ondalıktır,
    3 hane varsa binlik ayırıcıdır ('1.099')."""
    if metin is None:
        return None
    if isinstance(metin, (int, float)):
        return float(metin)
    eslesme = re.search(r"\d[\d.]*(?:,\d+)?", str(metin))
    if not eslesme:
        return None
    sayi = eslesme.group(0)
    if "," not in sayi and re.fullmatch(r"\d+\.\d{1,2}", sayi):
        return float(sayi)
    return float(sayi.replace(".", "").replace(",", "."))


def ms_tarih(zaman_ms):
    """Milisaniye zaman damgası -> 'YYYY-AA-GG'"""
    if not zaman_ms:
        return None
    return datetime.datetime.fromtimestamp(zaman_ms / 1000).strftime("%Y-%m-%d")


def urun_kaydi_al(session, link, urun_adi, platform, kategori=None):
    """Ürünü linkine göre bulur, yoksa oluşturur. Kategori verilmişse ürünü o kategoriye bağlar (kategori_urunleri)."""
    urun = session.query(Urun).filter_by(link=link).first()
    if not urun:
        urun = Urun(urun_adi=(urun_adi or link)[:500], link=link, platform_id=platform_al(session, platform).platform_id)
        session.add(urun)
        session.flush()
    if kategori:
        kategori_urunu_al(session, kategori_al(session, kategori).kategori_id, urun.urun_id)
    session.commit()
    return urun


def _tarih(deger):
    """Scraper'ların 'YYYY-AA-GG' metnini tarihe çevirir; okunamazsa None."""
    try:
        return datetime.date.fromisoformat(str(deger)[:10]) if deger else None
    except ValueError:
        return None


def _puan(deger):
    """Yıldız puanı 1–5 tamsayı; aralık dışı/okunamayan → None (veritabanı CHECK kısıtı)."""
    try:
        puan = round(float(deger))
    except (TypeError, ValueError):
        return None
    return puan if 1 <= puan <= 5 else None


def yorumlari_kaydet(link, urun_adi, platform, yorum_kaynagi, hedef_yorum_sayisi, kategori=None):
    """yorum_kaynagi: (metin, puan, tarih) üreten bir iterable — kaynaklar EN YENİ ÖNCE sıralıdır (2026-11-30).
    Hedef bir PENCEREDİR: sitedeki en yeni `hedef` içerikli yorumun hepsi veritabanında olunca durur. Zaten kayıtlı
    yorum pencereye sayılır ama yeniden kaydedilmez; böylece yeniden taramada eski (ör. puana göre sıralı çekilmiş)
    yorumlar en yenilerin yerini tutmaz. Ajan için bir özet döndürür."""
    session = Session()
    ozet = {"platform": platform, "link": link, "urun_adi": urun_adi,
            "urun_id": None, "kaydedilen": 0, "zaten_kayitli": 0, "elenen": 0, "hata": None}
    try:
        urun = urun_kaydi_al(session, link, urun_adi, platform, kategori)
        ozet["urun_id"] = urun.urun_id

        for metin, puan, tarih in yorum_kaynagi:
            if ozet["kaydedilen"] + ozet["zaten_kayitli"] >= hedef_yorum_sayisi:
                break

            yorum_metni = " ".join((metin or "").split())
            if not yorum_metni:
                continue
            if not icerikli_mi(yorum_metni):
                ozet["elenen"] += 1
                print(f"  [elendi] ({puan}★) {yorum_metni[:70]}")  # filtrenin doğru çalıştığını kontrol edebilmek için
                continue
            if session.query(Yorum).filter_by(urun_id=urun.urun_id, yorum_metni=yorum_metni).first():
                ozet["zaten_kayitli"] += 1
                continue

            session.add(Yorum(
                urun_id=urun.urun_id,
                yorum_metni=yorum_metni,
                kullanici_puani=_puan(puan),
                yorum_tarihi=_tarih(tarih),
            ))
            session.commit()
            ozet["kaydedilen"] += 1

            onizleme = yorum_metni[:70] + "..." if len(yorum_metni) > 70 else yorum_metni
            print(f"  [{ozet['kaydedilen']}] ({puan}★) {onizleme}")

        # Önbellek bu zamana bakar: yakın zamanda çekilmiş ürün için siteye tekrar gidilmez
        urun.yorum_cekim_tarihi = datetime.datetime.now()
        session.commit()
        print(f"✅ {platform}: {ozet['kaydedilen']} yorum kaydedildi ({ozet['elenen']} içeriksiz yorum elendi).")
    except Exception as e:
        session.rollback()
        ozet["hata"] = str(e)
        print(f"❌ {platform} hata: {e}")
    finally:
        session.close()
    return ozet
