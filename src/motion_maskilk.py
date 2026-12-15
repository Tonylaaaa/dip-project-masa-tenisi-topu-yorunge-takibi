"""
motion_mask.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Hareket Analizi ve Ön İşleme Modülü

Bu modül, sabit kamera ile çekilmiş videolarda hareketli bölgeleri izole etmek için
klasik görüntü işleme tabanlı kare farkı (frame differencing) yöntemlerini uygular.
Hiçbir makine öğrenmesi veya derin öğrenme modeli içermez.
"""

import argparse
import os
import time
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


def _ensure_odd(value: int) -> int:
    """Çekirdek (kernel) boyutlarının tek sayı olmasını garanti eder."""
    value = max(1, int(value))
    return value if value % 2 == 1 else value + 1


class MotionMaskExtractor:
    """
    Ardışık video karelerinden ikili (binary) hareket maskesi üreten sınıf.

    Desteklenen Yöntemler:
        - 'two_frame'  : Ardışık iki kare farkı (|I_t - I_{t-1}|).
                         Hızlı ve gecikmesizdir; HSV maskesi ile birleştirildiğinde etkilidir.
        - 'three_frame': Üç kare farkı (|I_t - I_{t-1}| AND |I_{t-1} - I_{t-2}|).
                         Hayalet iz (ghosting) ve arka plan hareketlerini eler.
        - 'static_bg'  : Sabit referans arka plan farkı (|I_t - I_bg|).
                         Sabit tripod çekimlerinde yavaş hareket eden topta tam doluluk sağlar.
    """

    VALID_METHODS = ("two_frame", "three_frame", "static_bg")

    def __init__(
        self,
        method: str = "three_frame",
        blur_ksize: int = 5,
        thresh_val: int = 20,
        open_ksize: int = 1,
        close_ksize: int = 11,
        bg_init_frames: int = 5,
        bg_alpha: float = 0.0,
    ) -> None:
        """
        Hareket maskesi çıkarıcıyı yapılandırır.

        Parametreler:
            method (str): Kullanılacak kare farkı yöntemi
                ('two_frame', 'three_frame', 'static_bg').
            blur_ksize (int): Ön işlemede kullanılacak Gaussian bulanıklaştırma
                çekirdek boyutu (tek sayı olmalıdır, örn. 3, 5, 7). Sensör gürültüsünü bastırır.
            thresh_val (int): Mutlak piksel farkı eşik değeri (0-255).
                Hızlı vuruşlarda topu kaçırmamak için varsayılan 20 olarak ayarlanmıştır.
            open_ksize (int): Morfolojik açma (opening) çekirdek boyutu.
                1 verildiğinde erozyon uygulanmaz; küçük top maskesinin erimesi önlenir.
            close_ksize (int): Morfolojik kapama (closing) çekirdek boyutu (tek sayı).
                Hızlı harekette (motion blur) parçalanan top piksellerini birleştirip
                dairesel (circular) form kazandırır.
            bg_init_frames (int): 'static_bg' yönteminde başlangıç arka plan modelini
                oluşturmak için medyanı alınacak ilk kare sayısı.
            bg_alpha (float): 'static_bg' yönteminde yavaş ışık değişimlerine uyum için
                arka plan güncelleme katsayısı (0.0 = tamamen sabit arka plan).
        """
        if method not in self.VALID_METHODS:
            raise ValueError(
                f"Geçersiz yöntem: '{method}'. Seçenekler: {self.VALID_METHODS}"
            )

        self.method = method
        self.blur_ksize = _ensure_odd(blur_ksize)
        self.thresh_val = int(np.clip(thresh_val, 0, 255))
        self.open_ksize = max(1, int(open_ksize))
        self.close_ksize = _ensure_odd(close_ksize)
        self.bg_init_frames = max(1, int(bg_init_frames))
        self.bg_alpha = float(np.clip(bg_alpha, 0.0, 1.0))

        # open_ksize > 1 ise eliptik açma çekirdeği oluştur, değilse atla
        self.open_kernel = (
            cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE,
                (_ensure_odd(self.open_ksize), _ensure_odd(self.open_ksize)),
            )
            if self.open_ksize > 1
            else None
        )
        # Kapama çekirdeği: topun dairesel kontur yapısını korumak için eliptik seçilir
        self.close_kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (self.close_ksize, self.close_ksize)
        )

        # Dahili durum tamponları
        self._prev_gray_1: Optional[np.ndarray] = None  # I_{t-1}
        self._prev_gray_2: Optional[np.ndarray] = None  # I_{t-2}
        self._bg_buffer: List[np.ndarray] = []
        self._bg_model: Optional[np.ndarray] = None

    def reset(self) -> None:
        """Yeni bir video işlenmeden önce kare geçmişini ve arka plan modelini sıfırlar."""
        self._prev_gray_1 = None
        self._prev_gray_2 = None
        self._bg_buffer.clear()
        self._bg_model = None

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        BGR renkli kareyi gri tonlamaya çevirir ve Gaussian Blur ile yumuşatır.

        Parametreler:
            frame (np.ndarray): OpenCV ile okunan BGR formatında görüntü karesi.

        Dönüş:
            np.ndarray: Ön işlemden geçmiş tek kanallı (uint8) gri görüntü.
        """
        if frame.ndim == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame.copy()

        blurred = cv2.GaussianBlur(gray, (self.blur_ksize, self.blur_ksize), 0)
        return blurred

    def apply_morphology(self, binary_mask: np.ndarray) -> np.ndarray:
        """
        Top maskesini eritmeden gürültüleri temizler ve kopuk top bölgelerini birleştirir.

        Parametreler:
            binary_mask (np.ndarray): Eşikleme sonrası elde edilen 0-255 ikili maske.

        Dönüş:
            np.ndarray: Morfolojik olarak iyileştirilmiş ikili maske (uint8).
        """
        processed = binary_mask
        if self.open_kernel is not None:
            processed = cv2.morphologyEx(processed, cv2.MORPH_OPEN, self.open_kernel)

        closed = cv2.morphologyEx(processed, cv2.MORPH_CLOSE, self.close_kernel)
        return closed

    def _compute_raw_diff(self, gray: np.ndarray) -> np.ndarray:
        """Seçilen yönteme göre ham mutlak fark görüntüsünü hesaplar."""
        if self.method == "two_frame":
            if self._prev_gray_1 is None:
                return np.zeros_like(gray, dtype=np.uint8)
            return cv2.absdiff(gray, self._prev_gray_1)

        if self.method == "three_frame":
            if self._prev_gray_1 is None or self._prev_gray_2 is None:
                return np.zeros_like(gray, dtype=np.uint8)
            diff_recent = cv2.absdiff(gray, self._prev_gray_1)
            diff_older = cv2.absdiff(self._prev_gray_1, self._prev_gray_2)
            # İki fark görüntüsünün kesişimi (bitwise_and) hayalet izi eler
            return cv2.bitwise_and(diff_recent, diff_older)

        # method == "static_bg"
        if self._bg_model is None:
            self._bg_buffer.append(gray.astype(np.float32))
            if len(self._bg_buffer) >= self.bg_init_frames:
                self._bg_model = np.median(
                    np.stack(self._bg_buffer, axis=0), axis=0
                ).astype(np.uint8)
                self._bg_buffer.clear()
            else:
                temp_bg = self._bg_buffer[0].astype(np.uint8)
                return cv2.absdiff(gray, temp_bg)

        diff = cv2.absdiff(gray, self._bg_model)

        if self.bg_alpha > 0.0:
            self._bg_model = cv2.addWeighted(
                gray, self.bg_alpha, self._bg_model, 1.0 - self.bg_alpha, 0
            )

        return diff

    def process_frame(
        self, frame: np.ndarray, return_intermediate: bool = False
    ) -> np.ndarray | Tuple[np.ndarray, Dict[str, np.ndarray]]:
        """
        Tek bir video karesinden hareket maskesi üretir.

        Parametreler:
            frame (np.ndarray): Giriş BGR karesi.
            return_intermediate (bool): True verilirse raporlama ve hata analizi için
                ara işlem görüntülerini döndürür.

        Dönüş:
            np.ndarray veya (np.ndarray, dict):
                - clean_mask: Hareketli pikseller 255, arka plan 0 olan uint8 maske.
                - intermediate (opsiyonel): Ara aşama görüntüleri sözlüğü.
        """
        gray = self.preprocess_frame(frame)
        raw_diff = self._compute_raw_diff(gray)
        _, thresh_mask = cv2.threshold(
            raw_diff, self.thresh_val, 255, cv2.THRESH_BINARY
        )
        clean_mask = self.apply_morphology(thresh_mask)

        # Kare geçmişini güncelle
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
        Kayıtlı video analizinde 1 karelik zaman gecikmesini (lag) ortadan kaldırmak için
        merkezli 3 kare farkı (|I_{t+1} - I_t| AND |I_t - I_{t-1}|) hesaplar.

        Parametreler:
            prev_frame (np.ndarray): t-1 anındaki BGR karesi.
            curr_frame (np.ndarray): t anındaki (hedef) BGR karesi.
            next_frame (np.ndarray): t+1 anındaki BGR karesi.

        Dönüş:
            np.ndarray: Tam olarak t karesindeki top konumunu veren ikili hareket maskesi.
        """
        g_prev = self.preprocess_frame(prev_frame)
        g_curr = self.preprocess_frame(curr_frame)
        g_next = self.preprocess_frame(next_frame)

        diff_forward = cv2.absdiff(g_next, g_curr)
        diff_backward = cv2.absdiff(g_curr, g_prev)
        raw_diff = cv2.bitwise_and(diff_forward, diff_backward)

        _, thresh_mask = cv2.threshold(
            raw_diff, self.thresh_val, 255, cv2.THRESH_BINARY
        )
        return self.apply_morphology(thresh_mask)


def run_comparative_experiment(
    video_path: str,
    save_dir: str = "results/motion_improved",
    thresh_val: int = 20,
    blur_ksize: int = 5,
    open_ksize: int = 1,
    close_ksize: int = 11,
    max_frames: int = 300,
) -> None:
    """
    Aynı geliştirme videosu üzerinde iyileştirilmiş parametrelerle 'two_frame',
    'three_frame' ve 'static_bg' yöntemlerini karşılaştırır ve çıktıları kaydeder.
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video dosyası bulunamadı: {video_path}")

    os.makedirs(save_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)

    extractors = {
        "two_frame": MotionMaskExtractor(
            method="two_frame",
            blur_ksize=blur_ksize,
            thresh_val=thresh_val,
            open_ksize=3,  # two_frame için ufak gürültüleri temizlemek adına 3 tutulur
            close_ksize=close_ksize,
        ),
        "three_frame": MotionMaskExtractor(
            method="three_frame",
            blur_ksize=blur_ksize,
            thresh_val=thresh_val,
            open_ksize=open_ksize,
            close_ksize=close_ksize,
        ),
        "static_bg": MotionMaskExtractor(
            method="static_bg",
            blur_ksize=blur_ksize,
            thresh_val=thresh_val,
            open_ksize=3,
            close_ksize=close_ksize,
        ),
    }

    stats = {
        name: {"total_ms": 0.0, "active_pixels": [], "candidate_blobs": []}
        for name in extractors
    }

    frame_idx = 0
    saved_samples = 0

    while frame_idx < max_frames:
        ret, frame = cap.read()
        if not ret:
            break

        vis_panels = []
        orig_small = cv2.resize(frame, (480, 270))
        cv2.putText(
            orig_small,
            f"Orijinal (Kare {frame_idx})",
            (10, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        vis_panels.append(orig_small)

        for name, ext in extractors.items():
            t0 = time.perf_counter()
            mask = ext.process_frame(frame)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0

            num_labels, _, _, _ = cv2.connectedComponentsWithStats(mask)
            blob_count = max(0, num_labels - 1)

            stats[name]["total_ms"] += elapsed_ms
            stats[name]["active_pixels"].append(int(np.count_nonzero(mask)))
            stats[name]["candidate_blobs"].append(blob_count)

            mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            mask_small = cv2.resize(mask_bgr, (480, 270))
            cv2.putText(
                mask_small,
                f"{name} | Aday: {blob_count}",
                (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )
            vis_panels.append(mask_small)

        if frame_idx > 5 and frame_idx % 30 == 0 and saved_samples < 8:
            top_row = np.hstack((vis_panels[0], vis_panels[1]))
            bottom_row = np.hstack((vis_panels[2], vis_panels[3]))
            grid = np.vstack((top_row, bottom_row))
            out_file = os.path.join(save_dir, f"karsilastirma_kare_{frame_idx:04d}.png")
            cv2.imwrite(out_file, grid)
            saved_samples += 1

        frame_idx += 1

    cap.release()

    print(f"\n=== İyileştirilmiş Kare Farkı Karşılaştırması ({frame_idx} kare) ===")
    print(
        f"Parametreler: blur={blur_ksize}, thresh={thresh_val}, "
        f"open={open_ksize}, close={close_ksize}\n"
    )
    print(
        f"{'Yöntem':<14} | {'Ort. Süre (ms)':<15} | {'Ort. Beyaz Piksel':<18} | {'Ort. Aday Sayısı':<16}"
    )
    print("-" * 72)
    for name, data in stats.items():
        avg_ms = data["total_ms"] / max(1, frame_idx)
        avg_px = np.mean(data["active_pixels"]) if data["active_pixels"] else 0.0
        avg_blobs = np.mean(data["candidate_blobs"]) if data["candidate_blobs"] else 0.0
        print(f"{name:<14} | {avg_ms:<15.2f} | {avg_px:<18.1f} | {avg_blobs:<16.2f}")
    print(f"\nKarşılaştırma görselleri kaydedildi: {save_dir}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="İyileştirilmiş kare farkı yöntemlerini karşılaştırma aracı."
    )
    parser.add_argument(
        "--video", type=str, required=True, help="Geliştirme videosunun dosya yolu."
    )
    parser.add_argument(
        "--save-dir",
        type=str,
        default="results/motion_improved",
        help="Çıktı görsellerinin kaydedileceği klasör.",
    )
    parser.add_argument(
        "--thresh", type=int, default=20, help="Fark eşik değeri (0-255)."
    )
    parser.add_argument(
        "--blur", type=int, default=5, help="Gaussian blur çekirdek boyutu (tek sayı)."
    )
    parser.add_argument(
        "--open", type=int, default=1, help="Açma (opening) çekirdek boyutu (1 = kapalı)."
    )
    parser.add_argument(
        "--close", type=int, default=11, help="Kapama (closing) çekirdek boyutu (tek sayı)."
    )
    args = parser.parse_args()

    run_comparative_experiment(
        video_path=args.video,
        save_dir=args.save_dir,
        thresh_val=args.thresh,
        blur_ksize=args.blur,
        open_ksize=args.open,
        close_ksize=args.close,
    )