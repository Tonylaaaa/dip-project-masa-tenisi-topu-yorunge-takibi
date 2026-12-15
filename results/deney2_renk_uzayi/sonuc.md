# Deney 2: Renk Uzayı Karşılaştırması (HSV vs. CIE Lab) ve Hibrit Maske Sonucu

* **Sorumlu Üye:** 2. Üye — Yavuz Selim GÜZEL
* **İlgili Kod:** `src/color_mask.py`
* **Veri Seti:** Sabit kameralı salon kayıtlarından seçilen 4 kesit (`v2_01` – `v2_04`), toplam **22.51 sn / 679 kare** (30 FPS) — 3 Geliştirme (`dev`, 520 kare) / 1 Test (`test`, 159 kare)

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

## 3. Karşılaştırma Görselleri

*(Bu klasöre yüklediğin 2x2 karşılaştırma PNG dosya adlarıyla eşleştir:)*

![HSV vs CIE Lab ve Hibrit Maske — Örnek 1](./hsv_vs_lab_ornek_1.png)

![HSV vs CIE Lab ve Hibrit Maske — Örnek 2](./hsv_vs_lab_ornek_2.png)
