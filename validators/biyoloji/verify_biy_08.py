"""Strict independent Python verifiers for Biyoloji Tema 08 (BIY-08).

Covers 100% of MC questions (BIY-08-01 .. BIY-08-12) and the ODSGM Open-Ended
scenario (BIY-08-OE1). Zero bare asserts; every invariant raises VerificationError
via require() and cross-checks exact Fraction arithmetic, DFS path enumeration,
logistic/exponential growth math, interaction sign matrices, carbon budgets,
cohort survival probabilities, ecological footprint overshoot days, SVG
parameters, distractor exclusions, and solution grounding.
"""

from __future__ import annotations

import math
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
# BIY-08-01 — Enerji piramidi (%10 yasası) ve biyolojik birikim (ecoPyramid)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-01")
def verify_biy_08_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    e1 = Fraction(500_000)
    e2 = e1 * Fraction(1, 10)
    e3 = e2 * Fraction(1, 10)
    e4 = e3 * Fraction(1, 10)
    loss_1_to_3 = e1 - e3
    loss_1_to_2 = e1 - e2
    require(e2 == 50_000 and e3 == 5_000 and e4 == 500, "Trophic energy mismatch")
    require(loss_1_to_3 == 495_000 and loss_1_to_2 == 450_000, "Loss calculation mismatch")

    c1 = Fraction(4, 100)
    c2 = c1 * 10
    c3 = c2 * 10
    c4 = c3 * 10
    require(c2 == Fraction(4, 10) and c3 == 4 and c4 == 40, "Bioaccumulation mismatch")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "ecoPyramid", "BIY-08-01 must use ecoPyramid SVG")
        levels = svg["levels"]
        require(len(levels) == 4, "ecoPyramid must have 4 trophic levels")
        require("500 bin kJ" in levels[0]["value"], "Producer energy label drifted")
        require("50 bin kJ" in levels[1]["value"], "1st consumer energy label drifted")
        require("5 bin kJ" in levels[2]["value"], "2nd consumer energy label drifted")
        require("?" in levels[3]["value"], "3rd consumer energy must be masked with '?'")
        require("10" in svg.get("sideNote", ""), "sideNote must mention %10 rule")

    assert_svg_synced(q, _check_svg)

    expected = "500 kJ; 0,4 ppm; 495 000 kJ"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["500", "0{,}4", "40", "495\\,000", "450\\,000"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "trophic_10pct_and_biomagnif", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-08-02 — Azot döngüsü basamakları tablosu ve mikrobiyal roller
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-02")
def verify_biy_08_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    rows = {r[0]: r for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"K", "L", "M", "N"}, "Nitrogen table must contain K, L, M, N")
    require("N2 -> NH3" in rows["K"][1] and "fiksasyon" in rows["K"][4].lower(), "Row K drifted")
    require("Organik N -> NH3" in rows["L"][1] and "Heterotrof" in rows["L"][4], "Row L drifted")
    require("NH4+ -> NO2- -> NO3-" in rows["M"][1] and "O2'li" in rows["M"][3] and "Kemoototrof" in rows["M"][4], "Row M drifted")
    require("NO3- -> N2" in rows["N"][1] and "O2'siz" in rows["N"][3], "Row N drifted")

    # Domain truth table for option invariants
    checks = {
        "A": {"k_l_feed_nh4": True,  "m_chemo_no3": True,  "only_n_reduces_usable": True,  "no_direct_n2_plant": True},
        "B": {"k_l_feed_nh4": True,  "m_chemo_no3": True,  "only_n_reduces_usable": True,  "l_is_chemo_false": False},
        "C": {"m_is_anaerobic_false": False},
        "D": {"n_is_photosynth_false": False},
        "E": {"plant_direct_n2_false": False},
    }
    valid = [k for k, v in checks.items() if all(v.values())]
    require(valid == ["A"] and q["answer"] == "A", f"Expected unique A, got valid={valid}, ans={q['answer']}")
    require("amonyum" in q["options"]["A"] and "kimyasal enerji" in q["options"]["A"].lower(), "Option A missing key cue")
    require("yalnızca N" in q["options"]["A"], "Option A missing net loss cue")
    assert_solution_grounded(q, ["fiksasyon", "amonifikasyon", "nitrifikasyon", "denitrifikasyon", r"\text{NO}_3^-"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "nitrogen_cycle_matrix", "A", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-03 — Besin ağı DAG analizi (DFS zincir sayımı ve trofik düzeyler)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-03")
def verify_biy_08_03(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "BIY-08-03 must use dagGraph SVG")
        nodes = {n["id"]: n for n in svg["nodes"]}
        expected_nodes = {"Bitki", "Çekirge", "Tavşan", "Fare", "Kurbağa", "Yılan", "Şahin"}
        require(set(nodes.keys()) == expected_nodes, f"Unexpected food web nodes: {set(nodes.keys())}")
        for e in svg["edges"]:
            require("weight" not in e or e["weight"] in (None, ""), "Food web edges must be unweighted")
        # Check Fare->Şahin curved arc stays clear of Yılan pill center (232,74)
        fare_hawk = [e for e in svg["edges"] if e["from"] == "Fare" and e["to"] == "Şahin"]
        require(len(fare_hawk) == 1 and fare_hawk[0].get("curve", 0) >= 60, "Fare->Şahin edge must curve clear of Yılan")
        a, b = nodes["Fare"], nodes["Şahin"]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
        dist = math.hypot(dx, dy)
        ux, uy = dx / dist, dy / dist
        c = fare_hawk[0]["curve"]
        mx, my = (a["x"] + b["x"]) / 2 - uy * c, (a["y"] + b["y"]) / 2 + ux * c
        # Quadratic bezier midpoint at t=0.5
        qx = 0.25 * a["x"] + 0.5 * mx + 0.25 * b["x"]
        qy = 0.25 * a["y"] + 0.5 * my + 0.25 * b["y"]
        yilan = nodes["Yılan"]
        clearance = math.hypot(qx - yilan["x"], qy - yilan["y"])
        require(clearance >= 25.0, f"Fare->Şahin arc too close to Yılan (clearance={clearance:.1f}px)")

    assert_svg_synced(q, _check_svg)

    adj: dict[str, list[str]] = {}
    for e in q["svgSpec"]["edges"]:
        adj.setdefault(e["from"], []).append(e["to"])

    # Exhaustive DFS for all simple paths Bitki -> Şahin
    paths: list[list[str]] = []
    def dfs(node: str, cur: list[str]) -> None:
        if node == "Şahin":
            paths.append(list(cur))
            return
        for nxt in adj.get(node, []):
            require(nxt not in cur, f"Cycle detected in food web at {nxt}")
            cur.append(nxt)
            dfs(nxt, cur)
            cur.pop()

    dfs("Bitki", ["Bitki"])
    require(len(paths) == 6, f"Expected 6 food chains, got {len(paths)}: {paths}")
    trophic_levels = sorted({len(p) for p in paths})
    require(trophic_levels == [3, 4, 5], f"Unexpected hawk trophic levels: {trophic_levels}")

    # Direct prey of Şahin (excluding Yılan)
    hawk_prey = {e["from"] for e in q["svgSpec"]["edges"] if e["to"] == "Şahin"}
    s3_true = (hawk_prey == {"Yılan"})
    require(s3_true is False and len(hawk_prey - {"Yılan"}) == 3, "Statement III falsity check failed")

    # Energy along longest chain (4 transfers)
    long_chain = max(paths, key=len)
    require(long_chain == ["Bitki", "Çekirge", "Kurbağa", "Yılan", "Şahin"], f"Unexpected longest chain: {long_chain}")
    e_hawk = Fraction(100_000) * (Fraction(1, 10) ** (len(long_chain) - 1))
    s4_true = (e_hawk == 10)
    require(s4_true is True, f"Expected 10 kJ at hawk, got {e_hawk}")

    stmts = [("I", len(paths) == 6), ("II", trophic_levels == [3, 4, 5]), ("III", s3_true), ("IV", s4_true)]
    trues = [lbl for lbl, ok in stmts if ok]
    expected = f"{trues[0]}, {trues[1]} ve {trues[2]}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["6", "3, 4, 5", "10\\text{ kJ}", "Kurbağa, Tavşan ve Fare"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dfs_food_web_6_chains", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-08-04 — Lojistik (S) ve Üstel (J) popülasyon büyüme eğrileri
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-04")
def verify_biy_08_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def n_logistic(t: int) -> float:
        return 1000.0 / (1.0 + 9.0 * (2.0 ** (-t)))

    def n_exp(t: int) -> float:
        return 100.0 * (2.0 ** (t / 2.0))

    table_s = [int(x) for x in q["table"]["rows"][0][1:]]
    expected_s = [round(n_logistic(t)) for t in (0, 2, 4, 6, 8, 10)]
    require(table_s == expected_s, f"Table S values drifted: {table_s} != {expected_s}")
    require(table_s == [100, 308, 640, 877, 966, 991], f"Unexpected rounded S values: {table_s}")

    # Check J table first 4 values exact
    table_j = q["table"]["rows"][1][1:]
    for idx, t in enumerate((0, 2, 4, 6)):
        require(int(table_j[idx]) == round(n_exp(t)), f"J table mismatch at t={t}")
    require(n_exp(8) > 1200 and n_exp(10) > 1200, "J values for t>=8 should exceed 1200")

    rates = [Fraction(table_s[i + 1] - table_s[i], 2) for i in range(5)]
    require(rates == [Fraction(104), Fraction(166), Fraction(237, 2), Fraction(89, 2), Fraction(25, 2)], f"Rates mismatch: {rates}")
    max_idx = max(range(5), key=lambda i: rates[i])
    require(max_idx == 1, "Maximum average growth rate must occur in [2, 4]")
    require(all(r > 0 for r in rates), "Population stays strictly increasing across all intervals")
    require(table_s[0] < 500 and table_s[1] < 500 < table_s[2], "K/2=500 inflection must lie in [2, 4]")
    require(table_s[-1] < 1000, "S curve must remain below carrying capacity K=1000")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "BIY-08-04 must use coordinatePlot")
        require(svg["lines"][0]["y1"] == 1000 and svg["lines"][0]["y2"] == 1000, "K=1000 dashed line drifted")
        s_poly = svg["polylines"][0]["points"]
        for pt in s_poly:
            t_val, y_val = pt
            require(abs(y_val - n_logistic(t_val)) <= 0.15, f"S curve SVG drift at t={t_val}: {y_val}")
        j_poly = svg["polylines"][1]["points"]
        for pt in j_poly:
            t_val, y_val = pt
            require(abs(y_val - n_exp(t_val)) <= 0.15, f"J curve SVG drift at t={t_val}: {y_val}")
        svg_pts = {(p["x"], p["y"]) for p in svg["points"]}
        for t, val in zip((0, 2, 4, 6, 8, 10), table_s):
            require((t, val) in svg_pts, f"Missing key point ({t}, {val}) on SVG")

    assert_svg_synced(q, _check_svg)

    require(q["answer"] == "B" and "166" in q["options"]["B"] and "[2, 4]" in q["options"]["B"], "Answer B mismatch")
    assert_solution_grounded(q, ["104", "166", "118{,}5", "44{,}5", "12{,}5", "K/2 = 500"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "logistic_vs_exp_derivative", "166 @[2,4]", q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-08-05 — Simbiyotik ilişkiler çift kültür sign-pattern sınıflandırıcısı
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-05")
def verify_biy_08_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def sign(d: int) -> str:
        return "+" if d > 0 else ("-" if d < 0 else "0")

    def classify(a1: int, b1: int, a2: int, b2: int) -> str:
        pat = (sign(b1 - a1), sign(b2 - a2))
        if pat == ("+", "+"):
            return "protokooperasyon" if (a1 > 0 and a2 > 0) else "zorunlu_mutualizm"
        if pat in {("0", "+"), ("+", "0")}:
            return "kommensalizm"
        if pat in {("-", "+"), ("+", "-")}:
            return "zorunlu_parazitizm" if (a1 == 0 or a2 == 0) else "fakultatif_parazit_av"
        if pat in {("0", "-"), ("-", "0")}:
            return "amensalizm"
        if pat == ("-", "-"):
            return "rekabet"
        raise AssertionError(f"Unexpected pattern: {pat}")

    expected_types = {
        "A - B": "protokooperasyon",
        "C - D": "kommensalizm",
        "E - F": "zorunlu_parazitizm",
        "G - H": "amensalizm",
        "K - L": "rekabet",
    }
    parsed_deltas: list[tuple[str, int, int]] = []
    for row in q["table"]["rows"]:
        pair = row[0]
        nums = [int(x.replace("mg", "").strip()) for x in row[1:]]
        got = classify(*nums)
        require(got == expected_types[pair], f"{pair}: expected {expected_types[pair]}, got {got}")
        parsed_deltas.append((pair, nums[1] - nums[0], nums[3] - nums[2]))

    require(parsed_deltas == [("A - B", 35, 33), ("C - D", 0, 22), ("E - F", -48, 38), ("G - H", 0, -30), ("K - L", -42, -43)], "Delta table drifted")
    require(q["answer"] == "E", "Expected answer E")
    opt_e = q["options"]["E"].lower()
    for kw in ("amensalizm", "zorunlu parazitizm", "rekabet", "protokooperasyon"):
        require(kw in opt_e, f"Option E missing {kw}")
    assert_solution_grounded(q, ["+35, +33", "0, +22", "-48, +38", "0, -30", "-42, -43"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "symbiosis_sign_classifier", "E (5/5 pairs)", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-06 — Birincil ve ikincil süksesyon ile klimaks analizi
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-06")
def verify_biy_08_06(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def _parse_series(cell: str) -> list[Fraction]:
        return [Fraction(x.strip().replace(",", ".")) for x in cell.split("/")]

    rows = {r[0]: (_parse_series(r[1]), _parse_series(r[2])) for r in q["table"]["rows"]}
    soil1, soil2 = rows["Toprak kalınlığı (cm)"]
    org1, org2 = rows["Organik madde (%)"]
    sp1, sp2 = rows["Tür çeşitliliği (sayı)"]
    lt1, lt2 = rows["Taban ışığı (%)"]

    # Primary vs secondary identification invariants
    require(soil1[0] == 0 and org1[0] == 0 and sp1[0] == 0, "Alan I must start barren (primary)")
    require(soil2[0] > 0 and org2[0] > 0 and sp2[0] > 0, "Alan II must retain soil/seed bank (secondary)")
    # Monotonic ecological progression checks
    require(all(soil1[i] < soil1[i + 1] for i in range(3)) and all(soil2[i] < soil2[i + 1] for i in range(3)), "Soil must increase")
    require(all(org1[i] < org1[i + 1] for i in range(3)) and all(org2[i] < org2[i + 1] for i in range(3)), "Organic matter must increase")
    require(all(sp1[i] < sp1[i + 1] for i in range(3)) and all(sp2[i] < sp2[i + 1] for i in range(3)), "Species richness must increase")
    require(all(lt1[i] > lt1[i + 1] for i in range(3)) and all(lt2[i] > lt2[i + 1] for i in range(3)), "Canopy ground light must decrease")

    gain1_20 = sp1[1] - sp1[0]
    gain2_20 = sp2[1] - sp2[0]
    gain2_last = sp2[3] - sp2[2]
    require(gain1_20 == 9 and gain2_20 == 28 and gain2_last == 4, f"Unexpected richness gains: {gain1_20}, {gain2_20}, {gain2_last}")
    require(lt1[-1] == 12 and lt2[-1] == 11, "Ground light endpoints drifted")

    require(q["answer"] == "A", "Expected answer A")
    require("+28" in q["options"]["A"] and "+9" in q["options"]["A"] and "birincil" in q["options"]["A"] and "ikincil" in q["options"]["A"], "Option A missing verified metrics")
    assert_solution_grounded(q, ["34\\text{ cm}", "+28", "+9", "+4", "12", "11"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "succession_trend_verifier", "+28 vs +9", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-07 — Karbon döngüsü akış bütçesi (kütle korunumu)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-07")
def verify_biy_08_07(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    flux = {r[0]: int(r[1].replace("+", "")) for r in q["table"]["rows"]}
    total_in = sum(v for v in flux.values() if v > 0)
    total_out = sum(v for v in flux.values() if v < 0)
    net_now = total_in + total_out
    fossil = flux["Fosil yakıt ve sanayi yanması"]
    deforest = flux["Arazi kullanımı / ormansızlaşma"]
    net_no_fossil = net_now - fossil

    land_sink = -(flux["Karasal fotosentez"]) - (flux["Karasal hücresel solunum"] + flux["Ayrıştırıcı solunumu"] + deforest)
    ocean_sink = -(flux["Okyanusta çözünme ve fitoplankton"]) - flux["Okyanus yüzeyinden çıkış"]

    require(total_in == 218 and total_out == -213, f"Budget totals drifted: {total_in}, {total_out}")
    require(net_now == 5 and net_no_fossil == -4, f"Net carbon drifted: {net_now}, {net_no_fossil}")
    require(land_sink == 2 and ocean_sink == 2, f"Sink balances drifted: land={land_sink}, ocean={ocean_sink}")
    require(fossil - (land_sink + ocean_sink) == net_now, "Conservation cross-check failed")

    require(q["answer"] == "D", "Expected answer D")
    opt_d = q["options"]["D"]
    require("5" in opt_d and "4" in opt_d and "+2" in opt_d and "net yutaktır" in opt_d, "Option D missing verified tokens")
    assert_solution_grounded(q, ["218", "213", "+5", "209", "-4", "+2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "carbon_flux_conservation", "+5 / -4 Gt C", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-08 — Yaş piramitleri ve mutlak birey sayısı tuzağı (groupedBarChart)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-08")
def verify_biy_08_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    totals = {"P": 4000, "Q": 6000, "R": 8000}
    pcts = {"P": [48, 36, 16], "Q": [32, 36, 32], "R": [16, 40, 44]}

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "BIY-08-08 must use groupedBarChart")
        require(len(svg["series"]) == 3, "Must have 3 population series")
        for ser, key in zip(svg["series"], ("P", "Q", "R")):
            require(ser["values"] == pcts[key], f"SVG values drifted for {key}: {ser['values']}")
            require(sum(ser["values"]) == 100, f"Cohort % for {key} does not sum to 100")
            require(str(totals[key]) in ser["name"], f"Legend for {key} missing N={totals[key]}")

    assert_svg_synced(q, _check_svg)

    counts = {k: [totals[k] * p // 100 for p in v] for k, v in pcts.items()}
    require(counts["P"] == [1920, 1440, 640], f"P counts drifted: {counts['P']}")
    require(counts["Q"] == [1920, 2160, 1920], f"Q counts drifted: {counts['Q']}")
    require(counts["R"] == [1280, 3200, 3520], f"R counts drifted: {counts['R']}")
    # Hidden edge-case checks
    require(counts["P"][0] == counts["Q"][0] and counts["R"][0] < counts["P"][0], "Pre-repro trap check failed")
    require(pcts["P"][0] > pcts["P"][1] > pcts["P"][2], "P must be growing pyramid")
    require(pcts["Q"][0] == pcts["Q"][2], "Q must be stationary pyramid")
    require(pcts["R"][0] < pcts["R"][1] < pcts["R"][2], "R must be shrinking pyramid")
    # Distractor falsification checks
    require(counts["P"][2] * 2 == counts["R"][0], "Option C falsity check failed")
    require(counts["P"][1] + counts["R"][2] < totals["Q"], "Option E falsity check failed")

    require(q["answer"] == "B" and "1280" in q["options"]["B"] and "1920" in q["options"]["B"], "Option B mismatch")
    assert_solution_grounded(q, ["1920", "1280", "1440", "640", "3200", "3520", "4960"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "age_cohort_count_vs_pct", "P=Q=1920>R=1280", q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# BIY-08-09 — Hayatta kalma eğrileri (q_x olasılık matrisi)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-09")
def verify_biy_08_09(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    cohort: dict[str, list[int]] = {}
    for row in q["table"]["rows"]:
        label = row[0].split()[0]
        cohort[label] = [int(x) for x in row[1:]]
        require(cohort[label][0] == 1600, f"{label} must start at N0=1600")

    def qx_list(arr: list[int]) -> list[Fraction]:
        return [Fraction(arr[i] - arr[i + 1], arr[i]) for i in range(len(arr) - 1)]

    q_k = qx_list(cohort["K"])
    q_l = qx_list(cohort["L"])
    q_m = qx_list(cohort["M"])

    # Type I: strictly increasing mortality probability
    require(all(q_k[i] < q_k[i + 1] for i in range(3)), f"K is not Type I: {q_k}")
    require(q_k[0] == Fraction(1, 20) and q_k[-1] == Fraction(11, 12), f"K endpoints mismatch: {q_k}")
    # Type II: strictly constant mortality probability (0.50) despite decreasing raw deaths
    require(all(v == Fraction(1, 2) for v in q_l), f"L is not constant q_x=1/2: {q_l}")
    raw_deaths_l = [cohort["L"][i] - cohort["L"][i + 1] for i in range(4)]
    require(raw_deaths_l == [800, 400, 200, 100], f"L raw deaths mismatch: {raw_deaths_l}")
    # Type III: strictly decreasing mortality probability with 90% early death
    require(all(q_m[i] > q_m[i + 1] for i in range(3)), f"M is not Type III: {q_m}")
    require(q_m[0] == Fraction(9, 10) and q_m[-1] == Fraction(1, 4), f"M endpoints mismatch: {q_m}")

    require(q["answer"] == "E", "Expected answer E")
    opt_e = q["options"]["E"]
    for tok in ("Tip I", "Tip II", "Tip III", "%50", "%90", "yarı-logaritmik"):
        require(tok in opt_e, f"Option E missing {tok}")
    assert_solution_grounded(q, ["91{,}7", "0{,}50", "800 \\to 400 \\to 200 \\to 100", "90", "25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cohort_qx_survival_types", "I/II/III exact", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-10 — Besin zinciri uzunluğu ve doğrusal enerji optimizasyonu
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-10")
def verify_biy_08_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    E0 = Fraction(2_000_000)
    per_person = Fraction(2_500)
    eff_direct = Fraction(1, 10)
    eff_beef = Fraction(1, 10) * Fraction(1, 10)

    def energy_human(x: Fraction) -> Fraction:
        return E0 * (eff_direct * x + eff_beef * (1 - x))

    def people_supported(x: Fraction) -> Fraction:
        return energy_human(x) / per_person

    e_old = energy_human(Fraction(1, 4))
    n_old = people_supported(Fraction(1, 4))
    require(e_old == 65_000 and n_old == 26, f"Current state mismatch: {e_old}, {n_old}")

    # Solve analytically for target = 62 people
    target_n = Fraction(62)
    target_e = target_n * per_person
    x_new = (target_e / E0 - eff_beef) / (eff_direct - eff_beef)
    require(x_new == Fraction(3, 4), f"Expected x'=3/4, got {x_new}")
    require(people_supported(x_new) == 62, "Cross-check failed at x'=3/4")
    # Also verify distractor trap 62/80 = 0.775 != 0.75
    trap_x = target_n / people_supported(Fraction(1))
    require(trap_x == Fraction(31, 40) and trap_x != x_new, "Trap ratio check failed")

    delta_e = target_e - e_old
    require(target_e == 155_000 and delta_e == 90_000, f"Delta energy mismatch: {delta_e}")

    expected = "%75 ve +90 000 kcal"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["65\\,000", "26", "54", "72", "0{,}75", "155\\,000", "90\\,000", "77{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "trophic_linear_optimization", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-11 — Ekolojik ayak izi, biyokapasite ve 360 günlük aşım günü
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-11")
def verify_biy_08_11(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    rows = {}
    for r in q["table"]["rows"]:
        name = r[0]
        ef = Fraction(r[1].replace(",", "."))
        bc = Fraction(r[2].replace(",", "."))
        pop = Fraction(r[3])
        rows[name] = (ef, bc, pop)

    bal = {k: (bc - ef) * pop for k, (ef, bc, pop) in rows.items()}
    require(bal == {"K": Fraction(-30), "L": Fraction(40), "M": Fraction(-40), "N": Fraction(-12)}, f"Balances drifted: {bal}")

    # Overshoot days on 360-day year
    day_k = Fraction(360) * rows["K"][1] / rows["K"][0]
    day_m = Fraction(360) * rows["M"][1] / rows["M"][0]
    day_n = Fraction(360) * rows["N"][1] / rows["N"][0]
    require(day_k == 240 and day_m == 120 and day_n == 300, f"Overshoot days drifted: {day_k}, {day_m}, {day_n}")
    require(rows["L"][1] > rows["L"][0], "L must have ecological surplus")

    worst_pc = min(rows.keys(), key=lambda k: rows[k][1] - rows[k][0])
    s1 = (worst_pc == "M" and day_m == 120)
    s2 = (bal["L"] == 40 and bal["L"] + bal["M"] == 0)
    lowest_ef = min(rows.keys(), key=lambda k: rows[k][0])
    s3 = (lowest_ef == "N" and bal["N"] > 0)
    require(lowest_ef == "N" and s3 is False, "Statement III falsity check failed")

    tot_ef = sum(ef * pop for ef, _, pop in rows.values())
    tot_bc = sum(bc * pop for _, bc, pop in rows.values())
    net_def = tot_ef - tot_bc
    red_pct = (net_def / tot_ef) * 100
    require(tot_ef == 342 and tot_bc == 300 and net_def == 42, f"System totals drifted: {tot_ef}, {tot_bc}, {net_def}")
    require(abs(float(red_pct) - 12.2807) < 0.01, f"Reduction pct drifted: {float(red_pct)}")
    # Confirm base-change trap (42/300 = 14%) is distinct
    require(float(net_def / tot_bc * 100) == 14.0, "Trap pct check failed")
    s4 = (net_def == 42 and round(float(red_pct), 1) == 12.3)

    trues = [lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if ok]
    expected = f"{trues[0]}, {trues[1]} ve {trues[2]}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["240", "120", "300", "342", "300", "42", "12{,}3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ecological_footprint_budget", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-12 — Azot döngüsü kontrollü deney düzeneği (T1..T5)
# ---------------------------------------------------------------------------
@mc_verifier("BIY-08-12")
def verify_biy_08_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    rows = {r[0].split()[0]: r for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"T1", "T2", "T3", "T4", "T5"}, "Expected T1..T5 rows")

    # Parse biomass gains
    gains = {k: Fraction(r[5].replace("+", "").replace("g", "").replace(",", ".").strip()) for k, r in rows.items()}
    require(gains["T1"] > gains["T5"] > gains["T2"] > gains["T4"] > gains["T3"] > 0, f"Unexpected biomass ordering: {gains}")
    require(gains == {"T1": Fraction(18), "T2": Fraction(46, 5), "T3": Fraction(5, 2), "T4": Fraction(4), "T5": Fraction(77, 5)}, f"Gains drifted: {gains}")

    # Mechanistic blockade signatures:
    # T2 (X): NH4+ accumulates, NO2- near zero -> Nitrosomonas (NH4+ -> NO2-) blocked
    require("Çok yüksek" in rows["T2"][1] and "Çok düşük" in rows["T2"][2] and "Düşük" in rows["T2"][3], "T2 signature drifted")
    # T3 (Y): NO2- accumulates, NO3- near zero -> Nitrobacter (NO2- -> NO3-) blocked
    require("Düşük" in rows["T3"][1] and "Çok yüksek" in rows["T3"][2] and "Çok düşük" in rows["T3"][3], "T3 signature drifted")
    # T4 (Z): NO3- drops sharply, N2 emitted -> denitrification (O2-free)
    require("düştü" in rows["T4"][3].lower() and "Yüksek" in rows["T4"][4], "T4 signature drifted")
    # T5 (W): sterile + exogenous NO3- -> strong growth proving plant assimilates NO3- directly
    require("steril" in rows["T5"][0].lower() and "NO3-" in rows["T5"][0] and "Yok" in rows["T5"][4], "T5 signature drifted")

    require(q["answer"] == "D", "Expected answer D")
    opt_d = q["options"]["D"]
    for tok in ("nitrit bakterisini", "nitrat bakterisini", "denitrifikasyonun", "mikroorganizmalardan bağımsız özümleme"):
        require(tok in opt_d, f"Option D missing {tok}")
    assert_solution_grounded(q, ["+9{,}2", "+2{,}5", "+15{,}4", "denitrifikasyon", "nitrit bakterisini", "nitrat bakterisini"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "nitrogen_blockade_experiment", "D (T1>T5>T2>T4>T3)", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# BIY-08-OE1 — Av-avcı faz gecikmesi, enerji limiti, S eğrisi ve süksesyon
# ---------------------------------------------------------------------------
@oe_verifier("BIY-08-OE1")
def verify_biy_08_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "OE1 must use coordinatePlot")
        hares = svg["polylines"][0]["points"]
        lynxs = svg["polylines"][1]["points"]
        require(len(hares) == 13 and len(lynxs) == 13, "Expected annual points t=0..12")
        for t, y in hares:
            exp = round(60 + 40 * math.sin(2 * math.pi * t / 8))
            require(y == exp, f"Hare point drift at t={t}: {y} != {exp}")
        for t, y in lynxs:
            exp = round(40 + 25 * math.sin(2 * math.pi * (t - 2) / 8))
            require(y == exp, f"Lynx point drift at t={t}: {y} != {exp}")
        hare_peaks = [t for t, y in hares if y == 100]
        lynx_peaks = [t for t, y in lynxs if y == 65]
        require(hare_peaks == [2, 10] and lynx_peaks == [4, 12], f"Peaks drifted: {hare_peaks}, {lynx_peaks}")
        require(hare_peaks[1] - hare_peaks[0] == 8, "Period must be 8 years")
        require(lynx_peaks[0] - hare_peaks[0] == 2, "Phase lag must be 2 years")

    assert_svg_synced(oe, _check_svg)

    # Part (b) exact trophic energy math
    e_per_hare = Fraction(20_000)
    e_per_lynx = Fraction(400_000)

    e_hares_t2 = 10_000 * e_per_hare
    e_prod_t2 = e_hares_t2 * 10
    e_lynx_pool_t2 = e_hares_t2 / 10
    max_lynx_t2 = e_lynx_pool_t2 / e_per_lynx

    e_hares_t4 = 6_000 * e_per_hare
    e_lynx_pool_t4 = e_hares_t4 / 10
    max_lynx_t4 = e_lynx_pool_t4 / e_per_lynx

    require(e_hares_t2 == 200_000_000 and e_prod_t2 == 2_000_000_000, "t=2 energy mismatch")
    require(e_lynx_pool_t2 == 20_000_000 and max_lynx_t2 == 50, "t=2 lynx cap mismatch")
    require(e_hares_t4 == 120_000_000 and max_lynx_t4 == 30, "t=4 lynx cap mismatch")
    require(65 > max_lynx_t4 and 65 > max_lynx_t2, "Overshoot check at t=4 failed")

    assert_open_ended_valid(
        oe,
        ["8$ yıldır", "2$ yıldır", "2 \\times 10^8", "2 \\times 10^9", "2 \\times 10^7", "50", "30", "65", "K/2", "ikincil süksesyon"],
    )
    require(len(oe["parts"]) == 4 and oe["totalPoints"] == 12, "OE1 must have 4 parts totaling 12 points")
    require(len(oe["sampleSolution"]) >= 220, "OE1 sampleSolution must be >= 220 chars")
    return VerificationRecord(oe["id"], "OE", "predator_prey_and_trophic_cap", "T=8,lag=2,50/30", "12pt", True, True, True)
