"""Site dili (Türkçe / İngilizce) — 2026-12-08, kullanıcı isteği: "web sitesinde İngilizce dil seçeneği olsun".

İki tür metin var:
  1. Sitenin kendi metinleri (başlık, eksen, açıklama, tablo sütunu): kodda yan yana yazılır → T("Konu", "Topic").
  2. Veriden gelen metinler (konu adları, müşteri alıntıları, kapsam gerekçeleri, kategori adları): bunlar analizle
     Türkçe üretilir. İngilizcesi data/ceviri_en.json önbelleğinden okunur → V("Malzeme Kalitesi").
     Önbellekte olmayan metin Türkçe kalır ve "eksik" listesine yazılır; web/ceviri_en.py eksikleri toplu
     (hafif modelle) çevirip önbelleğe ekler. Yeni analiz bitince iş yürütücüsü bunu kendisi çalıştırır.

Dil, isteğin ?dil=en parametresinden okunur (önyüz her API çağrısına ekler). İstek dışında (komut satırı) Türkçe.
"""
import json
import os
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONBELLEK = os.path.join(BASE_DIR, "data", "ceviri_en.json")

_kilit = threading.Lock()
_sozluk = None
_sozluk_zamani = None
EKSIK = set()  # bu süreçte İngilizcesi bulunamayan veri metinleri (ceviri_en.py toplar)

# Sabit sınıflar / segment adları: elle çevrildi (modele gerek yok, her yerde aynı karşılık)
SABIT = {
    "ekonomik": "budget", "orta": "mid-range", "premium": "premium", "uluslararası-orta": "international-mid",
    "uluslararasi-orta": "international-mid", "uluslararası-ekonomik": "international-budget",
    "uluslararası-premium": "international-premium",
    # satıcı taraması sınıfları (analiz/satici.py)
    "ilgisizlik ve iletişim": "unresponsive seller / poor communication",
    "yanlış veya eksik ürün": "wrong or missing item",
    "hasarlı veya kusurlu gönderim": "damaged or defective on arrival",
    "kullanılmış veya açılmış ürün": "used or opened item",
    "sahte ürün şüphesi": "suspected counterfeit",
    "özensiz paketleme": "careless packaging",
    "geç gönderim veya teslimat": "late shipping or delivery",
    "iade, değişim, garanti sorunu": "return, exchange or warranty issue",
    "ilanla uyumsuz ürün": "item not as described",
    "hızlı gönderim": "fast shipping", "özenli paketleme": "careful packaging",
    "iyi iletişim ve ilgi": "good communication", "hediye veya not": "gift or note",
    "sorun çözme": "problem solving", "ilanla birebir ürün": "item as described",
    # kapsam kararları
    "uygun": "in scope", "belirsiz": "unclear", "dışında": "out of scope", "dışında (çıkarıldı)": "out of scope (removed)",
    "kontrol edilmedi": "not checked", "denetlenmedi": "not checked yet",
    "Markasız": "Unbranded", "markasız": "unbranded",
}


def ingilizce_mi():
    try:
        from flask import has_request_context, request
        return has_request_context() and request.args.get("dil") == "en"
    except Exception:
        return False


def T(tr, en):
    """Sitenin kendi metni: iki dil kodda yan yana."""
    return en if ingilizce_mi() else tr


def _yukle():
    global _sozluk, _sozluk_zamani
    try:
        zaman = os.path.getmtime(ONBELLEK)
    except OSError:
        zaman = None
    if _sozluk is None or zaman != _sozluk_zamani:  # dosya güncellenince (yeni çeviriler) yeniden oku
        with _kilit:
            try:
                with open(ONBELLEK, encoding="utf-8") as f:
                    _sozluk = json.load(f)
            except (OSError, ValueError):
                _sozluk = {}
            _sozluk_zamani = zaman
    return _sozluk


def V(metin):
    """Veriden gelen metin: İngilizce istenmişse önbellekteki karşılığı (yoksa Türkçesi, eksik listesine yazılır)."""
    if not metin or not isinstance(metin, str) or not ingilizce_mi():
        return metin
    if metin in SABIT:
        return SABIT[metin]
    en = _yukle().get(metin)
    if en is None:
        EKSIK.add(metin)
        return metin
    return en


def kaydet(yeni):
    """{türkçe: ingilizce} önbelleğe eklenir."""
    with _kilit:
        try:
            with open(ONBELLEK, encoding="utf-8") as f:
                mevcut = json.load(f)
        except (OSError, ValueError):
            mevcut = {}
        mevcut.update(yeni)
        gecici = ONBELLEK + ".tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(mevcut, f, ensure_ascii=False, indent=0)
        os.replace(gecici, ONBELLEK)


def tablo(satirlar, basliklar, veri_sutunlari=()):
    """Tablo satırlarının sütun adlarını çevirir (basliklar: {tr: en}); veri_sutunlari'ndaki değerler V'den geçer."""
    if not ingilizce_mi():
        return satirlar
    return [{basliklar.get(k, k): (V(v) if k in veri_sutunlari else v) for k, v in r.items()} for r in satirlar]
