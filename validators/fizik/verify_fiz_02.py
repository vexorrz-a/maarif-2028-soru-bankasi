"""Strict independent Python verifiers for Fizik Tema 02 (FIZ-02).

Theme: Kuvvet ve Hareket I: Vektörler ve Temel Hareket
Coverage: 12 MC (FIZ-02-01 .. FIZ-02-12) + 1 ODSGM Open-Ended (FIZ-02-OE1)

Every item is independently solved using exact arithmetic (Fraction / math /
determinant solvers / brute-force domain enumeration), cross-checked against
all 5 options, SVG diagram geometry/data, and solution grounding tokens.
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


def _clean_latex_num(raw: str) -> str:
    s = raw.strip().replace("$", "")
    s = s.replace("{,}", ".").replace(",", ".")
    s = s.replace("\\text{", "{").replace("}", "}")
    s = re.sub(r"\s+", "", s)
    return s


def _extract_single_fraction(raw: str) -> Fraction:
    s = _clean_latex_num(raw)
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)", s)
    require(m is not None, f"Could not extract numeric value from option {raw!r}")
    return Fraction(m.group(1))


def _extract_speed_pair(raw: str) -> tuple[Fraction, Fraction]:
    nums = re.findall(r"\d+(?:\.\d+)?", raw.replace("{,}", ".").replace(",", "."))
    require(len(nums) == 2, f"Expected 2 numbers in option {raw!r}, got {nums}")
    return (Fraction(nums[0]), Fraction(nums[1]))


def _extract_speed_vel_dir(raw: str) -> tuple[Fraction, Fraction, str]:
    s = raw.replace("{,}", ".").replace(",", ".")
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    require(len(nums) == 2, f"Expected 2 numbers in option {raw!r}, got {nums}")
    if "batı" in raw.lower():
        direction = "batı"
    elif "doğu" in raw.lower():
        direction = "doğu"
    else:
        raise VerificationError(f"Missing direction in option {raw!r}")
    return (Fraction(nums[0]), Fraction(nums[1]), direction)


def _extract_radical_sq(raw: str) -> int:
    """Return exact squared magnitude (a^2 * b) for integer or a*sqrt(b) options."""
    s = raw.strip().replace("$", "").replace(" ", "")
    m_int = re.fullmatch(r"(\d+)", s)
    if m_int:
        v = int(m_int.group(1))
        return v * v
    m_sqrt = re.fullmatch(r"(\d*)\\sqrt\{(\d+)\}", s)
    if m_sqrt:
        coeff = int(m_sqrt.group(1)) if m_sqrt.group(1) else 1
        rad = int(m_sqrt.group(2))
        return coeff * coeff * rad
    raise VerificationError(f"Cannot parse radical/int magnitude from {raw!r}")


def _extract_roman_set(raw: str) -> frozenset[str]:
    low = raw.lower()
    found = re.findall(r"\b(IV|III|II|I|V)\b", raw)
    require(len(found) >= 1, f"No roman numerals found in {raw!r}")
    if "yalnız" in low:
        require(len(found) == 1, f"Expected single item after 'Yalnız' in {raw!r}")
    return frozenset(found)


def _line_from_svg(svg: dict[str, Any], label: str) -> dict[str, Any]:
    matches = [ln for ln in svg.get("lines", []) if ln.get("label") == label]
    require(len(matches) == 1, f"Expected exactly 1 SVG line labeled {label!r}, got {len(matches)}")
    return matches[0]


def _vertex_from_svg(svg: dict[str, Any], vid: str) -> tuple[float, float]:
    matches = [v for v in svg.get("vertices", []) if v.get("id") == vid]
    require(len(matches) == 1, f"Expected exactly 1 vertex {vid!r}, got {len(matches)}")
    return (float(matches[0]["x"]), float(matches[0]["y"]))


# ---------------------------------------------------------------------------
# TIER 1 (FIZ-02-01 .. FIZ-02-02)
# ---------------------------------------------------------------------------

@mc_verifier("FIZ-02-01")
def verify_fiz_02_01(q: dict[str, Any]) -> VerificationRecord:
    ground_truth = {
        "Yer değiştirme": ("Vektörel", "m"),
        "Ortalama sürat": ("Skaler", "m/s"),
        "Kuvvet": ("Vektörel", "N"),
        "Alınan yol": ("Skaler", "m"),
        "Ağırlık": ("Vektörel", "N"),
    }
    rows = q["table"]["rows"]
    require(len(rows) == 5, f"{q['id']}: expected 5 table rows, got {len(rows)}")
    valid_rows = []
    for roman, name, cls_label, unit in rows:
        require(name in ground_truth, f"{q['id']}: unknown quantity {name!r}")
        if (cls_label, unit) == ground_truth[name]:
            valid_rows.append(roman)
    expected = frozenset(valid_rows)
    require(expected == frozenset({"I", "III", "IV"}), f"{q['id']}: unexpected valid rows {expected}")
    res = assert_answer_matches(q, ("set", expected), extractor=lambda s: ("set", _extract_roman_set(s)))
    assert_solution_grounded(q, ["vektörel", "skaler", "I, III ve IV", "\\text{N}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "si_vector_matrix", res, q["answer"], False, True, True)


@mc_verifier("FIZ-02-02")
def verify_fiz_02_02(q: dict[str, Any]) -> VerificationRecord:
    # Properties: (short_range, strength_rank_descending)
    forces = {
        "K": (True, 1),   # Güçlü nükleer
        "L": (False, 2),  # Elektromanyetik
        "M": (True, 3),   # Zayıf nükleer
        "N": (False, 4),  # Kütle çekim
    }
    short_range = sorted([k for k, (is_sr, _) in forces.items() if is_sr])
    strength_order = [k for k, _ in sorted(forces.items(), key=lambda kv: kv[1][1])]
    target = (tuple(short_range), tuple(strength_order))
    require(target == (("K", "M"), ("K", "L", "M", "N")), f"{q['id']}: unexpected {target}")

    def extract_force_spec(raw: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
        s = raw.replace("$", "")
        parts = s.split(";")
        require(len(parts) == 2, f"Expected ';' separator in {raw!r}")
        sr_letters = tuple(sorted(re.findall(r"\b([KLMN])\b", parts[0])))
        ord_letters = tuple(re.findall(r"\b([KLMN])\b", parts[1]))
        require(len(sr_letters) == 2 and len(ord_letters) == 4, f"Bad force spec {raw!r}")
        return (sr_letters, ord_letters)

    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if extract_force_spec(q["options"][k]) == target]
    require(matches == [q["answer"]], f"{q['id']}: matched {matches}, expected [{q['answer']}]")
    assert_solution_grounded(q, ["güçlü nükleer", "elektromanyetik", "zayıf nükleer", "kütle çekim", "K > L > M > N"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fundamental_force_order", "KM;K>L>M>N", q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# TIER 2 (FIZ-02-03 .. FIZ-02-07)
# ---------------------------------------------------------------------------

@mc_verifier("FIZ-02-03")
def verify_fiz_02_03(q: dict[str, Any]) -> VerificationRecord:
    expected_vecs = {
        "K": (Fraction(4), Fraction(3)),
        "L": (Fraction(3), Fraction(-1)),
        "M": (Fraction(0), Fraction(-4)),
        "N": (Fraction(-1), Fraction(4)),
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        for lbl, exp_v in expected_vecs.items():
            ln = _line_from_svg(svg, lbl)
            require(ln.get("arrow") is True, f"Vector {lbl} must have arrow=True")
            dx = Fraction(int(ln["x2"]) - int(ln["x1"]))
            dy = Fraction(int(ln["y2"]) - int(ln["y1"]))
            require((dx, dy) == exp_v, f"SVG vector {lbl}={(dx, dy)} != {exp_v}")
            require(svg["xMin"] <= min(ln["x1"], ln["x2"]) and max(ln["x1"], ln["x2"]) <= svg["xMax"], f"{lbl} x out of bounds")
            require(svg["yMin"] <= min(ln["y1"], ln["y2"]) and max(ln["y1"], ln["y2"]) <= svg["yMax"], f"{lbl} y out of bounds")

    assert_svg_synced(q, check_svg)

    K, L, M, N = expected_vecs["K"], expected_vecs["L"], expected_vecs["M"], expected_vecs["N"]
    rx = K[0] + L[0] - Fraction(1, 2) * M[0] + N[0]
    ry = K[1] + L[1] - Fraction(1, 2) * M[1] + N[1]
    r_sq = rx * rx + ry * ry
    require(rx == 6 and ry == 8 and r_sq == 100, f"Expected R=(6,8), got {(rx, ry)}")
    mag = int(math.isqrt(int(r_sq)))
    require(mag * mag == r_sq, "Non-integer magnitude")

    assert_unique_options(q)
    # Cross-check exact squared magnitudes across all 5 options so radicals cannot collide
    sq_map = {k: _extract_radical_sq(q["options"][k]) for k in ("A", "B", "C", "D", "E")}
    require(len(set(sq_map.values())) == 5, f"Duplicate squared magnitudes: {sq_map}")
    matches = [k for k, v in sq_map.items() if v == int(r_sq)]
    require(matches == [q["answer"]], f"{q['id']}: expected [{q['answer']}], matched {matches}")
    assert_solution_grounded(q, ["(4, 3)", "(3, -1)", "(0, -4)", "(-1, 4)", "(0, 2)", "10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grid_vector_components", f"|R|={mag}", q["answer"], True, True, True)


@mc_verifier("FIZ-02-04")
def verify_fiz_02_04(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    t_vals = [Fraction(s) for s in q["table"]["headers"][1:]]
    x_vals = [Fraction(s) for s in rows[0][1:]]
    require(len(t_vals) == len(x_vals) == 5, "Expected 5 time-position samples")
    require(all(t_vals[i] < t_vals[i + 1] for i in range(4)), "Times must be strictly increasing")

    total_dist = sum(abs(x_vals[i + 1] - x_vals[i]) for i in range(4))
    net_disp = x_vals[-1] - x_vals[0]
    total_time = t_vals[-1] - t_vals[0]
    v_speed = total_dist / total_time
    v_vel = abs(net_disp) / total_time
    require(total_dist == 128 and net_disp == 32 and total_time == 20, "Table mismatch")
    require(v_speed == Fraction(32, 5) and v_vel == Fraction(8, 5), "Unexpected speeds")

    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if _extract_speed_pair(q["options"][k]) == (v_speed, v_vel)]
    require(matches == [q["answer"]], f"{q['id']}: matched {matches}, expected [{q['answer']}]")
    assert_solution_grounded(q, ["48", "32", "128", "20", "6{,}4", "1{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_speed_velocity", "6.4,1.6", q["answer"], False, True, True)


@mc_verifier("FIZ-02-05")
def verify_fiz_02_05(q: dict[str, Any]) -> VerificationRecord:
    # Exact check of vector triangle KLM with MH perpendicular to KH and angle MLH = 60 deg
    f1, f2, f3 = 14, 16, 20

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "triangleGeom", "Expected triangleGeom")
        K = _vertex_from_svg(svg, "K")
        L = _vertex_from_svg(svg, "L")
        H = _vertex_from_svg(svg, "H")
        M = _vertex_from_svg(svg, "M")
        kl = math.hypot(L[0] - K[0], L[1] - K[1])
        lm = math.hypot(M[0] - L[0], M[1] - L[1])
        lh = math.hypot(H[0] - L[0], H[1] - L[1])
        mh = math.hypot(M[0] - H[0], M[1] - H[1])
        km = math.hypot(M[0] - K[0], M[1] - K[1])
        require(abs(kl / lm - f1 / f2) < 0.01, f"SVG |KL|/|LM| drift: {kl/lm:.4f} vs {f1/f2:.4f}")
        require(abs(lh / lm - 0.5) < 0.01, f"SVG cos(60) drift: {lh/lm:.4f}")
        require(abs(mh / lm - math.sqrt(3) / 2) < 0.01, f"SVG sin(60) drift: {mh/lm:.4f}")
        require(abs(km / kl - 26 / f1) < 0.01, f"SVG |KM|/|KL| drift: {km/kl:.4f}")
        # Right angle at H: dot(L-H, M-H) == 0
        dot_h = (L[0] - H[0]) * (M[0] - H[0]) + (L[1] - H[1]) * (M[1] - H[1])
        require(abs(dot_h) < 1.0, f"SVG right angle drift dot={dot_h}")
        # Verify angle arc label
        arcs = svg.get("angleArcs", [])
        require(any(a.get("label") == "60°" for a in arcs), "Missing 60° angle arc label")
        # Verify segment labels carry force values
        seg_labels = " ".join(s.get("label", "") for s in svg.get("segments", []))
        require("14" in seg_labels and "16" in seg_labels, f"SVG labels missing 14/16: {seg_labels!r}")

    assert_svg_synced(q, check_svg)

    # Exact algebraic calculation: F_y = c_y * sqrt(3)
    f2x = Fraction(f2, 2)        # 8
    f2y_coeff = Fraction(f2, 2)  # 8 * sqrt(3)
    r12_x = Fraction(f1) + f2x   # 22
    r12_sq = r12_x * r12_x + 3 * f2y_coeff * f2y_coeff  # 484 + 192 = 676 = 26^2
    require(r12_sq == 26 * 26, f"Expected R12^2=676, got {r12_sq}")

    rx = r12_x - Fraction(f3)    # 22 - 20 = 2
    r_sq = rx * rx + 3 * f2y_coeff * f2y_coeff          # 4 + 192 = 196 = 14^2
    require(r_sq == 14 * 14, f"Expected R^2=196, got {r_sq}")
    r_mag = int(math.isqrt(int(r_sq)))

    # Numeric cross-check with floating trig
    fx_num = f1 + f2 * math.cos(math.radians(60)) - f3
    fy_num = f2 * math.sin(math.radians(60))
    require(math.isclose(math.hypot(fx_num, fy_num), r_mag, rel_tol=1e-9), "Trig cross-check failed")

    assert_unique_options(q)
    sq_map = {k: _extract_radical_sq(q["options"][k]) for k in ("A", "B", "C", "D", "E")}
    require(len(set(sq_map.values())) == 5, f"Duplicate options: {sq_map}")
    matches = [k for k, v in sq_map.items() if v == int(r_sq)]
    require(matches == [q["answer"]], f"{q['id']}: matched {matches}, expected [{q['answer']}]")
    assert_solution_grounded(q, ["8\\sqrt{3}", "22", "26", "196", "14"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "force_triangle_60deg", f"|R|={r_mag} N", q["answer"], True, True, True)


@mc_verifier("FIZ-02-06")
def verify_fiz_02_06(q: dict[str, Any]) -> VerificationRecord:
    x_a, x_b, x_c = Fraction(0), Fraction(720), Fraction(-360)
    v1, v2, t_bek = Fraction(24), Fraction(18), Fraction(30)
    d1 = abs(x_b - x_a)
    d2 = abs(x_c - x_b)
    t1 = d1 / v1
    t2 = d2 / v2
    t_tot = t1 + t_bek + t2
    s_tot = d1 + d2
    disp = x_c - x_a
    v_speed = s_tot / t_tot
    v_vel_mag = abs(disp) / t_tot
    direction = "batı" if disp < 0 else "doğu"
    require(t_tot == 120 and s_tot == 1800 and disp == -360, "Kinematics mismatch")
    require(v_speed == 15 and v_vel_mag == 3 and direction == "batı", "Speed/velocity mismatch")

    assert_unique_options(q)
    matches = [k for k in ("A", "B", "C", "D", "E") if _extract_speed_vel_dir(q["options"][k]) == (v_speed, v_vel_mag, direction)]
    require(matches == [q["answer"]], f"{q['id']}: matched {matches}, expected [{q['answer']}]")
    assert_solution_grounded(q, ["1080", "120", "1800", "15", "-360", "3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multi_stage_delivery", "15;3(batı)", q["answer"], False, True, True)


@mc_verifier("FIZ-02-07")
def verify_fiz_02_07(q: dict[str, Any]) -> VerificationRecord:
    events = {
        1: {"force": "strong", "short_range": True, "field_non_contact": True, "rank": 1},
        2: {"force": "em", "short_range": False, "field_non_contact": True, "rank": 2},
        3: {"force": "weak", "short_range": True, "field_non_contact": True, "rank": 3},
        4: {"force": "gravity", "short_range": False, "field_non_contact": True, "rank": 4},
    }
    s1 = events[1]["short_range"] and events[3]["short_range"]
    s2 = events[2]["force"] == "em"
    s3 = all(e["field_non_contact"] for e in events.values())
    s4 = events[4]["rank"] < events[3]["rank"]  # smaller rank means stronger
    truth = {"I": s1, "II": s2, "III": s3, "IV": s4}
    expected = frozenset(k for k, v in truth.items() if v)
    require(expected == frozenset({"I", "II", "III"}), f"{q['id']}: unexpected truth {truth}")

    res = assert_answer_matches(q, ("set", expected), extractor=lambda s: ("set", _extract_roman_set(s)))
    assert_solution_grounded(q, ["güçlü nükleer", "elektromanyetik", "zayıf nükleer", "kütle çekim", "en zayıf"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fundamental_force_claims", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# TIER 3 (FIZ-02-08 .. FIZ-02-12)
# ---------------------------------------------------------------------------

@mc_verifier("FIZ-02-08")
def verify_fiz_02_08(q: dict[str, Any]) -> VerificationRecord:
    expected_pts = [[0, 12], [4, 36], [8, 36], [12, 0], [16, -24], [20, 0]]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = svg.get("polylines", [])
        require(len(pls) == 1, f"Expected 1 polyline, got {len(pls)}")
        require(pls[0]["points"] == expected_pts, f"SVG polyline drift: {pls[0]['points']} != {expected_pts}")
        require(svg["xMin"] == 0 and svg["xMax"] == 20, "x-axis bounds drifted")
        require(svg["yMin"] == -24 and svg["yMax"] == 36, "y-axis bounds drifted")

    assert_svg_synced(q, check_svg)

    segs = []
    for i in range(len(expected_pts) - 1):
        t0, x0 = Fraction(expected_pts[i][0]), Fraction(expected_pts[i][1])
        t1, x1 = Fraction(expected_pts[i + 1][0]), Fraction(expected_pts[i + 1][1])
        dt = t1 - t0
        dx = x1 - x0
        segs.append((t0, t1, dx, dx / dt))

    # Claim I: direction change at t = 12 s? Must flip sign between [8,12] and [12,16]
    v_before_12 = next(v for t0, t1, _, v in segs if t1 == 12)
    v_after_12 = next(v for t0, t1, _, v in segs if t0 == 12)
    claim_1 = (v_before_12 * v_after_12) < 0

    # Claim II: v_speed / |v_ort| == 9 over [0, 20]
    total_dist = sum(abs(dx) for _, _, dx, _ in segs)
    net_disp = Fraction(expected_pts[-1][1] - expected_pts[0][1])
    total_t = Fraction(expected_pts[-1][0] - expected_pts[0][0])
    v_speed = total_dist / total_t
    v_ort_mag = abs(net_disp) / total_t
    claim_2 = (v_speed / v_ort_mag) == 9

    # Claim III: max speed occurs in [8, 12] and equals 9 m/s
    max_speed = max(abs(v) for _, _, _, v in segs)
    max_seg = [s for s in segs if abs(s[3]) == max_speed]
    claim_3 = len(max_seg) == 1 and max_seg[0][0] == 8 and max_seg[0][1] == 12 and max_speed == 9

    # Claim IV: |dx(0-20)| is 48 m smaller than distance in [8, 16]
    dist_8_16 = sum(abs(dx) for t0, t1, dx, _ in segs if t0 >= 8 and t1 <= 16)
    claim_4 = (dist_8_16 - abs(net_disp)) == 48

    require(total_dist == 108 and net_disp == -12 and v_speed == Fraction(27, 5) and v_ort_mag == Fraction(3, 5), "Kinematics drift")
    expected = frozenset(k for k, ok in [("I", claim_1), ("II", claim_2), ("III", claim_3), ("IV", claim_4)] if ok)
    require(expected == frozenset({"II", "III", "IV"}), f"Unexpected truth set {expected}")

    res = assert_answer_matches(q, ("set", expected), extractor=lambda s: ("set", _extract_roman_set(s)))
    assert_solution_grounded(q, ["108", "5{,}4", "0{,}6", "-9", "60", "48"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "xt_graph_synthesis", res, q["answer"], True, True, True)


@mc_verifier("FIZ-02-09")
def verify_fiz_02_09(q: dict[str, Any]) -> VerificationRecord:
    f1, f2 = 8, 15
    # Exact triangle inequality for zero resultant with integer x
    lo, hi = abs(f1 - f2), f1 + f2
    # At 120 deg: R12^2 = f1^2 + f2^2 - f1*f2
    r12_120_sq = f1 * f1 + f2 * f2 - f1 * f2
    r12_120 = int(math.isqrt(r12_120_sq))
    require(r12_120 * r12_120 == r12_120_sq == 169, "120 deg resultant must be exact 13")

    # Brute-force all integer x in [1, 40] satisfying both conditions
    candidates = [x for x in range(1, 41) if (lo <= x <= hi) and abs(r12_120 - x) == 7]
    # Also verify eliminated root exists (trap check!)
    raw_roots = [x for x in range(1, 41) if abs(r12_120 - x) == 7]
    require(raw_roots == [6, 20], f"Expected raw roots [6, 20], got {raw_roots}")
    require(candidates == [20], f"Expected unique valid root [20], got {candidates}")
    x_val = candidates[0]

    # At 90 deg: max resultant with F3 free
    r12_90_sq = f1 * f1 + f2 * f2
    r12_90 = int(math.isqrt(r12_90_sq))
    require(r12_90 * r12_90 == r12_90_sq == 289, "90 deg resultant must be exact 17")
    r_max = r12_90 + x_val
    require(r_max == 37, f"Expected R_max=37, got {r_max}")

    res = assert_answer_matches(q, r_max, extractor=_extract_single_fraction)
    assert_solution_grounded(q, ["7 \\le x \\le 23", "13", "6", "20", "17", "37"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "force_minmax_filter", f"x={x_val},Rmax={res}", q["answer"], False, True, True)


@mc_verifier("FIZ-02-10")
def verify_fiz_02_10(q: dict[str, Any]) -> VerificationRecord:
    def pos_k(t: Fraction) -> Fraction:
        if t <= 10:
            return Fraction(12) * t
        if t <= 14:
            return Fraction(120)
        return Fraction(120) + Fraction(10) * (t - 14)

    def pos_l(t: Fraction) -> Fraction:
        if t <= 8:
            return Fraction(360) - Fraction(15) * t
        if t <= 14:
            return Fraction(240) + Fraction(10) * (t - 8)
        return Fraction(300) - Fraction(20) * (t - 14)

    # Check breakpoints and find exact crossing time over piecewise intervals
    breakpoints = [Fraction(0), Fraction(8), Fraction(10), Fraction(14), Fraction(40)]
    crossings = []
    for i in range(len(breakpoints) - 1):
        a, b = breakpoints[i], breakpoints[i + 1]
        ga = pos_l(a) - pos_k(a)
        gb = pos_l(b) - pos_k(b)
        require(ga != 0 or a == 0, "Unexpected boundary crossing")
        if ga > 0 and gb <= 0:
            # Linear inside [a, b]
            rate = ((pos_l(b) - pos_l(a)) - (pos_k(b) - pos_k(a))) / (b - a)
            t_star = a - ga / rate
            crossings.append(t_star)

    require(crossings == [Fraction(20)], f"Expected unique crossing at t=20, got {crossings}")
    t_star = crossings[0]
    require(pos_k(t_star) == pos_l(t_star) == Fraction(180), "Positions do not match at t*")

    # Integrate path length cleanly across segment breakpoints
    pts_k = [Fraction(0), Fraction(10), Fraction(14), t_star]
    pts_l = [Fraction(0), Fraction(8), Fraction(14), t_star]
    s_k = sum(abs(pos_k(pts_k[i + 1]) - pos_k(pts_k[i])) for i in range(len(pts_k) - 1))
    s_l = sum(abs(pos_l(pts_l[i + 1]) - pos_l(pts_l[i])) for i in range(len(pts_l) - 1))
    vs_k = s_k / t_star
    vs_l = s_l / t_star
    diff = vs_l - vs_k
    require(s_k == 180 and s_l == 300 and vs_k == 9 and vs_l == 15 and diff == 6, "Speed diff mismatch")

    res = assert_answer_matches(q, diff, extractor=_extract_single_fraction)
    assert_solution_grounded(q, ["240", "300", "180", "20", "9", "15", "6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_body_meeting_sim", f"t*={t_star},diff={res}", q["answer"], False, True, True)


@mc_verifier("FIZ-02-11")
def verify_fiz_02_11(q: dict[str, Any]) -> VerificationRecord:
    expected_composites = {
        "P = K+L": (Fraction(3), Fraction(4)),
        "Q = K-M": (Fraction(2), Fraction(2)),
        "S = L+2M": (Fraction(2), Fraction(1)),
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        for lbl, exp_v in expected_composites.items():
            ln = _line_from_svg(svg, lbl)
            require(ln.get("arrow") is True, f"Composite vector {lbl} must have arrow=True")
            dx = Fraction(int(ln["x2"]) - int(ln["x1"]))
            dy = Fraction(int(ln["y2"]) - int(ln["y1"]))
            require((dx, dy) == exp_v, f"SVG vector {lbl}={(dx, dy)} != {exp_v}")

    assert_svg_synced(q, check_svg)

    # Solve 3x3 system A * [K, L, M] = [P, Q, S] via exact determinant (Cramer's rule)
    # Rows: [1, 1, 0], [1, 0, -1], [0, 1, 2]
    det_a = 1 * (0 * 2 - (-1) * 1) - 1 * (1 * 2 - (-1) * 0) + 0
    require(det_a == -1, f"System matrix must be invertible with det=-1, got {det_a}")

    P = expected_composites["P = K+L"]
    Q = expected_composites["Q = K-M"]
    S = expected_composites["S = L+2M"]

    def solve_coord(p: Fraction, qv: Fraction, s: Fraction) -> tuple[Fraction, Fraction, Fraction]:
        # Invert:
        # P - Q = L + M -> M = S - (P - Q) = S - P + Q
        m_val = s - p + qv
        k_val = qv + m_val
        l_val = p - k_val
        require(k_val + l_val == p and k_val - m_val == qv and l_val + 2 * m_val == s, "Residual != 0")
        return (k_val, l_val, m_val)

    kx, lx, mx = solve_coord(P[0], Q[0], S[0])
    ky, ly, my = solve_coord(P[1], Q[1], S[1])
    require((kx, ky) == (3, 1) and (lx, ly) == (0, 3) and (mx, my) == (1, -1), "Solved vectors mismatch")

    sum_x = kx + lx + mx
    sum_y = ky + ly + my
    # Dual cross-check via identity Q + S == K + L + M
    require((sum_x, sum_y) == (Q[0] + S[0], Q[1] + S[1]) == (4, 3), "Sum identity mismatch")
    mag_sq = sum_x * sum_x + sum_y * sum_y
    require(mag_sq == 25, f"Expected |K+L+M|^2=25, got {mag_sq}")

    assert_unique_options(q)
    sq_map = {k: _extract_radical_sq(q["options"][k]) for k in ("A", "B", "C", "D", "E")}
    require(len(set(sq_map.values())) == 5, f"Duplicate options: {sq_map}")
    matches = [k for k, v in sq_map.items() if v == int(mag_sq)]
    require(matches == [q["answer"]], f"{q['id']}: matched {matches}, expected [{q['answer']}]")
    assert_solution_grounded(q, ["(3, 4)", "(2, 2)", "(2, 1)", "(1, -1)", "(3, 1)", "(0, 3)", "(4, 3)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_vector_system_3x3", "|K+L+M|=5", q["answer"], True, True, True)


@mc_verifier("FIZ-02-12")
def verify_fiz_02_12(q: dict[str, Any]) -> VerificationRecord:
    d1, v1 = Fraction(160), Fraction(8)
    d2, v2 = Fraction(120), Fraction(8)
    t_bek = Fraction(5)
    d3, v3 = Fraction(70), Fraction(7)

    x_d = d1 - d3  # 90
    y_d = d2       # 120
    t1, t2, t3 = d1 / v1, d2 / v2, d3 / v3
    t_tot = t1 + t2 + t_bek + t3
    s_tot = d1 + d2 + d3
    disp_sq = x_d * x_d + y_d * y_d
    disp = Fraction(int(math.isqrt(int(disp_sq))))
    require(disp * disp == disp_sq == 22500 and disp == 150, "Displacement mismatch")

    v_speed = s_tot / t_tot
    v_ort = disp / t_tot
    claim_1 = (v_speed == 7 and v_ort == 3)

    # Claim II: cos=0.6, sin=0.8 -> 53 deg
    claim_2 = (x_d / disp == Fraction(3, 5)) and (y_d / disp == Fraction(4, 5))

    # Claim III: without 5 s rest, |v_ort| stays 3?
    v_ort_no_rest = disp / (t_tot - t_bek)
    claim_3 = (v_ort_no_rest == 3)

    # Claim IV: return D -> A at 5 m/s
    v_ret = Fraction(5)
    t_ret = disp / v_ret
    s_closed = s_tot + disp
    t_closed = t_tot + t_ret
    v_s_closed = s_closed / t_closed
    claim_4 = (v_s_closed == Fraction(25, 4)) and (Fraction(0) / t_closed == 0)

    require(t_tot == 50 and s_tot == 350 and t_closed == 80 and s_closed == 500, "Totals mismatch")
    expected = frozenset(k for k, ok in [("I", claim_1), ("II", claim_2), ("III", claim_3), ("IV", claim_4)] if ok)
    require(expected == frozenset({"I", "II", "IV"}), f"Unexpected truth set {expected}")

    res = assert_answer_matches(q, ("set", expected), extractor=lambda s: ("set", _extract_roman_set(s)))
    assert_solution_grounded(q, ["350", "150", "50", "0{,}6", "0{,}8", "53", "6{,}25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "polygon_route_synthesis", res, q["answer"], False, True, True)


# ---------------------------------------------------------------------------
# OPEN-ENDED (FIZ-02-OE1)
# ---------------------------------------------------------------------------

@oe_verifier("FIZ-02-OE1")
def verify_fiz_02_oe1(oe: dict[str, Any]) -> VerificationRecord:
    ab, bc = 700, 800
    t1, t_bek, t2 = 35, 15, 50
    v_ret = 13

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "triangleGeom", "Expected triangleGeom for OE1")
        A = _vertex_from_svg(svg, "A")
        B = _vertex_from_svg(svg, "B")
        H = _vertex_from_svg(svg, "H")
        C = _vertex_from_svg(svg, "C")
        d_ab = math.hypot(B[0] - A[0], B[1] - A[1])
        d_bc = math.hypot(C[0] - B[0], C[1] - B[1])
        d_bh = math.hypot(H[0] - B[0], H[1] - B[1])
        d_ch = math.hypot(C[0] - H[0], C[1] - H[1])
        d_ac = math.hypot(C[0] - A[0], C[1] - A[1])
        require(abs(d_ab / d_bc - ab / bc) < 0.01, f"OE SVG |AB|/|BC| drift: {d_ab/d_bc:.4f}")
        require(abs(d_bh / d_bc - 0.5) < 0.01, f"OE SVG cos(60) drift: {d_bh/d_bc:.4f}")
        require(abs(d_ch / d_bc - math.sqrt(3) / 2) < 0.01, f"OE SVG sin(60) drift: {d_ch/d_bc:.4f}")
        require(abs(d_ac / d_ab - 1300 / ab) < 0.01, f"OE SVG |AC|/|AB| drift: {d_ac/d_ab:.4f}")
        dot_h = (B[0] - H[0]) * (C[0] - H[0]) + (B[1] - H[1]) * (C[1] - H[1])
        require(abs(dot_h) < 1.0, f"OE SVG right angle drift dot={dot_h}")
        seg_labels = " ".join(s.get("label", "") for s in svg.get("segments", []))
        require("700" in seg_labels and "800" in seg_labels, "OE SVG labels missing 700/800")

    assert_svg_synced(oe, check_svg)

    # Part (a) exact calculation
    bh = Fraction(bc, 2)        # 400
    ch_coeff = Fraction(bc, 2)  # 400 * sqrt(3)
    ah = Fraction(ab) + bh      # 1100
    ac_sq = ah * ah + 3 * ch_coeff * ch_coeff  # 1210000 + 480000 = 1690000
    ac = int(math.isqrt(int(ac_sq)))
    require(ac * ac == ac_sq and ac == 1300, f"Expected AC=1300, got {ac}")

    # Part (b)
    t_tot = Fraction(t1 + t_bek + t2)  # 100
    s_tot = Fraction(ab + bc)          # 1500
    v_speed = s_tot / t_tot            # 15
    v_ort = Fraction(ac) / t_tot       # 13
    require(t_tot == 100 and s_tot == 1500 and v_speed == 15 and v_ort == 13, "Part b mismatch")

    # Part (c) closed route
    t_ret = Fraction(ac, v_ret)        # 100
    t_closed = t_tot + t_ret           # 200
    s_closed = s_tot + Fraction(ac)    # 2800
    v_s_closed = s_closed / t_closed   # 14
    require(t_ret == 100 and t_closed == 200 and s_closed == 2800 and v_s_closed == 14, "Part c mismatch")

    # Check sampleSolution mentions all verified tokens including part (d) fundamental forces
    assert_open_ended_valid(
        oe,
        [
            "400",
            "400\\sqrt{3}",
            "1100",
            "1300",
            "100",
            "1500",
            "15",
            "13",
            "200",
            "2800",
            "14",
            "kütle çekim",
            "elektromanyetik",
            "0\\text{ N}",
        ],
    )
    require(len(oe["sampleSolution"].strip()) >= 220, "OE sampleSolution below 220 chars")
    require(oe["totalPoints"] in (10, 12), f"OE totalPoints must be 10 or 12, got {oe['totalPoints']}")
    return VerificationRecord(oe["id"], "OE", "uav_route_and_forces_oe", "AC=1300,vs=15/14,F=0", "12p", True, True, True)
