"""Picture of the manufacturing files: python draw_gerber.py gerber.zip out_dir   -> top.png (as the finished board), L2.png, L3.png, L4.png"""
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from check_gerber import COPPER, H, S, holes, raster

files, out = zipfile.ZipFile(sys.argv[1]), Path(sys.argv[2])
read = lambda name: files.read(name).decode("utf-8", "replace")
drill = Image.new("L", (100 * S, H * S), 0)
pen = ImageDraw.Draw(drill)
for name in files.namelist():
    if name.startswith("Drill_"):
        for x, y, d in holes(read(name)):
            pen.ellipse([(x - d / 2) * S, (H - y - d / 2) * S, (x + d / 2) * S, (H - y + d / 2) * S], fill=255)
drill = np.asarray(drill) > 0
out.mkdir(parents=True, exist_ok=True)


def save(name, layers):
    picture = np.zeros((*drill.shape, 3), np.uint8)
    for mask, colour in layers:
        picture[mask] = colour
    Image.fromarray(picture).resize((2000, 1600), Image.LANCZOS).save(out / name)


everywhere = np.ones_like(drill)
copper = {n: raster(read(name)) for n, name in COPPER.items()}
mask, silk = raster(read("Gerber_TopSolderMaskLayer.GTS")), raster(read("Gerber_TopSilkscreenLayer.GTO"))
save("top.png", [(everywhere, (10, 75, 40)), (copper[1], (25, 120, 65)), (silk, (245, 245, 245)), (mask, (200, 190, 150)), (mask & copper[1], (215, 170, 70)), (drill, (20, 20, 20))])
for n in (2, 3, 4):
    save(f"L{n}.png", [(everywhere, (250, 250, 250)), (copper[n], (190, 110, 50)), (drill, (30, 30, 30))])
print("silkscreen on bare pads: %.2f mm2" % ((silk & mask).sum() / S ** 2))
