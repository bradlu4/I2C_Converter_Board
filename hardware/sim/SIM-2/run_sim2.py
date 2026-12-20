"""SIM-2 sweep runner: one I2C line through a PCA9306 equivalent circuit.

Runs sim2_translator.cir in KiCad's ngspice (via ../common/ngspice_shared.py) and writes:
  results/sim2_matrix.csv    voltage pairs x driving side x Rp x Cext (both sides equal)
  results/sim2_maxc.csv      largest Cext meeting the tr limit on both sides (bisection)
  results/fig_sim2_wave.png  example waveform, 1.2 V / 5.0 V, Fm, 2.2 kOhm, 50 pF
  results/fig_sim2_maxc.png  max Cext through the translator vs spec section 5.1
  results/sim2_allowed.csv   every pull-up pair (A, B) the S2-4 interlock allows: far-side VOL
                             and largest equal Cext per side (bisection), Sm and Fm

Usage:  python run_sim2.py [--ngspice "C:/Program Files/KiCad/10.0/bin"] [--reuse]
        --reuse  read the matrix CSV instead of re-running it (bisection and figures still run)
        --allowed-only  run only the interlock-allowed sweep (sim2_allowed.csv)
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from ngspice_shared import KICAD_BIN, NgSpice  # noqa: E402

OUT = HERE / "results"
TEMPLATE = (HERE / "sim2_translator.cir").read_text(encoding="utf-8")

TR_LIMIT = {"Sm": 1000e-9, "Fm": 300e-9}  # UM10204, 30 %..70 % VDD

# Capacitance already on each pin besides Cext (matches the netlist):
CBOARD = 5e-12          # AFE tap 3 pF (SIM-1, spec 3.2) + connector / traces 2 pF (assumed)
# r3: the spec table (sweep_allowed) also deducts the spec 6 allocation for the pull-up
# switch (off) + reserved TVS, <= 1 pF, so the board is 6 + 6.25 = 12.25 pF per side.
CBOARD_SPEC = 6e-12
CPIN = 6.25e-12         # PCA9306 Cio(off) 6 pF max + 0.25 pF overlap to EN

# Voltage pairs allowed by spec 3.1: A 1.2..3.3 V, B 1.8..5.0 V,
# VCCB >= VCCA + 0.6 V or VCCB == VCCA (switch mode).
VA_LIST = [1.2, 1.8, 2.5, 3.3]
VB_LIST = [1.8, 2.5, 3.3, 5.0]
PAIRS = [(a, b) for a in VA_LIST for b in VB_LIST if b >= a + 0.6 - 1e-9 or abs(b - a) < 1e-9]

RPS = [4.7e3, 2.2e3, 1.0e3]
CEXTS = [20e-12, 50e-12, 100e-12, 150e-12]

# Spec 5.1 table (single bus, tap already deducted): (mode, Rp) -> max Cext.
SPEC51 = {("Sm", 4.7e3): 247, ("Sm", 2.2e3): 533, ("Fm", 4.7e3): 72, ("Fm", 2.2e3): 157, ("Fm", 1.0e3): 351}
MAXC_PAIRS = [(1.2, 1.8), (1.2, 3.3), (1.2, 5.0), (1.8, 3.3), (3.3, 5.0), (1.8, 1.8), (3.3, 3.3)]


def interlock_ok(vcca: float, vccb: float, rpa: float, rpb: float) -> bool:
    """S2-4 firmware pull-up interlock (approved 2026-12-20, conservative form).

    A driver on either side sinks both sides' board pull-ups through the translator.
    I2C only guarantees VOL up to 3 mA (VDD > 2 V) or 2 mA (VDD <= 2 V), so the
    nominal sum VCCA/RpA + VCCB/RpB must stay within the lower guarantee.
    """
    limit = 2e-3 if min(vcca, vccb) <= 2.0 else 3e-3
    return vcca / rpa + vccb / rpb <= limit + 1e-9


def rdrv(vdd: float) -> float:
    """Driver on-resistance that just meets the I2C VOL spec at that VDD.

    VDD > 2 V: VOL 0.4 V at 3 mA -> 133 ohm. VDD <= 2 V: VOL 0.2*VDD at 2 mA.
    """
    return 0.4 / 3e-3 if vdd > 2.0 else 0.2 * vdd / 2e-3


def netlist(vcca, vccb, rpa, rpb, cexta, cextb, drv, strong=False, cboard=CBOARD) -> str:
    """Fill the template's .param lines and append the measurements.

    strong=True uses a 10 ohm driver so the bus starts the rising edge near 0 V;
    the timing bisection uses it so a high VOL cannot hide the 30 % crossing.
    """
    ra, rb = (10.0, 10.0) if strong else (rdrv(vcca), rdrv(vccb))
    tau = max(rpa, rpb) * (cexta + cextb + 2 * (cboard + CPIN))
    t1 = 1e-6
    t2 = t1 + 2e-6                                   # low phase: long enough for VOL to settle
    tstop = t2 + max(12 * tau, 3e-6)
    params = (f".param vcca={vcca} vccb={vccb} rpa={rpa} rpb={rpb} cexta={cexta} cextb={cextb} "
              f"cboard={cboard}\n.param drv={drv} rdrva={ra} rdrvb={rb} "
              f"t1={t1} t2={t2} tstop={tstop}")
    out = re.sub(r"^\.param vcca=.*\n\.param drv=.*$", params, TEMPLATE, count=1, flags=re.M)
    assert out != TEMPLATE, "template .param lines not found"

    near, far = ("a", "b") if drv == 0 else ("b", "a")
    vn, vf = (vcca, vccb) if drv == 0 else (vccb, vcca)
    meas = f"""
.meas tran en_v   FIND v(en) AT={t1 - 10e-9}
.meas tran va_hi  FIND v(a) AT={t1 - 10e-9}
.meas tran vb_hi  FIND v(b) AT={t1 - 10e-9}
.meas tran i_vcca FIND i(VA) AT={t1 - 10e-9}
.meas tran va_lo  FIND v(a) AT={t2 - 10e-9}
.meas tran vb_lo  FIND v(b) AT={t2 - 10e-9}
.meas tran v_drv  FIND v(d{near}) AT={t2 - 10e-9}
.meas tran tr_a TRIG v(a) VAL={0.3 * vcca} RISE=1 TD={t2} TARG v(a) VAL={0.7 * vcca} RISE=1 TD={t2}
.meas tran tr_b TRIG v(b) VAL={0.3 * vccb} RISE=1 TD={t2} TARG v(b) VAL={0.7 * vccb} RISE=1 TD={t2}
.meas tran tf_a TRIG v(a) VAL={0.7 * vcca} FALL=1 TD={t1} TARG v(a) VAL={0.3 * vcca} FALL=1 TD={t1}
.meas tran tf_b TRIG v(b) VAL={0.7 * vccb} FALL=1 TD={t1} TARG v(b) VAL={0.3 * vccb} FALL=1 TD={t1}
.meas tran tphl TRIG v({near}) VAL={0.5 * vn} FALL=1 TD={t1} TARG v({far}) VAL={0.5 * vf} FALL=1 TD={t1}
.meas tran tplh TRIG v({near}) VAL={0.5 * vn} RISE=1 TD={t2} TARG v({far}) VAL={0.5 * vf} RISE=1 TD={t2}
"""
    return out.replace(".end\n", meas + ".end\n")


def run_case(ng: NgSpice, vcca, vccb, rp, cext, drv, rpb=None, cextb=None, strong=False,
             cboard=CBOARD) -> dict:
    rpb = rp if rpb is None else rpb
    cextb = cext if cextb is None else cextb
    return ng.run(netlist(vcca, vccb, rp, rpb, cext, cextb, drv, strong, cboard))


def tr_iso(rp: float, cext: float) -> float:
    """Rise time of one side if it were not joined to the other (closed form)."""
    return 0.8473 * rp * (cext + CBOARD + CPIN)


def sweep_matrix(ng: NgSpice) -> list[dict]:
    rows = []
    for vcca, vccb in PAIRS:
        for drv in (0, 1):
            for rp in RPS:
                for cext in CEXTS:
                    m = run_case(ng, vcca, vccb, rp, cext, drv)
                    g = lambda k: m.get(k, math.nan)  # NaN: the edge never crossed a threshold
                    vn = vcca if drv == 0 else vccb
                    vol_near = m["va_lo"] if drv == 0 else m["vb_lo"]
                    vol_far = m["vb_lo"] if drv == 0 else m["va_lo"]
                    vf = vccb if drv == 0 else vcca
                    i_sink = m["v_drv"] / rdrv(vn)
                    rows.append({
                        "vcca_V": vcca, "vccb_V": vccb, "mode": "switch" if vcca == vccb else "translate",
                        "drive_side": "A" if drv == 0 else "B", "rp_ohm": rp, "cext_pF": cext * 1e12,
                        "en_V": m["en_v"], "va_high_V": m["va_hi"], "vb_high_V": m["vb_hi"],
                        "vcca_sink_uA": m["i_vcca"] * 1e6,
                        "vol_near_V": vol_near, "vol_far_V": vol_far, "vil_far_V": 0.3 * vf,
                        "far_low_ok": vol_far < 0.3 * vf, "i_sink_mA": i_sink * 1e3,
                        "tr_a_ns": g("tr_a") * 1e9, "tr_b_ns": g("tr_b") * 1e9,
                        "tr_iso_ns": tr_iso(rp, cext) * 1e9,
                        "tf_a_ns": g("tf_a") * 1e9, "tf_b_ns": g("tf_b") * 1e9,
                        "tphl_ns": g("tphl") * 1e9, "tplh_ns": g("tplh") * 1e9,
                    })
    write_csv(OUT / "sim2_matrix.csv", rows)
    return rows


def bisect(f, lo: float, hi: float, tol: float) -> float:
    """Root of a monotonic f on [lo, hi]; f(lo) and f(hi) must differ in sign."""
    flo = f(lo)
    assert (flo > 0) != (f(hi) > 0), "root not bracketed"
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if (f(mid) > 0) == (flo > 0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def sweep_maxc(ng: NgSpice) -> list[dict]:
    """Largest Cext for which BOTH sides meet the tr limit.

    Three layouts: equal Cext on both sides; Cext on A with B fixed at 20 pF;
    Cext on B with A fixed at 20 pF. The rising edge does not depend on which
    side drove the bus low, so side A drives in every case. Results are floor()ed
    for use in the spec.
    """
    rows = []
    for (mode, rp), spec in SPEC51.items():
        lim = TR_LIMIT[mode]
        for vcca, vccb in PAIRS:
            for layout in ("equal", "A_large", "B_large"):
                # Equal layout (the worst case under a per-side limit) for every pair;
                # asymmetric layouts only for Fm and a representative subset of pairs.
                if layout != "equal" and (mode == "Sm" or (vcca, vccb) not in MAXC_PAIRS):
                    continue

                def worst_tr(c):
                    ca = c if layout in ("equal", "A_large") else 20e-12
                    cb = c if layout in ("equal", "B_large") else 20e-12
                    m = run_case(ng, vcca, vccb, rp, ca, 0, rpb=rp, cextb=cb, strong=True)
                    return max(m["tr_a"], m["tr_b"]) - lim

                hi = 1.3 * spec * 1e-12
                while worst_tr(hi) <= 0 and hi < 2000e-12:   # still passes: widen the bracket
                    hi *= 2
                if worst_tr(hi) <= 0:
                    c = math.inf    # the large side never limits (the small side's pull-up dominates)
                else:
                    c = bisect(worst_tr, 1e-12, hi, 0.05e-12) * 1e12
                rows.append({"mode": mode, "rp_ohm": rp, "vcca_V": vcca, "vccb_V": vccb, "layout": layout,
                             "cmax_pF": c, "cmax_spec_pF": math.floor(c) if c < math.inf else "inf", "spec51_pF": spec,
                             "ratio_to_spec51": c / spec})
                print(f"  {mode} {rp/1e3:.1f}k {vcca}/{vccb} {layout:7s}: {c:7.2f} pF (spec 5.1: {spec})")
    write_csv(OUT / "sim2_maxc.csv", rows, fmt="{:.3f}")

    print("\n== Per-side limit for the spec (equal layout, worst pair, floor) ==")
    board = CBOARD + CPIN
    total_cap = (400e-12 - 2 * board) / 2 * 1e12   # sum of both sides incl. board <= 400 pF
    for (mode, rp), spec in SPEC51.items():
        eq = [r for r in rows if r["mode"] == mode and r["rp_ohm"] == rp and r["layout"] == "equal"]
        w = min(eq, key=lambda r: r["cmax_pF"])
        final = min(math.floor(w["cmax_pF"]), math.floor(total_cap))
        print(f"  {mode} {rp/1e3:.1f}k: worst {w['vcca_V']}/{w['vccb_V']} {w['cmax_pF']:.2f} pF; "
              f"400 pF rule {total_cap:.2f} pF -> spec {final} pF (single-bus 5.1: {spec})")
    return rows


def sweep_allowed(ng: NgSpice) -> list[dict]:
    """For every (RpA, RpB) the interlock allows: far-side VOL and max equal Cext.

    VOL uses the just-compliant driver with 20 pF per side, each side driving in turn.
    Max Cext uses the equal layout (worst case under a per-side limit, SIM-2 section 4.4)
    and the strong driver, like sweep_maxc. Values are floor()ed for the spec.
    Board capacitance is CBOARD_SPEC + CPIN = 12.25 pF per side (r3).
    """
    rows = []
    for vcca, vccb in PAIRS:
        for rpa in RPS:
            for rpb in RPS:
                if not interlock_ok(vcca, vccb, rpa, rpb):
                    continue
                vol_ok = True
                for drv in (0, 1):
                    m = run_case(ng, vcca, vccb, rpa, 20e-12, drv, rpb=rpb, cextb=20e-12,
                                 cboard=CBOARD_SPEC)
                    far, vf = (m["vb_lo"], vccb) if drv == 0 else (m["va_lo"], vcca)
                    vol_ok &= far < 0.3 * vf
                row = {"vcca_V": vcca, "vccb_V": vccb, "rpa_ohm": rpa, "rpb_ohm": rpb,
                       "sink_nom_mA": (vcca / rpa + vccb / rpb) * 1e3, "far_low_ok": vol_ok}
                for mode, lim in TR_LIMIT.items():
                    def worst_tr(c):
                        m = run_case(ng, vcca, vccb, rpa, c, 0, rpb=rpb, cextb=c, strong=True,
                                     cboard=CBOARD_SPEC)
                        return max(m["tr_a"], m["tr_b"]) - lim
                    hi = 100e-12
                    while worst_tr(hi) <= 0 and hi < 2000e-12:
                        hi *= 2
                    c = math.inf if worst_tr(hi) <= 0 else bisect(worst_tr, 1e-12, hi, 0.05e-12) * 1e12
                    row[f"{mode}_cmax_pF"] = c
                    row[f"{mode}_cmax_spec_pF"] = math.floor(c) if c < math.inf else "inf"
                rows.append(row)
                print(f"  {vcca}/{vccb} Rp A {rpa/1e3:.1f}k B {rpb/1e3:.1f}k: sink {row['sink_nom_mA']:.2f} mA, "
                      f"VOL ok {vol_ok}, Sm {row['Sm_cmax_pF']:.2f} pF, Fm {row['Fm_cmax_pF']:.2f} pF")
    write_csv(OUT / "sim2_allowed.csv", rows, fmt="{:.3f}")
    return rows


def write_csv(path: Path, rows: list[dict], fmt: str = "{:.4g}") -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (fmt.format(v) if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote {path.relative_to(HERE)} ({len(rows)} rows)")


def read_csv(path: Path) -> list[dict]:
    def conv(v):
        if v in ("True", "False"):
            return v == "True"
        try:
            return float(v)
        except ValueError:
            return v
    with path.open(encoding="utf-8") as fh:
        return [{k: conv(v) for k, v in r.items()} for r in csv.DictReader(fh)]


def report(rows: list[dict]) -> None:
    """Print the matrix numbers the SIM-2 report quotes."""
    print("\n== DC: EN level and VCCA sink current (bias current from VREF2) ==")
    for vcca, vccb in PAIRS:
        r = next(x for x in rows if x["vcca_V"] == vcca and x["vccb_V"] == vccb)
        print(f"  {vcca}/{vccb}: EN {r['en_V']:.3f} V, A high {r['va_high_V']:.3f} V, "
              f"B high {r['vb_high_V']:.3f} V, VCCA must sink {r['vcca_sink_uA']:.2f} uA")

    print("\n== Far-side VOL vs VIL (0.3 VDD), worst over Cext ==")
    fails = [r for r in rows if not r["far_low_ok"]]
    for r in sorted(fails, key=lambda r: (r["vcca_V"], r["vccb_V"], r["drive_side"], -r["rp_ohm"])):
        if r["cext_pF"] == CEXTS[0] * 1e12:
            print(f"  FAIL {r['vcca_V']}/{r['vccb_V']} drive {r['drive_side']} Rp {r['rp_ohm']:.0f}: "
                  f"far VOL {r['vol_far_V']:.3f} V > VIL {r['vil_far_V']:.3f} V, sink {r['i_sink_mA']:.2f} mA")
    print(f"  {len(fails)} of {len(rows)} cases fail")

    print("\n== Sink current through the driver (both sides' pull-ups) > 3 mA ==")
    seen = set()
    for r in rows:
        key = (r["vcca_V"], r["vccb_V"], r["rp_ohm"])
        if r["i_sink_mA"] > 3.0 and key not in seen:
            seen.add(key)
            print(f"  {key[0]}/{key[1]} Rp {key[2]:.0f}: {r['i_sink_mA']:.2f} mA")

    print("\n== tr relative to the isolated single-side estimate (A drives) ==")
    ok = lambda v: v == v  # drop NaN (edge never crossed a threshold)
    sel = [r for r in rows if r["drive_side"] == "A"]
    ra = [r["tr_a_ns"] / r["tr_iso_ns"] for r in sel if ok(r["tr_a_ns"])]
    rb = [r["tr_b_ns"] / r["tr_iso_ns"] for r in sel if ok(r["tr_b_ns"])]
    print(f"  side A: {min(ra):.2f} .. {max(ra):.2f}   side B: {min(rb):.2f} .. {max(rb):.2f}")

    print("\n== Propagation delay (ns), max over all cases ==")
    for side in ("A", "B"):
        s = [r for r in rows if r["drive_side"] == side]
        hl = [r["tphl_ns"] for r in s if r["tphl_ns"] == r["tphl_ns"]]
        lh = [r["tplh_ns"] for r in s if r["tplh_ns"] == r["tplh_ns"]]
        print(f"  {side} drives: tPHL max {max(hl):.1f} ({len(s) - len(hl)} cases far side never below 50 %), "
              f"tPLH range {min(lh):.1f} .. {max(lh):.1f}")


def plot(ng: NgSpice, maxc: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    blue, orange, aqua = "#257de0", "#f47230", "#00b894"

    # Fig 1: waveform at the worst pair 3.3 V / 5.0 V, 2.2 kOhm, 50 pF per side, A drives.
    vcca, vccb, rp, c = 3.3, 5.0, 2.2e3, 50e-12
    ng.run(netlist(vcca, vccb, rp, rp, c, c, 0), keep=True)
    f = OUT / "_wave.txt"
    ng.cmd(f"wrdata {f.as_posix()} v(a) v(b) v(en)")
    ng.remove()
    d = np.loadtxt(f)
    f.unlink()
    t = (d[:, 0] - 3e-6) * 1e9           # time from release (t2)
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    ax.plot(t, d[:, 3], color=blue, lw=2, label=f"B 側（{vccb} V）")
    ax.plot(t, d[:, 1], color=orange, lw=2, label=f"A 側（{vcca} V）")
    ax.plot(t, d[:, 5], color="#9c9c9c", lw=1.2, ls="--", label="EN（VCCA + Vth）")
    iso = 0.8473 * rp * (c + CBOARD + CPIN)
    tt = np.linspace(0, 600, 300)
    v0 = d[np.searchsorted(t, 0), 3]      # B-side low level at release
    ax.plot(tt, vccb - (vccb - v0) * np.exp(-tt * 1e-9 / (rp * (c + CBOARD + CPIN))),
            color=blue, lw=1, ls=":", label="B 側若單獨上拉（RC 公式）")
    ax.set_xlim(-30, 600)
    ax.set_xlabel("時間（ns，從放開匯流排起算）")
    ax.set_ylabel("電壓（V）")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    ax.set_title(f"SIM-2：{vcca} V／{vccb} V、上拉 2.2 kΩ、每側 50 pF（單側 RC 估計 tr {iso*1e9:.0f} ns）",
                 fontsize=10, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim2_wave.png")
    plt.close(fig)

    # Fig 2: Fm max Cext (equal layout) as a fraction of the spec 5.1 value.
    pairs = list(PAIRS)
    labels = [f"{a}／{b} V" for a, b in pairs]
    x = np.arange(len(pairs))
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=150)
    for k, (rpv, col) in enumerate(((4.7e3, aqua), (2.2e3, blue), (1.0e3, orange))):
        vals = [next(r["ratio_to_spec51"] for r in maxc if r["mode"] == "Fm" and r["rp_ohm"] == rpv
                     and r["vcca_V"] == a and r["vccb_V"] == b and r["layout"] == "equal") * 100
                for a, b in pairs]
        ax.bar(x + (k - 1) * 0.26, vals, width=0.24, color=col, label=f"上拉 {rpv/1e3:.1f} kΩ",
               edgecolor="white", linewidth=1)
    ax.axhline(100, color="#666666", lw=1, ls="--")
    ax.text(len(pairs) - 0.5, 102, "§5.1 表值", ha="right", va="bottom", color="#666666", fontsize=8)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_xlabel("VCCA／VCCB")
    ax.set_ylabel("每側可接電容 ÷ §5.1 表值（%）")
    ax.set_ylim(0, 125)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.legend(frameon=False, loc="upper left", fontsize=8, ncol=3)
    ax.set_title("SIM-2：Fm、兩側電容相等時，每側可接的最大電容（經轉換器）",
                 fontsize=10, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim2_maxc.png")
    plt.close(fig)
    print("wrote results/fig_sim2_wave.png, results/fig_sim2_maxc.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngspice", default=KICAD_BIN, help="folder holding ngspice.dll")
    ap.add_argument("--reuse", action="store_true", help="reuse the matrix CSV")
    ap.add_argument("--allowed-only", action="store_true", help="run only the interlock-allowed sweep")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ng = NgSpice(args.ngspice)

    if args.allowed_only:
        sweep_allowed(ng)
        return

    rows = read_csv(OUT / "sim2_matrix.csv") if args.reuse else sweep_matrix(ng)
    report(rows)
    print("\n== Max Cext (bisection) ==")
    maxc = sweep_maxc(ng)
    print("\n== Interlock-allowed pull-up pairs (S2-4) ==")
    sweep_allowed(ng)
    plot(ng, maxc)


if __name__ == "__main__":
    sys.exit(main())
