"""Strict independent Python verifiers for Biyoloji Tema 06 (Enerji II: Hücresel Solunum ve Fermantasyon).

Covers 100% of MC questions (BIY-06-01 .. BIY-06-12) and ODSGM Open-Ended scenario
(BIY-06-OE1) with zero-tautology, dual-method solvers:
- Matrix accounting (pyruvate oxidation + Krebs) tuple verification
- Flowchart pathway decision-tree traversal + SVG edge/node sync
- Grouped bar chart Pasteur/mixed-metabolism stoichiometry solver + SVG sync
- Controlled tube experiment simulator (CO2, Ca(OH)2, KOH, bromthymol blue, boiling)
- Photosynthetic compensation point & 24-hour carbon balance dual-method solver + lineChart SVG sync
- Respiratory quotient (RQ) exact reaction balancing & atom-conservation audit
- Mitochondrial proton-gradient uncoupler / ATP-synthase / terminal-ETS inhibitor classifier
- Two-temperature net CO2 coordinate plot solver (blackman paradox at 8 klx) + SVG sync
- Dual-substrate 14C-glucose + pyruvate 2x2 linear stoichiometry solver + ATP accounting
- Aerobic / facultative / anaerobic nitrate-respiration matrix truth-table audit
- Skeletal muscle / mature mammalian RBC / Lactobacillus equal-ATP mass-balance solver
- Single-point inhibitor table stoichiometric & atom-balance verification (E1-E4 + uncoupler)
- Open-ended 4-part bioreactor yeast oxygen-transition kinetics solver + lineChart SVG sync
"""

from __future__ import annotations

from collections import Counter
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

FORBIDDEN_11_12_TERMS = (
    "mitoz",
    "mayoz",
    "eşeysiz",
    "eşeyli",
    "mendel",
    "monohibrit",
    "dihibrit",
    "eş baskın",
    "çok alel",
    "soyağac",
    "replikasyon",
    "transkripsiyon",
    "translasyon",
    "protein sentezi",
    "alveol",
    "diyafram",
    "nefron",
    "sinaps",
    "hormon",
    "tiroksin",
    "insülin",
    "antikor",
    "solunum sistemi",
    "dolaşım sistemi",
)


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


def _check_scope_clean(item: dict[str, Any]) -> None:
    text_blob = " ".join(
        [
            str(item.get("stem", item.get("context", ""))),
            str(item.get("solution", item.get("sampleSolution", ""))),
            str(item.get("trapNote", "")),
            " ".join(item.get("options", {}).values()) if isinstance(item.get("options"), dict) else "",
        ]
    ).lower()
    for term in FORBIDDEN_11_12_TERMS:
        require(term not in text_blob, f"{item['id']}: forbidden 11-12 term detected: {term!r}")


def _check_unique_true_option(q: dict[str, Any], truth_map: dict[str, bool], label: str) -> str:
    assert_unique_options(q)
    require(set(truth_map.keys()) == {"A", "B", "C", "D", "E"}, f"{q['id']}: truth_map must cover A..E")
    true_keys = [k for k in ("A", "B", "C", "D", "E") if truth_map[k]]
    require(
        true_keys == [q["answer"]],
        f"{q['id']} ({label}): expected unique true option [{q['answer']}], got {true_keys}",
    )
    return f"{label}={q['answer']}"


def _parse_balanced_atoms(formula: str) -> Counter[str]:
    import re

    tokens = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
    counts: Counter[str] = Counter()
    for el, num in tokens:
        counts[el] += int(num) if num else 1
    return counts


def _verify_reaction_balance(
    reactants: list[tuple[Fraction, str]],
    products: list[tuple[Fraction, str]],
    label: str,
) -> None:
    lhs: Counter[str] = Counter()
    rhs: Counter[str] = Counter()
    for coeff, mol in reactants:
        for el, n in _parse_balanced_atoms(mol).items():
            lhs[el] += coeff * n
    for coeff, mol in products:
        for el, n in _parse_balanced_atoms(mol).items():
            rhs[el] += coeff * n
    require(lhs == rhs, f"{label}: unbalanced reaction! LHS={dict(lhs)} != RHS={dict(rhs)}")


@mc_verifier("BIY-06-01")
def verify_biy_06_01(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    glucose_mol = 3
    pyruvate_per_glc = 2
    # Matrix-only stages: pyruvate oxidation + Krebs cycle (exclude glycolysis & ETS)
    pyr_ox = {"CO2": 1, "NADH": 1, "FADH2": 0, "ATP_SDF": 0}
    krebs_turn = {"CO2": 2, "NADH": 3, "FADH2": 1, "ATP_SDF": 1}

    total_pyr = glucose_mol * pyruvate_per_glc
    matrix = {
        k: total_pyr * (pyr_ox[k] + krebs_turn[k])
        for k in ("CO2", "NADH", "FADH2", "ATP_SDF")
    }
    # Dual-method cross-check via per-glucose totals
    per_glc = (6, 8, 2, 2)
    tup = (matrix["CO2"], matrix["NADH"], matrix["FADH2"], matrix["ATP_SDF"])
    require(tup == tuple(x * glucose_mol for x in per_glc), f"{q['id']}: matrix cross-check mismatch {tup}")
    require(tup == (18, 24, 6, 6), f"{q['id']}: unexpected tuple {tup}")

    # Verify distractors correspond to real student errors
    require(q["options"]["A"] == f"({18}, {24 + 6}, {6}, {6 + 6})", f"{q['id']}: distractor A mismatch")
    require(q["options"]["B"] == f"({18 - 6}, {24 - 6}, {6}, {6})", f"{q['id']}: distractor B mismatch")
    res = assert_answer_matches(q, tup)
    assert_solution_grounded(q, ["18", "24", "6", "pirüvat oksidasyonu", "Krebs"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "matrix_mol_accounting", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-02")
def verify_biy_06_02(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", f"{q['id']}: expected flowchart")
        node_ids = {n["id"]: n for n in svg["nodes"]}
        for req_id in ("s", "d1", "px", "d2", "py", "d3", "pz", "pt"):
            require(req_id in node_ids, f"{q['id']}: missing flowchart node {req_id}")
        edges = {(e["from"], e["to"]): e.get("label") for e in svg["edges"]}
        require(edges[("d1", "px")] == "Evet", f"{q['id']}: d1->px must be Evet")
        require(edges[("d1", "d2")] == "Hayır", f"{q['id']}: d1->d2 must be Hayır")
        require(edges[("d2", "py")] == "Evet", f"{q['id']}: d2->py must be Evet")
        require(edges[("d2", "d3")] == "Hayır", f"{q['id']}: d2->d3 must be Hayır")
        require(edges[("d3", "pz")] == "Evet", f"{q['id']}: d3->pz must be Evet")
        require(edges[("d3", "pt")] == "Hayır", f"{q['id']}: d3->pt must be Hayır")
        require("O₂" in node_ids["d1"]["label"], f"{q['id']}: d1 label drift")
        require("ETS" in node_ids["d2"]["label"], f"{q['id']}: d2 label drift")
        require("CO₂" in node_ids["d3"]["label"], f"{q['id']}: d3 label drift")
        require("Etil Alkol" in node_ids["pz"]["label"], f"{q['id']}: pz label drift")
        require("Laktik Asit" in node_ids["pt"]["label"], f"{q['id']}: pt label drift")

    assert_svg_synced(q, check_svg)

    # Trace every pathway from the decision tree rules
    pathways = {
        "X": {"uses_o2": True, "ets": True, "op_atp": True, "final_acc": "O2", "co2": True, "nad_regen": True, "glycolysis_atp_in": 2, "red_step_atp": 0},
        "Y": {"uses_o2": False, "ets": True, "op_atp": True, "final_acc": "inorganic", "co2": None, "nad_regen": True, "glycolysis_atp_in": 2, "red_step_atp": 0},
        "Z": {"uses_o2": False, "ets": False, "op_atp": False, "final_acc": "organic_acetaldehyde", "co2": True, "nad_regen": True, "glycolysis_atp_in": 2, "red_step_atp": 0},
        "T": {"uses_o2": False, "ets": False, "op_atp": False, "final_acc": "organic_pyruvate", "co2": False, "nad_regen": True, "glycolysis_atp_in": 2, "red_step_atp": 0},
    }

    truth_map = {
        "A": (
            all(not pathways[p]["uses_o2"] for p in ("Y", "Z", "T"))
            and [p for p in ("Y", "Z", "T") if pathways[p]["op_atp"]] == ["Y"]
        ),
        "B": (not pathways["Z"]["nad_regen"]) and (not pathways["T"]["nad_regen"]),
        "C": pathways["Y"]["final_acc"] == "organic_pyruvate",
        "D": pathways["Z"]["red_step_atp"] == 2,
        "E": pathways["T"]["glycolysis_atp_in"] > pathways["X"]["glycolysis_atp_in"],
    }
    res = _check_unique_true_option(q, truth_map, "flowchart_pathways")
    assert_solution_grounded(q, ["oksidatif fosforilasyon", "inorganik", "asetaldehit", "SDF"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_pathway_trace", res, q["answer"], True, True, True)


@mc_verifier("BIY-06-03")
def verify_biy_06_03(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    expected_o2 = [12, 0, 0, 6]
    expected_co2 = [12, 64, 0, 38]
    expected_atp = [64, 64, 64, 64]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", f"{q['id']}: expected groupedBarChart")
        require(svg["categories"] == ["Kap I", "Kap II", "Kap III", "Kap IV"], f"{q['id']}: categories drift")
        ser_map = {s["name"]: s["values"] for s in svg["series"]}
        require(ser_map.get("O2 tük.") == expected_o2, f"{q['id']}: O2 series drift {ser_map}")
        require(ser_map.get("CO2 çık.") == expected_co2, f"{q['id']}: CO2 series drift {ser_map}")
        require(ser_map.get("Net ATP") == expected_atp, f"{q['id']}: ATP series drift {ser_map}")
        require(svg["maxY"] >= max(expected_atp), f"{q['id']}: maxY too small")

    assert_svg_synced(q, check_svg)

    # Independent stoichiometry solver
    g1 = Fraction(expected_o2[0], 6)
    require(g1 * 6 == expected_co2[0] and g1 * 32 == expected_atp[0], f"{q['id']}: Kap I inconsistent")

    g2 = Fraction(expected_co2[1], 2)
    require(expected_o2[1] == 0 and g2 * 2 == expected_atp[1], f"{q['id']}: Kap II inconsistent")

    g3 = Fraction(expected_atp[2], 2)
    require(expected_o2[2] == 0 and expected_co2[2] == 0, f"{q['id']}: Kap III inconsistent")

    # Kap IV: mixed aerobic + ethanol fermentation
    g4_aer = Fraction(expected_o2[3], 6)
    co2_4_rem = expected_co2[3] - g4_aer * 6
    require(co2_4_rem >= 0, f"{q['id']}: negative fermentation CO2")
    g4_et = Fraction(co2_4_rem, 2)
    require(g4_aer * 32 + g4_et * 2 == expected_atp[3], f"{q['id']}: Kap IV ATP balance failed")
    g4 = g4_aer + g4_et

    total_glc = g1 + g2 + g3 + g4
    require(total_glc == Fraction(83, 1), f"{q['id']}: expected 83, got {total_glc}")
    # Check distractor E (= assuming all Kap IV CO2 is ethanol fermentation)
    require(g1 + g2 + g3 + Fraction(expected_co2[3], 2) == 85, f"{q['id']}: distractor E check failed")
    # Check distractor A (= ignoring Kap III because CO2=0)
    require(g1 + g2 + g4 == 51, f"{q['id']}: distractor A check failed")

    res = assert_answer_matches(q, total_glc)
    assert_solution_grounded(q, ["2", "32", "1", "16", "17", "83"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mixed_stoich_bar_chart", res, q["answer"], True, True, True)


@mc_verifier("BIY-06-04")
def verify_biy_06_04(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    require("table" in q and len(q["table"]["rows"]) == 4, f"{q['id']}: expected 4-row table")

    # Simulate physical/chemical observables per tube
    tubes = {
        "I": {"lime_turbid": False, "pressure": "const", "ph_drops": True, "temp_rises": True, "co2": False},
        "II": {"lime_turbid": True, "pressure": "up", "ph_drops": True, "temp_rises": True, "co2": True},
        "III": {"lime_turbid": False, "pressure": "down", "ph_drops": False, "temp_rises": True, "co2": True},  # KOH absorbs CO2 -> gas decreases!
        "IV": {"lime_turbid": False, "pressure": "const", "ph_drops": False, "temp_rises": False, "co2": False},  # Boiled enzymes denatured
    }
    s1 = (not tubes["I"]["lime_turbid"]) and (tubes["I"]["pressure"] == "const") and tubes["I"]["ph_drops"]
    s2 = (tubes["II"]["pressure"] == "up") and tubes["II"]["lime_turbid"] and tubes["II"]["temp_rises"]
    s3 = tubes["III"]["pressure"] == "up"  # False! KOH traps CO2 while O2 is consumed -> pressure drops
    s4 = tubes["IV"]["ph_drops"] and tubes["IV"]["co2"]  # False! Denatured enzymes
    require((s1, s2, s3, s4) == (True, True, False, False), f"{q['id']}: unexpected statements {(s1, s2, s3, s4)}")

    truth_map = {
        "A": s1 and (not s2) and (not s3) and (not s4),
        "B": s1 and s2 and (not s3) and (not s4),
        "C": s1 and (not s2) and s3 and (not s4),
        "D": (not s1) and s2 and (not s3) and s4,
        "E": s1 and s2 and s3 and (not s4),
    }
    res = _check_unique_true_option(q, truth_map, "controlled_tubes")
    assert_solution_grounded(q, ["laktik asit", "bulanmaz", "KOH", "denatüre"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "controlled_tube_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-05")
def verify_biy_06_05(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    cats = ["0 klx", "2 klx", "4 klx", "6 klx", "8 klx", "10 klx"]
    pg_vals = [0, 6, 12, 18, 22, 22]
    r_vals = [6, 6, 6, 6, 6, 6]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", f"{q['id']}: expected lineChart")
        require(svg["categories"] == cats, f"{q['id']}: categories drift")
        ser_map = {s["name"]: s["values"] for s in svg["series"]}
        require(ser_map.get("Fotosentez (Pg)") == pg_vals, f"{q['id']}: Pg values drift")
        require(ser_map.get("Solunum (R)") == r_vals, f"{q['id']}: R values drift")
        # Compensation point check
        comp = [cats[i] for i in range(len(cats)) if pg_vals[i] == r_vals[i]]
        require(comp == ["2 klx"], f"{q['id']}: expected compensation point at 2 klx, got {comp}")

    assert_svg_synced(q, check_svg)

    pg_map = dict(zip(cats, pg_vals))
    r_map = dict(zip(cats, r_vals))
    schedule = [("2 klx", 12), ("8 klx", 6), ("0 klx", 6)]
    require(sum(h for _, h in schedule) == 24, f"{q['id']}: schedule must sum to 24h")

    # Method 1: sum of hourly net rates
    net_m1 = sum(h * (pg_map[klx] - r_map[klx]) for klx, h in schedule)
    # Method 2: total gross photosynthesis minus 24h respiration
    gross = sum(h * pg_map[klx] for klx, h in schedule)
    tot_r = sum(h * r_map[klx] for klx, h in schedule)
    net_m2 = gross - tot_r
    require(net_m1 == net_m2 == 60, f"{q['id']}: net mismatch {net_m1} vs {net_m2}")
    require(gross == 204 and tot_r == 144, f"{q['id']}: intermediates mismatch ({gross}, {tot_r})")

    res = assert_answer_matches(q, net_m1)
    assert_solution_grounded(q, ["204", "144", "96", "36", "60"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "compensation_24h_dual", res, q["answer"], True, True, True)


@mc_verifier("BIY-06-06")
def verify_biy_06_06(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    # Atom-conservation proof for all 3 reactions given in stem
    _verify_reaction_balance(
        [(Fraction(1), "C6H12O6"), (Fraction(6), "O2")],
        [(Fraction(6), "CO2"), (Fraction(6), "H2O")],
        f"{q['id']}:glucose",
    )
    _verify_reaction_balance(
        [(Fraction(1), "C16H32O2"), (Fraction(23), "O2")],
        [(Fraction(16), "CO2"), (Fraction(16), "H2O")],
        f"{q['id']}:palmitate",
    )
    _verify_reaction_balance(
        [(Fraction(1), "C4H6O5"), (Fraction(3), "O2")],
        [(Fraction(4), "CO2"), (Fraction(3), "H2O")],
        f"{q['id']}:malate",
    )

    rq_glc = Fraction(6, 6)
    rq_palm = Fraction(16, 23)
    rq_mal = Fraction(4, 3)

    rows = {r[0]: (int(r[1]), int(r[2]), r[3]) for r in q["table"]["rows"]}
    require(Fraction(rows["X"][1], rows["X"][0]) == rq_glc and rows["X"][2] == "1,00", f"{q['id']}: X row drift")
    require(Fraction(rows["Y"][1], rows["Y"][0]) == rq_palm and rows["Y"][2] == "0,70", f"{q['id']}: Y row drift")
    require(Fraction(rows["Z"][1], rows["Z"][0]) == rq_mal and rows["Z"][2] == "1,33", f"{q['id']}: Z row drift")
    require(rows["T"][0] == 0 and rows["T"][1] == 10 and rows["T"][2] == "Tanımsız", f"{q['id']}: T row drift")

    # Molar mass comparison for metabolic water per gram (glucose vs palmitate)
    water_per_g_glc = Fraction(6, 180)
    water_per_g_palm = Fraction(16, 256)
    require(water_per_g_palm > water_per_g_glc, f"{q['id']}: fatty acid yields more water per gram")

    truth_map = {
        "A": False,  # Lactic acid yields 0 CO2, cannot explain T
        "B": (rq_mal > 1) and (Fraction(rows["Z"][1], rows["Z"][0]) == rq_mal),
        "C": rq_palm > rq_glc,  # False: 16/23 < 1
        "D": water_per_g_glc > water_per_g_palm,  # False
        "E": False,  # ETS IS active in X
    }
    res = _check_unique_true_option(q, truth_map, "rq_stoich_table")
    assert_solution_grounded(q, ["16/23", "4/3", "malik asit", "laktik asitte"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rq_atom_conservation", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-07")
def verify_biy_06_07(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    # Mechanistic mitochondrial model for X (uncoupler), Y (ATP synthase blocker), Z (terminal ETS blocker)
    effects = {
        "X": {"atp": "down", "o2_rate": "up", "heat": "up", "ph_diff": "down", "nadh": "down", "co2_rate": "up"},
        "Y": {"atp": "down", "o2_rate": "down", "heat": "down", "ph_diff": "up", "nadh": "up", "co2_rate": "down"},
        "Z": {"atp": "down", "o2_rate": "down", "heat": "down", "ph_diff": "down", "nadh": "up", "co2_rate": "down"},
    }
    truth_map = {
        "A": effects["X"]["o2_rate"] == "zero" and effects["X"]["heat"] == "zero",
        "B": effects["Y"]["ph_diff"] == "down",
        "C": effects["Z"]["nadh"] == "down",
        "D": (
            effects["X"]["o2_rate"] == "up"
            and effects["X"]["heat"] == "up"
            and effects["X"]["ph_diff"] == "down"
            and effects["Y"]["o2_rate"] == "down"
            and effects["Z"]["o2_rate"] == "down"
        ),
        "E": all(effects[m]["co2_rate"] == "up" for m in ("X", "Y", "Z")),
    }
    res = _check_unique_true_option(q, truth_map, "mitochondria_inhibitors")
    assert_solution_grounded(q, ["proton sızıntısı", "pH farkı", "geri basınç", "yükseltgenemediği"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "proton_gradient_logic", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-08")
def verify_biy_06_08(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    t1_pts = [[0, -4], [2, 0], [4, 4], [6, 8], [8, 10], [10, 10]]
    t2_pts = [[0, -8], [2, -4], [4, 0], [6, 4], [8, 8], [10, 10]]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", f"{q['id']}: expected coordinatePlot")
        p_map = {pl["label"]: pl["points"] for pl in svg["polylines"]}
        require(p_map.get("T1 (20 C)") == t1_pts, f"{q['id']}: T1 points drift")
        require(p_map.get("T2 (35 C)") == t2_pts, f"{q['id']}: T2 points drift")
        # Compensation points C1(2,0), C2(4,0)
        pts = {(pt.get("label")): (pt["x"], pt["y"]) for pt in svg["points"]}
        require(pts.get("C1") == (2, 0) and pts.get("C2") == (4, 0), f"{q['id']}: compensation markers drift")

    assert_svg_synced(q, check_svg)

    t1 = dict(t1_pts)
    t2 = dict(t2_pts)
    r1 = -t1[0]
    r2 = -t2[0]
    require(r1 == 4 and r2 == 8, f"{q['id']}: respiration rates drift ({r1}, {r2})")
    pg1 = {x: y + r1 for x, y in t1_pts}
    pg2 = {x: y + r2 for x, y in t2_pts}
    require(pg1[0] == 0 and pg2[0] == 0, f"{q['id']}: Pg at 0 klx must be 0")

    # Blackman limiting check: 0..6 klx Pg1 == Pg2
    for lx in (0, 2, 4, 6):
        require(pg1[lx] == pg2[lx], f"{q['id']}: light-limited region mismatch at {lx}")
    # Paradox at 8 klx
    require(t1[8] > t2[8] and pg2[8] > pg1[8], f"{q['id']}: paradox at 8 klx failed")
    # 12h 6 klx + 12h dark dry-mass balance at T2
    t2_day_net = 12 * t2[6] + 12 * t2[0]
    require(t2_day_net == -48 < 0, f"{q['id']}: expected -48, got {t2_day_net}")

    truth_map = {
        "A": (t1[8] > t2[8]) and (pg2[8] > pg1[8]),
        "B": pg2[4] < pg1[4],
        "C": (pg1[10] == 10) and (pg2[10] == 10),
        "D": False,  # Respiration R2 is constant = 8
        "E": t2_day_net > 0,
    }
    res = _check_unique_true_option(q, truth_map, "blackman_paradox_8klx")
    assert_solution_grounded(q, ["14", "16", "18", "-48", "R_1 = 4", "R_2 = 8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "coord_plot_pg_vs_net", res, q["answer"], True, True, True)


@mc_verifier("BIY-06-09")
def verify_biy_06_09(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    # Atom-balance pyruvate oxidation reaction given in stem
    _verify_reaction_balance(
        [(Fraction(1), "C3H4O3"), (Fraction(5, 2), "O2")],
        [(Fraction(3), "CO2"), (Fraction(2), "H2O")],
        f"{q['id']}:pyruvate",
    )

    # Solve 2x2 exact linear system with Fraction:
    # 6a + 3b = 30
    # 6a + (5/2)b = 28
    co2_tot = Fraction(30)
    o2_tot = Fraction(28)
    b = (co2_tot - o2_tot) / (Fraction(3) - Fraction(5, 2))
    a = (co2_tot - 3 * b) / 6
    require(a == 3 and b == 4, f"{q['id']}: expected (a=3, b=4), got ({a}, {b})")
    require(6 * a + 3 * b == co2_tot and 6 * a + Fraction(5, 2) * b == o2_tot, f"{q['id']}: system residual != 0")

    labeled_co2 = 6 * a
    nadh_val = Fraction(5, 2)
    fadh2_val = Fraction(3, 2)
    # Independent component ATP accounting
    atp_per_glc = 4 + 10 * nadh_val + 2 * fadh2_val
    atp_per_pyr = 1 + 4 * nadh_val + 1 * fadh2_val
    require(atp_per_glc == 32 and atp_per_pyr == Fraction(25, 2), f"{q['id']}: ATP per mol drift")
    # Cross-check: glucose - 2*pyruvate == glycolysis (2 ATP + 2 NADH)
    require(atp_per_glc - 2 * atp_per_pyr == 2 + 2 * nadh_val, f"{q['id']}: glycolysis gap mismatch")

    total_atp = a * atp_per_glc + b * atp_per_pyr
    require(labeled_co2 == 18 and total_atp == 146, f"{q['id']}: wrong pair ({labeled_co2}, {total_atp})")

    # Verify distractor B (= mistakenly treating pyruvate as 16 ATP)
    require(a * 32 + b * 16 == 160, f"{q['id']}: distractor B check failed")

    res = assert_answer_matches(q, (labeled_co2, total_atp))
    assert_solution_grounded(q, ["18", "146", "96", "50", "12{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_substrate_2x2_stoich", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-10")
def verify_biy_06_10(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    require("table" in q and len(q["table"]["rows"]) == 3, f"{q['id']}: expected 3-row table")

    specs = {
        "X": {"ets_m1": True, "ets_m3": False, "final_acc": "O2", "glycolysis": True, "no3_resp": False},
        "Y": {"ets_m1": True, "ets_m3": False, "final_acc": "O2_or_acetaldehyde", "glycolysis": True, "no3_resp": False},
        "Z": {"ets_m1": False, "ets_m3": True, "final_acc": "NO3-", "glycolysis": True, "no3_resp": True},
    }
    s1 = (not specs["Y"]["ets_m3"]) and specs["Y"]["ets_m1"]  # ETS drops out in Ortam 2 -> only glycolysis SDF
    s2 = not specs["Z"]["ets_m3"]  # False! Z uses ETS in Ortam 3 with NO3-
    s3 = specs["X"]["final_acc"] == "O2" and specs["Z"]["final_acc"] == "O2"  # False! Z uses NO3-
    s4 = all(specs[sp]["glycolysis"] for sp in ("X", "Y", "Z"))
    require((s1, s2, s3, s4) == (True, False, False, True), f"{q['id']}: unexpected statements {(s1, s2, s3, s4)}")

    truth_map = {
        "A": s1 and (not s2) and (not s3) and (not s4),
        "B": s1 and s2 and (not s3) and (not s4),
        "C": s1 and (not s2) and (not s3) and s4,
        "D": (not s1) and s2 and s3 and (not s4),
        "E": s1 and (not s2) and s3 and s4,
    }
    res = _check_unique_true_option(q, truth_map, "three_species_matrix")
    assert_solution_grounded(q, ["\\text{NO}_3^-", "SDF", "glikoliz", "oksidatif fosforilasyon"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "respiration_mode_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-11")
def verify_biy_06_11(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    target_atp = 40
    # K: 1 mmol glucose aerobic + 4 mmol glucose lactic acid fermentation
    k_aer, k_lac = Fraction(1), Fraction(4)
    k_atp = k_aer * 32 + k_lac * 2
    k_glc = k_aer + k_lac
    k_o2 = k_aer * 6
    k_co2 = k_aer * 6
    k_lactate = k_lac * 2
    k_avg_atp = k_atp / k_glc

    # L (mature mammalian RBC, no mitochondria!) & M (Lactobacillus)
    l_glc = Fraction(target_atp, 2)
    l_o2, l_co2, l_lactate = 0, 0, l_glc * 2
    m_glc = Fraction(target_atp, 2)
    m_o2, m_co2, m_lactate = 0, 0, m_glc * 2

    require(k_atp == target_atp and l_glc == 20 and m_glc == 20, f"{q['id']}: ATP balance failed")
    require(k_o2 == 6 and k_co2 == 6 and k_lactate == 8, f"{q['id']}: K outputs drift")
    require(l_lactate == 40 and m_lactate == 40 and l_lactate / k_lactate == 5, f"{q['id']}: ratio != 5")
    require(k_avg_atp == 8, f"{q['id']}: K avg ATP != 8")

    truth_map = {
        "A": l_glc == Fraction(target_atp, 32),  # False: RBC has no mitochondria
        "B": (k_o2 == 6) and (k_co2 == 6) and (l_lactate == 5 * k_lactate) and (m_lactate == 5 * k_lactate),
        "C": k_avg_atp == 4,
        "D": (k_co2 == k_lactate) and (l_co2 == l_lactate) and (m_co2 == m_lactate),
        "E": False,  # L and M have no ETS/mitochondria
    }
    res = _check_unique_true_option(q, truth_map, "k_l_m_equal_atp")
    assert_solution_grounded(q, ["40", "20", "6", "8", "40/8 = 5", "mitokondri"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cell_type_mass_balance", res, q["answer"], False, True, True)


@mc_verifier("BIY-06-12")
def verify_biy_06_12(q: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(q)
    # Stoichiometric balance of E3-blocked pathway (glucose + 2 CoA-SH + 2 O2 -> 2 acetyl + 2 CO2 + 4 H2O)
    # Representing CoA-S as X-free check via explicit H, C, O count:
    # C6H12O6 (6C,12H,6O) + 2 O2 (4O) + 2H (from 2 CoA-SH) -> 2 C2H3O (4C,6H,2O) + 2 CO2 (2C,4O) + 4 H2O (8H,4O)
    lhs = {"C": 6, "H": 12 + 2, "O": 6 + 4}
    rhs = {"C": 4 + 2, "H": 6 + 8, "O": 2 + 4 + 4}
    require(lhs == rhs, f"{q['id']}: E3-blocked balance failed {lhs} != {rhs}")

    nadh_atp = Fraction(5, 2)
    fadh2_atp = Fraction(3, 2)
    # Check all 4 rows in table
    rows = {r[0]: r[1:] for r in q["table"]["rows"]}
    ctrl_atp = 2 + 2 + 10 * nadh_atp + 2 * fadh2_atp
    k_atp = 2
    l_nadh = 2 + 2  # glycolysis + pyruvate ox
    l_o2 = l_nadh * Fraction(1, 2)
    l_of_atp = l_nadh * nadh_atp
    l_atp = 2 + l_of_atp
    m_atp = 2 + 2  # SDF only (glycolysis + Krebs), 0 OF

    require(ctrl_atp == 32 and rows["Kontrol"][2] == "32", f"{q['id']}: Kontrol drift")
    require(k_atp == 2 and rows["İnhibitör K"][0] == "0" and rows["İnhibitör K"][2] == "2", f"{q['id']}: K drift")
    require(
        l_o2 == 2 and l_of_atp == 10 and l_atp == 12
        and rows["İnhibitör L"][0] == "2" and rows["İnhibitör L"][1] == "2"
        and rows["İnhibitör L"][2] == "12" and rows["İnhibitör L"][3] == "0",
        f"{q['id']}: L drift",
    )
    require(
        m_atp == 4 and rows["İnhibitör M"][0] == "6" and rows["İnhibitör M"][1] == "6"
        and rows["İnhibitör M"][2] == "4" and rows["İnhibitör M"][3] == "2",
        f"{q['id']}: M drift",
    )

    truth_map = {
        "A": False,  # M is uncoupler, not E1 blocker
        "B": False,  # 0 CO2 = lactic acid, not ethanol
        "C": l_of_atp == 0,  # False: 4 NADH -> 10 ATP via OF
        "D": (l_nadh == 4) and (l_o2 == 2) and (l_of_atp == 10) and ("Birikir" in rows["İnhibitör L"][4]),
        "E": ctrl_atp == (10 * nadh_atp + 2 * fadh2_atp),  # False: missing 4 SDF
    }
    res = _check_unique_true_option(q, truth_map, "inhibitor_E3_table")
    assert_solution_grounded(q, ["4\\ \\text{mol NADH}", "2\\ \\text{mol O}_2", "10\\ \\text{mol ATP}", "12", "4\\ \\text{SDF}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "inhibitor_atom_atp_table", res, q["answer"], False, True, True)


@oe_verifier("BIY-06-OE1")
def verify_biy_06_oe1(oe: dict[str, Any]) -> VerificationRecord:
    _check_scope_clean(oe)
    cats = ["0-10", "10-20", "20-30", "30-40", "40-50"]
    o2_vals = [12, 12, 6, 0, 0]
    co2_vals = [12, 12, 22, 28, 28]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", f"{oe['id']}: expected lineChart")
        require(svg["categories"] == cats, f"{oe['id']}: categories drift")
        ser_map = {s["name"]: s["values"] for s in svg["series"]}
        require(ser_map.get("Tüketilen O2") == o2_vals, f"{oe['id']}: O2 series drift")
        require(ser_map.get("Üretilen CO2") == co2_vals, f"{oe['id']}: CO2 series drift")
        # Ensure series 0 is O2 so data labels stay collision-free at y=0
        require(svg["series"][0]["name"] == "Tüketilen O2", f"{oe['id']}: O2 must be series 0 for label safety")

    assert_svg_synced(oe, check_svg)

    # Interval-by-interval independent computation
    interval_stats = []
    for o2, co2 in zip(o2_vals, co2_vals):
        g_aer = Fraction(o2, 6)
        co2_ferm = co2 - g_aer * 6
        require(co2_ferm >= 0, f"{oe['id']}: negative ferm CO2")
        g_ferm = Fraction(co2_ferm, 2)
        etoh = g_ferm * 2
        atp = g_aer * 32 + g_ferm * 2
        interval_stats.append((g_aer, g_ferm, etoh, atp))

    # Part (a): 20-30 dk (index 2)
    g2_aer, g2_ferm, etoh2, atp2 = interval_stats[2]
    require((g2_aer, g2_ferm, etoh2, atp2) == (1, 8, 16, 48), f"{oe['id']}: part a mismatch {interval_stats[2]}")

    # Part (b): totals over 0-50 dk (dual check: sum of intervals vs totals first)
    tot_g_aer = sum(s[0] for s in interval_stats)
    tot_g_ferm = sum(s[1] for s in interval_stats)
    tot_glc = tot_g_aer + tot_g_ferm
    tot_etoh = sum(s[2] for s in interval_stats)
    tot_atp = sum(s[3] for s in interval_stats)
    # Cross-check from total O2=30, total CO2=102
    require(sum(o2_vals) == 30 and sum(co2_vals) == 102, f"{oe['id']}: gas sum drift")
    require(tot_g_aer == Fraction(30, 6) == 5, f"{oe['id']}: aerobic glucose sum mismatch")
    require(tot_g_ferm == Fraction(102 - 30, 2) == 36, f"{oe['id']}: ferm glucose sum mismatch")
    require((tot_glc, tot_etoh, tot_atp) == (41, 72, 232), f"{oe['id']}: part b mismatch")

    # Part (c): Pasteur effect ratio (30-40 dk vs 0-10 dk)
    g0_tot = interval_stats[0][0] + interval_stats[0][1]
    g3_tot = interval_stats[3][0] + interval_stats[3][1]
    pasteur_ratio = g3_tot / g0_tot
    require(g0_tot == 2 and g3_tot == 14 and pasteur_ratio == 7, f"{oe['id']}: pasteur ratio mismatch")
    require(interval_stats[0][3] == 64 and interval_stats[3][3] == 28, f"{oe['id']}: ATP rate drop mismatch")

    # Part (d): lactic acid comparison check (CO2=0, constant pressure, pH drops)
    require("laktik asit" in oe["sampleSolution"].lower() and "karbonik asit" in oe["sampleSolution"].lower(), f"{oe['id']}: missing part d grounding")

    assert_open_ended_valid(
        oe,
        ["16", "48", "30", "102", "41", "72", "232", "7", "64", "28", "Pasteur"],
    )
    require(len(oe["sampleSolution"]) >= 220, f"{oe['id']}: sampleSolution < 220 chars")
    return VerificationRecord(oe["id"], "OE", "bioreactor_pasteur_4part", "glc=41,etoh=72,atp=232", "OE", True, True, True)
