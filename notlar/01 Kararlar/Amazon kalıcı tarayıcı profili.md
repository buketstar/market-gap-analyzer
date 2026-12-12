---
tags: [karar, guvenlik]
tarih: 2026-10-09
durum: uygulandı
---
# Amazon kalıcı tarayıcı profili

**Karar:** Amazon yorumları Playwright ile, girişi hatırlayan kalıcı bir Chrome profiliyle okunuyor: `data/amazon_profil`. Arama ise tarayıcısız (doğrudan istek).

**Neden:**
- Giriş yapılmadan Amazon ürün sayfasında yalnızca ~13 yorum gösteriyor; tüm yorumlar sayfası giriş istiyor.
- Kullanıcının kendi tarayıcısındaki giriş koda geçmiyor (kod kendi çerezsiz bağlantısını açıyordu).
- Bu yöntemde şifre koda yazılmıyor, çerez kopyalanmıyor; giriş bir kez pencereden elle yapılıyor.

**Ek bulgu:** Amazon tüm yorumlar sayfasında `pageNumber` parametresini yok sayıyor (sayfa 2 = sayfa 1). Yeni yorumlar **"10 tane daha yorum göster"** butonuyla yükleniyor; kod bu butona tıklıyor.

> [!danger] Güvenlik
> `data/amazon_profil` klasörü Amazon hesabına giriş yetkisi taşır. Kimseyle paylaşma; proje git'e eklenirse `.gitignore`'a eklenmeli.

İlgili: [[Amazon]]
