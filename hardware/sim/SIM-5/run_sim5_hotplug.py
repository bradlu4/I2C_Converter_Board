"""SIM-5 part 3: DCIN hot plug, correct and reversed polarity, at the TPS259470A IN pin.

Limits (SLVSFC9C absolute maximum): IN <= +28 V, IN >= max(-15 V, VOUT - 21 V), slew +100 / -10 V/us.
The eFuse is off during the first milliseconds, so the network is only: supply -> cable R, L -> input
capacitor C -> optional series R-C damper and optional bidirectional TVS.
TVS: linear model from the Vishay SMAJ table, breakdown at its maximum, dynamic R = (VC - VBRmax) / IPP.
Worst-case supply 12 V + 5 %; ideal contact (no bounce, no contact resistance).

Usage: python run_sim5_hotplug.py
"""
import csv
import itertools
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent / "results"
DT, T_END, VS, RCAB = 2e-9, 60e-6, 12.6, 0.10
TVS = {"none": (1e9, 1.0), "SMAJ12CA": (14.7, (19.9 - 14.7) / 20.1), "SMAJ13CA": (15.9, (21.5 - 15.9) / 18.6)}
# name: (C at the pin, damper C, damper R); effective capacitance values, after DC bias
NET = {"10u only": (10e-6, 0.0, 1.0), "1u + 10u/1R": (1e-6, 10e-6, 1.0), "1u + 22u/1R": (1e-6, 22e-6, 1.0),
       "2.2u + 22u/0.68R": (2.2e-6, 22e-6, 0.68), "2.2u + 22u/1R": (2.2e-6, 22e-6, 1.0)}
LCAB = (0.5e-6, 1.0e-6, 1.5e-6, 2.5e-6)


def main() -> None:
    cases = list(itertools.product(NET, TVS, LCAB))
    c = np.array([NET[n][0] for n, _, _ in cases])
    cd = np.array([NET[n][1] for n, _, _ in cases])
    rd = np.array([NET[n][2] for n, _, _ in cases])
    vbr = np.array([TVS[t][0] for _, t, _ in cases])
    rt = np.array([TVS[t][1] for _, t, _ in cases])
    lc = np.array([x for _, _, x in cases])
    i = np.zeros(len(cases))
    v, vd, pk, slew, itvs = (np.zeros(len(cases)) for _ in range(5))
    has = cd > 0
    for _ in range(int(T_END / DT)):            # linear and symmetric: solve once, sign applies to both
        i += (VS - i * RCAB - v) / lc * DT
        idamp = np.where(has, (v - vd) / rd, 0.0)
        it = np.maximum(v - vbr, 0.0) / rt
        dv = (i - idamp - it) / c
        v += dv * DT
        vd += np.where(has, idamp / np.where(has, cd, 1.0), 0.0) * DT
        pk, slew, itvs = np.maximum(pk, v), np.maximum(slew, np.abs(dv)), np.maximum(itvs, it)
    rows = [dict(network=n, tvs=t, l_uh=round(x * 1e6, 1), peak_v=round(pk[k], 1), slew_v_us=round(slew[k] / 1e6, 1),
                 tvs_a=round(itvs[k], 1), fwd_ok=bool(pk[k] <= 28 and slew[k] <= 100e6),
                 rev_ok=bool(pk[k] <= 15 and slew[k] <= 10e6)) for k, (n, t, x) in enumerate(cases)]
    with open(OUT / "sim5_hotplug.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{'network':18}{'tvs':10}" + "".join(f"{x*1e6:>17.1f}uH" for x in LCAB) + "   (peak V / slew V/us / TVS A)")
    for n, t in itertools.product(NET, TVS):
        r = [q for q in rows if q["network"] == n and q["tvs"] == t]
        print(f"{n:18}{t:10}" + "".join(f"{q['peak_v']:>7}/{q['slew_v_us']:>5}/{q['tvs_a']:>4}" for q in r),
              " fwd", all(q["fwd_ok"] for q in r), " rev", all(q["rev_ok"] for q in r))


if __name__ == "__main__":
    main()
