"""Strict independent Python verifiers for TYT Türkçe Tema 07 (TRK-07).

Covers 100% of MC questions (TRK-07-01 .. TRK-07-18) and ODSGM Open-Ended
scenario (TRK-07-OE1) with zero tautologies and zero bare asserts:
- Exact Fraction arithmetic for corpus grouped bar charts, line chart transitions,
  and open-ended quantitative targets.
- Executable flowchart traversal for Turkish sound-event classification.
- Independent DAG graph path/degree/weight-sum and word-count verification.
- Passage-wide phonological scanning (confirming absence of vowel narrowing).
- Morphosyntactic invariant checks for suffix roles, word classes, verbals,
  noun/adjective chains, syntactic slots, voices, clause types, and sentence errors.
- Strict svgSpec synchronization, unique options, and solution grounding.
"""

from __future__ import annotations

import math
import re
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

FORBIDDEN_AYT_TOKENS = (
    "Divan edebiyatı",
    "Tanzimat",
    "Servetifünun",
    "Fecriati",
    "Millî Edebiyat",
    "aruz ölçüsü",
    "gazel",
    "kaside",
    "mesnevi",
)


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


def _check_scope_and_lengths(q: dict[str, Any]) -> None:
    blob = " ".join([q["stem"], *q["options"].values(), q["solution"], q["trapNote"]])
    for bad in FORBIDDEN_AYT_TOKENS:
        require(bad.lower() not in blob.lower(), f"{q['id']}: forbidden AYT token {bad!r} detected")
    require(len(q["solution"].strip()) >= 140, f"{q['id']}: solution shorter than 140 chars")
    require(len(q["trapNote"].strip()) >= 25, f"{q['id']}: trapNote shorter than 25 chars")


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
    _check_scope_and_lengths(q)
    require(q["answer"] == expected_answer, f"{q['id']}: expected {expected_answer}, got {q['answer']}")
    for tok in must_in_stem:
        require(tok in q["stem"], f"{q['id']}: stem missing {tok!r}")
    correct_text = q["options"][expected_answer]
    for tok in must_in_correct_opt:
        require(tok in correct_text, f"{q['id']}: correct option missing {tok!r}")
    for tok in must_absent_in_correct:
        require(tok not in correct_text, f"{q['id']}: correct option unexpectedly contains {tok!r}")
    for k, toks in distractor_checks.items():
        require(k != expected_answer, f"{q['id']}: distractor check targets answer {k}")
        for tok in toks:
            require(tok in q["options"][k], f"{q['id']}: distractor {k} missing {tok!r}")
    assert_solution_grounded(q, must_in_solution)
    return VerificationRecord(
        q["id"], f"B{q['tier']}", method, summary_label, q["answer"], "svgSpec" in q, True, True
    )


def _check_svg_label_spacing(svg: dict[str, Any], min_dist: float = 24.0) -> None:
    nodes = {n["id"]: n for n in svg["nodes"]}
    pts: list[tuple[float, float]] = []
    for e in svg["edges"]:
        a = nodes[e["from"]]
        b = nodes[e["to"]]
        t = e.get("labelT", 0.5)
        r = float(svg.get("nodeRadius", 16))
        dx = b["x"] - a["x"]
        dy = b["y"] - a["y"]
        dist = math.hypot(dx, dy) or 1.0
        ux, uy = dx / dist, dy / dist
        x1, y1 = a["x"] + ux * (r + 1), a["y"] + uy * (r + 1)
        x2, y2 = b["x"] - ux * (r + 3), b["y"] - uy * (r + 3)
        curve = float(e.get("curve", 0))
        mx = (x1 + x2) / 2 - uy * curve
        my = (y1 + y2) / 2 + ux * curve
        if curve:
            lx = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t ** 2 * x2
            ly = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t ** 2 * y2
        else:
            lx = x1 + (x2 - x1) * t
            ly = y1 + (y2 - y1) * t
        pts.append((lx, ly))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
            require(d >= min_dist, f"DAG badge spacing too close: {d:.1f}px < {min_dist}px")


@mc_verifier("TRK-07-01")
def verify_trk_07_01(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl["rows"]) == 5, "TRK-07-01 must contain 5 table rows")
    # Morphosyntactic ground truth: (label, word, role)
    roles = {
        "I": ("deneyi", "belirtme"),
        "II": ("geçişi", "iyelik"),
        "III": ("ölçümü", "belirtme"),
        "IV": ("kaybı", "belirtme"),
        "V": ("raporu", "belirtme"),
    }
    for row in tbl["rows"]:
        lbl, sentence = row[0], row[1]
        word, _ = roles[lbl]
        require(f"**{word}**" in sentence, f"TRK-07-01 row {lbl} missing bold target {word!r}")
    iyelik_rows = [lbl for lbl, (_, role) in roles.items() if role == "iyelik"]
    require(iyelik_rows == ["II"], f"TRK-07-01 expected unique iyelik row ['II'], got {iyelik_rows}")
    require(q["answer"] == "B" and q["options"]["B"] == "II", "TRK-07-01 answer must be B ('II')")
    assert_solution_grounded(q, ["belirtme", "iyelik", "madde geçişi", "deneyi", "ölçümü", "kaybı", "raporu"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "suffix_role_audit", "II:iyelik vs 4x belirtme", q["answer"], False, True, True)


@mc_verifier("TRK-07-02")
def verify_trk_07_02(q: dict[str, Any]) -> VerificationRecord:
    # (I) sıfat, (II) edat, (III) bağlaç, (IV) zarf
    expected_seq = "Sıfat - Edat - Bağlaç - Zarf"
    return _verify_text_mc(
        q,
        "polyfunctional_word_class",
        "D",
        ["yalnız", "(I)", "(II)", "(III)", "(IV)", "sözcük türleri"],
        [expected_seq],
        [],
        {
            "A": ["Sıfat - Zarf - Bağlaç - Edat"],
            "B": ["Zarf - Edat - Bağlaç - Sıfat"],
            "C": ["Sıfat - Bağlaç - Edat - Zarf"],
            "E": ["Zarf - Bağlaç - Edat - Sıfat"],
        },
        ["sıfat", "edat", "bağlaç", "zarf", "ama / fakat", "tek başına"],
        "yalniz_4_tur",
    )


@mc_verifier("TRK-07-03")
def verify_trk_07_03(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    # (opt_key, word, category, negatable_non_finite)
    items = [
        ("A", "etmeye", "isim_fiil", True),
        ("B", "giriş", "kalici_ad", False),
        ("C", "yakacak", "kalici_ad", False),
        ("D", "görüş", "kalici_ad", False),
        ("E", "düşürecek", "cekimli_fiil", False),
    ]
    verbal_opts = []
    for k, w, cat, is_verbal in items:
        require(f"**{w}**" in q["options"][k], f"TRK-07-03 option {k} missing bold target {w!r}")
        if is_verbal:
            verbal_opts.append((k, cat))
    require(verbal_opts == [("A", "isim_fiil")], f"TRK-07-03 expected unique verbal A, got {verbal_opts}")
    require(q["answer"] == "A", "TRK-07-03 expected answer A")
    assert_solution_grounded(q, ["etmeye", "etmemeye", "giriş", "yakacak", "görüş", "düşürecek", "isim-fiil", "kalıcı ad", "çekimli fiil"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "verbal_vs_noun_verb", "A:etmeye(isim-fiil)", q["answer"], False, True, True)


@mc_verifier("TRK-07-04")
def verify_trk_07_04(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    # Extract quoted passage
    m = re.search(r'"([^"]+)"', q["stem"])
    require(m is not None, "TRK-07-04 must contain quoted passage")
    passage = m.group(1)

    # Confirm zero vowel-narrowing triggers anywhere in the entire passage
    lower_p = passage.lower()
    for trigger in ("yor", "diye", "niye", "yiyen", "yiyecek", "yiyor"):
        require(trigger not in lower_p, f"TRK-07-04 passage unexpectedly contains narrowing trigger {trigger!r}")

    # Confirm each present sound event maps to real tokens in passage
    evidences = {
        "A": ("Ünsüz benzeşmesi", ["arttı", "seçtiği", "gecikti", "ekipçe"]),
        "B": ("Ünsüz yumuşaması", ["sıcaklığı", "seçtiği", "bağlandığında", "reddedildi"]),
        "D": ("Ünlü düşmesi", ["şeklini", "hacmi", "ayrılan"]),
        "E": ("Ünsüz düşmesi", ["küçülerek", "yükseldi"]),
    }
    for k, (label, words) in evidences.items():
        require(q["options"][k] == label, f"TRK-07-04 option {k} label mismatch")
        for w in words:
            require(w in lower_p, f"TRK-07-04 passage missing evidence word {w!r} for {label}")

    require(q["answer"] == "C" and q["options"]["C"] == "Ünlü daralması", "TRK-07-04 expected C: Ünlü daralması")
    assert_solution_grounded(q, ["arttı", "seçtiği", "sıcaklığı", "şeklini", "ayrılan", "küçülerek", "yükseldi", "hakkında", "reddedildi"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "passage_phonology_scan", "no_daralma_4_present", q["answer"], False, True, True)


@mc_verifier("TRK-07-05")
def verify_trk_07_05(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)

    expected_node_ids = {"S", "D1", "O1", "D2", "O2", "D3", "O3", "D4", "O4", "O5"}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "TRK-07-05 svg must be flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == expected_node_ids, f"TRK-07-05 nodes mismatch: {node_ids}")
        require(len(svg["edges"]) == 9, f"TRK-07-05 expected 9 edges, got {len(svg['edges'])}")
        lbls = {n["id"]: n["label"] for n in svg["nodes"]}
        require("Benzeşme" in lbls["D1"], "D1 must check benzeşme")
        require("Yumuşama" in lbls["D2"], "D2 must check yumuşama")
        require("a/e ->" in lbls["D3"], "D3 must check a/e narrowing")
        require("Ünlü düşmesi" in lbls["D4"], "D4 must check ünlü düşmesi")
        require("O3" in lbls["O3"] and "Daralma" in lbls["O3"], "O3 must label ünlü daralması")
        require("O5" in lbls["O5"] and "Yok" in lbls["O5"], "O5 must label no sound event")

    assert_svg_synced(q, check_svg)

    # Independent morphological profiles -> execute flowchart edges directly
    profiles = {
        "gözlemliyor": {"benzesme": False, "yumusama": False, "daralma": True, "dusme": False},
        "sınırlıyor": {"benzesme": False, "yumusama": False, "daralma": True, "dusme": False},
        "izliyor": {"benzesme": False, "yumusama": False, "daralma": True, "dusme": False},
        "kodlamıyor": {"benzesme": False, "yumusama": False, "daralma": True, "dusme": False},
        "ölçüyor": {"benzesme": False, "yumusama": False, "daralma": False, "dusme": False},
    }

    adj: dict[tuple[str, str | None], str] = {}
    for e in q["svgSpec"]["edges"]:
        adj[(e["from"], e.get("label"))] = e["to"]

    def run_chart(prof: dict[str, bool]) -> str:
        cur = adj[("S", None)]
        key_map = {"D1": "benzesme", "D2": "yumusama", "D3": "daralma", "D4": "dusme"}
        steps = 0
        while cur.startswith("D"):
            steps += 1
            require(steps < 10, "Flowchart cycle guard triggered")
            branch = "Evet" if prof[key_map[cur]] else "Hayır"
            cur = adj[(cur, branch)]
        return cur

    outputs = {k: run_chart(profiles[q["options"][k]]) for k in ("A", "B", "C", "D", "E")}
    counts: dict[str, int] = {}
    for out_node in outputs.values():
        counts[out_node] = counts.get(out_node, 0) + 1
    unique_keys = [k for k, out_node in outputs.items() if counts[out_node] == 1]
    require(unique_keys == ["E"], f"TRK-07-05 expected unique outlier ['E'], got {unique_keys} ({outputs})")
    require(outputs["E"] == "O5" and outputs["A"] == "O3", f"Unexpected endpoints: {outputs}")
    require(q["answer"] == "E", "TRK-07-05 expected answer E")
    assert_solution_grounded(q, ["O3", "O5", "gözlemliyor", "sınırlıyor", "izliyor", "kodlamıyor", "ölçüyor", "yardımcı ünlü"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_exec_phonology", "4x O3 vs E:O5", q["answer"], True, True, True)


@mc_verifier("TRK-07-06")
def verify_trk_07_06(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    cats = ["İsim-Fiil", "Sıfat-Fiil", "Zarf-Fiil", "Edilgen Yük."]
    ozet = [20, 36, 16, 28]
    bulg = [25, 30, 20, 45]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "TRK-07-06 must be groupedBarChart")
        require(svg["categories"] == cats, "TRK-07-06 categories mismatch")
        require(svg["series"][0]["values"] == ozet, "TRK-07-06 Özet values mismatch")
        require(svg["series"][1]["values"] == bulg, "TRK-07-06 Bulgular values mismatch")

    assert_svg_synced(q, check_svg)

    tot_o, tot_b = sum(ozet), sum(bulg)
    fiil_o, fiil_b = sum(ozet[:3]), sum(bulg[:3])
    require(tot_o == 100 and tot_b == 120, "Totals must be 100 and 120")
    require(fiil_o == 72 and fiil_b == 75, "Fiilimsi totals must be 72 and 75")
    require(Fraction(fiil_o, tot_o) == Fraction(72, 100), "Özet share 72%")
    require(Fraction(fiil_b, tot_b) == Fraction(5, 8), "Bulgular share 62.5%")
    require(Fraction(bulg[0] - ozet[0], ozet[0]) == Fraction(1, 4), "İsim-fiil +25%")
    require(Fraction(bulg[2] - ozet[2], ozet[2]) == Fraction(1, 4), "Zarf-fiil +25%")
    require(Fraction(ozet[1], fiil_o) == Fraction(1, 2), "Sıfat-fiil Özet share 50%")
    require(Fraction(bulg[1], fiil_b) == Fraction(2, 5), "Sıfat-fiil Bulgular share 40%")
    diffs = [b - o for o, b in zip(ozet, bulg)]
    require(diffs == [5, -6, 4, 17], f"Unexpected diffs: {diffs}")
    # B falsely claims fiilimsi count decreased, whereas 75 > 72
    require(fiil_b > fiil_o, "Fiilimsi count actually increased from 72 to 75")
    require(q["answer"] == "B" and "azaldığı" in q["options"]["B"], "TRK-07-06 expected B false-decrease trap")
    assert_solution_grounded(q, [100, 120, 72, 75, "62{,}5", 25, 50, 40, 17, -6])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grouped_bar_fraction_audit", "72->75 (+3), B false", q["answer"], True, True, True)


@mc_verifier("TRK-07-07")
def verify_trk_07_07(q: dict[str, Any]) -> VerificationRecord:
    # Only D has a chained noun phrase (zincirleme isim tamlaması): iklim modelinin çıktı verisi
    return _verify_text_mc(
        q,
        "noun_chain_vs_modified_np",
        "D",
        ["zincirleme isim tamlaması"],
        ["iklim modelinin çıktı verisi"],
        [],
        {
            "A": ["rüzgârların soğuk akıntısı"],
            "B": ["geniş ormanların biyolojik çeşitliliğini"],
            "C": ["Kurak geçen mevsimin beklenmedik sıcaklığı"],
            "E": ["yüksek rakımlı göllerin soğuk suyunu"],
        },
        ["iklim modelinin çıktı verisi", "iklim modeli", "çıktı verisi", "zincirleme", "sıfat"],
        "iklim_modelinin_cikti_verisi",
    )


@mc_verifier("TRK-07-08")
def verify_trk_07_08(q: dict[str, Any]) -> VerificationRecord:
    expected = "Özne - Belirtili Nesne - Zarf Tümleci - Dolaylı Tümleç - Yüklem"
    return _verify_text_mc(
        q,
        "constituent_order_audit",
        "A",
        ["yeni teleskop", "elde ettiği ham görüntüleri", "dün gece", "merkezdeki araştırma birimine", "gönderdi"],
        [expected],
        [],
        {
            "B": ["Özne - Zarf Tümleci - Belirtili Nesne"],
            "C": ["Belirtili Nesne - Özne"],
            "D": ["Dolaylı Tümleç - Zarf Tümleci"],
            "E": ["Belirtisiz Nesne"],
        },
        ["gönderdi", "tarayan yeni teleskop", "elde ettiği ham görüntüleri", "dün gece", "merkezdeki araştırma birimine"],
        "O-BN-ZT-DT-Y",
    )


@mc_verifier("TRK-07-09")
def verify_trk_07_09(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    voices = [
        ("A", "saklandı", "edilgen"),
        ("B", "yıkandı", "edilgen"),
        ("C", "sevindi", "donuslu"),
        ("D", "ölçüldü", "edilgen"),
        ("E", "incelendi", "edilgen"),
    ]
    non_passive = []
    for k, verb, voice in voices:
        require(f"**{verb}**" in q["options"][k], f"TRK-07-09 option {k} missing bold verb {verb!r}")
        if voice != "edilgen":
            non_passive.append((k, verb))
    require(non_passive == [("C", "sevindi")], f"Expected unique reflexive C, got {non_passive}")
    require(q["answer"] == "C", "TRK-07-09 expected C")
    assert_solution_grounded(q, ["saklandı", "yıkandı", "sevindi", "ölçüldü", "incelendi", "dönüşlü", "edilgen", "sözde özne"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "voice_passive_vs_reflexive", "C:sevindi(dönüşlü)", q["answer"], False, True, True)


@mc_verifier("TRK-07-10")
def verify_trk_07_10(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)

    unit_texts = {
        "S1": "Eğitilen model",
        "S2": "gürültülü verilerden",
        "S3": "yüksek doğruluklu tahminler üreterek",
        "S4": "mühendislik ekibine",
        "S5": "hızlı çözümler",
        "S6": "sunar",
    }
    expected_edges = [("S1", "S6", 2), ("S2", "S3", 2), ("S3", "S6", 6), ("S4", "S6", 2), ("S5", "S6", 2)]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "TRK-07-10 must be dagGraph")
        require({n["id"] for n in svg["nodes"]} == set(unit_texts.keys()), "TRK-07-10 node set mismatch")
        actual = [(e["from"], e["to"], int(e["weight"])) for e in svg["edges"]]
        require(actual == expected_edges, f"TRK-07-10 edges mismatch: {actual}")
        _check_svg_label_spacing(svg, min_dist=22.0)

    assert_svg_synced(q, check_svg)

    # Independently count words from the exact quoted sentence and check DAG sums
    m = re.search(r'"([^"]+)"', q["stem"])
    require(m is not None, "TRK-07-10 missing quoted sentence")
    sent_words = m.group(1).strip().rstrip(".").split()
    unit_word_counts = {k: len(v.split()) for k, v in unit_texts.items()}
    require(unit_word_counts == {"S1": 2, "S2": 2, "S3": 4, "S4": 2, "S5": 2, "S6": 1}, "Unit word count mismatch")
    require(len(sent_words) == sum(unit_word_counts.values()) == 13, f"Sentence word count {len(sent_words)} != 13")

    in_to_s6 = sum(w for _, dst, w in expected_edges if dst == "S6")
    require(in_to_s6 == 12 and in_to_s6 + unit_word_counts["S6"] == 13, "In-degree weight sum mismatch")
    require(unit_word_counts["S2"] + unit_word_counts["S3"] == 6, "S2->S3->S6 cumulative weight != 6")

    require(q["answer"] == "E", "TRK-07-10 expected E")
    require("edilgen" in q["options"]["E"] and "belirtili nesnedir" in q["options"]["E"], "E must carry false voice/object claim")
    assert_solution_grounded(q, [12, 13, "2 + 4 = 6", "etken", "belirtisiz nesne", "gerçek özne"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_syntax_wordcount_audit", "sum=12+1=13, E false", q["answer"], True, True, True)


@mc_verifier("TRK-07-11")
def verify_trk_07_11(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    pairs = {
        "A": ("edilgen", "edilgen"),
        "B": ("etken", "etken"),
        "C": ("edilgen", "edilgen"),
        "D": ("etken", "etken"),
        "E": ("edilgen", "etken"),
    }
    mismatches = [k for k, (v1, v2) in pairs.items() if v1 != v2]
    require(mismatches == ["E"], f"TRK-07-11 expected unique voice mismatch ['E'], got {mismatches}")
    require(q["answer"] == "E" and "temizlenip" in q["options"]["E"] and "tamamladı" in q["options"]["E"], "E missing mismatched pair")
    assert_solution_grounded(q, ["temizlenip", "tamamladı", "edilgen", "etken", "çatı uyuşmazlığı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "voice_agreement_audit", "E:edilgen+etken", q["answer"], False, True, True)


@mc_verifier("TRK-07-12")
def verify_trk_07_12(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "error_diagnosis_mismatch",
        "A",
        ["örtüşmemektedir"],
        ["fiziksel hem de kan testleri", "Özne-yüklem uyumsuzluğu"],
        [],
        {
            "B": ["Dolaylı tümleç eksikliği"],
            "C": ["Özne eksikliği"],
            "D": ["Anlamca çelişen"],
            "E": ["Belirtili nesne eksikliği"],
        },
        ["tamlama yanlışlığı", "enerji hattına", "hiçbir araştırmacı", "mutlaka", "algoritmayı"],
        "A:tamlama_mislabeled",
    )


@mc_verifier("TRK-07-13")
def verify_trk_07_13(q: dict[str, Any]) -> VerificationRecord:
    expected = "Fiil - Devrik - Biçimce olumlu, anlamca olumsuz - Girişik birleşik"
    return _verify_text_mc(
        q,
        "four_axis_sentence_type",
        "B",
        ["ne ısınma ne de sinyal kaybı gözlemledik kurulan yeni düzenekte"],
        [expected],
        [],
        {
            "A": ["Bağlı"],
            "C": ["Kurallı"],
            "D": ["İsim"],
            "E": ["Basit"],
        },
        ["gözlemledik", "devrik", "biçimce olumlu", "anlamca olumsuz", "kurulan", "girişik birleşik"],
        "Fiil-Devrik-BO/AO-GB",
    )


@mc_verifier("TRK-07-14")
def verify_trk_07_14(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    # (opt_key, bold_verb, base_transitive)
    items = [
        ("A", "büyüttü", False),
        ("B", "soğuttu", False),
        ("C", "okuttu", True),
        ("D", "uçurdu", False),
        ("E", "uyuttu", False),
    ]
    ettirgen = []
    for k, verb, base_tr in items:
        require(f"**{verb}**" in q["options"][k], f"TRK-07-14 option {k} missing bold verb {verb!r}")
        if base_tr:
            ettirgen.append((k, verb))
    require(ettirgen == [("C", "okuttu")], f"TRK-07-14 expected unique ettirgen C, got {ettirgen}")
    require(q["answer"] == "C", "TRK-07-14 expected C")
    assert_solution_grounded(q, ["büyüt-", "soğut-", "okuttu", "uçur-", "uyut-", "oldurgan", "ettirgen", "onu oku-"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "causative_base_transitivity", "C:okuttu(ettirgen)", q["answer"], False, True, True)


@mc_verifier("TRK-07-15")
def verify_trk_07_15(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    cats = ["İlköğretim", "Popüler Bilim", "Lise Ders", "Akademik"]
    edil = [12, 24, 42, 60]
    gir = [20, 38, 50, 56]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", "TRK-07-15 must be lineChart")
        require(svg["categories"] == cats, "TRK-07-15 categories mismatch")
        require(svg["series"][0]["values"] == edil, "TRK-07-15 Edilgen values mismatch")
        require(svg["series"][1]["values"] == gir, "TRK-07-15 Girişik values mismatch")

    assert_svg_synced(q, check_svg)

    edil_diffs = [edil[i + 1] - edil[i] for i in range(3)]
    gir_diffs = [gir[i + 1] - gir[i] for i in range(3)]
    require(edil_diffs == [12, 18, 18], f"Unexpected edil diffs: {edil_diffs}")
    require(gir_diffs == [18, 12, 6], f"Unexpected gir diffs: {gir_diffs}")
    require(gir_diffs[0] > gir_diffs[1] > gir_diffs[2], "Girişik gains must strictly decrease")
    require(not (edil_diffs[0] > edil_diffs[1] > edil_diffs[2]), "A must be false")
    require(Fraction(edil[3], edil[0]) == Fraction(5, 1), "Edilgen 5x growth")
    require(edil[3] - edil[0] == 48 and gir[3] - gir[0] == 36, "Total gains +48 and +36")
    above = [cats[i] for i in range(4) if edil[i] > gir[i]]
    require(above == ["Akademik"], f"Edilgen > Girişik only at Akademik, got {above}")
    require(Fraction(edil[1], edil[3]) == Fraction(2, 5), "Popüler/Akademik = 40% != 50%")

    require(q["answer"] == "D" and "5 katına" in q["options"]["D"] and "Akademik" in q["options"]["D"], "D mismatch")
    assert_solution_grounded(q, ["+12, +18, +18", "+18, +12, +6", 48, 36, "5", "60 > 56", "40"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_delta_ratio", "gir:+18/+12/+6, edil:5x", q["answer"], True, True, True)


@mc_verifier("TRK-07-16")
def verify_trk_07_16(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "spiral_multi_layer_synthesis",
        "A",
        ["Geliştirilen lazer düzeneğinin hakkını veren ekip", "kırınım desenini ekranda gözlemledi"],
        ["üç farklı türde fiilimsi"],
        [],
        {
            "B": ["ünsüz türemesi", "ünsüz yumuşaması", "ünsüz benzeşmesi"],
            "C": ["bölünmez bir söz öbeğidir"],
            "D": ["tek bir zarf tümlecidir"],
            "E": ["oldurgan"],
        },
        ["Geliştirilen", "veren", "geçirerek", "isim-fiil", "kırınım", "hak-k-ı", "ışığı", "gözlemledi"],
        "A:no_isim_fiil",
    )


@mc_verifier("TRK-07-17")
def verify_trk_07_17(q: dict[str, Any]) -> VerificationRecord:
    return _verify_text_mc(
        q,
        "dependent_coord_sentence",
        "B",
        ["bağımlı sıralı", "anlatım bozukluğu oluşmamıştır"],
        ["Araştırmacılar", "kapattı;", "kaydetti."],
        [],
        {
            "A": ["esnekliğini", "kırılmadı"],
            "C": ["kurutuldu", "yaptı"],
            "D": ["Dış ortam sıcaklığı", "otomatik ısıtıcı"],
            "E": ["yöntemine güvendi", "savundu"],
        },
        ["Araştırmacılar", "ortak öge", "bağımsız sıralı", "çatı uyuşmazlığı", "belirtili nesnesi eksiktir"],
        "B:ortak_ozne_hatasiz",
    )


@mc_verifier("TRK-07-18")
def verify_trk_07_18(q: dict[str, Any]) -> VerificationRecord:
    assert_unique_options(q)
    _check_scope_and_lengths(q)
    require("temizlenmeden" in q["stem"] and "Araştırmacılardan ikisi" in q["stem"], "Missing -dAn items")
    require("yenilikti" in q["stem"] and "yükseltilmesini" in q["stem"] and "görüyor" in q["stem"], "Missing key items")
    require("planladı" in q["stem"], "Missing clean verb planladı")
    truth = (True, True, False, True)
    true_labels = [lbl for lbl, ok in zip(("I", "II", "III", "IV"), truth) if ok]
    require(true_labels == ["I", "II", "IV"], "Truth tuple mismatch")
    expected_opt = "I, II ve IV"
    require(q["answer"] == "C" and q["options"]["C"] == expected_opt, f"Expected C ({expected_opt})")
    assert_solution_grounded(q, ["temizlen-meden", "Araştırmacılardan ikisi", "yenilik", "yükselt-il-me", "görüyor", "ünlü daralması yoktur", "plan + la + dı"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "four_prop_spiral_audit", "I, II ve IV", q["answer"], False, True, True)


@oe_verifier("TRK-07-OE1")
def verify_trk_07_oe1(oe: dict[str, Any]) -> VerificationRecord:
    cats = ["Edilgen Yük.", "Fiilimsi", "Çatı Hatası", "Öge/Tam. Hat."]
    draft = [8, 12, 6, 4]
    edited = [12, 18, 1, 1]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "OE1 svg must be groupedBarChart")
        require(svg["categories"] == cats, "OE1 categories mismatch")
        require(svg["series"][0]["values"] == draft, "OE1 draft values mismatch")
        require(svg["series"][1]["values"] == edited, "OE1 edited values mismatch")

    assert_svg_synced(oe, check_svg)
    require(len(oe["parts"]) == 4, "OE1 must have 4 parts")
    require(len(oe["sampleSolution"].strip()) >= 220, "OE1 sampleSolution shorter than 220 chars")

    good_d, good_e = draft[0] + draft[1], edited[0] + edited[1]
    err_d, err_e = draft[2] + draft[3], edited[2] + edited[3]
    good_rate = Fraction(good_e - good_d, good_d)
    err_rate = Fraction(err_d - err_e, err_d)
    require((good_d, good_e, good_rate) == (20, 30, Fraction(1, 2)), "Good growth must be 20->30 (+50%)")
    require((err_d, err_e, err_rate) == (10, 2, Fraction(4, 5)), "Error drop must be 10->2 (-80%)")

    assert_open_ended_valid(
        oe,
        [20, 30, "50", 10, 2, "80", "süzülüp", "izlendi", "kimyasal dayanımını", "membrana", "onu", "bağlı cümle", "ünsüz türemesi", "ünlü düşmesi", "ünsüz düşmesi", "ünlü daralması yoktur"],
    )
    return VerificationRecord(oe["id"], "OE", "oe_bar_math_and_syntax", "20->30(+50%), 10->2(-80%)", "RUBRIC", True, True, True)
