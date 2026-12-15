"""
clip_selector.py
Görsel Video Süre Seçici ve Kırpıcı

=============================================================================
[ÜYE 2 - YAVUZ] Bu dosyanın tamamı 2. üyeye aittir.
4 uzun videodan (part1_yavas, part2_hizli, part3_hizli, part4_son) etiketlenecek kısa
klipleri (data/raw/v2_XX_<video>_<bas>s_<bit>s.mp4) kesmek için kullanıldı.

4 parça video için yapılan düzenlemeler:
    - "--video part2_hizli" ile doğrudan çalıştırılabilir (dosya seçme penceresi isteğe bağlı).
    - Klasörler (data/raw, data/clips_log.csv) çalışma klasöründen bağımsız olarak proje
      köküne göre bulunur.
    - Klip numarası "mevcut dosya sayısı + 1" yerine "en büyük numara + 1" olarak verilir
      (part4 klibi v2_05 olduğu için eski yöntem yeni klibi onun üzerine yazardı).
    - clips_log.csv'ye projedeki 13 sütunlu biçimde satır eklenir.
=============================================================================

Kullanım:
    py src/clip_selector.py --video part2_hizli
    Çubuktan (trackbar) veya tuşlarla gezin, I ile başlangıç, O ile bitiş seç, Enter/S ile kaydet.
    Tuşlar: BOŞLUK oynat/duraklat | A/D -1/+1 kare | E/W -1 sn/+1 sn | I başlangıç | O bitiş |
            Enter/S kaydet | Q çıkış
"""

import argparse
import csv
import os
import re
from pathlib import Path

import cv2
import numpy as np

PROJE = Path(__file__).resolve().parent.parent      # proje kökü (src/ klasörünün bir üstü)
RAW_DIR = PROJE / "data" / "raw"                      # kesilen klipler buraya yazılır
LOG_PATH = PROJE / "data" / "clips_log.csv"           # her klibin kaynağı ve aralığı
LOG_COLUMNS = ["clip_file", "source_video", "start_sec", "end_sec", "duration_sec", "frames", "fps",
               "label_file", "ball_color", "split", "owner", "cross_check_by", "scenario"]


class VisualClipSelector:
    def __init__(self, video_path: str, max_width: int = 1280) -> None:
        self.video_path = video_path
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            raise FileNotFoundError(f"Video acilamadi: {video_path}")

        # Orijinal video özellikleri: klip bu çözünürlük ve fps ile kaydedilir
        self.orig_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.orig_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.total_frames = max(1, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)))

        # Ekranda gösterim için küçültme oranı (genişlik en fazla max_width)
        self.scale = min(1.0, max_width / float(self.orig_w)) if self.orig_w > 0 else 1.0
        self.disp_w = int(round(self.orig_w * self.scale))
        self.disp_h = int(round(self.orig_h * self.scale))

        self.cur_frame = 0                     # ekrandaki kare
        self.in_frame: int | None = None       # seçilen başlangıç karesi (I)
        self.out_frame: int | None = None      # seçilen bitiş karesi (O)
        self.playing = False
        self.updating_trackbar = False         # çubuğu kod güncellerken geri çağrıyı yok saymak için
        self.clip_counter = self._next_clip_index()
        self.status_msg = "Gezin -> [I] Baslangic -> [O] Bitis -> [Enter] Kaydet"

        self.win_name = f"Sure Secici - {os.path.basename(video_path)}"

    def _next_clip_index(self) -> int:
        """data/raw içindeki v2_XX_ dosyalarının en büyük XX numarasının bir fazlası."""
        if not RAW_DIR.exists():
            return 1
        nums = [int(m.group(1)) for f in os.listdir(RAW_DIR)
                if (m := re.match(r"v2_(\d+)_", f)) and f.endswith(".mp4")]
        return max(nums, default=0) + 1

    def _read_frame(self, idx: int) -> np.ndarray | None:
        """idx numaralı kareye konumlanıp okur (bu videolarda konumlanmanın kare-doğru olduğu test edildi)."""
        idx = max(0, min(self.total_frames - 1, idx))
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = self.cap.read()
        if not ret:
            return None
        self.cur_frame = idx
        return frame

    def _on_trackbar(self, val: int) -> None:
        """Kullanıcı çubuğu sürüklediğinde gösterilecek kareyi değiştirir."""
        if self.updating_trackbar:
            return
        self.cur_frame = max(0, min(self.total_frames - 1, val))

    def _save_clip(self) -> None:
        """[başlangıç, bitiş] aralığındaki kareleri orijinal çözünürlükte yeni bir mp4'e yazar."""
        if self.in_frame is None or self.out_frame is None:
            self.status_msg = "HATA: Once [I] ile baslangic ve [O] ile bitis sec!"
            return

        start_f = min(self.in_frame, self.out_frame)
        end_f = max(self.in_frame, self.out_frame)
        if end_f <= start_f:
            self.status_msg = "HATA: Bitis karesi baslangictan buyuk olmali."
            return

        RAW_DIR.mkdir(parents=True, exist_ok=True)
        src_stem = os.path.splitext(os.path.basename(self.video_path))[0]
        start_s = start_f / self.fps
        end_s = end_f / self.fps
        dur_s = end_s - start_s

        # Dosya adı: v2_<sıra>_<kaynak video>_<başlangıç sn>s_<bitiş sn>s.mp4
        out_name = f"v2_{self.clip_counter:02d}_{src_stem}_{int(start_s)}s_{int(end_s)}s.mp4"
        out_path = RAW_DIR / out_name

        writer = cv2.VideoWriter(
            str(out_path),
            cv2.VideoWriter_fourcc(*"mp4v"),
            self.fps,
            (self.orig_w, self.orig_h),
        )

        self.cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
        written = 0
        for _ in range(start_f, end_f + 1):
            ret, frame = self.cap.read()
            if not ret:
                break
            writer.write(frame)
            written += 1
        writer.release()

        # Kayıt defterine (data/clips_log.csv) otomatik yaz. start_sec, klibin uzun videodaki
        # başlangıç karesini verir: baslangic_karesi = round(start_sec * fps). Değerlendirme
        # (degerlendir.py) klip etiketlerini uzun videonun kare numaralarına bu sayede çevirir.
        file_exists = LOG_PATH.exists()
        with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if not file_exists:
                w.writerow(LOG_COLUMNS)
            w.writerow([
                out_name,
                os.path.basename(self.video_path),
                f"{start_s:.2f}",
                f"{end_s:.2f}",
                f"{dur_s:.2f}",
                written,
                f"{self.fps:.2f}",
                f"data/labels/{os.path.splitext(out_name)[0]}.csv",
                "white", "", "", "", "",   # split / owner / cross_check_by / scenario elle doldurulur
            ])

        self.clip_counter += 1
        self.status_msg = f"KAYDEDILDI: {out_name} ({written} kare / {dur_s:.1f} sn)"
        print(f"Klip olusturuldu -> {out_path} ({written} kare, {dur_s:.2f} sn)")

    def _render(self, frame: np.ndarray) -> np.ndarray:
        """Kareyi ve altındaki bilgi şeridini (zaman, seçim, tuşlar) çizer."""
        disp = cv2.resize(frame, (self.disp_w, self.disp_h), interpolation=cv2.INTER_AREA) if self.scale < 1.0 else frame.copy()
        banner = np.zeros((76, self.disp_w, 3), dtype=np.uint8)

        cur_s = self.cur_frame / self.fps
        tot_s = self.total_frames / self.fps

        in_txt = f"{self.in_frame / self.fps:.1f}s" if self.in_frame is not None else "--"
        out_txt = f"{self.out_frame / self.fps:.1f}s" if self.out_frame is not None else "--"

        sel_txt = ""
        sel_color = (0, 255, 255)
        if self.in_frame is not None and self.out_frame is not None:
            cnt = abs(self.out_frame - self.in_frame) + 1
            dur = cnt / self.fps
            sel_txt = f" | Secili: {dur:.1f}s ({cnt} kare)"
            if dur > 8.5:
                # Etiketleme yükünü makul tutmak için 4-7 sn'lik klipler önerilir
                sel_txt += " [UZUN! 4-7s onerilir]"
                sel_color = (0, 120, 255)

        line1 = f"Zaman: {cur_s:.1f}s / {tot_s:.1f}s (Kare {self.cur_frame}) | Baslangic[I]: {in_txt} | Bitis[O]: {out_txt}{sel_txt}"
        line2 = f"{self.status_msg}"
        line3 = "Space: Oynat/Duraklat | A/D: -1/+1 kare | E/W: -1sn/+1sn | I: Baslangic | O: Bitis | Enter/S: Kaydet | Q: Cikis"

        cv2.putText(banner, line1, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, sel_color, 1, cv2.LINE_AA)
        cv2.putText(banner, line2, (10, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 140), 1, cv2.LINE_AA)
        cv2.putText(banner, line3, (10, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (210, 210, 210), 1, cv2.LINE_AA)

        return np.vstack([disp, banner])

    def run(self) -> None:
        """Ana döngü: kareyi göster, tuşları işle."""
        cv2.namedWindow(self.win_name, cv2.WINDOW_AUTOSIZE)
        cv2.createTrackbar("Kare", self.win_name, 0, self.total_frames - 1, self._on_trackbar)

        frame = self._read_frame(0)
        while True:
            if self.playing:
                ret, next_f = self.cap.read()
                if ret:
                    self.cur_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1
                    frame = next_f
                else:
                    self.playing = False
            else:
                frame = self._read_frame(self.cur_frame)

            if frame is None:
                break

            # Çubuğu güncel kareye taşı (geri çağrının tetiklenmesini engelle)
            self.updating_trackbar = True
            cv2.setTrackbarPos("Kare", self.win_name, self.cur_frame)
            self.updating_trackbar = False

            cv2.imshow(self.win_name, self._render(frame))

            delay = max(1, int(1000 / self.fps)) if self.playing else 25
            key = cv2.waitKey(delay) & 0xFF
            if cv2.getWindowProperty(self.win_name, cv2.WND_PROP_VISIBLE) < 1:
                break   # pencere kapatıldı

            if key in (ord("q"), 27):
                break
            elif key == ord(" "):
                self.playing = not self.playing
            elif key == ord("a"):
                self.playing = False
                self.cur_frame = max(0, self.cur_frame - 1)
            elif key == ord("d"):
                self.playing = False
                self.cur_frame = min(self.total_frames - 1, self.cur_frame + 1)
            elif key == ord("e"):
                self.playing = False
                self.cur_frame = max(0, self.cur_frame - int(self.fps))
            elif key == ord("w"):
                self.playing = False
                self.cur_frame = min(self.total_frames - 1, self.cur_frame + int(self.fps))
            elif key == ord("i"):
                self.in_frame = self.cur_frame
                self.status_msg = f"Baslangic isaretlendi: {self.in_frame / self.fps:.2f} sn"
            elif key == ord("o"):
                self.out_frame = self.cur_frame
                self.status_msg = f"Bitis isaretlendi: {self.out_frame / self.fps:.2f} sn"
            elif key in (13, ord("s")):  # Enter veya S
                self.playing = False
                self._save_clip()

        self.cap.release()
        cv2.destroyAllWindows()


def main() -> None:
    ap = argparse.ArgumentParser(description="Yavuz - klip seçici (4 uzun videodan kısa klip kesme)")
    ap.add_argument("--video", help="uzun video adı (ör. part1_yavas) veya yolu; verilmezse dosya seçme penceresi")
    a = ap.parse_args()
    if a.video:
        from color_mask import resolve_video
        VisualClipSelector(resolve_video(a.video)).run()
        return
    # Video verilmediyse: dosya seçme penceresi, İptal'e basılana kadar tekrar sorar
    import tkinter as tk
    from tkinter import filedialog
    while True:
        root = tk.Tk()
        root.withdraw()
        video_path = filedialog.askopenfilename(
            title="Kesit Alinacak Uzun Videoyu Sec (Cikmak icin Iptal)",
            filetypes=[("Video Dosyalari", "*.mp4 *.avi *.mov *.mkv"), ("Tum Dosyalar", "*.*")],
        )
        root.destroy()
        if not video_path:
            print("Secim sonlandirildi.")
            break
        VisualClipSelector(video_path).run()


if __name__ == "__main__":
    main()
