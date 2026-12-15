"""
label_tool.py
Etiketleme Aracı (kare kare top merkezi, görünürlük ve sekme)

=============================================================================
[ÜYE 2 - YAVUZ] Bu dosyanın tamamı 2. üyeye aittir.
data/labels/ içindeki etiketler (4 klip, toplam 679 kare) bu araçla Yavuz tarafından girildi.

4 parça video için yapılan düzenlemeler:
    - "--video v2_01_part1_yavas_4s_10s" (veya bir uzun video adı) ile doğrudan çalıştırılabilir.
    - Etiket dosyası, çalışma klasöründen bağımsız olarak proje kökündeki data/labels/ içine yazılır.
Etiketleme mantığı değiştirilmedi; açıklayıcı yorumlar eklendi.
=============================================================================

Çıktı biçimi (data/labels/<video_adi>.csv):
    frame, x, y, visible, bounce
        frame   : klipteki kare numarası (0'dan başlar)
        x, y    : topun merkezi, orijinal çözünürlükte piksel (görünmüyorsa -1, -1)
        visible : 1 = top görünür, 0 = görünmüyor (örtülme, kadraj dışı)
        bounce  : 1 = bu kare bir sekme anı (topun masaya değdiği kare), 0 = değil

Klip etiketleri uzun videonun kare numarasına çevrilirken klibin başlangıç karesi eklenir:
    uzun_video_karesi = round(start_sec * fps) + frame     (start_sec: data/clips_log.csv)

Tuşlar:
    Sol tık        : top merkezi (görünür)                  -> kaydeder, sonraki kareye geçer
    Sağ tık        : top merkezi + SEKME                    -> kaydeder, sonraki kareye geçer
    BOŞLUK / N     : top görünmüyor                         -> kaydeder, sonraki kareye geçer
    B              : bu karenin sekme işaretini aç/kapa
    A / D          : -1 / +1 kare,   E / W : -10 / +10 kare
    X / Backspace  : bu karenin etiketini sil
    S              : kaydet,   Q / ESC : kaydet ve çık
Fare imlecinin çevresi köşede büyütülmüş (büyüteç) olarak gösterilir.
"""

from __future__ import annotations

import argparse
import csv
import os
from collections import OrderedDict
from pathlib import Path

import cv2
import numpy as np

PROJE = Path(__file__).resolve().parent.parent
LABELS_DIR = PROJE / "data" / "labels"


class VideoLabeler:
    def __init__(self, video_path: str, csv_path: str, max_width: int = 1280) -> None:
        self.video_path = video_path
        self.csv_path = csv_path
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            raise FileNotFoundError(f"Video acilamadi: {video_path}")

        # Orijinal boyut ve ekran ölçeği. Tıklanan ekran koordinatı / scale = orijinal koordinat.
        self.orig_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.orig_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.total_frames = max(1, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        self.scale = min(1.0, max_width / float(self.orig_w)) if self.orig_w > 0 else 1.0
        self.disp_w = int(round(self.orig_w * self.scale))
        self.disp_h = int(round(self.orig_h * self.scale))
        self.banner_h = 68

        self.labels: dict[int, dict[str, int]] = {}            # {kare: {x, y, visible, bounce}}
        self.frame_cache: OrderedDict[int, np.ndarray] = OrderedDict()   # son okunan kareler
        self.cache_limit = 80                                  # A/D ile geri gidişi hızlandırır

        self.frame_idx = 0
        self.mouse_x = -1
        self.mouse_y = -1
        self.status_msg = "Hazir | Her tiklama otomatik kaydedilir."

        # Daha önce etiketlenmiş bir dosya varsa yükle ve son etiketli karenin sonrasından devam et
        self._load_existing_csv()
        if self.labels:
            last_labeled = max(self.labels.keys())
            if last_labeled + 1 < self.total_frames:
                self.frame_idx = last_labeled + 1
            else:
                self.frame_idx = 0
            self.status_msg = f"Mevcut CSV yuklendi ({len(self.labels)} kare)."

    def _load_existing_csv(self) -> None:
        """Var olan etiket dosyasını okur (bozuk satırlar atlanır)."""
        if not os.path.exists(self.csv_path):
            return
        with open(self.csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    idx = int(row["frame"])
                    self.labels[idx] = {
                        "x": int(row["x"]),
                        "y": int(row["y"]),
                        "visible": int(row["visible"]),
                        "bounce": int(row["bounce"]),
                    }
                except (KeyError, ValueError):
                    continue

    def save_csv(self) -> None:
        """Tüm etiketleri kare sırasına göre CSV'ye yazar (her tıklamada çağrılır)."""
        os.makedirs(os.path.dirname(os.path.abspath(self.csv_path)), exist_ok=True)
        with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["frame", "x", "y", "visible", "bounce"])
            for idx in sorted(self.labels.keys()):
                item = self.labels[idx]
                writer.writerow([idx, item["x"], item["y"], item["visible"], item["bounce"]])

    def _get_display_frame(self, idx: int) -> np.ndarray | None:
        """Kareyi önbellekten veya videodan okur ve ekran boyutuna küçültür."""
        if idx in self.frame_cache:
            self.frame_cache.move_to_end(idx)
            return self.frame_cache[idx]

        self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = self.cap.read()
        if not ret:
            return None

        if self.scale < 1.0:
            disp = cv2.resize(frame, (self.disp_w, self.disp_h), interpolation=cv2.INTER_AREA)
        else:
            disp = frame

        self.frame_cache[idx] = disp
        if len(self.frame_cache) > self.cache_limit:
            self.frame_cache.popitem(last=False)   # en eski kareyi önbellekten at
        return disp

    def _step_frame(self, delta: int) -> None:
        self.frame_idx = max(0, min(self.total_frames - 1, self.frame_idx + delta))

    def _set_label(self, x: int, y: int, visible: int, bounce: int, advance: bool = True) -> None:
        """Geçerli kareye etiket yazar, dosyayı kaydeder ve (istenirse) sonraki kareye geçer."""
        self.labels[self.frame_idx] = {
            "x": x,
            "y": y,
            "visible": visible,
            "bounce": bounce,
        }
        self.save_csv()
        if visible == 0:
            self.status_msg = f"Kare {self.frame_idx}: GORUNMUYOR kaydedildi."
        elif bounce == 1:
            self.status_msg = f"Kare {self.frame_idx}: ({x}, {y}) + SEKME kaydedildi."
        else:
            self.status_msg = f"Kare {self.frame_idx}: ({x}, {y}) kaydedildi."

        if advance and self.frame_idx < self.total_frames - 1:
            self.frame_idx += 1

    def _on_mouse(self, event: int, mx: int, my: int, flags: int, param: object) -> None:
        """Fare: imleç konumunu izler; sol tık = merkez, sağ tık = merkez + sekme."""
        self.mouse_x = mx
        self.mouse_y = my

        if my >= self.disp_h or mx < 0 or mx >= self.disp_w:
            return   # alttaki bilgi şeridine tıklama yok sayılır

        # Ekran koordinatı -> orijinal çözünürlük koordinatı
        orig_x = max(0, min(self.orig_w - 1, int(round(mx / self.scale))))
        orig_y = max(0, min(self.orig_h - 1, int(round(my / self.scale))))

        if event == cv2.EVENT_LBUTTONDOWN:
            self._set_label(orig_x, orig_y, visible=1, bounce=0, advance=True)
        elif event == cv2.EVENT_RBUTTONDOWN:
            self._set_label(orig_x, orig_y, visible=1, bounce=1, advance=True)

    def _draw_loupe(self, canvas: np.ndarray, base_frame: np.ndarray) -> None:
        """Büyüteç: imlecin çevresindeki 50x50 bölgeyi 150x150 (3 kat) olarak köşeye çizer."""
        if not (0 <= self.mouse_x < self.disp_w and 0 <= self.mouse_y < self.disp_h):
            return
        if self.disp_w < 200 or self.disp_h < 200:
            return

        r = 25
        # Kenarlarda taşmamak için kareyi siyah kenarlıkla genişlet
        padded = cv2.copyMakeBorder(base_frame, r, r, r, r, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        cx, cy = self.mouse_x + r, self.mouse_y + r
        patch = padded[cy - r : cy + r, cx - r : cx + r]
        zoomed = cv2.resize(patch, (150, 150), interpolation=cv2.INTER_NEAREST)

        cv2.line(zoomed, (75, 0), (75, 150), (0, 255, 255), 1)    # artı işareti
        cv2.line(zoomed, (0, 75), (150, 75), (0, 255, 255), 1)
        cv2.rectangle(zoomed, (0, 0), (149, 149), (0, 255, 255), 2)

        # Büyüteç imlecin karşı tarafına konur (imleç sağdaysa sol üste)
        x0 = 10 if self.mouse_x > self.disp_w // 2 else self.disp_w - 160
        y0 = 10
        canvas[y0 : y0 + 150, x0 : x0 + 150] = zoomed

    def _render(self, base_frame: np.ndarray) -> np.ndarray:
        """Kare + mevcut etiket işareti + artı imleç + büyüteç + bilgi şeridi."""
        vis = base_frame.copy()

        if self.frame_idx in self.labels:
            item = self.labels[self.frame_idx]
            if item["visible"] == 1:
                dx = int(round(item["x"] * self.scale))
                dy = int(round(item["y"] * self.scale))
                color = (0, 0, 255) if item["bounce"] == 1 else (0, 255, 0)   # sekme kırmızı
                cv2.circle(vis, (dx, dy), 8, color, 2)
                cv2.circle(vis, (dx, dy), 2, color, -1)
                tag = f"({item['x']},{item['y']}) SEKME" if item["bounce"] == 1 else f"({item['x']},{item['y']})"
                cv2.putText(vis, tag, (dx + 12, max(20, dy - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
            else:
                cv2.putText(vis, "GORUNMUYOR (visible=0)", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

        if 0 <= self.mouse_x < self.disp_w and 0 <= self.mouse_y < self.disp_h:
            cv2.line(vis, (self.mouse_x, 0), (self.mouse_x, self.disp_h), (120, 120, 120), 1)
            cv2.line(vis, (0, self.mouse_y), (self.disp_w, self.mouse_y), (120, 120, 120), 1)
            self._draw_loupe(vis, base_frame)

        banner = np.zeros((self.banner_h, self.disp_w, 3), dtype=np.uint8)
        line1 = (
            f"Kare: {self.frame_idx}/{self.total_frames - 1} | "
            f"Etiketli: {len(self.labels)} | {self.status_msg}"
        )
        line2 = (
            "Sol Tik: Merkez | Sag Tik: Merkez+Sekme | Space/N: Gorunmuyor | "
            "B: Sekme Degistir | A/D: -1/+1 | E/W: -10/+10 | X: Sil | Q: Cikis"
        )
        cv2.putText(banner, line1, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(banner, line2, (10, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220, 220, 220), 1, cv2.LINE_AA)

        return np.vstack([vis, banner])

    def run(self) -> None:
        """Ana döngü: kareyi göster, fare ve tuşları işle; çıkarken kaydet."""
        win_name = f"Etiketleme Araci - {os.path.basename(self.video_path)}"
        cv2.namedWindow(win_name, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(win_name, self._on_mouse)

        while True:
            base = self._get_display_frame(self.frame_idx)
            if base is None:
                self._step_frame(-1)   # okunamayan son kareden bir geri git
                continue

            ui = self._render(base)
            cv2.imshow(win_name, ui)

            key = cv2.waitKey(20) & 0xFF
            if cv2.getWindowProperty(win_name, cv2.WND_PROP_VISIBLE) < 1:
                break

            if key in (ord("q"), 27):
                break
            elif key in (ord(" "), ord("n")):
                self._set_label(-1, -1, visible=0, bounce=0, advance=True)
            elif key == ord("a"):
                self._step_frame(-1)
            elif key == ord("d"):
                self._step_frame(1)
            elif key == ord("e"):
                self._step_frame(-10)
            elif key == ord("w"):
                self._step_frame(10)
            elif key == ord("b"):
                # Yalnızca görünür etiketli karede sekme işareti değiştirilebilir
                if self.frame_idx in self.labels and self.labels[self.frame_idx]["visible"] == 1:
                    cur = self.labels[self.frame_idx]
                    new_b = 0 if cur["bounce"] == 1 else 1
                    self._set_label(cur["x"], cur["y"], visible=1, bounce=new_b, advance=False)
            elif key in (8, 127, ord("x")):
                if self.frame_idx in self.labels:
                    del self.labels[self.frame_idx]
                    self.save_csv()
                    self.status_msg = f"Kare {self.frame_idx} etiketi silindi."
            elif key == ord("s"):
                self.save_csv()
                self.status_msg = f"Kaydedildi: {self.csv_path}"

        self.save_csv()
        self.cap.release()
        cv2.destroyAllWindows()
        print(f"Etiketler kaydedildi -> {self.csv_path} (Toplam {len(self.labels)} kare)")


def _resolve_csv_path(video_path: str) -> str:
    """Etiket dosyasının yolu: proje kökündeki data/labels/<video_adı>.csv"""
    video_stem = os.path.splitext(os.path.basename(video_path))[0]
    return str(LABELS_DIR / f"{video_stem}.csv")


def main() -> None:
    ap = argparse.ArgumentParser(description="Yavuz - etiketleme aracı")
    ap.add_argument("--video", help="klip veya video adı (ör. v2_01_part1_yavas_4s_10s); verilmezse dosya seçme penceresi")
    a = ap.parse_args()
    if a.video:
        from color_mask import resolve_video
        vp = resolve_video(a.video)
        VideoLabeler(video_path=vp, csv_path=_resolve_csv_path(vp)).run()
        return
    import tkinter as tk
    from tkinter import filedialog
    while True:
        root = tk.Tk()
        root.withdraw()
        video_path = filedialog.askopenfilename(
            title="Etiketlenecek Klipi Sec (Bitince Iptal)",
            filetypes=[("Video Dosyalari", "*.mp4 *.avi *.mov *.mkv"), ("Tum Dosyalar", "*.*")],
        )
        root.destroy()

        if not video_path:
            print("Etiketleme sonlandirildi.")
            break

        labeler = VideoLabeler(video_path=video_path, csv_path=_resolve_csv_path(video_path))
        labeler.run()


if __name__ == "__main__":
    main()
