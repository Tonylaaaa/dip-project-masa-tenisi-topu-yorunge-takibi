"""
motion_mask.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Hareket Analizi ve Ön İşleme Modülü

=============================================================================
DOSYANIN BÖLÜMLERİ
    [ÜYE 1 - ENSAR]  MotionMaskExtractor
                     Gri ton + Gaussian blur ön işleme; iki kare / üç kare / sabit arka
                     plan farkı; eşikleme; morfolojik açma-kapama. (Ensar'ın kodu; mantığı
                     değiştirilmedi, yalnızca açıklayıcı yorumlar eklendi.)
    [ÜYE 3 - BİLAL]  CenteredMotionMask
                     4 parça video akışında Ensar'ın sınıfını kullanan yardımcı sınıf: her
                     kareyi yalnızca bir kez ön işleyip merkezli üç kare farkını üretir.
=============================================================================

Ne işe yarar?
    Sabit kamerada arka plan (duvar, masa, klima) kareden kareye değişmez; değişen pikseller
    hareket eden nesnelere (top, oyuncular, raket) aittir. "Kare farkı" bu değişen pikselleri
    bulur. Çıktı, hareketli piksellerin 255 (beyaz), duran piksellerin 0 (siyah) olduğu ikili
    bir maskedir. Bu maske daha sonra 2. üyenin renk maskesiyle birleştirilir ve 3. üyenin
    kontur analizine verilir.

4 parça video uyarlaması:
    Ensar'ın ilk denemesi birleşik (tek parça) video üzerindeydi. Projede artık 4 parça video
    (part1_yavas, part2_hizli, part3_hizli, part4_son) kullanılıyor. Ensar'ın karşılaştırma
    deneyi (run_comparative_experiment) 4 videonun geliştirme kümesinde çalışacak şekilde
    deneyler.py içine (Deney 1) taşındı. Bu dosyada yalnızca maske üretimi kaldı.

Hiçbir makine öğrenmesi veya derin öğrenme modeli içermez.
"""

from collections import deque
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


# =============================================================================
# [ÜYE 1 - ENSAR] Hareket analizi ve ön işleme
# =============================================================================
def _ensure_odd(value: int) -> int:
    """
    Çekirdek (kernel) boyutunun tek sayı olmasını garanti eder.

    Gaussian blur ve morfolojik çekirdeklerin bir "merkez" pikseli olması gerekir; bu
    yalnızca tek boyutlu (3, 5, 7, ...) çekirdeklerde mümkündür. Çift sayı verilirse bir
    artırılır (ör. 4 -> 5). En küçük değer 1'dir.
    """
    value = max(1, int(value))
    return value if value % 2 == 1 else value + 1


class MotionMaskExtractor:
    """
    Ardışık video karelerinden ikili (binary) hareket maskesi üreten sınıf.

    Desteklenen yöntemler:
        'two_frame'   : İki kare farkı  D = |I_t - I_{t-1}|
                        En basit ve hızlı yöntemdir. Dezavantajı: hareketli nesne hem eski
                        hem yeni konumunda iz bırakır ("hayalet" / ghosting), top iki kez görünür.
        'three_frame' : Üç kare farkı   D = |I_t - I_{t-1}| AND |I_{t-1} - I_{t-2}|
                        İki farkın ortak (kesişen) pikselleri alınır. Hayalet izler yalnızca
                        bir farkta bulunduğu için kesişimde silinir.
        'static_bg'   : Sabit arka plan farkı  D = |I_t - I_bg|
                        İlk birkaç karenin medyanı arka plan kabul edilir. Kamera ve sahne
                        tamamen sabitse yavaş topu da bütün hâlinde bulur; fakat kamera
                        oynarsa veya oyuncular baştan beri kadrajdaysa bozulur.

    Bilinen sınırlar (Deney 1 ve main.py yorumlarına göre):
        - Ölçüler yalnızca beyaz piksel / bileşen sayısıdır; topun yakalanıp yakalanmadığını
          tek başına göstermez (doğruluk Deney 3'te, tüm hat için ölçülür).
        - static_bg Deney 1'de çok büyük beyaz alan üretti. main.py'deki yoruma göre kamera
          elde tutuluyor ve hafif kayıyor; sabit arka plan varsayımı bu yüzden bozulmuş
          olabilir. Bu neden ayrıca doğrulanmadı.

    Not: Bu sınıfın process_frame() yöntemi, üç kare farkında t-1 anındaki kareye ait maskeyi
    üretir (1 kare gecikme). Gecikmesiz (merkezli) hâli extract_zero_lag_three_frame() ve
    aşağıdaki CenteredMotionMask sınıfıdır.
    """

    VALID_METHODS = ("two_frame", "three_frame", "static_bg")
    # İki fark görüntüsünün birleştirilme şekli (yalnızca three_frame / merkezli yöntem):
    #   "bitwise": cv2.bitwise_and (varsayılan; tüm deneyler bu hâliyle çalıştırıldı)
    #   "min"    : cv2.min -> "iki fark da eşiğin üstünde" koşuluyla birebir aynı (mantıksal AND)
    VALID_AND_MODES = ("bitwise", "min")

    def __init__(
        self,
        method: str = "three_frame",
        blur_ksize: int = 5,
        thresh_val: int = 20,
        open_ksize: int = 1,
        close_ksize: int = 11,
        bg_init_frames: int = 5,
        bg_alpha: float = 0.0,
        and_mode: str = "bitwise",
    ) -> None:
        """
        Hareket maskesi çıkarıcıyı yapılandırır.

        Parametreler:
            method (str): Kullanılacak kare farkı yöntemi ('two_frame', 'three_frame', 'static_bg').
            blur_ksize (int): Gaussian bulanıklaştırma çekirdeği (tek sayı; 5 -> 5x5).
                Kameranın sensör gürültüsü her karede birkaç piksellik rastgele titreşim
                üretir; bulanıklaştırma olmadan bu titreşim "hareket" sanılırdı.
            thresh_val (int): Mutlak fark eşiği (0-255). Farkı bu değerden büyük pikseller
                hareketli kabul edilir. Deney 4'te (hibrit_lab, geliştirme kümesi) 10 / 20 / 30
                karşılaştırıldı: 10 F1'i belirgin düşürdü (~0.42), 30 ile 20 arasındaki fark
                anlamsız çıktı (~0.006); 20 seçildi. Not: bu deney tüm takip hattının F1'ine
                bakar, hareket maskesinin tek başına doğruluğunu ölçmez.
            open_ksize (int): Morfolojik açma çekirdeği. 1 = açma yok. Açma (önce aşındırma,
                sonra genişletme) küçük gürültü noktalarını siler ama küçük topu da eritebilir.
                Bu yüzden three_frame (asıl hat) için kapalı tutuldu; two_frame ve static_bg
                Deney 1'de açma=3 ile çalıştırıldı (gürültüleri çok). three_frame için
                açma=3 ayrıca denenmedi.
            close_ksize (int): Morfolojik kapama çekirdeği (tek sayı). Kapama (önce genişletme,
                sonra aşındırma) hızlı harekette parçalanan top piksellerini tek leke hâline
                getirir; 11x11 eliptik çekirdek topun yuvarlak biçimini korur.
            bg_init_frames (int): 'static_bg' için arka plan modelini oluşturan kare sayısı
                (bu karelerin piksel bazında medyanı alınır).
            bg_alpha (float): 'static_bg' arka plan güncelleme katsayısı. 0 = arka plan sabit;
                >0 ise her karede arka plan yavaşça yeni kareye doğru güncellenir (ışık değişimi).
            and_mode (str): 'three_frame' ve extract_zero_lag_three_frame() için iki farkın
                birleştirilmesi. 'bitwise' (varsayılan, mevcut sonuçlarla aynı) veya 'min'
                (eşiklemeden sonra tam "ikisi de büyük" koşulu; bitwise'ın kayıplarını önler).
                Not: CenteredMotionMask kendi bitwise_and'ini kullanır; ana hatta 'min'
                kullanmak için orası da güncellenmelidir.
        """
        if method not in self.VALID_METHODS:
            raise ValueError(
                f"Geçersiz yöntem: '{method}'. Seçenekler: {self.VALID_METHODS}"
            )

        self.method = method
        self.blur_ksize = _ensure_odd(blur_ksize)
        self.thresh_val = int(np.clip(thresh_val, 0, 255))  # eşik 0-255 aralığına sınırlanır
        self.open_ksize = max(1, int(open_ksize))
        self.close_ksize = _ensure_odd(close_ksize)
        self.bg_init_frames = max(1, int(bg_init_frames))
        self.bg_alpha = float(np.clip(bg_alpha, 0.0, 1.0))
        if and_mode not in self.VALID_AND_MODES:
            raise ValueError(
                f"Geçersiz and_mode: '{and_mode}'. Seçenekler: {self.VALID_AND_MODES}"
            )
        self.and_mode = and_mode

        # Açma çekirdeği yalnızca open_ksize > 1 ise oluşturulur; aksi hâlde None (açma atlanır).
        self.open_kernel = (
            cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE,
                (_ensure_odd(self.open_ksize), _ensure_odd(self.open_ksize)),
            )
            if self.open_ksize > 1
            else None
        )
        # Kapama çekirdeği eliptiktir: kare çekirdek topu köşeli yapardı, elips yuvarlak bırakır.
        self.close_kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (self.close_ksize, self.close_ksize)
        )

        # Dahili durum: önceki karelerin ön işlenmiş (gri+blur) hâlleri ve arka plan modeli.
        self._prev_gray_1: Optional[np.ndarray] = None  # I_{t-1}
        self._prev_gray_2: Optional[np.ndarray] = None  # I_{t-2}
        self._bg_buffer: List[np.ndarray] = []          # static_bg başlangıç kareleri
        self._bg_model: Optional[np.ndarray] = None     # static_bg arka plan görüntüsü

    def reset(self) -> None:
        """Yeni bir video işlenmeden önce kare geçmişini ve arka plan modelini sıfırlar."""
        self._prev_gray_1 = None
        self._prev_gray_2 = None
        self._bg_buffer.clear()
        self._bg_model = None

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Ön işleme: BGR renkli kare -> gri ton -> Gaussian blur.

        Gri ton: Kare farkı için renk gerekmez; tek kanal hem 3 kat hızlıdır hem de renk
        kanallarındaki farklı gürültüleri birleştirmez.
        Gaussian blur: Her pikseli komşularının ağırlıklı ortalamasıyla değiştirir; sensör
        gürültüsünü ve sıkıştırma (mp4) bloklarını yumuşatır.

        Parametreler:
            frame (np.ndarray): OpenCV ile okunan BGR formatında görüntü karesi.
        Dönüş:
            np.ndarray: Ön işlemden geçmiş tek kanallı (uint8) gri görüntü.
        """
        if frame.ndim == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame.copy()  # zaten gri ise kopyası kullanılır

        # (k, k) çekirdek, sigma=0 -> OpenCV sigmayı çekirdek boyutundan otomatik hesaplar.
        blurred = cv2.GaussianBlur(gray, (self.blur_ksize, self.blur_ksize), 0)
        return blurred

    def apply_morphology(self, binary_mask: np.ndarray) -> np.ndarray:
        """
        Eşikleme sonrası maskeyi temizler.

        1) (İsteğe bağlı) Açma: tek tük gürültü piksellerini siler.
        2) Kapama: topun içindeki boşlukları ve bulanık topun kopuk parçalarını birleştirir.

        Parametreler:
            binary_mask (np.ndarray): Eşikleme sonrası 0/255 ikili maske.
        Dönüş:
            np.ndarray: Morfolojik olarak iyileştirilmiş ikili maske (uint8).
        """
        processed = binary_mask
        if self.open_kernel is not None:
            processed = cv2.morphologyEx(processed, cv2.MORPH_OPEN, self.open_kernel)

        closed = cv2.morphologyEx(processed, cv2.MORPH_CLOSE, self.close_kernel)
        return closed

    def _combine_diffs(self, diff_a: np.ndarray, diff_b: np.ndarray) -> np.ndarray:
        """
        İki mutlak fark görüntüsünü birleştirir (and_mode'a göre).

        'bitwise': cv2.bitwise_and(a, b)  -> bit bazında; 64 AND 63 = 0 gibi kayıplar olabilir.
        'min'    : cv2.min(a, b)          -> min(a, b) > eşik  <=>  a > eşik VE b > eşik.
        """
        if self.and_mode == "min":
            return cv2.min(diff_a, diff_b)
        return cv2.bitwise_and(diff_a, diff_b)

    def _compute_raw_diff(self, gray: np.ndarray) -> np.ndarray:
        """
        Seçilen yönteme göre ham (eşiklenmemiş) mutlak fark görüntüsünü hesaplar.

        cv2.absdiff(a, b) = |a - b| (piksel bazında, taşma olmadan uint8).
        İlk karelerde yeterli geçmiş yoksa tamamen siyah (sıfır) görüntü döner.
        """
        if self.method == "two_frame":
            if self._prev_gray_1 is None:
                return np.zeros_like(gray, dtype=np.uint8)
            return cv2.absdiff(gray, self._prev_gray_1)

        if self.method == "three_frame":
            if self._prev_gray_1 is None or self._prev_gray_2 is None:
                return np.zeros_like(gray, dtype=np.uint8)
            diff_recent = cv2.absdiff(gray, self._prev_gray_1)               # |I_t - I_{t-1}|
            diff_older = cv2.absdiff(self._prev_gray_1, self._prev_gray_2)   # |I_{t-1} - I_{t-2}|
            # İki fark görüntüsünün kesişimi: hayalet izi eler (iz yalnızca bir farkta var).
            # DİKKAT: bitwise_and gri DEĞERLERE bit bazında uygulanır; sonuç iki değerin
            # küçüğünden büyük olamaz ama çoğu zaman ondan da küçüktür (ör. 64 AND 63 = 0).
            # Yani "iki fark da eşiğin üstünde" koşuluyla birebir aynı değildir; bazı top
            # pikselleri kaybolabilir (21-255 arası eşit olasılıklı değer çiftlerinin ~%27'sinde
            # AND <= 20 çıkar). Mantık bilerek değiştirilmedi: tüm deneyler bu hâliyle çalıştırıldı.
            # Alternatif: and_mode='min' (cv2.min). Gerçek videolarda henüz denenmedi.
            return self._combine_diffs(diff_recent, diff_older)

        # method == "static_bg"
        if self._bg_model is None:
            # Arka plan modeli henüz yok: ilk bg_init_frames kareyi biriktir.
            self._bg_buffer.append(gray.astype(np.float32))
            if len(self._bg_buffer) >= self.bg_init_frames:
                # Piksel bazında medyan: geçici olarak kadraja giren nesneleri (top) dışlar.
                self._bg_model = np.median(
                    np.stack(self._bg_buffer, axis=0), axis=0
                ).astype(np.uint8)
                self._bg_buffer.clear()
            else:
                # Model tamamlanana kadar geçici olarak ilk kare arka plan sayılır.
                temp_bg = self._bg_buffer[0].astype(np.uint8)
                return cv2.absdiff(gray, temp_bg)

        diff = cv2.absdiff(gray, self._bg_model)

        if self.bg_alpha > 0.0:
            # Kayan ortalama ile arka planı yavaşça güncelle: bg = a*I_t + (1-a)*bg
            self._bg_model = cv2.addWeighted(
                gray, self.bg_alpha, self._bg_model, 1.0 - self.bg_alpha, 0
            )

        return diff

    def process_frame(
        self, frame: np.ndarray, return_intermediate: bool = False
    ) -> np.ndarray | Tuple[np.ndarray, Dict[str, np.ndarray]]:
        """
        Tek bir video karesinden hareket maskesi üretir (akış: ön işleme -> fark -> eşik -> morfoloji).

        Parametreler:
            frame (np.ndarray): Giriş BGR karesi.
            return_intermediate (bool): True ise rapor için ara görüntüler de döner.
        Dönüş:
            clean_mask veya (clean_mask, {"gray_blur", "raw_diff", "thresholded", "clean_mask"})
        """
        gray = self.preprocess_frame(frame)
        raw_diff = self._compute_raw_diff(gray)
        # Eşikleme: fark > thresh_val olan pikseller 255, diğerleri 0.
        _, thresh_mask = cv2.threshold(
            raw_diff, self.thresh_val, 255, cv2.THRESH_BINARY
        )
        clean_mask = self.apply_morphology(thresh_mask)

        # Kare geçmişini bir adım kaydır: t-1 -> t-2, t -> t-1
        self._prev_gray_2 = self._prev_gray_1
        self._prev_gray_1 = gray

        if return_intermediate:
            intermediates = {
                "gray_blur": gray,
                "raw_diff": raw_diff,
                "thresholded": thresh_mask,
                "clean_mask": clean_mask,
            }
            return clean_mask, intermediates

        return clean_mask

    def extract_zero_lag_three_frame(
        self,
        prev_frame: np.ndarray,
        curr_frame: np.ndarray,
        next_frame: np.ndarray,
    ) -> np.ndarray:
        """
        Merkezli (gecikmesiz) üç kare farkı:  |I_{t+1} - I_t|  AND  |I_t - I_{t-1}|

        Kayıtlı videoda bir sonraki kare de okunabildiği için hedef kare (t) iki komşusunun
        ortasında tutulur. Böylece maske tam olarak t karesindeki top konumunu verir; normal
        üç kare farkındaki 1 karelik zaman kayması olmaz.

        Parametreler:
            prev_frame, curr_frame, next_frame: t-1, t ve t+1 anlarındaki BGR kareler.
        Dönüş:
            np.ndarray: t karesine ait ikili hareket maskesi.
        """
        g_prev = self.preprocess_frame(prev_frame)
        g_curr = self.preprocess_frame(curr_frame)
        g_next = self.preprocess_frame(next_frame)

        diff_forward = cv2.absdiff(g_next, g_curr)    # t -> t+1 arası değişim
        diff_backward = cv2.absdiff(g_curr, g_prev)   # t-1 -> t arası değişim
        raw_diff = self._combine_diffs(diff_forward, diff_backward)

        _, thresh_mask = cv2.threshold(
            raw_diff, self.thresh_val, 255, cv2.THRESH_BINARY
        )
        return self.apply_morphology(thresh_mask)


# =============================================================================
# [ÜYE 3 - BİLAL] 4 parça video akışı için merkezli (gecikmesiz) üç kare farkı
# =============================================================================
class CenteredMotionMask:
    """
    Ensar'ın extract_zero_lag_three_frame() yöntemiyle AYNI sonucu verir; fark yalnızca hızdadır.

    Neden gerekli?
        extract_zero_lag_three_frame() her çağrıda 3 kareyi baştan gri tona çevirip bulanıklaştırır.
        Video boyunca her kare için çağrıldığında her kare 3 kez ön işlenmiş olur. Bu sınıf son 3
        karenin ön işlenmiş hâllerini bir tamponda (deque) tutar; her yeni kare yalnızca BİR KEZ
        ön işlenir. Eşik, blur ve morfoloji parametreleri Ensar'ın sınıfından okunur.

    Kullanım:
        hm = CenteredMotionMask()
        for kare in video:
            sonuc = hm.push(kare)
            if sonuc is not None:
                kare_no, bgr, maske, ara = sonuc   # maske, ortadaki (t) kareye aittir

    push() ilk iki karede None döner (tampon dolmadı). Sonra her çağrıda bir önceki karenin
    (tamponun ortasındaki karenin) maskesini döndürür; yani çıktı girişten 1 kare geridedir.
    """

    def __init__(self, extractor: Optional[MotionMaskExtractor] = None) -> None:
        # Varsayılan parametreler Ensar'ın iyileştirilmiş ayarlarıdır:
        # blur 5x5, eşik 20, açma yok, kapama 11x11.
        self.ext = extractor or MotionMaskExtractor(
            method="three_frame", blur_ksize=5, thresh_val=20, open_ksize=1, close_ksize=11
        )
        self._buf: deque = deque(maxlen=3)  # (kare_no, bgr, gri_blur); en eski otomatik düşer
        self._count = -1                    # okunan son karenin numarası (0'dan başlar)

    def reset(self) -> None:
        """Yeni video öncesi tamponu boşaltır."""
        self._buf.clear()
        self._count = -1

    def push(self, frame: np.ndarray):
        """
        Yeni kareyi tampona ekler; tampon doluysa ortadaki kare için maske üretir.

        Dönüş:
            None (ilk iki kare) veya (kare_no, bgr_kare, temiz_maske, ara_goruntuler)
        """
        self._count += 1
        self._buf.append((self._count, frame, self.ext.preprocess_frame(frame)))
        if len(self._buf) < 3:
            return None
        # Tampon: [t-1, t, t+1]  -> maske t karesi için üretilir
        (_, _, g_prev), (idx, bgr, g_curr), (_, _, g_next) = self._buf
        raw_diff = cv2.bitwise_and(cv2.absdiff(g_next, g_curr), cv2.absdiff(g_curr, g_prev))
        _, thresh_mask = cv2.threshold(raw_diff, self.ext.thresh_val, 255, cv2.THRESH_BINARY)
        clean = self.ext.apply_morphology(thresh_mask)
        # Rapor için ara görüntüler (results/*/ara_ciktilar/ altına kaydedilir)
        inter = {"gray_blur": g_curr, "raw_diff": raw_diff, "thresholded": thresh_mask,
                 "clean_mask": clean}
        return idx, bgr, clean, inter
