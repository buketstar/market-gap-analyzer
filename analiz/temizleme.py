"""Adım 2 — Temizleme: pazar taramasından gelen ürünleri analize hazırlar.

1. Varyant birleştirme (kural tabanlı, yapay zekâ yok): aynı platformda aynı değerlendirme sayısını ve puanı
   taşıyan, adının başı aynı ürünler aynı ürünün varyantlarıdır (renkler yorumları paylaşır). Birleştirilmezse
   talep birkaç kez sayılır. Örnek: Hepsiburada'da Stanley Aerolight'ın renkleri hep 2.136 değerlendirme.
2. Alakalılık + marka (Gemini, yapılandırılmış JSON): her platformun ürünleri tek istekte gönderilir; model her ürün
   için "bu kategoriye ait mi?", markası ve gerekçesini döndürür. Kelime eşleştirme bunu yapamıyor:
   n11'de "bebek alıştırma bardağı" içinde "bardak" geçtiği için termos sanılıyordu.

Kullanım:
  python analiz\\temizleme.py "termos bardak"            # yalnızca henüz kontrol edilmemiş ürünler
  python analiz\\temizleme.py "termos bardak" --yenile   # hepsini yeniden kontrol et
  python analiz\\temizleme.py "termos bardak" --rapor    # LLM'e gitmeden elenenleri ve varyantları göster
  python analiz\\temizleme.py "termos bardak" --tanim "Tek kişilik termoslar…"   # kategori kapsamını kaydet
"""
import os
import re
import sys
from collections import defaultdict
from typing import Literal, Optional

from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, init_db, kategori_al
from scrapers.yorum_filtresi import sade
from scrapers.platformlar import _marka_id, guncel_tarama
from analiz.llm import json_iste


class UrunKarari(BaseModel):
    id: int
    karar: Literal["uygun", "belirsiz", "disinda"]
    marka: Optional[str] = None
    neden: str


def _ad_kokü(ad, kelime=2):
    """Varyant karşılaştırması için adın ilk anlamlı kelimeleri: 'Stanley The Aerolight…' -> 'stanley the'"""
    return " ".join(re.findall(r"\w+", sade(ad))[:kelime])


def varyantlari_grupla(session, kategori):
    """Aynı ürünün varyantlarını aynı varyant_grubu'na koyar. Döner: birleştirilen ürün sayısı."""
    urunler = guncel_tarama(session, kategori)
    for u in urunler:
        u.varyant_grubu = u.urun_id
    gruplar = defaultdict(list)
    for u in urunler:
        # Az değerlendirmeli ürünlerde sayılar tesadüfen denk gelir (n11: 2 değerlendirmeli Cafe-To-Go ile
        # IceFlow birleşmişti); bu yüzden en az 10 değerlendirme ve adın ilk 3 kelimesinin aynı olması aranır.
        if u.degerlendirme_sayisi and u.degerlendirme_sayisi >= 10:
            gruplar[(u.platform, u.degerlendirme_sayisi, u.platform_puani, _ad_kokü(u.urun_adi, 3))].append(u)
    birlesen = 0
    for uyeler in gruplar.values():
        if len(uyeler) < 2:
            continue
        # Temsilci: yorumu çekilmiş olan (varsa), yoksa en küçük id
        temsilci = min(uyeler, key=lambda u: (u.guncellenme_tarihi is None, u.urun_id))
        for u in uyeler:
            u.varyant_grubu = temsilci.urun_id
        birlesen += len(uyeler) - 1
    return birlesen


SISTEM = (
    "Sen bir e-ticaret katalog uzmanısın. Sana bir ürün kategorisi ve arama sonuçlarından gelen ürün adları verilecek. "
    "Her ürün için karar ver:\n"
    "- karar: \"uygun\" / \"disinda\" / \"belirsiz\". Ürün bu kategorinin KENDİSİ değilse \"disinda\": aksesuar, "
    "yedek parça, set içindeki başka bir ürün türü veya farklı bir ürün türü (ör. ana ürünün yedek parçası, kılıfı, "
    "bakım malzemesi ya da adında kategori kelimesi geçen ama başka bir işe yarayan ürün). "
    "Aynı ürün türünden oluşan setler (ör. aynı üründen 3'lü set) ve kişiye özel baskılı olanlar uygundur. "
    "Kategori TANIMI verilmişse kesin kural odur, ona birebir uy. Tanımdaki bir koşul (ör. boyut, özellik, kullanım) "
    "ürün adında AÇIKÇA yazmıyorsa ve addan kesin çıkarılamıyorsa TAHMİN ETME, \"belirsiz\" de. Koşul adda açıkça "
    "karşılanıyorsa \"uygun\", açıkça çiğneniyorsa \"disinda\". "
    "Tanım yoksa kategori adını müşterinin İHTİYACI olarak yorumla: aynı kullanım amacına hizmet eden ve müşterinin "
    "birbirinin yerine alabileceği biçimler uygundur, ad kalıbına birebir uymasa da; kullanım amacı farklı olanlar "
    "\"disinda\".\n"
    "Ürün adı İngilizce veya başka dilde olabilir; anlamına göre karar ver.\n"
    "- marka: Ürün adından markayı çıkar (ör. 'STANLEY Classic…' -> 'Stanley'). Markasız / 'Genel Markalar' / belirsizse null.\n"
    "- neden: Tek kısa Türkçe cümle: kararın gerekçesi (disinda ise ürünün aslında ne olduğu; belirsiz ise adda hangi "
    "bilginin eksik olduğu)."
)


def kategori_tanimi(session, kategori):
    """Kullanıcının kategori kapsamı kararı (ör. hangi boyutlar dahil). Kod kategoriden bağımsız kalsın diye
    bu kararlar koda değil kategoriler.tanim alanına yazılır (--tanim ile). Tanım yoksa None."""
    kat = kategori_al(session, kategori, olustur=False)
    return kat.tanim if kat else None


def tanim_yaz(kategori, tanim):
    session = Session()
    try:
        kategori_al(session, kategori).tanim = tanim.strip() or None
        session.commit()
        print(f"📏 '{kategori}' tanımı kaydedildi.")
    finally:
        session.close()


def alakalilik_ve_marka(session, kategori, yenile=False, kapsam_degisti=False):
    """Her platformun kontrol edilmemiş ürünlerini Gemini'ye sorar. Döner: {platform: (kontrol edilen, elenen)}.
    kapsam_degisti: önce tüm kararlar sıfırlanır (eski tanıma göre verilmişlerdi); istek yarıda kalırsa sonraki
    çalıştırma kalanları normal şekilde ('kontrol edilmemiş') tamamlar, eski kararla ürün kalmaz."""
    if kapsam_degisti:
        for u in guncel_tarama(session, kategori):
            u.ilgili, u.kapsam, u.temizlik_notu = None, None, None
        session.commit()
        yenile = False
    platformlara_gore = defaultdict(list)
    for u in guncel_tarama(session, kategori):
        if not yenile and u.ilgili is not None:
            continue
        if (u.temizlik_notu or "").startswith("Yorum kanıtıyla") and not kapsam_degisti:
            continue  # yorumlarla kanıtlanmış kapsam dışı kararı (analiz/kapsam.py) başlığa bakarak bozulmasın
        platformlara_gore[u.platform].append(u)

    tanim = kategori_tanimi(session, kategori)
    baslik = f"Kategori: {kategori}" + (f"\nKategori tanımı: {tanim}" if tanim else "")
    print(f"📏 Kategori tanımı: {tanim or '(yok — genel ihtiyaç ilkesi kullanılıyor)'}")

    ozet = {}
    for platform, urunler in sorted(platformlara_gore.items()):
        liste = "\n".join(f"{u.urun_id}: {u.urun_adi}" for u in urunler)
        print(f"🧠 {platform}: {len(urunler)} ürün Gemini'ye soruluyor...")
        kararlar = json_iste(f"{baslik}\n\nÜrünler (id: ad):\n{liste}", list[UrunKarari], sistem=SISTEM)

        idye_gore = {u.urun_id: u for u in urunler}
        elenen = belirsiz = 0
        for k in kararlar:
            u = idye_gore.get(k.id)
            if u is None:
                continue  # model listede olmayan bir id uydurduysa yok say
            u.kapsam = k.karar
            u.ilgili = k.karar != "disinda"  # belirsiz pazar haritasında kalır; ajan önce uygunları seçer
            u.temizlik_notu = k.neden[:255]
            elenen += k.karar == "disinda"
            belirsiz += k.karar == "belirsiz"
            if not u.marka_id and k.marka:
                u.marka_id = _marka_id(session, k.marka)  # markasız etiketleri _marka_id eler
        eksik = [u.urun_id for u in urunler if u.urun_id not in {k.id for k in kararlar}]
        if eksik:
            print(f"   ⚠️  Model {len(eksik)} ürün için karar vermedi (sonraki çalıştırmada tekrar sorulur): {eksik[:5]}")
        session.commit()
        ozet[platform] = (len(urunler) - len(eksik), elenen)
        print(f"   {len(urunler) - len(eksik)} ürün kontrol edildi, {elenen} kapsam dışı, {belirsiz} belirsiz")
    return ozet


def temizle(kategori, yenile=False, kapsam_degisti=False):
    session = Session()
    try:
        birlesen = varyantlari_grupla(session, kategori)
        session.commit()
        print(f"🔗 Varyant birleştirme: {birlesen} ürün başka bir ürünün varyantı olarak birleştirildi")
        ozet = alakalilik_ve_marka(session, kategori, yenile=yenile or kapsam_degisti, kapsam_degisti=kapsam_degisti)
        return birlesen, ozet
    finally:
        session.close()


def rapor(kategori):
    """Elenen ürünleri ve varyant gruplarını gösterir — kullanıcının kontrol etmesi için."""
    session = Session()
    try:
        urunler = sorted(guncel_tarama(session, kategori), key=lambda u: (u.platform, u.urun_id))
        elenenler = [u for u in urunler if u.ilgili is False]
        print(f"\n❌ Alakasız bulunan {len(elenenler)} ürün:")
        for u in elenenler:
            print(f"   [{u.platform}] {u.urun_adi[:60]}  →  {u.temizlik_notu}")
        gruplar = defaultdict(list)
        for u in urunler:
            gruplar[u.varyant_grubu].append(u)
        coklu = [g for g in gruplar.values() if len(g) > 1]
        print(f"\n🔗 {len(coklu)} varyant grubu:")
        for g in coklu:
            print(f"   [{g[0].platform}] {len(g)} varyant, {g[0].degerlendirme_sayisi} değerlendirme: "
                  + " | ".join(u.urun_adi[:40] for u in g))
    finally:
        session.close()


if __name__ == "__main__":
    argumanlar = sys.argv[1:]
    tanim = None
    if "--tanim" in argumanlar:
        i = argumanlar.index("--tanim")
        tanim = argumanlar[i + 1]
        del argumanlar[i:i + 2]
    argumanlar = [a for a in argumanlar if not a.startswith("--")]
    if not argumanlar:
        sys.exit(__doc__)
    init_db()
    if tanim is not None:
        tanim_yaz(argumanlar[0], tanim)
    if "--rapor" not in sys.argv:
        # --kapsam-degisti: tanım değişti → tüm ürünler (yorum kanıtıyla elenenler dahil) yeni tanıma göre yeniden
        temizle(argumanlar[0], yenile="--yenile" in sys.argv, kapsam_degisti="--kapsam-degisti" in sys.argv)
    rapor(argumanlar[0])
