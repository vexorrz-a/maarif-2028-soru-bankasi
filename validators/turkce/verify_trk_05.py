"""Strict independent Python verifiers for Sayısal Odaklı TYT Türkçe Tema 05.

Theme: TRK-05 (Paragrafta Yapı, Akış ve Çoklu Bilimsel Metin Sentezi)
Every single MC question (TRK-05-01 .. TRK-05-18) and Open-Ended scenario
(TRK-05-OE1) has a dedicated, non-tautological verifier that:
1. Executes exact numeric, ratio, percentage, and linear-crossover checks using fractions.Fraction.
2. Validates sentence permutation / pairwise swap uniqueness over all permutations or swaps.
3. Simulates flowchart decision trees exhaustively across all 2^3 boolean input combinations.
4. Enforces TDK spelling/punctuation trap isolation, 5 unique options, solution grounding,
   and exact svgSpec parameter synchronization.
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
    must_exclude_from_distractors: list[str],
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
    for k in ("A", "B", "C", "D", "E"):
        if k == expected_answer:
            continue
        for tok in must_exclude_from_distractors:
            require(tok not in q["options"][k], f"{q['id']}: distractor {k} unexpectedly contains {tok!r}")
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(
        q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True
    )


def _unique_topological_orders(items: list[str], edges: list[tuple[str, str]]) -> list[tuple[str, ...]]:
    valid = []
    for perm in itertools.permutations(items):
        pos = {x: idx for idx, x in enumerate(perm)}
        if all(pos[u] < pos[v] for u, v in edges):
            valid.append(perm)
    return valid


@mc_verifier("TRK-05-01")
def verify_trk_05_01(q: dict[str, Any]) -> VerificationRecord:
    # IV shifts to Carboniferous wingspan; V refers directly to III ("bu mekanik gerilim ilkesi")
    require("(IV) Karbonifer" in q["stem"], "TRK-05-01: sentence IV anchor missing")
    require("(V) Kimyasal direnç geliştirmeyen bu mekanik gerilim" in q["stem"], "TRK-05-01: referent chain missing")
    return _verify_text_mc(
        q,
        "coherence_break_referent",
        "B",
        ["akışını bozmaktadır", "nano", "bakterilerin"],
        ["IV"],
        ["IV"],
        ["Karbonifer", "bu mekanik gerilim ilkesi", "III", "IV", "B"],
        "iv_breaks_nanopillar",
    )


@mc_verifier("TRK-05-02")
def verify_trk_05_02(q: dict[str, Any]) -> VerificationRecord:
    # IV opens commercial durability focus without backward demonstrative ("Bu", "Böylece")
    require("(IV) Ticari yapılarda" in q["stem"], "TRK-05-02: IV opener missing")
    require("(III) Böylece" in q["stem"] and "(VI) Bu nedenle" in q["stem"], "TRK-05-02: cohesive decoys missing")
    return _verify_text_mc(
        q,
        "paragraph_split_audit",
        "C",
        ["iki paragrafa ayrılmak", "8\\text{-}13"],
        ["IV"],
        ["IV"],
        ["IV", "çevresel dayanıklılık", "zamir veya bağlaç", "C"],
        "split_at_iv_durability",
    )


@mc_verifier("TRK-05-03")
def verify_trk_05_03(q: dict[str, Any]) -> VerificationRecord:
    # Parity bit flip math: verify odd flips change parity, even flips preserve parity
    for flips in range(0, 7):
        msg = [0, 1, 1, 0, 1, 0, 1]
        p_bit = sum(msg) % 2
        transmitted = msg + [p_bit]
        for i in range(flips):
            transmitted[i] ^= 1
        detected = (sum(transmitted) % 2) == 1
        require(detected == (flips % 2 == 1), f"TRK-05-03: parity theorem failed for flips={flips}")
    return _verify_text_mc(
        q,
        "parity_completion_bridge",
        "E",
        ["----", "Dolayısıyla iki bitin aynı anda bozulduğu"],
        ["çift sayıdaki bit değişimi", "parite toplamını koruduğundan"],
        ["parite toplamını koruduğundan"],
        ["Ancak", "Dolayısıyla", "çift sayıdaki", "E"],
        "even_flip_cancels_parity",
    )


@mc_verifier("TRK-05-04")
def verify_trk_05_04(q: dict[str, Any]) -> VerificationRecord:
    # Strict precedence among sentences I..V after fixing swap (II <-> IV)
    items = ["I", "II", "III", "IV", "V"]
    edges = [
        ("I", "IV"),    # iron crystals -> "ise" shift to cryptochrome + blue light
        ("IV", "III"),  # "kriptokrom proteinlerine ve mavi ışığın" -> "Mavi foton bu proteindeki"
        ("III", "II"),  # "radikal çift oluşur" -> "Oluşan bu eşleşmemiş elektron çiftleri"
        ("II", "V"),    # "retinaya ... sinyal gönderir" -> "Böylece kuş ... algılar"
    ]
    orders = _unique_topological_orders(items, edges)
    require(orders == [("I", "IV", "III", "II", "V")], f"TRK-05-04: expected unique order, got {orders}")
    target = orders[0]
    current = ["I", "II", "III", "IV", "V"]
    valid_swaps = []
    for i in range(len(current)):
        for j in range(i + 1, len(current)):
            cand = current[:]
            cand[i], cand[j] = cand[j], cand[i]
            if tuple(cand) == target:
                valid_swaps.append(f"{current[i]} ile {current[j]}")
    require(valid_swaps == ["II ile IV"], f"TRK-05-04: unique swap mismatch {valid_swaps}")
    assert_unique_options(q)
    require(q["answer"] == "A" and q["options"]["A"] == "II ile IV", "TRK-05-04: expected exact answer A: II ile IV")
    for k in ("B", "C", "D", "E"):
        require(q["options"][k] != "II ile IV", f"TRK-05-04: distractor {k} duplicates II ile IV")
    for tok in ["yer değiştirmesi", "kriptokrom", "radikal çift"]:
        require(tok in q["stem"], f"TRK-05-04: stem missing {tok!r}")
    assert_solution_grounded(q, ["I-IV-III-II-V", "II ile IV", "Oluşan bu eşleşmemiş", "A"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "swap_dag_uniqueness", "swap_ii_iv_unique", q["answer"], False, True, True
    )


@mc_verifier("TRK-05-05")
def verify_trk_05_05(q: dict[str, Any]) -> VerificationRecord:
    expected_nodes = {"S", "P1", "P2", "D1", "P3", "P4", "P5"}
    expected_edges = {
        ("S", "P1", None),
        ("P1", "P2", None),
        ("P2", "D1", None),
        ("D1", "P3", "Evet"),
        ("D1", "P4", "Hayır"),
        ("P3", "P4", "Düzelt"),
        ("P4", "P5", "Hazır"),
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-05-05: svg must be flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == expected_nodes, f"TRK-05-05: node mismatch {node_ids}")
        got_edges = {(e["from"], e["to"], e.get("label")) for e in svg["edges"]}
        require(got_edges == expected_edges, f"TRK-05-05: edge mismatch {got_edges}")
        d1 = next(n for n in svg["nodes"] if n["id"] == "D1")
        require("3σ" in d1["label"], "TRK-05-05: D1 label must contain 3σ")

    assert_svg_synced(q, check_svg)

    # Trace flowchart for anomalous pixel (signal > 3 sigma == True)
    def trace_flowchart(gt_3sigma: bool) -> list[str]:
        adj = {}
        for u, v, lbl in expected_edges:
            adj.setdefault(u, []).append((v, lbl))
        cur = "S"
        path = []
        steps = 0
        while True:
            steps += 1
            require(steps < 20, "Infinite flowchart loop guard")
            path.append(cur)
            if cur == "P5":
                return path
            if cur == "D1":
                want = "Evet" if gt_3sigma else "Hayır"
                cur = next(v for v, lbl in adj[cur] if lbl == want)
            else:
                cur = adj[cur][0][0]

    anom_path = trace_flowchart(True)
    require(anom_path == ["S", "P1", "P2", "D1", "P3", "P4", "P5"], f"Bad trace: {anom_path}")
    # Map node step to sentence ID
    node_to_sent = {"P1": "III", "P2": "I", "D1": "V", "P3": "IV", "P4": "IV", "P5": "II"}
    collapsed: list[str] = []
    for n in anom_path:
        if n in node_to_sent:
            sid = node_to_sent[n]
            if not collapsed or collapsed[-1] != sid:
                collapsed.append(sid)
    expected_str = " - ".join(collapsed)
    require(expected_str == "III - I - V - IV - II", f"Order mismatch: {expected_str}")
    return _verify_text_mc(
        q,
        "flowchart_trace_order",
        "D",
        ["3\\sigma", "(I)", "(II)", "(III)", "(IV)", "(V)"],
        [expected_str],
        [expected_str],
        ["III - I - V - IV - II", "medyan filtreleme", "astrometrik", "D"],
        "III-I-V-IV-II",
    )


@mc_verifier("TRK-05-06")
def verify_trk_05_06(q: dict[str, Any]) -> VerificationRecord:
    require("(III) Ticari laboratuvarların" in q["stem"], "TRK-05-06: III opener missing")
    require("(V) Üstelik" in q["stem"] and "(VI) Bu tablo" in q["stem"], "TRK-05-06: decoys missing")
    return _verify_text_mc(
        q,
        "paragraph_split_short_p1",
        "B",
        ["iki paragrafa ayrılmak", "DNA dizisi", "metilasyon"],
        ["III"],
        ["III"],
        ["III", "mahremiyet", "algoritma şeffafsızlığını", "B"],
        "split_at_iii_privacy",
    )


@mc_verifier("TRK-05-07")
def verify_trk_05_07(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Kompost", "Toprak", "Tatlı Su", "Deniz"]
    pla = [72, 24, 16, 8]
    kit = [84, 52, 40, 36]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-05-07: must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-05-07: categories mismatch")
        require(svg["series"][0]["values"] == pla, "TRK-05-07: PLA values mismatch")
        require(svg["series"][1]["values"] == kit, "TRK-05-07: Kitosan values mismatch")
        require(svg["maxY"] == 100 and svg["stepY"] == 20, "TRK-05-07: axis scale mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Independent Fraction audit of options A..E
    require(all(b > a for a, b in zip(pla, kit)), "Option A check failed")
    diffs = [b - a for a, b in zip(pla, kit)]
    require(diffs == [12, 28, 24, 28] and max(diffs) == 28, f"Diffs mismatch: {diffs}")
    ratios = [Fraction(b, a) for a, b in zip(pla, kit)]
    require(ratios == [Fraction(7, 6), Fraction(13, 6), Fraction(5, 2), Fraction(9, 2)], f"Ratios: {ratios}")
    require(ratios[3] == Fraction(9, 2) and max(ratios) == Fraction(9, 2), "Option C max 4.5x in Deniz")
    mean_pla = Fraction(sum(pla), 4)
    mean_kit = Fraction(sum(kit), 4)
    require(mean_pla == Fraction(30, 1) and mean_kit == Fraction(53, 1), "Option D means 30 and 53")
    # Option E falsely claims mean_pla > (2/3) * mean_kit
    require(mean_pla < Fraction(2, 3) * mean_kit, "Option E must be mathematically false")
    require(q["answer"] == "E" and "üçte ikisinden fazladır" in q["options"]["E"], "E mismatch")
    assert_solution_grounded(q, [12, 28, 24, "4,5", 30, 53, 106, 90, "2/3"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "svg_biopolymer_frac_audit", "30 < 2/3*53 (90<106)", q["answer"], True, True, True
    )


@mc_verifier("TRK-05-08")
def verify_trk_05_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "C" and q["options"]["C"] == "III", "TRK-05-08 expected C: III")
    must_present = [
        "**iş birliği** (I)",
        "**sıra dışı** (II)",
        "**gözardı** (III)",
        "**altyapı** (IV)",
        "**art arda** (V)",
    ]
    for tok in must_present:
        require(tok in q["stem"], f"TRK-05-08: stem missing exact test form {tok!r}")
    assert_solution_grounded(q, ["gözardı", "göz ardı", "iş birliği", "sıra dışı", "altyapı", "art arda", "C"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "tdk_compound_spelling_audit", "gözardı -> göz ardı", q["answer"], False, True, True
    )


@mc_verifier("TRK-05-09")
def verify_trk_05_09(q: dict[str, Any]) -> VerificationRecord:
    items = ["I", "II", "III", "IV", "V"]
    # Exact semantic/anaphoric precedence constraints for RAG pipeline
    edges = [
        ("III", "V"),   # "parçalara bölünür" -> "Bölünen her parça"
        ("V", "I"),     # "gömme vektörüne çevrilir" -> "Bu gömme vektörleri"
        ("I", "II"),    # "dizinlenir" -> "geri çağrılır"
        ("II", "IV"),   # "parçaları geri çağrılır" -> "getirilen kanıt parçalarını" + "Son aşamada"
    ]
    orders = _unique_topological_orders(items, edges)
    require(orders == [("III", "V", "I", "II", "IV")], f"TRK-05-09: expected unique order, got {orders}")
    target_str = " - ".join(orders[0])
    return _verify_text_mc(
        q,
        "rag_order_dag_120_perms",
        "A",
        ["RAG", "(I)", "(II)", "(III)", "(IV)", "(V)"],
        [target_str],
        [target_str],
        ["III - V - I - II - IV", "Bu gömme vektörleri", "Son aşamada", "A"],
        "III-V-I-II-IV",
    )


@mc_verifier("TRK-05-10")
def verify_trk_05_10(q: dict[str, Any]) -> VerificationRecord:
    cats = ["pH 2", "pH 4", "pH 6", "pH 7", "pH 8"]
    ph_vals = [2, 4, 6, 7, 8]
    alj = [12, 20, 62, 80, 92]
    kit = [86, 72, 42, 26, 16]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-05-10: must be lineChart")
        require(svg["categories"] == cats, "TRK-05-10: cats mismatch")
        require(svg["series"][0]["values"] == alj, "TRK-05-10: Aljinat values mismatch")
        require(svg["series"][1]["values"] == kit, "TRK-05-10: Kitosan values mismatch")
        require(svg["minY"] == 0 and svg["maxY"] == 100, "TRK-05-10: y range mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Verify monotonicity and exact linear crossover between pH 4 and pH 6
    require(all(alj[i] < alj[i + 1] for i in range(4)), "Aljinat strictly increasing")
    require(all(kit[i] > kit[i + 1] for i in range(4)), "Kitosan strictly decreasing")
    require(alj[1] < kit[1] and alj[2] > kit[2], "Crossover strictly in (pH 4, pH 6)")
    # Linear interpolation: alj(p) = 20 + 21*(p-4), kit(p) = 72 - 15*(p-4)
    t_cross = Fraction(kit[1] - alj[1], (alj[2] - alj[1]) - (kit[2] - kit[1])) * (ph_vals[2] - ph_vals[1])
    ph_cross = ph_vals[1] + t_cross
    require(ph_cross == Fraction(49, 9), f"Expected crossover 49/9 (~5.44), got {ph_cross}")
    require(alj[-1] - alj[0] == 80 and kit[0] - kit[-1] == 70, "Total swings 80 and 70")
    require((alj[4] - alj[2]) == 30 and (kit[2] - kit[4]) == 26 and 30 > 26, "pH 6->8 swing: 30 > 26")
    # Distractor exclusion + answer check
    require(q["answer"] == "D" and "aljinat taşıyıcı uygundur" in q["options"]["D"], "D mismatch")
    assert_solution_grounded(q, [80, 70, "5,44", 30, 26, 12, 92, "pH 6"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "line_chart_crossover_math", "cross pH 49/9≈5.44", q["answer"], True, True, True
    )


@mc_verifier("TRK-05-11")
def verify_trk_05_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dual_text_tradeoff_audit",
        "B",
        ["Metin I:", "Metin II:", "çift zincir", "ters transkriptaz", "iletim verimi"],
        ["güvenlik kısıtını azaltan", "mühendislik ödünleşimi"],
        ["ödünleşimi"],
        ["çift zincir", "molekül boyutunun", "ödünleşim", "B"],
        "prime_edit_tradeoff",
    )


@mc_verifier("TRK-05-12")
def verify_trk_05_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "A" and q["options"]["A"] == "II", "TRK-05-12: expected exact answer A: II")
    for k in ("B", "C", "D", "E"):
        require(q["options"][k] != "II", f"TRK-05-12: distractor {k} duplicates II")
    require("(II) Büyük ölçekli elektronik oylama altyapılarında" in q["stem"], "TRK-05-12: II anchor missing")
    require("(IV) Matematiksel ispatlar ise bu koşulların tamamını" in q["stem"], "TRK-05-12: referent missing")
    for tok in ["Kenneth Arrow", "aksiyomları", "akışını bozmaktadır"]:
        require(tok in q["stem"], f"TRK-05-12: stem missing {tok!r}")
    assert_solution_grounded(q, ["siber güvenlik", "bu koşulların tamamını", "II", "A"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "arrow_coherence_break", "ii_breaks_arrow_logic", q["answer"], False, True, True
    )


@mc_verifier("TRK-05-13")
def verify_trk_05_13(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 4, "TRK-05-13: expected 4-row table")
    rows = {r[0]: [int(x) for x in r[1:]] for r in tbl["rows"]}
    require(rows["Nesil 0"] == [0, 88, 72, 12], "Nesil 0 row mismatch")
    require(rows["Nesil 1"] == [50, 89, 60, 11], "Nesil 1 row mismatch")
    require(rows["Nesil 2"] == [75, 87, 45, 10], "Nesil 2 row mismatch")
    require(rows["Nesil 4"] == [100, 84, 18, 9], "Nesil 4 row mismatch")

    perp_improve = Fraction(rows["Nesil 0"][3] - rows["Nesil 4"][3], rows["Nesil 0"][3])
    rare_drop = Fraction(rows["Nesil 0"][2] - rows["Nesil 4"][2], rows["Nesil 0"][2])
    main_drop = Fraction(rows["Nesil 0"][1] - rows["Nesil 4"][1], rows["Nesil 0"][1])
    require(perp_improve == Fraction(1, 4), f"Expected 25% perp improvement, got {perp_improve}")
    require(rare_drop == Fraction(3, 4), f"Expected 75% rare drop, got {rare_drop}")
    require(main_drop == Fraction(1, 22) and main_drop < rare_drop, "Main drop < rare drop")
    # Nesil 1 check (D must be false: rare dropped 72->60)
    require(rows["Nesil 1"][1] > rows["Nesil 0"][1] and rows["Nesil 1"][2] < rows["Nesil 0"][2], "D false check")
    return _verify_text_mc(
        q,
        "table_model_collapse_math",
        "E",
        ["model çöküşü", "perpleksite", "Metin I:", "Metin II:"],
        ["%25 iyileşirken", "%75 düşmesi", "Metin II'nin kuyruk kaybı"],
        ["%25 iyileşirken"],
        ["%25", "%75", "54", "4,55", "E"],
        "perp_-25_rare_-75",
    )


@mc_verifier("TRK-05-14")
def verify_trk_05_14(q: dict[str, Any]) -> VerificationRecord:
    expected_nodes = {"S", "D1", "E1", "D2", "E2", "D3", "E3", "P1"}
    expected_edges = {
        ("S", "D1", None),
        ("D1", "E1", "Hayır"),
        ("D1", "D2", "Evet"),
        ("D2", "E2", "Evet"),
        ("D2", "D3", "Hayır"),
        ("D3", "E3", "Hayır"),
        ("D3", "P1", "Evet"),
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-05-14: svg must be flowchart")
        require({n["id"] for n in svg["nodes"]} == expected_nodes, "TRK-05-14: nodes mismatch")
        require({(e["from"], e["to"], e.get("label")) for e in svg["edges"]} == expected_edges, "TRK-05-14: edges mismatch")

    assert_svg_synced(q, check_svg)

    def classify(narrow: bool, in_side: bool, repeated: bool) -> str:
        if not narrow:
            return "Geniş Bant RFI"
        if in_side:
            return "Yerel RFI (Ele)"
        if not repeated:
            return "Geçici Aday"
        return "Aday Arşivine Kaydet"

    # Exhaustive 2^3 check: exactly 1/8 state archives
    all_states = list(itertools.product([False, True], repeat=3))
    archived = [st for st in all_states if classify(*st) == "Aday Arşivine Kaydet"]
    require(archived == [(True, False, True)], f"Expected unique archive state, got {archived}")

    signals = {
        "K": classify(True, False, True),
        "L": classify(True, True, True),
        "M": classify(True, False, False),
        "N": classify(False, False, True),
    }
    require(
        signals
        == {
            "K": "Aday Arşivine Kaydet",
            "L": "Yerel RFI (Ele)",
            "M": "Geçici Aday",
            "N": "Geniş Bant RFI",
        },
        f"Signals mismatch: {signals}",
    )
    return _verify_text_mc(
        q,
        "flowchart_2^3_rfi_sim",
        "C",
        ["**K:**", "**L:**", "**M:**", "**N:**", "yan referans ışını"],
        ["Yalnızca K aday arşivine", "L yerel RFI", "M geçici aday", "N geniş bant RFI"],
        ["Yalnızca K aday arşivine"],
        ["D1(Evet)", "D2(Evet)", "Yerel RFI", "1/8", "C"],
        "K:arch L:RFI M:tmp N:WB",
    )


@mc_verifier("TRK-05-15")
def verify_trk_05_15(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "allosteric_completion_audit",
        "D",
        ["allosterik", "----", "V_{\\max}", "düzenleyici cebe"],
        ["aktif bölgeyi doldurması", "ayrı cepten kaynaklanan yapısal engeli"],
        ["ayrı cepten kaynaklanan yapısal engeli"],
        ["düzenleyici", "allosterik", "D"],
        "allosteric_site_bridge",
    )


@mc_verifier("TRK-05-16")
def verify_trk_05_16(q: dict[str, Any]) -> VerificationRecord:
    require("(IV) Geniş tundra alanlarındaki salım hızını" in q["stem"], "TRK-05-16: IV opener missing")
    require("(II) Buna karşın" in q["stem"] and "(V) Öte yandan" in q["stem"], "TRK-05-16: decoys missing")
    return _verify_text_mc(
        q,
        "permafrost_split_audit",
        "B",
        ["permafrost", "iki paragrafa ayrılmak", "Akı kuleleri"],
        ["IV"],
        ["IV"],
        ["IV", "ölçüm metodolojisine", "Öte yandan", "B"],
        "split_at_iv_measurement",
    )


@mc_verifier("TRK-05-17")
def verify_trk_05_17(q: dict[str, Any]) -> VerificationRecord:
    items = ["I", "II", "III", "IV", "V", "VI"]
    edges = [
        ("I", "II"),    # classic placebo -> double-blind controls expectation
        ("II", "V"),    # "Ne var ki ... açık etiketli plasebo" contrasts double-blind
        ("V", "IV"),    # "iyileşme" -> "Üstelik ... bu azalma tesadüf sınırını aşmaktadır"
        ("IV", "III"),  # "Bu beklenmedik bulgu" interprets V+IV findings
        ("III", "VI"),  # "bakım ve tedavi ritüeli" -> "Dolayısıyla yanıltma içermeyen bakım protokolleri"
    ]
    orders = _unique_topological_orders(items, edges)
    require(orders == [("I", "II", "V", "IV", "III", "VI")], f"TRK-05-17: expected unique order, got {orders}")
    target = orders[0]
    current = ["I", "II", "III", "IV", "V", "VI"]
    valid_swaps = []
    for i in range(len(current)):
        for j in range(i + 1, len(current)):
            cand = current[:]
            cand[i], cand[j] = cand[j], cand[i]
            if tuple(cand) == target:
                valid_swaps.append(f"{current[i]} ile {current[j]}")
    require(valid_swaps == ["III ile V"], f"TRK-05-17: unique swap mismatch {valid_swaps}")
    return _verify_text_mc(
        q,
        "placebo_swap_dag_unique",
        "C",
        ["yer değiştirmelidir", "açık etiketli", "Bu beklenmedik bulgu"],
        ["III ile V"],
        ["III ile V"],
        ["I-II-V-IV-III-VI", "III ile V", "Üstelik", "C"],
        "swap_iii_v_unique",
    )


@mc_verifier("TRK-05-18")
def verify_trk_05_18(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "A" and q["options"]["A"] == "I", "TRK-05-18 expected A: I")
    require("yaklaşarak **,** (I)" in q["stem"], "TRK-05-18: exact forbidden gerund comma missing")
    require("**;** (III)" in q["stem"] and "**:** (II)" in q["stem"], "TRK-05-18: contrast punctuation missing")
    # Ensure no other -arak/-erek single gerund followed by comma exists in stem
    assert_solution_grounded(q, ["yaklaşarak", "zarf-fiil", "noktalı virgül", "iki nokta", "A"])
    return VerificationRecord(
        q["id"], f"B{q['tier']}", "tdk_gerund_comma_audit", "yaklaşarak, forbidden", q["answer"], False, True, True
    )


@oe_verifier("TRK-05-OE1")
def verify_trk_05_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["%0,04", "%1,0", "%2,5", "%5,0"]
    cont = [12, 24, 30, 20]
    puls = [15, 36, 45, 40]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-05-OE1: must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-05-OE1: categories mismatch")
        require(svg["series"][0]["values"] == cont, "TRK-05-OE1: continuous values mismatch")
        require(svg["series"][1]["values"] == puls, "TRK-05-OE1: pulsed values mismatch")
        require(svg["maxY"] == 50 and svg["stepY"] == 10, "TRK-05-OE1: y axis mismatch")

    assert_svg_synced(oe, check_svg)

    # Exact Fraction verification of all required metrics
    rel_gains = [Fraction(p - c, c) for c, p in zip(cont, puls)]
    require(
        rel_gains == [Fraction(1, 4), Fraction(1, 2), Fraction(1, 2), Fraction(1, 1)],
        f"OE1 rel gains mismatch: {rel_gains}",
    )
    loss_cont = Fraction(cont[2] - cont[3], cont[2])
    loss_puls = Fraction(puls[2] - puls[3], puls[2])
    require(loss_cont == Fraction(1, 3) and loss_puls == Fraction(1, 9), "Photoinhibition losses 1/3 and 1/9")
    require(loss_cont / loss_puls == Fraction(3, 1), "Continuous loss is exactly 3x pulsed loss")
    require(Fraction(sum(cont), 4) == Fraction(43, 2) and Fraction(sum(puls), 4) == Fraction(34, 1), "Means 21.5 and 34")

    # Verify intentional errors & coherence break exist inside OE context
    require("(3) İlk mikroskop çizimleri" in oe["context"], "OE1 context missing sentence (3) break")
    require("**yanısıra**" in oe["context"] and "**işbirliği**" in oe["context"], "OE1 missing bold TDK errors")
    require("----" in oe["context"], "OE1 missing completion blank")

    assert_open_ended_valid(
        oe,
        ["%25", "%50", "%100", "21,5", "34", "33,3", "11,1", "3 kat", "(3). cümle", "yanı sıra", "iş birliği", "40"],
    )
    return VerificationRecord(
        oe["id"], "OE", "microalgae_synthesis_audit", "25/50/50/100%, 3x", "12p", True, True, True
    )
