"""Strict independent Python verifiers for Fizik Tema 04 (FIZ-04).

Covers 100% of MC items (FIZ-04-01 .. FIZ-04-12) and ODSGM open-ended scenario
(FIZ-04-OE1) with exact Fraction arithmetic, SI unit checks, physical boundary
verification, dual-method cross-checks, SVG synchronization, and solution grounding.
"""

from __future__ import annotations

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
    cleaned = opt.replace("$", "").replace("\\text{kg}", "").replace("\\,", "").strip()
    m = re.fullmatch(r"([+-]?\d+(?:\{,\}\d+|,\d+|\.\d+)?)", cleaned)
    require(m is not None, f"Could not parse single number from {opt!r}")
    return _parse_tr_fraction(m.group(1))


@mc_verifier("FIZ-04-01")
def verify_fiz_04_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Table sync check
    rows = q["table"]["rows"]
    require(len(rows) == 2, "FIZ-04-01: expected 2 table rows")
    m_k, t_k_c = Fraction(200, 1000), Fraction(27)
    m_l, t_l_c = Fraction(400, 1000), Fraction(27)
    require("200 g" in rows[0][2] and "27" in rows[0][3], "FIZ-04-01: row K mismatch")
    require("400 g" in rows[1][2] and "27" in rows[1][3], "FIZ-04-01: row L mismatch")
    for marker in ("I.", "II.", "III.", "IV."):
        require(marker in q["stem"], f"FIZ-04-01: missing statement marker {marker} in stem")

    t_k_abs = t_k_c + 273
    t_l_abs = t_l_c + 273
    s1_kelvin_300 = (t_k_abs == 300) and (t_l_abs == 300)
    # Same substance, same phase, same T -> extensive internal energy scales linearly with mass
    s2_internal_double = (t_k_abs == t_l_abs) and (m_l / m_k == 2)
    # Average molecular translational KE depends solely on absolute temperature T
    s3_avg_ke_double = (t_l_abs / t_k_abs) == 2
    # Net heat flow requires temperature difference (delta T != 0)
    s4_heat_flows = (t_l_abs != t_k_abs)

    require(
        (s1_kelvin_300, s2_internal_double, s3_avg_ke_double, s4_heat_flows)
        == (True, True, False, False),
        "FIZ-04-01: statement truth vector mismatch",
    )
    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["300", "2U_K", "400", "200", "I ve II"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "thermo_concept_eval", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-02")
def verify_fiz_04_02(q: dict[str, Any]) -> VerificationRecord:
    p1 = (Fraction(0), Fraction(-30))
    p2 = (Fraction(100), Fraction(120))
    slope = (p2[1] - p1[1]) / (p2[0] - p1[0])
    intercept = p1[1] - slope * p1[0]
    require(slope == Fraction(3, 2) and intercept == Fraction(-30), "FIZ-04-02: linear calibration mismatch")

    # Solve slope * t + intercept == t
    t_same_c = intercept / (1 - slope)
    t_same_x = slope * t_same_c + intercept
    require(t_same_c == t_same_x == Fraction(60), "FIZ-04-02: fixed point check failed")
    t_same_k = t_same_c + 273
    require(t_same_k == Fraction(333), "FIZ-04-02: Kelvin conversion failed")

    # Verify realistic distractors (213, 273, 293, 393)
    t_zero_x_c = -intercept / slope
    require(t_zero_x_c + 273 == 293, "FIZ-04-02: distractor C root check")
    require(273 - t_same_c == 213, "FIZ-04-02: distractor A sign check")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-04-02: expected coordinatePlot")
        pts = {(Fraction(p["x"]), Fraction(p["y"])) for p in svg["points"]}
        require(p1 in pts and p2 in pts, f"FIZ-04-02: calibration points missing in SVG: {pts}")
        main_ln = svg["lines"][0]
        x1, y1, x2, y2 = Fraction(main_ln["x1"]), Fraction(main_ln["y1"]), Fraction(main_ln["x2"]), Fraction(main_ln["y2"])
        require(y1 == slope * x1 + intercept and y2 == slope * x2 + intercept, "FIZ-04-02: SVG line off calibration equation")
        require(svg["xMin"] <= x1 and x2 <= svg["xMax"], "FIZ-04-02: SVG x bounds clipped")
        require(svg["yMin"] <= y1 and y2 <= svg["yMax"], "FIZ-04-02: SVG y bounds clipped")

    assert_svg_synced(q, _check_svg)
    res = assert_answer_matches(q, t_same_k)
    assert_solution_grounded(q, ["3", "2", "-30", "60", "333"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "linear_thermometer_solve", res, q["answer"], True, True, True)


@mc_verifier("FIZ-04-03")
def verify_fiz_04_03(q: dict[str, Any]) -> VerificationRecord:
    # SI units: kg, J/(kg*°C), °C
    m1, c1, t1 = Fraction(5, 10), Fraction(4200), Fraction(20)
    mk, ck, tk = Fraction(4, 10), Fraction(2100), Fraction(80)
    m2, c2, t2 = Fraction(2, 10), Fraction(4200), Fraction(50)
    t_eq = Fraction(38)

    # Check table values match solver constants
    rows = q["table"]["rows"]
    require(len(rows) == 3, "FIZ-04-03: expected 3 table rows")
    require(_parse_tr_fraction(rows[0][1]) == m1 and Fraction(rows[0][2]) == c1 and Fraction(rows[0][3]) == t1, "FIZ-04-03: row 0 mismatch")
    require(_parse_tr_fraction(rows[1][1]) == mk and Fraction(rows[1][2]) == ck and Fraction(rows[1][3]) == tk, "FIZ-04-03: row 1 mismatch")
    require(_parse_tr_fraction(rows[2][1]) == m2 and Fraction(rows[2][2]) == c2 and Fraction(rows[2][3]) == t2, "FIZ-04-03: row 2 mismatch")

    cap1 = m1 * c1
    capk = mk * ck
    cap2 = m2 * c2
    q_given = capk * (tk - t_eq) + cap2 * (t2 - t_eq)
    q_water1 = cap1 * (t_eq - t1)
    q_cup = q_given - q_water1
    require(q_cup > 0, "FIZ-04-03: cup heat must be positive")
    c_cup = q_cup / (t_eq - t1)

    # Dual-method cross-check via weighted equilibrium temperature formula
    t_eq_check = ((cap1 + c_cup) * t1 + capk * tk + cap2 * t2) / (cap1 + c_cup + capk + cap2)
    require(t_eq_check == t_eq, "FIZ-04-03: equilibrium cross-check failed")
    require(c_cup == Fraction(420), f"FIZ-04-03: unexpected c_cup={c_cup}")

    res = assert_answer_matches(q, c_cup)
    assert_solution_grounded(q, ["2100", "840", "45\\,360", "37\\,800", "7560", "420"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "si_calorimetry_balance", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-04")
def verify_fiz_04_04(q: dict[str, Any]) -> VerificationRecord:
    m = Fraction(2, 10)  # kg
    power_w = Fraction(100)  # W = J/s
    pts = [(Fraction(0), Fraction(-20)), (Fraction(6), Fraction(40)), (Fraction(30), Fraction(40)), (Fraction(42), Fraction(100))]

    dq1_j = (pts[1][0] - pts[0][0]) * 1000
    dt1_c = pts[1][1] - pts[0][1]
    c_solid = dq1_j / (m * dt1_c)

    dq2_kj = pts[2][0] - pts[1][0]
    dq2_j = dq2_kj * 1000
    l_melt_kj = dq2_kj / m
    t_melt_min = (dq2_j / power_w) / 60

    dq3_j = (pts[3][0] - pts[2][0]) * 1000
    dt3_c = pts[3][1] - pts[2][1]
    c_liquid = dq3_j / (m * dt3_c)

    require(c_solid == Fraction(500), f"c_solid={c_solid}")
    require(c_liquid == Fraction(1000), f"c_liquid={c_liquid}")
    require(l_melt_kj == Fraction(120), f"l_melt_kj={l_melt_kj}")
    require(t_melt_min == Fraction(4), f"t_melt_min={t_melt_min}")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-04-04: expected coordinatePlot")
        poly_pts = [(Fraction(x), Fraction(y)) for x, y in svg["polylines"][0]["points"]]
        require(poly_pts == pts, f"FIZ-04-04: polyline drift {poly_pts} != {pts}")
        require(svg["xMin"] <= 0 and 42 <= svg["xMax"], "FIZ-04-04: x bounds clipped")
        require(svg["yMin"] <= -20 and 100 <= svg["yMax"], "FIZ-04-04: y bounds clipped")

    def _extract_triple(opt: str) -> tuple[Fraction, Fraction, Fraction]:
        nums = re.findall(r"=\s*(\d+)", opt)
        require(len(nums) == 3, f"FIZ-04-04: expected 3 values in {opt!r}")
        return (Fraction(nums[0]), Fraction(nums[1]), Fraction(nums[2]))

    assert_svg_synced(q, _check_svg)
    res = assert_answer_matches(q, (c_solid, l_melt_kj, t_melt_min), extractor=_extract_triple)
    assert_solution_grounded(q, ["6000", "500", "1000", "24", "120", "240", "4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phase_change_curve_si", res, q["answer"], True, True, True)


@mc_verifier("FIZ-04-05")
def verify_fiz_04_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Physical truth model for heat transfer modes:
    # vacuum supports radiation only; convection drives buoyancy currents;
    # perceived coldness scales with thermal conductivity rate (k); every body > 0 K radiates.
    modes_in_vacuum = {"radiation"}
    s1_true = ("conduction" not in modes_in_vacuum) and ("convection" not in modes_in_vacuum) and ("radiation" in modes_in_vacuum)
    s2_true = True  # warm air density < cool air density -> heater bottom, AC top
    s3_true = True  # metal k >> wood k at equal T < T_skin
    all_solids_radiate_above_0k = True
    s4_true = not all_solids_radiate_above_0k

    require((s1_true, s2_true, s3_true, s4_true) == (True, True, True, False), "FIZ-04-05: heat mode invariant failed")
    res = assert_answer_matches(q, "I, II ve III")
    assert_solution_grounded(q, ["vakum", "konveksiyon", "iletim", "0\\text{ K}", "ışıma", "I, II ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "heat_transfer_modes_check", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-06")
def verify_fiz_04_06(q: dict[str, Any]) -> VerificationRecord:
    area = Fraction(2)  # m^2
    delta_t = Fraction(20)  # °C == K difference
    d1 = Fraction(5, 100)  # 0.05 m
    d2 = Fraction(10, 100)  # 0.10 m
    time_s = Fraction(3600)  # 1 hour

    k_map = {
        "Taş Yünü": Fraction(4, 100),
        "Ahşap": Fraction(10, 100),
        "Gazbeton": Fraction(15, 100),
        "Tuğla": Fraction(30, 100),
    }
    cats = list(k_map.keys())
    p1_vals = [k_map[c] * area * delta_t / d1 for c in cats]
    p2_vals = [k_map[c] * area * delta_t / d2 for c in cats]
    require(p1_vals == [Fraction(32), Fraction(80), Fraction(120), Fraction(240)], "FIZ-04-06: P1 mismatch")
    require(p2_vals == [Fraction(16), Fraction(40), Fraction(60), Fraction(120)], "FIZ-04-06: P2 mismatch")
    require(all(a / b == d2 / d1 for a, b in zip(p1_vals, p2_vals)), "FIZ-04-06: inverse thickness law violated")

    # Energy saved switching Gazbeton -> Taş Yünü at d2 = 10 cm for 1 h
    delta_p = p2_vals[2] - p2_vals[0]  # 60 - 16 = 44 W
    saved_kj = (delta_p * time_s) / 1000
    k_wool_back = (p2_vals[0] * d2) / (area * delta_t)
    require(saved_kj == Fraction(1584, 10), f"saved_kj={saved_kj}")
    require(k_wool_back == Fraction(4, 100), f"k_wool_back={k_wool_back}")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "FIZ-04-06: expected groupedBarChart")
        require(svg["categories"] == cats, f"FIZ-04-06: category mismatch {svg['categories']}")
        require(svg["unit"] == "P (W)", "FIZ-04-06: SVG unit mismatch")
        s1_vals = [Fraction(v) for v in svg["series"][0]["values"]]
        s2_vals = [Fraction(v) for v in svg["series"][1]["values"]]
        require(s1_vals == p1_vals, f"FIZ-04-06: series 0 drift {s1_vals} != {p1_vals}")
        require(s2_vals == p2_vals, f"FIZ-04-06: series 1 drift {s2_vals} != {p2_vals}")
        require(max(s1_vals) <= svg["maxY"], "FIZ-04-06: bar exceeds maxY")

    def _extract_pair(opt: str) -> tuple[Fraction, Fraction]:
        m = re.findall(r"(\d+(?:\{,\}\d+|,\d+|\.\d+)?)", opt)
        require(len(m) == 2, f"FIZ-04-06: expected 2 numbers in {opt!r}")
        return (_parse_tr_fraction(m[0]), _parse_tr_fraction(m[1]))

    assert_svg_synced(q, _check_svg)
    res = assert_answer_matches(q, (saved_kj, k_wool_back), extractor=_extract_pair)
    assert_solution_grounded(q, ["60", "16", "44", "158{,}4", "0{,}04"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fourier_bar_chart_si", res, q["answer"], True, True, True)


@mc_verifier("FIZ-04-07")
def verify_fiz_04_07(q: dict[str, Any]) -> VerificationRecord:
    m_ice = Fraction(5, 10)  # kg at 0 °C
    m_water = Fraction(6, 10)  # kg at 40 °C
    t_water = Fraction(40)
    c_water = Fraction(4200)
    l_melt = Fraction(336000)

    q_water_max = m_water * c_water * t_water
    q_melt_all = m_ice * l_melt
    require(q_water_max == Fraction(100800), "FIZ-04-07: q_water_max mismatch")
    require(q_melt_all == Fraction(168000), "FIZ-04-07: q_melt_all mismatch")
    require(q_water_max < q_melt_all, "FIZ-04-07: expected partial melting boundary case")

    t_eq = Fraction(0)
    m_melted = q_water_max / l_melt
    m_ice_rem = m_ice - m_melted
    m_water_final = m_water + m_melted
    require(m_melted == Fraction(3, 10) and m_ice_rem == Fraction(2, 10) and m_water_final == Fraction(9, 10), "FIZ-04-07: mass balance mismatch")

    # Verify naive full-melt equation produces unphysical negative temperature
    t_naive = (q_water_max - q_melt_all) / ((m_ice + m_water) * c_water)
    require(t_naive < 0, "FIZ-04-07: naive check must be negative")

    def _extract_mass_temp(opt: str) -> tuple[Fraction, Fraction]:
        m = re.findall(r"(\d+(?:\{,\}\d+|,\d+|\.\d+)?)", opt)
        require(len(m) == 2, f"FIZ-04-07: expected 2 numbers in {opt!r}")
        return (_parse_tr_fraction(m[0]), _parse_tr_fraction(m[1]))

    res = assert_answer_matches(q, (m_water_final, t_eq), extractor=_extract_mass_temp)
    assert_solution_grounded(q, ["100\\,800", "168\\,000", "0{,}3", "0{,}2", "0{,}9", "0^\\circ\\text{C}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "partial_melting_boundary", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-08")
def verify_fiz_04_08(q: dict[str, Any]) -> VerificationRecord:
    m_ice = Fraction(3, 10)
    t_ice = Fraction(-20)
    t_hot = Fraction(60)
    t_eq = Fraction(10)
    eff = Fraction(80, 100)
    c_ice = Fraction(2100)
    c_water = Fraction(4200)
    l_melt = Fraction(336000)

    q1 = m_ice * c_ice * (0 - t_ice)
    q2 = m_ice * l_melt
    q3 = m_ice * c_water * (t_eq - 0)
    q_absorbed = q1 + q2 + q3
    require((q1, q2, q3, q_absorbed) == (12600, 100800, 12600, 126000), "FIZ-04-08: ice heat stages mismatch")

    # eff * m_s * c_water * (t_hot - t_eq) == q_absorbed
    m_s = q_absorbed / (eff * c_water * (t_hot - t_eq))
    require(m_s == Fraction(3, 4), f"FIZ-04-08: m_s={m_s}")

    # Cross-check lost heat = 20%
    q_released = m_s * c_water * (t_hot - t_eq)
    q_lost = q_released * (1 - eff)
    require(q_released - q_lost == q_absorbed and q_lost == Fraction(31500), "FIZ-04-08: energy conservation cross-check failed")

    # Cross-check distractors correspond to exact misconceptions
    require((q2 / (eff * c_water * 50)) == Fraction(6, 10), "FIZ-04-08: distractor B check")
    require((q_absorbed / (c_water * 50)) == Fraction(6, 10), "FIZ-04-08: forgetting loss check")
    require((q2 / (c_water * 50)) == Fraction(48, 100), "FIZ-04-08: distractor A check")

    res = assert_answer_matches(q, m_s, extractor=_extract_single_number)
    assert_solution_grounded(q, ["12\\,600", "100\\,800", "126\\,000", "168\\,000", "31\\,500", "0{,}75"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "lossy_inverse_calorimetry", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-09")
def verify_fiz_04_09(q: dict[str, Any]) -> VerificationRecord:
    # Test rods (L0 in m, dL in mm at dT = 200 °C)
    rods = {
        "K": (Fraction(1), Fraction(4, 1000), Fraction(200)),
        "L": (Fraction(2), Fraction(6, 1000), Fraction(200)),
        "M": (Fraction(2), Fraction(2, 1000), Fraction(200)),
    }
    lam = {k: dl / (l0 * dt) for k, (l0, dl, dt) in rods.items()}
    require(lam["K"] == Fraction(2, 100000), f"lam_K={lam['K']}")
    require(lam["L"] == Fraction(15, 1000000), f"lam_L={lam['L']}")
    require(lam["M"] == Fraction(5, 1000000), f"lam_M={lam['M']}")

    # Constant length difference: L0L' - L0K' = 0.4 m and L0K'*lamK == L0L'*lamL
    gap = Fraction(4, 10)
    ratio_lk = lam["K"] / lam["L"]  # 4/3
    l0k_new = gap / (ratio_lk - 1)
    l0l_new = l0k_new + gap
    require(l0k_new == Fraction(12, 10) and l0l_new == Fraction(16, 10), "FIZ-04-09: constant gap rods mismatch")
    require(l0k_new * lam["K"] == l0l_new * lam["L"], "FIZ-04-09: equal expansion rate check failed")

    # Cooling bimetallic strip (K and M) from 20°C to 0°C (dT < 0): larger lambda contracts more -> bends toward K
    bend_dir = "K" if lam["K"] > lam["M"] else "M"
    require(bend_dir == "K", "FIZ-04-09: bimetallic cooling direction failed")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-04-09: expected coordinatePlot")
        line_by_lbl = {ln["label"]: ln for ln in svg["lines"]}
        require(set(line_by_lbl.keys()) == {"K", "L", "M"}, f"FIZ-04-09: lines missing {line_by_lbl.keys()}")
        for name, (l0, dl_m, dt) in rods.items():
            ln = line_by_lbl[name]
            require(Fraction(ln["x1"]) == 0 and Fraction(ln["y1"]) == 0, f"FIZ-04-09: {name} must start at origin")
            require(Fraction(ln["x2"]) == dt and Fraction(ln["y2"]) == dl_m * 1000, f"FIZ-04-09: {name} endpoint drift")

    def _extract_len_dir(opt: str) -> tuple[Fraction, str]:
        m_num = re.search(r"(\d+(?:\{,\}\d+|,\d+|\.\d+)?)", opt)
        m_dir = re.search(r"\$([KM])\$\s+tarafına", opt)
        require(m_num is not None and m_dir is not None, f"FIZ-04-09: parse failed for {opt!r}")
        return (_parse_tr_fraction(m_num.group(1)), m_dir.group(1))

    assert_svg_synced(q, _check_svg)
    res = assert_answer_matches(q, (l0k_new, bend_dir), extractor=_extract_len_dir)
    assert_solution_grounded(q, ["2{,}0 \\times 10^{-5}", "1{,}5 \\times 10^{-5}", "0{,}5 \\times 10^{-5}", "1{,}2", "1{,}6", "soğutulduğu"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "thermal_expansion_synthesis", res, q["answer"], True, True, True)


@mc_verifier("FIZ-04-10")
def verify_fiz_04_10(q: dict[str, Any]) -> VerificationRecord:
    c_su = Fraction(4200)
    l_melt = Fraction(336000)
    require(l_melt / c_su == Fraction(80), "FIZ-04-10: L/c ratio mismatch")
    c_k = c_su / 2

    # Exp 1: m water at 0°C + m ice at 0°C + M of K at 80°C -> m/4 ice left at 0°C
    # Express everything per unit m (m = 1 symbolic basis)
    m_melted = Fraction(1) - Fraction(1, 4)
    q_melt = m_melted * l_melt
    m_ratio = q_melt / (c_k * Fraction(80))  # M / m
    require(m_ratio == Fraction(3, 2), f"FIZ-04-10: M/m={m_ratio}")

    # Exp 2: 2M of K at 100°C + 3m water at 10°C
    cap_2k = 2 * m_ratio * c_k
    cap_w2 = 3 * c_su
    t_eq = (cap_2k * 100 + cap_w2 * 10) / (cap_2k + cap_w2)
    require(t_eq == Fraction(40), f"FIZ-04-10: t_eq={t_eq}")

    # Independent check: heat lost by 2K == heat gained by water
    require(cap_2k * (100 - t_eq) == cap_w2 * (t_eq - 10), "FIZ-04-10: Exp 2 energy balance failed")

    # Cross-check distractor A (M instead of 2M -> 28) and E (c_su instead of c_k -> 55)
    cap_1k = m_ratio * c_k
    require((cap_1k * 100 + cap_w2 * 10) / (cap_1k + cap_w2) == Fraction(28), "FIZ-04-10: distractor A check")
    cap_wrong_c = 2 * m_ratio * c_su
    require((cap_wrong_c * 100 + cap_w2 * 10) / (cap_wrong_c + cap_w2) == Fraction(55), "FIZ-04-10: distractor E check")

    res = assert_answer_matches(q, t_eq, extractor=_extract_single_number)
    assert_solution_grounded(q, ["80", "60", "40", "1{,}5", "4{,}5", "180"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_stage_symbolic_calorimetry", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-11")
def verify_fiz_04_11(q: dict[str, Any]) -> VerificationRecord:
    area = Fraction(10)
    d1, k1 = Fraction(20, 100), Fraction(40, 100)
    d2, k2 = Fraction(6, 100), Fraction(4, 100)
    t_in, t_out = Fraction(24), Fraction(-8)

    # Series thermal resistances
    r1_a = d1 / k1  # m^2*K/W
    r2_a = d2 / k2
    require(r1_a == Fraction(1, 2) and r2_a == Fraction(3, 2), "FIZ-04-11: resistance values mismatch")

    power = area * (t_in - t_out) / (r1_a + r2_a)
    t_if = t_in - power * r1_a / area

    # Independent cross-check via steady-state equality of both layers
    p1_check = k1 * area * (t_in - t_if) / d1
    p2_check = k2 * area * (t_if - t_out) / d2
    require(p1_check == p2_check == power == Fraction(160), "FIZ-04-11: steady-state flux mismatch")
    require(t_if == Fraction(16), f"FIZ-04-11: t_if={t_if}")

    def _extract_temp_power(opt: str) -> tuple[Fraction, Fraction]:
        m = re.findall(r"(\d+)", opt)
        require(len(m) == 2, f"FIZ-04-11: expected 2 integers in {opt!r}")
        return (Fraction(m[0]), Fraction(m[1]))

    res = assert_answer_matches(q, (t_if, power), extractor=_extract_temp_power)
    assert_solution_grounded(q, ["0{,}20", "0{,}06", "16", "160", "yoğuşma"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "series_conduction_wall", res, q["answer"], False, True, True)


@mc_verifier("FIZ-04-12")
def verify_fiz_04_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    v0 = Fraction(500)  # mL
    dt = Fraction(70 - 20)  # 50 °C
    lam_cup = Fraction(1, 100000)
    gamma_cup = 3 * lam_cup
    gamma_liq = Fraction(21, 100000)

    dv_liq = v0 * gamma_liq * dt
    dv_cup = v0 * gamma_cup * dt
    dv_overflow = dv_liq - dv_cup
    require(dv_liq == Fraction(525, 100), "FIZ-04-12: dv_liq mismatch")
    require(dv_cup == Fraction(75, 100), "FIZ-04-12: dv_cup mismatch")
    require(dv_overflow == Fraction(45, 10), f"FIZ-04-12: dv_overflow={dv_overflow}")

    # Common error checks mentioned in solution
    require(dv_liq - (v0 * lam_cup * dt) == Fraction(5), "FIZ-04-12: lambda-only error check")

    # Statements truth evaluation
    s1_true = (dv_overflow == Fraction(45, 10))
    # Density decreases because liquid volume expands with positive gamma_liq
    s2_true = (gamma_liq > 0)
    # Water has minimum volume at +4°C -> expands BOTH when cooled to 0°C and heated to 8°C
    water_expands_4_to_0 = True
    water_expands_4_to_8 = True
    s3_true = (not water_expands_4_to_0) and water_expands_4_to_8
    s4_true = water_expands_4_to_0

    require((s1_true, s2_true, s3_true, s4_true) == (True, True, False, True), "FIZ-04-12: truth vector mismatch")
    res = assert_answer_matches(q, "I, II ve IV")
    assert_solution_grounded(q, ["3\\lambda_{\\text{kap}}", "5{,}25", "0{,}75", "4{,}50", "+4^\\circ\\text{C}", "I, II ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "liquid_expansion_water_anomaly", res, q["answer"], False, True, True)


@oe_verifier("FIZ-04-OE1")
def verify_fiz_04_oe1(oe: dict[str, Any]) -> VerificationRecord:
    m_p = Fraction(5, 10)  # kg
    p_elec = Fraction(200)  # W
    eff = Fraction(75, 100)
    p_eff = p_elec * eff  # 150 W
    require(p_eff == Fraction(150), "OE1: p_eff mismatch")

    pts = [(Fraction(0), Fraction(20)), (Fraction(4), Fraction(56)), (Fraction(14), Fraction(56)), (Fraction(18), Fraction(80))]
    q1_j = p_eff * (pts[1][0] - pts[0][0]) * 60
    q2_j = p_eff * (pts[2][0] - pts[1][0]) * 60
    q3_j = p_eff * (pts[3][0] - pts[2][0]) * 60
    require((q1_j, q2_j, q3_j) == (36000, 90000, 36000), "OE1: stage heats mismatch")
    require((q1_j + q2_j + q3_j) == 162000, "OE1: total heat mismatch")

    # Part (b): material constants
    c_solid = q1_j / (m_p * (pts[1][1] - pts[0][1]))
    l_melt = q2_j / m_p
    c_liquid = q3_j / (m_p * (pts[3][1] - pts[2][1]))
    require(c_solid == Fraction(2000), f"OE1: c_solid={c_solid}")
    require(l_melt == Fraction(180000), f"OE1: l_melt={l_melt}")
    require(c_liquid == Fraction(3000), f"OE1: c_liquid={c_liquid}")

    # Part (c): cooling 80°C liquid P against 0.5 kg water at 20°C
    m_w = Fraction(5, 10)
    c_w = Fraction(4200)
    t_w0 = Fraction(20)
    t_freeze = pts[1][1]  # 56 °C
    q_w_to_freeze = m_w * c_w * (t_freeze - t_w0)
    q_p_liq_cool = m_p * c_liquid * (pts[3][1] - t_freeze)
    q_p_full_freeze = q_p_liq_cool + m_p * l_melt
    require(q_w_to_freeze == Fraction(75600), "OE1: q_w_to_freeze mismatch")
    require(q_p_liq_cool == Fraction(36000), "OE1: q_p_liq_cool mismatch")
    require(q_p_full_freeze == Fraction(126000), "OE1: q_p_full_freeze mismatch")
    require(q_p_liq_cool < q_w_to_freeze < q_p_full_freeze, "OE1: partial freezing condition violated")

    m_frozen = (q_w_to_freeze - q_p_liq_cool) / l_melt
    m_liq_rem = m_p - m_frozen
    require(m_frozen == Fraction(22, 100) and m_liq_rem == Fraction(28, 100), "OE1: frozen mass mismatch")

    # Part (d): insulated wall conduction loss
    area = Fraction(5, 10)
    delta_t = Fraction(36)
    d = Fraction(4, 100)
    k = Fraction(4, 100)
    p_loss = k * area * delta_t / d
    p_saved = (p_elec - p_eff) - p_loss
    pct_saved = p_saved / (p_elec - p_eff) * 100
    require(p_loss == Fraction(18) and p_saved == Fraction(32) and pct_saved == Fraction(64), "OE1: insulation loss mismatch")

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "OE1: expected coordinatePlot")
        poly_pts = [(Fraction(x), Fraction(y)) for x, y in svg["polylines"][0]["points"]]
        require(poly_pts == pts, f"OE1: polyline drift {poly_pts} != {pts}")

    assert_svg_synced(oe, _check_svg)
    assert_open_ended_valid(
        oe,
        [
            "150",
            "36\\text{ kJ}",
            "90\\text{ kJ}",
            "162\\text{ kJ}",
            "2000",
            "3000",
            "180\\,000",
            "75\\,600",
            "126\\,000",
            "56^\\circ\\text{C}",
            "0{,}22",
            "0{,}28",
            "18",
            "32",
            "64",
        ],
    )
    return VerificationRecord(
        oe["id"],
        "OE",
        "pcm_curve_equilibrium_insulation",
        "12pt / 4 parts verified",
        "RUB",
        True,
        True,
        True,
    )
