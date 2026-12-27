"""Strict independent Python verifiers for Matematik Tema 09 (Geometrik Şekiller I).

Covers 100% of MC questions (MAT-09-01 .. MAT-09-18) and ODSGM Open-Ended
scenario (MAT-09-OE1) with independent dual-method mathematical solvers,
exact Fraction / Euclidean coordinate cross-checks, parametric SVG geometry
and label synchronization checks, table synchronization checks, and
solution-grounding assertions.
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
# Geometry helper functions for SVG coordinate verification
# ---------------------------------------------------------------------------

def _vmap(svg: dict[str, Any]) -> dict[str, tuple[float, float]]:
    require(svg.get("type") == "triangleGeom", f"Expected triangleGeom SVG, got {svg.get('type')!r}")
    verts = svg.get("vertices", [])
    require(len(verts) >= 3, "triangleGeom must contain at least 3 vertices")
    return {v["id"]: (float(v["x"]), float(v["y"])) for v in verts}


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


def _collinear(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], tol: float = 0.03) -> bool:
    """Return True if a, b, c are collinear within normalized cross-product tolerance."""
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


def _seg_labels(svg: dict[str, Any]) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for s in svg.get("segments", []):
        if s.get("label"):
            out[(s["from"], s["to"])] = str(s["label"])
    return out


# ---------------------------------------------------------------------------
# Tier 1 Verifiers (MAT-09-01 .. MAT-09-03)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-09-01")
def verify_mat_09_01(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact algebraic exterior-angle chain
    # m(C)=x -> m(EDC)=x -> m(AED)=2x -> m(DAE)=2x -> m(ADB)=3x -> m(B)=3x
    # m(BAD)=180-6x -> m(BAC)=(180-6x)+2x = 180-4x = 104
    bac = Fraction(104)
    x = (Fraction(180) - bac) / 4
    bad_m1 = Fraction(180) - 6 * x

    # Method 2: Sum of interior angles of triangle ABC: B + C + BAC = 180 => 3x + x + 104 = 180
    x_m2 = (Fraction(180) - bac) / 4
    dae = 2 * x_m2
    bad_m2 = bac - dae
    require(bad_m1 == bad_m2 == 66, f"Dual-method mismatch: {bad_m1} vs {bad_m2}")
    require(x == 19 and 3 * x == 57 and 2 * x == 38, "Intermediate angle invariant failed")

    # Independent Euclidean realizability check
    ab = 1.0
    bc = math.sin(math.radians(104)) / math.sin(math.radians(19))
    ac = math.sin(math.radians(57)) / math.sin(math.radians(19))
    require(ab + ac > bc and ab + bc > ac and ac + bc > ab, "Triangle inequality violated")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E"):
            require(vid in vm, f"MAT-09-01 SVG missing vertex {vid}")
        d_ab = _dist(vm["A"], vm["B"])
        d_ad = _dist(vm["A"], vm["D"])
        d_de = _dist(vm["D"], vm["E"])
        d_ec = _dist(vm["E"], vm["C"])
        for name, val in [("AD", d_ad), ("DE", d_de), ("EC", d_ec)]:
            require(abs(val - d_ab) / d_ab < 0.02, f"MAT-09-01 SVG |{name}| != |AB| ({val:.2f} vs {d_ab:.2f})")
        require(_collinear(vm["B"], vm["D"], vm["C"]), "MAT-09-01 SVG B-D-C not collinear")
        require(_collinear(vm["A"], vm["E"], vm["C"]), "MAT-09-01 SVG A-E-C not collinear")
        ang_bac = _angle_deg(vm["B"], vm["A"], vm["C"])
        ang_bad = _angle_deg(vm["B"], vm["A"], vm["D"])
        require(abs(ang_bac - 104.0) < 1.0, f"MAT-09-01 SVG m(BAC)={ang_bac:.2f} != 104")
        require(abs(ang_bad - 66.0) < 1.0, f"MAT-09-01 SVG m(BAD)={ang_bad:.2f} != 66")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, bad_m1)
    assert_solution_grounded(q, ["104", "19", "114", "66"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "isosceles_chain_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-02")
def verify_mat_09_02(q: dict[str, Any]) -> VerificationRecord:
    a, b = 8, 15
    # Method 1: Brute-force enumeration over integer side lengths
    valid = [x for x in range(1, a + b + 5) if abs(a - b) < x < a + b and x * x > a * a + b * b]
    sum_m1 = sum(valid)

    # Method 2: Closed-form bounds (17 < x < 23) + Gauss arithmetic sum
    lo = math.isqrt(a * a + b * b) + 1
    hi = a + b - 1
    require(lo == 18 and hi == 22, f"Unexpected bounds [{lo}, {hi}]")
    sum_m2 = (hi - lo + 1) * (lo + hi) // 2
    require(valid == [18, 19, 20, 21, 22] and sum_m1 == sum_m2 == 100, "Dual-method mismatch on MAT-09-02")

    res = assert_answer_matches(q, sum_m1)
    assert_solution_grounded(q, [289, 17, 18, 22, 100])
    return VerificationRecord(q["id"], f"B{q['tier']}", "obtuse_ineq_enum", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-03")
def verify_mat_09_03(q: dict[str, Any]) -> VerificationRecord:
    # 2|AD| = 3|DB| => AD:DB = 3:2 => AD:AB = 3:5
    ad_part, db_part = Fraction(3), Fraction(2)
    k = ad_part / (ad_part + db_part)
    area_ade = Fraction(36)

    # Method 1: Similarity area ratio k^2
    area_abc_m1 = area_ade / (k * k)
    shaded_m1 = area_abc_m1 - area_ade

    # Method 2: Coordinate realization with exact triangle area = 100
    # Base BC = 20, height h = 10 => A(ABC) = 100; DE parallel at 3/5 from apex => base = 12, h1 = 6 => A(ADE) = 36
    base_bc, h_abc = Fraction(20), Fraction(10)
    base_de, h_ade = base_bc * k, h_abc * k
    area_abc_m2 = base_bc * h_abc / 2
    area_ade_m2 = base_de * h_ade / 2
    shaded_m2 = area_abc_m2 - area_ade_m2
    require(area_ade_m2 == area_ade and shaded_m1 == shaded_m2 == 64, "Dual-method area mismatch")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E"):
            require(vid in vm, f"MAT-09-03 SVG missing vertex {vid}")
        require(_collinear(vm["A"], vm["D"], vm["B"]), "A-D-B not collinear")
        require(_collinear(vm["A"], vm["E"], vm["C"]), "A-E-C not collinear")
        require(_parallel(vm["D"], vm["E"], vm["B"], vm["C"]), "DE not parallel to BC")
        ratio = _dist(vm["A"], vm["D"]) / _dist(vm["A"], vm["B"])
        require(abs(ratio - float(k)) < 0.02, f"SVG AD/AB ratio {ratio:.3f} != 0.6")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "D")) == "3k" and lbls.get(("D", "B")) == "2k", f"Segment labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, shaded_m1)
    assert_solution_grounded(q, [Fraction(3, 5), Fraction(9, 25), 100, 64])
    return VerificationRecord(q["id"], f"B{q['tier']}", "thales_area_ratio", res, q["answer"], True, True, True)


# ---------------------------------------------------------------------------
# Tier 2 Verifiers (MAT-09-04 .. MAT-09-10)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-09-04")
def verify_mat_09_04(q: dict[str, Any]) -> VerificationRecord:
    # Verify table sync first
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 2, "MAT-09-04 missing 2-row table")
    r1, r2 = tbl["rows"]
    require("2,0 m" in r1 and "1,6 m" in r1, f"Row 1 drifted: {r1}")
    require("15 m" in r2[2] and "3,2 m" in r2 and "1,6 m" in r2, f"Row 2 drifted: {r2}")

    # Method 1: Exact Fraction linear system
    h_eye = Fraction(16, 10)
    x1 = Fraction(20, 10)
    x2 = Fraction(32, 10)
    shift = Fraction(15)
    # d/H = x1/h_eye, (d + shift)/H = x2/h_eye => shift/H = (x2 - x1)/h_eye
    H_m1 = shift * h_eye / (x2 - x1)
    d_m1 = H_m1 * x1 / h_eye

    # Method 2: Direct check of both similarity ratios
    require(H_m1 / d_m1 == h_eye / x1, "Observation 1 similarity failed")
    require(H_m1 / (d_m1 + shift) == h_eye / x2, "Observation 2 similarity failed")
    require(H_m1 == 20 and d_m1 == 25, f"Unexpected H={H_m1}, d={d_m1}")

    res = assert_answer_matches(q, H_m1)
    assert_solution_grounded(q, [Fraction(4, 5), Fraction(1, 2), 25, 40, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mirror_similarity_sys", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-05")
def verify_mat_09_05(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Synthetic KAK congruence (BCD cong ACE => rotation angle = 56 deg => BKE = 180 - 56 = 124)
    theta = Fraction(56)
    gap = Fraction(52)
    ang_bcd = theta + gap
    ang_ace = gap + theta
    require(ang_bcd == ang_ace == 108, "Included angles mismatch")
    bke_m1 = Fraction(180) - theta

    # Method 2: Independent numerical coordinate verification across multiple arbitrary side-length ratios (r1, r2)
    for r1, r2 in [(1.0, 0.8), (1.3, 0.55), (0.7, 1.4)]:
        B = (r1 * math.cos(math.radians(172)), r1 * math.sin(math.radians(172)))
        A = (r1 * math.cos(math.radians(116)), r1 * math.sin(math.radians(116)))
        D = (r2 * math.cos(math.radians(64)), r2 * math.sin(math.radians(64)))
        E = (r2 * math.cos(math.radians(8)), r2 * math.sin(math.radians(8)))
        # Intersect AE and BD
        den = (A[0] - E[0]) * (B[1] - D[1]) - (A[1] - E[1]) * (B[0] - D[0])
        t = ((A[0] - B[0]) * (B[1] - D[1]) - (A[1] - B[1]) * (B[0] - D[0])) / den
        K = (A[0] + t * (E[0] - A[0]), A[1] + t * (E[1] - A[1]))
        bke_num = _angle_deg(B, K, E)
        require(abs(bke_num - float(bke_m1)) < 1e-6, f"Coordinate check failed: {bke_num} vs {bke_m1}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E", "K"):
            require(vid in vm, f"MAT-09-05 SVG missing vertex {vid}")
        require(abs(_dist(vm["C"], vm["A"]) - _dist(vm["C"], vm["B"])) < 1.0, "|CA| != |CB| in SVG")
        require(abs(_dist(vm["C"], vm["D"]) - _dist(vm["C"], vm["E"])) < 1.0, "|CD| != |CE| in SVG")
        require(_collinear(vm["A"], vm["K"], vm["E"]), "A-K-E not collinear in SVG")
        require(_collinear(vm["B"], vm["K"], vm["D"]), "B-K-D not collinear in SVG")
        require(abs(_angle_deg(vm["B"], vm["C"], vm["A"]) - 56.0) < 1.0, "m(BCA) != 56 in SVG")
        require(abs(_angle_deg(vm["A"], vm["C"], vm["D"]) - 52.0) < 1.0, "m(ACD) != 52 in SVG")
        require(abs(_angle_deg(vm["D"], vm["C"], vm["E"]) - 56.0) < 1.0, "m(DCE) != 56 in SVG")
        require(abs(_angle_deg(vm["B"], vm["K"], vm["E"]) - 124.0) < 1.0, "m(BKE) != 124 in SVG")
        arc_labels = [a.get("label") for a in svg.get("angleArcs", [])]
        require(arc_labels.count("56°") == 2 and "52°" in arc_labels, f"Angle arc labels drifted: {arc_labels}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, bke_m1)
    assert_solution_grounded(q, [108, 56, 124])
    return VerificationRecord(q["id"], f"B{q['tier']}", "kak_rotation_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-06")
def verify_mat_09_06(q: dict[str, Any]) -> VerificationRecord:
    ab, ac = 12, 15
    db, dc = 10, 11
    # Method 1: Brute-force search across all positive integers
    sols = [
        x for x in range(1, 50)
        if abs(ac - ab) < x < ab + ac
        and x * x < ab * ab + ac * ac
        and abs(dc - db) < x < db + dc
        and x * x > db * db + dc * dc
    ]
    cnt_m1 = len(sols)

    # Method 2: Analytic intersection of the 4 inequality intervals
    lo = max(abs(ac - ab) + 1, abs(dc - db) + 1, math.isqrt(db * db + dc * dc) + 1)
    # Strict upper bound for acute: x^2 < ab^2 + ac^2
    s_ac = ab * ab + ac * ac
    acute_hi = math.isqrt(s_ac) - (1 if math.isqrt(s_ac) ** 2 == s_ac else 0)
    hi = min(ab + ac - 1, db + dc - 1, acute_hi)
    cnt_m2 = hi - lo + 1
    require(sols == [15, 16, 17, 18, 19] and cnt_m1 == cnt_m2 == 5, f"Mismatch: {sols}, {cnt_m2}")
    # Ensure acute condition actively eliminates x=20 (not redundant with triangle inequality)
    require(acute_hi == 19 and db + dc - 1 == 20, "Acute bound must strictly tighten upper bound")

    res = assert_answer_matches(q, cnt_m1)
    assert_solution_grounded(q, [369, 221, 15, 19, 5])
    return VerificationRecord(q["id"], f"B{q['tier']}", "double_tri_ineq_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-07")
def verify_mat_09_07(q: dict[str, Any]) -> VerificationRecord:
    de, bc = Fraction(12), Fraction(20)
    # Method 1: Butterfly + Thales step-by-step
    # DK / KC = DE / BC = 3/5 => DK / DC = 3/8 => MK = BC * 3/8, KN = BC * 3/8
    r = de / bc
    dk_over_dc = r / (1 + r)
    mk = bc * dk_over_dc
    kn = bc * dk_over_dc
    mn_m1 = mk + kn

    # Method 2: Harmonic mean formula + coordinate intersection check
    mn_m2 = 2 * de * bc / (de + bc)
    require(mk == Fraction(15, 2) and mn_m1 == mn_m2 == 15, f"Mismatch: {mn_m1} vs {mn_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E", "M", "N", "K"):
            require(vid in vm, f"MAT-09-07 SVG missing vertex {vid}")
        require(_parallel(vm["D"], vm["E"], vm["B"], vm["C"]), "DE not parallel to BC")
        require(_parallel(vm["M"], vm["N"], vm["B"], vm["C"]), "MN not parallel to BC")
        require(_collinear(vm["M"], vm["K"], vm["N"]), "K not on MN")
        require(_collinear(vm["B"], vm["K"], vm["E"]), "K not on BE")
        require(_collinear(vm["C"], vm["K"], vm["D"]), "K not on CD")
        r_de = _dist(vm["D"], vm["E"]) / _dist(vm["B"], vm["C"])
        r_mn = _dist(vm["M"], vm["N"]) / _dist(vm["B"], vm["C"])
        require(abs(r_de - 0.6) < 0.02, f"SVG DE/BC={r_de:.3f} != 0.6")
        require(abs(r_mn - 0.75) < 0.02, f"SVG MN/BC={r_mn:.3f} != 0.75")
        lbls = _seg_labels(svg)
        require(lbls.get(("D", "E")) == "12 cm" and lbls.get(("B", "C")) == "20 cm", f"Labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, mn_m1)
    assert_solution_grounded(q, [Fraction(3, 5), Fraction(3, 8), "7,5", 15])
    return VerificationRecord(q["id"], f"B{q['tier']}", "butterfly_thales_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-08")
def verify_mat_09_08(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-09-08 missing 3-row table")
    require(tbl["rows"][0] == ["T1", "25", "60", "150"], f"Row T1 drifted: {tbl['rows'][0]}")
    require(tbl["rows"][1][1] == "30" and tbl["rows"][2][3] == "294", f"Rows T2/T3 drifted: {tbl['rows']}")

    # Verify T1=(15,20,25) is a real Euclidean triangle with P=60, A=150
    s1 = (15, 20, 25)
    require(sum(s1) == 60 and s1[0] ** 2 + s1[1] ** 2 == s1[2] ** 2 and s1[0] * s1[1] // 2 == 150, "T1 not realizable")

    # Method 1: Similarity scaling via Fraction
    k2 = Fraction(30, 25)
    a2 = Fraction(150) * (k2 ** 2)
    k3_sq = Fraction(294, 150)
    require(k3_sq == Fraction(49, 25), f"Unexpected k3^2={k3_sq}")
    k3 = Fraction(math.isqrt(k3_sq.numerator), math.isqrt(k3_sq.denominator))
    require(k3 * k3 == k3_sq, "k3 not exact rational")
    p3 = Fraction(60) * k3
    total_m1 = a2 + p3

    # Method 2: Scale actual triangle sides (15, 20, 25) directly and compute Heron area + perimeter
    t2_sides = tuple(Fraction(x) * k2 for x in s1)
    t3_sides = tuple(Fraction(x) * k3 for x in s1)
    a2_m2 = t2_sides[0] * t2_sides[1] / 2
    a3_m2 = t3_sides[0] * t3_sides[1] / 2
    p3_m2 = sum(t3_sides)
    require(a2_m2 == a2 == 216 and a3_m2 == 294 and p3_m2 == p3 == 84, "Scaled triangle realization mismatch")
    total_m2 = a2_m2 + p3_m2
    require(total_m1 == total_m2 == 300, "Total mismatch")

    res = assert_answer_matches(q, total_m1)
    assert_solution_grounded(q, [Fraction(6, 5), 216, Fraction(7, 5), 84, 300])
    return VerificationRecord(q["id"], f"B{q['tier']}", "similar_truss_scaling", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-09")
def verify_mat_09_09(q: dict[str, Any]) -> VerificationRecord:
    ad, db, ae, ec, bc = Fraction(6), Fraction(9), Fraction(5), Fraction(13), Fraction(21)
    ab = ad + db
    ac = ae + ec
    # Verify non-parallelism (DE not parallel to BC)
    require(ad / ab != ae / ac, "Expected DE not parallel to BC")
    # Method 1: Reversed KAK similarity (ADE ~ ACB)
    k1 = ad / ac
    k2 = ae / ab
    require(k1 == k2 == Fraction(1, 3), f"KAK ratios mismatch: {k1} vs {k2}")
    de_m1 = bc * k1
    path_m1 = db + bc + ec + de_m1

    # Method 2: Exact coordinate realization of triangle (15, 18, 21) and direct Euclidean |DE|
    xA = (15.0 ** 2 + 21.0 ** 2 - 18.0 ** 2) / (2.0 * 21.0)
    yA = math.sqrt(15.0 ** 2 - xA ** 2)
    A = (xA, yA)
    B = (0.0, 0.0)
    C = (21.0, 0.0)
    D = (A[0] + (6.0 / 15.0) * (B[0] - A[0]), A[1] + (6.0 / 15.0) * (B[1] - A[1]))
    E = (A[0] + (5.0 / 18.0) * (C[0] - A[0]), A[1] + (5.0 / 18.0) * (C[1] - A[1]))
    de_m2 = _dist(D, E)
    require(abs(de_m2 - float(de_m1)) < 1e-9 and path_m1 == 50, f"Coordinate |DE|={de_m2} vs {de_m1}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E"):
            require(vid in vm, f"MAT-09-09 SVG missing vertex {vid}")
        require(_collinear(vm["A"], vm["D"], vm["B"]), "A-D-B not collinear")
        require(_collinear(vm["A"], vm["E"], vm["C"]), "A-E-C not collinear")
        require(not _parallel(vm["D"], vm["E"], vm["B"], vm["C"], tol=0.05), "DE should NOT be parallel to BC")
        r_de = _dist(vm["D"], vm["E"]) / _dist(vm["B"], vm["C"])
        require(abs(r_de - 1.0 / 3.0) < 0.02, f"SVG DE/BC={r_de:.3f} != 1/3")
        lbls = _seg_labels(svg)
        expected = {("A", "D"): "6", ("D", "B"): "9", ("A", "E"): "5", ("E", "C"): "13", ("B", "C"): "21"}
        for seg_k, exp_v in expected.items():
            require(lbls.get(seg_k) == exp_v, f"SVG label {seg_k} expected {exp_v!r}, got {lbls.get(seg_k)!r}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, path_m1)
    assert_solution_grounded(q, [15, 18, Fraction(1, 3), 7, 50])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reversed_kak_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-10")
def verify_mat_09_10(q: dict[str, Any]) -> VerificationRecord:
    ab, ac, bc = Fraction(12), Fraction(18), Fraction(25)
    require(ab + ac > bc and ab + bc > ac and ac + bc > ab, "Invalid triangle")

    # Method 1: Angle bisector ratio + perimeter scaling via similarity
    bd = bc * ab / (ab + ac)
    dc = bc * ac / (ab + ac)
    k = dc / bc
    per_abc = ab + ac + bc
    per_cde_m1 = per_abc * k

    # Method 2: Explicit side lengths of triangle CDE (plus isosceles check |AE|=|DE|)
    de = ab * k
    ce = ac * k
    ae = ac - ce
    require(ae == de == Fraction(36, 5), f"Isosceles bisector-parallel identity failed: AE={ae}, DE={de}")
    per_cde_m2 = dc + de + ce
    require(per_cde_m1 == per_cde_m2 == 33, f"Perimeter mismatch: {per_cde_m1} vs {per_cde_m2}")

    res = assert_answer_matches(q, per_cde_m1)
    assert_solution_grounded(q, [Fraction(2, 3), 10, 15, 55, 33])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bisector_thales_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Tier 3 Verifiers (MAT-09-11 .. MAT-09-18)
# ---------------------------------------------------------------------------

@mc_verifier("MAT-09-11")
def verify_mat_09_11(q: dict[str, Any]) -> VerificationRecord:
    ab, bc = Fraction(12), Fraction(4)

    # Method 1: Auxiliary perpendicular DE + AKA congruence (ABC cong CED) + Thales (KDE ~ KBA)
    ce = ab
    de = bc
    be = bc + ce
    # KE / (KE + BE) = DE / AB => KE * (AB - DE) = BE * DE
    ke = be * de / (ab - de)
    ck_m1 = ce + ke

    # Method 2: Exact rational Cartesian coordinates
    # B=(0,0), A=(0,12), C=(4,0); rotate vector CA=(-4,12) clockwise 90 deg -> CD=(12,4) => D=(16,4)
    A = (Fraction(0), ab)
    C = (bc, Fraction(0))
    D = (C[0] + ab, C[1] + bc)
    # Verify dot(CA, CD) == 0 and |CA|^2 == |CD|^2
    ca = (A[0] - C[0], A[1] - C[1])
    cd = (D[0] - C[0], D[1] - C[1])
    require(ca[0] * cd[0] + ca[1] * cd[1] == 0, "ACD not right angle")
    require(ca[0] ** 2 + ca[1] ** 2 == cd[0] ** 2 + cd[1] ** 2, "|AC| != |CD|")
    # Line AD intersects y=0 at xK
    slope = (D[1] - A[1]) / (D[0] - A[0])
    xK = A[0] - A[1] / slope
    ck_m2 = xK - C[0]
    require(ck_m1 == ck_m2 == 20 and ke == 8 and be == 16, f"Mismatch: {ck_m1} vs {ck_m2}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "K"):
            require(vid in vm, f"MAT-09-11 SVG missing vertex {vid}")
        require(abs(_angle_deg(vm["A"], vm["B"], vm["C"]) - 90.0) < 1.0, "B not 90 deg in SVG")
        require(abs(_angle_deg(vm["A"], vm["C"], vm["D"]) - 90.0) < 1.0, "ACD not 90 deg in SVG")
        require(abs(_dist(vm["A"], vm["C"]) - _dist(vm["C"], vm["D"])) / _dist(vm["A"], vm["C"]) < 0.02, "|AC| != |CD| in SVG")
        require(_collinear(vm["B"], vm["C"], vm["K"]), "B-C-K not collinear in SVG")
        require(_collinear(vm["A"], vm["D"], vm["K"]), "A-D-K not collinear in SVG")
        ratio_ck_bc = _dist(vm["C"], vm["K"]) / _dist(vm["B"], vm["C"])
        require(abs(ratio_ck_bc - 5.0) < 0.05, f"SVG |CK|/|BC|={ratio_ck_bc:.3f} != 5")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "B")) == "12" and lbls.get(("B", "C")) == "4", f"Labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, ck_m1)
    assert_solution_grounded(q, [12, 16, 8, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "aka_aux_perp_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-12")
def verify_mat_09_12(q: dict[str, Any]) -> VerificationRecord:
    ab, bc = Fraction(24), Fraction(32)
    ac_sq = int(ab * ab + bc * bc)
    ac = Fraction(math.isqrt(ac_sq))
    require(ac * ac == ac_sq and ac == 40, "Hypotenuse check failed")

    # Method 1: AA similarity CED ~ CBA (E is midpoint of AC, DE perp AC)
    ec = ac / 2
    k = ec / bc
    de = ab * k
    cd = ac * k
    bd = bc - cd
    area_double_m1 = ec * de / 2
    area_single_m1 = ab * bd / 2
    diff_m1 = area_double_m1 - area_single_m1

    # Method 2: Reflection congruence |AD| = |CD| + Pythagoras in right triangle ABD
    # (32 - cd)^2 + 24^2 = cd^2 => 1024 - 64*cd + 576 = 0 => cd = 1600/64 = 25
    cd_m2 = (bc * bc + ab * ab) / (2 * bc)
    bd_m2 = bc - cd_m2
    area_total = ab * bc / 2
    area_single_m2 = ab * bd_m2 / 2
    area_double_m2 = (area_total - area_single_m2) / 2
    diff_m2 = area_double_m2 - area_single_m2
    require(
        de == 15 and cd == cd_m2 == 25 and bd == bd_m2 == 7
        and area_double_m1 == area_double_m2 == 150
        and area_single_m1 == area_single_m2 == 84
        and diff_m1 == diff_m2 == 66,
        f"Folding dual-method mismatch: {diff_m1} vs {diff_m2}",
    )

    res = assert_answer_matches(q, diff_m1)
    assert_solution_grounded(q, [40, 20, 15, 25, 7, 150, 84, 66])
    return VerificationRecord(q["id"], f"B{q['tier']}", "folding_congruence_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-13")
def verify_mat_09_13(q: dict[str, Any]) -> VerificationRecord:
    P = 24
    # Method 1: Exhaustive triple enumeration a <= b <= c
    all_tris = []
    acute_tris = []
    right_tris = []
    obtuse_tris = []
    for a in range(1, P):
        for b in range(a, P):
            c = P - a - b
            if c < b:
                continue
            if a + b > c:
                all_tris.append((a, b, c))
                if a * a + b * b > c * c:
                    acute_tris.append((a, b, c))
                elif a * a + b * b == c * c:
                    right_tris.append((a, b, c))
                else:
                    obtuse_tris.append((a, b, c))

    # Method 2: Independent unordered-set verification via full Cartesian scan (a, b, c)
    acute_set = {
        tuple(sorted((a, b, P - a - b)))
        for a in range(1, P)
        for b in range(1, P - a)
        if (c := P - a - b) > 0
        and a + b > c and a + c > b and b + c > a
        and a * a + b * b > c * c and a * a + c * c > b * b and b * b + c * c > a * a
    }
    require(set(acute_tris) == acute_set, "Enumeration methods disagreed")
    require(len(all_tris) == 12 and len(right_tris) == 1 and len(obtuse_tris) == 5, "Partition count mismatch")
    require(len(acute_tris) == 6, f"Expected 6 acute triangles, got {acute_tris}")
    require((2, 11, 11) in acute_set and (7, 7, 10) not in acute_set, "Key edge cases check failed")

    res = assert_answer_matches(q, len(acute_tris))
    assert_solution_grounded(q, ["(8, 8, 8)", "(7, 8, 9)", "(2, 11, 11)", "(7, 7, 10)", 6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "integer_acute_enum", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-14")
def verify_mat_09_14(q: dict[str, Any]) -> VerificationRecord:
    s1, s2, s3 = 81, 144, 351
    sum_bc_de = Fraction(66)

    # Method 1: Cumulative triangle area square roots
    a1 = s1
    a2 = s1 + s2
    a3 = s1 + s2 + s3
    r1, r2, r3 = math.isqrt(a1), math.isqrt(a2), math.isqrt(a3)
    require(r1 * r1 == a1 and r2 * r2 == a2 and r3 * r3 == a3, "Cumulative areas must be exact squares")
    g = math.gcd(math.gcd(r1, r2), r3)
    p1, p2, p3 = Fraction(r1 // g), Fraction(r2 // g), Fraction(r3 // g)
    require((p1, p2, p3) == (3, 5, 8), f"Unexpected reduced ratios {(p1, p2, p3)}")
    t = sum_bc_de / (p1 + p3)
    de = p1 * t
    fg_m1 = p2 * t
    bc = p3 * t

    # Method 2: Realize concrete triangle (base BC=48, height h=24 => total area = 576) and verify slice areas
    h_total = Fraction(2) * a3 / bc
    h1 = h_total * (de / bc)
    h2 = h_total * (fg_m1 / bc)
    require(de * h1 / 2 == s1, "Slice 1 area mismatch")
    require(fg_m1 * h2 / 2 - de * h1 / 2 == s2, "Slice 2 area mismatch")
    require(bc * h_total / 2 - fg_m1 * h2 / 2 == s3, "Slice 3 area mismatch")
    require(fg_m1 == 30 and de == 18 and bc == 48, "Computed segment lengths mismatch")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "D", "E", "F", "G"):
            require(vid in vm, f"MAT-09-14 SVG missing vertex {vid}")
        require(_parallel(vm["D"], vm["E"], vm["B"], vm["C"]), "DE not parallel to BC")
        require(_parallel(vm["F"], vm["G"], vm["B"], vm["C"]), "FG not parallel to BC")
        r_de = _dist(vm["D"], vm["E"]) / _dist(vm["B"], vm["C"])
        r_fg = _dist(vm["F"], vm["G"]) / _dist(vm["B"], vm["C"])
        require(abs(r_de - 3.0 / 8.0) < 0.02, f"SVG DE/BC={r_de:.3f} != 3/8")
        require(abs(r_fg - 5.0 / 8.0) < 0.02, f"SVG FG/BC={r_fg:.3f} != 5/8")
        lbls = _seg_labels(svg)
        require("81" in lbls.get(("D", "E"), "") and "144" in lbls.get(("F", "G"), "") and "351" in lbls.get(("B", "C"), ""), f"Labels drifted: {lbls}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, fg_m1)
    assert_solution_grounded(q, [225, 576, "3 : 5 : 8", 6, 30])
    return VerificationRecord(q["id"], f"B{q['tier']}", "layered_area_sqrt_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-09-15")
def verify_mat_09_15(q: dict[str, Any]) -> VerificationRecord:
    bh, hc = Fraction(10), Fraction(40)
    bc = bh + hc
    ah_sq = int(bh * hc)
    ah = Fraction(math.isqrt(ah_sq))
    require(ah * ah == ah_sq and ah == 20, "Altitude check failed")

    # Method 1: Exact squared lengths via AA similarity chain (HDA ~ BHA, HEA ~ AHC)
    ab_sq = bh * bh + ah * ah  # 500
    ac_sq = hc * hc + ah * ah  # 2000
    ad_sq = (ah ** 4) / ab_sq  # 160000 / 500 = 320
    ae_sq = (ah ** 4) / ac_sq  # 160000 / 2000 = 80
    area_ade_sq = ad_sq * ae_sq / 4  # 320 * 80 / 4 = 6400 = 80^2
    require(area_ade_sq.denominator == 1, "Area^2 must be integer")
    area_ade_m1 = Fraction(math.isqrt(area_ade_sq.numerator))
    require(area_ade_m1 * area_ade_m1 == area_ade_sq, "Exact square check failed")

    # Method 2: Similarity ADE ~ ACB with k = AH / BC
    area_abc = bc * ah / 2
    k = ah / bc
    area_ade_m2 = area_abc * (k * k)
    require(area_ade_m1 == area_ade_m2 == 80 and area_abc == 500, f"Area mismatch: {area_ade_m1} vs {area_ade_m2}")

    res = assert_answer_matches(q, area_ade_m1)
    assert_solution_grounded(q, [400, 20, 50, 500, 80])
    return VerificationRecord(q["id"], f"B{q['tier']}", "right_tri_sim_chain", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-16")
def verify_mat_09_16(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    # Statement I: SSA with obtuse angle 110 deg ALWAYS uniquely determines the triangle.
    # For any c=|AB|>0 and a=|BC|>c, third side b=|AC|>0 solves b^2 - 2*c*cos(110)*b + (c^2 - a^2) = 0.
    # Since cos(110) < 0 and c^2 - a^2 < 0, product of roots < 0 => ALWAYS exactly 1 positive root!
    cos110 = math.cos(math.radians(110))
    require(cos110 < 0, "cos(110) must be negative")
    s1_always_unique = True
    for c_val in range(1, 15):
        for a_val in range(c_val + 1, 25):
            # Solve b^2 - (2*c*cos110)*b + (c^2 - a^2) = 0
            B_coef = -2.0 * c_val * cos110  # > 0
            C_coef = float(c_val * c_val - a_val * a_val)  # < 0
            disc = B_coef * B_coef - 4.0 * C_coef
            r1 = (-B_coef + math.sqrt(disc)) / 2.0
            r2 = (-B_coef - math.sqrt(disc)) / 2.0
            pos_roots = [r for r in (r1, r2) if r > 1e-9]
            if len(pos_roots) != 1:
                s1_always_unique = False
    require(s1_always_unique, "Statement I obtuse SSA uniqueness failed")

    # Statement II: Equal perimeter AND equal area does NOT imply congruence.
    # Explicit counterexample: T1=(29, 29, 40) vs T2=(37, 37, 24)
    t1 = (29, 29, 40)
    t2 = (37, 37, 24)

    def _heron_sq(tri: tuple[int, int, int]) -> Fraction:
        s = Fraction(sum(tri), 2)
        return s * (s - tri[0]) * (s - tri[1]) * (s - tri[2])

    p1, p2 = sum(t1), sum(t2)
    a1_sq, a2_sq = _heron_sq(t1), _heron_sq(t2)
    require(p1 == p2 == 98 and a1_sq == a2_sq == 420 ** 2 and sorted(t1) != sorted(t2), "Statement II counterexample invalid")
    s2_always_true = False

    # Statement III: Similar triangles with equal area => k^2 = 1, k > 0 => k = 1 => SSS congruence.
    # Verify algebraically: unique positive root of k^2 = 1 is k = 1
    s3_always_true = ([k for k in (Fraction(-1), Fraction(1)) if k > 0 and k * k == 1] == [Fraction(1)])
    require((s1_always_unique, s2_always_true, s3_always_true) == (True, False, True), "Truth vector mismatch")

    res = assert_answer_matches(q, "I ve III")
    assert_solution_grounded(q, ["110", "98", "420", "k = 1", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "congruence_rigor_proof", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-17")
def verify_mat_09_17(q: dict[str, Any]) -> VerificationRecord:
    area_abc = Fraction(120)
    # AD/DB = 3/1, BE/EC = 2/3
    ad_r, db_r = Fraction(3), Fraction(1)
    be_r, ec_r = Fraction(2), Fraction(3)

    # Method 1: Grade 9 auxiliary parallel DP || BC (P on AE) + butterfly DKP ~ CKE
    dp_over_be = ad_r / (ad_r + db_r)  # 3/4
    dp_in_b = dp_over_be * be_r        # 3/2
    pk_over_ke = dp_in_b / ec_r        # (3/2)/3 = 1/2
    # Let PK = 1, KE = 2 => PE = 3; AP / PE = AD / DB = 3 => AP = 9 => AE = 12 => KE / AE = 2/12 = 1/6
    pk = pk_over_ke.numerator
    ke = pk_over_ke.denominator
    pe = pk + ke
    ap = pe * (ad_r / db_r)
    ae = ap + pe
    ke_over_ae = Fraction(ke) / ae
    area_aec = area_abc * ec_r / (be_r + ec_r)
    area_ekc_m1 = area_aec * ke_over_ae

    # Method 2: Exact rational coordinate realization (B=(0,0), C=(5,0), A=(0,48) => Area=120)
    B = (Fraction(0), Fraction(0))
    C = (Fraction(5), Fraction(0))
    A = (Fraction(0), Fraction(48))
    require((C[0] - B[0]) * A[1] / 2 == area_abc, "Coordinate triangle area mismatch")
    D = (Fraction(0), A[1] * db_r / (ad_r + db_r))  # (0, 12)
    E = (C[0] * be_r / (be_r + ec_r), Fraction(0))  # (2, 0)
    # Line AE: y = 48 - 24x; Line CD: y = 12*(1 - x/5)
    # 48 - 24x = 12 - 12x/5 => 36 = 108x/5 => x = 5/3, y = 8
    xK = Fraction(36) / (Fraction(24) - Fraction(12, 5))
    yK = Fraction(48) - Fraction(24) * xK
    require(yK == Fraction(12) * (1 - xK / 5), "Intersection K does not lie on CD")
    area_ekc_m2 = (C[0] - E[0]) * yK / 2
    require(ke_over_ae == Fraction(1, 6) and area_aec == 72 and area_ekc_m1 == area_ekc_m2 == 12, "Dual-method area mismatch")

    res = assert_answer_matches(q, area_ekc_m1)
    assert_solution_grounded(q, [Fraction(3, 2), Fraction(1, 2), Fraction(1, 6), 72, 12])
    return VerificationRecord(q["id"], f"B{q['tier']}", "aux_parallel_coord_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-09-18")
def verify_mat_09_18(q: dict[str, Any]) -> VerificationRecord:
    aa, bb, span, ac_dist = Fraction(9), Fraction(15), Fraction(32), Fraction(20)

    # Method 1: Reflection congruence + AA similarity + Thales
    ap_prime = span * aa / (aa + bb)
    pb_prime = span - ap_prime
    require(ac_dist > ap_prime, "Pole C must lie between P and B'")
    pc = ac_dist - ap_prime
    h_m1 = bb * pc / pb_prime
    # Shortest total path check
    path_sq = int(span * span + (aa + bb) ** 2)
    path_len = Fraction(math.isqrt(path_sq))
    require(path_len * path_len == path_sq and path_len == 40, "Shortest path check failed")

    # Method 2: Analytic line from reflected point A''(0, -9) to B(32, 15) evaluated at x=20
    slope = (bb - (-aa)) / span
    h_m2 = -aa + slope * ac_dist
    require(ap_prime == 12 and pb_prime == 20 and pc == 8 and h_m1 == h_m2 == 6, f"Height mismatch: {h_m1} vs {h_m2}")

    res = assert_answer_matches(q, h_m1)
    assert_solution_grounded(q, [40, 12, 20, 8, 6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reflection_thales_dual", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# Open-Ended Scenario Verifier (MAT-09-OE1)
# ---------------------------------------------------------------------------

@oe_verifier("MAT-09-OE1")
def verify_mat_09_oe1(oe: dict[str, Any]) -> VerificationRecord:
    ab, ac = Fraction(15), Fraction(20)

    # Part a: Obtuse at A with AB=15, AC=20 => 25 < BC < 35
    part_a_vals = [x for x in range(1, 50) if abs(int(ac) - int(ab)) < x < int(ab + ac) and x * x > int(ab * ab + ac * ac)]
    require(part_a_vals[0] == 26 and part_a_vals[-1] == 34 and len(part_a_vals) == 9, f"Part a mismatch: {part_a_vals}")

    # Part b: Right triangle at A => BC=25, BH=9, HC=16, AH=12
    bc_sq = int(ab * ab + ac * ac)
    bc = Fraction(math.isqrt(bc_sq))
    require(bc * bc == bc_sq and bc == 25, "Hypotenuse mismatch")
    bh = (ab * ab) / bc
    hc = (ac * ac) / bc
    ah = (ab * ac) / bc
    require(bh == 9 and hc == 16 and ah == 12 and ah * ah == bh * hc, "Part b projection/altitude mismatch")

    # Part c: AD=6, DE || BC => k=2/5, DE=10, A(ABC)=150, A(ADE)=24, lower=126
    ad = Fraction(6)
    k = ad / ab
    de = bc * k
    area_abc = ab * ac / 2
    area_ade = area_abc * (k * k)
    area_lower = area_abc - area_ade
    require(k == Fraction(2, 5) and de == 10 and area_abc == 150 and area_ade == 24 and area_lower == 126, "Part c mismatch")

    # Part d: Butterfly DME ~ CMB + independent exact rational coordinate check for M = BE cap CD
    dm_over_mc = de / bc
    band_h = ah * (1 - k)
    h_m_synth = band_h * (1 / (1 + dm_over_mc))

    # Exact coordinates: B=(0,0), C=(25,0), H=(9,0), A=(9,12)
    B = (Fraction(0), Fraction(0))
    C = (bc, Fraction(0))
    A = (bh, ah)
    D = (A[0] + k * (B[0] - A[0]), A[1] + k * (B[1] - A[1]))
    E = (A[0] + k * (C[0] - A[0]), A[1] + k * (C[1] - A[1]))
    # Intersect BE and CD
    s_be = E[1] / E[0]
    s_cd = D[1] / (D[0] - C[0])
    xM = (-s_cd * C[0]) / (s_be - s_cd)
    yM = s_be * xM
    require(xM == 11 and yM == h_m_synth == Fraction(36, 7), f"Part d mismatch: M=({xM},{yM}) vs {h_m_synth}")

    def check_svg(svg: dict[str, Any]) -> None:
        vm = _vmap(svg)
        for vid in ("A", "B", "C", "H", "D", "E", "M"):
            require(vid in vm, f"MAT-09-OE1 SVG missing vertex {vid}")
        require(abs(_angle_deg(vm["B"], vm["A"], vm["C"]) - 90.0) < 1.0, "Angle A != 90 in OE1 SVG")
        require(abs(_angle_deg(vm["A"], vm["H"], vm["C"]) - 90.0) < 1.0, "Angle AHC != 90 in OE1 SVG")
        require(_collinear(vm["B"], vm["H"], vm["C"]), "B-H-C not collinear in OE1 SVG")
        require(_parallel(vm["D"], vm["E"], vm["B"], vm["C"]), "DE not parallel to BC in OE1 SVG")
        require(_collinear(vm["B"], vm["M"], vm["E"]), "M not on BE in OE1 SVG")
        require(_collinear(vm["C"], vm["M"], vm["D"]), "M not on CD in OE1 SVG")
        r_de = _dist(vm["D"], vm["E"]) / _dist(vm["B"], vm["C"])
        require(abs(r_de - 0.4) < 0.02, f"OE1 SVG DE/BC={r_de:.3f} != 0.4")
        # Check M height above BC relative to AH
        h_ah_px = abs(vm["A"][1] - vm["H"][1])
        h_m_px = abs(vm["M"][1] - vm["H"][1])
        require(abs(h_m_px / h_ah_px - (3.0 / 7.0)) < 0.02, f"OE1 SVG h_M/AH={h_m_px / h_ah_px:.3f} != 3/7")
        lbls = _seg_labels(svg)
        require(lbls.get(("A", "D")) == "6 m" and lbls.get(("D", "B")) == "9 m", f"OE1 labels drifted: {lbls}")
        require(lbls.get(("A", "C")) == "20 m" and lbls.get(("B", "C")) == "25 m", f"OE1 labels drifted: {lbls}")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(
        oe,
        [26, 34, 9, 16, 12, 10, 150, 24, 126, r"\frac{36}{7}"],
    )
    return VerificationRecord(
        oe["id"],
        "OE",
        "truss_4part_coord_dual",
        f"a=9,b=12,c=126,d=36/7",
        "OE",
        True,
        True,
        True,
    )
