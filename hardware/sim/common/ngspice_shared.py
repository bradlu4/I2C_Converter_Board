"""Minimal ctypes wrapper around the ngspice shared library that ships with KiCad.

Used by SIM-2 onwards (SIM-1 keeps its own copy of the same code). No separate
ngspice install is needed: point it at KiCad's bin folder.
"""
from __future__ import annotations

import ctypes as C
import os
import re

KICAD_BIN = r"C:\Program Files\KiCad\10.0\bin"


class NgSpice:
    """Load ngspice.dll once, then run netlists given as text."""

    _PRINT = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
    _EXIT = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)

    def __init__(self, bindir: str = KICAD_BIN):
        os.add_dll_directory(bindir)
        self.lib = C.CDLL(os.path.join(bindir, "ngspice.dll"))
        self.lines: list[str] = []
        # Keep references to the callbacks so they are not garbage-collected.
        self._cb_print = self._PRINT(self._on_print)
        self._cb_stat = self._PRINT(lambda s, i, u: 0)
        self._cb_exit = self._EXIT(lambda *a: 0)
        self.lib.ngSpice_Init(self._cb_print, self._cb_stat, self._cb_exit, None, None, None, None)

    def _on_print(self, s, _id, _user):
        self.lines.append(s.decode(errors="replace"))
        return 0

    def cmd(self, text: str) -> None:
        self.lib.ngSpice_Command(text.encode())

    def run(self, netlist: str, keep: bool = False) -> dict[str, float]:
        """Load and run a netlist; return its .meas results.

        A measure that failed is absent from the dict. With keep=True the circuit
        stays loaded (e.g. to call wrdata); call remove() afterwards.
        """
        self.lines.clear()
        rows = [ln for ln in netlist.splitlines() if ln.strip()]
        arr = (C.c_char_p * (len(rows) + 1))(*[r.encode() for r in rows], None)
        self.lib.ngSpice_Circ(arr)
        self.cmd("run")
        meas: dict[str, float] = {}
        for ln in self.lines:
            m = re.match(r"stdout\s+(\w+)\s*=\s*([-+0-9.eE]+)", ln)
            if m:
                meas[m.group(1).lower()] = float(m.group(2))
        errors = [ln for ln in self.lines if re.search(r"\berror\b", ln, re.I)]
        if not keep:
            self.remove()
        if errors:
            raise RuntimeError("ngspice error:\n" + "\n".join(errors))
        return meas

    def remove(self) -> None:
        """Unload the circuit and free its result vectors.

        Without "destroy all" every run keeps its transient plot in memory, so a
        long sweep slows down and grows to gigabytes.
        """
        self.cmd("remcirc")
        self.cmd("destroy all")
