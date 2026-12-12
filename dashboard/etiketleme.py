"""Kör etiketleme — F1 ölçümü için altın standart.

  streamlit run dashboard\\etiketleme.py

Her yorum için: değinilen konular ve duyguları, ürünle ilgili mi, puan–metin çelişkisi, şikâyet kaynağı.
Modelin konu/duygu etiketleri GÖSTERİLMEZ (aksi hâlde ölçüm yanlı olur). Yabancı dildeki yorumlarda yalnızca makine
çevirisi, kapalı bir "yardım" kutusunda verilir. Etiketler anında veritabanına yazılır; istediğin zaman bırakıp
devam edebilirsin. Ölçüm: python analiz\\degerlendirme.py
"""
import os
import sys

import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from config.database import Session, Kategori, KonuListesi, Konu, Urun, YorumEtiketi, ElleEtiket, ElleKonu, init_db
from analiz.degerlendirme import degerlendirme_orneklemi
from analiz.musteri_sesi import DIGER

SECENEKLER = ["—", "olumlu", "olumsuz", "nötr"]

st.set_page_config(page_title="Kör etiketleme", page_icon="🏷️", layout="centered")
init_db()


@st.cache_data(show_spinner=False)
def kategoriler():
    s = Session()
    try:
        return [k.ad for k in s.query(Kategori).join(KonuListesi, KonuListesi.kategori_id == Kategori.kategori_id)
                .filter(KonuListesi.aktif.is_(True)).order_by(Kategori.ad)]
    finally:
        s.close()


@st.cache_data(show_spinner=False)
def hazirla(kategori):
    """Örneklem ve konu listesi (sabit tohum → her açılışta aynı yorumlar)."""
    s = Session()
    try:
        liste, yorumlar = degerlendirme_orneklemi(s, kategori)
        konular = [(k.konu_id, k.ad, k.aciklama) for k in
                   s.query(Konu).filter_by(liste_id=liste.liste_id).order_by(Konu.konu_id)]
        satirlar = []
        for y in yorumlar:
            u = s.get(Urun, y.urun_id)
            ceviri = s.get(YorumEtiketi, (y.yorum_id, liste.liste_id))
            satirlar.append({"yorum_id": y.yorum_id, "metin": y.yorum_metni, "puan": y.kullanici_puani,
                             "platform": u.platform,
                             "ceviri": ceviri.ceviri if ceviri and ceviri.dil not in ("tr", None) else None})
        return liste.liste_id, konular, satirlar
    finally:
        s.close()


def mevcut_etiket(liste_id, yorum_id):
    s = Session()
    try:
        e = s.get(ElleEtiket, (yorum_id, liste_id))
        if e is None:
            return None
        konular = {k.konu_id: k.duygu for k in s.query(ElleKonu).filter_by(yorum_id=yorum_id, liste_id=liste_id)}
        return {"ilgili": e.urunle_ilgili, "celiski": e.puan_celiskisi, "sikayet": e.sikayet_turu or [],
                "notu": e.notu or "", "konular": konular}
    finally:
        s.close()


def etiketli_idler(liste_id):
    s = Session()
    try:
        return {e.yorum_id for e in s.query(ElleEtiket.yorum_id).filter_by(liste_id=liste_id)}
    finally:
        s.close()


def kaydet(liste_id, yorum_id, etiketleyen, ilgili, celiski, sikayet, notu, konu_duygu):
    s = Session()
    try:
        s.query(ElleEtiket).filter_by(yorum_id=yorum_id, liste_id=liste_id).delete()  # konular CASCADE
        s.flush()
        s.add(ElleEtiket(yorum_id=yorum_id, liste_id=liste_id, etiketleyen=etiketleyen or None, urunle_ilgili=ilgili,
                         puan_celiskisi=celiski, sikayet_turu=sikayet, notu=notu or None))
        s.flush()
        for konu_id, duygu in konu_duygu.items():
            s.add(ElleKonu(yorum_id=yorum_id, liste_id=liste_id, konu_id=konu_id, duygu=duygu))
        s.commit()
    finally:
        s.close()


# ---------------------------------------------------------------- arayüz
st.title("🏷️ Kör etiketleme")
st.caption("Modelin etiketleri gösterilmez. Yorumu okuyup değinilen konuları ve duygusunu işaretle.")
with st.expander("📏 Etiketleme kuralları (modelin görev tanımıyla aynı)", expanded=True):
    st.markdown(
        "1. **Her ifadeyi en uygun TEK konuya** işaretle. Ör. “kalıbı dar, ayağımı sıktı” → yalnızca *beden/kalıp*; "
        "aynı ifadeyi rahatlık, tasarım vb. konulara da işaretleme. Yorum gerçekten ayrı bir şeyden de söz ediyorsa "
        "(“kalıbı dar **ve** 2 ayda yırtıldı”) o ayrı ifade kendi konusuna gider.\n"
        "2. **Genel Memnuniyet** yalnızca hiçbir özelliğe değinmeyen genel övgü/yergi için (“çok güzel, tavsiye ederim”). "
        "Yorum bir özellikten söz ediyorsa genel memnuniyeti ayrıca işaretleme.\n"
        "3. Duygu, o konudaki ifadenin duygusudur (yorumun yıldızı değil).")

kategori_listesi = kategoriler()
if not kategori_listesi:
    st.error("Aktif konu listesi olan kategori yok. Önce: python analiz\\musteri_sesi.py \"<kategori>\"")
    st.stop()

with st.sidebar:
    kategori = st.selectbox("Kategori", kategori_listesi)
    etiketleyen = st.text_input("Etiketleyen (isteğe bağlı)", value=st.session_state.get("etiketleyen", ""))
    st.session_state["etiketleyen"] = etiketleyen

liste_id, konular, satirlar = hazirla(kategori)
yapilan = etiketli_idler(liste_id)
anahtar = f"sira_{kategori}"
if anahtar not in st.session_state:  # ilk açılış: ilk etiketlenmemiş yoruma git
    st.session_state[anahtar] = next((i for i, r in enumerate(satirlar) if r["yorum_id"] not in yapilan), 0)
sira = st.session_state[anahtar]

with st.sidebar:
    st.progress(len(yapilan & {r["yorum_id"] for r in satirlar}) / len(satirlar),
                text=f"{len(yapilan & {r['yorum_id'] for r in satirlar})} / {len(satirlar)} etiketlendi")
    st.caption("Konular")
    for _, ad, aciklama in konular:
        st.markdown(f"**{ad}** — {aciklama or ''}")

satir = satirlar[sira]
onceki = mevcut_etiket(liste_id, satir["yorum_id"])

st.subheader(f"Yorum {sira + 1} / {len(satirlar)}" + ("  ✅" if onceki else ""))
st.markdown(f"**{satir['platform']}** · {'★' * (satir['puan'] or 0)}{'☆' * (5 - (satir['puan'] or 0))}")
st.info(satir["metin"])
if satir["ceviri"]:
    with st.expander("Makine çevirisi (yalnızca anlamak için)"):
        st.write(satir["ceviri"])

with st.form(f"form_{liste_id}_{satir['yorum_id']}"):
    st.markdown("**Konular** — değinilmeyenleri “—” bırak")
    secimler = {}
    for konu_id, ad, aciklama in konular:
        varsayilan = (onceki or {}).get("konular", {}).get(konu_id, "—")
        secimler[konu_id] = st.radio(ad, SECENEKLER, index=SECENEKLER.index(varsayilan), horizontal=True,
                                     help=aciklama, key=f"k_{satir['yorum_id']}_{konu_id}")
    st.divider()
    ilgili = st.checkbox("Yorum ürün hakkında görüş içeriyor (yalnızca kargo/satıcı/teşekkür değil)",
                         value=(onceki or {}).get("ilgili", True))
    celiski = st.checkbox("Yıldız ile metnin ANA duygusu çelişiyor", value=(onceki or {}).get("celiski", False))
    sikayet = st.multiselect("Şikâyet kaynağı", ["ürün", "satıcı", "kargo"], default=(onceki or {}).get("sikayet", []))
    notu = st.text_input("Not (isteğe bağlı)", value=(onceki or {}).get("notu", ""))
    kaydet_buton = st.form_submit_button("💾 Kaydet ve sonraki", type="primary", use_container_width=True)

if kaydet_buton:
    kaydet(liste_id, satir["yorum_id"], etiketleyen, ilgili, celiski, sikayet, notu,
           {k: d for k, d in secimler.items() if d != "—"})
    st.session_state[anahtar] = min(sira + 1, len(satirlar) - 1)
    st.rerun()

sol, orta, sag = st.columns(3)
if sol.button("◀ Önceki", disabled=sira == 0, use_container_width=True):
    st.session_state[anahtar] = sira - 1
    st.rerun()
if orta.button("İlk etiketsiz ▶▶", use_container_width=True):
    yapilan = etiketli_idler(liste_id)
    st.session_state[anahtar] = next((i for i, r in enumerate(satirlar) if r["yorum_id"] not in yapilan), sira)
    st.rerun()
if sag.button("Sonraki ▶", disabled=sira >= len(satirlar) - 1, use_container_width=True):
    st.session_state[anahtar] = sira + 1
    st.rerun()

if len(yapilan & {r["yorum_id"] for r in satirlar}) == len(satirlar):
    st.success("Bu kategorinin tüm örneklemi etiketlendi. Ölçüm: python analiz\\degerlendirme.py")
