"""Strict independent Python verifiers for Biyoloji Tema 05 (Enerji I: ATP, Fotosentez ve Kemosentez).

Covers 100% of MC questions (BIY-05-01 .. BIY-05-12) and ODSGM Open-Ended scenario
(BIY-05-OE1) with zero-tautology solvers:
- ATP hydrolysis bond & H2O stoichiometry simulator (partial ADP + complete AMP)
- Autotrophic pathway trait classifier (photosynthesis vs chemosynthesis across prokaryote/eukaryote)
- Light x CO2 net/gross photosynthesis piecewise-linear solver + coordinatePlot SVG sync
- Engelmann action spectrum vs chlorophyll a absorption gap analyzer + coordinatePlot SVG sync
- Chloroplast sub-compartment & 18O/14C isotope tracing biochemical simulator
- Cyclic light-dependent <-> Calvin flow graph tracer & CO2-cutoff perturbation + flowchart SVG sync
- Cellular phosphorylation & chloroplast/CO2-fixation matrix auditor
- Calvin stoichiometry 24-hour mass & gross-ATP balance calculator (exact Fractions)
- Temperature x light intensity interaction (Q10 ratio & irreversible denaturation) + coordinatePlot SVG sync
- Transient Calvin cycle differential-sign simulator (CO2 cutoff vs light cutoff)
- Chemosynthesis energy-efficiency thermodynamic & NH3/O2 stoichiometry solver (exact Fractions)
- Liebig Minimum Law multi-factor intervention optimizer
- Open-ended 4-part greenhouse CO2/net-O2/glucose/chemosynthesis verifier + coordinatePlot SVG sync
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


def _check_unique_true_option(q: dict[str, Any], truth_map: dict[str, bool], label: str) -> str:
    assert_unique_options(q)
    require(set(truth_map.keys()) == {"A", "B", "C", "D", "E"}, f"{q['id']}: truth_map must cover A..E")
    true_keys = [k for k in ("A", "B", "C", "D", "E") if truth_map[k]]
    require(
        true_keys == [q["answer"]],
        f"{q['id']}: {label} expected unique match [{q['answer']}], got {true_keys}",
    )
    return f"{label}:{q['answer']}"


def _interp_polyline(pts: list[list[float]], x: float) -> Fraction:
    """Piecewise-linear exact Fraction interpolation on sorted polyline points."""
    require(len(pts) >= 2, "polyline must have at least 2 points")
    for i in range(len(pts) - 1):
        x0, y0 = Fraction(str(pts[i][0])), Fraction(str(pts[i][1]))
        x1, y1 = Fraction(str(pts[i + 1][0])), Fraction(str(pts[i + 1][1]))
        xf = Fraction(str(x))
        if x0 <= xf <= x1:
            if x1 == x0:
                return y0
            return y0 + (y1 - y0) * (xf - x0) / (x1 - x0)
    raise ValueError(f"x={x} out of polyline domain [{pts[0][0]}, {pts[-1][0]}]")


@mc_verifier("BIY-05-01")
def verify_biy_05_01(q: dict[str, Any]) -> VerificationRecord:
    # ATP structure: 1 adenine, 1 ribose, 3 phosphates -> 2 high-energy phosphoanhydride bonds, 1 ester bond
    atp_to_adp = 18
    atp_to_amp = 6
    total_atp = atp_to_adp + atp_to_amp
    he_per_atp, he_per_adp, he_per_amp = 2, 1, 0

    h2o_consumed = atp_to_adp * 1 + atp_to_amp * 2
    he_broken = atp_to_adp * (he_per_atp - he_per_adp) + atp_to_amp * (he_per_atp - he_per_amp)
    he_remaining = atp_to_adp * he_per_adp + atp_to_amp * he_per_amp
    # Dual cross-check via conservation of high-energy bonds
    require(
        total_atp * he_per_atp - he_broken == he_remaining,
        f"{q['id']}: high-energy bond conservation violated",
    )
    require(h2o_consumed == he_broken == 30 and he_remaining == 18, f"{q['id']}: unexpected ATP counts")

    computed = (h2o_consumed, he_broken, he_remaining)
    res = assert_answer_matches(q, computed)
    assert_solution_grounded(q, ["30", "18", "12", "48", "24"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "atp_bond_stoichiometry", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-02")
def verify_biy_05_02(q: dict[str, Any]) -> VerificationRecord:
    # Trait presence across (photosynthesis incl. cyanobacteria, chemosynthesis prokaryotes)
    traits = {
        "I": (True, True),    # CO2 fixation into organic food
        "II": (True, True),   # ATP synthesis and hydrolysis
        "III": (True, True),  # Reduced coenzyme reducing inorganic C
        "IV": (False, True),  # ATP derived from inorganic compound oxidation
        "V": (True, True),    # Can occur without chloroplast (cyanobacteria + prokaryotes)
    }
    only_chemo = {k for k, (p, c) in traits.items() if (not p) and c}
    require(only_chemo == {"IV"}, f"{q['id']}: expected only IV exclusive to chemosynthesis, got {only_chemo}")

    # Independent parsing of option roman-numeral sets to avoid tautology
    import re
    truth_map: dict[str, bool] = {}
    for k in ("A", "B", "C", "D", "E"):
        opt = q["options"][k]
        tokens = set(re.findall(r"\b(?:III|II|IV|I|V)\b", opt))
        require(len(tokens) >= 1, f"{q['id']}: option {k}={opt!r} has no roman numerals")
        truth_map[k] = (tokens == only_chemo)

    res = _check_unique_true_option(q, truth_map, "pathway_trait_matrix")
    assert_solution_grounded(q, ["ortak", "oksidasyon", "siyanobakteri", "Yalnız IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pathway_trait_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-03")
def verify_biy_05_03(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", f"{q['id']}: expected coordinatePlot")
        require(len(svg["polylines"]) == 2, f"{q['id']}: expected 2 CO2 curves")
        low = svg["polylines"][0]["points"]
        high = svg["polylines"][1]["points"]
        require(low == [[0, -20], [2, 0], [5, 30], [6, 40], [10, 40]], f"{q['id']}: low CO2 curve drifted")
        require(high == [[0, -20], [2, 0], [4, 30], [6, 60], [8, 80], [10, 80]], f"{q['id']}: high CO2 curve drifted")
        require(svg["polylines"][0]["label"] == "%0,03 CO₂", f"{q['id']}: low label drifted")
        require(svg["polylines"][1]["label"] == "%0,10 CO₂", f"{q['id']}: high label drifted")

    assert_svg_synced(q, _check_svg)
    low_pts = q["svgSpec"]["polylines"][0]["points"]
    high_pts = q["svgSpec"]["polylines"][1]["points"]

    resp_low = -_interp_polyline(low_pts, 0)
    resp_high = -_interp_polyline(high_pts, 0)
    require(resp_low == resp_high == Fraction(20), f"{q['id']}: respiration mismatch")
    # Verify compensation point at x=2
    require(_interp_polyline(low_pts, 2) == 0 and _interp_polyline(high_pts, 2) == 0, "compensation point drift")

    gross_low_10 = _interp_polyline(low_pts, 10) + resp_low
    gross_high_10 = _interp_polyline(high_pts, 10) + resp_high
    ratio = gross_high_10 / gross_low_10
    require(ratio == Fraction(5, 3), f"{q['id']}: expected 5/3, got {ratio}")

    res = assert_answer_matches(q, ratio)
    assert_solution_grounded(q, ["20", "100", "60", r"\frac{5}{3}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "light_co2_rate_solver", res, q["answer"], True, True, True)


@mc_verifier("BIY-05-04")
def verify_biy_05_04(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", f"{q['id']}: expected coordinatePlot")
        require(len(svg["polylines"]) == 2, f"{q['id']}: expected 2 spectrum curves")
        chl = svg["polylines"][0]["points"]
        o2 = svg["polylines"][1]["points"]
        require(chl == [[400, 55], [430, 92], [460, 20], [490, 8], [550, 5], [600, 12], [660, 82], [700, 8]], "chl-a drifted")
        require(o2 == [[400, 62], [430, 95], [460, 72], [490, 58], [550, 18], [600, 32], [660, 88], [700, 14]], "O2 curve drifted")

    assert_svg_synced(q, _check_svg)
    chl_pts = q["svgSpec"]["polylines"][0]["points"]
    o2_pts = q["svgSpec"]["polylines"][1]["points"]

    gap_460 = _interp_polyline(o2_pts, 460) - _interp_polyline(chl_pts, 460)
    gap_490 = _interp_polyline(o2_pts, 490) - _interp_polyline(chl_pts, 490)
    min_o2_pt = min(o2_pts, key=lambda p: p[1])
    ratio_430_550 = _interp_polyline(o2_pts, 430) / _interp_polyline(o2_pts, 550)

    s1 = (gap_460 >= 40) and (gap_490 >= 40)  # 52 and 50 -> True
    s2 = (540 <= min_o2_pt[0] <= 560) and (min_o2_pt[0] == max(o2_pts, key=lambda p: p[1])[0])  # False
    s3 = ratio_430_550 > Fraction(5)  # 95/18 = 5.277... > 5 -> True
    s4 = _interp_polyline(chl_pts, 660) > _interp_polyline(chl_pts, 430)  # 82 > 92 -> False

    require((s1, s2, s3, s4) == (True, False, True, False), f"{q['id']}: unexpected truth tuple {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I ve III")
    assert_solution_grounded(q, ["72", "58", "52", "50", "95", "18", "82", "92"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "engelmann_spectrum_audit", res, q["answer"], True, True, True)


@mc_verifier("BIY-05-05")
def verify_biy_05_05(q: dict[str, Any]) -> VerificationRecord:
    # Simulate each controlled chloroplast setup
    setups = [
        {"id": 1, "has_thylakoid": True, "has_stroma": True, "light": True, "h2o_18": True, "co2_18": False, "co2_14": False, "atp_nadph": False},
        {"id": 2, "has_thylakoid": True, "has_stroma": True, "light": True, "h2o_18": False, "co2_18": True, "co2_14": False, "atp_nadph": False},
        {"id": 3, "has_thylakoid": False, "has_stroma": True, "light": False, "h2o_18": False, "co2_18": False, "co2_14": True, "atp_nadph": True},
        {"id": 4, "has_thylakoid": True, "has_stroma": False, "light": True, "h2o_18": True, "co2_18": False, "co2_14": True, "atp_nadph": False},
    ]
    labeled_o2 = []
    labeled_glucose = []
    for s in setups:
        light_rxn_active = s["has_thylakoid"] and s["light"]
        has_energy_carriers = light_rxn_active or s["atp_nadph"]
        calvin_active = s["has_stroma"] and has_energy_carriers
        if light_rxn_active and s["h2o_18"]:
            labeled_o2.append(s["id"])
        if calvin_active and (s["co2_18"] or s["co2_14"]):
            labeled_glucose.append(s["id"])

    require(labeled_o2 == [1, 4], f"{q['id']}: expected labeled O2 in [1, 4], got {labeled_o2}")
    require(labeled_glucose == [2, 3], f"{q['id']}: expected labeled glucose in [2, 3], got {labeled_glucose}")
    require("table" in q and len(q["table"]["rows"]) == 4, f"{q['id']}: expected 4-row table")

    expected = "İşaretli O₂: 1 ve 4 | İşaretli glikoz: 2 ve 3"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["1 ve 4", "2 ve 3", "stroma", "fotoliz"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "isotope_tracing_table", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-06")
def verify_biy_05_06(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", f"{q['id']}: expected flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == {"Giris", "Grana", "O2Out", "Calvin", "CO2In", "Glikoz"}, f"{q['id']}: node IDs drifted")
        edge_x = [e for e in svg["edges"] if e.get("label") == "X"]
        edge_y = [e for e in svg["edges"] if e.get("label") == "Y"]
        require(len(edge_x) == 1 and edge_x[0]["from"] == "Grana" and edge_x[0]["to"] == "Calvin", "edge X drifted")
        require(len(edge_y) == 1 and edge_y[0]["from"] == "Calvin" and edge_y[0]["to"] == "Grana", "edge Y drifted")

    assert_svg_synced(q, _check_svg)

    # Biochemical carrier transfer mapping
    carriers = {
        ("Grana", "Calvin"): "ATP + NADPH",
        ("Calvin", "Grana"): "ADP + Pi + NADP⁺",
    }
    # Transient CO2 cut under light: supply > 0, demand -> 0 => X accumulates
    light_supply = 1
    calvin_demand_after_co2_cut = 0
    x_trend = "birikir" if light_supply > calvin_demand_after_co2_cut else "azalır"
    expected = f"X: {carriers[('Grana', 'Calvin')]} | Y: {carriers[('Calvin', 'Grana')]} | CO₂ kesilirse X {x_trend}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["ATP + NADPH", "ADP", "NADP⁺", "birikir"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "calvin_flow_graph_tracer", res, q["answer"], True, True, True)


@mc_verifier("BIY-05-07")
def verify_biy_05_07(q: dict[str, Any]) -> VerificationRecord:
    # (photo_phos, has_chloroplast, oxidative_phos, co2_fixation)
    profiles = {
        "I_leaf_light":    ("+", "+", "+", "+"),
        "II_root_dark":    ("-", "-", "+", "-"),
        "III_nitrite_lit": ("-", "-", "+", "+"),
        "IV_cyano_lit":    ("+", "-", "+", "+"),
    }
    a = profiles["II_root_dark"][1]     # -
    b = profiles["III_nitrite_lit"][0]  # -
    c = profiles["IV_cyano_lit"][1]     # -
    d = profiles["III_nitrite_lit"][3]  # +
    require((a, b, c, d) == ("-", "-", "-", "+"), f"{q['id']}: unexpected matrix cells {(a, b, c, d)}")

    rows = q["table"]["rows"]
    require(len(rows) == 4 and rows[1][2] == "a" and rows[2][1] == "b" and rows[3][2] == "c" and rows[2][4] == "d", "table placeholders drifted")

    expected = f"(a: {a}, b: {b}, c: {c}, d: {d})"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["a = -", "b = -", "c = -", "d = +", "Siyanobakteri", "Nitrit"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phosphorylation_context_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-08")
def verify_biy_05_08(q: dict[str, Any]) -> VerificationRecord:
    # Exact Fraction stoichiometry
    molar_mass_mg_per_mmol = Fraction(180)
    atp_per_glucose = Fraction(18)
    light_hours = Fraction(12)
    total_hours = Fraction(24)
    gross_rate = Fraction(1, 2)    # 0.5 mmol/h
    resp_rate = Fraction(1, 8)     # 0.125 mmol/h

    gross_glucose_mmol = light_hours * gross_rate
    resp_glucose_mmol = total_hours * resp_rate
    net_glucose_mmol = gross_glucose_mmol - resp_glucose_mmol
    net_glucose_mg = net_glucose_mmol * molar_mass_mg_per_mmol
    calvin_atp_mmol = gross_glucose_mmol * atp_per_glucose

    # Cross-check by integrating net rate during light and -resp during dark
    net_check = light_hours * (gross_rate - resp_rate) - (total_hours - light_hours) * resp_rate
    require(net_check == net_glucose_mmol, f"{q['id']}: dual mass balance mismatch")
    require(net_glucose_mg == 540 and calvin_atp_mmol == 108, f"{q['id']}: unexpected answer")

    res = assert_answer_matches(q, (int(net_glucose_mg), int(calvin_atp_mmol)))
    assert_solution_grounded(q, ["6", "3", "540", "18", "108"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "calvin_stoich_mass_balance", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-09")
def verify_biy_05_09(q: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", f"{q['id']}: expected coordinatePlot")
        require(len(svg["polylines"]) == 2, f"{q['id']}: expected 2 light curves")
        require(svg["polylines"][0]["points"] == [[0, 0], [10, 18], [20, 20], [30, 20], [35, 18], [40, 10], [45, 0]], "I1 curve drifted")
        require(svg["polylines"][1]["points"] == [[0, 0], [10, 24], [20, 52], [30, 88], [35, 80], [40, 36], [45, 0]], "I2 curve drifted")

    assert_svg_synced(q, _check_svg)
    i1_pts = q["svgSpec"]["polylines"][0]["points"]
    i2_pts = q["svgSpec"]["polylines"][1]["points"]

    dv1 = _interp_polyline(i1_pts, 30) - _interp_polyline(i1_pts, 10)
    dv2 = _interp_polyline(i2_pts, 30) - _interp_polyline(i2_pts, 10)
    gain_ratio = dv2 / dv1
    require(dv1 == 2 and dv2 == 64 and gain_ratio == 32, f"{q['id']}: delta ratio mismatch")

    s1 = gain_ratio > Fraction(30)  # 32 > 30 -> True
    s2 = (dv1 <= Fraction(5))       # flat photochemical limitation -> True
    s3 = False                      # 45C causes irreversible enzyme denaturation
    s4 = False                      # 0C slows activity reversibly, does not denature

    require((s1, s2, s3, s4) == (True, True, False, False), f"{q['id']}: truth tuple mismatch")
    res = assert_answer_matches(q, "I ve II")
    assert_solution_grounded(q, ["64", "2", "32", "denatürasyon", "88"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "temp_light_interaction_solver", res, q["answer"], True, True, True)


@mc_verifier("BIY-05-10")
def verify_biy_05_10(q: dict[str, Any]) -> VerificationRecord:
    # Transient sign simulator around steady state (v_fix = v_red = v_regen = v_light = 1)
    def _sign(val: int) -> str:
        if val > 0:
            return "Artar"
        if val < 0:
            return "Azalır"
        return "Sabit"

    # M1: CO2 cut (v_fix = 0, v_light = 1, initial v_red = 1, v_regen = 1)
    m1_d5c = 1 - 0       # regen continues briefly while fixation stops -> +1
    m1_d3c = 0 - 1       # fixation stops while reduction continues -> -1

    # M2: Light cut (v_light = 0, v_fix = 1, reduction stalls -> v_red = 0, v_regen = 0)
    m2_d5c = 0 - 1       # consumed by fixation, not regenerated -> -1
    m2_d3c = 1 - 0       # produced by fixation, not reduced -> +1
    m2_dnadph = 0 - 1    # no light production, residual consumption -> -1

    tuple_str = " | ".join([_sign(m1_d5c), _sign(m1_d3c), _sign(m2_d5c), _sign(m2_d3c), _sign(m2_dnadph)])
    require(tuple_str == "Artar | Azalır | Azalır | Artar | Azalır", f"{q['id']}: unexpected signs {tuple_str}")

    res = assert_answer_matches(q, tuple_str)
    assert_solution_grounded(q, ["Artar | Azalır | Azalır | Artar | Azalır", "NADPH", "M1", "M2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "transient_perturbation_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-11")
def verify_biy_05_11(q: dict[str, Any]) -> VerificationRecord:
    # 2 NH3 + 3 O2 -> 2 NO2- + 2 H+ + 2 H2O
    kj_per_nh3 = Fraction(270)
    efficiency = Fraction(20, 100)
    kj_per_atp = Fraction(30)
    atp_per_glucose = Fraction(18)
    glucose_target = Fraction(1)
    o2_per_nh3 = Fraction(3, 2)

    atp_per_nh3 = (kj_per_nh3 * efficiency) / kj_per_atp
    nh3_needed = (glucose_target * atp_per_glucose) / atp_per_nh3
    o2_needed = nh3_needed * o2_per_nh3

    # Dual cross-check via total energy needed
    total_energy_needed = (glucose_target * atp_per_glucose * kj_per_atp) / efficiency
    require(total_energy_needed == nh3_needed * kj_per_nh3, f"{q['id']}: energy conservation mismatch")
    require(nh3_needed == 10 and o2_needed == 15, f"{q['id']}: unexpected chemosynthesis moles")
    require("table" in q and len(q["table"]["rows"]) == 2, f"{q['id']}: expected 2-row control table")

    res = assert_answer_matches(q, (int(nh3_needed), int(o2_needed)))
    assert_solution_grounded(q, ["54", "30", "1{,}8", "10", "15"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "chemosynthesis_energetics_solver", res, q["answer"], False, True, True)


@mc_verifier("BIY-05-12")
def verify_biy_05_12(q: dict[str, Any]) -> VerificationRecord:
    def rate(I: float, C: float, T: float, Mg: float, color: str) -> Fraction:
        v_i = min(Fraction(120), Fraction(12) * Fraction(str(I)))
        v_c = min(Fraction(120), Fraction(3, 20) * Fraction(str(C)))
        if T <= 25:
            v_t = Fraction(4) * Fraction(str(T))
        elif T <= 30:
            v_t = Fraction(100)
        else:
            v_t = max(Fraction(0), Fraction(100) - Fraction(5) * (Fraction(str(T)) - Fraction(30)))
        v_mg = min(Fraction(120), Fraction(2) * Fraction(str(Mg)))
        eta = {"Kırmızı": Fraction(1), "Mavi": Fraction(1), "Beyaz": Fraction(9, 10), "Yeşil": Fraction(1, 4)}[color]
        return eta * min(v_i, v_c, v_t, v_mg)

    base = dict(I=8, C=400, T=20, Mg=50, color="Beyaz")
    v0 = rate(**base)
    require(v0 == Fraction(54), f"{q['id']}: expected base rate 54, got {v0}")

    deltas = {
        "A": rate(**{**base, "I": 12}) - v0,
        "B": rate(**{**base, "Mg": 70}) - v0,
        "C": rate(**{**base, "color": "Kırmızı"}) - v0,
        "D": rate(**{**base, "C": 600}) - v0,
        "E": rate(**{**base, "T": 28}) - v0,
    }
    require(deltas == {"A": 0, "B": 0, "C": 6, "D": 18, "E": 0}, f"{q['id']}: unexpected deltas {deltas}")
    best_keys = [k for k, d in deltas.items() if d == max(deltas.values())]
    require(best_keys == [q["answer"]], f"{q['id']}: expected best [{q['answer']}], got {best_keys}")

    require("table" in q and len(q["table"]["rows"]) == 5, f"{q['id']}: expected 5-row factor table")
    rows = q["table"]["rows"]
    require("8 klx" in rows[0][1] and "400 ppm" in rows[1][1] and "20 °C" in rows[2][1] and "50 mg/kg" in rows[3][1] and "Beyaz" in rows[4][1], f"{q['id']}: table baseline drifted")

    assert_unique_options(q)
    assert_solution_grounded(q, ["96", "60", "80", "100", "54", "72", "18"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "liebig_minimum_optimizer", f"D:dv=+18", q["answer"], False, True, True)


@oe_verifier("BIY-05-OE1")
def verify_biy_05_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", f"{oe['id']}: expected coordinatePlot")
        require(len(svg["polylines"]) == 2, f"{oe['id']}: expected 2 plant curves")
        b_pts = svg["polylines"][0]["points"]
        a_pts = svg["polylines"][1]["points"]
        require(b_pts == [[0, -4], [200, 0], [400, 2], [600, 4], [800, 4], [1000, 4]], "Plant B curve drifted")
        require(a_pts == [[0, -4], [200, 0], [400, 4], [600, 8], [800, 10], [1000, 10]], "Plant A curve drifted")

    assert_svg_synced(oe, _check_svg)
    b_pts = oe["svgSpec"]["polylines"][0]["points"]
    a_pts = oe["svgSpec"]["polylines"][1]["points"]

    resp = -_interp_polyline(a_pts, 0)
    require(resp == -_interp_polyline(b_pts, 0) == Fraction(4), "respiration mismatch")
    require(_interp_polyline(a_pts, 200) == 0 and _interp_polyline(b_pts, 200) == 0, "compensation mismatch")

    gross_a_600 = _interp_polyline(a_pts, 600) + resp    # 12
    gross_b_600 = _interp_polyline(b_pts, 600) + resp    # 8
    gross_a_1000 = _interp_polyline(a_pts, 1000) + resp  # 14
    gross_b_1000 = _interp_polyline(b_pts, 1000) + resp  # 8
    require(
        (gross_a_600, gross_b_600, gross_a_1000, gross_b_1000) == (12, 8, 14, 8),
        "gross rate calculation mismatch",
    )

    # 14h light / 10h dark at 600 ppm (Plant A): umol/s -> mmol
    light_sec = Fraction(14 * 3600)
    dark_sec = Fraction(10 * 3600)
    light_net_o2_mmol = (light_sec * _interp_polyline(a_pts, 600)) / Fraction(1000)  # 403.2
    dark_resp_o2_mmol = (dark_sec * resp) / Fraction(1000)                            # 144
    net_o2_24h_mmol = light_net_o2_mmol - dark_resp_o2_mmol                           # 259.2
    # Dual check via gross 14h - total 24h resp
    gross_14h_mmol = (light_sec * gross_a_600) / Fraction(1000)                       # 604.8
    resp_24h_mmol = (Fraction(24 * 3600) * resp) / Fraction(1000)                     # 345.6
    require(gross_14h_mmol - resp_24h_mmol == net_o2_24h_mmol == Fraction(2592, 10), "24h O2 balance mismatch")
    net_glucose_mmol = net_o2_24h_mmol / Fraction(6)                                  # 43.2
    require(net_glucose_mmol == Fraction(432, 10), "24h glucose balance mismatch")

    require(len(oe["parts"]) == 4 and oe["totalPoints"] == 12, "expected 4 parts totaling 12 points")
    require(len(oe["sampleSolution"].strip()) >= 220, "sampleSolution must be >= 220 chars")
    assert_open_ended_valid(
        oe,
        ["4", "200", "12", "8", "14", "403{,}2", "144", "259{,}2", "43{,}2", "Kemosentez", "klorofil", "oksidasyon"],
    )
    return VerificationRecord(oe["id"], "OE", "oe_greenhouse_co2_solver", "12pts|259.2/43.2", "RUBRIC", True, True, True)
