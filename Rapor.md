# Masa Tenisi Topunun Yörüngesini Çıkarma — Proje Raporu

Digital Image Processing dönem projesi, Konu 10: HSV + kare farkı + kontur analizi.

## 1. Problem

Sabit (telefon) kamerayla yandan çekilmiş masa tenisi videosunda:

- topu bulmak,
- kareler arasında takip etmek,
- hareket yolunu görüntü üzerine çizmek,
- topun görünmediği kareleri belirtmek (temel hedef).

İleri hedefler: hızlı hareket bulanıklığı ve kısa süreli örtülme sonrasında takibi sürdürmek, topun düşey hareketindeki yön değişiminden masa üzerinde sekme adayları çıkarmak.

## 2. Veri ve etiketler

Ayrıntılar `data/README.md` dosyasındadır.

| Video | Süre | Küme | Koşul |
|---|---|---|---|
| part1_yavas | 102.2 sn | geliştirme | yavaş tempo, kontrollü ralli |
| part2_hizli | 41.0 sn | geliştirme | hızlı ralli; arkadan geçen insanlar |
| part3_hizli | 56.0 sn | geliştirme | hızlı ralli; parlak arka plan, cam yansıması, el kamerası, oyunsuz bölümler |
| part4_son | 49.6 sn | **test** | sürekli sekme, yüksek hız (hareket bulanıklığı) |

- Videolar 1280×720, 30 fps. Ayrım video düzeyindedir: geliştirme 199 sn (%80), test 50 sn (%20).
- Birleşik (tek parça) video kullanılmadı. 1. üyenin birleşik video üzerindeki ilk denemesi, 4 videonun geliştirme kümesinde yeniden yapıldı (Deney 1).

**Etiketler.**
- 2. üye (Yavuz) her videodan 5–6 sn'lik bir klip kesti (`clip_selector.py`) ve her karesini etiketledi (`label_tool.py`): 679 kare.
- Geliştirme kümesinde 520 kare, testte 159 kare var.
- Klip etiketleri, klibin uzun videodaki başlangıç karesiyle (120 / 53 / 85 / 23) 4 videonun karelerine çevrilir. Başlangıç kareleri piksel karşılaştırmasıyla doğrulandı.

**Çapraz kontrol.**
- İlk etiketlerin topla hizalı olmadığı ölçüldü (Deney 6): yalnızca %11–16'sı topa 15 px içindeydi.
- Ensar ve Bilal, `capraz_kontrol.py` ile 679 karenin tamamını kontrol etti. 200 kare onaylandı, 479 kare düzeltildi (10'u "görünmüyor"). Uyum oranı 0.25–0.33.
- Düzeltmeden sonra etiketlerin medyan sapması 4–10 px.
- **Eşleşme kuralı (testten önce belirlendi):** Tahmin etikete ≤ 15 px ise doğru (TP). Kesinlik = TP / (TP + FP), duyarlılık = TP / (TP + FN), F1 = ikisinin harmonik ortalaması.

## 3. Yöntem ve gerekçesi

```
kare ─► [ENSAR] gri + Gaussian 5×5 ─► merkezli üç kare farkı ─► eşik 20 ─► kapama 11×11 ─► HAREKET MASKESİ
   └──► [YAVUZ] BGR→Lab ─► L≥190, a,b∈[118,138] ─► açma 3 + kapama 5 ──────────────────────► RENK MASKESİ
        [YAVUZ] combine_masks (hibrit): hareket 7×7 genişletilir ─► AND renk;
                kesişim < 12 px ise son bilinen top merkezinin 90 px çevresindeki renk maskesi ─► BİRLEŞİK MASKE
[BİLAL] kontur (alan 40–1200, dairesellik ≥0.7, en-boy ≥0.35, uzunluk ≤60) ─► adaylar
        ─► sabit hız modelli takip (kapı 70 px + 30 px/kayıp kare, onay ≥4 isabet ve ≥25 px hareket)
        ─► son işlem: geriye doldurma, ≤8 karelik boşlukta x doğrusal / y parabolik kestirim,
           görünmeyen aralıklar, sekme (vy +→−, x yönü aynı, yerel en alt nokta, masa bandında)
```

- **Merkezli üç kare farkı (Ensar).** Sabit kamerada hızlıdır, hayalet izi siler ve maske tam t anındaki konumu verir.
- **Lab renk maskesi (Yavuz).**
  - Beyaz top akromatiktir: Lab'da yüksek L ve 128'e yakın a, b.
  - Parlaklık renkten ayrı bir kanal olduğu için sarımsı cam yansımaları b kanalında elenir.
  - Eşikler Yavuz'un kaydırma çubuklu aracıyla, geliştirme kliplerinde seçildi.
- **Hibrit birleştirme (Yavuz).**
  - Renk tek başına yetmez: tavan, klima ve kıyafet de beyaz. Hareket de tek başına yetmez: oyuncular ve raket de hareket ediyor.
  - Hareket maskesi genişletilerek kesiştirilir; böylece bulanık topun kenarları kaybolmaz.
  - Top yavaşlayıp hareket maskesi boşaldığında, takipçinin son bildiği merkezin çevresindeki renk maskesine geçilir. Bu merkez `tracker.selected_prediction` ile verilir.
- **Kontur ve dairesellik (Bilal).** Ölçü `C = 4πA/P²`. Eşik Deney 4'te geliştirme F1'ine göre 0.7 seçildi.
- **Nokta takibi (Bilal).** Top küçük olduğu için görünüm şablonu taşımaz; konum ve hıza dayalı eşleştirme yeterlidir (Yilmaz vd., 2006). Komşu karelerde devamı olmayan adaylar iz onayına ulaşamaz (Tamaki ve Saito, 2013).
- **Sekme (Bilal).** Topun düşey hızının yön değiştirdiği kare, masa bandındaysa sekme adayı sayılır (Tamaki ve Saito, 2013; Ning vd., 2023).

## 4. Karşılaştırmalı deneyler (geliştirme kümesi)

Komut: `py src/deneyler.py <deney>`. Tablolar `results/deneyN_*/` klasörlerindedir.
- **Etiketli metrikler** (kesinlik, duyarlılık, F1) geliştirme kliplerinin 520 karesinde hesaplandı.
- **Etiketsiz metrikler** (tespit oranı vb.) videoların tamamındadır.
- Deney 3–5 paralel çalıştığı için oradaki `ms_kare` değerleri yüksektir. Tek başına ölçülen hız için 5.3'e bakın.

### 4.1 Deney 1 — Kare farkı yöntemleri [1. üye, Ensar]

Her geliştirme videosunun ilk 300 karesi, eşik 20 (`results/deney1_hareket_yontemleri/`):

| Video | Yöntem | Ort. beyaz piksel | Ort. bileşen | ms |
|---|---|---|---|---|
| part1 | two_frame | 10 314 | 39.2 | 13.7 |
| part1 | **three_frame** | **4 095** | 70.2 | 12.9 |
| part1 | static_bg | 338 867 | 123.9 | 14.2 |
| part2 | two_frame | 22 600 | 45.8 | 11.9 |
| part2 | **three_frame** | **9 673** | 92.8 | 11.7 |
| part2 | static_bg | 343 159 | 93.7 | 12.8 |
| part3 | two_frame | 13 754 | 14.3 | 12.4 |
| part3 | **three_frame** | **6 358** | 26.9 | 12.1 |
| part3 | static_bg | 238 054 | 181.7 | 13.1 |

- **three_frame** hareketli alanı two_frame'e göre yarıdan fazla azaltıyor; hayalet iz yok.
- three_frame'de bileşen sayısı fazla, çünkü küçük topu eritmemek için açma kapalı. Kalan gürültü lekelerini kontur filtresi eliyor.
- **static_bg** maskenin yaklaşık 1/3'ünü beyaz yapıyor. Nedeni el kamerası kayması ve oyuncuların baştan beri kadrajda olması.

**Ensar'ın ek deneyleri** (PR #2):
- `src/motion_maskilk.py` ilk bağımsız sürümdür. `results/motion_balanced/` görselleri bu sürümün denge ayarıyla (eşik 22, blur 5, açma 3, kapama 9) üretildi. Ana hatta bu ayar değil, yukarıdaki eşik 20 / açma yok / kapama 11 kullanılır.
- Üç kare farkında iki fark görüntüsü `bitwise_and` ile birleştiriliyor. Bu işlem gri değerlere bit bazında uygulandığı için "iki fark da eşiğin üstünde" koşuluyla birebir aynı değildir (ör. 64 AND 63 = 0). Ensar, alternatif olarak `cv2.min` kullanan `and_mode='min'` seçeneğini ekledi ve part1–part3'ün tüm karelerinde karşılaştırdı (`results/and_mode_deneyi/`):

| Video | Mod | Ort. beyaz piksel | Ort. bileşen | ms/kare |
|---|---|---|---|---|
| part1 | bitwise | 5 523 | 77.1 | 3.69 |
| part1 | min | 7 585 | 50.0 | 3.43 |
| part2 | bitwise | 10 046 | 91.6 | 3.69 |
| part2 | min | 13 391 | 54.3 | 3.38 |
| part3 | bitwise | 5 174 | 32.5 | 3.86 |
| part3 | min | 6 684 | 19.2 | 3.57 |

- `min`, `bitwise` maskesinin tamamını kapsıyor; beyaz piksel %29–37 artıyor, bileşen sayısı %35–41 azalıyor (top daha az parçalanıyor).
- Bu seçenek ana hatta (`CenteredMotionMask`) **bağlı değildir**; bütün deneyler ve test `bitwise` ile yapıldı. PR #2 incelemesinde `min` geçici olarak ana hatta bağlanıp etiketli geliştirme kliplerinde denendi: F1 part1 0.776 → 0.783, part2 0.592 → 0.588, part3 0.288 → 0.344. Bu geçici değişiklik repoda yoktur; `min`'in ana hatta alınması sonraki çalışmadır.

### 4.2 Deney 2 — HSV ve Lab [2. üye, Yavuz]

Yavuz'un eşikleriyle, her 15. top tespitinde ölçüldü (`results/deney2_hsv_lab/`). Görsel karşılaştırmalar ve Yavuz'un değerlendirmesi `results/deney2_renk_uzayi/` klasöründedir.

| Video | Uzay | Top kapsama ↑ | Yanlış alarm alanı ↓ |
|---|---|---|---|
| part1 | HSV | **0.951** | 0.085 |
| part1 | Lab | 0.921 | **0.053** |
| part2 | HSV | **0.903** | 0.105 |
| part2 | Lab | 0.874 | **0.075** |
| part3 | HSV | **0.801** | 0.100 |
| part3 | Lab | 0.727 | **0.061** |

- **Lab** yanlış alarm alanını %29–39 azaltıyor; bu, Yavuz'un görsel gözlemini sayıyla doğruluyor.
- **HSV** topu birkaç puan daha iyi kapsıyor. Lab'ın dar a/b aralığı bulanık topun kenarlarını dışarıda bırakıyor.
- Takip düzeyinde iki uzay neredeyse eşit sonuç veriyor (Deney 3).

### 4.3 Deney 3 — Yöntem karşılaştırması

Parametre seçiminden önceki varsayılanlarla (eşik 20, dairesellik 0.5) yapıldı (`results/deney3_yontem_karsilastirma/`).

| Yöntem | Kesinlik | Duyarlılık | **F1** | Tespit oranı* | Ort. aday | İz |
|---|---|---|---|---|---|---|
| hareket (yalnızca Ensar) | 0.686 | 0.441 | 0.537 | 0.513 | 1.10 | 217 |
| renk_hsv (yalnızca renk) | 0.197 | 0.175 | 0.185 | 0.508 | 13.41 | 253 |
| renk_lab (yalnızca renk) | 0.245 | 0.190 | 0.214 | 0.482 | 8.46 | 213 |
| and_lab (saf kesişim) | 0.599 | 0.433 | 0.503 | 0.584 | 1.33 | 157 |
| hibrit_hsv (Yavuz hibrit) | 0.657 | **0.496** | **0.565** | 0.583 | 1.46 | 162 |
| **hibrit_lab (Yavuz hibrit)** | **0.681** | 0.480 | **0.563** | 0.570 | 1.32 | 156 |

\* Etiketsiz; topun kadrajda olmadığı kareler de paydada.

**Seçilen: `hibrit_lab`.**
- Geliştirme F1'inde iki hibrit yöntem berabere (fark 0.002). Kesinliği daha yüksek olan ve Deney 2'deki gerekçeyle (daha az yanlış alarm) Yavuz'un tercih ettiği Lab seçildi.
- **Yalnızca renk** kullanan yöntemler oyuncuları ve sabit beyaz nesneleri takip ediyor (F1 ≈ 0.2).
- **Saf kesişim (and)** yalnızca hareket yönteminden bile kötü (0.503 < 0.537). Hızlı topta kare farkı ile renk lekesi birkaç piksel kayınca kesişim topu inceltiyor.
- **Yavuz'un hibrit kuralı** genişletilmiş kesişim sayesinde bunu düzeltiyor; F1'i yalnızca harekete göre 2.6 puan artırıyor.

**Önemli not, etiketsiz ölçütün yanıltıcılığı:** Etiketler düzeltilmeden önce yöntem etiketsiz ölçütle seçilmiş ve "tespit oranı" en yüksek olan `and_lab` seçilmişti. Etiketlerle bakıldığında `and_lab` birleşik yöntemlerin en kötüsü çıktı. Tespit oranı, yanlış tespitleri de saydığı için doğruluğun yerine geçmiyor.

### 4.4 Deney 4 — Parametre seçimi (hibrit_lab)

Her satırda tek parametre değişiyor (`results/deney4_parametre/`).

| Ayar | Kesinlik | Duyarlılık | **F1** | Tespit oranı | Ort. aday |
|---|---|---|---|---|---|
| hareket eşiği 10 | 0.482 | 0.373 | 0.420 | 0.518 | 1.72 |
| hareket eşiği 20 (başlangıç) | 0.681 | 0.480 | 0.563 | 0.570 | 1.32 |
| hareket eşiği 30 | 0.678 | 0.490 | 0.569 | 0.579 | 1.30 |
| dairesellik ≥ 0.3 | 0.560 | 0.396 | 0.464 | 0.593 | 1.83 |
| **dairesellik ≥ 0.7 (seçilen)** | **0.740** | **0.490** | **0.590** | 0.434 | 0.67 |

- **Seçim: eşik 20, dairesellik 0.7.**
- Dairesellik 0.7, duyarlılığı düşürmeden kesinliği 0.68'den 0.74'e çıkarıyor. Elenen lekelerin çoğu oyuncu eli ve kıyafeti gibi yanlış adaylarmış; etiketsiz "tespit oranı"ndaki düşüş (0.57'den 0.43'e) aslında yanlış tespitlerin elenmesi.
- Eşik 30'un farkı (0.006) anlamlı değil. Eşik 10 ve dairesellik 0.3 gürültü adaylarını artırıp F1'i belirgin düşürüyor.

### 4.5 Deney 5 — Zorlaştırıcı koşullar

**Gerçek koşullar:**
- part2: arkadan geçen insanlar.
- part3: parlak arka plan, cam yansıması, el kamerası, oyunsuz bölümler.
- part4: yüksek hız ve bulanıklık.
- Tüm videolar: raketle örtülme.

**Dijital ek deneyler:** karanlık (×0.5) ve Gauss gürültüsü (σ = 15). Seçilen parametrelerle yapıldı (`results/deney5_zorlastirici_kosullar/`).

| Yöntem / koşul | Kesinlik | Duyarlılık | F1 | Tespit oranı |
|---|---|---|---|---|
| hareket / normal | 0.825 | 0.369 | 0.510 | 0.377 |
| hareket / karanlık ×0.5 | 0.791 | 0.333 | 0.469 | 0.335 |
| hareket / gürültü σ15 | 0.802 | 0.404 | 0.537 | 0.340 |
| hibrit_lab / normal | 0.740 | 0.490 | **0.590** | 0.434 |
| **hibrit_lab / karanlık ×0.5** | 0 | 0 | **0.000** | 0.000 |
| **hibrit_lab / gürültü σ15** | 0 | 0 | **0.000** | 0.000 |

**Başarısızlık örneği: sabit renk eşiği iki dijital koşulda da tamamen çöküyor.**
- **Karanlık:** Top L ≈ 108'e düşüyor ve L ≥ 190 eşiğini geçemiyor.
- **Gürültü:** σ15'lik gürültü beyaz pikselleri a, b ∈ [118, 138] aralığının dışına itiyor; 3×3 açma işlemi kalan dağınık pikselleri de siliyor. Yedek kural da aynı renk maskesine dayandığı için kurtaramıyor.
- **Hareket yöntemi** iki koşulda da F1 ≈ 0.47–0.54 ile çalışmaya devam ediyor.

Olası çözümler (sonraki çalışma; test verisine bakılmadan):
- eşiği karenin parlaklık dağılımına göre uyarlamak,
- renkten önce blur uygulamak,
- renk maskesi boşalınca hareket yöntemine geri dönmek.

### 4.6 Deney 6 — Etiket tutarlılık kontrolü

Takip edilen top konumu ile etiket arasındaki mesafe ölçüldü (`results/deney6_etiket_kontrolu/`). Bu kontrol, etiket hatasını yakalamak için yapıldı.

| Klip | İlk etiketler: ≤15 px oranı | Çapraz kontrol sonrası: ≤15 px oranı | Sonra: medyan px |
|---|---|---|---|
| v2_01 (part1) | 0.106 | **0.813** | 4.6 |
| v2_02 (part2) | 0.158 | **0.821** | 4.5 |
| v2_03 (part3) | 0.128 | **0.564** | 9.8 |
| v2_05 (part4) | 0.121 | **0.773** | 4.2 |

- İlk etiketler topun 15–40 px yanındaydı; büyütülmüş görseller `*_etiket_yesil_takip_kirmizi.jpg` dosyalarında.
- Etiketleme aracının doğru kareyi gösterdiği test edildi; sorun tıklama konumlarındaydı.
- Çapraz kontrolden sonra etiketler topla hizalı. Bu bölüm, çapraz kontrolün neden zorunlu olduğunu gösteriyor.

## 5. Sonuçlar

### 5.1 Test (part4_son)

`py src/deneyler.py test` → `results/test/`. Etiketli test karesi 159.

| Çalıştırma | Yöntem ve ayar | Kesinlik | Duyarlılık | **F1** | Medyan hata | Tespit oranı | Konum bilinen | Sekme |
|---|---|---|---|---|---|---|---|---|
| **Final (geliştirme F1'ine göre seçilen)** | hibrit_lab, dairesellik 0.7 | 0.670 | 0.384 | **0.488** | 6.1 px | 0.463 | 0.665 | 25 |
| İlk (etiketsiz ölçütle seçilmişti) | and_lab, dairesellik 0.5 | 0.790 | 0.566 | 0.659 | 4.7 px | 0.607 | 0.745 | 20 |

Test iki kez çalıştı ve bunu açıkça belirtiyoruz:

- **İlk çalıştırma:** Etiketler hizasızken yöntem etiketsiz ölçütle (`and_lab`) seçilmiş ve test bir kez onunla çalıştırılmıştı (`results/test_ilk_and_lab_metrikler.md`).
- **Yeniden seçim:** Etiketler çapraz kontrolle düzeltildikten sonra yöntem ve parametreler **yalnızca geliştirme kümesinin F1'ine göre** yeniden seçildi ve test bu seçimle çalıştırıldı.
- **Seçim değiştirilmedi:** Final seçim, test sonucu daha kötü çıktığı hâlde değiştirilmedi. Yönerge, test sonucuna bakarak parametre değiştirmeyi yasaklıyor.

**Neden geliştirmede en iyi olan ayar testte daha kötü?**
- Test klibi "sürekli sekme ve yüksek hız" içeriyor; top 30 fps'de belirgin biçimde bulanık ve uzamış görünüyor.
- Geliştirmede yanlış adayları eleyen dairesellik ≥ 0.7 eşiği, testte bulanık topun kendisini de eliyor: duyarlılık 0.57'den 0.38'e düşüyor.
- Geliştirme klipleri (özellikle part1) daha yavaş ve top daha yuvarlak; seçilen eşik bu koşula fazla uymuş.
- Etiketli test verisi yalnızca 159 kare (tek klip); sonuçların belirsizliği yüksek.
- **Çıkarılan ders:** Dairesellik eşiği topun hızına göre uyarlanmalı. Örneğin takipçinin tahmini hızı yüksekken eşik gevşetilebilir. Ya da geliştirme kümesinde bulanık ve hızlı örnekler daha fazla olmalı.

Diğer çıktılar:
- `yorunge.png`: ralli yayları ve masanın iki yarısındaki sekmeler.
- `ara_ciktilar/pano.jpg`: birleşik maske neredeyse yalnızca topu bırakıyor.
- En uzun görünmeyen aralık: 8.4–10.0 sn, ralli arası.

### 5.2 Etiketli kısa klipler (örnek veri)

`results/ornek_klipler/` (yalnızca kliplerin kendisi işlendiğinde):

| Klip | F1 |
|---|---|
| part1 | 0.776 |
| part2 | 0.592 |
| part3 | 0.288 |
| part4 | 0.543 |

part1 klibinde "görünmüyor" etiketli 10 karenin 7'si doğru tanındı (görünmeyen kare doğruluğu 0.70).

### 5.3 Hız ve canlı gösterim

Tek başına çalıştırmada kare başına yaklaşık 10 ms, canlı modda 22 ms işlem süresi ölçüldü. İkisi de 30 fps'nin kare süresinden (33 ms) kısa. `py src/main.py --kume test --canli` komutu yörüngeyi gerçek zamanlı gösterir.

## 6. Hata analizi

| Örnek | Gözlem | Neden | Olası çözüm |
|---|---|---|---|
| Test: dairesellik 0.7 | Bulanık hızlı top elendi, duyarlılık 0.38. | Eşik yavaş geliştirme kliplerine göre seçildi. | Hıza göre uyarlanan dairesellik; bulanık örneklerle geliştirme. |
| Deney 5: karanlık ve gürültü | hibrit_lab hiç tespit yapamıyor. | Mutlak L ≥ 190 eşiği ve dar a/b toleransı. | Uyarlanır eşik; renkten önce blur; hareket yöntemine geri dönüş. |
| part3 klibi (F1 0.29) | Top sıkça kaçırılıyor. | Parlak cam kapı ve yansıma önünde topla arka plan arasında gri ton farkı düşük; kare farkı topu yakalamıyor. Lab kapsaması da en düşük (0.73). | Yerel kontrasta göre uyarlanan eşik. |
| Oyuncu bölgesi | Kıyafet ve el çevresinde kısa sahte izler. | Açık gri kıyafet hem hareketli hem beyazımsı. | Oyuncu bölgesini dışlayan ilgi bölgesi. |
| `test/part4_son/basarisiz_ornekler/` | Görünür top kaçırılıyor (yeşil = etiket, kırmızı = tahmin). | Raketle örtülme, bulanıklık. | Kısa boşluklar kestirimle doluyor; vuruş anını iki parabolle modellemek. |
| Deney 6: ilk etiketler | Topun 15–40 px yanında. | Tıklama hatası. | Çapraz kontrolle düzeltildi. |
| Sekme doğruluğu | Ölçülemedi. | Etiketlerde yalnızca 1 sekme var. | Sekmeleri `label_tool.py`'de sağ tıkla işaretlemek. |
| İz parçalanması | Testte 55 iz. | Her vuruşta yön değişimi ve kayıp. | Ralli boyunca izleri birleştirmek. |

## 7. Sonuç

Üç üyenin modülleri tek akışta birleşti: Ensar'ın merkezli üç kare farkı, Yavuz'un Lab renk maskesi ve hibrit birleştirmesi, Bilal'in kontur, takip ve ileri hedefleri. Bu zincir 4 parça videonun tamamında topun yörüngesini çıkardı, görünmeyen kareleri zaman aralığı olarak raporladı ve sekme adaylarını işaretledi.

- **Geliştirme:** Çapraz kontrolle düzeltilmiş etiketlerle F1 0.590.
- **Test:** F1 0.488. Geliştirmeye göre seçilen sıkı dairesellik eşiği, testteki bulanık hızlı topu kaçırdı. Daha önce etiketsiz ölçütle seçilmiş ayar testte 0.659 vermişti; ama test sonucuna göre geri dönülmedi.
- **Başarısızlıklar ve dersler:**
  - sabit renk eşiğinin karanlıkta ve gürültüde tamamen çökmesi,
  - tek bir dairesellik eşiğinin farklı hızlara genellenmemesi,
  - etiketlerin çapraz kontrol olmadan güvenilmez çıkması,
  - "tespit oranı" gibi etiketsiz ölçülerin yanıltıcı olabilmesi.

## 8. Ekip ve katkılar

| Üye | GitHub | Rol | Katkı |
|---|---|---|---|
| **Eyüp Ensar ATLI** (1. üye) | eyupensar101 | Hareket analizi ve ön işleme | `src/motion_mask.py` `MotionMaskExtractor`: gri ton + blur, iki kare / üç kare / sabit arka plan farkı, eşikleme, morfoloji; `and_mode` seçeneği (`bitwise` / `min`) ve karşılaştırması. İlk sürüm `src/motion_maskilk.py` ve `results/motion_balanced/`. İlk karşılaştırma deneyi (birleşik video; 4 videoya uyarlanmış hâli Deney 1). Yavuz'un etiketlerinin çapraz kontrolü (Bilal ile birlikte, 679 kare). Literatür: Li vd. (2012), Tamaki ve Saito (2013), Hung (2018). Yavuz'un PR'ının incelemesi. |
| **Yavuz Selim GÜZEL** (2. üye) | yselimguzel | Renk segmentasyonu, veri ve etiketleme | `src/color_mask.py`: HSV/Lab dönüşümü, top eşikleri, `combine_masks` (and / hibrit), karşılaştırma paneli ve eşik ayar aracı. `src/clip_selector.py`, `src/label_tool.py`. 4 klibin kesilmesi ve 679 karenin etiketlenmesi. HSV ve Lab görsel karşılaştırması ve değerlendirmesi (`results/deney2_renk_uzayi/`). Literatür: Sural vd. (2002), Zhang vd. (2010). Bilal'in PR'ının incelemesi. |
| **Bilal Eren GÜÇLÜ** (3. üye) | Tonylaaaa | Kontur analizi, takip ve ileri hedefler | `src/tracker.py` (kontur filtreleri, takip, görünmeyen kareler, kestirim, sekme), `src/main.py` (ortak akış, canlı gösterim), `src/degerlendir.py`, `src/capraz_kontrol.py`, `src/deneyler.py` (Deney 1 uyarlaması, Deney 2–6, test). Etiketlerin çapraz kontrolü (Ensar ile birlikte). 4 video uyarlaması, README, Rapor, Literatür (6 kaynak). Repo kurulumu, Ensar'ın PR'larının incelemesi. |

### 8.1 GitHub süreci

Her üye kendi kısmını kendi dalından PR ile gönderdi; her PR'ı başka bir üye inceledi.

| PR | Dal | Üye | İnceleyen | Sonuç |
|---|---|---|---|---|
| [#1](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/1) | `feature/motion-mask` | Ensar | Bilal | birleştirildi; inceleme yorumu birleştirmeden sonra eklendi |
| [#2](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/2) | `feature/motion-mask` | Ensar | Bilal | onaylandı, birleştirildi |
| [#3](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/3) | `feature/color-mask` | Yavuz | Ensar | onaylandı, birleştirildi |
| [#4](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/4) | `feature/contour-tracking` | Bilal | Yavuz | onaylandı, birleştirildi |
| [#5](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/5) | `Tonylaaaa-patch-1` | Bilal | Ensar | README'ye öğrenci numaraları eklendi; onaylandı, birleştirildi |
| [#6](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/6) | `docs/belgeler-son-hal` | Bilal | Ensar | YapayZeka.md'de üç üyenin kayıtları birleştirildi; Literatür, Rapor ve README son hâline getirildi; onaylandı, birleştirildi |
| [#7](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/7) | `Tonylaaaa-patch-2` | Bilal | Ensar | YapayZeka.md'de Ensar'ın (Oturum 2) ve Yavuz'un (Oturum 4) eksik bölümleri dolduruldu; onaylandı, birleştirildi |
| [#8](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/8) | `Tonylaaaa-patch-3` | Bilal | Ensar | Literatur.md'de Yavuz'un kaynaklarının okuma durumu güncellendi; onaylandı, birleştirildi |

- Süreç sırasında main'e PR açılmadan doğrudan değişiklik yapıldı: `src/`, `data/` ve Deney 1 klasörleri silindi, `color_mask.py` kök dizine yüklendi. Silinenler PR #2 ve PR #4 ile geri geldi; kökteki dosya kaldırıldı.
- Bunun tekrarlanmaması için main dalına koruma kuralı eklendi: değişiklik yalnızca PR ile ve en az bir onayla birleşebilir, main silinemez ve üzerine zorla yazılamaz.
- PR #3'teki iki commit (`clip_selector.py`, `label_tool.py`, klipler ve etiketler) Bilal'in hesabıyla eklendi; dosyaların içeriği Yavuz'undur.
- Kod PR'ları (#1–#4) üye sırasıyla birleştirildi: Ensar → Yavuz → Bilal. Belge PR'ları (#5–#8) kod birleştikten sonra açıldı ve her biri başka bir üyenin onayıyla birleşti.
- PR #7 ve #8'deki öğrenci cevapları Ensar ve Yavuz'a aittir; dosyaya Bilal'in hesabıyla işlendi.
- PR #2 incelemesinde istenen düzeltmeler (`and_mode`'un ana hatta bağlanması, eski yorumun güncellenmesi, `motion_maskilk.py`'nin kaldırılması) birleştirmeden önce yapılmadı; açık iş olarak kaldı.

Yapay zekâ kullanımı: `YapayZeka.md`. Kaynaklar: `Literatur.md`.
