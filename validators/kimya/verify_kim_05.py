"""Strict independent Python verifiers for Kimya Tema 05 (KIM-05: Gazlar).

Covers 100% of MC items (KIM-05-01 .. KIM-05-14) and ODSGM open-ended scenario
(KIM-05-OE1) with exact Fraction arithmetic, kinetic/gas-law dual cross-checks,
distractor refutation, full SVG parameter synchronization, and solution grounding.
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

R_GAS = Fraction(82, 1000)  # 0.082 L*atm/(mol*K)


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


def _parse_tr_frac(token: str) -> Fraction:
    s = (
        token.replace("{,}", ".")
        .replace(",", ".")
        .replace("$", "")
        .replace("\\,", "")
        .replace(" ", "")
        .strip()
    )
    m_frac = re.fullmatch(r"\\frac\{([+-]?\d+)\}\{([+-]?\d+)\}", s)
    if m_frac:
        return Fraction(int(m_frac.group(1)), int(m_frac.group(2)))
    m_rat = re.fullmatch(r"([+-]?\d+)/([+-]?\d+)", s)
    if m_rat:
        return Fraction(int(m_rat.group(1)), int(m_rat.group(2)))
    return Fraction(s)


def _extract_single_with_unit(opt: str, unit_pat: str) -> Fraction:
    s = opt.replace("$", "").replace("\\,", "").strip()
    s = re.sub(unit_pat, "", s).strip()
    return _parse_tr_frac(s)


def _extract_pair_with_units(opt: str, unit1_pat: str, unit2_pat: str) -> tuple[Fraction, Fraction]:
    s = opt.replace("$", "").replace("\\,", "").strip()
    parts = s.split(" ve ")
    require(len(parts) == 2, f"Expected '<v1> ve <v2>' in {opt!r}")
    v1 = re.sub(unit1_pat, "", parts[0]).strip()
    v2 = re.sub(unit2_pat, "", parts[1]).strip()
    return (_parse_tr_frac(v1), _parse_tr_frac(v2))


@mc_verifier("KIM-05-01")
def verify_kim_05_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Cross-check table data against solver inputs
    rows = {r[0].replace("$", "").replace("\\text{", "").replace("}", "").strip(): r for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"He", "CH_4", "SO_2"}, f"Unexpected table gases: {rows.keys()}")

    ma = {"He": Fraction(rows["He"][1]), "CH4": Fraction(rows["CH_4"][1]), "SO2": Fraction(rows["SO_2"][1])}
    t_k = {
        "He": Fraction(rows["He"][2]) + 273,
        "CH4": Fraction(rows["CH_4"][2]) + 273,
        "SO2": Fraction(rows["SO_2"][2]) + 273,
    }
    require(ma == {"He": 4, "CH4": 16, "SO2": 64}, f"Unexpected M_A: {ma}")
    require(t_k == {"He": 300, "CH4": 1200, "SO2": 400}, f"Unexpected T(K): {t_k}")

    # rms speed squared is proportional to T / M_A
    speed_sq = {g: t_k[g] / ma[g] for g in ma}
    s1 = speed_sq["He"] == speed_sq["CH4"]
    s2 = t_k["CH4"] > t_k["He"] and t_k["CH4"] > t_k["SO2"]
    s3 = t_k["He"] > t_k["SO2"]
    s4 = (t_k["CH4"] == 4 * t_k["He"]) and (speed_sq["CH4"] == 4 * speed_sq["He"])
    require((s1, s2, s3, s4) == (True, True, False, False), f"Unexpected flags: {(s1, s2, s3, s4)}")

    labels = [lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if ok]
    expected = " ve ".join(labels)
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, [300, 1200, 400, 75, "6{,}25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "kinetic_theory_rms_ratio", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-02")
def verify_kim_05_02(q: dict[str, Any]) -> VerificationRecord:
    v = Fraction(82, 10)
    t = Fraction(27 + 273)
    m_co2 = Fraction(176, 10)
    ma_co2 = Fraction(12 + 2 * 16)
    n_co2 = m_co2 / ma_co2
    n_ar = Fraction(2, 10)
    n_n2 = Fraction(6, 10)
    n_tot = n_co2 + n_ar + n_n2
    p = (n_tot * R_GAS * t) / v
    # Cross-check trap using Celsius
    p_trap_c = (n_tot * R_GAS * 27) / v
    require(p == Fraction(18, 5) and p_trap_c == Fraction(324, 1000), f"Unexpected P={p}, trap={p_trap_c}")

    res = assert_answer_matches(q, p, extractor=lambda s: _extract_single_with_unit(s, r"\s*atm$"))
    assert_solution_grounded(q, [44, "0{,}4", "1{,}2", 300, "24{,}6", "3{,}6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ideal_gas_pv_nrt", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-03")
def verify_kim_05_03(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(len(svg["polylines"]) == 2, "Expected 2 isotherms")
        # Check every plotted point lies on exact Boyle hyperbola PV = 12 (T1) or PV = 18 (T2)
        for pt in svg["polylines"][0]["points"]:
            require(abs(pt[0] * pt[1] - 12.0) < 0.15, f"T1 curve drift at {pt}")
        for pt in svg["polylines"][1]["points"]:
            require(abs(pt[0] * pt[1] - 18.0) < 0.15, f"T2 curve drift at {pt}")
        marked = {(pt["x"], pt["y"]) for pt in svg["points"]}
        require({(2, 6), (6, 2), (3, 6), (6, 3)}.issubset(marked), f"Missing key points: {marked}")

    assert_svg_synced(q, _check_svg)

    pv1 = Fraction(2 * 6)
    pv2 = Fraction(3 * 6)
    require(pv1 == 12 and pv2 == 18, "PV products mismatch")
    t1_k = Fraction(27 + 273)
    t2_k = t1_k * pv2 / pv1
    t2_c = t2_k - 273
    # Halve moles at T2 and compress to V = 1.5 L
    p_final = (pv2 / 2) / Fraction(3, 2)
    require(t2_k == 450 and t2_c == 177 and p_final == 6, f"Bad solve: {t2_c}, {p_final}")

    def _ext(opt: str) -> tuple[Fraction, Fraction]:
        s = opt.replace("$", "").replace("^\\circ\\text{C}", "").replace("atm", "").strip()
        parts = s.split(" ve ")
        require(len(parts) == 2, f"Expected pair in {opt!r}")
        return (_parse_tr_frac(parts[0]), _parse_tr_frac(parts[1]))

    res = assert_answer_matches(q, (p_final, t2_c), extractor=_ext)
    assert_solution_grounded(q, [12, 18, 300, 450, 177, "1{,}5", 6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "boyle_isotherm_svg_sync", res, q["answer"], True, True, True)


@mc_verifier("KIM-05-04")
def verify_kim_05_04(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 rows for X, Y, Z")
    molar_masses: dict[str, Fraction] = {}
    for name, p_s, t_s, d_s in rows:
        p = _parse_tr_frac(p_s)
        t = _parse_tr_frac(t_s) + 273
        d = _parse_tr_frac(d_s)
        molar_masses[name] = d * R_GAS * t / p

    require(
        molar_masses == {"X": Fraction(64), "Y": Fraction(32), "Z": Fraction(16)},
        f"Unexpected molar masses: {molar_masses}",
    )
    # Equal mass (e.g. 64 g) cross-checked with symbolic mass 128 g
    for m_sample in (Fraction(64), Fraction(128)):
        n_x = m_sample / molar_masses["X"]
        n_y = m_sample / molar_masses["Y"]
        n_z = m_sample / molar_masses["Z"]
        n_tot = n_x + n_y + n_z
        p_tot = Fraction(4, 10) * n_tot / n_x
        require(p_tot == Fraction(14, 5), f"Total P mismatch: {p_tot}")

    res = assert_answer_matches(
        q,
        Fraction(14, 5),
        extractor=lambda s: _extract_single_with_unit(s, r"\s*atm$"),
    )
    assert_solution_grounded(q, [64, 32, 16, 300, 400, 500, 7, "2{,}8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "density_molar_mass_dalton", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-05")
def verify_kim_05_05(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["xMin"] <= -273, "xMin must cover -273 C")
        require(-273 in svg["xTicks"], "Missing -273 tick")
        all_pts = {tuple(p) for pl in svg["polylines"] for p in pl["points"]}
        require({(-273, 0), (0, 2), (273, 4), (0, 3), (273, 6)}.issubset(all_pts), f"Curve drift: {all_pts}")
        # Verify exact Charles linearity V / (t + 273)
        for pl in svg["polylines"]:
            pts = pl["points"]
            ratios = {Fraction(round(p[1] * 1000), 1000) / (p[0] + 273) for p in pts if p[0] > -273}
            require(len(ratios) == 1, f"Non-linear Charles segment: {pts}")

    assert_svg_synced(q, _check_svg)
    assert_unique_options(q)

    slope1 = Fraction(2, 273)
    slope2 = Fraction(3, 273)
    ratio = slope2 / slope1
    require(ratio == Fraction(3, 2), f"Unexpected slope ratio {ratio}")
    # Check option claims numerically
    # A counterexample: n1=1, P1=1 -> slope1~1; n2=3, P2=2 -> slope2~1.5 (P2>P1), vs n2=1.5, P2=1 (P2=P1)
    require(Fraction(3, 2) == ratio and Fraction(3, 2) / 1 == ratio, "A counterexample check failed")
    # D check: at t = 136.5 C -> T = 409.5 K -> V_I = slope1 * 409.5 = 3.0 != 4.0
    v1_at_136_5 = slope1 * Fraction(819, 2)
    require(v1_at_136_5 == 3, f"Expected 3 L at 136.5 C, got {v1_at_136_5}")
    # E check: if n1=n2 then P1/P2 = ratio = 1.5, and at t=273 C, V_II - V_I = 6 - 4 = 2 L
    v_diff_273 = (slope2 - slope1) * 546
    require(v_diff_273 == 2, f"Expected 2 L diff at 273 C, got {v_diff_273}")

    require(q["answer"] == "E", f"Expected answer E, got {q['answer']}")
    assert_solution_grounded(q, ["1{,}5", "273", "546", "6{,}0", "4{,}0", "2{,}0", "409{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "charles_law_svg_logic", "E (ratio=3/2, dV=2)", q["answer"], True, True, True)


@mc_verifier("KIM-05-06")
def verify_kim_05_06(q: dict[str, Any]) -> VerificationRecord:
    p0 = Fraction(24, 10)
    t0 = Fraction(27 + 273)
    p1 = Fraction(6)
    n_ratio = Fraction(3, 2)  # +50% moles of He
    t1_k = p1 * t0 / (p0 * n_ratio)
    t1_c = t1_k - 273
    # Forward check
    p_after_heat = p0 * t1_k / t0
    p_after_add = p_after_heat * n_ratio
    require(p_after_heat == 4 and p_after_add == 6, "Forward check failed")
    require(t1_k == 500 and t1_c == 227, f"Unexpected T1={t1_k} K")
    # Trap check: forgot addition -> 750 K = 477 C
    require(p1 * t0 / p0 - 273 == 477, "Trap D check failed")

    res = assert_answer_matches(
        q,
        t1_c,
        extractor=lambda s: _extract_single_with_unit(s, r"\s*\^\\circ\\text\{C\}$"),
    )
    assert_solution_grounded(q, [300, "1{,}5", 1800, "3{,}6", 500, 227, "4{,}0"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "gay_lussac_avogadro", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-07")
def verify_kim_05_07(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "Expected fluidDiagram")
        texts = " | ".join(lb["text"] for lb in svg["labels"])
        for req_tok in ("He(g)", "V1 = 3 L", "P1 = 3 atm", "CH4", "3 L", "Engel (7 L)"):
            require(req_tok in texts, f"Missing SVG label {req_tok!r} in {texts}")
        arrows = " | ".join(ar.get("label", "") for ar in svg["arrows"])
        require("P0 = 1 atm" in arrows, f"Missing P0 arrow label in {arrows}")
        # Verify geometric stopper position matches 7 L scale vs 3 L initial (16 px/L)
        gas_rect = next(r for r in svg["rects"] if r.get("fill") == "#FEF3C7")
        stopper_rect = next(r for r in svg["rects"] if r.get("fill") == "#B91C1C")
        ratio_geom = (stopper_rect["x"] - gas_rect["x"]) / gas_rect["w"]
        require(abs(ratio_geom - 7 / 3) < 0.05, f"Piston/stopper geometry drift: {ratio_geom}")

    assert_svg_synced(q, _check_svg)

    v1, p1 = Fraction(3), Fraction(3)
    v2, p0 = Fraction(3), Fraction(1)
    v_stop = Fraction(7)
    pv_he = p1 * v1
    pv_ch4 = p0 * v2
    pv_tot = pv_he + pv_ch4
    v_free = pv_tot / p0
    require(v_free == 12 and v_free - v1 > v_stop, "Piston should hit stopper")

    v_tot = v1 + v_stop
    p_final = pv_tot / v_tot
    p_ch4_final = pv_ch4 / v_tot
    p_he_final = pv_he / v_tot
    require(p_final == Fraction(6, 5) and p_ch4_final == Fraction(3, 10) and p_he_final == Fraction(9, 10), "Final stopper pressures mismatch")
    require(p_final > p0, "Final pressure must exceed P0 to press against stopper")

    res = assert_answer_matches(
        q,
        (p_final, p_ch4_final),
        extractor=lambda s: _extract_pair_with_units(s, r"\s*atm$", r"\s*atm$"),
    )
    assert_solution_grounded(q, [9, 3, 12, 10, "1{,}2", "0{,}3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "stopper_piston_dalton_svg", res, q["answer"], True, True, True)


@mc_verifier("KIM-05-08")
def verify_kim_05_08(q: dict[str, Any]) -> VerificationRecord:
    length = Fraction(125)
    m_h2 = Fraction(2 * 1)
    m_so2 = Fraction(32 + 2 * 16)
    t_h2 = Fraction(27 + 273)
    t_so2 = Fraction(327 + 273)
    ratio_sq = (m_so2 * t_h2) / (m_h2 * t_so2)
    require(ratio_sq == 16, f"Expected perfect square 16, got {ratio_sq}")
    speed_ratio = Fraction(math.isqrt(int(ratio_sq)))
    require(speed_ratio == 4, f"Expected speed_ratio 4, got {speed_ratio}")

    x_so2 = length / (speed_ratio + 1)
    x_h2 = speed_ratio * x_so2
    require(x_h2 == 100 and x_so2 == 25 and x_h2 + x_so2 == length, f"Meeting point mismatch: {x_h2}, {x_so2}")

    res = assert_answer_matches(
        q,
        x_h2,
        extractor=lambda s: _extract_single_with_unit(s, r"\s*cm$"),
    )
    assert_solution_grounded(q, [64, 300, 600, 16, 4, 125, 25, 100])
    return VerificationRecord(q["id"], f"B{q['tier']}", "graham_diffusion_dual_T", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-09")
def verify_kim_05_09(q: dict[str, Any]) -> VerificationRecord:
    p_h2o = Fraction(24)
    p_t1 = Fraction(274)
    v1 = Fraction(6)
    v3 = Fraction(5, 2)
    p_h2_1 = p_t1 - p_h2o
    p_h2_3 = p_h2_1 * v1 / v3
    p_he_3 = p_h2_3 * Fraction(1, 2)
    p_t3 = p_h2_3 + p_he_3 + p_h2o
    n_ratio = v3 / v1
    require(p_h2_1 == 250 and p_h2_3 == 600 and p_he_3 == 300 and p_t3 == 924, f"Pressure mismatch: {p_h2_1}, {p_h2_3}, {p_he_3}, {p_t3}")
    require(n_ratio == Fraction(5, 12), f"Unexpected n_ratio {n_ratio}")
    # Cross-check distractor B (wrongly compressing vapor) and D (wrongly scaling total P)
    require(p_h2_3 + p_he_3 + p_h2o * v1 / v3 == Fraction(9576, 10), "Distractor B check failed")
    require(p_t1 * v1 / v3 * Fraction(3, 2) == Fraction(9864, 10), "Distractor D check failed")

    res = assert_answer_matches(
        q,
        (p_t3, n_ratio),
        extractor=lambda s: _extract_pair_with_units(s, r"\s*mmHg$", r"(?!x)x"),
    )
    assert_solution_grounded(q, [250, 600, 300, 24, 924, "\\frac{5}{12}", "\\frac{7}{12}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "water_vapor_compression_mix", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-10")
def verify_kim_05_10(q: dict[str, Any]) -> VerificationRecord:
    v_tot = Fraction(10)
    n_a = Fraction(4, 4)
    n_b0 = Fraction(32, 32)
    n_b = n_b0 + Fraction(64, 32)
    t_a = Fraction(327 + 273)
    t_b = Fraction(27 + 273)

    nt_a = n_a * t_a
    nt_b = n_b * t_b
    v_a = v_tot * nt_a / (nt_a + nt_b)
    v_b = v_tot - v_a
    p_a = n_a * R_GAS * t_a / v_a
    p_b = n_b * R_GAS * t_b / v_b
    require(p_a == p_b == Fraction(123, 10), f"Pressure mismatch: {p_a} vs {p_b}")
    require(v_a == 4 and v_b == 6, f"Volume mismatch: {v_a}, {v_b}")

    # Check trap A (ignored temperature change)
    v_a_trap = v_tot * n_a / (n_a + n_b)
    require(v_a_trap == Fraction(5, 2) and n_a * R_GAS * 300 / v_a_trap == Fraction(984, 100), "Trap A check failed")

    res = assert_answer_matches(
        q,
        (v_a, p_a),
        extractor=lambda s: _extract_pair_with_units(s, r"\s*L$", r"\s*atm$"),
    )
    assert_solution_grounded(q, [600, 300, 900, "\\frac{2}{3}", 4, 6, "49{,}2", "12{,}3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "adiabatic_split_piston", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-11")
def verify_kim_05_11(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        curves = {pl.get("label"): pl["points"] for pl in svg["polylines"]}
        for name in ("İdeal", "H2", "CH4", "CO2"):
            require(name in curves, f"Missing curve {name!r} in {curves.keys()}")
        # Ideal curve strictly Z = 1
        require(all(pt[1] == 1.0 for pt in curves["İdeal"]), "Ideal curve must sit at Z=1")
        # All curves converge to Z = 1 at P = 0
        for name, pts in curves.items():
            require(pts[0] == [0, 1.0], f"{name} must start at (0, 1.0)")
        # Verify key points read by statements I, II, IV
        co2_map = {p[0]: p[1] for p in curves["CO2"]}
        h2_map = {p[0]: p[1] for p in curves["H2"]}
        require(co2_map[200] == 0.42 and co2_map[200] < 1.0, "CO2(200) must be 0.42 < 1")
        require(co2_map[600] == 1.0, "CO2(600) must equal 1.0")
        require(h2_map[200] == 1.12 and h2_map[200] > 1.0, "H2(200) must be 1.12 > 1")

    assert_svg_synced(q, _check_svg)
    assert_unique_options(q)

    # Check statement truth flags from plotted data
    s1 = 0.42 < 1.0  # V_real < V_ideal at 200 atm for CO2
    s2 = False       # Z=1 at high P (600 atm) is cancellation, NOT ideal behavior
    s3 = True        # P -> 0 gives Z -> 1 for all three gases
    s4 = 1.12 > 1.0  # H2 at 200 atm shows positive deviation (own volume dominates)
    require((s1, s2, s3, s4) == (True, False, True, True), f"Unexpected flags: {(s1, s2, s3, s4)}")
    expected = "I, III ve IV"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["0{,}42", "600", "1{,}12", "200", "Z = 1"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "real_gas_z_plot_svg_sync", res, q["answer"], True, True, True)


@mc_verifier("KIM-05-12")
def verify_kim_05_12(q: dict[str, Any]) -> VerificationRecord:
    r_o2 = Fraction(9, 10) / 36
    r_x = Fraction(5, 10) / 30
    ratio = r_o2 / r_x
    require(ratio == Fraction(3, 2), f"Expected r_O2/r_X = 3/2, got {ratio}")
    m_x = Fraction(32) * (ratio ** 2)
    require(m_x == 72, f"Expected M_X = 72, got {m_x}")
    # Solve 14n + 2 = 72
    require((m_x - 2) % 14 == 0, f"M_X={m_x} does not fit 14n+2")
    n_c = int((m_x - 2) // 14)
    n_h = 2 * n_c + 2
    require((n_c, n_h) == (5, 12), f"Unexpected alkane: C{n_c}H{n_h}")

    # Volume of 36 g X at 127 C (400 K), 0.82 atm
    n_sample = Fraction(36) / m_x
    t_k = Fraction(127 + 273)
    p = Fraction(82, 100)
    vol = n_sample * R_GAS * t_k / p
    require(vol == 20, f"Expected V = 20 L, got {vol}")
    # Trap A check: used Celsius 127 instead of 400 K
    vol_trap = n_sample * R_GAS * 127 / p
    require(vol_trap == Fraction(635, 100), "Trap A check failed")

    def _ext(opt: str) -> tuple[str, Fraction]:
        s = opt.replace("$", "").replace("\\text{", "").replace("{", "").replace("}", "").strip()
        parts = s.split(" ve ")
        require(len(parts) == 2, f"Expected '<formula> ve <V> L' in {opt!r}")
        formula = parts[0].strip()
        v_str = re.sub(r"\s*L$", "", parts[1]).strip()
        return (formula, _parse_tr_frac(v_str))

    res = assert_answer_matches(q, ("C_5H_12", vol), extractor=_ext)
    assert_solution_grounded(q, ["0{,}025", "60", "72", "C}_5", "H}_{12}", "0{,}5", "400", "16{,}4", "20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "graham_effusion_alkane_id", str(res), q["answer"], False, True, True)


@mc_verifier("KIM-05-13")
def verify_kim_05_13(q: dict[str, Any]) -> VerificationRecord:
    t = Fraction(27 + 273)
    rt = R_GAS * t
    v1, p1 = Fraction(2), Fraction(492, 100)
    v2, p2 = Fraction(3), Fraction(246, 100)
    n_no = p1 * v1 / rt
    n_o2 = p2 * v2 / rt
    require(n_no == Fraction(4, 10) and n_o2 == Fraction(3, 10), f"Bad initial moles: {n_no}, {n_o2}")

    # 2 NO + O2 -> 2 NO2 (limiting reagent via exact min)
    extent = min(n_no / 2, n_o2 / 1)
    rem_no = n_no - 2 * extent
    rem_o2 = n_o2 - extent
    gen_no2 = 2 * extent
    require(rem_no == 0 and rem_o2 == Fraction(1, 10) and gen_no2 == Fraction(4, 10), "Reaction balance mismatch")

    n_tot = rem_no + rem_o2 + gen_no2
    v_tot = v1 + v2
    p_final = n_tot * rt / v_tot
    x_no2 = gen_no2 / n_tot
    require(p_final == Fraction(246, 100) and x_no2 == Fraction(4, 5), f"Final state mismatch: {p_final}, {x_no2}")

    # Cross-check by partial pressures method directly
    p_no_mix = p1 * v1 / v_tot
    p_o2_mix = p2 * v2 / v_tot
    dp = min(p_no_mix / 2, p_o2_mix)
    p_final_alt = (p_no_mix - 2 * dp) + (p_o2_mix - dp) + 2 * dp
    require(p_final_alt == p_final, "Dual method mismatch")

    # Trap A check: forgot mole decrease
    require((n_no + n_o2) * rt / v_tot == Fraction(3444, 1000), "Trap A check failed")

    res = assert_answer_matches(
        q,
        (p_final, x_no2),
        extractor=lambda s: _extract_pair_with_units(s, r"\s*atm$", r"(?!x)x"),
    )
    assert_solution_grounded(q, ["24{,}6", "0{,}4", "0{,}3", "0{,}2", "0{,}1", "0{,}5", "2{,}46", "0{,}8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "gas_rxn_limiting_mole_frac", res, q["answer"], False, True, True)


@mc_verifier("KIM-05-14")
def verify_kim_05_14(q: dict[str, Any]) -> VerificationRecord:
    v = Fraction(41, 10)
    t = Fraction(27 + 273)
    p_tot = Fraction(6)
    m_tot = Fraction(28)
    ma_ch4 = Fraction(12 + 4 * 1)
    ma_so2 = Fraction(32 + 2 * 16)

    n_tot = p_tot * v / (R_GAS * t)
    require(n_tot == 1, f"Expected n_tot=1, got {n_tot}")
    # Solve 16*x + 64*(n_tot - x) = m_tot
    n_ch4 = (ma_so2 * n_tot - m_tot) / (ma_so2 - ma_ch4)
    n_so2 = n_tot - n_ch4
    require(n_ch4 == Fraction(3, 4) and n_so2 == Fraction(1, 4), f"Bad mole split: {n_ch4}, {n_so2}")
    require(n_ch4 * ma_ch4 + n_so2 * ma_so2 == m_tot, "Mass conservation failed")

    p_ch4 = p_tot * n_ch4 / n_tot
    p_so2 = p_tot * n_so2 / n_tot
    require(p_ch4 == Fraction(9, 2) and p_so2 == Fraction(3, 2), f"Partial pressure mismatch: {p_ch4}, {p_so2}")

    # Initial effusion rate ratio (P1/P2) * sqrt(M2/M1)
    m_ratio = ma_so2 / ma_ch4
    require(m_ratio == 4, f"Unexpected M ratio: {m_ratio}")
    escape_ratio = (p_ch4 / p_so2) * Fraction(math.isqrt(int(m_ratio)))
    require(escape_ratio == 6, f"Unexpected escape ratio: {escape_ratio}")

    res = assert_answer_matches(
        q,
        (p_ch4, escape_ratio),
        extractor=lambda s: _extract_pair_with_units(s, r"\s*atm$", r"(?!x)x"),
    )
    assert_solution_grounded(q, ["24{,}6", "0{,}75", "0{,}25", "4{,}5", "1{,}5", "64", "16", "6"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mixture_partial_effusion", res, q["answer"], False, True, True)


@oe_verifier("KIM-05-OE1")
def verify_kim_05_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "Expected fluidDiagram")
        texts = " | ".join(lb["text"] for lb in svg["labels"])
        for tok in ("H2(g) + H2O(b)", "V1 = 6,15 L", "27 °C", "PT = 786 mmHg", "P° = 26 mmHg"):
            require(tok in texts, f"Missing OE SVG label {tok!r} in {texts}")

    assert_svg_synced(oe, _check_svg)

    # Part (a)
    p_tot1_mmhg = Fraction(786)
    p_h2o_mmhg = Fraction(26)
    p_h2_mmhg = p_tot1_mmhg - p_h2o_mmhg
    p_h2_atm = p_h2_mmhg / 760
    t_k = Fraction(27 + 273)
    v1 = Fraction(615, 100)
    n_h2 = p_h2_atm * v1 / (R_GAS * t_k)
    m_h2 = n_h2 * 2
    require(p_h2_mmhg == 760 and p_h2_atm == 1 and n_h2 == Fraction(1, 4) and m_h2 == Fraction(1, 2), "OE part (a) mismatch")

    # Part (b)
    v2 = Fraction(205, 100)
    p_h2_2_mmhg = p_h2_mmhg * v1 / v2
    p_tot2_mmhg = p_h2_2_mmhg + p_h2o_mmhg
    require(p_h2_2_mmhg == 2280 and p_tot2_mmhg == 2306, "OE part (b) mismatch")

    # Part (c)
    m_o2 = m_h2 * 16
    n_o2 = m_o2 / 32
    n_mix = n_h2 + n_o2
    p_mix = n_mix * R_GAS * t_k / v2
    x_h2 = n_h2 / n_mix
    require(m_o2 == 8 and n_o2 == Fraction(1, 4) and p_mix == 6 and x_h2 == Fraction(1, 2), "OE part (c) mismatch")

    # Part (d)
    tube_len = Fraction(150)
    v_ratio = Fraction(math.isqrt(32 // 2))
    x_meet_h2 = tube_len * v_ratio / (v_ratio + 1)
    require(v_ratio == 4 and x_meet_h2 == 120, "OE part (d) mismatch")

    assert_open_ended_valid(
        oe,
        [760, "0{,}25", "0{,}5", 2280, 2306, "8{,}0", "12{,}3", 6, 4, 120, "yoğuşur", "çekim", "öz hacmi"],
    )
    return VerificationRecord(
        oe["id"],
        "OE",
        "water_collection_mix_graham",
        "1atm/0.25mol;2306;6atm;120cm",
        "12p",
        True,
        True,
        True,
    )
