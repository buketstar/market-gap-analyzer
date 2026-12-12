"""Bir kategoride kaydedilen verinin elle doğrulanması için rapor.

Her ürün için linki, yorum sayısını, puan dağılımını ve rastgele örnek yorumları gösterir;
linki tarayıcıda açıp sitedeki yorumlarla karşılaştırarak scraper'ın doğru çalıştığını kontrol edebilirsiniz.
Ayrıca otomatik şüphe kontrolleri yapar (tekrar, eksik puan/tarih, arayüz metni, alakasız ürün).

Kullanım:
  python testler\\kontrol.py "maskara"                 # ürün başına 5 örnek yorum
  python testler\\kontrol.py "maskara" 10              # ürün başına 10 örnek yorum
  python testler\\kontrol.py "maskara" --disa-aktar    # TÜM yorumlar tam metin: Excel (CSV) + Obsidian kontrol notu
"""
import csv
import datetime
import os
import random
import re
import sys
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Urun, Yorum, Kategori, KategoriUrunu
from scrapers.yorum_filtresi import sade

# Yorum yerine sayfa arayüzünden metin alınmışsa bu ifadeler görünür
ARAYUZ_IFADELERI = ["sepete ekle", "kargo bedava", "taksit", "satıcıya sor", "tümünü gör", "http", "www.", "add to cart"]

def disa_aktar(session, kategori, urunler):
    """Kategorideki tüm yorumları tam metinle yazar: testler/ciktilar/<kategori>.csv ve Obsidian kontrol notu."""
    satirlar = []
    for urun in urunler:
        for y in session.query(Yorum).filter_by(urun_id=urun.urun_id).order_by(Yorum.yorum_id).all():
            satirlar.append((urun, y))

    klasor = os.path.join(BASE_DIR, "testler", "ciktilar")
    os.makedirs(klasor, exist_ok=True)
    csv_yolu = os.path.join(klasor, f"{kategori}.csv")
    with open(csv_yolu, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel Türkçe karakterleri doğru açar
        yazici = csv.writer(f, delimiter=";")
        yazici.writerow(["Platform", "Ürün", "Link", "Puan", "Tarih", "Yorum", "Kontrol (doğru/yanlış)", "Not"])
        for urun, y in satirlar:
            yazici.writerow([urun.platform, urun.urun_adi, urun.link, y.kullanici_puani, y.yorum_tarihi, y.yorum_metni, "", ""])

    not_yolu = os.path.join(BASE_DIR, "notlar", "04 Testler", f"Yorum kontrolü - {kategori}.md")
    with open(not_yolu, "w", encoding="utf-8") as f:
        f.write(f"---\ntags: [test, kontrol]\nkategori: {kategori}\nolusturma: {datetime.date.today()}\n---\n")
        f.write(f"# Yorum kontrolü — {kategori}\n\n")
        f.write("Her yorumu linkteki ürün sayfasında **Ctrl+F** ile ara; metin, puan ve tarih aynıysa kutuyu işaretle. "
                "Farklıysa kutunun yanına ne gördüğünü yaz. Yöntem: [[Veri doğrulama yöntemi]]\n\n")
        f.write(f"*Bu not `python testler\\kontrol.py \"{kategori}\" --disa-aktar` ile üretildi; "
                "tekrar üretilirse işaretler silinir.*\n")
        for urun in urunler:
            yorumlar = [y for u, y in satirlar if u.urun_id == urun.urun_id]
            f.write(f"\n## {urun.platform} — {urun.urun_adi}\n[Ürün sayfası]({urun.link}) · {len(yorumlar)} yorum\n\n")
            for y in yorumlar:
                metin = " ".join(y.yorum_metni.split())
                f.write(f"- [ ] **{y.kullanici_puani}★** · {y.yorum_tarihi} — {metin}\n")
    print(f"\n📄 {len(satirlar)} yorum dışa aktarıldı:\n   Excel   : {csv_yolu}\n   Obsidian: {not_yolu}")


disa = "--disa-aktar" in sys.argv
argumanlar = [a for a in sys.argv[1:] if a != "--disa-aktar"]
kategori = argumanlar[0] if len(argumanlar) > 0 else "maskara"
ornek_sayisi = int(argumanlar[1]) if len(argumanlar) > 1 else (0 if disa else 5)
random.seed(42)  # aynı komut aynı örnekleri gösterir

session = Session()
# Pazar taraması yorumsuz ürünleri de kategoriye ekliyor; burada yalnızca yorumu çekilmiş ürünler kontrol edilir
urunler = sorted((u for u in session.query(Urun).join(KategoriUrunu, KategoriUrunu.urun_id == Urun.urun_id)
                  .join(Kategori, Kategori.kategori_id == KategoriUrunu.kategori_id).filter(Kategori.ad == kategori)
                  if session.query(Yorum).filter_by(urun_id=u.urun_id).first()),
                 key=lambda u: (u.platform, u.urun_id))
if not urunler:
    sys.exit(f"'{kategori}' kategorisinde ürün yok. Önce: python testler\\platform_testi.py \"{kategori}\" 15")
if disa:
    disa_aktar(session, kategori, urunler)

uyarilar = []
for urun in urunler:
    yorumlar = session.query(Yorum).filter_by(urun_id=urun.urun_id).all()
    dagilim = Counter(y.kullanici_puani for y in yorumlar)
    tarihler = sorted(y.yorum_tarihi for y in yorumlar if y.yorum_tarihi)

    print("\n" + "=" * 90)
    print(f"[{urun.urun_id}] {urun.platform} — {urun.urun_adi[:75]}")
    print(f"Link   : {urun.link}")
    print(f"Yorum  : {len(yorumlar)}   Puan dağılımı: {dict(sorted(dagilim.items(), key=lambda x: x[0] or 0))}")
    print(f"Tarih  : {tarihler[0] if tarihler else '-'}  →  {tarihler[-1] if tarihler else '-'}")
    print("-" * 90)
    for y in random.sample(yorumlar, min(ornek_sayisi, len(yorumlar))):
        print(f"  ({y.kullanici_puani}★, {y.yorum_tarihi}) {y.yorum_metni[:150]}")

    # Otomatik şüphe kontrolleri
    etiket = f"[{urun.urun_id}] {urun.platform}"
    tekrar = [m for m, n in Counter(y.yorum_metni for y in yorumlar).items() if n > 1]
    if tekrar:
        uyarilar.append(f"{etiket}: {len(tekrar)} yorum birden fazla kez kayıtlı")
    if dagilim.get(None):
        uyarilar.append(f"{etiket}: {dagilim[None]} yorumun puanı yok")
    eksik_tarih = sum(1 for y in yorumlar if not y.yorum_tarihi)
    if eksik_tarih:
        uyarilar.append(f"{etiket}: {eksik_tarih} yorumun tarihi yok")
    for y in yorumlar:
        kucuk = y.yorum_metni.lower()
        bulunan = [i for i in ARAYUZ_IFADELERI if i in kucuk]
        if bulunan:
            uyarilar.append(f"{etiket}: arayüz metni olabilir {bulunan}: {y.yorum_metni[:60]}")
    # Linkten türetilen adlarda Türkçe karakter yok ("kulaklik"); karşılaştırmayı karakterden bağımsız yap
    kategori_kelimeleri = set(re.findall(r"\w+", sade(kategori)))
    if not any(k in sade(urun.urun_adi) for k in kategori_kelimeleri):
        uyarilar.append(f"{etiket}: ürün adında '{kategori}' geçmiyor — alakalı mı? ({urun.urun_adi[:50]})")

print("\n" + "=" * 90)
print(f"ÖZET: {len(urunler)} ürün, {sum(session.query(Yorum).filter_by(urun_id=u.urun_id).count() for u in urunler)} yorum, "
      f"platformlar: {', '.join(sorted({u.platform for u in urunler}))}")
print("Otomatik kontroller:" if uyarilar else "Otomatik kontroller: sorun bulunmadı.")
for u in uyarilar:
    print(f"  ⚠️  {u}")
session.close()
