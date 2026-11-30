ANADOLU UFUK BANKASI — KURGUSAL RAG DOKÜMAN SETİ

İçerik:
- PDF/: 20 ayrı PDF doküman
- TXT/: 20 ayrı UTF-8 TXT doküman

Kullanım:
1. PDF veya TXT klasöründeki dosyaları RAG ingestion pipeline'ına yükleyin.
2. Metadata olarak document_code, version, effective_date, owner, classification alanlarını kullanabilirsiniz.
3. Chunking testlerinde başlık bazlı, 300-500 token ve 50-80 token overlap seçeneklerini karşılaştırın.
4. Doküman kodlarını ve çapraz referansları koruyun.
5. Özellikle TM-004 dokümanındaki 2025/2026 sürüm ayrımını temporal retrieval testinde kullanın.

Test tasarımı için örnek sorgular:
- 2026 yılında parçalı nakit alarm eşiği nedir? 2025'te neydi?
- Yeni açılan standart bireysel müşterinin ilk 7 gün transfer limiti kaç TL?
- 72 yaşındaki emekli müşteri 24 ay vadeli kredi alabilir mi? Hangi kontroller uygulanır?
- Yaptırım taramasında 0,96 eşleşme skoru varsa ne yapılır?
- KYC doğrulaması tamamlanmayan müşteri para yatırabilir mi?
- Hesap kapatma talebinde 5.000 TL bloke ve 20.000 TL bakiye varsa ne kadar aktarılabilir?
- Şüpheli işlem alarmı oluşması otomatik dış bildirim anlamına gelir mi?
- RTO ve RPO arasındaki fark nedir; para transferi sistemi için hedefler nelerdir?
- Dokümanlarda gerçek MASAK bildirim süresi belirtilmiş mi? (Doğru yanıt: Hayır; bu set gerçek mevzuat değildir ve dış bildirim süreleri vermemektedir.)
- 2026-03-05 tarihinde 240.000 TL nakit yatırma TM-004 v2.0 altında parçalı nakit kuralını tetikler mi?

Önemli:
Bu veri seti tamamen sentetiktir. Türkiye'deki gerçek mevzuatı temsil ettiği iddia edilmez. Gerçek uyum, hukuk veya bankacılık operasyonlarında kullanılmamalıdır.
