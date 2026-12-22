"""SIM-8 parts check: LTC6269 offset over temperature and MAX962 package choice.

Corrects run_sim8_candidates.py, which used the 25 C LTC6269 limit (+-1.0 mV) as if it covered the
whole temperature range. LTC6269 datasheet, 3.3 V table:
    VCM = 1.0 V (PNP input stage)  +-0.7 mV at 25 C, +-2.5 mV over temperature
    VCM = 2.3 V (NPN input stage)  +-1.0 mV at 25 C, +-4.5 mV over temperature
    drift 4 uV/C typical (no limit given)
MAX962 datasheet Vos: SO-8 +-1.5 mV at 25 C / +-2.0 mV over temperature; uMAX-8 +-1.5 / +-4.5 mV.
The 0.5 mV PSRR allowance for 3.3 V operation is kept from run_sim8_candidates.py.

The op-amp offset is applied per threshold: common sign while both thresholds use the PNP stage,
independent signs if the 70 % threshold can reach the stage change (1.6 .. 1.9 V).
Everything else (edge shapes, Q, hysteresis, skew, timer tick, SIM-3A, 3 sigma noise) is unchanged.

Usage:  python -u run_sim8_parts.py      (needs results/sim8_noise.csv from run_sim8.py)
"""
from __future__ import annotations

import csv
import math

import run_sim8 as m
import run_sim8_candidates as cand

STAGE_CHANGE_MIN = 1.6                # V, lowest input level that may already use the NPN stage
BASE = dict(hys=(2.0, 5.0), q=(7.5, 20.0), skew=0.3)
# name: (comparator Vos incl. PSRR, op-amp Vos PNP stage, op-amp Vos NPN stage) [mV]
CASES = {
    "SO-8, op-amp 1.0 mV (old assumption)": (2.5, 1.0, 1.0),
    "SO-8, 25 C limits": (2.0, 0.7, 1.0),
    "SO-8, 25 C limits + typ drift x 60 C": (2.5, 0.94, 1.24),
    "SO-8, full-temperature limits": (2.5, 2.5, 4.5),
    # + 0.5 mV threshold-buffer offset (spec 5.2: comparator + buffer <= 3 mV); 0..50 C = 25 K rise
    "SO-8 + buffer 0.5 mV, 25 C limits + typ drift to 50 C": (3.0, 0.8, 1.1),
    "SO-8 + buffer 0.5 mV, full-temperature limits": (3.0, 2.5, 4.5),
    "uMAX, op-amp 1.0 mV": (5.0, 1.0, 1.0),
    "uMAX, full-temperature limits": (5.0, 2.5, 4.5),
}


def worst_error(vcc: float, tr: float, vos: float, op_p: float, op_n: float) -> tuple[float, float]:
    """Worst |error| [ns] over edge shapes and the true edge time."""
    worst, true_at = 0.0, tr
    lo, hi = m.K * 0.3 * vcc, m.K * 0.7 * vcc
    if hi < STAGE_CHANGE_MIN:         # both thresholds in the PNP stage: common shift
        offsets = [(s * op_p, s * op_p) for s in (-1, 1)]
    else:                             # 70 % threshold may use the NPN stage: independent
        offsets = [(a * op_p, b * max(op_p, op_n)) for a in (-1, 1) for b in (-1, 1)]
    for shape in m.SHAPES:
        rising = shape.endswith("rise")
        t, dt = m.make_grid(shape, tr)
        s = m.K * vcc * m.edge(shape, tr, t, lag=True)
        t30, t70 = m.true_times(shape, tr)
        true, sgn = abs(t70 - t30), (1.0 if rising else -1.0)

        def times(p: float, off: float) -> list[float]:
            nom = m.K * p * vcc + off * 1e-3
            div = m.K * p * vcc * (1 - p) * 2 * m.DIV_TOL
            return [m.fire_time(t, dt, s, nom + sv * (vos * 1e-3 + div)
                                + (h / 2e3) * (1 if rising else -1), rising, q)
                    for sv in (-1, 1) for h in BASE["hys"] for q in BASE["q"]]

        for o30, o70 in offsets:
            a30, a70 = times(0.3, o30), times(0.7, o70)
            meas = [sgn * (y - x) for x in a30 for y in a70]
            e = max(abs(max(meas) + BASE["skew"] - true), abs(min(meas) - BASE["skew"] - true))
            if e > worst:
                worst, true_at = e, true
    return worst, true_at


def main() -> None:
    noise = {(float(r["vcc"]), float(r["tr_ns"])): float(r["tr_std_ns"])
             for r in csv.DictReader(open(m.OUT / "sim8_noise.csv"))
             if float(r["sigma_mv"]) == 1.0 and float(r["hys_mv"]) == 5.0}
    s3, rows = m.sim3a_worst(), []
    for name, (vos, op_p, op_n) in CASES.items():
        print(f"\n== MAX962 {name}: comparator {vos} mV, op-amp {op_p}/{op_n} mV ==")
        for vcc in m.VCC_LIST:
            tier = next(p for v, p in cand.SPEC_TIERS if vcc >= v)
            need = -math.inf
            for tr in m.TR_LIST:
                if tr < 50:
                    continue
                e, true = worst_error(vcc, tr, vos, op_p, op_n)
                total = e + cand.TICK + m.interp_sim3a(s3, true) + 3 * noise.get((vcc, tr), 0.0)
                need = max(need, (total - 10) / true * 100)
            rows.append(dict(case=name, vcc=vcc, tier_pct=tier, need_pct=round(need, 2),
                             ok=need <= tier))
            print(f"  VCC {vcc} V: need {need:.1f} %, tier {tier:g} %  {'OK' if need <= tier else 'OVER'}")
    path = m.OUT / "sim8_parts.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote results/{path.name}")


if __name__ == "__main__":
    main()
