"""
tracker.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Kontur Analizi, Takip ve İleri Hedefler Modülü

=============================================================================
[ÜYE 3 - BİLAL] Bu dosyanın tamamı 3. üyeye aittir (feature/contour-tracking).
=============================================================================

Girdi: 1. üyenin hareket maskesi ile 2. üyenin renk maskesinin birleşimi (ikili maske, 0/255).
Bu modül sırasıyla:
    1) KONTUR ANALİZİ   : Maskedeki beyaz lekelerin dış sınırlarını (kontur) bulur; alan,
                          dairesellik, en-boy ve uzunluk ölçüleriyle topa benzemeyenleri eler.
    2) TAKİP            : Her lekenin merkezini kareler arasında eşleştirir (sabit hız modeli).
                          Birden çok iz tutulur; en güvenilir hareketli iz "top" seçilir.
    3) GÖRÜNMEYEN KARE  : Topun bulunamadığı kareleri işaretler ve zaman aralığı olarak raporlar.
    4) İLERİ HEDEFLER   : a) Kısa bulanıklık / örtülme boşluklarında konumu fiziksel modelle
                             (x doğrusal, y parabolik) kestirir.
                          b) Düşey (y) hareket yönü aşağıdan yukarıya dönen noktalardan masa
                             üzerindeki sekme adaylarını çıkarır.
    5) ÇIKTI            : Yörüngeyi karelere ve tek bir özet görsele çizer, CSV/JSON kaydeder.

Koordinat sistemi: Görüntüde x sağa, y AŞAĞI doğru artar. Top aşağı inerken y büyür.
Hiçbir makine öğrenmesi veya derin öğrenme modeli içermez.
"""

import csv
import json
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

# Her karenin sonuç durumu (yorunge.csv'deki "durum" sütunu)
DETECTED = "tespit"        # Top bu karede maskede bulundu
ESTIMATED = "kestirim"     # Kısa bulanıklık/örtülme: konum fiziksel modelle kestirildi
INVISIBLE = "gorunmuyor"   # Top bulunamadı ve güvenilir kestirim yapılamadı
_LOST = "kayip"            # Takip sırasında geçici durum; son işlemde ESTIMATED veya INVISIBLE olur


# ---------------------------------------------------------------------------
# 1) Kontur analizi
# ---------------------------------------------------------------------------
@dataclass
class Candidate:
    """Bir karedeki top adayı (bir kontur) ve ölçümleri."""

    x: float            # merkez x (kontur momentlerinden)
    y: float            # merkez y
    area: float         # kontur alanı (piksel²)
    circularity: float  # dairesellik = 4·π·A / P²  (1.0 = tam daire, uzadıkça küçülür)
    aspect: float       # en-boy oranı = minAreaRect kısa kenar / uzun kenar (1 = kare/daire)
    length: float       # minAreaRect uzun kenarı (bulanık izin uzunluğu dahil, piksel)


class ContourFilter:
    """
    İkili maskedeki dış konturları ölçer ve topa benzemeyenleri eler.

    Neden bu ölçüler?
        - Alan       : Gürültü noktaları çok küçük, oyuncu kolu/raket çok büyüktür.
        - Dairesellik: Top yuvarlaktır; kol, raket kenarı, kıyafet kıvrımı uzun/düzensizdir.
        - En-boy     : İnce uzun lekeleri (kol, raket sapı) eler.
        - Uzunluk    : Hızlı topun bulanık izi uzayabilir ama 60 pikseli geçmez; daha uzun
                       lekeler başka nesnelerdir.
    Hızlı vuruşta top bulanıklaşıp elips gibi uzadığı için dairesellik eşiği 0.85 gibi katı
    bir değer yerine 0.50 seçildi (Deney 4'te 0.3 / 0.5 / 0.7 karşılaştırıldı).
    """

    def __init__(
        self,
        min_area: float = 40.0,
        max_area: float = 1200.0,
        min_circularity: float = 0.50,
        min_aspect: float = 0.35,
        max_length: float = 60.0,
    ) -> None:
        self.min_area = min_area
        self.max_area = max_area
        self.min_circularity = min_circularity
        self.min_aspect = min_aspect
        self.max_length = max_length

    def find_candidates(
        self, mask: np.ndarray, roi_mask: Optional[np.ndarray] = None
    ) -> List[Candidate]:
        """
        Maskedeki top adaylarını döndürür.

        Parametreler:
            mask: 0/255 ikili maske (uint8).
            roi_mask: (isteğe bağlı) yalnızca bu bölgedeki adaylar tutulur.
        Dönüş:
            Filtrelerden geçen Candidate listesi.
        """
        if roi_mask is not None:
            mask = cv2.bitwise_and(mask, roi_mask)
        # RETR_EXTERNAL: yalnızca dış sınırlar (topun içindeki delikler ayrı kontur sayılmaz).
        # CHAIN_APPROX_NONE: sınırın bütün pikselleri tutulur -> çevre (P) doğru ölçülür.
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        candidates: List[Candidate] = []
        for c in contours:
            area = cv2.contourArea(c)
            if area < self.min_area or area > self.max_area:
                continue
            perimeter = cv2.arcLength(c, True)      # kapalı konturun çevresi
            if perimeter <= 0:
                continue
            circularity = 4.0 * math.pi * area / (perimeter * perimeter)
            # minAreaRect: konturu saran en küçük (döndürülebilir) dikdörtgen
            (_, _), (w, h), _ = cv2.minAreaRect(c)
            long_side = max(w, h)
            aspect = min(w, h) / long_side if long_side > 0 else 0.0
            if (
                circularity < self.min_circularity
                or aspect < self.min_aspect
                or long_side > self.max_length
            ):
                continue
            # Ağırlık merkezi: m10/m00, m01/m00 (görüntü momentleri)
            m = cv2.moments(c)
            if m["m00"] <= 0:
                continue
            candidates.append(
                Candidate(
                    x=m["m10"] / m["m00"],
                    y=m["m01"] / m["m00"],
                    area=area,
                    circularity=circularity,
                    aspect=aspect,
                    length=long_side,
                )
            )
        return candidates


# ---------------------------------------------------------------------------
# 2) Kareler arası takip
# ---------------------------------------------------------------------------
@dataclass
class Track:
    """
    Tek bir hareketli nesnenin izi.

    Sabit hız modeli: Nesnenin bir sonraki karedeki konumu = şimdiki konum + hız × geçen kare.
    Hız birimi piksel/kare'dir.
    """

    track_id: int
    x: float               # son eşleşen konum
    y: float
    last_frame: int        # son eşleşmenin kare numarası
    vx: float = 0.0        # yatay hız (px/kare)
    vy: float = 0.0        # düşey hız (px/kare, + aşağı)
    hits: int = 1          # kaç karede eşleşti (isabet)
    misses: int = 0        # son eşleşmeden bu yana geçen kare
    history: List[Tuple[int, float, float]] = field(default_factory=list)   # (kare, x, y)

    def predict(self, frame_idx: int) -> Tuple[float, float]:
        """Verilen karede beklenen merkez konumu."""
        dt = frame_idx - self.last_frame
        return self.x + self.vx * dt, self.y + self.vy * dt

    def displacement(self, last_n: int = 8) -> float:
        """Son last_n isabette katedilen toplam yol. Sabit lekelerde (klima, tavan) ~0 olur."""
        pts = self.history[-last_n:]
        return sum(
            math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(pts, pts[1:])
        )


class BallTracker:
    """
    Çoklu iz takipçisi; her karede en güvenilir onaylı izi "top" olarak seçer.

    Neden çoklu iz?
        Maskede topun yanında oyuncu eli, raket kenarı gibi top boyutunda lekeler de olabilir.
        Her lekeye ayrı bir iz açılır; zamanla tutarlı ve sürekli hareket eden iz top olarak seçilir.

    Eşleştirme (her karede):
        1) Her iz için bu karedeki beklenen konum hesaplanır (Track.predict).
        2) Beklenen konuma "kapı" (gate) mesafesinden yakın her (iz, aday) çifti listelenir.
           Kapı = gate_px + gate_growth_px × kayıp_kare. İz kayboldukça kapı büyür; çünkü
           kayıp sürdükçe tahmin hatası artar (bulanıklık / örtülme toleransı).
        3) Çiftler mesafeye göre küçükten büyüğe sıralanır ve açgözlü (greedy) atanır:
           her iz ve her aday en fazla bir kez kullanılır.
        4) Eşleşen izin konumu ve hızı güncellenir; eşleşmeyen adaylar yeni iz başlatır.

    Top seçimi:
        İz "top" sayılmak için en az confirm_hits (4) isabet almış ve son 8 isabette en az
        min_motion_px (25 px) yol katetmiş olmalı. Bu, sabit beyaz lekeleri ve kısa süreli
        gürültü izlerini eler. Önceki karede seçilen iz hâlâ uygunsa seçim değişmez (kararlılık).
    """

    def __init__(
        self,
        gate_px: float = 70.0,
        gate_growth_px: float = 30.0,
        confirm_hits: int = 4,
        max_miss_frames: int = 8,
        min_motion_px: float = 25.0,
        max_tracks: int = 60,
    ) -> None:
        self.gate_px = gate_px                  # 30 fps'de hızlı top kareler arası 40-60 px gider
        self.gate_growth_px = gate_growth_px    # her kayıp karede kapı bu kadar büyür
        self.confirm_hits = confirm_hits
        self.max_miss_frames = max_miss_frames  # onaylı iz bu kadar kare kayıpsa silinir
        self.min_motion_px = min_motion_px
        self.max_tracks = max_tracks            # karmaşık karelerde iz sayısı sınırsız büyümesin
        self.reset()

    def reset(self) -> None:
        """Yeni video öncesi tüm izleri temizler."""
        self.tracks: List[Track] = []
        self._next_id = 1
        self._selected: Optional[int] = None
        # Seçilen izlerin geçmişi: iz silinse de geri doldurma (backfill) için saklanır
        self.histories: Dict[int, List[Tuple[int, float, float]]] = {}

    def _is_ball_like(self, t: Track) -> bool:
        return t.hits >= self.confirm_hits and t.displacement() >= self.min_motion_px

    def selected_prediction(self, frame_idx: int) -> Optional[Tuple[int, int]]:
        """
        Şu an "top" olarak seçili izin bu karedeki beklenen konumu (yoksa None).

        2. üyenin (Yavuz) hibrit maske kuralı, top bir an yavaşlayıp hareket maskesi boşaldığında
        "son bilinen top merkezi" çevresindeki renk maskesine geçer (combine_masks, prev_center).
        Bu merkez, takipçinin tahmini olarak buradan verilir.
        """
        t = next((t for t in self.tracks if t.track_id == self._selected), None)
        if t is None:
            return None
        px, py = t.predict(frame_idx)
        return int(round(px)), int(round(py))

    def update(self, frame_idx: int, candidates: Sequence[Candidate]) -> Dict:
        """
        Bir karenin adaylarıyla izleri günceller ve o karenin sonucunu döndürür.

        Dönüş:
            {frame, status, x, y, track_id, n_candidates}
            status: DETECTED (top bulundu), _LOST (seçili iz bu karede kayıp) veya INVISIBLE.
        """
        # --- 1-3) Eşleştirme ---
        pairs = []
        for ti, t in enumerate(self.tracks):
            px, py = t.predict(frame_idx)
            gate = self.gate_px + self.gate_growth_px * t.misses
            for ci, c in enumerate(candidates):
                d = math.hypot(c.x - px, c.y - py)
                if d <= gate:
                    # Seçili top izine küçük öncelik: mesafesi %20 kısa sayılır
                    bonus = 0.8 if t.track_id == self._selected else 1.0
                    pairs.append((d * bonus, ti, ci))
        pairs.sort()
        used_t, used_c = set(), set()
        for _, ti, ci in pairs:
            if ti in used_t or ci in used_c:
                continue
            used_t.add(ti)
            used_c.add(ci)
            t, c = self.tracks[ti], candidates[ci]
            dt = max(1, frame_idx - t.last_frame)
            nvx, nvy = (c.x - t.x) / dt, (c.y - t.y) / dt   # ölçülen yeni hız
            if t.hits == 1:
                t.vx, t.vy = nvx, nvy                       # ilk eşleşme: hız doğrudan alınır
            else:
                # Hız yumuşatma: %30 eski + %70 yeni. Raket vuruşu ve sekmede top yönünü
                # aniden değiştirdiği için yeni hıza yüksek ağırlık verilir.
                t.vx = 0.3 * t.vx + 0.7 * nvx
                t.vy = 0.3 * t.vy + 0.7 * nvy
            t.x, t.y, t.last_frame = c.x, c.y, frame_idx
            t.hits += 1
            t.misses = 0
            t.history.append((frame_idx, c.x, c.y))

        for ti, t in enumerate(self.tracks):
            if ti not in used_t:
                t.misses = frame_idx - t.last_frame

        # --- 4) Eşleşmeyen adaylar yeni iz başlatır ---
        for ci, c in enumerate(candidates):
            if ci not in used_c:
                self.tracks.append(
                    Track(self._next_id, c.x, c.y, frame_idx, history=[(frame_idx, c.x, c.y)])
                )
                self._next_id += 1

        # --- Ölü izleri sil: onaylı izler max_miss_frames, onaysız izler 1 kayıpta silinir ---
        self.tracks = [
            t
            for t in self.tracks
            if t.misses <= (self.max_miss_frames if t.hits >= self.confirm_hits else 1)
        ]
        if len(self.tracks) > self.max_tracks:
            self.tracks.sort(key=lambda z: (z.misses, -z.hits))
            self.tracks = self.tracks[: self.max_tracks]

        # --- Topu seç: önce mevcut seçim, yoksa en çok isabet alan ve bu karede görülen iz ---
        ball_like = [t for t in self.tracks if self._is_ball_like(t)]
        chosen = next((t for t in ball_like if t.track_id == self._selected), None)
        if chosen is None and ball_like:
            chosen = max(ball_like, key=lambda z: (z.misses == 0, z.hits, z.displacement()))

        rec = {"frame": frame_idx, "n_candidates": len(candidates)}
        if chosen is None:
            self._selected = None
            rec.update(status=INVISIBLE, x=None, y=None, track_id=None)
        else:
            self._selected = chosen.track_id
            self.histories[chosen.track_id] = chosen.history
            if chosen.misses == 0:
                rec.update(status=DETECTED, x=chosen.x, y=chosen.y, track_id=chosen.track_id)
            else:
                rec.update(status=_LOST, x=None, y=None, track_id=chosen.track_id)
        return rec


# ---------------------------------------------------------------------------
# 3) Son işlem: onaylanan izi geriye yayma, kestirim, görünmeyen kareler
#    (Video bittikten sonra bütün kayıtlar üzerinde bir kez çalışır.)
# ---------------------------------------------------------------------------
def backfill_confirmed_tracks(records: List[Dict], tracker: BallTracker) -> None:
    """
    Bir iz "top" olarak onaylanmadan ÖNCEKİ ilk isabetleri de kayıtlara ekler.

    Onay için 4 isabet beklendiğinden her yörüngenin ilk birkaç karesi canlı akışta
    "görünmüyor" yazılır. Video bittikten sonra bu kareler izin geçmişinden doldurulur.
    """
    by_frame = {r["frame"]: r for r in records}
    selected_ids = {r["track_id"] for r in records if r["track_id"] is not None}
    for tid in selected_ids:
        for f, x, y in tracker.histories.get(tid, []):
            r = by_frame.get(f)
            if r is not None and r["status"] in (INVISIBLE, _LOST) and r["track_id"] in (None, tid):
                r.update(status=DETECTED, x=x, y=y, track_id=tid)


def _fit_and_eval(frames: List[int], vals: List[float], deg: int, targets: List[int]) -> List[float]:
    """En küçük kareler ile deg dereceli polinom uydurup hedef karelerde değerini döndürür."""
    deg = min(deg, len(frames) - 1)      # nokta sayısı az ise derece düşürülür
    coef = np.polyfit(np.array(frames, float), np.array(vals, float), deg)
    return list(np.polyval(coef, np.array(targets, float)))


def estimate_gaps(records: List[Dict], max_gap_frames: int = 8, context: int = 4) -> None:
    """
    İLERİ HEDEF - bulanıklık / kısa örtülme sonrasında takibi sürdürme.

    Aynı ize ait iki tespit arasındaki kısa boşluklar (<= 8 kare, ~0.27 sn) için, boşluğun
    iki yanındaki en fazla 4'er tespit kullanılarak:
        x(t) = a·t + b            (yatayda hava direnci ihmal -> sabit hız -> doğrusal)
        y(t) = a·t² + b·t + c     (düşeyde yerçekimi -> sabit ivme -> parabol)
    modeli uydurulur ve boşluk kareleri ESTIMATED ("kestirim") olarak doldurulur.
    Daha uzun boşluklar güvenilir kestirilemez; kalan kayıplar INVISIBLE olur.
    """
    det_idx = [i for i, r in enumerate(records) if r["status"] == DETECTED]
    for a, b in zip(det_idx, det_idx[1:]):
        ra, rb = records[a], records[b]
        gap = rb["frame"] - ra["frame"] - 1
        if gap <= 0 or gap > max_gap_frames or ra["track_id"] != rb["track_id"]:
            continue
        pos_a = det_idx.index(a)
        left = [records[i] for i in det_idx[max(0, pos_a - context + 1): pos_a + 1]]
        right = [records[i] for i in det_idx[pos_a + 1: pos_a + 1 + context]]
        ctx = [r for r in left + right if r["track_id"] == ra["track_id"]]
        fs = [r["frame"] for r in ctx]
        targets = [records[i]["frame"] for i in range(a + 1, b)]
        xs = _fit_and_eval(fs, [r["x"] for r in ctx], 1, targets)
        ys = _fit_and_eval(fs, [r["y"] for r in ctx], 2, targets)
        for k, i in enumerate(range(a + 1, b)):
            records[i].update(status=ESTIMATED, x=xs[k], y=ys[k], track_id=ra["track_id"])
    for r in records:
        if r["status"] == _LOST:
            r.update(status=INVISIBLE, x=None, y=None)


def invisible_intervals(records: List[Dict], fps: float, min_frames: int = 3) -> List[Dict]:
    """
    TEMEL HEDEF - topun görünmediği kareleri belirtme.

    Art arda en az min_frames (3) kare INVISIBLE olan bölümleri zaman aralığı olarak toplar
    (ozet.json -> "gorunmeyen_araliklar"). Tek tek kareler yorunge.csv'de "gorunmuyor" yazar.
    """
    out, start = [], None
    for i, r in enumerate(records + [{"status": None, "frame": None}]):   # son eleman: kapanış
        if r["status"] == INVISIBLE:
            if start is None:
                start = i
        elif start is not None:
            f0, f1 = records[start]["frame"], records[i - 1]["frame"]
            if f1 - f0 + 1 >= min_frames:
                out.append(
                    {
                        "bas_kare": f0,
                        "bit_kare": f1,
                        "bas_sn": round(f0 / fps, 2),
                        "bit_sn": round(f1 / fps, 2),
                        "kare_sayisi": f1 - f0 + 1,
                    }
                )
            start = None
    return out


# ---------------------------------------------------------------------------
# 4) İleri hedef: masa bölgesi ve sekme tespiti
# ---------------------------------------------------------------------------
def estimate_table_mask(frame: np.ndarray) -> Optional[np.ndarray]:
    """
    Masanın üst yüzeyini yaklaşık olarak bulur (sekme adayının masa üzerinde olduğunu doğrulamak için).

    Masa mavidir: HSV'de H 95-130, S >= 70, V >= 40 aralığı eşiklenir, 25x25 kapama ile
    çizgiler/yansımalar doldurulur, en büyük mavi bölgenin dışbükey zarfı masa kabul edilir
    (karenin %5'inden küçükse masa bulunamadı sayılır). Top masaya değdiğinde merkezi yüzeyin
    biraz üstünde olduğundan maske 80 px yukarı doğru genişletilir.
    Dönüş: 0/255 masa bandı maskesi veya None.
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, (95, 70, 40), (130, 255, 255))
    blue = cv2.morphologyEx(
        blue, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
    )
    contours, _ = cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    biggest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(biggest) < 0.05 * frame.shape[0] * frame.shape[1]:
        return None
    table = np.zeros(frame.shape[:2], np.uint8)
    cv2.drawContours(table, [cv2.convexHull(biggest)], -1, 255, -1)
    # 1 px genişlik, 81 px yükseklik çekirdek; anchor alt uçta -> yalnızca YUKARI genişletir
    band = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 81))
    return cv2.dilate(table, band, anchor=(0, 80))


def detect_bounces(
    records: List[Dict],
    table_mask=None,
    window: int = 3,
    min_vy: float = 1.5,
    min_separation: int = 8,
) -> List[Dict]:
    """
    İLERİ HEDEF - düşey (y) yön değişiminden masa üzerinde sekme adayları.

    Yan görünüşte top masaya düşerken y büyür (aşağı), sektikten sonra y küçülür (yukarı).
    Bir nokta p sekme sayılır, eğer:
        1) p'den window (3) nokta önce -> p arası düşey hız  vy > +min_vy  (aşağı iniyor),
           p -> window nokta sonrası düşey hız                vy < -min_vy  (yukarı çıkıyor),
        2) yatay yön değişmiyor: x yönü dönerse bu bir RAKET VURUŞUDUR, sekme değildir,
        3) p komşularına göre yerel en alt noktadır (en büyük y),
        4) (masa maskesi varsa) p masa yüzeyi bandının içindedir,
        5) bir önceki sekmeden en az min_separation (8) kare sonradır (aynı sekme iki kez sayılmaz).
    Kestirim noktaları da kullanılır; böylece sekme anında top kısa süre kaybolsa da karar verilebilir.

    table_mask: sabit maske (np.ndarray) ya da kare numarası alıp o andaki maskeyi döndüren
    fonksiyon (el kamerası hafif kaydığı için masa 5 sn'de bir yeniden bulunur).
    """
    pts = [r for r in records if r["status"] in (DETECTED, ESTIMATED)]
    bounces: List[Dict] = []
    for i in range(window, len(pts) - window):
        p, a, b = pts[i], pts[i - window], pts[i + window]
        if not (a["track_id"] == p["track_id"] == b["track_id"]):
            continue    # üç nokta aynı yörüngeye ait değil
        d1, d2 = p["frame"] - a["frame"], b["frame"] - p["frame"]
        if d1 <= 0 or d2 <= 0 or d1 > 2 * window or d2 > 2 * window:
            continue    # aralarında uzun boşluk var, hız güvenilir değil
        vy1, vy2 = (p["y"] - a["y"]) / d1, (b["y"] - p["y"]) / d2
        vx1, vx2 = (p["x"] - a["x"]) / d1, (b["x"] - p["x"]) / d2
        if vy1 < min_vy or vy2 > -min_vy:
            continue    # 1) aşağı -> yukarı dönüş yok
        if vx1 * vx2 < 0 and abs(vx1) > 1 and abs(vx2) > 1:
            continue    # 2) yatay yön döndü -> raket vuruşu
        if p["y"] < max(q["y"] for q in pts[i - 1: i + 2]):
            continue    # 3) yerel en alt nokta değil
        tm = table_mask(p["frame"]) if callable(table_mask) else table_mask
        if tm is not None:
            xi = int(np.clip(round(p["x"]), 0, tm.shape[1] - 1))
            yi = int(np.clip(round(p["y"]), 0, tm.shape[0] - 1))
            if tm[yi, xi] == 0:
                continue    # 4) masa üzerinde değil (ör. yerde veya havada)
        if bounces and p["frame"] - bounces[-1]["frame"] < min_separation:
            continue    # 5) bir önceki sekmeye çok yakın
        bounces.append({"frame": p["frame"], "x": p["x"], "y": p["y"]})
    return bounces


# ---------------------------------------------------------------------------
# 5) Çizim ve kayıt
# ---------------------------------------------------------------------------
_COLORS = {DETECTED: (0, 220, 0), ESTIMATED: (255, 0, 255), INVISIBLE: (0, 0, 255)}   # BGR
_LABELS = {DETECTED: "TOP", ESTIMATED: "TOP (kestirim)", INVISIBLE: "TOP GORUNMUYOR"}


def draw_overlay(
    frame: np.ndarray,
    records: List[Dict],
    idx: int,
    bounces_by_frame: Dict[int, Dict],
    fps: float,
    tail: int = 20,
) -> np.ndarray:
    """
    records[idx] karesinin üzerine çizer:
        - son tail (20) karelik iz: sarı = tespit, mor = kestirim
        - topun konumunda daire: yeşil = tespit, mor = kestirim
        - son 0.4 sn içindeki sekme: turuncu daire + "SEKME"
        - sol üstte zaman ve durum yazısı (kırmızı "TOP GORUNMUYOR" dahil)
    """
    r = records[idx]
    lo = max(0, idx - tail)
    prev = None
    for q in records[lo: idx + 1]:
        if q["x"] is None:
            prev = None        # görünmeyen karede iz kesilir
            continue
        cur = (int(q["x"]), int(q["y"]))
        if prev is not None:
            cv2.line(frame, prev, cur, (0, 255, 255) if q["status"] == DETECTED else (255, 0, 255), 2, cv2.LINE_AA)
        prev = cur
    color = _COLORS[r["status"]]
    if r["x"] is not None:
        cv2.circle(frame, (int(r["x"]), int(r["y"])), 14, color, 2, cv2.LINE_AA)
    for f in range(r["frame"] - int(0.4 * fps), r["frame"] + 1):
        b = bounces_by_frame.get(f)
        if b:
            cv2.circle(frame, (int(b["x"]), int(b["y"])), 18, (0, 140, 255), 3, cv2.LINE_AA)
            cv2.putText(frame, "SEKME", (int(b["x"]) + 20, int(b["y"])), 0, 0.7, (0, 140, 255), 2)
    cv2.putText(
        frame, f"{r['frame'] / fps:6.2f} sn  {_LABELS[r['status']]}", (12, 32), 0, 0.9, color, 2
    )
    return frame


def trajectory_image(background: np.ndarray, records: List[Dict], bounces: List[Dict], path: str) -> None:
    """
    TEMEL HEDEF - hareket yolunu görüntü üzerine çizme (tek özet görsel).
    Arka plan karartılır; yörünge çizgisinin rengi zamanla maviden kırmızıya geçer (JET renk
    haritası), beyaz daireler sekmelerdir. Farklı izler veya 3 kareden uzun boşluklar birleştirilmez.
    """
    img = (background * 0.5).astype(np.uint8)
    pts = [r for r in records if r["x"] is not None]
    if pts:
        f0, f1 = pts[0]["frame"], pts[-1]["frame"]
        for a, b in zip(pts, pts[1:]):
            if b["frame"] - a["frame"] > 3 or a["track_id"] != b["track_id"]:
                continue
            ratio = (a["frame"] - f0) / max(1, f1 - f0)
            col = cv2.applyColorMap(np.uint8([[ratio * 255]]), cv2.COLORMAP_JET)[0, 0]
            cv2.line(img, (int(a["x"]), int(a["y"])), (int(b["x"]), int(b["y"])),
                     tuple(int(v) for v in col), 2, cv2.LINE_AA)
    for b in bounces:
        cv2.circle(img, (int(b["x"]), int(b["y"])), 9, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(path, img)


def save_records(records: List[Dict], fps: float, path: str) -> None:
    """Kare bazında sonuç: kare, zaman (sn), durum, x, y, iz numarası, aday sayısı."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kare", "zaman_sn", "durum", "x", "y", "iz_id", "aday_sayisi"])
        for r in records:
            w.writerow([
                r["frame"], f"{r['frame'] / fps:.3f}", r["status"],
                "" if r["x"] is None else f"{r['x']:.1f}",
                "" if r["y"] is None else f"{r['y']:.1f}",
                "" if r["track_id"] is None else r["track_id"], r["n_candidates"],
            ])


def save_bounces(bounces: List[Dict], fps: float, path: str) -> None:
    """Sekme anları: kare, zaman, x, y."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kare", "zaman_sn", "x", "y"])
        for b in bounces:
            w.writerow([b["frame"], f"{b['frame'] / fps:.3f}", f"{b['x']:.1f}", f"{b['y']:.1f}"])


def summarize(records: List[Dict], bounces: List[Dict], fps: float, ms_per_frame: float) -> Dict:
    """
    Etiket gerektirmeyen özet metrikler:
        tespit_orani       = tespit edilen kare / tüm kareler
        konum_bilinen_oran = (tespit + kestirim) / tüm kareler
    Not: Payda tüm karelerdir; top gerçekten kadrajda olmasa da kare sayılır. Gerçek başarı
    etiketlerle ölçülür (degerlendir.py).
    """
    n = len(records)
    count = {s: sum(r["status"] == s for r in records) for s in (DETECTED, ESTIMATED, INVISIBLE)}
    gaps = invisible_intervals(records, fps)
    return {
        "kare_sayisi": n,
        "sure_sn": round(n / fps, 1),
        "tespit": count[DETECTED],
        "kestirim": count[ESTIMATED],
        "gorunmuyor": count[INVISIBLE],
        "tespit_orani": round(count[DETECTED] / n, 4) if n else 0.0,
        "konum_bilinen_oran": round((count[DETECTED] + count[ESTIMATED]) / n, 4) if n else 0.0,
        "ort_aday_sayisi": round(sum(r["n_candidates"] for r in records) / n, 2) if n else 0.0,
        "farkli_iz_sayisi": len({r["track_id"] for r in records if r["track_id"] is not None}),
        "sekme_sayisi": len(bounces),
        "gorunmeyen_aralik_sayisi": len(gaps),
        "ms_kare": round(ms_per_frame, 2),
        "gorunmeyen_araliklar": gaps,
    }


def save_json(obj: Dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
