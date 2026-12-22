"""SIM-8 divider check: tr / tf budget with the threshold divider as drawn on schematic page 3b.

run_sim8_track.py treats each threshold as an independent divider from K x V (relative error
(1 - p) x 2 x tolerance, p = 0.3 / 0.7). The board divides V itself down to 0.15 V and 0.35 V with one
string 13k / 2k + 2k / 3k, so a single tap error is larger, but both taps share the string and their
errors are correlated. This script takes every +-tolerance combination of the four resistors.

Everything else (edges, MAX962 / LTC6269 extremes, buffer offset, timer tick, SIM-3A, 3 sigma jitter)
is the same as run_sim8_track.py part D. Resistor tolerance cases: 0.1 % alone, and 0.1 % plus 10 or
25 ppm/K over 25 K with every resistor drifting in its worst direction.

Usage:  python -u run_sim8_divider.py      (needs results/sim8_noise.csv; about 20 s)
"""
from __future__ import annotations

import itertools
import math
from concurrent.futures import ProcessPoolExecutor

import run_sim8 as m
import run_sim8_candidates as c
import run_sim8_track as trk

STRING = (13.0, 2.0, 2.0, 3.0)                  # kohm, top to bottom
TOLS = {"0.1%": 1e-3, "0.1% + 10 ppm/K x 25 K": 1e-3 + 10e-6 * 25,
        "0.1% + 25 ppm/K x 25 K": 1e-3 + 25e-6 * 25}
BUF = (0.22, 0.45, 0.5)                         # mV: buffer alone, plus switch leakage, spec limit
# LTC6269 offset [mV] (PNP stage, NPN stage): value used for the tiers, and the full-temperature limits
OPAMP = {"1.0 mV": (1.0, 1.0), "full-temperature limits": (2.5, 4.5)}


def taps(tol: float) -> list[tuple[float, float]]:
    """(30 %, 70 %) tap ratios for all resistor corner combinations, without duplicates."""
    out = set()
    for signs in itertools.product((-1, 1), repeat=4):
        r = [v * (1 + s * tol) for v, s in zip(STRING, signs)]
        out.add((round(r[3] / sum(r), 9), round((r[1] + r[2] + r[3]) / sum(r), 9)))
    return sorted(out)


def error_ns(vcc: float, tr: float, buf_mv: float, tol: float, op: tuple[float, float]) -> float:
    """Worst |measured - true| [ns] over edge shapes; excludes quantization and SIM-3A."""
    worst = 0.0
    cmp_, opa = trk.CMP, trk.OPA
    straddle = opa["trans"][0] < m.K * 0.7 * vcc and opa["trans"][1] > m.K * 0.3 * vcc
    # above the stage change the 70 % threshold sees the larger limit, with an independent sign
    shifts = ([(a * op[0], b * max(op)) for a in (-1, 1) for b in (-1, 1)] if straddle
              else [(op[0], op[0]), (-op[0], -op[0])])
    for shape in m.SHAPES:
        rising = shape.endswith("rise")
        t, dt = m.make_grid(shape, tr, trk.N_GRID)
        s = m.K * vcc * m.edge(shape, tr, t, lag=True)
        t30, t70 = m.true_times(shape, tr)
        true, sgn = abs(t70 - t30), (1.0 if rising else -1.0)
        cache: dict[tuple[float, float], list[float]] = {}

        def times(ratio: float, vop: float) -> list[float]:
            if (ratio, vop) not in cache:
                cache[ratio, vop] = [
                    m.fire_time(t, dt, s, ratio * vcc + (vop + sv * (cmp_["vos"] + buf_mv)) * 1e-3
                                + (h / 2e3) * (1 if rising else -1), rising, q)
                    for sv in (-1, 1) for h in cmp_["hys"] for q in cmp_["q"]]
            return cache[ratio, vop]

        for lo, hi in taps(tol):
            for v30, v70 in shifts:
                meas = [sgn * (b - a) for a in times(lo, v30) for b in times(hi, v70)]
                worst = max(worst, abs(max(meas) + cmp_["skew"] - true), abs(min(meas) - cmp_["skew"] - true))
    return worst


def case(vcc: float) -> list[dict]:
    noise, s3 = trk.load_inputs()
    tier = next(p for v, p in c.SPEC_TIERS if vcc >= v)
    rows = []
    cases = [(n, t, b, "1.0 mV") for n, t in TOLS.items() for b in BUF]
    cases.append(("0.1% + 10 ppm/K x 25 K", TOLS["0.1% + 10 ppm/K x 25 K"], 0.5, "full-temperature limits"))
    for name, tol, buf, amp in cases:
        need = []
        for tr in trk.TRS:
            j = [r["tr_std_ns"] for r in noise if r["vcc"] == vcc and r["tr_ns"] == tr
                 and r["sigma_mv"] == 1.0 and r["hys_mv"] == 5.0]
            e = error_ns(vcc, tr, buf, tol, OPAMP[amp]) + c.TICK + m.interp_sim3a(s3, tr) + (3 * j[0] if j else 0.0)
            need.append((e - 10) / tr * 100)
        rows.append(dict(vcc=vcc, tier_pct=tier, resistor=name, opamp=amp, buf_mv=buf, need_pct=round(float(max(need)), 2),
                         margin_pct=round(float(tier - max(need)), 2)))
    return rows


def main() -> None:
    lo, hi = zip(*taps(1e-3))
    print(f"tap errors at 0.1 %: 30 % tap {(min(lo) / .15 - 1) * 100:+.3f} .. {(max(lo) / .15 - 1) * 100:+.3f} %, "
          f"70 % tap {(min(hi) / .35 - 1) * 100:+.3f} .. {(max(hi) / .35 - 1) * 100:+.3f} %")
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(case, m.VCC_LIST) for r in part]
    for r in rows:
        print("  ", r)
    m.write_csv(m.OUT / "sim8_divider.csv", rows)


if __name__ == "__main__":
    main()
