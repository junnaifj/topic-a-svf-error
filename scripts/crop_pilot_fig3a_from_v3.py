#!/usr/bin/env python3
"""Crop panel (a) DSM grids from pilot_figure_v3.png — no re-plot."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
v3 = Image.open(ROOT / "figures/pilot_figure_v3.png").convert("RGB")
w, h = v3.size
arr = np.asarray(v3)
row_white = (arr.mean(axis=2) > 245).mean(axis=1)
mid = [y for y in range(int(0.32 * h), int(0.58 * h)) if row_white[y] > 0.88]
if not mid:
    raise SystemExit("no white gap found")
bands, start, prev = [], mid[0], mid[0]
for y in mid[1:]:
    if y == prev + 1:
        prev = y
    else:
        bands.append((start, prev))
        start = prev = y
bands.append((start, prev))
y_cut = max(bands, key=lambda b: b[1] - b[0])[0]
crop = v3.crop((0, 0, w, y_cut))
wf = (np.asarray(crop).mean(axis=2) > 245).mean(axis=1)
last = next(y for y in range(crop.size[1] - 1, -1, -1) if wf[y] < 0.92)
last = min(crop.size[1] - 1, last + 8)
out = ROOT / "figures/pilot_fig3a_dsm_grids_v4.png"
crop.crop((0, 0, w, last + 1)).save(out, dpi=(300, 300))
print(out, Image.open(out).size)
