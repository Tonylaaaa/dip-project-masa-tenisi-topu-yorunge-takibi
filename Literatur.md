# Literatür Taraması

## 2. Üye — Yavuz Selim GÜZEL (Renk Segmentasyonu ve Hibrit Maske Birleştirme)

### Makale 1: HSV Renk Uzayı ile Görüntü Segmentasyonu
* **Künye:** Sural, S., Qian, G., & Pramanik, S. (2002). *Segmentation and histogram generation using the HSV color space for image retrieval.* Proceedings of the IEEE International Conference on Image Processing (ICIP), Vol. 2, pp. II-589–II-592.
* **Makalenin Özeti:** Çalışma, RGB renk uzayının aydınlatma değişimlerine aşırı duyarlı olmasından dolayı segmentasyonda yetersiz kaldığını; buna karşılık HSV (Hue-Saturation-Value) uzayının renk tonu, doygunluk ve parlaklığı ayırarak insan görsel algısına daha yakın sonuçlar verdiğini göstermektedir. Özellikle düşük doygunluklu akromatik (beyaz/gri/siyah) bölgeler ile yüksek doygunluklu kromatik (renkli) bölgelerin farklı eşikleme kuralları gerektirdiği ortaya konulmuştur.
* **Projeye Katkısı:** Beyaz masa tenisi topu renksiz (akromatik) olduğu için HSV uzayında renk tonundan (H) ziyade düşük doygunluk (`S`) ve yüksek parlaklık (`V`) kullanılması gerektiğini, turuncu topta ise dar bir `H` aralığı ve yüksek `S` gerektiğini teorik olarak desteklemiştir. Ayrıca iç mekân yansımalarında HSV'nin neden gürültü ürettiğini anlamamızı ve parlaklığı tamamen ayıran CIE Lab uzayıyla karşılaştırma yapmamızı sağlamıştır.

### Makale 2: Masa Tenisi Topunda Renk ve Hareket/Bölge Tabanlı Hibrit Takip
* **Künye:** Zhang, Z., Xu, D., & Tan, M. (2010). *Visual measurement and prediction of ball trajectory for table tennis robot.* IEEE Transactions on Instrumentation and Measurement, 59(12), 3195–3205.
* **Makalenin Özeti:** Masa tenisi robotu için yüksek hızlı topun gerçek zamanlı tespitini ve yörünge tahminini inceleyen bu çalışmada, karmaşık salon arka planlarında tek başına renk eşiklemenin yanlış tespitlere (false positive) yol açtığı gösterilmiştir. Renk segmentasyonunun hareket bilgisi ve bir önceki top konumu çevresindeki arama bölgesi (ROI) kısıtıyla birlikte kullanılması sayesinde hem arka plan gürültüsünün temizlendiği hem de gerçek zamanlı takip kararlılığının arttığı kanıtlanmıştır.
* **Projeye Katkısı:** `src/color_mask.py` içinde kullandığımız genişletilmiş hareket maskesi + renk maskesi kesişimi (`bitwise_and`) ile topun tepe noktasında yavaşladığı anlarda devreye giren önceki merkez çevresinde dairesel ROI yedeği (fallback) hibrit kuralının doğrudan temel dayanağını oluşturmuştur.
