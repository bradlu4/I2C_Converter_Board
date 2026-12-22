"""SIM-5 part 2: VBUS / DCIN priority OR with two TPS259470A eFuses (behavioural time-step model).

No vendor model is available locally, so each eFuse is modelled from its datasheet (SLVSFC9C):
  on resistance 45 mohm max, current limit (2 x ILIM allowed for the first 400 us, then ILIM),
  reverse blocking: off 1 us after VIN-VOUT < -29.3 mV, back on 50 us after VIN-VOUT > 104 mV,
  OVLO release (AUXOFF hand-over) 90 us + 12 us assumed AUXOFF delay, dV/dt controlled start.
  linear ORing loop: conduction follows clamp((VIN-VOUT)/16.9 mV, 0, 1) with a time constant TAU_LIN.
TAU_LIN is an ASSUMPTION (not published); it only affects reverse charge, so it is swept.
Reverse peaks at a hard short are an upper bound: the 1 us path has no inductance in the model.

DCIN is the primary channel; its AUXOFF turns the VBUS channel off through the OVLO pin.
Sources: ideal voltage behind cable R and L. Load: constant power on VSYS (converters).

Usage: python run_sim5.py        (about half a minute)
"""
from __future__ import annotations

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results"
DT = 25e-9
RON, VREV, VFWD = 0.045, -0.0293, 0.104
VREG, TAU_LIN = 0.0169, 10e-6           # V, s (assumed)
T_RCB, T_REC, T_SWOV, T_AUX, T_LIM = 1e-6, 50e-6, 90e-6, 12e-6, 400e-6
UV_DC = (4.6, 4.2)                      # V, DCIN UVLO rising / falling (divider)
UV_BUS = (4.2, 3.8)                     # V, VBUS UVLO rising / falling
OV_DC = 14.0                            # V, DCIN OVLO
CABLE = dict(bus=(0.15, 1e-6, 10e-6), dc=(0.10, 1.5e-6, 2.2e-6))  # R, L, pin capacitor (DCIN damper branch left out)
P_LOAD = 2.93                           # W (power_budget.py, option A worst case)
SLEW = 610.0                            # V/s, dV/dt pin 3300 pF at 12 V


class Fuse:
    """One eFuse channel; step() returns the IN -> OUT current."""

    def __init__(self, ilim: float, uv: tuple[float, float], ov: float, started: bool, tau: float = TAU_LIN):
        self.ilim, self.uv, self.ov = ilim, uv, ov
        self.valid = self.started = started
        self.rcb, self.g, self.tau = False, 1.0 if started else 0.0, tau
        self.t_rev = self.t_fwd = self.t_over = 0.0
        self.ramp = 99.0 if started else 0.0
        self.t_release = 0.0            # remaining OVLO release time

    def step(self, vin: float, vout: float, force_off: bool) -> float:
        if self.valid and (vin < self.uv[1] or vin > self.ov):
            self.valid = self.started = False
            self.ramp = 0.0
        elif not self.valid and self.uv[0] < vin < self.ov:
            self.valid = True
        if force_off:
            self.t_release = T_SWOV + T_AUX
            self.rcb, self.g = False, 1.0
            return 0.0
        if self.t_release > 0:
            self.t_release -= DT
            if self.t_release <= 0 and vin <= vout:         # released while OUT is still higher
                self.rcb, self.g = True, 0.0
            return 0.0
        if not self.valid:
            return 0.0
        dv = min(vin, self.ramp) - vout
        if not self.started:            # inrush phase: output follows the ramp, no reverse current
            self.ramp += SLEW * DT
            if self.ramp >= vin and vin - vout < VFWD:
                self.started, self.ramp = True, 99.0
                self.g = 1.0 if vin > vout else 0.0
            return min(max(dv / RON, 0.0), self.ilim)
        if self.rcb:
            self.t_fwd = self.t_fwd + DT if dv > VFWD else 0.0
            if self.t_fwd < T_REC:
                return 0.0
            self.rcb, self.t_fwd, self.g = False, 0.0, 1.0
        self.t_rev = self.t_rev + DT if dv < VREV else 0.0
        if self.t_rev >= T_RCB:
            self.rcb, self.t_rev = True, 0.0
            return 0.0
        self.g += (min(max(dv / VREG, 0.0), 1.0) - self.g) * DT / self.tau
        i = dv / RON * self.g
        self.t_over = self.t_over + DT if i > self.ilim else 0.0
        return min(i, self.ilim if self.t_over > T_LIM else 2 * self.ilim)


def simulate(name: str, c_sys: float, vbus: float, vdc: float, event: str, t_end: float,
             tau: float = TAU_LIN) -> dict:
    """vdc / vbus: source values; event changes one of them at t0."""
    t0 = 100e-6
    has_dc0 = event in ("dc_unplug", "dc_short", "bus_unplug")
    bus = Fuse(0.754, UV_BUS, 99.0, True, tau)
    dc = Fuse(1.0, UV_DC, OV_DC, has_dc0, tau)
    v_bus, v_dc = (vbus, vdc) if has_dc0 else (vbus, 0.0)
    v = vdc if has_dc0 else vbus - 0.12
    i_b = 0.0 if has_dc0 else P_LOAD / v
    i_d = P_LOAD / v if has_dc0 else 0.0
    (rb, lb, cb), (rd, ld, cd) = CABLE["bus"], CABLE["dc"]
    vmin, vmax, rev_bus, rev_dc, q_rev, pk_dc, pk_bus = 99.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    i_late = 0.0
    for n in range(int(t_end / DT)):
        t = n * DT
        on = t >= t0
        bus_on = not (event == "bus_unplug" and on)
        dc_on = has_dc0 and not (event == "dc_unplug" and on) or (event == "dc_plug" and on)
        i_b = i_b + (vbus - i_b * rb - v_bus) / lb * DT if bus_on else 0.0
        i_d = i_d + (vdc - i_d * rd - v_dc) / ld * DT if dc_on else 0.0
        f_dc = dc.step(v_dc, v, False)
        f_bus = bus.step(v_bus, v, dc.started and dc.valid)
        v_bus += (i_b - f_bus) / cb * DT
        v_dc += (i_d - f_dc) / cd * DT
        if event == "dc_short" and on:
            v_dc = max(v_dc - v_dc / 0.05 / cd * DT, 0.0)       # 50 mohm short at the jack
        i_load = P_LOAD / v if v > 3.0 else 0.0
        if event == "sys_short" and on:
            i_load = v / 0.05
        v = max(v + (f_dc + f_bus - i_load) / c_sys * DT, 0.0)
        if on:
            vmin, vmax = min(vmin, v), max(vmax, v)
            rev_bus, rev_dc = min(rev_bus, f_bus), min(rev_dc, f_dc)
            q_rev += -f_bus * DT if f_bus < 0 else 0.0
            pk_dc, pk_bus = max(pk_dc, v_dc), max(pk_bus, f_bus)
            i_late = f_bus
    return dict(case=name, tau_us=round(tau * 1e6), c_sys_uf=round(c_sys * 1e6), vsys_min=round(vmin, 2), vsys_max=round(vmax, 2),
                vsys_end=round(v, 2), i_rev_vbus_a=round(rev_bus, 2), q_rev_vbus_uc=round(q_rev * 1e6, 1),
                i_rev_dc_a=round(rev_dc, 2), dcin_peak_v=round(pk_dc, 1), i_bus_peak_a=round(pk_bus, 2),
                i_bus_end_a=round(i_late, 2))


def cases() -> list[tuple]:
    c = [(f"DC12 unplug -> USB 5.0", cs * 1e-6, 5.0, 12.0, "dc_unplug", 9e-3) for cs in (47, 100, 150, 220)]
    c += [(f"DC5 unplug -> USB 4.45", cs * 1e-6, 4.45, 5.0, "dc_unplug", 3e-3) for cs in (47, 100, 150, 220)]
    c += [("DC12 shorted -> USB 5.0", 150e-6, 5.0, 12.0, "dc_short", 6e-3),
          ("USB on, plug DC12", 150e-6, 5.0, 12.0, "dc_plug", 26e-3),
          ("USB on, plug DC12", 150e-6, 5.0, 12.0, "dc_plug", 26e-3, 50e-6),
          ("USB 5.25 on, plug DC5", 150e-6, 5.25, 5.0, "dc_plug", 14e-3),
          ("USB unplug while on DC12", 150e-6, 5.0, 12.0, "bus_unplug", 2e-3),
          ("VSYS short on USB", 150e-6, 5.0, 12.0, "sys_short", 2e-3)]
    return c


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        rows = [f.result() for f in [ex.submit(simulate, *c) for c in cases()]]
    for r in rows:
        print(*(f"{k}={v}" for k, v in r.items()), sep="  ")
    with open(OUT / "sim5_or.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
