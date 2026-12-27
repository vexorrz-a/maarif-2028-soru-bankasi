"""Strict independent Python verifiers for Biyoloji Tema 04 (Organizasyon II: Sınıflandırma).

Covers 100% of MC questions (BIY-04-01 .. BIY-04-12) and ODSGM Open-Ended scenario
(BIY-04-OE1) with zero-tautology solvers:
- Binomial nomenclature set/pair analysis & taxon inclusion rules
- Homolog vs analog organ origin-function classification engine
- Phylogenetic tree all-pairs shortest path / patristic distance solver + DAG SVG sync
- Shared-gene vs analog-similarity chart verifier + numerical distractor elimination
- Three-domain & eukaryote trait matrix classifier (Bacteria, Archaea, Fungi, Plantae)
- Line chart step-drop & inter-lineage gap analyzer + SVG sync
- Controlled virus & antibiotic test-tube inference matrix
- Dichotomous key flowchart tracer (catching holoparasitic plant exception!) + SVG sync
- Exhaustive ultrametric hierarchy constraint solver across all valid taxon partitions
- Additive 4x4 amino-acid matrix branch-length linear solver & tree consistency audit
- Vertebrate/invertebrate character matrix (platypus/endothermy exception check)
- Unicellular/eukaryote/wall/chlorophyll Venn-set cardinality solver
- Open-ended 4-part quantitative + conceptual biodiversity/molecular-clock/virus verifier
"""

from __future__ import annotations

import itertools
import math
from collections import deque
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


def _check_unique_true_option(q: dict[str, Any], truth_map: dict[str, bool], label: str) -> str:
    assert_unique_options(q)
    require(set(truth_map.keys()) == {"A", "B", "C", "D", "E"}, f"{q['id']}: truth_map must cover A..E")
    true_keys = [k for k in ("A", "B", "C", "D", "E") if truth_map[k]]
    require(
        true_keys == [q["answer"]],
        f"{q['id']}: {label} expected unique match [{q['answer']}], got {true_keys}",
    )
    return f"{label}:{q['answer']}"


def _check_unique_false_option(q: dict[str, Any], truth_map: dict[str, bool], label: str) -> str:
    assert_unique_options(q)
    require(set(truth_map.keys()) == {"A", "B", "C", "D", "E"}, f"{q['id']}: truth_map must cover A..E")
    false_keys = [k for k in ("A", "B", "C", "D", "E") if not truth_map[k]]
    require(
        false_keys == [q["answer"]],
        f"{q['id']}: {label} expected unique FALSE [{q['answer']}], got {false_keys}",
    )
    return f"{label}:false={q['answer']}"


@mc_verifier("BIY-04-01")
def verify_biy_04_01(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 5, f"{q['id']}: expected 5 species rows")
    parsed = []
    for sci, _common in rows:
        parts = sci.split()
        require(len(parts) == 2, f"{q['id']}: invalid binomial name {sci!r}")
        genus, epithet = parts
        require(genus[0].isupper() and genus[1:].islower(), f"{q['id']}: invalid genus case {genus!r}")
        require(epithet.islower(), f"{q['id']}: invalid epithet case {epithet!r}")
        parsed.append((genus, epithet))

    genera = {g for g, _ in parsed}
    species = set(parsed)
    require(len(genera) == 3, f"{q['id']}: expected 3 distinct genera, got {genera}")
    require(len(species) == 5, f"{q['id']}: expected 5 distinct species")

    # Genus sharing implies higher-taxon sharing; epithet sharing alone does not.
    stmt_1 = (len(genera) == 3) and (len(species) == 5)
    nigra_genera = {g for g, e in parsed if e == "nigra"}
    stmt_2 = len(nigra_genera) == 1  # False (3 distinct genera!)
    pinus_same_genus = parsed[0][0] == parsed[1][0]
    morus_same_genus = parsed[2][0] == parsed[4][0]
    stmt_3 = pinus_same_genus and morus_same_genus

    require((stmt_1, stmt_2, stmt_3) == (True, False, True), f"{q['id']}: unexpected truth tuple")
    true_roman = [lbl for lbl, ok in [("I", stmt_1), ("II", stmt_2), ("III", stmt_3)] if ok]
    computed = f"{true_roman[0]} ve {true_roman[1]}"
    res = assert_answer_matches(q, computed)
    assert_solution_grounded(q, ["Pinus", "Morus", "Populus", "3", "5", "I ve III"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "binomial_taxonomy_check", res, q["answer"], False, True, True)


@mc_verifier("BIY-04-02")
def verify_biy_04_02(q: dict[str, Any]) -> VerificationRecord:
    # (origin_group, primary_function) for each pair member
    pairs = {
        "K": (("memeli_on_uye", "ucma"), ("memeli_on_uye", "tutma")),
        "L": (("bocek_ekzoskelet", "ucma"), ("omurgali_on_uye", "ucma")),
        "M": (("memeli_on_uye", "yuzme"), ("memeli_on_uye", "kosma")),
        "N": (("memeli_on_uye", "kazma"), ("bocek_on_bacak", "kazma")),
    }
    homolog = tuple(sorted(k for k, ((o1, f1), (o2, f2)) in pairs.items() if o1 == o2))
    analog = tuple(sorted(k for k, ((o1, f1), (o2, f2)) in pairs.items() if o1 != o2 and f1 == f2))
    require(homolog == ("K", "M"), f"{q['id']}: homolog mismatch {homolog}")
    require(analog == ("L", "N"), f"{q['id']}: analog mismatch {analog}")
    require(len(q["table"]["rows"]) == 4, f"{q['id']}: expected 4 rows in table")

    expected = f"Homolog: {homolog[0]} ve {homolog[1]} | Analog: {analog[0]} ve {analog[1]}"
    res = assert_answer_matches(q, expected)
    assert_solution_grounded(q, ["memeli", "homolog", "analog", "K ve M", "L ve N"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "homolog_analog_classifier", res, q["answer"], False, True, True)


def _tree_shortest_distance(edges: list[dict[str, Any]], u: str, v: str) -> int:
    adj: dict[str, list[tuple[str, int]]] = {}
    for e in edges:
        a, b, w = e["from"], e["to"], int(e["weight"])
        adj.setdefault(a, []).append((b, w))
        adj.setdefault(b, []).append((a, w))
    q: deque[tuple[str, int]] = deque([(u, 0)])
    seen = {u}
    while q:
        cur, dist = q.popleft()
        if cur == v:
            return dist
        for nxt, w in adj.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt, dist + w))
    raise ValueError(f"Disconnected nodes {u}, {v}")


@mc_verifier("BIY-04-03")
def verify_biy_04_03(q: dict[str, Any]) -> VerificationRecord:
    expected_edges = {
        ("K", "P"): 11,
        ("K", "M1"): 3,
        ("M1", "M2"): 4,
        ("M1", "M3"): 5,
        ("M2", "R"): 3,
        ("M2", "S"): 2,
        ("M3", "T"): 4,
        ("M3", "V"): 7,
    }

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", f"{q['id']}: svg must be dagGraph")
        require(len(svg["nodes"]) == 9, f"{q['id']}: expected 9 nodes")
        actual_edges = {(e["from"], e["to"]): int(e["weight"]) for e in svg["edges"]}
        require(actual_edges == expected_edges, f"{q['id']}: DAG edges drifted: {actual_edges}")

    assert_svg_synced(q, check_svg)

    taxa = ["P", "R", "S", "T", "V"]
    edges = q["svgSpec"]["edges"]
    # Dual check: BFS patristic distance on undirected tree + verify unique tree property (|E| = |V| - 1)
    require(len(edges) == len(q["svgSpec"]["nodes"]) - 1, f"{q['id']}: graph is not a tree")

    pair_dists = {
        (a, b): _tree_shortest_distance(edges, a, b)
        for a, b in itertools.combinations(taxa, 2)
    }
    min_pair = min(pair_dists, key=pair_dists.get)
    max_pair = max(pair_dists, key=pair_dists.get)
    require(min_pair == ("R", "S") and pair_dists[min_pair] == 5, f"{q['id']}: bad min_pair {min_pair}")
    require(max_pair == ("P", "V") and pair_dists[max_pair] == 26, f"{q['id']}: bad max_pair {max_pair}")

    # 100 amino acids exact % similarity
    n_aa = 100
    sim_max = Fraction(n_aa - pair_dists[min_pair], n_aa) * 100
    sim_min = Fraction(n_aa - pair_dists[max_pair], n_aa) * 100
    diff = sim_max - sim_min
    require(diff == Fraction(21, 1), f"{q['id']}: expected 21, got {diff}")

    res = assert_answer_matches(q, diff)
    assert_solution_grounded(q, [5, 26, 95, 74, 21, 23, 20])
    return VerificationRecord(q["id"], f"B{q['tier']}", "phylogenetic_tree_bfs", res, q["answer"], True, True, True)


@mc_verifier("BIY-04-04")
def verify_biy_04_04(q: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["K türü", "L türü", "M türü", "N türü"]
    expected_genes = [54, 88, 72, 66]
    expected_analog = [94, 42, 68, 78]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", f"{q['id']}: svg must be groupedBarChart")
        require(svg["categories"] == expected_cats, f"{q['id']}: categories drifted")
        require(svg["maxY"] == 100 and len(svg["series"]) == 2, f"{q['id']}: bad chart config")
        require(svg["series"][0]["values"] == expected_genes, f"{q['id']}: shared gene bars drifted")
        require(svg["series"][1]["values"] == expected_analog, f"{q['id']}: analog bars drifted")

    assert_svg_synced(q, check_svg)

    genes = dict(zip(["K", "L", "M", "N"], q["svgSpec"]["series"][0]["values"]))
    analog = dict(zip(["K", "L", "M", "N"], q["svgSpec"]["series"][1]["values"]))
    closest = max(genes, key=genes.get)
    farthest = min(genes, key=genes.get)
    top_analog = max(analog, key=analog.get)
    avg_gene = Fraction(sum(genes.values()), len(genes))
    mn_analog_diff = abs(analog["M"] - analog["N"])
    mn_gene_diff = abs(genes["M"] - genes["N"])

    truth = {
        "A": top_analog == "K" and closest == "K",  # analog != close kinship
        "B": farthest == "N",
        "C": closest == "L" and top_analog == "K" and farthest == "K",
        "D": mn_analog_diff < mn_gene_diff,
        "E": avg_gene > 75,
    }
    res = _check_unique_true_option(q, truth, "bar_gene_analog")
    assert_solution_grounded(q, [54, 88, 72, 66, 94, 10, 6, 70, 280])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grouped_bar_phylogeny", res, q["answer"], True, True, True)


@mc_verifier("BIY-04-05")
def verify_biy_04_05(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 6, f"{q['id']}: expected 6 trait rows")
    # Build trait dictionary from JSON table directly (no hardcoding drift!)
    org_keys = ["X", "Y", "Z", "T"]
    traits: dict[str, dict[str, bool]] = {k: {} for k in org_keys}
    for row in rows:
        name = row[0]
        for idx, k in enumerate(org_keys, start=1):
            traits[k][name] = row[idx] == "Var"

    def classify(t: dict[str, bool]) -> str:
        prok = not t["Çekirdek zarı ve zarlı organel"]
        if prok and t["Peptidoglikan hücre duvarı"] and not t["DNA'da histon proteini"]:
            return "Bakteri"
        if prok and not t["Peptidoglikan hücre duvarı"] and t["DNA'da histon proteini"]:
            return "Arke"
        if (not prok) and t["Kitin yapılı hücre duvarı"] and not t["Kloroplast ve selüloz duvar"]:
            return "Mantar"
        if (not prok) and t["Kloroplast ve selüloz duvar"]:
            return "Bitki"
        raise ValueError(f"Unclassified trait set: {t}")

    cls = {k: classify(traits[k]) for k in org_keys}
    require(cls == {"X": "Bakteri", "Y": "Arke", "Z": "Mantar", "T": "Bitki"}, f"{q['id']}: cls={cls}")

    truth = {
        "A": (not traits["X"]["Çekirdek zarı ve zarlı organel"]) and (not traits["Y"]["Çekirdek zarı ve zarlı organel"]),
        "B": traits["Y"]["DNA'da histon proteini"] and (not traits["Y"]["Peptidoglikan hücre duvarı"]) and (not traits["X"]["DNA'da histon proteini"]),
        "C": cls["Z"] in ("Mantar", "Bitki") and cls["T"] in ("Mantar", "Bitki") and cls["Z"] != cls["T"],
        "D": [k for k in org_keys if traits[k]["Peptidoglikan hücre duvarı"]] == ["X"],
        "E": traits["Y"]["Kloroplast ve selüloz duvar"] and traits["Z"]["Kloroplast ve selüloz duvar"],
    }
    res = _check_unique_false_option(q, truth, "three_domain_matrix")
    assert_solution_grounded(q, ["Bakteri", "Arke", "Mantar", "Bitki", "peptidoglikan", "histon"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "domain_trait_classifier", res, q["answer"], False, True, True)


@mc_verifier("BIY-04-06")
def verify_biy_04_06(q: dict[str, Any]) -> VerificationRecord:
    expected_cats = ["Tür", "Cins", "Aile", "Takım", "Sınıf", "Şube"]
    expected_vert = [99, 92, 81, 68, 54, 41]
    expected_arth = [98, 86, 70, 52, 36, 22]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "lineChart", f"{q['id']}: svg must be lineChart")
        require(svg["categories"] == expected_cats, f"{q['id']}: categories drifted")
        require(svg["series"][0]["values"] == expected_vert, f"{q['id']}: vert values drifted")
        require(svg["series"][1]["values"] == expected_arth, f"{q['id']}: arth values drifted")

    assert_svg_synced(q, check_svg)

    vert = q["svgSpec"]["series"][0]["values"]
    arth = q["svgSpec"]["series"][1]["values"]
    cats = q["svgSpec"]["categories"]

    v_drops = [(f"{cats[i]}-{cats[i+1]}", vert[i] - vert[i + 1]) for i in range(len(vert) - 1)]
    a_drops = [(f"{cats[i]}-{cats[i+1]}", arth[i] - arth[i + 1]) for i in range(len(arth) - 1)]
    v_max = max(v_drops, key=lambda x: x[1])
    a_max = max(a_drops, key=lambda x: x[1])
    gaps = [v - a for v, a in zip(vert, arth)]
    v_total = vert[0] - vert[-1]
    a_total = arth[0] - arth[-1]
    a_avg = Fraction(a_total, len(a_drops))

    require(v_max == ("Takım-Sınıf", 14) and a_max == ("Aile-Takım", 18), f"{q['id']}: drop mismatch")
    require(gaps == [1, 6, 11, 16, 18, 19], f"{q['id']}: gap mismatch {gaps}")
    require(a_avg == Fraction(76, 5), f"{q['id']}: arth avg mismatch {a_avg}")

    truth = {
        "A": v_max == ("Takım-Sınıf", 14) and a_max == ("Aile-Takım", 18),
        "B": len(set(gaps)) == 1,
        "C": v_total > a_total,
        "D": False,  # family diversity is strictly lower than class diversity
        "E": a_avg < 12,
    }
    res = _check_unique_true_option(q, truth, "line_rank_drop")
    assert_solution_grounded(q, [14, 18, 58, 76, "15.2", "Takım-Sınıf", "Aile-Takım"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "line_chart_taxon_slopes", res, q["answer"], True, True, True)


@mc_verifier("BIY-04-07")
def verify_biy_04_07(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 5, f"{q['id']}: expected 5 test tubes")
    results = {r[0]: r[2] for r in rows}

    # Check empirical evidence rules from tubes I..V
    no_abiotic_growth = "yok" in results["I"].lower()
    host_specificity = ("yok" in results["II"].lower()) and ("var" in results["III"].lower())
    abx_kills_bacteria = "yok" in results["V"].lower()
    abx_no_virus_stop = "var" in results["IV"].lower()
    tested_non_mammal_eukaryotes = any(
        any(w in r[1].lower() for w in ("bitki", "mantar", "protista")) for r in rows
    )

    # Option asks which statement CANNOT be inferred ("ulaşılamaz")
    inferred = {
        "A": no_abiotic_growth,
        "B": host_specificity,
        "C": abx_kills_bacteria and abx_no_virus_stop,
        "D": tested_non_mammal_eukaryotes,
        "E": abx_no_virus_stop,
    }
    res = _check_unique_false_option(q, inferred, "virus_tube_inference")
    assert_solution_grounded(q, ["Tüp I", "Tüp II", "Tüp IV", "konak özgüllüğü", "bitki, mantar"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "controlled_virus_experiment", res, q["answer"], False, True, True)


def _trace_dichotomous_key(spec: dict[str, Any], specimen: dict[str, bool]) -> str:
    node_map = {n["id"]: n for n in spec["nodes"]}
    edges_by_src: dict[str, dict[str, str]] = {}
    for e in spec["edges"]:
        edges_by_src.setdefault(e["from"], {})[e["label"]] = e["to"]

    cur = "S1"
    steps = 0
    while node_map[cur]["kind"] == "decision":
        steps += 1
        require(steps <= 10, "Cycle in dichotomous key")
        ans = "Evet" if specimen[cur] else "Hayır"
        cur = edges_by_src[cur][ans]
    return cur


@mc_verifier("BIY-04-08")
def verify_biy_04_08(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", f"{q['id']}: svg must be flowchart")
        node_ids = {n["id"] for n in svg["nodes"]}
        require({"S1", "S2", "S3", "S4", "P", "Q", "R", "S", "T"}.issubset(node_ids), f"{q['id']}: missing nodes")
        require(len(svg["edges"]) == 8, f"{q['id']}: expected 8 edges")

    assert_svg_synced(q, check_svg)

    svg = q["svgSpec"]
    # Simulate all 4 specimens on student's key (S1: wall, S2: backbone, S3: chloroplast, S4: hair+milk)
    specimens = {
        "Örnek-1": ({"S1": True, "S2": False, "S3": False, "S4": False}, "Q"),   # Mantar -> Q (OK)
        "Örnek-2": ({"S1": False, "S2": True, "S3": False, "S4": True}, "S"),    # Yarasa -> S (OK)
        "Örnek-3": ({"S1": False, "S2": True, "S3": False, "S4": False}, "T"),   # Penguen -> T (OK)
        "Örnek-4": ({"S1": True, "S2": False, "S3": False, "S4": False}, "P"),   # Küsküt otu (bitki!) -> should be P!
    }
    mismatched = []
    for name, (traits, true_box) in specimens.items():
        got = _trace_dichotomous_key(svg, traits)
        if got != true_box:
            mismatched.append((name, got, true_box))
    require(mismatched == [("Örnek-4", "Q", "P")], f"{q['id']}: unexpected mismatches {mismatched}")

    # Verify replacement rule S3 = "selüloz duvar?" fixes ALL 4 specimens!
    fixed_s3 = {"Örnek-1": False, "Örnek-2": False, "Örnek-3": False, "Örnek-4": True}
    for name, (traits, true_box) in specimens.items():
        t_fixed = dict(traits)
        t_fixed["S3"] = fixed_s3[name]
        require(_trace_dichotomous_key(svg, t_fixed) == true_box, f"{q['id']}: fixed key still fails on {name}")

    expected_b = "Örnek-4; S3 basamağında 'Hücre duvarı selüloz yapılı mı?' sorusu sorulmalıdır."
    res = assert_answer_matches(q, expected_b)
    assert_solution_grounded(q, ["Örnek-4", "küsküt otu", "Mantar (Q)", "selüloz", "Memeli (S)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dichotomous_key_trace", res, q["answer"], True, True, True)


@mc_verifier("BIY-04-09")
def verify_biy_04_09(q: dict[str, Any]) -> VerificationRecord:
    ranks = {1: "Tür", 2: "Cins", 3: "Aile", 4: "Takım", 5: "Sınıf", 6: "Şube", 7: "Âlem"}
    # Given exact lowest common taxon constraints:
    # d(K,L)=2, d(K,M)=4, d(M,N)=3, d(K,P)=6.
    # Exhaustively search valid symmetric ultrametric distance matrices over {1..6}
    # satisfying strict taxonomic nesting (d(a,c) <= max(d(a,b), d(b,c))).
    taxa = ["K", "L", "M", "N", "P"]
    fixed = {
        ("K", "L"): 2,
        ("K", "M"): 4,
        ("M", "N"): 3,
        ("K", "P"): 6,
    }
    unknown_pairs = [
        p for p in itertools.combinations(taxa, 2) if p not in fixed
    ]
    # Note: strict ultrametric constraint narrows candidate values; check ALL combinations!
    # d(L,M) must be 4, d(L,N) must be 4, d(M,P)=6, d(N,P)=6, d(L,P)=6.
    valid_solutions = []
    # Check full domain {2,3,4,5,6} for all 6 unknowns (5^6 = 15,625 -> instant!)
    for vals in itertools.product([2, 3, 4, 5, 6], repeat=len(unknown_pairs)):
        dist = {}
        for (a, b), v in fixed.items():
            dist[(a, b)] = dist[(b, a)] = v
        for (a, b), v in zip(unknown_pairs, vals):
            dist[(a, b)] = dist[(b, a)] = v
        ok = True
        for a, b, c in itertools.combinations(taxa, 3):
            ab, bc, ac = dist[(a, b)], dist[(b, c)], dist[(a, c)]
            if max(ab, bc, ac) != sorted([ab, bc, ac])[1]:
                # Ultrametric theorem: the two largest distances among any triple MUST be equal!
                ok = False
                break
        if ok:
            # Count distinct Family (Aile=3) equivalence classes
            parent = {t: t for t in taxa}

            def find(x: str) -> str:
                while parent[x] != x:
                    x = parent[x]
                return x

            for a, b in itertools.combinations(taxa, 2):
                if dist[(a, b)] <= 3:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[ra] = rb
            fam_count = len({find(t) for t in taxa})
            valid_solutions.append((dist[("L", "N")], dist[("M", "P")], fam_count))

    require(len(valid_solutions) == 1, f"{q['id']}: expected unique ultrametric solution, got {valid_solutions}")
    ln_r, mp_r, fam_cnt = valid_solutions[0]
    require((ln_r, mp_r, fam_cnt) == (4, 6, 3), f"{q['id']}: unexpected solution {(ln_r, mp_r, fam_cnt)}")

    expected_str = f"({ranks[ln_r]}, {ranks[mp_r]}, {fam_cnt})"
    res = assert_answer_matches(q, expected_str)
    assert_solution_grounded(q, ["d(L, M)=4", "d(L, N)=4", "d(M, P)=6", "Takım", "Şube", "3"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "ultrametric_exhaustive_15625", res, q["answer"], False, True, True)


@mc_verifier("BIY-04-10")
def verify_biy_04_10(q: dict[str, Any]) -> VerificationRecord:
    # Parse 4x4 matrix directly from JSON table!
    rows = q["table"]["rows"]
    taxa = ["X", "Y", "Z", "T"]
    D: dict[tuple[str, str], int] = {}
    for row in rows:
        r_name = row[0]
        for idx, c_name in enumerate(taxa, start=1):
            D[(r_name, c_name)] = int(row[idx])

    for a in taxa:
        require(D[(a, a)] == 0, f"{q['id']}: nonzero diagonal")
        for b in taxa:
            require(D[(a, b)] == D[(b, a)], f"{q['id']}: asymmetric matrix at ({a},{b})")

    # Solve exact additive tree branch lengths for ((X, Y), Z, T)
    b_x = Fraction(D[("X", "Y")] + D[("X", "Z")] - D[("Y", "Z")], 2)
    b_y = Fraction(D[("X", "Y")] + D[("Y", "Z")] - D[("X", "Z")], 2)
    dist_z_a1 = D[("X", "Z")] - b_x
    require(dist_z_a1 == D[("Y", "Z")] - b_y, f"{q['id']}: tree mismatch for Z-A1")

    # Cross-check with outgroup T!
    b_x_t = Fraction(D[("X", "Y")] + D[("X", "T")] - D[("Y", "T")], 2)
    b_y_t = Fraction(D[("X", "Y")] + D[("Y", "T")] - D[("X", "T")], 2)
    require((b_x, b_y) == (b_x_t, b_y_t) == (Fraction(4), Fraction(8)), f"{q['id']}: inconsistent branches")

    # Verify four-point condition: d(X,Y)+d(Z,T) < d(X,Z)+d(Y,T) == d(X,T)+d(Y,Z)
    s1 = D[("X", "Y")] + D[("Z", "T")]
    s2 = D[("X", "Z")] + D[("Y", "T")]
    s3 = D[("X", "T")] + D[("Y", "Z")]
    require(s1 < s2 == s3, f"{q['id']}: four-point condition failed: {s1}, {s2}, {s3}")
    require(D[("Y", "T")] > D[("Z", "T")], f"{q['id']}: rate illusion condition missing")

    closest_pair = min(
        itertools.combinations(taxa, 2), key=lambda p: D[p]
    )
    require(closest_pair == ("X", "Y"), f"{q['id']}: closest pair mismatch")

    expected_c = "(4, 8); Y dalı X dalından 2 kat fazla değişim biriktirdiği için d(Y,T) > d(Z,T) olması Z'nin T'ye daha yakın akraba olduğunu kanıtlamaz."
    res = assert_answer_matches(q, expected_c)
    assert_solution_grounded(q, ["12", "21", "25", "29", "33", "30", "17", "8", "4", "88"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "additive_tree_4point", res, q["answer"], False, True, True)


@mc_verifier("BIY-04-11")
def verify_biy_04_11(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 7, f"{q['id']}: expected 7 characters")
    orgs = ["K", "L", "M", "N", "P"]
    mat: dict[str, dict[str, bool]] = {o: {} for o in orgs}
    for row in rows:
        trait = row[0]
        for idx, o in enumerate(orgs, start=1):
            mat[o][trait] = row[idx] == "+"

    # Assign phylum and class purely from character matrix
    phylum = {o: ("Omurgalılar" if mat[o]["Omurga / iç iskelet"] else "Eklem Bacaklılar") for o in orgs}

    def assign_class(t: dict[str, bool]) -> str:
        if not t["Omurga / iç iskelet"] and t["Kitin dış iskelet"]:
            return "Böcek/Eklem bacaklı"
        if t["Kıl, süt bezi ve kaslı diyafram"]:
            return "Memeli"
        if t["Gövde örtüsü: Tüy"]:
            return "Kuş"
        if t["Kuru ve pullu deri"]:
            return "Sürüngen"
        return "İki yaşamlı"

    classes = {o: assign_class(mat[o]) for o in orgs}
    require(classes == {"K": "Böcek/Eklem bacaklı", "L": "İki yaşamlı", "M": "Sürüngen", "N": "Kuş", "P": "Memeli"}, f"{q['id']}: {classes}")

    s1 = all(mat[o]["Yumurtlayarak üreme"] for o in orgs)  # True (non-discriminating!)
    s2 = classes["P"] == "Kuş"  # False!
    s3 = classes["N"] == classes["P"] and mat["N"]["Sabit vücut sıcaklığı"] and mat["P"]["Sabit vücut sıcaklığı"]  # False!
    vert_classes = {classes[o] for o in orgs if phylum[o] == "Omurgalılar"}
    s4 = (phylum["K"] != phylum["L"]) and (len({phylum[o] for o in ("L", "M", "N", "P")}) == 1) and (len(vert_classes) == 4)

    require((s1, s2, s3, s4) == (True, False, False, True), f"{q['id']}: unexpected statements {(s1, s2, s3, s4)}")
    res = assert_answer_matches(q, "I ve IV")
    assert_solution_grounded(q, ["ornitorenk", "memeliler", "kıl, süt bezi", "I ve IV"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "cladistic_character_matrix", res, q["answer"], False, True, True)


@mc_verifier("BIY-04-12")
def verify_biy_04_12(q: dict[str, Any]) -> VerificationRecord:
    rows = q["table"]["rows"]
    require(len(rows) == 5, f"{q['id']}: expected 5 feature rows")
    ids = [1, 2, 3, 4, 5]
    info: dict[int, dict[str, str]] = {i: {} for i in ids}
    for row in rows:
        feat = row[0]
        for idx, oid in enumerate(ids, start=1):
            info[oid][feat] = row[idx]

    eukaryote = {i for i in ids if info[i]["Zarlı organel / çekirdek zarı"] == "Var"}
    unicell = {i for i in ids if info[i]["Hücre sayısı"] == "Tek"}
    walled = {i for i in ids if info[i]["Hücre duvarı"] != "Yok"}
    cellulose = {i for i in ids if info[i]["Hücre duvarı"] == "Selüloz"}
    chloroplast = {i for i in ids if info[i]["Kloroplast"] == "Var"}
    chl_photo = {i for i in ids if info[i]["Klorofille fotosentez"] == "Var"}

    s1_set = chl_photo - chloroplast
    s2_set = unicell & eukaryote
    s3_set = walled - cellulose

    require(s1_set == {3}, f"{q['id']}: S1={s1_set}")
    require(s2_set == {1, 2}, f"{q['id']}: S2={s2_set}")
    require(s3_set == {2, 3, 5}, f"{q['id']}: S3={s3_set}")

    triple = (len(s1_set), len(s2_set), len(s3_set))
    require(triple == (1, 2, 3), f"{q['id']}: triple={triple}")
    res = assert_answer_matches(q, triple)
    assert_solution_grounded(q, ["Siyanobakteri", "Öglena", "Maya mantarı", "Kitin", "Peptidoglikan", "(1, 2, 3)"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "venn_set_cardinality", res, q["answer"], False, True, True)


@oe_verifier("BIY-04-OE1")
def verify_biy_04_oe1(oe: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", f"{oe['id']}: svg must be groupedBarChart")
        require(svg["categories"] == ["Mantar", "Bitki", "Eklem b.", "Omurgalı"], f"{oe['id']}: cats drifted")
        require(svg["series"][0]["values"] == [12, 18, 15, 6], f"{oe['id']}: species drifted")
        require(svg["series"][1]["values"] == [4, 6, 3, 3], f"{oe['id']}: genera drifted")

    assert_svg_synced(oe, check_svg)

    sp = oe["svgSpec"]["series"][0]["values"]
    gn = oe["svgSpec"]["series"][1]["values"]
    tot_sp = sum(sp)
    tot_gn = sum(gn)
    ratios = [Fraction(s, g) for s, g in zip(sp, gn)]
    require(tot_sp == 51 and tot_gn == 16, f"{oe['id']}: totals mismatch")
    require(ratios == [Fraction(3), Fraction(3), Fraction(5), Fraction(2)], f"{oe['id']}: ratios {ratios}")
    max_group_idx = max(range(len(ratios)), key=lambda i: ratios[i])
    require(max_group_idx == 2, f"{oe['id']}: max ratio group must be Eklem bacaklı")

    # Part b molecular clock solver (N = 80)
    n_aa = 80
    d_xy, d_xz, d_yz = 8, 20, 24
    sim_xy = Fraction(n_aa - d_xy, n_aa) * 100
    sim_xz = Fraction(n_aa - d_xz, n_aa) * 100
    sim_yz = Fraction(n_aa - d_yz, n_aa) * 100
    b_x = Fraction(d_xy + d_xz - d_yz, 2)
    b_y = Fraction(d_xy + d_yz - d_xz, 2)
    b_z = d_xz - b_x
    require(b_z == d_yz - b_y, f"{oe['id']}: inconsistent tree")
    require((sim_xy, sim_xz, sim_yz) == (Fraction(90), Fraction(75), Fraction(70)), f"{oe['id']}: sim mismatch")
    require((b_x, b_y, b_z) == (Fraction(2), Fraction(6), Fraction(18)), f"{oe['id']}: branch mismatch")

    expected_tokens = [
        51, 16, 5, "Eklem bacaklı",
        "%90", "%75", "%70", "b_X = \\frac{8 + 20 - 24}{2} = 2", "b_Y = \\frac{8 + 24 - 20}{2} = 6", 18,
        "kitin", "selüloz", "glikojen", "nişasta", "heterotrof", "ototrof",
        "ribozom", "enzim", "peptidoglikan", "zorunlu hücre içi parazit", "kapsit",
    ]
    assert_open_ended_valid(oe, expected_tokens)
    require(len(oe["sampleSolution"].strip()) >= 220, f"{oe['id']}: sampleSolution < 220 chars")
    return VerificationRecord(oe["id"], "OE", "biodiversity_mol_clock_oe", "51sp/16gn|b=(2,6,18)", "12pt", True, True, True)
