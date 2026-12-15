"""
main.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Ana Akış

=============================================================================
Her kare için işlem zinciri (sırasıyla üç üyenin modülleri):

    [ÜYE 1 - ENSAR]  motion_mask.py   gri ton + Gaussian blur -> merkezli üç kare farkı
                                      -> eşik (20) -> kapama (11x11)        => HAREKET MASKESİ
    [ÜYE 2 - YAVUZ]  color_mask.py    BGR -> Lab (veya HSV) -> beyaz top eşiği -> açma/kapama
                                      => RENK MASKESİ;  hareket + renk -> combine_masks
                                      (genişletilmiş kesişim + son bilinen merkez yedeği)
                                      => BİRLEŞİK MASKE
    [ÜYE 3 - BİLAL]  tracker.py       kontur analizi -> aday -> takip -> kestirim -> sekme
                     degerlendir.py   Yavuz'un etiketleriyle kesinlik / duyarlılık / F1

Bu dosyanın kendisi (akışın kurulması, sonuçların kaydı, canlı gösterim) [ÜYE 3 - BİLAL].
=============================================================================

Veri ayrımı (baştan sabit; test sonucuna bakılarak değiştirilmez):
    Geliştirme : part1_yavas, part2_hizli, part3_hizli   (199 sn, %80)
    Test       : part4_son                               ( 50 sn, %20)
Birleşik (tek parça) video kullanılmaz.

Örnekler:
    py src/main.py                                    # seçilen yöntem, 4 video, metrik tablosu
    py src/main.py --kume test --video-yaz            # yalnızca test videosu + işaretli video
    py src/main.py --kume test --canli                # test videosunda gerçek zamanlı yörünge
    py src/main.py --kume gelistirme --yontem hareket
    py src/main.py --video v2_01_part1_yavas_4s_10s   # repo ile gelen etiketli kısa klip
"""

import argparse
import csv
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

import degerlendir as D                                          # [BİLAL]
import tracker as T                                              # [BİLAL]
from color_mask import ColorMaskSegmenter, combine_masks         # [YAVUZ]
from motion_mask import CenteredMotionMask, MotionMaskExtractor  # [ENSAR] (+ Bilal yardımcısı)

PROJE = Path(__file__).resolve().parent.parent

# =============================================================================
# Veri ayrımı ve yöntem seçenekleri
# =============================================================================
GELISTIRME = ["part1_yavas", "part2_hizli", "part3_hizli"]
TEST = ["part4_son"]

# Karşılaştırılan yöntemler. Her biri hangi üyenin hangi maskesini kullandığını belirtir.
YONTEMLER = {
    "hareket":    "yalnızca hareket maskesi (Ensar, merkezli üç kare farkı)",
    "renk_hsv":   "yalnızca renk maskesi, HSV (Yavuz)",
    "renk_lab":   "yalnızca renk maskesi, Lab (Yavuz)",
    "and_lab":    "hareket AND Lab renk, saf kesişim (Yavuz combine_masks mode='and')",
    "hibrit_hsv": "hareket + HSV renk, Yavuz hibrit kuralı (mode='hybrid')",
    "hibrit_lab": "hareket + Lab renk, Yavuz hibrit kuralı (mode='hybrid'); Yavuz'un önerisi",
}
# Deney 3 sonucunda seçilen yöntem. Ölçüt: çapraz kontrolle düzeltilmiş etiketlerle
# GELİŞTİRME kümesindeki F1 (520 etiketli kare).
#   hibrit_hsv 0.565, hibrit_lab 0.563, hareket 0.537, and_lab 0.503
# İki hibrit yöntem berabere (fark 0.002); kesinliği daha yüksek olan (0.681 > 0.657) ve 2. üyenin
# Deney 2'deki gerekçesiyle (daha az yanlış alarm) seçtiği Lab'lı hibrit seçildi.
# Not: Etiketler düzeltilmeden önce etiketsiz ölçütle and_lab seçilmiş ve test bir kez onunla
# çalıştırılmıştı; iki test sonucu da Rapor.md'de verilir.
SECILEN_YONTEM = "hibrit_lab"

# Deney 4 (hibrit_lab, geliştirme F1) sonucunda seçilen parametreler:
#   hareket eşiği 20 (eşik 30 ile fark 0.006, anlamsız; 10 F1'i 0.42'ye düşürüyor)
#   dairesellik >= 0.7 (F1 0.563 -> 0.590; duyarlılık aynı kalırken kesinlik 0.68 -> 0.74:
#   elenen lekelerin çoğu oyuncu eli/kıyafeti gibi yanlış adaylarmış)
HAREKET_ESIK = 20
DAIRESELLIK_MIN = 0.7


def video_bul(ad: str) -> Path:
    """
    Video adını tam yola çevirir. Aranan yerler:
        data/videolar/  -> 4 uzun video (indirme bağlantısından)
        Proje/video/    -> 4 uzun video (ekibin bilgisayarındaki ortak klasör)
        data/raw/       -> Yavuz'un etiketli kısa klipleri (repo ile gelir)
    """
    p = Path(ad)
    if p.suffix == ".mp4" and p.exists():
        return p
    ad = ad if ad.endswith(".mp4") else ad + ".mp4"
    for k in (PROJE / "data" / "videolar", PROJE.parent / "video", PROJE / "data" / "raw"):
        if (k / ad).exists():
            return k / ad
    raise SystemExit(f"Video bulunamadı: {ad}. data/README.md'deki bağlantıdan indirip "
                     f"data/videolar/ içine koyun.")


def zorlastir(kare: np.ndarray, isik: float, gurultu: float, rng) -> np.ndarray:
    """
    [BİLAL] Ek deney (Deney 5) için dijital zorlaştırma:
        isik   : parlaklık çarpanı (0.5 = yarı karanlık); convertScaleAbs ile 0-255'e kırpılır
        gurultu: her piksele eklenen Gauss gürültüsünün standart sapması (0 = yok)
    rng sabit tohumla (0) oluşturulur; deney her çalıştırmada aynı gürültüyle tekrarlanır.
    """
    if isik != 1.0:
        kare = cv2.convertScaleAbs(kare, alpha=isik, beta=0)
    if gurultu > 0:
        n = rng.normal(0, gurultu, kare.shape).astype(np.int16)
        kare = np.clip(kare.astype(np.int16) + n, 0, 255).astype(np.uint8)
    return kare


# =============================================================================
# Kare başına işlem zinciri
# =============================================================================
class Isleyici:
    """
    Bir video boyunca durumu (önceki kareler, izler) tutan işlem zinciri.

    Parametreler:
        yontem: YONTEMLER anahtarlarından biri.
        hareket_esik: Ensar'ın kare farkı eşiği (Deney 4'te değiştirilir).
        dairesellik_min: Bilal'in kontur filtresindeki en düşük dairesellik (Deney 4'te değiştirilir).
    """

    def __init__(self, yontem: str, hareket_esik: int = HAREKET_ESIK,
                 dairesellik_min: float = DAIRESELLIK_MIN):
        if yontem not in YONTEMLER:
            raise ValueError(f"Bilinmeyen yöntem: {yontem}")
        self.yontem = yontem

        # ---- [ÜYE 1 - ENSAR] hareket maskesi: blur 5, eşik 20, açma yok, kapama 11 ----
        self.hareket = CenteredMotionMask(MotionMaskExtractor(
            method="three_frame", blur_ksize=5, thresh_val=hareket_esik, open_ksize=1, close_ksize=11))

        # ---- [ÜYE 2 - YAVUZ] renk maskesi ve birleştirme kuralı ----
        uzay = "hsv" if yontem.endswith("hsv") else "lab"
        mod = "and" if yontem.startswith("and") else "hybrid"
        self.renk = (ColorMaskSegmenter(ball_color="white", color_space=uzay, combine_mode=mod)
                     if yontem != "hareket" else None)

        # ---- [ÜYE 3 - BİLAL] kontur analizi + takip ----
        self.filtre = T.ContourFilter(min_circularity=dairesellik_min)
        self.takipci = T.BallTracker()

    def isle(self, kare: np.ndarray, ara: bool = False):
        """
        Yeni kareyi işler.
        Dönüş: None (ilk iki kare, tampon doluyor) veya (kare_no, bgr, kayit, ara_goruntuler|None).
        Kayıt, tamponun ortasındaki (bir önceki) kareye aittir.
        """
        # [ENSAR] merkezli üç kare farkı
        sonuc = self.hareket.push(kare)
        if sonuc is None:
            return None
        idx, bgr, m_hareket, ara_h = sonuc
        ara_g = dict(ara_h) if ara else None

        # [YAVUZ] renk maskesi + birleştirme
        m_renk = self.renk.get_mask(bgr) if self.renk is not None else None
        if self.yontem == "hareket":
            maske = m_hareket
        elif self.yontem.startswith("renk"):
            maske = m_renk
        else:
            # Yavuz'un yedek kuralı için "son bilinen top merkezi": takipçinin seçili izinin
            # bu karedeki tahmini konumu (top yoksa None).
            onceki_merkez = self.takipci.selected_prediction(idx)
            maske = combine_masks(m_hareket, m_renk, mode=self.renk.combine_mode,
                                  prev_center=onceki_merkez)

        # [BİLAL] kontur analizi + takip
        adaylar = self.filtre.find_candidates(maske)
        kayit = self.takipci.update(idx, adaylar)

        if ara:
            if m_renk is not None:
                ara_g["renk_maskesi"] = m_renk
            ara_g["son_maske"] = maske
            ara_g["adaylar"] = adaylar
        return idx, bgr, kayit, ara_g


# =============================================================================
# [ÜYE 3 - BİLAL] Bir videonun tamamını işleme ve sonuçları kaydetme
# =============================================================================
def videoyu_isle(video: Path, yontem: str, cikti: Path | None, isik: float = 1.0,
                 gurultu: float = 0.0, max_kare: int | None = None, video_yaz: bool = False,
                 ara_kare: int | None = None, hareket_esik: int = HAREKET_ESIK,
                 dairesellik_min: float = DAIRESELLIK_MIN) -> dict:
    """
    Videoyu baştan sona işler, son işlemleri yapar, etiket varsa değerlendirir.

    Parametreler:
        video: video yolu; yontem: YONTEMLER anahtarı; cikti: sonuç klasörü (None = kaydetme)
        isik, gurultu: dijital zorlaştırma (Deney 5); max_kare: yalnızca ilk N kare
        video_yaz: işaretli video (isaretli.mp4) üret
        ara_kare: bu karenin ara işlem görüntülerini kaydet (rapor için)
        hareket_esik, dairesellik_min: parametre deneyi (Deney 4)
    Dönüş: özet metrikler sözlüğü (etiket varsa kesinlik/duyarlılık/F1 dahil).
    """
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(f"Video açılamadı: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if ara_kare is not None:
        # Kısa kliplerde istenen kare yoksa klibin ortasındaki kare kullanılır
        ara_kare = min(ara_kare, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) // 2)
    isleyici = Isleyici(yontem, hareket_esik, dairesellik_min)
    rng = np.random.default_rng(0)
    kayitlar, masalar = [], []
    arka_plan, ara_goruntu = None, None
    toplam_ms, okunan = 0.0, 0

    while True:
        ok, kare = cap.read()
        if not ok or (max_kare is not None and okunan >= max_kare):
            break
        kare = zorlastir(kare, isik, gurultu, rng)
        if okunan % 150 == 0:
            # El kamerası hafif kaydığı için masa maskesi 5 sn'de (150 kare) bir yeniden bulunur
            m = T.estimate_table_mask(kare)
            if m is not None:
                masalar.append((okunan, m))
        okunan += 1
        t0 = time.perf_counter()
        # okunan-2: tamponun ortasındaki karenin numarası (merkezli fark 1 kare geriden gelir)
        sonuc = isleyici.isle(kare, ara=(ara_kare is not None and okunan - 2 == ara_kare))
        toplam_ms += (time.perf_counter() - t0) * 1000.0
        if sonuc is None:
            continue
        idx, bgr, kayit, ara = sonuc
        kayitlar.append(kayit)
        if ara is not None:
            ara_goruntu = (bgr.copy(), ara)
        if idx == min(150, (max_kare or 10 ** 9) // 2):
            arka_plan = bgr.copy()      # yörünge görselinin arka planı
    cap.release()
    if arka_plan is None and kayitlar:
        arka_plan = bgr.copy()

    # Video bitti: son işlemler (tracker.py)
    T.backfill_confirmed_tracks(kayitlar, isleyici.takipci)
    T.estimate_gaps(kayitlar)

    def masa_maskesi(f):
        """f karesinden önceki en son bulunan masa maskesi."""
        onceki = [m for k, m in masalar if k <= f]
        return onceki[-1] if onceki else (masalar[0][1] if masalar else None)

    sekmeler = T.detect_bounces(kayitlar, masa_maskesi)
    ozet = T.summarize(kayitlar, sekmeler, fps, toplam_ms / max(1, len(kayitlar)))
    ozet.update(video=video.stem, yontem=yontem)

    # Etiketlerle değerlendirme (Yavuz'un etiketleri; çapraz kontrol düzeltmeleri dahil)
    etiket = D.etiketleri_oku(video.stem)
    if etiket:
        ozet.update(D.konum_metrikleri(kayitlar, etiket))
        sm = D.sekme_metrikleri([b["frame"] for b in sekmeler], etiket)
        if sm:
            ozet.update(sm)
    kontrol = D.capraz_kontrol_ozeti(video.stem)
    if kontrol:
        ozet.update(kontrol)

    if cikti is not None:
        cikti.mkdir(parents=True, exist_ok=True)
        T.save_records(kayitlar, fps, str(cikti / "yorunge.csv"))
        T.save_bounces(sekmeler, fps, str(cikti / "sekmeler.csv"))
        T.save_json(ozet, str(cikti / "ozet.json"))
        if arka_plan is not None:
            T.trajectory_image(arka_plan, kayitlar, sekmeler, str(cikti / "yorunge.png"))
        if ara_goruntu is not None:
            ara_ciktilari_kaydet(ara_goruntu, cikti / "ara_ciktilar")
        basarisiz_ornekleri_kaydet(video, kayitlar, etiket, cikti / "basarisiz_ornekler", isik, gurultu)
        if video_yaz:
            isaretli_video_yaz(video, cikti / "isaretli.mp4", kayitlar, sekmeler, fps, isik, gurultu)
    return ozet


def ara_ciktilari_kaydet(ara_goruntu, klasor: Path) -> None:
    """
    Rapor için bir karenin bütün ara adımlarını kaydeder (ayrı PNG'ler + tek pano):
    1 orijinal -> 2 gri+blur -> 3 üç kare farkı (4 kat parlatılmış) -> 4 eşiklenmiş ->
    5 hareket maskesi -> 6 renk maskesi -> 7 birleşik maske -> 8 kontur adayları (alan, dairesellik).
    """
    bgr, ara = ara_goruntu
    klasor.mkdir(parents=True, exist_ok=True)
    sira = [("1_orijinal", bgr), ("2_gri_blur", ara["gray_blur"]),
            ("3_uc_kare_farki", cv2.convertScaleAbs(ara["raw_diff"], alpha=4)),
            ("4_esiklenmis", ara["thresholded"]), ("5_hareket_maskesi", ara["clean_mask"])]
    if "renk_maskesi" in ara:
        sira.append(("6_renk_maskesi", ara["renk_maskesi"]))
    sira.append(("7_birlesik_maske", ara["son_maske"]))
    aday = bgr.copy()
    for c in ara["adaylar"]:
        cv2.circle(aday, (int(c.x), int(c.y)), 16, (0, 255, 0), 2)
        cv2.putText(aday, f"A={c.area:.0f} C={c.circularity:.2f}", (int(c.x) + 18, int(c.y)),
                    0, 0.5, (0, 255, 0), 1)
    sira.append(("8_kontur_adaylari", aday))
    paneller = []
    for ad, g in sira:
        cv2.imwrite(str(klasor / f"{ad}.png"), g)
        g3 = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR) if g.ndim == 2 else g
        k = cv2.resize(g3, (480, 270))
        cv2.putText(k, ad, (8, 22), 0, 0.6, (0, 255, 255), 2)
        paneller.append(k)
    while len(paneller) % 2:
        paneller.append(np.zeros_like(paneller[0]))
    pano = np.vstack([np.hstack(paneller[i:i + 2]) for i in range(0, len(paneller), 2)])
    cv2.imwrite(str(klasor / "pano.jpg"), pano)


def basarisiz_ornekleri_kaydet(video: Path, kayitlar, etiket, klasor: Path, isik, gurultu,
                               adet: int = 4) -> None:
    """
    Hata analizi için başarısız kareleri kaydeder.

    Etiket varsa: top görünür etiketli olduğu hâlde bulunamayan veya 15 px'ten uzakta bulunan
    kareler (etiket yeşil, tahmin kırmızı çizilir). Etiket yoksa: oyun sürerken (iki tespit
    arasında 5-30 karelik) görünmeyen aralıkların ortasındaki kareler.
    """
    tahmin = {r["frame"]: r for r in kayitlar}
    secilen = []
    if etiket:
        for k, e in sorted(etiket.items()):
            r = tahmin.get(k)
            if r is None or not e["gorunur"]:
                continue
            if r["x"] is None or np.hypot(r["x"] - e["x"], r["y"] - e["y"]) > D.TOL_PX:
                secilen.append(k)
    else:
        bas = None
        for i, r in enumerate(kayitlar):
            if r["status"] == T.INVISIBLE:
                bas = i if bas is None else bas
            else:
                if bas is not None and bas > 0 and 5 <= i - bas <= 30:
                    secilen.append(kayitlar[(bas + i) // 2]["frame"])
                bas = None
    if not secilen:
        return
    secilen = [secilen[int(k)] for k in np.linspace(0, len(secilen) - 1, min(adet, len(secilen)))]
    klasor.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video))
    rng = np.random.default_rng(0)
    for f in secilen:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, kare = cap.read()
        if not ok:
            continue
        kare = zorlastir(kare, isik, gurultu, rng)
        if etiket and f in etiket and etiket[f]["gorunur"]:
            cv2.circle(kare, (int(etiket[f]["x"]), int(etiket[f]["y"])), 16, (0, 255, 0), 2)
        r = tahmin.get(f)
        if r and r["x"] is not None:
            cv2.circle(kare, (int(r["x"]), int(r["y"])), 16, (0, 0, 255), 2)
        cv2.putText(kare, f"kare {f}: yesil=etiket, kirmizi=tahmin" if etiket else f"kare {f}: TOP BULUNAMADI",
                    (12, 32), 0, 0.9, (0, 0, 255), 2)
        cv2.imwrite(str(klasor / f"kare_{f:05d}.jpg"), kare)
    cap.release()


def isaretli_video_yaz(video: Path, yol: Path, kayitlar, sekmeler, fps, isik, gurultu) -> None:
    """Her kareye izi, durumu ve sekmeleri çizerek yeni bir mp4 yazar (tracker.draw_overlay)."""
    indeks = {r["frame"]: i for i, r in enumerate(kayitlar)}
    sekme_kare = {b["frame"]: b for b in sekmeler}
    cap = cv2.VideoCapture(str(video))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    yazici = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    rng = np.random.default_rng(0)
    son = max(indeks, default=-1)
    kare_no = -1
    while True:
        ok, kare = cap.read()
        kare_no += 1
        if not ok or kare_no > son + 1:
            break
        kare = zorlastir(kare, isik, gurultu, rng)
        if kare_no in indeks:
            T.draw_overlay(kare, kayitlar, indeks[kare_no], sekme_kare, fps)
        yazici.write(kare)
    yazici.release()
    cap.release()


# =============================================================================
# [ÜYE 3 - BİLAL] Canlı (gerçek zamanlı) yörünge gösterimi
# =============================================================================
def canli_goster(video: Path, yontem: str, goster: bool = True, max_kare: int | None = None) -> dict:
    """
    Videoyu kare kare işlerken sonucu anında pencerede gösterir (video hızında, 30 fps).

    Canlı modda yalnızca o ana kadarki kareler bilinir; bu yüzden:
      - kısa boşluk kestirimi yerine takipçinin tahmini konumu ("TAKIP (tahmin)") gösterilir,
      - sekme kararı için sonraki 3 kare gerektiğinden sekme ~0.1 sn gecikmeyle işaretlenir.
    Tuşlar: BOŞLUK = duraklat/devam, Q veya ESC = çık.
    goster=False: pencere açmadan çalışır (test için). Dönüş: {"kare", "ort_islem_ms", "sekme"}.
    """
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(f"Video açılamadı: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    isleyici = Isleyici(yontem)
    iz = deque(maxlen=int(fps * 0.7))           # son ~0.7 sn'lik konumlar (çizilen kuyruk)
    son_kayitlar = deque(maxlen=15)              # çevrim içi sekme kararı için son kayıtlar
    sekmeler, gosterilen_sekme = {}, None
    masa = None
    okunan, toplam_ms = 0, 0.0
    pencere = "Canli yorunge - " + video.stem
    if goster:
        cv2.namedWindow(pencere, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(pencere, 1280, 720)
    duraklat = False
    t_kare = time.perf_counter()
    while True:
        if not duraklat:
            t_kare = time.perf_counter()
            ok, kare = cap.read()
            if not ok or (max_kare is not None and okunan >= max_kare):
                break
            if okunan % 150 == 0:  # masa 5 sn'de bir yeniden bulunur
                m = T.estimate_table_mask(kare)
                if m is not None:
                    masa = m
            okunan += 1
            t0 = time.perf_counter()
            sonuc = isleyici.isle(kare)
            toplam_ms += (time.perf_counter() - t0) * 1000.0
            if sonuc is None:
                continue
            idx, bgr, kayit, _ = sonuc
            gorsel = bgr.copy()
            # Durum: tespit / takip ediliyor (tahmin) / görünmüyor
            tid = kayit["track_id"]
            iz_nesnesi = next((t for t in isleyici.takipci.tracks if t.track_id == tid), None)
            if kayit["status"] == T.DETECTED:
                konum, renk, yazi = (kayit["x"], kayit["y"]), (0, 220, 0), "TOP"
            elif iz_nesnesi is not None:
                konum, renk, yazi = iz_nesnesi.predict(idx), (255, 0, 255), "TAKIP (tahmin)"
            else:
                konum, renk, yazi = None, (0, 0, 255), "TOP GORUNMUYOR"
            iz.append((idx, konum, kayit["status"] == T.DETECTED))
            # Çevrim içi sekme: son 15 kayıt üzerinde aynı kural (3 kare gecikmeli)
            son_kayitlar.append(dict(kayit))
            for b in T.detect_bounces(list(son_kayitlar), masa):
                if b["frame"] not in sekmeler:
                    sekmeler[b["frame"]] = b
                    gosterilen_sekme = (idx, b)
            # Çizim: kuyruk, top dairesi, sekme, bilgi yazıları
            onceki = None
            for _, p, tespit in iz:
                if p is None:
                    onceki = None
                    continue
                p = (int(p[0]), int(p[1]))
                if onceki is not None:
                    cv2.line(gorsel, onceki, p, (0, 255, 255) if tespit else (255, 0, 255), 3, cv2.LINE_AA)
                onceki = p
            if konum is not None:
                cv2.circle(gorsel, (int(konum[0]), int(konum[1])), 15, renk, 2, cv2.LINE_AA)
            if gosterilen_sekme and idx - gosterilen_sekme[0] < int(0.5 * fps):
                b = gosterilen_sekme[1]
                cv2.circle(gorsel, (int(b["x"]), int(b["y"])), 20, (0, 140, 255), 3, cv2.LINE_AA)
                cv2.putText(gorsel, "SEKME", (int(b["x"]) + 22, int(b["y"])), 0, 0.8, (0, 140, 255), 2)
            islem_ms = toplam_ms / max(1, okunan)
            for k, s in enumerate([f"{idx / fps:6.2f} sn   {yazi}",
                                   f"yontem: {yontem}   islem: {islem_ms:.1f} ms/kare   sekme: {len(sekmeler)}",
                                   "BOSLUK=duraklat  Q=cik"]):
                cv2.putText(gorsel, s, (12, 34 + 30 * k), 0, 0.8, (0, 0, 0), 5, cv2.LINE_AA)
                cv2.putText(gorsel, s, (12, 34 + 30 * k), 0, 0.8, renk if k == 0 else (255, 255, 255), 2, cv2.LINE_AA)
            if goster:
                cv2.imshow(pencere, gorsel)
        if not goster:
            continue
        # Video hızında oynat: bu karede harcanan süreyi kare süresinden (33 ms) düş
        bekle = 1 if duraklat else max(1, int(1000 / fps - (time.perf_counter() - t_kare) * 1000))
        tus = cv2.waitKey(bekle) & 0xFF
        if tus in (ord("q"), ord("Q"), 27):
            break
        if tus == 32:
            duraklat = not duraklat
        if cv2.getWindowProperty(pencere, cv2.WND_PROP_VISIBLE) < 1:
            break
    cap.release()
    if goster:
        cv2.destroyAllWindows()
    return {"kare": okunan, "ort_islem_ms": round(toplam_ms / max(1, okunan), 2), "sekme": len(sekmeler)}


# =============================================================================
# [ÜYE 3 - BİLAL] Metrik tablosu
# =============================================================================
TABLO_SUTUN = ["video", "yontem", "kare_sayisi", "tespit_orani", "konum_bilinen_oran", "gorunmuyor",
               "ort_aday_sayisi", "farkli_iz_sayisi", "sekme_sayisi", "ms_kare",
               "etiketli_kare", "kesinlik", "duyarlilik", "F1", "ort_piksel_hatasi",
               "medyan_piksel_hatasi", "gorunmeyen_kare_dogrulugu", "sekme_kesinlik",
               "sekme_duyarlilik", "uyum_orani"]


def tablo_yaz(satirlar: list, klasor: Path, ad: str = "metrikler") -> None:
    """Satırları .csv ve .md tablo olarak yazar (hiç değeri olmayan sütunlar atlanır)."""
    klasor.mkdir(parents=True, exist_ok=True)
    sutun = [c for c in TABLO_SUTUN if any(s.get(c) is not None for s in satirlar)]
    sutun += [c for c in satirlar[0] if c not in sutun and c in ("isik", "gurultu", "hareket_esik", "dairesellik_min")]
    with open(klasor / f"{ad}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sutun, extrasaction="ignore")
        w.writeheader()
        w.writerows(satirlar)
    with open(klasor / f"{ad}.md", "w", encoding="utf-8") as f:
        f.write("| " + " | ".join(sutun) + " |\n|" + "---|" * len(sutun) + "\n")
        for s in satirlar:
            f.write("| " + " | ".join("" if s.get(c) is None else str(s.get(c)) for c in sutun) + " |\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kume", choices=["gelistirme", "test", "hepsi"], default="hepsi")
    ap.add_argument("--video", nargs="*", help="küme yerine belirli video(lar) veya klip(ler)")
    ap.add_argument("--yontem", choices=list(YONTEMLER), default=SECILEN_YONTEM)
    ap.add_argument("--sonuc", type=Path, default=PROJE / "results" / "son_cikti")
    ap.add_argument("--isik", type=float, default=1.0, help="dijital parlaklık çarpanı (ek deney)")
    ap.add_argument("--gurultu", type=float, default=0.0, help="Gauss gürültü std (ek deney)")
    ap.add_argument("--max-kare", type=int, default=None)
    ap.add_argument("--video-yaz", action="store_true", help="işaretli videoları da üret")
    ap.add_argument("--canli", action="store_true",
                    help="yörüngeyi gerçek zamanlı pencerede göster (dosya yazmaz)")
    a = ap.parse_args()

    videolar = a.video or {"gelistirme": GELISTIRME, "test": TEST, "hepsi": GELISTIRME + TEST}[a.kume]
    if a.canli:
        for v in videolar:
            print(f"Canlı gösterim: {v}  (BOŞLUK=duraklat, Q=çık)", flush=True)
            print("  ", canli_goster(video_bul(v), a.yontem, max_kare=a.max_kare))
        return
    satirlar = []
    for v in videolar:
        yol = video_bul(v)
        print(f"İşleniyor: {yol.name}  (yöntem: {a.yontem})", flush=True)
        ozet = videoyu_isle(yol, a.yontem, a.sonuc / yol.stem, a.isik, a.gurultu, a.max_kare,
                            a.video_yaz, ara_kare=min(300, (a.max_kare or 10 ** 9) // 2))
        satirlar.append(ozet)
        print("  " + ", ".join(f"{k}={ozet[k]}" for k in TABLO_SUTUN[2:] if ozet.get(k) is not None),
              flush=True)
    tablo_yaz(satirlar, a.sonuc)
    print(f"Metrik tablosu: {a.sonuc / 'metrikler.md'}")


if __name__ == "__main__":
    main()
