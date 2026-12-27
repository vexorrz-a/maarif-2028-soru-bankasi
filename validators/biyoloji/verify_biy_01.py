"""Strict independent Python verifiers for Biyoloji Tema 01 (BIY-01).

Covers 100% of MC questions (BIY-01-01 .. BIY-01-12) and the ODSGM Open-Ended
scenario (BIY-01-OE1). Zero bare asserts; every invariant raises VerificationError
via require() and cross-checks exact Fraction arithmetic, truth matrices, SVG
parameters, distractor exclusions, and solution grounding.
"""

from __future__ import annotations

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


# ---------------------------------------------------------------------------
# BIY-01-01 — Bilimsel araştırma akış şeması ve revizyon döngüsü (flowchart)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-01")
def verify_biy_01_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "BIY-01-01 must use flowchart SVG")
        nodes = {n["id"]: n for n in svg["nodes"]}
        require({"n1", "n2", "n3", "n4", "n5", "n6"} == set(nodes.keys()), "Unexpected flowchart nodes")
        require(nodes["n5"]["kind"] == "decision", "n5 must be decision node")
        require("Yasa" not in " ".join(n["label"] for n in svg["nodes"]), "Flowchart must not equate single test to Yasa")
        edges = {(e["from"], e["to"]): e for e in svg["edges"]}
        require(("n5", "n2") in edges and edges[("n5", "n2")].get("label") == "Hayır", "Hayır loop n5->n2 missing")
        require(("n5", "n6") in edges and edges[("n5", "n6")].get("label") == "Evet", "Evet edge n5->n6 missing")
        require(edges[("n5", "n2")].get("route") == "left-loop", "n5->n2 must route via left-loop")
        # Reachability check from start n1 to decision n5
        adj: dict[str, list[str]] = {}
        for e in svg["edges"]:
            adj.setdefault(e["from"], []).append(e["to"])
        visited: set[str] = set()
        stack = ["n1"]
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            stack.extend(adj.get(cur, []))
        require(visited == set(nodes.keys()), f"Unreachable flowchart nodes: {set(nodes.keys()) - visited}")

    assert_svg_synced(q, _check_svg)

    # Conceptual scientific-method option invariants
    invariants = {
        "A": {"revise_hypothesis": False, "keep_controls": False, "no_single_test_law": False, "ethics_ok": True},
        "B": {"revise_hypothesis": False, "keep_controls": False, "no_single_test_law": True, "ethics_ok": False},
        "C": {"revise_hypothesis": True, "keep_controls": True, "no_single_test_law": True, "ethics_ok": True},
        "D": {"revise_hypothesis": True, "keep_controls": False, "no_single_test_law": True, "ethics_ok": True},
        "E": {"revise_hypothesis": False, "keep_controls": False, "no_single_test_law": True, "ethics_ok": True},
    }
    valid = [k for k, v in invariants.items() if all(v.values())]
    require(valid == ["C"] and q["answer"] == "C", f"Expected unique C match, got valid={valid}, ans={q['answer']}")
    require("'Hayır'" in q["options"]["C"] and "hipotez" in q["options"]["C"].lower(), "C text missing loop cue")
    assert_solution_grounded(q, ["Hayır", "Hipotez Kurma", "kontrollü deneyi", "yasaya"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_topology_and_method", "C", q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-01-02 — Canlıların ortak özellikleri 4x6 doğruluk matrisi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-02")
def verify_biy_01_02(q: dict[str, Any]) -> VerificationRecord:
    # Groups: bitki, ototrof_bakteri, amip, mantar
    matrix = {
        "I":   {"groups": (True, True, True, True),    "vital_ind": True},   # Hücresel yapı
        "II":  {"groups": (False, True, True, False),  "vital_ind": False},  # Aktif yer değiştirme
        "III": {"groups": (True, True, False, False),  "vital_ind": True},   # Ototrofluk (tümünde değil)
        "IV":  {"groups": (True, True, True, True),    "vital_ind": True},   # ATP sentezi ve hidrolizi
        "V":   {"groups": (True, True, True, True),    "vital_ind": True},   # Tepki & homeostazi
        "VI":  {"groups": (True, True, True, True),    "vital_ind": False},  # Üreme (neslin devamı)
    }
    selected = [k for k, row in matrix.items() if all(row["groups"]) and row["vital_ind"]]
    require(selected == ["I", "IV", "V"], f"Unexpected selected props: {selected}")
    expected = "I, IV ve V"
    # Verify distractors explicitly fail at least one criterion
    common_only = [k for k, row in matrix.items() if all(row["groups"])]
    require(common_only == ["I", "IV", "V", "VI"], "Trap distractor D should be common_only")
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["I", "IV", "V", "VI", "neslin devamı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "trait_matrix_4x6", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-03 — Kontrollü deney tablosu ve karıştırıcı değişken analizi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-03")
def verify_biy_01_03(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 4, "BIY-01-03 table must have 4 rows")
    parsed = []
    for r in rows:
        parsed.append({
            "salt": int(r[1]),
            "temp": int(r[2]),
            "hum": int(r[3]),
            "light": r[4],
            "len": Fraction(r[5].replace(",", ".")),
        })
    # Verify controlled pair differences
    def diff_vars(i: int, j: int) -> set[str]:
        return {k for k in ("salt", "temp", "hum", "light") if parsed[i][k] != parsed[j][k]}

    require(diff_vars(0, 1) == {"salt"}, f"G1-G2 should differ only in salt, got {diff_vars(0, 1)}")
    require(diff_vars(0, 2) == {"salt"}, f"G1-G3 should differ only in salt, got {diff_vars(0, 2)}")
    g3_g4_diffs = diff_vars(2, 3)
    require(g3_g4_diffs == {"temp", "hum", "light"}, f"G3-G4 confounders mismatch: {g3_g4_diffs}")
    require(len(g3_g4_diffs) == 3, "G3-G4 must have 3 confounders")

    # Percentage drops using exact Fraction
    drop_1_3 = (parsed[0]["len"] - parsed[2]["len"]) / parsed[0]["len"] * 100
    drop_1_2 = (parsed[0]["len"] - parsed[1]["len"]) / parsed[0]["len"] * 100
    drop_1_4 = (parsed[0]["len"] - parsed[3]["len"]) / parsed[0]["len"] * 100
    abs_drop_1_2 = parsed[0]["len"] - parsed[1]["len"]
    require(drop_1_3 == Fraction(50, 1), f"G1->G3 drop={drop_1_3}")
    require(drop_1_2 == Fraction(20, 1), f"G1->G2 drop={drop_1_2}")
    require(drop_1_4 == Fraction(70, 1), f"G1->G4 drop={drop_1_4}")
    require(abs_drop_1_2 == Fraction(18, 5), f"G1->G2 abs drop={abs_drop_1_2}")

    # Verify exact match to D and falsity of distractors
    assert_unique_options(q)
    require(q["answer"] == "D", f"Expected answer D, got {q['answer']}")
    require("%50" in q["options"]["D"] and "bağımsız değişken tuz" in q["options"]["D"], "D text mismatch")
    require("%70" in q["options"]["B"] and "%36" in q["options"]["E"], "Distractor trap cues missing")
    assert_solution_grounded(q, ["18{,}0", "9{,}0", "\\%50", "\\%20", "3{,}6", "karıştırıcı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "controlled_exp_fraction_audit", "drop=50%,conf=3", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-04 — groupedBarChart anabolizma/katabolizma toplam metabolizma tuzağı
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-04")
def verify_biy_01_04(q: dict[str, Any]) -> VerificationRecord:
    expected_A = [180, 120, 90, 84]
    expected_K = [120, 96, 90, 112]
    cats = ["Grup K", "Grup L", "Grup M", "Grup N"]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "BIY-01-04 must be groupedBarChart")
        require(svg["categories"] == cats, f"Categories mismatch: {svg['categories']}")
        require(len(svg["series"]) == 2, "Expected 2 series")
        require(svg["series"][0]["values"] == expected_A, "Anabolizma SVG values drift")
        require(svg["series"][1]["values"] == expected_K, "Katabolizma SVG values drift")
        require(svg["maxY"] >= max(expected_A + expected_K), "maxY clips bars")

    assert_svg_synced(q, _check_svg)

    groups = [
        {"name": c, "A": a, "K": k, "total": a + k, "net": a - k, "ratio": Fraction(a, k)}
        for c, a, k in zip(cats, expected_A, expected_K)
    ]
    min_total_grp = min(groups, key=lambda g: g["total"])
    catabolic_grps = [g for g in groups if g["K"] > g["A"]]
    require(min_total_grp["name"] == "Grup M" and min_total_grp["total"] == 180, "min total group mismatch")
    require(len(catabolic_grps) == 1 and catabolic_grps[0]["name"] == "Grup N", "unique catabolic group mismatch")
    cat_grp = catabolic_grps[0]
    require(cat_grp["total"] == 196 and cat_grp["ratio"] == Fraction(3, 4), "Grup N values mismatch")
    require(min_total_grp["name"] != cat_grp["name"], "Trap requires distinct min-total and catabolic groups")

    computed = min_total_grp["total"] + cat_grp["total"]
    require(computed == 376, f"Expected 376, got {computed}")
    # Cross-check distractor traps
    require(cat_grp["total"] * 2 == 392, "Trap C (N+N) mismatch")
    require(min_total_grp["total"] * 2 == 360, "Trap B (M+M) mismatch")
    res = assert_answer_matches(q, computed)
    assert_solution_grounded(q, [300, 216, 180, 196, 376, "0{,}75"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_metabolism_sum_check", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-01-05 — Bilimsel etik sınıflandırması ve sıralı eşleştirme
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-05")
def verify_biy_01_05(q: dict[str, Any]) -> VerificationRecord:
    classification = {
        "I": "çarpıtma",
        "II": "intihal",
        "III": "uydurma",
        "IV": "etik",
        "V": "etik",
    }
    target_seq = ("çarpıtma", "intihal", "uydurma")
    ordered_ids = [
        next(k for k, v in classification.items() if v == label)
        for label in target_seq
    ]
    require(ordered_ids == ["I", "II", "III"], f"Unexpected order: {ordered_ids}")
    expected = f"{ordered_ids[0]}, {ordered_ids[1]} ve {ordered_ids[2]}"
    # Confirm distractor strings correspond to wrong order or ethical action
    wrong_seqs = {
        "A": ("I", "III", "II"),
        "B": ("II", "I", "III"),
        "C": ("I", "II", "IV"),
        "D": ("III", "II", "I"),
    }
    for k, seq in wrong_seqs.items():
        mapped = tuple(classification[i] for i in seq)
        require(mapped != target_seq, f"Distractor {k} unexpectedly valid")
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["çarpıtma", "intihal", "uydurma", "I", "II", "III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ethics_ordered_mapping", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-06 — Küp modelinde yüzey alanı / hacim oranı + adaptasyon/uyum
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-06")
def verify_biy_01_06(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 cubic models")
    models = {}
    for r in rows:
        name = r[0].split()[-1]
        a = int(r[1])
        area = int(r[2])
        vol = int(r[3])
        require(area == 6 * a * a, f"{name}: area {area} != 6a^2")
        require(vol == a ** 3, f"{name}: vol {vol} != a^3")
        models[name] = Fraction(area, vol)
        require(models[name] == Fraction(6, a), f"{name}: A/V != 6/a")

    require(models["K"] == Fraction(3, 1), f"K ratio={models['K']}")
    require(models["L"] == Fraction(3, 2), f"L ratio={models['L']}")
    require(models["M"] == Fraction(1, 1), f"M ratio={models['M']}")
    ratio_km = models["K"] / models["M"]
    require(ratio_km == Fraction(3, 1), f"K/M ratio={ratio_km}")
    require(int(rows[2][3]) // int(rows[0][3]) == 27, "V_M/V_K should be 27")
    require(int(rows[2][2]) // int(rows[0][2]) == 9, "A_M/A_K should be 9")

    assert_unique_options(q)
    require(q["answer"] == "D", f"Expected answer D, got {q['answer']}")
    require("$(A_y/V)_K / (A_y/V)_M = 3$" in q["options"]["D"] and "kalıtsal adaptasyon değildir" in q["options"]["D"], "D text drift")
    assert_solution_grounded(q, ["3\\text{ cm}^{-1}", "1{,}5\\text{ cm}^{-1}", "1\\text{ cm}^{-1}", "27", "adaptasyon"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cube_surface_volume_fraction", "K/M=3", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-07 — Canlı/cansız sınır ve prokaryot/ökaryot özellik matrisi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-07")
def verify_biy_01_07(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 5, "Expected 5 specimens X..W")
    db = {}
    for r in rows:
        db[r[0]] = {
            "cellular": r[1] == "Var",
            "organelle": r[2] == "Var",
            "multicellular": r[3] == "Çok",
            "phototroph": r[4] == "Var",
            "atp": r[5] == "Var",
            "homeostasis": r[6] == "Var",
        }
    living = [k for k, v in db.items() if v["cellular"] and v["atp"] and v["homeostasis"]]
    non_living = [k for k, v in db.items() if not (v["cellular"] and v["atp"] and v["homeostasis"])]
    require(living == ["X", "Y", "Z", "T"], f"Living mismatch: {living}")
    require(non_living == ["W"], f"Non-living mismatch: {non_living}")
    require((not db["X"]["organelle"]) and (not db["T"]["organelle"]), "X and T must be prokaryotes")
    require(db["X"]["phototroph"] and db["Y"]["phototroph"], "X and Y must be phototrophs")
    require(db["X"]["organelle"] != db["Y"]["organelle"], "X and Y must differ in organelle")
    require(db["X"]["multicellular"] != db["Y"]["multicellular"], "X and Y must differ in cell count")
    require(not db["Z"]["multicellular"], "Z must be unicellular (refutes C)")

    assert_unique_options(q)
    require(q["answer"] == "B", f"Expected B, got {q['answer']}")
    require("X, Y, Z ve T" in q["options"]["B"] and "hücre tipi ve hücre sayısı" in q["options"]["B"], "B text mismatch")
    assert_solution_grounded(q, ["X, Y, Z ve T", "prokaryot", "ökaryot", "W"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "specimen_classification_matrix", "living=XYZT", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-08 — Kör ölçüm, karıştırıcı etken ve güven aralığı örtüşmesi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-08")
def verify_biy_01_08(q: dict[str, Any]) -> VerificationRecord:
    d1_diff = Fraction("12.4") - Fraction("1.8")
    d2_z_mean, d2_err = Fraction("11.2"), Fraction("0.4")
    d2_c_mean = Fraction("11.0")
    z_lo, z_hi = d2_z_mean - d2_err, d2_z_mean + d2_err
    c_lo, c_hi = d2_c_mean - d2_err, d2_c_mean + d2_err
    ov_lo, ov_hi = max(z_lo, c_lo), min(z_hi, c_hi)
    overlap = ov_hi - ov_lo

    require(d1_diff == Fraction("10.6"), f"d1_diff={d1_diff}")
    require((z_lo, z_hi) == (Fraction("10.8"), Fraction("11.6")), "Z interval mismatch")
    require((c_lo, c_hi) == (Fraction("10.6"), Fraction("11.4")), "Control interval mismatch")
    require(overlap == Fraction("0.6") and overlap > 0, f"Intervals must overlap, got {overlap}")
    require((d2_z_mean - d2_c_mean) < d2_err, "Mean difference lies inside single error margin")

    assert_unique_options(q)
    require(q["answer"] == "C", f"Expected C, got {q['answer']}")
    require("[10,8; 11,6]" in q["options"]["C"] and "[10,6; 11,4]" in q["options"]["C"], "C interval text mismatch")
    require("10,6 cm" in q["options"]["A"] and "11,2 cm > 11,0 cm" in q["options"]["B"], "Distractor trap cues missing")
    assert_solution_grounded(q, ["10{,}6", "10{,}8", "11{,}6", "11{,}4", "0{,}6", "0{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "confidence_interval_overlap", "overlap=0.6", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-09 — lineChart Endoterm vs Ektoterm termoregülasyon O2 hesabı
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-09")
def verify_biy_01_09(q: dict[str, Any]) -> VerificationRecord:
    expected_X = [60, 46, 34, 34, 42]
    expected_Y = [4, 8, 16, 32, 64]
    cats = ["0 °C", "10 °C", "20 °C", "30 °C", "40 °C"]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "BIY-01-09 must be lineChart")
        require(svg["categories"] == cats, "Categories drift")
        require(svg["series"][0]["values"] == expected_X, "Tür X SVG values drift")
        require(svg["series"][1]["values"] == expected_Y, "Tür Y SVG values drift")
        require(svg["minY"] == 0 and svg["maxY"] == 70, "Axis range drift")

    assert_svg_synced(q, _check_svg)

    # Verify real biological patterns
    for i in range(len(expected_Y) - 1):
        require(Fraction(expected_Y[i + 1], expected_Y[i]) == Fraction(2, 1), "Tür Y must satisfy Q10 = 2")
    require(expected_X[2] == expected_X[3] == min(expected_X), "Tür X thermal neutral zone must be 20-30 °C")
    require(expected_X[0] > expected_X[1] > expected_X[2] and expected_X[4] > expected_X[3], "Endotherm U-curve broken")

    mass, h_10, h_40 = 10, 3, 2
    x_total = mass * (h_10 * expected_X[1] + h_40 * expected_X[4])
    y_total = mass * (h_10 * expected_Y[1] + h_40 * expected_Y[4])
    diff = x_total - y_total
    require((x_total, y_total, diff) == (2220, 1520, 700), f"Totals mismatch: {(x_total, y_total, diff)}")

    # Verify trap distractors
    trap_basal = mass * (h_10 * expected_X[1] + h_40 * expected_X[2]) - y_total
    trap_20c = mass * (h_10 * expected_X[2] + h_40 * expected_X[4]) - mass * (h_10 * expected_Y[2] + h_40 * expected_Y[4])
    trap_no_hours = mass * ((expected_X[1] + expected_X[4]) - (expected_Y[1] + expected_Y[4]))
    trap_30c_y = x_total - mass * (h_10 * expected_Y[1] + h_40 * expected_Y[3])
    require((trap_basal, trap_20c, trap_no_hours, trap_30c_y) == (540, 100, 160, 1340), "Trap formulas drifted")

    res = assert_answer_matches(q, diff)
    assert_solution_grounded(q, [2220, 1520, 700, 138, 84, 128, "Q_{10} = 2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_thermoregulation_o2", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-01-10 — Biyolojik organizasyon basamakları ve emergens kuralları
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-10")
def verify_biy_01_10(q: dict[str, Any]) -> VerificationRecord:
    levels = {
        "bakteri":     {"organel_zarsiz": True, "hucre": True, "doku": False, "organ": False, "sistem": False},
        "paramesyum":  {"organel_zarsiz": True, "hucre": True, "doku": False, "organ": False, "sistem": False},
        "bitki":       {"organel_zarsiz": True, "hucre": True, "doku": True,  "organ": True,  "sistem": True},
    }
    eco_def = {
        "populasyon": {"same_species": True, "abiotic": False},
        "komunite":   {"same_species": False, "abiotic": False},
        "ekosistem":  {"same_species": False, "abiotic": True},
    }
    s1 = eco_def["populasyon"]["same_species"] and (not eco_def["komunite"]["same_species"]) and eco_def["ekosistem"]["abiotic"]
    s2 = (not levels["paramesyum"]["doku"]) and (not levels["paramesyum"]["organ"]) and (not levels["paramesyum"]["sistem"])
    s3 = levels["bitki"]["doku"] and levels["bitki"]["organ"]
    s4 = eco_def["ekosistem"]["same_species"] and (not eco_def["ekosistem"]["abiotic"])
    s5 = (not levels["bakteri"]["organel_zarsiz"]) and (not levels["bakteri"]["hucre"])

    evals = {"I": s1, "II": s2, "III": s3, "IV": s4, "V": s5}
    require(evals == {"I": True, "II": True, "III": True, "IV": False, "V": False}, f"Eval mismatch: {evals}")
    expected = "I, II ve III"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["popülasyon", "komünite", "ekosistem", "ribozom", "I, II ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "org_hierarchy_invariant_check", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-11 — Çok değişkenli yanlışlanabilirlik ve hipotez eleme matrisi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-11")
def verify_biy_01_11(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 6, "Expected 6 experimental groups")
    groups = {}
    for r in rows:
        gid = r[0].split()[1]  # '1'..'6'
        groups[f"G{gid}"] = {
            "heat": int(r[1].split()[0]),
            "ph": Fraction(r[2].replace(",", ".")),
            "smoke": r[3] == "Var",
            "germ": int(r[4]) >= 50,
            "pct": int(r[4]),
        }

    hyps = {
        "H1": lambda g: g["heat"] == 60,
        "H2": lambda g: g["ph"] == Fraction("4.5"),
        "H3": lambda g: g["smoke"] and g["ph"] == Fraction("4.5"),
        "H4": lambda g: g["smoke"],
    }
    results = {}
    for hname, hfn in hyps.items():
        falsified_by = sorted(gid for gid, g in groups.items() if hfn(g) != g["germ"])
        results[hname] = falsified_by

    require(results["H1"] == ["G2", "G4", "G5"], f"H1 falsifiers: {results['H1']}")
    require(results["H2"] == ["G3", "G4"], f"H2 falsifiers: {results['H2']}")
    require(results["H3"] == ["G4"], f"H3 falsifiers: {results['H3']}")
    require(results["H4"] == [], f"H4 should match 6/6 groups, falsified by {results['H4']}")
    # Confirm G4 alone falsifies H2 and H3 (and H1), while G2 does NOT falsify H3
    require("G4" in results["H2"] and "G4" in results["H3"], "G4 must falsify both H2 and H3")
    require("G2" not in results["H3"], "G2 must NOT falsify H3 (refutes B)")
    require("G3" not in results["H4"] and "G3" in results["H2"], "G3 refutes H2, consistent with H4 (refutes E)")

    assert_unique_options(q)
    require(q["answer"] == "A", f"Expected A, got {q['answer']}")
    require("Grup 4" in q["options"]["A"] and "H2" in q["options"]["A"] and "H3" in q["options"]["A"], "A text drift")
    assert_solution_grounded(q, ["Grup 4", "%82", "H1", "H2", "H3", "H4", "yasaya"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "falsifiability_6x4_matrix", "H4=6/6,G4!={H1,H2,H3}", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-12 — İki yöntemli anabolizma/katabolizma kütle bilançosu ve t denge
# ---------------------------------------------------------------------------
@mc_verifier("BIY-01-12")
def verify_biy_01_12(q: dict[str, Any]) -> VerificationRecord:
    m0 = Fraction(120)
    mB_end = Fraction(72)
    mA_end = Fraction(144)

    # Method 1: Gross balance
    k = (m0 - mB_end) / 24
    require(k == Fraction(2, 1), f"k={k}")
    total_cat_24 = 24 * k
    net_A = mA_end - m0
    a = (net_A + total_cat_24) / 12
    require(a == Fraction(6, 1), f"a={a}")
    t_method1 = total_cat_24 / a

    # Method 2: Net light gain vs dark loss
    net_light = a - k
    # net_light * t == k * (24 - t) => (net_light + k) * t == 24 * k
    t_method2 = (24 * k) / (net_light + k)
    require(t_method1 == t_method2 == Fraction(8, 1), f"Method mismatch: {t_method1} vs {t_method2}")

    # Verify trap distractors
    trap_dark_only_a = (net_A + 12 * k) / 12  # = 4
    trap_12 = total_cat_24 / trap_dark_only_a  # = 12
    trap_6 = (12 * k) / trap_dark_only_a       # = 6
    trap_4 = (12 * k) / a                      # = 4
    trap_16 = 24 - t_method1                   # = 16
    require((trap_4, trap_6, trap_12, trap_16) == (4, 6, 12, 16), "Trap values mismatch")

    res = assert_answer_matches(q, int(t_method1))
    assert_solution_grounded(q, [48, 24, 72, "2{,}0", "6{,}0", "8\\text{ saat}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_method_biomass_balance", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-01-OE1 — ODSGM Senaryosu: Tuzluluk, A/K, 5 Günlük Kütle ve Etik
# ---------------------------------------------------------------------------
@oe_verifier("BIY-01-OE1")
def verify_biy_01_oe1(oe: dict[str, Any]) -> VerificationRecord:
    expected_A = [80, 60, 48, 36]
    expected_K = [40, 40, 48, 54]
    cats = ["G1 (%0)", "G2 (%0,5)", "G3 (%1,0)", "G4 (%1,5)"]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 must use groupedBarChart")
        require(svg["categories"] == cats, "OE1 categories drift")
        require(svg["series"][0]["values"] == expected_A, "OE1 Anabolizma values drift")
        require(svg["series"][1]["values"] == expected_K, "OE1 Katabolizma values drift")
        require(svg["maxY"] == 100 and svg["stepY"] == 20, "OE1 Y-axis drift")

    assert_svg_synced(oe, _check_svg)

    nets = [a - k for a, k in zip(expected_A, expected_K)]
    ratios = [Fraction(a, k) for a, k in zip(expected_A, expected_K)]
    require(nets == [40, 20, 0, -18], f"nets={nets}")
    require(ratios == [Fraction(2, 1), Fraction(3, 2), Fraction(1, 1), Fraction(2, 3)], f"ratios={ratios}")
    eq_groups = [c for c, n in zip(cats, nets) if n == 0]
    require(eq_groups == ["G3 (%1,0)"], f"Equilibrium group mismatch: {eq_groups}")

    m0, days = 1000, 5
    g1_end = m0 + days * nets[0]
    g4_end = m0 + days * nets[3]
    diff = g1_end - g4_end
    require((g1_end, g4_end, diff) == (1200, 910, 290), f"5-day totals mismatch: {(g1_end, g4_end, diff)}")
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution must be >= 220 chars")

    assert_open_ended_valid(
        oe,
        ["+40", "+20", "0", "-18", "2{,}0", "1{,}5", "1{,}0", "2/3", 1200, 910, 290, "çarpıtma", "homeostazi"],
    )
    return VerificationRecord(oe["id"], "OE", "oe_salinity_bar_projection", "1200-910=290", "12p", True, True, True)
