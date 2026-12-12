"""Claude ile yapılandırılmış (JSON) çıktı alma: projedeki tüm yapay zekâ çağrıları buradan geçer.

- Model: Claude Haiku 5.5 (claude-haiku-5-5). Anahtar .env dosyasındaki ANTHROPIC_API_KEY'den okunur.
- Her istekte zaman aşımı var; 429 (hız sınırı) / 5xx hatalarında SDK artan sürelerle kendisi tekrar dener.
- Bakiye bittiyse ya da hız sınırı tekrar denemelere rağmen sürüyorsa KotaBitti verilir
  (çağıran ilerlemeyi kaydedip durur, sonra kalınan yerden devam edilir).
- Her başarılı istek llm_istekleri tablosunda sayılır (gün × model).
- Cevap Pydantic şemasıyla doğrulanır (structured outputs); model şemaya uymayan cevap veremez.
"""
import os

import anthropic
from dotenv import load_dotenv
from pydantic import BaseModel, create_model

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

CLAUDE_MODEL = "claude-haiku-5-5"
# Eski çağıranlarla uyum için (model sırası listeleri): artık tek model var
MODELLER = [CLAUDE_MODEL]
HAFIF_ONCE = [CLAUDE_MODEL]
ZAMAN_ASIMI_SN = 180
TEKRAR_DENEME = 6           # SDK'nın 429/5xx için üstel bekleyerek yeniden deneme sayısı

_istemci = None


class KotaBitti(RuntimeError):
    """Bakiye bitti ya da hız sınırı geçmiyor. Çağıran ilerlemeyi kaydedip durmalı."""


def istemci():
    global _istemci
    if _istemci is None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError(".env dosyasında ANTHROPIC_API_KEY bulunamadı.")
        _istemci = anthropic.Anthropic(timeout=ZAMAN_ASIMI_SN, max_retries=TEKRAR_DENEME)
    return _istemci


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


def _cagir(fonksiyon, **istek):
    """İsteği atar; bakiye/hız sınırı sorunlarını KotaBitti'ye çevirir."""
    try:
        cevap = fonksiyon(model=CLAUDE_MODEL, **istek)
    except anthropic.RateLimitError as e:
        raise KotaBitti(f"Claude hız sınırı {TEKRAR_DENEME} denemede geçmedi: {e.message[:120]}") from e
    except anthropic.BadRequestError as e:
        if "credit" in str(e).lower():
            raise KotaBitti("Anthropic hesabında bakiye kalmadı (console.anthropic.com → Billing).") from e
        raise
    _say(CLAUDE_MODEL)
    return cevap


def mesaj(**istek):
    """messages.create sarmalayıcısı (ajan döngüsü için: araçlı serbest sohbet turu)."""
    return _cagir(istemci().messages.create, **istek)


def json_iste(prompt, sema, sistem=None, modeller=None, sessiz=False):
    """Modelden `sema` (Pydantic model ya da list[Model]) biçiminde cevap ister; doğrulanmış nesne döndürür.
    sessiz=True ise şemaya uymayan cevapta hata yerine None döner (paket atlanır, sonra tekrar denenir).
    modeller: eski imzayla uyum için, kullanılmıyor."""
    tek = isinstance(sema, type) and issubclass(sema, BaseModel)
    # list[Model] gibi şemalar tek bir nesne içine sarılır, cevapta geri açılır
    kalip = sema if tek else create_model("Sarmal", ogeler=(sema, ...))
    istek = dict(max_tokens=32000, output_format=kalip, messages=[{"role": "user", "content": prompt}])
    if sistem:
        istek["system"] = sistem
    cevap = _cagir(istemci().messages.parse, **istek)
    sonuc = cevap.parsed_output
    if sonuc is None:
        if sessiz:
            return None
        raise ValueError(f"Claude şemaya uygun cevap vermedi (stop_reason={cevap.stop_reason})")
    return sonuc if tek else sonuc.ogeler


claude_json_iste = json_iste  # deneme_claude.py ile uyum
