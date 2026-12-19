"""SIM-1 sweep runner: I2C line rise time with and without the AFE sampling tap.

Drives the ngspice shared library that ships with KiCad (no separate install)
through ctypes, runs sim1_bus_afe.cir over the sweep below, and writes:
  results/sim1_main.csv      Vcc x Rp x Cbus x R_iso (tap = 3 pF nominal)
  results/sim1_ctap.csv      tap capacitance sweep (budget question)
  results/fig_sim1_dtr.png   delta-tr vs bus capacitance, per tap capacitance
  results/fig_sim1_wave.png  example waveform, Fm / 2.2 kOhm / 50 pF
  results/sim1_limits.csv    max Cbus that meets the I2C tr limit, without/with tap (bisection)
  results/sim1_thresh.csv    smallest Cbus with dtr < 10 %, per tap capacitance (bisection)

The grid sweeps (A, B) say how dtr scales; the bisections (C, D) give the exact
boundaries, so no conclusion depends on where the grid points happen to fall.

Usage:  python run_sim1.py [--ngspice "C:/Program Files/KiCad/10.0/bin"] [--reuse]
        --reuse  read sweeps A/B from the existing CSVs and only run C/D and the figures
"""
from __future__ import annotations

import argparse
import csv
import math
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
        # "destroy all" frees the result vectors; without it a long sweep keeps
        # every transient plot in memory and slows down.
        self.cmd("remcirc")
        self.cmd("destroy all")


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
    ap.add_argument("--reuse", action="store_true", help="reuse sweep A/B CSVs, rerun only C/D and figures")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ng = NgSpice(args.ngspice)

    # Sanity check against the closed form tr = ln(7/3) * R * C = 0.8473 RC.
    m = simulate(ng, vcc=3.3, rp=2.2e3, cbus=100e-12, riso=0, cpad=CPAD, cin=CIN_NOM, tap=0)
    expect = 0.8473 * 2.2e3 * 100e-12
    print(f"sanity: tr={m['tr']*1e9:.2f} ns, closed form {expect*1e9:.2f} ns")
    assert abs(m["tr"] / expect - 1) < 0.01

    if args.reuse:
        rows, crows = read_csv(OUT / "sim1_main.csv"), read_csv(OUT / "sim1_ctap.csv")
    else:
        rows, crows = sweep_a(ng), sweep_b(ng)
    lim_rows = sweep_c(ng)
    thr_rows = sweep_d(ng)
    spots = spot_checks(ng)
    print("\n== Spot checks just below the tr limit (tap 3 pF) ==")
    for r in spots:
        print(f"  {r['mode']} {r['rp_ohm']/1e3:.1f}k {r['cbus_pF']:.0f} pF: {r['tr_base_ns']:.1f} -> "
              f"{r['tr_tap_ns']:.1f} ns  ({'pass' if r['base_ok'] else 'FAIL'} -> {'pass' if r['tap_ok'] else 'FAIL'})")

    # ---- Example waveform: Fm, 3.3 V, 2.2 kOhm, 50 pF, R_iso 1 kOhm ----------
    waves = {}
    for tag, tap in (("base", 0), ("afe", 1)):
        ng.run(netlist(vcc=3.3, rp=2.2e3, cbus=50e-12, riso=1000, cpad=CPAD, cin=CIN_NOM, tap=tap))
        f = OUT / f"_wave_{tag}.txt"
        ng.cmd(f"wrdata {f.as_posix()} v(bus) v(amp)")
        ng.remove()
        waves[tag] = f

    report(rows, crows, lim_rows, thr_rows)
    plot(crows, waves, thr_rows)
    for f in waves.values():
        f.unlink(missing_ok=True)


def sweep_a(ng: NgSpice) -> list[dict]:
    """Grid: Vcc x Rp x Cbus x R_iso with the nominal 3 pF tap."""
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
    return rows


def sweep_b(ng: NgSpice) -> list[dict]:
    """Grid: tap capacitance x Rp x Cbus (3.3 V, R_iso 1 kOhm)."""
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
    return crows


def tr_of(ng: NgSpice, rp: float, cbus: float, ctap: float, tap: int) -> float:
    """Rise time (s) of one line at 3.3 V; tr is independent of VCC (sweep A)."""
    return simulate(ng, vcc=3.3, rp=rp, cbus=cbus, riso=1000, cpad=CPAD, cin=ctap - CPAD, tap=tap)["tr"]


def bisect(f, lo: float, hi: float, tol: float) -> float:
    """Root of a monotonic f on [lo, hi] (f(lo) and f(hi) must differ in sign)."""
    flo = f(lo)
    assert (flo > 0) != (f(hi) > 0), "root not bracketed"
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# Pull-up / mode pairs listed in spec section 5.1 (1 kOhm is not used for Sm).
LIMIT_CASES = [("Sm", 4.7e3), ("Sm", 2.2e3), ("Fm", 4.7e3), ("Fm", 2.2e3), ("Fm", 1.0e3)]


def sweep_c(ng: NgSpice) -> list[dict]:
    """Bisection: largest Cbus that still meets the tr limit, without a tap and with a
    3 pF (design target) and 5 pF (upper limit) tap.

    The *_spec_pF columns are floor()ed: a spec maximum must never be rounded up,
    or a bus at the printed value would already exceed the tr limit.
    """
    rows = []
    for mode, rp in LIMIT_CASES:
        lim = TR_LIMIT[mode]
        guess = lim / (0.8473 * rp)

        def cmax(ctap, tap):
            return bisect(lambda c: tr_of(ng, rp, c, ctap, tap) - lim, 0.8 * guess, 1.2 * guess, 0.01e-12) * 1e12

        base, t3, t5 = cmax(CPAD + CIN_NOM, 0), cmax(3e-12, 1), cmax(5e-12, 1)
        rows.append({"mode": mode, "rp_ohm": rp,
                     "cmax_base_pF": base, "cmax_tap3_pF": t3, "cmax_tap5_pF": t5,
                     "base_spec_pF": math.floor(base), "tap3_spec_pF": math.floor(t3),
                     "tap5_spec_pF": math.floor(t5)})
    # Fixed 3 decimals, not 4 significant digits: %.4g would round 247.96 up to 248.
    write_csv(OUT / "sim1_limits.csv", rows, fmt="{:.3f}")
    return rows


# Spot checks just below the limits: buses that pass without the tap.
SPOT_CHECKS = [("Fm", 4.7e3, 73e-12), ("Fm", 4.7e3, 75e-12), ("Fm", 2.2e3, 158e-12),
               ("Fm", 1.0e3, 354e-12), ("Sm", 4.7e3, 248e-12)]


def spot_checks(ng: NgSpice) -> list[dict]:
    ctap = CPAD + CIN_NOM
    out = []
    for mode, rp, cbus in SPOT_CHECKS:
        b, t = tr_of(ng, rp, cbus, ctap, 0), tr_of(ng, rp, cbus, ctap, 1)
        out.append({"mode": mode, "rp_ohm": rp, "cbus_pF": cbus * 1e12, "tr_base_ns": b * 1e9,
                    "tr_tap_ns": t * 1e9, "base_ok": b <= TR_LIMIT[mode], "tap_ok": t <= TR_LIMIT[mode]})
    return out


def sweep_d(ng: NgSpice) -> list[dict]:
    """Bisection: smallest Cbus whose dtr is below 10 %, per tap capacitance and pull-up."""
    def dtr(rp, cbus, ctap):
        return tr_of(ng, rp, cbus, ctap, 1) / tr_of(ng, rp, cbus, ctap, 0) - 1

    rows = []
    for ctap in CTAPS:
        for rp in RPS:
            c = bisect(lambda cb: dtr(rp, cb, ctap) - 0.10, 3 * ctap, 20 * ctap, 0.05e-12)
            rows.append({"ctap_pF": ctap * 1e12, "rp_ohm": rp, "cbus_min_pF": c * 1e12})
    write_csv(OUT / "sim1_thresh.csv", rows)
    return rows


def read_csv(path: Path) -> list[dict]:
    """Load a CSV written by write_csv back into floats and bools."""
    def conv(v):
        if v in ("True", "False"):
            return v == "True"
        try:
            return float(v)
        except ValueError:
            return v
    with path.open(encoding="utf-8") as fh:
        return [{k: conv(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def write_csv(path: Path, rows: list[dict], fmt: str = "{:.4g}") -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (fmt.format(v) if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote {path.relative_to(HERE)} ({len(rows)} rows)")


def report(rows, crows, lim_rows, thr_rows) -> None:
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

    print("\n== Max Cbus meeting the tr limit (bisection; spec value = floor) ==")
    for r in lim_rows:
        print(f"  {r['mode']} {r['rp_ohm']/1e3:.1f}k: no tap {r['cmax_base_pF']:.3f} ({r['base_spec_pF']}), "
              f"3 pF {r['cmax_tap3_pF']:.3f} ({r['tap3_spec_pF']}), 5 pF {r['cmax_tap5_pF']:.3f} ({r['tap5_spec_pF']})")

    print("\n== Fidelity at the op-amp input (R_iso 1k, 3.3 V) ==")
    sel = [r for r in rows if r["vcc_V"] == 3.3 and r["riso_ohm"] == 1000]
    print(f"  skew bus->amp 50 %: max {max(r['skew_amp_ns'] for r in sel):.2f} ns")
    print(f"  tr_amp/tr - 1    : max {max(r['tr_amp_ns']/r['tr_ns']-1 for r in sel)*100:.2f} %")
    print(f"  VOH drop (10 Mohm bias): max {max(r['vhigh_drop_mV'] for r in rows):.2f} mV")
    print(f"  tf change: max {max(abs(r['tf_ns']/r['tf_base_ns']-1) for r in rows)*100:.2f} %")

    print("\n== Smallest Cbus with dtr < 10 % (bisection) ==")
    print("  Ctap pF " + "".join(f"{rp/1e3:>8.1f}k" for rp in RPS))
    for ct in CTAPS:
        cells = [next(r["cbus_min_pF"] for r in thr_rows if r["ctap_pF"] == ct * 1e12 and r["rp_ohm"] == rp)
                 for rp in RPS]
        print(f"  {ct*1e12:7.1f} " + "".join(f"{c:9.1f}" for c in cells))


def plot(crows, waves, thr_rows) -> None:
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
        # Exact 10 % crossing from the bisection (sweep D), not the nearest grid point.
        cx = next(r["cbus_min_pF"] for r in thr_rows if r["rp_ohm"] == 2.2e3 and r["ctap_pF"] == ct)
        ax.plot([cx], [10], marker="|", ms=14, mew=2, color=col)
        # 5 pF label goes above-right so it does not sit on the 2 pF marker at 50 pF.
        off, ha, va = ((6, 4), "left", "bottom") if ct == 5 else ((0, -16), "center", "top")
        ax.annotate(f"{cx:.0f} pF", (cx, 10), xytext=off, textcoords="offset points",
                    ha=ha, va=va, color="#191919", fontsize=8)
    ax.axhline(10, color="#666666", lw=1, ls="--")
    ax.text(400, 10.6, "原通過條件 10%", ha="right", color="#666666")
    ax.set_xscale("log")
    ax.set_xticks([10, 20, 30, 50, 100, 200, 400], ["10", "20", "30", "50", "100", "200", "400"])
    ax.set_xlabel("匯流排電容 Cbus（pF，不含取樣點）")
    ax.set_ylabel("tr 增加（%）")
    ax.set_xlim(7, 450)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("SIM-1：加上取樣點後的 tr 增加（上拉 2.2 kΩ，與 VCC 無關）",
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
