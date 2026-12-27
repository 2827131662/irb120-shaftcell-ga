"""Precedence-feasible multiset-permutation GA with a priority-list decoder."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .config import GAConfig, OPS_PER_UNIT
from .workstation import ScheduleResult, WorkstationModel


class Evaluator:
    """Cache expensive schedule decodes across generations and independent seeds."""

    def __init__(self, model: WorkstationModel) -> None:
        self.model = model
        self.cache: Dict[Tuple[int, ...], float] = {}
        self.results: Dict[Tuple[int, ...], ScheduleResult] = {}
        self.calls = 0

    def __call__(self, chromosome: Sequence[int]) -> float:
        key = tuple(int(x) for x in chromosome)
        self.calls += 1
        if key not in self.cache:
            result = self.model.evaluate_priority(key)
            self.results[key] = result
            self.cache[key] = self.model.score_result(result)
        return self.cache[key]

    def result(self, chromosome: Sequence[int]) -> ScheduleResult:
        key = tuple(int(x) for x in chromosome)
        self(key)
        return self.results[key]


@dataclass
class GAResult:
    best_chromosome: List[int]
    best_score: float
    best_result: ScheduleResult
    history_best: List[float]
    history_mean: List[float]
    evaluations: int
    runtime_s: float
    seed: int
    config: dict


def random_chromosome(units: int, rng: np.random.Generator) -> List[int]:
    genes = [u for u in range(units) for _ in range(OPS_PER_UNIT)]
    rng.shuffle(genes)
    return [int(x) for x in genes]


def order_crossover(
    parent_a: Sequence[int], parent_b: Sequence[int], rng: np.random.Generator
) -> List[int]:
    """Order crossover (OX) for sequences with repeated, exactly counted labels."""
    n = len(parent_a)
    left, right = sorted(rng.choice(n, size=2, replace=False).tolist())
    child: List[Optional[int]] = [None] * n
    child[left : right + 1] = parent_a[left : right + 1]
    used = [0] * (max(parent_a) + 1)
    for value in parent_a[left : right + 1]:
        used[value] += 1
    need = [0] * (max(parent_a) + 1)
    for value in parent_a:
        need[value] += 1
    # Walk parent_b and consume missing counts; duplicate labels need count-aware OX.
    used = [0] * (max(parent_a) + 1)
    for value in parent_a[left : right + 1]:
        used[value] += 1
    pos = 0
    for i in range(n):
        if i >= left and i <= right:
            continue
        while pos < len(parent_b):
            value = parent_b[pos]
            pos += 1
            if used[value] < need[value]:
                used[value] += 1
                child[i] = value
                break
    return [int(x) for x in child]


def swap_mutation(
    chromosome: Sequence[int], rng: np.random.Generator, attempts: int = 20
) -> List[int]:
    """Swap two genes carrying different unit ids; counts remain unchanged."""
    child = list(chromosome)
    n = len(child)
    if len(set(child)) < 2:
        return child
    for _ in range(attempts):
        i, j = rng.integers(0, n, size=2)
        if child[int(i)] != child[int(j)]:
            child[int(i)], child[int(j)] = child[int(j)], child[int(i)]
            break
    return child


def tournament_selection(
    population: Sequence[Sequence[int]],
    fitness: Sequence[float],
    size: int,
    rng: np.random.Generator,
) -> List[int]:
    idx = rng.choice(len(population), size=min(size, len(population)), replace=False)
    winner = min(idx.tolist(), key=lambda i: fitness[i])
    return list(population[winner])


def run_ga(
    model: WorkstationModel,
    config: Optional[GAConfig] = None,
    evaluator: Optional[Evaluator] = None,
    initial_population: Optional[Sequence[Sequence[int]]] = None,
    callback: Optional[Callable[[int, float, float], None]] = None,
) -> GAResult:
    cfg = config or GAConfig(seed=model.params.seed)
    rng = np.random.default_rng(cfg.seed)
    ev = evaluator or Evaluator(model)
    units = model.params.units
    if initial_population is None:
        population = [random_chromosome(units, rng) for _ in range(cfg.population)]
    else:
        population = [list(map(int, x)) for x in initial_population]
        if len(population) != cfg.population:
            raise ValueError("initial_population must match cfg.population")
    for chromosome in population:
        if sorted(chromosome) != sorted([u for u in range(units) for _ in range(OPS_PER_UNIT)]):
            raise ValueError("invalid chromosome in initial population")

    started = perf_counter()
    calls_before = ev.calls
    fitness = [ev(x) for x in population]
    best_idx = int(np.argmin(fitness))
    best_chromosome = list(population[best_idx])
    best_score = float(fitness[best_idx])
    history_best = [best_score]
    history_mean = [float(np.mean(fitness))]
    if callback:
        callback(0, history_best[0], history_mean[0])
    stagnant = 0
    for generation in range(1, cfg.generations + 1):
        order = np.argsort(fitness).tolist()
        elites = [list(population[i]) for i in order[: cfg.elite]]
        children: List[List[int]] = elites
        while len(children) < cfg.population:
            parent_a = tournament_selection(population, fitness, cfg.tournament, rng)
            parent_b = tournament_selection(population, fitness, cfg.tournament, rng)
            if rng.random() < cfg.crossover_rate:
                child = order_crossover(parent_a, parent_b, rng)
            else:
                child = parent_a
            if rng.random() < cfg.mutation_rate:
                child = swap_mutation(child, rng)
            children.append(child)
        population = children
        fitness = [ev(x) for x in population]
        gen_best_idx = int(np.argmin(fitness))
        gen_best = float(fitness[gen_best_idx])
        if gen_best < best_score - 1e-9:
            best_score = gen_best
            best_chromosome = list(population[gen_best_idx])
            stagnant = 0
        else:
            stagnant += 1
        history_best.append(best_score)
        history_mean.append(float(np.mean(fitness)))
        if callback:
            callback(generation, history_best[-1], history_mean[-1])
        if cfg.stagnation and stagnant >= cfg.stagnation:
            break
    runtime = perf_counter() - started
    best_result = ev.result(best_chromosome)
    return GAResult(
        best_chromosome=best_chromosome,
        best_score=best_score,
        best_result=best_result,
        history_best=history_best,
        history_mean=history_mean,
        evaluations=ev.calls - calls_before,
        runtime_s=runtime,
        seed=cfg.seed,
        config=cfg.as_dict(),
    )
