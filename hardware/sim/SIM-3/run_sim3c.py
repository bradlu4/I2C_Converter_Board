"""SIM-3C: AFE negative rail (AFE_VEE, about -0.23 V) and comparator threshold buffer.

Tests (vendor models are referenced from the local LTspice library, NOT copied into the repo):
  A  LTC6268 on one bus channel: negative rail current and output recovery vs the rail voltage,
     plus a rejected shortcut (single supply + output pull-down resistor to a negative voltage)
  B  Full rail: charge pump (behavioural: source + output resistance + 2 MHz ripple) -> LT3090 ->
     4 x LTC6268 with all four bus lines switching together; worst supply current added as a sink
  C  Start-up with the +3.3 V rail up 2 ms before the charge pump, with/without a Schottky clamp
  D  Threshold buffer: behavioural op amp (GBW 5.5 MHz, Ro 150 ohm = OPA4376 datasheet values),
     phase margin and threshold error while the comparator bias current toggles

Usage:  python -u run_sim3c.py [--keep] [--ltspice PATH]
"""
from __future__ import annotations

import argparse
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_sim3b as b  # noqa: E402  (shared netlist header, LTspice runner and .meas parser)

WORK = b.OUT / "sim3c_work"
JOBS = 4                                # parallel LTspice processes

VEE_LIST = [0.0, -0.025, -0.05, -0.1, -0.2, -0.23, -0.3]
PULLDOWN = [(-3.3, 1e3), (-1.5, 1.5e3), (-0.23, 220.0)]     # (V, ohm)
RSET = 4.64e3                           # LT3090 SET resistor: 50 uA x 4.64 k = 0.232 V
I_TYP, I_MAX = 16.5e-3, 23e-3           # LTC6268 supply current per amplifier (typ / max over temp)
IB_STEP = 60e-6                         # 2 comparators x 2 x IB(max 15 uA): datasheet upper bound


def net_vee(vee: float, extra: str = "") -> str:
    """Bus 0 -> 5.5 V -> 0 (tr 30 ns): rail current and rising-edge delay at the 0.18 V threshold."""
    return b.header(3.3, 5e-12, vee) + extra + """Vbus bus 0 PULSE(0 5.5 3u 75n 75n 4u 10u)
XU1 node out vcc vee out vcc LTC6268
.tran 0 9u 0 0.5n
.meas TRAN vlow FIND V(out) AT=2.9u
.meas TRAN tn WHEN V(node)=0.18 RISE=1
.meas TRAN to WHEN V(out)=0.18 RISE=1
.meas TRAN idc FIND I(V2) AT=2.9u
.meas TRAN ipk MAX I(V2) FROM 2.9u TO 9u
.end
"""


def rail(ramp: str, rout: float, ripple: float, clamp: bool, cset: float = 0.1e-6) -> str:
    """Charge pump equivalent (ramped source, 2 MHz ripple from 400 us) + LT3090 at about -0.23 V."""
    return f""".lib LT3090.sub
Vpump vp0 0 {ramp}
Vrip vn0 vp0 SINE(0 {ripple / 2} 2Meg 400u)
Rpump vn0 vn1 {rout}
Cpump vn 0 10u Rser=5m
Vsns vn1 vn 0
XREG vn nc_reg ilim vn 0 vn set 0 vee LT3090
Rlim ilim vn 40k
Rset set 0 {RSET}
Cset set 0 {cset:.4g}
Cvee vee 0 10u Rser=5m
""" + ("""Dclamp vee 0 DSCH
.model DSCH D(Is=2u N=1.05 Rs=0.3 Cjo=100p)
""" if clamp else "")


def channels(edge: str) -> str:
    """Four AFE channels sharing vcc / vee, all driven by the same bus edge."""
    s = f"Vbus bus 0 {edge}\n"
    for k in range(4):
        s += f"""R1{k} bus n{k} {b.R1}
C1{k} bus n{k} {b.C1:.4g}
R2{k} n{k} 0 {b.R2}
C2{k} n{k} 0 {b.C2EXT:.4g}
XU{k} n{k} o{k} vcc vee o{k} vcc LTC6268
Cc{k} o{k} 0 5p
Ri{k} o{k} a{k} {b.RISO}
Ca{k} a{k} 0 {b.CADC:.4g}
"""
    return s


def net_rail(vpump: float, rout: float, ripple: float, iextra: float) -> str:
    """All supplies ramp from 0 (avoids the slow DC operating point search), then ripple is measured
    from 420 to 440 us and four simultaneous bus edges are applied from 450 us. Cset is reduced to
    10 nF only to shorten the settling time."""
    return "* SIM-3C rail\n.lib LTC6268.sub\nV1 vcc 0 PWL(0 0 10u 3.25)\n" + \
        rail(f"PWL(0 0 10u {vpump})", rout, ripple, True, 10e-9) + \
        channels("PULSE(0 5.5 450u 75n 75n 1.175u 2.5u)") + f"""Iextra vcc vee PWL(0 0 10u {iextra})
.tran 0 470u
.save V(vee) V(vn) V(n0) V(o0)
.meas TRAN vdc AVG V(vee) FROM 420u TO 440u
.meas TRAN rip PP V(vee) FROM 420u TO 440u
.meas TRAN vmin MIN V(vee) FROM 450u TO 470u
.meas TRAN vmax MAX V(vee) FROM 450u TO 470u
.meas TRAN orip PP V(o0) FROM 420u TO 440u
.meas TRAN vinr MAX V(vn) FROM 420u TO 470u
.meas TRAN tn WHEN V(n0)=0.18 RISE=2
.meas TRAN to WHEN V(o0)=0.18 RISE=2
.end
"""


def net_start(clamp: bool) -> str:
    """+3.3 V at 0.1 ms, charge pump from 2 ms to 2.2 ms."""
    return "* SIM-3C start-up\n.lib LTC6268.sub\nV1 vcc 0 PWL(0 0 0.1m 0 0.2m 3.3)\n" + \
        rail("PWL(0 0 2m 0 2.2m -2.1)", 0.1, 0, clamp) + channels("0") + """.tran 0 6m 0 1u
.meas TRAN vup MAX V(vee) FROM 0.1m TO 6m
.meas TRAN vdn MIN V(vee) FROM 0.1m TO 6m
.meas TRAN vend FIND V(vee) AT=5.9m
.meas TRAN omax MAX V(o0) FROM 0.3m TO 6m
.meas TRAN tok WHEN V(vee)=-0.2 FALL=1
.end
"""


BUF = {  # name: (Riso ohm, CL F, Rf ohm, Cf F); Rf = 0 -> feedback from the op amp output (plain buffer)
    "direct 10 nF": (0.01, 10e-9, 0, 0),
    "Rs 10 ohm + 10 nF (Rs outside loop)": (10, 10e-9, 0, 0),
    "Rs 10 ohm + 1 uF (Rs outside loop)": (10, 1e-6, 0, 0),
    "Rs 2.2 ohm + 2.2 uF (Rs outside loop)": (2.2, 2.2e-6, 0, 0),
    "Rs 2.2 ohm + 4.7 uF (Rs outside loop)": (2.2, 4.7e-6, 0, 0),
    "dual feedback 2.2 ohm / 4.7 uF, 10k / 2.2 nF": (2.2, 4.7e-6, 10e3, 2.2e-9),
}


def buf_core(riso: float, cl: float, rf: float, cf: float, fb_in: str) -> str:
    """Single-pole op amp (A0 120 dB, GBW 5.5 MHz, 2nd pole 15 MHz assumed) with Ro = 150 ohm."""
    fb = f"Rf th fbn {rf}\nCf oa fbn {cf:.4g}\n" if rf else "Rf oa fbn 1m\n"
    return f"""G1 0 g1 inp {fb_in} 1
Rg1 g1 0 1Meg
Cg1 g1 0 {1 / (2 * 3.14159265 * 5.5e6):.6g}
E2 g2 0 g1 0 1
Rp g2 g3 1k
Cp g3 0 {1 / (2 * 3.14159265 * 15e6 * 1e3):.4g}
E3 g4 0 g3 0 1
Ro g4 oa 150
Riso oa th {riso}
CL th 0 {cl:.4g}
{fb}"""


def net_buf_loop(p: tuple) -> str:
    return "* buffer loop gain\nVin inp 0 0.75\n" + buf_core(*p, "fbx") + """Vinj fbx fbn 0 AC 1
.ac dec 100 10 100Meg
.meas AC ugf WHEN mag(V(fbn)/V(fbx))=1 FALL=LAST
.meas AC pht FIND ph(-V(fbn)/V(fbx)) WHEN mag(V(fbn)/V(fbx))=1 FALL=LAST
.end
"""


def net_buf_step(p: tuple, period: float) -> str:
    return "* buffer load step\nVin inp 0 0.75\n" + buf_core(*p, "fbn") + f"""Ib th 0 PULSE(0 {IB_STEP} 200u 2n 2n {period / 2:.4g} {period:.4g})
.tran 0 600u 0 20n
.meas TRAN hi MAX V(th)-0.75 FROM 200u TO 600u
.meas TRAN lo MIN V(th)-0.75 FROM 200u TO 600u
.end
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ltspice", type=Path, default=b.LTSPICE)
    ap.add_argument("--keep", action="store_true", help="keep generated netlists and LTspice logs")
    args = ap.parse_args()
    b.WORK, b.RUN_TIMEOUT = WORK, 100
    WORK.mkdir(parents=True, exist_ok=True)

    jobs: dict[str, str] = {}
    for v in VEE_LIST:
        jobs[f"vee_{v}"] = net_vee(v)
    for v, r in PULLDOWN:
        jobs[f"pd_{v}_{r:g}"] = net_vee(0.0, f"Vn vn 0 {v}\nRpd out vn {r}\n")
    # LM27761 set to -2.1 V (regulated) and LM2776 (unregulated -3.3 V, 2.5 ohm); ripples are assumptions
    rails = {"LM27761 -2.1 V": (-2.1, 0.1, 5e-3), "LM2776 -3.3 V": (-3.3, 2.5, 50e-3)}
    for i, p in enumerate(rails.values()):
        for ix, iextra in enumerate((0.0, 4 * (I_MAX - I_TYP))):
            jobs[f"rail_{i}_{ix}"] = net_rail(*p, iextra)
    for c in (False, True):
        jobs[f"start_{int(c)}"] = net_start(c)
    for i, p in enumerate(BUF.values()):
        jobs[f"bufac_{i}"] = net_buf_loop(p)
        jobs[f"bufs_{i}"] = net_buf_step(p, 2.5e-6)         # 400 kHz clock line
        jobs[f"bufl_{i}"] = net_buf_step(p, 200e-6)         # long idle then change of state

    def go(item):
        try:
            return item[0], b.run(args.ltspice, *item)
        except Exception as exc:                            # report and keep the other cases
            print(f"FAILED {item[0]}: {exc!r}"[:300], flush=True)
            return item[0], {}

    with ThreadPoolExecutor(JOBS) as ex:
        res = dict(ex.map(go, jobs.items()))

    def g(job: str, meas: str, scale: float = 1.0, nd: int = 2, kind: str = "num") -> float:
        return round(b.val(res[job].get(meas), kind) * scale, nd)

    def delay(job: str) -> float:
        return round((b.val(res[job].get("to"), "at") - b.val(res[job].get("tn"), "at")) * 1e9, 2)

    rows = [dict(case=k, out_low_mv=g(k, "vlow", 1e3), rise_delay_ns=delay(k), ivee_dc_ma=g(k, "idc", 1e3),
                 ivee_peak_ma=g(k, "ipk", 1e3)) for k in jobs if k.startswith(("vee_", "pd_"))]
    b.write_csv("sim3c_vee.csv", rows)
    for r in rows:
        print(" ", r)

    rows = []
    for i, name in enumerate(rails):
        for ix in (0, 1):
            k = f"rail_{i}_{ix}"
            rows.append(dict(pump=name, load="typ 66 mA" if ix == 0 else "max 92 mA", vee_dc_mv=g(k, "vdc", 1e3),
                             vee_ripple_mvpp=g(k, "rip", 1e3, 3), vee_min_mv=g(k, "vmin", 1e3),
                             vee_max_mv=g(k, "vmax", 1e3), out_ripple_uvpp=g(k, "orip", 1e6, 1),
                             reg_in_max_v=g(k, "vinr", 1, 3), rise_delay_ns=delay(k)))
    b.write_csv("sim3c_rail.csv", rows)
    for r in rows:
        print(" ", r)

    rows = [dict(clamp=bool(c), vee_max_mv=g(f"start_{c}", "vup", 1e3), vee_min_mv=g(f"start_{c}", "vdn", 1e3),
                 vee_end_mv=g(f"start_{c}", "vend", 1e3), out_max_mv=g(f"start_{c}", "omax", 1e3),
                 t_vee_ok_ms=g(f"start_{c}", "tok", 1e3, 3, "at")) for c in (0, 1)]
    b.write_csv("sim3c_start.csv", rows)
    for r in rows:
        print(" ", r)

    rows = [dict(option=n, ugf_khz=g(f"bufac_{i}", "ugf", 1e-3, 1, "at"),
                 pm_deg=round(180 + b.val(res[f"bufac_{i}"].get("pht"), "real"), 1),
                 err_400khz_max_mv=g(f"bufs_{i}", "hi", 1e3, 3), err_400khz_min_mv=g(f"bufs_{i}", "lo", 1e3, 3),
                 err_slow_max_mv=g(f"bufl_{i}", "hi", 1e3, 3), err_slow_min_mv=g(f"bufl_{i}", "lo", 1e3, 3))
            for i, n in enumerate(BUF)]
    b.write_csv("sim3c_buffer.csv", rows)
    for r in rows:
        print(" ", r)

    if not args.keep:
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
