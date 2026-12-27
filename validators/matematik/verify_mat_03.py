"""Strict independent Python verifiers for Matematik Tema 03 (MAT-03).

Nicelikler ve Değişimler I: Doğrusal ve Mutlak Değer Fonksiyonları (9. Sınıf TYMM).
Every MC question (MAT-03-01 .. MAT-03-18) and ODSGM Open-Ended scenario (MAT-03-OE1)
is verified using exact rational arithmetic (Fraction), dual-method cross-checks,
SVG parameter synchronization, option equivalence checks, and solution grounding.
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


@mc_verifier("MAT-03-01")
def verify_mat_03_01(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = x -> scale by k>0 & reflect across x-axis -> -kx
    # shift 3 right & 4 up -> g(x) = -k(x - 3) + 4
    # passes through (5, -2): -k(5 - 3) + 4 = -2
    x_pt, y_pt = Fraction(5), Fraction(-2)
    h_shift, v_shift = Fraction(3), Fraction(4)
    k = -(y_pt - v_shift) / (x_pt - h_shift)
    require(k > 0 and k == Fraction(3), f"Expected k=3 > 0, got {k}")

    def g(x: Fraction) -> Fraction:
        return -k * (x - h_shift) + v_shift

    # Dual check: solve g(x)=0 from expanded form ax + b = 0
    a = -k
    b = k * h_shift + v_shift
    require(a == Fraction(-3) and b == Fraction(13), "Expanded linear form mismatch")
    zero_exact = -b / a
    require(g(x_pt) == y_pt, "Point (5,-2) check failed")
    require(g(zero_exact) == 0, "Zero verification failed")
    require(zero_exact == Fraction(13, 3), f"Expected 13/3, got {zero_exact}")

    res = assert_answer_matches(q, zero_exact)
    assert_solution_grounded(q, [3, -3, 13, Fraction(13, 3)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_transform_exact", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-02")
def verify_mat_03_02(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = -2|3x - 9| + 5 = -6|x - 3| + 5
    def f(x: Fraction) -> Fraction:
        return -2 * abs(3 * x - 9) + 5

    # Statement I: max value is 5 attained at x = 3
    sample_xs = [Fraction(n, 6) for n in range(-60, 120)]
    max_val = max(f(x) for x in sample_xs)
    s1 = (max_val == Fraction(5)) and (f(Fraction(3)) == Fraction(5)) and all(f(x) < 5 for x in sample_xs if x != 3)

    # Statement II: range is (-inf, 5] -> unbounded below and achieves all values <= 5
    s2 = (f(Fraction(3)) == 5) and (f(Fraction(1000)) < -5000) and (f(Fraction(-1000)) < -5000)

    # Statement III: f(x)=0 has two distinct roots whose sum is 6
    # -6|x - 3| + 5 = 0 -> |x - 3| = 5/6
    r1 = Fraction(3) - Fraction(5, 6)
    r2 = Fraction(3) + Fraction(5, 6)
    require(f(r1) == 0 and f(r2) == 0 and r1 != r2, "Roots check failed")
    s3 = (r1 + r2 == Fraction(6))

    # Statement IV claims rate of change on (3, inf) is -2 (actually -6)
    slope_right = (f(Fraction(10)) - f(Fraction(4))) / (Fraction(10) - Fraction(4))
    require(slope_right == Fraction(-6), f"Expected right slope -6, got {slope_right}")
    s4 = (slope_right == Fraction(-2))

    require((s1, s2, s3, s4) == (True, True, True, False), f"Statement truth tuple mismatch: {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["-6", "5", Fraction(13, 6), Fraction(23, 6), "6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "abs_qualitative_props", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-03")
def verify_mat_03_03(q: dict[str, Any]) -> VerificationRecord:
    # |2x - 5| <= 11 AND |x - 2| > 3, x in Z
    # Method 1: brute force over wide integer window
    bf_sols = [x for x in range(-100, 101) if abs(2 * x - 5) <= 11 and abs(x - 2) > 3]

    # Method 2: exact interval algebra
    # [-3, 8] intersect ((-inf, -1) U (5, inf)) -> [-3, -2] U [6, 8]
    left_end = Fraction(-11 + 5, 2)
    right_end = Fraction(11 + 5, 2)
    alg_sols = [x for x in range(int(left_end), int(right_end) + 1) if x < -1 or x > 5]

    require(bf_sols == alg_sols == [-3, -2, 6, 7, 8], f"Integer set mismatch: {bf_sols} vs {alg_sols}")
    total = sum(bf_sols)
    require(total == 16, f"Expected sum 16, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["-3", "8", "-2", "6", "7", "16"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "abs_ineq_dual_check", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-04")
def verify_mat_03_04(q: dict[str, Any]) -> VerificationRecord:
    # Piecewise electricity tariff: (0,60) -> (150,360) -> (250,660) -> (300,910)
    knots = [(0, 60), (150, 360), (250, 660), (300, 910)]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-03-04 svg must be coordinatePlot")
        pl_pts = [tuple(p) for p in svg["polylines"][0]["points"]]
        require(pl_pts == knots, f"MAT-03-04 polyline knots drift: {pl_pts} != {knots}")
        pt_coords = {(p["x"], p["y"]) for p in svg["points"]}
        require(pt_coords == set(knots), f"MAT-03-04 plotted points drift: {pt_coords}")

    assert_svg_synced(q, check_svg)

    def T(x: Fraction) -> Fraction:
        if x <= 150:
            return Fraction(60) + 2 * x
        if x <= 250:
            return Fraction(360) + 3 * (x - 150)
        return Fraction(660) + 5 * (x - 250)

    # Check knots match piecewise formula
    for kx, ky in knots:
        require(T(Fraction(kx)) == Fraction(ky), f"Knot mismatch at {kx}")

    # Method 1: exact algebraic endpoints of T(x)/x <= 3 (x > 0)
    # Piece 1: 60 + 2x <= 3x -> x >= 60 -> [60, 150]
    x_low = Fraction(60, 3 - 2)
    # Piece 2: 3x - 90 <= 3x -> always true on (150, 250]
    require(T(Fraction(200)) <= 3 * 200, "Piece 2 check failed")
    # Piece 3: 5x - 590 <= 3x -> 2x <= 590 -> x <= 295
    x_high = Fraction(590, 5 - 3)
    length_exact = x_high - x_low
    require(x_low == 60 and x_high == 295 and length_exact == 235, "Exact interval length mismatch")

    # Method 2: dense rational sampling across (0, 400] with step 1/2
    sat = [Fraction(n, 2) for n in range(1, 801) if T(Fraction(n, 2)) <= 3 * Fraction(n, 2)]
    require(min(sat) == x_low and max(sat) == x_high, f"Dense sample bounds mismatch: {min(sat)}..{max(sat)}")
    require(len(sat) == int(length_exact * 2) + 1, "Non-contiguous solution set detected")

    res = assert_answer_matches(q, length_exact)
    assert_solution_grounded(q, ["60", "295", "590", "235"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "piecewise_tariff_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-03-05")
def verify_mat_03_05(q: dict[str, Any]) -> VerificationRecord:
    # Table verification
    table = q.get("table")
    require(isinstance(table, dict) and len(table["rows"]) == 3, "MAT-03-05 table missing or malformed")
    rows = [(Fraction(r[0]), Fraction(r[1]), Fraction(r[2])) for r in table["rows"]]

    # Fit A(S) and B(S) from first two rows, verify collinearity on row 3
    mA = (rows[1][1] - rows[0][1]) / (rows[1][0] - rows[0][0])
    bA = rows[0][1] - mA * rows[0][0]
    mB = (rows[1][2] - rows[0][2]) / (rows[1][0] - rows[0][0])
    bB = rows[0][2] - mB * rows[0][0]
    require(mA == Fraction(6, 5) and bA == -4, f"A(S) params mismatch: {mA}, {bA}")
    require(mB == Fraction(4, 5) and bB == 5, f"B(S) params mismatch: {mB}, {bB}")
    require(mA * rows[2][0] + bA == rows[2][1], "Table row 3 A(S) not collinear")
    require(mB * rows[2][0] + bB == rows[2][2], "Table row 3 B(S) not collinear")

    def A(s: Fraction) -> Fraction:
        return mA * s + bA

    def B(s: Fraction) -> Fraction:
        return mB * s + bB

    # Method 1: exact interval intersection
    # |2/5 S - 9| <= 4 -> 5 <= 2/5 S <= 13 -> [25/2, 65/2]
    # |1/5 S - 4| <= 2 -> 2 <= 1/5 S <= 6 -> [10, 30]
    lo = max(Fraction(25, 2), Fraction(10))
    hi = min(Fraction(65, 2), Fraction(30))
    require(lo == Fraction(25, 2) and hi == Fraction(30), "Intersection bounds mismatch")
    alg_ints = [s for s in range(13, 31)]

    # Method 2: brute force integer scan over [-100, 200]
    bf_ints = [s for s in range(-100, 201) if abs(A(Fraction(s)) - B(Fraction(s))) <= 4 and abs(A(Fraction(s)) - s) <= 2]
    require(bf_ints == alg_ints and len(bf_ints) == 18, f"Integer count mismatch: {len(bf_ints)}")

    res = assert_answer_matches(q, len(bf_ints))
    assert_solution_grounded(q, [Fraction(6, 5), Fraction(4, 5), "12{,}5", "30", "13", "18"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_table_calibration", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-06")
def verify_mat_03_06(q: dict[str, Any]) -> VerificationRecord:
    # V(1, -4), A(-3, 0), C(0, 1)
    # f(x) = a|x - 1| - 4 passes through (-3, 0) -> a = 1
    a_abs = Fraction(4, abs(-3 - 1))
    require(a_abs == 1, "Absolute value slope a mismatch")

    def f(x: Fraction) -> Fraction:
        return a_abs * abs(x - 1) - 4

    # g(x) passes through A(-3, 0) and C(0, 1)
    m_g = Fraction(1 - 0, 0 - (-3))
    b_g = Fraction(1)

    def g(x: Fraction) -> Fraction:
        return m_g * x + b_g

    require(f(Fraction(-3)) == 0 and g(Fraction(-3)) == 0 and g(Fraction(0)) == 1, "Anchor point mismatch")

    # Right intersection B (x > 1): x - 5 = (1/3)x + 1 -> (2/3)x = 6 -> x = 9, y = 4
    bx = Fraction(6) / (1 - m_g)
    by = g(bx)
    require((bx, by) == (9, 4) and f(bx) == by, f"Intersection B mismatch: {(bx, by)}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-03-06 svg must be coordinatePlot")
        poly = [tuple(p) for p in svg["shadedPolygons"][0]["points"]]
        require(poly == [(-3, 0), (1, -4), (9, 4)], f"MAT-03-06 shaded triangle drift: {poly}")
        pl = [tuple(p) for p in svg["polylines"][0]["points"]]
        for px, py in pl:
            require(f(Fraction(px)) == Fraction(py), f"MAT-03-06 f(x) polyline point ({px},{py}) off curve")
        g_line = svg["lines"][0]
        require(
            g(Fraction(str(g_line["x1"]))) == Fraction(str(g_line["y1"]))
            and g(Fraction(str(g_line["x2"]))) == Fraction(str(g_line["y2"])),
            "MAT-03-06 g(x) line off equation",
        )

    assert_svg_synced(q, check_svg)

    # Method 1: Vertical slice at x = 1
    vert_seg = g(Fraction(1)) - f(Fraction(1))
    area_slice = Fraction(1, 2) * vert_seg * (bx - (-3))

    # Method 2: Shoelace formula on A(-3,0), V(1,-4), B(9,4)
    pts = [(Fraction(-3), Fraction(0)), (Fraction(1), Fraction(-4)), (bx, by)]
    shoe = abs(
        pts[0][0] * (pts[1][1] - pts[2][1])
        + pts[1][0] * (pts[2][1] - pts[0][1])
        + pts[2][0] * (pts[0][1] - pts[1][1])
    ) / 2

    require(area_slice == shoe == Fraction(32), f"Area mismatch: slice={area_slice}, shoe={shoe}")
    res = assert_answer_matches(q, area_slice)
    assert_solution_grounded(q, [Fraction(1, 3), "9", Fraction(16, 3), "12", "32"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "abs_line_area_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-03-07")
def verify_mat_03_07(q: dict[str, Any]) -> VerificationRecord:
    def K(t: Fraction) -> Fraction:
        return 180 - 12 * t

    def L(t: Fraction) -> Fraction:
        if t <= 5:
            return 30 + 18 * t
        return 120 + 6 * (t - 5)

    require(K(Fraction(5)) == L(Fraction(5)) == 120, "Meeting point at t=5 mismatch")

    # Method 1: Exact piecewise algebra
    # t in [0, 5]: |150 - 30t| <= 18 -> [132/30, 168/30] = [22/5, 28/5] -> intersect [0,5] = [22/5, 5]
    t1_lo = Fraction(150 - 18, 30)
    t1_hi = Fraction(5)
    # t in (5, 15]: |90 - 18t| <= 18 -> [72/18, 108/18] = [4, 6] -> intersect (5, 15] = (5, 6]
    t2_lo = Fraction(5)
    t2_hi = Fraction(90 + 18, 18)
    total_hours = (t1_hi - t1_lo) + (t2_hi - t2_lo)
    total_minutes = total_hours * 60
    require(total_hours == Fraction(8, 5) and total_minutes == 96, f"Expected 96 min, got {total_minutes}")

    # Method 2: Fine rational grid (1-minute increments across 0..900 min)
    sat_mins = [m for m in range(0, 901) if abs(K(Fraction(m, 60)) - L(Fraction(m, 60))) <= 18]
    require(min(sat_mins) == 264 and max(sat_mins) == 360, f"Minute bounds mismatch: {min(sat_mins)}..{max(sat_mins)}")
    require(max(sat_mins) - min(sat_mins) == 96, "Grid duration mismatch")

    res = assert_answer_matches(q, total_minutes)
    assert_solution_grounded(q, ["120", "36", "60", "96"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "piecewise_battery_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-08")
def verify_mat_03_08(q: dict[str, Any]) -> VerificationRecord:
    table = q.get("table")
    require(isinstance(table, dict) and len(table["rows"]) == 1, "MAT-03-08 table missing")
    xs = [Fraction(s) for s in table["headers"][1:]]
    ys = [Fraction(s) for s in table["rows"][0][1:]]
    pts = list(zip(xs, ys))
    require(pts == [(-2, 19), (1, 10), (4, 7), (7, 16)], f"Table points mismatch: {pts}")

    # Consecutive slopes prove h must lie strictly inside (1, 4)
    s01 = (ys[1] - ys[0]) / (xs[1] - xs[0])
    s12 = (ys[2] - ys[1]) / (xs[2] - xs[1])
    s23 = (ys[3] - ys[2]) / (xs[3] - xs[2])
    require((s01, s12, s23) == (-3, -1, 3), f"Slopes mismatch: {(s01, s12, s23)}")
    require(s01 < s12 < s23 and s01 == -s23, "Absolute value V-shape slope invariant failed")

    # Left line: y = -3x + cL; Right line: y = 3x + cR
    a_val = s23
    cL = ys[0] - s01 * xs[0]
    cR = ys[2] - s23 * xs[2]
    h = (cL - cR) / (2 * a_val)
    k = a_val * h + cR
    require((a_val, h, k) == (3, 3, 4), f"Expected (3,3,4), got {(a_val, h, k)}")

    def f(x: Fraction) -> Fraction:
        return a_val * abs(x - h) + k

    for px, py in pts:
        require(f(px) == py, f"Model failed at table point ({px}, {py})")

    # f(x) = 19 -> |x - 3| = 5 -> x = -2 or x = 8
    dist = (Fraction(19) - k) / a_val
    roots = sorted([h - dist, h + dist])
    require(roots == [-2, 8], f"Roots of f(x)=19 mismatch: {roots}")
    x0 = [r for r in roots if r != -2][0]
    ans = k + x0
    require(ans == 12, f"Expected 12, got {ans}")

    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["-3", "-1", "3", "4", "8", "12"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hidden_vertex_recovery", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-09")
def verify_mat_03_09(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (b - 2a)x + a + 12, g(x) = (-a - b)x + 4b - 1
    # Parallel non-coincident: b - 2a = -a - b => a = 2b, and a + 12 != 4b - 1
    # f(x) <= 0 iff x >= 2 => slope < 0 and f(2) = 0
    # f(2) = 2(b - 2a) + a + 12 = -3a + 2b + 12 = 0
    # Sub a = 2b: -4b + 12 = 0 => b = 3, a = 6
    b = Fraction(12, 4)
    a = 2 * b
    m_f = b - 2 * a
    m_g = -a - b
    c_f = a + 12
    c_g = 4 * b - 1

    require(m_f == m_g == -9, f"Parallel slope check failed: {m_f}, {m_g}")
    require(m_f < 0, "Decreasing slope required for f(x)<=0 on [2, inf)")
    require(c_f != c_g, "Lines must not be coincident")
    require(m_f * 2 + c_f == 0, "Zero at x=2 failed")
    require(m_f * 3 + c_f < 0 and m_f * 1 + c_f > 0, "Sign test around x=2 failed")

    g_neg1 = m_g * (-1) + c_g
    require(g_neg1 == 20, f"Expected g(-1)=20, got {g_neg1}")

    res = assert_answer_matches(q, g_neg1)
    assert_solution_grounded(q, ["3", "6", "-9", "11", "20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "parametric_linear_system", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-10")
def verify_mat_03_10(q: dict[str, Any]) -> VerificationRecord:
    # f(x) through (-4, 0) and (0, 2) -> f(x) = x/2 + 2
    # g(x) through (0, 5) and (5, 0) -> g(x) = -x + 5
    def f(x: Fraction) -> Fraction:
        return Fraction(1, 2) * x + 2

    def g(x: Fraction) -> Fraction:
        return -x + 5

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-03-10 svg must be coordinatePlot")
        l_f, l_g = svg["lines"][0], svg["lines"][1]
        require(
            f(Fraction(str(l_f["x1"]))) == Fraction(str(l_f["y1"]))
            and f(Fraction(str(l_f["x2"]))) == Fraction(str(l_f["y2"])),
            "MAT-03-10 f(x) line off equation",
        )
        require(
            g(Fraction(str(l_g["x1"]))) == Fraction(str(l_g["y1"]))
            and g(Fraction(str(l_g["x2"]))) == Fraction(str(l_g["y2"])),
            "MAT-03-10 g(x) line off equation",
        )
        pts = {(p["x"], p["y"]) for p in svg["points"]}
        require(pts == {(-4, 0), (0, 2), (0, 5), (5, 0)}, f"MAT-03-10 intercept points drift: {pts}")

    assert_svg_synced(q, check_svg)

    # Method 1: Brute force integer scan over [-50, 50]
    bf_sols = [x for x in range(-50, 51) if f(Fraction(x)) * g(Fraction(x)) > 0 and abs(f(Fraction(x)) - g(Fraction(x))) <= 6]

    # Method 2: Algebraic interval intersection
    # f(x)*g(x) > 0 => (-4, 5)
    # |3/2 x - 3| <= 6 => [-2, 6]
    # Intersection: [-2, 5) -> integers -2..4
    alg_sols = list(range(-2, 5))
    require(bf_sols == alg_sols, f"Solution set mismatch: {bf_sols} vs {alg_sols}")
    total = sum(bf_sols)
    require(total == 7, f"Expected sum 7, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [Fraction(1, 2), Fraction(3, 2), "-2", "4", "7"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "graph_sign_diff_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-03-11")
def verify_mat_03_11(q: dict[str, Any]) -> VerificationRecord:
    # ||2x - 6| - 5| = m has exactly 3 distinct real roots
    def root_count(m_val: Fraction) -> int:
        if m_val < 0:
            return 0
        u_vals = {5 + m_val, 5 - m_val}
        roots: set[Fraction] = set()
        for u in u_vals:
            if u < 0:
                continue
            if u == 0:
                roots.add(Fraction(3))
            else:
                roots.add(Fraction(6 + u, 2))
                roots.add(Fraction(6 - u, 2))
        return len(roots)

    # Scan candidate m values including 0, fractions, integers
    m_with_3 = [Fraction(n, 2) for n in range(-4, 30) if root_count(Fraction(n, 2)) == 3]
    require(m_with_3 == [Fraction(5)], f"Expected unique m=5 with 3 roots, got {m_with_3}")
    m = m_with_3[0]

    # Now solve |2x - m| + |x + 1| <= 11 for integers
    # Method 1: Brute force integers
    bf_ints = [x for x in range(-100, 101) if abs(2 * x - m) + abs(x + 1) <= 11]

    # Method 2: Exact piecewise bounds
    # x < -1: 4 - 3x <= 11 => x >= -7/3
    # -1 <= x < 5/2: 6 - x <= 11 => x >= -5
    # x >= 5/2: 3x - 4 <= 11 => x <= 5
    lo, hi = Fraction(-7, 3), Fraction(5)
    alg_ints = [x for x in range(-10, 10) if lo <= x <= hi]
    require(bf_ints == alg_ints == [-2, -1, 0, 1, 2, 3, 4, 5], f"Integer mismatch: {bf_ints}")
    total = sum(bf_ints)
    require(total == 12, f"Expected sum 12, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["5", f"-\\frac{{{abs(lo.numerator)}}}{{{lo.denominator}}}", "-2", "12"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "nested_abs_3roots_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-12")
def verify_mat_03_12(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = |x + 2| + |x - 2| + 2|x - 4|
    def f(x: Fraction) -> Fraction:
        return abs(x + 2) + abs(x - 2) + 2 * abs(x - 4)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-03-12 svg must be coordinatePlot")
        pl = svg["polylines"][0]["points"]
        for px, py in pl:
            require(f(Fraction(str(px))) == Fraction(str(py)), f"MAT-03-12 polyline point ({px},{py}) off f(x)")
        shade = [tuple(p) for p in svg["shadedPolygons"][0]["points"]]
        require(shade == [(2, 0), (4, 0), (4, 8), (2, 8)], f"MAT-03-12 forbidden zone drift: {shade}")
        ref_line = svg["lines"][0]
        require(ref_line["y1"] == 22 and ref_line["y2"] == 22, "MAT-03-12 y=22 line drift")

    assert_svg_synced(q, check_svg)

    # Method 1: Exact piecewise solution for f(x) <= 22 outside [2, 4]
    # x < -2: 8 - 4x <= 22 => x >= -7/2
    x1 = Fraction(8 - 22, 4)
    # x > 4: 4x - 8 <= 22 => x <= 15/2
    x2 = Fraction(22 + 8, 4)
    require(f(x1) == 22 and f(x2) == 22, "Boundary check f(x)=22 failed")
    require(f(Fraction(2)) == 8 and f(Fraction(3)) == 8 and f(Fraction(4)) == 8, "Minimum plateau check failed")
    length_exact = (Fraction(2) - x1) + (x2 - Fraction(4))
    require(length_exact == Fraction(9), f"Expected total length 9, got {length_exact}")

    # Method 2: Dense sampling (step 1/4) confirming exact intervals [-7/2, 2) U (4, 15/2]
    step = Fraction(1, 4)
    left_pts = [Fraction(n, 4) for n in range(-40, 8) if f(Fraction(n, 4)) <= 22]
    right_pts = [Fraction(n, 4) for n in range(17, 60) if f(Fraction(n, 4)) <= 22]
    require(min(left_pts) == x1 and max(right_pts) == x2, "Dense sampling endpoints mismatch")
    require((Fraction(2) - min(left_pts)) + (max(right_pts) - Fraction(4)) == Fraction(9), "Dense length mismatch")

    res = assert_answer_matches(q, length_exact)
    assert_solution_grounded(q, [f"-\\frac{{{abs(x1.numerator)}}}{{{x1.denominator}}}", x2, "8", "9"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multi_abs_plateau_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-03-13")
def verify_mat_03_13(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = ax + b, f(2x+1) - 3f(1-x) = -10x - 10 for all x in R
    # (2a + 3a)x + (a + b - 3a - 3b) = 5ax - 2a - 2b = -10x - 10
    a = Fraction(-10, 5)
    b = Fraction(-10 + 2 * a, -2)
    require((a, b) == (-2, 7), f"Expected a=-2, b=7, got {(a, b)}")

    def f(x: Fraction) -> Fraction:
        return a * x + b

    # Verify functional identity across arbitrary test inputs
    for tx in [Fraction(-7), Fraction(-1, 3), Fraction(0), Fraction(5, 2), Fraction(19)]:
        lhs = f(2 * tx + 1) - 3 * f(1 - tx)
        rhs = -10 * tx - 10
        require(lhs == rhs, f"Identity failed at x={tx}: {lhs} != {rhs}")

    # g(x) = |f(x)| - 5 <= 0
    bf_ints = [x for x in range(-100, 101) if abs(f(Fraction(x))) - 5 <= 0]
    alg_ints = list(range(1, 7))
    require(bf_ints == alg_ints, f"g(x)<=0 integer mismatch: {bf_ints}")
    total = sum(bf_ints)
    require(total == 21, f"Expected sum 21, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["-2", "7", "1", "6", "21"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_func_eq_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-14")
def verify_mat_03_14(q: dict[str, Any]) -> VerificationRecord:
    # A(x) = |3x - 7| + |3x + 5| > 2k - 4 for all x in R
    # B(x) = |2x - 1| - |2x + 7| <= 2k + 2 for all x in R
    def A(x: Fraction) -> Fraction:
        return abs(3 * x - 7) + abs(3 * x + 5)

    def B(x: Fraction) -> Fraction:
        return abs(2 * x - 1) - abs(2 * x + 7)

    # Method 1: Exact critical points & asymptotic plateaus
    crit_A = [Fraction(-5, 3), Fraction(7, 3)]
    min_A = min(A(c) for c in crit_A)
    crit_B = [Fraction(-7, 2), Fraction(1, 2)]
    max_B = max(B(c) for c in crit_B)
    require(min_A == 12 and max_B == 8, f"Extrema mismatch: min_A={min_A}, max_B={max_B}")

    # Method 2: Dense rational verification across [-20, 20]
    grid = [Fraction(n, 6) for n in range(-120, 121)]
    require(min(A(x) for x in grid) == min_A, "Grid min_A mismatch")
    require(max(B(x) for x in grid) == max_B, "Grid max_B mismatch")

    # Test integer k values against universal quantifiers
    valid_ks = [
        k for k in range(-20, 30)
        if all(A(x) > 2 * k - 4 for x in grid) and all(B(x) <= 2 * k + 2 for x in grid)
    ]
    # Exact algebraic: 12 > 2k - 4 => k < 8; 8 <= 2k + 2 => k >= 3
    alg_ks = [k for k in range(-20, 30) if 3 <= k < 8]
    require(valid_ks == alg_ks == [3, 4, 5, 6, 7], f"Valid k mismatch: {valid_ks}")
    total = sum(valid_ks)
    require(total == 25, f"Expected sum 25, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["12", "8", "3", "7", "25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "universal_abs_ineq_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-15")
def verify_mat_03_15(q: dict[str, Any]) -> VerificationRecord:
    # f_m(x) = (2m - 5)x - 4m + 13
    def f_m(m: Fraction, x: Fraction) -> Fraction:
        return (2 * m - 5) * x - 4 * m + 13

    # Fixed point P(x0, y0): 2x - 4 = 0 => x0 = 2, y0 = -5(2) + 13 = 3
    x0, y0 = Fraction(2), Fraction(3)
    for test_m in [Fraction(-10), Fraction(0), Fraction(1, 2), Fraction(7)]:
        require(f_m(test_m, x0) == y0, f"Fixed point failed at m={test_m}")

    # Method 1: Algebraic zero constraint & decreasing condition
    # Decreasing: 2m - 5 < 0 => m < 5/2
    # f_m(3) >= 0 => 2m - 2 >= 0 => m >= 1
    # f_m(5) <= 0 => 6m - 12 <= 0 => m <= 2
    m_lo, m_hi = Fraction(1), Fraction(2)
    expr_at_lo = f_m(m_lo, Fraction(-1)) + x0 + y0
    expr_at_hi = f_m(m_hi, Fraction(-1)) + x0 + y0
    max_val = max(expr_at_lo, expr_at_hi)
    min_val = min(expr_at_lo, expr_at_hi)
    require((min_val, max_val) == (11, 17), f"Expected (11, 17), got {(min_val, max_val)}")

    # Method 2: Dense scan of m in (-5, 5) checking direct zero formula x_k = (4m - 13)/(2m - 5)
    valid_exprs = []
    for n in range(-100, 101):
        m = Fraction(n, 20)
        slope = 2 * m - 5
        if slope < 0:
            xk = (4 * m - 13) / slope
            if 3 <= xk <= 5:
                valid_exprs.append(f_m(m, Fraction(-1)) + x0 + y0)
    require(min(valid_exprs) == min_val and max(valid_exprs) == max_val, "Dense m scan mismatch")

    total = max_val + min_val
    require(total == 28, f"Expected 28, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["2", "3", "11", "17", "28"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_family_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-16")
def verify_mat_03_16(q: dict[str, Any]) -> VerificationRecord:
    # f(x) = (a - 3)x + 10 for x < 2; (2a + 2)x + b for x >= 2
    # Bijective (bire bir & image R) iff:
    # 1) (a - 3)*(2a + 2) > 0
    # 2) 2(a - 3) + 10 = 2(2a + 2) + b  =>  b = -2a
    # Also |f(3) - 18| = 8, where f(3) = 3(2a + 2) + b = 4a + 6
    # |4a - 12| = 8 => a in {1, 5}
    candidates = [Fraction(1), Fraction(5)]
    valid_params = []
    for a in candidates:
        b = -2 * a
        f3 = 3 * (2 * a + 2) + b
        require(abs(f3 - 18) == 8, f"Candidate a={a} fails |f(3)-18|=8")
        m1 = a - 3
        m2 = 2 * a + 2
        # Check join condition
        left_lim = 2 * m1 + 10
        right_val = 2 * m2 + b
        require(left_lim == right_val, "Join condition failed")
        if m1 * m2 > 0:
            valid_params.append((a, b))
        else:
            # Verify non-injectivity explicitly with counterexample
            # For a=1, b=-2: f(0)=10 and f(3)=4*3-2=10
            require(a == 1 and (m1 * 0 + 10) == (m2 * 3 + b), "Counterexample check for rejected a=1 failed")

    require(valid_params == [(Fraction(5), Fraction(-10))], f"Expected unique (5, -10), got {valid_params}")
    a, b = valid_params[0]

    def f(x: Fraction) -> Fraction:
        return (a - 3) * x + 10 if x < 2 else (2 * a + 2) * x + b

    # Verify strict monotonicity across sample points
    pts = [Fraction(n, 2) for n in range(-20, 21)]
    vals = [f(x) for x in pts]
    require(all(vals[i] < vals[i + 1] for i in range(len(vals) - 1)), "Strict monotonicity check failed")

    ans = f(Fraction(-1)) + f(Fraction(4))
    require(f(Fraction(-1)) == 8 and f(Fraction(4)) == 38 and ans == 46, f"Expected 46, got {ans}")

    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["5", "-10", "8", "38", "46"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "piecewise_bijective_check", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-17")
def verify_mat_03_17(q: dict[str, Any]) -> VerificationRecord:
    # |2x - 5| + |x + 1| = |3x - 4|  AND  |x - 5| + |x + 4| = 9
    def eq1(x: Fraction) -> bool:
        return abs(2 * x - 5) + abs(x + 1) == abs(3 * x - 4)

    def eq2(x: Fraction) -> bool:
        return abs(x - 5) + abs(x + 4) == 9

    # Method 1: Exact algebraic intervals
    # eq1: (2x - 5)(x + 1) >= 0 -> (-inf, -1] U [5/2, inf)
    # eq2: [-4, 5]
    # Intersection: [-4, -1] U [5/2, 5]
    len1 = Fraction(-1) - Fraction(-4)
    len2 = Fraction(5) - Fraction(5, 2)
    total_len = len1 + len2
    require(total_len == Fraction(11, 2), f"Expected 11/2, got {total_len}")

    # Method 2: Dense rational verification (step 1/4 across [-10, 10])
    grid = [Fraction(n, 4) for n in range(-40, 41)]
    sat = [x for x in grid if eq1(x) and eq2(x)]
    expected_sat = [x for x in grid if (-4 <= x <= -1) or (Fraction(5, 2) <= x <= 5)]
    require(sat == expected_sat, f"Dense solution mismatch: diff={set(sat) ^ set(expected_sat)}")

    res = assert_answer_matches(q, total_len)
    assert_solution_grounded(q, [Fraction(5, 2), "-4", "-1", "3", Fraction(11, 2)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "abs_identity_intersection", res, q["answer"], False, True, True)


@mc_verifier("MAT-03-18")
def verify_mat_03_18(q: dict[str, Any]) -> VerificationRecord:
    # |x - 2| + |y + 1| <= 3 AND y >= 2x - 5, (x, y) in Z^2
    # Method 1: Brute-force 2D lattice scan
    pts = [
        (x, y)
        for x in range(-10, 15)
        for y in range(-10, 15)
        if abs(x - 2) + abs(y + 1) <= 3 and y >= 2 * x - 5
    ]

    # Method 2: Central symmetry around (2, -1)
    all_diamond = [
        (x, y)
        for x in range(-10, 15)
        for y in range(-10, 15)
        if abs(x - 2) + abs(y + 1) <= 3
    ]
    on_line = [(x, y) for (x, y) in all_diamond if y == 2 * x - 5]
    require(len(all_diamond) == 25, f"Expected 25 diamond lattice points, got {len(all_diamond)}")
    require(len(on_line) == 3, f"Expected 3 points on boundary line, got {on_line}")
    sym_count = (len(all_diamond) - len(on_line)) // 2 + len(on_line)

    require(len(pts) == sym_count == 14, f"Lattice count mismatch: bf={len(pts)}, sym={sym_count}")

    res = assert_answer_matches(q, len(pts))
    assert_solution_grounded(q, ["25", "3", "11", "14"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "lattice_diamond_dual", res, q["answer"], False, True, True)


@oe_verifier("MAT-03-OE1")
def verify_mat_03_oe1(oe: dict[str, Any]) -> VerificationRecord:
    # Smart greenhouse piecewise temperature S(t) on [0, 12]
    def S(t: Fraction) -> Fraction:
        if t <= 4:
            return 14 + 2 * t
        if t <= 8:
            return 18 + t
        return 42 - 2 * t

    def P(temp: Fraction) -> Fraction:
        return 15 * abs(temp - 21) + 20

    # Verify SVG matches piecewise knots and ideal line S = 21
    knots = [(0, 14), (4, 22), (8, 26), (12, 18)]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "MAT-03-OE1 svg must be coordinatePlot")
        pl_pts = [tuple(p) for p in svg["polylines"][0]["points"]]
        require(pl_pts == knots, f"MAT-03-OE1 polyline drift: {pl_pts}")
        ideal_ln = svg["lines"][0]
        require(ideal_ln["y1"] == 21 and ideal_ln["y2"] == 21, "MAT-03-OE1 ideal line drift")
        for kx, ky in knots:
            require(S(Fraction(kx)) == Fraction(ky), f"S({kx}) mismatch")

    assert_svg_synced(oe, check_svg)

    # Part a: slopes
    m1 = (S(Fraction(4)) - S(Fraction(0))) / 4
    m2 = (S(Fraction(8)) - S(Fraction(4))) / 4
    m3 = (S(Fraction(12)) - S(Fraction(8))) / 4
    require((m1, m2, m3) == (2, 1, -2), f"Slopes mismatch: {(m1, m2, m3)}")

    # Part b: |S(t) - 21| <= 3 <=> 18 <= S(t) <= 24
    # Exact intervals: [2, 4] U (4, 6] U [9, 12] -> total 4 + 3 = 7 hours
    dur_b_exact = (Fraction(6) - Fraction(2)) + (Fraction(12) - Fraction(9))
    require(dur_b_exact == 7, "Part b exact duration mismatch")
    # Cross-check with 1/4-hour grid
    grid = [Fraction(n, 4) for n in range(0, 49)]
    sat_b = [t for t in grid if abs(S(t) - 21) <= 3]
    exp_b = [t for t in grid if (2 <= t <= 6) or (9 <= t <= 12)]
    require(sat_b == exp_b, "Part b grid check failed")

    # Part c: min power = 20 at t = 7/2 and t = 21/2; max power = 125 at t = 0
    t_min_1 = Fraction(21 - 14, 2)
    t_min_2 = Fraction(42 - 21, 2)
    require(S(t_min_1) == 21 and S(t_min_2) == 21, "Part c zero-deviation times failed")
    require(P(S(t_min_1)) == 20 and P(S(t_min_2)) == 20, "Part c min power failed")
    max_p_knots = max(P(S(Fraction(kx))) for kx, _ in knots)
    max_p_grid = max(P(S(t)) for t in grid)
    require(max_p_knots == max_p_grid == 125 and P(S(Fraction(0))) == 125, f"Part c max power mismatch: {max_p_knots}")
    require(P(S(Fraction(8))) == 95 < 125, "Peak temperature power comparison failed")

    # Part d: P(S(t)) <= 50 <=> |S(t) - 21| <= 2 <=> 19 <= S(t) <= 23
    # Exact: [5/2, 5] U [19/2, 23/2] -> 5/2 + 2 = 9/2 = 4.5 hours
    dur_d_exact = (Fraction(5) - Fraction(5, 2)) + (Fraction(23, 2) - Fraction(19, 2))
    require(dur_d_exact == Fraction(9, 2), f"Part d exact duration mismatch: {dur_d_exact}")
    sat_d = [t for t in grid if P(S(t)) <= 50]
    exp_d = [t for t in grid if (Fraction(5, 2) <= t <= 5) or (Fraction(19, 2) <= t <= Fraction(23, 2))]
    require(sat_d == exp_d, "Part d grid check failed")

    assert_open_ended_valid(
        oe,
        ["+2", "+1", "-2", "7", "20", "3{,}5", "10{,}5", "125", "4{,}5"],
    )
    return VerificationRecord(oe["id"], "OE", "greenhouse_piecewise_dual", "12p/7h/125kW/4.5h", "OE", True, True, True)
