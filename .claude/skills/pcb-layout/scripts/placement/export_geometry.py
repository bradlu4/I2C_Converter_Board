"""Write the outline and pads of every part: run with KiCad's own python.

"C:/Program Files/KiCad/10.0/bin/python.exe" export_geometry.py board.kicad_pcb geometry.json
Lengths in mm relative to the footprint origin, y up, for rotation 0. Every part must have rotation 0 and a courtyard.
"""
import json
import sys

import pcbnew

mm = lambda v: round(v / 1e6, 4)
parts = {}
for fp in pcbnew.LoadBoard(sys.argv[1]).GetFootprints():
    ref, origin, courtyard = fp.GetReference(), fp.GetPosition(), fp.GetCourtyard(pcbnew.F_CrtYd)
    if fp.GetOrientationDegrees() or not courtyard.OutlineCount():
        sys.exit(f"{ref}: needs rotation 0 and a courtyard")
    box = courtyard.BBox()
    pads = []
    for pad in fp.Pads():
        if pad.GetNumber() and pad.IsOnCopperLayer():
            at, size = pad.GetPosition(), pad.GetBoundingBox()
            pads.append([pad.GetNumber(), mm(at.x - origin.x), mm(origin.y - at.y), mm(size.GetWidth()), mm(size.GetHeight()), pad.GetNetname()])
    parts[ref] = {"box": [mm(box.GetLeft() - origin.x), mm(origin.y - box.GetBottom()), mm(box.GetRight() - origin.x), mm(origin.y - box.GetTop())],
                  "pads": pads}
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as out:
    json.dump(dict(sorted(parts.items())), out, ensure_ascii=False, separators=(",", ":"))
print(len(parts), "parts")
