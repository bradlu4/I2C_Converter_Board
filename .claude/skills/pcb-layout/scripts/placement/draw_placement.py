"""Draw a placement for review: python draw_placement.py geometry.json placement.json out.png   (needs matplotlib)"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

W, H = 100, 80
COLOUR = {"1": "#d62728", "2": "#ff7f0e", "3": "#bcbd22", "4": "#9467bd", "5": "#1f77b4", "6": "#2ca02c", "7": "#17becf", "8": "#7f7f7f", "9": "#e377c2"}
NAME = {"1": "1xx input", "2": "2xx converters", "3": "3xx VCCA/VCCB", "4": "4xx reference, negative rail", "5": "5xx I2C", "6": "6xx AFE",
        "7": "7xx thresholds", "8": "8xx MCU", "9": "9xx USB"}
geometry, placement = (json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3])


def rotate(x, y, degrees):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[int(degrees) % 360]


fig, ax = plt.subplots(figsize=(17, 14.4))
ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=2))
for ref, (x, y, r) in placement.items():
    b = geometry[ref]["box"]
    (ax0, ay0), (ax1, ay1) = rotate(b[0], b[1], r), rotate(b[2], b[3], r)
    x0, x1, y0, y1 = min(ax0, ax1), max(ax0, ax1), min(ay0, ay1), max(ay0, ay1)
    colour = COLOUR[next(c for c in ref if c.isdigit())]
    ax.add_patch(Rectangle((x + x0, y + y0), x1 - x0, y1 - y0, fc=colour, ec=colour, alpha=0.28, lw=0.7))
    for _, px, py, w, h, _ in geometry[ref]["pads"]:
        qx, qy = rotate(px, py, r)
        w, h = (w, h) if r % 180 == 0 else (h, w)
        ax.add_patch(Rectangle((x + qx - w / 2, y + qy - h / 2), w, h, fc=colour, alpha=0.75, lw=0))
    ax.text(x + (x0 + x1) / 2, y + (y0 + y1) / 2, ref, ha="center", va="center", fontsize=min(12, max(4.2, (x1 - x0) * 1.5)))
ax.legend(handles=[Rectangle((0, 0), 1, 1, fc=COLOUR[k], alpha=0.6, label=NAME[k]) for k in COLOUR], ncol=9, loc="upper center",
          bbox_to_anchor=(0.5, -0.03), frameon=False, fontsize=10)
ax.set(xlim=(-3, W + 3), ylim=(-3, H + 3), aspect="equal", xlabel="mm", xticks=range(0, W + 1, 10))
ax.grid(alpha=0.2)
fig.tight_layout()
fig.savefig(sys.argv[3], dpi=110)
