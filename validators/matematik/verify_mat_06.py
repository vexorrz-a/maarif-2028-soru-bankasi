"""Strict independent Python verifiers for Matematik Tema 06 (Sayma Stratejileri).

Covers 100% of MC questions (MAT-06-01 .. MAT-06-18) and ODSGM Open-Ended
scenario (MAT-06-OE1) with dual-method independent combinatorial/algebraic
solvers (brute-force enumeration + exact analytical formulas / DP), SVG
parameter synchronization checks, and solution-grounding assertions.
"""

from __future__ import annotations

import itertools
import math
from collections import defaultdict
from fractions import Fraction
from typing import Any

from engine import (
    VerificationRecord,
    assert_answer_matches,
    assert_open_ended_valid,
    assert_solution_grounded,
    assert_svg_synced,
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


def _legendre(m: int, p: int) -> int:
    total = 0
    while m > 0:
        m //= p
        total += m
    return total


def _expand_laurent_binom(c1: int, e1: int, c2: int, e2: int, n: int) -> dict[int, int]:
    """Expand (c1*x^e1 + c2*x^e2)^n into {exponent: exact_int_coeff}."""
    terms: dict[int, int] = defaultdict(int)
    for r in range(n + 1):
        coeff = math.comb(n, r) * (c1 ** (n - r)) * (c2 ** r)
        exp = e1 * (n - r) + e2 * r
        terms[exp] += coeff
    return dict(terms)


def _mul_laurent(p1: dict[int, int], p2: dict[int, int]) -> dict[int, int]:
    out: dict[int, int] = defaultdict(int)
    for e1, c1 in p1.items():
        for e2, c2 in p2.items():
            out[e1 + e2] += c1 * c2
    return dict(out)


def _count_dag_paths(
    edges: list[tuple[str, str, int]],
    start: str,
    target: str,
    must_visit: str | None = None,
) -> int:
    adj: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for u, v, w in edges:
        adj[u].append((v, w))

    def dfs(node: str, seen_req: bool) -> int:
        if node == must_visit:
            seen_req = True
        if node == target:
            return 1 if (must_visit is None or seen_req) else 0
        return sum(w * dfs(nxt, seen_req) for nxt, w in adj[node])

    return dfs(start, False)


@mc_verifier("MAT-06-01")
def verify_mat_06_01(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all 4-digit distinct permutations from {0..6}
    bf = sum(
        1
        for p in itertools.permutations(range(7), 4)
        if p[0] >= 3 and p[3] % 2 == 0
    )
    # Method 2: Analytical 3-case split (ones=0, ones=2, ones in {4,6})
    c0 = 4 * 5 * 4 * 1
    c2 = 4 * 5 * 4 * 1
    c46 = 3 * 5 * 4 * 2
    analytical = c0 + c2 + c46
    require(bf == analytical == 280, f"MAT-06-01 mismatch: bf={bf}, analytical={analytical}")
    res = assert_answer_matches(q, analytical)
    assert_solution_grounded(q, [80, 120, 280])
    return VerificationRecord(q["id"], f"B{q['tier']}", "perm_enum_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-02")
def verify_mat_06_02(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact big-integer trailing zero count
    big_val = math.factorial(48) + math.factorial(49) + math.factorial(50)
    s_val = str(big_val)
    bf_zeros = len(s_val) - len(s_val.rstrip("0"))

    # Method 2: Factor out 48! -> 48! * 50^2 = 48! * 2^2 * 5^4 and apply Legendre
    v5_48 = _legendre(48, 5)
    v2_48 = _legendre(48, 2)
    v5_total = v5_48 + 4
    v2_total = v2_48 + 2
    legendre_zeros = min(v2_total, v5_total)
    require(v5_48 == 10 and v2_48 == 46, f"MAT-06-02 Legendre base mismatch: v5={v5_48}, v2={v2_48}")
    require(bf_zeros == legendre_zeros == 14, f"MAT-06-02 mismatch: bf={bf_zeros}, leg={legendre_zeros}")
    res = assert_answer_matches(q, legendre_zeros)
    assert_solution_grounded(q, [10, 46, 14])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bigint_and_legendre", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-03")
def verify_mat_06_03(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive scan over n in [5, 500]
    sols = [
        n
        for n in range(5, 500)
        if 0 <= 2 * n - 19 <= n + 2
        and math.comb(n, 3) + 2 * math.comb(n, 4) + math.comb(n, 5) == math.comb(n + 2, 2 * n - 19)
    ]
    # Method 2: Closed-form Pascal reduction C(n+2, 5) = C(n+2, 2n-19)
    n1 = (5 + 19) // 2
    n2 = 19 - 5 + 2
    require(sols == [n1, n2] == [12, 16], f"MAT-06-03 roots mismatch: sols={sols}")
    total = sum(sols)
    require(total == 28, f"MAT-06-03 sum mismatch: {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [12, 16, 28])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pascal_equation_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-04")
def verify_mat_06_04(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all 8! = 40320 linear permutations
    bottles = ("A1", "A2", "A3", "B1", "B2", "T1", "T2", "T3")
    bf = 0
    for perm in itertools.permutations(bottles):
        ib1 = perm.index("B1")
        ib2 = perm.index("B2")
        if abs(ib1 - ib2) != 1:
            continue
        if any(perm[i][0] == "A" and perm[i + 1][0] == "A" for i in range(7)):
            continue
        bf += 1

    # Method 2: Block (2!) * non-acid order (4!) * gap placement P(5, 3)
    analytical = math.factorial(2) * math.factorial(4) * math.perm(5, 3)
    require(bf == analytical == 2880, f"MAT-06-04 mismatch: bf={bf}, analytical={analytical}")
    res = assert_answer_matches(q, analytical)
    assert_solution_grounded(q, [24, 60, 2880])
    return VerificationRecord(q["id"], f"B{q['tier']}", "8_fact_brute_and_gap", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-05")
def verify_mat_06_05(q: dict[str, Any]) -> VerificationRecord:
    expected_edges = [
        ("A", "B", 3),
        ("A", "C", 2),
        ("B", "C", 2),
        ("B", "D", 4),
        ("B", "E", 1),
        ("C", "D", 2),
        ("C", "E", 3),
        ("D", "E", 2),
        ("D", "F", 3),
        ("E", "F", 2),
    ]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-06-05 svg must be dagGraph")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == {"A", "B", "C", "D", "E", "F"}, f"MAT-06-05 nodes mismatch: {node_ids}")
        got_edges = [(e["from"], e["to"], int(e["weight"])) for e in svg["edges"]]
        require(got_edges == expected_edges, f"MAT-06-05 edges mismatch: {got_edges}")

    assert_svg_synced(q, check_svg)

    # Method 1: Recursive DFS path counter
    dfs_d = _count_dag_paths(expected_edges, "A", "F", must_visit="D")
    dfs_tot = _count_dag_paths(expected_edges, "A", "F")

    # Method 2: Topological DP split (A->D) * (D->F)
    w_a = 1
    w_b = w_a * 3
    w_c = w_a * 2 + w_b * 2
    w_d = w_b * 4 + w_c * 2
    w_e = w_b * 1 + w_c * 3 + w_d * 2
    w_f = w_d * 3 + w_e * 2
    d_to_f = 3 + 2 * 2
    dp_d = w_d * d_to_f

    require(w_c == 8 and w_d == 28 and d_to_f == 7, f"MAT-06-05 intermediate mismatch: {(w_c, w_d, d_to_f)}")
    require(dfs_tot == w_f == 250, f"MAT-06-05 total routes mismatch: dfs={dfs_tot}, dp={w_f}")
    require(dfs_d == dp_d == 196, f"MAT-06-05 D-routes mismatch: dfs={dfs_d}, dp={dp_d}")

    res = assert_answer_matches(q, dp_d)
    assert_solution_grounded(q, [8, 12, 16, 28, 7, 196, 250])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_dfs_and_dp", res, q["answer"], True, True, True)


@mc_verifier("MAT-06-06")
def verify_mat_06_06(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all unique permutations of ELEKTRİK
    unique_words = {"".join(p) for p in itertools.permutations("ELEKTRİK")}
    require(len(unique_words) == math.factorial(8) // 4, "Unique word count mismatch")
    bf = sum(1 for w in unique_words if ("EE" in w) and ("KK" not in w))

    # Method 2: Gap method 5! * C(6, 2)
    gap = math.factorial(5) * math.comb(6, 2)
    # Method 3: Complement 7!/2! - 6!
    comp = math.factorial(7) // 2 - math.factorial(6)

    require(bf == gap == comp == 1800, f"MAT-06-06 mismatch: bf={bf}, gap={gap}, comp={comp}")
    res = assert_answer_matches(q, gap)
    assert_solution_grounded(q, [120, 15, 2520, 720, 1800])
    return VerificationRecord(q["id"], f"B{q['tier']}", "word_perm_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-07")
def verify_mat_06_07(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "MAT-06-07 svg must be flowchart")
        labels = {n["id"]: n["label"] for n in svg["nodes"]}
        require("abc" in labels.get("S", ""), "MAT-06-07 S label mismatch")
        require("c mod 2 == 0" in labels.get("D1", ""), "MAT-06-07 D1 label mismatch")
        require("a > b > c" in labels.get("D2", ""), "MAT-06-07 D2 label mismatch")
        require("a < b < c" in labels.get("D3", ""), "MAT-06-07 D3 label mismatch")
        require(labels.get("OK") == "ONAY", "MAT-06-07 OK label mismatch")
        require(labels.get("R1") == "RED" and labels.get("R2") == "RED", "MAT-06-07 RED labels mismatch")
        edge_set = {(e["from"], e["to"], e.get("label", "")) for e in svg["edges"]}
        require(("D1", "D2", "Evet") in edge_set and ("D1", "D3", "Hayır") in edge_set, "MAT-06-07 D1 edges mismatch")
        require(("D2", "OK", "Evet") in edge_set and ("D3", "OK", "Evet") in edge_set, "MAT-06-07 OK edges mismatch")

    assert_svg_synced(q, check_svg)

    # Method 1: Execute exact flowchart on all 900 3-digit natural numbers
    def run_flow(num: int) -> str:
        a = num // 100
        b = (num // 10) % 10
        c = num % 10
        if c % 2 == 0:
            return "ONAY" if (a > b > c) else "RED"
        return "ONAY" if (a < b < c) else "RED"

    bf = sum(1 for n in range(100, 1000) if run_flow(n) == "ONAY")

    # Method 2: Closed-form combinatorial sum across both branches
    branch1 = sum(math.comb(9 - c, 2) for c in (0, 2, 4, 6, 8))
    branch2 = sum(math.comb(c - 1, 2) for c in (1, 3, 5, 7, 9))
    analytical = branch1 + branch2

    require((branch1, branch2) == (70, 50), f"MAT-06-07 branches mismatch: {(branch1, branch2)}")
    require(bf == analytical == 120, f"MAT-06-07 mismatch: bf={bf}, analytical={analytical}")
    res = assert_answer_matches(q, analytical)
    assert_solution_grounded(q, [36, 21, 10, 70, 28, 50, 120])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_enum_and_comb", res, q["answer"], True, True, True)


@mc_verifier("MAT-06-08")
def verify_mat_06_08(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive check of all C(12, 3) = 220 point triples
    pts = [(1, i) for i in range(4)] + [(2, i) for i in range(5)] + [(3, i) for i in range(3)]
    bf = sum(1 for tri in itertools.combinations(pts, 3) if len({p[0] for p in tri}) == 2)

    # Method 2: Direct sum by line with 2 vertices
    direct = math.comb(4, 2) * (5 + 3) + math.comb(5, 2) * (4 + 3) + math.comb(3, 2) * (4 + 5)

    # Method 3: Complement (all triangles - 1-per-line)
    all_tri = math.comb(12, 3) - math.comb(4, 3) - math.comb(5, 3) - math.comb(3, 3)
    comp = all_tri - (4 * 5 * 3)

    require(all_tri == 205, f"MAT-06-08 total triangles mismatch: {all_tri}")
    require(bf == direct == comp == 145, f"MAT-06-08 mismatch: bf={bf}, direct={direct}, comp={comp}")
    res = assert_answer_matches(q, direct)
    assert_solution_grounded(q, [48, 70, 27, 205, 60, 145])
    return VerificationRecord(q["id"], f"B{q['tier']}", "triangle_comb_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-09")
def verify_mat_06_09(q: dict[str, Any]) -> VerificationRecord:
    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-06-09 svg must be groupedBarChart")
        require(svg["categories"] == ["Yazılım", "Donanım", "Veri"], f"MAT-06-09 categories mismatch: {svg['categories']}")
        ser_map = {s["name"]: s["values"] for s in svg["series"]}
        require(ser_map.get("Kıdemli") == [3, 2, 2], f"MAT-06-09 Kıdemli mismatch: {ser_map}")
        require(ser_map.get("Uzman") == [2, 3, 2], f"MAT-06-09 Uzman mismatch: {ser_map}")

    assert_svg_synced(q, check_svg)

    # Method 1: Brute-force all C(14, 4) = 1001 4-engineer committees
    staff = (
        [("Y", "K", i) for i in range(3)]
        + [("Y", "U", i) for i in range(2)]
        + [("D", "K", i) for i in range(2)]
        + [("D", "U", i) for i in range(3)]
        + [("V", "K", i) for i in range(2)]
        + [("V", "U", i) for i in range(2)]
    )
    bf = sum(
        1
        for team in itertools.combinations(staff, 4)
        if len({e[0] for e in team}) == 3 and any(e[1] == "K" for e in team)
    )

    # Method 2: Complement (all >=1 per unit) - (all Uzman with >=1 per unit)
    total_per_unit = math.comb(5, 2) * 5 * 4 + 5 * math.comb(5, 2) * 4 + 5 * 5 * math.comb(4, 2)
    uzman_only = math.comb(2, 2) * 3 * 2 + 2 * math.comb(3, 2) * 2 + 2 * 3 * math.comb(2, 2)
    analytical = total_per_unit - uzman_only

    require((total_per_unit, uzman_only) == (550, 24), f"MAT-06-09 subtotals mismatch: {(total_per_unit, uzman_only)}")
    require(bf == analytical == 526, f"MAT-06-09 mismatch: bf={bf}, analytical={analytical}")
    res = assert_answer_matches(q, analytical)
    assert_solution_grounded(q, [200, 150, 550, 24, 526])
    return VerificationRecord(q["id"], f"B{q['tier']}", "committee_1001_and_comp", res, q["answer"], True, True, True)


@mc_verifier("MAT-06-10")
def verify_mat_06_10(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Direct symbolic ratio solve on (2x^2 - a/x^3)^10
    # General term: C(10,r) * 2^(10-r) * (-a)^r * x^(20 - 5r)
    # x^0 -> r=4; x^5 -> r=3
    coeff_factor = Fraction(math.comb(10, 4) * (2 ** 6), math.comb(10, 3) * (2 ** 7) * (-1))
    require(coeff_factor == Fraction(-7, 8), f"MAT-06-10 coeff factor mismatch: {coeff_factor}")
    a_sol = Fraction(-7, 2) / coeff_factor
    require(a_sol == 4, f"MAT-06-10 a_sol mismatch: {a_sol}")

    # Method 2: Full Laurent expansion verification at a=4 and non-match on other candidates
    exp_at_4 = _expand_laurent_binom(2, 2, -4, -3, 10)
    require(
        Fraction(exp_at_4[0], exp_at_4[5]) == Fraction(-7, 2),
        f"MAT-06-10 expansion ratio mismatch at a=4: {Fraction(exp_at_4[0], exp_at_4[5])}",
    )
    for other_a in (-4, -2, 2, 8):
        e_other = _expand_laurent_binom(2, 2, -other_a, -3, 10)
        require(Fraction(e_other[0], e_other[5]) != Fraction(-7, 2), f"Unexpected match at a={other_a}")

    res = assert_answer_matches(q, a_sol)
    assert_solution_grounded(q, [210, 120, "7}{8", 4])
    return VerificationRecord(q["id"], f"B{q['tier']}", "binom_ratio_and_expand", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-11")
def verify_mat_06_11(q: dict[str, Any]) -> VerificationRecord:
    # Verify telescoping identity up to n=30 explicitly with exact integers
    running = 0
    for k in range(1, 31):
        running += k * math.factorial(k)
        require(running + 1 == math.factorial(k + 1), f"Telescoping failed at k={k}")

    # Method 1: Scan all m = n+1 in [2, 1000] via Legendre
    valid_ns = [m - 1 for m in range(2, 1000) if _legendre(m, 3) - _legendre(m, 5) == 4]
    # Prove upper tail: for m >= 27, v3(m!) - v5(m!) >= 7 > 4
    require(
        all(_legendre(m, 3) - _legendre(m, 5) >= 7 for m in range(27, 1000)),
        "MAT-06-11 upper bound proof failed",
    )
    # Method 2: Direct factorization of (n+1)! for each found n
    for n in valid_ns:
        val = math.factorial(n + 1)
        a_cnt = 0
        tmp = val
        while tmp % 3 == 0:
            tmp //= 3
            a_cnt += 1
        b_cnt = 0
        tmp = val
        while tmp % 5 == 0:
            tmp //= 5
            b_cnt += 1
        require(a_cnt - b_cnt == 4, f"Direct valuation check failed for n={n}")

    require(valid_ns == [19, 24, 25], f"MAT-06-11 valid n mismatch: {valid_ns}")
    total = sum(valid_ns)
    require(total == 68, f"MAT-06-11 sum mismatch: {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [19, 24, 25, 27, 68])
    return VerificationRecord(q["id"], f"B{q['tier']}", "telescope_legendre_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-12")
def verify_mat_06_12(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Inclusion-Exclusion formula
    tot = math.comb(11, 5)
    via_p = math.comb(4, 2) * math.comb(7, 3)
    via_q = math.comb(7, 3) * math.comb(4, 2)
    via_pq = math.comb(4, 2) * math.comb(3, 1) * math.comb(4, 2)
    ie = tot - via_p - via_q + via_pq

    # Method 2: 2D Grid DP
    dp = [[0] * 6 for _ in range(7)]
    dp[0][0] = 1
    for x in range(7):
        for y in range(6):
            if (x, y) in ((0, 0), (2, 2), (4, 3)):
                continue
            dp[x][y] = (dp[x - 1][y] if x > 0 else 0) + (dp[x][y - 1] if y > 0 else 0)

    # Method 3: Brute-force all C(11, 5) = 462 step sequences
    bf = 0
    for up_positions in itertools.combinations(range(11), 5):
        up_set = set(up_positions)
        x = y = 0
        blocked = False
        for step in range(11):
            if step in up_set:
                y += 1
            else:
                x += 1
            if (x, y) in ((2, 2), (4, 3)):
                blocked = True
                break
        if not blocked:
            bf += 1

    require((tot, via_p, via_q, via_pq) == (462, 210, 210, 108), "MAT-06-12 IE terms mismatch")
    require(ie == dp[6][5] == bf == 150, f"MAT-06-12 mismatch: ie={ie}, dp={dp[6][5]}, bf={bf}")
    res = assert_answer_matches(q, ie)
    assert_solution_grounded(q, [462, 210, 108, 150])
    return VerificationRecord(q["id"], f"B{q['tier']}", "grid_ie_dp_brute", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-13")
def verify_mat_06_13(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all 6! = 720 permutations
    bf = 0
    for p in itertools.permutations((1, 2, 3, 4, 5, 6)):
        i1, i2, i3, i4 = p.index(1), p.index(2), p.index(3), p.index(4)
        if i1 < i2 and i3 < i4 and (i2 - i1 > 1) and (i4 - i3 > 1):
            bf += 1

    # Method 2: Inclusion-Exclusion on relative-order universe
    u_size = math.factorial(6) // 4
    e1 = math.factorial(5) // 2
    e2 = math.factorial(5) // 2
    e12 = math.factorial(4)
    ie = u_size - e1 - e2 + e12

    require((u_size, e1, e2, e12) == (180, 60, 60, 24), "MAT-06-13 IE terms mismatch")
    require(bf == ie == 84, f"MAT-06-13 mismatch: bf={bf}, ie={ie}")
    res = assert_answer_matches(q, ie)
    assert_solution_grounded(q, [180, 60, 24, 84])
    return VerificationRecord(q["id"], f"B{q['tier']}", "rel_order_ie_and_brute", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-14")
def verify_mat_06_14(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all 8^5 = 32768 functions A -> B
    bf = sum(
        1
        for f in itertools.product(range(1, 9), repeat=5)
        if f[0] <= f[1] < f[2] <= f[3] < f[4]
    )
    # Method 2: 4-case split
    cases = math.comb(8, 5) + math.comb(8, 4) + math.comb(8, 4) + math.comb(8, 3)
    # Method 3: Bijection shift C(8+2, 5)
    bij = math.comb(10, 5)

    require(bf == cases == bij == 252, f"MAT-06-14 mismatch: bf={bf}, cases={cases}, bij={bij}")
    res = assert_answer_matches(q, bij)
    assert_solution_grounded(q, [56, 70, 252])
    return VerificationRecord(q["id"], f"B{q['tier']}", "func_32768_and_bij", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-15")
def verify_mat_06_15(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all 6^4 = 1296 tuples in [1..6]^4
    bf = sum(1 for t in itertools.product(range(1, 7), repeat=4) if sum(t) == 17)
    # Method 2: Stars-and-bars + Inclusion-Exclusion
    ie = math.comb(16, 3) - 4 * math.comb(10, 3) + 6 * math.comb(4, 3)
    # Method 3: Complementary substitution u_i = 6 - x_i -> sum u_i = 7, 0 <= u_i <= 5
    sym = math.comb(10, 3) - 4 * math.comb(4, 3)

    require(bf == ie == sym == 104, f"MAT-06-15 mismatch: bf={bf}, ie={ie}, sym={sym}")
    res = assert_answer_matches(q, ie)
    assert_solution_grounded(q, [560, 480, 24, 120, 104])
    return VerificationRecord(q["id"], f"B{q['tier']}", "stars_bars_ie_triple", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-16")
def verify_mat_06_16(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Full direct expansion of (x^2 - x^-1)^6 * (x + x^-2)^9
    p1 = _expand_laurent_binom(1, 2, -1, -1, 6)
    p2 = _expand_laurent_binom(1, 1, 1, -2, 9)
    prod_direct = _mul_laurent(p1, p2)
    direct_const = prod_direct.get(0, 0)

    # Method 2: Collapsed expansion (x^3 - x^-3)^6 * (x + x^-2)^3
    p_col1 = _expand_laurent_binom(1, 3, -1, -3, 6)
    p_col2 = _expand_laurent_binom(1, 1, 1, -2, 3)
    prod_col = _mul_laurent(p_col1, p_col2)
    col_const = prod_col.get(0, 0)
    # Analytical check of the two contributing terms
    term1 = 3 * math.comb(6, 3) * ((-1) ** 3)
    term2 = 1 * math.comb(6, 2) * ((-1) ** 2)
    analytical = term1 + term2

    require(prod_direct == prod_col, "MAT-06-16 algebraic collapse identity failed")
    require((term1, term2) == (-60, 15), f"MAT-06-16 term mismatch: {(term1, term2)}")
    require(direct_const == col_const == analytical == -45, f"MAT-06-16 mismatch: {direct_const}")
    res = assert_answer_matches(q, analytical)
    assert_solution_grounded(q, [-60, 15, -45])
    return VerificationRecord(q["id"], f"B{q['tier']}", "laurent_direct_and_collapse", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-17")
def verify_mat_06_17(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Scan n for row (n+1) even-index sum == 512, then direct sum
    valid_ns = [
        n
        for n in range(5, 40)
        if sum(math.comb(n + 1, k) for k in range(0, n + 2, 2)) == 512
    ]
    require(valid_ns == [9], f"MAT-06-17 expected unique n=9, got {valid_ns}")
    n_val = valid_ns[0]
    direct_s = sum(math.comb(k, 3) for k in range(5, n_val + 1))

    # Method 2: Hockey-stick identity C(n+1, 4) - C(3, 3) - C(4, 3)
    hockey_s = math.comb(n_val + 1, 4) - math.comb(3, 3) - math.comb(4, 3)
    require(direct_s == hockey_s == 205, f"MAT-06-17 mismatch: direct={direct_s}, hockey={hockey_s}")
    res = assert_answer_matches(q, hockey_s)
    assert_solution_grounded(q, [512, 9, 210, 205])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pascal_even_and_hockey", res, q["answer"], False, True, True)


@mc_verifier("MAT-06-18")
def verify_mat_06_18(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Execute the exact pseudocode over all 2^8 = 256 8-bit tuples
    sayac = 0
    for bits in itertools.product((0, 1), repeat=8):
        toplam = sum(bits)
        ardisik_bir = any(bits[i] == 1 and bits[i + 1] == 1 for i in range(7))
        if toplam >= 2 and not ardisik_bir:
            sayac += 1

    # Method 2: Gap combinations sum_{k=2..4} C(9-k, k)
    c2, c3, c4 = math.comb(7, 2), math.comb(6, 3), math.comb(5, 4)
    gap_total = c2 + c3 + c4

    # Method 3: State-transition DP (end0, end1) minus k=0 and k=1
    end0, end1 = 1, 1  # length 1
    for _ in range(7):
        end0, end1 = end0 + end1, end0
    all_no_adj = end0 + end1
    dp_total = all_no_adj - 1 - 8

    require((c2, c3, c4) == (21, 20, 5) and all_no_adj == 55, "MAT-06-18 intermediates mismatch")
    require(sayac == gap_total == dp_total == 46, f"MAT-06-18 mismatch: {sayac}, {gap_total}, {dp_total}")
    res = assert_answer_matches(q, sayac)
    assert_solution_grounded(q, [21, 20, 5, 55, 46])
    return VerificationRecord(q["id"], f"B{q['tier']}", "pseudocode_gap_dp_triple", res, q["answer"], False, True, True)


@oe_verifier("MAT-06-OE1")
def verify_mat_06_oe1(oe: dict[str, Any]) -> VerificationRecord:
    expected_edges = [
        ("K", "R1", 2),
        ("K", "R2", 3),
        ("R1", "R3", 3),
        ("R1", "R4", 2),
        ("R2", "R3", 1),
        ("R2", "R4", 2),
        ("R3", "R4", 2),
        ("R3", "H", 3),
        ("R4", "H", 2),
    ]

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-06-OE1 svg must be dagGraph")
        node_ids = {n["id"] for n in svg["nodes"]}
        require(node_ids == {"K", "R1", "R2", "R3", "R4", "H"}, f"MAT-06-OE1 nodes mismatch: {node_ids}")
        got_edges = [(e["from"], e["to"], int(e["weight"])) for e in svg["edges"]]
        require(got_edges == expected_edges, f"MAT-06-OE1 edges mismatch: {got_edges}")

    assert_svg_synced(oe, check_svg)

    # Part a: Total routes K->H and routes through R3 (DFS + DP)
    tot_dfs = _count_dag_paths(expected_edges, "K", "H")
    r3_dfs = _count_dag_paths(expected_edges, "K", "H", must_visit="R3")
    w_r1, w_r2 = 2, 3
    w_r3 = w_r1 * 3 + w_r2 * 1
    w_r4 = w_r1 * 2 + w_r2 * 2 + w_r3 * 2
    tot_dp = w_r3 * 3 + w_r4 * 2
    r3_to_h = 3 + 2 * 2
    r3_dp = w_r3 * r3_to_h
    require(w_r3 == 9 and w_r4 == 28 and r3_to_h == 7, "OE1-a intermediates mismatch")
    require(tot_dfs == tot_dp == 83 and r3_dfs == r3_dp == 63, f"OE1-a mismatch: {(tot_dfs, r3_dfs)}")

    # Part b: 6 distinct tasks, G1&G2 adjacent, G3&G4 NOT adjacent (brute-force + analytical + complement)
    b_bf = sum(
        1
        for p in itertools.permutations((1, 2, 3, 4, 5, 6))
        if abs(p.index(1) - p.index(2)) == 1 and abs(p.index(3) - p.index(4)) > 1
    )
    b_gap = math.factorial(2) * math.factorial(3) * math.perm(4, 2)
    b_comp = math.factorial(2) * math.factorial(5) - math.factorial(2) * math.factorial(2) * math.factorial(4)
    require(b_bf == b_gap == b_comp == 144, f"OE1-b mismatch: {(b_bf, b_gap, b_comp)}")

    # Part c: 12 identical batteries to 4 stations, x1 >= 3, x2,x3,x4 >= 1 (brute-force + stars-and-bars)
    c_bf = sum(1 for t in itertools.product(range(1, 13), repeat=4) if sum(t) == 12 and t[0] >= 3)
    c_sb = math.comb(6 + 4 - 1, 4 - 1)
    require(c_bf == c_sb == 84, f"OE1-c mismatch: {(c_bf, c_sb)}")

    # Part d: (2x^2 - 1/x)^9 -> coeff(x^6) / coeff(x^0) (Laurent expansion + direct general term)
    poly = _expand_laurent_binom(2, 2, -1, -1, 9)
    c_x6 = math.comb(9, 4) * (2 ** 5) * ((-1) ** 4)
    c_x0 = math.comb(9, 6) * (2 ** 3) * ((-1) ** 6)
    require(poly[6] == c_x6 == 4032 and poly[0] == c_x0 == 672, f"OE1-d coeffs mismatch: {(poly[6], poly[0])}")
    ratio = Fraction(c_x6, c_x0)
    require(ratio == 6, f"OE1-d ratio mismatch: {ratio}")

    require(len(oe.get("sampleSolution", "").strip()) >= 220, "MAT-06-OE1 sampleSolution < 220 chars")
    assert_open_ended_valid(oe, [9, 28, 83, 63, 144, 240, 96, 84, 4032, 672, 6])
    return VerificationRecord(
        oe["id"],
        "OE",
        "dag_perm_stars_binom_audit",
        "83/63, 144, 84, 6",
        "12p",
        True,
        True,
        True,
    )
