"""Strict independent Python verifiers for Sayısal Odaklı TYT Türkçe Tema 04.

Theme: TRK-04 (Yardımcı Düşünce, Deneysel Çelişki ve Eleştirel Okuma)
Every single MC question (TRK-04-01 .. TRK-04-18) and Open-Ended scenario
(TRK-04-OE1) has a dedicated non-tautological verifier that:
1. Executes exact numeric/ratio/percentage checks using fractions.Fraction.
2. Validates DAG causal structure (confounder, mediator, collider, path reachability).
3. Verifies Simpson's paradox subgroup vs aggregate weights and clinical table totals.
4. Enforces TDK spelling/punctuation trap isolation, 5 unique options, solution
   grounding, and exact svgSpec synchronization.
"""

from __future__ import annotations

from collections import Counter, defaultdict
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
    return VerificationRecord(q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True)


@mc_verifier("TRK-04-01")
def verify_trk_04_01(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "neg_stem_scope_shift",
        "C",
        ["değinilmemiştir", "araştırmaları sürdürülmektedir", "soğuk zincir"],
        ["küresel ölçekte tamamen ortadan kaldırdığına"],
        ["tamamen ortadan"],
        ["laboratuvar araştırmalarının", "C"],
        "lnp_scope_shift",
    )


@mc_verifier("TRK-04-02")
def verify_trk_04_02(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "correlation_fallacy_audit",
        "A",
        ["r = 0{,}84", "pozitif korelasyon", "güneş gözlüğü"],
        ["Korelasyonu nedensellik sanmak", "mevsimsel sıcaklık"],
        ["Korelasyonu nedensellik sanmak"],
        ["0{,}84", "karıştırıcı değişken", "A"],
        "corr_vs_caus_r084",
    )


@mc_verifier("TRK-04-03")
def verify_trk_04_03(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "survivorship_bias_audit",
        "E",
        ["üslerine sağlam dönebilen", "batarya kontrol kartı", "kanat uçlarında"],
        ["Üsse dönemeyen", "ölümcül arıza noktası"],
        ["Üsse dönemeyen"],
        ["hayatta kalma yanlılığı", "survivorship bias", "E"],
        "drone_survivor_bias",
    )


@mc_verifier("TRK-04-04")
def verify_trk_04_04(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "supporting_evidence_control",
        "B",
        ["yaprak alanı indeksi (LAI)", "en güçlü biçimde destekler"],
        ["Aynı sayıda ağaca sahip", "öğle yüzey sıcaklığının", "4{,}2"],
        ["Aynı sayıda ağaca sahip"],
        ["4{,}2", "B"],
        "controlled_lai_support",
    )


@mc_verifier("TRK-04-05")
def verify_trk_04_05(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Kontrol", "Formül X", "Formül Y", "Formül Z"]
    v25 = [30, 60, 48, 55]
    v55 = [20, 42, 60, 44]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-04-05 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-04-05 categories mismatch")
        require(svg["series"][0]["values"] == v25, "TRK-04-05 25C series mismatch")
        require(svg["series"][1]["values"] == v55, "TRK-04-05 55C series mismatch")
        require(svg["maxY"] >= max(v25 + v55), "TRK-04-05 maxY clips bars")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Exact Fraction verification of every option A..E
    require(Fraction(v55[2], v25[0] - 10) == Fraction(3, 1), "A check: 60/20 = 3")
    require(Fraction(v55[2], v55[0]) == Fraction(3, 1), "A check: Y/Kontrol at 55C = 3")
    require(Fraction(v25[1] - v25[0], v25[0]) == Fraction(1, 1), "B check: X +100% over Kontrol at 25C")
    contrib_z = v55[3] - v55[0]
    contrib_x = v55[1] - v55[0]
    require(contrib_z - contrib_x == 2 and contrib_z == 24 and contrib_x == 22, "C check: Z-X=2")

    abs_drops = {cats[i]: v25[i] - v55[i] for i in range(4) if v55[i] < v25[i]}
    rel_drops = {cats[i]: Fraction(v25[i] - v55[i], v25[i]) for i in range(4) if v55[i] < v25[i]}
    require(abs_drops == {"Kontrol": 10, "Formül X": 18, "Formül Z": 11}, "Exact abs drops")
    require(rel_drops == {"Kontrol": Fraction(1, 3), "Formül X": Fraction(3, 10), "Formül Z": Fraction(1, 5)}, "Exact rel drops")
    worst_abs = max(abs_drops, key=lambda c: abs_drops[c])
    worst_rel = max(rel_drops, key=lambda c: rel_drops[c])
    require(worst_abs == "Formül X" and worst_rel == "Kontrol", "Abs vs rel contradiction check")

    gainers = [cats[i] for i in range(4) if v55[i] > v25[i]]
    require(gainers == ["Formül Y"] and Fraction(v55[2] - v25[2], v25[2]) == Fraction(1, 4), "E check: Y +25%")

    require(q["answer"] == "D" and "oransal kaybı en yüksek" in q["options"]["D"] and "Formül X" in q["options"]["D"], "D mismatch")
    assert_solution_grounded(q, [60, 20, 3, 24, 22, 10, 18, 11, "33{,}3", 30, 25, "Kontrol"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bar_abs_vs_rel_drop_math", "K=33.3% > X=30% > Z=20%", q["answer"], True, True, True)


@mc_verifier("TRK-04-06")
def verify_trk_04_06(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "refuting_evidence_audit",
        "A",
        ["halüsinasyon", "parametre sayısı", "en doğrudan biçimde çürütür"],
        ["8$ katına", "%14'ten yalnızca %12'ye", "%2'nin altına"],
        ["%2'nin altına"],
        ["8", "14", "12", "2", "RAG", "A"],
        "rag_refutes_scale_only",
    )


@mc_verifier("TRK-04-07")
def verify_trk_04_07(q: dict[str, Any]) -> VerificationRecord:
    cats = ["2019", "2020", "2021", "2022", "2023", "2024"]
    ev = [100, 115, 132, 148, 164, 180]
    fault = [100, 112, 124, 136, 110, 96]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-04-07 must be lineChart")
        require(svg["categories"] == cats, "TRK-04-07 categories mismatch")
        require(svg["series"][0]["values"] == ev, "TRK-04-07 EV series mismatch")
        require(svg["series"][1]["values"] == fault, "TRK-04-07 fault series mismatch")
        require(svg["minY"] <= min(ev + fault) and svg["maxY"] >= max(ev + fault), "TRK-04-07 y-bounds clip")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Check A..D false, E true via exact arithmetic
    ev_early = Fraction(ev[3] - ev[0], ev[0])
    fl_early = Fraction(fault[3] - fault[0], fault[0])
    require(ev_early == Fraction(48, 100) and fl_early == Fraction(36, 100) and fl_early < ev_early, "A false")
    require(fault[5] - fault[0] == -4, "B false: -4% not +4%")
    ev_late_steps = [ev[i + 1] - ev[i] for i in range(2, 5)]
    require(ev_late_steps == [16, 16, 16], "C false: constant +16/yr")
    gap_2023 = ev[4] - fault[4]
    gap_2024 = ev[5] - fault[5]
    require(gap_2023 == 54 and gap_2024 == 84 and gap_2023 < gap_2024, "D false")
    ev_post = ev[5] - ev[3]
    fl_post = fault[5] - fault[3]
    require(ev_post == 32 and fl_post == -40 and fault[5] == 96, "E true: +32 vs -40 -> 96")

    require(q["answer"] == "E" and "32$ puan" in q["options"]["E"] and "40$ puan" in q["options"]["E"] and "96" in q["options"]["E"], "E check")
    assert_solution_grounded(q, [48, 36, 16, 54, 84, 32, 40, 96])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_break_causality_math", "+32 vs -40 -> 96", q["answer"], True, True, True)


@mc_verifier("TRK-04-08")
def verify_trk_04_08(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "C" and q["options"]["C"] == "III", "TRK-04-08 expected C (III)")
    stem = q["stem"]
    require("gözardı" in stem, "Stem must contain target spelling trap gözardı")
    # Confirm trap is strictly inside sentence (III)
    after_iii = stem.split("(III)")[1]
    sent_iii = after_iii.split("(IV)")[0]
    require("gözardı" in sent_iii, "gözardı must live in sentence III")
    require(stem.count("gözardı") == 1, "gözardı must occur exactly once")
    for valid_form in ("ön yargı", "fark etmekte", "TÜBİTAK'ta", "yurt dışındaki", "iş birliği", "Hiçbir", "ya da", "tek başına", "her şeyden"):
        require(valid_form in stem, f"Expected valid TDK contrast form {valid_form!r}")
    assert_solution_grounded(q, ["gözardı", "göz ardı", "ön yargı", "iş birliği", "TÜBİTAK'ta"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tdk_spelling_isolation", "gözardı -> göz ardı", q["answer"], False, True, True)


@mc_verifier("TRK-04-09")
def verify_trk_04_09(q: dict[str, Any]) -> VerificationRecord:
    N_pos, N_neg = 200, 200
    tbl = q.get("table", {})
    rows = tbl.get("rows", [])
    require(len(rows) == 4, "TRK-04-09 table must have 4 rows")
    parsed = {r[0]: (int(r[1]), int(r[2]), int(r[3])) for r in rows}
    require(
        parsed == {
            "Kit A": (180, 20, 15),
            "Kit B": (190, 50, 10),
            "Kit C": (160, 10, 30),
            "Kit D": (170, 30, 20),
        },
        "TRK-04-09 table values mismatch",
    )
    assert_unique_options(q)

    metrics = {}
    for kit, (tp, fp, _t) in parsed.items():
        fn = N_pos - tp
        tn = N_neg - fp
        metrics[kit] = {
            "sens": Fraction(tp, N_pos),
            "spec": Fraction(tn, N_neg),
            "fpr": Fraction(fp, N_neg),
            "ppv": Fraction(tp, tp + fp),
            "total": tp + tn,
            "fn": fn,
            "tn": tn,
        }

    # A true
    require(max(metrics, key=lambda k: metrics[k]["sens"]) == "Kit B" and metrics["Kit B"]["sens"] == Fraction(19, 20), "A sens")
    require(max(metrics, key=lambda k: metrics[k]["fpr"]) == "Kit B" and metrics["Kit B"]["fpr"] == Fraction(1, 4), "A fpr")
    # B false: ranked totals
    ranked = sorted(metrics.items(), key=lambda kv: kv[1]["total"], reverse=True)
    require([k for k, _ in ranked[:2]] == ["Kit A", "Kit C"], "Second highest must be Kit C")
    require(metrics["Kit A"]["total"] == 360 and metrics["Kit C"]["total"] == 350 and metrics["Kit B"]["total"] == 340 and metrics["Kit D"]["total"] == 340, "Totals check")
    # C true
    require(max(metrics, key=lambda k: metrics[k]["ppv"]) == "Kit C", "C ppv max")
    # D true
    require(metrics["Kit A"]["sens"] == metrics["Kit A"]["spec"] and metrics["Kit D"]["sens"] == metrics["Kit D"]["spec"], "D equal")
    # E true
    require(metrics["Kit C"]["fn"] == 40 and metrics["Kit B"]["fn"] == 10, "E fn counts")

    require(q["answer"] == "B" and "ikinci sıradaki kit Kit B'dir" in q["options"]["B"], "B mismatch")
    assert_solution_grounded(q, [360, 350, 340, 180, 150, 190, 170, 95, 25, "94{,}1", "79{,}2"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "diagnostic_table_math", "A=360, C=350, B=340", q["answer"], False, True, True)


@mc_verifier("TRK-04-10")
def verify_trk_04_10(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "neg_stem_unmentioned_scope",
        "D",
        ["geçiş (transit)", "Radyal hız", "iletim spektroskopisi", "çıkarılamaz"],
        ["tamamında", "su buharı", "kesin olarak doğrulanmıştır"],
        ["su buharı"],
        ["tamamında", "su buharı", "D"],
        "exoplanet_scope_trap",
    )


@mc_verifier("TRK-04-11")
def verify_trk_04_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dual_text_synthesis",
        "A",
        ["Metin I:", "Metin II:", "dar konak özgüllüğü", "kesinlikle söylenebilir"],
        ["dar konak özgüllüğü", "darboğaz"],
        ["darboğaz"],
        ["Metin I", "Metin II", "dar konak özgüllüğü", "A"],
        "phage_specificity_shift",
    )


@mc_verifier("TRK-04-12")
def verify_trk_04_12(q: dict[str, Any]) -> VerificationRecord:
    expected_nodes = {"S", "X", "M", "Y", "G", "C"}
    expected_edges = {
        ("S", "X", "+"),
        ("S", "Y", "-"),
        ("X", "M", "+"),
        ("M", "Y", "-"),
        ("Y", "C", "+"),
        ("G", "C", "+"),
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "TRK-04-12 must be dagGraph")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == expected_nodes, f"DAG nodes mismatch: {node_ids}")
        edges = {(e["from"], e["to"], e["weight"]) for e in svg["edges"]}
        require(edges == expected_edges, f"DAG edges mismatch: {edges}")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Structural graph analysis: confounder, mediator, collider, direct edges
    parents: dict[str, set[str]] = defaultdict(set)
    children: dict[str, set[str]] = defaultdict(set)
    for u, v, _w in expected_edges:
        children[u].add(v)
        parents[v].add(u)

    # Verify acyclicity via topological sort
    indeg = Counter({n: len(parents[n]) for n in expected_nodes})
    queue = [n for n in expected_nodes if indeg[n] == 0]
    order = []
    while queue:
        cur = queue.pop()
        order.append(cur)
        for nxt in children[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    require(len(order) == len(expected_nodes), "DAG contains a cycle!")

    # Confounder of (X, Y): S -> X and S -> Y
    confounders = [n for n in expected_nodes if "X" in children[n] and "Y" in children[n]]
    require(confounders == ["S"], f"Expected single confounder S, got {confounders}")
    # Mediator on X -> ... -> Y: M
    mediators = [n for n in children["X"] if "Y" in children[n]]
    require(mediators == ["M"], f"Expected single mediator M, got {mediators}")
    # No direct edge X -> Y
    require("Y" not in children["X"], "Unexpected direct edge X->Y")
    # Collider between Y and G: C has parents {Y, G}
    require(parents["C"] == {"Y", "G"}, f"Expected collider parents {{Y, G}}, got {parents['C']}")

    require(q["answer"] == "D" and "üçü birlikte sabit tutulmalıdır" in q["options"]["D"], "D mismatch")
    assert_solution_grounded(q, ["Gelir Düzeyi", "Uyku", "Acil Yatış", "aşırı kontrol", "seçim yanlılığı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_causal_structure", "conf=S, med=M, coll=C", q["answer"], True, True, True)


@mc_verifier("TRK-04-13")
def verify_trk_04_13(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "implicit_premise_rebuttal",
        "B",
        ["örtülü varsayım", "en güçlü zayıflatan", "4$ şeritten $8$ şeride"],
        ["%4 artarken", "raylı sistemi", "bireysel araca"],
        ["raylı sistemi"],
        ["uyarılmış talep", "%4", "B"],
        "induced_demand_premise",
    )


@mc_verifier("TRK-04-14")
def verify_trk_04_14(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Hafif Vaka", "Ağır Vaka", "Toplam"]
    rate_k = [90, 60, 66]
    rate_y = [85, 50, 78]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-04-14 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-04-14 categories mismatch")
        require(svg["series"][0]["values"] == rate_k, "TRK-04-14 Yontem K mismatch")
        require(svg["series"][1]["values"] == rate_y, "TRK-04-14 Yontem Y mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    # Exact Simpson's paradox check with subgroup sample weights
    k_mild = Fraction(36, 40)
    k_sev = Fraction(96, 160)
    k_tot = Fraction(36 + 96, 40 + 160)

    y_mild = Fraction(136, 160)
    y_sev = Fraction(20, 40)
    y_tot = Fraction(136 + 20, 160 + 40)

    require(k_mild * 100 == rate_k[0] and k_sev * 100 == rate_k[1] and k_tot * 100 == rate_k[2], "K fractions mismatch")
    require(y_mild * 100 == rate_y[0] and y_sev * 100 == rate_y[1] and y_tot * 100 == rate_y[2], "Y fractions mismatch")
    # Paradox holds strictly
    require(k_mild > y_mild and k_sev > y_sev and k_tot < y_tot, "Simpson paradox condition violated")
    # Equal-weight averages (refutes E)
    eq_k = (k_mild + k_sev) / 2
    eq_y = (y_mild + y_sev) / 2
    require(eq_k == Fraction(75, 100) and eq_y == Fraction(675, 1000) and eq_k > eq_y, "E refutation mismatch")

    require(q["answer"] == "C" and "12$ puan önde" in q["options"]["C"], "C check")
    assert_solution_grounded(q, [36, 96, 132, 136, 20, 156, 66, 78, 12, 75, "67{,}5"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "simpson_paradox_math", "K:90/60->66 < Y:85/50->78", q["answer"], True, True, True)


@mc_verifier("TRK-04-15")
def verify_trk_04_15(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "goodhart_law_neg_audit",
        "E",
        ["Goodhart yasası", "kesinlikle çıkarılamaz"],
        ["her koşulda bozulmadan temsil ettiğini güvence altına alır"],
        ["her koşulda bozulmadan"],
        ["Goodhart", "temsil gücünü", "E"],
        "goodhart_metric_gaming",
    )


@mc_verifier("TRK-04-16")
def verify_trk_04_16(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "confounded_experiment_audit",
        "A",
        ["Düzenek 1", "Düzenek 2", "pH", "sıcaklık", "besin çözeltisi"],
        ["sabit tutulmaması", "yalnızca ışık oranının"],
        ["yalnızca ışık oranının"],
        ["kontrol değişkenleri", "sıcaklık", "pH", "%35", "A"],
        "five_confounders_led",
    )


@mc_verifier("TRK-04-17")
def verify_trk_04_17(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    stem = q["stem"]
    require(";" in stem and "kübitler," in stem, "First sentence semicolon + comma present")
    require("bozduğu" in stem and "korumak" in stem, "Verbals bozduğu and korumak present")
    require(": aktif yalıtım ve hata düzeltme kodları." in stem, "Exact lowercase non-sentence after colon")
    require(q["answer"] == "D" and q["options"]["D"] == "I ve II", "TRK-04-17 expected D: I ve II")
    assert_solution_grounded(q, ["noktalı virgül", "sıfat-fiil", "isim-fiil", "özne", "küçük harf"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "punctuation_verbal_audit", "I ve II (colon lowercase)", q["answer"], False, True, True)


@mc_verifier("TRK-04-18")
def verify_trk_04_18(q: dict[str, Any]) -> VerificationRecord:
    tbl = q.get("table", {})
    rows = tbl.get("rows", [])
    require(len(rows) == 3, "TRK-04-18 table must have 3 rows")
    parsed = {r[0]: (int(r[1]), int(r[2]), int(r[3])) for r in rows}
    require(
        parsed == {
            "Kentsel Hastane": (800, 768, 16),
            "Kırsal Klinik": (200, 152, 32),
            "Toplam (Genel)": (1000, 920, 48),
        },
        "TRK-04-18 table values mismatch",
    )
    assert_unique_options(q)

    u_n, u_ok, u_fn = parsed["Kentsel Hastane"]
    r_n, r_ok, r_fn = parsed["Kırsal Klinik"]
    t_n, t_ok, t_fn = parsed["Toplam (Genel)"]
    require(u_n + r_n == t_n and u_ok + r_ok == t_ok and u_fn + r_fn == t_fn, "Table row sums mismatch")

    u_fp = u_n - u_ok - u_fn
    r_fp = r_n - r_ok - r_fn
    t_fp = t_n - t_ok - t_fn
    require(u_fp == 16 and r_fp == 16 and t_fp == 32, "FP counts 16/16/32")

    # A: Rural share of patients = 20%, rural share of FN = 2/3
    require(Fraction(r_n, t_n) == Fraction(1, 5) and Fraction(r_fn, t_fn) == Fraction(2, 3), "A check")
    # B (FALSE): Total error rate ratio = 24% / 4% = 6, NOT 4
    u_err_rate = Fraction(u_fp + u_fn, u_n)
    r_err_rate = Fraction(r_fp + r_fn, r_n)
    require(u_err_rate == Fraction(1, 25) and r_err_rate == Fraction(6, 25) and r_err_rate / u_err_rate == 6, "B false: 6x not 4x")
    # C: Equal FP counts, FP rate ratio = 8% / 2% = 4
    u_fpr = Fraction(u_fp, u_n)
    r_fpr = Fraction(r_fp, r_n)
    require(u_fp == r_fp == 16 and r_fpr / u_fpr == 4, "C check: 4x")
    # D: Overall acc 92%, urban acc 96%, rural acc 76%
    require(Fraction(t_ok, t_n) == Fraction(92, 100) and Fraction(u_ok, u_n) == Fraction(96, 100) and Fraction(r_ok, r_n) == Fraction(76, 100), "D check")
    # E: FN rate ratio = 16% / 2% = 8
    require(Fraction(r_fn, r_n) / Fraction(u_fn, u_n) == 8, "E check: 8x")

    require(q["answer"] == "B" and "4$ katıdır" in q["options"]["B"], "B check")
    assert_solution_grounded(q, [16, 32, 48, 24, 4, 6, 8, 92, 76, "66{,}7"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "algorithmic_fairness_math", "err 24%/4%=6x (not 4x)", q["answer"], False, True, True)


@oe_verifier("TRK-04-OE1")
def verify_trk_04_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Hafta 1", "Hafta 2", "Hafta 3", "Hafta 4"]
    mem_a = [90, 81, 60, 54]
    mem_b = [75, 78, 81, 84]
    ctrl = [40, 40, 38, 38]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-04-OE1 must be lineChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == mem_a, "OE1 Membran A mismatch")
        require(svg["series"][1]["values"] == mem_b, "OE1 Membran B mismatch")
        require(svg["series"][2]["values"] == ctrl, "OE1 Kontrol mismatch")

    assert_svg_synced(oe, check_svg)

    # Exact math cross-checks
    da = mem_a[-1] - mem_a[0]
    db = mem_b[-1] - mem_b[0]
    dc = ctrl[-1] - ctrl[0]
    require(da == -36 and db == 9 and dc == -2, "Abs deltas -36, +9, -2")
    pa = Fraction(da, mem_a[0])
    pb = Fraction(db, mem_b[0])
    pc = Fraction(dc, ctrl[0])
    require(pa == Fraction(-2, 5) and pb == Fraction(3, 25) and pc == Fraction(-1, 20), "Rel deltas -40%, +12%, -5%")
    require(pa / pc == 8, "Membran A relative loss is 8x Kontrol")

    avg_a = Fraction(sum(mem_a), len(mem_a))
    avg_b = Fraction(sum(mem_b), len(mem_b))
    avg_c = Fraction(sum(ctrl), len(ctrl))
    require(avg_a == Fraction(285, 4) and avg_b == Fraction(159, 2) and avg_c == Fraction(39, 1), "Means 71.25, 79.5, 39")

    # Language error check inside OE1 context
    require("performansıda" in oe["context"], "OE1 must include target spelling error performansıda")
    require("düşmüştür\"" in oe["context"], "OE1 must include missing trailing period inside draft")
    require(", ancak" in oe["context"], "OE1 must include comma-before-ancak punctuation trap")

    assert_open_ended_valid(
        oe,
        ["-36", "-%40", "71,25", "+9", "+%12", "79,5", "-2", "-%5", "39", "8 kat", "performansı da", ";", "akış hızı"],
    )
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution must be >= 220 chars")
    return VerificationRecord(oe["id"], "OE", "filtration_line_and_3errors", "-40%/+12%/-5%, 3 dil", "12p", True, True, True)
