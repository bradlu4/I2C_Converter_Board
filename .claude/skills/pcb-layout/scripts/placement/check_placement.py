"""Check a placement: python check_placement.py geometry.json placement.json [pads.json from place_parts.js]

Checks: every part placed, courtyard overlap, board edge, critical distances, and (with pads.json) that every pad in
EasyEDA is where the placement says and that pads joined in the reference are joined in EasyEDA. Exit code 1 on failure.
"""
import json, math, sys
from collections import defaultdict

W, H = 100.0, 80.0
OVER_EDGE = {"J101", "J501", "J502", "J503", "J504", "J901"}       # connectors may reach the board edge
load = lambda path: json.load(open(path, encoding="utf-8"))
geo, pos = load(sys.argv[1]), load(sys.argv[2])
fails = []


def rot(x, y, degrees):
    return {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[int(degrees) % 360]


def pads_of(ref):
    x, y, r = pos[ref]
    for number, px, py, w, h, net in geo[ref]["pads"]:
        qx, qy = rot(px, py, r)
        yield number, x + qx, y + qy, (w if r % 180 == 0 else h) / 2, (h if r % 180 == 0 else w) / 2, net


def rect_gap(a, b):
    return math.hypot(max(0, abs(a[0] - b[0]) - a[2] - b[2]), max(0, abs(a[1] - b[1]) - a[3] - b[3]))


def copper(ref, number):
    """Straight-line copper outside the pads that joins all pads of the net at ref.number."""
    net = next(p[5] for p in geo[ref]["pads"] if p[0] == number)
    rects = [p[1:5] for r in pos for p in pads_of(r) if p[5] == net]
    done, todo, total = rects[:1], rects[1:], 0.0
    while todo:
        d, best = min((rect_gap(a, b), i) for a in done for i, b in enumerate(todo))
        total += d
        done.append(todo.pop(best))
    return total


def distance(a, b):
    (r1, p1), (r2, p2) = a.split("."), b.split(".")
    return min(math.dist(p[1:3], q[1:3]) for p in pads_of(r1) if p[0] == p1 for q in pads_of(r2) if q[0] == p2)


if set(geo) != set(pos):
    fails.append(f"parts differ: {sorted(set(geo) ^ set(pos))}")
boxes = {}
for ref, (x, y, r) in pos.items():
    b = geo[ref]["box"]
    (x0, y0), (x1, y1) = rot(b[0], b[1], r), rot(b[2], b[3], r)
    boxes[ref] = (x + min(x0, x1), y + min(y0, y1), x + max(x0, x1), y + max(y0, y1))
refs = sorted(boxes)
for i, a in enumerate(refs):
    p = boxes[a]
    if a not in OVER_EDGE and (p[0] < 0.3 or p[1] < 0.3 or p[2] > W - 0.3 or p[3] > H - 0.3):
        fails.append(f"{a} too close to the board edge")
    if any(q[1] - q[3] < 0.3 or q[2] - q[4] < 0.3 or q[1] + q[3] > W - 0.3 or q[2] + q[4] > H - 0.3 for q in pads_of(a)):
        fails.append(f"{a}: pad closer than 0.3 mm to the board edge")
    for b in refs[i + 1:]:
        q = boxes[b]
        if min(p[2], q[2]) - max(p[0], q[0]) > 1e-3 and min(p[3], q[3]) - max(p[1], q[1]) > 1e-3:
            fails.append(f"courtyards overlap: {a} {b}")

limits = []                                                         # (what, value, limit) in mm
for u, pin in (("U601", "3"), ("U601", "5"), ("U602", "3"), ("U602", "5")):
    limits.append((f"AFE node {u}.{pin}, copper outside pads", copper(u, pin), 6))
for u, pin in (("U601", "1"), ("U601", "7"), ("U602", "1"), ("U602", "7")):
    limits.append((f"op-amp output {u}.{pin}, copper outside pads", copper(u, pin), 9))
# 2 pF for connector and track: 0.4 pF pads (L2 cut out) + 0.079 pF/mm; 17 mm straight becomes about 19.5 mm with bends
limits += [(f"I2C bus line U501.{pin}, copper outside pads", copper("U501", pin), 17) for pin in "3456"]
for i, pin in enumerate("4356"):
    limits += [(f"sampling point {p}6{i}1 to U501.{pin}", distance(f"{p}6{i}1.1", f"U501.{pin}"), 5) for p in "RC"]
supply = [7, 17, 31, 41, 69, 81, 88, 100, 108, 123, 133, 139]
bypass = [(f"C{805 + i}.1", f"U801.{p}") for i, p in enumerate(supply)]
bypass += [(f"C{823 + i}.1", f"U801.{p}") for i, p in enumerate((45, 51, 57, 63))]
bypass += [("C801.1", "U801.43"), ("C802.1", "U801.79"), ("C803.1", "U801.98"), ("C804.1", "U801.120"), ("C831.1", "U801.24"),
           ("C829.1", "U801.25"), ("C203.1", "U201.12"), ("C205.1", "U201.7"), ("C209.1", "U202.11"), ("C215.1", "U203.11"),
           ("C641.1", "U601.8"), ("C643.1", "U601.4"), ("C651.1", "U602.8"), ("C653.1", "U602.4"),
           ("C604.1", "U801.26"), ("C614.1", "U801.27"), ("C624.1", "U801.34"), ("C634.1", "U801.36")]
limits += [(f"{a} to {b}", distance(a, b), 4) for a, b in bypass]
for what, value, limit in limits:
    if value > limit:
        fails.append(f"{what}: {value:.1f} mm > {limit} mm")
for title, key in (("AFE nodes", "AFE node"), ("op-amp outputs", "op-amp"), ("I2C bus lines", "bus line"), ("sampling points", "sampling"), ("bypass capacitors", " to U")):
    group = [v for w, v, _ in limits if key in w and (key != " to U" or "sampling" not in w)]
    print(f"{title}: {len(group)}, longest {max(group):.1f} mm")

if len(sys.argv) > 3:
    # Same net name = joined; the two tools use different names, so compare the grouping of the pads in both directions
    want = defaultdict(list)
    for ref in pos:
        for number, x, y, _, _, net in pads_of(ref):
            want[ref, number].append((x, y, net))
    seen, forward, back = 0, defaultdict(set), defaultdict(set)
    for ref, number, x, y, net in load(sys.argv[3])["value"]["pads"]:
        if not number:
            continue                                                # locating holes have no number and no net
        near = [w for w in want.get((ref, number), ()) if math.dist(w[:2], (x, y)) < 0.02]
        if not near:
            fails.append(f"pad {ref}.{number} is at ({x}, {y}), not where the placement puts it")
            continue
        seen += 1
        reference = near[0][2]
        if reference and not reference.startswith("unconnected-"):
            forward[reference].add(net), back[net].add(reference)
        elif net:
            fails.append(f"pad {ref}.{number} should have no net, has {net}")
    fails += [f"net {a} is split into {sorted(b)}" for a, b in forward.items() if len(b) > 1 or "" in b]
    fails += [f"nets {sorted(b)} are joined as {a}" for a, b in back.items() if len(b) > 1]
    print(f"pads compared with EasyEDA: {seen}, nets: {len(forward)}")
print(f"parts: {len(pos)}, failures: {len(fails)}")
print("\n".join(fails[:40]))
sys.exit(bool(fails))
