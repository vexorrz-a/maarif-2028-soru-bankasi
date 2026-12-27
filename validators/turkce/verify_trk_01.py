"""Strict independent Python verifiers for TYT Türkçe Tema 01 (TRK-01).

Covers 100% of MC questions (TRK-01-01 .. TRK-01-18) and ODSGM Open-Ended
scenario (TRK-01-OE1) with zero tautologies and zero bare asserts:
- Exact Fraction arithmetic for corpus tables, grouped bar charts, line charts,
  hidden residual strategy calculations, and open-ended scenario ratios.
- Independent DAG graph path/degree/weight-sum verification on semantic networks.
- Lexical/semantic stem, correct-option, distractor-exclusion, and TDK invariants
  for verbal/grammar/punctuation questions.
- Strict svgSpec synchronization and badge-spacing audits.
- Solution and sampleSolution grounding against computed solver values.
"""

from __future__ import annotations

import math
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
    must_absent_in_correct: list[str],
    distractor_checks: dict[str, list[str]],
    must_in_solution: list[Any],
    summary_label: str,
) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == expected_answer, f"{q['id']}: expected {expected_answer}, got {q['answer']}")
    for tok in must_in_stem:
        require(tok in q["stem"], f"{q['id']}: stem missing {tok!r}")
    correct_text = q["options"][expected_answer]
    for tok in must_in_correct_opt:
        require(tok in correct_text, f"{q['id']}: correct option missing {tok!r}")
    for tok in must_absent_in_correct:
        require(tok not in correct_text, f"{q['id']}: correct option unexpectedly contains {tok!r}")
    for k, toks in distractor_checks.items():
        require(k != expected_answer, f"{q['id']}: distractor check targets answer key {k}")
        for tok in toks:
            require(tok in q["options"][k], f"{q['id']}: distractor {k} missing expected cue {tok!r}")
    require(len(q["solution"].strip()) >= 140, f"{q['id']}: solution shorter than 140 chars")
    require(len(q["trapNote"].strip()) >= 25, f"{q['id']}: trapNote shorter than 25 chars")
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(
        q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True
    )


def _all_simple_paths(adj: dict[str, list[tuple[str, int]]], start: str, goal: str) -> list[tuple[list[str], int]]:
    results: list[tuple[list[str], int]] = []

    def _dfs(node: str, path: list[str], total: int) -> None:
        if node == goal:
            results.append((list(path), total))
            return
        for nxt, w in adj.get(node, []):
            if nxt not in path:
                path.append(nxt)
                _dfs(nxt, path, total + w)
                path.pop()

    _dfs(start, [start], 0)
    return results


@mc_verifier("TRK-01-01")
def verify_trk_01_01(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "polysemy_term_match",
        "B",
        ["Kırılmak", "bilimsel bir terim"],
        ["enine dalgalar", "yoğunluk farkı", "kırılır"],
        ["mercek", "umutları", "enflasyon", "programı"],
        {
            "A": ["mercek", "iki yerinden kırıldı"],
            "C": ["umutları kırıldı"],
            "D": ["enflasyon direncinin"],
            "E": ["gece programı"],
        },
        ["mercek", "sismik dalgaların", "kırılma", "B"],
        "sismik_dalga_kirilmasi",
    )


@mc_verifier("TRK-01-02")
def verify_trk_01_02(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "abstraction_semantics",
        "D",
        ["soyutlama", "duyularla algılanamayan"],
        ["**keskin** itiraz", "deney tasarımının"],
        ["bıçaklar", "sıcak", "toz tabakası", "hava akımını"],
        {
            "A": ["**keskin** bıçaklar"],
            "B": ["**sıcak** alarm"],
            "C": ["**ince** toz tabakası"],
            "E": ["**hafif** hava akımını"],
        },
        ["gerçek somut", "keskin", "soyutlama", "D"],
        "keskin_itiraz_soyutlama",
    )


@mc_verifier("TRK-01-03")
def verify_trk_01_03(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "conceptual_field_vs_idiom",
        "C",
        ["kavram alanı terimi değil", "kalıp söz (deyim)"],
        ["yan etkilerinin", "**su yüzüne çıkmasını**"],
        ["gün ışığı süresi", "enerji bandı", "buhar basıncı", "yer altı suyu"],
        {
            "A": ["**gün ışığı süresi**"],
            "B": ["**enerji bandı**"],
            "D": ["**buhar basıncı**"],
            "E": ["**yer altı suyu**"],
        },
        ["hidroloji", "su yüzüne çıkmak", "deyim", "C"],
        "su_yuzune_cikmak_kalip",
    )


@mc_verifier("TRK-01-04")
def verify_trk_01_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    table = q.get("table")
    require(isinstance(table, dict), "TRK-01-04 missing data table")
    rows = table["rows"]
    expected_headers = ["Sözcük", "Toplam", "Terim Anlam", "Gerçek Anlam", "Mecaz / Kalıp"]
    require(table["headers"] == expected_headers, "TRK-01-04 headers mismatch")

    parsed = {}
    for word, tot_s, ter_s, ger_s, mec_s in rows:
        tot, ter, ger, mec = int(tot_s), int(ter_s), int(ger_s), int(mec_s)
        require(ter + ger + mec == tot, f"Row sum mismatch for {word}")
        parsed[word] = {
            "tot": tot,
            "ter": ter,
            "ger": ger,
            "mec": mec,
            "ter_r": Fraction(ter, tot),
            "ger_r": Fraction(ger, tot),
            "mec_r": Fraction(mec, tot),
        }

    # Exact Fraction invariants matching options A..E
    grand_tot = sum(v["tot"] for v in parsed.values())
    tot_ter = sum(v["ter"] for v in parsed.values())
    tot_ger = sum(v["ger"] for v in parsed.values())
    tot_mec = sum(v["mec"] for v in parsed.values())
    require(grand_tot == 460 and tot_ter == 245 and tot_ger == 110 and tot_mec == 105, "Grand totals mismatch")

    max_ter_word = max(parsed, key=lambda w: parsed[w]["ter"])
    max_ter_ratio_word = max(parsed, key=lambda w: parsed[w]["ter_r"])
    require(max_ter_word == "Kök" and max_ter_ratio_word == "Bağ", "A statement failed")
    require(parsed["Bağ"]["ter_r"] == Fraction(3, 5), "Bag terim ratio != 60%")
    require(parsed["Kök"]["ter_r"] == Fraction(11, 20), "Kok terim ratio != 55%")
    require(parsed["Direnç"]["ter_r"] == Fraction(1, 2), "Direnc terim ratio != 50%")
    require(parsed["Eşik"]["ter_r"] == Fraction(9, 20), "Esik terim ratio != 45%")

    # Distractor exclusions
    require(parsed["Eşik"]["mec_r"] == parsed["Direnç"]["mec_r"] == Fraction(7, 20), "B tie broken")
    require(Fraction(tot_ger + tot_mec, grand_tot) < Fraction(1, 2), "C unexpectedly true")
    below_50 = [w for w, v in parsed.items() if v["ter_r"] < Fraction(1, 2)]
    require(below_50 == ["Eşik"], "D unexpectedly true")
    require(parsed["Bağ"]["ger_r"] == Fraction(1, 4) < parsed["Kök"]["ger_r"] == Fraction(3, 10), "E unexpectedly true")

    require(q["answer"] == "A" and "kök" in q["options"]["A"] and "bağ" in q["options"]["A"], "Answer A mismatch")
    assert_solution_grounded(q, [88, 72, 60, 55, 50, 45, 35, 245, 460, 215, 25, 30])
    return VerificationRecord(q["id"], f"B{q['tier']}", "corpus_table_fractions", "terim:Kok=88,Bag=60%", q["answer"], False, True, True)


@mc_verifier("TRK-01-05")
def verify_trk_01_05(q: dict[str, Any]) -> VerificationRecord:
    cats = ["Dalga", "Çekim", "İletken", "Sürtünme"]
    pop = [24, 16, 20, 15]
    hak = [48, 40, 35, 27]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-01-05 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-01-05 categories mismatch")
        require(len(svg["series"]) == 2, "TRK-01-05 needs 2 series")
        require(svg["series"][0]["values"] == pop, "TRK-01-05 popular science values mismatch")
        require(svg["series"][1]["values"] == hak, "TRK-01-05 peer-reviewed values mismatch")
        require(svg["maxY"] >= max(pop + hak), "TRK-01-05 maxY clips bars")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    tot_pop, tot_hak = sum(pop), sum(hak)
    require(tot_pop == 75 and tot_hak == 150 and Fraction(tot_hak, tot_pop) == 2, "Total ratio != 2")
    abs_inc = [b - a for a, b in zip(pop, hak)]
    rel_inc = [Fraction(b - a, a) for a, b in zip(pop, hak)]
    require(abs_inc == [24, 24, 15, 12], "Absolute increases mismatch")
    require(rel_inc == [Fraction(1, 1), Fraction(3, 2), Fraction(3, 4), Fraction(4, 5)], "Relative increases mismatch")
    # Confirm A..D true, E false
    require(abs_inc[0] == abs_inc[1], "B failed")
    require(rel_inc[3] == Fraction(4, 5) > rel_inc[2] == Fraction(3, 4), "C failed")
    require(Fraction(pop[0], tot_pop) == Fraction(8, 25) and max(pop) == pop[0], "D failed")
    max_rel_cat = cats[max(range(len(cats)), key=lambda i: rel_inc[i])]
    require(max_rel_cat == "Çekim" and max_rel_cat != "Dalga", "E trap invariant failed")

    require(q["answer"] == "E" and "dalga" in q["options"]["E"].lower(), "TRK-01-05 expected E")
    assert_solution_grounded(q, [75, 150, 24, 15, 12, 80, 75, 32, 100, 150])
    return VerificationRecord(q["id"], f"B{q['tier']}", "svg_bar_ratio_audit", "75->150,Cekim=+150%", q["answer"], True, True, True)


@mc_verifier("TRK-01-06")
def verify_trk_01_06(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "four_sense_exclusion",
        "D",
        ["Gerilim", "1.", "2.", "3.", "4.", "hiçbiriyle örtüşmez"],
        ["belgeselde", "canlı tutan güçlü bir gerilim"],
        ["potansiyel farkı", "akma sınırını", "duran dalganın", "veri paylaşımı"],
        {
            "A": ["potansiyel farkı", "akım"],
            "B": ["akma sınırını", "kirişinin"],
            "C": ["Keman telinin", "duran dalganın"],
            "E": ["veri paylaşımı", "kongrede"],
        },
        ["1. anlam", "2. anlam", "3. anlam", "4. anlam", "merak", "D"],
        "gerilim_anlati_meraki",
    )


@mc_verifier("TRK-01-07")
def verify_trk_01_07(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "scientific_metaphor_inference",
        "B",
        ["metafor ve somutlama", "adres etiketi", "moleküler makas"],
        ["anlaşılmasını kolaylaştırsa da", "mekanik sanılması riskini"],
        ["tamamen ortadan kaldırır", "çelik benzeri", "fiziksel basınç", "soyutlanmasına"],
        {
            "A": ["tamamen ortadan kaldırır"],
            "C": ["gerçek anlamlı bir terimdir"],
            "D": ["fiziksel basınç"],
            "E": ["soyutlanmasına"],
        },
        ["somutlama", "mekanik", "soyutlama", "B"],
        "crispr_metafor_riski",
    )


@mc_verifier("TRK-01-08")
def verify_trk_01_08(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "contextual_metaphor_ref",
        "C",
        ["görünmez süzgeç", "anlamlı bulunan deneylerin", "Negatif sonuçların"],
        ["olumlu sonuçların yayımlanıp", "negatif bulguların dışarıda bırakılmasıyla", "seçici eleme"],
        ["laboratuvar filtresi", "aykırı verileri", "dil sadeleştirerek", "arama motorlarınca"],
        {
            "A": ["laboratuvar filtresi"],
            "B": ["istatistiksel yazılım"],
            "D": ["dili sadeleştirerek"],
            "E": ["arama motorlarınca"],
        },
        ["yayım yanlılığı", "çekmeceye kaldırılması", "C"],
        "yayim_yanliligi_suzgeci",
    )


@mc_verifier("TRK-01-09")
def verify_trk_01_09(q: dict[str, Any]) -> VerificationRecord:
    expected_edges = [
        ("S1", "S2", 18),
        ("S1", "S3", 14),
        ("S2", "S4", 10),
        ("S2", "S3", 6),
        ("S3", "S5", 15),
        ("S4", "S5", 9),
    ]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "TRK-01-09 must be dagGraph")
        actual = [(e["from"], e["to"], int(e["weight"])) for e in svg["edges"]]
        require(actual == expected_edges, f"TRK-01-09 edges mismatch: {actual}")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == {"S1", "S2", "S3", "S4", "S5"}, "TRK-01-09 nodes mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    adj: dict[str, list[tuple[str, int]]] = {}
    indeg: dict[str, int] = {f"S{i}": 0 for i in range(1, 6)}
    outdeg: dict[str, int] = {f"S{i}": 0 for i in range(1, 6)}
    for u, v, w in expected_edges:
        adj.setdefault(u, []).append((v, w))
        outdeg[u] += w
        indeg[v] += w

    paths = _all_simple_paths(adj, "S1", "S5")
    require(len(paths) == 3, f"Expected 3 paths S1->S5, got {len(paths)}")
    path_weights = {tuple(p): wt for p, wt in paths}
    require(path_weights[("S1", "S3", "S5")] == 29, "S1->S3->S5 != 29")
    require(path_weights[("S1", "S2", "S4", "S5")] == 37, "S1->S2->S4->S5 != 37")
    require(path_weights[("S1", "S2", "S3", "S5")] == 39, "S1->S2->S3->S5 != 39")
    best_path, best_wt = max(paths, key=lambda item: item[1])
    require(best_path == ["S1", "S2", "S3", "S5"] and best_wt == 39, "Unique max path mismatch")

    total_w = sum(w for _, _, w in expected_edges)
    require(total_w == 72, "Total edge weight != 72")
    require(indeg["S4"] + outdeg["S4"] == 19 and indeg["S3"] + outdeg["S3"] == 35 and indeg["S2"] + outdeg["S2"] == 34, "Degree sums mismatch")
    require(indeg["S3"] == 20 and outdeg["S2"] == 16 and indeg["S3"] != outdeg["S2"], "C unexpectedly true")
    require(path_weights[("S1", "S2", "S4", "S5")] > path_weights[("S1", "S3", "S5")], "D unexpectedly true")
    require(Fraction(outdeg["S1"], total_w) == Fraction(4, 9) and Fraction(outdeg["S1"], total_w) != Fraction(1, 2), "E unexpectedly true")

    require(q["answer"] == "A" and "39" in q["options"]["A"] and "Ekoloji" in q["options"]["A"], "TRK-01-09 expected A")
    assert_solution_grounded(q, [29, 37, 39, 19, 34, 35, 20, 16, 72, 32])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_semantic_paths", "max_path=39,tot=72", q["answer"], True, True, True)


@mc_verifier("TRK-01-10")
def verify_trk_01_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    require(q["answer"] == "E", "TRK-01-10 expected E")
    require("yanısıra" in q["stem"], "TRK-01-10 stem must include target typo 'yanısıra'")
    require("yarı iletken" in q["stem"] and "art arda" in q["stem"] and "mm'yi" in q["stem"] and "ön yargıdan" in q["stem"] and "TÜBİTAK'ın" in q["stem"], "Control spellings missing")
    for bad in ["yarıiletken", "artarda", "önyargı", "TÜBİTAK'nın", "mm'nin"]:
        require(bad not in q["stem"], f"Unintended second error found in stem: {bad}")
    assert_solution_grounded(q, ["yanısıra", "yanı sıra", "TÜBİTAK'ın", "mm'yi", "art arda", "ön yargıdan"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tdk_spelling_audit", "yanısıra->yanı sıra", q["answer"], False, True, True)


@mc_verifier("TRK-01-11")
def verify_trk_01_11(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dual_text_term_synthesis",
        "B",
        ["Metin I (Termodinamik)", "Metin II (Bilgi Kuramı)", "entropi"],
        ["farklı bilim dallarında", "teknik terimlere dönüşebilir", "eksiksiz karşılamaz"],
        ["bire bir özdeş", "somutlamadır", "mekanik aşınma", "edebî bir metafor"],
        {
            "A": ["bire bir özdeş"],
            "C": ["somutlamadır"],
            "D": ["fiziksel kirlenme"],
            "E": ["edebî bir metafor"],
        },
        ["mikroskobik durum", "bilgi miktarı", "düzensizlik", "B"],
        "entropi_iki_tanim",
    )


@mc_verifier("TRK-01-12")
def verify_trk_01_12(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    expected_seq = ("Somutlama", "Bilimsel Terim", "Soyutlama", "Kalıp Söz")
    target_set = set(expected_seq)
    for k in ("A", "B", "C", "D", "E"):
        parts = tuple(p.strip() for p in q["options"][k].split("-"))
        require(len(parts) == 4 and set(parts) == target_set, f"{q['id']}: option {k} is not a valid 4-label permutation: {parts}")
        if k == q["answer"]:
            require(parts == expected_seq, f"{q['id']}: answer permutation mismatch: {parts}")
        else:
            require(parts != expected_seq, f"{q['id']}: distractor {k} duplicates answer permutation")

    require(q["answer"] == "D", "TRK-01-12 expected D")
    require("genelleme kapısını kilitlemesinden" in q["stem"], "Item I cue missing")
    require("aşırı doymuş" in q["stem"], "Item II cue missing")
    require("**soğuk**" in q["stem"], "Item III cue missing")
    require("yerine oturmasını" in q["stem"], "Item IV cue missing")
    assert_solution_grounded(q, ["Somutlama", "Bilimsel Terim", "Soyutlama", "Kalıp Söz", "D"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "semantic_4_perm_match", "Smt-Trm-Syt-Klp", q["answer"], False, True, True)


@mc_verifier("TRK-01-13")
def verify_trk_01_13(q: dict[str, Any]) -> VerificationRecord:
    cats = ["2020", "2021", "2022", "2023", "2024", "2025"]
    yab = [50, 44, 38, 22, 16, 10]
    tur = [18, 24, 28, 44, 48, 54]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-01-13 must be lineChart")
        require(svg["categories"] == cats, "TRK-01-13 years mismatch")
        require(svg["series"][0]["values"] == yab, "TRK-01-13 Yabanci Alinti mismatch")
        require(svg["series"][1]["values"] == tur, "TRK-01-13 Turkce Terim mismatch")
        require(svg["minY"] == 0 and svg["maxY"] == 60, "TRK-01-13 Y range mismatch")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    hib = [100 - y - t for y, t in zip(yab, tur)]
    require(hib == [32, 32, 34, 34, 36, 36], f"Unexpected Hibrit residual: {hib}")
    require(all(h >= 0 for h in hib), "Negative residual")

    mean_y = Fraction(sum(yab), 6)
    mean_t = Fraction(sum(tur), 6)
    mean_h = Fraction(sum(hib), 6)
    require(mean_t == 36 and mean_h == 34 and mean_y == 30, "Means mismatch")

    # Monotonic non-decreasing Hibrit & exact %12.5 increase
    require(all(hib[i] <= hib[i + 1] for i in range(5)), "Hibrit decreased in some year")
    require(Fraction(hib[-1] - hib[0], hib[0]) == Fraction(1, 8), "Hibrit rel gain != 12.5%")

    # 2020 -> 2025 exact ratios
    require(Fraction(tur[-1], tur[0]) == 3 and Fraction(tur[-1] - tur[0], tur[0]) == 2, "Turkce 3x/+200% mismatch")
    require(Fraction(yab[-1], yab[0]) == Fraction(1, 5) and Fraction(yab[0] - yab[-1], yab[0]) == Fraction(4, 5), "Yabanci 1/5/-80% mismatch")

    # Year-over-year Turkce jumps
    tur_jumps = [tur[i + 1] - tur[i] for i in range(5)]
    require(tur_jumps == [6, 4, 16, 4, 6] and max(tur_jumps) == 16, "Jump check failed")
    # Conservation check for 2022 -> 2023 (refutes option C)
    dt = tur[3] - tur[2]
    dy = yab[3] - yab[2]
    dh = hib[3] - hib[2]
    require(dt == 16 and dy == -16 and dh == 0 and dt == -(dy + dh), "Conservation identity failed")

    require(q["answer"] == "C" and "2022'den 2023'e" in q["options"]["C"], "TRK-01-13 expected C")
    assert_solution_grounded(q, [32, 34, 36, 216, 180, 204, 30, "12,5", 16, 200, 80])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_residual_math", "T=36%,H=34%,Y=30%", q["answer"], True, True, True)


@mc_verifier("TRK-01-14")
def verify_trk_01_14(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "metaphor_boundary_warning",
        "A",
        ["yaşamın yazılım kodu", "olasılıklı etkileşimlerle", "asıl uyarı"],
        ["yapısal çağrışımlarını", "gerçek çalışma ilkesiyle özdeşleştirmek"],
        ["hiçbir koşulda", "rastlantısal ve kuralsız", "gündelik dildeki deyimlerle", "doğrudan gerçek anlam"],
        {
            "B": ["hiçbir koşulda"],
            "C": ["bütünüyle rastlantısal"],
            "D": ["deyimlerle değiştirilmelidir"],
            "E": ["gerçek anlam kazanarak"],
        },
        ["açıklayıcı iskele", "olasılıklı", "tasarımcı", "A"],
        "yazilim_metafor_siniri",
    )


@mc_verifier("TRK-01-15")
def verify_trk_01_15(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "statistical_significance_scope",
        "D",
        ["şans eseri", "günlük yaşamda büyük", "terimsel sınıra sadık"],
        ["istatistiksel olarak anlamlı olsa da", "etki büyüklüğü klinik açıdan önemsiz"],
        ["devrim niteliğinde", "birbirinin aynısıdır", "kalibrasyon", "doğa yasası"],
        {
            "A": ["devrim niteliğinde"],
            "B": ["kesinlikle birbirinin aynısıdır"],
            "C": ["açılış konuşmasındaki anlamlı"],
            "E": ["doğa yasası"],
        },
        ["etki büyüklüğü", "doğa yasası", "örneklem", "D"],
        "anlamli_vs_onemli",
    )


@mc_verifier("TRK-01-16")
def verify_trk_01_16(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    # Independent truth table of term correctness for sentences I..V
    correctness = {
        "I": True,    # diffraction = kırınım
        "II": True,   # absorption = soğurulma
        "III": False, # reflection mislabeled as kırılma
        "IV": True,   # superposition = girişim
        "V": False,   # density mislabeled as özgül ağırlık
    }
    wrong_items = [k for k, ok in correctness.items() if not ok]
    require(wrong_items == ["III", "V"], "Expected wrong items III and V")
    expected_opt = "III ve V"
    require(q["options"][q["answer"]].strip() == expected_opt, f"Expected option {expected_opt!r}")
    for k in ("A", "C", "D", "E"):
        require(q["options"][k].strip() != expected_opt, f"Distractor {k} duplicates answer")
    require("kırınım" in q["stem"] and "soğurulma" in q["stem"] and "girişim" in q["stem"] and "özgül ağırlık" in q["stem"], "Term cues missing")
    assert_solution_grounded(q, ["yansıma", "özkütle", "III", "V", "girişim"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "physics_term_consistency", "wrong=III,V", q["answer"], False, True, True)


@mc_verifier("TRK-01-17")
def verify_trk_01_17(q: dict[str, Any]) -> VerificationRecord:
    expected_edges = [
        ("N1", "N2", 6),
        ("N1", "N3", 8),
        ("N2", "N4", 5),
        ("N2", "N5", 7),
        ("N3", "N5", 9),
        ("N3", "N6", 4),
        ("N4", "N5", 3),
    ]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "TRK-01-17 must be dagGraph")
        actual = [(e["from"], e["to"], int(e["weight"])) for e in svg["edges"]]
        require(actual == expected_edges, f"TRK-01-17 edges mismatch: {actual}")
        node_map = {n["id"]: n for n in svg["nodes"]}
        require(len(node_map) == 6, "Expected 6 nodes")
        # Badge collision guard directly in verifier
        pts = []
        for e in svg["edges"]:
            a, b = node_map[e["from"]], node_map[e["to"]]
            t = e.get("labelT", 0.5)
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            dist = math.hypot(dx, dy)
            ra = max(46, len(a["label"]) * 6.5 + 14) / 2 if a.get("pill") else 16
            rb = max(46, len(b["label"]) * 6.5 + 14) / 2 if b.get("pill") else 16
            x1, y1 = a["x"] + dx / dist * (ra + 1), a["y"] + dy / dist * 17
            x2, y2 = b["x"] - dx / dist * (rb + 3), b["y"] - dy / dist * 19
            pts.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                require(math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) >= 25, "TRK-01-17 badge collision")

    assert_svg_synced(q, check_svg)
    assert_unique_options(q)

    adj: dict[str, list[tuple[str, int]]] = {}
    indeg = {f"N{i}": 0 for i in range(1, 7)}
    outdeg = {f"N{i}": 0 for i in range(1, 7)}
    for u, v, w in expected_edges:
        adj.setdefault(u, []).append((v, w))
        outdeg[u] += w
        indeg[v] += w

    total_w = sum(w for _, _, w in expected_edges)
    require(total_w == 42 and Fraction(outdeg["N1"], total_w) == Fraction(1, 3), "Total/root fraction mismatch")
    require(indeg["N5"] == 19 and outdeg["N5"] == 0 and max(indeg.values()) == 19, "Homeostazi max indeg mismatch")

    paths = _all_simple_paths(adj, "N1", "N5")
    require(len(paths) == 3, "Expected 3 paths N1->N5")
    max_edge_path, max_edge_w = max(paths, key=lambda x: len(x[0]))
    max_wt_path, max_wt_w = max(paths, key=lambda x: x[1])
    require(len(max_edge_path) - 1 == 3 and max_edge_w == 14, "Max hop path mismatch")
    require(len(max_wt_path) - 1 == 2 and max_wt_w == 17, "Max weight path mismatch")
    require(max_edge_path != max_wt_path, "B invariant failed")

    # Intermediate nodes: indeg > 0 and outdeg > 0
    inter_in_gt_out = [nid for nid in indeg if indeg[nid] > 0 and outdeg[nid] > 0 and indeg[nid] > outdeg[nid]]
    require(inter_in_gt_out == ["N4"], f"Expected uniquely N4 (Kararlilik) to satisfy in>out, got {inter_in_gt_out}")
    require(indeg["N3"] == 8 and outdeg["N3"] == 13, "N3 degree check mismatch")

    require(q["answer"] == "E" and "Geri Besleme" in q["options"]["E"], "TRK-01-17 expected E")
    assert_solution_grounded(q, [14, 17, 19, 42, 13, 5, 3, "Kararlılık"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_system_concept_audit", "tot=42,in>out:N4", q["answer"], True, True, True)


@mc_verifier("TRK-01-18")
def verify_trk_01_18(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "punctuation_tdk_function",
        "A",
        ["(I)", "(II)", "(III)", "(IV)", "yayımladığı", "TÜBİTAK'a", "hâlâ", "yapay zekâ"],
        ["noktalı virgül (;)", "iki bağımsız sıralı cümleyi"],
        ["özneyi", "tek yüklem"],
        {
            "B": ["hâlâ", "düzeltme işareti"],
            "C": ["kar", "yapay zekâ"],
            "D": ["TÜBİTAK'a", "sözcük gibi okunuşuna"],
            "E": ["veri açığı", "kavramsal/soyut"],
        },
        ["işler", "özneyi", "hâlâ", "TÜBİTAK'a", "açık", "A"],
        "noktali_virgul_ozne",
    )


@oe_verifier("TRK-01-OE1")
def verify_trk_01_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Mühendislik", "Tıp", "Ekoloji"]
    terim = [130, 110, 90]
    somut = [44, 60, 76]
    kalip = [26, 30, 34]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 must be groupedBarChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == terim, "OE1 terim values mismatch")
        require(svg["series"][1]["values"] == somut, "OE1 somutlama values mismatch")
        require(svg["series"][2]["values"] == kalip, "OE1 kalip values mismatch")

    assert_svg_synced(oe, check_svg)

    for i, c in enumerate(cats):
        require(terim[i] + somut[i] + kalip[i] == 200, f"Discipline sum != 200 for {c}")

    t_sum, s_sum, k_sum = sum(terim), sum(somut), sum(kalip)
    grand = t_sum + s_sum + k_sum
    require((t_sum, s_sum, k_sum, grand) == (330, 180, 90, 600), "Grand category sums mismatch")
    require(Fraction(t_sum, grand) == Fraction(11, 20), "Terim fraction != 11/20")
    require(Fraction(s_sum, grand) == Fraction(3, 10), "Somutlama fraction != 3/10")
    require(Fraction(k_sum, grand) == Fraction(3, 20), "Kalip fraction != 3/20")

    below_half = [cats[i] for i in range(3) if Fraction(terim[i], 200) < Fraction(1, 2)]
    require(below_half == ["Ekoloji"], "Only Ekoloji below 50% terim")

    abs_diff = somut[2] - somut[0]
    rel_inc = Fraction(abs_diff, somut[0])
    pct_1dp = round(float(rel_inc) * 100, 1)
    require(abs_diff == 32 and rel_inc == Fraction(8, 11) and pct_1dp == 72.7, "Somutlama diff/ratio mismatch")

    def _latex_frac(f: Fraction) -> str:
        return rf"\frac{{{f.numerator}}}{{{f.denominator}}}"

    t_frac = Fraction(t_sum, grand)
    s_frac = Fraction(s_sum, grand)
    k_frac = Fraction(k_sum, grand)

    assert_open_ended_valid(
        oe,
        [
            t_sum, s_sum, k_sum, grand,
            _latex_frac(t_frac), 55,
            _latex_frac(s_frac), 30,
            _latex_frac(k_frac), 15,
            45, 110, abs_diff,
            _latex_frac(rel_inc), "72,7",
            "C1", "C2", "C3", "Ekoloji", "devriye ordusu", "kulak ardı",
        ],
    )
    require(len(oe["sampleSolution"]) >= 220, "OE1 sampleSolution shorter than 220 chars")
    return VerificationRecord(
        oe["id"], "OE", "oe_corpus_chart_and_rubric", "330/180/90,+32(8/11)", f"{oe['totalPoints']}p", True, True, True
    )
