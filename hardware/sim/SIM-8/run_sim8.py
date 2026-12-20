"""SIM-8: comparator timing path (ADR-008) - how well the 30 % / 70 % comparators measure tr / tf.

Signal chain (spec v1.1 sec. 5.2, after SIM-3A / Q-16):
    bus -> compensated attenuator (k = 0.5) -> unity-gain buffer -> two comparators
    (thresholds k*0.3*VCCx and k*0.7*VCCx from a 0.1 % divider) -> MCU timer capture.
    measured tr = t(70 % comparator) - t(30 % comparator)   (tf: the other way round)

What this script answers
  Part A (deterministic worst case): error of the measured tr / tf caused by
      - comparator input offset Vos (each comparator independently, either sign)
      - threshold divider tolerance (0.1 % resistors)
      - built-in hysteresis (shifts both trip points the same way; does NOT cancel on
        exponential edges because the edge slope differs at 30 % and 70 %)
      - overdrive dispersion: a slow edge gives little overdrive, so the comparator
        fires later; modelled as an integrator (fires when the integral of the
        overdrive reaches Q), plus a fixed delay and a skew between the two comparators
      - buffer lag (first-order, f-3dB from SIM-3A)
      - timer quantization (+-1 tick on the difference of two timestamps)
  Part B (Monte Carlo): band-limited noise on slow edges -> extra comparator toggles
      (chatter) and timing jitter, versus hysteresis.
  Part C: SIM-8 worst case + SIM-3A worst case (|m| <= 3 %, read from
      ../SIM-3/results/sim3a_timing.csv) against the full spec sec. 3.7 budget.

Model notes / assumptions (also in README.md)
  * Pure numpy model (no SPICE): the comparator effects are behavioural anyway, and the
    attenuator / buffer were already simulated in ngspice in SIM-3A.
  * Edges: exponential (RC pull-up) and linear (current-limited), both rise and fall.
  * Bus high level = VCCx (thresholds are derived from VCCx).
  * Generic comparator: tpd 4 ns, integrator charge Q = 20 mV*ns (each comparator
    0.5x..1.5x), skew between the two comparators +-1 ns. Not a specific part.

Usage:  python -u run_sim8.py          (about 1 minute)
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SIM3A_CSV = HERE.parent / "SIM-3" / "results" / "sim3a_timing.csv"

# ---------------------------------------------------------------- parameters
K = 0.5                                   # attenuator ratio x post-stage ratio (Q-16)
VCC_LIST = [1.2, 1.8, 2.5, 3.3, 5.0]           # V
TR_LIST = [30, 50, 100, 300, 1000]        # ns, 30-70 % edge time on the bus
SHAPES = ["exp_rise", "exp_fall", "lin_rise", "lin_fall"]
VOS_LIST = [0.5, 1.0, 2.0, 3.0, 5.0, 7.0]  # mV, max |Vos| per comparator
HYS_LIST = [0.0, 2.0, 5.0, 10.0]          # mV, total hysteresis width per comparator
DIV_TOL = 0.001                           # divider resistor tolerance (each resistor)
TPD = 4.0                                 # ns, fixed propagation delay (common, cancels)
Q_NOM = 20.0                              # mV*ns, integrator charge (overdrive dispersion)
Q_SPREAD = (0.5, 1.5)                     # each comparator independently
SKEW = 1.0                                # ns, delay difference between the two comparators
F3DB_BUF = 87e6                           # Hz, attenuator + buffer (SIM-3A, GBW 100 MHz)
TICK_LIST = [10.0 / 3.0, 5.0]             # ns, timer tick (300 MHz / 200 MHz)

# budgets: spec 3.7 = +-(5 % + 10 ns); SIM-3A assumed half for attenuator + buffer
FULL_PCT, FULL_NS = 5.0, 10.0
HALF_PCT, HALF_NS = 2.5, 5.0

# Monte Carlo (part B)
MC_VCC = [1.2, 1.8, 2.5, 3.3, 5.0]
MC_TR = [50, 300, 1000]
MC_SIGMA = [0.5, 1.0, 2.0, 5.0]           # mV rms at the comparator input
MC_HYS = [0.0, 2.0, 5.0, 10.0, 20.0]      # mV
MC_N = 500                                # edges per case
MC_BW = 50e6                              # Hz, noise bandwidth (first-order)
MC_DT = 0.1                               # ns
RNG = np.random.default_rng(20261220)

LN73 = math.log(7.0 / 3.0)
TAU_B = 1e9 / (2 * math.pi * F3DB_BUF)    # ns


# ---------------------------------------------------------------- edges
def edge(shape: str, tr: float, t: np.ndarray, lag: bool) -> np.ndarray:
    """Normalised bus edge (0..1 of VCC) at times t [ns]; with lag = after the buffer."""
    rising = shape.endswith("rise")
    if shape.startswith("exp"):
        tau = tr / LN73
        if not lag:
            v = 1.0 - np.exp(-t / tau)
        else:  # first-order lag of 1 - exp(-t/tau), exact
            v = 1.0 - (tau * np.exp(-t / tau) - TAU_B * np.exp(-t / TAU_B)) / (tau - TAU_B)
    else:
        T = tr / 0.4                       # full 0 -> 1 ramp time
        def ramp(x):                       # lagged ramp of slope 1/T, x >= 0
            return (x - TAU_B * (1.0 - np.exp(-x / TAU_B))) / T if lag else x / T
        v = ramp(t) - np.where(t > T, ramp(np.maximum(t - T, 0.0)), 0.0)
    return v if rising else 1.0 - v


def make_grid(shape: str, tr: float, n: int = 200_000) -> tuple[np.ndarray, float]:
    t_end = (4.5 * tr / LN73 if shape.startswith("exp") else 1.3 * tr / 0.4) + 10 * TAU_B
    t = np.linspace(0.0, t_end, n)
    return t, t[1] - t[0]


def true_times(shape: str, tr: float) -> tuple[float, float]:
    """Bus crossing times of 30 % and 70 % of VCC (no lag)."""
    rising = shape.endswith("rise")
    if shape.startswith("exp"):
        tau = tr / LN73
        f = (lambda p: -tau * math.log(1 - p)) if rising else (lambda p: -tau * math.log(p))
    else:
        T = tr / 0.4
        f = (lambda p: p * T) if rising else (lambda p: (1 - p) * T)
    return f(0.3), f(0.7)


def fire_time(t: np.ndarray, dt: float, s: np.ndarray, level: float, rising: bool, q: float) -> float:
    """Comparator output time: input crosses `level`, then integral of overdrive reaches q."""
    d = (s - level) if rising else (level - s)
    i0 = int(np.argmax(d > 0))
    if d[i0] <= 0:
        return math.inf
    cum = np.cumsum(np.maximum(d[i0:], 0.0)) * dt          # V*ns
    j = int(np.searchsorted(cum, q * 1e-3))                 # q in mV*ns
    if j >= cum.size:
        return math.inf
    return t[i0] + j * dt + TPD


# ---------------------------------------------------------------- part A
def part_a() -> list[dict]:
    rows = []
    for vcc in VCC_LIST:
        for tr in TR_LIST:
            for shape in SHAPES:
                rising = shape.endswith("rise")
                t, dt = make_grid(shape, tr)
                s = K * vcc * edge(shape, tr, t, lag=True)      # comparator input [V]
                t30, t70 = true_times(shape, tr)
                true = abs(t70 - t30)
                sgn = 1.0 if rising else -1.0                   # tr = t70 - t30, tf = t30 - t70

                def comp_times(p: float, vos: float, hys: float) -> list[float]:
                    """All extreme output times of one comparator (threshold p of VCC)."""
                    nom = K * p * vcc
                    div = nom * (1 - p) * 2 * DIV_TOL           # worst divider ratio error
                    hshift = (hys / 2e3) * (1 if rising else -1)
                    out = []
                    for sv in (-1, 1):
                        lvl = nom + sv * (vos * 1e-3 + div) + hshift
                        for qf in Q_SPREAD:
                            out.append(fire_time(t, dt, s, lvl, rising, Q_NOM * qf))
                    return out

                ideal = sgn * (fire_time(t, dt, s, K * 0.7 * vcc, rising, Q_NOM)
                               - fire_time(t, dt, s, K * 0.3 * vcc, rising, Q_NOM)) - true
                for hys in HYS_LIST:
                    for vos in VOS_LIST:
                        a30, a70 = comp_times(0.3, vos, hys), comp_times(0.7, vos, hys)
                        meas = [sgn * (x70 - x30) for x30 in a30 for x70 in a70]
                        err_hi = max(meas) + SKEW - true
                        err_lo = min(meas) - SKEW - true
                        rows.append(dict(vcc=vcc, tr_ns=tr, shape=shape, hys_mv=hys, vos_mv=vos,
                                         true_ns=round(true, 3), err_ideal_ns=round(ideal, 3),
                                         err_lo_ns=round(err_lo, 3), err_hi_ns=round(err_hi, 3),
                                         err_abs_ns=round(max(abs(err_lo), abs(err_hi)), 3)))
        print(f"  part A: VCC {vcc} V done", flush=True)
    write_csv(OUT / "sim8_det.csv", rows)
    return rows


# ---------------------------------------------------------------- part B
def band_noise(n_real: int, n: int, sigma_mv: float) -> np.ndarray:
    """First-order band-limited Gaussian noise, rms sigma [V]."""
    w = RNG.standard_normal((n_real, n))
    f = np.fft.rfftfreq(n, MC_DT * 1e-9)
    h = 1.0 / np.sqrt(1.0 + (f / MC_BW) ** 2)
    x = np.fft.irfft(np.fft.rfft(w, axis=1) * h, n=n, axis=1)
    return x / x.std() * sigma_mv * 1e-3


def schmitt(sig: np.ndarray, level: float, hys: float) -> tuple[np.ndarray, np.ndarray]:
    """Rising-edge Schmitt trigger on rows of sig: (number of output transitions, first rise index)."""
    hi = sig > level + hys / 2
    lo = sig < level - hys / 2 if hys > 0 else ~hi
    e = np.where(hi, 1, np.where(lo, -1, 0))
    e[:, 0] = -1                                            # window starts low
    idx = np.where(e != 0, np.arange(e.shape[1]), 0)
    np.maximum.accumulate(idx, axis=1, out=idx)
    state = np.take_along_axis(e, idx, axis=1)
    trans = np.count_nonzero(np.diff(state, axis=1), axis=1)
    first = np.argmax(state > 0, axis=1)
    return trans, first


def part_b() -> list[dict]:
    rows = []
    tr_lvls = (0.3, 0.7)
    for vcc in MC_VCC:
        for tr in MC_TR:
            tau = tr / LN73
            for sigma in MC_SIGMA:
                for hys in MC_HYS:
                    firsts, chatter = [], np.zeros(MC_N, bool)
                    for p in tr_lvls:
                        tc = -tau * math.log(1 - p)
                        slew = K * vcc * (1 - p) / tau * 1e3            # mV/ns at the crossing
                        half = (hys + 8 * sigma) / slew + 30.0
                        t = np.arange(tc - half, tc + half, MC_DT)
                        s = K * vcc * edge("exp_rise", tr, np.maximum(t, 0.0), lag=False)
                        sig = s[None, :] + band_noise(MC_N, t.size, sigma)
                        trans, first = schmitt(sig, K * p * vcc, hys * 1e-3)
                        chatter |= trans > 1
                        firsts.append(t[first])
                    trm = firsts[1] - firsts[0]
                    rows.append(dict(vcc=vcc, tr_ns=tr, sigma_mv=sigma, hys_mv=hys,
                                     p_chatter=round(float(chatter.mean()), 4),
                                     tr_mean_err_ns=round(float(trm.mean() - tr), 3),
                                     tr_std_ns=round(float(trm.std()), 3)))
        print(f"  part B: VCC {vcc} V done", flush=True)
    write_csv(OUT / "sim8_noise.csv", rows)
    return rows


# ---------------------------------------------------------------- part C helpers
def sim3a_worst() -> dict[float, float]:
    """Worst |error| [ns] of the attenuator + buffer at |m| <= 3 %, keyed by true edge time."""
    best: dict[float, float] = {}
    with open(SIM3A_CSV, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if abs(float(r["m_pct"])) > 3.0 + 1e-9:
                continue
            for q in ("tr", "tf"):
                for st in ("first", "steady"):
                    size = round(float(r[f"{q}_true_{st}_ns"]), -1)
                    err = abs(float(r[f"{q}_err_{st}_ns"]))
                    best[size] = max(best.get(size, 0.0), err)
    return dict(sorted(best.items()))


def interp_sim3a(table: dict[float, float], size: float) -> float:
    """Relative error interpolated on log(size); held flat (as a fraction) outside the table."""
    xs = np.log(list(table)); ys = np.array(list(table.values())) / np.array(list(table))
    return float(np.interp(math.log(size), xs, ys)) * size


# ---------------------------------------------------------------- report
def budget(true: float, pct: float, ns: float) -> float:
    return pct / 100 * true + ns


def report(det: list[dict], noise: list[dict]) -> None:
    s3 = sim3a_worst()
    print("\nSIM-3A worst |error| at |m| <= 3 % (ns, by edge time):",
          ", ".join(f"{k:g}: {v:.1f}" for k, v in s3.items()))

    print("\n== Part A: error with ideal comparators (dispersion + buffer lag only), worst over shapes ==")
    for vcc in VCC_LIST:
        cells = []
        for tr in TR_LIST:
            w = max(abs(r["err_ideal_ns"]) for r in det if r["vcc"] == vcc and r["tr_ns"] == tr
                    and r["hys_mv"] == 0 and r["vos_mv"] == VOS_LIST[0])
            cells.append(f"tr {tr}: {w:.2f}")
        print(f"  VCC {vcc} V: " + ", ".join(cells))

    for tick in TICK_LIST:
        for label, pct, ns in (("half budget +-(2.5 % + 5 ns), SIM-8 alone", HALF_PCT, HALF_NS),
                               ("full budget +-(5 % + 10 ns), SIM-8 + SIM-3A", FULL_PCT, FULL_NS)):
            print(f"\n== Largest Vos [mV] that meets the {label}; tick {tick:.2f} ns; worst over shapes ==")
            for hys in HYS_LIST:
                print(f"  hysteresis {hys:g} mV:")
                for vcc in VCC_LIST:
                    cells = []
                    for tr in TR_LIST:
                        ok_v = None
                        for vos in VOS_LIST:
                            sel = [r for r in det if r["vcc"] == vcc and r["tr_ns"] == tr
                                   and r["hys_mv"] == hys and r["vos_mv"] == vos]
                            good = True
                            for r in sel:
                                e = r["err_abs_ns"] + tick
                                if pct == FULL_PCT:
                                    e += interp_sim3a(s3, r["true_ns"])
                                if e > budget(r["true_ns"], pct, ns):
                                    good = False
                            if good:
                                ok_v = vos
                        cells.append(f"tr {tr}: {'--' if ok_v is None else f'{ok_v:g}'}")
                    print(f"    VCC {vcc} V: " + ", ".join(cells))

    print("\n== Part B: chatter probability / tr jitter (1 sigma, ns) on exponential rises ==")
    for vcc in MC_VCC:
        for tr in MC_TR:
            for sigma in MC_SIGMA:
                sel = [r for r in noise if r["vcc"] == vcc and r["tr_ns"] == tr and r["sigma_mv"] == sigma]
                cells = [f"h{r['hys_mv']:g}: {r['p_chatter']*100:.0f}%/{r['tr_std_ns']:.1f}" for r in sel]
                print(f"  VCC {vcc} V tr {tr} ns sigma {sigma} mV: " + "  ".join(cells))


def plot(det: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    cols = {1.2: "#257de0", 1.8: "#f47230", 3.3: "#00b894", 5.0: "#9c6ade"}
    s3 = sim3a_worst()
    tick, hys = 10.0 / 3.0, 2.0
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.0), dpi=150, sharey=True)
    for ax, tr in zip(axes, (50, 1000)):
        for vcc, col in cols.items():
            ys = []
            for vos in VOS_LIST:
                sel = [r for r in det if r["vcc"] == vcc and r["tr_ns"] == tr
                       and r["hys_mv"] == hys and r["vos_mv"] == vos]
                ys.append(max((r["err_abs_ns"] + tick + interp_sim3a(s3, r["true_ns"]))
                              / budget(r["true_ns"], FULL_PCT, FULL_NS) for r in sel) * 100)
            ax.plot(VOS_LIST, ys, color=col, lw=2, marker="o", ms=5, label=f"VCC {vcc:g} V")
        ax.axhline(100, color="#666666", lw=1, ls="--")
        ax.set_title(f"tr／tf {tr} ns", fontsize=9.5, loc="left", color="#191919")
        ax.set_xlabel("比較器輸入偏移 Vos 上限（mV）")
        ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    axes[0].set_ylabel("最差誤差 ÷ 規格預算 ±(5% + 10 ns)（%）")
    axes[0].text(0.5, 103, "規格預算", fontsize=8, color="#666666", va="bottom")
    axes[1].legend(frameon=False, loc="upper left", fontsize=8)
    fig.suptitle("SIM-8：比較器偏移對 tr／tf 量測的影響（含 SIM-3A |m| ≤ 3%、遲滯 2 mV、計時器 300 MHz）",
                 fontsize=9.5, x=0.01, ha="left", color="#191919")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sim8_vos.png")
    plt.close(fig)
    print("wrote results/fig_sim8_vos.png")


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path.parent.name}/{path.name} ({len(rows)} rows)", flush=True)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    det = part_a()
    noise = part_b()
    report(det, noise)
    plot(det)


if __name__ == "__main__":
    main()
