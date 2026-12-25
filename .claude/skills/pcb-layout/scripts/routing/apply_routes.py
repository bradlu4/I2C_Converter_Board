"""Merge route files and draw them in an EasyEDA project through an offline session.

python apply_routes.py --session ID --project NAME --board NAME --geo board.geo.json [--replace] [--silk silk.json] [--work DIR] routes1.json [...]
Route files: see check_routes.py. board.geo.json comes from check_routes.py (it says which pins belong to a net).
--silk writes the texts and part references planned by placement/silkscreen.py (all other board texts on the top silkscreen are replaced).
Without route files only the silkscreen is written; the copper stays as it is.
--replace deletes all tracks, vias, copper areas and keepouts of the board first. Work on a copy of the project before the real one.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

CLI = "C:/Program Files/easyeda-pro/easyeda-pro.exe"
short = lambda name: name.split("/")[-1] if name.startswith("/") else name     # Net-(U101-EN/UVLO) stays whole
NAMES = {"USB_DP": "USB_D+", "USB_DM": "USB_D-"}


def run(session, code, timeout=600, args=None):
    command = [CLI, "invoke", "--session", session, "--timeout", str(timeout * 1000), "--code-file", str(code)]
    if args:
        command += ["--args", json.dumps(args)]
    text = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    answer = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
    if not answer.get("ok"):
        sys.exit(json.dumps(answer, ensure_ascii=False)[:2000])
    return answer["value"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("routes", nargs="*")
    for name in ("session", "project", "board", "geo"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--replace", action="store_true"), p.add_argument("--silk"), p.add_argument("--work", default=".")
    a = p.parse_args()
    pin_of = {}
    for ref, number, net, *_ in json.load(open(a.geo, encoding="utf-8"))["pads"]:
        if net and number:
            pin_of.setdefault(short(net), f"{ref}.{number}"), pin_of.setdefault(f"{ref}.{number}", f"{ref}.{number}")
    data = {"project": a.project, "board": a.board, "replace": a.replace, "copper": bool(a.routes), "tracks": [], "vias": [], "areas": [], "keepouts": []}
    data["silk"] = json.load(open(a.silk, encoding="utf-8")) if a.silk else None
    for file in a.routes:
        for key, items in json.load(open(file, encoding="utf-8")).items():
            if key in ("tracks", "vias", "areas"):
                data[key] += [[pin_of[NAMES.get(i[0], i[0])], *i[1:]] for i in items]
            elif key == "keepouts":
                data[key] += items
    code = Path(a.work) / "apply_routes.generated.js"
    source = Path(__file__).resolve().parents[1] / "easyeda_api" / "apply_routes.js"
    code.write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n" + source.read_text(encoding="utf-8"), encoding="utf-8")
    result = run(a.session, code)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
