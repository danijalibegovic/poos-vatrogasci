"""Nastavak treniranja YOLOv8s od zadnje sačuvane epohe (last.pt) na lokalnom GPU-u.

batch=8 umjesto 16 jer RTX 3050 Laptop ima 4 GB VRAM-a; Ultralytics akumulira gradijente
do nominalnog batcha od 64, pa je korak optimizatora praktično isti. Ostali parametri
se čitaju iz last.pt (isti kao na Colabu).
"""
import ctypes
import os
from datetime import datetime

import pandas as pd
import torch
from ultralytics import YOLO

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(ROOT, "yolov8s_640")
LAST = os.path.join(RUN_DIR, "weights", "last.pt")
DONE = os.path.join(RUN_DIR, "GOTOVO.txt")
SESSIONS = os.path.join(RUN_DIR, "sesije.csv")
YAML = os.path.join(ROOT, "yolo_data", "dfire.yaml")


def epochs_done():
    p = os.path.join(RUN_DIR, "results.csv")
    return len(pd.read_csv(p)) if os.path.exists(p) else 0


if __name__ == "__main__":
    if os.path.exists(DONE):
        raise SystemExit("Treniranje je već završeno: " + open(DONE, encoding="utf-8").read())
    assert torch.cuda.is_available(), "PyTorch ne vidi GPU"
    # računar ne ide u stanje spavanja dok skripta radi (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)

    start, ep0 = datetime.now(), epochs_done()
    print(f"Nastavljam od epohe {ep0 + 1} | GPU: {torch.cuda.get_device_name(0)}")
    try:
        YOLO(LAST).train(resume=True, data=YAML, save_dir=RUN_DIR, device=0, batch=8, workers=4)
        with open(DONE, "w", encoding="utf-8") as f:
            f.write(f"završeno {datetime.now():%Y-%m-%d %H:%M}, epoha: {epochs_done()}")
    finally:
        row = pd.DataFrame([{"pocetak": f"{start:%Y-%m-%d %H:%M:%S}", "kraj": f"{datetime.now():%Y-%m-%d %H:%M:%S}",
                             "trajanje_min": round((datetime.now() - start).total_seconds() / 60, 1),
                             "epoha_prije": ep0, "epoha_poslije": epochs_done(),
                             "gpu": torch.cuda.get_device_name(0)}])
        row.to_csv(SESSIONS, mode="a", header=not os.path.exists(SESSIONS), index=False)
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
