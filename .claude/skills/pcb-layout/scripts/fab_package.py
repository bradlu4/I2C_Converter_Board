"""Build a JLCPCB package (Gerber zip, BOM, CPL) from a KiCad 10 project, after DRC and assembly checks.

Works on a temporary copy, so the KiCad project is never modified. Nothing is uploaded or ordered.

Usage:  python fab_package.py path/to/project.kicad_pro -o OUTPUT_DIR [--allow-drc-errors] [--kicad-cli PATH]

Exit code: 0 = package written, 1 = blocked by DRC errors, 2 = bad input or an export failed.
Read report.txt in the output folder even when the exit code is 0: it lists parts that need a decision.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

OUTPUTS = ("gerbers.zip", "bom_jlcpcb.csv", "cpl_jlcpcb.csv", "report.txt", "drc.json")
FIELDS = ["Reference", "Value", "Footprint", "LCSC", "MPN", "DNP", "EXCLUDE_FROM_BOM"]
# Parts whose orientation JLCPCB's preview most often shows differently from KiCad
POLAR = re.compile(r"^(U|D|Q|J|SW|Y|X|CP|IC|LED)\d|CP_|LED_|D_S|SOT|SO-|SOIC|QF[NP]|SON|DFN|USB")


class FabError(Exception):
    pass


def find_cli(given: str | None) -> str:
    found = [given] if given else [shutil.which("kicad-cli")]
    root = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "KiCad"
    if not given and root.is_dir():
        versions = [p for p in root.iterdir() if re.fullmatch(r"\d+\.\d+", p.name)]
        found += [str(p / "bin" / "kicad-cli.exe") for p in sorted(versions, key=lambda p: float(p.name), reverse=True)]
    for path in found:
        if path and Path(path).is_file():
            return path
    raise FabError("kicad-cli not found; pass --kicad-cli PATH")


def run(cli: str, *args: str) -> None:
    done = subprocess.run([cli, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise FabError(f"kicad-cli {' '.join(args[:3])} failed:\n{done.stdout}{done.stderr}")


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, header: list[str], body: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:      # BOM so Excel shows non-ASCII text correctly
        csv.writer(f).writerows([header, *body])


def natural(ref: str) -> list:
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", ref)]


def drc(cli: str, pcb: Path, out: Path) -> tuple[Counter, int]:
    """Returns (error count by type, number of unconnected items). Schematic mismatches count as errors."""
    run(cli, "pcb", "drc", "--format", "json", "--severity-error", "--schematic-parity", "--refill-zones",
        "-o", str(out), str(pcb))
    data = json.loads(out.read_text(encoding="utf-8"))
    errors = Counter(v["type"] for key in ("violations", "schematic_parity") for v in data.get(key, []))
    return errors, len(data.get("unconnected_items", []))


def build(cli: str, project: Path, out: Path, allow_errors: bool) -> int:
    for ext in (".kicad_pcb", ".kicad_sch"):
        if not project.with_suffix(ext).is_file():
            raise FabError(f"missing {project.with_suffix(ext).name}")
    out.mkdir(parents=True, exist_ok=True)
    for name in OUTPUTS:                       # an old package must not survive a run that is blocked
        (out / name).unlink(missing_ok=True)

    with tempfile.TemporaryDirectory(prefix="fab_") as tmp:
        work = Path(tmp) / "project"
        shutil.copytree(project.parent, work, ignore=shutil.ignore_patterns(".git", "*.lck", "*-backups"))
        pcb, sch = (work / (project.stem + ext) for ext in (".kicad_pcb", ".kicad_sch"))
        gerbers = Path(tmp) / "gerbers"
        gerbers.mkdir()

        errors, unconnected = drc(cli, pcb, out / "drc.json")
        report = [f"DRC errors: {sum(errors.values())}, unconnected: {unconnected}"]
        report += [f"  {n} x {kind}" for kind, n in errors.most_common()]
        if (errors or unconnected) and not allow_errors:
            report.append("BLOCKED: fix the errors, or pass --allow-drc-errors after the owner accepts each one.")
            (out / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
            print("\n".join(report))
            return 1

        copper = re.findall(r'^\s*\(\d+ "((?:F|B|In\d+)\.Cu)"', pcb.read_text(encoding="utf-8"), re.M)
        layers = copper + ["F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "F.Mask", "B.Mask", "Edge.Cuts"]
        run(cli, "pcb", "export", "gerbers", "--check-zones", "--subtract-soldermask", "-l", ",".join(layers),
            "-o", str(gerbers), str(pcb))
        run(cli, "pcb", "export", "drill", "--excellon-separate-th", "-o", str(gerbers) + os.sep, str(pcb))
        run(cli, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--exclude-dnp",
            "-o", str(Path(tmp) / "pos.csv"), str(pcb))
        run(cli, "sch", "export", "bom", "--fields", ",".join(FIELDS), "--labels", ",".join(FIELDS),
            "--ref-range-delimiter", "", "-o", str(Path(tmp) / "bom.csv"), str(sch))
        placed = {r["Ref"]: r for r in rows(Path(tmp) / "pos.csv")}
        parts = {r["Reference"]: r for r in rows(Path(tmp) / "bom.csv")}

        files = sorted(gerbers.iterdir())
        if not any(f.suffix == ".drl" for f in files) or len(files) < len(layers):
            raise FabError(f"incomplete Gerber set: {[f.name for f in files]}")
        with zipfile.ZipFile(out / "gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)

    bare = {ref for ref, r in parts.items() if r["Footprint"].startswith(("TestPoint:", "MountingHole:"))}   # copper only
    fitted = {ref: r for ref, r in parts.items() if not r["DNP"] and not r["EXCLUDE_FROM_BOM"] and ref not in bare}
    dnp = [ref for ref, r in parts.items() if r["DNP"]]
    machine = {ref: r for ref, r in fitted.items() if r["LCSC"] and ref in placed}

    groups = defaultdict(list)
    for ref, r in machine.items():
        groups[r["Value"], r["Footprint"].split(":")[-1], r["LCSC"]].append(ref)
    write(out / "bom_jlcpcb.csv", ["Comment", "Designator", "Footprint", "JLCPCB Part #"],
          [[value, ",".join(sorted(refs, key=natural)), fp, lcsc] for (value, fp, lcsc), refs in sorted(groups.items())])
    write(out / "cpl_jlcpcb.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"],
          [[ref, placed[ref]["PosX"], placed[ref]["PosY"], "Top" if placed[ref]["Side"] == "top" else "Bottom",
            placed[ref]["Rot"]] for ref in sorted(machine, key=natural)])

    def listing(title: str, refs) -> None:
        refs = sorted(refs, key=natural)
        report.append(f"{title}: {len(refs)}" + (f"\n  {', '.join(refs)}" if refs else ""))

    report.append(f"copper layers: {len(copper)}, Gerber/drill files: {len(files)}")
    listing("placed by JLCPCB", machine)
    listing("NO LCSC number, not in BOM/CPL (consign, global sourcing or hand solder)",
            (ref for ref, r in fitted.items() if not r["LCSC"]))
    listing("has LCSC number but no position (not on the board, or excluded from position files)",
            (ref for ref, r in fitted.items() if r["LCSC"] and ref not in placed))
    listing("on the board but not in the schematic BOM", (ref for ref in placed if ref not in parts))
    listing("DNP", dnp)
    report.append(f"test points and mounting holes (nothing to assemble): {len(bare)}")
    listing("on the bottom side (Economic PCBA is single-sided)", (r for r in machine if placed[r]["Side"] != "top"))
    listing("check pin 1 / polarity one by one in JLCPCB's preview",
            (ref for ref in machine if POLAR.search(ref) or POLAR.search(machine[ref]["Footprint"])))
    if errors or unconnected:
        report.append("WARNING: package written with DRC errors (--allow-drc-errors).")
    (out / "report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--allow-drc-errors", action="store_true")
    p.add_argument("--kicad-cli")
    a = p.parse_args()
    try:
        project, out = a.project.resolve(), a.output.resolve()
        if project.suffix != ".kicad_pro" or not project.is_file():
            raise FabError(f"not a .kicad_pro file: {project}")
        return build(find_cli(a.kicad_cli), project, out, a.allow_drc_errors)
    except FabError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
