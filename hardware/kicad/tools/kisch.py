"""Small helper that writes KiCad 10 schematic sheets from Python.

Coordinates are in grid units of 2.54 mm (half units allowed), x to the right, y downwards.
Symbols come from the installed KiCad libraries or from the project library and are embedded
flattened (no "extends"), as eeschema does. Junctions are derived from the geometry.
"""
from __future__ import annotations

import re
import uuid
from collections import defaultdict
from pathlib import Path

import parts

U = 2.54
KICAD_SYM = Path("C:/Program Files/KiCad/10.0/share/kicad/symbols")
NS = uuid.UUID("6f0c2a52-6a0e-4a8e-9d53-3f1d6a5b7c10")
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+')


def parse(text: str):
    stack: list[list] = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(tok)
    return stack[0][0]


def dump(node, ind: int = 0) -> str:
    if not isinstance(node, list):
        return node
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(node) + ")"
    head = [x for x in node if not isinstance(x, list)]
    pad = "\t" * (ind + 1)
    body = "\n".join(pad + dump(x, ind + 1) for x in node if isinstance(x, list))
    return "(" + " ".join(head) + "\n" + body + "\n" + "\t" * ind + ")"


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def n(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".") if v else "0"


class Library:
    """Loads symbols, resolves 'extends' and exposes the pin positions."""

    def __init__(self, project_lib: Path):
        self.project = project_lib
        self.files: dict[str, dict] = {}

    def _load(self, lib: str) -> dict:
        if lib not in self.files:
            path = self.project if lib == self.project.stem else KICAD_SYM / f"{lib}.kicad_sym"
            root = parse(path.read_text(encoding="utf-8"))
            self.files[lib] = {s[1].strip('"'): s for s in root if isinstance(s, list) and s[0] == "symbol"}
        return self.files[lib]

    def get(self, lib_id: str):
        lib, name = lib_id.split(":")
        syms = self._load(lib)
        node = syms[name]
        ext = [x for x in node if isinstance(x, list) and x[0] == "extends"]
        if ext:
            parent_name = ext[0][1].strip('"')
            parent = syms[parent_name]
            own = {x[1]: x for x in node if isinstance(x, list) and x[0] == "property"}
            merged = [own.pop(x[1], x) if isinstance(x, list) and x[0] == "property" else x for x in parent]
            last = max(i for i, x in enumerate(merged) if isinstance(x, list) and x[0] == "property")
            merged[last + 1:last + 1] = own.values()          # properties that only the derived symbol has
            node = [([y if not (isinstance(y, str) and y.startswith(f'"{parent_name}_')) else
                      y.replace(parent_name, name, 1) for y in x]
                     if isinstance(x, list) and x[0] == "symbol" else x) for x in merged]
        out = list(node)
        out[1] = q(lib_id)
        pins, self.units = {}, {}               # units: pin number -> unit (0 = common to all units)
        for unit in out:
            if isinstance(unit, list) and unit[0] == "symbol":
                number = int(unit[1].strip('"').rsplit("_", 2)[1])
                for p in unit:
                    if isinstance(p, list) and p[0] == "pin":
                        d = {x[0]: x for x in p if isinstance(x, list)}
                        self.units[d["number"][1].strip('"')] = number
                        pins[d["number"][1].strip('"')] = (float(d["at"][1]) / U, float(d["at"][2]) / U,
                                                           d["name"][1].strip('"'))
        props = {x[1].strip('"'): x[2].strip('"') for x in out if isinstance(x, list) and x[0] == "property"}
        return out, pins, props


class Sheet:
    def __init__(self, lib: Library, project: str, name: str, title: str, path: str, page: str, paper="A3"):
        self.lib, self.project, self.name, self.title = lib, project, name, title
        self.path, self.page, self.paper = path, page, paper
        self.syms: dict[str, list] = {}
        self.items: list[str] = []
        self.wires: list[tuple] = []
        self.points: list[tuple] = []          # pin positions (for junctions)
        self.parts: dict[str, dict] = {}       # ref -> {pin number: (x, y)}
        self.count = defaultdict(int)

    # -- helpers ---------------------------------------------------------------------------------
    def uid(self, kind: str) -> str:
        self.count[kind] += 1
        return str(uuid.uuid5(NS, f"{self.name}/{kind}/{self.count[kind]}"))

    def w(self, *pts) -> None:
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], (self.name, a, b)
            if a != b:
                self.wires.append((a, b))

    def symbol(self, lib_id, ref, value, x, y, rot=0, fields=None, ref_at=None, val_at=None,
               just="left", footprint=None, hide_ref=False, hide_val=False, dnp=False, unit=1, mirror=False, in_bom=True):
        """unit selects one gate of a multi-unit part; mirror flips the symbol left to right (rot 0 only)."""
        node, pins, props = self.lib.get(lib_id)
        pins = {k: v for k, v in pins.items() if self.lib.units[k] in (0, unit)}
        assert not (mirror and rot)
        self.syms[lib_id] = node
        if rot == 90 and just in ("left", "right"):      # KiCad mirrors the justification at 90 degrees
            just = "right" if just == "left" else "left"
        pos = {}
        for num, (px, py, _) in pins.items():
            px = -px if mirror else px
            dx, dy = {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[rot]
            pos[num] = (round(x + dx, 3), round(y + dy, 3))
        self.points += list(set(pos.values()))
        ang = "90" if rot in (90, 270) else "0"
        key = ref if unit == 1 else f"{ref}#{unit}"
        uid = str(uuid.uuid5(NS, f"{self.name}/{key}"))

        def prop(k, v, at, hide):
            ax, ay = at or (x, y)
            j = f" (justify {just})" if just != "center" else ""
            h = " (hide yes)" if hide else ""
            return (f'(property {q(k)} {q(v)} (at {n(ax * U)} {n(ay * U)} {ang}){h} '
                    f'(effects (font (size 1.27 1.27)){j}))')

        fp = footprint if footprint is not None else props.get("Footprint", "")
        out = [f'(symbol (lib_id {q(lib_id)}) (at {n(x * U)} {n(y * U)} {rot}){" (mirror y)" if mirror else ""} (unit {unit}) (exclude_from_sim no) '
               f'(in_bom {"no" if ref.startswith("#") or not in_bom else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) '
               f'(dnp {"yes" if dnp else "no"}) (uuid {q(uid)})',
               prop("Reference", ref, ref_at, hide_ref or ref.startswith("#")),
               prop("Value", value, val_at, hide_val), prop("Footprint", fp, None, True),
               prop("Datasheet", props.get("Datasheet", ""), None, True)]
        for k, v in (fields or {}).items():
            out.append(prop(k, v, None, True))
        out += [f'(pin {q(num)} (uuid {q(str(uuid.uuid5(NS, f"{self.name}/{ref}/{num}")))}))' for num in pins]
        out.append(f'(instances (project {q(self.project)} (path {q(self.path)} (reference {q(ref)}) (unit {unit})))))')
        self.items.append("\n".join(out))
        self.parts.setdefault(ref, {}).update(pos)
        return pos

    # -- two-terminal parts ----------------------------------------------------------------------
    def vert(self, lib_id, ref, value, x, ytop, side="r", rot=0, **kw):
        """Vertical part: upper pin at (x, ytop), lower pin at (x, ytop + 3)."""
        dx, just = (1, "left") if side == "r" else (-1, "right")
        if lib_id == "Device:C_Polarized" and side == "r":
            dx = 1.25
        return self.symbol(lib_id, ref, value, x, ytop + 1.5, rot, ref_at=(x + dx, ytop + 1),
                           val_at=(x + dx, ytop + 2), just=just, **kw)

    def horiz(self, lib_id, ref, value, xleft, y, rot=90, gap=1, **kw):
        """Horizontal part: left pin at (xleft, y), right pin at (xleft + 3, y)."""
        return self.symbol(lib_id, ref, value, xleft + 1.5, y, rot, ref_at=(xleft + 1.5, y - gap),
                           val_at=(xleft + 1.5, y + gap), just="center", **kw)

    FP = {"0402": "0402_1005Metric", "0603": "0603_1608Metric", "0805": "0805_2012Metric",
          "1206": "1206_3216Metric", "1210": "1210_3225Metric", "2512": "2512_6332Metric"}

    def r(self, ref, value, x, y, side="r", size="0402", tol="1%", h=False, **kw):
        f = {"Tolerance": tol, **kw.pop("fields", {})}
        if "MPN" not in f:
            f |= parts.resistor(value, size, tol)
        shown = value if tol == "1%" else f"{value} {tol}"
        fp = f"Resistor_SMD:R_{self.FP[size]}"
        fn = self.horiz if h else self.vert
        return fn("Device:R", ref, shown, x, y, footprint=fp, fields=f, **({} if h else {"side": side}), **kw)

    def c(self, ref, value, x, y, side="r", size="0402", h=False, diel="X7R", gnd=True, **kw):
        fp = f"Capacitor_SMD:C_{self.FP[size]}"
        f = {"Dielectric": diel, **kw.pop("fields", {})}
        if "MPN" not in f:
            f |= parts.capacitor(value, size, diel)
        fn = self.horiz if h else self.vert
        p = fn("Device:C", ref, value, x, y, footprint=fp, fields=f, **({} if h else {"side": side}), **kw)
        if gnd and not h:
            self.gnd(x, y + 3)
        return p

    # -- annotations and nets --------------------------------------------------------------------
    def gnd(self, x, y):
        self.count["pwr"] += 1
        self.symbol("power:GND", f"#PWR{self.page}{self.count['pwr']:02d}", "GND", x, y, hide_val=True)

    def v33(self, x, y):
        self.count["pwr"] += 1
        self.symbol("power:+3V3", f"#PWR{self.page}{self.count['pwr']:02d}", "+3V3", x, y,
                    val_at=(x, y - 1.6), just="center")

    def flag(self, x, y):
        self.count["flg"] += 1
        self.symbol("power:PWR_FLAG", f"#FLG{self.page}{self.count['flg']:02d}", "PWR_FLAG", x, y, hide_val=True)

    def hole(self, ref, x, y):
        """M3 mounting hole with a plated pad, tied to ground; not a bill-of-material item."""
        self.symbol("Mechanical:MountingHole_Pad", ref, "M3", x, y, ref_at=(x + 1.2, y - 0.6), val_at=(x + 1.2, y + 0.3),
                    footprint="MountingHole:MountingHole_3.2mm_M3_Pad", in_bom=False)
        self.gnd(x, y + 1)

    def tp(self, ref, name, x, y, footprint="TestPoint:TestPoint_Pad_D1.0mm"):
        self.symbol("Connector:TestPoint", ref, name, x, y, ref_at=(x + 0.6, y - 1.8), val_at=(x + 0.6, y - 1),
                    footprint=footprint, fields={"Note": "測試點"})

    def label(self, net, x, y, ang=0, shape="passive"):
        j = "right" if ang in (180, 270) else "left"
        self.points.append((x, y))
        self.items.append(f'(global_label {q(net)} (shape {shape}) (at {n(x * U)} {n(y * U)} {ang}) '
                          f'(fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {j})) '
                          f'(uuid {q(self.uid("glabel"))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" '
                          f'(at {n(x * U)} {n(y * U)} 0) (hide yes) (effects (font (size 1.27 1.27)))))')

    def net(self, name, x, y, ang=0):
        self.items.append(f'(label {q(name)} (at {n(x * U)} {n(y * U)} {ang}) (effects (font (size 1.27 1.27)) '
                          f'(justify {"right" if ang in (180, 270) else "left"} bottom)) (uuid {q(self.uid("label"))}))')

    def nc(self, x, y):
        self.items.append(f'(no_connect (at {n(x * U)} {n(y * U)}) (uuid {q(self.uid("nc"))}))')

    def text(self, s, x, y, size=1.5, bold=False):
        b = " (bold yes)" if bold else ""
        self.items.append(f'(text {q(s)} (exclude_from_sim no) (at {n(x * U)} {n(y * U)} 0) (effects '
                          f'(font (size {size} {size}){b}) (justify left top)) (uuid {q(self.uid("text"))}))')

    def box(self, x1, y1, x2, y2):
        self.items.append(f'(rectangle (start {n(x1 * U)} {n(y1 * U)}) (end {n(x2 * U)} {n(y2 * U)}) '
                          f'(stroke (width 0.15) (type dash)) (fill (type none)) (uuid {q(self.uid("rect"))}))')

    # -- output ----------------------------------------------------------------------------------
    def junctions(self) -> set:
        ends = defaultdict(int)
        for a, b in self.wires:
            ends[a] += 1
            ends[b] += 1
        for p in self.points:
            ends[p] += 1
        out = {p for p, k in ends.items() if k >= 3}
        for p in ends:
            for (x1, y1), (x2, y2) in self.wires:
                if p in ((x1, y1), (x2, y2)):
                    continue
                if min(x1, x2) <= p[0] <= max(x1, x2) and min(y1, y2) <= p[1] <= max(y1, y2):
                    out.add(p)
        return out

    def write(self, folder: Path, file_uuid: str, extra: str = "") -> None:
        s = [f'(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0") (uuid {q(file_uuid)}) '
             f'(paper {q(self.paper)}) (title_block (title {q(self.title)}) (date "2026-12-22") (rev "A-draft") '
             f'(comment 1 "I2C Converter Board"))', "(lib_symbols"]
        s += [dump(v, 1) for v in self.syms.values()]
        s.append(")")
        for a, b in self.wires:
            s.append(f'(wire (pts (xy {n(a[0] * U)} {n(a[1] * U)}) (xy {n(b[0] * U)} {n(b[1] * U)})) '
                     f'(stroke (width 0) (type default)) (uuid {q(self.uid("wire"))}))')
        for p in sorted(self.junctions()):
            s.append(f'(junction (at {n(p[0] * U)} {n(p[1] * U)}) (diameter 0) (color 0 0 0 0) (uuid {q(self.uid("j"))}))')
        s += self.items
        s.append(extra)
        s.append("(embedded_fonts no))")
        (folder / f"{self.name}.kicad_sch").write_text("\n".join(s) + "\n", encoding="utf-8", newline="\n")


def make_symbol(name, ref, footprint, datasheet, descr, half_w, top, bottom, pins) -> str:
    """Rectangular symbol; pins = (number, name, type, side, offset) in grid units, y upwards.
    A list of numbers stacks the pins (first visible, the rest hidden passive)."""
    def prop(k, v, y, hide):
        return (f'(property {q(k)} {q(v)} (at 0 {n(y * U)} 0){" (hide yes)" if hide else ""} '
                f'(effects (font (size 1.27 1.27))))')
    out = [f'(symbol {q(name)} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           prop("Reference", ref, top + 2, False), prop("Value", name, top + 1, False),
           prop("Footprint", footprint, 0, True), prop("Datasheet", datasheet, 0, True),
           prop("Description", descr, 0, True),
           f'(symbol {q(name + "_0_1")} (rectangle (start {n(-half_w * U)} {n(top * U)}) (end {n(half_w * U)} '
           f'{n(bottom * U)}) (stroke (width 0.254) (type default)) (fill (type background))))',
           f'(symbol {q(name + "_1_1")}']
    for nums, pname, ptype, side, off in pins:
        nums = [nums] if isinstance(nums, str) else nums
        x, y, a = {"L": (-half_w - 2, off, 0), "R": (half_w + 2, off, 180),
                   "T": (off, top + 2, 270), "B": (off, bottom - 2, 90)}[side]
        for i, num in enumerate(nums):
            out.append(f'(pin {ptype if i == 0 else "passive"} line (at {n(x * U)} {n(y * U)} {a}) (length {n(2 * U)})'
                       f'{" (hide yes)" if i else ""} (name {q(pname)} (effects (font (size 1.27 1.27)))) '
                       f'(number {q(num)} (effects (font (size 1.27 1.27)))))')
    out.append("))")
    return "\n".join(out)
