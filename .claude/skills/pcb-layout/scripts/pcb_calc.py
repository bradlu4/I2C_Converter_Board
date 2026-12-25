"""Quick PCB numbers for layout decisions: trace width, via current, microstrip impedance, stray capacitance.

Closed-form estimates for choosing a starting value. Controlled-impedance widths must come from the board house's
calculator (see references/jlcpcb.md); these formulas ignore solder mask, etch taper and neighbouring copper.

Usage:
  python pcb_calc.py width --current 1.0 [--rise 10] [--oz 1] [--inner]
  python pcb_calc.py via --current 1.0 [--drill 0.3] [--rise 10]
  python pcb_calc.py z0 --w 0.359 --h 0.2104 --er 4.4
  python pcb_calc.py zdiff --w 0.247 --s 0.152 --h 0.2104 --er 4.4
  python pcb_calc.py cap --w 0.15 --h 0.2104 --er 4.4 --length 5 [--pad 0.56x0.62 --pad 1.45x0.6]
"""
from __future__ import annotations

import argparse
import math

OZ_MM = 0.035            # copper thickness of 1 oz, mm
PLATING_MM = 0.018       # average hole plating, JLCPCB capability page
MIL2_PER_MM2 = 1550.0031
C0 = 299_792_458.0
EPS0_PF_MM = 8.8541878128e-3   # pF/mm


def area_mm2(current: float, rise: float, inner: bool) -> float:
    """IPC-2221: I = k * dT^0.44 * A^0.725, A in mil^2."""
    k = 0.024 if inner else 0.048
    return (current / (k * rise ** 0.44)) ** (1 / 0.725) / MIL2_PER_MM2


def trace_width(current: float, rise: float = 10, oz: float = 1, inner: bool = False) -> float:
    return area_mm2(current, rise, inner) / (oz * OZ_MM)


def via_current(drill: float, rise: float = 10, plating: float = PLATING_MM) -> float:
    """Barrel treated as an inner conductor (conservative). drill = finished hole, mm."""
    barrel = math.pi * (drill + plating) * plating * MIL2_PER_MM2
    return 0.024 * rise ** 0.44 * barrel ** 0.725


def microstrip(w: float, h: float, er: float, t: float = OZ_MM) -> tuple[float, float]:
    """Hammerstad-Jensen without solder mask. Returns (Z0 ohm, effective permittivity)."""
    dw = t / math.pi * (1 + math.log(2 * h / t)) if t > 0 else 0.0
    u = (w + dw) / h
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 12 / u) ** -0.5
    if u <= 1:
        ee += (er - 1) / 2 * 0.04 * (1 - u) ** 2
        z = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    else:
        z = 120 * math.pi / math.sqrt(ee) / (u + 1.393 + 0.667 * math.log(u + 1.444))
    return z, ee


def zdiff(w: float, s: float, h: float, er: float, t: float = OZ_MM) -> float:
    """IPC-2141 coupling factor for an edge-coupled surface microstrip pair."""
    return 2 * microstrip(w, h, er, t)[0] * (1 - 0.48 * math.exp(-0.96 * s / h))


def trace_cap(w: float, h: float, er: float) -> float:
    """pF per mm of a trace above a plane."""
    z, ee = microstrip(w, h, er)
    return math.sqrt(ee) / (C0 * z) * 1e12 / 1e3


def pad_cap(a: float, b: float, h: float, er: float) -> float:
    """Pad above a plane: treated as a short, wide microstrip, which includes the fringe on its long sides."""
    long, short = max(a, b), min(a, b)
    return trace_cap(short, h, er) * long + 2 * 0.5 * (trace_cap(short, h, er) - EPS0_PF_MM * er * short / h) * short


def positive(text: str) -> float:
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError("must be > 0")
    return value


def size(text: str) -> tuple[float, float]:
    try:
        a, b = text.lower().split("x")
        return positive(a), positive(b)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use LENGTHxWIDTH in mm, e.g. 0.56x0.62") from exc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def cmd(name: str, *required: str, **optional: float) -> argparse.ArgumentParser:
        q = sub.add_parser(name)
        for r in required:
            q.add_argument(f"--{r}", type=positive, required=True)
        for o, default in optional.items():
            q.add_argument(f"--{o}", type=positive, default=default)
        return q

    cmd("width", "current", rise=10, oz=1).add_argument("--inner", action="store_true")
    cmd("via", "current", drill=0.3, rise=10)
    cmd("z0", "w", "h", "er")
    cmd("zdiff", "w", "s", "h", "er")
    cmd("cap", "w", "h", "er", "length").add_argument("--pad", type=size, action="append", default=[])
    a = p.parse_args(argv)

    if a.cmd == "width":
        print(f"min width {trace_width(a.current, a.rise, a.oz, a.inner):.2f} mm "
              f"({'inner' if a.inner else 'outer'}, {a.oz:g} oz, {a.rise:g} C rise, IPC-2221)")
    elif a.cmd == "via":
        one = via_current(a.drill, a.rise)
        print(f"{one:.2f} A per {a.drill:g} mm via -> use at least {math.ceil(a.current / one)} vias")
    elif a.cmd == "z0":
        z, ee = microstrip(a.w, a.h, a.er)
        print(f"Z0 ~ {z:.1f} ohm (no solder mask), eeff {ee:.2f}, delay {math.sqrt(ee) / C0 * 1e9:.2f} ps/mm")
    elif a.cmd == "zdiff":
        print(f"Zdiff ~ {zdiff(a.w, a.s, a.h, a.er):.1f} ohm (no solder mask); confirm with the board house")
    else:
        per = trace_cap(a.w, a.h, a.er)
        pads = sum(pad_cap(x, y, a.h, a.er) for x, y in a.pad)
        print(f"trace {per:.3f} pF/mm x {a.length:g} mm = {per * a.length:.2f} pF, pads {pads:.2f} pF, "
              f"total {per * a.length + pads:.2f} pF")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
