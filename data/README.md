# Veri

## Kaynak ve çekim

- **Üreten:** proje ekibi. Videolar ekip üyeleri tarafından üniversite içindeki masa tenisi masasında telefonla çekildi. Dış veri seti kullanılmadı.
- **Kamera:** telefon, yan görünüş, 1280×720, 30 fps. Yönerge mümkünse 60 fps öneriyordu; 30 fps çekim, hızlı vuruşlarda hareket bulanıklığına yol açıyor (bkz. Rapor.md hata analizi).
- **Ortam:** kapalı alan, yapay ışık ve gün ışığı.
- **Yanıltıcı nesneler:** beyaz klimalar, tavan aydınlatmaları, cam vitrin ve kapı yansımaları, oyuncunun açık gri kıyafeti, zaman zaman arkadan geçen insanlar. Bunlar beyaz topa benzer.
- **Top:** beyaz masa tenisi topu.
- **Kişiler:** oyuncular kadrajdadır.

## 4 parça video ve geliştirme / test ayrımı

| Video | Süre | Kare | Küme | İçerik / koşul |
|---|---|---|---|---|
| `part1_yavas.mp4` | 102.2 sn | 3065 | geliştirme | yavaş tempo, kontrollü ralliler |
| `part2_hizli.mp4` | 41.0 sn | 1231 | geliştirme | hızlı ralli; arkadan geçen insanlar |
| `part3_hizli.mp4` | 56.0 sn | 1681 | geliştirme | hızlı ralli; parlak arka plan, cam yansıması, el kamerası hareketi, oyunsuz bölümler |
| `part4_son.mp4` | 49.6 sn | 1489 | **test** | sürekli sekme ve yüksek hız |

- **Geliştirme (%80, 199 sn):** part1, part2 ve part3. Bütün eşikler ve parametreler yalnızca bunlara bakılarak seçildi.
- **Test (%20, 50 sn):** part4. En sonda, seçilen yöntemle bir kez çalıştırıldı; sonucuna göre parametre değiştirilmedi.
- Ayrım video düzeyindedir; aynı videonun kareleri iki kümeye dağıtılmadı.
- Birleşik (tek parça) video kullanılmaz.

**Erişim.** Videolar büyük olduğu için (≈ 280 MB; part1 tek başına 116 MB, GitHub'ın 100 MB dosya sınırını aşıyor) repo içine eklenmez. Bunun yerine repo sayfasındaki **Releases** bölümünde `veri-v1` sürümüne eklenmiştir:

https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/tag/veri-v1

| Video | Doğrudan indirme |
|---|---|
| part1_yavas.mp4 (116 MB) | https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/download/veri-v1/part1_yavas.mp4 |
| part2_hizli.mp4 (46 MB) | https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/download/veri-v1/part2_hizli.mp4 |
| part3_hizli.mp4 (63 MB) | https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/download/veri-v1/part3_hizli.mp4 |
| part4_son.mp4 (56 MB) | https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/download/veri-v1/part4_son.mp4 |

Repo kökündeyken dördünü birden `data/videolar/` içine indirmek için (PowerShell):

```powershell
New-Item -ItemType Directory -Force data/videolar | Out-Null; foreach ($v in "part1_yavas","part2_hizli","part3_hizli","part4_son") { Invoke-WebRequest "https://github.com/Tonylaaaa/dip-project-masa-tenisi-topu-yorunge-takibi/releases/download/veri-v1/$v.mp4" -OutFile "data/videolar/$v.mp4" }
```

Repo özel (private) ise bağlantılar yalnızca repoya erişimi olanlara açılır; öğretim elemanının erişimi teslimden önce kontrol edilmeli. Kod videoları sırasıyla `data/videolar/`, `../video/` ve `data/raw/` klasörlerinde arar.

## Etiketli klipler (`data/raw/`, `data/labels/`, `data/clips_log.csv`) — 2. üye (Yavuz)

Yavuz, `src/clip_selector.py` ile her uzun videodan 5–6 saniyelik birer klip kesti ve `src/label_tool.py` ile bu kliplerin **her karesini** etiketledi. Klipler repo ile gelir (toplam ≈ 20 MB) ve aynı zamanda **çalıştırılabilir örnek veri** olarak kullanılır.

| Klip | Kaynak, aralık | Uzun videodaki ilk kare | Kare | Küme | Senaryo |
|---|---|---|---|---|---|
| `v2_01_part1_yavas_4s_10s` | part1, 4.00–10.07 sn | 120 | 183 | geliştirme | yavaş tempo, referans ralli |
| `v2_02_part2_hizli_1s_7s` | part2, 1.77–7.23 sn | 53 | 165 | geliştirme | hızlı ralli, arka plan hareketi |
| `v2_03_part3_hizli_2s_8s` | part3, 2.83–8.53 sn | 85 | 172 | geliştirme | hızlı ralli, parlak arka plan ve cam yansıması |
| `v2_05_part4_son_0s_6s` | part4, 0.77–6.03 sn | 23 | 159 | **test** | sürekli sekme, yüksek hız |

- **İlk kare:** `round(start_sec × 30)`. Klibin ilk karesi uzun videonun bu karesiyle piksel karşılaştırmasıyla doğrulandı.
- **Kare çevirisi:** Değerlendirme (`src/degerlendir.py`) klip etiketlerini uzun videonun kare numarasına bu ofsetle çevirir. Böylece 4 uzun video üzerinde çalışan takip etiketli karelerde ölçülür.
- **Dosya adı düzeltmesi:** Yavuz'un kayıt dosyasında part4 klibi `v2_04` adıyla geçiyordu, ama dosyanın gerçek adı `v2_05`. Kayıt düzeltildi.

### Etiket biçimi (`data/labels/<klip>.csv`)

| Sütun | Anlamı |
|---|---|
| `frame` | klip içindeki kare numarası (0'dan başlar) |
| `x`, `y` | topun merkezi, 1280×720 piksel; görünmüyorsa -1, -1 |
| `visible` | 1 = top görünür, 0 = görünmüyor |
| `bounce` | 1 = sekme anı (topun masaya değdiği kare) |

- **Etiketleyen:** Yavuz (2. üye).
- **Çapraz kontrol:** Ensar (1. üye) ve Bilal (3. üye) birlikte, `src/capraz_kontrol.py` ile. Kontrol dosyalarındaki `kontrol_eden` sütununda "Ensar" yazar; düzeltmeler iki üye tarafından birlikte girildi.
- **Eşleşme kuralı (testten önce belirlendi):** Tahmin etikete en fazla 15 piksel uzaksa doğru sayılır. Sekme için tolerans ±3 karedir.

### Çapraz kontrol ve etiketlerin durumu

**İlk kontrol.** Deney 6 (`results/deney6_etiket_kontrolu/`), Yavuz'un ilk etiketlerinin topla hizalı olmadığını gösterdi:
- Etiketlerin yalnızca %11–16'sı, programın bulduğu topa 15 pikselden yakındı.
- Etiketleme aracının doğru kareyi gösterdiği ayrıca test edildi; sorun tıklama konumlarındaydı.

**Çapraz kontrol.** Bunun üzerine 679 karenin **tamamı** `src/capraz_kontrol.py` ile tek tek kontrol edildi:

| Klip | Kontrol edilen | Onay | Düzeltilen | Uyum oranı |
|---|---|---|---|---|
| v2_01 (part1) | 183 | 45 | 138 (10'u "görünmüyor") | 0.25 |
| v2_02 (part2) | 165 | 48 | 117 | 0.29 |
| v2_03 (part3) | 172 | 57 | 115 | 0.33 |
| v2_05 (part4, test) | 159 | 50 | 109 | 0.31 |

**Düzeltme sonrası.** Etiketler topla hizalı:
- Medyan sapma 4–10 px.
- Etiketlerin %56–82'si takip edilen topa 15 px içinde. Kalan farkın bir kısmı programın kendi hatasıdır.

Düzeltmeler `data/labels/<klip>_kontrol.csv` dosyalarındadır. Değerlendirme (`src/degerlendir.py`) bunları özgün etiketlerin üzerine otomatik uygular; özgün dosyalar değiştirilmedi.

**Sınırlılık:** 679 karede yalnızca 1 sekme (`bounce=1`) işaretli (part2). Sekme doğruluğu bu yüzden anlamlı ölçülemiyor.

## Klasör yapısı

```text
data/
├── raw/            # Yavuz'un etiketli kısa klipleri (.mp4, repoda)
├── labels/         # kare bazlı etiketler (.csv) ve çapraz kontrol dosyaları (*_kontrol.csv)
├── videolar/       # 4 uzun video (indirme bağlantısından; repoda yok)
├── clips_log.csv   # kliplerin kaynağı, aralığı, kümesi, etiketleyeni ve kontrol edeni
└── README.md
```
