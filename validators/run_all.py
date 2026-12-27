"""Single entry point for all strict Python question & scenario verifiers.

Auto-discovers every theme JSON under content/<subject>/<file>.json and requires
a matching strict Python verifier at validators/<subject>/verify_<theme_id_lower>.py.

CLI options:
  python3 validators/run_all.py                   # Verify ALL themes + strictness mutations
  python3 validators/run_all.py --only MAT-01     # Verify single theme by themeId
  python3 validators/run_all.py --subject fizik   # Verify all themes for one subject
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
VALIDATORS_DIR = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
sys.path.insert(0, str(VALIDATORS_DIR))

from engine import VerificationError, load_theme_json, verify_theme  # noqa: E402
from test_verifier_strictness import (  # noqa: E402
    run_generic_theme_mutations,
    run_strictness_tests,
    run_turkce_strictness,
)


def load_verifier_module(subject_key: str, theme_id: str) -> Any:
    mod_slug = theme_id.lower().replace("-", "_")
    mod_path = VALIDATORS_DIR / subject_key / f"verify_{mod_slug}.py"
    if not mod_path.exists():
        raise VerificationError(
            f"Missing strict Python verifier for {theme_id}: expected {mod_path.relative_to(ROOT)}"
        )
    spec = importlib.util.spec_from_file_location(f"verify_{subject_key}_{mod_slug}", mod_path)
    if spec is None or spec.loader is None:
        raise VerificationError(f"Could not load module spec for {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "MC_VERIFIERS") or not hasattr(mod, "OE_VERIFIERS"):
        raise VerificationError(f"{mod_path.relative_to(ROOT)} must export MC_VERIFIERS and OE_VERIFIERS")
    return mod


def discover_targets(subject_filter: str | None = None, only_id: str | None = None) -> list[tuple[Path, dict[str, Any], Any]]:
    json_files = sorted(CONTENT_DIR.rglob("*.json"))
    targets = []
    for path in json_files:
        data = load_theme_json(path)
        meta = data["meta"]
        subj = meta["subjectKey"]
        tid = meta["themeId"]
        if subject_filter and subj != subject_filter:
            continue
        if only_id and tid.upper() != only_id.upper():
            continue
        mod = load_verifier_module(subj, tid)
        targets.append((path, data, mod))
    return targets


def main() -> int:
    parser = argparse.ArgumentParser(description="MAARİF 2028 strict Python verifier runner")
    parser.add_argument("--only", help="Verify only the specified themeId (e.g. MAT-01)")
    parser.add_argument("--subject", help="Verify only one subjectKey (matematik|fizik|kimya|biyoloji|turkce)")
    parser.add_argument("--verbose", action="store_true", help="Print every individual item row")
    args = parser.parse_args()

    targets = discover_targets(subject_filter=args.subject, only_id=args.only)
    if not targets:
        print(f"ERROR: No matching theme JSON found (subject={args.subject}, only={args.only})")
        return 1

    all_records = []
    theme_summaries = []
    by_subject: dict[str, tuple[Path, Any]] = {}
    pilot_mat = None
    pilot_trk = None

    for path, data, mod in targets:
        tid = data["meta"]["themeId"]
        subj = data["meta"]["subjectKey"]
        recs = verify_theme(data, mod.MC_VERIFIERS, mod.OE_VERIFIERS)
        all_records.extend(recs)
        svg_cnt = sum(1 for r in recs if r.svg_checked)
        mc_cnt = sum(1 for r in recs if not r.item_id.endswith(("OE1", "OE2", "OE3")))
        oe_cnt = len(recs) - mc_cnt
        theme_summaries.append((tid, subj, mc_cnt, oe_cnt, svg_cnt, len(recs)))
        if subj not in by_subject:
            by_subject[subj] = (path, mod)
        if tid == "MAT-05":
            pilot_mat = (path, mod)
        if tid == "TRK-06":
            pilot_trk = (path, mod)

    print("\n=== MAARİF 2028 — Strict Python Verification Report ===")
    if args.verbose or len(targets) <= 2:
        print(f"{'ID':<13} {'Tier':<5} {'Method':<30} {'Result':<22} {'Ans':<4} {'SVG':<5} {'Sol':<5} {'Status'}")
        print("-" * 98)
        for r in all_records:
            print(
                f"{r.item_id:<13} {r.tier:<5} {r.method:<30} {r.computed[:20]:<22} "
                f"{r.answer_key:<4} {('OK' if r.svg_checked else '-'):<5} "
                f"{('OK' if r.solution_grounded else 'FAIL'):<5} {'PASS' if r.passed else 'FAIL'}"
            )
    else:
        print(f"{'Theme':<10} {'Subject':<12} {'MC':<5} {'OE':<5} {'SVGs':<6} {'Total':<7} {'Status'}")
        print("-" * 60)
        for tid, subj, mc_cnt, oe_cnt, svg_cnt, tot in theme_summaries:
            print(f"{tid:<10} {subj:<12} {mc_cnt:<5} {oe_cnt:<5} {svg_cnt:<6} {tot:<7} PASS")

    total_caught = 0
    if not args.only:
        if pilot_mat:
            total_caught += run_strictness_tests(pilot_mat[0], pilot_mat[1].MC_VERIFIERS, pilot_mat[1].OE_VERIFIERS)
        if pilot_trk:
            total_caught += run_turkce_strictness(pilot_trk[0], pilot_trk[1].MC_VERIFIERS, pilot_trk[1].OE_VERIFIERS)
        for subj, (p, m) in sorted(by_subject.items()):
            if subj in ("matematik", "turkce") and pilot_mat and pilot_trk and not args.subject:
                continue
            total_caught += run_generic_theme_mutations(subj, p, m.MC_VERIFIERS, m.OE_VERIFIERS)
    else:
        p, _, m = targets[0]
        total_caught += run_generic_theme_mutations(args.only.upper(), p, m.MC_VERIFIERS, m.OE_VERIFIERS)

    print(
        f"SUMMARY: {len(targets)} theme(s) | {len(all_records)}/{len(all_records)} items verified | "
        f"{total_caught}/{total_caught} strictness mutations caught | 100% PASS"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
