"""Strict independent Python verifiers for TYT Türkçe Tema 03 (TRK-03).

Theme: Bilimsel Paragraf: Ana Düşünce, Amaç ve Örtük Varsayım.
Every MC question (TRK-03-01 .. TRK-03-18) and the ODSGM open-ended scenario
(TRK-03-OE1) has an independent, non-tautological verifier that checks:
1. Exact numerical/Fraction ratios, means, slopes, and thresholds on charts/tables/text.
2. Core verbal invariants (stem tokens, correct option invariants, distractor exclusions).
3. Unique A..E options, zero em dashes, strict svgSpec sync, and solution grounding.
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
    forbidden_in_correct_opt: list[str],
    distractor_checks: dict[str, list[str]],
    must_in_solution: list[Any],
    summary_label: str,
) -> VerificationRecord:
    assert_unique_options(q)
    require(
        q["answer"] == expected_answer,
        f"{q['id']}: expected answer {expected_answer}, got {q['answer']}",
    )
    for tok in must_in_stem:
        require(tok in q["stem"], f"{q['id']}: stem missing token {tok!r}")
    correct_text = q["options"][expected_answer]
    for tok in must_in_correct_opt:
        require(tok in correct_text, f"{q['id']}: correct option missing {tok!r}")
    for tok in forbidden_in_correct_opt:
        require(tok not in correct_text, f"{q['id']}: correct option contains forbidden {tok!r}")
    for dk, toks in distractor_checks.items():
        require(dk != expected_answer, f"{q['id']}: distractor check targets answer key {dk}")
        for tok in toks:
            require(tok in q["options"][dk], f"{q['id']}: distractor {dk} missing {tok!r}")
    require(len(q.get("trapNote", "").strip()) >= 25, f"{q['id']}: trapNote too short")
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(
        q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True
    )


@mc_verifier("TRK-03-01")
def verify_trk_03_01(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "main_idea_selection",
        "C",
        ["seçilim baskısı", "yaratmaz", "dirençli suşlar", "asıl vurgulanmak istenen"],
        ["yanlış veya gereksiz kullanımı", "zaten var olan dirençli", "baskınlaşmasına"],
        ["imkânsız", "bilinçli", "tek kaynağı"],
        {"A": ["doğrudan değiştirerek"], "D": ["bilinçli biçimde"], "E": ["tek kaynağı"]},
        ["seçilim baskısı", "C", "A", "D", "E"],
        "antibiyotik_secilim",
    )


@mc_verifier("TRK-03-02")
def verify_trk_03_02(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "title_coverage_audit",
        "A",
        ["Derin öğrenme", "kısayol öğrenmesi", "yüksek test doğruluğu", "en uygun başlık"],
        ["Kısayol Öğrenmesi", "Doğruluk Yanılsaması"],
        ["Tarihsel", "Mutlak Üstünlüğü", "Maliyet"],
        {"B": ["Tarihsel"], "C": ["Mutlak Üstünlüğü"], "E": ["Eksiksiz Kanıtlaması"]},
        ["kısayol öğrenmesi", "A", "C", "E"],
        "kisayol_baslik",
    )


@mc_verifier("TRK-03-03")
def verify_trk_03_03(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "author_purpose_audit",
        "E",
        ["kalıcı olarak siler", "elektrolit", "iç direncinin", "yazılma amacı"],
        ["teknik yanılgıyı", "elektrokimyasal", "düzelterek"],
        ["eleştirmek", "şarj kuralları", "sınırlandırmayı"],
        {"A": ["eleştirmek"], "B": ["şarj kuralları"], "C": ["Katı hâl"], "D": ["sınırlandırmayı"]},
        ["elektrolit", "iç direnç", "E"],
        "batarya_yanilgi_duzeltme",
    )


@mc_verifier("TRK-03-04")
def verify_trk_03_04(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "implicit_premise_bridge",
        "B",
        ["biyobelirteç", "ölüm oranları", "beş yıl", "örtük olarak varsayması"],
        ["ölüm riskini azaltan", "etkili ve erişilebilir", "müdahalenin"],
        ["daha düşük maliyet", "yalnızca kalıtsal", "sıfır yanlış pozitif"],
        {"A": ["maliyetle"], "C": ["yalnızca kalıtsal"], "D": ["sıfır yanlış pozitif"]},
        ["tedavi", "müdahale", "B", "D"],
        "erken_teshis_tedavi",
    )


@mc_verifier("TRK-03-05")
def verify_trk_03_05(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Model A", "Model B", "Model C", "Model D"]
    internal = [88, 76, 82, 64]
    external = [66, 72, 41, 60]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-03-05 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-03-05 categories mismatch")
        require(len(svg["series"]) == 2, "TRK-03-05 requires 2 series")
        require(svg["series"][0]["values"] == internal, "TRK-03-05 internal values mismatch")
        require(svg["series"][1]["values"] == external, "TRK-03-05 external values mismatch")
        require(svg["maxY"] == 100 and svg["stepY"] == 20, "TRK-03-05 Y scale mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    abs_drops = [a - b for a, b in zip(internal, external)]
    rel_drops = [Fraction(a - b, a) for a, b in zip(internal, external)]
    require(abs_drops == [22, 4, 41, 4], f"Unexpected abs drops: {abs_drops}")
    require(rel_drops[0] == Fraction(1, 4), "Model A rel drop must be 1/4")
    require(rel_drops[1] == Fraction(1, 19), "Model B rel drop must be 1/19")
    require(rel_drops[2] == Fraction(1, 2), "Model C rel drop must be 1/2")
    require(rel_drops[3] == Fraction(1, 16), "Model D rel drop must be 1/16")
    require(max(rel_drops) == rel_drops[2], "Model C must have max rel drop")
    require(rel_drops[1] != rel_drops[3], "Model B and D rel drops must differ")
    require(cats[external.index(max(external))] == "Model B", "Model B must lead external")
    require(cats[internal.index(max(internal))] == "Model A", "Model A must lead internal")

    mean_in = Fraction(sum(internal), 4)
    mean_ex = Fraction(sum(external), 4)
    mean_diff = mean_in - mean_ex
    require(mean_in == Fraction(155, 2) and mean_ex == Fraction(239, 4), "Means check failed")
    require(mean_diff == Fraction(71, 4), "Mean diff 17.75 check failed")

    # Option checks
    require(q["answer"] == "D", f"TRK-03-05 expected D, got {q['answer']}")
    require("%50" in q["options"]["D"] and "Model C" in q["options"]["D"] and "Model B" in q["options"]["D"], "D content")
    require("62,5" in q["options"]["A"] and "15" in q["options"]["A"], "A wrong mean distractor")
    require("tek model Model D" in q["options"]["B"], "B uniqueness trap")
    require("Model A" in q["options"]["C"] and "liderliğini" in q["options"]["C"], "C leader trap")
    require("eşittir" in q["options"]["E"], "E equal rel loss trap")
    require(len(q.get("trapNote", "").strip()) >= 25, "TRK-03-05 trapNote too short")

    assert_solution_grounded(q, [88, 76, 82, 64, 66, 72, 41, 60, "59,75", "77,5", "17,75", 50, 25])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "grouped_bar_ratio_audit", "C=-50%, B=72 max, d=17.75", q["answer"], True, True, True
    )


@mc_verifier("TRK-03-06")
def verify_trk_03_06(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "question_answer_match",
        "A",
        ["Kuantum bilgisayarların", "eşevresini yitirmesi", "dekoherans", "sorulardan hangisine"],
        ["gerçekçidir", "tamamen geçersiz", "mühendislik"],
        ["hangi yılda", "kodlama", "elektrik tüketimi", "takvime"],
        {"B": ["hangi yılda"], "C": ["kafes tabanlı"], "D": ["elektrik tüketimi"], "E": ["takvime"]},
        ["dekoherans", "kademeli", "A"],
        "kuantum_soru_eslestirme",
    )


@mc_verifier("TRK-03-07")
def verify_trk_03_07(q: dict[str, Any]) -> VerificationRecord:
    # Verify numerical equivalence phrasing: 32% ≈ 1/3 within 2 percentage points
    diff = abs(Fraction(32, 100) - Fraction(1, 3))
    require(diff == Fraction(1, 75) and diff < Fraction(2, 100), "32% must approximate 1/3")
    return _verify_text_mc(
        q,
        "implicit_causality_audit",
        "C",
        ["%32", "üçte bir", "örtük varsayım"],
        ["ortak stres etkeninden değil", "doğrudan uyku eksikliğinden"],
        ["polisomnografi", "sıfıra yakın", "yalnızca gece"],
        {"A": ["polisomnografi"], "B": ["yalnızca gece"], "D": ["programlama dilini"], "E": ["sıfıra yakın"]},
        ["%32", "korelasyon", "karıştırıcı", "C"],
        "uyku_nedensellik",
    )


@mc_verifier("TRK-03-08")
def verify_trk_03_08(q: dict[str, Any]) -> VerificationRecord:
    cats = ["0. sa", "4. sa", "8. sa", "12. sa"]
    pol = [80, 36, 20, 16]
    gra = [60, 58, 56, 54]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-03-08 must be lineChart")
        require(svg["categories"] == cats, "TRK-03-08 categories mismatch")
        require(svg["series"][0]["values"] == pol, "TRK-03-08 Polimer mismatch")
        require(svg["series"][1]["values"] == gra, "TRK-03-08 Grafen mismatch")
        require(svg["minY"] == 0 and svg["maxY"] == 100, "TRK-03-08 Y bounds mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    pol_loss_abs = pol[0] - pol[-1]
    gra_loss_abs = gra[0] - gra[-1]
    pol_loss_rel = Fraction(pol_loss_abs, pol[0])
    gra_loss_rel = Fraction(gra_loss_abs, gra[0])
    pol_step_drops = [pol[i] - pol[i + 1] for i in range(3)]
    require(pol_loss_abs == 64 and pol_loss_rel == Fraction(4, 5), "Polimer loss 80%")
    require(gra_loss_abs == 6 and gra_loss_rel == Fraction(1, 10), "Grafen loss 10%")
    require(pol_loss_rel / gra_loss_rel == 8, "Loss ratio 8x")
    require(pol_step_drops == [44, 16, 4], f"Unexpected step drops {pol_step_drops}")
    require(pol[0] > gra[0] and pol[1] < gra[1], "Must cross between 0h and 4h")
    require(gra[-1] * 2 > gra[0], "Grafen at 12h > half initial")

    require(q["answer"] == "E", f"TRK-03-08 expected E, got {q['answer']}")
    require("%10" in q["options"]["E"] and "0. ile 4." in q["options"]["E"], "E numeric tokens")
    require("her ölçüm" in q["options"]["A"], "A monotonic lead trap")
    require("oransal olarak birbirine eşittir" in q["options"]["B"], "B equal pct trap")
    require("8. ile 12." in q["options"]["C"], "C steepest drop interval trap")
    require("yarısının altına" in q["options"]["D"], "D half threshold trap")
    require(len(q.get("trapNote", "").strip()) >= 25, "TRK-03-08 trapNote too short")

    assert_solution_grounded(q, [80, 36, 20, 16, 60, 58, 56, 54, 64, 80, 10, 44, 16, 4, 30])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "line_chart_fouling_audit", "Pol -80%, Gra -10%, cross 0-4h", q["answer"], True, True, True
    )


@mc_verifier("TRK-03-09")
def verify_trk_03_09(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dual_nuance_purpose_audit",
        "B",
        ["mutlak yıkımı", "düşük şiddetli", "Bununla birlikte", "temel amacı"],
        ["ikili rolünü", "tek yönlü", "mutlaklaştırıcı", "düzeltmek"],
        ["bütün ağaç", "yasaklanması", "daha verimli"],
        {"A": ["bütün ağaç"], "C": ["tamamen yasaklanması"], "D": ["daha verimli"], "E": ["tüm ekoloji"]},
        ["mutlak yıkım", "bununla birlikte", "B"],
        "yangin_ikili_rol",
    )


@mc_verifier("TRK-03-10")
def verify_trk_03_10(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table", {})
    rows = tbl.get("rows", [])
    require(len(rows) == 2, "TRK-03-10 table must have 2 rows")
    parsed = {r[0]: tuple(int(x) for x in r[1:]) for r in rows}
    require(
        parsed == {"18-45 Yaş": (184, 16, 176, 24), "65+ Yaş": (140, 60, 192, 8)},
        f"TRK-03-10 table mismatch: {parsed}",
    )

    tp1, fn1, tn1, fp1 = parsed["18-45 Yaş"]
    tp2, fn2, tn2, fp2 = parsed["65+ Yaş"]
    require(tp1 + fn1 == 200 and tn1 + fp1 == 200, "Group 1 counts must sum to 200 each")
    require(tp2 + fn2 == 200 and tn2 + fp2 == 200, "Group 2 counts must sum to 200 each")

    overall_acc = Fraction(tp1 + tn1 + tp2 + tn2, 800)
    acc1 = Fraction(tp1 + tn1, 400)
    acc2 = Fraction(tp2 + tn2, 400)
    spec1 = Fraction(tn1, 200)
    spec2 = Fraction(tn2, 200)
    fnr1 = Fraction(fn1, 200)
    fnr2 = Fraction(fn2, 200)
    fnr_ratio = fnr2 / fnr1

    require(overall_acc == Fraction(865, 1000), "Overall accuracy must be 86.5%")
    require(acc1 == Fraction(9, 10) and acc2 == Fraction(83, 100), "Subgroup accuracies 90% and 83%")
    require(spec1 == Fraction(88, 100) and spec2 == Fraction(96, 100) and spec1 < spec2, "Specificity check")
    require(fnr1 == Fraction(8, 100) and fnr2 == Fraction(30, 100), "FNR 8% and 30%")
    require(fnr_ratio == Fraction(15, 4), "FNR ratio must be 3.75x")
    require(fn1 + fn2 == 76 and fp1 + fp2 == 32 and 76 > 32, "Total FN > FP check")
    require(fp2 < fn2, "65+ FP=8 < FN=60 check")

    assert_unique_options(q)
    require(q["answer"] == "D", f"TRK-03-10 expected D, got {q['answer']}")
    require("homojen" in q["options"]["D"] and "%30" in q["options"]["D"] and "3,75" in q["options"]["D"], "D check")
    require(len(q.get("trapNote", "").strip()) >= 25, "TRK-03-10 trapNote too short")
    assert_solution_grounded(q, ["86,5", "692", "800", 8, 30, "3,75", 90, 88, 96, 76, 32])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "clinical_subgroup_table_math", "FNR 30%/8%=3.75x", q["answer"], False, True, True
    )


@mc_verifier("TRK-03-11")
def verify_trk_03_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dual_text_synthesis",
        "A",
        ["Metin I:", "Metin II:", "bedenlenmiş hareket", "istatistiksel bağlam", "en kapsamlı ana düşünce"],
        ["İstatistiksel dil", "nedensel akıl yürütme", "etkileşime dayalı"],
        ["hiçbirine doğru", "bütünüyle metin içi", "tümüyle ortadan kalkar"],
        {"B": ["hiçbirine"], "C": ["bütünüyle metin içi"], "D": ["tümüyle ortadan kalkar"], "E": ["bütünüyle yoksundur"]},
        ["Metin I", "Metin II", "yalnızca", "A"],
        "llm_embodied_synthesis",
    )


@mc_verifier("TRK-03-12")
def verify_trk_03_12(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "confounder_refutation_audit",
        "C",
        ["%28", "doğrudan azaltmaktadır", "örtük varsayımı", "zayıflatan"],
        ["dengeli beslenme", "egzersiz", "erken tarama", "hesaba katılmaması"],
        ["markalarını", "depolama iş yükünü", "hiçbir işe yaramadığı"],
        {"A": ["markalarını"], "B": ["depolama"], "D": ["travma"], "E": ["hiçbir işe yaramadığı"]},
        ["%28", "karıştırıcı", "sağlıklı kullanıcı", "C"],
        "vitamin_karistirici",
    )


@mc_verifier("TRK-03-13")
def verify_trk_03_13(q: dict[str, Any]) -> VerificationRecord:
    p_ai = Fraction(18, 100)
    p_h = Fraction(82, 100)
    require(p_ai + p_h == 1, "Accident shares must sum to 100%")
    # Verify boundary: r_ai < r_h <=> s_ai > p_ai = 0.18
    for s_pct in (5, 10, 17, 18, 19, 50):
        s = Fraction(s_pct, 100)
        r_ai = p_ai / s
        r_h = p_h / (1 - s)
        require((r_ai < r_h) == (s > p_ai), f"Threshold invariant violated at s={s}")
    example_ratio = (p_ai / Fraction(5, 100)) / (p_h / Fraction(95, 100))
    require(round(float(example_ratio), 2) == 4.17, f"Expected 4.17x, got {float(example_ratio)}")

    return _verify_text_mc(
        q,
        "base_rate_threshold_math",
        "B",
        ["%82", "%18", "örtük öncül"],
        ["toplam sürüş mesafesindeki payının", "%18", "yüksek olduğu"],
        ["trafik ışıklarının", "egzoz emisyonu"],
        {"A": ["trafik ışıklarının"], "C": ["park alanlarında"], "D": ["egzoz"], "E": ["silindiği"]},
        ["0,18", "0,82", "4,17", "B"],
        "otonom_taban_orani",
    )


@mc_verifier("TRK-03-14")
def verify_trk_03_14(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "science_comm_framing_audit",
        "D",
        ["Kansere Kesin Çare", "ihtiyat ifadelerini", "güveni aşındırmaktadır"],
        ["abartılı başlıklar", "kanıt düzeyini gizleyerek", "güvene zarar verir"],
        ["hiçbir değer taşımaz", "anlamsız ve belirsiz", "yayımlanmamalıdır"],
        {"A": ["hiçbir değer taşımaz"], "B": ["anlamsız ve belirsiz"], "C": ["hiçbir araştırma haberine"], "E": ["yayımlanmamalıdır"]},
        ["ihtiyat", "güven", "D", "C"],
        "populer_bilim_baslik",
    )


@mc_verifier("TRK-03-15")
def verify_trk_03_15(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Deney I", "Deney II", "Deney III", "Deney IV"]
    pre = [90, 84, 72, 60]
    peer = [60, 42, 66, 54]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-03-15 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-03-15 cats mismatch")
        require(svg["series"][0]["values"] == pre, "TRK-03-15 preprint mismatch")
        require(svg["series"][1]["values"] == peer, "TRK-03-15 peer mismatch")
        require(svg["maxY"] == 100 and svg["stepY"] == 20, "TRK-03-15 Y scale mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    mean_pre = Fraction(sum(pre), 4)
    mean_peer = Fraction(sum(peer), 4)
    require(mean_pre == Fraction(153, 2) and mean_peer == Fraction(111, 2), "Means 76.5 and 55.5")
    require(mean_pre - mean_peer == 21, "Mean drop 21pp")

    abs_drops = [a - b for a, b in zip(pre, peer)]
    rel_drops = [Fraction(a - b, a) for a, b in zip(pre, peer)]
    require(abs_drops == [30, 42, 6, 6], f"Abs drops mismatch: {abs_drops}")
    require(rel_drops == [Fraction(1, 3), Fraction(1, 2), Fraction(1, 12), Fraction(1, 10)], "Rel drops mismatch")
    require(cats[pre.index(max(pre))] == "Deney I", "Preprint leader Deney I")
    require(cats[peer.index(max(peer))] == "Deney III", "Peer leader Deney III")
    require(abs_drops[1] == max(abs_drops) and rel_drops[1] == max(rel_drops), "Deney II max abs & rel")
    require(rel_drops[2] < rel_drops[3], "Deney III rel < Deney IV rel")
    below_25 = [cats[i] for i in range(4) if rel_drops[i] < Fraction(1, 4)]
    require(below_25 == ["Deney III", "Deney IV"], f"Expected III & IV below 25%, got {below_25}")

    require(q["answer"] == "E", f"TRK-03-15 expected E, got {q['answer']}")
    require("tamamında" in q["options"]["E"] and "%25" in q["options"]["E"], "E universal claim check")
    require(len(q.get("trapNote", "").strip()) >= 25, "TRK-03-15 trapNote too short")
    assert_solution_grounded(q, ["76,5", "55,5", 21, 30, 42, 6, 50, "8,3", 10, "Deney III", "Deney IV"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "peer_review_svg_math", "III=8.3%, IV=10% < 25%", q["answer"], True, True, True
    )


@mc_verifier("TRK-03-16")
def verify_trk_03_16(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "falsifiability_implicit_norm",
        "A",
        ["çürütebilecek somut gözlem", "kendini doğrulayan", "örtük ölçütü"],
        ["yanlışlanabileceğinin", "önceden ve açık", "belirlenmiş olması"],
        ["tam puan", "sürekli daraltılması", "oy birliğiyle", "ticari"],
        {"B": ["tam puan"], "C": ["daraltılması"], "D": ["oy birliğiyle"], "E": ["ticari"]},
        ["yanlışlanabilirlik", "A", "B", "C"],
        "popper_yanlislanabilirlik",
    )


@mc_verifier("TRK-03-17")
def verify_trk_03_17(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "unanswered_question_audit",
        "B",
        ["Mikroplastiklerin", "kohort", "1 mikrometreden", "doz-yanıt eğrisiyle", "cevabı yoktur"],
        ["hangi organlarda", "kaç yıl içinde", "parçalanıp atıldığına"],
        ["tek başına hastalık kanıtı", "nanoplastik", "doz-yanıt"],
        {"A": ["hastalık kanıtı"], "C": ["eksik gösterebildiğine"], "D": ["sınama araçlarını"], "E": ["erken panik"]},
        ["kohort", "doz-yanıt", "B"],
        "mikroplastik_cevapsiz_soru",
    )


@mc_verifier("TRK-03-18")
def verify_trk_03_18(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "shared_false_dichotomy_audit",
        "C",
        ["1. Konuşmacı:", "2. Konuşmacı:", "zıt sonuçlara", "ortak olarak göz ardı"],
        ["tek aktörlü", "hibrit iş birliği", "dışlanmıştır"],
        ["hızının yetersiz", "hemfikirdir", "işlevsizleştiğini"],
        {"A": ["yetersiz"], "B": ["hemfikirdir"], "D": ["işlevsizleştiğini"], "E": ["açıkça reddetmektedir"]},
        ["hibrit", "ikiliğine", "C"],
        "panel_ortak_varsayim",
    )


@oe_verifier("TRK-03-OE1")
def verify_trk_03_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["2021", "2022", "2023", "2024", "2025"]
    ma = [70, 76, 82, 86, 90]
    mb = [50, 52, 54, 58, 60]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-03-OE1 must be lineChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == ma, "OE1 Merkez A mismatch")
        require(svg["series"][1]["values"] == mb, "OE1 Merkez B mismatch")
        require(svg["minY"] == 40 and svg["maxY"] == 100 and svg["stepY"] == 15, "OE1 scale mismatch")

    assert_svg_synced(oe, check_svg)

    gain_a = ma[-1] - ma[0]
    gain_b = mb[-1] - mb[0]
    rel_a = Fraction(gain_a, ma[0])
    rel_b = Fraction(gain_b, mb[0])
    gap_2021 = ma[0] - mb[0]
    gap_2025 = ma[-1] - mb[-1]
    gap_gain = gap_2025 - gap_2021
    gap_rel = Fraction(gap_gain, gap_2021)

    require(gain_a == 20 and gain_b == 10, "Absolute gains must be 20 and 10")
    require(rel_a == Fraction(2, 7) and round(float(rel_a) * 100, 1) == 28.6, "Merkez A 28.6%")
    require(rel_b == Fraction(1, 5) and rel_b * 100 == 20, "Merkez B 20%")
    require(gap_2021 == 20 and gap_2025 == 30 and gap_gain == 10 and gap_rel == Fraction(1, 2), "Gap 20->30 (+50%)")
    require("tüm hastanelerde standart" in oe["context"], "Context must state overgeneralized claim")
    require("yazılım güncellemesinin başarısıdır" in oe["context"], "Context must state unverified causal claim")
    require(len(oe["parts"]) == 4 and oe["totalPoints"] == 12, "OE1 must be 4 parts, 12 pts")
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution >= 220 chars")

    assert_open_ended_valid(oe, [20, "28,6", 10, 30, 50, 60, "donanım", "kontrol"])
    return VerificationRecord(
        oe["id"], "OE", "ai_diagnosis_trend_audit", "A+20(28.6%), B+10(20%), gap+50%", "12p", True, True, True
    )
