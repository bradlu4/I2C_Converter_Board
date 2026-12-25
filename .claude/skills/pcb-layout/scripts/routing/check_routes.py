"""Check route files with KiCad's DRC and draw them. Normal python with matplotlib; needs KiCad installed.

python check_routes.py --base base.kicad_pcb --placement placement.json --out DIR routes1.json [routes2.json ...]
    [--region x0,y0,x1,y1] only report problems here, and draw this part    [--nets NET,NET] list the open connections of these nets only (names or pins)
    [--png] draw DIR/L1.png ... L4.png    [--all] list every message

Route file, lengths in mm, origin = lower left board corner, y up, layers 1 = top, 2 = L2 GND, 3 = L3, 4 = bottom:
{"tracks":   [[net, layer, width, [[x, y], [x, y], ...]], ...],
 "vias":     [[net, x, y, hole, diameter], ...],
 "areas":    [[net, layer, priority, [[x, y], ...], "solid"?], ...],     copper areas; higher priority wins; default: thermal spokes
 "keepouts": [[[layer, ...], [[x, y], ...], "pour" | "all", name], ...]}
"net" may be a net name (last part, for example "VSYS") or a pin such as "U601.3".
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

KICAD = Path("C:/Program Files/KiCad/10.0/bin")
OX, OY = 50.0, 130.0
IGNORE = {"silk_overlap", "silk_over_copper", "silk_edge_clearance", "lib_footprint_issues", "lib_footprint_mismatch", "courtyards_overlap",
          "text_height", "text_thickness", "footprint_type_mismatch", "npth_inside_courtyard", "pth_inside_courtyard", "malformed_courtyard",
          "extra_footprint", "missing_footprint", "net_conflict", "padstack", "nonmirrored_text_on_back_layer", "solder_mask_bridge"}
short = lambda name: name.split("/")[-1] if name.startswith("/") else name     # Net-(U101-EN/UVLO) stays whole
COLOUR = {1: "#c83434", 2: "#4d7fc4", 3: "#b8860b", 4: "#2e8b57"}


def draw(geo, layer, region, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Circle
    x0, y0, x1, y1 = region
    scale = 15 / max(x1 - x0, y1 - y0)
    fig, ax = plt.subplots(figsize=((x1 - x0) * scale, (y1 - y0) * scale))
    fine = x1 - x0 <= 45
    for name, on, rings in geo["fills"]:
        if on == layer:
            ax.add_collection(PolyCollection(rings, facecolor="#dcdcdc" if name == "GND" else "#ffd27f", edgecolor="#999", lw=0.3))
    for ref, number, name, on, rings, hole, x, y in geo["pads"]:
        if layer in on:
            ax.add_collection(PolyCollection(rings, facecolor=COLOUR[layer], alpha=0.45, edgecolor=COLOUR[layer], lw=0.4))
            if hole:
                ax.add_patch(Circle((x, y), hole / 2, color="white"))
            if fine and x0 < x < x1 and y0 < y < y1:
                ax.text(x, y, f"{ref}.{number}\n{short(name)[:14]}", fontsize=5 if x1 - x0 > 22 else 7, ha="center", va="center", clip_on=True)
    k = fig.get_figwidth() * 72 / (x1 - x0)
    for name, on, width, ax0, ay0, ax1, ay1 in geo["tracks"]:
        if on == layer:
            ax.plot([ax0, ax1], [ay0, ay1], color=COLOUR[layer], lw=width * k, solid_capstyle="round", alpha=0.75)
    for name, x, y, hole, size in geo["vias"]:
        ax.add_patch(Circle((x, y), size / 2, color="#444")), ax.add_patch(Circle((x, y), hole / 2, color="white"))
    ax.set(xlim=(x0, x1), ylim=(y0, y1), aspect="equal")
    ax.grid(alpha=0.25)
    fig.subplots_adjust(left=0.03, right=0.995, bottom=0.03, top=0.995)
    fig.savefig(path, dpi=100)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("routes", nargs="*")
    for name in ("base", "placement", "out"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--region"), p.add_argument("--nets", default=""), p.add_argument("--png", action="store_true"), p.add_argument("--all", action="store_true")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    board = out / "board.kicad_pcb"
    run = subprocess.run([str(KICAD / "python.exe"), "-B", str(Path(__file__).with_name("kicad_board.py")), a.base, a.placement, str(board), *a.routes],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode:
        sys.exit("board not built: " + (run.stderr or run.stdout)[-1500:])
    subprocess.run([str(KICAD / "kicad-cli.exe"), "pcb", "drc", "--format", "json", "--severity-all", "-o", str(out / "drc.json"), str(board)],
                   capture_output=True, check=True)
    report = json.load(open(out / "drc.json", encoding="utf-8"))
    region = [float(v) for v in a.region.split(",")] if a.region else [0, 0, 100, 80]
    inside = lambda i: region[0] <= i["pos"]["x"] - OX <= region[2] and region[1] <= OY - i["pos"]["y"] <= region[3]
    where = lambda i: f"({i['pos']['x'] - OX:.2f},{OY - i['pos']['y']:.2f}) {i['description']}"
    found = [v for v in report["violations"] if v["type"] not in IGNORE and any(inside(i) for i in v["items"])]
    print("violations:", dict(Counter(f"{v['severity']}:{v['type']}" for v in found)))
    for v in found if a.all else found[:40]:
        print(f"  {v['severity']} {v['type']}: {v['description'][:150]}\n      " + "\n      ".join(where(i)[:150] for i in v["items"]))
    geo = json.load(open(board.with_suffix(".geo.json"), encoding="utf-8"))
    names, open_items = Counter(), report["unconnected_items"]
    wanted = {n for n in a.nets.split(",") if n and n != "-"}
    pin_net = {f"{q[0]}.{q[1]}": short(q[2]) for q in geo["pads"]}
    wanted = {pin_net.get(n, n) for n in wanted}
    if unknown := wanted - set(pin_net.values()):
        sys.exit(f"unknown nets: {unknown}")
    if wanted:
        part = out / "only.kicad_pcb"
        subprocess.run([str(KICAD / "python.exe"), "-B", str(Path(__file__).with_name("kicad_board.py")), "--only", str(board), str(part), ",".join(wanted)], check=True, capture_output=True)
        subprocess.run([str(KICAD / "kicad-cli.exe"), "pcb", "drc", "--format", "json", "--severity-all", "-o", str(out / "only.json"), str(part)], capture_output=True, check=True)
        open_items = json.load(open(out / "only.json", encoding="utf-8"))["unconnected_items"]
    for u in open_items:
        text = u["items"][0]["description"]
        name = short(text[text.find("[") + 1:text.find("]")])
        names[name] += 1
        if name in wanted:
            print("  open", name, " <-> ".join(where(i)[:80] for i in u["items"]))
    print(f"open connections {'of the listed nets' if wanted else 'on the whole board'}: {len(open_items)}{' (limit of kicad-cli, more exist)' if len(open_items) >= 499 else ''} in {len(names)} nets", dict(names) if a.all else "")
    if a.png:
        for layer in (1, 2, 3, 4):
            draw(geo, layer, region, out / f"L{layer}.png")
    errors = sum(v["severity"] == "error" for v in found)
    print("errors:", errors)
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
