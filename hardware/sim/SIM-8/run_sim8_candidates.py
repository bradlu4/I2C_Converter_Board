"""SIM-8 candidate check: re-run the deterministic worst case with real comparator datasheet values.

Reuses the edge / comparator model of run_sim8.py (same buffer lag, divider, timer tick, SIM-3A
worst case at |m| <= 3 %). Per comparator, hysteresis and integrator charge are taken at their
datasheet extremes independently (worst combination), offset at +-Vos(max, full temperature).

Integrator charge Q (overdrive dispersion) is fitted from the datasheet propagation delay at two
overdrives:  tpd(OD) = t0 + Q / OD  ->  Q = (tpd1 - tpd2) / (1/OD1 - 1/OD2).

Single-edge requirement (spec 3.7, Q-18) also adds 3 sigma noise jitter from results/sim8_noise.csv
at the nearest simulated hysteresis (jitter barely depends on hysteresis).

Also includes the buffer op-amp offset (OPAMPS / COMBOS).

Usage:  python -u run_sim8_candidates.py      (needs results/sim8_noise.csv from run_sim8.py)
"""
from __future__ import annotations

import csv
import math

import run_sim8 as m

TICK = 10.0 / 3.0                     # ns, 300 MHz timer (Q-8 confirmed)
SPEC_TIERS = [(4.5, 5.0), (3.0, 6.0), (2.2, 7.0), (1.6, 8.0), (0.0, 10.0)]   # (VCC >=, % ) + 10 ns
SIGMA_LIST = [0.5, 1.0]               # mV rms at the comparator input

# name: Vos max over temperature [mV] (+ PSRR allowance), hysteresis (min, max) [mV],
#       Q (min, max) [mV*ns], channel skew [ns]. Sources: datasheets cited in the README.
CANDIDATES = {
    # MAX962 SO-8: Vos +-2.0 mV over temp at 5 V, +0.5 mV for 3.3 V (PSRR); hysteresis 3.5 mV typ,
    # no min/max given -> 2..5 mV assumed; tpd 4.5 typ / 7.0 max at 5 mV OD (vs trip point),
    # no second overdrive in the table -> Q fitted assuming t0 = 3 ns: 7.5 .. 20 mV*ns.
    "MAX962 (SO-8)": dict(vos=2.5, hys=(2.0, 5.0), q=(7.5, 20.0), skew=0.3),
    # LT1720: Vos 4.5 mV over temp; hysteresis 2..7 mV; tpd 7 ns @5 mV, 4.5 ns @20 mV (typ) -> Q 16.7;
    # max 10 / 6.5 ns -> Q 23.3.
    "LT1720": dict(vos=4.5, hys=(2.0, 7.0), q=(16.7, 23.3), skew=1.0),
    # TLV3602: Vos +-5 mV (-40..125 C); hysteresis 1.5..5 mV; dispersion 0.6 ns from 10 to 125 mV OD
    # -> Q = 0.6 / (1/10 - 1/125) = 6.5 mV*ns (typ; x2 margin for max); skew 24 ps typ -> 0.1 ns.
    "TLV3602": dict(vos=5.0, hys=(1.5, 5.0), q=(6.5, 13.0), skew=0.1),
    # Same TLV3602 with power-up offset calibration leaving +-1 mV residual (not in the spec yet).
    "TLV3602 + offset cal (1 mV)": dict(vos=1.0, hys=(1.5, 5.0), q=(6.5, 13.0), skew=0.1),
}

# Buffer op-amp offset adds to both thresholds. While both thresholds sit in the same input stage it
# is a common shift (same sign at 30 % and 70 %); if the input-stage transition region can fall
# between the two thresholds, the 30 % and 70 % offsets are taken as independent (worst case).
# trans = (low, high) [V] of the possible transition region at the comparator input, 3.3 V supply.
OPAMPS = {
    "ideal": dict(vos=0.0, trans=None),
    # OPA4354: Vos +-10 mV (-40..125 C); N/P transition (V+)-2.0 .. (V+)-0.4 V incl. process -> 1.3..2.9 V
    "OPA4354": dict(vos=10.0, trans=(1.3, 2.9)),
    # LTC6269: Vos +-1.0 mV max (both stages trimmed); stage change near V+ - 1.55 V = 1.75 V
    "LTC6269": dict(vos=1.0, trans=(1.6, 1.9)),
}
COMBOS = [("MAX962 (SO-8)", "ideal"), ("MAX962 (SO-8)", "OPA4354"), ("MAX962 (SO-8)", "LTC6269"),
          ("TLV3602", "LTC6269"), ("LT1720", "LTC6269")]


def worst_error(vcc: float, tr: float, c: dict, op: dict) -> tuple[float, float]:
    """Worst |error| [ns] over shapes (no quantization / SIM-3A), and the true edge time."""
    worst, true_at = 0.0, tr
    for shape in m.SHAPES:
        rising = shape.endswith("rise")
        t, dt = m.make_grid(shape, tr)
        s = m.K * vcc * m.edge(shape, tr, t, lag=True)
        t30, t70 = m.true_times(shape, tr)
        true = abs(t70 - t30)
        sgn = 1.0 if rising else -1.0

        lo, hi = m.K * 0.3 * vcc, m.K * 0.7 * vcc
        straddle = op["trans"] is not None and op["trans"][0] < hi and op["trans"][1] > lo
        op_signs = [(a, b) for a in (-1, 1) for b in (-1, 1)] if straddle else [(1, 1), (-1, -1)]

        def times(p: float, so: int) -> list[float]:
            nom = m.K * p * vcc + so * op["vos"] * 1e-3
            div = m.K * p * vcc * (1 - p) * 2 * m.DIV_TOL
            out = []
            for sv in (-1, 1):
                for h in c["hys"]:
                    lvl = nom + sv * (c["vos"] * 1e-3 + div) + (h / 2e3) * (1 if rising else -1)
                    for q in c["q"]:
                        # fire_time adds the fixed TPD; it cancels in the difference
                        out.append(m.fire_time(t, dt, s, lvl, rising, q))
            return out

        e = 0.0
        for s30, s70 in op_signs:
            a30, a70 = times(0.3, s30), times(0.7, s70)
            meas = [sgn * (x70 - x30) for x30 in a30 for x70 in a70]
            e = max(e, abs(max(meas) + c["skew"] - true), abs(min(meas) - c["skew"] - true))
        if e > worst:
            worst, true_at = e, true
    return worst, true_at


def main() -> None:
    noise = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(m.OUT / "sim8_noise.csv"))]
    s3 = m.sim3a_worst()
    rows = []
    for name, opn in COMBOS:
        c, op = CANDIDATES[name], OPAMPS[opn]
        print(f"\n== {name} + op-amp {opn}: Vos {c['vos']} mV, hysteresis {c['hys']} mV, Q {c['q']} mV*ns,"
              f" op-amp Vos {op['vos']} mV ==")
        for vcc in m.VCC_LIST:
            tier = next(p for v, p in SPEC_TIERS if vcc >= v)
            cells, ok = [], True
            for tr in m.TR_LIST:
                if tr < 50:
                    continue
                e, true = worst_error(vcc, tr, c, op)
                det = e + TICK + m.interp_sim3a(s3, true)
                need = [(det - 10) / true * 100]
                for sg in SIGMA_LIST:
                    j = [r["tr_std_ns"] for r in noise if r["vcc"] == vcc and r["tr_ns"] == tr
                         and r["sigma_mv"] == sg and r["hys_mv"] == 5.0]
                    need.append((det + 3 * j[0] - 10) / true * 100 if j else float("nan"))
                rows.append(dict(part=name, opamp=opn, vcc=vcc, tr_ns=tr, tier_pct=tier, err_comp_ns=round(e, 2),
                                 need_det_pct=round(need[0], 2), need_s05_pct=round(need[1], 2),
                                 need_s10_pct=round(need[2], 2)))
                worst_need = max(x for x in need if not math.isnan(x))
                ok &= worst_need <= tier
                cells.append(f"tr{tr}: {need[0]:.1f}/{need[2]:.1f}" if not math.isnan(need[2])
                             else f"tr{tr}: {need[0]:.1f}/-")
            print(f"  VCC {vcc} V (tier {tier:g} %): " + "  ".join(cells) + ("  OK" if ok else "  OVER"))
    path = m.OUT / "sim8_candidates.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote results/{path.name} ({len(rows)} rows); cells = needed % deterministic / single-edge sigma 1 mV")


if __name__ == "__main__":
    main()
