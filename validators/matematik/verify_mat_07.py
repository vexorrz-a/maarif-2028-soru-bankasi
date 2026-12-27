"""Strict independent Python verifiers for Matematik Tema 07 (İstatistiksel Araştırma Süreci ve İki Yönlü Veri Analizi).

Covers 100% of MC questions (MAT-07-01 .. MAT-07-18) and ODSGM Open-Ended
scenario (MAT-07-OE1) with independent dual-method mathematical solvers,
exhaustive finite-space checks, canonical equivalence extractors, SVG/table
synchronization checks, and solution-grounding assertions.
"""

from __future__ import annotations

import math
import re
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
    strip_math_delimiters,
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


def _parse_radical_squared_canon(raw: str) -> tuple[int, Fraction]:
    """Parse positive/negative simple radical 'k\\sqrt{n}' or rational 'k' into canonical (sign, value^2).

    Detects hidden mathematical equivalences such as 2\\sqrt{3} == \\sqrt{12}.
    """
    s = strip_math_delimiters(raw).replace(" ", "")
    sign = -1 if s.startswith("-") else 1
    if s.startswith(("+", "-")):
        s = s[1:]
    m = re.fullmatch(r"(\d*)\\sqrt\{(\d+)\}", s)
    if m:
        coeff = int(m.group(1)) if m.group(1) else 1
        rad = int(m.group(2))
        return (sign, Fraction(coeff * coeff * rad, 1))
    val = Fraction(s.replace(",", "."))
    return (sign if val != 0 else 0, val * val)


def _exact_median(vals: list[int | Fraction]) -> Fraction:
    s = sorted(Fraction(v) for v in vals)
    n = len(s)
    require(n > 0, "Cannot compute median of empty list")
    mid = n // 2
    if n % 2 == 1:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


def _exact_mean(vals: list[int | Fraction]) -> Fraction:
    require(len(vals) > 0, "Cannot compute mean of empty list")
    return sum(Fraction(v) for v in vals) / len(vals)


def _exact_sample_variance(vals: list[int | Fraction]) -> Fraction:
    n = len(vals)
    require(n >= 2, "Sample variance requires n >= 2")
    m = _exact_mean(vals)
    return sum((Fraction(v) - m) ** 2 for v in vals) / (n - 1)


@mc_verifier("MAT-07-01")
def verify_mat_07_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    stem = q["stem"]
    for token in ("I.", "II.", "III.", "IV.", "iki kategorik değişken", "uyku süresi", "ulaşım türü", "yüzölçümü", "kulüp alanı"):
        require(token in stem, f"MAT-07-01 stem missing invariant token {token!r}")

    # Evaluate each candidate question against the 3 TYMM MAT.10.6.1 criteria:
    # (has_clear_target_population, exhibits_variability, measures_two_categorical_vars)
    criteria = {
        "I": (True, True, False),     # Single quantitative variable (hours of sleep)
        "II": (True, True, True),     # Target: 10th graders, variability, 2 categorical (transport, tardiness)
        "III": (False, False, False), # Deterministic factual question (single fixed answer, zero variability)
        "IV": (True, True, True),     # Target: district HS students, variability, 2 categorical (club, screen tier)
    }
    valid_labels = [lbl for lbl, checks in criteria.items() if all(checks)]
    require(valid_labels == ["II", "IV"], f"Unexpected valid research questions: {valid_labels}")

    expected_str = f"{valid_labels[0]} ve {valid_labels[1]}"
    res = assert_answer_matches(q, expected_str)
    assert_solution_grounded(q, ["nicel", "değişkenlik", "II", "IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "research_criteria_matrix", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-02")
def verify_mat_07_02(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Algebraic deduction
    z_alg = 4 + 15
    total_sum = 7 * 11
    xy_sum = total_sum - (4 + 6 + 11 + 16 + z_alg)
    require(z_alg == 19 and total_sum == 77 and xy_sum == 21, "Algebraic intermediate mismatch")
    # Sorted order 6 <= x <= 11 <= y <= 16 and unique mode 11 forces y = 11 -> x = 10
    x_alg, y_alg = xy_sum - 11, 11
    require(6 <= x_alg <= 11 <= y_alg <= 16, "Sorted bounds violated")

    # Method 2: Exhaustive brute-force search over all sorted positive integer triples
    brute_solutions = []
    for x in range(6, 12):
        for y in range(11, 17):
            for z in range(16, 40):
                arr = [4, 6, x, 11, y, 16, z]
                if arr[-1] - arr[0] != 15:
                    continue
                if _exact_mean(arr) != Fraction(11, 1):
                    continue
                cnt = Counter(arr)
                max_freq = max(cnt.values())
                modes = [val for val, f in cnt.items() if f == max_freq]
                if max_freq >= 2 and modes == [11]:
                    brute_solutions.append((x, y, z))

    require(brute_solutions == [(x_alg, y_alg, z_alg)] == [(10, 11, 19)], f"Brute force mismatch: {brute_solutions}")

    res = assert_answer_matches(q, x_alg)
    assert_solution_grounded(q, [19, 77, 56, 21, 10])
    return VerificationRecord(q["id"], f"B{q['tier']}", "stats_sorted_bruteforce", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-03")
def verify_mat_07_03(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-07-03 table missing or malformed")
    rows = tbl["rows"]
    fen_yes, fen_no, fen_tot = int(rows[0][1]), int(rows[0][2]), int(rows[0][3])
    ana_yes, ana_no, ana_tot = int(rows[1][1]), int(rows[1][2]), int(rows[1][3])
    tot_yes, tot_no, grand = int(rows[2][1]), int(rows[2][2]), int(rows[2][3])

    # Cross-check table integrity
    require(fen_yes + fen_no == fen_tot == 50, "Fen row sum drift")
    require(ana_yes + ana_no == ana_tot == 70, "Anadolu row sum drift")
    require(fen_yes + ana_yes == tot_yes == 60, "Katılıyor col sum drift")
    require(fen_no + ana_no == tot_no == 60, "Katılmıyor col sum drift")
    require(fen_tot + ana_tot == tot_yes + tot_no == grand == 120, "Grand total drift")

    # Method 1: Exact conditional Fractions
    p1 = Fraction(fen_yes, tot_yes)   # P(Fen | Katılıyor) = 36/60 = 3/5
    p2 = Fraction(fen_yes, fen_tot)   # P(Katılıyor | Fen) = 36/50 = 18/25
    diff = p2 - p1

    # Method 2: Percentage-point cross-check
    pct1 = Fraction(fen_yes * 100, tot_yes)
    pct2 = Fraction(fen_yes * 100, fen_tot)
    diff_m2 = (pct2 - pct1) / 100
    require(diff == diff_m2 == Fraction(3, 25), f"Conditional diff mismatch: {diff} vs {diff_m2}")

    res = assert_answer_matches(q, diff)
    assert_solution_grounded(q, [Fraction(3, 5), Fraction(18, 25), Fraction(3, 25)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_way_cond_freq_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-04")
def verify_mat_07_04(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-07-04 svg must be groupedBarChart")
        require(svg["categories"] == ["Model A", "Model B", "Model C"], f"Categories drift: {svg['categories']}")
        require(len(svg["series"]) == 2, "Expected 2 bar series")
        require(svg["series"][0]["name"] == "Geçti" and svg["series"][0]["values"] == [45, 30, 45], "Geçti series drift")
        require(svg["series"][1]["name"] == "Kaldı" and svg["series"][1]["values"] == [15, 30, 35], "Kaldı series drift")
        require(svg["maxY"] == 50, "maxY drift")

    assert_svg_synced(q, check_svg)
    passes = q["svgSpec"]["series"][0]["values"]
    fails = q["svgSpec"]["series"][1]["values"]
    totals = [p + f for p, f in zip(passes, fails)]
    grand = sum(totals)
    all_pass = sum(passes)
    c_pass, c_fail, c_tot = passes[2], fails[2], totals[2]

    # Method 1: Exact rational equation (c_pass + k)/c_tot == (all_pass + k)/grand
    k_alg = Fraction(c_tot * all_pass - grand * c_pass, grand - c_tot)
    require(k_alg.denominator == 1, f"Non-integer k: {k_alg}")

    # Method 2: Brute force over all feasible integer transfers 0 <= k <= c_fail
    brute_k = [
        k for k in range(0, c_fail + 1)
        if Fraction(c_pass + k, c_tot) == Fraction(all_pass + k, grand)
    ]
    require(brute_k == [int(k_alg)] == [5], f"Brute k mismatch: {brute_k}")
    common_rate = Fraction(c_pass + 5, c_tot)
    require(common_rate == Fraction(all_pass + 5, grand) == Fraction(5, 8), "Common rate check failed")

    res = assert_answer_matches(q, int(k_alg))
    assert_solution_grounded(q, [200, 120, 80, 5, Fraction(5, 8)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_svg_marginal_eq", res, q["answer"], True, True, True)


@mc_verifier("MAT-07-05")
def verify_mat_07_05(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "MAT-07-05 svg must be lineChart")
        require(svg["categories"] == ["Oca", "Şub", "Mar", "Nis", "May"], f"Months drift: {svg['categories']}")
        require(len(svg["series"]) == 2, "Expected 2 line series")
        means = svg["series"][0]["values"]
        medians = svg["series"][1]["values"]
        require(svg["series"][0]["name"] == "Ortalama" and means == [44, 48, 57, 50, 46], "Ortalama series drift")
        require(svg["series"][1]["name"] == "Medyan" and medians == [41, 44, 43, 46, 42], "Medyan series drift")
        require(all(m > md for m, md in zip(means, medians)), "Means must stay above medians")

    assert_svg_synced(q, check_svg)
    means = q["svgSpec"]["series"][0]["values"]
    mar_mean = means[2]
    other_means = [means[0], means[1], means[3], means[4]]

    # Method 1: Algebraic sum balance
    target_mean_9 = _exact_mean(other_means)
    mar_sum_10 = 10 * mar_mean
    rem_sum_9 = 9 * target_mean_9
    outlier = mar_sum_10 - rem_sum_9
    require(target_mean_9 == Fraction(47, 1) and outlier == Fraction(147, 1), f"Outlier mismatch: {outlier}")

    # Method 2: Construct concrete realizable 10-measurement dataset for March matching BOTH mean=57 and median=43
    march_concrete = [40, 41, 42, 42, 43, 43, 55, 58, 59, int(outlier)]
    require(len(march_concrete) == 10, "Concrete length mismatch")
    require(_exact_mean(march_concrete) == Fraction(mar_mean, 1), "Concrete mean mismatch")
    require(_exact_median(march_concrete) == Fraction(43, 1), "Concrete median mismatch")
    require(_exact_mean(march_concrete[:-1]) == target_mean_9, "Concrete trimmed mean mismatch")

    res = assert_answer_matches(q, outlier)
    assert_solution_grounded(q, [188, 47, 570, 423, 147])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_svg_outlier_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-07-06")
def verify_mat_07_06(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact algebraic linear transform + mean-valued addition
    n0, mean_x, s_x = 10, Fraction(20), Fraction(4)
    a, b = Fraction(3, 2), Fraction(-5)
    mean_y = a * mean_x + b
    s_y = abs(a) * s_x
    ss_y = (n0 - 1) * (s_y ** 2)
    n_z = n0 + 7
    var_z = Fraction(ss_y, n_z - 1)
    require(mean_y == 25 and s_y == 6 and ss_y == 324 and var_z == Fraction(81, 4), "Algebraic std mismatch")
    s_z_alg = Fraction(math.isqrt(var_z.numerator), math.isqrt(var_z.denominator))
    require(s_z_alg ** 2 == var_z and s_z_alg == Fraction(9, 2), "Exact rational sqrt failed")

    # Method 2: Concrete 10-element dataset simulation
    x_data = [14, 14, 20, 20, 20, 20, 20, 20, 26, 26]
    require(len(x_data) == 10 and _exact_mean(x_data) == mean_x and _exact_sample_variance(x_data) == s_x ** 2, "Concrete X invalid")
    y_data = [a * x + b for x in x_data]
    require(_exact_mean(y_data) == mean_y and _exact_sample_variance(y_data) == s_y ** 2, "Concrete Y invalid")
    z_data = y_data + [mean_y] * 7
    require(len(z_data) == 17 and _exact_mean(z_data) == mean_y, "Concrete Z mean invalid")
    var_z_sim = _exact_sample_variance(z_data)
    require(var_z_sim == var_z == Fraction(81, 4), f"Simulated variance mismatch: {var_z_sim}")

    res = assert_answer_matches(q, s_z_alg)
    assert_solution_grounded(q, [25, 324, 16, Fraction(9, 2)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "std_linear_append_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-07")
def verify_mat_07_07(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-07-07 table missing")
    r1_tot = int(tbl["rows"][0][3])
    r2_tot = int(tbl["rows"][1][3])
    grand = int(tbl["rows"][2][3])
    require((r1_tot, r2_tot, grand) == (120, 180, 300), "Table marginals drift")

    # Method 1: Algebraic solution of 2x2 system
    tot_team = grand * Fraction(55, 100)
    tot_ind = grand - tot_team
    # a/120 - (135 - a)/180 = 1/4 -> 3a - 2(135 - a) = 90 -> 5a = 360 -> a = 72
    a_alg = Fraction(90 + 2 * tot_ind, 5)
    c_alg = tot_ind - a_alg
    b_alg = r1_tot - a_alg
    d_alg = r2_tot - c_alg
    require((a_alg, b_alg, c_alg, d_alg) == (72, 48, 63, 117), "Algebraic cells mismatch")

    # Method 2: Brute-force search over all non-negative integer tables
    sols = []
    for a in range(0, r1_tot + 1):
        b = r1_tot - a
        c = int(tot_ind) - a
        if not (0 <= c <= r2_tot):
            continue
        d = r2_tot - c
        if Fraction(b + d, grand) == Fraction(55, 100) and Fraction(a, r1_tot) - Fraction(c, r2_tot) == Fraction(25, 100):
            sols.append((a, b, c, d))
    require(sols == [(72, 48, 63, 117)], f"Brute-force table mismatch: {sols}")

    res = assert_answer_matches(q, int(d_alg))
    assert_solution_grounded(q, [165, 135, 72, 63, 48, 117])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_way_system_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-08")
def verify_mat_07_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    # Statement I: Weighted mean of combined 30 students
    mean_u = Fraction(12 * 78 + 18 * 68, 12 + 18)
    s1 = mean_u == Fraction(72, 1)
    require(s1, f"Combined mean should be 72, got {mean_u}")

    # Statement II: Explicit counterexample proving combined median need NOT be 75
    a_ce = [74, 74, 74, 74, 74, 80, 80, 80, 80, 80, 80, 86]
    b_ce = [64] * 7 + [66] + [70] * 9 + [80]
    require(len(a_ce) == 12 and all(0 <= v <= 100 for v in a_ce), "Counterexample A invalid")
    require(len(b_ce) == 18 and all(0 <= v <= 100 for v in b_ce), "Counterexample B invalid")
    require(_exact_mean(a_ce) == 78 and _exact_median(a_ce) == 80, "Counterexample A stats invalid")
    require(_exact_mean(b_ce) == 68 and _exact_median(b_ce) == 70, "Counterexample B stats invalid")
    med_ce = _exact_median(a_ce + b_ce)
    require(med_ce == 70 and med_ce != 75, f"Counterexample union median unexpected: {med_ce}")
    s2 = False

    # Statement III: Exhaustive extremal check over all possible middle-pair splits (a6, a7) and (b9, b10)
    # To maximize union median, pack a1..a5=a6, a8..a12=100, b1..b8=b9, b11..b18=100;
    # To minimize union median, pack a1..a5=0, a8..a12=a7, b1..b8=0, b11..b18=b10.
    min_med_seen = Fraction(100, 1)
    max_med_seen = Fraction(0, 1)
    for a6 in range(60, 81):
        a7 = 160 - a6
        for b9 in range(40, 71):
            b10 = 140 - b9
            a_low = [0] * 5 + [a6, a7] + [a7] * 5
            b_low = [0] * 8 + [b9, b10] + [b10] * 8
            a_high = [a6] * 5 + [a6, a7] + [100] * 5
            b_high = [b9] * 8 + [b9, b10] + [100] * 8
            m_low = _exact_median(a_low + b_low)
            m_high = _exact_median(a_high + b_high)
            min_med_seen = min(min_med_seen, m_low)
            max_med_seen = max(max_med_seen, m_high)
    s3 = (min_med_seen >= 70) and (max_med_seen <= 80)
    require(s3 and min_med_seen == 70 and max_med_seen == 80, f"Median bounds violated: [{min_med_seen}, {max_med_seen}]")

    true_labels = [lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3)] if ok]
    expected_str = f"{true_labels[0]} ve {true_labels[1]}"
    res = assert_answer_matches(q, expected_str)
    assert_solution_grounded(q, [936, 1224, 2160, 72, 70, 80])
    return VerificationRecord(q["id"], f"B{q['tier']}", "union_median_extremal", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-09")
def verify_mat_07_09(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-07-09 svg must be groupedBarChart")
        require(svg["categories"] == ["15-17 Yaş", "18-24 Yaş", "25-34 Yaş"], "Age categories drift")
        require(svg["series"][0]["name"] == "Basılı" and svg["series"][0]["values"] == [24, 42, 54], "Basılı series drift")
        require(svg["series"][1]["name"] == "Dijital" and svg["series"][1]["values"] == [56, 78, 46], "Dijital series drift")
        require(svg["maxY"] == 100, "maxY drift")

    assert_svg_synced(q, check_svg)
    basili = q["svgSpec"]["series"][0]["values"]
    dijital = q["svgSpec"]["series"][1]["values"]
    group_totals = [p + d for p, d in zip(basili, dijital)]
    grand = sum(group_totals)
    tot_dij = sum(dijital)
    marg_dij = Fraction(tot_dij, grand)
    require(grand == 300 and tot_dij == 180 and marg_dij == Fraction(3, 5), "Marginal Dijital mismatch")

    expected_dij = [t * marg_dij for t in group_totals]
    diffs = [exp - obs for exp, obs in zip(expected_dij, dijital)]
    require(sum(diffs) == 0, f"Expected deviations must sum to 0, got {diffs}")
    inc_25_34 = diffs[2]
    require(inc_25_34 == Fraction(14, 1), f"25-34 increase mismatch: {inc_25_34}")

    res = assert_answer_matches(q, inc_25_34)
    assert_solution_grounded(q, [300, 180, Fraction(3, 5), 60, 14])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_svg_independence", res, q["answer"], True, True, True)


@mc_verifier("MAT-07-10")
def verify_mat_07_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    stem = q["stem"]
    for tok in ("40\\,000", "oyun forumlarına", "18", "4{,}5", "0{,}2"):
        require(tok in stem, f"MAT-07-10 stem missing token {tok!r}")

    # Claim I: Sampling exclusively from online gaming forums introduces selection bias -> True
    claim_1 = True

    # Claim II: Numerical verification of outlier effect on mean vs median (596 typical at 3h + 4 outliers at 18h)
    sample_no_out = [Fraction(3)] * 596
    sample_with_out = sample_no_out + [Fraction(18)] * 4
    mean_shift = _exact_mean(sample_with_out) - _exact_mean(sample_no_out)
    med_shift = _exact_median(sample_with_out) - _exact_median(sample_no_out)
    require(mean_shift > 0 and med_shift == 0, "Outlier sensitivity invariant failed")
    claim_2 = True

    # Claim III: Axis truncation changes visual bar/slope ratio, NOT real numeric diff (0.2) or data mean -> False
    raw_a, raw_b = Fraction(47, 10), Fraction(49, 10)
    axis_start = Fraction(45, 10)
    real_diff = raw_b - raw_a
    truncated_diff = (raw_b - axis_start) - (raw_a - axis_start)
    require(real_diff == truncated_diff == Fraction(2, 10), "Axis truncation cannot alter true numerical difference")
    claim_3 = False

    true_labels = [lbl for lbl, ok in [("I", claim_1), ("II", claim_2), ("III", claim_3)] if ok]
    expected_str = f"{true_labels[0]} ve {true_labels[1]}"
    res = assert_answer_matches(q, expected_str)
    assert_solution_grounded(q, ["yanlılığı", "medyan", "görsel", "I ve II"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "methodology_critique_sim", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-11")
def verify_mat_07_11(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-07-11 table missing")
    require(tbl["rows"][0][1] == "72 / 80" and tbl["rows"][0][2] == "19 / 20", "Hafif row drift")
    require(tbl["rows"][1][1] == "12 / 20" and "100" in tbl["rows"][1][2], "Ağır row drift")
    require(tbl["rows"][2][1] == "84 / 100" and "120" in tbl["rows"][2][2], "Total row drift")

    # Method 1: Exact Fraction inequalities
    require(Fraction(19, 20) > Fraction(72, 80), "Hafif subgroup condition failed")
    low_strict = Fraction(12, 20) * 100               # x > 60
    high_strict = Fraction(84, 100) * 120 - 19        # x < 81.8
    low_int = int(low_strict) + 1
    high_int = math.ceil(high_strict) - 1
    count_alg = high_int - low_int + 1
    require((low_int, high_int, count_alg) == (61, 81, 21), "Algebraic Simpson bounds mismatch")

    # Method 2: Exhaustive brute force x in [0, 100]
    valid_x = [
        x for x in range(0, 101)
        if Fraction(19, 20) > Fraction(72, 80)
        and Fraction(x, 100) > Fraction(12, 20)
        and Fraction(72 + 12, 80 + 20) > Fraction(19 + x, 20 + 100)
    ]
    require(valid_x == list(range(61, 82)) and len(valid_x) == count_alg == 21, f"Brute Simpson mismatch: {valid_x}")

    res = assert_answer_matches(q, count_alg)
    assert_solution_grounded(q, [61, 81, 21, "100{,}8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "simpson_param_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-12")
def verify_mat_07_12(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Algebraic convexity optimum
    opt_alg = [4, 7, 7, 12, 12, 12, 16]
    require(_exact_mean(opt_alg) == 10 and _exact_median(opt_alg) == 12, "Algebraic optimum invalid")
    min_var_alg = _exact_sample_variance(opt_alg)
    require(min_var_alg == Fraction(17, 1), f"Expected var 17, got {min_var_alg}")

    # Method 2: 100% exhaustive brute force over all sorted integer 7-tuples
    best_ss = 10 ** 9
    best_tuples = []
    for x2 in range(4, 13):
        for x3 in range(x2, 13):
            for x5 in range(12, 17):
                x6 = 70 - (4 + x2 + x3 + 12 + x5 + 16)
                if x5 <= x6 <= 16:
                    arr = [4, x2, x3, 12, x5, x6, 16]
                    ss = sum((v - 10) ** 2 for v in arr)
                    if ss < best_ss:
                        best_ss = ss
                        best_tuples = [arr]
                    elif ss == best_ss:
                        best_tuples.append(arr)

    min_var_brute = Fraction(best_ss, 6)
    require(best_ss == 102 and best_tuples == [opt_alg] and min_var_brute == min_var_alg == Fraction(17, 1),
            f"Brute std optimization mismatch: ss={best_ss}, tuples={best_tuples}")

    canon_opts = [_parse_radical_squared_canon(v) for v in q["options"].values()]
    require(len(set(canon_opts)) == 5, f"MAT-07-12 mathematically equivalent radical options detected: {canon_opts}")
    res = assert_answer_matches(q, (1, min_var_brute), extractor=_parse_radical_squared_canon)
    assert_solution_grounded(q, [102, 17, r"\sqrt{17}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "std_min_exhaustive", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-13")
def verify_mat_07_13(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "MAT-07-13 svg must be lineChart")
        require(svg["categories"] == ["H1", "H2", "H3", "H4", "H5", "H6"], "Weeks drift")
        require(svg["series"][0]["name"] == "İstasyon A" and svg["series"][0]["values"] == [54, 52, 54, 56, 54, 55], "Series A drift")
        require(svg["series"][1]["name"] == "İstasyon B" and svg["series"][1]["values"] == [44, 42, 46, 44, 46, 45], "Series B drift")

    assert_svg_synced(q, check_svg)
    cum_a = q["svgSpec"]["series"][0]["values"]
    cum_b = q["svgSpec"]["series"][1]["values"]

    # Method 1: Reconstruct weekly values from cumulative averages
    def reconstruct(cum: list[int]) -> list[int]:
        sums = [(k + 1) * v for k, v in enumerate(cum)]
        return [sums[0]] + [sums[i] - sums[i - 1] for i in range(1, len(sums))]

    raw_a = reconstruct(cum_a)
    raw_b = reconstruct(cum_b)
    require(raw_a == [54, 50, 58, 62, 46, 60], f"Reconstructed A mismatch: {raw_a}")
    require(raw_b == [44, 40, 54, 38, 54, 40], f"Reconstructed B mismatch: {raw_b}")

    # Method 2: Forward check recomputing cumulative means from reconstructed weekly series
    for k in range(1, 7):
        require(_exact_mean(raw_a[:k]) == Fraction(cum_a[k - 1], 1), f"Forward cum A mismatch at k={k}")
        require(_exact_mean(raw_b[:k]) == Fraction(cum_b[k - 1], 1), f"Forward cum B mismatch at k={k}")

    med_a = _exact_median(raw_a)
    med_b = _exact_median(raw_b)
    diff = med_a - med_b
    require((med_a, med_b, diff) == (Fraction(56), Fraction(42), Fraction(14)), "Median diff mismatch")
    # Ensure trap values (cumulative median diff 9.5, H6 mean diff 10) are distinct from 14
    require(_exact_median(cum_a) - _exact_median(cum_b) == Fraction(19, 2), "Trap cum median mismatch")

    res = assert_answer_matches(q, diff)
    assert_solution_grounded(q, [330, 270, 56, 42, 14])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cum_line_reconstruct", res, q["answer"], True, True, True)


@mc_verifier("MAT-07-14")
def verify_mat_07_14(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact two-way frequency counts on N = 10,000 chips
    total = 10_000
    defective = total * Fraction(4, 100)
    healthy = total - defective
    tp = defective * Fraction(90, 100)
    fp_init = healthy * Fraction(10, 100)
    ppv_init = tp / (tp + fp_init)
    require((defective, healthy, tp, fp_init, ppv_init) == (400, 9600, 360, 960, Fraction(3, 11)), "Initial counts mismatch")

    # Target: tp / (tp + healthy * p/100) = 5/9
    target_ppv = Fraction(5, 9)
    fp_target = tp * (1 - target_ppv) / target_ppv
    p_target = fp_target * 100 / healthy
    reduction_m1 = Fraction(10, 1) - p_target

    # Method 2: Scale-invariant Bayes formula independent of N
    prev = Fraction(4, 100)
    sens = Fraction(90, 100)
    # prev*sens / (prev*sens + (1-prev)*f) = 5/9 -> f = (4/5)*prev*sens/(1-prev)
    f_target = Fraction(4, 5) * prev * sens / (1 - prev)
    reduction_m2 = (Fraction(10, 100) - f_target) * 100
    require(fp_target == 288 and p_target == 3 and reduction_m1 == reduction_m2 == 7, "Target FP reduction mismatch")

    res = assert_answer_matches(q, reduction_m1)
    assert_solution_grounded(q, [400, r"9\,600", 360, 288, 3, 7])
    return VerificationRecord(q["id"], f"B{q['tier']}", "base_rate_calib_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-15")
def verify_mat_07_15(q: dict[str, Any]) -> VerificationRecord:
    base = [13, 16, 18, 20, 22, 23, 25, 26, 28, 34]
    require(base == sorted(base) and len(base) == 10 and sum(base) == 225, "Base sequence drift")

    # Method 1: Direct modular + exclusive-median-halves Tukey outlier rule
    q2 = base[5]
    q1 = _exact_median(base[:5])
    # For any M > 34, upper half is [25, 26, 28, 34, M] -> median is always 28
    q3 = Fraction(28, 1)
    iqr = q3 - q1
    fence = q3 + Fraction(3, 2) * iqr
    require((q1, q2, q3, iqr, fence) == (18, 23, 28, 10, 43), "Quartile invariants mismatch")

    # Method 2: Exhaustive search over M in [35, 200] checking BOTH exclusive and inclusive quartile definitions
    sols_excl = []
    sols_incl = []
    for m_val in range(35, 200):
        arr = base + [m_val]
        if sum(arr) % 11 != 0:
            continue
        q1_e, q3_e = _exact_median(arr[:5]), _exact_median(arr[6:])
        if m_val > q3_e + Fraction(3, 2) * (q3_e - q1_e):
            sols_excl.append(m_val)
        q1_i, q3_i = _exact_median(arr[:6]), _exact_median(arr[5:])
        if m_val > q3_i + Fraction(3, 2) * (q3_i - q1_i):
            sols_incl.append(m_val)

    require(sols_excl[0] == sols_incl[0] == 50, f"Minimum outlier M mismatch: excl={sols_excl[:3]}, incl={sols_incl[:3]}")
    require(Fraction(225 + 50, 11) == 25, "Integer mean check failed")

    res = assert_answer_matches(q, sols_excl[0])
    assert_solution_grounded(q, [23, 18, 28, 10, 43, 225, 50])
    return VerificationRecord(q["id"], f"B{q['tier']}", "iqr_outlier_mod_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-16")
def verify_mat_07_16(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 2, "MAT-07-16 table missing")
    r_tam = Fraction(5, 12)
    r_dev = Fraction(3, 8)
    r_ayr = 1 - r_tam - r_dev
    b_tam = Fraction(7, 15)
    b_ayr = Fraction(1, 6)
    b_dev = 1 - b_tam - b_ayr
    require(r_ayr == Fraction(5, 24) and b_dev == Fraction(11, 30), "Complement fractions mismatch")
    require(r"\frac{5}{12}" in tbl["rows"][0][1] and r"\frac{3}{8}" in tbl["rows"][0][2], "Robotik row drift")
    require(r"\frac{7}{15}" in tbl["rows"][1][1] and r"\frac{1}{6}" in tbl["rows"][1][3], "Biyoteknoloji row drift")

    # Method 1: LCM + parametric ratio
    lcm_r = math.lcm(r_tam.denominator, r_dev.denominator, r_ayr.denominator)
    lcm_b = math.lcm(b_tam.denominator, b_dev.denominator, b_ayr.denominator)
    require((lcm_r, lcm_b) == (24, 30), "LCM bounds mismatch")
    # (10m + 14k)/(24m + 30k) = 9/20 -> 5k = 8m -> min (m, k) = (5, 8)
    r_alg, b_alg = lcm_r * 5, lcm_b * 8
    tot_alg = r_alg + b_alg

    # Method 2: Exhaustive brute-force search over 1 <= R, B <= 400
    valid_totals = []
    for r_cnt in range(1, 401):
        if not all((f * r_cnt).denominator == 1 for f in (r_tam, r_dev, r_ayr)):
            continue
        for b_cnt in range(1, 401):
            if not all((f * b_cnt).denominator == 1 for f in (b_tam, b_dev, b_ayr)):
                continue
            if Fraction(int(r_tam * r_cnt) + int(b_tam * b_cnt), r_cnt + b_cnt) == Fraction(9, 20):
                valid_totals.append((r_cnt + b_cnt, r_cnt, b_cnt))

    min_sol = min(valid_totals)
    require(min_sol == (tot_alg, r_alg, b_alg) == (360, 120, 240), f"Brute min total mismatch: {min_sol}")

    res = assert_answer_matches(q, tot_alg)
    assert_solution_grounded(q, [24, 30, 120, 240, 360, 162])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cond_lcm_min_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-17")
def verify_mat_07_17(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Parallel-axis / sum-of-squares decomposition
    n_a, mean_a, s_a = 5, Fraction(10), Fraction(4)
    n_b, mean_b, s_b = 5, Fraction(18), Fraction(5)
    mean_u = (n_a * mean_a + n_b * mean_b) / (n_a + n_b)
    ss_a = (n_a - 1) * s_a ** 2
    ss_b = (n_b - 1) * s_b ** 2
    ss_u = ss_a + n_a * (mean_a - mean_u) ** 2 + ss_b + n_b * (mean_b - mean_u) ** 2
    var_u_alg = ss_u / (n_a + n_b - 1)
    require((mean_u, ss_a, ss_b, ss_u, var_u_alg) == (14, 64, 100, 324, 36), "Decomposition mismatch")
    s_u_alg = Fraction(math.isqrt(var_u_alg.numerator), math.isqrt(var_u_alg.denominator))
    require(s_u_alg ** 2 == var_u_alg and s_u_alg == 6, "Combined std mismatch")

    # Method 2: Concrete integer datasets verification
    a_set = [6, 6, 10, 14, 14]
    b_set = [11, 17, 18, 19, 25]
    require(_exact_mean(a_set) == mean_a and _exact_sample_variance(a_set) == s_a ** 2, "Concrete A invalid")
    require(_exact_mean(b_set) == mean_b and _exact_sample_variance(b_set) == s_b ** 2, "Concrete B invalid")
    var_u_sim = _exact_sample_variance(a_set + b_set)
    require(var_u_sim == var_u_alg == 36, f"Simulated combined var mismatch: {var_u_sim}")

    res = assert_answer_matches(q, s_u_alg)
    assert_solution_grounded(q, [14, 64, 100, 144, 180, 324, 6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "combined_std_decomp_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-07-18")
def verify_mat_07_18(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-07-18 table missing")
    n9 = int(tbl["rows"][0][3])
    n10 = int(tbl["rows"][1][3])
    tot_win = int(tbl["rows"][2][1])
    tot_lose = int(tbl["rows"][2][2])
    grand = int(tbl["rows"][2][3])
    require((n9, n10, tot_win, tot_lose, grand) == (100, 150, 110, 140, 250), "Table marginals drift")
    require(Fraction(tot_win, grand) == Fraction(44, 100), "Marginal award rate drift")

    # Method 1: Algebraic bounds
    # a/100 - (110 - a)/150 >= 5/100 -> 5a >= 235 -> a >= 47
    # (110 - a)/110 > a/110 -> a < 55 -> a <= 54
    low_a = math.ceil(Fraction(235, 5))
    high_a = math.ceil(Fraction(110, 2)) - 1
    cnt_alg = high_a - low_a + 1
    require((low_a, high_a, cnt_alg) == (47, 54, 8), "Algebraic bounds mismatch")

    # Method 2: Exhaustive brute force a in [0, n9]
    valid_a = []
    for a in range(0, n9 + 1):
        b = tot_win - a
        if not (0 <= b <= n10):
            continue
        cond1 = Fraction(a, n9) - Fraction(b, n10) >= Fraction(5, 100)
        cond2 = Fraction(b, tot_win) > Fraction(a, tot_win)
        if cond1 and cond2:
            valid_a.append(a)
    require(valid_a == list(range(47, 55)) and len(valid_a) == cnt_alg == 8, f"Brute valid_a mismatch: {valid_a}")

    res = assert_answer_matches(q, cnt_alg)
    assert_solution_grounded(q, [47, 54, 8, 235])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reverse_cond_ineq_dual", res, q["answer"], False, True, True)


@oe_verifier("MAT-07-OE1")
def verify_mat_07_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-07-OE1 svg must be groupedBarChart")
        require(svg["categories"] == ["Nemli-X", "Nemli-Y", "Kurak-X", "Kurak-Y"], "OE categories drift")
        require(svg["series"][0]["name"] == "Başarılı" and svg["series"][0]["values"] == [144, 38, 24, 104], "OE Başarılı drift")
        require(svg["series"][1]["name"] == "Başarısız" and svg["series"][1]["values"] == [16, 2, 16, 56], "OE Başarısız drift")
        require(svg["maxY"] == 160, "OE maxY drift")

    assert_svg_synced(oe, check_svg)
    succ = oe["svgSpec"]["series"][0]["values"]
    fail = oe["svgSpec"]["series"][1]["values"]
    tots = [s + f for s, f in zip(succ, fail)]
    require(tots == [160, 40, 40, 160] and sum(tots) == 400, "OE parcel totals mismatch")

    # Part (a): Subgroup conditional success relative frequencies
    r_nx = Fraction(succ[0], tots[0])
    r_ny = Fraction(succ[1], tots[1])
    r_kx = Fraction(succ[2], tots[2])
    r_ky = Fraction(succ[3], tots[3])
    require((r_nx, r_ny, r_kx, r_ky) == (Fraction(9, 10), Fraction(19, 20), Fraction(3, 5), Fraction(13, 20)), "Part (a) rates mismatch")
    require(r_ny - r_nx == Fraction(5, 100) and r_ky - r_kx == Fraction(5, 100), "Part (a) 5pp advantage mismatch")

    # Part (b): Combined overall & marginal relative frequencies
    x_succ, x_tot = succ[0] + succ[2], tots[0] + tots[2]
    y_succ, y_tot = succ[1] + succ[3], tots[1] + tots[3]
    r_x = Fraction(x_succ, x_tot)
    r_y = Fraction(y_succ, y_tot)
    r_marg = Fraction(x_succ + y_succ, x_tot + y_tot)
    require((x_succ, y_succ, x_succ + y_succ) == (168, 142, 310), "Part (b) sums mismatch")
    require((r_x, r_y, r_marg) == (Fraction(84, 100), Fraction(71, 100), Fraction(775, 1000)), "Part (b) rates mismatch")
    require(r_x > r_y, "Simpson reversal invariant failed")

    # Part (c): Confounding weight imbalance check (80% Nemli for X, 80% Kurak for Y)
    w_x_nemli = Fraction(tots[0], x_tot)
    w_y_kurak = Fraction(tots[3], y_tot)
    require(w_x_nemli == Fraction(4, 5) and w_y_kurak == Fraction(4, 5), "Part (c) confounding weights mismatch")

    # Part (d): Balanced 100 Nemli + 100 Kurak experiment
    bal_x_succ = 100 * r_nx + 100 * r_kx
    bal_y_succ = 100 * r_ny + 100 * r_ky
    bal_x_rate = bal_x_succ / 200
    bal_y_rate = bal_y_succ / 200
    require((bal_x_succ, bal_y_succ) == (150, 160), "Part (d) balanced counts mismatch")
    require((bal_x_rate, bal_y_rate) == (Fraction(75, 100), Fraction(80, 100)), "Part (d) balanced rates mismatch")
    require(bal_y_rate - bal_x_rate == Fraction(5, 100), "Part (d) balanced 5pp advantage mismatch")

    assert_open_ended_valid(
        oe,
        ["%90", "%95", "%60", "%65", 168, "%84", 142, "%71", 310, "77{,}5", "%80", 150, "%75", "Simpson"],
    )
    return VerificationRecord(
        oe["id"], "OE", "simpson_irrigation_4part", "a:90/95,60/65;b:84/71;d:75/80", "12p", True, True, True
    )
