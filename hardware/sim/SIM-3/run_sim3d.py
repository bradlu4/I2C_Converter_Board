"""SIM-3D: AFE buffer with the real comparator load and the negative rail (corrects S3B-2).

One MAX962 (dual) hangs on each buffer: 2 inputs x 3 pF typ (datasheet, no max) = 6 pF + trace.
SIM-3B computed the phase margin with V- = 0 V and limited the load to 5 pF, which is not feasible.

A  loop gain / closed loop vs load, V- = -0.20 / -0.232 / -0.30 V, common mode, series resistor
B  bus edges 0 <-> 5.5 V (30-70 % time 10 and 30 ns): overshoot, lowest output, 30-70 % time error
   at the comparator pins relative to the attenuator node (5 V thresholds: 0.75 / 1.75 V)
C  ADC sampling kickback, 2.5 ADC clocks, with the negative rail

Rs = resistor between the buffer output and both comparator inputs. 1 pF of trace stays on the
buffer output when Rs is fitted; the remaining load is behind Rs.

Usage:  python -u run_sim3d.py [--keep] [--ltspice PATH]
"""
from __future__ import annotations

import argparse
import itertools
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_sim3b as b

b.WORK = b.OUT / "sim3d_work"
b.RUN_TIMEOUT = 110
VCC = 3.25                              # lower limit of the 3.3 V rail (Q-19)
VEE = -0.232                            # AFE_VEE nominal (Q-21)
LOADS = [2, 5, 6, 7, 8, 10, 12, 15]     # pF, comparator inputs + trace


def base(cc_pf: float, vee: float, rs: float) -> str:
    """Attenuator, supplies, ADC RC and the comparator load; the comparator pins are node 'cmp'."""
    if rs:
        return (b.header(VCC, 1e-12, vee)
                + f"Rs out cmp {rs}\nCc cmp 0 {cc_pf - 1:g}p\n")
    return b.header(VCC, cc_pf * 1e-12, vee) + "Rs out cmp 1m\n"


def loop(cc: float, vee: float, vcm: float, rs: float) -> str:
    return base(cc, vee, rs) + f"""Vbus bus 0 {2 * vcm}
XU1 node fb vcc vee out vcc LTC6268
Vinj fb out 0 AC 1
.ac dec 100 1Meg 3G
.meas AC ugf WHEN mag(V(out)/V(fb))=1
.meas AC phT FIND ph(-V(out)/V(fb)) WHEN mag(V(out)/V(fb))=1
.end
"""


def closed(cc: float, vee: float, vcm: float, rs: float) -> str:
    return base(cc, vee, rs) + f"""Vbus bus 0 {2 * vcm} AC 1
XU1 node out vcc vee out vcc LTC6268
.ac dec 100 1Meg 3G
.meas AC f3db WHEN mag(V(cmp))=0.35355 FALL=1
.meas AC gpk MAX mag(V(cmp))
.end
"""


def edge(cc: float, vee: float, tr: float, rs: float) -> str:
    full = tr / 0.4
    t2 = 0.5e-6 + full + 0.5e-6
    end = t2 + full + 0.5e-6
    meas = "".join(f".meas TRAN {n}{d}{p} WHEN V({s})={v} {e}=1\n"
                   for n, s in (("n", "node"), ("c", "cmp"))
                   for d, e in (("r", "RISE"), ("f", "FALL"))
                   for p, v in (("30", 0.75), ("70", 1.75)))
    return base(cc, vee, rs) + f"""Vbus bus 0 PULSE(0 5.5 0.5u {full:.5g} {full:.5g} 0.5u 1)
XU1 node out vcc vee out vcc LTC6268
.tran 0 {end:.6g} 0 0.05n
.meas TRAN vmax MAX V(cmp)
.meas TRAN vhi FIND V(cmp) AT={t2 - 10e-9:.6g}
.meas TRAN vmin MIN V(cmp) FROM {t2:.6g} TO {end:.6g}
{meas}.end
"""


def kick(cc: float, vcm: float) -> str:
    text = b.net_kick(VCC, vcm, cc * 1e-12, 100.0, b.TS_LIST[0])
    assert "V2 vee 0 0.0\n" in text
    return text.replace("V2 vee 0 0.0\n", f"V2 vee 0 {VEE}\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ltspice", type=Path, default=b.LTSPICE)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    b.WORK.mkdir(parents=True, exist_ok=True)

    ac = [(c, VEE, 1.0, 0) for c in LOADS]
    ac += [(c, v, m, 0) for c, v, m in itertools.product((6, 8, 10), (0.0, -0.20, VEE, -0.30), (0.1, 1.0, 2.75))
           if (v, m) != (VEE, 1.0)]
    ac += [(c, VEE, 1.0, r) for c, r in itertools.product((6, 8, 10, 15), (10, 22, 47))]
    ed = [(c, VEE, t, r) for c, t, r in itertools.product((5, 6, 8, 10, 15), (10e-9, 30e-9), (0, 22))]
    kk = list(itertools.product((5, 8, 10), (0.3, 2.75)))
    jobs = {("loop", *p): loop(*p) for p in ac} | {("cl", *p): closed(*p) for p in ac}
    jobs |= {("edge", *p): edge(*p) for p in ed} | {("kick", *p): kick(*p) for p in kk}

    def go(item):
        key, text = item
        name = "_".join(f"{x:g}" if not isinstance(x, str) else x for x in key).replace(".", "p")
        try:
            return key, b.run(args.ltspice, name, text)
        except Exception as exc:                # report, keep the other cases
            print(f"FAILED {name}: {exc!r}"[:300], flush=True)
            return key, {}

    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(go, jobs.items()))

    rows = []
    for p in ac:
        a, c = res[("loop", *p)], res[("cl", *p)]
        ph = b.val(a.get("pht"), "real")
        rows.append(dict(load_pf=p[0], vee=p[1], vcm=p[2], rs=p[3],
                         ugf_mhz=round(b.val(a.get("ugf"), "at") / 1e6, 1),
                         pm_deg=round(180 + ((ph + 180) % 360 - 180), 1),
                         f3db_mhz=round(b.val(c.get("f3db"), "at") / 1e6, 1),
                         peak_db=round(b.val(c.get("gpk"), "db") + 6.0206, 2)))
    b.write_csv("sim3d_ac.csv", rows)
    for r in rows:
        print("  ", *r.values())
    rows = []
    for p in ed:
        r = res[("edge", *p)]
        t = {k: b.val(r.get(k), "at") * 1e9 for k in
             (n + d + q for n in "nc" for d in "rf" for q in ("30", "70"))}
        rows.append(dict(load_pf=p[0], tr_ns=round(p[2] * 1e9), rs=p[3],
                         over_mv=round((b.val(r.get("vmax")) - b.val(r.get("vhi"))) * 1e3, 1),
                         vmin_mv=round(b.val(r.get("vmin")) * 1e3, 1),
                         delay30_ns=round(t["cr30"] - t["nr30"], 3), delay70_ns=round(t["cr70"] - t["nr70"], 3),
                         tr_err_ns=round((t["cr70"] - t["cr30"]) - (t["nr70"] - t["nr30"]), 3),
                         tf_err_ns=round((t["cf30"] - t["cf70"]) - (t["nf30"] - t["nf70"]), 3)))
    b.write_csv("sim3d_edge.csv", rows)
    for r in rows:
        print("  ", *r.values())
    rows = []
    for p in kk:
        r = res[("kick", *p)]
        rows.append(dict(load_pf=p[0], vcm=p[1],
                         err_lsb=round((b.val(r.get("vcs")) - b.val(r.get("vref"))) / b.LSB, 2),
                         cmp_disturb_mv=round(b.val(r.get("dout")) * 1e3, 2)))
    b.write_csv("sim3d_kick.csv", rows)
    for r in rows:
        print("  ", *r.values())
    if not args.keep:
        shutil.rmtree(b.WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
