"""Strict independent Python verifiers for Kimya Tema 04 (KIM-04).

Covers 100% of MC items (KIM-04-01 .. KIM-04-14) and ODSGM open-ended scenario
(KIM-04-OE1) with exact Fraction arithmetic, brute-force/dual-method cross-checks,
oxidation-number verification for redox vs precipitation, SVG spec synchronization,
and solution text token grounding.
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


def _parse_tr_frac(token: str) -> Fraction:
    s = token.replace("{,}", ".").replace(",", ".").replace("%", "").strip()
    m_frac = re.fullmatch(r"\\frac\{([+-]?\d+)\}\{([+-]?\d+)\}", s.replace(" ", ""))
    if m_frac:
        return Fraction(int(m_frac.group(1)), int(m_frac.group(2)))
    return Fraction(s)


def _extract_single_number(opt: str) -> Fraction:
    cleaned = re.sub(r"\\text\{\s*(?:g|L)\s*\}", "", opt)
    cleaned = (
        cleaned.replace("$", "")
        .replace("\\,", "")
        .replace("%", "")
        .strip()
    )
    m = re.fullmatch(r"([+-]?\d+(?:\{,\}\d+|,\d+|\.\d+)?)", cleaned)
    require(m is not None, f"Could not parse single number from {opt!r}")
    return _parse_tr_frac(m.group(1))


def _extract_pair_two_numbers(opt: str) -> tuple[Fraction, Fraction]:
    s = re.sub(r"\\text\{\s*(?:g|L)\s*\}", "", opt)
    s = s.replace("$", "").replace("%", "").replace("\\,", "").strip()
    parts = s.split(" ve ")
    require(len(parts) == 2, f"Expected '<val1> ve <val2>' in {opt!r}")
    return (_parse_tr_frac(parts[0]), _parse_tr_frac(parts[1]))


@mc_verifier("KIM-04-01")
def verify_kim_04_01(q: dict[str, Any]) -> VerificationRecord:
    # Balance a FeS2 + b O2 -> c Fe2O3 + d SO2 by brute-force minimal positive integers
    found = None
    for c in range(1, 20):
        a = 2 * c
        d = 2 * a
        if (3 * c + 2 * d) % 2 == 0:
            b = (3 * c + 2 * d) // 2
            if math.gcd(a, b, c, d) == 1:
                found = (a, b, c, d)
                break
    require(found is not None, "No integer balance found for FeS2 roasting")
    a, b, c, d = found
    # Atom-by-atom conservation check
    require(a == 2 * c, "Fe not balanced")
    require(2 * a == d, "S not balanced")
    require(2 * b == 3 * c + 2 * d, "O not balanced")
    require(found == (4, 11, 2, 8), f"Unexpected coeffs {found}")
    total_coeff = sum(found)
    res = assert_answer_matches(q, total_coeff, extractor=_extract_single_number)
    assert_solution_grounded(q, [4, 11, 2, 8, 22, 25])
    return VerificationRecord(q["id"], f"B{q['tier']}", "atom_balance_bruteforce", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-02")
def verify_kim_04_02(q: dict[str, Any]) -> VerificationRecord:
    v_ch4 = Fraction("11.2")
    molar_vol = Fraction("22.4")
    n_ch4 = v_ch4 / molar_vol
    require(n_ch4 == Fraction(1, 2), f"n_ch4 mismatch: {n_ch4}")
    total_atoms_nh3 = Fraction("1.6")
    n_nh3 = total_atoms_nh3 / 4  # 1 N + 3 H = 4 atoms per NH3
    require(n_nh3 == Fraction(2, 5), f"n_nh3 mismatch: {n_nh3}")
    h_from_ch4 = n_ch4 * 4
    h_from_nh3 = n_nh3 * 3
    total_h = h_from_ch4 + h_from_nh3
    require(total_h == Fraction(16, 5), f"total_h mismatch: {total_h}")
    # Check real misconception distractors are distinct
    wrong_direct = h_from_ch4 + total_atoms_nh3 * 3
    require(wrong_direct == Fraction("6.8"), "Distractor D check")
    res = assert_answer_matches(q, total_h, extractor=_extract_single_number)
    assert_solution_grounded(q, ["0{,}5", "0{,}4", "2{,}0", "1{,}2", "3{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mol_volume_atom_bridge", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-03")
def verify_kim_04_03(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = svg["polylines"]
        require(len(pls) == 2, "Expected 2 polylines (X and Y)")
        require(pls[0]["points"] == [[0, 36], [4, 9], [6, 9]], "X curve drift")
        require(pls[1]["points"] == [[0, 24], [4, 0], [6, 0]], "Y curve drift")

    assert_svg_synced(q, check_svg)
    m_x0, m_x_rem = Fraction(36), Fraction(9)
    m_y0, m_y_rem = Fraction(24), Fraction(0)
    dx = m_x0 - m_x_rem
    dy = m_y0 - m_y_rem
    require(dy == 24 and dx == 27, "Consumed mass mismatch")
    ratio_mass = dx / dy
    require(ratio_mass == Fraction(9, 8), "Fixed mass ratio mismatch")
    # Conservation of mass check
    m_prod = dx + dy
    require(m_x0 + m_y0 == m_x_rem + m_y_rem + m_prod, "Mass conservation violated")
    # Extra Y needed to react remaining 9 g X
    y_needed = m_x_rem / ratio_mass
    require(y_needed == Fraction(8), f"y_needed mismatch: {y_needed}")
    # Formula X2Y3 -> (2 * M_X) / (3 * M_Y) = dx / dy
    atomic_ratio = ratio_mass * Fraction(3, 2)
    require(atomic_ratio == Fraction(27, 16), f"atomic_ratio mismatch: {atomic_ratio}")
    res = assert_answer_matches(q, (y_needed, atomic_ratio), extractor=_extract_pair_two_numbers)
    assert_solution_grounded(q, ["27", "24", "9", "8", "\\frac{27}{16}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mass_time_fixed_ratio", res, q["answer"], True, True, True)


@mc_verifier("KIM-04-04")
def verify_kim_04_04(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 compounds in table")
    # Sync with table data
    data = [(Fraction(r[1]), Fraction(r[2])) for r in rows]
    require(data == [(Fraction(7), Fraction(11)), (Fraction(14), Fraction(38)), (Fraction(7), Fraction(23))], "Table drift")
    mx1, mt1 = data[0]
    mx2, mt2 = data[1]
    mx3, mt3 = data[2]
    my1, my2, my3 = mt1 - mx1, mt2 - mx2, mt3 - mx3
    require((my1, my2, my3) == (4, 24, 16), "Y masses mismatch")
    # I has formula X2Y -> 2*M_X / (1*M_Y) = mx1 / my1
    m_ratio = (mx1 / my1) * Fraction(1, 2)
    require(m_ratio == Fraction(7, 8), "Atomic mass ratio mismatch")
    # II formula from mol ratio
    n_ratio_2 = (mx2 / m_ratio) / my2
    require(n_ratio_2 == Fraction(2, 3), f"Compound II ratio mismatch: {n_ratio_2}")
    # Equal X mass (7 g) comparison between II and III
    y2_per_7x = my2 * Fraction(7) / mx2
    y3_per_7x = my3 * Fraction(7) / mx3
    mult_ratio = y2_per_7x / y3_per_7x
    require(mult_ratio == Fraction(3, 4), f"Multiple proportion mismatch: {mult_ratio}")

    def extract_formula_and_ratio(opt: str) -> tuple[str, Fraction]:
        parts = opt.split(" ve ")
        require(len(parts) == 2, f"Bad option format: {opt!r}")
        formula = parts[0].replace("$", "").replace("\\text{", "").replace("}", "").replace("_", "").strip()
        return (formula, _parse_tr_frac(parts[1].replace("$", "")))

    res = assert_answer_matches(q, ("X2Y3", mult_ratio), extractor=extract_formula_and_ratio)
    assert_solution_grounded(q, ["24", "16", "12", "\\frac{7}{8}", "\\frac{3}{4}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "law_of_multiple_proportions", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-05")
def verify_kim_04_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Programmatically check oxidation state changes for each reaction I..IV
    ox_changes = {
        "I": {"Pb": (2, 2), "N": (5, 5), "O": (-2, -2), "K": (1, 1), "I": (-1, -1)},
        "II": {"Fe": (3, 0), "O": (-2, -2), "C": (2, 4)},
        "III": {"N": (-3, -3), "H": (1, 1), "Cl": (-1, -1)},
        "IV": {"Ag": (1, 1), "N": (5, 5), "O": (-2, -2), "Na": (1, 1), "Cl": (-1, -1)},
    }
    is_redox = {rxn: any(a != b for a, b in st.values()) for rxn, st in ox_changes.items()}
    require(is_redox == {"I": False, "II": True, "III": False, "IV": False}, f"Redox map mismatch: {is_redox}")
    # Check reducing/oxidizing agent in II
    c_delta = ox_changes["II"]["C"][1] - ox_changes["II"]["C"][0]
    require(c_delta == 2, "CO is oxidized (reducing agent)")
    # Check precipitation & water formation flags
    forms_precipitate = {"I": True, "II": False, "III": False, "IV": True}
    forms_water = {"I": False, "II": False, "III": False, "IV": False}
    # Evaluate each choice A..E directly against chemical facts
    evals = {
        "A": is_redox["I"] and is_redox["IV"],
        "B": forms_water["III"],
        "C": ("PbI_2" in q["options"]["C"]),  # spectator ions K+, NO3- cannot be net ionic
        "D": (c_delta < 0),  # CO would have to be reduced to be oxidizing agent
        "E": (
            is_redox["II"]
            and forms_precipitate["I"]
            and forms_precipitate["IV"]
            and "\\text{Ag}^+" in q["options"]["E"]
            and "\\text{Cl}^-" in q["options"]["E"]
            and "\\text{AgCl}(k)" in q["options"]["E"]
        ),
    }
    true_keys = [k for k, v in evals.items() if v]
    require(true_keys == [q["answer"]], f"Expected unique match [{q['answer']}], got {true_keys}")
    assert_solution_grounded(q, ["+3", "+2", "+4", "seyirci", "nötralleşme", "\\text{AgCl}(k)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ox_state_reaction_classifier", "E", q["answer"], False, True, True)


@mc_verifier("KIM-04-06")
def verify_kim_04_06(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        require(svg["categories"] == ["A(g)", "B(g)", "C(g)", "D(g)"], "Categories drift")
        require(svg["series"][0]["values"] == [6, 12, 2, 0], "Initial bar values drift")
        require(svg["series"][1]["values"] == [3, 3, 8, 3], "Final bar values drift")

    assert_svg_synced(q, check_svg)
    init = [Fraction(x) for x in q["svgSpec"]["series"][0]["values"]]
    fin = [Fraction(x) for x in q["svgSpec"]["series"][1]["values"]]
    deltas = [f - i for i, f in zip(init, fin)]
    require(deltas == [-3, -9, 6, 3], f"Unexpected deltas: {deltas}")
    g = math.gcd(*(int(abs(d)) for d in deltas))
    coeffs = [int(d) // g for d in deltas]
    require(coeffs == [-1, -3, 2, 1], f"Unexpected stoichiometric coeffs: {coeffs}")
    # Limiting reagent extents
    ext_a = init[0] / (-coeffs[0])
    ext_b = init[1] / (-coeffs[1])
    require(ext_b < ext_a, "B must be limiting")
    ext_max = min(ext_a, ext_b)
    require(ext_max == 4, f"ext_max mismatch: {ext_max}")
    ext_actual = Fraction(g)
    yield_pct = (ext_actual / ext_max) * 100
    require(yield_pct == 75, f"yield_pct mismatch: {yield_pct}")
    # Dual check total gas moles at 100% yield
    tot_final_100 = sum(init[i] + coeffs[i] * ext_max for i in range(4))
    tot_final_alt = sum(init) + sum(coeffs) * ext_max
    require(tot_final_100 == tot_final_alt == 16, f"Total mols mismatch: {tot_final_100} vs {tot_final_alt}")
    res = assert_answer_matches(q, (yield_pct, tot_final_100), extractor=_extract_pair_two_numbers)
    assert_solution_grounded(q, ["75", "16", "20", "10", "-9"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_chart_yield_cross_check", res, q["answer"], True, True, True)


@mc_verifier("KIM-04-07")
def verify_kim_04_07(q: dict[str, Any]) -> VerificationRecord:
    ma_ca, ma_c, ma_o = Fraction(40), Fraction(12), Fraction(16)
    ma_caco3 = ma_ca + ma_c + 3 * ma_o
    ma_cao = ma_ca + ma_o
    ma_co2 = ma_c + 2 * ma_o
    require(ma_caco3 == ma_cao + ma_co2 == 100, "Molar mass conservation")
    atom_econ = (ma_cao / ma_caco3) * 100
    require(atom_econ == 56, f"atom_econ mismatch: {atom_econ}")
    m_ore = Fraction(500)
    purity = Fraction(80, 100)
    yld = Fraction(75, 100)
    m_pure = m_ore * purity
    m_impure = m_ore - m_pure
    n_caco3 = m_pure / ma_caco3
    n_reacted = n_caco3 * yld
    m_cao = n_reacted * ma_cao
    m_co2 = n_reacted * ma_co2
    m_caco3_rem = (n_caco3 - n_reacted) * ma_caco3
    # Dual-method check for remaining solid mass
    m_solid_sum = m_cao + m_caco3_rem + m_impure
    m_solid_diff = m_ore - m_co2
    require(m_solid_sum == m_solid_diff == 368, f"Remaining solid mismatch: {m_solid_sum} vs {m_solid_diff}")
    res = assert_answer_matches(q, (atom_econ, m_solid_sum), extractor=_extract_pair_two_numbers)
    assert_solution_grounded(q, ["56", "400", "168", "132", "368"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "atom_economy_purity_solid_mass", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-08")
def verify_kim_04_08(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "Expected flowchart")
        labels = {n["id"]: n["label"] for n in svg["nodes"]}
        require("n2 >= 3·n1 ?" in labels["d1"], f"Decision drift: {labels['d1']!r}")
        require("nt = 2·n1" in labels["pL"], "Left branch drift")
        require("nt = (2·n2) / 3" in labels["pR"], "Right branch drift")
        require("ns = n1 + n2 - ng" in labels["p2"], "Output formula drift")

    assert_svg_synced(q, check_svg)
    m_n2, m_h2, v = Fraction(56), Fraction(9), Fraction(80, 100)
    n1 = m_n2 / 28
    n2 = m_h2 / 2
    if n2 >= 3 * n1:
        nt = 2 * n1
        branch = "Evet"
    else:
        nt = (2 * n2) / 3
        branch = "Hayır"
    require(branch == "Hayır" and nt == 3, f"Branch/nt mismatch: {branch}, {nt}")
    ng = nt * v
    ns_algo = n1 + n2 - ng
    # Species-by-species conservation cross-check
    xi = ng / 2
    n_n2_fin = n1 - xi
    n_h2_fin = n2 - 3 * xi
    n_nh3_fin = 2 * xi
    require(n_n2_fin == Fraction(4, 5) and n_h2_fin == Fraction(9, 10) and n_nh3_fin == Fraction(12, 5), "Species mismatch")
    require(n_n2_fin + n_h2_fin + n_nh3_fin == ns_algo == Fraction(41, 10), "Total mol cross-check failed")
    res = assert_answer_matches(q, ns_algo, extractor=_extract_single_number)
    assert_solution_grounded(q, ["4{,}5", "6{,}0", "2{,}40", "4{,}10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_trace_species_check", res, q["answer"], True, True, True)


@mc_verifier("KIM-04-09")
def verify_kim_04_09(q: dict[str, Any]) -> VerificationRecord:
    n_tot = Fraction(1, 2)
    n_o2_init = Fraction(22, 10)
    n_dry_nk = Fraction("33.6") / Fraction("22.4")
    require(n_dry_nk == Fraction(3, 2), "Dry gas mol mismatch")
    # Solve x + y = 0.5 and (x + 3y) + (2.2 - 2x - 5y) = 1.5 -> x + 2y = 0.7
    y = (n_o2_init - n_dry_nk) - n_tot
    x = n_tot - y
    require(x == Fraction(3, 10) and y == Fraction(1, 5), f"Solution mismatch: x={x}, y={y}")
    # Cross-check O2 excess and H2O condensed
    o2_used = 2 * x + 5 * y
    o2_excess = n_o2_init - o2_used
    require(o2_excess > 0 and o2_excess == Fraction(3, 5), f"O2 excess failed: {o2_excess}")
    co2_made = x + 3 * y
    require(co2_made + o2_excess == n_dry_nk, "Dry gas conservation failed")
    m_mix = x * 16 + y * 44
    require(m_mix == Fraction("13.6"), f"m_mix mismatch: {m_mix}")
    res = assert_answer_matches(q, m_mix, extractor=_extract_single_number)
    assert_solution_grounded(q, ["1{,}5", "0{,}7", "0{,}3", "0{,}2", "1{,}6", "13{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hydrocarbon_mixture_system", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-10")
def verify_kim_04_10(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 sequential steps")
    y1, y2, y3 = [Fraction(int(r[2].replace("%", "")), 100) for r in rows]
    require((y1, y2, y3) == (Fraction(4, 5), Fraction(3, 4), Fraction(1, 2)), "Table yield drift")
    ma_h2so4 = Fraction(2 * 1 + 32 + 4 * 16)
    require(ma_h2so4 == 98, "Molar mass H2SO4 mismatch")
    n_h2so4 = Fraction(147) / ma_h2so4
    n_so3 = n_h2so4 / y3
    n_so2 = n_so3 / y2
    n_s = n_so2 / y1
    # Dual check via combined yield
    y_total = y1 * y2 * y3
    require(y_total == Fraction(3, 10) and n_h2so4 / y_total == n_s == 5, "Sequential yield mismatch")
    m_pure_s = n_s * 32
    purity = Fraction(64, 100)
    m_ore = m_pure_s / purity
    require(m_ore == 250, f"m_ore mismatch: {m_ore}")
    # Forward verification
    require(m_ore * purity / 32 * y1 * y2 * y3 * ma_h2so4 == 147, "Forward check failed")
    res = assert_answer_matches(q, m_ore, extractor=_extract_single_number)
    assert_solution_grounded(q, ["98", "1{,}5", "3{,}0", "4{,}0", "5{,}0", "160", "250"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sequential_yield_purity", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-11")
def verify_kim_04_11(q: dict[str, Any]) -> VerificationRecord:
    m_total_alloy = Fraction(30)
    m_sample = m_total_alloy / 2
    n_h2_naoh = Fraction("6.72") / Fraction("22.4")
    n_h2_hcl = Fraction("12.32") / Fraction("22.4")
    require(n_h2_naoh == Fraction(3, 10) and n_h2_hcl == Fraction(11, 20), "H2 moles mismatch")
    # 2 Al -> 3 H2 (both NaOH and HCl)
    n_al = n_h2_naoh * Fraction(2, 3)
    m_al = n_al * 27
    # Remaining H2 in HCl comes from Mg (1 Mg -> 1 H2)
    n_mg = n_h2_hcl - n_h2_naoh
    m_mg = n_mg * 24
    m_cu = m_sample - (m_al + m_mg)
    require(m_cu > 0, "Negative Cu mass")
    pct_cu = (m_cu / m_sample) * 100
    # Cross-check whole 30 g alloy
    pct_cu_full = ((2 * m_cu) / m_total_alloy) * 100
    require(pct_cu == pct_cu_full == 24, f"pct_cu mismatch: {pct_cu}")
    res = assert_answer_matches(q, pct_cu, extractor=_extract_single_number)
    assert_solution_grounded(q, ["0{,}30", "0{,}20", "5{,}4", "0{,}55", "0{,}25", "6{,}0", "3{,}6", "24"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "alloy_parallel_reactions", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-12")
def verify_kim_04_12(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 2, "Expected 2 experiments")
    require("0,20 mol" in rows[0][1] and "6,72 L" in rows[0][3], "Row 1 drift")
    require("14,0 g" in rows[1][1] and "%80" in rows[1][2] and "18,8 g" in rows[1][3], "Row 2 drift")
    n_x1 = Fraction("0.20")
    n_h2 = Fraction("6.72") / Fraction("22.4")
    # X + n HCl -> XCl_n + (n/2) H2
    valence = 2 * (n_h2 / n_x1)
    require(valence == 3, f"Valence mismatch: {valence}")
    # Oxide formula X2O_valence -> X2O3 (2 X per 3 O)
    m_x_init = Fraction("14.0")
    m_solid_fin = Fraction("18.8")
    yld = Fraction(80, 100)
    m_o_bound = m_solid_fin - m_x_init
    n_o_bound = m_o_bound / 16
    n_x_reacted = n_o_bound * Fraction(2, int(valence))
    m_x_reacted = m_x_init * yld
    ma_x = m_x_reacted / n_x_reacted
    require(ma_x == 56, f"ma_x mismatch: {ma_x}")
    # Forward check final solid mass: oxide formed + unreacted X
    n_oxide = n_x_reacted / 2
    m_oxide = n_oxide * (2 * ma_x + valence * 16)
    m_x_rem = m_x_init * (1 - yld)
    require(m_oxide + m_x_rem == m_solid_fin, "Solid mass forward check failed")
    res = assert_answer_matches(q, ma_x, extractor=_extract_single_number)
    assert_solution_grounded(q, ["0{,}30", "4{,}8", "0{,}20", "11{,}2", "56"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "gravimetric_valence_molar_mass", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-13")
def verify_kim_04_13(q: dict[str, Any]) -> VerificationRecord:
    # Exp 1: equal mass m each -> 51 g X2Y3 + 3 g excess
    m_prod = Fraction(51)
    m_excess = Fraction(3)
    m_each = (m_prod + m_excess) / 2
    require(m_each == 27, "Equal mass m mismatch")
    # Two candidate mass ratios for X2Y3
    candidates = {
        "case1_X_lim": (m_each, m_prod - m_each),
        "case2_Y_lim": (m_prod - m_each, m_each),
    }
    valid_atomic_ratios = []
    target_exp2 = Fraction(17, 4)
    for name, (mx, my) in candidates.items():
        # Formula X2Y3: 2 M_X / (3 M_Y) = mx / my
        r_at = (mx / my) * Fraction(3, 2)
        # Exp 2: equal mol (3 X, 3 Y) -> Y limits, 1 mol X2Y3 made, 1 mol X left
        ratio_exp2 = (2 * r_at + 3) / r_at
        if ratio_exp2 == target_exp2:
            valid_atomic_ratios.append((name, r_at))
        else:
            require(ratio_exp2 == Fraction(34, 9), f"Unexpected failed case ratio {ratio_exp2}")
    require(len(valid_atomic_ratios) == 1 and valid_atomic_ratios[0][0] == "case2_Y_lim", f"Non-unique case: {valid_atomic_ratios}")
    r_at = valid_atomic_ratios[0][1]
    require(r_at == Fraction(4, 3), f"Atomic ratio mismatch: {r_at}")
    # Target compound XY2 -> % mass of Y
    pct_y_xy2 = (2 / (r_at + 2)) * 100
    require(pct_y_xy2 == 60, f"pct_y_xy2 mismatch: {pct_y_xy2}")
    res = assert_answer_matches(q, pct_y_xy2, extractor=_extract_single_number)
    assert_solution_grounded(q, ["27", "24", "\\frac{27}{16}", "\\frac{34}{9}", "\\frac{4}{3}", "60"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_case_limiting_deduction", res, q["answer"], False, True, True)


@mc_verifier("KIM-04-14")
def verify_kim_04_14(q: dict[str, Any]) -> VerificationRecord:
    n_init = Fraction(2)
    p_drop_frac = Fraction(30, 100)
    n_after_t1 = n_init * (1 - p_drop_frac)
    delta_n = n_init - n_after_t1
    require(n_after_t1 == Fraction("1.4") and delta_n == Fraction("0.6"), "Gas mole drop mismatch")
    # 2CO + O2 -> 2CO2 (dn=-1 per O2); 2H2 + O2 -> 2H2O(g) (dn=-1 per O2)
    n_o2_used = delta_n
    n_fuel_used = 2 * n_o2_used
    n_dry_after_cool = Fraction("0.6")
    n_h2o_condensed = n_after_t1 - n_dry_after_cool
    n_h2_used = n_h2o_condensed
    n_co_used = n_fuel_used - n_h2_used
    n_leftover_after_koh = Fraction("0.2")
    # Check CO2 absorbed matches n_co_used
    require(n_dry_after_cool - n_leftover_after_koh == n_co_used == Fraction("0.4"), "CO2 balance failed")
    # Leftover gas burns to give ONLY CO2 -> leftover is CO
    n_co_init = n_co_used + n_leftover_after_koh
    n_h2_init = n_h2_used
    n_o2_init = n_o2_used
    require(n_co_init + n_h2_init + n_o2_init == n_init, "Total initial moles mismatch")
    # Check mass conservation before & after combustion (CO2 + H2O + excess CO)
    m_init = n_co_init * 28 + n_h2_init * 2 + n_o2_init * 32
    m_fin = n_co_used * 44 + n_h2o_condensed * 18 + n_leftover_after_koh * 28
    require(m_init == m_fin == Fraction("37.6"), f"Mass conservation failed: {m_init} vs {m_fin}")
    res = assert_answer_matches(q, m_init, extractor=_extract_single_number)
    assert_solution_grounded(q, ["1{,}4", "0{,}6", "0{,}8", "0{,}4", "16{,}8", "19{,}2", "37{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multistage_combustion_gas_analysis", res, q["answer"], False, True, True)


@oe_verifier("KIM-04-OE1")
def verify_kim_04_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["polylines"][0]["points"] == [[0, 0], [1, 1.6], [2, 3.1]], "N2 curve drift")
        require(svg["polylines"][1]["points"] == [[0, 0], [1, 0], [2, 1]], "Na curve drift")

    assert_svg_synced(oe, check_svg)
    ma_na, ma_n, ma_k, ma_o = Fraction(23), Fraction(14), Fraction(39), Fraction(16)
    ma_nan3 = ma_na + 3 * ma_n
    ma_kno3 = ma_k + ma_n + 3 * ma_o
    ma_k2o = 2 * ma_k + ma_o
    ma_na2o = 2 * ma_na + ma_o
    ma_n2 = 2 * ma_n
    # Part a: net balanced reaction 10 NaN3 + 2 KNO3 -> K2O + 5 Na2O + 16 N2
    m_reactants = 10 * ma_nan3 + 2 * ma_kno3
    m_products = ma_k2o + 5 * ma_na2o + 16 * ma_n2
    require(m_reactants == m_products == 852, f"Mass conservation failed: {m_reactants} vs {m_products}")
    # Part b: breakpoint at n(NaN3) = 1.0 mol -> n(KNO3) = 0.20 mol = 20.2 g
    n_kno3_init = Fraction(1) * Fraction(2, 10)
    m_kno3_init = n_kno3_init * ma_kno3
    require(m_kno3_init == Fraction("20.2"), "KNO3 mass mismatch")
    n_n2_at_1_5 = Fraction("1.6") + Fraction("0.5") * Fraction("1.5")
    v_n2_at_1_5 = n_n2_at_1_5 * Fraction("22.4")
    m_na_free = Fraction("0.5") * ma_na
    require(n_n2_at_1_5 == Fraction("2.35") and v_n2_at_1_5 == Fraction("52.64") and m_na_free == Fraction("11.5"), "Part b mismatch")
    # Part c: 162.5 g, 80% pure, 75% yield
    m_pure_nan3 = Fraction("162.5") * Fraction(80, 100)
    n_pure_nan3 = m_pure_nan3 / ma_nan3
    n_reacted_nan3 = n_pure_nan3 * Fraction(75, 100)
    n_n2_c = n_reacted_nan3 * Fraction(16, 10)
    v_n2_c = n_n2_c * Fraction("22.4")
    n_kno3_c = n_reacted_nan3 * Fraction(2, 10)
    m_kno3_c = n_kno3_c * ma_kno3
    require(m_pure_nan3 == 130 and n_pure_nan3 == 2 and n_reacted_nan3 == Fraction("1.5"), "Part c NaN3 mismatch")
    require(n_n2_c == Fraction("2.4") and v_n2_c == Fraction("53.76") and m_kno3_c == Fraction("30.3"), "Part c output mismatch")
    # Part d: Atom economy of N2
    ae = (16 * ma_n2 / m_reactants) * 100
    require(ae == Fraction(11200, 213), f"AE mismatch: {ae}")
    require(abs(float(ae) - 52.58) < 0.01, "AE rounding mismatch")
    assert_open_ended_valid(
        oe,
        ["852", "0{,}20", "20{,}2", "2{,}35", "52{,}64", "11{,}5", "130", "2{,}4", "53{,}76", "30{,}3", "448", "52{,}58"],
    )
    return VerificationRecord(oe["id"], "OE", "airbag_multistep_stoichiometry", "12p/852g/52.58%", "12p", True, True, True)
