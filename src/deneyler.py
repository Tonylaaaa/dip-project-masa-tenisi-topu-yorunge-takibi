"""
deneyler.py
Masa Tenisi Topu Yörünge Çıkarma Projesi - Karşılaştırmalı Deneyler

Bütün deneyler YALNIZCA geliştirme kümesinde (part1_yavas, part2_hizli, part3_hizli) yapılır.
Test videosu (part4_son) yalnızca en sonda, seçilen yöntemle bir kez çalıştırılır ("test").

    py src/deneyler.py hareket     # Deney 1 [ÜYE 1 - ENSAR] : iki kare / üç kare / sabit arka plan farkı
    py src/deneyler.py renk        # Deney 2 [ÜYE 2 - YAVUZ] : HSV ve Lab renk maskesi (piksel düzeyi)
    py src/deneyler.py yontem      # Deney 3 [ÜYE 3 - BİLAL] : 6 yöntemle takip karşılaştırması
    py src/deneyler.py parametre   # Deney 4 [ÜYE 3 - BİLAL] : hareket eşiği ve dairesellik eşiği
    py src/deneyler.py zor         # Deney 5 [ÜYE 3 - BİLAL] : karanlık ve gürültü (dijital zorlaştırma)
    py src/deneyler.py etiket      # Deney 6 [ÜYE 3 - BİLAL] : etiket tutarlılık kontrolü
    py src/deneyler.py test        # Final test: seçilen yöntem, part4_son, işaretli video
    py src/deneyler.py hepsi       # hepsi sırayla (~20 dk)

Sonuçlar results/ altına yazılır (her deney kendi klasörüne; tablolar .md ve .csv).
Not: Deney 3-5 hız için paralel süreçlerle çalışır; tablolardaki ms_kare değerleri bu yüzden
tek başına çalıştırmaya göre yüksektir.
"""

import argparse
import csv
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

import main as M
from color_mask import get_color_mask
from motion_mask import MotionMaskExtractor

RESULTS = M.PROJE / "results"


def _tablo(satirlar, klasor: Path, ad: str, sutun=None):
    """Satır listesini .csv ve .md tablo olarak yazar."""
    klasor.mkdir(parents=True, exist_ok=True)
    sutun = sutun or list(satirlar[0])
    with open(klasor / f"{ad}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sutun, extrasaction="ignore")
        w.writeheader()
        w.writerows(satirlar)
    with open(klasor / f"{ad}.md", "w", encoding="utf-8") as f:
        f.write("| " + " | ".join(sutun) + " |\n|" + "---|" * len(sutun) + "\n")
        for s in satirlar:
            f.write("| " + " | ".join("" if s.get(c) is None else str(s.get(c)) for c in sutun) + " |\n")
    print(f"  -> {klasor / (ad + '.md')}")


# =============================================================================
# Deney 1 - [ÜYE 1 - ENSAR] Kare farkı yöntemlerinin karşılaştırılması
# Ensar'ın run_comparative_experiment fonksiyonu; birleşik video yerine 4 parça videonun
# geliştirme kümesindeki her videoda (ilk 300 kare) çalışacak şekilde uyarlandı.
# Ölçüler: ortalama süre (ms), maskedeki ortalama beyaz piksel (hareketli alan),
#          ortalama bağlı bileşen sayısı (aday leke sayısı).
# =============================================================================
def deney_hareket(max_frames: int = 300) -> None:
    print("Deney 1: kare farkı yöntemleri (geliştirme kümesi)")
    klasor = RESULTS / "deney1_hareket_yontemleri"
    satirlar = []
    for v in M.GELISTIRME:
        cap = cv2.VideoCapture(str(M.video_bul(v)))
        # Ensar'ın parametreleri: two_frame ve static_bg için açma 3 (gürültü çok),
        # three_frame için açma 1 (küçük top erimesin)
        extractors = {
            "two_frame": MotionMaskExtractor(method="two_frame", blur_ksize=5, thresh_val=20,
                                             open_ksize=3, close_ksize=11),
            "three_frame": MotionMaskExtractor(method="three_frame", blur_ksize=5, thresh_val=20,
                                               open_ksize=1, close_ksize=11),
            "static_bg": MotionMaskExtractor(method="static_bg", blur_ksize=5, thresh_val=20,
                                             open_ksize=3, close_ksize=11),
        }
        stats = {n: {"ms": 0.0, "px": [], "blob": []} for n in extractors}
        frame_idx, saved = 0, 0
        while frame_idx < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            panels = [cv2.resize(frame, (480, 270))]
            cv2.putText(panels[0], f"{v} kare {frame_idx}", (10, 24), 0, 0.6, (0, 255, 255), 2)
            for name, ext in extractors.items():
                t0 = time.perf_counter()
                mask = ext.process_frame(frame)
                stats[name]["ms"] += (time.perf_counter() - t0) * 1000.0
                n_lab, _, _, _ = cv2.connectedComponentsWithStats(mask)   # 0 = arka plan etiketi
                stats[name]["px"].append(int(np.count_nonzero(mask)))
                stats[name]["blob"].append(max(0, n_lab - 1))
                p = cv2.resize(cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR), (480, 270))
                cv2.putText(p, f"{name} | Aday: {n_lab - 1}", (10, 24), 0, 0.6, (0, 255, 0), 2)
                panels.append(p)
            if frame_idx > 5 and frame_idx % 60 == 0 and saved < 4:
                # 2x2 pano: orijinal | two_frame / three_frame | static_bg
                (klasor / v).mkdir(parents=True, exist_ok=True)
                grid = np.vstack((np.hstack(panels[:2]), np.hstack(panels[2:])))
                cv2.imwrite(str(klasor / v / f"karsilastirma_kare_{frame_idx:04d}.png"), grid)
                saved += 1
            frame_idx += 1
        cap.release()
        for name, d in stats.items():
            satirlar.append({"video": v, "yontem": name,
                             "ort_ms": round(d["ms"] / max(1, frame_idx), 2),
                             "ort_beyaz_piksel": round(float(np.mean(d["px"])), 1),
                             "ort_bilesen_sayisi": round(float(np.mean(d["blob"])), 2)})
    _tablo(satirlar, klasor, "sonuclar")


# =============================================================================
# Deney 2 - [ÜYE 2 - YAVUZ] HSV ve Lab renk maskelerinin piksel düzeyinde karşılaştırılması
# Yavuz'un get_color_mask fonksiyonu ve eşikleri kullanılır (4 videonun geliştirme kümesinde).
#   top_kapsama        : top merkezinin 5x5 komşuluğunda maskeye giren piksel oranı (yüksek = iyi)
#   yanlis_alarm_alani : karenin maskeye giren piksel oranı; çoğu top dışı beyaz bölge (düşük = iyi)
# Top merkezleri: Deney 6 Yavuz'un etiketlerinin topla hizalı olmadığını gösterdiği için
# hareket yöntemiyle takip edilip "tespit" durumundaki konumlar kullanılır (Deney 3 çıktısı).
# =============================================================================
def deney_renk(ornek_adim: int = 15) -> None:
    print("Deney 2: HSV vs Lab (geliştirme kümesi, Yavuz'un eşikleri)")
    klasor = RESULTS / "deney2_hsv_lab"
    satirlar = []
    for v in M.GELISTIRME:
        yol = RESULTS / "deney3_yontem_karsilastirma" / "hareket" / v / "yorunge.csv"
        if not yol.exists():
            print(f"  {v}: önce 'yontem' deneyi çalıştırılmalı (top merkezleri için)")
            continue
        with open(yol, encoding="utf-8") as f:
            merkez = {int(r["kare"]): (float(r["x"]), float(r["y"]))
                      for r in csv.DictReader(f) if r["durum"] == "tespit"}
        secilen = dict(list(sorted(merkez.items()))[::ornek_adim])   # her 15. tespit
        cap = cv2.VideoCapture(str(M.video_bul(v)))
        sayac = {n: {"top": [], "alan": [], "ms": 0.0} for n in ("hsv", "lab")}
        i, kaydedilen = -1, 0
        while secilen:
            ok, kare = cap.read()
            i += 1
            if not ok:
                break
            if i not in secilen:
                continue
            x, y = (int(round(c)) for c in secilen.pop(i))
            paneller = [cv2.resize(kare, (480, 270))]
            for n in ("hsv", "lab"):
                t0 = time.perf_counter()
                m = get_color_mask(kare, ball_color="white", color_space=n)
                sayac[n]["ms"] += (time.perf_counter() - t0) * 1000
                yama = m[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
                sayac[n]["top"].append(float(np.count_nonzero(yama)) / max(1, yama.size))
                sayac[n]["alan"].append(float(np.count_nonzero(m)) / m.size)
                p = cv2.resize(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR), (480, 270))
                cv2.circle(p, (x * 480 // kare.shape[1], y * 270 // kare.shape[0]), 10, (0, 0, 255), 2)
                cv2.putText(p, n.upper(), (10, 24), 0, 0.7, (0, 255, 0), 2)
                paneller.append(p)
            if kaydedilen < 3 and len(sayac["hsv"]["top"]) % 10 == 5:
                (klasor / v).mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(klasor / v / f"hsv_lab_kare_{i:05d}.png"), np.hstack(paneller))
                kaydedilen += 1
        cap.release()
        for n, d in sayac.items():
            k = max(1, len(d["top"]))
            satirlar.append({"video": v, "renk_uzayi": n.upper(), "ornek_kare": len(d["top"]),
                             "top_kapsama": round(float(np.mean(d["top"])), 4) if d["top"] else None,
                             "yanlis_alarm_alani": round(float(np.mean(d["alan"])), 4) if d["alan"] else None,
                             "ort_ms": round(d["ms"] / k, 2)})
    if satirlar:
        _tablo(satirlar, klasor, "sonuclar")


# =============================================================================
# Deney 3-5 ve test - [ÜYE 3 - BİLAL] Takip düzeyinde karşılaştırmalar
# =============================================================================
def _kos(is_):
    """Paralel çalıştırma için: (deney_adı, video, yöntem, çıktı_klasörü, ek_parametreler) -> özet."""
    etiket, v, yontem, cikti, kw = is_
    ozet = M.videoyu_isle(M.video_bul(v), yontem, cikti, **kw)
    ozet["deney"] = etiket
    ozet.update({k: kw[k] for k in ("isik", "gurultu", "hareket_esik", "dairesellik_min") if k in kw})
    return ozet


def _paralel(isler):
    """İşleri (çekirdek sayısı - 1) süreçte paralel çalıştırır."""
    n = max(1, min(len(isler), (os.cpu_count() or 2) - 1))
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(_kos, isler))


def _kume_ozeti(satirlar, anahtar):
    """Video satırlarını deney bazında kare ağırlıklı ortalamayla birleştirir (geliştirme toplamı)."""
    gruplar = {}
    for s in satirlar:
        gruplar.setdefault(s[anahtar], []).append(s)
    out = []
    for k, ss in gruplar.items():
        n = sum(s["kare_sayisi"] for s in ss)
        o = {anahtar: k, "kare_sayisi": n}
        for c in ("tespit_orani", "konum_bilinen_oran", "ort_aday_sayisi", "ms_kare"):
            o[c] = round(sum(s[c] * s["kare_sayisi"] for s in ss) / n, 4)
        o["farkli_iz_sayisi"] = sum(s["farkli_iz_sayisi"] for s in ss)
        o["sekme_sayisi"] = sum(s["sekme_sayisi"] for s in ss)
        # Etiketli karelerde doğruluk: TP/FP/FN videolar üzerinden toplanır, sonra oranlar
        # hesaplanır (videoların F1 ortalaması değil, bütün etiketli karelerin ortak F1'i).
        tp, fp, fn = (sum(s.get(x, 0) or 0 for s in ss) for x in ("TP", "FP", "FN"))
        if tp + fp + fn:
            p = tp / (tp + fp) if tp + fp else 0.0
            r = tp / (tp + fn) if tp + fn else 0.0
            o.update(etiketli_kare=sum(s.get("etiketli_kare", 0) or 0 for s in ss),
                     kesinlik=round(p, 4), duyarlilik=round(r, 4),
                     F1=round(2 * p * r / (p + r), 4) if p + r else 0.0)
            hatalar = [s["medyan_piksel_hatasi"] for s in ss if s.get("medyan_piksel_hatasi") is not None]
            if hatalar:
                o["medyan_px_video_ort"] = round(sum(hatalar) / len(hatalar), 2)
        out.append(o)
    return out


def deney_yontem() -> None:
    print("Deney 3: yöntem karşılaştırması (geliştirme kümesi, 6 yöntem)")
    klasor = RESULTS / "deney3_yontem_karsilastirma"
    # Yöntemler parametre seçiminden ÖNCEKİ varsayılanlarla (eşik 20, dairesellik 0.5)
    # karşılaştırılır; parametreler Deney 4'te seçilen yöntem için ayarlanır.
    kw = {"hareket_esik": 20, "dairesellik_min": 0.5}
    isler = [(y, v, y, klasor / y / v, kw) for y in M.YONTEMLER for v in M.GELISTIRME]
    satirlar = _paralel(isler)
    M.tablo_yaz(satirlar, klasor, "video_bazinda")
    _tablo(_kume_ozeti(satirlar, "deney"), klasor, "gelistirme_toplami")


def deney_parametre() -> None:
    print(f"Deney 4: parametre seçimi ({M.SECILEN_YONTEM}, geliştirme kümesi)")
    klasor = RESULTS / "deney4_parametre"
    # Her satırda tek parametre değişir, diğeri başlangıç değerinde (eşik 20, dairesellik 0.5) kalır.
    ayarlar = [("esik10", {"hareket_esik": 10, "dairesellik_min": 0.5}),
               ("esik20_baslangic", {"hareket_esik": 20, "dairesellik_min": 0.5}),
               ("esik30", {"hareket_esik": 30, "dairesellik_min": 0.5}),
               ("dairesellik0.3", {"hareket_esik": 20, "dairesellik_min": 0.3}),
               ("dairesellik0.7_secilen", {"hareket_esik": 20, "dairesellik_min": 0.7})]
    isler = [(ad, v, M.SECILEN_YONTEM, None, kw) for ad, kw in ayarlar for v in M.GELISTIRME]
    satirlar = _paralel(isler)
    _tablo(_kume_ozeti(satirlar, "deney"), klasor, "gelistirme_toplami")


def deney_zor() -> None:
    print("Deney 5: zorlaştırıcı koşullar (geliştirme kümesi, dijital)")
    klasor = RESULTS / "deney5_zorlastirici_kosullar"
    kosullar = [("normal", {}), ("karanlik_x0.5", {"isik": 0.5}), ("gurultu_std15", {"gurultu": 15.0})]
    isler = []
    for y in ("hareket", M.SECILEN_YONTEM):
        for ad, kw in kosullar:
            for v in M.GELISTIRME:
                # Örnek görseller yalnızca part2 için kaydedilir (yer kaplamasın)
                cikti = klasor / f"{y}_{ad}" / v if v == "part2_hizli" else None
                isler.append((f"{y} / {ad}", v, y, cikti, kw))
    satirlar = _paralel(isler)
    _tablo(_kume_ozeti(satirlar, "deney"), klasor, "gelistirme_toplami")


# =============================================================================
# Deney 6 - [ÜYE 3 - BİLAL] Etiket tutarlılık kontrolü
# Yavuz'un etiketleri doğru cevap olarak kullanılmadan önce kontrol edilir: her klipte takip
# edilen top konumu (hareket yöntemi, "tespit" kareleri) ile etiket arasındaki mesafe ölçülür.
# Etiket karesi f ile video karesi f+s (s = -2..+2) eşleştirilerek olası kare kayması da aranır.
# Tutarlı etiketlerde s=0'da mesafelerin çoğu birkaç piksel olmalıdır. Ayrıca topun çevresi
# büyütülerek etiket (yeşil) ve takip (kırmızı) aynı görselde gösterilir.
# =============================================================================
def deney_etiket() -> None:
    print("Deney 6: etiket tutarlılık kontrolü (Yavuz'un klip etiketleri)")
    klasor = RESULTS / "deney6_etiket_kontrolu"
    satirlar = []
    for k in M.D.klipleri_oku():
        klip = k["klip"]
        cikti = klasor / klip
        M.videoyu_isle(M.video_bul(klip), "hareket", cikti, dairesellik_min=0.5)
        with open(cikti / "yorunge.csv", encoding="utf-8") as f:
            tr = {int(r["kare"]): (float(r["x"]), float(r["y"])) for r in csv.DictReader(f)
                  if r["durum"] == "tespit"}
        etiket = M.D._klip_etiketi(klip)
        for s in (-2, -1, 0, 1, 2):
            d = sorted(math.hypot(tr[f + s][0] - e["x"], tr[f + s][1] - e["y"])
                       for f, e in etiket.items() if e["gorunur"] and f + s in tr)
            if d:
                satirlar.append({"klip": klip, "kare_kaymasi": s, "eslesen_kare": len(d),
                                 "medyan_px": round(d[len(d) // 2], 1),
                                 "oran_15px_ici": round(sum(v <= 15 for v in d) / len(d), 3)})
        # Görsel kanıt: 8 karede topun çevresi 3 kat büyütülmüş (yeşil = etiket, kırmızı = takip)
        cap = cv2.VideoCapture(str(M.video_bul(klip)))
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        parcalar = []
        for f in np.linspace(15, n - 20, 8).astype(int):
            if f not in etiket or not etiket[f]["gorunur"]:
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
            ok, img = cap.read()
            if not ok:
                continue
            lx, ly = int(etiket[f]["x"]), int(etiket[f]["y"])
            x0 = int(np.clip(lx - 60, 0, img.shape[1] - 120))
            y0 = int(np.clip(ly - 60, 0, img.shape[0] - 120))
            big = cv2.resize(img[y0:y0 + 120, x0:x0 + 120], (360, 360), interpolation=cv2.INTER_NEAREST)
            cv2.circle(big, ((lx - x0) * 3, (ly - y0) * 3), 7, (0, 255, 0), 2)
            if f in tr:
                cv2.circle(big, (int((tr[f][0] - x0) * 3), int((tr[f][1] - y0) * 3)), 7, (0, 0, 255), 2)
            cv2.putText(big, f"kare {f}", (6, 26), 0, 0.8, (0, 255, 255), 2)
            parcalar.append(big)
        cap.release()
        if len(parcalar) >= 2:
            parcalar = parcalar[:8] + [np.zeros_like(parcalar[0])] * ((4 - len(parcalar) % 4) % 4)
            satir = [np.hstack(parcalar[i:i + 4]) for i in range(0, len(parcalar), 4)]
            cv2.imwrite(str(klasor / f"{klip}_etiket_yesil_takip_kirmizi.jpg"), np.vstack(satir))
    _tablo(satirlar, klasor, "sonuclar")


def final_test() -> None:
    print(f"Final test: {M.SECILEN_YONTEM} -> {M.TEST}")
    klasor = RESULTS / "test"
    satirlar = [M.videoyu_isle(M.video_bul(v), M.SECILEN_YONTEM, klasor / v, video_yaz=True,
                               ara_kare=300) for v in M.TEST]
    M.tablo_yaz(satirlar, klasor)


DENEYLER = {"hareket": deney_hareket, "yontem": deney_yontem, "renk": deney_renk,
            "parametre": deney_parametre, "zor": deney_zor, "etiket": deney_etiket,
            "test": final_test}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deney", choices=list(DENEYLER) + ["hepsi"])
    a = ap.parse_args()
    for ad, f in DENEYLER.items():
        if a.deney in (ad, "hepsi"):
            t0 = time.time()
            f()
            print(f"  ({time.time() - t0:.0f} sn)")
