"""Strict independent Python verifiers for Fizik Tema 06 (FIZ-06).

Covers 100% of MC items (FIZ-06-01 .. FIZ-06-12) and ODSGM open-ended scenario
(FIZ-06-OE1) with exact Fraction arithmetic, SI unit checks, physical threshold
checks, dual-method cross-checks, SVG synchronization, and solution grounding.
"""

from __future__ import annotations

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


def _parse_tr_fraction(token: str) -> Fraction:
    s = token.replace("{,}", ".").replace(",", ".").strip()
    return Fraction(s)


def _extract_single_number(opt: str) -> Fraction:
    cleaned = opt.replace("$", "").strip()
    m = re.fullmatch(r"([+-]?\d+(?:,\d+|\.\d+)?)", cleaned)
    require(m is not None, f"Could not parse single number from {opt!r}")
    return _parse_tr_fraction(m.group(1))


def _extract_tr_pair(opt: str) -> tuple[Fraction, Fraction]:
    """Parse '(16, 1,2)' or '(1/2, 3/4)' or '(12, 64)' into exact Fraction pair."""
    s = opt.strip()
    require(s.startswith("(") and s.endswith(")"), f"Expected tuple in {opt!r}")
    inner = s[1:-1].strip()
    # Match two numbers allowing Turkish decimal comma inside each number (no space after decimal comma)
    m = re.fullmatch(
        r"([+-]?\d+(?:/\d+|,\d+|\.\d+)?)\s*,\s+([+-]?\d+(?:/\d+|,\d+|\.\d+)?)",
        inner,
    )
    require(m is not None, f"Could not parse pair from {opt!r}")
    return (_parse_tr_fraction(m.group(1)), _parse_tr_fraction(m.group(2)))


def _extract_triple(opt: str) -> tuple[Fraction, Fraction, Fraction]:
    s = opt.strip()
    require(s.startswith("(") and s.endswith(")"), f"Expected triple in {opt!r}")
    parts = [p.strip() for p in s[1:-1].split(",")]
    require(len(parts) == 3, f"Expected 3 elements in {opt!r}")
    return tuple(_parse_tr_fraction(p) for p in parts)  # type: ignore[return-value]


def _polygon_area_from_points(pts: list[list[float | int]]) -> Fraction:
    """Signed area between piecewise-linear polyline and x-axis (trapezoid rule)."""
    total = Fraction(0)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx = Fraction(str(x2)) - Fraction(str(x1))
        avg_y = (Fraction(str(y1)) + Fraction(str(y2))) / 2
        total += dx * avg_y
    return total


def _segment_eval(pts: list[list[float | int]], x_target: Fraction) -> Fraction:
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        fx1, fy1 = Fraction(str(x1)), Fraction(str(y1))
        fx2, fy2 = Fraction(str(x2)), Fraction(str(y2))
        if fx1 <= x_target <= fx2:
            if fx2 == fx1:
                return fy1
            t = (x_target - fx1) / (fx2 - fx1)
            return fy1 + t * (fy2 - fy1)
    raise AssertionError(f"x={x_target} outside polyline domain")


@mc_verifier("FIZ-06-01")
def verify_fiz_06_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    m = Fraction(4)
    g = Fraction(10)
    F = Fraction(25)
    cos37 = Fraction(4, 5)
    sin37 = Fraction(3, 5)
    dx = Fraction(8)
    mu_k = Fraction(1, 5)

    fx = F * cos37
    fy = F * sin37
    normal = m * g - fy
    require(normal > 0, "FIZ-06-01: block loses contact with ground")
    fk = mu_k * normal
    w_f_pull = fx * dx
    w_friction = -fk * dx
    w_net = w_f_pull + w_friction
    # Cross-check via net horizontal force
    require(w_net == (fx - fk) * dx, "FIZ-06-01: work-force cross-check failed")
    require((w_f_pull, w_friction, w_net) == (160, -40, 120), "FIZ-06-01: unexpected values")

    res = assert_answer_matches(q, (w_f_pull, w_friction, w_net), extractor=_extract_triple)
    assert_solution_grounded(q, ["20", "15", "25", "160", "-40", "120"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "work_vector_components", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-02")
def verify_fiz_06_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    for marker in ("I.", "II.", "III.", "IV."):
        require(marker in q["stem"], f"FIZ-06-02: missing statement {marker}")

    # I: constant velocity on rough floor -> W_net=0, W_f=-f*dx != 0 => W_motor=+f*dx > 0 -> False
    fk, dx = Fraction(10), Fraction(5)
    w_motor = fk * dx
    w_net = w_motor - fk * dx
    s1 = (w_net == 0) and (w_motor == 0)

    # II: m -> m/2, v -> 2v => KE' = (1/2)*(m/2)*(2v)^2 = 2*KE -> True
    m0, v0 = Fraction(4), Fraction(3)
    ke0 = Fraction(1, 2) * m0 * v0 * v0
    ke1 = Fraction(1, 2) * (m0 / 2) * (2 * v0) ** 2
    s2 = (ke1 / ke0) == 2

    # III: equal m*g*h, shorter time -> higher useful power -> True
    w_lift = Fraction(1000)
    s3 = (w_lift / Fraction(5)) > (w_lift / Fraction(10))

    # IV: higher input power does NOT guarantee higher efficiency -> counterexample!
    eta_high_p = Fraction(400, 1000)  # 40%
    eta_low_p = Fraction(450, 500)    # 90%
    s4 = not (eta_low_p > eta_high_p)

    require((s1, s2, s3, s4) == (False, True, True, False), "FIZ-06-02: truth vector mismatch")
    res = assert_answer_matches(q, "II ve III")
    assert_solution_grounded(q, ["2E_k", "W_f", "II", "III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "concept_counterexample_eval", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-03")
def verify_fiz_06_03(q: dict[str, Any]) -> VerificationRecord:
    expected_pts = [[0, 12], [4, 20], [7, 20], [9, 0], [11, -20], [14, -20]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-06-03: expected coordinatePlot")
        pts = svg["polylines"][0]["points"]
        require(pts == expected_pts, f"FIZ-06-03: SVG polyline drift: {pts}")
        require(svg["xLabel"] == "x (m)" and svg["yLabel"] == "F (N)", "FIZ-06-03: axis label drift")

    assert_svg_synced(q, _check_svg)

    m = Fraction(2)
    pts = q["svgSpec"]["polylines"][0]["points"]
    # Evaluate cumulative work at every vertex and verify zero crossing at x=9
    require(_segment_eval(pts, Fraction(9)) == 0, "FIZ-06-03: zero crossing not at x=9")
    pos_pts = [[0, 12], [4, 20], [7, 20], [9, 0]]
    neg_pts = [[9, 0], [11, -20], [14, -20]]
    w_pos = _polygon_area_from_points(pos_pts)
    w_neg = _polygon_area_from_points(neg_pts)
    # Cross-check full integral directly
    w_full = _polygon_area_from_points(pts)
    require(w_pos + w_neg == w_full, "FIZ-06-03: signed area mismatch")
    require(w_pos == 144 and w_neg == -80 and w_full == 64, "FIZ-06-03: expected exact works 144, -80, 64")

    v_max_sq = Fraction(2) * w_pos / m
    v_max = math.isqrt(int(v_max_sq))
    require(v_max * v_max == int(v_max_sq) and v_max == 12, "FIZ-06-03: v_max must be exact integer 12")

    res = assert_answer_matches(q, (Fraction(v_max), w_full), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["64", "60", "20", "144", "12", "-80"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fx_area_work_energy", res, q["answer"], True, True, True)


@mc_verifier("FIZ-06-04")
def verify_fiz_06_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    rows = q["table"]["rows"]
    require(len(rows) == 3, "FIZ-06-04: expected 3 table rows")
    g = Fraction(10)

    etas: dict[str, Fraction] = {}
    p_useful: dict[str, Fraction] = {}
    losses_j: dict[str, Fraction] = {}
    for row in rows:
        name = row[0]
        m = Fraction(row[1])
        h = Fraction(row[2])
        t = Fraction(row[3])
        p_in = Fraction(row[4])
        w = m * g * h
        p_u = w / t
        eta = p_u / p_in
        p_useful[name] = p_u
        etas[name] = eta
        losses_j[name] = (p_in - p_u) * t

    require(etas == {"X": Fraction(3, 4), "Y": Fraction(3, 5), "Z": Fraction(4, 5)}, f"FIZ-06-04: etas={etas}")
    require(p_useful["Y"] > p_useful["Z"] > p_useful["X"], "FIZ-06-04: useful power decoupling broken")
    ranked = " > ".join(sorted(etas, key=lambda k: etas[k], reverse=True))
    loss_y_kj = losses_j["Y"] / 1000
    require(ranked == "Z > X > Y" and loss_y_kj == 12, "FIZ-06-04: ranking/loss mismatch")

    expected = f"{ranked}; {int(loss_y_kj)} kJ"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["900", "1200", "1000", "Z > X > Y", "12"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_crane_power_eff", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-05")
def verify_fiz_06_05(q: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["Kömür", "Doğal Gaz", "Rüzgâr", "Hidroelektrik"]
    expected_eff = [36, 60, 45, 90]
    expected_co2 = [0, 50, 98, 96]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "FIZ-06-05: expected groupedBarChart")
        require(svg["categories"] == expected_cats, "FIZ-06-05: category drift")
        require(svg["unit"] == "(%)", "FIZ-06-05: unit must be (%)")
        require(svg["series"][0]["values"] == expected_eff, "FIZ-06-05: efficiency series drift")
        require(svg["series"][1]["values"] == expected_co2, "FIZ-06-05: CO2 series drift")

    assert_svg_synced(q, _check_svg)

    e_out = Fraction(180)  # MWh
    eff_wind = Fraction(q["svgSpec"]["series"][0]["values"][2], 100)
    eff_hydro = Fraction(q["svgSpec"]["series"][0]["values"][3], 100)
    red_gas = Fraction(q["svgSpec"]["series"][1]["values"][1], 100)

    e_in_wind = e_out / eff_wind
    e_in_hydro = e_out / eff_hydro
    primary_diff = e_in_wind - e_in_hydro
    # 1000 g CO2 / kWh = 1 ton CO2 / MWh
    coal_co2_ton = e_out * Fraction(1)
    avoided_co2 = coal_co2_ton * red_gas

    require((e_in_wind, e_in_hydro, primary_diff, avoided_co2) == (400, 200, 200, 90), "FIZ-06-05: value mismatch")
    res = assert_answer_matches(q, (primary_diff, avoided_co2), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["400", "200", "180", "90"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grouped_bar_eff_co2", res, q["answer"], True, True, True)


@mc_verifier("FIZ-06-06")
def verify_fiz_06_06(q: dict[str, Any]) -> VerificationRecord:
    k = Fraction(400)
    g = Fraction(10)
    x1, m1, d1 = Fraction(1, 5), Fraction(1), Fraction(2)
    e1 = Fraction(1, 2) * k * x1 * x1
    mu_k = e1 / (m1 * g * d1)
    require(e1 == 8 and mu_k == Fraction(2, 5), "FIZ-06-06: calibration mismatch")

    x2, m2, length = Fraction(2, 5), Fraction(2), Fraction(5, 2)
    e2 = Fraction(1, 2) * k * x2 * x2
    w_f2 = mu_k * m2 * g * length
    require(e2 > w_f2, "FIZ-06-06: block fails to clear rough region")
    e_rem = e2 - w_f2
    h = e_rem / (m2 * g)
    # Cross-check by ratio scaling (e2/e1 = 4)
    require(e2 == 4 * e1 and e_rem == 12 and h == Fraction(3, 5), "FIZ-06-06: h mismatch")

    res = assert_answer_matches(q, h, extractor=_extract_single_number)
    assert_solution_grounded(q, ["0{,}4", "32", "20", "12", "0{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "spring_friction_ramp", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-07")
def verify_fiz_06_07(q: dict[str, Any]) -> VerificationRecord:
    m = Fraction(2)
    g = Fraction(10)
    v0 = Fraction(12)
    h1 = Fraction(4)
    sin37 = Fraction(3, 5)
    cos37 = Fraction(4, 5)

    ek0 = Fraction(1, 2) * m * v0 * v0
    ep = m * g * h1
    w_f_up = ek0 - ep
    d = h1 / sin37
    fk = w_f_up / d
    mu = fk / (m * g * cos37)
    # Physical slide-back condition: tan(37) > mu
    tan37 = sin37 / cos37
    require(mu < tan37, f"FIZ-06-07: block sticks at top! mu={mu}, tan37={tan37}")
    require(mu == Fraction(3, 5) and w_f_up == 64, "FIZ-06-07: mu/loss mismatch")

    w_f_total = 2 * w_f_up
    ek_return = ep - w_f_up
    require(ek_return == ek0 - w_f_total, "FIZ-06-07: dual energy check failed")
    v_sq = Fraction(2) * ek_return / m
    v_ret = math.isqrt(int(v_sq))
    require(v_ret * v_ret == int(v_sq) and v_ret == 4, "FIZ-06-07: v_ret mismatch")

    res = assert_answer_matches(q, (w_f_total, Fraction(v_ret)), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["144", "80", "64", "9{,}6", "128", "16", "4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rough_incline_roundtrip", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-08")
def verify_fiz_06_08(q: dict[str, Any]) -> VerificationRecord:
    expected_em = [[0, 100], [4, 100], [8, 60], [10, 60]]
    expected_ep = [[0, 64], [4, 0], [8, 0], [10, 24]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-06-08: expected coordinatePlot")
        require(svg["polylines"][0]["points"] == expected_em, "FIZ-06-08: E_m polyline drift")
        require(svg["polylines"][1]["points"] == expected_ep, "FIZ-06-08: E_p polyline drift")

    assert_svg_synced(q, _check_svg)

    m = Fraction(2)
    g = Fraction(10)
    em_pts = q["svgSpec"]["polylines"][0]["points"]
    ep_pts = q["svgSpec"]["polylines"][1]["points"]

    def _ek(x: int) -> Fraction:
        fx = Fraction(x)
        return _segment_eval(em_pts, fx) - _segment_eval(ep_pts, fx)

    # I: [0, 4] frictionless & v(4) = 10 m/s
    s1 = (_segment_eval(em_pts, Fraction(0)) == _segment_eval(em_pts, Fraction(4))) and (
        Fraction(2) * _ek(4) / m == 100
    )
    # II: [4, 8] horizontal & mu_k = 0.5
    loss_4_8 = _segment_eval(em_pts, Fraction(4)) - _segment_eval(em_pts, Fraction(8))
    fk = loss_4_8 / Fraction(4)
    mu_k = fk / (m * g)
    s2 = (
        _segment_eval(ep_pts, Fraction(4)) == 0
        and _segment_eval(ep_pts, Fraction(8)) == 0
        and mu_k == Fraction(1, 2)
    )
    # III: v(0) == v(10) == 6 m/s
    s3 = (_ek(0) == _ek(10)) and (Fraction(2) * _ek(0) / m == 36)
    # IV: constant speed on [8, 10]
    s4 = _ek(8) == _ek(10)

    require((s1, s2, s3, s4) == (True, True, True, False), f"FIZ-06-08: statements={(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["100", "10", "40", "0{,}5", "36", "6", "I, II ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "energy_position_graph", res, q["answer"], True, True, True)


@mc_verifier("FIZ-06-09")
def verify_fiz_06_09(q: dict[str, Any]) -> VerificationRecord:
    m = Fraction(1000)
    a = Fraction(4)
    t1, t2 = Fraction(5), Fraction(10)
    f_res = Fraction(1000)
    eta = Fraction(9, 10)

    f_mot1 = f_res + m * a
    v5 = a * t1
    dx1 = Fraction(1, 2) * a * t1 * t1
    p_inst5_kw = (f_mot1 * v5) / 1000
    w1_kj = (f_mot1 * dx1) / 1000
    # Dual check via KE + resistance
    w1_alt_kj = (Fraction(1, 2) * m * v5 * v5 + f_res * dx1) / 1000
    require(w1_kj == w1_alt_kj, "FIZ-06-09: phase 1 work-energy mismatch")

    dx2 = v5 * t2
    f_mot2 = f_res
    w2_kj = (f_mot2 * dx2) / 1000
    w_tot_kj = w1_kj + w2_kj
    e_batt_kj = w_tot_kj / eta

    require((p_inst5_kw, w1_kj, w2_kj, e_batt_kj) == (100, 250, 200, 500), "FIZ-06-09: value mismatch")
    res = assert_answer_matches(q, (p_inst5_kw, e_batt_kj), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["5000", "20", "50", "100", "250", "200", "450", "500"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "kinematics_power_efficiency", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-10")
def verify_fiz_06_10(q: dict[str, Any]) -> VerificationRecord:
    m = Fraction(2)
    g = Fraction(10)
    k = Fraction(50)
    h = Fraction(3, 5)

    # Equilibrium point where net force = 0 => max KE
    x1 = (m * g) / k
    ek_max = m * g * (h + x1) - Fraction(1, 2) * k * x1 * x1
    require(x1 == Fraction(2, 5) and ek_max == 16, "FIZ-06-10: equilibrium KE mismatch")

    # Cross-check numerically on a fine grid that x1 truly maximizes KE
    best_x = max(
        (Fraction(i, 100) for i in range(0, 121)),
        key=lambda x: m * g * (h + x) - Fraction(1, 2) * k * x * x,
    )
    require(best_x == x1, f"FIZ-06-10: grid max {best_x} != analytic {x1}")

    # Quadratic for max compression: 25 x^2 - 20 x - 12 = 0 -> 5 x^2 - 4 x - 12/5 = 0
    a_c = Fraction(1, 2) * k
    b_c = -m * g
    c_c = -m * g * h
    disc = b_c * b_c - 4 * a_c * c_c
    sqrt_disc = math.isqrt(int(disc))
    require(sqrt_disc * sqrt_disc == int(disc), "FIZ-06-10: discriminant not square")
    x_max = (-b_c + Fraction(sqrt_disc)) / (2 * a_c)
    # Verify exact energy balance at x_max
    require(m * g * (h + x_max) == Fraction(1, 2) * k * x_max * x_max, "FIZ-06-10: energy balance failed")
    require(x_max == Fraction(6, 5), "FIZ-06-10: x_max mismatch")

    res = assert_answer_matches(q, (ek_max, x_max), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["0{,}4", "20", "16", "1{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "vertical_spring_max_ke", res, q["answer"], False, True, True)


@mc_verifier("FIZ-06-11")
def verify_fiz_06_11(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-06-11: expected coordinatePlot")
        k_line = svg["lines"][0]
        l_line = svg["lines"][1]
        require((k_line["x2"], k_line["y2"]) == (0.4, 120), "FIZ-06-11: K line drift")
        require((l_line["x2"], l_line["y2"]) == (0.4, 60), "FIZ-06-11: L line drift")

    assert_svg_synced(q, _check_svg)

    k_line = q["svgSpec"]["lines"][0]
    l_line = q["svgSpec"]["lines"][1]
    k_K = Fraction(str(k_line["y2"])) / Fraction(str(k_line["x2"]))
    k_L = Fraction(str(l_line["y2"])) / Fraction(str(l_line["x2"]))
    f0 = Fraction(60)
    g = Fraction(10)
    m_K, m_L = Fraction(3, 2), Fraction(1)

    x_K, x_L = f0 / k_K, f0 / k_L
    e_K = Fraction(1, 2) * k_K * x_K * x_K
    e_L = Fraction(1, 2) * k_L * x_L * x_L
    # Cross-check with F^2 / (2k)
    require(e_K == f0 * f0 / (2 * k_K) and e_L == f0 * f0 / (2 * k_L), "FIZ-06-11: dual formula mismatch")

    h_K = e_K / (m_K * g)
    h_L = e_L / (m_L * g)
    ratio_e = e_L / e_K
    ratio_h = h_L / h_K
    require((k_K, k_L, e_K, e_L, ratio_e, ratio_h) == (300, 150, 6, 12, 2, 3), "FIZ-06-11: mismatch")

    res = assert_answer_matches(q, (ratio_e, ratio_h), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["300", "150", "0{,}2", "0{,}4", "6", "12", "1{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dual_spring_force_graph", res, q["answer"], True, True, True)


@mc_verifier("FIZ-06-12")
def verify_fiz_06_12(q: dict[str, Any]) -> VerificationRecord:
    e0_mj = Fraction(1000)
    h = Fraction(50)
    g = Fraction(10)
    eta_pump = Fraction(80, 100)
    eta_turb = Fraction(90, 100)
    eta_line = Fraction(90, 100)
    eta_coal = Fraction(36, 100)

    e_pot_mj = e0_mj * eta_pump
    # m in kg = (MJ * 1e6) / (g * h), then / 1000 for metric tons
    m_ton = (e_pot_mj * Fraction(10**6)) / (g * h * Fraction(1000))
    e_turb_mj = e_pot_mj * eta_turb
    e_home_mj = e_turb_mj * eta_line
    eta_round_trip = eta_pump * eta_turb * eta_line
    require(e_home_mj == e0_mj * eta_round_trip, "FIZ-06-12: round-trip check failed")

    e_coal_mj = e_home_mj / eta_coal
    require((m_ton, e_home_mj, e_coal_mj) == (1600, 648, 1800), "FIZ-06-12: mismatch")

    res = assert_answer_matches(q, (m_ton, e_coal_mj), extractor=_extract_tr_pair)
    assert_solution_grounded(q, ["800", "1600", "720", "648", "64{,}8", "1800"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phes_efficiency_chain", res, q["answer"], False, True, True)


@oe_verifier("FIZ-06-OE1")
def verify_fiz_06_oe1(oe: dict[str, Any]) -> VerificationRecord:
    expected_pts = [[0, 16], [4, 36], [8, 36], [12, 12]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-06-OE1: expected coordinatePlot")
        require(svg["polylines"][0]["points"] == expected_pts, "FIZ-06-OE1: thrust polyline drift")
        # Check friction reference line at y=12
        f_line = svg["lines"][3]
        require(f_line["y1"] == 12 and f_line["y2"] == 12, "FIZ-06-OE1: friction line drift")

    assert_svg_synced(oe, _check_svg)

    m = Fraction(4)
    g = Fraction(10)
    fk = Fraction(12)
    dist = Fraction(12)
    t = Fraction(8)
    e_batt = Fraction(430)

    pts = oe["svgSpec"]["polylines"][0]["points"]
    w_thrust = _polygon_area_from_points(pts)
    w_friction = -fk * dist
    w_net = w_thrust + w_friction
    # Part-by-part cross check
    w_seg1 = _polygon_area_from_points(pts[0:2])
    w_seg2 = _polygon_area_from_points(pts[1:3])
    w_seg3 = _polygon_area_from_points(pts[2:4])
    require((w_seg1, w_seg2, w_seg3) == (104, 144, 96), "FIZ-06-OE1: segment work mismatch")
    require((w_thrust, w_friction, w_net) == (344, -144, 200), "FIZ-06-OE1: total work mismatch")

    v12_sq = Fraction(2) * w_net / m
    v12 = math.isqrt(int(v12_sq))
    require(v12 * v12 == int(v12_sq) and v12 == 10, "FIZ-06-OE1: v12 mismatch")
    h_max = w_net / (m * g)
    require(h_max == 5, "FIZ-06-OE1: h_max mismatch")

    p_thrust = w_thrust / t
    eta_motor = w_thrust / e_batt
    eta_top = w_net / e_batt
    require(p_thrust == 43 and eta_motor == Fraction(4, 5), "FIZ-06-OE1: power/motor eff mismatch")
    require(round(float(eta_top) * 100, 1) == 46.5, "FIZ-06-OE1: top eff mismatch")

    d_stop = w_net / fk
    require(d_stop == Fraction(50, 3) and d_stop > dist, "FIZ-06-OE1: stopping distance mismatch")

    assert_open_ended_valid(oe, [104, 144, 96, 344, -144, 200, 10, 5, 43, "80", "46{,}5", "50}{3", "16{,}7"])
    return VerificationRecord(oe["id"], "OE", "fx_rail_energy_efficiency", "344/-144/200/10/5/43", "OE", True, True, True)
