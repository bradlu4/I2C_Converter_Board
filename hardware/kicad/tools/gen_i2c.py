"""Generates the I2C page (rev A draft): connectors, ESD footprints, PCA9306 and the switched pull-ups.

Same rules as gen_power.py: initial generation only, the .kicad_sch file is the master afterwards.
The power pages are not touched; the symbol library and the root sheet are rewritten.

Design basis: docs/spec/spec_v1.1.md 2, 3.6, 5.1, 6, 7 and the TI datasheets SCPS113O (PCA9306),
SCDS143E (SN74CB3Q3125) and SLVSBO7O (TPD4E05U06).

Usage:  python gen_i2c.py [--force]
"""
from __future__ import annotations

import sys
import uuid

from gen_power import LIB, OUT, ic, new_sheet, pullups, root, write_lib
from kisch import NS, Library, Sheet


def side(sh: Sheet, x: float, s: str, first: int, title: str) -> None:
    """Connectors and ESD array of one side; both connectors are in parallel."""
    sh.text(title, x, 6, 2.5, True)
    for ref, lib_id, value, fp, y, f in (
            (f"J{first}", "Connector_Generic:Conn_01x04", "排針 1x4 2.54mm",
             "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 16, {"Note": "通用排針，1x4 直插"}),
            (f"J{first + 1}", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "JST-SH 4P（Qwiic）",
             "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 28,
             {"Manufacturer": "JST", "MPN": "SM04B-SRSS-TB(LF)(SN)", "LCSC": "C160404"})):
        sh.symbol(lib_id, ref, value, x + 24, y, ref_at=(x + 24, y - 3), val_at=(x + 24, y - 2.2), just="center",
                  footprint=fp, fields=f)
        sh.w((x + 22, y - 1), (x + 6, y - 1)); sh.gnd(x + 6, y - 1)
        for i, net in enumerate(("VIO", "SDA", "SCL")):
            sh.w((x + 22, y + i), (x + 18, y + i)); sh.label(f"{net}_{s}", x + 18, y + i, 180)
    sh.gnd(x + 24, 32)
    # ESD array: footprint reserved, not fitted
    dx, dy = x + 52, 20
    sh.symbol("Power_Protection:TPD4E05U06DQA", f"D{first}", "TPD4E05U06（不上件）", dx, dy, ref_at=(dx, dy - 5.4),
              val_at=(dx, dy - 4.5), just="center", dnp=True,
              fields={"MPN": "TPD4E05U06DQAR", "LCSC": "C138714", "Note": "ESD 預留；每線 0.5 pF；認明 TI 原廠"})
    sh.w((dx - 5, dy - 1), (dx - 7, dy - 1)); sh.label(f"SDA_{s}", dx - 7, dy - 1, 180)
    sh.w((dx - 5, dy + 1), (dx - 7, dy + 1)); sh.label(f"SCL_{s}", dx - 7, dy + 1, 180)
    sh.w((dx + 5, dy - 1), (dx + 7, dy - 1)); sh.label(f"VIO_{s}", dx + 7, dy - 1)
    for px, py in ((-5, -3), (-5, 3), (5, -3), (5, 3), (5, 1)):
        sh.nc(dx + px, dy + py)
    sh.gnd(dx, dy + 5)


def switched_pullups(sh: Sheet, x: float, s: str, ref: str, first: int) -> None:
    """Quad bus switch between VCCx and the pull-up resistors: 4.7k and 2.2k for SDA and SCL."""
    y = 80
    ic(sh, "I2C_Board:SN74CB3Q3125PW", ref, "SN74CB3Q3125", x, y, 9, "SN74CB3Q3125PWR", "C2653302",
       ref_at=(x - 1, y - 11.2), val_at=(x - 1, y - 10.3), just="right")
    sh.w((x, y - 11), (x, y - 13), (x + 6, y - 13)); sh.v33(x, y - 13); sh.c(f"C{first}", "100nF", x + 6, y - 13)
    sh.gnd(x, y + 13)
    pins = (y - 7, y - 4, y - 1, y + 2)
    for a in pins:
        sh.w((x - 7, a), (x - 9, a))
    sh.w((x - 9, pins[0]), (x - 9, pins[1]), (x - 9, pins[2]), (x - 9, pins[3]))
    sh.w((x - 9, pins[0]), (x - 20, pins[0])); sh.label(f"VCC{s}", x - 20, pins[0], 180); sh.c(f"C{first + 1}", "100nF", x - 17, pins[0])
    for i, (net, val) in enumerate((("SDA", "4.7k"), ("SCL", "4.7k"), ("SDA", "2.2k"), ("SCL", "2.2k"))):
        sh.r(f"R{first + i}", val, x + 9, pins[i], h=True); sh.w((x + 7, pins[i]), (x + 9, pins[i]))
        sh.w((x + 12, pins[i]), (x + 14, pins[i])); sh.label(f"{net}_{s}", x + 14, pins[i])
    for top, val in ((y + 5, "4K7"), (y + 8, "2K2")):
        sh.w((x - 7, top), (x - 12, top)); sh.w((x - 7, top + 1), (x - 9, top + 1), (x - 9, top))
        sh.label(f"nPU_{s}_{val}", x - 12, top, 180)


def page_i2c(sh: Sheet) -> None:
    side(sh, 8, "A", 501, "A 側連接器（低壓側，1.2～3.3 V）")
    side(sh, 90, "B", 503, "B 側連接器（高壓側，1.8～5.0 V）")

    sh.text("電平轉換器", 40, 38, 2.5, True)
    ic(sh, "Interface:PCA9306", "U501", "PCA9306DCT", 78, 54, 0, "PCA9306DCTR", "C123752",
       ref_at=(81.6, 57), val_at=(81.6, 57.9), just="left", footprint="Package_SO:SSOP-8_2.95x2.8mm_P0.65mm")
    sh.gnd(78, 59)
    for pin_y, net in ((54, "SCL"), (55, "SDA")):
        sh.w((74, pin_y), (70, pin_y)); sh.label(f"{net}_A", 70, pin_y, 180)
        sh.w((82, pin_y), (86, pin_y)); sh.label(f"{net}_B", 86, pin_y)
    sh.w((77, 49), (77, 45), (58, 45)); sh.label("VCCA", 58, 45, 180); sh.c("C501", "100nF", 63, 45)
    sh.flag(91, 45)      # VREF2 is a power input that is fed through R501
    # EN and VREF2 are one node: 200k to VCCB, 100 pF to ground, pulled low by the MCU to switch off
    sh.w((79, 49), (79, 45), (106, 45)); sh.w((82, 53), (95, 53), (95, 45)); sh.w((95, 49), (98, 49), (98, 51)); sh.net("XLAT_EN", 98, 49)
    # Q501 holds EN low whenever the MCU does not actively enable the translator, also during reset (RV-1)
    ic(sh, "Transistor_FET:BSS138", "Q501", "BSS138LT1G", 99, 53, 0, "BSS138LT1G", "C82045", mirror=True,
       ref_at=(100, 54.8), val_at=(100, 55.7), just="right"); sh.gnd(98, 55)   # mirrored: text runs to the right
    sh.v33(109, 50); sh.r("R502", "10k", 109, 50); sh.w((101, 53), (114, 53)); sh.label("nXLAT_EN", 114, 53)
    sh.c("C502", "100pF", 86, 45, diel="C0G", fields={"Note": "靠近 U501 第 7 腳"}); sh.tp("TP501", "XLAT_EN", 101, 45)
    sh.r("R501", "200k", 106, 45, h=True); sh.w((109, 45), (112, 45)); sh.label("VCCB", 112, 45)

    sh.text("A 側可切換上拉", 8, 62, 2.5, True); switched_pullups(sh, 40, "A", "U502", 511)
    sh.text("B 側可切換上拉", 98, 62, 2.5, True); switched_pullups(sh, 130, "B", "U503", 521)
    sh.text("控制腳上拉（預設全關）", 68, 66, 2, True)
    pullups(sh, 69, 72, [("R531", "10k", "nPU_A_4K7"), ("R532", "10k", "nPU_A_2K2"),
                         ("R533", "10k", "nPU_B_4K7"), ("R534", "10k", "nPU_B_2K2")])
    sh.text("設計說明\n"
            "1. 上拉開關接在 VCCx 與電阻之間；關斷時每顆 4 pF（最大 5 pF）經電阻掛在匯流排上。沒有 1k 檔位（Q-31）。\n"
            "2. nPU_x 低電位導通；同側 SDA、SCL 一起切換（Q-15）。4.7k 與 2.2k 不可同時導通。\n"
            "3. 板子斷電時開關有 Ioff 隔離：每顆漏電 <= 1 uA（到 5.5 V）。\n"
            "4. nXLAT_EN 低電位才啟用轉換器；MCU 重置或未上電時由 R502 讓 Q501 導通，轉換器關閉（RV-1）。\n"
            "5. 匯流排不放測試點，避免增加電容；量測用排針。VIO_x 的分壓與門檻切換畫在 AFE 頁。", 8, 98)


def main() -> None:
    target = OUT / "i2c.kicad_sch"
    if target.exists() and "--force" not in sys.argv:
        sys.exit("i2c.kicad_sch already exists; use --force to overwrite manual edits")
    write_lib()
    sh = new_sheet(Library(LIB), "i2c")
    page_i2c(sh)
    sh.write(OUT, str(uuid.uuid5(NS, "file/i2c")))
    root()
    print("wrote i2c and the root sheet")


if __name__ == "__main__":
    main()
