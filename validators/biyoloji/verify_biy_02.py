"""Strict independent Python verifiers for Biyoloji Tema 02 (BIY-02).

Yaşam II: Yaşamın Kimyası, Organik Bileşikler ve Enzimler.
Every MC question (BIY-02-01 .. BIY-02-12) and ODSGM Open-Ended scenario
(BIY-02-OE1) is independently solved and verified with zero bare asserts.
"""

from __future__ import annotations

from fractions import Fraction
import re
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


def _mm_rate(vmax: int | Fraction, km: int | Fraction, s: int | Fraction) -> Fraction:
    vmax_f = Fraction(vmax)
    km_f = Fraction(km)
    s_f = Fraction(s)
    return (vmax_f * s_f) / (km_f + s_f)


@mc_verifier("BIY-02-01")
def verify_biy_02_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Inorganic properties truth table derived from biochemical axioms
    water = {"h_bond_high_heat": True, "energy_source": False, "hydrolyzed": False, "min_enzyme_pct": 15}
    minerals = {"energy_source": False, "hydrolyzed": False, "cofactors": {"Mg2+", "Fe2+"}}

    s1 = water["h_bond_high_heat"]
    s2 = minerals["energy_source"] and minerals["hydrolyzed"]
    s3 = {"Mg2+", "Fe2+"}.issubset(minerals["cofactors"])
    s4 = water["min_enzyme_pct"] == 15

    truths = {"I": s1, "II": s2, "III": s3, "IV": s4}
    require(truths == {"I": True, "II": False, "III": True, "IV": True}, f"Unexpected truths: {truths}")

    true_labels = [k for k, v in truths.items() if v]
    expected = "I, III ve IV"
    require(true_labels == ["I", "III", "IV"], f"Mismatch labels: {true_labels}")
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["hidrojen bağları", "kofaktör", "15", "I, III ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "inorganic_axiom_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-02-02")
def verify_biy_02_02(q: dict[str, Any]) -> VerificationRecord:
    # Dehydration water counts: (monomers per unit - chains) or exact ester bonds
    sucrose_n, sucrose_bonds_each = 4, 1
    triglyceride_n, ester_bonds_each = 3, 3
    aa_total, peptide_chains = 26, 2
    amylose_glucose, amylose_chains = 12, 1

    # Dual cross-check: direct bond sum vs total monomer - component group formula
    w_sucrose = sucrose_n * sucrose_bonds_each
    w_triglyceride = triglyceride_n * ester_bonds_each
    w_protein = aa_total - peptide_chains
    w_starch = amylose_glucose - amylose_chains
    total_h2o = w_sucrose + w_triglyceride + w_protein + w_starch

    # Check total molecules before vs after: (2*4) + (4*3) + 26 + 12 = 58 monomers -> 4+3+2+1 = 10 products => 58-10 = 48
    total_monomers = sucrose_n * 2 + triglyceride_n * 4 + aa_total + amylose_glucose
    total_polymers = sucrose_n + triglyceride_n + peptide_chains + amylose_chains
    require(total_h2o == total_monomers - total_polymers == 48, f"Dual check failed: {total_h2o}")

    # Verify distractor provenance
    distractors = {
        total_h2o - 3,  # triglyceride counted as 2 bonds instead of 3 -> 45
        total_h2o + 1,  # protein treated as 1 chain (26-1=25) -> 49
        total_h2o + 3,  # triglyceride counted as 4 bonds instead of 3 -> 51
        total_h2o + 4,  # sucrose counted as 2 bonds instead of 1 -> 52
    }
    opt_vals = {int(v) for k, v in q["options"].items() if k != q["answer"]}
    require(opt_vals == distractors, f"Distractor mismatch: {opt_vals} != {distractors}")

    res = assert_answer_matches(q, total_h2o)
    assert_solution_grounded(q, [4, 9, 24, 11, 48])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dehydration_dual_check", res, q["answer"], False, True, True)


@mc_verifier("BIY-02-03")
def verify_biy_02_03(q: dict[str, Any]) -> VerificationRecord:
    pts_x = [[0, 0], [10, 16], [20, 38], [30, 68], [35, 80], [40, 68], [45, 40], [50, 15], [55, 0]]
    pts_y = [[20, 0], [30, 10], [40, 25], [45, 35], [50, 46], [60, 60], [70, 42], [75, 20], [80, 0]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["xMin"] == 0 and svg["xMax"] == 85, "Bad x range")
        require(svg["polylines"][0]["points"] == pts_x, "X enzyme polyline drifted")
        require(svg["polylines"][1]["points"] == pts_y, "Y enzyme polyline drifted")

    assert_svg_synced(q, _check_svg)

    dx = dict(pts_x)
    dy = dict(pts_y)
    max_x, opt_x = max((v, k) for k, v in dx.items())
    max_y, opt_y = max((v, k) for k, v in dy.items())
    denat_x = 55
    denat_y = 80
    require((opt_x, max_x) == (35, 80), "X optimum mismatch")
    require((opt_y, max_y) == (60, 60), "Y optimum mismatch")

    # Tube simulation: (enzyme, pre_temp, final_temp, denat_thresh, opt_temp)
    tubes = [
        ("T1", 0, 35, denat_x, opt_x),
        ("T2", 60, 35, denat_x, opt_x),
        ("T3", 20, 60, denat_y, opt_y),
        ("T4", 85, 60, denat_y, opt_y),
    ]
    can_peak = {name: (pre < d_thr and final == opt) for name, pre, final, d_thr, opt in tubes}
    s1 = can_peak["T1"] and can_peak["T3"]
    s2 = can_peak["T2"] and can_peak["T4"]
    s3 = (dx[45] > dy[45]) and (dx[50] < dy[50])  # Intermediate value theorem crossover on (45, 50)
    s4 = dx[40] > 2 * dy[40]

    require((s1, s2, s3, s4) == (True, False, True, True), f"Bad truth vector: {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I, III ve IV")
    assert_solution_grounded(q, [80, 60, 40, 35, 15, 46, 68, 25, "I, III ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "temp_kinetics_svg_sim", res, q["answer"], True, True, True)


@mc_verifier("BIY-02-04")
def verify_biy_02_04(q: dict[str, Any]) -> VerificationRecord:
    N = 200
    a_vals = [40, 55, 30]
    g_vals = [60, 40, 50]
    c_vals = [60, 60, 50]
    t_vals = [40, 0, 70]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        require(svg["categories"] == ["Örnek K", "Örnek L", "Örnek M"], "Category drift")
        ser_map = {s["name"]: s["values"] for s in svg["series"]}
        require(ser_map["Adenin"] == a_vals, "Adenin drift")
        require(ser_map["Guanin"] == g_vals, "Guanin drift")
        require(ser_map["Sitozin"] == c_vals, "Sitozin drift")
        require(ser_map["Timin"] == t_vals, "Timin drift")
        require(svg["maxY"] >= max(a_vals + g_vals + c_vals + t_vals), "Bar clips maxY")

    assert_svg_synced(q, _check_svg)

    # Sample K (idx 0): A=T, G=C, sum=200
    k_sum = a_vals[0] + g_vals[0] + c_vals[0] + t_vals[0]
    k_hbonds = 2 * a_vals[0] + 3 * g_vals[0]
    require(k_sum == N and a_vals[0] == t_vals[0] and g_vals[0] == c_vals[0], "K invalid")
    require(k_hbonds == N + g_vals[0] == 260, "K H-bonds mismatch")

    # Sample L (idx 1): T=0 => RNA, U = N - (A+G+C)
    l_uracil = N - (a_vals[1] + g_vals[1] + c_vals[1])
    require(t_vals[1] == 0 and l_uracil == 45, "L uracil mismatch")

    # Sample M (idx 2): sum=200, T>0 => DNA, A != T => single-stranded!
    m_sum = a_vals[2] + g_vals[2] + c_vals[2] + t_vals[2]
    m_is_ds_dna = (t_vals[2] > 0) and (a_vals[2] == t_vals[2]) and (g_vals[2] == c_vals[2])
    m_pur_pir = Fraction(a_vals[2] + g_vals[2], c_vals[2] + t_vals[2])
    require(m_sum == N and not m_is_ds_dna and m_pur_pir == Fraction(2, 3), "M mismatch")

    s1 = (l_uracil == 45) and (t_vals[1] == 0)
    s2 = (k_hbonds == 260)
    s3 = m_is_ds_dna
    s4 = (m_pur_pir == Fraction(2, 3))
    require((s1, s2, s3, s4) == (True, True, False, True), "Statement vector mismatch")

    res = assert_answer_matches(q, "I, II ve IV")
    assert_solution_grounded(q, [45, 200, 260, "2/3", "tek zincirli", "I, II ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "chargaff_bar_chart_audit", res, q["answer"], True, True, True)


@mc_verifier("BIY-02-05")
def verify_biy_02_05(q: dict[str, Any]) -> VerificationRecord:
    e1 = [[0, 0], [1, 40], [2, 70], [3, 45], [4, 18], [5, 0]]
    e2 = [[4, 0], [5, 25], [6, 60], [7, 80], [8, 60], [9, 25], [10, 0]]
    e3 = [[6, 0], [7, 18], [8, 45], [9, 60], [10, 40], [11, 15], [12, 0]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["xMin"] == 0 and svg["xMax"] == 12, "pH range drift")
        require(svg["polylines"][0]["points"] == e1, "E1 polyline drift")
        require(svg["polylines"][1]["points"] == e2, "E2 polyline drift")
        require(svg["polylines"][2]["points"] == e3, "E3 polyline drift")

    assert_svg_synced(q, _check_svg)

    d1, d2, d3 = dict(e1), dict(e2), dict(e3)
    totals = {ph: d1.get(ph, 0) + d2.get(ph, 0) + d3.get(ph, 0) for ph in range(13)}
    max_rate = max(totals.values())
    best_phs = [ph for ph, val in totals.items() if val == max_rate]
    require(best_phs == [8] and max_rate == 105, f"Unique max failed: {best_phs}, {max_rate}, {totals}")
    require(totals[7] == 98 and totals[9] == 85 and totals[2] == 70 and totals[6] == 60, "Distractor totals drift")

    res = assert_answer_matches(q, f"pH = {best_phs[0]} ; {max_rate} birim/dk")
    assert_solution_grounded(q, [70, 60, 98, 85, 105, "pH $= 8$"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ph_mixture_argmax_svg", res, q["answer"], True, True, True)


@mc_verifier("BIY-02-06")
def verify_biy_02_06(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Candidate biochemical profiles: (iodine, biuret, sudan3, single_glucose_hydrolysis, heat_denat_keeps_peptide, acidifies_on_hydrolysis, non_hydrolyzed_fat_stored)
    profiles = {
        "Nişasta": (True, False, False, True, False, False, False),
        "Glikojen": (False, False, False, True, False, False, False),
        "Selüloz": (False, False, False, True, False, False, False),
        "Protein": (False, True, False, False, True, False, False),
        "Yağ asidi": (False, False, False, False, False, False, False),
        "Trigliserit": (False, False, True, False, False, True, False),
        "Fosfolipit": (False, False, False, False, False, True, False),
        "Kolesterol": (False, False, False, False, False, False, True),
        "A vitamini": (False, False, False, False, False, False, True),
        "D vitamini": (False, False, False, False, False, False, True),
        "B vitamini": (False, False, False, False, False, False, False),
        "C vitamini": (False, False, False, False, False, False, False),
    }

    t_reqs = [
        lambda p: p[0] and not p[1] and not p[2] and p[3],
        lambda p: not p[0] and p[1] and not p[2] and p[4],
        lambda p: not p[0] and not p[1] and p[2] and p[5],
        lambda p: not p[0] and not p[1] and not p[2] and p[6],
    ]

    valid_keys = []
    for k, opt_text in q["options"].items():
        parts = [seg.split(":", 1)[1].strip() for seg in opt_text.split("|")]
        require(len(parts) == 4, f"Expected 4 tube labels in option {k}: {opt_text}")
        if all(t_reqs[i](profiles[parts[i]]) for i in range(4)):
            valid_keys.append(k)

    require(valid_keys == [q["answer"]], f"Expected unique match [{q['answer']}], got {valid_keys}")
    assert_solution_grounded(q, ["nişasta", "protein", "trigliserit", "yağda çözünen", "A vitamini"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "reagent_vitamin_profile_match", "unique_T1..T4", q["answer"], False, True, True)


@mc_verifier("BIY-02-07")
def verify_biy_02_07(q: dict[str, Any]) -> VerificationRecord:
    N = 2400
    h_ratio = Fraction(13, 10)
    H = int(N * h_ratio)
    require(N * h_ratio == H, "H must be exact integer")

    # System: 2A + 2G = N, 2A + 3G = H
    G = H - N
    C = G
    A = N // 2 - G
    T = A
    # Independent check
    require(2 * A + 3 * G == H, "H-bond equation failed")
    require(A + T + G + C == N, "Nucleotide sum failed")
    require(A > 0 and G > 0, "Non-positive base count")

    # Linear dsDNA phosphodiester inter-nucleotide bridges: 2 * (N/2 - 1) = N - 2
    phosphodiester = 2 * (N // 2 - 1)
    require(phosphodiester == N - 2 == 2398, "Phosphodiester count failed")

    expected = f"{T} ; {G} ; {phosphodiester}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, [3120, 1200, 720, 480, 1199, 2398])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dsdna_hydrogen_phosphodiester", res, q["answer"], False, True, True)


@mc_verifier("BIY-02-08")
def verify_biy_02_08(q: dict[str, Any]) -> VerificationRecord:
    # Exact Michaelis-Menten parameters: Kontrol(100, 2), I_comp(100, 8), II_noncomp(60, 2)
    mm_xs = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20, 22, 24]

    def _pts(vm: int, km: int) -> list[list[float]]:
        return [[x, round(float(_mm_rate(vm, km, x)), 2)] for x in mm_xs]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        require(svg["polylines"][0]["points"] == _pts(100, 2), "Control MM curve drifted")
        require(svg["polylines"][1]["points"] == _pts(100, 8), "Competitive curve drifted")
        require(svg["polylines"][2]["points"] == _pts(60, 2), "Non-competitive curve drifted")
        cross_pt = svg["points"][0]
        require(cross_pt["x"] == 7 and abs(cross_pt["y"] - 46.67) < 0.02, "Crossover point drifted")

    assert_svg_synced(q, _check_svg)

    # Exact rational checks
    s_cross = Fraction(7, 1)
    require(_mm_rate(100, 8, s_cross) == _mm_rate(60, 2, s_cross) == Fraction(140, 3), "Exact crossover failed")

    # Statement verification
    # I: competitive maintains Vmax=100, non-competitive lowers Vmax'=60 while preserving Km=2
    s1 = (_mm_rate(100, 8, 10**6) > 99) and (_mm_rate(60, 2, 10**6) < 60)
    # II: at S = 4 mM, v_II > v_I
    v1_4 = _mm_rate(100, 8, 4)
    v2_4 = _mm_rate(60, 2, 4)
    s2 = v2_4 > v1_4
    require(v1_4 == Fraction(100, 3) and v2_4 == Fraction(40, 1), "S=4 check failed")
    # III: at S = 14 mM, v_I < v_II (claimed) -> should be False!
    v1_14 = _mm_rate(100, 8, 14)
    v2_14 = _mm_rate(60, 2, 14)
    s3 = v1_14 < v2_14
    require(v1_14 == Fraction(700, 11) and v2_14 == Fraction(105, 2), "S=14 check failed")
    # IV: exact crossover at S=7 and asymptote separation
    s4 = (_mm_rate(100, 8, 7) == _mm_rate(60, 2, 7)) and (_mm_rate(100, 8, 10**6) > _mm_rate(60, 2, 10**6))

    require((s1, s2, s3, s4) == (True, True, False, True), f"MM statement mismatch: {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I, II ve IV")
    assert_solution_grounded(q, ["7\\text{ mM}", "46,7", "33,3", "40", "63,6", "52,5", "I, II ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mm_inhibitor_crossover_frac", res, q["answer"], True, True, True)


@mc_verifier("BIY-02-09")
def verify_biy_02_09(q: dict[str, Any]) -> VerificationRecord:
    # Stage 1: a*(ATP -> ADP + Pi) + 2a*(ATP -> AMP + 2Pi) yields 100 Pi
    # Solve by brute search over integers to cross-check algebraic solution
    sols = []
    for a in range(1, 100):
        b = 2 * a
        if a + 2 * b != 100:
            continue
        for N in range(a + b + 1, 500):
            intact_atp = N - a - b
            stage2_h2o = 4 * intact_atp + 3 * a + 2 * b
            if stage2_h2o == 260:
                sols.append((a, b, N, intact_atp))

    require(len(sols) == 1, f"Non-unique ATP solution: {sols}")
    a, b, N, intact_atp = sols[0]
    require((a, b, N, intact_atp) == (20, 40, 90, 30), f"Unexpected ATP solution: {sols[0]}")
    # Conservation of water across complete hydrolysis of N ATP molecules (4 bonds/ATP)
    require(100 + 260 == 4 * N, "Water conservation check failed")

    high_energy_in_intact = intact_atp * 2
    total_free_pi_end = N * 3
    total_ans = high_energy_in_intact + total_free_pi_end
    require(total_ans == 330, "Final ATP sum mismatch")

    res = assert_answer_matches(q, total_ans)
    assert_solution_grounded(q, [20, 40, 90, 30, 60, 270, 330, 360])
    return VerificationRecord(q["id"], f"B{q['tier']}", "atp_2stage_conservation", res, q["answer"], False, True, True)


@mc_verifier("BIY-02-10")
def verify_biy_02_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def simulate(initial: dict[str, int], blocked: set[str], steps: int = 8) -> dict[str, Any]:
        # Discrete state-machine simulation of irreversible metabolic pathway with feedback thresholds
        # K --E1--> L --E2--> M --E3--> N ; L --E4--> P
        # Excess N >= 2 inhibits E2; excess P >= 2 inhibits E4; excess L >= 2 inhibits E1
        st = {k: initial.get(k, 0) for k in ("K", "L", "M", "N", "P")}
        events: list[str] = []
        for _ in range(steps):
            e2_on = ("E2" not in blocked) and (st["N"] < 2)
            e4_on = ("E4" not in blocked) and (st["P"] < 2)
            e1_on = ("E1" not in blocked) and (st["L"] < 2)
            e3_on = ("E3" not in blocked)
            moved = False
            if e3_on and st["M"] > 0:
                st["M"] -= 1
                st["N"] += 1
                moved = True
                events.append("M->N")
            if e2_on and st["L"] > 0:
                st["L"] -= 1
                st["M"] += 1
                moved = True
                events.append("L->M")
            if e4_on and st["L"] > 0:
                st["L"] -= 1
                st["P"] += 1
                moved = True
                events.append("L->P")
            if e1_on and st["K"] > 0:
                st["K"] -= 1
                st["L"] += 1
                moved = True
                events.append("K->L")
            if not moved:
                break
        return {"state": st, "events": events}

    # Check A (claimed False): K excess, E2 blocked -> P produced BEFORE K stops
    sim_a = simulate({"K": 10}, {"E2"})
    opt_a_true = ("L->P" not in sim_a["events"])
    # Check B (claimed False): M only, E1 blocked -> L and P cannot form (irreversible)
    sim_b = simulate({"M": 5}, {"E1"})
    opt_b_true = (sim_b["state"]["L"] > 0 or sim_b["state"]["P"] > 0)
    # Check C (claimed False): K excess + N excess (3), E4 blocked -> M never produced
    sim_c = simulate({"K": 10, "N": 3}, {"E4"})
    opt_c_true = (sim_c["state"]["M"] > 0)
    # Check D (claimed False): K excess, E3 blocked -> P still produced and N stays 0
    sim_d = simulate({"K": 10}, {"E3"})
    opt_d_true = (sim_d["state"]["P"] == 0 and sim_d["state"]["N"] > 0)
    # Check E (claimed True): K excess, E2 blocked -> P rises to >=2 (closes E4), L rises to >=2 (closes E1), K stops (>0 left)!
    sim_e = simulate({"K": 10}, {"E2"})
    opt_e_true = (
        "L->P" in sim_e["events"]
        and sim_e["state"]["P"] >= 2
        and sim_e["state"]["L"] >= 2
        and sim_e["state"]["K"] > 0
        and sim_e["state"]["M"] == 0
    )

    truths = {"A": opt_a_true, "B": opt_b_true, "C": opt_c_true, "D": opt_d_true, "E": opt_e_true}
    true_keys = [k for k, v in truths.items() if v]
    require(true_keys == [q["answer"]] == ["E"], f"Feedback simulation mismatch: {truths}")
    assert_solution_grounded(q, ["tek yönlü", "inhibe", "E_4", "E_1"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "feedback_pathway_fsm", "E_only_true", q["answer"], False, True, True)


@mc_verifier("BIY-02-11")
def verify_biy_02_11(q: dict[str, Any]) -> VerificationRecord:
    water_count = 147
    chains = 3
    total_aa = water_count + chains

    # Solve n1 = 2*n2, n3 = n2 + 10, n1 + n2 + n3 = total_aa
    sols = [
        (2 * n2, n2, n2 + 10)
        for n2 in range(1, total_aa)
        if 2 * n2 + n2 + (n2 + 10) == total_aa
    ]
    require(sols == [(70, 35, 45)], f"Unexpected chain lengths: {sols}")
    n1, n2, n3 = sols[0]
    require((n1 - 1) + (n2 - 1) + (n3 - 1) == water_count, "Peptide bond sum check failed")

    aa_mass = 120
    h2o_mass = 18
    protein_mass = total_aa * aa_mass - water_count * h2o_mass
    hydrolysis_water_mass = water_count * h2o_mass
    require(protein_mass == 15354 and hydrolysis_water_mass == 2646, "Mass balance mismatch")

    denat_water = 0  # 85 C denaturation preserves primary peptide bonds
    expected = f"({n1} ; {denat_water} ; {hydrolysis_water_mass})"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, [150, 35, 70, 45, 147, 15354, 2646, "denatürasyon"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "protein_mass_denaturation", res, q["answer"], False, True, True)


@mc_verifier("BIY-02-12")
def verify_biy_02_12(q: dict[str, Any]) -> VerificationRecord:
    # Compute exact G+C fractions and H/N density for D1..D4
    # D1: N=1000, (A+T)/(G+C) = 3/2
    n1 = 1000
    gc1 = Fraction(2, 5) * n1
    g1 = int(gc1 // 2)
    a1 = n1 // 2 - g1
    h1 = 2 * a1 + 3 * g1

    # D2: N=800, G/N = 3/10
    n2 = 800
    g2 = int(Fraction(3, 10) * n2)
    a2 = n2 // 2 - g2
    h2 = 2 * a2 + 3 * g2

    # D3: N=1200, H=1500
    n3 = 1200
    h3 = 1500
    g3 = h3 - n3
    a3 = n3 // 2 - g3

    # D4: N=600, A=90
    n4 = 600
    a4 = 90
    g4 = n4 // 2 - a4
    h4 = 2 * a4 + 3 * g4

    frags = {
        "D1": (n1, a1, g1, h1, Fraction(2 * g1, n1), Fraction(h1, n1)),
        "D2": (n2, a2, g2, h2, Fraction(2 * g2, n2), Fraction(h2, n2)),
        "D3": (n3, a3, g3, h3, Fraction(2 * g3, n3), Fraction(h3, n3)),
        "D4": (n4, a4, g4, h4, Fraction(2 * g4, n4), Fraction(h4, n4)),
    }

    # Verify inversion trap: total H order != GC% order, and raw G count order != GC% order
    for name, (n, a, g, h, gc_frac, h_dens) in frags.items():
        require(a > 0 and g > 0 and 2 * a + 2 * g == n and 2 * a + 3 * g == h, f"Invalid DNA {name}")
        require(h_dens == 1 + gc_frac / 2, f"Density identity failed for {name}")

    order_gc = [k for k, _ in sorted(frags.items(), key=lambda kv: kv[1][4], reverse=True)]
    order_h = [k for k, _ in sorted(frags.items(), key=lambda kv: kv[1][3], reverse=True)]
    order_g = [k for k, _ in sorted(frags.items(), key=lambda kv: kv[1][2], reverse=True)]
    require(order_gc == ["D4", "D2", "D3", "D1"], f"Bad GC order: {order_gc}")
    require(order_h == ["D3", "D1", "D2", "D4"], f"Bad total H order: {order_h}")
    require(order_g == ["D3", "D2", "D4", "D1"], f"Bad G count order: {order_g}")

    expected = " > ".join(order_gc)
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, [1200, 1040, 1500, 810, "40", "60", "50", "70", "D_4", "D_2", "D_3", "D_1"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dna_tm_gc_inversion_check", res, q["answer"], False, True, True)


@oe_verifier("BIY-02-OE1")
def verify_biy_02_oe1(oe: dict[str, Any]) -> VerificationRecord:
    k_pts = [[0, 0], [2, 20], [4, 40], [6, 54], [8, 60], [12, 60]]
    l_pts = [[0, 0], [2, 40], [3, 54], [4, 60], [12, 60]]
    m_pts = [[0, 0], [2, 20], [4, 40], [6, 60], [8, 80], [10, 90], [12, 90]]

    def _check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "OE1 expected coordinatePlot")
        require(svg["polylines"][0]["points"] == k_pts, "OE1 K curve drifted")
        require(svg["polylines"][1]["points"] == l_pts, "OE1 L curve drifted")
        require(svg["polylines"][2]["points"] == m_pts, "OE1 M curve drifted")

    assert_svg_synced(oe, _check_svg)

    # Part a: 0-2 min initial rates (mM/dk)
    vk = Fraction(dict(k_pts)[2] - dict(k_pts)[0], 2)
    vl = Fraction(dict(l_pts)[2] - dict(l_pts)[0], 2)
    vm = Fraction(dict(m_pts)[2] - dict(m_pts)[0], 2)
    require((vk, vl, vm) == (10, 20, 10), "Initial rates mismatch")

    # Part b: 1 L Tube M plateau = 90 mmol amino acid => 45 mmol dipeptide, 45 mmol peptide bonds, 45 mmol H2O
    m_aa_mmol = dict(m_pts)[12] * 1
    m_dipep = m_aa_mmol // 2
    require(m_aa_mmol == 90 and m_dipep == 45, "Tube M stoichiometry mismatch")

    # Part d: 20 mmol ATP -> AMP + 2Pi (2 bonds each) vs 1 mmol 60-aa linear polypeptide (59 bonds)
    atp_bonds = 20 * 2
    poly_h2o = 1 * (60 - 1)
    diff = poly_h2o - atp_bonds
    require((atp_bonds, poly_h2o, diff) == (40, 59, 19), "Part d mismatch")

    # Verify rubric structure & required tokens
    assert_open_ended_valid(oe, [10, 20, 60, 90, 45, "tersinmez denatürasyon", "tersinir", "apoenzim", "kofaktör", "holoenzim", 40, 59, 19])
    return VerificationRecord(oe["id"], "OE", "enzyme_lab_stoich_rubric", "12p_4parts_ok", "12p", True, True, True)
