"""Reproducible experiment bundle: policies, independent GA runs and summaries."""

from __future__ import annotations

import csv
import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from typing import Dict, List, Optional, Sequence

import numpy as np

from .config import GAConfig, ModelParams, OPS_PER_UNIT, model_snapshot
from .genetic import Evaluator, random_chromosome, run_ga
from .workstation import (
    ScheduleResult,
    WorkstationModel,
    round_robin_chromosome,
    sequential_chromosome,
)


METRIC_COLUMNS = [
    "makespan_s",
    "throughput_units_per_h",
    "avg_cycle_time_s",
    "robot_busy_s",
    "robot_idle_s",
    "robot_utilization",
    "press_processing_s",
    "press_utilization",
    "press_blocking_s",
    "average_buffer_wip",
    "travel_time_s",
    "manipulation_time_s",
    "tip_path_m",
    "joint_equiv_s",
    "average_flow_time_s",
]


def _write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _summary_metrics(result: ScheduleResult, baseline: ScheduleResult) -> Dict[str, float]:
    m = dict(result.metrics)
    b = baseline.metrics
    m["makespan_reduction_pct"] = 100.0 * (b["makespan_s"] - m["makespan_s"]) / b["makespan_s"]
    m["throughput_gain_vs_sequential_pct"] = (
        100.0 * (m["throughput_units_per_h"] - b["throughput_units_per_h"])
        / b["throughput_units_per_h"]
    )
    m["avg_cycle_time_reduction_pct"] = (
        100.0 * (b["avg_cycle_time_s"] - m["avg_cycle_time_s"]) / b["avg_cycle_time_s"]
    )
    m["robot_utilization_gain_pp"] = 100.0 * (
        m["robot_utilization"] - b["robot_utilization"]
    )
    return m


def _policy_row(name: str, result: ScheduleResult, baseline: ScheduleResult) -> dict:
    m = _summary_metrics(result, baseline)
    return {"policy": name, **{k: m[k] for k in METRIC_COLUMNS if k in m}}


def _write_csv(path: Path, rows: Sequence[dict]) -> None:
    if not rows:
        return
    columns: List[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def run_experiment(
    out_dir: str = "out",
    seeds: Sequence[int] = tuple(range(2026, 2034)),
    params: Optional[ModelParams] = None,
    ga_config: Optional[GAConfig] = None,
    random_samples: int = 600,
    verbose: bool = True,
) -> dict:
    """Run all policies and independent GA replications and persist a result bundle."""
    started = perf_counter()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "runs").mkdir(parents=True, exist_ok=True)
    model = WorkstationModel(params or ModelParams())
    units = model.params.units
    evaluator = Evaluator(model)
    baseline = model.execute_sequence(sequential_chromosome(units))
    round_robin = model.evaluate_priority(round_robin_chromosome(units))

    rng = np.random.default_rng(731)
    random_scores: List[float] = []
    random_makespans: List[float] = []
    random_best_chromosome: Optional[List[int]] = None
    random_best_score = float("inf")
    random_best_result: Optional[ScheduleResult] = None
    for _ in range(random_samples):
        ch = random_chromosome(units, rng)
        sc = evaluator(ch)
        random_scores.append(sc)
        res = evaluator.result(ch)
        random_makespans.append(res.makespan)
        if sc < random_best_score:
            random_best_score, random_best_chromosome, random_best_result = sc, ch, res

    per_seed: List[dict] = []
    convergence_rows: List[dict] = []
    ga_results = []
    base_ga = ga_config or GAConfig(seed=model.params.seed)
    for seed in seeds:
        cfg = replace(base_ga, seed=int(seed))
        result = run_ga(model, cfg, evaluator=evaluator)
        ga_results.append(result)
        row = {
            "seed": int(seed),
            "best_score": result.best_score,
            "makespan_s": result.best_result.makespan,
            "throughput_units_per_h": result.best_result.metrics["throughput_units_per_h"],
            "travel_time_s": result.best_result.metrics["travel_time_s"],
            "robot_utilization": result.best_result.metrics["robot_utilization"],
            "eval_calls": result.evaluations,
            "runtime_s": result.runtime_s,
        }
        per_seed.append(row)
        for generation, (best, mean) in enumerate(zip(result.history_best, result.history_mean)):
            convergence_rows.append(
                {"seed": int(seed), "generation": generation, "best_score": best, "mean_score": mean}
            )
        _write_json(out / "runs" / f"seed_{seed}.json", {
            "seed": int(seed),
            "config": result.config,
            "best_score": result.best_score,
            "history_best": result.history_best,
            "history_mean": result.history_mean,
            "schedule": result.best_result.as_dict(),
        })
        if verbose:
            print(
                f"seed={seed}  makespan={result.best_result.makespan:.3f}s  "
                f"units/h={result.best_result.metrics['throughput_units_per_h']:.2f}  "
                f"GEN calls={result.evaluations}"
            )
    if not ga_results:
        raise ValueError("at least one seed is required")
    best_run = min(ga_results, key=lambda x: x.best_score)
    best_result = best_run.best_result
    ga_best_metrics = _summary_metrics(best_result, baseline)

    makespans = np.array([x.best_result.makespan for x in ga_results])
    throughputs = np.array([x.best_result.metrics["throughput_units_per_h"] for x in ga_results])
    travel = np.array([x.best_result.metrics["travel_time_s"] for x in ga_results])
    summary = {
        "model": model_snapshot(),
        "replication": {
            "seeds": [int(x) for x in seeds],
            "ga_config": base_ga.as_dict(),
            "random_samples": random_samples,
            "evaluator_calls": evaluator.calls,
            "unique_chromosomes": len(evaluator.cache),
            "runtime_s": perf_counter() - started,
        },
        "baseline_sequential": {
            "chromosome": baseline.chromosome,
            "metrics": _summary_metrics(baseline, baseline),
        },
        "round_robin_priority": {
            "chromosome": round_robin.chromosome,
            "metrics": _summary_metrics(round_robin, baseline),
        },
        "random_priority": {
            "samples": random_samples,
            "best_score": random_best_score,
            "mean_makespan_s": float(np.mean(random_makespans)),
            "std_makespan_s": float(np.std(random_makespans)),
            "best_makespan_s": float(min(random_makespans)),
            "best_metrics": _summary_metrics(random_best_result, baseline),
            "best_chromosome": random_best_chromosome,
        },
        "ga_per_seed": per_seed,
        "ga_robustness": {
            "makespan_mean_s": float(makespans.mean()),
            "makespan_std_s": float(makespans.std(ddof=0)),
            "throughput_mean_units_per_h": float(throughputs.mean()),
            "throughput_std_units_per_h": float(throughputs.std(ddof=0)),
            "travel_mean_s": float(travel.mean()),
            "best_seed": int(best_run.seed),
        },
        "ga_best": {
            "seed": int(best_run.seed),
            "score": best_run.best_score,
            "chromosome": best_run.best_chromosome,
            "metrics": ga_best_metrics,
        },
        "metric_notes": {
            "makespan_s": "End of the last finished-shaft placement, starting from t=0.",
            "throughput_units_per_h": "Units * 3600 / makespan; batch-average rate, not a shift forecast.",
            "robot_utilization": "Sum of robot operation durations / makespan.",
            "press_utilization": "Sum of automatic press cycle durations / makespan.",
            "press_blocking_s": "Time a finished press cycle waits for the robot to unload it.",
            "tip_path_m": "Sampled tool-tip path length for transfers and pick/place descents.",
            "joint_equiv_s": "Relative sum of axis-wise rest-to-rest move times; not energy in kWh.",
            "average_flow_time_s": "Mean of (last operation end - first operation start) over units.",
        },
    }
    _write_json(out / "summary.json", summary)
    _write_json(out / "best_schedule.json", best_result.as_dict())
    _write_json(out / "best_chromosome.json", {
        "seed": int(best_run.seed),
        "chromosome": best_run.best_chromosome,
        "score": best_run.best_score,
    })
    _write_json(out / "model_snapshot.json", model_snapshot())
    _write_csv(out / "convergence_all_seeds.csv", convergence_rows)
    _write_csv(out / "ga_per_seed.csv", per_seed)
    policy_rows = [
        _policy_row("sequential baseline", baseline, baseline),
        _policy_row("round-robin priority", round_robin, baseline),
        _policy_row("random priority (best of 600)", random_best_result, baseline),
        _policy_row(f"GA best (seed {best_run.seed})", best_result, baseline),
    ]
    _write_csv(out / "policy_comparison.csv", policy_rows)
    if verbose:
        print(
            f"BEST seed={best_run.seed}  sequential={baseline.makespan:.3f}s  "
            f"GA={best_result.makespan:.3f}s  gain={ga_best_metrics['throughput_gain_vs_sequential_pct']:.2f}%"
        )
        print(f"Bundle written to {out.resolve()} in {perf_counter() - started:.2f}s")
    return summary
