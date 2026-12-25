"""Merge the board rules and net classes into a .kicad_pro file and copy the custom DRC rules next to it.

Close KiCad first: it rewrites .kicad_pro on exit and would undo the change. Existing keys that are not in the
settings file are kept; net classes and patterns are replaced as a whole. Needs --write; without it, only lists changes.

Usage:  python apply_settings.py path/to/project.kicad_pro [--write]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def merge(old: dict, new: dict, path: str, changes: list[str]) -> dict:
    out = dict(old)
    for key, value in new.items():
        where = f"{path}/{key}"
        if isinstance(value, dict) and isinstance(old.get(key, {}), dict):
            out[key] = merge(old.get(key, {}), value, where, changes)
        elif key not in old or old[key] != value:
            changes.append(f"{where}: {'(new)' if key not in old else 'changed'}")
            out[key] = value
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    if a.project.suffix != ".kicad_pro" or not a.project.is_file():
        print(f"error: not a .kicad_pro file: {a.project}", file=sys.stderr)
        return 2
    if list(a.project.parent.glob("~*.lck")):
        print("error: KiCad has this project open (lock file found); close it first", file=sys.stderr)
        return 2

    changes: list[str] = []
    settings = json.loads((ASSETS / "i2c_converter_settings.json").read_text(encoding="utf-8"))
    merged = merge(json.loads(a.project.read_text(encoding="utf-8")), settings, "", changes)
    rules, target = (ASSETS / "i2c_converter.kicad_dru").read_text(encoding="utf-8"), a.project.with_suffix(".kicad_dru")
    if not target.is_file():
        changes.append(f"{target.name}: (new)")
    elif target.read_text(encoding="utf-8") != rules:
        changes.append(f"{target.name}: REPLACED, rules edited by hand will be lost")
    print("\n".join(changes) or "nothing to change")
    if a.write and changes:
        a.project.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        target.write_text(rules, encoding="utf-8", newline="\n")
        print("written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
