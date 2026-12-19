"""SIM-1 sweep runner: I2C line rise time with and without the AFE sampling tap.

Drives the ngspice shared library that ships with KiCad (no separate install)
through ctypes, runs sim1_bus_afe.cir over the sweep below, and writes:
  results/sim1_main.csv      Vcc x Rp x Cbus x R_iso (tap = 3 pF nominal)
  results/sim1_ctap.csv      tap capacitance sweep (budget question)
  results/fig_sim1_dtr.png   delta-tr vs bus capacitance, per tap capacitance
  results/fig_sim1_wave.png  example waveform, Fm / 2.2 kOhm / 50 pF

Usage:  python run_sim1.py [--ngspice "C:/Program Files/KiCad/10.0/bin"]
"""
from __future__ import annotations

import argparse
import csv
import ctypes as C
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
TEMPLATE = (HERE / "sim1_bus_afe.cir").read_text(encoding="utf-8")

# I2C rise-time limits (UM10204), 30 %..70 % of VDD.
TR_LIMIT = {"Sm": 1000e-9, "Fm": 300e-9}

# Nominal tap: 0.5 pF pad/stub on the bus side + 2.0 pF op-amp Cin + 0.5 pF PCB.
CPAD = 0.5e-12
CIN_NOM = 2.5e-12

VCCS = [1.2, 1.8, 3.3, 5.0]
RPS = [4.7e3, 2.2e3, 1.0e3]
CBUSES = [10e-12, 20e-12, 30e-12, 50e-12, 100e-12, 200e-12, 400e-12]
RISOS = [0.0, 100.0, 470.0, 1000.0]
CTAPS = [1e-12, 2e-12, 3e-12, 4e-12, 5e-12, 7.5e-12, 10e-12]


class NgSpice:
    """Minimal ctypes wrapper around ngspice.dll (shared-library API)."""

    _PRINT = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
    _EXIT = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)

    def __init__(self, bindir: str):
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

    def run(self, netlist: str) -> dict[str, float]:
        """Load a netlist, run it, return the .meas results (NaN if a measure failed)."""
        self.lines.clear()
        rows = [ln for ln in netlist.splitlines() if ln.strip()]
        arr = (C.c_char_p * (len(rows) + 1))(*[r.encode() for r in rows], None)
        self.lib.ngSpice_Circ(arr)
        self.cmd("run")
        meas: dict[str, float] = {}
        for ln in self.lines:
            m = re.match(r"stdout\s+(\w+)\s*=\s*([-+0-9.eE]+)", ln)
            if m:
                meas[m.group(1)] = float(m.group(2))
        errors = [ln for ln in self.lines if "error" in ln.lower()]
        if errors:
            raise RuntimeError("ngspice error:\n" + "\n".join(errors))
        return meas

    def remove(self) -> None:
        self.cmd("remcirc")


def netlist(vcc, rp, cbus, riso, cpad, cin, tap) -> str:
    """Fill the template's .param line for one sweep point."""
    tau = rp * (cbus + cpad + cin)
    trel = 1e-6
    tass = trel + max(10 * tau, 2e-6)  # let the edge settle fully before re-asserting
    params = (f".param vcc={vcc} rp={rp} cbus={cbus} riso={riso} cpad={cpad} cin={cin} "
              f"rbias=10Meg tap={tap}\n.param ron=100 trel={trel} tass={tass} tstop={tass + 1e-6}")
    out = re.sub(r"^\.param vcc=.*\n\.param ron=.*$", params, TEMPLATE, count=1, flags=re.M)
    assert out != TEMPLATE, "template .param lines not found"
    return out


def simulate(ng: NgSpice, **kw) -> dict[str, float]:
    try:
        return ng.run(netlist(**kw))
    finally:
        ng.remove()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngspice", default=r"C:\Program Files\KiCad\10.0\bin", help="folder holding ngspice.dll")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ng = NgSpice(args.ngspice)

    # Sanity check against the closed form tr = ln(7/3) * R * C = 0.8473 RC.
    m = simulate(ng, vcc=3.3, rp=2.2e3, cbus=100e-12, riso=0, cpad=CPAD, cin=CIN_NOM, tap=0)
    expect = 0.8473 * 2.2e3 * 100e-12
    print(f"sanity: tr={m['tr']*1e9:.2f} ns, closed form {expect*1e9:.2f} ns")
    assert abs(m["tr"] / expect - 1) < 0.01

    # ---- Sweep A: Vcc x Rp x Cbus x R_iso, nominal 3 pF tap ------------------
    rows = []
    for vcc in VCCS:
        for rp in RPS:
            for cbus in CBUSES:
                base = simulate(ng, vcc=vcc, rp=rp, cbus=cbus, riso=0, cpad=CPAD, cin=CIN_NOM, tap=0)
                for riso in RISOS:
                    m = simulate(ng, vcc=vcc, rp=rp, cbus=cbus, riso=riso, cpad=CPAD, cin=CIN_NOM, tap=1)
                    dtr = m["tr"] / base["tr"] - 1
                    rows.append({
                        "vcc_V": vcc, "rp_ohm": rp, "cbus_pF": cbus * 1e12, "riso_ohm": riso,
                        "ctap_pF": (CPAD + CIN_NOM) * 1e12,
                        "tr_base_ns": base["tr"] * 1e9, "tr_ns": m["tr"] * 1e9, "dtr_pct": dtr * 100,
                        "tf_base_ns": base["tf"] * 1e9, "tf_ns": m["tf"] * 1e9,
                        "tr_amp_ns": m["tr_amp"] * 1e9,
                        "skew_amp_ns": (m["t50_amp"] - m["t50_bus"]) * 1e9,
                        "vhigh_drop_mV": (base["vhigh"] - m["vhigh"]) * 1e3,
                        "sm_ok": m["tr"] <= TR_LIMIT["Sm"], "fm_ok": m["tr"] <= TR_LIMIT["Fm"],
                        "base_sm_ok": base["tr"] <= TR_LIMIT["Sm"], "base_fm_ok": base["tr"] <= TR_LIMIT["Fm"],
                    })
    write_csv(OUT / "sim1_main.csv", rows)

    # ---- Sweep B: tap capacitance budget (3.3 V, R_iso 1 kOhm) ---------------
    crows = []
    for rp in RPS:
        for cbus in CBUSES:
            base = simulate(ng, vcc=3.3, rp=rp, cbus=cbus, riso=0, cpad=CPAD, cin=CIN_NOM, tap=0)
            for ctap in CTAPS:
                m = simulate(ng, vcc=3.3, rp=rp, cbus=cbus, riso=1000, cpad=CPAD, cin=ctap - CPAD, tap=1)
                crows.append({"rp_ohm": rp, "cbus_pF": cbus * 1e12, "ctap_pF": ctap * 1e12,
                              "tr_base_ns": base["tr"] * 1e9, "tr_ns": m["tr"] * 1e9,
                              "dtr_pct": (m["tr"] / base["tr"] - 1) * 100})
    write_csv(OUT / "sim1_ctap.csv", crows)

    # ---- Example waveform: Fm, 3.3 V, 2.2 kOhm, 50 pF, R_iso 1 kOhm ----------
    waves = {}
    for tag, tap in (("base", 0), ("afe", 1)):
        ng.run(netlist(vcc=3.3, rp=2.2e3, cbus=50e-12, riso=1000, cpad=CPAD, cin=CIN_NOM, tap=tap))
        f = OUT / f"_wave_{tag}.txt"
        ng.cmd(f"wrdata {f.as_posix()} v(bus) v(amp)")
        ng.remove()
        waves[tag] = f

    report(rows, crows)
    plot(crows, waves)
    for f in waves.values():
        f.unlink(missing_ok=True)


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote {path.relative_to(HERE)} ({len(rows)} rows)")


def report(rows, crows) -> None:
    """Print the numbers the SIM-1 report quotes."""
    print("\n== R_iso effect (3.3 V): max |dtr(R_iso) - dtr(0)| over all Rp, Cbus ==")
    ref = {(r["rp_ohm"], r["cbus_pF"]): r["dtr_pct"] for r in rows if r["vcc_V"] == 3.3 and r["riso_ohm"] == 0}
    for riso in RISOS[1:]:
        d = max(abs(r["dtr_pct"] - ref[(r["rp_ohm"], r["cbus_pF"])])
                for r in rows if r["vcc_V"] == 3.3 and r["riso_ohm"] == riso)
        print(f"  R_iso={riso:6.0f}: {d:.3f} percentage points")

    print("\n== Vcc effect: spread of dtr across Vcc at R_iso=1k ==")
    spread = 0.0
    for rp in RPS:
        for cb in CBUSES:
            v = [r["dtr_pct"] for r in rows if r["riso_ohm"] == 1000 and r["rp_ohm"] == rp and r["cbus_pF"] == cb * 1e12]
            spread = max(spread, max(v) - min(v))
    print(f"  max spread {spread:.3f} percentage points")

    print("\n== dtr % (3.3 V, R_iso 1k, tap 3 pF) ==")
    print("  Cbus pF " + "".join(f"{rp/1e3:>9.1f}k" for rp in RPS))
    for cb in CBUSES:
        cells = []
        for rp in RPS:
            r = next(r for r in rows if r["vcc_V"] == 3.3 and r["riso_ohm"] == 1000
                     and r["rp_ohm"] == rp and r["cbus_pF"] == cb * 1e12)
            flag = "" if r["sm_ok"] else "!"
            cells.append(f"{r['dtr_pct']:8.2f}{flag:1}")
        print(f"  {cb*1e12:7.0f} " + " ".join(cells))

    print("\n== Limit crossings caused by the tap (base passes, with tap fails) ==")
    hits = [r for r in rows if (r["base_fm_ok"] and not r["fm_ok"]) or (r["base_sm_ok"] and not r["sm_ok"])]
    for r in hits:
        print(f"  {r['vcc_V']} V {r['rp_ohm']:.0f} ohm {r['cbus_pF']:.0f} pF Riso {r['riso_ohm']:.0f}: "
              f"{r['tr_base_ns']:.1f} -> {r['tr_ns']:.1f} ns")
    if not hits:
        print("  none")

    print("\n== Fidelity at the op-amp input (R_iso 1k, 3.3 V) ==")
    sel = [r for r in rows if r["vcc_V"] == 3.3 and r["riso_ohm"] == 1000]
    print(f"  skew bus->amp 50 %: max {max(r['skew_amp_ns'] for r in sel):.2f} ns")
    print(f"  tr_amp/tr - 1    : max {max(r['tr_amp_ns']/r['tr_ns']-1 for r in sel)*100:.2f} %")
    print(f"  VOH drop (10 Mohm bias): max {max(r['vhigh_drop_mV'] for r in rows):.2f} mV")
    print(f"  tf change: max {max(abs(r['tf_ns']/r['tf_base_ns']-1) for r in rows)*100:.2f} %")

    print("\n== Smallest Cbus with dtr < 10 %, per tap capacitance (Rp 2.2k) ==")
    for ct in CTAPS:
        ok = [r["cbus_pF"] for r in crows if r["rp_ohm"] == 2.2e3 and r["ctap_pF"] == ct * 1e12 and r["dtr_pct"] < 10]
        print(f"  Ctap {ct*1e12:4.1f} pF -> Cbus >= {min(ok):.0f} pF" if ok else f"  Ctap {ct*1e12:4.1f} pF -> none")


def plot(crows, waves) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    blue, orange, aqua = "#257de0", "#f47230", "#00b894"

    # Fig 1: dtr vs Cbus for three tap capacitances (Rp 2.2k; Rp does not matter).
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    for ct, col, mk in ((2, aqua, "o"), (3, blue, "s"), (5, orange, "D")):
        pts = sorted((r["cbus_pF"], r["dtr_pct"]) for r in crows if r["rp_ohm"] == 2.2e3 and r["ctap_pF"] == ct)
        x, y = zip(*pts)
        ax.plot(x, y, color=col, lw=2, marker=mk, ms=6, mec="white", mew=1.2, label=f"取樣點 {ct} pF")
        ax.annotate(f"{ct} pF", (x[0], y[0]), xytext=(-8, 0), textcoords="offset points",
                    ha="right", va="center", color="#191919")
    ax.axhline(10, color="#666666", lw=1, ls="--")
    ax.text(400, 10.6, "原通過條件 10%", ha="right", color="#666666")
    ax.set_xscale("log")
    ax.set_xticks([10, 20, 30, 50, 100, 200, 400], ["10", "20", "30", "50", "100", "200", "400"])
    ax.set_xlabel("匯流排電容 Cbus（pF，不含取樣點）")
    ax.set_ylabel("tr 增加（%）")
    ax.set_xlim(7, 450)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("SIM-1：加上取樣點後的 tr 增加（3.3 V、上拉 2.2 kΩ；各上拉、各電壓結果相同）",
                 fontsize=10, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim1_dtr.png")
    plt.close(fig)

    # Fig 2: waveform example.
    def load(f):
        d = np.loadtxt(f)
        return d[:, 0], d[:, 1], d[:, 3]

    tb, vb, _ = load(waves["base"])
    ta, va, vamp = load(waves["afe"])
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    t0 = 1e-6
    ax.plot((tb - t0) * 1e9, vb, color="#9c9c9c", lw=2, label="匯流排（無取樣點）")
    ax.plot((ta - t0) * 1e9, va, color=blue, lw=2, label="匯流排（有取樣點）")
    ax.plot((ta - t0) * 1e9, vamp, color=orange, lw=1.5, ls="--", label="運放輸入端")
    for frac in (0.3, 0.7):
        ax.axhline(3.3 * frac, color="#e6e6e6", lw=0.8, zorder=0)
        ax.text(395, 3.3 * frac + 0.04, f"{int(frac*100)}% VDD", ha="right", color="#666666", fontsize=8)
    ax.set_xlim(-20, 400)
    ax.set_xlabel("時間（ns，從放開匯流排起算）")
    ax.set_ylabel("電壓（V）")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("SIM-1：Fm、3.3 V、2.2 kΩ、Cbus 50 pF、R_iso 1 kΩ、取樣點 3 pF",
                 fontsize=10, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim1_wave.png")
    plt.close(fig)
    print("wrote results/fig_sim1_dtr.png, results/fig_sim1_wave.png")


if __name__ == "__main__":
    sys.exit(main())
