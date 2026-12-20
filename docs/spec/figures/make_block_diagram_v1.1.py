# Draw the v1.1 internal block diagram for the I2C converter board spec.
# Layout is grid-based so that no connector crosses a block.
# Boxes are drawn with pad=0.2, so connectors end 0.2 outside each box's nominal edge.
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]
BLUE, DARK, GREY, LIGHT = "#2E75B6", "#1F4E79", "#555555", "#EAF1FB"

fig, ax = plt.subplots(figsize=(12, 8), dpi=200)
ax.set_xlim(0, 120); ax.set_ylim(0, 80); ax.axis("off")

def box(x, y, w, h, title, sub="", fill="white", edge=BLUE, tc=DARK, sc=GREY, fs=11, sfs=8.5):
    """Rounded block: bold title in the upper part, sub-text below it."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.2",
                                fc=fill, ec=edge, lw=1.6))
    if sub:
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=fs, weight="bold", color=tc)
        ax.text(x + w / 2, (y + h - 4.8) / 2 + y / 2, sub, ha="center", va="center", fontsize=sfs,
                color=sc, linespacing=1.5)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, weight="bold", color=tc)

def arrow(x1, y1, x2, y2, both=False, color=DARK, ls="-"):
    """Straight connector; both=True draws heads on both ends."""
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=color, lw=1.3,
                                ls=ls, mutation_scale=11, shrinkA=0, shrinkB=0))

def label(x, y, s, color=GREY, ha="center", fs=8):
    ax.text(x, y, s, fontsize=fs, color=color, ha=ha, va="center")

# Board outline and title
ax.add_patch(FancyBboxPatch((20, 11), 80, 66, boxstyle="round,pad=0.3,rounding_size=2",
                            fc=LIGHT, ec=BLUE, lw=2))
ax.text(60, 74, "I2C 轉換板 v1.1", ha="center", va="center", fontsize=13, weight="bold", color=DARK)

# External devices with their connector pins
box(1, 44, 16, 26, "Device A", "低壓側\n1.2～3.3 V\n\n接腳\nSDA_A · SCL_A\nVIO_A · GND")
box(103, 44, 16, 26, "Device B", "高壓側\n1.8～5.0 V\n\n接腳\nSDA_B · SCL_B\nVIO_B · GND")

# I2C bus path through the level shifter
box(45, 55, 30, 14, "雙向電平轉換器", "PCA9306\nA = 低壓側 / B = 高壓側\nEN：open-drain 控制", fs=11.5)
arrow(17.2, 62, 44.8, 62, both=True); label(31, 63.8, "SDA_A / SCL_A")
arrow(75.2, 62, 102.8, 62, both=True); label(89, 63.8, "SDA_B / SCL_B")

# Switchable pull-ups hang below the bus
box(22, 47, 16, 8, "上拉切換 A", "關/4.7k/2.2k/1k", fs=9.5)
box(82, 47, 16, 8, "上拉切換 B", "關/4.7k/2.2k/1k", fs=9.5)
arrow(30, 55.2, 30, 62); arrow(90, 55.2, 90, 62)

# High-impedance taps down to the AFEs
box(22, 29, 20, 13, "AFE + 比較器（A 側）", "1 kΩ 隔離 + 運放緩衝 ×2\n≤ 3 pF／點 · 0～5.5 V\n比較器 ×4：30%／70% VCCA", fs=9.5, sfs=8)
box(78, 29, 20, 13, "AFE + 比較器（B 側）", "1 kΩ 隔離 + 運放緩衝 ×2\n≤ 3 pF／點 · 0～5.5 V\n比較器 ×4：30%／70% VCCB", fs=9.5, sfs=8)
arrow(40, 62, 40, 42.2, ls="--"); label(40.8, 46, "高阻抗\n取樣", ha="left")
arrow(80, 62, 80, 42.2, ls="--"); label(79.2, 46, "高阻抗\n取樣", ha="right")

# MCU
box(48.5, 23, 23, 20, "MCU", "STM32H7R/S\nADC：電平 4ch ≥ 1 MSPS\n計時器捕捉 ×8：時序／解碼\nUSB 2.0 HS · 620 KB RAM\nADC 回讀 VCCA/B、VIO_A/B",
    fill=DARK, edge=DARK, tc="white", sc="#DDE8F5", fs=13, sfs=7.8)
arrow(42.2, 37, 48.3, 37); arrow(77.8, 37, 71.7, 37)
label(45.25, 38.6, "類比", fs=7); label(74.75, 38.6, "類比", fs=7)
arrow(42.2, 33, 48.3, 33); arrow(77.8, 33, 71.7, 33)
label(45.25, 31.4, "數位", fs=7); label(74.75, 31.4, "數位", fs=7)
arrow(60, 43.2, 60, 54.8, ls=":"); label(61, 49, "EN／上拉選擇\n互鎖控制", ha="left")

# Power tree
box(78, 12.5, 20, 14.5, "供電電路", "VBUS／DCIN OR → 6 V\nVCCA 1.2～3.3 V\nVCCB 1.8～5.0 V\n3.3 V／核心", fs=10.5, sfs=8)
arrow(71.7, 24.5, 77.8, 24.5, both=True); label(74.75, 22.8, "設定\n回讀", fs=7)

# USB and PC
box(48.5, 13, 23, 7, "USB Type-C", "USB 2.0 HS · Rd／UCPD", fs=10, sfs=7.5)
arrow(60, 22.8, 60, 20.2, both=True)
arrow(71.7, 16.5, 77.8, 16.5); label(74.75, 18.2, "VBUS", fs=7)
box(42, 1, 36, 6.5, "PC：波形顯示 · I2C 解碼 · 量測", fs=10)
# DC jack: alternative power input from the right
box(103, 14, 16, 10, "DC jack", "DCIN 5～12 V\n5.5×2.1 mm", fs=10, sfs=7.5)
arrow(102.8, 19, 98.2, 19)
arrow(60, 12.8, 60, 7.7, both=True); label(61, 9.5, "USB 2.0 HS", ha="left", fs=7.5)

fig.savefig(sys.argv[1], bbox_inches="tight", facecolor="white")
