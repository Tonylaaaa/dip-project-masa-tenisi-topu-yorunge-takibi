"""
capraz_kontrol.py
Çapraz Etiket Kontrol Aracı

=============================================================================
[ÜYE 3 - BİLAL] Yönerge: "Bir ekip üyesinin etiketini başka bir üye kontrol etsin."
Yavuz'un (2. üye) label_tool.py ile girdiği etiketleri başka bir üye (clips_log.csv'ye göre
Ensar) bu araçla tek tek görür ve onaylar ya da düzeltir. Araç görüntüyü yorumlamaz; yalnızca
etiketi kare üzerinde gösterir ve kontrol edenin kararını kaydeder.
=============================================================================

Kullanım:
    py src/capraz_kontrol.py --klip v2_01_part1_yavas_4s_10s --kontrol-eden Ensar
    py src/capraz_kontrol.py --klip v2_05_part4_son_0s_6s --kontrol-eden Ensar --adim 1

    --adim N : her N. etiketli kare gösterilir (varsayılan 3; 4 klip için ~230 kare).
               Bütün kareleri kontrol etmek için --adim 1.

Tuşlar:
    BOŞLUK / Enter : etiket doğru (onay)
    Sol tık        : doğru merkez burası (düzelt)
    N              : aslında top GÖRÜNMÜYOR (düzelt; etiket zaten görünmüyorsa onay)
    Z              : önceki kareye dön
    Q / ESC        : kaydet ve çık (tekrar açınca kaldığı yerden devam eder)

Çıktı: data/labels/<klip>_kontrol.csv
    frame, sonuc (onay / duzeltildi), x, y, visible, kontrol_eden
degerlendir.py, "duzeltildi" satırlarını değerlendirmede otomatik kullanır ve uyum oranını
(onay / kontrol edilen) metrik tablolarına yazar.
"""

import argparse
import csv
import os
from pathlib import Path

import cv2
import numpy as np

PROJE = Path(__file__).resolve().parent.parent
LABELS_DIR = PROJE / "data" / "labels"
RAW_DIR = PROJE / "data" / "raw"
SUTUNLAR = ["frame", "sonuc", "x", "y", "visible", "kontrol_eden"]
PENCERE = "Capraz kontrol"


def csv_oku(yol: Path) -> dict:
    """CSV'yi {kare: satır} sözlüğü olarak okur (dosya yoksa boş sözlük)."""
    if not yol.exists():
        return {}
    with open(yol, encoding="utf-8") as f:
        return {int(r["frame"]): r for r in csv.DictReader(f)}


def csv_yaz(yol: Path, satirlar: dict) -> None:
    """
    Kontrol sonuçlarını yazar. Önce geçici dosyaya yazılıp sonra yer değiştirilir;
    böylece yazma sırasında program kapanırsa eski dosya bozulmaz.
    """
    gecici = yol.with_suffix(".tmp")
    with open(gecici, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SUTUNLAR)
        w.writeheader()
        for k in sorted(satirlar):
            w.writerow({c: satirlar[k].get(c, "") for c in SUTUNLAR})
    os.replace(gecici, yol)


def kontrol_et(klip: str, kontrol_eden: str, adim: int) -> None:
    video = RAW_DIR / f"{klip}.mp4"
    etiket = csv_oku(LABELS_DIR / f"{klip}.csv")
    if not video.exists() or not etiket:
        raise SystemExit(f"Klip veya etiket bulunamadı: {klip} (data/raw/, data/labels/)")
    k_yol = LABELS_DIR / f"{klip}_kontrol.csv"
    kontrol = csv_oku(k_yol)

    kareler = sorted(etiket)[::adim]                       # kontrol edilecek kareler
    bekleyen = [k for k in kareler if k not in kontrol]    # henüz kontrol edilmemişler
    i = kareler.index(bekleyen[0]) if bekleyen else 0

    cap = cv2.VideoCapture(str(video))
    tik = {"p": None}                                      # fare tıklaması (geri çağrıdan aktarılır)

    def fare(olay, x, y, *_):
        if olay == cv2.EVENT_LBUTTONDOWN:
            tik["p"] = (x, y)

    # WINDOW_NORMAL: pencere küçültülse bile OpenCV fare koordinatlarını orijinal
    # görüntü koordinatına çevirir, tıklanan konum doğrudan piksel konumudur.
    cv2.namedWindow(PENCERE, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(PENCERE, 1280, 720)
    cv2.setMouseCallback(PENCERE, fare)

    while 0 <= i < len(kareler):
        kare = kareler[i]
        cap.set(cv2.CAP_PROP_POS_FRAMES, kare)
        ok, f = cap.read()
        if not ok:
            break
        e = etiket[kare]
        gorunur = e["visible"] == "1"
        g = f.copy()
        if gorunur:
            p = (int(e["x"]), int(e["y"]))
            cv2.circle(g, p, 14, (0, 200, 255), 2, cv2.LINE_AA)
            cv2.drawMarker(g, p, (0, 200, 255), cv2.MARKER_CROSS, 10, 1)
            # Etiketin çevresini 4 kat büyütüp sağ üste koy: küçük topun merkezde olup olmadığı görülür
            x0, y0 = int(np.clip(p[0] - 40, 0, g.shape[1] - 80)), int(np.clip(p[1] - 40, 0, g.shape[0] - 80))
            buyut = cv2.resize(f[y0:y0 + 80, x0:x0 + 80], (320, 320), interpolation=cv2.INTER_NEAREST)
            cv2.drawMarker(buyut, ((p[0] - x0) * 4, (p[1] - y0) * 4), (0, 200, 255), cv2.MARKER_CROSS, 30, 1)
            g[10:330, g.shape[1] - 330:g.shape[1] - 10] = buyut
        kk = kontrol.get(kare)
        satirlar = [f"{klip}  kare {kare}",
                    "etiket: " + (f"top ({e['x']}, {e['y']})" if gorunur else "GORUNMUYOR")
                    + ("  SEKME" if e.get("bounce") == "1" else ""),
                    "kontrol: " + ("-" if kk is None else kk["sonuc"])
                    + f"   ({len(kontrol)}/{len(kareler)})",
                    "Bosluk/Enter=dogru  tik=duzelt  N=gorunmuyor  Z=geri  Q=cik"]
        for j, s in enumerate(satirlar):
            cv2.putText(g, s, (12, 30 + 28 * j), 0, 0.75, (0, 0, 0), 4, cv2.LINE_AA)
            cv2.putText(g, s, (12, 30 + 28 * j), 0, 0.75, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imshow(PENCERE, g)

        tus = cv2.waitKey(30) & 0xFF
        yeni = None
        if tik["p"] is not None:
            x, y = tik["p"]
            tik["p"] = None
            yeni = {"sonuc": "duzeltildi", "x": x, "y": y, "visible": 1}
        elif tus in (32, 13):
            yeni = {"sonuc": "onay", "x": e["x"], "y": e["y"], "visible": e["visible"]}
        elif tus in (ord("n"), ord("N")):
            yeni = ({"sonuc": "onay", "x": -1, "y": -1, "visible": 0} if not gorunur
                    else {"sonuc": "duzeltildi", "x": -1, "y": -1, "visible": 0})
        elif tus in (ord("z"), ord("Z")):
            i = max(0, i - 1)
        elif tus in (ord("q"), ord("Q"), 27):
            break
        if yeni:
            yeni.update(frame=kare, kontrol_eden=kontrol_eden)
            kontrol[kare] = yeni
            csv_yaz(k_yol, kontrol)      # her karardan sonra hemen kaydet
            i += 1
    cap.release()
    cv2.destroyAllWindows()
    onay = sum(v["sonuc"] == "onay" for v in kontrol.values())
    print(f"Kaydedildi: {k_yol}  kontrol edilen {len(kontrol)}, onay {onay}, düzeltilen {len(kontrol) - onay}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--klip", required=True, help="ör. v2_01_part1_yavas_4s_10s")
    ap.add_argument("--kontrol-eden", required=True, help="kontrol eden kişinin adı")
    ap.add_argument("--adim", type=int, default=3, help="her N. etiketli kare (varsayılan 3)")
    a = ap.parse_args()
    kontrol_et(a.klip, a.kontrol_eden, max(1, a.adim))


if __name__ == "__main__":
    main()
