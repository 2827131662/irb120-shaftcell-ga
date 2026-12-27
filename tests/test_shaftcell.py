"""Fast, deterministic checks of geometry, GA operators and schedule invariants."""

from __future__ import annotations

import unittest

import numpy as np

from shaftcell.config import GAConfig, ModelParams, OPS_PER_UNIT
from shaftcell.genetic import (
    Evaluator,
    order_crossover,
    random_chromosome,
    run_ga,
    swap_mutation,
)
from shaftcell.kinematics import (
    forward_kinematics,
    kinematic_checks,
    synchronized_move_time,
    trapezoid_time,
)
from shaftcell.workstation import (
    WorkstationModel,
    round_robin_chromosome,
    sequential_chromosome,
)


class TestKinematics(unittest.TestCase):
    def test_zero_pose_matches_published_geometry(self) -> None:
        flange = forward_kinematics(np.zeros(6))[:3, 3]
        np.testing.assert_allclose(flange, [0.374, 0.0, 0.630], atol=1e-9)

    def test_all_taught_configurations_are_valid_and_consistent(self) -> None:
        checks = kinematic_checks()
        self.assertLess(checks["flange_zero_error_m"], 1e-9)
        self.assertGreater(checks["min_transfer_clearance_m"], 0.20)
        self.assertLess(checks["max_transfer_radius_m"], 0.58)
        for row in checks["stations"]:
            self.assertTrue(row["within_limits"], row["station"])
            self.assertLess(row["contact_error_m"], 0.002, row["station"])
        self.assertGreater(checks["min_joint_margin_deg"], 10.0)

    def test_trapezoidal_profile(self) -> None:
        t, peak = trapezoid_time(0.1, 1.0, 1.0)
        self.assertAlmostEqual(t, 2.0 * np.sqrt(0.1), places=9)
        self.assertAlmostEqual(peak, np.sqrt(0.1), places=9)
        t, peak = trapezoid_time(3.0, 1.0, 1.0)
        self.assertAlmostEqual(t, 4.0, places=9)
        self.assertAlmostEqual(peak, 1.0, places=9)
        self.assertEqual(trapezoid_time(0.0, 1.0, 1.0), (0.0, 0.0))
        # A synchronized move is limited by its slowest axis.
        q0 = np.zeros(6)
        q1 = np.array([0.1, 1.0, 0.0, 0.0, 0.0, 0.0])
        self.assertAlmostEqual(synchronized_move_time(q0, q1), trapezoid_time(1.0, 250 * np.pi / 180, 250 * np.pi / 180 * 1.6)[0])


class TestGeneticOperators(unittest.TestCase):
    def setUp(self) -> None:
        self.model = WorkstationModel(ModelParams(units=4))
        self.rng = np.random.default_rng(77)

    def test_random_chromosome_is_a_multiset_permutation(self) -> None:
        ch = random_chromosome(4, self.rng)
        self.assertEqual(len(ch), 4 * OPS_PER_UNIT)
        for unit in range(4):
            self.assertEqual(ch.count(unit), OPS_PER_UNIT)

    def test_order_crossover_preserves_counts(self) -> None:
        a = random_chromosome(4, self.rng)
        b = random_chromosome(4, self.rng)
        for seed in range(20):
            child = order_crossover(a, b, np.random.default_rng(seed))
            self.assertEqual(len(child), len(a))
            for unit in range(4):
                self.assertEqual(child.count(unit), OPS_PER_UNIT)

    def test_swap_mutation_only_swaps_two_different_units(self) -> None:
        a = random_chromosome(4, self.rng)
        child = swap_mutation(a, self.rng)
        changed = [i for i, (x, y) in enumerate(zip(a, child)) if x != y]
        self.assertEqual(len(changed), 2)
        self.assertNotEqual(a[changed[0]], a[changed[1]])
        self.assertEqual(sorted(a), sorted(child))

    def test_evaluator_caches_identical_chromosomes(self) -> None:
        ev = Evaluator(self.model)
        ch = round_robin_chromosome(4)
        self.assertEqual(ev(ch), ev(ch))
        self.assertEqual(ev.calls, 2)
        self.assertEqual(len(ev.cache), 1)


class TestSchedules(unittest.TestCase):
    def setUp(self) -> None:
        self.params = ModelParams(units=4)
        self.model = WorkstationModel(self.params)

    def _check_schedule(self, result) -> None:
        self.assertEqual(len(result.operations), 4 * OPS_PER_UNIT)
        self.assertEqual(len(result.press_cycles), 4 * 2)
        by_unit = {u: [] for u in range(4)}
        for event in result.operations:
            by_unit[event.unit].append(event)
            self.assertGreaterEqual(event.end, event.start)
            self.assertGreaterEqual(event.tip_path_m, 0.0)
            self.assertGreater(event.travel_time_s, 0.0)
        for unit, events in by_unit.items():
            self.assertEqual([x.op for x in events], list(range(OPS_PER_UNIT)))
            for earlier, later in zip(events, events[1:]):
                self.assertLessEqual(earlier.end, later.start + 1e-6, unit)
        ordered = sorted(result.operations, key=lambda x: x.start)
        for first, second in zip(ordered, ordered[1:]):
            self.assertLessEqual(first.end, second.start + 1e-6)
        m = result.metrics
        self.assertAlmostEqual(m["robot_busy_s"], sum(x.end - x.start for x in result.operations), places=4)
        self.assertAlmostEqual(m["robot_busy_s"] + m["robot_idle_s"], result.makespan, places=4)
        self.assertAlmostEqual(m["throughput_units_per_h"], 4 * 3600 / result.makespan, places=6)
        self.assertGreaterEqual(m["robot_utilization"], 0.0)
        self.assertLessEqual(m["robot_utilization"], 1.0)

    def test_sequential_baseline(self) -> None:
        result = self.model.execute_sequence(sequential_chromosome(4))
        self._check_schedule(result)
        self.assertEqual(result.executed, [(u, op) for u in range(4) for op in range(OPS_PER_UNIT)])

    def test_priority_decoder_with_two_nest_buffer(self) -> None:
        result = self.model.evaluate_priority(round_robin_chromosome(4))
        self._check_schedule(result)
        self.assertLessEqual(result.metrics["average_buffer_wip"], self.params.fixture_capacity + 1e-9)

    def test_many_random_priority_lists_do_not_deadlock(self) -> None:
        for seed in range(30):
            ch = random_chromosome(4, np.random.default_rng(1000 + seed))
            result = self.model.evaluate_priority(ch)
            self._check_schedule(result)

    def test_invalid_chromosome_rejected(self) -> None:
        bad = sequential_chromosome(4)
        bad[0] = 1
        with self.assertRaises(ValueError):
            self.model.evaluate_priority(bad)


class TestGA(unittest.TestCase):
    def test_reproducible_smoke_improves_baseline(self) -> None:
        model = WorkstationModel(ModelParams(units=4))
        baseline = model.execute_sequence(sequential_chromosome(4))
        cfg = GAConfig(population=28, generations=20, seed=2026)
        first = run_ga(model, cfg)
        second = run_ga(model, cfg)
        self.assertEqual(first.best_chromosome, second.best_chromosome)
        self.assertAlmostEqual(first.best_score, second.best_score, places=9)
        self.assertLess(first.best_result.makespan, baseline.makespan)
        self.assertEqual(len(first.history_best), cfg.generations + 1)


if __name__ == "__main__":
    unittest.main()
