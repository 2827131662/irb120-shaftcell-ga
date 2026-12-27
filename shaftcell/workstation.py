"""Resource-constrained decoding of robot priority lists and efficiency metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .config import (
    OPS_PER_UNIT,
    OPERATIONS,
    STATIONS,
    ModelParams,
    OperationSpec,
    StationSpec,
)
from .kinematics import (
    joint_seconds,
    q_from_deg,
    synchronized_move_time,
    tool_tip,
    clearance_and_length,
)


@dataclass
class RobotOperation:
    start: float
    end: float
    unit: int
    op: int
    code: str
    name: str
    source: str
    target: str
    travel_time_s: float
    manipulation_time_s: float
    tip_path_m: float
    joint_equiv_s: float


@dataclass
class PressCycle:
    start: float
    end: float
    unit: int
    stage: str


@dataclass
class ScheduleResult:
    chromosome: List[int]
    executed: List[Tuple[int, int]]
    operations: List[RobotOperation]
    press_cycles: List[PressCycle]
    makespan: float
    metrics: Dict[str, float]

    def as_dict(self) -> dict:
        return {
            "chromosome": self.chromosome,
            "executed": [list(x) for x in self.executed],
            "operations": [asdict(x) for x in self.operations],
            "press_cycles": [asdict(x) for x in self.press_cycles],
            "makespan": self.makespan,
            "metrics": dict(self.metrics),
        }


class _Machine:
    def __init__(self) -> None:
        self.unit: Optional[int] = None
        self.state: str = "FREE"
        self.done: Optional[float] = None

    def clear(self) -> None:
        self.unit, self.state, self.done = None, "FREE", None


class WorkstationModel:
    """One robot, one bearing press, a two-nest assembly buffer and four part trays."""

    def __init__(self, params: Optional[ModelParams] = None) -> None:
        self.params = params or ModelParams()
        self.stations: Dict[str, StationSpec] = STATIONS
        self.ops: Tuple[OperationSpec, ...] = OPERATIONS
        self.q_contact = {k: q_from_deg(v.contact_deg) for k, v in self.stations.items()}
        self.q_approach = {k: q_from_deg(v.approach_deg) for k, v in self.stations.items()}
        self.names = list(self.stations)
        self._build_tables()

    def _build_tables(self) -> None:
        p = self.params
        n = len(self.names)
        self.move_s = [[0.0] * n for _ in range(n)]
        self.move_path_m = [[0.0] * n for _ in range(n)]
        self.move_joint_equiv_s = [[0.0] * n for _ in range(n)]
        for i, a in enumerate(self.names):
            for j, b in enumerate(self.names):
                if i == j:
                    continue
                qa, qb = self.q_approach[a], self.q_approach[b]
                self.move_s[i][j] = synchronized_move_time(qa, qb)
                self.move_joint_equiv_s[i][j] = joint_seconds(qa, qb)
                self.move_path_m[i][j] = clearance_and_length(qa, qb, p.tool_length_m)[
                    "tip_path_m"
                ]
        self._index = {name: i for i, name in enumerate(self.names)}
        self.descend_s = {
            k: synchronized_move_time(self.q_approach[k], self.q_contact[k])
            for k in self.names
        }
        self.descend_equiv_s = {
            k: joint_seconds(self.q_approach[k], self.q_contact[k]) for k in self.names
        }
        self.descend_path_m = {
            k: clearance_and_length(
                self.q_approach[k], self.q_contact[k], p.tool_length_m
            )["tip_path_m"]
            for k in self.names
        }
        self.task_time = [
            [self._operation_time(a, code) for code in range(OPS_PER_UNIT)] for a in self.names
        ]

    def _operation_time(self, previous: str, code: int) -> float:
        spec = self.ops[code]
        p = self.params
        a, b = spec.source, spec.target
        first = self.move_s[self._index[previous]][self._index[a]]
        second = self.move_s[self._index[a]][self._index[b]]
        pick = 2.0 * self.descend_s[a] + spec.pick_dwell_s + p.service_contact_s
        place = 2.0 * self.descend_s[b] + spec.place_dwell_s + p.service_contact_s
        return first + pick + second + place

    def operation_breakdown(self, previous: str, code: int) -> Dict[str, float]:
        spec = self.ops[code]
        p = self.params
        a, b = spec.source, spec.target
        idx_a, idx_b, idx_p = self._index[a], self._index[b], self._index[previous]
        travel = self.move_s[idx_p][idx_a] + self.move_s[idx_a][idx_b]
        tip_path = self.move_path_m[idx_p][idx_a] + self.move_path_m[idx_a][idx_b]
        for station in (a, b):
            tip_path += 2.0 * self.descend_path_m[station]
        pick = 2.0 * self.descend_s[a] + spec.pick_dwell_s + p.service_contact_s
        place = 2.0 * self.descend_s[b] + spec.place_dwell_s + p.service_contact_s
        joint_equiv = (
            self.move_joint_equiv_s[idx_p][idx_a]
            + self.move_joint_equiv_s[idx_a][idx_b]
            + 2.0 * self.descend_equiv_s[a]
            + 2.0 * self.descend_equiv_s[b]
        )
        return {
            "travel_time_s": travel,
            "manipulation_time_s": pick + place,
            "tip_path_m": tip_path,
            "joint_equiv_s": joint_equiv,
        }

    def execute_sequence(self, chromosome: Sequence[int]) -> ScheduleResult:
        """Strict one-unit-at-a-time baseline: never overtake the next token."""
        n_units = self.params.units
        if len(chromosome) != n_units * OPS_PER_UNIT:
            raise ValueError("chromosome length must equal units * OPS_PER_UNIT")
        return self._simulate(chromosome, interleave=False)

    def evaluate_priority(self, chromosome: Sequence[int]) -> ScheduleResult:
        """Priority-list decoder: first currently feasible token in the list wins."""
        n_units = self.params.units
        if len(chromosome) != n_units * OPS_PER_UNIT:
            raise ValueError("chromosome length must equal units * OPS_PER_UNIT")
        if sorted(chromosome) != sorted([u for u in range(n_units) for _ in range(OPS_PER_UNIT)]):
            raise ValueError("each unit id must occur exactly OPS_PER_UNIT times")
        return self._simulate(chromosome, interleave=True)

    def _simulate(self, chromosome: Sequence[int], interleave: bool) -> ScheduleResult:
        p = self.params
        press = _Machine()
        buffer_state: Dict[int, str] = {}
        next_op = [0] * p.units
        queue = list(chromosome)
        t, prev = 0.0, "HOME"
        operations: List[RobotOperation] = []
        executed: List[Tuple[int, int]] = []
        cycles: List[PressCycle] = []

        def feasible(code: int, unit: int, now: float) -> bool:
            if code == 0:
                return press.unit is None and len(buffer_state) < p.fixture_capacity
            if code == 1:
                return press.unit == unit and press.state == "WAIT_A"
            if code == 2:
                return (
                    press.unit == unit
                    and press.state == "PROCESSING_A"
                    and press.done is not None
                    and now >= press.done - 1e-9
                    and len(buffer_state) < p.fixture_capacity
                )
            if code == 3:
                return buffer_state.get(unit) == "READY_GEAR"
            if code == 4:
                return (
                    buffer_state.get(unit) == "READY_PRESS2"
                    and press.unit is None
                )
            if code == 5:
                return press.unit == unit and press.state == "WAIT_B"
            if code == 6:
                return (
                    press.unit == unit
                    and press.state == "PROCESSING_B"
                    and press.done is not None
                    and now >= press.done - 1e-9
                )
            return False

        while queue:
            if interleave:
                chosen = None
                seen = set()
                for i, unit in enumerate(queue):
                    if unit in seen:
                        continue
                    seen.add(unit)
                    if feasible(next_op[unit], unit, t):
                        chosen = i
                        break
                if chosen is None:
                    future = [
                        press.done
                        for press in (press,)
                        if press.done is not None
                        and press.state in ("PROCESSING_A", "PROCESSING_B")
                        and press.done > t
                    ]
                    if not future:
                        raise RuntimeError("Priority list deadlocked before completion")
                    t = min(future)
                    continue
                unit = queue.pop(chosen)
            else:
                unit = queue[0]
                code = next_op[unit]
                if not feasible(code, unit, t):
                    if (
                        code in (2, 6)
                        and press.unit == unit
                        and press.state in ("PROCESSING_A", "PROCESSING_B")
                        and press.done is not None
                    ):
                        t = max(t, press.done)
                    elif code == 2 and len(buffer_state) >= p.fixture_capacity:
                        raise RuntimeError("Strict baseline blocking on buffer")
                    else:
                        raise RuntimeError("Strict baseline encountered an invalid state")
                queue.pop(0)

            code = next_op[unit]
            if not feasible(code, unit, t):
                raise RuntimeError("Decoder selected an infeasible operation")
            spec = self.ops[code]
            duration = self.task_time[self._index[prev]][code]
            start, end = t, t + duration
            breakdown = self.operation_breakdown(prev, code)
            operations.append(
                RobotOperation(
                    start=round(start, 6),
                    end=round(end, 6),
                    unit=unit,
                    op=code,
                    code=spec.code,
                    name=spec.name,
                    source=spec.source,
                    target=spec.target,
                    **breakdown,
                )
            )
            executed.append((unit, code))
            next_op[unit] += 1

            # State transitions at the end of the robot operation.
            if code == 0:
                press.unit, press.state, press.done = unit, "WAIT_A", None
            elif code == 1:
                press.state = "PROCESSING_A"
                press.done = end + p.press_cycle_a_s
                cycles.append(PressCycle(start=end, end=press.done, unit=unit, stage="A"))
            elif code == 2:
                press.clear()
                buffer_state[unit] = "READY_GEAR"
            elif code == 3:
                buffer_state[unit] = "READY_PRESS2"
            elif code == 4:
                del buffer_state[unit]
                press.unit, press.state, press.done = unit, "WAIT_B", None
            elif code == 5:
                press.state = "PROCESSING_B"
                press.done = end + p.press_cycle_b_s
                cycles.append(PressCycle(start=end, end=press.done, unit=unit, stage="B"))
            elif code == 6:
                press.clear()
            t, prev = end, spec.target

        if any(x != OPS_PER_UNIT for x in next_op):
            raise RuntimeError("Not all units completed")
        makespan = max(x.end for x in operations)
        cycle_starts = {
            (x.unit, x.stage): x for x in cycles
        }
        blocking = 0.0
        for op_row in operations:
            if op_row.op == 2:
                blocking += max(0.0, op_row.start - cycle_starts[(op_row.unit, "A")].end)
            elif op_row.op == 6:
                blocking += max(0.0, op_row.start - cycle_starts[(op_row.unit, "B")].end)
        first_start = {}
        last_end = {}
        op2_end: Dict[int, float] = {}
        op4_start: Dict[int, float] = {}
        for row in operations:
            first_start.setdefault(row.unit, row.start)
            last_end[row.unit] = max(last_end.get(row.unit, 0.0), row.end)
            if row.op == 2:
                op2_end[row.unit] = row.end
            elif row.op == 4:
                op4_start[row.unit] = row.start
        flow = sum(last_end[u] - first_start[u] for u in first_start)
        buffer_wip_time = sum(op4_start[u] - op2_end[u] for u in op2_end)
        robot_busy = sum(x.end - x.start for x in operations)
        processing = p.units * (p.press_cycle_a_s + p.press_cycle_b_s)
        metrics = {
            "makespan_s": makespan,
            "throughput_units_per_h": p.units * 3600.0 / makespan,
            "avg_cycle_time_s": makespan / p.units,
            "robot_busy_s": robot_busy,
            "robot_idle_s": makespan - robot_busy,
            "robot_utilization": robot_busy / makespan,
            "press_processing_s": processing,
            "press_utilization": processing / makespan,
            "press_blocking_s": blocking,
            "average_buffer_wip": buffer_wip_time / makespan,
            "travel_time_s": sum(x.travel_time_s for x in operations),
            "manipulation_time_s": sum(x.manipulation_time_s for x in operations),
            "tip_path_m": sum(x.tip_path_m for x in operations),
            "joint_equiv_s": sum(x.joint_equiv_s for x in operations),
            "average_flow_time_s": flow / p.units,
            "throughput_gain_vs_sequential_pct": 0.0,
        }
        return ScheduleResult(
            chromosome=list(chromosome),
            executed=executed,
            operations=operations,
            press_cycles=cycles,
            makespan=round(makespan, 6),
            metrics=metrics,
        )

    def score_result(self, result: ScheduleResult) -> float:
        return (
            result.makespan
            + self.params.travel_weight * result.metrics["travel_time_s"]
            + self.params.flow_weight * result.metrics["average_flow_time_s"]
        )

    def score(self, chromosome: Sequence[int]) -> float:
        return self.score_result(self.evaluate_priority(chromosome))


def sequential_chromosome(units: int) -> List[int]:
    return [u for u in range(units) for _ in range(OPS_PER_UNIT)]


def round_robin_chromosome(units: int) -> List[int]:
    return [u for _ in range(OPS_PER_UNIT) for u in range(units)]
