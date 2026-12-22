"""SIM-8 re-run with vendor models: full timing chain in LTspice instead of the integrator model.

Chain (spec 5.2, Q-19, S3B-1):  bus edge -> compensated attenuator (k = 0.5, m = 0) -> LTC6268
buffer (3.25 V / -0.23 V rails) -> 2 x MAX962 (Maxim macromodel) with ideal threshold sources at
k x 0.3 x VCC and k x 0.7 x VCC (i.e. buffered thresholds; see SIM-3B test I for the divider
impedance problem). Measured tr/tf = difference of the two comparator output crossings, compared
with the true bus 30 %/70 % crossings.

The macromodel has no input offset and a fixed ~2 mV hysteresis. Offsets are therefore added as
threshold shifts: per case three runs (nominal, +1 mV at 30 %, +1 mV at 70 %) give the sensitivity
of the error to each threshold; the deterministic worst case is extrapolated linearly over
  comparator Vos +-2.5 mV (incl. 3.3 V PSRR) + divider 0.1 %   independent per comparator
  op-amp Vos +-1.0 mV   common, independent only if the LTC6269 stage change (1.6-1.9 V) lies
                        between the two thresholds
  extra hysteresis 0 .. +1.5 mV trip shift in the edge direction (datasheet 3.5 typ, assumed up to
                        5 mV total; the model already has 2 mV)
and checked by one direct run per VCC at the worst combination (tr 1000 ns exponential).
Then, as in run_sim8_candidates.py: + channel skew 0.3 ns + timer tick 3.33 ns + SIM-3A worst case
(|m| <= 3 %) and, for the single-edge requirement, + 3 sigma jitter (sim8_noise.csv, 1 mV rms).

Numerics: the macromodel's ideal diodes (N = 0.001) stall the default trapezoidal integration
and the gmin / source-stepping operating point search; see the comment at SOLVERS (pseudo-transient
OP + a conditioning edge before every measured edge, Gear integration).

Usage:  python -u run_sim8_max962.py [--max962 PATH] [--ltspice PATH]
"""
from __future__ import annotations

import argparse
import csv
import math
import shutil
import subprocess
import sys
from pathlib import Path

import run_sim8 as m

sys.path.insert(0, str(m.HERE.parent / "SIM-3"))
import run_sim3b as b  # noqa: E402  (LTspice runner, .meas parser)

TICK = 10.0 / 3.0
SPEC_TIERS = [(4.5, 5.0), (3.0, 6.0), (2.2, 7.0), (1.6, 8.0), (0.0, 10.0)]
TR_LIST = [50, 100, 300, 1000]
VOS_CMP, VOS_OP, HYS_EXTRA, SKEW = 2.5, 1.0, 1.5, 0.3      # mV, mV, mV trip shift, ns
OP_TRANS = (1.6, 1.9)                                      # V, LTC6269 input-stage change region
DELTA = 1.0                                                # mV, sensitivity step
WORK = m.OUT / "sim8_max962_work"


# Operating point: gmin / source stepping stall on this macromodel, so they are skipped and the
# pseudo-transient OP is used (fast, always converges). The OP can leave a comparator's internal
# hysteresis state on the wrong side; therefore every run first makes an opposite edge (20 ns) at
# 0.2 us so both comparators enter the measured edge in their physical state, then the measured
# edge starts at T0. If a run fails (singular matrix) or exceeds RUN_TIMEOUT, the next solver
# setting is tried (with the conditioning edge the OP state no longer matters).
SOLVERS = [".option ITL4=50 RELTOL=0.001 method=gear gminsteps=0 srcsteps=0",
           ".option ITL4=50 RELTOL=0.001 method=gear",
           ".option ITL4=50 RELTOL=0.001 gminsteps=0 srcsteps=0",
           ".option ITL4=50 RELTOL=0.001",
           ".option ITL4=50 RELTOL=0.0001 method=gear",
           ".option ITL4=50 RELTOL=0.001 method=gear"]
# per solver attempt: max-step factor and threshold jitter [mV] (jitter changes the result < 0.005 ns)
SOLVER_TWEAK = [(1.0, 0.0), (1.0, 0.0), (1.0, 0.0), (1.0, 0.0), (1.0, 0.0), (0.5, 0.01)]
T0 = 2e-6                                                  # s, start of the measured edge


def netlist(model: Path, vcc: float, tr: float, shape: str, d30: float, d70: float, solver: str = SOLVERS[0],
            step_factor: float = 1.0) -> str:
    """One measured edge after a conditioning edge; d30/d70 = threshold shifts [mV]."""
    rising = shape.endswith("rise")
    start, mid = (vcc, 0.0) if rising else (0.0, vcc)       # conditioning edge start -> mid
    # piecewise-linear source (behavioural if() sources ended some runs early without a message)
    pts = [(0.0, start), (0.2e-6, start), (0.22e-6, mid), (T0, mid)]
    if shape.startswith("exp"):
        tau = tr * 1e-9 / 0.8473                           # ln(0.7/0.3) = 0.8473
        stop = T0 + 1.6 * tau + 200e-9
        n = 400
        for k in range(1, n + 1):
            dt = 1.6 * tau * k / n
            v = vcc * (1 - math.exp(-dt / tau)) if rising else vcc * math.exp(-dt / tau)
            pts.append((T0 + dt, v))
    else:
        tf = tr * 1e-9 / 0.4
        pts.append((T0 + tf, vcc if rising else 0.0))
        stop = T0 + 0.8 * tf + 200e-9
    src = "Vbus bus 0 PWL(" + " ".join(f"{t:.9g} {v:.6g}" for t, v in pts) + ")"
    step = (0.05e-9 if tr <= 100 else 0.5e-9) * step_factor
    v30, v70 = m.K * 0.3 * vcc + d30 * 1e-3, m.K * 0.7 * vcc + d70 * 1e-3
    ed = "RISE" if rising else "FALL"
    return f"""* SIM-8 chain, {shape} tr {tr} ns VCC {vcc} V
.lib LTC6268.sub
.include "{model.as_posix()}"
{solver}
V1 vcc 0 3.25
V2 vee 0 {b.VEE_NEG}
Vcmp vcmp 0 3.3
{src}
R1 bus node 5.1Meg
C1 bus node 4p
R2 node 0 5.1Meg
C2 node 0 3.55p
XU1 node out vcc vee out vcc LTC6268
Ctr out 0 1p
Riso out adc 100
Cadc adc 0 330p
Vt30 t30 0 {v30:.6f}
Vt70 t70 0 {v70:.6f}
XC30 out t30 vcmp 0 0 q30 q30b max962
XC70 out t70 vcmp 0 0 q70 q70b max962
Cq30 q30 0 5p
Cq70 q70 0 5p
.tran 0 {stop:.6g} 0 {step:.3g}
.save V(bus) V(q30) V(q70)
.meas TRAN tb30 WHEN V(bus)={0.3*vcc:.6f} {ed}=1 TD={0.9*T0:g}
.meas TRAN tb70 WHEN V(bus)={0.7*vcc:.6f} {ed}=1 TD={0.9*T0:g}
.meas TRAN tq30 WHEN V(q30)=1.65 {ed}=1 TD={0.9*T0:g}
.meas TRAN tq70 WHEN V(q70)=1.65 {ed}=1 TD={0.9*T0:g}
.end
"""


def edge_error(lt: Path, model: Path, vcc: float, tr: float, shape: str, d30: float, d70: float,
               tag: str) -> tuple[float, float]:
    """(measured - true) [ns] and true 30-70 % time [ns] for one LTspice run."""
    for i, solver in enumerate(SOLVERS):
        sf, jit = SOLVER_TWEAK[i]
        try:
            r = b.run(lt, tag, netlist(model, vcc, tr, shape, d30 + jit, d70 + jit, solver, sf))
            missing = [k for k in ("tb30", "tb70", "tq30", "tq70") if k not in r]
            if missing:                                    # a run that ended early has no crossing
                raise KeyError(missing)
            break
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, KeyError):
            for ext in (".raw", ".op.raw"):
                (WORK / f"{tag}{ext}").unlink(missing_ok=True)
            print(f"  ({tag}: solver {i} failed, retrying)", flush=True)
    else:
        raise RuntimeError(f"{tag}: all solvers stalled")
    sgn = 1.0 if shape.endswith("rise") else -1.0
    g = lambda k: b.val(r.get(k), "at") * 1e9             # noqa: E731
    meas, true = sgn * (g("tq70") - g("tq30")), sgn * (g("tb70") - g("tb30"))
    SOLVER_USED[tag] = i
    return meas - true, true


SOLVER_USED: dict[str, int] = {}


def combos(vcc: float, rising: bool) -> list[tuple[float, float]]:
    """All (d30, d70) threshold-shift corners [mV] of the offset / hysteresis budget."""
    lo, hi = m.K * 0.3 * vcc, m.K * 0.7 * vcc
    straddle = OP_TRANS[0] < hi and OP_TRANS[1] > lo
    ops = [(a, c) for a in (-1, 1) for c in (-1, 1)] if straddle else [(1, 1), (-1, -1)]
    dv30 = VOS_CMP + m.K * 0.3 * vcc * 0.7 * 2 * m.DIV_TOL * 1e3
    dv70 = VOS_CMP + m.K * 0.7 * vcc * 0.3 * 2 * m.DIV_TOL * 1e3
    hd = 1.0 if rising else -1.0
    out = []
    for o30, o70 in ops:
        for s30 in (-1, 1):
            for s70 in (-1, 1):
                for hx in (0.0, HYS_EXTRA):
                    out.append((s30 * dv30 + o30 * VOS_OP + hd * hx, s70 * dv70 + o70 * VOS_OP + hd * hx))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ltspice", type=Path, default=b.LTSPICE)
    ap.add_argument("--max962", type=Path, default=b.MAX962)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    if not args.max962.exists():
        sys.exit(f"MAX962 model not found: {args.max962}")
    b.WORK = WORK
    b.RUN_TIMEOUT = 90
    WORK.mkdir(parents=True, exist_ok=True)

    noise = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(m.OUT / "sim8_noise.csv"))]
    s3 = m.sim3a_worst()
    rows, worst_case = [], {}
    for vcc in m.VCC_LIST:
        tier = next(p for v, p in SPEC_TIERS if vcc >= v)
        cells, ok = [], True
        for tr in TR_LIST:
            e_worst, e_nom_worst, true_at = 0.0, 0.0, float(tr)
            for shape in m.SHAPES:
                tag = f"v{vcc}_tr{tr}_{shape}"
                e0, true = edge_error(args.ltspice, args.max962, vcc, tr, shape, 0, 0, tag + "_n")
                e30, _ = edge_error(args.ltspice, args.max962, vcc, tr, shape, DELTA, 0, tag + "_a")
                e70, _ = edge_error(args.ltspice, args.max962, vcc, tr, shape, 0, DELTA, tag + "_b")
                a30, a70 = (e30 - e0) / DELTA, (e70 - e0) / DELTA          # ns per mV
                best = max(combos(vcc, shape.endswith("rise")), key=lambda d: abs(e0 + a30 * d[0] + a70 * d[1]))
                e = abs(e0 + a30 * best[0] + a70 * best[1]) + SKEW
                rows.append(dict(vcc=vcc, tr_ns=tr, shape=shape, true_ns=round(true, 2), err_nom_ns=round(e0, 3),
                                 sens30_ns_per_mv=round(a30, 4), sens70_ns_per_mv=round(a70, 4),
                                 worst_d30_mv=round(best[0], 3), worst_d70_mv=round(best[1], 3),
                                 err_worst_ns=round(e, 3),
                                 solvers=f"{SOLVER_USED[tag+'_n']}{SOLVER_USED[tag+'_a']}{SOLVER_USED[tag+'_b']}"))
                if tr == 1000 and shape == "exp_rise" or (tr == 1000 and shape == "exp_fall"):
                    worst_case.setdefault(vcc, []).append((shape, best, e0 + a30 * best[0] + a70 * best[1]))
                e_nom_worst = max(e_nom_worst, abs(e0))
                if e > e_worst:
                    e_worst, true_at = e, true
            det = e_worst + TICK + m.interp_sim3a(s3, true_at)
            need_det = (det - 10) / true_at * 100
            j = [r["tr_std_ns"] for r in noise if r["vcc"] == vcc and r["tr_ns"] == tr
                 and r["sigma_mv"] == 1.0 and r["hys_mv"] == 5.0]
            need_s = (det + 3 * j[0] - 10) / true_at * 100 if j else float("nan")
            worst_need = need_s if j else need_det
            ok &= worst_need <= tier
            cells.append(f"tr{tr}: {need_det:.1f}/" + (f"{need_s:.1f}" if j else "-")
                         + f" (nom err {e_nom_worst:.2f} ns)")
        print(f"VCC {vcc} V (tier {tier:g} %): " + "  ".join(cells) + ("  OK" if ok else "  OVER"), flush=True)

    print("\nlinearity check (tr 1000 ns exponential, worst corner, direct run):")
    for vcc, lst in worst_case.items():
        for shape, (d30, d70), pred in lst:
            e, _ = edge_error(args.ltspice, args.max962, vcc, 1000, shape, d30, d70, f"lin_v{vcc}_{shape}")
            print(f"  VCC {vcc} {shape}: predicted {pred:+.2f} ns, direct {e:+.2f} ns", flush=True)
            for r in rows:
                if r["vcc"] == vcc and r["tr_ns"] == 1000 and r["shape"] == shape:
                    r["err_direct_ns"] = round(e, 3)

    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(m.OUT / "sim8_max962.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"\nwrote results/sim8_max962.csv ({len(rows)} rows); cells = needed % deterministic / single-edge"
          f" sigma 1 mV")
    if not args.keep:
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
