"""Generates the power pages (rev A draft) of the I2C converter board schematic.

Initial generation only: once the sheets have been edited in KiCad, the .kicad_sch files are the
master. The script therefore refuses to overwrite them unless --force is given.

Design basis: docs/spec/spec_v1.1.md 5.4, docs/research (Q-21, Q-22, Q-25, Q-27) and the TI / ADI /
Microchip datasheets quoted there.

Usage:  python gen_power.py [--force]
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

from kisch import NS, U, Library, Sheet, dump, make_symbol, n, q

OUT = Path(__file__).resolve().parents[1]
PROJECT = "I2C_Converter_Board"
LIB = OUT / "lib" / "I2C_Board.kicad_sym"
FP_L = "I2C_Board:L_Coilcraft_XFL4020"
ROOT_UUID = str(uuid.uuid5(NS, "root"))

SYMBOLS = [
    # TI SLVSFC9C figure 5-1 / table 5-1 (RPW, 10 pins)
    make_symbol("TPS259470A", "U", "I2C_Board:Texas_RPW0010A_VQFN-HR-10_2x2mm", "https://www.ti.com/lit/ds/symlink/tps25947.pdf",
                "eFuse 2.7-23 V, reverse polarity and reverse current blocking, OVLO, AUXOFF, auto-retry", 7, 6, -4, [
        ("5", "IN", "power_in", "L", 4), ("1", "EN/UVLO", "input", "L", 1), ("2", "OVLO", "input", "L", -2),
        ("6", "OUT", "passive", "R", 4), ("3", "AUXOFF", "open_collector", "R", 1),
        ("4", "~{FLT}", "open_collector", "R", -2), ("10", "ITIMER", "passive", "B", -4),
        ("7", "DVDT", "passive", "B", -1.5), ("9", "ILM", "passive", "B", 1), ("8", "GND", "power_in", "B", 4)]),
    # TI SLVSC58B section 6 (RNM, 15 pins)
    make_symbol("TPS63070", "U", "I2C_Board:Texas_RNM0015A_VQFN-15_2.5x3mm_P0.5mm", "https://www.ti.com/lit/ds/symlink/tps63070.pdf",
                "Buck-boost converter, 2-16 V in, 2.5-9 V out, 2 A", 6, 6, -7, [
        (["12", "13"], "VIN", "power_in", "L", 4), ("14", "EN", "input", "L", 1), ("1", "PS/SYNC", "input", "L", -1),
        ("15", "VSEL", "input", "L", -3), ("3", "VAUX", "passive", "L", -5), (["7", "8"], "VOUT", "power_out", "R", 4),
        ("5", "FB", "input", "R", 0), ("6", "FB2", "passive", "R", -2), ("2", "PG", "open_collector", "R", -5),
        ("11", "L1", "passive", "T", -3), ("9", "L2", "passive", "T", 3), ("4", "GND", "power_in", "B", -2),
        ("10", "PGND", "power_in", "B", 2)]),
    # TI SBAS804G table 5-1, REF34xx DBV (not the REF34xxT pinout)
    make_symbol("REF3430IDBV", "U", "Package_TO_SOT_SMD:SOT-23-6", "https://www.ti.com/lit/ds/symlink/ref34.pdf",
                "3.0 V reference, 0.05 %, 6 ppm/C, SOT-23-6 (REF3430T has a different pinout)", 5, 4, -5, [
        ("4", "IN", "power_in", "L", 2), ("3", "EN", "input", "L", -1), ("6", "OUT_F", "power_out", "R", 2),
        ("5", "OUT_S", "input", "R", -1), ("1", "GND_F", "power_in", "B", -1.5), ("2", "GND_S", "power_in", "B", 1.5)]),
    # ADI/LTC 3090fa, DD package (10-lead DFN, exposed pad 11 = IN)
    make_symbol("LT3090EDD", "U", "Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.65x2.38mm",
                "https://www.analog.com/media/en/technical-documentation/data-sheets/3090fa.pdf",
                "Negative LDO, 600 mA, adjustable to 0 V, 50 uA SET current; exposed pad is IN", 5, 6, -6, [
        (["1", "2", "11"], "IN", "power_in", "L", 4), ("6", "~{SHDN}", "input", "L", 1),
        ("4", "IMONP", "passive", "L", -1), ("3", "ILIM", "passive", "L", -3), (["9", "10"], "OUT", "power_out", "R", 4),
        ("7", "SET", "passive", "R", -1), ("8", "GND", "power_in", "B", -2), ("5", "IMONN", "passive", "B", 2)]),
    # TI SCDS143E table 4-1, PW package (used on the I2C page)
    make_symbol("SN74CB3Q3125PW", "U", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "https://www.ti.com/lit/ds/symlink/sn74cb3q3125.pdf",
                "Quad FET bus switch, 0-5 V signals from 3.3 V supply, Ioff power-off isolation", 5, 9, -11, [
        ("2", "1A", "passive", "L", 7), ("5", "2A", "passive", "L", 4), ("9", "3A", "passive", "L", 1), ("12", "4A", "passive", "L", -2),
        ("3", "1B", "passive", "R", 7), ("6", "2B", "passive", "R", 4), ("8", "3B", "passive", "R", 1), ("11", "4B", "passive", "R", -2),
        ("1", "~{1OE}", "input", "L", -5), ("4", "~{2OE}", "input", "L", -6), ("10", "~{3OE}", "input", "L", -8), ("13", "~{4OE}", "input", "L", -9),
        ("14", "VCC", "power_in", "T", 0), ("7", "GND", "power_in", "B", 0)]),
    # Maxim 19-1129, MAX962 SO-8 (used on the AFE page)
    make_symbol("MAX962ESA", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX961-MAX999.pdf",
                "Dual 4.5 ns comparator, push-pull outputs, 3-5 V; SO-8 only (the uMAX version has a larger offset)", 5, 5, -5, [
        ("1", "INA+", "input", "L", 3), ("3", "INB+", "input", "L", 2), ("2", "INA-", "input", "L", -1), ("4", "INB-", "input", "L", -3),
        ("7", "QA", "output", "R", 2), ("6", "QB", "output", "R", -2), ("8", "VCC", "power_in", "T", 0), ("5", "GND", "power_in", "B", 0)]),
]

# Sub-sheets in page order: file name, title. Shared with the generators of the other pages.
SHEETS = [("pwr_input", "6a 電源輸入與合併"), ("pwr_rails", "6b V6、3V3、3V8、AFE 3.3 V"),
          ("pwr_vccx", "6c VCCA／VCCB 可調電源"), ("pwr_analog", "6d VDDA、VREF+、AFE_VEE"),
          ("i2c", "1-2 介面、電平轉換與上拉"), ("afe", "3a 取樣前端與比較器"), ("thr", "3b 比較器門檻與 VIO 回讀"),
          ("mcu", "4a MCU"), ("mcu_io", "4b 除錯、電源回讀與預留 Flash"), ("usb", "5 USB Type-C")]


def ic(sh, lib_id, ref, val, x, y, top, mpn, lcsc, **kw):
    """IC with reference and value above the body and ordering data as fields."""
    f = {"MPN": mpn}
    if lcsc:
        f["LCSC"] = lcsc
    f |= kw.pop("extra", {})
    return sh.symbol(lib_id, ref, val, x, y, ref_at=kw.pop("ref_at", (x, y - top - 1.6)),
                     val_at=kw.pop("val_at", (x, y - top - 0.7)), just=kw.pop("just", "center"), fields=f, **kw)


def pullups(sh, x, y, rows):
    """Row of pull-ups to +3V3 with the net label underneath."""
    for i, (ref, val, net) in enumerate(rows):
        xi = x + 7 * i
        sh.v33(xi, y)
        sh.r(ref, val, xi, y)
        sh.label(net, xi, y + 3, 270)


def page_input(sh: Sheet) -> None:
    sh.text("DC jack 通道（優先）", 8, 10, 2.5, True)
    sh.symbol("Connector:Barrel_Jack_Switch", "J101", "5.5x2.1mm 中心正極", 14, 27, ref_at=(14, 23.7),
              val_at=(14, 24.6), just="center", footprint="Connector_BarrelJack:BarrelJack_Wuerth_6941xx301002",
              fields={"Manufacturer": "Wuerth Elektronik", "MPN": "694106301002",
                      "Note": "中心針 2.0 mm，配 5.5x2.1 mm 插頭；30 V／5 A；第 3 腳只供插入偵測"})
    sh.w((17, 28), (18, 28), (18, 29)); sh.gnd(18, 29); sh.flag(18, 28); sh.nc(17, 27)
    sh.w((17, 26), (71, 26))
    sh.label("DCIN", 21, 24, 90); sh.w((21, 24), (21, 26)); sh.flag(24, 26)
    sh.vert("Diode:SMAJ13CA", "D101", "SMAJ13CA", 28, 26, rot=90, fields={"MPN": "SMAJ13CA", "LCSC": "C501890", "Note": "必須雙向"})
    sh.gnd(28, 29)
    sh.c("C101", "4.7uF/50V", 37, 26, size="1206", fields={"Note": "偏壓後有效值約 2.2uF（規格 5.4）"})
    sh.r("R101", "0.68R", 45, 26, size="2512", fields={"Note": "耐脈衝型；反接阻尼，不串在電源路徑；脈衝能力待向原廠確認"})
    sh.w((45, 29), (45, 30)); sh.w((45, 30), (52, 30))
    for ref, x in (("C102", 45), ("C103", 52)):
        sh.c(ref, "22uF/25V", x, 30, size="1210", fields={"Note": "無極性陶瓷；兩顆合計偏壓後有效值約 22uF（待核對偏壓曲線）"})
    sh.r("R102", "475k", 61, 26); sh.r("R103", "115k", 61, 29); sh.r("R104", "52.3k", 61, 32); sh.gnd(61, 35)
    sh.tp("TP102", "DCIN", 56, 26)
    sh.w((61, 29), (71, 29)); sh.w((61, 32), (71, 32))
    ic(sh, "I2C_Board:TPS259470A", "U101", "TPS259470A", 80, 30, 6, "TPS259470ARPWR", "C3662799")
    sh.nc(76, 36); sh.c("C104", "3.3nF/50V", 78.5, 36, "l"); sh.r("R105", "3.32k", 81, 36); sh.gnd(81, 39); sh.w((84, 36), (86, 36)); sh.gnd(86, 36)
    sh.w((89, 29), (93, 29)); sh.label("DCIN_ACTIVE", 93, 29)
    sh.w((89, 32), (93, 32)); sh.label("nFLT_DCIN", 93, 32)

    sh.text("USB VBUS 通道", 8, 54, 2.5, True)
    sh.label("VBUS", 14, 68, 180); sh.w((14, 68), (71, 68)); sh.flag(18, 68)
    sh.c("C105", "4.7uF/25V", 25, 68, size="0805"); sh.c("C106", "100nF/50V", 33, 68)
    sh.r("R106", "357k", 45, 68); sh.r("R107", "143k", 45, 71); sh.gnd(45, 74); sh.w((45, 71), (71, 71))
    ic(sh, "I2C_Board:TPS259470A", "U102", "TPS259470A", 80, 72, 6, "TPS259470ARPWR", "C3662799")
    sh.nc(76, 78); sh.c("C107", "3.3nF/50V", 78.5, 78, "l"); sh.r("R108", "4.42k", 81, 78); sh.gnd(81, 81); sh.w((84, 78), (86, 78)); sh.gnd(86, 78)
    # DCIN present -> AUXOFF high -> VBUS channel OVLO above 1.22 V -> VBUS channel off
    sh.w((71, 74), (68, 74), (68, 80), (60, 80))
    sh.v33(49, 77); sh.r("R109", "36.5k", 49, 77); sh.w((49, 80), (57, 80)); sh.label("DCIN_ACTIVE", 45, 80, 180)
    sh.w((45, 80), (49, 80)); sh.r("R110", "100k", 57, 80, h=True); sh.r("R111", "100k", 62, 80); sh.gnd(62, 83)
    sh.w((89, 71), (93, 71)); sh.label("VBUS_ACTIVE", 93, 71)
    sh.w((89, 74), (93, 74)); sh.label("nFLT_VBUS", 93, 74)

    sh.text("VSYS（約 4.4～12 V）", 112, 20, 2.5, True)
    sh.w((89, 26), (150, 26)); sh.w((89, 68), (110, 68), (110, 26))
    sh.vert("Device:C_Polarized", "C108", "220uF/25V", 118, 26, footprint="Capacitor_SMD:CP_Elec_8x10",
            fields={"Note": "Q-26 未定：有效值 >= 150uF，待 PoC-9；定料時要寫明 ESR 上限"}); sh.gnd(118, 29)
    sh.c("C109", "10uF/25V", 128, 26, size="1206"); sh.c("C110", "100nF/50V", 137, 26)
    sh.flag(133, 26); sh.tp("TP101", "VSYS", 146, 26); sh.label("VSYS", 150, 26)
    sh.text("狀態訊號上拉（到 MCU）", 116, 46, 2, True)
    pullups(sh, 120, 52, [("R112", "10k", "nFLT_DCIN"), ("R113", "10k", "nFLT_VBUS"), ("R114", "100k", "VBUS_ACTIVE")])

    sh.text("接地測試點與固定孔", 116, 64, 2, True)
    for i in range(4):
        x = 120 + 10 * i
        sh.tp(f"TP{103 + i}", "GND", x, 71, footprint="TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm"); sh.gnd(x, 71)
        sh.hole(f"H{101 + i}", x, 78)

    sh.text("設計說明\n"
            "1. DCIN：欠壓 4.6／4.2 V、過壓約 14.7 V（14.3～15.3 V）、限流 1.0 A。\n"
            "   過壓後降到約 13.4 V（最差 13.0 V）以下會恢復，高於 12 V +5%（RV-4）。\n"
            "2. VBUS：欠壓 4.2／3.8 V、限流 0.75 A，沒有過壓鎖定（OVLO 用於優先權切換）。\n"
            "3. 接輸入端的分壓上臂 >= 350k，限制反接時流出 EN／OVLO 的電流。\n"
            "4. 切換：DCIN_ACTIVE 高時 VBUS 通道 OVLO 約 1.32～1.42 V（門檻最大 1.223 V）；\n"
            "   低時最高約 0.5 V。3V3 消失時 VBUS 通道自動開啟。\n"
            "   DCIN 沒電時 DCIN_ACTIVE 可能殘留到 1 V，剛好在 MCU 低電位上限，MCU 要以 VBUS_ACTIVE 互相確認。\n"
            "5. dVdt 電容要用 50 V 耐壓。ITIMER 不接，過電流立即限流。\n"
            "6. 反接峰值、限流與切換時間由 PoC-9 實測；不足時 DCIN 前加 PMOS。", 8, 90)


def page_rails(sh: Sheet) -> None:
    # --- V6 ------------------------------------------------------------------------------------
    sh.text("V6（6.0 V，只供 VCCA／VCCB LDO）", 6, 8, 2.5, True)
    sh.label("VSYS", 7, 26, 180); sh.w((7, 26), (40, 26))
    for ref, x, size, diel in (("C201", 9, "0805", "X7R"), ("C202", 16, "0805", "X7R"), ("C203", 23, "0603", "X5R")):
        sh.c(ref, "10uF/25V", x, 26, size=size, diel=diel)
    sh.label("EN_V6", 31, 29, 180); sh.w((31, 29), (40, 29)); sh.r("R201", "100k", 32, 29, "l"); sh.gnd(32, 32)
    ic(sh, "I2C_Board:TPS63070", "U201", "TPS63070", 48, 30, 0, "TPS63070RNMR", "C109322",
       ref_at=(48, 25.5), val_at=(48, 26.5))
    sh.w((34.5, 26), (34.5, 31)); sh.r("R202", "100k", 34.5, 31, h=True, fields={"Note": "省電模式；改接 GND 為強制 PWM"})
    sh.w((37.5, 31), (40, 31))
    sh.w((40, 33), (39, 33)); sh.gnd(39, 33); sh.w((40, 35), (33, 35)); sh.c("C204", "100nF/25V", 33, 35)
    sh.w((45, 22), (45, 19), (46.5, 19)); sh.w((49.5, 19), (51, 19), (51, 22))
    sh.horiz("Device:L", "L201", "1.5uH", 46.5, 19, footprint=FP_L, fields={"MPN": "XFL4020-152MEC", "LCSC": "C3033018"})
    sh.gnd(46, 39); sh.gnd(50, 39)
    sh.w((56, 26), (93, 26)); sh.r("R203", "332k", 61, 26); sh.w((61, 29), (61, 30)); sh.r("R204", "51.1k", 61, 30); sh.gnd(61, 33)
    sh.w((56, 30), (61, 30)); sh.nc(56, 32)
    sh.w((56, 35), (75, 35)); sh.label("PG_V6", 75, 35)
    # power good reads low while V6 is off: pulled up to V6 itself, halved to about 3.0 V (RV-2)
    sh.label("V6", 71, 32, 90); sh.r("R205", "100k", 71, 32); sh.r("R212", "100k", 71, 35); sh.gnd(71, 38)
    sh.c("C205", "10uF/25V", 68, 26, size="0603", diel="X5R")
    for ref, x in (("C206", 75), ("C207", 82)):
        sh.c(ref, "22uF/16V", x, 26, size="0805", diel="X6S")
    sh.tp("TP203", "V6", 88, 26); sh.label("V6", 93, 26)
    # --- 3V3 -----------------------------------------------------------------------------------
    sh.text("3V3 數位（最大約 433 mA）", 98, 8, 2.5, True)
    sh.label("VSYS", 100, 22, 180); sh.w((100, 22), (122, 22), (122, 25))
    sh.c("C208", "10uF/25V", 102, 22, size="1206"); sh.c("C209", "100nF/50V", 109, 22)
    ic(sh, "Regulator_Switching:TPS62132", "U202", "TPS62132", 122, 30, 0, "TPS62132RGTR", "C81563",
       ref_at=(123, 23.5), val_at=(123, 24.5), just="left")
    sh.w((118, 28), (117, 28), (117, 22)); sh.w((118, 29), (112, 29)); sh.c("C210", "3.3nF", 112, 29)
    sh.w((118, 30), (117, 30), (117, 31), (118, 31)); sh.w((117, 31), (117, 33)); sh.gnd(117, 33); sh.gnd(122, 35)
    sh.w((126, 28), (128, 28)); sh.horiz("Device:L", "L202", "2.2uH", 128, 28, footprint=FP_L, fields={"MPN": "XFL4020-222MEC", "LCSC": "C122469"})
    sh.w((131, 28), (155, 28)); sh.w((126, 30), (133, 30), (133, 28)); sh.nc(126, 31); sh.w((126, 32), (127, 32)); sh.gnd(127, 32)
    for ref, x in (("C211", 136), ("C212", 143)):
        sh.c(ref, "22uF/16V", x, 28, size="0805", diel="X6S")
    sh.c("C213", "100nF", 150, 28); sh.flag(140, 28); sh.tp("TP201", "3V3", 147, 28)
    sh.w((155, 28), (155, 27)); sh.v33(155, 27)
    # --- 3V8 and AFE LDO -----------------------------------------------------------------------
    sh.text("3V8 前級（2.5 MHz）", 6, 48, 2.5, True)
    sh.label("VSYS", 16, 62, 180); sh.w((16, 62), (44, 62), (44, 65))
    sh.c("C214", "10uF/25V", 18, 62, size="1206"); sh.c("C215", "100nF/50V", 26, 62)
    ic(sh, "Regulator_Switching:TPS62130", "U203", "TPS62130", 44, 70, 0, "TPS62130RGTR", "C43590",
       ref_at=(45, 63.5), val_at=(45, 64.5), just="left")
    sh.label("EN_AFE", 24, 68, 180); sh.w((24, 68), (40, 68)); sh.r("R206", "100k", 26, 68); sh.gnd(26, 71)
    sh.w((40, 69), (34, 69)); sh.c("C216", "3.3nF", 34, 69)
    sh.w((40, 70), (39, 70), (39, 71), (40, 71)); sh.w((39, 71), (39, 73)); sh.gnd(39, 73); sh.gnd(44, 75)
    sh.w((48, 68), (50, 68)); sh.horiz("Device:L", "L203", "2.2uH", 50, 68, footprint=FP_L, fields={"MPN": "XFL4020-222MEC", "LCSC": "C122469"})
    sh.w((53, 68), (100, 68)); sh.w((48, 70), (55, 70), (55, 68)); sh.nc(48, 71)
    sh.r("R207", "187k", 60, 68); sh.r("R208", "49.9k", 60, 71); sh.gnd(60, 74); sh.w((48, 72), (57, 72), (57, 71), (60, 71))
    for ref, x in (("C217", 68), ("C218", 75)):
        sh.c(ref, "22uF/16V", x, 68, size="0805", diel="X6S")
    sh.net("3V8", 81, 68); sh.flag(65, 68); sh.tp("TP204", "3V8", 94, 68)
    sh.text("AFE 3.3 V（標稱 3.333 V，3.295～3.371 V）", 88, 48, 2.5, True)
    sh.c("C219", "10uF/16V", 87, 68, size="0805")
    ic(sh, "Regulator_Linear:TPS7A90", "U204", "TPS7A90", 104, 71, 0, "TPS7A9001DSKR", "C840111",
       ref_at=(104, 64.7), val_at=(104, 65.7))
    sh.w((100, 69), (98, 69), (98, 68))
    sh.w((100, 71), (96, 71)); sh.gnd(96, 71); sh.w((100, 72), (99, 72), (99, 75), (93, 75)); sh.c("C220", "10nF", 93, 75)
    sh.gnd(104, 75)
    sh.w((108, 68), (142, 68)); sh.r("R209", "15.8k", 115, 68, tol="0.1%"); sh.r("R210", "4.99k", 115, 71, tol="0.1%"); sh.gnd(115, 74)
    sh.w((108, 70), (111, 70), (111, 71), (123, 71)); sh.c("C221", "10nF", 123, 68, gnd=False, diel="C0G")
    sh.c("C222", "10uF/16V", 131, 68, size="0805"); sh.tp("TP202", "3V3_AFE", 137, 68); sh.label("3V3_AFE", 142, 68)
    sh.w((108, 72), (110, 72), (110, 81), (125, 81)); sh.label("3V3_AFE", 119, 78, 90); sh.r("R211", "100k", 119, 78); sh.label("PG_AFE", 125, 81)
    sh.text("設計說明\n"
            "1. V6 = 0.8 x (1 + 332k/51.1k) = 6.00 V；3V8 = 3.80 V；AFE = 3.333 V。\n"
            "2. 3V3 隨 VSYS 啟動；V6、3V8 由 MCU 致能，MCU 未運作時 100k 下拉保持關閉。\n"
            "3. FSW 接地 = 2.5 MHz，避開 TPS7A90 約 1.5 MHz 的漣波抑制最差點。\n"
            "4. TPS7A90 的 C_NR/SS、C_FF、C_OUT 與 datasheet PSRR 曲線的條件相同。\n"
            "5. L202、L203 的第 1 腳（標記端）接 SW，降低 EMI。\n"
            "6. PG 上拉接在各自的輸出，電源關閉時讀低電位（RV-2）。PG_V6 正常約 3.0 V。\n"
            "   韌體致能後仍要等固定時間再判斷，並與 EN_V6、EN_AFE 一起看。", 6, 90)


def page_vccx(sh: Sheet) -> None:
    def rail(y, name, idx, r2, r3, dac):
        b = 300 + idx * 10
        sh.label("V6", 34, y, 180); sh.w((34, y), (57, y)); sh.c(f"C{b + 1}", "2.2uF/16V", 37, y, size="0805")
        sh.label(f"EN_{name}", 47, y + 1, 180); sh.w((47, y + 1), (57, y + 1)); sh.r(f"R{b + 1}", "100k", 50, y + 1); sh.gnd(50, y + 4)
        ic(sh, "Regulator_Linear:TLV76701DRVx", f"U30{idx + 1}", "TLV76701", 60, y + 1, 2, "TLV76701DRVR", "C2863998")
        sh.gnd(60, y + 4); sh.w((59, y + 4), (60, y + 4))
        sh.w((63, y), (128, y)); sh.w((63, y + 1), (66, y + 1), (66, y + 3), (81, y + 3))
        sh.r(f"R{b + 2}", "30.1k", 71, y, tol="0.1%"); sh.r(f"R{b + 3}", r2, 71, y + 3, tol="0.1%"); sh.gnd(71, y + 6)
        sh.r(f"R{b + 4}", r3, 81, y + 3, tol="0.1%", h=True); sh.w((84, y + 3), (94, y + 3))
        sh.c(f"C{b + 2}", "100nF", 87, y + 3); sh.r(f"R{b + 5}", r3, 94, y + 3, tol="0.1%", h=True)
        sh.label(dac, 99, y + 3); sh.w((97, y + 3), (99, y + 3))
        sh.c(f"C{b + 3}", "2.2uF/16V", 107, y, size="0805"); sh.r(f"R{b + 6}", "4.7k", 115, y); sh.gnd(115, y + 3)
        sh.tp(f"TP30{idx + 1}", name, 122, y); sh.label(name, 128, y)

    sh.text("VCCA（1.2～3.3 V）", 24, 10, 2.5, True); rail(20, "VCCA", 0, "13.3k", "11.5k", "VDAC_A")
    sh.text("VCCB（1.8～5.0 V）", 24, 36, 2.5, True); rail(46, "VCCB", 1, "7.87k", "7.87k", "VDAC_B")
    sh.text("設定用 DAC", 24, 62, 2.5, True)
    ic(sh, "Analog_DAC:MCP4728", "U303", "MCP4728", 60, 76, 0, "MCP4728T-E/UN", "C478093",
       ref_at=(61, 72.4), val_at=(61, 73.3), just="left")
    sh.w((60, 73), (60, 68), (36, 68)); sh.v33(48, 68); sh.c("C321", "100nF", 44, 68); sh.c("C322", "10uF/10V", 36, 68, size="0603")
    sh.w((54, 75), (52, 75)); sh.label("I2C_INT_SCL", 52, 75, 180); sh.w((54, 76), (52, 76)); sh.label("I2C_INT_SDA", 52, 76, 180)
    sh.w((54, 77), (53, 77), (53, 79)); sh.gnd(53, 79); sh.nc(54, 78); sh.gnd(60, 80)
    sh.w((66, 75), (68, 75)); sh.label("VDAC_A", 68, 75); sh.w((66, 76), (68, 76)); sh.label("VDAC_B", 68, 76)
    sh.nc(66, 77); sh.nc(66, 78)
    sh.text("板內 I2C 上拉", 96, 62, 2, True)
    pullups(sh, 100, 68, [("R321", "4.7k", "I2C_INT_SCL"), ("R322", "4.7k", "I2C_INT_SDA")])
    sh.text("設計說明\n"
            "1. Vout = 0.8 x (1 + R1/R2 + R1/R3) - Vdac x R1/R3；DAC 越高，輸出越低。\n"
            "2. R3 拆成兩顆等值、中點 100 nF。VCCA 為 2 x 11.5k、VCCB 為 2 x 7.87k（規格 Q-29）。\n"
            "   最差公差下仍保證 VCCA 1.104～3.589 V、VCCB 1.660～5.288 V；硬體最高 3.700／5.453 V。\n"
            "3. 韌體先寫 DAC 再致能 LDO，變更後等 >= 20 ms。DAC 的 EEPROM 生產時燒成滿刻度。\n"
            "4. EN 下拉 100k 不可省：TLV76701 的 EN 內部有上拉。\n"
            "5. VCCA／VCCB 的 ADC 回讀分壓畫在 MCU 頁。零件值待 PoC-8。", 8, 88)


def page_analog(sh: Sheet) -> None:
    sh.text("VDDA 與 ADC 參考 3.0 V", 8, 8, 2.5, True)
    sh.v33(12, 26); sh.w((12, 26), (15, 26))
    sh.horiz("Device:FerriteBead", "FB401", "600R@100MHz", 15, 26, gap=1.7, footprint="Inductor_SMD:L_0603_1608Metric",
             fields={"MPN": "BLM18KG601SN1D", "LCSC": "C85833", "Note": "直流電阻 0.15 ohm（通路商資料）；50 mA 時壓降約 8 mV"})
    sh.w((18, 26), (49, 26)); sh.w((21, 26), (21, 23)); sh.label("VDDA", 21, 23, 90); sh.flag(24, 26)
    sh.c("C401", "1uF", 28, 26, size="0603"); sh.c("C402", "100nF", 35, 26); sh.c("C403", "100nF", 42, 26, fields={"Note": "靠近 U401 IN"})
    ic(sh, "I2C_Board:REF3430IDBV", "U401", "REF3430", 56, 28, 4, "REF3430IDBVR", "C2156866")
    sh.w((49, 29), (47, 29), (47, 26)); sh.gnd(54.5, 35); sh.gnd(57.5, 35)
    sh.w((63, 26), (100, 26)); sh.w((63, 29), (66, 29), (66, 26))
    sh.c("C404", "2.2uF/16V", 71, 26, size="0805", fields={"Note": "有效值 >= 1uF"}); sh.c("C405", "100nF", 80, 26)
    sh.vert("Device:D_Schottky", "D401", "MBR0520L", 88, 23, rot=270, footprint="Diode_SMD:D_SOD-123",
            fields={"MPN": "MBR0520LT1G", "LCSC": "C23848", "Note": "22 mA 時 VF <= 0.35 V；50 C 反向漏電典型 <= 100 uA（無保證值，Q-30）"})
    sh.label("VDDA", 88, 23, 90); sh.tp("TP401", "VREF+", 96, 26); sh.label("VREF+", 100, 26)

    sh.text("AFE_VEE（標稱 -0.232 V，允許 -0.20～-0.30 V）", 8, 44, 2.5, True)
    sh.v33(20, 60); sh.w((20, 60), (42, 60)); sh.c("C411", "4.7uF/10V", 24, 60, size="0603")
    ic(sh, "Regulator_SwitchedCapacitor:LM27761", "U402", "LM27761", 46, 63, 0, "LM27761DSGR", "C129351",
       ref_at=(46, 57), val_at=(46, 58))
    sh.w((42, 61), (39, 61)); sh.label("EN_AFE", 39, 61, 180)
    sh.w((42, 63), (36, 63)); sh.w((42, 66), (36, 66)); sh.c("C412", "1uF/10V", 36, 63, "l", size="0603", gnd=False)
    sh.gnd(46, 68); sh.w((47, 68), (46, 68))
    sh.w((50, 60), (91, 60)); sh.w((50, 62), (55, 62), (55, 63), (60, 63)); sh.r("R411", "360k", 60, 60); sh.r("R412", "499k", 60, 63); sh.gnd(60, 66)
    sh.w((50, 64), (52, 64)); sh.c("C413", "4.7uF/10V", 52, 64, size="0603")
    sh.c("C414", "2.2uF/10V", 67, 60, size="0603"); sh.c("C415", "4.7uF/10V", 75, 60, size="0603"); sh.net("VNEG_2V1", 69, 60); sh.tp("TP412", "VNEG_2V1", 81, 60)
    ic(sh, "I2C_Board:LT3090EDD", "U403", "LT3090", 98, 64, 6, "LT3090EDD#TRPBF", "C580037")
    sh.w((91, 63), (89, 63), (89, 60)); sh.w((91, 65), (89, 65), (89, 63))
    sh.w((91, 67), (85, 67), (85, 66)); sh.r("R413", "75k", 85, 63, "l"); sh.w((85, 63), (85, 60))
    sh.gnd(96, 72); sh.gnd(100, 72)
    sh.w((105, 60), (152, 60)); sh.w((105, 65), (125, 65))
    sh.r("R414", "9.31k", 111, 65); sh.gnd(111, 68); sh.r("R415", "9.31k", 118, 65); sh.gnd(118, 68); sh.c("C416", "100nF", 125, 65)
    sh.c("C417", "10uF/10V", 129, 60, size="0805")
    sh.vert("Device:D_Schottky", "D411", "MBR0520L", 136, 60, rot=90, footprint="Diode_SMD:D_SOD-123",
            fields={"MPN": "MBR0520LT1G", "LCSC": "C23848", "Note": "開機箝位（陽極 AFE_VEE）；承受 >= 92 mA"}); sh.gnd(136, 63)
    sh.vert("Device:D", "D412", "ES1D", 142, 60, rot=270, footprint="Diode_SMD:D_SMA",
            fields={"MPN": "ES1D", "Note": "SET 開路保護（陰極 AFE_VEE）；矽二極體，承受 >= 150 mA"}); sh.gnd(142, 63)
    sh.tp("TP411", "AFE_VEE", 147, 60); sh.label("AFE_VEE", 152, 60)
    sh.text("設計說明\n"
            "1. VDDA 不可接 AFE 3.3 V。MCU 腳位旁的 VDDA 去耦畫在 MCU 頁。\n"
            "2. VREFBUF 必須保持關閉；ADC 換取樣模式後等 >= 0.2 ms。\n"
            "3. 電荷泵輸出 -1.22 x (1 + 360k/499k) = -2.10 V；LT3090 輸入最少要 -1.9 V。\n"
            "4. R_SET 用兩顆 9.31k 並聯（4.655k，-0.233 V）：單顆開路時約 -0.47 V，不會直接掉到 -2.1 V。\n"
            "   兩顆都開路時由 D412 箝位、限流 133 mA（122～144 mA，AFE 最大需 92 mA）。\n"
            "   -0.47 V 與箝位的 -0.75 V 都超出 ADC／比較器的 -0.3 V 上限，只能減輕損害（Q-29）。\n"
            "5. EN_AFE 同時致能 3V8 與電荷泵；韌體由 ADC_VEE 回讀，AFE_VEE 穩定後才量測。", 8, 84)


def new_sheet(lib: Library, name: str) -> Sheet:
    """Empty sub-sheet with its page number and identifiers taken from SHEETS."""
    i = [s[0] for s in SHEETS].index(name)
    return Sheet(lib, PROJECT, name, SHEETS[i][1], f"/{ROOT_UUID}/{uuid.uuid5(NS, 'sheet/' + name)}", str(i + 2))


def mcu_symbol() -> str:
    """Project copy of the KiCad STM32H7S3Z8Tx symbol.

    KiCad types all four VCAP pins as power outputs, so tying them together, which DS14359 (table 28) and AN5935
    (table 4) require, is reported as an error. In the copy VCAP2..4 are passive; nothing else differs.
    """
    node, _, _ = Library(LIB).get("MCU_ST_STM32H7:STM32H7S3Z8Tx")
    node[1] = q("STM32H7S3Z8Tx")
    changed = 0
    for unit in (x for x in node if isinstance(x, list) and x[0] == "symbol"):
        for pin in (x for x in unit if isinstance(x, list) and x[0] == "pin"):
            name = next(x[1] for x in pin if isinstance(x, list) and x[0] == "name").strip('"')
            if name in ("VCAP2", "VCAP3", "VCAP4"):
                pin[1] = "passive"
                changed += 1
    assert changed == 3
    return dump(node)


def write_lib() -> None:
    LIB.parent.mkdir(parents=True, exist_ok=True)
    LIB.write_text('(kicad_symbol_lib (version 20241209) (generator "gen_power") (generator_version "1.0")\n'
                   + "\n".join([*SYMBOLS, mcu_symbol()]) + "\n)\n", encoding="utf-8", newline="\n")


def root() -> None:
    lib = Library(LIB)
    sh = Sheet(lib, PROJECT, PROJECT, "I2C Converter Board - 總圖", f"/{ROOT_UUID}", "1", "A4")
    sh.text("I2C 轉換板 原理圖（rev A 草稿）", 10, 8, 3, True)
    sh.text("六個部分都已畫出草稿：1 介面、2 電平轉換與上拉、3 AFE 與比較器（2 張）、4 MCU（2 張）、5 USB Type-C、6 電源（4 張）\n"
            "狀態：待審查\n"
            "子頁之間用全域標籤連接。規格：docs/spec/spec_v1.1.md", 10, 13)
    extra = []
    for i, (name, title) in enumerate(SHEETS):
        x, y = 6 + 36 * (i % 3), 20 + 13 * (i // 3)
        extra.append(
            f'(sheet (at {n(x * U)} {n(y * U)}) (size {n(32 * U)} {n(7 * U)}) (exclude_from_sim no) (in_bom yes) '
            f'(on_board yes) (dnp no) (stroke (width 0.15) (type solid)) (fill (color 0 0 0 0)) (uuid {q(str(uuid.uuid5(NS, "sheet/" + name)))}) '
            f'(property "Sheetname" {q(title)} (at {n(x * U)} {n((y - .3) * U)} 0) (effects (font (size 1.8 1.8)) (justify left bottom))) '
            f'(property "Sheetfile" {q(name + ".kicad_sch")} (at {n(x * U)} {n((y + 7.3) * U)} 0) (effects (font (size 1.27 1.27)) (justify left top))) '
            f'(instances (project {q(PROJECT)} (path "/{ROOT_UUID}" (page {q(str(i + 2))})))))')
    extra.append('(sheet_instances (path "/" (page "1")))')
    sh.write(OUT, ROOT_UUID, "\n".join(extra))


def main() -> None:
    if any(OUT.glob("pwr_*.kicad_sch")) and "--force" not in sys.argv:
        sys.exit("schematic files already exist; use --force to overwrite manual edits")
    write_lib()
    (OUT / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "I2C_Board")(type "KiCad")'
                                       '(uri "${KIPRJMOD}/lib/I2C_Board.kicad_sym")(options "")(descr ""))\n)\n',
                                       encoding="utf-8", newline="\n")
    pro = OUT / f"{PROJECT}.kicad_pro"
    if not pro.exists():
        pro.write_text(json.dumps({"meta": {"filename": pro.name, "version": 3}}, indent=2) + "\n", encoding="utf-8")
    lib = Library(LIB)
    pages = {"pwr_input": page_input, "pwr_rails": page_rails, "pwr_vccx": page_vccx, "pwr_analog": page_analog}
    for name, draw in pages.items():
        s = new_sheet(lib, name)
        draw(s)
        s.write(OUT, str(uuid.uuid5(NS, "file/" + name)))
    root()
    print("wrote", ", ".join(pages))


if __name__ == "__main__":
    main()
