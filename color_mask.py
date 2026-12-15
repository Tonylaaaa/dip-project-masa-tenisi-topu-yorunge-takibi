
"""
2. Üye Modülü: Renk Segmentasyonu ve Maske Birleştirme
- BGR -> HSV ve CIE Lab renk uzayı dönüşümleri
- Beyaz ve turuncu masa tenisi topu için renk eşikleme maskesi üretimi
- Hareket maskesi ile renk maskesinin bitwise_and ve hibrit kurallarla birleştirilmesi 





"""

import argparse
import os
from typing import Dict, Optional, Tuple

import cv2
import numpy as np


DEFAULT_THRESHOLDS: Dict[str, Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int]]]] = {
    "white": {
        "hsv": ((0, 0, 185), (179, 55, 255)),
        "lab": ((190, 118, 118), (255, 138, 138)),
    },
    "orange": {
        "hsv": ((5, 110, 110), (25, 255, 255)),
        "lab": ((110, 138, 145), (245, 200, 215)),
    },
}


def _ensure_binary_mask(mask: np.ndarray, target_shape: Optional[Tuple[int, int]] = None) -> np.ndarray:
    if mask is None:
        raise ValueError("Maske None olamaz.")
    if mask.ndim == 3:
        mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
    if mask.dtype != np.uint8:
        mask = (mask * 255).astype(np.uint8) if mask.max() <= 1 else np.clip(mask, 0, 255).astype(np.uint8)
    if target_shape is not None and mask.shape[:2] != target_shape:
        mask = cv2.resize(mask, (target_shape[1], target_shape[0]), interpolation=cv2.INTER_NEAREST)
    _, binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
    return binary


def convert_to_hsv(frame_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)


def convert_to_lab(frame_bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)


def clean_mask(mask: np.ndarray, open_ksize: int = 3, close_ksize: int = 5) -> np.ndarray:
    result = mask.copy()
    if open_ksize > 1:
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_ksize, open_ksize))
        result = cv2.morphologyEx(result, cv2.MORPH_OPEN, k_open)
    if close_ksize > 1:
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_ksize, close_ksize))
        result = cv2.morphologyEx(result, cv2.MORPH_CLOSE, k_close)
    return result


def get_color_mask(
    frame_bgr: np.ndarray,
    ball_color: str = "white",
    color_space: str = "lab",
    custom_bounds: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None,
    apply_morphology: bool = True,
) -> np.ndarray:
    ball_color = ball_color.lower().strip()
    color_space = color_space.lower().strip()

    if color_space == "hsv":
        converted = convert_to_hsv(frame_bgr)
    elif color_space == "lab":
        converted = convert_to_lab(frame_bgr)
    else:
        raise ValueError(f"Desteklenmeyen renk uzayi: {color_space}")

    if custom_bounds is not None:
        lower, upper = custom_bounds
    else:
        if ball_color not in DEFAULT_THRESHOLDS:
            raise ValueError(f"Desteklenmeyen top rengi: {ball_color}")
        lower, upper = DEFAULT_THRESHOLDS[ball_color][color_space]

    mask = cv2.inRange(converted, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
    return clean_mask(mask, open_ksize=3, close_ksize=5) if apply_morphology else mask


def combine_masks(
    motion_mask: np.ndarray,
    color_mask: np.ndarray,
    mode: str = "hybrid",
    dilate_ksize: int = 7,
    min_pixels: int = 12,
    prev_center: Optional[Tuple[int, int]] = None,
    roi_radius: int = 90,
) -> np.ndarray:
    c_mask = _ensure_binary_mask(color_mask)
    m_mask = _ensure_binary_mask(motion_mask, target_shape=c_mask.shape[:2])

    if mode == "and":
        return clean_mask(cv2.bitwise_and(m_mask, c_mask), open_ksize=3, close_ksize=5)

    if mode != "hybrid":
        raise ValueError(f"Desteklenmeyen mod: {mode}")

    if dilate_ksize > 1:
        k_dilate = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate_ksize, dilate_ksize))
        m_dilated = cv2.dilate(m_mask, k_dilate, iterations=1)
    else:
        m_dilated = m_mask

    combined = cv2.bitwise_and(m_dilated, c_mask)

    if cv2.countNonZero(combined) < min_pixels:
        if prev_center is not None:
            roi = np.zeros_like(c_mask)
            cv2.circle(roi, (int(prev_center[0]), int(prev_center[1])), roi_radius, 255, -1)
            fallback = cv2.bitwise_and(c_mask, roi)
            if cv2.countNonZero(fallback) >= min_pixels:
                combined = fallback
        else:
            color_ratio = cv2.countNonZero(c_mask) / float(c_mask.shape[0] * c_mask.shape[1])
            if 0.0 < color_ratio < 0.02:
                combined = c_mask

    return clean_mask(combined, open_ksize=3, close_ksize=5)


class ColorMaskSegmenter:
    """main.py birleştirmesi için tek noktadan çağrılabilir sınıf."""

    def __init__(
        self,
        ball_color: str = "white",
        color_space: str = "lab",
        combine_mode: str = "hybrid",
        custom_bounds: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None,
    ) -> None:
        self.ball_color = ball_color
        self.color_space = color_space
        self.combine_mode = combine_mode
        self.custom_bounds = custom_bounds

    def get_mask(self, frame_bgr: np.ndarray) -> np.ndarray:
        return get_color_mask(
            frame_bgr,
            ball_color=self.ball_color,
            color_space=self.color_space,
            custom_bounds=self.custom_bounds,
        )

    def process(
        self,
        frame_bgr: np.ndarray,
        motion_mask: Optional[np.ndarray] = None,
        prev_center: Optional[Tuple[int, int]] = None,
    ) -> np.ndarray:
        c_mask = self.get_mask(frame_bgr)
        if motion_mask is None:
            return c_mask
        return combine_masks(
            motion_mask=motion_mask,
            color_mask=c_mask,
            mode=self.combine_mode,
            prev_center=prev_center,
        )


def build_comparison_panel(
    frame_bgr: np.ndarray,
    motion_mask: np.ndarray,
    ball_color: str = "white",
    hsv_bounds: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None,
    lab_bounds: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None,
    scale: float = 0.5,
) -> np.ndarray:
    hsv_mask = get_color_mask(frame_bgr, ball_color=ball_color, color_space="hsv", custom_bounds=hsv_bounds)
    lab_mask = get_color_mask(frame_bgr, ball_color=ball_color, color_space="lab", custom_bounds=lab_bounds)
    hybrid_mask = combine_masks(motion_mask, lab_mask, mode="hybrid")

    def _label_img(img: np.ndarray, title: str) -> np.ndarray:
        vis = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR) if img.ndim == 2 else img.copy()
        cv2.rectangle(vis, (0, 0), (360, 36), (0, 0, 0), -1)
        cv2.putText(vis, title, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        return vis

    top = np.hstack([_label_img(frame_bgr, "Orijinal Kare"), _label_img(hsv_mask, "HSV Renk Maskesi")])
    bottom = np.hstack([_label_img(lab_mask, "CIE Lab Renk Maskesi"), _label_img(hybrid_mask, "Hibrit (Lab + Hareket)")])
    grid = np.vstack([top, bottom])
    return cv2.resize(grid, (0, 0), fx=scale, fy=scale) if scale != 1.0 else grid


def _simple_motion_mask(prev_gray: np.ndarray, curr_gray: np.ndarray, thresh: int = 20) -> np.ndarray:
    diff = cv2.absdiff(prev_gray, curr_gray)
    _, m_mask = cv2.threshold(diff, thresh, 255, cv2.THRESH_BINARY)
    return clean_mask(m_mask, open_ksize=3, close_ksize=5)


def run_demo(video_path: str, ball_color: str = "white", tune: bool = True, out_dir: str = "results") -> None:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Video acilamadi: {video_path}")

    os.makedirs(out_dir, exist_ok=True)
    ret, prev_frame = cap.read()
    if not ret:
        return
    prev_gray = cv2.GaussianBlur(cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)

    win_name = "HSV vs Lab & Hibrit Test (S: Gorsel Kaydet | Space: Duraklat | Q: Cikis)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    if tune and ball_color == "white":
        l_hsv, u_hsv = DEFAULT_THRESHOLDS["white"]["hsv"]
        l_lab, u_lab = DEFAULT_THRESHOLDS["white"]["lab"]
        cv2.namedWindow("Esik Ayar (Beyaz Top)", cv2.WINDOW_NORMAL)
        cv2.createTrackbar("HSV_S_max", "Esik Ayar (Beyaz Top)", u_hsv[1], 255, lambda _: None)
        cv2.createTrackbar("HSV_V_min", "Esik Ayar (Beyaz Top)", l_hsv[2], 255, lambda _: None)
        cv2.createTrackbar("Lab_L_min", "Esik Ayar (Beyaz Top)", l_lab[0], 255, lambda _: None)
        cv2.createTrackbar("Lab_ab_tol", "Esik Ayar (Beyaz Top)", u_lab[1] - 128, 60, lambda _: None)

    frame_idx = 0
    paused = False
    frame = prev_frame
    motion_mask = np.zeros(prev_gray.shape, dtype=np.uint8)

    while True:
        if not paused:
            ret, next_frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                frame_idx = 0
                continue
            frame = next_frame
            frame_idx += 1
            curr_gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
            motion_mask = _simple_motion_mask(prev_gray, curr_gray)
            prev_gray = curr_gray

        hsv_b, lab_b = None, None
        if tune and ball_color == "white":
            s_max = cv2.getTrackbarPos("HSV_S_max", "Esik Ayar (Beyaz Top)")
            v_min = cv2.getTrackbarPos("HSV_V_min", "Esik Ayar (Beyaz Top)")
            l_min = cv2.getTrackbarPos("Lab_L_min", "Esik Ayar (Beyaz Top)")
            ab_tol = cv2.getTrackbarPos("Lab_ab_tol", "Esik Ayar (Beyaz Top)")
            hsv_b = ((0, 0, v_min), (179, s_max, 255))
            lab_b = ((l_min, max(0, 128 - ab_tol), max(0, 128 - ab_tol)), (255, min(255, 128 + ab_tol), min(255, 128 + ab_tol)))

        panel = build_comparison_panel(frame, motion_mask, ball_color=ball_color, hsv_bounds=hsv_b, lab_bounds=lab_b, scale=0.5)
        cv2.imshow(win_name, panel)

        key = cv2.waitKey(30 if not paused else 50) & 0xFF
        if key in (ord("q"), 27):
            break
        elif key == ord(" "):
            paused = not paused
        elif key == ord("s"):
            stem = os.path.splitext(os.path.basename(video_path))[0]
            save_path = os.path.join(out_dir, f"hsv_vs_lab_{stem}_f{frame_idx:04d}.png")
            cv2.imwrite(save_path, panel)
            print(f"Kaydedildi -> {save_path}")
            if hsv_b and lab_b:
                print(f"  Aktif HSV esigi: {hsv_b}")
                print(f"  Aktif Lab esigi: {lab_b}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="2. Üye - HSV/Lab Renk Segmentasyonu ve Hibrit Maske Testi")
    parser.add_argument("--video", type=str, default=None, help="Test edilecek video dosyasi")
    parser.add_argument("--color", type=str, default="white", choices=["white", "orange"], help="Top rengi")
    parser.add_argument("--no-tune", action="store_true", help="Esik ayar cubuklarini kapat")
    parser.add_argument("--out", type=str, default="results", help="Rapor gorseli kayit klasoru")
    args = parser.parse_args()

    v_path = args.video
    if not v_path:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        v_path = filedialog.askopenfilename(
            title="Test Edilecek Klipi Sec",
            filetypes=[("Video Dosyalari", "*.mp4 *.avi *.mov *.mkv"), ("Tum Dosyalar", "*.*")],
        )
        root.destroy()
        if not v_path:
            raise SystemExit(0)

    run_demo(v_path, ball_color=args.color, tune=not args.no_tune, out_dir=args.out)
