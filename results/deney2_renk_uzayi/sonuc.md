# Deney 2: Renk Uzayı Karşılaştırması (HSV vs. CIE Lab) ve Hibrit Maske Sonucu

* **Sorumlu Üye:** 2. Üye — Yavuz Selim GÜZEL
* **İlgili Kod:** `src/color_mask.py`
* **Veri Seti:** Sabit kameralı salon kayıtlarından seçilen kesitler (`v2_01` – `v2_05` etiketli çıktılar), 30 FPS — Geliştirme (`dev`) ve Test (`test`) senaryoları

---

## 1. Yöntem Karşılaştırması (HSV vs. CIE Lab vs. Hibrit)

| Yöntem | Kullanılan Eşik (Beyaz Top) | Arka Plan Gürültüsü | Top Bütünlüğü | Değerlendirme |
| :--- | :--- | :--- | :---: | :--- |
| **HSV Renk Maskesi** | `H:[0,179], S:[0,55], V:[185,255]` | Yüksek (sağdaki beyaz klima, tavan ışıkları, cam yansımaları ve açık gri kıyafetler maskeye giriyor) | Orta | Tek başına yetersiz |
| **CIE Lab Renk Maskesi** | `L:[190,255], a:[118,138], b:[118,138]` | Düşük (sarımsı cam yansımaları `b` kanalında eleniyor, klima gürültüsü belirgin azalıyor) | Yüksek | Ana renk uzayı seçildi |
| **Hibrit (CIE Lab + Hareket)** | `dilate(7x7)` + `bitwise_and` + `ROI(90px)` fallback | Çok düşük (sabit klima, tavan ve masa çizgisi tamamen sıfırlanıyor) | Yüksek | **Nihai çıktı olarak seçildi** |

---

## 2. Sonuç ve Değerlendirme

* **CIE Lab Neden Seçildi:** Parlaklık (`L`) kanalını renk (`a, b`) kanallarından ayırdığı ve nötr beyaz (`128, 128`) çevresinde dar sınırlandığı için CIE Lab, salon ortamındaki beyaz top segmentasyonunda HSV'ye karşı daha temiz sonuç vermiştir.
* **Hibrit Birleştirme (`bitwise_and` + Genişletme + ROI):** Hareket maskesinin `7x7` eliptik çekirdekle genişletilip (`cv2.dilate`) CIE Lab maskesiyle kesiştirilmesi (`cv2.bitwise_and`), sabit beyaz arka plan nesnelerini ve hareket eden oyuncuların büyük kısmını ayıklar; topun yavaşladığı karelerde (`< 12` piksel) `prev_center` çevresindeki `90 px` dairesel ROI yedeği takip kopmasını engeller.
* **Takip Modülü (`tracker.py` / `main.py`) Uyumu:** Çıktı tek kanallı `uint8 (0/255)` ikili maske olarak üretilir ve `ColorMaskSegmenter.process(frame_bgr, motion_mask, prev_center=last_xy)` çağrısıyla doğrudan bağlanabilir.

---

## 3. Karşılaştırma Görselleri (2x2 Paneller)

Her görselde sırasıyla **Orijinal Kare** (sol üst), **HSV Renk Maskesi** (sağ üst), **CIE Lab Renk Maskesi** (sol alt) ve **Hibrit (Lab + Hareket)** maskesi (sağ alt) yer almaktadır:

* **Yavaş ralli (`v2_01_part1_yavas_4s_10s`):**
  ![Yavaş Ralli Kare 0002](./hsv_vs_lab_v2_01_part1_yavas_4s_10s_f0002.png)
  ![Yavaş Ralli Kare 0064](./hsv_vs_lab_v2_01_part1_yavas_4s_10s_f0064.png)
  ![Yavaş Ralli Kare 0093](./hsv_vs_lab_v2_01_part1_yavas_4s_10s_f0093.png)

* **Hızlı ralli — hareketli arka plan gürültüsü (`v2_02_part2_hizli_1s_7s`):**
  ![Hızlı Ralli 1 Kare 0016](./hsv_vs_lab_v2_02_part2_hizli_1s_7s_f0016.png)
  ![Hızlı Ralli 1 Kare 0052](./hsv_vs_lab_v2_02_part2_hizli_1s_7s_f0052.png)

* **Hızlı ralli — beyaz arka plan ve cam yansıması (`v2_03_part3_hizli_2s_8s`):**
  ![Hızlı Ralli 2 Kare 0085](./hsv_vs_lab_v2_03_part3_hizli_2s_8s_f0085.png)
  ![Hızlı Ralli 2 Kare 0147](./hsv_vs_lab_v2_03_part3_hizli_2s_8s_f0147.png)

* **Yüksek hız ve sekme (`v2_05_part4_son_0s_6s`):**
  ![Yüksek Hız Kare 0014](./hsv_vs_lab_v2_05_part4_son_0s_6s_f0014.png)
  ![Yüksek Hız Kare 0102](./hsv_vs_lab_v2_05_part4_son_0s_6s_f0102.png)
