"""Build the JLCPCB order package from files exported by easyeda_api/export.js (sch, pcb, bom, pnp, gerber).

python easyeda_fab.py EXPORT_DIR parts.json geometry.json placement.json -o hardware/fab/revA

Writes gerbers.zip, bom_jlcpcb.csv, cpl_jlcpcb.csv, hand_solder.csv, assembly_top.pdf and report.txt, and
optional_ic_bom.csv / optional_ic_cpl.csv (the rows to add when JLCPCB also places the ICs that LCSC does not stock).
Run check_rotation.py on the result. Nothing is uploaded or ordered.
Stops (exit code 1) when the export disagrees with the approved parts or placement. Rotation corrections: assets/jlcpcb_parts.json.
"""
import argparse
import csv
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

UPLOAD = {"Gerber_TopLayer.GTL", "Gerber_InnerLayer1.G1", "Gerber_InnerLayer2.G2", "Gerber_BottomLayer.GBL", "Gerber_TopSolderMaskLayer.GTS",
          "Gerber_BottomSolderMaskLayer.GBS", "Gerber_TopPasteMaskLayer.GTP", "Gerber_TopSilkscreenLayer.GTO", "Gerber_BottomSilkscreenLayer.GBO",
          "Gerber_BoardOutlineLayer.GKO", "Drill_PTH_Through.DRL", "Drill_NPTH_Through.DRL"}
# Left out on purpose: documentation layers from the KiCad import, bottom paste (thermal pads only, nothing is fitted there) and the
# separate via drill list, whose holes are already in Drill_PTH_Through.DRL (checked below).
natural = lambda ref: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", ref)]
mm = lambda text: float(text.replace("mm", ""))
load = lambda path: json.loads(Path(path).read_text(encoding="utf-8"))


def table(path):
    with open(path, encoding="utf-16", newline="") as f:             # EasyEDA writes UTF-16 with tabs and calls it CSV
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:     # byte order mark: Excel then shows Chinese correctly
        csv.writer(f).writerows([header, *rows])


def drills(text):
    tool, out = "", set()
    for line in text.splitlines():
        if re.fullmatch(r"T\d+", line):
            tool = line
        elif line.startswith("X"):
            out.add((sizes[tool], line))
        elif m := re.fullmatch(r"(T\d+)C([\d.]+)", line):
            sizes[m[1]] = float(m[2])
    return out


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("export", type=Path), p.add_argument("parts"), p.add_argument("geometry"), p.add_argument("placement")
p.add_argument("-o", "--output", type=Path, required=True)
a = p.parse_args()
parts, geo, place = load(a.parts), load(a.geometry), load(a.placement)
known = load(Path(__file__).resolve().parents[1] / "assets" / "jlcpcb_parts.json")
wrong, report = [], []

# 1. The export must match the approved parts and placement
pnp = {r["Designator"]: r for r in table(a.export / "pnp.csv")}
bom = {ref: r for r in table(a.export / "bom.csv") for ref in r["Designator"].split(",")}
fitted = {ref for ref, v in parts.items() if v["addIntoBom"]}
if set(bom) != fitted:
    wrong.append(f"BOM references differ: {sorted(set(bom) ^ fitted)}")
if set(pnp) != set(parts):
    wrong.append(f"placement references differ: {sorted(set(pnp) ^ set(parts))}")
for ref, r in bom.items():
    v = parts.get(ref, {})
    if (r["Supplier Part"], r["Manufacturer Part"]) != (v.get("supplierId"), v.get("manufacturerId")):
        wrong.append(f"{ref}: part number {r['Supplier Part']} {r['Manufacturer Part']} instead of {v.get('supplierId')} {v.get('manufacturerId')}")
for ref, r in pnp.items():
    x, y, angle = place[ref]
    if abs(mm(r["Ref X"]) - x) > 0.006 or abs(mm(r["Ref Y"]) - y) > 0.006 or (float(r["Rotation"]) - angle) % 360 or r["Layer"] != "T":
        wrong.append(f"{ref}: exported position differs from the approved placement")

# 2. Gerber package
source = zipfile.ZipFile(a.export / "gerber.zip")
if missing := UPLOAD - set(source.namelist()):
    wrong.append(f"missing in the Gerber export: {sorted(missing)}")
sizes = {}
pth = drills(source.read("Drill_PTH_Through.DRL").decode())
sizes = {}
if extra := drills(source.read("Drill_PTH_Through_Via.DRL").decode()) - pth:
    wrong.append(f"{len(extra)} via holes are not in the main drill file")
if wrong:
    sys.exit("STOPPED\n" + "\n".join(wrong))
a.output.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(a.output / "gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(UPLOAD):
        z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), source.read(name), zipfile.ZIP_DEFLATED)   # fixed date: same input, same file

# 3. BOM and placement for the assembly house
bare = {ref for ref in fitted if ref.startswith("TP")}               # test points are copper only
lcsc = {ref: parts[ref]["supplierId"] or known["lcsc_by_mpn"].get(parts[ref]["manufacturerId"], "") for ref in fitted - bare}
machine = sorted((r for r, c in lcsc.items() if c), key=natural)
hand = sorted((r for r, c in lcsc.items() if not c), key=natural)
groups = defaultdict(list)
for ref in machine:
    groups[lcsc[ref], parts[ref]["manufacturerId"], pnp[ref]["Footprint"].split(":")[-1]].append(ref)
write(a.output / "bom_jlcpcb.csv", ["Comment", "Designator", "Footprint", "JLCPCB Part #"],
      [[mpn, ",".join(refs), footprint, code] for (code, mpn, footprint), refs in groups.items()])
line = lambda ref, extra: [ref, f"{mm(pnp[ref]['Mid X']):.3f}mm", f"{mm(pnp[ref]['Mid Y']):.3f}mm", "Top", int(float(pnp[ref]["Rotation"]) + extra) % 360]
turn = {ref: known["rotation"].get(lcsc[ref], [0, "", ""]) for ref in machine}
write(a.output / "cpl_jlcpcb.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"],
      [line(ref, turn[ref][0]) for ref in machine])
extra = {ref: known["optional"][parts[ref]["manufacturerId"]][0] for ref in hand if parts[ref]["manufacturerId"] in known["optional"]}
groups = defaultdict(list)
for ref in extra:
    groups[parts[ref]["manufacturerId"], pnp[ref]["Footprint"].split(":")[-1]].append(ref)
write(a.output / "optional_ic_bom.csv", ["Comment", "Designator", "Footprint", "JLCPCB Part #"], [[mpn, ",".join(refs), footprint, ""] for (mpn, footprint), refs in groups.items()])
write(a.output / "optional_ic_cpl.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], [line(ref, extra[ref]) for ref in extra])
groups = defaultdict(list)
for ref in hand:
    v = parts[ref]
    groups[v["other"]["Value"], v["manufacturerId"], v["manufacturer"] or known["maker_by_mpn"].get(v["manufacturerId"], ""), pnp[ref]["Footprint"].split(":")[-1], v["other"]["Alternate"], v["other"]["Note"]].append(ref)
write(a.output / "hand_solder.csv", ["位號", "每板數量", "數值", "原廠料號", "廠牌", "封裝", "核准替代料", "備註"],
      [[",".join(refs), len(refs), value, mpn, maker, footprint, other, note] for (value, mpn, maker, footprint, other, note), refs in groups.items()])

# 4. Assembly drawing: pin 1 (cathode for diodes and LEDs) is the dark pad
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

spin = lambda x, y, r: {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[int(r) % 360]


def rectangle(ref, x0, y0, x1, y1):
    x, y, r = place[ref]
    (ax0, ay0), (ax1, ay1) = spin(x0, y0, r), spin(x1, y1, r)
    return (x + min(ax0, ax1), y + min(ay0, ay1)), abs(ax1 - ax0), abs(ay1 - ay0)


skipped = {ref for ref in parts if ref not in fitted and not ref.startswith("H")}
pages = [("ALL PARTS   green = placed by JLCPCB, orange = solder by hand, grey = do not fit. Dark pad = pin 1 / cathode", set(parts)),
         ("SOLDER BY HAND", set(hand)), ("CHECK ROTATION IN THE JLCPCB PREVIEW", {r for r in machine if turn[r][1]})]
with PdfPages(a.output / "assembly_top.pdf", metadata={"CreationDate": None}) as pdf:
    for title, shown in pages:
        fig, ax = plt.subplots(figsize=(16.5, 11.7))
        ax.add_patch(Rectangle((0, 0), 100, 80, fc="none", ec="k", lw=1))
        for ref in sorted(parts, key=natural):
            colour = "#f2a03d" if ref in hand else "#bbbbbb" if ref in skipped or ref in bare or ref[0] == "H" else "#8fce9a"
            on = ref in shown
            box = geo[ref]["box"]
            ax.add_patch(Rectangle(*rectangle(ref, *box), fc=colour if on else "none", ec="#555555" if on else "#dddddd", lw=0.3))
            if not on:
                continue
            for name, x, y, w, h, _ in sorted(geo[ref]["pads"], key=lambda q: q[0] in ("1", "A1")):   # J901: A1 lies on B12, draw it last
                first = name in ("1", "A1") and not ref.startswith(("R", "TP", "H", "FB", "L")) and not (ref[0] == "C" and ref not in ("C108", "C603", "C613", "C623", "C633"))
                ax.add_patch(Rectangle(*rectangle(ref, x - w / 2, y - h / 2, x + w / 2, y + h / 2), fc="#b00020" if first else "#ffffff", ec="#777777", lw=0.2))
            (x, y), w, h = rectangle(ref, *box)
            ax.text(x + w / 2, y + h / 2, ref, ha="center", va="center", rotation=90 if h > w * 1.2 else 0, fontsize=min(9, max(3.2, max(w, h) * 1.35)), color="#001a4d")
        ax.set(xlim=(-1, 101), ylim=(-1, 82), aspect="equal", title=f"I2C Converter Board rev A, top side   {title}")
        ax.axis("off"), fig.tight_layout(), pdf.savefig(fig), plt.close(fig)

# 5. Report
listing = lambda title, refs: report.append(f"{title}: {len(refs)}\n  {', '.join(sorted(refs, key=natural))}")
report.append(f"Gerber files: {len(UPLOAD)}, plated holes and slots: {len(pth)}")
report.append(f"placed by JLCPCB: {len(machine)} parts, {len({lcsc[r] for r in machine})} part numbers")
listing("  LCSC number added by manufacturer part number", {r for r in machine if not parts[r]["supplierId"]})
listing("solder by hand", hand), listing("do not fit", skipped)
report.append(f"test points and mounting holes (nothing to fit): {len(bare) + sum(r[0] == 'H' for r in parts)}")
for level in ("checked", "likely", "assumed"):
    listing(f"rotation {level}", {r for r in machine if turn[r][1] == level})
unknown = {r for r in machine if not turn[r][1] and len(geo[r]["pads"]) > 2}
listing("MORE THAN TWO PADS BUT NO ROTATION ENTRY", unknown)
total = len(machine) + len(hand) + len(skipped) + len(bare) + sum(r[0] == "H" for r in parts)
report.append(f"total {total} of {len(parts)}")
(a.output / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
print("\n".join(report))
sys.exit(bool(unknown) or total != len(parts))
