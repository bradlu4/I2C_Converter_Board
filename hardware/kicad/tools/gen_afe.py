"""Generates the AFE pages (rev A draft): 3a sampling front end and comparators, 3b comparator thresholds.

Same rules as gen_power.py: initial generation only, the .kicad_sch files are the master afterwards.
The other pages are not touched; the symbol library and the root sheet are rewritten.

Design basis: docs/spec/spec_v1.1.md 5.2, 5.3 and the datasheets LTC6268/6269, MAX961-MAX999 (19-1129),
TMUX1574 (SCDS391C), OPA4376 (SBOS406G) and Knowles JZ series (V-7531 rev G).

Usage:  python gen_afe.py [--force]
"""
from __future__ import annotations

import sys
import uuid

from gen_power import LIB, OUT, ic, new_sheet, root, write_lib
from kisch import NS, Library, Sheet

R5M1 = {"Manufacturer": "Vishay", "MPN": "MCU0805MD5104BP500", "TCR": "25 ppm/K", "Note": "LCSC 無貨；DigiKey 可購"}
C4P = {"MPN": "GJM1555C1H4R0WB01D", "LCSC": "C883563", "Tolerance": "0.05pF"}
C1P = {"MPN": "GJM1555C1H1R0WB01D", "LCSC": "C72134", "Tolerance": "0.05pF"}
TRIM = {"Manufacturer": "Knowles Voltronics", "MPN": "JZ030", "LCSC": "C5454540",
        "Note": "第 2 腳（轉子）接地；用陶瓷起子調整；不可波焊、不可塗鎖固漆"}
# Threshold divider, 0.1 %, 10 ppm/K: 13k / 2k + 2k / 3k gives exactly 0.35 and 0.15 of the source.
# 25 ppm/K parts exceed the 1.2 V tier in the worst case (hardware/sim/SIM-8/run_sim8_divider.py).
R13K, R2K, R3K = ({"Manufacturer": "Panasonic", "MPN": f"ERA-3ARB{code}V", "TCR": "10 ppm/K"} for code in ("133", "202", "302"))
R20K = {"MPN": "RT0603BRD0720KL", "LCSC": "C723637"}


def opamp(sh: Sheet, lib_id: str, ref: str, value: str, x: float, y: float, unit: int, fp: str, fields: dict) -> None:
    """Unity-gain buffer: + input at (x, y), output node at (x + 7, y + 1), feedback loop below."""
    sh.symbol(lib_id, ref, value, x + 3, y + 1, unit=unit, ref_at=(x + 3.4, y - 1.4), val_at=(x + 3.4, y - 0.5),
              footprint=fp, fields=fields)
    sh.w((x + 6, y + 1), (x + 7, y + 1), (x + 7, y + 4), (x - 1, y + 4), (x - 1, y + 2), (x, y + 2))


LTC = ("Amplifier_Operational:LTC6269xMS8E", "LTC6269IMS8E", "Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm",
       {"MPN": "LTC6269IMS8E#PBF", "Note": "或 LTC6269HMS8E#PBF；不可用 -10 版（增益 1 不穩定）"})
OPA = ("Amplifier_Operational:OPA4376", "OPA4376", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
       {"MPN": "OPA4376AIPWR", "LCSC": "C529552"})


def channel(sh: Sheet, x: float, y: float, sig: str, s: str, k: int, amp: str, unit: int, cmp_ref: str) -> None:
    """One bus line: compensated attenuator, buffer, ADC drive RC and the 30 % / 70 % comparator pair."""
    net = f"{sig}_{s}"
    sh.text(net, x, y - 5, 2, True)
    # attenuator: R1 || C1 to the bus, R2 || (C2 + trimmer) to ground
    sh.label(net, x + 9, y, 180); sh.w((x + 9, y), (x + 12, y)); sh.w((x + 11, y), (x + 11, y + 5), (x + 12, y + 5))
    sh.r(f"R{k}", "5.1M", x + 12, y, h=True, size="0805", tol="0.1%", fields=R5M1)
    sh.c(f"C{k}", "4pF", x + 12, y + 5, h=True, gap=1.7, diel="C0G", fields=C4P)
    sh.w((x + 15, y + 5), (x + 16, y + 5), (x + 16, y)); sh.w((x + 15, y), (x + 38, y))
    sh.r(f"R{k + 1}", "5.1M", x + 19, y, size="0805", tol="0.1%", fields=R5M1); sh.gnd(x + 19, y + 3)
    sh.c(f"C{k + 1}", "1pF", x + 26, y, diel="C0G", fields=C1P)
    sh.vert("Device:C_Trim", f"C{k + 2}", "1.5-3pF", x + 31, y, footprint="I2C_Board:C_Trimmer_Knowles_JZ_4.5x3.2mm",
            fields=TRIM); sh.gnd(x + 31, y + 3)
    lib_id, val, fp, f = LTC
    opamp(sh, lib_id, amp, val, x + 38, y, unit, fp, f)
    # ADC drive RC
    sh.w((x + 45, y + 1), (x + 53, y + 1)); sh.r(f"R{k + 2}", "100", x + 53, y + 1, h=True)
    sh.w((x + 56, y + 1), (x + 68, y + 1)); sh.c(f"C{k + 3}", "330pF", x + 58, y + 1, diel="C0G")
    sh.tp(f"TP{k}", f"ADC_{net}", x + 65, y + 1); sh.label(f"ADC_{net}", x + 68, y + 1)
    # comparators; A = 30 %, B = 70 %. The tap is the op-amp output, before the RC
    cx, cy = x + 58, y + 17
    sh.w((x + 48, y + 1), (x + 48, cy - 2), (cx - 7, cy - 2)); sh.w((x + 48, cy - 3), (cx - 7, cy - 3))
    ic(sh, "I2C_Board:MAX962ESA", cmp_ref, "MAX962ESA+", cx, cy, 5, "MAX962ESA+T", "",
       ref_at=(cx - 5, cy - 6.4), val_at=(cx + 5, cy + 5.8), just="left")
    for i, pct in enumerate(("30", "70")):
        sh.w((cx - 7, cy + 1 + 2 * i), (cx - 11, cy + 1 + 2 * i)); sh.label(f"VTH_{s}_{pct}", cx - 11, cy + 1 + 2 * i, 180)
        yo = cy - 2 + 4 * i
        sh.r(f"R{k + 3 + i}", "33", cx + 8, yo, h=True); sh.w((cx + 7, yo), (cx + 8, yo))
        sh.w((cx + 11, yo), (cx + 12, yo)); sh.label(f"CMP_{net}_{pct}", cx + 12, yo)
        # local bypass at the comparator threshold pins
        bx = x + 14 + 13 * i
        sh.label(f"VTH_{s}_{pct}", bx - 2, y + 15, 180); sh.w((bx - 2, y + 15), (bx, y + 15))
        sh.c(f"C{k + 4 + i}", "100nF", bx, y + 15, fields={"Note": f"靠近 {cmp_ref} 門檻腳"})
    sh.w((cx, cy - 7), (cx, cy - 8), (cx + 10, cy - 8)); sh.label("3V3_AFE", cx + 10, cy - 8)
    sh.c(f"C{k + 6}", "100nF", cx + 8, cy - 8, fields={"Note": f"靠近 {cmp_ref} 第 8 腳"}); sh.gnd(cx, cy + 7)


def amp_supply(sh: Sheet, x: float, y: float, lib_unit: tuple, ref: str, unit: int, first: int, vee: bool) -> None:
    """Supply unit of a multi-unit op-amp with its bypass capacitors."""
    lib_id, val, fp, f = lib_unit
    sh.symbol(lib_id, ref, val, x, y, unit=unit, ref_at=(x + 1, y - 0.6), val_at=(x + 1, y + 0.4), footprint=fp, fields=f)
    sh.w((x - 1, y - 3), (x - 1, y - 5), (x + 25, y - 5)); sh.label("3V3_AFE", x + 25, y - 5)
    sh.c(f"C{first}", "100nF", x + 12, y - 5); sh.c(f"C{first + 1}", "1uF", x + 18, y - 5, size="0603")
    if vee:
        sh.w((x - 1, y + 3), (x + 25, y + 3)); sh.label("AFE_VEE", x + 25, y + 3)
        sh.c(f"C{first + 2}", "100nF", x + 12, y + 3); sh.c(f"C{first + 3}", "1uF", x + 18, y + 3, size="0603")
    else:
        sh.gnd(x - 1, y + 3)


def page_afe(sh: Sheet) -> None:
    for col, (s, amp) in enumerate((("A", "U601"), ("B", "U602"))):
        for row, sig in enumerate(("SDA", "SCL")):
            i = 2 * col + row
            channel(sh, 4 + 80 * col, 13 + 32 * row, sig, s, 601 + 10 * i, amp, row + 1, f"U{603 + i}")
        amp_supply(sh, 16 + 80 * col, 84, LTC, amp, 3, 641 + 10 * col, True)
    sh.text("設計說明\n"
            "1. 衰減比 0.5；補償條件 R1 x C1 = R2 x C2tot。C2tot = C2 1 pF + 微調電容 + 運放輸入 0.45 pF（典型）+ 走線。\n"
            "   C2 + 微調電容保證可調 2.5～4.0 pF（JZ030：最小 <= 1.5 pF、最大 >= 3.0 pF）；出廠逐通道調到 |m| <= 3%。\n"
            "2. R1、C1 緊靠匯流排取樣點；衰減器節點不放測試點，節點下方避免鋪銅，走線越短越好。\n"
            "3. 運放輸出端的比較器負載設計值 <= 8 pF、上限 10 pF；該節點也不放測試點，量測改用 ADC 側的 TP。\n"
            "4. 比較器同一封裝做同一條線的 30%（A）與 70%（B），兩顆延遲差 <= 1 ns。輸出高電位 = 線電壓高於門檻。\n"
            "5. 每個門檻腳旁放 100 nF；門檻在 3b 頁產生。33 ohm 降低輸出邊緣的振鈴，兩顆相同、不影響時間差。\n"
            "6. 運放用 3V3_AFE（>= 3.25 V）與 AFE_VEE（-0.232 V）；AFE_VEE 穩定後才量測。", 8, 97)


def threshold_side(sh: Sheet, y: float, s: str, k: int, sw: str, units: tuple[int, int], title: str) -> None:
    """Dividers from VIO_x and VCCx, source switch and the two threshold buffers of one side."""
    sh.text(title, 6, y - 7, 2, True)
    for j, (x, src) in enumerate(((14, "VIO"), (33, "VCC"))):
        sh.label(f"{src}_{s}", x - 2, y, 180) if src == "VIO" else sh.label(f"VCC{s}", x - 2, y, 180)
        sh.w((x - 2, y), (x, y), (x, y + 1))
        for i, (val, f) in enumerate((("13k", R13K), ("2k", R2K), ("2k", R2K), ("3k", R3K))):
            sh.r(f"R{k + 4 * j + i}", val, x, y + 1 + 3 * i, size="0603", tol="0.1%", fields=f)
        sh.gnd(x, y + 13)
        for dy, pct in ((4, "70"), (10, "30")):
            sh.w((x, y + dy), (x + 10, y + dy)); sh.net(f"T{s}{pct}_{src}", x + 10, y + dy, 180)
    # VIO_x readback, separate divider so that ADC leakage does not move the thresholds
    x = 52
    sh.label(f"VIO_{s}", x - 2, y, 180); sh.w((x - 2, y), (x, y), (x, y + 1))
    sh.r(f"R{k + 8}", "20k", x, y + 1, size="0603", tol="0.1%", fields=R20K)
    sh.r(f"R{k + 9}", "20k", x, y + 4, size="0603", tol="0.1%", fields=R20K); sh.gnd(x, y + 7)
    sh.w((x, y + 4), (x + 11, y + 4)); sh.net(f"VIO_{s}_DIV2", x + 5.5, y + 4); sh.c(f"C{k}", "100nF", x + 11, y + 4)
    # source switch: SEL low = VIO_x (SxA), SEL high = VCCx (SxB)
    cx, cy = 88, y + 9
    ic(sh, "Analog_Switch:TMUX1574PW", sw, "TMUX1574", cx, cy, 0, "TMUX1574PWR", "C2673443",
       ref_at=(cx - 1, cy - 10.4), val_at=(cx - 1, cy - 9.3), just="left", mirror=True)
    sh.w((cx, cy - 9), (cx, cy - 11), (cx + 6, cy - 11)); sh.v33(cx, cy - 11); sh.c(f"C{k + 1}", "100nF", cx + 6, cy - 11)
    sh.gnd(cx, cy + 9)
    for dy, name in ((-6, f"T{s}70_VIO"), (-5, f"T{s}70_VCC"), (-3, f"T{s}30_VIO"), (-2, f"T{s}30_VCC"), (0, f"VIO_{s}_DIV2")):
        sh.w((cx - 5, cy + dy), (cx - 13, cy + dy)); sh.net(name, cx - 13, cy + dy)
    sh.w((cx - 5, cy + 1), (cx - 6, cy + 1), (cx - 6, cy))
    sh.w((cx - 5, cy + 3), (cx - 6, cy + 3), (cx - 6, cy + 4), (cx - 5, cy + 4)); sh.gnd(cx - 6, cy + 4)
    sh.w((cx + 5, cy + 4), (cx + 6, cy + 4)); sh.gnd(cx + 6, cy + 4)
    sh.w((cx + 5, cy + 1), (cx + 8, cy + 1)); sh.label(f"ADC_VIO_{s}", cx + 8, cy + 1)
    sh.w((cx + 5, cy + 7), (cx + 6, cy + 7)); sh.gnd(cx + 6, cy + 7)
    sh.w((cx + 5, cy + 6), (cx + 13, cy + 6)); sh.label(f"THR_SEL_{s}", cx + 13, cy + 6)
    sh.r(f"R{k + 10}", "100k", cx + 10, cy + 6); sh.gnd(cx + 10, cy + 9)
    # buffers: 70 % on top, 30 % below; 2.2 ohm + 4.7 uF, feedback from the op-amp output
    lib_id, val, fp, f = OPA
    for i, (pct, unit, yo) in enumerate((("70", units[0], y + 4), ("30", units[1], y + 12))):
        opamp(sh, lib_id, "U703", val, 116, yo, unit, fp, f)
        sh.w((123, yo + 1), (125, yo + 1)); sh.r(f"R{k + 11 + i}", "2.2", 125, yo + 1, h=True)
        sh.w((128, yo + 1), (142, yo + 1)); sh.c(f"C{k + 2 + i}", "4.7uF/10V", 131, yo + 1, size="0603")
        sh.tp(f"TP{k + i}", f"VTH_{s}_{pct}", 138, yo + 1); sh.label(f"VTH_{s}_{pct}", 142, yo + 1)
    sh.w((cx + 5, cy - 5), (116, cy - 5)); sh.w((cx + 5, cy - 2), (113, cy - 2), (113, y + 12), (116, y + 12))


def page_thr(sh: Sheet) -> None:
    threshold_side(sh, 14, "A", 701, "U701", (1, 2), "A 側門檻（VIO_A 有接時取 VIO_A，浮接時取 VCCA）")
    threshold_side(sh, 47, "B", 721, "U702", (3, 4), "B 側門檻（VIO_B 有接時取 VIO_B，浮接時取 VCCB）")
    sh.text("門檻緩衝電源", 6, 72, 2, True)
    amp_supply(sh, 14, 82, OPA, "U703", 5, 741, False)
    sh.text("設計說明\n"
            "1. 分壓 13k / 2k+2k / 3k（0.1%、10 ppm/K，不可換成 25 ppm/K）：分接點剛好是來源的 0.35 與 0.15，等於衰減後的 70% 與 30%。\n"
            "2. THR_SEL_x 低電位取 VIO_x、高電位取 VCCx；只在轉換器關閉時切換，切換後等門檻穩定才量測。\n"
            "3. VIO_x 在 5.5 V 時共從 DUT 取用約 0.41 mA（門檻分壓 0.28 mA + 回讀分壓 0.14 mA）；浮接時約 13 kohm 對地。\n"
            "4. VIO_x 回讀經同一顆開關的第 3 通道（SxA、SxB 同接），所以不受 THR_SEL_x 影響，板子斷電時也與 MCU 隔離。\n"
            "   ADC_VIO_x = VIO_x / 2，5.5 V 時 2.75 V。VCCA／VCCB 的回讀分壓畫在 MCU 頁。\n"
            "5. 分接點最高 1.93 V：低於 TMUX1574 斷電隔離的 3.6 V 上限，也低於 OPA4376 低偏移範圍上限（3V3_AFE - 1.3 V）。\n"
            "6. 緩衝輸出 2.2 ohm + 4.7 uF，回授取自運放輸出；4.7 uF 不可換成 10 nF 級的小電容（會接近不穩定）。", 60, 78)


def main() -> None:
    pages = {"afe": page_afe, "thr": page_thr}
    if any((OUT / f"{p}.kicad_sch").exists() for p in pages) and "--force" not in sys.argv:
        sys.exit("AFE pages already exist; use --force to overwrite manual edits")
    write_lib()
    lib = Library(LIB)
    for name, draw in pages.items():
        sh = new_sheet(lib, name)
        draw(sh)
        sh.write(OUT, str(uuid.uuid5(NS, "file/" + name)))
    root()
    print("wrote", ", ".join(pages), "and the root sheet")


if __name__ == "__main__":
    main()
