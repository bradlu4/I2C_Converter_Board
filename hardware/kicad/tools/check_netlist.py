"""Checks the exported netlist of the schematic against a hand-written pin list.

The list below was written from the datasheet pin tables and the spec (2, 5.1, 5.4), not from the generators, so a
wrong wire or a wrong pin number in the drawing shows up as a difference.

Usage:  kicad-cli sch export netlist -o board.net I2C_Converter_Board.kicad_sch
        python check_netlist.py board.net
"""
from __future__ import annotations

import sys
from pathlib import Path

from kisch import parse

# One line per net: name of the net, then REF.pin (several pins of one part: REF.1,2,3)
EXPECTED = """
DCIN        J101.1 D101.2 C101.1 R101.1 R102.1 U101.5 TP102.1
damper      R101.2 C102.1 C103.1
uvlo_dc     R102.2 R103.1 U101.1
ovlo_dc     R103.2 R104.1 U101.2
dvdt_dc     U101.7 C104.1
ilm_dc      U101.9 R105.1
DCIN_ACTIVE U101.3 R109.2 R110.1
ovlo_vbus   R110.2 R111.1 U102.2
nFLT_DCIN   U101.4 R112.2
VBUS        C105.1 C106.1 R106.1 U102.5
uvlo_vbus   R106.2 R107.1 U102.1
dvdt_vbus   U102.7 C107.1
ilm_vbus    U102.9 R108.1
VBUS_ACTIVE U102.3 R114.2
nFLT_VBUS   U102.4 R113.2
VSYS        U101.6 U102.6 C108.1 C109.1 C110.1 TP101.1 C201.1 C202.1 C203.1 R202.1 U201.12,13 C208.1 C209.1 U202.10,11,12,13 C214.1 C215.1 U203.10,11,12
EN_V6       U201.14 R201.1
ps_v6       U201.1 R202.2
vaux        U201.3 C204.1
l1          U201.11 L201.1
l2          U201.9 L201.2
V6          U201.7,8 R203.1 C205.1 C206.1 C207.1 C301.1 C311.1 U301.6 U302.6 R205.1 TP203.1
fb_v6       U201.5 R203.2 R204.1
PG_V6       U201.2 R205.2 R212.1
ss_3v3      U202.9 C210.1
sw_3v3      U202.1,2,3 L202.1
+3V3        L202.2 U202.14 C211.1 C212.1 C213.1 TP201.1 R109.1 R112.1 R113.1 R114.1 U303.1 C321.1 C322.1 R321.1 R322.1 FB401.1 C411.1 U402.1
EN_AFE      U203.13 R206.1 U402.6
ss_3v8      U203.9 C216.1
sw_3v8      U203.1,2,3 L203.1
3V8         L203.2 U203.14 R207.1 C217.1 C218.1 C219.1 U204.9,10,7 TP204.1
fb_3v8      U203.5 R207.2 R208.1
nr_afe      U204.8 C220.1
3V3_AFE     U204.1,2 R209.1 C221.1 C222.1 TP202.1 R211.1
fb_afe      U204.3 R209.2 R210.1 C221.2
PG_AFE      U204.5 R211.2
EN_VCCA     U301.4 R301.1
VCCA        U301.1 R302.1 C303.1 R306.1 TP301.1
fb_a        U301.2 R302.2 R303.1 R304.1
mid_a       R304.2 C302.1 R305.1
VDAC_A      R305.2 U303.6
EN_VCCB     U302.4 R311.1
VCCB        U302.1 R312.1 C313.1 R316.1 TP302.1
fb_b        U302.2 R312.2 R313.1 R314.1
mid_b       R314.2 C312.1 R315.1
VDAC_B      R315.2 U303.7
I2C_INT_SCL U303.2 R321.2
I2C_INT_SDA U303.3 R322.2
VDDA        FB401.2 C401.1 C402.1 C403.1 U401.4,3 D401.1
VREF+       U401.6,5 C404.1 C405.1 D401.2 TP401.1
cp          U402.8 C412.1
cn          U402.7 C412.2
cpout       U402.3 C413.1
VNEG_2V1    U402.4 R411.1 C414.1 C415.1 U403.1,2,11,6,4 R413.1 TP412.1
fb_neg      U402.5 R411.2 R412.1
ilim        U403.3 R413.2
set         U403.7 R414.1 R415.1 C416.1
AFE_VEE     U403.9,10 C417.1 D411.2 D412.1 TP411.1
GND         J101.2 D101.1 C101.2 C102.2 C103.2 R104.2 C104.2 R105.2 U101.8 C105.2 C106.2 R107.2 C107.2 R108.2 U102.8 R111.2 C108.2 C109.2 C110.2 C201.2 C202.2 C203.2 R201.2 U201.4,10,15 C204.2 R204.2 C205.2 C206.2 C207.2 C208.2 C209.2 C210.2 U202.5,6,7,8,15,16,17 C211.2 C212.2 C213.2 C214.2 C215.2 R206.2 C216.2 U203.6,7,8,15,16,17 R208.2 C217.2 C218.2 C219.2 U204.4,6,11 C220.2 R210.2 C222.2 C301.2 R301.2 U301.3,5,7 R303.2 C302.2 C303.2 R306.2 C311.2 R311.2 U302.3,5,7 R313.2 C312.2 C313.2 R316.2 U303.4,10 C321.2 C322.2 C401.2 C402.2 C403.2 U401.1,2 C404.2 C405.2 C411.2 U402.2,9 R412.2 C413.2 C414.2 C415.2 U403.8,5 R414.2 R415.2 C416.2 C417.2 D411.1 D412.2
"""
# I2C page. A net that also exists above is merged with it.
EXPECTED_I2C = """
VIO_A       J501.2 J502.2 D501.4
SDA_A       J501.3 J502.3 D501.1 U501.4 R511.2 R513.2
SCL_A       J501.4 J502.4 D501.2 U501.3 R512.2 R514.2
VIO_B       J503.2 J504.2 D503.4
SDA_B       J503.3 J504.3 D503.1 U501.5 R521.2 R523.2
SCL_B       J503.4 J504.4 D503.2 U501.6 R522.2 R524.2
XLAT_EN     U501.7,8 C502.1 R501.1 TP501.1 Q501.3
nXLAT_EN    Q501.1 R502.2
VCCA        U501.2 C501.1 U502.2,5,9,12 C512.1
VCCB        R501.2 U503.2,5,9,12 C522.1
pu_sda_a47  U502.3 R511.1
pu_scl_a47  U502.6 R512.1
pu_sda_a22  U502.8 R513.1
pu_scl_a22  U502.11 R514.1
pu_sda_b47  U503.3 R521.1
pu_scl_b47  U503.6 R522.1
pu_sda_b22  U503.8 R523.1
pu_scl_b22  U503.11 R524.1
nPU_A_4K7   U502.1,4 R531.2
nPU_A_2K2   U502.10,13 R532.2
nPU_B_4K7   U503.1,4 R533.2
nPU_B_2K2   U503.10,13 R534.2
+3V3        R502.1 U502.14 U503.14 C511.1 C521.1 R531.1 R532.1 R533.1 R534.1
GND         Q501.2 J501.1 J502.1,MP J503.1 J504.1,MP D501.3,8 D503.3,8 U501.1 C501.2 C502.2 U502.7 U503.7 C511.2 C512.2 C521.2 C522.2
"""
# Written from the MAX961-MAX999, LTC6269, TMUX1574 and OPA4376 pin tables, not from the drawing
EXPECTED_AFE = """
SDA_A       R601.1 C601.1
node_SDA_A  R601.2 C601.2 R602.1 C602.1 C603.1 U601.3
buf_SDA_A   U601.2,1 R603.1 U603.1,3
ADC_SDA_A   R603.2 C604.1 TP601.1
VTH_A_30  U603.2 C605.1
VTH_A_70  U603.4 C606.1
q30_SDA_A   U603.7 R604.1
q70_SDA_A   U603.6 R605.1
CMP_SDA_A_30 R604.2
CMP_SDA_A_70 R605.2
3V3_AFE     U603.8 C607.1
GND         U603.5 R602.2 C602.2 C603.2 C604.2 C605.2 C606.2 C607.2
SCL_A       R611.1 C611.1
node_SCL_A  R611.2 C611.2 R612.1 C612.1 C613.1 U601.5
buf_SCL_A   U601.6,7 R613.1 U604.1,3
ADC_SCL_A   R613.2 C614.1 TP611.1
VTH_A_30  U604.2 C615.1
VTH_A_70  U604.4 C616.1
q30_SCL_A   U604.7 R614.1
q70_SCL_A   U604.6 R615.1
CMP_SCL_A_30 R614.2
CMP_SCL_A_70 R615.2
3V3_AFE     U604.8 C617.1
GND         U604.5 R612.2 C612.2 C613.2 C614.2 C615.2 C616.2 C617.2
SDA_B       R621.1 C621.1
node_SDA_B  R621.2 C621.2 R622.1 C622.1 C623.1 U602.3
buf_SDA_B   U602.2,1 R623.1 U605.1,3
ADC_SDA_B   R623.2 C624.1 TP621.1
VTH_B_30  U605.2 C625.1
VTH_B_70  U605.4 C626.1
q30_SDA_B   U605.7 R624.1
q70_SDA_B   U605.6 R625.1
CMP_SDA_B_30 R624.2
CMP_SDA_B_70 R625.2
3V3_AFE     U605.8 C627.1
GND         U605.5 R622.2 C622.2 C623.2 C624.2 C625.2 C626.2 C627.2
SCL_B       R631.1 C631.1
node_SCL_B  R631.2 C631.2 R632.1 C632.1 C633.1 U602.5
buf_SCL_B   U602.6,7 R633.1 U606.1,3
ADC_SCL_B   R633.2 C634.1 TP631.1
VTH_B_30  U606.2 C635.1
VTH_B_70  U606.4 C636.1
q30_SCL_B   U606.7 R634.1
q70_SCL_B   U606.6 R635.1
CMP_SCL_B_30 R634.2
CMP_SCL_B_70 R635.2
3V3_AFE     U606.8 C637.1
GND         U606.5 R632.2 C632.2 C633.2 C634.2 C635.2 C636.2 C637.2
3V3_AFE     U601.8 C641.1 C642.1 U602.8 C651.1 C652.1 U703.4 C741.1 C742.1
AFE_VEE     U601.4,9 C643.1 C644.1 U602.4,9 C653.1 C654.1
VIO_A       R701.1 R709.1
VCCA        R705.1
t70vio_A   R701.2 R702.1 U701.2
mvio_A     R702.2 R703.1
t30vio_A   R703.2 R704.1 U701.5
t70vcc_A   R705.2 R706.1 U701.3
mvcc_A     R706.2 R707.1
t30vcc_A   R707.2 R708.1 U701.6
div2_A     R709.2 R710.1 C701.1 U701.10,11
ADC_VIO_A  U701.9
THR_SEL_A  U701.1 R711.1
d70_A      U701.4 U703.3
d30_A      U701.7 U703.5
o70_A      U703.2,1 R712.1
o30_A      U703.6,7 R713.1
VTH_A_70   R712.2 C703.1 TP701.1
VTH_A_30   R713.2 C704.1 TP702.1
+3V3        U701.16 C702.1
GND         U701.8,12,13,14,15 R704.2 R708.2 R710.2 R711.2 C701.2 C702.2 C703.2 C704.2
VIO_B       R721.1 R729.1
VCCB        R725.1
t70vio_B   R721.2 R722.1 U702.2
mvio_B     R722.2 R723.1
t30vio_B   R723.2 R724.1 U702.5
t70vcc_B   R725.2 R726.1 U702.3
mvcc_B     R726.2 R727.1
t30vcc_B   R727.2 R728.1 U702.6
div2_B     R729.2 R730.1 C721.1 U702.10,11
ADC_VIO_B  U702.9
THR_SEL_B  U702.1 R731.1
d70_B      U702.4 U703.10
d30_B      U702.7 U703.12
o70_B      U703.9,8 R732.1
o30_B      U703.13,14 R733.1
VTH_B_70   R732.2 C723.1 TP721.1
VTH_B_30   R733.2 C724.1 TP722.1
+3V3        U702.16 C722.1
GND         U702.8,12,13,14,15 R724.2 R728.2 R730.2 R731.2 C721.2 C722.2 C723.2 C724.2
GND         U703.11 C641.2 C642.2 C643.2 C644.2 C651.2 C652.2 C653.2 C654.2 C741.2 C742.2
"""
# Written from the LQFP144 column of DS14359 table 21 (pin numbers) and table 22 (alternate functions), not from the drawing
EXPECTED_MCU = """
ADC_SDA_A    U801.26
ADC_SCL_A    U801.27
ADC_VBUS     U801.28 R815.2 R816.1 C843.1
ADC_SDA_B    U801.34
ADC_SCL_B    U801.36
ADC_SPARE    U801.39 TP802.1
ADC_VIO_A    U801.18
ADC_VIO_B    U801.19
ADC_VCCA     U801.20 R811.2 R812.1 C841.1
ADC_VCCB     U801.21 R813.2 R814.1 C842.1
ADC_VEE      U801.37 R817.2 R818.1 C845.1
VREF+        R817.1
AFE_VEE      R818.2
VCCA         R811.1
VCCB         R813.1
VBUS         R815.1
CMP_SDA_A_30 U801.71
CMP_SDA_A_70 U801.72
CMP_SCL_A_30 U801.82
CMP_SCL_A_70 U801.83
CMP_SDA_B_30 U801.84
CMP_SDA_B_70 U801.85
CMP_SCL_B_30 U801.86
CMP_SCL_B_70 U801.87
nPU_A_4K7    U801.101
nPU_A_2K2    U801.102
nPU_B_4K7    U801.106
nPU_B_2K2    U801.109
nXLAT_EN     U801.110
THR_SEL_A    U801.93
THR_SEL_B    U801.94
I2C_INT_SCL  U801.143
I2C_INT_SDA  U801.144
EN_V6        U801.9
EN_AFE       U801.10
EN_VCCA      U801.11
EN_VCCB      U801.12
PG_V6        U801.140
PG_AFE       U801.141
DCIN_ACTIVE  U801.142
nFLT_VBUS    U801.129
nFLT_DCIN    U801.130
VBUS_ACTIVE  U801.131
UCPD_CC1     U801.111,113
UCPD_CC2     U801.112,114
USB_DM       U801.118
USB_DP       U801.119
SWDIO        U801.95 J801.2
SWCLK        U801.96 J801.4
SWO          U801.134 J801.6
NRST         U801.15 C834.1 SW801.2 J801.10
boot         U801.128 R801.1 SW802.1
DBG_TX       U801.65 R824.1
DBG_RX       U801.66 R825.1
uart_tx      R824.2 J802.1
uart_rx      R825.2 J802.2
LED_STAT     U801.75 R822.1
LED_ERR      U801.76 R823.1
DBG_IO0      U801.77 TP803.1
DBG_IO1      U801.78 TP804.1
led_pwr      R821.2 D801.2
led_stat     R822.2 D802.2
led_err      R823.2 D803.2
spi1_nss     U801.32 R802.2
XSPI_NCS     U801.64 U802.1 R831.2
XSPI_CLK     U801.53 R832.1
xspi_clk     R832.2 U802.6
XSPI_IO0     U801.55 U802.5
XSPI_IO1     U801.61 U802.2
XSPI_IO2     U801.48 U802.3
XSPI_IO3     U801.49 U802.7
osc_in       U801.13 Y801.1 C832.1
osc_out      U801.14 Y801.3 C833.1
VCORE        U801.43,79,98,137,120 C801.1 C802.1 C803.1 C804.1 TP801.1
VDDA         U801.25 C828.1 C829.1
VREF+        U801.24 C830.1 C831.1
+3V3         U801.3,7,17,31,41,69,81,88,100,108,123,133,139 U801.45,51,57,63,115,116 J801.1 SW802.2 R821.1 R831.1 R802.1 U802.8 C844.1
+3V3         C805.1 C806.1 C807.1 C808.1 C809.1 C810.1 C811.1 C812.1 C813.1 C814.1 C815.1 C816.1 C817.1 C818.1 C819.1 C820.1
+3V3         C821.1 C822.1 C823.1 C824.1 C825.1 C826.1 C827.1
GND          U801.8,16,30,42,46,50,56,62,70,80,89,99,107,132,138,22,23,117 Y801.2,4 J801.3,5,9 J802.3 SW801.1 R801.2 U802.4
GND          R212.2 TP103.1 TP104.1 TP105.1 TP106.1 H101.1 H102.1 H103.1 H104.1 C845.2 R812.2 R814.2 R816.2 C841.2 C842.2 C843.2 C844.2 D801.1 D802.1 D803.1
GND          C801.2 C802.2 C803.2 C804.2 C805.2 C806.2 C807.2 C808.2 C809.2 C810.2 C811.2 C812.2 C813.2 C814.2 C815.2 C816.2 C817.2 C818.2
GND          C819.2 C820.2 C821.2 C822.2 C823.2 C824.2 C825.2 C826.2 C827.2 C828.2 C829.2 C830.2 C831.2 C832.2 C833.2 C834.2
"""
# Written from the GCT USB4105 drawing (rev B4), TI SLVSBO7 (TPD4E05U06 pins) and ST AN5225 figure 21
EXPECTED_USB = """
VBUS         J901.A4,A9,B4,B9 TP901.1
GND          J901.A1,A12,B1,B12,SH D901.3,8 C901.2 C902.2 R901.2 R902.2
USB_DP       J901.A6,B6 D901.1
USB_DM       J901.A7,B7 D901.2
CC1          J901.A5 D901.4 C901.1 R901.1 R903.1
CC2          J901.B5 D901.5 C902.1 R902.1 R904.1
UCPD_CC1     R903.2
UCPD_CC2     R904.2
"""
# Unused MCU pins, from the same table
UNCONNECTED_MCU = ("U801.1,2,4,5,6,29,33,35,38,40,44,47,52,54,58,59,60,67,68,73,74,90,91,92,97,103,104,105,"
                   "121,122,124,125,126,127,135,136 J801.7,8")
UNCONNECTED_USB = "J901.A8,B8 D901.6,7,9,10"
UNCONNECTED = "D501.5,6,7,9,10 D503.5,6,7,9,10 J101.3 U101.10 U102.10 U201.6 U202.4 U203.4 U303.5 U303.8 U303.9"


def pins(tokens):
    for t in tokens:
        ref, nums = t.split(".")
        for num in nums.split(","):
            yield f"{ref}.{num}"


def main() -> int:
    root = parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
    nets = {}
    for net in next(x for x in root if isinstance(x, list) and x[0] == "nets")[1:]:
        d = [x for x in net if isinstance(x, list)]
        name = next(x[1] for x in d if x[0] == "name").strip('"')
        nets[name] = {f"{f['ref']}.{f['pin']}" for f in
                      ({y[0]: y[1].strip('"') for y in x if isinstance(y, list) and len(y) > 1} for x in d if x[0] == "node")
                      if not f["ref"].startswith("#")}
    where = {p: k for k, v in nets.items() for p in v}
    bad = 0
    want_all = set(pins((UNCONNECTED + " " + UNCONNECTED_MCU + " " + UNCONNECTED_USB).split()))
    for p in list(want_all):
        if p in where and len(nets[where[p]]) > 1:
            bad += 1
            print("should be open:", p, "on", where[p])
    expected: dict[str, set] = {}
    for line in (EXPECTED + EXPECTED_I2C + EXPECTED_AFE + EXPECTED_MCU + EXPECTED_USB).strip().splitlines():
        if line.strip():
            name, *toks = line.split()
            expected.setdefault(name, set()).update(pins(toks))
    for name, want in expected.items():
        want_all |= want
        got = nets.get(where.get(next(iter(sorted(want)))), set())
        named = name.isupper() or name in ("3V8",) or name.startswith(("nPU", "nXLAT", "nFLT"))
        real = where.get(sorted(want)[0], "-").split("/")[-1]
        if got != want or (named and real != name):
            bad += 1
            print(f"{name} (drawn as {real}): missing {sorted(want - got)}, extra {sorted(got - want)}")
    extra = set(where) - want_all
    if extra:
        bad += 1
        print("pins not in the list:", sorted(extra))
    print(f"{len(expected)} nets, {len(want_all)} pins checked, {bad} differences")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
