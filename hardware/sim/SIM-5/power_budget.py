"""SIM-5 part 1: load and input-current budget for the two power-tree options.

A  spec v1.1 as written: V6 feeds the VCCx LDOs and the analog 3.3 V LDO
B  the analog 3.3 V LDO is fed by its own 3.8 V buck; V6 only feeds the VCCx LDOs

Usage: python power_budget.py
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results"

# MCU supply current at 600 MHz, all peripherals on, code in ITCM (DS14359 Table 36):
# LDO mode typ 175 / max 280 mA at Tj 85 C; SMPS mode typ 90 mA (no max published)
MCU = {"LQFP144_LDO": (175, 280), "LQFP176_SMPS": (90, None)}
D33 = dict(usb_phy=(15, 15), charge_pump=(66, 92), misc=(15, 25))   # mA on digital 3.3 V; misc assumed
A33 = dict(ltc6269=(66, 92), max962=(40, 56), opa4376=(3, 4))       # 8 x 5 typ / 7 max; OPA 4 x 0.76
V6 = dict(pullups=(8, 40), bleed=(1.8, 1.8))                        # mA; max = 2 x 20 mA capability
EFF = dict(buck33=(0.90, 0.87), bb=(0.88, 0.85), buck38=(0.90, 0.87))   # assumed typ / worst
VIN = (5.0, 4.35)                       # V at VSYS: nominal, and 4.45 V minus the eFuse / cable drop


def main() -> None:
    rows = []
    for mcu, vals in MCU.items():
        for arch in "AB":
            for i, case in enumerate(("typ", "max")):
                if vals[i] is None:
                    continue
                d = vals[i] + sum(v[i] for v in D33.values())
                a = sum(v[i] for v in A33.values())
                v6 = sum(v[i] for v in V6.values()) + (a if arch == "A" else 0)
                p = d * 3.3 / EFF["buck33"][i] + v6 * 6.0 / EFF["bb"][i]
                p += a * 3.8 / EFF["buck38"][i] if arch == "B" else 0
                rows.append(dict(mcu=mcu, arch=arch, case=case, d33_ma=round(d), a33_ma=round(a), v6_ma=round(v6),
                                 p_vsys_w=round(p / 1e3, 2), i_usb_ma=round(p / VIN[i]),
                                 ldo_a33_loss_w=round(a * ((6 if arch == "A" else 3.8) - 3.3) / 1e3, 2)))
                print(rows[-1])
    with open(OUT / "power_budget.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
