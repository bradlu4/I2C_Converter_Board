"""SIM-5 part 1 (r2): load and input-current budget for the power-tree options.

A  AFE 3.3 V LDO fed from V6 (spec v1.1 before PWR-3 / PWR-4)
B  AFE 3.3 V LDO fed from a 3.8 V buck; V6 only feeds the VCCx LDOs (approved, PWR-3 / PWR-4)

r2 corrections against r1:
  + MCU current for code in AXI SRAM or flash with cache on (180 / 285 mA) instead of ITCM (175 / 280)
  + USB PHY current on DVDD (6.9 / 12.0 mA), r1 only had VDD33USB
  + LM27761 and LT3090 own current, MCP4728, TLV767 quiescent, both eFuse quiescent currents
  - VBUS 4.45 V is already the value at the board connector: only the eFuse drop is subtracted

Usage: python power_budget.py
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results"

# All values are (typical, maximum) in mA. MCU: DS14359 Tables 37 and 39, all peripherals on,
# LDO maximum at Tj 85 C; the SMPS maximum is not published. 400 MHz row is VOS low.
MCU = {"LQFP144 600MHz": (180, 285), "LQFP144 400MHz": (105, 225), "LQFP176-SMPS 600MHz": (94.5, None)}
D33 = {"usb_vdd33": (14.6, 14.9), "usb_dvdd": (6.9, 12.0), "vee_load": (66, 92),
       "vee_overhead": (1.4, 2.6),      # LM27761 0.37 / 0.6 + LT3090 about 1 / 2 (maximum assumed)
       "mcp4728": (0.8, 1.4), "misc": (15, 25)}                     # misc is an assumption
A33 = {"ltc6269": (66, 92), "max962": (40, 56), "opa4376": (3, 4)}
V6 = {"pullups": (8, 40), "bleed": (1.8, 1.8), "ldo_iq": (0.1, 0.2)}
EFUSE_IQ, EFUSE_R = (0.9, 1.25), (0.028, 0.045)                     # mA for two channels; ohm
EFF = {"buck33": (0.90, 0.87), "bb": (0.88, 0.85), "buck38": (0.90, 0.87)}   # assumptions
VBUS = (5.0, 4.45)


def total(table: dict, i: int) -> float:
    return sum(v[i] for v in table.values())


def main() -> None:
    rows = []
    for mcu, vals in MCU.items():
        for arch in "AB":
            for i, case in enumerate(("typ", "max")):
                if vals[i] is None:
                    continue
                d, a = vals[i] + total(D33, i), total(A33, i)
                v6 = total(V6, i) + (a if arch == "A" else 0)
                p = d * 3.3 / EFF["buck33"][i] + v6 * 6.0 / EFF["bb"][i]
                p += a * 3.8 / EFF["buck38"][i] if arch == "B" else 0
                usb = 400.0
                for _ in range(20):                                 # solve the eFuse drop
                    usb = p / (VBUS[i] - usb / 1e3 * EFUSE_R[i]) + EFUSE_IQ[i]
                rows.append(dict(mcu=mcu, arch=arch, case=case, d33_ma=round(d), a33_ma=round(a),
                                 v6_ma=round(v6), p_vsys_w=round(p / 1e3, 2), i_usb_ma=round(usb)))
                print(rows[-1])
    with open(OUT / "power_budget.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
