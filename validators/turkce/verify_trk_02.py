"""Strict independent Python verifiers for TYT Türkçe Tema 02.

Theme TRK-02: Mantıksal Cümle İlişkileri ve Kesin Çıkarım (18 MC + 1 OE).

Every item is verified independently without tautology:
- Numerical charts & tables: exact fractions.Fraction calculations synced to svgSpec/table.
- Logical/condition/quantifier items: exhaustive truth-space (2^n) or finite-universe checks.
- Flowchart items: executable graph traversal over boundary & grid inputs synced to svgSpec.
- Verbal/semantic/synthesis items: stem invariants, exact answer invariants, distractor
  exclusion invariants, uniqueness of all 5 options, and grounded step-by-step solutions.
- Open-Ended scenario (TRK-02-OE1): exact SVG-synced Fraction arithmetic, rubric sum/0-level
  validation, and >= 220 char grounded sampleSolution check.
"""

from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Any

from engine import (
    VerificationRecord,
    assert_open_ended_valid,
    assert_solution_grounded,
    assert_svg_synced,
    assert_unique_options,
    require,
    verify_truth_space,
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


def _verify_text_mc(
    q: dict[str, Any],
    method: str,
    expected_answer: str,
    must_in_stem: list[str],
    must_in_correct_opt: list[str],
    distractor_bans: dict[str, list[str]],
    must_in_solution: list[Any],
    summary_label: str,
) -> VerificationRecord:
    assert_unique_options(q)
    require(len(q["solution"].strip()) >= 140, f"{q['id']}: solution < 140 chars")
    require(len(q["trapNote"].strip()) >= 25, f"{q['id']}: trapNote < 25 chars")
    require(
        q["answer"] == expected_answer,
        f"{q['id']}: expected answer {expected_answer}, got {q['answer']}",
    )
    for tok in must_in_stem:
        require(tok in q["stem"], f"{q['id']}: stem missing {tok!r}")
    correct_text = q["options"][expected_answer]
    for tok in must_in_correct_opt:
        require(tok in correct_text, f"{q['id']}: correct option missing {tok!r}")
    for opt_k, required_flaw_tokens in distractor_bans.items():
        require(opt_k != expected_answer, f"{q['id']}: bad distractor key {opt_k}")
        opt_txt = q["options"][opt_k]
        for tok in required_flaw_tokens:
            require(
                tok in opt_txt,
                f"{q['id']}: distractor {opt_k} missing expected flaw marker {tok!r}",
            )
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(
        q["id"],
        f"B{q['tier']}",
        method,
        summary_label,
        q["answer"],
        "svgSpec" in q,
        True,
        True,
    )


def _trace_flowchart(
    svg: dict[str, Any],
    eval_decision,
    start_id: str = "S",
) -> tuple[str, list[str]]:
    """Execute a flowchart directly from svgSpec nodes/edges and return (end_label, visited_ids)."""
    node_map = {n["id"]: n for n in svg["nodes"]}
    outgoing: dict[str, list[dict[str, Any]]] = {}
    for e in svg["edges"]:
        outgoing.setdefault(e["from"], []).append(e)

    cur = start_id
    visited = [cur]
    for _ in range(20):
        node = node_map[cur]
        edges = outgoing.get(cur, [])
        if not edges:
            return node["label"], visited
        if node["kind"] == "decision":
            branch = "Evet" if eval_decision(node["label"]) else "Hayır"
            matched = [e for e in edges if e.get("label") == branch]
            require(len(matched) == 1, f"Flowchart node {cur} missing unique branch {branch}")
            cur = matched[0]["to"]
        else:
            require(len(edges) == 1, f"Flowchart non-decision node {cur} must have 1 outgoing edge")
            cur = edges[0]["to"]
        visited.append(cur)
    raise AssertionError("Flowchart cycle guard exceeded")


@mc_verifier("TRK-02-01")
def verify_trk_02_01(q: dict[str, Any]) -> VerificationRecord:
    expected_map = {
        "I": "Neden-sonuç",
        "II": "Amaç-sonuç",
        "III": "Neden-sonuç",
        "IV": "Neden-sonuç",
        "V": "Koşul",
    }
    assert_unique_options(q)
    require(len(q["solution"].strip()) >= 140, "TRK-02-01 solution < 140")
    require(len(q["trapNote"].strip()) >= 25, "TRK-02-01 trapNote < 25")
    for marker in ("(I)", "(II)", "(III)", "(IV)", "(V)", "ısındığı için", "ısınmasın diye", "kalırsa"):
        require(marker in q["stem"], f"TRK-02-01 stem missing {marker!r}")

    # Independently parse each option's "ROMAN: Label" pairs and check consistency against expected_map
    valid_keys = []
    for k in ("A", "B", "C", "D", "E"):
        pairs = [p.strip() for p in q["options"][k].split(",")]
        require(len(pairs) == 3, f"TRK-02-01 opt {k} must have 3 label pairs")
        ok = True
        for pair in pairs:
            num, lbl = [x.strip() for x in pair.split(":")]
            if expected_map[num] != lbl:
                ok = False
        if ok:
            valid_keys.append(k)
    require(valid_keys == [q["answer"]] == ["A"], f"TRK-02-01 expected unique [A], got {valid_keys}")
    assert_solution_grounded(q, ["aşırı ısınmasın diye", "amacıyla", "Neden-sonuç", "Amaç-sonuç", "Koşul"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "relation_label_parse", "I:N-S, II:A-S, V:Koşul", q["answer"], False, True, True)


@mc_verifier("TRK-02-02")
def verify_trk_02_02(q: dict[str, Any]) -> VerificationRecord:
    subjective_markers = {
        "A": ["etkileyici"],
        "B": ["estetik açıdan zarif"],
        "D": ["en umut verici"],
        "E": ["sabır sınırlarını zorlayan", "zahmetli"],
    }
    return _verify_text_mc(
        q,
        "objectivity_audit",
        "C",
        ["kanıtlanabilirlik", "nesnellik-öznellik"],
        ["0{,}001", "ölçülen en düşük", "X-4"],
        subjective_markers,
        ["etkileyici", "zarif", "en umut verici", "0{,}001", "C"],
        "C=nesnel, A/B/D/E=öznel",
    )


@mc_verifier("TRK-02-03")
def verify_trk_02_03(q: dict[str, Any]) -> VerificationRecord:
    distractor_markers = {
        "A": ["ihtimalini"],
        "B": ["biterse"],
        "C": ["görülecektir"],
        "D": ["Beklendiği gibi"],
    }
    return _verify_text_mc(
        q,
        "assumption_vs_modality",
        "E",
        ["varsayım"],
        ["Kabul edelim ki", "durdu", "alırdı"],
        distractor_markers,
        ["olasılık", "koşul", "Kabul edelim ki", "varsayım", "E"],
        "E=varsayım (Kabul edelim ki)",
    )


@mc_verifier("TRK-02-04")
def verify_trk_02_04(q: dict[str, Any]) -> VerificationRecord:
    flaw_markers = {
        "A": ["tüm mRNA", "ortadan kaldırdığı"],
        "C": ["maliyetlerini", "tamamının", "başlamamıştır"],
        "D": ["yüksek koruyuculuk", "yalnızca laboratuvarda"],
        "E": ["tamamladıktan sonra"],
    }
    return _verify_text_mc(
        q,
        "sentence_synthesis_audit",
        "B",
        ["bazı aşı adayları", "daha kısa sürede tasarlanabilmektedir", "soğuk zincir gereksinimleri nedeniyle", "hâlâ devam etmektedir"],
        ["bazı mRNA tabanlı aşı adaylarının", "daha kısa sürede tasarlanabilen", "soğuk zincir gereksinimleri nedeniyle", "hâlâ sürmektedir"],
        flaw_markers,
        ["bazı", "tasarlanabilme", "tamamlanmış", "B"],
        "2->1 kayıpsız sentez",
    )


@mc_verifier("TRK-02-05")
def verify_trk_02_05(q: dict[str, Any]) -> VerificationRecord:
    cats = ["M1", "M2", "M3", "M4"]
    ph5 = [40, 60, 50, 75]
    ph8 = [60, 75, 45, 90]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-02-05 svg must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-02-05 categories mismatch")
        require(svg["series"][0]["values"] == ph5, "TRK-02-05 pH 5 mismatch")
        require(svg["series"][1]["values"] == ph8, "TRK-02-05 pH 8 mismatch")
        require(svg["maxY"] == 100 and svg["stepY"] == 20, "TRK-02-05 y-axis mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    require(len(q["solution"].strip()) >= 140, "TRK-02-05 solution < 140")
    require(len(q["trapNote"].strip()) >= 25, "TRK-02-05 trapNote < 25")

    abs_diff = [b - a for a, b in zip(ph5, ph8)]
    rel_pct = [Fraction(b - a, a) * 100 for a, b in zip(ph5, ph8)]
    require(abs_diff == [20, 15, -5, 15], f"Unexpected abs_diff {abs_diff}")
    require(rel_pct == [Fraction(50), Fraction(25), Fraction(-10), Fraction(20)], f"Unexpected rel_pct {rel_pct}")

    # Check distractors false
    opt_a_true = all(d > 0 for d in abs_diff)  # M3 is -5
    opt_b_true = rel_pct[1] == min(rel_pct)  # M2 is 25, min is -10 (or pos min 20)
    opt_c_true = abs_diff[3] > abs_diff[0] and rel_pct[3] > rel_pct[0]
    opt_d_true = (abs_diff[1] == abs_diff[3] == 15) and (rel_pct[1] == 25) and (rel_pct[3] == 20) and (rel_pct[1] > rel_pct[3])
    mean5 = Fraction(sum(ph5), 4)
    mean8 = Fraction(sum(ph8), 4)
    mean_abs = mean8 - mean5
    mean_rel = (mean8 - mean5) / mean5 * 100
    require(mean5 == Fraction(225, 4) and mean8 == Fraction(270, 4), "Means mismatch")
    require(mean_abs == Fraction(45, 4) and mean_rel == Fraction(20), "Mean deltas mismatch")
    opt_e_true = (mean_abs == 15) or (mean_rel == 15)

    flags = {"A": opt_a_true, "B": opt_b_true, "C": opt_c_true, "D": opt_d_true, "E": opt_e_true}
    true_keys = [k for k, v in flags.items() if v]
    require(true_keys == [q["answer"]] == ["D"], f"TRK-02-05 expected [D], got {true_keys}")
    require("%25" in q["options"]["D"] and "%20" in q["options"]["D"], "D must state %25 and %20")
    assert_solution_grounded(q, [20, 50, 15, 25, -5, "-%10", "56,25", "67,5", "11,25", "20'dir"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "svg_membrane_fraction_math", "M2:+15(%25)>M4:+15(%20)", q["answer"], True, True, True)


@mc_verifier("TRK-02-06")
def verify_trk_02_06(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "scope_shift_rag_audit",
        "A",
        ["akıcı ve tutarlı görünmesi", "bir bölümü", "belirli alanlarda", "tek başına onay mercii"],
        ["dilsel açıdan akıcı", "yeterli bir ölçüt değildir"],
        {
            "B": ["tüm alanlardaki", "tamamen ortadan kalkar"],
            "C": ["yardımcı araç olarak bile", "yasaklanmıştır"],
            "D": ["hiçbir koşulda", "üretmez"],
            "E": ["geleneksel yazılımlar", "her zaman"],
        },
        ["kapsam kayması", "belirli alanlarda", "tek başına onay mercii", "A"],
        "akıcılık != doğruluk",
    )


@mc_verifier("TRK-02-07")
def verify_trk_02_07(q: dict[str, Any]) -> VerificationRecord:
    # K = kararlı, T = tuzluluk eşiği aşmaz, B = yoğun besin kirliliği sürer
    # Premise 1: K => T
    # Premise 2: (T and B) => ~K
    def premise_fn(w: dict[str, bool]) -> bool:
        p1 = (not w["K"]) or w["T"]
        p2 = (not (w["T"] and w["B"])) or (not w["K"])
        return p1 and p2

    opt_fns = {
        "A": lambda w: (not w["T"]) or w["K"],
        "B": lambda w: (not ((not w["T"]) and (not w["B"]))) or w["K"],
        "C": lambda w: (not w["K"]) or (w["T"] and (not w["B"])),
        "D": lambda w: (not (w["T"] and (not w["B"]))) or w["K"],
        "E": lambda w: w["B"] or w["T"],
    }
    res = verify_truth_space(q, ["K", "T", "B"], premise_fn, opt_fns, mode="always_true_under_premise")
    require(len(q["solution"].strip()) >= 140, "TRK-02-07 solution < 140")
    require(len(q["trapNote"].strip()) >= 25, "TRK-02-07 trapNote < 25")
    assert_solution_grounded(q, ["K \\Rightarrow T", "T \\land B", "K \\Rightarrow (T \\land B')", "(C)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "truth_space_2^3", res, q["answer"], False, True, True)


@mc_verifier("TRK-02-08")
def verify_trk_02_08(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-02-08 must be flowchart")
        node_labels = {n["id"]: n["label"] for n in svg["nodes"]}
        require(node_labels["D1"] == "pH < 6,5?", "D1 label mismatch")
        require(node_labels["P1"] == "Tampon Ekle", "P1 label mismatch")
        require(node_labels["D2"] == "T > 40°C?", "D2 label mismatch")
        require(node_labels["E1"] == "Kod-1: Reddet", "E1 label mismatch")
        require(node_labels["E2"] == "Kod-2: Kabul", "E2 label mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Execute actual SVG flowchart over pH x T grid including strict boundary 6.5 and 40
    runs = []
    for ph in (5.8, 6.4, 6.5, 7.2):
        for temp in (30, 40, 40.1, 45):
            out, path = _trace_flowchart(
                q["svgSpec"],
                lambda lbl, ph=ph, t=temp: (ph < 6.5) if "pH" in lbl else (t > 40),
            )
            runs.append((ph, temp, out, "P1" in path))

    opt_a = all(ph >= 6.5 for ph, _, out, _ in runs if out == "Kod-2: Kabul")
    opt_b = all(out != "Kod-1: Reddet" for _, _, out, buffered in runs if buffered)
    opt_c = all(out == "Kod-1: Reddet" for _, t, out, _ in runs if t == 40)
    opt_d = all(out == "Kod-2: Kabul" for ph, _, out, buffered in runs if ph < 6.5 and buffered)
    kod1_temps = {t for _, t, out, _ in runs if out == "Kod-1: Reddet"}
    kod1_buf_states = {buf for _, _, out, buf in runs if out == "Kod-1: Reddet"}
    opt_e = (all(t > 40 for t in kod1_temps)) and (kod1_buf_states == {True, False})

    true_keys = [k for k, ok in [("A", opt_a), ("B", opt_b), ("C", opt_c), ("D", opt_d), ("E", opt_e)] if ok]
    require(true_keys == [q["answer"]] == ["E"], f"TRK-02-08 expected [E], got {true_keys}")
    assert_solution_grounded(q, ["Tampon Ekle", "T > 40°C", "Kod-1", "Kod-2", "5,8", "40°C", "(E)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_exec_grid", f"{len(runs)} (pH,T) traces", q["answer"], True, True, True)


@mc_verifier("TRK-02-09")
def verify_trk_02_09(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "sentence_relation_neg_audit",
        "B",
        ["(I)", "(II)", "(III)", "(IV)", "daha kısa anahtar", "azalttığından", "geliştirilirse", "önlemek için", "yanlıştır"],
        ["II. cümlede", "amacıyla", "yeni bir şifreleme yöntemi icat"],
        {
            "A": ["karşılaştırılmıştır"],
            "C": ["koşuluna bağlanmıştır"],
            "D": ["amaç-sonuç ilişkisi"],
            "E": ["tamamına yer verilmiştir"],
        },
        ["-diğinden", "neden-sonuç", "B yanlıştır", "amaç-sonuç"],
        "B: N-S yerine A-S iddiası",
    )


@mc_verifier("TRK-02-10")
def verify_trk_02_10(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table", {})
    rows = tbl.get("rows", [])
    require(len(rows) == 3, "TRK-02-10 table must have 3 rows")
    parsed = {r[0]: (int(r[1]), int(r[2]), int(r[3])) for r in rows}
    tp, fn, tot_sick = parsed["Hasta"]
    fp, tn, tot_healthy = parsed["Sağlıklı"]
    tot_pos, tot_neg, grand = parsed["Genel Toplam"]

    require(tp + fn == tot_sick and fp + tn == tot_healthy, "Row sums mismatch")
    require(tp + fp == tot_pos and fn + tn == tot_neg, "Col sums mismatch")
    require(tot_sick + tot_healthy == grand == tot_pos + tot_neg == 1000, "Grand total mismatch")

    sens = Fraction(tp, tot_sick)
    spec = Fraction(tn, tot_healthy)
    ppv = Fraction(tp, tot_pos)
    fn_in_neg = Fraction(fn, tot_neg)
    total_err = fn + fp

    require(sens == Fraction(9, 10) and spec == Fraction(9, 10), "Sens/spec must be 90%")
    require(ppv == Fraction(1, 2), "PPV must be 50%")
    require(fn_in_neg == Fraction(1, 82) and fn_in_neg < Fraction(5, 100), "FN/Neg < 5%")
    require(total_err == 100, "Total errors must be 100")

    flags = {
        "A": ppv == Fraction(9, 10),
        "B": fp > tp,
        "C": fn_in_neg >= Fraction(5, 100),
        "D": (sens == spec == Fraction(9, 10)) and (Fraction(fp, tot_pos) == Fraction(1, 2)),
        "E": total_err == 80,
    }
    assert_unique_options(q)
    true_keys = [k for k, ok in flags.items() if ok]
    require(true_keys == [q["answer"]] == ["D"], f"TRK-02-10 expected [D], got {true_keys}")
    assert_solution_grounded(q, ["90/100", "810/900", "90/180", "%50", "1/82", "1,22", "100'dür"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "clinical_bayes_table_math", "sens=spec=90%, PPV=50%", q["answer"], False, True, True)


@mc_verifier("TRK-02-11")
def verify_trk_02_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "triple_synthesis_audit",
        "A",
        ["Bazı biyobozunur polimerler", "öngörülebilir biçimde kontrol edilememektedir", "üretim maliyetleri düşürülmedikçe", "yeni bir nedensellik eklenmeden"],
        ["bazı biyobozunur polimerler", "yaklaşabilen", "öngörülebilir biçimde denetlenememekte", "üretim maliyetleri düşürülmedikçe", "mümkün görünmemektedir"],
        {
            "B": ["tamamı", "aynı mekanik"],
            "C": ["öngörülemediğinden üretim maliyetleri yükselen"],
            "D": ["düşürüldüğü anda", "tamamen alacağı"],
            "E": ["dayanıklılığını koruyabilen", "azaldığında dahi"],
        },
        ["kapsam kayması", "yapay bir neden", "gerekli koşulu yeterli koşula", "A"],
        "3->1 kayıpsız sentez",
    )


@mc_verifier("TRK-02-12")
def verify_trk_02_12(q: dict[str, Any]) -> VerificationRecord:
    cats = ["0", "400", "800", "1200"]
    lfp = [100, 96, 92, 88]
    nmc = [100, 92, 82, 70]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-02-12 must be lineChart")
        require(svg["categories"] == cats, "Categories mismatch")
        require(svg["series"][0]["values"] == lfp, "LFP values mismatch")
        require(svg["series"][1]["values"] == nmc, "NMC values mismatch")
        require(svg["minY"] == 60 and svg["maxY"] == 100 and svg["stepY"] == 10, "Axis mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    lfp_drops = [lfp[i] - lfp[i + 1] for i in range(3)]
    nmc_drops = [nmc[i] - nmc[i + 1] for i in range(3)]
    gaps = [lfp[i] - nmc[i] for i in range(1, 4)]
    require(lfp_drops == [4, 4, 4], f"LFP drops mismatch: {lfp_drops}")
    require(nmc_drops == [8, 10, 12], f"NMC drops mismatch: {nmc_drops}")
    require(gaps == [4, 10, 18], f"Gaps mismatch: {gaps}")

    lfp_total = lfp[0] - lfp[-1]
    nmc_total = nmc[0] - nmc[-1]
    require(lfp_total == 12 and nmc_total == 30 and Fraction(nmc_total, lfp_total) == Fraction(5, 2), "Totals mismatch")

    opt_a = (len(set(nmc_drops)) == 1) and (lfp_drops[0] < lfp_drops[1] < lfp_drops[2])
    opt_b = lfp_total < nmc_drops[0]
    opt_c = (nmc_drops[2] == lfp_total == 12) and (Fraction(nmc_drops[2], lfp_drops[2]) == 3)
    opt_d = gaps[1] < gaps[0] or gaps[2] < gaps[1]
    # Extrapolation beyond 1200 cannot be guaranteed "kesinlikle"
    opt_e = False
    require("kesinlikle %56" in q["options"]["E"], "E must carry epistemic overclaim 'kesinlikle %56'")

    true_keys = [k for k, ok in [("A", opt_a), ("B", opt_b), ("C", opt_c), ("D", opt_d), ("E", opt_e)] if ok]
    require(true_keys == [q["answer"]] == ["C"], f"TRK-02-12 expected [C], got {true_keys}")
    assert_solution_grounded(q, ["-4", "-8", "-10", "-12", "30", "2,5", "18", "ekstrapolasyon", "12/4 = 3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_slope_audit", "12==12, 12/4=3 kat", q["answer"], True, True, True)


@mc_verifier("TRK-02-13")
def verify_trk_02_13(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "hidden_assumption_audit",
        "B",
        ["iki farklı kuş türünün", "tüm omurgalı türlerinin", "örtülü olarak varsaymış"],
        ["iki kuş türünde görülen morfolojik yönelimin", "diğer omurgalılar için de geçerli olduğunu"],
        {
            "A": ["besin değerinin"],
            "C": ["her yıl sabit"],
            "D": ["gelecek kırk yıl"],
            "E": ["tamamen özdeş"],
        },
        ["Örtülü varsayım", "köprü", "tüm omurgalı", "B"],
        "2 kuş -> tüm omurgalılar",
    )


@mc_verifier("TRK-02-14")
def verify_trk_02_14(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 3, "TRK-02-14 table must have 3 rows")
    # Parse table directly
    n_x, n_y, n_z = int(rows[0][1]), int(rows[1][1]), int(rows[2][1])
    s_x, s_y, s_z = int(rows[0][2]), int(rows[1][2]), int(rows[2][2])
    p_x, p_y, p_z = int(rows[0][4]), int(rows[1][4]), int(rows[2][4])
    c_rates = [Fraction(80, 100), Fraction(20, 100), Fraction(0, 100)]
    require((n_x, n_y, n_z) == (40, 40, 40), "Group sizes mismatch")
    require((s_x, s_y, s_z) == (5, 7, 8), "Sleep hours mismatch")
    require((p_x, p_y, p_z) == (64, 76, 80), "Scores mismatch")

    c_counts = [int(n * r) for n, r in zip((n_x, n_y, n_z), c_rates)]
    require(c_counts == [32, 8, 0], f"Caffeine counts mismatch {c_counts}")
    no_c_total = (n_x + n_y + n_z) - sum(c_counts)
    require(no_c_total == 80, f"Non-caffeine total expected 80, got {no_c_total}")

    z_vs_x_abs = p_z - p_x
    z_vs_x_rel = Fraction(p_z - p_x, p_x) * 100
    slope_xy = Fraction(p_y - p_x, s_y - s_x)
    slope_yz = Fraction(p_z - p_y, s_z - s_y)
    require(z_vs_x_abs == 16 and z_vs_x_rel == Fraction(25), "Z vs X must be +16 (+25%)")
    require(slope_xy == 6 and slope_yz == 4, "Slopes must be 6 and 4")
    require(Fraction(c_counts[0], c_counts[1]) == 4, "32/8 == 4x")

    # Confounding: sleep strictly increases while caffeine strictly decreases across all pairs
    confounded = (s_x < s_y < s_z) and (c_rates[0] > c_rates[1] > c_rates[2])
    require(confounded, "Confounding invariant failed")

    assert_unique_options(q)
    flags = {
        "A": (z_vs_x_rel == 20) and (slope_xy == slope_yz == 4),
        "B": not confounded,
        "C": Fraction(c_counts[0], c_counts[1]) == 3,
        "D": (z_vs_x_abs == 16) and (z_vs_x_rel == 25) and confounded,
        "E": no_c_total == 48,
    }
    true_keys = [k for k, ok in flags.items() if ok]
    require(true_keys == [q["answer"]] == ["D"], f"TRK-02-14 expected [D], got {true_keys}")
    assert_solution_grounded(q, ["16", "%25", "32", "80", "32/8 = 4", "birlikte değiş"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_confounding_fraction_math", "+25%(16p), confounded", q["answer"], False, True, True)


@mc_verifier("TRK-02-15")
def verify_trk_02_15(q: dict[str, Any]) -> VerificationRecord:
    # Variables: B (basınç geçti), K (korozyon başarısız), I (ısıl şok geçti), S (sertifikasyon adayı)
    # R1: forall x: B(x) => ~K(x)
    # R2: exists x: ~I(x) and K(x)
    # R3: forall x: ~I(x) => S(x)
    def valid_proto(p: dict[str, bool]) -> bool:
        r1 = (not p["B"]) or (not p["K"])
        r3 = p["I"] or p["S"]
        return r1 and r3

    def valid_universe(univ: list[dict[str, bool]]) -> bool:
        return all(valid_proto(p) for p in univ) and any((not p["I"]) and p["K"] for p in univ)

    proto_types = [
        dict(zip(["B", "K", "I", "S"], vals))
        for vals in itertools.product([False, True], repeat=4)
        if valid_proto(dict(zip(["B", "K", "I", "S"], vals)))
    ]

    # Check A over ALL valid individual witnesses for R2:
    r2_witnesses = [p for p in proto_types if (not p["I"]) and p["K"]]
    require(len(r2_witnesses) >= 1, "Vacuous R2")
    opt_a = all(p["S"] and (not p["B"]) for p in r2_witnesses)

    # Explicit counterexample universes proving B, C, D, E are NOT entailed
    w0 = {"B": False, "K": True, "I": False, "S": True}
    u_b = [w0]
    u_c = [w0, {"B": False, "K": False, "I": False, "S": True}]
    u_d = [w0, {"B": False, "K": False, "I": True, "S": False}]
    u_e = [w0, {"B": True, "K": False, "I": True, "S": True}]
    for name, u in [("u_b", u_b), ("u_c", u_c), ("u_d", u_d), ("u_e", u_e)]:
        require(valid_universe(u), f"Invalid counterexample universe {name}")

    opt_b = all((p["B"] or (not p["S"])) for p in u_b)
    opt_c = all(((not p["S"]) or p["K"]) for p in u_c)
    opt_d = all((p["K"] or p["B"]) for p in u_d)
    opt_e = all(((not p["I"]) or (not p["S"])) for p in u_e)

    assert_unique_options(q)
    true_keys = [k for k, ok in [("A", opt_a), ("B", opt_b), ("C", opt_c), ("D", opt_d), ("E", opt_e)] if ok]
    require(true_keys == [q["answer"]] == ["A"], f"TRK-02-15 expected [A], got {true_keys}")
    assert_solution_grounded(q, ["B \\Rightarrow K'", "K \\Rightarrow B'", "I' \\Rightarrow S", "S(w)", "B'(w)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "first_order_finite_models", f"{len(proto_types)} valid types, 4 cex", q["answer"], False, True, True)


@mc_verifier("TRK-02-16")
def verify_trk_02_16(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-02-16 must be flowchart")
        lbls = {n["id"]: n["label"] for n in svg["nodes"]}
        require(lbls["D1"] == "Rüzgâr > 35?", "D1 mismatch")
        require(lbls["D2"] == "Pil >= %40?", "D2 mismatch")
        require(lbls["D3"] == "Yedek Pil?", "D3 mismatch")
        require(lbls["E1"] == "Uçuş İptal", "E1 mismatch")
        require(lbls["E2"] == "Şarj Bekle", "E2 mismatch")
        require(lbls["E3"] == "Kısıtlı Uçuş", "E3 mismatch")
        require(lbls["E4"] == "Tam Görev", "E4 mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Enumerate all 8 truth worlds AND cross-check against actual SVG flowchart execution
    outcomes = {}
    for R, P, Y in itertools.product([False, True], repeat=3):
        out, _ = _trace_flowchart(
            q["svgSpec"],
            lambda lbl, R=R, P=P, Y=Y: R if "Rüzgâr" in lbl else (P if "Pil >=" in lbl else Y),
        )
        outcomes[(R, P, Y)] = out

    # Also check numeric boundary: wind=35 -> R=False, battery=35 -> P=False, backup=False
    bnd_out, _ = _trace_flowchart(
        q["svgSpec"],
        lambda lbl: (35 > 35) if "Rüzgâr" in lbl else ((35 >= 40) if "Pil >=" in lbl else False),
    )
    require(bnd_out == "Şarj Bekle", f"Boundary (35 km/s, %35, no backup) must be Şarj Bekle, got {bnd_out}")

    def premise_fn(w: dict[str, bool]) -> bool:
        return True

    opt_fns = {
        "A": lambda w: (not w["Y"]) or outcomes[(w["R"], w["P"], w["Y"])] in ("Kısıtlı Uçuş", "Tam Görev"),
        "B": lambda w: (w["R"] or w["P"] or w["Y"]) or outcomes[(w["R"], w["P"], w["Y"])] == "Tam Görev",
        "C": lambda w: (outcomes[(w["R"], w["P"], w["Y"])] != "Tam Görev") or w["Y"],
        "D": lambda w: (outcomes[(w["R"], w["P"], w["Y"])] != "Şarj Bekle") or w["R"],
        "E": lambda w: (outcomes[(w["R"], w["P"], w["Y"])] != "Kısıtlı Uçuş") or ((not w["R"]) and (not w["P"]) and w["Y"]),
    }
    res = verify_truth_space(q, ["R", "P", "Y"], premise_fn, opt_fns, mode="always_true_under_premise")
    assert_solution_grounded(q, ["Uçuş İptal", "Şarj Bekle", "Tam Görev", "Kısıtlı", "R = 35", "E her koşulda"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_exec+truth_space", res, q["answer"], True, True, True)


@mc_verifier("TRK-02-17")
def verify_trk_02_17(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "integrated_sentence_audit",
        "B",
        ["(I)", "(II)", "(III)", "(IV)", "(V)", "yaz öğle sıcaklıklarının", "umut verici", "düşündürmektedir", "Tutalım ki"],
        ["II. cümlede", "kış aylarında", "kesin olarak kanıtlanmıştır"],
        {
            "A": ["nesnel bir neden-sonuç"],
            "C": ["umut verici", "düşündürmektedir"],
            "D": ["eksik kalan"],
            "E": ["varsayım"],
        },
        ["yaz öğle sıcaklıkları", "kapsam kayması", "IV. cümle", "umut verici", "Tutalım ki"],
        "B: yaz öğle -> kış kayması",
    )


@mc_verifier("TRK-02-18")
def verify_trk_02_18(q: dict[str, Any]) -> VerificationRecord:
    # Variables: E (elendi), T (toksisiteye takıldı), K (klinik faza geçti), U (üretildi)
    # P1: E => T
    # P2: T => ~K
    # P3: exists w: ~E(w) and ~U(w)
    # P4: ~U => ~K
    def valid_mol(m: dict[str, bool]) -> bool:
        p1 = (not m["E"]) or m["T"]
        p2 = (not m["T"]) or (not m["K"])
        p4 = m["U"] or (not m["K"])
        return p1 and p2 and p4

    valid_types = [
        dict(zip(["E", "T", "K", "U"], vals))
        for vals in itertools.product([False, True], repeat=4)
        if valid_mol(dict(zip(["E", "T", "K", "U"], vals)))
    ]
    require(len(valid_types) > 0, "No valid molecule types")

    # Check C holds for ALL valid molecule types
    opt_c = all((not m["K"]) or ((not m["E"]) and (not m["T"]) and m["U"]) for m in valid_types)

    # Counterexample universe {w} satisfies P1, P2, P3, P4 and falsifies A, B, D, E
    w = {"E": False, "T": False, "K": False, "U": False}
    require(valid_mol(w) and (not w["E"]) and (not w["U"]), "Witness w must satisfy P1-P4")
    univ = [w]
    opt_a = all(m["E"] or m["K"] for m in univ)
    opt_b = all(m["T"] or m["U"] for m in univ)
    opt_d = any((not m["U"]) and m["E"] for m in univ)
    opt_e = all(m["K"] or m["T"] for m in univ)

    assert_unique_options(q)
    true_keys = [k for k, ok in [("A", opt_a), ("B", opt_b), ("C", opt_c), ("D", opt_d), ("E", opt_e)] if ok]
    require(true_keys == [q["answer"]] == ["C"], f"TRK-02-18 expected [C], got {true_keys}")
    assert_solution_grounded(q, ["E \\Rightarrow T", "T \\Rightarrow K'", "U' \\Rightarrow K'", "K \\Rightarrow (E' \\land T' \\land U)", "(C)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "contrapositive_chain_models", f"{len(valid_types)}/16 valid, w kills 4", q["answer"], False, True, True)


@oe_verifier("TRK-02-OE1")
def verify_trk_02_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Blok A", "Blok B", "Blok C"]
    old_vals = [120, 100, 150]
    new_vals = [84, 75, 90]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 must be groupedBarChart")
        require(svg["categories"] == cats, "OE1 cats mismatch")
        require(svg["series"][0]["values"] == old_vals, "OE1 old vals mismatch")
        require(svg["series"][1]["values"] == new_vals, "OE1 new vals mismatch")
        require(svg["maxY"] == 160 and svg["stepY"] == 40, "OE1 y-axis mismatch")

    assert_svg_synced(oe, check_svg)
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution < 220 chars")
    require("(I)" in oe["context"] and "(II)" in oe["context"] and "(III)" in oe["context"] and "(IV)" in oe["context"], "OE1 missing numbered sentences")

    abs_drops = [a - b for a, b in zip(old_vals, new_vals)]
    rel_pcts = [Fraction(a - b, a) * 100 for a, b in zip(old_vals, new_vals)]
    require(abs_drops == [36, 25, 60], f"Unexpected abs_drops {abs_drops}")
    require(rel_pcts == [Fraction(30), Fraction(25), Fraction(40)], f"Unexpected rel_pcts {rel_pcts}")

    tot_old, tot_new = sum(old_vals), sum(new_vals)
    tot_drop = tot_old - tot_new
    tot_rel = Fraction(tot_drop, tot_old) * 100
    naive_avg = sum(rel_pcts) / 3
    require(tot_old == 370 and tot_new == 249 and tot_drop == 121, "Totals mismatch")
    require(round(float(tot_rel), 2) == 32.70, f"Unexpected tot_rel {float(tot_rel):.4f}")
    require(round(float(naive_avg), 2) == 31.67, f"Unexpected naive_avg {float(naive_avg):.4f}")
    require(tot_rel != naive_avg, "Weighted vs simple average must differ")

    assert_open_ended_valid(
        oe,
        [
            "neden-sonuç",
            "amaç-sonuç",
            "öznel",
            36,
            25,
            60,
            "%30",
            "%25",
            "%40",
            370,
            249,
            121,
            "32,70",
            "31,67",
            "kapsam kayması",
            "yalıtım",
            "Bazı eski binalarda",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "heat_pump_fraction_audit", "370->249 (%32,7 vs %31,7)", "12p", True, True, True)
