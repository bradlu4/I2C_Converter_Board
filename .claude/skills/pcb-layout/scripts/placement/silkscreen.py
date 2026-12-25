"""Plan the top silkscreen: python silkscreen.py geometry.json placement.json board.geo.json out.json [picture.png]

Board texts are fixed below (spec 2: "A = low-voltage side" must be on the board). Part references get a free place next to the part:
0.15 mm from pads, not on another part, text or hole, and always nearer to its own part than to any part of the same kind (a "TP621" beside
TP411 makes people probe the wrong net). Resistors and capacitors without room lose their reference (hidden, not deleted:
the assembly layer still has it). routing/apply_routes.py --silk out.json writes the result to EasyEDA.
Line 0.15 mm. EasyEDA's font size is not the letter height: height = 0.556 x size + 0.15 mm (measured in the Gerber), so size 1.53 gives the
1.0 mm JLCPCB asks for. Texts and references start there; where there is no room a reference may shrink to 0.85 mm,
test points and ICs to 0.7 mm as a last resort: thin text is better than none when probing.
out.json: {"texts": [[text, x, y, rotation, size]], "refs": {"U101": [x, y, rotation, size] | null}}
"""
import json
import math
import sys

SIZES = (1.53, 1.25)                                                 # font sizes: letters 1.0 and 0.85 mm high
SIZE = 1.0                                                           # height of the largest letters
TEXTS = [                                                            # text, centre x, y, rotation; pin names follow the pads of the connector
    ("A = LOW SIDE", 25, 72, 0), ("B = HIGH SIDE", 71.3, 76, 0),
    ("DC 5-12V", 6.6, 18.0, 0), ("CENTER +", 6.6, 16.4, 0),
    ("I2C CONVERTER REV A", 12, 60, 0),
]
PINS = {"J501": (0, 1.75, 1.2, ["GND", "VIO", "SDA", "SCL"]), "J503": (0, 1.95, 1.2, ["GND", "VIO", "SDA", "SCL"]), "J802": (-2.75, 0, 1.53, ["TX", "RX", "GND"])}   # 1.2: pins 2.54 mm apart
FUNCTION = {"SW801": "RESET", "SW802": "BOOT0", "D801": "PWR", "D802": "STAT", "D803": "ERR", "J801": "SWD", "J802": "UART", "J101": None}
FIRST_PIN = ("J502", "J504", "J801")                                 # connectors whose pin 1 is not visible from the outline: a "1" beside it
SMALL = 3.2                                                          # parts shorter than this lose their reference when there is no room close by
load = lambda path: json.load(open(path, encoding="utf-8"))
geo, pos, board = map(load, sys.argv[1:4])
width = lambda text, k=SIZES[0]: k * (0.64 * len(text) + 0.05)                         # measured in EasyEDA: GND 1.85, U801 2.23, TP401 2.91 mm


def rot(x, y, degrees):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[int(degrees) % 360]


body = {}
for ref, (x, y, r) in pos.items():
    b = geo[ref]["box"]
    (x0, y0), (x1, y1) = rot(b[0], b[1], r), rot(b[2], b[3], r)
    body[ref] = (x + min(x0, x1), y + min(y0, y1), x + max(x0, x1), y + max(y0, y1))
pads, centre = [], {}
for ref, number, _, on, rings, hole, x, y in board["pads"]:
    centre[ref, number] = (x, y)
    if 1 in on and rings:
        xs, ys = [p[0] for p in rings[0]], [p[1] for p in rings[0]]
        pads.append((min(xs) - 0.2, min(ys) - 0.2, max(xs) + 0.2, max(ys) + 0.2))   # 0.05 mask + 0.15 distance
vias = [(v[1], v[2], v[3] / 2) for v in board["vias"]]
hits = lambda a, b: a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6
used, texts, refs, problems, without = [], [], {}, [], []


def area(text, x, y, r, k=SIZES[0]):
    w, h = (width(text, k), 0.556 * k + 0.25) if r % 180 == 0 else (0.556 * k + 0.25, width(text, k))
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def free(box, own=None, bodies=True, near=None):
    near_pads, near_used, near_bodies = near or (pads, used, [q for r, q in body.items() if r != own])
    if box[0] < 0.5 or box[1] < 0.5 or box[2] > 99.5 or box[3] > 79.5 or any(hits(box, q) for q in near_pads):
        return False
    wide = (box[0] - 0.15, box[1] - 0.15, box[2] + 0.15, box[3] + 0.15)
    return not any(hits(wide, q) for q in near_used) and not (bodies and any(hits(box, q) for q in near_bodies))


kind = lambda ref: "".join(c for c in ref if c.isalpha())
gap = lambda a, b: math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def misleading(box, ref):
    own = gap(box, body[ref])
    return any(gap(box, q) < own + 0.3 for other, q in body.items() if other != ref and kind(other) == kind(ref))


def beside(ref, text, reach):
    """Nearest free place around the part, on its four sides. A smaller text close by beats a large one far away."""
    return next((spot for far in ((1.2, reach) if reach > 1.2 else (reach,)) for k in SIZES if (spot := search(ref, text, far, k))),
                next((spot for k in (1.0,) if text == ref and kind(ref) in ("TP", "U") and (spot := search(ref, text, reach, k))), None))


def search(ref, text, reach, k):
    x0, y0, x1, y1 = body[ref]
    cx, cy, best = (x0 + x1) / 2, (y0 + y1) / 2, None
    m = reach + width(text) + 1.5
    window = (x0 - m, y0 - m, x1 + m, y1 + m)
    near = [q for q in pads if hits(q, window)], [q for q in used if hits(q, window)], [q for k, q in body.items() if k != ref and hits(q, window)]
    close = [v for v in vias if window[0] < v[0] < window[2] and window[1] < v[1] < window[3]]
    for r in (0, 90):
        w, h = (width(text, k), 0.556 * k + 0.25) if r == 0 else (0.556 * k + 0.25, width(text, k))
        for n in range(int(reach / 0.1) + 1):
            away = 0.05 + n * 0.1
            for side in range(4):
                span = ((x1 - x0) if side < 2 else (y1 - y0)) / 2 + min(reach, 1.0)
                for s in range(int(span / 0.2) + 1):
                    for sign in (1, -1) if s else (1,):
                        d = s * 0.2 * sign
                        x, y = [(cx + d, y1 + away + h / 2), (cx + d, y0 - away - h / 2), (x1 + away + w / 2, cy + d), (x0 - away - w / 2, cy + d)][side]
                        box = area(text, x, y, r, k)
                        cost = away * 2 + abs(d) * 0.5 + 0.3 * (r != 0)
                        if best and cost >= best[0] or not free(box, ref, near=near) or text == ref and misleading(box, ref):
                            continue
                        cost += 0.4 * sum(math.dist((vx, vy), (min(max(vx, box[0]), box[2]), min(max(vy, box[1]), box[3]))) < vr for vx, vy, vr in close)
                        if best is None or cost < best[0]:
                            best = (cost, round(x, 2), round(y, 2), r, k)
    return best and best[1:]


def put(text, x, y, r, k=SIZES[0]):
    texts.append([text, round(x, 2), round(y, 2), r, k]), used.append(area(text, x, y, r, k))


for text, x, y, r in TEXTS:
    if not free(area(text, x, y, r)):
        problems.append(f"no room for {text!r} at ({x}, {y})")
    put(text, x, y, r)
for ref, (dx, dy, k, names) in PINS.items():
    for i, name in enumerate(names, 1):
        x, y = centre[ref, str(i)]
        if not free(area(name, x + dx, y + dy, 0, k), ref, bodies=False):
            problems.append(f"no room for {name} at {ref}.{i}")
        put(name, x + dx, y + dy, 0, k)
for ref in FIRST_PIN:
    x, y = centre[ref, "1"]
    spots = [(math.hypot(dx, dy), x + dx, y + dy) for dx in [k * 0.1 for k in range(-25, 26)] for dy in [k * 0.1 for k in range(-25, 26)]]
    spot = next(((u, v) for _, u, v in sorted(spots) if free(area("1", u, v, 0), ref)), None)
    put("1", *spot, 0) if spot else problems.append(f"no room for pin 1 of {ref}")
rank = lambda ref: ("TP U J SW Q D Y L FB H".split() + ["R", "C"]).index(kind(ref))
size = lambda ref: max(body[ref][2] - body[ref][0], body[ref][3] - body[ref][1])
for ref, label in FUNCTION.items():
    if label:
        spot = beside(ref, label, 4)
        put(label, *spot) if spot else problems.append(f"no room for {label} at {ref}")
for ref in sorted(pos, key=lambda r: (rank(r) if rank(r) < 10 else 10, -size(r), r)):
    if ref.startswith("H"):
        refs[ref] = None
        continue
    small = ref[0] in "RC" and size(ref) < SMALL
    refs[ref] = beside(ref, ref, 0.4 if small else 4)
    if not refs[ref] and ref[0] in "UJ":                             # inside the outline: visible until the part is fitted
        x, y = (body[ref][0] + body[ref][2]) / 2, (body[ref][1] + body[ref][3]) / 2
        refs[ref] = next(([round(x, 2), round(y, 2), r, k] for k in SIZES for r in (0, 90) if free(area(ref, x, y, r, k), ref)), None)
    if refs[ref]:
        used.append(area(ref, *refs[ref]))
    elif ref[0] not in "RC":
        without.append(ref)
json.dump({"texts": texts, "refs": refs}, open(sys.argv[4], "w"), separators=(",", ":"))
hidden = [r for r, p in refs.items() if not p]
print(f"{len(texts)} texts, {len(refs) - len(hidden)} references placed, {len(hidden)} hidden ({sum(r[0] in 'RC' for r in hidden)} small R/C), {len(problems)} problems")
print("\n".join(problems + ([f"no room for the reference of {', '.join(without)}: use the assembly drawing"] if without else [])))
if len(sys.argv) > 5:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(20, 16))
    for q, c, a in [(q, "#4d7fc4", 0.18) for q in body.values()] + [(q, "#c83434", 0.35) for q in pads]:
        ax.add_patch(Rectangle(q[:2], q[2] - q[0], q[3] - q[1], fc=c, alpha=a, lw=0))
    for text, x, y, r, k in texts + [[name, *p] for name, p in refs.items() if p]:
        ax.text(x, y, text, rotation=r, ha="center", va="center", fontsize=8 * k, color="k" if text in refs else "#0a7d28")
    ax.set(xlim=(0, 100), ylim=(0, 80), aspect="equal")
    fig.tight_layout(), fig.savefig(sys.argv[5], dpi=75)
sys.exit(bool(problems))
