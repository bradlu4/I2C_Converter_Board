"""Ordering data of the generic resistors and capacitors (RV-5): value and size -> part number.

Every part listed here was in stock at LCSC on 2026-12-23. Parts that are chosen for a special property (GJM, ERA,
RT0603, trimmer) carry their number in the page generator instead and are not looked up here.
DC-bias curves were not available as text; the entries marked "bias" still need a look at the vendor's curve.
"""
from __future__ import annotations

# (value, size, tolerance) -> MPN, LCSC
RESISTORS = {
    ("0", "0402", "1%"): ("0402WGF0000TCE", "C17168"),
    ("0.68R", "2512", "1%"): ("HoLRT2512-2W-680mR-1%", "C5127855"),
    ("2.2", "0402", "1%"): ("0402WGF220KTCE", "C25101"),
    ("33", "0402", "1%"): ("0402WGF330JTCE", "C25105"),
    ("100", "0402", "1%"): ("0402WGF1000TCE", "C25076"),
    ("1k", "0402", "1%"): ("0402WGF1001TCE", "C11702"),
    ("2.2k", "0402", "1%"): ("0402WGF2201TCE", "C25879"),
    ("3.32k", "0402", "1%"): ("0402WGF3321TCE", "C60075"),
    ("4.42k", "0402", "1%"): ("0402WGF4421TCE", "C52269"),
    ("4.7k", "0402", "1%"): ("0402WGF4701TCE", "C25900"),
    ("5.1k", "0402", "1%"): ("0402WGF5101TCE", "C25905"),
    ("9.31k", "0402", "1%"): ("0402WGF9311TCE", "C270572"),
    ("10k", "0402", "1%"): ("0402WGF1002TCE", "C25744"),
    ("36.5k", "0402", "1%"): ("0402WGF3652TCE", "C25887"),
    ("49.9k", "0402", "1%"): ("0402WGF4992TCE", "C25897"),
    ("51.1k", "0402", "1%"): ("0402WGF5112TCE", "C25904"),
    ("52.3k", "0402", "1%"): ("0402WGF5232TCE", "C26982"),
    ("75k", "0402", "1%"): ("0402WGF7502TCE", "C25798"),
    ("100k", "0402", "1%"): ("0402WGF1003TCE", "C25741"),
    ("115k", "0402", "1%"): ("0402WGF1153TCE", "C25747"),
    ("143k", "0402", "1%"): ("0402WGF1433TCE", "C82292"),
    ("187k", "0402", "1%"): ("0402WGF1873TCE", "C25761"),
    ("200k", "0402", "1%"): ("0402WGF2003TCE", "C25764"),
    ("332k", "0402", "1%"): ("0402WGF3323TCE", "C44358"),
    ("357k", "0402", "1%"): ("0402WGF3573TCE", "C27005"),
    ("360k", "0402", "1%"): ("0402WGF3603TCE", "C45956"),
    ("475k", "0402", "1%"): ("0402WGF4753TCE", "C25791"),
    ("499k", "0402", "1%"): ("RC-02K4993FT", "C324794"),
    # 0.1 %, 25 ppm/C
    ("4.99k", "0402", "0.1%"): ("PTFR0402B4K99P9", "C2692734"),
    ("7.87k", "0402", "0.1%"): ("RT0402BRD077K87L", "C852920"),
    ("11.5k", "0402", "0.1%"): ("RT0402BRD0711K5L", "C852494"),
    ("13.3k", "0402", "0.1%"): ("PTFR0402B13K3N9", "C2693071"),
    ("15.8k", "0402", "0.1%"): ("AT0402BRD0715K8L", "C850819"),
    ("30.1k", "0402", "0.1%"): ("AT0402BRD0730K1L", "C850952"),
}

# (capacitance, size, dielectric asked for) -> MPN, LCSC, voltage rating, dielectric of the part
CAPACITORS = {
    ("10pF", "0402", "C0G"): ("CL05C100JB5NNNC", "C32949", "50V", "C0G"),
    ("100pF", "0402", "C0G"): ("0402CG101J500NT", "C1546", "50V", "C0G"),
    ("330pF", "0402", "C0G"): ("CL05C331JB5NNNC", "C13533", "50V", "C0G"),
    ("390pF", "0402", "C0G"): ("CC0402JRNPO9BN391", "C282239", "50V", "C0G"),
    ("10nF", "0402", "C0G"): ("GRM1555CYA103JE01D", "C1518210", "35V", "C0G"),
    ("3.3nF", "0402", "X7R"): ("CL05B332KB5NNNC", "C26404", "50V", "X7R"),
    ("10nF", "0402", "X7R"): ("CL05B103KB5NNNC", "C15195", "50V", "X7R"),
    ("100nF", "0402", "X7R"): ("CL05B104KB54PNC", "C307331", "50V", "X7R"),
    ("1uF", "0603", "X7R"): ("CL10B105KA8NNNC", "C29936", "25V", "X7R"),
    ("2.2uF", "0603", "X7R"): ("0603B225K250NT", "C99228", "25V", "X7R"),
    ("2.2uF", "0805", "X7R"): ("CL21B225KAFNNNE", "C19110", "25V", "X7R"),
    ("4.7uF", "0603", "X7R"): ("GRM188C71C475KE21D", "C237615", "16V", "X7S"),       # X7R is not made
    ("4.7uF", "0805", "X7R"): ("CL21B475KAFNNNE", "C98195", "25V", "X7R"),
    ("4.7uF", "1206", "X7R"): ("CL31B475KBHNNNE", "C51205", "50V", "X7R"),           # bias, C101
    ("10uF/10V", "0603", "X7R"): ("GRM188Z71A106MA73D", "C237435", "10V", "X7R"),
    ("10uF/25V", "0603", "X5R"): ("GRT188R61E106ME13D", "C697423", "25V", "X5R"),    # bias, C203 C205
    ("10uF/10V", "0805", "X7R"): ("CL21B106KOQNNNE", "C95841", "16V", "X7R"),
    ("10uF/16V", "0805", "X7R"): ("CL21B106KOQNNNE", "C95841", "16V", "X7R"),
    ("10uF/25V", "0805", "X7R"): ("GRM21BZ71E106KE15L", "C237493", "25V", "X7R"),
    ("10uF/25V", "1206", "X7R"): ("CL31B106KAHNNNE", "C14860", "25V", "X7R"),
    ("22uF/16V", "0805", "X6S"): ("GRM21BC81C226ME44L", "C258782", "16V", "X6S"),    # bias, V6 3V3 3V8
    ("22uF/25V", "1210", "X7R"): ("CC1210KKX7R8BB226", "C5341638", "25V", "X7R"),    # bias, C102 C103
}


def resistor(value: str, size: str, tol: str) -> dict:
    """MPN and LCSC number; an unknown value is an error, so no part can be left without a number."""
    mpn, lcsc = RESISTORS[(value, size, tol)]
    return {"MPN": mpn, "LCSC": lcsc}


def capacitor(value: str, size: str, diel: str) -> dict:
    """Looks for value with its voltage first, then for the bare capacitance; checks the voltage rating."""
    key = (value, size, diel) if (value, size, diel) in CAPACITORS else (value.split("/")[0], size, diel)
    mpn, lcsc, volts, kind = CAPACITORS[key]
    if "/" in value:
        assert float(volts[:-1]) >= float(value.split("/")[1][:-1]), (value, size, volts)
    return {"MPN": mpn, "LCSC": lcsc, "Voltage": volts, "Dielectric": kind}
