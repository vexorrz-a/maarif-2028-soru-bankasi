"""Strict independent Python verifiers for Fizik Tema 03 (Akışkanlar).

Every MC question (FIZ-03-01 .. FIZ-03-12) and the ODSGM Open-Ended scenario
(FIZ-03-OE1) is verified independently using exact Fraction arithmetic,
dual-method physical cross-checks, SVG parameter synchronization, and
solution-text grounding.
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


@mc_verifier("FIZ-03-01")
def verify_fiz_03_01(q: dict[str, Any]) -> VerificationRecord:
    m = Fraction(12)
    g = Fraction(10)
    G = m * g
    edges = sorted([Fraction(20, 100), Fraction(30, 100), Fraction(50, 100)])
    s_min = edges[0] * edges[1]
    s_max = edges[1] * edges[2]
    p_max_kpa = (G / s_min) / 1000
    p_min_kpa = (G / s_max) / 1000
    delta_kpa = p_max_kpa - p_min_kpa

    require(G == 120, f"Unexpected G={G}")
    require(s_min == Fraction(3, 50) and s_max == Fraction(3, 20), "Face areas mismatch")
    require(p_max_kpa == 2 and p_min_kpa == Fraction(4, 5), "Pressures mismatch")
    require(delta_kpa == Fraction(6, 5), f"Unexpected delta_kpa={delta_kpa}")

    res = assert_answer_matches(q, delta_kpa)
    assert_solution_grounded(q, ["120", "0{,}06", "0{,}15", "2{,}0", "0{,}8", "1{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "solid_pressure_si", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-02")
def verify_fiz_03_02(q: dict[str, Any]) -> VerificationRecord:
    h_hg = Fraction(75, 100)
    d_hg = Fraction(13600)
    g = Fraction(10)
    p0 = h_hg * d_hg * g
    d_s = Fraction(1700)
    h_s = p0 / (d_s * g)
    sin_37 = Fraction(6, 10)
    slant_len = h_s / sin_37

    # Cross-check by density ratio: h_s = h_hg * (d_hg / d_s)
    require(h_s == h_hg * (d_hg / d_s), "Density-ratio cross-check failed")
    require(p0 == 102000, f"Unexpected p0={p0}")
    require(h_s == 6, f"Unexpected h_s={h_s}")
    require(slant_len == 10, f"Unexpected L={slant_len}")

    res = assert_answer_matches(q, slant_len)
    assert_solution_grounded(q, ["102\\,000", "102", "6", "0{,}6", "10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "torricelli_inclined", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-03")
def verify_fiz_03_03(q: dict[str, Any]) -> VerificationRecord:
    h_x = Fraction(25, 100)
    d_x = Fraction(800)
    h_y = Fraction(20, 100)
    h_w = Fraction(17, 100)
    d_w = Fraction(1000)
    h_z = Fraction(20, 100)
    d_z = Fraction(750)
    g = Fraction(10)

    p_right = (h_w * d_w + h_z * d_z) * g
    p_x = h_x * d_x * g
    d_y = (p_right - p_x) / (h_y * g)

    # Physical stability checks (strict stratification)
    require(d_y < d_x < d_w, f"Left arm unstable: d_y={d_y}, d_x={d_x}, d_w={d_w}")
    require(d_z < d_w, f"Right arm unstable: d_z={d_z}, d_w={d_w}")
    require(p_right == 3200 and p_x == 2000, "Gauge pressure check failed")
    require(d_y == 600, f"Unexpected d_y={d_y}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "FIZ-03-03 svg must be fluidDiagram")
        rects = {r.get("label"): r for r in svg["rects"] if r.get("label")}
        require({"X", "Y", "Z"} <= set(rects.keys()), "Missing liquid labels X, Y, Z")
        # 3 px/cm exact height check
        require(rects["X"]["h"] == 25 * 3, f"Liquid X height drift: {rects['X']['h']}")
        require(rects["Y"]["h"] == 20 * 3, f"Liquid Y height drift: {rects['Y']['h']}")
        require(rects["Z"]["h"] == 20 * 3, f"Liquid Z height drift: {rects['Z']['h']}")
        # Water column above K-L in right arm
        right_water = next(r for r in svg["rects"] if r["x"] == 208 and not r.get("label"))
        require(right_water["h"] == 17 * 3 + 42, f"Right water height drift: {right_water['h']}")
        label_texts = " | ".join(lb["text"] for lb in svg["labels"])
        for tok in ("25 cm", "20 cm", "17 cm", "1000 kg/m³"):
            require(tok in label_texts, f"Missing SVG label token {tok!r}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, d_y)
    assert_solution_grounded(q, ["200", "170", "150", "320", "120", "600"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "u_tube_3liquid", res, q["answer"], True, True, True)


@mc_verifier("FIZ-03-04")
def verify_fiz_03_04(q: dict[str, Any]) -> VerificationRecord:
    require("table" in q, "FIZ-03-04 must include experimental table")
    rows = {r[0]: r for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"K", "L", "M"}, "Table must contain K, L, M")

    s = Fraction(4, 100)
    h = Fraction(5, 10)
    d = Fraction(1000)
    g = Fraction(10)
    g_kap = Fraction(2) * g
    f_taban = h * d * g * s
    require(f_taban == 200, f"Base pressure force mismatch: {f_taban}")

    scales = {k: Fraction(int(rows[k][3])) for k in ("K", "L", "M")}
    g_liq = {k: scales[k] - g_kap for k in ("K", "L", "M")}
    require(g_liq == {"K": 200, "L": 280, "M": 140}, f"Liquid weights mismatch: {g_liq}")
    # Cross-check table column S and h values
    for k in ("K", "L", "M"):
        require(rows[k][1] == "0,04" and rows[k][2] == "0,5", f"Table geometry drift for {k}")

    stmt_1 = (f_taban == 200) and (f_taban > scales["M"])
    stmt_2 = (g_liq["L"] > f_taban) and (g_liq["L"] - f_taban == 80)
    # Uniformly widening L has largest cross-section above h -> smallest delta_h -> smallest delta_P
    stmt_3 = False
    require((stmt_1, stmt_2, stmt_3) == (True, True, False), "Statement truth values mismatch")

    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["200", "280", "140", "160", "80"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "hydrostatic_force_table", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-05")
def verify_fiz_03_05(q: dict[str, Any]) -> VerificationRecord:
    s1 = Fraction(200, 10000)
    s2 = Fraction(1000, 10000)
    m = Fraction(180)
    g = Fraction(10)
    G = m * g
    h = Fraction(50, 100)
    d = Fraction(800)

    p_right = G / s2
    p_hyd = h * d * g
    f1 = (p_right - p_hyd) * s1

    # Dual cross-check at bottom of left piston: F1/S1 == G/S2 - hdg
    require(f1 / s1 + p_hyd == G / s2, "Pascal equilibrium failed")
    require(p_right == 18000 and p_hyd == 4000, "Intermediate pressure mismatch")
    require(f1 == 280, f"Unexpected F1={f1}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "FIZ-03-05 svg must be fluidDiagram")
        # Left piston bottom y=80, right piston bottom y=130 -> diff = 50 px = 50 cm
        pistons = [r for r in svg["rects"] if r.get("fill") == "#334155"]
        require(len(pistons) == 2, "Expected 2 piston rects")
        pistons.sort(key=lambda r: r["x"])
        left_bot = pistons[0]["y"] + pistons[0]["h"]
        right_bot = pistons[1]["y"] + pistons[1]["h"]
        require(right_bot - left_bot == 50, f"Piston level diff drift: {right_bot - left_bot}")
        label_texts = " | ".join(lb["text"] for lb in svg["labels"])
        for tok in ("50 cm", "200 cm²", "1000 cm²", "800 kg/m³"):
            require(tok in label_texts, f"Missing hydraulic label {tok!r}")
        load_block = next(r for r in svg["rects"] if r.get("label") == "180 kg")
        require(load_block is not None, "Missing 180 kg load block")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, f1)
    assert_solution_grounded(q, ["18\\,000", "4\\,000", "14\\,000", "280"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pascal_hydraulic_offset", res, q["answer"], True, True, True)


@mc_verifier("FIZ-03-06")
def verify_fiz_03_06(q: dict[str, Any]) -> VerificationRecord:
    v_cap = Fraction(10)
    v_liq = Fraction(92, 10)
    v_gap = v_cap - v_liq
    d_liq = Fraction(1000)
    m_k = Fraction(32, 10)
    d_k = Fraction(1600)
    g = Fraction(10)

    v_k_m3 = m_k / d_k
    v_k_l = v_k_m3 * 1000
    require(d_k > d_liq, "Object K must sink")
    require(v_k_l > v_gap, "Overflow must occur")

    v_overflow_l = v_k_l - v_gap
    v_overflow_m3 = v_overflow_l / 1000
    g_overflow = v_overflow_m3 * d_liq * g
    g_k = m_k * g
    delta_g = g_k - g_overflow

    # Dual cross-check via bottom normal force + retained gap liquid
    f_k = v_k_m3 * d_liq * g
    n_bot = g_k - f_k
    retained_gap_weight = (v_gap / 1000) * d_liq * g
    require(n_bot + retained_gap_weight == delta_g, "Dual-method overflow balance mismatch")
    require(v_k_l == 2 and v_overflow_l == Fraction(6, 5), "Volume checks failed")
    require(delta_g == 20, f"Unexpected delta_g={delta_g}")

    res = assert_answer_matches(q, delta_g)
    assert_solution_grounded(q, ["2{,}0", "0{,}8", "1{,}2", "32", "12", "20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "archimedes_overflow_gap", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-07")
def verify_fiz_03_07(q: dict[str, Any]) -> VerificationRecord:
    p0_kpa = Fraction(100)
    h1, p1_kpa = Fraction(5), Fraction(130)
    h2, p2_kpa = Fraction(10), Fraction(180)
    g = Fraction(10)

    d_x = ((p1_kpa - p0_kpa) * 1000) / (h1 * g)
    d_y = ((p2_kpa - p1_kpa) * 1000) / ((h2 - h1) * g)
    require(d_x == 600 and d_y == 1000, f"Density mismatch: d_x={d_x}, d_y={d_y}")
    require(d_x < d_y, "Layering unstable")

    # Block suspended in Y -> d_block = d_y; released in X -> downward accel
    d_block = d_y
    a = ((d_block - d_x) * g) / d_block
    require(a == 4, f"Unexpected acceleration a={a}")
    # Ensure F_K/m != a (no accidental coincidence!)
    require((d_x * g) / d_block != a, "Accidental F_K/m == a coincidence detected")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-03-07 svg must be coordinatePlot")
        pts = svg["polylines"][0]["points"]
        require(pts == [[0, 100], [5, 130], [10, 180]], f"P-h polyline drift: {pts}")
        labeled = {(p["x"], p["y"]): p["label"] for p in svg["points"]}
        require(labeled[(0, 100)] == "P₀" and labeled[(5, 130)] == "A" and labeled[(10, 180)] == "B", "Point drift")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, a)
    assert_solution_grounded(q, ["100", "30", "600", "50", "1\\,000", "4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ph_plot_buoyancy_accel", res, q["answer"], True, True, True)


@mc_verifier("FIZ-03-08")
def verify_fiz_03_08(q: dict[str, Any]) -> VerificationRecord:
    H = Fraction(20)
    h_x = Fraction(12)
    h_y = Fraction(8)
    d_x = Fraction(800)
    d_y = Fraction(1600)
    z0 = Fraction(10)
    area_ratio = Fraction(3)  # A / S = 3

    d_k = (h_x * d_x + h_y * d_y) / H
    require(d_x < d_k < d_y, "Block must straddle interface")
    require(d_k == 1120, f"Unexpected d_k={d_k}")

    h_y_new = H * (d_k / d_y)
    delta_sub = h_y_new - h_y
    # Volume conservation: A*y0 - S*h_y = A*y1 - S*h_y_new => delta_y = delta_sub / area_ratio
    delta_y = delta_sub / area_ratio
    delta_z = delta_y - delta_sub
    z1 = z0 + delta_z

    # Dual cross-check via annular area (A - S) = 2S!
    # Net displacement pushed downward below old level y0 is (-delta_z)*S = 4S; divided by annulus 2S gives delta_y = 2 cm!
    require((-delta_z) / (area_ratio - 1) == delta_y, "Annular displacement cross-check failed")
    require(h_y_new == 14 and delta_sub == 6 and delta_y == 2, "Intermediate height mismatch")
    require(delta_z == -4 and z1 > 0, f"Unexpected delta_z={delta_z}, z1={z1}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "FIZ-03-08 svg must be fluidDiagram")
        tank_rect_y = next(r for r in svg["rects"] if r.get("fill") == "#BAE6FD")
        block = next(r for r in svg["rects"] if r.get("label") == "K")
        require(tank_rect_y["w"] == 3 * block["w"], f"Area ratio A=3S drift: {tank_rect_y['w']} vs {block['w']}")
        require(block["h"] == 20 * 3, f"Block height drift: {block['h']}")
        labels_txt = " | ".join(lb["text"] for lb in svg["labels"])
        for tok in ("12 cm", "8 cm", "10 cm", "A = 3S", "800", "1600"):
            require(tok in labels_txt, f"Missing SVG token {tok!r}")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, "4 cm alçalır")
    assert_solution_grounded(q, ["1\\,120", "14", "6", "2", "-4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_liquid_finite_tank", res, q["answer"], True, True, True)


@mc_verifier("FIZ-03-09")
def verify_fiz_03_09(q: dict[str, Any]) -> VerificationRecord:
    a1 = Fraction(80, 10000)
    a2 = Fraction(20, 10000)
    d = Fraction(1000)
    g = Fraction(10)
    q1 = Fraction(8, 1000)
    q2 = Fraction(16, 1000)

    v1 = q1 / a1
    v2 = q1 / a2
    dp1 = Fraction(1, 2) * d * (v2 * v2 - v1 * v1)
    dh1 = dp1 / (d * g)

    v1_new = q2 / a1
    v2_new = q2 / a2
    dp2 = Fraction(1, 2) * d * (v2_new * v2_new - v1_new * v1_new)
    dh2 = dp2 / (d * g)

    # Dual cross-check: dh scales quadratically with Q
    require(dh2 == 4 * dh1, "Quadratic flow scaling check failed")
    require(v1 == 1 and v2 == 4 and dh1 == Fraction(3, 4), "State 1 mismatch")
    require(v1_new == 2 and v2_new == 8 and dp2 == 30000 and dh2 == 3, "State 2 mismatch")

    res = assert_answer_matches(q, dh2)
    assert_solution_grounded(q, ["7\\,500", "0{,}75", "8", "30\\,000", "3{,}0"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bernoulli_venturi_scaling", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-10")
def verify_fiz_03_10(q: dict[str, Any]) -> VerificationRecord:
    s_m2 = Fraction(200, 10000)
    d_su = Fraction(1000)
    g = Fraction(10)

    # Foam K (initially tied fully submerged)
    v_k_l = Fraction(8, 10)
    d_k = Fraction(250)
    v_k_final_l = v_k_l * (d_k / d_su)
    dv_k_l = v_k_final_l - v_k_l

    # Raft L + Metal M
    m_l = Fraction(12, 10)
    d_l = Fraction(400)
    v_l_l = (m_l / d_l) * 1000
    m_m = Fraction(15, 10)
    d_m = Fraction(5000)
    v_m_l = (m_m / d_m) * 1000
    require(m_l + m_m < v_l_l, "Raft+metal must float initially")

    v_disp_before_l = m_l + m_m  # in water (1 kg/L)
    v_disp_after_l = m_l + v_m_l
    dv_lm_l = v_disp_after_l - v_disp_before_l

    dv_tot_m3 = (dv_k_l + dv_lm_l) / 1000
    dh_drop_cm = (-dv_tot_m3 / s_m2) * 100

    # Dual cross-check via force removed from fluid support
    tension_k = (v_k_l / 1000) * (d_su - d_k) * g
    normal_m = m_m * g - (v_m_l / 1000) * d_su * g
    dp_drop = (tension_k + normal_m) / s_m2
    dh_drop_cm_check = (dp_drop / (d_su * g)) * 100

    require(tension_k == 6 and normal_m == 12 and dp_drop == 900, "Bottom-force check failed")
    require(dh_drop_cm == dh_drop_cm_check == 9, f"Height drop mismatch: {dh_drop_cm} vs {dh_drop_cm_check}")

    res = assert_answer_matches(q, dh_drop_cm)
    assert_solution_grounded(q, ["0{,}2", "-0{,}6", "0{,}3", "-1{,}2", "-1{,}8", "9", "900"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "buoyancy_cut_and_drop", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-11")
def verify_fiz_03_11(q: dict[str, Any]) -> VerificationRecord:
    p0_sea = Fraction(76)
    p0_high = Fraction(64)
    p_x = p0_sea + 12
    p_y = Fraction(50)

    h_x_high = p_x - p0_high
    h_y_high = p_y  # closed vacuum manometer independent of P0
    h_xy = abs(p_x - p_y)

    # SI cross-check (1 cmHg = 1360 Pa)
    pa_per_cmhg = Fraction(1, 100) * 13600 * 10
    require((p_x * pa_per_cmhg - p0_high * pa_per_cmhg) / pa_per_cmhg == h_x_high, "SI check X failed")
    require((p_x * pa_per_cmhg - p_y * pa_per_cmhg) / pa_per_cmhg == h_xy, "SI check XY failed")
    require((h_x_high, h_y_high, h_xy) == (24, 50, 38), "Manometer triple mismatch")

    assert_unique_options(q)
    res = assert_answer_matches(q, (24, 50, 38))
    assert_solution_grounded(q, ["88", "50", "24", "38", "(24, 50, 38)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "manometer_altitude_triple", res, q["answer"], False, True, True)


@mc_verifier("FIZ-03-12")
def verify_fiz_03_12(q: dict[str, Any]) -> VerificationRecord:
    s1 = Fraction(30)  # cm^2
    s2 = Fraction(10)  # cm^2
    d_su = Fraction(1000)
    d_y = Fraction(800)
    v_y = Fraction(200)  # cm^3

    h_y = v_y / s2
    dh_su = h_y * (d_y / d_su)
    # Volume conservation: s1*y = s2*x and x + y = dh_su
    y = dh_su * s2 / (s1 + s2)
    x = dh_su * s1 / (s1 + s2)
    oil_top_rise = h_y - x

    # Dual cross-checks: water volume shifted and total fluid volume above initial line == v_y
    require(s1 * y == s2 * x, "Water volume conservation failed")
    require(s1 * y + s2 * oil_top_rise == v_y, "Total volume above datum != V_y")
    require(h_y == 20 and dh_su == 16 and x == 12 and y == 4, "Intermediate heights mismatch")
    require(oil_top_rise == 8, f"Unexpected oil_top_rise={oil_top_rise}")

    res = assert_answer_matches(q, oil_top_rise)
    assert_solution_grounded(q, ["20", "16", "12", "4", "8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "asymmetric_utube_oil", res, q["answer"], False, True, True)


@oe_verifier("FIZ-03-OE1")
def verify_fiz_03_oe1(oe: dict[str, Any]) -> VerificationRecord:
    p0_kpa = Fraction(100)
    H = Fraction(5)
    d = Fraction(1200)
    g = Fraction(10)
    h_k = Fraction(3)
    v_k = Fraction(6, 100)  # 0.06 m^3 = 60 L
    d_k = Fraction(500)
    h_p = Fraction(4)
    s1 = Fraction(4, 100)
    s2 = Fraction(1, 100)

    # Part a
    p_liq_bot_kpa = (H * d * g) / 1000
    p_bot_abs_kpa = p0_kpa + p_liq_bot_kpa
    p_k_gauge_kpa = (h_k * d * g) / 1000
    require(p_bot_abs_kpa == 160 and p_k_gauge_kpa == 36, "Part a mismatch")

    # Part b
    g_k = v_k * d_k * g
    f_k = v_k * d * g
    tension = f_k - g_k
    require(g_k == 300 and f_k == 720 and tension == 420, "Part b mismatch")

    # Part c
    dp_port_pa = h_p * d * g
    p_in_kpa = p0_kpa + dp_port_pa / 1000
    f1 = dp_port_pa * s1
    f2 = dp_port_pa * s2
    require(f1 / s1 == f2 / s2 == dp_port_pa, "Pascal check failed")
    require(p_in_kpa == 148 and dp_port_pa == 48000 and f1 == 1920 and f2 == 480, "Part c mismatch")

    # Part d
    v_batan_m3 = v_k * (d_k / d)
    v_batan_l = v_batan_m3 * 1000
    require(v_batan_m3 * d * g == g_k, "Floating equilibrium check failed")
    require(v_batan_l == 25, "Part d floating volume mismatch")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "FIZ-03-OE1 svg must be fluidDiagram")
        # Tank liquid: y=42..192 -> 150 px = 5.0 m => 30 px/m
        liq = next(r for r in svg["rects"] if r.get("fill") == "#BAE6FD")
        require(liq["h"] == 150, f"Tank height drift: {liq['h']}")
        buoy = next(r for r in svg["rects"] if r.get("label") == "K")
        buoy_cy = buoy["y"] + buoy["h"] / 2
        require(buoy_cy - liq["y"] == 90, f"Buoy depth drift: {buoy_cy - liq['y']} != 90 (3.0 m)")
        pipe = next(r for r in svg["rects"] if r.get("fill") == "#E0F2FE")
        pipe_cy = pipe["y"] + pipe["h"] / 2
        require(pipe_cy - liq["y"] == 120, f"Port depth drift: {pipe_cy - liq['y']} != 120 (4.0 m)")
        lbls = " | ".join(lb["text"] for lb in svg["labels"])
        for tok in ("100 kPa", "1200 kg/m³", "3,0 m", "4,0 m", "5,0 m", "0,04 m²", "0,01 m²"):
            require(tok in lbls, f"Missing OE SVG token {tok!r}")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(oe, [160, 36, 300, 720, 420, 148, 48, 480, 25, "Bernoulli"])
    return VerificationRecord(oe["id"], "OE", "tank_buoy_pascal_bernoulli", "160,36,420,480,25", "12pt", True, True, True)
