"""Strict independent Python verifiers for Fizik Tema 01 (FIZ-01).

Covers 100% of MC questions (FIZ-01-01 .. FIZ-01-12) and ODSGM scenario
(FIZ-01-OE1) with zero shortcuts:
- SI fundamental dimension vectors computed algebraically and cross-checked
- Exact Fraction arithmetic for unit conversions, ratios, error bounds, calibration fits
- SVG/table round-trip checks reading values straight back out of svgSpec/table
- Solution grounding checks and forbidden 11-12 scope hygiene checks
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

FORBIDDEN_TERMS = [
    "aydınlanma",
    "düzlem ayna",
    "küresel ayna",
    "mercek",
    "prizma",
    "elektrostatik",
    "coulomb",
    "tork",
    "çembersel hareket",
    "basit harmonik",
    "eğik atış",
    "yatay atış",
]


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


def _check_no_forbidden_scope(item: dict[str, Any]) -> None:
    blob = " ".join(
        str(v)
        for v in [
            item.get("stem", ""),
            item.get("context", ""),
            item.get("solution", ""),
            item.get("sampleSolution", ""),
            item.get("trapNote", ""),
            *(item.get("options", {}).values()),
        ]
    ).lower()
    for term in FORBIDDEN_TERMS:
        require(term not in blob, f"{item['id']}: forbidden 11-12 topic detected: {term!r}")


def _dim_add(d1: tuple[int, ...], d2: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(a + b for a, b in zip(d1, d2))


def _dim_sub(d1: tuple[int, ...], d2: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(a - b for a, b in zip(d1, d2))


def _dim_scale(d: tuple[int, ...], k: int) -> tuple[int, ...]:
    return tuple(a * k for a in d)


def _tr_decimal_to_frac(s: str) -> Fraction:
    return Fraction(s.strip().replace(",", "."))


def _parse_sci_si_option(raw: str, dims_order: tuple[str, ...]) -> tuple[Fraction, tuple[int, ...]]:
    """Parse LaTeX like '$8 \\times 10^{-2}\\text{ kg}\\cdot\\text{m}^{-1}\\cdot\\text{s}^{-1}$'."""
    s = raw.replace("$", "").strip()
    m_num = re.match(
        r"([0-9]+(?:\{,\}[0-9]+|[,.][0-9]+)?)\s*\\times\s*10\^\{([+-]?\d+)\}",
        s,
    )
    require(m_num is not None, f"Could not parse scientific value in option: {raw!r}")
    mant_str = m_num.group(1).replace("{,}", ".").replace(",", ".")
    exp10 = int(m_num.group(2))
    val = Fraction(mant_str) * (Fraction(10, 1) ** exp10)

    exps = []
    for sym in dims_order:
        # Match \text{ kg} or \text{m}^{exp} or \text{s}
        m_u = re.search(rf"\\text\{{\s*{sym}\s*\}}(?:\^\{{([+-]?\d+)\}})?", s)
        require(m_u is not None, f"Missing SI unit {sym} in option: {raw!r}")
        exps.append(int(m_u.group(1)) if m_u.group(1) else 1)
    return (val, tuple(exps))


@mc_verifier("FIZ-01-01")
def verify_fiz_01_01(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    # Canonical physical registry: (is_fundamental, vector_or_scalar, si_unit)
    canon = {
        "İvme": ("Türetilmiş", "Vektörel", "m/s²"),
        "Basınç": ("Türetilmiş", "Skaler", "kg/(m·s²)"),
        "Akım şiddeti": ("Temel", "Skaler", "A"),
        "Enerji": ("Türetilmiş", "Skaler", "J"),
        "Kütle": ("Temel", "Skaler", "kg"),
    }
    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 5, "FIZ-01-01 table must have 5 rows")
    valid_labels = []
    for row in rows:
        lbl, name, cls_txt, dir_txt, unit_txt = row
        require(name in canon, f"FIZ-01-01 unknown quantity {name!r}")
        if (cls_txt, dir_txt, unit_txt) == canon[name]:
            valid_labels.append(lbl)
    require(valid_labels == ["II"], f"FIZ-01-01 expected unique valid row ['II'], got {valid_labels}")
    res = assert_answer_matches(q, valid_labels[0])
    assert_solution_grounded(q, [r"\text{m/s}^2", "kg", "skaler", "II"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "si_table_registry", res, q["answer"], False, True, True)


@mc_verifier("FIZ-01-02")
def verify_fiz_01_02(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    expected_subfield = {
        "I": "Yüksek Enerji ve Plazma Fiziği",
        "II": "Nükleer Fizik",
        "III": "Mekanik",
        "IV": "Katıhâl Fiziği",
    }
    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 4, "FIZ-01-02 table must have 4 rows")
    true_rows = []
    for row in rows:
        lbl, _topic, _inst, given_area = row
        require(lbl in expected_subfield, f"FIZ-01-02 unknown row {lbl!r}")
        if given_area == expected_subfield[lbl]:
            true_rows.append(lbl)
    require(true_rows == ["I", "III"], f"FIZ-01-02 expected ['I', 'III'], got {true_rows}")
    ans_str = f"{true_rows[0]} ve {true_rows[1]}"
    res = assert_answer_matches(q, ans_str)
    assert_solution_grounded(q, ["Nükleer Fizik", "Katıhâl Fiziği", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "subfield_registry", res, q["answer"], False, True, True)


@mc_verifier("FIZ-01-03")
def verify_fiz_01_03(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    # F = 240 mN, dy = 2 mm, A = 40 cm^2, dv = 150 cm/s
    F = Fraction(240, 1000)       # N
    dy = Fraction(2, 1000)        # m
    A = Fraction(40, 10000)       # m^2
    dv = Fraction(150, 100)       # m/s
    eta = (F * dy) / (A * dv)
    require(eta == Fraction(2, 25), f"Unexpected eta={eta}")

    # Dimensions (M, L, T)
    d_F = (1, 1, -2)
    d_dy = (0, 1, 0)
    d_A = (0, 2, 0)
    d_dv = (0, 1, -1)
    d_eta = _dim_sub(_dim_add(d_F, d_dy), _dim_add(d_A, d_dv))
    require(d_eta == (1, -1, -1), f"Unexpected eta dim={d_eta}")

    dims_order = ("kg", "m", "s")
    target = (eta, d_eta)
    # Verify all 5 options parse to strictly distinct (value, dim) pairs
    seen = set()
    for k in ("A", "B", "C", "D", "E"):
        parsed = _parse_sci_si_option(q["options"][k], dims_order)
        require(parsed not in seen, f"FIZ-01-03 duplicate parsed option {parsed}")
        seen.add(parsed)
    res = assert_answer_matches(q, target, extractor=lambda s: _parse_sci_si_option(s, dims_order))
    assert_solution_grounded(q, ["0{,}24", r"4 \times 10^{-3}", "0{,}48", "0{,}08", r"8 \times 10^{-2}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "si_viscosity_dim", f"{float(eta)} {d_eta}", q["answer"], False, True, True)


@mc_verifier("FIZ-01-04")
def verify_fiz_01_04(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "FIZ-01-04 svg must be flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        for nid in ("st", "d1", "rej", "d2", "pvec", "psca", "d3", "ok", "cal"):
            require(nid in node_ids, f"FIZ-01-04 missing node {nid}")
        d3 = next(n for n in svg["nodes"] if n["id"] == "d3")
        require("%2" in d3["label"] and "<=" in d3["label"], f"FIZ-01-04 threshold drift: {d3['label']!r}")
        edges = {(e["from"], e.get("label")): e["to"] for e in svg["edges"]}
        require(edges.get(("d1", "Hayır")) == "rej", "d1 Hayır edge broken")
        require(edges.get(("d1", "Evet")) == "d2", "d1 Evet edge broken")
        require(edges.get(("d2", "Evet")) == "pvec", "d2 Evet edge broken")
        require(edges.get(("d2", "Hayır")) == "psca", "d2 Hayır edge broken")
        require(edges.get(("d3", "Evet")) == "ok", "d3 Evet edge broken")
        require(edges.get(("d3", "Hayır")) == "cal", "d3 Hayır edge broken")

    assert_svg_synced(q, check_svg)

    # Extract graph directly from svgSpec and simulate X, Y, Z
    svg = q["svgSpec"]
    nodes = {n["id"]: n for n in svg["nodes"]}
    adj: dict[tuple[str, str | None], str] = {(e["from"], e.get("label")): e["to"] for e in svg["edges"]}
    m_thr = re.search(r"%(\d+)", nodes["d3"]["label"])
    require(m_thr is not None, "FIZ-01-04 could not parse % threshold")
    threshold = Fraction(int(m_thr.group(1)), 100)

    def simulate(dim_ok: bool, need_dir: bool, ref_val: Fraction, meas_val: Fraction) -> str:
        cur = "st"
        for _ in range(10):
            if nodes[cur]["kind"] == "end":
                return nodes[cur]["label"]
            if cur == "d1":
                cur = adj[(cur, "Evet" if dim_ok else "Hayır")]
            elif cur == "d2":
                cur = adj[(cur, "Evet" if need_dir else "Hayır")]
            elif cur == "d3":
                rel_err = abs(meas_val - ref_val) / ref_val
                cur = adj[(cur, "Evet" if rel_err <= threshold else "Hayır")]
            else:
                cur = adj[(cur, None)]
        raise VerificationError("FIZ-01-04 flowchart did not terminate")

    # Independent dimension vectors (M, L, T)
    d_rho = (1, -3, 0)
    d_g = (0, 1, -2)
    d_h = (0, 1, 0)
    d_m = (1, 0, 0)
    d_a = (0, 1, -2)
    d_t = (0, 0, 1)

    dim_Pa = (1, -1, -2)
    dim_J = (1, 2, -2)
    dim_N = (1, 1, -2)

    out_X = simulate(_dim_add(_dim_add(d_rho, d_g), d_h) == dim_Pa, False, Fraction(250), Fraction(245))
    out_Y = simulate(_dim_add(_dim_add(d_m, d_a), d_t) == dim_J, False, Fraction(50), Fraction(50))
    out_Z = simulate(_dim_add(d_m, d_a) == dim_N, True, Fraction(40), Fraction(412, 10))
    expected = f"X: {out_X}, Y: {out_Y}, Z: {out_Z}"
    require(expected == "X: Onaylandı, Y: Modeli Reddet, Z: Kalibrasyon Düzelt", f"Got {expected}")
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["5/250", r"\%2", r"\%3", r"\text{M L T}^{-1}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_dim_sim", "X:OK,Y:REJ,Z:CAL", q["answer"], True, True, True)


@mc_verifier("FIZ-01-05")
def verify_fiz_01_05(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "FIZ-01-05 svg must be groupedBarChart")
        require(svg["categories"] == ["TÜBİTAK", "TENMAK", "ASELSAN", "ESA"], "Categories mismatch")
        require(len(svg["series"]) == 2, "Must have 2 series")
        require(svg["series"][0]["name"] == "Ön Test" and svg["series"][1]["name"] == "Kalibre", "Series names mismatch")
        require(svg["maxY"] == 10, "maxY drift")
        for ser in svg["series"]:
            require(len(ser["values"]) == 4, "Each series must have 4 values")
            require(all(0 < v <= svg["maxY"] for v in ser["values"]), "Bar out of range")

    assert_svg_synced(q, check_svg)

    cats = q["svgSpec"]["categories"]
    pre = [Fraction(str(v)) for v in q["svgSpec"]["series"][0]["values"]]
    post = [Fraction(str(v)) for v in q["svgSpec"]["series"][1]["values"]]

    abs_drops = {c: p - qv for c, p, qv in zip(cats, pre, post)}
    rel_drops = {c: (p - qv) / p for c, p, qv in zip(cats, pre, post)}

    max_abs_cat = max(abs_drops, key=lambda c: abs_drops[c])
    max_rel_cat = max(rel_drops, key=lambda c: rel_drops[c])
    avg_pre = sum(pre) / len(pre)
    avg_post = sum(post) / len(post)
    avg_rel_drop = (avg_pre - avg_post) / avg_pre

    s1 = max_abs_cat == "TENMAK"
    s2 = max_rel_cat == "TENMAK"
    s3 = avg_rel_drop == Fraction(75, 100)
    require((s1, s2, s3) == (True, False, True), f"Unexpected (s1,s2,s3)={(s1,s2,s3)}")
    require(max_rel_cat == "ESA" and rel_drops["ESA"] == Fraction(85, 100), "ESA should be 85%")

    ans = "I ve III"
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["5{,}6", r"\%85", r"\%70", "6{,}0", "1{,}5", r"\%75"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_chart_rel_abs", ans, q["answer"], True, True, True)


@mc_verifier("FIZ-01-06")
def verify_fiz_01_06(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "FIZ-01-06 svg must be lineChart")
        require(len(svg["categories"]) == 5, "Must have 5 reference points")
        require(len(svg["series"]) == 2, "Must have 2 sensor series")
        require(svg["minY"] == 0 and svg["maxY"] == 120, "Y bounds drift")

    assert_svg_synced(q, check_svg)

    svg = q["svgSpec"]
    xs = [Fraction(c) for c in svg["categories"]]
    yk = [Fraction(str(v)) for v in svg["series"][0]["values"]]
    yl = [Fraction(str(v)) for v in svg["series"][1]["values"]]

    # Fit exact lines from first two points and verify ALL 5 points are strictly collinear
    mk = (yk[1] - yk[0]) / (xs[1] - xs[0])
    bk = yk[0] - mk * xs[0]
    ml = (yl[1] - yl[0]) / (xs[1] - xs[0])
    bl = yl[0] - ml * xs[0]
    for x, a, b in zip(xs, yk, yl):
        require(mk * x + bk == a, f"Sensor K not collinear at x={x}")
        require(ml * x + bl == b, f"Sensor L not collinear at x={x}")

    require(mk == 1 and bk == 6, f"Sensor K model drifted: {mk}x+{bk}")
    require(ml == Fraction(4, 5) and bl == 0, f"Sensor L model drifted: {ml}x+{bl}")

    # Solve |(mk-1)*P + bk| / P == |(ml-1)*P + bl| / P over positive rational P
    # Here bk=6 > 0, (1-ml)=1/5 > 0, so 6/P = 1/5 => P = 30
    p_cross = bk / (1 - ml)
    err_k = abs((mk * p_cross + bk) - p_cross) / p_cross
    err_l = abs((ml * p_cross + bl) - p_cross) / p_cross
    require(err_k == err_l == Fraction(1, 5), f"Relative errors do not match at P={p_cross}")

    # Verify lines themselves do not intersect for P > 0
    line_inter = (bl - bk) / (mk - ml)
    require(line_inter < 0, f"Lines should not intersect for P>0, got {line_inter}")

    res = assert_answer_matches(q, p_cross)
    assert_solution_grounded(q, ["P_K = P + 6", "0{,}8P", "0{,}20", "30", "36", "24", r"\%20"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_rel_err_eq", f"P={p_cross} kPa", q["answer"], True, True, True)


@mc_verifier("FIZ-01-07")
def verify_fiz_01_07(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    # Exact grid + corner verification over [240..250] x [180..192]
    all_effs = [Fraction(p_out, p_in) * 100 for p_in in range(240, 251) for p_out in range(180, 193)]
    min_eff = min(all_effs)
    max_eff = max(all_effs)
    corners = [Fraction(po, pi) * 100 for pi in (240, 250) for po in (180, 192)]
    require(min_eff == min(corners) == Fraction(72, 1), f"Bad min_eff={min_eff}")
    require(max_eff == max(corners) == Fraction(80, 1), f"Bad max_eff={max_eff}")

    def parse_pct_pair(raw: str) -> tuple[Fraction, Fraction]:
        m = re.fullmatch(r"\(%(\d+(?:,\d+)?),\s*%(\d+(?:,\d+)?)\)", raw.strip())
        require(m is not None, f"Cannot parse pct pair: {raw!r}")
        return (_tr_decimal_to_frac(m.group(1)), _tr_decimal_to_frac(m.group(2)))

    res = assert_answer_matches(q, (min_eff, max_eff), extractor=parse_pct_pair)
    assert_solution_grounded(q, ["180/250", "192/240", r"\%72", r"\%80", r"\%75", r"\%76{,}8"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "interval_bound_exhaust", f"({min_eff}%, {max_eff}%)", q["answer"], False, True, True)


@mc_verifier("FIZ-01-08")
def verify_fiz_01_08(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    # Dual method: brute-force integer exponent search + analytic check
    d_P = (1, 2, -3)
    d_rho = (1, -3, 0)
    d_A = (0, 2, 0)
    d_v = (0, 1, -1)
    sols = []
    for a in range(-4, 5):
        for b in range(-4, 5):
            for c in range(-4, 5):
                dim = _dim_add(_dim_add(_dim_scale(d_rho, a), _dim_scale(d_A, b)), _dim_scale(d_v, c))
                if dim == d_P:
                    sols.append((a, b, c))
    require(sols == [(1, 1, 3)], f"Expected unique (1,1,3), got {sols}")
    a, b, c = sols[0]

    eta1, A1, v1 = Fraction(60, 100), Fraction(4), Fraction(2)
    eta2, A2, v2 = Fraction(80, 100), Fraction(2), Fraction(3)
    rho = Fraction(1000)
    P1 = eta1 * (rho ** a) * (A1 ** b) * (v1 ** c)
    P2 = eta2 * (rho ** a) * (A2 ** b) * (v2 ** c)
    ratio = P2 / P1
    require(ratio == Fraction(9, 4), f"Unexpected P2/P1={ratio}")

    res = assert_answer_matches(q, ratio)
    assert_solution_grounded(q, ["a = 1", "b = 1", "c = 3", "216/5", "96/5", r"\dfrac{9}{4}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dim_search_power_ratio", str(ratio), q["answer"], False, True, True)


@mc_verifier("FIZ-01-09")
def verify_fiz_01_09(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    x = Fraction(250, 100)
    dx_old = Fraction(5, 100)
    dx_new = dx_old / 5
    eps_x = dx_new / x
    require(eps_x == Fraction(4, 1000), f"eps_x={eps_x}")

    # a = 2 * x^1 * t^-2
    p_exp, q_exp = 1, -2
    eps_a_limit = Fraction(4, 100)
    eps_t_max = (eps_a_limit - abs(p_exp) * eps_x) / abs(q_exp)
    t = Fraction(200, 100)
    dt_max_s = eps_t_max * t
    dt_max_ms = dt_max_s * 1000
    require(dt_max_ms == Fraction(36, 1), f"dt_max_ms={dt_max_ms}")

    # Cross-check exact worst-case relative error stays near 4%
    a0 = 2 * x / (t ** 2)
    a_max = 2 * (x + dx_new) / ((t - dt_max_s) ** 2)
    exact_rel = float((a_max - a0) / a0)
    require(0.039 < exact_rel < 0.043, f"Exact bound sanity failed: {exact_rel}")

    res = assert_answer_matches(q, dt_max_ms)
    assert_solution_grounded(q, ["0{,}01", "0{,}004", r"\%3{,}6", "0{,}018", "0{,}036", "36"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "error_budget_solver", f"{dt_max_ms} ms", q["answer"], False, True, True)


@mc_verifier("FIZ-01-10")
def verify_fiz_01_10(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "coordinatePlot", "FIZ-01-10 svg must be coordinatePlot")
        require(len(svg["lines"]) == 2, "Must have 2 lines")
        require(len(svg["points"]) == 5, "Must have 5 points")

    assert_svg_synced(q, check_svg)

    svg = q["svgSpec"]
    exp_ln = next(ln for ln in svg["lines"] if ln.get("label") == "Deneysel")
    idl_ln = next(ln for ln in svg["lines"] if ln.get("label") == "İdeal")

    m_exp = Fraction(str(exp_ln["y2"] - exp_ln["y1"])) / Fraction(str(exp_ln["x2"] - exp_ln["x1"]))
    b_exp = Fraction(str(exp_ln["y1"])) - m_exp * Fraction(str(exp_ln["x1"]))
    m_idl = Fraction(str(idl_ln["y2"] - idl_ln["y1"])) / Fraction(str(idl_ln["x2"] - idl_ln["x1"]))
    b_idl = Fraction(str(idl_ln["y1"])) - m_idl * Fraction(str(idl_ln["x1"]))

    require(m_exp == Fraction(5, 2) and b_exp == 4, f"Exp line drifted: {m_exp}a+{b_exp}")
    require(m_idl == 2 and b_idl == 0, f"Ideal line drifted: {m_idl}a+{b_idl}")

    # Verify all plotted points match their respective lines
    for pt in svg["points"]:
        px, py = Fraction(str(pt["x"])), Fraction(str(pt["y"]))
        if pt.get("hollow"):
            require(m_idl * px + b_idl == py, f"Ideal point off line: {pt}")
        else:
            require(m_exp * px + b_exp == py, f"Exp point off line: {pt}")

    s1 = (b_exp == 4)
    slope_rel_err = abs(m_exp - m_idl) / m_idl
    require(slope_rel_err == Fraction(1, 4), f"slope_rel_err={slope_rel_err}")
    s2 = (slope_rel_err == Fraction(1, 5))  # False (trap: 20% vs 25%)
    f_exp_4 = m_exp * 4 + b_exp
    f_idl_4 = m_idl * 4 + b_idl
    f_rel_err_4 = abs(f_exp_4 - f_idl_4) / f_idl_4
    s3 = (f_rel_err_4 == Fraction(3, 4))
    require((s1, s2, s3) == (True, False, True), f"Unexpected {(s1, s2, s3)}")

    ans = "I ve III"
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["2{,}5", r"\%25", r"\%20", "14 - 8", r"\%75"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "coord_plot_dynamics", ans, q["answer"], True, True, True)


@mc_verifier("FIZ-01-11")
def verify_fiz_01_11(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    P = Fraction(1800)
    I_cur = Fraction(30)
    L = Fraction(40)
    A = Fraction(50, 1_000_000)  # 50 mm^2 -> m^2

    R = P / (I_cur ** 2)
    rho = R * A / L
    require(R == 2 and rho == Fraction(25, 10_000_000), f"Bad R={R}, rho={rho}")

    # 4D dimensions: (M, L, T, I)
    d_P = (1, 2, -3, 0)
    d_I = (0, 0, 0, 1)
    d_R = _dim_sub(d_P, _dim_scale(d_I, 2))
    d_rho = _dim_sub(_dim_add(d_R, (0, 2, 0, 0)), (0, 1, 0, 0))
    require(d_R == (1, 2, -3, -2) and d_rho == (1, 3, -3, -2), f"Bad dims: R={d_R}, rho={d_rho}")

    dims_order = ("kg", "m", "s", "A")
    seen = set()
    for k in ("A", "B", "C", "D", "E"):
        parsed = _parse_sci_si_option(q["options"][k], dims_order)
        require(parsed not in seen, f"FIZ-01-11 duplicate parsed option {parsed}")
        seen.add(parsed)

    res = assert_answer_matches(q, (rho, d_rho), extractor=lambda s: _parse_sci_si_option(s, dims_order))
    assert_solution_grounded(q, ["2{,}0", r"5 \times 10^{-5}", r"2{,}5 \times 10^{-6}", "m}^{3}", "s}^{-3}", "A}^{-2}"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grounding_4d_si", f"{float(rho):.1e} {d_rho}", q["answer"], False, True, True)


@mc_verifier("FIZ-01-12")
def verify_fiz_01_12(q: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(q)
    rows = q.get("table", {}).get("rows", [])
    require(len(rows) == 4, "FIZ-01-12 must have 4 team rows")
    ref = Fraction(50)
    stats: dict[str, dict[str, Any]] = {}
    for row in rows:
        team = row[0]
        vals = [_tr_decimal_to_frac(v) for v in row[1:]]
        require(len(vals) == 5, f"Team {team} must have 5 readings")
        mean = sum(vals) / len(vals)
        rng = max(vals) - min(vals)
        abs_err = abs(mean - ref)
        rel_err = abs_err / ref
        var = sum((float(v - mean)) ** 2 for v in vals) / (len(vals) - 1)
        stats[team] = {"mean": mean, "rng": rng, "abs_err": abs_err, "rel_err": rel_err, "sd": math.sqrt(var)}

    s1 = stats["L"]["rel_err"] == stats["N"]["rel_err"] == Fraction(24, 1000)
    # Increasing N reduces random SE by 1/sqrt(N), NOT systematic offset bias
    s2 = False
    s3 = (stats["N"]["rng"] / stats["L"]["rng"] == 90) and (stats["M"]["mean"] == ref) and (stats["M"]["sd"] > stats["K"]["sd"])
    require((s1, s2, s3) == (True, False, True), f"Unexpected stats={stats}")

    ans = "I ve III"
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, ["51{,}20", "48{,}80", "1{,}20", r"\%2{,}4", "1{,}80", "0{,}02", "90"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "accuracy_precision_tbl", ans, q["answer"], False, True, True)


@oe_verifier("FIZ-01-OE1")
def verify_fiz_01_oe1(oe: dict[str, Any]) -> VerificationRecord:
    _check_no_forbidden_scope(oe)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 svg must be groupedBarChart")
        require(len(svg["categories"]) == 4, "OE1 must have 4 ref speeds")
        require(len(svg["series"]) == 2, "OE1 must have 2 sensor series")
        require(svg["maxY"] == 10, "OE1 maxY drift")

    assert_svg_synced(oe, check_svg)

    svg = oe["svgSpec"]
    refs = [Fraction(re.search(r"(\d+)", c).group(1)) for c in svg["categories"]]
    vA = [Fraction(str(v)) for v in svg["series"][0]["values"]]
    vB = [Fraction(str(v)) for v in svg["series"][1]["values"]]

    for r, a, b in zip(refs, vA, vB):
        require(a == r + Fraction(1, 2), f"Sensor A drifted at ref={r}: {a}")
        require(b == r * Fraction(9, 10), f"Sensor B drifted at ref={r}: {b}")

    # Part (b) SI dimension vectors (M, L, T)
    d_Pd = _dim_add((1, -3, 0), _dim_scale((0, 1, -1), 2))
    d_Q = _dim_add((0, 2, 0), (0, 1, -1))
    d_P = _dim_add(d_Q, d_Pd)
    require(d_Pd == (1, -1, -2) and d_Q == (0, 3, -1) and d_P == (1, 2, -3), "Bad OE1 dimensions")

    # Part (c) errors at v=2 and v=8
    err_A2 = abs(vA[0] - refs[0]) / refs[0] * 100
    err_A8 = abs(vA[3] - refs[3]) / refs[3] * 100
    err_B2 = abs(vB[0] - refs[0]) / refs[0] * 100
    err_B8 = abs(vB[3] - refs[3]) / refs[3] * 100
    require((err_A2, err_A8, err_B2, err_B8) == (25, Fraction(25, 4), 10, 10), "Bad OE1 speed rel errors")

    # Part (d) dynamic pressure at v=6, rho=1000
    rho = Fraction(1000)
    Pd_true = Fraction(1, 2) * rho * (refs[2] ** 2)
    Pd_A = Fraction(1, 2) * rho * (vA[2] ** 2)
    Pd_B = Fraction(1, 2) * rho * (vB[2] ** 2)
    diff_A = abs(Pd_A - Pd_true)
    diff_B = abs(Pd_B - Pd_true)
    rel_Pd_A = diff_A / Pd_true * 100
    rel_Pd_B = diff_B / Pd_true * 100
    require(Pd_true == 18000 and Pd_A == 21125 and Pd_B == 14580, "Bad OE1 Pd values")
    require(diff_A == 3125 and diff_B == 3420, "Bad OE1 Pd diffs")
    require(rel_Pd_A == Fraction(2500, 144) and rel_Pd_B == 19, "Bad OE1 Pd rel errors")
    require(rel_Pd_A < rel_Pd_B, "Sensor A must be more accurate at v=6")

    assert_open_ended_valid(
        oe,
        [
            "Mekanik",
            "Termodinamik",
            "Nükleer Fizik",
            "TENMAK",
            "TÜBİTAK",
            "25",
            "6{,}25",
            "10",
            "18000",
            "21125",
            "3125",
            "17{,}36",
            "14580",
            "3420",
            "19",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "oe_fluid_calib_synth", "Pd:18k/21.1k/14.6k", "12p", True, True, True)
