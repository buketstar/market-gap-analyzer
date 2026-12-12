// Market Gap Analyzer — tek sayfalık önyüz. Veriyi Python arka ucundan (web/sunucu.py) JSON olarak alır.
//
// Sayfalar adres çubuğundaki # ile seçilir:
//   #/                      giriş (tüketici mi, şirket mi?)
//   #/tuketici              tüketici: arama + incelenmiş ürün grupları
//   #/tuketici/<kategori>   tüketici: ürün karneleri
//   #/sirket                şirket: arama + analiz başlatma + analiz edilmiş pazarlar
//   #/sirket/<kategori>/<sekme>   şirket: pazar raporu (özet, pazar, fırsat, satıcı, kapsam, F1, karşılaştırma)
//   #/is/<id>/<rol>         analiz ilerlemesi
//
// İki dil (2026-12-08): sağ üstteki TR / EN. Sayfa metinleri t("Türkçe", "English") ile yan yana yazılır; seçim
// tarayıcıda hatırlanır ve her API çağrısına ?dil=en eklenir (sunucu grafik ve veri metinlerini çevirir).
//
// Güvenlik: yorum metinleri ve ürün adları dış kaynaklı → her zaman metin olarak eklenir (innerHTML yok).

// ================================================================ dil
let DIL = (() => { try { return localStorage.getItem("dil") === "en" ? "en" : "tr"; } catch (e) { return "tr"; } })();
const t = (tr, en) => (DIL === "en" ? en : tr);
const yz = n => (n == null ? "—" : t(`%${n}`, `${n}%`));          // yüzde: %40 / 40%
const YEREL = () => t("tr-TR", "en-GB");

function dilDegistir(yeni) {
  DIL = yeni;
  try { localStorage.setItem("dil", yeni); } catch (e) { /* gizli pencere: yalnızca bu oturum */ }
  sabitMetinleriCevir();
  yonlendir();
}

// index.html'deki sabit metinler (üst menü, footer): data-en özniteliği olan öğeler
function sabitMetinleriCevir() {
  document.documentElement.lang = DIL;
  document.querySelectorAll("[data-en]").forEach(e => {
    if (e.dataset.tr === undefined) e.dataset.tr = e.textContent;
    e.textContent = DIL === "en" ? e.dataset.en : e.dataset.tr;
  });
  document.querySelectorAll(".dil-dugme").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.dil === DIL)));
}

// ================================================================ yardımcılar
function h(etiket, nitelik, ...cocuklar) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(nitelik || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const c of cocuklar.flat(Infinity)) {
    if (c === null || c === undefined || c === false) continue;
    e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return e;
}

// Kabın içeriğini değiştirir; `kosul && öğe` kalıbından gelen false/0/null atlanır
// (yerleşik replaceChildren bunları "false", "0" diye ekrana yazar).
function doldur(kap, ...cocuklar) {
  kap.replaceChildren(...cocuklar.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false && c !== 0 && c !== ""));
}

async function api(yol, secenek) {
  const adres = DIL === "en" ? yol + (yol.includes("?") ? "&" : "?") + "dil=en" : yol;
  const yanit = await fetch(adres, secenek);
  if (!yanit.ok) throw new Error(t(`Sunucu hatası (${yanit.status})`, `Server error (${yanit.status})`));
  return yanit.json();
}

// Sayfa adresi: yol("sirket", "termos bardak", "firsat") → "#/sirket/termos%20bardak/firsat"
function yol(...parcalar) {
  return "#/" + parcalar.filter(p => p !== undefined && p !== null && p !== "").map(p => encodeURIComponent(p)).join("/");
}

function git(adres) {
  location.hash = adres;
}

const q = k => new URLSearchParams({ k });
const tarih = iso => iso ? new Date(iso).toLocaleDateString(YEREL()) : "";
const bin = x => x == null ? "—" : Math.round(x).toLocaleString(YEREL());

// Gösterge kutuları. k.ton: "firsat" (yeşil vurgu) | "risk" (kırmızı vurgu) | yok (nötr)
function kutular(liste, sinif = "izgara-4") {
  return h("div", { class: `izgara ${sinif}` }, liste.map(k =>
    h("div", { class: "kutu" + (k.ton ? ` kutu-${k.ton}` : "") }, h("div", { class: "kutu-baslik" }, k.baslik),
      h("div", { class: "kutu-deger" }, k.deger), h("div", { class: "kutu-alt" }, k.alt || ""))));
}

function kart(baslik, aciklama, ...icerik) {
  return h("section", { class: "kart" }, baslik && h("h3", { class: "kart-baslik" }, baslik),
    aciklama && h("p", { class: "kart-aciklama" }, aciklama), ...icerik);
}

function tablo(satirlar) {
  if (!satirlar || !satirlar.length) return h("p", { class: "soluk" }, t("Veri yok.", "No data."));
  const sutunlar = Object.keys(satirlar[0]);
  return h("div", { class: "tablo-kaydir" }, h("table", { class: "tablo" },
    h("thead", {}, h("tr", {}, sutunlar.map(s => h("th", {}, s)))),
    h("tbody", {}, satirlar.map(r => h("tr", {}, sutunlar.map(s => h("td", {}, r[s] ?? "—")))))));
}

function tabloGorunumu(satirlar, baslik) {
  return h("details", { class: "tablo-kap" }, h("summary", {}, baslik || t("Tablo görünümü", "Table view")), tablo(satirlar));
}

// Grafik Python'da (Plotly) hazırlanır; burada yalnızca çizilir.
// Dar ekranda (telefon, küçültülmüş pencere) grafik ezilmesin: grafiğin en az genişliği var, sığmazsa kendi kutusu
// içinde yana kaydırılır (sayfa değil). minGenislik: px (ısı haritası gibi çok sütunlu grafiklerde daha geniş).
function grafik(sekil, minGenislik = 420) {
  const div = h("div", { class: "grafik", style: `min-width:${minGenislik}px` });
  const kap = h("div", { class: "grafik-kaydir" }, div);
  const ipucu = h("p", { class: "kaydir-ipucu", hidden: "" }, t("← Grafiğin tamamı için yana kaydırın →", "← Scroll sideways to see the whole chart →"));
  requestAnimationFrame(() => {
    Plotly.newPlot(div, sekil.data, sekil.layout, { displayModeBar: false, responsive: true, scrollZoom: false, doubleClick: false })
      .then(() => {
        // Grafiğe tıklayarak filtre: sunucu tıklanabilir öğelere "seg:premium", "pl:Trendyol", "marka:Stanley" koyar
        if (!sekil.data.some(tr => tr.customdata)) return;
        div.classList.add("tiklanir");
        div.on("plotly_click", ev => {
          let cd = ev.points && ev.points[0] && ev.points[0].customdata;
          if (Array.isArray(cd)) cd = cd[0];
          if (typeof cd === "string" && cd.includes(":")) grafikFiltresi(cd);
        });
      });
    ipucu.hidden = kap.scrollWidth <= kap.clientWidth + 1;
  });
  return [kap, ipucu];
}

function alintilar(liste) {
  return h("ul", { class: "alintilar" }, liste.map(([kaynak, metin]) =>
    h("li", {}, h("span", { class: "alinti" }, `“${metin}”`), h("span", { class: "soluk" }, ` — ${kaynak}`))));
}

const bos = (mesaj, ...ek) => h("div", { class: "bos" }, h("p", {}, mesaj), ...ek);
const yukleniyor = () => h("div", { class: "yukleniyor" }, t("Yükleniyor…", "Loading…"));
const hataGoster = (kap, e) => doldur(kap, bos(t(`Bir sorun oluştu: ${e.message}`, `Something went wrong: ${e.message}`)));

// Sade çizgi ikonlar (emoji yerine; kullanıcı: "AI emojilerini kaldır", 2026-12-08)
const IKONLAR = {
  grafik: '<path d="M4 19h16M7 15l4-4 3 3 5-6"/><path d="M15 8h4v4"/>',
  // Yorum balonları: müşteri yorumlarını okuyup karar veren tüketici
  balon: '<path d="M4 5h11a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H9l-4 3.5V15H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/>' +
         '<path d="M19 9h1a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-1v2.5L16 19h-4a2 2 0 0 1-1.6-.8"/>' +
         '<path d="M6 9h7M6 12h4"/>',
};
function ikon(ad) {
  const d = h("div", { class: "secim-ikon", "aria-hidden": "true" });
  d.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" ` +
    `stroke-linejoin="round">${IKONLAR[ad]}</svg>`;
  return d;
}

// ================================================================ kapsam bilgi kutusu
// "Kapsam" soyut bir kavram: tek cümle + tek örnek, sade dille (kullanıcı geri bildirimi: kısa olsun, teknik durmasın).
function kapsamBilgiKutusu() {
  return h("div", { class: "bilgi-kutusu", role: "note" },
    h("p", {}, h("b", {}, t("ℹ Kapsam nedir? ", "ℹ What is scope? ")),
      t("Hangi ürünlere bakılacağını siz söylersiniz.", "You decide which products are analysed.")),
    h("p", {}, h("b", {}, t("Örnek: ", "Example: ")), t("“kulaklık” ararken kapsama ", "searching “headphones” with the scope "),
      h("i", {}, t("“Sadece kablosuz kulak içi kulaklıklar”", "“Only wireless in-ear headphones”")), t(" yazarsanız:", ":")),
    h("p", { class: "bilgi-ornekler" },
      h("span", { class: "etiket-girer" }, "✓ AirPods"),
      h("span", { class: "etiket-girmez" }, t("✕ kulak üstü kulaklık", "✕ over-ear headphones")),
      h("span", { class: "etiket-girmez" }, t("✕ kablolu kulaklık", "✕ wired earphones")),
      h("span", { class: "etiket-girmez" }, t("✕ kılıf", "✕ case"))),
    h("p", { class: "soluk" }, t("Boş bırakırsanız sadece kılıf, yedek parça gibi aksesuarlar çıkarılır.",
      "If left empty, only accessories such as cases and spare parts are removed.")));
}

// ================================================================ arama ve analiz başlatma
// Hazır kategori → sonuç sayfası; değilse şirket doğrudan analiz başlatır, tüketiciye sorulur.
function aramaKutusu(rol, yerTutucu, kapsamAlani) {
  const girdi = h("input", { type: "search", class: "ara-girdi", placeholder: yerTutucu, autocomplete: "off",
                             "aria-label": t("Ürün kategorisi", "Product category") });
  const kapsam = kapsamAlani ? h("textarea", { class: "kapsam", rows: 2,
    placeholder: t("Ör. Yalnızca robot süpürgeler; aksesuar ve yedek parçalar hariç.",
                   "E.g. Only robot vacuums; accessories and spare parts excluded.") }) : null;
  const sonuc = h("div", { class: "ara-sonuc" });
  async function ara(ev) {
    ev.preventDefault();
    doldur(sonuc);
    try {
      const c = await api(`/api/ara?${new URLSearchParams({ q: girdi.value })}`);
      if (c.hata) { doldur(sonuc, h("p", { class: "uyari" }, c.hata)); return; }
      if (c.hazir) { git(yol(rol, c.kategori)); return; }
      if (rol === "sirket") { await analizBaslat(c.kategori, kapsam && kapsam.value, rol); return; }
      doldur(sonuc, analizYokKutusu(c.kategori, rol));
    } catch (e) { hataGoster(sonuc, e); }
  }
  return h("form", { class: "arama", onsubmit: ara },
    h("div", { class: "ara-satir" }, girdi, h("button", { class: "btn btn-ana", type: "submit" }, t("Ara", "Search"))),
    kapsam && h("details", { class: "kapsam-kap" },
      h("summary", {}, t("Kapsam (isteğe bağlı) — hangi ürünler analize girsin?", "Scope (optional) — which products should be analysed?")),
      kapsamBilgiKutusu(), kapsam),
    DIL === "en" && h("p", { class: "soluk" }, t("", "New analyses search Turkish marketplaces, so type the category in " +
      "Turkish for the best results (e.g. “robot süpürge” for robot vacuum).")),
    sonuc);
}

function analizYokKutusu(kategori, rol) {
  return bos("", h("p", {}, t("", "No analysis yet for "), h("b", {}, `“${kategori}”`), t(" için henüz analiz yok.", ".")),
    h("p", { class: "soluk" }, t("Analiz 5 platformu tarar, yorumları toplar ve yapay zekâ ile inceler. Yaklaşık " +
      "15–25 dakika sürer; ilerlemeyi izleyebilirsiniz. Amazon taraması için bir Chrome penceresi açılabilir, kapatmayın.",
      "The analysis scans 5 platforms, collects reviews and studies them with AI. It takes about 15–25 minutes and you " +
      "can follow the progress. A Chrome window may open for the Amazon scan — do not close it.")),
    h("button", { class: "btn btn-ana", onclick: () => analizBaslat(kategori, null, rol) }, t("Analizi başlat", "Start analysis")));
}

async function analizBaslat(kategori, kapsam, rol) {
  const c = await api("/api/is", { method: "POST", headers: { "Content-Type": "application/json" },
                                   body: JSON.stringify({ kategori, kapsam }) });
  if (c.hata) { alert(c.hata); return; }
  git(yol("is", c.is_id, rol));
}

function pazarKartlari(pazarlar, rol, altMetin) {
  return h("div", { class: "izgara izgara-3" }, pazarlar.map(p =>
    h("a", { class: "pazar-karti", href: yol(rol, p.ad) },
      h("h4", {}, p.goster || p.ad), h("div", { class: "soluk" }, altMetin(p)),
      h("div", { class: "kart-olcu" }, rol === "sirket"
        ? (p.firsat ? t(`En büyük fırsat: ${p.firsat}`, `Biggest opportunity: ${p.firsat}`) : "")
        : (p.sikayet.length ? t(`En çok şikâyet: ${p.sikayet.join(", ")}`, `Most complaints: ${p.sikayet.join(", ")}`) : "")))));
}

// ================================================================ giriş
async function girisSayfasi(sayfa) {
  document.title = t("Market Gap Analyzer — Pazardaki boşluğu müşterinin sesinden bulun",
                     "Market Gap Analyzer — Find the market gap in the voice of the customer");
  const sayac = h("div", { class: "sayaclar" });
  const sonPazarlar = h("div", { class: "son-pazarlar" });
  const adim = (no, baslik, metin) => h("div", { class: "adim-karti" }, h("div", { class: "adim-no" }, no),
    h("h3", {}, baslik), h("p", {}, metin));
  doldur(sayfa,
    h("section", { class: "kahraman-giris" },
      h("div", { class: "kahraman-ic" },
        h("span", { class: "rozet" }, t("Yapay zekâ destekli pazar araştırması", "AI-powered market research")),
        DIL === "en"
          ? h("h1", {}, "Find the market gap in ", h("span", { class: "vurgu-metin" }, "the voice of the customer"), ".")
          : h("h1", {}, "Pazardaki boşluğu ", h("span", { class: "vurgu-metin" }, "müşterinin sesinden"), " bulun."),
        h("p", { class: "kahraman-alt" }, t("Market Gap Analyzer; Trendyol, Hepsiburada, Amazon, n11 ve AliExpress'teki ürünleri " +
          "ve binlerce müşteri yorumunu inceler. Rakiplerin nerede yetersiz kaldığını, hangi segmentte boşluk olduğunu ve " +
          "satış kanalındaki riskleri dakikalar içinde raporlar.",
          "Market Gap Analyzer studies products and thousands of customer reviews on Trendyol, Hepsiburada, Amazon, n11 " +
          "and AliExpress. In minutes it reports where competitors fall short, which segment has a gap and what the " +
          "risks are in the sales channel.")),
        h("div", { class: "kahraman-dugmeler" },
          h("a", { class: "btn btn-buyuk btn-beyaz", href: yol("sirket") }, t("Pazar analizi başlat", "Start a market analysis")),
          h("a", { class: "btn btn-buyuk btn-cerceve", href: yol("tuketici") }, t("Ürün karşılaştır", "Compare products"))),
        sayac)),
    h("section", { class: "bolum-blok" },
      h("h2", { class: "bolum-baslik" }, t("Kimin için?", "Who is it for?")),
      h("div", { class: "izgara izgara-2" },
        h("a", { class: "secim", href: yol("sirket") },
          ikon("grafik"),
          h("h3", {}, t("Pazara ürün sunacak şirketler", "Companies launching a product")),
          h("ul", { class: "secim-liste" },
            h("li", {}, t("Fırsat haritası: müşteri neyi önemsiyor, nerede memnun değil",
                          "Opportunity map: what customers care about and where they are dissatisfied")),
            h("li", {}, t("Segment, fiyat ve marka yoğunluğu analizi", "Segment, price and brand concentration analysis")),
            h("li", {}, t("Satıcı ve teslimat kaynaklı riskler", "Risks from sellers and delivery"))),
          h("span", { class: "secim-git" }, t("Şirket paneline git →", "Go to the company dashboard →"))),
        h("a", { class: "secim", href: yol("tuketici") },
          ikon("balon"),
          h("h3", {}, t("Satın almayı düşünenler", "Shoppers about to buy")),
          h("ul", { class: "secim-liste" },
            h("li", {}, t("Modellerin yorumlara göre karnesi", "A report card for each model, based on reviews")),
            h("li", {}, t("En çok şikâyet edilen konular", "The most complained-about issues")),
            h("li", {}, t("Dikkat edilmesi gereken satıcılar", "Sellers to watch out for"))),
          h("span", { class: "secim-git" }, t("Ürünleri karşılaştır →", "Compare products →"))))),
    h("section", { class: "bolum-blok" },
      h("h2", { class: "bolum-baslik" }, t("Nasıl çalışır?", "How does it work?")),
      h("div", { class: "izgara izgara-4" },
        adim("1", t("Pazarı tarar", "Scans the market"), t("5 platformda aramanın öne çıkan ürünlerini; fiyat, puan ve talebiyle toplar.",
          "Collects the top search results on 5 platforms with their price, rating and demand.")),
        adim("2", t("Rakipleri seçer", "Picks competitors"), t("Yapay zekâ ajanı her fiyat segmentinden temsilî ürünleri seçer, kapsam dışını ayıklar.",
          "An AI agent picks representative products from every price segment and filters out what is out of scope.")),
        adim("3", t("Müşteriyi dinler", "Listens to customers"), t("En yeni yorumları okur; konuları, memnuniyeti ve satıcı sorunlarını çıkarır.",
          "Reads the newest reviews and extracts topics, satisfaction and seller problems.")),
        adim("4", t("Boşluğu raporlar", "Reports the gap"), t("Fırsatları skorlar, kanıtlarıyla gösterir: nereden girmeli, neye dikkat etmeli.",
          "Scores the opportunities and shows the evidence: where to enter and what to watch out for.")))),
    h("section", { class: "bolum-blok" }, h("h2", { class: "bolum-baslik" }, t("Son analizler", "Recent analyses")), sonPazarlar));
  try {
    const { pazarlar } = await api("/api/pazarlar");
    const hazir = pazarlar.filter(p => p.hazir);
    const top = (a) => hazir.reduce((t_, p) => t_ + (p[a] || 0), 0);
    doldur(sayac,
      [[hazir.length, t("pazar analiz edildi", "markets analysed")], [top("taranan"), t("ürün tarandı", "products scanned")],
       [top("yorum"), t("yorum yapay zekâyla okundu", "reviews read by AI")]]
        .map(([n, ad]) => h("div", { class: "sayac" }, h("b", {}, bin(n)), h("span", {}, ad))));
    doldur(sonPazarlar, hazir.length ? h("div", { class: "cip-satir" }, hazir.slice(0, 8).map(p =>
      h("a", { class: "pazar-cipi", href: yol("sirket", p.ad) }, h("b", {}, p.goster || p.ad),
        p.firsat && h("span", {}, `▲ ${p.firsat}`)))) : bos(t("Henüz analiz yok.", "No analyses yet.")));
  } catch (e) { hataGoster(sonPazarlar, e); }
}

// ================================================================ tüketici
async function tuketiciAna(sayfa) {
  document.title = t("Satın almadan önce · Market Gap Analyzer", "Before you buy · Market Gap Analyzer");
  doldur(sayfa, h("h1", { class: "sayfa-baslik" }, t("Ne almayı düşünüyorsunuz?", "What are you thinking of buying?")),
    aramaKutusu("tuketici", t("Ör. robot süpürge, termos bardak, spor ayakkabı", "E.g. robot vacuum, insulated mug, sneakers"), false),
    yukleniyor());
  try {
    const { pazarlar } = await api("/api/pazarlar");
    const hazir = pazarlar.filter(p => p.hazir);
    sayfa.lastChild.replaceWith(h("h2", { class: "bolum" }, t("İncelenmiş ürün grupları", "Product groups already studied")),
      hazir.length ? pazarKartlari(hazir, "tuketici", p => t(`${p.rakip} ürün incelendi · ${p.yorum} yorum`,
                                                             `${p.rakip} products studied · ${p.yorum} reviews`))
                   : bos(t("Henüz incelenmiş ürün grubu yok.", "No product group studied yet.")));
  } catch (e) { hataGoster(sayfa.lastChild, e); }
}

async function tuketiciRapor(sayfa, k) {
  doldur(sayfa, yukleniyor());
  let d;
  try { d = await api(`/api/tuketici?${q(k)}`); }
  catch (e) { return hataGoster(sayfa, e); }
  const ad = d.goster || k;
  document.title = t(`${ad}: almadan önce · Market Gap Analyzer`, `${ad}: before you buy · Market Gap Analyzer`);
  if (!d.hazir) return doldur(sayfa, h("h1", { class: "sayfa-baslik" }, ad), analizYokKutusu(k, "tuketici"));
  const TUMU = t("tümü", "all");
  const sira = [t("ekonomik", "budget"), t("orta", "mid-range"), "premium"];
  const segmentler = [TUMU, ...[...new Set(d.urunler.map(u => u.segment))]
    .sort((a, b) => (sira.indexOf(a) + 1 || 9) - (sira.indexOf(b) + 1 || 9))];
  const kartlar = h("div", { class: "izgara izgara-3" });
  const cipler = segmentler.map(s => h("button", { class: "cip", type: "button", "aria-pressed": String(s === TUMU),
    onclick: () => { cipler.forEach(c => c.setAttribute("aria-pressed", String(c.textContent === s))); goster(s); } }, s));
  const goster = s => doldur(kartlar, d.urunler.filter(u => s === TUMU || u.segment === s).map(urunKarti));
  doldur(sayfa,
    h("h1", { class: "sayfa-baslik" }, t(`${ad}: almadan önce`, `${ad}: before you buy`)),
    h("p", { class: "soluk" }, t(`${d.urunler.length} ürünün ${d.yorum} yorumu yapay zekâ ile incelendi.`,
                                 `${d.yorum} reviews of ${d.urunler.length} products were studied with AI.`)),
    h("div", { class: "izgara izgara-2" },
      kart(t("Bu üründe en çok şikâyet edilenler", "Most common complaints for this product"),
        t("Satın alırken bu konuları ürün açıklamasında ve yorumlarda kontrol edin.",
          "When buying, check these points in the product description and reviews."),
        h("ul", {}, d.dikkat.map(x => h("li", {}, h("b", {}, x.konu),
          t(`: bahsedenlerin %${x.olumsuzluk}'i memnun değil (${x.etkilenen}/${x.rakip} üründe)`,
            `: ${x.olumsuzluk}% of those who mention it are dissatisfied (${x.etkilenen}/${x.rakip} products)`),
          x.kanit && h("div", { class: "soluk alinti" }, `“${x.kanit}”`))))),
      kart(t("Satıcıya dikkat", "Watch the seller"), null, d.satici_notlari.length
        ? h("ul", {}, d.satici_notlari.map(n => h("li", {}, n)))
        : h("p", { class: "soluk" }, t("Bu ürün grubunda satıcı kaynaklı belirgin bir sorun görülmedi.",
                                       "No clear seller-related problem was found in this product group.")))),
    h("div", { class: "filtre-satir" }, h("span", { class: "soluk" }, t("Fiyat segmenti:", "Price segment:")), cipler),
    kartlar,
    h("p", { class: "soluk" }, t("Sıralama, incelenen yorumlarda ürün şikâyeti olmayanların oranına göredir. Her ürün için " +
      "en yeni (en fazla) 30 yorum incelenir. Bu bir satın alma önerisi değil, müşteri yorumlarının özetidir.",
      "Products are ranked by the share of reviews without a product complaint. The newest (at most) 30 reviews of " +
      "each product are studied. This is a summary of customer reviews, not a buying recommendation.")));
  goster(TUMU);
}

function urunKarti(u) {
  const para = u.para_birimi === "TRY" ? t("TL", "TRY") : (u.para_birimi || "");
  const oran = u.sikayetsiz_oran == null ? null : Math.round(100 * u.sikayetsiz_oran);
  const kisa = u.ad.length > 90 ? u.ad.slice(0, 90) + "…" : u.ad;
  const ilkSikayet = u.sikayet[0] && u.kanit[u.sikayet[0][0]];
  return h("article", { class: "urun-karti" },
    h("div", { class: "soluk" }, `${u.marka || t("Markasız", "Unbranded")} · ${u.platform} · ${u.segment}`),
    h("h3", { class: "urun-ad", title: u.ad }, kisa),
    h("div", { class: "urun-ust" },
      h("span", { class: "urun-fiyat" }, u.fiyat != null ? `${bin(u.fiyat)} ${para}` : t("fiyat yok", "no price")),
      h("span", { class: "soluk" }, u.puan != null
        ? `★ ${u.puan.toFixed(1)}${u.degerlendirme ? t(` (${bin(u.degerlendirme)} değerlendirme)`, ` (${bin(u.degerlendirme)} ratings)`) : ""}`
        : t("puan yok", "no rating"))),
    h("div", { class: "cubuk", role: "img", "aria-label": t(`Şikâyetsiz yorum oranı %${oran}`, `Share of reviews without complaints ${oran}%`) },
      h("div", { class: "cubuk-dolu", style: `width:${oran || 0}%` })),
    h("div", { class: "kart-olcu" }, t(`İncelenen ${u.yorum} yorumun %${oran}'inde ürün şikâyeti yok`,
                                       `${oran}% of ${u.yorum} reviews studied have no product complaint`)),
    h("div", { class: "satir" }, h("span", { class: "soluk" }, t("Övülen: ", "Praised: ")),
      u.ovulen.map(([a, n]) => `${a} (${n})`).join(", ") || "—"),
    h("div", { class: "satir" }, h("span", { class: "soluk" }, t("Şikâyet: ", "Complaints: ")),
      u.sikayet.map(([a, n]) => `${a} (${n})`).join(", ") || t("yok", "none")),
    ilkSikayet && h("div", { class: "soluk alinti" }, `“${ilkSikayet}”`),
    u.satici_sorunlu > 0 && h("div", { class: "uyari" }, h("b", {}, t("Satıcı: ", "Seller: ")),
      t(`${u.satici_sorunlu}/${u.satici_toplam} yorumda sorun — `, `problem in ${u.satici_sorunlu}/${u.satici_toplam} reviews — `) +
      u.satici_sorunlari.map(([a]) => a).join(", ")),
    u.yonlendirme > 0 && h("div", { class: "uyari" }, h("b", {}, t("Yıldız: ", "Stars: ")),
      t(`${u.yonlendirme} müşteri şikâyetini öne çıkarmak için 5★ verdiğini yazmış`,
        `${u.yonlendirme} customers wrote that they gave 5★ so their complaint would be seen`)),
    h("a", { class: "urun-link", href: u.link, target: "_blank", rel: "noopener noreferrer" },
      t("Ürün sayfasına git ↗", "Go to the product page ↗")));
}

// ================================================================ şirket
async function sirketAna(sayfa) {
  document.title = t("Pazar analizi · Market Gap Analyzer", "Market analysis · Market Gap Analyzer");
  doldur(sayfa, h("h1", { class: "sayfa-baslik" }, t("Hangi pazara girmeyi düşünüyorsunuz?", "Which market are you thinking of entering?")),
    aramaKutusu("sirket", t("Ürün kategorisi, ör. robot süpürge", "Product category, e.g. robot süpürge (robot vacuum)"), true),
    yukleniyor());
  try {
    const { pazarlar, isler } = await api("/api/pazarlar");
    const parca = [];
    if (isler.length) parca.push(kart(t("Süren analizler", "Running analyses"), null, h("ul", {}, isler.map(i => h("li", {},
      h("a", { href: yol("is", i.is_id, "sirket") },
        `${i.goster || i.kategori} — ${i.durum === "bekliyor" ? t("sırada bekliyor", "queued")
                                                              : t(`${i.adim}/7 adım tamam`, `${i.adim}/7 steps done`)}`))))));
    parca.push(h("h2", { class: "bolum" }, t("Analiz edilmiş pazarlar", "Analysed markets")),
      pazarlar.length ? pazarKartlari(pazarlar, "sirket", p => t(`Son tarama ${tarih(p.son_tarama)}`, `Last scan ${tarih(p.son_tarama)}`) +
        (p.hazir ? t(` · ${p.taranan} ürün tarandı, ${p.rakip} ürün incelendi · ${p.yorum} yorum`,
                     ` · ${p.taranan} products scanned, ${p.rakip} studied · ${p.yorum} reviews`)
                 : t(" · analiz tamamlanmadı", " · analysis not finished")))
                      : bos(t("Henüz analiz edilmiş pazar yok. Yukarıdan bir ürün kategorisi arayın.",
                              "No market analysed yet. Search for a product category above.")));
    sayfa.lastChild.replaceWith(...parca);
  } catch (e) { hataGoster(sayfa.lastChild, e); }
}

// ================================================================ filtre (segment / platform / marka), 2026-12-12
// İki yol: üstteki filtre çubuğu ya da grafikteki dilime/kutuya/satıra tıklamak. Filtre adreste durur
// (#/sirket/<k>/<sekme>?seg=premium) → yenilenince ve paylaşılınca aynı görünüm. Yalnızca en az 20 yorumu olan
// seçenekler sunulur; az veriye dayanan bir öğeye tıklanırsa filtre uygulanmaz, kısa bir not çıkar.
const FILTRE_BOYUT = ["seg", "pl", "marka"];
const FILTRELI_SEKME = ["ozet", "pazar", "firsat", "satici"];
let FILTRE = {};
let IZINLI = { seg: [], pl: [], marka: [] };   // son filtre çubuğu yanıtındaki geçerli seçenekler
let FILTRE_MIN = 20;

const filtreQS = (f = FILTRE) => {
  const p = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
  return [...p].length ? "?" + p : "";
};
const qf = k => new URLSearchParams({ k, ...FILTRE });

function filtreUygula(yeni) {
  const [yolKismi] = location.hash.split("?");
  git(yolKismi + filtreQS(yeni));
}

function grafikFiltresi(cd) {
  const i = cd.indexOf(":");
  const boyut = cd.slice(0, i), deger = cd.slice(i + 1);
  if (!FILTRE_BOYUT.includes(boyut) || !deger) return;
  if (FILTRE[boyut] === deger) return filtreUygula({ ...FILTRE, [boyut]: "" });   // aynı öğeye tekrar tıklamak kaldırır
  if (!(IZINLI[boyut] || []).includes(deger))
    return bildir(t(`“${deger}” için yeterli yorum yok (en az ${FILTRE_MIN}); filtre uygulanmadı.`,
                    `Not enough reviews for “${deger}” (at least ${FILTRE_MIN}); filter not applied.`));
  filtreUygula({ ...FILTRE, [boyut]: deger });
}

function bildir(metin) {
  const b = h("div", { class: "bildirim", role: "status" }, metin);
  document.body.append(b);
  setTimeout(() => b.remove(), 3200);
}

const filtreBos = () => bos(t("Bu filtre seçiminde yeterli veri yok.", "Not enough data for this filter selection."),
  h("button", { class: "btn btn-ikincil", type: "button", onclick: () => filtreUygula({}) }, t("Filtreleri temizle", "Clear filters")));

async function filtreCubugu(k) {
  let d;
  try { d = await api(`/api/sirket/filtreler?${qf(k)}`); } catch (e) { return null; }
  if (!d.var) return null;
  FILTRE_MIN = d.min;
  IZINLI = Object.fromEntries(d.boyutlar.map(b => [b.ad, b.secenekler.map(s => s.deger)]));
  const aktif = Object.keys(FILTRE).length > 0;
  const secimler = d.boyutlar.map(b => {
    const sec = h("select", { class: "filtre-sec", "aria-label": b.baslik,
      onchange: e => filtreUygula({ ...FILTRE, [b.ad]: e.target.value }) },
      h("option", { value: "" }, t("Tümü", "All")),
      b.secenekler.map(s => h("option", { value: s.deger }, `${s.goster} (${s.yorum})`)),
      // seçili değer artık listede yoksa (başka filtreyle az kaldıysa) yine görünsün
      FILTRE[b.ad] && !b.secenekler.some(s => s.deger === FILTRE[b.ad]) && h("option", { value: FILTRE[b.ad] }, FILTRE[b.ad]));
    sec.value = FILTRE[b.ad] || "";
    if (!b.secenekler.length && !FILTRE[b.ad]) sec.disabled = true;
    return h("label", { class: "filtre-alan" + (FILTRE[b.ad] ? " secili" : "") }, h("span", {}, b.baslik), sec);
  });
  return h("div", { class: "filtre-cubugu" + (aktif ? " aktif" : "") },
    h("div", { class: "filtre-satir-ust" },
      h("span", { class: "filtre-etiket" }, t("Filtrele", "Filter")), secimler,
      aktif && h("button", { class: "btn-temizle", type: "button", onclick: () => filtreUygula({}) },
        t("✕ Filtreleri temizle", "✕ Clear filters"))),
    h("p", { class: "filtre-not" },
      aktif ? t(`Filtreli görünüm: ${d.yorum} yorum. `, `Filtered view: ${d.yorum} reviews. `) : "",
      t(`Yalnızca en az ${d.min} yorumu olan seçenekler listelenir. Grafiklerde segment, platform ya da markaya tıklayarak da filtreleyebilirsiniz.`,
        `Only options with at least ${d.min} reviews are listed. You can also filter by clicking a segment, platform or brand in the charts.`)));
}

const SEKMELER = () => [["ozet", t("Özet", "Summary")], ["pazar", t("Pazar", "Market")], ["firsat", t("Fırsatlar", "Opportunities")],
                        ["satici", t("Satıcı", "Sellers")], ["kapsam", t("Kapsam kontrolü", "Scope check")],
                        ["dogruluk", t("Doğruluk (F1)", "Accuracy (F1)")], ["karsilastirma", t("Kategorileri karşılaştır", "Compare categories")]];

async function sirketRapor(sayfa, k, sekme) {
  // F1 sekmesi yalnızca insan etiketiyle ölçülmüş pazarlarda görünür (diğerlerinde boş durmasın)
  let f1 = false, ad = k;
  try { const m = await api(`/api/sirket/meta?${q(k)}`); f1 = m.f1; ad = m.goster || k; } catch (e) { /* sekme gizli kalır */ }
  const sekmeler = SEKMELER().filter(([a]) => a !== "dogruluk" || f1);
  if (!sekmeler.some(([a]) => a === sekme)) sekme = "ozet";
  document.title = t(`${ad} · Pazar analizi`, `${ad} · Market analysis`);
  const icerik = h("div", { role: "tabpanel" });
  const kaynak = h("p", { class: "soluk" });
  const kapsamPaneli = h("div", { class: "kapsam-panel", hidden: "" });
  doldur(sayfa,
    h("div", { class: "baslik-satir" }, h("h1", { class: "sayfa-baslik" }, ad),
      h("div", { class: "dugmeler" },
        h("button", { class: "btn btn-ikincil", type: "button", "aria-expanded": "false",
          onclick: e => kapsamDuzenle(k, kapsamPaneli, e.currentTarget) }, t("Kapsamı değiştir", "Change scope")),
        h("button", { class: "btn btn-ikincil", type: "button", onclick: () => yenidenTara(k, ad) }, t("Yeniden tara", "Rescan")))),
    kapsamPaneli,
    kaynak,
    h("div", { class: "sekmeler", role: "tablist" }, sekmeler.map(([a, ad_]) =>
      h("a", { class: "sekme", role: "tab", href: yol("sirket", k, a) + (FILTRELI_SEKME.includes(a) ? filtreQS() : ""),
               "aria-selected": String(a === sekme) }, ad_))),
    FILTRELI_SEKME.includes(sekme) ? await filtreCubugu(k, sekme) : null,
    icerik, yukleniyor());
  try { doldur(icerik, await CIZ[sekme](k, kaynak)); }
  catch (e) { hataGoster(icerik, e); }
  sayfa.lastChild.remove();
}

async function yenidenTara(k, ad) {
  if (!confirm(t(`“${ad}” pazarı yeniden taransın mı? Yaklaşık 15–25 dakika sürer ve Gemini kotası kullanır.`,
                 `Rescan the “${ad}” market? It takes about 15–25 minutes and uses Gemini quota.`))) return;
  await analizBaslat(k, null, "sirket");
}

// Kapsam düzenleme paneli: mevcut tanım yüklenir; kaydedilince TÜM ürünler yeni tanıma göre yeniden temizlenir,
// ajan yeniden seçer, yorumlarla kapsam doğrulaması yeni tanımla yapılır (eski kararlar kullanılmaz).
async function kapsamDuzenle(k, panel, dugme) {
  if (!panel.hidden) { panel.hidden = true; dugme.setAttribute("aria-expanded", "false"); return; }
  dugme.setAttribute("aria-expanded", "true");
  panel.hidden = false;
  doldur(panel, yukleniyor());
  let mevcut = "";
  try { mevcut = (await api(`/api/tanim?${q(k)}`)).tanim; }
  catch (e) { return hataGoster(panel, e); }
  const alan = h("textarea", { class: "kapsam", rows: 3, "aria-label": t("Kapsam tanımı", "Scope definition"),
    placeholder: t("Ör. Yalnızca kablosuz kulak içi kulaklıklar; kablolu, kulak üstü ve aksesuarlar hariç.",
                   "E.g. Only wireless in-ear headphones; wired, over-ear and accessories excluded.") });
  alan.value = mevcut;
  const mesaj = h("p", { class: "soluk" });
  alan.addEventListener("input", () => doldur(mesaj));
  async function kaydet() {
    const yeni = alan.value.trim();
    if (yeni === mevcut.trim()) {
      doldur(mesaj, t("Kapsam değişmedi. Aynı kapsamla güncellemek için “Yeniden tara”yı kullanın.",
                      "The scope has not changed. Use “Rescan” to update with the same scope.")); return;
    }
    const ne = yeni ? t("yeni kapsamla", "with the new scope") : t("kapsam KALDIRILARAK (genel kural)", "WITHOUT a scope (general rule)");
    if (!confirm(t(`“${k}” ${ne} yeniden analiz edilsin mi?\n\nTüm ürünler yeni kapsama göre yeniden değerlendirilir, ` +
                   "ajan ürünleri yeniden seçer. Yaklaşık 15–35 dakika sürer ve Gemini kotası kullanır.",
                   `Re-analyse “${k}” ${ne}?\n\nAll products are re-evaluated against the new scope and the agent picks ` +
                   "products again. It takes about 15–35 minutes and uses Gemini quota."))) return;
    const c = await api("/api/is", { method: "POST", headers: { "Content-Type": "application/json" },
                                     body: JSON.stringify({ kategori: k, kapsam: yeni, kapsam_degistir: true }) });
    if (c.hata) { doldur(mesaj, c.hata); return; }
    git(yol("is", c.is_id, "sirket"));
  }
  doldur(panel,
    h("h3", { class: "kart-baslik" }, t("Kapsam tanımı", "Scope definition")),
    kapsamBilgiKutusu(),
    h("p", { class: "kart-aciklama" }, t("Kaydedince tüm ürünler yeni kapsama göre yeniden değerlendirilir ve seçilen ürünlerin " +
      "yorumları bu kapsama göre denetlenir. İpucu: koşulu arama adına da yazmak (ör. “kablosuz kulaklık”) platformların " +
      "kendi aramasını daraltır.",
      "When you save, all products are re-evaluated against the new scope and the reviews of the selected products are " +
      "checked against it. Tip: putting the condition in the search term as well (e.g. “kablosuz kulaklık”) narrows the " +
      "platforms' own search. The scope is applied to Turkish product titles, so writing it in Turkish works best.")),
    alan,
    h("div", { class: "dugmeler" },
      h("button", { class: "btn btn-ana", type: "button", onclick: kaydet }, t("Kaydet ve yeniden analiz et", "Save and re-analyse")),
      h("button", { class: "btn btn-ikincil", type: "button", onclick: () => kapsamDuzenle(k, panel, dugme) }, t("Vazgeç", "Cancel"))),
    mesaj);
  alan.focus();
}

const SEGMENT_RENK_ACIKLAMA = () => t("renk segment: camgöbeği ekonomik, mavi orta, mor premium",
                                      "colour = segment: teal budget, blue mid-range, purple premium");

const CIZ = {
  async ozet(k, kaynak) {
    const d = await api(`/api/sirket/ozet?${qf(k)}`);
    if (!d.hazir) return [d.filtreli ? filtreBos() : analizYokKutusu(k, "sirket")];
    doldur(kaynak, d.tanim ? t(`Kapsam: ${d.tanim}`, `Scope: ${d.tanim}`) : t("Kapsam tanımı yok (genel kural).",
      "No scope definition (general rule)."), h("br"), d.kaynak);
    return [
      h("section", { class: "yonetici-ozeti" },
        h("div", { class: "yo-baslik" }, h("span", { class: "rozet rozet-koyu" }, t("Yönetici özeti", "Executive summary")),
          h("span", { class: "soluk" }, d.inceleme)),
        h("ul", {}, d.ozet.map(c => h("li", {}, c)))),
      kutular(d.kutular, "izgara-6"),
      d.yontem && h("details", { class: "tablo-kap" }, h("summary", {}, t("Bu ürünler nasıl seçildi?", "How were these products chosen?")),
        h("p", { class: "kart-aciklama" }, d.yontem)),
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.harita && kart(t("▲ Fırsat haritası", "▲ Opportunity map"), t("Her nokta bir konu. Sağa gittikçe müşteriler o konudan daha çok bahsediyor, " +
          "yukarı çıktıkça daha memnuniyetsiz (bu pazarın ortalamasına göre). Yeşil bölge = çok konuşulan ve " +
          "memnuniyetsiz konular. Yeşil nokta = büyük fırsat; nokta büyüklüğü olumsuz yorum sayısı.",
          "Each dot is a topic. Further right = customers talk about it more; higher = more dissatisfied (relative to " +
          "this market's average). Green zone = much-discussed topics with dissatisfaction. Green dot = big " +
          "opportunity; dot size = number of negative reviews."), grafik(d.harita)),
        d.memnuniyet && kart(t("Müşteri memnuniyeti haritası", "Customer satisfaction map"),
          t("Konu başına memnun olmayan (sol, kırmızı) ve memnun olan (sağ, yeşil) yorum sayısı. Uzun kırmızı çubuk = rakiplerin zayıf noktası.",
            "Per topic: number of dissatisfied (left, red) and satisfied (right, green) reviews. A long red bar = a weak spot of competitors."),
          grafik(d.memnuniyet))),
      h("h2", { class: "bolum" }, t("▲ En büyük 3 fırsat", "▲ Top 3 opportunities")),
      h("div", { class: "izgara izgara-3" }, d.firsatlar.map((x, i) =>
        h("section", { class: "kart kart-firsat" },
          h("div", { class: "firsat-ust" }, h("span", { class: "firsat-sira" }, i + 1),
            h("span", { class: "firsat-endeks" }, t(`Endeks ${x.endeks}`, `Index ${x.endeks}`))),
          h("h3", { class: "kart-baslik" }, x.konu),
          h("div", { class: "kart-olcu" }, t(`Bahsedenlerin %${x.olumsuzluk}'i memnun değil · ${x.etkilenen}/${x.rakip} üründe şikâyet`,
            `${x.olumsuzluk}% of those who mention it are dissatisfied · complaints in ${x.etkilenen}/${x.rakip} products`)),
          alintilar(x.kanitlar)))),
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.gosterge && kart(t("Memnun müşteri oranı", "Satisfied customers"),
          t("İncelenen yorumlarda 4–5 yıldız verenlerin payı. Kırmızı bölge %50 altı, yeşil bölge %70 üstü.",
            "Share of 4–5 star reviews among those studied. Red zone below 50%, green zone above 70%."), grafik(d.gosterge, 300)),
        d.okuma.length && h("section", { class: "kart kart-risk" }, h("h3", { class: "kart-baslik" }, t("Satış kanalı", "Sales channel")),
          h("ul", {}, d.okuma.map(o => h("li", {}, o)))))];
  },

  async pazar(k) {
    const d = await api(`/api/sirket/pazar?${qf(k)}`);
    if (!d.hazir) return [d.filtreli ? filtreBos() : bos(t("Bu kategori için pazar taraması yok.", "There is no market scan for this category."))];
    return [
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.segment && kart(t("Talep segmentlere nasıl dağılıyor?", "How is demand split across segments?"),
          t(`Ana pazar (${d.para_birimi}). Talep = değerlendirme sayısı (satışın yaklaşık göstergesi). Açık mavi ekonomik, ` +
            "koyu lacivert premium.", `Main market (${d.para_birimi}). Demand = number of ratings (a rough proxy for sales). ` +
            "Light blue = budget, dark navy = premium."),
          grafik(d.segment), tabloGorunumu(d.matris, t("Segment matrisi (tablo)", "Segment matrix (table)"))),
        d.markalar && kart(t("Hangi markalar talebi topluyor?", "Which brands capture demand?"),
          t("Kutunun büyüklüğü = markanın talep payı (ana pazar, her platformun ilk 5 markası). Büyük ve koyu kutu = pazar lideri.",
            "Box size = the brand's share of demand (main market, top 5 brands per platform). Large, dark box = market leader."),
          grafik(d.markalar), tabloGorunumu(d.marka_tablo))),
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.fiyat && kart(t("Fiyat–puan konumlandırması", "Price–rating positioning"),
          t("Her kabarcık bir ürün: sağa gittikçe pahalı, yukarı çıktıkça yüksek puanlı; büyüklük = talep. Noktalı çizgiler " +
            "orta fiyat ve ortalama puan. Sol üst köşe (ucuz ve beğenilen) en güçlü konum; boş kalan köşe yeni ürün için fırsat olabilir.",
            "Each bubble is a product: further right = more expensive, higher = better rated; size = demand. Dotted lines are " +
            "the median price and average rating. Top left (cheap and liked) is the strongest position; an empty corner may be an opening for a new product."),
          grafik(d.fiyat), tabloGorunumu(d.fiyat_tablo)),
        d.yildiz && kart(t("Müşteriler kaç yıldız veriyor?", "How many stars do customers give?"),
          t("İncelenen yorumların yıldız dağılımı; parantez içinde yorum sayısı.", "Star distribution of the reviews studied; number of reviews in brackets."),
          grafik(d.yildiz), tabloGorunumu(d.yildiz_tablo))),
      kart(t("Platformlar", "Platforms"), t("Son tarama. Elenen = kategori tanımına uymayan ürün (temizleme).",
        "Latest scan. Removed = products that do not fit the category definition (cleaning)."), tablo(d.platformlar))];
  },

  async firsat(k) {
    const d = await api(`/api/sirket/firsat?${qf(k)}`);
    if (!d.hazir) return [d.filtreli ? filtreBos() : analizYokKutusu(k, "sirket")];
    return [
      kart(t("▲ Fırsat endeksi", "▲ Opportunity index"), t("Müşterinin çok konuştuğu, memnun olmadığı ve birçok rakipte görülen konular yüksek çıkar. " +
        "Koyu yeşil = güçlü fırsat. Hesap: 100 × sıklık × olumsuzluk × yaygınlık (ayrıntı tablo görünümünde).",
        "Topics that customers talk about a lot, are dissatisfied with and that appear across many competitors score high. " +
        "Dark green = strong opportunity. Formula: 100 × frequency × negativity × spread (details in the table view)."),
        grafik(d.endeks), tabloGorunumu(d.tablo)),
      d.isi && kart(t("Fırsat hangi segmentte?", "Which segment holds the opportunity?"),
        t("Her hücre: o fiyat segmentinde müşterilerin o konudan ne kadar memnun olduğu " +
        "(memnun − memnun değil). Kırmızı = memnun değil → fırsat; yeşil = rakipler güçlü. Altında kaç yoruma dayandığı yazar. " +
        "5'ten az yorum varsa yüzde hesaplanmaz, yalnızca sayılar ve “az veri” yazar; 5–9 yorumda renk soluktur.",
        "Each cell: how satisfied customers in that price segment are with that topic (satisfied − dissatisfied). " +
        "Red = dissatisfied → opportunity; green = competitors are strong. The number of reviews is shown below. With " +
        "fewer than 5 reviews no percentage is calculated — only the counts and “too few reviews”; with 5–9 the colour is faded."),
        grafik(d.isi, 260 + 150 * (d.isi.data[0].x || []).length), tabloGorunumu(d.isi_tablo)),
      kart(t("Müşteriler ne diyor? (farklı ürünlerden kanıt)", "What do customers say? (evidence from different products)"), null,
        d.kanitlar.map(x => h("details", { class: "tablo-kap" },
          h("summary", {}, t(`${x.konu} — ${x.olumsuz} olumsuz yorum`, `${x.konu} — ${x.olumsuz} negative reviews`)),
          alintilar(x.kanitlar))))];
  },

  async satici(k) {
    const d = await api(`/api/sirket/satici?${qf(k)}`);
    if (!d.hazir) return [d.filtreli ? filtreBos() : bos(t("Bu kategori için satıcı taraması yok.", "There is no seller scan for this category."))];
    return [kutular(d.kutular),
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.kaynak && kart(t("Düşük puanlar nereden geliyor?", "Where do low ratings come from?"),
          t("1–3★ yorumlarda memnuniyetsizliğin kaynağı. Satıcı payı büyükse aynı ürünü daha iyi hizmetle satmak fırsattır.",
            "The source of dissatisfaction in 1–3★ reviews. If the seller share is large, selling the same product with better service is an opportunity."),
          grafik(d.kaynak), d.puan_notu && h("p", { class: "kart-olcu" }, d.puan_notu)),
        d.denge && kart(t("Hizmet: övgü mü, şikâyet mi?", "Service: praise or complaint?"),
          t("Hizmet profili: her köşe bir hizmet teması. Yeşil alan övgü, kırmızı alan şikâyet eden yorum sayısı. " +
            "Kırmızının yeşili geçtiği köşe, rakiplerin hizmette zayıf olduğu yer.",
            "Service profile: each corner is a service theme. Green area = praising reviews, red area = complaining reviews. " +
            "Where red goes beyond green, competitors are weak on service."),
          grafik(d.denge), tabloGorunumu(d.denge_tablo))),
      h("div", { class: "izgara izgara-2 grafik-izgara" },
        d.sorunlar && kart(t("Hizmet boşlukları", "Service gaps"),
          t("Rakip satıcıların hizmette en çok nerede zayıf kaldığı. Çubuk = sorunun büyüklüğü (en büyük = 100): kaç yorumda " +
            "geçtiği × kaç rakip ilanda görüldüğü. Koyu kırmızı = ciddi boşluk. Sağda: şikâyet eden yorum ve ilan sayısı.",
            "Where competing sellers fall short on service. Bar = size of the problem (largest = 100): how many reviews " +
            "mention it × how many competitor listings show it. Dark red = serious gap. Right: complaining reviews and listings."),
          grafik(d.sorunlar), tabloGorunumu(d.sorun_tablo)),
        kart(t("Satıcı sorunu nerede?", "Where are the seller problems?"),
          t("Platform ve fiyat segmentine göre yorumların dağılımı.", "Breakdown of reviews by platform and price segment."),
          grafik(d.platform), tabloGorunumu(d.platform_tablo))),
      d.ilanlar.length > 0 && kart(t("Satıcı sorunu olan ilanlar", "Listings with seller problems"), null, tablo(d.ilanlar)),
      d.yonlendirme.length > 0 && kart(t("Yıldızı bilerek yükseltenler", "Customers who inflated their stars on purpose"),
        t("Model işaretledi, kod birebir alıntıyla doğruladı.", "Flagged by the model, verified by code with a verbatim quote."),
        h("ul", { class: "alintilar" }, d.yonlendirme.map(y => h("li", {}, h("span", { class: "soluk" }, `(${y.puan}★) `),
          y.metin, h("span", { class: "soluk" }, `  [${y.ilan}]`))))),
      h("p", { class: "soluk" }, t("Sınırlılık: mağaza adı çekilmiyor (kırılım ilan ve platform düzeyinde); kazımadaki " +
        "içeriksiz yorum filtresi kısa “hızlı kargo, teşekkürler” övgülerini atıyor → olumlu satıcı değinileri olduğundan az görünür.",
        "Limitation: store names are not scraped (breakdown is by listing and platform); the empty-review filter drops " +
        "short praise such as “fast shipping, thanks”, so positive seller mentions look lower than they are."))];
  },

  async kapsam(k) {
    const d = await api(`/api/sirket/kapsam?${q(k)}`);
    if (!d.hazir) return [bos(t("Bu kategori için tarama yok.", "There is no scan for this category."))];
    return [
      h("p", { class: "soluk" }, d.tanim ? t(`Kapsam tanımı: ${d.tanim}`, `Scope definition: ${d.tanim}`)
        : t("Kapsam tanımı yok: ürünün kategorinin kendisi olması (aksesuar, yedek parça değil) kontrol edilir.",
            "No scope definition: only checks that the product is the category itself (not an accessory or spare part).")),
      kutular(d.kutular),
      d.eski && h("div", { class: "bilgi-kutusu", role: "note" },
        h("p", {}, h("b", {}, t("“Denetlenmedi” ne demek? ", "What does “not checked yet” mean? ")),
          t("Bu pazarın analizi, yorumlarla kapsam kontrolü siteye eklenmeden (30.11.2026) önce yapıldı. Bu yüzden " +
            "seçilen ürünlerin yorumları kapsama uyup uymadığı açısından henüz okunmadı. Ürünler yine de temizleme " +
            "adımında adlarına göre kontrol edildi (aşağıdaki 2. tablo). “Yeniden tara” ile analiz güncellenirse bu kontrol de yapılır.",
            "This market was analysed before the review-based scope check was added to the site (30 Nov 2026), so the " +
            "reviews of the selected products have not yet been read to confirm they fit the scope. The products were " +
            "still checked by title during cleaning (table 2 below). Running “Rescan” adds this check."))),
      kart(t("1. Yorumlarla doğrulama (incelenen ürünler)", "1. Verification with reviews (studied products)"),
        t("Ajanın seçtiği her ürün adı ve yorumlarıyla tanıma göre denetlendi. “Dışında” kararı yorumdan ya da addan " +
          "birebir alıntıyla kanıtlanır (kod alıntıyı metinde arar); kanıtsız ürün elenmez, “belirsiz” kalır.",
          "Each product chosen by the agent was checked against the definition using its title and reviews. An “out of " +
          "scope” decision needs a verbatim quote from a review or the title (code searches for the quote in the text); " +
          "products without evidence are not removed but stay “unclear”."), tablo(d.dogrulama)),
      kart(t("2. Temizleme kararları (taranan tüm ürünler)", "2. Cleaning decisions (all scanned products)"),
        t("Yalnızca ürün adına bakılarak verildi. Adda tanımdaki koşul yazmıyorsa “belirsiz”; ajan önce “uygun” ürünleri seçer.",
          "Based on the product title only. If the title does not state the condition in the definition it is “unclear”; " +
          "the agent prefers “in scope” products."),
        h("details", { class: "tablo-kap" }, h("summary", {}, t(`Tabloyu aç (${d.temizleme.length} ürün)`,
          `Open the table (${d.temizleme.length} products)`)), tablo(d.temizleme)))];
  },

  async dogruluk(k) {
    const d = await api(`/api/sirket/dogruluk?${q(k)}`);
    if (!d.hazir) return [bos(t("Bu kategoride insan etiketi (altın standart) yok, F1 ölçülmedi. Doğruluk termos bardak ve " +
      "spor ayakkabıda 111 kör etiketli yorumla ölçüldü; bu kategori kod değiştirilmeden çalıştırıldı.",
      "This category has no human labels (gold standard), so F1 was not measured. Accuracy was measured on 111 " +
      "blind-labelled reviews for insulated mugs and sneakers; this category was run with the same, unchanged code."))];
    return [h("p", { class: "soluk" }, d.kaynak), kutular(d.kutular),
      kart(t("Ölçütler", "Metrics"), t("Kesinlik: model “var” dediğinde ne kadar haklı · duyarlılık: insanın bulduklarının ne kadarını " +
        "model de buldu · F1: ikisinin harmonik ortalaması. Model eğitilmedi; Gemini talimatla kullanıldı.",
        "Precision: how often the model is right when it says “yes” · recall: how much of what the human found the " +
        "model also found · F1: the harmonic mean of the two. No model was trained; Gemini was used with instructions."),
        tablo(d.olcutler)),
      kart(t("Konu başına F1", "F1 per topic"), null, grafik(d.konu), tabloGorunumu(d.konu_tablo)),
      h("p", { class: "soluk" }, t("Not: prompt düzeltmeleri bu yorumlardaki hatalara bakılarak yapıldı ve aynı yorumlarda " +
        "ölçüldü → sonuç bir miktar iyimser.",
        "Note: prompt fixes were made by looking at errors in these same reviews and measured on them, so the result is somewhat optimistic."))];
  },

  async karsilastirma() {
    const d = await api("/api/karsilastirma");
    if (!d.tablo.length) return [bos(t("Analizi tamamlanmış kategori yok.", "No category has a finished analysis."))];
    return [kart(t("Kategoriler yan yana", "Categories side by side"), t("Aynı kod, kategoriye özgü hiçbir kural olmadan; konu listeleri her kategoride " +
        "yorumlardan yeniden keşfedildi.", "The same code with no category-specific rules; topic lists were discovered " +
        "from the reviews in each category."), tablo(d.tablo)),
      d.grafik && kart(t("Düşük puanların ne kadarı satıcı kaynaklı?", "How much of the low ratings is due to the seller?"), null, grafik(d.grafik))];
  },
};

// ================================================================ analiz ilerlemesi
let yoklamaZamanlayici = null;
let gunlukAcik = false;

function isSayfasi(sayfa, isId, rol) {
  async function yokla() {
    let d;
    try { d = await api(`/api/is/${isId}`); }
    catch (e) { hataGoster(sayfa, e); return; }
    if (location.hash !== yol("is", isId, rol)) return;  // kullanıcı başka sayfaya geçti
    ciz(d);
    if (d.durum === "bekliyor" || d.durum === "calisiyor") yoklamaZamanlayici = setTimeout(yokla, 3000);
  }
  function ciz(d) {
    const durum = { bekliyor: t("Sırada bekliyor", "Queued"), calisiyor: t("Çalışıyor", "Running"),
                    bitti: t("Tamamlandı", "Finished"), hata: t("Durdu", "Stopped") }[d.durum];
    let sure = "";
    if (d.baslangic) {
      const bitis = d.bitis ? new Date(d.bitis) : new Date();
      sure = ` · ${Math.floor((bitis - new Date(d.baslangic)) / 60000)} ${t("dk", "min")}`;
    }
    const adimlar = d.adimlar.map((a, i) => {
      let ikon_ = "○", sinif = "adim";
      if (i < d.adim) { ikon_ = "✓"; sinif += " bitti"; }
      else if (i === d.adim && d.durum === "calisiyor") { ikon_ = "●"; sinif += " suruyor"; }
      else if (i === d.adim && d.durum === "hata") { ikon_ = "✕"; sinif += " hata"; }
      return h("li", { class: sinif }, h("span", { class: "adim-ikon", "aria-hidden": "true" }, ikon_),
        h("div", {}, h("b", {}, a.ad), h("div", { class: "soluk" }, d.mesajlar[a.anahtar] || a.aciklama)));
    });
    const gunluk = h("details", { class: "tablo-kap", ontoggle: e => { gunlukAcik = e.target.open; } },
      h("summary", {}, t("Teknik günlük", "Technical log")), h("pre", { class: "gunluk" }, d.gunluk || "—"));
    if (gunlukAcik) gunluk.open = true;
    const ad = d.goster || d.kategori;
    document.title = `${ad} · ${durum}`;
    doldur(sayfa,
      h("h1", { class: "sayfa-baslik" }, ad),
      h("p", { class: "soluk" }, `${durum}${sure}`, d.durum === "calisiyor"
        ? t(" · Sayfayı kapatabilirsiniz, analiz arka planda sürer.", " · You can close this page; the analysis continues in the background.") : ""),
      h("ol", { class: "adimlar" }, adimlar),
      d.durum === "bitti" && h("a", { class: "btn btn-ana", href: yol(rol, d.kategori) }, t("Sonuçları gör", "See the results")),
      d.durum === "hata" && h("p", { class: "uyari" }, d.hata),
      d.durum === "hata" && h("p", {}, h("button", { class: "btn btn-ikincil", type: "button",
        onclick: () => analizBaslat(d.kategori, null, rol) }, t("Yeniden dene", "Try again"))),
      gunluk);
  }
  doldur(sayfa, yukleniyor());
  yokla();
}


// ================================================================ Genel bakış — premium uygulama görünümü (2026-12-12)
// Koyu tema öncelikli (açık tema da var), tek vurgu rengi (zümrüt), ince çizgiler, tablo rakamları, sakin hareket.
// Veri gerçek: /api/genel tüm analiz edilmiş pazarları özetler. Tarihsel seri olmadığı için KPI'larda zaman çizgisi
// ve "değişim" yok; mini çubuklar pazarlara göre dağılımı gösterir (uydurma trend yok).
const IKON = {
  panel: '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
  rapor: '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
  kisi: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  arti: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  ara: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  kenar: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/>',
  gunes: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
  ay: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  ok: '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
  takvim: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
  ev: '<path d="M3 10 12 3l9 7"/><path d="M5 10v10h14V10"/>',
};
function ik(ad, boyut = 16) {
  const s_ = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s_.setAttribute("viewBox", "0 0 24 24"); s_.setAttribute("width", boyut); s_.setAttribute("height", boyut);
  s_.setAttribute("fill", "none"); s_.setAttribute("stroke", "currentColor"); s_.setAttribute("stroke-width", "1.5");
  s_.setAttribute("stroke-linecap", "round"); s_.setAttribute("stroke-linejoin", "round"); s_.setAttribute("aria-hidden", "true");
  s_.innerHTML = IKON[ad];
  return s_;
}
const TEMA = () => { try { return localStorage.getItem("tema") === "acik" ? "acik" : "koyu"; } catch (e) { return "koyu"; } };
const kenarDar = () => { try { return localStorage.getItem("kenar") === "dar"; } catch (e) { return false; } };
const sayi = (n, bicim) => n == null ? "—" : bicim === "yuzde" ? yz(n) : bin(n);

// Rakam sayarak gelir (hareket azaltma tercihi varsa doğrudan)
function sayarakGoster(el, hedef, bicim) {
  if (hedef == null || window.matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = sayi(hedef, bicim); return; }
  const bas = performance.now(), sure = 650;
  const adim = an => {
    const o = Math.min(1, (an - bas) / sure), e = 1 - Math.pow(1 - o, 3);
    el.textContent = sayi(Math.round(hedef * e), bicim);
    if (o < 1) requestAnimationFrame(adim);
  };
  requestAnimationFrame(adim);
}

function skorHalkasi(deger, guclu) {
  const r = 17, c = 2 * Math.PI * r, d = Math.max(0, Math.min(100, deger || 0));
  const s_ = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s_.setAttribute("viewBox", "0 0 44 44"); s_.setAttribute("class", "halka" + (guclu ? " guclu" : ""));
  s_.setAttribute("role", "img"); s_.setAttribute("aria-label", t(`Memnuniyetsizlik %${d}`, `Dissatisfaction ${d}%`));
  s_.innerHTML = `<circle cx="22" cy="22" r="${r}" class="halka-iz"/>` +
    `<circle cx="22" cy="22" r="${r}" class="halka-dolu" stroke-dasharray="${(c * d / 100).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 22 22)"/>` +
    `<text x="22" y="26" text-anchor="middle" class="halka-yazi">${d}</text>`;
  return s_;
}

function miniCubuk(liste) {
  const en = Math.max(1, ...liste.map(x => x.deger));
  return h("div", { class: "mini-cubuk", role: "img", "aria-label": liste.map(x => `${x.ad} ${x.deger}`).join(", ") },
    liste.map(x => h("span", { title: `${x.ad}: ${x.deger}`, style: `height:${Math.max(8, Math.round(100 * x.deger / en))}%` })));
}

function duyguCubugu(memnun, degil) {
  const top_ = memnun + degil || 1;
  return h("div", { class: "duygu", title: t(`${memnun} memnun · ${degil} memnun değil`, `${memnun} satisfied · ${degil} dissatisfied`) },
    h("span", { class: "duygu-iyi", style: `width:${100 * memnun / top_}%` }),
    h("span", { class: "duygu-kotu", style: `width:${100 * degil / top_}%` }));
}

function uygulamaKabugu(aktif, icerik) {
  const dar = kenarDar();
  const kok = h("div", { class: "uyg" + (dar ? " dar" : ""), "data-tema": TEMA() });
  const nav = (ad, metin, href, simge) => h("a", { class: "uyg-nav" + (aktif === ad ? " aktif" : ""), href,
    "aria-current": aktif === ad ? "page" : null, title: metin }, ik(simge, 18), h("span", {}, metin));
  const logo = document.querySelector("header .logo");
  const marka = h("a", { class: "uyg-marka", href: yol(), title: "Market Gap Analyzer" },
    logo ? logo.querySelector("svg").cloneNode(true) : null, h("span", {}, "Market", h("b", {}, "Gap")));
  const kenar = h("aside", { class: "uyg-kenar" }, marka,
    h("nav", { class: "uyg-navlar", "aria-label": t("Uygulama menüsü", "App menu") },
      nav("genel", t("Genel bakış", "Overview"), yol("sirket"), "panel"),
      nav("pazarlar", t("Pazar raporları", "Market reports"), yol("sirket") + "?bolum=pazarlar", "rapor"),
      nav("yeni", t("Yeni analiz", "New analysis"), yol("yeni"), "arti"),
      nav("tuketici", t("Tüketici görünümü", "Shopper view"), yol("tuketici"), "kisi")),
    h("div", { class: "uyg-kenar-alt" },
      nav("ana", t("Ana sayfa", "Home"), yol(), "ev"),
      h("button", { class: "uyg-nav", type: "button", title: t("Menüyü daralt", "Collapse menu"),
        onclick: () => { try { localStorage.setItem("kenar", dar ? "genis" : "dar"); } catch (e) {} kok.classList.toggle("dar"); } },
        ik("kenar", 18), h("span", {}, t("Daralt", "Collapse")))));
  return { kok, kenar, govde: h("div", { class: "uyg-govde" }, icerik) };
}

function ustCubuk(d) {
  const girdi = h("input", { type: "search", class: "uyg-ara-girdi", placeholder: t("Pazar ara ya da yeni analiz başlat…", "Search markets or start a new analysis…"),
    "aria-label": t("Pazar ara", "Search markets"), autocomplete: "off" });
  const sonuc = h("div", { class: "uyg-ara-sonuc", hidden: "" });
  const form = h("form", { class: "uyg-ara", role: "search", onsubmit: async ev => {
    ev.preventDefault();
    if (girdi.value.trim().length < 2) return;
    try {
      const c = await api(`/api/ara?${new URLSearchParams({ q: girdi.value })}`);
      if (c.hata) { doldur(sonuc, c.hata); sonuc.hidden = false; return; }
      if (c.hazir) return git(yol("sirket", c.kategori));
      doldur(sonuc, h("p", {}, t(`“${c.kategori}” için henüz analiz yok.`, `No analysis yet for “${c.kategori}”.`)),
        h("div", { class: "uyg-ara-dugmeler" },
          h("button", { class: "uyg-btn uyg-btn-ana", type: "button", onclick: () => analizBaslat(c.kategori, null, "sirket") },
            t("Analizi başlat", "Start analysis")),
          h("a", { class: "uyg-btn", href: yol("yeni") }, t("Kapsamla başlat", "Start with a scope"))));
      sonuc.hidden = false;
    } catch (e) { hataGoster(sonuc, e); sonuc.hidden = false; }
  } }, ik("ara", 16), girdi, h("kbd", {}, "Ctrl K"), sonuc);
  const platform = h("select", { class: "uyg-sec", "aria-label": t("Platform", "Platform"),
    onchange: e => git(yol("sirket") + (e.target.value ? `?pl=${encodeURIComponent(e.target.value)}` : "")) },
    h("option", { value: "" }, t("Tüm platformlar", "All platforms")),
    (d.platformlar || []).map(p_ => h("option", { value: p_ }, p_)));
  platform.value = d.pl || "";
  const temaDugme = h("button", { class: "uyg-ikon-btn", type: "button", title: t("Temayı değiştir", "Toggle theme"),
    "aria-label": t("Temayı değiştir", "Toggle theme"),
    onclick: () => { try { localStorage.setItem("tema", TEMA() === "koyu" ? "acik" : "koyu"); } catch (e) {} yonlendir(); } },
    ik(TEMA() === "koyu" ? "gunes" : "ay", 16));
  const dil = h("div", { class: "uyg-dil", role: "group", "aria-label": "Dil / Language" },
    ["tr", "en"].map(x => h("button", { type: "button", "aria-pressed": String(DIL === x), onclick: () => dilDegistir(x) }, x.toUpperCase())));
  return h("header", { class: "uyg-ust" }, form,
    h("div", { class: "uyg-ust-sag" }, platform,
      d.son_tarama && h("span", { class: "uyg-cip", title: t("Son tarama", "Last scan") }, ik("takvim", 14), tarih(d.son_tarama)),
      h("a", { class: "uyg-btn uyg-btn-ana", href: yol("yeni") }, ik("arti", 14), t("Yeni analiz", "New analysis")),
      dil, temaDugme));
}

async function genelBakis(sayfa) {
  document.title = t("Genel bakış · Market Gap Analyzer", "Overview · Market Gap Analyzer");
  const sorgu = new URLSearchParams(location.hash.split("?")[1] || "");
  const pl = sorgu.get("pl") || "";
  const iskelet = h("div", { class: "uyg-icerik" },
    h("div", { class: "uyg-baslik" }, h("div", { class: "iskelet", style: "width:220px;height:40px" })),
    h("div", { class: "uyg-kpi" }, [1, 2, 3, 4].map(() => h("div", { class: "uyg-kart iskelet-kart" }, h("div", { class: "iskelet", style: "width:60%" }),
      h("div", { class: "iskelet", style: "width:40%;height:32px;margin-top:14px" })))),
    h("div", { class: "uyg-izgara" }, h("div", { class: "uyg-kart iskelet-kart genis" }, h("div", { class: "iskelet", style: "height:280px" })),
      h("div", { class: "uyg-kart iskelet-kart" }, h("div", { class: "iskelet", style: "height:280px" }))));
  const kabuk = uygulamaKabugu(sorgu.get("bolum") === "pazarlar" ? "pazarlar" : "genel", iskelet);
  doldur(sayfa, h("div", { class: "uyg-kok-kap" }, kabuk.kok));
  kabuk.kok.append(kabuk.kenar, kabuk.govde);
  let d;
  try { d = await api(`/api/genel?${new URLSearchParams({ pl, tema: TEMA() })}`); }
  catch (e) {
    doldur(kabuk.govde, h("div", { class: "uyg-icerik" }, h("div", { class: "uyg-kart uyg-durum" },
      h("h3", {}, t("Veriler yüklenemedi", "Could not load data")), h("p", {}, e.message),
      h("button", { class: "uyg-btn", type: "button", onclick: () => yonlendir() }, t("Tekrar dene", "Try again")))));
    return;
  }
  if (!d.var) {
    doldur(kabuk.govde, ustCubuk(d), h("div", { class: "uyg-icerik" }, h("div", { class: "uyg-kart uyg-durum" },
      h("h3", {}, t("Henüz analiz edilmiş pazar yok", "No market analysed yet")),
      h("p", {}, t("Üstteki aramadan bir ürün kategorisi yazarak ilk analizi başlatın. Analiz 15–25 dakika sürer.",
                   "Type a product category in the search above to start your first analysis. It takes 15–25 minutes.")))));
    return;
  }
  const kpiDeger = [];
  const kpi = h("div", { class: "uyg-kpi" }, d.kpi.map(k => {
    const deger = h("div", { class: "uyg-kpi-deger" }, "0");
    kpiDeger.push([deger, k.deger, k.bicim]);
    return h("section", { class: "uyg-kart uyg-kpi-kart" },
      h("div", { class: "uyg-kpi-baslik" }, k.baslik),
      h("div", { class: "uyg-kpi-orta" }, deger, miniCubuk(k.mini)),
      h("div", { class: "uyg-kpi-alt" }, k.alt, h("span", { class: "uyg-soluk" }, t(" · pazarlara göre", " · by market"))));
  }));
  const firsatListesi = h("section", { class: "uyg-kart genis" },
    h("div", { class: "uyg-kart-ust" },
      h("div", {}, h("h2", {}, t("Öne çıkan fırsatlar", "Top opportunities")),
        h("p", { class: "uyg-alt-baslik" }, t("Her pazarın en güçlü iki fırsatı, büyüklüğe göre sıralı. Halka: konudan bahsedenlerin memnun olmayan payı.",
          "The two strongest opportunities in each market, ranked by size. Ring: share of mentions that are dissatisfied."))),
      pl && h("span", { class: "uyg-cip vurgu" }, pl)),
    h("ol", { class: "uyg-liste" }, d.firsatlar.map((x, i) => h("li", {},
      h("a", { class: "uyg-satir", href: yol("sirket", x.pazar, "firsat") },
        h("span", { class: "uyg-sira" }, String(i + 1).padStart(2, "0")),
        skorHalkasi(x.olumsuzluk, x.guclu),
        h("div", { class: "uyg-satir-metin" },
          h("div", { class: "uyg-satir-ust" }, h("b", {}, x.konu),
            h("span", { class: "uyg-rozet" + (x.guclu ? " guclu" : "") }, x.karar)),
          h("div", { class: "uyg-satir-alt" }, h("span", { class: "uyg-pazar-adi" }, x.pazar_goster), " · ", x.ozet)),
        h("div", { class: "uyg-satir-sag" }, duyguCubugu(x.memnun_say, x.memnun_degil_say),
          h("span", { class: "uyg-soluk kucuk" }, t(`${x.memnun_degil_say} şikâyet · ${x.memnun_say} övgü`, `${x.memnun_degil_say} complaints · ${x.memnun_say} praise`))),
        ik("ok", 16))))));
  const analistNotu = h("section", { class: "uyg-kart uyg-not" },
    h("div", { class: "uyg-not-ust" }, h("span", { class: "uyg-ust-etiket" }, t("Analist notu", "Analyst note")),
      h("span", { class: "uyg-soluk kucuk" }, tarih(d.son_tarama))),
    h("h2", { class: "uyg-not-baslik" }, t("Pazarlarda öne çıkanlar", "What stands out across markets")),
    d.not.map(n => h("p", {}, n.metin, " ", h("a", { class: "uyg-neden", href: yol("sirket", n.pazar, n.sekme) },
      t("Kanıt", "Evidence"), ik("ok", 12)))),
    h("p", { class: "uyg-soluk kucuk uyg-not-dip" }, t("Bu not, analiz sonuçlarından kurallarla otomatik yazılır; her cümle kanıtına bağlıdır.",
      "This note is written automatically from the analysis results by rules; every sentence links to its evidence.")));
  const harita = d.harita && h("section", { class: "uyg-kart genis" },
    h("div", { class: "uyg-kart-ust" }, h("div", {}, h("h2", {}, d.harita_baslik),
      h("p", { class: "uyg-alt-baslik" }, t("Sağ = talep büyük, yukarı = rekabet dağınık (çok marka). Kabarcık = incelenen yorum, koyu renk = en büyük fırsatta memnuniyetsizlik yüksek. Tıklayınca rapor açılır.",
        "Right = larger demand, up = fragmented competition (many brands). Bubble = reviews studied; darker = higher dissatisfaction in the top opportunity. Click to open the report.")))),
    (() => { const g_ = grafik(d.harita, 420); const div = g_[0].firstChild;
      requestAnimationFrame(() => setTimeout(() => div.on && div.on("plotly_click", ev => {
        const k = ev.points[0].customdata; if (k) git(yol("sirket", k)); }), 300)); return g_; })());
  const pazarTablosu = h("section", { class: "uyg-kart", id: "pazarlar" },
    h("div", { class: "uyg-kart-ust" }, h("div", {}, h("h2", {}, t("Pazar raporları", "Market reports")),
      h("p", { class: "uyg-alt-baslik" }, t("Bir pazara tıklayarak tam raporu açın.", "Click a market to open its full report.")))),
    h("div", { class: "uyg-tablo-kap" }, h("table", { class: "uyg-tablo" },
      h("thead", {}, h("tr", {}, h("th", {}, t("Pazar", "Market")), h("th", { class: "sag" }, t("Yorum", "Reviews")),
        h("th", { class: "sag" }, t("Memnun", "Satisfied")), h("th", { class: "sag" }, t("Kanal riski", "Channel risk")))),
      h("tbody", {}, d.pazarlar.map(p_ => h("tr", { tabindex: "0", onclick: () => git(yol("sirket", p_.ad)),
        onkeydown: e => { if (e.key === "Enter") git(yol("sirket", p_.ad)); } },
        h("td", {}, h("b", {}, p_.goster), h("div", { class: "uyg-soluk kucuk" }, p_.firsat ? `▲ ${p_.firsat}` : "")),
        h("td", { class: "sag" }, bin(p_.yorum)),
        h("td", { class: "sag" }, yz(p_.memnun)),
        h("td", { class: "sag" + (p_.kanal >= 25 ? " kotu" : "") }, yz(p_.kanal))))))));
  const isler = d.isler && d.isler.length ? h("div", { class: "uyg-bant" }, h("span", { class: "uyg-nokta" }),
    t("Süren analiz: ", "Running analysis: "), d.isler.map(i => h("a", { href: yol("is", i.is_id, "sirket") },
      `${i.goster || i.kategori} (${i.durum === "bekliyor" ? t("sırada", "queued") : `${i.adim}/7`})`))) : null;
  doldur(kabuk.govde, ustCubuk(d), h("div", { class: "uyg-icerik" },
    h("div", { class: "uyg-baslik" },
      h("div", {}, h("p", { class: "uyg-ust-etiket" }, pl ? t(`${pl} · tüm pazarlar`, `${pl} · all markets`) : t("Tüm pazarlar", "All markets")),
        h("h1", {}, t("Genel bakış", "Overview")))),
    isler, kpi,
    h("div", { class: "uyg-izgara" }, firsatListesi, analistNotu),
    h("div", { class: "uyg-izgara" }, harita, pazarTablosu)));
  kpiDeger.forEach(([el, v, b]) => sayarakGoster(el, v, b));
  if (sorgu.get("bolum") === "pazarlar") document.getElementById("pazarlar")?.scrollIntoView({ behavior: "smooth" });
}

// Ctrl/⌘ K → uygulama araması
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    const g_ = document.querySelector(".uyg-ara-girdi");
    if (g_) { e.preventDefault(); g_.focus(); }
  }
});

// ================================================================ yönlendirme
function navGuncelle(rol) {
  document.querySelectorAll(".nav-link").forEach(a => a.classList.toggle("aktif", a.dataset.rol === rol));
}

function yonlendir() {
  clearTimeout(yoklamaZamanlayici);
  const sayfa = document.getElementById("sayfa");
  const [yolKismi, sorgu = ""] = location.hash.replace(/^#\/?/, "").split("?");
  FILTRE = Object.fromEntries([...new URLSearchParams(sorgu)].filter(([a, v]) => FILTRE_BOYUT.includes(a) && v));
  const [bolum, ...parca] = yolKismi.split("/").filter(Boolean).map(decodeURIComponent);
  document.body.classList.toggle("uygulama", bolum === "sirket" && !parca[0]);  // Genel bakış: tam ekran uygulama görünümü
  window.scrollTo(0, 0);
  if (bolum === "tuketici") {
    navGuncelle("tuketici");
    return parca[0] ? tuketiciRapor(sayfa, parca[0]) : tuketiciAna(sayfa);
  }
  if (bolum === "sirket") {
    navGuncelle("sirket");
    return parca[0] ? sirketRapor(sayfa, parca[0], parca[1]) : genelBakis(sayfa);
  }
  if (bolum === "yeni") {
    navGuncelle("sirket");
    return sirketAna(sayfa);
  }
  if (bolum === "is" && Number(parca[0])) {
    const rol = parca[1] === "tuketici" ? "tuketici" : "sirket";
    navGuncelle(rol);
    return isSayfasi(sayfa, Number(parca[0]), rol);
  }
  navGuncelle(null);
  girisSayfasi(sayfa);
}

document.querySelectorAll(".dil-dugme").forEach(b => b.addEventListener("click", () => dilDegistir(b.dataset.dil)));
sabitMetinleriCevir();
window.addEventListener("hashchange", yonlendir);
yonlendir();
