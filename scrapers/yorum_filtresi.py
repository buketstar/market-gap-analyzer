import re

# Ürün hakkında bilgi taşımayan kelime kökleri: teşekkür, kargo/teslimat, satıcı/mağaza, genel memnuniyet
DOLGU_KOKLERI = (
    "teşekkür", "tesekkur", "teslim", "kargo", "hediye", "hızlı", "hizli", "paket",
    "satıcı", "satici", "sağol", "sagol", "ellerinize", "sağlık", "saglik",
    "geldi", "ulaştı", "ulasti", "elime",
    "mağaza", "magaza", "gönderi", "gonderi", "sipariş", "siparis", "memnun", "sorunsuz",
)
BAGLACLAR = {"ve", "için", "icin", "çok", "cok", "de", "da", "bir", "en", "kadar"}

# Tek başına bilgi vermeyen genel kelimeler (kök değil, tam eşleşme; "sabah" gibi kısa kelimeler başka kelimelerin başı olabilir)
GENEL_KELIMELER = {
    "şekilde", "sekilde", "sabah", "akşam", "aksam", "edildi", "oldu",
    "kaldım", "kaldim", "kaldı", "kaldi", "verdim", "verdiğim", "verdigim",
}

# "güzel bir şekilde geldi", "sağlam bir şekilde ulaştı" -> teslimatı anlatır, ürünü değil
TESLIMAT_KALIBI = re.compile(r"[^\W\d_]+\s+bir\s+(şekilde|sekilde)")

# Tek kelime olsa da ürün hakkında önemli bilgi taşıyan kökler ("Sahte!", "Arızalı")
GUCLU_KOKLER = (
    "sahte", "çakma", "cakma", "taklit", "replika", "fake", "orijinal", "orjinal",
    "bozuk", "kırık", "kirik", "arıza", "ariza", "defo", "çalışmıyor", "calismiyor",
)


def kucuk_harf(metin):
    """Türkçe İ/I harflerini doğru küçülterek lower() yapar."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def sade(metin):
    """Küçük harf + Türkçe karakterleri ASCII'ye çevirir: 'Kulaklık' -> 'kulaklik'.
    Linkten türetilen ürün adlarında Türkçe karakter olmadığı için karşılaştırmalarda kullanılır."""
    return kucuk_harf(metin).translate(str.maketrans("ıçğöşü", "icgosu"))


# Çince/Japonca kelimeler arasında boşluk yok; bu alfabelerde kelime yerine harf sayılır
BOSLUKSUZ_ALFABE = re.compile(r"[぀-ヿ㐀-鿿]")


def icerikli_mi(yorum_metni):
    """Ürün hakkında bilgi vermeyen yorumları eler: 'Hızlı teslimat teşekkürler',
    'Magazaya hızlı gönderimi için teşekkürler', 'Ürün çok güzel bir şekilde geldi.' gibi.
    Dolgu kelimeleri çıkarıldıktan sonra en az 2 anlamlı kelime kalmalı
    (ya da 'sahte', 'arızalı' gibi güçlü bir ürün sinyali olmalı).
    Her alfabede çalışır (AliExpress'te Korece, Rusça, Arapça... yorumlar geliyor);
    dolgu kelime listesi ise yalnızca Türkçe yorumları etkiler.
    Değiştirdikten sonra: python testler\\filtre_testi.py"""
    metin = TESLIMAT_KALIBI.sub(" ", kucuk_harf(yorum_metni))
    kelimeler = re.findall(r"[^\W\d_]+", metin)
    if any(k.startswith(GUCLU_KOKLER) for k in kelimeler):
        return True
    anlamli = [
        k for k in kelimeler
        if k not in BAGLACLAR and k not in GENEL_KELIMELER and not k.startswith(DOLGU_KOKLERI)
    ]
    if len(anlamli) >= 2:
        return True
    return len(BOSLUKSUZ_ALFABE.findall(yorum_metni)) >= 6
