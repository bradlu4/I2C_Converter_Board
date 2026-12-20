"""SIM-3 phase A: compensated input attenuator (ADR-003) + generic op-amp buffer.

Question: how much does a compensation mismatch of the attenuator (C1*R1 != C2*R2)
move the comparator 30 % / 70 % crossings, the measured tr / tf, and the ADC levels,
for realistic I2C traffic? Phase A uses a generic single-pole op-amp (GBW, slew rate,
output resistance); vendor models come in phase B.

Circuit (sim3a_example.cir is written by this script):
  bus (ideal source: exponential edges to VCC / 0)
   -- R1 || C1 -- node -- R2 || C2tot -- GND        (C2tot = C2 + op-amp Cin + trace)
  node -> unity-gain buffer -> out (2 comparators, 4 pF) -> 100 ohm -> 330 pF (ADC RC)
Comparator thresholds are k*0.3*VCC and k*0.7*VCC with the DC ratio k = R2/(R1+R2)
(spec 5.2: thresholds come from a 0.1 % divider of VCCx), so a mismatch between the
high-frequency ratio C1/(C1+C2tot) and k shows up as a timing / level error.

Mismatch m = (R1*C1)/(R2*C2tot) - 1  (m > 0: overshoot, high-frequency gain too high).

Writes:
  results/sim3a_timing.csv   m x tr x duty: tr / tf error, crossing delays, level errors
  results/sim3a_ac.csv       bandwidth vs GBW, C1, m
  results/sim3a_tol.csv      component tolerances -> worst-case m and tap capacitance
  results/fig_sim3a_tr.png   tr error vs m (worst case over traffic) against the budget

Usage:  python -u run_sim3a.py [--ngspice "C:/Program Files/KiCad/10.0/bin"]
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from ngspice_shared import KICAD_BIN, NgSpice  # noqa: E402

OUT = HERE / "results"

VCC = 3.3                  # error results are relative to VCC; the ratio scales linearly
R1 = R2 = 5.1e6            # ADR-003 provisional values
K = R2 / (R1 + R2)         # DC ratio 0.5
C1_NOM = 4e-12             # timing sweep; C1 mostly sets the tail time constant
M_LIST = [-0.20, -0.10, -0.05, -0.04, -0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.10, 0.20]
TR_LIST = [50e-9, 100e-9, 300e-9, 1000e-9]      # spec 3.7: accuracy applies for tr >= 50 ns
DUTY_LIST = [0.25, 0.50, 0.75]                   # fraction of each period the line is high
T_IDLE = 60e-6             # bus idle high before the burst (the tail starts settled at VCC)
T_BURST = 200e-6           # long enough for the tail (~20 us) to settle

# Generic op-amp: A0 = 1e5, single pole, GBW and slew rate set below.
GBW = 100e6
SR = 50e6                  # V/s
GBW_LIST = [50e6, 100e6, 200e6]

# Error budget assumed for the attenuator + buffer: half of spec 3.7 tr/tf accuracy.
BUDGET_PCT, BUDGET_NS = 2.5, 5.0


def opamp_subckt(gbw: float, sr: float) -> str:
    ro, gm = 1e6, 0.1                        # A0 = gm * ro = 1e5
    cx = gm * ro / (2 * math.pi * gbw * ro)  # dominant pole at GBW / A0
    imax = sr * cx                           # slew rate = imax / cx
    return f"""* generic unity-gain buffer: single pole, slew-limited, 20 ohm output
.subckt buf inp out
Bg 0 x I={imax}*tanh({gm}*(V(inp)-V(out))/{imax})
Rx x 0 {ro}
Cx x 0 {cx}
Eo o1 0 x 0 1
Ro o1 out 20
.ends"""


def edge_params(tr: float) -> tuple[float, float, float]:
    """Rise / fall resistances of the ideal bus source for the wanted tr and tf (tf = max(50 ns, tr/2))."""
    tf = max(50e-9, tr / 2)
    c = 100e-12
    return tr / (0.8473 * c), tf / (0.8473 * c), tf


def timing_netlist(m: float, tr: float, duty: float, c1: float = C1_NOM, gbw: float = GBW) -> tuple[str, int, float]:
    """Return (netlist, index of the last full rising edge, period)."""
    period = 2.5e-6 if tr <= 300e-9 else 10e-6          # Fm 400 kHz / Sm 100 kHz
    c2tot = R1 * c1 / (R2 * (1 + m))
    rr, rf, _ = edge_params(tr)
    n_edges = int(T_BURST / period)
    tstop = T_IDLE + n_edges * period
    tmax = min(tr, 50e-9) / 25
    t_low = (1 - duty) * period
    # measurement times inside the last high / low phase (late, settled), and the first ones.
    # Edge measures start at T_IDLE (TD), the start of the burst;
    # FALL=1 is then the first falling edge of the burst, RISE=1 the first rising edge.
    last_rise = n_edges - 1
    t_last_high = T_IDLE + (n_edges - 1) * period - 0.05 * duty * period
    t_last_low = T_IDLE + (n_edges - 1) * period - duty * period - 0.05 * t_low
    t_first_low = T_IDLE + 0.95 * t_low
    t_first_high = T_IDLE + t_low + 0.95 * duty * period
    meas = []
    for tag, n in (("f", 1), ("l", last_rise)):
        for edge, kind in (("r", "RISE"), ("d", "FALL")):
            for pct in (30, 70):
                v = pct / 100 * VCC
                meas.append(f".meas tran b{edge}{pct}{tag} WHEN v(bus)={v} TD={T_IDLE - 1e-9} {kind}={n}")
                meas.append(f".meas tran o{edge}{pct}{tag} WHEN v(out)={K * v} TD={T_IDLE - 1e-9} {kind}={n}")
    for name, t in (("hl", t_last_high), ("ll", t_last_low), ("lf", t_first_low), ("hf", t_first_high)):
        meas.append(f".meas tran bus_{name} FIND v(bus) AT={t}")
        meas.append(f".meas tran out_{name} FIND v(out) AT={t}")
        meas.append(f".meas tran adc_{name} FIND v(adc) AT={t}")
    net = f"""* SIM-3A: compensated attenuator + generic buffer; m={m}, tr={tr}, duty={duty}
* bus: ideal source with exponential edges (switches charge / discharge Cs)
Vcc vcc 0 {VCC}
Vctl ctl 0 PULSE(0 1 {T_IDLE} 1n 1n {t_low} {period})
Sup vcc nr ctl 0 swlo
Rr nr src {rr}
Sdn src nf ctl 0 swhi
Rf nf 0 {rf}
Cs src 0 100p
Ebus bus 0 src 0 1
.model swhi SW(VT=0.5 VH=0.01 RON=1m ROFF=1e12)
.model swlo SW(VT=0.5 VH=0.01 RON=1m ROFF=1e12)
* compensated attenuator (ADR-003)
R1 bus node {R1}
C1 bus node {c1}
R2 node 0 {R2}
C2 node 0 {c2tot}
X1 node out buf
* loads: two comparators, ADC driver RC
Ccmp out 0 4p
Radc out adc 100
Cadc adc 0 330p
{opamp_subckt(gbw, SR)}
* start from the DC operating point: bus idle high, attenuator settled
.tran {tmax} {tstop} 0 {tmax}
{chr(10).join(meas)}
.end
"""
    # swlo must be ON when ctl is low: invert by swapping the control polarity
    net = net.replace("Sup vcc nr ctl 0 swlo", "Sup vcc nr 0 ctl swlo")
    net = net.replace(".model swlo SW(VT=0.5", ".model swlo SW(VT=-0.5")
    return net, last_rise, period


def sweep_timing(ng: NgSpice) -> list[dict]:
    rows = []
    for tr in TR_LIST:
        for duty in DUTY_LIST:
            for m in M_LIST:
                net, _, period = timing_netlist(m, tr, duty)
                r = ng.run(net)
                row = {"m_pct": m * 100, "tr_ns": tr * 1e9, "tf_ns": edge_params(tr)[2] * 1e9,
                       "duty_high": duty, "period_us": period * 1e6}
                for tag, label in (("f", "first"), ("l", "steady")):
                    tr_b = r[f"br70{tag}"] - r[f"br30{tag}"]
                    tr_o = r[f"or70{tag}"] - r[f"or30{tag}"]
                    tf_b = r[f"bd30{tag}"] - r[f"bd70{tag}"]
                    tf_o = r[f"od30{tag}"] - r[f"od70{tag}"]
                    row[f"tr_true_{label}_ns"] = tr_b * 1e9
                    row[f"tr_err_{label}_ns"] = (tr_o - tr_b) * 1e9
                    row[f"tr_err_{label}_pct"] = (tr_o - tr_b) / tr_b * 100
                    row[f"tf_true_{label}_ns"] = tf_b * 1e9
                    row[f"tf_err_{label}_ns"] = (tf_o - tf_b) * 1e9
                    row[f"tf_err_{label}_pct"] = (tf_o - tf_b) / tf_b * 100
                    # absolute crossing delays (buffer + attenuator), rising 30 % and falling 70 %
                    row[f"dly_r30_{label}_ns"] = (r[f"or30{tag}"] - r[f"br30{tag}"]) * 1e9
                    row[f"dly_d70_{label}_ns"] = (r[f"od70{tag}"] - r[f"bd70{tag}"]) * 1e9
                # level errors seen by the ADC, referred to the bus, % of VCC
                for name, label in (("hl", "high_steady"), ("ll", "low_steady"),
                                    ("hf", "high_first"), ("lf", "low_first")):
                    row[f"lvl_err_{label}_pct"] = (r[f"adc_{name}"] / K - r[f"bus_{name}"]) / VCC * 100
                rows.append(row)
                print(f"  tr {tr*1e9:5.0f} ns duty {duty:.2f} m {m*100:+5.1f} %: "
                      f"tr err first {row['tr_err_first_ns']:+7.2f} ns ({row['tr_err_first_pct']:+6.2f} %), "
                      f"steady {row['tr_err_steady_ns']:+7.2f} ns ({row['tr_err_steady_pct']:+6.2f} %); "
                      f"tf err steady {row['tf_err_steady_pct']:+6.2f} %; level high/low steady "
                      f"{row['lvl_err_high_steady_pct']:+5.2f}/{row['lvl_err_low_steady_pct']:+5.2f} %")
    write_csv(OUT / "sim3a_timing.csv", rows)
    (HERE / "sim3a_example.cir").write_text(timing_netlist(0.05, 300e-9, 0.5)[0], encoding="utf-8")
    return rows


def ac_netlist(m: float, c1: float, gbw: float) -> str:
    c2tot = R1 * c1 / (R2 * (1 + m))
    return f"""* SIM-3A AC: bus -> out transfer, normalised to the DC ratio
Vin bus 0 DC 0 AC 1
R1 bus node {R1}
C1 bus node {c1}
R2 node 0 {R2}
C2 node 0 {c2tot}
X1 node out buf
Ccmp out 0 4p
Radc out adc 100
Cadc adc 0 330p
{opamp_subckt(gbw, SR)}
.ac dec 50 10 1g
.meas ac g_lo FIND vdb(out) AT=100
.meas ac g_1m FIND vdb(out) AT=1e6
.meas ac g_10m FIND vdb(out) AT=1e7
.meas ac g_pk MAX vdb(out) FROM=1e3 TO=1e9
.meas ac f3db WHEN vdb(out)={20 * math.log10(K) - 3} FALL=LAST
.end
"""


def sweep_ac(ng: NgSpice) -> list[dict]:
    rows = []
    for gbw in GBW_LIST:
        for c1 in (2e-12, 4e-12):
            for m in (-0.10, 0.0, 0.10):
                r = ng.run(ac_netlist(m, c1, gbw))
                g0 = 20 * math.log10(K)
                rows.append({"gbw_MHz": gbw / 1e6, "c1_pF": c1 * 1e12, "m_pct": m * 100,
                             "f3db_MHz": r["f3db"] / 1e6, "gain_1MHz_dB": r["g_1m"] - g0,
                             "gain_10MHz_dB": r["g_10m"] - g0, "peak_dB": r["g_pk"] - g0})
                print(f"  GBW {gbw/1e6:.0f} MHz C1 {c1*1e12:.0f} pF m {m*100:+.0f} %: "
                      f"f-3dB {r['f3db']/1e6:6.1f} MHz, gain@10 MHz {r['g_10m'] - g0:+.2f} dB, peak {r['g_pk'] - g0:+.2f} dB")
    write_csv(OUT / "sim3a_ac.csv", rows)
    return rows


def tolerance_table() -> list[dict]:
    """Worst-case m from component tolerances (closed form, R1 = R2 at 0.1 %).

    C2tot = C2 + Cin + Ctrace, with C2 chosen so that C2tot(nominal) = C1.
    Tolerances: C1 and C2 capacitor tolerance tc (0402 C0G: +-0.05 / 0.1 / 0.25 pF);
    op-amp input capacitance +-dcin (datasheet gives typical only); node trace +-0.15 pF;
    stray across R1 0.05 pF +-0.05 pF (adds to C1, not compensated by design).
    """
    rows = []
    for c1 in (2.0, 3.0, 4.0, 5.0):
        for tc in (0.05, 0.10, 0.25):
            for dcin in (0.25, 0.5):
                c2tot = c1
                d_hi = (c1 + 0.05 + tc + 0.05) * (1 + 0.002)     # C1 high, stray high, R1/R2 0.1 % each
                d_lo = (c1 + 0.05 - tc - 0.05) * (1 - 0.002)
                c2_hi = c2tot + tc + dcin + 0.15
                c2_lo = c2tot - tc - dcin - 0.15
                m_max = d_hi / c2_lo - 1
                m_min = d_lo / c2_hi - 1
                tap = c1 * c2tot / (c1 + c2tot) + 0.5            # + bus-side pad / trace 0.5 pF
                rows.append({"c1_pF": c1, "cap_tol_pF": tc, "cin_tol_pF": dcin,
                             "m_min_pct": m_min * 100, "m_max_pct": m_max * 100,
                             "tap_pF": tap, "tail_tau_us": R1 * R2 / (R1 + R2) * (c1 + c2tot) * 1e-12 * 1e6})
    write_csv(OUT / "sim3a_tol.csv", rows)
    return rows


def write_csv(path: Path, rows: list[dict], fmt: str = "{:.4g}") -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (fmt.format(v) if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote results/{path.name} ({len(rows)} rows)")


def budget_ok(err_ns: float, true_ns: float) -> bool:
    return abs(err_ns) <= BUDGET_PCT / 100 * true_ns + BUDGET_NS


def report(timing: list[dict], tol: list[dict]) -> None:
    print(f"\n== Largest |m| meeting the budget +-({BUDGET_PCT} % + {BUDGET_NS} ns) for tr AND tf, "
          "worst over traffic (first edge and steady state, all duties) ==")
    for tr in TR_LIST:
        ok = []
        for m in M_LIST:
            sel = [r for r in timing if r["tr_ns"] == tr * 1e9 and r["m_pct"] == m * 100]
            good = all(budget_ok(r[f"tr_err_{s}_ns"], r[f"tr_true_{s}_ns"]) and
                       budget_ok(r[f"tf_err_{s}_ns"], r[f"tf_true_{s}_ns"])
                       for r in sel for s in ("first", "steady"))
            ok.append((m, good))
        print(f"  tr {tr*1e9:5.0f} ns: " + " ".join(f"{m*100:+.0f}%:{'ok' if g else '--'}" for m, g in ok))
    print("\n== Worst level error caused by the mismatch (ADC, % VCC; minus the m = 0 case, which"
          " only shows the buffer / ADC-RC lag at the sampling instant) ==")
    for m in M_LIST:
        w = 0.0
        for r in (x for x in timing if x["m_pct"] == m * 100):
            ref = next(x for x in timing if x["m_pct"] == 0 and x["tr_ns"] == r["tr_ns"]
                       and x["duty_high"] == r["duty_high"])
            w = max([w] + [abs(r[k] - ref[k]) for k in r if k.startswith("lvl_err")])
        print(f"  m {m*100:+5.1f} %: {w:.2f} % VCC")
    print(f"\n== Same with the full spec 3.7 budget +-(5 % + 10 ns) ==")
    for tr in TR_LIST:
        oks = []
        for m in M_LIST:
            sel = [r for r in timing if r["tr_ns"] == tr * 1e9 and r["m_pct"] == m * 100]
            good = all(abs(r[f"{q}_err_{s}_ns"]) <= 0.05 * r[f"{q}_true_{s}_ns"] + 10
                       for r in sel for s in ("first", "steady") for q in ("tr", "tf"))
            oks.append(f"{m*100:+.0f}%:{'ok' if good else '--'}")
        print(f"  tr {tr*1e9:5.0f} ns: " + " ".join(oks))
    print("\n== Tolerance -> worst m ==")
    for r in tol:
        print(f"  C1 {r['c1_pF']:.0f} pF, cap +-{r['cap_tol_pF']} pF, Cin +-{r['cin_tol_pF']} pF: "
              f"m {r['m_min_pct']:+.1f} .. {r['m_max_pct']:+.1f} %, tap {r['tap_pF']:.2f} pF, tail {r['tail_tau_us']:.1f} us")


def plot(timing: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    cols = {50: "#257de0", 100: "#f47230", 300: "#00b894", 1000: "#9c6ade"}
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    for tr_ns, col in cols.items():
        xs, ys = [], []
        for m in M_LIST:
            sel = [r for r in timing if r["tr_ns"] == tr_ns and r["m_pct"] == m * 100]
            # worst tr error as a fraction of the budget, over traffic cases
            w = max(abs(r[f"tr_err_{s}_ns"]) / (BUDGET_PCT / 100 * r[f"tr_true_{s}_ns"] + BUDGET_NS)
                    for r in sel for s in ("first", "steady"))
            xs.append(m * 100)
            ys.append(w * 100)
        ax.plot(xs, ys, color=col, lw=2, marker="o", ms=5, label=f"tr {tr_ns} ns")
    ax.axhline(100, color="#666666", lw=1, ls="--")
    ax.text(-20, 103, f"分配預算 ±({BUDGET_PCT}% + {BUDGET_NS:g} ns)", fontsize=8, color="#666666", va="bottom")
    ax.set_xlabel("補償失配 m = R1·C1 ÷ (R2·C2) − 1（%）")
    ax.set_ylabel("最差 tr 誤差 ÷ 分配預算（%）")
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.legend(frameon=False, loc="upper center", fontsize=8, ncol=4)
    ax.set_title("SIM-3A：衰減器補償失配對 tr 量測的影響（取突發起點與穩態、各工作週期中最差）",
                 fontsize=9.5, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim3a_tr.png")
    plt.close(fig)
    print("wrote results/fig_sim3a_tr.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngspice", default=KICAD_BIN, help="folder holding ngspice.dll")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ng = NgSpice(args.ngspice)
    timing = sweep_timing(ng)
    sweep_ac(ng)
    tol = tolerance_table()
    report(timing, tol)
    plot(timing)


if __name__ == "__main__":
    sys.exit(main())
