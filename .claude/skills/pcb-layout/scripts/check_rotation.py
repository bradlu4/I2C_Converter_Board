"""Lay the EasyEDA/JLCPCB catalogue footprints on our pads with the angles of the CPL file, as the assembly house does.

python check_rotation.py cpl_jlcpcb.csv bom_jlcpcb.csv geometry.json placement.json [--library easyeda-std.elib]
Every catalogue pad must cover a pad of ours, and pads with the same function must meet. Comparing pad numbers alone is not enough: LEDs
number the anode 1 in the catalogue and the cathode 1 in KiCad ("pads" in assets/jlcpcb_parts.json translates). Pad overlap alone is not
enough either: a reversed diode still overlaps. Parts whose footprint is not in the library shipped with EasyEDA are listed, not passed.
"""
import argparse
import csv
import json
import sqlite3
from pathlib import Path

LIBRARY = "C:/Program Files/easyeda-pro/resources/app/assets/db/easyeda-std.elib"
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("cpl", "bom", "geometry", "placement"):
    p.add_argument(name)
p.add_argument("--library", default=LIBRARY)
a = p.parse_args()
load = lambda path: json.loads(Path(path).read_text(encoding="utf-8"))
geo, place = load(a.geometry), load(a.placement)
known = load(Path(__file__).resolve().parents[1] / "assets" / "jlcpcb_parts.json")
db = sqlite3.connect(f"file:{a.library}?mode=ro&immutable=1", uri=True)
spin = lambda x, y, r: {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[int(r) % 360]


def catalogue(number):
    """[(pad number, x, y)] in mm, y up; a part number with the same footprint may stand in ("like")."""
    row = db.execute("""select c.display_title, c.dataStr from attributes s join attributes f on f.device_uuid = s.device_uuid and f.key = 'Footprint'
        join components c on c.uuid = f.value where s.key = 'Supplier Part' and s.value = ?""", (known["like"].get(number, number),)).fetchone()
    if not row and number in known["like"]:
        row = db.execute("select display_title, dataStr from components where docType = 4 and display_title = ?", (known["like"][number],)).fetchone()
    if row:
        pads = [json.loads(line) for line in row[1].splitlines() if line.startswith('["PAD"')]
        return row[0], [(str(q[5]), q[6] * 0.0254, q[7] * 0.0254) for q in pads]


read = lambda path: list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
number = {ref: r["JLCPCB Part #"] for r in read(a.bom) for ref in r["Designator"].split(",")}
bad, good, unseen = [], [], []
for r in read(a.cpl):
    ref = r["Designator"]
    found = catalogue(number[ref])
    if not found:
        unseen.append(ref)
        continue
    x0, y0, turn = place[ref]
    ours = []
    for name, x, y, w, h, _ in geo[ref]["pads"]:
        x, y = spin(x, y, turn)
        w, h = (w, h) if turn % 180 == 0 else (h, w)
        ours.append((name, x0 + x, y0 + y, w / 2, h / 2))
    alias, cx, cy, off, swapped = known["pads"].get(number[ref], {}), float(r["Mid X"][:-2]), float(r["Mid Y"][:-2]), [], []
    for name, x, y in found[1]:
        x, y = spin(x, y, float(r["Rotation"]))
        hit = [q[0] for q in ours if abs(cx + x - q[1]) <= q[3] + 0.12 and abs(cy + y - q[2]) <= q[4] + 0.12]   # centre on the pad
        if not hit:
            off.append(name)
        elif alias.get(name, name) in {q[0] for q in ours} and alias.get(name, name) not in hit:
            swapped.append(name)
    (bad if off or swapped else good).append(f"{ref}: {found[0]}, pads beside ours {off}, on the wrong pad {swapped}" if off or swapped else ref)
print("\n".join(bad))
many = [r for r in unseen if known["rotation"].get(number[r], [0, "", ""])[1]]
print(f"{len(good)} parts fit, {len(bad)} WRONG, {len(unseen)} not in the library, of which direction matters for {len(many)}: {', '.join(many)}")
raise SystemExit(bool(bad))
