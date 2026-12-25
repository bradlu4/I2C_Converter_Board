"""Build the zip files for importing a KiCad 10 project into EasyEDA Pro.

EasyEDA's documentation (2026-12-25) promises support for KiCad versions *below* 10.0, so two packages are written:
  <name>_kicad9.zip   the same design rewritten to the KiCad 9 file format - try this one first
  <name>_kicad10.zip  the files as KiCad 10 writes them
Both hold the schematic, every footprint the design uses (as a project library), and a board with all footprints on a
grid and their nets assigned, so the exact KiCad land patterns are carried over. The board is not a layout.
reference.net is the KiCad netlist, to be compared after the import with compare_netlist.py.
parts.json holds the fields of every part, for easyeda_api/sync_parts.js to write after the import.

Works on temporary copies; the project is never modified and nothing is uploaded.
Run it with KiCad's Python, because it needs the pcbnew module:
  "C:/Program Files/KiCad/10.0/bin/python.exe" easyeda_package.py path/to/project.kicad_pro -o OUTPUT_DIR
Exit code: 0 = written and checked, 1 = the KiCad 9 copy does not match the original, 2 = bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew
from compare_netlist import read_kicad

KICAD = Path(sys.executable).resolve().parent                      # .../KiCad/10.0/bin
SYSTEM_FOOTPRINTS = KICAD.parent / "share" / "kicad" / "footprints"
SCH9, PCB9 = "20250114", "20241229"                                # file versions written by KiCad 9.0
# Statements that only KiCad 10 writes; they carry no connection or geometry data
ONLY10 = re.compile(r"\s*\((?:duplicate_p(?:ad|in)_numbers_are_jumpers|in_pos_files|show_name|do_not_autoplace|capping|filling) \w+\)"
                    r"|\s*\((?:tenting|covering|plugging)(?:\s*\((?:front|back) \w+\))+\s*\)")
CLOSED   = 5.0                                                     # mm, more than half of any pad here
STRING = r'"(?:[^"\\]|\\.)*"'


def netlist(sch: Path, out: Path) -> None:
    done = subprocess.run([str(KICAD / "kicad-cli.exe"), "sch", "export", "netlist", "-o", str(out), str(sch)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode or not out.is_file():
        raise SystemExit(f"netlist export failed:\n{done.stdout}{done.stderr}")


def adapt_footprint(fp) -> None:
    """Express land patterns the way EasyEDA reads them (each found by comparing its Gerber files with KiCad's):
    - an SMD pad without paste or mask opening gets one over its full area, on top of the separate openings of the
      footprint. A large negative margin keeps it closed;
    - a through-hole pad never gets paste, so pin-in-paste joints (USB-C shell) need a separate opening;
    - the line width of a custom pad shape is ignored, so the pad shrinks. Replace the shape by its real outline."""
    for pad in list(fp.Pads()):
        layers = pad.GetLayerSet()
        smd = pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
        for layer, margin in ((pcbnew.F_Paste, pad.SetLocalSolderPasteMargin), (pcbnew.F_Mask, pad.SetLocalSolderMaskMargin)):
            if smd and layers.Contains(pcbnew.F_Cu) and not layers.Contains(layer):
                layers.AddLayer(layer)
                margin(pcbnew.FromMM(-CLOSED))
        pad.SetLayerSet(layers)
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and layers.Contains(pcbnew.F_Paste):
            opening = pcbnew.PAD(pad)
            opening.SetNumber("")
            opening.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            opening.SetDrillSize(pcbnew.VECTOR2I(0, 0))
            only = pcbnew.LSET()
            only.AddLayer(pcbnew.F_Paste)
            opening.SetLayerSet(only)
            opening.SetNetCode(0)
            fp.Add(opening)
            layers.RemoveLayer(pcbnew.F_Paste)
            pad.SetLayerSet(layers)
        if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM:
            outline = pcbnew.SHAPE_POLY_SET(pad.GetEffectivePolygon(pcbnew.F_Cu, pcbnew.ERROR_INSIDE))
            outline.Move(pcbnew.VECTOR2I(0, 0) - pad.GetPosition())
            pad.DeletePrimitivesList()
            pad.AddPrimitivePoly(pcbnew.F_Cu, outline, 0, True)


def build_board(project: Path, parts: dict, nets: dict) -> list[str]:
    """Collect the footprints in lib/used.pretty and place them on a grid. Returns the missing footprints."""
    local = {}                                                     # project libraries: nickname -> folder
    table = project.parent / "fp-lib-table"
    if table.is_file():
        for name, uri in re.findall(r'\(name "?([^")]+)"?\).*?\(uri "?([^")]+)"?\)', table.read_text(encoding="utf-8")):
            local[name] = Path(uri.replace("${KIPRJMOD}", str(project.parent)))
    used = project.parent / "lib" / "used.pretty"
    used.mkdir(parents=True, exist_ok=True)
    board, items, missing = pcbnew.BOARD(), {}, []
    board.SetCopperLayerCount(4)
    for name in nets:
        items[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(items[name])
    where = {pin: name for name, pins in nets.items() for pin in pins}
    x = y = 10.0
    row = 0.0
    for ref, part in sorted(parts.items()):
        lib, _, name = part["footprint"].partition(":")
        folder = local.get(lib, SYSTEM_FOOTPRINTS / f"{lib}.pretty")
        fp = pcbnew.FootprintLoad(str(folder), name) if (folder / f"{name}.kicad_mod").is_file() else None
        if fp is None:
            missing.append(f"{ref}: {part['footprint'] or '(none)'}")
            continue
        if not (used / f"{name}.kicad_mod").is_file():
            shutil.copy2(folder / f"{name}.kicad_mod", used / f"{name}.kicad_mod")
        adapt_footprint(fp)
        fp.SetFPIDAsString(part["footprint"])
        fp.SetReference(ref)
        fp.SetValue(part["value"])
        for pad in fp.Pads():
            if f"{ref}.{pad.GetNumber()}" in where:
                pad.SetNet(items[where[f"{ref}.{pad.GetNumber()}"]])
        box = fp.GetBoundingBox(False)
        w, h = box.GetWidth() / 1e6 + 2, box.GetHeight() / 1e6 + 2
        if x + w > 200:
            x, y, row = 10.0, y + row, 0.0
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)) - box.GetPosition())
        x, row = x + w, max(row, h)
        board.Add(fp)
    for folder in {used, *local.values()}:                         # the schematic refers to the library copies
        for mod in folder.glob("*.kicad_mod"):
            fp = pcbnew.FootprintLoad(str(folder), mod.stem)
            adapt_footprint(fp)
            pcbnew.FootprintSave(str(folder), fp)
    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)            # placeholder outline around the grid
    edge.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(5), pcbnew.FromMM(5)))
    edge.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(205), pcbnew.FromMM(y + row + 5)))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(pcbnew.FromMM(0.1))
    board.Add(edge)
    board.Save(str(project.with_suffix(".kicad_pcb")))
    return missing


def drop_power_flags(folder: Path) -> int:
    """Remove PWR_FLAG symbols (an ERC aid only). EasyEDA takes them for a power net of that name, which shorts every
    flagged net together: GND, VSYS, VBUS and 5 more became one net in the first import (2026-12-25)."""
    start, count = '(symbol (lib_id "power:PWR_FLAG")', 0
    for sch in folder.rglob("*.kicad_sch"):
        text = sch.read_text(encoding="utf-8")
        flat = re.sub(r'\(symbol\s+\(lib_id "power:PWR_FLAG"\)', start, text)
        while (at := flat.find(start)) >= 0:
            depth = 0
            for m in re.compile(rf"{STRING}|[()]").finditer(flat, at):
                depth += {"(": 1, ")": -1}.get(m[0], 0)
                if depth == 0:
                    flat, count = flat[:at] + flat[m.end():], count + 1
                    break
        sch.write_text(flat, encoding="utf-8", newline="\n")
    return count


def rename_fields(folder: Path) -> None:
    """Use EasyEDA's names for the part-number fields, so that its BOM and the order page find them."""
    for f in (x for x in folder.rglob("*") if x.suffix in (".kicad_sch", ".kicad_sym")):
        text = f.read_text(encoding="utf-8")
        for old, new in (("LCSC", "Supplier Part"), ("MPN", "Manufacturer Part")):
            text = text.replace(f'(property "{old}"', f'(property "{new}"')
        f.write_text(text, encoding="utf-8", newline="\n")


def part_fields(reference: Path) -> dict:
    """Fields of every part. The importer gives all PCB parts of one symbol the same part number and value (125 wrong
    LCSC numbers in the first import), and it ignores "DNP" and "not in BOM"; sync_parts.js repairs both."""
    parts, names = {}, set()
    for comp in re.split(r"\(comp\b", reference.read_text(encoding="utf-8").split("(libparts", 1)[0])[1:]:
        ref = json.loads(re.search(rf"\(ref ({STRING})\)", comp)[1])
        value = json.loads(re.search(rf"\(value ({STRING})\)", comp)[1])
        fields = {json.loads(n): json.loads(v) for n, v in re.findall(rf"\(field\s+\(name ({STRING})\)\s*({STRING})\)", comp)}
        flags = set(re.findall(r'\(property\s+\(name "(dnp|exclude_from_bom)"\)', comp))
        other = {n: v for n, v in fields.items() if n not in ("LCSC", "MPN", "Manufacturer", "Footprint", "Datasheet", "Description")}
        names |= set(other)
        parts[ref] = {"addIntoBom": not flags, "supplierId": fields.get("LCSC", ""), "manufacturerId": fields.get("MPN", ""),
                      "manufacturer": fields.get("Manufacturer", ""), "other": {**other, "Value": value}}
    for part in parts.values():                                    # an empty text clears what another part left behind
        part["other"] = {**dict.fromkeys(sorted(names), ""), **part["other"]}
    return parts


def to_kicad9(folder: Path) -> None:
    for f in (x for x in folder.rglob("*") if x.suffix in (".kicad_sch", ".kicad_pcb", ".kicad_mod", ".kicad_sym")):
        text = ONLY10.sub("", f.read_text(encoding="utf-8"))
        if f.suffix == ".kicad_mod":
            text = re.sub(r"\(version \d+\)", f"(version {PCB9})", text, count=1).replace('(generator_version "10.0")', '(generator_version "9.0")')
        f.write_text(text, encoding="utf-8", newline="\n")
    for sch in folder.rglob("*.kicad_sch"):
        head, rest = (s := sch.read_text(encoding="utf-8"))[:300], s[300:]
        head = re.sub(r"\(version \d+\)", f"(version {SCH9})", head, count=1)
        sch.write_text(head.replace('(generator_version "10.0")', '(generator_version "9.0")') + rest, encoding="utf-8", newline="\n")
    for pcb in folder.rglob("*.kicad_pcb"):
        text = pcb.read_text(encoding="utf-8")
        # KiCad 10 names the net in place; KiCad 9 declares numbered nets first and refers to the number
        names = [n for n in dict.fromkeys(re.findall(rf"\(net ({STRING})\)", text)) if n != '""']
        number = {n: i for i, n in enumerate(names, 1)}
        text = re.sub(rf"\(net ({STRING})\)", lambda m: f"(net {number.get(m[1], 0)} {m[1]})", text)
        declared = "".join(f"\t(net {i} {n})\n" for n, i in [('""', 0), *number.items()])
        text = text.replace("\n\t(footprint ", "\n" + declared + "\t(footprint ", 1)
        text = re.sub(r"\(version \d+\)", f"(version {PCB9})", text, count=1)
        pcb.write_text(text.replace('(generator_version "10.0")', '(generator_version "9.0")', 1), encoding="utf-8", newline="\n")


def board_nets(path: Path) -> set[tuple[str, str]]:
    return {(f"{f.GetReference()}.{p.GetNumber()}", p.GetNetname()) for f in pcbnew.LoadBoard(str(path)).GetFootprints() for p in f.Pads()}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    a = p.parse_args()
    source = a.project.resolve()
    if source.suffix != ".kicad_pro" or not source.with_suffix(".kicad_sch").is_file():
        print(f"error: need a .kicad_pro with a schematic next to it: {a.project}", file=sys.stderr)
        return 2
    a.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        ten, nine = Path(tmp, "kicad10"), Path(tmp, "kicad9")
        ten.mkdir()
        for f in source.parent.iterdir():
            if f.suffix in (".kicad_pro", ".kicad_sch") or f.name in ("sym-lib-table", "fp-lib-table"):
                shutil.copy2(f, ten)
        if (source.parent / "lib").is_dir():
            shutil.copytree(source.parent / "lib", ten / "lib")
        project = ten / source.name
        reference = a.output / "reference.net"
        netlist(project.with_suffix(".kicad_sch"), reference)
        parts, nets = read_kicad(reference)
        missing = build_board(project, parts, nets)
        flags = drop_power_flags(ten)
        rename_fields(ten)
        fields = part_fields(reference)
        (a.output / "parts.json").write_text(json.dumps(fields, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        for junk in ten.glob("*.kicad_prl"):
            junk.unlink()
        shutil.copytree(ten, nine)
        to_kicad9(nine)
        # The rewritten copy must still describe the same circuit
        check = Path(tmp, "check.net")
        netlist(nine / project.with_suffix(".kicad_sch").name, check)
        same_sch = read_kicad(check) == (parts, nets)
        same_pcb = board_nets(nine / project.with_suffix(".kicad_pcb").name) == board_nets(project.with_suffix(".kicad_pcb"))
        for junk in nine.glob("*.kicad_prl"):
            junk.unlink()
        for folder in (nine, ten):
            shutil.make_archive(str(a.output / f"{source.stem}_{folder.name}"), "zip", folder)
    print(f"{len(parts)} parts, {len(nets)} nets, {sum(map(len, nets.values()))} pins")
    print(f"PWR_FLAG symbols removed: {flags}")
    print("not in the BOM:", *sorted(r for r, f in fields.items() if not f["addIntoBom"]))
    print(f"KiCad 9 copy matches the original: schematic {same_sch}, board {same_pcb}")
    if missing:
        print("footprints not found, not on the board:", *missing, sep="\n  ")
    print(f"written to {a.output}")
    return 0 if same_sch and same_pcb and not missing and fields.keys() == parts.keys() else 1


if __name__ == "__main__":
    raise SystemExit(main())
