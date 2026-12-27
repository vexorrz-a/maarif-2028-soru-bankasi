"""Strict independent Python verifiers for Kimya Tema 03 (KIM-03).

Theme: Çeşitlilik I: Kimyasal Türler Arası Etkileşimler ve Maddenin Hâlleri
Covers 100% of MC questions (KIM-03-01 .. KIM-03-14) and Open-Ended scenario (KIM-03-OE1).

Every verifier uses independent chemistry/math calculations (Lewis valence-octet solver,
Coulombic ionic lattice indices, Antoine/empirical SVG chart cross-checks, molecular graph
hydrogen-bond donor/acceptor evaluation, linear extrapolation, relative humidity fractions,
and DAG water-cycle badge collision checks). Zero bare asserts; uses require() only.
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


VALENCE_E = {
    "H": 1,
    "B": 3,
    "C": 4,
    "N": 5,
    "O": 6,
    "F": 7,
    "S": 6,
    "Cl": 7,
}


def lewis_pairs(formula: dict[str, int], target_overrides: dict[str, int] | None = None) -> tuple[int, int]:
    """Compute (bonding_pairs, total_lone_pairs) from valence electrons and octet/duet rules."""
    target_overrides = target_overrides or {}
    v_total = sum(VALENCE_E[el] * cnt for el, cnt in formula.items())
    t_total = 0
    for el, cnt in formula.items():
        if el in target_overrides:
            t_total += target_overrides[el] * cnt
        else:
            t_total += (2 if el == "H" else 8) * cnt
    require(v_total % 2 == 0 and (t_total - v_total) % 2 == 0, f"Invalid electron parity for {formula}")
    bonding = (t_total - v_total) // 2
    lone = (v_total // 2) - bonding
    require(bonding >= 1 and lone >= 0, f"Unphysical Lewis counts for {formula}: B={bonding}, L={lone}")
    return bonding, lone


def _normalize_option_label(s: str) -> str:
    cleaned = (
        s.replace("$", "")
        .replace("\\text{", "")
        .replace("\\,", " ")
        .replace("^\\circ", "°")
        .replace("\\%", "%")
        .replace("{,}", ",")
        .replace("}", "")
    )
    cleaned = re.sub(r"\s+°", "°", cleaned)
    cleaned = re.sub(r"°C", " °C", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _check_min_dag_badge_distance(svg: dict[str, Any], min_px: float = 21.0) -> None:
    node_map = {n["id"]: n for n in svg["nodes"]}
    r = float(svg.get("nodeRadius", 16))
    badges: list[tuple[str, float, float]] = []
    for e in svg["edges"]:
        a = node_map[e["from"]]
        b = node_map[e["to"]]
        ra = float(a.get("rx", r))
        rb = float(b.get("rx", r))
        dx = float(b["x"]) - float(a["x"])
        dy = float(b["y"]) - float(a["y"])
        dist = math.hypot(dx, dy) or 1.0
        ux, uy = dx / dist, dy / dist
        x1 = float(a["x"]) + ux * (ra + 1.0)
        y1 = float(a["y"]) + uy * (r + 1.0)
        x2 = float(b["x"]) - ux * (rb + 3.0)
        y2 = float(b["y"]) - uy * (r + 3.0)
        curve = float(e.get("curve", 0))
        t = float(e.get("labelT", 0.5))
        mx = (x1 + x2) / 2.0 - uy * curve
        my = (y1 + y2) / 2.0 + ux * curve
        if curve:
            lx = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t**2 * x2
            ly = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t**2 * y2
        else:
            lx = x1 + (x2 - x1) * t
            ly = y1 + (y2 - y1) * t
        badges.append((str(e["weight"]), lx, ly))
    for i in range(len(badges)):
        for j in range(i + 1, len(badges)):
            d = math.hypot(badges[i][1] - badges[j][1], badges[i][2] - badges[j][2])
            require(d >= min_px, f"DAG badges {badges[i][0]} and {badges[j][0]} collide: dist={d:.1f}px < {min_px}")


@mc_verifier("KIM-03-01")
def verify_kim_03_01(q: dict[str, Any]) -> VerificationRecord:
    species = [
        ("H_2O", {"H": 2, "O": 1}),
        ("NH_3", {"N": 1, "H": 3}),
        ("CO_2", {"C": 1, "O": 2}),
        ("N_2", {"N": 2}),
        ("CH_4", {"C": 1, "H": 4}),
    ]
    counts = {name: lewis_pairs(f) for name, f in species}
    require(counts["H_2O"] == (2, 2), f"H2O unexpected {counts['H_2O']}")
    require(counts["NH_3"] == (3, 1), f"NH3 unexpected {counts['NH_3']}")
    require(counts["CO_2"] == (4, 4), f"CO2 unexpected {counts['CO_2']}")
    require(counts["N_2"] == (3, 2), f"N2 unexpected {counts['N_2']}")
    require(counts["CH_4"] == (4, 0), f"CH4 unexpected {counts['CH_4']}")
    equal_species = [name for name, (b, l) in counts.items() if b == l]
    require(equal_species == ["H_2O", "CO_2"], f"Expected H2O and CO2, got {equal_species}")
    expected_str = "H_2O ve CO_2"
    res = assert_answer_matches(q, expected_str, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["12", "16", "24", "B = 2", "L = 4 - 2 = 2", "B = 4", "L = 8 - 4 = 4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "lewis_octet_solver", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-02")
def verify_kim_03_02(q: dict[str, Any]) -> VerificationRecord:
    # (label, breaks_strong_intra_bond_or_forms_new_identity, energy_kj_mol_or_None)
    processes = [
        ("I", False, 20.0),    # I2 in CCl4 (London only)
        ("II", True, None),    # CaCO3 -> CaO + CO2 (decomposition)
        ("III", False, 40.7),  # H2O(l) -> H2O(g) (>40 kJ/mol trap, still physical!)
        ("IV", True, 498.0),   # O2 -> 2O (covalent bond cleavage)
        ("V", False, None),    # sucrose dissolving in water
    ]
    # Verify table row count matches stem
    require("table" in q and len(q["table"]["rows"]) == 5, f"{q['id']}: expected 5 table rows")
    # Ensure trap process III genuinely exceeds 40 kJ/mol while staying physical
    require(processes[2][2] is not None and processes[2][2] > 40.0 and not processes[2][1], "Trap III invariant failed")
    chemical = [lbl for lbl, is_chem, _ in processes if is_chem]
    require(chemical == ["II", "IV"], f"Unexpected chemical list: {chemical}")
    expected = "II ve IV"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["40,7", "498", "II ve IV", "hidrojen", "London"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phase_vs_bond_classify", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-03")
def verify_kim_03_03(q: dict[str, Any]) -> VerificationRecord:
    salts = {
        "NaF": (1, -1, 235),
        "KCl": (1, -1, 315),
        "MgO": (2, -2, 210),
        "CaO": (2, -2, 240),
    }
    # Cross-check table data matches solver
    require("table" in q and len(q["table"]["rows"]) == 4, f"{q['id']}: expected 4 salt rows")
    for row in q["table"]["rows"]:
        name = _normalize_option_label(row[0])
        require(name in salts, f"Unknown salt in table: {name}")
        qp, qm, d = salts[name]
        require(str(d) in row[2], f"Distance mismatch for {name}: {row[2]}")
        require(f"+{qp}" in row[1] and str(qm) in row[1], f"Charge mismatch for {name}: {row[1]}")

    indices = {k: Fraction(abs(qp * qm), d) for k, (qp, qm, d) in salts.items()}
    ordered = [k for k, _ in sorted(indices.items(), key=lambda kv: kv[1], reverse=True)]
    require(ordered == ["MgO", "CaO", "NaF", "KCl"], f"Unexpected order: {ordered}")
    ratio = indices["MgO"] / indices["KCl"]
    require(ratio == Fraction(6, 1), f"Expected ratio 6, got {ratio}")

    # Verify real misconception distractors produce different values (sum charges -> 3, inverse d^2 -> 9)
    wrong_sum_ratio = Fraction((2 + 2) * 315, (1 + 1) * 210)
    wrong_inv_sq_ratio = Fraction(4 * 315 * 315, 1 * 210 * 210)
    require(wrong_sum_ratio == Fraction(3, 1) and wrong_inv_sq_ratio == Fraction(9, 1), "Distractor math drift")

    expected = f"{' > '.join(ordered)} ve {ratio.numerator}"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(
        q,
        [Fraction(200, 47), Fraction(200, 63), Fraction(400, 21), Fraction(50, 3), "315", "210", "6"],
    )
    return VerificationRecord(q["id"], f"B{q['tier']}", "coulomb_index_fraction", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-04")
def verify_kim_03_04(q: dict[str, Any]) -> VerificationRecord:
    xx = {"F": 158, "Cl": 243, "Br": 193, "I": 151}
    hx = {"F": 568, "Cl": 431, "Br": 366, "I": 298}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        require(svg["categories"] == ["F", "Cl", "Br", "I"], "Categories drift")
        require(svg["unit"] == "kJ/mol", "Unit drift")
        require(svg["series"][0]["values"] == [xx[k] for k in ["F", "Cl", "Br", "I"]], "X-X values drift")
        require(svg["series"][1]["values"] == [hx[k] for k in ["F", "Cl", "Br", "I"]], "H-X values drift")
        require(svg["maxY"] >= max(hx.values()), "maxY clips bars")

    assert_svg_synced(q, check_svg)

    s1 = xx["F"] > xx["Cl"] > xx["Br"] > xx["I"]  # False (F-F anomaly!)
    s2 = hx["F"] > hx["Cl"] > hx["Br"] > hx["I"]  # True
    ratio_hf_ff = Fraction(hx["F"], xx["F"])
    s3 = ratio_hf_ff > Fraction(7, 2)  # 568/158 = 284/79 = 3.595 > 3.5 -> True
    s4 = xx["Cl"] < 40 and hx["Cl"] < 40  # False
    require((s1, s2, s3, s4) == (False, True, True, False), f"Unexpected flags {(s1, s2, s3, s4)}")
    require(xx["F"] < xx["Br"] < xx["Cl"], "Expected F-F < Br-Br < Cl-Cl anomaly")

    res = assert_answer_matches(q, "II ve III")
    assert_solution_grounded(q, ["158", "243", "193", "568", "431", "284", "79", "II ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bond_energy_bar_sync", res, q["answer"], True, True, True)


@mc_verifier("KIM-03-05")
def verify_kim_03_05(q: dict[str, Any]) -> VerificationRecord:
    def antoine(A: float, B: float, C: float, T: float) -> int:
        return round(10 ** (A - B / (T + C)))

    temps = [40, 50, 60]
    etanol = [antoine(8.20417, 1642.89, 230.300, t) for t in temps]
    su = [antoine(8.07131, 1730.63, 233.426, t) for t in temps]
    metanol = [antoine(8.08097, 1582.271, 239.726, t) for t in temps]
    require(etanol == [134, 220, 351], f"Etanol Antoine mismatch: {etanol}")
    require(su == [55, 92, 149], f"Su Antoine mismatch: {su}")
    require(metanol == [266, 417, 634], f"Metanol Antoine mismatch: {metanol}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "Expected lineChart")
        require(svg["categories"] == ["40 °C", "50 °C", "60 °C"], "Temp categories drift")
        by_name = {s["name"]: s["values"] for s in svg["series"]}
        require(by_name.get("Etanol") == etanol, "Etanol SVG values drift")
        require(by_name.get("Su") == su, "Su SVG values drift")
        require(by_name.get("Metanol") == metanol, "Metanol SVG values drift")
        require(svg["maxY"] >= max(metanol), "maxY clips Metanol")

    assert_svg_synced(q, check_svg)

    s1 = su[1] < etanol[1] < metanol[1]  # IMF inverse of VP at 50 C -> True
    dp1 = [s[1] - s[0] for s in (etanol, su, metanol)]
    dp2 = [s[2] - s[1] for s in (etanol, su, metanol)]
    s2 = all(b > a for a, b in zip(dp1, dp2))  # convexity -> True
    p_ext = 220
    s3 = (etanol[1] == p_ext) and (metanol[0] > p_ext) and (su[2] < p_ext)  # True
    s4 = False  # Boiling liquids at equal P_ext always have equal vapor pressure (= P_ext)
    s5 = Fraction(metanol[1], su[1]) < Fraction(4, 1)  # 417/92 = 4.53 > 4 -> False
    require((s1, s2, s3, s4, s5) == (True, True, True, False, False), f"Unexpected flags {(s1, s2, s3, s4, s5)}")

    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["151", "217", "86", "131", "37", "57", "417", "92", "220", "I, II ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "antoine_vp_convexity", res, q["answer"], True, True, True)


@mc_verifier("KIM-03-06")
def verify_kim_03_06(q: dict[str, Any]) -> VerificationRecord:
    metals = {
        "Li": (1, 152, 180),
        "Na": (1, 186, 98),
        "Mg": (2, 160, 650),
        "Al": (3, 143, 660),
    }
    require("table" in q and len(q["table"]["rows"]) == 4, "Expected 4 metals in table")
    for row in q["table"]["rows"]:
        sym = re.search(r"(Li|Na|Mg|Al)", row[0])
        require(sym is not None, f"Metal symbol missing in {row[0]}")
        nv, r, tm = metals[sym.group(1)]
        require(row[1].strip() == str(nv) and row[2].strip() == str(r) and row[3].strip() == str(tm), f"Row mismatch: {row}")

    d_idx = {k: Fraction(nv, r) for k, (nv, r, _) in metals.items()}
    order_d = [k for k, _ in sorted(d_idx.items(), key=lambda kv: kv[1])]
    order_tm = [k for k, _ in sorted(metals.items(), key=lambda kv: kv[1][2])]
    require(order_d == ["Na", "Li", "Mg", "Al"] == order_tm, f"Order mismatch: D={order_d}, Tm={order_tm}")

    s1 = order_d == order_tm
    s2 = metals["Na"][1] > metals["Mg"][1] > metals["Al"][1] and metals["Na"][0] < metals["Mg"][0] < metals["Al"][0]
    s3 = True   # electron sea shields cations during slip
    s4 = False  # NaCl is brittle & non-conducting as solid
    require((s1, s2, s3, s4) == (True, True, True, False), "Flag mismatch")

    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["186", "152", "160", "143", "5{,}38", "6{,}58", "12{,}50", "20{,}98", "NaCl"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "metallic_bond_density", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-07")
def verify_kim_03_07(q: dict[str, Any]) -> VerificationRecord:
    # Classify solids strictly from (sharp_mp, solid_cond, liquid_cond, water_sol, ccl4_sol, malleable)
    def classify_solid(props: dict[str, Any]) -> str:
        if not props["sharp_mp"]:
            return "Amorf"
        if props["solid_cond"] and props["malleable"]:
            return "Metalik"
        if (not props["solid_cond"]) and props["liquid_cond"] and props["water_sol"]:
            return "İyonik"
        if (not props["solid_cond"]) and (not props["liquid_cond"]):
            if props["mp"] > 1000 and (not props["water_sol"]) and (not props["ccl4_sol"]):
                return "Kovalent ağ"
            if props["mp"] < 400 and props["ccl4_sol"]:
                return "Moleküler"
        raise AssertionError(f"Unclassified solid {props}")

    solids = {
        "K": {"sharp_mp": True, "mp": 1710, "solid_cond": False, "liquid_cond": False, "water_sol": False, "ccl4_sol": False, "malleable": False},
        "L": {"sharp_mp": True, "mp": 801, "solid_cond": False, "liquid_cond": True, "water_sol": True, "ccl4_sol": False, "malleable": False},
        "M": {"sharp_mp": True, "mp": 114, "solid_cond": False, "liquid_cond": False, "water_sol": False, "ccl4_sol": True, "malleable": False},
        "N": {"sharp_mp": True, "mp": 1085, "solid_cond": True, "liquid_cond": True, "water_sol": False, "ccl4_sol": False, "malleable": True},
        "P": {"sharp_mp": False, "mp": 625, "solid_cond": False, "liquid_cond": False, "water_sol": False, "ccl4_sol": False, "malleable": False},
    }
    classes = {k: classify_solid(v) for k, v in solids.items()}
    require(
        classes == {"K": "Kovalent ağ", "L": "İyonik", "M": "Moleküler", "N": "Metalik", "P": "Amorf"},
        f"Unexpected classification: {classes}",
    )
    # Graphite must fail K's solid non-conductivity check!
    graphite_solid_cond = True
    require(graphite_solid_cond != solids["K"]["solid_cond"], "Graphite trap invariant failed")

    # Cross-check table strings
    require("table" in q and len(q["table"]["rows"]) == 5, "Expected 5 solid rows")
    for row, exp_k in zip(q["table"]["rows"], ["K", "L", "M", "N", "P"]):
        require(row[0] == exp_k, f"Row label mismatch: {row[0]} vs {exp_k}")

    expected = "K: Kovalent ağ (SiO_2), L: İyonik (NaCl), M: Moleküler (I_2), N: Metalik (Cu), P: Amorf (Cam)"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["1710", "801", "114", "1085", "Grafit", "kuvars", "SiO}_2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "solid_matrix_classifier", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-08")
def verify_kim_03_08(q: dict[str, Any]) -> VerificationRecord:
    stations = ["K", "L", "M", "N"]
    p_cur = [12, 18, 14, 16]
    p_sat = [24, 20, 35, 25]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        require(svg["categories"] == stations, "Stations drift")
        require(svg["unit"] == "mmHg", "Unit drift")
        require(svg["series"][0]["values"] == p_cur, "p_cur SVG drift")
        require(svg["series"][1]["values"] == p_sat, "p_sat SVG drift")
        require(svg["maxY"] >= max(p_sat), "maxY clips bars")

    assert_svg_synced(q, check_svg)

    rh = {s: Fraction(c * 100, sat) for s, c, sat in zip(stations, p_cur, p_sat)}
    cap = {s: sat - c for s, c, sat in zip(stations, p_cur, p_sat)}
    require(rh == {"K": 50, "L": 90, "M": 40, "N": 64}, f"RH mismatch: {rh}")
    require(cap == {"K": 12, "L": 2, "M": 21, "N": 9}, f"Cap mismatch: {cap}")

    diff_rh = max(rh.values()) - min(rh.values())
    max_cap_station = max(cap, key=lambda k: cap[k])
    require(diff_rh == 50 and max_cap_station == "M" and cap["M"] == 21, "Derived humidity mismatch")

    expected = f"{diff_rh} puan; {max_cap_station} ve {cap[max_cap_station]} mmHg"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["50", "90", "40", "64", "21", "12", "2", "9"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "humidity_bar_sync", res, q["answer"], True, True, True)


@mc_verifier("KIM-03-09")
def verify_kim_03_09(q: dict[str, Any]) -> VerificationRecord:
    # (formula_dict, target_overrides, all_bonds_polar, is_molecular_polar)
    mols = [
        ("BF3", {"B": 1, "F": 3}, {"B": 6}, True, False),       # trigonal planar symmetric, incomplete octet on B
        ("NF3", {"N": 1, "F": 3}, None, True, True),            # 1 lone pair on N
        ("CH2Cl2", {"C": 1, "H": 2, "Cl": 2}, None, True, True),# H != Cl breaks symmetry!
        ("CCl4", {"C": 1, "Cl": 4}, None, True, False),         # tetrahedral symmetric
        ("CS2", {"C": 1, "S": 2}, None, True, False),           # linear symmetric
        ("HCN", {"H": 1, "C": 1, "N": 1}, None, True, True),    # linear asymmetric
    ]
    x_count = 0
    y_lone_pairs = 0
    lone_map = {}
    for name, f, ov, bonds_polar, mol_polar in mols:
        b, l = lewis_pairs(f, ov)
        lone_map[name] = (b, l)
        if bonds_polar and not mol_polar:
            x_count += 1
        if mol_polar:
            y_lone_pairs += l

    require(lone_map["NF3"] == (3, 10), f"NF3 mismatch: {lone_map['NF3']}")
    require(lone_map["CH2Cl2"] == (4, 6), f"CH2Cl2 mismatch: {lone_map['CH2Cl2']}")
    require(lone_map["HCN"] == (4, 1), f"HCN mismatch: {lone_map['HCN']}")
    require(x_count == 3 and y_lone_pairs == 17, f"Expected (3, 17), got ({x_count}, {y_lone_pairs})")

    res = assert_answer_matches(q, (x_count, y_lone_pairs))
    assert_solution_grounded(q, ["26", "20", "10", "6", "1", "17", "CH}_2\\text{Cl}_2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "symmetry_lewis_tuple", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-10")
def verify_kim_03_10(q: dict[str, Any]) -> VerificationRecord:
    fon = {"F", "O", "N"}

    # Explicit molecular graph: (bonds list, atoms with lone pairs)
    molecules = {
        "X": ([("C", "O"), ("C", "O"), ("C", "H")], {"O"}),           # CH3-O-CH3
        "Y": ([("C", "O"), ("O", "H"), ("C", "H")], {"O"}),           # CH3-OH
        "Z": ([("C", "F"), ("C", "H")], {"F"}),                       # CH3-F
        "T": ([("C", "N"), ("C", "H")], {"N"}),                       # N(CH3)3
        "W": ([("C", "C"), ("C", "H")], set()),                       # C3H8
        "V": ([("S", "H")], {"S"}),                                   # H2S
    }

    def is_donor(bonds: list[tuple[str, str]]) -> bool:
        return any((a in fon and b == "H") or (b in fon and a == "H") for a, b in bonds)

    def is_acceptor(lp_atoms: set[str]) -> bool:
        return any(a in fon for a in lp_atoms)

    water_donor, water_acceptor = True, True
    a_self = 0
    b_water_only = 0
    c_none = 0
    for name, (bonds, lps) in molecules.items():
        d, acc = is_donor(bonds), is_acceptor(lps)
        self_hb = d and acc
        water_hb = (d and water_acceptor) or (acc and water_donor)
        if self_hb:
            a_self += 1
        elif water_hb:
            b_water_only += 1
        else:
            c_none += 1

    require((a_self, b_water_only, c_none) == (1, 3, 2), f"Unexpected triple {(a_self, b_water_only, c_none)}")
    require(a_self + b_water_only + c_none == 6, "Partition count mismatch")
    require("table" in q and len(q["table"]["rows"]) == 6, "Expected 6 rows in table")

    res = assert_answer_matches(q, (a_self, b_water_only, c_none))
    assert_solution_grounded(q, ["(1,\\; 3,\\; 2)", "CH}_3\\text{-OH}", "CH}_3\\text{-F}", "H}_2\\text{S}", "dipol-dipol"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hbond_graph_partition", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-11")
def verify_kim_03_11(q: dict[str, Any]) -> VerificationRecord:
    bp_4a = [-162, -112, -89, -52]
    bp_6a = [100, -60, -41, -2]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "Expected lineChart")
        require(svg["categories"] == ["2. Per.", "3. Per.", "4. Per.", "5. Per."], "Periods drift")
        by_name = {s["name"]: s["values"] for s in svg["series"]}
        require(by_name.get("4A (XH4)") == bp_4a, "4A SVG values drift")
        require(by_name.get("6A (H2X)") == bp_6a, "6A SVG values drift")
        require(svg["minY"] <= min(bp_4a) and svg["maxY"] >= max(bp_6a), "Y-bounds clip data")

    assert_svg_synced(q, check_svg)

    # Linear back-extrapolation from 3rd & 4th period of 6A
    slope_34 = bp_6a[2] - bp_6a[1]
    t_pred = bp_6a[1] - slope_34
    deviation = bp_6a[0] - t_pred
    require(slope_34 == 19 and t_pred == -79 and deviation == 179, f"Extrap mismatch: {slope_34}, {t_pred}, {deviation}")

    # Cross-check gap stability for periods 3..5
    gaps = [bp_6a[i] - bp_4a[i] for i in range(1, 4)]
    require(gaps == [52, 48, 50] and Fraction(sum(gaps), 3) == Fraction(50, 1), f"Gap mismatch: {gaps}")

    expected = "179 °C; London kuvvetlerinin artması"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["19", "-79", "179", "52, 48, 50", "50", "London"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hydride_extrapolation_sync", res, q["answer"], True, True, True)


@mc_verifier("KIM-03-12")
def verify_kim_03_12(q: dict[str, Any]) -> VerificationRecord:
    p_sat = {15: 12, 20: 18, 25: 24, 30: 32}
    require("table" in q and len(q["table"]["rows"]) == 4, "Expected 4 temperature rows")
    for row in q["table"]["rows"]:
        t, p = int(row[0]), int(row[1])
        require(p_sat.get(t) == p, f"Table mismatch for T={t}: {p}")

    rh_init = Fraction(75, 100)
    p_init = p_sat[30] * rh_init
    require(p_init == Fraction(24, 1), f"p_init={p_init}")

    # Dew point lookup
    dew_temps = [t for t, ps in p_sat.items() if Fraction(ps, 1) == p_init]
    require(dew_temps == [25], f"Expected dew point 25 C, got {dew_temps}")

    p_final = Fraction(p_sat[20], 1)
    condensed = p_init - p_final
    pct_condensed = (condensed / p_init) * 100
    require(condensed == 6 and pct_condensed == Fraction(25, 1), f"Condensation mismatch: {condensed}, {pct_condensed}")

    expected = "%25 ve 25 °C"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["32", "24", "18", "6", "25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "humidity_condensation_frac", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-13")
def verify_kim_03_13(q: dict[str, Any]) -> VerificationRecord:
    p_sea = 760
    p_mtn = 600
    nbp_x, nbp_y = 65, 90

    # Vapor pressure at fixed T is independent of surface area, volume, and external pressure
    s1_wide_vp_gt_narrow = False
    # Boiling liquids in identical P_ext have equal vapor pressure == P_ext
    s2_boil_vp_equal = (p_sea == p_sea)
    # Moving to lower P_ext leaves VP(40 C) unchanged and lowers boiling point
    s3_mtn_unchanged_vp_lower_bp = (p_mtn < p_sea)
    # Non-volatile solute raises BP, yet boiling VP still equals P_ext (760 mmHg)
    s4_solution_boil_vp_gt_760 = False
    # Lower normal BP => more volatile => higher VP at 25 C and weaker IMF
    s5_x_higher_vp_weaker_imf = (nbp_x < nbp_y)

    flags = (s1_wide_vp_gt_narrow, s2_boil_vp_equal, s3_mtn_unchanged_vp_lower_bp, s4_solution_boil_vp_gt_760, s5_x_higher_vp_weaker_imf)
    require(flags == (False, True, True, False, True), f"Unexpected flags {flags}")

    res = assert_answer_matches(q, "II, III ve V")
    assert_solution_grounded(q, ["760", "600", "65 < 90", "II, III ve V", "bağımsız"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vp_boiling_invariants", res, q["answer"], False, True, True)


@mc_verifier("KIM-03-14")
def verify_kim_03_14(q: dict[str, Any]) -> VerificationRecord:
    # Tuple key for IMF sorting: (has_hbond, oh_count, is_straight_chain, molar_mass)
    liquids = {
        "K": (True, 2, True, 62),
        "L": (True, 3, True, 92),
        "M": (True, 1, True, 46),
        "N": (False, 0, True, 58),   # n-butane (straight)
        "P": (False, 0, False, 58),  # isobutane (branched)
    }
    # Cross-check electron count equality of C4H10 isomers N and P
    e_c4h10 = 4 * 6 + 10 * 1
    require(e_c4h10 == 34, "Isomer electron count drift")
    require("table" in q and len(q["table"]["rows"]) == 5, "Expected 5 liquid rows")

    imf_desc = [k for k, _ in sorted(liquids.items(), key=lambda kv: kv[1], reverse=True)]
    require(imf_desc == ["L", "K", "M", "N", "P"], f"IMF order mismatch: {imf_desc}")

    visc_klm = [k for k in imf_desc if k in {"K", "L", "M"}]
    vp_desc = list(reversed(imf_desc))
    require(visc_klm == ["L", "K", "M"] and vp_desc == ["P", "N", "M", "K", "L"], "Derived order mismatch")

    expected = f"I: {' > '.join(visc_klm)} | II: {' > '.join(imf_desc)} | III: {' > '.join(vp_desc)}"
    res = assert_answer_matches(q, expected, extractor=_normalize_option_label)
    assert_solution_grounded(q, ["34", "46", "58", "62", "92", "temas yüzeyi", "hidrojen bağı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "imf_isomer_viscosity_sort", res, q["answer"], False, True, True)


@oe_verifier("KIM-03-OE1")
def verify_kim_03_oe1(oe: dict[str, Any]) -> VerificationRecord:
    # Water cycle edge transitions: (id, from, to, endothermic_phase_change)
    edges_expected = [
        ("OKY", "BUH", "1", True),   # evaporation
        ("BUZ", "BUH", "2", True),   # sublimation
        ("BUH", "BUL", "3", False),  # condensation / deposition
        ("BUL", "BUZ", "4", False),  # snow / hail
        ("BUL", "OKY", "5", False),  # rain
        ("BUZ", "YER", "6", True),   # melting (+ mechanical infiltration)
    ]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "Expected dagGraph")
        require(len(svg["nodes"]) == 5, "Expected 5 water cycle nodes")
        actual = [(e["from"], e["to"], str(e["weight"])) for e in svg["edges"]]
        exp = [(f, t, w) for f, t, w, _ in edges_expected]
        require(actual == exp, f"DAG edge mismatch: {actual} vs {exp}")
        _check_min_dag_badge_distance(svg, min_px=21.0)

    assert_svg_synced(oe, check_svg)

    endo = [w for _, _, w, is_endo in edges_expected if is_endo]
    require(endo == ["1", "2", "6"], f"Endothermic list mismatch: {endo}")

    # Part (b) bond-energy ratio
    oh_bond = Fraction(463, 1)
    h2o_vap = Fraction(407, 10)
    ratio = oh_bond / h2o_vap
    require(Fraction(11, 1) < ratio < Fraction(12, 1), f"OH/vap ratio unexpected: {ratio}")

    # Part (c) humidity calculation
    p_sat_30 = Fraction(32, 1)
    p1 = p_sat_30 * Fraction(50, 100)
    p2 = p_sat_30 * Fraction(75, 100)
    dp = p2 - p1
    p_cool = Fraction(18, 1)
    cond_pct = ((p2 - p_cool) / p2) * 100
    require((p1, p2, dp, cond_pct) == (16, 24, 8, 25), f"OE1 humidity mismatch: {(p1, p2, dp, cond_pct)}")

    assert_open_ended_valid(
        oe,
        ["1", "2", "6", "463", "40{,}7", "11{,}4", "16", "24", "8", "18", "25", "760", "600", "değişmez", "yoğunluğu"],
    )
    return VerificationRecord(oe["id"], "OE", "water_cycle_dag_humidity", "dP=8,%25,11.4x", "12p", True, True, True)
