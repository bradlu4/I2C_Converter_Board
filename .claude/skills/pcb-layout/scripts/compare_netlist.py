"""Compare the KiCad netlist with the netlist EasyEDA Pro exports after an import, pin by pin.

Usage:  python compare_netlist.py reference.net easyeda.net
Export from EasyEDA as *PADS* (File > Export > Export Netlist) or *Protel 2* (command line only). Nets are matched by their pins, so a renamed net is reported as a
rename, not as an error. Exit code: 0 = same connections, 1 = differences, 2 = unreadable input.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)')


def read_kicad(path: Path) -> tuple[dict, dict]:
    """Returns ({ref: {value, footprint}}, {net name: {"REF.pin", ...}})."""
    stack: list[list] = [[]]
    for m in TOKEN.finditer(path.read_text(encoding="utf-8")):
        if m[2] == "(":
            stack.append([])
        elif m[2] == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(m[3] if m[3] is not None else re.sub(r"\\(.)", r"\1", m[1]))
    if not stack[0] or stack[0][0][0] != "export":
        raise ValueError(f"not a KiCad netlist: {path}")

    def children(node, key):
        return [x for x in node if isinstance(x, list) and x and x[0] == key]

    def field(node, key):
        found = children(node, key)
        return found[0][1] if found and len(found[0]) > 1 else ""

    root = stack[0][0]
    parts = {field(c, "ref"): {"value": field(c, "value"), "footprint": field(c, "footprint")}
             for c in children(children(root, "components")[0], "comp")}
    nets = {field(n, "name").replace("{slash}", "/"): {f"{field(x, 'ref')}.{field(x, 'pin')}" for x in children(n, "node")}
            for n in children(children(root, "nets")[0], "net")}
    return parts, nets


def read_easyeda(path: Path) -> tuple[set, dict]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:                                     # the PADS header announces code page 936
        text = raw.decode("gbk", errors="replace")
    refs, nets = read_pads(text) if "*PART*" in text else read_protel2(text)
    if not refs or not nets:
        raise ValueError(f"no parts or nets found; export as PADS or Protel 2: {path}")
    return refs, nets


def read_pads(text: str) -> tuple[set, dict]:
    """*PART* lists 'REF footprint'; *NET* holds '*SIGNAL* name' headers followed by 'REF.PIN REF.PIN ...' lines."""
    refs, nets, section, name = set(), {}, "", ""
    for line in text.splitlines():
        words = line.split()
        if not words:
            continue
        key = words[0].upper()
        if key in ("*SIGNAL*", "*SIG*"):
            section, name = "*NET*", re.sub(r"(\s+-?\d+)+$", "", line.strip()[len(words[0]):]).strip()   # names may hold spaces
            nets.setdefault(name, set())
        elif key.startswith("*"):
            section, name = key, ""
        elif section.startswith("*PART"):
            refs.add(words[0])
        elif section == "*NET*" and name:
            nets[name].update(w for w in words if "." in w)
    return refs, nets


def read_protel2(text: str) -> tuple[set, dict]:
    """Parts are [ ... ] blocks, nets are ( ... ) blocks whose first line is the name and the rest 'REF-PIN ...'."""
    refs, nets, block, kind = set(), {}, [], ""
    for line in text.splitlines():
        line = line.strip()
        if line in ("[", "("):
            kind, block = line, []
        elif line == "]" and kind == "[":
            keys = [x.upper() for x in block]
            refs.add(block[keys.index("DESIGNATOR") + 1] if "DESIGNATOR" in keys else block[0])
            kind = ""
        elif line == ")" and kind == "(":
            nets.setdefault(block[0], set()).update(".".join(x.split()[0].rsplit("-", 1)) for x in block[1:] if x)
            kind = ""
        elif kind and line:
            block.append(line)
    return refs, nets


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        parts, want = read_kicad(Path(sys.argv[1]))
        refs, got = read_easyeda(Path(sys.argv[2]))
    except (OSError, ValueError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    bad = 0

    def problem(text: str) -> None:
        nonlocal bad
        bad += 1
        print("DIFF ", text)

    if set(parts) - refs:
        problem(f"parts missing in EasyEDA: {sorted(set(parts) - refs)}")
    if refs - set(parts):
        problem(f"parts only in EasyEDA: {sorted(refs - set(parts))}")
    where = {pin: name for name, pins in got.items() for pin in pins}
    # Single-pin nets are unconnected pins; EasyEDA may leave them out, but it must not connect them to anything
    for name, pins in want.items():
        homes = Counter(where.get(p) for p in pins)
        if len(pins) == 1:
            pin = next(iter(pins))
            if len(got.get(where.get(pin), ())) > 1:
                problem(f"{pin} must be open but is on {where[pin]}")
            continue
        best = max((h for h in homes if h), key=lambda h: homes[h], default=None)
        found = got.get(best, set())
        if found != pins:
            problem(f"net {name} (EasyEDA: {best}): missing {sorted(pins - found)}, extra {sorted(found - pins)}")
        elif best != name:
            print(f"rename  {name} -> {best}")
    known = {p for pins in want.values() for p in pins}
    stray = sorted(p for pins in got.values() if len(pins) > 1 for p in pins if p not in known)
    if stray:
        problem(f"connected pins unknown to KiCad: {stray}")
    print(f"{len(parts)} parts, {len(want)} nets, {len(known)} pins checked, {bad} differences")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
