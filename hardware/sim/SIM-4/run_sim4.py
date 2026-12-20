"""SIM-4 runner: board unpowered, DUTs powered. Does the board load the I2C bus?

Part A - AFE tap (one per line, 4 lines). With the board off the op-amp supply rail
is at 0 V, so the op-amp's input ESD diode to V+ conducts and the bus feeds the
rail through the tap. Compares the current tap (R_iso into the op-amp, spec 5.2)
for several R_iso values with a compensated resistive attenuator (high-value
divider in front of the op-amp).

Part B - board pull-up switches and the translator. With VCCA/VCCB off, a pull-up
switch whose body diode points from the bus to VCCx back-powers that rail; VCCB
then lifts EN through the 200 kOhm and can turn the PCA9306 on while the board is
off. Compares a single high-side PMOS with a back-to-back pair (no diode path).

Writes:
  results/sim4_tap.csv         Part A, one row per (tap, Rp, op-amp Iq, other lines, VDD)
  results/sim4_pullup.csv      Part B, one row per (switch, Rpu, rail load, Rp DUT, VA, VB)
  results/fig_sim4_tap.png     bus high level vs R_iso, board off
  sim4_tap_example.cir, sim4_pullup_example.cir  netlists that run on their own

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
# Part A: AFE tap
# ---------------------------------------------------------------------------
# Tap options. "riso": spec 5.2 today (R_iso -> op-amp input, 10 MOhm bias).
# "atten": compensated attenuator, Rtop / Rbot = 5.1 MOhm / 5.1 MOhm (ratio 0.5,
# DC input 10.2 MOhm, matches the > 10 MOhm spec). DC analysis, so the
# compensation capacitors do not appear here.
RISO_LIST = [100, 470, 1e3, 4.7e3, 10e3, 47e3, 100e3]
ATTEN = {"rtop": 5.1e6, "rbot": 5.1e6}
RP_DUT = [1e3, 2.2e3, 4.7e3, 10e3]       # DUT pull-up on the line
IQ_LIST = [1e-3, 5e-3]                   # quiescent current of one back-powered op-amp
N_OPAMP = 4


def tap_netlist(tap: str, riso: float, rp: float, iq: float, others: bool) -> str:
    """One line under test (X1) plus the other three lines (X2..X4) on one AFE rail.

    others=True: the other lines sit at the same VDD (bus idle high on all four);
    others=False: they are low, so only the line under test feeds the rail.
    The rail load models the four op-amps once back-powered: no current below
    ~1.8 V, then N_OPAMP * iq (smooth step), plus 100 kOhm of other loads.
    """
    if tap == "riso":
        body = f"Rs bus in {riso}\nRb in 0 10meg"
    else:
        body = f"Rs bus in {ATTEN['rtop']}\nRb in 0 {ATTEN['rbot']}"
    meas = "\n".join(
        f".meas dc vbus_{int(v*10)} FIND v(x1.bus) AT={v}\n"
        f".meas dc iinj_{int(v*10)} FIND i(VDUT) AT={v}\n"
        f".meas dc vrail_{int(v*10)} FIND v(vrail) AT={v}"
        for v in VDDS)
    return f"""* SIM-4 part A: board off, DUT powered; tap = {tap}
* line: DUT VDD --Rp-- bus --tap-- op-amp input (ESD diodes to V+ rail and GND)
.subckt line vd vrail
Rp vd bus {rp}
{body}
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
Brail vrail 0 I={N_OPAMP * iq}*0.5*(1+tanh((V(vrail)-1.8)/0.15)) + V(vrail)/100k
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
            for iq in IQ_LIST:
                for others in (False, True):
                    m = ng.run(tap_netlist(tap, riso, rp, iq, others))
                    for v in VDDS:
                        k = int(v * 10)
                        vb = m[f"vbus_{k}"]
                        rows.append({
                            "tap": tap, "riso_ohm": riso, "rp_dut_ohm": rp, "iq_opamp_mA": iq * 1e3,
                            "other_lines_high": others, "vdd_V": v, "vbus_high_V": vb,
                            "vbus_over_vdd": vb / v, "i_inj_uA": -m[f"iinj_{k}"] * 1e6,
                            "vrail_V": m[f"vrail_{k}"],
                            "above_vih": vb >= 0.7 * v, "drop_le_10pct": vb >= 0.9 * v,
                        })
    write_csv(OUT / "sim4_tap.csv", rows)
    (HERE / "sim4_tap_example.cir").write_text(tap_netlist("riso", 1e3, 4.7e3, 5e-3, False), encoding="utf-8")
    return rows


# ---------------------------------------------------------------------------
# Part B: pull-up switches + translator EN with the board off
# ---------------------------------------------------------------------------
RPU_LIST = [1e3, 4.7e3]                 # board pull-up selected before power-off (worst: 1k)
RLOAD_LIST = [10e3, 100e3, 1e6]          # VCCx rail load with its LDO off (divider, leakage)
RPD_LIST = [2.2e3, 10e3]                 # DUT pull-up
VA_LIST = [1.8, 3.3]
VB_LIST = [3.3, 5.0]


def pullup_netlist(switch: str, rpu: float, rload: float, rpd: float, va: float, vb: float) -> str:
    """Two lines per side (SDA, SCL), each with the DUT pull-up and a board pull-up
    behind an OFF switch to VCCx; the PCA9306 EN network and pass FETs (SIM-2 model).

    switch="pmos": single high-side PMOS; only its body diode (bus side -> VCCx) is modelled.
    switch="b2b":  back-to-back PMOS pair, off: no diode path (1 GOhm leakage).
    The MCU that drives EN is unpowered; its 5 V-tolerant pin has no clamp to VDD,
    so EN is left to the 200 kOhm from VCCB.
    """
    sw = "Dbody sw vrail desd" if switch == "pmos" else "Roff sw vrail 1g"
    return f"""* SIM-4 part B: board off, both DUTs powered; pull-up switch = {switch}
.subckt pu vd vrail bus
Rd vd bus {rpd}
Rpu bus sw {rpu}
{sw}
.ends
VDA vda 0 {va}
VDB vdb 0 {vb}
XA1 vda vcca busa1 pu
XA2 vda vcca busa2 pu
XB1 vdb vccb busb1 pu
XB2 vdb vccb busb2 pu
* VCCA / VCCB rails with their LDOs off
Rla vcca 0 {rload}
Rbl vcca 0 47k
Rlb vccb 0 {rload}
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


def sweep_pullup(ng: NgSpice) -> list[dict]:
    rows = []
    for switch in ("pmos", "b2b"):
        for rpu in RPU_LIST:
            for rload in RLOAD_LIST:
                for rpd in RPD_LIST:
                    for va in VA_LIST:
                        for vb in VB_LIST:
                            v = op_point(ng, pullup_netlist(switch, rpu, rload, rpd, va, vb),
                                         ["v(vcca)", "v(vccb)", "v(en)", "v(busa1)", "v(busb1)", "i(vs1)"])
                            en, vcca = v["v(en)"], v["v(vcca)"]
                            rows.append({
                                "switch": switch, "rpu_ohm": rpu, "rail_load_ohm": rload, "rp_dut_ohm": rpd,
                                "va_V": va, "vb_V": vb, "vcca_V": vcca, "vccb_V": v["v(vccb)"], "en_V": en,
                                "vbus_a_V": v["v(busa1)"], "vbus_b_V": v["v(busb1)"],
                                "a_over_vdd": v["v(busa1)"] / va, "b_over_vdd": v["v(busb1)"] / vb,
                                "i_pass_uA": -v["i(vs1)"] * 1e6,           # >0: B side feeds A side
                                "translator_on": en - min(va, v["v(busa1)"]) > 0.6,
                            })
    write_csv(OUT / "sim4_pullup.csv", rows)
    (HERE / "sim4_pullup_example.cir").write_text(
        pullup_netlist("pmos", 1e3, 100e3, 10e3, 3.3, 5.0), encoding="utf-8")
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


def report(tap: list[dict], pu: list[dict]) -> None:
    print("\n== Part A: worst bus high level per tap (over Rp, Iq, other lines), VDD 5.0 / 3.3 V ==")
    for vdd in (5.0, 3.3):
        for name in [f"riso {r:g}" for r in RISO_LIST] + ["atten"]:
            sel = [r for r in tap if r["vdd_V"] == vdd and
                   (r["tap"] == "atten" if name == "atten" else
                    r["tap"] == "riso" and f"riso {r['riso_ohm']:g}" == name)]
            w = min(sel, key=lambda r: r["vbus_over_vdd"])
            print(f"  VDD {vdd}: {name:12s} worst Vbus {w['vbus_high_V']:.3f} V ({w['vbus_over_vdd']*100:5.1f} %), "
                  f"Iinj {w['i_inj_uA']:8.1f} uA, rail {w['vrail_V']:.2f} V "
                  f"(Rp {w['rp_dut_ohm']:.0f}, Iq {w['iq_opamp_mA']:g} mA, others {w['other_lines_high']})")
    print("\n== Part A: max injection current per line, VDD 5.0 V ==")
    for name in ["riso 1000", "riso 47000", "atten"]:
        sel = [r for r in tap if r["vdd_V"] == 5.0 and
               (r["tap"] == "atten" if name == "atten" else f"riso {r['riso_ohm']:g}" == name and r["tap"] == "riso")]
        print(f"  {name}: {max(r['i_inj_uA'] for r in sel):.2f} uA")

    print("\n== Part B: worst cases with the board off ==")
    for sw in ("pmos", "b2b"):
        sel = [r for r in pu if r["switch"] == sw]
        on = [r for r in sel if r["translator_on"]]
        wa = min(sel, key=lambda r: r["a_over_vdd"])
        wb = min(sel, key=lambda r: r["b_over_vdd"])
        print(f"  {sw}: translator on in {len(on)}/{len(sel)} cases; max VCCB {max(r['vccb_V'] for r in sel):.2f} V, "
              f"max EN {max(r['en_V'] for r in sel):.2f} V, max |I pass| {max(abs(r['i_pass_uA']) for r in sel):.1f} uA")
        print(f"     worst bus A {wa['vbus_a_V']:.3f} V of {wa['va_V']} ({wa['a_over_vdd']*100:.1f} %), "
              f"worst bus B {wb['vbus_b_V']:.3f} V of {wb['vb_V']} ({wb['b_over_vdd']*100:.1f} %)")


def plot(tap: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    cols = {2.2e3: "#257de0", 4.7e3: "#f47230", 10e3: "#00b894"}
    fig, ax = plt.subplots(figsize=(7.5, 4), dpi=150)
    vdd = 5.0
    for rp, col in cols.items():
        # worst case over Iq and other lines (rail held lowest)
        ys = []
        for r_iso in RISO_LIST:
            sel = [r for r in tap if r["tap"] == "riso" and r["riso_ohm"] == r_iso and r["rp_dut_ohm"] == rp
                   and r["vdd_V"] == vdd]
            ys.append(min(r["vbus_over_vdd"] for r in sel) * 100)
        ax.plot(RISO_LIST, ys, color=col, lw=2, marker="o", ms=5, label=f"DUT 上拉 {rp/1e3:g} kΩ")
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
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    ax.set_title("SIM-4：板子斷電、DUT 5.0 V 時的匯流排高電位（最差：運放電源軌被拉住）",
                 fontsize=10, loc="left", color="#191919")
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
    pu = sweep_pullup(ng)
    report(tap, pu)
    plot(tap)


if __name__ == "__main__":
    sys.exit(main())
