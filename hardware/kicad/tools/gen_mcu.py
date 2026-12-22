"""Generates the two MCU pages (rev A draft): 4a the STM32H7S3Z8T6 itself, 4b debug, read-back and spare parts.

Same rules as gen_power.py: initial generation only, the .kicad_sch files are the master afterwards.
The other pages are not touched; the symbol library and the root sheet are rewritten.

Design basis: docs/spec/spec_v1.1.md 5.3 and docs/research/MCU頁_腳位與選料.md; ST DS14359 (pin and alternate
function tables, 6.3) and AN5935 rev 3 (table 4 decoupling, 4.2 crystal, 6 boot); AN2606 rev 71 table 149 (boot loader pins).

Usage:  python gen_mcu.py [--force]
"""
from __future__ import annotations

import sys
import uuid

from gen_power import LIB, OUT, ic, new_sheet, root, write_lib
from kisch import NS, Library, Sheet

MCU = "I2C_Board:STM32H7S3Z8Tx"      # project copy, see gen_power.mcu_symbol()

# MCU pin name -> net. Everything that is not listed here or wired in page_mcu() gets a no-connect flag.
SIGNALS = {
    # analog, fast channels INP0, INP1, INP3, INP4 (INP5 spare); slow channels INP8, INP10..INP14
    "PA0": "ADC_SDA_A", "PA1": "ADC_SCL_A", "PA6": "ADC_SDA_B", "PC4": "ADC_SCL_B", "PB1": "ADC_SPARE",
    "PC0": "ADC_VIO_A", "PC1": "ADC_VIO_B", "PC2": "ADC_VCCA", "PC3": "ADC_VCCB", "PA2": "ADC_VBUS",
    "PC5": "ADC_VEE",
    # comparator edges: TIM4 CH1..4 for side A, TIM3 CH1..4 for side B (both AF2, 32 bit)
    "PD12": "CMP_SDA_A_30", "PD13": "CMP_SDA_A_70", "PD14": "CMP_SCL_A_30", "PD15": "CMP_SCL_A_70",
    "PC6": "CMP_SDA_B_30", "PC7": "CMP_SDA_B_70", "PC8": "CMP_SCL_B_30", "PC9": "CMP_SCL_B_70",
    # bus control: only pins that the ROM boot loader does not touch (AN2606 table 149)
    "PC10": "nPU_A_4K7", "PC11": "nPU_A_2K2", "PD2": "nPU_B_4K7", "PD3": "nPU_B_2K2", "PD4": "nXLAT_EN",
    "PA11": "THR_SEL_A", "PA12": "THR_SEL_B", "PB6": "I2C_INT_SCL", "PB7": "I2C_INT_SDA",
    # power control and status; the status pins use six different EXTI lines
    "PE3": "EN_V6", "PE4": "EN_AFE", "PE5": "EN_VCCA", "PE6": "EN_VCCB", "PE0": "PG_V6", "PE1": "PG_AFE",
    "PE2": "DCIN_ACTIVE", "PD5": "nFLT_VBUS", "PD6": "nFLT_DCIN", "PD7": "VBUS_ACTIVE",
    # USB Type-C, page 5; the dead battery pins are tied to their CC pins (AN5225 11.3.1)
    "PM0": "UCPD_CC1", "PM1": "UCPD_CC2", "PM2": "UCPD_CC1", "PM3": "UCPD_CC2", "PM5": "USB_DM", "PM6": "USB_DP",
    # debug and board functions
    "PA13": "SWDIO", "PA14": "SWCLK", "PB3": "SWO", "PD8": "DBG_TX", "PD9": "DBG_RX",
    "PB12": "LED_STAT", "PB13": "LED_ERR", "PB14": "DBG_IO0", "PB15": "DBG_IO1",
    # optional quad SPI flash on XSPIM port 1 (AF9)
    "PO0": "XSPI_NCS", "PO4": "XSPI_CLK", "PP0": "XSPI_IO0", "PP1": "XSPI_IO1", "PP2": "XSPI_IO2", "PP3": "XSPI_IO3",
}


def port(name: str) -> str:
    """'PA13(JTMS/SWDIO)' -> 'PA13'."""
    return name.split("(")[0].split("-")[0]


def page_mcu(sh: Sheet) -> None:
    x0, y0 = 80, 52
    _, names, _ = sh.lib.get(MCU)
    pos = ic(sh, MCU, "U801", "STM32H7S3Z8T6", x0, y0, 0, "STM32H7S3Z8T6", None, ref_at=(x0 + 12, y0 - 38.6),
             val_at=(x0 + 12, y0 - 37.7), just="left", extra={"Alternate": "STM32H7R3Z8T6（同腳位）"})
    at: dict[str, list] = {}
    for num, (_, _, name) in names.items():
        at.setdefault(port(name), []).append(pos[num])
    used = set()

    def pin(name: str):
        used.add(name)
        return at[name][0]

    sh.text("MCU STM32H7S3Z8T6（LQFP144）", 8, 5, 2.5, True)
    for name, net in SIGNALS.items():
        x, y = pin(name)
        s = -1 if x < x0 else 1
        sh.w((x, y), (x + 2 * s, y))
        sh.label(net, x + 2 * s, y, 180 if s < 0 else 0)

    # supplies on top: one bus for VBAT, VDD and the USB transceivers, one for XSPI port 1, VDDA separate
    top = y0 - 39
    bus = sorted(p for n in ("VBAT", "VDD", "VDD33USB", "VDD50USB") for p in at[n])
    for group in (bus, sorted(at["VDDXSPI1"])):
        for p in group:
            sh.w(p, (p[0], top))
        for a, b in zip(group, group[1:]):
            sh.w((a[0], top), (b[0], top))
    sh.v33(bus[0][0], top); sh.v33(at["VDDXSPI1"][-1][0], top)
    x, y = pin("VDDA"); sh.w((x, y), (x, top - 2)); sh.label("VDDA", x, top - 2, 90)
    used |= {"VBAT", "VDD", "VDD33USB", "VDD50USB", "VDDXSPI1"}
    # grounds at the bottom
    base = y0 + 38
    vss = sorted({p for n in ("VSS", "VSSA", "VSSUSB") for p in at[n]})
    for p in vss:
        sh.w(p, (p[0], base))
    for a, b in zip(vss, vss[1:]):
        sh.w((a[0], base), (b[0], base))
    sh.gnd(vss[0][0], base)
    used |= {"VSS", "VSSA", "VSSUSB"}

    # reset: internal pull-up, 100 nF and button
    sh.text("重置與開機選擇", 8, 9, 2, True)
    x, y = pin("NRST"); sh.w((x, y), (57, y), (57, 13), (24, 13)); sh.label("NRST", 24, 13, 180)
    sh.c("C834", "100nF", 50, 13, fields={"Note": "靠近 NRST 腳"})
    button(sh, "SW801", "RESET", 42, 15); sh.gnd(42, 17)
    # boot: low = user flash, high = ROM boot loader
    x, y = pin("BOOT0"); sh.w((x, y), (30, y)); sh.r("R801", "10k", 50, y); sh.gnd(50, y + 3)
    button(sh, "SW802", "BOOT0", 30, y - 2); sh.v33(30, y - 4)
    # PA4 is the boot loader's SPI1 slave select: kept high so that PA6 (ADC_SDA_B) is never driven as MISO
    x, y = pin("PA4"); sh.w((x, y), (114, y)); sh.r("R802", "10k", 114, y - 3); sh.v33(114, y - 3)
    # USB PHY digital supply = VCORE, reference pins
    x, y = pin("DVDD"); sh.w((x, y), (61, y)); sh.net("VCORE", 61, y, 180)
    x, y = pin("VREFM"); sh.symbol("power:GND", "#PWR0899", "GND", x, y, rot=270, hide_val=True)
    x, y = pin("VREFP"); sh.w((x, y), (x - 2, y)); sh.label("VREF+", x - 2, y, 180)

    # crystal
    (xi, yi), (xo, yo) = pin("PH0"), pin("PH1")
    sh.w((xi, yi), (30, yi), (30, 61), (34.5, 61)); sh.w((xo, yo), (42, yo), (42, 61), (37.5, 61))
    sh.symbol("Device:Crystal_GND24", "Y801", "24MHz 8pF", 36, 61, ref_at=(36, 57.4), val_at=(36, 58.4), just="center",
              footprint="Crystal:Crystal_SMD_2520-4Pin_2.5x2.0mm",
              fields={"MPN": "TXM24M0004252BBCEO00T", "LCSC": "C284163", "Note": "CL 8 pF、ESR 最大 55 ohm、+-10/30 ppm"})
    sh.gnd(36, 63)
    note = {"Note": "依實板寄生電容調整"}
    sh.c("C832", "10pF", 30, 61, "l", diel="C0G", fields=note); sh.c("C833", "10pF", 42, 61, "r", diel="C0G", fields=note)
    sh.text("USB HS PHY 參考時脈：HSE 24 MHz", 8, 52, 1.5)

    # core supply from the internal LDO: the four VCAP pins tied together, one capacitor on three of them
    caps = [pin(f"VCAP{i}") for i in (1, 2, 3, 4)]
    for p in caps:
        sh.w(p, (60, p[1]))
    for a, b in zip(caps, caps[1:]):
        sh.w((60, a[1]), (60, b[1]))
    sh.w((60, caps[-1][1]), (60, 74), (16, 74)); sh.net("VCORE", 16, 74, 180); sh.tp("TP801", "VCORE", 22, 74)
    for ref, val, xc, size, why in (("C801", "2.2uF", 54, "0603", "VCAP1（43 腳）"), ("C802", "2.2uF", 46, "0603", "VCAP2（79 腳）"),
                                    ("C803", "2.2uF", 38, "0603", "VCAP3（98 腳）"), ("C804", "100nF", 30, "0402", "DVDD（120 腳）")):
        sh.c(ref, val, xc, 74, size=size, fields={"Note": f"靠近 {why}；ESR < 100 mohm"})
    sh.text("核心電源 VCORE 1.15～1.40 V（內部 LDO）\nVCAP 不可接其他負載", 8, 79, 1.5)

    # decoupling, AN5935 table 4
    sh.text("去耦電容（每支電源腳一顆，貼近腳位）", 8, 91, 2, True)
    row(sh, 8, 97, "v33", [(f"C{805 + i}", "100nF") for i in range(12)] + [("C817", "4.7uF"), ("C818", "4.7uF"), ("C819", "1uF"), ("C820", "100nF")])
    sh.text("VDD x12", 9, 94, 1.3); sh.text("VDD", 81, 94, 1.3); sh.text("VBAT", 94, 94, 1.3)
    row(sh, 8, 107, "v33", [("C821", "1uF"), ("C822", "100nF")]); sh.text("VDD33USB／VDD50USB", 9, 104, 1.3)
    row(sh, 26, 107, "v33", [(f"C{823 + i}", "100nF") for i in range(4)] + [("C827", "4.7uF")]); sh.text("VDDXSPI1 x4", 27, 104, 1.3)
    row(sh, 62, 107, "VDDA", [("C828", "1uF"), ("C829", "100nF")]); row(sh, 84, 107, "VREF+", [("C830", "1uF"), ("C831", "100nF")])

    for name, places in at.items():
        if name not in used:
            for p in places:
                sh.nc(*p)
    sh.text("設計說明\n"
            "1. 沒有 SMPS：核心用內部 LDO。VCAP1～4 相連，3 顆 2.2 uF；DVDD 接 VCORE。\n"
            "2. VDD50USB 與 VDD33USB 相連接 3V3（不用內部 USB 穩壓器）。\n"
            "3. 比較器捕捉：A 側 TIM4 CH1～4，B 側 TIM3 CH1～4（AF2）。TIM5 只能從\n"
            "   PA0～PA3 輸入，與 AFE 的 ADC 腳衝突。\n"
            "4. ADC 觸發用 TIM2 TRGO，並帶動 TIM3、TIM4 同步。\n"
            "5. ADC 快速通道：PA0、PA1、PA6、PC4；PB1 備用（測試點）。\n"
            "6. nXLAT_EN（PD4）：低電位啟用轉換器；先寫高電位再設為輸出（RV-1）。\n"
            "7. nPU_x 要先寫高電位再設為輸出。PA15、PB4 重置後有內部上拉，\n"
            "   不可當致能腳，保留不用。\n"
            "8. PM0～PM6 由 VDD33USB 供電。USB 與 CC 的保護、dead battery\n"
            "   接法畫在第 5 頁。\n"
            "9. 控制腳避開 ROM bootloader 會設定的腳位（AN2606 Table 149）。\n"
            "   PA4 上拉：進 bootloader 時 PA6 不會被當成 SPI1_MISO 驅動。", 114, 30)


def button(sh: Sheet, ref: str, name: str, x: float, y: float) -> None:
    """Push button drawn vertically, pins at (x, y - 2) and (x, y + 2)."""
    sh.symbol("Switch:SW_Push", ref, name, x, y, rot=90, ref_at=(x + 1.5, y - 0.4), val_at=(x + 1.5, y + 0.6), just="left",
              footprint="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", fields={"MPN": "TS-1187A-B-A-B", "LCSC": "C318884"})


def row(sh: Sheet, x: float, y: float, net: str, caps: list) -> None:
    """Capacitors in parallel between one supply and ground."""
    step = 6
    for i, (ref, val) in enumerate(caps):
        sh.c(ref, val, x + step * i, y, size="0402" if val == "100nF" else "0603")
        if i:
            sh.w((x + step * (i - 1), y), (x + step * i, y))
    if net == "v33":
        sh.v33(x, y)
    else:
        sh.w((x, y), (x, y - 1)); sh.label(net, x, y - 1, 90)


def divider(sh: Sheet, x: float, y: float, src: str, out: str, refs: tuple, top: str, bottom: str,
            low: str = "", **kw) -> None:
    """Resistive divider with a 100 nF reservoir at the ADC pin; low names the net at the bottom (default ground)."""
    ra, rb, c = refs
    sh.label(src, x, y, 90); sh.r(ra, top, x, y, "l", **kw); sh.r(rb, bottom, x, y + 3, "l", **kw)
    if low:
        sh.label(low, x, y + 6, 270)
    else:
        sh.gnd(x, y + 6)
    sh.w((x, y + 3), (x + 9, y + 3)); sh.c(c, "100nF", x + 4, y + 3); sh.label(out, x + 9, y + 3)


def page_io(sh: Sheet) -> None:
    sh.text("電源回讀", 8, 6, 2.5, True)
    prec = {"tol": "0.1%", "size": "0603", "fields": {"MPN": "RT0603BRD0720KL", "LCSC": "C723637"}}
    divider(sh, 16, 16, "VCCA", "ADC_VCCA", ("R811", "R812", "C841"), "20k", "20k", **prec)
    divider(sh, 48, 16, "VCCB", "ADC_VCCB", ("R813", "R814", "C842"), "20k", "20k", **prec)
    divider(sh, 80, 16, "VBUS", "ADC_VBUS", ("R815", "R816", "C843"), "200k", "49.9k")
    sh.text("VCCA、VCCB：1/2，5.0 V 時 2.5 V。VBUS：約 1/5，5 V 時 1.0 V；23 V 時 4.6 V，不超過 MCU 腳位耐壓。", 8, 26, 1.5)

    sh.text("AFE_VEE 回讀", 84, 60, 2.5, True)
    divider(sh, 92, 70, "VREF+", "ADC_VEE", ("R817", "R818", "C845"), "20k", "20k", low="AFE_VEE", **prec)
    sh.text("ADC_VEE =（VREF+ + AFE_VEE）/ 2：正常 1.384 V，允許範圍 1.35～1.40 V。\n1.45 V 以上：負電源沒有啟動。1.30 V 以下：SET 電阻開路。", 112, 71, 1.5)

    sh.text("SWD 除錯（Cortex 10-pin）", 8, 33, 2.5, True)
    jx, jy = 20, 46
    sh.symbol("Connector:Conn_ARM_JTAG_SWD_10", "J801", "SWD 2x5 1.27mm", jx, jy, ref_at=(jx + 1, jy - 6.6), val_at=(jx + 1, jy - 5.7), just="left",
              footprint="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
              fields={"Manufacturer": "Samtec", "MPN": "FTSH-105-01-L-DV-K-TR", "LCSC": "C448647"})
    sh.v33(jx, jy - 6); sh.gnd(jx, jy + 6); sh.w((jx - 1, jy + 6), (jx, jy + 6))
    for dy, net in ((-3, "NRST"), (-1, "SWCLK"), (0, "SWDIO"), (1, "SWO")):
        sh.w((jx + 5, jy + dy), (jx + 9, jy + dy)); sh.label(net, jx + 9, jy + dy)
    sh.nc(jx + 5, jy + 2); sh.nc(jx - 4, jy)

    sh.text("除錯 UART（ROM bootloader 可用）", 58, 33, 2.5, True)
    ux, uy = 82, 44
    sh.symbol("Connector_Generic:Conn_01x03", "J802", "排針 1x3 2.54mm", ux, uy, ref_at=(ux, uy - 3), val_at=(ux, uy - 2.2), just="center",
              footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", fields={"Note": "通用排針，1x3 直插"})
    for dy, ref, net in ((-1, "R824", "DBG_TX"), (0, "R825", "DBG_RX")):
        xr = 72 if dy < 0 else 66
        sh.r(ref, "1k", xr, uy + dy, h=True, gap=0.9 if dy < 0 else -0.9)
        sh.w((xr + 3, uy + dy), (ux - 2, uy + dy)); sh.w((62, uy + dy), (xr, uy + dy)); sh.label(net, 62, uy + dy, 180)
    sh.w((ux - 2, uy + 1), (ux - 4, uy + 1), (ux - 4, uy + 3)); sh.gnd(ux - 4, uy + 3)

    sh.text("指示燈", 108, 6, 2.5, True)
    green = {"MPN": "19-217/G7C-AN1P2/6T", "LCSC": "C2986030"}
    red = {"MPN": "KT-0603R", "LCSC": "C2286"}
    for i, (net, ref, rled, val, f) in enumerate((("", "D801", "R821", "電源（綠）", green), ("LED_STAT", "D802", "R822", "狀態（綠）", green),
                                                 ("LED_ERR", "D803", "R823", "錯誤（紅）", red))):
        x = 114 + 15 * i
        if net:
            sh.label(net, x, 14, 90)
        else:
            sh.v33(x, 14)
        sh.r(rled, "1k", x, 14)
        sh.symbol("Device:LED", ref, val, x, 18.5, rot=90, ref_at=(x + 1.3, 18), val_at=(x + 1.3, 19), just="left",
                  footprint="LED_SMD:LED_0603_1608Metric", fields=f)
        sh.gnd(x, 20)

    sh.text("備用測試點", 108, 33, 2.5, True)
    for i, (ref, net) in enumerate((("TP802", "ADC_SPARE"), ("TP803", "DBG_IO0"), ("TP804", "DBG_IO1"))):
        x = 122 + 16 * i
        sh.tp(ref, net, x, 42); sh.w((x, 42), (x, 44)); sh.label(net, x, 44, 270)

    sh.text("外部 Flash（預留，不上件）", 8, 60, 2.5, True)
    fx, fy = 50, 74
    opt = {"dnp": True}
    ic(sh, "Memory_Flash:W25Q32JVSS", "U802", "W25Q32JV（不上件）", fx, fy, 0, "W25Q32JVSSIQ", "C179173",
       ref_at=(fx + 1, fy - 5.6), val_at=(fx + 1, fy - 4.7), just="left", **opt)
    for dy, net in ((-3, "XSPI_NCS"), (-1, "XSPI_IO0"), (0, "XSPI_IO1"), (1, "XSPI_IO2"), (2, "XSPI_IO3")):
        sh.w((fx - 4, fy + dy), (20, fy + dy)); sh.label(net, 20, fy + dy, 180)
    sh.r("R832", "33", 28, fy - 2, h=True, gap=-0.8, **opt)
    sh.w((fx - 4, fy - 2), (31, fy - 2)); sh.w((28, fy - 2), (20, fy - 2)); sh.label("XSPI_CLK", 20, fy - 2, 180)
    sh.v33(36, fy - 6); sh.r("R831", "10k", 36, fy - 6, **opt)
    sh.w((fx, fy - 5), (fx, fy - 7), (fx + 14, fy - 7)); sh.v33(fx, fy - 7); sh.c("C844", "100nF", fx + 14, fy - 7, **opt); sh.gnd(fx, fy + 5)

    sh.text("設計說明\n"
            "1. H7S3 只有 64 KB 內部 Flash。韌體（USB、擷取、自製更新程式）放不下時，才上 U802 及周邊 3 顆零件；接 XSPIM_P1（AF9）。\n"
            "2. ROM bootloader 的 USB DFU 只支援 OTG_FS（PM11／PM12），本板 USB 用 OTG_HS，不能用 ROM DFU；\n"
            "   救援方式：按住 BOOT0 再按 RESET，從 J802（USART3：PD8／PD9）或 J801 燒錄。\n"
            "3. R824、R825 限制 USB-UART 轉接器在本板斷電時倒灌的電流。J802 是 3.3 V 準位，不可接 RS-232。\n"
            "4. DCIN 供電時 VBUS 通道會被關閉，VBUS_ACTIVE 不能代表 USB 是否插著，改由 ADC_VBUS 判斷。\n"
            "5. LED 高電位點亮，每顆約 1.3 mA。DBG_IO0／1 供韌體量測時序。", 8, 86)


def main() -> None:
    pages = {"mcu": page_mcu, "mcu_io": page_io}
    if any((OUT / f"{p}.kicad_sch").exists() for p in pages) and "--force" not in sys.argv:
        sys.exit("the MCU pages already exist; use --force to overwrite manual edits")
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
