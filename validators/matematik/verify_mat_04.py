"""Strict independent Python verifiers for Matematik Tema 04 (MAT-04).

Nicelikler ve Değişimler II: Referans Fonksiyonlar, Ters ve Bileşke.

Every MC question (MAT-04-01 .. MAT-04-18) and the ODSGM Open-Ended scenario
(MAT-04-OE1) is verified independently with dual-method or exact Fraction/algebraic
computation, complete SVG coordinate/point/line sync checks, unique option checks,
and solution token grounding. Never uses bare assert (always uses require).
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


def _check_polyline_matches(
    points: list[list[float]],
    fn,
    label: str,
    tol: float = 2e-3,
) -> None:
    require(len(points) >= 10, f"{label}: polyline must have >= 10 sampled points")
    for x, y in points:
        expected_y = fn(float(x))
        require(
            abs(float(y) - expected_y) <= tol,
            f"{label}: polyline point ({x}, {y}) drifts from expected y={expected_y:.4f}",
        )


def _find_svg_point(svg: dict[str, Any], tx: float, ty: float, tol: float = 1e-6) -> bool:
    for pt in svg.get("points", []):
        if abs(float(pt["x"]) - tx) <= tol and abs(float(pt["y"]) - ty) <= tol:
            return True
    return False


@mc_verifier("MAT-04-01")
def verify_mat_04_01(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = sqrt(12 - 2x) / (x^2 - x - 6) + 1 / sqrt(x + 4)
    # Method 1: Analytical interval (-4, 6] \ {-2, 3}
    ints_m1 = [x for x in range(-3, 7) if x not in (-2, 3)]

    # Method 2: Direct domain & evaluation scan over [-30, 30]
    ints_m2 = []
    for x in range(-30, 31):
        if 12 - 2 * x >= 0 and x + 4 > 0 and (x * x - x - 6) != 0:
            val = math.sqrt(12 - 2 * x) / (x * x - x - 6) + 1.0 / math.sqrt(x + 4)
            require(math.isfinite(val), f"Non-finite value at x={x}")
            ints_m2.append(x)

    require(ints_m1 == ints_m2 == [-3, -1, 0, 1, 2, 4, 5, 6], f"Domain mismatch: {ints_m1} vs {ints_m2}")
    total = sum(ints_m2)
    require(total == 14, f"Expected sum 14, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [6, -4, -2, 3, 14])
    return VerificationRecord(q["id"], f"B{q['tier']}", "domain_dual_eval", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-02")
def verify_mat_04_02(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = -2(x - 1)^2 + 11 on [-2, 5]
    def f(x: Fraction) -> Fraction:
        return -2 * (x - 1) ** 2 + 11

    # Method 1: Analytical vertex + endpoints
    vertex_x = Fraction(1)
    require(Fraction(-2) <= vertex_x <= Fraction(5), "Vertex must lie inside [-2, 5]")
    M_ana = f(vertex_x)
    m_ana = min(f(Fraction(-2)), f(Fraction(5)))
    require(M_ana == 11 and m_ana == -21, f"Unexpected analytic range [{m_ana}, {M_ana}]")

    # Method 2: Dense grid check over [-2, 5] with step 1/200
    grid_vals = [f(Fraction(-2) + Fraction(k, 200)) for k in range(0, 7 * 200 + 1)]
    require(max(grid_vals) == M_ana and min(grid_vals) == m_ana, "Grid range mismatch")

    total = m_ana + M_ana
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [11, -7, -21, -10])
    return VerificationRecord(q["id"], f"B{q['tier']}", "quadratic_range_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-03")
def verify_mat_04_03(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (3x - 7) / (x - 2) = 3 - 1/(x - 2)
    def f(x: Fraction) -> Fraction:
        return (3 * x - 7) / (x - 2)

    def f_inv(y: Fraction) -> Fraction:
        return (2 * y - 7) / (y - 3)

    a = Fraction(2)
    b = Fraction(3)
    for test_x in (Fraction(-5), Fraction(0), Fraction(1), Fraction(5, 2), Fraction(7)):
        require(f(test_x) == b - Fraction(1) / (test_x - a), "Decomposition identity failed")
        require(f_inv(f(test_x)) == test_x, "Inverse left identity failed")

    # Method 1: Apply f_inv twice
    y1 = f_inv(Fraction(5))
    y2 = f_inv(y1)
    require(y1 == Fraction(3, 2) and y2 == Fraction(8, 3), f"Unexpected inverse steps: {y1}, {y2}")

    # Method 2: Forward round-trip check
    require(f(f(y2)) == Fraction(5), "Forward double-composition check failed")

    total = y2 + a + b
    require(total == Fraction(23, 3), f"Expected 23/3, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [Fraction(3, 2), Fraction(8, 3), Fraction(23, 3)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rational_inverse_frac", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-04")
def verify_mat_04_04(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = 2*sqrt(x+1) - 1 on [-1, 8], g(x) = 12/(x+2) - 1 on [0, 4]
    def f_num(x: float) -> float:
        return 2.0 * math.sqrt(x + 1.0) - 1.0

    def g_num(x: float) -> float:
        return 12.0 / (x + 2.0) - 1.0

    def f_inv(y: Fraction) -> Fraction:
        return ((y + 1) / 2) ** 2 - 1

    def g_frac(x: Fraction) -> Fraction:
        return Fraction(12) / (x + 2) - 1

    def g_inv(y: Fraction) -> Fraction:
        return Fraction(12) / (y + 1) - 2

    # Check monotonicity (1-1) on stated domains
    f_samples = [f_num(-1 + 9 * i / 50) for i in range(51)]
    g_samples = [g_num(0 + 4 * i / 50) for i in range(51)]
    require(all(f_samples[i] < f_samples[i + 1] for i in range(50)), "f must be strictly increasing")
    require(all(g_samples[i] > g_samples[i + 1] for i in range(50)), "g must be strictly decreasing")

    # Compute exact terms
    t1 = f_inv(g_frac(Fraction(0)))              # f^-1(5) = 8
    t2 = g_inv(Fraction(1))                      # g^-1(f(0)) = g^-1(1) = 4
    t3 = g_inv(f_inv(Fraction(3)))               # (f o g)^-1(3) = g^-1(f^-1(3)) = g^-1(3) = 1
    require(abs(f_num(0.0) - 1.0) < 1e-12, "f(0) != 1")
    require(abs(f_num(float(t1)) - float(g_frac(Fraction(0)))) < 1e-12, "Round-trip t1 failed")
    require(g_frac(t2) == Fraction(1), "Round-trip t2 failed")
    require(abs(f_num(float(g_frac(t3))) - 3.0) < 1e-12, "Round-trip (f o g)(t3) == 3 failed")

    val = t1 - t2 - t3
    require((t1, t2, t3, val) == (8, 4, 1, 3), f"Unexpected terms {(t1, t2, t3, val)}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-04-04 svg must be coordinatePlot")
        polylines = svg.get("polylines", [])
        require(len(polylines) == 2, "MAT-04-04 must have 2 curve polylines")
        _check_polyline_matches(polylines[0]["points"], f_num, "MAT-04-04 f(x)")
        _check_polyline_matches(polylines[1]["points"], g_num, "MAT-04-04 g(x)")
        for px, py in [(-1, -1), (0, 1), (3, 3), (8, 5), (0, 5), (1, 3), (4, 1)]:
            require(_find_svg_point(svg, px, py), f"MAT-04-04 missing marked SVG point ({px}, {py})")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, val)
    assert_solution_grounded(q, [8, 4, 1, 3])
    return VerificationRecord(q["id"], f"B{q['tier']}", "graph_comp_inv_svg", res, q["answer"], True, True, True)


@mc_verifier("MAT-04-05")
def verify_mat_04_05(q: dict[str, Any]) -> VerificationRecord:
    # Verify data table synced with solver
    table = q.get("table")
    require(isinstance(table, dict), "MAT-04-05 must contain data table")
    vs = [Fraction(int(x)) for x in table["headers"][1:]]
    ds = [Fraction(int(y)) for y in table["rows"][0][1:]]
    require(vs == [10, 20, 30] and ds == [15, 50, 105], f"Table data mismatch: {vs}, {ds}")

    # Solve d(v) = a*v^2 + b*v from first two rows
    # 100a + 10b = 15 => 10a + b = 3/2; 400a + 20b = 50 => 20a + b = 5/2
    a = (ds[1] / vs[1] - ds[0] / vs[0]) / (vs[1] - vs[0])
    b = ds[0] / vs[0] - a * vs[0]
    require(a == Fraction(1, 10) and b == Fraction(1, 2), f"Unexpected (a,b)={(a, b)}")
    # Independently confirm 3rd experimental measurement
    require(a * vs[2] ** 2 + b * vs[2] == ds[2], "3rd table point fails quadratic model")

    def solve_nonneg(target_d: int) -> Fraction:
        # a*v^2 + b*v - target_d = 0 => v^2 + 5v - 10*target_d = 0
        disc = 25 + 40 * target_d
        root = math.isqrt(disc)
        require(root * root == disc, f"Discriminant {disc} not a perfect square")
        v = Fraction(-5 + root, 2)
        require(v >= 0 and a * v * v + b * v == target_d, "Root check failed")
        return v

    v1 = solve_nonneg(75)
    v2 = solve_nonneg(180)
    width = v2 - v1
    require((v1, v2, width) == (25, 40, 15), f"Unexpected speed bounds {(v1, v2, width)}")
    res = assert_answer_matches(q, width)
    assert_solution_grounded(q, [25, 40, 15, 105])
    return VerificationRecord(q["id"], f"B{q['tier']}", "quadratic_table_inv", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-06")
def verify_mat_04_06(q: dict[str, Any]) -> VerificationRecord:
    # Vertex T(1, 1), intersection P(4, 4) => f(x) = a(x-1)^2 + 1
    a = Fraction(4 - 1, (4 - 1) ** 2)
    require(a == Fraction(1, 3), f"Expected a=1/3, got {a}")

    def f_frac(x: Fraction) -> Fraction:
        return a * (x - 1) ** 2 + 1

    def f_num(x: float) -> float:
        return (x - 1.0) ** 2 / 3.0 + 1.0

    def finv_num(y: float) -> float:
        return 1.0 + math.sqrt(3.0 * (y - 1.0))

    val_f7 = f_frac(Fraction(7))
    rad = 3 * (28 - 1)
    sr = math.isqrt(rad)
    require(sr * sr == rad, "3*(28-1) must be exact square")
    val_finv28 = Fraction(1 + sr)
    require(f_frac(val_finv28) == Fraction(28), "Inverse round-trip failed for 28")

    total = val_f7 + val_finv28
    require((val_f7, val_finv28, total) == (13, 10, 23), f"Unexpected result {(val_f7, val_finv28, total)}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-04-06 svg must be coordinatePlot")
        lines = svg.get("lines", [])
        require(len(lines) == 1, "MAT-04-06 must show y=x symmetry line")
        ln = lines[0]
        require(abs(ln["x1"] - ln["y1"]) < 1e-6 and abs(ln["x2"] - ln["y2"]) < 1e-6, "Symmetry line must satisfy y=x")
        polylines = svg.get("polylines", [])
        require(len(polylines) == 2, "MAT-04-06 must plot f and f^-1")
        _check_polyline_matches(polylines[0]["points"], f_num, "MAT-04-06 f(x)")
        _check_polyline_matches(polylines[1]["points"], finv_num, "MAT-04-06 f^-1(x)")
        # Verify exact geometric reflection symmetry (x, y) <-> (y, x)
        require(len(polylines[0]["points"]) == len(polylines[1]["points"]), "Reflection point count mismatch")
        for (x0, y0), (x1, y1) in zip(polylines[0]["points"], polylines[1]["points"]):
            require(abs(x0 - y1) < 1e-4 and abs(y0 - x1) < 1e-4, "f^-1 polyline is not exact y=x reflection of f")
        require(_find_svg_point(svg, 1, 1) and _find_svg_point(svg, 4, 4), "Missing T(1,1) or P(4,4) point")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [13, 10, 23])
    return VerificationRecord(q["id"], f"B{q['tier']}", "symmetry_yx_svg", res, q["answer"], True, True, True)


@mc_verifier("MAT-04-07")
def verify_mat_04_07(q: dict[str, Any]) -> VerificationRecord:
    # S(t) = a*sqrt(t - 3) + b, S(3) = 12, S(7) = 22
    b = Fraction(12)
    a = Fraction(22 - 12, 2)
    require((a, b) == (5, 12), "Unexpected (a, b)")

    # Method 1: Algebraic quadratic t^2 - 19t + 84 < 0 => (7, 12)
    ints_m1 = [t for t in range(3, 100) if (t - 7) * (t - 12) < 0]

    # Method 2: Direct evaluation of S(t) > t + 15 on t in [3, 500]
    ints_m2 = []
    for t in range(3, 501):
        lhs_sq = 25 * (t - 3)
        rhs = t + 3
        require(rhs > 0, "RHS must be positive for t >= 3")
        cond_exact = lhs_sq > rhs * rhs
        cond_float = (5.0 * math.sqrt(t - 3) + 12.0) > (t + 15.0 + 1e-12)
        if t not in (7, 12):
            require(cond_exact == cond_float, f"Float/exact mismatch at t={t}")
        if cond_exact:
            ints_m2.append(t)

    require(ints_m1 == ints_m2 == [8, 9, 10, 11], f"Solution mismatch: {ints_m1} vs {ints_m2}")
    total = sum(ints_m2)
    require(total == 38, f"Expected 38, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [5, 12, 84, 38])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sqrt_ineq_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-08")
def verify_mat_04_08(q: dict[str, Any]) -> VerificationRecord:
    # 2x + L = 36, x >= 2, L >= 22 => x in [2, 7]; A(x) = x*(36 - 2x)
    def area(x: Fraction) -> Fraction:
        return x * (36 - 2 * x)

    # Method 1: Analytic restricted domain [2, 7], vertex at 9 > 7
    x_max = Fraction(7)
    max_area_ana = area(x_max)
    require(max_area_ana == 154, f"Expected 154, got {max_area_ana}")
    require(36 - 2 * Fraction(9) < 22, "Unconstrained vertex x=9 must violate L>=22")

    # Method 2: Dense feasible scan over [2, 7] step 1/200
    best = Fraction(-1)
    for k in range(0, 5 * 200 + 1):
        x = Fraction(2) + Fraction(k, 200)
        L = 36 - 2 * x
        require(x >= 2 and L >= 22, "Feasibility check failed")
        val = area(x)
        if val > best:
            best = val
    require(best == max_area_ana == 154, f"Grid max {best} != analytic max {max_area_ana}")

    res = assert_answer_matches(q, max_area_ana)
    assert_solution_grounded(q, [162, 22, 7, 154])
    return VerificationRecord(q["id"], f"B{q['tier']}", "constrained_quad_opt", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-09")
def verify_mat_04_09(q: dict[str, Any]) -> VerificationRecord:
    # Statement I: f1: [2, inf) -> [-3, inf), f1(x) = (x-2)^2 - 3
    xs1 = [2.0 + 0.25 * k for k in range(40)]
    ys1 = [(x - 2.0) ** 2 - 3.0 for x in xs1]
    s1_inc = all(ys1[i] < ys1[i + 1] for i in range(len(ys1) - 1))
    s1_surj = all(abs(((2.0 + math.sqrt(y + 3.0)) - 2.0) ** 2 - 3.0 - y) < 1e-11 for y in [-3.0, -2.5, 0.0, 6.0, 100.0])
    s1 = s1_inc and s1_surj

    # Statement II: f2: R\{3} -> R\{2}, f2(x) = (2x+1)/(x-3)
    def f2(x: Fraction) -> Fraction:
        return (2 * x + 1) / (x - 3)

    def f2_inv(y: Fraction) -> Fraction:
        return (3 * y + 1) / (y - 2)

    s2 = True
    for y in [Fraction(-10), Fraction(0), Fraction(3, 2), Fraction(5, 2), Fraction(9)]:
        x = f2_inv(y)
        if x == 3 or f2(x) != y:
            s2 = False

    # Statement III: f3: [1, inf) -> [0, inf), f3(x) = sqrt(x-1) + 2 (range [2, inf) != [0, inf))
    min_f3 = math.sqrt(1.0 - 1.0) + 2.0
    counterexample_y = 1.0
    s3 = not (0.0 <= counterexample_y < min_f3)

    # Statement IV: f4: R -> [1, inf), f4(x) = x^2 + 1 (not 1-1: f4(-2) == f4(2))
    s4 = ((-2) ** 2 + 1) != (2 ** 2 + 1)

    require((s1, s2, s3, s4) == (True, True, False, False), f"Unexpected truth tuple {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["[-3, \\infty)", "y = 1", "f_4(-2) = f_4(2) = 5", "I ve II"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bijection_4_audit", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-10")
def verify_mat_04_10(q: dict[str, Any]) -> VerificationRecord:
    # C(x) = (60 + 3x) / (4 + x) = 3 + 48/(x + 4)
    def C(x: Fraction) -> Fraction:
        return (60 + 3 * x) / (4 + x)

    def C_inv(y: Fraction) -> Fraction:
        return Fraction(48) / (y - 3) - 4

    # Check strictly decreasing on [0, 50]
    require(all(C(Fraction(k)) > C(Fraction(k + 1)) for k in range(50)), "C(x) must be strictly decreasing")
    x1 = C_inv(Fraction(9))
    x2 = C_inv(Fraction(5))
    require(C(x1) == Fraction(9) and C(x2) == Fraction(5), "Round-trip check failed")
    total = x1 + x2
    require((x1, x2, total) == (4, 20, 24), f"Unexpected volumes {(x1, x2, total)}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [48, 4, 20, 24])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rational_dilution_inv", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-11")
def verify_mat_04_11(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = -(1/3)(x+1)(x-5), g(x) = (1/2)(x-2)^2, solve f(x)*g(x)/(x^2 - 3x) >= 0
    def f_frac(x: Fraction) -> Fraction:
        return -Fraction(1, 3) * (x + 1) * (x - 5)

    def g_frac(x: Fraction) -> Fraction:
        return Fraction(1, 2) * (x - 2) ** 2

    def f_num(x: float) -> float:
        return -(x + 1.0) * (x - 5.0) / 3.0

    def g_num(x: float) -> float:
        return 0.5 * (x - 2.0) ** 2

    # Method 1: Exact Fraction brute-force over all integers in [-50, 50]
    ints_m1 = []
    for xi in range(-50, 51):
        x = Fraction(xi)
        den = x * x - 3 * x
        if den == 0:
            continue
        if (f_frac(x) * g_frac(x)) / den >= 0:
            ints_m1.append(xi)

    # Method 2: Analytic sign intervals [-1, 0) U {2} U (3, 5]
    ints_m2 = [xi for xi in range(-50, 51) if (-1 <= xi < 0) or (xi == 2) or (3 < xi <= 5)]
    # Verify isolated root property at x = 2 (neighbors in (0, 3) are strictly negative)
    for nb in (Fraction(1), Fraction(3, 2), Fraction(5, 2)):
        require((f_frac(nb) * g_frac(nb)) / (nb * nb - 3 * nb) < 0, f"Neighbor {nb} should be negative")

    require(ints_m1 == ints_m2 == [-1, 2, 4, 5], f"Integer set mismatch: {ints_m1} vs {ints_m2}")
    total = sum(ints_m1)
    require(total == 10, f"Expected 10, got {total}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-04-11 svg must be coordinatePlot")
        polylines = svg.get("polylines", [])
        require(len(polylines) == 2, "MAT-04-11 must plot f and g")
        _check_polyline_matches(polylines[0]["points"], f_num, "MAT-04-11 f(x)")
        _check_polyline_matches(polylines[1]["points"], g_num, "MAT-04-11 g(x)")
        for px, py in [(-1, 0), (2, 3), (5, 0), (2, 0)]:
            require(_find_svg_point(svg, px, py), f"MAT-04-11 missing marked point ({px}, {py})")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["x = 2", "x = 0", "x = 3", "10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "graph_ineq_isolated_svg", res, q["answer"], True, True, True)


@mc_verifier("MAT-04-12")
def verify_mat_04_12(q: dict[str, Any]) -> VerificationRecord:
    # sqrt(3x + 16) > x + 2
    # Method 1: Two-case analytic union [-16/3, -2) U [-2, 3)
    case1 = [x for x in range(-50, 51) if 3 * x + 16 >= 0 and x + 2 < 0]
    case2 = [x for x in range(-50, 51) if x + 2 >= 0 and (x + 4) * (x - 3) < 0]
    ints_m1 = sorted(set(case1 + case2))

    # Method 2: Direct exact + float evaluation over [-50, 50]
    ints_m2 = []
    for x in range(-50, 51):
        if 3 * x + 16 < 0:
            continue
        exact_ok = (x + 2 < 0) or (3 * x + 16 > (x + 2) ** 2)
        float_ok = math.sqrt(3 * x + 16) > (x + 2 + 1e-12)
        if x != 3:
            require(exact_ok == float_ok, f"Float/exact mismatch at x={x}")
        if exact_ok:
            ints_m2.append(x)

    require(ints_m1 == ints_m2 == [-5, -4, -3, -2, -1, 0, 1, 2], f"Root mismatch: {ints_m1} vs {ints_m2}")
    # Verify blind-squaring trap misses -5 and -4
    blind_sq = [x for x in range(-50, 51) if (x + 4) * (x - 3) < 0]
    require(-5 not in blind_sq and -4 not in blind_sq, "Blind-squaring trap check failed")

    total = sum(ints_m2)
    require(total == -12, f"Expected -12, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["-5", "-4", "3", "-12"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sqrt_ineq_sign_cases", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-13")
def verify_mat_04_13(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (133 - x^2) / 12 on [0, inf) -> (-inf, 133/12]
    def f_frac(x: Fraction) -> Fraction:
        return (133 - x * x) / 12

    # Method 1: Algebraic symmetric system (y - x)(1 - (x + y)/12) = 0
    # Branch 1 (y = x): x^2 + 12x - 133 = (x + 19)(x - 7) = 0 => x = 7
    # Branch 2 (x + y = 12): x^2 - 12x + 11 = (x - 1)(x - 11) = 0 => x = 1, 11
    roots = [Fraction(1), Fraction(7), Fraction(11)]
    for r in roots:
        y = f_frac(r)
        require(r >= 0 and y >= 0, f"Root {r} outside intersection domain")
        require(f_frac(y) == r, f"f(f({r})) != {r}")
        # Confirm f(r) == f^-1(r) = sqrt(133 - 12r)
        rad = 133 - 12 * int(r)
        sr = math.isqrt(rad)
        require(sr * sr == rad and Fraction(sr) == y, f"Inverse equality failed at {r}")

    # Method 2: Dense scan of h(x) = (133 - x^2)/12 - sqrt(133 - 12x) on [0, 133/12]
    # Count sign changes + exact zeros to guarantee NO missed real roots
    def h(x: float) -> float:
        return (133.0 - x * x) / 12.0 - math.sqrt(max(0.0, 133.0 - 12.0 * x))

    n_steps = 22000
    x_hi = 133.0 / 12.0
    xs = [x_hi * i / n_steps for i in range(n_steps + 1)]
    hs = [h(x) for x in xs]
    detected = []
    for i in range(n_steps):
        if hs[i] == 0.0 or (hs[i] < 0 < hs[i + 1]) or (hs[i] > 0 > hs[i + 1]):
            mid = 0.5 * (xs[i] + xs[i + 1])
            if not detected or abs(mid - detected[-1]) > 0.05:
                detected.append(mid)
    require(len(detected) == 3, f"Expected exactly 3 real roots, detected {detected}")
    for det, exact_r in zip(detected, [1.0, 7.0, 11.0]):
        require(abs(det - exact_r) < 0.01, f"Detected root {det} != {exact_r}")

    total = sum(roots)
    require(total == 19, f"Expected 19, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [1, 7, 11, 19])
    return VerificationRecord(q["id"], f"B{q['tier']}", "decreasing_inv_offdiag", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-14")
def verify_mat_04_14(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (1/2)(x - 2)^2 - 2, vertex (2, -2), zeros 0 and 4
    def f_num(x: float) -> float:
        return 0.5 * (x - 2.0) ** 2 - 2.0

    def solve_f_eq(val: float) -> list[float]:
        rhs = 2.0 * (val + 2.0)
        if rhs < -1e-12:
            return []
        if abs(rhs) <= 1e-12:
            return [2.0]
        sq = math.sqrt(rhs)
        return [2.0 - sq, 2.0 + sq]

    def count_ff_roots(m: float) -> list[float]:
        u_roots = solve_f_eq(m)
        x_roots: list[float] = []
        for u in u_roots:
            for x in solve_f_eq(u):
                if not any(abs(x - prev) < 1e-7 for prev in x_roots):
                    x_roots.append(x)
        return sorted(x_roots)

    # Method 1: Analytic unique value m = f(-2) = 6
    m_exact = Fraction(1, 2) * (-2 - 2) ** 2 - 2
    require(m_exact == 6, f"Expected m=6, got {m_exact}")
    roots_at_6 = count_ff_roots(6.0)
    require(len(roots_at_6) == 3, f"Expected 3 roots at m=6, got {roots_at_6}")
    for rx, ex in zip(roots_at_6, [-2.0, 2.0, 6.0]):
        require(abs(rx - ex) < 1e-9 and abs(f_num(f_num(rx)) - 6.0) < 1e-9, f"Root {rx} check failed")

    # Method 2: Exhaustive regime test proving m = 6 is unique
    regime_checks = [
        (-5.0, 0), (-2.01, 0), (-2.0, 2), (-1.99, 4), (0.0, 4),
        (2.0, 4), (4.0, 4), (5.99, 4), (6.0, 3), (6.01, 2), (10.0, 2),
    ]
    for m_val, expected_cnt in regime_checks:
        got_cnt = len(count_ff_roots(m_val))
        require(got_cnt == expected_cnt, f"At m={m_val}, expected {expected_cnt} roots, got {got_cnt}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-04-14 svg must be coordinatePlot")
        polylines = svg.get("polylines", [])
        require(len(polylines) == 1, "MAT-04-14 must plot y=f(x)")
        _check_polyline_matches(polylines[0]["points"], f_num, "MAT-04-14 f(x)")
        for px, py in [(0, 0), (2, -2), (4, 0)]:
            require(_find_svg_point(svg, px, py), f"MAT-04-14 missing marked point ({px}, {py})")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, m_exact)
    assert_solution_grounded(q, ["T(2, -2)", "u_1 = -2", "6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "comp_3_roots_svg", res, q["answer"], True, True, True)


@mc_verifier("MAT-04-15")
def verify_mat_04_15(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = sqrt(4 - x^2) / x, g(x) = (4x - 16) / (x - 1)
    # Method 1: Analytic [3, 7] \ {4}
    ints_m1 = [x for x in range(3, 8) if x != 4]

    # Method 2: Exact Fraction brute-force over [-50, 50]
    ints_m2 = []
    for xi in range(-50, 51):
        if xi == 1:
            continue
        gx = Fraction(4 * xi - 16, xi - 1)
        if gx != 0 and (4 - gx * gx) >= 0:
            ints_m2.append(xi)

    require(ints_m1 == ints_m2 == [3, 5, 6, 7], f"Domain integer mismatch: {ints_m1} vs {ints_m2}")
    total = sum(ints_m2)
    require(total == 21, f"Expected 21, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [3, 4, 7, 21])
    return VerificationRecord(q["id"], f"B{q['tier']}", "comp_domain_exact", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-16")
def verify_mat_04_16(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (2x - 1) / (x + 1), compute f^(2027)(3) + f^(2029)(3)
    def f(x: Fraction) -> Fraction:
        require(x != -1, "Singularity x=-1 hit during iteration")
        return (2 * x - 1) / (x + 1)

    # Method 1: Direct exact Fraction execution of all 2029 iterations
    seq = [Fraction(3)]
    cur = Fraction(3)
    for _ in range(2029):
        cur = f(cur)
        seq.append(cur)

    # Method 2: Verify minimal period = 6 and modular reduction matches direct execution
    cycle = seq[1:7]
    require(
        cycle == [Fraction(5, 4), Fraction(2, 3), Fraction(1, 5), Fraction(-1, 2), Fraction(-4), Fraction(3)],
        f"Unexpected 6-cycle: {cycle}",
    )
    require(Fraction(3) not in seq[1:6], "Period must be strictly 6")
    val_2027 = seq[2027]
    val_2029 = seq[2029]
    require(val_2027 == seq[2027 % 6] == Fraction(-4), f"2027 mismatch: {val_2027}")
    require(val_2029 == seq[2029 % 6] == Fraction(5, 4), f"2029 mismatch: {val_2029}")

    total = val_2027 + val_2029
    require(total == Fraction(-11, 4), f"Expected -11/4, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [Fraction(5, 4), -4, r"-\frac{11}{4}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "iterated_rational_2029", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-17")
def verify_mat_04_17(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (2x + m) / (x - 3) = 2 + (m + 6) / (x - 3), strictly increasing on (3, inf)
    def f(x: Fraction, m: Fraction) -> Fraction:
        return (2 * x + m) / (x - 3)

    # Verify I: strictly increasing on (3, inf) <=> m < -6
    for m_val in [Fraction(-12), Fraction(-7), Fraction(-13, 2)]:
        pts = [Fraction(4), Fraction(5), Fraction(10), Fraction(100)]
        vals = [f(x, m_val) for x in pts]
        require(all(vals[i] < vals[i + 1] for i in range(len(vals) - 1)), f"Should increase on (3,inf) for m={m_val}")
    for m_val in [Fraction(-6), Fraction(-5), Fraction(0), Fraction(4)]:
        require(not (f(Fraction(4), m_val) < f(Fraction(5), m_val)), f"Must not strictly increase for m={m_val}")
    s1 = True

    # Verify II: NOT increasing on entire R \ {3} (counterexample x1=2 < 4=x2)
    s2 = True
    for m_val in [Fraction(-12), Fraction(-7), Fraction(-13, 2)]:
        if f(Fraction(2), m_val) > f(Fraction(4), m_val):
            s2 = False
    require(s2 is False, "Counterexample x1=2 < 4=x2 must refute statement II")

    # Verify III: f(x) > 2 <=> x in (-inf, 3) for every m < -6
    s3 = True
    for m_val in [Fraction(-12), Fraction(-7), Fraction(-13, 2)]:
        for x_lt in [Fraction(-100), Fraction(-5), Fraction(0), Fraction(5, 2)]:
            if not (f(x_lt, m_val) > 2):
                s3 = False
        for x_gt in [Fraction(7, 2), Fraction(4), Fraction(10), Fraction(100)]:
            if f(x_gt, m_val) > 2:
                s3 = False
    require((s1, s2, s3) == (True, False, True), f"Unexpected truth tuple {(s1, s2, s3)}")

    res = assert_answer_matches(q, "I ve III")
    assert_solution_grounded(q, ["m < -6", "f(2)", "f(4)", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rational_mono_audit", res, q["answer"], False, True, True)


@mc_verifier("MAT-04-18")
def verify_mat_04_18(q: dict[str, Any]) -> VerificationRecord:
    # f(sqrt(x - 1) + 1) = x + 4*sqrt(x - 1) + 2 for x >= 1
    # Method 1: Algebraic substitution u = sqrt(x - 1) + 1 => f(u) = u^2 + 2u, f^-1(y) = sqrt(y + 1) - 1
    def f_rule(u: float) -> float:
        return u * u + 2.0 * u

    for k in range(0, 101):
        x = 1.0 + 0.5 * k
        u = math.sqrt(x - 1.0) + 1.0
        rhs = x + 4.0 * math.sqrt(x - 1.0) + 2.0
        require(abs(f_rule(u) - rhs) < 1e-10, f"Functional identity failed at x={x}")

    r1 = math.isqrt(255 + 1)
    require(r1 * r1 == 256, "256 not square")
    y1 = r1 - 1  # 15
    r2 = math.isqrt(y1 + 1)
    require(r2 * r2 == 16, "16 not square")
    ans = r2 - 1  # 3
    require((y1, ans) == (15, 3), f"Unexpected inverse steps {(y1, ans)}")

    # Method 2: Independent direct verification on the ORIGINAL functional equation without using f(u) = u^2 + 2u
    # u = 3 => sqrt(x - 1) + 1 = 3 => x = 5
    x_first = (ans - 1) ** 2 + 1
    f_of_3 = x_first + 4 * math.isqrt(x_first - 1) + 2
    require(f_of_3 == 15, f"Direct check f(3)={f_of_3} != 15")
    # u = 15 => sqrt(x - 1) + 1 = 15 => x = 197
    x_second = (f_of_3 - 1) ** 2 + 1
    f_of_15 = x_second + 4 * math.isqrt(x_second - 1) + 2
    require(f_of_15 == 255, f"Direct check f(15)={f_of_15} != 255")

    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, [15, 256, 16, 3])
    return VerificationRecord(q["id"], f"B{q['tier']}", "functional_eq_dual", res, q["answer"], False, True, True)


@oe_verifier("MAT-04-OE1")
def verify_mat_04_oe1(oe: dict[str, Any]) -> VerificationRecord:
    # T(P) = (P - 2)^2 + 24 on [2, 8] -> [24, 60]
    # Q(T) = 10 - 40 / (T - 20) on [24, 60] -> [0, 9]
    def T_frac(p: Fraction) -> Fraction:
        return (p - 2) ** 2 + 24

    def Q_frac(t: Fraction) -> Fraction:
        return 10 - Fraction(40) / (t - 20)

    def QT_num(p: float) -> float:
        return 10.0 - 40.0 / ((p - 2.0) ** 2 + 4.0)

    # Part a: endpoints, strict monotonicity, inverse round-trips
    require(T_frac(Fraction(2)) == 24 and T_frac(Fraction(8)) == 60, "T endpoints mismatch")
    require(Q_frac(Fraction(24)) == 0 and Q_frac(Fraction(60)) == 9, "Q endpoints mismatch")
    require(all(T_frac(Fraction(2) + Fraction(k, 10)) < T_frac(Fraction(2) + Fraction(k + 1, 10)) for k in range(60)), "T not increasing")
    require(all(Q_frac(Fraction(24) + Fraction(k)) < Q_frac(Fraction(25) + Fraction(k)) for k in range(36)), "Q not increasing")

    for y in [24, 28, 40, 60]:
        p = 2.0 + math.sqrt(y - 24.0)
        require(abs((p - 2.0) ** 2 + 24.0 - y) < 1e-11, f"T^-1 round-trip failed at y={y}")
    for qv in [Fraction(0), Fraction(5), Fraction(8), Fraction(9)]:
        t = 20 + Fraction(40) / (10 - qv)
        require(Q_frac(t) == qv, f"Q^-1 round-trip failed at q={qv}")

    # Part b: composite (Q o T)(6) = 8 and (Q o T)^-1(5) = 4
    q_at_6 = Q_frac(T_frac(Fraction(6)))
    t_for_5 = 20 + Fraction(40) / (10 - 5)  # 28
    p_for_5 = 2 + math.isqrt(int(t_for_5) - 24)  # 4
    require(q_at_6 == 8 and t_for_5 == 28 and p_for_5 == 4, f"Part b mismatch: {(q_at_6, t_for_5, p_for_5)}")
    require(Q_frac(T_frac(Fraction(p_for_5))) == 5, "Forward check (Q o T)(4) == 5 failed")

    # Part c: 5 <= (Q o T)(P) <= 8 on [2, 8] <=> P in [4, 6]
    for k in range(0, 601):
        p = Fraction(2) + Fraction(k, 100)
        val = Q_frac(T_frac(p))
        in_band = (5 <= val <= 8)
        in_p_range = (4 <= p <= 6)
        require(in_band == in_p_range, f"Inequality mismatch at P={p}: val={val}")

    # Part d: (Q o T)(P) < 10 strictly for all P >= 2
    for p_big in [Fraction(8), Fraction(20), Fraction(100), Fraction(10000)]:
        require(Q_frac(T_frac(p_big)) < 10, f"Ceiling bound failed at P={p_big}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-04-OE1 svg must be coordinatePlot")
        polylines = svg.get("polylines", [])
        require(len(polylines) == 1, "MAT-04-OE1 must plot (Q o T)(P)")
        _check_polyline_matches(polylines[0]["points"], QT_num, "MAT-04-OE1 (Q o T)(P)")
        lines = svg.get("lines", [])
        require(any(abs(ln["y1"] - 10) < 1e-6 and abs(ln["y2"] - 10) < 1e-6 for ln in lines), "Missing y=10 ceiling line")
        for px, py in [(2, 0), (4, 5), (6, 8), (8, 9)]:
            require(_find_svg_point(svg, px, py), f"MAT-04-OE1 missing marked point ({px}, {py})")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(oe, [r"2 + \sqrt{y - 24}", r"20 + \frac{40}{10 - q}", 28, 8, 4, "[4, 6]", 10])
    return VerificationRecord(oe["id"], "OE", "oe_laser_cooling_svg", "8,4,[4,6],<10", "12pt", True, True, True)
