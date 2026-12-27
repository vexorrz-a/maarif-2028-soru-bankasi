"""Strict independent Python verifiers for Matematik Tema 02 (MAT-02).

Theme: Sayılar II: Sayı Teorisi, Bölünebilme ve EBOB-EKOK.
Every MC question (MAT-02-01 .. MAT-02-18) and the ODSGM Open-Ended scenario
(MAT-02-OE1) is verified via non-tautological dual-method solvers (exact
analytical formulas cross-checked against exhaustive brute-force / simulation),
strict SVG parameter synchronization, and solution token grounding.
"""

from __future__ import annotations

import math
import re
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


def _is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def _positive_divisors(n: int) -> list[int]:
    small: list[int] = []
    large: list[int] = []
    for i in range(1, math.isqrt(n) + 1):
        if n % i == 0:
            small.append(i)
            if i * i != n:
                large.append(n // i)
    return small + large[::-1]


def _tau(n: int) -> int:
    return len(_positive_divisors(n))


def _sigma(n: int) -> int:
    return sum(_positive_divisors(n))


def _vp(n: int, p: int) -> int:
    cnt = 0
    while n % p == 0:
        n //= p
        cnt += 1
    return cnt


def _legendre(n: int, p: int) -> int:
    total = 0
    pk = p
    while pk <= n:
        total += n // pk
        pk *= p
    return total


@mc_verifier("MAT-02-01")
def verify_mat_02_01(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all positive divisors of A = 60^2 * 18^2
    val_a = (60**2) * (18**2)
    divs = _positive_divisors(val_a)
    brute = sum(1 for d in divs if d % 10 == 0 and d % 9 != 0)

    # Method 2: Prime exponent restriction & inclusion-exclusion
    e2, e3, e5 = _vp(val_a, 2), _vp(val_a, 3), _vp(val_a, 5)
    require((e2, e3, e5) == (6, 6, 2), f"Unexpected prime exponents: {(e2, e3, e5)}")
    direct = e2 * 2 * e5
    mult10 = e2 * (e3 + 1) * e5
    mult90 = e2 * (e3 - 1) * e5
    incl_excl = mult10 - mult90

    require(brute == direct == incl_excl == 24, f"Mismatch: {brute}, {direct}, {incl_excl}")
    res = assert_answer_matches(q, brute)
    assert_solution_grounded(q, [24, mult10, mult90])
    return VerificationRecord(q["id"], f"B{q['tier']}", "divisors_dual_check", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-02")
def verify_mat_02_02(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive digit search over 6a43b
    sols = []
    for a in range(10):
        for b in range(10):
            s = f"6{a}43{b}"
            if len(set(s)) == 5 and int(s) % 44 == 0:
                sols.append((a, b, int(s)))
    require(len(sols) == 1, f"Expected unique solution, got {sols}")
    a_sol, b_sol, n_sol = sols[0]

    # Method 2: Analytical 4 and 11 rules
    b_candidates = [b for b in range(10) if (30 + b) % 4 == 0 and b not in {6, 4, 3}]
    require(b_candidates == [2], f"Expected b_candidates=[2], got {b_candidates}")
    a_candidates = [a for a in range(10) if ((b_candidates[0] + 4 + 6) - (3 + a)) % 11 == 0 and a not in {6, 4, 3, b_candidates[0]}]
    require(a_candidates == [9], f"Expected a_candidates=[9], got {a_candidates}")
    require((a_sol, b_sol) == (9, 2) and n_sol == 69432 and n_sol // 44 == 1578, "Analytical mismatch")

    total = a_sol + b_sol
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [total, n_sol, 1578])
    return VerificationRecord(q["id"], f"B{q['tier']}", "div44_exhaustive_mod", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-03")
def verify_mat_02_03(q: dict[str, Any]) -> VerificationRecord:
    g, l = 12, 720
    # Method 1: Exhaustive pair search
    pairs = []
    prod = g * l
    for a in range(g, l + 1, g):
        if prod % a == 0:
            b = prod // a
            if a <= b and math.gcd(a, b) == g and math.lcm(a, b) == l:
                pairs.append((a, b, a + b))
    min_sum_brute = min(p[2] for p in pairs)

    # Method 2: Coprime factor pairs of l/g = 60
    q_val = l // g
    require(q_val == 60, "l/g must be 60")
    coprime_pairs = [(x, q_val // x) for x in _positive_divisors(q_val) if x <= q_val // x and math.gcd(x, q_val // x) == 1]
    min_xy = min(x + y for x, y in coprime_pairs)
    min_sum_anal = g * min_xy

    # Confirm classic trap (72, 120) violates gcd == 12
    require(math.gcd(72, 120) == 24 != g, "Trap check failed")
    require(min_sum_brute == min_sum_anal == 204 and min_xy == 17, "Min sum mismatch")
    res = assert_answer_matches(q, min_sum_brute)
    assert_solution_grounded(q, [60, 17, 144, 204])
    return VerificationRecord(q["id"], f"B{q['tier']}", "gcd_lcm_coprime_opt", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-04")
def verify_mat_02_04(q: dict[str, Any]) -> VerificationRecord:
    w, h = 336, 504
    # Method 1: Brute-force all integers d in (15, 40)
    valid_brute = [d for d in range(16, 40) if w % d == 0 and h % d == 0]
    # Method 2: Divisors of gcd(336, 504)
    g = math.gcd(w, h)
    valid_gcd = [d for d in _positive_divisors(g) if 15 < d < 40]
    require(g == 168 and valid_brute == valid_gcd == [21, 24, 28], f"Valid d mismatch: {valid_brute}")

    best_d = max(valid_brute)
    nx, ny = w // best_d, h // best_d
    tiles = nx * ny
    require((best_d, nx, ny, tiles) == (28, 12, 18, 216), "Tile calculation mismatch")
    res = assert_answer_matches(q, tiles)
    assert_solution_grounded(q, [168, 28, 12, 18, 216])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tiling_bounded_gcd", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-05")
def verify_mat_02_05(q: dict[str, Any]) -> VerificationRecord:
    parsed_init: dict[str, int] = {}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "flowchart", "MAT-02-05 svg must be flowchart")
        nodes = {n["id"]: n for n in svg.get("nodes", [])}
        expected_ids = {"S", "P0", "D1", "END", "P1", "D2", "P2", "P3", "P4"}
        require(set(nodes.keys()) == expected_ids, f"Unexpected flowchart node IDs: {set(nodes.keys())}")
        require(nodes["S"]["label"] == "BAŞLA", "Start node label mismatch")
        require(nodes["D1"]["label"] == "b != 0 ?", "D1 label mismatch")
        require(nodes["END"]["label"] == "YAZDIR a+t", "END label mismatch")
        require(nodes["P1"]["label"] == "q<-a div b, r<-a mod b", "P1 label mismatch")
        require(nodes["D2"]["label"] == "r tek mi?", "D2 label mismatch")
        require(nodes["P2"]["label"] == "t <- t + q", "P2 label mismatch")
        require(nodes["P3"]["label"] == "t <- t + r", "P3 label mismatch")
        require(nodes["P4"]["label"] == "a <- b, b <- r", "P4 label mismatch")

        m = re.fullmatch(r"a<-(\d+),\s*b<-(\d+),\s*t<-(\d+)", nodes["P0"]["label"].strip())
        require(m is not None, f"Invalid P0 init label: {nodes['P0']['label']!r}")
        parsed_init["a"] = int(m.group(1))
        parsed_init["b"] = int(m.group(2))
        parsed_init["t"] = int(m.group(3))
        require((parsed_init["a"], parsed_init["b"], parsed_init["t"]) == (318, 129, 0), "P0 init values drifted")

        edge_pairs = {(e["from"], e["to"], e.get("label", "")) for e in svg.get("edges", [])}
        required_edges = {
            ("S", "P0", ""),
            ("P0", "D1", ""),
            ("D1", "END", "Hayır"),
            ("D1", "P1", "Evet"),
            ("P1", "D2", ""),
            ("D2", "P2", "Evet"),
            ("D2", "P3", "Hayır"),
            ("P2", "P4", ""),
            ("P3", "P4", ""),
            ("P4", "D1", ""),
        }
        require(edge_pairs == required_edges, f"Flowchart edges mismatch: {edge_pairs ^ required_edges}")

    assert_svg_synced(q, check_svg)

    # Execute algorithm directly from SVG initial values
    a, b, t = parsed_init["a"], parsed_init["b"], parsed_init["t"]
    orig_a, orig_b = a, b
    trace = []
    guard = 0
    while b != 0:
        guard += 1
        require(guard < 50, "Infinite loop guard")
        q_val, r_val = divmod(a, b)
        if r_val % 2 == 1:
            t += q_val
        else:
            t += r_val
        a, b = b, r_val
        trace.append((q_val, r_val, t, a, b))

    require(a == math.gcd(orig_a, orig_b) == 3, f"Euclid invariant broken: a={a}")
    require(
        trace == [
            (2, 60, 60, 129, 60),
            (2, 9, 62, 60, 9),
            (6, 6, 68, 9, 6),
            (1, 3, 69, 6, 3),
            (2, 0, 69, 3, 0),
        ],
        f"Unexpected Euclid trace: {trace}",
    )
    out = a + t
    require(out == 72, f"Expected 72, got {out}")
    res = assert_answer_matches(q, out)
    assert_solution_grounded(q, [60, 62, 68, 69, 3, 72])
    return VerificationRecord(q["id"], f"B{q['tier']}", "flowchart_euclid_sim", res, q["answer"], True, True, True)


@mc_verifier("MAT-02-06")
def verify_mat_02_06(q: dict[str, Any]) -> VerificationRecord:
    periods = (14, 20, 28)
    # Method 1: LCM formula
    lcm_h = math.lcm(*periods)
    require(lcm_h == 140, f"Expected lcm=140, got {lcm_h}")
    elapsed_anal = (4 - 1) * lcm_h

    # Method 2: Hour-by-hour simulation to find 4th simultaneous scan
    hits = []
    t_h = 0
    while len(hits) < 4:
        if all(t_h % p == 0 for p in periods):
            hits.append(t_h)
        t_h += 1
    require(hits == [0, 140, 280, 420] and hits[3] == elapsed_anal, f"Hits mismatch: {hits}")

    total_from_tue0 = 15 + hits[3]
    day_offset, hour_of_day = divmod(total_from_tue0, 24)
    days = ["Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar", "Pazartesi"]
    ans_str = f"{days[day_offset % 7]} {hour_of_day:02d}.00"
    require((total_from_tue0, day_offset, hour_of_day) == (435, 18, 3), "Clock rollover mismatch")
    require(ans_str == "Cumartesi 03.00", f"Unexpected ans_str: {ans_str}")

    res = assert_answer_matches(q, ans_str)
    assert_solution_grounded(q, [140, 420, 435, 18, "Cumartesi", "03.00"])
    return VerificationRecord(q["id"], f"B{q['tier']}", "lcm_calendar_sim", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-07")
def verify_mat_02_07(q: dict[str, Any]) -> VerificationRecord:
    # Sync with table data directly
    tbl = q.get("table")
    require(isinstance(tbl, dict) and len(tbl.get("rows", [])) == 3, "MAT-02-07 requires 3-row table")
    totals = [int(row[1]) for row in tbl["rows"]]
    rems = [int(row[2]) for row in tbl["rows"]]
    require(totals == [185, 260, 407] and rems == [5, 8, 11], f"Table values drifted: {totals}, {rems}")

    # Method 1: Brute-force all positive integer bottle sizes d
    valid_brute = [d for d in range(1, max(totals) + 1) if all(tot % d == r for tot, r in zip(totals, rems))]

    # Method 2: GCD of (total - remainder) filtered by d > max(rems)
    bottled = [tot - r for tot, r in zip(totals, rems)]
    g = math.gcd(*bottled)
    valid_gcd = [d for d in _positive_divisors(g) if d > max(rems)]
    require(bottled == [180, 252, 396] and g == 36, "Bottled/GCD mismatch")
    require(valid_brute == valid_gcd == [12, 18, 36], f"Valid bottle sizes mismatch: {valid_brute}")

    best_d = min(valid_brute)
    max_bottles = sum(b // best_d for b in bottled)
    require((best_d, max_bottles) == (12, 69), f"Expected (12, 69), got {(best_d, max_bottles)}")
    res = assert_answer_matches(q, max_bottles)
    assert_solution_grounded(q, [180, 252, 396, 36, 12, 69])
    return VerificationRecord(q["id"], f"B{q['tier']}", "table_remainder_gcd", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-08")
def verify_mat_02_08(q: dict[str, Any]) -> VerificationRecord:
    bar_data: dict[str, list[int]] = {}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "groupedBarChart", "MAT-02-08 svg must be groupedBarChart")
        cats = svg.get("categories", [])
        require(cats == ["r = 0", "r = 1", "r = 2", "r = 3", "r = 4", "r = 5"], f"Unexpected categories: {cats}")
        series = svg.get("series", [])
        require(len(series) == 2, "Expected 2 bar series")
        require(series[0]["name"] == "Hat A" and series[1]["name"] == "Hat B", "Series names mismatch")
        v_a = list(series[0]["values"])
        v_b = list(series[1]["values"])
        require(v_a == [12, 8, 14, 9, 10, 7], f"Hat A values drifted: {v_a}")
        require(v_b == [15, 6, 11, 16, 11, 9], f"Hat B values drifted: {v_b}")
        bar_data["A"] = v_a
        bar_data["B"] = v_b

    assert_svg_synced(q, check_svg)

    # Compute directly from SVG bar data
    totals = [bar_data["A"][r] + bar_data["B"][r] for r in range(6)]
    # Method 1: Remainder class selection
    grp_x_rems = [r for r in range(6) if r % 2 == 0 and r % 3 != 0]
    grp_y_rems = [r for r in range(6) if r % 3 == 0 and r % 2 != 0]
    require(grp_x_rems == [2, 4] and grp_y_rems == [3], "Mod-6 class partition mismatch")

    cnt_x = sum(totals[r] for r in grp_x_rems)
    cnt_y = sum(totals[r] for r in grp_y_rems)
    m_val = abs(cnt_x - cnt_y)
    weighted_sum = sum(totals[r] * r for r in grp_x_rems + grp_y_rems)
    k_val = weighted_sum % 6

    # Method 2: Concrete code list simulation (6*(idx+1) + r for each code)
    codes = []
    for r in range(6):
        for idx in range(totals[r]):
            codes.append(6 * (idx + 1) + r)
    sim_x = [c for c in codes if c % 2 == 0 and c % 3 != 0]
    sim_y = [c for c in codes if c % 3 == 0 and c % 2 != 0]
    require(len(sim_x) == cnt_x == 46 and len(sim_y) == cnt_y == 25, "Concrete simulation count mismatch")
    require(sum(sim_x + sim_y) % 6 == k_val == 5, "Concrete simulation mod-6 sum mismatch")
    require(weighted_sum == 209 and m_val == 21, "Intermediate arithmetic mismatch")

    ans = m_val + k_val
    require(ans == 26, f"Expected 26, got {ans}")
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, [46, 25, 21, 209, 5, 26])
    return VerificationRecord(q["id"], f"B{q['tier']}", "svg_bar_mod6_dual", res, q["answer"], True, True, True)


@mc_verifier("MAT-02-09")
def verify_mat_02_09(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact big-integer arithmetic
    big_n = (7192**17) + (3**24) * (5**17)
    exact_rem = big_n % 11

    # Method 2: Alternating digit sum + explicit cyclic period reduction mod 11
    digits_rtl = [int(ch) for ch in str(7192)[::-1]]
    alt_sum = sum(d if i % 2 == 0 else -d for i, d in enumerate(digits_rtl))
    require(alt_sum == -13, f"Expected alt_sum=-13, got {alt_sum}")
    base1 = alt_sum % 11
    require(base1 == 9, f"Expected 7192 mod 11 == 9, got {base1}")

    def cycle_mod11(base: int) -> list[int]:
        cyc = []
        cur = base % 11
        while cur not in cyc:
            cyc.append(cur)
            cur = (cur * base) % 11
        return cyc

    c9, c3, c5 = cycle_mod11(9), cycle_mod11(3), cycle_mod11(5)
    require(len(c9) == len(c3) == len(c5) == 5, "Expected period 5 for 9, 3, 5 mod 11")
    r1 = c9[(17 - 1) % 5]
    r2 = c3[(24 - 1) % 5]
    r3 = c5[(17 - 1) % 5]
    cyc_rem = (r1 + r2 * r3) % 11

    require((r1, r2, r3) == (4, 4, 3) and exact_rem == cyc_rem == 5, f"Mod-11 mismatch: {exact_rem}, {cyc_rem}")
    res = assert_answer_matches(q, exact_rem)
    assert_solution_grounded(q, ["-13", 9, 4, 3, 16, 5])
    return VerificationRecord(q["id"], f"B{q['tier']}", "bigint_and_cycle_mod11", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-10")
def verify_mat_02_10(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force odd prime pairs (p < q)
    found_brute = []
    primes = [x for x in range(3, 150) if _is_prime(x)]
    for i, p in enumerate(primes):
        for q_p in primes[i + 1 :]:
            k_val = 8 * p * q_p
            if _sigma(k_val) == 720:
                found_brute.append((p, q_p, k_val))

    # Method 2: Analytical (p+1)(q+1) = 720 / sigma(8) = 48
    sig8 = _sigma(8)
    require(sig8 == 15 and 720 % sig8 == 0, "sigma(8) check failed")
    target_prod = 720 // sig8
    require(target_prod == 48, "Target product must be 48")
    found_anal = []
    for d in _positive_divisors(target_prod):
        e = target_prod // d
        if d < e:
            p, q_p = d - 1, e - 1
            if p > 2 and q_p > 2 and _is_prime(p) and _is_prime(q_p):
                found_anal.append((p, q_p, 8 * p * q_p))

    require(found_brute == found_anal == [(3, 11, 264), (5, 7, 280)], f"Solutions mismatch: {found_brute}")
    max_k = max(item[2] for item in found_brute)
    digit_sum = sum(int(ch) for ch in str(max_k))
    require((max_k, digit_sum) == (280, 10), f"Unexpected max_k/digit_sum: {(max_k, digit_sum)}")
    res = assert_answer_matches(q, digit_sum)
    assert_solution_grounded(q, [15, 48, 264, 280, 10])
    return VerificationRecord(q["id"], f"B{q['tier']}", "sigma_inverse_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-11")
def verify_mat_02_11(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive prime triple search for p^2 + q^2 + r^2 = 1382
    primes = [x for x in range(2, 50) if _is_prime(x)]
    triples = [
        (p, q_p, r)
        for i, p in enumerate(primes)
        for j, q_p in enumerate(primes[i + 1 :], i + 1)
        for r in primes[j + 1 :]
        if p * p + q_p * q_p + r * r == 1382
    ]
    require(triples == [(2, 3, 37)], f"Expected unique triple (2,3,37), got {triples}")

    # Method 2: Analytical parity + mod 3 deduction
    require(1382 % 2 == 0, "1382 must be even => p=2")
    rem_after_2 = 1382 - 4
    require(rem_after_2 == 1378 and rem_after_2 % 3 == 1, "rem_after_2 mod 3 must be 1 => q=3")
    r_sq = rem_after_2 - 9
    r_val = math.isqrt(r_sq)
    require(r_sq == 1369 and r_val * r_val == r_sq and r_val == 37 and _is_prime(r_val), "r=37 check failed")

    m_val = 2 * 3 * (r_val - 1)
    divs = _positive_divisors(m_val)
    non_prime_divs = [d for d in divs if not _is_prime(d)]
    require(m_val == 216 and len(divs) == 16 and len(non_prime_divs) == 14, "Non-prime divisor count mismatch")
    res = assert_answer_matches(q, len(non_prime_divs))
    assert_solution_grounded(q, [1378, 1369, 37, 216, 16, 14])
    return VerificationRecord(q["id"], f"B{q['tier']}", "prime_parity_mod3_div", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-12")
def verify_mat_02_12(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exact factorial big-integer divisibility 2D search
    big_n = math.factorial(40) + math.factorial(41)
    v2_exact = _vp(big_n, 2)
    v3_exact = _vp(big_n, 3)

    # Method 2: Legendre formula on 40! * 42
    v2_leg = _legendre(40, 2) + _vp(42, 2)
    v3_leg = _legendre(40, 3) + _vp(42, 3)
    require((v2_exact, v3_exact) == (v2_leg, v3_leg) == (39, 19), f"v2/v3 mismatch: {(v2_exact, v3_exact)}")

    feasible = [
        (a, b, a + b)
        for a in range(1, 45)
        for b in range(1, 45)
        if big_n % ((12**a) * (18**b)) == 0
    ]
    best_sum = max(x[2] for x in feasible)
    best_pairs = [(a, b) for a, b, s in feasible if s == best_sum]

    # Verify inequality proof: a + 2b <= 19 and b >= 1 => a + b <= 18
    require(best_sum == 18 and (17, 1) in best_pairs, f"Expected max=18 at (17,1), got {best_sum}, {best_pairs}")
    res = assert_answer_matches(q, best_sum)
    assert_solution_grounded(q, [42, 38, 39, 18, 19, 17])
    return VerificationRecord(q["id"], f"B{q['tier']}", "factorial_2d_opt", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-13")
def verify_mat_02_13(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all divisor pairs of 360
    divs = _positive_divisors(360)
    brute_pairs = [
        (a, b)
        for a in divs
        for b in divs
        if a < b and math.lcm(a, b) == 360 and (a + b) % 6 != 0
    ]
    brute_cnt = len(brute_pairs)

    # Method 2: Multiplicative complement formula
    # 360 = 2^3 * 3^2 * 5^1
    total_ordered = (2 * 3 + 1) * (2 * 2 + 1) * (2 * 1 + 1)
    div6_ordered = (2 * 3 - 1) * (2 * 2 - 1) * (2 * 1 + 1)
    not_div6_ordered = total_ordered - div6_ordered
    require((360 + 360) % 6 == 0, "Diagonal (360,360) must be divisible by 6")
    formula_cnt = not_div6_ordered // 2

    require((total_ordered, div6_ordered, not_div6_ordered) == (105, 45, 60), "Formula intermediates mismatch")
    require(brute_cnt == formula_cnt == 30, f"Pair count mismatch: brute={brute_cnt}, formula={formula_cnt}")
    res = assert_answer_matches(q, brute_cnt)
    assert_solution_grounded(q, [105, 45, 60, 30])
    return VerificationRecord(q["id"], f"B{q['tier']}", "lcm_pairs_complement", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-14")
def verify_mat_02_14(q: dict[str, Any]) -> VerificationRecord:
    edge_w: dict[tuple[str, str], Any] = {}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-02-14 svg must be dagGraph")
        node_ids = {n["id"] for n in svg.get("nodes", [])}
        require(node_ids == {"A", "B", "C", "D", "E", "F"}, f"Unexpected DAG nodes: {node_ids}")
        for e in svg.get("edges", []):
            edge_w[(e["from"], e["to"])] = e["weight"]
        expected = {
            ("A", "B"): 4,
            ("A", "C"): 6,
            ("B", "D"): "x",
            ("C", "E"): "y",
            ("C", "D"): 12,
            ("B", "E"): 45,
            ("D", "F"): 5,
            ("E", "F"): "z",
        }
        require(edge_w == expected, f"DAG edges drifted: {edge_w}")

    assert_svg_synced(q, check_svg)

    # Compute everything directly from SVG weights using Fraction exactness
    k_b = Fraction(edge_w[("A", "B")])
    k_c = Fraction(edge_w[("A", "C")])
    k_d = k_c * Fraction(edge_w[("C", "D")])
    k_e = k_b * Fraction(edge_w[("B", "E")])
    k_f = k_d * Fraction(edge_w[("D", "F")])

    x_val = k_d / k_b
    y_val = k_e / k_c
    z_val = k_f / k_e
    require(x_val.denominator == 1 and y_val.denominator == 1 and z_val.denominator == 1, "Non-integer multipliers")
    x_int, y_int, z_int = int(x_val), int(y_val), int(z_val)

    # Solve gcd(D, E) + lcm(B, C) = 240 both analytically and by brute-force search over A
    coeff = math.gcd(int(k_d), int(k_e)) + math.lcm(int(k_b), int(k_c))
    require(240 % coeff == 0, f"240 not divisible by {coeff}")
    a_anal = 240 // coeff
    a_brute = [
        a
        for a in range(1, 241)
        if math.gcd(int(k_d) * a, int(k_e) * a) + math.lcm(int(k_b) * a, int(k_c) * a) == 240
    ]
    require(a_brute == [a_anal] == [5], f"A mismatch: {a_brute}, {a_anal}")
    require((x_int, y_int, z_int) == (18, 30, 2), f"Unexpected x,y,z: {(x_int, y_int, z_int)}")

    ans = a_anal + x_int + y_int + z_int
    require(ans == 55, f"Expected 55, got {ans}")
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, [72, 180, 360, 18, 30, 2, 36, 12, 5, 55])
    return VerificationRecord(q["id"], f"B{q['tier']}", "dag_multiplier_gcd_lcm", res, q["answer"], True, True, True)


@mc_verifier("MAT-02-15")
def verify_mat_02_15(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force smallest positive N
    n_brute = next(
        n for n in range(1, 5000) if n % 9 == 5 and n % 12 == 8 and n % 15 == 11 and n % 7 == 0
    )

    # Method 2: Analytical N = 180k - 4 with 7 | N
    lcm_val = math.lcm(9, 12, 15)
    require(lcm_val == 180, f"Expected lcm=180, got {lcm_val}")
    k_sol = next(k for k in range(1, 20) if (lcm_val * k - 4) % 7 == 0)
    n_anal = lcm_val * k_sol - 4

    require(k_sol == 5 and n_brute == n_anal == 896 and 896 // 7 == 128, "Simultaneous remainder mismatch")
    dsum = sum(int(ch) for ch in str(n_brute))
    require(dsum == 23, f"Expected digit sum 23, got {dsum}")
    res = assert_answer_matches(q, dsum)
    assert_solution_grounded(q, [180, 5, 896, 128, 23])
    return VerificationRecord(q["id"], f"B{q['tier']}", "crt_lcm_shift_dual", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-16")
def verify_mat_02_16(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Exhaustive brute-force over all nonzero digits a, b, c in 1..9
    sols = []
    for a in range(1, 10):
        for b in range(1, 10):
            for c in range(1, 10):
                n = int(f"{a}43{b}8{c}")
                if n % 8 == 2 and n % 9 == 5 and n % 11 == 3:
                    sols.append((a, b, c, n))
    require(sols == [(9, 6, 2, 943682)], f"Expected unique (9,6,2), got {sols}")

    # Method 2: Verify phantom solution (9, 2, 6) satisfies mod 9 and mod 11 but fails mod 8
    phantom = 943286
    require(phantom % 9 == 5 and phantom % 11 == 3 and phantom % 8 == 6 != 2, "Phantom verification failed")

    a_sol, b_sol, c_sol, n_sol = sols[0]
    ans = a_sol - b_sol + c_sol
    require(ans == 5, f"Expected a - b + c == 5, got {ans}")
    res = assert_answer_matches(q, ans)
    assert_solution_grounded(q, [n_sol, 286, 5])
    return VerificationRecord(q["id"], f"B{q['tier']}", "mod_8_9_11_exhaustive", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-17")
def verify_mat_02_17(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all n in 1..1000
    brute_ns = [n for n in range(1, 1001) if _tau(n) == 12 and _tau(2 * n) == 18 and _tau(3 * n) == 16]
    require(brute_ns[:3] == [90, 126, 198], f"Unexpected smallest 3: {brute_ns[:5]}")

    # Method 2: Analytical Fraction ratio method
    # (a+2)/(a+1) = 18/12 = 3/2 => a = 1; (b+2)/(b+1) = 16/12 = 4/3 => b = 2
    r_a = Fraction(18, 12)
    r_b = Fraction(16, 12)
    a_sol = int(Fraction(1, r_a - 1) - 1)
    b_sol = int(Fraction(1, r_b - 1) - 1)
    require((a_sol, b_sol) == (1, 2), f"Unexpected (a,b): {(a_sol, b_sol)}")
    tau_m = 12 // ((a_sol + 1) * (b_sol + 1))
    require(tau_m == 2, f"Expected tau(m)==2, got {tau_m}")
    primes_ge5 = [p for p in range(5, 50) if _is_prime(p)][:3]
    anal_ns = [(2**a_sol) * (3**b_sol) * p for p in primes_ge5]
    require(anal_ns == brute_ns[:3] == [90, 126, 198], f"Analytical mismatch: {anal_ns}")

    total = sum(anal_ns)
    require(total == 414, f"Expected 414, got {total}")
    res = assert_answer_matches(q, total)
    assert_solution_grounded(q, [90, 126, 198, 414])
    return VerificationRecord(q["id"], f"B{q['tier']}", "tau_ratio_dual_check", res, q["answer"], False, True, True)


@mc_verifier("MAT-02-18")
def verify_mat_02_18(q: dict[str, Any]) -> VerificationRecord:
    # Method 1: Brute-force all n in [1, 200]
    brute_ns = [n for n in range(1, 201) if math.gcd(4 * n + 15, 7 * n + 12) > 1]
    brute_cnt = len(brute_ns)

    # Method 2: Euclidean invariant + inclusion-exclusion
    inv_const = 7 * 15 - 4 * 12
    require(inv_const == 57 == 3 * 19, f"Invariant constant mismatch: {inv_const}")
    s3 = [n for n in range(1, 201) if n % 3 == 0]
    s19 = [n for n in range(1, 201) if n % 19 == 1]
    s57 = [n for n in range(1, 201) if n % 57 == 39]
    incl_excl = len(s3) + len(s19) - len(s57)

    require(len(s3) == 66 and len(s19) == 11 and s57 == [39, 96, 153], "Subset counts mismatch")
    require(set(brute_ns) == (set(s3) | set(s19)), "Brute set != union set")
    require(brute_cnt == incl_excl == 74, f"Count mismatch: brute={brute_cnt}, ie={incl_excl}")
    res = assert_answer_matches(q, brute_cnt)
    assert_solution_grounded(q, [57, 19, 66, 11, 39, 96, 153, 74])
    return VerificationRecord(q["id"], f"B{q['tier']}", "euclid_invariant_ie", res, q["answer"], False, True, True)


@oe_verifier("MAT-02-OE1")
def verify_mat_02_oe1(oe: dict[str, Any]) -> VerificationRecord:
    edge_w: dict[tuple[str, str], int] = {}

    def check_svg(svg: dict[str, Any]) -> None:
        require(svg["type"] == "dagGraph", "MAT-02-OE1 svg must be dagGraph")
        node_ids = {n["id"] for n in svg.get("nodes", [])}
        require(node_ids == {"H1", "H2", "H3", "M", "D1", "D2"}, f"Unexpected OE1 nodes: {node_ids}")
        for e in svg.get("edges", []):
            edge_w[(e["from"], e["to"])] = int(e["weight"])
        expected = {
            ("H1", "M"): 20,
            ("H2", "M"): 24,
            ("H3", "M"): 36,
            ("M", "D1"): 15,
            ("M", "D2"): 25,
        }
        require(edge_w == expected, f"OE1 DAG edge weights drifted: {edge_w}")

    assert_svg_synced(oe, check_svg)

    # Part (a): LCM of H1, H2, H3 periods directly from SVG
    p_in = [edge_w[("H1", "M")], edge_w[("H2", "M")], edge_w[("H3", "M")]]
    lcm_in_min = math.lcm(*p_in)
    require(lcm_in_min == 360 and lcm_in_min % 60 == 0, "Part (a) LCM mismatch")
    lcm_in_hr = lcm_in_min // 60
    meet_hours = list(range(6, 24, lcm_in_hr))
    require(meet_hours == [6, 12, 18] and len(meet_hours) == 3, f"Meet hours mismatch: {meet_hours}")

    # Part (b): Packaging with remainder 6 from 258 and 402, capacity in (10, 40)
    b1, b2 = 258 - 6, 402 - 6
    g_b = math.gcd(b1, b2)
    valid_cap = [d for d in _positive_divisors(g_b) if 10 < d < 40 and d > 6]
    best_cap = max(valid_cap)
    total_containers = b1 // best_cap + b2 // best_cap
    require((b1, b2, g_b, best_cap, total_containers) == (252, 396, 36, 36, 18), "Part (b) mismatch")

    # Part (c): Full 5-line synchronization directly from SVG
    all_periods = list(edge_w.values())
    lcm_all_min = math.lcm(*all_periods)
    require(lcm_all_min == 1800 and lcm_all_min % 60 == 0, "Part (c) LCM mismatch")
    lcm_all_hr = lcm_all_min // 60
    require(lcm_all_hr == 30, f"Expected 30 hours, got {lcm_all_hr}")

    # Part (d): 4a72b distinct digits divisible by 45
    valid_codes = []
    for a in range(10):
        for b in range(10):
            s = f"4{a}72{b}"
            if len(set(s)) == 5 and int(s) % 45 == 0:
                valid_codes.append(int(s))
    require(valid_codes == [40725, 45720, 49725] and len(valid_codes) == 3, f"Part (d) mismatch: {valid_codes}")

    assert_open_ended_valid(
        oe,
        [360, 6, "06.00", "12.00", "18.00", 252, 396, 36, 18, 1800, 30, 40725, 45720, 49725],
    )
    return VerificationRecord(
        oe["id"],
        "OE",
        "dag_lcm_gcd_div45",
        "3x/18h,36/18,30h,3codes",
        "12p",
        True,
        True,
        True,
    )
