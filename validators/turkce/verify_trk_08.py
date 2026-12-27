"""Strict independent Python verifiers for TYT Türkçe Tema 08 (TRK-08).

Covers 100% of MC questions (TRK-08-01 .. TRK-08-18) and ODSGM Open-Ended
scenario (TRK-08-OE1) with zero tautologies and zero bare asserts:
- Independent Fraction arithmetic for grouped bar charts, line charts, and OE report.
- Independent flowchart execution mirroring svgSpec nodes/edges directly.
- Strict TDK rule checks (abbreviations, numbers, hours, SOMBaHÇeMi, de/da/mi,
  compound words, institution apostrophe exceptions, punctuation functions,
  error-count registries, comma ambiguity modifiers, multi-layer sentence repair).
- Strict svgSpec sync, unique options, and grounded solution/sampleSolution checks.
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


def _check_lengths(q: dict[str, Any]) -> None:
    require(len(q["solution"].strip()) >= 140, f"{q['id']}: solution < 140 chars")
    require(len(q["trapNote"].strip()) >= 25, f"{q['id']}: trapNote < 25 chars")


def _trace_binary_flowchart(svg: dict[str, Any], decisions: dict[str, str]) -> str:
    """Execute the actual svgSpec directed graph using yes/no decision predicates."""
    nodes = {n["id"]: n for n in svg["nodes"]}
    starts = [n["id"] for n in svg["nodes"] if n["kind"] == "start"]
    require(len(starts) == 1, "Flowchart must have exactly 1 start node")
    cur = starts[0]
    visited = 0
    while nodes[cur]["kind"] != "end":
        visited += 1
        require(visited <= 20, "Flowchart cycle guard triggered")
        outgoing = [e for e in svg["edges"] if e["from"] == cur]
        if nodes[cur]["kind"] == "decision":
            ans = decisions[cur]
            matched = [e for e in outgoing if e.get("label") == ans]
            require(len(matched) == 1, f"Decision {cur} missing unique edge for {ans!r}")
            cur = matched[0]["to"]
        else:
            require(len(outgoing) == 1, f"Non-decision {cur} must have 1 outgoing edge")
            cur = outgoing[0]["to"]
    return nodes[cur]["label"].split(":", 1)[0].strip()


@mc_verifier("TRK-08-01")
def verify_trk_08_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    bad_tokens = ["13.00'da", "TDK'nın", "kg'den", "2'inci", "7'inci", "cm²'ye", "cm²'e"]
    flagged = {k: [t for t in bad_tokens if t in q["options"][k]] for k in "ABCDE"}
    require(flagged == {"A": ["13.00'da"], "B": [], "C": [], "D": [], "E": []}, f"Unexpected TDK errors: {flagged}")
    for tok in ("2'nci", "TDK'nin"):
        require(tok in q["options"]["B"], f"B missing valid decoy {tok}")
    require("7'nci" in q["options"]["C"], "C missing valid decoy 7'nci")
    require("kg'dan" in q["options"]["D"] and "14.30'da" in q["options"]["D"], "D missing valid decoys")
    require("cm²ye" in q["options"]["E"] and "TÜBİTAK'ın" in q["options"]["E"], "E missing valid decoys")
    require(q["answer"] == "A", f"TRK-08-01 expected A, got {q['answer']}")
    assert_solution_grounded(q, ["13.00'da", "13.00'te", "on üç", "cm²ye", "kg'dan"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tdk_hour_abbrev_audit", "13.00'da -> 13.00'te", q["answer"], False, True, True)


@mc_verifier("TRK-08-02")
def verify_trk_08_02(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    sombahcemi_spaced = ["San ki", "Oysa ki", "Madem ki", "Bel ki", "Halbu ki", "Çün kü", "Meğer ki", "İlla ki"]
    flagged = {k: [t for t in sombahcemi_spaced if t in q["options"][k]] for k in "ABCDE"}
    require(flagged["C"] == ["Oysa ki"], f"C must contain Oysa ki, got {flagged}")
    for k in ("A", "B", "D", "E"):
        require(flagged[k] == [], f"{k} must have no spaced SOMBaHÇeMi error")
    require("Denizi'ndeki" in q["options"]["A"] and "akıntısının da" in q["options"]["A"], "A decoys missing")
    require("Bugünkü" in q["options"]["B"] and "gösterdi ki" in q["options"]["B"], "B decoys missing")
    require("toplandı mı" in q["options"]["D"], "D decoy missing")
    require("Sanki" in q["options"]["E"], "E decoy missing")
    require(q["answer"] == "C", f"TRK-08-02 expected C, got {q['answer']}")
    assert_solution_grounded(q, ["Oysa ki", "Oysaki", "SOMBaHÇeMi", "Sanki"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "de_ki_mi_audit", "Oysa ki -> Oysaki", q["answer"], False, True, True)


@mc_verifier("TRK-08-03")
def verify_trk_08_03(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    stem = q["stem"]
    preceding = {}
    for roman in ("I", "II", "III", "IV", "V"):
        m = re.search(rf"([A-Za-zÇĞİÖŞÜçğıöşü]+),\({roman}\)", stem)
        require(m is not None, f"TRK-08-03 missing numbered comma ({roman})")
        preceding[roman] = m.group(1).lower()
    # Conditional suffix rule: single -sa/-se must NOT be followed by comma
    cond_violations = [r for r, w in preceding.items() if w.endswith(("se", "sa"))]
    require(cond_violations == ["IV"], f"Expected only IV after -se/-sa, got {cond_violations} ({preceding})")
    roman_to_opt = {v: k for k, v in q["options"].items()}
    require(roman_to_opt["IV"] == q["answer"], f"Expected answer mapping to IV, got {q['answer']}")
    assert_solution_grounded(q, ["düşerse,", "-sa/-se", "IV", "ara söz", "sıralı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "comma_rule_suffix_audit", f"cond={cond_violations}", q["answer"], False, True, True)


@mc_verifier("TRK-08-04")
def verify_trk_08_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-08-04 must be flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == {"S", "D1", "D2", "D3", "E1", "E2", "E3", "E4"}, "Flowchart nodes mismatch")
        require(len(svg["edges"]) == 7, "Flowchart edge count mismatch")

    assert_svg_synced(q, check_svg)
    svg = q["svgSpec"]
    # Ground-truth feature profiles for (I) m²ye, (II) kg'den, (III) BOTAŞ'a, (IV) TDK'nın
    cases = [
        ("I", "m²ye", {"D1": "Evet", "D2": "Evet", "D3": "Hayır"}, True),
        ("II", "kg'den", {"D1": "Hayır", "D2": "Evet", "D3": "Hayır"}, False),  # kilogramdan -> kg'dan
        ("III", "BOTAŞ'a", {"D1": "Hayır", "D2": "Hayır", "D3": "Evet"}, True),
        ("IV", "TDK'nın", {"D1": "Hayır", "D2": "Hayır", "D3": "Hayır"}, False),  # ke -> TDK'nin
    ]
    outputs = []
    errors = []
    for lbl, tok, preds, is_valid in cases:
        require(tok in q["stem"], f"Stem missing ({lbl}) {tok}")
        outputs.append(_trace_binary_flowchart(svg, preds))
        if not is_valid:
            errors.append(lbl)
    expected_str = f"{' - '.join(outputs)} | {' ve '.join(errors)}"
    matches = [k for k, v in q["options"].items() if v.strip() == expected_str]
    require(matches == [q["answer"]], f"Expected unique match [{q['answer']}] for {expected_str!r}, got {matches}")
    assert_solution_grounded(q, ["m²ye", "kg'dan", "BOTAŞ'a", "TDK'nin", "Ç1", "Ç2", "Ç3", "Ç4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_abbrev_trace", expected_str, q["answer"], True, True, True)


@mc_verifier("TRK-08-05")
def verify_trk_08_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    # Institution apostrophe rule: only Avrupa Birliği takes apostrophe
    illegal_inst = ["Türkiye Büyük Millet Meclisi'ne", "Sağlık Bakanlığı'nın", "Türkçe'nin", "Ankara'lı"]
    flagged = {k: [t for t in illegal_inst if t in q["options"][k]] for k in "ABCDE"}
    require(flagged == {"A": [], "B": [], "C": [], "D": [], "E": ["Sağlık Bakanlığı'nın"]}, f"Flags mismatch: {flagged}")
    require("Avrupa Birliği'ne" in q["options"]["B"], "B must contain AB exception decoy")
    require("Türkçenin" in q["options"]["C"], "C must contain derivational decoy Türkçenin")
    require("Ankaralı" in q["options"]["D"] and "Tuz Gölü'ndeki" in q["options"]["D"], "D decoys missing")
    require(q["answer"] == "E", f"TRK-08-05 expected E, got {q['answer']}")
    assert_solution_grounded(q, ["Sağlık Bakanlığı'nın", "Sağlık Bakanlığının", "Avrupa Birliği'ne", "Türkçenin"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "apostrophe_exception_audit", "Sağlık Bakanlığı'nın", q["answer"], False, True, True)


@mc_verifier("TRK-08-06")
def verify_trk_08_06(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    wrong_compounds = ["yeraltı", "çevrimiçi", "eşzamanlı", "önyargı", "işbirliği", "yurtdışı", "sıradışı", "alt yapı", "olağan üstü", "ön gören", "kayd etti", "farketti"]
    flagged = {k: [t for t in wrong_compounds if t in q["options"][k].lower()] for k in "ABCDE"}
    require(flagged == {"A": [], "B": [], "C": ["yeraltı"], "D": [], "E": []}, f"Compound flags mismatch: {flagged}")
    a_low = q["options"]["A"].lower()
    require("çevrim içi" in a_low and "altyapısı" in a_low and "eş zamanlı" in a_low, "A valid compounds missing")
    require("ön yargı" in q["options"]["B"] and "olağanüstü" in q["options"]["B"], "B valid compounds missing")
    require("öngören" in q["options"]["D"] and "kaydetti" in q["options"]["D"], "D valid compounds missing")
    require("Yurt dışı" in q["options"]["E"] and "sıra dışı" in q["options"]["E"] and "fark edildi" in q["options"]["E"], "E valid compounds missing")
    require(q["answer"] == "C", f"TRK-08-06 expected C, got {q['answer']}")
    assert_solution_grounded(q, ["yeraltı", "yer altı", "bilinçaltı", "olağanüstü"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "compound_word_audit", "yeraltı -> yer altı", q["answer"], False, True, True)


@mc_verifier("TRK-08-07")
def verify_trk_08_07(q: dict[str, Any]) -> VerificationRecord:
    cats = ["de/da ve ki", "Kısaltma/Sayı", "Birleşik Söz.", "Noktalama"]
    v24 = [40, 25, 35, 60]
    v26 = [24, 20, 28, 36]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "Must be groupedBarChart")
        require(svg["categories"] == cats, "Categories mismatch")
        require(svg["series"][0]["values"] == v24, "2024 series drift")
        require(svg["series"][1]["values"] == v26, "2026 series drift")
        require(svg["maxY"] == 70 and svg["stepY"] == 14, "Axis scale mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    _check_lengths(q)

    tot24, tot26 = sum(v24), sum(v26)
    require(tot24 == 160 and tot26 == 108, "Totals 160, 108")
    tot_drop_pct = Fraction(tot24 - tot26, tot24)
    rel_drops = [Fraction(a - b, a) for a, b in zip(v24, v26)]
    abs_drops = [a - b for a, b in zip(v24, v26)]
    share24 = [Fraction(a, tot24) for a in v24]
    share26 = [Fraction(b, tot26) for b in v26]

    truth = {
        "A": tot_drop_pct == Fraction(40, 100),  # 13/40 = 32.5% -> False
        "B": v26[2] == min(v26),                 # 28 != 20 -> False
        "C": sum(1 for r in rel_drops if r == min(rel_drops)) == 1,  # 2 tied at 1/5 -> False
        "D": (v26[1] < v24[1]) and (share26[1] > share24[1]),        # 20<25 & 5/27>5/32 -> True
        "E": abs_drops[3] > sum(abs_drops[:3]),  # 24 > 28 -> False
    }
    true_keys = [k for k, ok in truth.items() if ok]
    require(true_keys == [q["answer"]], f"Expected [{q['answer']}], got {true_keys} ({truth})")
    assert_solution_grounded(q, ["160", "108", "32", Fraction(5, 32), Fraction(5, 27), "28"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fraction_bar_chart_audit", f"tot_drop={tot_drop_pct}", q["answer"], True, True, True)


@mc_verifier("TRK-08-08")
def verify_trk_08_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    require("şunlardır;" in q["options"]["A"], "A must contain şunlardır;")
    for k in ("B", "C", "D"):
        require(";" in q["options"][k] and "," in q["options"][k], f"{k} must pair ; with internal ,")
        require("şunlardır;" not in q["options"][k], f"{k} must not misuse şunlardır;")
    require(": İ" in q["options"]["E"], "E must have colon followed by capitalized clause")
    require(q["answer"] == "A", f"TRK-08-08 expected A, got {q['answer']}")
    assert_solution_grounded(q, ["şunlardır;", "şunlardır:", "iki nokta", "sıralı", "tür ve takım"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "semicolon_colon_audit", "şunlardır; -> :", q["answer"], False, True, True)


@mc_verifier("TRK-08-09")
def verify_trk_08_09(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Sürüm 1", "Sürüm 2", "Sürüm 3", "Sürüm 4"]
    virgul = [28, 21, 14, 10]
    kesme = [20, 16, 12, 8]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "Must be lineChart")
        require(svg["categories"] == cats, "Categories mismatch")
        require(svg["series"][0]["values"] == virgul, "Virgül series drift")
        require(svg["series"][1]["values"] == kesme, "Kesme/Ek series drift")
        require(svg["minY"] == 0 and svg["maxY"] == 32 and svg["stepY"] == 8, "Scale mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    _check_lengths(q)

    totals = [a + b for a, b in zip(virgul, kesme)]
    require(totals == [48, 37, 26, 18], f"Totals mismatch: {totals}")
    v_diffs = [virgul[i] - virgul[i + 1] for i in range(3)]
    gaps = [a - b for a, b in zip(virgul, kesme)]
    tot_drop = Fraction(totals[0] - totals[-1], totals[0])
    kesme_drop = Fraction(kesme[0] - kesme[-1], kesme[0])
    virgul_drop = Fraction(virgul[0] - virgul[-1], virgul[0])

    # Option spelling hygiene check (Turkish decimal comma)
    require("%62,5" in q["options"]["B"] and "Sürüm 1'den" in q["options"]["B"], "B formatting missing")
    require("%62.5" not in q["options"]["B"], "B must use decimal comma")

    truth = {
        "A": len(set(v_diffs)) == 1,                        # [7,7,4] -> False
        "B": (tot_drop == Fraction(625, 1000)) and (gaps[2] == gaps[3]),  # 5/8 & 2==2 -> True
        "C": Fraction(totals[3], totals[0]) < Fraction(1, 3),             # 3/8 > 1/3 -> False
        "D": kesme_drop > virgul_drop,                      # 3/5 < 9/14 -> False
        "E": (totals[1] - totals[2]) < 10,                  # 11 < 10 -> False
    }
    true_keys = [k for k, ok in truth.items() if ok]
    require(true_keys == [q["answer"]], f"Expected [{q['answer']}], got {true_keys} ({truth})")
    assert_solution_grounded(q, ["48", "37", "26", "18", Fraction(5, 8), Fraction(9, 14), "11"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "fraction_line_chart_audit", f"drop={tot_drop},gaps={gaps[2:]}", q["answer"], True, True, True)


@mc_verifier("TRK-08-10")
def verify_trk_08_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    bad_caps = ["Taşköprü Köyü", "Konya İli", "Güneş'e" + "X", "ekim Sayısında", "Van gölü", "Konya ovası"]
    require("Taşköprü Köyü" in q["options"]["E"], "E must contain Taşköprü Köyü")
    require("Ankara'nın batısına" in q["options"]["E"], "E must contain valid direction decoy")
    for k in ("A", "B", "C", "D"):
        for b in bad_caps:
            require(b not in q["options"][k], f"{k} unexpectedly has bad cap {b}")
    require("Dünya'nın Güneş'e" in q["options"]["A"], "A valid astronomy decoy missing")
    require("Kuzey Anadolu'daki" in q["options"]["B"] and "14 Mayıs 2027 Cuma" in q["options"]["B"], "B valid decoys missing")
    require("Konya Ovası'nın güneyindeki" in q["options"]["C"] and "Van Gölü'ne" in q["options"]["C"], "C valid decoys missing")
    require("Bilim ve Teknik dergisinin ekim sayısında" in q["options"]["D"], "D valid decoy missing")
    require(q["answer"] == "E", f"TRK-08-10 expected E, got {q['answer']}")
    assert_solution_grounded(q, ["Taşköprü Köyü", "Taşköprü köyü", "il, ilçe, belde, köy", "Bilim ve Teknik"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "capitalization_rule_audit", "Taşköprü Köyü -> köyü", q["answer"], False, True, True)


@mc_verifier("TRK-08-11")
def verify_trk_08_11(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-08-11 must be flowchart")
        labels = {n["id"]: n["label"] for n in svg["nodes"]}
        require("SOMBaHÇeMi" in labels["D1"], "D1 must check SOMBaHÇeMi first")
        require("[mi]" in labels["D2"], "D2 must check [mi]")
        require("yargı" in labels["D3"], "D3 must check removal test")
        require(len(svg["edges"]) == 7, "Edge count mismatch")

    assert_svg_synced(q, check_svg)
    svg = q["svgSpec"]
    sombahcemi = {"sanki", "oysaki", "mademki", "belki", "halbuki", "çünkü", "meğerki", "illaki"}
    cases = [
        ("I", "halbuki", False, True, False),
        ("II", "mi", True, False, False),
        ("III", "tüpteki", False, False, False),
        ("IV", "te", False, True, True),  # assimilation trap on conjunction de/da
    ]
    outs = {}
    for lbl, tok, is_mi, drops_cleanly, asym_err in cases:
        require(tok.lower() in q["stem"].lower(), f"Stem missing token {tok} for ({lbl})")
        preds = {
            "D1": "Evet" if tok in sombahcemi else "Hayır",
            "D2": "Evet" if is_mi else "Hayır",
            "D3": "Evet" if not drops_cleanly else "Hayır",
        }
        outs[lbl] = (_trace_binary_flowchart(svg, preds), asym_err)

    require(outs == {"I": ("Ç1", False), "II": ("Ç2", False), "III": ("Ç3", False), "IV": ("Ç4", True)}, f"Flowchart trace mismatch: {outs}")
    opt_e = q["options"]["E"]
    for frag in ("I: Ç1 (bitişik)", "II: Ç2 (ayrı)", "III: Ç3 (bitişik)", "IV: Ç4 (ayrı; 'te' değil 'de' yazılmalı)"):
        require(frag in opt_e, f"Option E missing {frag!r}")
    for k in ("A", "B", "C", "D"):
        require("'te' değil 'de' yazılmalı" not in q["options"][k], f"Distractor {k} unexpectedly contains full IV fix")
    require(q["answer"] == "E", f"TRK-08-11 expected E, got {q['answer']}")
    assert_solution_grounded(q, ["Halbuki", "SOMBaHÇeMi", "Ç1", "Ç2", "Ç3", "Ç4", "tüpteki", "'de'"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_de_ki_mi_trace", "Ç1-Ç2-Ç3-Ç4 + te->de", q["answer"], True, True, True)


@mc_verifier("TRK-08-12")
def verify_trk_08_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    stem = q["stem"]
    errors = [
        ("II", "Avrupa Birliğine", "Avrupa Birliği'ne"),
        ("II", "bölümünde ki", "bölümündeki"),
        ("III", "14.00'da", "14.00'te"),
        ("V", "7'inci", "7'nci"),
    ]
    decoy_correct = ["Türk Dil Kurumunun", "15 mg'lık", "3'üncü", "beşer", "2'nci", "ön yargı"]
    for _, bad, _ in errors:
        require(stem.count(bad) == 1, f"Stem must contain exact error {bad!r} once")
    for good in decoy_correct:
        require(good in stem, f"Stem missing valid decoy {good!r}")
    computed_count = len(errors)
    res = assert_answer_matches(q, computed_count)
    assert_solution_grounded(q, [bad for _, bad, _ in errors] + [good for _, _, good in errors] + ["4"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multi_error_registry_count", f"count={res}", q["answer"], False, True, True)


@mc_verifier("TRK-08-13")
def verify_trk_08_13(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    # Distractors pair nominalized adj + comma + genitive noun (creates modifier ambiguity on removal)
    for k in ("A", "C", "D", "E"):
        m = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşü]+),\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)\b", q["options"][k])
        require(m is not None, f"{k} missing leading word, word pattern")
        w2 = m.group(2).lower()
        require(w2.endswith(("in", "ın", "un", "ün")), f"{k} second word {w2!r} must be genitive to create ambiguity")
    m_b = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşü]+),\s+([A-Za-zÇĞİÖŞÜçğıöşü]+)\b", q["options"]["B"])
    require(m_b is not None and m_b.group(2).lower() == "yalnızca", "B must block tamlama merge via 'yalnızca'")
    require(q["answer"] == "B", f"TRK-08-13 expected B, got {q['answer']}")
    assert_solution_grounded(q, ["Spektrometre", "yalnızca", "tamlayan", "gizli özne"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "comma_ambiguity_syntax", "Spektrometre, yalnızca", q["answer"], False, True, True)


@mc_verifier("TRK-08-14")
def verify_trk_08_14(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    require("bire bir örtüşen" in q["options"]["A"], "A must use separate 'bire bir'")
    require("birebir çözümdür" in q["options"]["B"], "B must use joined 'birebir'")
    require("en dahi gözlemcilerden" in q["options"]["C"], "C must contain erroneous 'en dahi'")
    require("en dâhi" not in q["options"]["C"], "C must not already be corrected")
    require("hâlâ" in q["options"]["D"], "D must contain valid hâlâ")
    require("kârı" in q["options"]["E"], "E must contain valid kârı")
    require(q["answer"] == "C", f"TRK-08-14 expected C, got {q['answer']}")
    assert_solution_grounded(q, ["dâhi", "dahi", "bire bir", "birebir", "hâlâ", "kâr"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "circumflex_meaning_audit", "dahi -> dâhi", q["answer"], False, True, True)


@mc_verifier("TRK-08-15")
def verify_trk_08_15(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    # Check suffix placed after closing parenthesis
    pattern_err = re.compile(r"\)\s*'[a-zçğıöşü]+")
    flagged = [k for k in "ABCDE" if pattern_err.search(q["options"][k])]
    require(flagged == ["D"], f"Expected only D with post-paren suffix, got {flagged}")
    require("1865-1873" in q["options"]["C"], "C valid date range missing")
    require('"girişim deseni"' in q["options"]["B"], "B valid quote missing")
    require('"Kuantum Mekaniğine Giriş"' in q["options"]["E"], "E valid work title quote missing")
    require(q["answer"] == "D", f"TRK-08-15 expected D, got {q['answer']}")
    assert_solution_grounded(q, ["(1879-1955)'ın", "Einstein'ın (1879-1955)", "yay ayraç"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "paren_quote_hyphen_audit", "Einstein'ın (1879-1955)", q["answer"], False, True, True)


@mc_verifier("TRK-08-16")
def verify_trk_08_16(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    m_quote = re.search(r'"([^"]+)"', q["stem"])
    require(m_quote is not None, "TRK-08-16 missing quoted passage")
    slot_count = m_quote.group(1).count("( )")
    require(slot_count == 5, f"Expected 5 '( )' slots in quoted passage, got {slot_count}")
    expected_seq = "(:) (;) (?) (:) (,)"
    matches = [k for k, v in q["options"].items() if v.strip() == expected_seq]
    require(matches == [q["answer"]], f"Expected [{q['answer']}] for {expected_seq}, got {matches}")
    # Ensure each distractor differs in >= 1 position
    for k, v in q["options"].items():
        if k != q["answer"]:
            require(v.strip() != expected_seq, f"Distractor {k} duplicates answer")
    assert_solution_grounded(q, ["(:)", "(;)", "(?)", "(,)", "cisim dalgaları", "bulunabilir mi"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "punctuation_sequence_audit", expected_seq, q["answer"], False, True, True)


@mc_verifier("TRK-08-17")
def verify_trk_08_17(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)
    stem = q["stem"]
    status = {
        "I": ("2'şer" not in stem) and ("çıkınca da" in stem),
        "II": ("prototipteki" in stem) and ("10 mm'den" in stem) and ("dahi" in stem) and ("dâhi" not in stem),
        "III": ("1'inci" in stem) and ("TBMM'ye" in stem) and ("1'nci" not in stem),
        "IV": ("Madem ki" not in stem) and ("5.000" in stem) and ("öngörülmektedir" in stem),
    }
    valid_items = [lbl for lbl, ok in status.items() if ok]
    require(valid_items == ["II", "III"], f"Expected ['II', 'III'], got {valid_items} ({status})")
    expected_opt = " ve ".join(valid_items)
    matches = [k for k, v in q["options"].items() if v.strip() == expected_opt]
    require(matches == [q["answer"]], f"Expected [{q['answer']}] for {expected_opt!r}, got {matches}")
    assert_solution_grounded(q, ["2'şer", "ikişer", "10 mm'den", "1'inci", "TBMM'ye", "Madem ki", "Mademki"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "premise_tdk_bool_audit", expected_opt, q["answer"], False, True, True)


@mc_verifier("TRK-08-18")
def verify_trk_08_18(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_lengths(q)

    def audit_sentence(s: str) -> dict[str, bool]:
        return {
            "de_separate": ("olsa da" in s) and ("olsada" not in s),
            "no_punct_after_olsa_da": ("olsa da," not in s) and ("olsa da;" not in s),
            "km_lik_valid": ("12,5 km'lik" in s) and ("km'lık" not in s),
            "yer_alti_separate": ("yer altı" in s) and ("yeraltı" not in s),
            "tdk_nin_valid": ("TDK'nin" in s) and ("TDK'nın" not in s),
            "subject_comma": "dağıtımı, kuramsal" in s,
        }

    # Verify stem actually contains the intended raw errors
    stem_checks = audit_sentence(q["stem"])
    require(not stem_checks["de_separate"] and not stem_checks["yer_alti_separate"] and not stem_checks["tdk_nin_valid"], "Stem missing raw errors")
    passed_keys = []
    for k in ("A", "B", "C", "D", "E"):
        checks = audit_sentence(q["options"][k])
        if all(checks.values()):
            passed_keys.append(k)
        else:
            require(k != q["answer"], f"Answer {k} failed audit: {checks}")
    require(passed_keys == [q["answer"]], f"Expected unique pass [{q['answer']}], got {passed_keys}")
    assert_solution_grounded(q, ["olsada", "olsa da", "yeraltı", "yer altı", "TDK'nın", "TDK'nin", "12,5 km'lik"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "multi_layer_sentence_repair", "6/6 rules passed on C", q["answer"], False, True, True)


@oe_verifier("TRK-08-OE1")
def verify_trk_08_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Büyük Harf", "Kesme/Kısaltma", "Virgül/N.V.", "Birleşik/Ayrı"]
    s0 = [24, 36, 40, 20]
    s1 = [12, 9, 16, 11]
    n_par = 400

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 must be groupedBarChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == s0, "OE1 İlk Tarama drift")
        require(svg["series"][1]["values"] == s1, "OE1 Son Tarama drift")
        require(svg["maxY"] == 48 and svg["stepY"] == 12, "OE1 axis scale mismatch")

    assert_svg_synced(oe, check_svg)

    tot0, tot1 = sum(s0), sum(s1)
    require(tot0 == 120 and tot1 == 48, "Totals 120 and 48")
    diff = tot0 - tot1
    drop_pct = Fraction(diff, tot0)
    cat_drops = {c: Fraction(a - b, a) for c, a, b in zip(cats, s0, s1)}
    best_cat = max(cat_drops, key=lambda c: cat_drops[c])
    require(best_cat == "Kesme/Kısaltma" and cat_drops[best_cat] == Fraction(3, 4), "Kesme/Kısaltma must drop 75%")
    require(cat_drops["Büyük Harf"] == Fraction(1, 2), "Büyük Harf 50%")
    require(cat_drops["Virgül/N.V."] == Fraction(3, 5), "Virgül/N.V. 60%")
    require(cat_drops["Birleşik/Ayrı"] == Fraction(9, 20), "Birleşik/Ayrı 45%")
    share0 = Fraction(s0[2], tot0)
    share1 = Fraction(s1[2], tot1)
    require(share0 == share1 == Fraction(1, 3), "Virgül/N.V. shares must both be 1/3")
    dens0 = Fraction(tot0, n_par)
    dens1 = Fraction(tot1, n_par)
    require(dens0 == Fraction(3, 10) and dens1 == Fraction(3, 25), "Densities 0,3 and 0,12")

    # Verify prompt errors and decoys in parts (c) and (d)
    p_c = oe["parts"][2]["prompt"]
    for tok in ("TÜBİTAK'a", "13.00'da", "kg'den", "yeraltı"):
        require(tok in p_c, f"OE1 part c missing {tok!r}")
    p_d = oe["parts"][3]["prompt"]
    for tok in ("ayrıldı;", "arttıkça,", "ancak,", "hâlâ"):
        require(tok in p_d, f"OE1 part d missing {tok!r}")

    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution < 220 chars")
    assert_open_ended_valid(
        oe,
        [
            "120", "48", "72", "%60", "%75", "%50", "%45",
            "0{,}3", "0{,}12", r"\frac{1}{3}", "13.00'te", "kg'dan", "yer altı",
            "TÜBİTAK'a", "ayrıldı:", "arttıkça", "ancak", "hâlâ",
        ],
    )
    return VerificationRecord(oe["id"], "OE", "oe_tdk_fraction_audit", f"diff={diff},dens={dens0}->{dens1}", "12p", True, True, True)
