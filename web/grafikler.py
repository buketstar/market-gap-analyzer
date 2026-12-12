"""Plotly grafikleri — tek tema, sade işaretler (dataviz rehberi). Grafik Python'da hazırlanır, tarayıcıda çizilir.

Renk ANLAMI (kullanıcı isteği, 2026-11-30): fırsat = yeşil, dikkat/risk = kırmızı, nötr bilgi (talep, fiyat) = lacivert.
Premium palet (2026-12-01, kullanıcı: "somon kırmızı + parlak yeşil amatör duruyor"). validate_palette.js sonuçları:
  · FIRSAT #059669 (zümrüt) / RISK #9f1239 (koyu bordo) / NOTR #3d5a94 (lacivert): CVD ΔE 13,1, normal görüş ≥21,
    üçü de zemine karşı ≥3:1 — tüm denetimler geçti. (#047857/#e11d48 gibi parlak gül tonları CVD'de 0,9–7,3 kaldı.)
  · Fırsat kademeleri FIRSAT_KADEME ve segment rampası (lacivert) --ordinal denetiminden geçti.
  · Yine de renk tek başına anlam taşımaz: yeşil ve kırmızı çoğunlukla ayrı grafiklerdedir (başlıkta ▲ / ⚠) ve
    birlikte göründükleri memnuniyet haritasında konum (sol = memnun değil, sağ = memnun) + gösterge + etiket vardır.
  · Sıralı kategoriler (ekonomik < orta < premium) → tek tonlu mavi rampa (--ordinal geçti).
  · Isı haritaları sürekli büyüklüktür → tek tonlu rampa (fırsat yeşil); açık uç zemine yaklaşabilir (sequential).
  · Her grafiğin tablo görünümü vardır (script.js).
"""
import plotly.graph_objects as go

from dil import T, V  # site dili (Türkçe / İngilizce)

YAZI = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
MUREKKEP, IKINCIL = "#191919", "#666666"
IZGARA, EKSEN, ZEMIN = "#eef1f5", "#cbd5e1", "#ffffff"
# ---- Tema paleti (2026-12-08, kullanıcı: "renkler site temasından bağımsız, alakasız") ----------------------------
# Site lacivert (#0b1f3a) + deniz yeşili + mercan. Grafikler de yalnızca bu aileden renk alır:
#   lacivert-mavi rampa  = nötr bilgi ve sıralı kategoriler (segment, marka payı)
#   deniz yeşili         = iyi / fırsat / memnun          mercan = kötü / risk / memnun değil       gri = yok / belirsiz
# Doğrulama: segment rampası --ordinal geçti; lacivert/mercan/deniz yeşili üçlüsü --pairs all geçti.
LACIVERT, MAVI, ACIK_MAVI = "#1e3a6b", "#2f5597", "#9db7de"
SERI_1 = MAVI                            # nötr bilgi
FIRSAT, RISK, NOTR_GRI = "#1f9d8a", "#e5534b", "#cbd5e1"
FIRSAT_KADEME = ["#6dbfb2", "#1f9d8a", "#14695d"]   # zayıf / orta / güçlü fırsat (--ordinal geçti)
RISK_KADEME = ["#f4b4ae", "#ec8078", "#e5534b"]     # hafif / orta / ciddi sorun (--ordinal geçti)
ACIK_GRI = "#e2e8f0"                                # "söz yok" gibi boş pay
SEGMENT_RENK = {"ekonomik": ACIK_MAVI, "orta": "#4f78b8", "premium": LACIVERT}   # sıralı: açık → koyu (--ordinal geçti)
KAYNAK_RENK = {"ürün": MAVI, "satıcı/gönderim": RISK, "ikisi": RISK_KADEME[0], "yok": NOTR_GRI}
# eski adlar (başka yerde kalmış olabilir) tema rengine bağlanır
TURUNCU = SARI = PEMBE = MOR = ERIK = CAMGOBEGI = MAVI
SIRALI_MAVI = [[0, "#e2e8f2"], [0.5, "#6c86b8"], [1, "#1e3a6b"]]
SIRALI_YESIL = [[0, "#eef8f6"], [0.5, "#6dbfb2"], [1, "#14695d"]]
# Iraksak (memnuniyet): -1 bordo (memnun değil) · 0 nötr gri · +1 zümrüt (memnun)
IRAKSAK = [[0, "#e5534b"], [0.25, "#f2a59f"], [0.5, "#f5f7fa"], [0.75, "#8fd0c5"], [1, "#1f9d8a"]]


def _duzen(fig, yukseklik, **ek):
    fig.update_layout(**{**dict(
        height=yukseklik, margin=dict(l=8, r=24, t=8, b=8), paper_bgcolor=ZEMIN, plot_bgcolor=ZEMIN,
        font=dict(family=YAZI, size=13, color=MUREKKEP), showlegend=False, bargap=0.35, barcornerradius=4,
        separators=T(",.", ".,"),  # Türkçe 1.000 ve 4,5 · İngilizce 1,000 ve 4.5
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=EKSEN, font=dict(family=YAZI, color=MUREKKEP))), **ek})
    fig.update_layout(dragmode=False)
    fig.update_xaxes(fixedrange=True, gridcolor=IZGARA, linecolor=EKSEN, zeroline=False, tickfont=dict(color=IKINCIL),
                     title_font=dict(color=IKINCIL, size=12))
    fig.update_yaxes(fixedrange=True, gridcolor=IZGARA, linecolor=EKSEN, zeroline=False, tickfont=dict(color=MUREKKEP),
                     title_font=dict(color=IKINCIL, size=12))
    return fig


def yatay_cubuk(etiketler, degerler, hover, eksen_basligi, etiketli=3, bicim="{:.0f}", aralik=None, renk=SERI_1):
    """Sıralı yatay çubuk (en büyük üstte). Yalnızca ilk `etiketli` çubuğa değer yazılır; gerisi ipucu + tablo.
    renk: anlamına göre FIRSAT (yeşil), RISK (kırmızı) ya da SERI_1 (nötr)."""
    metinler = [bicim.format(v) if i < etiketli else "" for i, v in enumerate(degerler)]
    fig = go.Figure(go.Bar(
        x=degerler, y=etiketler, orientation="h", marker=dict(color=renk, line=dict(width=0)),
        text=metinler, textposition="outside", textfont=dict(color=MUREKKEP, size=12), cliponaxis=False,
        hovertext=hover, hoverinfo="text"))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(title_text=eksen_basligi, range=aralik, tickformat=".0%" if "%" in bicim else None)
    return _duzen(fig, max(180, 34 * len(etiketler) + 60))


def segment_cubuk(segmentler, degerler, hover, eksen_basligi):
    """Fiyat segmentleri sıralı kategoridir → sıralı tek tonlu rampa; her çubuğa değer yazılır (en fazla 3)."""
    fig = go.Figure(go.Bar(
        x=segmentler, y=degerler, marker=dict(color=[SEGMENT_RENK.get(s, SERI_1) for s in segmentler],
                                              line=dict(width=0)),
        text=[f"{v:.0%}" for v in degerler], textposition="outside", textfont=dict(color=MUREKKEP),
        cliponaxis=False, hovertext=hover, hoverinfo="text"))
    fig.update_yaxes(title_text=eksen_basligi, tickformat=".0%", rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return _duzen(fig, 300)


def isi_haritasi(satirlar, sutunlar, z, hover, renk_basligi, olcek=SIRALI_YESIL):
    fig = go.Figure(go.Heatmap(
        z=z, x=sutunlar, y=satirlar, colorscale=olcek, xgap=2, ygap=2, hovertext=hover, hoverinfo="text",
        colorbar=dict(title=dict(text=renk_basligi, font=dict(size=12, color=IKINCIL)), thickness=10,
                      outlinewidth=0, tickfont=dict(color=IKINCIL))))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(showgrid=False, side="top")
    return _duzen(fig, max(220, 30 * len(satirlar) + 80))


def firsat_haritasi(noktalar, esik_x, esik_y):
    """Konu başına: x = sıklık (müşteri ne kadar önemsiyor), y = olumsuzluk (ne kadar memnun değil),
    nokta büyüklüğü = olumsuz yorum sayısı. Sağ üst bölge (önemli + memnuniyetsiz) = fırsat bölgesi.
    noktalar: [{konu, x, y, olumsuz, endeks, hover}] — en yüksek 5 endeksli konu doğrudan etiketlenir."""
    # Renk = fırsat endeksi (sıralamayla tutarlı): endeks ≥ 40 yeşil, gerisi gri. Bölge = iki eksenin ortancası
    # üstü (bu pazara göre "çok konuşulan" ve "memnuniyetsizliği yüksek"); sabit eşik endeks 100'lü konuyu
    # bölge dışında bırakabiliyordu (termos, 2026-11-30).
    ilk3 = [n["konu"] for n in sorted(noktalar, key=lambda n: -n["endeks"])[:3]]
    xmax = max([n["x"] for n in noktalar] + [esik_x * 1.5, 0.05]) * 1.18
    ymax = min(1.0, max([n["y"] for n in noktalar] + [esik_y * 1.5, 0.1]) * 1.25)
    fig = go.Figure()
    fig.add_shape(type="rect", x0=esik_x, x1=xmax, y0=esik_y, y1=ymax, fillcolor="#ecfdf5", line=dict(width=0),
                  layer="below")
    fig.add_annotation(x=xmax, y=ymax, xanchor="right", yanchor="top", showarrow=False,
                       text=T("▲ Fırsat bölgesi", "▲ Opportunity zone"), font=dict(color=FIRSAT, size=12))
    konum = ["top center", "bottom center", "middle right"]
    fig.add_trace(go.Scatter(
        x=[n["x"] for n in noktalar], y=[n["y"] for n in noktalar], mode="markers+text",
        text=[n["konu"] if n["konu"] in ilk3 else "" for n in noktalar],
        textposition=[konum[ilk3.index(n["konu"])] if n["konu"] in ilk3 else "top center" for n in noktalar],
        textfont=dict(size=11, color=MUREKKEP),
        marker=dict(size=[10 + 3 * min(n["olumsuz"], 12) for n in noktalar],
                    color=[FIRSAT if n["endeks"] >= 40 else NOTR_GRI for n in noktalar],
                    line=dict(color=ZEMIN, width=2), opacity=0.9),
        hovertext=[n["hover"] for n in noktalar], hoverinfo="text", cliponaxis=False))
    fig.update_xaxes(title_text=T("Ne kadar konuşuluyor (yorumların %'si) →", "How much it is discussed (% of reviews) →"), tickformat=".0%", range=[0, xmax])
    fig.update_yaxes(title_text=T("Ne kadar memnuniyetsiz →", "How dissatisfied →"), tickformat=".0%", range=[0, ymax])
    return _duzen(fig, 400)


def memnuniyet_haritasi(konular, olumsuz, olumlu):
    """Konu başına memnun olmayan (sola, kırmızı) ve memnun olan (sağa, yeşil) yorum sayısı.
    Renk tek başına değil konum + gösterge + etiketle okunur (renk körlüğü)."""
    fig = go.Figure()
    fig.add_trace(go.Bar(y=konular, x=[-v for v in olumsuz], orientation="h", name=T("Memnun değil", "Dissatisfied"),
                         marker=dict(color=RISK, line=dict(width=0)), customdata=olumsuz,
                         hovertemplate=T("<b>%{y}</b><br>Memnun değil: %{customdata} yorum<extra></extra>", "<b>%{y}</b><br>Dissatisfied: %{customdata} reviews<extra></extra>"),
                         text=[str(v) if v else "" for v in olumsuz], textposition="outside", cliponaxis=False))
    fig.add_trace(go.Bar(y=konular, x=olumlu, orientation="h", name=T("Memnun", "Satisfied"),
                         marker=dict(color=FIRSAT, line=dict(width=0)),
                         hovertemplate=T("<b>%{y}</b><br>Memnun: %{x} yorum<extra></extra>", "<b>%{y}</b><br>Satisfied: %{x} reviews<extra></extra>"),
                         text=[str(v) if v else "" for v in olumlu], textposition="outside", cliponaxis=False))
    en = max(olumsuz + olumlu + [1]) * 1.25
    fig.update_layout(barmode="relative", showlegend=True,
                      legend=dict(orientation="h", y=1.08, x=0, font=dict(color=IKINCIL)))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(range=[-en, en], zeroline=True, zerolinecolor=EKSEN, zerolinewidth=1,
                     tickvals=[-en * .66, 0, en * .66], ticktext=[T("← memnun değil", "← dissatisfied"), "0", T("memnun →", "satisfied →")])
    fig = _duzen(fig, max(220, 30 * len(konular) + 90))
    fig.update_layout(showlegend=True, bargap=0.3)
    return fig


def fiyat_dagilimi(platformlar, pb):
    """Fiyat bantlarına göre ürün sayısı (histogram), çubuklar fiyat segmentine göre lacivert tonlarında.
    Eskiden platform başına kutu grafiğiydi; tek platformda boş ve anlaşılmaz duruyordu (2026-12-01).
    platformlar: {platform: [fiyat, ...]} — hepsi aynı para biriminde (ana pazar)."""
    import math
    from analiz.pazar_haritasi import segment_sinirlari, segment
    tum = sorted(x for v in platformlar.values() for x in v)
    sinir = segment_sinirlari(tum)
    # "Güzel" bant genişliği: ~8–12 çubuk, 1/2/2,5/5 × 10^n
    aralik = (tum[-1] - tum[0]) or tum[0] or 1
    kaba = aralik / 10
    us = 10 ** math.floor(math.log10(kaba))
    genislik = next(k * us for k in (1, 2, 2.5, 5, 10) if k * us >= kaba)
    bas = math.floor(tum[0] / genislik) * genislik
    fig = go.Figure()
    for seg in ("ekonomik", "orta", "premium"):
        degerler = [x for x in tum if (segment(x, sinir) or "orta") == seg]
        if not degerler:
            continue
        alt, ust = min(degerler), max(degerler)
        etiket = V(seg).capitalize()
        aralik = f"{alt:,.0f}–{ust:,.0f}"
        ad = f"{etiket}  ({T(aralik.replace(',', '.'), aralik)} {pb})"
        fig.add_trace(go.Histogram(
            x=degerler, name=ad, xbins=dict(start=bas, size=genislik), marker=dict(color=SEGMENT_RENK[seg],
            line=dict(color=ZEMIN, width=1)), hovertemplate=f"<b>{etiket}</b><br>%{{x}} {pb}<br>%{{y}} {T('ürün', 'products')}<extra></extra>"))
    fig.update_xaxes(title_text=f"{T('Fiyat', 'Price')} ({pb})", tickformat=",.0f", showgrid=False)
    fig.update_yaxes(title_text=T("Ürün sayısı", "Number of products"), dtick=1 if len(tum) <= 40 else None, rangemode="tozero")
    return _duzen(fig, 300, margin=dict(l=8, r=24, t=36, b=8), barmode="stack", bargap=0.08, barcornerradius=2,
                  showlegend=True, legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=12), traceorder="normal"))


def yildiz_dagilimi(sayilar):
    """1–5★ yorum sayısı. 1–2★ dikkat (kırmızı), 3★ nötr, 4–5★ memnun (yeşil); etiketler değeri taşır."""
    etiket = ["1★", "2★", "3★", "4★", "5★"]
    renk = ["#e5534b", "#f08c3c", "#f2b84b", "#6dbfb2", "#1f9d8a"]   # kırmızıdan yeşile; x ekseni yıldızı yazar
    toplam = sum(sayilar) or 1
    fig = go.Figure(go.Bar(x=etiket, y=sayilar, marker=dict(color=renk, line=dict(width=0)),
                           text=[T(f"%{100 * v / toplam:.0f}", f"{100 * v / toplam:.0f}%") for v in sayilar], textposition="outside",
                           cliponaxis=False, hovertemplate=T("%{x}: %{y} yorum<extra></extra>", "%{x}: %{y} reviews<extra></extra>")))
    fig.update_yaxes(title_text=T("Yorum", "Reviews"), rangemode="tozero")
    fig.update_xaxes(showgrid=False)
    return _duzen(fig, 260)


def firsat_cubuk(konular, endeksler, hover):
    """Fırsat endeksi: kademeli yeşil (≥60 güçlü, 25–59 orta, <25 zayıf). Endeksi 0 olan konuda çubuk yok;
    yerine "şikâyet yok — rakipler güçlü" yazılır (boş satır anlaşılmıyordu, 2026-12-01)."""
    def renk(e):
        return FIRSAT_KADEME[2] if e >= 60 else FIRSAT_KADEME[1] if e >= 25 else FIRSAT_KADEME[0]
    fig = go.Figure(go.Bar(
        x=endeksler, y=konular, orientation="h", marker=dict(color=[renk(e) for e in endeksler], line=dict(width=0)),
        text=[f"{e:.0f}" if e else T("şikâyet yok · rakipler güçlü", "no complaints · competitors strong") for e in endeksler], textposition="outside",
        textfont=dict(color=[MUREKKEP if e else IKINCIL for e in endeksler], size=12), cliponaxis=False,
        hovertext=hover, hoverinfo="text"))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(title_text=T("Fırsat endeksi (en büyük = 100) · koyu yeşil = güçlü fırsat", "Opportunity index (largest = 100) · dark green = strong opportunity"), range=[0, 118])
    return _duzen(fig, max(180, 34 * len(konular) + 60))


def memnuniyet_isi(konular, segmentler, net, metin, hover):
    """Segment × konu net memnuniyet = (memnun − memnun değil) / değinme, −1…+1.
    Bordo = o segmentte müşteri memnun değil (rakip zayıf → fırsat), yeşil = memnun (rakip güçlü).
    Değinme yoksa hücre boş. Hücrede yüzde yazar (renk tek başına okunmasın)."""
    fig = go.Figure(go.Heatmap(
        z=net, x=segmentler, y=konular, zmin=-1, zmax=1, zmid=0, colorscale=IRAKSAK, xgap=3, ygap=3,
        text=metin, texttemplate="%{text}", textfont=dict(size=12, color=MUREKKEP),
        hovertext=hover, hoverinfo="text",
        colorbar=dict(thickness=10, len=0.9, outlinewidth=0, tickvals=[-1, 0, 1],
                      ticktext=[T("memnun değil", "dissatisfied"), T("nötr", "neutral"), T("memnun", "satisfied")],
                      tickfont=dict(color=IKINCIL))))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.update_xaxes(showgrid=False, side="top")
    return _duzen(fig, max(260, 46 * len(konular) + 90))


# ---- Satıcı sekmesi (2026-12-01: "hepsi kırmızı ve tek tip" geri bildirimi → farklı grafik türleri, kademeli bordo) ----

def lolipop(etiketler, degerler, hover, eksen_basligi, renkler=None):
    """Sorun endeksi: çubuk yerine ince sap + nokta (daha az mürekkep). Renk kademesi ciddiyeti verir:
    ≥60 koyu bordo, 25–59 orta, <25 açık. Her noktada değer yazılı."""
    def renk(e):
        return RISK_KADEME[2] if e >= 60 else RISK_KADEME[1] if e >= 25 else RISK_KADEME[0]
    renkler = renkler or [renk(v) for v in degerler]
    fig = go.Figure()
    for y, x, c in zip(etiketler, degerler, renkler):
        fig.add_trace(go.Scatter(x=[0, x], y=[y, y], mode="lines", line=dict(color=c, width=3), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=degerler, y=etiketler, mode="markers+text", marker=dict(color=renkler, size=15,
                             line=dict(color=ZEMIN, width=2)), text=[f"{v:.0f}" for v in degerler],
                             textposition="middle right", textfont=dict(color=MUREKKEP, size=12),
                             hovertext=hover, hoverinfo="text", cliponaxis=False))
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="   ", type="category")
    fig.update_xaxes(title_text=eksen_basligi, range=[0, 112])
    return _duzen(fig, max(200, 40 * len(etiketler) + 70))


def hizmet_dengesi(temalar, ovgu, sikayet):
    """Iraksak çubuk: her hizmet teması için solda şikâyet (bordo), sağda övgü (yeşil) eden yorum sayısı.
    Konum (sol/sağ) rengi destekler; değerler çubuk ucunda yazılı."""
    fig = go.Figure()
    fig.add_trace(go.Bar(y=temalar, x=[-v for v in sikayet], orientation="h", name=T("Şikâyet", "Complaint"), marker=dict(color=RISK),
                         text=[str(v) if v else "" for v in sikayet], textposition="outside", cliponaxis=False,
                         textfont=dict(color=MUREKKEP, size=12),
                         hovertext=[T(f"<b>{t}</b><br>{v} yorumda şikâyet", f"<b>{t}</b><br>complaint in {v} reviews") for t, v in zip(temalar, sikayet)], hoverinfo="text"))
    fig.add_trace(go.Bar(y=temalar, x=ovgu, orientation="h", name=T("Övgü", "Praise"), marker=dict(color=FIRSAT),
                         text=[str(v) if v else "" for v in ovgu], textposition="outside", cliponaxis=False,
                         textfont=dict(color=MUREKKEP, size=12),
                         hovertext=[T(f"<b>{t}</b><br>{v} yorumda övgü", f"<b>{t}</b><br>praise in {v} reviews") for t, v in zip(temalar, ovgu)], hoverinfo="text"))
    ust = max([1] + list(ovgu) + list(sikayet)) * 1.25
    adim = max(1, round(ust / 4))
    tik = [i * adim for i in range(-4, 5) if abs(i * adim) <= ust]
    fig.update_xaxes(range=[-ust, ust], tickvals=tik, ticktext=[str(abs(t)) for t in tik], title_text=T("Yorum sayısı", "Number of reviews"),
                     zeroline=True, zerolinecolor=EKSEN, zerolinewidth=1.5)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    fig.add_annotation(x=-ust, y=1.0, yref="paper", yanchor="bottom", xanchor="left", showarrow=False,
                       text=T("◀ şikâyet", "◀ complaint"), font=dict(color=RISK, size=12))
    fig.add_annotation(x=ust, y=1.0, yref="paper", yanchor="bottom", xanchor="right", showarrow=False,
                       text=T("övgü ▶", "praise ▶"), font=dict(color=FIRSAT, size=12))
    return _duzen(fig, max(220, 38 * len(temalar) + 90), barmode="relative", bargap=0.3,
                  margin=dict(l=8, r=24, t=28, b=8))


def yigin_yuzde(gruplar, adlar, sorunlu, sorunsuz, soz_yok):
    """%100 yığılmış yatay çubuk: her satırda yorumların ne kadarı satıcı sorunu içeriyor (bordo),
    satıcıdan sorunsuz söz ediyor (açık yeşil), hiç söz etmiyor (açık gri). gruplar: "Platform"/"Segment"."""
    y = [gruplar, adlar]
    fig = go.Figure()
    for ad, deger, renk, yazi in ((T("Satıcı sorunu", "Seller problem"), sorunlu, RISK, "#ffffff"),
                                  (T("Satıcıdan sorunsuz söz", "Seller mentioned, no problem"), sorunsuz, ACIK_MAVI, "#0b1f3a"),
                                  (T("Satıcıdan söz yok", "Seller not mentioned"), soz_yok, "#eef1f5", IKINCIL)):
        fig.add_trace(go.Bar(y=y, x=deger, name=ad, orientation="h", marker=dict(color=renk, line=dict(color=ZEMIN, width=2)),
                             text=[T(f"%{v * 100:.0f}", f"{v * 100:.0f}%") if v >= 0.12 else "" for v in deger], textposition="inside",
                             insidetextanchor="middle", textangle=0, textfont=dict(color=yazi, size=12),
                             hovertemplate=f"<b>%{{y}}</b><br>{ad}: %{{x:.0%}}<extra></extra>"))
    fig.update_xaxes(range=[0, 1], tickformat=".0%", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ")
    return _duzen(fig, max(200, 44 * len(adlar) + 100), barmode="stack", bargap=0.38, barcornerradius=4, showlegend=True,
                  legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=12), traceorder="normal"),
                  margin=dict(l=8, r=24, t=36, b=8))


def halka(etiketler, degerler, renkler, merkez_ust, merkez_alt):
    """Halka (donut): bir bütünün payları. Payın yanında etiket ve yüzde yazılı; ortada toplam."""
    fig = go.Figure(go.Pie(labels=etiketler, values=degerler, hole=0.62, sort=False, direction="clockwise",
                           marker=dict(colors=renkler, line=dict(color=ZEMIN, width=2)),
                           textinfo="label+percent", textposition="outside", texttemplate="%{label}<br><b>%{percent}</b>",
                           textfont=dict(size=12, color=MUREKKEP),
                           hovertemplate=T("<b>%{label}</b><br>%{value} yorum · %{percent}<extra></extra>", "<b>%{label}</b><br>%{value} reviews · %{percent}<extra></extra>")))
    fig.add_annotation(text=f"<b style='font-size:26px'>{merkez_ust}</b><br><span style='color:{IKINCIL}'>{merkez_alt}</span>",
                       showarrow=False, x=0.5, y=0.5, font=dict(size=12, color=MUREKKEP))
    return _duzen(fig, 320, margin=dict(l=40, r=40, t=30, b=30))


def bosluk_cubuk(etiketler, degerler, ayrinti, hover):
    """Hizmet boşlukları (2026-12-08, kullanıcı: lolipop "çok sade", tema renkleri beğenilmedi).
    Her sorun için 0–100 açık gri iz + üstünde ciddiyete göre kademeli mercan çubuk (≥60 koyu, 25–59 orta, <25 açık);
    endeks çubuğun içinde/ucunda kalın, sağda gri ayrıntı ("5 yorum · 2/4 ilan"). Eksen yok: değerler yazılı."""
    def renk(e):
        return RISK_KADEME[2] if e >= 60 else RISK_KADEME[1] if e >= 25 else RISK_KADEME[0]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=etiketler, x=[100] * len(etiketler), orientation="h", marker=dict(color="#f1f4f8", line=dict(width=0)),
                         hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Bar(y=etiketler, x=degerler, orientation="h",
                         marker=dict(color=[renk(v) for v in degerler], line=dict(width=0)),
                         text=[f"<b>{v:.0f}</b>" for v in degerler],
                         textposition=["inside" if v >= 18 else "outside" for v in degerler],
                         insidetextanchor="end", textfont=dict(size=13, color=["#ffffff" if v >= 25 else MUREKKEP for v in degerler]),
                         hovertext=hover, hoverinfo="text", showlegend=False, cliponaxis=False))
    for y, a in zip(etiketler, ayrinti):
        fig.add_annotation(x=103, y=y, text=a, showarrow=False, xanchor="left", font=dict(size=12, color=IKINCIL))
    fig.update_xaxes(range=[0, 190], visible=False, fixedrange=True)
    fig.update_yaxes(autorange="reversed", showgrid=False, showline=False, ticksuffix="  ", fixedrange=True)
    fig = _duzen(fig, max(200, 46 * len(etiketler) + 40), barmode="overlay", bargap=0.38, barcornerradius=7,
                 margin=dict(l=8, r=8, t=8, b=8))
    fig.update_yaxes(showline=False)
    return fig



# ==== Kurumsal pano grafikleri (2026-12-08: "her veri türüne uygun, birbirinden farklı grafik") ====================

def halka_pay(etiketler, degerler, renkler, merkez_ust, merkez_alt, hover=None, anahtar=None):
    """Parça-bütün: halka. Dilim etiketi dışarıda (ad + yüzde), ortada toplam."""
    fig = go.Figure(go.Pie(labels=etiketler, values=degerler, hole=0.64, sort=False, direction="clockwise",
                           marker=dict(colors=renkler, line=dict(color=ZEMIN, width=3)),
                           textinfo="label+percent", textposition="outside",
                           texttemplate="%{label}<br><b>%{percent}</b>", textfont=dict(size=12, color=MUREKKEP),
                           hovertext=hover, hoverinfo="text" if hover else "label+percent", customdata=anahtar))
    fig.add_annotation(text=f"<b style='font-size:24px'>{merkez_ust}</b><br><span style='color:{IKINCIL}'>{merkez_alt}</span>",
                       showarrow=False, x=0.5, y=0.5, font=dict(size=12, color=MUREKKEP))
    return _duzen(fig, 320, margin=dict(l=50, r=50, t=30, b=30))


def marka_agaci(markalar, paylar, hover, anahtar=None):
    """Pazar payı: ağaç haritası (treemap). Alan = talep payı; renk lacivert rampası (büyük pay koyu).
    Kutuda marka adı + yüzde yazar."""
    fig = go.Figure(go.Treemap(
        labels=markalar, parents=[""] * len(markalar), values=paylar,
        marker=dict(colors=paylar, colorscale=[[0, "#c9d8ef"], [0.35, "#8eaad6"], [0.7, "#4f78b8"], [1, LACIVERT]],
                    line=dict(color=ZEMIN, width=3), pad=dict(t=2, l=2, r=2, b=2)),
        texttemplate="<b>%{label}</b><br>%{percentRoot:.0%}", textfont=dict(family=YAZI, size=14),
        insidetextfont=dict(color="#ffffff"), hovertext=hover, hoverinfo="text", tiling=dict(pad=3), sort=True,
        customdata=anahtar))
    fig = _duzen(fig, 340, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_traces(insidetextfont=dict(color=["#0b1f3a" if v < max(paylar) * 0.25 else "#ffffff" for v in paylar]))
    return fig


def konumlandirma(urunler, pb, ort_fiyat, ort_puan):
    """Fiyat–puan konumlandırma haritası (kabarcık): x fiyat, y puan, kabarcık = talep, renk = segment.
    Ortalama çizgileri dörde böler; sol üst (ucuz + yüksek puan) en değerli konum."""
    import math
    fig = go.Figure()
    for seg in ("ekonomik", "orta", "premium"):
        u = [x for x in urunler if x["segment_ham"] == seg]
        if not u:
            continue
        en = max((x["talep"] for x in urunler), default=1) or 1
        fig.add_trace(go.Scatter(
            x=[x["fiyat"] for x in u], y=[x["puan"] for x in u], mode="markers", name=u[0]["segment"],
            marker=dict(size=[10 + 34 * math.sqrt((x["talep"] or 0) / en) for x in u], color=SEGMENT_RENK[seg],
                        opacity=0.85, line=dict(color=ZEMIN, width=1.5)),
            hovertext=[x["hover"] for x in u], hoverinfo="text",
            customdata=[f"marka:{x['marka']}" if x.get("marka") else "" for x in u]))
    fig.add_vline(x=ort_fiyat, line=dict(color=EKSEN, width=1, dash="dot"))
    fig.add_hline(y=ort_puan, line=dict(color=EKSEN, width=1, dash="dot"))
    fig.add_annotation(xref="paper", yref="paper", x=0.01, y=0.99, showarrow=False, xanchor="left", yanchor="top",
                       text=T("ucuz + yüksek puan", "cheap + highly rated"), font=dict(size=11, color=FIRSAT))
    fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.01, showarrow=False, xanchor="right", yanchor="bottom",
                       text=T("pahalı + düşük puan", "expensive + low rated"), font=dict(size=11, color=RISK))
    fig.update_xaxes(title_text=f"{T('Fiyat', 'Price')} ({pb})", tickformat=",.0f", zeroline=False)
    fig.update_yaxes(title_text=T("Platform puanı (★)", "Platform rating (★)"), zeroline=False)
    return _duzen(fig, 360, showlegend=True, margin=dict(l=8, r=16, t=36, b=8),
                  legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=12), traceorder="normal",
                              itemsizing="constant"))


def gosterge(deger, baslik_alt):
    """Tek bir oran için gösterge (gauge): 0–100; bantlar mercan / gri / deniz yeşili."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=deger, number=dict(suffix=T("", "%"), prefix=T("%", ""),
                                                       font=dict(size=40, color=MUREKKEP, family=YAZI)),
        gauge=dict(axis=dict(range=[0, 100], tickwidth=0, tickcolor=ZEMIN, tickfont=dict(size=11, color=IKINCIL),
                             tickvals=[0, 50, 70, 100]),
                   bar=dict(color=LACIVERT, thickness=0.28), bgcolor=ZEMIN, borderwidth=0,
                   steps=[dict(range=[0, 50], color="#fbe1df"), dict(range=[50, 70], color="#eef1f5"),
                          dict(range=[70, 100], color="#d7efea")])))
    fig.update_traces(title=dict(text=f"<span style='font-size:12px;color:{IKINCIL}'>{baslik_alt}</span>"),
                      domain=dict(x=[0, 1], y=[0, 0.9]))
    return _duzen(fig, 260, margin=dict(l=30, r=30, t=40, b=10))


def puan_cubuklari(sayilar):
    """Yıldız dağılımı, pazaryerlerindeki tanıdık biçimde: 5★ üstte, yatay yüzde çubukları, gri iz.
    Renk anlamlı: 4–5★ deniz yeşili, 3★ gri, 1–2★ mercan."""
    toplam = sum(sayilar) or 1
    etiket = ["5★", "4★", "3★", "2★", "1★"]
    deger = [100 * sayilar[i] / toplam for i in (4, 3, 2, 1, 0)]
    adet = [sayilar[i] for i in (4, 3, 2, 1, 0)]
    renk = [FIRSAT, FIRSAT_KADEME[0], NOTR_GRI, RISK_KADEME[0], RISK]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=etiket, x=[100] * 5, orientation="h", marker=dict(color="#f1f4f8"), hoverinfo="skip"))
    fig.add_trace(go.Bar(y=etiket, x=deger, orientation="h", marker=dict(color=renk),
                         hovertext=[T(f"{e}: {a} yorum", f"{e}: {a} reviews") for e, a in zip(etiket, adet)], hoverinfo="text"))
    for e, d, a in zip(etiket, deger, adet):
        fig.add_annotation(x=103, y=e, text=T(f"<b>%{d:.0f}</b>  ({a})", f"<b>{d:.0f}%</b>  ({a})"), showarrow=False,
                           xanchor="left", font=dict(size=12, color=MUREKKEP))
    fig.update_xaxes(range=[0, 130], visible=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, ticksuffix="  ", tickfont=dict(size=13))
    fig = _duzen(fig, 250, barmode="overlay", bargap=0.42, barcornerradius=6, margin=dict(l=8, r=8, t=8, b=8))
    fig.update_yaxes(showline=False)
    return fig


def hizmet_radar(temalar, ovgu, sikayet):
    """Hizmet profili: radar (örümcek ağı). Her eksen bir hizmet teması; deniz yeşili alan övgü, mercan alan şikâyet
    eden yorum sayısı. Hangi temada şikâyetin övgüyü geçtiği şekilden okunur."""
    kapali = lambda v: list(v) + [v[0]]  # noqa: E731
    th = kapali(temalar)
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=kapali(ovgu), theta=th, name=T("Övgü", "Praise"), fill="toself",
                                  line=dict(color=FIRSAT, width=2), fillcolor="rgba(31,157,138,.18)",
                                  hovertemplate=T("<b>%{theta}</b><br>övgü: %{r} yorum<extra></extra>",
                                                  "<b>%{theta}</b><br>praise: %{r} reviews<extra></extra>")))
    fig.add_trace(go.Scatterpolar(r=kapali(sikayet), theta=th, name=T("Şikâyet", "Complaint"), fill="toself",
                                  line=dict(color=RISK, width=2), fillcolor="rgba(229,83,75,.20)",
                                  hovertemplate=T("<b>%{theta}</b><br>şikâyet: %{r} yorum<extra></extra>",
                                                  "<b>%{theta}</b><br>complaint: %{r} reviews<extra></extra>")))
    fig.update_layout(polar=dict(bgcolor=ZEMIN, radialaxis=dict(showline=False, gridcolor=IZGARA, tickfont=dict(size=10, color=IKINCIL),
                                                                  angle=90, tickangle=90),
                                 angularaxis=dict(gridcolor=IZGARA, linecolor=EKSEN, tickfont=dict(size=12, color=MUREKKEP))))
    return _duzen(fig, 360, showlegend=True, margin=dict(l=70, r=70, t=40, b=30),
                  legend=dict(orientation="h", y=1.08, yanchor="bottom", x=0.5, xanchor="center", font=dict(size=12)))



# ==== Genel bakış (2026-12-12, premium koyu/açık tema) =================================================================
def pazar_konum_haritasi(noktalar, koyu=True):
    """Pazarlar: x = talep (değerlendirme, log), y = rekabet yoğunluğu (talep alan marka sayısı), kabarcık = incelenen yorum,
    renk yoğunluğu = en büyük fırsatın memnuniyetsizlik oranı (vurgu rengi). Sakin: ince eksen, ızgara yok denecek kadar."""
    import math
    yazi = "#9AA3AE" if koyu else "#5B6573"
    cizgi = "rgba(255,255,255,.07)" if koyu else "rgba(15,23,42,.08)"
    vurgu = "#2FBF8F" if koyu else "#1F9D7A"
    en = max((n["yorum"] for n in noktalar), default=1) or 1
    fig = go.Figure(go.Scatter(
        x=[n["talep"] for n in noktalar], y=[n["marka"] for n in noktalar], mode="markers+text",
        text=[n["ad"] for n in noktalar], textposition="top center",
        textfont=dict(size=12, color="#E8EAED" if koyu else "#0F1720", family=YAZI),
        marker=dict(size=[16 + 30 * math.sqrt(n["yorum"] / en) for n in noktalar],
                    color=[n["guc"] for n in noktalar], cmin=0, cmax=0.6,
                    colorscale=[[0, "rgba(47,191,143,.18)" if koyu else "rgba(31,157,122,.15)"], [1, vurgu]],
                    line=dict(color=vurgu, width=1)),
        customdata=[n["anahtar"] for n in noktalar], hovertext=[n["hover"] for n in noktalar], hoverinfo="text", cliponaxis=False))
    fig.update_layout(height=320, margin=dict(l=8, r=16, t=16, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family=YAZI, size=12, color=yazi), showlegend=False,
                      dragmode=False, separators=T(",.", ".,"),
                      hoverlabel=dict(bgcolor="#1A1E24" if koyu else "#FFFFFF", bordercolor=cizgi,
                                      font=dict(family=YAZI, color="#E8EAED" if koyu else "#0F1720")))
    fig.update_xaxes(type="log", dtick=1, tickformat=",.0f", title_text=T("Talep (değerlendirme, log ölçek) →", "Demand (ratings, log scale) →"),
                     gridcolor=cizgi, zeroline=False, showline=False, tickfont=dict(color=yazi), fixedrange=True)
    fig.update_yaxes(title_text=T("Rekabet yoğunluğu (marka sayısı) →", "Competition density (brands) →"),
                     gridcolor=cizgi, zeroline=False, showline=False, tickfont=dict(color=yazi), fixedrange=True)
    return fig
