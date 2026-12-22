"""Generates page 5, USB Type-C (rev A draft): receptacle, CC termination, ESD position.

Same rules as gen_power.py: initial generation only, the .kicad_sch files are the master afterwards.
The other pages are not touched; the symbol library and the root sheet are rewritten.

Design basis: docs/spec/spec_v1.1.md 2, 5.3, 5.4 and docs/research/USB頁_接法與選料.md; ST AN5225 rev 7 (11.3.1 dead battery,
11.3.2.1 VBUS-powered sink, 14.2 CC capacitors); GCT drawing USB4105 rev B4.

Usage:  python gen_usb.py [--force]
"""
from __future__ import annotations

import sys
import uuid

from gen_power import LIB, OUT, new_sheet, root, write_lib
from kisch import NS, Library, Sheet


def page_usb(sh: Sheet) -> None:
    # receptacle: only the USB 2.0 contacts; both D+/D- pairs are joined so that the plug works either way round
    sh.text("USB Type-C 插座（USB 2.0 High-Speed，sink）", 8, 14, 2.5, True)
    x, y = 26, 34
    sh.symbol("Connector:USB_C_Receptacle_USB2.0_16P", "J901", "USB4105-GF-A-120", x, y, ref_at=(x, y - 10), val_at=(x, y - 9),
              just="center", footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
              fields={"Manufacturer": "GCT", "MPN": "USB4105-GF-A-120", "LCSC": "C5184243",
                      "Alternate": "USB4105-GF-A（C3020560，固定腳 0.95 mm，封裝相同）"})
    r = x + 6
    sh.w((r, y - 6), (58, y - 6)); sh.label("VBUS", 58, y - 6); sh.tp("TP901", "VBUS", 44, y - 6)
    sh.w((r, y - 4), (36, y - 4)); sh.net("CC1", 36, y - 4)
    sh.w((r, y - 3), (36, y - 3)); sh.net("CC2", 36, y - 3)
    sh.w((r, y - 1), (38, y - 1), (38, y)); sh.w((r, y), (38, y)); sh.w((38, y), (58, y)); sh.label("USB_DM", 58, y)
    sh.w((r, y + 1), (38, y + 1), (38, y + 2)); sh.w((r, y + 2), (38, y + 2)); sh.w((38, y + 2), (58, y + 2)); sh.label("USB_DP", 58, y + 2)
    sh.nc(r, y + 5); sh.nc(r, y + 6)
    sh.w((x, y + 9), (x, y + 10)); sh.w((x - 3, y + 9), (x - 3, y + 10), (x, y + 10)); sh.gnd(x, y + 10)

    # CC lines: Rd inside the MCU by default, external Rd as a fallback that can be fitted by hand
    sh.text("CC 端接與電流宣告偵測", 82, 14, 2.5, True)
    for i, yc in enumerate((24, 38), 1):
        sh.net(f"CC{i}", 84, yc, 180); sh.w((84, yc), (112, yc))
        sh.c(f"C90{i}", "390pF", 90, yc, diel="C0G", fields={"Voltage": "50V", "Note": "靠近 J901；濾除雜訊（AN5225 14.2）"})
        sh.r(f"R90{i}", "5.1k", 101, yc, dnp=True, fields={"Note": f"預設不上件；要改用外接 Rd 時上件，並拆掉 R90{i + 2}"})
        sh.gnd(101, yc + 3)
        sh.r(f"R90{i + 2}", "0", 112, yc, h=True, fields={"Note": "預設上件；MCU 內部提供 Rd"})
        sh.w((115, yc), (124, yc)); sh.label(f"UCPD_CC{i}", 124, yc)
    sh.text("（不上件）", 102, 28.2, 1.3); sh.text("（不上件）", 102, 42.2, 1.3)
    sh.text("UCPD_CC1 同時接 MCU 的 PM0 與 PM2（DB1），\nUCPD_CC2 同時接 PM1 與 PM3（DB2）：\n板子沒電時由 DBx 腳啟動 MCU 內部下拉，\n主機才會送出 VBUS。", 128, 28, 1.5)

    # ESD array: footprint reserved, not fitted
    sh.text("ESD 保護（預留，不上件）", 8, 54, 2.5, True)
    dx, dy = 32, 66
    sh.symbol("Power_Protection:TPD4E05U06DQA", "D901", "TPD4E05U06（不上件）", dx, dy, ref_at=(dx, dy - 5.4),
              val_at=(dx, dy - 4.5), just="center", dnp=True,
              fields={"MPN": "TPD4E05U06DQAR", "LCSC": "C138714", "Note": "ESD 預留；每線 0.5 pF；認明 TI 原廠；緊靠 J901"})
    sh.w((dx - 5, dy - 1), (dx - 7, dy - 1)); sh.label("USB_DP", dx - 7, dy - 1, 180)
    sh.w((dx - 5, dy + 1), (dx - 7, dy + 1)); sh.label("USB_DM", dx - 7, dy + 1, 180)
    sh.w((dx + 5, dy - 1), (dx + 8, dy - 1)); sh.net("CC1", dx + 8, dy - 1)
    sh.w((dx + 5, dy + 1), (dx + 8, dy + 1)); sh.net("CC2", dx + 8, dy + 1)
    for px, py in ((-5, -3), (-5, 3), (5, -3), (5, 3)):
        sh.nc(dx + px, dy + py)
    sh.gnd(dx, dy + 5)

    sh.text("設計說明\n"
            "1. 只走 USB 2.0 HS，兩組 D+／D- 在插座旁並接；不需要 mux。板子是 sink，不做 PD 協商，VBUS 固定 5 V。\n"
            "2. Rd 由 MCU 內部提供。不可以同時上 R901／R902 又保留 R903／R904：兩個 5.1k 並聯只剩約 2.55k，\n"
            "   CC 電壓最低約 0.16 V，主機可能認不到板子。二選一。\n"
            "3. 韌體用 UCPD 讀 CC 電壓，判斷主機可供 500 mA、1.5 A 或 3 A。必須先設定 sink 的 Rd，再關閉 dead battery 功能。\n"
            "4. DC jack 供電時 USB 可能沒插：ADC_VBUS 確認 VBUS 有電後，才可以啟用 USB 的 D+ 上拉。\n"
            "5. VBUS 電容在電源輸入頁（C105、C106），合計約 4.8 uF；突入電流由 U102 的軟啟動限制。\n"
            "6. 外殼直接接 GND（GCT 圖面 SHELL = GND）。\n"
            "7. 佈線：D+／D- 差動 90 ohm、等長、不換層、不加測試點；D901 與 C901／C902 靠近插座。D901 通道可在佈線時對調。", 8, 78)


def main() -> None:
    pages = {"usb": page_usb}
    if any((OUT / f"{p}.kicad_sch").exists() for p in pages) and "--force" not in sys.argv:
        sys.exit("the USB page already exists; use --force to overwrite manual edits")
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
