"""Writes the four footprints that KiCad 10 does not provide (I2C_Board.pretty).

Every pad comes from the manufacturer's recommended land pattern; the drawing number is in each
footprint's description. Coordinates are mm, x to the right, y downwards, origin = package centre.

Usage:  python gen_footprints.py [--force]
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

from kisch import NS, n, q

OUT = Path(__file__).resolve().parents[1] / "lib" / "I2C_Board.pretty"
R = 0.05                                    # pad corner radius on both TI drawings
NSMD, SMD = 0.05, 0.05                      # mask larger than copper / copper larger than mask


class Footprint:
    def __init__(self, name: str, descr: str, tags: str, ref_y: float):
        self.name, self.items, self.k = name, [], 0
        self.head = (f'(footprint {q(name)} (version 20241229) (generator "gen_footprints") (layer "F.Cu")\n'
                     f'(descr {q(descr)}) (tags {q(tags)})\n'
                     f'(property "Reference" "REF**" (at 0 {n(-ref_y)} 0) (layer "F.SilkS") (uuid {self.uid()}) '
                     f'(effects (font (size 1 1) (thickness 0.15))))\n'
                     f'(property "Value" {q(name)} (at 0 {n(ref_y)} 0) (layer "F.Fab") (uuid {self.uid()}) '
                     f'(effects (font (size 1 1) (thickness 0.15))))\n(attr smd)')

    def uid(self) -> str:
        self.k += 1
        return q(str(uuid.uuid5(NS, f"fp/{self.name}/{self.k}")))

    def line(self, layer: str, *pts, width: float) -> None:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.items.append(f'(fp_line (start {n(x1)} {n(y1)}) (end {n(x2)} {n(y2)}) (stroke (width {width}) '
                              f'(type solid)) (layer {q(layer)}) (uuid {self.uid()}))')

    def rect(self, layer: str, x: float, y: float, width: float) -> None:
        self.line(layer, (-x, -y), (x, -y), (x, y), (-x, y), (-x, -y), width=width)

    def dot(self, x: float, y: float) -> None:
        self.items.append(f'(fp_circle (center {n(x)} {n(y)}) (end {n(x + 0.1)} {n(y)}) (stroke (width 0.1) (type solid)) '
                          f'(fill yes) (layer "F.SilkS") (uuid {self.uid()}))')

    def fab_text(self, size: float) -> None:
        self.items.append(f'(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid {self.uid()}) '
                          f'(effects (font (size {size} {size}) (thickness {n(size * .15)}))))')

    def pad(self, num: str, x1, y1, x2, y2, layers=("F.Cu", "F.Mask", "F.Paste"), mask: float | None = None) -> None:
        """Rectangular pad given by its edges."""
        w, h = x2 - x1, y2 - y1
        m = f" (solder_mask_margin {n(mask)})" if mask is not None else ""
        self.items.append(f'(pad {q(num)} smd roundrect (at {n((x1 + x2) / 2)} {n((y1 + y2) / 2)}) (size {n(w)} {n(h)}) '
                          f'(layers {" ".join(q(s) for s in layers)}) (roundrect_rratio {n(R / min(w, h))}){m} '
                          f'(uuid {self.uid()}))')

    def poly(self, num: str, pts, anchor, layers, mask: float | None = None) -> None:
        """Pad with a free outline. anchor lies inside the outline; the outline is shrunk by R and drawn with a
        line of 2 R, which gives the rounded corners of the TI drawings."""
        ax, ay = anchor
        k = len(pts)
        inner = []
        for i, (x, y) in enumerate(pts):    # axis-parallel outline, clockwise with y downwards
            (x0, y0), (x2, y2) = pts[i - 1], pts[(i + 1) % k]
            d1, d2 = (_sgn(x - x0), _sgn(y - y0)), (_sgn(x2 - x), _sgn(y2 - y))
            inner.append((x - R * (d1[1] + d2[1]), y + R * (d1[0] + d2[0])))
        xy = " ".join(f"(xy {n(round(x - ax, 4))} {n(round(y - ay, 4))})" for x, y in inner)
        m = f" (solder_mask_margin {n(mask)})" if mask is not None else ""
        self.items.append(f'(pad {q(num)} smd custom (at {n(ax)} {n(ay)}) (size 0.1 0.1) (layers '
                          f'{" ".join(q(s) for s in layers)}){m} (options (clearance outline) (anchor rect)) '
                          f'(primitives (gr_poly (pts {xy}) (width {n(2 * R)}) (fill yes))) (uuid {self.uid()}))')

    def write(self) -> None:
        (OUT / f"{self.name}.kicad_mod").write_text("\n".join([self.head, *self.items, "(embedded_fonts no))"]) + "\n",
                                                    encoding="utf-8", newline="\n")


def _sgn(v: float) -> int:
    return (v > 1e-9) - (v < -1e-9)


def _mirror(pts, sx: int, sy: int):
    out = [(sx * x, sy * y) for x, y in pts]
    return out if sx * sy > 0 else out[::-1]


def rpw0010a() -> None:
    f = Footprint("Texas_RPW0010A_VQFN-HR-10_2x2mm", "TI RPW0010A, VQFN-HR 10 pins, 2 x 2 mm; land pattern and stencil "
                  "4225183/A (0.1 mm stencil), datasheet TPS25947", "Texas VQFN-HR RPW TPS25947", 2.4)
    cu, paste = ("F.Cu", "F.Mask"), ("F.Paste",)
    corner = [(-1.2, -0.85), (-0.85, -0.85), (-0.85, -1.2), (-0.6, -1.2), (-0.6, -0.55), (-1.2, -0.55)]
    stencil = [(-1.2, -0.825), (-0.825, -0.825), (-0.825, -1.2), (-0.6, -1.2), (-0.6, -0.55), (-1.2, -0.55)]
    for num, sx, sy in (("1", 1, 1), ("4", 1, -1), ("7", -1, -1), ("10", -1, 1)):
        f.poly(num, _mirror(corner, sx, sy), (-0.725 * sx, -0.7 * sy), cu, NSMD)
        f.poly("", _mirror(stencil, sx, sy), (-0.7125 * sx, -0.6875 * sy), paste)
    for num, x, y in (("2", -0.9, -0.225), ("3", -0.9, 0.225), ("8", 0.9, 0.225), ("9", 0.9, -0.225)):
        f.pad(num, x - 0.3, y - 0.125, x + 0.3, y + 0.125, mask=NSMD)
    for num, x in (("5", -0.25), ("6", 0.25)):
        f.pad(num, x - 0.15, -1.2, x + 0.15, 1.2, cu, NSMD)
        for y in (-0.63, 0.63):
            f.pad("", x - 0.14, y - 0.53, x + 0.14, y + 0.53, paste)
    for sx, sy in ((1, -1), (1, 1), (-1, 1)):
        f.line("F.SilkS", (1.03 * sx, 1.33 * sy), (1.33 * sx, 1.33 * sy), (1.33 * sx, 1.03 * sy), width=0.12)
    f.dot(-1.35, -1.2)
    f.line("F.Fab", (-0.5, -1), (1, -1), (1, 1), (-1, 1), (-1, -0.5), (-0.5, -1), width=0.1)
    f.rect("F.CrtYd", 1.55, 1.55, 0.05)
    f.fab_text(0.5)
    f.write()


def rnm0015a() -> None:
    f = Footprint("Texas_RNM0015A_VQFN-15_2.5x3mm_P0.5mm", "TI RNM0015A, VQFN 15 pins, 2.5 x 3 mm; land pattern and "
                  "stencil 4222000/B (0.125 mm stencil), pads 7-13 solder mask defined, datasheet TPS63070",
                  "Texas VQFN RNM TPS63070", 2.9)
    opening, paste = ("F.Mask",), ("F.Paste",)
    for i in range(4):                                                       # 1-4, left column
        f.pad(str(i + 1), -1.45, -0.875 + 0.5 * i, -0.85, -0.625 + 0.5 * i, mask=NSMD)
    for num, x, y in (("5", -0.725, 1.4), ("6", -0.225, 1.4), ("14", -0.225, -1.4), ("15", -0.725, -1.4)):
        f.pad(num, x - 0.125, y - 0.3, x + 0.125, y + 0.3, mask=NSMD)
    # 12/13 (VIN) and 7/8 (VOUT): one copper area per pair, U-shaped mask opening and paste
    u = [(0.15, -1.7), (0.4, -1.7), (0.4, -1.35), (0.65, -1.35), (0.65, -1.7), (0.9, -1.7), (0.9, -1.1), (0.15, -1.1)]
    for left, right, sy in (("13", "12", 1), ("7", "8", -1)):
        y1, y2 = sorted((-1.75 * sy, -1.05 * sy))
        f.pad(left, 0.1, y1, 0.6, y2, ("F.Cu",))
        f.pad(right, 0.45, y1, 0.95, y2, ("F.Cu",))
        f.poly("", _mirror(u, 1, sy), (0.525, -1.225 * sy), opening + paste, 0.0)
    # 11 (L1), 10 (PGND), 9 (L2): mask opening 0.05 mm inside the copper, two paste areas each
    for num, x1, y, apertures in (("11", 0.1, -0.5, (0.388, 1.163)), ("10", -0.25, 0.0, (0.14, 1.06)),
                                  ("9", 0.1, 0.5, (0.388, 1.163))):
        f.pad(num, x1 - SMD, y - 0.125 - SMD, 1.45 + SMD, y + 0.125 + SMD, ("F.Cu",))
        f.pad("", x1, y - 0.125, 1.45, y + 0.125, opening, 0.0)
        half = 0.36 if num == "10" else 0.2875
        for x in apertures:
            f.pad("", x - half, y - 0.125, x + half, y + 0.125, paste)
    for sx, sy in ((1, -1), (1, 1), (-1, 1)):
        f.line("F.SilkS", (1.07 * sx, 1.62 * sy), (1.37 * sx, 1.62 * sy), (1.37 * sx, 1.1 * sy), width=0.12)
    f.dot(-1.45, -1.2)
    f.line("F.Fab", (-0.625, -1.5), (1.25, -1.5), (1.25, 1.5), (-1.25, 1.5), (-1.25, -0.875), (-0.625, -1.5), width=0.1)
    f.rect("F.CrtYd", 1.75, 2.0, 0.05)
    f.fab_text(0.5)
    f.write()


def xfl4020() -> None:
    f = Footprint("L_Coilcraft_XFL4020", "Coilcraft XFL4020, 4 x 4 mm, 2.1 mm high; land pattern Document 745-3, "
                  "revised 03/10/26. Pad 1 = marked (short) lead, connect it to the switch node",
                  "inductor Coilcraft XFL4020", 3.4)
    for num, x in (("1", -1.185), ("2", 1.185)):
        f.pad(num, x - 0.49, -1.7, x + 0.49, 1.7)
    f.rect("F.SilkS", 2.27, 2.27, 0.12)
    f.line("F.SilkS", (-2.45, -1.7), (-2.45, 1.7), width=0.15)
    f.rect("F.Fab", 2, 2, 0.1)
    f.line("F.Fab", (-1.6, -1.6), (-1.6, 1.6), width=0.1)
    f.rect("F.CrtYd", 2.6, 2.6, 0.05)
    f.fab_text(0.8)
    f.write()


def jz_trimmer() -> None:
    f = Footprint("C_Trimmer_Knowles_JZ_4.5x3.2mm", "Knowles Voltronics JZ series trimmer capacitor, 4.5 x 3.2 mm, 1.45 mm "
                  "high; suggested footprint V-7531 rev G (0.15 mm paste). Pad 1 = hot end, pad 2 = rotor (connect to GND). "
                  "No flow soldering", "trimmer capacitor Knowles Voltronics JZ030", 2.8)
    for num, x in (("1", -1.95), ("2", 1.95)):
        f.pad(num, x - 0.45, -0.7, x + 0.45, 0.7)
    for sy in (-1, 1):
        f.line("F.SilkS", (-1.6, 1.75 * sy), (2.4, 1.75 * sy), (2.4, 0.95 * sy), width=0.12)
    f.line("F.Fab", (-1.45, -1.6), (2.25, -1.6), (2.25, 1.6), (-1.45, 1.6), (-2.25, 0.8), (-2.25, -0.8), (-1.45, -1.6), width=0.1)
    f.rect("F.CrtYd", 2.65, 2.0, 0.05)
    f.fab_text(0.8)
    f.write()


if __name__ == "__main__":
    if OUT.exists() and any(OUT.glob("*.kicad_mod")) and "--force" not in sys.argv:
        sys.exit("footprints already exist; use --force to overwrite manual edits")
    OUT.mkdir(parents=True, exist_ok=True)
    rpw0010a(), rnm0015a(), xfl4020(), jz_trimmer()
    (OUT.parents[1] / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "I2C_Board")(type "KiCad")'
                                                 '(uri "${KIPRJMOD}/lib/I2C_Board.pretty")(options "")(descr ""))\n)\n',
                                                 encoding="utf-8", newline="\n")
    print("wrote", ", ".join(p.stem for p in sorted(OUT.glob("*.kicad_mod"))))
