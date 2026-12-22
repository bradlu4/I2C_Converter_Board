"""SIM-3 phase B: AFE buffer with the vendor LTC6268/LTC6269 model (LTspice, batch mode).

Chain per channel (spec v1.1 sec. 5.2, Q-16 / Q-19):
    bus -> R1 5.1M || C1 4p -> node -> R2 5.1M || C2ext -> GND
    node -> LTC6268 (one half of LTC6269) unity-gain buffer, 3.3 V single supply
    out  -> comparator inputs (lumped C_cmp, MAX962 has no model in the LTspice library)
    out  -> 100 ohm -> 330 pF -> ADC pin (STM32H7S: C_ADC 3 pF sampling capacitor, R_ADC unknown)

C2ext = C2tot - Cin(model): the vendor model already contains the op-amp input capacitance,
so the external node capacitance is 4 pF - 0.45 pF (includes trace + trimmer at mid range).

Tests
  A  loop gain (series voltage injection in the feedback path): unity-gain frequency, phase margin
  B  closed-loop AC bus -> out: f-3dB, peaking
  C  DC transfer at the low supply limit: out - bus/2 up to bus 5.5 V (input 2.75 V; the
     LTC6269 input range is guaranteed only to 2.8 V at 3.3 V supply, Q-19: rail >= 3.25 V)
  D  step response: 0 -> 5.5 V bus edge, overshoot / settling at the comparator node, max input
     differential voltage (LTC6268 input protection engages above about 2 V)
  E  ADC kickback: 3 pF sampling capacitor, precharged to the opposite end (worst case after the
     other channel in dual mode), connected through R_ADC for the sampling time; error at the end
     of sampling and disturbance at the comparator node
  F  noise at the comparator node, integrated to 50 MHz and 500 MHz
  G  output saturation at the low rail: rising edge from a bus low level of 0..0.2 V, with the
     op-amp V- at 0 V and at a -0.23 V negative bias rail
  H  ADC driver RC options: phase margin and sampling error at 2.5 / 6.5 ADC clocks
  I  2 x MAX962 (Maxim macromodel, --max962) instead of the lumped comparator capacitance:
     phase margin, buffer-output disturbance when the comparators switch, threshold-node shift
     from the comparator input bias current (threshold source = Thevenin R_TH + 10 nF bypass)

The vendor model is referenced from the local LTspice library (.lib LTC6268.sub); it is
encrypted and is NOT copied into the project.

Usage:  python -u run_sim3b.py [--ltspice PATH]
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
WORK = OUT / "sim3b_work"               # generated netlists and LTspice logs (removed unless --keep)
LTSPICE = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"
# Maxim MAX961/MAX962 macromodel, kept outside the repo (no redistribution licence)
MAX962 = HERE.parents[3] / "_spice_models" / "MAX961.FAM"

R1 = R2 = "5.1Meg"
C1 = 4.0e-12
CIN_MODEL = 0.45e-12                    # LTC6268 common-mode input capacitance (datasheet typ)
C2EXT = C1 - CIN_MODEL                  # compensated: R1*C1 = R2*(C2ext + Cin)
RISO, CADC = 100.0, 330e-12             # ADC driver RC (spec 5.2)

VCC_LIST = [3.25, 3.3]                  # Q-19: 3.3 V rail lower limit 3.25 V
VCM_LIST = [0.3, 1.0, 1.7, 2.2, 2.75]   # V at the buffer input (bus = 2 x VCM); stage change ~1.75 V
CCMP_LIST = [2e-12, 5e-12, 10e-12]      # lumped comparator inputs + trace at the buffer output
RADC_LIST = [100.0, 500.0]              # ohm, ADC sampling switch (not published for STM32H7S)
TS_LIST = [33.3e-9, 86.7e-9, 166.7e-9]  # 2.5 / 6.5 / 12.5 ADC clocks at 75 MHz
CS_ADC = 3e-12                          # STM32H7S ADC sampling capacitor (DS14359 Table 107)
RUN_TIMEOUT = 600                       # s per LTspice run
LSB = 3.3 / 4096                        # 12-bit, VREF+ = 3.3 V


def header(vcc: float, ccmp: float, vee: float = 0.0, riso: float = RISO, cadc: float = CADC) -> str:
    return f"""* SIM-3B generated netlist
.lib LTC6268.sub
V1 vcc 0 {vcc}
V2 vee 0 {vee}
R1 bus node {R1}
C1 bus node {C1:.4g}
R2 node 0 {R2}
C2 node 0 {C2EXT:.4g}
Ccmp out 0 {ccmp:.4g}
Riso out adc {riso}
Cadc adc 0 {cadc:.4g}
"""


def net_loop(vcc: float, vcm: float, ccmp: float, riso: float = RISO, cadc: float = CADC) -> str:
    return header(vcc, ccmp, 0.0, riso, cadc) + f"""Vbus bus 0 {2*vcm}
XU1 node fb vcc vee out vcc LTC6268
Vinj fb out 0 AC 1
.ac dec 100 10k 3G
.meas AC ugf WHEN mag(V(out)/V(fb))=1
.meas AC phT FIND ph(-V(out)/V(fb)) WHEN mag(V(out)/V(fb))=1
.meas AC g180 FIND mag(V(out)/V(fb)) WHEN ph(-V(out)/V(fb))=-180
.end
"""


def net_cl(vcc: float, vcm: float, ccmp: float) -> str:
    return header(vcc, ccmp) + f"""Vbus bus 0 {2*vcm} AC 1
XU1 node out vcc vee out vcc LTC6268
.ac dec 100 10k 3G
.meas AC f3db WHEN mag(V(out))=0.35355 FALL=1
.meas AC gpk MAX mag(V(out))
.meas AC g10 FIND mag(V(out)) AT=10Meg
.end
"""


def net_dc(vcc: float) -> str:
    return header(vcc, 5e-12) + """Vbus bus 0 0
XU1 node out vcc vee out vcc LTC6268
.dc Vbus 0 5.6 0.01
.meas DC emax MAX abs(V(out)-0.5*V(bus)) FROM 0 TO 5.5
.meas DC e55 FIND V(out)-0.5*V(bus) AT=5.5
.meas DC e50 FIND V(out)-0.5*V(bus) AT=5.0
.meas DC e000 FIND V(out)-0.5*V(bus) AT=0.0
.meas DC e010 FIND V(out)-0.5*V(bus) AT=0.1
.meas DC e036 FIND V(out)-0.5*V(bus) AT=0.36
.meas DC e100 FIND V(out)-0.5*V(bus) AT=1.0
.end
"""


def net_step(vcc: float, ccmp: float, tr: float, vee: float = 0.0) -> str:
    # bus 0 -> 5.5 V linear edge (30-70 % time = 0.4 * tr_full) starting at 1 us
    tfull = tr / 0.4
    return header(vcc, ccmp, vee) + f"""Vbus bus 0 PULSE(0 5.5 1u {tfull:.4g} {tfull:.4g} 4u 10u)
XU1 node out vcc vee out vcc LTC6268
.tran 0 4u 0 0.2n
.meas TRAN vmax MAX V(out) FROM 1u TO 3u
.meas TRAN vfin FIND V(out) AT=3.5u
.meas TRAN vdif MAX abs(V(node)-V(out)) FROM 1u TO 3u
.meas TRAN thi WHEN V(out)=2.755 CROSS=LAST
.meas TRAN tlo WHEN V(out)=2.745 CROSS=LAST
.end
"""


def net_kick(vcc: float, vcm: float, ccmp: float, radc: float, ts: float,
             riso: float = RISO, cadc: float = CADC) -> str:
    pre = 0.0 if vcm > 1.4 else 2.75        # precharge at the opposite end
    t0 = 4e-6                               # sampling starts at 4 us (bias settled)
    return header(vcc, ccmp, 0.0, riso, cadc) + f"""Vbus bus 0 {2*vcm}
XU1 node out vcc vee out vcc LTC6268
Vpre pre 0 {pre}
* precharge switch closed until 10 ns before sampling, sampling switch closed for ts
Vrst rst 0 PULSE(1 0 {t0-10e-9:.6g} 1n 1n 1 2)
Vsmp smp 0 PULSE(0 1 {t0:.6g} 0.5n 0.5n {ts:.6g} 2)
Spre cs pre rst 0 SWM
Ssmp adc cs smp 0 SWA
Cs cs 0 {CS_ADC:.4g}
.model SWM SW(Ron=1 Roff=1T Vt=0.5 Vh=0)
.model SWA SW(Ron={radc} Roff=1T Vt=0.5 Vh=0)
.tran 0 {t0+ts+200e-9:.6g} 0 0.1n
.meas TRAN vref FIND V(out) AT={t0-20e-9:.6g}
.meas TRAN vcs FIND V(cs) AT={t0+ts-0.6e-9:.6g}
.meas TRAN dout MAX abs(V(out)-vref) FROM {t0:.6g} TO {t0+ts+200e-9:.6g}
.end
"""


def net_noise(vcc: float, vcm: float) -> str:
    return header(vcc, 5e-12) + f"""Vbus bus 0 {2*vcm} AC 1
XU1 node out vcc vee out vcc LTC6268
.noise V(out) Vbus dec 50 100 2G
.meas NOISE vn50 INTEG V(onoise) FROM 100 TO 50Meg
.meas NOISE vn500 INTEG V(onoise) FROM 100 TO 500Meg
.end
"""


def net_sat(vlow: float, vee: float) -> str:
    """Rising bus edge (tr 30 ns) from a low level vlow: delay of the buffer output vs the node
    at the lowest comparator threshold (1.2 V x 30 % x 0.5 = 0.18 V) and at 1.0 V."""
    return header(3.3, 5e-12, vee) + f"""Vbus bus 0 PULSE({vlow} 5.5 3u 75n 75n 4u 10u)
XU1 node out vcc vee out vcc LTC6268
.tran 0 4u 0 0.2n
.meas TRAN vlow FIND V(out) AT=2.9u
.meas TRAN tn WHEN V(node)=0.18 RISE=1
.meas TRAN to WHEN V(out)=0.18 RISE=1
.meas TRAN tn2 WHEN V(node)=1.0 RISE=1
.meas TRAN to2 WHEN V(out)=1.0 RISE=1
.end
"""


VEE_NEG = -0.23                         # negative bias rail option (e.g. a -0.23 V bias generator)
RTH_LIST = [100.0, 1e3, 10e3]           # ohm, Thevenin resistance of the threshold divider


def cmp_block(model: Path, rth: float, vth30: float, vth70: float) -> str:
    """Two MAX962 halves on the buffer output: + inputs at 'out', - inputs at the thresholds."""
    return f""".include "{model.as_posix()}"
.option ITL4=50 RELTOL=0.001
Vcmp vcmp 0 3.3
Vt30 t30s 0 {vth30}
Rt30 t30s t30 {rth}
Ct30 t30 0 10n
Vt70 t70s 0 {vth70}
Rt70 t70s t70 {rth}
Ct70 t70 0 10n
XC30 out t30 vcmp 0 0 q30 q30b max962
XC70 out t70 vcmp 0 0 q70 q70b max962
Cq30 q30 0 5p
Cq70 q70 0 5p
Ctr out 0 1p
"""


def net_cmp_loop(model: Path) -> str:
    # bus 2 V -> buffer 1.0 V; thresholds 0.75 / 1.75 V (5 V system): one comparator high, one low
    return header(3.25, 0.0, VEE_NEG) + cmp_block(model, 1e3, 0.75, 1.75) + """Vbus bus 0 2.0
XU1 node fb vcc vee out vcc LTC6268
Vinj fb out 0 AC 1
.ac dec 100 10k 3G
.meas AC ugf WHEN mag(V(out)/V(fb))=1
.meas AC phT FIND ph(-V(out)/V(fb)) WHEN mag(V(out)/V(fb))=1
.end
"""


def net_cmp_tran(model: Path, rth: float, with_cmp: bool) -> str:
    """5 V system, bus 0 -> 5 V linear edge (tr 30 ns 30-70 %) at 2 us and back at 4 us."""
    vth30, vth70 = 0.75, 1.75
    blk = cmp_block(model, rth, vth30, vth70) if with_cmp else "Ctr out 0 1p\nCx out 0 4p\n"
    return header(3.25, 0.0, VEE_NEG) + blk + f"""Vbus bus 0 PULSE(0 5 2u 75n 75n 2u 10u)
XU1 node out vcc vee out vcc LTC6268
.tran 0 5u 0 0.1n
.meas TRAN dmax MAX abs(V(out)-V(node)) FROM 1.9u TO 5u
""" + (f""".meas TRAN t30dc FIND V(t30) AT=1.9u
.meas TRAN t70dc FIND V(t70) AT=1.9u
.meas TRAN t30pk MAX abs(V(t30)-t30dc) FROM 1.9u TO 5u
.meas TRAN t70pk MAX abs(V(t70)-t70dc) FROM 1.9u TO 5u
.meas TRAN tq30 WHEN V(q30)=1.65 RISE=1
.meas TRAN tq70 WHEN V(q70)=1.65 RISE=1
.meas TRAN tb30 WHEN V(bus)=1.5 RISE=1
.meas TRAN tb70 WHEN V(bus)=3.5 RISE=1
""" if with_cmp else "") + ".end\n"


# ---------------------------------------------------------------- LTspice runner
NUM = r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"


def run(ltspice: Path, name: str, netlist: str) -> dict[str, str]:
    """Run one netlist in LTspice batch mode, return {meas name: text after the name}."""
    cir = WORK / f"{name}.cir"
    cir.write_text(netlist, encoding="ascii")
    subprocess.run([str(ltspice), "-b", str(cir)], check=True, timeout=RUN_TIMEOUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw = (WORK / f"{name}.log").read_bytes()
    text = raw.decode("utf-16-le") if b"\x00" in raw[:200] else raw.decode("latin-1")
    for ext in (".raw", ".op.raw", ".db"):                 # keep only netlist + log
        (WORK / f"{name}{ext}").unlink(missing_ok=True)
    res = {}
    for line in text.splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line.strip())
        if m and m.group(1).lower() not in ("circuit", "solver", "warning", "error", "files"):
            res[m.group(1).lower()] = m.group(2)
    if "error" in text.lower() and not res:
        raise RuntimeError(f"{name}: LTspice error\n{text[:2000]}")
    return res


def val(s: str | None, kind: str = "num") -> float:
    """Parse a .meas result: plain number ('... AT 1.2e8' -> AT value for kind='at'),
    or complex '(x dB, y°)' -> dB or degrees."""
    if s is None:
        return float("nan")
    if kind == "real":                  # real value printed as '(x dB, 0 or 180 deg)'
        m = re.search(r"\((" + NUM + r")dB,(" + NUM + r")", s)
        if m:
            mag = 10 ** (float(m.group(1)) / 20)
            return -mag if abs(abs(float(m.group(2))) - 180) < 1 else mag
        kind = "num"
    if kind == "at":
        m = re.search(r"\bAT\s+(" + NUM + ")", s, re.I)
        return float(m.group(1)) if m else float("nan")
    m = re.search(r"\((" + NUM + r")dB,(" + NUM + r")", s)
    if m:
        return float(m.group(1)) if kind in ("num", "db") else float(m.group(2))
    m = re.search(r"=\s*(" + NUM + ")", s)
    return float(m.group(1)) if m else float("nan")


# ---------------------------------------------------------------- tests
def write_csv(name: str, rows: list[dict]) -> None:
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote results/{name} ({len(rows)} rows)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ltspice", type=Path, default=LTSPICE)
    ap.add_argument("--keep", action="store_true", help="keep generated netlists and LTspice logs")
    ap.add_argument("--max962", type=Path, default=MAX962, help="MAX961.FAM macromodel (outside the repo)")
    args = ap.parse_args()
    lt = args.ltspice
    WORK.mkdir(parents=True, exist_ok=True)

    print("== A/B: loop gain and closed loop ==")
    ac = []
    for vcc in VCC_LIST:
        for vcm in VCM_LIST:
            for cc in CCMP_LIST:
                tag = f"v{vcc}_cm{vcm}_c{cc*1e12:g}"
                a = run(lt, "loop_" + tag, net_loop(vcc, vcm, cc))
                b = run(lt, "cl_" + tag, net_cl(vcc, vcm, cc))
                ugf, pht = val(a.get("ugf"), "at"), val(a.get("pht"), "real")
                pm = 180.0 + ((pht + 180.0) % 360.0 - 180.0)          # phase of T at UGF -> margin
                gm = -20 * math.log10(val(a.get("g180"), "real")) if a.get("g180") else float("nan")
                row = dict(vcc=vcc, vcm=vcm, ccmp_pf=cc * 1e12, ugf_mhz=round(ugf / 1e6, 1),
                           pm_deg=round(pm, 1), gm_db=round(gm, 1), f3db_mhz=round(val(b.get("f3db"), "at") / 1e6, 1),
                           peak_db=round(val(b.get("gpk"), "db") + 6.0206, 2),
                           g10_db=round(val(b.get("g10"), "db") + 6.0206, 3))
                ac.append(row)
                print(f"  VCC {vcc} VCM {vcm} Ccmp {cc*1e12:g} pF: UGF {row['ugf_mhz']} MHz, PM {row['pm_deg']} deg,"
                      f" GM {row['gm_db']} dB, f-3dB {row['f3db_mhz']} MHz, peak {row['peak_db']} dB", flush=True)
    write_csv("sim3b_ac.csv", ac)

    print("\n== C: DC transfer (out - bus/2) ==")
    dc = []
    for vcc in VCC_LIST:
        r = run(lt, f"dc_v{vcc}", net_dc(vcc))
        row = dict(vcc=vcc, emax_mv=round(val(r.get("emax")) * 1e3, 3))
        for k, b in (("e000", "0.0"), ("e010", "0.1"), ("e036", "0.36"), ("e100", "1.0"), ("e50", "5.0"), ("e55", "5.5")):
            row[f"err_bus{b}_mv"] = round(val(r.get(k)) * 1e3, 3)
        dc.append(row)
        print(f"  VCC {vcc}: max |error| {row['emax_mv']} mV (bus 0..5.5 V); "
              + ", ".join(f"bus {k[7:-3]} V {v} mV" for k, v in row.items() if k.startswith("err_bus")), flush=True)
    write_csv("sim3b_dc.csv", dc)

    print("\n== D: step response, bus 0 -> 5.5 V ==")
    st = []
    for vee in (0.0, VEE_NEG):
      for vcc in VCC_LIST:
        for cc in CCMP_LIST:
            for tr in (30e-9, 50e-9):
                r = run(lt, f"step_e{vee}_v{vcc}_c{cc*1e12:g}_tr{tr*1e9:g}", net_step(vcc, cc, tr, vee))
                vfin = val(r.get("vfin"))
                row = dict(vee=vee, vcc=vcc, ccmp_pf=cc * 1e12, tr_ns=tr * 1e9,
                           overshoot_mv=round((val(r.get("vmax")) - vfin) * 1e3, 2),
                           vfin=round(vfin, 4), vdiff_max_mv=round(val(r.get("vdif")) * 1e3, 1),
                           settle_5mv_ns=round((max(val(r.get("thi"), "at"), val(r.get("tlo"), "at"))
                                                - 1e-6 - tr / 0.4) * 1e9, 1))
                st.append(row)
                print(f"  VEE {vee} VCC {vcc} Ccmp {cc*1e12:g} pF tr {tr*1e9:g} ns: overshoot {row['overshoot_mv']} mV,"
                      f" settle +-5 mV {row['settle_5mv_ns']} ns after edge end, final {row['vfin']} V, max |Vin+ - Vin-| {row['vdiff_max_mv']} mV", flush=True)
    write_csv("sim3b_step.csv", st)

    print("\n== E: ADC kickback (12-bit LSB = %.3f mV) ==" % (LSB * 1e3))
    kb = []
    for vcm in (0.3, 2.75):
        for radc in RADC_LIST:
            for ts in TS_LIST:
                r = run(lt, f"kick_cm{vcm}_r{radc:g}_ts{ts*1e9:.0f}", net_kick(3.25, vcm, 5e-12, radc, ts))
                err = val(r.get("vcs")) - val(r.get("vref"))
                row = dict(vcm=vcm, radc=radc, ts_ns=round(ts * 1e9, 1), err_mv=round(err * 1e3, 3),
                           err_lsb=round(err / LSB, 2), dout_mv=round(val(r.get("dout")) * 1e3, 2))
                kb.append(row)
                print(f"  VCM {vcm} R_ADC {radc:g} ts {row['ts_ns']} ns: sample error {row['err_lsb']} LSB,"
                      f" comparator-node disturbance {row['dout_mv']} mV", flush=True)
    write_csv("sim3b_kick.csv", kb)

    print("\n== F: noise at the comparator node ==")
    nz = []
    for vcm in (1.0, 2.2):
        r = run(lt, f"noise_cm{vcm}", net_noise(3.3, vcm))
        row = dict(vcm=vcm, vn50_uv=round(val(r.get("vn50")) * 1e6, 1), vn500_uv=round(val(r.get("vn500")) * 1e6, 1))
        nz.append(row)
        print(f"  VCM {vcm}: {row['vn50_uv']} uV rms to 50 MHz, {row['vn500_uv']} uV rms to 500 MHz", flush=True)
    write_csv("sim3b_noise.csv", nz)

    print("\n== G: output saturation at the low rail (rising edge from bus low level) ==")
    sat = []
    for vee in (0.0, VEE_NEG):
        for vlow in (0.0, 0.02, 0.04, 0.06, 0.1, 0.2):
            r = run(lt, f"sat_e{vee}_l{vlow}", net_sat(vlow, vee))
            row = dict(vee=vee, bus_low=vlow, out_low_mv=round(val(r.get("vlow")) * 1e3, 1),
                       delay_018_ns=round((val(r.get("to"), "at") - val(r.get("tn"), "at")) * 1e9, 1),
                       delay_100_ns=round((val(r.get("to2"), "at") - val(r.get("tn2"), "at")) * 1e9, 1))
            sat.append(row)
            print(f"  VEE {vee} V, bus low {vlow} V: output low {row['out_low_mv']} mV, delay at 0.18 V"
                  f" {row['delay_018_ns']} ns, at 1.0 V {row['delay_100_ns']} ns", flush=True)
    write_csv("sim3b_sat.csv", sat)

    print("\n== H: ADC driver RC options (2.5-clock sampling, opposite-end precharge, R_ADC 100 ohm) ==")
    rc = []
    for riso, cadc in ((100, 330e-12), (100, 1e-9), (47, 1e-9), (47, 2.2e-9), (22, 2.2e-9)):
        a = run(lt, f"rcloop_r{riso}_c{cadc*1e12:g}", net_loop(3.25, 1.7, 5e-12, riso, cadc))
        pm = 180.0 + ((val(a.get("pht"), "real") + 180.0) % 360.0 - 180.0)
        errs = []
        for vcm in (0.3, 2.75):
            for ts in TS_LIST[:2]:
                r = run(lt, f"rckick_r{riso}_c{cadc*1e12:g}_cm{vcm}_ts{ts*1e9:.0f}",
                        net_kick(3.25, vcm, 5e-12, 100.0, ts, riso, cadc))
                errs.append((ts, (val(r.get("vcs")) - val(r.get("vref"))) / LSB, val(r.get("dout")) * 1e3))
        e25 = max(abs(e) for ts, e, d in errs if ts == TS_LIST[0])
        e65 = max(abs(e) for ts, e, d in errs if ts == TS_LIST[1])
        dmax = max(d for ts, e, d in errs)
        row = dict(riso=riso, cadc_pf=cadc * 1e12, fc_mhz=round(1 / (6.2832 * riso * cadc) / 1e6, 2),
                   pm_deg=round(pm, 1), err_2p5clk_lsb=round(e25, 2), err_6p5clk_lsb=round(e65, 2),
                   cmp_node_mv=round(dmax, 2))
        rc.append(row)
        print(f"  {riso} ohm / {cadc*1e12:g} pF (fc {row['fc_mhz']} MHz): PM {row['pm_deg']} deg,"
              f" sample error {row['err_2p5clk_lsb']} LSB @2.5 clk, {row['err_6p5clk_lsb']} LSB @6.5 clk,"
              f" comparator node {row['cmp_node_mv']} mV", flush=True)
    write_csv("sim3b_rc.csv", rc)

    if args.max962.exists():
        print("\n== I: 2 x MAX962 macromodel on the buffer output (VEE %.2f V, 5 V system) ==" % VEE_NEG)
        a = run(lt, "cmp_loop", net_cmp_loop(args.max962))
        ugf = val(a.get("ugf"), "at")
        pm = 180.0 + ((val(a.get("pht"), "real") + 180.0) % 360.0 - 180.0)
        ref = run(lt, "cmp_ref", net_cmp_tran(args.max962, 1e3, False))
        print(f"  loop: UGF {ugf/1e6:.1f} MHz, PM {pm:.1f} deg (vs lumped 5 pF: 51.9 deg)")
        print(f"  reference (lumped 5 pF): max |out - node| {val(ref.get('dmax'))*1e3:.2f} mV", flush=True)
        cm = []
        for rth in RTH_LIST:
            r = run(lt, f"cmp_tran_r{rth:g}", net_cmp_tran(args.max962, rth, True))
            row = dict(rth=rth, ugf_mhz=round(ugf / 1e6, 1), pm_deg=round(pm, 1),
                       out_dev_mv=round(val(r.get("dmax")) * 1e3, 2),
                       out_dev_ref_mv=round(val(ref.get("dmax")) * 1e3, 2),
                       th30_shift_mv=round((val(r.get("t30dc")) - 0.75) * 1e3, 3),
                       th70_shift_mv=round((val(r.get("t70dc")) - 1.75) * 1e3, 3),
                       th30_pk_mv=round(val(r.get("t30pk")) * 1e3, 3), th70_pk_mv=round(val(r.get("t70pk")) * 1e3, 3),
                       tr_meas_ns=round((val(r.get("tq70"), "at") - val(r.get("tq30"), "at")) * 1e9, 2),
                       tr_true_ns=round((val(r.get("tb70"), "at") - val(r.get("tb30"), "at")) * 1e9, 2))
            cm.append(row)
            print(f"  R_TH {rth:g} ohm: max |out - node| {row['out_dev_mv']} mV; threshold DC shift"
                  f" {row['th30_shift_mv']} / {row['th70_shift_mv']} mV, transient {row['th30_pk_mv']} /"
                  f" {row['th70_pk_mv']} mV; tr measured {row['tr_meas_ns']} ns vs true {row['tr_true_ns']} ns",
                  flush=True)
        write_csv("sim3b_cmp.csv", cm)
    else:
        print(f"\n(skip I: MAX962 model not found at {args.max962})")

    if not args.keep:                   # netlists/logs are regenerated on every run
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
