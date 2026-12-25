"""Electrical check of the exported manufacturing files: python check_gerber.py gerber.zip board.geo.json [--no-copper-below U601.3,...]

Draws the four copper layers from the Gerber files (0.02 mm raster), joins them through the plated holes and compares the result with
the pads and nets of the reference (board.geo.json from check_routes.py): every net must be one piece of copper, and no piece may
hold two nets. This tests the files that go to the factory, independently of both DRCs. Needs numpy and Pillow. Exit code 1 on errors.
--no-copper-below: pins that must have no other copper on L2 below and 0.15 mm around the pad (cut-outs). Copper within 0.02 mm counts as touching.
"""
import argparse
import json
import math
import re
import sys
import zipfile
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw

S, W, H = 50, 100, 80                                                # pixels per mm, board size
COPPER = {1: "Gerber_TopLayer.GTL", 2: "Gerber_InnerLayer1.G1", 3: "Gerber_InnerLayer2.G2", 4: "Gerber_BottomLayer.GBL"}


def expression(text, values):
    text = re.sub(r"\$(\d+)", lambda m: "(%r)" % values.get(int(m[1]), 0.0), text.replace("X", "*").replace("x", "*"))
    if not re.fullmatch(r"[-+*/().\de]+", text):
        raise ValueError("aperture macro: " + text)
    return eval(text)                                                # only digits and operators, see the line above


def parse(text):
    """Returns macros, apertures and drawing operations: ("F"lash, "S"troke or "R"egion, dark?, ...)."""
    macros, apertures, ops, dark, current, x, y, mode, region = {}, {}, [], True, None, 0.0, 0.0, 1, None
    digits, unit = int(re.search(r"%FS[LT]?A?X\d(\d)", text)[1]), 1.0 if "MOMM" in text else 25.4
    for m in re.finditer(r"%([^%]*)%|([^*%]*)\*", text):
        if m[1] is not None:
            body = m[1].replace("\n", "")
            for c in [body] if body.startswith("AM") else [z for z in body.split("*") if z]:
                if c.startswith("AM"):
                    lines = [z.strip() for z in c.split("*") if z.strip()]
                    macros[lines[0][2:]] = lines[1:]
                elif c.startswith("ADD"):
                    q = re.match(r"ADD(\d+)([^,]+)(?:,(.*))?", c)
                    apertures[int(q[1])] = (q[2], [float(z) for z in (q[3] or "").split("X") if z])
                elif c.startswith("LP"):
                    dark = c[2] == "D"
                elif c[:2] in ("SR", "LM", "LR", "LS") and c not in ("LMN", "LR0", "LR0.0", "LS1", "LS1.0", "SRX1Y1I0J0", "SRX1Y1I0.0J0.0"):
                    raise ValueError("not supported: " + c)
            continue
        c = m[2].strip()
        if not c or c.startswith("G04"):
            continue
        for g in map(int, re.findall(r"G0*(\d+)", c)):
            if g in (1, 2, 3):
                mode = g
            elif g == 36:
                region = []
            elif g == 37:
                ops.append(("R", dark, [p for p in region if len(p) > 2]))
                region = None
        c = re.sub(r"G\d+", "", c)
        q = re.search(r"D0*(\d+)$", c)
        if q and int(q[1]) >= 10:
            current = int(q[1])
            continue
        co = {k: int(v) * unit / 10 ** digits for k, v in re.findall(r"([XYIJ])([-+]?\d+)", c)}
        if not co and not q:
            continue
        nx, ny, d = co.get("X", x), co.get("Y", y), int(q[1]) if q else 1
        if d == 3:
            ops.append(("F", dark, current, nx, ny))
        elif d == 2:
            if region is not None:
                region.append([(nx, ny)])
        else:
            points = [(nx, ny)]
            if mode != 1:
                cx, cy = x + co.get("I", 0), y + co.get("J", 0)
                a0, a1, r = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx), math.hypot(x - cx, y - cy)
                a1 += 2 * math.pi * (-1 if mode == 2 and a1 >= a0 - 1e-9 else 1 if mode == 3 and a1 <= a0 + 1e-9 else 0)
                n = max(2, int(abs(a1 - a0) / 0.15))
                points = [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(1, n)] + points
            if region is not None:
                if not region:
                    region.append([(x, y)])
                region[-1] += points
            else:
                ops.append(("S", dark, current, [(x, y)] + points))
        x, y = nx, ny
    return macros, apertures, ops


def shapes(aperture, macros):
    """Parts of an aperture: (dark, "c", x, y, r), (dark, "p", points) or (dark, "l", x0, y0, x1, y1, width)."""
    name, p = aperture
    if name == "C":
        return [(1, "c", 0, 0, p[0] / 2)]
    if name in "RO":
        w, h = p[0] / 2, p[1] / 2
        if name == "R":
            return [(1, "p", [(-w, -h), (w, -h), (w, h), (-w, h)])]
        r = min(w, h)
        return [(1, "l", r - w, r - h, w - r, h - r, 2 * r), (1, "c", r - w, r - h, r), (1, "c", w - r, h - r, r)]
    out, values = [], {i + 1: z for i, z in enumerate(p)}
    for line in macros[name]:
        if line.startswith("0 "):
            continue
        if line.startswith("$"):
            q = re.match(r"\$(\d+)=(.*)", line)
            values[int(q[1])] = expression(q[2], values)
            continue
        z = [expression(e, values) for e in line.split(",")]
        code = int(z[0])

        def turn(points, a):
            a = math.radians(a)
            return [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)) for u, v in points]
        if code == 1:
            out.append((z[1], "c", *turn([(z[3], z[4])], z[5] if len(z) > 5 else 0)[0], z[2] / 2))
        elif code == 20:
            a, b = turn([(z[3], z[4]), (z[5], z[6])], z[7])
            out.append((z[1], "l", *a, *b, z[2]))
        elif code == 21:
            w, h = z[2] / 2, z[3] / 2
            out.append((z[1], "p", turn([(z[4] - w, z[5] - h), (z[4] + w, z[5] - h), (z[4] + w, z[5] + h), (z[4] - w, z[5] + h)], z[6])))
        elif code == 4:
            k = int(z[2]) + 1
            out.append((z[1], "p", turn([(z[3 + 2 * i], z[4 + 2 * i]) for i in range(k)], z[3 + 2 * k])))
        else:
            raise ValueError("aperture macro primitive %d" % code)
    return out


def raster(text):
    macros, apertures, ops = parse(text)
    image = Image.new("L", (W * S, H * S), 0)
    draw, forms = ImageDraw.Draw(image), {k: shapes(a, macros) for k, a in apertures.items()}
    at = lambda x, y: (x * S, (H - y) * S)

    def circle(x, y, r, c):
        if r > 0:
            draw.ellipse([*at(x - r, y + r), *at(x + r, y - r)], fill=c)

    def line(x0, y0, x1, y1, w, c):
        length = math.hypot(x1 - x0, y1 - y0)
        if length:
            nx, ny = -(y1 - y0) / length * w / 2, (x1 - x0) / length * w / 2
            draw.polygon([at(x0 + nx, y0 + ny), at(x1 + nx, y1 + ny), at(x1 - nx, y1 - ny), at(x0 - nx, y0 - ny)], fill=c)
    for kind, dark, *o in ops:
        c = 255 if dark else 0
        if kind == "R":
            for ring in o[0]:
                draw.polygon([at(*p) for p in ring], fill=c)
        elif kind == "S":
            w = apertures[o[0]][1][0]
            for a, b in zip(o[1], o[1][1:]):
                line(*a, *b, w, c), circle(*a, w / 2, c), circle(*b, w / 2, c)
        else:
            x, y = o[1:]
            for f in forms[o[0]]:
                if f[1] == "c":
                    circle(x + f[2], y + f[3], f[4], c)
                elif f[1] == "p":
                    draw.polygon([at(x + u, y + v) for u, v in f[2]], fill=c)
                else:
                    line(x + f[2], y + f[3], x + f[4], y + f[5], f[6], c)
    return np.asarray(image) > 0


parent = []


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def label(mask):
    """Number the pieces of copper (runs of each row, joined to the overlapping runs of the row above). 0 = no copper."""
    out, above = np.zeros(mask.shape, np.int32), []
    for row in range(mask.shape[0]):
        edge = np.flatnonzero(np.diff(np.concatenate(([0], mask[row].view(np.int8), [0]))))
        runs, k = [], 0
        for a, b in zip(edge[::2].tolist(), edge[1::2].tolist()):
            n = len(parent)
            parent.append(n)
            while k < len(above) and above[k][1] <= a:
                k += 1
            j = k
            while j < len(above) and above[j][0] < b:
                parent[find(above[j][2])] = find(n)
                j += 1
            out[row, a:b] = n
            runs.append((a, b, n))
        above = runs
    return out


def holes(text):
    size, tool, out = {}, None, []
    for line in text.splitlines():
        if m := re.match(r"T0*(\d+)C([\d.]+)", line):
            size[int(m[1])] = float(m[2])
        elif m := re.match(r"T0*(\d+)$", line):
            tool = int(m[1])
        elif line.startswith(("X", "G00X", "G01X")):
            for x, y in re.findall(r"X([-\d.]+)Y([-\d.]+)", line):  # both ends of a slot
                out.append((float(x), float(y), size[tool]))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("gerber"), p.add_argument("geo"), p.add_argument("--no-copper-below", default="")
    a = p.parse_args()
    files = zipfile.ZipFile(a.gerber)
    read = lambda name: files.read(name).decode("utf-8", "replace")
    parent.append(0)
    copper = {n: label(raster(read(name))) for n, name in COPPER.items()}
    piece = lambda layer, x, y: copper[layer][min(H * S - 1, max(0, int((H - y) * S))), min(W * S - 1, max(0, int(x * S)))]
    # Drill_PTH_Through.DRL holds all plated holes; the "_Via" file repeats the vias, so a hole missing in one of them must be noticed
    lists = {name: set(holes(read(name))) for name in files.namelist() if name.startswith("Drill_PTH")}
    drilled = sorted(lists["Drill_PTH_Through.DRL"])
    missing = set().union(*lists.values()) - set(drilled)
    for x, y, d in drilled:
        r = d / 2 + 0.03                                             # sample the wall, just outside the hole
        found = {find(i) for layer in copper for k in range(16) if (i := piece(layer, x + r * math.cos(k * math.pi / 8), y + r * math.sin(k * math.pi / 8)))}
        for i in found:
            parent[find(i)] = find(min(found))
    nets, pieces, errors, around = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list)), [], {}
    errors += [f"hole only in the via list: {h}" for h in sorted(missing)]

    def ring_points(rings, x, y, by):                                # corners of the pad outline, moved outwards by "by" mm
        return [(u + (u - x) / d * by, v + (v - y) / d * by) for ring in rings for u, v in ring if (d := math.hypot(u - x, v - y))]
    for ref, number, net, layers, rings, hole, x, y in json.load(open(a.geo, encoding="utf-8"))["pads"]:
        if not number:
            continue
        around[f"{ref}.{number}"] = ring_points(rings, x, y, 0.15) + ([] if hole else [(x, y)])
        # the centre of a plated hole has no copper wall to look at, so take a point of the pad near its outline
        i = next((i for u, v in (ring_points(rings, x, y, -0.06) if hole else [(x, y)]) if (i := piece(layers[0], u, v))), 0)
        if not i:
            errors.append(f"no copper at pad {ref}.{number} ({x:.2f}, {y:.2f})")
            continue
        net = net if net and not net.startswith("unconnected-") else f"{ref}.{number} (no net)"
        nets[net][find(i)].append(f"{ref}.{number}"), pieces[find(i)][net].append(f"{ref}.{number}")
    for net, parts in nets.items():
        # pads without a net may share a number (for example shield tabs), so they are only tested for shorts
        if len(parts) > 1 and "(no net)" not in net:
            errors.append(f"open: {net}: " + " | ".join(",".join(v[:4]) for v in parts.values()))
    for held in pieces.values():
        if len(held) > 1:
            errors.append("short: " + " + ".join(f"{n} ({v[0]})" for n, v in held.items()))
    for pin in filter(None, a.no_copper_below.split(",")):
        if any(piece(2, *q) for q in around[pin]):
            errors.append(f"copper on L2 below {pin}")
    print(f"{sum(len(v) for n in nets.values() for v in n.values())} pads, {len(nets)} nets, {len(drilled)} plated holes (slot ends counted), {len(errors)} errors")
    print("\n".join(errors[:60]))
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
