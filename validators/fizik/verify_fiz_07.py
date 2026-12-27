"""Strict independent Python verifiers for Fizik Tema 07 (Elektrik: Devreler, Ohm Yasası ve Topraklama).

Every MC question (FIZ-07-01 .. FIZ-07-12) and the ODSGM Open-Ended scenario
(FIZ-07-OE1) is verified independently using exact Fraction arithmetic,
dual-method physical cross-checks (including nodal equations for bridge circuit),
SVG parameter synchronization, and solution-text grounding.
"""

from __future__ import annotations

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


def _norm_num_token(raw: str) -> Fraction:
    s = raw.strip().replace("$", "")
    s = s.replace("{,}", ".").replace(",", ".")
    s = re.sub(r"\\text\{[^}]*\}", "", s)
    s = re.sub(r"\\;|\\!|\\,|\\ ", "", s)
    s = s.replace("\\Omega", "").replace("\\", "").strip()
    m_frac = re.fullmatch(r"([+-]?)frac\{(\d+)\}\{(\d+)\}", s.replace(" ", ""))
    if m_frac:
        sign, num, den = m_frac.groups()
        val = Fraction(int(num), int(den))
        return -val if sign == "-" else val
    return Fraction(s)


def _extract_num_and_dir(raw: str) -> tuple[Fraction, str]:
    s = raw.replace("$", "").replace("{,}", ".").replace(",", ".")
    m_i = re.search(r"([+-]?\d+(?:\.\d+)?)\s*\\text\{\s*A\}", s)
    m_d = re.search(r"([+-]x)", s)
    if m_i is None or m_d is None:
        raise VerificationError(f"Could not parse current+dir from {raw!r}")
    return Fraction(m_i.group(1)), m_d.group(1)


def _parallel(*rs: Fraction) -> Fraction:
    inv_sum = sum((Fraction(1, 1) / r for r in rs), Fraction(0, 1))
    return Fraction(1, 1) / inv_sum


def _check_circuit_resistors(svg: dict[str, Any], expected: dict[str, str]) -> None:
    require(svg["type"] == "circuitDiagram", f"Expected circuitDiagram, got {svg['type']!r}")
    labels = [r.get("label", "") for r in svg.get("resistors", [])]
    for prefix, val in expected.items():
        require(
            any(prefix in lbl and val in lbl for lbl in labels),
            f"circuitDiagram missing resistor {prefix}={val} in {labels!r}",
        )


def _check_circuit_batteries(svg: dict[str, Any], expected_vals: list[str]) -> None:
    labels = [b.get("label", "") for b in svg.get("batteries", [])]
    require(len(labels) == len(expected_vals), f"Battery count mismatch: {labels!r} vs {expected_vals!r}")
    for val in expected_vals:
        require(
            any(val in lbl for lbl in labels),
            f"circuitDiagram missing battery {val!r} in {labels!r}",
        )


def _check_options_uniquely_extracted(q: dict[str, Any], extractor) -> None:
    vals = [extractor(q["options"][k]) for k in ("A", "B", "C", "D", "E")]
    require(len(set(vals)) == 5, f"{q['id']}: duplicate extracted values {vals!r}")


@mc_verifier("FIZ-07-01")
def verify_fiz_07_01(q: dict[str, Any]) -> VerificationRecord:
    e = Fraction(16, 10) * Fraction(1, 10**19)
    n_plus = 5 * 10**19
    n_minus = 15 * 10**19
    z_plus = 2
    z_minus = 1
    t = Fraction(40)

    q_plus = Fraction(n_plus * z_plus) * e
    q_minus = Fraction(n_minus * z_minus) * e
    q_tot = q_plus + q_minus
    i_amp = q_tot / t

    # Cross-check by net conventional current sum (Cu2+ moving +x, Cl- moving -x -> +x)
    i_check = (q_plus / t) + (-q_minus * (-1) / t)
    require(q_plus == 16 and q_minus == 24, f"Unexpected ion charges: {q_plus}, {q_minus}")
    require(q_tot == 40 and i_amp == 1 and i_amp == i_check, f"Unexpected current: {i_amp}")

    # Verify misconceptions are strictly excluded
    require(abs(q_plus - q_minus) / t == Fraction(1, 5), "Misconception A check")
    require(q_minus / t == Fraction(3, 5), "Misconception B check")
    require((Fraction(n_plus) * e + q_minus) / t == Fraction(4, 5), "Misconception E check")

    _check_options_uniquely_extracted(q, _extract_num_and_dir)
    res = assert_answer_matches(q, ("tuple", (i_amp, ("str", "+x"))), extractor=lambda s: ("tuple", (_extract_num_and_dir(s)[0], ("str", _extract_num_and_dir(s)[1]))))
    assert_solution_grounded(q, ["16", "24", "40", "1{,}0"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bidirectional_ion_current", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-02")
def verify_fiz_07_02(q: dict[str, Any]) -> VerificationRecord:
    v = Fraction(220)
    powers = [Fraction(1320), Fraction(660), Fraction(330)]
    currents = [p / v for p in powers]
    p_tot = sum(powers, Fraction(0))
    i_tot = p_tot / v
    require(i_tot == sum(currents, Fraction(0)), "Branch current sum mismatch")
    require(currents == [Fraction(6), Fraction(3), Fraction(3, 2)], f"Unexpected currents {currents}")
    require(p_tot == 2310 and i_tot == Fraction(21, 2), f"Unexpected total {p_tot}, {i_tot}")

    ratings = [6, 10, 16, 20]
    chosen_fuse = min(r for r in ratings if r >= i_tot)
    require(chosen_fuse == 16, f"Unexpected fuse {chosen_fuse}")

    def _ext_pair(raw: str):
        parts = re.findall(r"(\d+(?:\{,\}\d+)?)\s*\\text\{\s*A\}", raw)
        require(len(parts) == 2, f"Expected two A values in {raw!r}")
        return ("tuple", tuple(Fraction(p.replace("{,}", ".")) for p in parts))

    _check_options_uniquely_extracted(q, _ext_pair)
    res = assert_answer_matches(q, ("tuple", (i_tot, Fraction(chosen_fuse))), extractor=_ext_pair)
    assert_solution_grounded(q, ["2310", "10{,}5", "16"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "parallel_power_fuse_si", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-03")
def verify_fiz_07_03(q: dict[str, Any]) -> VerificationRecord:
    # Verify table matches parameters
    tbl = q.get("table", {})
    rows = tbl.get("rows", [])
    require(len(rows) == 3, "Expected 3 wire rows in table")
    require(rows[0][0] == "K" and rows[0][3] == "3" and rows[0][4] == "0,5", "Wire K table mismatch")
    require(rows[1][0] == "L" and rows[1][3] == "5" and rows[1][4] == "0,25", "Wire L table mismatch")
    require(rows[2][0] == "M" and rows[2][3] == "4" and rows[2][4] == "1,0", "Wire M table mismatch")

    rho_k, l_k, a_k = Fraction(1, 10**6), Fraction(3), Fraction(5, 10) * Fraction(1, 10**6)
    rho_l, l_l, a_l = Fraction(4, 10**7), Fraction(5), Fraction(25, 100) * Fraction(1, 10**6)
    rho_m, l_m, a_m = Fraction(5, 10**7), Fraction(4), Fraction(1, 10**6)

    r_k = rho_k * l_k / a_k
    r_l = rho_l * l_l / a_l
    r_m = rho_m * l_m / a_m
    require(r_k == 6 and r_l == 8 and r_m == 2, f"Unexpected base R: {r_k}, {r_l}, {r_m}")

    # K stretched to 2x length, volume conserved -> A' = A/2
    vol_k = l_k * a_k
    l_k2 = 2 * l_k
    a_k2 = vol_k / l_k2
    r_k2 = rho_k * l_k2 / a_k2
    require(r_k2 == 4 * r_k == 24, f"Unexpected stretched R_K': {r_k2}")

    # M halved into 2 equal pieces, connected in parallel
    r_m_piece = r_m / 2
    r_m2 = _parallel(r_m_piece, r_m_piece)
    require(r_m2 == Fraction(1, 2), f"Unexpected R_M': {r_m2}")

    r_eq = _parallel(r_k2, r_l) + r_m2
    # Dual check: product-over-sum formula
    r_kl = (r_k2 * r_l) / (r_k2 + r_l)
    require(r_kl == 6 and r_eq == Fraction(13, 2) and r_eq == r_kl + r_m2, f"Unexpected R_eq: {r_eq}")

    # Check misconception A: forgetting volume conservation (12 || 8 + 0.5 = 5.3)
    require(_parallel(Fraction(12), r_l) + Fraction(1, 2) == Fraction(53, 10), "Trap A mismatch")
    # Check misconception B: 12 || 8 + 1 = 5.8
    require(_parallel(Fraction(12), r_l) + Fraction(1) == Fraction(58, 10), "Trap B mismatch")

    _check_options_uniquely_extracted(q, _norm_num_token)
    res = assert_answer_matches(q, r_eq, extractor=_norm_num_token)
    assert_solution_grounded(q, ["6", "8", "2", "24", "0{,}5", "6{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "resistivity_volume_conserve", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-04")
def verify_fiz_07_04(q: dict[str, Any]) -> VerificationRecord:
    eps = Fraction(36)
    r1, r2, r3, r4 = Fraction(4), Fraction(6), Fraction(12), Fraction(4)

    def _svg_check(svg: dict[str, Any]) -> None:
        _check_circuit_resistors(svg, {"R₁": "4 Ω", "R₂": "6 Ω", "R₃": "12 Ω", "R₄": "4 Ω"})
        _check_circuit_batteries(svg, ["36 V"])
        meters = {m.get("kind") for m in svg.get("meters", [])}
        require(meters == {"A", "V"}, f"Expected meters A and V, got {meters!r}")
        nodes = {n.get("label") for n in svg.get("nodes", [])}
        require({"K", "L", "M"}.issubset(nodes), f"Missing nodes in {nodes!r}")

    assert_svg_synced(q, _svg_check)

    # Initial circuit: V across K-M (open), A in series with R2
    r_lm = _parallel(r2, r3)
    r_eq = r1 + r_lm + r4
    i_main = eps / r_eq
    v_lm = i_main * r_lm
    i1 = v_lm / r2
    i3 = v_lm / r3
    v1 = i_main * (r1 + r_lm)

    # Cross-check by node potential (V_N = 0, V_K = 36)
    v_m = i_main * r4
    v_l = v_m + v_lm
    require(i1 + i3 == i_main, "KCL failed at L")
    require(v1 == eps - v_m == 24, f"V1 mismatch: {v1}")
    require(i1 == 2 and i_main == 3 and v_l == 24, f"State 1 mismatch: {i1}, {i_main}, {v_l}")

    # Swapped: A connects K-M directly (R_A=0 short circuits R1, R2, R3); only R4 remains
    i2 = eps / r4
    require(i2 == 9, f"State 2 mismatch: {i2}")

    def _ext_triple(raw: str):
        s = raw.replace("$", "").replace("{,}", ".")
        m_a = re.findall(r"(\d+(?:\.\d+)?)\s*\\text\{\s*A\}", s)
        m_v = re.findall(r"(\d+(?:\.\d+)?)\s*\\text\{\s*V\}", s)
        require(len(m_a) == 2 and len(m_v) == 1, f"Could not parse triple from {raw!r}")
        return ("tuple", (Fraction(m_a[0]), Fraction(m_v[0]), Fraction(m_a[1])))

    _check_options_uniquely_extracted(q, _ext_triple)
    res = assert_answer_matches(q, ("tuple", (i1, v1, i2)), extractor=_ext_triple)
    assert_solution_grounded(q, ["12", "3", "2", "24", "9"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ideal_meter_swap_short", res, q["answer"], True, True, True)


@mc_verifier("FIZ-07-05")
def verify_fiz_07_05(q: dict[str, Any]) -> VerificationRecord:
    r_x = Fraction(4)

    def v_x(i: Fraction) -> Fraction:
        return r_x * i

    def v_y(i: Fraction) -> Fraction:
        return Fraction(2) * i * i

    def _svg_check(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg.get("xLabel") == "I (A)" and svg.get("yLabel") == "V (V)", "Axis label mismatch")
        ln = svg["lines"][0]
        require(ln["x1"] == 0 and ln["y1"] == 0 and ln["x2"] == 4 and ln["y2"] == 16, "Ohmic line X drift")
        for px, py in svg["polylines"][0]["points"]:
            require(
                Fraction(str(py)) == v_y(Fraction(str(px))),
                f"Non-ohmic curve Y drifted at ({px}, {py})",
            )
        pts = {(pt["x"], pt["y"]) for pt in svg.get("points", [])}
        require({(1, 2), (2, 8), (3, 12), (3, 18)}.issubset(pts), f"Key plot points missing: {pts!r}")

    assert_svg_synced(q, _svg_check)

    # Series on 30 V: find unique grid solution in 0..4
    v_ser = Fraction(30)
    ser_sols = [Fraction(i) for i in range(0, 5) if v_x(Fraction(i)) + v_y(Fraction(i)) == v_ser]
    require(ser_sols == [Fraction(3)], f"Expected unique series current 3 A, got {ser_sols}")
    i_ser = ser_sols[0]
    p_ser = v_ser * i_ser
    # Cross check by individual powers
    require(p_ser == v_x(i_ser) * i_ser + v_y(i_ser) * i_ser == 90, f"P_ser mismatch: {p_ser}")

    # Parallel on 18 V
    v_par = Fraction(18)
    i_x_par = v_par / r_x
    y_sols = [Fraction(i) for i in range(0, 5) if v_y(Fraction(i)) == v_par]
    require(y_sols == [Fraction(3)], f"Expected unique Y current 3 A at 18 V, got {y_sols}")
    i_y_par = y_sols[0]
    p_par = v_par * (i_x_par + i_y_par)
    require(i_x_par == Fraction(9, 2) and p_par == 135, f"P_par mismatch: {p_par}")

    ratio = p_ser / p_par
    require(ratio == Fraction(2, 3), f"Ratio mismatch: {ratio}")

    # Check trap A (assuming Y constant R = 4 from intersection (2, 8))
    p_ser_wrong = (v_ser * v_ser) / (r_x + Fraction(4))
    p_par_wrong = (v_par * v_par) / _parallel(r_x, Fraction(4))
    require(p_ser_wrong / p_par_wrong == Fraction(25, 36), "Trap A mismatch")

    _check_options_uniquely_extracted(q, _norm_num_token)
    res = assert_answer_matches(q, ratio, extractor=_norm_num_token)
    assert_solution_grounded(q, ["30", "90", "4{,}5", "135", "\\frac{2}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "non_ohmic_vi_plot_power", res, q["answer"], True, True, True)


@mc_verifier("FIZ-07-06")
def verify_fiz_07_06(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "Expected 3 appliance rows")
    devices = [
        (60, 10, 5, 8),
        (400, 250, 10, 1),
        (2000, 1500, 2, 1),
    ]
    for r, (p_old, p_new, hrs, qty) in zip(rows, devices):
        require(int(r[1]) == p_old and int(r[2]) == p_new and int(r[3]) == hrs and int(r[4]) == qty, f"Table drift: {r}")

    days = 30
    e_old_kwh = sum(Fraction(p_old * hrs * qty * days, 1000) for p_old, _, hrs, qty in devices)
    e_new_kwh = sum(Fraction(p_new * hrs * qty * days, 1000) for _, p_new, hrs, qty in devices)
    require(e_old_kwh == 312 and e_new_kwh == 177, f"Monthly kWh mismatch: {e_old_kwh}, {e_new_kwh}")

    def tariff(kwh: Fraction) -> Fraction:
        tier1 = min(kwh, Fraction(240))
        tier2 = max(Fraction(0), kwh - Fraction(240))
        return tier1 * 2 + tier2 * 4

    bill_old = tariff(e_old_kwh)
    bill_new = tariff(e_new_kwh)
    saving = bill_old - bill_new
    capex = Fraction(2070)
    payback = capex / saving
    require(bill_old == 768 and bill_new == 354 and saving == 414, f"Billing mismatch: {bill_old}, {bill_new}, {saving}")
    require(payback == 5, f"Payback mismatch: {payback}")

    def _ext_tl_ay(raw: str):
        m_tl = re.search(r"(\d+)\s*\\text\{\s*TL\}", raw)
        m_ay = re.search(r"(\d+)\s*\\text\{\s*ay\}", raw)
        if m_tl is None or m_ay is None:
            raise VerificationError(f"Could not parse TL/ay from {raw!r}")
        return ("tuple", (Fraction(int(m_tl.group(1))), Fraction(int(m_ay.group(1)))))

    _check_options_uniquely_extracted(q, _ext_tl_ay)
    res = assert_answer_matches(q, ("tuple", (saving, payback)), extractor=_ext_tl_ay)
    assert_solution_grounded(q, ["312", "177", "768", "354", "414", "2070", "5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "kwh_tiered_tariff_roi", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-07")
def verify_fiz_07_07(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Physical model verification of statements I..IV
    mcb_rating = Fraction(16)
    rcd_trip = Fraction(30, 1000)  # 30 mA
    v_line = Fraction(220)
    r_body = Fraction(2200)  # yields exactly 100 mA = 0.1 A direct touch current
    i_shock = v_line / r_body
    require(i_shock == Fraction(1, 10), "Shock current model check")

    # I: 16 A MCB trips on 0.1 A?
    s1 = i_shock >= mcb_rating
    # II: 30 mA RCD trips when |I_faz - I_notr| >= 30 mA?
    i_leak = i_shock
    s2 = i_leak >= rcd_trip
    # III: intact low-R earth diverts fault current before human contact and triggers protection?
    r_earth = Fraction(5)
    r_faz = Fraction(2)
    i_fault_earth = v_line / (r_faz + r_earth)
    s3 = i_fault_earth > mcb_rating and i_fault_earth > rcd_trip
    # IV: isolated person touching phase & neutral simultaneously -> I_faz == I_notr -> diff = 0 -> RCD does NOT trip
    i_faz_pn = i_shock
    i_notr_pn = i_shock
    s4 = (abs(i_faz_pn - i_notr_pn) < rcd_trip)

    truth = {"I": s1, "II": s2, "III": s3, "IV": s4}
    require(truth == {"I": False, "II": True, "III": True, "IV": True}, f"Unexpected safety truth: {truth}")

    def _parse_roman_set(raw: str):
        romans = re.findall(r"\b(?:IV|III|II|I)\b", raw)
        require(len(romans) >= 1, f"No Roman numerals in {raw!r}")
        return ("set", frozenset(("str", r) for r in romans))

    expected_set = ("set", frozenset(("str", k) for k, v in truth.items() if v))
    _check_options_uniquely_extracted(q, _parse_roman_set)
    res = assert_answer_matches(q, expected_set, extractor=_parse_roman_set)
    assert_solution_grounded(q, ["16", "30", "0{,}1", "I_{\\text{faz}} = I_{\\text{nötr}}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "electrical_safety_physics", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-08")
def verify_fiz_07_08(q: dict[str, Any]) -> VerificationRecord:
    eps = Fraction(72)
    r1, r2, r3, r4 = Fraction(6), Fraction(12), Fraction(12), Fraction(6)

    def _svg_check(svg: dict[str, Any]) -> None:
        _check_circuit_resistors(svg, {"R₁": "6 Ω", "R₂": "12 Ω", "R₃": "12 Ω", "R₄": "6 Ω"})
        _check_circuit_batteries(svg, ["72 V"])
        nodes = {n.get("label") for n in svg.get("nodes", [])}
        require({"K", "L", "X", "Y"}.issubset(nodes), f"Bridge nodes missing: {nodes!r}")
        meters = [m.get("kind") for m in svg.get("meters", [])]
        require(meters == ["V"], f"Expected single voltmeter V, got {meters!r}")

    assert_svg_synced(q, _svg_check)

    # Method 1: voltage dividers (V_L = 0, V_K = 72)
    v_x = eps * r2 / (r1 + r2)
    v_y = eps * r4 / (r3 + r4)
    v_xy = abs(v_x - v_y)
    require(v_x == 48 and v_y == 24 and v_xy == 24, f"Bridge voltage mismatch: {v_x}, {v_y}")

    # Method 2: independent branch KCL check for merged node XY (ideal ammeter R_A = 0)
    # (72 - Vm)/R1 + (72 - Vm)/R3 = Vm/R2 + Vm/R4
    lhs_coeff = Fraction(1, 1) / r1 + Fraction(1, 1) / r3 + Fraction(1, 1) / r2 + Fraction(1, 1) / r4
    rhs_val = eps * (Fraction(1, 1) / r1 + Fraction(1, 1) / r3)
    v_m = rhs_val / lhs_coeff
    # Cross-check with series-parallel reduction
    r_left = _parallel(r1, r3)
    r_right = _parallel(r2, r4)
    i_tot = eps / (r_left + r_right)
    v_m_check = i_tot * r_right
    require(v_m == v_m_check == 36 and i_tot == 9, f"Merged node mismatch: {v_m}, {v_m_check}, {i_tot}")

    i1 = (eps - v_m) / r1
    i2 = v_m / r2
    i3 = (eps - v_m) / r3
    i4 = v_m / r4
    i_a_x_to_y = i1 - i2
    require(i_a_x_to_y == i4 - i3 == 3, f"Ammeter current KCL mismatch: {i1-i2} vs {i4-i3}")
    direction = "X->Y" if i_a_x_to_y > 0 else "Y->X"
    require(direction == "X->Y", "Direction mismatch")

    def _ext_bridge(raw: str):
        s = raw.replace("$", "")
        mv = re.search(r"(\d+)\s*\\text\{\s*V\}", s)
        ma = re.search(r"(\d+)\s*\\text\{\s*A\}", s)
        md = re.search(r"(X\s*\\to\s*Y|Y\s*\\to\s*X)", s)
        if mv is None or ma is None or md is None:
            raise VerificationError(f"Could not parse bridge opt {raw!r}")
        d = "X->Y" if md.group(1).startswith("X") else "Y->X"
        return ("tuple", (Fraction(int(mv.group(1))), Fraction(int(ma.group(1))), ("str", d)))

    _check_options_uniquely_extracted(q, _ext_bridge)
    res = assert_answer_matches(q, ("tuple", (v_xy, i_a_x_to_y, ("str", direction))), extractor=_ext_bridge)
    assert_solution_grounded(q, ["48", "24", "36", "9", "6", "3", "X \\to Y"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "wheatstone_nodal_kcl_dual", res, q["answer"], True, True, True)


@mc_verifier("FIZ-07-09")
def verify_fiz_07_09(q: dict[str, Any]) -> VerificationRecord:
    v1 = Fraction(120)
    v2 = Fraction(60)
    ratio_p = Fraction(9, 4)

    # Symbolic resistance scaled by R1 = 1
    r_prime_factor = Fraction(4, 1) / Fraction(1, 4)  # L' = 4L, A' = A/4 -> R' = 16 R1
    require(r_prime_factor == 16, "Wire draw factor mismatch")

    # Search integer k in 1..50
    matches = []
    for k in range(1, 51):
        r_piece = r_prime_factor / k
        r_2 = r_piece / k  # k identical pieces in parallel
        p1 = v1 * v1 / Fraction(1)
        p2 = v2 * v2 / r_2
        if p2 / p1 == ratio_p:
            matches.append(k)

    require(matches == [12], f"Expected unique integer k=12, got {matches}")
    k_ans = Fraction(matches[0])

    # Trap check: forgetting L' = 4L (using R' = 4 R1 instead of 16 R1)
    trap_k = [k for k in range(1, 51) if ((v2 / v1) ** 2) * (Fraction(k * k, 4)) == ratio_p]
    require(trap_k == [6], f"Trap C check failed: {trap_k}")

    _check_options_uniquely_extracted(q, _norm_num_token)
    res = assert_answer_matches(q, k_ans, extractor=_norm_num_token)
    assert_solution_grounded(q, ["16", "64", "144", "12"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "wire_draw_parallel_cut_opt", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-10")
def verify_fiz_07_10(q: dict[str, Any]) -> VerificationRecord:
    e1, e2, e3 = Fraction(18), Fraction(18), Fraction(12)
    r1, r2, r3 = Fraction(6), Fraction(6), Fraction(3)
    cap_q = Fraction(36)  # arbitrary common capacity Q (cancels in ratio)

    def _svg_check(svg: dict[str, Any]) -> None:
        _check_circuit_resistors(svg, {"R₁": "6 Ω", "R₂": "6 Ω", "R₃": "3 Ω"})
        _check_circuit_batteries(svg, ["12 V", "18 V", "18 V"])
        nodes = {n.get("label") for n in svg.get("nodes", [])}
        require({"M", "N"}.issubset(nodes), f"Missing nodes in {nodes!r}")
        # Verify horizontal battery orientation places e3 on top rail (opposing CW e1, e2 on bottom rail)
        top_bats = [b for b in svg["batteries"] if b["y"] < 100]
        bot_bats = [b for b in svg["batteries"] if b["y"] > 120]
        require(len(top_bats) == 1 and "12 V" in top_bats[0]["label"], f"Expected opposing 12 V on top rail: {top_bats!r}")
        require(len(bot_bats) == 2 and all("18 V" in b["label"] for b in bot_bats), f"Expected two 18 V on bottom rail: {bot_bats!r}")
        require(all(b.get("orient", "h") == "h" for b in svg["batteries"]), "Expected horizontal battery polarity convention")

    assert_svg_synced(q, _svg_check)

    r_eq = r3 + _parallel(r1, r2)
    # State 1: e1 + e2 (CW) - e3 (CCW)
    e_net1 = e1 + e2 - e3
    i1 = e_net1 / r_eq
    t1 = cap_q / i1  # e1 supplies full main current

    # State 2: e3 removed, e1 || e2 (same polarity)
    e_net2 = e1
    i_tot2 = e_net2 / r_eq
    i_bat2 = i_tot2 / 2
    t2 = cap_q / i_bat2
    ratio_t = t2 / t1

    require(r_eq == 6 and e_net1 == 24 and i1 == 4, f"State 1 mismatch: {r_eq}, {e_net1}, {i1}")
    require(i_tot2 == 3 and i_bat2 == Fraction(3, 2) and ratio_t == Fraction(8, 3), f"State 2 mismatch: {i_tot2}, {ratio_t}")

    def _ext_i_ratio(raw: str):
        s = raw.replace("$", "")
        mi = re.search(r"(\d+)\s*\\text\{\s*A\}", s)
        if mi is None:
            raise VerificationError(f"Missing current in {raw!r}")
        tail = s.split("ve", 1)[1].strip()
        return ("tuple", (Fraction(int(mi.group(1))), _norm_num_token(tail)))

    _check_options_uniquely_extracted(q, _ext_i_ratio)
    res = assert_answer_matches(q, ("tuple", (i1, ratio_t)), extractor=_ext_i_ratio)
    assert_solution_grounded(q, ["36", "24", "4", "1{,}5", "\\frac{8}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "opposing_parallel_battery_life", res, q["answer"], True, True, True)


@mc_verifier("FIZ-07-11")
def verify_fiz_07_11(q: dict[str, Any]) -> VerificationRecord:
    v = Fraction(200)
    r1, r2 = Fraction(20), Fraction(30)
    m = Fraction(3)
    c = Fraction(4000)
    dt = Fraction(100 - 20)
    eta = Fraction(80, 100)

    q_useful = m * c * dt
    e_elec = q_useful / eta
    require(q_useful == 960_000 and e_elec == 1_200_000, f"Energy mismatch: {q_useful}, {e_elec}")

    r_ser = r1 + r2
    r_par = _parallel(r1, r2)
    p_ser = (v * v) / r_ser
    p_par = (v * v) / r_par

    t_ser_min = (e_elec / p_ser) / 60
    t_par_min = (e_elec / p_par) / 60
    diff_min = t_ser_min - t_par_min
    require(p_ser == 800 and p_par == Fraction(10000, 3), f"Power mismatch: {p_ser}, {p_par}")
    require(t_ser_min == 25 and t_par_min == 6 and diff_min == 19, f"Time mismatch: {t_ser_min}, {t_par_min}")

    # Cross-check traps
    require(diff_min * eta == Fraction(76, 5), "Trap B (15.2) check")
    require(diff_min * eta * eta == Fraction(304, 25), "Trap A (12.16) check")

    _check_options_uniquely_extracted(q, _norm_num_token)
    res = assert_answer_matches(q, diff_min, extractor=_norm_num_token)
    assert_solution_grounded(q, ["960", "200", "800", "1500", "25", "360", "6", "19"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "joule_heating_efficiency", res, q["answer"], False, True, True)


@mc_verifier("FIZ-07-12")
def verify_fiz_07_12(q: dict[str, Any]) -> VerificationRecord:
    v = Fraction(220)
    r_faz = Fraction(11, 10)  # 1.1 Ω
    r_t = Fraction(10)
    r_i = Fraction(990)

    r_ti = _parallel(r_t, r_i)
    r_tot = r_faz + r_ti
    i_faz = v / r_tot
    v_d = i_faz * r_ti
    i_i_a = v_d / r_i
    i_i_ma = i_i_a * 1000
    i_t_a = v_d / r_t

    # Cross-check voltage divider and KCL
    require(r_ti == Fraction(99, 10) and r_tot == 11, f"R mismatch: {r_ti}, {r_tot}")
    require(i_faz == 20 and v_d == 198, f"Fault/touch mismatch: {i_faz}, {v_d}")
    require(v_d == v - i_faz * r_faz, "KVL drop check failed")
    require(i_t_a + i_i_a == i_faz, "KCL earth+body check failed")
    require(i_i_ma == 200 and i_t_a == Fraction(99, 5), f"Current mismatch: {i_i_ma}, {i_t_a}")

    def _ext_ma_v(raw: str):
        s = raw.replace("$", "").replace("{,}", ".")
        ma = re.search(r"(\d+(?:\.\d+)?)\s*\\text\{\s*mA\}", s)
        mv = re.search(r"(\d+(?:\.\d+)?)\s*\\text\{\s*V\}", s)
        if ma is None or mv is None:
            raise VerificationError(f"Could not parse mA/V from {raw!r}")
        return ("tuple", (Fraction(ma.group(1)), Fraction(mv.group(1))))

    _check_options_uniquely_extracted(q, _ext_ma_v)
    res = assert_answer_matches(q, ("tuple", (i_i_ma, v_d)), extractor=_ext_ma_v)
    assert_solution_grounded(q, ["9{,}9", "11", "20", "198", "22", "200"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grounding_touch_voltage_kcl", res, q["answer"], False, True, True)


@oe_verifier("FIZ-07-OE1")
def verify_fiz_07_oe1(oe: dict[str, Any]) -> VerificationRecord:
    v = Fraction(220)
    r_faz = Fraction(2)
    r_t = Fraction(20)
    r_i = Fraction(1000)
    v_lim = Fraction(50)
    mcb = Fraction(16)
    rcd = Fraction(30, 1000)

    def _svg_check(svg: dict[str, Any]) -> None:
        _check_circuit_resistors(svg, {"R_faz": "2 Ω", "R_t": "", "R_i": "1000 Ω"})
        _check_circuit_batteries(svg, ["220 V"])
        require(len(svg.get("grounds", [])) == 2, f"Expected 2 ground symbols, got {svg.get('grounds')!r}")

    assert_svg_synced(oe, _svg_check)

    # Part (a): R_i open, R_t = 20 Ω
    r_tot_a = r_faz + r_t
    i_t_a = v / r_tot_a
    v_d_a = i_t_a * r_t
    require(r_tot_a == 22 and i_t_a == 10 and v_d_a == 200 and i_t_a < mcb, "Part (a) check failed")

    # Part (b): MCB threshold & 50 V touch-voltage threshold
    r_t_mcb = (v / mcb) - r_faz
    r_t_50 = (v_lim * r_faz) / (v - v_lim)
    i_at_50 = (v - v_lim) / r_faz
    require(r_t_mcb == Fraction(47, 4) and r_t_50 == Fraction(10, 17) and i_at_50 == 85, "Part (b) check failed")

    # Part (c): human touching with R_i = 1000 Ω, R_t = 20 Ω
    r_ti = _parallel(r_t, r_i)
    r_tot_c = r_faz + r_ti
    i_faz_c = v / r_tot_c
    v_d_c = i_faz_c * r_ti
    i_i_c = v_d_c / r_i
    require(r_ti == Fraction(1000, 51), f"R_ti mismatch: {r_ti}")
    require(r_tot_c == Fraction(1102, 51), f"R_tot_c mismatch: {r_tot_c}")
    require(i_faz_c == Fraction(5610, 551), f"I_faz_c mismatch: {i_faz_c}")
    require(v_d_c == Fraction(110000, 551), f"V_d_c mismatch: {v_d_c}")
    require(i_i_c == Fraction(110, 551), f"I_i_c mismatch: {i_i_c}")
    require(i_faz_c > rcd and i_i_c > rcd, "RCD trip check failed")

    # Validate OE schema/rubric/solution tokens
    require(len(oe["sampleSolution"].strip()) >= 220, "sampleSolution must be >= 220 chars")
    assert_open_ended_valid(
        oe,
        [
            "22", "10", "200", "16",
            "11{,}75", "\\frac{47}{4}", "\\frac{10}{17}", "0{,}59", "85",
            "\\frac{1000}{51}", "\\frac{1102}{51}", "\\frac{5610}{551}",
            "\\frac{110000}{551}", "\\frac{110}{551}", "199{,}6", "30",
            "I_{\\text{faz}} = I_{\\text{nötr}}",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "grounding_rcd_design_12pt", "12/12 pts", "RUBRIC", True, True, True)
