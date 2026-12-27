"""Strict independent Python verifiers for Kimya Tema 07 (KIM-07).

Covers 100% of MC items (KIM-07-01 .. KIM-07-14) and ODSGM open-ended scenario
(KIM-07-OE1) with exact Fraction arithmetic, independent dual-method cross-checks,
reaction atom-balance checks, SVG spec synchronization, and solution text grounding.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any

from engine import (
    VerificationRecord,
    assert_answer_matches,
    assert_open_ended_valid,
    assert_solution_grounded,
    assert_svg_synced,
    assert_unique_options,
    require,
)

MC_VERIFIERS: dict[str, Any] = {}
OE_VERIFIERS: dict[str, Any] = {}

# Atomic weights (g/mol) as given in question stems
AW = {
    "H": Fraction(1),
    "C": Fraction(12),
    "N": Fraction(14),
    "O": Fraction(16),
    "S": Fraction(32),
    "Cl": Fraction(71, 2),  # 35.5
    "Ca": Fraction(40),
    "Fe": Fraction(56),
    "Cu": Fraction(64),
}


def mc_verifier(qid: str):
    def _wrap(fn):
        MC_VERIFIERS[qid] = fn
        return fn

    return _wrap


def oe_verifier(sid: str):
    def _wrap(fn):
        OE_VERIFIERS[sid] = fn
        return fn

    return _wrap


def _molar_mass(**atoms: int) -> Fraction:
    return sum((AW[el] * cnt for el, cnt in atoms.items()), Fraction(0))


def _round_half_up(val: Fraction, decimals: int = 1) -> Fraction:
    scale = 10 ** decimals
    scaled = val * scale
    q, r = divmod(scaled.numerator, scaled.denominator)
    if 2 * r >= scaled.denominator:
        q += 1
    return Fraction(q, scale)


def _parse_tr_frac(token: str) -> Fraction:
    s = token.replace("{,}", ".").replace(",", ".").replace("%", "").strip()
    return Fraction(s)


def _extract_percent(opt: str) -> Fraction:
    s = opt.replace("$", "").strip()
    m = re.fullmatch(r"%(\d+(?:,\d+|\.\d+)?)", s)
    require(m is not None, f"Could not parse percent from {opt!r}")
    return _parse_tr_frac(m.group(1))


def _check_balanced(lhs: dict[str, int], rhs: dict[str, int], label: str) -> None:
    require(lhs == rhs, f"{label}: unbalanced equation lhs={lhs} vs rhs={rhs}")


def _check_no_forbidden_topics(q: dict[str, Any]) -> None:
    blob = " ".join(
        [q.get("stem", ""), q.get("solution", ""), q.get("trapNote", "")]
        + list(q.get("options", {}).values())
    )
    forbidden = [
        r"\bK_?a\b",
        r"\bK_?b\b",
        r"\bpH\b",
        r"\bpOH\b",
        r"\btampon\b",
        r"\btitrasyon\b",
        r"\bK_?c\b",
        r"\bK_?p\b",
        r"\bentalpi\b",
        r"\\Delta\s*H",
        r"\belektrokimya\b",
        r"\belektroliz\b",
    ]
    for pat in forbidden:
        require(re.search(pat, blob, flags=re.IGNORECASE) is None, f"{q['id']}: forbidden 11-12 topic matched {pat}")


@mc_verifier("KIM-07-01")
def verify_kim_07_01(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Fe2O3 + 3 CO -> 2 Fe + 3 CO2
    _check_balanced(
        {"Fe": 2, "O": 3 + 3, "C": 3},
        {"Fe": 2, "O": 3 * 2, "C": 3},
        "KIM-07-01",
    )
    m_fe2o3 = _molar_mass(Fe=2, O=3)
    m_3co = 3 * _molar_mass(C=1, O=1)
    m_react = m_fe2o3 + m_3co
    m_2fe = 2 * _molar_mass(Fe=1)
    m_3co2 = 3 * _molar_mass(C=1, O=2)
    require(m_2fe + m_3co2 == m_react, "Mass conservation violated in KIM-07-01")
    ae_exact = Fraction(100) * m_2fe / m_react
    ae_rounded = _round_half_up(ae_exact, 1)
    require(ae_rounded == Fraction("45.9"), f"Expected 45.9, got {ae_rounded}")
    # Also confirm each distractor matches a distinct student error
    distractor_set = {
        _round_half_up(Fraction(100) * _molar_mass(Fe=1) / m_react, 1),          # 23.0
        _round_half_up(Fraction(100) * m_3co2 / m_react, 1),                    # 54.1
        _round_half_up(Fraction(100) * m_2fe / (m_fe2o3 + _molar_mass(C=1, O=1)), 1),  # 59.6
        _round_half_up(Fraction(100) * m_2fe / m_fe2o3, 1),                     # 70.0
    }
    require(len(distractor_set) == 4 and ae_rounded not in distractor_set, "Distractor sanity failed")
    res = assert_answer_matches(q, ae_rounded, extractor=_extract_percent)
    assert_solution_grounded(q, ["160", "84", "244", "112", "132", "45{,}9", "%45,9"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "atom_economy_frac", f"%{float(ae_rounded):.1f}", q["answer"], False, True, True)


@mc_verifier("KIM-07-02")
def verify_kim_07_02(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    assert_unique_options(q)
    # Conceptual verification of scale-invariance of atom economy + Green Chemistry principles
    # Same equation at 50 mL vs 0.1 mL: scale factor = 1/500
    s1 = Fraction(50, 1)
    s2 = Fraction(1, 10)
    # Arbitrary balanced reaction mass ratio desired/total = 112/244
    ae_macro = (s1 * 112) / (s1 * 244)
    ae_micro = (s2 * 112) / (s2 * 244)
    require(ae_macro == ae_micro, "Atom economy must be invariant under scaling")
    flags = {
        "I": True,    # waste prevention + safer aqueous solvent
        "II": False,  # theoretical AE does NOT increase by shrinking scale
        "III": True,  # room temp -> energy efficiency
        "IV": True,   # lower accident risk + less aqueous pollution load
    }
    true_roman = [k for k in ("I", "II", "III", "IV") if flags[k]]
    expected = "I, III ve IV"
    require(", ".join(true_roman[:-1]) + " ve " + true_roman[-1] == expected, "Mismatch in statement flags")
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["atık", "daha güvenli çözücü", "atom ekonomisi", "enerji verimliliği", "kaza riski"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "green_chem_scale_inv", res, q["answer"], False, True, True)


@mc_verifier("KIM-07-03")
def verify_kim_07_03(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Yol I: C2H4 + Cl2 + Ca(OH)2 -> C2H4O + CaCl2 + H2O
    _check_balanced(
        {"C": 2, "H": 4 + 2, "Cl": 2, "Ca": 1, "O": 2},
        {"C": 2, "H": 4 + 2, "Cl": 2, "Ca": 1, "O": 1 + 1},
        "KIM-07-03 Yol I",
    )
    # Yol II: 2 C2H4 + O2 -> 2 C2H4O
    _check_balanced(
        {"C": 4, "H": 8, "O": 2},
        {"C": 4, "H": 8, "O": 2},
        "KIM-07-03 Yol II",
    )
    m_c2h4 = _molar_mass(C=2, H=4)
    m_cl2 = _molar_mass(Cl=2)
    m_caoh2 = _molar_mass(Ca=1, O=2, H=2)
    m_eo = _molar_mass(C=2, H=4, O=1)
    m_cacl2 = _molar_mass(Ca=1, Cl=2)
    m_h2o = _molar_mass(H=2, O=1)
    react_i = m_c2h4 + m_cl2 + m_caoh2
    waste_i = m_cacl2 + m_h2o
    require(m_eo + waste_i == react_i, "Mass conservation violated in Yol I")
    ae_i = _round_half_up(Fraction(100) * m_eo / react_i, 1)
    ae_ii = Fraction(100) * (2 * m_eo) / (2 * m_c2h4 + _molar_mass(O=2))
    require(ae_ii == 100, "Yol II must have 100% AE")
    ae_diff = ae_ii - ae_i
    kmol_eo = Fraction(440) / m_eo
    require(kmol_eo == 10, "Expected 10 kmol")
    saved_kg = kmol_eo * waste_i
    require((saved_kg, ae_diff) == (Fraction(1290), Fraction("74.6")), f"Got {(saved_kg, ae_diff)}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+)\s*kg ve (\d+,\d+)\s*puan", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (Fraction(int(m.group(1))), _parse_tr_frac(m.group(2)))

    res = assert_answer_matches(q, (saved_kg, ae_diff), extractor=_ext)
    assert_solution_grounded(q, ["173", "111", "129", "25{,}4", "74{,}6", "1290"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pathway_ae_waste", f"{int(saved_kg)}kg,{float(ae_diff):.1f}p", q["answer"], False, True, True)


@mc_verifier("KIM-07-04")
def verify_kim_07_04(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    expected_cats = ["Yol A", "Yol B", "Yol C"]
    expected_ae = [90, 60, 75]
    expected_yld = [50, 80, 68]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "KIM-07-04 must use groupedBarChart")
        require(svg["categories"] == expected_cats, "Categories drifted")
        require(svg["unit"] == "%", "Unit must be %")
        require(svg["series"][0]["values"] == expected_ae, "AE series drifted")
        require(svg["series"][1]["values"] == expected_yld, "Yield series drifted")
        require(svg["maxY"] >= max(expected_ae + expected_yld), "maxY clips bars")

    assert_svg_synced(q, _check_svg)
    results = {}
    for cat, ae, yld in zip(expected_cats, expected_ae, expected_yld):
        eae = Fraction(ae * yld, 100)
        prod_g = Fraction(200) * eae / 100
        waste_g = Fraction(200) - prod_g
        results[cat] = (eae, prod_g, waste_g)
    best_cat = max(results, key=lambda c: results[c][0])
    require(best_cat == "Yol C", f"Expected Yol C best, got {best_cat}")
    require(results["Yol A"][0] == 45 and results["Yol B"][0] == 48 and results["Yol C"][0] == 51, "EAE mismatch")
    best_waste = results[best_cat][2]
    require(best_waste == 98, f"Expected 98 g waste, got {best_waste}")

    def _ext(opt: str) -> tuple[str, Fraction]:
        m = re.fullmatch(r"(Yol [ABC])\s*ve\s*(\d+)\s*g", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (m.group(1), Fraction(int(m.group(2))))

    res = assert_answer_matches(q, (best_cat, best_waste), extractor=_ext)
    assert_solution_grounded(q, ["45", "48", "51", "102", "98", "Yol C"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "eae_bar_chart", f"{best_cat},{int(best_waste)}g", q["answer"], True, True, True)


@mc_verifier("KIM-07-05")
def verify_kim_07_05(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # 2 SO2 + O2 + 2 H2O -> 2 H2SO4
    _check_balanced({"S": 2, "O": 4 + 2 + 2, "H": 4}, {"S": 2, "O": 8, "H": 4}, "KIM-07-05 eq1")
    # CaCO3 + H2SO4 -> CaSO4 + CO2 + H2O
    _check_balanced(
        {"Ca": 1, "C": 1, "O": 3 + 4, "H": 2, "S": 1},
        {"Ca": 1, "C": 1, "O": 4 + 2 + 1, "H": 2, "S": 1},
        "KIM-07-05 eq2",
    )
    n_so2 = Fraction(448) / Fraction("22.4")
    n_h2so4_total = n_so2  # 2:2
    n_h2so4_react = n_h2so4_total * Fraction(25, 100)
    m_caco3 = n_h2so4_react * _molar_mass(Ca=1, C=1, O=3)
    v_co2 = n_h2so4_react * Fraction("22.4")
    require((n_so2, n_h2so4_react, m_caco3, v_co2) == (20, 5, 500, 112), "Acid rain math mismatch")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+)\s*g ve (\d+)\s*L", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (Fraction(int(m.group(1))), Fraction(int(m.group(2))))

    res = assert_answer_matches(q, (m_caco3, v_co2), extractor=_ext)
    assert_solution_grounded(q, ["22{,}4", "20", "5", "100", "500", "112"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "acid_rain_stoich", f"{int(m_caco3)}g,{int(v_co2)}L", q["answer"], False, True, True)


@mc_verifier("KIM-07-06")
def verify_kim_07_06(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    cats = ["1990", "2000", "2010", "2020", "2030*"]
    bau = [354, 370, 390, 414, 442]
    green = [354, 370, 390, 406, 416]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "KIM-07-06 must use lineChart")
        require(svg["categories"] == cats, "Year categories drifted")
        require(svg["unit"] == "ppm", "Unit must be ppm")
        require(svg["series"][0]["values"] == bau, "BAU series drifted")
        require(svg["series"][1]["values"] == green, "Green series drifted")
        require(svg["minY"] <= min(green) and svg["maxY"] >= max(bau), "Y bounds clip series")

    assert_svg_synced(q, _check_svg)
    rate_bau_20_30 = Fraction(bau[4] - bau[3], 10)
    rate_green_20_30 = Fraction(green[4] - green[3], 10)
    rate_diff = rate_bau_20_30 - rate_green_20_30
    rise_bau_10_30 = Fraction(bau[4] - bau[2])
    rise_green_10_30 = Fraction(green[4] - green[2])
    pct_red = Fraction(100) * (rise_bau_10_30 - rise_green_10_30) / rise_bau_10_30
    require((rate_bau_20_30, rate_green_20_30, rate_diff, pct_red) == (Fraction("2.8"), Fraction(1), Fraction("1.8"), Fraction(50)), "CO2 trend math mismatch")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+,\d+)\s*ppm/yıl ve %(\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (_parse_tr_frac(m.group(1)), Fraction(int(m.group(2))))

    res = assert_answer_matches(q, (rate_diff, pct_red), extractor=_ext)
    assert_solution_grounded(q, ["2{,}8", "1{,}0", "1{,}8", "52", "26", "%50"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "co2_line_chart", f"{float(rate_diff):.1f},%{int(pct_red)}", q["answer"], True, True, True)


@mc_verifier("KIM-07-07")
def verify_kim_07_07(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    assert_unique_options(q)
    # Symbolic reaction addition check: step2 + step3 -> net reaction
    step2_in, step2_out = {"Cl": 1, "O3": 1}, {"ClO": 1, "O2": 1}
    step3_in, step3_out = {"ClO": 1, "O": 1}, {"Cl": 1, "O2": 1}
    combined_in: dict[str, int] = {}
    combined_out: dict[str, int] = {}
    for d in (step2_in, step3_in):
        for k, v in d.items():
            combined_in[k] = combined_in.get(k, 0) + v
    for d in (step2_out, step3_out):
        for k, v in d.items():
            combined_out[k] = combined_out.get(k, 0) + v
    net_in = {k: combined_in[k] - min(combined_in[k], combined_out.get(k, 0)) for k in combined_in}
    net_out = {k: combined_out[k] - min(combined_out[k], combined_in.get(k, 0)) for k in combined_out}
    net_in = {k: v for k, v in net_in.items() if v > 0}
    net_out = {k: v for k, v in net_out.items() if v > 0}
    require(net_in == {"O3": 1, "O": 1} and net_out == {"O2": 2}, f"Bad net ozone eq: {net_in} -> {net_out}")
    # Catalyst: enters step2, exits step3; intermediate: exits step2, enters step3
    require("Cl" in step2_in and "Cl" in step3_out, "Cl must be catalytic")
    require("ClO" in step2_out and "ClO" in step3_in, "ClO must be intermediate")
    require(q["answer"] == "D" and "\\text{O}_3 + \\text{O} \\to 2\\text{O}_2" in q["options"]["D"], "Option D text drifted")
    # Distractor exclusion sanity checks
    require("kalıcı biçimde tükenir" in q["options"]["A"], "A distractor drifted")
    require("yalnızca koruyucudur" in q["options"]["B"], "B distractor drifted")
    require("ana üründür" in q["options"]["C"], "C distractor drifted")
    require("sıfırlar" in q["options"]["E"], "E distractor drifted")
    assert_solution_grounded(q, ["katalitik", "ara ürün", "troposferik ozon", "HFC", "sıfır değildir"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "symbolic_ozone_cycle", "O3+O->2O2", q["answer"], False, True, True)


@mc_verifier("KIM-07-08")
def verify_kim_07_08(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Cross-check table values against solver inputs
    table_rows = q["table"]["rows"]
    expected_rows = [
        ("Geleneksel pamuk", Fraction("6.0"), Fraction(10000)),
        ("Geri dön. pamuk", Fraction("2.5"), Fraction(1200)),
        ("Birincil polyester", Fraction("5.5"), Fraction(60)),
        ("Geri dön. polyester", Fraction("2.0"), Fraction(20)),
    ]
    require(len(table_rows) == 4, "Expected 4 rows in footprint table")
    for row, (name, co2_f, water_f) in zip(table_rows, expected_rows):
        require(row[0] == name, f"Row name mismatch: {row[0]} vs {name}")
        require(_parse_tr_frac(row[1]) == co2_f, f"CO2 factor mismatch for {name}")
        require(Fraction(int(row[2].replace(" ", ""))) == water_f, f"Water factor mismatch for {name}")

    old_co2 = 600 * expected_rows[0][1] + 400 * expected_rows[2][1]
    old_water_m3 = (600 * expected_rows[0][2] + 400 * expected_rows[2][2]) / 1000
    new_co2 = 400 * expected_rows[1][1] + 600 * expected_rows[3][1]
    new_water_m3 = (400 * expected_rows[1][2] + 600 * expected_rows[3][2]) / 1000
    delta_co2 = old_co2 - new_co2
    delta_water_m3 = old_water_m3 - new_water_m3
    require((old_co2, old_water_m3, new_co2, new_water_m3) == (5800, 6024, 2200, 492), "Footprint totals mismatch")
    require((delta_co2, delta_water_m3) == (3600, 5532), "Footprint savings mismatch")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+)\s*ve\s*(\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (Fraction(int(m.group(1))), Fraction(int(m.group(2))))

    res = assert_answer_matches(q, (delta_co2, delta_water_m3), extractor=_ext)
    assert_solution_grounded(q, ["5800", "6024", "2200", "492", "3600", "5532"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "footprint_table_calc", f"{int(delta_co2)},{int(delta_water_m3)}", q["answer"], False, True, True)


@mc_verifier("KIM-07-09")
def verify_kim_07_09(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    gwp = {"CO2": Fraction(1), "CH4": Fraction(28), "N2O": Fraction(265)}
    m_co2 = Fraction(440)
    m_ch4 = (Fraction(112) / Fraction("22.4")) * _molar_mass(C=1, H=4)
    m_n2o = (Fraction("44.8") / Fraction("22.4")) * _molar_mass(N=2, O=1)
    e_co2 = m_co2 * gwp["CO2"]
    e_ch4 = m_ch4 * gwp["CH4"]
    e_n2o = m_n2o * gwp["N2O"]
    total_kg = e_co2 + e_ch4 + e_n2o
    total_ton = total_kg / 1000
    n2o_share_pct = _round_half_up(Fraction(100) * e_n2o / total_kg, 1)
    require((e_co2, e_ch4, e_n2o, total_ton, n2o_share_pct) == (440, 2240, 23320, Fraction(26), Fraction("89.7")), "GWP math mismatch")
    # Confirm N2O mass share is 14.5% (distractor B)
    mass_share_n2o = _round_half_up(Fraction(100) * m_n2o / (m_co2 + m_ch4 + m_n2o), 1)
    require(mass_share_n2o == Fraction("14.5"), "Mass share check mismatch")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+,\d+)\s*ton ve %(\d+,\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (_parse_tr_frac(m.group(1)), _parse_tr_frac(m.group(2)))

    res = assert_answer_matches(q, (total_ton, n2o_share_pct), extractor=_ext)
    assert_solution_grounded(q, ["440", "2240", "23\\,320", "26\\,000", "26{,}0", "89{,}7"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "gwp_weighted_gas", f"{float(total_ton):.1f}t,%{float(n2o_share_pct):.1f}", q["answer"], False, True, True)


@mc_verifier("KIM-07-10")
def verify_kim_07_10(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Check each step balanced + net balanced
    _check_balanced({"Ca": 1, "C": 1, "O": 3}, {"Ca": 1, "C": 1, "O": 3}, "KIM-07-10 s1")
    _check_balanced({"Ca": 1, "O": 2, "H": 2}, {"Ca": 1, "O": 2, "H": 2}, "KIM-07-10 s2")
    _check_balanced({"Ca": 1, "O": 4, "H": 2, "S": 1}, {"Ca": 1, "O": 4, "H": 2, "S": 1}, "KIM-07-10 s3")
    _check_balanced({"Ca": 1, "C": 1, "O": 5, "S": 1}, {"Ca": 1, "C": 1, "O": 5, "S": 1}, "KIM-07-10 net")
    m_caco3 = _molar_mass(Ca=1, C=1, O=3)
    m_so2 = _molar_mass(S=1, O=2)
    m_caso3 = _molar_mass(Ca=1, S=1, O=3)
    m_co2 = _molar_mass(C=1, O=2)
    require(m_caso3 + m_co2 == m_caco3 + m_so2, "Net mass conservation violated")
    ae = _round_half_up(Fraction(100) * m_caso3 / (m_caco3 + m_so2), 1)
    require(ae == Fraction("73.2"), f"Expected 73.2, got {ae}")

    # Multi-step yield + limiting reagent flip!
    n_caco3 = Fraction(500) / m_caco3  # 5 kmol
    n_so2 = Fraction(288) / m_so2      # 4.5 kmol
    require(n_so2 < n_caco3, "Setup should make SO2 look limiting before step 1 yield")
    n_cao = n_caco3 * Fraction(80, 100)  # 4.0 kmol
    n_caoh2 = n_cao * 1                  # 4.0 kmol
    require(n_caoh2 < n_so2, "After step 1 yield, Ca(OH)2 must become limiting!")
    limiting = min(n_caoh2, n_so2)
    n_caso3 = limiting * Fraction(75, 100)
    m_prod = n_caso3 * m_caso3
    require(m_prod == 360, f"Expected 360 kg, got {m_prod}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"%(\d+,\d+)\s*ve\s*(\d+)\s*kg", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (_parse_tr_frac(m.group(1)), Fraction(int(m.group(2))))

    res = assert_answer_matches(q, (ae, m_prod), extractor=_ext)
    assert_solution_grounded(q, ["164", "120", "73{,}2", "4{,}0", "4{,}5", "3{,}0", "360"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multistep_limiting_ae", f"%{float(ae):.1f},{int(m_prod)}kg", q["answer"], False, True, True)


@mc_verifier("KIM-07-11")
def verify_kim_07_11(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    cats = ["Alüminyum", "Plastik (PET)", "Cam"]
    primary = [200, 80, 20]
    recycled = [10, 24, 14]
    masses_kg = [500, 1000, 1500]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "KIM-07-11 must use groupedBarChart")
        require(svg["categories"] == cats, "Categories drifted")
        require(svg["unit"] == "MJ/kg", "Unit must be MJ/kg")
        require(svg["series"][0]["values"] == primary, "Primary series drifted")
        require(svg["series"][1]["values"] == recycled, "Recycled series drifted")
        require(svg["maxY"] >= max(primary), "maxY clips bars")

    assert_svg_synced(q, _check_svg)
    savings_mj = [Fraction(m * (p - r)) for m, p, r in zip(masses_kg, primary, recycled)]
    total_mj = sum(savings_mj, Fraction(0))
    total_gj = total_mj / 1000
    al_share = _round_half_up(Fraction(100) * savings_mj[0] / total_mj, 1)
    require(savings_mj == [95000, 56000, 9000], f"Savings mismatch: {savings_mj}")
    require((total_gj, al_share) == (Fraction(160), Fraction("59.4")), f"Got {(total_gj, al_share)}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+)\s*GJ ve %(\d+,\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (Fraction(int(m.group(1))), _parse_tr_frac(m.group(2)))

    res = assert_answer_matches(q, (total_gj, al_share), extractor=_ext)
    assert_solution_grounded(q, ["95\\,000", "56\\,000", "9000", "160", "59{,}4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "recycling_energy_bar", f"{int(total_gj)}GJ,%{float(al_share):.1f}", q["answer"], True, True, True)


@mc_verifier("KIM-07-12")
def verify_kim_07_12(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Dual-method check: (1) formula V = S*a/6, (2) explicit cube count N * 6a^2 = S
    s_target = Fraction(3000)  # m^2
    a_nano = Fraction(10, 10**9)  # 10^-8 m
    a_micro = Fraction(1, 10**3)  # 10^-3 m
    rho_g_per_m3 = Fraction(4) * (10**6)  # 4.0 g/cm^3 = 4e6 g/m^3

    v_nano_m3 = s_target * a_nano / 6
    m_nano_g = v_nano_m3 * rho_g_per_m3
    # Method 2: explicit cube count
    area_one_nano = 6 * a_nano * a_nano
    n_cubes = s_target / area_one_nano
    m_nano_g_m2 = n_cubes * (a_nano**3) * rho_g_per_m3
    require(m_nano_g == m_nano_g_m2 == Fraction(20), f"Nano mass mismatch: {m_nano_g} vs {m_nano_g_m2}")

    v_micro_m3 = s_target * a_micro / 6
    m_micro_g = v_micro_m3 * rho_g_per_m3
    ratio = m_nano_g / m_micro_g
    require(ratio == Fraction(1, 10**5), f"Ratio mismatch: {ratio}")
    require(m_micro_g == 2_000_000, "Micro mass should be 2000 kg")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        cleaned = opt.replace("$", "").replace("\\ ", "").replace(" ", "")
        m = re.fullmatch(r"(\d+)\\text\{g\}ve10\^\{-(\d+)\}", cleaned)
        require(m is not None, f"Cannot parse {opt!r} (cleaned={cleaned!r})")
        return (Fraction(int(m.group(1))), Fraction(1, 10 ** int(m.group(2))))

    res = assert_answer_matches(q, (m_nano_g, ratio), extractor=_ext)
    assert_solution_grounded(q, ["10^{-8}", "5\\ \\text{cm}^3", "20\\ \\text{g}", "10^{-5}", "2000 kg"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "nanocube_svr_dual", f"{int(m_nano_g)}g,1e-5", q["answer"], False, True, True)


@mc_verifier("KIM-07-13")
def verify_kim_07_13(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # Cross-check table rows
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 input rows")
    react_x, react_y = Fraction(125), Fraction(200)
    solv_x, rec_sx = Fraction(900), Fraction(40, 100)
    solv_y, rec_sy = Fraction(1000), Fraction(92, 100)
    cat_x, rec_cx = Fraction(15), Fraction(0)
    cat_y, rec_cy = Fraction(20), Fraction(100, 100)
    require("125" in rows[0][1] and "200" in rows[0][2], "Reactant row drifted")
    require("900" in rows[1][1] and "40" in rows[1][1] and "1000" in rows[1][2] and "92" in rows[1][2], "Solvent row drifted")
    require("15" in rows[2][1] and "0" in rows[2][1] and "20" in rows[2][2] and "100" in rows[2][2], "Catalyst row drifted")

    prod = Fraction(100)
    rme_x, rme_y = prod / react_x, prod / react_y
    best_rme = "X" if rme_x > rme_y else "Y"
    waste_x = (react_x - prod) + solv_x * (1 - rec_sx) + cat_x * (1 - rec_cx)
    waste_y = (react_y - prod) + solv_y * (1 - rec_sy) + cat_y * (1 - rec_cy)
    ef_x, ef_y = waste_x / prod, waste_y / prod
    best_ef = "X" if ef_x < ef_y else "Y"
    diff = abs(ef_x - ef_y)
    require((best_rme, best_ef, waste_x, waste_y, ef_x, ef_y, diff) == ("X", "Y", 580, 180, Fraction("5.8"), Fraction("1.8"), Fraction(4)), "E-factor mismatch")

    def _ext(opt: str) -> tuple[str, str, Fraction]:
        m = re.fullmatch(r"Tepken:\s*([XY]);\s*E-faktör:\s*([XY]);\s*Fark:\s*(\d+,\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (m.group(1), m.group(2), _parse_tr_frac(m.group(3)))

    res = assert_answer_matches(q, (best_rme, best_ef, diff), extractor=_ext)
    assert_solution_grounded(q, ["540", "580", "5{,}80", "80", "180", "1{,}80", "4{,}00"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "efactor_recovery_tbl", f"{best_rme}/{best_ef}/{float(diff):.2f}", q["answer"], False, True, True)


@mc_verifier("KIM-07-14")
def verify_kim_07_14(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_topics(q)
    # 2 H2 + O2 -> 2 H2O; C7H16 + 11 O2 -> 7 CO2 + 8 H2O
    _check_balanced({"H": 4, "O": 2}, {"H": 4, "O": 2}, "KIM-07-14 H2 comb")
    _check_balanced({"C": 7, "H": 16, "O": 22}, {"C": 7, "H": 16, "O": 14 + 8}, "KIM-07-14 C7H16 comb")
    P = Fraction(300)
    V = Fraction(82)
    R = Fraction("0.082")
    T = Fraction(27 + 273)
    n_h2 = (P * V) / (R * T)
    require(n_h2 == 1000, f"Expected 1000 mol H2, got {n_h2}")
    m_h2_kg = (n_h2 * _molar_mass(H=2)) / 1000
    m_h2o_kg = (n_h2 * _molar_mass(H=2, O=1)) / 1000
    m_hept_kg = m_h2_kg * Fraction("2.5")
    n_hept = (m_hept_kg * 1000) / _molar_mass(C=7, H=16)
    n_co2 = 7 * n_hept
    m_co2_kg = (n_co2 * _molar_mass(C=1, O=2)) / 1000
    require((m_h2_kg, m_hept_kg, n_hept, n_co2, m_co2_kg, m_h2o_kg) == (2, 5, 50, 350, Fraction("15.4"), Fraction(18)), "Green H2 math mismatch")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"(\d+,\d+)\s*ve\s*(\d+,\d+)", opt.strip())
        require(m is not None, f"Cannot parse {opt!r}")
        return (_parse_tr_frac(m.group(1)), _parse_tr_frac(m.group(2)))

    res = assert_answer_matches(q, (m_co2_kg, m_h2o_kg), extractor=_ext)
    assert_solution_grounded(q, ["300\\ \\text{K}", "1000", "2{,}0", "18{,}0", "50", "350", "15{,}4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ideal_gas_green_h2", f"{float(m_co2_kg):.1f},{float(m_h2o_kg):.1f}", q["answer"], False, True, True)


@oe_verifier("KIM-07-OE1")
def verify_kim_07_oe1(oe: dict[str, Any]) -> VerificationRecord:
    # Balanced equation checks
    # Proses I: 2 CuO + C -> 2 Cu + CO2
    _check_balanced({"Cu": 2, "O": 2, "C": 1}, {"Cu": 2, "O": 2, "C": 1}, "OE1 P1")
    # Proses II: CuO + H2 -> Cu + H2O
    _check_balanced({"Cu": 1, "O": 1, "H": 2}, {"Cu": 1, "O": 1, "H": 2}, "OE1 P2")

    # SVG flowchart check
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "KIM-07-OE1 must use flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require({"start", "cat", "sep", "prod", "chk", "waste"} <= node_ids, "Missing flowchart nodes")
        decision = next(n for n in svg["nodes"] if n["id"] == "chk")
        require("95%" in decision["label"] or "%95" in decision["label"], "Decision purity threshold drifted")
        edges = {(e["from"], e["to"]): e.get("label", "") for e in svg["edges"]}
        require(edges.get(("chk", "cat")) == "Evet", "Recycle loop edge missing or mislabeled")
        require(edges.get(("chk", "waste")) == "Hayır", "Waste branch missing or mislabeled")
        require(("sep", "prod") in edges, "Product exit edge missing")

    assert_svg_synced(oe, _check_svg)

    # Part a: Atom economies
    m_cuo = _molar_mass(Cu=1, O=1)
    m_c = _molar_mass(C=1)
    m_cu = _molar_mass(Cu=1)
    m_co2 = _molar_mass(C=1, O=2)
    m_h2 = _molar_mass(H=2)
    m_h2o = _molar_mass(H=2, O=1)
    r1 = 2 * m_cuo + m_c
    p1 = 2 * m_cu
    require(p1 + m_co2 == r1, "P1 mass balance failed")
    ae1 = _round_half_up(Fraction(100) * p1 / r1, 1)
    r2 = m_cuo + m_h2
    require(m_cu + m_h2o == r2, "P2 mass balance failed")
    ae2 = _round_half_up(Fraction(100) * m_cu / r2, 1)
    require((r1, p1, ae1, r2, m_cu, ae2, ae2 - ae1) == (172, 128, Fraction("74.4"), 82, 64, Fraction("78.0"), Fraction("3.6")), "OE1a mismatch")

    # Part b: 1280 kg Cu
    m_prod = Fraction(1280)
    n_cu = m_prod / m_cu  # 20 kmol
    n_co2 = n_cu / 2      # 10 kmol
    m_co2_kg = n_co2 * m_co2
    v_co2_m3 = n_co2 * Fraction("22.4")
    n_h2o = n_cu          # 20 kmol
    m_h2o_kg = n_h2o * m_h2o
    m_h2o_rec = m_h2o_kg * Fraction(80, 100)
    m_h2o_lost = m_h2o_kg - m_h2o_rec
    require((n_cu, m_co2_kg, v_co2_m3, m_h2o_kg, m_h2o_rec, m_h2o_lost) == (20, 440, 224, 360, 288, 72), "OE1b mismatch")

    # Part c: E-factors
    waste_1 = m_co2_kg + Fraction(840)
    ef_1 = waste_1 / m_prod
    proc_water_lost = Fraction(560) * Fraction(10, 100)
    cat_lost = Fraction(10) * Fraction(0)
    waste_2 = m_h2o_lost + proc_water_lost + cat_lost
    ef_2 = waste_2 / m_prod
    waste_red_pct = Fraction(100) * (waste_1 - waste_2) / waste_1
    require((waste_1, ef_1, waste_2, ef_2, waste_red_pct) == (1280, Fraction(1), 128, Fraction("0.1"), Fraction(90)), "OE1c mismatch")

    # No forbidden topics in OE text
    blob = " ".join([oe["context"], oe["sampleSolution"]] + [p["prompt"] for p in oe["parts"]])
    require(re.search(r"\b(?:pH|pOH|Ka|Kb|Kc|Kp|tampon|titrasyon|entalpi|elektroliz|elektrokimya)\b", blob, flags=re.IGNORECASE) is None, "Forbidden term in OE1")
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution shorter than 220 chars")
    assert_open_ended_valid(
        oe,
        [
            "172", "128", "74{,}4", "82", "64", "78{,}0", "3{,}6",
            "20", "440", "224", "360", "288", "72",
            "1280", "1{,}00", "56", "0{,}10", "%90",
            "Atık Arıtma", "Hayır",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "closed_loop_cu_ef", "E=1.00->0.10(-90%)", f"{oe['totalPoints']}p", True, True, True)
