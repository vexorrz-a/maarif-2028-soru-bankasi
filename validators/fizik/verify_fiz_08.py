"""Strict independent Python verifiers for Fizik Tema 08 (Dalgalar).

Every MC question (FIZ-08-01 .. FIZ-08-12) and the ODSGM Open-Ended scenario
(FIZ-08-OE1) is verified independently using exact Fraction arithmetic,
math wave-profile cross-checks, physical invariant checks, SVG parameter
synchronization, and solution-text grounding.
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


def _parse_roman_set(opt: str) -> frozenset[str]:
    cleaned = opt.strip()
    if cleaned.startswith("Yalnız "):
        return frozenset([cleaned.removeprefix("Yalnız ").strip()])
    tokens = re.findall(r"\b(?:IV|III|II|I)\b", cleaned)
    return frozenset(tokens)


def _extract_pair_num_num(opt: str) -> tuple[Fraction, Fraction]:
    s = opt.strip().strip("()")
    left, right = [p.strip() for p in s.split(";")]
    m1 = re.search(r"(\d+(?:,\d+)?)", left)
    m2 = re.search(r"(\d+(?:,\d+)?)", right)
    require(m1 is not None and m2 is not None, f"Cannot parse pair from {opt!r}")
    return (
        Fraction(m1.group(1).replace(",", ".")),
        Fraction(m2.group(1).replace(",", ".")),
    )


def _extract_dir_and_len(opt: str) -> tuple[str, Fraction]:
    s = opt.strip().strip("()")
    left, right = [p.strip() for p in s.split(";")]
    m_dir = re.search(r"([+-]y)", left)
    m_len = re.search(r"(\d+(?:,\d+)?)", right)
    require(m_dir is not None and m_len is not None, f"Cannot parse dir/len from {opt!r}")
    return (f"{m_dir.group(1)} yönü", Fraction(m_len.group(1).replace(",", ".")))


def _extract_collision_triple(opt: str) -> tuple[Fraction, Fraction, str]:
    parts = [p.strip() for p in opt.split(";")]
    require(len(parts) == 3, f"Expected 3 semicolon parts in {opt!r}")
    m_t = re.search(r"(\d+(?:,\d+)?)", parts[0])
    m_x = re.search(r"(\d+(?:,\d+)?)", parts[1])
    require(m_t is not None and m_x is not None, f"Cannot parse t/x from {opt!r}")
    return (
        Fraction(m_t.group(1).replace(",", ".")),
        Fraction(m_x.group(1).replace(",", ".")),
        parts[2],
    )


def _wave_y(w: dict[str, Any], x: float) -> float:
    return float(w["amp"]) * math.sin((2.0 * math.pi * x) / float(w["wavelength"]) + float(w.get("phase", 0.0)))


@mc_verifier("FIZ-08-01")
def verify_fiz_08_01(q: dict[str, Any]) -> VerificationRecord:
    n_crests = 11
    dt = Fraction(5)
    n_periods = n_crests - 1
    T = dt / n_periods
    f = 1 / T

    # Crest to 4th trough after it = 0.5 + 3 = 3.5 wavelengths
    n_lambda = Fraction(7, 2)
    dist_m = Fraction(210, 100)
    lam = dist_m / n_lambda
    v = lam * f

    # Dual cross-check via v = lam / T
    require(v == lam / T, "Wave equation dual check failed")
    require(T == Fraction(1, 2) and f == 2, f"Unexpected T={T}, f={f}")
    require(lam == Fraction(3, 5), f"Unexpected lam={lam}")
    require(v == Fraction(6, 5), f"Unexpected v={v}")

    # Verify distractor origins are distinct from true speed
    traps = [
        lam * T,                        # 0.30
        (dist_m / 4) * f,               # 1.05
        lam * (Fraction(n_crests) / dt),  # 1.32
        (dist_m / 3) * f,               # 1.40
    ]
    require(all(t != v for t in traps), "Trap collided with true answer")

    res = assert_answer_matches(q, v)
    assert_solution_grounded(q, ["10", "0{,}5", "2", "3{,}5", "0{,}60", "1{,}20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "periodic_wave_eq_si", res, q["answer"], False, True, True)


@mc_verifier("FIZ-08-02")
def verify_fiz_08_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Physical classification truth table
    # (medium_solid, medium_liquid, medium_gas, longitudinal, transverse)
    wave_props = {
        "P": {"long": True, "trans": False, "solid": True, "liquid": True},
        "S": {"long": False, "trans": True, "solid": True, "liquid": False},
        "ses_hava": {"long": True, "trans": False, "solid": False, "liquid": False, "gas": True},
        "su_yuzey": {"long": True, "trans": True},
        "sarmal_yay": {"long": True, "trans": True},
    }
    s1 = wave_props["P"]["long"] and wave_props["ses_hava"]["long"]
    s2 = wave_props["su_yuzey"]["trans"] and (not wave_props["su_yuzey"]["long"])
    s3 = (not wave_props["sarmal_yay"]["long"]) and (not wave_props["P"]["long"])
    s4 = (wave_props["S"]["trans"] and not wave_props["S"]["liquid"]) and (
        wave_props["P"]["solid"] and wave_props["P"]["liquid"]
    )
    require((s1, s2, s3, s4) == (True, False, False, True), f"Unexpected truth tuple {(s1, s2, s3, s4)}")

    expected = frozenset(lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if ok)
    res = assert_answer_matches(q, expected, extractor=_parse_roman_set)
    assert_solution_grounded(q, ["boyuna", "enine", "eliptik", "S dalgaları", "I ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "wave_class_truth_table", str(sorted(expected)), q["answer"], False, True, True)


@mc_verifier("FIZ-08-03")
def verify_fiz_08_03(q: dict[str, Any]) -> VerificationRecord:
    lam_cm = Fraction(8)
    lam_m = lam_cm / 100
    dx_min_cm = Fraction(2)
    dt = Fraction(1, 2)
    f_min, f_max = Fraction(1), Fraction(3)

    valid_k = []
    for k in range(0, 10):
        dx = dx_min_cm + k * lam_cm
        v_cm_s = dx / dt
        f_hz = v_cm_s / lam_cm
        if f_min < f_hz < f_max:
            valid_k.append((k, dx, f_hz, v_cm_s / 100))

    require(len(valid_k) == 1, f"Expected unique valid mode k, got {valid_k}")
    k_sol, dx_sol, f_sol, v_m_s = valid_k[0]
    require((k_sol, dx_sol, f_sol, v_m_s) == (1, 10, Fraction(5, 2), Fraction(1, 5)), f"Mismatch {valid_k[0]}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "waveDiagram", "FIZ-08-03 svg must be waveDiagram")
        require(svg["xMax"] == 16 and svg["xStep"] == 2 and svg["maxAmp"] == 3, "Grid params drift")
        waves = svg["waves"]
        require(len(waves) == 2, "Expected 2 waves in FIZ-08-03")
        w0, w1 = waves
        require(w0["wavelength"] == 8 and w1["wavelength"] == 8, "Wavelength drift")
        require(w0["amp"] == 3 and w1["amp"] == 3, "Amplitude drift")
        require(abs(_wave_y(w0, 2.0) - 3.0) < 1e-6, "t=0 crest not at x=2 cm")
        require(abs(_wave_y(w0, 10.0) - 3.0) < 1e-6, "t=0 crest not at x=10 cm")
        require(abs(_wave_y(w1, 4.0) - 3.0) < 1e-6, "t=0.5 s crest not at x=4 cm")
        require(abs(_wave_y(w1, 2.0) - 0.0) < 1e-5, "t=0.5 s zero-up not at x=2 cm")
        require(abs(w1["phase"] - (-math.pi / 2)) < 1e-5, "Phase drift from -pi/2")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, v_m_s)
    assert_solution_grounded(q, ["0{,}08", "0{,}5", "2{,}5", "0{,}20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phase_shift_aliasing", res, q["answer"], True, True, True)


@mc_verifier("FIZ-08-04")
def verify_fiz_08_04(q: dict[str, Any]) -> VerificationRecord:
    F_K = Fraction(16)
    F_L = Fraction(27)
    lam_K = Fraction(18, 3)
    lam_L = Fraction(18, 2)
    require(lam_K == 6 and lam_L == 9, "Wavelength check failed")

    # Equal frequency => v_L / v_K = lam_L / lam_K
    v_ratio = lam_L / lam_K
    mu_ratio = (F_K / F_L) * (v_ratio ** 2)

    # Cross-check with concrete mu_K = 4, mu_L = 3
    require(math.isclose(math.sqrt(float(F_L / 3)) / math.sqrt(float(F_K / 4)), float(v_ratio)), "Sqrt speed cross-check failed")
    require(mu_ratio == Fraction(4, 3), f"Unexpected mu_ratio={mu_ratio}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "waveDiagram", "FIZ-08-04 svg must be waveDiagram")
        require(svg["xMax"] == 18 and svg["xStep"] == 3, "Axis range drift")
        by_lbl = {w["label"]: w for w in svg["waves"]}
        require({"K Yayı", "L Yayı"} <= set(by_lbl.keys()), "Missing wave labels")
        require(by_lbl["K Yayı"]["wavelength"] == 6, "K wavelength drift")
        require(by_lbl["L Yayı"]["wavelength"] == 9, "L wavelength drift")
        # Confirm 3 full cycles of K and 2 full cycles of L in 0..18
        require(18 / by_lbl["K Yayı"]["wavelength"] == 3, "K cycle count drift")
        require(18 / by_lbl["L Yayı"]["wavelength"] == 2, "L cycle count drift")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, mu_ratio)
    assert_solution_grounded(q, ["6", "9", "16", "27", "\\frac{4}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "spring_mu_ratio", res, q["answer"], True, True, True)


@mc_verifier("FIZ-08-05")
def verify_fiz_08_05(q: dict[str, Any]) -> VerificationRecord:
    n_slits = 4
    f_s = Fraction(5, 4)  # 1.25 Hz
    f_d = n_slits * f_s   # 5 Hz
    lam_1 = Fraction(32, 100) / (5 - 1)  # 0.08 m
    v_1 = lam_1 * f_d     # 0.40 m/s

    sin_53 = Fraction(4, 5)
    sin_37 = Fraction(3, 5)
    cos_37 = Fraction(4, 5)
    v_2 = v_1 * (sin_37 / sin_53)  # 0.30 m/s
    w_2 = Fraction(72, 100)
    L_2 = w_2 / cos_37             # 0.90 m
    t_2 = L_2 / v_2                # 3.00 s

    # Cross-check: lam_2 = lam_1 * (3/4) = 0.06 m; v_2 = lam_2 * f_d = 0.30 m/s
    lam_2 = lam_1 * Fraction(3, 4)
    require(lam_2 * f_d == v_2, "Frequency invariance check failed")
    require(f_d == 5 and v_1 == Fraction(2, 5) and v_2 == Fraction(3, 10), "Speed check failed")
    require(L_2 == Fraction(9, 10) and t_2 == 3, f"Unexpected t_2={t_2}")

    # Check table rows match solver inputs
    rows = q["table"]["rows"]
    require("32 cm" in rows[0][1] and "53°" in rows[0][2], "Region I table drift")
    require("37°" in rows[1][2] and "0,72 m" in rows[1][3], "Region II table drift")
    require("30°" in rows[2][2], "Region III table drift")

    res = assert_answer_matches(q, t_2)
    assert_solution_grounded(q, ["5", "0{,}08", "0{,}40", "0{,}30", "0{,}90", "3{,}00"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "water_stroboscope_refract", res, q["answer"], False, True, True)


@mc_verifier("FIZ-08-06")
def verify_fiz_08_06(q: dict[str, Any]) -> VerificationRecord:
    vp = [Fraction(9, 2), Fraction(6), Fraction(15, 2)]
    vs = [Fraction(5, 2), Fraction(18, 5), Fraction(9, 2)]
    ratios = [Fraction(1), Fraction(2), Fraction(2)]
    delta_t = Fraction(52)

    # Coefficient of x in sum r_i * (1/vs_i - 1/vp_i)
    coeffs = [r * (1 / s - 1 / p) for r, p, s in zip(ratios, vp, vs)]
    require(coeffs == [Fraction(8, 45), Fraction(2, 9), Fraction(8, 45)], f"Coeffs drift: {coeffs}")
    total_coeff = sum(coeffs)
    x = delta_t / total_coeff
    D = sum(ratios) * x

    # Dual cross-check: plug D slices directly back into t_S - t_P
    d_slices = [r * x for r in ratios]
    t_p = sum(d / p for d, p in zip(d_slices, vp))
    t_s = sum(d / s for d, s in zip(d_slices, vs))
    require(t_s - t_p == delta_t, "Forward travel time check failed")
    require(x == 90 and D == 450, f"Unexpected x={x}, D={D}")

    # Physical sanity: v_P > v_S and ratio in realistic crustal range [1.5, 2.0]
    for p, s in zip(vp, vs):
        require(Fraction(3, 2) <= p / s <= Fraction(2), f"Unphysical vP/vS={p/s}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "FIZ-08-06 svg must be groupedBarChart")
        require(svg["categories"] == ["Kireçtaşı", "Granit", "Bazalt"], "Categories drift")
        require(svg["unit"] == "km/s", "Unit drift")
        ser = {s["name"]: s["values"] for s in svg["series"]}
        require(ser["P Dalgası"] == [4.5, 6, 7.5], f"P speeds drift: {ser['P Dalgası']}")
        require(ser["S Dalgası"] == [2.5, 3.6, 4.5], f"S speeds drift: {ser['S Dalgası']}")
        require(svg["maxY"] >= max(ser["P Dalgası"]), "maxY clips bars")

    assert_svg_synced(q, check_svg)
    res = assert_answer_matches(q, D)
    assert_solution_grounded(q, ["\\frac{8}{45}", "\\frac{10}{45}", "\\frac{26}{45}", "90", "450"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "seismic_layered_travel", res, q["answer"], True, True, True)


@mc_verifier("FIZ-08-07")
def verify_fiz_08_07(q: dict[str, Any]) -> VerificationRecord:
    u = Fraction(20)
    v_air = Fraction(340)
    v_water = Fraction(1530)
    f = Fraction(680)
    t = Fraction(4)

    # d_0 + (d_0 - u*t) = v_air * t
    d_0 = (v_air + u) * t / 2
    d_1 = d_0 - u * t
    # Dual check: time to wall t1 = d_0 / v_air, return t2 meets drone at d_0 - u*(t1+t2) = v_air*t2
    t1 = d_0 / v_air
    t2 = (d_0 - u * t1) / (v_air + u)
    require(t1 + t2 == t, f"Round-trip echo check failed: {t1 + t2} != {t}")

    lam_water = v_water / f
    require(d_0 == 720 and d_1 == 640 and lam_water == Fraction(9, 4), "Values mismatch")

    res = assert_answer_matches(q, (d_1, lam_water), extractor=_extract_pair_num_num)
    assert_solution_grounded(q, ["1360", "80", "720", "640", "2{,}25"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "moving_echo_and_water_wl", res, q["answer"], False, True, True)


@mc_verifier("FIZ-08-08")
def verify_fiz_08_08(q: dict[str, Any]) -> VerificationRecord:
    L_X, v_X = Fraction(180), Fraction(30)
    L_Y, v_Y = Fraction(80), Fraction(20)
    w_0 = Fraction(18)
    # Time-stepped discrete simulation tracking exact position (measured from A) and sign (+1 crest, -1 trough)
    t_to_O = L_X / v_X  # 6 s
    require(t_to_O == 6, "Initial arrival at O mismatch")
    require(v_X > v_Y, "X must be lighter than Y for light->heavy inversion at O")

    # Pulse R1: reflects from O (acts fixed: +1 -> -1), hits A (free: stays -1)
    r1_sign = -1  # light -> heavy
    t_r1_at_A = t_to_O + L_X / v_X  # 12 s
    r1_sign_after_A = r1_sign  # free end preserves sign (-1)

    # Pulse T1: transmits into Y (stays +1), width shrinks by v_Y/v_X
    t1_sign = +1
    w_T = w_0 * (v_Y / v_X)
    require(w_T == 12, f"Transmitted width drift: {w_T}")
    t_t1_at_B = t_to_O + L_Y / v_Y  # 10 s
    t1_sign_after_B = -t1_sign      # fixed end B inverts (-1)
    t_t1_back_O = t_t1_at_B + L_Y / v_Y  # 14 s
    t1_prime_sign = t1_sign_after_B  # heavy -> light preserves sign (-1)
    w_T_prime = w_T * (v_X / v_Y)
    require(w_T_prime == w_0, "Returned width mismatch")

    # Position of R1 at t = 14 s (moving right from A)
    require(t_t1_back_O > t_r1_at_A, "R1 must already have left A before T1' enters X")
    x_r1_at_14 = v_X * (t_t1_back_O - t_r1_at_A)  # 60 cm from A
    x_t1_at_14 = L_X                              # 180 cm from A (at O)

    dt_meet = (x_t1_at_14 - x_r1_at_14) / (v_X + v_X)  # 2 s
    t_meet = t_t1_back_O + dt_meet                     # 16 s
    x_meet_from_A = x_r1_at_14 + v_X * dt_meet         # 120 cm
    dist_from_O = L_X - x_meet_from_A                  # 60 cm
    require(0 < x_meet_from_A < L_X, "Collision must occur strictly inside X")

    if r1_sign_after_A == t1_prime_sign == -1:
        inter_type = "baş aşağı yapıcı"
    elif r1_sign_after_A == t1_prime_sign == +1:
        inter_type = "baş yukarı yapıcı"
    else:
        inter_type = "sönümleyici (yıkıcı)"

    require((t_meet, dist_from_O, inter_type) == (16, 60, "baş aşağı yapıcı"), "Collision check failed")

    res = assert_answer_matches(q, (t_meet, dist_from_O, inter_type), extractor=_extract_collision_triple)
    assert_solution_grounded(q, ["6", "10", "12", "14", "16", "60", "baş aşağı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "spring_reflection_collision", res, q["answer"], False, True, True)


@mc_verifier("FIZ-08-09")
def verify_fiz_08_09(q: dict[str, Any]) -> VerificationRecord:
    mu = Fraction(1, 4)    # 0.25 kg/m
    F1 = Fraction(36)
    F2 = Fraction(81)
    dt = Fraction(1, 20)   # 0.05 s
    lam1_cm = Fraction(80)

    v1_sq = F1 / mu
    require(v1_sq == 144, "v1^2 check failed")
    v1 = Fraction(math.isqrt(v1_sq.numerator), math.isqrt(v1_sq.denominator))
    require(v1 * v1 == v1_sq and v1 == 12, "Exact sqrt failed")

    dx_cm = v1 * dt * 100  # 60 cm
    require(dx_cm == 60, f"Unexpected dx_cm={dx_cm}")

    # Test which propagation direction matches the SVG phase shift (+pi/2)
    def matches_svg(direction: int, w0: dict[str, Any], w1: dict[str, Any]) -> bool:
        shift = direction * float(dx_cm)
        return all(
            abs(_wave_y(w0, x - shift) - _wave_y(w1, x)) < 1e-4
            for x in range(0, 161, 10)
        )

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "waveDiagram", "FIZ-08-09 svg must be waveDiagram")
        require(svg["xMax"] == 160 and svg["xStep"] == 20 and svg["maxAmp"] == 4, "Grid drift")
        w0, w1 = svg["waves"]
        require(w0["wavelength"] == 80 and w1["wavelength"] == 80, "Wavelength drift")
        require(matches_svg(+1, w0, w1), "+x shift of 60 cm does not match t2 curve")
        require(not matches_svg(-1, w0, w1), "-x shift of 60 cm should NOT match t2 curve")
        # Verify point x=40 cm: at t=0 y=0; at t=0.05 (3T/4) y=-4
        require(abs(_wave_y(w0, 40.0)) < 1e-6, "P(40) not at equilibrium at t=0")
        require(abs(_wave_y(w1, 40.0) - (-4.0)) < 1e-5, "P(40) not at -4 at t=0.05 s")

    assert_svg_synced(q, check_svg)

    # Particle velocity at x=40 cm at t=0 for y = A*sin(k*(x - v*t))
    # dy/dt = -k*v*A*cos(k*40) = -k*v*A*cos(pi) = +k*v*A > 0 => +y
    w0_svg, _ = q["svgSpec"]["waves"]
    eps = 1e-4
    slope_x = (_wave_y(w0_svg, 40.0 + eps) - _wave_y(w0_svg, 40.0 - eps)) / (2 * eps)
    # Since dy/dt = -v * (dy/dx) for +x moving wave:
    vy_sign = "+y yönü" if -float(v1) * slope_x > 0 else "-y yönü"
    require(vy_sign == "+y yönü", f"Unexpected particle velocity dir: {vy_sign}")

    # Tension change F1 -> F2 with constant frequency
    f = v1 / (lam1_cm / 100)  # 15 Hz
    v2_sq = F2 / mu
    v2 = Fraction(math.isqrt(v2_sq.numerator), math.isqrt(v2_sq.denominator))
    require(v2 * v2 == v2_sq and v2 == 18 and f == 15, "v2 or f mismatch")
    lam2_cm = (v2 / f) * 100
    require(lam2_cm == 120, f"Unexpected lam2_cm={lam2_cm}")

    res = assert_answer_matches(q, (vy_sign, lam2_cm), extractor=_extract_dir_and_len)
    assert_solution_grounded(q, ["12", "60", "+y", "15", "18", "120"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tension_direction_vy_wl", res, q["answer"], True, True, True)


@mc_verifier("FIZ-08-10")
def verify_fiz_08_10(q: dict[str, Any]) -> VerificationRecord:
    n_slits = 4
    f_s1 = Fraction(1, 2)   # 0.50 Hz
    f_s2 = Fraction(3, 4)   # 0.75 Hz
    lam_K = Fraction(12)    # cm

    # Solve k*n*f_s2 = (k+1)*n*f_s1 for unique positive integer k
    candidates = [k for k in range(1, 50) if k * f_s2 == (k + 1) * f_s1]
    require(candidates == [2], f"Expected unique k=2, got {candidates}")
    k = candidates[0]
    f_d = k * n_slits * f_s2  # 6 Hz
    require(f_d == 6, f"Unexpected f_d={f_d}")

    # Confirm no integer harmonic lock strictly between f_s1 and f_s2
    locks_between = [
        m for m in range(1, 20)
        if f_s1 < (f_d / (n_slits * m)) < f_s2
    ]
    require(locks_between == [], f"Unexpected intermediate stroboscope lock: {locks_between}")

    v_K = lam_K * f_d  # 72 cm/s
    sin_53 = Fraction(4, 5)
    sin_37 = Fraction(3, 5)
    v_L = v_K * (sin_37 / sin_53)     # 54 cm/s
    lam_L = lam_K * (sin_37 / sin_53) # 9 cm
    require(v_L / lam_L == f_d, "Refraction frequency invariance failed")
    require(v_L == 54 and lam_L == 9, f"Unexpected v_L={v_L}, lam_L={lam_L}")

    res = assert_answer_matches(q, (v_L, lam_L), extractor=_extract_pair_num_num)
    assert_solution_grounded(q, ["6", "72", "54", "9", "\\frac{3}{4}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "stroboscope_harmonic_lock", res, q["answer"], False, True, True)


@mc_verifier("FIZ-08-11")
def verify_fiz_08_11(q: dict[str, Any]) -> VerificationRecord:
    P0 = Fraction(400)
    rows = q["table"]["rows"]
    panels: dict[str, tuple[Fraction, Fraction, Fraction]] = {}
    for name, refl, absb, tr in rows:
        key = name.split()[0]
        r, a, t = Fraction(int(refl), 100), Fraction(int(absb), 100), Fraction(int(tr), 100)
        require(r + a + t == 1, f"Panel {name} violates energy conservation: {r+a+t}")
        panels[key] = (r, a, t)

    rK, aK, tK = panels["K"]
    rL, aL, tL = panels["L"]
    _, _, tM = panels["M"]

    # K -> L order
    abs_KL = P0 * aK + (P0 * tK) * aL
    trans_KL = (P0 * tK) * tL
    refl_KL = P0 * rK + (P0 * tK) * rL
    require(abs_KL + trans_KL + refl_KL == P0, "K+L power conservation failed")
    trans_M = P0 * tM

    # L -> K order
    abs_LK = P0 * aL + (P0 * tL) * aK
    trans_LK = (P0 * tL) * tK
    refl_LK = P0 * rL + (P0 * tL) * rK
    require(abs_LK + trans_LK + refl_LK == P0, "L+K power conservation failed")

    s1 = (abs_KL == 248) and (abs_KL / P0 == Fraction(62, 100))
    s2 = (trans_KL == 20) and (trans_KL * 2 == trans_M)
    s3 = (trans_LK == trans_KL) and (abs_LK / P0 == Fraction(725, 1000))
    # IV claims wavelength decreases and resonance breaks when air temperature increases (FALSE!)
    # v rises, f constant => lam = v/f rises, tuning fork resonance persists
    s4 = False

    require((s1, s2, s3, s4) == (True, True, True, False), f"Statement checks failed: {(s1, s2, s3, s4)}")
    expected = frozenset(lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if ok)
    res = assert_answer_matches(q, expected, extractor=_parse_roman_set)
    assert_solution_grounded(q, ["248", "62", "20", "40", "290", "72{,}5", "425"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "acoustic_damping_resonance", str(sorted(expected)), q["answer"], False, True, True)


@mc_verifier("FIZ-08-12")
def verify_fiz_08_12(q: dict[str, Any]) -> VerificationRecord:
    vp = Fraction(6)
    vs = Fraction(18, 5)  # 3.6 km/s
    inv_diff = 1 / vs - 1 / vp
    require(inv_diff == Fraction(1, 9), f"inv_diff={inv_diff}")

    stations = {
        "X": ((0, 0), Fraction(15)),
        "Y": ((81, 0), Fraction(12)),
        "Z": ((0, 108), Fraction(9)),
    }
    # Sync table values
    rows = q["table"]["rows"]
    for row in rows:
        name, _, dt_str = row
        require(Fraction(dt_str) == stations[name][1], f"Station {name} table dt drift")

    dists = {name: dt / inv_diff for name, (_, dt) in stations.items()}
    require(dists == {"X": 135, "Y": 108, "Z": 81}, f"Distances mismatch: {dists}")

    # Solve exact circle intersection algebraically
    # x^2 + y^2 = dX^2; (x-81)^2 + y^2 = dY^2 => 162x = dX^2 - dY^2 + 81^2
    dX, dY, dZ = dists["X"], dists["Y"], dists["Z"]
    ex = (dX**2 - dY**2 + 81**2) / (2 * 81)
    ey = (dX**2 - dZ**2 + 108**2) / (2 * 108)
    require((ex, ey) == (81, 108), f"Epicenter drift: {(ex, ey)}")
    # Confirm E lies on all 3 circles
    for name, ((sx, sy), _) in stations.items():
        require((ex - sx)**2 + (ey - sy)**2 == dists[name]**2, f"Circle check failed for {name}")

    t_p_Z = dZ / vp  # 13.5 s
    t_p_X = dX / vp  # 22.5 s
    s1 = (ex, ey) == (81, 108) and (t_p_X - t_p_Z == 9)

    # Richter +2.0 step => amplitude 10^2=100x, energy 10^(1.5*2)=1000x (NOT 100x)
    amp_ratio = 10 ** 2
    energy_ratio = 10 ** 3
    s2 = (energy_ratio == 100)  # False
    require(amp_ratio == 100 and energy_ratio == 1000, "Richter ratio error")

    # Magnitude is single earthquake property; intensity varies by location/soil/resonance
    s3 = False
    s4 = True

    require((s1, s2, s3, s4) == (True, False, False, True), f"Statement checks failed: {(s1, s2, s3, s4)}")
    expected = frozenset(lbl for lbl, ok in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if ok)
    res = assert_answer_matches(q, expected, extractor=_parse_roman_set)
    assert_solution_grounded(q, ["135", "108", "81", "13{,}5", "22{,}5", "1000", "rezonans"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "seismic_triangulation_richter", str(sorted(expected)), q["answer"], False, True, True)


@oe_verifier("FIZ-08-OE1")
def verify_fiz_08_oe1(oe: dict[str, Any]) -> VerificationRecord:
    mu_K = Fraction(1, 4)   # 0.25 kg/m
    mu_L = Fraction(1)      # 1.00 kg/m
    F_K = Fraction(9)
    dt = Fraction(1, 40)    # 0.025 s
    amp_cm = Fraction(3)
    lam_K_cm = Fraction(60)
    lam_K_m = lam_K_cm / 100

    # Part a: v_K and propagation direction
    v_K_sq = F_K / mu_K
    require(v_K_sq == 36, "v_K^2 mismatch")
    v_K = Fraction(math.isqrt(v_K_sq.numerator), math.isqrt(v_K_sq.denominator))
    dx_cm = v_K * dt * 100
    require(v_K == 6 and dx_cm == 15, f"Unexpected v_K={v_K}, dx_cm={dx_cm}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "waveDiagram", "OE1 svg must be waveDiagram")
        require(svg["xMax"] == 120 and svg["xStep"] == 15 and svg["maxAmp"] == 3, "OE1 grid drift")
        w0, w1 = svg["waves"]
        require(w0["wavelength"] == 60 and w1["wavelength"] == 60, "OE1 wavelength drift")
        require(w0["amp"] == 3 and w1["amp"] == 3, "OE1 amp drift")
        # Confirm +x shift by 15 cm transforms w0 into w1
        for x in range(0, 121, 15):
            require(abs(_wave_y(w0, x - float(dx_cm)) - _wave_y(w1, x)) < 1e-4, f"OE1 shift mismatch at x={x}")
        # Confirm x=30 cm goes from 0 to +3 cm
        require(abs(_wave_y(w0, 30.0)) < 1e-6, "OE1 x=30 at t1 not 0")
        require(abs(_wave_y(w1, 30.0) - 3.0) < 1e-5, "OE1 x=30 at t2 not +3")
        require(abs(w1["phase"] - (-math.pi / 2)) < 1e-5, "OE1 phase drift")

    assert_svg_synced(oe, check_svg)

    # Part b: f, T, and vibration direction at x=30 cm
    f = v_K / lam_K_m   # 10 Hz
    T = 1 / f           # 0.10 s
    require(f == 10 and T == Fraction(1, 10), "f/T mismatch")
    require(dt == T / 4, "t2 should be T/4")

    # Part c: L spring wave speed, wavelength, reflection/transmission
    v_L_sq = F_K / mu_L
    v_L = Fraction(math.isqrt(v_L_sq.numerator), math.isqrt(v_L_sq.denominator))
    lam_L_m = v_L / f
    lam_L_cm = lam_L_m * 100
    require(v_L == 3 and lam_L_cm == 30, f"Unexpected v_L={v_L}, lam_L_cm={lam_L_cm}")
    require(mu_K < mu_L and v_L < v_K, "K must be lighter than L")

    # Part d: target v_K' = 12 m/s
    v_K_new = Fraction(12)
    F_K_new = mu_K * (v_K_new ** 2)  # 36 N
    lam_K_new_cm = (v_K_new / f) * 100  # 120 cm
    require(F_K_new == 36 and lam_K_new_cm == 120, "Part d mismatch")

    assert_open_ended_valid(
        oe,
        [
            "0{,}03",
            "0{,}60",
            "6{,}0",
            "15",
            "+x",
            "10",
            "0{,}10",
            "+y",
            "3{,}0",
            "0{,}30",
            "30",
            "baş aşağı",
            "baş yukarı",
            "36",
            "120",
        ],
    )
    return VerificationRecord(
        oe["id"], "OE", "oe_spring_wave_lab_4parts", "12 pts (4x3)", "OE", True, True, True
    )
