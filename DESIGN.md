---
colors:
  navy-ink: "#0b1f3a"
  navy-deep: "#1e3a6b"
  steel-blue: "#3d5a94"
  steel-blue-wash: "#eef2f9"
  sea-green: "#1f9d8a"
  sea-green-deep: "#14695d"
  sea-green-wash: "#eef8f6"
  coral: "#d8473f"
  coral-deep: "#b2342c"
  coral-wash: "#fdf1f0"
  brand-mint: "#34d399"
  navy-mid: "#13305a"
  navy-text: "#c7d2e3"
  navy-muted: "#9fb0c8"
  hero-text: "#d7e3f2"
  selection-blue: "#cfe0f5"
  mist: "#e7eaf0"
  rule: "#d5dde8"
  surface-soft: "#f8fafc"
  sea-green-text: "#3d6a63"
  coral-text: "#8a4440"
  amber-wash: "#fff7ed"
  ink: "#0f172a"
  slate-text: "#4f5d73"
  paper: "#f6f7fb"
  surface: "#ffffff"
typography:
  caption:
    fontFamily: "IBM Plex Sans"
    fontSize: "0.8rem"
    fontWeight: 400
  small:
    fontFamily: "IBM Plex Sans"
    fontSize: "0.875rem"
    fontWeight: 400
  stat:
    fontFamily: "IBM Plex Sans"
    fontSize: "2.125rem"
    fontWeight: 700
  kpi:
    fontFamily: "IBM Plex Sans"
    fontSize: "1.375rem"
    fontWeight: 650
  display:
    fontFamily: "IBM Plex Sans"
    fontSize: "clamp(2.2rem, 5vw, 3.6rem)"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "IBM Plex Sans"
    fontSize: "1.625rem"
    fontWeight: 700
    letterSpacing: "-0.02em"
  title:
    fontFamily: "IBM Plex Sans"
    fontSize: "1.125rem"
    fontWeight: 650
  body:
    fontFamily: "IBM Plex Sans"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.55
    fontFeature: "tnum"
  label:
    fontFamily: "IBM Plex Sans"
    fontSize: "0.8rem"
    fontWeight: 600
rounded:
  sm: "8px"
  md: "14px"
  pill: "999px"
spacing:
  gutter: "32px"
  gutter-mobile: "16px"
  card: "20px 22px"
  grid-gap: "14px"
components:
  button-primary:
    backgroundColor: "{colors.navy-deep}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    height: "40px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.card}"
  kpi-opportunity:
    backgroundColor: "{colors.sea-green-wash}"
    textColor: "{colors.sea-green-deep}"
    rounded: "{rounded.md}"
  kpi-risk:
    backgroundColor: "{colors.coral-wash}"
    textColor: "{colors.coral-deep}"
    rounded: "{rounded.md}"
---

# Design System: Market Gap Analyzer

## Overview
**Creative North Star: "The Analyst's Desk"**

Sakin, açık zeminli bir analiz masası: lacivert çerçeve, beyaz kâğıt kartlar, renk yalnızca anlam taşıdığında. Kullanıcı
(pazara girecek şirket ya da alışveriş yapan kişi) hızlı karar vermek ister; her ekran önce sonucu, sonra kanıtı gösterir.
Görsel karakter: güvenilir, ölçülü, veriye saygılı. Karşı-referanslar (kullanıcının reddettikleri): koyu "premium SaaS"
uygulama kabuğu, KPI scorecard kartları, somon/parlak yeşil, her grafikte kırmızı-yeşil, emoji, yapay zekâ klişeleri.

## Colors

### Primary
- **Navy Ink** (#0b1f3a): üst bant, footer, kahraman bölümü; markanın zemini.
- **Navy Deep** (#1e3a6b): ana düğme, seçili sekme, bağlantı vurgusu.
- **Steel Blue** (#3d5a94) ve **Steel Blue Wash** (#eef2f9): nötr bilgi, sıralı kategoriler (segment: açık mavi ekonomik → koyu lacivert premium), bilgi kutuları.

### Semantic
- **Sea Green** (#1f9d8a) / **Sea Green Deep** (#14695d) / **Wash** (#eef8f6): fırsat, memnun, iyi.
- **Coral** (#d8473f) / **Coral Deep** (#b2342c) / **Wash** (#fdf1f0): şikâyet, risk, memnun değil. Ton zeminde yazı her zaman Deep tonla.
- **Brand Mint** (#34d399): yalnızca logo ve kahraman başlığındaki vurgu ("Gap").

### Neutral
- **Ink** (#0f172a) metin, **Slate Text** (#4f5d73) ikincil metin (beyaz ve #f6f7fb üstünde ≥ 5,5:1), **Paper** (#f6f7fb) sayfa, **Surface** (#ffffff) kart.

**The Meaning-Only Rule.** Yeşil ve kırmızı yalnızca iyi/kötü anlatan yerde; diğer her şey lacivert-mavi ailesinde.
**The Tinted Secondary Rule.** Renkli zemindeki ikincil yazı o rengin koyu tonundan gelir, griden değil.

## Typography
**Font:** IBM Plex Sans (yedek: system-ui). Teknik ama sıcak; Türkçe karakterler ve tablo rakamları güçlü. Tüm rakamlar `tnum`.

### Hierarchy
- **Display** (700, clamp 2.2–3.6rem, 1.08, -0.03em): yalnızca giriş başlığı.
- **Headline** (700, 1.625rem): sayfa ve bölüm başlıkları (h1/h2).
- **Title** (650, 1.125rem): kart başlıkları (h2 rapor kartları, h3 alt kartlar). Başlık seviyesi atlanmaz.
- **Body** (400, 0.9375rem = 15px, 1.55, ölçü ≤ 62ch ≈ 75–80 karakter): açıklamalar `p.soluk`, `.kart-aciklama` en fazla 62ch genişlikte.
- **Stat / KPI** (700 2.125rem, 650 1.375rem): sayaç ve KPI değerleri.
- **Small / Caption** (0.875rem / 0.8rem): tablo, açıklama, dipnot.
- **Label** (600, 0.8rem): KPI başlıkları, filtre etiketi. Büyük harf "eyebrow" etiket kullanılmaz.

## Layout
En geniş 1440 px içerik, 32 px kenar boşluğu (telefonda 16 px). Izgaralar `auto-fit` (2/3/4/6 sütun). Grafikler en az 420 px
genişlikte; sığmazsa kendi kutusunda yana kayar, sayfa hiç kaymaz.

## Elevation & Depth
Hafif katmanlı: kartlar beyaz, 1 px çok açık kenarlık + yumuşak gölge (`0 1px 2px` + `0 8px 24px`, düşük opaklık). Renkli parlama yok.

## Shapes
Köşe ölçeği yalnızca üç değer: 8 px (düğme, girdi, küçük kutu), 14 px (kart, panel), 999 px (çip, çubuk, yuvarlak). Yuvarlak kartta tek kenar çizgisi (üst ya da sol çubuk) kullanılmaz; vurgu tam kenarlık + ton zeminle verilir.

## Components
- **Kart:** beyaz, 14 px köşe, 20/22 px iç boşluk; başlık + kısa açıklama + içerik + "Tablo görünümü".
- **KPI kutusu:** düz kart; fırsat ve risk varyantı ton zemin + tam ton kenarlık, değer Deep tonla.
- **Filtre çubuğu:** açılır listeler (yorum sayısıyla), aktifken deniz yeşili kenarlık; en az 20 yorumlu seçenekler.
- **Açılır satır (summary):** en az 44 px dokunma alanı.
- **Grafik:** Plotly, ilk grafikte geç yüklenir; tema renkleri `web/grafikler.py`.

## Do's and Don'ts
- **Do:** önce sonucu söyleyen başlık, sonra kanıt; az veriyi "az veri" diye işaretle; her grafiğe tablo görünümü ekle.
- **Do:** kontrast ≥ 4,5:1; görünür odak halkası; hareket azaltma tercihine uy.
- **Don't:** simge yerine glif/emoji (▲, ℹ, ⚠); başlık üstü "eyebrow" rozet; ikon kutucuğu + başlık şablon kartı; arka plan ışıltısı.
- **Don't:** koyu uygulama kabuğu, scorecard kartları, gökkuşağı grafikler (kullanıcı reddetti).
