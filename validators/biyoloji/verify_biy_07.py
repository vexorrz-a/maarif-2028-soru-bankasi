"""Strict independent Python verifiers for Biyoloji Tema 07 (BIY-07).

Enerji III: Besin Metabolizması ve İnsanda Sindirim Sistemi.
Every MC question (BIY-07-01 .. BIY-07-12) and ODSGM Open-Ended scenario
(BIY-07-OE1) is independently solved and verified with zero bare asserts.
"""

from __future__ import annotations

from collections import deque
from fractions import Fraction
import re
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


def _extract_pair_area_time(raw: str) -> tuple[Fraction, Fraction]:
    s = raw.replace("$", "").replace("\\text{", "").replace("}", "").replace("{,}", ".")
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    require(len(nums) == 2, f"Expected exactly 2 numbers in option {raw!r}, got {nums}")
    return (Fraction(nums[0]), Fraction(nums[1]))


def _hydrolysis_balance(items: list[tuple[str, Fraction, int]]) -> dict[str, Fraction]:
    """Compute exact broken bonds/water and building-block moles from (kind, mol, unit_len)."""
    water = Fraction(0)
    monomers = Fraction(0)
    for kind, mol, n in items:
        if kind == "disaccharide":
            require(n == 2, "Disaccharide must have 2 monomers")
            water += mol * 1
            monomers += mol * 2
        elif kind == "triglyceride":
            require(n == 4, "Triglyceride yields 3 fatty acids + 1 glycerol")
            water += mol * 3
            monomers += mol * 4
        elif kind == "polypeptide":
            require(n >= 2, "Polypeptide must have >= 2 amino acids")
            water += mol * (n - 1)
            monomers += mol * n
        else:
            raise ValueError(f"Unknown substrate kind: {kind}")
    return {"water_mol": water, "building_blocks_mol": monomers}


@mc_verifier("BIY-07-01")
def verify_biy_07_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    res_bal = _hydrolysis_balance([
        ("disaccharide", Fraction(2), 2),
        ("triglyceride", Fraction(1), 4),
        ("polypeptide", Fraction(1), 5),
    ])
    # Dual cross-check by explicit bond summation
    h2o_direct = 2 * 1 + 1 * 3 + (5 - 1)
    monomer_direct = 2 * 2 + (3 + 1) + 5
    require(res_bal["water_mol"] == Fraction(h2o_direct), "Water balance mismatch")
    require(res_bal["building_blocks_mol"] == Fraction(monomer_direct), "Monomer balance mismatch")

    axioms = {
        "extracellular_atp_used": False,
        "emulsification_breaks_ester_bonds": False,
    }
    truths = {
        "I": res_bal["water_mol"] == 9,
        "II": not axioms["extracellular_atp_used"],
        "III": res_bal["building_blocks_mol"] == 13,
        "IV": axioms["emulsification_breaks_ester_bonds"],
    }
    require(truths == {"I": True, "II": True, "III": True, "IV": False}, f"Unexpected truths: {truths}")
    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, [9, 13, "ATP", "emülsifikasyon"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hydrolysis_axiom_balance", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-02")
def verify_biy_07_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    organs = {
        "K": {"mech": False, "secretes_amylase": True, "substrate": {"starch", "glycogen"}},
        "L": {"secretes_hcl": True, "secretes_pepsinogen": True, "starts_protein": True, "starts_carb": False, "starts_lipid": False},
        "M": {"produces_bile": True, "produces_lipase": False, "duct": "koledok"},
        "N": {"duct": "wirsung", "secretes_bicarbonate": True, "enzymes_for": {"carb", "protein", "lipid"}},
    }
    truths = {
        "K": (not organs["K"]["mech"]) and organs["K"]["secretes_amylase"] and organs["K"]["substrate"] == {"starch", "glycogen"},
        "L": organs["L"]["secretes_hcl"] and organs["L"]["secretes_pepsinogen"] and organs["L"]["starts_protein"] and (not organs["L"]["starts_carb"]) and (not organs["L"]["starts_lipid"]),
        "M": organs["M"]["produces_lipase"] and organs["M"]["duct"] == "koledok",
        "N": organs["N"]["duct"] == "wirsung" and organs["N"]["secretes_bicarbonate"] and organs["N"]["enzymes_for"] == {"carb", "protein", "lipid"},
    }
    require(truths == {"K": True, "L": True, "M": False, "N": True}, f"Organ truth mismatch: {truths}")
    # Cross-check table rows match verified entities
    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 4, f"Expected 4 rows in organ table, got {len(rows)}")
    require("Lipaz" in rows[2][1] and "Karaciğer" in rows[2][0], "Table row M drift")

    res = assert_answer_matches(q, "K, L ve N")
    assert_solution_grounded(q, ["amilaz", "pepsinojen", "koledok", "Wirsung", "K, L ve N"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "organ_secretion_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-03")
def verify_biy_07_03(q: dict[str, Any]) -> VerificationRecord:
    expected_curves = {
        "Pepsin": [(0.5, 10), (1.0, 45), (1.5, 85), (2.0, 100), (2.5, 85), (3.0, 50), (3.5, 22), (4.0, 8), (4.5, 0)],
        "Amilaz": [(4.5, 0), (5.0, 18), (5.5, 48), (6.0, 75), (6.5, 92), (7.0, 100), (7.5, 90), (8.0, 68), (8.5, 40), (9.0, 15), (9.5, 0)],
        "Tripsin": [(5.5, 0), (6.0, 12), (6.5, 35), (7.0, 60), (7.5, 82), (8.0, 95), (8.5, 100), (9.0, 88), (9.5, 65), (10.0, 38), (10.5, 14), (11.0, 0)],
    }

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot SVG")
        polys = {p["label"]: [(float(x), float(y)) for x, y in p["points"]] for p in svg["polylines"]}
        require(set(polys.keys()) == set(expected_curves.keys()), f"Curve labels mismatch: {polys.keys()}")
        for name, exp_pts in expected_curves.items():
            require(polys[name] == [(float(x), float(y)) for x, y in exp_pts], f"SVG curve drift in {name}")
            # Verify unimodality and single peak at 100%
            ys = [y for _, y in polys[name]]
            peak_idx = ys.index(100.0)
            require(all(ys[i] <= ys[i + 1] for i in range(peak_idx)), f"{name} not non-decreasing before peak")
            require(all(ys[i] >= ys[i + 1] for i in range(peak_idx, len(ys) - 1)), f"{name} not non-increasing after peak")

    assert_svg_synced(q, _check_svg)

    curve_map = {k: dict(v) for k, v in expected_curves.items()}
    candidates = [6.5, 7.0, 7.5, 8.0, 8.5]
    valid = []
    for ph in candidates:
        pep = curve_map["Pepsin"].get(ph, 0)
        ami = curve_map["Amilaz"].get(ph, 0)
        tri = curve_map["Tripsin"].get(ph, 0)
        if pep == 0 and ami >= 60 and tri >= 60:
            valid.append((ami + tri, ph))

    require(len(valid) == 3, f"Expected 3 valid pH values, got {valid}")
    valid.sort(reverse=True)
    best_sum, best_ph = valid[0]
    require(best_sum == 172 and best_ph == 7.5, f"Unexpected optimum: {valid}")
    require(valid[1][0] == 163 and valid[2][0] == 160, f"Unexpected runner-up sums: {valid}")

    res = assert_answer_matches(q, Fraction(15, 2))
    assert_solution_grounded(q, [160, 172, 163, "7{,}5", 86])
    return VerificationRecord(q["id"], f"B{q['tier']}", "enzyme_ph_curve_argmax", res, q["answer"], True, True, True)


@mc_verifier("BIY-07-04")
def verify_biy_07_04(q: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["Tüp 1 (Su)", "Tüp 2 (Safra)", "Tüp 3 (Lipaz)", "Tüp 4 (S+L)"]
    expected_dig = [0, 0, 36, 84]
    expected_rem = [100, 100, 64, 16]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart SVG")
        require(svg["categories"] == expected_cats, f"Bar categories drift: {svg['categories']}")
        s_map = {s["name"]: s["values"] for s in svg["series"]}
        require(s_map.get("Sindirilen") == expected_dig, f"Digested values drift: {s_map}")
        require(s_map.get("Kalan Yağ") == expected_rem, f"Remaining values drift: {s_map}")
        for d, r in zip(expected_dig, expected_rem):
            require(d + r == 100, "Mass conservation violated in test tube")

    assert_svg_synced(q, _check_svg)

    ratio = Fraction(expected_dig[3], expected_dig[2])
    require(ratio == Fraction(7, 3), f"Unexpected digestion ratio: {ratio}")

    # Higher fatty acid production -> strictly lower pH
    # Tube 1, 2: 0 fatty acids (highest pH); Tube 3: medium; Tube 4: lowest pH
    lowest_ph_tube = max(range(4), key=lambda i: expected_dig[i]) + 1
    highest_ph_tubes = {i + 1 for i in range(4) if expected_dig[i] == 0}
    truths = {
        "I": expected_dig[1] == 0,
        "II": ratio == Fraction(7, 3),
        "III": (lowest_ph_tube == 1) and (4 in highest_ph_tubes),
        "IV": expected_dig[1] > 0,
    }
    require(truths == {"I": True, "II": True, "III": False, "IV": False}, f"Unexpected truths: {truths}")

    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["\\frac{84}{36}", "\\frac{7}{3}", "100", "Tüp 4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grouped_bar_lipid_experiment", res, q["answer"], True, True, True)


@mc_verifier("BIY-07-05")
def verify_biy_07_05(q: dict[str, Any]) -> VerificationRecord:
    pi_val = Fraction(3)
    r_cm = Fraction(2)
    l_cm = Fraction(500)
    a0_cm2 = 2 * pi_val * r_cm * l_cm
    a0_m2 = a0_cm2 / Fraction(10000)
    k1, k2, k3 = Fraction(3), Fraction(10), Fraction(20)
    a_healthy_m2 = a0_m2 * k1 * k2 * k3

    # Dual calculation for mucosal damage
    villus_rem = Fraction(1) - Fraction(40, 100)
    micro_rem = Fraction(1) - Fraction(25, 100)
    a_damaged_m2 = a_healthy_m2 * villus_rem * micro_rem
    a_damaged_direct = a0_m2 * k1 * (k2 * villus_rem) * (k3 * micro_rem)

    require(a0_m2 == Fraction(3, 5), f"Unexpected A0: {a0_m2}")
    require(a_healthy_m2 == Fraction(360), f"Unexpected healthy area: {a_healthy_m2}")
    require(a_damaged_m2 == a_damaged_direct == Fraction(162), f"Damaged area mismatch: {a_damaged_m2}")
    # Verify common misconception distractors are distinct
    lost_area = a_healthy_m2 - a_damaged_m2
    additive_err = a_healthy_m2 * (Fraction(1) - Fraction(65, 100))
    require(lost_area == 198 and additive_err == 126, "Distractor math drift")

    res = assert_answer_matches(q, a_damaged_m2)
    assert_solution_grounded(q, [6000, "0{,}6", 360, "0{,}45", 162, 198])
    return VerificationRecord(q["id"], f"B{q['tier']}", "villus_surface_area_model", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-06")
def verify_biy_07_06(q: dict[str, Any]) -> VerificationRecord:
    expected_edges = {
        ("V", "X"), ("X", "KTD"), ("KTD", "KC"), ("KC", "Y"), ("Y", "K"),
        ("V", "Z"), ("Z", "PS"), ("PS", "GL"), ("GL", "T"), ("T", "K"),
    }

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "Expected dagGraph SVG")
        nodes = {n["id"]: n for n in svg["nodes"]}
        require({"V", "X", "KTD", "KC", "Y", "Z", "PS", "GL", "T", "K"} == set(nodes.keys()), "Node IDs mismatch")
        require(nodes["KTD"]["label"] == "Kapı TD" and nodes["KC"]["label"] == "Karaciğer", "Blood labels drift")
        require(nodes["PS"]["label"] == "Peke S." and nodes["GL"]["label"] == "Göğüs L.", "Lymph labels drift")
        edges = {(e["from"], e["to"]) for e in svg["edges"]}
        require(edges == expected_edges, f"DAG edges mismatch: {edges}")

        # Verify horizontal pill gaps do not overlap
        for row_y in (36, 140):
            row = sorted([n for n in svg["nodes"] if n["y"] == row_y], key=lambda item: item["x"])
            for i in range(len(row) - 1):
                a, b = row[i], row[i + 1]
                ra = a.get("rx", svg.get("nodeRadius", 14))
                rb = b.get("rx", svg.get("nodeRadius", 14))
                gap = (b["x"] - rb) - (a["x"] + ra)
                require(gap >= 14, f"DAG node overlap risk between {a['id']} and {b['id']}: gap={gap}")

    assert_svg_synced(q, _check_svg)

    # Trace both paths via BFS
    adj: dict[str, list[str]] = {}
    for u, v in expected_edges:
        adj.setdefault(u, []).append(v)

    def _bfs_path(start: str, via: str, goal: str) -> list[str]:
        dq = deque([[start]])
        while dq:
            path = dq.popleft()
            if path[-1] == goal and via in path:
                return path
            for nxt in adj.get(path[-1], []):
                if nxt not in path:
                    dq.append(path + [nxt])
        raise ValueError("Path not found")

    blood_path = _bfs_path("V", "KC", "K")
    lymph_path = _bfs_path("V", "PS", "K")
    require(blood_path == ["V", "X", "KTD", "KC", "Y", "K"], f"Blood path drift: {blood_path}")
    require(lymph_path == ["V", "Z", "PS", "GL", "T", "K"], f"Lymph path drift: {lymph_path}")

    common_after_start = set(blood_path[1:]) & set(lymph_path[1:])
    require(common_after_start == {"K"}, f"First meeting node should be only K, got {common_after_start}")

    transport = {
        "glucose": "blood",
        "amino_acid": "blood",
        "vit_B": "blood",
        "short_chain_fa": "blood",
        "long_chain_fa": "lymph_chylomicron",
        "vit_K": "lymph_chylomicron",
    }
    truths = {
        "I": all(transport[m] == "blood" for m in ("glucose", "amino_acid", "vit_B")) and ("PS" not in blood_path),
        "II": transport["long_chain_fa"] == "lymph_chylomicron",
        "III": common_after_start == {"K"} and transport["vit_K"] != transport["glucose"],
        "IV": transport["short_chain_fa"] == "lymph_chylomicron" and transport["vit_B"] == "lymph_chylomicron",
    }
    require(truths == {"I": True, "II": True, "III": True, "IV": False}, f"Unexpected truths: {truths}")

    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["şilomikron", "ekzositozla", "sağ kulakçığında", "Kısa zincirli"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_absorption_pathway_bfs", res, q["answer"], True, True, True)


@mc_verifier("BIY-07-07")
def verify_biy_07_07(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _simulate_setup(setup: str) -> dict[str, bool]:
        if setup == "P":  # Wirsung ligated, blood intact, fatty meal given
            return {"bicarb_and_lipase_in_duodenum": False, "cck_contracts_gallbladder": True}
        if setup == "R":  # Acidic chyme blocked from duodenum
            return {"secretin_decreases": True, "pancreatic_bicarb_suppressed": True}
        if setup == "S":  # IV secretin only
            return {"bicarb_increases": True, "bile_production_increases": True, "gastric_secretion_suppressed": True}
        if setup == "T":  # Gastrin injected into stomach lumen (not blood)
            # Peptide hormone digested by pepsin and cannot signal via blood
            return {"reaches_blood_receptors_intact": False, "maximizes_hcl": False}
        raise ValueError(setup)

    p, r, s, t = (_simulate_setup(k) for k in ("P", "R", "S", "T"))
    truths = {
        "P": (not p["bicarb_and_lipase_in_duodenum"]) and p["cck_contracts_gallbladder"],
        "R": r["secretin_decreases"] and r["pancreatic_bicarb_suppressed"],
        "S": s["bicarb_increases"] and s["bile_production_increases"] and s["gastric_secretion_suppressed"],
        "T": t["maximizes_hcl"],
    }
    require(truths == {"P": True, "R": True, "S": True, "T": False}, f"Hormone experiment drift: {truths}")

    res = assert_answer_matches(q, "P, R ve S")
    assert_solution_grounded(q, ["Wirsung", "sekretin", "bikarbonat", "pepsinle", "P, R ve S"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hormone_causal_experiment", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-08")
def verify_biy_07_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _classify(ph: float, starch: int, protein: int, fat: int, droplet_um: int) -> str:
        if ph >= 7.5 and starch >= 85 and protein >= 80 and fat >= 85 and droplet_um <= 5:
            return "Kontrol"
        if ph >= 7.5 and starch >= 85 and protein >= 80 and fat < 50 and droplet_um >= 20:
            return "Koledok kanalı tıkanıklığı"
        if ph < 6.0 and starch < 40 and fat < 30 and droplet_um <= 5:
            return "Wirsung kanalı tıkanıklığı"
        if ph >= 7.5 and starch >= 85 and fat >= 80 and protein < 45 and droplet_um <= 5:
            return "Enterokinaz eksikliği"
        return "Bilinmeyen"

    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 4, f"Expected 4 patient rows, got {len(rows)}")
    classified = {}
    for row in rows:
        name = row[0]
        ph = float(row[1].replace(",", "."))
        starch, protein, fat, diam = int(row[2]), int(row[3]), int(row[4]), int(row[5])
        classified[name] = _classify(ph, starch, protein, fat, diam)

    expected_diag = {
        "Kontrol": "Kontrol",
        "X": "Koledok kanalı tıkanıklığı",
        "Y": "Wirsung kanalı tıkanıklığı",
        "Z": "Enterokinaz eksikliği",
    }
    require(classified == expected_diag, f"Diagnostic classification mismatch: {classified}")
    expected_str = f"{classified['X']}, {classified['Y']}, {classified['Z']}"
    res = assert_answer_matches(q, expected_str)
    assert_solution_grounded(q, ["45", "5{,}2", "28", "koledok", "Wirsung", "enterokinaz"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "differential_diagnosis_table", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-09")
def verify_biy_07_09(q: dict[str, Any]) -> VerificationRecord:
    n_maltose, ma_maltose = Fraction(1, 2), Fraction(342)
    n_trigly, ma_trigly = Fraction(1, 5), Fraction(880)
    n_hexa, ma_hexa = Fraction(1, 10), Fraction(750)
    ma_h2o = Fraction(18)

    # Blood pathway: maltose -> glucose, hexapeptide -> amino acids
    w_maltose = n_maltose * 1 * ma_h2o
    w_hexa = n_hexa * (6 - 1) * ma_h2o
    w_trigly = n_trigly * 3 * ma_h2o

    m_glucose = n_maltose * ma_maltose + w_maltose
    m_aa = n_hexa * ma_hexa + w_hexa
    m_lipid_products = n_trigly * ma_trigly + w_trigly

    # Dual cross-check: glucose molar mass = 180 g/mol, 1.0 mol formed
    require(m_glucose == Fraction(180) and (n_maltose * 2 * 180) == Fraction(180), "Glucose mass check failed")
    require(m_aa == Fraction(84), f"Amino acid mass unexpected: {m_aa}")
    blood_total = m_glucose + m_aa
    require(blood_total == Fraction(264), f"Blood pathway mass unexpected: {blood_total}")
    grand_total = blood_total + m_lipid_products
    require(grand_total == Fraction(4508, 10), f"Total product mass unexpected: {grand_total}")
    # Verify distractors
    require((n_maltose * ma_maltose + n_hexa * ma_hexa) == 246, "No-water distractor drift")
    require(Fraction(246) + (w_maltose + w_hexa + w_trigly) == Fraction(2748, 10), "Extra-water distractor drift")

    res = assert_answer_matches(q, blood_total)
    assert_solution_grounded(q, [171, 75, 180, 84, 264, "450{,}8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "molar_hydrolysis_mass_balance", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-10")
def verify_biy_07_10(q: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["0 dk", "30 dk", "60 dk", "90 dk", "120 dk", "150 dk"]
    expected_series = {
        "Gastrin": [32, 92, 58, 32, 20, 16],
        "CCK": [14, 20, 42, 72, 44, 14],
        "Sekretin": [22, 34, 78, 96, 62, 28],
    }

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "Expected lineChart SVG")
        require(svg["categories"] == expected_cats, f"Categories drift: {svg['categories']}")
        got = {s["name"]: s["values"] for s in svg["series"]}
        require(got == expected_series, f"Line chart series drift: {got}")

        # Verify zero label overlap in rendered pixel coordinate space
        H = float(svg.get("height", 185))
        padT, padB = 34.0, 32.0
        chartH = H - padT - padB
        minY, maxY = float(svg.get("minY", 0)), float(svg["maxY"])
        for ti in range(len(expected_cats)):
            label_ys = []
            for si, ser in enumerate(svg["series"]):
                val = float(ser["values"][ti])
                py = padT + chartH - ((val - minY) / (maxY - minY)) * chartH
                dy = -9.0 if si % 2 == 0 else 11.0
                ly = py + dy
                require(24.0 <= ly <= H - padB - 6.0, f"Label clipped at {expected_cats[ti]} for {ser['name']}: ly={ly:.1f}")
                label_ys.append((ser["name"], ly))
            for i in range(len(label_ys)):
                for j in range(i + 1, len(label_ys)):
                    dist = abs(label_ys[i][1] - label_ys[j][1])
                    require(dist >= 12.0, f"Label collision at {expected_cats[ti]} between {label_ys[i]} and {label_ys[j]}: {dist:.1f}px")

    assert_svg_synced(q, _check_svg)

    d_gastrin = expected_series["Gastrin"][3] - expected_series["Gastrin"][1]
    d_sekretin = expected_series["Sekretin"][3] - expected_series["Sekretin"][1]
    d_cck = expected_series["CCK"][3] - expected_series["CCK"][1]
    require((d_gastrin, d_sekretin, d_cck) == (-60, 62, 52), f"Unexpected deltas: {(d_gastrin, d_sekretin, d_cck)}")
    require(expected_series["Gastrin"].index(max(expected_series["Gastrin"])) == 1, "Gastrin must peak at 30 dk")
    require(expected_series["CCK"].index(max(expected_series["CCK"])) == 3, "CCK must peak at 90 dk")
    require(expected_series["Sekretin"].index(max(expected_series["Sekretin"])) == 3, "Sekretin must peak at 90 dk")

    target_opt = "30. dakikadan 90. dakikaya gidilirken gastrinin değişimi -60 birim, sekretininki +62 birim ve CCK'nınki +52 birimdir."
    res = assert_answer_matches(q, target_opt)
    assert_solution_grounded(q, ["-60", "+62", "+52", "92", "96", "72"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hormone_line_chart_delta", res, q["answer"], True, True, True)


@mc_verifier("BIY-07-11")
def verify_biy_07_11(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _simulate_tube(substrate: str, enzymes: set[str], ph: float, active_temp: bool, activator: bool) -> str:
        if not active_temp:
            return "none"
        if substrate == "starch":
            if "amylase" in enzymes and 5.0 <= ph <= 8.5:
                if "maltase" in enzymes and 6.0 <= ph <= 8.5:
                    return "monomer"
                return "partial"
            return "none"
        if substrate == "protein":
            if "pepsinogen" in enzymes and ph <= 3.5:
                return "partial"
            if "trypsinogen" in enzymes and activator and 6.5 <= ph <= 9.5:
                if "peptidase" in enzymes:
                    return "monomer"
                return "partial"
            return "none"
        raise ValueError(substrate)

    tubes = {
        "I": _simulate_tube("starch", {"amylase"}, 7.0, True, False),
        "II": _simulate_tube("protein", {"pepsinogen"}, 7.0, True, False),
        "III": _simulate_tube("protein", {"trypsinogen"}, 8.0, True, False),
        "IV": _simulate_tube("protein", {"trypsinogen"}, 8.0, True, True),
        # 0 C causes reversible pausing, not denaturation; resumed at 37 C
        "V": _simulate_tube("starch", {"amylase", "maltase"}, 7.0, True, False),
    }
    none_set = {k for k, v in tubes.items() if v == "none"}
    partial_set = {k for k, v in tubes.items() if v == "partial"}
    monomer_set = {k for k, v in tubes.items() if v == "monomer"}
    require(none_set == {"II", "III"} and partial_set == {"I", "IV"} and monomer_set == {"V"}, f"Tube classification drift: {tubes}")

    res = assert_answer_matches(q, "({II, III}, {I, IV}, {V})")
    assert_solution_grounded(q, ["maltoz", "enterokinaz", "denatüre etmez", "({II, III}, {I, IV}, {V})"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "proenzyme_tube_simulator", res, q["answer"], False, True, True)


@mc_verifier("BIY-07-12")
def verify_biy_07_12(q: dict[str, Any]) -> VerificationRecord:
    R = Fraction(8)
    r = Fraction(1)
    oil_mass = Fraction(24)
    t_initial = Fraction(96)
    v_max = Fraction(3, 2)  # 1.5 mg/dk

    n_droplets = (R / r) ** 3
    area_ratio = (n_droplets * (r ** 2)) / (R ** 2)
    require(n_droplets == 512 and area_ratio == 8, f"Sphere geometry mismatch: N={n_droplets}, ratio={area_ratio}")

    base_rate = oil_mass / t_initial
    theoretical_rate = base_rate * area_ratio
    effective_rate = min(theoretical_rate, v_max)
    require(base_rate == Fraction(1, 4) and theoretical_rate == Fraction(2) and effective_rate == Fraction(3, 2), "Rate calc drift")

    t_actual = oil_mass / effective_rate
    t_naive = oil_mass / theoretical_rate
    require(t_actual == 16 and t_naive == 12, f"Time calc drift: actual={t_actual}, naive={t_naive}")

    res = assert_answer_matches(q, (area_ratio, t_actual), extractor=_extract_pair_area_time)
    assert_solution_grounded(q, [512, 8, "0{,}25", "2{,}0", "1{,}5", 16])
    return VerificationRecord(q["id"], f"B{q['tier']}", "emulsification_vmax_kinetics", res, q["answer"], False, True, True)


@oe_verifier("BIY-07-OE1")
def verify_biy_07_oe1(oe: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["Amilaz(P)", "Lipaz(P)", "Tripsin", "Maltaz"]
    ctrl_vals = [96, 90, 95, 92]
    supp_vals = [12, 9, 5, 23]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart in OE1")
        require(svg["categories"] == expected_cats, f"OE1 categories drift: {svg['categories']}")
        s_map = {s["name"]: s["values"] for s in svg["series"]}
        require(s_map.get("pH=8,0 (Kontrol)") == ctrl_vals, f"OE1 control values drift: {s_map}")
        require(s_map.get("pH=4,5 (Baskılı)") == supp_vals, f"OE1 suppressed values drift: {s_map}")

    assert_svg_synced(oe, _check_svg)

    bal = _hydrolysis_balance([
        ("disaccharide", Fraction(1, 5), 2),   # 0.2 mol sucrose
        ("triglyceride", Fraction(1, 10), 4),  # 0.1 mol triglyceride
        ("polypeptide", Fraction(1, 10), 8),   # 0.1 mol octapeptide
    ])
    require(bal["water_mol"] == Fraction(6, 5), f"OE1 water mol drift: {bal}")
    require(bal["building_blocks_mol"] == Fraction(8, 5), f"OE1 building blocks drift: {bal}")
    water_mass_g = bal["water_mol"] * Fraction(18)
    init_mass_g = Fraction(1, 5) * 342 + Fraction(1, 10) * 880 + Fraction(1, 10) * 970
    prod_mass_g = init_mass_g + water_mass_g
    require(water_mass_g == Fraction(216, 10) and prod_mass_g == Fraction(275), f"OE1 mass drift: {water_mass_g}, {prod_mass_g}")

    lipase_drop_pct = Fraction(ctrl_vals[1] - supp_vals[1], ctrl_vals[1]) * 100
    amylase_drop_pct = Fraction(ctrl_vals[0] - supp_vals[0], ctrl_vals[0]) * 100
    maltase_drop_pct = Fraction(ctrl_vals[3] - supp_vals[3], ctrl_vals[3]) * 100
    require(lipase_drop_pct == 90, f"Lipase drop mismatch: {lipase_drop_pct}")
    require(amylase_drop_pct == Fraction(175, 2) and maltase_drop_pct == 75, "Secondary drop checks failed")

    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution shorter than 220 chars")
    assert_open_ended_valid(oe, ["1,2 mol", "21,6 g", "275 g", "1,6 mol", "sekretin", "%90", "şilomikron", "sağ kulakçığında"])
    return VerificationRecord(oe["id"], "OE", "oe_stoich_bar_pathway_hormone", "1.2mol/21.6g/%90", "12p", True, True, True)
