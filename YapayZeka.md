# Yapay Zekâ Kullanım Kaydı ve Kod Yorumları

## 2. Üye — Yavuz Selim GÜZEL (Renk Segmentasyonu ve Hibrit Maske Birleştirme)

* **Kullanılan Yapay Zekâ Aracı:** Google Gemini
* **Görev Alanı:** Renk Uzayı Dönüşümü (HSV / CIE Lab), Renk Eşikleme, Hibrit Maske Birleştirme ve Veri Etiketleme

### Yapay Zekâ Desteğiyle Geliştirilen Kodlar ve Ne İş Yaptıklarına Dair Yorumlarım

#### 1. `src/color_mask.py` (Ana Renk Segmentasyonu ve Maske Birleştirme Modülü)
* **`DEFAULT_THRESHOLDS` sözlüğü:** Beyaz ve turuncu top için HSV ve CIE Lab alt/üst renk sınırlarını tutar. Beyaz topta HSV için düşük doygunluk (`S <= 55`) ve yüksek parlaklık (`V >= 185`), CIE Lab için ise parlaklık (`L >= 190`) ile nötr beyaz merkezi (`a, b ∈ [118, 138]`) tanımlanmıştır.
* **`_ensure_binary_mask()` fonksiyonu:** 1. üyenin ürettiği hareket maskesi farklı veri tipinde, 3 kanallı veya farklı boyutta gelirse bunu otomatik olarak tek kanallı `uint8 (0 veya 255)` ikili maskeye çevirir. Böylece `main.py` birleştirmesinde boyut/tip uyuşmazlığı hatası çıkmasını önler.
* **`convert_to_hsv()` ve `convert_to_lab()` fonksiyonları:** OpenCV'nin BGR formatında okuduğu kareyi `cv2.cvtColor()` ile HSV veya CIE Lab renk uzayına dönüştürür.
* **`clean_mask()` fonksiyonu:** Maske üzerindeki tekil beyaz gürültü noktalarını `3x3` eliptik açma (`MORPH_OPEN`) ile siler, topun içindeki küçük kopuklukları ise `5x5` kapama (`MORPH_CLOSE`) ile doldurur.
* **`get_color_mask()` fonksiyonu:** Seçilen renk uzayı (`lab` veya `hsv`) ve top rengine (`white` veya `orange`) göre `cv2.inRange()` uygulayarak yalnızca top rengindeki pikselleri beyaz (255), geri kalanı siyah (0) yapan renk maskesini üretir.
* **`combine_masks()` fonksiyonu:** 1. üyenin hareket maskesi ile renk maskesini iki kurallı hibrit yöntemle birleştirir:
  1. *Genişletilmiş kesişim:* Top hızlı giderken kare farkı 2–4 piksel kayabildiği için hareket maskesini önce `7x7` eliptik çekirdekle genişletir (`cv2.dilate`), sonra renk maskesiyle `cv2.bitwise_and` yaparak kesiştirir. Bu sayede sabit beyaz klimalar ve hareket eden oyuncular elenir.
  2. *Yavaşlama (fallback) yedeği:* Top havada anlık yavaşladığında hareket maskesi boşalabilir. Kesişimde 12 pikselden az beyaz alan kalırsa, bir önceki bilinen top merkezi (`prev_center`) etrafında `90 px` yarıçaplı dairesel bölge (ROI) içinde doğrudan renk maskesine geçer; böylece takip kopmaz ve sabit arka plan nesneler maskeye sızmaz.
* **`ColorMaskSegmenter` sınıfı:** `main.py` dosyasında birleştirme yapılırken `seg.process(frame, motion_mask, prev_center)` şeklinde tek satırda tüm 2. üye işlemlerini çalıştırmayı sağlar.
* **`build_comparison_panel()` ve `run_demo()` fonksiyonları:** Aynı karede Orijinal, HSV, CIE Lab ve Hibrit çıktıyı 2x2 pencere hâlinde yan yana gösterir; canlı kaydırıcılarla eşikleri test etmeyi ve `S` tuşuyla `results/deney2_renk_uzayi/` altına karşılaştırma görsellerini kaydetmeyi sağlar.

#### 2. Yardımcı Veri Araçları (`clip_selector.py` ve `label_tool.py`)
* **`clip_selector.py`:** Uzun salon kayıtlarından (`part1`–`part4`) orijinal çözünürlüğü bozmadan 6'şar saniyelik 4 kesit çıkarıp süre/kare bilgilerini `clips_log.csv` dosyasına kaydeder.
* **`label_tool.py`:** Ekranda 3x büyüteç açarak küçük masa tenisi topunun tam merkezini (`Sol Tık`), sekme anını (`Sağ Tık`) ve görünmediği kareleri (`Space`) kare bazlı Ground Truth CSV formatında etiketlemeyi sağlar.

### Kendi Doğrulamam ve Müdahalem
Üretilen kodlar salon videoları üzerinde birebir çalıştırılmış; ilk testte alınan `argparse --video` hatası analiz edilerek dosya seçme penceresi (`tkinter`) eklenmiş ve 2x2 canlı karşılaştırma çıktılarında HSV'nin beyaz klima ile cam yansımalarında ürettiği gürültü gözlemlenerek ana renk uzayı **CIE Lab** olarak doğrulanmıştır.
