"""Strict independent Python verifiers for Matematik Tema 11
(Analitik İnceleme: Nokta ve Doğrunun Analitiği).

Covers 100% of MC questions (MAT-11-01 .. MAT-11-18) and ODSGM Open-Ended
scenario (MAT-11-OE1) with independent dual-method mathematical solvers,
exact Fraction / radical / Euclidean coordinate cross-checks, parametric
coordinatePlot SVG geometry & label synchronization checks, table
synchronization checks, and solution-grounding assertions.
"""

from __future__ import annotations

import itertools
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


# ---------------------------------------------------------------------------
# Exact Analytic Geometry & Parsing Helpers
# ---------------------------------------------------------------------------

Point = tuple[Fraction, Fraction]


def _dist_sq(p: Point, q: Point) -> Fraction:
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2


def _intersect_lines(
    a1: Fraction,
    b1: Fraction,
    c1: Fraction,
    a2: Fraction,
    b2: Fraction,
    c2: Fraction,
) -> Point:
    """Solve a1*x + b1*y + c1 = 0 and a2*x + b2*y + c2 = 0 exactly."""
    det = a1 * b2 - a2 * b1
    require(det != 0, "Lines are parallel or coincident; cannot intersect")
    x = (b1 * c2 - b2 * c1) / det
    y = (c1 * a2 - c2 * a1) / det
    return (x, y)


def _triangle_area(a: Point, b: Point, c: Point) -> Fraction:
    """Exact shoelace / determinant area of triangle ABC."""
    val = a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])
    return abs(val) / 2


def _line_from_points(p: Point, q: Point) -> tuple[Fraction, Fraction, Fraction]:
    """Return exact (A, B, C) such that Ax + By + C = 0 passes through P and Q."""
    require(p != q, "Distinct points required to determine a line")
    a = p[1] - q[1]
    b = q[0] - p[0]
    c = p[0] * q[1] - q[0] * p[1]
    return (a, b, c)


def _eval_line(line: tuple[Fraction, Fraction, Fraction], p: Point) -> Fraction:
    return line[0] * p[0] + line[1] * p[1] + line[2]


def _signed_radical_sq(raw: str) -> tuple[int, Fraction]:
    """Canonical parser for nonnegative or signed a*sqrt(b) or rational options.

    Returns (sign, exact_square_as_Fraction) so e.g. '10\\sqrt{2}' and '2\\sqrt{50}'
    both map to (+1, Fraction(200)), catching hidden radical equivalences.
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
    if re.fullmatch(r"\d+", s):
        val = int(s)
        return (0 if val == 0 else sign, Fraction(val * val, 1))
    m_frac = re.fullmatch(r"\\frac\{(\d+)\}\{(\d+)\}", s)
    if m_frac:
        f = Fraction(int(m_frac.group(1)), int(m_frac.group(2)))
        return (0 if f == 0 else sign, f * f)
    raise ValueError(f"Unparseable radical/numeric option: {raw!r}")


def _assert_all_radical_options_distinct(q: dict[str, Any]) -> None:
    seen: dict[tuple[int, Fraction], str] = {}
    for k in ("A", "B", "C", "D", "E"):
        val = _signed_radical_sq(q["options"][k])
        require(
            val not in seen,
            f"{q['id']}: equivalent radical options {k} and {seen.get(val)}",
        )
        seen[val] = k


def _check_coord_plot_base(svg: dict[str, Any], qid: str) -> None:
    require(svg.get("type") == "coordinatePlot", f"{qid}: svgSpec must be coordinatePlot")
    require(svg["xMin"] < svg["xMax"] and svg["yMin"] < svg["yMax"], f"{qid}: invalid axis bounds")
    for pt in svg.get("points", []):
        require(
            svg["xMin"] <= pt["x"] <= svg["xMax"] and svg["yMin"] <= pt["y"] <= svg["yMax"],
            f"{qid}: point {pt} out of plot bounds",
        )


def _find_svg_point(svg: dict[str, Any], prefix: str) -> tuple[float, float]:
    for pt in svg.get("points", []):
        if str(pt.get("label", "")).startswith(prefix):
            return (float(pt["x"]), float(pt["y"]))
    raise AssertionError(f"Missing SVG point with label starting with {prefix!r}")


def _pt_close(p: tuple[float, float], target: Point, tol: float = 0.03) -> bool:
    return math.hypot(p[0] - float(target[0]), p[1] - float(target[1])) <= tol


# ---------------------------------------------------------------------------
# Tier 1 Verifiers (MAT-11-01 .. MAT-11-03)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-11-01")
def verify_mat_11_01(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-6), Fraction(10))
    B: Point = (Fraction(2), Fraction(-6))

    # Method 1: Directed vector stepping
    dx, dy = B[0] - A[0], B[1] - A[1]
    C_m1: Point = (A[0] + dx * Fraction(1, 4), A[1] + dy * Fraction(1, 4))
    # 3|AD| = 5|BD|, D not in [AB] -> |AD| > |BD| -> B lies between A and D
    # |AB| = |AD| - |BD| = (5/3 - 1)|BD| = (2/3)|BD| -> |BD| = (3/2)|AB|
    D_m1: Point = (B[0] + dx * Fraction(3, 2), B[1] + dy * Fraction(3, 2))
    M_m1: Point = ((C_m1[0] + D_m1[0]) / 2, (C_m1[1] + D_m1[1]) / 2)
    om_sq_m1 = _dist_sq((Fraction(0), Fraction(0)), M_m1)

    # Method 2: Weighted section formula + algebraic verification of ratio identities
    C_m2: Point = ((3 * A[0] + B[0]) / 4, (3 * A[1] + B[1]) / 4)
    # External division with lambda = -5/3: D = (A + (-5/3)*B)/(1 - 5/3)
    lam = Fraction(-5, 3)
    D_m2: Point = ((A[0] + lam * B[0]) / (1 + lam), (A[1] + lam * B[1]) / (1 + lam))
    require(C_m1 == C_m2 == (Fraction(-4), Fraction(6)), f"C mismatch: {C_m1} vs {C_m2}")
    require(D_m1 == D_m2 == (Fraction(14), Fraction(-30)), f"D mismatch: {D_m1} vs {D_m2}")
    # Verify exact distance ratio equations directly
    require(9 * _dist_sq(A, C_m1) == _dist_sq(C_m1, B), "3|AC| = |CB| failed")
    require(9 * _dist_sq(A, D_m1) == 25 * _dist_sq(B, D_m1), "3|AD| = 5|BD| failed")
    # Verify D is collinear with A, B and outside [AB]
    require(_triangle_area(A, B, D_m1) == 0, "A, B, D not collinear")
    require(D_m1[0] > B[0] > A[0], "D not external on B side")
    require(M_m1 == (Fraction(5), Fraction(-12)), f"Midpoint M mismatch: {M_m1}")
    require(om_sq_m1 == Fraction(169), f"|OM|^2 expected 169, got {om_sq_m1}")

    ans = math.isqrt(om_sq_m1.numerator)
    require(ans == 13 and ans * ans == om_sq_m1, "Exact integer root check failed")
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["(-4, 6)", "(14, -30)", "(5, -12)", 13])
    return VerificationRecord(q["id"], f"B{q['tier']}", "section_dual_method", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-02")
def verify_mat_11_02(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-2), Fraction(1))
    B: Point = (Fraction(6), Fraction(5))

    # Method 1: Midpoint + perpendicular slope
    M: Point = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    m_ab = (B[1] - A[1]) / (B[0] - A[0])
    m_d = -1 / m_ab
    # y - M_y = m_d * (x - M_x) => -m_d*x + y + (m_d*M_x - M_y) = 0
    a1, b1, c1 = -m_d, Fraction(1), m_d * M[0] - M[1]
    x_int = -c1 / a1
    y_int = -c1 / b1
    area_m1 = abs(x_int * y_int) / 2

    # Method 2: Algebraic locus |PA|^2 = |PB|^2
    # 2(x_B - x_A)x + 2(y_B - y_A)y + (x_A^2 + y_A^2 - x_B^2 - y_B^2) = 0
    a2 = 2 * (B[0] - A[0])
    b2 = 2 * (B[1] - A[1])
    c2 = A[0] ** 2 + A[1] ** 2 - B[0] ** 2 - B[1] ** 2
    x_int_2 = -c2 / a2
    y_int_2 = -c2 / b2
    area_m2 = abs(x_int_2 * y_int_2) / 2

    require(M == (Fraction(2), Fraction(3)), f"Midpoint mismatch: {M}")
    require(m_ab == Fraction(1, 2) and m_d == Fraction(-2), "Slope check failed")
    require(x_int == x_int_2 == Fraction(7, 2) and y_int == y_int_2 == Fraction(7), "Intercept mismatch")
    require(area_m1 == area_m2 == Fraction(49, 4), f"Area mismatch: {area_m1} vs {area_m2}")
    # Verify equidistant property at both intercepts
    require(_dist_sq((x_int, Fraction(0)), A) == _dist_sq((x_int, Fraction(0)), B), "x-int not equidistant")
    require(_dist_sq((Fraction(0), y_int), A) == _dist_sq((Fraction(0), y_int), B), "y-int not equidistant")

    res = assert_answer_matches(q, area_m1)
    assert_solution_grounded(q, ["(2, 3)", "-2", "2x + y - 7 = 0", Fraction(7, 2), Fraction(49, 4)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "perp_bisector_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-03")
def verify_mat_11_03(q: dict[str, Any]) -> VerificationRecord:
    # d1: 3x - 4y + 7 = 0, d2: 6x - (k + 2)y + m = 0, parallel, dist = 4, d2 y-int > 0
    # Method 1: Coefficient scaling + distance equation
    k = Fraction(3 * 0 + 8 - 2)  # solve 3/6 = -4/-(k+2)
    require(Fraction(3, 6) == Fraction(-4, -(k + 2)), "Parallel ratio failed")
    norm_d1 = Fraction(5)  # sqrt(3^2 + (-4)^2)
    require(3**2 + (-4) ** 2 == int(norm_d1) ** 2, "Pythagorean norm check failed")

    # |7 - m/2| / 5 = 4 => m/2 = 7 +- 20 => m in {-26, 54}
    m_candidates = [2 * (7 - 20), 2 * (7 + 20)]
    valid_m = []
    for m_val in m_candidates:
        # Check y-intercept of 6x - 8y + m = 0: y = m / 8 > 0
        y_int = Fraction(m_val, 8)
        # Method 2: Distance from a specific point on d1, e.g. P(-1, 1) -> 3(-1)-4(1)+7=0, to d2
        P_on_d1: Point = (Fraction(-1), Fraction(1))
        require(3 * P_on_d1[0] - 4 * P_on_d1[1] + 7 == 0, "Sample point not on d1")
        dist_p_d2 = abs(6 * P_on_d1[0] - 8 * P_on_d1[1] + m_val) / Fraction(10)
        require(dist_p_d2 == Fraction(4), f"Distance check failed for m={m_val}: {dist_p_d2}")
        if y_int > 0:
            valid_m.append(m_val)

    require(valid_m == [54], f"Expected unique valid m=54, got {valid_m}")
    total = int(k) + valid_m[0]
    require(total == 60, f"Expected k+m=60, got {total}")

    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, ["k = 6", "-26", "54", "60"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "parallel_dist_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Tier 2 Verifiers (MAT-11-04 .. MAT-11-10)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-11-04")
def verify_mat_11_04(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-4), Fraction(0))
    P: Point = (Fraction(0), Fraction(3))
    B: Point = (Fraction(6), Fraction(0))
    Q: Point = (Fraction(0), Fraction(8))

    # d1: 3x - 4y + 12 = 0, d2: 4x + 3y - 24 = 0
    d1 = (Fraction(3), Fraction(-4), Fraction(12))
    d2 = (Fraction(4), Fraction(3), Fraction(-24))
    require(_eval_line(d1, A) == 0 and _eval_line(d1, P) == 0, "A, P must lie on d1")
    require(_eval_line(d2, B) == 0 and _eval_line(d2, Q) == 0, "B, Q must lie on d2")
    require(d1[0] * d2[0] + d1[1] * d2[1] == 0, "d1 and d2 must be perpendicular")

    C = _intersect_lines(*d1, *d2)
    require(C == (Fraction(12, 5), Fraction(24, 5)), f"C mismatch: {C}")

    # Method 1: Centroid G coordinates + point-to-line distances
    G: Point = ((P[0] + Q[0] + C[0]) / 3, (P[1] + Q[1] + C[1]) / 3)
    require(G == (Fraction(4, 5), Fraction(79, 15)), f"G mismatch: {G}")
    dist_g_d1 = abs(_eval_line(d1, G)) / Fraction(5)
    dist_g_d2 = abs(_eval_line(d2, G)) / Fraction(5)
    ans_m1 = dist_g_d1 + dist_g_d2

    # Method 2: Geometric centroid theorem (distance from G to side = 1/3 altitude from opposite vertex)
    dist_q_d1 = abs(_eval_line(d1, Q)) / Fraction(5)
    dist_p_d2 = abs(_eval_line(d2, P)) / Fraction(5)
    ans_m2 = dist_q_d1 / 3 + dist_p_d2 / 3
    require(dist_g_d1 == Fraction(4, 3) and dist_g_d2 == Fraction(1), "Individual distances failed")
    require(ans_m1 == ans_m2 == Fraction(7, 3), f"Dual-method mismatch: {ans_m1} vs {ans_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, q["id"])
        require(_pt_close(_find_svg_point(svg, "A("), A), "SVG point A drifted")
        require(_pt_close(_find_svg_point(svg, "P("), P), "SVG point P drifted")
        require(_pt_close(_find_svg_point(svg, "B("), B), "SVG point B drifted")
        require(_pt_close(_find_svg_point(svg, "Q("), Q), "SVG point Q drifted")
        require(_pt_close(_find_svg_point(svg, "C"), C), "SVG point C drifted")
        polys = svg.get("shadedPolygons", [])
        require(len(polys) == 1 and len(polys[0]["points"]) == 3, "SVG must shade ΔPQC")
        poly_pts = [tuple(p) for p in polys[0]["points"]]
        for target in (P, Q, C):
            require(any(_pt_close(pp, target) for pp in poly_pts), f"Shaded polygon missing {target}")
        # Verify both lines match equations d1 and d2
        require(len(svg.get("lines", [])) == 2, "Expected 2 lines in SVG")
        l1, l2 = svg["lines"]
        require(abs(3 * l1["x1"] - 4 * l1["y1"] + 12) < 0.05 and abs(3 * l1["x2"] - 4 * l1["y2"] + 12) < 0.05, "SVG line d1 drifted")
        require(abs(4 * l2["x1"] + 3 * l2["y1"] - 24) < 0.05 and abs(4 * l2["x2"] + 3 * l2["y2"] - 24) < 0.05, "SVG line d2 drifted")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, ans_m1)
    assert_solution_grounded(q, ["3x - 4y + 12 = 0", "4x + 3y - 24 = 0", Fraction(12, 5), Fraction(4, 3), Fraction(7, 3)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "centroid_perp_lines_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-11-05")
def verify_mat_11_05(q: dict[str, Any]) -> VerificationRecord:
    table = q.get("table")
    require(isinstance(table, dict) and len(table.get("rows", [])) == 5, "MAT-11-05 requires 5-row table")
    pts: list[tuple[str, Point]] = []
    for row in table["rows"]:
        pts.append((row[0], (Fraction(row[1]), Fraction(row[2]))))

    # Method 1: Exhaustively test all C(5, 4) = 5 subsets for collinearity
    collinear_4 = []
    for comb in itertools.combinations(range(5), 4):
        p0, p1 = pts[comb[0]][1], pts[comb[1]][1]
        line = _line_from_points(p0, p1)
        if all(_eval_line(line, pts[idx][1]) == 0 for idx in comb[2:]):
            outlier_idx = (set(range(5)) - set(comb)).pop()
            collinear_4.append((comb, outlier_idx, line))

    require(len(collinear_4) == 1, f"Expected unique 4-point collinear subset, got {len(collinear_4)}")
    _, outlier_idx, line = collinear_4[0]
    outlier_lbl, outlier_pt = pts[outlier_idx]
    require(outlier_lbl == "$P_3$" and outlier_pt == (Fraction(12), Fraction(16)), f"Outlier mismatch: {outlier_lbl} {outlier_pt}")

    # Normalize line to 3x - 4y + 8 = 0
    a, b, c = Fraction(3), Fraction(-4), Fraction(8)
    for idx in range(5):
        if idx != outlier_idx:
            require(a * pts[idx][1][0] + b * pts[idx][1][1] + c == 0, "Valid point not on 3x-4y+8=0")

    dist_m1 = abs(a * outlier_pt[0] + b * outlier_pt[1] + c) / Fraction(5)

    # Method 2: Orthogonal projection of P3 onto d and exact Euclidean distance
    # Perp through P3(12, 16): 4x + 3y - (48 + 48) = 0 -> 4x + 3y - 96 = 0
    foot = _intersect_lines(a, b, c, Fraction(4), Fraction(3), Fraction(-96))
    dist_sq_m2 = _dist_sq(outlier_pt, foot)
    require(dist_sq_m2 == dist_m1**2 == Fraction(16), f"Dual-method distance mismatch: {dist_m1}^2 vs {dist_sq_m2}")

    # Verify vertical residual is 5 (distractor check)
    y_on_line = (a * outlier_pt[0] + c) / (-b)
    require(abs(outlier_pt[1] - y_on_line) == Fraction(5), "Vertical residual check failed")

    res = assert_answer_matches(q, int(dist_m1))
    assert_solution_grounded(q, ["3x - 4y + 8 = 0", "P_3(12, 16)", "11", "4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_collinear_outlier", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-06")
def verify_mat_11_06(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-2), Fraction(5))
    B: Point = (Fraction(7), Fraction(9))
    d = (Fraction(1), Fraction(-2), Fraction(2))  # x - 2y + 2 = 0

    # Verify A and B are on the SAME side of d
    fA = _eval_line(d, A)
    fB = _eval_line(d, B)
    require(fA * fB > 0, f"A and B must lie on same side of d: fA={fA}, fB={fB}")

    # Method 1: Perpendicular line through A -> foot H -> reflection A' -> |A'B|
    # Perp to x - 2y + 2 = 0 through (-2, 5): 2x + y - 1 = 0
    perp = (Fraction(2), Fraction(1), Fraction(-1))
    require(_eval_line(perp, A) == 0 and d[0] * perp[0] + d[1] * perp[1] == 0, "Perp line invalid")
    H = _intersect_lines(*d, *perp)
    require(H == (Fraction(0), Fraction(1)), f"Foot H mismatch: {H}")
    A_ref: Point = (2 * H[0] - A[0], 2 * H[1] - A[1])
    require(A_ref == (Fraction(2), Fraction(-3)), f"Reflection A' mismatch: {A_ref}")
    min_dist_sq = _dist_sq(A_ref, B)
    require(min_dist_sq == Fraction(169), f"Expected |A'B|^2 = 169, got {min_dist_sq}")
    min_dist = 13

    # Method 2: Intersect A'B with d to find optimal P*, verify |AP*| + |P*B| == 13 and strictly smaller than neighbors
    line_AB_ref = _line_from_points(A_ref, B)
    P_opt = _intersect_lines(*d, *line_AB_ref)
    require(P_opt == (Fraction(88, 19), Fraction(63, 19)), f"P_opt mismatch: {P_opt}")
    path_opt = math.sqrt(float(_dist_sq(A, P_opt))) + math.sqrt(float(_dist_sq(P_opt, B)))
    require(abs(path_opt - 13.0) < 1e-9, f"Optimal path length mismatch: {path_opt}")
    for dt in (-1.0, -0.1, 0.1, 1.0):
        t = float(P_opt[1]) + dt
        cand = (2 * t - 2, t)
        cand_len = math.hypot(cand[0] - float(A[0]), cand[1] - float(A[1])) + math.hypot(
            cand[0] - float(B[0]), cand[1] - float(B[1])
        )
        require(cand_len > 13.0 + 1e-6, f"Neighbor point shorter than 13: {cand_len}")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, q["id"])
        require(_pt_close(_find_svg_point(svg, "A("), A), "SVG point A drifted")
        require(_pt_close(_find_svg_point(svg, "B("), B), "SVG point B drifted")
        require(_pt_close(_find_svg_point(svg, "P"), P_opt, tol=0.05), "SVG point P drifted from optimal P*")
        require(len(svg.get("lines", [])) == 1, "Expected 1 mirror line d")
        ln = svg["lines"][0]
        require(abs(ln["x1"] - 2 * ln["y1"] + 2) < 0.05 and abs(ln["x2"] - 2 * ln["y2"] + 2) < 0.05, "SVG mirror line d drifted")
        pls = svg.get("polylines", [])
        require(len(pls) == 1 and len(pls[0]["points"]) == 3, "Expected dashed ray polyline A->P->B")

    assert_svg_synced(q, check_svg)
    _assert_all_radical_options_distinct(q)
    res = assert_answer_matches(q, (1, Fraction(169)), extractor=_signed_radical_sq)
    assert_solution_grounded(q, ["H(0, 1)", "(2, -3)", "13"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reflection_opt_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-11-07")
def verify_mat_11_07(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-4), Fraction(-2))
    B: Point = (Fraction(2), Fraction(6))
    C: Point = (Fraction(16), Fraction(13))

    # Method 1: Interior angle bisector theorem -> coordinates of D -> |AD|
    ab_sq = _dist_sq(A, B)
    ac_sq = _dist_sq(A, C)
    require(ab_sq == Fraction(100) and ac_sq == Fraction(625), "Side lengths must be 10 and 25")
    ab, ac = Fraction(10), Fraction(25)
    ratio = ab / ac  # 2/5
    require(ratio == Fraction(2, 5), "Ratio must be 2/5")
    D: Point = ((ac * B[0] + ab * C[0]) / (ab + ac), (ac * B[1] + ab * C[1]) / (ab + ac))
    require(D == (Fraction(6), Fraction(8)), f"D mismatch: {D}")
    ad_sq_m1 = _dist_sq(A, D)

    # Method 2: Classical angle bisector length formula |AD|^2 = |AB|*|AC| - |BD|*|DC|
    bc_sq = _dist_sq(B, C)
    require(bc_sq == Fraction(245), f"|BC|^2 expected 245, got {bc_sq}")
    bd_sq = bc_sq * Fraction(2, 7) ** 2
    dc_sq = bc_sq * Fraction(5, 7) ** 2
    # |BD|*|DC| = bc_sq * (2/7) * (5/7) = 245 * 10 / 49 = 50
    bd_times_dc = bc_sq * Fraction(2, 7) * Fraction(5, 7)
    ad_sq_m2 = ab * ac - bd_times_dc
    require(ad_sq_m1 == ad_sq_m2 == Fraction(200), f"|AD|^2 mismatch: {ad_sq_m1} vs {ad_sq_m2}")
    require(bd_sq == Fraction(20) and dc_sq == Fraction(125), "Segment squares check failed")

    # Method 3: Verify equal angles cos(BAD) == cos(CAD)
    v_ab = (float(B[0] - A[0]), float(B[1] - A[1]))
    v_ac = (float(C[0] - A[0]), float(C[1] - A[1]))
    v_ad = (float(D[0] - A[0]), float(D[1] - A[1]))
    cos_bad = (v_ab[0] * v_ad[0] + v_ab[1] * v_ad[1]) / (math.hypot(*v_ab) * math.hypot(*v_ad))
    cos_cad = (v_ac[0] * v_ad[0] + v_ac[1] * v_ad[1]) / (math.hypot(*v_ac) * math.hypot(*v_ad))
    require(abs(cos_bad - cos_cad) < 1e-12, f"Bisector angle equality failed: {cos_bad} vs {cos_cad}")

    _assert_all_radical_options_distinct(q)
    res = assert_answer_matches(q, (1, ad_sq_m1), extractor=_signed_radical_sq)
    assert_solution_grounded(q, ["10", "25", "(6, 8)", r"10\sqrt{2}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "angle_bisector_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-08")
def verify_mat_11_08(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-2), Fraction(-3))
    B: Point = (Fraction(5), Fraction(-2))
    C: Point = (Fraction(1), Fraction(6))

    # Method 1: Intersect altitudes from A (perp to BC) and B (perp to AC)
    # BC vector = (-4, 8) -> dot with (x - Ax, y - Ay) = 0 => -4(x+2) + 8(y+3) = 0 => x - 2y - 4 = 0
    h_a = (B[0] - C[0], B[1] - C[1], -((B[0] - C[0]) * A[0] + (B[1] - C[1]) * A[1]))
    # AC vector = (3, 9) -> dot with (x - Bx, y - By) = 0 => 3(x-5) + 9(y+2) = 0 => x + 3y + 1 = 0
    h_b = (C[0] - A[0], C[1] - A[1], -((C[0] - A[0]) * B[0] + (C[1] - A[1]) * B[1]))
    H_m1 = _intersect_lines(*h_a, *h_b)

    # Method 2: Intersect altitude from C (perp to AB) with h_a and check all 3 dot products = 0
    h_c = (B[0] - A[0], B[1] - A[1], -((B[0] - A[0]) * C[0] + (B[1] - A[1]) * C[1]))
    H_m2 = _intersect_lines(*h_a, *h_c)
    require(H_m1 == H_m2 == (Fraction(2), Fraction(-1)), f"Orthocenter mismatch: {H_m1} vs {H_m2}")
    require((H_m1[0] - A[0]) * (C[0] - B[0]) + (H_m1[1] - A[1]) * (C[1] - B[1]) == 0, "AH perp BC failed")
    require((H_m1[0] - B[0]) * (C[0] - A[0]) + (H_m1[1] - B[1]) * (C[1] - A[1]) == 0, "BH perp AC failed")
    require((H_m1[0] - C[0]) * (B[0] - A[0]) + (H_m1[1] - C[1]) * (B[1] - A[1]) == 0, "CH perp AB failed")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, q["id"])
        require(_pt_close(_find_svg_point(svg, "A("), A), "SVG point A drifted")
        require(_pt_close(_find_svg_point(svg, "B("), B), "SVG point B drifted")
        require(_pt_close(_find_svg_point(svg, "C("), C), "SVG point C drifted")
        polys = svg.get("shadedPolygons", [])
        require(len(polys) == 1 and len(polys[0]["points"]) == 3, "SVG must show ΔABC polygon")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, H_m1)
    assert_solution_grounded(q, ["x - 2y = 4", "x + 3y = -1", "(2, -1)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "orthocenter_3altitudes", res, q["answer"], True, True, True)


@mc_verifier("MAT-11-09")
def verify_mat_11_09(q: dict[str, Any]) -> VerificationRecord:
    table = q.get("table")
    require(isinstance(table, dict) and len(table.get("rows", [])) == 3, "MAT-11-09 requires 3-row table")
    require("2x - y + 3 = 0" in table["rows"][0][1], "Table d1 drifted")
    require("x + 2y - 11 = 0" in table["rows"][1][1], "Table d2 drifted")
    require("kx + 4y - 23 = 0" in table["rows"][2][1], "Table d3 drifted")

    d1 = (Fraction(2), Fraction(-1), Fraction(3))
    d2 = (Fraction(1), Fraction(2), Fraction(-11))
    K = _intersect_lines(*d1, *d2)
    require(K == (Fraction(1), Fraction(5)), f"Intersection K mismatch: {K}")

    # Method 1: Algebraic cases (d3 || d1, d3 || d2, K in d3)
    k1 = Fraction(2 * 4, -1)  # k/2 = 4/(-1) => k = -8
    k2 = Fraction(1 * 4, 2)  # k/1 = 4/2 => k = 2
    k3 = Fraction(23 - 4 * K[1], K[0])  # k*1 + 4*5 - 23 = 0 => k = 3
    k_set = {k1, k2, k3}
    require(k_set == {Fraction(-8), Fraction(2), Fraction(3)}, f"Unexpected k set: {k_set}")

    # Method 2: Check area of formed triangle for every integer k in [-15, 15]
    non_triangle_ints = []
    for k_int in range(-15, 16):
        d3 = (Fraction(k_int), Fraction(4), Fraction(-23))
        det13 = d1[0] * d3[1] - d3[0] * d1[1]
        det23 = d2[0] * d3[1] - d3[0] * d2[1]
        if det13 == 0 or det23 == 0:
            non_triangle_ints.append(k_int)
        else:
            p13 = _intersect_lines(*d1, *d3)
            p23 = _intersect_lines(*d2, *d3)
            if _triangle_area(K, p13, p23) == 0:
                non_triangle_ints.append(k_int)

    require(set(non_triangle_ints) == {-8, 2, 3}, f"Scan mismatch: {non_triangle_ints}")
    ans = sum(k_set)
    require(ans == Fraction(-3), f"Expected sum -3, got {ans}")

    res = assert_answer_matches(q, int(ans))
    assert_solution_grounded(q, ["K(1, 5)", "-8", "k_2 = 2", "k_3 = 3", "-3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "three_lines_non_triangle", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-10")
def verify_mat_11_10(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(1), Fraction(2))
    B: Point = (Fraction(9), Fraction(6))
    C: Point = (Fraction(6), Fraction(12))

    # |AD| = 3|DB| -> 3/4 along AB; 3|AE| = 2|EC| -> 2/5 along AC
    D: Point = (A[0] + Fraction(3, 4) * (B[0] - A[0]), A[1] + Fraction(3, 4) * (B[1] - A[1]))
    E: Point = (A[0] + Fraction(2, 5) * (C[0] - A[0]), A[1] + Fraction(2, 5) * (C[1] - A[1]))
    require(D == (Fraction(7), Fraction(5)) and E == (Fraction(3), Fraction(6)), f"D, E mismatch: {D}, {E}")

    # Method 1: Area(ABC) - Area(ADE) via coordinates
    area_abc = _triangle_area(A, B, C)
    area_ade = _triangle_area(A, D, E)
    shaded_m1 = area_abc - area_ade

    # Method 2: Area ratio formula (1 - (3/4)*(2/5)) * Area(ABC)
    shaded_m2 = area_abc * (1 - Fraction(3, 4) * Fraction(2, 5))

    # Method 3: Direct shoelace on shaded region D-B-C-E
    poly = [D, B, C, E]
    shoelace = abs(
        sum(poly[i][0] * poly[(i + 1) % 4][1] - poly[(i + 1) % 4][0] * poly[i][1] for i in range(4))
    ) / 2

    require(area_abc == Fraction(30) and area_ade == Fraction(9), "Triangle areas mismatch")
    require(shaded_m1 == shaded_m2 == shoelace == Fraction(21), f"Shaded area mismatch: {shaded_m1}, {shaded_m2}, {shoelace}")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, q["id"])
        for lbl, pt in [("A(", A), ("B(", B), ("C(", C), ("D", D), ("E", E)]:
            require(_pt_close(_find_svg_point(svg, lbl), pt), f"SVG point {lbl} drifted")
        polys = svg.get("shadedPolygons", [])
        require(len(polys) == 1 and len(polys[0]["points"]) == 4, "SVG must shade 4-vertex remaining region")
        svg_poly = [tuple(p) for p in polys[0]["points"]]
        for target in (D, B, C, E):
            require(any(_pt_close(sp, target) for sp in svg_poly), f"Shaded region missing {target}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, int(shaded_m1))
    assert_solution_grounded(q, ["30", "(7, 5)", "(3, 6)", "9", "21"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "coord_area_triple", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# Tier 3 Verifiers (MAT-11-11 .. MAT-11-18)
# ---------------------------------------------------------------------------


@mc_verifier("MAT-11-11")
def verify_mat_11_11(q: dict[str, Any]) -> VerificationRecord:
    # Pencil: (m + 2)x + (3 - 2m)y - 4m - 15 = 0
    # Method 1: Intersect two distinct members (m = 0 and m = 1)
    l_m0 = (Fraction(2), Fraction(3), Fraction(-15))
    l_m1 = (Fraction(3), Fraction(1), Fraction(-19))
    P = _intersect_lines(*l_m0, *l_m1)
    require(P == (Fraction(6), Fraction(1)), f"Fixed point P mismatch: {P}")

    # Verify P lies on pencil for ALL m in [-10, 10]
    for m_val in range(-10, 11):
        val = (m_val + 2) * P[0] + (3 - 2 * m_val) * P[1] - 4 * m_val - 15
        require(val == 0, f"P not on pencil at m={m_val}")

    # Closest point H(a, b) on d: 3x - 4y + 11 = 0
    d = (Fraction(3), Fraction(-4), Fraction(11))
    # Method 1: Intersect perpendicular line through P with d
    perp = (Fraction(4), Fraction(3), -(4 * P[0] + 3 * P[1]))
    H_m1 = _intersect_lines(*d, *perp)

    # Method 2: Direct orthogonal projection vector formula
    t = _eval_line(d, P) / (d[0] ** 2 + d[1] ** 2)
    H_m2: Point = (P[0] - d[0] * t, P[1] - d[1] * t)
    require(H_m1 == H_m2 == (Fraction(3), Fraction(5)), f"Foot H mismatch: {H_m1} vs {H_m2}")
    require(_eval_line(d, H_m1) == 0, "H not on d")

    ans = H_m1[0] + H_m1[1]
    require(ans == Fraction(8), f"Expected a+b=8, got {ans}")
    res = assert_answer_matches(q, int(ans))
    assert_solution_grounded(q, ["P(6, 1)", "4x + 3y = 27", "a = 3", "b = 5", "8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pencil_projection_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-12")
def verify_mat_11_12(q: dict[str, Any]) -> VerificationRecord:
    d1 = (Fraction(3), Fraction(-4), Fraction(1))  # norm = 5
    d2 = (Fraction(5), Fraction(12), Fraction(-17))  # norm = 13
    K = _intersect_lines(*d1, *d2)
    require(K == (Fraction(1), Fraction(1)), f"K mismatch: {K}")

    # Bisectors: 13*(3x - 4y + 1) = +- 5*(5x + 12y - 17)
    b_pos = (
        13 * d1[0] - 5 * d2[0],
        13 * d1[1] - 5 * d2[1],
        13 * d1[2] - 5 * d2[2],
    )  # 14x - 112y + 98 = 0 -> x - 8y + 7 = 0
    b_neg = (
        13 * d1[0] + 5 * d2[0],
        13 * d1[1] + 5 * d2[1],
        13 * d1[2] + 5 * d2[2],
    )  # 64x + 8y - 72 = 0 -> 8x + y - 9 = 0

    # Verify perpendicularity and slopes
    m_pos = -b_pos[0] / b_pos[1]
    m_neg = -b_neg[0] / b_neg[1]
    require(m_pos == Fraction(1, 8) and m_neg == Fraction(-8), "Bisector slopes mismatch")
    require(m_pos * m_neg == -1, "Bisectors must be perpendicular")

    # x-intercepts A and B
    A: Point = (-b_pos[2] / b_pos[0], Fraction(0))
    B: Point = (-b_neg[2] / b_neg[0], Fraction(0))
    require(A == (Fraction(-7), Fraction(0)) and B == (Fraction(9, 8), Fraction(0)), f"A, B mismatch: {A}, {B}")

    # Verify equal distances to d1 and d2 at BOTH A and B!
    for pt in (A, B):
        dist1 = abs(_eval_line(d1, pt)) / Fraction(5)
        dist2 = abs(_eval_line(d2, pt)) / Fraction(13)
        require(dist1 == dist2, f"Point {pt} not equidistant from d1 and d2: {dist1} vs {dist2}")

    # Method 1: Base * height / 2
    area_m1 = abs(B[0] - A[0]) * abs(K[1]) / 2
    # Method 2: Right triangle legs |KA| * |KB| / 2 (since b_pos perp b_neg at K)
    ka_sq = _dist_sq(K, A)
    kb_sq = _dist_sq(K, B)
    area_sq_m2 = ka_sq * kb_sq / 4
    require(area_m1 == Fraction(65, 16), f"Area mismatch: {area_m1}")
    require(area_m1**2 == area_sq_m2, f"Right-triangle area check failed: {area_m1**2} vs {area_sq_m2}")

    res = assert_answer_matches(q, area_m1)
    assert_solution_grounded(q, ["K(1, 1)", "x - 8y + 7 = 0", "8x + y - 9 = 0", "A(-7, 0)", Fraction(9, 8), Fraction(65, 16)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "angle_bisector_lines_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-13")
def verify_mat_11_13(q: dict[str, Any]) -> VerificationRecord:
    # A(0, 6), B(a, 0) with a > 0, m(ABC)=90, |AB|=|BC|, C in Q1, C on 2x - 3y - 10 = 0
    A: Point = (Fraction(0), Fraction(6))

    # Method 1: Solve 2(a + 6) - 3a - 10 = 0 => a = 2
    a = Fraction(2)
    B: Point = (a, Fraction(0))
    # Rotate vector BA = (-a, 6) clockwise by 90 deg -> (6, a)
    C: Point = (B[0] + Fraction(6), B[1] + a)
    require(C == (Fraction(8), Fraction(2)), f"C mismatch: {C}")
    require(C[0] > 0 and C[1] > 0, "C must be in Q1")
    require(2 * C[0] - 3 * C[1] - 10 == 0, "C must lie on d: 2x - 3y - 10 = 0")
    require(_dist_sq(A, B) == _dist_sq(B, C) == Fraction(40), "|AB| = |BC| failed")
    require((A[0] - B[0]) * (C[0] - B[0]) + (A[1] - B[1]) * (C[1] - B[1]) == 0, "AB perp BC failed")

    # Line AC cuts x-axis at D
    line_ac = _line_from_points(A, C)
    D: Point = (-line_ac[2] / line_ac[0], Fraction(0))
    require(D == (Fraction(12), Fraction(0)), f"D mismatch: {D}")

    # Method 1: Direct base |BD| * y_C / 2
    area_m1 = (D[0] - B[0]) * C[1] / 2
    # Method 2: Area(AOD) - Area(AOB) - Area(ABC)
    O: Point = (Fraction(0), Fraction(0))
    area_m2 = _triangle_area(A, O, D) - _triangle_area(A, O, B) - _triangle_area(A, B, C)
    require(area_m1 == area_m2 == Fraction(10), f"Area(BCD) mismatch: {area_m1} vs {area_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, q["id"])
        require(_pt_close(_find_svg_point(svg, "A("), A), "SVG point A drifted")
        require(_pt_close(_find_svg_point(svg, "B"), B), "SVG point B drifted")
        require(_pt_close(_find_svg_point(svg, "C"), C), "SVG point C drifted")
        require(_pt_close(_find_svg_point(svg, "D"), D), "SVG point D drifted")
        polys = svg.get("shadedPolygons", [])
        require(len(polys) == 1 and len(polys[0]["points"]) == 3, "SVG must shade ΔBCD")
        svg_poly = [tuple(p) for p in polys[0]["points"]]
        for target in (B, C, D):
            require(any(_pt_close(sp, target) for sp in svg_poly), f"Shaded ΔBCD missing {target}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, int(area_m1))
    assert_solution_grounded(q, ["a = 2", "B(2, 0)", "C(8, 2)", "D(12, 0)", "10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "congruent_rot_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-11-14")
def verify_mat_11_14(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-1), Fraction(3))
    B: Point = (Fraction(3), Fraction(10))

    # d_k: kx - y - k - 1 = 0, no intersection with closed segment [AB]
    # Method 1: Exact half-plane sign condition f_k(A) * f_k(B) > 0
    # f_k(A) = -2k - 4, f_k(B) = 2k - 11 => (k + 2)(2k - 11) < 0 => -2 < k < 11/2
    ints_m1 = [k for k in range(-30, 31) if (-2 * k - 4) * (2 * k - 11) > 0]

    # Method 2: Exact parametric intersection P(t) = A + t(B - A), t in [0, 1]
    # k(-1 + 4t) - (3 + 7t) - k - 1 = 0 => (4k - 7)t = 2k + 4
    ints_m2 = []
    for k in range(-30, 31):
        denom = 4 * k - 7
        num = 2 * k + 4
        if denom == 0:
            intersects = num == 0
        else:
            t = Fraction(num, denom)
            intersects = Fraction(0) <= t <= Fraction(1)
        if not intersects:
            ints_m2.append(k)

    require(ints_m1 == ints_m2 == [-1, 0, 1, 2, 3, 4, 5], f"Integer k mismatch: {ints_m1} vs {ints_m2}")
    # Verify endpoints k = -2 and k = 11/2 DO intersect [AB]
    require((-2) * A[0] - A[1] - (-2) - 1 == 0, "k=-2 must pass through A")
    require(Fraction(11, 2) * B[0] - B[1] - Fraction(11, 2) - 1 == 0, "k=11/2 must pass through B")

    ans = sum(ints_m1)
    require(ans == 14, f"Expected sum 14, got {ans}")
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["-2(k + 2)", "2k - 11", Fraction(11, 2), "14"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "halfplane_param_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-15")
def verify_mat_11_15(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(1), Fraction(4))
    d = (Fraction(3), Fraction(-4), Fraction(-62))  # 3x - 4y - 62 = 0

    # Method 1: Exact rational foot H + 2:1 centroid division on [AH]
    perp = (Fraction(4), Fraction(3), -(4 * A[0] + 3 * A[1]))  # 4x + 3y - 16 = 0
    H = _intersect_lines(*d, *perp)
    require(H == (Fraction(10), Fraction(-8)), f"Foot H mismatch: {H}")
    G_m1: Point = ((A[0] + 2 * H[0]) / 3, (A[1] + 2 * H[1]) / 3)
    require(G_m1 == (Fraction(7), Fraction(-4)), f"Centroid G mismatch: {G_m1}")

    # Method 2: Explicitly construct irrational vertices B, C on d of equilateral triangle ABC
    h_val = math.sqrt(float(_dist_sq(A, H)))
    require(abs(h_val - 15.0) < 1e-12, f"Altitude h mismatch: {h_val}")
    half_side = h_val / math.sqrt(3.0)  # 5*sqrt(3)
    ux, uy = 4.0 / 5.0, 3.0 / 5.0  # unit direction along 3x - 4y - 62 = 0
    B_f = (float(H[0]) + half_side * ux, float(H[1]) + half_side * uy)
    C_f = (float(H[0]) - half_side * ux, float(H[1]) - half_side * uy)
    A_f = (float(A[0]), float(A[1]))
    # Verify B, C lie on d and all 3 side lengths are equal (10*sqrt(3))
    require(abs(3 * B_f[0] - 4 * B_f[1] - 62) < 1e-9, "B not on d")
    require(abs(3 * C_f[0] - 4 * C_f[1] - 62) < 1e-9, "C not on d")
    side_ab = math.hypot(B_f[0] - A_f[0], B_f[1] - A_f[1])
    side_bc = math.hypot(C_f[0] - B_f[0], C_f[1] - B_f[1])
    side_ca = math.hypot(A_f[0] - C_f[0], A_f[1] - C_f[1])
    require(abs(side_ab - side_bc) < 1e-9 and abs(side_bc - side_ca) < 1e-9, "Not equilateral")
    G_m2 = ((A_f[0] + B_f[0] + C_f[0]) / 3.0, (A_f[1] + B_f[1] + C_f[1]) / 3.0)
    require(math.hypot(G_m2[0] - float(G_m1[0]), G_m2[1] - float(G_m1[1])) < 1e-9, "Dual centroid mismatch")

    ans = G_m1[0] - G_m1[1]
    require(ans == Fraction(11), f"Expected a-b=11, got {ans}")
    res = assert_answer_matches(q, int(ans))
    assert_solution_grounded(q, ["4x + 3y = 16", "H(10, -8)", "(7, -4)", "11"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "equilateral_centroid_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-16")
def verify_mat_11_16(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-1), Fraction(2))
    B: Point = (Fraction(5), Fraction(-6))
    d = (Fraction(3), Fraction(4), Fraction(2))  # 3x + 4y + 2 = 0
    target_area = Fraction(35)

    # Method 1: Exact intersection of parallel loci 4x + 3y - 2 = +- 35 with d
    ab_sq = _dist_sq(A, B)
    require(ab_sq == Fraction(100), "|AB| must be 10")
    line_ab = (Fraction(4), Fraction(3), Fraction(-2))
    require(_eval_line(line_ab, A) == 0 and _eval_line(line_ab, B) == 0, "Line AB invalid")
    h = 2 * target_area / Fraction(10)
    require(h == Fraction(7), f"Height expected 7, got {h}")

    l1 = (Fraction(4), Fraction(3), Fraction(-37))
    l2 = (Fraction(4), Fraction(3), Fraction(33))
    C1 = _intersect_lines(*l1, *d)
    C2 = _intersect_lines(*l2, *d)
    require(C1 == (Fraction(22), Fraction(-17)) and C2 == (Fraction(-18), Fraction(13)), f"C1, C2 mismatch: {C1}, {C2}")
    require(_triangle_area(A, B, C1) == target_area and _triangle_area(A, B, C2) == target_area, "Triangle area check failed")
    dist_sq_m1 = _dist_sq(C1, C2)
    require(dist_sq_m1 == Fraction(2500), f"|C1C2|^2 expected 2500, got {dist_sq_m1}")

    # Method 2: Geometric angle formula |C1C2| = 2h / sin(theta)
    # sin(theta) = |det(n_ab, n_d)| / (|n_ab|*|n_d|) = |4*4 - 3*3| / 25 = 7/25
    sin_theta = Fraction(abs(line_ab[0] * d[1] - line_ab[1] * d[0]), 25)
    dist_m2 = (2 * h) / sin_theta
    require(dist_m2 == Fraction(50) and dist_m2**2 == dist_sq_m1, f"Dual method mismatch: {dist_m2}")

    res = assert_answer_matches(q, int(dist_m2))
    assert_solution_grounded(q, ["4x + 3y - 2 = 0", "h = 7", "C_1(22, -17)", "C_2(-18, 13)", "50"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fixed_area_locus_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-17")
def verify_mat_11_17(q: dict[str, Any]) -> VerificationRecord:
    # d1: (a - 2)x + 3y - 6 = 0
    # d2: 2x + (b + 1)y + 4 = 0
    # Statement I: d1 perp d2 => 2a + 3b = 1
    # Verify neither line is ever degenerate and dot product condition matches 2a + 3b = 1
    s1 = True
    for a_int in range(-10, 11):
        for b_int in range(-10, 11):
            A1, B1 = Fraction(a_int - 2), Fraction(3)
            A2, B2 = Fraction(2), Fraction(b_int + 1)
            require((A1 != 0 or B1 != 0) and (A2 != 0 or B2 != 0), "Degenerate line found")
            is_perp = (A1 * A2 + B1 * B2) == 0
            if is_perp != (2 * a_int + 3 * b_int == 1):
                s1 = False

    # Statement II: ab + a - 2b = 8 => d1 cap d2 = empty?
    # Test explicit counterexample a = -1, b = -3 -> coincident lines!
    a_ce, b_ce = Fraction(-1), Fraction(-3)
    require(a_ce * b_ce + a_ce - 2 * b_ce == 8, "Counterexample must satisfy ab + a - 2b = 8")
    d1_ce = (a_ce - 2, Fraction(3), Fraction(-6))  # (-3, 3, -6)
    d2_ce = (Fraction(2), b_ce + 1, Fraction(4))  # (2, -2, 4)
    # Coincident iff all ratios equal (-3/2)
    is_coincident = (
        d1_ce[0] * d2_ce[1] == d1_ce[1] * d2_ce[0]
        and d1_ce[0] * d2_ce[2] == d1_ce[2] * d2_ce[0]
        and d1_ce[1] * d2_ce[2] == d1_ce[2] * d2_ce[1]
    )
    require(is_coincident, "Counterexample lines must be coincident")
    s2 = not is_coincident  # False!

    # Statement III: a = 2, b = -1 => d1: y = 2, d2: x = -2 -> perpendicular!
    d1_iii = (Fraction(2 - 2), Fraction(3), Fraction(-6))
    d2_iii = (Fraction(2), Fraction(-1 + 1), Fraction(4))
    s3 = (d1_iii[0] * d2_iii[0] + d1_iii[1] * d2_iii[1] == 0)

    require((s1, s2, s3) == (True, False, True), f"Statement truth tuple mismatch: {(s1, s2, s3)}")
    assert_unique_options(q)
    res = assert_answer_matches(q, "I ve III")
    assert_solution_grounded(q, ["2a + 3b = 1", "a = -1", "b = -3", "y = 2", "x = -2", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "parametric_line_cases", res, q["answer"], False, True, True)


@mc_verifier("MAT-11-18")
def verify_mat_11_18(q: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-1), Fraction(1))
    B: Point = (Fraction(11), Fraction(5))
    C: Point = (Fraction(8), Fraction(13))
    P: Point = (Fraction(8), Fraction(4))

    # Verify P lies on [AB]
    require(_triangle_area(A, B, P) == 0, "P must lie on line AB")
    t_ab = (P[0] - A[0]) / (B[0] - A[0])
    require(t_ab == (P[1] - A[1]) / (B[1] - A[1]) == Fraction(3, 4), f"P ratio mismatch: {t_ab}")

    total_area = _triangle_area(A, B, C)
    require(total_area == Fraction(54), f"Expected Area(ABC)=54, got {total_area}")
    half_area = total_area / 2

    # Method 1: Ratio theorem on side [AC] (since Area(PAC) = 3/4 * 54 > 27)
    require(_triangle_area(P, A, C) > half_area and _triangle_area(P, B, C) < half_area, "Bisecting line must cut [AC]")
    t_ac = Fraction(1, 2) / t_ab  # (1/2) / (3/4) = 2/3
    Q_m1: Point = (A[0] + t_ac * (C[0] - A[0]), A[1] + t_ac * (C[1] - A[1]))
    require(Q_m1 == (Fraction(5), Fraction(9)), f"Q mismatch: {Q_m1}")
    m_d_m1 = (Q_m1[1] - P[1]) / (Q_m1[0] - P[0])

    # Method 2: Directly solve Area(A, P, Q(s)) = 27 for Q(s) = A + s*(C - A) with s in [0, 1]
    # Area(A, P, Q(s)) = s * Area(A, P, C)
    s_sol = half_area / _triangle_area(A, P, C)
    require(Fraction(0) < s_sol < Fraction(1), "Q must lie strictly on [AC]")
    Q_m2: Point = (A[0] + s_sol * (C[0] - A[0]), A[1] + s_sol * (C[1] - A[1]))
    require(Q_m1 == Q_m2, "Dual Q mismatch")
    require(_triangle_area(A, P, Q_m2) == half_area, "Area(APQ) != 27")
    # Also verify remaining region PB-C-Q has area 27
    poly_rem = [P, B, C, Q_m2]
    rem_area = abs(
        sum(poly_rem[i][0] * poly_rem[(i + 1) % 4][1] - poly_rem[(i + 1) % 4][0] * poly_rem[i][1] for i in range(4))
    ) / 2
    require(rem_area == half_area == Fraction(27), f"Remaining area mismatch: {rem_area}")

    m_d_m2 = (Q_m2[1] - P[1]) / (Q_m2[0] - P[0])
    require(m_d_m1 == m_d_m2 == Fraction(-5, 3), f"Slope mismatch: {m_d_m1} vs {m_d_m2}")

    res = assert_answer_matches(q, m_d_m1)
    assert_solution_grounded(q, [Fraction(3, 4), Fraction(2, 3), "(5, 9)", "54", "27", r"-\frac{5}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "area_bisector_line_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Open-Ended Scenario Verifier (MAT-11-OE1)
# ---------------------------------------------------------------------------


@oe_verifier("MAT-11-OE1")
def verify_mat_11_oe1(oe: dict[str, Any]) -> VerificationRecord:
    A: Point = (Fraction(-2), Fraction(1))
    B: Point = (Fraction(10), Fraction(10))
    C: Point = (Fraction(-1), Fraction(8))

    # Part (a): d1 through A and B, P dividing [AB] in ratio 1:2
    m_ab = (B[1] - A[1]) / (B[0] - A[0])
    require(m_ab == Fraction(3, 4), f"m_AB expected 3/4, got {m_ab}")
    d1 = (Fraction(3), Fraction(-4), Fraction(10))
    require(_eval_line(d1, A) == 0 and _eval_line(d1, B) == 0, "A, B not on d1")
    P: Point = ((2 * A[0] + B[0]) / 3, (2 * A[1] + B[1]) / 3)
    require(P == (Fraction(2), Fraction(4)), f"P mismatch: {P}")
    require(4 * _dist_sq(A, P) == _dist_sq(P, B), "|AP|:|PB| = 1:2 failed")

    # Part (b): d2 perp d1 through C -> 4x + 3y - 20 = 0, d1 cap d2 = P, dist(C, d1) = 5
    d2 = (Fraction(4), Fraction(3), Fraction(-20))
    require(d1[0] * d2[0] + d1[1] * d2[1] == 0, "d2 not perp d1")
    require(_eval_line(d2, C) == 0, "C not on d2")
    foot = _intersect_lines(*d1, *d2)
    require(foot == P, f"Foot {foot} != P {P}")
    dist_c_d1_m1 = abs(_eval_line(d1, C)) / Fraction(5)
    dist_cp_sq = _dist_sq(C, P)
    require(dist_c_d1_m1 == Fraction(5) and dist_cp_sq == Fraction(25), "d(C, d1) dual check failed")

    # Part (c): Centroid G and dual-method Area(ABC)
    G: Point = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3)
    require(G == (Fraction(7, 3), Fraction(19, 3)), f"G mismatch: {G}")
    ab_len_sq = _dist_sq(A, B)
    require(ab_len_sq == Fraction(225), "|AB| must be 15")
    area_m1 = Fraction(15) * dist_c_d1_m1 / 2
    area_m2 = _triangle_area(A, B, C)
    require(area_m1 == area_m2 == Fraction(75, 2), f"Area mismatch: {area_m1} vs {area_m2}")

    # Part (d): Parallel line d3 at distance 3 km on same side as C -> 3x - 4y + 25 = 0
    # f1(C) = -25 < 0; between f1=0 and f1=-25 at distance 3 -> f1 = -15 -> 3x - 4y + 25 = 0
    c_candidates = [Fraction(10 + 15), Fraction(10 - 15)]
    valid_d3 = []
    for c_val in c_candidates:
        cand = (Fraction(3), Fraction(-4), c_val)
        # Same side of d1 as C and closer to C than d1 is (distance(C, d3) = 5 - 3 = 2)
        if abs(_eval_line(cand, C)) / Fraction(5) == Fraction(2):
            valid_d3.append(cand)
    require(len(valid_d3) == 1 and valid_d3[0] == (Fraction(3), Fraction(-4), Fraction(25)), f"d3 mismatch: {valid_d3}")
    d3 = valid_d3[0]

    dist_g_d1 = abs(_eval_line(d1, G)) / Fraction(5)
    dist_g_d3 = abs(_eval_line(d3, G)) / Fraction(5)
    require(dist_g_d1 == Fraction(5, 3) and dist_g_d3 == Fraction(4, 3), f"G distances mismatch: {dist_g_d1}, {dist_g_d3}")
    require(dist_g_d1 + dist_g_d3 == Fraction(3), "G must lie strictly inside strip between d1 and d3")
    require(_eval_line(d1, G) < 0 and _eval_line(d3, G) > 0, "Half-plane strip containment check failed")

    def check_svg(svg: dict[str, Any]) -> None:
        _check_coord_plot_base(svg, oe["id"])
        require(_pt_close(_find_svg_point(svg, "A("), A), "OE SVG point A drifted")
        require(_pt_close(_find_svg_point(svg, "B("), B), "OE SVG point B drifted")
        require(_pt_close(_find_svg_point(svg, "C("), C), "OE SVG point C drifted")
        require(_pt_close(_find_svg_point(svg, "P"), P), "OE SVG point P drifted")
        polys = svg.get("shadedPolygons", [])
        require(len(polys) == 1 and len(polys[0]["points"]) == 3, "OE SVG must shade ΔABC")
        ln_d1 = svg["lines"][0]
        require(abs(3 * ln_d1["x1"] - 4 * ln_d1["y1"] + 10) < 0.05 and abs(3 * ln_d1["x2"] - 4 * ln_d1["y2"] + 10) < 0.05, "OE SVG line d1 drifted")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(
        oe,
        [
            "3x - 4y + 10 = 0",
            "(2, 4)",
            "4x + 3y - 20 = 0",
            "5",
            r"\frac{7}{3}",
            r"\frac{19}{3}",
            r"\frac{75}{2}",
            "3x - 4y + 25 = 0",
            r"\frac{4}{3}",
            r"\frac{5}{3}",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "uav_corridor_4part_dual", "12p/4parts OK", "OE", True, True, True)
