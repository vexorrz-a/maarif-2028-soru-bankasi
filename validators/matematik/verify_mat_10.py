"""Strict independent Python verifiers for Matematik Tema 10 (Geometrik Şekiller II).

Covers 100% of MC questions (MAT-10-01 .. MAT-10-18) and ODSGM Open-Ended
scenario (MAT-10-OE1) with independent dual-method mathematical solvers,
exact Fraction / quadratic-surd canonical equivalence checking, Euclidean
coordinate realizations, parametric triangleGeom SVG synchronization checks,
table checks, and solution-grounding assertions.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any

from engine import (
    VerificationError,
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
# Exact canonical algebraic & geometry helpers
# ---------------------------------------------------------------------------

def _square_free_decompose(n: int) -> tuple[int, int]:
    """Return (s, sf) with n = s^2 * sf and sf square-free."""
    require(n > 0, f"Expected positive radicand, got {n}")
    s = 1
    sf = n
    d = 2
    while d * d <= sf:
        while sf % (d * d) == 0:
            s *= d
            sf //= d * d
        d += 1
    return s, sf


def _parse_surd_expr(raw: str) -> tuple[Fraction, int]:
    """Parse exact rational / single-radical LaTeX expressions into canonical (Fraction, square_free_radicand).

    Examples:
      '$21$' -> (Fraction(21, 1), 1)
      '$120\\sqrt{3}$' -> (Fraction(120, 1), 3)
      '$\\frac{14\\sqrt{3}}{3}$' -> (Fraction(14, 3), 3)
      '$\\frac{21\\sqrt{3}}{2}$' -> (Fraction(21, 2), 3)
      '$\\frac{14}{\\sqrt{3}}$' -> (Fraction(14, 3), 3)
    """
    s = strip_math_delimiters(raw).replace(" ", "")

    # Plain integer
    if re.fullmatch(r"[+-]?\d+", s):
        return (Fraction(int(s), 1), 1)

    # Plain fraction \frac{a}{b}
    m = re.fullmatch(r"([+-]?)\\frac\{([+-]?\d+)\}\{([+-]?\d+)\}", s)
    if m:
        sign, num, den = m.groups()
        val = Fraction(int(num), int(den))
        return (-val if sign == "-" else val, 1)

    # a\sqrt{k} or \sqrt{k}
    m = re.fullmatch(r"([+-]?\d*)\\sqrt\{(\d+)\}", s)
    if m:
        c_str, rad_str = m.groups()
        coeff = -1 if c_str == "-" else (1 if c_str in ("", "+") else int(c_str))
        sq, sf = _square_free_decompose(int(rad_str))
        return (Fraction(coeff * sq, 1), sf)

    # \frac{a\sqrt{k}}{b}
    m = re.fullmatch(r"([+-]?)\\frac\{([+-]?\d*)\\sqrt\{(\d+)\}\}\{([+-]?\d+)\}", s)
    if m:
        sign, c_str, rad_str, den_str = m.groups()
        coeff = -1 if c_str == "-" else (1 if c_str in ("", "+") else int(c_str))
        sq, sf = _square_free_decompose(int(rad_str))
        val = Fraction(coeff * sq, int(den_str))
        return (-val if sign == "-" else val, sf)

    # \frac{a}{b\sqrt{k}}
    m = re.fullmatch(r"([+-]?)\\frac\{([+-]?\d+)\}\{([+-]?\d*)\\sqrt\{(\d+)\}\}", s)
    if m:
        sign, num_str, d_str, rad_str = m.groups()
        d_coeff = -1 if d_str == "-" else (1 if d_str in ("", "+") else int(d_str))
        sq, sf = _square_free_decompose(int(rad_str))
        # num / (d_coeff * sq * sqrt(sf)) = (num / (d_coeff * sq * sf)) * sqrt(sf)
        val = Fraction(int(num_str), d_coeff * sq * sf)
        return (-val if sign == "-" else val, sf)

    raise VerificationError(f"Unsupported radical option syntax: {raw!r}")


def _check_hygiene_lengths(q: dict[str, Any]) -> None:
    require(len(q.get("solution", "").strip()) >= 140, f"{q['id']}: solution shorter than 140 chars")
    require(len(q.get("trapNote", "").strip()) >= 25, f"{q['id']}: trapNote shorter than 25 chars")


def _vmap(svg: dict[str, Any]) -> dict[str, tuple[float, float]]:
    require(svg.get("type") == "triangleGeom", f"Expected triangleGeom SVG, got {svg.get('type')!r}")
    w = float(svg.get("width", 0))
    h = float(svg.get("height", 0))
    require(w > 100 and h > 80, f"Invalid SVG dimensions: {w}x{h}")
    verts = svg.get("vertices", [])
    require(len(verts) >= 3, "triangleGeom must contain at least 3 vertices")
    out: dict[str, tuple[float, float]] = {}
    for v in verts:
        x, y = float(v["x"]), float(v["y"])
        require(0 <= x <= w and 0 <= y <= h, f"Vertex {v['id']} out of bounds ({x}, {y}) in {w}x{h}")
        out[v["id"]] = (x, y)
    return out


def _dist(p: tuple[float, float], q: tuple[float, float]) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


def _angle_deg(a: tuple[float, float], v: tuple[float, float], b: tuple[float, float]) -> float:
    u = (a[0] - v[0], a[1] - v[1])
    w = (b[0] - v[0], b[1] - v[1])
    du = math.hypot(*u)
    dw = math.hypot(*w)
    require(du > 1e-6 and dw > 1e-6, "Degenerate angle vectors in SVG")
    cos_t = max(-1.0, min(1.0, (u[0] * w[0] + u[1] * w[1]) / (du * dw)))
    return math.degrees(math.acos(cos_t))


def _collinear(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], tol: float = 0.025) -> bool:
    ab = (b[0] - a[0], b[1] - a[1])
    ac = (c[0] - a[0], c[1] - a[1])
    denom = math.hypot(*ab) * math.hypot(*ac)
    if denom < 1e-6:
        return False
    return abs(ab[0] * ac[1] - ab[1] * ac[0]) / denom < tol


def _parallel(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
    tol: float = 0.025,
) -> bool:
    u = (p2[0] - p1[0], p2[1] - p1[1])
    v = (q2[0] - q1[0], q2[1] - q1[1])
    denom = math.hypot(*u) * math.hypot(*v)
    if denom < 1e-6:
        return False
    return abs(u[0] * v[1] - u[1] * v[0]) / denom < tol


def _point_line_dist(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    ab_len = _dist(a, b)
    require(ab_len > 1e-6, "Degenerate line segment")
    return abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / ab_len


def _seg_labels(svg: dict[str, Any]) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for s in svg.get("segments", []):
        if s.get("label"):
            out[(s["from"], s["to"])] = str(s["label"])
    return out


# ---------------------------------------------------------------------------
# Tier 1 Verifiers (MAT-10-01 .. MAT-10-03)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-10-01")
def verify_mat_10_01(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Method 1: Algebraic identity
    tan_plus_cot = Fraction(25, 12)
    sin_cos = Fraction(1, 1) / tan_plus_cot  # 12/25
    sum_sq = Fraction(1, 1) + 2 * sin_cos  # 49/25
    num_sq = math.isqrt(sum_sq.numerator)
    den_sq = math.isqrt(sum_sq.denominator)
    require(num_sq * num_sq == sum_sq.numerator and den_sq * den_sq == sum_sq.denominator, "Non-square sum")
    sin_plus_cos = Fraction(num_sq, den_sq)  # 7/5
    m1 = sin_plus_cos * (Fraction(1, 1) - sin_cos)  # 91/125

    # Method 2: Explicit acute angle realization (3-4-5 right triangle)
    sin_a, cos_a = Fraction(3, 5), Fraction(4, 5)
    require(sin_a**2 + cos_a**2 == 1, "Pythagorean identity failed")
    require(sin_a / cos_a + cos_a / sin_a == tan_plus_cot, "tan+cot premise mismatch")
    m2 = sin_a**3 + cos_a**3
    require(m1 == m2 == Fraction(91, 125), f"Dual-method mismatch: {m1} vs {m2}")

    res = assert_answer_matches(q, m1)
    assert_solution_grounded(q, [Fraction(12, 25), Fraction(7, 5), Fraction(13, 25), Fraction(91, 125)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "trig_identity_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-02")
def verify_mat_10_02(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, b, a = Fraction(14), Fraction(21), Fraction(25)
    # Method 1: Interior angle bisector theorem + length formula
    bd = a * c / (b + c)
    dc = a * b / (b + c)
    require(bd == 10 and dc == 15, f"Unexpected bisector split: {bd}, {dc}")
    ad2_m1 = b * c - bd * dc
    ad_m1 = math.isqrt(int(ad2_m1))
    require(ad_m1 * ad_m1 == ad2_m1, "AD^2 not perfect square")

    # Method 2: Law of Cosines in ABC -> cos B -> Law of Cosines in ABD + verify bisector angles equal
    cos_b = (c**2 + a**2 - b**2) / (2 * c * a)  # 19/35
    ad2_m2 = c**2 + bd**2 - 2 * c * bd * cos_b
    require(ad2_m2 == ad2_m1 == 144, f"Dual-method mismatch: {ad2_m2} vs {ad2_m1}")
    cos_bad = (c**2 + ad2_m2 - bd**2) / (2 * c * ad_m1)
    cos_cad = (b**2 + ad2_m2 - dc**2) / (2 * b * ad_m1)
    require(cos_bad == cos_cad == Fraction(5, 7), f"Bisector angle mismatch: {cos_bad} vs {cos_cad}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D"):
            require(vid in vm, f"MAT-10-02 SVG missing vertex {vid}")
        require(_collinear(vm["B"], vm["D"], vm["C"]), "B-D-C not collinear in SVG")
        scale = _dist(vm["B"], vm["C"]) / 25.0
        for (u, v), true_len in [(("A", "B"), 14.0), (("A", "C"), 21.0), (("B", "D"), 10.0), (("D", "C"), 15.0), (("A", "D"), 12.0)]:
            got = _dist(vm[u], vm[v]) / scale
            require(abs(got - true_len) / true_len < 0.02, f"SVG |{u}{v}|={got:.2f} != {true_len}")
        ang1 = _angle_deg(vm["B"], vm["A"], vm["D"])
        ang2 = _angle_deg(vm["D"], vm["A"], vm["C"])
        require(abs(ang1 - ang2) < 1.0, f"SVG bisector angles unequal: {ang1:.2f} vs {ang2:.2f}")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "14 cm" and lbls.get(("A", "C")) == "21 cm" and lbls.get(("B", "C")) == "25 cm", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, ad_m1)
    assert_solution_grounded(q, [10, 15, 294, 150, 144, 12, Fraction(19, 35)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "angle_bisector_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-03")
def verify_mat_10_03(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, a, b = Fraction(13), Fraction(14), Fraction(15)
    # Method 1: Law of Cosines -> sin A -> Law of Sines (2R = a / sin A)
    cos_a = (b**2 + c**2 - a**2) / (2 * b * c)  # 33/65
    sin_a_sq = 1 - cos_a**2
    sn, sd = math.isqrt(sin_a_sq.numerator), math.isqrt(sin_a_sq.denominator)
    require(sn * sn == sin_a_sq.numerator and sd * sd == sin_a_sq.denominator, "Non-rational sin A")
    sin_a = Fraction(sn, sd)  # 56/65
    r_m1 = a / (2 * sin_a)  # 65/8

    # Method 2: Heron area + R = abc / (4A)
    u = (a + b + c) / 2
    area_sq = u * (u - a) * (u - b) * (u - c)
    area = Fraction(math.isqrt(int(area_sq)), 1)
    require(area * area == area_sq and area == 84, f"Heron area mismatch: {area}")
    r_m2 = (a * b * c) / (4 * area)
    require(r_m1 == r_m2 == Fraction(65, 8), f"Dual-method R mismatch: {r_m1} vs {r_m2}")

    res = assert_answer_matches(q, r_m1)
    assert_solution_grounded(q, [Fraction(33, 65), Fraction(56, 65), Fraction(65, 4), Fraction(65, 8), 84])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cos_sin_circumradius_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Tier 2 Verifiers (MAT-10-04 .. MAT-10-10)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-10-04")
def verify_mat_10_04(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Verify table synchronization
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-10-04 table missing or wrong row count")
    rows = tbl["rows"]
    require("10" in rows[0][1] and "12" in rows[0][2] and r"\frac{3}{5}" in rows[0][3], f"Row K drifted: {rows[0]}")
    require("15" in rows[1][1] and "14" in rows[1][2] and r"\frac{4}{3}" in rows[1][3], f"Row L drifted: {rows[1]}")
    require("13" in rows[2][1] and "11" in rows[2][2] and r"-\frac{5}{13}" in rows[2][3], f"Row M drifted: {rows[2]}")

    # Frame K: b=10, c=12, cos=3/5 (acute) -> sin=4/5
    cos_k, sin_k = Fraction(3, 5), Fraction(4, 5)
    ak2 = Fraction(10**2 + 12**2) - 2 * 10 * 12 * cos_k
    ak = math.isqrt(int(ak2))
    require(ak * ak == ak2 == 100, "Frame K side error")
    area_k = Fraction(1, 2) * 10 * 12 * sin_k

    # Frame L: b=15, c=14, tan=4/3 (acute) -> sin=4/5, cos=3/5
    cos_l, sin_l = Fraction(3, 5), Fraction(4, 5)
    al2 = Fraction(15**2 + 14**2) - 2 * 15 * 14 * cos_l
    al = math.isqrt(int(al2))
    require(al * al == al2 == 169, "Frame L side error")
    area_l = Fraction(1, 2) * 15 * 14 * sin_l

    # Frame M: b=13, c=11, cos=-5/13 (obtuse) -> sin=12/13
    cos_m, sin_m = Fraction(-5, 13), Fraction(12, 13)
    am2 = Fraction(13**2 + 11**2) - 2 * 13 * 11 * cos_m
    am = math.isqrt(int(am2))
    require(am * am == am2 == 400, "Frame M side error")
    area_m = Fraction(1, 2) * 13 * 11 * sin_m

    # Method 2: Verify all three areas independently via Heron's formula
    for sides, expected_area in [((10, 12, ak), area_k), ((15, 14, al), area_l), ((13, 11, am), area_m)]:
        u = Fraction(sum(sides), 2)
        h_sq = u * (u - sides[0]) * (u - sides[1]) * (u - sides[2])
        require(h_sq == expected_area**2, f"Heron mismatch for {sides}: {h_sq} vs {expected_area**2}")

    total_len = ak + al + am  # 43
    total_area = area_k + area_l + area_m  # 198
    cost = total_len * 200 + total_area * 50
    require(total_len == 43 and total_area == 198 and cost == 18500, f"Totals mismatch: {total_len}, {total_area}, {cost}")

    res = assert_answer_matches(q, cost)
    assert_solution_grounded(q, [10, 13, 20, 48, 84, 66, 43, 198, 8600, 9900, 18500])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_cos_heron_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-05")
def verify_mat_10_05(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Method 1: Trigonometric cotangent difference
    cos_a, sin_a = Fraction(3, 5), Fraction(4, 5)
    sin_b, cos_b = Fraction(5, 13), Fraction(12, 13)
    require(cos_a**2 + sin_a**2 == 1 and sin_b**2 + cos_b**2 == 1, "Trig identity failed")
    cot_a = cos_a / sin_a  # 3/4
    cot_b = cos_b / sin_b  # 12/5
    bc = Fraction(66)
    h = bc / (cot_b - cot_a)  # 40
    ab = h / sin_a  # 50
    ac = h / sin_b  # 104
    total_m1 = ab + ac  # 154

    # Method 2: Coordinate check
    db = h * cot_a  # 30
    dc = h * cot_b  # 96
    require(dc - db == 66, "BC coordinate mismatch")
    require(db**2 + h**2 == ab**2 and dc**2 + h**2 == ac**2, "Pythagoras check failed")
    require(h == 40 and ab == 50 and ac == 104 and total_m1 == 154, "Values mismatch")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "D", "B", "C"):
            require(vid in vm, f"MAT-10-05 SVG missing vertex {vid}")
        require(_collinear(vm["D"], vm["B"], vm["C"]), "D-B-C not collinear")
        ang_d = _angle_deg(vm["A"], vm["D"], vm["C"])
        require(abs(ang_d - 90.0) < 1.0, f"SVG angle D={ang_d:.2f} != 90")
        scale = _dist(vm["B"], vm["C"]) / 66.0
        for (u, v), true_len in [(("A", "D"), 40.0), (("D", "B"), 30.0), (("D", "C"), 96.0), (("A", "B"), 50.0), (("A", "C"), 104.0)]:
            got = _dist(vm[u], vm[v]) / scale
            require(abs(got - true_len) / true_len < 0.02, f"SVG |{u}{v}|={got:.2f} != {true_len}")
        lbls = _seg_labels(svg)
        require(lbls.get(("B", "C")) == "66 m" and lbls.get(("A", "D")) == "h", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, total_m1)
    assert_solution_grounded(q, [Fraction(3, 4), Fraction(12, 5), Fraction(33, 20), 40, 50, 104, 154])
    return VerificationRecord(q["id"], f"B{q['tier']}", "right_trig_elevation_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-06")
def verify_mat_10_06(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    ha, hb, hc = Fraction(24), Fraction(24), Fraction(15)
    # Method 1: Side ratios from a*ha = b*hb = c*hc => a:b:c = 5:5:8
    # Let a = b = 5k, c = 8k -> half-base = 4k -> hc = sqrt(25k^2 - 16k^2) = 3k = 15 => k = 5
    k = hc / 3
    a, b, c = 5 * k, 5 * k, 8 * k
    area_m1 = c * hc / 2  # 300

    # Method 2: General Heron-in-terms-of-altitudes formula:
    # 1/(4A) = sqrt(s_h * (s_h - 1/ha) * (s_h - 1/hb) * (s_h - 1/hc)) where s_h = (1/ha+1/hb+1/hc)/2
    ra, rb, rc = Fraction(1) / ha, Fraction(1) / hb, Fraction(1) / hc
    sh = (ra + rb + rc) / 2
    inv_16a2 = sh * (sh - ra) * (sh - rb) * (sh - rc)
    a2_m2 = Fraction(1, 16) / inv_16a2
    require(a2_m2 == area_m1**2 == 90000, f"Altitude-Heron dual check failed: {a2_m2}")
    require(2 * area_m1 / a == ha and 2 * area_m1 / b == hb and 2 * area_m1 / c == hc, "Altitude verification failed")

    res = assert_answer_matches(q, area_m1)
    assert_solution_grounded(q, [24, 15, 25, 40, 300])
    return VerificationRecord(q["id"], f"B{q['tier']}", "altitude_area_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-07")
def verify_mat_10_07(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, b, a = Fraction(20), Fraction(15), Fraction(7)
    # Method 1: Interior & exterior bisectors + Heron + shared-height area ratio
    bd = a * c / (b + c)  # 4
    dc = a * b / (b + c)  # 3
    ce = a * b / (c - b)  # 21
    be = a + ce  # 28
    de = dc + ce  # 24
    u = (a + b + c) / 2  # 21
    area_abc = Fraction(math.isqrt(int(u * (u - a) * (u - b) * (u - c))), 1)
    require(area_abc == 42, f"Area ABC error: {area_abc}")
    area_ade_m1 = area_abc * de / a  # 144

    # Method 2: Direct bisector lengths + perpendicularity (DAE = 90 deg)
    ad2 = b * c - bd * dc  # 288
    ae2 = be * ce - b * c  # 288
    require(ad2 + ae2 == de**2, "DAE right-triangle Pythagoras failed")
    area_ade_m2 = Fraction(math.isqrt(int(ad2 * ae2)), 2)  # sqrt(288*288)/2 = 144
    require(area_ade_m1 == area_ade_m2 == 144, f"Dual-method mismatch: {area_ade_m1} vs {area_ade_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "D", "C", "E"):
            require(vid in vm, f"MAT-10-07 SVG missing vertex {vid}")
        require(_collinear(vm["B"], vm["D"], vm["C"]) and _collinear(vm["B"], vm["C"], vm["E"]), "B-D-C-E not collinear")
        scale = _dist(vm["B"], vm["C"]) / 7.0
        for (u_v, v_v), true_len in [
            (("A", "B"), 20.0),
            (("A", "C"), 15.0),
            (("B", "D"), 4.0),
            (("D", "C"), 3.0),
            (("C", "E"), 21.0),
            (("D", "E"), 24.0),
        ]:
            got = _dist(vm[u_v], vm[v_v]) / scale
            require(abs(got - true_len) / true_len < 0.025, f"SVG |{u_v}{v_v}|={got:.2f} != {true_len}")
        ang_dae = _angle_deg(vm["D"], vm["A"], vm["E"])
        require(abs(ang_dae - 90.0) < 1.0, f"SVG m(DAE)={ang_dae:.2f} != 90")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "20 cm" and lbls.get(("A", "C")) == "15 cm" and lbls.get(("B", "C")) == "7 cm", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, area_ade_m1)
    assert_solution_grounded(q, [4, 3, 21, 24, 42, 144])
    return VerificationRecord(q["id"], f"B{q['tier']}", "int_ext_bisector_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-08")
def verify_mat_10_08(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    a = Fraction(40)  # |BC|
    sin_a, cos_a = Fraction(12, 13), Fraction(5, 13)
    sin_b, cos_b = Fraction(3, 5), Fraction(4, 5)
    # Method 1: Law of Sines -> |AC| -> altitude projection in acute triangle
    b = a * sin_b / sin_a  # 26
    ch = b * sin_a  # 24
    ah = b * cos_a  # 10
    bh = a * cos_b  # 32
    c = ah + bh  # 42
    require(b**2 + a**2 > c**2 and a**2 + c**2 > b**2 and b**2 + c**2 > a**2, "Triangle not acute!")
    area_m1 = c * ch / 2  # 504

    # Method 2: Exact sin(C) = sin(A+B) = sinA cosB + cosA sinB + Heron cross-check
    sin_c = sin_a * cos_b + cos_a * sin_b  # 63/65
    area_m2 = Fraction(1, 2) * a * b * sin_c
    u = (a + b + c) / 2
    heron_sq = u * (u - a) * (u - b) * (u - c)
    require(area_m1 == area_m2 == 504 and heron_sq == 504**2, f"Area mismatch: {area_m1}, {area_m2}")

    res = assert_answer_matches(q, area_m1)
    assert_solution_grounded(q, [26, 24, 10, 32, 42, 504])
    return VerificationRecord(q["id"], f"B{q['tier']}", "law_of_sines_acute_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-09")
def verify_mat_10_09(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c2 = Fraction(4 * 4 * 13)  # 208
    b2 = Fraction(2 * 2 * 73)  # 292
    # Method 1: Right-triangle system at G: 4p^2 + q^2 = c^2/4, p^2 + 4q^2 = b^2/4
    rhs1 = c2 / 4  # 52
    rhs2 = b2 / 4  # 73
    p2 = (4 * rhs1 - rhs2) / 15  # (208 - 73)/15 = 9
    q2 = (4 * rhs2 - rhs1) / 15  # (292 - 52)/15 = 16
    p, q_val = math.isqrt(int(p2)), math.isqrt(int(q2))
    require(p * p == p2 == 9 and q_val * q_val == q2 == 16, "Median segments mismatch")
    area_bgc = Fraction(1, 2) * (2 * p) * (2 * q_val)  # 24
    area_m1 = 3 * area_bgc  # 72

    # Method 2: Perpendicular medians theorem b^2 + c^2 = 5a^2 + Heron algebraic formula 16A^2 = 2(a^2b^2+b^2c^2+c^2a^2)-(a^4+b^4+c^4)
    a2 = (b2 + c2) / 5  # 100
    area16_sq = 2 * (a2 * b2 + b2 * c2 + c2 * a2) - (a2**2 + b2**2 + c2**2)
    require(area16_sq == 16 * area_m1**2, f"Heron squared check failed: {area16_sq}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E", "G"):
            require(vid in vm, f"MAT-10-09 SVG missing vertex {vid}")
        # Midpoints D of AC and E of AB
        mid_ac = ((vm["A"][0] + vm["C"][0]) / 2.0, (vm["A"][1] + vm["C"][1]) / 2.0)
        mid_ab = ((vm["A"][0] + vm["B"][0]) / 2.0, (vm["A"][1] + vm["B"][1]) / 2.0)
        require(_dist(vm["D"], mid_ac) < 1.5 and _dist(vm["E"], mid_ab) < 1.5, "SVG D/E not midpoints")
        # Centroid G
        cent = ((vm["A"][0] + vm["B"][0] + vm["C"][0]) / 3.0, (vm["A"][1] + vm["B"][1] + vm["C"][1]) / 3.0)
        require(_dist(vm["G"], cent) < 1.5, "SVG G not centroid")
        # Perpendicular medians at G
        ang_g = _angle_deg(vm["B"], vm["G"], vm["C"])
        require(abs(ang_g - 90.0) < 1.0, f"SVG m(BGC)={ang_g:.2f} != 90")
        # Exact side length ratio |AB|/|BC| and |AC|/|BC|
        scale = _dist(vm["B"], vm["C"]) / 10.0
        require(abs(_dist(vm["A"], vm["B"]) / scale - math.sqrt(208.0)) < 0.3, "SVG |AB| ratio drift")
        require(abs(_dist(vm["A"], vm["C"]) / scale - math.sqrt(292.0)) < 0.3, "SVG |AC| ratio drift")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "4√13 m" and lbls.get(("A", "C")) == "2√73 m", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, area_m1)
    assert_solution_grounded(q, [52, 73, 25, 16, 9, 24, 72])
    return VerificationRecord(q["id"], f"B{q['tier']}", "perp_medians_centroid_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-10")
def verify_mat_10_10(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Ratios: AD/DB = 1/3, BE/EC = 2/3, CF/FA = 1/2
    r_ad = Fraction(1, 4)
    r_db = Fraction(3, 4)
    r_be = Fraction(2, 5)
    r_ec = Fraction(3, 5)
    r_cf = Fraction(1, 3)
    r_fa = Fraction(2, 3)

    # Method 1: Sine-area ratio partitioning
    f_adf = r_ad * r_fa  # 1/6
    f_bde = r_db * r_be  # 3/10
    f_cef = r_ec * r_cf  # 1/5
    f_def = 1 - (f_adf + f_bde + f_cef)  # 1/3
    area_abc = Fraction(24) / (f_bde - f_adf)  # 24 / (2/15) = 180
    area_def_m1 = area_abc * f_def  # 60

    # Method 2: Explicit Cartesian realization of triangle ABC with area 180 + shoelace determinant
    ax, ay = Fraction(0), Fraction(0)
    bx, by = Fraction(12), Fraction(0)
    cx, cy = Fraction(0), Fraction(30)
    dx, dy = ax + r_ad * (bx - ax), ay + r_ad * (by - ay)
    ex, ey = bx + r_be * (cx - bx), by + r_be * (cy - by)
    fx, fy = cx + r_cf * (ax - cx), cy + r_cf * (ay - cy)

    def tri_area(p1, p2, p3) -> Fraction:
        return abs((p2[0] - p1[0]) * (p3[1] - p1[1]) - (p2[1] - p1[1]) * (p3[0] - p1[0])) / 2

    a_adf = tri_area((ax, ay), (dx, dy), (fx, fy))
    a_bde = tri_area((bx, by), (dx, dy), (ex, ey))
    a_def = tri_area((dx, dy), (ex, ey), (fx, fy))
    require(a_bde - a_adf == 24 and a_def == area_def_m1 == 60, f"Shoelace mismatch: {a_bde - a_adf}, {a_def}")

    res = assert_answer_matches(q, area_def_m1)
    assert_solution_grounded(q, ["10S", "18S", "12S", "20S", 24, 60])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sine_area_shoelace_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Tier 3 Verifiers (MAT-10-11 .. MAT-10-18)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-10-11")
def verify_mat_10_11(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Method 1: Symmetric trig identities
    diff = Fraction(5, 6)  # tan x - cot x
    sum_sq = diff**2 + 4  # 169/36
    sn, sd = math.isqrt(sum_sq.numerator), math.isqrt(sum_sq.denominator)
    require(sn * sn == sum_sq.numerator and sd * sd == sum_sq.denominator, "Non-square sum")
    tan_plus_cot = Fraction(sn, sd)  # 13/6
    sc = Fraction(1, 1) / tan_plus_cot  # 6/13
    s4c4 = 1 - 2 * sc**2  # 97/169
    s6c6 = 1 - 3 * sc**2  # 61/169
    m1 = s6c6 / s4c4  # 61/97

    # Method 2: Direct acute right triangle realization (tan x = 3/2)
    tan_x = (tan_plus_cot + diff) / 2  # 3/2
    require(tan_x == Fraction(3, 2) and tan_x - 1 / tan_x == diff, "tan x root mismatch")
    # sin^2 x = 9/13, cos^2 x = 4/13
    s2 = tan_x**2 / (1 + tan_x**2)
    c2 = Fraction(1, 1) / (1 + tan_x**2)
    m2 = (s2**3 + c2**3) / (s2**2 + c2**2)
    require(m1 == m2 == Fraction(61, 97), f"Dual-method mismatch: {m1} vs {m2}")

    res = assert_answer_matches(q, m1)
    assert_solution_grounded(q, [Fraction(13, 6), Fraction(6, 13), Fraction(97, 169), Fraction(61, 169), Fraction(61, 97)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "high_power_trig_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-12")
def verify_mat_10_12(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, d, m, n = Fraction(11), Fraction(10), Fraction(3), Fraction(12)
    a = m + n  # 15
    # Method 1: Supplementary-angle dual Law of Cosines
    cos_adb = (d**2 + m**2 - c**2) / (2 * d * m)  # -1/5
    cos_adc = -cos_adb  # +1/5
    b2 = d**2 + n**2 - 2 * d * n * cos_adc  # 196
    b = Fraction(math.isqrt(int(b2)), 1)
    require(b * b == b2 == 196 and b == 14, f"|AC| error: {b2}")
    cos_c_m1 = (b**2 + n**2 - d**2) / (2 * b * n)  # 5/7

    # Method 2: Stewart's Theorem + Law of Cosines in whole triangle ABC
    # b^2 * m + c^2 * n = a * (d^2 + m*n)
    b2_stewart = (a * (d**2 + m * n) - c**2 * n) / m
    require(b2_stewart == b2, f"Stewart mismatch: {b2_stewart} vs {b2}")
    cos_c_m2 = (b**2 + a**2 - c**2) / (2 * b * a)  # 300/420 = 5/7
    require(cos_c_m1 == cos_c_m2 == Fraction(5, 7), f"Dual cos C mismatch: {cos_c_m1} vs {cos_c_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "D", "C"):
            require(vid in vm, f"MAT-10-12 SVG missing vertex {vid}")
        require(_collinear(vm["B"], vm["D"], vm["C"]), "B-D-C not collinear")
        scale = _dist(vm["B"], vm["C"]) / 15.0
        for (u, v), true_len in [(("A", "B"), 11.0), (("A", "D"), 10.0), (("B", "D"), 3.0), (("D", "C"), 12.0), (("A", "C"), 14.0)]:
            got = _dist(vm[u], vm[v]) / scale
            require(abs(got - true_len) / true_len < 0.02, f"SVG |{u}{v}|={got:.2f} != {true_len}")
        ang_c = _angle_deg(vm["B"], vm["C"], vm["A"])
        require(abs(math.cos(math.radians(ang_c)) - 5.0 / 7.0) < 0.02, f"SVG cos C mismatch: {ang_c:.2f}")
        lbls = _seg_labels(svg)
        require(
            lbls.get(("A", "B")) == "11 cm"
            and lbls.get(("A", "D")) == "10 cm"
            and lbls.get(("B", "D")) == "3 cm"
            and lbls.get(("D", "C")) == "12 cm",
            f"SVG labels drifted: {lbls}",
        )

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, cos_c_m1)
    assert_solution_grounded(q, [r"-\frac{1}{5}", Fraction(1, 5), 196, 14, Fraction(5, 7)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_cosine_stewart", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-13")
def verify_mat_10_13(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, b = Fraction(13), Fraction(11)
    sum_g2 = Fraction(182)
    # Method 1: |GA|^2+|GB|^2+|GC|^2 = (a^2+b^2+c^2)/3 + Median Theorem
    a2 = 3 * sum_g2 - b**2 - c**2  # 256
    a = Fraction(math.isqrt(int(a2)), 1)
    require(a * a == a2 == 256 and a == 16, f"Side a mismatch: {a2}")
    va2 = (2 * b**2 + 2 * c**2 - a**2) / 4  # 81
    va = Fraction(math.isqrt(int(va2)), 1)
    require(va * va == va2 == 81 and va == 9, f"Va mismatch: {va2}")
    ga_m1 = Fraction(2, 3) * va  # 6

    # Method 2: Explicit Euclidean coordinate realization of (a=16, b=11, c=13)
    bx, by = 0.0, 0.0
    cx, cy = 16.0, 0.0
    ax = (13.0**2 + 16.0**2 - 11.0**2) / (2.0 * 16.0)
    ay = math.sqrt(13.0**2 - ax**2)
    gx, gy = (ax + bx + cx) / 3.0, (ay + by + cy) / 3.0
    g_sum_sq = (ax - gx) ** 2 + (ay - gy) ** 2 + (bx - gx) ** 2 + (by - gy) ** 2 + (cx - gx) ** 2 + (cy - gy) ** 2
    ga_m2 = math.hypot(ax - gx, ay - gy)
    require(abs(g_sum_sq - 182.0) < 1e-9 and abs(ga_m2 - 6.0) < 1e-9, f"Coord check failed: {g_sum_sq}, {ga_m2}")

    res = assert_answer_matches(q, ga_m1)
    assert_solution_grounded(q, [546, 256, 16, 81, 9, 6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "centroid_median_coord_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-14")
def verify_mat_10_14(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Method 1: Algebraic identity without solving for b, c
    # a^2 - b^2 - c^2 = bc => cos A = -1/2 => A = 120 deg
    b_plus_c = Fraction(16)
    # Area = (1/2) bc * (sqrt(3)/2) = 15 sqrt(3) => bc = 60
    bc = Fraction(15 * 4)  # 60
    a2 = b_plus_c**2 - bc  # 196
    a = Fraction(math.isqrt(int(a2)), 1)
    require(a * a == a2 == 196 and a == 14, f"Side a mismatch: {a2}")
    # 2R = a / (sqrt(3)/2) => R = a / sqrt(3) = (a/3) * sqrt(3)
    r_canon_m1 = (Fraction(a, 3), 3)  # (14/3, 3)

    # Method 2: Explicit real triangle solution (b=10, c=6, a=14) + Heron & R = abc/(4A)
    b_val, c_val = Fraction(10), Fraction(6)
    require(b_val + c_val == 16 and b_val * c_val == 60, "Quadratic roots mismatch")
    require(a**2 == b_val**2 + c_val**2 + b_val * c_val, "Premise a^2-b^2-c^2=bc failed")
    u = (a + b_val + c_val) / 2  # 15
    area_sq = u * (u - a) * (u - b_val) * (u - c_val)  # 15*1*5*9 = 675 = (15 sqrt(3))^2
    require(area_sq == 225 * 3, f"Heron area^2 mismatch: {area_sq}")
    r_sq_m2 = (a * b_val * c_val) ** 2 / (16 * area_sq)  # (840^2)/(16*675) = 705600/10800 = 196/3
    require(r_sq_m2 == r_canon_m1[0] ** 2 * r_canon_m1[1], f"R^2 mismatch: {r_sq_m2}")

    res = assert_answer_matches(q, r_canon_m1, extractor=_parse_surd_expr)
    assert_solution_grounded(q, ["120", 60, 196, 14, r"\frac{14\sqrt{3}}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cos120_area_sin_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-15")
def verify_mat_10_15(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, a = Fraction(18), Fraction(24)
    # Method 1: IG || BC <=> r = h_a/3 <=> b + c = 2a => b = 30 => right triangle at B
    b = 2 * a - c  # 30
    require(c**2 + a**2 == b**2, "Right angle at B failed")
    bd = a * c / (c + b)  # 9
    bm = a / 2  # 12
    dm = bm - bd  # 3
    area_adm = dm * c / 2  # 27
    area_aig_m1 = Fraction(4, 9) * area_adm  # 12

    # Method 2: Exact coordinate geometry with B=(0,0), C=(24,0), A=(0,18)
    A_pt, B_pt, C_pt = (Fraction(0), Fraction(18)), (Fraction(0), Fraction(0)), (Fraction(24), Fraction(0))
    G_pt = ((A_pt[0] + B_pt[0] + C_pt[0]) / 3, (A_pt[1] + B_pt[1] + C_pt[1]) / 3)  # (8, 6)
    perim = a + b + c  # 72
    I_pt = (
        (a * A_pt[0] + b * B_pt[0] + c * C_pt[0]) / perim,
        (a * A_pt[1] + b * B_pt[1] + c * C_pt[1]) / perim,
    )  # (6, 6)
    require(I_pt[1] == G_pt[1] == 6, f"IG not parallel to BC: I={I_pt}, G={G_pt}")
    area_aig_m2 = abs((I_pt[0] - A_pt[0]) * (G_pt[1] - A_pt[1]) - (I_pt[1] - A_pt[1]) * (G_pt[0] - A_pt[0])) / 2
    require(area_aig_m1 == area_aig_m2 == 12, f"Dual area mismatch: {area_aig_m1} vs {area_aig_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "I", "G"):
            require(vid in vm, f"MAT-10-15 SVG missing vertex {vid}")
        require(_parallel(vm["I"], vm["G"], vm["B"], vm["C"]), "SVG IG not parallel to BC")
        cent = ((vm["A"][0] + vm["B"][0] + vm["C"][0]) / 3.0, (vm["A"][1] + vm["B"][1] + vm["C"][1]) / 3.0)
        require(_dist(vm["G"], cent) < 1.5, "SVG G not centroid")
        scale = _dist(vm["B"], vm["C"]) / 24.0
        require(abs(_dist(vm["A"], vm["B"]) / scale - 18.0) < 0.4, "SVG |AB| ratio drift")
        require(abs(_dist(vm["A"], vm["C"]) / scale - 30.0) < 0.5, "SVG |AC| ratio drift")
        # Check I equidistant from all 3 sides (incenter)
        d1 = _point_line_dist(vm["I"], vm["B"], vm["C"]) / scale
        d2 = _point_line_dist(vm["I"], vm["A"], vm["B"]) / scale
        d3 = _point_line_dist(vm["I"], vm["A"], vm["C"]) / scale
        require(abs(d1 - 6.0) < 0.3 and abs(d2 - 6.0) < 0.3 and abs(d3 - 6.0) < 0.3, f"SVG I not incenter: {d1:.2f},{d2:.2f},{d3:.2f}")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "18 cm" and lbls.get(("B", "C")) == "24 cm", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, area_aig_m1)
    assert_solution_grounded(q, [30, 9, 12, 3, 27, Fraction(4, 9)])
    return VerificationRecord(q["id"], f"B{q['tier']}", "incenter_centroid_coord_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-10-16")
def verify_mat_10_16(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    # Exhaustively test all 4 statements over a rich grid of triangles (acute, right, obtuse, isosceles, equilateral)
    s1_all = True
    s2_all = True
    s3_counter = None
    s4_counter = None
    tested = 0

    for a in range(3, 18):
        for b in range(3, 18):
            for c in range(abs(a - b) + 1, a + b):
                tested += 1
                u = (a + b + c) / 2.0
                area = math.sqrt(u * (u - a) * (u - b) * (u - c))
                ha = 2.0 * area / a
                # n_a = sqrt(bc - a^2*b*c/(b+c)^2)
                na = math.sqrt(b * c * (1.0 - (a / (b + c)) ** 2))
                va = 0.5 * math.sqrt(2 * b * b + 2 * c * c - a * a)
                vb = 0.5 * math.sqrt(2 * a * a + 2 * c * c - b * b)

                # Statement I: h_a <= n_a <= V_a, equality iff b == c
                if b == c:
                    if not (abs(ha - na) < 1e-9 and abs(na - va) < 1e-9):
                        s1_all = False
                else:
                    if not (ha < na - 1e-9 and na < va - 1e-9):
                        s1_all = False

                # Statement II: sin A > sin B <=> A > B
                cos_a = (b * b + c * c - a * a) / (2.0 * b * c)
                cos_b = (a * a + c * c - b * b) / (2.0 * a * c)
                ang_a = math.acos(max(-1.0, min(1.0, cos_a)))
                ang_b = math.acos(max(-1.0, min(1.0, cos_b)))
                if abs(ang_a - ang_b) > 1e-9:
                    if (math.sin(ang_a) > math.sin(ang_b)) != (ang_a > ang_b):
                        s2_all = False

                # Statement III counterexample: a > b => Va > Vb (should fail!)
                if a > b and va < vb - 1e-9:
                    s3_counter = (a, b, c)

                # Statement IV counterexample: a^2 + b^2 > c^2 yet obtuse!
                if a * a + b * b > c * c and (b * b + c * c < a * a or a * a + c * c < b * b):
                    s4_counter = (a, b, c)

    require(tested > 1000, f"Too few test triangles: {tested}")
    require(s1_all and s2_all, f"Expected I and II universally true: {s1_all}, {s2_all}")
    require(s3_counter is not None and s4_counter is not None, "Expected counterexamples for III and IV")
    # Explicit counterexample cited in solution: (10, 5, 6)
    require(10**2 + 5**2 > 6**2 and 5**2 + 6**2 < 10**2, "Cited counterexample (10,5,6) failed")

    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["h_a", "V_a", "2R", "10, 5, 6", "I ve II"])
    return VerificationRecord(q["id"], f"B{q['tier']}", f"triangle_grid_{tested}", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-17")
def verify_mat_10_17(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    va, vb, vc = Fraction(15), Fraction(21), Fraction(24)
    # Method 1: Centroid extension triangle GCK with sides (2/3)*Va=10, (2/3)*Vb=14, (2/3)*Vc=16
    gk, ck, cg = Fraction(2, 3) * va, Fraction(2, 3) * vb, Fraction(2, 3) * vc
    require((gk, ck, cg) == (10, 14, 16), "GCK sides mismatch")
    cos_cgk = (gk**2 + cg**2 - ck**2) / (2 * gk * cg)  # 1/2 -> 60 deg
    require(cos_cgk == Fraction(1, 2), f"Expected cos(CGK)=1/2, got {cos_cgk}")
    # Area(GCK) = (1/2) * 10 * 16 * (sqrt(3)/2) = 40 sqrt(3) -> Area(ABC) = 3 * Area(GCK) = 120 sqrt(3)
    area_m1 = (Fraction(120, 1), 3)

    # Method 2: Recover exact squared side lengths a^2, b^2, c^2 from median theorem and compute 16*Area^2
    a2 = Fraction(4, 9) * (2 * vb**2 + 2 * vc**2 - va**2)
    b2 = Fraction(4, 9) * (2 * va**2 + 2 * vc**2 - vb**2)
    c2 = Fraction(4, 9) * (2 * va**2 + 2 * vb**2 - vc**2)
    area16_sq = 2 * (a2 * b2 + b2 * c2 + c2 * a2) - (a2**2 + b2**2 + c2**2)
    area_sq_m2 = area16_sq / 16
    require(area_sq_m2 == (area_m1[0] ** 2) * area_m1[1], f"Exact median->area^2 mismatch: {area_sq_m2}")

    # Method 3: (4/3) * Heron(Va, Vb, Vc)
    uv = (va + vb + vc) / 2
    area_v_sq = uv * (uv - va) * (uv - vb) * (uv - vc)
    require(Fraction(16, 9) * area_v_sq == area_sq_m2, "4/3 median-triangle area theorem mismatch")

    res = assert_answer_matches(q, area_m1, extractor=_parse_surd_expr)
    assert_solution_grounded(q, [10, 14, 16, "60", r"40\sqrt{3}", r"120\sqrt{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "three_medians_area_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-10-18")
def verify_mat_10_18(q: dict[str, Any]) -> VerificationRecord:
    _check_hygiene_lengths(q)
    c, b, a = Fraction(15), Fraction(24), Fraction(21)
    # Method 1: Law of Cosines -> A = 60 deg -> bisector 30 deg -> Law of Sines R1 = |BD|, R2 = |DC|
    cos_a = (b**2 + c**2 - a**2) / (2 * b * c)  # 1/2
    require(cos_a == Fraction(1, 2), f"Expected cos A = 1/2, got {cos_a}")
    sin_half = Fraction(1, 2)  # sin(30 deg)
    bd = a * c / (b + c)  # 105/13
    dc = a * b / (b + c)  # 168/13
    r1_m1 = bd / (2 * sin_half)
    r2_m1 = dc / (2 * sin_half)
    total_m1 = (r1_m1 + r2_m1, 1)  # (21, 1)

    # Method 2: Direct R = xyz / (4 * Area) on subtriangles ABD and ACD
    # Area(ABC) = (1/2)*15*24*(sqrt(3)/2) = 90 sqrt(3); |AD| = 2*b*c*cos(30)/(b+c) = (120/13) sqrt(3)
    ad_coeff = Fraction(b * c, b + c)  # 120/13, |AD| = ad_coeff * sqrt(3)
    area_abd_coeff = Fraction(90) * c / (b + c)  # 450/13, Area(ABD) = area_abd_coeff * sqrt(3)
    area_acd_coeff = Fraction(90) * b / (b + c)  # 720/13, Area(ACD) = area_acd_coeff * sqrt(3)
    # Notice sqrt(3) cancels cleanly in R1 = (c * bd * ad_coeff * sqrt(3)) / (4 * area_abd_coeff * sqrt(3))
    r1_m2 = (c * bd * ad_coeff) / (4 * area_abd_coeff)
    r2_m2 = (b * dc * ad_coeff) / (4 * area_acd_coeff)
    require(r1_m1 == r1_m2 == Fraction(105, 13) and r2_m1 == r2_m2 == Fraction(168, 13), "R1/R2 dual mismatch")
    require(r1_m2 + r2_m2 == 21, "R1 + R2 mismatch")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "D", "C"):
            require(vid in vm, f"MAT-10-18 SVG missing vertex {vid}")
        require(_collinear(vm["B"], vm["D"], vm["C"]), "B-D-C not collinear")
        scale = _dist(vm["B"], vm["C"]) / 21.0
        for (u, v), true_len in [(("A", "B"), 15.0), (("A", "C"), 24.0), (("B", "D"), 105.0 / 13.0), (("D", "C"), 168.0 / 13.0)]:
            got = _dist(vm[u], vm[v]) / scale
            require(abs(got - true_len) / true_len < 0.025, f"SVG |{u}{v}|={got:.2f} != {true_len:.2f}")
        ang_bac = _angle_deg(vm["B"], vm["A"], vm["C"])
        ang_bad = _angle_deg(vm["B"], vm["A"], vm["D"])
        ang_cad = _angle_deg(vm["D"], vm["A"], vm["C"])
        require(abs(ang_bac - 60.0) < 1.2 and abs(ang_bad - 30.0) < 1.2 and abs(ang_cad - 30.0) < 1.2, f"SVG angles drifted: {ang_bac:.1f}, {ang_bad:.1f}, {ang_cad:.1f}")
        # Verify both dashed circumcircles pass through their 3 vertices and match R1, R2
        circles = svg.get("circles", [])
        require(len(circles) == 2, f"Expected 2 circumcircles in SVG, got {len(circles)}")
        c1, c2 = circles[0], circles[1]
        for vid in ("A", "B", "D"):
            d_c1 = _dist((c1["cx"], c1["cy"]), vm[vid])
            require(abs(d_c1 - c1["r"]) < 1.5, f"Circumcircle 1 misses {vid}: {d_c1:.2f} vs {c1['r']}")
        for vid in ("A", "C", "D"):
            d_c2 = _dist((c2["cx"], c2["cy"]), vm[vid])
            require(abs(d_c2 - c2["r"]) < 1.5, f"Circumcircle 2 misses {vid}: {d_c2:.2f} vs {c2['r']}")
        require(abs((c1["r"] + c2["r"]) / scale - 21.0) < 0.5, "SVG circumradii sum != 21")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "15 cm" and lbls.get(("A", "C")) == "24 cm" and lbls.get(("B", "C")) == "21 cm", f"SVG labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, total_m1, extractor=_parse_surd_expr)
    assert_solution_grounded(q, ["60", "30", Fraction(105, 13), Fraction(168, 13), 21])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cos60_bisector_circumradii_dual", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# Open-Ended Scenario Verifier (MAT-10-OE1)
# ---------------------------------------------------------------------------

@oe_verifier("MAT-10-OE1")
def verify_mat_10_oe1(oe: dict[str, Any]) -> VerificationRecord:
    require(len(oe.get("sampleSolution", "").strip()) >= 220, "MAT-10-OE1 sampleSolution < 220 chars")
    c, b = Fraction(25), Fraction(40)
    cos_c = Fraction(4, 5)
    sin_c = Fraction(3, 5)
    require(cos_c**2 + sin_c**2 == 1, "sin/cos identity failed")

    # Part (a): Altitude projection + Law of Cosines cross-check
    ah = b * sin_c  # 24
    hc = b * cos_c  # 32
    bh2 = c**2 - ah**2  # 49
    bh = Fraction(math.isqrt(int(bh2)), 1)
    require(bh * bh == bh2 == 49 and bh == 7, "BH mismatch")
    a = bh + hc  # 39
    # Verify Law of Cosines
    require(a**2 + b**2 - 2 * a * b * cos_c == c**2, "Law of Cosines check failed")
    # Verify acute triangle
    require(a**2 + c**2 > b**2 and a**2 + b**2 > c**2 and b**2 + c**2 > a**2, "OE1 triangle not acute")

    # Part (b): Sine area + base-height + Heron + Law of Sines circumradius
    area_sine = Fraction(1, 2) * b * a * sin_c  # 468
    area_bh = Fraction(1, 2) * a * ah  # 468
    u = (a + b + c) / 2  # 52
    heron_sq = u * (u - a) * (u - b) * (u - c)
    require(area_sine == area_bh == 468 and heron_sq == 468**2, "Area triple check failed")
    r_circum_m1 = c / (2 * sin_c)  # 125/6
    r_circum_m2 = (a * b * c) / (4 * area_sine)  # 125/6
    require(r_circum_m1 == r_circum_m2 == Fraction(125, 6), "Circumradius dual mismatch")

    # Part (c): Interior bisector AD, areas, and |AD|
    bd = a * c / (b + c)  # 15
    dc = a * b / (b + c)  # 24
    area_abd = area_sine * bd / a  # 180
    area_acd = area_sine * dc / a  # 288
    require(bd == 15 and dc == 24 and area_abd == 180 and area_acd == 288 and area_abd + area_acd == 468, "Bisector split/areas failed")
    hd = bd - bh  # 8
    ad2_pyth = ah**2 + hd**2  # 640
    ad2_formula = b * c - bd * dc  # 640
    require(ad2_pyth == ad2_formula == 640, "AD^2 dual check failed")
    sq_ad, sf_ad = _square_free_decompose(640)
    require((sq_ad, sf_ad) == (8, 10), "sqrt(640) != 8 sqrt(10)")

    # Part (d): Inradius r and |AI|/|ID| ratio (3 independent methods)
    r_in = area_sine / u  # 9
    ratio_m1 = c / bd  # 25/15 = 5/3
    ratio_m2 = (b + c) / a  # 65/39 = 5/3
    ratio_m3 = (ah - r_in) / r_in  # 15/9 = 5/3
    require(r_in == 9 and ratio_m1 == ratio_m2 == ratio_m3 == Fraction(5, 3), "Part (d) triple check failed")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "H", "D", "C", "I"):
            require(vid in vm, f"MAT-10-OE1 SVG missing vertex {vid}")
        require(_collinear(vm["B"], vm["H"], vm["C"]) and _collinear(vm["B"], vm["D"], vm["C"]), "B-H-D-C not collinear")
        require(_collinear(vm["A"], vm["I"], vm["D"]), "A-I-D not collinear")
        require(abs(_angle_deg(vm["A"], vm["H"], vm["C"]) - 90.0) < 1.0, "SVG AH not perpendicular to BC")
        scale = _dist(vm["B"], vm["C"]) / 39.0
        for (u_v, v_v), true_len in [
            (("A", "B"), 25.0),
            (("A", "C"), 40.0),
            (("A", "H"), 24.0),
            (("B", "H"), 7.0),
            (("H", "C"), 32.0),
            (("B", "D"), 15.0),
            (("D", "C"), 24.0),
        ]:
            got = _dist(vm[u_v], vm[v_v]) / scale
            require(abs(got - true_len) / true_len < 0.025, f"OE1 SVG |{u_v}{v_v}|={got:.2f} != {true_len}")
        # Verify incenter & incircle
        circles = svg.get("circles", [])
        require(len(circles) == 1, "OE1 SVG must include the dashed incircle")
        inc = circles[0]
        require(_dist((inc["cx"], inc["cy"]), vm["I"]) < 1.0, "Incircle center != I")
        require(abs(inc["r"] / scale - 9.0) < 0.3, f"Incircle radius drift: {inc['r']/scale:.2f} != 9")
        for seg in (("B", "C"), ("A", "B"), ("A", "C")):
            d_side = _point_line_dist(vm["I"], vm[seg[0]], vm[seg[1]]) / scale
            require(abs(d_side - 9.0) < 0.3, f"Incenter distance to {seg} = {d_side:.2f} != 9")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "25 m" and lbls.get(("A", "C")) == "40 m", f"OE1 SVG labels drifted: {lbls}")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(
        oe,
        [24, 32, 7, 39, 468, r"\frac{125}{6}", 15, 180, 288, r"8\sqrt{10}", 9, r"\frac{5}{3}"],
    )
    return VerificationRecord(oe["id"], "OE", "oe_4part_trig_bisector_incenter", "39|468|125/6|8√10|9|5/3", "12p", True, True, True)
