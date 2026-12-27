"""Strict independent Python verifiers for Kimya Tema 06 (KIM-06).

Theme: Çeşitlilik II: Çözeltiler, Molarite, Koligatif Özellikler ve Temel Asit-Baz
Covers 100% of MC items (KIM-06-01 .. KIM-06-14) and ODSGM Open-Ended scenario (KIM-06-OE1).

Every verifier computes answers independently using exact Fraction arithmetic, chemical
classification models, charge-balance checks, dual-method cross-checks, SVG spec sync
assertions, and solution text grounding. Zero bare asserts; uses require() only.
"""

from __future__ import annotations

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
    s = (
        token.replace("{,}", ".")
        .replace(",", ".")
        .replace("%", "")
        .replace("\\,", "")
        .strip()
    )
    m_frac = re.fullmatch(r"\\frac\{([+-]?\d+)\}\{([+-]?\d+)\}", s.replace(" ", ""))
    if m_frac:
        return Fraction(int(m_frac.group(1)), int(m_frac.group(2)))
    m_sci = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\s*(?:\\cdot|\*|x|×)\s*10\^\{?([+-]?\d+)\}?", s)
    if m_sci:
        base = Fraction(m_sci.group(1))
        exp = int(m_sci.group(2))
        if exp >= 0:
            return base * (10**exp)
        return base / (10 ** (-exp))
    return Fraction(s)


def _extract_single_number(opt: str) -> Fraction:
    cleaned = re.sub(r"\\text\{\s*(?:g/mol|g/mL|mol/L|ppm|mL|g|L)\s*\}", "", opt)
    cleaned = re.sub(r"\s*(?:g/mol|g/mL|mol/L|ppm|mL|g|L)\s*$", "", cleaned)
    cleaned = cleaned.replace("$", "").replace("\\,", "").replace("°C", "").strip()
    m = re.fullmatch(r"([+-]?\d+(?:\{,\}\d+|,\d+|\.\d+)?)", cleaned)
    require(m is not None, f"Could not parse single number from {opt!r}")
    return _parse_tr_frac(m.group(1))


def _extract_pair_numbers(opt: str, unit_pattern: str = "") -> tuple[Fraction, Fraction]:
    s = opt.replace("$", "").replace("\\,", "")
    s = re.sub(r"\\text\{([^}]*)\}", lambda m: " " + m.group(1) + " ", s)
    if unit_pattern:
        s = re.sub(unit_pattern, "", s)
    s = re.sub(r"\^\{?\\circ\}?\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    parts = s.split(" ve ")
    require(len(parts) == 2, f"Expected '<v1> ve <v2>' in {opt!r}, got {s!r}")
    return (_parse_tr_frac(parts[0]), _parse_tr_frac(parts[1]))


def _roman_subset(text: str) -> frozenset[str]:
    cleaned = text.replace("$", "").replace("Yalnız", "").replace("ve", ",").strip()
    tokens = [t.strip() for t in cleaned.split(",") if t.strip()]
    valid = {"I", "II", "III", "IV", "V"}
    require(all(t in valid for t in tokens) and len(tokens) >= 1, f"Bad roman subset: {text!r}")
    return frozenset(tokens)


def _check_charge_balance(cations: dict[str, tuple[int, Fraction]], anions: dict[str, tuple[int, Fraction]], ctx: str) -> None:
    pos = sum(charge * conc for charge, conc in cations.values())
    neg = sum(charge * conc for charge, conc in anions.values())
    require(pos == neg, f"{ctx}: electroneutrality violated! pos={pos}, neg={neg}")


@mc_verifier("KIM-06-01")
def verify_kim_06_01(q: dict[str, Any]) -> VerificationRecord:
    # Classify 5 substances on (soluble_in_water, ionizes_in_water)
    substances = {
        "I": ("C2H5OH", True, False),   # polar, H-bond, molecular
        "II": ("CH3COOH", True, True),  # weak acid, ionizes partially
        "III": ("C6H12O6", True, False), # polar multi-OH, molecular
        "IV": ("I2", False, False),     # apolar, insoluble in water
        "V": ("CaCl2", True, True),     # ionic, fully dissociates
    }
    target = frozenset(k for k, (_, sol, ion) in substances.items() if sol and not ion)
    require(target == frozenset({"I", "III"}), f"Unexpected target set {target}")
    assert_unique_options(q)
    table_rows = q.get("table", {}).get("rows", [])
    require(len(table_rows) == 5, "Expected 5 substance rows in KIM-06-01 table")
    for row, (label, formula_prefix) in zip(
        table_rows,
        [("I", "C₂H₅OH"), ("II", "CH₃COOH"), ("III", "C₆H₁₂O₆"), ("IV", "I₂"), ("V", "CaCl₂")],
    ):
        require(row[0] == label and row[1].startswith(formula_prefix), f"Table drift at {row!r}")

    matches = [k for k in ("A", "B", "C", "D", "E") if _roman_subset(q["options"][k]) == target]
    require(matches == [q["answer"]], f"KIM-06-01 expected [{q['answer']}], got {matches}")
    assert_solution_grounded(q, ["hidrojen bağı", "CH}_3\\text{COOH", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "solubility_electrolyte_class", str(sorted(target)), q["answer"], False, True, True)


@mc_verifier("KIM-06-02")
def verify_kim_06_02(q: dict[str, Any]) -> VerificationRecord:
    pct = Fraction(365, 10)
    density = Fraction(12, 10)
    ma_hcl = Fraction(365, 10)
    v1_l = Fraction(100, 1000)
    v2_l = Fraction(2, 1)

    # Method 1: M = 10 * d * %C / MA
    m1_formula = (10 * density * pct) / ma_hcl
    # Method 2: 1 L solution mass cross-check
    mass_1l = 1000 * density
    solute_1l = mass_1l * (pct / 100)
    m1_direct = solute_1l / ma_hcl
    require(m1_formula == m1_direct == Fraction(12, 1), f"Stok molarity mismatch: {m1_formula} vs {m1_direct}")

    m2 = (m1_formula * v1_l) / v2_l
    require(m2 == Fraction(3, 5), f"Unexpected M2={m2}")
    res = assert_answer_matches(q, m2, extractor=_extract_single_number)
    assert_solution_grounded(q, [12, 1200, 438, "0{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "molarity_dilution_dual", res, q["answer"], False, True, True)


@mc_verifier("KIM-06-03")
def verify_kim_06_03(q: dict[str, Any]) -> VerificationRecord:
    va, ppa = Fraction(5, 1), Fraction(152, 100)
    vb, ppb = Fraction(15, 1), Fraction(76, 100)
    ma_f = Fraction(19, 1)

    # Verify table sync
    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 2, "Expected 2 sample rows")
    require(_parse_tr_frac(rows[0][1]) == va and _parse_tr_frac(rows[0][2]) == ppa, f"Row A drift: {rows[0]}")
    require(_parse_tr_frac(rows[1][1]) == vb and _parse_tr_frac(rows[1][2]) == ppb, f"Row B drift: {rows[1]}")

    mg_total = va * ppa + vb * ppb
    v_total = va + vb
    ppm_final = mg_total / v_total
    n_f = (mg_total / 1000) / ma_f
    m_final = n_f / v_total

    require(mg_total == Fraction(19, 1), f"mg_total={mg_total}")
    require(ppm_final == Fraction(95, 100), f"ppm_final={ppm_final}")
    require(m_final == Fraction(5, 100000), f"m_final={m_final}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        return _extract_pair_numbers(opt, unit_pattern=r"\b(?:ppm|mol/L)\b")

    res = assert_answer_matches(q, (ppm_final, m_final), extractor=_ext)
    assert_solution_grounded(q, ["7{,}6", "11{,}4", "19{,}0", "0{,}95", "10^{-5}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ppm_molarity_weighted_mix", res, q["answer"], False, True, True)


@mc_verifier("KIM-06-04")
def verify_kim_06_04(q: dict[str, Any]) -> VerificationRecord:
    v_etoh = Fraction(2875, 10)  # mL
    d_etoh = Fraction(8, 10)     # g/mL
    ma_etoh = Fraction(46, 1)
    v_water = Fraction(2325, 10) # mL
    d_water = Fraction(1, 1)
    v_final_ml = Fraction(500, 1)

    m_etoh = v_etoh * d_etoh
    n_etoh = m_etoh / ma_etoh
    molarity = n_etoh / (v_final_ml / 1000)
    m_water = v_water * d_water
    m_total = m_etoh + m_water
    d_final = m_total / v_final_ml
    vol_pct_real = (v_etoh / v_final_ml) * 100
    vol_pct_naive = (v_etoh / (v_etoh + v_water)) * 100

    stmt_1 = molarity == Fraction(10, 1)
    stmt_2 = d_final == Fraction(925, 1000)
    stmt_3 = abs(float(vol_pct_real) - 55.3) < 0.2
    require(stmt_1 and stmt_2 and not stmt_3, f"Statements mismatch: M={molarity}, d={d_final}, %V={vol_pct_real}")
    require(abs(float(vol_pct_naive) - 55.3) < 0.05, f"Trap value check failed: naive={float(vol_pct_naive)}")

    target = frozenset({"I", "II"})
    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if _roman_subset(q["options"][k]) == target]
    require(matches == [q["answer"]], f"KIM-06-04 expected [{q['answer']}], got {matches}")
    assert_solution_grounded(q, ["230{,}0", "10{,}0", "462{,}5", "0{,}925", "57{,}5", "520"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vol_contraction_density_pct", "I ve II", q["answer"], False, True, True)


@mc_verifier("KIM-06-05")
def verify_kim_06_05(q: dict[str, Any]) -> VerificationRecord:
    # Sync SVG solubility curves
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = svg.get("polylines", [])
        require(len(pls) == 2, "Expected 2 solubility curves")
        x_pts = {tuple(p) for p in pls[0]["points"]}
        y_pts = {tuple(p) for p in pls[1]["points"]}
        require((20, 25) in x_pts and (60, 80) in x_pts, f"X curve drifted: {x_pts}")
        require((20, 50) in y_pts and (60, 20) in y_pts, f"Y curve drifted: {y_pts}")
        require(pls[0]["label"] == "X" and pls[1]["label"] == "Y", "Curve labels drifted")

    assert_svg_synced(q, _check_svg)

    pls = q["svgSpec"]["polylines"]
    x_map = dict(pls[0]["points"])
    y_map = dict(pls[1]["points"])
    s_x_60 = Fraction(x_map[60])
    s_x_20 = Fraction(x_map[20])
    s_y_20 = Fraction(y_map[20])
    s_y_60 = Fraction(y_map[60])

    # X: 450 g saturated at 60 C -> cool to 20 C
    m_sol_x = Fraction(450, 1)
    factor_x = m_sol_x / (100 + s_x_60)
    water_x = factor_x * 100
    ppt_x = factor_x * (s_x_60 - s_x_20)
    require(water_x == Fraction(250, 1) and ppt_x == Fraction(275, 2), f"X ppt={ppt_x}")

    # Y: 300 g saturated at 20 C -> heat to 60 C
    m_sol_y = Fraction(300, 1)
    factor_y = m_sol_y / (100 + s_y_20)
    water_y = factor_y * 100
    ppt_y = factor_y * (s_y_20 - s_y_60)
    require(water_y == Fraction(200, 1) and ppt_y == Fraction(60, 1), f"Y ppt={ppt_y}")

    total_ppt = ppt_x + ppt_y
    require(total_ppt == Fraction(395, 2), f"total_ppt={total_ppt}")
    res = assert_answer_matches(q, total_ppt, extractor=_extract_single_number)
    assert_solution_grounded(q, [180, 250, "62{,}5", "137{,}5", 150, 200, 60, "197{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "solubility_curve_ppt", res, q["answer"], True, True, True)


@mc_verifier("KIM-06-06")
def verify_kim_06_06(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        require(svg["categories"] == ["Na⁺", "Mg²⁺", "Cl⁻", "SO₄²⁻"], f"Cats drifted: {svg['categories']}")
        sers = svg["series"]
        require(len(sers) == 2, "Expected 2 series")
        require(sers[0]["values"] == [0.8, 0, 0.4, 0.2], f"Series X drifted: {sers[0]}")
        require(sers[1]["values"] == [0, 0.3, 0.6, 0], f"Series Y drifted: {sers[1]}")

    assert_svg_synced(q, _check_svg)

    sx = [Fraction(str(v)) for v in q["svgSpec"]["series"][0]["values"]]
    sy = [Fraction(str(v)) for v in q["svgSpec"]["series"][1]["values"]]
    _check_charge_balance({"Na+": (1, sx[0]), "Mg2+": (2, sx[1])}, {"Cl-": (1, sx[2]), "SO4": (2, sx[3])}, "Sol X")
    _check_charge_balance({"Na+": (1, sy[0]), "Mg2+": (2, sy[1])}, {"Cl-": (1, sy[2]), "SO4": (2, sy[3])}, "Sol Y")

    cl_target = Fraction(52, 100)
    # (sx[2]*r + sy[2]) / (r + 1) = cl_target  where r = V_X / V_Y
    r = (sy[2] - cl_target) / (cl_target - sx[2])
    require(r == Fraction(2, 3), f"Unexpected ratio V_X/V_Y={r}")

    na_f = (sx[0] * r + sy[0]) / (r + 1)
    mg_f = (sx[1] * r + sy[1]) / (r + 1)
    cl_f = (sx[2] * r + sy[2]) / (r + 1)
    so4_f = (sx[3] * r + sy[3]) / (r + 1)
    _check_charge_balance({"Na+": (1, na_f), "Mg2+": (2, mg_f)}, {"Cl-": (1, cl_f), "SO4": (2, so4_f)}, "Final mix")
    require(cl_f == cl_target, "Cl- mismatch")

    total_cation = na_f + mg_f
    require(total_cation == Fraction(1, 2), f"total_cation={total_cation}")
    res = assert_answer_matches(q, total_cation, extractor=_extract_single_number)
    assert_solution_grounded(q, ["0{,}52", "0{,}32", "0{,}18", "0{,}08", "0{,}50"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ion_mix_charge_balance", res, q["answer"], True, True, True)


@mc_verifier("KIM-06-07")
def verify_kim_06_07(q: dict[str, Any]) -> VerificationRecord:
    # State simulation for mixture separation protocol:
    # Components: sand (insoluble solid), hexane (immiscible organic liquid), water (polar liquid), NaCl (dissolved in water)
    def simulate(steps: list[str]) -> tuple[bool, str]:
        isolated: set[str] = set()
        remaining = {"sand", "hexane", "water", "NaCl"}
        for st in steps:
            if st == "Süzme":
                if "sand" in remaining:
                    remaining.remove("sand")
                    isolated.add("sand")
                else:
                    return False, "No insoluble solid left to filter"
            elif st == "Ayırma hunisi":
                if "sand" in remaining:
                    return False, "Sand clogs separatory funnel stopcock"
                if "hexane" in remaining and "water" in remaining:
                    remaining.remove("hexane")
                    isolated.add("hexane")
                else:
                    return False, "Requires two immiscible liquid phases"
            elif st == "Ayrımsal damıtma":
                if "sand" in remaining:
                    return False, "Solid present during fractional distillation"
                if "hexane" in remaining and "water" in remaining:
                    return False, "Hexane and water are immiscible (use separatory funnel)"
                return False, "Fractional distillation is for miscible liquid-liquid mixtures"
            elif st == "Buharlaştırma":
                if "water" in remaining and "NaCl" in remaining and "hexane" not in remaining and "sand" not in remaining:
                    return False, "Evaporation loses pure water instead of recovering it"
                return False, "Evaporation cannot isolate all liquid components"
            elif st == "Basit damıtma":
                if remaining == {"water", "NaCl"}:
                    remaining.clear()
                    isolated.update({"water", "NaCl"})
                else:
                    return False, "Mixture not reduced to single salt-water solution"
            elif st == "Kristallendirme":
                return False, "Does not recover pure water separately"
            else:
                return False, f"Unknown step {st}"
        return (len(isolated) == 4 and not remaining), "Incomplete separation"

    assert_unique_options(q)
    passing = []
    for k in ("A", "B", "C", "D", "E"):
        steps = [s.strip() for s in q["options"][k].split("→")]
        require(len(steps) == 3, f"Expected 3 steps in {k}: {q['options'][k]!r}")
        ok, _ = simulate(steps)
        if ok:
            passing.append(k)
    require(passing == [q["answer"]], f"Separation sim expected [{q['answer']}], got {passing}")
    assert_solution_grounded(q, ["Süzme", "Ayırma hunisi", "Basit damıtma", "heksan"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "separation_protocol_sim", "4/4 isolated", q["answer"], False, True, True)


@mc_verifier("KIM-06-08")
def verify_kim_06_08(q: dict[str, Any]) -> VerificationRecord:
    n_h = 2 * Fraction(200, 1000) * Fraction(4, 10)  # H2SO4 (z=2)
    n_oh_koh = Fraction(300, 1000) * Fraction(5, 10) # KOH (z=1)
    excess_h = n_h - n_oh_koh
    require(excess_h == Fraction(1, 100), f"excess_h={excess_h}")

    color = "Renksiz" if excess_h >= 0 else "Pembe"
    # Ca(OH)2 has z=2 OH- per formula unit
    m_caoh2 = Fraction(2, 10)
    n_caoh2_needed = excess_h / 2
    v_caoh2_ml = (n_caoh2_needed / m_caoh2) * 1000
    require(color == "Renksiz" and v_caoh2_ml == Fraction(25, 1), f"color={color}, V={v_caoh2_ml}")

    def _ext(opt: str) -> tuple[str, Fraction]:
        parts = opt.split(" ve ")
        require(len(parts) == 2, f"Bad format {opt!r}")
        return (parts[0].strip(), _extract_single_number(parts[1]))

    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if _ext(q["options"][k]) == (color, v_caoh2_ml)]
    require(matches == [q["answer"]], f"KIM-06-08 expected [{q['answer']}], got {matches}")
    assert_solution_grounded(q, ["0{,}16", "0{,}15", "0{,}01", "0{,}005", "renksiz", "25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "acid_base_neutralization", f"{color}, {v_caoh2_ml} mL", q["answer"], False, True, True)


@mc_verifier("KIM-06-09")
def verify_kim_06_09(q: dict[str, Any]) -> VerificationRecord:
    m_sample = Fraction(50, 1)
    ma_cuso4 = Fraction(160, 1)
    ma_h2o = Fraction(18, 1)
    v_stock = Fraction(250, 1000)
    v_take = Fraction(50, 1000)
    v_dil = Fraction(400, 1000)
    so4_dil = Fraction(1, 10)

    n_so4_take = so4_dil * v_dil
    so4_stock = n_so4_take / v_take
    total_ions_stock = 2 * so4_stock
    n_cuso4_total = so4_stock * v_stock
    m_cuso4 = n_cuso4_total * ma_cuso4
    m_water = m_sample - m_cuso4
    n_water = m_water / ma_h2o
    x_ratio = n_water / n_cuso4_total

    require(x_ratio == Fraction(5, 1), f"x_ratio={x_ratio}")
    require(total_ions_stock == Fraction(8, 5), f"total_ions_stock={total_ions_stock}")

    # Reverse cross-check from CuSO4.5H2O
    ma_hydrate = ma_cuso4 + 5 * ma_h2o
    require(ma_hydrate == 250 and m_sample / ma_hydrate == n_cuso4_total, "Reverse hydrate check failed")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        s = re.sub(r"\\text\{([^}]*)\}", lambda m: " " + m.group(1) + " ", opt)
        s = s.replace("$", "").replace("mol/L", "").replace("x =", "").replace("x=", "").strip()
        s = re.sub(r"\s+", " ", s)
        parts = s.split(" ve ")
        require(len(parts) == 2, f"Bad hydrate option {opt!r}")
        return (_parse_tr_frac(parts[0]), _parse_tr_frac(parts[1]))

    res = assert_answer_matches(q, (x_ratio, total_ions_stock), extractor=_ext)
    assert_solution_grounded(q, ["0{,}040", "0{,}80", "1{,}60", "32{,}0", "18{,}0", "= 5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hydrate_dilution_dual", res, q["answer"], False, True, True)


@mc_verifier("KIM-06-10")
def verify_kim_06_10(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = svg["polylines"]
        require(len(pls) == 3, "Expected 3 heating curves")
        require(pls[0]["points"][1] == [4, 100], "Water boiling point drifted")
        require(pls[1]["points"][1] == [5.5, 101.04], f"Sol A BP drifted: {pls[1]['points']}")
        require(pls[2]["points"][1] == [7, 102.08], f"Sol B BP drifted: {pls[2]['points']}")
        # Ensure boiling plateaus slope gently upward for solutions (unsaturated boiling)
        require(pls[1]["points"][2][1] > pls[1]["points"][1][1], "Sol A should rise gently while boiling")
        require(pls[2]["points"][2][1] > pls[2]["points"][1][1], "Sol B should rise gently while boiling")

    assert_svg_synced(q, _check_svg)

    water_kg = Fraction(500, 1000)
    bp_w = Fraction(q["svgSpec"]["polylines"][0]["points"][1][1])
    bp_a = Fraction(str(q["svgSpec"]["polylines"][1]["points"][1][1]))
    bp_b = Fraction(str(q["svgSpec"]["polylines"][2]["points"][1][1]))

    m_a = Fraction(1, 1) / water_kg
    kk = (bp_a - bp_w) / (m_a * 1)
    require(kk == Fraction(52, 100), f"Kk={kk}")

    n_b = Fraction(1, 2)
    m_b = n_b / water_kg
    i_b = (bp_b - bp_w) / (kk * m_b)
    require(i_b == Fraction(4, 1), f"i_b={i_b}")
    n_cl = int(i_b) - 1
    require(n_cl == 3, f"n_cl={n_cl}")

    ma_b = Fraction(6675, 100) / n_b
    ma_x = ma_b - n_cl * Fraction(355, 10)
    require(ma_x == Fraction(27, 1), f"ma_x={ma_x}")

    kd = Fraction(186, 100)
    t_freeze = -(kd * m_b * i_b)
    require(t_freeze == Fraction(-744, 100), f"t_freeze={t_freeze}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        return _extract_pair_numbers(opt, unit_pattern=r"(?:g/mol|\bC\b)")

    res = assert_answer_matches(q, (ma_x, t_freeze), extractor=_ext)
    assert_solution_grounded(q, ["0{,}52", "2{,}08", "= 4", "= 3", "133{,}5", "27", "-7{,}44"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "colligative_vant_hoff_synth", res, q["answer"], True, True, True)


@mc_verifier("KIM-06-11")
def verify_kim_06_11(q: dict[str, Any]) -> VerificationRecord:
    p0 = Fraction(24, 1)
    n_su = Fraction(180, 18)
    p1 = Fraction(20, 1)
    p2 = Fraction(192, 10)
    n_agno3 = Fraction(1, 1)

    n1 = n_su * (p0 / p1 - 1)
    n2 = n_su * (p0 / p2 - 1)
    require(n1 == Fraction(2, 1) and n2 == Fraction(5, 2), f"n1={n1}, n2={n2}")

    # Test both regimes explicitly:
    # Regime 1: a >= n_agno3 -> net particle count unchanged (n2 == n1)
    regime1_possible = (n2 == n1)
    require(not regime1_possible, "Regime 1 should be contradicted")

    # Regime 2: a < n_agno3 -> dissolved particles = a (Na+) + (n_agno3 - a) (Ag+) + n_agno3 (NO3-) + b (glucose)
    b = n2 - 2 * n_agno3
    a = (n1 - b) / 2
    require(a < n_agno3 and a > 0 and b > 0, f"Invalid regime 2 solution: a={a}, b={b}")
    require(a == Fraction(3, 4) and b == Fraction(1, 2), f"a={a}, b={b}")

    # Independent forward simulation check
    n_before = 2 * a + b
    ag_ppt = min(a, n_agno3)
    n_after = a + (a - ag_ppt) + (n_agno3 - ag_ppt) + n_agno3 + b
    _check_charge_balance(
        {"Na+": (1, a), "Ag+": (1, n_agno3 - ag_ppt)},
        {"Cl-": (1, a - ag_ppt), "NO3-": (1, n_agno3)},
        "After AgNO3",
    )
    require(p0 * n_su / (n_su + n_before) == p1, "Forward P1 failed")
    require(p0 * n_su / (n_su + n_after) == p2, "Forward P2 failed")

    res = assert_answer_matches(q, (a, b), extractor=_extract_pair_numbers)
    assert_solution_grounded(q, ["2{,}0", "2{,}5", "0{,}50", "0{,}75"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "raoult_ppt_two_regime", res, q["answer"], False, True, True)


@mc_verifier("KIM-06-12")
def verify_kim_06_12(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "Expected lineChart")
        cats = svg["categories"]
        require(cats == ["60 °C", "70 °C", "80 °C", "90 °C", "100 °C"], f"Cats drifted: {cats}")
        p_w = svg["series"][0]["values"]
        p_y = svg["series"][1]["values"]
        require(p_w == [150, 235, 355, 525, 760], f"Water VP drifted: {p_w}")
        require(p_y == [120, 188, 284, 420, 608], f"Sol Y VP drifted: {p_y}")
        for w, y in zip(p_w, p_y):
            require(Fraction(y, w) == Fraction(4, 5), f"Ratio P_Y/P_w drifted at {y}/{w}")

    assert_svg_synced(q, _check_svg)

    p_w = q["svgSpec"]["series"][0]["values"]
    p_y = q["svgSpec"]["series"][1]["values"]
    x_su = Fraction(p_y[-1], p_w[-1])
    n_su = Fraction(144, 18)
    n_tanecik = n_su * (1 / x_su - 1)
    stmt_1 = n_tanecik == Fraction(2, 1)

    p_ext_high = 525
    stmt_2 = (p_w[3] == p_ext_high) and (p_y[3] < p_ext_high < p_y[4])
    stmt_3 = (p_y[4] == 760)
    require(stmt_1 and stmt_2 and not stmt_3, f"Stmts failed: s1={stmt_1}, s2={stmt_2}, s3={stmt_3}")

    target = frozenset({"I", "II"})
    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if _roman_subset(q["options"][k]) == target]
    require(matches == [q["answer"]], f"KIM-06-12 expected [{q['answer']}], got {matches}")
    assert_solution_grounded(q, ["0{,}80", "2{,}0", "525", "420", "608", "95{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vp_curve_boiling_sync", "I ve II", q["answer"], True, True, True)


@mc_verifier("KIM-06-13")
def verify_kim_06_13(q: dict[str, Any]) -> VerificationRecord:
    v_water = Fraction(2, 10)
    v_tot = Fraction(1, 1)
    c_al2so4 = Fraction(4, 10)
    c_na2so4 = Fraction(6, 10)
    so4_final = Fraction(78, 100)

    # Solve 2x2:
    # V1 + V2 = V_tot - V_water = 0.80
    # 3*c_al2so4*V1 + 1*c_na2so4*V2 = so4_final * V_tot = 0.78
    v_sum = v_tot - v_water
    a1 = 3 * c_al2so4
    a2 = c_na2so4
    v1 = (so4_final * v_tot - a2 * v_sum) / (a1 - a2)
    v2 = v_sum - v1
    require(v1 == Fraction(1, 2) and v2 == Fraction(3, 10), f"V1={v1}, V2={v2}")
    require(v1 != v2, "Avoid accidental equal-volume degeneracy")

    al_conc = (2 * c_al2so4 * v1) / v_tot
    na_conc = (2 * c_na2so4 * v2) / v_tot
    so4_check = (3 * c_al2so4 * v1 + c_na2so4 * v2) / v_tot
    require(so4_check == so4_final, "SO4 conservation failed")
    _check_charge_balance({"Al3+": (3, al_conc), "Na+": (1, na_conc)}, {"SO4": (2, so4_final)}, "KIM-06-13")

    res = assert_answer_matches(q, (al_conc, na_conc), extractor=_extract_pair_numbers)
    assert_solution_grounded(q, ["0{,}80", "0{,}50", "0{,}30", "0{,}40", "0{,}36", "1{,}56"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "2x2_ion_system_solve", res, q["answer"], False, True, True)


@mc_verifier("KIM-06-14")
def verify_kim_06_14(q: dict[str, Any]) -> VerificationRecord:
    v_hcl = Fraction(500, 1000)
    n_zn = Fraction(975, 100) / Fraction(65, 1)
    n_cu = Fraction(64, 10) / Fraction(64, 1)
    n_caco3 = Fraction(2, 10)
    n_naoh = Fraction(600, 1000) * Fraction(5, 10)
    vm_nk = Fraction(224, 10)

    # Cu is semi-noble metal -> does NOT react with HCl (0 mol HCl, 0 mol H2)
    hcl_step1 = 2 * n_zn + 0 * n_cu
    gas_step1 = n_zn + 0 * n_cu
    hcl_step2 = 2 * n_caco3
    gas_step2 = n_caco3
    hcl_step3 = n_naoh

    n_hcl_tot = hcl_step1 + hcl_step2 + hcl_step3
    m_hcl = n_hcl_tot / v_hcl
    n_gas_tot = gas_step1 + gas_step2
    v_gas_nk = n_gas_tot * vm_nk

    require(n_zn == Fraction(3, 20) and n_hcl_tot == Fraction(1, 1), f"n_hcl={n_hcl_tot}")
    require(m_hcl == Fraction(2, 1), f"m_hcl={m_hcl}")
    require(v_gas_nk == Fraction(784, 100), f"v_gas_nk={v_gas_nk}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        return _extract_pair_numbers(opt, unit_pattern=r"\b(?:mol/L|L)\b")

    res = assert_answer_matches(q, (m_hcl, v_gas_nk), extractor=_ext)
    assert_solution_grounded(q, ["0{,}15", "0{,}30", "0{,}40", "1{,}00", "2{,}00", "0{,}35", "7{,}84", "yarı soy"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "acid_alloy_carbonate_stoich", res, q["answer"], False, True, True)


@oe_verifier("KIM-06-OE1")
def verify_kim_06_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = svg["polylines"]
        require(len(pls) == 2, "Expected 2 salt solubility curves")
        cacl2 = dict(pls[0]["points"])
        nacl = dict(pls[1]["points"])
        require(cacl2[0] == 55.5 and cacl2[20] == 77.7 and cacl2[40] == 111, f"CaCl2 drifted: {cacl2}")
        require(nacl[0] == 35.1 and nacl[20] == 35.1 and nacl[40] == 36.0, f"NaCl drifted: {nacl}")

    assert_svg_synced(oe, _check_svg)

    # Part a: 422 g saturated CaCl2 at 40 C cooled to 0 C
    ma_nacl = Fraction(585, 10)
    ma_cacl2 = Fraction(111, 1)
    ma_cl = Fraction(355, 10)
    s_cacl2_40 = Fraction(111, 1)
    s_cacl2_0 = Fraction(555, 10)
    s_nacl_40 = Fraction(360, 10)
    s_nacl_0 = Fraction(351, 10)

    factor_a = Fraction(422, 1) / (100 + s_cacl2_40)
    require(factor_a == Fraction(2, 1), f"factor_a={factor_a}")
    ppt_cacl2_g = factor_a * (s_cacl2_40 - s_cacl2_0)
    ppt_cacl2_mol = ppt_cacl2_g / ma_cacl2
    nacl_drop = s_nacl_40 - s_nacl_0
    require(ppt_cacl2_g == 111 and ppt_cacl2_mol == 1 and nacl_drop == Fraction(9, 10), "Part a failed")

    # Part b: molalities & ideal freezing points at 0 C
    kd = Fraction(186, 100)
    m_nacl = (s_nacl_0 / ma_nacl) / Fraction(1, 10)
    m_cacl2 = (s_cacl2_0 / ma_cacl2) / Fraction(1, 10)
    part_nacl = m_nacl * 2
    part_cacl2 = m_cacl2 * 3
    td_nacl = -(kd * part_nacl)
    td_cacl2 = -(kd * part_cacl2)
    require(m_nacl == 6 and part_nacl == 12 and td_nacl == Fraction(-2232, 100), "Part b NaCl failed")
    require(m_cacl2 == 5 and part_cacl2 == 15 and td_cacl2 == Fraction(-279, 10), "Part b CaCl2 failed")
    require(td_cacl2 < td_nacl, "CaCl2 should depress freezing point more than NaCl")

    # Part c: stock 1 mol in 500 mL -> take 150 mL + 250 mL 0.80 M NaCl + 100 mL water
    m_stock = ppt_cacl2_mol / Fraction(500, 1000)
    n_ca = m_stock * Fraction(150, 1000)
    n_na = Fraction(8, 10) * Fraction(250, 1000)
    n_cl = 2 * n_ca + n_na
    v_mix = Fraction(150 + 250 + 100, 1000)
    c_ca = n_ca / v_mix
    c_na = n_na / v_mix
    c_cl = n_cl / v_mix
    _check_charge_balance({"Ca2+": (2, c_ca), "Na+": (1, c_na)}, {"Cl-": (1, c_cl)}, "OE1 Part c")
    require(m_stock == 2 and c_ca == Fraction(3, 5) and c_na == Fraction(2, 5) and c_cl == Fraction(8, 5), "Part c failed")

    # Part d: mass of Cl- and neutralization of 200 mL 0.15 M HCl with 0.10 M Ca(OH)2
    m_cl_g = n_cl * ma_cl
    n_hcl = Fraction(200, 1000) * Fraction(15, 100)
    v_caoh2_ml = ((n_hcl / 2) / Fraction(1, 10)) * 1000
    require(m_cl_g == Fraction(284, 10) and v_caoh2_ml == 150, "Part d failed")

    assert_open_ended_valid(
        oe,
        ["211", "222", "111", "0{,}9", "6{,}0", "12{,}0", "-22{,}32", "5{,}0", "15{,}0", "-27{,}9", "2{,}0", "0{,}60", "0{,}40", "1{,}60", "0{,}80", "28{,}4", "150"],
    )
    return VerificationRecord(oe["id"], "OE", "solubility_colligative_mix_oe", "12 pts verified", "OE", True, True, True)
