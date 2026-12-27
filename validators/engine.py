"""Strict verification engine for MAARİF 2028 question bank.

Zero-shortcut design:
- Canonical numerical / Fraction / LaTeX / set / boolean equivalence parsing
- Full finite truth-space verification for logic/quantifier items
- Cross-check of question stem, options, answer key, solution tokens, and SVG specs
- 100% question coverage enforcement and tier/key distribution audits
"""

from __future__ import annotations

import itertools
import json
import re
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable

from tymm_registry import (
    ALL_CODE_TOKENS,
    ALAN_CODES,
    EDE_VALUES,
    EGILIM_CODES,
    KB_CODES,
    OKURYAZARLIK_CODES,
    SDB_CODES,
)


class VerificationError(AssertionError):
    """Raised when any mathematical, logical, structural, or TYMM invariant fails."""


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise VerificationError(msg)


@dataclass
class VerificationRecord:
    item_id: str
    tier: str
    method: str
    computed: str
    answer_key: str
    svg_checked: bool
    solution_grounded: bool
    passed: bool


def load_theme_json(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def strip_math_delimiters(text: str) -> str:
    s = text.strip()
    s = s.replace("$", "")
    s = s.replace("\\left", "").replace("\\right", "")
    s = s.replace("\\cdot", "*").replace("\\times", "*")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_canonical_value(raw: str) -> Any:
    """Parse an option string into a canonical comparable Python value if numeric/set/tuple/bool.

    Detects mathematical equivalence such as:
    '1/2' == '0.5' == '$\\frac{2}{4}$' == '0,50'
    """
    s = strip_math_delimiters(raw)
    # Normalize Turkish decimal comma only when surrounded by digits (and not a tuple/set)
    if re.fullmatch(r"[+-]?\d+,\d+", s):
        s = s.replace(",", ".")

    # Explicit \frac{a}{b} or -\frac{a}{b}
    m_frac = re.fullmatch(r"([+-]?)\\frac\{([+-]?\d+)\}\{([+-]?\d+)\}", s.replace(" ", ""))
    if m_frac:
        sign, num, den = m_frac.groups()
        val = Fraction(int(num), int(den))
        return -val if sign == "-" else val

    # Plain integer
    if re.fullmatch(r"[+-]?\d+", s):
        return Fraction(int(s), 1)

    # Plain decimal
    if re.fullmatch(r"[+-]?\d+\.\d+", s):
        return Fraction(s)

    # Simple rational a/b
    m_rat = re.fullmatch(r"([+-]?\d+)\s*/\s*([+-]?\d+)", s)
    if m_rat:
        return Fraction(int(m_rat.group(1)), int(m_rat.group(2)))

    # Set notation {1, 2, 3}
    m_set = re.fullmatch(r"\\?\{([^}]*)\\?\}", s)
    if m_set:
        inner = m_set.group(1).strip()
        if not inner:
            return ("set", frozenset())
        parts = [p.strip() for p in inner.split(",")]
        return ("set", frozenset(parse_canonical_value(p) for p in parts))

    # Ordered tuple (a, b) or (a, b, c)
    m_tup = re.fullmatch(r"\(([^)]+)\)", s)
    if m_tup and "," in m_tup.group(1):
        parts = [p.strip() for p in m_tup.group(1).split(",")]
        return ("tuple", tuple(parse_canonical_value(p) for p in parts))

    # Normalized fallback string
    norm = re.sub(r"\s+", " ", s).strip()
    return ("str", norm)


def assert_unique_options(q: dict[str, Any]) -> None:
    opts = q["options"]
    keys = set(opts.keys())
    if keys != {"A", "B", "C", "D", "E"}:
        raise VerificationError(f"{q['id']}: options keys must be A..E, got {keys}")

    seen_raw: dict[str, str] = {}
    seen_canon: dict[Any, str] = {}
    for k in ("A", "B", "C", "D", "E"):
        val = opts[k]
        if not isinstance(val, str) or not val.strip():
            raise VerificationError(f"{q['id']}: option {k} is empty")
        norm_raw = strip_math_delimiters(val)
        if norm_raw in seen_raw:
            raise VerificationError(
                f"{q['id']}: duplicate literal option {k} and {seen_raw[norm_raw]}: {val!r}"
            )
        seen_raw[norm_raw] = k

        canon = parse_canonical_value(val)
        if canon in seen_canon:
            raise VerificationError(
                f"{q['id']}: mathematically equivalent options {k} ({val!r}) and "
                f"{seen_canon[canon]} ({opts[seen_canon[canon]]!r})"
            )
        seen_canon[canon] = k


def _to_canonical(v: Any) -> Any:
    if isinstance(v, bool):
        return ("str", "Doğru" if v else "Yanlış")
    if isinstance(v, int):
        return Fraction(v, 1)
    if isinstance(v, Fraction):
        return v
    if isinstance(v, set) or isinstance(v, frozenset):
        return ("set", frozenset(_to_canonical(x) for x in v))
    if isinstance(v, tuple):
        return ("tuple", tuple(_to_canonical(x) for x in v))
    if isinstance(v, str):
        return parse_canonical_value(v)
    return v


def assert_answer_matches(
    q: dict[str, Any],
    computed_value: Any,
    extractor: Callable[[str], Any] | None = None,
) -> str:
    """Assert q['options'][q['answer']] matches computed_value AND no other option matches."""
    assert_unique_options(q)
    ans_key = q["answer"]
    target = _to_canonical(computed_value)

    matches = []
    for k in ("A", "B", "C", "D", "E"):
        opt_raw = q["options"][k]
        parsed = _to_canonical(extractor(opt_raw)) if extractor else parse_canonical_value(opt_raw)
        if parsed == target:
            matches.append(k)

    if matches != [ans_key]:
        raise VerificationError(
            f"{q['id']}: expected unique option match on {ans_key!r} for computed={computed_value!r}, "
            f"but matched={matches} (options={q['options']})"
        )
    return str(computed_value)


def verify_truth_space(
    q: dict[str, Any],
    var_names: list[str],
    premise_fn: Callable[[dict[str, bool]], bool],
    option_fns: dict[str, Callable[[dict[str, bool]], bool]],
    mode: str = "always_true_under_premise",
) -> str:
    """Exhaustively enumerate all 2^n truth assignments and verify logical uniqueness.

    Modes:
    - 'always_true_under_premise': finds all models satisfying premise_fn; requires >=1 model;
      exact answer option must be True on ALL valid models, every other option must fail on >=1 valid model.
    - 'equivalent_to_premise': option has identical truth set to premise_fn across all 2^n assignments,
      and every other option differs on at least one assignment.
    """
    assert_unique_options(q)
    if set(option_fns.keys()) != {"A", "B", "C", "D", "E"}:
        raise VerificationError(f"{q['id']}: option_fns must define A..E")

    all_worlds = [
        dict(zip(var_names, vals))
        for vals in itertools.product([False, True], repeat=len(var_names))
    ]
    valid_worlds = [w for w in all_worlds if premise_fn(w)]
    if not valid_worlds:
        raise VerificationError(
            f"{q['id']}: vacuous premise detected (0 satisfying worlds among {len(all_worlds)} assignments)"
        )

    ans_key = q["answer"]
    matching_keys = []
    if mode == "always_true_under_premise":
        for k in ("A", "B", "C", "D", "E"):
            if all(option_fns[k](w) for w in valid_worlds):
                matching_keys.append(k)
    elif mode == "equivalent_to_premise":
        premise_vec = [bool(premise_fn(w)) for w in all_worlds]
        for k in ("A", "B", "C", "D", "E"):
            opt_vec = [bool(option_fns[k](w)) for w in all_worlds]
            if opt_vec == premise_vec:
                matching_keys.append(k)
    else:
        raise VerificationError(f"{q['id']}: unknown truth verification mode {mode}")

    if matching_keys != [ans_key]:
        raise VerificationError(
            f"{q['id']}: truth-space check expected unique match [{ans_key}], got {matching_keys} "
            f"(valid_worlds={len(valid_worlds)}/{len(all_worlds)})"
        )
    return f"{len(valid_worlds)}/{len(all_worlds)} models"


def assert_solution_grounded(q: dict[str, Any], required_tokens: list[str | int | Fraction]) -> None:
    sol = q.get("solution", "")
    if len(sol.strip()) < 120:
        raise VerificationError(f"{q['id']}: solution too short ({len(sol.strip())} chars < 120)")
    for tok in required_tokens:
        if isinstance(tok, Fraction):
            candidates = (
                [str(tok.numerator)]
                if tok.denominator == 1
                else [f"{tok.numerator}/{tok.denominator}", f"\\frac{{{tok.numerator}}}{{{tok.denominator}}}"]
            )
        else:
            candidates = [str(tok)]
        if not any(c in sol for c in candidates):
            raise VerificationError(
                f"{q['id']}: solution text missing solver token {candidates!r}"
            )


def assert_svg_synced(q: dict[str, Any], check_fn: Callable[[dict[str, Any]], None]) -> None:
    svg = q.get("svgSpec")
    if not isinstance(svg, dict) or "type" not in svg:
        raise VerificationError(f"{q['id']}: expected svgSpec object")
    check_fn(svg)


def assert_open_ended_valid(
    scenario: dict[str, Any],
    expected_tokens: list[str | int | Fraction],
) -> None:
    sid = scenario["id"]
    total = scenario["totalPoints"]
    part_sum = sum(p["points"] for p in scenario["parts"])
    if part_sum != total:
        raise VerificationError(f"{sid}: parts point sum {part_sum} != totalPoints {total}")

    rubric_sum = sum(r["maxPoints"] for r in scenario["rubric"])
    if rubric_sum != total:
        raise VerificationError(f"{sid}: rubric maxPoints sum {rubric_sum} != totalPoints {total}")

    for crit in scenario["rubric"]:
        level_pts = [lv["points"] for lv in crit["levels"]]
        if max(level_pts) != crit["maxPoints"]:
            raise VerificationError(
                f"{sid}: criterion {crit['criterion']!r} maxPoints={crit['maxPoints']} "
                f"does not match max level points={max(level_pts)}"
            )
        if 0 not in level_pts:
            raise VerificationError(f"{sid}: criterion {crit['criterion']!r} missing 0-point level")

    sol = scenario.get("sampleSolution", "")
    if len(sol.strip()) < 150:
        raise VerificationError(f"{sid}: sampleSolution too short")
    for tok in expected_tokens:
        s_tok = str(tok.numerator) if isinstance(tok, Fraction) and tok.denominator == 1 else str(tok)
        if s_tok not in sol:
            raise VerificationError(f"{sid}: sampleSolution missing verified token {s_tok!r}")


def validate_tymm_codes(theme_data: dict[str, Any]) -> None:
    badges = theme_data["pusula"]["tymmBadges"]
    for c in badges.get("kb", []):
        if c not in KB_CODES:
            raise VerificationError(f"Pusula invalid KB code: {c!r}")
    for c in badges.get("alan", []):
        if c not in ALAN_CODES:
            raise VerificationError(f"Pusula invalid Alan code: {c!r}")
    for c in badges.get("egilim", []):
        if c not in EGILIM_CODES:
            raise VerificationError(f"Pusula invalid Egilim code: {c!r}")
    for c in badges.get("sdb", []):
        if c not in SDB_CODES:
            raise VerificationError(f"Pusula invalid SDB code: {c!r}")
    for c in badges.get("ede", []):
        if c not in EDE_VALUES:
            raise VerificationError(f"Pusula invalid EDE value: {c!r}")
    for c in badges.get("okuryazarlik", []):
        if c not in OKURYAZARLIK_CODES:
            raise VerificationError(f"Pusula invalid Okuryazarlik code: {c!r}")

    for test_grp in theme_data["tests"]:
        for q in test_grp["questions"]:
            for c in q["tymmCodes"]:
                if c not in ALL_CODE_TOKENS:
                    raise VerificationError(f"{q['id']}: invalid TYMM code {c!r}")

    for oe in theme_data["openEnded"]:
        for c in oe["tymmCodes"]:
            if c not in ALL_CODE_TOKENS:
                raise VerificationError(f"{oe['id']}: invalid TYMM code {c!r}")


def check_text_hygiene(theme_data: dict[str, Any]) -> None:
    """Reject em dashes and unbalanced $ math delimiters across all theme text."""
    serialized = json.dumps(theme_data, ensure_ascii=False)
    if "\u2014" in serialized:
        raise VerificationError("Em dash ('—') detected in theme JSON (violates antislop R-02)")

    def _check_math(loc: str, text: str) -> None:
        # Reject mangled \notin -> otin or literal \n inside prose/math
        if re.search(r"\botin\b", text):
            raise VerificationError(f"{loc}: mangled LaTeX '\\notin' (found 'otin') in {text[:80]!r}")
        if re.search(r"\\n(?![a-zA-Z])", text) or re.search(r"\\n(?=(?:I{1,3}|IV|V|Buna|[a-e]\)))", text):
            raise VerificationError(f"{loc}: literal backslash-n found in {text[:80]!r}")
        # Ignore escaped \$
        cleaned = text.replace("\\$", "")
        if cleaned.count("$") % 2 != 0:
            raise VerificationError(f"{loc}: unbalanced '$' math delimiter in {text[:80]!r}")

    for i, f_txt in enumerate(theme_data["pusula"]["keyFormulas"]):
        _check_math(f"pusula.keyFormulas[{i}]", f_txt)
    for i, t_txt in enumerate(theme_data["pusula"]["trapNotes"]):
        _check_math(f"pusula.trapNotes[{i}]", t_txt)
    for i, lo in enumerate(theme_data["pusula"]["learningOutcomes"]):
        _check_math(f"pusula.learningOutcomes[{i}].text", lo["text"])
        for j, pc in enumerate(lo["processComponents"]):
            _check_math(f"pusula.learningOutcomes[{i}].pc[{j}]", pc)
    for grp in theme_data["tests"]:
        for q in grp["questions"]:
            _check_math(f"{q['id']}.stem", q["stem"])
            for k, v in q["options"].items():
                _check_math(f"{q['id']}.options.{k}", v)
            _check_math(f"{q['id']}.solution", q["solution"])
            _check_math(f"{q['id']}.trapNote", q["trapNote"])
    for oe in theme_data["openEnded"]:
        _check_math(f"{oe['id']}.context", oe["context"])
        for p in oe["parts"]:
            _check_math(f"{oe['id']}.part.{p['label']}", p["prompt"])
        for r_idx, r in enumerate(oe["rubric"]):
            for lv in r["levels"]:
                _check_math(f"{oe['id']}.rubric[{r_idx}].{lv['label']}", lv["descriptor"])
        _check_math(f"{oe['id']}.sampleSolution", oe["sampleSolution"])


def verify_theme(
    theme_data: dict[str, Any],
    mc_verifiers: dict[str, Callable[[dict[str, Any]], VerificationRecord]],
    oe_verifiers: dict[str, Callable[[dict[str, Any]], VerificationRecord]],
) -> list[VerificationRecord]:
    validate_tymm_codes(theme_data)
    check_text_hygiene(theme_data)

    all_questions: list[dict[str, Any]] = []
    seen_stems: set[str] = set()
    tier_counts: Counter[int] = Counter()
    answer_counts: Counter[str] = Counter()

    for grp in theme_data["tests"]:
        for q in grp["questions"]:
            if q["tier"] != grp["tier"]:
                raise VerificationError(
                    f"{q['id']}: question tier {q['tier']} != section tier {grp['tier']}"
                )
            stem_norm = re.sub(r"\s+", " ", q["stem"].strip())
            if stem_norm in seen_stems:
                raise VerificationError(f"{q['id']}: duplicate stem detected")
            seen_stems.add(stem_norm)
            all_questions.append(q)
            tier_counts[q["tier"]] += 1
            answer_counts[q["answer"]] += 1

    total_q = len(all_questions)
    if total_q < 12:
        raise VerificationError(f"Expected >= 12 MC questions per theme, got {total_q}")

    # Difficulty quota: hard-weighted (Tier 1 <= 22%, Tier 3 >= 40%)
    t1_ratio = tier_counts[1] / total_q
    t3_ratio = tier_counts[3] / total_q
    if t1_ratio > 0.22:
        raise VerificationError(f"Tier 1 ratio {t1_ratio:.2%} exceeds 22% limit ({tier_counts})")
    if t3_ratio < 0.40:
        raise VerificationError(f"Tier 3 ratio {t3_ratio:.2%} below 40% minimum ({tier_counts})")

    # Answer key balance across A-E
    min_k = max(2, int(total_q * 0.12))
    max_k = int(total_q * 0.30) + 1
    for k in ("A", "B", "C", "D", "E"):
        cnt = answer_counts[k]
        if not (min_k <= cnt <= max_k):
            raise VerificationError(
                f"Answer key imbalance for {k}: {cnt}/{total_q} outside [{min_k}, {max_k}] ({dict(answer_counts)})"
            )

    # 100% coverage enforcement
    q_ids = {q["id"] for q in all_questions}
    reg_mc = set(mc_verifiers.keys())
    if q_ids != reg_mc:
        raise VerificationError(
            f"MC verifier coverage mismatch! missing={sorted(q_ids - reg_mc)}, orphan={sorted(reg_mc - q_ids)}"
        )

    oe_ids = {oe["id"] for oe in theme_data["openEnded"]}
    reg_oe = set(oe_verifiers.keys())
    if oe_ids != reg_oe:
        raise VerificationError(
            f"OE verifier coverage mismatch! missing={sorted(oe_ids - reg_oe)}, orphan={sorted(reg_oe - oe_ids)}"
        )

    records: list[VerificationRecord] = []
    for q in all_questions:
        rec = mc_verifiers[q["id"]](q)
        if not rec.passed:
            raise VerificationError(f"{q['id']}: verifier returned failed record")
        records.append(rec)

    for oe in theme_data["openEnded"]:
        rec = oe_verifiers[oe["id"]](oe)
        if not rec.passed:
            raise VerificationError(f"{oe['id']}: OE verifier returned failed record")
        records.append(rec)

    return records
