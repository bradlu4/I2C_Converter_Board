"""Build a KiCad board from a placement and route files, for an offline DRC. Run with KiCad's own python.

python kicad_board.py base.kicad_pcb placement.json out.kicad_pcb [routes.json ...]
Route files: see check_routes.py. Also writes out.geo.json (pad outlines, tracks, filled areas in board mm) for drawing.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pcbnew

ASSETS = Path(__file__).resolve().parents[2] / "assets"
OX, OY, W, H = 50.0, 130.0, 100.0, 80.0                             # board origin (lower left) in KiCad coordinates
LAYER = {1: pcbnew.F_Cu, 2: pcbnew.In1_Cu, 3: pcbnew.In2_Cu, 4: pcbnew.B_Cu}
RENAME = {"USB_DP": "USB_D+", "USB_DM": "USB_D-"}                   # KiCad recognises a pair only by +/-
nm = pcbnew.FromMM


def short(name):
    """Net name without the sheet path; Net-(U101-EN/UVLO) stays whole."""
    return name.split("/")[-1] if name.startswith("/") else name


def at(x, y):
    return pcbnew.VECTOR2I(nm(OX + x), nm(OY - y))


def outline(poly, points):
    poly.NewOutline()
    for x, y in points:
        poly.Append(nm(OX + x), nm(OY - y))


def main():
    base, placement, out, *files = sys.argv[1:]
    board = pcbnew.LoadBoard(base)
    pos = json.load(open(placement, encoding="utf-8"))
    for item in list(board.GetDrawings()) + list(board.GetTracks()) + list(board.Zones()):
        board.Delete(item)
    nets, pins = {}, {}
    for fp in board.GetFootprints():
        x, y, deg = pos[fp.GetReference()]
        fp.SetPosition(at(x, y))
        fp.SetOrientationDegrees(deg)
        thermal = {p.GetNumber() for p in fp.Pads() if p.GetNumber() and p.GetDrillSize().x == nm(0.2)}
        for pad in fp.Pads():
            if pad.GetNumber() in thermal:                          # exposed pad with vias: solid copper, no thermal spokes
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            if pad.GetNumber():
                pins[f"{fp.GetReference()}.{pad.GetNumber()}"] = pad.GetNet()
            if pad.GetNetname():
                nets[pad.GetNetname()] = nets[short(pad.GetNetname())] = pad.GetNet()
    for old, new in RENAME.items():
        nets[old].SetNetname(new)
    board.SetCopperLayerCount(4)
    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
    edge.SetLayer(pcbnew.Edge_Cuts), edge.SetWidth(nm(0.1)), edge.SetStart(at(0, 0)), edge.SetEnd(at(W, H))
    board.Add(edge)

    def net(name):
        found = nets.get(name) or pins.get(name)
        if not found:
            sys.exit(f"unknown net or pin: {name}")
        return found

    for file in files:
        data = json.load(open(file, encoding="utf-8"))
        for name, layer, width, points in data.get("tracks", []):
            for a, b in zip(points, points[1:]):
                track = pcbnew.PCB_TRACK(board)
                track.SetStart(at(*a)), track.SetEnd(at(*b)), track.SetWidth(nm(width)), track.SetLayer(LAYER[layer]), track.SetNet(net(name))
                board.Add(track)
        for name, x, y, hole, size in data.get("vias", []):
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(at(x, y)), via.SetDrill(nm(hole)), via.SetWidth(nm(size)), via.SetNet(net(name))
            board.Add(via)
        for name, layer, priority, points, *rest in data.get("areas", []):
            zone = pcbnew.ZONE(board)
            zone.SetLayer(LAYER[layer]), zone.SetNet(net(name)), zone.SetAssignedPriority(priority)
            outline(zone.Outline(), points)
            zone.SetLocalClearance(nm(0.2)), zone.SetMinThickness(nm(0.15))
            zone.SetThermalReliefGap(nm(0.2)), zone.SetThermalReliefSpokeWidth(nm(0.25))
            zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if "solid" in rest else pcbnew.ZONE_CONNECTION_THERMAL)
            zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            board.Add(zone)
        for layers, points, what, name in data.get("keepouts", []):
            area = pcbnew.ZONE(board)
            area.SetIsRuleArea(True), area.SetZoneName(name)
            layer_set = pcbnew.LSET()
            for n in layers:
                layer_set.AddLayer(LAYER[n])
            area.SetLayerSet(layer_set)
            outline(area.Outline(), points)
            area.SetDoNotAllowZoneFills(True), area.SetDoNotAllowTracks(what == "all"), area.SetDoNotAllowVias(what == "all")
            area.SetDoNotAllowPads(False), area.SetDoNotAllowFootprints(False)
            board.Add(area)
    board.BuildConnectivity()
    pcbnew.SaveBoard(out, board)
    # Project settings and custom rules must exist before the zones are filled
    project = Path(out).with_suffix(".kicad_pro")
    settings = json.loads((ASSETS / "i2c_converter_settings.json").read_text(encoding="utf-8"))
    old = json.loads(project.read_text(encoding="utf-8")) if project.is_file() else {}
    for key, value in settings.items():
        old[key] = value
    project.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    shutil.copy(ASSETS / "i2c_converter.kicad_dru", Path(out).with_suffix(".kicad_dru"))
    # A new process: this one still holds the default project settings of `out` and would write them back
    sys.exit(subprocess.run([sys.executable, __file__, "--fill", out]).returncode)


def fill(out):
    wanted = json.loads((ASSETS / "i2c_converter_settings.json").read_text(encoding="utf-8"))["board"]["design_settings"]["rules"]
    board = pcbnew.LoadBoard(out)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(out, board)
    rules = json.loads(Path(out).with_suffix(".kicad_pro").read_text(encoding="utf-8"))["board"]["design_settings"]["rules"]
    wrong = {key: rules.get(key) for key, value in wanted.items() if rules.get(key) != value}
    if wrong:
        sys.exit(f"board rules were not applied: {wrong}")
    nets = {pad.GetNetname() for fp in board.GetFootprints() for pad in fp.Pads() if pad.GetNetname()}

    rings = lambda poly: [[[round(poly.Outline(i).CPoint(j).x / 1e6 - OX, 3), round(OY - poly.Outline(i).CPoint(j).y / 1e6, 3)]
                           for j in range(poly.Outline(i).PointCount())] for i in range(poly.OutlineCount())]
    geo = {"pads": [], "tracks": [], "vias": [], "fills": [], "nets": sorted({short(n) for n in nets})}
    names = {number: layer for layer, number in LAYER.items()}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            on = [n for n, l in LAYER.items() if pad.IsOnLayer(l)]
            if on:
                poly = pcbnew.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly, LAYER[on[0]], 0, nm(0.005), pcbnew.ERROR_INSIDE)
                p = pad.GetPosition()
                geo["pads"].append([fp.GetReference(), pad.GetNumber(), pad.GetNetname(), on, rings(poly), round(pad.GetDrillSize().x / 1e6, 3),
                                    round(p.x / 1e6 - OX, 3), round(OY - p.y / 1e6, 3)])
    for t in board.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        if t.GetClass() == "PCB_VIA":
            geo["vias"].append([t.GetNetname(), round(s.x / 1e6 - OX, 3), round(OY - s.y / 1e6, 3), t.GetDrillValue() / 1e6, t.GetWidth(pcbnew.F_Cu) / 1e6])
        else:
            geo["tracks"].append([t.GetNetname(), names[t.GetLayer()], t.GetWidth() / 1e6, round(s.x / 1e6 - OX, 3), round(OY - s.y / 1e6, 3),
                                  round(e.x / 1e6 - OX, 3), round(OY - e.y / 1e6, 3)])
    for zone in board.Zones():
        if not zone.GetIsRuleArea():
            geo["fills"].append([zone.GetNetname(), names[zone.GetFirstLayer()], rings(zone.GetFilledPolysList(zone.GetFirstLayer()))])
    json.dump(geo, open(Path(out).with_suffix(".geo.json"), "w", encoding="utf-8"), ensure_ascii=False)


def only(source, target, wanted):
    """Copy of the board where only the wanted nets still exist: kicad-cli lists at most 499 open connections."""
    board = pcbnew.LoadBoard(source)
    wanted = set(wanted.split(","))
    for item in [p for f in board.GetFootprints() for p in f.Pads()] + list(board.GetTracks()) + list(board.Zones()):
        if short(item.GetNetname()) not in wanted:
            item.SetNetCode(0)
    pcbnew.SaveBoard(target, board)


if __name__ == "__main__":
    {"--fill": fill, "--only": only}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1].startswith("--") else main()
