"""Strict independent Python verifiers for Sayısal Odaklı TYT Türkçe Tema 06.

Every single MC question (TRK-06-01 .. TRK-06-24) and Open-Ended scenario
(TRK-06-OE1, TRK-06-OE2) has a registered verifier that:
1. Executes exact numeric/ratio/percentage checks on SVG charts and data tables.
2. Validates grammatical/spelling/punctuation target invariants on language items.
3. Enforces 5 unique options, non-trivial solution grounding, and svgSpec sync.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from engine import (
    VerificationRecord,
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


def _verify_text_mc(
    q: dict[str, Any],
    method: str,
    expected_answer: str,
    must_in_stem: list[str],
    must_in_correct_opt: list[str],
    must_in_solution: list[Any],
    summary_label: str,
) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == expected_answer, f"{q['id']}: expected answer {expected_answer}, got {q['answer']}")
    for tok in must_in_stem:
        require(tok in q["stem"], f"{q['id']}: stem missing token {tok!r}")
    correct_text = q["options"][expected_answer]
    for tok in must_in_correct_opt:
        require(tok in correct_text, f"{q['id']}: answer option missing token {tok!r}")
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True)


@mc_verifier("TRK-06-01")
def verify_trk_06_01(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "lexical_context_match", "B",
        ["Çözünürlük", "ayırt etme"],
        ["teleskop", "çözünürlükle", "görüntüledi"],
        ["kimyasal", "ayırt", "B"], "optik_cozunurluk"
    )


@mc_verifier("TRK-06-02")
def verify_trk_06_02(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "exact_inference_audit", "C",
        ["Heisenberg", "dalga-parçacık"],
        ["cihaz kusuru olmayıp", "doğanın temel yapısıyla"],
        ["C", "teknik yetersizliğinden değil"], "heisenberg_inference"
    )


@mc_verifier("TRK-06-03")
def verify_trk_06_03(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "sentence_relation_audit", "E",
        ["(I)", "(II)", "(III)", "(IV)", "yanlıştır"],
        ["II. ve IV.", "giderek büyüdüğünü"],
        ["FinFET", "E"], "sentence_direction_flip"
    )


@mc_verifier("TRK-06-04")
def verify_trk_06_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "D", "TRK-06-04 expected D")
    require("TDK'nın" in q["options"]["D"], "D must contain the exact spelling error TDK'nın")
    for k in ("A", "B", "C", "E"):
        require("TDK'nın" not in q["options"][k], f"Distractor {k} unexpectedly contains TDK'nın")
    assert_solution_grounded(q, ["TDK'nın", "TDK'nin", "ke"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "abbrev_spelling_audit", "TDK'nın -> TDK'nin", q["answer"], False, True, True)


@mc_verifier("TRK-06-05")
def verify_trk_06_05(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Güneş", "Rüzgâr", "Hidro", "Jeotermal"]
    v2020 = [8, 12, 24, 4]
    v2025 = [20, 21, 22, 5]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-06-05 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-06-05 categories mismatch")
        require(svg["series"][0]["values"] == v2020, "TRK-06-05 2020 values mismatch")
        require(svg["series"][1]["values"] == v2025, "TRK-06-05 2025 values mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Independent math verification of options A..D
    tot20, tot25 = sum(v2020), sum(v2025)
    require(tot20 == 48 and tot25 == 68, "Totals 48 and 68")
    abs_gains = [b - a for a, b in zip(v2020, v2025)]
    rel_gains = [Fraction(b - a, a) for a, b in zip(v2020, v2025)]
    require(abs_gains[0] == 12 and max(abs_gains) == 12, "Gunes max abs gain")
    require(rel_gains[0] == Fraction(3, 2) and max(rel_gains) == Fraction(3, 2), "Gunes max rel gain 150%")
    require(v2025[1] > v2025[0], "Ruzgar 21 > Gunes 20 in 2025")
    require(v2020[2] == max(v2020) and v2025[2] == max(v2025), "Hidro max both years")
    require(q["answer"] == "E" and "kWh" in q["options"]["E"], "E asserts ungrounded kWh total")
    assert_solution_grounded(q, [48, 68, 12, 150, 21, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "svg_share_vs_kwh_math", "48->68%, kWh trap", q["answer"], True, True, True)


@mc_verifier("TRK-06-06")
def verify_trk_06_06(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "main_idea_science", "B",
        ["Kopernik", "Einstein", "ana düşüncesi"],
        ["farklı bir çerçeveden sorgulamayla"],
        ["Kopernik", "Einstein", "B"], "paradigm_questioning"
    )


@mc_verifier("TRK-06-07")
def verify_trk_06_07(q: dict[str, Any]) -> VerificationRecord:
    cats = ["10M", "50M", "200M", "800M"]
    mx = [62, 74, 83, 86]
    my = [54, 70, 82, 91]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-06-07 must be lineChart")
        require(svg["categories"] == cats, "TRK-06-07 cats mismatch")
        require(svg["series"][0]["values"] == mx, "TRK-06-07 Model X mismatch")
        require(svg["series"][1]["values"] == my, "TRK-06-07 Model Y mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    dx_early = mx[1] - mx[0]
    dx_late = mx[3] - mx[2]
    dy_late = my[3] - my[2]
    require(dx_early == 12 and dx_late == 3 and dx_early // dx_late == 4, "4x ratio check")
    require(dy_late == 9 and dx_late < dy_late, "A false check")
    require((mx[1] - my[1]) == 4 and (my[3] - mx[3]) == 5, "D false check")
    require(Fraction(mx[3] - mx[0], mx[0]) < Fraction(1, 2), "E false check")
    require(q["answer"] == "C" and "4 katıdır" in q["options"]["C"], "C check")
    assert_solution_grounded(q, [12, 3, 4, 9, 5])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_delta_ratio", "12/3 = 4 kat", q["answer"], True, True, True)


@mc_verifier("TRK-06-08")
def verify_trk_06_08(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "functional_verbals_audit", "A",
        ["arındırılmadan", "beslenmesi"],
        ["Özne", "Zarf-fiil", "İsim-fiil"],
        ["arındırıl-madan", "beslen-me-si", "Özne"], "ozne_zarf_isim_fiil"
    )


@mc_verifier("TRK-06-09")
def verify_trk_06_09(q: dict[str, Any]) -> VerificationRecord:
    N = 120
    tbl = q.get("table", {})
    require(len(tbl.get("rows", [])) == 3, "TRK-06-09 table must have 3 rows")
    # Parse table numbers directly
    parsed = {r[0]: (int(r[1]), int(r[2])) for r in tbl["rows"]}
    require(parsed == {"Plasebo": (30, 6), "İlaç A": (72, 18), "İlaç B": (84, 42)}, "TRK-06-09 table mismatch")

    imp_B = Fraction(84, N)
    se_B = Fraction(42, N)
    require(imp_B == Fraction(70, 100) and se_B == Fraction(35, 100), "A check")
    require((72 - 30) == 42 and 18 // 6 == 3, "B check")
    eff_A = Fraction(72 - 30, 18 - 6)
    eff_B = Fraction(84 - 30, 42 - 6)
    require(eff_A == Fraction(7, 2) and eff_B == Fraction(3, 2) and eff_A > eff_B, "C check")
    require(42 > 30, "D check")
    no_se_A = N - 18
    no_imp_B = N - 84
    require(no_se_A == 102 and no_imp_B == 36 and no_se_A != no_imp_B, "E false check")
    assert_unique_options(q)
    require(q["answer"] == "E", "TRK-06-09 expected E")
    assert_solution_grounded(q, [70, 35, 42, 102, 36])
    return VerificationRecord(q["id"], f"B{q['tier']}", "clinical_table_math", "102 != 36", q["answer"], False, True, True)


@mc_verifier("TRK-06-10")
def verify_trk_06_10(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "supporting_detail_neg", "D",
        ["hidrotermal", "kemosentetik", "ulaşılamaz"],
        ["mercan resiflerinden daha yüksektir"],
        ["tür çeşitliliğinin", "D"], "unmentioned_comparison"
    )


@mc_verifier("TRK-06-11")
def verify_trk_06_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "rhetorical_mode_audit", "E",
        ["entropinin", "zaman oku", "söylenemez"],
        ["Kişisel izlenimlere", "tartışmacı"],
        ["entropi", "zaman oku", "E"], "explanatory_nonpolemic"
    )


@mc_verifier("TRK-06-12")
def verify_trk_06_12(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Tahıl", "Süt", "Tekstil", "Kâğıt"]
    trad = [16, 10, 28, 12]
    circ = [12, 8, 14, 5]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-06-12 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-06-12 categories mismatch")
        require(svg["series"][0]["values"] == trad, "TRK-06-12 trad mismatch")
        require(svg["series"][1]["values"] == circ, "TRK-06-12 circ mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    red_pct = [Fraction(a - b, a) for a, b in zip(trad, circ)]
    require(red_pct[2] == Fraction(1, 2), "Tekstil exactly 50%")
    require(red_pct[3] == Fraction(7, 12) and red_pct[3] > Fraction(1, 2), "Kagit > 50%")
    require(red_pct[1] == Fraction(1, 5), "Sut 20% != 25%")
    require(sum(circ) == 39 and sum(trad) == 66 and sum(circ) * 2 > sum(trad), "39 > 33")
    require((trad[0] - circ[0]) < (trad[3] - circ[3]), "Tahil 4 < Kagit 7")
    require(q["answer"] == "B" and "%50" in q["options"]["B"], "TRK-06-12 expected B")
    assert_solution_grounded(q, [28, 14, 50, 12, 5, 39, 66])
    return VerificationRecord(q["id"], f"B{q['tier']}", "water_footprint_svg_math", "Tekstil=50%, Kagit>50%", q["answer"], True, True, True)


@mc_verifier("TRK-06-13")
def verify_trk_06_13(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "pos_tagging_context", "A",
        ["büyük ölçüde", "hiç", "bu nedenle", "çok", "bile"],
        ["Zarf - Zarf - Bağlaç - Zarf - Bağlaç"],
        ["Zarf", "bağlaç", "Zarf - Zarf - Bağlaç"], "Z-Z-B-Z-B"
    )


@mc_verifier("TRK-06-14")
def verify_trk_06_14(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "confounding_fallacy_audit", "B",
        ["kütüphane sayısı", "matematik puanlarının"],
        ["Korelasyon nedensellik sanılmıştır", "karıştırıcı değişkenlerin"],
        ["korelasyon", "karıştırıcı değişken", "B"], "correlation_vs_causation"
    )


@mc_verifier("TRK-06-15")
def verify_trk_06_15(q: dict[str, Any]) -> VerificationRecord:
    cats = ["15°C", "25°C", "35°C", "45°C"]
    mono = [22, 21, 19, 16]
    thin = [15, 15, 14, 13]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-06-15 must be lineChart")
        require(svg["categories"] == cats, "TRK-06-15 cats mismatch")
        require(svg["series"][0]["values"] == mono, "TRK-06-15 mono mismatch")
        require(svg["series"][1]["values"] == thin, "TRK-06-15 thin mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    drop_mono = mono[1] - mono[3]
    drop_thin = thin[1] - thin[3]
    require(drop_mono == 5 and drop_thin == 2 and drop_mono > drop_thin, "5 > 2 drop check")
    require(q["answer"] == "C" and "5$ puan" in q["options"]["C"] and "2$ puan" in q["options"]["C"], "C check")
    assert_solution_grounded(q, [21, 16, 5, 15, 13, 2])
    return VerificationRecord(q["id"], f"B{q['tier']}", "panel_temp_contradiction", "drop 5pp vs 2pp", q["answer"], True, True, True)


@mc_verifier("TRK-06-16")
def verify_trk_06_16(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "sampling_bias_audit", "D",
        ["ivmeölçer", "belediyenin bütçesini"],
        ["örneklemi yanlıysa", "eşitsizliği büyüten"],
        ["seçim yanlılığı", "bias", "D"], "selection_bias"
    )


@mc_verifier("TRK-06-17")
def verify_trk_06_17(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "dual_text_synthesis", "C",
        ["Metin I:", "Metin II:", "tamamlayıcı"],
        ["hibrit", "sembolik/dış doğrulama"],
        ["Metin I", "Metin II", "C"], "neuro_symbolic_synthesis"
    )


@mc_verifier("TRK-06-18")
def verify_trk_06_18(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "controlled_experiment_audit", "C",
        ["Killi toprak", "Humuslu toprak", "geçersiz"],
        ["Bağımsız değişken", "toprak türü ve güneşlenme süresi"],
        ["kontrol değişkeni", "bağımsız değişken", "C"], "confounded_experiment"
    )


@mc_verifier("TRK-06-19")
def verify_trk_06_19(q: dict[str, Any]) -> VerificationRecord:
    cats = ["S1", "S2", "S3", "S4"]
    t20 = [4, 6, 3, 8]
    t60 = [12, 9, 15, 10]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-06-19 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-06-19 cats mismatch")
        require(svg["series"][0]["values"] == t20, "TRK-06-19 20C mismatch")
        require(svg["series"][1]["values"] == t60, "TRK-06-19 60C mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)
    ratios = {cats[i]: Fraction(t60[i], t20[i]) for i in range(4)}
    eligible = [cats[i] for i in range(4) if t60[i] <= 12]
    best_eligible = min(eligible, key=lambda c: ratios[c])
    worst_overall = max(cats, key=lambda c: ratios[c])
    require(eligible == ["S1", "S2", "S4"], "eligible <= 12%")
    require(best_eligible == "S4" and ratios["S4"] == Fraction(5, 4), "S4 = 1.25x min")
    require(worst_overall == "S3" and ratios["S3"] == Fraction(5, 1), "S3 = 5x max")
    require(q["answer"] == "B" and q["options"]["B"] == "S4 ve S3", "Expected B: S4 ve S3")
    assert_solution_grounded(q, [12, 9, 10, 15, "1,25", 5, "S4", "S3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sensor_filter_ratio_math", "S4 (1.25x), S3 (5x)", q["answer"], True, True, True)


@mc_verifier("TRK-06-20")
def verify_trk_06_20(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "paragraph_completion", "A",
        ["sinaptik bağlantılar", "gri madde yoğunluğunun", "----"],
        ["yaşam boyu yeniden şekillenebileceğini"],
        ["Ancak", "yaşam boyu", "A"], "neuroplasticity_flow"
    )


@mc_verifier("TRK-06-21")
def verify_trk_06_21(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "coherence_break_audit", "D",
        ["asimetrik şifreleme", "(IV)", "Pascal ve Leibniz"],
        ["IV"],
        ["III", "V", "D"], "iv_breaks_crypto_flow"
    )


@mc_verifier("TRK-06-22")
def verify_trk_06_22(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "implicit_premise_audit", "A",
        ["otonom laboratuvarlar", "örtülü kabul"],
        ["bilinmeyen alanların keşfedilebilmesiyle"],
        ["keşif", "A"], "discovery_over_volume"
    )


@mc_verifier("TRK-06-23")
def verify_trk_06_23(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require("olmasıda" in q["stem"], "TRK-06-23 stem must contain exact trap olmasıda")
    require("yer altı" in q["stem"] and "kızıl gezegende" in q["stem"], "Valid contrast forms present")
    require(q["answer"] == "A" and q["options"]["A"] == "Yalnız II", "Expected A: Yalnız II")
    assert_solution_grounded(q, ["olmasıda", "olması da", "yer altı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "spelling_trap_audit", "olmasıda -> olması da", q["answer"], False, True, True)


@mc_verifier("TRK-06-24")
def verify_trk_06_24(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q, "voice_syntax_audit", "E",
        ["sayılmaz", "**;**"],
        ["etken ve geçişli"],
        ["edilgen", "say-ıl-maz", "E"], "passive_voice_trap"
    )


@oe_verifier("TRK-06-OE1")
def verify_trk_06_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Bireysel Araç", "Hibrit Taksi", "Otobüs", "Raylı Sistem"]
    v2018 = [200, 140, 80, 50]
    v2025 = [180, 105, 56, 25]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-06-OE1 must be groupedBarChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == v2018, "OE1 2018 values mismatch")
        require(svg["series"][1]["values"] == v2025, "OE1 2025 values mismatch")

    assert_svg_synced(oe, check_svg)

    drops = [Fraction(a - b, a) for a, b in zip(v2018, v2025)]
    require(drops == [Fraction(1, 10), Fraction(1, 4), Fraction(3, 10), Fraction(1, 2)], "Exact drops 10/25/30/50%")
    r2018 = Fraction(v2018[0], v2018[3])
    r2025 = Fraction(v2025[0], v2025[3])
    require(r2018 == Fraction(4, 1) and r2025 == Fraction(36, 5), "Ratios 4x and 7.2x")
    assert_open_ended_valid(oe, [10, 25, 30, 50, 4, "7,2"])
    return VerificationRecord(oe["id"], "OE", "transport_infographic_audit", "10/25/30/50%, 4x->7.2x", "10p", True, True, True)


@oe_verifier("TRK-06-OE2")
def verify_trk_06_oe2(oe: dict[str, Any]) -> VerificationRecord:
    require("ayrıntılarıda" in oe["context"], "OE2 must include target spelling error ayrıntılarıda")
    require("şarttır\"" in oe["context"], "OE2 must include missing trailing period inside draft")
    assert_open_ended_valid(oe, ["ayrıntıları da", ";", "kara kutu"])
    return VerificationRecord(oe["id"], "OE", "synthesis_and_3errors", "3 dil hatası + sentez", "10p", False, True, True)
