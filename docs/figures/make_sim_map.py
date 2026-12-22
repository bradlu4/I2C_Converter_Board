# Draw the two "where does each simulation sit" figures used in docs/03_design_plan.md section 0.2.
#   sim_map_overview.png : board block diagram (same blocks as spec figure 1) tagged with SIM numbers
#   sim_map_afe.png      : one AFE channel in detail, with a bar per simulation showing what it covers
# Usage: python make_sim_map.py [output_dir]      (default: this script's folder)
# When a simulation is finished, change its PENDING style to DONE below and rerun.
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = ["Microsoft JhengHei", "sans-serif"]

LINE, INK, GREY = "#1F4E79", "#1F2D3D", "#555555"
# (fill, edge, line style). Pending also uses a dashed edge, so status is not shown by colour alone.
DONE = ("#DDF3EB", "#0F6E56", "-")
PENDING = ("#FBEBD0", "#A9650B", "--")
NONE = ("#F2F2F2", "#7A7A7A", "-")


def canvas(width, height):
    """Axes in drawing units with y pointing down, 100 units per inch."""
    fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=200)
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, sub="", style=NONE):
    """Rounded block with a bold title and an optional second line."""
    fill, edge, ls = style
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=6",
                                fc=fill, ec=edge, lw=1.3, ls=ls))
    if sub:
        ax.text(x + w / 2, y + h * 0.34, title, ha="center", va="center", fontsize=10.5, weight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.70, sub, ha="center", va="center", fontsize=9, color=GREY)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=9.5, color=INK)


def arrow(ax, x1, y1, x2, y2, both=False):
    """Straight connector; both=True draws heads on both ends."""
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=LINE, lw=1.1,
                                mutation_scale=9, shrinkA=0, shrinkB=0))


def elbow(ax, points):
    """Connector with bends; the arrow head is on the last segment."""
    ax.plot([p[0] for p in points[:-1]], [p[1] for p in points[:-1]], color=LINE, lw=1.1)
    arrow(ax, *points[-2], *points[-1])


def legend(ax, x, y, entries):
    for style, text in entries:
        box(ax, x, y, 22, 16, "", style=style)
        ax.text(x + 30, y + 8, text, ha="left", va="center", fontsize=9, color=GREY)
        x += 190


def draw_overview(path):
    fig, ax = canvas(860, 660)
    ax.add_patch(FancyBboxPatch((150, 20), 560, 470, boxstyle="round,pad=0,rounding_size=10",
                                fc="white", ec=LINE, lw=1.6))
    ax.text(430, 40, "I2C 轉換板", ha="center", va="center", fontsize=12, weight="bold", color=LINE)

    # Both sides of the board are identical, so each is drawn from the same column list.
    for x, side in ((170, "A"), (550, "B")):
        box(ax, x, 60, 140, 60, f"上拉切換 {side}", "SIM-2、SIM-4", DONE)
        arrow(ax, x + 70, 120, x + 70, 155)
        box(ax, x, 157, 140, 60, f"匯流排 {side}", "SIM-1、SIM-4", DONE)
        arrow(ax, x + 70, 217, x + 70, 262)
        box(ax, x, 264, 140, 66, f"AFE + 比較器 {side}", "SIM-1、3、4、8", DONE)

    box(ax, 10, 157, 110, 60, "Device A", "低壓側")
    box(ax, 740, 157, 110, 60, "Device B", "高壓側")
    box(ax, 360, 157, 140, 60, "雙向電平轉換器", "SIM-2", DONE)
    for x1, x2 in ((121, 169), (311, 359), (501, 549), (691, 739)):
        arrow(ax, x1, 187, x2, 187, both=True)

    box(ax, 360, 264, 140, 66, "MCU", "SIM-7", PENDING)
    arrow(ax, 430, 263, 430, 219)
    arrow(ax, 311, 297, 358, 297)
    arrow(ax, 549, 297, 502, 297)

    box(ax, 360, 410, 140, 60, "USB Type-C", "PoC-1 驗證")
    box(ax, 550, 410, 140, 60, "供電電路", "SIM-5、SIM-6", DONE)
    box(ax, 740, 410, 110, 60, "DC jack", "5～12 V")
    arrow(ax, 400, 331, 400, 409, both=True)
    elbow(ax, [(470, 331), (470, 372), (590, 372), (590, 409)])  # MCU sets VCCA/VCCB
    arrow(ax, 650, 409, 650, 332)                                # supplies for the AFE
    arrow(ax, 501, 440, 548, 440)
    arrow(ax, 739, 440, 692, 440)

    box(ax, 360, 530, 140, 60, "PC 軟體", "SIM-7（解碼）", PENDING)
    arrow(ax, 430, 471, 430, 529, both=True)

    legend(ax, 170, 622, ((DONE, "模擬已完成"), (PENDING, "模擬未開始"), (NONE, "沒有安排模擬")))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def draw_afe(path):
    fig, ax = canvas(860, 620)
    # Column edges: bus, attenuator, op-amp, comparator / RC, MCU
    bus, att, amp, cmp_, mcu = 20, 180, 350, 520, 710
    w, h = 140, 60

    box(ax, amp, 20, w, h, "門檻來源切換", "VIO_x 或 VCCx")
    box(ax, cmp_, 20, w + 10, h, "門檻分壓 + 緩衝", "30%／70%，OPA4376")
    arrow(ax, amp + w + 1, 50, cmp_ - 2, 50)
    arrow(ax, cmp_ + 75, 81, cmp_ + 75, 118)

    box(ax, bus, 120, 130, h, "匯流排", "SDA 或 SCL")
    box(ax, att, 120, w, h, "補償式衰減器", "電壓減半")
    box(ax, amp, 120, w, h, "運放緩衝", "LTC6269")
    box(ax, cmp_, 120, w + 10, h, "比較器 ×2", "MAX962")
    box(ax, mcu, 120, 130, h, "MCU 計時器", "量 tr／tf")
    arrow(ax, bus + 131, 150, att - 2, 150)
    arrow(ax, att + w + 1, 150, amp - 2, 150)
    arrow(ax, amp + w + 1, 142, cmp_ - 2, 142)
    arrow(ax, cmp_ + w + 11, 150, mcu - 2, 150)

    box(ax, amp, 220, w, h, "負電源 AFE_VEE", "約 −0.23 V")
    arrow(ax, amp + 70, 219, amp + 70, 182)
    box(ax, cmp_, 220, w + 10, h, "ADC 驅動 RC", "100 Ω／330 pF")
    box(ax, mcu, 220, 130, h, "MCU ADC", "量電壓電平")
    elbow(ax, [(amp + w, 164), (505, 164), (505, 250), (cmp_ - 2, 250)])
    arrow(ax, cmp_ + w + 11, 250, mcu - 2, 250)

    # Coverage bars: left edge, right edge, text, status
    end, cmp_end = mcu + 130, cmp_ + w + 10
    bars = (
        (bus, att + w, "SIM-1　取樣點對匯流排的負載", DONE),
        (bus, amp + w, "SIM-4　板子斷電時的漏電", DONE),
        (att, end, "SIM-3A　衰減器補償誤差對電平與時序的影響", DONE),
        (amp, end, "SIM-3B／3D　運放穩定度、飽和、ADC 取樣衝擊", DONE),
        (amp, cmp_end, "SIM-3C　負電源與門檻緩衝", DONE),
        (att, end, "SIM-8　tr／tf 量測誤差（完整時序路徑）", DONE),
        (cmp_, end, "SIM-7　取樣與解碼", PENDING),
    )
    y = 310
    for x1, x2, text, style in bars:
        box(ax, x1, y, x2 - x1, 28, text, style=style)
        y += 36
    legend(ax, 20, 584, ((DONE, "模擬已完成"), (PENDING, "模擬未開始")))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    draw_overview(out / "sim_map_overview.png")
    draw_afe(out / "sim_map_afe.png")
