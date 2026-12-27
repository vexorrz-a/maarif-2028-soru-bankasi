"""Mutation / negative meta-test suite proving the verifier catches real defects.

If any deliberate corruption fails to trigger VerificationError, this suite fails.
Runs both deep pilot mutations and cross-subject generic strictness mutations.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from engine import (
    VerificationError,
    assert_answer_matches,
    load_theme_json,
    verify_theme,
    verify_truth_space,
)


def _expect_failure(label: str, fn) -> None:
    try:
        fn()
    except VerificationError as exc:
        print(f"  [MUTATION CAUGHT] {label}: {str(exc)[:110]}")
        return
    raise AssertionError(f"STRICTNESS FAILURE: mutation '{label}' slipped past the verifier!")


def run_generic_theme_mutations(
    label_prefix: str,
    theme_path: Path,
    mc_verifiers: dict[str, Any],
    oe_verifiers: dict[str, Any],
) -> int:
    """Run 4 mandatory negative mutations on any subject's theme to prove strictness."""
    base = load_theme_json(theme_path)
    caught = 0

    # 1. Flipped answer key
    d1 = copy.deepcopy(base)
    q0 = d1["tests"][0]["questions"][0]
    q0["answer"] = "B" if q0["answer"] != "B" else "C"
    _expect_failure(f"{label_prefix}:flipped_answer_key", lambda: verify_theme(d1, mc_verifiers, oe_verifiers))
    caught += 1

    # 2. Missing verifier coverage
    d2 = copy.deepcopy(base)
    d2["tests"][0]["questions"][0]["id"] = f"{base['meta']['themeId']}-99"
    _expect_failure(f"{label_prefix}:missing_verifier", lambda: verify_theme(d2, mc_verifiers, oe_verifiers))
    caught += 1

    # 3. Broken openEnded rubric point sum
    d3 = copy.deepcopy(base)
    d3["openEnded"][0]["rubric"][0]["maxPoints"] += 3
    _expect_failure(f"{label_prefix}:oe_rubric_mismatch", lambda: verify_theme(d3, mc_verifiers, oe_verifiers))
    caught += 1

    # 4. Invalid TYMM code
    d4 = copy.deepcopy(base)
    d4["tests"][0]["questions"][0]["tymmCodes"].append("KB2.99")
    _expect_failure(f"{label_prefix}:invalid_tymm_code", lambda: verify_theme(d4, mc_verifiers, oe_verifiers))
    caught += 1

    return caught


def run_strictness_tests(theme_path: Path, mc_verifiers: dict, oe_verifiers: dict) -> int:
    print("\n=== Running Negative Mutation Strictness Suite ===")
    base = load_theme_json(theme_path)

    # 1. Flipped answer key
    d1 = copy.deepcopy(base)
    q0 = d1["tests"][0]["questions"][0]
    q0["answer"] = "B" if q0["answer"] != "B" else "C"
    _expect_failure("flipped_answer_key", lambda: verify_theme(d1, mc_verifiers, oe_verifiers))

    # 2. Mathematically equivalent distractors (1/2 vs 0.5)
    d2 = copy.deepcopy(base)
    q_eq = d2["tests"][0]["questions"][0]
    q_eq["options"]["A"] = "1/2"
    q_eq["options"]["B"] = "0.5"
    _expect_failure("equivalent_fraction_decimal_options", lambda: assert_answer_matches(q_eq, "1/2"))

    # 3. Missing verifier coverage (unregistered question ID)
    d3 = copy.deepcopy(base)
    d3["tests"][0]["questions"][0]["id"] = "MAT-05-99"
    _expect_failure("missing_verifier_coverage", lambda: verify_theme(d3, mc_verifiers, oe_verifiers))

    # 4. Mutated svgSpec (diagram parameter drifts from stem/solver)
    d4 = copy.deepcopy(base)
    svg_q = next(
        q for grp in d4["tests"] for q in grp["questions"] if isinstance(q.get("svgSpec"), dict)
    )
    svg_type = svg_q["svgSpec"]["type"]
    if svg_type == "flowchart":
        svg_q["svgSpec"]["nodes"][0]["label"] = "BOZUK ETİKET"
    elif svg_type == "dagGraph":
        svg_q["svgSpec"]["edges"][0]["weight"] = 99999
    _expect_failure("svg_spec_drift", lambda: verify_theme(d4, mc_verifiers, oe_verifiers))

    # 5. Broken openEnded rubric point sum
    d5 = copy.deepcopy(base)
    d5["openEnded"][0]["rubric"][0]["maxPoints"] += 3
    _expect_failure("open_ended_rubric_sum_mismatch", lambda: verify_theme(d5, mc_verifiers, oe_verifiers))

    # 6. Invented invalid TYMM code
    d6 = copy.deepcopy(base)
    d6["tests"][0]["questions"][0]["tymmCodes"].append("KB2.99")
    _expect_failure("invalid_tymm_code", lambda: verify_theme(d6, mc_verifiers, oe_verifiers))

    # 7. Corrupted solver output grounding in solution text
    d7 = copy.deepcopy(base)
    q_num = next(
        q for grp in d7["tests"] for q in grp["questions"]
        if q["id"] == "MAT-05-14"
    )
    q_num["solution"] = "Bu çözüm metni yeterince uzun görünmek için doldurulmuştur ancak gerçek hesap sonuçlarını ve ara değerleri kasıtlı olarak gizlemektedir." * 2
    _expect_failure("ungrounded_solution_text", lambda: verify_theme(d7, mc_verifiers, oe_verifiers))

    # 8. Vacuous premise in verify_truth_space
    dummy_q = {
        "id": "MUT-00-01",
        "options": {"A": "p", "B": "q", "C": "r", "D": "s", "E": "t"},
        "answer": "A",
    }
    _expect_failure(
        "vacuous_truth_premise",
        lambda: verify_truth_space(
            dummy_q,
            ["p"],
            lambda w: w["p"] and (not w["p"]),
            {k: (lambda w: True) for k in ("A", "B", "C", "D", "E")},
        ),
    )

    # 9. Mutated DAG edge weight (MAT-05-19 diagram vs solver drift)
    d9 = copy.deepcopy(base)
    q19 = next(q for grp in d9["tests"] for q in grp["questions"] if q["id"] == "MAT-05-19")
    q19["svgSpec"]["edges"][0]["weight"] = 99999
    _expect_failure("dag_edge_weight_drift", lambda: verify_theme(d9, mc_verifiers, oe_verifiers))

    return 9


def run_turkce_strictness(trk_path: Path, mc_verifiers: dict, oe_verifiers: dict) -> int:
    base = load_theme_json(trk_path)
    # 10. Turkish SVG bar value drift
    d10 = copy.deepcopy(base)
    q5 = next(q for grp in d10["tests"] for q in grp["questions"] if q["id"] == "TRK-06-05")
    q5["svgSpec"]["series"][1]["values"][0] = 99
    _expect_failure("trk_svg_data_drift", lambda: verify_theme(d10, mc_verifiers, oe_verifiers))
    return 1
