---
tags: [sunum]
guncelleme: 2026-10-19
---
# Olası Sorular (hazırlık)

**Modele neden güvenelim?**
Elle etiketlenmiş örneklemle doğruluk ve F1 ölçüyoruz (Faz 5). Analiz hattı sabit olduğu için ölçüm tekrarlanabilir. → [[Ajan araştırmayı yönetir, analiz sabit hattır]]

**Ajan nerede, bu sadece bir script değil mi?**
Kullanıcı yalnızca kategori adı veriyor; hangi ürünlere, hangi platformlara, kaç yoruma bakılacağına ve verinin yeterli olup olmadığına model karar veriyor, araçları kendisi çağırıyor. *(Faz 3 sonrası canlı gösterilecek)*

**Neden tek ürün değil de kategori?**
Pazar boşluğu bir pazarın eksiğidir; tek ürün yalnızca o ürünün zayıflığını gösterir. Bir şikâyetin rakiplerin çoğunda olduğunu (= kimsenin çözmediğini) görmek için kategoriye bakmak gerekir. → [[Kapsam ve Sunum Formu]]

**Topladığınız verinin doğru olduğunu nereden biliyorsunuz?**
Her kategoride örnek yorumları sitedeki orijinalleriyle (metin, puan, tarih) elle karşılaştırıyoruz; otomatik kontroller tekrar ve arayüz metnini yakalıyor. → [[Veri doğrulama yöntemi]]

**Neden yıldız puanlarını kullanmıyorsunuz?**
Kullanıyoruz ama tek başına güvenilmez → [[Puan-metin çelişkisi - sahte ürüne 5 yıldız]]

**Gerçekten her sektörde çalışıyor mu?**
Konu listesi kodda yok, model her kategori için kendisi buluyor. Kanıt: iki farklı sektörde aynı kodla demo.

**Web kazıma yasal mı?**
Sitelerin kullanım koşulları otomatik veri toplamayı genelde kısıtlar. Proje akademik ve düşük hacimli (test aşamasında ürün başına 15 yorum). Gerçek bir işletmede resmî API veya veri sağlayıcı kullanılmalı.

**Kişisel veri (KVKK)?**
Kullanıcı adı, sipariş numarası gibi kişisel alanları **kaydetmiyoruz**; yalnızca yorum metni, puan ve tarih. (Servisler bu alanları döndürüyor, bilinçli olarak atlıyoruz.)

**Örneklem temsilî mi?**
Hayır, tam değil: şikâyet edenler yorum yazmaya daha meyilli; yazısız yıldız puanları elenir; platformlar farklı kitlelere hitap eder (AliExpress global). Sonuçlar "müşterilerin tamamı" değil, "yorum yazanlar" hakkındadır.

**Maliyeti ne?**
*(Faz 5'te ölçülecek: Gemini istek sayısı/süresi vs. analistin yorum okuma süresi)*
