"""SIM-8 tracking check (Q-23): tr / tf error when the comparator thresholds follow VCCx while the
bus swings to the DUT supply VIO_x = VCCx / (1 + e).

Same model and datasheet extremes as run_sim8_candidates.py (MAX962 SO-8 + LTC6269), but the
threshold levels are scaled by (1 + e). The true edge time stays the I2C definition: 30-70 % of VIO.

Part A  needed percentage (deterministic + 3 sigma jitter at 1 mV rms) versus e, and the largest |e|
        that still meets the spec 3.7 tier (linear interpolation on a 0.1 % grid)
Part B  error of the difference VCCx - VIO_x that the board can guarantee (worst-case sums)
Part C  bus level (VOL / VOH) accuracy budget at the ADC
Part D  thresholds taken from VIO_x itself (e = 0): needed percentage when the threshold buffer offset
        (Q-21: 0.22 mV calculated, 0.5 mV limit) is added to each comparator offset

Usage:  python -u run_sim8_track.py        (needs results/sim8_noise.csv; under a minute)
"""
from __future__ import annotations

import csv
import math

import numpy as np

import run_sim8 as m
import run_sim8_candidates as c

CMP, OPA = c.CANDIDATES["MAX962 (SO-8)"], c.OPAMPS["LTC6269"]
E_GRID = np.round(np.arange(-1.0, 1.01, 0.1), 2)        # %
TRS = [50, 100, 300, 1000]
N_GRID = 60_000                                         # time points per edge


def error_ns(vcc: float, tr: float, e_pct: float, buf_mv: float = 0.0) -> float:
    """Worst |measured - true| [ns] over edge shapes; excludes quantization and SIM-3A."""
    worst = 0.0
    scale = 1 + e_pct / 100
    for shape in m.SHAPES:
        rising = shape.endswith("rise")
        t, dt = m.make_grid(shape, tr, N_GRID)
        s = m.K * vcc * m.edge(shape, tr, t, lag=True)
        t30, t70 = m.true_times(shape, tr)
        true, sgn = abs(t70 - t30), (1.0 if rising else -1.0)
        lo, hi = m.K * 0.3 * vcc, m.K * 0.7 * vcc
        straddle = OPA["trans"][0] < hi and OPA["trans"][1] > lo
        signs = [(a, b) for a in (-1, 1) for b in (-1, 1)] if straddle else [(1, 1), (-1, -1)]

        def times(p: float, so: int) -> list[float]:
            nom = m.K * p * vcc * scale
            div = nom * (1 - p) * 2 * m.DIV_TOL
            return [m.fire_time(t, dt, s, nom + so * OPA["vos"] * 1e-3 + sv * ((CMP["vos"] + buf_mv) * 1e-3 + div)
                                + (h / 2e3) * (1 if rising else -1), rising, q)
                    for sv in (-1, 1) for h in CMP["hys"] for q in CMP["q"]]

        for s30, s70 in signs:
            a30, a70 = times(0.3, s30), times(0.7, s70)
            meas = [sgn * (x70 - x30) for x30 in a30 for x70 in a70]
            worst = max(worst, abs(max(meas) + CMP["skew"] - true), abs(min(meas) - CMP["skew"] - true))
    return worst


def needed(vcc: float, e: float, noise: list[dict], s3: dict, buf_mv: float = 0.0) -> float:
    """Percentage of the edge time needed on top of the 10 ns term, worst over edge times."""
    out = []
    for tr in TRS:
        j = [r["tr_std_ns"] for r in noise if r["vcc"] == vcc and r["tr_ns"] == tr
             and r["sigma_mv"] == 1.0 and r["hys_mv"] == 5.0]
        det = error_ns(vcc, tr, e, buf_mv) + c.TICK + m.interp_sim3a(s3, tr)
        if j:                               # jitter simulated at 50 / 300 / 1000 ns only
            det += 3 * j[0]
        out.append((det - 10) / tr * 100)
    return float(max(out))


def load_inputs() -> tuple[list[dict], dict]:
    with open(m.OUT / "sim8_noise.csv", encoding="utf-8") as fh:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)], m.sim3a_worst()


def part_a() -> None:
    noise, s3 = load_inputs()
    rows = []
    for vcc in m.VCC_LIST:
        tier = next(p for v, p in c.SPEC_TIERS if vcc >= v)
        need = np.array([needed(vcc, e, noise, s3) for e in E_GRID])

        def limit(sign: int, tiers: float) -> float:
            """First crossing of the tier when |e| grows from 0 (percent)."""
            idx = [i for i in np.argsort(abs(E_GRID), kind="stable") if sign * E_GRID[i] >= 0]
            for a, b in zip(idx, idx[1:]):
                if need[b] > tiers:
                    f = max(0.0, (tiers - need[a]) / (need[b] - need[a]))
                    return float(abs(E_GRID[a]) + f * 0.1)
            return 1.0

        i0 = int(np.argmin(abs(E_GRID)))
        emax = min(limit(1, tier), limit(-1, tier))
        emax1 = min(limit(1, tier + 1), limit(-1, tier + 1))
        rows.append(dict(vcc=vcc, tier_pct=tier, need_e0_pct=round(float(need[i0]), 2),
                         need_e03_pct=round(float(max(need[i0 - 3], need[i0 + 3])), 2),
                         need_e10_pct=round(float(max(need[0], need[-1])), 2),
                         emax_pct=round(emax, 3), emax_mv=round(emax * vcc * 10, 1),
                         emax_tier_plus1_pct=round(emax1, 3), emax_tier_plus1_mv=round(emax1 * vcc * 10, 1)))
        print("  ", rows[-1], flush=True)
    m.write_csv(m.OUT / "sim8_track.csv", rows)


# --- Part B: |VCCx - VIO_x| that can be guaranteed (worst-case sum) ---------------------------------
LSB_BUS = 3.3 / 4096 / 0.5 * 1e3        # mV at the rail, readback divider 0.5
DAC_STEP = {"VCCA": 0.65, "VCCB": 0.95} # mV (SIM-6)
LOAD_MV = 5.2                           # mV, worst VCCx excursion at 3 mA / 400 kHz (SIM-6, LT3060)


def part_b() -> None:
    rows = []
    for vcc in m.VCC_LIST:
        step = DAC_STEP["VCCA" if vcc < 1.8 else "VCCB"]
        base = step / 2 + LSB_BUS                       # trim step + 0.5 LSB on each of two readings
        tol = 0.5 * 4 * 0.001 * vcc * 1e3               # two 0.5 dividers, four 0.1 % resistors
        drift = {p: 0.5 * 4 * p * 1e-6 * 35 * vcc * 1e3 for p in (25, 10)}   # 25 -> 60 C
        rows.append(dict(vcc=vcc, trim_mv=round(base, 2), divider_tol_mv=round(tol, 2),
                         drift25_mv=round(drift[25], 2), drift10_mv=round(drift[10], 2), load_mv=LOAD_MV,
                         uncal_mv=round(base + tol + drift[25] + LOAD_MV, 1),
                         cal_mv=round(base + drift[10] + LOAD_MV, 1),
                         cal_filtered_mv=round(base + drift[10] + 0.5, 1)))
        print("  ", rows[-1])
    m.write_csv(m.OUT / "sim8_track_budget.csv", rows)


# --- Part C: VOL / VOH accuracy at the bus ----------------------------------------------------------
def part_c() -> None:
    lsb = LSB_BUS
    rows = []
    for v in (0.4, *m.VCC_LIST):
        ref1 = 0.01 * v * 1e3                           # VREF+ = 3.3 V rail, assumed +-1 %
        uncal = 12 * lsb + 2.0 + 0.001 * v * 1e3 + ref1 # ADC ET max, op-amp 1 mV x 2, attenuator 0.1 %
        # after 2-point calibration: INL 6.5 LSB max (DS14359 Table 109), offset drift 2 mV and
        # gain drift 0.2 % are assumptions
        cal = 6.5 * lsb + 2.0 + 0.002 * v * 1e3
        rows.append(dict(v_bus=v, uncal_mv=round(uncal, 1), cal_stream_mv=round(cal, 1),
                         cal_trigger_mv=round(cal + 19, 1), proposal_stream_mv=round(15 + 0.0025 * v * 1e3, 1)))
        print("  ", rows[-1])
    m.write_csv(m.OUT / "sim8_level_budget.csv", rows)


def part_d() -> None:
    noise, s3 = load_inputs()
    rows = []
    for vcc in m.VCC_LIST:
        tier = next(p for v, p in c.SPEC_TIERS if vcc >= v)
        rows.append(dict(vcc=vcc, tier_pct=tier) | {f"need_buf{b}_pct": round(needed(vcc, 0.0, noise, s3, b), 2)
                                                   for b in (0.0, 0.22, 0.5)})
        print("  ", rows[-1], flush=True)
    m.write_csv(m.OUT / "sim8_track_vio.csv", rows)


if __name__ == "__main__":
    for title, fn in (("A: needed % vs tracking error", part_a), ("B: tracking error budget", part_b),
                      ("C: level budget", part_c), ("D: thresholds from VIO_x", part_d)):
        print(f"== {title} ==")
        fn()
