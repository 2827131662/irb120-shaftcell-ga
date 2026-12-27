"""Command line entry point for the shaft-cell experiment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .config import GAConfig, ModelParams
from .experiments import run_experiment
from .kinematics import kinematic_checks


def _seed_list(text: str) -> List[int]:
    try:
        values = [int(x.strip()) for x in text.split(",") if x.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("seeds must be comma-separated integers") from exc
    if not values:
        raise argparse.ArgumentTypeError("at least one seed is required")
    return values


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shaftcell",
        description="GA task routing and discrete-event simulation for an ABB IRB 120 shaft cell.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run baseline, random search and independent GA replications")
    run.add_argument("--out", default="out", help="output directory (default: out)")
    run.add_argument("--seeds", type=_seed_list, default=list(range(2026, 2034)))
    run.add_argument("--units", type=int, default=6)
    run.add_argument("--population", type=int, default=80)
    run.add_argument("--generations", type=int, default=140)
    run.add_argument("--random-samples", type=int, default=600)
    run.add_argument("--press-a", type=float, default=6.2)
    run.add_argument("--press-b", type=float, default=7.0)
    run.add_argument("--travel-weight", type=float, default=0.04)
    run.add_argument("--flow-weight", type=float, default=0.0)
    run.add_argument("--quiet", action="store_true")
    verify = sub.add_parser("verify", help="print kinematic and payload validation data")
    verify.add_argument("--json", action="store_true", dest="as_json")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "verify":
        result = kinematic_checks()
        result["payload"] = {
            "robot_rated_kg": 3.0,
            "tool_kg": 0.55,
            "max_expected_part_set_kg": 0.82,
            "total_kg": 1.37,
            "mass_margin_kg": 1.63,
            "note": "Mass check only; wrist torque, inertia and centre-of-gravity require validation.",
        }
        if args.as_json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("ABB IRB 120-3/0.6 kinematic and station verification")
            print("zero-pose flange error (m):", round(result["flange_zero_error_m"], 9))
            print("minimum raised-transfer tip clearance (m):", round(result["min_transfer_clearance_m"], 4))
            print("maximum raised-transfer radius (m):", round(result["max_transfer_radius_m"], 4))
            print("minimum station joint-limit margin (deg):", round(result["min_joint_margin_deg"], 2))
            for row in result["stations"]:
                print(
                    f"  {row['station']:7s} limit_ok={row['within_limits']} "
                    f"tip_err={row['contact_error_m']:.4f}m margin={min(row['min_contact_margin_deg'], row['min_approach_margin_deg']):.1f}deg"
                )
            print("payload:", result["payload"])
        return 0
    if args.command == "run":
        params = ModelParams(
            units=args.units,
            press_cycle_a_s=args.press_a,
            press_cycle_b_s=args.press_b,
            travel_weight=args.travel_weight,
            flow_weight=args.flow_weight,
        )
        ga = GAConfig(population=args.population, generations=args.generations)
        run_experiment(
            out_dir=args.out,
            seeds=args.seeds,
            params=params,
            ga_config=ga,
            random_samples=args.random_samples,
            verbose=not args.quiet,
        )
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
