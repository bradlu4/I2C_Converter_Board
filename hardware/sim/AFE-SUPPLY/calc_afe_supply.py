"""AFE 3.3 V LDO and ADC 3.0 V reference: worst-case calculation from datasheet limits.

No vendor SPICE model is available locally for TPS7A90 / TPS7A20 / LP5907 / REF3430 / REF35, so nothing
is simulated here. Transient figures are read from datasheet plots (typical, about +/-20 % reading error).

Usage: python calc_afe_supply.py
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results"
V_MIN = 3.25                        # V, lowest AFE supply (Q-19)
V38 = 3.8 * (1 - 0.023 - 0.002)     # V, TPS62130 minimum: -2.3 % (power save mode) + 0.1 % resistors
V38_SW = 3.66                       # V, estimate during the VBUS / DCIN hand-over (SIM-5 report)


def ldo() -> list[dict]:
    r1, r2 = 15.8e3, 4.99e3         # TPS7A90 divider, 0.1 %
    vadj = 0.8 * (1 + r1 / r2)
    tol_adj = 0.01 + 2 * 0.001 * (1 - 0.8 / vadj)
    parts = [("TPS7A90 (15.8k/4.99k)", vadj, tol_adj, 0.10), ("TPS7A20 3.3 V", 3.3, 0.015, 0.145),
             ("LP5907 3.3 V", 3.3, 0.02, 0.25)]
    return [dict(part=n, nominal=round(v, 3), vmin=round(v * (1 - t), 3), vmax=round(v * (1 + t), 3),
                 ok=v * (1 - t) >= V_MIN, margin_mv=round((v * (1 - t) - V_MIN) * 1e3, 1),
                 headroom_v=round(V38 - v, 2), headroom_switch_v=round(V38_SW - v, 2), dropout_max_v=d)
            for n, v, t, d in parts]


def ripple() -> list[dict]:
    """Buck ripple -> TPS7A90 (Fig. 5-3, VIN 3.8 V) -> LTC6269 supply rejection (typical plot)."""
    rows = []
    for name, vpp, ldo_db, amp_db in (("PWM 2.5 MHz", 20e-3, 25, 50), ("light load, about 300 kHz", 50e-3, 45, 65)):
        rail = vpp * 10 ** (-ldo_db / 20)
        rows.append(dict(case=name, buck_mvpp=vpp * 1e3, rail_mvpp=round(rail * 1e3, 2),
                         buffer_out_uvpp=round(rail * 10 ** (-amp_db / 20) * 1e6, 1)))
    return rows


def reference() -> list[dict]:
    """Gain drift after calibration, ppm; 35 C rise as in the Q-23 report. Then the ADC start step (1 mA)."""
    rows = []
    # name, ppm/C, box range C, long term, hysteresis, load ppm/mA, step mV for 2 mA
    for n, tc, rng, lt, hy, ld, step in (("REF3430", 6, 165, 25, 30, 30, 4.0), ("REF35300", 12, 145, 40, 70, 60, 45.0)):
        drift = tc * 35 + lt + hy + ld * 1.0
        rows.append(dict(part=n, drift_ppm=round(drift), drift_pct=round(drift / 1e4, 3),
                         box_worst_pct=round((tc * rng + lt + hy + ld) / 1e4, 3),
                         start_step_mv=step / 2, start_step_pct=round(step / 2 / 3000 * 100, 2)))
    return rows


def power_down() -> list[dict]:
    """VREF+ may exceed VDDA by 0.4 V at most: current a Schottky must carry while 3V3 collapses."""
    slope = 0.433 / 44e-6           # V/s, 433 mA load and 44 uF (assumed) on 3V3
    return [dict(c_vref_uf=c, diode_ma=round(c * 1e-6 * slope * 1e3, 1), per_conv_uv=round(100e-12 / (c * 1e-6) * 1e6))
            for c in (1.0, 2.2, 10.0)]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, rows in (("ldo", ldo()), ("ripple", ripple()), ("reference", reference()), ("power_down", power_down())):
        print("==", name)
        for r in rows:
            print("  ", r)
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
