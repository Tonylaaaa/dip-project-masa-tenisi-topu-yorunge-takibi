# Masa Tenisi Topunun Yörüngesini Çıkarma

Digital Image Processing dönem projesi, Konu 10: Masa Tenisi Topu Yörünge Takibi.

Bu repo Bilal Eren GÜÇLÜ, Eyüp Ensar ATLI ve Yavuz Selim GÜZEL'in proje reposudur.
Öğrenci Numaraları:
Bilal Eren GÜÇLÜ - 251451013
Eyüp Ensar ATLI - 221451029
Yavuz Selim GÜZEL - 200312020

Sabit telefon kamerasıyla yandan çekilmiş masa tenisi videolarında topu bulur, kareler arasında takip eder, hareket yolunu görüntü üzerine çizer ve topun görünmediği kareleri belirtir. İleri hedefler: hızlı hareket bulanıklığı ve kısa süreli örtülme sonrasında takibi sürdürmek, düşey yön değişiminden masa üzerinde sekme adayları çıkarmak.

Yalnızca klasik görüntü işleme kullanılır: kare farkı, renk eşikleme, morfoloji, kontur analizi ve geometrik kurallar. Derin öğrenme, hazır model veya öğrenen sınıflandırıcı kullanılmaz.

## Ekip

| Üye | GitHub | Görev | Dosyalar |
|---|---|---|---|
| Eyüp Ensar ATLI | eyupensar101 | 1. üye: hareket analizi ve ön işleme | `src/motion_mask.py` (ilk sürüm: `src/motion_maskilk.py`) |
| Yavuz Selim GÜZEL | yselimguzel | 2. üye: renk segmentasyonu ve maske birleştirme, veri ve etiketleme | `src/color_mask.py`, `src/clip_selector.py`, `src/label_tool.py` |
| Bilal Eren GÜÇLÜ | Tonylaaaa | 3. üye: kontur analizi, takip ve ileri hedefler | `src/tracker.py`, `src/main.py`, `src/degerlendir.py`, `src/capraz_kontrol.py`, `src/deneyler.py` |

Kodun içinde her bölüm `[ÜYE 1 - ENSAR]`, `[ÜYE 2 - YAVUZ]`, `[ÜYE 3 - BİLAL]` başlıklarıyla işaretlidir. Önemli fonksiyonların amacı ve parametreleri kod içinde ayrıntılı açıklanmıştır.

## Yöntem özeti

1. **Hareket (Ensar):** gri ton + 5×5 Gaussian blur → merkezli üç kare farkı `|I(t+1)−I(t)| AND |I(t)−I(t−1)|` → eşik 20 → kapama 11×11.
2. **Renk (Yavuz):** BGR → Lab, beyaz top için L ≥ 190 ve a, b ∈ [118, 138]; açma 3 + kapama 5. HSV ile karşılaştırılmıştır.
3. **Birleştirme (Yavuz'un hibrit kuralı):** hareket maskesi 7×7 genişletilip renk maskesiyle kesiştirilir. Kesişim 12 pikselden azsa, son bilinen top merkezinin 90 px çevresindeki renk maskesi kullanılır.
4. **Kontur analizi (Bilal):** alan 40–1200 px², dairesellik `4πA/P² ≥ 0.7`, en-boy ≥ 0.35, uzunluk ≤ 60 px.
5. **Takip (Bilal):** sabit hız modeliyle tahmin, kapı içinde en yakın aday. Bir iz ≥ 4 isabet ve ≥ 25 px hareketle "top" sayılır.
6. **Görünmeyen kareler ve ileri hedefler (Bilal):**
   - ≤ 8 karelik boşlukta konum kestirilir: x doğrusal, y parabolik model.
   - Kalan kareler `gorunmuyor` olarak işaretlenir.
   - Sekme: düşey yön aşağıdan yukarıya dönerken x yönü aynı kalıyorsa ve nokta masa bandındaysa sekme sayılır.

Seçilen yöntem **`hibrit_lab`**, dairesellik ≥ 0.7. Seçim, çapraz kontrolle düzeltilmiş etiketlerle geliştirme kümesindeki F1'e göre yapıldı (Rapor.md, Deney 3 ve 4).

## Kurulum

Python 3.10 veya üzeri gerekir (geliştirme Python 3.14, Windows 11 ile yapıldı).

```powershell
py -m pip install -r requirements.txt
```

macOS ve Linux'ta `py` yerine `python3` yazın.

## Örnek çalıştırma

Repo ile gelen etiketli kısa klip, video indirmeden çalışır:

```powershell
py src/main.py --video v2_01_part1_yavas_4s_10s --sonuc results/ornek --video-yaz
```

Bütün videolar için (önce `data/README.md`'deki bağlantıdan indirilip `data/videolar/` içine konmalı):

```powershell
py src/main.py
```

Test videosunda gerçek zamanlı yörünge (BOŞLUK = duraklat, Q = çık):

```powershell
py src/main.py --kume test --canli
```

Bütün deneyleri yeniden üretmek için (yaklaşık 20 dakika):

```powershell
py src/deneyler.py hepsi
```

Diğer seçenekler: `--kume gelistirme|test|hepsi`, `--yontem hareket|renk_hsv|renk_lab|and_lab|hibrit_hsv|hibrit_lab`, `--isik 0.5`, `--gurultu 15`, `--max-kare N`.

### Yardımcı araçlar

| Ne yapar | Komut |
|---|---|
| Yavuz: HSV / Lab / hibrit karşılaştırma ve eşik ayarı | `py src/color_mask.py --video data/raw/v2_01_part1_yavas_4s_10s.mp4` |
| Yavuz: uzun videodan klip kesme | `py src/clip_selector.py --video part1_yavas` |
| Yavuz: kare kare etiketleme | `py src/label_tool.py --video v2_01_part1_yavas_4s_10s` |
| Bilal: başka bir üyenin etiketlerini çapraz kontrol | `py src/capraz_kontrol.py --klip v2_01_part1_yavas_4s_10s --kontrol-eden <ad>` |

## Veri erişimi

- **4 parça video** (1280×720, 30 fps):
  - geliştirme: `part1_yavas`, `part2_hizli`, `part3_hizli`
  - test: `part4_son`
  - İndirme: [GitHub Release `veri-v1`](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/tag/veri-v1). Videolar `data/videolar/` içine konur. Tek komutla indirmek için `data/README.md`'ye bakın.
- **Etiketli klipler:** 4 kısa klip ve kare kare etiketleri repoda, `data/raw/` ve `data/labels/` içinde.

Ayrıntılar `data/README.md` dosyasındadır.

## Örnek çıktı

| Çıktı | Yer |
|---|---|
| Test videosunun yörünge görseli (renk zamanla maviden kırmızıya, beyaz daire = sekme) | `results/test/part4_son/yorunge.png` |
| Ara işlem adımları (orijinal → maskeler → adaylar) | `results/test/part4_son/ara_ciktilar/pano.jpg` |
| Kare bazında sonuç (kare, zaman, durum, x, y) | `results/test/part4_son/yorunge.csv` |
| Görünmeyen zaman aralıkları ve özet | `results/test/part4_son/ozet.json` |
| Başarısız örnekler | `results/test/part4_son/basarisiz_ornekler/` |
| Ölçüm tabloları | `results/deney*/`, `results/test/metrikler.md` |
| Ensar: hareket maskesi ilk sürüm görselleri ve `bitwise` / `min` karşılaştırması | `results/motion_balanced/`, `results/and_mode_deneyi/` |
| Yavuz: HSV / Lab / hibrit görsel karşılaştırması ve değerlendirmesi | `results/deney2_renk_uzayi/` |

**Sonuçlar** (etiketli karelerde, tahmin ≤ 15 px ise doğru):

| Küme | Kesinlik | Duyarlılık | F1 | Medyan hata |
|---|---|---|---|---|
| Geliştirme (520 kare) | 0.740 | 0.490 | **0.590** | — |
| Test, part4 (159 kare) | 0.670 | 0.384 | **0.488** | 6.1 px |

Test videosunun tamamında karelerin %46'sında top tespit edildi. Kestirimle birlikte konumu bilinen kare oranı %67; 25 sekme adayı işaretlendi. Kare başına yaklaşık 10 ms işlem süresi (gerçek zamandan hızlı).

Test sonucunun geliştirmeden düşük olmasının nedeni ve testin iki kez çalıştırılması Rapor.md 5.1'de açıklanmıştır.

![Test yörüngesi](results/test/part4_son/yorunge.png)

## Bilinen sınırlamalar

- **Işık ve gürültü:** Sabit renk eşiği nedeniyle seçilen yöntem karanlıkta (parlaklık ×0.5) ve Gauss gürültüsünde (σ = 15) topu hiç bulamıyor. Yalnızca hareket yöntemi bu koşullarda çalışıyor (Rapor.md, Deney 5).
- **Bulanık top:** Geliştirmede seçilen dairesellik ≥ 0.7 eşiği, testteki hızlı ve bulanık topu kaçırıyor (test duyarlılığı 0.38).
- **Etiketler:** Etiketler yalnızca 4 kısa klipte (679 kare) var. İlk etiketler hizasızdı ve çapraz kontrolde düzeltildi. Sekme yalnızca 1 karede işaretli, bu yüzden sekme doğruluğu ölçülemiyor.
- **Oyuncu bölgesi:** Oyuncunun açık renkli kıyafeti ve eli çevresinde kısa sahte izler oluşuyor.
- **Hız:** 30 fps çekim nedeniyle hızlı vuruşta top bulanıklaşıyor; raketle örtülmede birkaç kare kayboluyor.
- **Kamera:** El kamerası hareketi kare farkını bozuyor (part3).
- **Metrikler:** "Tespit oranı" etiketsiz bir ölçüdür; topun kadrajda olmadığı kareleri de paydada sayar.

## Geliştirme süreci

Her üye kendi kısmını kendi dalından pull request ile gönderdi; her PR'ı başka bir üye inceledi. main dalı korumalıdır: değişiklik yalnızca PR ile ve en az bir onayla birleşir.

| PR | Üye | İnceleyen |
|---|---|---|
| [#1](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/1), [#2](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/2) — hareket maskesi | Ensar | Bilal |
| [#3](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/3) — renk segmentasyonu, klipler, etiketler | Yavuz | Ensar |
| [#4](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/4) — kontur, takip, değerlendirme, deneyler, rapor | Bilal | Yavuz |

Ayrıntılar Rapor.md 8.1'dedir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `Rapor.md` | Problem, yöntem, deneyler, sonuçlar, hata analizi, ekip katkıları ve GitHub süreci |
| `Literatur.md` | 10 kaynak, hangi üyenin incelediği ve projede nasıl kullanıldığı |
| `YapayZeka.md` | Üç üyenin yapay zekâ oturum kayıtları (9 oturum) |
| `data/README.md` | Videolar, klipler, etiketler ve indirme bağlantıları |
