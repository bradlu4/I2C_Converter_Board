"""SIM-6: VCCA / VCCB adjustable supplies (LDO + DAC injected into the feedback node).

    Vout = Vfb * (1 + R1/R2 + R1/R3) - Vdac * R1/R3      (R1 OUT-FB, R2 FB-GND, R3 DAC-FB)

A  Static range, step size and worst-case corners: TLV76701 (0.8 V +-1 %) + MCP4728 (2.048 V, 12 bit)
B  tr error caused by VCCx != VIO: thresholds are ratios of VCCx, the bus swings to the DUT supply
C  Dynamics in LTspice. No TLV767 model is available locally, so the LT3060 vendor model (0.6 V
   reference, 100 mA) stands in with the resistors rescaled for the same output range.
   Start-up, DAC steps up / down (two bleed values), pull-up load switching, VCCA back-feed current.

Usage:  python -u run_sim6.py [--keep] [--ltspice PATH]
"""
from __future__ import annotations

import argparse
import itertools
import math
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "SIM-3"))
import run_sim3b as b  # noqa: E402  (shared LTspice runner and .meas parser)

b.OUT = HERE / "results"
b.WORK = b.OUT / "sim6_work"
b.RUN_TIMEOUT = 100

VFB, VFB_TOL = 0.8, 0.01                # TLV767 adjustable: 0.8 V, +-1 % over temperature
VREF_DAC, NBIT = (2.007, 2.048, 2.089), 12      # MCP4728 internal reference min / typ / max
DAC_OFF, DAC_GAIN = (0.0, 0.020), 0.0125        # MCP4728 offset error (V) and gain error
R_TOL = 0.001
RAILS = {  # name: (R1, R2, R3, required low, required high) incl. DUT supply tolerance of +-5 %
    "VCCA": (30.1e3, 13.3e3, 23.2e3, 1.2 * 0.95, 3.3 * 1.05),
    "VCCB": (30.1e3, 7.87e3, 15.8e3, 1.8 * 0.95, 5.0 * 1.05),
}
# Margin left by SIM-8 r3 (spec 3.7 tier minus the needed single-edge value), percentage points
SIM8_MARGIN = {1.2: 2.0, 1.8: 1.8, 2.5: 1.7, 3.3: 1.4, 5.0: 0.9}
COUT = 2.2e-6
RC_DAC = 100e-9                         # filter capacitor at the midpoint of R3


def vout(r1: float, r2: float, r3: float, vfb: float, vdac: float) -> float:
    return vfb * (1 + r1 / r2 + r1 / r3) - vdac * r1 / r3


def static() -> list[dict]:
    rows = []
    for name, (r1, r2, r3, lo, hi) in RAILS.items():
        top, bottom = [], []
        for s1, s2, s3, sv, vr, off, sg in itertools.product(
                (-1, 1), (-1, 1), (-1, 1), (-1, 1), VREF_DAC, DAC_OFF, (-1, 1)):
            r = (r1 * (1 + s1 * R_TOL), r2 * (1 + s2 * R_TOL), r3 * (1 + s3 * R_TOL), VFB * (1 + sv * VFB_TOL))
            top.append(vout(*r, off))
            bottom.append(vout(*r, off + vr * (1 + sg * DAC_GAIN)))
        rows.append(dict(rail=name, r1=r1, r2=r2, r3=r3, nom_min=round(vout(r1, r2, r3, VFB, 2.048), 3),
                         nom_max=round(vout(r1, r2, r3, VFB, 0), 3), worst_min=round(max(bottom), 3),
                         worst_max=round(min(top), 3), hw_limit_max=round(max(top), 3),
                         need_min=round(lo, 3), need_max=round(hi, 3),
                         ok=max(bottom) <= lo and min(top) >= hi,
                         step_mv=round(2.048 / 2 ** NBIT * r1 / r3 * 1e3, 3)))
    return rows


def tr_error(e: float) -> float:
    """Relative 30-70 % time error of an exponential edge when the thresholds are (1+e) too high."""
    f = lambda k: math.log((1 - 0.3 * k) / (1 - 0.7 * k))
    return f(1 + e) / f(1) - 1


def mismatch() -> list[dict]:
    rows = []
    for vcc, margin in SIM8_MARGIN.items():
        lo, hi = 0.0, 0.05              # bisection: largest mismatch that still fits the margin
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if max(abs(tr_error(mid)), abs(tr_error(-mid))) * 100 < margin else (lo, mid)
        rows.append(dict(vcc=vcc, margin_pct=margin, max_mismatch_pct=round(lo * 100, 3),
                         max_mismatch_mv=round(lo * vcc * 1e3, 1),
                         tr_err_at_1pct=round(tr_error(0.01) * 100, 2),
                         tr_err_at_interlock_pct=round(tr_error(max(0.05, 0.1 / vcc)) * 100, 1)))
    return rows


def scaled(name: str) -> tuple[float, float, float]:
    """R1, R2, R3 for the 0.6 V LT3060 that give the same output range as the TLV767 design."""
    r1, r2, r3 = RAILS[name][:3]
    top = VFB * (1 + r1 / r2 + r1 / r3)
    return r1, r1 / (top / 0.6 - 1 - r1 / r3), r3


def vdac_for(name: str, v: float) -> float:
    r1, r2, r3 = scaled(name)
    return (0.6 * (1 + r1 / r2 + r1 / r3) - v) * r3 / r1


def net(name: str, dac: str, bleed: float, load: str = "0", en: str = "3.3", tail: str = "") -> str:
    r1, r2, r3 = scaled(name)
    return f"""* SIM-6 {name}
.lib LT3060.sub
V6 v6 0 PWL(0 0 100u 6)
Ven en 0 {en}
Vdac dac 0 {dac}
R3a dac mid {r3 / 2:.6g}
Cf mid 0 {RC_DAC}
R3b mid fb {r3 / 2:.6g}
R1 out fb {r1:.6g}
R2 fb 0 {r2:.6g}
XU1 byp fb out nc1 v6 nc2 en 0 LT3060
Cb byp 0 10n
Cout out 0 {COUT} Rser=10m
Rbleed out 0 {bleed}
Iload out 0 {load}
{tail}
.end
"""


def cases() -> dict[str, str]:
    c = {}
    span = {"VCCA": (1.2, 3.3), "VCCB": (1.8, 5.0)}
    for n, (lo, hi) in span.items():
        dl, dh = vdac_for(n, lo), vdac_for(n, hi)
        for v, d in ((lo, dl), (hi, dh)):
            c[f"start_{n}_{v}"] = net(n, f"{d:.6g}", 4.7e3, en="PWL(0 0 2m 0 2.001m 3.3)", tail=f""".tran 0 30m 0 5u
.meas TRAN vmax MAX V(out) FROM 2m TO 30m
.meas TRAN vend FIND V(out) AT=29.9m
.meas TRAN ts WHEN V(out)={0.97 * v:.5g} RISE=1
""")
        c[f"up_{n}"] = net(n, f"PWL(0 {dl:.6g} 20m {dl:.6g} 20.01m {dh:.6g})", 4.7e3, tail=f""".tran 0 50m 0 5u
.meas TRAN vmax MAX V(out) FROM 20m TO 50m
.meas TRAN vend FIND V(out) AT=49.9m
.meas TRAN ts WHEN V(out)={0.997 * hi:.5g} CROSS=LAST
""")
        for bleed in (4.7e3, 47e3):
            c[f"down_{n}_{bleed:g}"] = net(n, f"PWL(0 {dh:.6g} 20m {dh:.6g} 20.01m {dl:.6g})", bleed,
                                          tail=f""".tran 0 500m 0 50u
.meas TRAN vmin MIN V(out) FROM 20m TO 500m
.meas TRAN vend FIND V(out) AT=499m
.meas TRAN ts WHEN V(out)={1.003 * lo:.5g} CROSS=LAST
""")
        for v, d in ((lo, dl), (hi, dh)):       # both lines low: pull-up current 3 mA, 400 kHz
            c[f"load_{n}_{v}"] = net(n, f"{d:.6g}", 4.7e3, load="PULSE(0 3m 20m 20n 20n 1.25u 2.5u)",
                                     tail=""".tran 0 20.3m 0 1u
.meas TRAN v0 FIND V(out) AT=19.9m
.meas TRAN vmax MAX V(out) FROM 20m TO 20.3m
.meas TRAN vmin MIN V(out) FROM 20m TO 20.3m
""")
    for bleed in (4.7e3, 47e3, 1e9):            # 18.3 uA back-feed through the PCA9306 bias path
        c[f"sink_{bleed:g}"] = net("VCCA", f"{vdac_for('VCCA', 1.2):.6g}", bleed, load="-18.3u",
                                   tail=".tran 0 1 0 1m\n.meas TRAN vend FIND V(out) AT=0.99\n")
    return c


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ltspice", type=Path, default=b.LTSPICE)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    b.WORK.mkdir(parents=True, exist_ok=True)
    for name, rows in (("sim6_static.csv", static()), ("sim6_mismatch.csv", mismatch())):
        b.write_csv(name, rows)
        for r in rows:
            print(" ", r)

    def go(item):
        try:
            return item[0], b.run(args.ltspice, *item)
        except Exception as exc:                # report and keep the other cases
            print(f"FAILED {item[0]}: {exc!r}"[:300], flush=True)
            return item[0], {}

    with ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(go, cases().items()))
    rows = []
    for k, r in res.items():
        row = dict(case=k)
        for m in ("v0", "vmax", "vmin", "vend"):
            row[m + "_v"] = round(b.val(r[m]), 5) if m in r else ""
        t0 = {"start": 2e-3, "up": 20e-3, "down": 20e-3}.get(k.split("_")[0], 0)
        row["settle_ms"] = round((b.val(r["ts"], "at") - t0) * 1e3, 3) if "ts" in r else ""
        rows.append(row)
        print(" ", row)
    b.write_csv("sim6_dynamic.csv", rows)
    if not args.keep:
        shutil.rmtree(b.WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
