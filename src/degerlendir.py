"""
degerlendir.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Etiketlerle Değerlendirme

=============================================================================
[ÜYE 3 - BİLAL] Etiketleri okuma, klip karelerini uzun videonun karelerine çevirme,
çapraz kontrol düzeltmelerini uygulama ve kesinlik / duyarlılık / F1 / piksel hatası /
sekme metriklerini hesaplama.
=============================================================================

Etiketler 2. üye (Yavuz) tarafından label_tool.py ile kısa kliplerde girildi:
    data/labels/<klip>.csv           frame, x, y, visible, bounce
    data/clips_log.csv               klibin hangi uzun videodan, hangi saniyeden kesildiği
    data/labels/<klip>_kontrol.csv   (capraz_kontrol.py ile) çapraz kontrol sonuçları

Klip karesi -> uzun video karesi:
    Klip, uzun videonun start_sec saniyesinden başlar. Video 30 fps olduğu için klibin ilk karesi
    uzun videonun round(start_sec * fps) numaralı karesidir. Bu değerler, klibin ilk karesi uzun
    videonun karelerinden ±3 kare içinde piksel farkıyla aranarak doğrulandı
    (part1: 120, part2: 53, part3: 85, part4: 23).
    Böylece takip 4 uzun video üzerinde çalışırken etiketli kareler doğrudan karşılaştırılır.

Eşleşme kuralı (testten ÖNCE belirlendi):
    TOL_PX = 15 px     Top görünür etiketli karede tahmin etikete <= 15 px ise doğru pozitif (TP).
                       Tahmin yoksa veya daha uzaksa yanlış negatif (FN).
                       Yanlış yere verilen konum aynı zamanda yanlış pozitiftir (FP).
                       Top görünmüyor etiketli karede konum verilirse FP; verilmezse doğru negatif (TN).
    SEKME_TOL = 3 kare Tahmin edilen sekme, etiketli sekmeye en fazla 3 kare uzaksa doğru.
Ölçüler:
    kesinlik   = TP / (TP + FP)   -> verilen konumların ne kadarı doğru
    duyarlılık = TP / (TP + FN)   -> topun görünür olduğu karelerin ne kadarında doğru konum bulundu
    F1         = 2·K·D / (K + D)  -> ikisinin harmonik ortalaması
"""

import csv
import math
import os
from pathlib import Path
from typing import Dict, List, Optional

PROJE = Path(__file__).resolve().parent.parent
LABELS_DIR = PROJE / "data" / "labels"
CLIPS_LOG = PROJE / "data" / "clips_log.csv"

TOL_PX = 15.0
SEKME_TOL_KARE = 3


def klipleri_oku() -> List[Dict]:
    """
    clips_log.csv'yi okur. Her klip için: klip adı, kaynak video, başlangıç karesi, küme (dev/test).
    """
    if not CLIPS_LOG.exists():
        return []
    out = []
    with open(CLIPS_LOG, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fps = float(r["fps"] or 30)
            out.append({
                "klip": Path(r["clip_file"]).stem,
                "kaynak": Path(r["source_video"]).stem,
                "baslangic_kare": int(round(float(r["start_sec"]) * fps)),
                "kume": r.get("split", ""),
                "etiketleyen": r.get("owner", ""),
            })
    return out


def _klip_etiketi(klip: str) -> Dict[int, Dict]:
    """
    Bir klibin etiket dosyasını okur; varsa çapraz kontrol düzeltmelerini uygular.
    Dönüş: {klip_karesi: {"gorunur", "x", "y", "sekme"}}
    """
    yol = LABELS_DIR / f"{klip}.csv"
    if not yol.exists():
        return {}
    et = {}
    with open(yol, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            g = r["visible"].strip() == "1"
            et[int(r["frame"])] = {"gorunur": g,
                                   "x": float(r["x"]) if g else None,
                                   "y": float(r["y"]) if g else None,
                                   "sekme": r.get("bounce", "0").strip() == "1"}
    # Çapraz kontrolde "duzeltildi" denen kareler, kontrol edenin girdiği değerle değiştirilir
    kontrol = LABELS_DIR / f"{klip}_kontrol.csv"
    if kontrol.exists():
        with open(kontrol, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["sonuc"] == "duzeltildi":
                    k = int(r["frame"])
                    g = r["visible"].strip() == "1"
                    eski = et.get(k, {"sekme": False})
                    et[k] = {"gorunur": g, "x": float(r["x"]) if g else None,
                             "y": float(r["y"]) if g else None, "sekme": eski["sekme"]}
    return et


def etiketleri_oku(video: str) -> Optional[Dict[int, Dict]]:
    """
    Bir video için etiketleri, o videonun kendi kare numaralarıyla döndürür.

    - video bir uzun video ise (ör. 'part1_yavas'): o videodan kesilmiş bütün kliplerin
      etiketleri başlangıç karesi eklenerek uzun video karelerine çevrilir.
    - video bir klip ise (ör. 'v2_01_part1_yavas_4s_10s'): klip etiketleri olduğu gibi döner.
    Etiket yoksa None.
    """
    et: Dict[int, Dict] = {}
    for k in klipleri_oku():
        if k["kaynak"] == video:
            for kare, e in _klip_etiketi(k["klip"]).items():
                et[k["baslangic_kare"] + kare] = e
        elif k["klip"] == video:
            et.update(_klip_etiketi(k["klip"]))
    return et or None


def capraz_kontrol_ozeti(video: str) -> Optional[Dict]:
    """Çapraz kontrol: kontrol edilen kare sayısı ve iki etiketleyici arasındaki uyum oranı."""
    n = onay = 0
    for k in klipleri_oku():
        if video not in (k["kaynak"], k["klip"]):
            continue
        yol = LABELS_DIR / f"{k['klip']}_kontrol.csv"
        if yol.exists():
            with open(yol, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    n += 1
                    onay += r["sonuc"] == "onay"
    if n == 0:
        return None
    return {"kontrol_edilen_kare": n, "uyum_orani": round(onay / n, 4), "duzeltilen_kare": n - onay}


def konum_metrikleri(kayitlar: List[Dict], etiket: Dict[int, Dict], tol_px: float = TOL_PX) -> Dict:
    """
    Etiketli karelerde takip sonucunu değerlendirir.

    kayitlar: tracker kayıtları [{frame, status, x, y, ...}]; x None ise "görünmüyor" tahmini.
    Not: "kestirim" (boşluk doldurma) ile verilen konumlar da tahmin sayılır; kestirimin
    doğruluğu da böylece ölçülmüş olur.
    """
    tahmin = {r["frame"]: r for r in kayitlar}
    tp = fp = fn = tn = 0
    hatalar = []
    n_gorunur = n_gorunmez = 0
    for kare, e in etiket.items():
        r = tahmin.get(kare)
        if r is None:   # işlenmeyen kare (videonun ilk/son karesi gibi)
            continue
        var = r["x"] is not None
        if e["gorunur"]:
            n_gorunur += 1
            if var:
                d = math.hypot(r["x"] - e["x"], r["y"] - e["y"])
                hatalar.append(d)
                if d <= tol_px:
                    tp += 1
                else:          # yanlış yerde konum: hem topu kaçırdık hem yanlış alarm verdik
                    fn += 1
                    fp += 1
            else:
                fn += 1
        else:
            n_gorunmez += 1
            if var:
                fp += 1
            else:
                tn += 1
    kesinlik = tp / (tp + fp) if tp + fp else None
    duyarlilik = tp / (tp + fn) if tp + fn else None
    f1 = (2 * kesinlik * duyarlilik / (kesinlik + duyarlilik)
          if kesinlik and duyarlilik else None)
    hatalar.sort()
    yuv = lambda v: None if v is None else round(v, 4)
    return {
        "etiketli_kare": n_gorunur + n_gorunmez,
        "top_gorunur_kare": n_gorunur,
        "top_gorunmez_kare": n_gorunmez,
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "kesinlik": yuv(kesinlik),
        "duyarlilik": yuv(duyarlilik),
        "F1": yuv(f1),
        # Etiketlerde "görünmüyor" karesi yoksa bu ölçü hesaplanamaz (None)
        "gorunmeyen_kare_dogrulugu": yuv(tn / n_gorunmez) if n_gorunmez else None,
        "ort_piksel_hatasi": round(sum(hatalar) / len(hatalar), 2) if hatalar else None,
        "medyan_piksel_hatasi": round(hatalar[len(hatalar) // 2], 2) if hatalar else None,
    }


def sekme_metrikleri(tahmin_kareleri: List[int], etiket: Dict[int, Dict],
                     tol: int = SEKME_TOL_KARE) -> Optional[Dict]:
    """
    Sekme tespiti için kesinlik / duyarlılık.

    Yalnızca etiketli kare aralıklarına düşen tahminler sayılır (etiketsiz bölgelerdeki sekmeler
    doğru mu yanlış mı bilinmez). Etiketlerde hiç sekme işaretlenmemişse None döner, çünkü
    "hiç sekme yok" ile "sekmeler işaretlenmedi" ayırt edilemez.
    """
    etiket_kareleri = sorted(k for k, e in etiket.items() if e.get("sekme"))
    if not etiket_kareleri:
        return None
    etiketli = set(etiket)
    tahminler = [t for t in tahmin_kareleri if t in etiketli]
    kullanildi = set()
    tp = 0
    for t in tahminler:
        en_iyi = None
        for i, e in enumerate(etiket_kareleri):
            if i not in kullanildi and abs(t - e) <= tol and (
                    en_iyi is None or abs(t - e) < abs(t - etiket_kareleri[en_iyi])):
                en_iyi = i
        if en_iyi is not None:
            kullanildi.add(en_iyi)
            tp += 1
    return {
        "sekme_etiket": len(etiket_kareleri), "sekme_tahmin": len(tahminler), "sekme_TP": tp,
        "sekme_kesinlik": round(tp / len(tahminler), 4) if tahminler else None,
        "sekme_duyarlilik": round(tp / len(etiket_kareleri), 4),
    }
