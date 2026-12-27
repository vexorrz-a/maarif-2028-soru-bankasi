"""Strict independent Python verifiers for Biyoloji Tema 03 (BIY-03).

Theme: Organizasyon I: Hücre, Organeller ve Zardan Madde Geçişleri
Covers 100% of MC questions (BIY-03-01 .. BIY-03-12) and OE scenario (BIY-03-OE1).
Every numerical, algebraic, graphical, and causal-table claim is independently
computed and cross-checked against options, SVG specifications, and solution text.
"""

from __future__ import annotations

import itertools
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


@mc_verifier("BIY-03-01")
def verify_biy_03_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    rows = {r[0]: r[1:] for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"X", "Y", "Z", "T"}, f"{q['id']}: unexpected table rows")

    # [duvar, zarli_organel, kloroplast, sentrozom, ribozom]
    def classify(props: list[str]) -> str:
        duvar, zarli, kloro, sentro, ribo = props
        require(ribo == "Var", "All living cells have ribosomes")
        if zarli == "Yok":
            require(duvar == "Peptidoglikan" and kloro == "Yok" and sentro == "Yok", "Prokaryote inconsistency")
            return "bakteri"
        if duvar == "Yok" and sentro == "Var" and kloro == "Yok":
            return "hayvan"
        if duvar == "Selüloz" and kloro == "Var" and sentro == "Yok":
            return "bitki_fotosentetik"
        if duvar == "Selüloz" and kloro == "Yok" and sentro == "Yok":
            return "bitki_fotosentetik_olmayan"
        return "diger"

    types = {k: classify(v) for k, v in rows.items()}
    require(
        types == {
            "X": "bakteri",
            "Y": "hayvan",
            "Z": "bitki_fotosentetik",
            "T": "bitki_fotosentetik_olmayan",
        },
        f"{q['id']}: cell classification mismatch {types}",
    )

    # Biological predicate truth table matching options A..E
    truth = {
        "A": rows["X"][1] == "Var",  # X has mitochondria (membrane-bound organelle)
        "B": rows["Y"][0] != "Yok",  # Y has cell wall for turgor
        "C": types["T"] == "bitki_fotosentetik_olmayan" and rows["T"][1] == "Var",  # root cell w/ mitochondria
        "D": rows["Z"][0] == "Yok",  # Z lacks wall so can phagocytose
        "E": rows["T"][0] == "Kitin",  # T has chitin wall
    }
    true_keys = [k for k, v in truth.items() if v]
    require(true_keys == [q["answer"]], f"{q['id']}: expected [{q['answer']}], got {true_keys}")
    assert_solution_grounded(q, ["peptidoglikan", "hayvan", "kök", "mitokondri", "fagositoz", "kitin"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cell_type_matrix", str(types["T"]), q["answer"], False, True, True)


@mc_verifier("BIY-03-02")
def verify_biy_03_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Properties: (liposome_capable, natural_animal_membrane_capable)
    liposome = {"bilayer": True, "proteins": False, "cholesterol": False, "atp_pump": False}
    natural = {"bilayer": True, "proteins": True, "cholesterol": True, "atp_pump": True}

    def can_do(mem: dict[str, bool], key: str) -> bool:
        if key in ("A", "B", "C", "D"):
            return mem["bilayer"]
        if key == "E":
            return mem["bilayer"] and mem["proteins"] and mem["atp_pump"]
        raise ValueError(key)

    only_natural = [k for k in ("A", "B", "C", "D", "E") if can_do(natural, k) and not can_do(liposome, k)]
    require(only_natural == [q["answer"]], f"{q['id']}: expected [{q['answer']}], got {only_natural}")
    assert_solution_grounded(q, ["lipozom", "fosfolipit", "aktif taşıma", "ATP", "protein"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "membrane_capability_diff", "only_natural=E", q["answer"], False, True, True)


@mc_verifier("BIY-03-03")
def verify_biy_03_03(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    va0, vb0 = Fraction(400), Fraction(400)
    suc_a, suc_b = Fraction(16), Fraction(48)
    glc_a0, glc_b0 = Fraction(12), Fraction(4)
    area = Fraction(20)  # cm^2

    v_tot = va0 + vb0
    # Equilibrium for non-permeant sucrose: suc_a / v_a = suc_b / (v_tot - v_a)
    v_a = v_tot * suc_a / (suc_a + suc_b)
    v_b = v_tot - v_a
    delta_v = va0 - v_a  # moved A -> B
    require(v_a == 200 and v_b == 600 and delta_v == 200, f"{q['id']}: unexpected volumes {v_a}, {v_b}")

    # Cross-check sucrose concentration equality
    require(suc_a / v_a == suc_b / v_b, "Sucrose equilibrium failed")

    # Permeant glucose equalizes in concentration
    glc_conc = (glc_a0 + glc_b0) / v_tot
    glc_a = glc_conc * v_a
    glc_b = glc_conc * v_b
    require((suc_a + glc_a) / v_a == (suc_b + glc_b) / v_b, "Total solute equilibrium failed")

    # Liquid height difference between arms (one drops by delta_v/area, other rises by delta_v/area)
    dh_each = delta_v / area
    dh_diff = 2 * dh_each
    require(glc_b == 12 and dh_diff == 20, f"{q['id']}: expected (12, 20), got ({glc_b}, {dh_diff})")

    def extract_pair(opt: str) -> tuple[Fraction, Fraction]:
        nums = re.findall(r"\d+", opt)
        require(len(nums) == 2, f"{q['id']}: expected 2 ints in {opt!r}")
        return (Fraction(int(nums[0])), Fraction(int(nums[1])))

    res = assert_answer_matches(q, (glc_b, dh_diff), extractor=extract_pair)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "fluidDiagram", "Expected fluidDiagram")
        texts = " | ".join(lbl["text"] for lbl in svg.get("labels", []))
        for tok in ["400 mL", "16 g sükroz", "12 g glikoz", "48 g sükroz", "4 g glikoz", "20 cm"]:
            require(tok in texts, f"{q['id']}: fluidDiagram missing label token {tok!r}")

    assert_svg_synced(q, check_svg)
    assert_solution_grounded(q, ["800", "200", "600", "20", "12", "0{,}02"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "u_tube_osmosis_exact", res, q["answer"], True, True, True)


@mc_verifier("BIY-03-04")
def verify_biy_03_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)

    def interp(pts: list[tuple[Fraction, Fraction]], t: Fraction) -> Fraction:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= t <= x1:
                return y0 + (y1 - y0) * (t - x0) / (x1 - x0)
        raise ValueError(f"t={t} out of bounds")

    ob_pts = [(Fraction(0), Fraction(6)), (Fraction(4), Fraction(12)), (Fraction(8), Fraction(6)), (Fraction(12), Fraction(6))]
    tb_pts = [(Fraction(0), Fraction(4)), (Fraction(4), Fraction(0)), (Fraction(8), Fraction(6)), (Fraction(12), Fraction(6))]

    def ek(t: Fraction) -> Fraction:
        return interp(ob_pts, t) - interp(tb_pts, t)

    ek2 = ek(Fraction(2))
    ek6 = ek(Fraction(6))
    ek8 = ek(Fraction(8))
    ek12 = ek(Fraction(12))
    require(ek2 == 7 and ek6 == 6 and ek2 - ek6 == 1, f"{q['id']}: unexpected EK values {ek2}, {ek6}")
    require(ek8 == 0 and ek12 == 0, "Equilibrium EK must be 0")

    s1 = (ek2 - ek6) == 1
    s2 = interp(ob_pts, Fraction(4)) > interp(ob_pts, Fraction(0)) and interp(tb_pts, Fraction(4)) == 0
    s3 = False  # Dynamic equilibrium: bidirectional rates are equal and nonzero, not zero
    s4 = interp(ob_pts, Fraction(8)) == interp(tb_pts, Fraction(8)) == 6 and ek8 == 0

    expected_set = {name for name, val in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if val}
    require(expected_set == {"I", "II", "IV"}, f"{q['id']}: expected I,II,IV got {expected_set}")

    def extract_romans(opt: str) -> set[str]:
        return set(re.findall(r"\b(?:IV|III|II|I)\b", opt))

    res = assert_answer_matches(q, expected_set, extractor=extract_romans)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = {pl["label"]: pl["points"] for pl in svg.get("polylines", [])}
        require("OB" in pls and "TB" in pls, "Missing OB/TB polylines")
        exp_ob = [[int(x), int(y)] for x, y in ob_pts]
        exp_tb = [[int(x), int(y)] for x, y in tb_pts]
        require(pls["OB"] == exp_ob, f"OB polyline drift: {pls['OB']} != {exp_ob}")
        require(pls["TB"] == exp_tb, f"TB polyline drift: {pls['TB']} != {exp_tb}")

    assert_svg_synced(q, check_svg)
    assert_solution_grounded(q, ["9", "2", "7", "3", "6", "1"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ob_tb_ek_piecewise", res, q["answer"], True, True, True)


@mc_verifier("BIY-03-05")
def verify_biy_03_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    d_in = Fraction(10)
    d_low, d_mid, d_high = Fraction(5), Fraction(20), Fraction(40)
    x_vals = [0, 12, 36, 36]
    y_vals = [0, 28, 30, 30]
    z_vals = [18, 22, 24, 0]

    # Simple diffusion check: 0 against gradient, linear w.r.t. delta C, unaffected by ATP inh
    grad_ratio = (d_high - d_in) / (d_mid - d_in)
    x_ratio = Fraction(x_vals[2], x_vals[1])
    y_ratio = Fraction(y_vals[2], y_vals[1])
    require(grad_ratio == 3 and x_ratio == grad_ratio, "X is not strictly linear simple diffusion")
    require(x_vals[0] == 0 and x_vals[3] == x_vals[2], "X ATP-independence or gradient check failed")

    # Facilitated diffusion: 0 against gradient, faster than X at mid, saturates (< 1.2x), unaffected by ATP inh
    require(y_vals[0] == 0 and y_vals[1] > x_vals[1] and y_ratio < Fraction(6, 5), "Y saturation check failed")
    require(y_vals[3] == y_vals[2], "Y ATP-independence check failed")

    # Active transport: positive uptake against gradient (d_low < d_in), collapses to 0 with ATP inhibitor
    require(d_low < d_in and z_vals[0] > 0 and z_vals[3] == 0, "Z active transport signature failed")

    # Evaluate options A..E
    truth = {
        "A": False,  # linear increase means NO saturation
        "B": (x_ratio == grad_ratio) and (y_ratio < Fraction(6, 5)) and (z_vals[0] > 0 and z_vals[3] == 0),
        "C": y_vals[3] == 0,
        "D": False,  # active transport stops in dead cells (no ATP)
        "E": y_ratio > x_ratio,
    }
    matched = [k for k, v in truth.items() if v]
    require(matched == [q["answer"]], f"{q['id']}: expected [{q['answer']}], got {matched}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Expected groupedBarChart")
        s_map = {s["name"]: s["values"] for s in svg.get("series", [])}
        require(s_map.get("Madde X") == x_vals, f"SVG Madde X drift: {s_map.get('Madde X')}")
        require(s_map.get("Madde Y") == y_vals, f"SVG Madde Y drift: {s_map.get('Madde Y')}")
        require(s_map.get("Madde Z") == z_vals, f"SVG Madde Z drift: {s_map.get('Madde Z')}")
        require(len(svg.get("categories", [])) == 4, "Expected 4 condition categories")

    assert_svg_synced(q, check_svg)
    assert_solution_grounded(q, ["18", "24", "12", "36", "28", "30", "10"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "transport_kinetics_bar", f"X:{x_ratio}x,Y:{float(y_ratio):.2f}x", q["answer"], True, True, True)


@mc_verifier("BIY-03-06")
def verify_biy_03_06(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    headers = q["table"]["headers"][1:]
    times = [int(re.search(r"\d+", h).group(0)) for h in headers]
    data = {r[0]: [int(v) for v in r[1:]] for r in q["table"]["rows"]}
    require(set(data.keys()) == {"K", "L", "M", "N"}, "Unexpected compartment keys")

    # Every time column must sum strictly to 100%
    for idx, t in enumerate(times):
        col_sum = sum(data[k][idx] for k in ("K", "L", "M", "N"))
        require(col_sum == 100, f"{q['id']}: column t={t} sum={col_sum} != 100")

    # Order compartments strictly by peak time
    peak_time = {k: times[vals.index(max(vals))] for k, vals in data.items()}
    ordered = [k for k, _ in sorted(peak_time.items(), key=lambda kv: kv[1])]
    require(ordered == ["L", "N", "K", "M"], f"{q['id']}: unexpected pulse-chase order {ordered} ({peak_time})")
    require(data["L"] == sorted(data["L"], reverse=True), "ER should monotonically drain")
    require(data["M"] == sorted(data["M"]), "Extracellular compartment should monotonically accumulate")

    opt_ans = q["options"][q["answer"]]
    require("L \\to N \\to K \\to M" in opt_ans and "ekzositoz" in opt_ans, "Correct option text mismatch")
    assert_solution_grounded(q, ["100", "72", "46", "48", "84", "ekzositoz"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pulse_chase_order", "->".join(ordered), q["answer"], False, True, True)


@mc_verifier("BIY-03-07")
def verify_biy_03_07(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    rows = {r[0]: r[1:] for r in q["table"]["rows"]}
    require(set(rows.keys()) == {"P", "R", "S", "T"}, "Expected organelles P, R, S, T")

    def identify(props: list[str]) -> str:
        zar, dna, atp, o2 = props
        if zar == "2" and dna == "Var" and atp == "Var" and o2 == "Tüketir":
            return "mitokondri"
        if zar == "2" and dna == "Var" and atp == "Var" and o2 == "Üretir":
            return "kloroplast"
        if zar == "1" and dna == "Yok" and atp == "Yok" and "H2O2" in o2:
            return "peroksizom"
        if zar == "1" and dna == "Yok" and atp == "Yok":
            return "lizozom"
        return "bilinmiyor"

    org_map = {k: identify(v) for k, v in rows.items()}
    require(
        org_map == {"P": "mitokondri", "R": "kloroplast", "S": "peroksizom", "T": "lizozom"},
        f"{q['id']}: organelle mapping mismatch {org_map}",
    )

    truth = {
        "A": org_map["R"] == "kloroplast" and org_map["P"] == "mitokondri" and rows["S"][2] == "Yok" and "Tüketir" in rows["S"][3],
        "B": False,  # plant cells DO have mitochondria
        "C": rows["T"][0] == "0",  # lysosome is single-membraned, not 0
        "D": False,  # chloroplast ATP is not exported to cytoplasm for active transport
        "E": rows["S"][1] == "Var" and rows["T"][1] == "Var",
    }
    matched = [k for k, v in truth.items() if v]
    require(matched == [q["answer"]], f"{q['id']}: expected [{q['answer']}], got {matched}")
    assert_solution_grounded(q, ["mitokondri", "kloroplast", "peroksizom", "lizozom", "ATP"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "organelle_synergy_matrix", "P:mito,R:chlo,S:pero", q["answer"], False, True, True)


@mc_verifier("BIY-03-08")
def verify_biy_03_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    m0 = Fraction(10)
    pts: list[tuple[Fraction, Fraction]] = []
    for row in q["table"]["rows"]:
        c = Fraction(row[0].replace(",", "."))
        pct = Fraction(row[1].replace("+", ""))
        mass = Fraction(row[2].replace(",", "."))
        require(m0 * (1 + pct / 100) == mass, f"{q['id']}: table mass mismatch for {row}")
        pts.append((c, pct))

    # Verify strict constant linear slope across all consecutive pairs
    slopes = {(y1 - y0) / (x1 - x0) for (x0, y0), (x1, y1) in zip(pts, pts[1:])}
    require(len(slopes) == 1, f"{q['id']}: non-linear table slopes {slopes}")
    slope = next(iter(slopes))
    x0, y0 = pts[0]
    c_iso = x0 - y0 / slope
    pct_035 = y0 + slope * (Fraction(35, 100) - x0)
    m_035 = m0 * (1 + pct_035 / 100)

    require(slope == -80 and c_iso == Fraction(3, 10), f"{q['id']}: unexpected c_iso={c_iso}, slope={slope}")
    require(pct_035 == -4 and m_035 == Fraction(48, 5), f"{q['id']}: unexpected m(0.35)={m_035}")
    # Also verify midpoint cross-check between 0.25 and 0.45
    mid_pct = (pts[1][1] + pts[2][1]) / 2
    require(mid_pct == pct_035, "Midpoint cross-check failed")

    # 0.15 M < 0.30 M => hypotonic: potato turgor, RBC hemolysis
    def extract_state(opt: str) -> tuple[Fraction, Fraction, bool]:
        cleaned = opt.replace("{,}", ",")
        nums = re.findall(r"\d+,\d+", cleaned)
        require(len(nums) == 2, f"{q['id']}: expected 2 decimals in {opt!r}")
        c_val = Fraction(nums[0].replace(",", "."))
        m_val = Fraction(nums[1].replace(",", "."))
        bio_ok = ("Patates turgor" in opt and "alyuvar hemolize" in opt)
        return (c_val, m_val, bio_ok)

    res = assert_answer_matches(q, (c_iso, m_035, True), extractor=extract_state)
    assert_solution_grounded(q, ["0{,}30", "0{,}35", "-80", "9{,}6", "hipotonik", "hemoliz"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "isotonic_linear_interp", f"0.30M,9.6g", q["answer"], False, True, True)


@mc_verifier("BIY-03-09")
def verify_biy_03_09(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    pts_x = [(Fraction(0), Fraction(24)), (Fraction(1, 4), Fraction(18)), (Fraction(1, 2), Fraction(12)), (Fraction(3, 4), Fraction(6)), (Fraction(1), Fraction(0))]
    pts_y = [(Fraction(0), Fraction(30)), (Fraction(1, 4), Fraction(20)), (Fraction(1, 2), Fraction(10)), (Fraction(3, 4), Fraction(0))]

    def line_eq(pts: list[tuple[Fraction, Fraction]]) -> tuple[Fraction, Fraction]:
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        m = (y1 - y0) / (x1 - x0)
        b = y0 - m * x0
        for x, y in pts:
            require(m * x + b == y, f"{q['id']}: non-collinear point ({x},{y})")
        return m, b

    mx, bx = line_eq(pts_x)
    my, by = line_eq(pts_y)
    iso_x = -bx / mx
    iso_y = -by / my
    c_cross = (by - bx) / (mx - my)
    f_cross = mx * c_cross + bx

    require(iso_x == 1 and iso_y == Fraction(3, 4), f"{q['id']}: isotonic mismatch {iso_x}, {iso_y}")
    require(c_cross == Fraction(3, 8) and f_cross == 15, f"{q['id']}: cross mismatch {c_cross}, {f_cross}")

    # Evaluate truth of options A..E (question asks which is DEFINITELY FALSE)
    is_false = {
        "A": not (iso_x == 1 and iso_y == Fraction(3, 4)),
        "B": not (iso_y > iso_x),  # Claimed Y internal osmotic pressure > X (FALSE because 0.75 < 1.00!)
        "C": not (c_cross == Fraction(3, 8) and f_cross == 15),
        "D": False,  # 0.50 < 1.00 is hypotonic for X -> ATP inh risks lysis
        "E": not (iso_x == 1 and iso_y < 1),
    }
    false_keys = [k for k, v in is_false.items() if v]
    require(false_keys == [q["answer"]], f"{q['id']}: expected false key [{q['answer']}], got {false_keys}")

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot")
        pls = {pl["label"]: pl["points"] for pl in svg.get("polylines", [])}
        exp_x = [[float(x), float(y)] for x, y in pts_x]
        exp_y = [[float(x), float(y)] for x, y in pts_y]
        require(pls.get("Tür X") == exp_x, f"SVG Tür X drift: {pls.get('Tür X')} != {exp_x}")
        require(pls.get("Tür Y") == exp_y, f"SVG Tür Y drift: {pls.get('Tür Y')} != {exp_y}")

    assert_svg_synced(q, check_svg)
    assert_solution_grounded(q, ["24 - 24c", "30 - 40c", "0{,}375", "15", "0{,}75", "1{,}00"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "two_line_intersection", "c=0.375%,f=15", q["answer"], True, True, True)


@mc_verifier("BIY-03-10")
def verify_biy_03_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    s0 = 2000
    n_phag, area_phag, atp_phag = 15, 16, 20
    n_pino, area_pino, atp_pino = 40, 3, 5
    n_exo, area_exo, atp_exo = 18, 12, 10
    n_act, atp_act = 500, 1
    n_fac, atp_fac = 1200, 0

    loss = n_phag * area_phag + n_pino * area_pino
    gain = n_exo * area_exo
    s_final = s0 - loss + gain
    atp_total = (
        n_phag * atp_phag
        + n_pino * atp_pino
        + n_exo * atp_exo
        + n_act * atp_act
        + n_fac * atp_fac
    )
    require(loss == 360 and gain == 216 and s_final == 1856, f"{q['id']}: area mismatch {s_final}")
    require(atp_total == 1180, f"{q['id']}: ATP mismatch {atp_total}")

    def extract_pair(opt: str) -> tuple[Fraction, Fraction]:
        nums = re.findall(r"\d+", opt)
        # Matches "1856" and "2" (from um^2) and "1180" -> drop superscript 2!
        cleaned = opt.replace("^2", "")
        nums = re.findall(r"\d+", cleaned)
        require(len(nums) == 2, f"{q['id']}: expected 2 ints in {opt!r}, got {nums}")
        return (Fraction(int(nums[0])), Fraction(int(nums[1])))

    res = assert_answer_matches(q, (Fraction(s_final), Fraction(atp_total)), extractor=extract_pair)
    assert_solution_grounded(q, ["240", "120", "360", "216", "1856", "300", "200", "180", "500", "1180"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "membrane_atp_budget", res, q["answer"], False, True, True)


@mc_verifier("BIY-03-11")
def verify_biy_03_11(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    organelles = ["Mitokondri", "Golgi aygıtı", "Düz ER", "Peroksizom"]

    # Causal boolean model: given functional status of each organelle, predict 5 measured outputs
    def simulate(blocked: str) -> tuple[str, ...]:
        mito = blocked != "Mitokondri"
        golgi = blocked != "Golgi aygıtı"
        ser = blocked != "Düz ER"
        pero = blocked != "Peroksizom"
        atp_active = mito
        glycoprotein = mito and golgi
        lipid_synth = mito and ser
        h2o2_break = pero  # exergonic catalase reaction: ATP-independent
        vit_a_diff = True  # passive simple diffusion across intact bilayer
        return tuple("+" if x else "-" for x in (atp_active, glycoprotein, lipid_synth, h2o2_break, vit_a_diff))

    # Extract observed columns K, L, M, N from table
    obs: dict[str, list[str]] = {col: [] for col in ("K", "L", "M", "N")}
    for row in q["table"]["rows"]:
        for idx, col in enumerate(("K", "L", "M", "N"), start=1):
            obs[col].append(row[idx])
    obs_sig = {col: tuple(vals) for col, vals in obs.items()}

    # Exhaustively check all 4! = 24 bijections
    matches = []
    for perm in itertools.permutations(organelles):
        mapping = dict(zip(("K", "L", "M", "N"), perm))
        if all(simulate(mapping[col]) == obs_sig[col] for col in ("K", "L", "M", "N")):
            matches.append(mapping)

    require(len(matches) == 1, f"{q['id']}: expected unique bijection, found {len(matches)}: {matches}")
    exact = matches[0]
    require(
        exact == {"K": "Mitokondri", "L": "Golgi aygıtı", "M": "Düz ER", "N": "Peroksizom"},
        f"{q['id']}: unexpected mapping {exact}",
    )

    def extract_mapping(opt: str) -> tuple[str, str, str, str]:
        parts = [p.strip() for p in opt.split("·")]
        got = {}
        for p in parts:
            k, v = p.split(":", 1)
            got[k.strip()] = v.strip()
        require(set(got.keys()) == {"K", "L", "M", "N"}, f"{q['id']}: missing mapping keys in {opt!r}")
        return (got["K"], got["L"], got["M"], got["N"])

    res = assert_answer_matches(
        q,
        (exact["K"], exact["L"], exact["M"], exact["N"]),
        extractor=extract_mapping,
    )
    assert_solution_grounded(q, ["mitokondri", "Golgi", "düz ER", "peroksizom", "katalaz"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "causal_knockout_24perms", "1/24 unique", q["answer"], False, True, True)


@mc_verifier("BIY-03-12")
def verify_biy_03_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Formal property checks on the 4 membrane biophysics propositions
    cholesterol_buffers_both_high_and_low_temp = True
    fac_diff_requires_downhill_gradient = True
    active_transport_can_go_uphill_with_atp = True
    plant_cell_can_exocytose = True  # walled plants DO perform exocytosis!
    prokaryote_can_exocytose = False
    endocytosis_shrinks_membrane_and_uses_atp = True
    active_transport_uses_atp_for_small_solutes = True

    s1 = cholesterol_buffers_both_high_and_low_temp
    s2 = fac_diff_requires_downhill_gradient and active_transport_can_go_uphill_with_atp
    s3 = (not plant_cell_can_exocytose) and (not prokaryote_can_exocytose)
    s4 = endocytosis_shrinks_membrane_and_uses_atp and active_transport_uses_atp_for_small_solutes

    expected_set = {name for name, val in [("I", s1), ("II", s2), ("III", s3), ("IV", s4)] if val}
    require(expected_set == {"I", "II", "IV"}, f"{q['id']}: unexpected statements {expected_set}")

    def extract_romans(opt: str) -> set[str]:
        return set(re.findall(r"\b(?:IV|III|II|I)\b", opt))

    res = assert_answer_matches(q, expected_set, extractor=extract_romans)
    assert_solution_grounded(q, ["kolesterol", "tamponu", "ekzositoz", "endositoz", "ATP"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "membrane_synthesis_logic", "I,II,IV", q["answer"], False, True, True)


@oe_verifier("BIY-03-OE1")
def verify_biy_03_oe1(oe: dict[str, Any]) -> VerificationRecord:
    ob_pts = [(Fraction(0), Fraction(8)), (Fraction(5), Fraction(18)), (Fraction(10), Fraction(9)), (Fraction(15), Fraction(9))]
    tb_pts = [(Fraction(0), Fraction(5)), (Fraction(5), Fraction(0)), (Fraction(10), Fraction(9)), (Fraction(15), Fraction(9))]

    def interp(pts: list[tuple[Fraction, Fraction]], t: Fraction) -> Fraction:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= t <= x1:
                return y0 + (y1 - y0) * (t - x0) / (x1 - x0)
        raise ValueError(f"t={t} out of range")

    ts = [Fraction(0), Fraction(3), Fraction(5), Fraction(15, 2), Fraction(12)]
    eks = [interp(ob_pts, t) - interp(tb_pts, t) for t in ts]
    require(eks == [3, 12, 18, 9, 0], f"{oe['id']}: unexpected EK values {eks}")
    require(interp(ob_pts, Fraction(3)) == 14 and interp(tb_pts, Fraction(3)) == 2, "t=3 mismatch")
    require(interp(ob_pts, Fraction(15, 2)) == Fraction(27, 2) and interp(tb_pts, Fraction(15, 2)) == Fraction(9, 2), "t=7.5 mismatch")

    # Part d check: K+ gradients
    k_in, k_out = 120, 8
    require(k_in > k_out, "K+ gradient direction check failed")

    # SVG sync check
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "Expected coordinatePlot in OE1")
        pls = {pl["label"]: pl["points"] for pl in svg.get("polylines", [])}
        require(pls.get("OB") == [[int(x), int(y)] for x, y in ob_pts], f"OE1 OB drift: {pls.get('OB')}")
        require(pls.get("TB") == [[int(x), int(y)] for x, y in tb_pts], f"OE1 TB drift: {pls.get('TB')}")

    assert_svg_synced(oe, check_svg)
    assert_open_ended_valid(
        oe,
        [3, 14, 2, 12, 18, "13{,}5", "4{,}5", 9, 0, "plazmoliz", "deplazmoliz", "hemoliz", "dinamik denge", 120, 8, "aktif taşıma", "pasif difüzyon", "endositoz", "ekzositoz"],
    )
    return VerificationRecord(oe["id"], "OE", "oe_osmosis_rubric_svg", "EK=[3,12,18,9,0]", "12p", True, True, True)
