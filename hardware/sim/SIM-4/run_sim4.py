"""SIM-4 runner: board unpowered, DUTs powered. Does the board load the I2C bus?

Part A - AFE tap (one per line, 4 lines). With the board off the op-amp supply rail
is at 0 V, so the op-amp's input ESD diode to V+ conducts and the bus feeds the
rail through the tap. Compares the current tap (R_iso into the op-amp, spec 5.2)
for several R_iso values with a compensated resistive attenuator (high-value
divider in front of the op-amp).

Part B - the whole board on all four lines at once: AFE tap + board pull-up
switch + PCA9306, for the 13 voltage pairs of spec 3.1. With VCCA/VCCB off, a
pull-up switch whose body diode points from the bus to VCCx back-powers that rail;
VCCB then lifts EN through the 200 kOhm. Compares a single high-side PMOS with a
back-to-back pair (no diode path), for the current tap and the attenuator.

Writes:
  results/sim4_tap.csv         Part A, one row per (tap, Rp, AFE rail model, other lines, VDD)
  results/sim4_board.csv       Part B, one row per (tap, switch, Rpu, rail load, Rp DUT, AFE rail, VA, VB)
  results/fig_sim4_tap.png     bus high level vs R_iso, board off
  sim4_tap_example.cir, sim4_board_example.cir  netlists that run on their own

Usage:  python -u run_sim4.py [--ngspice "C:/Program Files/KiCad/10.0/bin"]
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

# DUT supply voltages to report (spec 3.1: A 1.2..3.3 V, B 1.8..5.0 V).
VDDS = [1.2, 1.8, 2.5, 3.3, 5.0]

# Generic ESD diode (op-amp input to rails, body diode of a PMOS switch):
# ~0.7 V at 1 mA. The exact model barely matters: the result is set by the
# resistors in series with it.
DIODE = ".model desd D(IS=1e-14 N=1 RS=5)"
NFET = ".model nfet NMOS(LEVEL=1 VTO=0.6 KP=0.09 GAMMA=0 LAMBDA=0)"   # same as SIM-2

# ---------------------------------------------------------------------------
# Part A: AFE tap alone
# ---------------------------------------------------------------------------
# Tap options. "riso": spec 5.2 today (R_iso -> op-amp input, 10 MOhm bias).
# "atten": compensated attenuator, Rtop / Rbot = 5.1 MOhm / 5.1 MOhm (ratio 0.5,
# DC input 10.2 MOhm, matches the > 10 MOhm spec). DC analysis, so the
# compensation capacitors do not appear here.
RISO_LIST = [100, 470, 1e3, 4.7e3, 10e3, 47e3, 100e3]
ATTEN = {"rtop": 5.1e6, "rbot": 5.1e6}
RP_DUT = [1e3, 2.2e3, 4.7e3, 10e3]       # DUT pull-up on the line
N_OPAMP = 4
# Back-powered AFE rail. ("opamp", Iq): the four op-amps draw nothing below ~1.8 V,
# then N_OPAMP * Iq (smooth step), plus 100 kOhm of other loads; the rail settles
# where that load equals the injected current. ("short", 0): the rail is held at
# 0 V by something else (upper bound on the injection).
RAIL_MODELS = [("opamp", 1e-3), ("opamp", 5e-3), ("short", 0.0)]


def tap_body(tap: str, riso: float) -> str:
    """Tap from node 'bus' to the op-amp input 'in' (ESD diodes are added by the caller)."""
    if tap == "riso":
        return f"Rs bus in {riso}\nRb in 0 10meg"
    return f"Rs bus in {ATTEN['rtop']}\nRb in 0 {ATTEN['rbot']}"


def rail_load(node: str, model: str, iq: float) -> str:
    if model == "short":
        return f"Vrl {node} 0 0"
    return (f"Brail {node} 0 I={N_OPAMP * iq}*0.5*(1+tanh((V({node})-1.8)/0.15))"
            f" + V({node})/100k")


def tap_netlist(tap: str, riso: float, rp: float, rail: tuple, others: bool) -> str:
    """One line under test (X1) plus the other three lines (X2..X4) on one AFE rail.

    others=True: the other lines sit at the same VDD (bus idle high on all four);
    others=False: they are low, so only the line under test feeds the rail.
    """
    meas = "\n".join(
        f".meas dc vbus_{int(v*10)} FIND v(x1.bus) AT={v}\n"
        f".meas dc iinj_{int(v*10)} FIND i(VDUT) AT={v}\n"
        f".meas dc vrail_{int(v*10)} FIND v(vrail) AT={v}"
        for v in VDDS)
    return f"""* SIM-4 part A: board off, DUT powered; tap = {tap}; rail = {rail[0]}
* line: DUT VDD --Rp-- bus --tap-- op-amp input (ESD diodes to V+ rail and GND)
.subckt line vd vrail
Rp vd bus {rp}
{tap_body(tap, riso)}
Dp in vrail desd
Dn 0 in desd
.ends
VDUT vdut 0 DC 5
Eoth voth 0 vdut 0 {1 if others else 0}
X1 vdut vrail line
X2 voth vrail line
X3 voth vrail line
X4 voth vrail line
* back-powered AFE rail (V+ of the four op-amps; board off)
{rail_load("vrail", *rail)}
{DIODE}
.dc VDUT 0 5.5 0.01
{meas}
.end
"""


def sweep_tap(ng: NgSpice) -> list[dict]:
    rows = []
    cases = [("riso", r) for r in RISO_LIST] + [("atten", math.nan)]
    for tap, riso in cases:
        for rp in RP_DUT:
            for rail in RAIL_MODELS:
                for others in (False, True):
                    m = ng.run(tap_netlist(tap, riso, rp, rail, others))
                    for v in VDDS:
                        k = int(v * 10)
                        vb = m[f"vbus_{k}"]
                        rows.append({
                            "tap": tap, "riso_ohm": riso, "rp_dut_ohm": rp, "rail_model": rail[0],
                            "iq_opamp_mA": rail[1] * 1e3, "other_lines_high": others, "vdd_V": v,
                            "vbus_high_V": vb, "vbus_over_vdd": vb / v, "i_inj_uA": -m[f"iinj_{k}"] * 1e6,
                            "vrail_V": m[f"vrail_{k}"],
                            "above_vih": vb >= 0.7 * v, "drop_le_10pct": vb >= 0.9 * v,
                        })
    write_csv(OUT / "sim4_tap.csv", rows)
    (HERE / "sim4_tap_example.cir").write_text(
        tap_netlist("riso", 1e3, 4.7e3, ("opamp", 5e-3), False), encoding="utf-8")
    return rows


# ---------------------------------------------------------------------------
# Part B: whole board on four lines - tap + pull-up switch + translator together
# ---------------------------------------------------------------------------
# Voltage pairs allowed by spec 3.1 (same 13 as SIM-2): A 1.2..3.3 V, B 1.8..5.0 V,
# VB >= VA + 0.6 V or VA == VB.
PAIRS = [(a, b) for a in (1.2, 1.8, 2.5, 3.3) for b in (1.8, 2.5, 3.3, 5.0)
         if b >= a + 0.6 - 1e-9 or abs(a - b) < 1e-9]
TAPS_B = [("riso", 1e3), ("atten", math.nan)]
RPU_LIST = [1e3, 4.7e3]                  # board pull-up selected before power-off (worst: 1k)
RLOAD_LIST = [10e3, 100e3, 1e6]          # VCCx rail load with its LDO off (divider, leakage)
RPD_LIST = [2.2e3, 10e3]                 # DUT pull-up
RAILS_B = [("opamp", 5e-3), ("short", 0.0)]


def board_netlist(tap: str, riso: float, switch: str, rpu: float, rload: float, rpd: float,
                  va: float, vb: float, rail: tuple) -> str:
    """Two lines per side (SDA, SCL). Each line: DUT pull-up, AFE tap to the shared AFE
    rail, board pull-up behind an OFF switch to VCCx; PCA9306 EN network and pass FETs.

    switch="pmos": single high-side PMOS, only its body diode (bus side -> VCCx) modelled.
    switch="b2b":  back-to-back PMOS pair, off: no diode path (1 GOhm leakage).
    The MCU that drives EN is unpowered; its 5 V-tolerant pin has no clamp to VDD,
    so EN is left to the 200 kOhm from VCCB.
    """
    sw = "Dbody sw vccx desd" if switch == "pmos" else "Roff sw vccx 1g"
    return f"""* SIM-4 part B: board off, both DUTs powered; tap = {tap}, pull-up switch = {switch}
.subckt ln vd vccx vafe bus
Rd vd bus {rpd}
Rpu bus sw {rpu}
{sw}
{tap_body(tap, riso)}
Dp in vafe desd
Dn 0 in desd
.ends
VDA vda 0 {va}
VDB vdb 0 {vb}
XA1 vda vcca vafe busa1 ln
XA2 vda vcca vafe busa2 ln
XB1 vdb vccb vafe busb1 ln
XB2 vdb vccb vafe busb2 ln
* rails with the board off: VCCA / VCCB LDOs off, AFE rail back-powered
Rla vcca 0 {rload}
Rbl vcca 0 47k
Rlb vccb 0 {rload}
{rail_load("vafe", *rail)}
* PCA9306 EN network (spec 5.1) and pass FETs; Vs* sense the current A <- B
Rcc vccb en 200k
Mref en en vcca 0 nfet W=1 L=1
Vs1 busa1 na1 0
Mp1 na1 en busb1 0 nfet W=1 L=1
Vs2 busa2 na2 0
Mp2 na2 en busb2 0 nfet W=1 L=1
{DIODE}
{NFET}
.op
.end
"""


def sweep_board(ng: NgSpice) -> list[dict]:
    rows = []
    for tap, riso in TAPS_B:
        for switch in ("pmos", "b2b"):
            for rpu in RPU_LIST:
                for rload in RLOAD_LIST:
                    for rpd in RPD_LIST:
                        for rail in RAILS_B:
                            for va, vb in PAIRS:
                                v = op_point(ng, board_netlist(tap, riso, switch, rpu, rload, rpd, va, vb, rail),
                                             ["v(vcca)", "v(vccb)", "v(vafe)", "v(en)", "v(busa1)", "v(busb1)",
                                              "i(vs1)", "i(vda)", "i(vdb)"])
                                en, ba, bb = v["v(en)"], v["v(busa1)"], v["v(busb1)"]
                                rows.append({
                                    "tap": tap, "switch": switch, "rpu_ohm": rpu, "rail_load_ohm": rload,
                                    "rp_dut_ohm": rpd, "afe_rail": rail[0], "va_V": va, "vb_V": vb,
                                    "vcca_V": v["v(vcca)"], "vccb_V": v["v(vccb)"], "vafe_V": v["v(vafe)"],
                                    "en_V": en, "vbus_a_V": ba, "vbus_b_V": bb,
                                    "a_over_vdd": ba / va, "b_over_vdd": bb / vb,
                                    # current drawn from each DUT supply, per line (2 lines per side)
                                    "i_line_a_uA": -v["i(vda)"] / 2 * 1e6, "i_line_b_uA": -v["i(vdb)"] / 2 * 1e6,
                                    "busa_minus_vcca_V": ba - v["v(vcca)"],
                                    "vgs_pass_V": en - min(ba, bb),      # pass FET Vgs (source = lower side)
                                    "i_pass_uA": -v["i(vs1)"] * 1e6,      # >0: B side feeds A side
                                    "translator_on": en - min(ba, bb) > 0.6,
                                })
    write_csv(OUT / "sim4_board.csv", rows)
    (HERE / "sim4_board_example.cir").write_text(
        board_netlist("atten", math.nan, "b2b", 1e3, 100e3, 10e3, 3.3, 5.0, ("opamp", 5e-3)), encoding="utf-8")
    return rows


def op_point(ng: NgSpice, netlist: str, names: list[str]) -> dict[str, float]:
    """Run an .op netlist and read node voltages / branch currents with 'print'."""
    ng.run(netlist, keep=True)
    ng.lines.clear()
    ng.cmd("print " + " ".join(names))
    out = {}
    for ln in ng.lines:
        txt = ln.replace("stdout", "").strip()
        if "=" in txt:
            k, val = (s.strip() for s in txt.split("=", 1))
            out[k.lower()] = float(val.split()[0])
    ng.remove()
    missing = [n for n in names if n not in out]
    assert not missing, f"op point: missing {missing}"
    return out


# ---------------------------------------------------------------------------
def write_csv(path: Path, rows: list[dict], fmt: str = "{:.4g}") -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (fmt.format(v) if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote results/{path.name} ({len(rows)} rows)")


def report(tap: list[dict], board: list[dict]) -> None:
    def worst(sel):
        return min(sel, key=lambda r: r["vbus_over_vdd"])

    print("\n== Part A: worst bus high level (% VDD) per tap and DUT pull-up ==")
    for vdd in (5.0, 3.3, 1.8):
        for railset, label in ((("opamp",), "op-amp rail"), (("short",), "rail 0 V")):
            print(f"  VDD {vdd} V, {label}:")
            for name, t, ri in [(f"riso {r:g}", "riso", r) for r in RISO_LIST] + [("atten", "atten", None)]:
                cells, imax = [], 0.0
                for rp in RP_DUT:
                    sel = [r for r in tap if r["tap"] == t and (ri is None or r["riso_ohm"] == ri)
                           and r["rp_dut_ohm"] == rp and r["vdd_V"] == vdd and r["rail_model"] in railset]
                    cells.append(f"{worst(sel)['vbus_over_vdd']*100:5.1f}")
                    imax = max(imax, max(r["i_inj_uA"] for r in sel))
                rail = [r["vrail_V"] for r in tap if r["tap"] == t and (ri is None or r["riso_ohm"] == ri)
                        and r["vdd_V"] == vdd and r["rail_model"] in railset]
                print(f"    {name:12s} Rp 1k/2.2k/4.7k/10k: {' '.join(cells)} %, Iinj max {imax:8.1f} uA, "
                      f"rail {min(rail):.2f}..{max(rail):.2f} V")

    print("\n== Part B: whole board (13 pairs), worst per tap x switch ==")
    for tap_ in ("riso", "atten"):
        for sw in ("pmos", "b2b"):
            sel = [r for r in board if r["tap"] == tap_ and r["switch"] == sw]
            wa = min(sel, key=lambda r: r["a_over_vdd"])
            wb = min(sel, key=lambda r: r["b_over_vdd"])
            ia = max(max(r["i_line_a_uA"], r["i_line_b_uA"]) for r in sel)
            print(f"  {tap_:5s} {sw:4s}: translator on {sum(r['translator_on'] for r in sel)}/{len(sel)}, "
                  f"max Vgs(pass) {max(r['vgs_pass_V'] for r in sel):.3f} V, "
                  f"min busA-VCCA {min(r['busa_minus_vcca_V'] for r in sel):.3f} V, max VCCB {max(r['vccb_V'] for r in sel):.2f} V; "
                  f"worst A {wa['a_over_vdd']*100:.1f} % ({wa['va_V']}/{wa['vb_V']}), "
                  f"worst B {wb['b_over_vdd']*100:.1f} % ({wb['va_V']}/{wb['vb_V']}), max I/line {ia:.1f} uA")


def plot(tap: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    cols = {2.2e3: "#257de0", 4.7e3: "#f47230", 10e3: "#00b894"}
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    vdd = 5.0
    for rp, col in cols.items():
        for railset, ls, lw, lab in ((("opamp",), "-", 2, ""), (("short",), "--", 1.2, "，電源軌 0 V")):
            ys = [min(r["vbus_over_vdd"] for r in tap if r["tap"] == "riso" and r["riso_ohm"] == ri
                      and r["rp_dut_ohm"] == rp and r["vdd_V"] == vdd and r["rail_model"] in railset) * 100
                  for ri in RISO_LIST]
            ax.plot(RISO_LIST, ys, color=col, lw=lw, ls=ls, marker="o" if ls == "-" else None, ms=5,
                    label=f"DUT 上拉 {rp/1e3:g} kΩ{lab}")
        at = min(r["vbus_over_vdd"] for r in tap if r["tap"] == "atten" and r["rp_dut_ohm"] == rp
                 and r["vdd_V"] == vdd) * 100
        ax.plot([3e5], [at], color=col, marker="D", ms=7, ls="none")
    ax.text(3e5, 84, "衰減器\n5.1 MΩ／5.1 MΩ", ha="center", va="top", fontsize=8, color="#666666")
    ax.axhline(70, color="#666666", lw=1, ls="--")
    ax.text(105, 71, "VIH = 0.7 VDD", fontsize=8, color="#666666", va="bottom")
    ax.axhline(90, color="#666666", lw=1, ls=":")
    ax.text(105, 91, "0.9 VDD", fontsize=8, color="#666666", va="bottom")
    ax.set_xscale("log")
    ax.set_xlim(70, 6e5)
    ax.set_ylim(0, 105)
    ax.set_xlabel("R_iso（Ω）")
    ax.set_ylabel("板子斷電時匯流排高電位 ÷ VDD（%）")
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.legend(frameon=False, loc="lower right", fontsize=7, ncol=2)
    ax.set_title("SIM-4：板子斷電、DUT 5.0 V 時的匯流排高電位（實線：運放電源軌模型；虛線：電源軌 0 V）",
                 fontsize=9, loc="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim4_tap.png")
    plt.close(fig)
    print("wrote results/fig_sim4_tap.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngspice", default=KICAD_BIN, help="folder holding ngspice.dll")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    ng = NgSpice(args.ngspice)
    tap = sweep_tap(ng)
    board = sweep_board(ng)
    report(tap, board)
    plot(tap)


if __name__ == "__main__":
    sys.exit(main())
