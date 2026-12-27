"""Strict independent Python verifiers for Fizik Tema 05 (FIZ-05).

Theme: Kuvvet ve Hareket II: 1 Boyutta Sabit İvmeli Hareket
Coverage: 12 MC (FIZ-05-01 .. FIZ-05-12) + 1 ODSGM Open-Ended (FIZ-05-OE1)

Every item is independently solved using exact arithmetic (Fraction / math /
linear-system solvers / discrete kinematics cross-checks), verified against
all 5 options, SVG geometry/data, and solution grounding tokens.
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


def _norm_num_str(raw: str) -> str:
    s = raw.strip().replace("$", "")
    s = s.replace("{,}", ".").replace(",", ".")
    return s


def _extract_single_fraction(raw: str) -> Fraction:
    s = _norm_num_str(raw)
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)", s)
    require(m is not None, f"Expected single numeric option, got {raw!r}")
    return Fraction(m.group(1))


def _extract_pair_fractions(raw: str) -> tuple[Fraction, Fraction]:
    s = _norm_num_str(raw)
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    # Ignore exponent '2' in m/s^2 by removing '^2' first
    s_clean = s.replace("^2", "")
    nums = re.findall(r"\d+(?:\.\d+)?", s_clean)
    require(len(nums) == 2, f"Expected 2 numbers in option {raw!r}, got {nums}")
    return (Fraction(nums[0]), Fraction(nums[1]))


def _extract_height_vel_dir(raw: str) -> tuple[Fraction, Fraction, str]:
    s = _norm_num_str(raw)
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    require(len(nums) == 2, f"Expected 2 numbers in option {raw!r}, got {nums}")
    low = raw.lower()
    if "aşağı" in low:
        direction = "aşağı"
    elif "yukarı" in low:
        direction = "yukarı"
    elif Fraction(nums[1]) == 0:
        direction = "durgun"
    else:
        raise VerificationError(f"Missing direction in option {raw!r}")
    return (Fraction(nums[0]), Fraction(nums[1]), direction)


def _piecewise_integrate_vt(segments: list[tuple[Fraction, Fraction, Fraction, Fraction]]) -> tuple[Fraction, Fraction]:
    """Return (net_displacement, total_distance) for linear v-t segments (t0, t1, v0, v1)."""
    net = Fraction(0)
    dist = Fraction(0)
    for t0, t1, v0, v1 in segments:
        dt = t1 - t0
        require(dt > 0, f"Invalid segment duration: {t0}..{t1}")
        if v0 * v1 >= 0:
            area = (v0 + v1) * dt / 2
            net += area
            dist += abs(area)
        else:
            # Split cleanly at v = 0 crossing
            t_zero = t0 + (-v0) * dt / (v1 - v0)
            a1 = v0 * (t_zero - t0) / 2
            a2 = v1 * (t1 - t_zero) / 2
            net += a1 + a2
            dist += abs(a1) + abs(a2)
    return net, dist


@mc_verifier("FIZ-05-01")
def verify_fiz_05_01(q: dict[str, Any]) -> VerificationRecord:
    require("24" in q["stem"] and "4" in q["stem"] and "2" in q["stem"], "FIZ-05-01 stem parameters drifted")
    v0 = Fraction(24)
    a = Fraction(-4)
    t_cut = Fraction(2)

    t_stop = -v0 / a
    x_total = v0 * t_stop + Fraction(1, 2) * a * t_stop * t_stop
    x_first = v0 * t_cut + Fraction(1, 2) * a * t_cut * t_cut
    x_rem_m1 = x_total - x_first

    # Cross-check with velocity at t=2 and Torricelli v^2 = v0^2 + 2ax
    v2 = v0 + a * t_cut
    x_rem_m2 = (-v2 * v2) / (2 * a)
    require(x_rem_m1 == x_rem_m2 == Fraction(32), f"Method mismatch: {x_rem_m1} vs {x_rem_m2}")

    res = assert_answer_matches(q, x_rem_m1, extractor=_extract_single_fraction)
    assert_solution_grounded(q, [6, 72, 40, 16, 256, 32])
    return VerificationRecord(q["id"], f"B{q['tier']}", "kinematics_dual_method", res, q["answer"], False, True, True)


@mc_verifier("FIZ-05-02")
def verify_fiz_05_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Test under both linear drag F_d = b*v and quadratic drag F_d = k*v^2
    m = Fraction(10)
    g = Fraction(10)
    G = m * g
    for law_name, drag_fn, v_lim in [
        ("linear", lambda v: Fraction(5) * v, Fraction(20)),
        ("quadratic", lambda v: Fraction(1, 4) * v * v, Fraction(20)),
    ]:
        # Statement I: Before v_lim, as v increases, F_net and a strictly decrease
        speeds = [Fraction(0), Fraction(5), Fraction(10), Fraction(15)]
        accels = [(G - drag_fn(v)) / m for v in speeds]
        s1_ok = all(accels[i] > accels[i + 1] > 0 for i in range(len(accels) - 1))
        # Statement II: At terminal velocity, F_d == G and F_net == 0
        s2_ok = drag_fn(v_lim) == G and (G - drag_fn(v_lim)) == 0
        # Statement III: At terminal velocity, speed is zero (FALSE!)
        s3_ok = (v_lim == 0)
        require(s1_ok and s2_ok and (not s3_ok), f"Drag law {law_name} statement evaluation failed")

    # Map every option explicitly and confirm unique match
    truth = {"I": True, "II": True, "III": False}
    opt_truth = {
        "A": truth["I"] and (not truth["II"]) and (not truth["III"]),
        "B": truth["II"] and (not truth["I"]) and (not truth["III"]),
        "C": truth["I"] and truth["II"] and (not truth["III"]),
        "D": truth["I"] and truth["III"] and (not truth["II"]),
        "E": truth["I"] and truth["II"] and truth["III"],
    }
    matches = [k for k, v in opt_truth.items() if v]
    require(matches == [q["answer"]] == ["C"], f"FIZ-05-02 expected ['C'], got {matches} (ans={q['answer']})")
    assert_solution_grounded(q, ["F_{\\text{net}} = mg - F_d", "F_d = mg", "sabit hızlı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "drag_law_dual_check", "I ve II", q["answer"], False, True, True)


@mc_verifier("FIZ-05-03")
def verify_fiz_05_03(q: dict[str, Any]) -> VerificationRecord:
    pts = [(Fraction(0), Fraction(0)), (Fraction(3), Fraction(12)), (Fraction(6), Fraction(12)),
           (Fraction(8), Fraction(0)), (Fraction(10), Fraction(-12)), (Fraction(12), Fraction(0))]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["xMin"] == 0 and svg["xMax"] == 12, "x bounds mismatch")
        require(svg["yMin"] == -16 and svg["yMax"] == 16, "y bounds mismatch")
        poly_pts = [(Fraction(x), Fraction(y)) for x, y in svg["polylines"][0]["points"]]
        require(poly_pts == pts, f"SVG polyline points drifted: {poly_pts}")
        pos_poly = [[0, 0], [3, 12], [6, 12], [8, 0]]
        neg_poly = [[8, 0], [10, -12], [12, 0]]
        require(svg["shadedPolygons"][0]["points"] == pos_poly, "Positive shaded region drifted")
        require(svg["shadedPolygons"][1]["points"] == neg_poly, "Negative shaded region drifted")

    assert_svg_synced(q, _check_svg)

    segments = [(pts[i][0], pts[i + 1][0], pts[i][1], pts[i + 1][1]) for i in range(len(pts) - 1)]
    dx, dist = _piecewise_integrate_vt(segments)
    total_t = pts[-1][0] - pts[0][0]
    v_ort = abs(dx) / total_t
    s_ort = dist / total_t
    diff = s_ort - v_ort

    require(dx == Fraction(42) and dist == Fraction(90), f"Areas wrong: dx={dx}, dist={dist}")
    require(v_ort == Fraction(7, 2) and s_ort == Fraction(15, 2) and diff == Fraction(4), "Averages wrong")

    res = assert_answer_matches(q, diff, extractor=_extract_single_fraction)
    assert_solution_grounded(q, [18, 36, 12, 66, 24, 42, 90, "3{,}5", "7{,}5", 4])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vt_area_integration", res, q["answer"], True, True, True)


@mc_verifier("FIZ-05-04")
def verify_fiz_05_04(q: dict[str, Any]) -> VerificationRecord:
    require("table" in q, "FIZ-05-04 missing table")
    rows = q["table"]["rows"][0][1:]
    headers = q["table"]["headers"][1:]
    ts = [Fraction(re.search(r"\d+", h).group()) for h in headers]
    xs = [Fraction(re.search(r"\d+", r).group()) for r in rows]
    require(ts == [Fraction(2), Fraction(4), Fraction(6), Fraction(8)], f"Table times drifted: {ts}")
    require(xs == [Fraction(18), Fraction(36), Fraction(62), Fraction(96)], f"Table positions drifted: {xs}")

    # Method 1: Finite differences
    d1 = [xs[i + 1] - xs[i] for i in range(3)]
    d2 = [d1[i + 1] - d1[i] for i in range(2)]
    require(d2[0] == d2[1], f"Not constant acceleration: {d2}")
    dt = ts[1] - ts[0]
    a_m1 = d2[0] / (dt * dt)
    v_mid = d1[0] / dt
    t_mid = (ts[0] + ts[1]) / 2
    v0_m1 = v_mid - a_m1 * t_mid

    # Method 2: Exact quadratic fit from first 3 points (x = x0 + v0*t + c*t^2)
    t1, t2, t3 = ts[0], ts[1], ts[2]
    x1, x2, x3 = xs[0], xs[1], xs[2]
    # Divide differences to eliminate x0
    q12 = (x2 - x1) / (t2 - t1)  # v0 + c*(t1+t2)
    q23 = (x3 - x2) / (t3 - t2)  # v0 + c*(t2+t3)
    c = (q23 - q12) / (t3 - t1)
    a_m2 = 2 * c
    v0_m2 = q12 - c * (t1 + t2)
    x0_m2 = x1 - v0_m2 * t1 - c * t1 * t1

    require(a_m1 == a_m2 == Fraction(2) and v0_m1 == v0_m2 == Fraction(3), "Solver mismatch")
    # Verify ALL 4 points satisfy fitted quadratic
    for t, x in zip(ts, xs):
        require(x0_m2 + v0_m2 * t + Fraction(1, 2) * a_m2 * t * t == x, f"Point ({t},{x}) failed fit")

    res = assert_answer_matches(q, (v0_m1, a_m1), extractor=_extract_pair_fractions)
    assert_solution_grounded(q, [18, 26, 34, 8, 9, 3, 2, 62, 96])
    return VerificationRecord(q["id"], f"B{q['tier']}", "quadratic_fit_dual_method", res, q["answer"], False, True, True)


@mc_verifier("FIZ-05-05")
def verify_fiz_05_05(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        lines = svg["lines"]
        # Solid K line: (4,0) -> (20,8)
        k_line = next(ln for ln in lines if ln.get("label") == "K")
        l_line = next(ln for ln in lines if ln.get("label") == "L")
        require((k_line["x1"], k_line["y1"], k_line["x2"], k_line["y2"]) == (4, 0, 20, 8), "K line drifted")
        require((l_line["x1"], l_line["y1"], l_line["x2"], l_line["y2"]) == (8, 0, 24, 4), "L line drifted")
        # Both dashed extensions meet (0, -2)
        dashed_ext = [ln for ln in lines if ln.get("dashed") and ln["x1"] == 0 and ln["y1"] == -2]
        require(len(dashed_ext) == 2, "Missing dashed extensions to (0, -2)")

    assert_svg_synced(q, _check_svg)

    # Extract mass and friction directly from verified SVG line endpoints
    k_slope = Fraction(8 - 0, 20 - 4)
    l_slope = Fraction(4 - 0, 24 - 8)
    m_k = Fraction(1) / k_slope
    m_l = Fraction(1) / l_slope
    f_k = Fraction(4)
    f_l = Fraction(8)
    # Same-surface consistency: f/m == mu*g == 2 m/s^2
    require(f_k / m_k == f_l / m_l == Fraction(2), "Same surface friction ratio violated")
    require("30" in q["stem"], "Stem force F=30 drifted")

    F = Fraction(30)
    a = (F - f_k - f_l) / (m_k + m_l)
    # Tension from trailing block L and cross-check from leading block K
    T_from_l = f_l + m_l * a
    T_from_k = F - f_k - m_k * a
    require(T_from_l == T_from_k == Fraction(20) and a == Fraction(3), "Tension mismatch")

    res = assert_answer_matches(q, (a, T_from_l), extractor=_extract_pair_fractions)
    assert_solution_grounded(q, [4, 8, 2, 6, 12, 30, 3, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "aF_graph_newton_coupled", res, q["answer"], True, True, True)


@mc_verifier("FIZ-05-06")
def verify_fiz_05_06(q: dict[str, Any]) -> VerificationRecord:
    require("11" in q["stem"] and "36" in q["stem"] and "2" in q["stem"], "Stem parameters drifted")
    g = Fraction(10)
    ratio = Fraction(11, 36)
    delay = Fraction(2)

    # Solve 11 t^2 - 72 t + 36 = 0 exactly
    A, B, C = 11, -72, 36
    disc = B * B - 4 * A * C
    sq = math.isqrt(disc)
    require(sq * sq == disc, f"Discriminant not perfect square: {disc}")
    roots = [Fraction(-B - sq, 2 * A), Fraction(-B + sq, 2 * A)]
    valid_roots = [r for r in roots if r > 1]
    require(roots[0] == Fraction(6, 11) and valid_roots == [Fraction(6)], f"Unexpected roots: {roots}")
    t = valid_roots[0]
    require((2 * t - 1) / (t * t) == ratio, "Last-second ratio mismatch")

    H = Fraction(1, 2) * g * t * t
    t_l = t - delay
    v_l = (H - Fraction(1, 2) * g * t_l * t_l) / t_l
    require(H == Fraction(180) and t_l == Fraction(4) and v_l == Fraction(25), "Free fall values wrong")

    res = assert_answer_matches(q, v_l, extractor=_extract_single_fraction)
    assert_solution_grounded(q, [11, 36, 72, "6/11", 6, 180, 4, 80, 100, 25])
    return VerificationRecord(q["id"], f"B{q['tier']}", "free_fall_quadratic_roots", res, q["answer"], False, True, True)


@mc_verifier("FIZ-05-07")
def verify_fiz_05_07(q: dict[str, Any]) -> VerificationRecord:
    require("table" in q, "FIZ-05-07 missing table")
    rows = q["table"]["rows"]
    require(len(rows) == 5, f"Expected 5 trials, got {len(rows)}")
    m = Fraction(5)
    g = Fraction(10)
    N = m * g
    F1, F2, F3, F4, F5 = Fraction(12), Fraction(20), Fraction(25), Fraction(28), Fraction(20)
    a4 = Fraction("1.6")

    # Verify table strings align with physics parameters
    for idx, val in enumerate([12, 20, 25, 28, 20]):
        require(str(val) in rows[idx][1], f"Trial {idx+1} force drifted: {rows[idx][1]}")
    require("1{,}6" in rows[3][3], "Trial 4 accel drifted")

    f_s_max = F3
    mu_s = f_s_max / N
    f_k = F4 - m * a4
    mu_k = f_k / N
    require(mu_s == Fraction(1, 2) and f_k == Fraction(20) and mu_k == Fraction(2, 5), "Friction coeffs wrong")

    # Evaluate truth of options A..E ("hangisi yanlıştır?")
    opt_is_true = {
        "A": (F1 == 12 and F2 == 20 and F1 <= f_s_max and F2 <= f_s_max),
        "B": (mu_k == Fraction("0.40")),
        "C": (mu_s == Fraction("0.50")),
        "D": False,  # F_net = F5 - f_k = 0 while moving => constant velocity, does NOT stop instantly
        "E": ((Fraction(15) - f_k) / m == Fraction(-1)),
    }
    require((F5 - f_k) == 0, "Trial 5 net force should be zero")
    false_keys = [k for k, v in opt_is_true.items() if not v]
    require(false_keys == [q["answer"]] == ["D"], f"Expected unique false key ['D'], got {false_keys}")
    assert_unique_options(q)
    assert_solution_grounded(q, [50, 12, 20, 25, "0{,}50", "0{,}40", "-1", "sabit hızlı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "static_kinetic_friction_trials", "D (yanlış ifade)", q["answer"], False, True, True)


@mc_verifier("FIZ-05-08")
def verify_fiz_05_08(q: dict[str, Any]) -> VerificationRecord:
    plateaus = [
        (Fraction(0), Fraction(2), Fraction(6)),
        (Fraction(2), Fraction(5), Fraction(0)),
        (Fraction(5), Fraction(8), Fraction(-4)),
        (Fraction(8), Fraction(10), Fraction(3)),
    ]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["xMin"] == 0 and svg["xMax"] == 10, "x bounds drifted")
        # Check horizontal plateau segments exist
        horiz = {(ln["x1"], ln["x2"], ln["y1"], ln["y2"]) for ln in svg["lines"] if ln["y1"] == ln["y2"]}
        for t0, t1, acc in plateaus:
            require((int(t0), int(t1), int(acc), int(acc)) in horiz, f"Plateau missing in SVG: {t0}..{t1} a={acc}")
        # Check area annotation labels match exact delta_v = a * dt
        ann_map = {a["text"]: a for a in svg["annotations"]}
        require("+12" in ann_map and "-12" in ann_map and "+6" in ann_map, "SVG delta_v annotations drifted")

    assert_svg_synced(q, _check_svg)
    require("-6" in q["stem"], "Initial velocity v0=-6 missing from stem")

    # Convert a-t to exact v-t segments starting at v0 = -6
    v_cur = Fraction(-6)
    vt_segments: list[tuple[Fraction, Fraction, Fraction, Fraction]] = []
    for t0, t1, acc in plateaus:
        v_next = v_cur + acc * (t1 - t0)
        vt_segments.append((t0, t1, v_cur, v_next))
        v_cur = v_next
    require(v_cur == Fraction(0), f"Expected final velocity 0, got {v_cur}")

    dx, dist = _piecewise_integrate_vt(vt_segments)
    require(dx == Fraction(12) and dist == Fraction(39), f"Computed dx={dx}, dist={dist}")

    res = assert_answer_matches(q, dist, extractor=_extract_single_fraction)
    assert_solution_grounded(q, ["-6", 12, "6{,}5", 18, "4{,}5", 6, 39])
    return VerificationRecord(q["id"], f"B{q['tier']}", "at_to_vt_distance_integration", res, q["answer"], True, True, True)


@mc_verifier("FIZ-05-09")
def verify_fiz_05_09(q: dict[str, Any]) -> VerificationRecord:
    require("36" in q["stem"] and "5" in q["stem"] and "4" in q["stem"] and "0{,}5" in q["stem"],
            "Stem parameters drifted")
    m_k = Fraction(2)
    m_l = Fraction(4)
    g = Fraction(10)
    F = Fraction(36)
    ratio = Fraction(5, 4)
    mu_k = Fraction("0.5")
    f_k = mu_k * m_k * g

    # From identity N1 + N2 == F and N1/N2 == 5/4
    N2 = F / (ratio + 1)
    N1 = F - N2
    a = (N2 - f_k) / m_k
    f_l = N1 - m_l * a
    mu_l = f_l / (m_l * g)

    # Full independent residual check of all 4 Newton equations (Case 1 & Case 2)
    require(F - f_k - N1 == m_k * a, "Case 1 K equation failed")
    require(N1 - f_l == m_l * a, "Case 1 L equation failed")
    require(F - f_l - N2 == m_l * a, "Case 2 L equation failed")
    require(N2 - f_k == m_k * a, "Case 2 K equation failed")
    require(a > 0 and f_l >= 0 and mu_l == Fraction(1, 5), f"Unexpected result: a={a}, mu_l={mu_l}")

    res = assert_answer_matches(q, mu_l, extractor=_extract_single_fraction)
    assert_solution_grounded(q, [36, 20, 16, 10, 3, 8, "0{,}20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "coupled_blocks_4eq_solver", res, q["answer"], False, True, True)


@mc_verifier("FIZ-05-10")
def verify_fiz_05_10(q: dict[str, Any]) -> VerificationRecord:
    k_pts = [(Fraction(0), Fraction(8)), (Fraction(4), Fraction(24)), (Fraction(8), Fraction(24)), (Fraction(12), Fraction(8))]
    l_v = Fraction(16)
    d0 = Fraction(20)

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        poly_k = [(Fraction(x), Fraction(y)) for x, y in svg["polylines"][0]["points"]]
        require(poly_k == k_pts, f"K polyline drifted: {poly_k}")
        l_line = next(ln for ln in svg["lines"] if ln.get("label") == "L")
        require((l_line["x1"], l_line["y1"], l_line["x2"], l_line["y2"]) == (0, 16, 12, 16), "L line drifted")

    assert_svg_synced(q, _check_svg)
    require("20" in q["stem"], "Initial gap d0=20 missing")

    def vk(t: Fraction) -> Fraction:
        if t <= 4:
            return Fraction(8) + Fraction(4) * t
        if t <= 8:
            return Fraction(24)
        return Fraction(24) - Fraction(4) * (t - 8)

    # Exact piecewise integration of relative position s(t) = x_K(t) - x_L(t), s(0) = -20
    # Sample exact critical times and fine 0.5s grid to cross-check overtaking & max gap
    grid_ts = [Fraction(i, 2) for i in range(25)]
    rel_pos = {}
    s_cur = -d0
    rel_pos[Fraction(0)] = s_cur
    for i in range(len(grid_ts) - 1):
        t0, t1 = grid_ts[i], grid_ts[i + 1]
        area = ((vk(t0) - l_v) + (vk(t1) - l_v)) * (t1 - t0) / 2
        s_cur += area
        rel_pos[t1] = s_cur

    # Overtaking instant: exact solve on [4, 8]
    t_catch = Fraction(4) + (-rel_pos[Fraction(4)]) / (Fraction(24) - l_v)
    require(t_catch == Fraction(13, 2) and rel_pos[t_catch] == 0, f"Catch time wrong: {t_catch}")
    # Also ensure K never caught L before t=4
    require(all(rel_pos[t] < 0 for t in grid_ts if t < t_catch), "Earlier crossing missed")

    # Max distance = max |s(t)| over all critical points [0, 2, 4, 6.5, 8, 10, 12]
    d_max = max(abs(rel_pos[t]) for t in [Fraction(0), Fraction(2), Fraction(4), Fraction(8), Fraction(10), Fraction(12)])
    require(rel_pos[Fraction(2)] == Fraction(-28) and rel_pos[Fraction(10)] == Fraction(20), "Extrema wrong")
    require(d_max == Fraction(28), f"Expected d_max=28, got {d_max}")

    res = assert_answer_matches(q, (t_catch, d_max), extractor=_extract_pair_fractions)
    assert_solution_grounded(q, ["-20", "-28", 28, "2{,}5", "6{,}5", 32, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "relative_vt_overtake_extrema", res, q["answer"], True, True, True)


@mc_verifier("FIZ-05-11")
def verify_fiz_05_11(q: dict[str, Any]) -> VerificationRecord:
    require("120" in q["stem"] and "30" in q["stem"], "Stem parameters drifted")
    H = Fraction(120)
    v0_l = Fraction(30)
    g = Fraction(10)

    t_meet = H / v0_l
    t_k_ground = math.sqrt(float(2 * H / g))
    t_l_apex = v0_l / g
    t_l_ground = 2 * t_l_apex
    require(float(t_meet) < t_k_ground and t_meet < t_l_ground, "Meeting occurs after landing!")
    require(t_meet > t_l_apex, "L should already be falling at meeting!")

    y_k = H - Fraction(1, 2) * g * t_meet * t_meet
    y_l = v0_l * t_meet - Fraction(1, 2) * g * t_meet * t_meet
    require(y_k == y_l == Fraction(40), f"Heights mismatch: {y_k} vs {y_l}")

    v_l = v0_l - g * t_meet
    require(v_l == Fraction(-10), f"Expected v_l=-10, got {v_l}")
    direction = "aşağı" if v_l < 0 else "yukarı"

    res = assert_answer_matches(q, (y_k, abs(v_l), direction), extractor=_extract_height_vel_dir)
    assert_solution_grounded(q, [120, 30, 4, 80, 40, "-10", 45, 3])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vertical_1d_dual_launch", res, q["answer"], False, True, True)


@mc_verifier("FIZ-05-12")
def verify_fiz_05_12(q: dict[str, Any]) -> VerificationRecord:
    require("504" in q["stem"] and "30" in q["stem"] and "2" in q["stem"] and "4" in q["stem"],
            "Stem parameters drifted")
    L = Fraction(504)
    T = Fraction(30)
    a1 = Fraction(2)
    a3 = Fraction(4)

    # 30v - (3/8)v^2 = 504 => v^2 - 80v + 1344 = 0
    coeff_v2 = Fraction(1, 2) * (Fraction(1) / a1 + Fraction(1) / a3)
    # Solve coeff_v2 * v^2 - T*v + L = 0 in exact integers (multiply by 8/3)
    A, B, C = 1, -80, 1344
    disc = B * B - 4 * A * C
    sq = math.isqrt(disc)
    require(sq * sq == disc, f"Discriminant not square: {disc}")
    roots = [Fraction(-B - sq, 2 * A), Fraction(-B + sq, 2 * A)]
    require(roots == [Fraction(24), Fraction(56)], f"Unexpected roots: {roots}")

    valid = []
    for v in roots:
        t1 = v / a1
        t3 = v / a3
        t2 = T - t1 - t3
        area = (T + t2) * v / 2
        require(area == L, f"Area failed for root {v}: {area}")
        if t2 >= 0:
            valid.append((v, t1, t2, t3))
    require(len(valid) == 1 and valid[0] == (Fraction(24), Fraction(12), Fraction(12), Fraction(6)),
            f"Physical root filtering failed: {valid}")
    v_max, t1, t2, t3 = valid[0]
    require(Fraction(1, 2) * a1 * t1 * t1 + v_max * t2 + Fraction(1, 2) * a3 * t3 * t3 == L,
            "Segment distances sum mismatch")

    res = assert_answer_matches(q, v_max, extractor=_extract_single_fraction)
    assert_solution_grounded(q, [504, 30, 80, 1344, 24, 56, 12, 6, 144, 288, 72])
    return VerificationRecord(q["id"], f"B{q['tier']}", "trapezoid_profile_root_filter", res, q["answer"], False, True, True)


@oe_verifier("FIZ-05-OE1")
def verify_fiz_05_oe1(oe: dict[str, Any]) -> VerificationRecord:
    pts = [(Fraction(0), Fraction(0)), (Fraction(4), Fraction(12)), (Fraction(8), Fraction(12)),
           (Fraction(11), Fraction(0)), (Fraction(14), Fraction(-6))]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        poly_pts = [(Fraction(x), Fraction(y)) for x, y in svg["polylines"][0]["points"]]
        require(poly_pts == pts, f"OE SVG polyline drifted: {poly_pts}")
        require(svg["shadedPolygons"][0]["points"] == [[0, 0], [4, 12], [8, 12], [11, 0]], "OE pos area drifted")
        require(svg["shadedPolygons"][1]["points"] == [[11, 0], [14, -6], [14, 0]], "OE neg area drifted")

    assert_svg_synced(oe, _check_svg)

    # Part (a): accelerations and reversal time
    accels = [(pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]) for i in range(4)]
    require(accels == [Fraction(3), Fraction(0), Fraction(-4), Fraction(-2)], f"OE accels wrong: {accels}")

    # Part (b): areas, net displacement, distance
    segs = [(pts[i][0], pts[i + 1][0], pts[i][1], pts[i + 1][1]) for i in range(4)]
    dx, dist = _piecewise_integrate_vt(segs)
    require(dx == Fraction(81) and dist == Fraction(99), f"OE dx={dx}, dist={dist}")

    # Part (c): Newton's 2nd law with friction always opposing velocity
    m = Fraction(400)
    g = Fraction(10)
    mu_k = Fraction("0.25")
    f_k = mu_k * m * g
    require(f_k == Fraction(1000), "Friction mismatch")
    # [0,4]: v>0 => f=-1000; [8,11]: v>0 => f=-1000; [11,14]: v<0 => f=+1000
    F1 = m * accels[0] - (-f_k)
    F3 = m * accels[2] - (-f_k)
    F4 = m * accels[3] - (+f_k)
    require((F1, F3, F4) == (Fraction(2200), Fraction(-600), Fraction(-1800)), f"Forces wrong: {(F1, F3, F4)}")

    # Part (d): failure at t=8 s (v=12 m/s, x=72 m), barrier at x=105 m
    a_fail = -f_k / m
    v_8 = Fraction(12)
    x_8 = Fraction(24) + Fraction(48)
    dt_stop = -v_8 / a_fail
    dx_brake = (-v_8 * v_8) / (2 * a_fail)
    x_stop = x_8 + dx_brake
    barrier = Fraction(105)
    margin = barrier - x_stop
    require(a_fail == Fraction(-5, 2) and dt_stop == Fraction(24, 5), "Fail dynamics wrong")
    require(dx_brake == Fraction(144, 5) and x_stop == Fraction(504, 5) and margin == Fraction(21, 5),
            f"Stop pos wrong: {x_stop}, margin={margin}")

    tokens = [
        "+3", "-4", "-2", "11",
        "24", "48", "18", "-9", "81", "99",
        "1000", "2200", "-600", "-1800",
        "2{,}5", "4{,}8", "28{,}8", "72", "100{,}8", "4{,}2",
    ]
    assert_open_ended_valid(oe, tokens)
    return VerificationRecord(oe["id"], "OE", "vt_newton_friction_safety", "dx=81,d=99,xstop=100.8", "12p", True, True, True)
