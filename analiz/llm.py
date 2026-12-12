"""Gemini ile yapılandırılmış (JSON) çıktı alma — projedeki tüm yapay zekâ çağrıları buradan geçer.

- Anahtar .env dosyasındaki GEMINI_API_KEY'den okunur.
- Her istekte zaman aşımı var (takılan istek programı kilitlemesin).
- 429 (dakikalık kota) / 503 (yoğunluk) hatalarında artan sürelerle bekleyip tekrar dener.
- GÜNLÜK kota dolduysa (ücretsiz kademe: gemini-3.5-flash günde 20 istek) beklemek işe yaramaz: o model bu
  çalıştırmada bir daha denenmez, yedeğe geçilir; hepsi bittiyse KotaBitti hatası verilir (çağıran ilerlemeyi
  kaydedip durur).
- Her başarılı istek llm_istekleri tablosunda sayılır (gün × model): kota bütçesini görmek için.
- Cevap Pydantic şemasıyla doğrulanır; model şemaya uymayan cevap veremez.
"""
import datetime
import json
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

# Model seçimi (2026-10-20 ölçümü, "TAMAM yaz" isteği, iki deneme):
#   gemini-3.5-flash 5,4 / 3,9 sn ✓ · gemini-flash-lite-latest 15,6 / 17,9 sn ✓
#   gemini-flash-latest, 3.7/3.8-flash: 45 sn zaman aşımı veya 503 · 3.5/3.1-flash-lite: 503 (yoğunluk)
# Ana model meşgulse beklemek yerine sıradaki modele geçilir.
MODELLER = ["gemini-3.5-flash", "gemini-flash-lite-latest"]
# Çok istek atan işler (toplu yorum etiketleme, ajan döngüsü) için: kotası küçük güçlü modeli harcamasın
HAFIF_ONCE = ["gemini-flash-lite-latest", "gemini-3.5-flash"]
ZAMAN_ASIMI_MS = 60_000
BEKLEME_SURELERI = [10, 30, 60, 120]  # 503 yoğunluğu gece dakikalarca sürebiliyor (2026-11-23)

_istemciler = {}            # anahtar sırası → genai.Client
_tukenen = set()            # bu çalıştırmada günlük kotası dolan (anahtar sırası, model) çiftleri


class KotaBitti(RuntimeError):
    """Tüm anahtarlarda tüm modellerin günlük kotası doldu. Çağıran ilerlemeyi kaydedip durmalı."""


def anahtarlar():
    """.env'deki Gemini anahtarları: GEMINI_API_KEY, GEMINI_API_KEY_2, GEMINI_API_KEY_3 … (bu sırayla).
    Ücretsiz kota PROJE başınadır: yedek anahtarlar farklı Google hesaplarından/projelerinden olmalı."""
    bulunan = []
    for ad, deger in os.environ.items():
        eslesme = re.fullmatch(r"GEMINI_API_KEY(?:_(\d+))?", ad)
        deger = (deger or "").strip().strip('"').strip("'")
        if eslesme and deger:
            bulunan.append((int(eslesme.group(1) or 1), deger))
    if not bulunan:
        raise RuntimeError(".env dosyasında GEMINI_API_KEY bulunamadı.")
    return [deger for _, deger in sorted(bulunan)]


def istemci(sira=0):
    """sira. anahtarın istemcisi (0 = GEMINI_API_KEY)."""
    if sira not in _istemciler:
        _istemciler[sira] = genai.Client(api_key=anahtarlar()[sira],
                                         http_options=types.HttpOptions(timeout=ZAMAN_ASIMI_MS))
    return _istemciler[sira]


def _gecici_hata(e):
    mesaj = str(e)
    return any(k in mesaj for k in ("429", "503", "504", "UNAVAILABLE", "RESOURCE_EXHAUSTED",
                                    "DEADLINE_EXCEEDED", "timed out", "Timeout"))


def _gunluk_kota(e):
    mesaj = str(e)
    return "429" in mesaj and ("PerDay" in mesaj or "per day" in mesaj)


def _say(model):
    """Başarılı isteği llm_istekleri tablosunda sayar (gün × model; tek sorguda artır-ya-da-ekle).
    Sayaç sorunu asıl işi durdurmaz."""
    try:
        from config.database import engine
        with engine.begin() as baglanti:
            baglanti.exec_driver_sql(
                "INSERT INTO llm_istekleri (gun, model, sayi) VALUES (current_date, %(model)s, 1) "
                "ON CONFLICT (gun, model) DO UPDATE SET sayi = llm_istekleri.sayi + 1", {"model": model})
    except Exception as e:
        print(f"  (istek sayacı yazılamadı: {type(e).__name__})")


def bugunku_kullanim():
    """{model: bugün atılan istek sayısı}"""
    from config.database import engine
    with engine.connect() as baglanti:
        return dict(baglanti.exec_driver_sql(
            "SELECT model, sayi FROM llm_istekleri WHERE gun = current_date ORDER BY model").fetchall())


def uret(contents, ayar, modeller=None):
    """generate_content'i yeniden deneme ve model yedeğiyle çağırır; ham cevabı döndürür.
    Sıra: her turda modeller listesi denenir; hepsi meşgulse bekleyip yeni tur.
    Bir anahtarda günlük kotası dolan model o anahtarda bir daha denenmez, sıradaki anahtara geçilir;
    hiçbir anahtarda kotası kalmayan model atlanır; hepsi dolduysa KotaBitti.
    Yoğunluk (503) anahtar değiştirmekle geçmez (Google tarafında, modele bağlı): bekleyip yeniden denenir."""
    son_hata = None
    sayi = len(anahtarlar())
    for tur in range(len(BEKLEME_SURELERI) + 1):
        for model in modeller or MODELLER:
            for sira in range(sayi):
                if (sira, model) in _tukenen:
                    continue
                try:
                    cevap = istemci(sira).models.generate_content(model=model, contents=contents, config=ayar)
                    _say(model)
                    return cevap
                except Exception as e:
                    if _gunluk_kota(e):
                        _tukenen.add((sira, model))
                        print(f"  ⛔ {model}: anahtar #{sira + 1} günlük ücretsiz kotası doldu"
                              + (", sıradaki anahtar deneniyor." if sira + 1 < sayi else "."))
                        continue
                    if not _gecici_hata(e):
                        raise
                    son_hata = e
                    print(f"  ⚠️  {model} meşgul/zaman aşımı: {str(e)[:70]}")
                    break  # yoğunluk modele bağlı: diğer anahtarlarla aynı modeli denemek boşuna, sıradaki modele geç
        if all((sira, m) in _tukenen for m in (modeller or MODELLER) for sira in range(sayi)):
            raise KotaBitti(f"{sayi} anahtarın hepsinde tüm modellerin günlük kotası doldu. "
                            "Yarın kalınan yerden devam edin (ya da .env'e GEMINI_API_KEY_<n> ekleyin).")
        if tur < len(BEKLEME_SURELERI):
            print(f"  Tüm modeller meşgul, {BEKLEME_SURELERI[tur]} sn bekleniyor...")
            time.sleep(BEKLEME_SURELERI[tur])
    raise son_hata


def json_iste(prompt, sema, sistem=None, modeller=None):
    """Modelden `sema` (Pydantic model ya da list[Model]) biçiminde cevap ister; doğrulanmış nesne döndürür.
    modeller: deneme sırası (varsayılan MODELLER; çok istekli işler için HAFIF_ONCE)."""
    if os.getenv("LLM_SAGLAYICI", "").lower() == "claude":
        return claude_json_iste(prompt, sema, sistem)
    ayar = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=sema,
        temperature=0,  # aynı girdiye aynı cevap: sonuçlar tekrarlanabilir olsun
        system_instruction=sistem,
    )
    cevap = uret(prompt, ayar, modeller)
    if cevap.parsed is None:
        raise ValueError(f"Model şemaya uygun cevap vermedi: {(cevap.text or '')[:200]}")
    return cevap.parsed


# --- Claude (Anthropic) yolu: deneme amaçlı ---
# .env'de LLM_SAGLAYICI=claude ise json_iste çağrıları Gemini yerine Claude Haiku 5.5'e gider.
# Anahtar .env'deki ANTHROPIC_API_KEY'den okunur (SDK kendisi okur). Ajan döngüsü (uret) Gemini'de kalır.
CLAUDE_MODEL = "claude-haiku-5-5"


def claude_json_iste(prompt, sema, sistem=None):
    """json_iste'nin Claude karşılığı: aynı Pydantic şemasıyla doğrulanmış nesne döndürür."""
    import anthropic
    from pydantic import BaseModel, create_model

    tek = isinstance(sema, type) and issubclass(sema, BaseModel)
    # list[Model] gibi şemalar tek bir nesne içine sarılır, cevapta geri açılır
    kalip = sema if tek else create_model("Sarmal", ogeler=(sema, ...))
    istek = dict(model=CLAUDE_MODEL, max_tokens=16000, output_format=kalip,
                 messages=[{"role": "user", "content": prompt}])
    if sistem:
        istek["system"] = sistem
    cevap = anthropic.Anthropic().messages.parse(**istek)
    sonuc = cevap.parsed_output
    if sonuc is None:
        raise ValueError(f"Claude şemaya uygun cevap vermedi (stop_reason={cevap.stop_reason})")
    _say(CLAUDE_MODEL)
    return sonuc if tek else sonuc.ogeler
