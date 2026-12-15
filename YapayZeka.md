# Yapay Zekâ Kullanım Kaydı

Bu dosyadaki oturum kayıtları yapay zekâ yardımıyla hazırlanır. Her kayıt, yalnızca belirtilen oturumun erişilebilir bağlamını kapsar. Öğrenciler kayıtları kontrol etmekten, kaynakları doğrulamaktan ve teslim edilen çalışmanın tamamını açıklayabilmekten sorumludur.

Üç üyenin kayıtları bu dosyada birleştirilmiştir. Numaralar üye sırasıyla devam eder: önce 1. üye (Ensar), sonra 2. üye (Yavuz), sonra 3. üye (Bilal).

| Oturum | Tarih | Üye | Araç | Konu |
|---|---|---|---|---|
| 1 | 5.12.2026 | Ensar | Gemini | Hareket maskesi sonuçları, eşik ve morfoloji ayarı |
| 2 | 9.12.2026 | Ensar | Claude | Kod incelemesi, `and_mode`, literatür, Git adımları |
| 3 | 15.12.2026 | Ensar | Claude Opus 5.5 | `motion_mask.py` ve deney çıktılarının repoya yüklenmesi |
| 4 | 11.12.2026 veya sonrası | Yavuz | Gemini | Renk segmentasyonu, klip kesme, HSV/Lab karşılaştırması |
| 5 | 09.12.2026 | Bilal | Claude Opus 5.5 | Kontur analizi ve takip |
| 6 | 10.12.2026 | Bilal | Claude Opus 5.5 | 4 parça video, deneyler, etiketleme aracı |
| 7 | 12.12.2026 | Bilal | Claude Opus 5.5 | Yavuz'un modülüne dönüş, etiket tutarlılığı |
| 8 | 14.12.2026 | Bilal | Claude Opus 5.5 | Düzeltilmiş etiketlerle yöntem ve parametre seçimi |
| 9 | 15.12.2026 | Bilal | Claude Opus 5.5 | GitHub reposunun kurulumu |

> Not: Oturum 6'da 2. üyenin ayrıldığı varsayılarak yazılan renk modülü, Oturum 7'de kaldırılmış ve yerine Yavuz'un kendi modülü konmuştur (ayrıntı Oturum 7'de).

---

## Oturum 1 — 1. üye (Ensar), 5.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Eyüp Ensar ATLI (GitHub: eyupensar101)
- Kullanılan araç ve biliniyorsa model: Gemini Hydrogen Medium
- Çalışmanın amacı: `src/motion_mask.py` hareket maskesi modülünün sonuçlarını değerlendirmek, eşik ve morfoloji parametrelerini ayarlamak, Rapor.md / YapayZeka.md payını öğrenmek.
- İlgili uygulama commit'i veya pull request: yapılmadı
- Kaynak ve kapsam notu: Bu kayıt, Gemini sohbetinin dışa aktarılmış metninden ("Masa Tenisi Yörünge Projesi.docx") derlenmiştir. Dışa aktarılan metin "sonuçlar bunlar" mesajıyla başlar; sohbetin önceki bölümü (ilk kod, görev tablosu, literatür) metinde yoktur ve yalnızca sohbetin kendi özet mesajında geçtiği için **doğrulanamadı**.

### Yapay zekâ katkısı

| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| `--thresh 25` ve `--thresh 20` çıktılarının karşılaştırılması, aday sayısı tablosu | sonuç yorumlama | `results/motion_thresh20/` | öneri; öğrenci çalıştırdı, Gemini çalıştırmadı |
| Eleştirel değerlendirme: küçük top maskesi, sabit kamera ihlali, 1 karelik gecikme, gerçek metrik eksikliği | sonuç yorumlama | `motion_mask.py` | öneri |
| `open_ksize=1`, `close_ksize=11` önerisi (top maskesi erimesin diye) | yöntem önerisi, kod üretimi | `MotionMaskExtractor.__init__`, `apply_morphology` | kodu verildi, dosyaya uygulandı, öğrenci çalıştırdı (`results/motion_improved/`). Gürültü arttı (aday 8–43); nihai ayar olmadı |
| Merkezli (gecikmesiz) üç kare farkı | kod üretimi | `extract_zero_lag_three_frame` | dosyaya uygulandı; bu oturumda **test edilmedi** |
| Denge ayarı `thresh=22, blur=5, open=3, close=9` | yöntem önerisi, sonuç yorumlama | `results/motion_balanced/` | öneri; öğrenci çalıştırdı. Dosyadaki varsayılanlara işlenmedi |
| Rapor.md / Literatur.md / YapayZeka.md payının açıklanması, paylaşım için ZIP talimatı | dokümantasyon | — | öneri |

### Yöntem ve ders kapsamına uygunluk
- Gri ton + Gaussian blur, iki kare / üç kare / sabit arka plan farkı, eşikleme, morfolojik açma ve kapama: hepsi klasik görüntü işleme yöntemleridir.
- Hareket maskesi ile HSV renk maskesinin birleştirilmesi önerildi; 2. üyenin modülüne bağlı olduğu için bu oturumda yapılmadı.
- Dersin sınırıyla çelişen bir öneri (derin öğrenme, hazır model, OCR, öğrenilmiş sınıflandırıcı) metinde görülmedi.

### Literatür taramasına yapay zekâ katkısı
Dışa aktarılan metinde literatür çalışması yoktur. Sohbetin özet mesajı Li ve ark. (2012) ile Tamaki ve Saito (2013) makalelerinin incelendiğini söyler; bu bilgi **doğrulanamadı**.

### Doğrulama ve açık sorunlar
- Gemini hiçbir kodu çalıştırmadı; yorumları öğrencinin gönderdiği görsellere dayanıyor.
- "Top dolgun ve yuvarlak", "HSV maskesi bu gürültüyü eleyecek", "motion_balanced üretime hazır" ifadeleri **doğrulanmadı**. Aday sayısı topun bulunduğunu göstermez; Precision / Recall / F1 ölçülmedi.
- Kare 120 için "AND işlemi top alanını daraltıyor" yorumu test edilmedi.
- `static_bg` hatasının nedeni (kamera kayması) bir yorumdur; sabit, tek parça videoda sınanmadı.
- Parametreler geliştirme videosunda seçildi; test verisinde denenmedi.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
open ve close değerlerini değiştirerek ayarlarını denedim.Top daha olgun çıktı fakat aday sayısı arttı. Bu istenmeyen bir durum olduğu için kendim deneme yanılma yaparak yapay zekanın verdiği değerleri değiştirdim.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
verilen sayısal değerleri kontrol ettim ve değiştirdim 
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
Hepsini okudum ve doğruladım ingilizce kaynaklı olduğu için türkçe çevirisi için yapay zeka kullandım.
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
Bazı verdiği kaynaklar açılmıyordu (halüsinasyon) bu durumda ona göre önlemler alarak kaynak düzeltmesi yaptım
- Bu oturumda ne öğrendik?
Morfolojik açmanın küçük nesneleri silebildiğini, kapamanın ise parçalanmış top piksellerini birleştirdiğini gördük. Eşiği düşürmek duyarlılığı artırıyor ama gürültüyü de artırıyor. Parametre seçmenin bu konuda önemli olduğunu ve ikisi arasında bir denge kurulması gerektiğini öğrendim.
- Kaydı kontrol eden öğrenciler: Eyüp Ensar ATLI

---

## Oturum 2 — 1. üye (Ensar), 9.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Eyüp Ensar ATLI (GitHub: eyupensar101)
- Kullanılan araç ve biliniyorsa model: Claude (Anthropic); model sürümü öğrenci tarafından doldurulacak
- Çalışmanın amacı: Yönergeden 1. üyenin payını çıkarmak, literatür taraması, `motion_mask.py` kod incelemesi, Git/GitHub adımları, YapayZeka.md taslağı.
- İlgili uygulama commit'i veya pull request: yapılmadı
- Kaynak ve kapsam notu: Bu kayıt, o oturumun sonunda hazırlanan "Claude_Oturum_Ozeti.docx" özetinden ve o oturumda üretilen `YapayZeka_eklenecek_oturumlar.md` taslağından derlenmiştir. Özet birebir sohbet kaydı değildir.

### Yapay zekâ katkısı

| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Yönerge PDF'inden 1. üyenin teslimlerinin çıkarılması | dokümantasyon | — | öneri |
| Gemini sohbetinin okunması, aday sayısı tablolarının görsellerle karşılaştırılması | sonuç yorumlama | `results/motion_balanced/` | gözle karşılaştırıldı (OCR yok), tutarlı bulundu |
| Kod incelemesi: varsayılanlar (20/5/1/11) ile seçilen denge ayarının (22/5/3/9) farklı olması; `two_frame` ve `static_bg` için `open=3`'ün sabit yazılması; `extract_zero_lag_three_frame()`'in deneylerde çağrılmaması | hata ayıklama | `motion_mask.py` | gözlem |
| `bitwise_and` bulgusu: gri değerlere bit bazında uygulandığı için "iki fark da eşiğin üstünde" koşuluyla aynı değil (ör. 64 AND 63 = 0) | hata ayıklama, kavram açıklama | `_compute_raw_diff` | açıklandı, yorum olarak koda eklendi |
| Yorum ve docstring'lerin deney sonuçlarıyla uyumlu hâle getirilmesi (çalışan kod aynı) | dokümantasyon | `motion_mask.py`, `motion_mask_adim1.py` | dosyaya uygulandı |
| İsteğe bağlı `and_mode` (`'bitwise'` varsayılan, `'min'` seçenek) | kod üretimi | `_combine_diffs`, `__init__` | dosyaya uygulandı; varsayılan davranışın değişmediği sentetik karelerde test edildi |
| `bitwise` ve `min` karşılaştırması (part1–part3, tüm kareler) | test hazırlama | `results/and_mode_deneyi/video_test_and_mode.csv` | test edildi (bkz. aşağı) |
| 408 satırlık ilk sürümün ve `motion_balanced` çıktılarının yeniden üretilmesi | test hazırlama | `motion_maskilk.py`, `results/motion_balanced/` | test edildi; maske panelleri piksel piksel aynı |
| Git kurulumu, klonlama, dal, commit, push, PR adımları | kavram açıklama | — | öneri; yüklemeler öğrenci tarafından yapıldı |

### Yöntem ve ders kapsamına uygunluk
- Üç kare farkında iki fark görüntüsünü birleştirmek için `cv2.min` önerildi: eşiklemeden sonra mantıksal VE ile birebir aynı sonuç verir. Klasik bir piksel işlemidir.
- Dersin sınırıyla çelişen öneri yok.

### Literatür taramasına yapay zekâ katkısı

| Kaynak veya arama konusu | Yapay zekânın yaptığı işlem | Erişim ve doğrulama durumu | Literatur.md dosyasına katkı |
|---|---|---|---|
| Li ve ark., "Ping-Pong Robotics with High-Speed Vision System", ICARCV 2012, DOI 10.1109/ICARCV.2012.6485142 | yöntem ve sonuç özetleme | tam metin okundu (öğrencinin yüklediği PDF); DOI PDF'teki künyeden alındı, bağlantı açılarak doğrulanmadı | taslak hazırlandı 
| Tamaki ve Saito, "Reconstruction of 3D Trajectories for Performance Analysis in Table Tennis", CVPRW 2013, DOI 10.1109/CVPRW.2013.148 | yöntem ve sonuç özetleme | tam metin okundu (yüklenen PDF); DOI bağlantı açılarak doğrulanmadı | taslak hazırlandı |
| Hung (2018) | yöntem ve sonuç özetleme | özete göre yüklenen PDF okundu; tam künye bu kayıtta yok, öğrenci tarafından Literatur.md'den doldurulacak | taslak hazırlandı |
| Simsek ve Özyer (2021) | kaynak dışı bırakıldı | bağlantı açılamadı, okunmadı | eklenmedi |
| Zhang ve ark. (2010), Fei ve ark. (2006) | yalnızca kaynakçada geçtiği için not edildi | yalnızca önerildi, okunmadı | önerildi |

### Doğrulama ve açık sorunlar
- `bitwise` ve `min` karşılaştırması (three_frame, eşik 20, blur 5, açma 1, kapama 11):

| Video | Mod | Ort. beyaz piksel | Ort. bileşen | ms/kare |
|---|---|---|---|---|
| part1_yavas | bitwise | 5523 | 77,1 | 3,69 |
| part1_yavas | min | 7585 | 50,0 | 3,43 |
| part2_hizli | bitwise | 10046 | 91,6 | 3,69 |
| part2_hizli | min | 13391 | 54,3 | 3,38 |
| part3_hizli | bitwise | 5174 | 32,5 | 3,86 |
| part3_hizli | min | 6684 | 19,2 | 3,57 |

- `min` maskesi `bitwise` maskesinin tamamını kapsıyor; beyaz piksel yaklaşık %29–37 artıyor, bileşen sayısı yaklaşık %35–41 azalıyor.
- **Doğrulanmadı:** `min` modunun topu daha iyi yakaladığı (gerçek top konumu etiketiyle ölçülmedi), `static_bg` başarısızlığının nedeni, parametrelerin test kümesindeki davranışı. Test videosu part4 bilerek kullanılmadı.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
and_mode eklenirken varsayılanı bitwise olarak bıraktık. Böylece önceki deneylerin sonuçları değişmedi. min modunu varsayılan yapmadık, çünkü topu daha iyi yakaladığı etiketle ölçülmedi.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
bitwise_and ile ilgili örneği (64 AND 63 = 0) kendimiz kontrol ettik. CSV'deki değerleri okuyup min'in daha az parçalı maske verdiğini gördük.
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
[Örnek: "Li (2012), Tamaki ve Saito (2013) ve Hung (2018) PDF'lerini açtık; künyeleri ve DOI bağlantılarını kontrol ettik.
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
Semyiz Özer kaynak dışı bırakılmasının nedeni kendisi özetini çıkarsada linkin error vermesi sonucu direkt makale üzerinden bilgiyi teyit edemedim. Bu nedenle dışarıda bırakıldı
- Bu oturumda ne öğrendik?
cv2.bitwise_and'in gri değerlere bit bazında uygulandığını ve mantıksal VE ile aynı şey olmadığını öğrendik. İki maskenin ortak kısmını almak için eşiklemeden önce cv2.min kullanmanın doğru yol olduğunu gördük. Git'te dal açma, commit ve PR adımlarını da öğrendik.
- Kaydı kontrol eden öğrenciler: Eyüp Ensar ATLI

---

## Oturum 3 — 1. üye (Ensar), 15.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Eyüp Ensar ATLI (GitHub: eyupensar101)
- Kullanılan araç ve biliniyorsa model: Claude (Anthropic), Claude Opus 5.5
- Çalışmanın amacı: İlk sürümü ve geliştirilmiş `motion_mask.py`'yi deney çıktılarıyla birlikte sırayla repoya yüklemek; YapayZeka.md'yi hazırlamak.
- İlgili uygulama commit'i veya pull request: https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/2#issue-7034970801

### Yapay zekâ katkısı

| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| `src` ve `results` klasörlerini repoya kopyalama ve commit/push komutları (cmd ve PowerShell farkı, birleşen satır hatası) | kavram açıklama, hata ayıklama | — | öneri; komutları öğrenci çalıştırdı |
| `motion_mask.py` (403 satır) ve `video_test_and_mode.csv` dosyalarının repo klasörüne yerleştirilmesi | dokümantasyon | `src/motion_mask.py`, `results/and_mode_deneyi/` | dosyaya uygulandı; commit ve push öğrenci tarafından |
| Kod ile CSV arasındaki tutarsızlıklar: 127. ve 251. satır `min` için "henüz denenmedi" diyor ama CSV bu denemedir; 397. satırda `CenteredMotionMask` doğrudan `bitwise_and` kullandığı için `and_mode` ana hatta etkisiz | hata ayıklama | `motion_mask.py` | öneri; dosyaya uygulanmadı |
| Yönergeye göre Literatur.md'nin repo kökünde olması gerektiğinin belirtilmesi | dokümantasyon | `Literatur.md` | öneri |
| Önceki oturum belgelerinden YapayZeka.md derlenmesi | dokümantasyon | `YapayZeka.md` | dosyaya uygulandı |

### Yöntem ve ders kapsamına uygunluk
- Bu oturumda yeni görüntü işleme yöntemi eklenmedi, kod çalıştırılmadı. Dersin sınırıyla çelişen öneri yok.

### Literatür taramasına yapay zekâ katkısı
Önceki oturumlarda yeteri kadar yapıldığı için literatür taraması yapılmadı.

### Doğrulama ve açık sorunlar
- Hiçbir kod veya test çalıştırılmadı; CSV değerleri öğrencinin gönderdiği dosyadan alındı.
- Oturum 1 ve 2'deki bilgiler öğrencinin verdiği belgelerden aktarıldı; Claude bu oturumlarda yapılan testleri yeniden çalıştırmadı.
- `motion_mask.py` içindeki yorum tutarsızlıkları ve 397. satır henüz düzeltilmedi.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
Claude un yaptığı önerilere göre hareket etmeden verilen kurallar doğrultusunda hareket edilerek repo düzeni yapıldı.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
Genel kontroller yapıldı ve ortak birleşim sonucu bir problem olmadığı için değiştirmeye gerek olmadığına karar verildi
- Bu oturumda ne öğrendik?
Literatürdeki çalışmaların da topu hareket, renk ve şekil sırasıyla bulduğunu gördük; ana hattımız doğru yönde. Tamaki ve Saito'nun komşu karede devamı olmayan adayı eleme kuralını ve düşey yön değişiminden sekme bulma yöntemini kendi projemize uygulayabileceğimizi öğrendik.
- Kaydı kontrol eden öğrenciler: Eyüp Ensar ATLI

---

## Oturum 4 — 2. üye (Yavuz), Gemini sohbeti

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Yavuz Selim GÜZEL (GitHub: yselimguzel)
- Kullanılan araç ve biliniyorsa model: Google Gemini (model sürümü dışa aktarılan metinde yok)
- Çalışmanın amacı: 2. üye görev tanımının açıklanması, uzun videolardan kısa klip kesme, HSV eşik ayarı, HSV / Lab / hibrit karşılaştırma görsellerinin yorumlanması, `color_mask.py`'nin gözden geçirilmesi, doküman şablonları ve savunmada sorulabilecek sorular.
- Tarih: Dışa aktarılan metinde tarih yok. Sohbette paylaşılan görev dağılımı görseli 11.12.2026 tarihli; oturum bu tarihte veya sonrasında yapıldı.
- İlgili uygulama commit'i veya pull request: [PR #3](https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/pull/3) (`feature/color-mask`)
- Kaynak ve kapsam notu: Bu kayıt, Gemini sohbetinin dışa aktarılmış metninden ("proje 2 çıktı.docx") ve Yavuz'un kendi yazdığı kayıttan (repo geçmişinde `65a9c91`) derlenmiştir. Sohbette paylaşılan görsellerin kendisi metinde yoktur, yalnızca dosya adları geçer.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Görev tablosundaki 2. üye maddelerinin açıklanması (HSV/Lab, renk eşikleme, `bitwise_and`, hibrit kural, veri ayrımı, PR süreci) | kavram açıklama | — | öneri |
| Uzun videodan 5 sn'lik klip kesen betik (`extract_clips.py`) | kod üretimi | — | repoda bu adla yok. Klipler `src/clip_selector.py` ile kesildi; iki betik arasındaki ilişki kayıtta belirtilmemiş |
| Video adlarına göre kaydırma çubuklu HSV ayar aracı (`tune_hsv.py`, turuncu top varsayılanları) | kod üretimi | — | repoda bu adla yok. Eşikler `color_mask.py: run_demo` kaydırma çubuklarıyla, beyaz top için ayarlandı |
| 10 adet 2×2 karşılaştırma görselinin (orijinal, HSV, Lab, hibrit) yorumlanması | sonuç yorumlama | `results/deney2_renk_uzayi/` | öneri. Hibrit maskenin sabit beyaz nesneleri elediği, hızlı karelerde topun zayıfladığı gözlemi Yavuz'un `sonuc.md` dosyasına yansıdı |
| `color_mask.py` için revize sürüm önerisi: HSV ve Lab kesişimi (`both`), alan filtresi 12–900 px, renk alanına dayalı yedek kural, kare başına ölçüm CSV'si | kod üretimi | `color_mask.py` | **repodaki sürüme alınmadı.** Repodaki `color_mask.py` farklıdır: Lab eşiği L ≥ 190 ve a, b ∈ [118, 138] (öneride L ≥ 175, b ≤ 145), HSV S ≤ 55 (öneride 65), yedek kural son bilinen merkezin 90 px çevresiyle sınırlı (öneride sınırsız) |
| `data/README.md`, Rapor, Literatür ve YapayZeka için doldurulacak şablonlar | dokümantasyon | — | öneri. Repodaki belgelerde kullanılmadı (veri ayrımı repoda video düzeyinde %80 / %20) |
| Hocanın sorabileceği sorular ve diğer üyelerle arayüz soruları | kavram açıklama | — | öneri |

### Yöntem ve ders kapsamına uygunluk
- Önerilen yöntemlerin tamamı klasiktir: renk uzayı dönüşümü, `cv2.inRange` ile eşikleme, morfolojik açma ve kapama, genişletme, bağlı bileşen alanı, `bitwise_and`.
- Dersin sınırıyla çelişen öneri (derin öğrenme, hazır model, öğrenen sınıflandırıcı) metinde görülmedi.

### Literatür taramasına yapay zekâ katkısı
| Kaynak veya arama konusu | Yapay zekânın yaptığı işlem | Erişim ve doğrulama durumu | Literatur.md dosyasına katkı |
|---|---|---|---|
| Cheng vd. (2001) veya Ford ve Roberts (1998), renk uzayları | kaynak önerme, özetleme | Gemini iki kaynağı "veya" ile birlikte verdi; künye bu oturumda doğrulanmadı | eklenmedi. Yavuz renk uzayı kaynağı olarak Sural vd. (2002) kullandı |
| Zhang, Xu, Tan (2010), masa tenisi robotunda top yörüngesi | kaynak önerme, özetleme | Gemini alternatif bir künyeyle birlikte verdi. Künye ve DOI (10.1109/TIM.2010.2047128) sonradan Crossref kaydıyla doğrulandı | dosyaya eklendi (Yavuz) |

### Doğrulama ve açık sorunlar
- Gemini hiçbir kodu çalıştırmadı; yorumları Yavuz'un gönderdiği görsellere dayanır.
- Önerilen `extract_clips.py`, `tune_hsv.py` ve revize `color_mask.py` repoda yoktur; yukarıdaki tablo hangisinin kullanılmadığını gösterir.
- Gemini'nin doküman şablonundaki "etiketler çapraz kontrolle onaylandı" ifadesi bu oturumda doğru değildi. İlk etiketlerin yalnızca %11–16'sı topa 15 px içindeydi; etiketler daha sonra Ensar ve Bilal tarafından düzeltildi (Rapor.md, Deney 6).
- Gemini, topun turuncu olduğunu varsayan başlangıç değerleri verdi; videolardaki top beyazdır.

### Yavuz'un kod açıklamaları (kendi kaydından)
- `DEFAULT_THRESHOLDS`: Beyaz ve turuncu top için HSV ve Lab alt/üst sınırları. Beyaz topta HSV için S ≤ 55 ve V ≥ 185, Lab için L ≥ 190 ve a, b ∈ [118, 138].
- `_ensure_binary_mask()`: 1. üyenin hareket maskesi farklı tipte, 3 kanallı veya farklı boyutta gelirse tek kanallı 0/255 maskeye çevirir.
- `convert_to_hsv()`, `convert_to_lab()`: BGR kareyi `cv2.cvtColor` ile dönüştürür.
- `clean_mask()`: 3×3 eliptik açma ile tekil gürültüyü siler, 5×5 kapama ile top içindeki boşlukları doldurur.
- `get_color_mask()`: Seçilen uzay ve top rengine göre `cv2.inRange` uygular.
- `combine_masks()`: Hareket maskesini 7×7 genişletip renk maskesiyle kesiştirir. Kesişimde 12 pikselden az alan kalırsa önceki top merkezinin 90 px çevresindeki renk maskesine geçer.
- `ColorMaskSegmenter`: `main.py` içinde `seg.process(frame, motion_mask, prev_center)` ile tüm 2. üye adımlarını çalıştırır.
- `build_comparison_panel()`, `run_demo()`: Orijinal, HSV, Lab ve hibrit çıktıyı 2×2 gösterir; kaydırma çubuklarıyla eşik denenir, `S` tuşuyla görsel kaydedilir.
- `clip_selector.py`: Uzun videolardan 4 klip keser, bilgilerini `clips_log.csv`'ye yazar. `label_tool.py`: 3× büyüteçle top merkezi (sol tık), sekme (sağ tık) ve görünmeyen kare (boşluk) etiketlenir.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
Yapay zekânın önerdiği ayrı betikler (`extract_clips.py`, `tune_hsv.py`) yerine kendi kullandığımız `clip_selector.py` ve `color_mask.py` (`run_demo`) akışını tercih ettik. Ayrıca yapay zekânın önerdiği revize eşikler ve sınırsız yedek kural yerine, salon videolarındaki testlere ve 1. üyenin hareket maskesiyle hibrit birleştirmeye (`dilate` + `bitwise_and` + `90 px` ROI fallback, Lab'da `L >= 190` ve `a, b ∈ [118, 138]`) dayalı kendi parametrelerimizi kullandık. Turuncu top varsayımı yerine videodaki beyaz topa göre düzenleme yaptık.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
Üretilen kodlar salon videoları üzerinde çalıştırıldı; ilk testte alınan `argparse --video` hatası analiz edilerek dosya seçme penceresi (`tkinter`) eklendi ve 2×2 canlı karşılaştırma çıktılarında HSV'nin beyaz klima ile cam yansımalarında ürettiği gürültü gözlemlenerek ana renk uzayı CIE Lab olarak doğrulandı. (Yavuz'un kendi kaydından.)
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
Literatür kısmında kullandığımız Zhang, Xu ve Tan (2010) ile renk segmentasyonu/uzayı yaklaşımına dayanak olan kaynakların kapsamını ve projemizdeki karşılığını inceleyip doğruladık.
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
Yapay zekânın "veya" ile kararsız sunduğu genel/alternatif kaynak önerileri yerine projeye doğrudan uyan çalışmaları seçtik; ayrıca taslak şablondaki "etiketler çapraz kontrolle onaylandı" ifadesinin o aşamada gerçeği yansıtmadığını (ilk etiketlerde sapma bulunduğunu ve sonradan çapraz kontrolle düzeltildiğini) dikkate aldık.
- Bu oturumda ne öğrendik?
HSV renk uzayının beyaz top ve parlak/yansımalı iç mekân koşullarında gürültü üretebildiğini, CIE Lab'ın parlaklığı renkten ayırarak daha temiz sonuç verdiğini ve renk eşiklemenin hareket maskesi + ROI yedeğiyle birleştirildiğinde arka plan gürültüsünü belirgin şekilde azalttığını öğrendik.
- Kaydı kontrol eden öğrenciler: Yavuz Selim GÜZEL

---

## Oturum 5 — 3. üye (Bilal), 09.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Bilal (3. üye)
- Kullanılan araç ve biliniyorsa model: Claude Code masaüstü uygulaması, Claude Opus 5.5 (Anthropic)
- Çalışmanın amacı: 3. üye görevlerinin (kontur analizi, takip, görünmeyen kareler, ileri hedefler) 4 parça video üzerinde uygulanması
- İlgili uygulama commit'i veya pull request: yapmadık

### Öğrencinin belirlediği yöntemler ve kararlar
- **Yöntemler:** 3. üye bileşeninin yöntemlerini, ekip görev dağılımında üstlendiği görevlere göre Bilal belirledi ve bu yöntemlerle uygulanmasını istedi:
  - kontur bulma,
  - alan ve dairesellik (circularity) filtreleri,
  - kareler arası merkez eşleştirme ve yörünge çizimi,
  - topun görünmediği karelerin tespiti,
  - ileri hedef olarak bulanıklık/örtülme kestirimi ve düşey (y) yön değişiminden sekme tespiti.
- **Veri kararları:** Birleşik video yerine 4 parça videonun kullanılması Bilal'in kararıdır.
- **Yapay zekânın payı:** Bu yöntemlerin uygulama ayrıntılarını önerdi ve koda döktü (aşağıdaki tablo). Bunlar: sabit hız modeliyle eşleştirme ve kapı büyümesi, kestirimde x için doğrusal / y için parabolik model, eşik değerleri.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Görev dağılımı görselinin okunup 3. üye görevlerinin çıkarılması | kavram açıklama | — | öneri |
| Kontur filtreleri (alan, dairesellik, en-boy, uzunluk) | kod üretimi | `tracker.py: ContourFilter` | dosyaya uygulandı, test edildi |
| Sabit hız modelli nokta takibi, kapı büyümesi, iz onayı | kod üretimi | `tracker.py: BallTracker`, `backfill_confirmed_tracks` | dosyaya uygulandı, test edildi |
| Görünmeyen karelerin aralık olarak raporlanması | kod üretimi | `tracker.py: invisible_intervals` | dosyaya uygulandı, test edildi |
| Kısa boşlukta x doğrusal / y parabolik kestirim | yöntem önerisi, kod üretimi | `tracker.py: estimate_gaps` | dosyaya uygulandı, test edildi |
| Düşey yön değişimi + masa bandı ile sekme tespiti | yöntem önerisi, kod üretimi | `tracker.py: detect_bounces`, `estimate_table_mask` | dosyaya uygulandı, test edildi |
| Masa maskesinin el kamerası kayması nedeniyle 5 sn'de bir yeniden bulunması | hata ayıklama | `main.py: videoyu_isle` | dosyaya uygulandı, test edildi |

### Yöntem ve ders kapsamına uygunluk
- Kullanılan yöntemler: kontur bulma, moment ile merkez, dairesellik ölçüsü, önceki konum ve hıza göre aday eşleştirme, polinom uydurma (en küçük kareler), HSV eşikleme (masa bölgesi). Hepsi klasik görüntü işleme ve geometrik kurallardır.
- Ders sınırıyla çelişen öneri yapılmadı. Öğrenen sınıflandırıcı veya derin öğrenme kullanılmadı.

### Literatür taramasına yapay zekâ katkısı
| Kaynak veya arama konusu | Yapay zekânın yaptığı işlem | Erişim ve doğrulama durumu | Literatur.md dosyasına katkı |
|---|---|---|---|
| Yilmaz, Javed, Shah (2006) Object Tracking: A Survey | kaynak önerme, özetleme | yalnızca önerildi (bu oturumda künye doğrulanmadı) | dosyaya eklendi (ara sürüm) |

### Doğrulama ve açık sorunlar
- Çalıştırılan testler: 4 parça videonun tamamında takip çalıştırıldı; yörünge görselleri ve işaretli videolardan örnek kareler incelendi (top doğru izleniyor, sekmeler masa üzerinde).
- part3'teki düşük tespit oranının nedeni incelendi: o aralıklarda oyun yok, top kadrajda değil.
- Etiket olmadığı için doğruluk ölçülemedi (Oturum 6'da etiketleme aracı yazıldı).

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
Yapay zeka çıktısında çekilen videoyu tek parça halinde işlememiz önerilmişti. Ancak farklı hızlarda ve farklı oyun durumlarında videolar olduğu için ve test videosunu ayırmak için 10dk lık videoyu 4 parçaya böldük.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
tracker.py dosyasını kendim kontrol ettim eşik değerlerini değiştirerek sonuçların nasıl değiştiğini inceledim.
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
önerilen kaynakları değil. aynı projeyi yapan başkalarının videolarını ve kullandıkları methotları inceledim.
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
herhangi bir değişiklik yapmadım
- Bu oturumda ne öğrendik?
bu oturumda yüksek kaliteli videolarda işlem süresinin inanılmaz arttığını gördüm.
- Kaydı kontrol eden öğrenciler: Bilal.

## Oturum 6 — 3. üye (Bilal), 10.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Bilal (3. üye; ayrılan 2. üyenin görevini de üstlendi)
- Kullanılan araç ve biliniyorsa model: Claude Code masaüstü uygulaması, Claude Opus 5.5 (Anthropic)
- Çalışmanın amacı: Ensar'ın birleşik video üzerindeki kodunun 4 parça videoya uyarlanması, 2. üye görevinin (renk segmentasyonu) tamamlanması, etiketleme aracı, deneyler ve final repo yapısının (`Proje/final`) hazırlanması
- İlgili uygulama commit'i veya pull request: yapmadık

### Öğrencinin belirlediği yöntemler ve kararlar
- Geliştirme/test ayrımında test videosu olarak part4_son'u Bilal seçti.
- Etiketlerin yapay zekâya değil ekip üyelerine yaptırılmasına Bilal karar verdi.
- Test videosunda yörüngenin gerçek zamanlı gösterilmesini Bilal istedi.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Proje yönergesinin okunup eksiklerin listelenmesi | dokümantasyon | — | öneri |
| Ensar'ın sınıfına bölüm işaretleri eklenmesi; her kareyi bir kez işleyen merkezli üç kare farkı | kod üretimi | `motion_mask.py: CenteredMotionMask` | dosyaya uygulandı, test edildi |
| Ensar'ın karşılaştırma deneyinin geliştirme kümesine uyarlanması | kod üretimi | `deneyler.py: deney_hareket` | dosyaya uygulandı, test edildi |
| Top renginin geliştirme videolarında ölçülmesi ve HSV/Lab eşiklerinin seçilmesi | sonuç yorumlama | `color_mask.py: HSV_PARAMS, LAB_PARAMS` | dosyaya uygulandı, test edildi |
| HSV ve Lab renk maskesi, piksel (`bitwise_and`) ve aday düzeyinde (beyaz oran) birleştirme | kod üretimi | `color_mask.py: ColorMaskExtractor, combine_and, white_ratio_filter` | dosyaya uygulandı, test edildi |
| 6 yöntemli ana akış, ara çıktılar, başarısız örnekler | kod üretimi | `main.py: Isleyici, videoyu_isle` | dosyaya uygulandı, test edildi |
| Etiketlerle kesinlik/duyarlılık/F1, çapraz kontrol, sekme metrikleri | kod üretimi, test hazırlama | `degerlendir.py` | dosyaya uygulandı; yapay veriyle test edildi, gerçek etiketle **doğrulanmadı** |
| Tıklamalı etiketleme ve çapraz kontrol aracı | kod üretimi | `etiketle.py` | dosyaya uygulandı; CSV okuma/yazma test edildi, **pencere arayüzü çalıştırılıp denenmedi** |
| Deney 1–5 ve final test | test hazırlama, sonuç yorumlama | `deneyler.py`, `results/` | çalıştırıldı |
| README, Rapor, data/README, Literatür, .gitignore | dokümantasyon | kök dizin | dosyaya uygulandı |

### Yöntem ve ders kapsamına uygunluk
- Kare farkı, Gauss bulanıklaştırma, eşikleme, morfoloji (açma/kapama/genişletme), HSV ve Lab dönüşümü, renk eşikleme, `bitwise_and`, kontur analizi, geometrik kurallar. Renk eşikleri geliştirme verisinden elle seçildi (yönergeye uygun).
- Etiketleme aracı görüntüyü yorumlamaz, yalnızca insanın tıklamasını kaydeder. Etiketlerin yapay zekâ tarafından üretilmemesi gerektiği öğrenciye açıklandı; etiketler ekip tarafından girilecek.
- TrackNet (derin öğrenme) yalnızca literatürde karşılaştırma için anıldı, kullanılmadı.

### Literatür taramasına yapay zekâ katkısı
| Kaynak veya arama konusu | Yapay zekânın yaptığı işlem | Erişim ve doğrulama durumu | Literatur.md dosyasına katkı |
|---|---|---|---|
| Yilmaz vd. (2006) | künye arama | özet okundu; künye ve DOI katalog kayıtlarıyla (DBLP) doğrulandı | dosyaya eklendi |
| Suzuki ve Abe (1985) | künye arama | yalnızca katalog kaydı; DOI DBLP/BibTeX kaydıyla doğrulandı, metin okunmadı | dosyaya eklendi |
| Piccardi (2004) | künye arama | özet okundu; DOI bulunamadı (doğrulanmadı) | dosyaya eklendi |
| Hung (2018), Sports 6(4):158 | kaynak bulma, özetleme | özet okundu (PMC/MDPI kaydı); tam metin okunmadı | dosyaya eklendi |
| Ning vd. (2023), Scientific Reports | kaynak bulma, özetleme | özet okundu; DOI katalog kaydıyla doğrulandı; tam metin okunmadı | dosyaya eklendi |
| Huang vd. (2019) TrackNet | künye arama, özetleme | özet okundu (arXiv) | dosyaya eklendi |
| "table tennis ball detection frame differencing color threshold" araması | kaynak bulma | arama sonuçları | Hung (2018) ve Ning vd. (2023) seçildi |

### Doğrulama ve açık sorunlar
- Çalıştırılan deneyler: Deney 1–5 geliştirme kümesinde, final test part4_son üzerinde, örnek klip üzerinde akış. Sayılar Rapor.md'dedir.
- Görsel kontrol: sadece renk yöntemlerinin oyuncuları takip ettiği, piksel düzeyinde birleştirmenin oyuncu kıyafetini parçalara bölüp sahte aday ürettiği yörünge görsellerinde görüldü.
- Çalıştırılmayan kontroller: etiketleme aracının pencere arayüzü; etiketlere dayalı metrikler (etiketler henüz yok).
- Bilinen sorun: deneyler paralel çalıştırıldığı için tablolardaki `ms_kare` değerleri tek başına çalıştırmaya göre yüksektir.
- İlk denenen `hibrit_hsv` (piksel düzeyi) varsayılan yöntem olarak bırakılmadı; deney sonucuna göre `hibrit_kural` seçildi.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
videolar arasından part3 ü test videosu olarak seçti ancak part 4 diğerlerinden daha hızlı tempoda olduğu için onu seçmek istedim. nedeni part3 yavaş tempoda kaldığı için daha yüksek doğruluk çıkacaktı.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
kod kontrolü yapmadım ancak video üzerinde real time etkisini görmek istedim. sonucu video oynatılırken gözlemledim
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
Yapay zekâ 6 kaynak buldu: Yilmaz 2006, Suzuki-Abe 1985, Piccardi 2004, Hung 2018, Ning 2023, TrackNet 2019. Yalnızca özetlerini okudu, tam metinleri okumadı. kaynakları ekiple beraber topladık zaten özetlerini istedik.
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
Düzeltme yapmadım.
- Bu oturumda ne öğrendik?
Etiketlemenin neden görüntü işlemede gerekli olduğunu ve neye göre yapmam gerektiğini öğrendim.
- Kaydı kontrol eden öğrenciler: Bilal

## Oturum 7 — 3. üye (Bilal), 12.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Bilal (3. üye)
- Kullanılan araç ve biliniyorsa model: Claude Code masaüstü uygulaması, Claude Opus 5.5 (Anthropic)
- Çalışmanın amacı: Oturum 6'da Bilal adına yazılan 2. üye işlerinin geri alınması; Ensar, Yavuz ve Bilal klasörlerindeki çalışmaların sırasıyla 4 parça video için yeniden düzenlenmesi; kodlara ayrıntılı açıklama yorumları eklenmesi
- İlgili uygulama commit'i veya pull request: yapmadık

### Öğrencinin belirlediği yöntemler ve kararlar
- Yapay zekânın 2. üye yerine yazdığı renk modülünü Bilal reddetti; yerine Yavuz'un kendi modülünün kullanılmasını istedi.
- Kodun Ensar → Yavuz → Bilal sırasıyla, üye bölümleri ayrılarak ve ayrıntılı yorumlarla düzenlenmesini Bilal istedi.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Oturum 6'daki Bilal yazımı renk modülü (`white_ratio_filter`, `hibrit_kural`) ve etiketleme aracı (`etiketle.py`) kaldırıldı | dokümantasyon | `src/` | dosyaya uygulandı |
| Ensar'ın kodu değiştirilmeden ayrıntılı yorumlarla yeniden düzenlendi | dokümantasyon | `motion_mask.py` | dosyaya uygulandı |
| Yavuz'un renk modülüne yorum ve kısa video adıyla çalışma (`resolve_video`) eklendi; eşikler ve mantık değiştirilmedi | dokümantasyon, kod üretimi | `color_mask.py` | dosyaya uygulandı, test edildi |
| `clip_selector.py`'de iki hata bulundu ve düzeltildi: klip numarası mevcut `v2_05` dosyasının üzerine yazacaktı; kayıt dosyasına 13 yerine 7 sütun yazılıyordu | hata ayıklama | `clip_selector.py: _next_clip_index, _save_clip` | dosyaya uygulandı; pencere arayüzü **çalıştırılmadı** |
| Etiketleme aracına komut satırı ve proje köküne göre yol eklendi | kod üretimi | `label_tool.py` | dosyaya uygulandı; pencere arayüzü **çalıştırılmadı** |
| Klip etiketlerinin uzun video karelerine çevrilmesi (klip başlangıç karesi piksel karşılaştırmasıyla doğrulandı: 120/53/85/23) | kod üretimi, test hazırlama | `degerlendir.py: klipleri_oku, etiketleri_oku` | dosyaya uygulandı, test edildi |
| Yavuz'un hibrit kuralına takipçiden "son bilinen merkez" verilmesi | kod üretimi | `tracker.py: selected_prediction`, `main.py: Isleyici` | dosyaya uygulandı, test edildi |
| Çapraz kontrol aracı (Yavuz'un etiket biçimiyle) | kod üretimi | `capraz_kontrol.py` | dosyaya uygulandı; pencere arayüzü **çalıştırılmadı** |
| Etiket tutarlılık deneyi: etiketlerin topla hizasız olduğu bulundu | test hazırlama, sonuç yorumlama | `deneyler.py: deney_etiket` | çalıştırıldı |
| Deney 2–5 ve final test Yavuz'un modülüyle yeniden çalıştırıldı; yöntem seçimi yeniden yapıldı | sonuç yorumlama | `deneyler.py`, `results/` | çalıştırıldı |
| README, Rapor, data/README güncellendi | dokümantasyon | kök dizin | dosyaya uygulandı |

### Yöntem ve ders kapsamına uygunluk
- Yöntemler değişmedi: kare farkı, HSV/Lab renk eşikleme, morfoloji, `bitwise_and`, kontur analizi, geometrik kurallar.
- Etiketler düzeltilirken yapay zekâ etiket üretmedi. Takipçinin konumu yalnızca etiketlerin tutarlılığını **kontrol etmek** için kullanıldı. Düzeltmenin insan tarafından çapraz kontrol aracıyla yapılması önerildi.

### Literatür taramasına yapay zekâ katkısı
Bu oturumda literatür taramasına yeni kaynak eklenmedi. `Literatur.md`'de yalnızca 2. üye ifadeleri Yavuz'a göre düzeltildi.

### Doğrulama ve açık sorunlar
- **Etiket sorunu:** Yavuz'un etiketlerinin yalnızca %11–16'sı takip edilen topa 15 pikselden yakın; medyan sapma 32–50 px (Deney 6, büyütülmüş görseller `results/deney6_etiket_kontrolu/`). Etiketleme aracının doğru kareyi gösterdiği test edildi; sorun tıklamalarda. Bu nedenle etiket tabanlı metrikler (F1 ≈ 0.03–0.17) yöntemin değil, etiketlerin hatasını yansıtıyor ve rapora sonuç olarak konmadı.
- 679 etiketli karede yalnızca 1 sekme ve hiç "görünmüyor" karesi yok; sekme ve görünmeyen kare doğruluğu ölçülemiyor.
- Ölçüt olarak etiketsiz metrikler kullanıldı. `and_lab` ile `hibrit_lab` arasındaki fark küçük (1.4 puan).
- Etiketleme, klip seçme ve çapraz kontrol araçlarının pencere arayüzleri bu oturumda açılıp denenmedi.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
projenin ortasında yavuzun projeye devam etmeyeceğini düşünerek onun kısmını direkt yapay zekaya yaptırmıştık. bunu değiştirip yavuzun çalışmasını ekledik.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
yavuzun çalışmasını ekleyip etiket hatalarını kontrol ettim
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
herhangi bir kaynak önermedi
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
bu oturumda düzenleme yapmadık 
- Bu oturumda ne öğrendik?
insan bakışı olsa da etiketler hatalı olabiliyor ya da üretilen etiketler incelenmeden gönderilebiliyor. bu yüzden etiket kontrolünü çapraz olarak yapmak mantıklıydı.
- Kaydı kontrol eden öğrenciler: Bilal

## Oturum 8 — 3. üye (Bilal), 14.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Bilal (3. üye)
- Kullanılan araç ve biliniyorsa model: Claude Code masaüstü uygulaması, Claude Opus 5.5 (Anthropic)
- Çalışmanın amacı: Ensar ve Bilal'in çapraz kontrolle düzelttiği etiketlerle deneylerin yeniden çalıştırılması, yöntem ve parametre seçiminin etiketli geliştirme F1'ine göre yapılması
- İlgili uygulama commit'i veya pull request: yapmadık

### Öğrencinin yaptıkları
- Ensar ve Bilal, Yavuz'un 679 etiketli karesini çapraz kontrol aracıyla tek tek kontrol edip 479 kareyi düzeltti; bu iş yapay zekâ tarafından yapılmadı.
- Deneylerin düzeltilmiş etiketlerle yeniden çalıştırılmasına Bilal karar verdi.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Çapraz kontrol dosyalarının sayılması ve düzeltme sonrası etiket tutarlılığının ölçülmesi | test hazırlama, sonuç yorumlama | `deneyler.py: deney_etiket` | çalıştırıldı |
| Geliştirme toplamında TP/FP/FN'nin birleştirilip ortak F1 hesaplanması | kod üretimi | `deneyler.py: _kume_ozeti` | dosyaya uygulandı, test edildi |
| Yöntem seçiminin geliştirme F1'ine göre `and_lab`'dan `hibrit_lab`'a değiştirilmesi | sonuç yorumlama | `main.py: SECILEN_YONTEM` | dosyaya uygulandı |
| Dairesellik eşiğinin geliştirme F1'ine göre 0.7 seçilmesi; deneylerin tekrarlanabilir olması için karşılaştırma parametrelerinin açıkça yazılması | sonuç yorumlama, kod üretimi | `main.py: DAIRESELLIK_MIN`, `deneyler.py: deney_yontem, deney_parametre` | dosyaya uygulandı, test edildi |
| Deney 2–6 ve final testin yeniden çalıştırılması | test hazırlama | `results/` | çalıştırıldı |
| Rapor, README, data/README güncellemesi | dokümantasyon | kök dizin | dosyaya uygulandı |

### Yöntem ve ders kapsamına uygunluk
- Yöntemler değişmedi. Seçim yalnızca geliştirme kümesinin etiketli F1'ine göre yapıldı.
- Etiketleri yapay zekâ üretmedi; düzeltmeler öğrenciler tarafından çapraz kontrol aracıyla girildi.

### Literatür taramasına yapay zekâ katkısı
Bu oturumda literatür taramasına katkı sağlanmadı.

### Doğrulama ve açık sorunlar
- Çapraz kontrol sonrası etiket tutarlılığı: ≤15 px oranı 0.11–0.16'dan 0.56–0.82'ye çıktı.
- Geliştirme F1'leri: hibrit_hsv 0.565, hibrit_lab 0.563, hareket 0.537, and_lab 0.503. Seçilen ayar (hibrit_lab, dairesellik 0.7): 0.590.
- **Test iki kez çalıştırıldı.** Oturum 7'de etiketsiz ölçütle seçilen and_lab ile F1 0.659; bu oturumda geliştirme F1'ine göre seçilen ayarla F1 0.488. Final seçim, test sonucu daha kötü olduğu hâlde, yönergeye uyularak test sonucuna göre değiştirilmedi. Olası nedeni (sıkı dairesellik eşiğinin bulanık hızlı topu elemesi) Rapor.md 5.1'de yazıldı; bu bir açıklama önerisidir, ayrı bir deneyle doğrulanmadı.
- Sekme etiketi yalnızca 1 karede olduğu için sekme doğruluğu ölçülemedi.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
test sonucu daha kötü çıktığı hâlde yöntem değiştirilmedi, çünkü yönerge test sonucuna bakarak ayar değiştirmemizi istemiyordu.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
yavuzun etiketlerini tek tek kontrol ettik 4 video için de
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
herhangi bir kaynak önerilmedi
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
bu oturumda da düzenleme yapmadık bir yorum istemedik zaten
- Bu oturumda ne öğrendik?
test sonucuna göre ayarların değiştirlmeyeceğini, değiştirildiği durumda testin bağımsız bir ölçüt olmayacağını öğrendik
- Kaydı kontrol eden öğrenciler: Bilal, Ensar

## Oturum 9 — 3. üye (Bilal), 15.12.2026

### Oturum bilgileri
- Katılan öğrenci veya öğrenciler: Bilal (3. üye)
- Kullanılan araç ve biliniyorsa model: Claude Code masaüstü uygulaması, Claude Opus 5.5 (Anthropic); git ve GitHub CLI (`gh`)
- Çalışmanın amacı: GitHub reposunun düzenli kurulumu, verinin paylaşılması ve üyelerin kendi kısımlarını yüklemesi için hazırlık
- İlgili uygulama commit'i veya pull request: `477136d` (iskelet), `24508f3` (video bağlantıları), yönergenin ilgili kısmı geç okunduğu için bu oturum haricinde pull request ya da commit işlemi hiç yapılmadı.

### Öğrencinin belirlediği yöntemler ve kararlar
- Repoyu Bilal oluşturdu, Ensar ve Yavuz'u davet etti.
- Başka bir araçla (Copilot) yerelde hazırlanmış, bütün projeyi tek commit'te toplayan ve yazarı Copilot görünen commit'i Bilal reddetti; commit'lerin kendi adı ve e-postasıyla atılmasına karar verdi.
- Her üyenin kendi kısmını kendi hesabıyla, adım adım yüklemesi kuralını ve sırayı (Ensar → Yavuz → Bilal) Bilal belirledi.
- Videoların GitHub Release olarak paylaşılmasını Bilal seçti.
- Ensar'ın PR #1'ini Bilal birleştirdi; inceleme yorumunun metnini onayladı.
- Yorumun teknik dilini anlamadığını belirterek yorumların önce sade dille açıklanmasını kural olarak koydu.

### Yapay zekâ katkısı
| İş | Katkı türü | İlgili dosya veya fonksiyon | Uygulama durumu |
|---|---|---|---|
| Kurulu git ve `gh` oturumunun kontrolü; Copilot commit'inin tespiti (tek commit, Copilot e-postası) | hata ayıklama | `.git` | yapıldı; eski kayıt silinmeden yedeklendi |
| GitHub'daki ilk dosyanın adında `:` olduğu için Windows'ta açılamadığının tespiti; içeriğinin README'ye taşınması | hata ayıklama, dokümantasyon | `README.md` | uygulandı, gönderildi |
| İskelet commit'i (README, gereksinimler, .gitignore, veri açıklaması) | dokümantasyon | `477136d` | gönderildi |
| Ensar ve Yavuz için dosya paketleri ve adım adım yükleme talimatları | dokümantasyon | `github_paketleri/` | hazırlandı (repoya eklenmedi) |
| 4 videonun `veri-v1` Release'ine yüklenmesi ve indirme bağlantılarının bayt bayt doğrulanması | dokümantasyon, test hazırlama | GitHub Release, `data/README.md` | yapıldı, doğrulandı |
| PR #1'de inceleme olmadığının fark edilmesi; öğrencinin onayladığı satır yorumunun gönderilmesi | dokümantasyon | PR #1, `motion_mask.py` satır 211 | gönderildi |

### Yöntem ve ders kapsamına uygunluk
- Bu oturumda görüntü işleme yöntemi değişmedi; çalışma repo düzeni ve teslim hazırlığıyla ilgilidir.

### Literatür taramasına yapay zekâ katkısı
Bu oturumda literatür taramasına katkı sağlanmadı.

### Doğrulama ve açık sorunlar
- Ensar'ın yüklediği dosyaların yereldeki sürümle birebir aynı olduğu kontrol edildi.
- Release'teki 4 videonun bağlantıları çalışıyor; boyutlar yerel dosyalarla aynı.
- Yapay zekânın bu oturumdaki hatası: Ensar'ın talimatında önce gereksiz bir boş commit önerildi, fark edilip iki ayrı commit olarak düzeltildi.
- PR #1, inceleme yapılmadan birleştirilmişti; yorum sonradan eklendi. Sonraki PR'larda incelemenin birleştirmeden önce yapılması gerekiyor.
- Yavuz'un daveti bu oturum sonunda henüz kabul edilmemişti.

### Öğrencinin dolduracağı bölüm
- Yapay zekâ çıktısında neyi değiştirdik veya reddettik, neden?
Yapay zeka direkt repoya final dosyalarını koymak istedi. biz yönergedki github isterlerini sonradan gördüğümüz için güncellediğimiz dosyaları versiyon versiyon githuba yüklemeye başladık.
- Hangi kodu ve sonucu kendimiz kontrol ettik?
son kontrolleri yaparken etiketlerden önceki sonuçları ve etiketlemelerden sonraki sonuçları kontrol ettik. etiketlemelerde birbirimizi kontrol ederek düzenleme yaptık.
- Önerilen kaynaklardan hangilerini kendimiz okuyup doğruladık?
kaynak önerilmedi
- Yapay zekânın kaynak bilgisi veya yorumunda hangi düzeltmeleri yaptık?
github reposu hakkındaki yönlendirmelerini düzelttik
- Bu oturumda ne öğrendik?
projenin genelinde github kullanmanın önemini gerçek manada farkettik diyebilirim.
- Kaydı kontrol eden öğrenciler: Bilal, Ensar, Yavuz
