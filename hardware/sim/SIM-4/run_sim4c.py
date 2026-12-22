"""SIM-4 part C (Q-15): the board is powered, the DUT is not, and the on-board pull-ups are switched on.

C1  Steady state (.op): current pushed into the unpowered DUT, and how far its supply rail is lifted.
C2  Probe (.tran): one 4.7 kohm pull-up is switched on for a short time while the translator is off.
    Can the bus voltage tell an unpowered DUT from a powered one?
C5  Translator on (.op), all board pull-ups of the unpowered side off: current that reaches the unpowered
    DUT through the PCA9306 from the pull-ups of the other, powered side.

DUT model: ESD diode from the bus pin to the DUT rail (same diode as SIM-4), optional DUT pull-up from
the rail to the bus, rail capacitor, rail load. A DUT with fail-safe pins has no such path and takes no
current, so it is not modelled.

Usage:  python -u run_sim4c.py      (a few seconds)
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from ngspice_shared import NgSpice  # noqa: E402
from run_sim4 import NFET, op_point  # noqa: E402

DIODE = ".model desd D(IS=1e-14 N=1 RS=5)"
ALLOWED = HERE.parent / "SIM-2" / "results" / "sim2_allowed.csv"
R_LOAD = (100, 1e3, 10e3, 100e3, 1e6)              # rail load of the unpowered DUT
R_DUT = (None, 47e3, 10e3, 4.7e3, 2.2e3)               # pull-ups on the DUT board (None = no pull-ups)
C_RAIL = (10e-9, 100e-9, 1e-6, 10e-6)
T_PROBE = (20e-6, 50e-6, 100e-6)
TH = 0.80                                          # decision threshold, fraction of VCCx
ADC_ERR = 0.110                                    # present level accuracy of spec 3.7 (V)
VCC_ERR = 0.05                                     # DUT supply may be 5 % below VCCx


def allowed_sides() -> list[tuple[str, float, float]]:
    """All (side, VCCx, Rp) that the interlock of spec 5.1 allows."""
    out = set()
    with ALLOWED.open(newline="") as f:
        for r in csv.DictReader(f):
            out.add(("A", float(r["vcca_V"]), float(r["rpa_ohm"])))
            out.add(("B", float(r["vccb_V"]), float(r["rpb_ohm"])))
    return sorted(out)


def steady(ng: NgSpice, vcc: float, rp: float, rload: float, rdut: float | None, temp: int) -> dict:
    """Both lines of one side pulled up into the unpowered DUT."""
    lines = "".join(f"Rp{i} vcc b{i} {rp}\nD{i} b{i} rail desd\n" + (f"Rd{i} rail b{i} {rdut}\n" if rdut else "")
                    for i in (1, 2))
    # .meas needs an analysis with a sweep, so VCCx is swept over a single point pair
    m = ng.run(f"""* SIM-4C steady state
{DIODE}
.temp {temp}
V1 vcc 0 {vcc}
{lines}RL rail 0 {rload}
.dc V1 {vcc - 0.001} {vcc} 0.001
.meas dc bus find v(b1) at={vcc}
.meas dc rail find v(rail) at={vcc}
.end""")
    return dict(vcc=vcc, rp=rp, rload=rload, rdut=rdut or 0, temp=temp, bus=m["bus"], rail=m["rail"],
                i_line_ma=(vcc - m["bus"]) / rp * 1e3)


def probe(ng: NgSpice, vcc: float, crail: float, cbus: float, rdut: float | None, temp: int, vdut: float | None,
          lines: int = 2) -> dict:
    """4.7 kohm switched on at t = 0 on one line or on both lines together. vdut = DUT supply (None = unpowered)."""
    rail = f"Vd rail 0 {vdut}" if vdut else f"Cr rail 0 {crail} IC=0\nRL rail 0 1meg"
    bus0 = vdut if (vdut and rdut) else 0
    body = "\n".join(f"Rp{i} vcc {b} 4700\nD{i} {b} rail desd\nCb{i} {b} 0 {cbus} IC={bus0}"
                     + (f"\nRd{i} rail {b} {rdut}" if rdut else "") for i, b in enumerate(("b", "b2")[:lines], 1))
    m = ng.run(f"""* SIM-4C probe
{DIODE}
.temp {temp}
V1 vcc 0 {vcc}
{body}
{rail}
.tran 0.2u 120u 0 0.2u uic
""" + "\n".join(f".meas tran v{int(t * 1e6)} find v(b) at={t}" for t in T_PROBE) + "\n.end")
    return dict(vcc=vcc, powered=int(bool(vdut)), vdut=vdut or 0, crail=crail, cbus=cbus, rdut=rdut or 0, temp=temp, lines=lines,
                **{f"pct{int(t * 1e6)}": m[f"v{int(t * 1e6)}"] / vcc * 100 for t in T_PROBE})


def through_translator(ng: NgSpice, dead: str, va: float, vb: float, rboard: float | None, rdut: float,
                       rload: float) -> dict:
    """Side `dead` is unpowered with its board pull-ups off; the other side is powered.

    rboard = board pull-up of the live side (None = off), rdut = pull-up on the live DUT.
    Both lines are modelled; PCA9306 network and FET model as in SIM-4 part B.
    """
    live, vlive = ("b", vb) if dead == "a" else ("a", va)
    pulls = "".join((f"Rb{i} vcc{live} {live}{i} {rboard}\n" if rboard else "")
                    + f"Rd{i} vd {live}{i} {rdut}\nD{i} {dead}{i} rail desd\nMp{i} a{i} en b{i} 0 nfet W=1 L=1\n"
                    + f"Ra{i} a{i} 0 10.2meg\nRc{i} b{i} 0 10.2meg\n" for i in (1, 2))
    o = op_point(ng, f"""* SIM-4C translator path, side {dead} unpowered
VA vcca 0 {va}
VB vccb 0 {vb}
VD vd 0 {vlive}
Rcc vccb en 200k
Mref en en vcca 0 nfet W=1 L=1
{pulls}RL rail 0 {rload}
{DIODE}
{NFET}
.op
.end""", [f"v({live}1)", f"v({dead}1)", "v(rail)"])
    i = (vlive - o[f"v({live}1)"]) * (1 / rdut + (1 / rboard if rboard else 0))
    return dict(dead=dead, va=va, vb=vb, rboard=rboard or 0, rdut=rdut, rload=rload, live_bus=o[f"v({live}1)"],
                dead_bus=o[f"v({dead}1)"], rail=o["v(rail)"], i_line_ma=i * 1e3)


def save(name: str, rows: list[dict]) -> None:
    with (HERE / "results" / name).open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows({k: f"{v:.5g}" if isinstance(v, float) else v for k, v in r.items()} for r in rows)


def main() -> None:
    ng = NgSpice()
    c1 = [dict(side=s, **steady(ng, v, rp, rl, rd, t)) for s, v, rp in allowed_sides()
          for rl in R_LOAD for rd in R_DUT for t in (0, 50)]
    save("sim4c_steady.csv", c1)
    print(f"C1: {len(c1)} cases. Worst case per side, VCCx and pull-up")
    print("side VCCx  Rp    I/line   I both lines   DUT rail lifted to (light load)")
    for s, v, rp in allowed_sides():
        g = [r for r in c1 if (r["side"], r["vcc"], r["rp"]) == (s, v, rp)]
        i = max(r["i_line_ma"] for r in g)
        print(f"  {s}  {v:.1f}  {rp / 1e3:4.1f}k  {i:5.2f} mA    {2 * i:5.2f} mA     {max(r['rail'] for r in g):.2f} V")

    vccs = sorted({v for _, v, _ in allowed_sides()})
    c2 = [probe(ng, v, cr, cb, rd, t, None, n) for v in vccs for cr in C_RAIL for cb in (12e-12, 200e-12)
          for rd in R_DUT for t in (0, 50) for n in (1, 2)]
    c2 += [probe(ng, v, 1e-6, cb, rd, t, v * (1 - VCC_ERR)) for v in vccs for cb in (12e-12, 200e-12)
           for rd in R_DUT for t in (0, 50)]
    save("sim4c_probe.csv", c2)
    print(f"\nC2: {len(c2)} cases. Bus voltage in % of VCCx; 'read' includes the ADC error of {ADC_ERR * 1e3:.0f} mV")
    print("VCCx  t      unpowered, highest (read)   powered, lowest (read)   threshold separates")
    for n, v in [(n, v) for n in (1, 2) for v in vccs]:
        for t in T_PROBE:
            k, e = f"pct{int(t * 1e6)}", ADC_ERR / v * 100
            hi = max(r[k] for r in c2 if r["vcc"] == v and not r["powered"] and r["lines"] == n)
            lo = min(r[k] for r in c2 if r["vcc"] == v and r["powered"])
            print(f" {n} line(s) {v:.1f}  {t * 1e6:3.0f} us  {hi:5.1f} ({hi + e:5.1f})             {lo:5.1f} ({lo - e:5.1f})"
                  f"            {'yes' if hi + e < TH * 100 < lo - e else 'NO'}")

    print(f"\nC3: a DUT that is unpowered but still reads >= {TH:.0%} (not detected): largest current per line")
    for v in vccs:
        for rp in (2.2e3, 4.7e3):
            i = (v * (1 - TH) + ADC_ERR) / rp
            print(f" {v:.1f} V, {rp / 1e3:.1f}k: {i * 1e3:.2f} mA by definition of the threshold")
    miss = [r for r in c1 if r["rp"] == 4.7e3 and r["bus"] + ADC_ERR >= TH * r["vcc"]]
    print(f"    in C1 with 4.7k: {len(miss)} cases not detected, largest {max(r['i_line_ma'] for r in miss):.2f} mA per line, "
          f"rail up to {max(r['rail'] for r in miss):.2f} V, smallest rail load {min(r['rload'] for r in miss):.0f} ohm")
    # wrong manual setting: DUT is powered, but from a lower supply than VCCx
    print("\nC4: DUT powered from a lower supply than the manual VCCx (probe reading at 20 us, 50 C)")
    for v, vd in ((5.0, 3.3), (3.3, 2.5), (3.3, 1.8), (2.5, 1.8), (1.8, 1.2)):
        for rd in (None, 4.7e3):
            p = probe(ng, v, 1e-6, 50e-12, rd, 50, vd)["pct20"]
            e = ADC_ERR / v * 100
            print(f"  VCCx {v:.1f} V, DUT {vd:.1f} V, DUT pull-up {'none' if rd is None else '4.7k'}: {p:.0f} %  -> "
                  f"{'refused' if p + e < TH * 100 else 'NOT reliably refused'}")

    with ALLOWED.open(newline="") as f:
        combos = [{k: float(v) if k != "far_low_ok" else v for k, v in r.items()} for r in csv.DictReader(f)]
    c5 = []
    for dead, rcol in (("a", "rpb_ohm"), ("b", "rpa_ohm")):
        for va, vb, rb in sorted({(c["vcca_V"], c["vccb_V"], c[rcol]) for c in combos}):
            c5 += [through_translator(ng, dead, va, vb, x, rd, rl) for x in (None, rb)
                   for rd in (1e3, 2.2e3, 4.7e3, 10e3) for rl in (100, 10e3, 1e6)]
    save("sim4c_translator.csv", c5)
    print(f"\nC5: {len(c5)} cases. Board pull-ups of the unpowered side are off, translator is on")
    for dead in "ab":
        for name, sel in (("live DUT pull-up only", lambda r: not r["rboard"]), ("plus board pull-up on the live side", lambda r: r["rboard"])):
            for rd in (1e3, 4.7e3):
                w = max((r for r in c5 if r["dead"] == dead and sel(r) and r["rdut"] == rd), key=lambda r: r["i_line_ma"])
                print(f"  side {dead.upper()} unpowered, {name}, {rd / 1e3:.1f}k: {w['i_line_ma']:.2f} mA per line "
                      f"(VCCA {w['va']}, VCCB {w['vb']}; live bus at {w['live_bus']:.2f} V)")
        print(f"  side {dead.upper()} unpowered: rail lifted to at most {max(r['rail'] for r in c5 if r['dead'] == dead):.2f} V")


if __name__ == "__main__":
    main()
