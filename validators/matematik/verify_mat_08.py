"""Strict independent Python verifiers for Matematik Tema 08 (Veriden Olasılığa ve Koşullu Olasılık).

Every MC question (MAT-08-01 .. MAT-08-18) and the ODSGM Open-Ended scenario
(MAT-08-OE1) has a dedicated, non-tautological solver that:
1. Computes exact rational probabilities with Fractions, math, and itertools (dual-method cross-checks).
2. Verifies exact match on the declared answer AND strict non-match on all 4 distractors.
3. Enforces mathematical distinctness across all 5 options.
4. Reads and validates svgSpec / table parameters directly against solver inputs (zero diagram/table drift).
5. Verifies solution text grounding against solver intermediate & final outputs.
"""

from __future__ import annotations

import itertools
import math
from fractions import Fraction
from typing import Any

from engine import (
    VerificationRecord,
    assert_answer_matches,
    assert_open_ended_valid,
    assert_solution_grounded,
    assert_svg_synced,
    parse_canonical_value,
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


def _edge_weights(svg: dict[str, Any]) -> dict[tuple[str, str], Fraction]:
    weights: dict[tuple[str, str], Fraction] = {}
    for e in svg["edges"]:
        key = (e["from"], e["to"])
        require(key not in weights, f"Duplicate DAG edge {key}")
        weights[key] = Fraction(str(e["weight"]))
    return weights


# ---------------------------------------------------------------------------
# TIER 1 (MAT-08-01 .. MAT-08-03)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-08-01")
def verify_mat_08_01(q: dict[str, Any]) -> VerificationRecord:
    p_not_a = Fraction(2, 5)
    p_b = Fraction(1, 2)
    p_not_a_and_not_b = Fraction(1, 4)

    # Method 1: De Morgan + Inclusion-Exclusion
    p_a = 1 - p_not_a
    p_a_union_b = 1 - p_not_a_and_not_b
    p_a_inter_b = p_a + p_b - p_a_union_b
    p_a_given_b = p_a_inter_b / p_b

    # Method 2: 4-region Venn partition verification (sum = 1, all >= 0)
    r_only_a = p_a - p_a_inter_b
    r_only_b = p_b - p_a_inter_b
    r_both = p_a_inter_b
    r_neither = p_not_a_and_not_b
    require(
        all(r >= 0 for r in (r_only_a, r_only_b, r_both, r_neither)),
        "Venn region probabilities must be non-negative",
    )
    require(r_only_a + r_only_b + r_both + r_neither == 1, "Venn partition must sum to 1")
    p_a_given_b_m2 = r_both / (r_both + r_only_b)
    require(p_a_given_b == p_a_given_b_m2 == Fraction(7, 10), "Method mismatch in MAT-08-01")

    res = assert_answer_matches(q, p_a_given_b)
    assert_solution_grounded(q, [Fraction(3, 5), Fraction(3, 4), Fraction(7, 20), p_a_given_b])
    return VerificationRecord(q["id"], f"B{q['tier']}", "demorgan_venn_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-02")
def verify_mat_08_02(q: dict[str, Any]) -> VerificationRecord:
    p1 = Fraction(3, 4)
    p2 = Fraction(2, 3)

    # Method 1: Algebraic independence formulas
    p_none = (1 - p1) * (1 - p2)
    p_at_least_one = 1 - p_none
    p_exactly_one = p1 * (1 - p2) + (1 - p1) * p2
    ans_m1 = p_exactly_one / p_at_least_one

    # Method 2: Full 4-outcome independent probability table
    table = {
        (True, True): p1 * p2,
        (True, False): p1 * (1 - p2),
        (False, True): (1 - p1) * p2,
        (False, False): (1 - p1) * (1 - p2),
    }
    require(sum(table.values()) == 1, "Joint table must sum to 1")
    cond_prob = sum(v for (a, b), v in table.items() if a or b)
    fav_prob = sum(v for (a, b), v in table.items() if a ^ b)
    ans_m2 = fav_prob / cond_prob
    require(ans_m1 == ans_m2 == Fraction(5, 11), "Method mismatch in MAT-08-02")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [Fraction(1, 12), Fraction(11, 12), Fraction(5, 12), ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "independent_sensors_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-03")
def verify_mat_08_03(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive enumeration of all 36 ordered dice outcomes
    omega = list(itertools.product(range(1, 7), repeat=2))
    require(len(omega) == 36, "Two dice space must have 36 outcomes")
    cond = [(a, b) for (a, b) in omega if (a + b) % 2 == 0 and (a * b) > 12]
    fav = [(a, b) for (a, b) in cond if (a % 2 == 1) or (b % 2 == 1)]
    ans_m1 = Fraction(len(fav), len(cond))

    # Method 2: Parity partition (both even vs both odd)
    both_even = [(a, b) for a in (2, 4, 6) for b in (2, 4, 6) if a * b > 12]
    both_odd = [(a, b) for a in (1, 3, 5) for b in (1, 3, 5) if a * b > 12]
    require(len(both_even) == 4 and len(both_odd) == 3, "Parity counts mismatch")
    ans_m2 = Fraction(len(both_odd), len(both_even) + len(both_odd))
    require(ans_m1 == ans_m2 == Fraction(3, 7), "Method mismatch in MAT-08-03")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [36, 4, 3, 7, ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dice_reduced_space_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# TIER 2 (MAT-08-04 .. MAT-08-10)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-08-04")
def verify_mat_08_04(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-08-04 svg must be groupedBarChart")
        require(svg["categories"] == ["Mavi", "Yeşil", "Turuncu", "Mor"], "Category mismatch")
        require(len(svg["series"]) == 2, "Expected 2 bar series")
        exp_vals = svg["series"][0]["values"]
        teo_vals = svg["series"][1]["values"]
        require(sum(exp_vals) == 200 and sum(teo_vals) == 200, "Bar counts must each sum to 200")
        require(exp_vals == [65, 75, 45, 15], f"Unexpected experimental values: {exp_vals}")
        require(teo_vals == [80, 60, 40, 20], f"Unexpected theoretical values: {teo_vals}")

    assert_svg_synced(q, check_svg)

    cats = q["svgSpec"]["categories"]
    exp_map = dict(zip(cats, q["svgSpec"]["series"][0]["values"]))
    teo_map = dict(zip(cats, q["svgSpec"]["series"][1]["values"]))

    # Compute directly from SVG data
    p1 = Fraction(exp_map["Yeşil"], exp_map["Yeşil"] + exp_map["Turuncu"])
    p2 = Fraction(teo_map["Yeşil"], teo_map["Yeşil"] + teo_map["Turuncu"])
    diff = p1 - p2

    # Method 2: via full unconditional probabilities P(Yesil and K') / P(K')
    p1_m2 = Fraction(exp_map["Yeşil"], 200) / (1 - Fraction(exp_map["Mavi"] + exp_map["Mor"], 200))
    p2_m2 = Fraction(teo_map["Yeşil"], 200) / (1 - Fraction(teo_map["Mavi"] + teo_map["Mor"], 200))
    require(p1 == p1_m2 == Fraction(5, 8) and p2 == p2_m2 == Fraction(3, 5), "Conditional mismatch")
    require(diff == p1_m2 - p2_m2 == Fraction(1, 40), "Diff mismatch in MAT-08-04")

    res = assert_answer_matches(q, diff)
    assert_solution_grounded(q, [120, 100, Fraction(5, 8), Fraction(3, 5), diff])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_chart_exp_vs_theo", res, q["answer"], True, True, True)


@mc_verifier("MAT-08-05")
def verify_mat_08_05(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "MAT-08-05 svg must be lineChart")
        require(svg["categories"] == ["N=50", "N=100", "N=200", "N=400", "N=500"], "N categories mismatch")
        emp = svg["series"][0]["values"]
        teo = svg["series"][1]["values"]
        require(emp == [58, 52, 48, 44, 42], f"Unexpected empirical curve: {emp}")
        require(teo == [40, 40, 40, 40, 40], f"Unexpected theoretical reference: {teo}")

    assert_svg_synced(q, check_svg)

    ns = [50, 100, 200, 400, 500]
    pcts = q["svgSpec"]["series"][0]["values"]
    cum_success = {}
    for n, pct in zip(ns, pcts):
        val = Fraction(n * pct, 100)
        require(val.denominator == 1, f"Non-integer success count at N={n}: {val}")
        cum_success[n] = val.numerator

    # Check monotonic non-decreasing cumulative counts and feasible block rates
    for n1, n2 in zip(ns, ns[1:]):
        block = cum_success[n2] - cum_success[n1]
        require(0 <= block <= (n2 - n1), f"Infeasible block count between {n1} and {n2}")

    # Method 1: Direct subtraction 201..500
    s_200 = cum_success[200]
    s_500 = cum_success[500]
    ans_m1 = Fraction(s_500 - s_200, 500 - 200)

    # Method 2: Sum of sub-blocks (201..400) + (401..500)
    b1 = cum_success[400] - cum_success[200]
    b2 = cum_success[500] - cum_success[400]
    ans_m2 = Fraction(b1 + b2, 200 + 100)
    require(ans_m1 == ans_m2 == Fraction(19, 50), "Block empirical mismatch in MAT-08-05")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [96, 210, 114, 300, ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cumulative_line_backcalc", res, q["answer"], True, True, True)


@mc_verifier("MAT-08-06")
def verify_mat_08_06(q: dict[str, Any]) -> VerificationRecord:
    # Verify table consistency
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 3, "MAT-08-06 table missing")
    b_val = int(parse_canonical_value(tbl["rows"][0][2]))
    c_val = int(parse_canonical_value(tbl["rows"][1][1]))
    total = int(parse_canonical_value(tbl["rows"][2][3]))
    require((b_val, c_val, total) == (24, 54, 150), "Table cell drift in MAT-08-06")

    # Method 1: Brute-force all positive integer pairs (x, y) satisfying total and independence
    sols = []
    for x in range(1, total):
        y = total - b_val - c_val - x
        if y <= 0:
            continue
        p_9_and_yz = Fraction(x, total)
        p_9 = Fraction(x + b_val, total)
        p_yz = Fraction(x + c_val, total)
        if p_9_and_yz == p_9 * p_yz:
            sols.append((x, y))
    require(sols == [(36, 36)], f"Expected unique solution (36, 36), got {sols}")
    x, y = sols[0]

    # Method 2: Cross-product algebraic equation x + y = 72, x*y = 1296
    s_xy = total - b_val - c_val
    p_xy = b_val * c_val
    disc = s_xy * s_xy - 4 * p_xy
    require(disc == 0, f"Expected discriminant 0 for unique root, got {disc}")
    root = s_xy // 2
    require(root == x == y == 36, "Algebraic root mismatch")

    p_10_given_sg = Fraction(y, b_val + y)
    # By independence, must also equal P(10. Sınıf)
    p_10 = Fraction(c_val + y, total)
    require(p_10_given_sg == p_10 == Fraction(3, 5), "Independence check failed in MAT-08-06")

    res = assert_answer_matches(q, p_10_given_sg)
    assert_solution_grounded(q, [72, 1296, 36, 60, p_10_given_sg])
    return VerificationRecord(q["id"], f"B{q['tier']}", "twoway_indep_unique_root", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-07")
def verify_mat_08_07(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-08-07 svg must be dagGraph")
        w = _edge_weights(svg)
        require(w[("S", "A")] + w[("S", "B")] + w[("S", "C")] == 1, "Branch priors must sum to 1")
        require(w[("A", "O1")] + w[("A", "K1")] == 1, "A branch must sum to 1")
        require(w[("B", "O2")] + w[("B", "K2")] == 1, "B branch must sum to 1")
        require(w[("C", "O3")] + w[("C", "K3")] == 1, "C branch must sum to 1")
        require(
            w == {
                ("S", "A"): Fraction(5, 10),
                ("S", "B"): Fraction(3, 10),
                ("S", "C"): Fraction(2, 10),
                ("A", "O1"): Fraction(9, 10),
                ("A", "K1"): Fraction(1, 10),
                ("B", "O2"): Fraction(8, 10),
                ("B", "K2"): Fraction(2, 10),
                ("C", "O3"): Fraction(7, 10),
                ("C", "K3"): Fraction(3, 10),
            },
            "DAG edge weights drifted from MAT-08-07 specification",
        )

    assert_svg_synced(q, check_svg)
    w = _edge_weights(q["svgSpec"])

    # Method 1: Direct Bayes from SVG edge weights
    p_a_k = w[("S", "A")] * w[("A", "K1")]
    p_b_k = w[("S", "B")] * w[("B", "K2")]
    p_c_k = w[("S", "C")] * w[("C", "K3")]
    p_k = p_a_k + p_b_k + p_c_k
    p_a_given_k = p_a_k / p_k

    # Method 2: Complement check on all 6 leaves summing to 1
    p_o = (
        w[("S", "A")] * w[("A", "O1")]
        + w[("S", "B")] * w[("B", "O2")]
        + w[("S", "C")] * w[("C", "O3")]
    )
    require(p_k + p_o == 1, "All 6 leaf probabilities must sum to 1")
    require(p_k == Fraction(17, 100) and p_a_given_k == Fraction(5, 17), "Bayes mismatch in MAT-08-07")

    res = assert_answer_matches(q, p_a_given_k)
    assert_solution_grounded(q, ["0{,}05", "0{,}06", "0{,}17", p_a_given_k])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tree_dag_bayes", res, q["answer"], True, True, True)


@mc_verifier("MAT-08-08")
def verify_mat_08_08(q: dict[str, Any]) -> VerificationRecord:
    balls = ["R"] * 5 + ["B"] * 4 + ["Y"] * 3

    # Method 1: Brute-force all C(12, 3) = 220 combinations
    combos = list(itertools.combinations(balls, 3))
    require(len(combos) == 220, "Expected 220 combinations")
    two_colors = [c for c in combos if len(set(c)) == 2]
    two_colors_no_y = [c for c in two_colors if "Y" not in c]
    ans_m1 = Fraction(len(two_colors_no_y), len(two_colors))

    # Method 2: Brute-force all P(12, 3) = 1320 ordered draws (without replacement)
    perms = list(itertools.permutations(balls, 3))
    require(len(perms) == 1320, "Expected 1320 permutations")
    p_two = sum(1 for p in perms if len(set(p)) == 2)
    p_two_no_y = sum(1 for p in perms if len(set(p)) == 2 and "Y" not in p)
    ans_m2 = Fraction(p_two_no_y, p_two)

    # Method 3: Exact combinatorial formulas
    n_two_exact = math.comb(12, 3) - (math.comb(5, 3) + math.comb(4, 3) + math.comb(3, 3)) - (5 * 4 * 3)
    n_fav_exact = math.comb(5, 2) * math.comb(4, 1) + math.comb(5, 1) * math.comb(4, 2)
    ans_m3 = Fraction(n_fav_exact, n_two_exact)
    require(ans_m1 == ans_m2 == ans_m3 == Fraction(14, 29), "Triple method mismatch in MAT-08-08")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [220, 15, 60, 145, 70, ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "urn_no_replace_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-09")
def verify_mat_08_09(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 3, "MAT-08-09 table missing")
    tp = int(parse_canonical_value(tbl["rows"][0][1]))
    fn = int(parse_canonical_value(tbl["rows"][0][2]))
    h_tot = int(parse_canonical_value(tbl["rows"][0][3]))
    fp = int(parse_canonical_value(tbl["rows"][1][1]))
    tn = int(parse_canonical_value(tbl["rows"][1][2]))
    hp_tot = int(parse_canonical_value(tbl["rows"][1][3]))
    pos_tot = int(parse_canonical_value(tbl["rows"][2][1]))
    neg_tot = int(parse_canonical_value(tbl["rows"][2][2]))
    grand = int(parse_canonical_value(tbl["rows"][2][3]))

    require(tp + fn == h_tot == 40, "Row 1 sum mismatch")
    require(fp + tn == hp_tot == 460, "Row 2 sum mismatch")
    require(tp + fp == pos_tot == 80, "Col 1 sum mismatch")
    require(fn + tn == neg_tot == 420, "Col 2 sum mismatch")
    require(h_tot + hp_tot == pos_tot + neg_tot == grand == 500, "Grand total mismatch")

    # Method 1: Direct contingency ratios
    sensitivity = Fraction(tp, h_tot)
    ppv = Fraction(tp, pos_tot)
    diff_m1 = sensitivity - ppv

    # Method 2: Bayes identity from prevalence, sensitivity, specificity
    prev = Fraction(h_tot, grand)
    fpr = Fraction(fp, hp_tot)
    ppv_bayes = (prev * sensitivity) / (prev * sensitivity + (1 - prev) * fpr)
    require(ppv == ppv_bayes == Fraction(9, 20), "Bayes PPV mismatch")
    require(diff_m1 == Fraction(9, 20), "Diff mismatch in MAT-08-09")

    res = assert_answer_matches(q, diff_m1)
    assert_solution_grounded(q, [40, 80, 36, Fraction(9, 10), Fraction(9, 20)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "clinical_table_bayes_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-10")
def verify_mat_08_10(q: dict[str, Any]) -> VerificationRecord:
    urn_a = ["W"] * 4 + ["B"] * 2
    urn_b = ["W"] * 3 + ["B"] * 5

    # Method 1: Exhaustive enumeration of all C(6, 2) * 10 = 150 elementary outcomes
    total_outcomes = 0
    wb_outcomes = 0
    same_and_wb = 0
    for transfer in itertools.combinations(urn_a, 2):
        new_b = urn_b + list(transfer)
        is_same = transfer[0] == transfer[1]
        for pick in new_b:
            total_outcomes += 1
            if pick == "W":
                wb_outcomes += 1
                if is_same:
                    same_and_wb += 1
    require(total_outcomes == 150, "Expected 150 elementary outcomes")
    ans_m1 = Fraction(same_and_wb, wb_outcomes)

    # Method 2: Exact law of total probability + Bayes
    p_2w = Fraction(math.comb(4, 2), math.comb(6, 2))
    p_1w1b = Fraction(4 * 2, math.comb(6, 2))
    p_2b = Fraction(math.comb(2, 2), math.comb(6, 2))
    require(p_2w + p_1w1b + p_2b == 1, "Transfer priors must sum to 1")
    j_2w = p_2w * Fraction(5, 10)
    j_1w1b = p_1w1b * Fraction(4, 10)
    j_2b = p_2b * Fraction(3, 10)
    ans_m2 = (j_2w + j_2b) / (j_2w + j_1w1b + j_2b)
    require(ans_m1 == ans_m2 == Fraction(33, 65), "Method mismatch in MAT-08-10")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [15, 30, 32, 3, 65, 33, ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_ball_transfer_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# TIER 3 (MAT-08-11 .. MAT-08-18)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-08-11")
def verify_mat_08_11(q: dict[str, Any]) -> VerificationRecord:
    omega = list(itertools.product(["Y", "T"], repeat=2))
    require(len(omega) == 4, "Expected 4 coin outcomes")
    A = {w for w in omega if w[0] == "Y"}
    B = {w for w in omega if w[1] == "Y"}
    C = {w for w in omega if w[0] == w[1]}

    def prob(ev: set[tuple[str, str]]) -> Fraction:
        return Fraction(len(ev), len(omega))

    s1 = (
        prob(A & B) == prob(A) * prob(B)
        and prob(A & C) == prob(A) * prob(C)
        and prob(B & C) == prob(B) * prob(C)
    )
    p_c_given_ab = prob(C & (A & B)) / prob(A & B)
    s2 = p_c_given_ab == prob(C)
    # Also confirm mutual independence fails
    require(prob(A & B & C) != prob(A) * prob(B) * prob(C), "Triple independence must fail")
    p_aub_given_c = prob((A | B) & C) / prob(C)
    s3 = p_aub_given_c == Fraction(1, 2)

    require((s1, s2, s3) == (True, False, True), f"Unexpected statement truth tuple: {(s1, s2, s3)}")
    res = assert_answer_matches(q, "I ve III")
    assert_solution_grounded(q, [Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pairwise_vs_mutual_indep", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-12")
def verify_mat_08_12(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 3, "MAT-08-12 table missing")
    x_mild = parse_canonical_value(tbl["rows"][0][1])
    y_mild = parse_canonical_value(tbl["rows"][0][2])
    x_sev = parse_canonical_value(tbl["rows"][1][1])
    y_sev = parse_canonical_value(tbl["rows"][1][2])
    x_tot = parse_canonical_value(tbl["rows"][2][1])
    y_tot = parse_canonical_value(tbl["rows"][2][2])

    # Confirm Simpson's paradox holds in the raw table
    require(x_mild == Fraction(18, 20) and y_mild == Fraction(68, 80), "Mild row mismatch")
    require(x_sev == Fraction(32, 80) and y_sev == Fraction(6, 20), "Severe row mismatch")
    require(x_tot == Fraction(50, 100) and y_tot == Fraction(74, 100), "Total row mismatch")
    require(x_mild > y_mild and x_sev > y_sev and x_tot < y_tot, "Simpson paradox condition violated")

    # Method 1: Exact rational equation (32 + (9/10)*n) / (80 + n) = 74/100
    target = y_tot
    n_exact = (80 * target - 32) / (x_mild - target)
    require(n_exact.denominator == 1, f"Non-integer n={n_exact}")
    n_val = n_exact.numerator
    require((x_mild * n_val).denominator == 1, "Mild cured count must be integer")
    inc_m1 = n_val - 20

    # Method 2: Brute-force search over integer increases d in 1..500
    valid_inc = [
        d
        for d in range(1, 501)
        if Fraction(32 + x_mild * (20 + d), 80 + 20 + d) == target
    ]
    require(valid_inc == [inc_m1] == [150], f"Expected unique increase 150, got {valid_inc}")

    res = assert_answer_matches(q, inc_m1)
    assert_solution_grounded(q, ["0{,}74", "0{,}50", 170, 185, 250, 150])
    return VerificationRecord(q["id"], f"B{q['tier']}", "simpson_paradox_balance", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-13")
def verify_mat_08_13(q: dict[str, Any]) -> VerificationRecord:
    p_h0, p_h1 = Fraction(3, 5), Fraction(2, 5)
    t_h0, t_h1 = Fraction(1, 2), Fraction(3, 4)

    # Method 1: Direct ratio P(T1 & T2 & T3) / P(T1 & T2)
    p_2t = p_h0 * (t_h0 ** 2) + p_h1 * (t_h1 ** 2)
    p_3t = p_h0 * (t_h0 ** 3) + p_h1 * (t_h1 ** 3)
    ans_m1 = p_3t / p_2t

    # Method 2: Posterior Bayes updating then predictive expectation
    post_h0 = (p_h0 * (t_h0 ** 2)) / p_2t
    post_h1 = (p_h1 * (t_h1 ** 2)) / p_2t
    require(post_h0 + post_h1 == 1, "Posteriors must sum to 1")
    ans_m2 = post_h0 * t_h0 + post_h1 * t_h1

    require(p_2t == Fraction(3, 8) and p_3t == Fraction(39, 160), "Joint toss mismatch")
    require(post_h0 == Fraction(2, 5) and post_h1 == Fraction(3, 5), "Posterior mismatch")
    require(ans_m1 == ans_m2 == Fraction(13, 20), "Method mismatch in MAT-08-13")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [Fraction(3, 8), Fraction(2, 5), Fraction(3, 5), Fraction(39, 160), ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sequential_bayes_coin_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-14")
def verify_mat_08_14(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-08-14 svg must be dagGraph")
        w = _edge_weights(svg)
        adj: dict[str, list[tuple[str, Fraction]]] = {}
        for (u, v), wt in w.items():
            adj.setdefault(u, []).append((v, wt))
        for internal in ("S", "A", "B", "C"):
            out_sum = sum(wt for _, wt in adj.get(internal, []))
            require(out_sum == 1, f"Outgoing probabilities from {internal} sum to {out_sum} != 1")
        require(
            w == {
                ("S", "A"): Fraction(6, 10),
                ("S", "B"): Fraction(4, 10),
                ("A", "T"): Fraction(4, 10),
                ("A", "C"): Fraction(6, 10),
                ("B", "C"): Fraction(5, 10),
                ("B", "Y"): Fraction(5, 10),
                ("C", "T"): Fraction(5, 10),
                ("C", "Y"): Fraction(5, 10),
            },
            "DAG transition weights drifted in MAT-08-14",
        )

    assert_svg_synced(q, check_svg)
    w = _edge_weights(q["svgSpec"])
    adj: dict[str, list[tuple[str, Fraction]]] = {}
    for (u, v), wt in w.items():
        adj.setdefault(u, []).append((v, wt))

    # Method 1: Exhaustive DFS over all root-to-sink paths from SVG edges
    paths: list[tuple[list[str], Fraction]] = []

    def dfs(node: str, cur_path: list[str], cur_prob: Fraction) -> None:
        if node not in adj:
            paths.append((list(cur_path), cur_prob))
            return
        for nxt, wt in adj[node]:
            dfs(nxt, cur_path + [nxt], cur_prob * wt)

    dfs("S", ["S"], Fraction(1, 1))
    require(sum(p for _, p in paths) == 1, "All sink path probabilities must sum to 1")
    p_t = sum(p for path, p in paths if path[-1] == "T")
    p_c_and_t = sum(p for path, p in paths if path[-1] == "T" and "C" in path)
    ans_m1 = p_c_and_t / p_t

    # Method 2: Forward node-visitation DP in topological order
    visit = {"S": Fraction(1, 1)}
    for u in ("S", "A", "B", "C"):
        for v, wt in adj[u]:
            visit[v] = visit.get(v, Fraction(0, 1)) + visit[u] * wt
    p_t_dp = visit["T"]
    p_c_and_t_dp = visit["C"] * w[("C", "T")]
    ans_m2 = p_c_and_t_dp / p_t_dp

    require(p_t == p_t_dp == Fraction(52, 100), "P(T) mismatch")
    require(p_c_and_t == p_c_and_t_dp == Fraction(28, 100), "P(C and T) mismatch")
    require(ans_m1 == ans_m2 == Fraction(7, 13), "Method mismatch in MAT-08-14")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, ["0{,}24", "0{,}18", "0{,}10", "0{,}52", "0{,}28", ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_dfs_dp_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-08-15")
def verify_mat_08_15(q: dict[str, Any]) -> VerificationRecord:
    # Solve a(1-b) = 1/4, (1-a)b = 1/6, (1-a)(1-b) < 1/4
    # Method 1: Quadratic formula on 12*b^2 - 11*b + 2 = 0
    disc = 11 * 11 - 4 * 12 * 2
    s_disc = math.isqrt(disc)
    require(s_disc * s_disc == disc == 25, "Discriminant must be 25")
    cand_b = [Fraction(11 - s_disc, 24), Fraction(11 + s_disc, 24)]
    valid_pairs = []
    for b in cand_b:
        a = b + Fraction(1, 12)
        require(0 < a < 1 and 0 < b < 1, "Probabilities must be in (0, 1)")
        require(a * (1 - b) == Fraction(1, 4) and (1 - a) * b == Fraction(1, 6), "System check failed")
        if (1 - a) * (1 - b) < Fraction(1, 4):
            valid_pairs.append((a, b))
    require(valid_pairs == [(Fraction(3, 4), Fraction(2, 3))], f"Expected unique pair, got {valid_pairs}")
    a, b = valid_pairs[0]

    # Method 2: Grid check over all fractions with denominator dividing 12
    grid_pairs = []
    for num_a in range(1, 12):
        for num_b in range(1, 12):
            fa, fb = Fraction(num_a, 12), Fraction(num_b, 12)
            if fa * (1 - fb) == Fraction(1, 4) and (1 - fa) * fb == Fraction(1, 6) and (1 - fa) * (1 - fb) < Fraction(1, 4):
                grid_pairs.append((fa, fb))
    require(grid_pairs == valid_pairs, "Grid cross-check failed")

    p_union = 1 - (1 - a) * (1 - b)
    ans = a / p_union
    require(p_union == Fraction(11, 12) and ans == Fraction(9, 11), "Conditional mismatch in MAT-08-15")

    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, [Fraction(1, 12), Fraction(3, 4), Fraction(2, 3), Fraction(11, 12), ans])
    return VerificationRecord(q["id"], f"B{q['tier']}", "indep_quadratic_filter", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-16")
def verify_mat_08_16(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 2, "MAT-08-16 table missing")
    p_s1_i = parse_canonical_value(tbl["rows"][0][1])
    p_s2_i = parse_canonical_value(tbl["rows"][0][2])
    p_s1_ni = parse_canonical_value(tbl["rows"][1][1])
    p_s2_ni = parse_canonical_value(tbl["rows"][1][2])
    require(
        (p_s1_i, p_s2_i, p_s1_ni, p_s2_ni) == (Fraction(4, 5), Fraction(3, 4), Fraction(1, 5), Fraction(1, 10)),
        "Sensor probability table drift in MAT-08-16",
    )

    p_i = Fraction(1, 10)
    p_ni = 1 - p_i

    # Method 1: Direct conditional independence joint Bayes
    p_k_i = p_s1_i * p_s2_i
    p_k_ni = p_s1_ni * p_s2_ni
    p_i_and_k = p_i * p_k_i
    p_ni_and_k = p_ni * p_k_ni
    ans_m1 = p_i_and_k / (p_i_and_k + p_ni_and_k)

    # Method 2: Sequential two-step Bayes update (first observe S1, then observe S2)
    post_after_s1 = (p_i * p_s1_i) / (p_i * p_s1_i + p_ni * p_s1_ni)
    ans_m2 = (post_after_s1 * p_s2_i) / (post_after_s1 * p_s2_i + (1 - post_after_s1) * p_s2_ni)

    require(ans_m1 == ans_m2 == Fraction(10, 13), "Method mismatch in MAT-08-16")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [Fraction(3, 5), Fraction(1, 50), Fraction(39, 500), ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_sensor_bayes_seq", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-17")
def verify_mat_08_17(q: dict[str, Any]) -> VerificationRecord:
    digits = [0, 1, 2, 3, 4, 5, 6]

    # Method 1: Exhaustive brute-force over all 3-digit numbers with distinct digits from A
    valid_3digit = [
        100 * d1 + 10 * d2 + d3
        for d1, d2, d3 in itertools.permutations(digits, 3)
        if d1 != 0
    ]
    div6 = [n for n in valid_3digit if n % 6 == 0]
    div12 = [n for n in div6 if n % 4 == 0]
    ans_m1 = Fraction(len(div12), len(div6))

    # Method 2: Units-digit case-by-case count check
    by_unit_6 = {u: sum(1 for n in div6 if n % 10 == u) for u in (0, 2, 4, 6)}
    by_unit_12 = {u: sum(1 for n in div12 if n % 10 == u) for u in (0, 2, 4, 6)}
    require(by_unit_6 == {0: 10, 2: 10, 4: 10, 6: 9}, f"Units-digit div6 mismatch: {by_unit_6}")
    require(by_unit_12 == {0: 5, 2: 4, 4: 6, 6: 4}, f"Units-digit div12 mismatch: {by_unit_12}")
    ans_m2 = Fraction(sum(by_unit_12.values()), sum(by_unit_6.values()))
    require(ans_m1 == ans_m2 == Fraction(19, 39), "Method mismatch in MAT-08-17")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [39, 19, 306, ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "counting_div6_div4_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-08-18")
def verify_mat_08_18(q: dict[str, Any]) -> VerificationRecord:
    p_smart = Fraction(2, 3)
    p_rand = Fraction(1, 3)
    servers = ("S1", "S2", "S3", "S4")

    # Method 1: Event-level Bayes on G ("bot reports Güvenli")
    p_a = Fraction(1, 4)
    p_na = Fraction(3, 4)
    p_g_given_a = p_smart * 1 + p_rand * 1
    p_g_given_na = p_smart * 1 + p_rand * Fraction(2, 3)
    ans_m1 = (p_a * p_g_given_a) / (p_a * p_g_given_a + p_na * p_g_given_na)

    # Method 2: Full microscopic state enumeration over (compromised, mode, scanned_server, report)
    joint_safe_any = {s: Fraction(0, 1) for s in servers}
    joint_safe_s2 = {s: Fraction(0, 1) for s in servers}
    for comp in servers:
        prior = Fraction(1, 4)
        others = [s for s in servers if s != "S1"]
        # Smart mode: uniformly picks a safe server among others
        safe_others = [s for s in others if s != comp]
        for picked in safe_others:
            prob = prior * p_smart * Fraction(1, len(safe_others))
            joint_safe_any[comp] += prob
            if picked == "S2":
                joint_safe_s2[comp] += prob
        # Random mode: uniformly picks any server among others and reports truth
        for picked in others:
            prob = prior * p_rand * Fraction(1, len(others))
            if picked != comp:
                joint_safe_any[comp] += prob
                if picked == "S2":
                    joint_safe_s2[comp] += prob

    ans_m2_any = joint_safe_any["S1"] / sum(joint_safe_any.values())
    ans_m2_s2 = joint_safe_s2["S1"] / sum(joint_safe_s2.values())
    require(ans_m1 == ans_m2_any == ans_m2_s2 == Fraction(3, 11), "Hybrid Bayes mismatch in MAT-08-18")

    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, [Fraction(8, 9), Fraction(11, 12), ans_m1])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hybrid_monty_bayes_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# OPEN-ENDED SCENARIO (MAT-08-OE1)
# ---------------------------------------------------------------------------


@oe_verifier("MAT-08-OE1")
def verify_mat_08_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-08-OE1 svg must be dagGraph")
        w = _edge_weights(svg)
        require(w[("S", "H")] + w[("S", "Hp")] == 1, "Prevalence branches must sum to 1")
        require(w[("H", "TP1")] + w[("H", "TN1")] == 1, "H branches must sum to 1")
        require(w[("Hp", "TP2")] + w[("Hp", "TN2")] == 1, "H' branches must sum to 1")
        require(
            w == {
                ("S", "H"): Fraction(1, 10),
                ("S", "Hp"): Fraction(9, 10),
                ("H", "TP1"): Fraction(9, 10),
                ("H", "TN1"): Fraction(1, 10),
                ("Hp", "TP2"): Fraction(2, 10),
                ("Hp", "TN2"): Fraction(8, 10),
            },
            "OE1 tree weights drifted",
        )

    assert_svg_synced(oe, check_svg)
    w = _edge_weights(oe["svgSpec"])

    p_h = w[("S", "H")]
    p_hp = w[("S", "Hp")]
    sens = w[("H", "TP1")]
    fnr = w[("H", "TN1")]
    fpr = w[("Hp", "TP2")]
    spec = w[("Hp", "TN2")]

    # Part (a): Total probability P(T+)
    p_tp = p_h * sens + p_hp * fpr
    require(p_tp == Fraction(27, 100), f"Part a mismatch: {p_tp}")

    # Part (b): Posterior P(H | T+)
    p_h_given_tp = (p_h * sens) / p_tp
    require(p_h_given_tp == Fraction(1, 3), f"Part b mismatch: {p_h_given_tp}")

    # Part (c): Two conditionally independent positive tests (dual method)
    # Method 1: Joint
    j_h_2tp = p_h * (sens ** 2)
    j_hp_2tp = p_hp * (fpr ** 2)
    p_h_given_2tp_m1 = j_h_2tp / (j_h_2tp + j_hp_2tp)
    # Method 2: Sequential update using Part (b) posterior as new prior
    p_h_given_2tp_m2 = (p_h_given_tp * sens) / (p_h_given_tp * sens + (1 - p_h_given_tp) * fpr)
    require(p_h_given_2tp_m1 == p_h_given_2tp_m2 == Fraction(9, 13), "Part c mismatch")

    # Part (d): False negative risk P(H | T-) and expected count in 10,000
    p_tn = p_h * fnr + p_hp * spec
    require(p_tp + p_tn == 1, "P(T+) + P(T-) must equal 1")
    p_h_given_tn = (p_h * fnr) / p_tn
    expected_fn_10k = 10000 * (p_h * fnr)
    require(p_h_given_tn == Fraction(1, 73), f"Part d prob mismatch: {p_h_given_tn}")
    require(expected_fn_10k == 100, f"Part d count mismatch: {expected_fn_10k}")
    # Cross-check via 10000 * P(T-) * P(H | T-)
    require(10000 * p_tn * p_h_given_tn == expected_fn_10k, "Part d cross-check failed")

    assert_open_ended_valid(
        oe,
        [
            "0{,}09",
            "0{,}18",
            "0{,}27",
            "27/100",
            "1/3",
            "0{,}081",
            "0{,}036",
            "0{,}117",
            "9/13",
            "0{,}73",
            "1/73",
            100,
        ],
    )
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution must be >= 220 chars")
    return VerificationRecord(
        oe["id"],
        "OE",
        "medical_tree_dual_bayes",
        "27/100, 1/3, 9/13, 1/73, 100",
        "12p",
        True,
        True,
        True,
    )
