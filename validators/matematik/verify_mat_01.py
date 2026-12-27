"""Strict independent Python verifiers for Matematik Tema 01 (Sayılar I).

Covers 100% of MC questions (MAT-01-01 .. MAT-01-18) and ODSGM Open-Ended
scenario (MAT-01-OE1) with independent dual-method mathematical solvers,
canonical equivalence extractors, SVG/table synchronization checks, and
solution-grounding assertions.
"""

from __future__ import annotations

import itertools
import math
import re
from decimal import Decimal, getcontext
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

getcontext().prec = 60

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


def _parse_scientific_fraction(raw: str) -> Fraction:
    """Parse LaTeX scientific notation like '$1,6 \\times 10^2$' into an exact Fraction."""
    s = strip_math_delimiters(raw).replace(" ", "")
    s = s.replace(",", ".")
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\*10\^\{?([+-]?\d+)\}?", s)
    if m:
        coeff = Fraction(m.group(1))
        exp = int(m.group(2))
        return coeff * (Fraction(10) ** exp)
    return Fraction(s)


def _parse_radical_squared_canon(raw: str) -> tuple[int, Fraction]:
    """Parse positive/negative simple radical 'k\\sqrt{n}' or rational 'k' into canonical (sign, value^2).

    Detects hidden mathematical equivalences such as 2\\sqrt{8} == 4\\sqrt{2}.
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
    val = Fraction(s)
    return (sign if val != 0 else 0, val * val)


@mc_verifier("MAT-01-01")
def verify_mat_01_01(q: dict[str, Any]) -> VerificationRecord:
    a = Fraction(-3, 2)
    b = Fraction(8, 27)
    # Method 1: Exact rational / root properties
    inner1 = 4 * a + 1
    inner2 = 2 * a - 1
    require(inner1 == -5 and inner2 == -4, "Inner radical expressions mismatch")
    term1 = abs(inner1)  # sqrt(x^2) = |x|
    term2 = inner2       # cbrt(x^3) = x
    inv_b = Fraction(1, 1) / b
    num_cbrt = round(inv_b.numerator ** (1 / 3))
    den_cbrt = round(inv_b.denominator ** (1 / 3))
    require(num_cbrt ** 3 == inv_b.numerator and den_cbrt ** 3 == inv_b.denominator, "Not an exact cube")
    term3 = Fraction(num_cbrt, den_cbrt) ** 2
    total = term1 + term2 + term3

    # Method 2: High-precision Decimal check
    a_d = Decimal("-1.5")
    b_d = Decimal(8) / Decimal(27)
    t_dec = ((4 * a_d + 1) ** 2).sqrt() + (2 * a_d - 1) + (Decimal(27) / Decimal(8)) ** (Decimal(2) / Decimal(3))
    require(abs(t_dec - Decimal(total.numerator) / Decimal(total.denominator)) < Decimal("1e-40"), "Decimal mismatch")
    require(total == Fraction(13, 4), f"Expected 13/4, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [-5, 5, -4, Fraction(9, 4), Fraction(13, 4)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "exact_rad_exp_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-02")
def verify_mat_01_02(q: dict[str, Any]) -> VerificationRecord:
    def in_a(x: Fraction) -> bool:
        return Fraction(-4) <= x < Fraction(5)

    def in_b(x: Fraction) -> bool:
        return Fraction(-1) < x <= Fraction(8)

    # Method 1: Direct De Morgan evaluation over integers
    direct_ints = [
        x for x in range(-20, 21)
        if (not ((not in_a(Fraction(x))) or in_b(Fraction(x)))) or (in_b(Fraction(x)) and not in_a(Fraction(x)))
    ]
    # Method 2: Symmetric difference (A \ B) U (B \ A) and endpoint boundary check with quarter-steps
    sym_ints = [
        x for x in range(-20, 21)
        if (in_a(Fraction(x)) and not in_b(Fraction(x))) or (in_b(Fraction(x)) and not in_a(Fraction(x)))
    ]
    require(direct_ints == sym_ints == [-4, -3, -2, -1, 5, 6, 7, 8], f"Unexpected integer set: {direct_ints}")
    # Verify boundary points -4, -1, 5, 8 are closed on continuous sample grid
    for probe in (Fraction(-4), Fraction(-1), Fraction(5), Fraction(8)):
        mem = (not ((not in_a(probe)) or in_b(probe))) or (in_b(probe) and not in_a(probe))
        require(mem, f"Endpoint {probe} must belong to target set")
    total = sum(direct_ints)
    require(total == 16, f"Expected sum 16, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [-10, 26, 16])
    return VerificationRecord(q["id"], f"B{q['tier']}", "interval_demorgan_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-03")
def verify_mat_01_03(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    # Exact quadratic field Q(sqrt(d)) arithmetic: (p, q) represents p + q*sqrt(d)
    def q_add(u: tuple[Fraction, Fraction], v: tuple[Fraction, Fraction]) -> tuple[Fraction, Fraction]:
        return (u[0] + v[0], u[1] + v[1])

    def q_sub(u: tuple[Fraction, Fraction], v: tuple[Fraction, Fraction]) -> tuple[Fraction, Fraction]:
        return (u[0] - v[0], u[1] - v[1])

    def q_mul(u: tuple[Fraction, Fraction], v: tuple[Fraction, Fraction], d: int) -> tuple[Fraction, Fraction]:
        return (u[0] * v[0] + d * u[1] * v[1], u[0] * v[1] + u[1] * v[0])

    def is_rat(u: tuple[Fraction, Fraction]) -> bool:
        return u[1] == 0

    # Statement I: for all a in Q\{0} and irrational b = p + q*sqrt(d) (q != 0),
    # a*b + a = (a*p + a) + (a*q)*sqrt(d), whose irrational coefficient a*q != 0.
    stmt1_ok = True
    for d in (2, 3, 5):
        for a_val in (Fraction(-3, 2), Fraction(-1), Fraction(1, 3), Fraction(4)):
            a_el = (a_val, Fraction(0))
            for p_val in (-2, 0, 1):
                for q_val in (-2, 1, 3):
                    b_el = (Fraction(p_val), Fraction(q_val))
                    expr1 = q_add(q_mul(a_el, b_el, d), a_el)
                    if is_rat(expr1):
                        stmt1_ok = False
    require(stmt1_ok, "Statement I failed on Q(sqrt(d)) grid")

    # Statement II: explicit counterexample b = sqrt(2), c = -sqrt(2)
    b_ce = (Fraction(0), Fraction(1))
    c_ce = (Fraction(0), Fraction(-1))
    require(not is_rat(b_ce) and not is_rat(c_ce), "Counterexample must use irrationals")
    require(is_rat(q_add(b_ce, c_ce)), "Counterexample must have rational b+c")
    diff_sq = q_sub(q_mul(b_ce, b_ce, 2), q_mul(c_ce, c_ce, 2))
    stmt2_ok = not is_rat(diff_sq)  # False since diff_sq == (0, 0) in Q
    require(not stmt2_ok and diff_sq == (Fraction(0), Fraction(0)), "Statement II counterexample failed")

    # Statement III: b^2 + c^2 = (b+c)^2 - 2bc in Q whenever b+c in Q and bc in Q
    # Verify across conjugate irrational pairs p +/- q*sqrt(d)
    witness_count = 0
    stmt3_ok = True
    for d in (2, 3, 5, 7):
        for p_val in (-3, 0, 1, 2):
            for q_val in (1, 2):
                b_el = (Fraction(p_val), Fraction(q_val))
                c_el = (Fraction(p_val), Fraction(-q_val))
                s_el = q_add(b_el, c_el)
                p_el = q_mul(b_el, c_el, d)
                if is_rat(s_el) and is_rat(p_el):
                    witness_count += 1
                    lhs = q_add(q_mul(b_el, b_el, d), q_mul(c_el, c_el, d))
                    rhs = q_sub(q_mul(s_el, s_el, d), q_mul((Fraction(2), Fraction(0)), p_el, d))
                    if not (is_rat(lhs) and lhs == rhs):
                        stmt3_ok = False
    require(witness_count >= 16 and stmt3_ok, "Statement III failed verification")

    true_labels = [lbl for lbl, ok in [("I", stmt1_ok), ("II", stmt2_ok), ("III", stmt3_ok)] if ok]
    expected = f"{true_labels[0]} ve {true_labels[1]}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, [r"\sqrt{2}", "(b + c)^2 - 2bc", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "quad_field_closure_audit", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-04")
def verify_mat_01_04(q: dict[str, Any]) -> VerificationRecord:
    table = q.get("table")
    require(isinstance(table, dict) and len(table.get("rows", [])) == 4, "MAT-01-04 table must have 4 rows")

    # Parse area and density directly from the JSON table to guarantee zero table drift
    transistors = []
    for row in table["rows"]:
        area = _parse_scientific_fraction(row[1])
        density = _parse_scientific_fraction(row[2])
        transistors.append(area * density)

    expected_counts = [
        Fraction(4 * 10**10),
        Fraction(6 * 10**10),
        Fraction(6 * 10**10),
        Fraction(4 * 10**10),
    ]
    require(transistors == expected_counts, f"Table transistor counts mismatch: {transistors}")
    total_n = sum(transistors)
    require(total_n == Fraction(2 * 10**11), f"Expected 2e11 transistors, got {total_n}")

    e_per_tr = Fraction(32, 10) * (Fraction(1, 10) ** 16)
    cycles = Fraction(25, 10) * (Fraction(10) ** 6)
    total_energy = total_n * e_per_tr * cycles
    require(total_energy == Fraction(160, 1), f"Expected 160 J, got {total_energy}")

    res = assert_answer_matches(q, total_energy, extractor=_parse_scientific_fraction)
    assert_solution_grounded(q, ["160", "1,6 \\times 10^2", "2 \\times 10^{11}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sci_notation_table_exact", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-05")
def verify_mat_01_05(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "MAT-01-05 svg must be flowchart")
        labels = {n["id"]: n["label"] for n in svg["nodes"]}
        require("x² - 4x + 4" in labels["P1"], "P1 formula drift")
        require("√a + 2" in labels["P2"], "P2 formula drift")
        require("√b tam sayı mı?" in labels["D1"], "D1 condition drift")
        require("(√b)³" in labels["P3"], "P3 formula drift")
        require("b² - 4b" in labels["P4"], "P4 formula drift")
        edge_map = {(e["from"], e["to"]): e.get("label") for e in svg["edges"]}
        require(edge_map.get(("D1", "P3")) == "Evet", "D1->P3 branch label drift")
        require(edge_map.get(("D1", "P4")) == "Hayır", "D1->P4 branch label drift")

    assert_svg_synced(q, check_svg)

    # Method 1: Execute exact flowchart in high-precision Decimal
    def exec_flow(x: Decimal) -> Decimal:
        a = x * x - 4 * x + 4
        b = a.sqrt() + 2
        sb = b.sqrt()
        if abs(sb - sb.to_integral_value()) < Decimal("1e-35"):
            return sb ** 3
        return b * b - 4 * b

    y1 = exec_flow(Decimal(-5))
    y2 = exec_flow(Decimal(2) - Decimal(7).sqrt())
    tot_dec = y1 + y2

    # Method 2: Exact algebraic simplification
    # x1 = -5 -> a = 49, b = 9 -> sqrt(9) = 3 in Z -> y1 = 27
    # x2 = 2 - sqrt(7) -> a = 7, b = sqrt(7) + 2 -> sqrt(b) not in Z -> y2 = (b-2)^2 - 4 = 7 - 4 = 3
    y1_exact = 27
    y2_exact = 7 - 4
    total_exact = y1_exact + y2_exact
    require(abs(y1 - Decimal(y1_exact)) < Decimal("1e-40"), "y1 mismatch")
    require(abs(y2 - Decimal(y2_exact)) < Decimal("1e-40"), "y2 mismatch")
    require(abs(tot_dec - Decimal(total_exact)) < Decimal("1e-40") and total_exact == 30, "Total mismatch")

    res = assert_answer_matches(q, total_exact)
    assert_solution_grounded(q, [49, 9, 27, 3, 30])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_rad_exec_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-01-06")
def verify_mat_01_06(q: dict[str, Any]) -> VerificationRecord:
    def in_g(t: Fraction) -> bool:
        c1 = abs(2 * t - 15) < 11
        c2 = (t + 1 >= 0) and ((t + 1) >= 9) and (t <= 14)
        c3 = not (Fraction(9) < t <= Fraction(12))
        return c1 and c2 and c3

    # Method 1: Analytic interval intersection G = [8, 9] U (12, 13)
    # Check dense rational grid (step 1/4) matches analytic union identically
    for k in range(0, 81):
        t = Fraction(k, 4)
        analytic = (Fraction(8) <= t <= Fraction(9)) or (Fraction(12) < t < Fraction(13))
        require(in_g(t) == analytic, f"Interval mismatch at t={t}")

    total_len = (Fraction(9) - Fraction(8)) + (Fraction(13) - Fraction(12))
    ints_in_g = [t for t in range(-10, 30) if in_g(Fraction(t))]
    require(total_len == Fraction(2), f"Expected length 2, got {total_len}")
    require(ints_in_g == [8, 9], f"Expected integers [8, 9], got {ints_in_g}")
    product = total_len * sum(ints_in_g)
    require(product == Fraction(34), f"Expected 34, got {product}")

    res = assert_answer_matches(q, product)
    assert_solution_grounded(q, [8, 9, 17, 34])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reactor_interval_grid", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-07")
def verify_mat_01_07(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-01-07 svg must be groupedBarChart")
        require(len(svg["categories"]) == 4 and len(svg["series"]) == 2, "Bar chart shape drift")
        require(svg["series"][0]["values"] == [90, 54, 46, 14], "Grade 9 bar values drift")
        require(svg["series"][1]["values"] == [80, 46, 44, 16], "Grade 10 bar values drift")

    assert_svg_synced(q, check_svg)

    # Read directly from verified SVG series
    only_one_total = 0
    not_both_total = 0
    for ser in q["svgSpec"]["series"]:
        e_cnt, r_cnt, y_cnt, neither = ser["values"]
        union_cnt = e_cnt - neither
        inter_cnt = r_cnt + y_cnt - union_cnt
        r_only = r_cnt - inter_cnt
        y_only = y_cnt - inter_cnt
        require(r_only >= 0 and y_only >= 0 and inter_cnt >= 0, "Negative Venn region")
        require(r_only + y_only + inter_cnt + neither == e_cnt, "Venn partition sum mismatch")
        only_one_total += r_only + y_only
        not_both_total += e_cnt - inter_cnt  # s(R' U Y') = s((R cap Y)')

    require(only_one_total == 90 and not_both_total == 120, f"Got {only_one_total}/{not_both_total}")
    ratio = Fraction(only_one_total, not_both_total)
    require(ratio == Fraction(3, 4), f"Expected 3/4, got {ratio}")

    res = assert_answer_matches(q, ratio)
    assert_solution_grounded(q, [76, 24, 52, 66, 64, 26, 38, 54, 90, 120, Fraction(3, 4)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_svg_demorgan_exact", res, q["answer"], True, True, True)


@mc_verifier("MAT-01-08")
def verify_mat_01_08(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Direct high-precision summation of all 64 terms
    direct_sum = sum(
        Decimal(2) / (Decimal(3 * k + 4).sqrt() + Decimal(3 * k + 1).sqrt())
        for k in range(1, 65)
    )
    # Method 2: Telescoping closed form (2/3)*(sqrt(196) - sqrt(4))
    r_high = math.isqrt(3 * 64 + 4)
    r_low = math.isqrt(3 * 1 + 1)
    require(r_high * r_high == 196 and r_low * r_low == 4, "Endpoints not exact squares")
    exact_sum = Fraction(2, 3) * (r_high - r_low)
    require(exact_sum == Fraction(8, 1), f"Expected 8, got {exact_sum}")
    require(abs(direct_sum - Decimal(8)) < Decimal("1e-45"), "Direct vs telescopic mismatch")

    res = assert_answer_matches(q, exact_sum)
    assert_solution_grounded(q, [196, 14, 12, 8])
    return VerificationRecord(q["id"], f"B{q['tier']}", "telescoping_radical_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-09")
def verify_mat_01_09(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Algebraic symmetric identities
    s = Fraction(6, 1)
    inv_sum = Fraction(6, 7)
    p = s / inv_sum  # xy = 7
    require(p == Fraction(7, 1), f"Expected xy=7, got {p}")
    disc = s * s - 4 * p
    require(disc > 0 and math.isqrt(int(disc)) ** 2 != int(disc), "Roots must be positive irrationals")
    sq_sum = s * s - 2 * p
    cube_sum = s ** 3 - 3 * p * s
    m_exact = cube_sum / sq_sum
    require((sq_sum, cube_sum, m_exact) == (Fraction(22), Fraction(90), Fraction(45, 11)), "Identity mismatch")

    # Method 2: Explicit irrational roots x = 3+sqrt(2), y = 3-sqrt(2)
    x_d = Decimal(3) + Decimal(2).sqrt()
    y_d = Decimal(3) - Decimal(2).sqrt()
    require(x_d > 0 and y_d > 0, "Roots must be positive")
    m_dec = (x_d ** 3 + y_d ** 3) / (x_d ** 2 + y_d ** 2)
    require(abs(m_dec - Decimal(45) / Decimal(11)) < Decimal("1e-45"), "Decimal root check mismatch")

    res = assert_answer_matches(q, m_exact)
    assert_solution_grounded(q, [22, 90, Fraction(45, 11)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "symmetric_identity_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-10")
def verify_mat_01_10(q: dict[str, Any]) -> VerificationRecord:
    table = q.get("table")
    require(isinstance(table, dict) and len(table.get("rows", [])) == 2, "MAT-01-10 table must have 2 rows")
    m_a0, m_a15 = int(table["rows"][0][1]), int(table["rows"][0][2])
    m_b0, m_b15 = int(table["rows"][1][1]), int(table["rows"][1][2])
    require((m_a0, m_a15, m_b0, m_b15) == (1024, 32, 128, 16), "Table measurement drift")

    # Deduce exact base-2 exponents without floating-point logarithms
    def exact_log2(val: int) -> int:
        k = val.bit_length() - 1
        require((1 << k) == val, f"{val} is not a power of 2")
        return k

    e_a0, e_a15 = exact_log2(m_a0), exact_log2(m_a15)
    e_b0, e_b15 = exact_log2(m_b0), exact_log2(m_b15)
    t_a = Fraction(15, e_a0 - e_a15)  # 3 hours
    t_b = Fraction(15, e_b0 - e_b15)  # 5 hours
    require(t_a == Fraction(3) and t_b == Fraction(5), "Half-life mismatch")

    # Solve e_a0 - t / t_a == e_b0 - t / t_b
    t_star = (e_a0 - e_b0) / (Fraction(1) / t_a - Fraction(1) / t_b)
    exp_eq = e_a0 - t_star / t_a
    require(exp_eq == e_b0 - t_star / t_b == Fraction(5, 2), "Equalization exponent mismatch")
    require(t_star == Fraction(45, 2), f"Expected t*=45/2, got {t_star}")

    # Total mass = 2 * 2^(5/2) = 2^(7/2) = 8*sqrt(2) -> squared value = 2^7 = 128
    total_sq = Fraction(2 ** 7, 1)
    # Cross-check with high-precision Decimal
    dec_a = Decimal(m_a0) * (Decimal(2) ** (Decimal(-45) / Decimal(6)))
    dec_b = Decimal(m_b0) * (Decimal(2) ** (Decimal(-45) / Decimal(10)))
    require(abs(dec_a - dec_b) < Decimal("1e-45"), "Masses not equal at t*")
    require(abs((dec_a + dec_b) ** 2 - Decimal(128)) < Decimal("1e-40"), "Squared mass check failed")

    res = assert_answer_matches(q, (1, total_sq), extractor=_parse_radical_squared_canon)
    assert_solution_grounded(q, ["22,5", r"4\sqrt{2}", r"8\sqrt{2}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "half_life_exp_radical_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-11")
def verify_mat_01_11(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: High-precision Decimal direct evaluation of nested radicals
    t1 = (Decimal(19) - 6 * Decimal(10).sqrt()).sqrt()
    t2 = (Decimal(13) - 2 * Decimal(42).sqrt()).sqrt()
    t3 = (Decimal(16) - 6 * Decimal(7).sqrt()).sqrt()
    require(abs(t1 - (Decimal(10).sqrt() - 3)) < Decimal("1e-45"), "t1 nested radical error")
    require(abs(t2 - (Decimal(7).sqrt() - Decimal(6).sqrt())) < Decimal("1e-45"), "t2 nested radical error")
    require(abs(t3 - (3 - Decimal(7).sqrt())) < Decimal("1e-45"), "t3 nested radical error")

    s_val = t1 + t2 + t3
    require(abs(s_val - (Decimal(10).sqrt() - Decimal(6).sqrt())) < Decimal("1e-45"), "S simplification error")
    expr_val = Decimal(16) / (s_val * s_val) - s_val * s_val

    # Method 2: Exact symbolic identity: (sqrt(10)+sqrt(6))^2 - (sqrt(10)-sqrt(6))^2 = 4*sqrt(60) = 8*sqrt(15)
    # Canonical (sign, val^2) = (1, 64 * 15) = (1, 960)
    expected_sq = Fraction(8 * 8 * 15, 1)
    require(abs(expr_val - Decimal(expected_sq.numerator).sqrt()) < Decimal("1e-40"), "Expr value mismatch")

    res = assert_answer_matches(q, (1, expected_sq), extractor=_parse_radical_squared_canon)
    assert_solution_grounded(q, [r"\sqrt{10} - 3", r"3 - \sqrt{7}", r"\sqrt{10} - \sqrt{6}", r"8\sqrt{15}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "nested_radical_conjugate_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-12")
def verify_mat_01_12(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-01-12 svg must be coordinatePlot")
        lines = {ln["label"]: (ln["x1"], ln["x2"], ln["y1"]) for ln in svg["lines"]}
        require(lines["A"] == (-5, 4, 3), f"Interval A drift: {lines.get('A')}")
        require(lines["B"] == (-2, 6, 2), f"Interval B drift: {lines.get('B')}")
        require(lines["C"] == (-3, 7, 1), f"Interval C drift: {lines.get('C')}")
        pts = {(pt["x"], pt["y"]): pt.get("hollow", False) for pt in svg["points"]}
        expected_pts = {
            (-5, 3): False, (4, 3): True,
            (-2, 2): True, (6, 2): False,
            (-3, 1): False, (7, 1): False,
        }
        require(pts == expected_pts, f"Endpoint open/closed drift: {pts}")

    assert_svg_synced(q, check_svg)

    # Read endpoints & hollow flags directly from verified SVG!
    svg = q["svgSpec"]
    pts_map = {(pt["x"], pt["y"]): pt.get("hollow", False) for pt in svg["points"]}
    lines_map = {ln["label"]: (ln["x1"], ln["x2"], ln["y1"]) for ln in svg["lines"]}

    def in_interval(label: str, x: int) -> bool:
        x1, x2, y = lines_map[label]
        left_ok = (x > x1) if pts_map[(x1, y)] else (x >= x1)
        right_ok = (x < x2) if pts_map[(x2, y)] else (x <= x2)
        return left_ok and right_ok

    # Method 1: Brute-force all integers in [-20, 20] using exact integer squares 5 <= x^2 <= 30
    ints_k = [
        x for x in range(-20, 21)
        if (not (in_interval("A", x) and in_interval("B", x)))
        and in_interval("C", x)
        and (5 <= x * x <= 30)
    ]
    # Method 2: Analytic union [-3, -sqrt(5)] U [4, sqrt(30)]
    analytic_ints = [x for x in range(-20, 21) if (-3 <= x <= -math.sqrt(5)) or (4 <= x <= math.sqrt(30))]
    require(ints_k == analytic_ints == [-3, 4, 5], f"Integer set mismatch: {ints_k} vs {analytic_ints}")
    total = sum(ints_k)
    require(total == 6, f"Expected sum 6, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["(-2,\\, 4)", "\\sqrt{5}", "\\sqrt{30}", "-3 + 4 + 5 = 6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "coord_svg_interval_irrational", res, q["answer"], True, True, True)


@mc_verifier("MAT-01-13")
def verify_mat_01_13(q: dict[str, Any]) -> VerificationRecord:
    e_total, none_cnt = 50, 4
    u_size = e_total - none_cnt  # 46
    s_f, s_k, s_b = 38, 36, 32
    s1 = s_f + s_k + s_b  # 106

    # Method 1: Exhaustive 7-region non-negative integer Venn feasibility check for every x in [0, 46]
    feasible_xs = []
    for x in range(0, u_size + 1):
        b_needed = s1 - u_size - 2 * x
        if b_needed < 0:
            continue
        found = False
        for fk in range(0, b_needed + 1):
            for fb in range(0, b_needed - fk + 1):
                kb = b_needed - fk - fb
                f_only = s_f - x - fk - fb
                k_only = s_k - x - fk - kb
                b_only = s_b - x - fb - kb
                if f_only >= 0 and k_only >= 0 and b_only >= 0:
                    if f_only + k_only + b_only + fk + fb + kb + x == u_size:
                        found = True
                        break
            if found:
                break
        if found:
            feasible_xs.append(x)

    # Method 2: Analytic bounds a = x - 14 >= 0 and b = 60 - 2x >= 0
    x_min_analytic = s1 - 2 * u_size
    x_max_analytic = (s1 - u_size) // 2
    require(feasible_xs == list(range(x_min_analytic, x_max_analytic + 1)), "Feasible set mismatch")
    require((x_min_analytic, x_max_analytic) == (14, 30), "Bounds mismatch")
    ans_sum = x_min_analytic + x_max_analytic
    require(ans_sum == 44, f"Expected 44, got {ans_sum}")

    res = assert_answer_matches(q, ans_sum)
    assert_solution_grounded(q, [46, 106, 60, 30, 14, 44])
    return VerificationRecord(q["id"], f"B{q['tier']}", "venn3_integer_feasibility", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-14")
def verify_mat_01_14(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Algebraic power reduction
    d_val = Fraction(2, 1)  # sqrt(x) - 1/sqrt(x) = 2
    s1 = d_val * d_val + 2  # x + 1/x = 6
    s2 = s1 * s1 - 2        # x^2 + 1/x^2 = 34
    s3 = s1 ** 3 - 3 * s1   # x^3 + 1/x^3 = 198
    ans_exact = s3 - 5 * s2
    require((s1, s2, s3, ans_exact) == (6, 34, 198, 28), "Power reduction mismatch")

    # Method 2: Direct substitution of exact positive root x = (1 + sqrt(2))^2 = 3 + 2*sqrt(2)
    x_root = (Decimal(1) + Decimal(2).sqrt()) ** 2
    require(abs(x_root - 2 * x_root.sqrt() - 1) < Decimal("1e-50"), "Root does not satisfy equation")
    expr_dec = (x_root ** 6 + 1) / (x_root ** 3) - 5 * ((x_root ** 4 + 1) / (x_root ** 2))
    require(abs(expr_dec - Decimal(28)) < Decimal("1e-45"), "Decimal substitution mismatch")

    res = assert_answer_matches(q, ans_exact)
    assert_solution_grounded(q, [6, 34, 198, 170, 28])
    return VerificationRecord(q["id"], f"B{q['tier']}", "power_reduction_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-15")
def verify_mat_01_15(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Algebraic identity u+v=11, u^3+v^3=440 -> uv=27=3^3 -> a+b=3
    s = Fraction(11, 1)
    c_sum = Fraction(440, 1)
    uv = (s ** 3 - c_sum) / (3 * s)
    require(uv == Fraction(27, 1), f"Expected uv=27, got {uv}")
    # Verify uv is exact 3^3
    a_plus_b = 3
    require(3 ** a_plus_b == int(uv), "uv not equal to 3^3")
    sq_sum = s * s - 2 * uv  # 9^a + 9^b = 67
    ans_exact = sq_sum + Fraction(2 ** a_plus_b, 1)
    require((sq_sum, ans_exact) == (67, 75), "Algebraic result mismatch")

    # Method 2: Explicit positive irrational u, v = (11 +/- sqrt(13))/2
    u_d = (Decimal(11) + Decimal(13).sqrt()) / 2
    v_d = (Decimal(11) - Decimal(13).sqrt()) / 2
    require(u_d > 0 and v_d > 0, "u, v must be positive reals")
    require(abs(u_d + v_d - 11) < Decimal("1e-50"), "u+v check failed")
    require(abs(u_d ** 3 + v_d ** 3 - 440) < Decimal("1e-45"), "u^3+v^3 check failed")
    require(abs(u_d * v_d - 27) < Decimal("1e-50"), "u*v check failed")
    val_dec = u_d ** 2 + v_d ** 2 + Decimal(2 ** 3)
    require(abs(val_dec - Decimal(75)) < Decimal("1e-45"), "Decimal verification mismatch")

    res = assert_answer_matches(q, ans_exact)
    assert_solution_grounded(q, [1331, 891, 27, 67, 75])
    return VerificationRecord(q["id"], f"B{q['tier']}", "exp_cube_identity_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-16")
def verify_mat_01_16(q: dict[str, Any]) -> VerificationRecord:
    radicands = [2, 3, 4, 6, 8, 9, 12, 18]
    # Method 1: Exhaustive brute-force over all 2^8 = 256 subsets
    valid_ge2 = 0
    valid_all = 0
    for r in range(0, len(radicands) + 1):
        for comb in itertools.combinations(radicands, r):
            prod = 1
            for val in comb:
                prod *= val
            root = math.isqrt(prod)
            if root * root == prod:
                valid_all += 1
                if r >= 2:
                    valid_ge2 += 1

    # Method 2: Exact parity counting by square-free classes {1:2, 2:3, 3:2, 6:1}
    case_no_6 = (math.comb(3, 0) + math.comb(3, 2)) * (math.comb(2, 0) + math.comb(2, 2)) * (2 ** 2)
    case_with_6 = (math.comb(3, 1) + math.comb(3, 3)) * math.comb(2, 1) * (2 ** 2)
    formula_all = case_no_6 + case_with_6
    rational_singletons = sum(1 for x in radicands if math.isqrt(x) ** 2 == x)
    formula_ge2 = formula_all - 1 - rational_singletons  # minus empty set and {sqrt(4)}, {sqrt(9)}

    require(valid_all == formula_all == 64, f"All-subsets count mismatch: {valid_all} vs {formula_all}")
    require(valid_ge2 == formula_ge2 == 61, f"Size>=2 count mismatch: {valid_ge2} vs {formula_ge2}")

    res = assert_answer_matches(q, valid_ge2)
    assert_solution_grounded(q, [32, 64, 61])
    return VerificationRecord(q["id"], f"B{q['tier']}", "subset_256_parity_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-17")
def verify_mat_01_17(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact integer power comparisons n^3 > 3^7 and n^2 < 5^5
    set_a = [n for n in range(1, 200) if (n ** 3 > 3 ** 7) and (n ** 2 < 5 ** 5)]
    set_diff = [n for n in set_a if n % 3 != 0]

    # Method 2: Analytic bounds & inclusion-exclusion
    require(12 ** 3 < 3 ** 7 < 13 ** 3, "Lower cube bound check failed")
    require(55 ** 2 < 5 ** 5 < 56 ** 2, "Upper square bound check failed")
    count_a = 55 - 13 + 1
    mult_3 = (54 - 15) // 3 + 1
    analytic_diff = count_a - mult_3
    require(set_a[0] == 13 and set_a[-1] == 55 and len(set_a) == count_a == 43, "Set A mismatch")
    require(len(set_diff) == analytic_diff == 29, f"Expected 29, got {len(set_diff)}")

    res = assert_answer_matches(q, len(set_diff))
    assert_solution_grounded(q, [2187, 2197, 3125, 3136, 43, 14, 29])
    return VerificationRecord(q["id"], f"B{q['tier']}", "exact_power_bounds_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-01-18")
def verify_mat_01_18(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Sum-of-squares identity (a-b)^2 + (b-c)^2 + (c-a)^2 = 42
    # With a - b = 4, b - c = t -> t^2 + 4t - 5 = 0 -> t in {1, -5}
    # a + b + c = 3c + 2t + 4 = 21 -> c = (17 - 2t) / 3
    t_roots = [t for t in range(-50, 51) if 16 + t * t + (t + 4) ** 2 == 42]
    require(t_roots == [-5, 1], f"Expected t roots [-5, 1], got {t_roots}")
    c_vals_m1 = [Fraction(17 - 2 * t, 3) for t in t_roots]

    # Method 2: Substitute a = b + 4, c = 17 - 2b directly into quadratic in b
    # Solve a^2 + b^2 + c^2 - (ab + bc + ca) = 21 exactly:
    # Expanding gives 7b^2 - 70b + 168 = 0 -> b^2 - 10b + 24 = 0 -> b in {4, 6}
    triples = []
    for b_int in range(-50, 51):
        a_int = b_int + 4
        c_int = 21 - a_int - b_int
        lhs = a_int ** 2 + b_int ** 2 + c_int ** 2
        rhs = a_int * b_int + b_int * c_int + c_int * a_int + 21
        if lhs == rhs:
            triples.append((a_int, b_int, c_int))
    require(triples == [(8, 4, 9), (10, 6, 5)], f"Unexpected triples: {triples}")
    c_vals_m2 = [Fraction(tr[2], 1) for tr in triples]
    require(sorted(c_vals_m1) == sorted(c_vals_m2) == [Fraction(5), Fraction(9)], "Method 1 vs 2 mismatch")

    prod_c = c_vals_m2[0] * c_vals_m2[1]
    require(prod_c == Fraction(45, 1), f"Expected product 45, got {prod_c}")

    res = assert_answer_matches(q, prod_c)
    assert_solution_grounded(q, [42, 5, 9, 45])
    return VerificationRecord(q["id"], f"B{q['tier']}", "three_var_identity_dual", res, q["answer"], False, True, True)


@oe_verifier("MAT-01-OE1")
def verify_mat_01_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-01-OE1 svg must be coordinatePlot")
        poly = svg["shadedPolygons"][0]["points"]
        ys = {pt[1] for pt in poly}
        require(ys == {2.5, 3.5}, f"Safe band y-bounds drift: {ys}")
        curve = svg["polylines"][0]["points"]
        require(len(curve) >= 10, "Curve must be densely sampled")
        for x_val, y_val in curve:
            require(abs(y_val - math.sqrt(x_val + 4)) < 1e-3, f"Curve point ({x_val}, {y_val}) drifted from sqrt(x+4)")
        vlines = {(ln["x1"], ln["x2"], ln["y2"]) for ln in svg["lines"] if ln["x1"] == ln["x2"]}
        require((2.25, 2.25, 2.5) in vlines and (8.25, 8.25, 3.5) in vlines, f"Vertical bound lines drift: {vlines}")
        pts = {(pt["x"], pt["y"]) for pt in svg["points"]}
        require({(0, 2), (5, 3), (12, 4), (2.25, 2.5), (8.25, 3.5)}.issubset(pts), f"Key points drift: {pts}")

    assert_svg_synced(oe, check_svg)

    # Part (a): 5/2 <= sqrt(x+4) <= 7/2 -> 9/4 <= x <= 33/4
    low_a = Fraction(5, 2) ** 2 - 4
    high_a = Fraction(7, 2) ** 2 - 4
    require(low_a == Fraction(9, 4) and high_a == Fraction(33, 4), "Part (a) interval bounds mismatch")
    set_p = {x for x in range(1, 13) if low_a <= x <= high_a}
    require(set_p == {3, 4, 5, 6, 7, 8}, f"Part (a) P mismatch: {set_p}")

    # Part (b): E={1..12}, Q={x in E : sqrt(x+4) in Q}, R=evens, (P U R)' U (P cap Q)
    set_e = set(range(1, 13))
    set_q = {x for x in set_e if math.isqrt(x + 4) ** 2 == x + 4}
    set_r = {x for x in set_e if x % 2 == 0}
    part_b_direct = (set_e - (set_p | set_r)) | (set_p & set_q)
    part_b_demorgan = ((set_e - set_p) & (set_e - set_r)) | (set_p & set_q)
    require(set_q == {5, 12}, f"Set Q mismatch: {set_q}")
    require(part_b_direct == part_b_demorgan == {1, 5, 9, 11}, f"Part (b) mismatch: {part_b_direct}")

    # Part (c): D = 5 / (sqrt(12) - sqrt(7)) - 2*sqrt(3) = sqrt(7), D^2 = 7
    d_val = Decimal(5) / (Decimal(12).sqrt() - Decimal(7).sqrt()) - 2 * Decimal(3).sqrt()
    require(abs(d_val - Decimal(7).sqrt()) < Decimal("1e-50"), "Part (c) D mismatch")
    require(abs(d_val * d_val - Decimal(7)) < Decimal("1e-45"), "Part (c) D^2 mismatch")

    # Part (d): u - v = 1, u*v = 9 -> u^2 + v^2 = 19 -> a + b = 19 - 8 = 11
    u_sq_plus_v_sq = 1 ** 2 + 2 * 9
    a_plus_b_alg = u_sq_plus_v_sq - 8
    # Cross-check with actual roots u, v > 0 verifying a, b in [0, 12]
    u_d = (Decimal(1) + Decimal(37).sqrt()) / 2
    v_d = (Decimal(-1) + Decimal(37).sqrt()) / 2
    a_d, b_d = u_d ** 2 - 4, v_d ** 2 - 4
    require(0 < b_d < a_d < 12, "Part (d) physical domain [0, 12] violated")
    require(abs((a_d + b_d) - Decimal(a_plus_b_alg)) < Decimal("1e-45") and a_plus_b_alg == 11, "Part (d) mismatch")

    assert_open_ended_valid(
        oe,
        [r"\frac{9}{4}", r"\frac{33}{4}", "3, 4, 5, 6, 7, 8", "5, 12", "1, 5, 9, 11", r"\sqrt{7}", 19, 11],
    )
    return VerificationRecord(
        oe["id"], "OE", "laser_cal_4part_dual", "A=[9/4,33/4],4,sqrt7,11", "12p", True, True, True
    )
